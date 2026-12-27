"""Pair liberties to cover a chamber and force at least one singleton eye.

The attacker's attempt to avoid *every* singleton gives a 2-SAT formula.
A contradiction in its implication graph certifies life for every choice
of one point per pair. No choices or sequences need to be enumerated.
"""

from __future__ import annotations

from itertools import combinations
from typing import TYPE_CHECKING

from go_pairing import covering_pairs, pair_candidates

if TYPE_CHECKING:
    from go_algebra import Diagram


Links = tuple[tuple[int, int], ...]


def forces_eye(neighbors: dict[int, frozenset[int]], links: Links) -> bool:
    """Assume valid disjoint pairs. Each endpoint is its mate's negation."""
    mate = {p: q for pair in links for p, q in (pair, pair[::-1])}
    edges = {p: set() for p in mate}
    for y, needed in neighbors.items():
        if y in mate or len(needed) > 2 or not needed <= mate.keys():
            continue
        if not needed:
            return True
        a, b = min(needed), max(needed)
        # To avoid isolating y, selecting a must exclude b and vice versa.
        # For a one-neighbor tip a == b, so selecting it excludes itself.
        edges[a].add(mate[b])
        edges[b].add(mate[a])

    def implies(start: int, goal: int) -> bool:
        seen, pending = {start}, [start]
        while pending:
            p = pending.pop()
            if goal in edges[p]:
                return True
            for q in edges[p] - seen:
                seen.add(q)
                pending.append(q)
        return False

    return any(implies(a, b) and implies(b, a) for a, b in links)


def _chambers(d: Diagram):
    """Keep even occupied points in the graph. Captures can empty them."""
    from go_algebra import adjacency

    if not d.target:
        return
    board = d.board
    grid = adjacency(board.size)
    color = board.cells[min(d.target)]
    for area in board.regions(color):
        if len(area) < 3 or not board.boundary(area) <= d.target:
            continue
        covered = frozenset(p for p in area if not d.target.isdisjoint(grid[p]))
        ports = frozenset(p for p in board.empty_in(covered)
                          if all(old[p] != color for old in d.forbidden))
        if len(ports) >= 2:
            yield area, area - covered, ports


def _graph(size: int, area: frozenset[int], opening: int | None):
    from go_algebra import adjacency

    grid = adjacency(size)
    rest = area - {opening}
    return {p: rest.intersection(grid[p]) for p in rest}


def verify_links(d: Diagram, opening: int | None, links: Links) -> bool:
    """Check the submitted covering pairs directly, without matching again."""
    if (not d.target or not isinstance(links, tuple) or not links
            or any(not isinstance(pair, tuple) or len(pair) != 2 for pair in links)):
        return False
    defend = d.to_play == d.board.cells[min(d.target)]
    if defend != (opening is not None):
        return False
    if defend and (type(opening) is not int or opening == d.ko):
        return False
    used = frozenset(p for pair in links for p in pair if type(p) is int)
    if len(used) != 2 * len(links) or opening in used:
        return False
    for area, need, ports in _chambers(d):
        if not used <= ports or (defend and opening not in ports):
            continue
        # All non-wall points must touch either the opening or a whole pair.
        from go_algebra import adjacency

        grid = adjacency(d.board.size)
        if any(opening not in grid[p] and not any(a in grid[p] and b in grid[p] for a, b in links)
               for p in need):
            return False
        graph = _graph(d.board.size, area, opening)
        return len(graph) - len(links) >= 2 and forces_eye(graph, links)
    return False


def _proof(graph, ports, base: Links) -> Links:
    if base and forces_eye(graph, base):
        return base
    # Add one extra pair for the eyes. A candidate singleton needing two
    # *new* neighbors cannot benefit since only one endpoint can be taken.
    used = {p for pair in base for p in pair}
    extra = set()
    for tip, needed in graph.items():
        if tip not in used and len(needed) <= 2 and len(needed - used) == 1:
            extra.update(needed - used)
    for pair in combinations(sorted(extra & ports), 2):
        links = base + (pair,)
        if forces_eye(graph, links):
            return links
    return ()


def _opposite_pairs(graph, required, ports) -> Links:
    """Preserve corner choices by taking opposite neighbors when possible."""
    used = set()
    result = []
    for p in sorted(required):
        pair = next(((a, b) for a, b in combinations(sorted(graph[p] & ports), 2)
                     if a + b == 2 * p and used.isdisjoint((a, b))), None)
        if pair is None:
            return ()
        result.append(pair)
        used.update(pair)
    return tuple(result)


def strategies(d: Diagram) -> dict[int | None, Links]:
    """Construct candidates by bipartite matching and a possible extra pair."""
    from go_algebra import adjacency

    result = {}
    grid = adjacency(d.board.size)
    for area, need, ports in _chambers(d):
        if d.to_play == d.board.cells[min(d.target)]:
            openings = sorted(pair_candidates(d.board, need, ports) - {d.ko})
        else:
            openings = [None]
        for move in openings:
            required = need.difference(grid[move]) if move is not None else need
            available = ports - {move}
            matching = covering_pairs(d.board, required, available)
            if matching is None:
                continue
            graph = _graph(d.board.size, area, move)
            straight = _opposite_pairs(graph, required, available)
            links = _proof(graph, available, straight) if straight else ()
            if not links:
                links = _proof(graph, available, tuple(matching.values()))
            if links and verify_links(d, move, links):
                result[move] = links
                if move is None:
                    return result
    return result
