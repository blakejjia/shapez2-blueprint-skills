"""Local platform CAD. Coordinates are (x,y,layer), directions E,S,W,N."""

from collections import defaultdict
from copy import deepcopy
from heapq import heappop, heappush

import bp_agent as agent
import cad_geometry as geometry
from bp_agent import DIR_VEC, bp

CAT = bp.get_catalog()
IN = "BeltPortReceiverInternalVariant"
OUT = "BeltPortSenderInternalVariant"
BELT = "BeltDefaultForwardInternalVariant"
LEFT = "BeltDefaultLeftInternalVariant"
CW = "RotatorOneQuadInternalVariant"
CCW = "RotatorOneQuadCCWInternalVariant"
HALF = "RotatorHalfInternalVariant"
ALIASES = {
    "fluid_in": "FluidPortReceiverInternalVariant",
    "fluid_out": "FluidPortSenderInternalVariant",
    "pipe": "PipeForwardInternalVariant",
    "tee": "PipeJunctionInternalVariant",
    "cross": "PipeCrossInternalVariant",
    "painter": "PainterDefaultInternalVariant",
    "mixer": "MixerDefaultInternalVariant",
    "input": IN,
    "output": OUT,
    "belt": BELT,
    "left": LEFT,
    "right": LEFT + "Mirrored",
    "cw": CW,
    "ccw": CCW,
    "half": HALF,
    "split": "Splitter1To2LInternalVariant",
    "merge": "Merger2To1LInternalVariant",
}


def pos(e):
    return tuple(e.get(k, 0) for k in "XYL")


def step(p, d):
    x, y, z = p
    dx, dy = DIR_VEC[d]
    return x + dx, y + dy, z


def tiles(e):
    return CAT.building_tiles(e["T"], *pos(e), e.get("R", 0))


def ports(e):
    return agent.abs_belt_ports(e, CAT)


def walk(adj, seeds):
    seen = set()
    todo = list(seeds)
    while todo:
        i = todo.pop()
        if i not in seen:
            seen.add(i)
            todo.extend(adj[i])
    return seen


class Board:
    def __init__(self, root=None, platform="Foundation_1x1", index=0):
        if root is None:
            ib = bp.IslandBuilder()
            ib.platform(platform)
            root = ib.to_dict()
        self.root = deepcopy(root)
        data = self.root["BP"]
        self.platform = None
        self.area = None
        self.reserved = set()
        if data["$type"] == "Island":
            self.platform = data["Entries"][index]
            info = CAT.island(self.platform["T"])
            if not info or not info.get("buildAreas"):
                raise ValueError("No platform build area")
            self.area, _, self.bounds = agent._platform_notches(
                info, self.platform.get("R", 0)
            )
            data = self.platform.setdefault("B", {"$type": "Building", "Entries": []})
        self.entries = data.setdefault("Entries", [])
        self.refresh()

    def refresh(self):
        self.occ = {p: i for i, e in enumerate(self.entries) for p in tiles(e)}

    def free(self, p):
        return (
            0 <= p[2] <= 2
            and (self.area is None or p[:2] in self.area)
            and p not in self.occ
            and p not in self.reserved
        )

    def cell(self, p):
        i = self.occ.get(p)
        return {
            "pos": p,
            "free": self.free(p),
            "id": i,
            "entry": self.entries[i] if i is not None else None,
        }

    def rectangles(self, w, h, z):
        if not self.area or min(w, h) <= 0:
            raise ValueError("Need platform and positive dimensions")
        return [
            (x, y, z)
            for x, y in sorted(self.area)
            if all(self.free((x + i, y + j, z)) for i in range(w) for j in range(h))
        ]

    def probe(self, t, p, d=0):
        t = CAT.resolve_building(ALIASES.get(t, t))
        if not CAT.building(t):
            raise ValueError(t)
        e = {"T": t, "X": p[0], "Y": p[1], "L": p[2], "R": bp.parse_direction(d)}
        conflicts = [self.cell(q) for q in tiles(e) if not self.free(q)]
        if error := bp.layer_violation(t, p[2]):
            conflicts.append({"pos": p, **error})
        return {"allowed": not conflicts, "entry": e, "conflicts": conflicts}

    def place(self, t, p, d=0):
        r = self.probe(t, p, d)
        if not r["allowed"]:
            raise ValueError(r)
        i = len(self.entries)
        self.entries.append(r["entry"])
        self.occ.update({q: i for q in tiles(r["entry"])})
        return i

    def paste(
        self,
        entries,
        offset=(0, 0, 0),
        rotation=0,
        mirror=False,
        count=1,
        stride=(0, 0, 0),
    ):
        """Reflect across local X axis, then rotate around origin. Atomic batch."""
        start = len(self.entries)
        source = list(entries)
        try:
            for k in range(count):
                for e in deepcopy(source):
                    x, y, z = pos(e)
                    t = e["T"]
                    d = e.get("R", 0)
                    if mirror:
                        y = -y
                        d = -d
                        t = CAT.building(t)["ports"].get("mirroredId") or {
                            CW: CCW,
                            CCW: CW,
                        }.get(t, t)
                    x, y = bp.rotate_offset_cw(x, y, rotation % 4)
                    p = tuple(
                        a + b + k * c for a, b, c in zip((x, y, z), offset, stride)
                    )
                    i = self.place(t, p, (d + rotation) % 4)
                    self.entries[i] = {**e, **self.entries[i]}
            return list(range(start, len(self.entries)))
        except Exception:
            del self.entries[start:]
            self.refresh()
            raise

    def belt_path(self, points, *, entry=None, exit=None):
        path = {"points": points}
        if entry is not None:
            path["entry"] = entry
        if exit is not None:
            path["exit"] = exit
        return self.belt_paths([path])

    def belt_paths(self, paths):
        """Compile one network, sharing trunks and inferring junctions atomically."""
        return self.paste(geometry.compile_paths(paths))

    def junction(self, at, inputs, outputs):
        """Inputs and outputs are outward-facing sides of the cell."""
        part = geometry.match(
            geometry.point(at),
            list(map(bp.parse_direction, inputs)),
            list(map(bp.parse_direction, outputs)),
        )
        return self.paste([part])[0]

    def pipe_tree(self, sources, consumers, **options):
        from cad_tree import grow

        return grow(self, sources, consumers, **options)

    def macro(self, module, **options):
        from cad_macro import instantiate

        return instantiate(self, module, **options)

    def bundle(self, nets, **options):
        from cad_bundle import bundle

        return bundle(self, nets, **options)

    def route(self, a, b, out=0, inp=0, lifts=False, layers=None, *, penalty=None):
        if not self.area:
            raise ValueError("Routing requires a bounded platform")
        src, d = ports(self.entries[a])[1][out]
        dst, face = ports(self.entries[b])[0][inp]
        allowed = set(range(3) if layers is None else layers)
        if not allowed <= {0, 1, 2} or not {src[2], dst[2]} <= allowed:
            raise ValueError("Route endpoints must be on allowed layers 0..2")
        goal = (dst, (face + 2) % 4)
        start = (step(src, d), d)
        best = {start: 0}
        used = {start: frozenset()}
        prev = {}
        queue = [(0, 0, start)]
        while queue:
            _, cost, state = heappop(queue)
            if cost != best[state]:
                continue
            if state == goal:
                path = []
                while state != start:
                    state, e = prev[state]
                    path.append(e)
                return self.paste(path[::-1])
            p, d = state
            if not self.free(p):
                continue
            for t, rotation, nd, dz, w in geometry.catalog()[1][d]:
                if dz and (
                    not lifts
                    or p[2] + dz not in allowed
                    or (abs(dz) == 2 and 1 not in allowed)
                ):
                    continue
                r = self.probe(t, p, rotation)
                if not r["allowed"]:
                    continue
                q = step((p[0], p[1], p[2] + dz), nd)
                nxt = q, nd
                if penalty:
                    w += sum(penalty.get(cell, 0) for cell in tiles(r["entry"]))
                if cost + w >= best.get(nxt, float("inf")):
                    continue
                footprint = tiles(r["entry"])
                if not used[state].isdisjoint(footprint) or q in used[state]:
                    continue
                used[nxt] = used[state].union(footprint)
                best[nxt] = cost + w
                prev[nxt] = state, r["entry"]
                heappush(
                    queue,
                    (cost + w + sum(abs(x - y) for x, y in zip(q, dst)), cost + w, nxt),
                )
        raise ValueError(f"No route {a}:{out} -> {b}:{inp} after {len(best)} states")

    def repair(self):
        """Bridge a gap or reorient an isolated belt between unique facing ports."""
        g = Graph(self)
        holes = defaultdict(list)
        for i, k, n, p, d in g.missing:
            q = step(p, d)
            j = self.occ.get(q)
            if self.free(q) or (
                j is not None
                and self.entries[j]["T"].startswith("BeltDefault")
                and not g.adj[j]
                and not g.rev[j]
            ):
                holes[q].append((k, d))
        fixed = []
        for p, ends in holes.items():
            if len(ends) != 2 or ends[0][0] == ends[1][0]:
                continue
            di, do = sorted(ends)
            d = (do[1]) % 4
            turn = (di[1] + 2 - d) % 4
            if turn != 2:
                t = {0: BELT, 1: LEFT + "Mirrored", 3: LEFT}[turn]
                if p in self.occ:
                    j = self.occ[p]
                    self.entries[j].update(T=t, R=d)
                    fixed.append(j)
                else:
                    fixed.append(self.place(t, p, d))
        return fixed


class Graph:
    def __init__(self, board):
        self.entries = board.entries
        self.ids = range(len(self.entries))
        self.adj = [set() for _ in self.ids]
        self.rev = [set() for _ in self.ids]
        self.edges = []
        self.missing = []
        self.inputs = []
        self.outputs = []
        lookup = {}
        for i, e in enumerate(self.entries):
            if e["T"] == IN:
                self.inputs.append(i)
            if e["T"] == OUT or e["T"].startswith("Trash"):
                self.outputs.append(i)
            for k, group in enumerate(ports(e)):
                for n, (p, d) in enumerate(group):
                    lookup[k, p, d] = i, n
        for (k, p, d), (i, n) in lookup.items():
            other = lookup.get((1 - k, step(p, d), (d + 2) % 4))
            if other is None:
                if not self.entries[i]["T"].startswith("Trash"):
                    self.missing.append((i, k, n, p, d))
            elif k:
                j, m = other
                self.adj[i].add(j)
                self.rev[j].add(i)
                self.edges.append((i, n, j, m))

    def components(self, links=()):
        adj = [a | b for a, b in zip(self.adj, self.rev)]
        for i, j in links:
            adj[i].add(j)
            adj[j].add(i)
        remaining = set(self.ids)
        groups = []
        while remaining:
            group = walk(adj, [min(remaining)])
            remaining -= group
            groups.append(sorted(group))
        return groups
