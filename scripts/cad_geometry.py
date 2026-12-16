"""Compile directed grid paths from catalog port geometry."""

import itertools
from collections import defaultdict
from functools import cache

import bp_agent as agent
from bp_agent import bp


@cache
def catalog():
    parts = {}
    moves = defaultdict(list)
    cat = bp.get_catalog()
    for t in sorted(cat.internal_variants):
        if not t.startswith(("BeltDefault", "Lift1", "Lift2", "Splitter", "Merger")):
            continue
        for r in range(4):
            ins, outs = agent.abs_belt_ports({"T": t, "R": r}, cat)
            if not ins or not outs:
                continue
            dz = outs[0][0][2]
            if any(p != (0, 0, 0) for p, d in ins) or any(
                p != (0, 0, dz) for p, d in outs
            ):
                continue
            incoming = frozenset(d for p, d in ins)
            outgoing = frozenset(d for p, d in outs)
            key = incoming, outgoing, dz
            if key in parts:
                continue
            parts[key] = t, r
            if len(ins) == len(outs) == 1:
                travel = (ins[0][1] + 2) % 4
                leave = outs[0][1]
                cost = (8 if dz else 1) + (leave != travel)
                moves[travel].append((t, r, leave, dz, cost))
    return parts, moves


def match(p, ins, outs, dz=0):
    key = frozenset(ins), frozenset(outs), dz
    part = catalog()[0].get(key)
    if not part:
        raise ValueError(
            f"No belt part at {p}: inputs {sorted(ins)}, outputs {sorted(outs)}, layer change {dz}"
        )
    t, r = part
    return {"T": t, "R": r, "X": p[0], "Y": p[1], "L": p[2]}


def point(p):
    if len(p) != 3 or any(type(v) is not int for v in p) or not 0 <= p[2] <= 2:
        raise ValueError(f"Expected integer (x,y,layer) with layer 0..2: {p}")
    return tuple(p)


def expand(points):
    if len(points) < 2:
        raise ValueError("Need at least two waypoints")
    cells = [point(points[0])]
    for target in points[1:]:
        dst = point(target)
        start = cells[-1]
        axes = [i for i in range(3) if dst[i] != start[i]]
        if len(axes) != 1:
            raise ValueError(f"Expected one axis per segment: {start} -> {dst}")
        axis = axes[0]
        if axis == 2:
            cells.append(dst)
        else:
            delta = dst[axis] - start[axis]
            for n in range(1, abs(delta) + 1):
                p = list(start)
                p[axis] += n if delta > 0 else -n
                cells.append(tuple(p))
    if len(set(cells)) != len(cells):
        raise ValueError("Path revisits a cell")
    return cells


def compile_paths(paths):
    # Only explicitly grouped paths may share pieces. A lift consumes both
    # endpoint cells, but its output face lives on the destination layer.
    faces = defaultdict(lambda: (set(), set()))
    destinations = {}
    origins = {}
    directions = {v: k for k, v in agent.DIR_VEC.items()}
    for item in paths:
        if not isinstance(item, dict):
            item = {"points": item}
        cells = expand(item["points"])
        for p in cells:
            faces.setdefault(p, (set(), set()))
        first = last = None
        for a, b in itertools.pairwise(cells):
            if a[2] != b[2]:
                if (
                    a in origins
                    or b in destinations
                    or destinations.get(a, b) != b
                    or origins.get(b, a) != a
                ):
                    raise ValueError(f"Conflicting lifts at {a} -> {b}")
                destinations[a] = b
                origins[b] = a
                continue
            d = directions[b[0] - a[0], b[1] - a[1]]
            if first is None:
                first = d
            last = d
            faces[a][1].add(d)
            faces[b][0].add((d + 2) % 4)
        if first is None and ("entry" not in item or "exit" not in item):
            raise ValueError(
                "Vertical-only path requires entry and exit travel directions"
            )
        faces[cells[0]][0].add((bp.parse_direction(item.get("entry", first)) + 2) % 4)
        faces[cells[-1]][1].add(bp.parse_direction(item.get("exit", last)))
    if not faces:
        raise ValueError("Empty belt network")
    result = []
    for p, (ins, outs) in faces.items():
        if p in origins:
            if ins:
                raise ValueError(f"Extra input at lift exit {p}")
            continue
        q = destinations.get(p, p)
        if p in destinations and outs:
            raise ValueError(f"Extra output at lift entrance {p}")
        result.append(match(p, ins, faces[q][1], q[2] - p[2]))
    return result
