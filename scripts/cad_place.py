"""Finite-domain macro placement with exact footprint pruning and routed leaves."""

from collections import Counter, defaultdict
from heapq import heappop, heappush
from itertools import count

from cad import Board, bp, ports, step
from cad_geometry import point
from cad_native import Congestion
from cad_verify import verify

METRICS = (
    "platform_cells",
    "layers",
    "occupied",
    "lifts",
    "pipes",
    "belts",
    "parts",
    "turns",
)


def metrics(b):
    types = [e["T"] for e in b.entries]
    return {
        "platform_cells": len(b.area),
        "layers": len({p[2] for p in b.occ}),
        "occupied": len(b.occ),
        "parts": len(types),
        "lifts": sum(t.startswith("Lift") for t in types),
        "pipes": sum(t.startswith("Pipe") for t in types),
        "belts": sum(t.startswith("BeltDefault") for t in types),
        "turns": sum(t.startswith("BeltDefaultLeft") for t in types),
    }


def rank(candidate, priority):
    return tuple(candidate["metrics"][k] for k in priority)


def box(bounds):
    lo, hi = map(point, bounds)
    if any(a > b for a, b in zip(lo, hi)):
        raise ValueError("Inverted window")
    return lambda p: all(a <= v <= b for a, v, b in zip(lo, p, hi))


def access_cells(origin, exposed, links):
    """A fixed-pair connection needs its two first cells unless already adjacent.

    These cells participate in placement conflicts only. The router must still
    be able to occupy them. A one-cell route can use the same cell at both ends.
    """
    used = set()
    for key, (anchor, face) in links:
        port = exposed[key]
        p = tuple(a + b for a, b in zip(origin, port["at"]))
        d = port["face"]
        q = step(p, d)
        if q == anchor and (d + 2) % 4 == face:
            continue
        required = {q, step(anchor, face)}
        if not used.isdisjoint(required):
            return None
        used.update(required)
    return used


def domain(row, modules, free, cache, limit, links):
    """Compile each orientation once, then translate all occupied/reserved cells."""
    if set(row) - {"id", "module", "transforms", "offsets", "preferred", "box"}:
        raise ValueError(f"Unknown placement field in {row}")
    offsets = list(map(point, row["offsets"])) if "offsets" in row else sorted(free)
    inside = box(row["box"]) if "box" in row else None
    preferred = point(row["preferred"]) if "preferred" in row else None
    transforms = row.get("transforms", [{}])
    if len(offsets) * len(transforms) > limit:
        return None
    choices = []
    for transform in transforms:
        if set(transform) - {"rotation", "mirror", "layers"}:
            raise ValueError(transform)
        ground_only = any(
            bp.get_catalog().resolve_building(part["type"]) in bp.GROUND_ONLY
            for part in modules[row["module"]].get("parts", [])
        )
        if ground_only and transform.get("layers", [0, 1, 2])[0] != 0:
            continue
        key = (
            row["module"],
            transform.get("rotation", 0),
            transform.get("mirror", False),
            tuple(transform.get("layers", [0, 1, 2])),
        )
        if key not in cache:
            local = Board({"BP": {"$type": "Building", "Entries": []}})
            inst = local.macro(modules[row["module"]], **transform)
            cells = inst["occupied"] + inst["reserved"]
            if not inst["occupied"]:
                raise ValueError("Empty macro")
            cache[key] = cells, inst["ports"]
        footprint, exposed = cache[key]
        for origin in offsets:
            x, y, z = origin
            if ground_only and z:
                continue
            cells = [(x + i, y + j, z + k) for i, j, k in footprint]
            if not free.issuperset(cells) or (inside and not all(map(inside, cells))):
                continue
            access = access_cells(origin, exposed, links)
            if (
                access is None
                or not access.isdisjoint(cells)
                or not free.issuperset(access)
            ):
                continue
            cells.extend(sorted(access))
            item = {
                "op": "macro",
                "module": row["module"],
                "id": row["id"],
                "offset": origin,
                **transform,
            }
            distance = (
                sum(abs(a - b) for a, b in zip(origin, preferred)) if preferred else 0
            )
            choices.append((distance, item, cells))
    return sorted(choices, key=lambda c: c[0])


def placements(domains, stats, budget):
    """Minimum remaining values, forward checking and least-constraining ties.

    Each cell indexes a bitset of conflicting placements for each variable.
    One assignment removes all intersecting candidates in a single pass.
    """
    conflicts = defaultdict(dict)
    for name, choices in domains.items():
        for j, (_, _, cells) in enumerate(choices):
            for p in cells:
                mask = conflicts[p]
                mask[name] = mask.get(name, 0) | (1 << j)
    # Lazy best-first enumeration. Keep one sibling continuation per expanded
    # node, so a large translation domain does not flood the frontier. The
    # lower bound is displacement from preferred anchors, not final route cost.
    frontier = []
    serial = count()

    def enqueue(active, chosen, cost, dive=False):
        if not all(active.values()):
            stats["pruned"] += 1
            return
        bound = cost
        for name, mask in active.items():
            first = (mask & -mask).bit_length() - 1
            bound += domains[name][first][0]
        # Finish a promising assignment before comparing the remaining siblings.
        # Without a dive, a dense instance can consume every node on prefixes.
        heappush(
            frontier,
            (-1 if dive else bound, -len(chosen), next(serial), cost, active, chosen),
        )

    enqueue({k: (1 << len(v)) - 1 for k, v in domains.items()}, [], 0)
    while frontier:
        _, _, _, cost, active, chosen = heappop(frontier)
        if not active:
            yield chosen
            continue
        if stats["nodes"] >= budget:
            stats["stop"] = "nodes"
            return
        name = min(active, key=lambda k: active[k].bit_count())
        mask = active[name]
        options = []
        remaining = mask
        for _ in range(12):
            if not remaining:
                break
            bit = remaining & -remaining
            remaining -= bit
            dist, item, cells = domains[name][bit.bit_length() - 1]
            blocked = Counter()
            for p in cells:
                for other, bits in conflicts[p].items():
                    if other != name and other in active:
                        blocked[other] |= bits
            removed = sum((bits & active[k]).bit_count() for k, bits in blocked.items())
            options.append((dist, removed, bit, item, blocked))
        dist, _, bit, item, blocked = min(options)
        stats["nodes"] += 1
        nxt = {k: v & ~blocked[k] for k, v in active.items() if k != name}
        enqueue(nxt, chosen + [item], cost + dist, dive=True)
        if mask != bit:
            enqueue({**active, name: mask - bit}, chosen, cost)


def feedback_search(domains, stats, budget, feedback):
    """Interleave full search with one-variable repairs around congested cells."""
    seen = set()
    lookup = {
        id(item): cells for choices in domains.values() for _, item, cells in choices
    }

    def signature(items):
        return tuple(sorted(map(id, items)))

    for items in placements(domains, stats, budget):
        if signature(items) in seen:
            continue
        seen.add(signature(items))
        feedback.clear()
        yield items
        if not feedback or not items:
            continue
        hot = tuple(feedback)

        def pressure(item, hot=hot):
            return sum(
                1
                / (
                    1
                    + min(
                        sum(abs(a - b) for a, b in zip(p, q)) for p in lookup[id(item)]
                    )
                )
                for q in hot
            )

        # Only re-place the module most implicated by the last failed route.
        selected = max(items, key=pressure)
        frozen = [i for i in items if i is not selected]
        occupied = {p for item in frozen for p in lookup[id(item)]}

        def score(choice):
            cost, item, _ = choice
            return (pressure(item), cost)

        alternatives = [
            choice
            for choice in domains[selected["id"]]
            if occupied.isdisjoint(choice[2])
            and signature(frozen + [choice[1]]) not in seen
        ]
        if alternatives and stats["nodes"] < budget:
            repair = frozen + [min(alternatives, key=score)[1]]
            stats["nodes"] += 1
            stats["repairs"] += 1
            seen.add(signature(repair))
            yield repair


def solve(
    plan,
    spec,
    build,
    *,
    nodes=5000,
    routes=32,
    solutions=1,
    domain_limit=20000,
    priority=METRICS,
    levels=None,
):
    if any(
        type(n) is not int or n < 1 for n in (nodes, routes, solutions, domain_limit)
    ):
        raise ValueError("Positive integer search budgets required")
    if not priority or not set(priority) <= set(METRICS):
        raise ValueError("Invalid priorities")
    if spec["platform"] != plan["platform"]:
        raise ValueError("Platform mismatch")
    base = {k: v for k, v in plan.items() if k not in ("variables", "window", "nets")}
    board = build(base, spec)
    allowed = set(spec["layers"] if levels is None else levels)
    if not allowed <= set(spec["layers"]):
        raise ValueError("Search outside permitted layers")
    if any(
        e["op"] not in ("route", "pipe", "pipe_tree", "bundle")
        for e in plan.get("nets", [])
    ):
        raise ValueError("Only connections allowed in nets")
    if not allowed or not allowed <= {0, 1, 2}:
        raise ValueError("Invalid layers")
    region = {(*xy, z) for xy in board.area for z in allowed}
    fixed = list(base["items"])
    if allowed != set(spec["layers"]):
        fixed.append(
            {
                "op": "reserve",
                "cells": [
                    (*xy, z)
                    for xy in sorted(board.area)
                    for z in sorted(set(spec["layers"]) - allowed)
                ],
            }
        )
    if "window" in plan:
        inside = box(plan["window"])
        outside = sorted(p for p in region if not inside(p))
        fixed.append({"op": "reserve", "cells": outside})
        region.difference_update(outside)
    free = region - board.reserved - board.occ.keys()
    domains = {}
    cache = {}
    anchors = {e["id"]: e["at"] for e in fixed if e["op"] == "place"}
    targets = defaultdict(list)
    links = defaultdict(list)
    endpoints = {
        e["id"]: ports(board.probe(e["type"], e["at"], e.get("dir", 0))["entry"])
        for e in fixed
        if e["op"] == "place"
    }
    for net in plan.get("nets", []):
        for link in net.get("nets", [net]):
            if "from" in link and "to" in link:
                for a, b in (("from", "to"), ("to", "from")):
                    if link[b] in anchors:
                        name, _, key = link[a].rpartition(".")
                        targets[name].append(anchors[link[b]])
                        if (
                            key
                            and net["op"] in ("bundle", "route")
                            and not net.get("exchange")
                        ):
                            is_source = b == "from"
                            port = link.get("out" if is_source else "in", 0)
                            links[name].append(
                                (key, endpoints[link[b]][int(is_source)][port])
                            )
    capped = []
    for row in plan.get("variables", []):
        name = row["id"]
        if name in domains or any(e.get("id") == name for e in fixed):
            raise ValueError(f"Duplicate id {name}")
        if "preferred" not in row and targets[name]:
            center = [round(sum(axis) / len(axis)) for axis in zip(*targets[name])]
            row = {**row, "preferred": center}
        domains[name] = domain(
            row, plan["modules"], free, cache, domain_limit, links[name]
        )
        if domains[name] is None:
            capped.append(name)
    stats = {"nodes": 0, "pruned": 0, "routes": 0, "verified": 0, "stop": None}
    report = {
        "budget": {
            "nodes": nodes,
            "routes": routes,
            "solutions": solutions,
            "domain_limit": domain_limit,
        },
        "domains": {k: len(v) if v is not None else None for k, v in domains.items()},
        "stats": stats,
        "window": plan.get("window"),
        "platform": spec["platform"],
        "search_layers": sorted(allowed),
        "priority": priority,
        "failures": {},
    }
    if capped:
        stats["stop"] = "domain_limit"
        report.update(status="UNKNOWN", capped=capped)
        return report, None
    best = None
    failures = Counter()
    feedback = []
    stats["repairs"] = 0
    for items in feedback_search(domains, stats, nodes, feedback):
        if stats["routes"] >= routes:
            stats["stop"] = "routes"
            break
        stats["routes"] += 1
        concrete = {**base, "items": fixed + items, "nets": plan.get("nets", [])}
        try:
            built = build(concrete, spec)
            if any(p[2] not in allowed for p in built.occ):
                failures["Outside search layers"] += 1
                continue
            code = bp.encode(built.root)
            reloaded = Board(bp.decode(code))
            r = verify(reloaded, spec)
        except Congestion as exc:
            feedback[:] = exc.report["hot"][:12]
            failures[str(exc)[:200]] += 1
            continue
        except (ValueError, IndexError, NotImplementedError) as exc:
            failures[str(exc)[:200]] += 1
            continue
        if r["status"] != "PASS":
            failures[",".join(sorted({i["code"] for i in r["issues"]}))] += 1
            continue
        stats["verified"] += 1
        candidate = {
            "metrics": metrics(reloaded),
            "output": r["output"],
            "target": r["target"],
            "warnings": r["warnings"],
            "plan": concrete,
            "spec": spec,
            "code": code,
        }
        if best is None or rank(candidate, priority) < rank(best, priority):
            best = candidate
        if stats["verified"] >= solutions:
            stats["stop"] = "solutions"
            break
    report["failures"] = dict(failures.most_common(5))
    stats["stop"] = stats["stop"] or "exhausted"
    report["status"] = (
        "FEASIBLE"
        if best
        else (
            "MACRO_INFEASIBLE"
            if not stats["routes"] and stats["stop"] == "exhausted"
            else "UNKNOWN"
        )
    )
    return report, best
