"""Life plans that survive any one initial attack, checked by set incidence.

Each node needs k of its n child choices to remain available. A point
disables that node if it blocks the node itself or occurs in more than
n - k distinct child failure sets. A family needs just one intact opening,
so the intersection of its failure sets must be empty.

The target starts with at least two liberties. A single attack cannot
capture it. After discarding the obstructed choices, the ordinary gate
counts still protect the defender's stones until closure. Any invaders
filling a whole certified eye are captured when its boundary closes.
Each defensive stone is the first friendly occupation of its point,
including in the supplied history. No reply board is constructed.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace

from go_algebra import Diagram, MoveProof, target_chain
from go_four_cut import four_cuts, verify_four_cut
from go_triple_cut import triple_cuts, verify_triple_cut


def _finish(point: int, options: frozenset[int], minimum: int) -> frozenset[int]:
    if len(options) < minimum:
        raise ValueError("Too few finishes for this gate.")
    return frozenset({point}) | options if len(options) == minimum else frozenset({point})


def _branch(point: int, children: list[frozenset[int]], minimum: int) -> frozenset[int]:
    spare = len(children) - minimum
    if spare < 0:
        raise ValueError("Too few child choices for this gate.")
    counts = Counter(p for child in children for p in child)
    return frozenset({point}) | frozenset(p for p, count in counts.items() if count > spare)


def failures(plan: MoveProof) -> frozenset[int]:
    """Return the points whose occupation would invalidate a gate certificate."""
    if plan.rule == "three-gates":
        children = [_finish(y, ends, 3) for y, ends in plan.finishes]
    elif plan.rule == "four-gates":
        children = [
            _branch(y, [_finish(anchor, ends, 4) for anchor, ends in rows], 3)
            for y, rows in plan.anchors
        ]
    else:
        raise ValueError("Expected a three-gate or four-gate certificate.")
    return _branch(plan.move, children, 2)


def _defense(diagram: Diagram) -> Diagram | None:
    if not diagram.target:
        return None
    target = target_chain(diagram)
    if target.color == diagram.to_play or len(target.liberties) < 2:
        return None
    # The ko restriction applies only to the attacker's initial turn.
    return replace(diagram, to_play=target.color, ko=None)


def _opening(defense: Diagram, point: int) -> bool:
    return (type(point) is int and 0 <= point < len(defense.board.cells)
            and defense.board.cells[point] == "."
            and all(past[point] != defense.to_play for past in defense.forbidden))


def _valid_plan(defense: Diagram, plan: MoveProof) -> bool:
    """Reject unrelated fields and malformed point sets before graph checks."""
    def points(values: object) -> bool:
        return isinstance(values, frozenset) and all(type(p) is int for p in values)

    def rows(values: object, nested: bool = False) -> bool:
        return isinstance(values, tuple) and all(
            isinstance(row, tuple) and len(row) == 2 and type(row[0]) is int
            and (rows(row[1]) if nested else points(row[1]))
            for row in values
        )

    if (plan.goal != "live" or not _opening(defense, plan.move) or not points(plan.eyespace)
            or plan.life is not None or plan.support is not None or plan.pairs != ()
            or plan.strips != () or plan.frame is not None or plan.links != ()):
        return False
    if plan.rule == "three-gates":
        return (plan.anchors == () and rows(plan.finishes)
                and verify_triple_cut(defense, plan.move, plan.eyespace, plan.finishes))
    if plan.rule == "four-gates":
        return (plan.finishes == () and rows(plan.anchors, nested=True)
                and verify_four_cut(defense, plan.move, plan.eyespace, plan.anchors))
    return False


def verify_resilience(diagram: Diagram, plans: tuple[MoveProof, ...]) -> bool:
    """Check each plan against the original grid and require no common failure."""
    defense = _defense(diagram)
    if defense is None or not isinstance(plans, tuple) or len(plans) < 2:
        return False
    seen = set()
    common = None
    for plan in plans:
        if (not isinstance(plan, MoveProof) or plan.rule != plans[0].rule
                or not _valid_plan(defense, plan) or plan.move in seen):
            return False
        seen.add(plan.move)
        blocked = failures(plan)
        common = blocked if common is None else common & blocked
    return not common


def resilient_plans(diagram: Diagram) -> tuple[MoveProof, ...]:
    """Prefer a complete family of three-gate plans, then try four gates."""
    defense = _defense(diagram)
    if defense is None:
        return ()
    triples = tuple(
        MoveProof("three-gates", x, "live", frozenset(options),
                  finishes=tuple(sorted(options.items())))
        for x, options in sorted(triple_cuts(defense, compact=True).items())
        if _opening(defense, x)
    )
    if triples and verify_resilience(diagram, triples):
        return triples
    quads = tuple(
        MoveProof("four-gates", x, "live", frozenset(mates),
                  anchors=tuple((y, tuple(sorted(rows.items()))) for y, rows in sorted(mates.items())))
        for x, mates in sorted(four_cuts(defense).items())
        if _opening(defense, x)
    )
    return quads if quads and verify_resilience(diagram, quads) else ()
