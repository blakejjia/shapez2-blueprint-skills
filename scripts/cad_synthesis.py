"""Infer paired factory interfaces and synthesize one half before reflection."""

from collections import deque
from dataclasses import asdict, dataclass, replace
from inspect import signature
from itertools import product

from cad import Board, bp, pos
from cad_modules import generate, install
from cad_native import Congestion, compiler, negotiated
from cad_place import metrics, rank
from cad_shapes import transform
from cad_tree import parts
from cad_verify import verify


@dataclass(frozen=True)
class Layout:
    variant: str
    columns: int
    spacing: int
    shift: int = 0
    depth: int = 0
    reverse: bool = True
    shifts: tuple = ()
    pairing: int = 0


class Factory:
    def __init__(self, spec):
        self.spec = spec
        b = Board(platform=spec["platform"])
        self.left, self.right, self.top, self.bottom = b.bounds
        self.mid = (self.left + self.right + 1) // 2
        if any((self.left + self.right - x, y) not in b.area for x, y in b.area):
            raise ValueError("Asymmetric platform")
        self.xs = sorted(x for x, y in b.area if y == self.top and x < self.mid)
        self.ys = sorted(y for x, y in b.area if x == self.left)

        def groups(kind):
            return {
                (r["side"], z): r["lanes"]
                for r in spec[kind]
                for z in r.get("layers", spec["layers"])
            }

        self.rate = spec.get("rate", 180)
        self.n = groups("outputs").get(("S", 0), 0) // 2
        self.op = spec.get("operation")
        if self.op is None and any(r["side"] == "W" for r in spec["inputs"]):
            self.op = "stack"
        if (
            not self.n
            or self.n % 4
            or set(spec["layers"]) != {0, 1}
            or self.n > min(len(self.xs), len(self.ys))
        ):
            raise ValueError("Need paired groups of four on two levels")
        inputs = {("N", z): 2 * self.n for z in (0, 1)}
        outputs = {("S", z): 2 * self.n for z in (0, 1)}
        if self.op == "cut":
            if self.rate != 180 or spec.get("fluids"):
                raise ValueError("Paired cutters require full belts without fluids")
            if spec.get("preserve_layer") or not spec.get("allow_internal_lifts", True):
                raise ValueError("Cut collection rails require internal lifts")
            outputs.update({(side, z): self.n for side in "WE" for z in (0, 1)})
        elif self.op == "stack":
            inputs.update({(side, z): self.n for side in "WE" for z in (0, 1)})
            if spec.get("fluids"):
                raise ValueError("Unexpected fluid interfaces")
        elif self.op == "paint":
            if self.rate != 180:
                raise ValueError("Paired paint requires full lanes")
            inlets = {tuple(r["at"]) for r in spec.get("fluids", [])}
            west = sorted(y for x, y, z in inlets if x == self.left and z == 0)
            if len(west) != self.n or inlets != {
                (x, y, z) for x in (self.left, self.right) for y in west for z in (0, 1)
            }:
                raise ValueError("Need mirrored side inlets")
            self.ys = west
        else:
            raise ValueError("No paired topology")
        if groups("inputs") != inputs or groups("outputs") != outputs:
            raise ValueError("Unsupported mirrored interface")
        self.xs = self.xs[: self.n]
        self.ys = self.ys[: self.n]

    def stack_pairs(self, z, alternate):
        """Find a common perfect matching for the two reflected shape contracts."""

        def samples(key, side):
            g = next(
                g
                for g in self.spec[key]
                if g["side"] == side and z in g.get("layers", self.spec["layers"])
            )
            shape = g.get("shape")
            if isinstance(shape, list):
                if len(shape) != g["lanes"]:
                    raise ValueError("One sample required per lane")
                return shape
            return [shape] * g["lanes"]

        bottom = samples("inputs", "N")
        result = samples("outputs", "S")
        west, east = samples("inputs", "W"), samples("inputs", "E")

        def compatible(i, j):
            for index, top in ((i, west[j]), (-1 - i, east[j])):
                if (
                    bottom[index]
                    and top
                    and result[index]
                    and transform("stack", bottom[index], top) != result[index]
                ):
                    return False
            return True

        mate = {}

        def augment(i, seen):
            g, k = divmod(i, 4)
            preferred = g * 4 + (3 - k if (g % 2 == 0) ^ alternate else k)
            for j in sorted(
                range(self.n), key=lambda j: (j != preferred, j // 4 != g, j)
            ):
                if j in seen or not compatible(i, j):
                    continue
                seen.add(j)
                if j not in mate or augment(mate[j], seen):
                    mate[j] = i
                    return True
            return False

        if not all(augment(i, set()) for i in range(self.n)):
            raise ValueError("No mirrored assignment satisfies the shape samples")
        return {i: j for j, i in mate.items()}

    def board(self):
        b = Board(platform=self.spec["platform"])
        b.reserved.update((x, y, z) for x, y in b.area if x >= self.mid for z in (0, 1))
        return b

    def cut(self, layout):
        """Two rows of 4x8 banks. Route the offset output on the opposite floor."""
        b = self.board()
        b.root["BP"]["Icon"] = {
            "Data": ["icon:Number2", "icon:building.CutterDefaultVariant", None, None]
        }
        nets, centers = [], []
        for z in (0, 1):
            for i, u in enumerate(self.xs):
                dx, dy = layout.shifts[len(centers)] if layout.shifts else (0, 0)
                x = self.mid - 4 * self.n + 4 * i + layout.shift + dx
                y = (
                    self.bottom - 7 - layout.depth if z else self.top + layout.depth
                ) + dy
                centers.append((x + 1, y + 3))
                a = b.place("input", (u, self.top, z), 1)
                c = b.place("output", (u, self.bottom, z), 1)
                side = self.n // 2 + (i // 2 if z else -1 - i // 2)
                level = (i % 2) ^ z ^ layout.pairing
                s = b.place("output", (self.left, self.ys[side], level), 2)
                d = 1 if z else 3
                for k in range(4):
                    v = y + 2 * k
                    b.place("CutterDefaultInternalVariant", (x + 1, v + 1, z))
                    b.junction((x, v, z), [3], [1])
                    b.junction((x, v + 1, z), [3], [0, 1] if k < 3 else [0])
                    b.belt_path([(x + 2, v, z), (x + 2, v, 1 - z)], entry=0, exit=2)
                    b.junction((x + 2, v + 1, z), [2], [0])
                    if k:
                        b.junction((x + 3, v, z), [3], [1])
                    b.junction((x + 3, v + 1, z), [2, 3] if k else [2], [1])
                    faces = [0] if k == (0 if z else 3) else [0, (d + 2) % 4]
                    b.junction((x + 1, v, 1 - z), faces, [d])
                    if k < 3:
                        b.junction((x + 1, v + 1, 1 - z), [(d + 2) % 4], [d])
                nets.extend(
                    [
                        (a, 0, b.occ[x, y, z], 0),
                        (b.occ[x + 3, y + 7, z], 0, c, 0),
                        (b.occ[x + 1, y + 6 * z, 1 - z], 0, s, 0),
                    ]
                )
        return b, nets, centers

    def stack(self, layout):
        b = self.board()
        module = generate("stack", layout.variant, self.rate, layout.reverse)
        w, h = module["size"]
        cols = layout.columns
        rows = 2 * self.n // cols
        width = cols * w + (cols - 1) * layout.spacing + 2 * (cols // 4 - 1)
        gap = 3
        head = (
            self.top
            + 1
            + (self.bottom - self.top - 1 - rows * h - (rows - 1) * gap + 1) // 2
            + layout.depth
        )
        origin = self.left + 1 + (self.mid - self.left - 1 - width) // 2 + layout.shift
        nets = []
        centers = []
        pairs = [self.stack_pairs(z, layout.pairing == 1) for z in (0, 1)]
        for idx in range(2 * self.n):
            row, i = divmod(idx, cols)
            sx, sy = layout.shifts[idx] if layout.shifts else (0, 0)
            x = origin + i * (w + layout.spacing) + 2 * (i // 4) + sx
            y = head + row * (h + gap) + sy
            inst = install(b, module, x, y)
            centers.append((x + w // 2, y + h // 2))
            z, lane = divmod(idx, self.n)
            north = self.xs[lane]
            west = self.ys[pairs[z][lane]]
            a = b.place("input", (north, self.top, z), 1)
            c = b.place("input", (self.left, west, z), 0)
            out = b.place("output", (north, self.bottom, z), 1)
            nets.extend(
                [
                    (a, 0, inst["bottom"], 0),
                    (c, 0, inst["top"], 0),
                    (inst["out"], 0, out, 0),
                ]
            )
        return b, nets, centers

    def paint(self, layout):
        b = self.board()
        modules = [generate("paint", "paired", self.rate, rev) for rev in (False, True)]
        w, h = modules[0]["size"]
        cols = self.n // 2
        span = h + 3
        pitch = 2 * span - 1
        top = (
            self.top
            + 1
            + (self.bottom - self.top - 1 - (pitch + span + h)) // 2
            + layout.depth
        )
        origin = self.mid - w * cols + layout.shift
        nets = []
        centers = []
        for i in range(cols):
            x = origin + w * i
            centers.append((x + w // 2, top + span))
            for stage, module in enumerate(modules):
                col = self.xs[2 * i + stage]
                for z in (0, 1):
                    inst = install(b, module, x, top + stage * pitch + z * span, z)
                    src = b.place("input", (col, self.top, z), 1)
                    dst = b.place("output", (col, self.bottom, z), 1)
                    nets.extend([(src, 0, inst["bottom"], 0), (inst["out"], 0, dst, 0)])

        # Transverse supply rails on the other deck. Two through-belts per
        # bank cross each rail via paired elbows in the inter-bank clearance.
        def pipe(x, y, z, *faces):
            t, r = parts()[0][frozenset(faces)]
            b.place(t, (x, y, z), r)

        def rise(x, y, lo, hi):
            t, r = next(
                (t, r) for t, r, _, dz, d in parts()[1][lo] if dz == 1 and d == hi
            )
            b.place(t, (x, y, 0), r)

        for z in (0, 1):
            taps = []
            dy = 1 if z else -1
            for stage in (0, 1):
                rail = top + stage * pitch + (h - 1 if z else span)
                taps.append(rail)
                for i in range(cols):
                    for j in range(w):
                        x = origin + w * i + j
                        if j % 4 == 2:
                            pipe(x, rail + dy, 1 - z, 0, 2)
                        elif j % 2:
                            rise(x, rail - dy, 3, 1)
                            along = 2 if j % 4 == 1 else 0
                            pipe(
                                x,
                                rail,
                                z,
                                1,
                                3,
                                *([along] if j != w - 2 or i < cols - 1 else []),
                            )
                            bridge = (along + 2) % 4
                            back = 3 if z else 1
                            rise(
                                x,
                                rail + dy,
                                bridge if z else back,
                                back if z else bridge,
                            )
                        elif j != w - 1 or i < cols - 1:
                            pipe(x, rail, z, 2, 0)
                for x in range(self.left + 2, origin):
                    pipe(x, rail, z, 2, 0)
            for y in self.ys:
                b.place("fluid_in", (self.left, y, z))
            groups = min(2, self.n // 4)
            for g in range(groups):
                ys = self.ys[g * self.n // groups : (g + 1) * self.n // groups]
                outlets = taps[g * 2 // groups : (g + 1) * 2 // groups]
                lo, hi = min(ys + outlets), max(ys + outlets)
                for y in range(lo, hi + 1):
                    faces = [
                        d
                        for d, used in enumerate(
                            (y in outlets, y < hi, y in ys, y > lo)
                        )
                        if used
                    ]
                    pipe(self.left + 1, y, z, *faces)
        return b, nets, centers


def infer(spec):
    """Identify two equal halves by port counts, facing edges and process roles."""
    try:
        factory = Factory(spec)
    except ValueError:
        return False
    if factory.op == "paint":
        return factory.mid - factory.left >= 2 + 9 * (factory.n // 2)
    return True


def layouts(f):
    if f.op == "cut":
        for depth, shift, pairing in product((8, 9, 10, 7), (0, -1), (1, 0)):
            yield Layout("cut", f.n, 0, shift, depth, pairing=pairing)
        return
    if f.op == "paint":
        for depth in (0, -1, 1, -2, 2):
            for shift in (0, -1):
                yield Layout("paired", f.n // 2, 0, shift, depth)
        return
    # Size the aisle for two counter-flowing lanes and a crossover.
    for depth, spacing, rev, cols, variant in product(
        (0, 1, -1, 2, -2),
        (1, 0, 2),
        (True, False),
        (f.n, f.n // 2, 2 * f.n),
        ("straight", "bent", "twin"),
    ):
        if cols < 4:
            continue
        w, h = generate("stack", variant, f.rate, rev)["size"]
        width = cols * w + (cols - 1) * spacing + 2 * (cols // 4 - 1)
        slack = f.mid - f.left - 1 - width
        rows = 2 * f.n // cols
        if slack < 0 or (h + 3) * rows - 3 + 2 > f.bottom - f.top - 1:
            continue
        for shift in dict.fromkeys((min(1, slack), 0, -1)):
            yield Layout(variant, cols, spacing, shift, depth, rev)


def neighbors(layout, centers, hot):
    """Move the closest modules away from recurrent overuse, freezing the rest."""
    if layout.variant == "paired":
        # A fluid rail is shared by every bank. Move the coupled row as a unit.
        for delta in (-1, 1):
            yield replace(layout, depth=layout.depth + delta)
        return
    if not hot:
        return
    shifts = layout.shifts or ((0, 0),) * len(centers)

    def distance(k):
        x, y = centers[k]
        return min(abs(x - u) + abs(y - v) for u, v, z in hot)

    for i in sorted(range(len(centers)), key=distance)[:2]:
        x, y = centers[i]
        dx, dy = shifts[i]
        moves = [(1, 0), (-1, 0), (0, 1), (0, -1)]

        def pressure(move, x=x, y=y):
            a, b = move
            return sum(1 / (1 + abs(x + a - u) + abs(y + b - v)) for u, v, z in hot)

        for a, b in sorted(moves, key=pressure)[:2]:
            updated = list(shifts)
            updated[i] = (dx + a, dy + b)
            yield replace(layout, shifts=tuple(updated))
    yield replace(layout, pairing=1 - layout.pairing)


def candidate(b, spec):
    b.reserved.clear()
    b.paste(b.entries, offset=(sum(b.bounds[:2]), 0, 0), mirror=True, rotation=2)
    code = bp.encode(b.root)
    loaded = Board(bp.decode(code))
    r = verify(loaded, spec)
    if r["status"] != "PASS":
        raise ValueError(",".join(sorted({i["code"] for i in r["issues"]})))
    # Emit a replayable plan without requiring the native backend on replay.
    items = [
        {
            "op": "place",
            "id": str(i),
            "type": e["T"],
            "at": pos(e),
            "dir": e.get("R", 0),
        }
        for i, e in enumerate(loaded.entries)
    ]
    return {
        "metrics": metrics(loaded),
        "output": r["output"],
        "target": r["target"],
        "warnings": r["warnings"],
        "plan": {"platform": spec["platform"], "items": items},
        "spec": spec,
        "code": code,
    }


def synthesize(spec, levels, priority, budget, router):
    if spec.get("operation") == "cut":
        router = {"lift_cost": 3, **router}

    limits = {"nodes": 128, "routes": 8, "solutions": 1, **budget}
    if any(type(v) != int or v < 1 for v in limits.values()):
        raise ValueError("Invalid search budget")
    trace = []
    stats = {"nodes": 0, "routes": 0, "verified": 0, "stop": "exhausted", "repairs": 0}
    report = {
        "status": "UNKNOWN",
        "stats": stats,
        "budget": limits,
        "trace": trace,
        "router": {
            **{
                name: param.default
                for name, param in signature(negotiated).parameters.items()
                if param.kind == param.KEYWORD_ONLY
            },
            "backend": "auto",
            **router,
        },
    }
    if set(levels) != {0, 1}:
        report["reason"] = "Paired synthesis needs both interface layers"
        return report, None
    try:
        f = Factory(spec)
    except ValueError as exc:
        report["reason"] = str(exc)
        return report, None
    report["symmetry"] = {
        "axis_x": (f.left + f.right) / 2,
        "lanes_per_half": 2 * f.n,
        "process": f.op,
    }
    initial = iter(layouts(f))
    local = deque()
    seen = set()
    best = None
    backend = router.get("backend", "auto")
    native = {k: v for k, v in router.items() if k != "backend"}
    if backend == "auto" and not compiler():
        backend = "python"
    while stats["nodes"] < limits["nodes"] and stats["routes"] < limits["routes"]:
        repair = bool(local) and stats["nodes"] % 2 == 1
        layout = local.popleft() if repair else next(initial, None)
        if layout is None:
            if not local:
                break
            layout = local.popleft()
            repair = True
        if layout in seen:
            continue
        seen.add(layout)
        stats["nodes"] += 1
        stats["repairs"] += int(repair)
        row = {"layout": asdict(layout), "repair": repair}
        trace.append(row)
        try:
            b, nets, centers = getattr(f, f.op)(layout)
            lifts = (
                f.op in ("stack", "cut")
                and spec.get("allow_internal_lifts", True)
                and not spec.get("preserve_layer")
            )
            stats["routes"] += 1
            result = b.bundle(
                nets,
                layers=levels,
                lifts=lifts,
                backend=backend,
                router=native,
                attempts=3,
            )
            row["routing"] = {
                k: v for k, v in result.items() if k not in ("ids", "pairs")
            }
            win = candidate(b, spec)
        except Congestion as exc:
            row["failure"] = exc.report
            local.extend(neighbors(layout, centers, exc.report["hot"]))
            continue
        except (ValueError, NotImplementedError) as exc:
            row["failure"] = str(exc)[:240]
            continue
        stats["verified"] += 1
        row["metrics"] = win["metrics"]
        if best is None or rank(win, priority) < rank(best, priority):
            best = win
        if stats["verified"] >= limits["solutions"]:
            stats["stop"] = "solutions"
            break
    else:
        stats["stop"] = "routes" if stats["routes"] >= limits["routes"] else "nodes"
    if best:
        report["status"] = "FEASIBLE"
    return report, best
