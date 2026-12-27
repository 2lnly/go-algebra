"""Check the five-column proof with coordinate sets alone."""

import unittest
from itertools import product

from test_first_attack_geometry import Strip, boundary


def rectangle(h):
    return set(product(range(1, h + 1), range(1, 6)))


def protected(h):
    return rectangle(h) - {(i, 3) for i in range(4, h - 2)}


def routes(h):
    return (
        Strip((1, 5), (1, 0), (0, -1), h),      # Right upward to TR
        Strip((h, 1), (0, 1), (-1, 0), 5),      # Bottom leftward to BL
        Strip((h, 5), (-1, 0), (0, -1), h),     # Right downward to BR
        Strip((h, 5), (0, -1), (-1, 0), 5),     # Bottom rightward to BR
        Strip((1, 5), (0, -1), (1, 0), 3),      # Top rightward to TR
        Strip((h, 1), (-1, 0), (0, 1), h - 2),  # Left downward to BL
    )


def extension(strip):
    p = strip.point
    return p(2, 4), p(1, 5), p(2, 5)  # y, q, x


class FiveGeometry(unittest.TestCase):
    def check_pocket(self, wall, additions, pocket):
        """All new backing joins T, and every point inside touches it."""
        self.assertTrue(pocket)
        self.assertFalse(wall & additions)
        enclosed = wall | additions
        self.assertFalse(enclosed & pocket)
        self.assertLessEqual(boundary(pocket), enclosed)
        self.assertLessEqual(pocket, boundary(enclosed))
        connected = wall
        while additions - connected:
            adjacent = (additions - connected) & boundary(connected)
            self.assertTrue(adjacent)
            connected = connected | adjacent

    def test_reflections_protection_and_long_prefixes(self):
        for h in range(6, 24):
            area = rectangle(h)
            outside = boundary(area)
            safe = protected(h)
            for i, j in safe:
                images = set(product((i, h + 1 - i), (j, 6 - j)))
                self.assertLessEqual(images, safe)
                self.assertTrue(any(r >= 3 and c >= 3 for r, c in images))
            for strip in routes(h):
                self.assertGreaterEqual(strip.length, 3)
                self.assertEqual(len(strip.footprint()), 2 * strip.length + 4)
                self.assertLessEqual(strip.footprint(), safe)
            for t in range(5, h + 1):
                backing = {(i, 2) for i in range(1, t + 1)}
                wall = outside | backing | {(t + 1, 1)}
                for start in (1, 2):
                    # The first endpoint either remains vacant or belongs to T.
                    chain = wall if start == 1 else wall | {(1, 1)}
                    path = {(i, 1) for i in range(start, t + 1)}
                    self.check_pocket(chain, set(), path)
                    cuts = range(start + 1, t)
                    self.assertGreaterEqual(len(cuts), 2)
                    for i in cuts:
                        self.check_pocket(chain, {(i, 1)}, {(j, 1) for j in range(start, i)})
                        self.check_pocket(chain, {(i, 1)}, {(j, 1) for j in range(i + 1, t + 1)})

    def test_reserve_intersections_for_every_short_prefix(self):
        for h, t in product(range(6, 24), range(1, 5)):
            up, west, down, east, top, left = routes(h)
            tr, bl, br = up.end(), west.end(), down.end()
            center = {(i, 3) for i in range(3, h + 1)} & protected(h)
            side = set(product(range(3, h - 1), (4, 5)))
            intruders = {(i, j) for i, j in protected(h) if i >= 3 and j >= 3}
            self.assertEqual(intruders, center | side | br)
            eye = {(i, 1) for i in range(1, t + 1)}
            wall = {(i, 2) for i in range(1, t + 1)} | {(t + 1, 1)}
            first = eye | wall
            lower = set(product(range(t + 2, h + 1), (1, 2)))
            self.assertGreaterEqual(len(lower), 2)
            self.assertFalse(top.body() & lower)
            self.assertFalse(first & intruders)
            self.assertFalse((top.body() | lower) & (first | intruders))

            # With no intruder or one in column 3, r may be inaccessible.
            self.assertEqual(up.body() & top.body(), tr)
            self.assertFalse(up.body() & (center | lower | first))
            self.assertEqual(up.extras() & (center | lower | first), {(3, 3), (1, 2)})
            self.assertIn((1, 2), wall)
            if t == 1:
                self.assertNotIn((2, 2), first | lower | top.body() | intruders)
                self.assertIn((2, 2), boundary(wall))
            else:
                self.assertIn((2, 2), wall)

            # A side intruder misses Bottom. Only a hit in BL obstructs it.
            self.assertFalse(west.footprint() & (side | top.body()))
            self.assertEqual(west.body() & lower, bl & lower)
            self.assertFalse(west.extras() & bl)
            if t == h - 2:
                self.assertEqual(lower, {(h, 1), (h, 2)})
                self.assertEqual(west.body() & first, {(h - 1, 1)})
                self.assertIn((h - 1, 1), wall)
                self.assertIn((h - 2, 2), wall)
                self.assertIn((h - 2, 1), eye)
            else:
                self.assertFalse(west.body() & first)
                self.assertEqual(west.body() & lower, bl)
                cap = {(t + 1, 1)} if t >= h - 4 else set()
                self.assertEqual(west.extras() & wall, cap)
                self.assertEqual(west.extras() & eye, {(h - 3, 1)} if t == h - 3 else set())

            # With P in BR, a Top hit away from TR allows Right downward.
            # The lower hit can obstruct z, but never y or q in that case.
            z = down.point(1, 4)
            self.assertEqual(down.footprint() & lower, {z})
            self.assertFalse(down.footprint() & (first | (top.body() - tr)))
            self.assertEqual(down.footprint() & br, down.end())
            y, q, x = extension(down)
            self.assertEqual((y, q, x), ((h - 1, 2), (h, 1), (h - 1, 1)))
            self.assertFalse({y, q, x} & (top.body() | br | {z}))
            self.assertEqual({y, q, x} & first, {x} if t == h - 2 else set())
            if lower - bl:
                self.assertLessEqual(t, h - 3)
                self.assertFalse(east.footprint() & (first | top.body() | (lower - bl)))
                self.assertEqual(east.footprint() & br, east.end())

            # With disturbances at TR, BL and BR, Top is sufficient at t >= 2.
            # At t = 1 the two choices must remain disjoint even with extra space.
            self.assertEqual(top.end(), tr)
            self.assertFalse(top.footprint() & (first | br | bl))
            self.assertIn(top.point(3, 2), boundary({(2, 2)}))
            if t == 1:
                self.assertEqual(left.end(), bl)
                self.assertIn(left.point(h - 2, 2), boundary({(2, 2)}))
                self.assertEqual(left.footprint() & br, {left.point(1, 4)})
                extra = set(extension(left))
                self.assertEqual(extra, br - {left.point(1, 4)})
                self.assertFalse((left.footprint() | extra) & (first | top.footprint() | {(2, 2)}))

    def test_terminal_pockets_including_short_backings_and_occupied_z(self):
        for h, t in product(range(6, 24), range(1, 5)):
            up, west, down, east, top, left = routes(h)
            eye = {(i, 1) for i in range(1, t + 1)}
            base = boundary(rectangle(h)) | {(i, 2) for i in range(1, t + 1)} | {(t + 1, 1)}
            for strip in (up, west, down, east, top, left):
                if (strip == east and t > h - 3) or (strip == left and t != 1):
                    continue
                p, n = strip.point, strip.length
                wall = base | ({(2, 2)} if strip in (top, left) else set())
                self.assertIn(p(n + 1, 1), wall)
                self.assertIn(p(n + 1, 2), wall)
                edge = {p(a, 1) for a in range(1, n + 1)}
                backing = {p(a, 2) for a in range(3, n + 1)}
                u, v, w, z = (p(1, b) for b in range(1, 5))
                U, V, W = (p(2, b) for b in range(1, 4))
                s, r = p(3, 2), p(3, 3)
                self.assertIn(s, backing)
                self.assertTrue({u, v}.isdisjoint({p(n, 1)}))

                def close(additions, pocket):
                    used = backing | additions | pocket
                    self.assertFalse(used & eye)
                    self.assertLessEqual(used, protected(h))
                    self.check_pocket(wall, backing | additions, pocket)
                    self.check_pocket(wall, backing | additions, eye)

                close({U}, edge - {u, U})
                if strip == west and t == h - 2:
                    # The singleton at u is independent of the second backing.
                    self.check_pocket(wall, {U}, {u})
                    self.assertIn(v, wall)
                    self.assertIn(W, wall)
                    self.assertIn(w, eye)
                    close({V}, edge)
                    close(set(), edge | {V})
                    continue
                if strip == west and t == h - 3:
                    self.assertIn(w, wall)
                    close({V}, edge | {v})
                    close({W}, edge | {v, V})
                    continue
                close({V, u}, edge - {u})
                close({V, v}, edge)
                close({V, w}, edge | {v})
                close({W, w}, edge | {v, V})
                wide = edge | {V, v, w}
                if strip == up:
                    # No appeal to r, which may be the intruder.
                    self.assertIn(z, wall)
                    self.assertLessEqual({w, (2, 2)}, boundary({W}) & (wall | boundary(wall)))
                    close({W, (2, 2)} if t == 1 else {W}, wide)
                    continue
                self.assertLessEqual({w, r}, boundary({W}))
                self.assertIn(r, boundary({s}))
                close({W, r, v}, edge | {V})
                if strip == west and t == h - 4:
                    self.assertIn(z, wall)
                    close({W, r}, wide)
                else:
                    close({W, r, z}, wide)
                if strip in (down, left):
                    y, q, x = extension(strip)
                    self.assertIn(y, boundary({W}))
                    self.assertLessEqual({q, x}, boundary(boundary(rectangle(h))))
                    if x in wall:
                        close({W, r, y}, wide | {z, q})
                    else:
                        close({W, r, y, q}, wide | {z})
                        close({W, r, y, x}, wide | {z, q})


if __name__ == "__main__":
    unittest.main()
