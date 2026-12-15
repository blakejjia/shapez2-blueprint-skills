import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shapez2_bp as bp


class TestShapez2BlueprintRuntime(unittest.TestCase):
    def test_codec_roundtrip_and_missing_dollar(self):
        ib = bp.IslandBuilder(version=1137)
        p = ib.platform("Foundation_1x1", x=0, y=0, rotation=0)
        p.place("belt", 3, 8, direction="east")
        code = ib.encode()
        self.assertTrue(code.startswith("SHAPEZ2-4-"))
        self.assertTrue(code.endswith("$"))

        decoded = bp.decode(code[:-1], strict=False)
        self.assertEqual(decoded["V"], 1137)
        self.assertEqual(decoded["BP"]["$type"], "Island")

        with self.assertRaises(ValueError):
            bp.decode(code[:-1], strict=True)

        code2 = bp.encode(decoded)
        self.assertEqual(code, code2)

    def test_label_unicode_and_empty(self):
        for text in ["", "Hello", "原料输入 Input A 🚀"]:
            enc = bp.encode_label(text)
            self.assertEqual(bp.decode_label(enc), text)
        self.assertEqual(bp.encode_label(""), "AAA=")

    def test_constant_signals(self):
        self.assertEqual(bp.decode_constant_signal(bp.encode_constant_signal(kind="empty")), {"kind": "empty"})
        self.assertEqual(bp.decode_constant_signal(bp.encode_constant_signal(kind="null")), {"kind": "null"})
        self.assertEqual(bp.decode_constant_signal(bp.encode_constant_signal(kind="conflict")), {"kind": "conflict"})
        self.assertEqual(bp.decode_constant_signal(bp.encode_constant_signal(42)), {"kind": "int", "value": 42})
        self.assertEqual(bp.decode_constant_signal(bp.encode_constant_signal(-7)), {"kind": "int", "value": -7})
        self.assertEqual(bp.decode_constant_signal(bp.encode_constant_signal(True)), {"kind": "bool", "value": True})
        self.assertEqual(bp.decode_constant_signal(bp.encode_constant_signal(False)), {"kind": "bool", "value": False})
        self.assertEqual(
            bp.decode_constant_signal(bp.encode_constant_signal(shape="CuRuCuCu")),
            {"kind": "shape", "shape": "CuRuCuCu"},
        )
        self.assertEqual(
            bp.decode_constant_signal(bp.encode_constant_signal(fluid="r")),
            {"kind": "fluid", "fluid": "r"},
        )

    def test_geometry_rotation_four_times(self):
        x, y = 3, 5
        cx, cy = x, y
        for _ in range(4):
            cx, cy = bp.rotate_around_center_cw(cx, cy, 1)
        self.assertEqual((cx, cy), (x, y))
        self.assertEqual(bp.rotate_around_center_cw(3, 5, 1), (14, 3))

    def test_rotated_platform_nested_coords(self):
        ib = bp.IslandBuilder(version=1137)
        p = ib.platform("Foundation_1x1", x=0, y=0, rotation=1)
        p.place("belt", 3, 5, direction="east")
        d = ib.to_dict()
        entry = d["BP"]["Entries"][0]["B"]["Entries"][0]
        self.assertEqual((entry.get("X", 0), entry.get("Y", 0), entry.get("R", 0)), (14, 3, 1))

    def test_belt_path_turns(self):
        ib = bp.IslandBuilder()
        p = ib.platform("Foundation_1x1")
        placed = p.belt_path([(3, 8), (6, 8), (6, 5)])
        self.assertEqual(len(placed), 7)
        corner = [e for e in placed if e.get("X") == 6 and e.get("Y") == 8][0]
        self.assertEqual(corner["T"], "BeltDefaultLeftInternalVariant")
        self.assertEqual(corner.get("R", 0), 0)

    def test_recipe_build_repeat_and_validation(self):
        recipe = {
            "version": 1137,
            "type": "island",
            "platforms": [
                {
                    "id": "Foundation_1x1",
                    "at": [0, 0],
                    "rotation": 0,
                    "buildings": [
                        {
                            "op": "repeat",
                            "count": 2,
                            "offset": [0, 2],
                            "items": [
                                {"op": "line", "type": "belt", "from": [3, 8], "to": [5, 8], "direction": "east"},
                                {"type": "splitter", "at": [6, 8], "direction": "east"},
                            ],
                        },
                        {"type": "label", "at": [5, 4], "text": "主输入"},
                        {"type": "signal", "at": [5, 5], "signal": {"shape": "CuCuCuCu"}},
                    ],
                }
            ],
        }
        root = bp.build_from_recipe(recipe)
        report = bp.validate_blueprint(root)
        self.assertTrue(report["valid"], report)
        self.assertEqual(report["summary"]["nested_building_count"], 10)

    def test_overlap_and_direction_mismatch(self):
        bb = bp.BuildingBuilder()
        bb.place("belt", 0, 0, direction="east")
        bb.place("belt", 0, 0, direction="east")
        bb.place("belt", 1, 0, direction="west")
        report = bb.validate()
        self.assertFalse(report["valid"])
        codes = {e["code"] for e in report["errors"]}
        warn_codes = {w["code"] for w in report["warnings"]}
        self.assertIn("BUILDING_OVERLAP", codes)
        self.assertIn("BELT_DIRECTION_MISMATCH", warn_codes)

    def test_v1122_compatibility_rejection(self):
        bb = bp.BuildingBuilder(version=1122)
        bb.place("Display2x2InternalVariant", 0, 0)
        bb.signal(fluid="k", x=5, y=5)
        report = bb.validate(version=1122)
        self.assertFalse(report["valid"])
        codes = {e["code"] for e in report["errors"]}
        self.assertIn("V1122_INCOMPATIBLE_BUILDING", codes)
        self.assertIn("V1122_INCOMPATIBLE_FLUID_COLOR", codes)

    def test_svg_preview(self):
        ib = bp.IslandBuilder()
        p = ib.platform("Foundation_1x1")
        p.line("belt", (3, 8), (8, 8))
        p.label("Test", 4, 4)
        svg = bp.preview_svg(ib.to_dict())
        self.assertTrue(svg.startswith("<svg "))
        self.assertIn("Test", svg)
        self.assertIn("</svg>", svg)


if __name__ == "__main__":
    unittest.main()
