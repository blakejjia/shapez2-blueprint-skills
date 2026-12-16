"""Regression cases for platform geometry, sizing and independent layer policies."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from cad import CAT, Board, agent, bp
from cad_verify import verify


def identity():
    return {
        "platform": "Foundation_1x1",
        "layers": [0, 1],
        "inputs": [{"side": "W", "layers": [0], "lanes": 1}],
        "outputs": [{"side": "E", "layers": [0], "lanes": 1}],
        "operation": "identity",
        "preserve_io_layer": True,
    }


def codes(b, s):
    return {r["code"] for r in verify(b, s)["issues"]}


class PlatformTests(unittest.TestCase):
    def test_rotation(self):
        for r in range(4):
            ib = bp.IslandBuilder()
            ib.platform("Foundation_1x2", rotation=r)
            b = Board(ib.to_dict())
            self.assertEqual(b.area, CAT.island_build_area_set("Foundation_1x2", r))
            self.assertEqual(len(b.area), 500)
            report = agent.blueprint_report(b.root, CAT)["platforms"][0]
            side = report["notch_ports_per_layer"]
            self.assertEqual(
                [side[k] for k in "NESW"], [4, 8, 4, 8] if r % 2 else [8, 4, 8, 4]
            )

    def test_area(self):
        for layers in (1, 2, 3):
            r = agent.estimate("Foundation_1x2", 16, 16, "painter", layers)
            self.assertEqual(r["build_area_cells_total"], 500 * layers)
            self.assertEqual(
                r["machine"]["raw_area_utilization"], round(128 / (500 * layers), 3)
            )
            self.assertEqual(r["machine"]["fit_estimate"], "UNKNOWN")
        self.assertEqual(
            agent.estimate("Foundation_1x1", 32, 32, "painter", 1)["machine"][
                "fit_estimate"
            ],
            "INSUFFICIENT_AREA",
        )
        with self.assertRaises(ValueError):
            agent.estimate("Foundation_1x2", 16, 16, "painter", 0)

    def test_mixed_painters(self):
        b = Board()
        b.place("input", (2, 8, 0))
        for x in (4, 6):
            b.place("painter", (x, 8, 0))
            b.place("PainterDefaultInternalVariantMirrored", (x, 11, 0))
        rows = agent.blueprint_report(b.root, CAT)["speed_checks"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "OK")
        self.assertEqual(rows[0]["count"], 4)
        self.assertEqual(sorted(rows[0]["variants"].values()), [2, 2])

    def test_bridge(self):
        b = Board()
        b.place("input", (2, 8, 0))
        b.place("Lift1UpForwardInternalVariant", (3, 8, 0))
        b.place("Lift1DownForwardInternalVariant", (16, 8, 1))
        b.place("output", (17, 8, 0))
        b.route(1, 2)
        s = identity()
        self.assertEqual(verify(b, s)["status"], "PASS")
        self.assertIn("CROSS_LAYER", codes(b, dict(s, allow_internal_lifts=False)))
        self.assertIn("CROSS_LAYER", codes(b, dict(s, preserve_layer=True)))

    def test_crossed_io_equal_counts(self):
        b = Board()
        s = identity()
        for z in (0, 1):
            a = b.place("input", (2, 8 + z, z))
            c = b.place("output", (17, 8 + z, 1 - z))
            b.route(a, c, lifts=True)
        for key in ("inputs", "outputs"):
            s[key][0]["layers"] = [0, 1]
        self.assertEqual(codes(b, s), {"IO_LAYER"})
        self.assertEqual(verify(b, dict(s, preserve_io_layer=False))["status"], "PASS")

    def test_footprint(self):
        for t in (
            "CrystalGeneratorDefaultInternalVariant",
            "Lift1UpForwardInternalVariant",
            "PipeUpForwardInternalVariant",
        ):
            b = Board()
            b.place(t, (5, 5, 1))
            errors = verify(b, identity())["issues"]
            self.assertEqual(
                [e["forbidden"] for e in errors if e["code"] == "LAYER"], [[2]]
            )
        b = Board()
        b.place("Lift2UpForwardInternalVariant", (5, 5, 0))
        self.assertIn("LAYER", codes(b, dict(identity(), layers=[0, 2])))

    def test_pipe_policy(self):
        b = Board()
        b.place("fluid_in", (2, 8, 0))
        b.place("PipeUpForwardInternalVariant", (3, 8, 0))
        for x in range(4, 17):
            b.place("pipe", (x, 8, 1))
        b.place("fluid_out", (17, 8, 1))
        s = dict(
            identity(),
            inputs=[],
            outputs=[],
            fluids=[{"at": [x, 8, z], "color": "r"} for x, z in [(2, 0), (17, 1)]],
        )
        self.assertEqual(verify(b, s)["status"], "PASS")
        self.assertEqual(codes(b, dict(s, allow_vertical_pipes=False)), {"CROSS_LAYER"})
        self.assertEqual(
            codes(b, dict(s, allow_fluid_layer_sharing=False)), {"FLUID_LAYER_SHARING"}
        )
        self.assertEqual(codes(b, dict(s, preserve_layer=True)), {"CROSS_LAYER"})
