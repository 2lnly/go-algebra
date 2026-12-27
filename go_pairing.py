"""Match enclosed liberties to disjoint pairs of adjacent wall extensions.

The caller establishes the enclosure and supplies disjoint sets of interior
points and ports. This module uses only their adjacency on the board.
"""

from __future__ import annotations

from collections import deque
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from go_algebra import Assignments, Board
    from go_enclosure import Enclosure


def _neighbors(
    board: Board, required: frozenset[int], ports: frozenset[int],
) -> dict[int, tuple[int, ...]]:
    from go_algebra import adjacency

    grid = adjacency(board.size)
    return {
        point: tuple(sorted(ports.intersection(grid[point])))
        for point in sorted(required)
    }


def _augment(
    start: int, neighbors: dict[int, tuple[int, ...]], owner: dict[int, int],
) -> bool:
    """Claim one more port for start, reassigning earlier claims if needed."""
    pending = deque([start])
    parent: dict[int, tuple[int, int]] = {}
    while pending:
        point = pending.popleft()
        for port in neighbors[point]:
            other = owner.get(port)
            if other is None:
                # Reverse the alternating path back to the unmatched demand.
                owner[port] = point
                while point != start:
                    point, port = parent[point]
                    owner[port] = point
                return True
            if other != start and other not in parent:
                parent[other] = (point, port)
                pending.append(other)
    return False


def _maximum(
    neighbors: dict[int, tuple[int, ...]],
) -> tuple[dict[int, int], list[int]]:
    """Match two copies of each point, recording every unmatched copy."""
    owner: dict[int, int] = {}
    missing = []
    for point in neighbors:
        for _ in range(2):
            if not _augment(point, neighbors, owner):
                missing.append(point)
    return owner, missing


def covering_pairs(
    board: Board, required: frozenset[int], ports: frozenset[int],
) -> dict[int, tuple[int, int]] | None:
    """Assign two adjacent ports to each required point without reusing any."""
    if 2 * len(required) > len(ports):
        return None
    neighbors = _neighbors(board, required, ports)
    if any(len(choices) < 2 for choices in neighbors.values()):
        return None
    owner, missing = _maximum(neighbors)
    if missing:
        return None
    result = {}
    for point, choices in neighbors.items():
        a, b = (port for port in choices if owner.get(port) == point)
        result[point] = (a, b)
    return result


def pair_candidates(
    board: Board, required: frozenset[int], ports: frozenset[int],
) -> frozenset[int]:
    """Return all ports whose direct coverage leaves a complete pairing."""
    from go_algebra import adjacency

    if not ports:
        return frozenset()
    neighbors = _neighbors(board, required, ports)
    owner, missing = _maximum(neighbors)
    if not missing:
        # A port can only belong to a point it covers directly.
        return ports

    grid = adjacency(board.size)
    result = set()
    for move in sorted(ports):
        covered = required.intersection(grid[move])
        if len(missing) > 2 * len(covered):
            continue
        # Drop covered points. No remaining point touches the chosen port,
        # so reuse every other assignment and repair just the unmatched copies.
        remaining = {port: point for port, point in owner.items() if point not in covered}
        if all(_augment(point, neighbors, remaining) for point in missing if point not in covered):
            result.add(move)
    return frozenset(result)


def demands(board: Board, zone: Enclosure, move: int | None) -> frozenset[int]:
    """Interior points that the opening does not cover by itself."""
    from go_algebra import adjacency

    if move is None:
        return zone.inside
    return zone.inside.difference(adjacency(board.size)[move])


def assign(board: Board, zone: Enclosure, move: int | None) -> Assignments:
    """Record two disjoint ports per remaining demand as a checkable witness."""
    pairs = covering_pairs(board, demands(board, zone, move), zone.ports - {move})
    if not pairs:
        return ()
    return tuple((p, frozenset(pair)) for p, pair in sorted(pairs.items()))


def verify_pairs(board: Board, zone: Enclosure, move: int | None, pairs: Assignments) -> bool:
    """Check the supplied edges and disjointness without performing a matching."""
    if move is not None and move not in zone.ports:
        return False
    return verify_cover(board, demands(board, zone, move), zone.ports - {move}, pairs)


def verify_cover(board: Board, required: frozenset[int], ports: frozenset[int], pairs: Assignments) -> bool:
    """Check two distinct neighboring ports per demand, with no reuse."""
    from go_algebra import adjacency

    if not required or len(pairs) != len(required) or {p for p, _ in pairs} != required:
        return False
    available = set(ports)
    for point, pair in pairs:
        if (type(point) is not int or not isinstance(pair, frozenset)
                or any(type(p) is not int for p in pair) or len(pair) != 2
                or not pair <= available or not pair <= set(adjacency(board.size)[point])):
            return False
        available -= pair
    return True
