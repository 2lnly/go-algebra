"""Check the paired-eye certificates in JSON, SGF and puzzle folders."""

import io
import json
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from audit_rectangles import chamber
from go_algebra import Board, find_moves, move_report, permutation, print_moves
from go_batch import print_batch, run_batch, verify_batch
from go_formats import (
    SGFParser, export_sgf, eye_instructions, load_sgf, parse_proof_json, sgf_point, verify_bundle,
)


def invaded():
    base = chamber(5, 3)
    cells = list(base.board.cells)
    cells[base.board.point("B5")] = "O"
    return replace(base, board=Board(7, "".join(cells)))


def pairs(record):
    return {frozenset(pair) for pair in record["eye_pairs"]}


class TwinFormats(unittest.TestCase):
    def test_verification_needs_only_the_submitted_pairs(self):
        clear = chamber(5, 3, "O")
        defense = parse_proof_json(json.dumps(move_report(clear)))
        self.assertEqual(defense["status"], "FORCED_LIFE")
        self.assertFalse(defense["moves"])
        self.assertEqual(pairs(defense), {frozenset(("B5", "D5")), frozenset(("B4", "D4")),
                                          frozenset(("B3", "D3")), frozenset(("C6", "C2"))})
        reply = parse_proof_json(json.dumps(move_report(invaded())))
        self.assertEqual(reply["status"], "PROVEN_PAIR_MOVE")
        self.assertNotIn("eye_pairs", reply)
        self.assertEqual({m["move"] for m in reply["moves"]}, {"C6", "D5", "C2"})
        self.assertEqual({m["rule"] for m in reply["moves"]}, {"pair-life"})
        with patch("go_twin.strategies", side_effect=AssertionError), \
             patch("go_twin.covering_pairs", side_effect=AssertionError), \
             patch("go_algebra.find_moves", side_effect=AssertionError):
            self.assertEqual(verify_bundle(reply, expected=invaded())["claims_verified"], 3)
            with patch("go_algebra.play_once", side_effect=AssertionError):
                self.assertEqual(verify_bundle(defense, expected=clear)["claims_verified"], 1)
                reverse = [pair[::-1] for pair in reversed(defense["eye_pairs"])]
                self.assertTrue(verify_bundle(dict(defense, eye_pairs=reverse))["valid"])

    def test_bad_lists_overlap_and_coverage_without_an_eye(self):
        proof = move_report(chamber(5, 3, "O"))
        links = proof["eye_pairs"]
        for invalid in (None, [], {}, ["B5", "D5"], [["B5"]], [["B5", "D5", "B4"]],
                        [[None, "D5"]], [["B5", 3]], [["B5", "A9"]], [["B5", "B5"]],
                        links * 2, links + [["b5", "D2"]], [["A1", "D5"]] + links[1:]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                verify_bundle(dict(proof, eye_pairs=invalid))
        # Every central point touches both ends of one of these horizontal
        # pairs. Without the last vertical pair no isolated eye is forced.
        horizontal = [["B5", "D5"], ["B4", "D4"], ["B3", "D3"]]
        with self.assertRaisesRegex(ValueError, "two eyes"):
            verify_bundle(dict(proof, eye_pairs=horizontal))
        past = [row.replace("O", "X") for row in invaded().board.rows()]
        with self.assertRaisesRegex(ValueError, "two eyes"):
            verify_bundle(dict(proof, position=dict(proof["position"], forbidden=[past])))

    def test_exclusive_defense_and_move_fields(self):
        defense = move_report(chamber(5, 3, "O"))
        for field in ("defense_plans", "reply_certificate", "rectangle_defense"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "exactly one"):
                verify_bundle(dict(defense, **{field: None}))
        reply = move_report(invaded())
        with self.assertRaisesRegex(ValueError, "Only forced life"):
            verify_bundle(dict(reply, eye_pairs=defense["eye_pairs"]))
        ordinary = move_report(chamber(6, 6))
        with self.assertRaisesRegex(ValueError, "Unknown field"):
            verify_bundle(dict(ordinary, moves=[dict(ordinary["moves"][0], eye_pairs=[])]))
        for move in reply["moves"]:
            links = move["eye_pairs"]
            for change in (dict(eye_pairs=[]), dict(eye_pairs=links[:-1]),
                           dict(eye_pairs=[[move["move"], "C4"]] + links[1:]),
                           dict(eye_pairs=defense["eye_pairs"]), dict(eyespace=["C4"]),
                           dict(pairs={}), dict(frame=None)):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    verify_bundle(dict(reply, moves=[dict(move, **change)]))
            with self.assertRaises(ValueError):
                verify_bundle(dict(reply, position=dict(reply["position"], ko=move["move"])))
            with self.assertRaises(ValueError):
                verify_bundle(dict(reply, moves=[{k: v for k, v in move.items() if k != "eye_pairs"}]))

    def test_sgf_labels_and_text_stay_with_the_matching_proof(self):
        for puzzle in (chamber(5, 3, "O"), invaded()):
            board = puzzle.board
            report = move_report(puzzle)
            text = export_sgf(puzzle, report)
            loaded = load_sgf(text, node="setup")
            self.assertEqual(replace(loaded.diagram, target=loaded.suggested_target), puzzle)
            self.assertFalse(loaded.warnings)
            root = SGFParser(text).parse()
            output = io.StringIO()
            with redirect_stdout(output):
                print_moves(puzzle, report)
            if report["moves"]:
                self.assertNotIn("LB", root.properties)
                by_move = {m["move"]: m for m in report["moves"]}
                self.assertEqual(len(root.children), len(by_move))
                records = [(child, by_move[board.coord(sgf_point(child.properties["B"][0], board.size))])
                           for child in root.children]
            else:
                records = [(root, report)]
            for node, record in records:
                self.assertFalse(node.children)
                labels = [label.split(":") for label in node.properties["LB"]]
                self.assertEqual([(board.coord(sgf_point(point, board.size)), int(i)) for point, i in labels],
                                 [(point, i) for i, pair in enumerate(record["eye_pairs"], 1) for point in pair])
                lines = eye_instructions(record["eye_pairs"])
                self.assertEqual(len(lines), 1 + len(record["eye_pairs"]))
                self.assertIn("take its mate", lines[0])
                for line in lines:
                    self.assertIn(line, node.properties["C"][0])
                    self.assertIn(line, output.getvalue())

    def test_batch_maps_both_endpoints_and_verifies_in_the_original_frame(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            expected = {}
            for label, diagram in (("clear", chamber(5, 3, "O")), ("invaded", invaded())):
                board = diagram.board
                original = move_report(diagram)
                for symmetry in range(8):
                    puzzle = diagram.transformed(symmetry)
                    if symmetry % 2:
                        flip = str.maketrans("XO", "OX")
                        puzzle = replace(puzzle, to_play=puzzle.to_play.translate(flip),
                                         board=Board(board.size, puzzle.board.cells.translate(flip)))
                    mapping = permutation(board.size, symmetry)

                    def mapped(coord):
                        return board.coord(mapping[board.point(coord)]) if coord else None

                    witnesses = {
                        mapped(m.get("move")): {frozenset(map(mapped, pair)) for pair in m["eye_pairs"]}
                        for m in (original["moves"] or [original])
                    }
                    name = f"{label}{symmetry}.sgf"
                    expected[name] = puzzle, witnesses
                    source = export_sgf(puzzle, {"status": "Puzzle", "moves": []})
                    (folder / name).write_text(source, encoding="utf-8")
            with patch("go_algebra.find_moves", wraps=find_moves) as solve:
                batch = run_batch(folder)
                self.assertEqual(batch["summary"]["solved"], 16)
                self.assertEqual(batch["summary"]["reused"], 14)
                self.assertEqual(verify_batch(batch, folder)["claims_verified"], 32)
                self.assertEqual(solve.call_count, 2)
            output = io.StringIO()
            with redirect_stdout(output):
                print_batch(batch)
            for result in batch["results"]:
                puzzle, witnesses = expected[result["file"]]
                proof = result["proof"]
                self.assertTrue(verify_bundle(proof, expected=puzzle)["valid"])
                records = proof["moves"] or [proof]
                self.assertEqual({m.get("move"): pairs(m) for m in records}, witnesses)
                for m in records:
                    self.assertIn(" ".join(eye_instructions(m["eye_pairs"])), output.getvalue())
            batch["results"][1]["proof"]["eye_pairs"] = batch["results"][0]["proof"]["eye_pairs"]
            with self.assertRaises(ValueError):
                verify_batch(batch, folder)


if __name__ == "__main__":
    unittest.main()
