"""Coordinate checks for three sides with independent lower ends."""

import unittest
from itertools import product

from test_first_attack_geometry import boundary


HEIGHTS = range(6, 24)
LENGTHS = range(3, 24)
WIDTHS = range(4, 24)


def column(j, first, last):
    return {(i, j) for i in range(first, last + 1)}


def row(i, first, last):
    return {(i, j) for j in range(first, last + 1)}


def left_wall(h):
    return column(0, 1, h) | {(h + 1, 1), (h + 1, 2)}


def right_wall(d, k):
    return column(d + 1, 1, k) | {(k + 1, d - 1), (k + 1, d)}


class ThreeSidesGeometry(unittest.TestCase):
    def check_eye(self, chain, additions, pocket):
        """Use only the listed stones and prove all added points join them."""
        self.assertTrue(pocket)
        self.assertFalse(chain & additions)
        self.assertFalse((chain | additions) & pocket)
        self.assertLessEqual(boundary(pocket), chain | additions)
        self.assertLessEqual(pocket, boundary(chain | additions))
        remaining = additions
        frontier = chain
        while remaining:
            frontier = boundary(frontier) & remaining
            self.assertTrue(frontier)
            remaining = remaining - frontier

    def test_independent_lengths_and_every_short_prefix(self):
        for h, k, d in product(HEIGHTS, LENGTHS, WIDTHS):
            top = row(1, 3, d) | row(2, 3, d)
            left = column(1, 1, h) | column(2, 1, h)
            right = column(d - 1, 1, k) | column(d, 1, k)
            anchors = row(0, 1, d) | left_wall(h) | right_wall(d, k)
            self.assertFalse((top | left | right) & anchors)
            self.assertEqual(len(anchors), d + h + k + 4)
            self.assertEqual(len(top | left | right), 2 * (d + h + k) - 8)
            self.assertEqual(top & right, set(product((1, 2), (d - 1, d))))
            self.assertFalse(left & (top | right))
            for t in range(1, 5):
                unused = column(1, t + 2, h) | column(2, t + 2, h)
                self.assertTrue(unused)
                self.assertEqual(len(unused), 2 * (h - t - 1))
                self.assertLessEqual(unused, left)
                self.assertNotIn((2, 2), unused)
                self.assertFalse(unused & (top | right))

    def test_left_prefix_cuts_and_reserve_caps(self):
        for h in HEIGHTS:
            chain = left_wall(h) | {(0, 1), (0, 2)}
            for t in range(1, h + 1):
                first = column(2, 1, t) | {(t + 1, 1)}
                pocket = column(1, 1, t)
                self.check_eye(chain, first - chain, pocket)
                if t >= 5:
                    for start in (1, 2):
                        wall = chain | first | column(1, 1, start - 1)
                        self.assertGreaterEqual(t - start - 1, 2)
                        for cut in (start + 1, start + 2):
                            self.check_eye(wall, {(cut, 1)}, column(1, start, cut - 1))
                            self.check_eye(wall, {(cut, 1)}, column(1, cut + 1, t))
                    continue
                # All possible lengths of the second strip from the bottom,
                # including a single point with the first cap already in T.
                for end in range(t + 2, h + 1):
                    backing = column(2, end, h) | {(end - 1, 1)}
                    self.check_eye(chain | first, backing - first, column(1, end, h))

    def test_top_only_needs_the_opening_and_the_top_of_the_right_wall(self):
        for d in WIDTHS:
            chain = row(0, 1, d) | {(1, 2), (1, d + 1), (2, d + 1)}
            for end in range(3, d + 1):
                backing = row(2, end, d) | {(1, end - 1)}
                self.check_eye(chain, backing - chain, row(1, end, d))

    def test_right_prefixes_and_terminal_closures(self):
        for d, k in product(WIDTHS, LENGTHS):
            chain = right_wall(d, k) | row(0, 1, d) | {(1, 2)}
            edge = column(d, 1, k)
            backing = column(d - 1, 3, k)
            w, v, u = (1, d - 2), (1, d - 1), (1, d)
            W, V, U = (2, d - 2), (2, d - 1), (2, d)
            s = (3, d - 1)
            self.assertIn(s, backing)
            self.assertEqual(len({(k, d), u, v}), 3)
            self.assertLessEqual({(k, d), u, v}, boundary(chain))
            if k == 3:
                self.assertEqual(backing, {s})
                self.assertIn(s, boundary(right_wall(d, k)))
            # A clear Right, any early cap, and the cap at U.
            for end in range(1, k + 1):
                additions = column(d - 1, end, k) | {(end - 1, d)}
                self.check_eye(chain, additions - chain, column(d, end, k))
            if d == 4:
                self.assertIn(w, chain)
                self.assertEqual(W, (2, 2))
                self.check_eye(chain, backing | {V}, edge | {v})
                for wall in (chain, chain | {W}):
                    self.check_eye(wall, (backing | {W}) - wall, edge | {v, V})
            else:
                self.check_eye(chain, backing | {V, u}, edge - {u})
                self.check_eye(chain, backing | {V, v}, edge)
                self.check_eye(chain, backing | {V, w}, edge | {v})

    def test_two_free_liberties_at_every_detached_tip(self):
        for d in range(5, 24):
            corridor = row(1, 3, d - 2) | row(2, 2, d - 2)
            for c in range(3, d - 1):
                tips = row(2, c, d - 2)
                forced = row(1, c + 1, d - 2)
                above, left = (1, c), (2, c - 1)
                self.assertEqual((boundary(tips) & corridor) - forced, {above, left})
                self.assertEqual(len(forced), len(tips) - 1)
                self.assertNotIn((2, 2), tips | forced)
                if c == 3:
                    self.assertEqual(left, (2, 2))
                    self.assertIn(left, boundary({(1, 2)}))
                else:
                    self.assertNotEqual(left, (2, 2))

    def test_every_corner_closure_without_a_bottom_wall_or_center_support(self):
        for d, k in product(range(5, 24), LENGTHS):
            chain = right_wall(d, k) | row(0, 1, d) | {(1, 2)}
            backing = column(d - 1, 3, k)
            V = (2, d - 1)
            self.assertLessEqual({(3, d - 1), (2, d - 2)}, boundary({V}))
            for j in range(2, d - 1):
                pocket = column(d, 1, k) | {V} | row(1, j + 1, d - 1)
                extensions = backing | row(2, j, d - 2) | {(1, j)}
                self.check_eye(chain, extensions - chain, pocket)
                if j == 2:
                    # For t >= 2 the last attachment is already present.
                    wall = chain | {(2, 2)}
                    self.check_eye(wall, extensions - wall, pocket)


if __name__ == "__main__":
    unittest.main()
