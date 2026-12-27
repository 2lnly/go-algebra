"""A rectangular chamber with an extra opposing turn.

Orient the first disturbance toward the last two rows, away from the
initial side. Four rotations cover the entire outer band. An attack in
the center is irrelevant to the ordinary boundary proof. See FIRST_ATTACK.md
for the strip and corner arguments. This module operates on coordinates
and the original board only.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from go_rectangle import Frame, required_points, rows

if TYPE_CHECKING:
    from go_algebra import Diagram


def rotations(frame: Frame) -> tuple[Frame, ...]:
    origin, end, across = frame
    far = end + across - origin
    return ((origin, end, across), (across, origin, far),
            (far, across, end), (end, far, origin))


def _frames(diagram: Diagram):
    """One corner frame per rectangular component bounded by the target."""
    if not diagram.target:
        return
    board = diagram.board
    # Removing a single point cannot disconnect the two-layer ring.
    # Its empty component still determines all four extreme coordinates.
    for region in board.components("."):
        if len(region) < 31:
            continue
        top, bottom = min(region) // board.size, max(region) // board.size
        columns = {p % board.size for p in region}
        left, right = min(columns), max(columns)
        h, w = bottom - top + 1, right - left + 1
        if min(h, w) >= 6:
            yield (top * board.size + left, bottom * board.size + left, top * board.size + right)


def protected(grid: tuple[tuple[int, ...], ...]) -> frozenset[int]:
    """Two outer layers plus the inward connections at the four corners."""
    return required_points(grid) | {grid[r][c] for r in (2, -3) for c in (2, -3)}


def _chamber(diagram: Diagram, frame: Frame):
    """Check the rectangle directly, independently of how it was found."""
    if not diagram.target:
        return None
    board = diagram.board
    try:
        grid = rows(board, frame)
    except ValueError:
        return None
    h, w = len(grid), len(grid[0])
    if min(h, w) < 6:
        return None
    area = frozenset(p for row in grid for p in row)
    wall = board.boundary(area)
    if len(wall) != 2 * (h + w) or not wall <= diagram.target:
        return None
    color = board.cells[min(diagram.target)]
    required = protected(grid)
    if any(past[p] == color for past in diagram.forbidden for p in required):
        return None
    return grid, required - board.empty_in(required)


def verify_reserve(diagram: Diagram, frame: Frame) -> bool:
    """With a clear protected set the defender has all four directions."""
    if not diagram.target or diagram.to_play == diagram.board.cells[min(diagram.target)]:
        return False
    checked = _chamber(diagram, frame)
    return checked is not None and not checked[1]


def reserve(diagram: Diagram) -> Frame | None:
    return next((frame for frame in _frames(diagram) if verify_reserve(diagram, frame)), None)


def verify_response(diagram: Diagram, move: int, frame: Frame) -> bool:
    """One intruder must lie in the bottom band, excluding the left corner."""
    if (not diagram.target or diagram.to_play != diagram.board.cells[min(diagram.target)]
            or type(move) is not int or diagram.ko == move):
        return False
    checked = _chamber(diagram, frame)
    if checked is None:
        return False
    grid, occupied = checked
    if move != grid[0][1] or len(occupied) != 1:
        return False
    point = next(iter(occupied))
    return (diagram.board.cells[point] != diagram.to_play
            and point in grid[-2][2:] + grid[-1][2:])


def responses(diagram: Diagram) -> dict[int, Frame]:
    result = {}
    for base in _frames(diagram):
        origin, end, across = base
        for frame in rotations(base) + rotations((origin, across, end)):
            move = rows(diagram.board, frame)[0][1]
            if verify_response(diagram, move, frame):
                result[move] = frame
    return result


def sectors(diagram: Diagram, frame: Frame) -> list[dict]:
    """Describe four disjoint rectangles using two corners each."""
    board = diagram.board
    result = []
    for direction in rotations(frame):
        grid = rows(board, direction)
        result.append({
            "from": board.coord(grid[-2][2]),
            "to": board.coord(grid[-1][-1]),
            "response": board.coord(grid[0][1]),
            "frame": [board.coord(p) for p in direction],
        })
    return result
