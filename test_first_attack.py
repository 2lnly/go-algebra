"""Check the full set of attack zones on independent starting diagrams."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from audit_rectangles import chamber
from go_algebra import Board, Diagram, find_moves, move_report
from go_first_attack import protected, reserve, responses, sectors, verify_reserve, verify_response
from go_formats import verify_bundle
from go_rectangle import required_points, rows
from go_web import preview


def setup(diagram, black=(), white=()):
    cells = list(diagram.board.cells)
    for group, symbol in ((black, "X"), (white, "O")):
        for p in group:
            cells[p] = symbol
    board = Board(diagram.board.size, "".join(cells))
    return Diagram(board, board.component(0), diagram.to_play)


def box(board, a, b):
    r, c = divmod(board.point(a), board.size)
    y, x = divmod(board.point(b), board.size)
    return {i * board.size + j for i in range(min(r, y), max(r, y) + 1)
            for j in range(min(c, x), max(c, x) + 1)}


class FirstAttackTests(unittest.TestCase):
    def test_four_quarter_turns_partition_the_two_outer_layers(self):
        for h, w in ((6, 6), (7, 6), (6, 23), (23, 23)):
            d = chamber(h, w, "O")
            with patch("go_algebra.play_once", side_effect=AssertionError):
                report = move_report(d)
                self.assertTrue(verify_bundle(report, expected=d)["valid"])
            self.assertEqual(report["status"], "FORCED_LIFE")
            self.assertEqual(report["candidates_checked"], 0)
            frame = reserve(d)
            grid = rows(d.board, frame)
            mapped = set()
            for sector in sectors(d, frame):
                points = box(d.board, sector["from"], sector["to"])
                self.assertTrue(mapped.isdisjoint(points))
                self.assertNotIn(d.board.point(sector["response"]), points)
                mapped.update(points)
            self.assertEqual(mapped, required_points(grid))
            self.assertEqual(len(protected(grid)), len(mapped) + 4)

    def test_each_input_in_the_minimal_square(self):
        # Build each single-stone puzzle as a fresh setup, including the center.
        d = chamber(6, 6)
        attack = replace(d, to_play="O")
        frame = reserve(attack)
        zones = sectors(d, frame)
        for p in d.board.components(".")[0]:
            with self.subTest(intruder=d.board.coord(p)):
                puzzle = setup(d, white=[p])
                zone = next((s for s in zones if p in box(d.board, s["from"], s["to"])), None)
                answer = (zone or zones[0])["response"]
                report = move_report(puzzle)
                self.assertTrue(verify_bundle(report, expected=puzzle)["valid"])
                proofs = {proof["move"]: proof for proof in report["moves"]}
                self.assertIn(answer, proofs)
                if zone:
                    self.assertEqual(len(proofs), 2)
                    self.assertEqual(proofs[answer]["rule"], "rectangle-response")
                    self.assertEqual(preview(puzzle, proofs[answer])["intruder"], d.board.coord(p))
                else:
                    self.assertEqual(proofs[answer]["rule"], "rectangle-life")

    def test_one_interference_is_the_limit(self):
        d = chamber(6, 7)
        grid = rows(d.board, reserve(replace(d, to_play="O")))
        puzzle = setup(d, white=[grid[-1][-1]])
        self.assertIsNone(reserve(replace(puzzle, to_play="O")))
        first, second = sorted(responses(puzzle))
        limited = replace(puzzle, ko=first)
        self.assertEqual(set(responses(limited)), {second})
        self.assertFalse(verify_response(limited, first, responses(puzzle)[first]))
        for p in (grid[-1][-2], grid[2][2], grid[0][0]):
            self.assertFalse(responses(setup(puzzle, white=[p])))
        for malformed in ((0, 0, 0), (None, 0, 0), (1, 2)):
            self.assertFalse(verify_response(puzzle, first, malformed))
        self.assertFalse(verify_reserve(d, responses(puzzle)[first]))

    def test_history_and_living_stones_outside_the_protected_set(self):
        d = chamber(9, 9, "O")
        frame = reserve(d)
        g = rows(d.board, frame)
        core = setup(d, [g[4][3]], [g[4][4]])
        self.assertEqual(reserve(core), frame)
        # A current ko addresses the attacker, and the center may have a past.
        earlier = setup(d, [g[4][4]]).board.cells
        self.assertTrue(verify_reserve(replace(core, forbidden=frozenset({earlier}), ko=g[0][1]), frame))
        for p in (g[2][-3], g[0][1], g[1][4]):
            past = setup(d, [p]).board.cells
            blocked = replace(d, forbidden=frozenset({past}))
            self.assertIsNone(reserve(blocked))
            self.assertFalse(verify_reserve(blocked, frame))
            invaded = replace(setup(d, white=[g[-1][-1]]), to_play="X", forbidden=blocked.forbidden)
            self.assertFalse(responses(invaded))
        self.assertEqual(find_moves(core).reserve, frame)
