"""Static feasible flow. One independent LP per belt component, no external solver."""

from collections import defaultdict

from cad import IN, OUT, agent, ports

MACHINES = {
    t: m for m in agent._load_speeds()["item_machines"] for t in m["internal_ids"]
}
EPS = 1e-8


def simplex(rows, objective):
    """Sparse dictionary simplex for Ax<=b, x>=0, b>=0. Bland pivot order."""
    basis = []
    for n, (row, b) in enumerate(rows):
        assert b >= 0
        basis.append(-n - 1)
        row[-n - 1] = 1.0
    for _ in range(10000):
        col = min((j for j, c in objective.items() if c > EPS), default=None)
        if col is None:
            return {i: b for i, (_, b) in zip(basis, rows) if i >= 0}
        _, _, idx = min(
            (b / r[col], basis[k], k)
            for k, (r, b) in enumerate(rows)
            if r.get(col, 0) > EPS
        )
        row, b = rows[idx]
        div = row[col]
        pivot = {j: c / div for j, c in row.items()}
        b /= div
        basis[idx] = col
        rows[idx] = pivot, b
        for k, (r, rhs) in enumerate(rows + [(objective, 0)]):
            if k == idx or col not in r:
                continue
            factor = r[col]
            for j, c in pivot.items():
                v = r.get(j, 0) - factor * c
                if abs(v) < EPS:
                    r.pop(j, None)
                else:
                    r[j] = v
            if k < len(rows):
                rows[k] = r, max(0.0, rhs - factor * b)
    raise ArithmeticError("simplex iteration limit")


def capacity(t):
    if t.startswith("Trash"):
        return 720
    return MACHINES.get(t, {}).get("max") or 180


def solve(g, rate, fluid=None, *, unused_swaps=()):
    # Variables 0..N-1 are machine cycles/min. Additional variables carry belt flows.
    groups = defaultdict(list)
    for v, (i, a, j, b) in enumerate(g.edges, len(g.entries)):
        groups[i, 1, a].append(v)
        groups[j, 0, b].append(v)
    flows = {}
    coupled = fluid and fluid["nets"]
    links = [(a, b) for (a, _), (b, _) in fluid["edges"]] if coupled else []
    for comp in g.components(links):
        rows = []
        objective = {}
        if coupled:
            members = set(comp)
            rows.extend(
                (dict(r), b) for r, b in fluid["rows"] if not members.isdisjoint(r)
            )
            for i in members.intersection(fluid["outputs"]):
                objective[i] = 1 / 10
        for i in comp:
            e = g.entries[i]
            t = e["T"]
            cap = rate if t in (IN, OUT) else capacity(t)
            if coupled and i in fluid["ids"] and not any(ports(e)):
                if i not in fluid["limits"]:
                    continue
                cap = fluid["limits"][i]
            rows.append(({i: 1}, cap))
            if t == OUT:
                objective[i] = 1
            for side, ps in enumerate(ports(e)):
                if not ps:
                    continue
                # Splitters share an input budget. Paired machines consume/produce
                # one unit at EVERY port for each machine cycle.
                bins = [groups[i, side, k] for k in range(len(ps))]
                # A swapper can produce only one nonempty half combination.
                # The verifier separately proves that every unused face is empty.
                if side and t.startswith("HalvesSwapper"):
                    bins = [vs for k, vs in enumerate(bins) if (i, k) not in unused_swaps]
                if t.startswith(("Merger", "Splitter", "Trash")):
                    bins = [[v for group in bins for v in group]]
                for vs in bins:
                    row = {v: 1 for v in vs}
                    row[i] = -1
                    rows.extend([(row, 0), ({j: -c for j, c in row.items()}, 0)])
        if objective:
            result = simplex(rows, objective)
            flows.update({i: round(result.get(i, 0), 6) for i in comp})
    return flows
