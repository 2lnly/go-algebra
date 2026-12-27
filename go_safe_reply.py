"""Guarantee life by separator choices even with the attacker moving first.

Two distinct first gates are liberties of the target. One attack cannot
occupy both or capture the target. A free gate either closes two eyes or
attaches at least three possible finishes to the target. At most one finish
is occupied before the first gate is taken. At least two are then liberties,
so the next attack cannot capture the target or obstruct every finish.

Each certified eye ends surrounded by the extended chain. Every point,
including one already occupied by an enemy, must touch the boundary.
An intruder filling a whole component has no liberty and is captured at
closure. A separate vital eye may supply one of the two components. No
attacker playing there can fill it while a gate outside remains available.

The attacker's current ko does not constrain a later defensive turn. Each
gate is a first friendly occupation on a point also clear of friendly stones
throughout the supplied history. No response can repeat an earlier board.
"""

from __future__ import annotations

from go_algebra import Assignments, Chain, Diagram, adjacency, target_chain
from go_double_cut import _responses, eye_components


def _context(diagram: Diagram) -> tuple[Chain, frozenset[int], frozenset[int]] | None:
    """Find forbidden gates and any independent vital eye."""
    if not diagram.target:
        return None
    target = target_chain(diagram)
    if target.color == diagram.to_play:
        return None
    unsafe = frozenset(
        p for past in diagram.forbidden for p, stone in enumerate(past)
        if stone == target.color
    )
    if len(target.liberties - unsafe) < 2:
        return None
    board = diagram.board
    wall_neighbors = board.boundary(target.stones)
    eyes = [
        region for region in board.regions(target.color)
        if region <= wall_neighbors and board.boundary(region) <= target.stones
    ]
    if len(eyes) >= 2:
        return None  # The stronger pass-life certificate already applies.
    return target, unsafe, eyes[0] if eyes else frozenset()


def replies(diagram: Diagram) -> dict[int, frozenset[int]]:
    """Map defensive gates to their safe finishes. An empty set closes directly."""
    context = _context(diagram)
    if context is None:
        return {}
    target, unsafe, eye = context
    board = diagram.board
    grid = adjacency(board.size)
    result = {}
    for region in board.regions(target.color):
        entries = (region & target.liberties) - unsafe
        if not entries or not board.boundary(region) <= target.stones:
            continue
        extra = eye - region
        need = 1 if extra else 2
        pending = []
        for y in sorted(entries):
            if len(eye_components(diagram, frozenset({y}))) >= need:
                result[y] = frozenset()
            else:
                pending.append(y)
        if not pending:
            continue

        # The disjoint eye, if present, remains an intact component in
        # the low-link count. Neither gate can be selected from that eye.
        area = region | extra
        graph = {p: area.intersection(grid[p]) for p in area}
        empty = board.empty_in(area)
        wall_neighbors = area & board.boundary(target.stones)
        for y in pending:
            covered = (wall_neighbors - {y}) | graph[y]
            eligible = (covered & region & empty) - unsafe
            if len(eligible) >= 3:
                options = _responses(graph, y, area, covered, eligible)
                if len(options) >= 3:
                    result[y] = options
    return result if len(result) >= 2 else {}


def verify_replies(diagram: Diagram, rows: Assignments) -> bool:
    """Check just the submitted gates by flooding their original components."""
    context = _context(diagram)
    if context is None or not isinstance(rows, tuple) or len(rows) < 2:
        return False
    target, unsafe, eye = context
    grid = adjacency(diagram.board.size)
    seen = set()
    for row in rows:
        if not isinstance(row, tuple) or len(row) != 2:
            return False
        y, options = row
        if (type(y) is not int or y not in target.liberties or y in unsafe or y in seen
                or not isinstance(options, frozenset)):
            return False
        seen.add(y)
        need = 1 if eye and y not in eye else 2
        if not options:
            if len(eye_components(diagram, frozenset({y}))) < need:
                return False
        else:
            if len(options) < 3:
                return False
            for z in options:
                if (type(z) is not int or z == y or z in unsafe
                        or (z not in target.liberties and z not in grid[y])
                        or len(eye_components(diagram, frozenset({y, z}))) < need):
                    return False
    return True
