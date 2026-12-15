"""Scrape blueprints from Shapez Vortex (https://shapez.soren.codes).

The site is SvelteKit based and exposes ``__data.json`` feeds:
  /blueprint/search/__data.json?page=N
  /blueprint/<id>/__data.json

Values are encoded with devalue (a flat array where integers are references).
Each blueprint detail feed carries the raw blueprint code, tags and stats.

Usage:
  python research/tools/scrape_vortex.py             # full crawl (resumable)
  python research/tools/scrape_vortex.py --limit 5   # quick test
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://shapez.soren.codes"
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research" / "vortex"
STRINGS = OUT / "strings"
HEADERS = {
    "User-Agent": "shapez2-skills-research/0.1 (blueprint format study)",
    "Accept": "application/json",
}


class Devalue:
    """Minimal resolver for SvelteKit's devalue payloads."""

    def __init__(self, data: list):
        self.data = data
        self.cache: dict[int, object] = {}

    def resolve(self, value):
        if value is None or isinstance(value, (bool, float, str)):
            return value
        if not isinstance(value, int):
            return value
        if value < 0:
            return None
        if value in self.cache:
            return self.cache[value]
        raw = self.data[value]
        if isinstance(raw, dict):
            out = {k: self.resolve(v) for k, v in raw.items()}
        elif isinstance(raw, list):
            out = [self.resolve(v) for v in raw]
        else:
            out = raw
        self.cache[value] = out
        return out


def fetch_json(url: str, *, retries: int = 4) -> dict:
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            last = exc
            time.sleep(0.5 * (2**attempt))
    raise RuntimeError(f"failed to fetch {url}: {last}")


def page_data(payload: dict):
    for node in payload["nodes"]:
        if "data" not in node:
            continue
        resolved = Devalue(node["data"]).resolve(0)
        if isinstance(resolved, dict) and ("blueprint" in resolved or "result" in resolved):
            return resolved
    raise ValueError("no page data found in payload")


def crawl_index() -> list[dict]:
    first = page_data(fetch_json(f"{BASE}/blueprint/search/__data.json?page=1"))
    result = first["result"]
    total_pages = int(result["totalPages"])
    total_items = int(result["totalItems"])
    print(f"index: {total_items} blueprints across {total_pages} pages")

    items: list[dict] = []
    seen: set[str] = set()
    for page in range(1, total_pages + 1):
        if page == 1:
            data = first
        else:
            data = page_data(fetch_json(f"{BASE}/blueprint/search/__data.json?page={page}"))
        for item in data["result"]["items"]:
            bid = item.get("id")
            if not bid or bid in seen:
                continue
            seen.add(bid)
            items.append(
                {
                    "id": bid,
                    "title": item.get("title"),
                    "creator": ((item.get("expand") or {}).get("creator") or {}).get("displayname"),
                    "collectionId": item.get("collectionId"),
                }
            )
        print(f"  page {page}/{total_pages}: {len(items)} unique")
        time.sleep(0.15)
    return items


def fetch_detail(bid: str) -> dict | None:
    payload = fetch_json(f"{BASE}/blueprint/{bid}/__data.json")
    root = page_data(payload)
    blueprint = root.get("blueprint") or {}
    entry = blueprint.get("entry")
    if not entry or not entry.get("data"):
        return None
    creator = ((entry.get("expand") or {}).get("creator") or {}).get("displayname")
    return {
        "id": entry.get("id"),
        "title": entry.get("title"),
        "description": entry.get("description"),
        "type": entry.get("type"),
        "version": entry.get("version"),
        "collectionId": entry.get("collectionId"),
        "collectionName": entry.get("collectionName"),
        "creator": creator,
        "creatorId": entry.get("creator"),
        "created": entry.get("created"),
        "updated": entry.get("updated"),
        "cost": entry.get("cost"),
        "buildingCount": entry.get("buildingCount"),
        "islandCount": entry.get("islandCount"),
        "buildings": entry.get("buildings"),
        # Tags come back either as plain tag IDs (strings) or as expanded
        # objects with a name. Keep both usable.
        "tags": [
            (t.get("name") if isinstance(t, dict) else t)
            for t in (entry.get("tags") or [])
            if (t.get("name") if isinstance(t, dict) else t)
        ],
        "tagIds": [t for t in (entry.get("tags") or []) if isinstance(t, str)],
        "images": entry.get("images") or [],
        "viewCount": entry.get("viewCount"),
        "downloadCount": entry.get("downloadCount"),
        "bookmarkCount": entry.get("bookmarkCount"),
        "code": entry.get("data"),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="only process this many new entries")
    parser.add_argument("--delay", type=float, default=0.2, help="delay between detail requests")
    args = parser.parse_args()

    STRINGS.mkdir(parents=True, exist_ok=True)
    catalog_path = OUT / "catalog.json"
    catalog: dict[str, dict] = {}
    if catalog_path.exists():
        catalog = {x["id"]: x for x in json.loads(catalog_path.read_text(encoding="utf-8"))}

    items = crawl_index()
    todo = [x for x in items if not (STRINGS / f"{x['id']}.txt").exists()]
    if args.limit:
        todo = todo[: args.limit]
    print(f"downloading {len(todo)} of {len(items)} blueprints")

    failures = 0
    for n, item in enumerate(todo, 1):
        bid = item["id"]
        try:
            detail = fetch_detail(bid)
            if not detail:
                raise ValueError("no blueprint data in detail feed")
            (STRINGS / f"{bid}.txt").write_text(detail["code"], encoding="utf-8")
            catalog[bid] = detail
            print(f"  [{n}/{len(todo)}] {bid} V? {detail.get('version')} {detail.get('type')} {detail.get('title')!r}")
        except Exception as exc:  # noqa: BLE001 - keep going, report at end
            failures += 1
            print(f"  [{n}/{len(todo)}] FAILED {bid}: {exc}")
        if n % 10 == 0 or n == len(todo):
            catalog_path.write_text(
                json.dumps(list(catalog.values()), ensure_ascii=False, indent=1),
                encoding="utf-8",
            )
        time.sleep(args.delay)

    catalog_path.write_text(
        json.dumps(list(catalog.values()), ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    print(f"done: {len(catalog)} catalog entries, {failures} failures")


if __name__ == "__main__":
    main()
