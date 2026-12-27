"""Geometry of the 5×5 defense. Only sets of coordinates are used."""

import unittest
from itertools import product

from test_first_attack_geometry import boundary
from test_five_geometry import extension, routes


SQUARE = set(product(range(1, 6), repeat=2))
OUTSIDE = boundary(SQUARE)
PERIMETER = SQUARE & boundary(OUTSIDE)
UP, WEST, DOWN, EAST, TOP, LEFT = routes(5)
TR, BL, BR = TOP.end(), LEFT.end(), DOWN.end()


def prefix(t):
    eye = {(i, 1) for i in range(1, t + 1)}
    chain = OUTSIDE | {(i, 2) for i in range(1, t + 1)} | {(t + 1, 1)}
    return chain, eye


def reflected(points):
    return {(j, i) for i, j in points}


def interior(chain):
    """Points in the square that neither belong to nor touch the chain."""
    return SQUARE - chain - boundary(chain)


class FiveSquare(unittest.TestCase):
    def check_connected(self, base, additions):
        self.assertFalse(base & additions)
        joined = base
        while additions - joined:
            adjacent = (additions - joined) & boundary(joined)
            self.assertTrue(adjacent)
            joined = joined | adjacent

    def check_eye(self, chain, backing, pocket):
        self.check_connected(chain, backing)
        self.assertTrue(pocket)
        self.assertLessEqual(pocket | backing, SQUARE)
        self.assertFalse(pocket & (chain | backing))
        self.assertLessEqual(boundary(pocket), chain | backing)
        self.assertLessEqual(pocket, boundary(chain | backing))

    def test_reflections_first_eyes_and_longest_prefix(self):
        for i, j in SQUARE:
            self.assertTrue(any(r >= 3 and c >= 3 for r, c in product((i, 6 - i), (j, 6 - j))))
        for t in range(1, 6):
            chain, eye = prefix(t)
            self.check_eye(OUTSIDE, chain - OUTSIDE, eye)
        chain, eye = prefix(5)
        released = eye - {(1, 1)}
        self.assertEqual(len(released), 4)
        for row in (3, 4):
            cut = {(row, 1)}
            self.check_eye(chain | {(1, 1)}, cut, {p for p in released if p[0] < row})
            self.check_eye(chain | {(1, 1)}, cut, {p for p in released if p[0] > row})

    def test_four_point_prefix_horizontal_strips_and_extra_bottom_point(self):
        chain, eye = prefix(4)
        residual = SQUARE - chain - eye
        self.assertEqual(residual, set(product(range(1, 6), (3, 4, 5))) | {(5, 2)})
        self.assertEqual(interior(chain), {(2, 4), (3, 4), (4, 4)})
        self.assertLessEqual({(4, 2), (5, 1)}, chain)
        for edge, backing in ((1, 2), (5, 4)):
            strip = set(product((edge, backing), (3, 4, 5)))
            for length in (1, 2, 3):
                columns = range(6 - length, 6)
                pocket = {(edge, j) for j in columns}
                additions = {(backing, j) for j in columns}
                if length < 3:
                    additions.add((edge, 5 - length))
                elif edge == 5:
                    # The cap is one column farther left than on Top.
                    pocket.add((5, 2))
                self.assertLessEqual(additions, strip)
                self.assertFalse(eye & (pocket | additions))
                self.check_eye(chain, additions, pocket)

    def test_four_point_prefix_middle_liberties_and_covering_pairs(self):
        chain, eye = prefix(4)
        top = TOP.body()
        bottom = {(6 - i, j) for i, j in top}
        middle = {(3, j) for j in (3, 4, 5)}
        residual = SQUARE - chain - eye
        self.assertEqual(top | middle | bottom, residual - {(5, 2)})
        self.assertEqual(len(top) + len(middle) + len(bottom), 15)
        center = {(3, 4)}
        bridges = middle - center
        self.assertEqual(len(bridges), 2)
        self.assertLessEqual(bridges, boundary(chain) & boundary(center))
        for bridge in bridges:
            self.check_connected(chain, center | {bridge})
            self.assertFalse(interior(chain | center | {bridge}))
            self.assertEqual(interior(chain | {bridge}), {(2, 4), (4, 4)})
        for strip, gap, choices in (
            (top, (2, 4), {(1, 4), (2, 3), (2, 5)}),
            (bottom, (4, 4), {(5, 4), (4, 3), (4, 5)}),
        ):
            self.assertLessEqual(choices, strip & boundary(chain) & boundary({gap}))
            # Any single disturbance leaves a pair in this strip.
            self.assertGreaterEqual(len(choices) - 1, 2)
        # Three initial disturbances, three extensions and two further attacks.
        self.assertGreater(len(residual) - 3 - 3 - 2, len(interior(chain)))

    def test_short_prefix_obstructions_and_occupied_z_extensions(self):
        center = {(3, 3), (4, 3), (5, 3)}
        side = {(3, 4), (3, 5)}
        intruders = set(product((3, 4, 5), repeat=2))
        self.assertEqual(center | side | BR, intruders)
        for t in (1, 2, 3):
            chain, eye = prefix(t)
            first = chain | eye
            lower = set(product(range(t + 2, 6), (1, 2)))
            top = TOP.body()
            self.assertFalse(top & lower)
            self.assertFalse((first | intruders) & (top | lower))
            self.assertFalse(first & intruders)
            self.assertEqual(len(lower), 2 * (4 - t))

            self.assertEqual(UP.body() & top, TR)
            self.assertFalse(UP.body() & (first | lower | center))
            self.assertEqual(UP.extras() & (first | lower | center), {(1, 2), (3, 3)})
            self.assertFalse(WEST.footprint() & (top | side))
            self.assertEqual(WEST.body() & lower, BL & lower)
            self.assertFalse(WEST.extras() & BL)
            self.assertEqual(WEST.body() & first, {(4, 1)} if t == 3 else set())

            # When P is in BR, an occupied z accounts for the only
            # possible disturbance among the extra points on that side.
            self.assertFalse(DOWN.footprint() & (first | (top - TR)))
            self.assertEqual(DOWN.footprint() & lower, {DOWN.point(1, 4)})
            self.assertEqual(extension(DOWN), ((4, 2), (5, 1), (4, 1)))
            self.assertEqual(set(extension(DOWN)) & first, {(4, 1)} if t == 3 else set())
            self.assertFalse(set(extension(DOWN)) & (eye | top | BR | {DOWN.point(1, 4)}))
            if lower - BL:
                self.assertEqual(t, 1)
                self.assertFalse(EAST.footprint() & (first | (lower - BL)))
                self.assertEqual(EAST.footprint() & TR, {EAST.point(1, 4)})
                self.assertEqual(set(extension(EAST)), TR - {EAST.point(1, 4)})
            if t >= 2:
                self.assertIn((2, 2), chain)
                self.assertFalse(TOP.footprint() & (first | BL))
                self.assertEqual(TOP.footprint() & BR, {TOP.point(1, 4)})
                self.assertEqual(set(extension(TOP)), BR - {TOP.point(1, 4)})

    def test_short_prefix_terminal_pockets(self):
        for t in (1, 2, 3):
            chain, eye = prefix(t)
            for strip in (UP, WEST, DOWN, EAST if t == 1 else TOP):
                p, n = strip.point, strip.length
                self.assertLessEqual({p(n + 1, 1), p(n + 1, 2)}, chain)
                edge = {p(i, 1) for i in range(1, n + 1)}
                backing = {p(i, 2) for i in range(3, n + 1)}
                u, v, w, z = (p(1, j) for j in range(1, 5))
                U, V, W = (p(2, j) for j in range(1, 4))
                s, r = p(3, 2), p(3, 3)

                def close(extra, pocket):
                    self.assertFalse((backing | extra | pocket) & eye)
                    self.check_eye(chain, backing | extra, pocket)

                close({U}, edge - {u, U})
                if strip == WEST and t == 3:
                    self.assertLessEqual({v, W}, chain)
                    self.assertIn(w, eye)
                    self.check_eye(chain, {U}, {u})
                    close({V}, edge)
                    close(set(), edge | {V})
                    continue
                if strip == WEST and t == 2:
                    self.assertIn(w, chain)
                    close({V}, edge | {v})
                    close({W}, edge | {v, V})
                    continue
                close({V, u}, edge - {u})
                close({V, v}, edge)
                close({V, w}, edge | {v})
                close({W, w}, edge | {v, V})
                wide = edge | {V, v, w}
                if strip == UP:
                    self.assertIn(z, chain)
                    if t == 1:
                        self.assertLessEqual({w, (2, 2)}, boundary({W}) & boundary(chain))
                    close({W, (2, 2)} if t == 1 else {W}, wide)
                    continue
                self.assertLessEqual({w, r}, boundary({W}))
                self.assertIn(r, boundary({s}))
                if strip == WEST:
                    self.assertIn(z, chain)
                    close({W, r}, wide)
                    continue
                close({W, r, v}, edge | {V})
                close({W, r, z}, wide)
                y, q, x = extension(strip)
                self.assertIn(y, boundary({W}))
                self.assertLessEqual({q, x}, PERIMETER)
                if x in chain:
                    close({W, r, y}, wide | {z, q})
                else:
                    close({W, r, y, q}, wide | {z})
                    close({W, r, y, x}, wide | {z, q})

    def test_singleton_anchor_and_the_two_reflected_choices(self):
        chain, eye = prefix(1)
        D, r, J = (2, 2), (3, 3), (4, 4)
        self.assertIn(D, boundary(chain))
        self.assertNotIn(D, TR | BL | BR)
        self.assertEqual(reflected(chain), chain)
        self.assertEqual(reflected(TOP.body()), LEFT.body())
        top = TOP.body() | {(3, 4), (3, 5)}
        left = reflected(top)
        self.assertFalse(top & left)
        self.assertEqual(top & (TR | BL | BR), TR)
        self.assertEqual(left & (TR | BL | BR), BL)
        self.assertEqual(SQUARE - chain, eye | {D, r} | top | left | BR)
        self.assertIn(J, BR)
        # Test the short closures on both sides, including the longer
        # alternative using r when it is free.
        for strip in (TOP, LEFT):
            p, U, u = (strip.point(i, 1) for i in (3, 2, 1))
            s, V, v = (strip.point(i, 2) for i in (3, 2, 1))
            W, w = strip.point(2, 3), strip.point(1, 3)
            self.assertIn(s, boundary({D}))
            self.assertLessEqual({w, r}, boundary({W}))
            for extra, pocket in (
                ({U}, {p}), ({V, u}, {p, U}), ({V, v}, {p, U, u}),
                ({V, w}, {p, U, u, v}), ({W, w}, {p, U, u, V, v}),
                ({W, r, v}, {p, U, u, V}),
            ):
                self.assertFalse((pocket | extra) & eye)
                self.check_eye(chain | {D, s}, extra, pocket)

    def test_singleton_center_free_no_closure_at_z_needed(self):
        chain, eye = prefix(1)
        D, r, J = (2, 2), (3, 3), (4, 4)
        for strip, other in ((TOP, LEFT), (LEFT, TOP)):
            s, W = strip.point(3, 2), strip.point(2, 3)
            alternatives = {other.point(3, 2), other.point(2, 3)}
            self.assertEqual(len(alternatives), 2)
            self.assertFalse(alternatives & (TR | BL | BR | eye | chain))
            self.assertLessEqual(alternatives, boundary({r}) & boundary({other.point(2, 2)}))
            self.assertIn(J, boundary({W}))
            self.assertLessEqual({s, W}, boundary({r}))
            # Only one unaccounted disturbance could occupy either point.
            for bridge in alternatives:
                additions = {D, s, W, r, bridge}
                self.check_eye(chain, additions, eye)
                self.assertFalse(interior(chain | additions))

    def test_singleton_hostile_center_forced_group_and_last_coverage(self):
        chain, eye = prefix(1)
        D, r, J = (2, 2), (3, 3), (4, 4)
        p, s, U, V, W, w = (1, 3), (2, 3), (1, 4), (2, 4), (3, 4), (3, 5)
        extensions = {D, s} | reflected({s})
        # The first closure needs W. The reflected closure may rely
        # on w already being friendly, but cannot rely on W.
        pocket = {p, U, (1, 5), V, (2, 5)}
        self.check_eye(chain, extensions | {w, W}, pocket)
        self.check_eye(chain, extensions | {w} | reflected({w, W}), reflected(pocket))
        extensions |= {w} | reflected({w})
        forced = {r, U, V, W} | reflected({U, V, W})
        liberties = {p} | reflected({p})
        self.check_connected({r}, forced - {r})
        self.assertLessEqual(liberties, boundary(forced))
        self.assertFalse((liberties | forced) & (chain | extensions | BR))
        self.check_eye(chain, extensions, eye)
        self.assertEqual(interior(chain | extensions), {J})
        choices = BR & boundary({J})
        self.assertEqual(choices, {(4, 5), (5, 4)})
        for P in BR:
            self.assertTrue(choices - {P})
            self.assertLessEqual(liberties, boundary(forced | {P}))
            if P == J:
                self.check_connected({r}, (forced | {P}) - {r})
                self.assertFalse(interior(chain | extensions) - {P})
                continue
            for z in choices - {P}:
                self.check_eye(chain, extensions | {z}, eye)
                self.assertFalse(interior(chain | extensions | {z}))
                self.assertFalse(liberties & (extensions | {z, P}))
        # The two eight-stone budgets include at least three inner stones.
        self.assertEqual(len(PERIMETER), 16)
        self.assertLessEqual({D, s, r}, (extensions | forced) - PERIMETER)
        self.assertGreaterEqual(len(PERIMETER) - (8 + 8 - 3), 3)


if __name__ == "__main__":
    unittest.main()
