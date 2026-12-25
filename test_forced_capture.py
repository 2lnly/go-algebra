"""Defender-first capture certificates and their limits."""

import copy
import json
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from go_algebra import Board, Diagram, move_report
from go_formats import verify_bundle


def defend(name):
    board = Board.parse((Path(__file__).parent / "examples" / f"{name}.txt").read_text())
    return Diagram(board, board.component(0))


class ForcedCapture(unittest.TestCase):
    def test_capture_is_one_verified_claim_without_a_suggested_move(self):
        for name, area in (
            ("sealed_two", "B6 C6"),
            ("sealed_square", "B6 C6 B5 C5"),
            ("finish_nakade", "B6 C6 D6"),
            ("shared_wall", "D7 B6 D6 D5 A4 B4 C4"),
            ("symmetric_square", "B3 C3 B2 C2"),
        ):
            with self.subTest(name=name):
                diagram = defend(name)
                report = json.loads(json.dumps(move_report(diagram)))
                self.assertEqual(report["status"], "FORCED_CAPTURE")
                self.assertEqual(report["moves"], [])
                proof = report["capture_certificate"]
                self.assertTrue(proof["rule"])
                self.assertCountEqual(proof["area"], area.split())
                if name == "symmetric_square":
                    self.assertIsNone(proof["support"])
                else:
                    self.assertEqual(proof["support"]["color"], "O")
                with patch("go_algebra.find_moves", side_effect=AssertionError("Unexpected solve")):
                    self.assertEqual(verify_bundle(report, expected=diagram)["claims_verified"], 1)

    def test_history_guard_uses_the_attacker_even_when_white_defends(self):
        base = defend("sealed_two")
        board = Board(7, base.board.cells.translate(str.maketrans("XO", "OX")))
        for color, expected in (("X", "UNRESOLVED"), ("O", "FORCED_CAPTURE")):
            past = list(board.cells)
            past[board.point("B6")] = color
            diagram = Diagram(board, base.target, "O", forbidden=frozenset({"".join(past)}))
            report = move_report(diagram)
            self.assertEqual(report["status"], expected)
            self.assertTrue(verify_bundle(report, expected=diagram)["valid"])

    def test_attacker_first_race_does_not_prove_defender_first_capture(self):
        board = Board.parse("XXXXOOO\nX..XOOO\nXXXXOOO\nOOOOOOO\nO..OOOO\nOOOOOOO\nOOOOOOO")
        diagram = Diagram(board, board.component(0))
        attack = move_report(replace(diagram, to_play="O"))
        self.assertEqual({move["rule"] for move in attack["moves"]}, {"liberty-race"})
        report = move_report(diagram)
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertIsNone(report.get("capture_certificate"))

    def test_empty_star_has_a_saving_move(self):
        report = move_report(defend("sealed_three"))
        self.assertEqual(report["status"], "PROVEN_LIVE_MOVE")
        self.assertIsNone(report.get("capture_certificate"))

    def test_missing_or_tampered_capture_evidence_fails_verification(self):
        report = move_report(defend("sealed_two"))
        for field, value in (
            ("rule", "unknown"),
            ("area", ["B6"]),
            ("area", ["B6", "B6", "C6"]),
            ("support", None),
        ):
            edited = copy.deepcopy(report)
            edited["capture_certificate"][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                verify_bundle(edited)
        report.pop("capture_certificate")
        with self.assertRaises(ValueError):
            verify_bundle(report)


if __name__ == "__main__":
    unittest.main()
