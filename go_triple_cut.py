"""Two eyes from a family of unordered three-vertex separators.

Each hyperedge is a set of three empty points that, together with the
target, encloses and covers two components, including their invaders. An opening
must have two available neighboring choices, each pair belonging to at
least three hyperedges with a safe third point.

These multiplicities protect the target as well as the choices. After
the opening the target has at least two liberties. After adding the
second stone, at least two of the three third points remain free. Thus
neither opposing play can capture the target. When the last separator
is filled, any invaders filling one whole component form a chain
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


def _split_bound(graph: dict[int, frozenset[int]], gate: int) -> int:
    """Upper bound on the extra components when removing an isolated gate.

    Group its neighbors by their two-edge paths bypassing the gate. Each
    bypass uses another corner of a grid square. If neither other gate is
    adjacent or diagonally opposite, all those connections survive. Removing
    the gate can split its component into at most this many groups.
    """
    pending = set(graph[gate])
    groups = 0
    while pending:
        groups += 1
        stack = [pending.pop()]
        while stack:
            p = stack.pop()
            linked = {q for q in pending if (graph[p] & graph[q]) - {gate}}
            pending -= linked
            stack.extend(linked)
    return groups - 1


def _separators(
    graph: dict[int, frozenset[int]], domain: frozenset[int], contacts: frozenset[int],
) -> Iterator[tuple[int, int, int]]:
    """List each connected three-point extension once in canonical order.

    Nearby gates are neighbors or opposite corners of a complete grid
    square. Use the first nearby pair as the anchor if one exists. Otherwise
    all three gates must touch the target, and their local bounds add.
    Each surviving pair needs one low-link pass for all its third vertices.
    """
    near = {}
    for p in domain:
        diagonals = {
            q for v in graph[p] for q in graph[v]
            if q != p and len(graph[p] & graph[q]) == 2
        }
        near[p] = (graph[p] | diagonals) & domain

    # For three isolated gates, an excluded point or more than nine points
    # without wall contact force a component to fail. Each gate already
    # touches the target, so it can cover at most three missing points.
    needed = 2 if len(domain) < len(graph) or len(domain - contacts) > 9 else 1
    gain = {v: _split_bound(graph, v) for v in contacts}
    covered_tree = len(contacts) == len(graph) and sum(map(len, graph.values())) == 2 * (len(graph) - 1)
    vertices = sorted(domain, key=lambda p: (p not in contacts, -gain.get(p, 0), p))
    rank = {p: i for i, p in enumerate(vertices)}
    limits = [sum(bound >= k for bound in gain.values()) for k in range(needed + 1)]
    for i, a in enumerate(vertices):
        local = [b for b in near[a] if rank[b] > i]
        if not local and not gain.get(a):
            continue
        reduced = {p: neighbors - {a} for p, neighbors in graph.items() if p != a}
        available = domain - {a}
        adjacent = (contacts | graph[a]) & available
        for b in local:
            covered = (adjacent | (graph[b] & available)) - {b}
            if a not in contacts:
                # Neither endpoint touches the target. A neighboring pair
                # needs one attachment, a diagonal pair needs both.
                links = graph[a] | graph[b] if b in graph[a] else graph[a] & graph[b]
                candidates = contacts & links
            elif b not in adjacent:
                candidates = adjacent & graph[b]
            else:
                candidates = covered
            if not candidates:
                continue
            for c in _responses(reduced, b, available, covered, candidates):
                if (c in near[a] and rank[c] < rank[b]) or (c in near[b] and rank[c] < i):
                    continue  # an earlier nearby pair owns this triple
                yield tuple(sorted((a, b, c), key=rank.__getitem__))

        if not gain.get(a):
            continue
        for j in range(i + 1, len(contacts) - 1):
            b = vertices[j]
            if gain[a] + 2 * gain[b] < needed:
                break  # all later bounds are at most gain[b]
            if b in near[a]:
                continue
            stop = limits[max(0, needed - gain[a] - gain[b])]
            candidates = frozenset(vertices[j + 1:stop]) - near[a] - near[b]
            if covered_tree:
                # Removing nonadjacent vertices from a tree leaves exactly
                # 1 + sum(degree - 1) components. The bound is exact and
                # every surviving vertex already touches the target.
                for c in candidates:
                    yield a, b, c
            elif candidates:
                covered = (adjacent | (graph[b] & available)) - {b}
                for c in _responses(reduced, b, available, covered, candidates):
                    yield a, b, c


@lru_cache(maxsize=8)
def _witnesses(diagram: Diagram) -> tuple[tuple[int, tuple[tuple[int, int], ...]], ...]:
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
        if len(region) < 5 or not board.boundary(region) <= target.stones:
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
        # A long corridor can have cubic output. Cache a bit per safe
        # completion instead of three set entries per separator.
        bit = {p: 1 << p if p in safe else 0 for p in empty}
        links = defaultdict(int)
        # Every chamber point needs coverage, including an invader that
        # might be captured. Only initial vacancies can serve as gates.
        wall_neighbors = board.boundary(target.stones) & region
        for a, b, c in _separators(graph, region, wall_neighbors):
            if a not in empty or b not in empty or c not in empty:
                continue
            links[a, b] |= bit[c]
            links[a, c] |= bit[b]
            links[b, c] |= bit[a]

        for (p, q), link in links.items():
            if link.bit_count() < 3:
                continue
            for x, y in ((p, q), (q, p)):
                if x not in liberties or x == diagram.ko or y not in safe:
                    continue
                if y in liberties or y in graph[x]:
                    answers[x][y] = link
    return tuple((x, tuple(pairs.items())) for x, pairs in answers.items() if len(pairs) >= 2)


def triple_cuts(diagram: Diagram, *, compact: bool = False) -> dict[int, dict[int, frozenset[int]]]:
    """Return response choices and their safe completions for each opening.

    The caller checks the opening with play_once. Both levels of later
    choices use initially empty points without prior friendly occupation,
    so each new friendly stone excludes repetition of an earlier board.
    Compact mode preserves every opening but limits the witness per
    opening to eight responses and eight finishes each. The proof needs
    only two and three, respectively.
    """
    witnesses = _witnesses(diagram)
    if not witnesses:
        return {}
    bits = [(p, 1 << p) for p, cell in enumerate(diagram.board.cells) if cell == "."]
    decoded = {}
    results = {}
    for x, pairs in witnesses:
        results[x] = {}
        for y, mask in (sorted(pairs)[:8] if compact else pairs):
            if compact and mask.bit_count() > 8:
                subset = 0
                for _ in range(8):
                    low = mask & -mask
                    subset |= low
                    mask ^= low
                mask = subset
            if mask not in decoded:
                decoded[mask] = frozenset(p for p, bit in bits if bit & mask)
            results[x][y] = decoded[mask]
    return results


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
