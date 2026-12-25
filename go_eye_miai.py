"""Find extensions that give two ways to divide a single empty eye.

An eye with two articulation points contains at least four liberties. One
opposing play cannot capture its enclosing chain or occupy both cuts. Playing
the free cut leaves two or more vital regions. A lone intruder occupying an
entire resulting region has lost its last liberty and is captured. The new
friendly stone at the cut distinguishes this response from earlier boards.
Only the proposed extension is played here.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator
    from go_algebra import Board, Diagram


def _parts(board: Board, region: frozenset[int], gate: int) -> Iterator[frozenset[int]]:
    """Connected pieces of a region with one articulation vertex removed."""
    from go_algebra import adjacency

    remaining = set(region - {gate})
    while remaining:
        seed = remaining.pop()
        piece, pending = {seed}, [seed]
        while pending:
            for neighbor in adjacency(board.size)[pending.pop()]:
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    piece.add(neighbor)
                    pending.append(neighbor)
        yield frozenset(piece)


def _safe_cuts(
    diagram: Diagram, region: frozenset[int], enclosure: frozenset[int],
) -> frozenset[int]:
    """Check geometry only. The caller must establish that the eye is empty."""
    from go_algebra import cut_vertices

    board = diagram.board
    if len(region) < 4 or not board.boundary(region) <= enclosure:
        return frozenset()
    if not region <= board.boundary(enclosure):
        return frozenset()
    cuts = frozenset(
        p for p in cut_vertices(board, region)
        if all(previous[p] != diagram.to_play for previous in diagram.forbidden)
    )
    return cuts if len(cuts) >= 2 else frozenset()


def split_candidates(diagram: Diagram) -> frozenset[int]:
    """Find gates, covering extensions and captures from the original graph."""
    from go_algebra import adjacency, cut_vertices, target_chain

    if not diagram.target or target_chain(diagram).color != diagram.to_play:
        return frozenset()
    board, target = diagram.board, target_chain(diagram)
    friends = [chain for chain in board.chains() if chain.color == target.color]
    covered = board.boundary(frozenset().union(*(chain.stones for chain in friends)))
    result = set()
    for region in board.regions(target.color):
        entries = (region & target.liberties) - {diagram.ko}
        if len(region) < 5 or not entries:
            continue
        empty = board.empty_in(region)
        gates = entries & cut_vertices(board, region)
        # Away from a gate the entire remaining region must form one eye.
        # It must already be empty or be a single chain in atari. Every
        # point with no friendly neighbor must touch the new stone.
        others = entries - gates if empty == region or len(empty) == 1 else frozenset()
        for point in region - covered:
            if not others:
                break
            others = others.intersection(adjacency(board.size)[point])
        for move in gates | others:
            enclosure = frozenset({move}).union(*(
                chain.stones for chain in friends if move in chain.liberties
            ))
            pieces = _parts(board, region, move) if move in gates else (region - {move},)
            for piece in pieces:
                # An all-enemy piece has the gate as its sole liberty.
                # A mixed piece retains an enemy with a surviving liberty.
                if piece & empty and not piece <= empty:
                    continue
                if _safe_cuts(diagram, piece, enclosure):
                    result.add(move)
                    break
    return frozenset(result)


def splits(diagram: Diagram, move: int, after: Board) -> frozenset[int]:
    """Return the history-safe cuts in every qualifying eye touching the move."""
    from go_algebra import adjacency, play_once, target_chain

    if type(move) is not int or not diagram.target:
        return frozenset()
    target = target_chain(diagram)
    if diagram.to_play != target.color or move not in target.liberties:
        return frozenset()
    try:
        if play_once(diagram, move) != after:
            return frozenset()
    except ValueError:
        return frozenset()

    extended = after.component(move)
    adjacent = frozenset(adjacency(after.size)[move])
    result = set()
    for region in after.regions(target.color):
        if region & adjacent and after.empty_in(region) == region:
            result.update(_safe_cuts(diagram, region, extended))
    return frozenset(result)
