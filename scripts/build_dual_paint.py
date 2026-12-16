"""Two independent mirror-image painting lines on a 2x4 foundation."""

import argparse
import json
from pathlib import Path

from cad import Board, bp
from cad_geometry import match
from cad_tree import parts
from cad_verify import verify


def make_spec(diagnostic=False):
    count = 8
    fluids = []
    for x, color in [(-18, "r"), (57, "b")]:
        for z in range(2):
            for start in [8, 28]:
                for y in range(start, start + 4):
                    ink = (
                        ("rgbc" if x < 0 else "mywr")[2 * (start == 28) + z]
                        if diagnostic
                        else color
                    )
                    fluids.append({"at": [x, y, z], "color": ink, "rate": 1800})
    # A distinct asymmetric probe per lane makes lane swaps observable.
    shapes = [
        "".join(
            (c + "u") if j == 0 or (i >> (j - 1)) & 1 else "--"
            for j, c in enumerate(("CRSW"[i // 8], "R", "S", "W"))
        )
        for i in range(2 * count)
    ]
    outputs = []
    for z in [0, 1]:
        result = []
        for i, s in enumerate(shapes):
            left = i < count
            lane = i if left else 2 * count - 1 - i
            ink = "r" if left else "b"
            if diagnostic:
                ink = ("rgbc" if left else "mywr")[2 * (lane % 2) + 1 - z]
            result.append(s.replace("u", ink))
        outputs.append(
            {"side": "S", "lanes": 2 * count, "layers": [z], "shape": result}
        )
    return {
        "platform": "Foundation_2x4",
        "layers": [0, 1],
        "inputs": [{"side": "N", "lanes": 2 * count, "shape": shapes}],
        "outputs": outputs,
        "rate": 180,
        "operation": "paint",
        "allow_internal_lifts": False,
        "preserve_io_layer": True,
        "fluids": fluids,
    }


def build():
    b = Board(platform="Foundation_2x4")

    def belt(x, y, layer, ins, outs):
        e = match((x, y, layer), ins, outs)
        b.place(e["T"], (x, y, layer), e["R"])

    def pipe(x, y, z, *faces):
        t, r = parts()[0][frozenset(faces)]
        b.place(t, (x, y, z), r)

    def up(x, y, lo, hi):
        for t, r, _, dz, f in parts()[1][lo]:
            if dz == 1 and f == hi:
                b.place(t, (x, y, 0), r)
                return
        raise ValueError((lo, hi))

    def bank(x, y, z, reverse):
        # Seven-cell distribution and collection rails. Outside lane bypasses.
        for j in range(7):
            u = x + 8 - j if reverse else x + j
            outward = 2 if reverse else 0
            branches = ([1] if j % 2 == 0 else []) + ([outward] if j < 6 else [])
            belt(u, y - 2, z, [3 if not j else (outward + 2) % 4], branches)
            belt(
                u,
                y + 2,
                z,
                [3 if d == 1 else d for d in branches],
                [1 if not j else (outward + 2) % 4],
            )
            if j % 2 == 0:
                for v in [y - 1, y + 1]:
                    belt(u, v, z, [3], [1])
                b.place(
                    "PainterDefaultInternalVariant" + ("" if reverse else "Mirrored"),
                    (u, y, z),
                    1,
                )

    def path(x, y, end, layer, turn=None, target=None):
        if turn is None or x == target:
            points = [(x, y, layer), (x, end, layer)]
        else:
            points = [
                (x, y, layer),
                (x, turn, layer),
                (target, turn, layer),
                (target, end, layer),
            ]
        points = [p for j, p in enumerate(points) if not j or p != points[j - 1]]
        if len(points) == 1:
            belt(x, y, layer, [3], [1])
        else:
            b.belt_path(points, entry=1, exit=1)

    bends = [3, 5, 4, 3, 3, 5, 4, 3]
    n = 4
    for i in range(n):
        x = -16 + 9 * i
        for z in range(2):
            bank(x, 8 + 8 * z, z, False)
            bank(x, 23 + 8 * z, z, True)
        for side in [0, 1]:
            outer = x + 8 * side
            inner = x + 2 + 4 * side
            lane = 2 * i + side
            src = -12 + lane + 16 * (lane // 4)
            for z in range(2):
                b.place("input", (src, 2, z), 1)
                b.place("output", (src, 37, z), 1)
            # The two layers trade travel columns in rows 12 and 27.
            path(src, 3, 5 if not side else 11, 0, bends[lane], outer)
            path(src, 3, 11, 1, bends[lane], inner)
            for z, a, c in [(0, outer, inner), (1, inner, outer)]:
                path(a, 12, 12, z, 12, c)
                path(a, 27, 27, z, 27, c)
            if not side:
                path(outer, 11, 11, 0)
            path(inner, 13, 19, 0)
            path(inner, 20, 20, 0, 20, outer)
            if not side:
                path(outer, 21, 26, 0)
            path(outer, 13, 13 if not side else 19, 1)
            if not side:
                path(outer, 19, 19, 1)
            path(outer, 20, 20, 1, 20, inner)
            path(inner, 21, 26, 1)
            if side:
                path(outer, 26, 26, 0)
                path(outer, 28, 28, 1)
            path(inner, 28, 36, 0, 39 - bends[lane], src)
            path(outer, 34 if side else 28, 36, 1, 39 - bends[lane], src)
    # Feed the two manifolds from opposite layers. Each crossover over a
    # through belt uses a pair of vertical elbows in the adjacent row.
    for row in [8, 28]:
        for z in [0, 1]:
            trunk = (10 if z else 14) + (15 if row == 28 else 0)
            for y in range(row, row + 4):
                b.place("fluid_in", (-18, y, z))
            lo = min(row, trunk)
            hi = max(row + 3, trunk)
            for y in range(lo, hi + 1):
                faces = (
                    ([2] if row <= y < row + 4 else [])
                    + ([0] if y == trunk else [])
                    + ([3] if y > lo else [])
                    + ([1] if y < hi else [])
                )
                pipe(-17, y, z, *faces)
            dy = 1 if z else -1
            for i in range(n):
                x = -16 + 9 * i
                for j in range(9):
                    u = x + j
                    if j in (2, 6):
                        pipe(u, trunk + dy, 1 - z, 0, 2)
                    elif j % 2:
                        # Painter to supply rail, then turn across a belt.
                        up(u, trunk - dy, 3, 1)
                        along = 2 if j in (1, 5) else 0
                        pipe(
                            u, trunk, z, 1, 3, *([along] if j != 7 or i < n - 1 else [])
                        )
                        bridge = (along + 2) % 4
                        back = 3 if z else 1
                        up(u, trunk + dy, bridge if z else back, back if z else bridge)
                    elif j != 8 or i < n - 1:
                        pipe(u, trunk, z, 2, 0)
    b.paste(b.entries, offset=(39, 0, 0), mirror=True, rotation=2)
    b.root["BP"]["Icon"] = {
        "Data": [
            "icon:Number2",
            "icon:building.PainterDefaultVariant",
            "icon:Number2",
            None,
        ]
    }
    return b


def export(folder):
    spec = make_spec()
    code = bp.encode(build().root)
    for probe in (spec, make_spec(True)):
        r = verify(Board(bp.decode(code)), probe)
        if r["status"] != "PASS" or r["output"] != 5760:
            raise ValueError(r["issues"][:4])
        print(
            r["status"],
            r["output"],
            [n["external_used"] for n in r["fluid"]["networks"]],
        )
    for ext, data in [(".json", json.dumps(spec, indent=2)), (".spz2bp", code)]:
        with (folder / ("double" + ext)).open("x", encoding="utf8") as f:
            f.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    export(args.folder)
