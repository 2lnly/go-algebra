"""Two forced eyes inside one empty rectangle surrounded by the target.

The frame names three chamber corners in proof orientation. Start at
row 1, column 2 and build a strip down the left side. A long prefix can
be divided into two eyes. After a short prefix the remaining sides give
reserve strips, with a connection around an obstructed corner if needed.
The rectangular geometry certifies the whole construction.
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


def _sealed(diagram: Diagram, area: frozenset[int], height: int, width: int) -> bool:
    from go_algebra import history_clear

    # An edge of the board cannot substitute for any of the four walls.
    boundary = diagram.board.boundary(area)
    return (
        len(boundary) == 2 * (height + width)
        and boundary <= diagram.target
        and history_clear(diagram, area)
    )


def rectangle_plans(diagram: Diagram) -> dict[int, Frame]:
    """Find both march directions from each suitable rectangle corner."""
    board = diagram.board
    if not diagram.target or board.cells[min(diagram.target)] != diagram.to_play:
        return {}
    plans = {}
    for area in board.components("."):
        if len(area) < 18:
            continue
        top, bottom = min(area) // board.size, max(area) // board.size
        columns = {p % board.size for p in area}
        left, right = min(columns), max(columns)
        height, width = bottom - top + 1, right - left + 1
        if len(area) != height * width or not _sealed(diagram, area, height, width):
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
                    if _supported(h, w):
                        move = origin + (across - origin) // (w - 1)
                        if move != diagram.ko:
                            # A width-three strip has the same opening
                            # from either of its two starting corners.
                            plans.setdefault(move, (origin, end, across))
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
    if not _supported(height, width) or move != grid[0][1]:
        return False
    area = frozenset(p for row in grid for p in row)
    return board.empty_in(area) == area and _sealed(diagram, area, height, width)
