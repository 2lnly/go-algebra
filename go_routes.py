"""Combine a pairing witness with either kind of wall-survival proof."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

import go_pairing as full
import go_partial_pairing as partial
from go_enclosure import enclosure
from go_sweep_race import race_zone

if TYPE_CHECKING:
    from go_algebra import Assignments, Board, CaptureProof, Certificate, Diagram, MoveProof
    from go_enclosure import Enclosure


def _zone(diagram: Diagram, support: Certificate | None, defend: bool) -> Enclosure | None:
    if support is None:
        return race_zone(diagram, defender_first=defend)
    if defend:
        diagram = replace(diagram, to_play="X" if diagram.to_play == "O" else "O", ko=None)
    return enclosure(diagram, support)


def route_rule(diagram: Diagram, area: frozenset[int], support: Certificate | None,
               move: int | None, pairs: Assignments) -> str | None:
    """Identify a pairing rule by checking edges without finding a matching."""
    zone = _zone(diagram, support, move is None)
    if zone is None or zone.area != area or not pairs:
        return None
    if full.verify_pairs(diagram.board, zone, move, pairs):
        kind = "wall"
    elif partial.verify_pairs(diagram.board, zone, move, pairs):
        kind = "pocket"
    else:
        return None
    prefix = "paired-" if move is None else "pair-"
    return prefix + ("race" if support is None else kind)


def attacks(board: Board, zone: Enclosure, support: Certificate | None,
            sweeps: frozenset[int]) -> list[MoveProof]:
    """Keep the simplest evidence per opening, including newly covered ports."""
    from go_algebra import MoveProof

    results = []
    for matcher, name in ((full, "pair-wall"), (partial, "pair-pocket")):
        if sweeps == zone.ports:
            break
        found = matcher.pair_candidates(board, zone.inside, zone.ports) - sweeps
        for move in sorted(found):
            pairs = matcher.assign(board, zone, move)
            if pairs:
                results.append(MoveProof(name if support else "pair-race", move, "kill",
                                         zone.area, support=support, pairs=pairs))
        sweeps = sweeps | found
    return results


def forced(diagram: Diagram, support: Certificate | None) -> CaptureProof | None:
    """Check a pairing with no initial port played by the attacker."""
    from go_algebra import CaptureProof

    zone = _zone(diagram, support, True)
    if zone:
        pairs = full.assign(diagram.board, zone, None) or partial.assign(diagram.board, zone, None)
        if pairs:
            rule = route_rule(diagram, zone.area, support, None, pairs)
            if rule:
                return CaptureProof(rule, zone.area, support, pairs)
    return None


def remainder(diagram: Diagram, support: Certificate | None, move: int | None,
              pairs: Assignments) -> str:
    """Name any small eye not covered by the disjoint pairs."""
    zone = _zone(diagram, support, move is None)
    if not zone:
        return ""
    points = full.demands(diagram.board, zone, move) - {p for p, _ in pairs}
    if not points:
        return ""
    coords = " and ".join(diagram.board.coord(p) for p in sorted(points))
    return f" Only {coords} can remain outside the sweep. Close this last small eye to capture."
