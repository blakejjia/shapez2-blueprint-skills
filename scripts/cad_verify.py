"""Spec-driven acceptance for platform-local belt networks."""

from collections import Counter, defaultdict, deque

from cad import IN, OUT, Graph, agent, bp, ports, pos, step, tiles, walk
from cad_flow import MACHINES, capacity, solve
from cad_fluid import analyze, sockets, summarize
from cad_shapes import PROBE, process, transform


def verify(board, spec):
    g = Graph(board)
    es = g.entries
    issues = []

    def issue(code, i=None, unknown=False, **details):
        row = dict(code=code, severity="UNKNOWN" if unknown else "FAIL", **details)
        if i is not None:
            row.update(id=i, pos=pos(es[i]), type=es[i]["T"])
        issues.append(row)

    layer_flags = {
        "preserve_layer",
        "preserve_io_layer",
        "allow_internal_lifts",
        "allow_vertical_pipes",
        "allow_fluid_layer_sharing",
    }
    for key in layer_flags.intersection(spec):
        if not isinstance(spec[key], bool):
            raise TypeError(f"{key} must be boolean")
    strict = spec.get("preserve_layer", False)
    allowed = {
        "platform",
        "layers",
        "inputs",
        "outputs",
        "rate",
        "operation",
        *layer_flags,
        "allow_trash",
        "color",
        "fluids",
    }
    if set(spec) - allowed:
        raise ValueError(f"Unknown spec fields {set(spec) - allowed}")
    rate = spec.get("rate", 180)
    layers = spec["layers"]
    if (
        not layers
        or len(set(layers)) != len(layers)
        or not set(layers) <= {0, 1, 2}
        or not 0 < rate <= 180
    ):
        raise ValueError("Invalid layers or lane rate")
    report = bp.validate_blueprint(board.root)
    for error in report["errors"]:
        issue("STRUCTURE", detail=error)
    if not board.platform or board.platform["T"] != spec["platform"]:
        issue("PLATFORM")
    if board.platform and len(board.root["BP"]["Entries"]) != 1:
        issue("INTER_PLATFORM", unknown=True)
    unused_swaps = set()
    for i, k, n, p, d in g.missing:
        if k and es[i]["T"].startswith("HalvesSwapper"):
            unused_swaps.add((i, n))
            continue
        issue(
            "DEAD_END" if k else "NO_FEED",
            i,
            port=n,
            at=p,
            neighbor=step(p, d),
            side="ESWN"[d],
            hint="Inspect opposing port or run repair for a single-cell gap",
        )
    fluid = analyze(board, spec, issue)
    if not spec.get("allow_fluid_layer_sharing", True):
        for net in fluid["nets"]:
            endpoints = [i for i, k in net["members"] if k != "pipe"]
            levels = sorted({pos(es[i])[2] for i in endpoints})
            if len(levels) > 1:
                issue(
                    "FLUID_LAYER_SHARING",
                    endpoints[0],
                    network=net["id"],
                    layers=levels,
                )
    if spec.get("preserve_io_layer"):
        # Check every reachable source, even when a merger hides a cross-feed.
        for sink in g.outputs:
            if es[sink]["T"] != OUT:
                continue
            upstream = walk(g.rev, [sink])
            for source in g.inputs:
                if source in upstream and pos(es[source])[2] != pos(es[sink])[2]:
                    issue("IO_LAYER", sink, source=source, source_pos=pos(es[source]))
    active = {i for i in g.ids if any(ports(es[i]))}
    for i in g.ids:
        t = es[i]["T"]
        if t.startswith("Trash") and not spec.get("allow_trash"):
            issue("TRASH", i)
        if (
            i not in fluid["ids"]
            and t not in (IN, OUT)
            and not t.startswith(("Label", "Trash"))
            and (
                i not in active
                or t not in MACHINES
                or MACHINES[t]["id"]
                not in (
                    "conveyor_belt",
                    "rotator",
                    "half_destroyer",
                    "pin_pusher",
                    "cutter",
                    "swapper",
                    "stacker_straight",
                    "stacker_bent",
                )
            )
        ):
            issue("UNMODELED", i, True)
        occupied = {p[2] for p in tiles(es[i])}
        forbidden = occupied.difference(layers)
        if forbidden:
            issue("LAYER", i, forbidden=sorted(forbidden))
        z = pos(es[i])[2]
        vertical_belt = any(p[2] != z for group in ports(es[i]) for p, d in group)
        vertical_pipe = any(p[2] != z for _, p, d in sockets(es[i]))
        if (
            vertical_belt
            and (
                strict
                or (t.startswith("Lift") and not spec.get("allow_internal_lifts", True))
            )
        ) or (vertical_pipe and (strict or not spec.get("allow_vertical_pipes", True))):
            issue("CROSS_LAYER", i)
    for i in sorted(active - walk(g.adj, g.inputs)):
        issue("UNREACHABLE", i)
    for i in sorted(active - walk(g.rev, g.outputs)):
        issue("NO_SINK", i)
    deg = list(map(len, g.rev))
    q = deque(i for i in g.ids if not deg[i])
    order = []
    while q:
        i = q.popleft()
        order.append(i)
        for j in g.adj[i]:
            deg[j] -= 1
            if not deg[j]:
                q.append(j)
    remaining = set(g.ids) - set(order)
    while remaining:
        i = min(remaining)
        loop = walk(g.adj, [i]) & walk(g.rev, [i])
        if len(loop) > 1 or i in g.adj[i]:
            issue("CYCLE", i, members=sorted(loop))
        remaining -= loop

    def interface(key, ids):
        expected = Counter()
        actual = Counter()
        samples = {}
        for group in spec[key]:
            if set(group) - {"side", "lanes", "layers", "shape"}:
                raise ValueError(group)
            side = group["side"]
            if (
                side not in list("ESWN")
                or not isinstance(group["lanes"], int)
                or group["lanes"] < 1
            ):
                raise ValueError(group)
            for z in group.get("layers", layers):
                if (side, z) in expected or z not in layers:
                    raise ValueError(group)
                expected[side, z] = group["lanes"]
                samples[side, z] = group.get("shape")
        values = {}
        for i in sorted(ids, key=lambda j: pos(es[j])):
            x, y, z = pos(es[i])
            side = agent._side_of(x, y, board.bounds) if board.platform else "?"
            actual[side, z] += 1
            sample = samples.get((side, z))
            if isinstance(sample, list):
                if len(sample) != expected[side, z]:
                    raise ValueError("Provide one shape per lane")
                lane = actual[side, z] - 1
                sample = sample[lane] if lane < len(sample) else None
            if sample is not None:
                transform("identity", sample)
            values[i] = sample
            if (
                side == "?"
                or "ESWN"[(es[i].get("R", 0) + (2 if key == "inputs" else 0)) % 4]
                != side
            ):
                issue("PORT_SIDE", i)
        for k in sorted(expected.keys() | actual.keys()):
            if actual[k] != expected[k]:
                issue(
                    "INTERFACE",
                    kind=key,
                    side=k[0],
                    layer=k[1],
                    expected=expected[k],
                    actual=actual[k],
                )
        return values, sum(expected.values())

    sources, nin = interface("inputs", g.inputs)
    sinks, nout = interface("outputs", [i for i in g.outputs if es[i]["T"] == OUT])
    if (not nin or not nout) and not (
        not nin and not nout and fluid["outputs"] and not active
    ):
        issue("NO_BELT_TARGET", unknown=True)
    try:
        flows = solve(g, rate, fluid, unused_swaps=unused_swaps)
    except ArithmeticError:
        issue("SOLVER_LIMIT", unknown=True)
        flows = {}
    fluid_report = summarize(fluid, flows, issue)
    total = round(sum(flows.get(i, 0) for i in sinks), 5)
    if fluid["nets"] and total < nout * rate - 1e-5 and flows:
        try:
            dry = solve(g, rate, unused_swaps=unused_swaps)
            upper = sum(dry.get(i, 0) for i in sinks)
            fluid_report["belt_only_upper_bound"] = upper
            if upper > total + 1e-5:
                issue(
                    "FLUID_LIMIT",
                    actual=total,
                    belt_only=upper,
                    networks=[
                        n["id"] for n in fluid_report["networks"] if n.get("at_limit")
                    ],
                    hint="Inspect constrained fluid networks and upstream mixer inputs",
                )
        except ArithmeticError:
            issue("BELT_BASELINE_UNKNOWN", unknown=True)
    for i in list(sources) + list(sinks):
        if i in flows and flows[i] < rate - 1e-5:
            issue(
                "UNDER",
                i,
                actual=flows[i],
                expected=rate,
                hint="Trace component and inspect saturated machines",
            )
        elif i not in flows:
            issue("NO_FLOW_MODEL", i, True)
    bottlenecks = []
    for group in g.components():
        if any(i in sinks and flows.get(i, 0) < rate for i in group):
            bottlenecks.extend(
                i
                for i in group
                if es[i]["T"] not in (IN, OUT)
                and flows.get(i, 0) >= capacity(es[i]["T"])
            )
    # Propagate asymmetric samples in physical port order.
    incoming = defaultdict(dict)
    discarded = set()
    for i, a, j, b in g.edges:
        incoming[j][b] = (i, a)
        if spec.get("allow_trash") and es[j]["T"].startswith("Trash"):
            discarded.add((i, a))
    values = {}
    shapes = {}
    probes = {s or PROBE for s in sources.values()}
    for i in order:
        t = es[i]["T"]
        if t == IN:
            values[i, 0] = transform("identity", sources[i] or PROBE)
            continue
        if i not in active or t.startswith("Trash"):
            continue
        ins, outs = ports(es[i])
        args = [values.get(incoming[i].get(n)) for n in range(len(ins))]
        if not args or None in args:
            continue
        try:
            if t == OUT:
                shapes[i] = args[0]
                expected = sinks[i]
                if expected is None:
                    if "operation" not in spec:
                        raise NotImplementedError("Missing output shape or operation")
                    if len(probes) != 1:
                        raise NotImplementedError(
                            "Set explicit output shapes for multiple probes"
                        )
                    op = spec["operation"]
                    if op == "cut":
                        side = agent._side_of(*pos(es[i])[:2], board.bounds)
                        op = {"W":"west","E":"west","S":"east"}.get(side, op)
                    expected = transform(op, next(iter(probes)), color=spec.get("color"))
                if expected != args[0]:
                    issue("SHAPE", i, expected=expected, actual=args[0])
            elif t.startswith("Merger") and len(set(args)) > 1:
                issue("MIXED_SHAPES", i)
            else:
                for n in range(len(outs)):
                    v = process(t, args, n, fluid["colors"].get(i, spec.get("color")))
                    # An unused swapper face must be empty for this probe.
                    if v == "--------" and not (
                        t.startswith("HalvesSwapper")
                        and ((i, n) in discarded or (i, n) in unused_swaps)
                    ):
                        issue("EMPTY_SHAPE", i, port=n)
                    values[i, n] = v
        except NotImplementedError as exc:
            issue("SHAPE_UNKNOWN", i, True, reason=str(exc))
    for i, n in sorted(unused_swaps):
        if values.get((i, n)) != "--------":
            issue("DEAD_END", i, port=n)
    for i in sinks.keys() - shapes.keys():
        issue("SHAPE_UNRESOLVED", i, True)
    status = (
        "FAIL"
        if any(r["severity"] == "FAIL" for r in issues)
        else "UNKNOWN"
        if issues
        else "PASS"
    )
    return {
        "status": status,
        "scope": "static",
        "fluid": fluid_report,
        "target": nout * rate,
        "output": total,
        "issues": issues,
        "warnings": report["warnings"],
        "saturated_candidates": bottlenecks,
        "flows": flows,
        "shapes": shapes,
    }
