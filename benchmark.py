"""Reproducible authored regression corpus and solver timings; no search oracle."""

import argparse
import json
import math
import statistics
import time
from pathlib import Path

from go_algebra import Board, Diagram, find_moves, move_report, permutation
from go_formats import verify_bundle

ROOT = Path(__file__).parent


def run_suite(repeat=3, symmetries=False):
    if type(repeat) is not int or repeat < 1:
        raise ValueError("Repeat must be a positive integer.")
    manifest = json.loads((ROOT / "benchmarks.json").read_text())
    timings, failures = [], []
    total = matched = proof_count = claims = reused = 0
    for case in manifest["cases"]:
        board = Board.parse((ROOT / case["file"]).read_text())
        diagram = Diagram(board, board.component(board.point(case["target"])), case["turn"],
            None if "ko" not in case else board.point(case["ko"]))
        for g in (range(8) if symmetries else (0,)):
            transformed = diagram.transformed(g)
            expected = {permutation(board.size, g)[board.point(p)] for p in case["moves"]}
            for _ in range(repeat):
                start = time.perf_counter()
                result = find_moves(transformed)
                timings.append(1000 * (time.perf_counter() - start))
            report = move_report(transformed, recommendation=result)
            try:
                verdict = verify_bundle(report, expected=transformed)
                valid = verdict["valid"]
                claims += verdict["claims_verified"]
                proof_count += len(result.moves)
            except ValueError:
                valid = False
            passed = result.status == case["status"] and {p.move for p in result.moves} == expected and valid
            total += 1
            matched += passed
            reused += result.symmetry_reused
            if not passed:
                failures.append({"case": case["id"], "symmetry": g, "status": result.status,
                    "moves": [board.coord(p.move) for p in result.moves], "proofs_valid": valid})
    return {
        "description": manifest["description"], "cases": len(manifest["cases"]),
        "checks": total, "matched": matched, "verified_move_proofs": proof_count,
        "verified_claims": claims,
        "moves_reused_by_symmetry": reused, "repetitions": repeat,
        "median_ms": round(statistics.median(timings), 3),
        "p95_ms": round(sorted(timings)[math.ceil(.95 * len(timings)) - 1], 3),
        "failures": failures,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--symmetries", action="store_true", help="Check every fixture in all eight orientations")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be positive.")
    report = run_suite(args.repeat, args.symmetries)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(report["description"])
        print(f"{report['matched']}/{report['checks']} expectations matched. "
              f"{report['verified_claims']} verified claims including {report['verified_move_proofs']} move proofs.")
        print(f"Solver median {report['median_ms']} ms; p95 {report['p95_ms']} ms (local timing, including cache warmup).")
        for failure in report["failures"]:
            print(failure)
    return 0 if not report["failures"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
