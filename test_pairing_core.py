"""Cross-check disjoint wall extensions by Hall's condition on static grids."""

import unittest
from itertools import combinations, product

from go_algebra import Board, adjacency, permutation
from go_pairing import covering_pairs, pair_candidates


def hall(board, required, ports):
    """For every k interior points, their union must touch at least 2k ports."""
    if 2 * len(required) > len(ports):
        return False
    return all(
        len(board.boundary(frozenset(points)) & ports) >= 2 * size
        for size in range(1, len(required) + 1)
        for points in combinations(required, size)
    )


class PortPairing(unittest.TestCase):
    def check_pairs(self, board, required, ports, pairs):
        self.assertEqual(set(pairs), required)
        used = set()
        for point, (a, b) in pairs.items():
            self.assertLess(a, b)
            self.assertTrue({a, b} <= ports.intersection(adjacency(board.size)[point]))
            self.assertFalse(used & {a, b})
            used.update((a, b))

    def test_empty_requirement_needs_no_ports(self):
        board = Board(2, "." * 4)
        ports = frozenset({0, 2})
        self.assertEqual(covering_pairs(board, frozenset(), ports), {})
        self.assertEqual(pair_candidates(board, frozenset(), ports), ports)
        self.assertIsNone(covering_pairs(board, ports, frozenset()))
        self.assertEqual(pair_candidates(board, ports, frozenset()), frozenset())

    def test_reassign_a_port_taken_by_an_earlier_pair(self):
        board = Board(4, "." * 16)
        required = frozenset({1, 3})
        ports = frozenset({0, 2, 5, 7})
        # B4 could take A4 and C4, but D4 needs C4.
        self.assertEqual(covering_pairs(board, required, ports), {1: (0, 5), 3: (2, 7)})
        self.assertEqual(pair_candidates(board, required, ports), ports)

    def test_local_pairs_can_fail_global_disjointness(self):
        board = Board(5, "." * 25)
        required = frozenset({0, 2})
        ports = frozenset({1, 5, 7, 23})
        self.assertIsNone(covering_pairs(board, required, ports))
        self.assertEqual(pair_candidates(board, required, ports), {1, 5, 7})
        # One play at B5 covers both points even if neither can get a pair.
        self.assertEqual(pair_candidates(board, required, frozenset({1, 23})), {1})

    def test_disjoint_pairs_on_a_staircase_in_all_orientations(self):
        board = Board.parse("""
            OOOOOOOOOX
            O.O.OOO.XX
            OOOOOO..XX
            OOOOOOXXXX
            OOOO.XXXXX
            OOO..XXXXX
            OOOXXXXXXX
            O.XXXXXXXX
            ..XXXXXXXX
            XXXXXXXXXX
        """)
        expected = {"H8": ("G8", "H9"), "E5": ("D5", "E6"), "B2": ("A2", "B3")}
        for symmetry in range(8):
            mapping = permutation(board.size, symmetry)
            wanted = {
                mapping[board.point(point)]: tuple(sorted(mapping[board.point(p)] for p in pair))
                for point, pair in expected.items()
            }
            required = frozenset(wanted)
            ports = frozenset(p for pair in wanted.values() for p in pair)
            self.assertEqual(covering_pairs(board, required, ports), wanted)
            self.assertEqual(pair_candidates(board, required, ports), ports)

    def test_maximum_board_size(self):
        board = Board(25, "." * 625)
        required = frozenset(p for p in range(625) if p % 25 % 3 == 1)
        ports = frozenset(range(625)) - required
        self.check_pairs(board, required, ports, covering_pairs(board, required, ports))
        self.assertEqual(pair_candidates(board, required, ports), ports)
        self.assertIsNone(covering_pairs(board, required, ports - {0}))
        self.assertEqual(pair_candidates(board, required, ports - {0}), {2})

    def test_all_three_by_three_partitions_against_hall(self):
        board = Board(3, "." * 9)
        for roles in product(".RP", repeat=9):
            required = frozenset(p for p, role in enumerate(roles) if role == "R")
            ports = frozenset(p for p, role in enumerate(roles) if role == "P")
            pairs = covering_pairs(board, required, ports)
            self.assertEqual(pairs is not None, hall(board, required, ports), roles)
            if pairs is not None:
                self.check_pairs(board, required, ports, pairs)
            expected = {
                p for p in ports
                if hall(board, required - board.boundary(frozenset({p})), ports - {p})
            }
            self.assertEqual(pair_candidates(board, required, ports), expected, roles)


if __name__ == "__main__":
    unittest.main()
