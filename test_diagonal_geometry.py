"""Static checks for the diagonal construction in a walled 4×4 room."""

from itertools import combinations, product
import unittest


LABELS = (
    "abcd"
    "ePfg"
    "hiQj"
    "klmn"
)
CLEAR = "bcfghijl"
ROOM = frozenset(product(range(1, 5), repeat=2))
WALL = frozenset(product(range(6), repeat=2)) - ROOM


def frames():
    """The eight rotations and reflections, including both views at fixed f."""
    for transpose, vertical, horizontal in product((False, True), repeat=3):
        frame = {}
        for label, (r, c) in zip(LABELS, product(range(1, 5), repeat=2)):
            if transpose:
                r, c = c, r
            frame[label] = (5 - r if vertical else r, 5 - c if horizontal else c)
        yield frame


FRAMES = tuple(frames())


def neighbors(point):
    r, c = point
    return {(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)}


def components(points):
    remaining = set(points)
    groups = set()
    while remaining:
        group = {remaining.pop()}
        frontier = group.copy()
        while frontier:
            newly_reached = neighbors(frontier.pop()) & remaining
            remaining -= newly_reached
            group |= newly_reached
            frontier |= newly_reached
        groups.add(frozenset(group))
    return groups


def canonical(stones):
    """Least label string over the D4 orbit of a hostile placement."""
    return min(
        "".join(sorted(name for name, p in frame.items() if p in stones))
        for frame in FRAMES
    )


class DiagonalGeometry(unittest.TestCase):
    def test_diagonal_contacts_and_both_reflections_of_each_pocket(self):
        for frame in FRAMES:
            def points(labels):
                return frozenset(frame[name] for name in labels)

            clear = points(CLEAR)
            self.assertEqual(neighbors(frame["f"]) & clear, points("cg"))
            self.assertEqual(neighbors(frame["i"]) & clear, points("hl"))
            for p in points("bcghjl"):
                self.assertTrue(neighbors(p) & WALL)
            for base, cap in product(("fcg", "fcj", "fci"), "hl"):
                with self.subTest(opening=frame["f"], contact=frame["c"], closure=base + cap):
                    additions = points(base + cap)
                    self.assertLessEqual(additions, clear)
                    chain = WALL | additions
                    self.assertEqual(components(chain), {chain})
                    # Include hostile points in the flood. A capture can expose
                    # any one of them, so even these must touch the same chain.
                    rest = ROOM - additions
                    pocket = points({
                        "fcg": "d", "fcj": "dg", "fci": "Pabe" if cap == "h" else "Pabehk",
                    }[base])
                    self.assertEqual(components(rest), {pocket, rest - pocket})
                    for p in rest:
                        self.assertTrue(neighbors(p) & chain)

    def test_distinct_placements_openings_and_orbits_by_invader_count(self):
        masks = {(frozenset(frame[k] for k in CLEAR), frame["f"]) for frame in FRAMES}
        self.assertEqual(len(masks), 4)
        self.assertEqual(len({opening for _, opening in masks}), 4)
        for clear, _ in masks:
            for p in ROOM - clear:
                self.assertTrue(neighbors(p) & clear)

        placements, openings, orbits = [], [], []
        for k in range(9):
            certificates = {
                (frozenset(hostile), opening)
                for clear, opening in masks
                for hostile in combinations(ROOM - clear, k)
            }
            covered = {stones for stones, _ in certificates}
            placements.append(len(covered))
            openings.append(len(certificates))
            orbits.append(len({canonical(stones) for stones in covered}))
        self.assertEqual(placements, [1, 16, 76, 180, 249, 212, 110, 32, 4])
        self.assertEqual(openings, [4, 32, 112, 224, 280, 224, 112, 32, 4])
        self.assertEqual(orbits, [1, 3, 13, 26, 36, 30, 16, 5, 1])


if __name__ == "__main__":
    unittest.main()
