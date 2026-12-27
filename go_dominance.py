"""A single invading chain can dominate the target's entire escape space.

Let P contain every vacant component touching the target T inside a sealed
chamber. Every point of P must touch the invading chain A. Require at least
one other vacant component Q, bounded only by A and the board edges.

While both chains survive, T can extend only within P. A surviving T needs
an empty liberty there, so A also has a liberty in P. The defender cannot
fill the last point of Q while P supplies this liberty. Such a play would
capture nothing and leave a connected group in Q with no liberties. Nor
can a play in P take A, which still has a liberty in Q. Thus A cannot be
the first chain to fall, even when the defender moves first.

The attacker keeps taking a liberty of T. Every extension permanently
joins A and leaves Q intact. Captured detached defenders can only reopen
points in P, and each attacking turn occupies a fresh one. Capture follows
in at most |P| such attacks. Local attacker stones increase monotonically,
and the chamber's history guard excludes every supplied repetition.
"""

from __future__ import annotations

from dataclasses import replace

from go_algebra import Board, Certificate, Chain, Diagram, adjacency, sealed_chamber, target_chain


def _invasion(
    diagram: Diagram, area: frozenset[int], support: Certificate | None, defender_first: bool,
) -> tuple[Chain, tuple[Chain, ...]] | None:
    """Check the full chamber, the outside wall, and the attacker's history."""
    if not diagram.target:
        return None
    board, target = diagram.board, target_chain(diagram)
    if defender_first != (diagram.to_play == target.color):
        return None
    attacker = "X" if target.color == "O" else "O"
    attack = replace(diagram, to_play=attacker, ko=None) if defender_first else diagram
    if not sealed_chamber(attack, area, support):
        return None
    if support is not None:
        if support.color != attacker or any(region & area for region in support.regions):
            return None
        if not board.boundary(target.stones) - area and (support.chains or support.regions):
            return None
    chains = tuple(c for c in board.chains() if c.stones & area)
    return (target, chains) if chains else None


def private_space(
    board: Board, target: Chain, area: frozenset[int], move: int | None,
) -> frozenset[int]:
    """Return the private points only if every reachable vacancy is covered."""
    vacant = board.empty_in(area) - {move}
    pending = list(target.liberties - {move})
    if not pending or not vacant - target.liberties:
        return frozenset()
    covered = board.boundary(area - vacant)
    reached = set(pending)
    grid = adjacency(board.size)
    while pending:
        point = pending.pop()
        if point not in covered:
            return frozenset()
        for neighbor in grid[point]:
            if neighbor in vacant and neighbor not in reached:
                pending.append(neighbor)
                reached.add(neighbor)
    # The unvisited components have no contact with T or any point of P.
    return vacant - reached


def dominance_points(
    diagram: Diagram, area: frozenset[int], support: Certificate | None = None,
) -> frozenset[int]:
    """Propose common liberties joining every invader into one protected chain."""
    invasion = _invasion(diagram, area, support, defender_first=False)
    if invasion is None:
        return frozenset()
    target, chains = invasion
    candidates = area.intersection(*(c.liberties for c in chains)) - {diagram.ko}
    # The connecting stone already touches an invader. Any target liberty
    # lacking that contact must gain it through this stone.
    missing = target.liberties - frozenset().union(*(c.liberties for c in chains))
    for point in missing:
        candidates = candidates.intersection(adjacency(diagram.board.size)[point])
        if not candidates:
            return frozenset()
    return frozenset(
        p for p in candidates if private_space(diagram.board, target, area, p)
    )


def verify_dominance(
    diagram: Diagram, area: frozenset[int], move: int | None = None,
    support: Certificate | None = None,
) -> bool:
    """Check one proposed opening, or the existing invasion on the defender's turn."""
    invasion = _invasion(diagram, area, support, defender_first=move is None)
    if invasion is None:
        return False
    target, chains = invasion
    if move is None:
        if len(chains) != 1:
            return False
    elif (type(move) is not int or move == diagram.ko or move not in area
          or any(move not in c.liberties for c in chains)):
        return False
    return bool(private_space(diagram.board, target, area, move))
