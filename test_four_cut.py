"""Static checks for adjacent interior pairs and their wall attachments."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from go_algebra import Board, Diagram, adjacency, move_report, permutation, play_once, target_chain
from go_formats import export_sgf, verify_bundle
from go_four_cut import four_cuts


def rectangle(width=4, height=4):
    size = max(width, height) + 2
    wall = "X" * size
    middle = "X" + "." * width + "X" * (size - width - 1)
    board = Board.parse("\n".join([wall] + [middle] * height + [wall] * (size - height - 1)))
    return Diagram(board, board.component(0))


def with_history(diagram, color, coordinates):
    cells = list(diagram.board.cells)
    for coordinate in coordinates.split():
        cells[diagram.board.point(coordinate)] = color
    return replace(diagram, forbidden=frozenset({"".join(cells)}))


class FourCut(unittest.TestCase):
    def test_verifier_only_plays_openings_and_recounts_each_quadruple(self):
        d = rectangle()
        with patch("go_algebra.play_once", wraps=play_once) as plays:
            report = move_report(d)
            self.assertEqual(report["status"], "PROVEN_FOUR_GATE_MOVE")
            self.assertEqual(report["symmetry_moves_reused"], 3)
            with patch("go_four_cut.four_cuts", side_effect=AssertionError("Regenerated proof")):
                self.assertEqual(verify_bundle(report, d)["claims_verified"], 4)
            self.assertEqual({c.args[0] for c in plays.call_args_list}, {d})
        self.assertIn("After D4, connect at B4, then finish at", export_sgf(d, report))

    def test_reject_invalid_or_overstated_strategies(self):
        d = rectangle()
        for status in ("PROVEN_THREE_GATE_MOVE", "PROVEN_MIAI_MOVE", "PROVEN_LIVE_MOVE"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                verify_bundle(dict(move_report(d), status=status), d)
        for change in ("neighbor", "anchor", "finish", "collision", "nonedge", "extra"):
            report = move_report(d)
            move = report["moves"][0]
            plans = move["anchors"]
            if change == "neighbor":
                del plans["C3"]
                move["eyespace"].remove("C3")
            if change == "anchor":
                del plans["D4"]["C5"], plans["D4"]["D5"]
            if change == "finish":
                plans["D4"]["B4"] = ["C5", "D5", "E5"]
            if change == "collision":
                plans["D4"]["B4"].append("B4")
            if change == "nonedge":
                plans["D4"]["B4"].append("B2")
            if change == "extra":
                move["finishes"] = plans["D4"]
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify_bundle(report, d)

    def test_four_by_four_can_start_on_an_interior_point(self):
        diagram = rectangle()
        board, target = diagram.board, target_chain(diagram)
        proofs = four_cuts(diagram)
        self.assertEqual({board.coord(p) for p in proofs}, {"C3", "C4", "D3", "D4"})
        self.assertFalse(set(proofs) & target.liberties)
        mates = proofs[board.point("C4")]
        self.assertEqual({board.coord(y) for y in mates}, {"D4", "C3"})
        anchors = mates[board.point("D4")]
        self.assertEqual({board.coord(a) for a in anchors}, {"B4", "C5", "D5", "E4"})
        self.assertTrue(all(len(finishes) == 5 for finishes in anchors.values()))
        self.assertEqual({board.coord(p) for p in anchors[board.point("B4")]},
                         {"C5", "D5", "E3", "E4", "E5"})

    def test_narrow_rectangle_both_colors_and_all_orientations(self):
        base = rectangle(3, 5)
        proofs = four_cuts(base)
        self.assertEqual(set(proofs), {base.board.point("C4")})
        for color in "XO":
            cells = base.board.cells if color == "X" else base.board.cells.replace("X", "O")
            for symmetry in range(8):
                with self.subTest(color=color, symmetry=symmetry):
                    diagram = replace(base, board=Board(7, cells), to_play=color).transformed(symmetry)
                    mapping = permutation(7, symmetry)
                    expected = {
                        mapping[x]: {
                            mapping[y]: {mapping[a]: frozenset(mapping[p] for p in link)
                                         for a, link in anchors.items()}
                            for y, anchors in mates.items()
                        } for x, mates in proofs.items()
                    }
                    self.assertEqual(four_cuts(diagram), expected)

    def test_all_reported_sets_have_two_vital_components_and_sufficient_liberties(self):
        base = rectangle()
        invaded = []
        for stones in ("B5", "B4", "C4", "B5 B4", "B5 B2 E5 E2"):
            cells = list(base.board.cells)
            for name in stones.split():
                cells[base.board.point(name)] = "O"
            invaded.append(replace(base, board=Board(6, "".join(cells))))
        for diagram in (base, rectangle(3, 5), *invaded):
            board, target = diagram.board, target_chain(diagram)
            region, = board.regions("X")
            self.assertTrue(four_cuts(diagram))
            for x, mates in four_cuts(diagram).items():
                self.assertGreaterEqual(len(mates), 2)
                for y, anchors in mates.items():
                    self.assertIn(y, adjacency(board.size)[x])
                    self.assertGreaterEqual(len(anchors), 3)
                    self.assertLessEqual(set(anchors), target.liberties & board.boundary({x, y}))
                    for anchor, finishes in anchors.items():
                        connected = target.stones | {x, y, anchor}
                        self.assertGreaterEqual(len(finishes), 4)
                        self.assertLessEqual(finishes, board.boundary(connected))
                        for finish in finishes:
                            # Directly recount components of the original
                            # chamber after deleting this unordered set.
                            wall = connected | {finish}
                            unseen = set(region - wall)
                            eyes = 0
                            while unseen:
                                seed = unseen.pop()
                                component, pending = {seed}, [seed]
                                while pending:
                                    for p in adjacency(board.size)[pending.pop()]:
                                        if p in unseen:
                                            unseen.remove(p)
                                            component.add(p)
                                            pending.append(p)
                                eyes += int(component <= board.boundary(wall))
                            self.assertGreaterEqual(eyes, 2)

    def test_history_safety_at_each_level(self):
        diagram = rectangle()
        x, y = diagram.board.point("C4"), diagram.board.point("D4")
        for blocked in ("D4", "B4 E4", "E5 E3"):
            with self.subTest(blocked=blocked):
                self.assertNotIn(x, four_cuts(with_history(diagram, "X", blocked)))
                self.assertIn(x, four_cuts(with_history(diagram, "O", blocked)))
        # One forbidden anchor still meets the exact 3/4 thresholds.
        anchors = four_cuts(with_history(diagram, "X", "B4"))[x][y]
        self.assertEqual(len(anchors), 3)
        self.assertTrue(all(len(link) == 4 for link in anchors.values()))

    def test_ko_wrong_turn_missing_target_and_invaded_chamber(self):
        diagram = rectangle()
        x = diagram.board.point("C4")
        self.assertNotIn(x, four_cuts(replace(diagram, ko=x)))
        self.assertFalse(four_cuts(replace(diagram, to_play="O")))
        self.assertFalse(four_cuts(replace(diagram, target=frozenset())))
        invaded = Board(6, diagram.board.cells.replace(".", "O", 1))
        puzzle = replace(diagram, board=invaded)
        self.assertFalse(four_cuts(puzzle, occupied=False))
        plans = four_cuts(puzzle)
        self.assertTrue(plans)
        self.assertEqual(plans, four_cuts(puzzle, occupied=True))
        self.assertFalse(four_cuts(diagram, occupied=True))
        for opening, mates in plans.items():
            self.assertEqual(invaded.cells[opening], ".")
            for mate, anchors in mates.items():
                self.assertEqual(invaded.cells[mate], ".")
                for anchor, finishes in anchors.items():
                    self.assertEqual(invaded.cells[anchor], ".")
                    self.assertTrue(all(invaded.cells[p] == "." for p in finishes))

    def test_uncovered_rectangle_and_large_room_do_not_get_false_eyes(self):
        self.assertFalse(four_cuts(rectangle(4, 5)))
        self.assertFalse(four_cuts(rectangle(23, 23)))

    def test_no_move_generation_or_mutable_cache(self):
        diagram = replace(rectangle(), forbidden=frozenset({"." * 36}))
        x, y = diagram.board.point("C4"), diagram.board.point("D4")
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            result = four_cuts(diagram)
            result[x][y].clear()
            result[x].clear()
            result.clear()
            self.assertEqual(len(four_cuts(diagram)[x][y]), 4)


if __name__ == "__main__":
    unittest.main()
