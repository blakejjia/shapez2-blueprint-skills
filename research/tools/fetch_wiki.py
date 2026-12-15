"""Fetch all Shapez 2 Wiki pages as wikitext + plain text extracts."""
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "wiki")
API = "https://shapez2.wiki.gg/api.php"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) shapez2-blueprint-research/1.0"


def api(params: dict) -> dict:
    params = {**params, "format": "json"}
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 5:
                wait = 10 * (attempt + 1)
                print(f"  429, sleeping {wait}s ...", flush=True)
                time.sleep(wait)
                continue
            if attempt == 5:
                raise
            time.sleep(2.0 * (attempt + 1))
        except Exception:
            if attempt == 5:
                raise
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError


def safe(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "_", name)


def main():
    os.makedirs(OUT, exist_ok=True)
    pages = []
    cont = {}
    while True:
        d = api({"action": "query", "list": "allpages", "aplimit": "500", **cont})
        pages += [p["title"] for p in d["query"]["allpages"]]
        if "continue" not in d:
            break
        cont = d["continue"]
    print("pages:", len(pages))

    index = []
    for i, title in enumerate(pages, 1):
        fp = os.path.join(OUT, safe(title) + ".wikitext")
        if os.path.exists(fp):
            text = open(fp, encoding="utf-8").read()
        else:
            d = api({"action": "parse", "page": title, "prop": "wikitext"})
            text = d.get("parse", {}).get("wikitext", {}).get("*", "")
            open(fp, "w", encoding="utf-8", newline="\n").write(text)
            time.sleep(1.0)
        index.append({"title": title, "file": os.path.basename(fp), "chars": len(text)})
        print(f"[{i:>3}/{len(pages)}] {title} ({len(text)})", flush=True)
        if i % 10 == 0:
            open(os.path.join(OUT, "_index.json"), "w", encoding="utf-8", newline="\n").write(
                json.dumps(index, ensure_ascii=False, indent=1))

    open(os.path.join(OUT, "_index.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(index, ensure_ascii=False, indent=1))
    print("done")


if __name__ == "__main__":
    main()
