"""Integration checks for advancing a living wall beyond the target's liberties."""

import unittest
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from go_algebra import Board, Diagram, move_report, play_once
from go_formats import verify_bundle


def puzzle(name, target, turn="O"):
    path = Path(__file__).with_name("examples") / f"{name}.txt"
    board = Board.parse(path.read_text(encoding="utf-8"))
    return Diagram(board, board.component(board.point(target)), turn)


class WallSweep(unittest.TestCase):
    def checked(self, diagram, status):
        report = move_report(diagram)
        self.assertEqual(report["status"], status)
        with patch("go_algebra.find_moves", side_effect=AssertionError("Unexpected solve")):
            self.assertTrue(verify_bundle(report, expected=diagram)["valid"])
        return report

    def test_enclosure_reaches_beyond_the_two_starting_liberties(self):
        attack = puzzle("sweep", "B6")
        board = attack.board
        area = set("E8 F8 B7 C7 D7 E7 F7 G7 H7 C6 D6 E6 F6 G6 H6".split())
        ports = area - {"E7", "F7"}
        liberties = board.empty_in(board.boundary(attack.target))
        self.assertEqual({board.coord(p) for p in liberties}, {"B7", "C6"})
        report = self.checked(attack, "PROVEN_KILL_MOVE")
        self.assertCountEqual([move["move"] for move in report["moves"]], ports)
        for move in report["moves"]:
            self.assertEqual(move["rule"], "sweep-wall")
            self.assertCountEqual(move["eyespace"], area)
            self.assertEqual(move["support_certificate_before_move"]["color"], "O")

        defense = self.checked(replace(attack, to_play="X"), "FORCED_CAPTURE")
        self.assertEqual(defense["moves"], [])
        proof = defense["capture_certificate"]
        self.assertEqual(proof["rule"], "swept-wall")
        self.assertCountEqual(proof["area"], area)
        self.assertEqual(proof["support"]["color"], "O")

    def test_only_the_gate_prevents_two_separate_eyes(self):
        attack = puzzle("sweep_gate", "C7")
        kill, = self.checked(attack, "PROVEN_KILL_MOVE")["moves"]
        self.assertEqual((kill["move"], kill["rule"]), ("E6", "sweep-wall"))
        defense = self.checked(replace(attack, to_play="X"), "PROVEN_LIVE_MOVE")
        self.assertIsNone(defense["capture_certificate"])
        self.assertEqual([m["move"] for m in defense["moves"]], ["E6"])
        self.checked(replace(attack, ko=attack.board.point("E6")), "UNRESOLVED")
        # A winning opening with a valid wall cannot prove death on the other turn.
        defense.update(status="FORCED_CAPTURE", moves=[], capture_certificate={
            "rule": "swept-wall", "area": kill["eyespace"],
            "support": kill["support_certificate_before_move"],
        })
        with self.assertRaises(ValueError):
            verify_bundle(defense, expected=replace(attack, to_play="X"))

    def test_wall_on_an_open_edge_at_full_board_width(self):
        size = 19
        rows = ["...XX" + "." * (size - 5), "O" * size, "O.O." + "O" * (size - 4),
                "O" * size] + ["." * size] * (size - 4)
        board = Board.parse("\n".join(rows))
        attack = Diagram(board, board.component(board.point("D19")), "O")
        report = self.checked(attack, "PROVEN_KILL_MOVE")
        expected = {board.coord(p) for p in range(size) if p not in attack.target}
        self.assertCountEqual([move["move"] for move in report["moves"]], expected)
        self.assertEqual({move["rule"] for move in report["moves"]}, {"sweep-wall"})

    def test_three_interior_points_or_a_capturable_invader_allow_life(self):
        for middle in ("O.X...X.O", "O.XO..X.O"):
            with self.subTest(middle=middle):
                board = Board.parse("\n".join((
                    "OOOOOOOOO", "O.......O", "O.XXXXX.O", middle, "O.XXXXX.O",
                    "O.......O", "OOOOOOOOO", "O.O.OOOOO", "OOOOOOOOO",
                )))
                defense = Diagram(board, board.component(board.point("C7")))
                save = self.checked(defense, "PROVEN_LIVE_MOVE")
                self.assertEqual([move["move"] for move in save["moves"]], ["E6"])
                self.checked(replace(defense, to_play="O"), "UNRESOLVED")

    def test_history_guard_extends_to_distant_points_for_either_turn(self):
        base = puzzle("sweep", "B6")
        for point in ("H7", "E7"):
            past = list(base.board.cells)
            past[base.board.point(point)] = "O"
            for turn in "XO":
                with self.subTest(point=point, turn=turn):
                    d = replace(base, to_play=turn, forbidden=frozenset({"".join(past)}))
                    self.checked(d, "UNRESOLVED")

    def test_forged_sweep_and_defender_first_proofs(self):
        base = puzzle("sweep_gate", "C7")
        report = move_report(base)
        for field, value in (("move", "B8"), ("eyespace", ["E6"]),
                             ("support_certificate_before_move", None)):
            forged = deepcopy(report)
            forged["moves"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_bundle(forged, expected=base)

        defense = puzzle("sweep", "B6", "X")
        report = move_report(defense)
        for field, value in (("area", ["B7", "C6"]), ("support", None)):
            forged = deepcopy(report)
            forged["capture_certificate"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_bundle(forged, expected=defense)

    def test_anchor_first_makes_the_inner_wall_independently_alive(self):
        base = puzzle("inner_wall", "A11")
        with patch("go_algebra.play_once", wraps=play_once) as play:
            report = self.checked(base, "PROVEN_KILL_MOVE")
        self.assertTrue(play.called)
        for call in play.call_args_list:
            self.assertEqual(call.args[0], base)
        move, = report["moves"]
        self.assertEqual((move["move"], move["rule"]), ("F6", "anchor-wall"))
        self.assertEqual(move["life_certificate_after_move"]["color"], "O")
        self.assertIsNone(move["support_certificate_before_move"])
        points = base.board.empty_in(base.board.boundary(base.target))
        self.assertEqual(len(points), 28)
        self.assertCountEqual(move["eyespace"], [base.board.coord(p) for p in points])
        blocked = self.checked(replace(base, ko=base.board.point("F6")), "PROVEN_KILL_MOVE")
        self.assertEqual({m["rule"] for m in blocked["moves"]}, {"private-eye"})
        self.assertNotIn("F6", {m["move"] for m in blocked["moves"]})
        self.assertEqual(len(blocked["moves"]), 30)

    def test_anchor_requires_both_new_life_and_complete_capture_area(self):
        base = puzzle("inner_wall", "A11")
        report = move_report(base)
        for field, value in (("life_certificate_after_move", None), ("move", "E6"),
                             ("eyespace", ["E6", "G6"])):
            forged = deepcopy(report)
            forged["moves"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_bundle(forged, expected=base)

    def test_anchor_checks_the_opening_and_future_sweep_for_repetition(self):
        base = puzzle("inner_wall", "A11")
        # F6 repeats the opening itself. B6 lies in the later sweep, while
        # E6 is in a supporting eye and will stay outside the sweep.
        for point, status in (("F6", "UNRESOLVED"), ("B6", "UNRESOLVED"),
                              ("E6", "PROVEN_KILL_MOVE")):
            past = list(base.board.cells)
            past[base.board.point(point)] = "O"
            with self.subTest(point=point):
                self.checked(replace(base, forbidden=frozenset({"".join(past)})), status)


if __name__ == "__main__":
    unittest.main()
