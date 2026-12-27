"""Exercise the local board editor through real loopback HTTP requests."""

import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import go_web
from go_formats import load_sgf, verify_bundle

EXAMPLES = Path(__file__).parent / "examples"


def puzzle(name="sealed_three", target="A7", turn="X"):
    rows = (EXAMPLES / (name + ".txt")).read_text(encoding="utf-8").splitlines()
    return {"rows": rows, "target": target, "turn": turn}


class WebUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = go_web.create_server()
        cls.port = cls.server.server_port
        cls.url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, args=(0.02,), daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join(timeout=5)
        cls.server.server_close()

    def request(self, path, data=None, *, headers=None, expected=200, method=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            body = data if data is None or isinstance(data, bytes) else json.dumps(data).encode()
            fields = {"Origin": self.url, "Content-Type": "application/json"}
            fields.update(headers or {})
            connection.request(method or ("GET" if data is None else "POST"), path, body, fields)
            response = connection.getresponse()
            content = response.read().decode()
            self.assertEqual(response.status, expected, content[:200])
            if expected >= 400:
                self.assertTrue(json.loads(content)["error"])
            if response.headers.get_content_type() == "application/json":
                return json.loads(content)
            return content
        finally:
            connection.close()

    def test_loopback_and_only_named_web_assets(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertIn('id="board"', self.request("/"))
        self.assertIn('/app.js', self.request("/"))
        self.assertIn('request("solve"', self.request("/app.js"))
        self.assertIn('#board', self.request("/style.css"))
        with tempfile.TemporaryDirectory() as directory, patch.object(go_web, "WEB", Path(directory)):
            for name, url in (("index.html", "/"), ("app.js", "/app.js"), ("style.css", "/style.css")):
                (Path(directory) / name).write_text(name)
                self.assertEqual(self.request(url), name)
                self.assertEqual(self.request(url + "?v=1"), name)
            for path in ("/../go_algebra.py", "/%2e%2e/README.md", "/go_web.py"):
                self.request(path, expected=404)

    def test_distinct_examples_with_meaningful_target(self):
        cases = self.request("/api/examples")["examples"]
        self.assertTrue(cases)
        self.assertEqual(len(cases), len({tuple(c["rows"]) for c in cases}))
        for item in cases:
            self.assertTrue(item["title"])
            self.assertEqual(set(item), {"rows", "target", "turn", "id", "title"})
            self.assertTrue(go_web.read_diagram({k: item[k] for k in ("rows", "turn", "target")}).target)

    def test_solve_and_verify_returned_bundle_with_eyes(self):
        result = self.request("/api/solve", puzzle())
        self.assertTrue(verify_bundle(result)["valid"])
        self.assertEqual(result["moves"][0]["move"], "C6")
        self.assertEqual(result["previews"][0]["rows"][1], "X.X.XOO")
        self.assertEqual(result["previews"][0]["eyes"], [["B6"], ["D6"]])
        invaded = self.request("/api/solve", puzzle("invaded_four", "A6"))
        self.assertEqual(invaded["previews"][0]["eyes"], [["B5"], ["E5"]])
        blocked = self.request("/api/solve", {**puzzle(), "ko": "C6"})
        self.assertEqual(blocked["status"], "UNRESOLVED")
        self.assertEqual(blocked["previews"], [])

    def test_capture_and_multiple_previews_are_independent(self):
        capture = self.request("/api/solve", puzzle("capture", "C3"))
        preview = capture["previews"][0]
        self.assertEqual(preview["captured"], ["C3"])
        self.assertEqual(preview["rows"][2], ".X.X.")
        self.assertEqual(preview["eyes"], [])
        square = self.request("/api/solve", puzzle("symmetric_square", "A4", "O"))
        self.assertEqual(square["symmetry"]["distinct_orientations"], 1)
        self.assertEqual(square["symmetry"]["stabilizer_size"], 8)
        self.assertEqual(len(square["symmetry"]["stabilizer"]), 8)
        self.assertNotIn("canonical_key", square["symmetry"])
        self.assertEqual(len(square["moves"]), 4)
        self.assertEqual(len(square["previews"]), 4)
        for proof, item in zip(square["moves"], square["previews"]):
            board = go_web.board_from_rows(item["rows"])
            self.assertEqual(board.cells.count("O"), 1)
            self.assertEqual(board.cells[board.point(proof["move"])], "O")

    def test_ko_breaks_editor_symmetry(self):
        marked = puzzle("symmetric_square", "A4", "O")
        restricted = self.request("/api/solve", {**marked, "ko": "B3"})
        symmetry = restricted["symmetry"]
        self.assertEqual((symmetry["distinct_orientations"], symmetry["stabilizer_size"]), (4, 2))
        self.assertNotIn("B3", {move["move"] for move in restricted["moves"]})

    def test_inner_wall_previews_the_attackers_eyes(self):
        result = self.request("/api/solve", puzzle("inner_wall", "A11", "O"))
        self.assertEqual(result["goal"], "kill")
        self.assertEqual(result["previews"][0]["eyes"], [["E6"], ["G6"]])
        self.assertEqual(len(result["moves"][0]["eyespace"]), 28)

    def test_pocket_map_keeps_the_response_vacant(self):
        result = self.request("/api/solve", puzzle("two_pockets", "A9", "X"))
        view = result["previews"][0]
        self.assertEqual(view["pockets"]["G7"], [["C8"], ["G8"]])
        self.assertEqual(view["pockets"]["G6"], [["C8"], ["G8", "G7"]])
        self.assertEqual(view["rows"][2], "XXXXXX.XX")

    def test_import_uses_only_setup_and_never_reads_a_local_path(self):
        source = (EXAMPLES / "marked_setup.sgf").read_text(encoding="utf-8")
        loaded = self.request("/api/import", {"source": source})
        self.assertEqual(loaded["rows"], puzzle()["rows"])
        self.assertEqual((loaded["turn"], loaded["target"]), ("O", "A7"))
        ascii_board = self.request("/api/import", {"source": "X .\n. O"})
        self.assertEqual(ascii_board, {"rows": ["X.", ".O"], "turn": "X", "target": None, "warnings": []})
        self.request("/api/import", {"source": str(EXAMPLES / "sealed_three.txt")}, expected=400)
        self.request("/api/import", {"source": "(;SZ[5]B[cc])"}, expected=400)

    def test_sgf_is_computed_by_the_server_and_retains_target(self):
        sgf = self.request("/api/sgf", puzzle(turn="O"))
        self.assertEqual(load_sgf(sgf).diagram.board.rows(), puzzle()["rows"])
        self.assertTrue(load_sgf(sgf).suggested_target)
        self.assertIn(";W[cb]", sgf)
        self.request("/api/sgf", {**puzzle(), "ko": "C6"}, expected=400)
        self.request("/api/sgf", {**puzzle(), "moves": []}, expected=400)

    def test_invalid_inputs_have_json_errors(self):
        cases = [
            b"{", b"[]", b"\xff", b'{"rows":[],"rows":[]}', {},
            {**puzzle(), "target": "C6"}, {**puzzle(), "turn": "B"},
            {**puzzle(), "rows": ["XX", "XX"]}, {**puzzle(), "ko": "A7"},
            {**puzzle(), "forbidden": [["..", ".."]]},
        ]
        for case in cases:
            with self.subTest(case=case):
                self.request("/api/solve", case, expected=400)
        self.request("/api/solve", {}, headers={"Content-Type": "text/plain"}, expected=415)
        self.request("/api/import", b"{}", headers={"Content-Length": str(go_web.MAX_BODY + 1)}, expected=413)
        self.request("/api/import", b"{}", headers={"Transfer-Encoding": "chunked"}, expected=400)
        self.request("/api/other", {}, expected=404)
        self.request("/api/solve", method="PUT", expected=501)

    def test_rejects_external_origins_and_hosts(self):
        for headers in ({"Origin": "https://example.org"}, {"Origin": "null"},
                        {"Host": "untrusted.invalid"}, {"Sec-Fetch-Site": "cross-site"}):
            with self.subTest(headers=headers):
                self.request("/api/solve", puzzle(), headers=headers, expected=403)
                self.request("/api/examples", headers=headers, expected=403)


if __name__ == "__main__":
    unittest.main()
