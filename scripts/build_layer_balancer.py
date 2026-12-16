"""1x1 two-floor balancer. Each column shares its input between L0 and L1."""

import argparse
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from cad import Board, Graph, bp, pos
from cad_verify import verify


def build():
    b = Board()
    b.root["BP"]["Icon"] = {
        "Data": ["icon:Number2", "icon:building.Splitter1To2Variant", None, None]
    }
    for i, x in enumerate((5, 8, 11, 14)):
        port = 8 + i
        y = 4 + min(i, 3 - i)
        paths = []
        for z in (0, 1):
            b.place("input", (port, 2, z), 1)
            b.place("output", (port, 17, z), 1)
            via = x + (1 if z == 0 else -1)
            start = [(port, 3, z), (port, y, z), (x, y, z), (x, 8, z)]
            for dest in (0, 1):
                cross = (
                    []
                    if z == dest
                    else [(via, 8, z), (via, 9, z), (via, 9, dest), (via, 11, dest)]
                )
                end = [
                    (x, 11, dest),
                    (x, 19 - y, dest),
                    (port, 19 - y, dest),
                    (port, 16, dest),
                ]
                paths.append(start + cross + end)
        b.belt_paths(paths)
    return b


def check(b):
    spec = {
        "platform": "Foundation_1x1",
        "layers": [0, 1],
        "operation": "identity",
        "inputs": [{"side": "N", "lanes": 4}],
        "outputs": [{"side": "S", "lanes": 4}],
    }
    report = verify(b, spec)
    if report["status"] != "PASS":
        raise ValueError(report["issues"][:3])
    # Independently propagate one unit from each input assuming unblocked
    # round-robin splitters. The capacity solver alone cannot prove fairness.
    g = Graph(b)
    for source in g.inputs:
        pending = [(source, Fraction(1))]
        sinks = defaultdict(Fraction)
        while pending:
            i, weight = pending.pop()
            if i in g.outputs:
                sinks[pos(b.entries[i])] += weight
                continue
            if len(g.adj[i]) > 1 and not b.entries[i]["T"].startswith("Splitter1To2"):
                raise ValueError("Unexpected distributor")
            pending.extend((j, weight / len(g.adj[i])) for j in g.adj[i])
        x = pos(b.entries[source])[0]
        if sinks != {(x, 17, z): Fraction(1, 2) for z in (0, 1)}:
            raise ValueError((source, sinks))
    return report["output"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    code = bp.encode(build().root)
    loaded = Board(bp.decode(code))
    print(check(loaded), len(loaded.entries))
    with args.output.open("x", encoding="ascii") as file:
        file.write(code)
