"""Two eyes from an adjacent pair, a wall connection and a final separator.

The pair may start in the interior. Two choices of mate keep the first stone
safe through one opposing turn. Three anchors touch both the pair and the
target, keeping both chains safe through the second opposing turn. After
joining them, four choices of finish protect the chain through the third.

Every qualifying set of four vertices leaves at least two components
covered by the enlarged target, including any points occupied by invaders.
Even if the opponent fills a whole component,
its stones form a connected chain with no liberties when the boundary closes.
It is captured, leaving a vital region. All calculations use the input graph.
"""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from typing import TYPE_CHECKING

from go_double_cut import _responses

if TYPE_CHECKING:
    from go_algebra import AnchorPlans, Diagram


def _anchor_links(
    graph: dict[int, frozenset[int]], liberties: frozenset[int], safe: frozenset[int],
    left: int, right: int,
) -> dict[int, frozenset[int]]:
    """Find safe anchors and their finishes for one unordered adjacent pair."""
    pair = frozenset({left, right})
    adjacent = (graph[left] | graph[right]) - pair
    anchors = adjacent & liberties & safe
    if len(anchors) < 3:
        return {}

    # Count every remaining vertex. An occupied point can be emptied by
    # capture, so its coverage matters too. Only empty gates are eligible.
    # For each anchor one low-link pass counts the components that would
    # be vital for each possible fourth separator, including local eyes
    # in a larger chamber with an uncontrolled remainder.
    reduced = {p: neighbors - pair for p, neighbors in graph.items() if p not in pair}
    remaining = frozenset(reduced)
    base = (liberties - pair) | adjacent
    links = {}
    for anchor in anchors:
        covered = (base | reduced[anchor]) - {anchor}
        eligible = covered & safe
        if len(eligible) >= 4:
            finishes = _responses(reduced, anchor, remaining, covered, eligible)
            if len(finishes) >= 4:
                links[anchor] = finishes
    return links if len(links) >= 3 else {}


@lru_cache(maxsize=4)
def _pairs(diagram: Diagram, occupied: bool | None) -> tuple[tuple[int, int, tuple[tuple[int, frozenset[int]], ...]], ...]:
    from go_algebra import adjacency, target_chain

    if not diagram.target:
        return ()
    target = target_chain(diagram)
    if target.color != diagram.to_play:
        return ()
    board = diagram.board
    neighbors = adjacency(board.size)
    results = []
    for region in board.regions(target.color):
        if len(region) < 7:
            continue
        empty = board.empty_in(region)
        if occupied is not None and occupied != (empty != region):
            continue
        if len(empty) < 7 or len(region & target.liberties) < 3 or not board.boundary(region) <= target.stones:
            continue
        wall_neighbors = region & board.boundary(target.stones)
        safe = frozenset(
            p for p in empty
            if all(past[p] != target.color for past in diagram.forbidden)
        )
        graph = {p: region.intersection(neighbors[p]) for p in region}
        for left, adjacent in graph.items():
            for right in adjacent:
                if right <= left or left not in empty or right not in empty:
                    continue
                directions = [
                    (x, y) for x, y in ((left, right), (right, left))
                    if x != diagram.ko and y in safe
                ]
                if not directions:
                    continue
                links = _anchor_links(graph, wall_neighbors, safe, left, right)
                if links:
                    witness = tuple(links.items())
                    results.extend((x, y, witness) for x, y in directions)
    return tuple(results)


def four_cuts(diagram: Diagram, *, occupied: bool | None = None) -> dict[int, dict[int, dict[int, frozenset[int]]]]:
    """Map an opening to its mates, their anchors and each anchor's finishes.

    The caller checks the opening with play_once. Each later point excludes
    prior friendly occupation. With at most six anchors per edge, the graph
    work is quadratic in the chamber size, independent of the board limit.
    """
    choices = defaultdict(dict)
    for x, y, anchors in _pairs(diagram, occupied):
        choices[x][y] = dict(anchors)
    return {x: mates for x, mates in choices.items() if len(mates) >= 2}


def verify_four_cut(
    diagram: Diagram, opening: int, mates: frozenset[int], plans: AnchorPlans,
) -> bool:
    """Independently check each set by flooding the original chamber."""
    from go_algebra import adjacency, target_chain
    from go_double_cut import eye_components, safe_choices

    board, target = diagram.board, target_chain(diagram)
    if len(mates) < 2 or len(plans) != len(mates) or mates != {y for y, _ in plans}:
        return False
    if not mates <= set(adjacency(board.size)[opening]):
        return False
    if not safe_choices(diagram, frozenset({opening}), mates):
        return False
    region = next((r for r in board.regions(target.color) if opening in r), None)
    if not region or not board.boundary(region) <= target.stones:
        return False
    for mate, rows in plans:
        pair = frozenset({opening, mate})
        anchors = frozenset(a for a, _ in rows)
        if len(rows) != len(anchors) or len(anchors) < 3:
            return False
        if not anchors <= target.liberties & board.boundary(pair):
            return False
        if not safe_choices(diagram, pair, anchors):
            return False
        for anchor, finishes in rows:
            fixed = pair | {anchor}
            if len(finishes) < 4 or not safe_choices(diagram, fixed, finishes):
                return False
            if any(len(eye_components(diagram, fixed | {z}, allow_occupied=True)) < 2 for z in finishes):
                return False
    return True
