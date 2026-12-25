"""Two-way eye splits, checked without generating an opponent play."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from go_algebra import Board, Diagram, certify_life, permutation, play_once
from go_eye_miai import split_candidates, splits


def problem(rows="XXXXXXX X....XX X.XXXXX O...OOO OOOOOOO O.O.OOO OOOOOOO"):
    board = Board.parse(rows.replace(" ", "\n"))
    return Diagram(board, board.component(0))


def history(diagram, point, color):
    cells = list(diagram.board.cells)
    cells[diagram.board.point(point)] = color
    return replace(diagram, forbidden=frozenset({"".join(cells)}))


class EyeSplits(unittest.TestCase):
    def test_sealing_a_path_creates_two_cuts_but_no_pass_life(self):
        base = problem()
        for color in "XO":
            cells = base.board.cells
            if color == "O":
                cells = cells.translate(str.maketrans("XO", "OX"))
            for symmetry in range(8):
                with self.subTest(color=color, symmetry=symmetry):
                    diagram = replace(base, board=Board(7, cells), to_play=color).transformed(symmetry)
                    mapping = permutation(7, symmetry)
                    move = mapping[base.board.point("B5")]
                    expected = {mapping[base.board.point(p)] for p in ("C6", "D6")}
                    self.assertEqual(split_candidates(diagram), {move})
                    after = play_once(diagram, move)
                    self.assertNotIn(after.component(move), certify_life(after, color)[0].chains)
                    self.assertEqual(splits(diagram, move, after), expected)

    def test_capturing_a_chain_can_create_the_entire_eye(self):
        diagram = problem("XXXXXXX XOOOOXX X.XXXXX O...OOO OOOOOOO O.O.OOO OOOOOOO")
        board = diagram.board
        move = board.point("B5")
        self.assertEqual(split_candidates(diagram), {move})
        cuts = splits(diagram, move, play_once(diagram, move))
        self.assertEqual({board.coord(p) for p in cuts}, {"C6", "D6"})

    def test_joining_a_second_chain_turns_a_ring_into_a_path(self):
        diagram = problem("XXXXX X...X X.X.X X...X XXXXX")
        board = diagram.board
        self.assertEqual({board.coord(p) for p in split_candidates(diagram)}, {"B3", "C4", "C2", "D3"})
        move = board.point("C4")
        cuts = splits(diagram, move, play_once(diagram, move))
        self.assertEqual({board.coord(p) for p in cuts}, {"B3", "B2", "C2", "D2", "D3"})

    def test_reject_incomplete_or_unrelated_eyes(self):
        cases = [
            ("one cut", "XXXXXXX X...XXX X.XXXXX O...OOO OOOOOOO O.O.OOO OOOOOOO", "B5"),
            ("invader", "XXXXXXX X...OXX X.XXXXX O...OOO OOOOOOO O.O.OOO OOOOOOO", "B5"),
            ("loose wall", "XXXXXOO X....XO X.XXXOO O...OOO OOOOOOO O.O.OOO OOOOOOO", "B5"),
            ("uncovered center", "XXXXXXX XXX.XXX X....XX X.X.XXX O..OOOO OOOOOOO O.O.OOO", "B4"),
            ("unrelated play", "XXXXXXX X....XX XXXXXXX O...OOO OOOOOOO O.O.OOO OOOOOOO", "C4"),
            ("one cut per eye", "XXXXXXX X...XXX XXX.XXX XXX...X XXXXXXX OOOOOOO O.O.OOO", "D5"),
        ]
        for reason, rows, coordinate in cases:
            with self.subTest(reason=reason):
                diagram = problem(rows)
                move = diagram.board.point(coordinate)
                self.assertNotIn(move, split_candidates(diagram))
                self.assertFalse(splits(diagram, move, play_once(diagram, move)))

    def test_history_marks_only_cuts_previously_held_by_the_defender(self):
        diagram = problem()
        move = diagram.board.point("B5")
        after = play_once(diagram, move)
        unsafe = history(diagram, "C6", "X")
        self.assertFalse(split_candidates(unsafe))
        self.assertFalse(splits(unsafe, move, after))
        for allowed in (history(diagram, "C6", "O"), history(diagram, "E6", "X")):
            self.assertEqual(len(splits(allowed, move, after)), 2)
        larger = problem("XXXXXXX X.....X X.XXXXX O...OOO OOOOOOO O.O.OOO OOOOOOO")
        restricted = history(larger, "D6", "X")
        self.assertIn(move, split_candidates(restricted))
        cuts = splits(restricted, move, play_once(restricted, move))
        self.assertEqual({larger.board.coord(p) for p in cuts}, {"C6", "E6"})

    def test_verify_input_board_turn_ko_and_history(self):
        diagram = problem()
        move = diagram.board.point("B5")
        after = play_once(diagram, move)
        self.assertFalse(splits(diagram, move, diagram.board))
        self.assertFalse(splits(diagram, float(move), after))
        for invalid in (
            replace(diagram, target=frozenset()),
            replace(diagram, to_play="O"),
            replace(diagram, ko=move),
        ):
            self.assertFalse(split_candidates(invalid))
            self.assertFalse(splits(invalid, move, after))
        repeated = replace(diagram, forbidden=frozenset({after.cells}))
        self.assertFalse(splits(repeated, move, after))

    def test_candidate_generation_is_static_and_only_the_extension_is_verified(self):
        diagram = problem()
        move = diagram.board.point("B5")
        after = play_once(diagram, move)
        with patch("go_algebra.play_once", wraps=play_once) as play:
            self.assertEqual(split_candidates(diagram), {move})
            play.assert_not_called()
            self.assertTrue(splits(diagram, move, after))
            play.assert_called_once_with(diagram, move)


if __name__ == "__main__":
    unittest.main()
