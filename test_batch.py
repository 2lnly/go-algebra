"""Puzzle folder import, proof transport, and independent verification."""

import json
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from go_algebra import Board, Diagram, Recommendation, find_moves, permutation
from go_batch import _canonical, run_batch, verify_batch
from go_formats import export_sgf, load_position, verify_bundle


EXAMPLES = Path(__file__).with_name("examples")


def example(name, target, turn="X"):
    board = Board.parse((EXAMPLES / (name + ".txt")).read_text(encoding="utf-8"))
    return Diagram(board, board.component(board.point(target)), turn)


def opposite(diagram):
    flip = str.maketrans("OX", "XO")
    return replace(
        diagram,
        board=Board(diagram.board.size, diagram.board.cells.translate(flip)),
        to_play=diagram.to_play.translate(flip),
        forbidden=frozenset(cells.translate(flip) for cells in diagram.forbidden),
    )


class BatchTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def save(self, name, diagram):
        text = export_sgf(diagram, {"status": "Puzzle", "moves": []})
        (self.folder / name).write_text(text, encoding="utf-8")

    def test_all_sixteen_images_solved_once_and_verified_in_original_frames(self):
        fixture = EXAMPLES / "marked_setup.sgf"
        loaded = load_position(fixture, node="setup")
        original = replace(loaded.diagram, target=loaded.suggested_target)
        self.assertEqual(len({original.transformed(g) for g in range(8)}), 8)
        expected = {}
        for number in range(16):
            symmetry = number % 8
            diagram = (original if number < 8 else opposite(original)).transformed(symmetry)
            name = f"{number:02d}.SgF"
            if number == 0:
                # The first file has multiple setup nodes and two recorded solutions.
                (self.folder / name).write_bytes(fixture.read_bytes())
            else:
                self.save(name, diagram)
            mapped = permutation(7, symmetry)[original.board.point("C6")]
            expected[name] = (diagram, diagram.board.coord(mapped))

        with patch("go_algebra.find_moves", wraps=find_moves) as solve, \
             patch("go_batch.verify_bundle", wraps=verify_bundle) as verify:
            report = run_batch(self.folder)
            solve.assert_called_once_with(original)
            self.assertEqual(verify.call_count, 16)
            self.assertEqual([c.kwargs["expected"] for c in verify.call_args_list],
                             [d for d, _ in expected.values()])
        self.assertEqual(report["summary"], dict(files=16, errors=0, solved=16,
                                                 unresolved=0, unique_positions=1, reused=15))
        self.assertEqual([item["file"] for item in report["results"]], list(expected))
        for index, item in enumerate(json.loads(json.dumps(report))["results"]):
            diagram, coordinate = expected[item["file"]]
            if index:
                self.assertEqual(item["reused_from"], "00.SgF")
            else:
                self.assertNotIn("reused_from", item)
            proof = item["proof"]
            self.assertEqual(verify_bundle(proof, expected=diagram)["claims_verified"], 1)
            move, = proof["moves"]
            self.assertEqual(move["move"], coordinate)
            self.assertEqual(move["support_certificate_before_move"]["color"], diagram.to_play)

    def test_target_and_turn_are_part_of_the_key(self):
        base = example("connect_to_life", "C3")
        alive = replace(base, target=base.board.component(base.board.point("A7")))
        attack = replace(base, to_play="O")
        copy = opposite(base).transformed(5)
        for name, diagram in zip("abcd", (base, alive, attack, copy)):
            self.save(name + ".sgf", diagram)
        report = run_batch(self.folder)
        self.assertEqual(report["summary"], dict(files=4, errors=0, solved=3,
                                                 unresolved=1, unique_positions=3, reused=1))
        a, b, c, d = report["results"]
        self.assertEqual(b["proof"]["status"], "TARGET_ALREADY_ALIVE")
        self.assertEqual(c["proof"]["goal"], "kill")
        self.assertEqual(d["reused_from"], a["file"])
        self.assertTrue(verify_bundle(d["proof"], expected=copy)["valid"])
        move, = d["proof"]["moves"]
        for name in ("life_certificate_after_move", "support_certificate_before_move"):
            self.assertEqual(move[name]["color"], "O")

    def test_miai_bridges_and_support_map_together(self):
        board = Board.parse("XXXXX..\nX.X.X..\nXXXXX..\n.......\n.....X.\n.......\n.......")
        base = Diagram(board, board.component(board.point("F3")))
        mapped = opposite(base).transformed(1)
        self.save("a.sgf", base)
        self.save("b.sgf", mapped)
        report = run_batch(self.folder)
        self.assertEqual(report["summary"]["solved"], 2)
        self.assertEqual(report["summary"]["reused"], 1)
        proof = report["results"][1]["proof"]
        self.assertEqual(proof["status"], "PROVEN_MIAI_MOVE")
        self.assertTrue(verify_bundle(proof, expected=mapped)["valid"])
        move, = proof["moves"]
        self.assertEqual(move["support_certificate_before_move"]["color"], "O")
        self.assertEqual(set(move["eyespace"]), {
            board.coord(permutation(7, 1)[board.point(p)]) for p in ("E4", "F5")
        })

    def test_no_stale_rejections_or_sgf_warnings(self):
        base = example("join_eyes", "A5")
        self.save("a.sgf", base)
        self.save("b.sgf", opposite(base).transformed(7))
        file = self.folder / "a.sgf"
        text = file.read_text(encoding="utf-8").replace("(;", "(;RU[Japanese]")
        file.write_text(text, encoding="utf-8")
        a, b = run_batch(self.folder)["results"]
        self.assertTrue(a["proof"]["input_warnings"])
        self.assertTrue(a["proof"]["rejected_candidates"])
        self.assertEqual(b["proof"]["input_warnings"], [])
        self.assertEqual(b["proof"]["rejected_candidates"], [])
        self.assertTrue(b["proof"]["notes"])
        self.assertEqual(len(b["proof"]["moves"]), len(a["proof"]["moves"]))

    def test_errors_are_local_and_unresolved_cache_does_not_cross_batches(self):
        base = example("straight_three", "A5", "O")
        self.save("Zulu.SGF", base)
        self.save("echo.sgf", opposite(base))
        (self.folder / "bad.sgf").write_text("(;", encoding="utf-8")
        (self.folder / "absent.sgf").write_text("(;SZ[3]AB[aa])", encoding="utf-8")
        (self.folder / "two.sgf").write_text("(;SZ[3]AB[aa][cc]TR[aa][cc])", encoding="utf-8")
        (self.folder / "bytes.sgf").write_bytes(b"\xff")
        (self.folder / "ignore.txt").touch()
        (self.folder / "folder.sgf").mkdir()
        self.save("folder.sgf/nested.sgf", base)
        with patch("go_algebra.find_moves", wraps=find_moves) as solve:
            report = run_batch(self.folder)
            self.assertEqual(report, run_batch(self.folder))
            self.assertEqual(solve.call_count, 2)
        self.assertEqual(report["summary"], dict(files=6, errors=4, solved=0,
                                                 unresolved=2, unique_positions=1, reused=1))
        names = [item["file"] for item in report["results"]]
        self.assertEqual(names, sorted(names, key=str.casefold))
        for item in report["results"]:
            if item["file"] in ("echo.sgf", "Zulu.SGF"):
                self.assertEqual(item["proof"]["status"], "UNRESOLVED")
            else:
                self.assertTrue(item["error"])
                self.assertNotIn("proof", item)

    def test_rejected_bundle_never_enters_cache(self):
        base = example("two_eyes", "A5")
        for name in "abc":
            self.save(name + ".sgf", base)
        bad = Recommendation("PROVEN_LIVE_MOVE", "live", ())
        with patch("go_algebra.find_moves", side_effect=[bad, find_moves(base)]):
            report = run_batch(self.folder)
        a, b, c = report["results"]
        self.assertTrue(a["error"])
        self.assertNotIn("proof", a)
        self.assertNotIn("reused_from", b)
        self.assertEqual(c["reused_from"], b["file"])
        self.assertEqual(report["summary"]["solved"], 2)

    def test_ko_and_history_transform_with_the_board(self):
        d = example("connect_to_life", "C3")
        history = frozenset({"." * 49, "XO" + "." * 47})
        d = replace(d, ko=d.board.point("F4"), forbidden=history)
        key, _ = _canonical(d)
        for g in range(8):
            self.assertEqual(_canonical(opposite(d.transformed(g)))[0], key)
        for changed in (replace(d, ko=None), replace(d, ko=d.board.point("F5")),
                        replace(d, forbidden=frozenset()), replace(opposite(d), forbidden=history)):
            self.assertNotEqual(_canonical(changed)[0], key)

    def test_empty_and_missing_directories(self):
        report = run_batch(self.folder)
        self.assertEqual(report["results"], [])
        self.assertFalse(any(report["summary"].values()))
        with self.assertRaises(ValueError):
            run_batch(self.folder / "missing")

    def test_bundle_verification_binds_every_file_without_solving(self):
        first = example("sealed_three", "A7", "O")
        self.save("a.sgf", first)
        self.save("b.sgf", opposite(first).transformed(2))
        report = run_batch(self.folder)
        with patch("go_algebra.find_moves", side_effect=AssertionError):
            verdict = verify_batch(report, self.folder)
        self.assertEqual(verdict["claims_verified"], 2)
        for field, value in (("results", report["results"][:1]), ("summary", {}),
                             ("results", report["results"][::-1])):
            with self.assertRaises(ValueError):
                verify_batch({**report, field: value}, self.folder)
        report["results"][1]["reused_from"] = "incorrect.sgf"
        with self.assertRaises(ValueError):
            verify_batch(report, self.folder)
        report["results"][1]["reused_from"] = "a.sgf"
        self.save("a.sgf", replace(first, to_play="X"))
        with self.assertRaises(ValueError):
            verify_batch(report, self.folder)

    def test_cli_solve_and_verify_sample_folder(self):
        cli = [sys.executable, str(EXAMPLES.parent / "go_algebra.py")]
        pack = EXAMPLES / "pack"
        batch = subprocess.run([*cli, "batch", pack, "--json"], capture_output=True, check=True)
        bundle = self.folder / "batch.json"
        bundle.write_bytes(batch.stdout)
        checked = subprocess.run([*cli, "verify", bundle, "--against", pack, "--json"],
                                 capture_output=True, check=True)
        self.assertEqual(json.loads(checked.stdout)["summary"], dict(
            files=6, solved=5, errors=0, unresolved=1, unique_positions=4, reused=2))
        (self.folder / "bad.sgf").write_text("(;SZ[3])")
        self.save("ok.sgf", example("miai_connect", "F3"))
        partial = subprocess.run([*cli, "batch", self.folder, "--json"], capture_output=True)
        self.assertEqual(partial.returncode, 1)
        report = json.loads(partial.stdout)
        self.assertEqual(report["summary"]["solved"], 1)
        self.assertEqual(report["summary"]["errors"], 1)
        with self.assertRaises(ValueError):
            verify_batch(report, self.folder)


if __name__ == "__main__":
    unittest.main()
