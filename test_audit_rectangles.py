"""Run a small rectangle audit and check that failures are detected."""

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import audit_rectangles
from go_algebra import Recommendation, find_moves, move_report
from go_formats import verify_bundle


class RectangleAudit(unittest.TestCase):
    def test_every_orientation_but_only_one_solve_per_shape_and_turn(self):
        with patch("go_algebra.find_moves", wraps=find_moves) as solve, \
             patch("audit_rectangles.verify_bundle", wraps=verify_bundle) as verify:
            # Include 6×7 and 7×6 so the larger survival proof must transpose.
            report = audit_rectangles.audit(max_side=7)
        self.assertEqual(report["defender_first"], {
            "rectangles": 49, "solves": 28, "transported": 21, "verified_claims": 204,
            "statuses": {
                "FORCED_CAPTURE": 4, "PROVEN_LIVE_MOVE": 10, "PROVEN_MIAI_MOVE": 11,
                "PROVEN_THREE_GATE_MOVE": 2, "PROVEN_FOUR_GATE_MOVE": 3,
                "PROVEN_RECTANGLE_MOVE": 19,
            },
        })
        self.assertEqual(report["attacker_first"], {
            "rectangles": 49, "solves": 28, "transported": 21, "verified_claims": 54,
            "statuses": {"PROVEN_KILL_MOVE": 6, "FORCED_LIFE": 43},
        })
        self.assertEqual(solve.call_count, 56)
        self.assertEqual(len({call.args[0] for call in solve.call_args_list}), 56)
        expected = [
            audit_rectangles.chamber(h, w, turn)
            for h in range(1, 8) for w in range(1, 8) for turn in "XO"
        ]
        self.assertCountEqual([call.kwargs["expected"] for call in verify.call_args_list], expected)

    def test_attacker_first_scope_through_the_maximum_dimension(self):
        losses = {(h, w) for h in range(1, 24) for w in range(1, 24)
                  if audit_rectangles._expected(h, w, "O")[0] != "FORCED_LIFE"}
        self.assertEqual(losses, {(1, 1), (1, 2), (2, 1), (2, 2), (1, 3), (3, 1)})

    def test_maximum_rectangle_is_fully_enclosed_by_the_marked_chain(self):
        d = audit_rectangles.chamber(23, 23)
        self.assertEqual(d.board.size, 25)
        interior, = d.board.components(".")
        self.assertEqual(len(interior), 23**2)
        self.assertEqual(len(d.target), 25**2 - 23**2)
        self.assertEqual(d.board.rows(), ["X" * 25] + ["X" + "." * 23 + "X"] * 23 + ["X" * 25])

    def test_valid_but_unexpected_status_is_rejected(self):
        unresolved = Recommendation("UNRESOLVED", "live", ())
        with patch("go_algebra.find_moves", return_value=unresolved), \
             self.assertRaisesRegex(AssertionError, "FORCED_CAPTURE"):
            audit_rectangles.audit(1)

    def test_tampered_capture_proof_is_rejected(self):
        def altered(*args, **kwargs):
            proof = move_report(*args, **kwargs)
            proof["capture_certificate"]["area"] = []
            return proof

        with patch("go_algebra.move_report", side_effect=altered), \
             self.assertRaisesRegex(AssertionError, "1×1.*verification"):
            audit_rectangles.audit(1)

    def test_transport_is_checked_against_the_other_board(self):
        with patch("audit_rectangles._transport", side_effect=lambda result, *a, **k: result), \
             self.assertRaisesRegex(AssertionError, "1×2.*verification"):
            audit_rectangles.audit(2)

    def test_command_line_json_and_size_limits(self):
        out = io.StringIO()
        with patch("sys.argv", ["audit_rectangles.py", "--max-side", "1", "--json"]), \
             redirect_stdout(out):
            self.assertEqual(audit_rectangles.main(), 0)
        self.assertEqual(json.loads(out.getvalue()), audit_rectangles.audit(1))
        for bad in (0, 24, True, "6", 5.5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                audit_rectangles.audit(bad)


if __name__ == "__main__":
    unittest.main()
