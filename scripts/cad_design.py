"""Generate parallel production banks and compare verified designs."""

from collections import defaultdict
from itertools import product
from math import ceil

from cad import Board, agent
from cad_feasible import MACHINES, TYPES, assess
from cad_geometry import match
from cad_place import METRICS, rank, solve


def bank(operation, rate, style):
    """A splitter rail and a collector rail around parallel machine rows."""
    if operation not in ("cw", "ccw", "half", "paint", "pin", "east"):
        raise NotImplementedError(f"No automatic bank for {operation}")
    t = TYPES[operation]
    n = ceil(rate / MACHINES[t]["max"])
    pitch = 2 if operation == "paint" else 1
    width = (2 if operation == "paint" else 1) if n > 1 else 0
    rows = [j * pitch for j in range(n)]
    if style == "balanced" and n > 1:
        pivot = (rows[0] + rows[-1]) // 2
        if pivot == 0:
            pivot = 1
            rows[-1] += 1
        rows = [y - pivot for y in rows]
    parts = []
    ports = {
        "i": {"kind": "in", "at": [-width, 0, 0], "face": 2},
        "o": {"kind": "out", "at": [width, 0, 0], "face": 0},
    }

    def add(x, y, ins, outs):
        e = match((x, y, 0), ins, outs)
        parts.append({"type": e["T"], "dir": e["R"], "at": [x, y, 0]})

    for j, y in enumerate(rows):
        parts.append({"type": t, "at": [0, y, 0]})
        if operation == "paint":
            ports[f"fluid{j}"] = {"kind": "fluid", "at": [0, y + 1, 0], "face": 1}
        for x in range(1, width):
            add(x, y, [2], [0])
            add(-x, y, [2], [0])
    if width:
        for y in range(min(rows), max(rows) + 1):
            incoming = 2 if y == 0 else (3 if y > 0 else 1)
            branches = (
                ([0] if y in rows else [])
                + ([3] if min(rows) < y <= 0 else [])
                + ([1] if 0 <= y < max(rows) else [])
            )
            add(-width, y, [incoming], branches)
            add(
                width,
                y,
                [2 if d == 0 else d for d in branches],
                [0 if incoming == 2 else incoming],
            )
    return {"parts": parts, "ports": ports}, min(rows), max(rows) + pitch - 1


def automatic(spec, style, levels):
    """Assign compatible edge slots, seed order-preserving placement, then search."""
    if style not in ("rail", "balanced"):
        raise ValueError(style)
    b = Board(platform=spec["platform"])
    op = spec.get("operation")
    if not op:
        raise NotImplementedError("Provide an operation or custom plan")
    plan = {
        "platform": spec["platform"],
        "items": [],
        "modules": {},
        "variables": [],
        "nets": [],
    }
    if op != "identity":
        module, low, high = bank(op, spec.get("rate", 180), style)
        plan["modules"]["lane"] = module
    fixed = set()
    fluids = defaultdict(list)
    loads = defaultdict(list)
    shared = (
        not spec.get("preserve_layer")
        and spec.get("allow_vertical_pipes", True)
        and spec.get("allow_fluid_layer_sharing", True)
    )

    def place(name, t, p, d):
        if p in fixed or p[2] not in levels:
            raise NotImplementedError(f"Unavailable port {p}")
        fixed.add(p)
        plan["items"].append({"op": "place", "id": name, "type": t, "at": p, "dir": d})

    for j, row in enumerate(spec.get("fluids", [])):
        x, y, z = row["at"]
        if op != "paint" or row["color"] != spec.get("color"):
            raise NotImplementedError("Automatic paint needs matching intake colors")
        side = agent._side_of(x, y, b.bounds)
        name = f"fluid{j}"
        place(name, "fluid_in", (x, y, z), ("ESWN".index(side) + 2) % 4)
        fluids[None if shared else z].append(name)

    def groups(kind):
        return {
            (g["side"], z): g["lanes"]
            for g in spec[kind]
            for z in g.get("layers", spec["layers"])
        }

    inputs = groups("inputs")
    outputs = groups("outputs")
    connections = []
    for (side, z), count in sorted(inputs.items()):
        direction = ("ESWN".index(side) + 2) % 4
        other = "ESWN"[direction]
        if outputs.pop((other, z), 0) != count:
            raise NotImplementedError("Need equal opposite-side lanes on each layer")
        axis = direction % 2

        def slots(face, layer=z, count=count):
            points = sorted(
                (*p, layer)
                for p in b.area
                if agent._side_of(*p, b.bounds) == face and (*p, layer) not in fixed
            )
            if len(points) < count:
                raise NotImplementedError("Insufficient free edge slots")
            if count == 1:
                return [points[(len(points) - 1) // 2]]
            return [
                points[round(j * (len(points) - 1) / (count - 1))] for j in range(count)
            ]

        starts = slots(side)
        ends = slots(other)
        for j, (src, dst) in enumerate(zip(starts, ends)):
            name = f"{side}{z}_{j}"
            a, c = "a" + name, "z" + name
            place(a, "input", src, direction)
            place(c, "output", dst, direction)
            if op == "identity":
                connections.append({"from": a, "to": c})
                continue
            # Space banks transversely, preserving lane order even after rotation.
            sign = 1 if direction in (0, 3) else -1
            span = high - low + 1
            center = (starts[0][1 - axis] + starts[-1][1 - axis]) / 2
            cross = round(
                center + (j - (count - 1) / 2) * span - sign * (low + high) / 2
            )
            mid = (src[axis] + dst[axis]) // 2
            # Fold wide banks into staggered depth bands on narrow platforms.
            transverse = b.bounds[2 * (1 - axis) : 2 * (1 - axis) + 2]
            per_band = max(1, (transverse[1] - transverse[0] - 1) // span)
            bands = ceil(count / per_band)
            if bands > 1:
                band = j % bands
                across = ceil((count - band) / bands)
                cross = round(
                    center
                    + (j // bands - (across - 1) / 2) * span
                    - sign * (low + high) / 2
                )
                step = (abs(dst[axis] - src[axis]) - 1) / bands
                mid = round(min(src[axis], dst[axis]) + 0.5 + (band + 0.5) * step)
            mirror = False
            if op == "paint" and span == 2 and style == "balanced":
                mirror = (j % 2 == 1) == (sign == 1)
                cross = src[1 - axis]
            preferred = (mid, cross, z) if axis == 0 else (cross, mid, z)
            offsets = [(*p, z) for p in sorted(b.area)]
            plan["variables"].append(
                {
                    "module": "lane",
                    "id": name,
                    "preferred": preferred,
                    "offsets": offsets,
                    "transforms": [{"rotation": direction, "mirror": mirror}],
                }
            )
            connections.extend(
                [{"from": a, "to": name + ".i"}, {"from": name + ".o", "to": c}]
            )
            for key, port in module["ports"].items():
                if port["kind"] == "fluid":
                    loads[None if shared else z].append(name + "." + key)
    if outputs or not connections:
        raise NotImplementedError("Unsupported interface")
    lifts = (
        not spec.get("preserve_layer")
        and spec.get("allow_internal_lifts", True)
        and len(levels) > 1
    )
    plan["nets"].append(
        {
            "op": "bundle",
            "nets": connections,
            "layers": levels,
            "lifts": lifts,
            "attempts": 4,
        }
    )
    if set(fluids) != set(loads):
        raise NotImplementedError("Missing or unused paint supply")
    for key, consumers in loads.items():
        plan["nets"].append(
            {
                "op": "pipe_tree",
                "sources": fluids[key],
                "consumers": consumers,
                "layers": levels,
                "allow_vertical": len(levels) > 1,
            }
        )
    return plan


def explore(spec, options, build):
    if set(options) - {
        "platforms",
        "layer_sets",
        "styles",
        "router",
        "plans",
        "priority",
        "budget",
    }:
        raise ValueError("Unknown exploration option")
    priority = options.get("priority", METRICS)
    budgets = options.get("budget", {})
    if set(budgets) - {"nodes", "routes", "solutions", "domain_limit"}:
        raise ValueError("Unknown budget field")
    platforms = options.get("platforms", [spec["platform"]])
    sets = options.get("layer_sets", [spec["layers"]])
    from cad_synthesis import infer, synthesize

    styles = options.get("styles", [] if "plans" in options else None)
    router = options.get("router", {})
    if set(router) - {"backend", "seeds", "steps", "workers", "polish", "lift_cost"}:
        raise ValueError("Unknown router field")
    if not priority or not set(priority) <= set(METRICS):
        raise ValueError("Invalid priorities")
    if (
        not platforms
        or not sets
        or any(
            not zs or not set(zs) <= set(spec["layers"]) or len(set(zs)) != len(zs)
            for zs in sets
        )
    ):
        raise ValueError("Invalid platform or layer search space")
    ranked = []
    unresolved = []
    best = None
    bounds = {}

    def evaluate(scope, plan, target):
        nonlocal best
        if plan is None:
            report, candidate = synthesize(
                target, scope["layers"], priority, budgets, router
            )
        else:
            if router:

                def configure(net):
                    if net["op"] != "bundle":
                        return net
                    return {
                        **net,
                        "backend": router.get("backend", net.get("backend", "auto")),
                        "router": {
                            **net.get("router", {}),
                            **{k: v for k, v in router.items() if k != "backend"},
                        },
                    }

                plan = {
                    **plan,
                    "nets": [configure(net) for net in plan.get("nets", [])],
                    "items": [configure(net) for net in plan["items"]],
                }
            report, candidate = solve(
                plan,
                target,
                build,
                priority=priority,
                levels=scope["layers"],
                **budgets,
            )
        if candidate:
            ranked.append(
                {
                    **scope,
                    **report,
                    "metrics": candidate["metrics"],
                    "output": candidate["output"],
                }
            )
            if best is None or rank(candidate, priority) < rank(best, priority):
                best = candidate
        else:
            unresolved.append({**scope, **report})

    plans = options.get("plans", {})
    if any(plan["platform"] not in platforms for plan in plans.values()):
        raise ValueError("Custom plan outside permitted platforms")
    if not plans and styles == []:
        raise ValueError("No topologies requested")
    for platform in platforms:
        target = {**spec, "platform": platform}
        bounds[platform] = assess(target)
        if bounds[platform]["violations"]:
            unresolved.append(
                {
                    "platform": platform,
                    "status": "PROVEN_INFEASIBLE",
                    "violations": bounds[platform]["violations"],
                }
            )
            continue
        choices = (
            styles
            if styles is not None
            else (["paired"] if infer(target) else ["rail", "balanced"])
        )
        for levels, style in product(sets, choices):
            scope = {"platform": platform, "layers": levels, "topology": style}
            try:
                plan = None if style == "paired" else automatic(target, style, levels)
            except NotImplementedError as exc:
                unresolved.append({**scope, "status": "UNKNOWN", "reason": str(exc)})
                continue
            evaluate(scope, plan, target)
        for name, plan in plans.items():
            if plan["platform"] == platform:
                for levels in sets:
                    evaluate(
                        {"platform": platform, "layers": levels, "topology": name},
                        plan,
                        target,
                    )
    ranked.sort(key=lambda r: rank(r, priority))
    status = (
        "FEASIBLE"
        if best
        else (
            "PROVEN_INFEASIBLE"
            if all(r["violations"] for r in bounds.values())
            else "UNKNOWN"
        )
    )
    return {
        "status": status,
        "priority": priority,
        "bounds": bounds,
        "ranked": ranked,
        "unresolved": unresolved,
    }, best
