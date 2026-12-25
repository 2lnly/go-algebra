"""Cross-check two-response witnesses through the exported proof interface."""

import unittest
from copy import deepcopy
from unittest.mock import patch

from go_algebra import move_report, play_once
from go_formats import export_sgf, load_sgf, verify_bundle
from test_formats import example


class MiaiProofs(unittest.TestCase):
    def test_response_witness_and_status_must_agree(self):
        for puzzle, target in (("miai_split.txt", "A7"), ("miai_connect.txt", "F3")):
            diagram = example(puzzle, target=target)
            proof = move_report(diagram)
            self.assertEqual(proof["status"], "PROVEN_MIAI_MOVE")
            with patch("go_algebra.find_moves", side_effect=AssertionError):
                self.assertEqual(verify_bundle(proof, diagram)["claims_verified"], 1)
            for status, edits in (
                ("PROVEN_LIVE_MOVE", {}),
                (proof["status"], {"eyespace": []}),
                (proof["status"], {"eyespace": ["A1", "G1"]}),
                (proof["status"], {"rule": "join-chains"}),
            ):
                changed = deepcopy(proof)
                changed["status"] = status
                changed["moves"][0].update(edits)
                with self.assertRaises(ValueError):
                    verify_bundle(changed)

    def test_support_and_history_are_required(self):
        proof = move_report(example("miai_connect.txt", target="F3"))
        move, = proof["moves"]
        self.assertEqual(set(move["eyespace"]), {"F5", "E4"})
        move["life_certificate_after_move"] = move["support_certificate_before_move"]
        with self.assertRaises(ValueError):
            verify_bundle(proof)
        move["life_certificate_after_move"] = None
        move["support_certificate_before_move"] = None
        with self.assertRaises(ValueError):
            verify_bundle(proof)

    def test_sgf_marks_responses_without_playing_them(self):
        diagram = example("miai_split.txt", target="A7")
        sgf = export_sgf(diagram, move_report(diagram))
        self.assertIn("SQ[cb][db]", sgf)
        self.assertEqual(sgf.count(";B["), 1)
        self.assertNotIn(";W[", sgf)
        last = load_sgf(sgf, node="last")
        self.assertEqual(last.diagram.board, play_once(diagram, diagram.board.point("B5")))

    def test_only_original_position_is_played(self):
        for name, target in (("miai_capture.txt", "A7"), ("miai_connect.txt", "F3")):
            diagram = example(name, target=target)
            with patch("go_algebra.play_once", wraps=play_once) as play:
                proof = move_report(diagram)
                self.assertEqual(proof["status"], "PROVEN_MIAI_MOVE")
                verify_bundle(proof, diagram)
                self.assertTrue(play.called)
                for call in play.call_args_list:
                    self.assertEqual(call.args[0], diagram)

    def test_direct_connection_has_priority(self):
        proof = move_report(example("connect_to_life.txt", target="C3"))
        self.assertEqual(proof["status"], "PROVEN_LIVE_MOVE")
        self.assertEqual([p["move"] for p in proof["moves"]], ["C4"])
