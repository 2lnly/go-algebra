"""Structural checks of a two-bridge connection without playing any reply."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from go_algebra import Board, Diagram, certify_life, permutation, play_once
from go_miai import bridges, connection_candidates


def problem(row4=".......", row3=".....X.", target="F3"):
    rows = ["XXXXX..", "X.X.X..", "XXXXX..", row4, row3, ".......", "......."]
    board = Board.parse("\n".join(rows))
    return Diagram(board, board.component(board.point(target)))


class TwoBridges(unittest.TestCase):
    def test_symmetry_and_color_swaps_preserve_both_connections(self):
        base = problem()
        for color in "XO":
            cells = base.board.cells if color == "X" else base.board.cells.replace("X", "O")
            for symmetry in range(8):
                with self.subTest(color=color, symmetry=symmetry):
                    diagram = replace(base, board=Board(7, cells), to_play=color).transformed(symmetry)
                    mapping = permutation(7, symmetry)
                    move = mapping[base.board.point("F4")]
                    support, _ = certify_life(diagram.board, color)
                    expected = {mapping[base.board.point(p)] for p in ("E4", "F5")}
                    self.assertEqual(connection_candidates(diagram, support), {move})
                    after = play_once(diagram, move)
                    self.assertNotIn(after.component(move), certify_life(after, color)[0].chains)
                    self.assertEqual(bridges(diagram, move, after, support), expected)

    def test_one_bridge_can_already_be_a_target_liberty(self):
        diagram = problem(row3="....XX.")
        board = diagram.board
        move = board.point("F4")
        support, _ = certify_life(board, "X")
        result = bridges(diagram, move, play_once(diagram, move), support)
        self.assertEqual({board.coord(p) for p in result}, {"E4", "F5"})

    def test_opponent_stone_blocks_a_bridge_unless_captured(self):
        for diagram, expected in (
            (problem(row4="....O.."), set()),
            (problem(row4="...XO..", row3="....XX."), {"E4", "F5", "D3"}),
        ):
            board = diagram.board
            move = board.point("F4")
            support, _ = certify_life(board, "X")
            result = bridges(diagram, move, play_once(diagram, move), support)
            self.assertEqual({board.coord(p) for p in result}, expected)

    def test_ko_history_and_forged_result(self):
        diagram = problem()
        board = diagram.board
        support, _ = certify_life(board, "X")
        move = board.point("F4")
        after = play_once(diagram, move)
        self.assertFalse(bridges(diagram, move, board, support))
        self.assertFalse(bridges(replace(diagram, ko=move), move, after, support))
        repeated = replace(diagram, forbidden=frozenset({after.cells}))
        self.assertFalse(bridges(repeated, move, after, support))
        for color, expected in (("X", 0), ("O", 2)):
            cells = list(board.cells)
            cells[board.point("F5")] = color
            restricted = replace(diagram, forbidden=frozenset({"".join(cells)}))
            self.assertEqual(len(bridges(restricted, move, after, support)), expected)

    def test_history_filters_only_the_unsafe_bridge(self):
        diagram = problem(row4="...XO..", row3="....XX.")
        board = diagram.board
        cells = list(board.cells)
        cells[board.point("D3")] = "X"
        restricted = replace(diagram, forbidden=frozenset({"".join(cells)}))
        move = board.point("F4")
        support, _ = certify_life(board, "X")
        result = bridges(restricted, move, play_once(restricted, move), support)
        self.assertEqual({board.coord(p) for p in result}, {"E4", "F5"})

    def test_must_have_independent_verified_support_and_defenders_turn(self):
        diagram = problem()
        board = diagram.board
        support, _ = certify_life(board, "X")
        move = board.point("F4")
        after = play_once(diagram, move)
        for bad in (None, replace(support, color="O"), replace(support, regions=support.regions[:1])):
            self.assertFalse(bridges(diagram, move, after, bad))
        self.assertFalse(connection_candidates(replace(diagram, to_play="O"), support))
        self.assertFalse(connection_candidates(replace(diagram, target=support.chains[0]), support))
        self.assertFalse(connection_candidates(replace(diagram, target=frozenset()), support))

    def test_direct_connection_and_redundant_extension_are_excluded(self):
        diagram = problem(row4=".....X.", row3=".......", target="F4")
        board = diagram.board
        support, _ = certify_life(board, "X")
        for coordinate in ("F5", "F3"):
            move = board.point(coordinate)
            self.assertFalse(bridges(diagram, move, play_once(diagram, move), support))

    def test_no_follow_up_move_is_attempted(self):
        diagram = problem()
        move = diagram.board.point("F4")
        after = play_once(diagram, move)
        support, _ = certify_life(diagram.board, "X")
        with patch("go_algebra.play_once", wraps=play_once) as play:
            self.assertIn(move, connection_candidates(diagram, support))
            play.assert_not_called()
            self.assertTrue(bridges(diagram, move, after, support))
            play.assert_called_once_with(diagram, move)


if __name__ == "__main__":
    unittest.main()
