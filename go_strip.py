"""Force a vital region along the side of the target.

Number the edge e[0..n-1] and the parallel backing row b[0..n-1].
Only e[0] may already contain an opponent. Play b[0], joining the
target. After extending through b[i], both e[i+1] and b[i+1] are free
liberties before the opposing turn. The former already touched the
target and the latter touches b[i]. If e[i+1] remains free, close
there. Otherwise extend through b[i+1]. The last backing stone closes
the whole edge. Each enclosed edge point touches the new chain. Even
if the entire prefix contains opponents, closure takes that chain's
last liberty and captures it before the suicide check.

An independent vital region supplies the other eye. Alternatively,
three disjoint reserve strips suffice. At most one opposing play can
leave the first strip before closure, and at most one more occurs
before the next friendly turn. One reserve strip is still untouched.

Two reserves suffice for a long first strip with a start at either
end. After a short closure the unused tail is the third reserve.
After a long closure the forced edge stones can be removed, leaving
at least four empty points and two possible internal cuts.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from go_algebra import Board, Chain, Diagram

Strip = tuple[tuple[int, ...], tuple[int, ...]]
Plan = tuple[Strip, ...]


def _strip(
    board: Board, target: Chain, start: int, move: int, step: int, unsafe: frozenset[int],
) -> Strip | None:
    """Trace a full straight edge between two existing caps or board ends."""
    from go_algebra import adjacency

    grid = adjacency(board.size)
    if move not in target.liberties or start not in grid[move]:
        return None
    offset = move - start
    if abs(step) != (board.size if abs(offset) == 1 else 1):
        return None
    if start - step in grid[start] and start - step not in target.stones:
        return None
    edge, backing = [], []
    point = start
    while point not in target.stones:
        neighbors = grid[point]
        flank, back = point - offset, point + offset
        # A split can use the first edge point only after the safe
        # opening stone has joined the target and ruled out past boards.
        invaded_start = point == start and board.cells[point] not in (".", target.color)
        if ((not invaded_start and point not in target.liberties) or (edge and point in unsafe)
                or (flank in neighbors and flank not in target.stones)
                or back not in neighbors or board.cells[back] != "." or back in unsafe):
            return None
        edge.append(point)
        backing.append(back)
        if point + step not in neighbors:
            break
        point += step
    return (tuple(edge), tuple(backing)) if len(edge) >= 2 else None


def _eyes(board: Board, target: Chain) -> tuple[frozenset[int], ...]:
    """Independent vital regions, each bounded solely by the target."""
    return tuple(
        region for region in board.regions(target.color)
        if board.boundary(region) <= target.stones
        and (empty := board.empty_in(region)) and empty <= target.liberties
    )


def _unsafe(diagram: Diagram) -> frozenset[int]:
    # Each possible friendly placement is on an initially vacant point,
    # and is its first friendly occupation during the strategy.
    return frozenset(
        p for past in diagram.forbidden for p, color in enumerate(past)
        if color == diagram.to_play
    )


def _reversible(target: Chain, first: Strip) -> bool:
    """The far end can supply a third reserve if the first eye is short."""
    edge, backing = first
    # A pre-existing enemy at the start means closure immediately
    # frees the whole prefix. Otherwise recapture can cost one point.
    threshold = 6 if edge[0] in target.liberties else 5
    return len(edge) >= threshold and backing[-1] in target.liberties


def _reserves(compatible: list[int], choices: int, *, allow_pair: bool) -> tuple[int, ...]:
    """Prefer a triangle, otherwise use an edge if the tail can help."""
    pair = ()
    while choices:
        i = (choices & -choices).bit_length() - 1
        choices &= choices - 1
        rest = choices & compatible[i]
        if allow_pair and rest and not pair:
            pair = i, (rest & -rest).bit_length() - 1
        while rest:
            j = (rest & -rest).bit_length() - 1
            rest &= rest - 1
            common = rest & compatible[j]
            if common:
                return i, j, (common & -common).bit_length() - 1
    return pair


def strip_plans(diagram: Diagram) -> dict[int, Plan]:
    """Find one certified plan per opening using only the original grid."""
    from go_algebra import adjacency, target_chain

    if not diagram.target or (target := target_chain(diagram)).color != diagram.to_play:
        return {}
    board, unsafe = diagram.board, _unsafe(diagram)
    grid = adjacency(board.size)
    strips = []
    for move in sorted(target.liberties - unsafe):
        for start in grid[move]:
            stride = board.size if abs(move - start) == 1 else 1
            for step in (-stride, stride):
                strip = _strip(board, target, start, move, step, unsafe)
                if strip:
                    strips.append(strip)
    if not strips:
        return {}

    eyes = _eyes(board, target)
    footprints = [frozenset(edge + backing) for edge, backing in strips]
    compatible = []
    result = {}
    for i, strip in enumerate(strips):
        move = strip[1][0]
        if move == diagram.ko or move in result:
            continue
        if any(eye.isdisjoint(footprints[i]) for eye in eyes):
            result[move] = (strip,)
        elif len(strips) >= 3:
            if not compatible:
                compatible = [
                    sum(1 << j for j, other in enumerate(footprints) if cells.isdisjoint(other))
                    for cells in footprints
                ]
            reserves = _reserves(compatible, compatible[i], allow_pair=_reversible(target, strip))
            if reserves:
                result[move] = (strip,) + tuple(strips[j] for j in reserves)
    return result


def verify_strip(diagram: Diagram, move: int, plan: Plan) -> bool:
    """Check all supplied rows, their disjointness and the second-eye witness."""
    from go_algebra import target_chain

    if (not diagram.target or type(move) is not int or move == diagram.ko
            or not isinstance(plan, tuple) or len(plan) not in (1, 3, 4)):
        return False
    target = target_chain(diagram)
    if target.color != diagram.to_play:
        return False
    used: set[int] = set()
    unsafe = _unsafe(diagram)
    for strip in plan:
        if (not isinstance(strip, tuple) or len(strip) != 2
                or any(not isinstance(row, tuple) or len(row) < 2 for row in strip)):
            return False
        edge, backing = strip
        if (any(type(p) is not int for p in edge + backing)
                or not used.isdisjoint(edge + backing)
                or _strip(diagram.board, target, edge[0], backing[0], edge[1] - edge[0], unsafe) != strip):
            return False
        used.update(edge + backing)
    if move != plan[0][1][0]:
        return False
    if len(plan) == 3:
        return _reversible(target, plan[0])
    return len(plan) == 4 or any(used.isdisjoint(eye) for eye in _eyes(diagram.board, target))
