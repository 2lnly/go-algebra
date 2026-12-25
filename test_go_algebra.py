"""Structural correctness checks; no game-tree exploration."""

import unittest
from dataclasses import replace
from pathlib import Path

from go_algebra import Board, Certificate, Diagram, analyze, certify_life, permutation, verify_certificate


EXAMPLES = Path(__file__).parent / "examples"


def example(name):
    return Board.parse((EXAMPLES / name).read_text())


class LifeCertificates(unittest.TestCase):
    def test_two_real_eyes_have_a_verified_witness(self):
        board = example("two_eyes.txt")
        certificate, _ = certify_life(board, "X")
        self.assertTrue(verify_certificate(board, certificate))
        self.assertEqual(len(certificate.chains), 1)
        self.assertEqual(
            {frozenset(board.coord(p) for p in r) for r in certificate.regions},
            {frozenset({"B4"}), frozenset({"D4"})},
        )

    def test_one_connected_eyespace_is_unresolved_not_dead(self):
        report = analyze(Diagram(example("straight_three.txt")))
        self.assertEqual([c["status"] for c in report["chains"]], ["UNRESOLVED"])

    def test_false_eyes_require_repeated_support_elimination(self):
        certificate, rounds = certify_life(example("false_eyes.txt"), "X")
        self.assertFalse(certificate.chains)
        self.assertGreater(len(rounds), 1)

    def test_separate_chains_can_support_each_other(self):
        board = Board.parse("X.\n.X")
        certificate, _ = certify_life(board, "X")
        self.assertEqual(len(certificate.chains), 2)
        self.assertTrue(verify_certificate(board, certificate))
        unsupported = replace(certificate, chains=certificate.chains[:1])
        self.assertFalse(verify_certificate(board, unsupported))

    def test_white_uses_the_same_theorem(self):
        board = Board.parse("OOO\n.O.\nOOO")
        certificate, _ = certify_life(board, "O")
        self.assertTrue(verify_certificate(board, certificate))

    def test_empty_board_has_no_certificate(self):
        board = Board.parse("...\n...\n...")
        for color in "XO":
            certificate, _ = certify_life(board, color)
            self.assertFalse(certificate.chains)
            self.assertFalse(verify_certificate(board, certificate))

    def test_corrupted_certificates_are_rejected(self):
        board = example("two_eyes.txt")
        cert, _ = certify_life(board, "X")
        corruptions = [
            replace(cert, regions=cert.regions[:1]),
            replace(cert, regions=(cert.regions[0], cert.regions[0])),
            replace(cert, regions=(frozenset(),) + cert.regions),
            replace(cert, chains=(frozenset({0}),)),
            replace(cert, color="O"),
            replace(cert, chains=cert.chains * 2),
            Certificate("X", (), ()),
        ]
        for corrupted in corruptions:
            with self.subTest(corrupted=corrupted):
                self.assertFalse(verify_certificate(board, corrupted))

    def test_mixed_boundary_is_not_a_black_eye(self):
        # The White stone connects to outside space; it is not a trapped invader.
        board = Board.parse("XXXXX\nX.X.O\nXXXX.\n.....\n.....")
        certificate, _ = certify_life(board, "X")
        self.assertFalse(certificate.chains)

    def test_proofs_transform_under_every_symmetry(self):
        board = example("two_eyes.txt")
        certificate, _ = certify_life(board, "X")
        for g in range(8):
            mapping = permutation(board.size, g)
            rotated = Diagram(board).transformed(g).board
            transformed = Certificate(
                "X",
                tuple(frozenset(mapping[p] for p in c) for c in certificate.chains),
                tuple(frozenset(mapping[p] for p in r) for r in certificate.regions),
            )
            self.assertTrue(verify_certificate(rotated, transformed))
            found, _ = certify_life(rotated, "X")
            self.assertEqual(set(found.chains), set(transformed.chains))
            self.assertEqual(set(found.regions), set(transformed.regions))


class GroupAction(unittest.TestCase):
    def test_d4_has_identity_closure_inverses_and_expected_relations(self):
        permutations = {permutation(5, g) for g in range(8)}
        self.assertEqual(len(permutations), 8)
        identity = tuple(range(25))
        compose = lambda a, b: tuple(a[b[p]] for p in range(25))
        self.assertEqual(permutation(5, 0), identity)
        for a in permutations:
            self.assertTrue(any(compose(a, b) == identity for b in permutations))
            for b in permutations:
                self.assertIn(compose(a, b), permutations)
        r, s = permutation(5, 1), permutation(5, 4)
        self.assertEqual(compose(compose(r, r), compose(r, r)), identity)
        self.assertEqual(compose(s, s), identity)
        self.assertEqual(compose(s, compose(r, s)), permutation(5, 3))

    def test_canonical_form_is_invariant_and_target_aware(self):
        board = Board.parse("X.X\n.X.\nX.X")
        corner = Diagram(board, board.component(board.point("A3")))
        center = Diagram(board, board.component(board.point("B2")))
        self.assertNotEqual(corner.canonical_key(), center.canonical_key())
        for g in range(8):
            self.assertEqual(corner.canonical_key(), corner.transformed(g).canonical_key())
        self.assertNotEqual(corner.canonical_key(), replace(corner, to_play="O").canonical_key())

    def test_orbit_stabilizer_including_marked_target(self):
        board = Board.parse("X.X\n.X.\nX.X")
        diagrams = [
            Diagram(board),
            Diagram(board, board.component(0)),
            Diagram(example("two_eyes.txt")),
        ]
        for diagram in diagrams:
            report = diagram.symmetry_report()
            self.assertEqual(report["distinct_orientations"] * report["stabilizer_size"], 8)
        self.assertEqual(diagrams[0].symmetry_report()["stabilizer_size"], 8)
        self.assertEqual(diagrams[1].symmetry_report()["stabilizer_size"], 2)


class InputValidation(unittest.TestCase):
    def test_invalid_setups_are_rejected(self):
        for text in ("", "XX", "XX\nXX", "Z.\n..", "...\n.."):
            with self.subTest(text=text), self.assertRaises(ValueError):
                Board.parse(text)

    def test_go_coordinate_round_trip(self):
        board = Board(19, "." * 361)
        for point in range(361):
            self.assertEqual(board.point(board.coord(point)), point)
        self.assertEqual(board.coord(8), "J19")
        for coordinate in ("I3", "A0", "T20", "", "Z2", "AB2"):
            with self.subTest(coordinate=coordinate), self.assertRaises(ValueError):
                board.point(coordinate)

    def test_target_must_be_a_whole_chain_of_stones(self):
        board = example("two_eyes.txt")
        for target in (frozenset({0}), frozenset({6}), frozenset({-1})):
            with self.subTest(target=target), self.assertRaises(ValueError):
                Diagram(board, target)


if __name__ == "__main__":
    unittest.main()
