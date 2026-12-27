"""Solve marked SGF setups once per orbit under D4 × C2."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import go_algebra as engine
from go_algebra import Board, Certificate, Diagram, MoveProof, Recommendation
from go_formats import eye_instructions, load_position, rectangle_instructions, verify_bundle


_SWAP = str.maketrans("XO", "OX")
BATCH_SCHEMA = "go-algebra-batch-v1"


def _canonical(diagram: Diagram) -> tuple[tuple, int]:
    """Return the orbit key and the symmetry mapping this board to it.

    Color exchange commutes with every D4 action. Exactly one color choice
    has Black to play, so only eight orientations need to be compared.
    """
    if diagram.to_play == "O":
        board = diagram.board
        diagram = replace(
            diagram,
            board=Board(board.size, board.cells.translate(_SWAP)),
            to_play="X",
            forbidden=frozenset(cells.translate(_SWAP) for cells in diagram.forbidden),
        )
    return min((diagram.transformed(g).key(), g) for g in range(8))


def _transport(result: Recommendation, size: int, symmetry: int, swap: bool) -> Recommendation:
    """Map witnesses, discarding diagnostics tied to the original coordinates."""
    def certificate(source: Certificate | None) -> Certificate | None:
        if source is None or not swap:
            return source
        return replace(source, color=source.color.translate(_SWAP))

    def move(source: MoveProof) -> MoveProof:
        mapped = engine.transform_move_proof(source, size, symmetry)
        return replace(mapped, life=certificate(mapped.life), support=certificate(mapped.support))

    moves = tuple(sorted(map(move, result.moves), key=lambda proof: proof.move))
    note = ("The equivalent puzzle also remained unresolved." if result.status == "UNRESOLVED"
            else "Reused a proof from an equivalent puzzle and checked it on this board.")
    mapping = engine.permutation(size, symmetry)
    capture = result.capture
    if capture:
        capture = replace(capture, area=frozenset(mapping[p] for p in capture.area),
                          pairs=engine.transform_assignments(capture.pairs, mapping),
                          support=certificate(engine.transform_certificate(capture.support, size, symmetry)))
    responses = engine.transform_assignments(result.replies, mapping)
    plans = tuple(sorted(map(move, result.defenses), key=lambda proof: proof.move))
    reserve = tuple(mapping[p] for p in result.reserve) if result.reserve else None
    links = tuple((mapping[a], mapping[b]) for a, b in result.links)
    return Recommendation(result.status, result.goal, moves, notes=(note,), capture=capture,
                          replies=responses, defenses=plans, reserve=reserve, links=links)


def puzzle_files(directory: Path) -> list[Path]:
    directory = Path(directory)
    if not directory.is_dir():
        raise ValueError(f"Expected a folder of SGF puzzles: {directory}")
    return sorted(
        (p for p in directory.iterdir() if p.suffix.casefold() == ".sgf" and p.is_file()),
        key=lambda p: (p.name.casefold(), p.name),
    )


def marked_setup(path: Path) -> tuple[Diagram, tuple[str, ...]]:
    loaded = load_position(path, node="setup")
    if not loaded.suggested_target:
        raise ValueError("Use SGF triangles (TR) to mark stones of exactly one target chain.")
    return replace(loaded.diagram, target=loaded.suggested_target), loaded.warnings


def run_batch(directory: Path) -> dict:
    """Solve one folder, checking every proof against its own marked setup."""
    paths = puzzle_files(directory)
    cache: dict[tuple, tuple[str, Recommendation]] = {}
    results = []
    summary = dict(files=len(paths), errors=0, unresolved=0, solved=0, unique_positions=0, reused=0)
    for path in paths:
        try:
            original, warnings = marked_setup(path)
            key, symmetry = _canonical(original)
            swap = original.to_play == "O"
            size = original.board.size
            cached = cache.get(key)
            if cached is None:
                recommendation = engine.find_moves(original)
            else:
                # Reflections are self-inverse. Rotations undo clockwise turns.
                inverse = (-symmetry) % 4 if symmetry < 4 else symmetry
                recommendation = _transport(cached[1], size, inverse, swap)

            proof = engine.move_report(original, recommendation=recommendation)
            proof["input_warnings"] = list(warnings)
            verdict = verify_bundle(proof, expected=original)
            entry = {"file": path.name, "proof": proof}
            if cached is None:
                cache[key] = (path.name, _transport(recommendation, size, symmetry, swap))
            else:
                entry["reused_from"] = cached[0]
                summary["reused"] += 1
            summary["solved" if verdict["claims_verified"] else "unresolved"] += 1
            results.append(entry)
        except (OSError, ValueError) as error:
            results.append({"file": path.name, "error": str(error)})
            summary["errors"] += 1
    summary["unique_positions"] = len(cache)
    return {"schema": BATCH_SCHEMA, "summary": summary, "results": results}


def verify_batch(batch: dict, directory: Path) -> dict:
    """Bind a complete, error-free bundle to a folder without solving again.

    File names come exclusively from the supplied directory. The report
    cannot direct the verifier to open arbitrary paths.
    """
    if not isinstance(batch, dict) or batch.get("schema") != BATCH_SCHEMA:
        raise ValueError("Expected a folder proof bundle.")
    paths = puzzle_files(directory)
    results = batch.get("results")
    if not paths or not isinstance(results, list) or len(paths) != len(results):
        raise ValueError("The report must cover every SGF file in a nonempty folder.")
    first = {}
    claims = solved = 0
    for path, entry in zip(paths, results):
        if (not isinstance(entry, dict) or entry.get("file") != path.name or
                set(entry) - {"file", "proof", "reused_from"}):
            raise ValueError(f"Expected a successful result for {path.name} in folder order.")
        diagram, _ = marked_setup(path)
        key, _ = _canonical(diagram)
        if entry.get("reused_from") != first.get(key):
            raise ValueError(f"Incorrect symmetry source for {path.name}.")
        first.setdefault(key, path.name)
        verdict = verify_bundle(entry.get("proof"), expected=diagram)
        claims += verdict["claims_verified"]
        solved += int(verdict["claims_verified"] > 0)
    summary = dict(files=len(paths), errors=0, solved=solved, unresolved=len(paths) - solved,
                   unique_positions=len(first), reused=len(paths) - len(first))
    if (batch.get("summary") != summary or
            any(type(value) is not int for value in batch["summary"].values())):
        raise ValueError("Folder totals disagree with verified results.")
    return {"valid": True, "matched_input": True, "claims_verified": claims, "summary": summary,
            "message": f"Verified {claims} claims across {len(paths)} matching files. "
                       f"{len(paths) - solved} unresolved."}


def print_batch(batch: dict) -> None:
    for item in batch["results"]:
        if "error" in item:
            print(f"{item['file']}  ERROR  {item['error']}")
            continue
        report = item["proof"]
        labels = []
        if report.get("reply_certificate"):
            labels.append("Defender can respond at " + " or ".join(report["reply_certificate"]))
        capture = report.get("capture_certificate")
        if capture and capture.get("pairs"):
            labels.append(", ".join(f"{p} via {'/'.join(qs)}" for p, qs in capture["pairs"].items()))
        for plan in report.get("defense_plans", []):
            labels.append(f"Defend at {plan['response']} unless blocked by {'/'.join(plan['blocked_by'])}")
        for proof in report["moves"]:
            label = proof["move"]
            if proof.get("pairs"):
                routes = [f"{p} via {'/'.join(qs)}" for p, qs in proof["pairs"].items()]
                label += " (" + ", ".join(routes) + ")"
            if proof["rule"] in engine.MIAI_RULES:
                label += " (respond at " + " or ".join(proof["eyespace"]) + ")"
            if proof.get("finishes"):
                options = [f"{y} → {'/'.join(zs)}" for y, zs in proof["finishes"].items()]
                label += " (" + ", ".join(options) + ")"
            for y, anchors in proof.get("anchors", {}).items():
                options = [f"{a} → {'/'.join(zs)}" for a, zs in anchors.items()]
                label += f" (after {y}, " + ", ".join(options) + ")"
            if proof.get("strips"):
                starts = [s["backing"][0] for s in proof["strips"][1:]]
                if len(starts) == 2:
                    label += " (tail " + proof["strips"][0]["backing"][-1] + ")"
                label += " (reserves " + "/".join(starts) + ")" if starts else " (second eye)"
            if proof.get("frame"):
                origin, end, across = proof["frame"]
                label += f" ({origin} toward {end}, across to {across})"
            labels.append(label)
        source = f"  [from {item['reused_from']}]" if "reused_from" in item else ""
        print(f"{item['file']}  {report['to_play']}  {report['status']}  {', '.join(labels)}{source}".rstrip())
        if report.get("rectangle_defense"):
            for line in rectangle_instructions(report["rectangle_defense"]):
                print("  " + line)
        if report.get("eye_pairs"):
            print("  " + " ".join(eye_instructions(report["eye_pairs"])))
        for proof in report["moves"]:
            if proof.get("eye_pairs"):
                print(f"  After {proof['move']} · " + " ".join(eye_instructions(proof["eye_pairs"])))
        for warning in report["input_warnings"]:
            print(f"  {warning}")
    totals = batch["summary"]
    print(f"{totals['files']} files · {totals['unique_positions']} distinct positions · "
          f"{totals['reused']} reused · {totals['solved']} solved · "
          f"{totals['unresolved']} unresolved · {totals['errors']} errors")
