"""Static life responses after the attacker gets the first turn."""

import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from go_algebra import Board, Diagram, move_report, permutation, target_chain
from go_formats import export_sgf, verify_bundle
from go_safe_reply import replies, verify_replies


FOUR = "XXXXXX X....X XXXXXX XXXXXX XXXXXX XXXXXX"
SIX = "XXXXX X..XX X..XX X..XX XXXXX"
EXTRA_EYE = "XXXXXX X...XX X...XX X...XX XXXXXX X.XXXX"


def attack(source):
    board = Board.parse(source.replace(" ", "\n"))
    return Diagram(board, board.component(0), "O")


def named(diagram):
    coord = diagram.board.coord
    return {coord(y): {coord(z) for z in finishes} for y, finishes in replies(diagram).items()}


def historical(d, point, color):
    cells = list(d.board.cells)
    cells[d.board.point(point)] = color
    return replace(d, forbidden=frozenset({"".join(cells)}))


class SafeReply(unittest.TestCase):
    def test_forced_life_report_has_no_attack_or_board_variations(self):
        d = attack(SIX)
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            report = move_report(d)
            self.assertEqual(report["status"], "FORCED_LIFE")
            self.assertEqual(report["moves"], [])
            self.assertEqual(report["reply_certificate"]["B3"], ["C4", "C3", "C2"])
            self.assertIsNone(report["life_certificate_now"])
            with patch("go_safe_reply.replies", side_effect=AssertionError("Regenerated")):
                self.assertEqual(verify_bundle(report, d)["claims_verified"], 1)
        sgf = export_sgf(d, report)
        self.assertNotIn(";B[", sgf)
        self.assertNotIn(";W[", sgf)
        self.assertIn("After B3", sgf)

    def test_cannot_forge_response_or_claim_pass_life(self):
        d = attack(SIX)
        for bad in ("too-few", "collision", "direct", "nothing", "claim", "pass", "hide"):
            report = move_report(d)
            rows = report["reply_certificate"]
            if bad == "too-few":
                rows["B3"].pop()
            elif bad == "collision":
                rows["B3"][0] = "B3"
            elif bad == "direct":
                rows["B3"] = []
            elif bad == "nothing":
                del report["reply_certificate"]
            elif bad == "claim":
                report["moves"] = [{}]
            elif bad == "pass":
                report["status"] = "TARGET_ALREADY_ALIVE"
            else:
                report["status"] = "UNRESOLVED"
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                verify_bundle(report, d)

    def test_straight_four_has_two_direct_choices_but_three_has_only_one(self):
        d = attack(FOUR)
        self.assertEqual(named(d), {"C5": set(), "D5": set()})
        self.assertTrue(verify_replies(d, tuple(replies(d).items())))
        three = attack(FOUR.replace("X....X", "X...XX"))
        self.assertFalse(replies(three))
        self.assertFalse(verify_replies(three, tuple(replies(d).items())))

    def test_two_by_three_requires_three_finishes_for_each_gate(self):
        d = attack(SIX)
        self.assertEqual(named(d), {
            "B3": {"C4", "C3", "C2"},
            "C3": {"B4", "B3", "B2"},
        })
        first, second = replies(d).items()
        y, finishes = first
        self.assertTrue(verify_replies(d, (first, second)))
        for omitted in finishes:
            self.assertFalse(verify_replies(d, ((y, finishes - {omitted}), second)))
        self.assertFalse(verify_replies(d, ((y, frozenset()), second)))
        self.assertFalse(verify_replies(d, (first, first)))
        self.assertFalse(verify_replies(d, (first,)))

    def test_ko_belongs_to_attacker_and_old_defender_stones_block_both_levels(self):
        for source, point in ((FOUR, "C5"), (SIX, "B3"), (SIX, "B4")):
            d = attack(source)
            rows = tuple(replies(d).items())
            with self.subTest(point=point):
                ko = replace(d, ko=d.board.point(point))
                self.assertEqual(replies(ko), dict(rows))
                self.assertTrue(verify_replies(ko, rows))
                for color, allowed in (("X", False), ("O", True)):
                    restricted = historical(d, point, color)
                    self.assertEqual(bool(replies(restricted)), allowed)
                    self.assertEqual(verify_replies(restricted, rows), allowed)

    def test_an_independent_vital_eye_can_supply_one_component(self):
        d = attack(EXTRA_EYE)
        result = named(d)
        self.assertEqual(result["C5"], set())
        self.assertEqual(result["B5"], {"C5", "C3", "B4", "D4"})
        self.assertNotIn("B1", result)
        # A direct and a two-gate response may be combined in one proof.
        rows = tuple((y, ends) for y, ends in replies(d).items() if d.board.coord(y) in {"B5", "C5"})
        self.assertTrue(verify_replies(d, rows))
        without = attack(EXTRA_EYE.replace("X.XXXX", "XXXXXX"))
        self.assertFalse(replies(without))
        self.assertFalse(verify_replies(without, rows))
        # The reserved eye cannot double as a finishing gate.
        y = d.board.point("B5")
        forged = (y, replies(d)[y] | {d.board.point("B1")})
        self.assertFalse(verify_replies(d, (forged, (d.board.point("C5"), frozenset()))))

    def test_only_one_safe_first_gate_is_insufficient_even_with_many_finishes(self):
        d = attack("XXXXXXX XX..XXX X.....X XX..XXX XXXXXXX XXXXXXX XXXXXXX")
        self.assertFalse(replies(d))
        options = frozenset(d.board.point(p) for p in ("B5", "C4", "C6", "D5"))
        self.assertFalse(verify_replies(d, ((d.board.point("E5"), options),)))

    def test_finish_may_attach_through_the_first_gate_across_all_symmetries(self):
        source = (Path(__file__).with_name("examples") / "wide_fourteen.txt").read_text()
        base = attack(source)
        table = replies(base)
        link = base.board.point("D5")
        self.assertNotIn(link, target_chain(base).liberties)
        self.assertIn(link, table[base.board.point("E5")])
        for color in "XO":
            board = Board(base.board.size, base.board.cells.replace("X", color))
            other = "X" if color == "O" else "O"
            for g in range(8):
                d = Diagram(board, base.target, other).transformed(g)
                action = permutation(board.size, g)
                mapped = {action[y]: frozenset(action[z] for z in options)
                          for y, options in table.items()}
                with self.subTest(color=color, symmetry=g):
                    self.assertEqual(replies(d), mapped)
                    self.assertTrue(verify_replies(d, tuple(mapped.items())))

    def test_intruders_can_be_inside_the_protected_eyes_but_block_gates(self):
        source = (Path(__file__).with_name("examples") / "two_pockets.txt").read_text()
        d = attack(source)
        rows = tuple(replies(d).items())
        self.assertTrue(rows)
        for point, allowed in (("E5", True), ("G8", True), ("G7", False)):
            cells = list(d.board.cells)
            cells[d.board.point(point)] = "O"
            invaded = replace(d, board=Board(d.board.size, "".join(cells)))
            fresh = tuple(replies(invaded).items())
            self.assertTrue(verify_replies(invaded, fresh))
            self.assertFalse(any(d.board.point(point) in {p, *options} for p, options in fresh))
            self.assertEqual(verify_replies(invaded, rows), allowed)

    def test_reject_wrong_turn_missing_target_duplicate_or_malformed_evidence(self):
        d = attack(SIX)
        rows = tuple(replies(d).items())
        for bad in (replace(d, to_play="X"), Diagram(d.board)):
            self.assertFalse(replies(bad))
            self.assertFalse(verify_replies(bad, rows))
        (y, choices), second = rows
        for malformed in (None, (), (y,), (y, list(choices)), (False, choices),
                          (y, choices | {y}), (y, choices | {-1}), (y, choices | {999}),
                          (y, choices | {True}), (y, choices | {0})):
            with self.subTest(row=malformed):
                self.assertFalse(verify_replies(d, (malformed, second)))

    def test_neither_phase_plays_a_move_or_requires_the_generator_to_verify(self):
        d = attack(SIX)
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            rows = tuple(replies(d).items())
            with patch("go_safe_reply.replies", side_effect=AssertionError("Unexpected solve")), \
                 patch("go_safe_reply._responses", side_effect=AssertionError("Unexpected generation")):
                self.assertTrue(verify_replies(d, rows))


if __name__ == "__main__":
    unittest.main()
