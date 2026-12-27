"""Static closure and D4 coverage checks for the 4×4 flank construction."""

from itertools import combinations
import unittest

from test_diagonal_geometry import CLEAR, FRAMES, ROOM, WALL, canonical, components, neighbors


OPTIONAL = "adehj"

# Each key is a set of friendly points. Its value is one of the two
# resulting pockets, with the remaining nonfriendly points forming the other.
POCKETS = {
    "fgbP": "cd", "fgbQ": "cd", "fgbl": "cd",
    "fgcP": "d", "fgcQ": "d", "fgcl": "d",
    "fgil": "Qjmn",
    "fgiQk": "jlmn", "fgiQn": "j",
    "fcQn": "dgj", "fcQm": "dgjn", "fcQl": "dgjmn",
    "fcil": "dgQjmn",
    "fciPk": "abeh", "fciPm": "abehkl",
}


def coverage(masks):
    """Count each placement, symmetry class and placement/opening pair once."""
    placements, orbits, openings = [], [], []
    for k in range(1 + max(len(mask) for mask, _ in masks)):
        pairs = {
            (frozenset(hostile), opening)
            for mask, opening in masks
            for hostile in combinations(mask, k)
        }
        covered = {stones for stones, _ in pairs}
        placements.append(len(covered))
        orbits.append(len({canonical(stones) for stones in covered}))
        openings.append(len(pairs))
    return placements, orbits, openings


class FlankGeometry(unittest.TestCase):
    def test_every_closure_in_all_eight_frames(self):
        self.assertEqual(len(FRAMES), 8)
        self.assertEqual(len(POCKETS), 15)
        for orientation, frame in enumerate(FRAMES):
            clear = ROOM - {frame[k] for k in OPTIONAL}
            for p in ROOM - clear:
                self.assertTrue(neighbors(p) & clear)
            for labels, pocket in POCKETS.items():
                with self.subTest(orientation=orientation, closure=labels):
                    additions = frozenset(frame[k] for k in labels)
                    self.assertIn(frame["f"], additions)
                    self.assertLessEqual(additions, clear)
                    chain = WALL | additions
                    self.assertEqual(components(chain), {chain})

                    # The flood includes any initially hostile points, so the
                    # separation and contact checks still hold after capture.
                    rest = ROOM - additions
                    eye = frozenset(frame[k] for k in pocket)
                    self.assertEqual(components(rest), {eye, rest - eye})
                    for p in rest:
                        self.assertTrue(neighbors(p) & chain)

    def test_flank_coverage_and_union_with_diagonal_by_invader_count(self):
        flank = {(frozenset(f[k] for k in OPTIONAL), f["f"]) for f in FRAMES}
        diagonal = {(ROOM - {f[k] for k in CLEAR}, f["f"]) for f in FRAMES}
        self.assertEqual(len({mask for mask, _ in flank}), 8)
        self.assertEqual(coverage(flank), (
            [1, 12, 48, 64, 36, 8],
            [1, 2, 8, 8, 5, 1],
            [4, 36, 80, 80, 40, 8],
        ))
        self.assertEqual(coverage(flank | diagonal), (
            [1, 16, 88, 228, 285, 220, 110, 32, 4],
            [1, 3, 16, 32, 41, 31, 16, 5, 1],
            [4, 48, 168, 296, 320, 232, 112, 32, 4],
        ))


if __name__ == "__main__":
    unittest.main()
