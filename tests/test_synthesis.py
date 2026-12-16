"""Regression cases for negotiated routing and independent factory synthesis."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bp as cli
from cad import Board
from cad_design import explore
from cad_modules import library
from cad_native import Congestion, compiler
from cad_place import feedback_search
from cad_synthesis import Factory, layouts, neighbors


def spec(name):
    return cli.read(ROOT / f"references/paired-{name}-spec.json")


class RoutingTests(unittest.TestCase):
    @unittest.skipUnless(compiler(), "C++17 toolchain optional")
    def test_dual_cut(self):
        from cad import Graph, OUT, pos
        from cad_verify import verify

        target = cli.read(ROOT / "references/dual-cut-spec.json")
        report, best = explore(target, {}, cli.build)
        self.assertEqual(report["status"], "FEASIBLE", report["unresolved"])
        self.assertEqual(report["bounds"][target["platform"]]["budgets"][0]["count"], 128)
        board = Board(cli.bp.decode(best["code"]))
        graph = Graph(board)
        groups = list(graph.components())
        self.assertEqual(len(groups), 32)
        for group in groups:
            entries = [board.entries[i] for i in group]
            self.assertEqual(sum(e["T"].startswith("Cutter") for e in entries), 4)
            self.assertEqual(sum(e["T"] == OUT for e in entries), 2)
            self.assertEqual(len({pos(e)[0] < 20 for e in entries}), 1)
        self.assertEqual(best["output"], 11520)
        for interface in target["inputs"] + target["outputs"]:
            del interface["shape"]
        self.assertEqual(verify(board, target)["status"], "PASS")

    def test_exchange_vertical(self):
        b = Board()
        b.place("belt", (4, 8, 0))
        b.place("belt", (6, 8, 2))
        before = deepcopy(vars(b))
        with self.assertRaises(ValueError):
            b.bundle([(0, 0, 1, 0)], exchange=True, lifts=True, layers=[0, 2])
        self.assertEqual(before, vars(b))
        b.bundle([(0, 0, 1, 0)], exchange=True, lifts=True)
        self.assertIn("Lift2", b.entries[-1]["T"])

    @unittest.skipUnless(compiler(), "C++17 toolchain optional")
    def test_reproducible_parallel_route(self):
        b = Board()
        for x, y in [(4, 8), (14, 8), (4, 9), (14, 9)]:
            b.place("belt", (x, y, 0))
        b.reserved = {(9, y, 0) for x, y in b.area if x == 9}
        c = deepcopy(b)
        nets = [(0, 0, 1, 0), (2, 0, 3, 0)]

        def run(board, workers):
            return board.bundle(
                nets,
                layers=[0, 1],
                lifts=True,
                backend="native",
                router={"workers": workers},
            )

        self.assertEqual(run(b, 1), run(c, 3))
        self.assertEqual(b.root, c.root)
        self.assertEqual(sum(e["T"].startswith("Lift") for e in b.entries), 4)

    @unittest.skipUnless(compiler(), "C++17 toolchain optional")
    def test_conflicts_are_atomic(self):
        b = Board()
        for p in [(4, 8, 0), (14, 9, 0), (4, 9, 0), (14, 8, 0)]:
            b.place("belt", p)
        b.reserved = {(*p, 0) for p in b.area if p[1] not in (8, 9)}
        before = deepcopy(vars(b))
        with self.assertRaises(Congestion) as cm:
            b.bundle(
                [(0, 0, 1, 0), (2, 0, 3, 0)],
                backend="native",
                layers=[0],
                router={"steps": 3},
            )
        self.assertTrue(cm.exception.report["hot"])
        self.assertEqual(before, vars(b))

    def test_python_fallback(self):
        b = Board()
        b.place("belt", (5, 8, 0))
        b.place("belt", (8, 8, 0))
        with patch("cad_native.compiler", return_value=None):
            self.assertEqual(len(b.bundle([(0, 0, 1, 0)], backend="auto")["ids"]), 2)


class ModulesTests(unittest.TestCase):
    def test_library(self):
        for op in ("stack", "paint"):
            for rate in (45, 90, 180):
                for mod in library(op, rate).values():
                    self.assertEqual(mod["check"]["belt_rate"], rate)
                    for r in range(4):
                        inst = Board(platform="Foundation_2x2").macro(
                            mod, offset=(17, 17, 0), rotation=r
                        )
                        self.assertEqual(len(inst["occupied"]), mod["check"]["cells"])
        self.assertEqual(library("stack")["bent"]["contract"]["machines"], 4)
        self.assertEqual(library("stack")["twin"]["contract"]["machines"], 6)

    def test_pairing(self):
        s = spec("stack")
        west = s["inputs"][1]["shape"]
        west[:] = west[::-1]
        with self.assertRaisesRegex(ValueError, "matching|assignment"):
            Factory(s).stack_pairs(0, False)
        east = s["inputs"][2]["shape"]
        east[:] = east[::-1]
        pairs = Factory(s).stack_pairs(0, False)
        self.assertEqual({pairs[i] for i in range(4)}, {4, 5, 6, 7})

    def test_generic_local_repair(self):
        stats = {"repairs": 0, "nodes": 0, "pruned": 0, "stop": None}
        domains = {
            k: [(x, {"id": k, "x": x}, [(x, 0, 0)]) for x in xs]
            for k, xs in [("a", [1, 2, 6]), ("b", [10, 11])]
        }
        hot = []
        it = feedback_search(domains, stats, 100, hot)
        old = {i["id"]: i["x"] for i in next(it)}
        hot.append((1, 0, 0))
        new = {i["id"]: i["x"] for i in next(it)}
        self.assertEqual(new, {"a": 6, "b": old["b"]})
        self.assertEqual(stats["repairs"], 1)

    def test_single_module_moves(self):
        f = Factory(spec("stack"))
        layout = next(layouts(f))
        _, _, centers = f.stack(layout)
        change = next(neighbors(layout, centers, [(*centers[0], 0)]))
        self.assertEqual(sum(delta != (0, 0) for delta in change.shifts), 1)

    @unittest.skipUnless(compiler(), "C++17 toolchain optional")
    def test_budgeted_repair(self):
        s = spec("stack")
        report, w = explore(
            s,
            {"budget": {"routes": 2, "nodes": 3}, "router": {"seeds": [1], "steps": 1}},
            cli.build,
        )
        self.assertIsNone(w)
        self.assertEqual(report["status"], "UNKNOWN")
        self.assertGreater(report["unresolved"][0]["stats"]["repairs"], 0)


@unittest.skipUnless(compiler(), "C++17 toolchain optional")
class IndependentDesignTests(unittest.TestCase):
    def test_rebuild_without_templates(self):
        # Only the engine, public catalog and production spec enter this directory.
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            scripts = base / "scripts"
            scripts.mkdir()
            data = base / "references/data"
            data.mkdir(parents=True)
            for p in (ROOT / "scripts").glob("cad_*.py"):
                shutil.copy(p, scripts)
            for name in (
                "bp.py",
                "bp_agent.py",
                "cad.py",
                "cad_router.cpp",
                "shapez2_bp.py",
            ):
                shutil.copy(ROOT / "scripts" / name, scripts)
            for name in ("buildings", "islands", "speeds", "icons"):
                shutil.copy(ROOT / f"references/data/{name}.json", data)
            for op in ("paint", "stack"):
                with self.subTest(op=op):
                    s = spec(op)
                    (base / "spec.json").write_text(json.dumps(s))
                    res = subprocess.run(
                        [
                            sys.executable,
                            "-E",
                            "scripts/bp.py",
                            "explore",
                            "spec.json",
                            "-o",
                            op + ".spz2bp",
                        ],
                        cwd=base,
                        capture_output=True,
                        text=True,
                        timeout=150,
                        check=False,
                    )
                    self.assertEqual(res.returncode, 0, res.stderr + res.stdout[:600])
                    w = json.loads(res.stdout)["winner"]
                    self.assertEqual(w["spec"], s)
                    self.assertEqual(w["output"], 5760)
                    b = Board(cli.bp.load_blueprint(base / (op + ".spz2bp")))
                    self.assertEqual(cli.verify(b, s)["status"], "PASS")
                    self.assertEqual(cli.build(w["plan"], s).occ, b.occ)
                    self.assertEqual({p[2] for p in b.occ}, {0, 1})
