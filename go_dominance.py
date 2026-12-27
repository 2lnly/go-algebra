"""A single invading chain can dominate the target's entire escape space.

Let P contain every vacant component touching the target T inside a sealed
chamber. Every point of P must touch the invading chain A. Require at least
one other vacant component Q, bounded only by A and the board edges,
with every point touching A. Q then supplies a persistent liberty.

An optional matching can establish these contacts in P and Q. Until
the last pair is secured, a fresh pair gives A two liberties. Answer
an intrusion in a fresh pair at its mate, or start any untouched pair.
Each extension joins A. A demand point of Q is never selected as a
port, so Q cannot become entirely friendly. A full remaining pocket
loses its enemy stones at closure, restoring a private vacancy.

While both chains survive, T can extend only within P. A surviving T needs
an empty liberty there, so A also has a liberty in P. The defender cannot
fill the last point of Q while P supplies this liberty. Such a play would
capture nothing and leave a connected group in Q with no liberties. Nor
can a play in P take A, which still has a liberty in Q. Thus A cannot be
the first chain to fall, even when the defender moves first.

The attacker keeps taking a liberty of T. Every extension permanently
joins A and leaves Q intact. Captured detached defenders can only reopen
points in P, and each attacking turn occupies a fresh one. Capture follows
in at most |P| attacks after the pairing phase. Local attacker stones increase monotonically,
and the chamber's history guard excludes every supplied repetition.
"""

from __future__ import annotations

from dataclasses import replace

from go_algebra import Assignments, Board, Certificate, Chain, Diagram, adjacency, sealed_chamber, target_chain
from go_pairing import covering_pairs, verify_cover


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


def _spaces(
    board: Board, target: Chain, area: frozenset[int], move: int | None,
):
    """Partition vacancies, then consider each private component separately."""
    vacant = board.empty_in(area) - {move}
    if not target.liberties - {move} or not vacant - target.liberties:
        return
    grid = adjacency(board.size)

    def flood(seeds):
        pending, reached = list(seeds), set(seeds)
        while pending:
            for neighbor in grid[pending.pop()]:
                if neighbor in vacant and neighbor not in reached:
                    pending.append(neighbor)
                    reached.add(neighbor)
        return frozenset(reached)

    shared = flood(target.liberties - {move})
    private = vacant - shared
    covered = board.boundary(area - vacant)
    while private:
        eye = flood({min(private)})
        private -= eye
        space = shared | eye
        yield shared, eye, space - covered, space & covered


def witness_space(board: Board, target: Chain, area: frozenset[int], move: int | None,
                  pairs: Assignments = ()) -> tuple[frozenset[int], frozenset[int]]:
    """Check coverage everywhere in P and in at least one private component."""
    for shared, eye, required, ports in _spaces(board, target, area, move):
        if (not pairs and not required) or (pairs and verify_cover(board, required, ports, pairs)):
            return shared, eye
    return frozenset(), frozenset()


def private_space(
    board: Board, target: Chain, area: frozenset[int], move: int | None,
) -> frozenset[int]:
    """Return one vital private component when every escape is already covered."""
    return witness_space(board, target, area, move)[1]


def paired_invasions(diagram: Diagram, area: frozenset[int], support: Certificate | None,
                     *, defender_first: bool = False) -> dict[int | None, Assignments]:
    """Find a matching covering deep vacancies on either side of the invasion."""
    invasion = _invasion(diagram, area, support, defender_first)
    if invasion is None:
        return {}
    target, chains = invasion
    if defender_first:
        if len(chains) != 1:
            return {}
        openings = [None]
    else:
        openings = sorted(area.intersection(*(c.liberties for c in chains)) - {diagram.ko})
    result = {}
    for move in openings:
        for _, _, required, ports in _spaces(diagram.board, target, area, move):
            if not required:
                continue
            match = covering_pairs(diagram.board, required, ports)
            if match:
                result[move] = tuple((p, frozenset(pair)) for p, pair in sorted(match.items()))
                break
    return result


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
    support: Certificate | None = None, pairs: Assignments = (),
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
    return bool(witness_space(diagram.board, target, area, move, pairs)[1])
