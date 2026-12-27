"""Compare complete separator tables with floods of the original chamber."""

import unittest
from collections import defaultdict
from itertools import combinations
from unittest.mock import patch

from go_algebra import Board, Diagram
from go_double_cut import double_cuts, verify_double_cut
from go_triple_cut import triple_cuts, verify_triple_cut


GRID = frozenset(range(25))
INNER = tuple(5 * r + c for r in range(1, 4) for c in range(1, 4))
# Build the reference graph independently of the engine's grid primitives.
NEIGHBORS = {
    p: frozenset(q for q in GRID if abs(p // 5 - q // 5) + abs(p % 5 - q % 5) == 1)
    for p in GRID
}


def components(points):
    unseen = set(points)
    while unseen:
        start = unseen.pop()
        piece, stack = {start}, [start]
        while stack:
            added = NEIGHBORS[stack.pop()] & unseen
            unseen -= added
            piece.update(added)
            stack.extend(added)
        yield frozenset(piece)


def chambers():
    for size in range(5, 10):
        for mask in combinations(INNER, size):
            region = frozenset(mask)
            if next(components(region)) == region:
                yield region


def direct_tables(region, target, invader):
    """Filter gate sets by coverage, attachment and required multiplicities."""
    if GRID - region != target:
        # A friendly island in the middle is outside the marked chain.
        return {}, {}
    empty = region - {invader}
    replies = defaultdict(set)
    finishes = defaultdict(set)
    for size in (2, 3):
        for group in combinations(empty, size):
            gates = frozenset(group)
            wall = target | gates
            # Flood all remaining cells, including the opposing stone.
            eyes = sum(
                all(NEIGHBORS[p] & wall for p in piece)
                for piece in components(region - gates)
            )
            if eyes < 2:
                continue
            for x in gates:
                if not NEIGHBORS[x] & target:
                    continue
                for y in gates - {x}:
                    if not NEIGHBORS[y] & (target | {x}):
                        continue
                    if size == 2:
                        replies[x].add(y)
                    else:
                        z, = gates - {x, y}
                        if NEIGHBORS[z] & (target | {x, y}):
                            finishes[x, y].add(z)
    pairs = {x: frozenset(ys) for x, ys in replies.items() if len(ys) >= 2}
    triples = defaultdict(dict)
    for (x, y), zs in finishes.items():
        if len(zs) >= 3:
            triples[x][y] = frozenset(zs)
    return pairs, {x: rows for x, rows in triples.items() if len(rows) >= 2}


class OccupiedGates(unittest.TestCase):
    def test_every_connected_mask_and_single_invader(self):
        shapes = diagrams = excluded = 0
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            for region in chambers():
                shapes += 1
                target = next(c for c in components(GRID - region) if 0 in c)
                for invader in region:
                    diagrams += 1
                    excluded += target != GRID - region
                    board = Board(5, "".join(
                        "O" if p == invader else "." if p in region else "X" for p in range(25)
                    ))
                    diagram = Diagram(board, target)
                    expected_pairs, expected_triples = direct_tables(region, target, invader)
                    pairs, triples = double_cuts(diagram), triple_cuts(diagram)
                    self.assertEqual(pairs, expected_pairs, board.rows())
                    self.assertEqual(triples, expected_triples, board.rows())
                    for x, ys in pairs.items():
                        self.assertTrue(verify_double_cut(diagram, x, ys), board.rows())
                    for x, rows in triples.items():
                        self.assertTrue(verify_triple_cut(diagram, x, frozenset(rows), tuple(rows.items())),
                                        board.rows())
        self.assertEqual((shapes, diagrams, excluded), (139, 838, 36))

    def test_a_remote_cut_must_still_cover_an_occupied_center(self):
        board = Board.parse("""
            XXXXXXX
            X...XXX
            X.O...X
            X...XXX
            XXXXXXX
            XXXXXXX
            XXXXXXX
        """)
        diagram = Diagram(board, board.component(0))
        opening = board.point("E5")
        # E5 isolates F5. The larger part has no uncovered vacancies,
        # but C5 could become vacant and must also touch the extended wall.
        neighbors = frozenset(map(board.point, ("C6", "C4", "B5", "D5")))
        self.assertEqual(double_cuts(diagram)[opening], neighbors)
        self.assertFalse(verify_double_cut(diagram, opening, neighbors | {board.point("B6")}))
        choices = triple_cuts(diagram)[opening]
        self.assertEqual(choices[board.point("B6")], neighbors)
        for bad in ("D6", "C5"):
            forged = dict(choices)
            forged[board.point("B6")] = neighbors | {board.point(bad)}
            self.assertFalse(verify_triple_cut(diagram, opening, frozenset(forged), tuple(forged.items())))


if __name__ == "__main__":
    unittest.main()
