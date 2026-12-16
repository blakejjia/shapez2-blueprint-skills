#!/usr/bin/env python3
"""Agent-friendly Blueprint Inspector, Connectivity Checker & Feasibility Estimator.

Pure stdlib; depends on scripts/shapez2_bp.py and references/data/*.json.

Commands:
  python scripts/bp_agent.py check <file-or-code> [--maps] [--json]
  python scripts/bp_agent.py estimate --platform Foundation_2x4 --in-groups 2 --out-groups 2 --machine StackerStraight
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import shapez2_bp as bp  # noqa: E402

DATA = ROOT / "references" / "data"
DIR_VEC = bp.DIR_VEC
ARROW = {0: ">", 1: "v", 2: "<", 3: "^"}
SIDE_NAME = {0: "E", 1: "S", 2: "W", 3: "N"}


def _load_speeds() -> dict[str, Any]:
    return json.loads((DATA / "speeds.json").read_text(encoding="utf-8"))


def abs_belt_ports(entry: dict[str, Any], cat) -> tuple[list[tuple[tuple[int, int, int], int]], list[tuple[tuple[int, int, int], int]]]:
    info = cat.building(entry.get("T", ""))
    if not info:
        return [], []
    ports = info.get("ports") or {}
    ins, outs = [], []
    x, y, l, r = int(entry.get("X", 0)), int(entry.get("Y", 0)), int(entry.get("L", 0)), int(entry.get("R", 0))
    for kind, lst in (("in", ports.get("beltInputs", [])), ("out", ports.get("beltOutputs", []))):
        for p in lst:
            px, py, pz = p["pos"]
            rx, ry = bp.rotate_offset_cw(px, py, r)
            rr = (int(p["dir"]) + r) % 4
            pos = (x + rx, y + ry, l + int(pz))
            (ins if kind == "in" else outs).append((pos, rr))
    return ins, outs


def check_belt_connectivity(root: dict[str, Any], cat) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    btype = root["BP"].get("$type")
    platforms = root["BP"].get("Entries", [])
    if btype == "Building":
        platforms = [{"B": root["BP"], "T": "<building>", "X": 0, "Y": 0, "L": 0, "R": 0}]
    for pidx, p in enumerate(platforms):
        nested = (p.get("B") or {}).get("Entries", [])
        if not nested:
            continue
        occ: dict[tuple[int, int, int], int] = {}
        for i, e in enumerate(nested):
            for pos in cat.building_tiles(e.get("T", ""), int(e.get("X", 0)), int(e.get("Y", 0)), int(e.get("L", 0)), int(e.get("R", 0))):
                occ[pos] = i
        ins, outs = [], []
        for e in nested:
            ii, oo = abs_belt_ports(e, cat)
            ins.append(ii)
            outs.append(oo)
        for i, e in enumerate(nested):
            t = e.get("T", "")
            for pos, side in ins[i]:
                if t == "TrashDefaultInternalVariant":
                    continue  # trash inputs are optional on all 4 sides
                dx, dy = DIR_VEC[side]
                npos = (pos[0] + dx, pos[1] + dy, pos[2])
                j = occ.get(npos)
                ok = j is not None and any(op == npos and os == (side + 2) % 4 for op, os in outs[j])
                if not ok:
                    issues.append({"platform": pidx, "kind": "missing_input_feed", "type": t, "pos": list(pos), "side": SIDE_NAME[side]})
            for pos, side in outs[i]:
                dx, dy = DIR_VEC[side]
                npos = (pos[0] + dx, pos[1] + dy, pos[2])
                j = occ.get(npos)
                ok = j is not None and any(ip == npos and ii == (side + 2) % 4 for ip, ii in ins[j])
                if not ok:
                    issues.append({"platform": pidx, "kind": "missing_output_consumer", "type": t, "pos": list(pos), "side": SIDE_NAME[side]})
    return issues


def _rotate_rect_cells(rects, r: int):
    cells = []
    for ax, ay, aw, ah in rects:
        for x in range(ax, ax + aw):
            for y in range(ay, ay + ah):
                cells.append(bp.rotate_around_center_cw(x, y, r))
    return cells


def _platform_notches(info: dict[str, Any], r: int = 0):
    """Return (build_cells, side_px, side_exists): build area cell set + per-side notch counts."""
    rects = info.get("buildAreas") or []
    cells = set(_rotate_rect_cells(rects, r))
    notches = collections.Counter()
    # notch rects are the thin 1-wide/4-long side notches (or larger for big platforms)
    for ax, ay, aw, ah in rects:
        if (aw == 1 and ah <= 4) or (ah == 1 and aw <= 4) or (aw == 1 or ah == 1):
            for x, y in _rotate_rect_cells([(ax, ay, aw, ah)], r):
                notches[(x, y)] += 1
    if cells:
        xs = [x for x, y in cells]; ys = [y for x, y in cells]
    else:
        xs = ys = [0]
    xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
    side_counts = collections.Counter()
    for (x, y) in notches:
        if y == ymin:
            side_counts["N"] += 1
        elif y == ymax:
            side_counts["S"] += 1
        elif x == xmin:
            side_counts["W"] += 1
        elif x == xmax:
            side_counts["E"] += 1
    return cells, side_counts, (xmin, xmax, ymin, ymax)


def _side_of(x: int, y: int, bounds) -> str:
    xmin, xmax, ymin, ymax = bounds
    if y <= ymin: return "N"
    if y >= ymax: return "S"
    if x <= xmin: return "W"
    if x >= xmax: return "E"
    return "?"


def blueprint_report(root: dict[str, Any], cat, maps: bool = False, only_layers: list[int] | None = None) -> dict[str, Any]:
    root_bp = root["BP"]
    summary = bp.inspect_blueprint(root)
    validation = bp.validate_blueprint(root)
    connectivity = check_belt_connectivity(root, cat)
    speeds = _load_speeds()

    report: dict[str, Any] = {
        "version": root.get("V"),
        "type": root_bp.get("$type"),
        "icon": root_bp.get("Icon"),
        "summary": summary,
        "validation": {"valid": validation["valid"], "errors": validation["errors"], "warnings": validation["warnings"]},
        "belt_connectivity_issues": connectivity,
        "platforms": [],
        "layers": {},
        "port_groups": [],
        "speed_checks": [],
    }
    if root_bp.get("$type") != "Island":
        return report

    layer_types: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
    global_type_counts = collections.Counter()
    in_total = out_total = 0
    fluid_in_total = fluid_out_total = 0
    port_runs = []
    for pidx, p in enumerate(root_bp.get("Entries", [])):
        it = p.get("T", "")
        info = cat.island(it) or {}
        pr = int(p.get("R", 0))
        nested = (p.get("B") or {}).get("Entries", [])
        build_cells, side_counts, bounds = _platform_notches(info, pr) if info else (set(), collections.Counter(), (0, 0, 0, 0))
        p_layers = collections.Counter(int(e.get("L", 0)) for e in nested)
        report["platforms"].append({
            "index": pidx, "id": it, "rotation": pr, "x": p.get("X", 0), "y": p.get("Y", 0),
            "chunks": len(info.get("tiles", [])) if info else None,
            "build_area_cells_per_layer": len(build_cells),
            "notch_ports_per_layer": dict(side_counts),
            "entries_by_layer": dict(sorted(p_layers.items())),
        })
        for e in nested:
            L = int(e.get("L", 0)); t = e.get("T", "")
            layer_types[L][t] += 1
            global_type_counts[t] += 1
            info_b = cat.building(t)
            title = (info_b or {}).get("title", t)
            title_short = title.replace(" (", "(")
            if t == "BeltPortReceiverInternalVariant":
                in_total += 1
            elif t == "BeltPortSenderInternalVariant":
                out_total += 1
            elif t == "FluidPortReceiverInternalVariant":
                fluid_in_total += 1
            elif t == "FluidPortSenderInternalVariant":
                fluid_out_total += 1
        # port groups summary (unrotate local coords by platform rotation)
        ports_by = collections.defaultdict(list)
        for e in nested:
            t = e.get("T", "")
            if "Port" not in t:
                continue
            x, y, L, r = int(e.get("X", 0)), int(e.get("Y", 0)), int(e.get("L", 0)), int(e.get("R", 0))
            lx, ly = (x, y) if pr == 0 else bp.rotate_around_center_cw(x, y, (4 - pr) % 4)
            side = _side_of(lx, ly, bounds)
            kind = "IN" if "Receiver" in t else "OUT"
            fluid = "fluid" if "Fluid" in t else "belt"
            ports_by[(L, kind, fluid, side)].append((lx, ly))
        for (L, kind, fluid, side), pts in sorted(ports_by.items()):
            pts_sorted = sorted(pts)
            report["port_groups"].append({
                "layer": L, "kind": kind, "medium": fluid, "side": side, "count": len(pts),
                "positions": [list(x) for x in pts_sorted[:8]],
                "note": "truncated" if len(pts_sorted) > 8 else None,
            })

    # machine counts and speed checks
    for L in sorted(layer_types):
        report["layers"][str(L)] = {
            "entries": sum(layer_types[L].values()),
            "machines": dict(sorted(layer_types[L].items())),
        }
    # One ratio per speed family. Keep individual variants for inspection.
    in_lanes = in_total
    out_lanes = out_total
    for m in speeds.get("item_machines", []):
        variants = {iid: global_type_counts[iid] for iid in m.get("internal_ids", [])
                    if global_type_counts[iid]}
        cnt = sum(variants.values())
        if not cnt:
            continue
        ratio = m.get("machines_per_full_belt")
        if not ratio:
            continue
        ex = None; basis = None; note = ""
        if m["id"] in ("rotator", "half_destroyer", "pin_pusher", "painter", "cutter"):
            ex = int(round(in_lanes * ratio)); basis = f"input_lanes({in_lanes}) x {ratio}"
        elif m["id"] in ("stacker_straight", "stacker_bent"):
            ex = int(round(out_lanes * ratio)); basis = f"output_lanes({out_lanes}) x {ratio}"
        elif m["id"] == "swapper":
            ex = int(round(out_lanes * 2)); basis = f"output_lanes({out_lanes}) x 2 (4 per 2-lane pair)"
        elif m["id"] == "crystal_generator":
            ex = int(round(in_lanes * ratio)); basis = f"input_lanes({in_lanes}) x {ratio}"
        elif m["id"] == "mini_miner":
            ex = int(round(out_lanes * ratio)); basis = f"output_lanes({out_lanes}) x {ratio}"
        if ex is not None:
            status = "OK" if cnt == ex else ("UNDER" if cnt < ex else "OVER")
            report["speed_checks"].append({
                "machine": (m.get("titles") or [m["id"]])[0], "family": m["id"],
                "internal_id": next(iter(variants)) if len(variants) == 1 else None,
                "variants": variants, "count": cnt,
                "expected_for_full_speed": ex, "basis": basis, "status": status,
                "note": "ratio is per single 180/min lane; 一条传送带/group = 4 lanes",
            })
    report["ports_total"] = {"belt_in": in_total, "belt_out": out_total, "fluid_in": fluid_in_total, "fluid_out": fluid_out_total}
    report["layer_counts"] = {str(k): sum(v.values()) for k, v in sorted(layer_types.items())}
    if maps:
        report["maps"] = _render_maps(root_bp, cat, only_layers=only_layers)
    return report


def _symbol_for(entry: dict[str, Any], cat) -> str:
    t = entry.get("T", "")
    r = int(entry.get("R", 0)) % 4
    if t == "BeltPortReceiverInternalVariant": return "I"
    if t == "BeltPortSenderInternalVariant": return "O"
    if "Stacker" in t: return "K"
    if "Rotator" in t: return "R"
    if "Cutter" in t or "Destroyer" in t: return "C"
    if "Painter" in t: return "P"
    if "PinPusher" in t: return "N"
    if "Swapper" in t: return "W"
    if "Mixer" in t: return "X"
    if "Trash" in t: return "T"
    if "Lift" in t: return "^" if "Up" in t else "v"
    if "Splitter" in t: return "Y"
    if "Merger" in t: return "M"
    if "BeltDefault" in t:
        if "Forward" in t: return ARROW[r]
        if "LeftMirrored" in t: return "/"
        return "\\"
    if "Pipe" in t: return "p"
    if "FluidPort" in t: return "f" if "Receiver" in t else "F"
    if "Label" in t: return "L"
    if "Signal" in t or "ConstantSignal" in t or "Button" in t: return "s"
    if "Display" in t: return "D"
    return "?"


def _render_maps(root_bp, cat, only_layers=None) -> dict[str, str]:
    maps: dict[str, str] = {}
    entries = root_bp.get("Entries", [])
    nested = entries[0].get("B", {}).get("Entries", []) if entries else []
    if root_bp.get("$type") == "Building":
        nested = entries
    layers = sorted(set(int(e.get("L", 0)) for e in nested))
    if only_layers is not None:
        layers = [L for L in layers if L in only_layers]
    for L in layers:
        pts = []
        for e in nested:
            if int(e.get("L", 0)) != L:
                continue
            for tx, ty, tz in cat.building_tiles(e.get("T", ""), int(e.get("X", 0)), int(e.get("Y", 0)), int(e.get("L", 0)), int(e.get("R", 0))):
                if tz == L:
                    pts.append((tx, ty))
        if not pts:
            continue
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
        grid = {}
        for e in nested:
            if int(e.get("L", 0)) != L: continue
            x, y = int(e.get("X", 0)), int(e.get("Y", 0))
            grid[(x, y)] = _symbol_for(e, cat)
        lines = []
        # ruler
        lines.append("     " + "".join(str((x // 10) % 10) if x % 10 == 0 else " " for x in range(xmin, xmax + 1)))
        lines.append("     " + "".join(str(x % 10) for x in range(xmin, xmax + 1)))
        for y in range(ymin, ymax + 1):
            row = "".join(grid.get((x, y), ".") for x in range(xmin, xmax + 1))
            lines.append(f"{y:4d} {row}")
        maps[str(L)] = "\n".join(lines)
    return maps


def format_markdown(rep: dict[str, Any]) -> str:
    out = []
    out.append(f"# Blueprint report")
    out.append(f"- Type: {rep.get('type')} | V{rep.get('version')} | validation: {'VALID' if rep['validation']['valid'] else 'INVALID'}")
    icon = rep.get("icon")
    if icon is not None:
        out.append(f"- Cover Icon.Data: {json.dumps(icon, ensure_ascii=False)}")
    for pf in rep.get("platforms", []):
        out.append(f"- Platform #{pf['index']}: {pf['id']} (R={pf['rotation']}) chunks={pf['chunks']} build_cells/layer={pf['build_area_cells_per_layer']} notch_ports/layer={pf['notch_ports_per_layer']}")
    pt = rep.get("ports_total", {})
    if pt:
        out.append(f"- Belt ports: IN={pt.get('belt_in',0)} OUT={pt.get('belt_out',0)} | Fluid ports: IN={pt.get('fluid_in',0)} OUT={pt.get('fluid_out',0)}")
        if pt.get('belt_in',0) % 4 == 0 and pt.get('belt_out',0) % 4 == 0:
            out.append(f"  (grouped as 1 group = 4 lanes: IN {pt['belt_in']//4} groups = {pt['belt_in']} belts, OUT {pt['belt_out']//4} groups = {pt['belt_out']} belts)")
    out.append("")
    if rep.get("port_groups"):
        out.append("## Port groups (per layer)")
        out.append("| layer | dir | medium | side | belts | sample (x,y) |")
        out.append("|---|---|---|---|---|---|")
        for g in rep["port_groups"]:
            out.append(f"| L{g['layer']} | {g['kind']} | {g['medium']} | {g['side']} | {g['count']} | {g['positions'][:4]} |")
        out.append("")
    if rep.get("layers"):
        out.append("## Layer / machine counts")
        for L, info in rep["layers"].items():
            out.append(f"- L{L}: {info['entries']} entries")
            # summarize notable machines
            notable = {k: v for k, v in info["machines"].items() if any(x in k for x in ("Stacker", "Rotator", "Cutter", "Painter", "PinPusher", "Swapper", "Mixer", "Trash", "Lift", "Splitter", "Merger"))}
            if notable:
                out.append(f"  - " + ", ".join(f"{k.replace('InternalVariant','')}:{v}" for k, v in sorted(notable.items())))
        out.append("")
    if rep.get("speed_checks"):
        out.append("## Full-speed ratio checks")
        for c in rep["speed_checks"]:
            out.append(f"- {c['machine']}: {c['count']} (expected {c['expected_for_full_speed']} = {c['basis']}) -> **{c['status']}**")
        out.append("")
    out.append("## Connectivity / validation")
    out.append(f"- Structure errors: {len(rep['validation']['errors'])}; warnings: {len(rep['validation']['warnings'])}")
    for e in rep["validation"]["errors"][:10]:
        out.append(f"  - ERROR {e}")
    for w in rep["validation"]["warnings"][:10]:
        out.append(f"  - WARN {w}")
    out.append(f"- Belt-port connectivity issues: {len(rep['belt_connectivity_issues'])}")
    for i in rep["belt_connectivity_issues"][:12]:
        out.append(f"  - {i}")
    if rep.get("maps"):
        out.append("")
        out.append("## ASCII maps")
        out.append("Legend: I=input port, O=output port, K=stacker, R=rotator, C=cutter, P=painter, N=pin pusher, W=swapper, X=mixer, T=trash, Y=splitter, M=merger, U/v=lift up/down, > v < ^=belt direction, / \\=curve, p=pipe, f/F=fluid port, L=label, s=signal, D=display, . = empty")
        for L, mp in rep["maps"].items():
            out.append(f"### Layer L{L}")
            out.append("```")
            out.append(mp)
            out.append("```")
    return "\n".join(out) + "\n"


def estimate(platform: str, in_lanes: int, out_lanes: int, machine: str | None = None, layers: int = 1, cat=None) -> dict[str, Any]:
    if layers not in (1, 2, 3) or min(in_lanes, out_lanes) < 0:
        raise ValueError("Expected 1-3 layers and nonnegative lane counts")
    cat = cat or bp.get_catalog()
    info = cat.island(platform)
    if not info:
        raise SystemExit(f"unknown platform: {platform}")
    cells, side_counts, bounds = _platform_notches(info, 0)
    area_per_layer = len(cells)
    total_area = area_per_layer * layers
    port_capacity_per_layer_side = max(side_counts.values()) if side_counts else 0
    res: dict[str, Any] = {
        "platform": platform,
        "chunks": len(info.get("tiles", [])),
        "build_area_cells_per_layer": area_per_layer,
        "layers": layers,
        "build_area_cells_total": total_area,
        "notch_ports_per_layer_by_side": dict(side_counts),
        "max_lanes_per_side_per_layer": port_capacity_per_layer_side,
        "max_lanes_per_side_for_layers": port_capacity_per_layer_side * layers,
        "requested_in_lanes": in_lanes,
        "requested_out_lanes": out_lanes,
        "fits_ports_per_side": in_lanes <= port_capacity_per_layer_side * layers and out_lanes <= port_capacity_per_layer_side * layers,
    }
    if machine:
        speeds = _load_speeds()
        target = None
        q = machine.strip().lower().replace("_", "").replace(" ", "").replace("-", "")
        for m in speeds.get("item_machines", []):
            names = [m.get("id", "")] + list(m.get("titles", [])) + list(m.get("internal_ids", []))
            if any(q == str(n).strip().lower().replace("_", "").replace(" ", "").replace("-", "").replace("internalvariant", "") for n in names):
                target = m; break
            if any(q in str(n).lower().replace("_", "").replace(" ", "") for n in names):
                target = m; break
        if not target:
            # resolve friendly alias to internal id and match
            iid = cat.resolve_building(machine)
            for m in speeds.get("item_machines", []):
                if iid in m.get("internal_ids", []):
                    target = m; break
        if target:
            ratio = target.get("machines_per_full_belt")
            max_t = target.get("max")
            lanes = in_lanes
            if target["id"] in ("stacker_straight", "stacker_bent", "swapper"):
                lanes = out_lanes
            needed = None
            if ratio:
                if target["id"] in ("stacker_straight", "stacker_bent"):
                    needed = out_lanes * ratio
                elif target["id"] == "swapper":
                    needed = out_lanes * 2
                else:
                    needed = in_lanes * ratio
            tiles = None; height = None; ids = target.get("internal_ids", [])
            if ids:
                b = cat.building(ids[0])
                if b:
                    tiles = len(b.get("tiles", []))
                    height = max(t[2] for t in b.get("tiles", [[0,0,0]])) - min(t[2] for t in b.get("tiles", [[0,0,0]])) + 1
            machine_area = (needed * tiles) if (needed and tiles) else None
            res["machine"] = {
                "id": target["id"], "titles": target.get("titles"),
                "max_throughput_per_lane": max_t, "machines_per_full_belt": ratio,
                "required_full_speed_machines": needed,
                "tiles_per_machine": tiles, "vertical_height": height,
                "machine_tile_area": machine_area,
                "raw_area_utilization": round(machine_area / total_area, 3) if machine_area and total_area else None,
                "fit_estimate": "INSUFFICIENT_AREA" if machine_area and machine_area > total_area else "UNKNOWN",
            }
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Agent-friendly blueprint checker & feasibility estimator")
    sub = ap.add_subparsers(dest="cmd", required=True)
    pc = sub.add_parser("check", help="inspect, validate, connect-check and ratio-check a blueprint")
    pc.add_argument("input")
    pc.add_argument("--maps", action="store_true", help="include ASCII maps per layer")
    pc.add_argument("--layers", default="", help="comma separated layers for maps, e.g. 0,1")
    pc.add_argument("--json", action="store_true")
    pc.add_argument("--inspection-only", action="store_true", help="Allow undersized demonstration layouts")
    pe = sub.add_parser("estimate", help="estimate port/machine feasibility for a platform")
    pe.add_argument("--platform", required=True)
    pe.add_argument("--in-groups", type=int, default=None, help="input 条 (1条 = 4 full belts)")
    pe.add_argument("--out-groups", type=int, default=None)
    pe.add_argument("--in-lanes", type=int, default=None)
    pe.add_argument("--out-lanes", type=int, default=None)
    pe.add_argument("--layers", type=int, choices=(1, 2, 3), default=1)
    pe.add_argument("--machine", default=None)
    args = ap.parse_args(argv)
    cat = bp.get_catalog()
    if args.cmd == "check":
        root = bp.load_blueprint(args.input)
        only = [int(x) for x in args.layers.split(",") if x.strip()] if args.layers else None
        rep = blueprint_report(root, cat, maps=args.maps, only_layers=only)
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            print(format_markdown(rep), end="")
        under = any(row["status"] == "UNDER" for row in rep["speed_checks"])
        return 0 if (rep["validation"]["valid"] and not rep["belt_connectivity_issues"]
                     and (args.inspection_only or not under)) else 1
    if args.cmd == "estimate":
        in_lanes = args.in_lanes if args.in_lanes is not None else (args.in_groups or 0) * 4
        out_lanes = args.out_lanes if args.out_lanes is not None else (args.out_groups or 0) * 4
        res = estimate(args.platform, in_lanes, out_lanes, args.machine, args.layers, cat)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
