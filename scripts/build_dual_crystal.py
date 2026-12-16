"""Two independent crystal lines with four two-floor side inlets."""

import argparse
from pathlib import Path

from cad import Board, Graph, bp, pos
from cad_tree import parts
from cad_verify import verify

CRYSTAL = "CrystalGeneratorDefaultInternalVariant"


def pipe(b, x, y, z, *faces):
    t, r = parts()[0][frozenset(faces)]
    b.place(t, (x, y, z), r)


def rise(b, x, y, low, high):
    t, r = next((t, r) for t, r, _, dz, d in parts()[1][low] if dz == 1 and d == high)
    b.place(t, (x, y, 0), r)


def bank(b, x, y):
    for k in range(6):
        v = y + 2 * k
        b.place(CRYSTAL, (x + 2, v, 0))
        b.place("belt", (x + 1, v, 0))
        b.junction((x, v, 0), [3], [0, 1] if k < 5 else [0])
        b.junction((x + 3, v, 0), [2, 3] if k else [2], [1])
        if k < 5:
            b.place("belt", (x, v + 1, 0), 1)
        b.place("belt", (x + 3, v + 1, 0), 1)
        rise(b, x + 1, v + 1, 0, 2)
        for h in (v, v + 1):
            if h == y and y < 20:
                continue
            faces = [0] if h == v + 1 else []
            if h > y + 1 or y > 20:
                faces.append(3)
            if h < y + 11 or y < 20:
                faces.append(1)
            pipe(b, x, h, 1, *faces)
    return b.occ[x, y, 0], b.occ[x + 3, y + 11, 0]


def half():
    top = 6
    b = Board(platform="Foundation_2x2")
    b.reserved.update((x, y, z) for x, y in b.area if x >= 20 for z in range(3))
    nets = []
    for row, y in enumerate((top, 28 - top)):
        dy = 1 if not row else -1
        rail = y + 12 if not row else y - 1
        for i in range(4):
            x = 4 + 4 * i
            a, c = bank(b, x, y)
            z = row
            u = 8 + i
            v = u
            nets.extend(
                [
                    (b.place("input", (u, 2, z), 1), 0, a, 0),
                    (c, 0, b.place("output", (v, 37, z), 1), 0),
                ]
            )
        for x in range(4, 17):
            faces = [2]
            if x < 16:
                faces.append(0)
            if x % 4 == 0:
                faces.append(3 if not row else 1)
            pipe(b, x, rail, 1, *faces)
        first = 8 if not row else 31
        for z in (0, 1):
            for k in range(4):
                v = first + k * dy
                b.place("fluid_in", (2, v, z))
                pipe(
                    b,
                    3,
                    v,
                    z,
                    2,
                    3 if not row else 1,
                    *([1 if not row else 3] if k < 3 or z else []),
                )
        rise(b, 3, first - dy, 1 if not row else 3, 1 if not row else 3)
        for v in range(first + 4 * dy, rail, dy):
            pipe(b, 3, v, 1, 1, 3)
        pipe(b, 3, rail, 1, 3 if not row else 1, 0)
    return b, nets


def spec():
    # Probe each isolated supply with a distinct color. The blueprint has no fixed colors.
    colors = (("r", "g"), ("b", "y"))
    fluids = []
    inputs = []
    outputs = []
    for z in (0, 1):
        probes = [
            "Cu------",
            "--Ru----",
            "----Su--",
            "------Wu",
            "CuRu----",
            "--RuSu--",
            "----SuWu",
            "Cu----Wu",
        ]
        expected = []
        for x, pair in zip((2, 37), colors):
            for start, color in zip((8, 28), pair):
                for y in range(start, start + 4):
                    fluids.append({"at": [x, y, z], "color": color, "rate": 1800})
        for i, shape in enumerate(probes):
            expected.append(shape.replace("--", "c" + colors[i // 4][z]))
        inputs.append({"side": "N", "lanes": 8, "layers": [z], "shape": probes})
        outputs.append({"side": "S", "lanes": 8, "layers": [z], "shape": expected})
    return {
        "platform": "Foundation_2x2",
        "layers": [0, 1, 2],
        "operation": "crystal",
        "preserve_io_layer": True,
        "inputs": inputs,
        "outputs": outputs,
        "fluids": fluids,
    }


def generate():
    b, nets = half()
    b.bundle(
        nets,
        layers=[0, 1, 2],
        lifts=True,
        backend="native",
        router={"steps": 300, "lift_cost": 3},
    )
    b.reserved.clear()
    b.paste(b.entries, offset=(39, 0, 0), mirror=True, rotation=2)
    b.root["BP"]["Icon"] = {
        "Data": [
            "icon:Number2",
            "icon:building.CrystalGeneratorDefaultVariant",
            None,
            None,
        ]
    }
    return b


def check(b):
    r = verify(b, spec())
    if r["status"] != "PASS":
        raise ValueError(r["issues"][:5])
    nets = r["fluid"]["networks"]
    if len(nets) != 4 or any(
        len(n["sources"]) != 8 or len(n["loads"]) != 24 or n["used"] != 14400
        for n in nets
    ):
        raise ValueError("Unexpected fluid allocation")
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    code = bp.encode(generate().root)
    loaded = Board(bp.decode(code))
    r = check(loaded)
    print(len(loaded.entries), r["output"], r["warnings"][:2])
    with args.output.open("x", encoding="ascii") as out:
        out.write(code)
