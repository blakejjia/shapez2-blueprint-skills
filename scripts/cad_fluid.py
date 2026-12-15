"""Bidirectional pipe nets, separate mixer sockets and shared fluid budgets."""

from collections import defaultdict

from cad import bp, pos, step

RECEIVER = "FluidPortReceiverInternalVariant"
SENDER = "FluidPortSenderInternalVariant"
PIPE = "PipeForwardInternalVariant"
LEFT = "PipeLeftInternalVariant"
JUNCTION = "PipeJunctionInternalVariant"
CROSS = "PipeCrossInternalVariant"
PARTS = {
    PIPE: (2, 0),
    LEFT: (2, 3),
    LEFT + "Mirrored": (2, 1),
    JUNCTION: (0, 1, 3),
    CROSS: (0, 1, 2, 3),
}
COLORS = "rgbcmyw"


def sockets(e):
    """Yield socket name, cell and outward direction. Same name = shared volume."""
    t = e["T"]
    r = e.get("R", 0)
    x, y, z = pos(e)
    sign = -1 if t.endswith("Mirrored") else 1

    def socket(name, d, dx=0, dy=0, dz=0):
        u, v = bp.rotate_offset_cw(dx, dy * sign, r)
        return name, (x + u, y + v, z + dz), (r + d * sign) % 4

    if t in PARTS:
        for d in PARTS[t]:
            yield socket("pipe", d * sign)
    elif t.startswith(("PipeUp", "Pipe2Up")) and "InternalVariant" in t:
        yield socket("pipe", 2)
        yield socket(
            "pipe",
            2 if "Backward" in t else 3 if "Left" in t else 0,
            dz=2 if t.startswith("Pipe2") else 1,
        )
    elif t == RECEIVER:
        yield socket("source", 0)
    elif t == SENDER:
        yield socket("sink", 2)
    elif t.startswith("PainterDefault"):
        for d in (0, 1, 2):
            yield socket("paint", d, dy=1)
    elif t.startswith("CrystalGeneratorDefault"):
        yield socket("crystal", 2, dy=1)
    elif t.startswith("MixerDefault"):
        yield socket("a", 2)
        yield socket("b", 2, dy=-1)
        yield socket("mix", 0, dx=2)


def mix(a, b):
    if a == b and a != "w":
        return a
    pair = "".join(sorted((a, b)))
    if "w" in pair:
        return None
    return {
        "gr": "y",
        "bg": "c",
        "br": "m",
        "mr": "r",
        "ry": "r",
        "cg": "g",
        "gy": "g",
        "bc": "b",
        "bm": "b",
    }.get(pair, "w")


def networks(board):
    faces = {}
    parent = {}

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    for i, e in enumerate(board.entries):
        for name, p, d in sockets(e):
            k = i, name
            parent[k] = k
            faces[p, d] = k
    edges = []
    for (p, d), k in faces.items():
        other = faces.get((step(p, d), (d + 2) % 4))
        if other and k < other:
            parent[find(k)] = find(other)
            edges.append((k, other))
    groups = defaultdict(list)
    for k in parent:
        groups[find(k)].append(k)
    return list(groups.values()), edges


def analyze(board, spec, issue):
    groups, edges = networks(board)
    index = {k: n for n, group in enumerate(groups) for k in group}
    entries = board.entries
    names = {i for i, k in index}
    config = {}
    for row in spec.get("fluids", []):
        if (
            set(row) - {"at", "color", "rate"}
            or row["color"] not in list(COLORS)
            or not 0 < row.get("rate", 1800) <= 1800
        ):
            raise ValueError(row)
        p = tuple(row["at"])
        i = board.occ.get(p)
        if i in config or i is None or entries[i]["T"] not in (RECEIVER, SENDER):
            raise ValueError(f"Invalid or duplicate fluid port {p}")
        config[i] = row
    nets = []
    colors = [set() for group in groups]
    limits = {}
    rows = []
    outputs = {}
    mixers = []
    for n, group in enumerate(groups):
        coeff = defaultdict(float)
        supply = 0
        demand = 0
        sources = []
        loads = []
        for i, k in group:
            if k in ("source", "sink"):
                if board.platform:
                    x, y, _ = pos(entries[i])
                    x0, x1, y0, y1 = board.bounds
                    face = (entries[i].get("R", 0) + (2 if k == "source" else 0)) % 4
                    if not (x == x1, y == y1, x == x0, y == y0)[face]:
                        issue("FLUID_PORT_SIDE", i)
                row = config.get(i)
                if not row:
                    issue(
                        "FLUID_UNVERIFIED",
                        i,
                        True,
                        hint="Declare port at, rate and color in fluids",
                    )
                rate = (row or {}).get("rate", 1800)
                if k == "source":
                    supply += rate
                    sources.append(i)
                    if row:
                        colors[n].add(row["color"])
                else:
                    limits[i] = outputs[i] = rate
                    coeff[i] += 1
                    demand += rate
                    loads.append(i)
            elif k == "mix":
                limits[i] = 900
                coeff[i] -= 1
                mixers.append(i)
                sources.append(i)
            elif k in ("a", "b"):
                coeff[i] += 0.5
                demand += 450
                loads.append(i)
            elif k in ("paint", "crystal"):
                coeff[i] += 10 if k == "paint" else 20
                demand += 450 if k == "paint" else 600
                loads.append(i)
        if not sources:
            issue("FLUID_NO_SOURCE", group[0][0], network=n)
        if not loads:
            issue("FLUID_NO_LOAD", group[0][0], network=n)
        rows.append((dict(coeff), supply))
        nets.append(
            {
                "id": n,
                "members": group,
                "sources": sources,
                "loads": loads,
                "external_capacity": supply,
                "installed_demand": demand,
            }
        )
    pending = set(mixers)
    while pending:
        before = len(pending)
        for i in sorted(pending):
            a, b, c = [index[i, k] for k in ("a", "b", "mix")]
            if c in (a, b):
                issue("FLUID_FEEDBACK", i)
            if len(colors[a]) == len(colors[b]) == 1:
                color = mix(next(iter(colors[a])), next(iter(colors[b])))
                if color:
                    colors[c].add(color)
                else:
                    issue("MIX_UNKNOWN", i, True)
                pending.remove(i)
        if len(pending) == before:
            break
    for i in pending:
        issue("MIX_UNRESOLVED", i, True)
    machine_colors = {}
    for n, group in enumerate(groups):
        color = next(iter(colors[n])) if len(colors[n]) == 1 else None
        nets[n]["color"] = color
        if len(colors[n]) > 1:
            issue("FLUID_CONFLICT", group[0][0], network=n, colors=sorted(colors[n]))
        for i, k in group:
            if k in ("paint", "crystal", "sink"):
                machine_colors[i] = color
                expected = (
                    config.get(i, {}).get("color") if k == "sink" else spec.get("color")
                )
                if expected and color and expected != color:
                    issue("FLUID_COLOR", i, expected=expected, actual=color)
    return {
        "nets": nets,
        "edges": edges,
        "rows": rows,
        "limits": limits,
        "outputs": outputs,
        "colors": machine_colors,
        "ids": names,
    }


def summarize(model, flows, issue):
    for net, (row, supply) in zip(model["nets"], model["rows"]):
        load = sum(v * flows.get(i, 0) for i, v in row.items() if v > 0)
        produced = sum(-v * flows.get(i, 0) for i, v in row.items() if v < 0)
        net.update(used=load, mixed=produced, external_used=max(0, load - produced))
        if load >= supply + produced - 1e-6 and load < net["installed_demand"]:
            net["at_limit"] = True
    for i, target in model["outputs"].items():
        if flows.get(i, 0) < target - 1e-6:
            issue("FLUID_UNDER", i, actual=flows.get(i, 0), expected=target)
    return {
        "networks": model["nets"],
        "edges": model["edges"],
        "target": sum(model["outputs"].values()),
        "output": sum(flows.get(i, 0) for i in model["outputs"]),
    }


def route_pipe(board, a, b, out=0, inp=0):
    """Connect two exposed faces by a shortest free planar path. No implicit tees."""
    from collections import deque

    if not board.area:
        raise ValueError("Need a bounded platform")
    _, src, d = list(sockets(board.entries[a]))[out]
    _, dst, e = list(sockets(board.entries[b]))[inp]
    start = step(src, d)
    goal = step(dst, e)
    if start == dst and goal == src:
        return []
    if not board.free(start) or not board.free(goal) or start[2] != goal[2]:
        raise ValueError("Blocked pipe socket or different layers")
    queue = deque([start])
    prev = {start: (None, d)}
    while queue:
        p = queue.popleft()
        if p == goal:
            break
        for r in range(4):
            q = step(p, r)
            if board.free(q) and q not in prev:
                prev[q] = (p, r)
                queue.append(q)
    if goal not in prev:
        raise ValueError("No pipe route")
    parts = []
    p = goal
    leave = (e + 2) % 4
    while p is not None:
        parent, enter = prev[p]
        turn = (leave - enter) % 4
        if turn == 2:
            raise ValueError("Pipe U-turn")
        parts.append(
            {
                "T": {0: PIPE, 1: LEFT + "Mirrored", 3: LEFT}[turn],
                "X": p[0],
                "Y": p[1],
                "L": p[2],
                "R": enter,
            }
        )
        p, leave = parent, enter
    return board.paste(parts[::-1])
