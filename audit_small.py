"""Exhaust all small static diagrams and check the solver's invariants.

This is a consistency check. It never evaluates a sequence or supplies
ground truth about which unresolved chains can actually be saved.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from itertools import product

from go_algebra import Board, Diagram, find_moves, move_report
from go_formats import verify_bundle


def components(rows: tuple[str, ...]) -> set[tuple]:
    """Independent chain and liberty reference using complex coordinates."""
    grid = {complex(x, y): symbol for y, row in enumerate(rows) for x, symbol in enumerate(row)}
    stones = {p for p, symbol in grid.items() if symbol != "."}
    result = set()
    while stones:
        start = stones.pop()
        group, frontier, empty = {start}, [start], set()
        while frontier:
            point = frontier.pop()
            for offset in (1, -1, 1j, -1j):
                other = point + offset
                if grid.get(other) == ".":
                    empty.add(other)
                elif other in stones and grid[other] == grid[start]:
                    stones.remove(other)
                    group.add(other)
                    frontier.append(other)

        def indices(points: set[complex]) -> frozenset[int]:
            return frozenset(int(p.imag) * len(rows) + int(p.real) for p in points)

        result.add((grid[start], indices(group), indices(empty)))
    return result


def orientations(size: int) -> list[tuple[int, ...]]:
    """Generate index grids independently of the production permutations."""
    rows = [tuple(range(i, i + size)) for i in range(0, size**2, size)]
    result = []
    for image in (rows, rows[::-1]):
        for _ in range(4):
            result.append(tuple(i for row in image for i in row))
            image = list(zip(*image[::-1]))
    return result


def audit(size: int) -> dict:
    if size not in (2, 3):
        raise ValueError("The exhaustive audit is for 2×2 and 3×3 boards.")
    swap = str.maketrans("XO", "OX")
    maps = orientations(size)
    signatures = {}
    fixed = [0] * 8
    statuses = Counter()
    valid = claims = 0
    for symbols in product(".XO", repeat=size**2):
        board = Board(size, "".join(symbols))
        reference = components(tuple(board.rows()))
        if reference != {(c.color, c.stones, c.liberties) for c in board.chains()}:
            raise AssertionError(f"Chain or liberty disagreement on {board.rows()}")
        legal = all(liberties for _, _, liberties in reference)
        try:
            board.validate()
        except ValueError:
            if legal:
                raise AssertionError(f"Rejected valid setup on {board.rows()}")
            continue
        if not legal:
            raise AssertionError(f"Accepted zero-liberty setup on {board.rows()}")
        valid += 1
        # Count fixed marked inputs directly, without canonicalizing them.
        # Both turns are fixed under a geometric symmetry. A color swap
        # changes the turn, so all eight color-swapping elements fix zero.
        for i, order in enumerate(maps):
            if all(symbols[j] == symbols[p] for j, p in enumerate(order)):
                fixed[i] += 2 * sum(
                    all(order[p] in group for p in group) for _, group, _ in reference
                )
        for owner, stones, _ in reference:
            # Normalize the marked chain to Black, then canonicalize the
            # grid and target together. Include the objective in the key.
            cells = board.cells if owner == "X" else board.cells.translate(swap)
            encoding, target, order = min(
                ("".join(cells[i] for i in order), tuple(sorted(order.index(i) for i in stones)), order)
                for order in maps
            )
            outcomes = {}
            for goal, turn in (("live", owner), ("kill", owner.translate(swap))):
                diagram = Diagram(board, stones, turn)
                result = find_moves(diagram)
                report = move_report(diagram, result)
                verdict = verify_bundle(report, expected=diagram)
                claims += verdict["claims_verified"]
                statuses[result.status] += 1
                outcomes[goal] = result.status
                key = (encoding, target, goal)
                answer = (result.status, frozenset(order.index(p.move) for p in result.moves))
                if signatures.setdefault(key, answer) != answer:
                    raise AssertionError(f"Symmetry disagreement on {diagram} for {goal}")
            if (outcomes["live"] == "TARGET_ALREADY_ALIVE") != (outcomes["kill"] == "TARGET_ALREADY_ALIVE"):
                raise AssertionError(f"Turn-dependent pass-life claim on {diagram}")
            if outcomes["live"] == "FORCED_CAPTURE" and outcomes["kill"] != "PROVEN_KILL_MOVE":
                raise AssertionError(f"Forced capture lacks a corresponding attack on {diagram}")
    if fixed[0] != sum(statuses.values()) or sum(fixed) != 16 * len(signatures):
        raise AssertionError("Direct orbit count disagrees with Burnside's lemma.")
    return dict(size=size, grids=3 ** (size**2), valid_setups=valid,
                marked_inputs=sum(statuses.values()), orbits=len(signatures),
                fixed_by_geometry=fixed, burnside_orbits=sum(fixed) // 16,
                verified_claims=claims, statuses=dict(sorted(statuses.items())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", choices=(2, 3), type=int, help="Limit the audit to one grid size")
    args = parser.parse_args()
    sizes = (args.size,) if args.size else (2, 3)
    print(json.dumps([audit(n) for n in sizes], indent=2))
