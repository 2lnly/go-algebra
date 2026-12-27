"""Independent checks of shared and private coverage around a single invasion."""

import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from go_algebra import Board, Diagram, move_report, permutation, target_chain
from go_dominance import paired_invasions, verify_dominance
from go_formats import export_sgf, verify_bundle
from go_web import preview


def fixture(name, turn="O"):
    path = Path(__file__).with_name("examples") / (name + ".txt")
    board = Board.parse(path.read_text())
    return Diagram(board, board.component(board.point("A1")), turn)


class PairedPrivate(unittest.TestCase):
    def test_deep_corner_cannot_use_the_old_unpaired_argument(self):
        d = fixture("deep_corner", "X")
        area, = d.board.regions("X")
        self.assertFalse(verify_dominance(d, area))
        proof = move_report(d)
        witness = proof["capture_certificate"]
        self.assertEqual(witness["rule"], "paired-private")
        self.assertEqual(witness["pairs"], {"A5": ["B5", "A4"]})
        self.assertTrue(verify_bundle(proof, d)["valid"])
        del witness["pairs"]
        witness["rule"] = "dominant-invader"
        with self.assertRaises(ValueError):
            verify_bundle(proof, d)

    def test_both_sides_of_the_invading_chain_can_need_pairs(self):
        for name, turn in (("paired_corners", "X"), ("join_corners", "O"),
                           ("private_triple", "O"), ("private_routes", "X")):
            d = fixture(name, turn)
            result = move_report(d)
            item = result["moves"][0] if turn == "O" else result["capture_certificate"]
            self.assertGreaterEqual(len(item["pairs"]), 2)
            with patch("go_dominance.covering_pairs", side_effect=AssertionError):
                self.assertTrue(verify_bundle(result, d)["valid"])
            for point, choices in item["pairs"].items():
                self.assertIn(f"Reach {point} via {' or '.join(choices)}", export_sgf(d, result))
            del item["pairs"][next(iter(item["pairs"]))]
            with self.assertRaises(ValueError):
                verify_bundle(result, d)

    def test_private_void_with_unreachable_center_is_insufficient(self):
        board = Board(9, "O"*9 + "OO.....OO"*5 + "O"*9 + "."*9 + "X"*9)
        d = Diagram(board, board.component(board.point("A1")), "X")
        area, = board.regions("X")
        self.assertFalse(verify_dominance(d, area))
        self.assertFalse(paired_invasions(d, area, None, defender_first=True))

    def test_full_range_of_chamber_sizes(self):
        for n in range(6, 26):
            end = "X" * n
            band = "X" + "O" * (n - 2) + "X"
            rows = ([end] + [band] * (n-5) +
                    ["XO." + "O" * (n-4) + "X", "X.." + "O" * (n-5) + ".X",
                     "X" + "." * (n-2) + "X", end])
            b = Board.parse("\n".join(rows))
            d = Diagram(b, b.component(0), "O")
            report = move_report(d)
            proof, = report["moves"]
            self.assertEqual((proof["rule"], proof["move"]), ("pair-private", "C3"))
            self.assertEqual(len(proof["eyespace"]), (n-2)**2)
            self.assertEqual(len(proof["pairs"]), 2)
            view = preview(d, proof)
            self.assertEqual(view["private"], ["C4"])
            self.assertEqual(set(view["shared"]), {b.coord(p) for p in target_chain(d).liberties})
            self.assertEqual(len(view["shared"]), n)
            self.assertTrue(verify_bundle(report, d)["valid"])

    def test_explicitly_reject_wrong_port_reuse_and_wrong_turn(self):
        d = fixture("private_triple")
        b = d.board
        area, = b.regions("X")
        move = b.point("D3")
        pairs = paired_invasions(d, area, None)[move]
        self.assertTrue(verify_dominance(d, area, move, pairs=pairs))
        self.assertFalse(verify_dominance(d, area, move))
        self.assertFalse(verify_dominance(d, area, move, pairs=pairs + pairs[:1]))
        reuse = pairs[:-1] + ((pairs[-1][0], pairs[0][1]),)
        self.assertFalse(verify_dominance(d, area, move, pairs=reuse))
        wrong = ((pairs[0][0], frozenset({move, b.point("A1")})),) + pairs[1:]
        self.assertFalse(verify_dominance(d, area, move, pairs=wrong))
        self.assertFalse(verify_dominance(replace(d, to_play="X"), area, move, pairs=pairs))
        self.assertFalse(verify_dominance(replace(d, ko=move), area, move, pairs=pairs))
        earlier = list("." * len(b.cells))
        earlier[b.point("D5")] = "O"
        old = replace(d, forbidden=frozenset({"".join(earlier)}))
        self.assertFalse(verify_dominance(old, area, move, pairs=pairs))
        self.assertFalse(paired_invasions(old, area, None))

    def test_no_matching_reuse_or_opponent_boards_in_verification(self):
        base = fixture("private_bridge")
        area, = base.board.regions("X")
        move = base.board.point("E4")
        with patch("go_algebra.play_once", side_effect=AssertionError):
            plans = paired_invasions(base, area, None)
            self.assertEqual(plans.keys(), {move})
            with patch("go_dominance.covering_pairs", side_effect=AssertionError):
                for g in range(8):
                    d = base.transformed(g)
                    mapping = permutation(d.board.size, g)
                    mapped = tuple((mapping[p], frozenset(mapping[q] for q in ports))
                                   for p, ports in plans[move])
                    self.assertTrue(verify_dominance(
                        d, frozenset(mapping[p] for p in area), mapping[move], pairs=mapped))
