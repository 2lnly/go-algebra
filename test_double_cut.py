"""Static separator certificates in large eye spaces."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from go_algebra import Board, Diagram, permutation, target_chain
from go_double_cut import double_cuts


COMPACT = "XXXXXXX XX..XXX X.....X XX..XXX XXXXXXX XXXXXXX XXXXXXX"
LONG = "XXXXXXXX XX..XXXX XX..XXXX X......X XX..XXXX XX..XXXX XXXXXXXX XXXXXXXX"
LARGE = "XXXXXXXXX XX.XXX.XX XX.XXX.XX XX.....XX XX.....XX XX.....XX XXXX.XXXX XXXX.XXXX XXXXXXXXX"


def defend(rows=LARGE):
    board = Board.parse(rows.replace(" ", "\n"))
    return Diagram(board, board.component(0))


def responses(diagram, coordinate):
    board = diagram.board
    return {board.coord(p) for p in double_cuts(diagram).get(board.point(coordinate), ())}


class DoubleCut(unittest.TestCase):
    def test_small_and_large_eyes_can_gain_liberties_from_either_stone(self):
        for rows, area in ((COMPACT, 9), (LONG, 14)):
            with self.subTest(area=area):
                diagram = defend(rows)
                board = diagram.board
                self.assertEqual(len(board.regions("X")[0]), area)
                # D5 can only join the target through the proposed E5.
                self.assertNotIn(board.point("D5"), target_chain(diagram).liberties)
                self.assertEqual(responses(diagram, "E5"), {"B5", "C4", "C6", "D5"})
        self.assertEqual(responses(defend(COMPACT), "C6"), {"C5", "E5"})

    def test_protected_ends_ignore_an_uncovered_center_in_every_orientation(self):
        base = defend()
        self.assertEqual(len(base.board.regions("X")[0]), 21)
        for color in "XO":
            cells = base.board.cells
            if color == "O":
                cells = cells.translate(str.maketrans("XO", "OX"))
            for symmetry in range(8):
                with self.subTest(color=color, symmetry=symmetry):
                    diagram = replace(base, board=Board(9, cells), to_play=color).transformed(symmetry)
                    mapping = permutation(9, symmetry)
                    x = mapping[base.board.point("C7")]
                    expected = {mapping[base.board.point(p)] for p in ("G6", "G7", "E3")}
                    self.assertEqual(double_cuts(diagram)[x], expected)

    def test_occupied_pocket_and_occupied_gate_are_distinct(self):
        base = defend()
        all_three = {"G6", "G7", "E3"}
        for coordinate, expected in (("E5", all_three), ("G8", all_three),
                                     ("G6", {"G7", "E3"}), ("C7", set())):
            cells = list(base.board.cells)
            cells[base.board.point(coordinate)] = "O"
            diagram = replace(base, board=Board(9, "".join(cells)))
            self.assertEqual(responses(diagram, "C7"), expected)

    def test_history_excludes_only_previously_friendly_responses(self):
        base = defend()
        for color, points, expected in (
            ("O", ["G6", "G7"], {"G6", "G7", "E3"}),
            ("X", ["G6"], {"G7", "E3"}),
            ("X", ["G6", "G7"], set()),
        ):
            past = list(base.board.cells)
            for point in points:
                past[base.board.point(point)] = color
            diagram = replace(base, forbidden=frozenset({"".join(past)}))
            self.assertEqual(responses(diagram, "C7"), expected)

    def test_require_a_friendly_target_and_an_available_opening(self):
        base = defend()
        self.assertFalse(double_cuts(replace(base, target=frozenset())))
        self.assertFalse(double_cuts(replace(base, to_play="O")))
        self.assertFalse(responses(replace(base, ko=base.board.point("C7")), "C7"))

    def test_an_uncovered_main_component_cannot_count_as_a_second_eye(self):
        # Two separators can isolate a corner but cannot cover the interior.
        edge = "X" * 25
        interior = "X" + "." * 23 + "X"
        diagram = defend(" ".join([edge] + [interior] * 23 + [edge]))
        self.assertFalse(double_cuts(diagram))

    def test_geometry_never_plays_a_move_and_cached_witnesses_are_immutable(self):
        diagram = replace(defend(COMPACT), forbidden=frozenset({"." * 49}))
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            answers = double_cuts(diagram)
            answers.clear()
            self.assertEqual(responses(diagram, "C6"), {"C5", "E5"})


if __name__ == "__main__":
    unittest.main()
