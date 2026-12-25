import copy
import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from go_algebra import Board, Diagram, find_moves, move_report
from go_formats import SGFParser, export_sgf, load_position, load_sgf, verify_bundle

ROOT = Path(__file__).parent


def example(name="sealed_three.txt", turn="X", target="A7"):
    board = Board.parse((ROOT / "examples" / name).read_text())
    return Diagram(board, board.component(board.point(target)), turn)


class ProofBundles(unittest.TestCase):
    def test_all_examples_round_trip_without_calling_solver(self):
        cases = [("sealed_three.txt", "A7"), ("invaded_four.txt", "A6"), ("invaded_eyes.txt", "A5"),
                 ("sealed_square.txt", "A7"), ("join_eyes.txt", "A7"), ("capture.txt", "C3")]
        for name, target in cases:
            for color in "XO":
                report = json.loads(json.dumps(move_report(example(name, color, target))))
                with patch("go_algebra.find_moves", side_effect=AssertionError("Verifier must not run the solver")):
                    result = verify_bundle(report)
                    self.assertTrue(result["valid"])
                    if report["status"] == "UNRESOLVED":
                        self.assertEqual(result["claims_verified"], 0)

    def test_tampered_claims_are_rejected(self):
        original = move_report(example(turn="O"))
        changes = [
            lambda b: b.update(schema="wrong"),
            lambda b: b.update(goal="live"),
            lambda b: b.update(to_play="Black"),
            lambda b: b.update(target=["G1"]),
            lambda b: b.update(moves=[]),
            lambda b: b.update(status="TARGET_ALREADY_ALIVE"),
            lambda b: b["moves"][0].update(move="B6"),
            lambda b: b["moves"][0].update(support_certificate_before_move=None),
            lambda b: b["moves"][0].update(rule=["star-nakade"]),
            lambda b: b["position"].update(ko="C6"),
            lambda b: b["position"].update(rules="suicide-allowed"),
            lambda b: b["moves"].append(copy.deepcopy(b["moves"][0])),
        ]
        for change in changes:
            report = copy.deepcopy(original)
            change(report)
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify_bundle(report)

    def test_history_is_not_dropped_from_exported_input(self):
        diagram = example()
        restricted = replace(diagram, forbidden=frozenset({diagram.board.cells}), ko=diagram.board.point("C6"))
        report = move_report(restricted)
        self.assertEqual(report["position"]["ko"], "C6")
        self.assertEqual(report["position"]["forbidden"], [diagram.board.rows()])
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertEqual(verify_bundle(report)["claims_verified"], 0)

    def test_symmetry_transports_witnesses_without_rechecking_each_move(self):
        board = Board.parse("XXXX\nX..X\nX..X\nXXXX")
        diagram = Diagram(board, board.component(0), "O")
        result = find_moves(diagram)
        self.assertEqual(len(result.moves), 4)
        self.assertEqual(result.candidates_checked, 1)
        self.assertEqual(result.symmetry_reused, 3)
        self.assertEqual(verify_bundle(move_report(diagram))["claims_verified"], 4)
        restricted = replace(diagram, ko=board.point("B3"))
        report = move_report(restricted)
        self.assertNotIn("B3", {p["move"] for p in report["moves"]})
        self.assertTrue(verify_bundle(report)["valid"])


class SGFInterchange(unittest.TestCase):
    def test_compressed_setup_matches_ascii_and_retains_player(self):
        loaded = load_position(ROOT / "examples/sealed_three.sgf")
        expected = example(turn="O")
        self.assertEqual(loaded.diagram.board, expected.board)
        self.assertEqual(loaded.diagram.to_play, "O")
        self.assertFalse(loaded.diagram.forbidden)

    def test_root_loading_does_not_read_solution_moves(self):
        loaded = load_sgf("(;FF[4]SZ[3]AB[aa]PL[W](;W[aa]))")
        self.assertEqual(loaded.diagram.board.cells, "X........")
        with self.assertRaises(ValueError):
            load_sgf("(;FF[4]SZ[3]AB[aa]PL[W](;W[aa]))", node="last")

    def test_selects_requested_variation_without_exploring_siblings(self):
        source = "(;FF[4]SZ[3];B[aa](;W[bb])(;W[cc]))"
        first = load_sgf(source, node="last")
        second = load_sgf(source, node="last", variation=(1,))
        self.assertEqual(first.diagram.board.cells, "X...O....")
        self.assertEqual(second.diagram.board.cells, "X.......O")
        self.assertTrue(first.warnings)
        self.assertEqual(len(second.diagram.forbidden), 2)

    def test_replay_handles_captures_and_passes(self):
        source = "(;FF[4]SZ[3]AB[aa]AW[cc]PL[B];B[cb];W[];B[tt])"
        loaded = load_sgf(source, node="last")
        self.assertEqual(loaded.diagram.to_play, "O")
        self.assertIsNone(loaded.diagram.ko)
        # An actual capture from a supplied setup, not generated play.
        captured = load_sgf("(;FF[4]SZ[3]AB[aa][ba][ca][ab][ac][bc][cc]AW[cb];B[bb])", node="last")
        self.assertEqual(captured.diagram.board.cells[5], ".")

    def test_replay_keeps_ko_and_blocks_illegal_recapture(self):
        source = "(;FF[4]SZ[5]AB[cb][bc][cd]AW[db][cc][ec][dd];B[dc])"
        loaded = load_sgf(source, node="last")
        self.assertEqual(loaded.diagram.ko, loaded.diagram.board.point("C3"))
        with self.assertRaisesRegex(ValueError, "ko|repeats"):
            load_sgf(source[:-1] + ";W[cc])", node="last")

    def test_handicap_and_player_override(self):
        self.assertEqual(load_sgf("(;SZ[5]HA[2]AB[aa][ee])").diagram.to_play, "O")
        self.assertEqual(load_sgf("(;SZ[5]HA[2]AB[aa][ee]PL[B])").diagram.to_play, "X")

    def test_escaped_values_and_line_continuations(self):
        root = SGFParser("(;SZ[3]C[one\\]two\\\\three\\\ncontinued])").parse()
        self.assertEqual(root.properties["C"], ["one]two\\threecontinued"])

    def test_export_round_trip_and_one_move_variations(self):
        diagram = example(turn="O")
        report = move_report(diagram)
        source = export_sgf(diagram, report)
        self.assertEqual(load_sgf(source).diagram.board, diagram.board)
        root = SGFParser(source).parse()
        self.assertEqual(len(root.children), 1)
        self.assertEqual(root.children[0].properties["W"], ["cb"])

    def test_snapshot_export_refuses_to_drop_repetition_context(self):
        diagram = example()
        for restricted in (replace(diagram, ko=diagram.board.point("C6")), replace(diagram, forbidden=frozenset({diagram.board.cells}))):
            with self.assertRaisesRegex(ValueError, "repetition"):
                export_sgf(restricted, move_report(restricted))

    def test_metadata_never_crops_board_or_changes_rules_silently(self):
        result = load_sgf("(;SZ[9]RU[Japanese]VW[aa:cc]ZZ[ignored])")
        self.assertEqual(result.diagram.board.size, 9)
        self.assertEqual(len(result.warnings), 3)

    def test_malformed_or_unsupported_records_fail_cleanly(self):
        records = [
            "", "(;SZ[3]", "(;SZ[3]C[unclosed)", "(;SZ[3]SZ[4])", "(;SZ[3])(;SZ[3])",
            "(;GM[2]SZ[3])", "(;FF[3]SZ[3])", "(;SZ[3:4])", "(;SZ[1000000])",
            "(;SZ[3]AB[dd])", "(;SZ[3]AB[aa]AW[aa])", "(;SZ[3]AB[aa:bb][aa])",
            "(;SZ[3]AB[bb:aa])", "(;SZ[3]AB[aa]B[bb])", "(;SZ[3];B[aa]W[bb])",
            "(;SZ[3];W[aa])", "(;SZ[3];B[aa];AB[cc])", "(;SZ[3];B[aa]KO[])",
            "(;SZ[3]CA[GB2312])", "(;SZ[3]PL[Q])", "(;SZ[3]AB[aa:cc])",
        ]
        for record in records:
            with self.subTest(record=record), self.assertRaises(ValueError):
                load_sgf(record, node="last")
        for node, variation in ((-1, ()), (4, ()), ("last", (3,)), (0, (0,))):
            with self.subTest(node=node, variation=variation), self.assertRaises(ValueError):
                load_sgf("(;SZ[3](;B[aa])(;B[bb]))", node=node, variation=variation)


class EndToEndCLI(unittest.TestCase):
    def test_sgf_solve_export_verify_pipeline(self):
        with tempfile.TemporaryDirectory() as directory:
            bundle, sgf = Path(directory) / "proof.json", Path(directory) / "result.sgf"
            command = [sys.executable, str(ROOT / "go_algebra.py")]
            completed = subprocess.run(command + ["solve", str(ROOT / "examples/sealed_three.sgf"), "--target", "A7",
                "--output", str(bundle), "--sgf-out", str(sgf), "--json"], capture_output=True, text=True, check=True)
            report = json.loads(completed.stdout)
            self.assertEqual(report["to_play"], "White")
            self.assertEqual(report["moves"][0]["move"], "C6")
            self.assertTrue(sgf.is_file())
            verified = subprocess.run(command + ["verify", str(bundle), "--json"], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(verified.stdout)["claims_verified"], 1)
            report["moves"][0]["move"] = "B6"
            bundle.write_text(json.dumps(report))
            invalid = subprocess.run(command + ["verify", str(bundle)], capture_output=True, text=True)
            self.assertEqual(invalid.returncode, 2)
            self.assertNotIn("Traceback", invalid.stderr)

    def test_output_cannot_overwrite_input(self):
        process = subprocess.run([sys.executable, str(ROOT / "go_algebra.py"), "solve", str(ROOT / "examples/sealed_three.txt"),
            "--target", "A7", "--output", str(ROOT / "examples/sealed_three.txt")], capture_output=True, text=True)
        self.assertEqual(process.returncode, 2)
        self.assertIn("distinct", process.stderr)


if __name__ == "__main__":
    unittest.main()
