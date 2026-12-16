"""Shapez CAD command line. All edits are in memory until explicit export."""

import argparse
import json
import sys
from html import escape
from pathlib import Path

from cad import Board, Graph, agent, bp, ports, pos, step, walk
from cad_flow import capacity
from cad_fluid import route_pipe, sockets
from cad_verify import verify


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def build(plan, spec=None):
    if "variables" in plan or "window" in plan:
        raise ValueError("Use place to resolve placement variables and windows")
    spec = spec or {}
    b = Board(platform=plan["platform"])
    names = {}
    exposed = {}

    def route_layers(item):
        layers = item.get("layers", spec.get("layers", [0, 1, 2]))
        if not set(layers) <= set(spec.get("layers", [0, 1, 2])):
            raise ValueError("Route outside spec layers")
        return layers

    def endpoint(row, source):
        name = row["from" if source else "to"]
        if name in exposed:
            port = exposed[name]
            if port["kind"] != ("out" if source else "in"):
                raise ValueError(name)
            if "rate" in row and not 0 < row["rate"] <= port.get("capacity", 180):
                raise ValueError(f"Port capacity exceeded at {name}")
            if "shape" in row and "shape" in port and row["shape"] != port["shape"]:
                raise ValueError(f"Shape mismatch at {name}")
            return port["ref"]
        return names[name], row.get("out" if source else "in", 0)

    def connection(row):
        a = exposed.get(row["from"], {})
        c = exposed.get(row["to"], {})
        if "shape" in a and "shape" in c and a["shape"] != c["shape"]:
            raise ValueError("Incompatible belt contracts")
        return (*endpoint(row, True), *endpoint(row, False))

    def fluid_ref(r):
        if isinstance(r, str):
            if r in exposed:
                if exposed[r]["kind"] != "fluid":
                    raise ValueError(r)
                return exposed[r]["ref"]
            return names[r]
        return names[r["id"]], r["socket"]

    instances = set()
    for item in plan["items"] + plan.get("nets", []):
        op = item["op"]
        if op == "place":
            if item["id"] in names or item["id"] in exposed or item["id"] in instances:
                raise ValueError("Duplicate id")
            names[item["id"]] = b.place(item["type"], item["at"], item.get("dir", 0))
        elif op == "belt_path":
            b.belt_path(item["points"], entry=item.get("entry"), exit=item.get("exit"))
        elif op == "belt_paths":
            b.belt_paths(item["paths"])
        elif op == "junction":
            if item["id"] in names or item["id"] in exposed or item["id"] in instances:
                raise ValueError("Duplicate id")
            names[item["id"]] = b.junction(item["at"], item["inputs"], item["outputs"])
        elif op == "macro":
            if item["id"] in instances or item["id"] in names or item["id"] in exposed:
                raise ValueError("Duplicate macro id")
            instances.add(item["id"])
            instance = b.macro(
                plan["modules"][item["module"]],
                **{
                    k: item[k]
                    for k in ("offset", "rotation", "mirror", "layers")
                    if k in item
                },
            )
            for key, port in instance["ports"].items():
                name = item["id"] + "." + key
                if name in names or name in exposed:
                    raise ValueError(name)
                exposed[name] = port
        elif op == "bundle":
            if item.get("exchange"):
                # All pairings must satisfy the same declared contracts.
                for src in item["nets"]:
                    for dst in item["nets"]:
                        connection({**src, "to": dst["to"], "in": dst.get("in", 0)})
            b.bundle(
                [connection(row) for row in item["nets"]],
                layers=route_layers(item),
                lifts=item.get("lifts", False)
                and not spec.get("preserve_layer")
                and spec.get("allow_internal_lifts", True),
                exchange=item.get("exchange", False),
                attempts=item.get("attempts", 12),
                backend=item.get("backend", "python"),
                router=item.get("router"),
            )
        elif op == "pipe_tree":
            sources = [fluid_ref(r) for r in item["sources"]]
            consumers = [fluid_ref(r) for r in item["consumers"]]
            positions = {
                pos(b.entries[r if isinstance(r, int) else r[0]])
                for r in sources + consumers
            }
            colors = {
                row["color"]
                for row in spec.get("fluids", [])
                if tuple(row["at"]) in positions
            }
            if len(colors) > 1:
                raise ValueError("Conflicting declared fluid colors in tree")
            b.pipe_tree(
                sources,
                consumers,
                layers=route_layers(item),
                allow_vertical=item.get("allow_vertical", False)
                and not spec.get("preserve_layer")
                and spec.get("allow_vertical_pipes", True),
                allow_fluid_layer_sharing=spec.get("allow_fluid_layer_sharing", True),
            )
        elif op == "pipe":
            route_pipe(
                b,
                names[item["from"]],
                names[item["to"]],
                item.get("out", 0),
                item.get("in", 0),
            )
        elif op == "route":
            src, out, dst, inp = connection(item)
            b.route(src, dst, out, inp, item.get("lifts", False), item.get("layers"))
        elif op == "reserve":
            b.reserved.update(map(tuple, item["cells"]))
        elif op == "repeat":
            b.paste(
                b.entries,
                item["offset"],
                item.get("rotation", 0),
                item.get("mirror", False),
                item.get("count", 1),
                item.get("stride", [0, 0, 0]),
            )
        else:
            raise ValueError(op)
    return b


def svg(board, g, layer, mode, report, selected, region):
    cells = set(board.area or []) | {p[:2] for p in board.occ if p[2] == layer}
    if region:
        x, y, u, v = region
        cells = {(a, b) for a, b in cells if x <= a <= u and y <= b <= v}
    if not cells:
        raise ValueError("Empty region")
    x = min(a for a, b in cells)
    y = min(b for a, b in cells)
    w = max(a for a, b in cells) - x + 1
    h = max(b for a, b in cells) - y + 1
    bad = {r.get("id") for r in report.get("issues", [])}
    bad.update(i for i, *_ in g.missing)
    flows = report.get("flows", {})
    palette = {
        "r": "#b53450",
        "g": "#14845f",
        "b": "#275cc2",
        "c": "#0d879f",
        "m": "#ab379a",
        "y": "#99700a",
        "w": "#697788",
    }
    nets = {
        i: n
        for n in report.get("fluid", {}).get("networks", [])
        for i, k in n["members"]
    }

    def xy(p):
        return (p[0] - x) * 50 + 52, (p[1] - y) * 50 + 76

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * 50 + 40}" height="{h * 50 + 64}" font-family="monospace" text-anchor="middle" fill="#e5efff"><rect width="100%" height="100%" fill="#101829"/>',
        f'<text x="20" y="22" text-anchor="start">L{layer} / {mode} / {report.get("status", "inspection")} / {report.get("output", "-")} per min</text>',
    ]
    for a, b in sorted(cells):
        X, Y = xy((a, b))
        if a == x:
            lines.append(f'<text x="12" y="{Y + 4}">{b}</text>')
        if b == y:
            lines.append(f'<text x="{X}" y="44">{a}</text>')
        i = board.occ.get((a, b, layer))
        fill = "#1e2b41"
        label = title = detail = ""
        if i is not None:
            e = board.entries[i]
            fill = "#305675"
            if mode == "trace" and i in selected:
                fill = "#107e76"
            if mode == "throughput":
                f = flows.get(i)
                fill = (
                    "#596479"
                    if f is None
                    else "#a12c41"
                    if not f
                    else "#14745b"
                    if f >= capacity(e["T"])
                    else "#865115"
                )
            if mode in ("validation", "connectivity") and i in bad:
                fill = "#b33450"
            label = escape(agent._symbol_for(e, agent.bp.get_catalog()))
            detail = str(flows.get(i, "?")) if mode == "throughput" else f"#{i}"
            title = escape(f"{i} {e['T']} ({a},{b},{layer})")
            if mode == "fluid":
                fill = "#192338"
                if i in nets:
                    n = nets[i]
                    fill = palette.get(n["color"], "#604c70")
                    detail = f"N{n['id']}"
                    title += f" / {n['used']} L/min"
                    if i in bad:
                        fill = "#a52f26"
        attr = f' data-id="{i}"' if i is not None else ""
        lines.append(
            f'<g{attr}><title>{title}</title><rect x="{X - 24}" y="{Y - 24}" width="48" height="48" rx="5" fill="{fill}"/><text x="{X}" y="{Y}" font-size="17">{label}</text><text x="{X}" y="{Y + 15}" font-size="10">{detail}</text></g>'
        )
    if mode == "fluid":
        for e in board.entries:
            for _, p, d in sockets(e):
                if p[2] == layer and p[:2] in cells:
                    X, Y = xy(p)
                    lines.append(
                        f'<path transform="translate({X} {Y}) rotate({90 * d})" d="M8 0H25" stroke="#fff" stroke-width="3"/>'
                    )
    if mode in ("connectivity", "trace", "validation"):
        for i, e in enumerate(board.entries):
            for p, d in ports(e)[1]:
                if p[2] != layer or p[:2] not in cells:
                    continue
                X, Y = xy(p)
                lines.append(
                    f'<path transform="translate({X} {Y}) rotate({90 * d})" d="M12 0H29M23 -5L29 0L23 5" stroke="#97fff2" stroke-width="2" fill="none"/>'
                )
    return "".join(lines) + "</svg>"


def viewer(board, g, report):
    views = [
        [
            svg(board, g, z, m, report, set(), None)
            for m in ("connectivity", "throughput", "validation", "layout", "fluid")
        ]
        for z in range(3)
    ]
    payload = json.dumps(
        {"views": views, "entries": board.entries, "edges": g.edges, "report": report}
    ).replace("<", "\\u003c")
    return (
        Path(__file__)
        .with_name("cad_view.html")
        .read_text(encoding="utf-8-sig")
        .replace("PAYLOAD", payload)
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "cmd",
        choices=[
            "modules",
            "place",
            "explore",
            "feasible",
            "build",
            "verify",
            "fluid",
            "inspect",
            "cell",
            "neighbors",
            "free-rect",
            "can-place",
            "trace",
            "backtrace",
            "components",
            "route",
            "repair",
            "render",
            "diff",
            "view",
        ],
    )
    p.add_argument("file")
    p.add_argument("--spec")
    p.add_argument("--candidate")
    p.add_argument("--search", help="JSON placement budget or exploration options")
    p.add_argument(
        "--format", choices=["compact", "json", "markdown"], default="compact"
    )
    p.add_argument("--at", nargs=3, type=int)
    p.add_argument("--region", nargs=4, type=int)
    p.add_argument("--layer", type=int, default=0)
    p.add_argument("--size", nargs=2, type=int)
    p.add_argument("--type")
    p.add_argument("--dir", type=int, default=0)
    p.add_argument("--id", type=int)
    p.add_argument("--to", type=int)
    p.add_argument("--out-port", type=int, default=0)
    p.add_argument("--in-port", type=int, default=0)
    p.add_argument("--lifts", action="store_true")
    p.add_argument("--route-layers", nargs="+", type=int, choices=(0, 1, 2))
    p.add_argument("--before")
    p.add_argument(
        "--mode",
        choices=[
            "layout",
            "validation",
            "connectivity",
            "trace",
            "throughput",
            "fluid",
        ],
        default="layout",
    )
    p.add_argument("-o", "--output")
    a = p.parse_args()
    c = a.cmd
    if c == "modules":
        from cad_modules import library

        spec = read(a.file)
        data = library(spec["operation"], spec.get("rate", 180))
        print(json.dumps(data, indent=2 if a.format == "json" else None))
        return 0
    if c in ("place", "explore"):
        from cad_design import explore
        from cad_place import solve

        options = read(a.search) if a.search else {}
        if c == "place":
            if not a.spec:
                p.error("place requires --spec")
            result, best = solve(read(a.file), read(a.spec), build, **options)
        else:
            if a.spec:
                p.error("explore takes the acceptance spec as its positional file")
            result, best = explore(read(a.file), options, build)
        if best:
            code = best.pop("code")
            if a.output:
                with open(a.output, "x", encoding="utf8") as f:
                    f.write(code)
                best["file"] = a.output
            result["winner"] = best
        print(json.dumps(result, indent=2 if a.format != "compact" else None))
        return 0 if best else (2 if result["status"] == "UNKNOWN" else 1)
    if c == "feasible":
        from cad_feasible import assess

        spec = read(a.file)
        result = assess(spec)
        if a.candidate:
            if spec.get("planning"):
                raise ValueError(
                    "Candidate verification requires a plain acceptance spec"
                )
            report = verify(Board(bp.load_blueprint(a.candidate)), spec)
            result["candidate"] = report["status"]
            if report["status"] == "PASS" and not result["violations"]:
                result["status"] = "FEASIBLE"
        print(json.dumps(result, indent=2 if a.format != "compact" else None))
        return {"PROVEN_INFEASIBLE": 1, "MACRO_INFEASIBLE": 1, "UNKNOWN": 2}.get(
            result["status"], 0
        )
    b = (
        build(read(a.file), read(a.spec) if a.spec else None)
        if c == "build"
        else Board(bp.load_blueprint(a.file))
    )
    if (
        c in ("verify", "diff", "view", "fluid")
        or (c == "render" and a.mode in ("throughput", "validation", "fluid"))
    ) and not a.spec:
        p.error("--spec required")
    if c in ("build", "route", "repair", "render", "view") and not a.output:
        p.error("-o required")
    needs_id = c in ("trace", "backtrace", "route") or (
        c == "render" and a.mode == "trace"
    )
    if needs_id and (a.id is None or not 0 <= a.id < len(b.entries)):
        p.error("valid --id required")
    if c == "diff" and not a.before:
        p.error("--before required")
    if c in ("cell", "neighbors", "can-place") and a.at is None:
        p.error("--at X Y L required")
    if c == "can-place" and not a.type:
        p.error("--type required")
    if c == "free-rect" and not a.size:
        p.error("--size W H required")
    if c == "route":
        if a.to is None or not 0 <= a.to < len(b.entries):
            p.error("valid --to required")
        added = b.route(a.id, a.to, a.out_port, a.in_port, a.lifts, a.route_layers)
    if c == "repair":
        added = b.repair()
    if c in ("build", "route", "repair"):
        code = bp.encode(b.root)
        b = Board(bp.decode(code))
        if not bp.validate_blueprint(b.root)["valid"]:
            raise ValueError(bp.validate_blueprint(b.root)["errors"])
        with open(a.output, "x", encoding="utf8") as f:
            f.write(code)
    g = Graph(b)
    spec = read(a.spec) if a.spec else None
    r = verify(b, spec) if spec is not None else {}
    data = r or {"entries": len(b.entries), "missing": g.missing}
    if c == "fluid":
        data = {
            "status": r["status"],
            "diagnostics": [
                v for v in r["issues"] if v["code"].startswith(("FLUID", "MIX"))
            ],
            **r["fluid"],
        }
    if c in ("route", "repair"):
        data["added"] = added
    if c == "cell":
        data = b.cell(tuple(a.at))
    if c == "neighbors":
        data = [b.cell(step(a.at, d)) for d in range(4)]
    if c == "free-rect":
        data = b.rectangles(*a.size, a.layer)
    if c == "can-place":
        data = b.probe(a.type, a.at, a.dir)
    if c == "components":
        data = g.components()
    if c == "inspect":
        data = []
        for i, e in enumerate(b.entries):
            x, y, z = pos(e)
            if z != a.layer:
                continue
            if a.region and not (
                a.region[0] <= x <= a.region[2] and a.region[1] <= y <= a.region[3]
            ):
                continue
            data.append(
                {
                    "id": i,
                    "entry": e,
                    "ports": ports(e),
                    "fluid_ports": list(sockets(e)),
                    "feeds": sorted(g.adj[i]),
                    "sources": sorted(g.rev[i]),
                }
            )
    if c == "diff":
        old = verify(Board(bp.load_blueprint(a.before)), spec)
        data = {
            "status": r["status"],
            "added": [v for v in r["issues"] if v not in old["issues"]],
            "resolved": [v for v in old["issues"] if v not in r["issues"]],
        }
    selected = (
        walk(g.rev if c == "backtrace" else g.adj, [a.id])
        if a.id is not None
        else set()
    )
    if c in ("trace", "backtrace"):
        data = {
            "nodes": sorted(selected),
            "edges": [e for e in g.edges if e[0] in selected and e[2] in selected],
            "missing": [v for v in g.missing if v[0] in selected],
        }
    if c == "view":
        html = viewer(b, g, r)
        with open(a.output, "x", encoding="utf8") as f:
            f.write(html)
        data = {"file": a.output, "status": r["status"]}
    if c == "render":
        image = svg(b, g, a.layer, a.mode, r, selected, a.region)
        with open(a.output, "x", encoding="utf8") as f:
            f.write(image)
        data = {"file": a.output, "status": r.get("status")}
    if a.format != "json" and isinstance(data, dict) and "issues" in data:
        print(
            ("# " if a.format == "markdown" else "")
            + f"{r['status']} static {r['output']}/{r['target']} per min | {len(r['issues'])} issues"
        )
        if r["fluid"]["networks"]:
            f = r["fluid"]
            print(
                f"Fluid: {len(f['networks'])} nets | export {f['output']}/{f['target']} L/min | intake {sum(n['external_used'] for n in f['networks'])} L/min"
            )
        for row in r["issues"][:20] if a.format == "compact" else r["issues"]:
            print("-", json.dumps(row))
        if r["saturated_candidates"]:
            print("Saturated candidates", r["saturated_candidates"])
    else:
        print(json.dumps(data, ensure_ascii=True))
    return {"FAIL": 1, "UNKNOWN": 2}.get(r.get("status"), 0)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, IndexError, TypeError, OSError, RuntimeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        sys.exit(2)
