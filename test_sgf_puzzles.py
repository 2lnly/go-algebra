"""Multi-node puzzle setup, explicit replay, and unambiguous target marks."""

import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from go_algebra import Board, move_report
from go_formats import export_sgf, load_position, load_sgf


EXAMPLES = Path(__file__).parent / "examples"


class PuzzleSetup(unittest.TestCase):
    def test_default_stays_at_root_and_setup_ignores_solution_moves(self):
        path = EXAMPLES / "marked_setup.sgf"
        self.assertEqual(load_position(path).diagram.board.cells, "." * 49)
        with patch("go_formats.play_once", side_effect=AssertionError("Played a recorded move")):
            loaded = load_position(path, node="setup")
        self.assertEqual(loaded.diagram.board, Board.parse((EXAMPLES / "sealed_three.txt").read_text()))
        self.assertEqual(loaded.diagram.to_play, "O")
        self.assertFalse(loaded.diagram.forbidden)
        self.assertFalse(loaded.diagram.target)
        self.assertFalse(loaded.warnings)
        diagram = replace(loaded.diagram, target=loaded.suggested_target)
        self.assertEqual([m["move"] for m in move_report(diagram)["moves"]], ["C6"])

    def test_setup_never_infers_turn_from_solution(self):
        # A pass counts as a move. The invalid solution child must stay unread.
        loaded = load_sgf("(;SZ[3];AB[aa];W[];B[aa])", node="setup")
        self.assertEqual(loaded.diagram.to_play, "X")
        self.assertFalse(loaded.diagram.forbidden)
        with self.assertRaisesRegex(ValueError, "root already contains a move"):
            load_sgf("(;SZ[3]B[bb])", node="setup")

    def test_setup_variation_choices_stop_before_solution_forks(self):
        source = "(;SZ[3](;AB[aa]TR[aa])(;AW[cc]TR[cc](;B[bb])(;B[aa])))"
        first = load_sgf(source, node="setup")
        second = load_sgf(source, node="setup", variation=(1,))
        self.assertEqual(first.suggested_target, {0})
        self.assertEqual(second.suggested_target, {8})
        self.assertEqual(second.diagram.board.cells, "........O")
        self.assertFalse(second.warnings)
        with self.assertRaisesRegex(ValueError, "beyond"):
            load_sgf(source, node="setup", variation=(1, 1))

    def test_handicap_and_rule_metadata_can_follow_the_root(self):
        source = "(;SZ[5];HA[2]RU[Japanese]AB[aa][ee];W[cc])"
        result = load_sgf(source, node="setup")
        self.assertEqual(result.diagram.to_play, "O")
        self.assertIn("rules label", result.warnings[0])
        self.assertEqual(load_sgf(source, node="last").diagram.to_play, "X")
        override = load_sgf("(;SZ[5]PL[B];HA[2]AB[aa][ee])", node="setup")
        self.assertEqual(override.diagram.to_play, "X")
        for record in ("(;SZ[5]HA[2];HA[2])", "(;SZ[5];B[aa];HA[2])"):
            with self.subTest(record=record), self.assertRaisesRegex(ValueError, "handicap"):
                load_sgf(record, node="last")

    def test_setup_edits_overwrite_across_nodes_but_never_share_a_point_in_one_node(self):
        source = "(;SZ[3];AB[aa:ab];AW[aa]AE[ab])"
        self.assertEqual(load_sgf(source, node=1).diagram.board.cells, "X..X.....")
        self.assertEqual(load_sgf(source, node="last").diagram.board.cells, "O........")
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            load_sgf("(;SZ[3];AB[aa:ab]AE[aa])", node="setup")

    def test_only_final_setup_or_replayed_position_must_be_legal(self):
        text = "(;SZ[3];AB[aa:cc];AE[bb])"
        with self.assertRaisesRegex(ValueError, "zero liberties"):
            load_sgf(text, node=1)
        self.assertEqual(load_sgf(text, node="setup").diagram.board.cells, "XXXX.XXXX")
        with self.assertRaisesRegex(ValueError, "zero liberties"):
            load_sgf("(;SZ[3];AB[aa:cc];B[])", node="last")

    def test_setup_is_not_history_and_play_preserves_ko(self):
        text = "(;SZ[5];AB[cb][bc][cd];AW[db][cc][ec][dd];B[dc])"
        setup = load_sgf(text, node="setup").diagram
        final = load_sgf(text, node="last").diagram
        self.assertEqual(final.forbidden, {setup.board.cells})
        self.assertEqual(final.ko, final.board.point("C3"))
        for move in ("B[]", "B[bb]"):
            with self.subTest(move=move), self.assertRaisesRegex(ValueError, "after play began"):
                load_sgf(f"(;SZ[3];AB[aa];{move};AE[aa])", node="last")


class TriangleTargets(unittest.TestCase):
    def test_marks_expand_to_one_chain_and_survive_export(self):
        loaded = load_sgf("(;SZ[4]AB[aa:ca][ab]TR[aa:ba])")
        self.assertEqual(loaded.suggested_target, {0, 1, 2, 4})
        diagram = replace(loaded.diagram, target=loaded.suggested_target)
        exported = export_sgf(diagram, move_report(diagram))
        self.assertEqual(load_sgf(exported).suggested_target, diagram.target)

    def test_ambiguous_or_empty_marks_never_choose_a_chain(self):
        for marks in ("", "TR[aa][ac]", "TR[ab]", "TR[aa][ab]", "TR[aa][ba]"):
            with self.subTest(marks=marks):
                result = load_sgf(f"(;SZ[3]AB[aa][ac]AW[ba]{marks})")
                self.assertFalse(result.suggested_target)
        invalid = load_sgf("(;SZ[3]AB[aa]TR[dd])")
        self.assertFalse(invalid.suggested_target)
        self.assertIn("triangle", invalid.warnings[0])

    def test_marks_do_not_leak_across_board_edits_or_replayed_moves(self):
        source = "(;SZ[3]AB[aa]TR[aa];AW[cc];PL[B];B[bb])"
        self.assertFalse(load_sgf(source, node="setup").suggested_target)
        self.assertFalse(load_sgf(source, node="last").suggested_target)
        replaced = load_sgf("(;SZ[3]AB[aa][cc]TR[aa];TR[cc];C[Black to live])", node="setup")
        self.assertEqual(replaced.suggested_target, {8})


if __name__ == "__main__":
    unittest.main()
