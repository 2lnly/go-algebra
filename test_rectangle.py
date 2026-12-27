"""Static geometry of the rectangle proof, including its limiting sizes."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from go_algebra import Board, Diagram, move_report, permutation, play_once
from go_formats import export_sgf, verify_bundle
from go_web import preview
from go_rectangle import ends_at_edge, rectangle_plans, required_points, rows, verify_rectangle


def chamber(height=7, width=5, color="X"):
    size = max(height, width) + 2
    wall = color * size
    inside = color + "." * width + color * (size - width - 1)
    board = Board.parse("\n".join([wall] + [inside] * height + [wall] * (size - height - 1)))
    return Diagram(board, board.component(0), color)


def frame_for(board, h, d):
    return board.size + 1, h * board.size + 1, board.size + d


def edge_chamber(height, color="X"):
    size = max(5, height + 1)
    wall = color * size
    inside = color + "..." + color * (size - 4)
    board = Board.parse("\n".join([wall] * (size - height) + [inside] * height))
    return Diagram(board, board.component(0), color)


class RectanglePlans(unittest.TestCase):
    def test_recognize_and_explain_a_real_board_edge(self):
        d = edge_chamber(7)
        report = move_report(d)
        self.assertTrue(verify_bundle(report, d)["valid"])
        proof, = report["moves"]
        self.assertEqual(proof["frame"], ["B7", "B1", "D7"])
        self.assertEqual(proof["move"], "C7")
        self.assertIn("board edge", proof["reason"])
        self.assertTrue(preview(d, proof)["board_edge"])
        reversed_frame = ["B1", "B7", "D1"]
        proof.update(frame=reversed_frame, move="C1")
        with self.assertRaises(ValueError):
            verify_bundle(report, d)

    def test_editor_only_marks_required_points(self):
        d = chamber(9, 9)
        cells = list(d.board.cells)
        for row in range(3, 8):
            for col in range(3, 8):
                cells[row * 11 + col] = "O"
        d = replace(d, board=Board(11, "".join(cells)))
        proof = move_report(d)["moves"][0]
        view = preview(d, proof)
        self.assertEqual(len(view["required"]), 56)
        self.assertEqual(set(view["required"]),
                         {d.board.coord(i) for i, cell in enumerate(cells) if cell == "."})
        self.assertIn("56 points", proof["reason"])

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

    def test_require_empty_strips_and_four_walls_on_one_chain(self):
        base = chamber()
        board = base.board
        move, frame = next(iter(rectangle_plans(base).items()))
        for coordinate, color in (("E5", "O"), ("C5", "X"), ("D9", "."), ("D9", "O")):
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

    def test_history_applies_to_the_strips_and_ko_to_the_opening(self):
        diagram = chamber()
        board = diagram.board
        plans = rectangle_plans(diagram)
        move, frame = next(iter(plans.items()))
        restricted = replace(diagram, ko=move)
        self.assertEqual(set(rectangle_plans(restricted)), set(plans) - {move})
        self.assertFalse(verify_rectangle(restricted, move, frame))
        for color, allowed in (("X", False), ("O", True)):
            past = list(board.cells)
            past[board.point("E5")] = color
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


class OccupiedCore(unittest.TestCase):
    def test_exact_empty_and_history_requirements_for_each_point(self):
        for h, d in ((6, 3), (6, 4), (5, 5), (6, 5), (9, 9)):
            base = chamber(h, d)
            frame = frame_for(base.board, h, d)
            grid = rows(base.board, frame)
            move = grid[0][1]
            required = required_points(grid)
            for i, row in enumerate(grid, 1):
                for j, p in enumerate(row, 1):
                    allowed = h >= 6 and d >= 5 and 3 <= i <= h-2 and 3 <= j <= d-2
                    with self.subTest(size=(h, d), point=(i, j)):
                        self.assertEqual(p not in required, allowed)
                        cells = list(base.board.cells)
                        cells[p] = "O"
                        occupied = replace(base, board=Board(base.board.size, "".join(cells)))
                        self.assertEqual(verify_rectangle(occupied, move, frame), allowed)
                        cells[p] = "X"
                        changed = Board(base.board.size, "".join(cells))
                        friendly = Diagram(changed, changed.component(0))
                        self.assertEqual(verify_rectangle(friendly, move, frame), allowed)
                        past = replace(base, forbidden=frozenset({"".join(cells)}))
                        self.assertEqual(verify_rectangle(past, move, frame), allowed)
                        self.assertEqual(move in rectangle_plans(past), allowed)

    def test_fully_invaded_core_in_both_colors_and_all_symmetries(self):
        for color in "XO":
            base = chamber(9, 9, color)
            board = base.board
            cells = list(board.cells)
            for row in range(3, 8):
                for col in range(3, 8):
                    cells[row * board.size + col] = "O" if color == "X" else "X"
            occupied = replace(base, board=Board(board.size, "".join(cells)))
            original = rectangle_plans(base)
            self.assertEqual(len(original), 8)
            for symmetry in range(8):
                diagram = occupied.transformed(symmetry)
                mapping = permutation(board.size, symmetry)
                expected = {mapping[p] for p in original}
                plans = rectangle_plans(diagram)
                self.assertEqual(set(plans), expected)
                for move, frame in plans.items():
                    self.assertEqual(len(required_points(rows(diagram.board, frame))), 56)
                    self.assertTrue(verify_rectangle(diagram, move, frame))
            report = move_report(occupied)
            self.assertEqual(report["status"], "PROVEN_RECTANGLE_MOVE")
            self.assertEqual(verify_bundle(report, expected=occupied)["claims_verified"], 8)

    def test_mixed_islands_isolated_vacancy_and_unrelated_history(self):
        diagram = chamber(9, 9)
        board = diagram.board
        cells = list(board.cells)
        past = list(board.cells)
        for row in range(3, 8):
            for col in range(3, 8):
                p = row * board.size + col
                cells[p] = "O" if row < 5 else "X"
                past[p] = "X"
        center = board.point("F6")
        cells[center] = "."
        mixed = replace(diagram, board=Board(board.size, "".join(cells)),
                        forbidden=frozenset({"".join(past)}))
        self.assertEqual(mixed.board.component(center), {center})
        self.assertEqual(rectangle_plans(mixed), rectangle_plans(diagram))
        for move, frame in rectangle_plans(diagram).items():
            self.assertTrue(verify_rectangle(mixed, move, frame))
        past[board.point("C6")] = "X"
        self.assertFalse(rectangle_plans(replace(mixed, forbidden=frozenset({"".join(past)}))))


class ThreeWideEdge(unittest.TestCase):
    def test_every_height_and_orientation_with_only_one_opening(self):
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            for height in range(2, 25):
                for color in "XO":
                    base = edge_chamber(height, color)
                    board = base.board
                    frame = tuple(board.point(p) for p in (f"B{height}", "B1", f"D{height}"))
                    opening = board.point(f"C{height}")
                    self.assertEqual(rectangle_plans(base), {opening: frame})
                    for symmetry in range(8):
                        diagram = base.transformed(symmetry)
                        mapping = permutation(board.size, symmetry)
                        witness = tuple(mapping[p] for p in frame)
                        move = mapping[opening]
                        self.assertEqual(set(rectangle_plans(diagram)), {move})
                        grid = rows(diagram.board, witness)
                        self.assertTrue(ends_at_edge(diagram.board, grid))
                        self.assertEqual((len(grid), len(grid[0])), (height, 3))
                        self.assertTrue(verify_rectangle(diagram, move, witness))
                        reverse = grid[-1][0], grid[0][0], grid[-1][-1]
                        self.assertFalse(ends_at_edge(diagram.board, rows(diagram.board, reverse)))
                        self.assertFalse(verify_rectangle(diagram, grid[-1][1], reverse))

    def test_edge_report_and_history_through_the_last_middle_point(self):
        diagram = edge_chamber(7)
        board = diagram.board
        move = board.point("C7")
        with patch("go_algebra.play_once", wraps=play_once) as play:
            report = move_report(diagram)
            self.assertEqual(report["status"], "PROVEN_RECTANGLE_MOVE")
            self.assertEqual([m["move"] for m in report["moves"]], ["C7"])
            self.assertEqual(report["moves"][0]["frame"], ["B7", "B1", "D7"])
            self.assertEqual(verify_bundle(report, diagram)["claims_verified"], 1)
            self.assertTrue(all(call.args[0] == diagram for call in play.call_args_list))
        frame = rectangle_plans(diagram)[move]
        self.assertFalse(rectangle_plans(replace(diagram, ko=move)))
        for color in "XO":
            past = list(board.cells)
            past[board.point("C1")] = color
            d = replace(diagram, forbidden=frozenset({"".join(past)}))
            self.assertEqual(verify_rectangle(d, move, frame), color == "O")
            self.assertEqual(bool(rectangle_plans(d)), color == "O")

    def test_both_long_sides_and_the_starting_cap_must_be_real_target_stones(self):
        for lines in (
            ["XXXXX"] + ["...XX"] * 4,         # second board edge on the left
            ["XXXXX"] + ["X...."] * 4,         # too wide and missing a wall
            ["XXXXXXXX"] + ["X....XXX"] * 7,   # width four with only three walls
            ["XXXXXXXX"] + ["X...XXXX"] * 3 + ["X.O.XXXX"] + ["X...XXXX"] * 3,
        ):
            board = Board.parse("\n".join(lines))
            self.assertFalse(rectangle_plans(Diagram(board, board.component(0))))
        fully_enclosed = chamber(7, 3)
        for frame in rectangle_plans(fully_enclosed).values():
            self.assertFalse(ends_at_edge(fully_enclosed.board, rows(fully_enclosed.board, frame)))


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
            required = required_points(g)
            edge = {row[-1] for row in g[2:]}
            for length in range(1, min(h - 2, 4) + 1):
                wall = diagram.target | {row[1] for row in g[:length]} | {g[length][0]}
                wall |= {row[-2] for row in g[2:]}
                self.assert_pocket(board, wall | {end}, edge)
                self.assert_pocket(board, wall | {upper, u}, edge | {end})
                self.assert_pocket(board, wall | {upper, v}, edge | {end, u})
                self.assert_pocket(board, wall | {upper, w}, edge | {end, u, v})
                self.assert_pocket(board, wall | {inner, w}, edge | {end, u, v, upper})
                if d == 4:
                    self.assertIn(w, wall)
                    continue
                self.assertIn(g[0][1], wall)
                self.assertEqual(g[1][1] in wall, length >= 2)
                # Every possible top cap closes the whole right edge,
                # V, and the top row strictly to the right of that cap.
                for c in range(1, d - 2):
                    cap = g[0][c]
                    connection = set(g[1][c:d-2]) | {cap}
                    pocket = edge | {end, upper} | set(g[0][c+1:])
                    self.assertLessEqual(connection | pocket, required)
                    self.assert_pocket(board, wall | connection, pocket)
                    if c >= 2:
                        choices = {cap, g[1][c-1]}
                        self.assertLessEqual(choices, board.boundary({g[1][c]}))
                        self.assertLessEqual(choices, required)
                        self.assertIn(cap, board.boundary(wall))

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

    def test_width_three_at_the_edge_includes_the_bottom_pair(self):
        for h in range(2, 25):
            diagram = edge_chamber(h)
            board = diagram.board
            grid = rows(board, next(iter(rectangle_plans(diagram).values())))
            for length in range(1, h + 1):
                wall = diagram.target | {row[1] for row in grid[:length]}
                if length < h:
                    wall |= {grid[length][0]}
                self.assert_pocket(board, wall, {row[0] for row in grid[:length]})
                if length == h:
                    self.assert_pocket(board, wall, {row[2] for row in grid})
                    continue
                self.assert_pocket(board, wall | {grid[length][2]},
                                   {row[2] for row in grid[:length]})
                residual = {p for row in grid for p in row} - wall - {r[0] for r in grid[:length]}
                pairs = [(row[0], row[2]) for row in grid[length+1:]]
                ports = {p for pair in pairs for p in pair}
                self.assertEqual(len(ports), 2 * (h - length - 1))
                self.assertLessEqual(ports, board.boundary(wall))
                self.assertEqual(residual - board.boundary(wall), {r[1] for r in grid[length+1:]})
                self.assertEqual(len(residual) - 2 - 2 * len(pairs), h - 1)
                for left, right in pairs:
                    self.assertIn(left + 1, board.boundary({left}) & board.boundary({right}))


if __name__ == "__main__":
    unittest.main()
