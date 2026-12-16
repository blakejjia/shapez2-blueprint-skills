"""North to south quadrant modules. All lanes stay on their input floor."""

from pathlib import Path

from cad import CCW, CW, Board, bp, pos
from cad_verify import verify

CUT = "CutterDefaultInternalVariant"
HALF = "CutterHalfInternalVariant"
SWAP = "HalvesSwapperDefaultInternalVariant"


def subtract_bank(b, x, y, z, count, inlet, outlet):
    """Parallel 45/min branches. The swapper reunites SW+NW with SE."""
    for j in range(count):
        u = x + 2 * j
        b.place(CUT, (u, y + 1, z), 1)
        for h, t in enumerate((CCW, HALF, CW), 2):
            b.place(t, (u, y + h, z), 1)
            b.place("belt", (u + 1, y + h, z), 1)
        b.place(SWAP, (u, y + 5, z), 1)
        # The complementary swapper output is empty on every branch.
    end = x + 2 * count - 2
    for u in range(x, end + 1):
        active = (u - x) % 2 == 0

        def arms(center, u=u):
            return ([2] if x < u <= center else []) + ([0] if center <= u < end else [])

        b.junction(
            (u, y, z),
            [2 if inlet is None else 3 if u == inlet else 0 if u < inlet else 2],
            arms(x if inlet is None else inlet) + ([1] if active else []),
        )
        b.junction(
            (u, y + 6, z),
            arms(x if outlet is None else outlet) + ([3] if active else []),
            [2 if outlet is None else 1 if u == outlet else 0 if u < outlet else 2],
        )
    return b.occ[inlet if inlet is not None else x, y, z], b.occ[
        outlet if outlet is not None else x, y + 6, z
    ]


def row_layout(shift, flip, pair, off):
    b = Board(platform="Foundation_1x4")
    b.reserved.update((x, y, z) for x, y in b.area if x >= 20 for z in range(3))
    nets = []
    for col in range(4):
        x = -17 + shift + 9 * col
        u = -12 + 20 * (col // 2) + 2 * (col % 2)
        for z in (0, 1):
            lo = off if col % 2 == 0 else 6 - off
            a, c = subtract_bank(b, x + 1, 6, z, 4, x + 1 + lo, x + 1 + lo)
            h, k = subtract_bank(b, x + 1, 3 + 7 * (z ^ flip), 2, 4, None, None)
            for j, (v, w) in enumerate([(h, k), (a, c)]):
                i = u + (j ^ pair)
                src = b.place("input", (i, 2, z), 1)
                dst = b.place("output", (i, 17, z), 1)
                nets.extend([(src, 0, v, 0), (w, 0, dst, 0)])
    return b, nets


def keep(b, z):
    for x in (8, 9):
        b.place("input", (x, 2, z), 1)
        b.place("output", (x, 17, z), 1)
    for y in (4, 10):
        for x in range(6, 9):
            b.junction(
                (x, y, z),
                [3 if x == 8 and y == 4 else 0],
                ([2] if x > 6 else []) + [1],
            )
            b.junction(
                (x, y + 5, z),
                [3] + ([0 if y == 4 else 2] if x != (8 if y == 4 else 6) else []),
                [2 if y == 4 else 0],
            )
            b.place(HALF, (x, y + 1, z), 1)
            b.place(CW, (x, y + 2, z), 1)
            b.place(HALF, (x, y + 3, z), 1)
            b.place(CCW, (x, y + 4, z), 1)
    b.place("belt", (8, 3, z), 1)
    b.belt_path([(9, 3, z), (9, 10, z)], exit=2)
    b.belt_path([(5, 9, z), (5, 16, z), (8, 16, z)], entry=2, exit=1)
    b.belt_path([(9, 15, z), (9, 16, z)], entry=0, exit=1)


def finish(b, path, remove):
    b.root["BP"]["Icon"] = {
        "Data": [
            "icon:Number2",
            "icon:building.CutterDefaultVariant"
            if remove
            else "icon:building.CutterHalfVariant",
            "shape:--RuRuRu" if remove else "shape:Ru------",
            None,
        ]
    }
    code = bp.encode(b.root)
    loaded = Board(bp.decode(code))
    shapes = ["CrRgSbWy", "CgRbSyWr", "CbRySrWg", "CyRrSgWb"]
    if remove:
        shapes = [shape for shape in shapes for _ in range(4)]
    expected = ["--" + a[2:] if remove else a[:2] + "------" for a in shapes]
    spec = {
        "platform": b.platform["T"],
        "layers": [0, 1, 2] if remove else [0, 1],
        "preserve_io_layer": True,
        "allow_trash": False,
        "inputs": [
            {"side": "N", "lanes": len(shapes), "layers": [0, 1], "shape": shapes}
        ],
        "outputs": [
            {"side": "S", "lanes": len(expected), "layers": [0, 1], "shape": expected}
        ],
    }
    r = verify(loaded, spec)
    print(len(b.entries), r["status"], r["output"], r["issues"][:3], r["warnings"][:2])
    if r["status"] != "PASS":
        raise ValueError("Rejected blueprint")
    with Path(path).open("x", encoding="ascii") as out:
        out.write(code)


def generate(remove):
    if remove:
        b, nets = row_layout(1, 0, 0, 5)
        b.bundle(
            nets,
            layers=[0, 1, 2],
            lifts=True,
            backend="native",
            router={"steps": 350, "lift_cost": 3},
        )
        b.reserved.clear()
    else:
        b = Board()
        for z in (0, 1):
            keep(b, z)
    copies = []
    for e in b.entries:
        x = pos(e)[0] + int(e["T"] == SWAP)
        copies.append({**e, "X": x, "T": {CW: CCW, CCW: CW}.get(e["T"], e["T"])})
    b.paste(copies, offset=(sum(b.bounds[:2]), 0, 0), mirror=True, rotation=2)
    return b


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["keep", "remove"])
    parser.add_argument("output")
    args = parser.parse_args()
    remove = args.operation == "remove"
    finish(generate(remove), args.output, remove)
