"""Regression tests for ground-only trash placement."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_3layer_templates import build_trash
from cad import Board, Graph, bp, pos, walk
from cad_place import domain
from cad_verify import verify


class TrashTests(unittest.TestCase):
    def test_placement_and_paste(self):
        b = Board()
        for z in (1, 2):
            self.assertFalse(b.probe("trash", (8, 8, z))["allowed"])
            with self.assertRaisesRegex(ValueError, "GROUND_ONLY"):
                b.place("TrashDefaultInternalVariant", (8, 8, z))
            with self.assertRaisesRegex(ValueError, "GROUND_ONLY"):
                bp.BuildingBuilder().place("trash", 8, 8, l=z)
        i = b.place("trash", (8, 8, 0))
        with self.assertRaisesRegex(ValueError, "GROUND_ONLY"):
            b.paste([b.entries[i]], offset=(0, 0, 1))
        self.assertEqual(len(b.entries), 1)

    def test_import(self):
        b = Board()
        b.place("trash", (8, 8, 0))
        for z in (1, 2):
            b.entries[0]["L"] = z
            loaded = Board(bp.decode(bp.encode(b.root)))
            report = verify(
                loaded,
                dict(
                    platform="Foundation_1x1",
                    layers=[0, 1, 2],
                    inputs=[],
                    outputs=[],
                    allow_trash=True,
                ),
            )
            self.assertEqual(report["status"], "FAIL")
            self.assertTrue(
                any(
                    issue.get("detail", {}).get("code") == "GROUND_ONLY"
                    for issue in report["issues"]
                )
            )

    def test_macro_domain(self):
        module = {"ports": {}, "parts": [{"type": "trash", "at": [0, 0, 0]}]}
        row = {"id": "a", "module": "m", "transforms": [{"layers": [1, 0, 2]}, {}]}
        result = domain(row, {"m": module}, {(8, 8, z) for z in range(3)}, {}, 50, {})
        self.assertEqual([item["offset"] for _, item, _ in result], [(8, 8, 0)])

    def test_template(self):
        b = Board(build_trash().to_dict())
        self.assertFalse(bp.validate_blueprint(b.root)["errors"])
        g = Graph(b)
        self.assertFalse(g.missing)
        self.assertEqual(len(g.inputs), 12)
        sinks = set()
        for i in g.inputs:
            found = walk(g.adj, [i]).intersection(g.outputs)
            self.assertEqual(len(found), 1)
            sinks.update(found)
        self.assertEqual(len(sinks), 12)
        self.assertTrue(all(pos(b.entries[i])[2] == 0 for i in sinks))
