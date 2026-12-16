"""Necessary bounds for an unrotated platform. No placement claims from area."""

from collections import Counter
from math import ceil

from cad import ALIASES, CAT, CCW, CW, HALF, Board, agent, tiles
from cad_flow import MACHINES
from cad_geometry import point

TYPES = {
    "cw": CW,
    "ccw": CCW,
    "half": HALF,
    "paint": ALIASES["painter"],
    "crystal": "CrystalGeneratorDefaultInternalVariant",
    "pin": "PinPusherDefaultInternalVariant",
    "east": "CutterHalfInternalVariant",
    "west": "CutterDefaultInternalVariant",
    "cut": "CutterDefaultInternalVariant",
}


def packing(groups, free, budget):
    """One explicit candidate footprint per group. None means budget exhausted."""
    groups = sorted(groups, key=len)

    def visit(i, used):
        nonlocal budget
        if i == len(groups):
            return []
        for candidate in groups[i]:
            if budget <= 0:
                return None
            budget -= 1
            cells = set(map(point, candidate))
            if not cells:
                raise ValueError("Empty footprint")
            if cells <= free and cells.isdisjoint(used):
                rest = visit(i + 1, used | cells)
                if rest is None:
                    return None
                if rest is not False:
                    return [candidate, *rest]
        return False

    return visit(0, set())


def assess(spec):
    b = Board(platform=spec["platform"])
    _, limits, bounds = agent._platform_notches(CAT.island(spec["platform"]))
    layers = set(spec["layers"])
    rate = spec.get("rate", 180)
    if (
        not layers
        or not layers <= {0, 1, 2}
        or len(layers) != len(spec["layers"])
        or not 0 < rate <= 180
    ):
        raise ValueError("Invalid layers or rate")
    options = spec.get("planning", {})
    if set(options) - {"single_pass", "packing", "budget", "reserved"}:
        raise ValueError("Unknown planning option")
    single = options.get("single_pass", False)
    if type(single) != bool:
        raise ValueError("single_pass must be boolean")
    reserved = set(map(point, options.get("reserved", [])))
    if any(p[:2] not in b.area or p[2] not in layers for p in reserved):
        raise ValueError("Invalid reserved cell")
    counts = Counter()
    errors = []
    evidence = []

    def bound(label, demand, capacity, required=True):
        evidence.append(
            {
                "bound": label,
                "demand": demand,
                "capacity": capacity,
                "required": required,
            }
        )
        if required and demand > capacity + 1e-8:
            errors.append(label)

    for kind in ("inputs", "outputs"):
        for row in spec[kind]:
            for z in row.get("layers", sorted(layers)):
                key = (kind, row["side"], z)
                if (
                    key in counts
                    or z not in layers
                    or row["side"] not in list("ESWN")
                    or type(row["lanes"]) != int
                    or row["lanes"] < 1
                ):
                    raise ValueError(row)
                counts[key] = row["lanes"]
    fixed = set()
    supply = Counter()
    for row in spec.get("fluids", []):
        p = point(row["at"])
        x, y, z = p
        side = agent._side_of(x, y, bounds)
        amount = row.get("rate", 1800)
        if not 0 < amount <= 1800 or row["color"] not in list("rgbcmyw"):
            raise ValueError(row)
        if (
            p in reserved
            or p in fixed
            or z not in layers
            or (x, y) not in b.area
            or side not in list("ESWN")
        ):
            errors.append(f"Invalid physical fluid position {p}")
        fixed.add(p)
        counts["fluids", side, z] += 1
        supply[z] += amount
    for z in sorted(layers):
        for side in "ESWN":
            bound(
                f"{side} L{z} ports",
                sum(counts[k, side, z] for k in ("inputs", "outputs", "fluids")),
                limits[side],
            )
    op = spec.get("operation", "identity")
    t = "StackerStraightInternalVariant" if op == "stack" else TYPES.get(op)
    if single and op not in ("identity", *TYPES):
        raise ValueError(op)
    machine = MACHINES[t] if t else {}
    size = len(tiles({"T": t})) if t else 0

    def lanes(kind, zs, sides="ESWN"):
        return sum(counts[kind, d, z] for z in zs for d in sides)

    isolated = spec.get("preserve_layer") or not spec.get("allow_internal_lifts", True)
    budgets = []
    for zs in [[z] for z in sorted(layers)] if isolated else [sorted(layers)]:
        total = lanes("outputs", zs) * rate
        # Each cutter cycle yields one west and one east half.
        feed = total / 2 if op == "cut" else total
        n = ceil(feed / machine["max"]) if t else 0
        fluid = total * (machine.get("fluid_in_max") or 0) / machine["max"] if t else 0
        budgets.append(
            {
                "layers": zs,
                "items_per_min": total,
                "machine": t,
                "count": n,
                "machine_cells": n * size,
                "liters_per_min": fluid,
                "receivers": ceil(fluid / 1800),
            }
        )
        if op == "stack":
            budgets[-1]["alternatives"] = {
                v: ceil(total / MACHINES[v]["max"])
                for v in (
                    "StackerStraightInternalVariant",
                    "StackerDefaultInternalVariant",
                )
            }
        ports = sum(lanes(k, zs) for k in ("inputs", "outputs", "fluids"))
        available = [(*xy, z) for z in zs for xy in b.area if (*xy, z) not in reserved]
        bound(f"{zs} port cells", ports, len(available))
        bound(f"{zs} area", ports + n * size, len(available), single)
        bound(f"{zs} feed", feed, lanes("inputs", zs) * rate, single)
        if isolated and (
            spec.get("preserve_layer")
            or not spec.get("allow_fluid_layer_sharing", True)
        ):
            bound(f"{zs} fluid upper bound", fluid, sum(supply[z] for z in zs), single)
        # Opposite-edge transport after allowing every other inlet to serve local demand.
        for axis, pair in enumerate(("WE", "NS")):
            widths = Counter({p[axis]: 0 for p in b.area})
            widths.update(p[axis] for p in available)
            for side in pair:
                opposite = pair.replace(side, "")
                crossing = max(
                    0,
                    lanes("outputs", zs, side) / (2 if op == "cut" else 1)
                    - lanes("inputs", zs)
                    + lanes("inputs", zs, opposite),
                )
                bound(
                    f"{zs} cut toward {side}",
                    crossing * rate,
                    min(widths.values()) * 180,
                    single,
                )
    bound(
        "external fluid upper bound",
        sum(v["liters_per_min"] for v in budgets),
        sum(supply.values()),
        single,
    )
    status = "PROVEN_INFEASIBLE" if errors else "UNKNOWN"
    fit = None
    if not errors and "packing" in options:
        free = {(*xy, z) for xy in b.area for z in layers} - fixed - reserved
        fit = packing(options["packing"], free, options.get("budget", 10000))
        if fit is False:
            status = "MACRO_INFEASIBLE"
    return {
        "status": status,
        "violations": errors,
        "bounds": evidence,
        "budgets": budgets,
        "packing": fit,
        "assumptions": "Single pass budgets use one specified operation per output. Fluid ports counted as potential sources, pipe trunks unlimited.",
    }
