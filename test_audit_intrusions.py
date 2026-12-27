"""Check placement coverage and failure handling on small static intrusions."""

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import audit_intrusions as audit
from go_algebra import Recommendation, find_moves, move_report
from go_formats import verify_bundle


class IntrusionAudit(unittest.TestCase):
    def test_verify_every_ordered_placement_and_solve_once_per_orbit(self):
        checked = []

        def inspect(proof, *, expected):
            board = expected.board
            self.assertEqual(expected.to_play, "X")
            self.assertEqual(board.cells.count("O"), 1)
            self.assertEqual(expected.target, frozenset(i for i, v in enumerate(board.cells) if v == "X"))
            interior = [divmod(i, board.size) for i, v in enumerate(board.cells) if v != "X"]
            rows, cols = zip(*interior)
            h, w = len(set(rows)), len(set(cols))
            self.assertEqual(h * w, len(interior))
            for axis in (rows, cols):
                self.assertGreater(min(axis), 0)
                self.assertLess(max(axis), board.size - 1)
                self.assertEqual(max(axis) - min(axis) + 1, len(set(axis)))
            y, x = divmod(board.cells.index("O"), board.size)
            checked.append((h, w, y - min(rows) + 1, x - min(cols) + 1))
            return verify_bundle(proof, expected=expected)

        with patch("go_algebra.find_moves", wraps=find_moves) as solve, \
             patch("audit_intrusions.verify_bundle", side_effect=inspect):
            report = audit.audit(7)
        self.assertEqual(solve.call_count, 105)
        self.assertEqual((report["placements"], report["solves"], report["transported"]), (625, 105, 520))
        self.assertCountEqual(checked, [
            (h, w, r, c) for h in range(3, 8) for w in range(3, 8)
            for r in range(1, h + 1) for c in range(1, w + 1)
        ])
        self.assertEqual(sum(report["statuses"].values()), 625)
        self.assertEqual(report["verified_claims"], 1772)
        self.assertEqual(report["unresolved"], 0)
        self.assertEqual(report["unresolved_orbits"], [])

    def test_geometry_through_the_maximum_side_without_solving(self):
        cases = list(audit._representatives(23))
        self.assertEqual(len(cases), 10153)
        images = [local for case in cases for _, local, _, _ in audit._orbit(case)]
        self.assertEqual(len(images), 74529)
        self.assertEqual(len(set(images)), len(images))
        self.assertIn((3, 23, 3, 23), images)
        self.assertIn((23, 3, 23, 3), images)
        self.assertIn((23, 23, 12, 12), images)

    def test_unresolved_is_a_gap_and_has_no_claims(self):
        with patch("go_algebra.find_moves", return_value=Recommendation("UNRESOLVED", "live", ())):
            report = audit.audit(3)
        self.assertEqual(report["unresolved"], 9)
        self.assertEqual(report["verified_claims"], 0)
        self.assertEqual([g["placements"] for g in report["unresolved_orbits"]], [4, 4, 1])

    def test_cli_fails_if_a_known_family_becomes_unresolved(self):
        for fmt in ([], ["--json"]):
            args = ["audit_intrusions.py", "--max-side", "3", *fmt]
            with patch("sys.argv", args), redirect_stdout(io.StringIO()), \
                 patch("go_algebra.find_moves", return_value=Recommendation("UNRESOLVED", "live", ())):
                self.assertEqual(audit.main(), 1)

    def test_broken_transport_fails(self):
        with patch("audit_intrusions._transport", side_effect=lambda result, *a, **k: result), \
             self.assertRaisesRegex(AssertionError, "3×3.*(transport|verification)"):
            audit.audit(3)

    def test_tampered_certificate_fails(self):
        def corrupt(*args, **kwargs):
            proof = move_report(*args, **kwargs)
            proof["moves"][0]["eye_pairs"] = []
            return proof

        with patch("go_algebra.move_report", side_effect=corrupt), \
             self.assertRaisesRegex(AssertionError, "3×3.*verification"):
            audit.audit(3)

    def test_json_and_size_limits(self):
        out = io.StringIO()
        with patch("sys.argv", ["audit_intrusions.py", "--max-side", "3", "--json"]), redirect_stdout(out):
            self.assertEqual(audit.main(), 0)
        self.assertEqual(json.loads(out.getvalue()), {
            "max_side": 3, "placements": 9, "solves": 3, "transported": 6, "verified_claims": 24,
            "statuses": {"PROVEN_MIAI_MOVE": 9}, "unresolved": 0, "unresolved_orbits": [],
        })
        for bad in (2, 24, True, 3.5, "7"):
            with self.subTest(side=bad), self.assertRaises(ValueError):
                audit.audit(bad)
        with self.assertRaises(ValueError):
            audit.audit(3, jobs=0)


if __name__ == "__main__":
    unittest.main()
