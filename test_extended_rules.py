import random
import unittest
from dataclasses import replace
from pathlib import Path

from go_algebra import (
    Board, Diagram, MoveProof, certify_life, find_moves, permutation,
    play_once, verify_certificate, verify_move_proof,
)

EXAMPLES = Path(__file__).parent / "examples"


def puzzle(filename, target, turn="X"):
    board = Board.parse((EXAMPLES / filename).read_text())
    return Diagram(board, board.component(board.point(target)), turn)


class ExtendedRules(unittest.TestCase):
    CASES = (
        ("invaded_four.txt", "A6", "X", {"D5"}),
        ("join_eyes.txt", "A7", "X", {"D7", "D6", "D5"}),
        ("sealed_two.txt", "A7", "O", {"B6", "C6"}),
        ("sealed_square.txt", "A7", "O", {"B6", "C6", "B5", "C5"}),
        ("finish_nakade.txt", "A7", "O", {"B6", "D6"}),
    )

    def test_new_moves_in_all_orientations_and_colors(self):
        for filename, target, turn, moves in self.CASES:
            original = puzzle(filename, target, turn)
            points = {original.board.point(p) for p in moves}
            for swapped in (False, True):
                diagram = original
                if swapped:
                    diagram = replace(diagram,
                        board=Board(diagram.board.size, diagram.board.cells.translate(str.maketrans("XO", "OX"))),
                        to_play="X" if turn == "O" else "O")
                for g in range(8):
                    rotated = diagram.transformed(g)
                    expected = {permutation(diagram.board.size, g)[p] for p in points}
                    with self.subTest(filename=filename, swapped=swapped, symmetry=g):
                        result = find_moves(rotated)
                        self.assertEqual({p.move for p in result.moves}, expected)
                        self.assertEqual(len(result.moves), len(expected))
                        self.assertTrue(all(verify_move_proof(rotated, p) for p in result.moves))

    def test_trapped_invader_does_not_destroy_pass_life(self):
        diagram = puzzle("invaded_eyes.txt", "A5")
        certificate, _ = certify_life(diagram.board, "X")
        self.assertTrue(verify_certificate(diagram.board, certificate))
        self.assertTrue(any(diagram.board.cells[p] == "O" for r in certificate.regions for p in r))
        self.assertEqual(find_moves(diagram).status, "TARGET_ALREADY_ALIVE")

    def test_capture_to_live_has_a_direct_witness(self):
        board = Board.parse("XXXXXX\nXO...X\nXXXXXX\n......\n......\n......")
        diagram = Diagram(board, board.component(0))
        move = board.point("C5")
        after = play_once(diagram, move)
        self.assertEqual(after.cells[board.point("B5")], ".")
        life, _ = certify_life(after, "X")
        proof = MoveProof("capture-to-live", move, "live", life=life)
        self.assertTrue(verify_move_proof(diagram, proof))
        self.assertFalse(verify_move_proof(diagram, replace(proof, move=board.point("E5"))))

    def test_connecting_two_unproved_groups_combines_eyes(self):
        diagram = puzzle("join_eyes.txt", "A7")
        self.assertFalse(certify_life(diagram.board, "X")[0].chains)
        proof = next(p for p in find_moves(diagram).moves if diagram.board.coord(p.move) == "D7")
        self.assertEqual(proof.rule, "join-chains")

    def test_new_kill_rules_refuse_open_or_unsupported_walls(self):
        for filename in ("sealed_two.txt", "sealed_square.txt", "finish_nakade.txt"):
            diagram = puzzle(filename, "A7", "O")
            # A hole in the target wall supplies an outside liberty.
            cells = list(diagram.board.cells)
            hole = {"sealed_two.txt": "B5", "sealed_square.txt": "B4", "finish_nakade.txt": "E6"}[filename]
            cells[diagram.board.point(hole)] = "."
            board = Board(7, "".join(cells))
            open_diagram = Diagram(board, board.component(0), "O")
            # An opening onto a living wall with just two internal points
            # can now be closed. A larger or already invaded one cannot.
            if filename == "sealed_two.txt":
                self.assertEqual({(p.rule, board.coord(p.move)) for p in find_moves(open_diagram).moves},
                                 {("shared-liberties", "B5")})
            else:
                self.assertEqual(find_moves(open_diagram).status, "UNRESOLVED")
            # A second opening may cut through the attacker's own eye.
            beyond = {"sealed_two.txt": "B4", "sealed_square.txt": "B3", "finish_nakade.txt": "F6"}
            cells[diagram.board.point(beyond[filename])] = "."
            board = Board(7, "".join(cells))
            deeper = Diagram(board, board.component(0), "O")
            if filename == "sealed_two.txt":
                # Reclosing B4 restores White's protected B3 and D3.
                proof, = find_moves(deeper).moves
                self.assertEqual((proof.rule, board.coord(proof.move)), ("anchor-wall", "B4"))
                self.assertTrue(verify_move_proof(deeper, proof))
                self.assertEqual(find_moves(replace(deeper, ko=proof.move)).status, "UNRESOLVED")
            else:
                self.assertEqual(find_moves(deeper).status, "UNRESOLVED")
            for proof in find_moves(diagram).moves:
                self.assertFalse(verify_move_proof(diagram, replace(proof, support=None)))

    def test_star_continuation_never_claims_live(self):
        result = find_moves(puzzle("finish_nakade.txt", "A7", "X"))
        self.assertEqual(result.status, "FORCED_CAPTURE")
        self.assertFalse(result.moves)
        self.assertEqual(result.capture.rule, "occupied-hub")

    def test_api_rejects_illegal_setups_and_invalid_point_types(self):
        with self.assertRaises(ValueError):
            Diagram(Board(2, "XXXX"))
        with self.assertRaises(ValueError):
            Board(True, ".")
        board = Board(2, "....")
        for point in (-1, 4, True, "A1"):
            with self.subTest(point=point), self.assertRaises(ValueError):
                board.coord(point)

    def test_static_random_boards_preserve_certificates_under_symmetry(self):
        # Independently generated diagrams, not game trees or training data.
        randomizer = random.Random(713)
        checked = 0
        for _ in range(200):
            board = Board(4, "".join(randomizer.choices(".XO", weights=(4, 3, 3), k=16)))
            try:
                board.validate()
            except ValueError:
                continue
            checked += 1
            for color in "XO":
                certificate, _ = certify_life(board, color)
                if certificate.chains:
                    self.assertTrue(verify_certificate(board, certificate))
                for g in (1, 4):
                    mapping = permutation(4, g)
                    rotated = Diagram(board).transformed(g).board
                    transformed, _ = certify_life(rotated, color)
                    self.assertEqual(set(transformed.chains), {frozenset(mapping[p] for p in c) for c in certificate.chains})
        self.assertGreater(checked, 50)


if __name__ == "__main__":
    unittest.main()
