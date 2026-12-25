"""SGF puzzle interchange and self-contained, independently checked proofs.

SGF records supply positions; replaying a selected recorded line is not solving
or searching it. Root setup is loaded by default, so recorded solutions are not
used by the solver. No external packages are required.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from go_algebra import (
    VERSION, Board, Certificate, Diagram, MoveProof, RULE_REASONS,
    play_once, verify_certificate, verify_move_proof,
)

SCHEMA = "go-algebra-proof-v1"
KNOWN_SGF_PROPERTIES = set("B W KO MN AB AE AW PL C DM GB GW HO N UC V BM DO IT TE AR CR DD LB LN MA SL SQ TR AP CA FF GM ST SZ AN BR BT CP DT EV GN GC ON OT PB PC PW RE RO RU SO TM US WR WT BL OB OW WL FG PM VW HA KM TB TW".split())


def position_to_json(diagram: Diagram) -> dict:
    board = diagram.board
    return {
        "rows": board.rows(), "to_play": diagram.to_play,
        "target": [board.coord(p) for p in sorted(diagram.target)],
        "ko": None if diagram.ko is None else board.coord(diagram.ko),
        "forbidden": [Board(board.size, cells).rows() for cells in sorted(diagram.forbidden)],
        "rules": "no-suicide/positional-superko",
    }


def board_from_rows(rows: object) -> Board:
    if not isinstance(rows, list) or not rows or any(not isinstance(r, str) for r in rows):
        raise ValueError("Position rows must be a nonempty list of strings.")
    return Board.parse("\n".join(rows))


def points_from_json(board: Board, values: object) -> frozenset[int]:
    if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
        raise ValueError("A point list must contain coordinate strings.")
    points = frozenset(board.point(v) for v in values)
    if len(points) != len(values):
        raise ValueError("Duplicate coordinates in a proof.")
    return points


def position_from_json(value: object) -> Diagram:
    if not isinstance(value, dict) or value.get("rules") != "no-suicide/positional-superko":
        raise ValueError("Missing position or unsupported proof rules.")
    board = board_from_rows(value.get("rows"))
    if not isinstance(value.get("forbidden"), list):
        raise ValueError("Forbidden history must be a list of boards.")
    historical = [board_from_rows(rows) for rows in value["forbidden"]]
    if any(p.size != board.size for p in historical):
        raise ValueError("Historical board sizes must match the current board.")
    ko = value.get("ko")
    return Diagram(
        board, points_from_json(board, value.get("target")), value.get("to_play"),
        None if ko is None else board.point(ko), frozenset(p.cells for p in historical),
    )


def certificate_to_json(board: Board, certificate: Certificate | None) -> dict | None:
    if certificate is None:
        return None
    return {
        "color": certificate.color,
        "chains": [[board.coord(p) for p in sorted(c)] for c in certificate.chains],
        "regions": [[board.coord(p) for p in sorted(r)] for r in certificate.regions],
    }


def certificate_from_json(board: Board, value: object) -> Certificate | None:
    if value is None:
        return None
    if not isinstance(value, dict) or value.get("color") not in ("X", "O"):
        raise ValueError("Invalid life certificate.")
    if not isinstance(value.get("chains"), list) or not isinstance(value.get("regions"), list):
        raise ValueError("Certificate chains and regions must be lists.")
    return Certificate(value["color"],
        tuple(points_from_json(board, c) for c in value["chains"]),
        tuple(points_from_json(board, r) for r in value["regions"]))


def verify_bundle(bundle: object) -> dict:
    """Validate only the submitted witnesses. Never call find_moves()."""
    if not isinstance(bundle, dict) or bundle.get("schema") != SCHEMA:
        raise ValueError("Unsupported proof bundle schema.")
    diagram = position_from_json(bundle.get("position"))
    board = diagram.board
    if not diagram.target:
        raise ValueError("A proof bundle must select a target chain.")
    goal = "live" if board.cells[min(diagram.target)] == diagram.to_play else "kill"
    if bundle.get("goal") != goal:
        raise ValueError("Proof objective disagrees with the target and side to play.")
    if points_from_json(board, bundle.get("target")) != diagram.target:
        raise ValueError("Reported target disagrees with the input position.")
    if bundle.get("to_play") != ("Black" if diagram.to_play == "X" else "White"):
        raise ValueError("Reported side to play disagrees with the input position.")
    moves, status = bundle.get("moves"), bundle.get("status")
    if not isinstance(moves, list):
        raise ValueError("Proof moves must be a list.")
    if status == "UNRESOLVED":
        if moves:
            raise ValueError("An unresolved result cannot claim winning moves.")
        return {"valid": True, "claims_verified": 0, "message": "No winning claim was made; unresolved is not a proof of impossibility."}
    if status == "TARGET_ALREADY_ALIVE":
        certificate = certificate_from_json(board, bundle.get("life_certificate_now"))
        if moves or certificate is None or certificate.color != board.cells[min(diagram.target)]:
            raise ValueError("Invalid already-alive proof.")
        if diagram.target not in certificate.chains or not verify_certificate(board, certificate):
            raise ValueError("The current life certificate failed verification.")
        return {"valid": True, "claims_verified": 1, "message": "Verified the target's current life certificate."}
    if status != f"PROVEN_{goal.upper()}_MOVE" or not moves:
        raise ValueError("Winning status requires at least one matching move proof.")
    seen = set()
    for value in moves:
        if not isinstance(value, dict) or not isinstance(value.get("rule"), str) or value["rule"] not in RULE_REASONS:
            raise ValueError("Unknown move rule.")
        point = board.point(value.get("move"))
        if point in seen:
            raise ValueError("Duplicate winning move.")
        seen.add(point)
        proof = MoveProof(value["rule"], point, goal,
            points_from_json(board, value.get("eyespace")),
            certificate_from_json(board, value.get("life_certificate_after_move")),
            certificate_from_json(board, value.get("support_certificate_before_move")))
        if not verify_move_proof(diagram, proof):
            raise ValueError(f"Move {board.coord(point)} failed certificate verification.")
    return {"valid": True, "claims_verified": len(moves), "message": f"Verified {len(moves)} winning-move certificate(s)."}


@dataclass
class SGFNode:
    properties: dict[str, list[str]]
    children: list[SGFNode] = field(default_factory=list)


class SGFParser:
    def __init__(self, source: str):
        if len(source) > 1_048_576:
            raise ValueError("SGF files larger than 1 MiB are not supported.")
        self.source = source.lstrip("\ufeff")
        self.index = 0

    def peek(self) -> str:
        while self.index < len(self.source) and self.source[self.index].isspace():
            self.index += 1
        return self.source[self.index:self.index+1]

    def expect(self, char: str) -> None:
        if self.peek() != char:
            raise ValueError(f"Expected {char!r} at SGF character {self.index}.")
        self.index += 1

    def value(self) -> str:
        self.expect("[")
        result = []
        while self.index < len(self.source):
            char = self.source[self.index]
            self.index += 1
            if char == "]":
                return "".join(result)
            if char == "\\":
                if self.index == len(self.source):
                    break
                char = self.source[self.index]
                self.index += 1
                if char in "\r\n":
                    other = "\n" if char == "\r" else "\r"
                    if self.source[self.index:self.index+1] == other:
                        self.index += 1
                    continue
            result.append(char)
        raise ValueError("Unclosed SGF property value.")

    def node(self) -> SGFNode:
        self.expect(";")
        properties = {}
        while self.peek() and "A" <= self.peek() <= "Z":
            start = self.index
            while self.index < len(self.source) and "A" <= self.source[self.index] <= "Z":
                self.index += 1
            key = self.source[start:self.index]
            if key in properties:
                raise ValueError(f"Duplicate SGF property {key}.")
            values = []
            while self.peek() == "[":
                values.append(self.value())
            if not values:
                raise ValueError(f"SGF property {key} has no values.")
            properties[key] = values
        return SGFNode(properties)

    def tree(self, depth: int = 0) -> SGFNode:
        if depth > 64:
            raise ValueError("SGF variation nesting exceeds 64 levels.")
        self.expect("(")
        root = current = self.node()
        while self.peek() == ";":
            child = self.node()
            current.children.append(child)
            current = child
        while self.peek() == "(":
            current.children.append(self.tree(depth + 1))
        self.expect(")")
        return root

    def parse(self) -> SGFNode:
        root = self.tree()
        if self.peek():
            raise ValueError("Supply one SGF game, with no trailing data or additional games.")
        return root


def sgf_point(value: str, size: int) -> int:
    if len(value) != 2 or not all("a" <= char <= "y" for char in value):
        raise ValueError(f"Invalid SGF point {value!r}.")
    col, row = (ord(char) - ord("a") for char in value)
    if not (col < size and row < size):
        raise ValueError(f"SGF point {value!r} is outside the board.")
    return row * size + col


def sgf_points(values: list[str], size: int) -> frozenset[int]:
    result = set()
    for value in values:
        if ":" in value:
            first, last = value.split(":", 1)
            r1, c1 = divmod(sgf_point(first, size), size)
            r2, c2 = divmod(sgf_point(last, size), size)
            if r1 > r2 or c1 > c2:
                raise ValueError("SGF compressed rectangles must run from top left to bottom right.")
            points = {r * size + c for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)}
        else:
            points = {sgf_point(value, size)}
        if result & points:
            raise ValueError("Overlapping points in an SGF setup property.")
        result.update(points)
    return frozenset(result)


def scalar(properties: dict, name: str, default: str) -> str:
    values = properties.get(name, [default])
    if len(values) != 1:
        raise ValueError(f"SGF {name} needs exactly one value.")
    return values[0]


@dataclass(frozen=True)
class LoadedPosition:
    diagram: Diagram
    warnings: tuple[str, ...] = ()


def load_sgf(source: str, node: int | str = 0, variation: tuple[int, ...] = ()) -> LoadedPosition:
    root = SGFParser(source).parse()
    if scalar(root.properties, "GM", "1") != "1":
        raise ValueError("Only Go SGF games (GM[1]) are supported.")
    if scalar(root.properties, "FF", "4") != "4":
        raise ValueError("Only SGF FF[4] is supported.")
    if scalar(root.properties, "CA", "UTF-8").upper() not in ("UTF-8", "UTF8", "ASCII", "US-ASCII"):
        raise ValueError("Convert this SGF to UTF-8 before importing it.")
    dimensions = scalar(root.properties, "SZ", "19").split(":")
    try:
        sizes = [int(p) for p in dimensions]
    except ValueError:
        raise ValueError("Invalid SGF board size.") from None
    if len(sizes) not in (1, 2) or len(set(sizes)) != 1:
        raise ValueError("Only square SGF boards are supported.")
    board = Board(sizes[0], "." * sizes[0]**2) if 2 <= sizes[0] <= 25 else None
    if board is None:
        raise ValueError("SGF board size must be from 2 through 25.")
    if node != "last" and (type(node) is not int or node < 0):
        raise ValueError("SGF node must be a nonnegative index or 'last'.")
    if any(type(v) is not int or v < 0 for v in variation):
        raise ValueError("Variation indices must be nonnegative integers.")
    try:
        handicap = int(scalar(root.properties, "HA", "0"))
    except ValueError:
        raise ValueError("Invalid SGF handicap.") from None
    if handicap == 1 or handicap < 0:
        raise ValueError("An SGF handicap must be zero or at least two.")
    to_play, ko = ("O" if handicap >= 2 else "X"), None
    forbidden: set[str] = set()
    warnings = []
    if "RU" in root.properties:
        warnings.append("The SGF rules label is not interpreted; analysis uses no suicide and positional superko.")
    current, index, branch = root, 0, 0
    while True:
        properties = current.properties
        unknown = sorted(set(properties) - KNOWN_SGF_PROPERTIES)
        if unknown:
            warnings.append("Ignored unknown SGF properties: " + ", ".join(unknown) + ".")
        if index and any(k in properties for k in ("SZ", "GM", "FF", "CA", "HA")):
            raise ValueError("SGF root properties cannot be changed along a selected line.")
        setup = any(k in properties for k in ("AB", "AW", "AE", "PL"))
        moves = [k for k in ("B", "W") if k in properties]
        if len(moves) > 1 or (moves and setup):
            raise ValueError("SGF setup and move properties cannot share a node, nor can B and W.")
        if index and any(k in properties for k in ("AB", "AW", "AE")):
            raise ValueError("Non-root SGF setup edits are unsupported; export that node as a fresh puzzle.")
        occupied: set[int] = set()
        cells = list(board.cells)
        for prop, color in (("AB", "X"), ("AW", "O"), ("AE", ".")):
            points = sgf_points(properties.get(prop, []), board.size)
            if points & occupied:
                raise ValueError("Conflicting SGF setup properties.")
            occupied.update(points)
            for point in points:
                cells[point] = color
        board = Board(board.size, "".join(cells))
        board.validate()
        if "PL" in properties:
            player = scalar(properties, "PL", "")
            if player not in ("B", "W"):
                raise ValueError("SGF PL must be B or W.")
            new_player = "X" if player == "B" else "O"
            if new_player != to_play:
                ko = None
            to_play = new_player
        if "KO" in properties:
            raise ValueError("SGF illegal-move overrides (KO) are not supported by this solver.")
        if "VW" in properties:
            warnings.append("SGF view cropping was ignored; the complete board is used.")
        if moves:
            color = "X" if moves[0] == "B" else "O"
            if color != to_play:
                raise ValueError(f"SGF node {index} contains an out-of-turn move.")
            value = scalar(properties, moves[0], "")
            previous = board
            if value == "" or (value == "tt" and board.size <= 19):
                ko = None
            else:
                point = sgf_point(value, board.size)
                board = play_once(Diagram(board, to_play=to_play, ko=ko, forbidden=frozenset(forbidden)), point)
                captured = {p for p, c in enumerate(previous.cells) if c in "XO" and board.cells[p] == "."}
                own = next(c for c in board.chains() if point in c.stones)
                ko = next(iter(captured)) if len(captured) == 1 and len(own.stones) == 1 and own.liberties == captured else None
            forbidden.add(previous.cells)
            to_play = "O" if to_play == "X" else "X"
        if index == node or (node == "last" and not current.children):
            break
        if not current.children:
            raise ValueError(f"SGF selected line ends at node {index}, before requested node {node}.")
        selected = 0
        if len(current.children) > 1:
            if branch < len(variation):
                selected = variation[branch]
                branch += 1
            else:
                warnings.append("Selected the first child at an SGF fork; use --variation to choose another.")
        if selected >= len(current.children):
            raise ValueError("SGF variation index is outside the available children.")
        current = current.children[selected]
        index += 1
    if branch < len(variation):
        raise ValueError("The variation path has indices beyond the selected SGF node.")
    if forbidden:
        warnings.append("Recorded history is retained; non-immediate kill theorems may remain unresolved.")
    return LoadedPosition(Diagram(board, to_play=to_play, ko=ko, forbidden=frozenset(forbidden)), tuple(dict.fromkeys(warnings)))


def load_position(path: Path, node: int | str = 0, variation: tuple[int, ...] = ()) -> LoadedPosition:
    source = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".sgf" or source.lstrip().startswith("("):
        return load_sgf(source, node, variation)
    if node != 0 or variation:
        raise ValueError("--node and --variation require an SGF input.")
    return LoadedPosition(Diagram(Board.parse(source)))


def export_sgf(diagram: Diagram, report: dict) -> str:
    """Export a standalone puzzle, with one-move recommendation variations."""
    if diagram.forbidden or diagram.ko is not None:
        raise ValueError("SGF snapshot export cannot preserve repetition context; save the JSON proof bundle instead.")
    board = diagram.board

    def escape(value: str) -> str:
        return value.replace("\\", "\\\\").replace("]", "\\]")

    def coord(point: int) -> str:
        row, col = divmod(point, board.size)
        return chr(97 + col) + chr(97 + row)

    properties = f"FF[4]GM[1]CA[UTF-8]AP[GoAlgebra:{VERSION}]SZ[{board.size}]PL[{'B' if diagram.to_play == 'X' else 'W'}]"
    for prop, color in (("AB", "X"), ("AW", "O")):
        values = "".join(f"[{coord(p)}]" for p, c in enumerate(board.cells) if c == color)
        if values:
            properties += prop + values
    if diagram.target:
        properties += "TR" + "".join(f"[{coord(p)}]" for p in sorted(diagram.target))
    properties += "C[" + escape(report["status"] + ". Structural rules; no move-sequence search. Target stones are marked.") + "]"
    variants = []
    for move in report["moves"]:
        color = "B" if diagram.to_play == "X" else "W"
        point = coord(board.point(move["move"]))
        variants.append(f"(;{color}[{point}]C[{escape(move['rule'] + ': ' + move['reason'])}])")
    return "(;" + properties + "".join(variants) + ")\n"
