"""Local board editor and one-move previews backed by the CLI's proof engine."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from go_algebra import Board, Diagram, move_report, play_once
from go_formats import (
    board_from_rows, export_sgf, load_position, load_sgf, parse_proof_json,
    point_from_json, points_from_json,
)

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}
MAX_BODY = 1_048_576
TITLES = {
    "straight-three-live": "Straight three",
    "open-three-live": "Open straight three",
    "two-point-kill": "Two-point eye",
    "square-four-kill": "Square four",
}


def examples() -> list[dict]:
    """Use one entry per board, favoring cases with verified moves."""
    cases = json.loads((ROOT / "benchmarks.json").read_text(encoding="utf-8"))["cases"]
    cases.sort(key=lambda case: (case["id"] != "straight-three-live", not case["moves"]))
    result = []
    seen = set()
    for case in cases:
        if case.get("ko") or case.get("history"):
            continue
        board = load_position(ROOT / case["file"]).diagram.board
        if board in seen:
            continue
        seen.add(board)
        title = Path(case["file"]).stem.removeprefix("sealed_").replace("_", " ").capitalize()
        result.append({
            "id": case["id"], "title": case.get("title", TITLES.get(case["id"], title)),
            "target": case["target"], "turn": case["turn"], "rows": board.rows(),
        })
    return result


def import_puzzle(data: dict) -> dict:
    if set(data) != {"source"} or not isinstance(data["source"], str):
        raise ValueError("Supply the puzzle as ASCII board text or SGF text.")
    source = data["source"].lstrip("\ufeff").strip()
    if not source.startswith("("):
        return {"rows": Board.parse(source).rows(), "turn": "X", "target": None, "warnings": []}
    loaded = load_sgf(source, node="setup")
    board = loaded.diagram.board
    warnings = list(loaded.warnings)
    if not board.chains():
        warnings.append("The SGF has no setup stones. Recorded moves were skipped.")
    return {
        "rows": board.rows(), "turn": loaded.diagram.to_play, "warnings": warnings,
        "target": board.coord(min(loaded.suggested_target)) if loaded.suggested_target else None,
    }


def read_diagram(data: dict) -> Diagram:
    if set(data) - {"rows", "turn", "target", "ko"}:
        raise ValueError("Use only rows, target, turn and optional ko for a board setup.")
    board = board_from_rows(data.get("rows"))
    if data.get("turn") not in ("X", "O"):
        raise ValueError("Choose Black or White to play.")
    if not data.get("target"):
        raise ValueError("Select a stone in the target chain.")
    point = point_from_json(board, data["target"])
    if board.cells[point] == ".":
        raise ValueError("The target must be a stone.")
    ko = None if data.get("ko") is None else point_from_json(board, data["ko"])
    return Diagram(board, board.component(point), data["turn"], ko)


def preview(diagram: Diagram, proof: dict) -> dict:
    """Apply one submitted move to the original board, never to a prior preview."""
    board = diagram.board
    after = play_once(diagram, board.point(proof["move"]))
    captured = [
        board.coord(point) for point, cell in enumerate(board.cells)
        if cell != "." and after.cells[point] == "."
    ]
    eyes = []
    certificate = proof["life_certificate_after_move"]
    if certificate:
        anchor = board.point(proof["move"]) if proof["rule"] == "anchor-wall" else min(diagram.target)
        target = after.component(anchor)
        liberties = after.empty_in(after.boundary(target))
        for region in certificate["regions"]:
            empty = after.empty_in(points_from_json(after, region))
            if empty and empty <= liberties:
                eyes.append([after.coord(point) for point in sorted(empty)])
    result = {"rows": after.rows(), "eyes": eyes, "captured": captured}
    if proof["rule"] in {"flank-life", "bridge-life"}:
        from go_flank import bridge_guide, guide

        describe = bridge_guide if proof["rule"] == "bridge-life" else guide
        result["flank"] = describe(board, tuple(board.point(p) for p in proof["frame"]))
    if proof["rule"] == "diagonal-life":
        from go_diagonal import formation
        from go_rectangle import rows

        frame = tuple(board.point(p) for p in proof["frame"])
        result["diagonal"] = formation(rows(board, frame)).guide(board)
    if proof["rule"] in {"rectangle-life", "rectangle-response", "three-sides"}:
        from go_rectangle import ends_at_edge, required_points, rows

        frame = tuple(board.point(p) for p in proof["frame"])
        grid = rows(board, frame)
        result["rectangle"] = [[board.coord(p) for p in row] for row in grid]
        result["required"] = [board.coord(p) for p in sorted(required_points(grid))]
        result["board_edge"] = ends_at_edge(board, grid)
        if proof["rule"] == "three-sides":
            from go_three_sides import geometry

            shape = geometry(diagram, frame)
            result["required"] = [board.coord(p) for p in sorted(shape.required)]
            result["far_strip"] = {"start": board.coord(shape.right_start), "length": len(shape.far)}
        if proof["rule"] == "rectangle-response":
            from go_first_attack import protected

            result["intruder"] = board.coord(next(p for p in protected(grid) if board.cells[p] != "."))
    if proof["rule"] in {"private-eye", "pair-private"}:
        from go_algebra import target_chain
        from go_dominance import witness_space
        from go_formats import assignments_from_json

        pairs = assignments_from_json(board, proof["pairs"]) if proof.get("pairs") else ()
        shared, private = witness_space(board, target_chain(diagram), points_from_json(board, proof["eyespace"]),
                                        board.point(proof["move"]), pairs)
        result["private"] = [board.coord(p) for p in sorted(private)]
        result["shared"] = [board.coord(p) for p in sorted(shared)]
    if proof["rule"] == "miai-separator":
        from go_double_cut import eye_components

        opening = board.point(proof["move"])
        result["pockets"] = {
            option: [[board.coord(p) for p in sorted(piece)] for piece in
                     eye_components(diagram, frozenset({opening, board.point(option)}))]
            for option in proof["eyespace"]
        }
    return result


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        # Keep local requests and puzzle details out of the terminal.
        pass

    def reply(self, content: bytes, mime: str, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
                         "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(content)

    def send_json(self, value: dict, status: int = 200):
        self.reply(json.dumps(value).encode("utf-8"), "application/json", status)

    def send_error(self, code, message=None, explain=None):
        # The base class also uses this hook for malformed requests and unknown methods.
        self.close_connection = True
        self.send_json({"error": message or "Invalid request."}, code)

    def local_request(self) -> bool:
        port = self.server.server_port
        host = self.headers.get("Host")
        if (
            self.headers.get_all("Host") != [host]
            or host not in (f"127.0.0.1:{port}", f"localhost:{port}")
            or self.headers.get_all("Origin", []) not in ([], [f"http://{host}"])
            or self.headers.get("Sec-Fetch-Site", "none") not in ("same-origin", "none")
        ):
            self.send_error(403, "Open the local URL printed by the solver.")
            return False
        return True

    def do_GET(self):
        if not self.local_request():
            return
        path = self.path.partition("?")[0]
        if path == "/api/examples":
            self.send_json({"examples": self.server.examples})
            return
        if path not in ASSETS:
            self.send_error(404, "Unknown page.")
            return
        name, mime = ASSETS[path]
        try:
            content = (WEB / name).read_bytes()
        except OSError:
            self.send_error(404, "The requested editor asset is missing.")
            return
        self.reply(content, mime)

    def do_POST(self):
        if not self.local_request():
            return
        if self.path not in ("/api/import", "/api/solve", "/api/sgf"):
            self.send_error(404, "Unknown action.")
            return
        if self.headers.get_content_type() != "application/json" or len(self.headers.get_all("Content-Type")) != 1:
            self.send_error(415, "Send the board as application/json.")
            return
        length = self.headers.get("Content-Length", "")
        if ("Transfer-Encoding" in self.headers or self.headers.get_all("Content-Length") != [length]
                or not length.isascii() or not length.isdecimal()):
            self.send_error(400, "A single content length is required.")
            return
        if len(length) > 7 or int(length) > MAX_BODY:
            self.send_error(413, "The request exceeds 1 MiB.")
            return
        try:
            body = self.rfile.read(int(length))
            if len(body) != int(length):
                raise ValueError("Incomplete request.")
            data = parse_proof_json(body.decode("utf-8"))
        except TimeoutError:
            self.send_error(408, "The upload took too long.")
            return
        except ValueError:
            self.send_error(400, "Send one JSON object encoded as UTF-8.")
            return
        try:
            if self.path == "/api/import":
                self.send_json(import_puzzle(data))
                return
            diagram = read_diagram(data)
            report = move_report(diagram)
            if self.path == "/api/sgf":
                self.reply(export_sgf(diagram, report).encode("utf-8"), "application/x-go-sgf")
                return
            report["previews"] = [preview(diagram, proof) for proof in report["moves"]]
            report["symmetry"] = {
                key: value for key, value in diagram.symmetry_report().items()
                if key != "canonical_key"
            }
            self.send_json(report)
        except ValueError as error:
            self.send_error(400, str(error))


def create_server(port: int = 0) -> ThreadingHTTPServer:
    if type(port) is not int or not 0 <= port <= 65535:
        raise ValueError("Choose a port between 0 and 65535.")
    puzzles = examples()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.examples = puzzles
    return server


def serve(port: int = 8765) -> None:
    with create_server(port) as server:
        print(f"Open http://127.0.0.1:{server.server_port}/ in your browser. Press Ctrl+C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
