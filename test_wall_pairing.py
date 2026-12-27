"""End-to-end tests for pairing the liberties behind an independent wall."""

import json
import unittest
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch

from go_algebra import Board, Diagram, move_report, permutation, play_once
from go_formats import verify_bundle


STAIRCASE = """
    OOOOOOOOOX
    O.O.OOO.XX
    OOOOOO..XX
    OOOOOOXXXX
    OOOO.XXXXX
    OOO..XXXXX
    OOOXXXXXXX
    O.XXXXXXXX
    ..XXXXXXXX
    XXXXXXXXXX
"""

ONE_GATE = STAIRCASE.replace("OOOOOO..XX", "OOOOOOX.XX")
OVERLAP = (STAIRCASE.replace("O.O.OOO.XX", "O.O.OOO.OX")
           .replace("OOOOOO..XX", "OOOOOO...X")
           .replace("OOOOOOXXXX", "OOOOO..XXX"))
PAIRS = {"H8": ("G8", "H9"), "E5": ("D5", "E6"), "B2": ("A2", "B3")}


def puzzle(rows=STAIRCASE, attacker="O", defend=False):
    if attacker == "X":
        rows = rows.translate(str.maketrans("XO", "OX"))
    board = Board.parse(rows)
    target = board.point("K1")
    return Diagram(board, board.component(target), board.cells[target] if defend else attacker)


def witness(report):
    if report["capture_certificate"] is not None:
        return report["capture_certificate"]
    return next(m for m in report["moves"] if m["move"] == "B3")


class WallPairing(unittest.TestCase):
    def checked(self, diagram, status):
        report = json.loads(json.dumps(move_report(diagram)))
        self.assertEqual(report["status"], status)
        with (
            patch("go_algebra.find_moves", side_effect=AssertionError("Unexpected solve")),
            patch("go_pairing.covering_pairs", side_effect=AssertionError("Unexpected rematching")),
            patch("go_pairing.pair_candidates", side_effect=AssertionError("Unexpected new candidate")),
        ):
            verdict = verify_bundle(report, expected=diagram)
        self.assertEqual(verdict["claims_verified"], 1 if status == "FORCED_CAPTURE" else len(report["moves"]))
        return report

    def test_attack_removes_only_covered_points_and_defense_needs_every_pair(self):
        for attacker in "XO":
            base = puzzle(attacker=attacker)
            for g in range(8):
                with self.subTest(attacker=attacker, symmetry=g):
                    mapping = permutation(base.board.size, g)

                    def transform(name):
                        return base.board.coord(mapping[base.board.point(name)])

                    pairs = {transform(p): {transform(a), transform(b)} for p, (a, b) in PAIRS.items()}
                    ports = set().union(*pairs.values())
                    area = ports | pairs.keys()
                    diagram = base.transformed(g)
                    attack = self.checked(diagram, "PROVEN_KILL_MOVE")
                    self.assertCountEqual([m["move"] for m in attack["moves"]], ports)
                    for move in attack["moves"]:
                        self.assertEqual(move["rule"], "pair-wall")
                        self.assertEqual(move["support_certificate_before_move"]["color"], attacker)
                        self.assertCountEqual(move["eyespace"], area)
                        self.assertEqual({p: set(v) for p, v in move["pairs"].items()},
                                         {p: v for p, v in pairs.items() if move["move"] not in v})
                    defense = self.checked(puzzle(attacker=attacker, defend=True).transformed(g), "FORCED_CAPTURE")
                    self.assertFalse(defense["moves"])
                    claim = defense["capture_certificate"]
                    self.assertEqual(claim["rule"], "paired-wall")
                    self.assertEqual(claim["support"]["color"], attacker)
                    self.assertCountEqual(claim["area"], area)
                    self.assertEqual({p: set(v) for p, v in claim["pairs"].items()}, pairs)

    def test_full_cover_and_small_residual_require_distinct_proofs(self):
        attack = puzzle(ONE_GATE)
        move, *others = self.checked(attack, "PROVEN_KILL_MOVE")["moves"]
        self.assertEqual((move["move"], move["rule"]), ("H9", "pair-wall"))
        self.assertEqual(set(move["pairs"]), {"B2", "E5"})
        self.assertEqual([m["move"] for m in others], ["E6", "D5", "B3", "A2"])
        self.assertTrue(all(m["rule"] == "pair-pocket" for m in others))
        remaining = self.checked(replace(attack, ko=attack.board.point("H9")), "PROVEN_KILL_MOVE")
        self.assertEqual(remaining["moves"], others)
        defense = puzzle(ONE_GATE, defend=True)
        report = self.checked(defense, "FORCED_CAPTURE")
        self.assertEqual(report["capture_certificate"]["rule"], "paired-pocket")
        self.assertIn("Only H8", report["capture_reason"])
        report.update(status="FORCED_CAPTURE", capture_certificate={
            "rule": "paired-wall", "area": move["eyespace"],
            "support": move["support_certificate_before_move"], "pairs": move["pairs"],
        })
        with self.assertRaises(ValueError):
            verify_bundle(report, expected=defense)

    def test_single_opening_cannot_be_promoted_to_forced_capture(self):
        from test_partial_pairing import TWO_GATES

        attack = puzzle(TWO_GATES)
        move, = self.checked(attack, "PROVEN_KILL_MOVE")["moves"]
        self.assertEqual((move["move"], move["rule"]), ("A2", "pair-pocket"))
        self.assertIn("H8 and H7", move["reason"])
        self.checked(replace(attack, ko=attack.board.point("A2")), "UNRESOLVED")
        defense = replace(attack, to_play="X")
        report = self.checked(defense, "PROVEN_MIAI_MOVE")
        report.update(status="FORCED_CAPTURE", moves=[], capture_certificate={
            "rule": "paired-pocket", "area": move["eyespace"],
            "support": move["support_certificate_before_move"], "pairs": move["pairs"],
        })
        with self.assertRaises(ValueError):
            verify_bundle(report, expected=defense)

    def test_race_proof_needs_outside_liberties_and_unspoiled_pairs(self):
        from test_sweep_race import matched_race

        for stones in (1, 4, 5):
            d = matched_race(stones)
            report = self.checked(d, "PROVEN_KILL_MOVE")
            move = report["moves"][0]
            self.assertEqual(move["rule"], "pair-race")
            self.assertIsNone(move["support_certificate_before_move"])
            self.assertIn("28 outside liberties", move["reason"])
            move["pairs"]["D8"] = ["D9", move["move"]]
            with self.assertRaises(ValueError):
                verify_bundle(report, expected=d)
            defense = replace(d, to_play="X")
            if stones == 5:
                self.checked(defense, "UNRESOLVED")
                continue
            loss = self.checked(defense, "FORCED_CAPTURE")
            self.assertEqual(loss["capture_certificate"]["rule"], "paired-race")
            self.assertIn(f"{21-stones} turns", loss["capture_reason"])
            loss["capture_certificate"]["area"].pop()
            with self.assertRaises(ValueError):
                verify_bundle(loss, expected=defense)

    def test_an_adjacent_port_cannot_answer_for_two_points(self):
        for defend in (False, True):
            diagram = puzzle(OVERLAP, defend=defend)
            report = self.checked(diagram, "FORCED_CAPTURE" if defend else "PROVEN_KILL_MOVE")
            pairs = witness(report)["pairs"]
            # Both H8 and G7 touch G8. Only H8 has an alternative.
            self.assertCountEqual(pairs["G7"], ["G8", "F7"])
            self.assertCountEqual(pairs["H8"], ["H9", "J8"])
            pairs["H8"] = ["H9", "G8"]
            with self.subTest(defend=defend), self.assertRaises(ValueError):
                verify_bundle(report, expected=diagram)

    def test_pairing_claim_is_specific_to_the_opening_and_rule(self):
        diagram = puzzle()
        report = self.checked(diagram, "PROVEN_KILL_MOVE")
        # E6 covers E5 directly. B3 instead needs a pair for E5.
        witness(report)["pairs"] = next(m["pairs"] for m in report["moves"] if m["move"] == "E6")
        with self.assertRaises(ValueError):
            verify_bundle(report, expected=diagram)

        # With just two separated pockets the simpler sweep theorem suffices.
        rows = STAIRCASE.replace("O.O.OOO.XX", "O.O.OOOXXX").replace("OOOOOO..XX", "OOOOOOXXXX")
        smaller = puzzle(rows)
        sweep = self.checked(smaller, "PROVEN_KILL_MOVE")
        self.assertEqual(witness(sweep)["rule"], "sweep-wall")
        witness(sweep)["pairs"] = {"E5": ["D5", "E6"]}
        with self.assertRaises(ValueError):
            verify_bundle(sweep, expected=smaller)

    def test_forged_pairing_policies_coordinates_and_support(self):
        for defend in (False, True):
            diagram = puzzle(defend=defend)
            report = self.checked(diagram, "FORCED_CAPTURE" if defend else "PROVEN_KILL_MOVE")
            support = "support" if defend else "support_certificate_before_move"
            area = "area" if defend else "eyespace"
            changes = (
                lambda proof: proof.pop("pairs"),
                lambda proof: proof.update(pairs=[]),
                lambda proof: proof["pairs"].pop("H8"),
                lambda proof: proof["pairs"].update({"E05": ["D5", "E6"]}),
                lambda proof: proof["pairs"].update({"h8": ["G8", "H9"]}),
                lambda proof: proof["pairs"].update(H8=["G8", "G8"]),
                lambda proof: proof["pairs"].update(H8=["H9"]),
                lambda proof: proof["pairs"].update(H8=["H9", "G8", "B3"]),
                lambda proof: proof["pairs"].update(H8=["G8", "H09"]),
                lambda proof: proof["pairs"].update(H8=["G8", True]),
                lambda proof: proof["pairs"].update(H8=["D5", "E6"], E5=["G8", "H9"]),
                lambda proof: proof.update({support: None}),
                lambda proof: proof[area].remove("E5"),
            )
            for change in changes:
                forged = deepcopy(report)
                change(witness(forged))
                with self.subTest(defend=defend, change=change), self.assertRaises(ValueError):
                    verify_bundle(forged, expected=diagram)

    def test_history_covers_unplayed_ports_and_interiors_on_either_turn(self):
        for defend in (False, True):
            base = puzzle(defend=defend)
            status = "FORCED_CAPTURE" if defend else "PROVEN_KILL_MOVE"
            for point in ("E5", "E6"):
                for previous in "XO":
                    cells = list(base.board.cells)
                    cells[base.board.point(point)] = previous
                    past = "".join(cells)
                    diagram = replace(base, forbidden=frozenset({past}))
                    with self.subTest(defend=defend, point=point, previous=previous):
                        self.checked(diagram, "UNRESOLVED" if previous == "O" else status)
                        if previous == "O":
                            forged = move_report(base)
                            forged["position"]["forbidden"] = [Board(10, past).rows()]
                            with self.assertRaises(ValueError):
                                verify_bundle(forged, expected=diagram)

    def test_never_play_a_reply_or_a_followup(self):
        base = puzzle()
        with patch("go_algebra.play_once", wraps=play_once) as play:
            report = self.checked(base, "PROVEN_KILL_MOVE")
        self.assertEqual(report["maximum_move_sequence_checked"], 1)
        self.assertTrue(play.called)
        for call in play.call_args_list:
            self.assertEqual(call.args[0], base)
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            report = self.checked(puzzle(defend=True), "FORCED_CAPTURE")
        self.assertEqual(report["maximum_move_sequence_checked"], 0)


if __name__ == "__main__":
    unittest.main()
