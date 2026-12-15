import contextlib
import io
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bp as cli
import build_3layer_templates as templates
from cad import CCW, CW, Board, Graph, agent, bp
from cad_flow import solve
from cad_shapes import PROBE, transform
from cad_verify import verify


def example():
    return cli.build(cli.read(ROOT / "references/cad-plan.json"))


def spec():
    return cli.read(ROOT / "references/cad-spec.json")


class CadTests(unittest.TestCase):
    def test_auto_design(self):
        board = example()
        report = verify(Board(bp.decode(bp.encode(board.root))), spec())
        self.assertEqual(report["status"], "PASS", report["issues"])
        self.assertEqual(report["output"], 540)
        self.assertEqual(len(Graph(board).components()), 3)
        for mode in ("trace", "validation", "connectivity", "throughput", "layout"):
            ElementTree.fromstring(
                cli.svg(board, Graph(board), 0, mode, report, {1}, None)
            )

    def test_broken_and_repaired(self):
        b = example()
        del b.entries[b.occ[4, 8, 0]]
        b.refresh()
        r = verify(b, spec())
        self.assertTrue(
            {"NO_FEED", "UNREACHABLE", "DEAD_END", "UNDER"}
            <= {e["code"] for e in r["issues"]}
        )
        self.assertEqual(len(b.repair()), 1)
        self.assertEqual(verify(b, spec())["status"], "PASS")
        self.assertEqual(b.repair(), [])

    def test_reorient(self):
        b = example()
        i = b.occ[4, 8, 0]
        b.entries[i]["R"] = 1
        self.assertEqual(b.repair(), [i])
        self.assertEqual(verify(b, spec())["status"], "PASS")

    def test_unbalanced_same_count(self):
        b = example()
        # Move a rotator from one layer to another, keeping six overall.
        b.entries[b.occ[9, 7, 0]]["T"] = "BeltDefaultForwardInternalVariant"
        b.entries[b.occ[8, 7, 1]]["T"] = CW
        r = verify(b, spec())
        self.assertEqual(sum(e["T"] == CW for e in b.entries), 6)
        self.assertIn("MIXED_SHAPES", [e["code"] for e in r["issues"]])
        # Put both remaining lane-0 machines in series before the split.
        b.entries[b.occ[9, 8, 0]]["T"] = "BeltDefaultForwardInternalVariant"
        b.entries[b.occ[4, 8, 0]]["T"] = CW
        r = verify(b, spec())
        self.assertEqual(r["output"], 450)
        self.assertIn(b.occ[4, 8, 0], r["saturated_candidates"])

    def test_bad_operation(self):
        b = example()
        for e in b.entries:
            if e["T"] == CW:
                e["T"] = CCW
        r = verify(b, spec())
        self.assertEqual(r["output"], 540)
        self.assertEqual([e["code"] for e in r["issues"]], ["SHAPE"] * 3)

    def test_cycle(self):
        b = example()
        for p, d in [((4, 4, 0), 3), ((5, 4, 0), 0), ((5, 5, 0), 1), ((4, 5, 0), 2)]:
            b.place("right", p, d)
        self.assertIn("CYCLE", [e["code"] for e in verify(b, spec())["issues"]])

    def test_atomic_collision(self):
        b = Board()
        b.place("cw", (5, 5, 0))
        with self.assertRaises(ValueError):
            b.paste(b.entries, (1, 0, 0), count=2)
        self.assertEqual(len(b.entries), 1)
        self.assertTrue(b.cell((6, 5, 0))["free"])
        self.assertFalse(b.probe("cw", (5, 5, 0))["allowed"])
        self.assertIn((6, 5, 0), b.rectangles(2, 2, 0))
        b.paste(b.entries, (0, 12, 0), mirror=True)
        self.assertEqual(b.entries[1]["T"], CCW)

    def test_lift(self):
        b = Board()
        b.place("input", (2, 8, 0))
        b.place("output", (17, 8, 1))
        with self.assertRaises(ValueError):
            b.route(0, 1)
        b.route(0, 1, lifts=True)
        s = spec()
        s["inputs"][0]["layers"] = [0]
        s["outputs"][0]["layers"] = [1]
        s["operation"] = "identity"
        self.assertIn("CROSS_LAYER", [e["code"] for e in verify(b, s)["issues"]])
        s["preserve_layer"] = False
        self.assertEqual(verify(b, s)["status"], "PASS")

    def test_all_templates(self):
        expected = [
            2160,
            2160,
            2160,
            720,
            720,
            720,
            720,
            720,
            720,
            720,
            540,
            135,
            2160,
            540,
            0,
            0,
        ]
        self.assertEqual(len(expected), len(templates.TEMPLATES))
        for (_, _, _, f, _), total in zip(templates.TEMPLATES, expected):
            b = Board(f().to_dict())
            g = Graph(b)
            self.assertFalse(g.missing)
            flows = solve(g, 180)
            self.assertEqual(sum(flows.get(i, 0) for i in g.outputs), total)
        r = verify(
            Board(templates.build_rotation("cw").to_dict()),
            cli.read(ROOT / "references/rotation-spec.json"),
        )
        self.assertEqual(r["status"], "PASS")

    def test_shapes(self):
        self.assertEqual(transform("cw", PROBE), "WyCrRgSb")
        self.assertEqual(transform("swap", PROBE, "CuCuCuCu"), "CrRgCuCu")
        self.assertEqual(transform("stack", "CrRg----", "----SbWy"), PROBE)
        self.assertEqual(transform("paint", PROBE, color="b"), "CbRbSbWb")
        self.assertEqual(transform("crystal", "P---SbWy", color="r"), "crcrSbWy")
        self.assertEqual(transform("pin", "Cr------"), "P-------:Cr------")
        with self.assertRaises(NotImplementedError):
            transform("east", "crcrcrcr")

    def test_unknown(self):
        s = spec()
        del s["operation"]
        self.assertEqual(verify(example(), s)["status"], "UNKNOWN")
        s.update(operation="paint", rate=45, color="r")
        r = verify(Board(templates.build_painter().to_dict()), s)
        self.assertIn("FLUID_UNVERIFIED", [e["code"] for e in r["issues"]])
        self.assertNotEqual(r["status"], "PASS")

    def test_old_check(self):
        with TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp) / "cut.spz2bp"
            path.write_text(templates.build_cutter().encode())
            self.assertEqual(agent.main(["check", str(path)]), 1)
            self.assertEqual(agent.main(["check", str(path), "--inspection-only"]), 0)
