"""Atomic fixed-pair negotiated routing and interchangeable flow."""

from collections import Counter, defaultdict, deque
from copy import deepcopy

from cad import Graph, ports, step, tiles
from cad_geometry import match


def interchangeable(b, nets, layers, lifts):
    # Unit vertex capacity via cell splitting. Endpoint faces are fixed.
    free = {(*xy, z) for xy in b.area for z in layers if b.free((*xy, z))}
    src, dst = "src", "dst"
    graph = defaultdict(list)
    residual = Counter()

    def edge(u, v):
        graph[u].append(v)
        graph[v].append(u)
        residual[u, v] = 1

    for p in sorted(free):
        edge((p, 0), (p, 1))
        for d in range(4):
            q = step(p, d)
            if q in free:
                edge((p, 1), (q, 0))
        if lifts:
            for dz in (-1, 1):
                q = (*p[:2], p[2] + dz)
                if q in free:
                    edge((p, 1), (q, 0))
    starts = {}
    ends = {}
    for j, (a, o, c, i) in enumerate(nets):
        p, d = ports(b.entries[a])[1][o]
        q, f = ports(b.entries[c])[0][i]
        starts[j] = (p, d)
        ends[j] = (q, f)
        edge(src, ("s", j))
        edge(("t", j), dst)
        if step(p, d) in free:
            edge(("s", j), (step(p, d), 0))
        if step(q, f) in free:
            edge((step(q, f), 1), ("t", j))
    for j, (p, d) in starts.items():
        for k, end in ends.items():
            if end == (step(p, d), (d + 2) % 4):
                edge(("s", j), ("t", k))
    flow = Counter()
    for _ in nets:
        parent = {src: None}
        todo = deque([src])
        while todo and dst not in parent:
            u = todo.popleft()
            for v in graph[u]:
                if residual[u, v] and v not in parent:
                    parent[v] = u
                    todo.append(v)
        if dst not in parent:
            raise ValueError("No disjoint flow")
        v = dst
        while v != src:
            u = parent[v]
            residual[u, v] -= 1
            residual[v, u] += 1
            flow[u, v] += 1
            flow[v, u] -= 1
            v = u
    successor = {u: v for (u, v), n in flow.items() if n > 0 and u != src}
    pairs = []
    for j, (p, d) in starts.items():
        v = successor["s", j]
        cells = []
        while v[0] != "t":
            cells.append(v[0])
            v = successor[v[0], 1]
        f = (ends[v[1]][1] + 2) % 4
        if len(cells) == 1:
            b.paste([match(cells[0], [(d + 2) % 4], [f])])
        elif cells:
            pts = (
                [cells[0]]
                + [
                    q
                    for a, q, c in zip(cells, cells[1:], cells[2:])
                    if not a[:2] == q[:2] == c[:2]
                ]
                + [cells[-1]]
            )
            b.belt_path(pts, entry=d, exit=f)
        pairs.append(nets[j][:2] + nets[v[1]][2:])
    return pairs


def bundle(
    board,
    nets,
    *,
    layers=None,
    lifts=False,
    exchange=False,
    attempts=12,
    backend="python",
    router=None,
):
    nets = [tuple(net) for net in nets]
    levels = set(range(3) if layers is None else layers)
    if not board.area or not nets or attempts < 1 or not levels <= {0, 1, 2}:
        raise ValueError("Invalid bundle or search budget")
    for side in (0, 2):
        if len({n[side : side + 2] for n in nets}) != len(nets):
            raise ValueError("Duplicate endpoint")
    for a, o, c, i in nets:
        for idx, k, port in ((a, 1, o), (c, 0, i)):
            if (
                min(idx, port) < 0
                or ports(board.entries[idx])[k][port][0][2] not in levels
            ):
                raise ValueError("Invalid bundle endpoint")
    if backend not in ("python", "native", "auto"):
        raise ValueError(backend)
    info = {}
    if backend != "python" and not exchange:
        from cad_native import compiler, negotiated

        if backend == "native" or compiler():
            b = deepcopy(board)
            try:
                info = negotiated(b, nets, levels, lifts, **(router or {}))
            except (OSError, RuntimeError):
                if backend == "native":
                    raise
                # Keep the Python router available on machines without a functioning toolchain.

    start = len(board.entries)
    order = list(nets)
    penalty = Counter()
    for trial in range(attempts):
        if info:
            pairs = nets
            break
        b = deepcopy(board)
        if exchange:
            pairs = interchangeable(b, nets, levels, lifts)
            break
        try:
            for net in order:
                a, o, c, i = net
                b.route(a, c, o, i, lifts, levels, penalty=penalty)
            pairs = nets
            break
        except ValueError:
            # Rip up this pass. Raise the cost of cells contested by the failed net.
            probe = deepcopy(board)
            ids = probe.route(a, c, o, i, lifts, levels, penalty=penalty)
            for idx in ids:
                for p in tiles(probe.entries[idx]):
                    if p in b.occ:
                        penalty[p] += 8
            order.remove(net)
            order.insert(0, net)
    else:
        raise ValueError(
            f"No bundle after {attempts} passes, conflicts {penalty.most_common(8)}"
        )
    links = {(a, o): (c, i) for a, o, c, i in Graph(b).edges}
    for a, o, c, i in pairs:
        dest = links.get((a, o))
        seen = set()
        while dest and dest[0] >= start and dest not in seen:
            seen.add(dest)
            dest = links.get((dest[0], 0))
        if dest != (c, i):
            raise ValueError(f"Wrong bundle endpoint {dest}")
    board.entries[:] = b.entries
    board.refresh()
    return {
        "ids": list(range(start, len(b.entries))),
        "pairs": pairs,
        "passes": trial + 1,
        "backend": "flow" if exchange else "python",
        **info,
    }
