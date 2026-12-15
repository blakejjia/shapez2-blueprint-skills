"""Scrape all Shapez2Hub blueprint detail pages (English) and decode the blueprint payloads.

Outputs:
  raw_pages/en_<id>.html          raw page
  strings/<id>.txt                SHAPEZ2-... one-line string (exactly as on page)
  blueprints/<id>.json            pretty-printed decompressed blueprint JSON
  catalog.json                    metadata index (title, tags, author, BOM, stats ...)
"""
import base64
import gzip
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Encoding": "gzip",
        "Accept-Language": "en-US,en;q=0.9",
    })
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                data = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    data = gzip.decompress(data)
                return data.decode("utf-8", errors="replace")
        except Exception as e:  # noqa
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError("unreachable")


def strip_tags(s: str) -> str:
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    return unescape(s).strip()


def html_to_text(html: str) -> str:
    body = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", html, flags=re.S | re.I)
    body = re.sub(r"<(br|/div|/p|/h[1-6]|/li|/tr|/section|/article)\b[^>]*>", "\n", body, flags=re.I)
    body = re.sub(r"<[^>]+>", " ", body)
    body = unescape(body)
    body = re.sub(r"[ \t\r\f\v]+", " ", body)
    body = re.sub(r"\n\s*\n+", "\n", body)
    return body.strip()


def parse_blueprint(code: str):
    parts = code.split("-", 2)
    version = int(parts[1])
    raw = base64.b64decode(parts[2])
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return version, json.loads(raw.decode("utf-8"))


def parse_page(pid: str, html: str) -> dict:
    meta = {"id": pid, "url": f"https://shapez2hub.com/blueprint/{pid}"}

    m = re.search(r"<title>(.*?)</title>", html, flags=re.S)
    meta["title"] = unescape(m.group(1)).replace(" | Shapez2Hub", "").strip() if m else None

    m = re.search(r'<meta name="keywords" content="([^"]*)"', html)
    if m:
        kws = [k.strip() for k in unescape(m.group(1)).split(",")]
        # first 3 are generic site keywords
        meta["keywords"] = kws[3:] if len(kws) > 3 and kws[0] == "Shapez 2" else kws

    m = re.search(r'<meta name="description" content="([^"]*)"', html)
    meta["meta_description"] = unescape(m.group(1)) if m else None

    # Blueprint string: first SHAPEZ2 occurrence in the rendered textarea
    m = re.search(r"SHAPEZ2-\d+-[A-Za-z0-9+/=]+", html)
    meta["code_length"] = len(m.group(0)) if m else None
    if not m:
        meta["error"] = "no blueprint string found"
        return meta
    code = m.group(0)
    meta["code"] = code
    try:
        bpver, bp = parse_blueprint(code)
        meta["blueprint_version"] = bpver
        meta["blueprint"] = bp
    except Exception as e:  # noqa
        meta["error"] = f"decode failed: {e}"

    text = html_to_text(html)
    meta["text"] = text

    # Author / upload date / stats line: "{author} Uploaded {date} {version} {n} downloads"
    m = re.search(r"\n([^\n]{1,60}?) Uploaded ([^\n]+?) ([0-9.]+) ([0-9,]+) downloads", text)
    if m:
        meta["author"] = m.group(1).strip()
        meta["uploaded"] = m.group(2).strip()
        meta["site_version"] = m.group(3).strip()
        meta["downloads"] = int(m.group(4).replace(",", ""))

    # Likes: "Likes \n <n>" (number on following line)
    m = re.search(r"\bLikes\s*\n\s*([0-9,]+)", text)
    if m:
        meta["likes"] = int(m.group(1).replace(",", ""))

    # Tags block from rendered HTML
    m = re.search(r">Tags</p>(.*?)</div></div>", html, flags=re.S)
    if m:
        meta["tags"] = [strip_tags(x) for x in re.findall(r"<span[^>]*>(.*?)</span>", m.group(1), flags=re.S)]

    # Stats labels: find label span then the following value-ish spans
    def stat(label: str):
        mm = re.search(re.escape(label) + r"</span>(.*?)</div>", html, flags=re.S)
        if not mm:
            return None
        chunk = mm.group(1)
        vals = re.findall(r"<span[^>]*>(.*?)</span>", chunk, flags=re.S)
        return [strip_tags(v) for v in vals]

    stats = {}
    for label in ["Catalog footprint", "Height tier", "Stage gate", "Throughput", "Legacy milestone"]:
        v = stat(label)
        if v is not None:
            stats[label] = v
    meta["page_stats"] = stats

    # Parsed-from-code summary tiles (label + big value + sublabel)
    tiles = {}
    for tm in re.finditer(r'<span class="text-\[10px\][^"]*">([^<]+)</span><span class="font-mono[^"]*">([^<]+)</span><span class="mt-1[^"]*">([^<]+)</span>', html):
        tiles[strip_tags(tm.group(1))] = {"value": strip_tags(tm.group(2)), "sub": strip_tags(tm.group(3))}
    meta["parsed_tiles"] = tiles

    # BOM table
    bom = []
    tm = re.search(r"<h3[^>]*>Bill of materials</h3>.*?<tbody[^>]*>(.*?)</tbody>", html, flags=re.S)
    if tm:
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", tm.group(1), flags=re.S):
            tds = re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.S)
            if len(tds) >= 2:
                name = strip_tags(tds[0])
                cnt_raw = strip_tags(tds[1]).replace("×", "").replace(",", "").strip()
                try:
                    cnt = int(cnt_raw)
                except ValueError:
                    cnt = cnt_raw
                bom.append({"building": name, "count": cnt})
    meta["bom"] = bom

    # Screenshot urls from img srcset/src (r2.dev)
    shots = []
    for sm in re.finditer(r"https%3A%2F%2Fpub-[^&\" ]+?\.(?:png|jpg|jpeg|webp)", html):
        from urllib.parse import unquote
        u = unquote(sm.group(0))
        if u not in shots:
            shots.append(u)
    meta["screenshots"] = shots[:6]
    return meta


def main():
    ids = sys.argv[1:]
    if not ids:
        sm = open(os.path.join(ROOT, "raw_pages", "sitemap.xml"), encoding="utf-8").read()
        ids = sorted(set(re.findall(r"/blueprint/(\d{8,})</loc>", sm)))
    print(f"blueprint ids: {len(ids)}")
    os.makedirs(os.path.join(ROOT, "raw_pages"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "strings"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "blueprints"), exist_ok=True)

    def work(pid):
        hp = os.path.join(ROOT, "raw_pages", f"en_{pid}.html")
        if os.path.exists(hp) and os.path.getsize(hp) > 50000:
            html = open(hp, encoding="utf-8", errors="replace").read()
        else:
            html = fetch(f"https://shapez2hub.com/blueprint/{pid}")
            open(hp, "w", encoding="utf-8").write(html)
        meta = parse_page(pid, html)
        if meta.get("code"):
            open(os.path.join(ROOT, "strings", f"{pid}.txt"), "w", encoding="utf-8", newline="\n").write(meta["code"] + "\n")
        if meta.get("blueprint") is not None:
            open(os.path.join(ROOT, "blueprints", f"{pid}.json"), "w", encoding="utf-8", newline="\n").write(
                json.dumps(meta["blueprint"], ensure_ascii=False, indent=1))
        meta.pop("blueprint", None)
        return meta

    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, meta in enumerate(ex.map(work, ids), 1):
            results.append(meta)
            print(f"[{i:>2}/{len(ids)}] {meta['id']} {meta.get('title')!r} tags={meta.get('tags')} keys={sorted(k for k in meta.keys() if k not in ('text',))}", flush=True)

    results.sort(key=lambda x: x["id"])
    with open(os.path.join(ROOT, "catalog.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    # also a text dump folder for inspection
    os.makedirs(os.path.join(ROOT, "page_text"), exist_ok=True)
    for meta in results:
        if meta.get("text"):
            open(os.path.join(ROOT, "page_text", f"{meta['id']}.txt"), "w", encoding="utf-8").write(meta["text"])
    print("done", len(results))


if __name__ == "__main__":
    main()
