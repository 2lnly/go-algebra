"""Adversarial and compatibility tests for self-contained proof files."""

import copy
import json
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from go_algebra import Board, Diagram, move_report
from go_formats import parse_proof_json, verify_bundle


def puzzle(name, target, turn):
    path = Path(__file__).parent / "examples" / f"{name}.txt"
    board = Board.parse(path.read_text())
    return Diagram(board, board.component(board.point(target)), turn)


class ProofValidation(unittest.TestCase):
    def test_input_binding_checks_each_fact_without_solving(self):
        base = puzzle("sealed_three", "A7", "X")
        board = base.board
        marker = board.point("B6")
        other_board = Board(board.size, board.cells[:marker] + "O" + board.cells[marker+1:])
        report = parse_proof_json(json.dumps(move_report(base)))
        alternatives = [
            replace(base, board=other_board),
            replace(base, target=board.component(board.point("G7"))),
            replace(base, to_play="O"),
            replace(base, ko=marker),
            replace(base, forbidden=frozenset({other_board.cells})),
            base.transformed(1),
        ]
        with patch("go_algebra.find_moves", side_effect=AssertionError("Unexpected solver call")):
            self.assertEqual(verify_bundle(report, expected=base)["claims_verified"], 1)
            for alternative in alternatives:
                with self.subTest(alternative=alternative), self.assertRaisesRegex(ValueError, "expected diagram"):
                    verify_bundle(report, expected=alternative)

    def test_binding_applies_to_unresolved_and_already_alive(self):
        for name, status in (("two_eyes", "TARGET_ALREADY_ALIVE"), ("straight_three", "UNRESOLVED")):
            diagram = puzzle(name, "A5", "O")
            report = move_report(diagram)
            self.assertEqual(report["status"], status)
            self.assertTrue(verify_bundle(report, expected=diagram)["valid"])
            with self.assertRaisesRegex(ValueError, "expected diagram"):
                verify_bundle(report, expected=replace(diagram, to_play="X"))

    def test_malformed_json_and_duplicate_fields_fail_cleanly(self):
        for text in (
            '{"moves":[{"rule":"star-nakade","rule":"last-liberty"}]}',
            '{"ko":null,"ko":"C6"}',
            '{"value":NaN}', '{"value":Infinity}', '{"value":-Infinity}', '{"value":1e900}',
            "[" * 4000 + "]" * 4000, None,
        ):
            with self.subTest(value=str(text)[:50]), self.assertRaises(ValueError):
                parse_proof_json(text)

    def test_exact_position_format_prevents_silent_normalization(self):
        report = move_report(puzzle("sealed_three", "A7", "O"))
        rows = report["position"]["rows"]
        changes = (
            lambda position: position.update(rows=[""] + rows),
            lambda position: position.update(rows=["\n".join(rows)]),
            lambda position: position.update(rows=[" " + row for row in rows]),
            lambda position: position.pop("ko"),
            lambda position: position.update(ko="B06"),
            lambda position: position.update(ko=["B6"]),
            lambda position: position.update(forbidden=[rows, rows]),
            lambda position: position.update(forbidden=[["XX", "XX"]]),
            lambda position: position.update(forbidden=[[".X", "X."]]),
            lambda position: position.update(to_play="White"),
            lambda position: position.update(target=[True]),
            lambda position: position.update(allow_suicide=True),
        )
        for change in changes:
            edited = copy.deepcopy(report)
            change(edited["position"])
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify_bundle(edited)

    def test_reject_unrelated_certificates_and_extraneous_evidence(self):
        already_alive = move_report(puzzle("two_eyes", "A5", "X"))
        certificate = already_alive["life_certificate_now"]
        for name, target, turn in (("straight_three", "A5", "O"), ("sealed_three", "A7", "X")):
            report = move_report(puzzle(name, target, turn))
            report["life_certificate_now"] = certificate
            with self.assertRaises(ValueError):
                verify_bundle(report)
        capture = move_report(puzzle("capture", "C3", "X"))
        for field, value in (
            ("life_certificate_after_move", certificate),
            ("support_certificate_before_move", certificate),
            ("eyespace", ["D3"]),
            ("move", "D+3"),
            ("move", "D03"),
            ("extra_rule", "square-nakade"),
        ):
            edited = copy.deepcopy(capture)
            edited["moves"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_bundle(edited)

    def test_full_wall_is_checked_when_optional_support_is_supplied(self):
        diagram = puzzle("symmetric_square", "A4", "O")
        report = move_report(diagram)
        # Old v1 exports use the empty certificate. Omitting this optional
        # witness has exactly the same meaning when there is no outside wall.
        self.assertEqual(verify_bundle(report, expected=diagram)["claims_verified"], 4)
        move = report["moves"][0]
        move.pop("support_certificate_before_move")
        self.assertEqual(verify_bundle(report, expected=diagram)["claims_verified"], 4)
        for bad in (
            {"color": "X", "chains": [], "regions": []},
            {"color": "O", "chains": [["A4"]], "regions": []},
            {"color": "O", "chains": [], "regions": [["B3"]]},
            {"color": "O", "chains": [], "regions": [], "claims": "safe"},
        ):
            move["support_certificate_before_move"] = bad
            with self.subTest(certificate=bad), self.assertRaises(ValueError):
                verify_bundle(report)

    def test_history_is_compared_by_content_in_any_order(self):
        puzzle_diagram = puzzle("sealed_three", "A7", "X")
        diagram = replace(puzzle_diagram, forbidden=frozenset({"." * 49, "X" + "." * 48}))
        report = move_report(diagram)
        report["position"]["forbidden"].reverse()
        report["position"]["target"].reverse()
        self.assertEqual(verify_bundle(report, expected=diagram)["claims_verified"], 1)


if __name__ == "__main__":
    unittest.main()
