"""Unordered separator hyperedges and the required response counts."""

import unittest
from dataclasses import replace
from itertools import combinations
from unittest.mock import patch

from go_algebra import Board, Diagram, adjacency, move_report, permutation, play_once, target_chain
from go_double_cut import _responses
from go_formats import export_sgf, verify_bundle
from go_triple_cut import _separators, triple_cuts


RECTANGLE = "XXXXXX X....X X....X X....X XXXXXX XXXXXX"
BRANCHED = "XXXXXXXX XX.XXX.X XX.....X XX.....X XX.....X XX..XXXX XXXXXXXX XXXXXXXX"


def defend(rows=RECTANGLE):
    board = Board.parse(rows.replace(" ", "\n"))
    return Diagram(board, board.component(0))


def choices(diagram, opening):
    board = diagram.board
    return {
        board.coord(y): {board.coord(z) for z in link}
        for y, link in triple_cuts(diagram).get(board.point(opening), {}).items()
    }


def direct_triples(graph, empty, liberties):
    """Independent oracle on the static graph, using one flood per triple."""
    for points in combinations(empty, 3):
        gates = frozenset(points)
        attached = gates & liberties
        for _ in range(2):
            attached |= gates & frozenset().union(*(graph[p] for p in attached))
        if attached != gates:
            continue
        covered = empty & (liberties | frozenset().union(*(graph[p] for p in gates)))
        unseen = set(graph) - gates
        eyes = 0
        while unseen:
            stack = [unseen.pop()]
            valid = True
            while stack:
                point = stack.pop()
                valid &= point in covered
                neighbors = graph[point] & unseen
                unseen -= neighbors
                stack.extend(neighbors)
            eyes += valid
        if eyes >= 2:
            yield gates


class TripleCut(unittest.TestCase):
    def test_strategy_never_plays_a_response_and_rechecks_each_triple(self):
        d = defend(BRANCHED)
        with patch("go_algebra.play_once", wraps=play_once) as apply:
            report = move_report(d)
            self.assertEqual(report["status"], "PROVEN_THREE_GATE_MOVE")
            with patch("go_triple_cut.triple_cuts", side_effect=AssertionError("No regeneration")):
                self.assertEqual(verify_bundle(report, d)["claims_verified"], 5)
            self.assertTrue(apply.called)
            self.assertTrue(all(call.args[0] == d for call in apply.call_args_list))
        self.assertEqual(report["maximum_move_sequence_checked"], 1)
        sgf = export_sgf(d, report)
        self.assertEqual(sgf.count(";B["), 5)
        self.assertNotIn(";W[", sgf)
        self.assertIn("After C6, finish at", sgf)

    def test_forgeries_cannot_overstate_a_conditional_result(self):
        d = defend(BRANCHED)
        for status in ("PROVEN_LIVE_MOVE", "PROVEN_MIAI_MOVE"):
            with self.assertRaises(ValueError):
                verify_bundle({**move_report(d), "status": status}, d)
        for bad in (None, {}, {"C6": ["F4", "F6", "G6"]},
                    {"C6": ["F4", "F6"], "F4": ["C6", "F6", "G6"]},
                    {"C6": ["F4", "F6", "G6"], "F4": ["C6", "F6", "G5"]}):
            report = move_report(d)
            opening = next(m for m in report["moves"] if m["move"] == "G5")
            opening["finishes"] = bad
            with self.assertRaises(ValueError):
                verify_bundle(report, expected=d)

    def test_three_by_four_rectangle_all_colors_and_symmetries(self):
        base = defend()
        original = triple_cuts(base)
        self.assertEqual({base.board.coord(p) for p in original}, {"B4", "E4", "C3", "C5", "D3", "D5"})
        self.assertEqual(choices(base, "B4")["C5"], {"C3", "C4", "D3", "D5", "E4"})
        for color in "XO":
            cells = base.board.cells
            if color == "O":
                cells = cells.translate(str.maketrans("XO", "OX"))
            for symmetry in range(8):
                with self.subTest(color=color, symmetry=symmetry):
                    diagram = replace(base, board=Board(6, cells), to_play=color).transformed(symmetry)
                    mapping = permutation(6, symmetry)
                    expected = {
                        mapping[x]: {mapping[y]: frozenset(mapping[z] for z in link)
                                     for y, link in pairs.items()}
                        for x, pairs in original.items()
                    }
                    self.assertEqual(triple_cuts(diagram), expected)

    def test_each_unordered_separator_once_and_two_independent_vital_components(self):
        # Check the low-link counts directly on the original graph.
        for rows in (RECTANGLE, BRANCHED):
            diagram = defend(rows)
            board, target = diagram.board, target_chain(diagram)
            region, = board.regions("X")
            graph = {p: region.intersection(adjacency(board.size)[p]) for p in region}
            edges = list(_separators(graph, board.empty_in(region), target.liberties))
            unique = {frozenset(edge) for edge in edges}
            self.assertTrue(edges)
            self.assertEqual(len(unique), len(edges))
            for edge in unique:
                wall = target.stones | edge
                unseen = set(region - edge)
                eyes = 0
                while unseen:
                    seed = unseen.pop()
                    component, pending = {seed}, [seed]
                    while pending:
                        for neighbor in graph[pending.pop()] & unseen:
                            unseen.remove(neighbor)
                            component.add(neighbor)
                            pending.append(neighbor)
                    eyes += int(board.boundary(component) <= wall and component <= board.boundary(wall))
                self.assertGreaterEqual(eyes, 2)
            for x, pairs in triple_cuts(diagram).items():
                self.assertIn(x, target.liberties)
                self.assertGreaterEqual(len(pairs), 2)
                for y, link in pairs.items():
                    self.assertIn(y, target.liberties | graph[x])
                    self.assertGreaterEqual(len(link), 3)
                    self.assertLessEqual(link, target.liberties | graph[x] | graph[y])
                    self.assertTrue(all(frozenset({x, y, z}) in unique for z in link))

    def test_exact_multiplicities_and_history_at_both_levels(self):
        diagram = defend(BRANCHED)
        expected = {"C6": {"F4", "F6", "G6"}, "F4": {"C6", "F6", "G6"}}
        self.assertEqual(choices(diagram, "G5"), expected)
        # An earlier friendly stone on F6 reduces both links to two.
        # On C6 it also removes an entire response.
        for point, color, allowed in (("F6", "X", False), ("C6", "X", False), ("F6", "O", True)):
            cells = list(diagram.board.cells)
            cells[diagram.board.point(point)] = color
            restricted = replace(diagram, forbidden=frozenset({"".join(cells)}))
            self.assertEqual(choices(restricted, "G5"), expected if allowed else {})

    def test_occupied_pocket_allowed_but_taken_gate_cannot_be_used(self):
        base = defend(BRANCHED)
        for point, allowed in (("E5", True), ("G7", True), ("G5", False), ("F6", False)):
            cells = list(base.board.cells)
            cells[base.board.point(point)] = "O"
            diagram = replace(base, board=Board(8, "".join(cells)))
            self.assertEqual(bool(choices(diagram, "G5")), allowed)

    def test_wrong_turn_missing_target_ko_and_larger_uncovered_rectangle(self):
        diagram = defend()
        self.assertFalse(triple_cuts(replace(diagram, to_play="O")))
        self.assertFalse(triple_cuts(replace(diagram, target=frozenset())))
        self.assertFalse(choices(replace(diagram, ko=diagram.board.point("B4")), "B4"))
        self.assertFalse(triple_cuts(defend("XXXXXX X....X X....X X....X X....X XXXXXX")))

    def test_every_connected_three_by_three_shape_against_direct_floods(self):
        # A surrounding friendly wall supplies all missing grid neighbors.
        for bits in range(1 << 9):
            board = Board(3, "".join("." if bits & (1 << i) else "X" for i in range(9)))
            regions = board.components(".")
            if len(regions) != 1 or len(regions[0]) < 5:
                continue
            region, = regions
            graph = {p: region.intersection(adjacency(3)[p]) for p in region}
            for invader in (None, *region):
                empty = region - {invader}
                liberties = frozenset(p for p in empty if len(graph[p]) < 4)
                expected = set(direct_triples(graph, empty, liberties))
                actual = [frozenset(t) for t in _separators(graph, empty, liberties)]
                self.assertCountEqual(actual, expected, (bits, invader))

    def test_separated_gates_in_a_large_region(self):
        # The two broad ends cannot be covered. Three far-apart gates
        # enclose two eyes in the narrow passage between them.
        edge = "X" * 15
        end = "X...XXXXXXX...X"
        diagram = defend(" ".join([edge, end, end, "X.............X", end, end] + [edge] * 9))
        self.assertEqual(len(diagram.board.regions("X")[0]), 37)
        report = move_report(diagram)
        self.assertEqual(report["status"], "PROVEN_THREE_GATE_MOVE")
        self.assertCountEqual([m["move"] for m in report["moves"]], ["E12", "L12"])
        self.assertIn("J12", choices(diagram, "E12")["L12"])
        self.assertEqual(verify_bundle(report, diagram)["claims_verified"], 2)

    def test_large_open_region_needs_only_nearby_pair_passes(self):
        edge, interior = "X" * 25, "X" + "." * 23 + "X"
        diagram = defend(" ".join([edge] + [interior] * 23 + [edge]))
        passes = 0

        def count(*args):
            nonlocal passes
            passes += 1
            return _responses(*args)

        with patch("go_triple_cut._responses", count):
            self.assertFalse(triple_cuts(diagram))
        # At most eight neighboring points per vertex, each pair visited once.
        self.assertLessEqual(passes, 4 * 23**2)

    def test_compact_tables_keep_every_opening(self):
        from go_triple_cut import verify_triple_cut

        edge, interior = "X" * 21, "X" + "." * 19 + "X"
        diagram = defend(" ".join([edge, interior] + [edge] * 19))
        all_options = triple_cuts(diagram)
        compact = triple_cuts(diagram, compact=True)
        self.assertGreater(max(map(len, all_options.values())), 8)
        self.assertEqual(set(compact), set(all_options))
        for x, rows in compact.items():
            self.assertLessEqual(len(rows), 8)
            self.assertTrue(verify_triple_cut(diagram, x, frozenset(rows), tuple(rows.items())))
            for y, zs in rows.items():
                self.assertLessEqual(len(zs), 8)
                self.assertTrue(zs <= all_options[x][y])

    def test_static_graph_only_and_no_mutable_cached_maps(self):
        diagram = replace(defend(), forbidden=frozenset({"." * 36}))
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            results = triple_cuts(diagram)
            results[diagram.board.point("B4")].clear()
            results.clear()
            self.assertIn("C5", choices(diagram, "B4"))


if __name__ == "__main__":
    unittest.main()
