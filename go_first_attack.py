"""A rectangular chamber with an extra opposing turn.

Orient the first disturbance away from the initial side. Four rotations
cover the outer band in a large rectangle. At widths four and five we
reflect along the two axes to cover four quadrants. See FIRST_ATTACK.md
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
        if len(region) < 19:
            continue
        top, bottom = min(region) // board.size, max(region) // board.size
        columns = {p % board.size for p in region}
        left, right = min(columns), max(columns)
        h, w = bottom - top + 1, right - left + 1
        if min(h, w) >= 4 and max(h, w) >= 5:
            start = top * board.size + left
            end, across = bottom * board.size + left, top * board.size + right
            yield (start, across, end) if h < 6 and w > h else (start, end, across)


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
    if not (min(h, w) >= 6 or (w in (4, 5) and h >= 5)):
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
    """Check the four directions for a rectangle or a 4 by 4 diagonal."""
    if not diagram.target or diagram.to_play == diagram.board.cells[min(diagram.target)]:
        return False
    checked = _chamber(diagram, frame)
    if checked is not None:
        return not checked[1]
    from go_diagonal import verify_rotations

    return verify_rotations(diagram, frame)


def reserve(diagram: Diagram) -> Frame | None:
    return next((frame for frame in _frames(diagram) if verify_reserve(diagram, frame)), None)


def verify_response(diagram: Diagram, move: int, frame: Frame) -> bool:
    """The intruder must leave two specific starting strips available."""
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
    zone = grid[2:] if len(grid[0]) <= 5 else grid[-2:]
    return (diagram.board.cells[point] != diagram.to_play
            and any(point in row[2:] for row in zone))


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
    """Describe disjoint attack zones using two corners each."""
    board = diagram.board
    result = []
    base = rows(board, frame)
    h, w = len(base), len(base[0])
    if h == w == 4:
        from go_diagonal import zones

        return zones(board, frame)
    if w <= 5:
        # Split into halves. For odd lengths assign the middle line to
        # the lower or right half, fixing the tie deterministically.
        origin, end, across = frame
        far = end + across - origin
        zones = ((frame, h // 2, w // 2),
                 ((across, far, origin), h // 2, w - w // 2),
                 ((far, across, end), h - h // 2, w - w // 2),
                 ((end, origin, far), h - h // 2, w // 2))
    else:
        zones = tuple((f, -2, 2) for f in rotations(frame))
    for direction, r, c in zones:
        grid = rows(board, direction)
        result.append({
            "from": board.coord(grid[r][c]),
            "to": board.coord(grid[-1][-1]),
            "response": board.coord(grid[0][1]),
            "frame": [board.coord(p) for p in direction],
        })
    return result
