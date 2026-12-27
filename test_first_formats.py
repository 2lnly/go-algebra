"""Interchange and verification for rectangle defenses and direct responses."""

import io
import json
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from audit_rectangles import chamber
from go_algebra import Board, find_moves, move_report, print_moves
from go_batch import print_batch, run_batch, verify_batch
from go_first_attack import sectors
from go_formats import (
    SGFParser, export_sgf, frame_from_json, load_sgf, parse_proof_json,
    rectangle_instructions, verify_bundle,
)


def invaded():
    base = chamber(6, 6)
    cells = list(base.board.cells)
    cells[base.board.point("G2")] = "O"
    return replace(base, board=Board(8, "".join(cells)))


class FirstAttackFormats(unittest.TestCase):
    def test_defense_round_trip_without_solving(self):
        diagram = chamber(6, 6, "O")
        report = parse_proof_json(json.dumps(move_report(diagram)))
        self.assertEqual(report["status"], "FORCED_LIFE")
        self.assertEqual(report["moves"], [])
        defense = report["rectangle_defense"]
        self.assertEqual(defense["frame"], ["B7", "B2", "G7"])
        self.assertEqual([(s["from"], s["to"], s["response"]) for s in defense["sectors"]],
                         [("D3", "G2", "C7"), ("C5", "B2", "G6"),
                          ("E6", "B7", "F2"), ("F4", "G7", "B3")])
        with patch("go_algebra.find_moves", side_effect=AssertionError), \
             patch("go_algebra.play_once", side_effect=AssertionError), \
             patch("go_first_attack.reserve", side_effect=AssertionError):
            self.assertEqual(verify_bundle(report, expected=diagram)["claims_verified"], 1)

    def test_defense_requires_the_full_exact_sector_table(self):
        report = move_report(chamber(6, 6, "O"))
        defense = report["rectangle_defense"]
        table = defense["sectors"]
        for bad in (None, {}, dict(defense, other=True), dict(defense, frame=["B7", "G7"]),
                    dict(defense, frame=["B7", "B2", False]), dict(defense, sectors=table[:-1]),
                    dict(defense, sectors=table[::-1]), dict(defense, sectors=table * 2)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                verify_bundle(dict(report, rectangle_defense=bad))
        for key in ("from", "to", "response", "frame", "extra"):
            edited = [dict(table[0], **{key: table[1].get(key)})] + table[1:]
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_bundle(dict(report, rectangle_defense=dict(defense, sectors=edited)))

    def test_defense_requires_clear_chamber_and_history(self):
        report = move_report(chamber(6, 6, "O"))
        occupied = invaded().board.rows()
        past = [row.replace("O", "X") for row in occupied]
        for change in (dict(rows=occupied), dict(forbidden=[past])):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "cannot guarantee"):
                verify_bundle(dict(report, position=dict(report["position"], **change)))

    def test_exactly_one_defense_and_only_for_forced_life(self):
        cases = {"reply_certificate": chamber(1, 4, "O"), "defense_plans": chamber(3, 3, "O"),
                 "rectangle_defense": chamber(6, 6, "O")}
        live = move_report(invaded())
        for field, diagram in cases.items():
            report = move_report(diagram)
            self.assertEqual(verify_bundle(report)["claims_verified"], 1)
            for extra in cases.keys() - {field}:
                with self.subTest(field=field, extra=extra), self.assertRaisesRegex(ValueError, "exactly one"):
                    verify_bundle(dict(report, **{extra: None}))
            with self.assertRaisesRegex(ValueError, "Only forced life"):
                verify_bundle(dict(live, **{field: report.pop(field)}))
            with self.assertRaisesRegex(ValueError, "exactly one"):
                verify_bundle(report)

    def test_response_frame_is_bound_to_move_and_intruder(self):
        diagram = invaded()
        report = parse_proof_json(json.dumps(move_report(diagram)))
        self.assertEqual(report["status"], "PROVEN_RECTANGLE_MOVE")
        self.assertEqual({m["rule"] for m in report["moves"]}, {"rectangle-response"})
        self.assertEqual({m["move"] for m in report["moves"]}, {"C7", "B6"})
        with patch("go_first_attack.responses", side_effect=AssertionError):
            self.assertEqual(verify_bundle(report, expected=diagram)["claims_verified"], 2)
        first, second = report["moves"]
        for change in (dict(frame=None), dict(frame=second["frame"]), dict(move="D6"),
                       dict(rule="rectangle-life"), dict(eyespace=["B3"])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify_bundle(dict(report, moves=[dict(first, **change)]))
        for change in (dict(ko=first["move"]), dict(rows=chamber(6, 6).board.rows())):
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify_bundle(dict(report, position=dict(report["position"], **change)))

    def test_defense_marks_and_instructions_without_inventing_an_attack(self):
        diagram = chamber(6, 6, "O")
        report = move_report(diagram)
        sgf = export_sgf(diagram, report)
        root = SGFParser(sgf).parse()
        self.assertFalse(root.children)
        self.assertEqual(root.properties["SQ"], ["cb", "gc", "fg", "bf"])
        self.assertIn("FIRST_ATTACK.md", root.properties["C"][0])
        loaded = load_sgf(sgf, node="setup")
        self.assertEqual(replace(loaded.diagram, target=loaded.suggested_target), diagram)
        output = io.StringIO()
        with redirect_stdout(output):
            print_moves(diagram, report)
        lines = rectangle_instructions(report["rectangle_defense"])
        self.assertEqual(len(lines), 5)
        self.assertIn("pass", lines[-1])
        self.assertIn("C7", lines[-1])
        for line in lines:
            self.assertIn(line, root.properties["C"][0])
            self.assertIn(line, output.getvalue())

    def test_sgf_response_variations_mark_their_own_corners(self):
        diagram = invaded()
        root = SGFParser(export_sgf(diagram, move_report(diagram))).parse()
        self.assertEqual({child.properties["B"][0]: child.properties["SQ"] for child in root.children},
                         {"cb": ["bb", "bg", "gb"], "bc": ["bb", "gb", "bg"]})
        for child in root.children:
            self.assertFalse(child.children)
            self.assertIn("FIRST_ATTACK.md", child.properties["C"][0])
        clear = chamber(6, 6)
        ordinary = SGFParser(export_sgf(clear, move_report(clear))).parse()
        self.assertIn("RECTANGLES.md", ordinary.children[0].properties["C"][0])

    def test_batch_rebuilds_sector_coordinates_in_each_orientation(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            expected = {}
            for label, diagram in (("clear", chamber(6, 8, "O")), ("invaded", invaded())):
                for symmetry in (0, 1, 5):
                    puzzle = diagram.transformed(symmetry)
                    if symmetry:
                        flip = str.maketrans("XO", "OX")
                        board = Board(puzzle.board.size, puzzle.board.cells.translate(flip))
                        puzzle = replace(puzzle, board=board, to_play=puzzle.to_play.translate(flip))
                    name = f"{label}{symmetry}.sgf"
                    expected[name] = puzzle
                    source = export_sgf(puzzle, {"status": "Puzzle", "moves": []})
                    (folder / name).write_text(source, encoding="utf-8")
            with patch("go_algebra.find_moves", wraps=find_moves) as solve:
                batch = run_batch(folder)
                self.assertEqual(batch["summary"]["solved"], 6)
                self.assertEqual(batch["summary"]["reused"], 4)
                self.assertTrue(verify_batch(batch, folder)["valid"])
                self.assertEqual(solve.call_count, 2)
            output = io.StringIO()
            with redirect_stdout(output):
                print_batch(batch)
            defenses = []
            for result in batch["results"]:
                puzzle = expected[result["file"]]
                proof = result["proof"]
                self.assertTrue(verify_bundle(proof, expected=puzzle)["valid"])
                if proof["moves"]:
                    for move in proof["moves"]:
                        self.assertEqual(move["rule"], "rectangle-response")
                        a, b, c = move["frame"]
                        self.assertIn(f"{move['move']} ({a} toward {b}, across to {c})", output.getvalue())
                else:
                    defense = proof["rectangle_defense"]
                    defenses.append(defense)
                    frame = frame_from_json(puzzle.board, defense["frame"])
                    self.assertEqual(defense["sectors"], sectors(puzzle, frame))
                    for line in rectangle_instructions(defense):
                        self.assertIn(line, output.getvalue())
            defenses[1]["sectors"] = defenses[0]["sectors"]
            with self.assertRaisesRegex(ValueError, "sectors"):
                verify_batch(batch, folder)


if __name__ == "__main__":
    unittest.main()
