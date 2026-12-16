"""Grow one explicit fluid volume at a time."""

from copy import deepcopy
from functools import cache
from heapq import heappop, heappush

from cad import CAT, pos, step, tiles
from cad_fluid import PARTS, networks, sockets


@cache
def parts():
    flat = {}
    moves = [[] for _ in range(4)]
    for t in sorted(CAT.internal_variants):
        if t not in PARTS and not t.startswith(("PipeUp", "Pipe2Up")):
            continue
        for r in range(4):
            faces = list(sockets({"T": t, "R": r}))
            if t in PARTS:
                flat.setdefault(frozenset(d for _, _, d in faces), (t, r))
            if len(faces) == 2:
                for (_, p, d), (_, q, f) in (faces, faces[::-1]):
                    moves[d].append((t, r, p[2], q[2] - p[2], f))
    return flat, moves


def terminal(b, ref, source):
    i, name = (ref, None) if isinstance(ref, int) else ref
    if not 0 <= i < len(b.entries):
        raise ValueError(ref)
    choices = {n for n, _, _ in sockets(b.entries[i])}
    if name is None and len(choices) == 1:
        name = next(iter(choices))
    if name not in choices or name not in (
        {"source", "mix"} if source else {"paint", "crystal", "a", "b", "sink"}
    ):
        raise ValueError(
            f"Invalid or ambiguous fluid terminal {ref}, sockets {choices}"
        )
    return i, name


def exits(b, group):
    for i, name in sorted(group):
        e = b.entries[i]
        for n, p, d in sockets(e):
            if n == name:
                yield p, d, None
        if e["T"] in PARTS and pos(e) not in b.reserved:
            sides = {d for _, _, d in sockets(e)}
            for d in sorted(set(range(4)) - sides):
                t, r = parts()[0][frozenset(sides | {d})]
                yield pos(e), d, (i, t, r)


def branch(b, tree, targets, allowed, vertical):
    ends = {(p, d): edit for p, d, edit in exits(b, targets)}
    queue = []
    best = {}
    history = {}
    blocked = set()

    def push(state, cost, record):
        if cost < best.get(state, float("inf")):
            best[state] = cost
            history[state] = record
            heappush(queue, (cost, state))

    for p, d, edit in exits(b, tree):
        push(
            (step(p, d), (d + 2) % 4), int(edit is not None), (None, edit, frozenset())
        )
    while queue:
        cost, state = heappop(queue)
        if best[state] != cost:
            continue
        if state in ends:
            edits = [ends[state]]
            while state:
                state, edit, _ = history[state]
                edits.append(edit)
            for edit in reversed(edits):
                if edit:
                    i, t, r = edit
                    if isinstance(i, int):
                        b.entries[i].update(T=t, R=r)
                    else:
                        b.place(t, i, r)
            return
        p, d = state
        if not b.free(p):
            blocked.add(p)
            continue
        used = history[state][2]
        penalty = sum(not b.free(step(p, j)) for j in range(4))
        for t, r, base, dz, f in parts()[1][d]:
            if dz and not vertical:
                continue
            anchor = (*p[:2], p[2] - base)
            cells = set(tiles({"T": t, "R": r, "X": p[0], "Y": p[1], "L": anchor[2]}))
            if not used.isdisjoint(cells) or any(
                q[2] not in allowed or not b.free(q) for q in cells
            ):
                blocked.update(q for q in cells if q[2] not in allowed or not b.free(q))
                continue
            q = step((*p[:2], p[2] + dz), f)
            if q not in used:
                push(
                    (q, (f + 2) % 4),
                    cost + 10 + penalty + 20 * abs(dz),
                    (state, (anchor, t, r), used | cells),
                )
    raise ValueError(f"No pipe path, blockers include {sorted(blocked)[:12]}")


def grow(
    board,
    sources,
    consumers,
    layers=None,
    allow_vertical=False,
    allow_fluid_layer_sharing=True,
):
    if not board.area or not sources or not consumers:
        raise ValueError("Need bounded platform, sources and consumers")
    b = deepcopy(board)
    allowed = set(range(3) if layers is None else layers)
    requested = [terminal(b, r, True) for r in sources] + [
        terminal(b, r, False) for r in consumers
    ]
    keys = set(requested)
    levels = {pos(b.entries[i])[2] for i, n in keys}
    if not levels <= allowed <= {0, 1, 2} or (
        len(levels) > 1 and not allow_fluid_layer_sharing
    ):
        raise ValueError("Fluid layer policy conflict")

    def changes():
        return [
            i
            for i, e in enumerate(b.entries)
            if i >= len(board.entries) or e != board.entries[i]
        ]

    while True:
        groups = [set(g) for g in networks(b)[0] if keys.intersection(g)]
        members = set.union(*groups)
        extra = {k for k in members - keys if k[1] != "pipe"}
        if extra:
            raise ValueError(f"Unrequested fluid join {sorted(extra)}")
        for i, n in members:
            footprint = tiles(b.entries[i])
            if any(q[2] not in allowed for q in footprint) or (
                n == "pipe" and len(footprint) > 1 and not allow_vertical
            ):
                raise ValueError(f"Forbidden pipe layer at {i}")
        tree = next(g for g in groups if requested[0] in g)
        if tree == members:
            result = changes()
            board.entries[:] = b.entries
            board.refresh()
            return result
        try:
            # Joining two sources with a single vertical elbow can leave no
            # branchable faces. Connect loads before adding spare supply.
            loads = set(requested[len(sources) :])
            pending = [g for g in groups if g != tree and g & loads]
            if pending and len(pending) < len(groups) - 1:
                try:
                    branch(b, tree, set.union(*pending), allowed, allow_vertical)
                    continue
                except ValueError:
                    pass
            branch(b, tree, members - tree, allowed, allow_vertical)
        except ValueError as exc:
            raise ValueError(
                f"{exc}, unconnected {sorted(keys - tree)}, rolled back {changes()}"
            ) from exc
