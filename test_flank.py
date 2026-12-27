"""Exercise the 4×4 side connections on asymmetric and reflected inputs."""

from collections import defaultdict
from dataclasses import replace
from itertools import combinations
import unittest
from unittest.mock import patch

from go_algebra import MoveProof, move_report, play_once, verify_move_proof
from go_flank import plans, verify_flank
from go_formats import export_sgf, verify_bundle
from go_web import preview
from test_diagonal import diagram, square
from test_diagonal_geometry import FRAMES, LABELS
from test_flank_geometry import OPTIONAL


def expected_masks(optional):
    expected = defaultdict(set)
    for frame in FRAMES:
        available = [frame[p] for p in optional]
        r, c = frame["f"]
        for k in range(len(available) + 1):
            for stones in combinations(available, k):
                expected[frozenset(stones)].add(6 * r + c)
    return expected


class FlankProofs(unittest.TestCase):
    def test_coverage_across_all_masks(self):
        expected = expected_masks(OPTIONAL)
        self.assertEqual(len(expected), 169)
        claims = 0
        for hostile, openings in expected.items():
            d = diagram(hostile)
            results = plans(d)
            self.assertEqual(set(results), openings)
            for move, frame in results.items():
                proof = MoveProof("flank-life", move, "live", frame=frame)
                self.assertTrue(verify_move_proof(d, proof))
                claims += 1
            report = move_report(d)
            self.assertTrue(report["moves"])
            self.assertTrue(verify_bundle(report, expected=d)["valid"])
        self.assertEqual(claims, 248)

    def test_verify_opening_alone_in_both_colors(self):
        for color in "XO":
            for g in range(8):
                d = square(OPTIONAL, color).transformed(g)
                with patch("go_algebra.play_once", wraps=play_once) as plays:
                    report = move_report(d)
                    self.assertEqual(report["status"], "PROVEN_FLANK_MOVE")
                    with patch("go_flank.plans", side_effect=AssertionError):
                        self.assertEqual(verify_bundle(report, d)["claims_verified"], 1)
                    self.assertEqual({call.args[0] for call in plays.call_args_list}, {d})
                self.assertIn("FLANK.md", export_sgf(d, report))
                view = preview(d, report["moves"][0])
                self.assertEqual([len(row["second"]) for row in view["flank"]["routes"]], [3, 3])
                self.assertEqual([len(row["first"]) for row in view["flank"]["routes"]], [2, 1])

    def test_history_ko_and_each_required_point(self):
        d = square(OPTIONAL)
        move = d.board.point("D4")
        frame = plans(d)[move]
        for k in LABELS:
            self.assertEqual(verify_flank(square(k), move, frame), k in OPTIONAL)
        self.assertFalse(verify_flank(replace(d, ko=move), move, frame))
        self.assertFalse(verify_flank(replace(d, to_play="O"), move, frame))
        past = d.board.cells[:move] + "X" + d.board.cells[move+1:]
        self.assertFalse(verify_flank(replace(d, forbidden=frozenset({past})), move, frame))
        for key, value in (("move", "C4"), ("rule", "diagonal-life"),
                           ("frame", ["B5", "E5", "B2"]), ("eyespace", ["E3"])):
            report = move_report(d)
            report["moves"][0][key] = value
            with self.assertRaises(ValueError):
                verify_bundle(report, d)


if __name__ == "__main__":
    unittest.main()
