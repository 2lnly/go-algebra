"""Certify two local eyes inside a potentially much larger chamber.

For an extension x and a free response y, remove their vertices from the
chamber graph. Two resulting components must be initially empty, bounded by
the target and those vertices, and covered by their liberties. Other parts
of the chamber may be open to invasion or already occupied.

Two safe choices of y suffice. One opposing stone cannot take both or capture
the extended chain. In either certified component an intruder is isolated
once y is filled. If it occupied the whole component it is captured, so both
components give vital regions. No response board is constructed.
"""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from go_algebra import Diagram


def _responses(
    graph: dict[int, frozenset[int]], opening: int, empty: frozenset[int],
    covered: frozenset[int], eligible: frozenset[int],
) -> frozenset[int]:
    """Count vital components for every possible separator y in one DFS."""
    order: dict[int, int] = {}
    root: dict[int, int] = {}
    missing: dict[int, int] = {}
    pieces: dict[int, list[tuple[int, int, int]]] = {}

    def visit(point: int, parent: int | None, start: int) -> tuple[int, int]:
        root[point] = start
        order[point] = low = len(order)
        # Occupied points count as missing too. They cannot be repaired
        # by adjacency to y, so a region containing one never qualifies.
        count = int(point not in covered)
        for neighbor in graph[point]:
            if neighbor == parent or neighbor == opening:
                continue
            if neighbor in order:
                low = min(low, order[neighbor])
                continue
            first = len(order)
            child_low, child_count = visit(neighbor, point, start)
            low = min(low, child_low)
            count += child_count
            # This child subtree becomes a separate component if point
            # is removed. Its vertices form one interval of DFS numbers.
            if point in eligible and child_low >= order[point]:
                pieces.setdefault(point, []).append((first, len(order), child_count))
        return low, count

    for point in graph:
        if point != opening and point not in order:
            _, missing[point] = visit(point, None, point)

    intact = sum(count == 0 for count in missing.values())
    new_liberties = empty - covered - {opening}
    answers = set()
    for y in eligible:
        # Components outside y's own component are unchanged.
        remaining = missing[root[y]]
        eyes = intact - int(remaining == 0)
        gains = graph[y] & new_liberties
        unused = len(gains)
        for first, end, needed in pieces.get(y, ()):
            gained = sum(first <= order[p] < end for p in gains)
            eyes += int(gained == needed)
            remaining -= needed
            unused -= gained
        # For a non-root, everything still joined to the parent makes
        # one further nonempty component. A DFS root has no such part.
        if y != root[y] and remaining == unused:
            eyes += 1
        if eyes >= 2:
            answers.add(y)
    return frozenset(answers)


@lru_cache(maxsize=16)
def _pairs(diagram: Diagram) -> tuple[tuple[int, frozenset[int]], ...]:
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
        if len(region) < 4 or not board.boundary(region) <= target.stones:
            continue
        empty = board.empty_in(region)
        if len(empty) < 4:
            continue
        safe = frozenset(
            p for p in empty
            if all(past[p] != target.color for past in diagram.forbidden)
        )
        graph = {p: region.intersection(neighbors[p]) for p in region}
        liberties = target.liberties & region
        for x in liberties - {diagram.ko}:
            covered = (liberties - {x}) | (graph[x] & empty)
            eligible = covered & safe
            if len(eligible) >= 2:
                replies = _responses(graph, x, empty, covered, eligible)
                if len(replies) >= 2:
                    results.append((x, replies))
    return tuple(results)


def double_cuts(diagram: Diagram) -> dict[int, frozenset[int]]:
    """Map each geometric opening to its history-safe replies.

    The caller checks the opening itself with play_once. A region of n
    vertices with k possible openings takes O(k*n) graph work. Returning a
    fresh mapping keeps callers from mutating the cached proof data.
    """
    return dict(_pairs(diagram))


def eye_components(diagram: Diagram, gates: frozenset[int], *,
                   allow_occupied: bool = False) -> tuple[frozenset[int], ...]:
    """Check a submitted vertex set by a direct flood, independent of low links.

    No stones are played. Every piece of a connected region cut apart by the
    gates touches at least one gate. Every point of a valid piece must touch
    the enclosing chain or a gate. By default it must also start vacant.
    """
    from go_algebra import adjacency, target_chain

    target = target_chain(diagram)
    board = diagram.board
    if not gates or not gates <= board.empty_in(gates):
        return ()
    region = next((r for r in board.regions(target.color) if gates <= r), None)
    if not region or not board.boundary(region) <= target.stones:
        return ()
    allowed = board.boundary(target.stones | gates)
    if not allow_occupied:
        allowed = board.empty_in(allowed)
    pending = set(region - gates)
    neighbors = adjacency(board.size)
    result = []
    while pending:
        start = pending.pop()
        stack, piece = [start], {start}
        while stack:
            for p in neighbors[stack.pop()]:
                if p in pending:
                    pending.remove(p)
                    piece.add(p)
                    stack.append(p)
        if piece <= allowed:
            result.append(frozenset(piece))
    return tuple(sorted(result, key=min))


def safe_choices(diagram: Diagram, fixed: frozenset[int], choices: frozenset[int]) -> bool:
    """Each potential extension must attach to the chain and avoid repetition."""
    from go_algebra import target_chain

    board, target = diagram.board, target_chain(diagram)
    return (
        target.color == diagram.to_play and choices.isdisjoint(fixed)
        and choices <= target.liberties | board.boundary(fixed)
        and all(board.cells[p] == "." and all(past[p] != target.color for past in diagram.forbidden)
                for p in choices)
    )


def verify_double_cut(diagram: Diagram, opening: int, replies: frozenset[int]) -> bool:
    from go_algebra import target_chain

    return (
        opening in target_chain(diagram).liberties and len(replies) >= 2
        and safe_choices(diagram, frozenset({opening}), replies)
        and all(len(eye_components(diagram, frozenset({opening, y}))) >= 2 for y in replies)
    )
