"""Static checks of the straight-strip strategy for one or two eyes."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from go_algebra import Board, Diagram, move_report, permutation, play_once, target_chain
from go_formats import export_sgf, verify_bundle
from go_strip import strip_plans, verify_strip


EYE = ["X" * 9] + ["X.......X"] * 5 + ["X" * 9, "X.XXXXXXX", "X" * 9]
BAYS = (["X" * 13] + ["X.....X.....X"] * 3 + ["X...........X"] * 5
        + ["X.....X.....X"] * 3 + ["X" * 13])


def puzzle(rows, color="X"):
    board = Board.parse("\n".join(rows).replace("X", color))
    return Diagram(board, board.component(0), color)


def changed(diagram, point, stone):
    board = diagram.board
    cells = list(board.cells)
    cells[board.point(point)] = stone
    other = Board(board.size, "".join(cells))
    return Diagram(other, other.component(0), diagram.to_play)


class StripProofs(unittest.TestCase):
    def test_claims_only_check_openings_and_do_not_rebuild_plans(self):
        for rows in (EYE, BAYS):
            d = puzzle(rows)
            with patch("go_algebra.play_once", wraps=play_once) as plays:
                report = move_report(d)
                self.assertEqual(report["status"], "PROVEN_STRIP_MOVE")
                with patch("go_strip.strip_plans", side_effect=AssertionError("Rebuilt plan")):
                    self.assertEqual(verify_bundle(report, d)["claims_verified"], 12 if rows == BAYS else 8)
                self.assertTrue(plays.called)
                self.assertEqual({c.args[0] for c in plays.call_args_list}, {d})
            sgf = export_sgf(d, report)
            self.assertIn("First strip", sgf)
            self.assertEqual("Reserve 3" in sgf, rows == BAYS)
            self.assertNotIn(";W[", sgf)

    def test_report_must_preserve_the_order_and_independence_of_strips(self):
        d = puzzle(BAYS)
        for bad in ("reverse", "swap", "overlap", "omit", "spurious", "status", "malformed"):
            report = move_report(d)
            proof = report["moves"][0]
            rows = proof["strips"]
            if bad == "reverse":
                rows[0]["edge"].reverse()
            elif bad == "swap":
                rows[0], rows[2] = rows[2], rows[0]
            elif bad == "overlap":
                rows[2] = rows[1]
            elif bad == "omit":
                del rows[1:]
            elif bad == "spurious":
                proof["eyespace"] = ["B12"]
            elif bad == "status":
                report["status"] = "PROVEN_LIVE_MOVE"
            else:
                rows[1]["backing"] = ["A1", 1]
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                verify_bundle(report, d)

    def test_all_orientations_and_colors_without_playing_a_move(self):
        for rows, count, names in (
            (EYE, 1, "C8 G8 B7 H7 B5 H5 C4 G4"),
            (BAYS, 4, "C12 L12 B11 F11 H11 M11 B3 F3 H3 M3 C2 L2"),
        ):
            for color in "XO":
                base = puzzle(rows, color)
                with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
                    original = strip_plans(base)
                    self.assertEqual({base.board.coord(p) for p in original}, set(names.split()))
                    for symmetry in range(8):
                        diagram = base.transformed(symmetry)
                        mapping = permutation(base.board.size, symmetry)
                        plans = strip_plans(diagram)
                        self.assertEqual(set(plans), {mapping[p] for p in original})
                        for move, plan in original.items():
                            tail = rows == BAYS and base.board.coord(move) in {"C12", "L12", "C2", "L2"}
                            self.assertEqual(len(plan), 3 if tail else count)
                            transported = tuple(tuple(tuple(mapping[p] for p in row) for row in strip)
                                                for strip in plan)
                            self.assertTrue(verify_strip(diagram, mapping[move], transported))
                            self.assertTrue(verify_strip(diagram, mapping[move], plans[mapping[move]]))

    def test_every_prefix_has_a_closing_point_or_a_complete_boundary(self):
        for diagram in (puzzle(EYE), puzzle(BAYS), changed(puzzle(BAYS), "B12", "O")):
            board, target = diagram.board, target_chain(diagram)
            for plan in strip_plans(diagram).values():
                for edge, backing in plan:
                    self.assertTrue(set(edge[1:]) <= target.liberties)
                    self.assertIn(backing[0], target.liberties)
                    for size in range(1, len(edge) + 1):
                        prefix = frozenset(edge[:size])
                        occupied = target.stones.union(backing[:size])
                        closure = set(edge[size:size + 1])
                        self.assertEqual(board.boundary(prefix) - occupied, closure)
                        self.assertTrue(prefix <= board.boundary(occupied))
                        if closure:
                            liberties = board.empty_in(board.boundary(occupied))
                            self.assertNotIn(backing[size], closure)
                            self.assertTrue(closure | {backing[size]} <= liberties)

    def test_invaded_opening_and_all_three_invaded_reserves(self):
        for color, opponent in (("X", "O"), ("O", "X")):
            for starts, openings in (
                ("B12", "C12 L12 B11 H11 M11 B3 F3 H3 M3 L2"),
                ("B12 H12 B2 H2", "L12 B11 H11 B3 H3 L2"),
            ):
                diagram = puzzle(BAYS, color)
                for name in starts.split():
                    diagram = changed(diagram, name, opponent)
                with self.subTest(color=color, starts=starts):
                    report = move_report(diagram)
                    self.assertEqual(report["status"], "PROVEN_STRIP_MOVE")
                    self.assertCountEqual([m["move"] for m in report["moves"]], openings.split())
                    self.assertEqual(verify_bundle(report, diagram)["claims_verified"], len(openings.split()))
                    for move in report["moves"]:
                        tail = move["move"] in {"C12", "L12", "L2"}
                        self.assertEqual(len(move["strips"]), 3 if tail else 4)
                        endpoints = {s["edge"][0] for s in move["strips"]}
                        cells = [p for s in move["strips"] for p in s["edge"] + s["backing"]]
                        self.assertTrue(set(starts.split()).intersection(cells) <= endpoints)
                        if not tail:
                            self.assertTrue(set(starts.split()) <= endpoints)
                        self.assertEqual(len(cells), len(set(cells)))

    def test_two_point_invaded_edge_has_two_distinct_liberties_after_opening(self):
        diagram = puzzle(["XXXXXX", "XO...X", "X....X", "XX...X", "X.X..X", "XXXXXX"])
        board = diagram.board
        move = board.point("C5")
        plan = strip_plans(diagram)[move]
        edge, backing = plan[0]
        self.assertEqual([board.coord(p) for p in edge], ["B5", "B4"])
        self.assertEqual([board.coord(p) for p in backing], ["C5", "C4"])
        self.assertNotIn(backing[1], target_chain(diagram).liberties)
        self.assertTrue(verify_strip(diagram, move, plan))
        # B4 is the closing point. If the opponent extends there, C4
        # remains a liberty and is also the only exit for both invaders.
        extended = diagram.target | {move}
        self.assertTrue({edge[1], backing[1]} <= board.empty_in(board.boundary(extended)))
        self.assertEqual(board.boundary(frozenset(edge)) - extended, {backing[1]})
        self.assertEqual(board.boundary(frozenset({edge[0]})) - extended, {edge[1]})

    def test_two_reserves_and_a_short_or_long_first_eye(self):
        # A run of n columns with two separate reserves along the top.
        for n in range(4, 12):
            for invaded in (False, True):
                rows = (BAYS[:9] + ["X" + "." * n + "X" * (12 - n)] * 3 + BAYS[-1:])
                diagram = puzzle(rows)
                if invaded:
                    diagram = changed(diagram, "B2", "O")
                board, target = diagram.board, target_chain(diagram)
                move = board.point("B3")
                limit = 4 if invaded else 5
                plans = strip_plans(diagram)
                self.assertEqual(move in plans, n >= limit + 1)
                if move not in plans:
                    continue
                plan = plans[move]
                self.assertEqual(len(plan), 3)
                self.assertTrue(verify_strip(diagram, move, plan))
                edge, backing = plan[0]
                self.assertIn(backing[-1], target.liberties)
                for t in range(1, n + 1):
                    if t < limit:
                        tail = frozenset(edge[t + 1:])
                        self.assertTrue(tail)
                        wall = target.stones.union(backing[t + 1:], {edge[t]})
                        self.assertTrue(board.boundary(tail) <= wall)
                    else:
                        path = edge[int(not invaded):t]
                        self.assertGreaterEqual(len(path[1:-1]), 2)
                if n == 5:
                    self.assertFalse(verify_strip(changed(diagram, "B2", "."), move, plan))
                # The full strip still has its end cap, but taking the
                # far backing point first would no longer attach to T.
                if n == 6:
                    self.assertFalse(verify_strip(changed(diagram, "H3", "."), move, plan))

    def test_only_first_opposing_edge_stone_is_allowed(self):
        base = puzzle(EYE)
        diagram = changed(base, "B8", "O")
        move = diagram.board.point("C8")
        plan = strip_plans(diagram)[move]
        for point in ("B7", "B4", "C7", "C4"):
            blocked = changed(diagram, point, "O")
            self.assertFalse(verify_strip(blocked, move, plan))
            self.assertNotIn(move, strip_plans(blocked))
        self.assertFalse(verify_strip(changed(base, "B8", "X"), move, plan))
        # The first edge cell never receives a friendly move in this strategy.
        past = changed(base, "B8", "X").board.cells
        self.assertTrue(verify_strip(replace(diagram, forbidden=frozenset({past})), move, plan))
        atari = puzzle(["XXXXX", "XOOOX", "XOOOX", "XOO.X", "XXXXX"])
        self.assertEqual(len(target_chain(atari).liberties), 1)
        self.assertFalse(strip_plans(atari))

    def test_missing_eye_end_cap_or_free_row(self):
        base = puzzle(EYE)
        move = base.board.point("C8")
        plan = strip_plans(base)[move]
        edge, backing = plan[0]
        self.assertEqual([base.board.coord(p) for p in edge], "B8 B7 B6 B5 B4".split())
        self.assertEqual([base.board.coord(p) for p in backing], "C8 C7 C6 C5 C4".split())
        for point, stone in (("B2", "X"), ("B9", "."), ("B3", "."),
                             ("A6", "."), ("B6", "O"), ("C6", "O")):
            diagram = changed(base, point, stone)
            with self.subTest(point=point):
                self.assertFalse(verify_strip(diagram, move, plan))
                self.assertNotIn(move, strip_plans(diagram))

    def test_three_disjoint_reserves_are_required_without_an_existing_eye(self):
        diagram = puzzle(BAYS)
        move = diagram.board.point("B11")
        plan = strip_plans(diagram)[move]
        self.assertEqual(len(plan), 4)
        for forged in (plan[:1], plan[:2], plan[:3], plan[:3] + plan[1:2], plan[::-1]):
            self.assertFalse(verify_strip(diagram, move, forged))
        # Removing a cap connects two top bays into a single long strip.
        broken = changed(diagram, "G12", ".")
        self.assertFalse(verify_strip(broken, move, plan))
        self.assertNotIn(move, strip_plans(broken))
        self.assertFalse(strip_plans(puzzle(["X" * 9] + ["X.......X"] * 7 + ["X" * 9])))

    def test_ko_and_history_guard_every_possible_friendly_placement(self):
        for rows, opening, points in ((EYE, "C8", ("C8", "B7", "B4", "C5")),
                                      (BAYS, "B11", ("D12", "K11", "J2", "E3"))):
            diagram = puzzle(rows)
            move = diagram.board.point(opening)
            plan = strip_plans(diagram)[move]
            prohibited = replace(diagram, ko=move)
            self.assertNotIn(move, strip_plans(prohibited))
            self.assertFalse(verify_strip(prohibited, move, plan))
            for point in points:
                for color in "XO":
                    past = list(diagram.board.cells)
                    past[diagram.board.point(point)] = color
                    restricted = replace(diagram, forbidden=frozenset({"".join(past)}))
                    with self.subTest(point=point, color=color):
                        self.assertEqual(verify_strip(restricted, move, plan), color == "O")

    def test_board_edges_as_caps_and_long_strips(self):
        # The target caps B24 on the left. The right board edge caps Z24.
        rows = (["X" * 25] + ["X" + "." * 24] * 4 + ["X" * 25, "X." + "X" * 23]
                + ["X" * 25] * 18)
        diagram = puzzle(rows)
        move = diagram.board.point("B23")
        plan = strip_plans(diagram)[move]
        self.assertEqual(len(plan[0][0]), 24)
        self.assertTrue(verify_strip(diagram, move, plan))

    def test_other_region_must_be_vital_even_if_invaded(self):
        rows = ["X" * 11] + ["X.........X"] * 5 + ["X" * 11]
        invaded = rows + ["X" * 11, "XO.XXXXXXXX", "X" * 11, "X" * 11]
        diagram = puzzle(invaded)
        move = diagram.board.point("C10")
        plan = strip_plans(diagram)[move]
        self.assertTrue(verify_strip(diagram, move, plan))
        # The center of the 3x3 region does not touch the target.
        nonvital = puzzle(rows + ["X...XXXXXXX"] * 3 + ["X" * 11])
        self.assertFalse(verify_strip(nonvital, move, plan))

    def test_malformed_witnesses_and_wrong_turn(self):
        diagram = puzzle(EYE)
        move = diagram.board.point("C8")
        plan = strip_plans(diagram)[move]
        edge, backing = plan[0]
        for forged in (None, (), (None,), ((edge, backing[:-1]),), ((edge[::-1], backing),),
                       ((edge, (True,) + backing[1:]),), ((edge[:1], backing[:1]),),
                       (((-5,) + edge[1:], backing),), ((edge, (999,) + backing[1:]),)):
            self.assertFalse(verify_strip(diagram, move, forged))
        for bad in (replace(diagram, to_play="O"), Diagram(diagram.board)):
            self.assertFalse(strip_plans(bad))
            self.assertFalse(verify_strip(bad, move, plan))


if __name__ == "__main__":
    unittest.main()
