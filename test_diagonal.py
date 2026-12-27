"""Compare rotated diagonal witnesses with independent coordinate masks."""

from collections import defaultdict
from dataclasses import replace
from itertools import combinations
import unittest
from unittest.mock import patch

from go_algebra import Board, Diagram, MoveProof, move_report, play_once, verify_move_proof
from go_diagonal import plans, verify_diagonal
from go_formats import export_sgf, verify_bundle
from go_web import preview
from test_diagonal_geometry import CLEAR, FRAMES, LABELS, ROOM, WALL


def diagram(occupied, color="X"):
    enemy = "O" if color == "X" else "X"
    grid = (divmod(i, 6) for i in range(36))
    board = Board(6, "".join(color if p in WALL else enemy if p in occupied else "." for p in grid))
    return Diagram(board, board.component(0), color)


def square(stones, color="X"):
    return diagram({FRAMES[0][k] for k in stones}, color)


class DiagonalProofs(unittest.TestCase):
    def test_compare_every_witness_with_independent_masks(self):
        expected = defaultdict(set)
        for frame in FRAMES:
            available = ROOM - {frame[p] for p in CLEAR}
            i, j = frame["f"]
            for k in range(9):
                for occupied in combinations(available, k):
                    expected[frozenset(occupied)].add(6 * i + j)
        self.assertEqual(len(expected), 880)
        claims = 0
        for occupied, moves in expected.items():
            d = diagram(occupied)
            actual = plans(d)
            self.assertEqual(set(actual), moves)
            for move, frame in actual.items():
                self.assertTrue(verify_move_proof(d, MoveProof("diagonal-life", move, "live", frame=frame)))
                claims += 1
            report = move_report(d)
            self.assertTrue(report["moves"])
            self.assertTrue(verify_bundle(report, expected=d)["valid"])
        self.assertEqual(claims, 1024)

    def test_both_colors_and_independent_checking(self):
        for color in "XO":
            for g in range(8):
                d = square("PQ", color).transformed(g)
                with patch("go_algebra.play_once", wraps=play_once) as checks:
                    report = move_report(d)
                    self.assertEqual(report["status"], "PROVEN_DIAGONAL_MOVE")
                    self.assertEqual(report["symmetry_moves_reused"], 1)
                    self.assertEqual(report["candidates_checked"], 1)
                    with patch("go_diagonal.plans", side_effect=AssertionError):
                        self.assertEqual(verify_bundle(report, d)["claims_verified"], 2)
                    self.assertEqual({call.args[0] for call in checks.call_args_list}, {d})
                self.assertIn("DIAGONAL.md", export_sgf(d, report))

    def test_all_optional_points_invaded_and_tampered_frame(self):
        d = square(set(LABELS) - set(CLEAR))
        report = move_report(d)
        self.assertEqual([proof["move"] for proof in report["moves"]], ["D4"])
        proof = report["moves"][0]
        self.assertEqual(preview(d, proof)["diagonal"], {
            "reserve": ["B3", "C2"], "opposite": "C3",
            "anchors": {"D5": ["E4", "E3"], "E4": ["D5", "C5"]},
        })
        proof["frame"][0] = "B4"
        with self.assertRaises(ValueError):
            verify_bundle(report, expected=d)

    def test_each_missing_vacancy_or_damaged_wall_rejects_frame(self):
        d = square("")
        move = d.board.point("D4")
        frame = plans(d)[move]
        for k in LABELS:
            self.assertEqual(verify_diagonal(square(k), move, frame), k not in CLEAR)
        for p in d.target:
            if p in (0, 5, 30, 35):
                continue
            board = Board(6, d.board.cells[:p] + "." + d.board.cells[p+1:])
            self.assertFalse(verify_diagonal(Diagram(board, board.component(0)), move, frame))
        self.assertFalse(verify_diagonal(d, move, (True, 25, 10)))
        self.assertFalse(verify_diagonal(d, move, (0, 18, 3)))
        self.assertFalse(verify_diagonal(replace(d, to_play="O"), move, frame))
        self.assertFalse(verify_diagonal(replace(d, ko=move), move, frame))
        self.assertNotIn(move, plans(replace(d, ko=move)))

    def test_permanent_opening_excludes_history(self):
        d = square("PQ")
        move = d.board.point("D4")
        frame = plans(d)[move]
        for point in ("D4", "B3", "C3", "C5"):
            p = d.board.point(point)
            old = d.board.cells[:p] + "X" + d.board.cells[p+1:]
            guarded = replace(d, forbidden=frozenset({old}))
            self.assertEqual(verify_diagonal(guarded, move, frame), p != move)


if __name__ == "__main__":
    unittest.main()
