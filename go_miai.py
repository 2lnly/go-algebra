"""Prove that a single extension creates two ways to join living stones.

Each bridge is a liberty of both the extended target and a certified chain.
One opposing play can occupy at most one of them, leaving the target and its
support on the board. A remaining bridge connects the target to that support.
It cannot repeat a position because the defender has never occupied that
bridge in the supplied history and it was empty just before the opposing play.
No opponent move or follow-up connection is generated here.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from go_algebra import Board, Certificate, Diagram


def connection_candidates(diagram: Diagram, support: Certificate | None) -> frozenset[int]:
    """Find extensions touching a new bridge using only current board geometry."""
    from go_algebra import adjacency, target_chain, verify_certificate

    board = diagram.board
    if (not diagram.target or support is None or support.color != diagram.to_play
            or diagram.target in support.chains or not verify_certificate(board, support)):
        return frozenset()
    target = target_chain(diagram)
    if target.color != support.color:
        return frozenset()

    protected = frozenset().union(*support.regions)
    wall = board.boundary(frozenset().union(*support.chains))
    # A captured opponent may free a bridge. Keep occupied points here and
    # require actual empty intersections when checking the proposed extension.
    potential = frozenset(
        p for p in wall - protected
        if all(previous[p] != target.color for previous in diagram.forbidden)
    )
    if len(potential) < 2:
        return frozenset()
    existing = target.liberties & potential
    candidates = set()
    for move in target.liberties - wall - protected:
        if move == diagram.ko:
            continue
        fresh = potential.intersection(adjacency(board.size)[move]) - existing
        if fresh and len(existing) + len(fresh) >= 2:
            candidates.add(move)
    return frozenset(candidates)


def bridges(
    diagram: Diagram, move: int, after: Board, support: Certificate | None,
) -> frozenset[int]:
    """Return every safe bridge for a verified extension, or the empty set."""
    from go_algebra import adjacency, play_once, target_chain, verify_certificate

    if type(move) is not int or move not in connection_candidates(diagram, support):
        return frozenset()
    try:
        if play_once(diagram, move) != after:
            return frozenset()
    except ValueError:
        return frozenset()
    if support is None or not verify_certificate(after, support):
        return frozenset()

    extended = after.component(move)
    wall = frozenset().union(*support.chains)
    protected = frozenset().union(*support.regions)
    shared = (after.boundary(extended) & after.boundary(wall)) - protected
    safe = frozenset(
        p for p in shared if after.cells[p] == "."
        and all(previous[p] != diagram.to_play for previous in diagram.forbidden)
    )
    fresh = safe.intersection(adjacency(after.size)[move]) - target_chain(diagram).liberties
    return safe if fresh and len(safe) >= 2 else frozenset()
