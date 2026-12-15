"""Decode and validate Shapez Vortex blueprints with the shapez2 library.

Reads research/vortex/strings/*.txt + catalog.json, writes decoded root JSON to
research/vortex/blueprints/<id>.json, and produces analysis.json.

All blocks are parsed with gzip/base64/json even when the shapez2 library
rejects them (legacy IDs or buildings newer than the library catalog); the
library check is recorded separately per blueprint.

Usage: .venv\\Scripts\\python.exe research/tools/process_vortex.py
"""

from __future__ import annotations

import base64
import collections
import glob
import gzip
import json
import sys
from pathlib import Path

from shapez2 import blueprints, buildings

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research" / "vortex"
STRINGS = OUT / "strings"
DECODED = OUT / "blueprints"


def walk_entries(entries):
    for entry in entries:
        yield entry
        nested = entry.get("B")
        if nested:
            yield from walk_entries(nested["Entries"])


def parse_raw(code: str) -> dict:
    payload = code.split("-", 2)[2].rstrip("$")
    return json.loads(gzip.decompress(base64.b64decode(payload)))


def decode_hex(b64: str) -> str:
    try:
        return base64.b64decode(b64).hex()
    except Exception:  # noqa: BLE001
        return "?"


def main() -> None:
    DECODED.mkdir(parents=True, exist_ok=True)
    catalog_path = OUT / "catalog.json"
    catalog = (
        {x["id"]: x for x in json.loads(catalog_path.read_text(encoding="utf-8"))}
        if catalog_path.exists()
        else {}
    )

    files = sorted(glob.glob(str(STRINGS / "*.txt")))
    print(f"{len(files)} raw strings, {len(catalog)} catalog entries")

    rows = []
    failures = []
    lib_ok = 0
    versions = collections.Counter()
    types = collections.Counter()
    leaf_types = collections.Counter()
    building_titles = collections.Counter()
    configs = collections.Counter()
    island_configs = collections.Counter()
    layers = collections.Counter()
    total_leaves = 0
    platform_with_machines = 0
    platform_without_machines = 0
    nesting_depths = collections.Counter()

    variant_title = {
        iv.id: iv.fromBuildingVariant.title.translate().renderToStringNoFeatures()
        for iv in buildings.allBuildingInternalVariants.values()
    }

    for path in files:
        bid = Path(path).stem
        raw = Path(path).read_text(encoding="utf-8").strip()
        if not raw:
            failures.append((bid, "empty string"))
            continue
        code = raw if raw.endswith("$") else raw + "$"
        try:
            root = parse_raw(code)
        except Exception as exc:  # noqa: BLE001
            failures.append((bid, f"parse: {type(exc).__name__}: {exc}"))
            continue

        (DECODED / f"{bid}.json").write_text(
            json.dumps(root, ensure_ascii=False, indent=1), encoding="utf-8"
        )

        lib_error = None
        try:
            blueprints.decodeBlueprint(code, migrate=False)
            lib_ok += 1
        except Exception as exc:  # noqa: BLE001
            lib_error = f"{type(exc).__name__}: {exc}"

        bp = root["BP"]
        bp_type = bp.get("$type", "?")
        types[bp_type] += 1
        versions[root.get("V")] += 1

        entries = bp.get("Entries", [])
        leaves = list(walk_entries(entries))
        leaf_only = [e for e in leaves if "B" not in e]
        total_leaves += len(leaf_only)
        nested_platforms = 0

        if bp_type == "Island":
            for e in entries:
                if "B" in e:
                    nested_platforms += 1
                    if e["B"].get("Entries"):
                        platform_with_machines += 1
                    else:
                        platform_without_machines += 1
                if "S" in e:
                    island_configs[(e["T"], decode_hex(e["S"]))] += 1

        for entry in leaf_only:
            leaf_types[entry["T"]] += 1
            title = variant_title.get(entry["T"])
            if title:
                building_titles[title] += 1
            if "C" in entry:
                configs[(entry["T"], decode_hex(entry["C"]))] += 1
            if "L" in entry:
                layers[entry.get("L", 0)] += 1

        nested_bv = collections.Counter()
        for e in entries:
            if "B" in e:
                nested_bv[e["B"].get("BinaryVersion")] += 1
        nesting_depths[len(nested_bv)] += 1

        meta = catalog.get(bid, {})
        rows.append(
            {
                "id": bid,
                "title": meta.get("title"),
                "creator": meta.get("creator"),
                "type": bp_type,
                "V": root.get("V"),
                "major": code.split("-")[1],
                "leaf_entries": len(leaf_only),
                "platform_entries": nested_platforms,
                "root_keys": sorted(bp.keys()),
                "has_BinaryVersion": "BinaryVersion" in bp,
                "nested_BinaryVersions": {str(k): v for k, v in nested_bv.items()},
                "tags": meta.get("tags") or [],
                "cost": meta.get("cost"),
                "site_version": meta.get("version"),
                "lib_ok": lib_error is None,
                "lib_error": lib_error,
            }
        )

    rows.sort(key=lambda r: (r["V"] or 0, r["id"]))
    lib_failures = [r for r in rows if not r["lib_ok"]]
    analysis = {
        "decoded": len(rows),
        "lib_ok": lib_ok,
        "lib_failed": len(lib_failures),
        "total_leaf_entries": total_leaves,
        "versions": {str(k): v for k, v in sorted(versions.items())},
        "types": dict(types),
        "root_key_variants": dict(
            collections.Counter(",".join(r["root_keys"]) for r in rows)
        ),
        "leaf_type_counts": dict(leaf_types.most_common()),
        "building_title_counts": dict(building_titles.most_common()),
        "platform_entries_with_machines": platform_with_machines,
        "platform_entries_without_machines": platform_without_machines,
        "layer_counts": {str(k): v for k, v in sorted(layers.items())},
        "config_counts": [
            {"T": t, "bytes_hex": h, "count": c} for (t, h), c in configs.most_common()
        ],
        "island_config_counts": [
            {"T": t, "bytes_hex": h, "count": c}
            for (t, h), c in island_configs.most_common()
        ],
        "failures": failures,
        "lib_failure_details": [
            {"id": r["id"], "V": r["V"], "error": r["lib_error"]} for r in lib_failures
        ],
        "rows": rows,
    }
    (OUT / "analysis.json").write_text(
        json.dumps(analysis, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    print(
        f"decoded {len(rows)}, lib_ok {lib_ok}, lib_failed {len(lib_failures)}, "
        f"leaf entries {total_leaves}"
    )
    print("versions", analysis["versions"])
    print("types", analysis["types"])
    print("root key variants:")
    for k, v in analysis["root_key_variants"].items():
        print(f"  {v:4} {k}")
    print("\nTop leaf types:")
    for t, c in leaf_types.most_common(25):
        print(f"{c:6} {t}")
    if lib_failures:
        reasons = collections.Counter(
            (r["V"], (r["lib_error"] or "").split("Unknown ")[-1][:70]) for r in lib_failures
        )
        print(f"\nLibrary failures ({len(lib_failures)}), grouped:")
        for k, c in reasons.most_common(15):
            print(f"  {c:3} V={k[0]} {k[1]}")
    if failures:
        print(f"\nParse failures ({len(failures)}):")
        for bid, err in failures[:20]:
            print(f"  {bid}: {err}")


if __name__ == "__main__":
    sys.exit(main())
