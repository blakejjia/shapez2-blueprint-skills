"""Diagonal cutter banks on the paired 2x4 platform."""

import json
from pathlib import Path

from cad import CCW, CW, Board, Graph, bp, pos
from cad_native import Congestion
from cad_synthesis import Factory
from cad_verify import verify

SWAP = "HalvesSwapperDefaultInternalVariant"


def build(f, extra, start, depth, spacing):
    b = f.board()
    b.reserved.update((x, y, 2) for x, y in b.area if x >= f.mid)
    nets = []
    for row in range(2):
        for i in range(len(f.xs)):
            z = i % 2
            col = i // 2
            u = f.xs[2 * col + row]
            x = start + (8 if extra else 7) * col + spacing * (col // 2)
            y = f.top + depth if not row else f.bottom - 7 - depth
            if not extra:
                y += 8 * z if not row else -8 * (1 - z)
            a = b.place("input", (u, f.top, z), 1)
            c = b.place("output", (u, f.bottom, z), 1)
            s = b.place("output", (f.left, f.ys[4 + col if row else 3 - col], z), 2)
            d = 1 if row else 3
            rail = 2 if extra else 1 - z
            lift = x + (6 - z if extra else 5)
            side = lift + (1 if extra and not z else -1)
            tail = x + (7 if extra else 6)
            for k in range(4):
                v = y + 2 * k
                b.junction((x, v, z), [3], [1])
                b.junction((x, v + 1, z), [3], [0, 1] if k < 3 else [0])
                b.place("CutterDefaultInternalVariant", (x + 1, v + 1, z))
                b.place(SWAP, (x + 3, v + 1, z))
                for j in (v, v + 1):
                    b.place(CCW, (x + 2, j, z))
                    b.place(CW, (x + 4, j, z))
                if lift > x + 5:
                    b.place("belt", (x + 5, v, z))
                b.belt_path(
                    [(lift, v, z), (lift, v, rail)],
                    entry=0,
                    exit=0 if side > lift else 2,
                )
                for h in range(x + 5, tail):
                    b.place("belt", (h, v + 1, z))
                if k:
                    b.junction((tail, v, z), [3], [1])
                b.junction((tail, v + 1, z), [2, 3] if k else [2], [1])
                faces = [2 if side > lift else 0]
                if k != (0 if row else 3):
                    faces.append((d + 2) % 4)
                turn = not extra and z != row and k == 3 * row
                b.junction((side, v, rail), faces, [2 if turn else d])
                if k < 3:
                    b.junction((side, v + 1, rail), [(d + 2) % 4], [d])
            nets.extend(
                [
                    (a, 0, b.occ[x, y, z], 0),
                    (b.occ[tail, y + 7, z], 0, c, 0),
                    (b.occ[side, y + 6 * row, rail], 0, s, 0),
                ]
            )
    return b, nets


def reflect(b):
    # Reflection flips physical ports but must preserve the shape operations.
    # The swapper has no mirrored variant. Re-anchor it on its other tile.
    copies = []
    for e in b.entries:
        _x, y, _z = pos(e)
        if e["T"] == SWAP:
            y -= 1
        copies.append({**e, "Y": y, "T": {CW: CCW, CCW: CW}.get(e["T"], e["T"])})
    b.reserved.clear()
    b.paste(copies, offset=(sum(b.bounds[:2]), 0, 0), mirror=True, rotation=2)


def main():
    import sys

    root = Path(__file__).resolve().parents[1] / "references"
    target = json.loads((root / "diagonal-spec.json").read_text())
    # Reuse the paired cutter's two-floor interface, independent of routing layers.
    f = Factory({**target, "layers": [0, 1], "operation": "cut"})
    for extra in (False, True):
        layouts = (
            [(-13, 2, 4), (-14, 2, 6), (-15, 2, 7)]
            if not extra
            else [(-12, 8, 0), (-15, 8, 3), (-14, 9, 2), (-16, 7, 4)]
        )
        for start, depth, spacing in layouts:
            b, nets = build(f, extra, start, depth, spacing)
            try:
                r = b.bundle(
                    nets,
                    layers=list(range(2 + extra)),
                    lifts=True,
                    backend="native",
                    router={"steps": 350, "lift_cost": 3},
                )
            except Congestion as e:
                print(extra, start, depth, str(e)[:70], flush=True)
                continue
            print(extra, start, depth, spacing, r["passes"], r["seed"], flush=True)
            reflect(b)
            b.root["BP"]["Icon"] = {
                "Data": [
                    "icon:Number2",
                    "icon:building.CutterDefaultVariant",
                    "icon:building.HalvesSwapperDefaultVariant",
                    None,
                ]
            }
            code = bp.encode(b.root)
            loaded = Board(bp.decode(code))
            groups = list(Graph(loaded).components())
            if len(groups) != 32 or any(
                len({pos(loaded.entries[i])[0] < f.mid for i in group}) != 1
                for group in groups
            ):
                raise ValueError("Expected 32 isolated input lanes")
            if any(
                pos(e)[2] == 2
                and not e["T"].startswith(("BeltDefault", "Lift", "Merger", "Splitter"))
                for e in loaded.entries
            ):
                raise ValueError("L2 is reserved for routing")
            report = verify(loaded, target)
            print(
                report["status"],
                report["output"],
                report["issues"][:4],
                report["warnings"][:2],
            )
            if report["status"] != "PASS":
                raise ValueError("Invalid route")
            with open(sys.argv[1], "x", encoding="ascii") as out:
                out.write(code)
            return
    raise RuntimeError("Routing budget exhausted")


if __name__ == "__main__":
    main()
