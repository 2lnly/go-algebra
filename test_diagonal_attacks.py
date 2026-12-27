"""A partition into eight adjacent pairs for an attack on a 4×4 square."""

from dataclasses import replace
from itertools import combinations
import unittest
from unittest.mock import patch

from go_algebra import move_report
from go_diagonal import formation, reserve, verify_rotations, zones
from go_formats import SGFParser, export_sgf, rectangle_instructions, verify_bundle
from go_rectangle import rows
from test_diagonal import square


def attacked(corners, color="X"):
    return replace(square(corners, color), to_play="O" if color == "X" else "X")


class RotatedDefense(unittest.TestCase):
    def test_eight_pairs_avoid_their_required_points(self):
        for k in range(5):
            for occupied in combinations("adkn", k):
                for color in "XO":
                    d = attacked(occupied, color)
                    board = d.board
                    for g in range(8):
                        frame = reserve(d.transformed(g))
                        self.assertIsNotNone(frame)
                        seen = set()
                        for sector in zones(board, frame):
                            points = {board.point(sector[p]) for p in ("from", "to")}
                            self.assertEqual(len(points), 2)
                            left, right = points
                            self.assertIn(left, board.boundary({right}))
                            self.assertTrue(seen.isdisjoint(points))
                            oriented = tuple(board.point(p) for p in sector["frame"])
                            shape = formation(rows(board, oriented))
                            self.assertEqual(board.coord(shape.opening), sector["response"])
                            self.assertTrue(points.isdisjoint(shape.required()))
                            seen |= points
                        self.assertEqual(seen, set(range(36)) - d.target)

    def test_no_plays_in_generation_or_verification(self):
        with patch("go_algebra.play_once", side_effect=AssertionError):
            for occupied in ("ad", "an", "adk", "adkn"):
                d = attacked(occupied)
                report = move_report(d)
                self.assertEqual(report["status"], "FORCED_LIFE")
                self.assertFalse(report["moves"])
                self.assertEqual(report["candidates_checked"], 0)
                with patch("go_diagonal.reserve", side_effect=AssertionError):
                    self.assertEqual(verify_bundle(report, expected=d)["claims_verified"], 1)
                sectors = report["rectangle_defense"]["sectors"]
                self.assertEqual(len(sectors), 8)
                self.assertEqual(sectors[0]["response"], "D4")
                self.assertEqual(sectors[0]["diagonal"]["reserve"], ["B3", "C2"])

    def test_attack_history_ko_and_tampering(self):
        d = attacked("adkn")
        frame = reserve(d)
        self.assertFalse(verify_rotations(replace(d, to_play="X"), frame))
        self.assertFalse(verify_rotations(attacked("de"), frame))
        self.assertFalse(verify_rotations(attacked("PQ"), frame))
        self.assertTrue(verify_rotations(replace(d, ko=d.board.point("D4")), frame))
        for name in ("C3", "D3", "C4", "D4", "C2"):
            p = d.board.point(name)
            past = d.board.cells[:p] + "X" + d.board.cells[p + 1:]
            self.assertEqual(verify_rotations(replace(d, forbidden=frozenset({past})), frame), name == "C2")
        for field in ("from", "response", "diagonal", "frame"):
            report = move_report(d)
            report["rectangle_defense"]["sectors"][2][field] = "E3"
            with self.assertRaises(ValueError):
                verify_bundle(report, expected=d)

    def test_sgf_marks_each_distinct_response_once(self):
        d = attacked("adkn")
        report = move_report(d)
        root = SGFParser(export_sgf(d, report)).parse()
        self.assertFalse(root.children)
        self.assertCountEqual(root.properties["SQ"], ["dc", "dd", "cd", "cc"])
        for line in rectangle_instructions(report["rectangle_defense"]):
            self.assertIn(line, root.properties["C"][0])
        self.assertIn("DIAGONAL.md", root.properties["C"][0])


if __name__ == "__main__":
    unittest.main()
