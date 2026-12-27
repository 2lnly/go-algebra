"""Check solver proofs for isolated empty rectangles surrounded by one chain.

Solve each unordered pair of side lengths once per turn. Transpose its
witnesses to check the other orientation against a freshly built board.
The expected categories describe the current rule set and its priorities.
Check both turns on strips up to three points wide, rooms up to 4×4, and
rooms with both sides at least six. Other sizes are checked defender first.
"""

import argparse
import json
from collections import Counter

import go_algebra as engine
from go_batch import _transport
from go_formats import parse_proof_json, verify_bundle


def chamber(height: int, width: int, turn: str = "X") -> engine.Diagram:
    """Place the empty rectangle one line away from the top and left edges."""
    size = max(height, width) + 2
    wall = "X" * size
    interior = "X" + "." * width + "X" * (size - width - 1)
    board = engine.Board(size, wall + interior * height + wall * (size - height - 1))
    return engine.Diagram(board, board.component(0), turn)


def _expected(height: int, width: int, turn: str) -> tuple[str, int]:
    """Expected result category and number of distinct recommended moves."""
    short, long = sorted((height, width))
    if turn == "O":
        if short >= 3 or (short == 1 and long >= 4) or (short == 2 and long >= 3):
            return "FORCED_LIFE", 0
        return {
            (1, 1): ("PROVEN_KILL_MOVE", 1),
            (1, 2): ("PROVEN_KILL_MOVE", 2),
            (1, 3): ("PROVEN_KILL_MOVE", 1),
            (2, 2): ("PROVEN_KILL_MOVE", 4),
        }[short, long]
    if long <= 2:
        return "FORCED_CAPTURE", 0
    if short == 1:
        return "PROVEN_LIVE_MOVE", long - 2
    if short == 2:
        return "PROVEN_MIAI_MOVE", 2 * (long - 2)
    if (short, long) == (3, 3):
        return "PROVEN_MIAI_MOVE", 4
    if (short, long) == (3, 4):
        return "PROVEN_THREE_GATE_MOVE", 6
    if (short, long) in ((3, 5), (4, 4)):
        return "PROVEN_FOUR_GATE_MOVE", 1 if short == 3 else 4
    # Width three has one opening at each short end. When both axes
    # support the rectangle rule, each corner gives two directions.
    count = 8 if short >= 6 or short == long == 5 else 4
    return "PROVEN_RECTANGLE_MOVE", 2 if short == 3 else count


def _attacker_case(height: int, width: int) -> bool:
    """Sizes with a known result when the opponent of the marked chain starts."""
    short, long = sorted((height, width))
    return short <= 3 or long <= 4 or short >= 6


def _check(height: int, width: int, diagram: engine.Diagram, result: engine.Recommendation) -> int:
    label = f"{height}×{width} with {diagram.to_play} to play"
    expected = _expected(height, width, diagram.to_play)
    try:
        proof = engine.move_report(diagram, recommendation=result)
        decoded = parse_proof_json(json.dumps(proof, allow_nan=False))
        verdict = verify_bundle(decoded, expected=diagram)
    except ValueError as error:
        raise AssertionError(f"{label} failed proof verification. {error}") from error
    actual = decoded["status"], len(decoded["moves"])
    if actual != expected:
        raise AssertionError(f"{label} gave {actual}, expected {expected}.")
    claims = len(result.moves) + int(result.status in {"FORCED_CAPTURE", "FORCED_LIFE"})
    if not verdict["valid"] or verdict["claims_verified"] != claims:
        raise AssertionError(f"{label} failed to verify all {claims} claims.")
    return claims


def _audit_turn(max_side: int, turn: str) -> dict:
    statuses = Counter()
    solves = transported = claims = 0
    for height in range(1, max_side + 1):
        for width in range(1, height + 1):
            if turn == "O" and not _attacker_case(height, width):
                continue
            diagram = chamber(height, width, turn)
            result = engine.find_moves(diagram)
            solves += 1
            claims += _check(height, width, diagram, result)
            statuses[result.status] += 1
            if height == width:
                continue

            # D4 element 7 reflects across the main diagonal. Derive the
            # expected move locations by swapping row and column directly.
            size = diagram.board.size
            swapped = chamber(width, height, turn)
            mapped = _transport(result, size, symmetry=7, swap=False)
            moves = {p.move % size * size + p.move // size for p in result.moves}
            if {p.move for p in mapped.moves} != moves:
                raise AssertionError(f"Incorrect move transport for {height}×{width}.")
            claims += _check(width, height, swapped, mapped)
            statuses[mapped.status] += 1
            transported += 1
    return dict(rectangles=solves + transported, solves=solves, transported=transported,
                verified_claims=claims, statuses=dict(sorted(statuses.items())))


def audit(max_side: int = 23) -> dict:
    """Audit every defender-first rectangle and the supported attacker-first sizes."""
    if type(max_side) is not int or not 1 <= max_side <= 23:
        raise ValueError("Use a maximum side length from 1 to 23.")
    return dict(max_side=max_side, defender_first=_audit_turn(max_side, "X"),
                attacker_first=_audit_turn(max_side, "O"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-side", type=int, default=23, choices=range(1, 24), metavar="N",
                        help="Largest empty side to check (1 through 23, default 23)")
    parser.add_argument("--json", action="store_true", help="Print machine-readable totals")
    args = parser.parse_args()
    try:
        report = audit(args.max_side)
    except AssertionError as error:
        print(json.dumps({"error": str(error)}) if args.json else str(error))
        return 1
    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    print(f"Rectangle audit passed up to {args.max_side}×{args.max_side}.")
    for field, label in (("defender_first", "Defender first"),
                         ("attacker_first", "Attacker first, widths 1–3, up to 4×4, or both sides ≥6")):
        totals = report[field]
        print(f"{label} · {totals['rectangles']} rectangles · {totals['solves']} solves · "
              f"{totals['transported']} transposes · {totals['verified_claims']} verified claims")
        for status, count in totals["statuses"].items():
            print(f"  {count:3}  {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
