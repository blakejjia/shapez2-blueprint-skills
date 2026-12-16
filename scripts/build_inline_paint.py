"""Two-by-two inline painter matching the paired crystal generator."""

import argparse
from pathlib import Path

from build_dual_crystal import pipe, rise
from build_dual_crystal import spec as crystal_spec
from cad import Board, Graph, bp, pos
from cad_native import Congestion
from cad_verify import verify


def bank(b, x, y):
    for k in range(4):
        v = y + 2 * k
        b.place("painter", (x + 2, v, 0))
        b.place("belt", (x + 1, v, 0))
        b.junction((x, v, 0), [3], [0, 1] if k < 3 else [0])
        b.junction((x + 3, v, 0), [2, 3] if k else [2], [1])
        if k < 3:
            b.place("belt", (x, v + 1, 0), 1)
        b.place("belt", (x + 3, v + 1, 0), 1)
        rise(b, x + 1, v + 1, 0, 2)
        for h in (v, v + 1):
            if h == y and y < 20:
                continue
            faces = [0] if h == v + 1 else []
            if h > y + 1 or y > 20:
                faces.append(3)
            if h < y + 7 or y < 20:
                faces.append(1)
            pipe(b, x, h, 1, *faces)
    return b.occ[x, y, 0], b.occ[x + 3, y + 7, 0]


def half(top):
    b = Board(platform="Foundation_2x2")
    b.reserved.update((x, y, z) for x, y in b.area if x >= 20 for z in range(3))
    nets = []
    for z, y in enumerate((top, 32 - top)):
        rail = y - 1 if z else y + 8
        for i in range(4):
            a, c = bank(b, 4 + 4 * i, y)
            u = 8 + i
            nets.extend(
                [
                    (b.place("input", (u, 2, z), 1), 0, a, 0),
                    (c, 0, b.place("output", (u, 37, z), 1), 0),
                ]
            )
        for x in range(4, 17):
            if x == 4 and not z:
                rise(b, x, rail + 1, 2, 3)
                pipe(b, x, rail, 1, 3, 1, 0)
                continue
            faces = [2]
            if x < 16:
                faces.append(0)
            if x % 4 == 0:
                faces.append(1 if z else 3)
            pipe(b, x, rail, 1, *faces)
        if not z:
            rail += 1
        for v in range(8, 12):
            b.place("fluid_in", (2, v, z))
            pipe(b, 3, v, z, 2, 1, *([3] if v > 8 else []))
        for v in range(12, rail):
            pipe(b, 3, v, z, 1, 3)
        pipe(b, 3, rail, z, 3, 0)
    return b, nets


def generate():
    for levels in ([0, 1], [0, 1, 2]):
        for top in (8, 9, 7, 10):
            b, nets = half(top)
            try:
                r = b.bundle(
                    nets,
                    layers=levels,
                    lifts=True,
                    backend="native",
                    router={"steps": 150, "lift_cost": 3},
                )
            except Congestion:
                continue
            b.reserved.clear()
            b.paste(b.entries, offset=(39, 0, 0), mirror=True, rotation=2)
            b.root["BP"]["Icon"] = {
                "Data": [
                    "icon:Number2",
                    "icon:building.PainterDefaultVariant",
                    None,
                    None,
                ]
            }
            print(levels, top, r["passes"])
            return b
    raise ValueError("No routing found")


def spec():
    s = crystal_spec()
    s["operation"] = "paint"
    s["fluids"] = [v for v in s["fluids"] if v["at"][1] < 12]
    for v in s["fluids"]:
        x, _, z = v["at"]
        v["color"] = ("rg" if x == 2 else "by")[z]
    for z, row in enumerate(s["outputs"]):
        row["shape"] = [
            a.replace("u", ("rg" if i < 4 else "by")[z])
            for i, a in enumerate(s["inputs"][z]["shape"])
        ]
    return s


def check(b):
    s = spec()
    r = verify(b, s)
    print(
        r["status"],
        r["output"],
        r["issues"][:2],
        [(n["used"], len(n["loads"])) for n in r["fluid"]["networks"]],
    )
    if r["status"] != "PASS":
        raise ValueError("Rejected")
    g = Graph(b)
    for group in g.components():
        if not set(group).intersection(g.inputs):
            continue
        src = [pos(b.entries[i]) for i in group if i in g.inputs]
        dst = [pos(b.entries[i]) for i in group if i in g.outputs]
        if len(src) != 1 or dst != [(src[0][0], 37, src[0][2])]:
            raise ValueError((src, dst))
    return r


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    code = bp.encode(generate().root)
    loaded = Board(bp.decode(code))
    check(loaded)
    with args.output.open("x", encoding="ascii") as out:
        out.write(code)
