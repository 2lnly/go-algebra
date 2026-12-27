"""Static bounds for advancing walls without a pass-life certificate."""

import unittest
from dataclasses import replace
from unittest.mock import patch

import go_pairing
import go_partial_pairing
from go_algebra import Board, Diagram, certify_life, find_moves, move_report, permutation, play_once
from go_formats import verify_bundle
from go_sweep_race import race_sweep, race_zone


CORRIDOR = """
    .........
    .........
    OOOOOOOOO
    ....X....
    OOOOOOOOO
    .........
    .........
    .........
    .........
"""

GATE = """
    ...........
    .OOOOOOOOO.
    .O.XXOXX.O.
    .O.X...X.O.
    .O.XXXXX.O.
    .O.......O.
    .OOOOOOOOO.
    ...........
    ...........
    ...........
    ...........
"""

PAIR = """
    ...........
    .OOOOOOOOO.
    .OOOO..OOO.
    .O.......O.
    .OX......O.
    .OOOOOOOOO.
    ...........
    ...........
    ...........
    ...........
    ...........
"""


def puzzle(rows, target):
    board = Board.parse(rows)
    return Diagram(board, board.component(board.point(target)), "O")


def matched_race(stones):
    """Extending the marked chain blocks routes to the five interior points."""
    target_row = ".O" + "X" * stones + "." * (7 - stones) + "O."
    rows = ["...........", ".OOOOOOOOO.", ".O.......O.", ".O.......O.",
            target_row, ".OOOOOOOOO."] + ["..........."] * 5
    return puzzle("\n".join(rows), "C7")


class RaceZone(unittest.TestCase):
    def test_twenty_point_full_match_and_seventeen_point_partial_match(self):
        for stones, matching, omitted in (
            (1, go_pairing, set()),
            (4, go_partial_pairing, {"E8", "F8"}),
        ):
            with self.subTest(stones=stones), patch("go_algebra.play_once", side_effect=AssertionError):
                d = matched_race(stones)
                board = d.board
                zone = race_zone(d)
                self.assertIsNotNone(zone)
                self.assertFalse(certify_life(board, "O")[0].chains)
                self.assertEqual(len(zone.area), 21 - stones)
                self.assertEqual({board.coord(p) for p in zone.inside}, {"D8", "E8", "F8", "G8", "H8"})
                self.assertFalse(race_sweep(d)[1])
                self.assertEqual(matching.pair_candidates(board, zone.inside, zone.ports), zone.ports)
                for opening in zone.ports:
                    pairs = matching.assign(board, zone, opening)
                    self.assertTrue(matching.verify_pairs(board, zone, opening, pairs))

                defense = replace(d, to_play="X")
                self.assertEqual(race_zone(defense, defender_first=True), zone)
                self.assertFalse(race_sweep(defense, defender_first=True)[1])
                pairs = matching.assign(board, zone, None)
                self.assertTrue(matching.verify_pairs(board, zone, None, pairs))
                residual = zone.inside - {p for p, _ in pairs}
                self.assertEqual({board.coord(p) for p in residual}, omitted)

    def test_one_blocked_route_changes_which_proof_is_needed(self):
        d = matched_race(3)
        zone = race_zone(d)
        full = go_pairing.pair_candidates(d.board, zone.inside, zone.ports)
        partial = go_partial_pairing.pair_candidates(d.board, zone.inside, zone.ports)
        self.assertEqual(full, {d.board.point("E9")})
        self.assertEqual(partial, zone.ports - full)
        self.assertFalse(go_pairing.assign(d.board, zone, None))
        self.assertTrue(go_partial_pairing.assign(d.board, zone, None))

    def test_sixteen_point_race_requires_an_opening_before_pairing(self):
        d = matched_race(5)
        expected = {d.board.point(p) for p in ("E9", "G9")}
        for symmetry in range(8):
            rotated = d.transformed(symmetry)
            board = rotated.board
            zone = race_zone(rotated)
            self.assertEqual(len(zone.area), 16)
            self.assertFalse(race_sweep(rotated)[1])
            self.assertFalse(go_pairing.pair_candidates(board, zone.inside, zone.ports))
            points = go_partial_pairing.pair_candidates(board, zone.inside, zone.ports)
            self.assertEqual(points, {permutation(board.size, symmetry)[p] for p in expected})
            # The same wall can survive with the defender first, but neither
            # matching can cover the interior without the attacker's opening.
            self.assertEqual(race_zone(replace(rotated, to_play="X"), True), zone)
            self.assertFalse(go_pairing.assign(board, zone, None))
            self.assertFalse(go_partial_pairing.assign(board, zone, None))

    def test_ko_is_checked_after_the_zone_but_history_applies_to_all_of_it(self):
        d = matched_race(5)
        zone = race_zone(d)
        ko = d.board.point("E9")
        self.assertIn(ko, zone.ports)
        self.assertEqual(race_zone(replace(d, ko=ko)), zone)
        cells = list(d.board.cells)
        cells[d.board.point("F8")] = "O"
        for turn in "XO":
            past = replace(d, to_play=turn, forbidden=frozenset({"".join(cells)}))
            self.assertIsNone(race_zone(past, defender_first=turn == "X"))

    def test_an_outer_wall_without_ports_is_not_a_sweep_zone(self):
        d = puzzle("""
            .......
            .OOOOO.
            .OXXXO.
            .OX.XO.
            .OXXXO.
            .OOOOO.
            .......
        """, "C5")
        self.assertIsNone(race_zone(d))
        self.assertEqual(race_sweep(d), (frozenset({d.board.point("D4")}), frozenset()))


class SweepRace(unittest.TestCase):
    def test_solver_only_checks_openings_and_rejects_altered_witnesses(self):
        d = puzzle(GATE, "D9")
        with patch("go_algebra.play_once", wraps=play_once) as plays:
            report = move_report(d)
            self.assertTrue(verify_bundle(report, d)["valid"])
            self.assertEqual({args[0][0] for args in plays.call_args_list}, {d})
        proof, = report["moves"]
        self.assertEqual((proof["move"], proof["rule"]), ("F8", "sweep-race"))
        self.assertIn("15 turns", proof["reason"])
        proof["eyespace"].pop()
        with self.assertRaises(ValueError):
            verify_bundle(report, d)

    def test_defense_budget_and_independent_verification(self):
        d = replace(puzzle(CORRIDOR, "E6"), to_play="X")
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            report = move_report(d)
            self.assertTrue(verify_bundle(report, d)["valid"])
        cert = report["capture_certificate"]
        self.assertEqual(cert["rule"], "swept-race")
        self.assertIn("8 turns", report["capture_reason"])
        cert["area"].pop()
        with self.assertRaises(ValueError):
            verify_bundle(report, d)
        rows = d.board.rows()
        rows[1] = "X........"
        tie = replace(d, board=Board.parse("\n".join(rows)))
        self.assertEqual(find_moves(tie).status, "UNRESOLVED")
        self.assertEqual(find_moves(replace(tie, to_play="O")).status, "PROVEN_KILL_MOVE")

    def test_two_weak_chains_can_sweep_eight_shared_points_without_play(self):
        d = puzzle(CORRIDOR, "E6")
        self.assertFalse(certify_life(d.board, "O")[0].chains)
        expected = frozenset(d.board.point(p) for p in "A6 B6 C6 D6 F6 G6 H6 J6".split())
        with patch("go_algebra.play_once", side_effect=AssertionError("Unexpected move")):
            self.assertEqual(race_sweep(d), (expected, expected))
            self.assertEqual(race_sweep(replace(d, to_play="X"), True), (expected, expected))

    def test_each_chain_needs_strictly_more_than_the_outside_budget(self):
        base = puzzle(CORRIDOR, "E6")
        for outside in (9, 8, 7):
            for row in (1, 5):
                # Restrict just one wall. The other still has all nine liberties.
                rows = base.board.rows()
                rows[row] = "X" * (9 - outside) + "." * outside
                for defender_first in (True, False):
                    d = replace(base, board=Board.parse("\n".join(rows)),
                                to_play="X" if defender_first else "O")
                    with self.subTest(row=row, outside=outside, defender_first=defender_first):
                        area, moves = race_sweep(d, defender_first)
                        self.assertEqual(len(area), 8)
                        self.assertEqual(race_zone(d, defender_first) is not None,
                                         outside > (8 if defender_first else 7))
                        self.assertEqual(moves, area if outside > (8 if defender_first else 7)
                                         else frozenset())

    def test_even_a_chain_without_shared_points_has_to_survive(self):
        weak = puzzle("""
            ..O.....O..
            ..O.....O..
            ..O.....O..
            ..OO...OO..
            OOOXOOOXOOO
            ...XXXXX...
            OOOOOOOOOOO
            ...........
            ...........
            ...........
            ...........
        """, "E6")
        area, moves = race_sweep(weak)
        self.assertEqual(len(area), 6)
        self.assertFalse(moves)
        self.assertIsNone(race_zone(weak))
        # The middle wall touches only the target. Extending its back restores the proof.
        cells = list(weak.board.cells)
        for point in ("F8", "F9", "F10", "F11"):
            cells[weak.board.point(point)] = "O"
        strong = replace(weak, board=Board(11, "".join(cells)))
        self.assertEqual(race_sweep(strong), (area, area))

    def test_gate_can_be_closed_only_by_the_attacker_moving_first(self):
        base = puzzle(GATE, "D9")
        gate = base.board.point("F8")
        for swap in (False, True):
            flip = str.maketrans("XO", "OX" if swap else "XO")
            board = Board(11, base.board.cells.translate(flip))
            for g in range(8):
                d = Diagram(board, base.target, "O".translate(flip)).transformed(g)
                with self.subTest(swap=swap, symmetry=g):
                    area, moves = race_sweep(d)
                    self.assertEqual(len(area), 16)
                    self.assertEqual(moves, {permutation(11, g)[gate]})
                    defense = replace(d, to_play="X".translate(flip))
                    self.assertEqual(race_sweep(defense, True), (area, frozenset()))

    def test_adjacent_interior_pair_beyond_initial_liberties(self):
        d = puzzle(PAIR, "C7")
        interior = {d.board.point(p) for p in ("F8", "G8")}
        self.assertFalse(interior & d.board.boundary(d.target))
        area, moves = race_sweep(d)
        self.assertEqual(len(area), 15)
        self.assertEqual(moves, area - interior)
        self.assertEqual(race_sweep(replace(d, to_play="X"), True), (area, moves))

    def test_history_uses_the_attacker_color_even_when_defending(self):
        base = puzzle(PAIR, "C7")
        for point in ("J7", "F8"):
            for previous in "XO":
                cells = list(base.board.cells)
                cells[base.board.point(point)] = previous
                for turn in "XO":
                    d = replace(base, to_play=turn, forbidden=frozenset({"".join(cells)}))
                    with self.subTest(point=point, previous=previous, turn=turn):
                        area, moves = race_sweep(d, defender_first=turn == "X")
                        self.assertEqual(len(area), 15)
                        self.assertEqual(bool(moves), previous != "O")

    def test_ko_applies_only_to_the_side_currently_moving(self):
        base = puzzle(CORRIDOR, "E6")
        ko = base.board.point("A6")
        area, moves = race_sweep(replace(base, ko=ko))
        self.assertEqual(moves, area - {ko})
        self.assertEqual(race_sweep(replace(base, to_play="X", ko=ko), True), (area, area))
        gate = puzzle(GATE, "D9")
        self.assertFalse(race_sweep(replace(gate, ko=gate.board.point("F8")))[1])

    def test_reject_another_defending_chain_wrong_turn_or_missing_target(self):
        other = puzzle(CORRIDOR.replace("....X....", "X...X...."), "E6")
        self.assertFalse(race_sweep(other)[1])
        self.assertIsNone(race_zone(other))
        base = puzzle(CORRIDOR, "E6")
        self.assertFalse(race_sweep(base, True)[1])
        self.assertIsNone(race_zone(base, True))
        self.assertFalse(race_sweep(replace(base, to_play="X"))[1])
        self.assertIsNone(race_zone(replace(base, to_play="X")))
        self.assertEqual(race_sweep(Diagram(base.board)), (frozenset(), frozenset()))
        self.assertIsNone(race_zone(Diagram(base.board)))


if __name__ == "__main__":
    unittest.main()
