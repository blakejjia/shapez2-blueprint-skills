import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bp as cli
import build_3layer_templates as templates
from cad import Board, bp
from cad_fluid import networks, sockets
from cad_verify import verify


def sample():
    board = cli.build(cli.read(ROOT / "references/fluid-plan.json"))
    return Board(bp.decode(bp.encode(board.root))), cli.read(
        ROOT / "references/fluid-spec.json"
    )


def codes(report):
    return {v["code"] for v in report["issues"]}


class FluidTests(unittest.TestCase):
    def test_shared(self):
        b, s = sample()
        r = verify(b, s)
        self.assertEqual(r["status"], "PASS", r["issues"])
        self.assertEqual(r["output"], 270)
        self.assertEqual([n["used"] for n in r["fluid"]["networks"]], [900] * 3)
        s["fluids"][0]["rate"] = 450
        r = verify(b, s)
        self.assertEqual(r["output"], 225)
        self.assertIn("FLUID_LIMIT", codes(r))

    def test_break(self):
        b, s = sample()
        b.entries[b.occ[5, 9, 0]]["R"] = 1
        r = verify(b, s)
        self.assertIn("FLUID_NO_SOURCE", codes(r))
        self.assertEqual(r["output"], 180)

    def test_color(self):
        b, s = sample()
        s["fluids"][0]["color"] = "b"
        r = verify(b, s)
        self.assertTrue({"FLUID_COLOR", "SHAPE"} <= codes(r))
        i = b.place("fluid_in", (2, 10, 0))
        from cad_fluid import route_pipe

        route_pipe(b, i, b.occ[10, 10, 0], inp=2)
        s["fluids"].append({"at": [2, 10, 0], "color": "r"})
        self.assertIn("FLUID_CONFLICT", codes(verify(b, s)))

    def test_vertical(self):
        b = Board()
        b.place("fluid_in", (2, 8, 0))
        b.place("Pipe2UpForwardInternalVariant", (3, 8, 0))
        b.place("pipe", (4, 8, 2))
        self.assertEqual(len(networks(b)[0]), 1)
        self.assertEqual(len(list(sockets(b.entries[1]))), 2)

    def test_painter_template(self):
        _, s = sample()
        s["inputs"][0]["lanes"] = s["outputs"][0]["lanes"] = 1
        for port in s["fluids"]:
            port["at"][1] = 10
        b = Board(templates.build_painter().to_dict())
        self.assertEqual(verify(b, s)["status"], "PASS")
        s["fluids"] = []
        self.assertEqual(verify(b, s)["status"], "UNKNOWN")

    def test_mixer(self):
        b = Board(templates.build_mixer().to_dict())
        s = {
            "platform": "Foundation_1x1",
            "inputs": [],
            "outputs": [],
            "layers": [0, 1, 2],
            "fluids": [
                {"at": [x, y, z], "color": c, "rate": rate}
                for z in range(3)
                for x, y, c, rate in [
                    (2, 8, "r", 450),
                    (2, 9, "g", 450),
                    (17, 9, "y", 900),
                ]
            ],
        }
        r = verify(b, s)
        self.assertEqual(r["status"], "PASS", r["issues"])
        self.assertEqual(r["fluid"]["output"], 2700)
        s["fluids"][0]["rate"] = 200
        r = verify(b, s)
        self.assertEqual(r["fluid"]["output"], 2200)
        self.assertIn("FLUID_UNDER", codes(r))
