"""Counting first-attack obstructions across certified separator families."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from audit_rectangles import chamber
from go_algebra import Board, Certificate, MoveProof, move_report, permutation, transform_move_proof
from go_formats import export_sgf, verify_bundle
from go_four_cut import four_cuts
from go_resilient import failures, resilient_plans, verify_resilience


class ResilientGates(unittest.TestCase):
    def test_forced_life_family_in_bundle_and_sgf(self):
        for h, w in ((3, 3), (4, 3), (4, 4)):
            d = chamber(h, w, "O")
            with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
                report = move_report(d)
                self.assertEqual(report["status"], "FORCED_LIFE")
                self.assertEqual(report["moves"], [])
                with patch("go_resilient.resilient_plans", side_effect=AssertionError("Regenerated")):
                    self.assertTrue(verify_bundle(report, d)["valid"])
            sgf = export_sgf(d, report)
            self.assertIn("Respond at", sgf)
            self.assertNotIn(";B[", sgf)
            self.assertNotIn(";W[", sgf)

    def test_reject_corrupt_or_incomplete_family(self):
        d = chamber(4, 4, "O")
        for kind in ("header", "omit", "points", "shape", "finish", "two_certificates"):
            r = move_report(d)
            plans = r["defense_plans"]
            p = plans[0]
            if kind == "header":
                r["status"] = "UNRESOLVED"
            elif kind == "omit":
                plans.pop()
            elif kind == "points":
                p["blocked_by"].pop()
            elif kind == "shape":
                p["finishes"] = {}
            elif kind == "finish":
                p["anchors"]["D4"]["B4"][0] = "A1"
            else:
                r["reply_certificate"] = {}
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                verify_bundle(r, d)

    def test_expected_rectangles_without_generating_an_attack_or_response(self):
        for height, width, rule, count in (
            (3, 3, "three-gates", 8), (3, 4, "three-gates", 6), (4, 4, "four-gates", 4),
        ):
            d = chamber(height, width, "O")
            with self.subTest(shape=(height, width)), patch(
                "go_algebra.play_once", side_effect=AssertionError("Unexpected move")
            ):
                plans = resilient_plans(d)
                self.assertEqual(len(plans), count)
                self.assertEqual({p.rule for p in plans}, {rule})
                self.assertEqual(len({p.move for p in plans}), count)
                self.assertFalse(frozenset.intersection(*(failures(p) for p in plans)))
                with patch("go_resilient.triple_cuts", side_effect=AssertionError), \
                     patch("go_resilient.four_cuts", side_effect=AssertionError):
                    self.assertTrue(verify_resilience(d, plans))

    def test_a_single_four_gate_plan_can_be_blocked_at_its_opening(self):
        d = chamber(3, 5, "O")
        self.assertEqual(len(four_cuts(replace(d, to_play="X"))), 1)
        self.assertEqual(resilient_plans(d), ())
        self.assertFalse(verify_resilience(d, ()))

    def test_all_four_interior_openings_are_necessary_on_the_square(self):
        d = chamber(4, 4, "O")
        plans = resilient_plans(d)
        self.assertEqual(len(plans), 4)
        for omitted in plans:
            others = tuple(p for p in plans if p is not omitted)
            self.assertEqual(len(failures(omitted)), 3)
            self.assertIn(omitted.move, failures(omitted))
            self.assertEqual(len(frozenset.intersection(*(failures(p) for p in others))), 1)
            self.assertFalse(verify_resilience(d, others))

    def test_a_valid_subfamily_is_enough_but_correlated_openings_are_not(self):
        d = chamber(3, 3, "O")
        plans = {d.board.coord(p.move): p for p in resilient_plans(d)}
        good = (plans["B3"], plans["D3"])
        self.assertTrue(verify_resilience(d, good))
        self.assertFalse(verify_resilience(d, (plans["B4"], plans["D4"])))
        self.assertFalse(verify_resilience(d, good + good[:1]))
        # Every supplied plan must check even after the intersection is empty.
        self.assertFalse(verify_resilience(d, good + (replace(plans["C2"], goal="kill"),)))

    def test_spare_finishes_and_spare_rows_have_different_thresholds(self):
        # Synthetic incidences isolate the counting lemma from board geometry.
        plan = MoveProof("three-gates", 0, "live", frozenset({1, 2, 3}), finishes=(
            (1, frozenset({5, 6, 7})), (2, frozenset({5, 8, 9})),
            (3, frozenset({6, 10, 11, 12})),
        ))
        # Five spoils two rows. Six spoils only one because row three has a spare finish.
        self.assertEqual(failures(plan), {0, 5})
        short = replace(plan, finishes=plan.finishes[:1])
        with self.assertRaises(ValueError):
            failures(short)
        with self.assertRaises(ValueError):
            failures(replace(plan, rule="other"))

    def test_four_gate_incidence_counts_each_failing_child_once(self):
        def row(anchor, shared):
            return anchor, frozenset({shared, 100 + anchor, 200 + anchor, 300 + anchor})

        plan = MoveProof("four-gates", 0, "live", frozenset({1, 2, 3}), anchors=(
            (1, (row(11, 90), row(12, 90), row(13, 90))),
            (2, (row(21, 90), row(22, 91), row(23, 91), row(24, 92))),
            (3, (row(31, 91), row(32, 91), row(33, 92), row(34, 93))),
        ))
        # All three occurrences of 90 under mate 1 count once at the root.
        # Mate 2 can spare its one affected anchor. Only 91 disables two mates.
        self.assertEqual(failures(plan), {0, 91})

    def test_history_blocks_openings_as_well_as_later_points_but_ko_is_current_only(self):
        d = chamber(4, 4, "O")
        plans = resilient_plans(d)
        first = plans[0]
        self.assertEqual(resilient_plans(replace(d, ko=first.move)), plans)
        mate, rows = first.anchors[0]
        anchor, options = rows[0]
        for point in (first.move, mate, anchor, min(options)):
            for color in "XO":
                with self.subTest(point=point, color=color):
                    past = list(d.board.cells)
                    past[point] = color
                    restricted = replace(d, forbidden=frozenset({"".join(past)}))
                    self.assertEqual(verify_resilience(restricted, plans), color == "O")
                    if color == "X":
                        self.assertNotIn(point, {p.move for p in resilient_plans(restricted)})

    def test_malformed_foreign_or_duplicated_witness_fields_are_rejected(self):
        for sides in ((3, 4), (4, 4)):
            d = chamber(*sides, "O")
            first, *rest = resilient_plans(d)
            updates = [
                dict(move=True), dict(move=-1), dict(goal="kill"), dict(rule="unknown"),
                dict(life=Certificate("X", (), ())), dict(support=Certificate("X", (), ())),
                dict(pairs=((0, frozenset({1, 2})),)), dict(frame=(1, 2, 3)),
                dict(strips=(((1, 2), (3, 4)),)), dict(eyespace=frozenset({True, -1})),
            ]
            if first.rule == "three-gates":
                y, ends = first.finishes[0]
                updates.extend((
                    dict(anchors=((y, first.finishes),)),
                    dict(finishes=first.finishes + first.finishes[:1]),
                    dict(finishes=((y, ends | {999}),) + first.finishes[1:]),
                    dict(finishes=((y, list(ends)),) + first.finishes[1:]),
                ))
            else:
                y, rows = first.anchors[0]
                updates.extend((
                    dict(finishes=rows), dict(anchors=first.anchors + first.anchors[:1]),
                    dict(anchors=((y, rows + rows[:1]),) + first.anchors[1:]),
                    dict(anchors=((y, rows[:2]),) + first.anchors[1:]),
                ))
            for change in updates:
                with self.subTest(shape=sides, change=change):
                    self.assertFalse(verify_resilience(d, (replace(first, **change), *rest)))
            for malformed in (None, (None, first), [first, *rest], (first,)):
                self.assertFalse(verify_resilience(d, malformed))

    def test_colors_and_symmetries_transport_the_failure_sets(self):
        for h, w in ((3, 3), (3, 4), (4, 4)):
            base = chamber(h, w, "O")
            plans = resilient_plans(base)
            for color in "XO":
                cells = base.board.cells.replace("X", color)
                other = "O" if color == "X" else "X"
                colored = replace(base, board=Board(base.board.size, cells), to_play=other)
                for g in range(8):
                    diagram = colored.transformed(g)
                    size = diagram.board.size
                    mapping = permutation(size, g)
                    mapped = tuple(transform_move_proof(p, size, g) for p in plans)
                    self.assertTrue(verify_resilience(diagram, mapped))
                    expected = {p.move: failures(p) for p in mapped}
                    actual = {p.move: failures(p) for p in resilient_plans(diagram)}
                    self.assertEqual(actual, expected)
                    for old, new in zip(plans, mapped):
                        self.assertEqual(failures(new), {mapping[p] for p in failures(old)})

    def test_requires_attacker_turn_and_a_target_with_multiple_liberties(self):
        base = chamber(3, 3, "O")
        plans = resilient_plans(base)
        for bad in (replace(base, target=frozenset()), replace(base, to_play="X"),
                    chamber(1, 1, "O")):
            self.assertFalse(resilient_plans(bad))
            self.assertFalse(verify_resilience(bad, plans))


if __name__ == "__main__":
    unittest.main()
