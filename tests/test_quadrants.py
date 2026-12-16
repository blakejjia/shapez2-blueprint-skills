"""Exercise both quadrant designs and the swapper empty-output rule."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_quadrants import finish, generate
from cad import BELT, CCW
from cad_native import compiler


class QuadrantTests(unittest.TestCase):
    def test_keep(self):
        with tempfile.TemporaryDirectory() as folder:
            finish(generate(False), Path(folder) / "keep.spz2bp", False)

    @unittest.skipUnless(compiler(), "C++17 toolchain optional")
    def test_remove(self):
        board = generate(True)
        with tempfile.TemporaryDirectory() as folder:
            finish(board, Path(folder) / "remove.spz2bp", True)
            # Bypassing the first rotation leaves a real quadrant on the unused face.
            for e in board.entries:
                if e["T"] == CCW:
                    e["T"] = BELT
            with self.assertRaisesRegex(ValueError, "Rejected blueprint"):
                finish(board, Path(folder) / "bad.spz2bp", True)
