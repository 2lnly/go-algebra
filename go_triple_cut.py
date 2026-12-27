"""Two eyes from a family of unordered three-vertex separators.

Each hyperedge is a set of three empty points that, together with the
target, encloses and covers two initially empty components. An opening
must have two available neighboring choices, each pair belonging to at
least three hyperedges with a safe third point.

These multiplicities protect the target as well as the choices. After
the opening the target has at least two liberties. After adding the
second stone, at least two of the three third points remain free. Thus
neither opposing play can capture the target. When the last separator
is filled, even two invaders filling one whole component form a chain
without liberties and are captured. Both components are then vital.
"""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from typing import TYPE_CHECKING

from go_double_cut import _responses

if TYPE_CHECKING:
    from collections.abc import Iterator
    from go_algebra import Assignments, Diagram


# Only this theorem has a cubic worst case. Bound the work per region
# without limiting the size of the board or the other life certificates.
MAX_REGION = 32


def _separators(
    graph: dict[int, frozenset[int]], empty: frozenset[int], liberties: frozenset[int],
) -> Iterator[tuple[int, int, int]]:
    """List each connected three-point extension once in canonical order.

    The order is geometric, independent of which vertex might be played
    first. For each pair a single low-link pass identifies all third
    vertices that yield two covered, unoccupied components.
    """
    vertices = sorted(empty, key=lambda p: (p not in liberties, p))
    for i, a in enumerate(vertices):
        if a not in liberties:
            break
        reduced = {p: neighbors - {a} for p, neighbors in graph.items() if p != a}
        available = empty - {a}
        adjacent = (liberties | graph[a]) & available
        for j in range(i + 1, len(vertices) - 1):
            b = vertices[j]
            covered = (adjacent | (graph[b] & available)) - {b}
            candidates = covered.intersection(vertices[j + 1:])
            # If b is not attached to the target or a, the third vertex
            # must join b to them. This is a test on the whole triple.
            if b not in adjacent:
                candidates = candidates.intersection(adjacent, graph[b])
            if candidates:
                for c in _responses(reduced, b, available, covered, candidates):
                    yield a, b, c


@lru_cache(maxsize=8)
def _witnesses(diagram: Diagram) -> tuple[tuple[int, tuple[tuple[int, frozenset[int]], ...]], ...]:
    from go_algebra import adjacency, target_chain

    if not diagram.target:
        return ()
    target = target_chain(diagram)
    if target.color != diagram.to_play:
        return ()
    board = diagram.board
    neighbors = adjacency(board.size)
    answers = defaultdict(dict)
    for region in board.regions(target.color):
        if not 5 <= len(region) <= MAX_REGION or not board.boundary(region) <= target.stones:
            continue
        empty = board.empty_in(region)
        if len(empty) < 5:
            continue
        liberties = target.liberties & region
        safe = frozenset(
            p for p in empty
            if all(past[p] != target.color for past in diagram.forbidden)
        )
        if len(safe) < 4 or not liberties - {diagram.ko}:
            continue
        graph = {p: region.intersection(neighbors[p]) for p in region}
        # Each unordered pair has a link consisting of all its safe third
        # vertices. All three pairs use the same canonical vertex order.
        links = defaultdict(set)
        for a, b, c in _separators(graph, empty, liberties):
            for p, q, third in ((a, b, c), (a, c, b), (b, c, a)):
                if third in safe:
                    links[p, q].add(third)

        for (p, q), link in links.items():
            if len(link) < 3:
                continue
            for x, y in ((p, q), (q, p)):
                if x not in liberties or x == diagram.ko or y not in safe:
                    continue
                if y in liberties or y in graph[x]:
                    answers[x][y] = frozenset(link)
    return tuple((x, tuple(pairs.items())) for x, pairs in answers.items() if len(pairs) >= 2)


def triple_cuts(diagram: Diagram) -> dict[int, dict[int, frozenset[int]]]:
    """Return response choices and their safe completions for each opening.

    The caller checks the opening with play_once. Both levels of later
    choices use initially empty points without prior friendly occupation,
    so each new friendly stone excludes repetition of an earlier board.
    """
    return {x: dict(pairs) for x, pairs in _witnesses(diagram)}


def verify_triple_cut(
    diagram: Diagram, opening: int, choices: frozenset[int], finishes: Assignments,
) -> bool:
    """Verify just the supplied hyperedges, independently of their generation."""
    from go_algebra import target_chain
    from go_double_cut import eye_components, safe_choices

    fixed = frozenset({opening})
    if opening not in target_chain(diagram).liberties or len(choices) < 2:
        return False
    if len(finishes) != len(choices) or {y for y, _ in finishes} != choices:
        return False
    if not safe_choices(diagram, fixed, choices):
        return False
    for y, options in finishes:
        pair = fixed | {y}
        if len(options) < 3 or not safe_choices(diagram, pair, options):
            return False
        if any(len(eye_components(diagram, pair | {z})) < 2 for z in options):
            return False
    return True
