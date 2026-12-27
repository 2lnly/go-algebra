"""Check the four-column life proof on coordinate sets, without playing Go."""

from itertools import product
import unittest

from test_first_attack_geometry import Strip, boundary


HEIGHTS = range(5, 24)
TOP = set(product((1, 2), (3, 4)))
a, b, D, c, d = (1, 3), (1, 4), (2, 2), (2, 3), (2, 4)
left, Q, e, f = (3, 1), (3, 2), (3, 3), (3, 4)


def room(h):
    return set(product(range(1, h + 1), range(1, 5)))


def first_wall(h, t):
    return boundary(room(h)) | {(i, 2) for i in range(1, t + 1)} | {(t + 1, 1)}


def uncovered(h, wall):
    return room(h) - wall - boundary(wall)


def prefixes():
    for h in HEIGHTS:
        for t in range(1, min(4, h - 2) + 1):
            yield h, t


class FourGeometry(unittest.TestCase):
    def check_attachment(self, wall, additions):
        self.assertFalse(wall & additions)
        reached = wall
        while additions - reached:
            attached = (additions - reached) & boundary(reached)
            self.assertTrue(attached)
            reached = reached | attached

    def check_pocket(self, wall, additions, pocket):
        self.check_attachment(wall, additions)
        enclosed = wall | additions
        self.assertTrue(pocket)
        self.assertFalse(enclosed & pocket)
        self.assertLessEqual(boundary(pocket), enclosed)
        self.assertLessEqual(pocket, boundary(enclosed))

    def test_orientations_and_first_eye(self):
        for h in HEIGHTS:
            for i, j in room(h):
                images = set(product((i, h + 1 - i), (j, 5 - j)))
                self.assertTrue(any(r >= 3 and col >= 3 for r, col in images))
            for t in range(1, h + 1):
                wall = first_wall(h, t)
                self.check_pocket(wall, set(), {(i, 1) for i in range(1, t + 1)})
                if t >= h - 1:
                    self.assertFalse(uncovered(h, wall))
                if t >= 5:
                    for start in (1, 2):
                        frame = wall | ({(1, 1)} if start == 2 else set())
                        cuts = range(start + 1, t)
                        self.assertGreaterEqual(len(cuts), 2)
                        for j in cuts:
                            self.check_pocket(frame, {(j, 1)}, {(i, 1) for i in range(start, j)})
                            self.check_pocket(frame, {(j, 1)}, {(i, 1) for i in range(j + 1, t + 1)})

    def test_reserves_and_obstruction_locations(self):
        for h, t in prefixes():
            first = set(product(range(1, t + 1), (1, 2))) | {(t + 1, 1)}
            lower = set(product(range(t + 2, h + 1), (1, 2)))
            side = set(product(range(3, h - 1), (3, 4)))
            br = set(product((h - 1, h), (3, 4)))
            bl = set(product((h - 1, h), (1, 2)))
            bottom = bl | br
            self.assertEqual(side | br, set(product(range(3, h + 1), (3, 4))))
            self.assertFalse((side | br) & (first | lower | TOP))
            self.assertFalse(first & (lower | TOP))
            self.assertFalse(lower & TOP)
            self.assertFalse(bottom & (side | TOP))
            self.assertGreaterEqual(len(lower), 2)
            self.assertEqual(lower & bottom, lower & bl)
            wall = first_wall(h, t)
            for strip, backing in ((TOP, (2, 4)), (lower, (h, 2))):
                self.assertIn(backing, strip & boundary(wall))
            if t == h - 2:
                self.assertEqual(lower, {(h, 1), (h, 2)})
                self.assertEqual(first & bottom, {(h - 1, 1)})
                self.assertEqual(uncovered(h, wall), {(h - 1, 3)})
                contact = (h - 1, 4)
                self.assertNotIn(contact, side | TOP | lower)
                self.assertIn(contact, boundary(wall))
                self.assertFalse(uncovered(h, wall | {contact}))
            else:
                self.assertFalse(first & bottom)
                self.assertLessEqual(bl, lower)

    def test_bottom_closures_and_left_extension(self):
        for h, t in prefixes():
            wall = first_wall(h, t)
            eye = {(i, 1) for i in range(1, t + 1)}
            for towards_left in (True, False):
                if not towards_left and t != 1:
                    continue
                corner = (h, 1 if towards_left else 4)
                strip = Strip(corner, (0, 1 if towards_left else -1), (-1, 0), 4)
                point = strip.point
                edge = {(h, j) for j in range(1, 5)}
                backing = {point(4, 2), point(3, 2)}
                u, v, w = (point(1, i) for i in range(1, 4))
                U, V, W = (point(2, i) for i in range(1, 4))
                self.assertEqual(strip.end(), {u, v, U, V})
                self.assertIn(point(4, 2), boundary(wall))

                def close(extra, pocket):
                    self.assertFalse(eye & (backing | extra | pocket))
                    self.check_pocket(wall, backing | extra, pocket)
                    self.check_pocket(wall, backing | extra, eye)

                self.check_pocket(wall, {point(4, 2), point(3, 1)}, {point(4, 1)})
                close({U}, edge - {u, U})
                if towards_left and t == h - 2:
                    self.assertIn(v, wall)
                    self.assertIn(W, wall)
                    self.assertIn(w, eye)
                    self.check_pocket(wall, {U}, {u})
                    close({V}, edge)
                    close(set(), edge | {V})
                    continue
                if towards_left and t == h - 3:
                    self.assertIn(w, wall)
                    close({V}, edge | {v})
                    close({W}, edge | {v, V})
                    continue
                close({V, u}, edge - {u})
                close({V, v}, edge)
                close({V, w}, edge | {v})
                if not towards_left:
                    continue
                # The left extension never depends on a point in column 3.
                for j in range(t + 1, h - 1):
                    line = {(i, 2) for i in range(j, h - 1)}
                    pocket = edge | {V} | {(i, 1) for i in range(j + 1, h)}
                    if j == t + 1:
                        self.assertIn((j, 1), wall)
                        close(line, pocket)
                    else:
                        exits = {(j, 1), (j - 1, 2)}
                        self.assertLessEqual(exits, boundary(line))
                        self.assertFalse(exits & (wall | eye | strip.end() | TOP))
                        close(line | {(j, 1)}, pocket)

    def test_top_enclosures_and_two_attachments(self):
        for h, t in prefixes():
            wall = first_wall(h, t) | {D}
            self.assertLessEqual({a, b, c, d, f}, boundary(wall))
            for additions, pocket in (
                ({c, b}, {a}), ({c, d}, {a, b}), ({a, d}, {b}), ({c, f}, {a, b, d}),
            ):
                self.check_pocket(wall, additions, pocket)
            if t >= 3:
                self.assertIn(Q, wall)
                self.check_pocket(wall, {d, e}, {a, b, c})
            elif t == 2:
                lower = set(product(range(t + 2, h + 1), (1, 2)))
                self.assertFalse({Q, e, f} & (lower | set(product((h - 1, h), (3, 4)))))
                self.assertLessEqual({Q, f}, boundary({e}) & boundary(wall))
                for anchor in (Q, f):
                    self.check_pocket(wall, {d, e, anchor}, {a, b, c})

    def test_right_extension_and_the_two_possible_escape_routes(self):
        for h in range(6, 24):
            wall = first_wall(h, 1)
            edge = {(h, j) for j in range(1, 5)}
            backing = {(h - 1, 1), (h - 1, 2)}
            V, v, W, w = (h - 1, 3), (h - 1, 4), (h - 2, 3), (h - 2, 4)
            r, z = (h - 2, 2), (h - 3, 4)
            lower_hits = set(product(range(3, h - 1), (1, 2)))
            self.assertEqual({w, W, r, z} & (TOP | lower_hits), {r})
            self.assertLessEqual({r, w}, boundary({W}))
            self.assertIn(r, boundary(backing))
            for extra, pocket in (
                ({W, w}, edge | {V, v}), ({W, r, v}, edge | {V}),
                ({W, r, z}, edge | {V, v, w}),
            ):
                self.check_pocket(wall, backing | extra, pocket)

            # Only B = r needs the long extension. In particular neither
            # Q nor the left anchor can be occupied by this disturbance.
            self.assertNotIn(r, {Q, left})
            for j in range(3, h - 1):
                line = {(i, 3) for i in range(j, h - 1)}
                exits = {(j, 4), (j - 1, 3) if j > 3 else Q}
                self.assertLessEqual(exits, boundary(line))
                self.assertFalse(exits & (wall | TOP | {r} | backing | edge | {V, v}))
                pocket = edge | {V} | {(i, 4) for i in range(j + 1, h)}
                self.check_pocket(wall, backing | line | {(j, 4)}, pocket)
            spine = {(i, 3) for i in range(3, h - 1)} | {Q}
            self.assertLessEqual({D, left}, boundary(spine) & boundary(wall))
            for anchor in (D, left):
                additions = backing | spine | {anchor}
                self.check_attachment(wall, additions)
                self.assertFalse(uncovered(h, wall | additions))
            # Five initial placements, four in the bottom approach,
            # one opposing stone per upward tip, Q and its two-turn link.
            tips = len(spine - {Q})
            occupied_bound = 5 + 4 + 2 * tips + 3
            self.assertEqual(occupied_bound, 2 * h + 4)
            self.assertGreater(len(room(h)) - occupied_bound, 1)

    def test_height_five_right_end_without_an_upward_extension(self):
        wall = first_wall(5, 1) | {(4, 1), (4, 2)}
        self.assertEqual(uncovered(5, wall), {c, e})
        self.assertEqual(uncovered(5, wall | {f}), {c})
        self.assertNotIn(f, boundary({c}))
        self.assertIn(a, boundary({c}))
        self.assertEqual(uncovered(5, wall | {D}), {e})
        self.assertLessEqual({c, f}, boundary(wall | {D}) & boundary({e}))
        for anchor in (c, f):
            self.assertFalse(uncovered(5, wall | {D, anchor}))

    def test_detached_pair_and_last_contact_counts(self):
        for h in HEIGHTS:
            wall = first_wall(h, 1)
            anchors = {D, left, f}
            self.assertLessEqual(anchors, boundary({Q, e}) & boundary(wall))
            self.assertLessEqual({D, left, e}, boundary({Q}))
            bottom = set(product((h - 1, h), range(1, 5)))
            self.assertFalse((anchors | {Q, e}) & (TOP | bottom))
            for anchor in anchors:
                pocket = {a, b, c, D} - {anchor}
                self.check_pocket(wall, {d, Q, e, anchor}, pocket)

            spine = {(i, 2) for i in range(2, h - 1)}
            self.check_attachment(wall, spine)
            J = (h - 1, 3)
            self.assertEqual(uncovered(h, wall | spine), {J})
            contacts = boundary({J})
            self.assertEqual(len(contacts), 4)
            self.assertLessEqual(contacts, boundary(wall | spine))
            self.assertFalse(contacts & (TOP | {f}))
            for contact in contacts:
                self.assertFalse(uncovered(h, wall | spine | {contact}))
            bl = set(product((h - 1, h), (1, 2)))
            br = bottom - bl
            self.assertEqual(contacts & bl, {(h - 1, 2)})
            for B, P in product(bl, br):
                # At least two options must survive the original obstructions
                # before the last free opposing turn.
                self.assertGreaterEqual(len(contacts - {B, P}), 2)
                if h > 5:
                    self.assertNotIn(e, contacts)
                else:
                    x = (4, 1)
                    self.assertIn(e, contacts)
                    self.assertNotIn(x, contacts)
                    self.check_pocket(wall, {D, Q, x}, {left})
                    # If B is elsewhere, the final disturbance must be at x.
                    self.assertGreaterEqual(len(contacts - {e, B, P}), 2 if B == x else 1)
            # The upper pocket and detached Q can consume ten points.
            # The rest of the spine, its blockers and two final turns follow.
            occupied_bound = 10 + 2 * len(spine - {D, Q}) + 2
            self.assertEqual(occupied_bound, 2 * h + 2)
            self.assertGreater(len(room(h)) - occupied_bound, 1)


if __name__ == "__main__":
    unittest.main()
