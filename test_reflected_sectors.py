"""Test the response advertised by every reflected zone on a fresh setup."""

import unittest
from dataclasses import replace

from audit_rectangles import chamber
from go_algebra import move_report
from go_first_attack import protected, reserve, responses, sectors, verify_reserve, verify_response
from go_formats import verify_bundle
from go_rectangle import rows, verify_rectangle
from go_web import preview
from test_first_attack import box, setup


class ReflectedSectors(unittest.TestCase):
    widths = (4, 5)

    def test_all_quadrants_agree_with_the_advertised_opening(self):
        for w in self.widths:
            for h in range(5, 24):
                d = chamber(h, w, "O")
                frame = reserve(d)
                self.assertIsNotNone(frame)
                grid = rows(d.board, frame)
                covered = set()
                for zone in sectors(d, frame):
                    mapped = box(d.board, zone["from"], zone["to"])
                    self.assertTrue(covered.isdisjoint(mapped))
                    covered.update(mapped)
                    oriented = tuple(d.board.point(p) for p in zone["frame"])
                    opening = d.board.point(zone["response"])
                    self.assertNotIn(opening, mapped)
                    for p in mapped:
                        puzzle = setup(replace(d, to_play="X"), white=[p])
                        check = verify_response if p in protected(grid) else verify_rectangle
                        with self.subTest(shape=(h, w), stone=p, zone=zone):
                            self.assertTrue(check(puzzle, opening, oriented))
                self.assertEqual(covered, set(d.board.components(".")[0]))

    def test_all_single_intruders_on_the_smallest_diagrams(self):
        for width in self.widths:
            for height in (5, 6):
                d = chamber(height, width)
                for p in d.board.components(".")[0]:
                    puzzle = setup(d, white=[p])
                    with self.subTest(shape=(height, width), intruder=d.board.coord(p)):
                        report = move_report(puzzle)
                        self.assertTrue(verify_bundle(report, expected=puzzle)["valid"])
                        self.assertTrue(report["moves"])
                        for proof in report["moves"]:
                            if proof["rule"] == "rectangle-response":
                                self.assertEqual(preview(puzzle, proof)["intruder"], d.board.coord(p))

    def test_history_is_required_exactly_on_the_protected_points(self):
        for width in self.widths:
            d = chamber(9, width, "O")
            frame = reserve(d)
            grid = rows(d.board, frame)
            required = protected(grid)
            for p in d.board.components(".")[0]:
                past = setup(d, black=[p]).board.cells
                old = replace(d, forbidden=frozenset({past}))
                self.assertEqual(verify_reserve(old, frame), p not in required)
            # Reversing the two axes would turn the initial march across the short side.
            start, end, across = frame
            self.assertFalse(verify_reserve(d, (start, across, end)))
            both = setup(replace(d, to_play="X"), white=[grid[0][0], grid[-1][-1]])
            self.assertFalse(responses(both))

    def test_occupied_unprotected_center_in_landscape_orientation(self):
        d = chamber(5, 9, "O")
        occupied = setup(d, white=[d.board.point("F8")])
        frame = reserve(occupied)
        self.assertIsNotNone(frame)
        self.assertEqual(len(rows(d.board, frame)), 9)
        self.assertTrue(verify_bundle(move_report(occupied), expected=occupied)["valid"])
