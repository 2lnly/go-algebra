"""Check proofs for a single white stone in each rectangular black enclosure.

Rows and columns are one-based within the chamber. Solve one position per
orbit, then independently construct each reflected or rotated setup and
verify the transported proof against that setup. No position is made by
playing a move. Unresolved orbits are reported separately from failures.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations_with_replacement

import go_algebra as engine
from go_batch import _transport
from go_formats import verify_bundle


Case = tuple[int, int, int, int]  # height, width, intruder row, intruder column


def chamber(height: int, width: int, row: int, col: int, top: int = 1, left: int = 1) -> engine.Diagram:
    """Build a fresh board with X everywhere outside the rectangle."""
    size = max(height, width) + 2
    if not (1 <= row <= height and 1 <= col <= width
            and 1 <= top < size - height and 1 <= left < size - width):
        raise ValueError("The intruder and all four walls must fit the board.")
    wall = "X" * size
    band = "X" * left + "." * width + "X" * (size - left - width)
    cells = wall * top + band * height + wall * (size - top - height)
    p = (top + row - 1) * size + left + col - 1
    board = engine.Board(size, cells[:p] + "O" + cells[p+1:])
    target = frozenset(i for i, stone in enumerate(cells) if stone == "X")
    return engine.Diagram(board, target, "X")


def _representatives(max_side: int):
    # On each axis reflect toward the nearer wall. Transposition makes
    # the resulting two (length, distance) pairs unordered.
    axes = [(n, k) for n in range(3, max_side + 1) for k in range(1, (n + 1) // 2 + 1)]
    for (w, c), (h, r) in combinations_with_replacement(axes, 2):
        yield h, w, r, c


def _image(size: int, symmetry: int, row: int, col: int) -> tuple[int, int]:
    """Explicit board coordinates independent of the engine permutation."""
    rr, cc = size - 1 - row, size - 1 - col
    return ((row, col), (col, rr), (rr, cc), (cc, row),
            (row, cc), (cc, rr), (rr, col), (col, row))[symmetry]


def _orbit(case: Case):
    h, w, r, c = case
    size = max(h, w) + 2
    seen = set()
    for symmetry in range(8):
        # The shorter side of a nonsquare may shift within the square
        # board. Map the opposite corners to locate both physical walls.
        i, j = _image(size, symmetry, 1, 1)
        k, m = _image(size, symmetry, h, w)
        top, left = min(i, k), min(j, m)
        y, x = _image(size, symmetry, r, c)
        local = abs(i - k) + 1, abs(j - m) + 1, y - top + 1, x - left + 1
        if local not in seen:
            seen.add(local)
            yield symmetry, local, top, left


def _check(case: Case):
    source = chamber(*case)
    size = source.board.size
    result = engine.find_moves(source)
    placements = []
    claims = 0
    for symmetry, local, top, left in _orbit(case):
        diagram = chamber(*local, top, left) if symmetry else source
        h, w, r, c = local
        label = f"{h}×{w} with O at ({r},{c})"
        mapped = _transport(result, size, symmetry, swap=False) if symmetry else result
        expected = {_image(size, symmetry, *divmod(p.move, size)) for p in result.moves}
        if mapped.status != result.status or {divmod(p.move, size) for p in mapped.moves} != expected:
            raise AssertionError(f"{label} has incorrect proof transport.")
        try:
            proof = engine.move_report(diagram, recommendation=mapped)
            verdict = verify_bundle(proof, expected=diagram)
        except ValueError as error:
            raise AssertionError(f"{label} failed proof verification. {error}") from error
        if (not verdict["valid"] or proof["status"] != result.status
                or verdict["claims_verified"] != len(result.moves)
                or (result.status == "UNRESOLVED") != (not result.moves)):
            raise AssertionError(f"{label} failed to verify its claimed defense.")
        claims += verdict["claims_verified"]
        placements.append(local)
    return result.status, claims, placements


def _collect(max_side: int, results) -> dict:
    seen = set()
    statuses = Counter()
    gaps = []
    solves = claims = 0
    for status, count, placements in results:
        if not seen.isdisjoint(placements):
            raise AssertionError("Overlapping intrusion orbits.")
        seen.update(placements)
        statuses[status] += len(placements)
        solves += 1
        claims += count
        if status == "UNRESOLVED":
            h, w, r, c = placements[0]
            gaps.append(dict(height=h, width=w, row=r, column=c, placements=len(placements)))
    # Each ordered axis allows sum(3..N) choices of length and intruder
    # location. Independently, reflection leaves ceil(n/2) per length.
    axes = sum(range(3, max_side + 1))
    folded = sum((n + 1) // 2 for n in range(3, max_side + 1))
    if len(seen) != axes**2 or solves != folded * (folded + 1) // 2:
        raise AssertionError("Incomplete intrusion audit.")
    return dict(max_side=max_side, placements=len(seen), solves=solves, transported=len(seen)-solves,
                verified_claims=claims, statuses=dict(sorted(statuses.items())),
                unresolved=statuses["UNRESOLVED"], unresolved_orbits=gaps)


def audit(max_side: int = 7, jobs: int = 1) -> dict:
    """Verify every placement with both side lengths between 3 and max_side."""
    if type(max_side) is not int or not 3 <= max_side <= 23:
        raise ValueError("Use a maximum side length from 3 to 23.")
    if type(jobs) is not int or jobs < 1:
        raise ValueError("Use a positive number of workers.")
    cases = _representatives(max_side)
    if jobs == 1:
        return _collect(max_side, map(_check, cases))
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        return _collect(max_side, pool.map(_check, cases, chunksize=4))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-side", type=int, default=7, choices=range(3, 24), metavar="N",
                        help="Largest chamber side (3 through 23, default 7)")
    parser.add_argument("--jobs", type=int, default=1, help="Worker processes (default 1)")
    parser.add_argument("--json", action="store_true", help="Print machine-readable totals")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    try:
        report = audit(args.max_side, args.jobs)
    except AssertionError as error:
        print(json.dumps({"error": str(error)}) if args.json else str(error))
        return 1
    if args.json:
        print(json.dumps(report, indent=2))
        return int(bool(report["unresolved"]))
    print(f"{report['placements']} placements · {report['solves']} solves · "
          f"{report['transported']} transported · {report['verified_claims']} verified claims")
    for status, count in report["statuses"].items():
        print(f"  {count:5}  {status}")
    for gap in report["unresolved_orbits"]:
        print(f"  Unresolved {gap['height']}×{gap['width']} at row {gap['row']}, "
              f"column {gap['column']} ({gap['placements']} placements)")
    return int(bool(report["unresolved"]))


if __name__ == "__main__":
    raise SystemExit(main())
