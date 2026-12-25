"""Check batch proof transport on every standalone regression puzzle."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from go_algebra import Board, Diagram, find_moves
from go_batch import run_batch
from go_formats import export_sgf, verify_bundle


ROOT = Path(__file__).parent


def images(case):
    """Transform a grid of point indices independently of the engine's D4 code."""
    board = Board.parse((ROOT / case["file"]).read_text(encoding="utf-8"))
    size = board.size
    rows = [tuple(range(start, start + size)) for start in range(0, size**2, size)]
    for grid in (rows, [row[::-1] for row in rows]):
        for _ in range(4):
            order = [point for row in grid for point in row]
            cells = "".join(board.cells[p] for p in order)
            target = order.index(board.point(case["target"]))
            moves = {board.coord(order.index(board.point(p))) for p in case["moves"]}
            for colors in ("XO", "OX"):
                swap = str.maketrans("XO", colors)
                image = Board(size, cells.translate(swap))
                yield Diagram(image, image.component(target), case["turn"].translate(swap)), moves
            grid = list(zip(*grid[::-1]))


class BatchOrbits(unittest.TestCase):
    def test_regression_corpus_under_board_and_color_symmetries(self):
        manifest = json.loads((ROOT / "benchmarks.json").read_text(encoding="utf-8"))
        cases = [case for case in manifest["cases"] if "ko" not in case]
        self.assertIn("PROVEN_MIAI_MOVE", {case["status"] for case in cases})
        expected = {}
        with TemporaryDirectory() as folder:
            for case in cases:
                for number, (diagram, moves) in enumerate(images(case)):
                    name = f"{case['id']}-{number:02d}.sgf"
                    expected[name] = diagram, case["status"], moves
                    setup = export_sgf(diagram, {"status": "Puzzle", "moves": []})
                    (Path(folder) / name).write_text(setup, encoding="utf-8")
            with patch("go_algebra.find_moves", wraps=find_moves) as solve:
                report = run_batch(Path(folder))

        self.assertEqual(len(expected), 16 * len(cases))
        self.assertCountEqual([item["file"] for item in report["results"]], expected.keys())
        for item in report["results"]:
            with self.subTest(file=item["file"]):
                self.assertNotIn("error", item)
                diagram, status, moves = expected[item["file"]]
                proof = item["proof"]
                self.assertEqual(proof["status"], status)
                self.assertEqual({move["move"] for move in proof["moves"]}, moves)
                self.assertTrue(verify_bundle(proof, expected=diagram)["valid"])

        unresolved = sum(status == "UNRESOLVED" for _, status, _ in expected.values())
        self.assertEqual(solve.call_count, len(cases))
        self.assertEqual(report["summary"], dict(
            files=len(expected), errors=0, unresolved=unresolved, solved=len(expected) - unresolved,
            unique_positions=len(cases), reused=len(expected) - len(cases),
        ))


if __name__ == "__main__":
    unittest.main()
