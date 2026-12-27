"""An asymmetric 4x4 defense with a preferred wall connection.

Labels match DIAGONAL.md. The only optional enemy locations are
a,d,e,h,j. The eleven vacant points give fifteen ways to close the eyes. FLANK.md
proves which choices remain free by counting outside interference.
The recognizer only checks the original board and its symmetries.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from go_diagonal import checked_square, squares
from go_first_attack import rotations
from go_rectangle import Frame, rows

if TYPE_CHECKING:
    from go_algebra import Board, Diagram


def labels(grid: tuple[tuple[int, ...], ...]) -> dict[str, int]:
    return dict(zip("abcdePfghiQjklmn", (p for row in grid for p in row), strict=True))


def verify_flank(diagram: Diagram, move: int, frame: Frame) -> bool:
    grid = checked_square(diagram, move, frame)
    if grid is None:
        return False
    points = labels(grid)
    return all(diagram.board.cells[points[k]] == "." for k in "bcPfgiQklmn")


def plans(diagram: Diagram) -> dict[int, Frame]:
    """Two distinct hands for each of the four central openings."""
    result = {}
    for base in squares(diagram):
        origin, end, across = base
        for frame in rotations(base) + rotations((origin, across, end)):
            move = rows(diagram.board, frame)[1][2]
            if move not in result and verify_flank(diagram, move, frame):
                result[move] = frame
    return result


def guide(board: Board, frame: Frame) -> dict:
    """Use the submitted orientation for the CLI, SGF and editor."""
    names = {key: board.coord(p) for key, p in labels(rows(board, frame)).items()}

    def group(keys):
        return [names[k] for k in keys]

    return {
        "start": "Connect at {g} if free. Only if blocked, connect at {c}.".format(**names),
        "routes": [
            {
                "anchor": names["g"], "first": group("bc"), "second": group("PQl"),
                "note": (
                    "Secure one of {b}, {c} and one of {P}, {Q}, {l}. Take a last remaining "
                    "choice first. If both {b} and {c} are blocked, take {i}, then {l}. "
                    "If {l} is blocked, take {Q} and then either {k} or {n}."
                ).format(**names),
            },
            {
                "anchor": names["c"], "first": group("Q"), "second": group("nml"),
                "note": (
                    "Take {Q} and then any free point among {n}, {m} and {l}. "
                    "If {Q} is blocked, take {i}, then {l}. If {l} is blocked too, "
                    "take {P} and then either {k} or {m}."
                ).format(**names),
            },
        ],
    }


def instructions(board: Board, frame: Frame) -> str:
    options = guide(board, frame)
    return options["start"] + " " + " ".join(
        f"After {route['anchor']}, " + route["note"][0].lower() + route["note"][1:]
        for route in options["routes"]
    )
