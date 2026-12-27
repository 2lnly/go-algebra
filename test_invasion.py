"""Check the dominating-set reduction using static finite graphs."""

import unittest
from dataclasses import replace
from itertools import combinations

from go_algebra import (
    Board, Diagram, adjacency, find_moves, invasion_plans, move_report,
    nakade_points, outside_budget, target_chain, verify_move_proof,
)
from go_formats import verify_bundle
from test_formats import example


def subsets(points):
    for n in range(len(points) + 1):
        yield from map(frozenset, combinations(points, n))


class InvasionProofs(unittest.TestCase):
    def test_hub_seven(self):
        diagram = example("invaded_seven.txt", "O", "A9")
        report = move_report(diagram)
        self.assertEqual(verify_bundle(report, diagram)["claims_verified"], 1)
        move, = report["moves"]
        self.assertEqual((move["rule"], move["move"]), ("cover-nakade", "D7"))
        self.assertIn("C8", move["reason"])
        self.assertIn("F7", move["reason"])
        proof, = find_moves(diagram).moves
        for coord in ("C8", "F7", "D6"):
            point = diagram.board.point(coord)
            self.assertFalse(verify_move_proof(diagram, replace(proof, move=point)))

    def test_missing_arm_route_or_open_wall(self):
        original = example("invaded_seven.txt", "O", "A9")
        for name in ("D8", "C7", "E7", "A4"):
            cells = list(original.board.cells)
            cells[original.board.point(name)] = "."
            diagram = replace(original, board=Board(9, "".join(cells)))
            self.assertEqual(find_moves(diagram).status, "UNRESOLVED", name)

    def test_previous_invasion_is_not_cleared_by_a_legal_hub(self):
        diagram = example("invaded_path.txt", "O", "A7")
        proof, = find_moves(diagram).moves
        self.assertEqual(diagram.board.coord(proof.move), "D6")
        self.assertFalse(verify_move_proof(replace(diagram, ko=proof.move), proof))
        past = diagram.board.cells.replace("X.O..XO", "X..O.XO")
        self.assertFalse(verify_move_proof(replace(diagram, forbidden=frozenset({past})), proof))

    def test_race_bound(self):
        self.assertEqual([outside_budget(n) for n in range(1, 8)], [0, 1, 2, 4, 7, 11, 16])
        proof, = move_report(example("short_race.txt", "O", "A7"))["moves"]
        self.assertIn("at most 2 outside plays", proof["reason"])

    def test_all_release_sets_on_seven_point_crosses(self):
        # Four arms and two extra points at distance two. Enumerate static
        # occupancies, not move sequences. Every possible released subset
        # under the filling order must reduce to a previously proved shape.
        size, center = 7, 24
        directions = adjacency(size)
        cross = frozenset(directions[center]) | {center}
        ring = frozenset().union(*(directions[p] for p in cross)) - cross
        families = set()
        for pair in combinations(ring, 2):
            region = cross | set(pair)
            for occupied in subsets(region):
                cells = "".join("O" if p in occupied else "." if p in region else "X"
                                for p in range(size * size))
                board = Board(size, cells)
                if any(not c.liberties for c in board.chains()):
                    continue
                target = next(c for c in board.chains() if 0 in c.stones)
                if not board.boundary(region) <= target.stones:
                    continue
                for move, (hub, corner, last) in invasion_plans(board, target, region).items():
                    attack = occupied | {move}
                    uncovered = region - attack - board.boundary(attack)
                    if uncovered:
                        self.assertEqual(uncovered, {last})
                        links = set(directions[last]) & set(directions[hub]) & region
                        self.assertEqual(len(links), 2)
                        self.assertFalse(links & attack)
                    self.assertIn(hub, attack)
                    arms = region.intersection(directions[hub])
                    self.assertTrue(attack <= arms | {hub, corner})
                    self.assertNotIn(last, attack)
                    for extra in subsets(arms - attack):
                        taken = attack | extra
                        for vacated in (taken, taken | {corner}):
                            if None in vacated or vacated == region:
                                continue
                            cleared = Board(size, "".join("." if p in vacated else "X"
                                                         for p in range(size * size)))
                            self.assertEqual(cleared.component(hub), vacated)
                            chain = target_chain(Diagram(cleared, cleared.component(0)))
                            rule, points = nakade_points(cleared, chain, vacated)
                            self.assertTrue(points)
                            families.add(rule)
        self.assertEqual(families, {"star-nakade", "square-nakade", "bulky-nakade"})

    def test_one_blockable_route_is_insufficient(self):
        diagram = example("twin_squares.txt", "O", "A9")
        report = move_report(diagram)
        proof, = report["moves"]
        self.assertEqual(proof["move"], "D7")
        self.assertIn("E7 or D6", proof["reason"])
        self.assertEqual(verify_bundle(report, diagram)["claims_verified"], 1)
        cells = list(diagram.board.cells)
        cells[diagram.board.point("E7")] = "X"
        board = Board(9, "".join(cells))
        defended = Diagram(board, board.component(0), "O")
        self.assertEqual(defended, example("defended_link.txt", "O", "A9"))
        result = move_report(defended)
        self.assertEqual(result["status"], "FORCED_LIFE")
        self.assertEqual(result["reply_certificate"], {"D7": [], "D6": []})
        self.assertEqual(verify_bundle(result, defended)["claims_verified"], 1)
