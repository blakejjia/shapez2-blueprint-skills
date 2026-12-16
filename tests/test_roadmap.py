import sys
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bp as cli
from cad import CCW, Board, bp, ports
from cad_feasible import assess
from cad_fluid import CROSS, networks, sockets
from cad_tree import parts
from cad_verify import verify


def sample(k):
    return cli.read(ROOT / f"references/tree-{k}.json")


class TreeTests(unittest.TestCase):
    def test_roundtrip(self):
        s = sample("spec")
        b = Board(bp.decode(bp.encode(cli.build(sample("plan"), s).root)))
        report = verify(b, s)
        self.assertEqual((report["status"], report["output"]), ("PASS", 180))
        self.assertEqual(report["fluid"]["networks"][0]["used"], 1800)
        ids = [b.occ[10, y, z] for y in (8, 11) for z in (0, 1)]
        self.assertEqual(b.pipe_tree([b.occ[2, 9, 0]], ids, allow_vertical=True), [])
        s["fluids"][0]["rate"] = 900
        report = verify(b, s)
        self.assertEqual(report["output"], 90)
        self.assertIn("FLUID_LIMIT", [i["code"] for i in report["issues"]])
        for flag in ("allow_vertical_pipes", "allow_fluid_layer_sharing"):
            with self.assertRaises(ValueError):
                cli.build(sample("plan"), dict(s, **{flag: False}))

    def test_faces(self):
        for missing in range(4):
            faces = set(range(4)) - {missing}
            t, r = parts()[0][frozenset(faces)]
            self.assertEqual({d for _, _, d in sockets({"T": t, "R": r})}, faces)
        b = Board()
        a = b.place("fluid_in", (6, 8, 0))
        p = b.place("pipe", (7, 8, 0))
        sinks = [
            b.place("fluid_out", q, d)
            for q, d in [((8, 8, 0), 0), ((7, 7, 0), 3), ((7, 9, 0), 1)]
        ]
        self.assertEqual(b.pipe_tree([a], sinks), [p])
        self.assertEqual(b.entries[p]["T"], CROSS)

    def test_adjacent(self):
        b = Board()
        a = b.place("fluid_in", (6, 9, 0))
        p = b.place("painter", (7, 8, 0))
        q = b.place("painter", (8, 8, 0))
        self.assertEqual(b.pipe_tree([a], [p, q]), [])
        b.place("fluid_in", (9, 9, 0), 2)
        with self.assertRaisesRegex(ValueError, "Unrequested"):
            b.pipe_tree([a], [p, q])

    def test_mixer(self):
        b = Board()
        m = b.place("mixer", (9, 9, 0))
        for y, n in [(9, "a"), (8, "b")]:
            a = b.place("fluid_in", (5, y, 0))
            b.pipe_tree([a], [(m, n)])
        self.assertEqual(len(networks(b)[0]), 3)
        with self.assertRaises(ValueError):
            b.pipe_tree([a], [m])

    def test_rollback(self):
        b = Board()
        a = b.place("fluid_in", (6, 8, 0))
        b.place("pipe", (7, 8, 0))
        q = b.place("fluid_out", (7, 7, 0), 3)
        r = b.place("fluid_out", (12, 8, 0))
        b.reserved.add((11, 8, 0))
        before = deepcopy(vars(b))
        with self.assertRaisesRegex(ValueError, r"rolled back \[1\]"):
            b.pipe_tree([a], [q, r])
        self.assertEqual(vars(b), before)

    def test_detour(self):
        b = Board()
        a = b.place("fluid_in", (5, 8, 0))
        c = b.place("fluid_out", (13, 8, 0))
        b.reserved = {(9, y, 0) for x, y in b.area if x == 9}
        with self.assertRaises(ValueError):
            b.pipe_tree([a], [c])
        b.pipe_tree(
            [a],
            [c],
            layers=[0, 1],
            allow_vertical=True,
            allow_fluid_layer_sharing=False,
        )
        self.assertEqual(len(networks(b)[0]), 1)
        self.assertIn((9, 8, 1), b.occ)

    def test_source_colors(self):
        d = sample("plan")
        s = sample("spec")
        d["items"].insert(
            -1, {"op": "place", "type": "fluid_in", "id": "blue", "at": [2, 9, 1]}
        )
        d["items"][-1]["sources"].append("blue")
        s["fluids"].append({"at": [2, 9, 1], "color": "b"})
        with self.assertRaisesRegex(ValueError, "colors"):
            cli.build(d, s)
        s["fluids"][-1]["color"] = "r"
        self.assertEqual(verify(cli.build(d, s), s)["status"], "PASS")

    def test_middle(self):
        b = Board()
        a = b.place("fluid_in", (6, 8, 0))
        c = b.place("fluid_out", (8, 8, 2))
        b.reserved = {
            (x, y, z) for x, y in b.area for z in range(3) if (x, y) != (7, 8)
        }
        b.reserved.add((7, 8, 1))
        with self.assertRaises(ValueError):
            b.pipe_tree([a], [c], allow_vertical=True)
        b.reserved.remove((7, 8, 1))
        with self.assertRaises(ValueError):
            b.pipe_tree([a], [c], layers=[0, 2], allow_vertical=True)
        self.assertEqual(b.pipe_tree([a], [c], allow_vertical=True), [2])


class PlanningTests(unittest.TestCase):
    def test_bounds(self):
        s = sample("spec")
        s["planning"] = {"single_pass": True}
        r = assess(s)
        self.assertEqual(r["status"], "UNKNOWN")
        self.assertEqual(r["budgets"][0]["count"], 4)
        s["fluids"][0]["rate"] = 900
        self.assertIn("external fluid upper bound", assess(s)["violations"])
        s["inputs"][0]["lanes"] = 4
        self.assertIn("W L0 ports", assess(s)["violations"])

    def test_bottleneck(self):
        s = sample("spec")
        s["planning"] = {
            "single_pass": True,
            "reserved": [[x, y, z] for x, y in Board().area if x == 8 for z in [0, 1]],
        }
        self.assertIn("[0, 1] cut toward E", assess(s)["violations"])

    def test_benchmark(self):
        b = Board(platform="Foundation_1x2")
        x0, x1, _, _ = b.bounds
        s = {
            "platform": "Foundation_1x2",
            "layers": [0, 1],
            "operation": "paint",
            "inputs": [{"side": "N", "lanes": 8}],
            "outputs": [{"side": "S", "lanes": 8}],
            "planning": {"single_pass": True},
            "fluids": [
                {"at": [x, y, z], "color": "r"}
                for x, y in b.area
                if x in (x0, x1)
                for z in [0, 1]
            ],
        }
        r = assess(s)
        self.assertEqual(r["status"], "UNKNOWN")
        self.assertEqual(
            (r["budgets"][0]["count"], r["budgets"][0]["receivers"]), (64, 16)
        )

    def test_packing(self):
        s = sample("spec")
        s["planning"] = {"packing": [[[[8, 8, 0]]]] * 2}
        self.assertEqual(assess(s)["status"], "MACRO_INFEASIBLE")
        s["planning"]["budget"] = 1
        self.assertEqual(assess(s)["status"], "UNKNOWN")

    def test_macro(self):
        b = Board()
        module = {
            "parts": [
                {"type": "cw", "at": [2, 0, 1]},
                {"type": "painter", "at": [3, 0, 1]},
            ],
            "networks": [[[[0, 0, 0], [1, 0, 0], [1, 0, 1]]]],
            "reserved": [[0, 1, 0]],
            "contract": {"operation": "cw", "capacity": 45},
            "ports": {
                "in": {"kind": "in", "at": [0, 0, 0], "face": 2},
                "out": {"kind": "out", "at": [3, 0, 1], "face": 0},
                "red": {"kind": "fluid", "at": [3, 1, 1], "face": 1},
            },
        }
        r = b.macro(module, offset=[9, 8, 0], rotation=1, mirror=True, layers=[1, 0, 2])
        self.assertEqual(b.entries[0]["T"], CCW)
        self.assertEqual(r["contract"]["operation"], "ccw")
        self.assertEqual(r["ports"]["red"]["at"], (10, 11, 0))
        self.assertEqual(r["ports"]["out"]["face"], 1)
        self.assertEqual(r["reserved"], [(10, 8, 1)])
        self.assertEqual(ports(b.entries[-1])[1][0], ((9, 9, 0), 1))
        before = deepcopy(vars(b))
        with self.assertRaises(ValueError):
            b.macro(module, offset=[9, 8, 0], rotation=1, mirror=True, layers=[1, 0, 2])
        self.assertEqual(vars(b), before)

    def test_netlist(self):
        plan = cli.read(ROOT / "references/macro-plan.json")
        plan["nets"][0]["nets"][1]["rate"] = 180
        with self.assertRaisesRegex(ValueError, "capacity"):
            cli.build(plan)
        plan["nets"][0]["nets"][1]["rate"] = 90
        plan["nets"][0]["nets"][1]["shape"] = "RgSbWyCr"
        b = Board(bp.decode(bp.encode(cli.build(plan).root)))
        s = cli.read(ROOT / "references/macro-spec.json")
        self.assertEqual(verify(b, s)["status"], "PASS")


class BundleTests(unittest.TestCase):
    def test_retry(self):
        b = Board()
        for x, y, d in [(4, 8, 0), (15, 8, 0), (9, 6, 1), (9, 10, 1)]:
            b.place("belt", (x, y, 0), d)
        free = (
            {(x, 8) for x in range(5, 15)}
            | {(x, 5) for x in range(6, 14)}
            | {(x, y) for x in (6, 13) for y in (6, 7)}
            | {(9, 7), (9, 9)}
        )
        b.reserved = {(*p, 0) for p in b.area - free}
        nets = [(0, 0, 1, 0), (2, 0, 3, 0)]
        before = deepcopy(vars(b))
        with self.assertRaises(ValueError):
            b.bundle(nets, attempts=1)
        self.assertEqual(vars(b), before)
        self.assertEqual(b.bundle(nets)["passes"], 2)

    def test_flow(self):
        b = Board()
        for p in [(4, 8, 0), (15, 9, 0), (4, 9, 0), (15, 8, 0)]:
            b.place("belt", p)
        nets = [(0, 0, 1, 0), (2, 0, 3, 0)]
        b.reserved = {(*p, 0) for p in b.area if p[1] not in (8, 9)}
        with self.assertRaises(ValueError):
            b.bundle(nets, attempts=2)
        self.assertEqual(
            b.bundle(nets, exchange=True)["pairs"], [(0, 0, 3, 0), (2, 0, 1, 0)]
        )
