"""Two long strips joined by a third. The opposite side can stay open."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from go_rectangle import Frame, rows

if TYPE_CHECKING:
    from go_algebra import Board, Diagram


@dataclass(frozen=True)
class Sides:
    required: frozenset[int]
    far: tuple[int, ...]  # right edge, from the top down
    right_start: int     # first backing point when working up the right edge


def _run(board: Board, start: int, step: int) -> tuple[int, ...]:
    """Follow an empty line, with no wrapping at a horizontal edge."""
    from go_algebra import adjacency

    grid = adjacency(board.size)
    result = []
    p = start
    while board.cells[p] == ".":
        result.append(p)
        if p + step not in grid[p]:
            break
        p += step
    return tuple(result)


def geometry(diagram: Diagram, frame: Frame) -> Sides | None:
    """Check all walls and caps directly in the submitted orientation."""
    from go_algebra import adjacency, history_clear

    board = diagram.board
    try:
        grid = rows(board, frame)
    except ValueError:
        return None
    if len(grid) < 6 or len(grid[0]) < 4:
        return None
    down, right = grid[1][0] - grid[0][0], grid[0][1] - grid[0][0]
    neighbors = adjacency(board.size)

    def wall(p, step):
        return p + step in neighbors[p] and p + step in diagram.target

    top = grid[0]
    left = tuple(row[0] for row in grid)
    far = _run(board, top[-1], down)
    if len(far) < 3:
        return None
    for edge, outward in ((top, -down), (left, -right), (far, right)):
        if not all(wall(p, outward) for p in edge):
            return None
    for tip, inside in ((left[-1], right), (far[-1], -right)):
        if not wall(tip, down) or not wall(tip + inside, down):
            return None
    # The top frame guarantees the inward neighbors of both side
    # strips exist, even when one strip extends beyond the other.
    required = frozenset(top + grid[1] + left + far +
                         tuple(p + right for p in left) + tuple(p - right for p in far))
    if board.empty_in(required) != required or not history_clear(diagram, required):
        return None
    return Sides(required, far, far[-1] - right)


def verify_sides(diagram: Diagram, move: int, frame: Frame) -> bool:
    if (not diagram.target or diagram.board.cells[min(diagram.target)] != diagram.to_play
            or type(move) is not int or move == diagram.ko):
        return False
    return geometry(diagram, frame) is not None and move == rows(diagram.board, frame)[0][1]


def plans(diagram: Diagram) -> dict[int, Frame]:
    """An empty corner with two perpendicular friendly walls fixes the axes."""
    from go_algebra import adjacency

    board = diagram.board
    if not diagram.target or board.cells[min(diagram.target)] != diagram.to_play:
        return {}
    neighbors = adjacency(board.size)
    result = {}
    for p in sorted(board.empty_in(board.boundary(diagram.target))):
        axes = [p - q for q in neighbors[p] if q in diagram.target]
        for down in axes:
            for right in axes:
                if abs(down) == abs(right) or p + right == diagram.ko:
                    continue
                left, top = _run(board, p, down), _run(board, p, right)
                if len(left) < 6 or len(top) < 4:
                    continue
                frame = p, left[-1], top[-1]
                if verify_sides(diagram, p + right, frame):
                    result.setdefault(p + right, frame)
    return result
