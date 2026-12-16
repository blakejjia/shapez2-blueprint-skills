"""Compile a mirrored 2x4 stacker factory from disjoint CAD routes."""

import argparse
import json
from pathlib import Path

from cad import Board, bp
from cad_geometry import match
from cad_verify import verify


def make_spec():
    # Solid, distinguishable bottom and top shapes for all four production groups.
    bottom = ["CrCrCrCr", "RgRgRgRg", "SbSbSbSb", "WyWyWyWy"]
    top = ["RuRuRuRu", "CuCuCuCu", "WmWmWmWm", "ScScScSc"]

    def group(side, shapes):
        return {
            "side": side,
            "lanes": 4 * len(shapes),
            "shape": [q for q in shapes for _ in range(4)],
        }

    return {
        "platform": "Foundation_2x4",
        "layers": [0, 1],
        "rate": 180,
        "inputs": [group("N", bottom), group("W", top[:2]), group("E", top[2:][::-1])],
        "outputs": [group("S", [a + ":" + b for a, b in zip(bottom, top)])],
    }


def lane_spec():
    """Give each input its own full shape to check both the pairing and the layer."""
    s = make_spec()
    s["inputs"] = []
    s["outputs"] = []

    def probe(n):
        return "".join("CRSW"[(n >> (2 * j)) % 4] + "u" for j in range(4))

    def group(side, z, shapes):
        return {"side": side, "layers": [z], "lanes": len(shapes), "shape": shapes}

    for z in range(2):
        bottom = [probe(z * 16 + j) for j in range(16)]
        west = [probe(32 + z * 16 + j) for j in range(8)]
        east = [probe(40 + z * 16 + j) for j in range(8)]
        s["inputs"].extend(
            [group("N", z, bottom), group("W", z, west), group("E", z, east)]
        )

        # From each outside edge inward, the first bank takes side lanes
        # in reverse order. The inner bank takes them in increasing order.
        def ordered(rows):
            return rows[:4][::-1] + rows[4:]

        top = ordered(west) + ordered(east)[::-1]
        s["outputs"].append(group("S", z, [a + ":" + c for a, c in zip(bottom, top)]))
    return s


def build(routes):
    b = Board(platform="Foundation_2x4")

    def part(x, y, z, ins, outs):
        e = match((x, y, z), ins, outs)
        b.place(e["T"], (x, y, z), e["R"])

    for k in range(0, len(routes), 3):
        north, west, south = routes[k : k + 3]
        x, base, _ = north[-1]
        out = south[0][0]
        direction = 0 if out > x else 2
        for j in range(6):
            y = base + 1 + j
            b.place("StackerStraightInternalVariant", ((x + out) // 2, y, 0), direction)
            for z in (0, 1):
                part(x, y, z, [3], [direction, 1] if j < 5 else [direction])
            part(
                out, y, 0, [(direction + 2) % 4, 3] if j else [(direction + 2) % 4], [1]
            )
        b.place("input", (north[0][0], 2, north[0][2]), 1)
        b.place("input", (-18, west[0][1], west[0][2]), 0)
        b.place("output", (south[-1][0], 37, south[-1][2]), 1)
        for path, entry in [(north, 1), (west, 0), (south, 1)]:
            b.belt_path(path, entry=entry, exit=1)
    b.paste(b.entries, offset=(39, 0, 0), mirror=True, rotation=2)
    b.root["BP"]["Icon"] = {
        "Data": [
            "icon:Number2",
            "icon:building.StackerStraightVariant",
            "icon:Number2",
            None,
        ]
    }
    return b


def export(folder):
    source = (
        Path(__file__).resolve().parents[1] / "references/data/dual_stack_routes.json"
    )
    b = build(json.loads(source.read_text(encoding="utf-8-sig")))
    code = bp.encode(b.root)
    for spec in [make_spec(), lane_spec()]:
        r = verify(Board(bp.decode(code)), spec)
        if r["status"] != "PASS" or r["output"] != 5760:
            raise ValueError(r["issues"][:5])
        print(r["status"], r["output"], len(r["shapes"]), r["warnings"][:2])
    for name, data in [
        ("stack.json", json.dumps(make_spec(), indent=2)),
        ("lanes.json", json.dumps(lane_spec(), indent=2)),
        ("stack.spz2bp", code),
    ]:
        with (folder / name).open("x", encoding="utf8") as f:
            f.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    export(parser.parse_args().folder)
