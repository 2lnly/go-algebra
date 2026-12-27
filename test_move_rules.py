"""Behavior and counterexample tests for rules, not a reference search engine."""

import json
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path

from go_algebra import (
    Board, Certificate, Diagram, certify_life, find_moves,
    permutation, play_once, verify_move_proof,
)


ROOT = Path(__file__).parent


def problem(filename, target, turn="X"):
    board = Board.parse((ROOT / "examples" / filename).read_text())
    return Diagram(board, board.component(board.point(target)), turn)


def swap_colors(diagram):
    return Diagram(
        Board(diagram.board.size, diagram.board.cells.translate(str.maketrans("XO", "OX"))),
        diagram.target, "O" if diagram.to_play == "X" else "X",
    )


class WinningMoveRules(unittest.TestCase):
    SHAPES = (
        ("sealed_three.txt", "A7", "C6"),
        ("sealed_bent_three.txt", "A7", "B6"),
        ("sealed_t_four.txt", "A7", "C6"),
        ("sealed_cross_five.txt", "A9", "C7"),
    )

    def test_vital_points_live_or_kill_under_each_turn_and_color(self):
        for filename, target, move in self.SHAPES:
            for turn in "XO":
                base = problem(filename, target, turn)
                for diagram in (base, swap_colors(base)):
                    with self.subTest(file=filename, color=diagram.to_play, turn=turn):
                        result = find_moves(diagram)
                        goal = "live" if turn == "X" else "kill"
                        self.assertEqual(result.status, f"PROVEN_{goal.upper()}_MOVE")
                        self.assertEqual({diagram.board.coord(p.move) for p in result.moves}, {move})
                        self.assertTrue(all(verify_move_proof(diagram, p) for p in result.moves))

    def test_cut_vertex_rule_handles_longer_shapes_without_templates(self):
        board = Board.parse("XXXXXX\nX....X\nXXXXXX\n......\n......\n......")
        result = find_moves(Diagram(board, board.component(0)))
        self.assertEqual({board.coord(p.move) for p in result.moves}, {"C5", "D5"})

    def test_joining_a_live_chain_saves_a_separate_target(self):
        diagram = problem("connect_to_life.txt", "C3")
        result = find_moves(diagram)
        self.assertEqual([(diagram.board.coord(p.move), p.rule) for p in result.moves], [("C4", "connect-to-life")])
        self.assertTrue(verify_move_proof(diagram, result.moves[0]))

    def test_atari_capture_returns_the_actual_capturing_move(self):
        diagram = problem("capture.txt", "C3")
        result = find_moves(diagram)
        self.assertEqual([(diagram.board.coord(p.move), p.rule) for p in result.moves], [("D3", "last-liberty")])
        after = play_once(diagram, result.moves[0].move)
        self.assertEqual(after.cells[diagram.board.point("C3")], ".")

    def test_recommendations_transform_under_all_eight_symmetries(self):
        cases = [(f, t, turn) for f, t, _ in self.SHAPES for turn in "XO"]
        cases += [("connect_to_life.txt", "C3", "X"), ("capture.txt", "C3", "X")]
        for filename, target, turn in cases:
            diagram = problem(filename, target, turn)
            original = find_moves(diagram)
            for g in range(8):
                mapping = permutation(diagram.board.size, g)
                rotated = diagram.transformed(g)
                result = find_moves(rotated)
                self.assertEqual(result.status, original.status)
                self.assertEqual({p.move for p in result.moves}, {mapping[p.move] for p in original.moves})
                self.assertTrue(all(verify_move_proof(rotated, p) for p in result.moves))

    def test_already_alive_target_needs_no_move(self):
        for turn in "XO":
            result = find_moves(problem("two_eyes.txt", "A5", turn))
            self.assertEqual(result.status, "TARGET_ALREADY_ALIVE")
            self.assertEqual(result.moves, ())


class ConservativeGuards(unittest.TestCase):
    def test_outside_liberties_block_a_kill_claim(self):
        diagram = problem("straight_three.txt", "A5", "O")
        self.assertEqual(find_moves(diagram).status, "UNRESOLVED")
        # The same open position can nevertheless be made alive immediately.
        live = find_moves(replace(diagram, to_play="X"))
        self.assertEqual({diagram.board.coord(p.move) for p in live.moves}, {"C4"})

    def test_unproved_surrounding_opponents_block_a_kill_claim(self):
        diagram = problem("sealed_three.txt", "A7", "O")
        cells = list(diagram.board.cells)
        cells[diagram.board.point("D3")] = "O"
        unsafe = replace(diagram, board=Board(7, "".join(cells)))
        self.assertFalse(certify_life(unsafe.board, "O")[0].chains)
        self.assertEqual(find_moves(unsafe).status, "UNRESOLVED")

    def test_an_additional_eye_prevents_star_kill(self):
        cells = ["X"] * 49
        for p in (15, 16, 17, 32):
            cells[p] = "."
        board = Board.parse("\n".join("".join(cells[r:r+7]) for r in range(0, 49, 7)))
        result = find_moves(Diagram(board, board.component(0), "O"))
        self.assertEqual(result.status, "TARGET_ALREADY_ALIVE")

    def test_cut_requires_a_proof_of_the_remaining_eyes(self):
        cells = ["X"] * 81
        region = {r * 9 + c for r in range(1, 4) for c in (1, 2, 3, 5, 6, 7)} | {22}
        for p in region:
            cells[p] = "."
        board = Board(9, "".join(cells))
        diagram = Diagram(board, board.component(0))
        direct, _ = certify_life(play_once(diagram, 22), "X")
        self.assertFalse(direct.chains)
        result = find_moves(diagram)
        self.assertEqual(result.status, "PROVEN_THREE_GATE_MOVE")
        proof, = result.moves
        self.assertEqual((proof.rule, proof.move), ("three-gates", 22))
        # Losing the extra choices restores the original refusal. A cut
        # vertex alone does not establish life in the two large squares.
        blocked = list(board.cells)
        for point in proof.eyespace:
            blocked[point] = "X"
        result = find_moves(replace(diagram, forbidden=frozenset({"".join(blocked)})))
        self.assertGreater(result.candidates_checked, 0)
        self.assertEqual(result.status, "UNRESOLVED")
        self.assertTrue(result.rejected)

    def test_false_eye_diagram_does_not_get_a_kill_rule(self):
        self.assertEqual(find_moves(problem("false_eyes.txt", "C4", "O")).status, "UNRESOLVED")

    def test_wrong_vital_point_and_missing_support_fail_verification(self):
        diagram = problem("sealed_three.txt", "A7", "O")
        proof = find_moves(diagram).moves[0]
        self.assertFalse(verify_move_proof(diagram, replace(proof, move=diagram.board.point("B6"))))
        self.assertFalse(verify_move_proof(diagram, replace(proof, support=None)))
        self.assertFalse(verify_move_proof(diagram, replace(proof, support=Certificate("O", (), ()))))
        self.assertFalse(verify_move_proof(diagram, replace(proof, goal="live")))
        self.assertFalse(verify_move_proof(diagram, replace(proof, eyespace=frozenset())))

    def test_missing_life_certificate_does_not_pass(self):
        diagram = problem("sealed_three.txt", "A7")
        proof = find_moves(diagram).moves[0]
        self.assertFalse(verify_move_proof(diagram, replace(proof, life=None)))

    def test_only_potentially_conflicting_history_blocks_the_kill(self):
        diagram = problem("sealed_three.txt", "A7", "O")
        proof = find_moves(diagram).moves[0]
        unrelated = replace(diagram, forbidden=frozenset({diagram.board.cells}))
        self.assertTrue(verify_move_proof(unrelated, proof))
        invaded = problem("finish_nakade.txt", "A7", "O")
        with_history = replace(diagram, forbidden=frozenset({invaded.board.cells}))
        self.assertEqual(find_moves(with_history).status, "UNRESOLVED")
        self.assertFalse(verify_move_proof(with_history, proof))

    def test_target_is_required(self):
        with self.assertRaisesRegex(ValueError, "Select a target"):
            find_moves(Diagram(Board.parse("..\n..")))


class SingleMoveLegality(unittest.TestCase):
    def test_capture_precedes_suicide_check(self):
        board = Board.parse("XXX\nX.O\nXXX")
        diagram = Diagram(board, board.component(board.point("C2")))
        after = play_once(diagram, board.point("B2"))
        self.assertEqual(after.cells[board.point("C2")], ".")
        self.assertTrue(find_moves(diagram).moves)

    def test_suicide_and_occupied_points_are_rejected(self):
        board = Board.parse("OOO\nO.O\nOO.")
        diagram = Diagram(board)
        with self.assertRaisesRegex(ValueError, "suicide"):
            play_once(diagram, board.point("B2"))
        with self.assertRaisesRegex(ValueError, "empty"):
            play_once(diagram, board.point("A3"))

    def test_ko_blocks_the_recommended_move(self):
        diagram = problem("sealed_three.txt", "A7")
        restricted = replace(diagram, ko=diagram.board.point("C6"))
        result = find_moves(restricted)
        self.assertEqual(result.status, "UNRESOLVED")
        self.assertIn("ko", result.rejected[0])

    def test_forbidden_history_blocks_an_actual_ko_recapture(self):
        board = Board.parse(".....\n..XO.\n.XO.O\n..XO.\n.....")
        first = Diagram(board, board.component(board.point("C3")), "X")
        after = play_once(first, board.point("D3"))
        recapture = Diagram(after, after.component(board.point("D3")), "O", forbidden=frozenset({board.cells}))
        self.assertEqual(play_once(replace(recapture, forbidden=frozenset()), board.point("C3")), board)
        with self.assertRaisesRegex(ValueError, "repeats"):
            play_once(recapture, board.point("C3"))
        self.assertEqual(find_moves(recapture).status, "UNRESOLVED")

    def test_symmetry_transforms_ko_and_history_together(self):
        diagram = problem("sealed_three.txt", "A7")
        move = diagram.board.point("C6")
        after = play_once(diagram, move)
        diagram = replace(diagram, forbidden=frozenset({after.cells}))
        ko_diagram = replace(diagram, forbidden=frozenset(), ko=move)
        for g in range(8):
            rotated = diagram.transformed(g)
            self.assertEqual(rotated.canonical_key(), diagram.canonical_key())
            self.assertEqual(find_moves(rotated).status, "UNRESOLVED")
            self.assertEqual(find_moves(ko_diagram.transformed(g)).status, "UNRESOLVED")


class CommandLine(unittest.TestCase):
    def test_solve_json_contains_a_move_and_witness(self):
        process = subprocess.run(
            [sys.executable, str(ROOT / "go_algebra.py"), "solve", str(ROOT / "examples/sealed_three.txt"),
             "--target", "A7", "--turn", "white", "--json"],
            capture_output=True, text=True, check=True,
        )
        report = json.loads(process.stdout)
        self.assertEqual(report["status"], "PROVEN_KILL_MOVE")
        self.assertEqual(report["moves"][0]["move"], "C6")
        self.assertTrue(report["moves"][0]["support_certificate_before_move"]["chains"])
        self.assertEqual(report["maximum_move_sequence_checked"], 1)

    def test_solve_needs_a_target(self):
        process = subprocess.run(
            [sys.executable, str(ROOT / "go_algebra.py"), "solve", str(ROOT / "examples/sealed_three.txt")],
            capture_output=True, text=True,
        )
        self.assertEqual(process.returncode, 2)
        self.assertIn("Select a target", process.stderr)


if __name__ == "__main__":
    unittest.main()
