import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from go_algebra import Board, Diagram, certify_life, find_moves, move_report, verify_move_proof
from go_formats import verify_bundle

ROOT = Path(__file__).parent


def attack(name):
    board = Board.parse((ROOT / "examples" / f"{name}.txt").read_text())
    return Diagram(board, board.component(0), "O")


class Chambers(unittest.TestCase):
    def test_chamber_proofs_both_colors(self):
        for name in ("bulky_five", "rabbity_six", "shared_wall", "close_the_gap", "invaded_square", "short_race"):
            diagram = attack(name)
            inverse = Board(7, diagram.board.cells.translate(str.maketrans("XO", "OX")))
            for d in (diagram, replace(diagram, board=inverse, to_play="X")):
                with self.subTest(name=name, side=d.to_play):
                    report = move_report(d)
                    self.assertEqual(report["status"], "PROVEN_KILL_MOVE")
                    self.assertGreater(verify_bundle(report, expected=d)["claims_verified"], 0)

    def test_race_requires_strict_surplus(self):
        # A single connected wall with exactly two or three outside liberties.
        for row, status in (("..OOOOO", "UNRESOLVED"), ("...OOOO", "PROVEN_KILL_MOVE")):
            board = Board.parse("\n".join(["XXXXXOO", "X...XOO", "XXXXXOO", "OOOOOOO", row, "OOOOOOO", "OOOOOOO"]))
            self.assertFalse(certify_life(board, "O")[0].chains)
            d = Diagram(board, board.component(0), "O")
            self.assertEqual(find_moves(d).status, status)

    def test_wall_cannot_use_its_own_shared_liberties_as_an_eye(self):
        board = Board.parse(".OOOO\nOOOOO\nO.X.O\nOO.OO\nOOOOO")
        d = Diagram(board, board.component(board.point("C3")), "O")
        self.assertTrue(certify_life(board, "O")[0].chains)
        # Only A5 is private. This supports the one-eye race but cannot
        # establish an independent living wall without the shared space.
        result = find_moves(d)
        self.assertEqual(result.status, "PROVEN_KILL_MOVE")
        self.assertEqual({m.rule for m in result.moves}, {"private-eye"})
        self.assertTrue(all(m.support is None for m in result.moves))
        filled = replace(d, board=Board(5, "O" + board.cells[1:]))
        self.assertEqual(find_moves(filled).status, "UNRESOLVED")

    def test_separate_inside_eyes_are_not_a_small_chamber(self):
        board = Board.parse("XXXXXOO\nX.X.XOO\nXXXXXOO\n.....OO\nOOOOOOO\nO.O.OOO\nOOOOOOO")
        self.assertEqual(find_moves(Diagram(board, board.component(0), "O")).status, "TARGET_ALREADY_ALIVE")

    def test_square_does_not_suggest_disconnected_invader(self):
        d = attack("invaded_square")
        proof = find_moves(d).moves[0]
        self.assertFalse(verify_move_proof(d, replace(proof, move=d.board.point("C5"))))

    def test_bulky_requires_the_right_hub_and_a_closed_wall(self):
        d = attack("bulky_five")
        proof = find_moves(d).moves[0]
        self.assertFalse(verify_move_proof(d, replace(proof, move=d.board.point("B6"))))
        cells = list(d.board.cells)
        cells[d.board.point("C4")] = "."
        board = Board(7, "".join(cells))
        self.assertEqual(find_moves(Diagram(board, board.component(0), "O")).status, "UNRESOLVED")

    def test_previous_invasion_blocks_future_repetition_even_if_first_move_is_legal(self):
        d = attack("short_race")
        proof = find_moves(d).moves[0]
        for point, valid in [("A1", True), ("B6", False)]:
            past = list(d.board.cells)
            past[d.board.point(point)] = "O"
            restricted = replace(d, forbidden=frozenset({"".join(past)}))
            self.assertEqual(verify_move_proof(restricted, proof), valid)


class PuzzleCLI(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "go_algebra.py"), *args],
                              cwd=ROOT, capture_output=True, text=True)

    def test_verify_against_marked_setup(self):
        with tempfile.TemporaryDirectory() as directory:
            proof = Path(directory) / "proof.json"
            puzzle = ["examples/marked_setup.sgf", "--node", "setup", "--target", "marked"]
            generated = self.cli("solve", *puzzle, "--output", proof)
            self.assertEqual(generated.returncode, 0, generated.stderr)
            self.assertIn("Play C6", generated.stdout)
            verified = self.cli("verify", proof, "--against", *puzzle, "--json")
            self.assertTrue(json.loads(verified.stdout)["matched_input"])
            wrong = self.cli("verify", proof, "--against", *puzzle, "--turn", "black")
            self.assertEqual(wrong.returncode, 2)
            self.assertIn("does not match", wrong.stderr)

    def test_history_input_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / "past.txt"
            history.write_text(".......\n" * 7)
            alias = Path(directory) / "alias.txt"
            alias.hardlink_to(history)
            result = self.cli("solve", "examples/sealed_three.txt", "--target", "A7",
                              "--history", history, "--output", alias)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(history.read_text(), ".......\n" * 7)

    def test_ambiguous_or_missing_triangle_does_not_guess(self):
        result = self.cli("solve", "examples/sealed_three.sgf", "--target", "marked")
        self.assertEqual(result.returncode, 2)
        self.assertIn("triangle", result.stderr)
