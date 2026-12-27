"""Static checks for the bridge construction in a walled 4×4 room."""

import unittest

from test_diagonal_geometry import CLEAR, FRAMES, ROOM, WALL, components, neighbors
from test_flank_geometry import OPTIONAL, coverage


REQUIRED = "fcgbjPhle"


def closures():
    """Each friendly set and one of its enclosed pockets."""
    for base, pocket in (("fcg", "d"), ("fcj", "dg"), ("fgc", "d"), ("fgb", "cd")):
        for cap in "Phl":
            yield base + cap, pocket
    yield "fcPe", "ab"
    yield "fcPh", "abe"
    yield "fgPe", "abcd"
    yield "fgPh", "abcde"


class BridgeGeometry(unittest.TestCase):
    def test_all_terminal_sets_in_each_frame(self):
        for orientation, frame in enumerate(FRAMES):
            clear = frozenset(frame[k] for k in REQUIRED)
            self.assertEqual(ROOM - clear, {frame[k] for k in "adkmniQ"})
            for p in ROOM - clear:
                self.assertTrue(neighbors(p) & clear)
            for labels, pocket in closures():
                with self.subTest(orientation=orientation, closure=labels):
                    additions = frozenset(frame[k] for k in labels)
                    self.assertIn(frame["f"], additions)
                    self.assertLessEqual(additions, clear)
                    chain = WALL | additions
                    self.assertEqual(components(chain), {chain})

                    # Flood through the possible hostile stones as well. Each
                    # of these points must touch the chain if later exposed.
                    rest = ROOM - additions
                    eye = frozenset(frame[k] for k in pocket)
                    self.assertEqual(components(rest), {eye, rest - eye})
                    for p in rest:
                        self.assertTrue(neighbors(p) & chain)

    def test_both_openings_for_each_adjacent_pair_of_hostile_centers(self):
        openings = {}
        for frame in FRAMES:
            self.assertIn(frame["i"], neighbors(frame["Q"]))
            hostile = frozenset((frame["i"], frame["Q"]))
            openings.setdefault(hostile, set()).add(frame["f"])
        centers = {(2, 2), (2, 3), (3, 2), (3, 3)}
        self.assertEqual(len(openings), 4)
        for hostile, choices in openings.items():
            self.assertEqual(choices, centers - hostile)

    def test_bridge_and_combined_coverage_by_invader_count(self):
        bridge = {(ROOM - {f[k] for k in REQUIRED}, f["f"]) for f in FRAMES}
        flank = {(frozenset(f[k] for k in OPTIONAL), f["f"]) for f in FRAMES}
        diagonal = {(ROOM - {f[k] for k in CLEAR}, f["f"]) for f in FRAMES}
        self.assertEqual(len({mask for mask, _ in bridge}), 8)
        self.assertEqual(coverage(bridge), (
            [1, 16, 74, 164, 201, 140, 52, 8],
            [1, 3, 12, 22, 28, 18, 7, 1],
            [4, 36, 128, 240, 260, 164, 56, 8],
        ))
        self.assertEqual(coverage(bridge | flank | diagonal), (
            [1, 16, 100, 284, 389, 316, 154, 40, 4],
            [1, 3, 18, 39, 55, 43, 22, 6, 1],
            [4, 52, 200, 392, 464, 348, 160, 40, 4],
        ))


if __name__ == "__main__":
    unittest.main()
