"""Wall pairings with a single small residual eye."""

import unittest
from itertools import combinations
from random import Random
from unittest.mock import patch

from go_algebra import Board, Diagram, adjacency, certify_life, permutation, target_chain
from go_enclosure import Enclosure, enclosure, reachable, small, sweep_points
from go_pairing import pair_candidates as complete_candidates
from go_partial_pairing import assign, pair_candidates, verify_pairs


TWO_GATES = """
    OOOOOOOOOX
    O.O.OOO.XX
    OOOOOOX.XX
    OOOOOOX.XX
    OOOO.XXXXX
    OOO..XXXXX
    OOO.XXXXXX
    OXXXXXXXXX
    ..XXXXXXXX
    XXXXXXXXXX
"""


def enclosed(diagram):
    area = reachable(diagram.board, target_chain(diagram))
    wall, _ = certify_life(diagram.board, diagram.to_play, exclude=area)
    return enclosure(diagram, wall)


def additional_by_hall(board, required, ports):
    """Independently check all Hall inequalities and all allowable omissions."""
    def covers(points):
        if 2 * len(points) > len(ports):
            return False
        return all(
            len(board.boundary(frozenset(group)) & ports) >= 2 * size
            for size in range(1, len(points) + 1)
            for group in combinations(points, size)
        )

    if small(board, required) or covers(required):
        return False
    return any(
        small(board, frozenset(omitted)) and covers(required - set(omitted))
        for size in (1, 2) for omitted in combinations(required, size)
    )


class PartialPairing(unittest.TestCase):
    def test_nine_points_one_opening_and_an_adjacent_pair_left_over(self):
        original = Board.parse(TWO_GATES)
        for color in "XO":
            cells = original.cells
            if color == "X":
                cells = cells.translate(str.maketrans("XO", "OX"))
            board = Board(10, cells)
            diagram = Diagram(board, board.component(board.point("K1")), color)
            for symmetry in range(8):
                with self.subTest(color=color, symmetry=symmetry):
                    mapping = permutation(10, symmetry)
                    move, point, a, b = [mapping[board.point(c)] for c in ("A2", "E5", "D5", "E6")]
                    d = diagram.transformed(symmetry)
                    zone = enclosed(d)
                    self.assertEqual(len(zone.area), 9)
                    self.assertFalse(sweep_points(d.board, zone))
                    self.assertFalse(complete_candidates(d.board, zone.inside, zone.ports))
                    self.assertEqual(pair_candidates(d.board, zone.inside, zone.ports), {move})
                    self.assertFalse(assign(d.board, zone, None))
                    proof = assign(d.board, zone, move)
                    self.assertEqual(proof, ((point, frozenset({a, b})),))
                    self.assertTrue(verify_pairs(d.board, zone, move, proof))
                    self.assertFalse(verify_pairs(d.board, zone, None, proof))

    def test_defender_first_can_leave_a_singleton(self):
        board = Board.parse(TWO_GATES.replace("OXXXXXXXXX", "O.XXXXXXXX")
                            .replace("OOOOOOX.XX\n    OOOO.XXXXX", "OOOOOOXXXX\n    OOOO.XXXXX"))
        zone = enclosed(Diagram(board, board.component(board.point("K1")), "O"))
        proof = assign(board, zone, None)
        self.assertEqual(zone.inside - set(dict(proof)), {board.point("H8")})
        self.assertTrue(verify_pairs(board, zone, None, proof))

    def test_missing_copies_can_require_omitting_a_different_point(self):
        # Corners 2 and 6 each lack one port under the initial matching.
        # Both can be repaired only by omitting corner 0 and freeing 1,3.
        board = Board(3, "." * 9)
        zone = Enclosure(frozenset({0, 1, 2, 3, 5, 6, 7}), frozenset({1, 3, 5, 7}))
        proof = assign(board, zone, None)
        self.assertEqual(dict(proof), {2: {1, 5}, 6: {3, 7}})
        with (
            patch("go_partial_pairing._maximum", side_effect=AssertionError("Unexpected matching")),
            patch("go_partial_pairing._residual", side_effect=AssertionError("Unexpected selection")),
            patch("go_partial_pairing.covering_pairs", side_effect=AssertionError("Unexpected assignment")),
        ):
            self.assertTrue(verify_pairs(board, zone, None, proof))
            for invalid in (
                (), proof[:1], proof + proof[:1],
                ((0, frozenset({1, 3})), proof[0]),
                ((2, frozenset({1, 3})), (6, frozenset({5, 7}))),
            ):
                self.assertFalse(verify_pairs(board, zone, None, invalid))

    def test_small_static_grids_against_hall_inequalities(self):
        rng = Random(2047)
        board = Board(4, "." * 16)
        for _ in range(400):
            roles = rng.choices(".RP", weights=(1, 2, 4), k=16)
            required = frozenset(p for p, role in enumerate(roles) if role == "R")
            ports = frozenset(p for p, role in enumerate(roles) if role == "P")
            zone = Enclosure(required | ports, ports)
            expected = {
                p for p in ports
                if additional_by_hall(board, required.difference(adjacency(4)[p]), ports - {p})
            }
            self.assertEqual(pair_candidates(board, required, ports), expected, roles)
            self.assertEqual(bool(assign(board, zone, None)), additional_by_hall(board, required, ports))
            for p in expected:
                self.assertTrue(verify_pairs(board, zone, p, assign(board, zone, p)))

    def test_large_grid_multiple_unrelated_defects_fail_without_play(self):
        board = Board(25, "." * 625)
        inside = frozenset(p for p in range(625) if p % 25 % 3 == 1)
        ports = frozenset(range(625)) - inside
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            # Port 2 already gives a complete pairing when only 0 is missing.
            self.assertEqual(pair_candidates(board, inside, ports - {0}), ports - {0, 2})
            self.assertFalse(pair_candidates(board, inside, ports - {0, 50, 100, 150}))


if __name__ == "__main__":
    unittest.main()
