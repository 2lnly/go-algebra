"""Private-eye capture by domination of every reachable vacancy."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from go_algebra import Board, Diagram, certify_life, move_report, permutation, play_once, target_chain
from go_formats import verify_bundle
from go_web import preview
from go_dominance import dominance_points, verify_dominance


OPEN = """
    XXXXXXX
    X.....X
    XO.OOOX
    XO.OOOX
    XOOOOOX
    XXXXXXX
    XXXXXXX
"""

CLOSED = """
    XXXXXXX
    X.....X
    XOOOOOX
    XO.OOOX
    XOOOOOX
    XXXXXXX
    XXXXXXX
"""

DISCONNECTED = """
    XXXXXX
    X.O..X
    XO.OOX
    XOOOOX
    XXXXXX
    XXXXXX
"""


def puzzle(source, turn="O"):
    board = Board.parse(source)
    return Diagram(board, board.component(0), turn)


class Dominance(unittest.TestCase):
    def test_private_eye_report_and_board_marks(self):
        d = puzzle(OPEN)
        with patch("go_algebra.play_once", wraps=play_once) as plays:
            report = move_report(d)
            proof, = report["moves"]
            view = preview(d, proof)
            with patch("go_dominance.dominance_points", side_effect=AssertionError("Regenerated")):
                self.assertTrue(verify_bundle(report, d)["valid"])
            self.assertEqual({c.args[0] for c in plays.call_args_list}, {d})
        self.assertEqual((proof["rule"], proof["move"]), ("private-eye", "C5"))
        self.assertEqual(view["private"], ["C4"])
        self.assertEqual(view["shared"], "B6 C6 D6 E6 F6".split())
        self.assertIn("Keep C4 private", proof["reason"])
        proof["move"] = "B6"
        with self.assertRaises(ValueError):
            verify_bundle(report, d)

    def test_defender_first_needs_the_entire_original_region(self):
        d = puzzle(CLOSED, "X")
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            report = move_report(d)
            self.assertTrue(verify_bundle(report, d)["valid"])
            cert = report["capture_certificate"]
            self.assertEqual(cert["rule"], "dominant-invader")
            cert["area"].remove("C4")
            with self.assertRaises(ValueError):
                verify_bundle(report, d)

    def test_twenty_point_rectangle_closes_an_eye_without_taking_a_liberty(self):
        d = puzzle(OPEN)
        board, target = d.board, target_chain(d)
        area, = board.regions("X")
        move = board.point("C5")
        self.assertEqual(len(area), 20)
        self.assertEqual(len(target.liberties), 5)
        self.assertNotIn(move, target.liberties)
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            self.assertEqual(dominance_points(d, area), {move})
            with patch("go_dominance.dominance_points", side_effect=AssertionError("Unexpected solve")):
                self.assertTrue(verify_dominance(d, area, move))
            self.assertFalse(verify_dominance(d, area, board.point("B6")))
            self.assertFalse(verify_dominance(d, area - {board.point("C4")}, move))
            self.assertFalse(verify_dominance(replace(d, to_play="X"), area))

    def test_defender_first_requires_one_connected_invading_chain(self):
        d = puzzle(CLOSED, "X")
        area, = d.board.regions("X")
        self.assertTrue(verify_dominance(d, area))
        self.assertFalse(dominance_points(d, area))
        self.assertFalse(verify_dominance(d, area, d.board.point("B6")))
        self.assertFalse(verify_dominance(replace(d, to_play="O"), area))
        self.assertFalse(verify_dominance(replace(d, target=frozenset()), area))
        divided = puzzle(DISCONNECTED, "X")
        area, = divided.board.regions("X")
        self.assertFalse(verify_dominance(divided, area))

    def test_two_invaders_must_connect_in_every_orientation_and_color(self):
        base = puzzle(DISCONNECTED)
        expected = {base.board.point(p) for p in ("B5", "D5")}
        for swap in (False, True):
            flip = str.maketrans("XO", "OX" if swap else "XO")
            board = Board(6, base.board.cells.translate(flip))
            for g in range(8):
                with self.subTest(swap=swap, symmetry=g):
                    d = Diagram(board, base.target, base.to_play.translate(flip)).transformed(g)
                    area, = d.board.regions("X".translate(flip))
                    moves = {permutation(6, g)[p] for p in expected}
                    self.assertEqual(dominance_points(d, area), moves)
                    for point in d.board.empty_in(area):
                        self.assertEqual(verify_dominance(d, area, point), point in moves)

    def test_private_eye_may_be_larger_than_one_point(self):
        d = puzzle(CLOSED.replace("XO.OOOX", "XO..OOX"), "X")
        area, = d.board.regions("X")
        self.assertTrue(verify_dominance(d, area))
        filled = puzzle(CLOSED.replace("XO.OOOX", "XOOOOOX"), "X")
        self.assertFalse(verify_dominance(filled, area))

    def test_shared_liberties_can_still_hide_an_uncovered_escape(self):
        d = puzzle("""
            XXXXXXXXX
            X.OO.OOOX
            XOO...OOX
            XOOO.OOOX
            XO.OOOOOX
            XOOOOOOOX
            XXXXXXXXX
            XXXXXXXXX
            XXXXXXXXX
        """, "X")
        board = d.board
        area, = board.regions("X")
        invader, = [chain for chain in board.chains() if chain.color == "O"]
        self.assertTrue(target_chain(d).liberties <= invader.liberties)
        self.assertNotIn(board.point("E7"), invader.liberties)
        self.assertFalse(verify_dominance(d, area))

    def test_history_and_ko_use_the_attacking_color_and_correct_turn(self):
        base = puzzle(OPEN)
        area, = base.board.regions("X")
        move = base.board.point("C5")
        ko = replace(base, ko=move)
        self.assertFalse(dominance_points(ko, area))
        self.assertFalse(verify_dominance(ko, area, move))
        defense = puzzle(CLOSED, "X")
        self.assertTrue(verify_dominance(replace(defense, ko=defense.board.point("B6")), area))
        for d, opening in ((base, move), (defense, None)):
            for color in "XO":
                past = ["."] * len(d.board.cells)
                past[d.board.point("B6")] = color
                restricted = replace(d, forbidden=frozenset({"".join(past)}))
                self.assertEqual(verify_dominance(restricted, area, opening), color == "X")

    def test_outside_stones_need_independent_support(self):
        source = """
            XXXXXXXOO
            X.....XOO
            XO.OOOXOO
            XO.OOOXOO
            XOOOOOXOO
            XXXXXXXOO
            OOOOOOOOO
            O.O.OOOOO
            OOOOOOOOO
        """
        d = puzzle(source)
        move = d.board.point("C7")
        area, = [r for r in d.board.regions("X") if move in r]
        support, _ = certify_life(d.board, "O", exclude=area)
        self.assertFalse(dominance_points(d, area))
        self.assertEqual(dominance_points(d, area, support), {move})
        self.assertTrue(verify_dominance(d, area, move, support))
        self.assertFalse(verify_dominance(d, area, move, replace(support, color="X")))
        weak = puzzle(source.replace("O.O.OOOOO", "O.OOOOOOO"))
        self.assertFalse(verify_dominance(weak, area, move, support))
        self.assertFalse(verify_dominance(weak, area, move))

    def test_full_width_chamber_and_invalid_openings(self):
        n = 25
        edge, gap = "X" * n, "X" + "." * (n - 2) + "X"
        neck, wall = "XO." + "O" * (n - 4) + "X", "X" + "O" * (n - 2) + "X"
        d = puzzle("\n".join([edge, gap, neck, neck, wall] + [edge] * (n - 5)))
        area, = d.board.regions("X")
        self.assertEqual(len(area), 92)
        self.assertEqual(dominance_points(d, area), {d.board.point("C23")})
        for move in (True, -1, n**2, d.board.point("A25"), d.board.point("B23")):
            self.assertFalse(verify_dominance(d, area, move))


if __name__ == "__main__":
    unittest.main()
