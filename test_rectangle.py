"""Static geometry of the rectangle proof, including its limiting sizes."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from go_algebra import Board, Diagram, move_report, permutation, play_once
from go_formats import export_sgf, verify_bundle
from go_web import preview
from go_rectangle import rectangle_plans, rows, verify_rectangle


def chamber(height=7, width=5, color="X"):
    size = max(height, width) + 2
    wall = color * size
    inside = color + "." * width + color * (size - width - 1)
    board = Board.parse("\n".join([wall] + [inside] * height + [wall] * (size - height - 1)))
    return Diagram(board, board.component(0), color)


def frame_for(board, h, d):
    return board.size + 1, h * board.size + 1, board.size + d


class RectanglePlans(unittest.TestCase):
    def test_report_verifies_without_generating_an_opposing_position(self):
        d = chamber()
        with patch("go_algebra.play_once", wraps=play_once) as plays:
            report = move_report(d)
            self.assertEqual(report["status"], "PROVEN_RECTANGLE_MOVE")
            with patch("go_rectangle.rectangle_plans", side_effect=AssertionError("Regenerated plan")):
                self.assertEqual(verify_bundle(report, d)["claims_verified"], 4)
            self.assertTrue(plays.called)
            self.assertEqual({c.args[0] for c in plays.call_args_list}, {d})
        proof = report["moves"][0]
        self.assertEqual(proof["frame"], ["B8", "B2", "F8"])
        grid = preview(d, proof)["rectangle"]
        self.assertEqual(grid[0][1], proof["move"])
        self.assertEqual((len(grid), len(grid[0])), (7, 5))
        sgf = export_sgf(d, report)
        self.assertEqual(sgf.count(";B["), 4)
        self.assertNotIn(";W[", sgf)
        self.assertIn("B8 toward B2, across to F8", sgf)

    def test_reject_altered_frames_and_stronger_status(self):
        d = chamber()
        for frame in (None, [], ["B8", "B2", "F2"], ["B8", "B3", "F8"],
                      ["B8", "F8", "B2"], ["B8", "B2", 0]):
            report = move_report(d)
            report["moves"][0]["frame"] = frame
            with self.subTest(frame=frame), self.assertRaises(ValueError):
                verify_bundle(report, d)
        for status in ("PROVEN_LIVE_MOVE", "PROVEN_STRIP_MOVE", "PROVEN_FOUR_GATE_MOVE"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                verify_bundle(dict(move_report(d), status=status), d)

    def test_all_chamber_sizes_without_move_simulation(self):
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            for h in range(5, 24):
                for d in range(3, 24):
                    with self.subTest(height=h, width=d):
                        diagram = chamber(h, d)
                        board = diagram.board
                        plans = rectangle_plans(diagram)
                        count = 8 if min(h, d) >= 6 or h == d == 5 else 4
                        if d == 3:
                            count = 2
                        self.assertEqual(len(plans), 0 if (h, d) == (5, 3) else count)
                        frame = frame_for(board, h, d)
                        points = rows(board, frame)
                        self.assertEqual((len(points), len(points[0])), (h, d))
                        allowed = h >= 6 or d in (4, 5)
                        self.assertEqual(verify_rectangle(diagram, points[0][1], frame), allowed)
                        if allowed:
                            self.assertEqual(plans[points[0][1]], frame)

    def test_transport_entire_frame_in_both_colors(self):
        for h, d in ((6, 3), (5, 4), (5, 5), (6, 5), (7, 9)):
            for color in "XO":
                base = chamber(h, d, color)
                original = rectangle_plans(base)
                for symmetry in range(8):
                    diagram = base.transformed(symmetry)
                    mapping = permutation(base.board.size, symmetry)
                    expected = {mapping[x]: tuple(mapping[p] for p in frame)
                                for x, frame in original.items()}
                    # Two mirror frames can give the same opening in
                    # width three. Check every transported witness itself.
                    self.assertEqual(set(rectangle_plans(diagram)), set(expected))
                    for move, frame in expected.items():
                        self.assertTrue(verify_rectangle(diagram, move, frame))

    def test_require_empty_interior_and_all_four_walls_on_one_chain(self):
        base = chamber()
        board = base.board
        move, frame = next(iter(rectangle_plans(base).items()))
        for coordinate, color in (("D5", "O"), ("D5", "X"), ("D9", "."), ("D9", "O")):
            cells = list(board.cells)
            cells[board.point(coordinate)] = color
            changed = Board(board.size, "".join(cells))
            diagram = Diagram(changed, changed.component(0))
            self.assertFalse(verify_rectangle(diagram, move, frame))
        for lines in (
            ["XXXXXXXXX"] + [".....XXXX"] * 7 + ["XXXXXXXXX"],
            [".XXXXX.XX"] + ["X.....XXX"] * 7 + ["XXXXXXXXX"],
        ):
            other = Board.parse("\n".join(lines))
            self.assertFalse(rectangle_plans(Diagram(other, other.component(other.point("A1")))))

    def test_history_applies_to_the_entire_chamber_and_ko_to_the_opening(self):
        diagram = chamber()
        board = diagram.board
        plans = rectangle_plans(diagram)
        move, frame = next(iter(plans.items()))
        restricted = replace(diagram, ko=move)
        self.assertEqual(set(rectangle_plans(restricted)), set(plans) - {move})
        self.assertFalse(verify_rectangle(restricted, move, frame))
        for color, allowed in (("X", False), ("O", True)):
            past = list(board.cells)
            past[board.point("D5")] = color
            restricted = replace(diagram, forbidden=frozenset({"".join(past)}))
            self.assertEqual(bool(rectangle_plans(restricted)), allowed)
            self.assertEqual(verify_rectangle(restricted, move, frame), allowed)

    def test_wrong_target_turn_move_or_corner_triple(self):
        base = chamber()
        move, frame = next(iter(rectangle_plans(base).items()))
        start, end, across = frame
        for other in (replace(base, target=frozenset()), replace(base, to_play="O")):
            self.assertFalse(rectangle_plans(other))
            self.assertFalse(verify_rectangle(other, move, frame))
        self.assertFalse(verify_rectangle(base, start, frame))
        self.assertFalse(verify_rectangle(base, float(move), frame))
        for forged in ((), None, list(frame), (True, end, across), (-1, end, across),
                       (start, end, 999), (start, end, end), (start, end + 1, across),
                       (start, end, across - 1), (start, across, end)):
            self.assertFalse(verify_rectangle(base, move, forged))
        with patch("go_rectangle.rectangle_plans", side_effect=AssertionError("Unexpected solve")):
            self.assertTrue(verify_rectangle(base, move, frame))


class RectangleGeometry(unittest.TestCase):
    def assert_pocket(self, board, wall, pocket):
        self.assertTrue(pocket.isdisjoint(wall))
        self.assertLessEqual(board.boundary(pocket), wall)
        self.assertLessEqual(pocket, board.boundary(wall))

    def test_short_prefix_reserves_and_the_only_overlapping_corners(self):
        for h, d in ((5, 4), (5, 5), (6, 4), (6, 5), (7, 5), (23, 23)):
            diagram = chamber(h, d)
            board = diagram.board
            g = rows(board, frame_for(board, h, d))
            for length in range(1, min(h - 2, 4) + 1):
                wall = diagram.target | {row[1] for row in g[:length]} | {g[length][0]}
                self.assert_pocket(board, wall, {row[0] for row in g[:length]})
                top = (g[0][:1:-1], g[1][:1:-1])
                right = tuple(tuple(row[c] for row in reversed(g)) for c in (-1, -2))
                bottom = (g[-1][::-1], g[-2][::-1])
                left = tuple(tuple(row[c] for row in g[:length:-1]) for c in (0, 1))
                footprints = []
                for edge, backing in (top, right, bottom, left):
                    self.assertIn(backing[0], board.boundary(wall))
                    self.assertTrue(set(edge).isdisjoint(wall))
                    self.assertLessEqual(set(backing) & wall, {backing[-1]})
                    self.assert_pocket(board, wall | set(backing), set(edge))
                    footprints.append((set(edge) | set(backing)) - wall)
                top_cells, right_cells, bottom_cells, left_cells = footprints
                self.assertFalse(top_cells & (bottom_cells | left_cells))
                self.assertFalse(right_cells & left_cells)
                self.assertEqual(top_cells & right_cells, set(g[0][-2:] + g[1][-2:]))
                self.assertLessEqual(bottom_cells & left_cells, set(g[-1][:2] + g[-2][:2]))

    def test_all_corner_closures_and_the_detached_connection_route(self):
        for h, d in ((5, 4), (5, 5), (6, 5), (7, 6), (7, 23)):
            diagram = chamber(h, d)
            board = diagram.board
            g = rows(board, frame_for(board, h, d))
            w, v, u = g[0][-3:]
            inner, upper, end = g[1][-3:]
            escape, backing, _ = g[2][-3:]
            edge = {row[-1] for row in g[2:]}
            for length in range(1, min(h - 2, 4) + 1):
                wall = diagram.target | {row[1] for row in g[:length]} | {g[length][0]}
                wall |= {row[-2] for row in g[2:]}
                self.assert_pocket(board, wall | {end}, edge)
                self.assert_pocket(board, wall | {upper, u}, edge | {end})
                self.assert_pocket(board, wall | {upper, v}, edge | {end, u})
                self.assert_pocket(board, wall | {upper, w}, edge | {end, u, v})
                self.assert_pocket(board, wall | {inner, w}, edge | {end, u, v, upper})
                self.assert_pocket(board, wall | {inner, v}, edge | {end, u, upper})
                if d == 4:
                    self.assertIn(w, wall)
                    continue
                self.assertIn(escape, board.boundary({backing}))
                self.assertIn(escape, board.boundary({inner}))
                self.assertIn(g[0][1], wall)
                self.assertEqual(g[1][1] in wall, length >= 2)
                for c in range(d - 4, 1, -1):
                    self.assertLessEqual({g[0][c], g[1][c-1]}, board.boundary({g[1][c]}))
                    self.assertIn(g[0][c], board.boundary(wall))

    def test_five_rows_after_the_four_cell_cap(self):
        for d in (4, 5):
            diagram = chamber(5, d)
            board = diagram.board
            g = rows(board, frame_for(board, 5, d))
            wall = diagram.target | {row[1] for row in g[:4]} | {g[4][0]}
            rest = {p for row in g for p in row[2:]} | {g[4][1]}
            if d == 4:
                self.assert_pocket(board, wall, rest)
                continue
            self.assert_pocket(board, wall | set(g[3][2:]), set(g[4][1:]))
            center, a, b = g[2][3], g[2][2], g[2][4]
            self.assertLessEqual({a, b}, board.boundary(wall) & board.boundary({center}))
            self.assertLessEqual(rest - {center}, board.boundary(wall | {center}))

    def test_width_three_pairs_cover_every_remaining_row(self):
        for h in range(6, 24):
            diagram = chamber(h, 3)
            board = diagram.board
            g = rows(board, frame_for(board, h, 3))
            for length in range(1, 5):
                wall = diagram.target | {row[1] for row in g[:length]} | {g[length][0]}
                self.assert_pocket(board, wall | {g[length][2]}, {row[2] for row in g[:length]})
                pairs = [(row[0], row[2]) for row in g[length+1:-1]]
                ports = {p for pair in pairs for p in pair}
                self.assertEqual(len(ports), 2 * len(pairs))
                self.assertLessEqual(ports, board.boundary(wall))
                for side in (0, 1):
                    secured = wall | {pair[side] for pair in pairs}
                    rest = {p for row in g for p in row} - secured
                    self.assertLessEqual(rest, board.boundary(secured))


if __name__ == "__main__":
    unittest.main()
