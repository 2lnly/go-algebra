"""Static bounds for advancing walls without a pass-life certificate."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from go_algebra import Board, Diagram, certify_life, find_moves, move_report, permutation, play_once
from go_formats import verify_bundle
from go_sweep_race import race_sweep


CORRIDOR = """
    .........
    .........
    OOOOOOOOO
    ....X....
    OOOOOOOOO
    .........
    .........
    .........
    .........
"""

GATE = """
    ...........
    .OOOOOOOOO.
    .O.XXOXX.O.
    .O.X...X.O.
    .O.XXXXX.O.
    .O.......O.
    .OOOOOOOOO.
    ...........
    ...........
    ...........
    ...........
"""

PAIR = """
    ...........
    .OOOOOOOOO.
    .OOOO..OOO.
    .O.......O.
    .OX......O.
    .OOOOOOOOO.
    ...........
    ...........
    ...........
    ...........
    ...........
"""


def puzzle(rows, target):
    board = Board.parse(rows)
    return Diagram(board, board.component(board.point(target)), "O")


class SweepRace(unittest.TestCase):
    def test_solver_only_checks_openings_and_rejects_altered_witnesses(self):
        d = puzzle(GATE, "D9")
        with patch("go_algebra.play_once", wraps=play_once) as plays:
            report = move_report(d)
            self.assertTrue(verify_bundle(report, d)["valid"])
            self.assertEqual({args[0][0] for args in plays.call_args_list}, {d})
        proof, = report["moves"]
        self.assertEqual((proof["move"], proof["rule"]), ("F8", "sweep-race"))
        self.assertIn("15 turns", proof["reason"])
        proof["eyespace"].pop()
        with self.assertRaises(ValueError):
            verify_bundle(report, d)

    def test_defense_budget_and_independent_verification(self):
        d = replace(puzzle(CORRIDOR, "E6"), to_play="X")
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            report = move_report(d)
            self.assertTrue(verify_bundle(report, d)["valid"])
        cert = report["capture_certificate"]
        self.assertEqual(cert["rule"], "swept-race")
        self.assertIn("8 turns", report["capture_reason"])
        cert["area"].pop()
        with self.assertRaises(ValueError):
            verify_bundle(report, d)
        rows = d.board.rows()
        rows[1] = "X........"
        tie = replace(d, board=Board.parse("\n".join(rows)))
        self.assertEqual(find_moves(tie).status, "UNRESOLVED")
        self.assertEqual(find_moves(replace(tie, to_play="O")).status, "PROVEN_KILL_MOVE")

    def test_two_weak_chains_can_sweep_eight_shared_points_without_play(self):
        d = puzzle(CORRIDOR, "E6")
        self.assertFalse(certify_life(d.board, "O")[0].chains)
        expected = frozenset(d.board.point(p) for p in "A6 B6 C6 D6 F6 G6 H6 J6".split())
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            self.assertEqual(race_sweep(d), (expected, expected))
            self.assertEqual(race_sweep(replace(d, to_play="X"), True), (expected, expected))

    def test_each_chain_needs_strictly_more_than_the_outside_budget(self):
        base = puzzle(CORRIDOR, "E6")
        for outside in (9, 8, 7):
            for row in (1, 5):
                # Restrict just one wall. The other still has all nine liberties.
                rows = base.board.rows()
                rows[row] = "X" * (9 - outside) + "." * outside
                for defender_first in (True, False):
                    d = replace(base, board=Board.parse("\n".join(rows)),
                                to_play="X" if defender_first else "O")
                    with self.subTest(row=row, outside=outside, defender_first=defender_first):
                        area, moves = race_sweep(d, defender_first)
                        self.assertEqual(len(area), 8)
                        self.assertEqual(moves, area if outside > (8 if defender_first else 7)
                                         else frozenset())

    def test_even_a_chain_without_shared_points_has_to_survive(self):
        weak = puzzle("""
            ..O.....O..
            ..O.....O..
            ..O.....O..
            ..OO...OO..
            OOOXOOOXOOO
            ...XXXXX...
            OOOOOOOOOOO
            ...........
            ...........
            ...........
            ...........
        """, "E6")
        area, moves = race_sweep(weak)
        self.assertEqual(len(area), 6)
        self.assertFalse(moves)
        # The middle wall touches only the target. Extending its back restores the proof.
        cells = list(weak.board.cells)
        for point in ("F8", "F9", "F10", "F11"):
            cells[weak.board.point(point)] = "O"
        strong = replace(weak, board=Board(11, "".join(cells)))
        self.assertEqual(race_sweep(strong), (area, area))

    def test_gate_can_be_closed_only_by_the_attacker_moving_first(self):
        base = puzzle(GATE, "D9")
        gate = base.board.point("F8")
        for swap in (False, True):
            flip = str.maketrans("XO", "OX" if swap else "XO")
            board = Board(11, base.board.cells.translate(flip))
            for g in range(8):
                d = Diagram(board, base.target, "O".translate(flip)).transformed(g)
                with self.subTest(swap=swap, symmetry=g):
                    area, moves = race_sweep(d)
                    self.assertEqual(len(area), 16)
                    self.assertEqual(moves, {permutation(11, g)[gate]})
                    defense = replace(d, to_play="X".translate(flip))
                    self.assertEqual(race_sweep(defense, True), (area, frozenset()))

    def test_adjacent_interior_pair_beyond_initial_liberties(self):
        d = puzzle(PAIR, "C7")
        interior = {d.board.point(p) for p in ("F8", "G8")}
        self.assertFalse(interior & d.board.boundary(d.target))
        area, moves = race_sweep(d)
        self.assertEqual(len(area), 15)
        self.assertEqual(moves, area - interior)
        self.assertEqual(race_sweep(replace(d, to_play="X"), True), (area, moves))

    def test_history_uses_the_attacker_color_even_when_defending(self):
        base = puzzle(PAIR, "C7")
        for point in ("J7", "F8"):
            for previous in "XO":
                cells = list(base.board.cells)
                cells[base.board.point(point)] = previous
                for turn in "XO":
                    d = replace(base, to_play=turn, forbidden=frozenset({"".join(cells)}))
                    with self.subTest(point=point, previous=previous, turn=turn):
                        area, moves = race_sweep(d, defender_first=turn == "X")
                        self.assertEqual(len(area), 15)
                        self.assertEqual(bool(moves), previous != "O")

    def test_ko_applies_only_to_the_side_currently_moving(self):
        base = puzzle(CORRIDOR, "E6")
        ko = base.board.point("A6")
        area, moves = race_sweep(replace(base, ko=ko))
        self.assertEqual(moves, area - {ko})
        self.assertEqual(race_sweep(replace(base, to_play="X", ko=ko), True), (area, area))
        gate = puzzle(GATE, "D9")
        self.assertFalse(race_sweep(replace(gate, ko=gate.board.point("F8")))[1])

    def test_reject_another_defending_chain_wrong_turn_or_missing_target(self):
        other = puzzle(CORRIDOR.replace("....X....", "X...X...."), "E6")
        self.assertFalse(race_sweep(other)[1])
        base = puzzle(CORRIDOR, "E6")
        self.assertFalse(race_sweep(base, True)[1])
        self.assertFalse(race_sweep(replace(base, to_play="X"))[1])
        self.assertEqual(race_sweep(Diagram(base.board)), (frozenset(), frozenset()))


if __name__ == "__main__":
    unittest.main()
