"""Check the first-invasion proof on static coordinate sets, with no play."""

import unittest
from dataclasses import dataclass
from itertools import product


def sizes():
    return product(range(6, 24), repeat=2)


def boundary(points):
    return {
        q for i, j in points for q in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1))
        if q not in points
    }


@dataclass(frozen=True)
class Strip:
    """Coordinates (a,b) run from a terminal corner back along an edge."""

    corner: tuple[int, int]
    along: tuple[int, int]
    inward: tuple[int, int]
    length: int

    def point(self, a, b):
        r, c = self.corner
        dr, dc = self.along
        ir, ic = self.inward
        return r + (a - 1) * dr + (b - 1) * ir, c + (a - 1) * dc + (b - 1) * ic

    def body(self):
        return {self.point(a, b) for a in range(1, self.length + 1) for b in (1, 2)}

    def end(self):
        return {self.point(a, b) for a, b in product((1, 2), repeat=2)}

    def extras(self):
        return {self.point(1, 3), self.point(2, 3), self.point(3, 3), self.point(1, 4)}

    def footprint(self):
        return self.body() | self.extras()


def reserves(h, d):
    return (
        Strip((1, d), (1, 0), (0, -1), h),        # Right upward
        Strip((h, d), (-1, 0), (0, -1), h),       # Right downward
        Strip((h, d), (0, -1), (-1, 0), d),       # Bottom rightward
        Strip((1, d), (0, -1), (1, 0), d - 2),    # Top rightward
        Strip((h, 1), (-1, 0), (0, 1), h - 2),    # Left downward
    )


class FirstAttackGeometry(unittest.TestCase):
    def test_terminal_closures_are_connected_and_protect_the_full_pocket(self):
        for h, d in sizes():
            outside = boundary(set(product(range(1, h + 1), range(1, d + 1))))
            for strip in reserves(h, d):
                p, n = strip.point, strip.length
                self.assertGreaterEqual(n, 4)
                edge = {p(a, 1) for a in range(1, n + 1)}
                backing = {p(a, 2) for a in range(3, n + 1)}
                # The shorter reserves start against an existing friendly
                # cap and backing. On full-length edges these lie outside.
                wall = outside | backing | {p(n + 1, 1), p(n + 1, 2)}
                u, v, w, z = (p(1, b) for b in range(1, 5))
                U, V, W = (p(2, b) for b in range(1, 4))
                s, r = p(3, 2), p(3, 3)
                self.assertEqual(strip.end(), {u, v, U, V})
                self.assertEqual(strip.extras(), {w, W, r, z})
                self.assertFalse(strip.extras() & strip.body())
                self.assertLessEqual({r, w}, boundary({W}))
                self.assertIn(r, boundary({s}))
                self.assertIn(s, backing)
                self.assertTrue({v, z}.isdisjoint({U, V, W, w, r}))
                for closure, pocket in (
                    ({U}, edge - {u, U}),
                    ({V, u}, edge - {u}),
                    ({V, v}, edge),
                    ({V, w}, edge | {v}),
                    ({W, w}, edge | {v, V}),
                    ({W, r, v}, edge | {V}),
                    ({W, r, z}, edge | {V, v, w}),
                ):
                    enclosed = wall | closure
                    self.assertFalse(pocket & enclosed)
                    self.assertLessEqual(boundary(pocket), enclosed)
                    self.assertLessEqual(pocket, boundary(enclosed))
                    self.assertLessEqual(closure | pocket, strip.footprint())
                    # Include indirect joins through w or r.
                    connected = closure & boundary(wall)
                    connected |= closure & boundary(connected)
                    self.assertEqual(connected, closure)

    def test_every_corner_and_both_end_directions_fit_the_protected_points(self):
        for h, d in sizes():
            protected = {
                (i, j) for i in range(1, h + 1) for j in range(1, d + 1)
                if min(i, j, h + 1 - i, d + 1 - j) <= 2
            } | set(product((3, h - 2), (3, d - 2)))
            for i, j in product((1, h), (1, d)):
                vertical = (1 if i == 1 else -1, 0)
                horizontal = (0, 1 if j == 1 else -1)
                for along, inward, length in ((vertical, horizontal, h), (horizontal, vertical, d)):
                    strip = Strip((i, j), along, inward, length)
                    self.assertLessEqual(strip.footprint(), protected)
                    self.assertEqual(len(strip.footprint()), 2 * length + 4)

    def test_obstruction_counts_and_all_short_prefix_lengths(self):
        for h, d in sizes():
            up, down, bottom, top, left = reserves(h, d)
            tr, br, bl = up.end(), down.end(), left.end()
            lower_middle = set(product((h - 1, h), range(3, d - 1)))
            self.assertEqual(tr, top.end())
            self.assertEqual(br, bottom.end())
            self.assertFalse((br | lower_middle) & top.body())
            for t in range(1, 5):
                first = set(product(range(1, t + 1), (1, 2))) | {(t + 1, 1)}
                lower_left = set(product(range(t + 2, h + 1), (1, 2)))
                self.assertEqual(len(lower_left), 2 * (h - t - 1))
                self.assertFalse((br | lower_middle | top.body()) & lower_left)
                self.assertFalse(first & (top.body() | lower_left))

                # Without an initial corner obstruction only a Top hit
                # at TR can prevent a clear Right. Turn around it upward.
                self.assertEqual(up.body() & top.body(), tr)
                self.assertFalse(up.footprint() & (first | lower_left | lower_middle))
                self.assertFalse(up.extras() & tr)

                # Initial obstruction at BR and either reserve hit away
                # from its terminal corner. Its location cannot obstruct
                # the other chosen strip or any of that strip's four extras.
                self.assertFalse(down.footprint() & (first | lower_left | (top.body() - tr)))
                self.assertEqual(down.footprint() & br, br)
                if lower_left - bl:
                    self.assertLessEqual(t, h - 3)
                    self.assertFalse(bottom.footprint() & (first | top.body() | (lower_left - bl)))
                    self.assertEqual(bottom.footprint() & br, br)

                # The two reserve hits are at TR and BL. Either the
                # first backing already reaches (2,2), or that point
                # connects two disjoint choices even at the minimum size.
                self.assertFalse(top.footprint() & (first | bl | br))
                self.assertIn(top.point(top.length, 2), boundary({(2, 2)}))
                if t >= 2:
                    self.assertIn((2, 2), first)
                else:
                    self.assertNotIn((2, 2), first | tr | bl | br)
                    self.assertIn((2, 2), boundary(first))
                    self.assertIn(left.point(left.length, 2), boundary({(2, 2)}))
                    self.assertFalse(left.footprint() & (first | tr | br))
                    self.assertFalse(top.footprint() & left.footprint())


if __name__ == "__main__":
    unittest.main()
