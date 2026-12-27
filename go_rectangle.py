"""Two forced eyes inside a rectangle bounded by the target.

The frame names three chamber corners in proof orientation. Start at
row 1, column 2 and build a strip down the left side. A long prefix can
be divided into two eyes. After a short prefix the remaining sides give
reserve strips, with a connection around an obstructed corner if needed.
In large rectangles only the outer two layers must be clear. The corner
connection runs along the second row until it can join the top wall.
Stones of either color in the center cannot cross a completed eye boundary.

For width three, the far end may instead be the physical board edge.
Completing the middle column separates the two entire outer columns.
After a shorter prefix the opposite cap seals a second eye, or private
pairs of side liberties cover all remaining rows including the last.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from go_algebra import Board, Diagram


Frame = tuple[int, int, int]  # top left, bottom left, top right


def _supported(height: int, width: int) -> bool:
    # With only five rows, a four-cell first eye leaves no strip below
    # the cap. The separate center-connection argument needs width ≤ 5.
    return (height >= 6 and width >= 3) or (height == 5 and width in (4, 5))


def rows(board: Board, frame: Frame) -> tuple[tuple[int, ...], ...]:
    """Expand three corner points into rows in the proof's orientation."""
    size = board.size
    if (not isinstance(frame, tuple) or len(frame) != 3
            or any(type(p) is not int or not 0 <= p < size * size for p in frame)):
        raise ValueError("A rectangle frame needs three board points.")
    origin, end, across = frame
    r, c = divmod(origin, size)
    down_r, down_c = divmod(end, size)
    right_r, right_c = divmod(across, size)
    if not ((c == down_c and r != down_r and r == right_r and c != right_c)
            or (r == down_r and c != down_c and c == right_c and r != right_r)):
        raise ValueError("The two sides must follow perpendicular grid lines.")
    height = abs(down_r - r) + abs(down_c - c) + 1
    width = abs(right_r - r) + abs(right_c - c) + 1
    down = (end - origin) // (height - 1)
    right = (across - origin) // (width - 1)
    return tuple(
        tuple(origin + i * down + j * right for j in range(width))
        for i in range(height)
    )


def ends_at_edge(board: Board, grid: tuple[tuple[int, ...], ...]) -> bool:
    """Does the oriented march end at the physical edge of the board?"""
    from go_algebra import adjacency

    end = grid[-1][0]
    step = end - grid[-2][0]
    return end + step not in adjacency(board.size)[end]


def _fits(board: Board, frame: Frame, height: int, width: int, boundary_size: int) -> bool:
    """Only a three-wide chamber can replace the far end with a board edge."""
    if boundary_size == 2 * (height + width):
        return _supported(height, width)
    if width != 3 or height < 2 or boundary_size != 2 * height + width:
        return False
    # The boundary count then guarantees the other three sides all exist.
    return ends_at_edge(board, rows(board, frame))


def required_points(grid: tuple[tuple[int, ...], ...]) -> frozenset[int]:
    """The points that must be empty and free of earlier friendly stones."""
    height, width = len(grid), len(grid[0])
    if height >= 6 and width >= 5:
        return frozenset(
            point for i, row in enumerate(grid)
            for point in (row if i < 2 or i >= height - 2 else row[:2] + row[-2:])
        )
    return frozenset(point for row in grid for point in row)


def _clear(diagram: Diagram, grid: tuple[tuple[int, ...], ...]) -> bool:
    from go_algebra import history_clear

    required = required_points(grid)
    return all(diagram.board.cells[p] == "." for p in required) and history_clear(diagram, required)


def rectangle_plans(diagram: Diagram) -> dict[int, Frame]:
    """Find both march directions from each suitable rectangle corner."""
    board = diagram.board
    if not diagram.target or board.cells[min(diagram.target)] != diagram.to_play:
        return {}
    plans = {}
    # The two outer layers are connected. Their empty component has the
    # exact bounding box even when stones isolate vacancies in the center.
    for component in board.components("."):
        if len(component) < 6:
            continue
        top, bottom = min(component) // board.size, max(component) // board.size
        columns = {p % board.size for p in component}
        left, right = min(columns), max(columns)
        height, width = bottom - top + 1, right - left + 1
        # All supported orientations of this box require the same points.
        if min(height, width) < 2:
            continue
        if 3 not in (height, width) and not _supported(max(height, width), min(height, width)):
            continue
        start = top * board.size + left
        down, across = bottom * board.size + left, top * board.size + right
        corners = (start, down, across) if height >= width else (start, across, down)
        grid = rows(board, corners)
        boundary = board.boundary(frozenset(p for row in grid for p in row))
        if not boundary <= diagram.target or not _clear(diagram, grid):
            continue
        for r, opposite_r in ((top, bottom), (bottom, top)):
            for c, opposite_c in ((left, right), (right, left)):
                origin = r * board.size + c
                vertical = opposite_r * board.size + c
                horizontal = r * board.size + opposite_c
                for h, w, end, across in (
                    (height, width, vertical, horizontal),
                    (width, height, horizontal, vertical),
                ):
                    frame = (origin, end, across)
                    if _fits(board, frame, h, w, len(boundary)):
                        move = origin + (across - origin) // (w - 1)
                        if move != diagram.ko:
                            # A width-three strip has the same opening
                            # from either of its two starting corners.
                            plans.setdefault(move, frame)
    return plans


def verify_rectangle(diagram: Diagram, move: int, frame: Frame) -> bool:
    """Verify the supplied frame directly, without enumerating candidates."""
    board = diagram.board
    if (not diagram.target or board.cells[min(diagram.target)] != diagram.to_play
            or type(move) is not int or move == diagram.ko):
        return False
    try:
        grid = rows(board, frame)
    except ValueError:
        return False
    height, width = len(grid), len(grid[0])
    if move != grid[0][1]:
        return False
    boundary = board.boundary(frozenset(p for row in grid for p in row))
    return (
        boundary <= diagram.target
        and _fits(board, frame, height, width, len(boundary))
        and _clear(diagram, grid)
    )
