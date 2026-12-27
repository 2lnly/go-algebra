"""Check the bridge proof and all double and triple invasions of a 4×4 square."""

from collections import Counter
from dataclasses import replace
from itertools import combinations
import unittest
from unittest.mock import patch

from go_algebra import MoveProof, move_report, play_once, verify_move_proof
from go_flank import bridge_plans, verify_bridge
from go_formats import export_sgf, verify_bundle
from go_web import preview
from test_diagonal import diagram, square
from test_diagonal_geometry import LABELS, ROOM
from test_flank import expected_masks


OPTIONAL = "adkmniQ"


class CentralBridge(unittest.TestCase):
    def test_all_starting_positions_with_two_or_three_invaders(self):
        for count, expected in (
            (2, {"PROVEN_FOUR_GATE_MOVE": 102, "PROVEN_DIAGONAL_MOVE": 2,
                 "PROVEN_FLANK_MOVE": 12, "PROVEN_BRIDGE_MOVE": 4}),
            (3, {"PROVEN_FOUR_GATE_MOVE": 160, "PROVEN_DIAGONAL_MOVE": 84,
                 "PROVEN_FLANK_MOVE": 48, "PROVEN_BRIDGE_MOVE": 40, "UNRESOLVED": 228}),
        ):
            statuses = Counter()
            for locations in combinations(ROOM, count):
                d = diagram(locations)
                report = move_report(d)
                statuses[report["status"]] += 1
                verdict = verify_bundle(report, expected=d)
                self.assertTrue(verdict["valid"])
                self.assertEqual(verdict["claims_verified"], len(report["moves"]))
                self.assertEqual(bool(report["moves"]), report["status"] != "UNRESOLVED")
            self.assertEqual(statuses, expected)

    def test_all_openings_against_independent_masks(self):
        expected = expected_masks(OPTIONAL)
        self.assertEqual(len(expected), 656)
        claims = 0
        for hostile, moves in expected.items():
            d = diagram(hostile)
            actual = bridge_plans(d)
            self.assertEqual(set(actual), moves)
            for move, frame in actual.items():
                proof = MoveProof("bridge-life", move, "live", frame=frame)
                self.assertTrue(verify_move_proof(d, proof))
                claims += 1
        self.assertEqual(claims, 896)

    def test_all_rotations_and_both_colors_check_only_original_board(self):
        for color in "XO":
            for g in range(8):
                d = square(OPTIONAL, color).transformed(g)
                with patch("go_algebra.play_once", wraps=play_once) as plays:
                    report = move_report(d)
                    self.assertEqual(report["status"], "PROVEN_BRIDGE_MOVE")
                    with patch("go_flank.bridge_plans", side_effect=AssertionError):
                        self.assertEqual(verify_bundle(report, d)["claims_verified"], 1)
                    self.assertEqual({call.args[0] for call in plays.call_args_list}, {d})
                self.assertIn("BRIDGE.md", export_sgf(d, report))
                view = preview(d, report["moves"][0])["flank"]
                self.assertTrue(view["bridge"])
                self.assertEqual(view["routes"][0]["second"], view["routes"][1]["second"])
                self.assertNotEqual(view["routes"][0]["first"], view["routes"][1]["first"])

    def test_ko_history_missing_points_and_wrong_frame(self):
        d = square(OPTIONAL)
        move = d.board.point("D4")
        frame = bridge_plans(d)[move]
        for k in LABELS:
            self.assertEqual(verify_bridge(square(k), move, frame), k in OPTIONAL)
        self.assertFalse(verify_bridge(replace(d, ko=move), move, frame))
        self.assertFalse(verify_bridge(replace(d, to_play="O"), move, frame))
        past = d.board.cells[:move] + "X" + d.board.cells[move+1:]
        self.assertFalse(verify_bridge(replace(d, forbidden=frozenset({past})), move, frame))
        report = move_report(d)
        report["moves"][0]["frame"] = ["E5", "B5", "E2"]
        with self.assertRaises(ValueError):
            verify_bundle(report, expected=d)


if __name__ == "__main__":
    unittest.main()
