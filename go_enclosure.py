"""Static enclosure and wall-extension proofs, with no chamber size cutoff."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

from go_algebra import (
    Board, Certificate, Chain, Diagram, adjacency, certify_life, cut_vertices,
    eye_extensions, history_clear, target_chain, verify_certificate,
)


@dataclass(frozen=True)
class Enclosure:
    area: frozenset[int]
    ports: frozenset[int]  # empty points touching an independently living wall

    @property
    def inside(self) -> frozenset[int]:
        return self.area - self.ports


@lru_cache(maxsize=256)
def reachable(board: Board, target: Chain) -> frozenset[int]:
    """All vacant components accessible from the chain, including distant points."""
    return frozenset().union(*(c for c in board.components(".") if c & target.liberties))


@lru_cache(maxsize=128)
def enclosure(diagram: Diagram, support: Certificate | None) -> Enclosure | None:
    """Require the *entire* exposed boundary to be protected independently."""
    if support is None or not support.chains or support.color != diagram.to_play:
        return None
    board, target = diagram.board, target_chain(diagram)
    area = reachable(board, target)
    if target.color == diagram.to_play or not history_clear(diagram, area):
        return None
    wall = frozenset().union(*support.chains)
    if not board.boundary(target.stones | area) <= wall:
        return None
    if any(r & area for r in support.regions) or not verify_certificate(board, support):
        return None
    ports = area & board.boundary(wall)
    return Enclosure(area, ports) if ports else None


def small(board: Board, inside: frozenset[int]) -> bool:
    """At most a single point or an adjacent pair can remain after sweeping."""
    return len(inside) < 2 or (
        len(inside) == 2 and max(inside) in adjacency(board.size)[min(inside)]
    )


def sweep_points(board: Board, zone: Enclosure) -> frozenset[int]:
    if small(board, zone.inside):
        return zone.ports
    # The opening attaches permanently. All its neighbors become safe ports.
    if len(zone.inside) > 5:
        return frozenset()
    return frozenset(
        p for p in zone.ports
        if small(board, zone.inside.difference(adjacency(board.size)[p]))
    )


def anchor_candidates(diagram: Diagram, target: Chain) -> frozenset[int]:
    """Propose an attacking eye split, covering extension or chain connection."""
    board = diagram.board
    exposed = board.boundary(target.stones | reachable(board, target))
    front = [c for c in board.chains() if c.color == diagram.to_play and c.stones & exposed]
    if not front:
        return frozenset()
    liberties = frozenset().union(*(c.liberties for c in front))
    points = set()
    for region in board.regions(diagram.to_play):
        if not region & liberties:
            continue
        points.update(cut_vertices(board, region) & liberties)
        for chain in front:
            if region & chain.liberties:
                points.update(eye_extensions(board, chain, region))
    for chain in board.chains():
        if chain.color == diagram.to_play:
            for other in front:
                if other != chain:
                    points.update(other.liberties & chain.liberties)
    return frozenset(points)


def anchor_certificate(diagram: Diagram, after: Board) -> tuple[frozenset[int], Certificate]:
    """Build a living wall on the one proposed board, keeping its eyes separate."""
    d = replace(diagram, board=after, ko=None)
    area = reachable(after, target_chain(d))
    proof, _ = certify_life(after, diagram.to_play, exclude=area)
    return area, proof


def verify_anchor(diagram: Diagram, move: int, after: Board, area: frozenset[int],
                  support: Certificate | None) -> bool:
    if not support or after.component(move) not in support.chains:
        return False
    d = replace(diagram, board=after, ko=None)
    zone = enclosure(d, support)
    if not zone or area != zone.area or not small(after, zone.inside):
        return False
    return bool(after.component(move) & after.boundary(area | d.target))
