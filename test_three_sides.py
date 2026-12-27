"""Check the open three-sided shape, independent caps and proof transport."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from go_algebra import Board, Diagram, move_report, permutation
from go_formats import export_sgf, verify_bundle
from go_three_sides import geometry, plans, verify_sides
from go_web import preview


def open_shape(h, d, k):
    n = max(h, d, k) + 5
    wall = set(range(d + 2))
    wall.update(i * n for i in range(1, h + 2))
    wall.update(i * n + d + 1 for i in range(1, k + 2))
    wall.update((h + 1) * n + j for j in (1, 2))
    wall.update((k + 1) * n + j for j in (d - 1, d))
    board = Board(n, "".join("X" if p in wall else "." for p in range(n*n)))
    return Diagram(board, frozenset(wall), "X")


class ThreeSides(unittest.TestCase):
    def test_all_eight_directions_and_different_lengths(self):
        for h, d, k in ((6, 4, 3), (8, 8, 3), (6, 8, 7), (20, 13, 11)):
            puzzle = open_shape(h, d, k)
            n = puzzle.board.size
            frame = n + 1, h*n + 1, n + d
            for g in range(8):
                mapping = permutation(n, g)
                move = mapping[n + 2]
                witness = tuple(mapping[p] for p in frame)
                transformed = puzzle.transformed(g)
                with self.subTest(h=h, d=d, k=k, g=g):
                    self.assertEqual(plans(transformed)[move], witness)
                    self.assertTrue(verify_sides(transformed, move, witness))
                    sides = geometry(transformed, witness)
                    self.assertEqual(len(sides.required), 2 * (d + h + k - 4))
                    self.assertEqual(sides.right_start, mapping[k*n + d - 1])

    def test_missing_walls_or_caps_and_short_dimensions(self):
        base = open_shape(6, 8, 3)
        board = base.board
        frame = next(iter(plans(base).values()))
        for p in base.target:
            # Skip unused diagonal corner stones.
            if p in (0, 9, 7 * board.size, 4 * board.size + 9):
                continue
            damaged = Board(board.size, board.cells[:p] + "." + board.cells[p+1:])
            self.assertIsNone(geometry(Diagram(damaged, damaged.component(0), "X"), frame))
        for h, d, k in ((5, 8, 3), (6, 3, 3), (6, 8, 2)):
            puzzle = open_shape(h, d, k)
            n = puzzle.board.size
            self.assertFalse(verify_sides(puzzle, n+2, (n+1, h*n+1, n+d)))

    def test_ko_history_and_independent_verification(self):
        d = open_shape(8, 8, 3)
        move, frame = next(iter(plans(d).items()))
        self.assertFalse(verify_sides(replace(d, ko=move), move, frame))
        self.assertFalse(verify_sides(replace(d, to_play="O"), move, frame))
        self.assertFalse(verify_sides(d, move, (frame[0], frame[0], frame[2])))
        for p in geometry(d, frame).required | {d.board.point("F6")}:
            past = d.board.cells[:p] + "X" + d.board.cells[p+1:]
            before = replace(d, forbidden=frozenset({past}))
            self.assertEqual(verify_sides(before, move, frame), p == d.board.point("F6"))
        proof = move_report(d)
        self.assertEqual(proof["moves"][0]["rule"], "three-sides")
        with patch("go_three_sides.plans", side_effect=AssertionError):
            self.assertTrue(verify_bundle(proof, expected=d)["valid"])
        self.assertIn("THREE_SIDES.md", export_sgf(d, proof))
        view = preview(d, proof["moves"][0])
        self.assertEqual(view["far_strip"], {"start": "H10", "length": 3})
        self.assertEqual(len(view["required"]), 30)
        proof["moves"][0]["frame"][1] = "B6"
        with self.assertRaises(ValueError):
            verify_bundle(proof, expected=d)
