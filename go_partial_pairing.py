"""Pair interior points to ports while leaving one small eye unpaired.

The caller establishes wall survival and the full-area history guard.
Disjoint pairs guarantee a permanent extension next to each assigned
point. The sweep can then fill every available point except a singleton
or two adjacent vacancies. The usual small-eye proof finishes the capture.

Only additional openings are returned. Complete matchings and enclosures
that already have a small interior use the simpler existing certificates.
"""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from go_pairing import _augment, _maximum, _neighbors, covering_pairs, demands

if TYPE_CHECKING:
    from go_algebra import Assignments, Board
    from go_enclosure import Enclosure


@lru_cache(maxsize=16)
def _base(board: Board, required: frozenset[int], ports: frozenset[int]):
    """One maximum matching for all openings. Never modify its owner map."""
    neighbors = _neighbors(board, required, ports)
    owner, missing = _maximum(neighbors)
    return neighbors, owner, missing


def _deficient_set(start: int, neighbors: dict[int, tuple[int, ...]], owner: dict[int, int]) -> set[int]:
    """Follow alternating paths from an unmatched copy in a maximum matching.

    All neighboring ports of the reached points are assigned within the
    set. Its unmatched copy proves that at least one point must be dropped.
    """
    reached, pending = {start}, [start]
    while pending:
        for port in neighbors[pending.pop()]:
            point = owner[port]
            if point not in reached:
                reached.add(point)
                pending.append(point)
    return reached


@lru_cache(maxsize=512)
def _residual(
    board: Board, required: frozenset[int], ports: frozenset[int], covered: frozenset[int],
) -> frozenset[int]:
    """Find one omitted singleton or adjacent pair, reusing the original matching."""
    from go_algebra import adjacency
    from go_enclosure import small

    remaining = required - covered
    if small(board, remaining) or 2 * (len(remaining) - 2) > len(ports):
        return frozenset()
    neighbors, original, missing = _base(board, required, ports)
    if not missing or len(missing) > 2 * (len(covered) + 2):
        return frozenset()

    # Only a directly covered demand could own the opening port. Every
    # other assignment survives, so repair only previously unmatched copies.
    owner = {p: point for p, point in original.items() if point not in covered}
    gaps = [p for p in missing if p not in covered and not _augment(p, neighbors, owner)]
    if not gaps or len(gaps) > 4:
        return frozenset()
    if small(board, frozenset(gaps)):
        return frozenset(gaps)

    # Demands of one checkerboard color use ports of the other color.
    # A small eye omits at most one demand of each color. That demand
    # must hit every deficient set on its side of the bipartition.
    groups = [[], []]
    for point in gaps:
        row, col = divmod(point, board.size)
        groups[(row + col) % 2].append(point)
    if any(len(group) > 2 for group in groups):
        return frozenset()
    options = [
        set.intersection(*(_deficient_set(p, neighbors, owner) for p in set(group)))
        for group in groups if group
    ]
    grid = adjacency(board.size)
    for point in sorted(options[0]):
        # With a deficiency on only one side, removing an extra point of
        # the other color cannot help. Otherwise test only adjacent pairs.
        if len(options) == 1:
            omissions = (frozenset({point}),)
        else:
            omissions = (frozenset({point, q}) for q in grid[point] if q in options[1])
        for omitted in omissions:
            trial = {p: item for p, item in owner.items() if item not in omitted}
            if all(_augment(p, neighbors, trial) for p in gaps if p not in omitted):
                return omitted
    return frozenset()


def pair_candidates(
    board: Board, required: frozenset[int], ports: frozenset[int],
) -> frozenset[int]:
    """Additional attacking ports certified by a nonempty partial pairing."""
    from go_algebra import adjacency

    # One port covers at most four demands and the eye holds at most two.
    if not ports or 2 * (len(required) - 6) > len(ports) - 1:
        return frozenset()
    grid = adjacency(board.size)
    return frozenset(
        move for move in ports
        if _residual(board, required, ports, required.intersection(grid[move]))
    )


def assign(board: Board, zone: Enclosure, move: int | None) -> Assignments:
    """Supply two private ports for every demand except the chosen eye."""
    if move is not None and move not in zone.ports:
        return ()
    required = demands(board, zone, move)
    omitted = _residual(board, zone.inside, zone.ports, zone.inside - required)
    if not omitted:
        return ()
    pairs = covering_pairs(board, required - omitted, zone.ports - {move})
    return tuple((p, frozenset(pair)) for p, pair in sorted((pairs or {}).items()))


def verify_pairs(board: Board, zone: Enclosure, move: int | None, pairs: Assignments) -> bool:
    """Check only the given disjoint edges and the geometry of the omitted eye."""
    from go_algebra import adjacency
    from go_enclosure import small

    if not pairs or (move is not None and move not in zone.ports):
        return False
    required = demands(board, zone, move)
    assigned = frozenset(p for p, _ in pairs)
    if len(assigned) != len(pairs) or not assigned < required or small(board, required):
        return False
    if not small(board, required - assigned):
        return False
    available = set(zone.ports) - {move}
    for point, pair in pairs:
        if len(pair) != 2 or not pair <= available or not pair.issubset(adjacency(board.size)[point]):
            return False
        available -= pair
    return True
