import itertools
import random
import sys
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bp as cli
from cad import Board, bp
from cad_design import explore
from cad_place import placements, solve
from cad_verify import verify


def read(name):
    return cli.read(ROOT / "references" / (name + ".json"))


class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.p = read("place-plan")
        self.s = read("macro-spec")

    def test_window_replay(self):
        before = deepcopy(self.p)
        report, win = solve(self.p, self.s, cli.build)
        self.assertEqual(self.p, before)
        self.assertEqual(report["status"], "FEASIBLE")
        self.assertEqual(report["stats"]["routes"], 2)
        self.assertTrue(win["plan"]["items"][-1]["mirror"])
        board = cli.build(win["plan"], self.s)
        self.assertTrue(all(y == 8 and z == 0 for x, y, z in board.occ))
        self.assertEqual(
            board.entries[:2],
            cli.build(
                {"platform": self.s["platform"], "items": self.p["items"]}
            ).entries,
        )
        self.assertEqual(
            verify(Board(bp.decode(win["code"])), self.s)["status"], "PASS"
        )

    def test_access_and_direct_contact(self):
        v = self.p["variables"][0]
        v["transforms"] = [{"mirror": True}]
        v["offsets"] = [[3, 8, 0]]
        self.assertEqual(solve(self.p, self.s, cli.build)[0]["status"], "FEASIBLE")
        self.p["items"].append({"op": "reserve", "cells": [[4, 8, 0]]})
        r, w = solve(self.p, self.s, cli.build)
        self.assertIsNone(w)
        self.assertEqual(r["status"], "MACRO_INFEASIBLE")

    def test_variable_collision(self):
        self.p["nets"] = []
        self.p["variables"][0]["offsets"] = [[7, 8, 0]]
        self.p["variables"].append(
            {"id": "n", "module": "turn", "offsets": [[7, 8, 0]]}
        )
        r, _ = solve(self.p, self.s, cli.build)
        self.assertEqual(r["status"], "MACRO_INFEASIBLE")
        self.assertGreater(r["stats"]["pruned"], 0)

    def test_limits(self):
        for key in ("nodes", "routes", "domain_limit"):
            r, w = solve(self.p, self.s, cli.build, **{key: 1})
            self.assertIsNone(w)
            self.assertEqual(r["status"], "UNKNOWN")
            self.assertEqual(r["stats"]["stop"], key)
        self.p["variables"][0]["transforms"] = [{}]
        r, w = solve(self.p, self.s, cli.build)
        self.assertEqual((r["status"], r["stats"]["stop"]), ("UNKNOWN", "exhausted"))
        self.assertIsNone(w)

    def test_window_frozen(self):
        self.p["window"] = [[4, 8, 0], [16, 8, 0]]
        r, w = solve(self.p, self.s, cli.build)
        self.assertIsNone(w)
        self.assertEqual(r["domains"]["m"], 0)

    def test_enumeration_against_product(self):
        rng = random.Random(42)
        for _ in range(50):
            groups = {
                i: [
                    (j, (i, j), rng.sample(range(8), rng.randint(1, 3)))
                    for j in range(rng.randint(1, 4))
                ]
                for i in range(4)
            }
            exact = set()
            for assignment in itertools.product(*groups.values()):
                cells = [p for _, _, points in assignment for p in points]
                if len(cells) == len(set(cells)):
                    exact.add(tuple(a[1] for a in assignment))
            stats = {"pruned": 0, "nodes": 0, "stop": None}
            actual = [tuple(sorted(sol)) for sol in placements(groups, stats, 10000)]
            self.assertEqual(set(actual), exact)
            self.assertEqual(len(actual), len(exact))


class DesignTests(unittest.TestCase):
    def test_paint_search(self):
        s = read("design-paint-spec")
        opts = read("design-options")
        r, w = explore(s, opts, cli.build)
        self.assertEqual(len(r["ranked"]), 2)
        self.assertEqual(len(r["unresolved"]), 2)
        self.assertEqual(r["ranked"][0]["metrics"], w["metrics"])
        self.assertEqual(w["spec"], s)
        self.assertEqual(w["output"], 180)
        b = Board(bp.decode(w["code"]))
        self.assertEqual(verify(b, s)["fluid"]["networks"][0]["used"], 1800)
        self.assertEqual(verify(cli.build(w["plan"], s), s)["status"], "PASS")

    def test_three_layers(self):
        s = read("rotation-spec")
        r, w = explore(s, {"budget": {"routes": 1}}, cli.build)
        self.assertEqual(w["output"], 2160)
        self.assertEqual(w["metrics"]["lifts"], 0)
        self.assertEqual(len(r["ranked"]), 1)
        self.assertEqual(len(r["unresolved"]), 1)

    def test_paired_sources(self):
        s = read("tree-spec")
        _, w = explore(s, {"styles": ["balanced"]}, cli.build)
        self.assertEqual(w["output"], 180)
        s["fluids"][0]["rate"] = 900
        r, w = explore(s, {"styles": ["balanced"], "budget": {"routes": 1}}, cli.build)
        self.assertIsNone(w)
        self.assertIn("FLUID_LIMIT", str(r["unresolved"]))

    def test_platforms_and_priorities(self):
        s = read("macro-spec")
        options = {
            "platforms": ["Foundation_1x2", "Foundation_1x1"],
            "styles": ["rail"],
        }
        r, w = explore(s, options, cli.build)
        self.assertEqual(len(r["ranked"]), 2)
        self.assertEqual(w["spec"]["platform"], "Foundation_1x1")
        options["priority"] = ["lifts"]
        r, w = explore(s, options, cli.build)
        self.assertEqual(w["spec"]["platform"], "Foundation_1x2")
        self.assertEqual(s["platform"], "Foundation_1x1")
        again, other = explore(s, options, cli.build)
        self.assertEqual(r, again)
        self.assertEqual(w["plan"], other["plan"])

    def test_custom_plan_and_scope(self):
        s = read("macro-spec")
        r, w = explore(s, {"plans": {"turn": read("place-plan")}}, cli.build)
        self.assertEqual(r["ranked"][0]["topology"], "turn")
        self.assertEqual(w["output"], 90)
        with self.assertRaises(ValueError):
            explore(s, {"layer_sets": [[0, 1]]}, cli.build)
        s["inputs"][0]["lanes"] = 5
        self.assertEqual(explore(s, {}, cli.build)[0]["status"], "PROVEN_INFEASIBLE")

    def test_unsupported(self):
        s = read("macro-spec")
        s["operation"] = "stack"
        r, w = explore(s, {}, cli.build)
        self.assertIsNone(w)
        self.assertEqual(r["status"], "UNKNOWN")
        self.assertIn("reason", r["unresolved"][0])

    def test_dense_benchmark_budget(self):
        s = read("design-benchmark-spec")
        r, w = explore(s, {"budget": {"nodes": 2, "routes": 1}}, cli.build)
        self.assertEqual(r["status"], "UNKNOWN")
        self.assertIsNone(w)
        self.assertTrue(all(x["stats"]["stop"] == "nodes" for x in r["unresolved"]))
        self.assertEqual(r["bounds"][s["platform"]]["budgets"][0]["count"], 64)
