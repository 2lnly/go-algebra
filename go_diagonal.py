"""Orient a square so eight free points can protect two eyes.

    a b c d
    e P f g
    h i Q j
    k l m n

The opening f can attach through c or g. Reserve h,l for i. If c
attaches, close at g or j. Blocking both costs every opposing turn
away from the reserve, leaving i free to make a diagonal barrier.
Reflect across d,k for the other anchor. See DIAGONAL.md.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from go_first_attack import rotations
from go_rectangle import Frame, rows

if TYPE_CHECKING:
    from go_algebra import Board, Diagram


@dataclass(frozen=True)
class Diagonal:
    opening: int
    anchors: tuple[int, int]
    reserve: tuple[int, int]
    opposite: int
    ends: tuple[int, int]

    def required(self) -> frozenset[int]:
        return frozenset((self.opening, *self.anchors, *self.reserve, self.opposite, *self.ends))

    def guide(self, board: Board) -> dict:
        c, g = self.anchors
        j, b = self.ends
        name = board.coord
        return {
            "reserve": [name(p) for p in self.reserve],
            "opposite": name(self.opposite),
            "anchors": {name(c): [name(g), name(j)], name(g): [name(c), name(b)]},
        }


def formation(grid: tuple[tuple[int, ...], ...]) -> Diagonal:
    """Read points in proof coordinates from a checked four-by-four grid."""
    return Diagonal(grid[1][2], (grid[0][2], grid[1][3]), (grid[2][0], grid[3][1]),
                    grid[2][1], (grid[2][3], grid[0][1]))


def checked_square(diagram: Diagram, move: int, frame: Frame) -> tuple[tuple[int, ...], ...] | None:
    """Common wall, opening and repetition checks for 4×4 strategies."""
    board = diagram.board
    if (not diagram.target or diagram.to_play != board.cells[min(diagram.target)]
            or type(move) is not int or move == diagram.ko):
        return None
    try:
        grid = rows(board, frame)
    except ValueError:
        return None
    if len(grid) != 4 or len(grid[0]) != 4 or move != grid[1][2]:
        return None
    area = frozenset(p for row in grid for p in row)
    boundary = board.boundary(area)
    # The opening stays on the board through every later friendly
    # placement, so it alone excludes the entire supplied history.
    if (len(boundary) != 16 or not boundary <= diagram.target
            or any(board.cells[p] == diagram.to_play for p in area)
            or any(past[move] == diagram.to_play for past in diagram.forbidden)):
        return None
    return grid


def verify_diagonal(diagram: Diagram, move: int, frame: Frame) -> bool:
    """Check the submitted orientation without finding any alternative."""
    grid = checked_square(diagram, move, frame)
    return grid is not None and all(diagram.board.cells[p] == "." for p in formation(grid).required())


def squares(diagram: Diagram):
    """Find exact 4 by 4 nonfriendly components, including occupied points."""
    board = diagram.board
    if not diagram.target:
        return
    for area in board.regions(board.cells[min(diagram.target)]):
        if len(area) != 16:
            continue
        p = min(area)
        if p % board.size + 4 > board.size or p // board.size + 4 > board.size:
            continue
        if all(p + i * board.size + j in area for i in range(4) for j in range(4)):
            yield p, p + 3 * board.size, p + 3


def plans(diagram: Diagram) -> dict[int, Frame]:
    result = {}
    for square in squares(diagram):
        # The reflection fixing the two free centers just exchanges
        # the two anchors. Four rotations exhaust the distinct masks.
        for frame in rotations(square):
            move = formation(rows(diagram.board, frame)).opening
            if verify_diagonal(diagram, move, frame):
                result[move] = frame
    return result


def verify_rotations(diagram: Diagram, frame: Frame) -> bool:
    """All four defenses must work on the same input. No attack is played."""
    if not diagram.target or diagram.to_play == diagram.board.cells[min(diagram.target)]:
        return False
    try:
        grid = rows(diagram.board, frame)
    except ValueError:
        return False
    if len(grid) != 4 or len(grid[0]) != 4:
        return False
    defense = replace(diagram, to_play=diagram.board.cells[min(diagram.target)], ko=None)
    for direction in rotations(frame):
        shape = formation(rows(diagram.board, direction))
        if not verify_diagonal(defense, shape.opening, direction):
            return False
    return True


def reserve(diagram: Diagram) -> Frame | None:
    return next((frame for frame in squares(diagram) if verify_rotations(diagram, frame)), None)


def zones(board: Board, frame: Frame) -> list[dict]:
    """The four rotations of e,P and m,n partition the entire square."""
    result = []
    for direction in rotations(frame):
        grid = rows(board, direction)
        shape = formation(grid)
        for left, right in ((grid[1][0], grid[1][1]), (grid[3][2], grid[3][3])):
            result.append({
                "from": board.coord(left), "to": board.coord(right),
                "response": board.coord(shape.opening),
                "frame": [board.coord(p) for p in direction],
                "diagonal": shape.guide(board),
            })
    return result
