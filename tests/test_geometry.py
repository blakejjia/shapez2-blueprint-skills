import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bp as cli
from cad import Board, Graph, bp, ports, step
from cad_verify import verify


class GeometryTests(unittest.TestCase):
    def test_all_lifts_and_rotations(self):
        variants = set()
        for z, end in [(0, 1), (0, 2), (2, 1), (2, 0)]:
            for incoming in range(4):
                for outgoing in range(4):
                    with self.subTest(
                        z=z, end=end, incoming=incoming, outgoing=outgoing
                    ):
                        p = (9, 9, z)
                        q = (9, 9, end)
                        a = step(p, (incoming + 2) % 4)
                        b = step(q, outgoing)
                        board = Board()
                        ids = board.belt_path([a, p, q, b])
                        self.assertEqual(len(ids), 3)
                        lift = board.entries[ids[1]]
                        variants.add(lift["T"])
                        self.assertEqual(
                            ports(lift), ([(p, (incoming + 2) % 4)], [(q, outgoing)])
                        )
                        auto = Board()
                        auto.place("belt", a, incoming)
                        auto.place("belt", b, outgoing)
                        routed = auto.route(0, 1, lifts=True)
                        self.assertEqual(len(routed), 1)
                        self.assertEqual(ports(auto.entries[routed[0]]), ports(lift))
        self.assertEqual(len(variants), 16)

    def test_explicit_faces(self):
        b = Board()
        b.belt_path([(5, 5, 0), (5, 5, 1)], entry="east", exit="north")
        self.assertEqual(ports(b.entries[0]), ([((5, 5, 0), 2)], [((5, 5, 1), 3)]))
        j = b.junction((9, 9, 0), ["west"], ["north", "south"])
        self.assertTrue(b.entries[j]["T"].startswith("SplitterTShape"))
        k = b.junction((12, 9, 0), ["north", "south", "west"], ["east"])
        self.assertTrue(b.entries[k]["T"].startswith("Merger3To1"))

    def test_shared_trunk(self):
        b = cli.build(cli.read(ROOT / "references/bridge-plan.json"))
        b = Board(bp.decode(bp.encode(b.root)))
        self.assertFalse(Graph(b).missing)
        self.assertEqual(sum(e["T"].startswith("Splitter") for e in b.entries), 1)
        self.assertEqual(sum(e["T"].startswith("Merger") for e in b.entries), 1)
        r = verify(b, cli.read(ROOT / "references/bridge-spec.json"))
        self.assertEqual(r["status"], "PASS", r["issues"])
        self.assertEqual(r["output"], 180)

    def test_invalid_paths_atomic(self):
        b = Board()
        b.place("cw", (9, 8, 1))
        for points in [
            [(3, 8, 0), (9, 8, 0), (9, 8, 2)],
            [(3, 8, 0), (4, 9, 0)],
            [(3, 8, 0), (3, 8, 0)],
            [(3, 8, 0), (3, 8, 1), (3, 8, 2)],
            [(3, 8, 0), (3, 8, 2)],
        ]:
            with self.assertRaises(ValueError):
                b.belt_path(points)
            self.assertEqual(len(b.entries), 1)
            self.assertEqual(set(b.occ), {(9, 8, 1)})
        with self.assertRaises(ValueError):
            b.belt_paths([[(3, 8, 0), (14, 8, 0)], [(6, 5, 0), (6, 12, 0)]])
        self.assertEqual(len(b.entries), 1)

    def test_routing_layer_mask(self):
        b = Board()
        b.place("input", (2, 8, 0))
        b.place("output", (17, 8, 2))
        with self.assertRaises(ValueError):
            b.route(0, 1, lifts=True, layers=[0, 2])
        self.assertEqual(len(b.entries), 2)
