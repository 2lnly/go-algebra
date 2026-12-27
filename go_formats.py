"""SGF puzzle interchange and self-contained, independently checked proofs.

SGF records supply positions; replaying a selected recorded line is not solving
or searching it. Root setup is loaded by default, so recorded solutions are not
used by the solver. No external packages are required.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from go_rectangle import Frame
from go_twin import Links, verify_links

from go_algebra import (
    VERSION, AnchorPlans, Assignments, Board, Certificate, Diagram, MoveProof, MIAI_RULES, RULE_REASONS,
    DEFENSE_GUIDE, PAIR_RULES, PAIRED_RULES, STRATEGY_STATUS, StripPlan,
    capture_rule, plan_instructions, play_once, verify_certificate, verify_move_proof,
)

SCHEMA = "go-algebra-proof-v1"
KNOWN_SGF_PROPERTIES = set("B W KO MN AB AE AW PL C DM GB GW HO N UC V BM DO IT TE AR CR DD LB LN MA SL SQ TR AP CA FF GM ST SZ AN BR BT CP DT EV GN GC ON OT PB PC PW RE RO RU SO TM US WR WT BL OB OW WL FG PM VW HA KM TB TW".split())


def parse_proof_json(text: str) -> dict:
    """Decode a proof without silently selecting one of two conflicting fields."""
    def unique_fields(pairs: list[tuple[str, object]]) -> dict:
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate field {key!r} in proof JSON.")
            result[key] = value
        return result

    def finite_number(token: str) -> float:
        value = float(token)
        if not math.isfinite(value):
            raise ValueError("Proof JSON cannot contain non-finite numbers.")
        return value

    if not isinstance(text, str):
        raise ValueError("Proof JSON must be text.")
    try:
        bundle = json.loads(text, object_pairs_hook=unique_fields,
                            parse_constant=finite_number, parse_float=finite_number)
    except RecursionError:
        raise ValueError("Proof JSON is nested too deeply.") from None
    if not isinstance(bundle, dict):
        raise ValueError("The proof JSON must contain an object.")
    return bundle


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
    # Each JSON row is one exact row. The more permissive ASCII reader would
    # discard blank rows and interpret embedded newlines as extra rows.
    if not isinstance(rows, list) or not 2 <= len(rows) <= 25 or any(
        not isinstance(row, str) or len(row) != len(rows) for row in rows
    ):
        raise ValueError("Position rows must be a square grid of 2 to 25 strings.")
    board = Board(len(rows), "".join(rows))
    board.validate()
    return board


def point_from_json(board: Board, value: object) -> int:
    if not isinstance(value, str) or not value.isascii() or not 2 <= len(value) <= 3:
        raise ValueError("Expected a Go coordinate such as C4.")
    point = board.point(value)
    if value.upper() != board.coord(point):
        raise ValueError(f"Invalid proof coordinate {value!r}.")
    return point


def points_from_json(board: Board, values: object) -> frozenset[int]:
    if not isinstance(values, list) or len(values) > board.size**2:
        raise ValueError("Expected a list of board coordinates.")
    points = frozenset(point_from_json(board, v) for v in values)
    if len(points) != len(values):
        raise ValueError("Duplicate coordinates in a proof.")
    return points


def assignments_from_json(board: Board, value: object) -> Assignments:
    if not isinstance(value, dict) or not value or len(value) > board.size**2:
        raise ValueError("Expected a nonempty mapping from points to coordinates.")
    assignments = {}
    for name, neighbors in value.items():
        point = point_from_json(board, name)
        if point in assignments:
            raise ValueError("Duplicate point in assignment.")
        assignments[point] = points_from_json(board, neighbors)
    return tuple(sorted(assignments.items()))


def anchors_from_json(board: Board, value: object) -> AnchorPlans:
    if not isinstance(value, dict) or not 2 <= len(value) <= 4:
        raise ValueError("Expected two to four neighbors with their anchor options.")
    return tuple(sorted((point_from_json(board, y), assignments_from_json(board, rows))
                        for y, rows in value.items()))


def strips_from_json(board: Board, value: object) -> StripPlan:
    """The order of the rows and of points along each row matters."""
    if not isinstance(value, list) or len(value) not in (1, 3, 4):
        raise ValueError("Expected a starting strip with zero, two or three reserves.")

    def row(points: object) -> tuple[int, ...]:
        if not isinstance(points, list) or not 2 <= len(points) <= board.size:
            raise ValueError("Expected an ordered strip row.")
        return tuple(point_from_json(board, p) for p in points)

    result = []
    for strip in value:
        if not isinstance(strip, dict) or set(strip) != {"edge", "backing"}:
            raise ValueError("A strip needs an edge and a backing row.")
        result.append((row(strip["edge"]), row(strip["backing"])))
    return tuple(result)


def frame_from_json(board: Board, value: object) -> Frame:
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError("A rectangle proof needs three ordered corners.")
    return tuple(point_from_json(board, point) for point in value)


def links_from_json(board: Board, value: object) -> Links:
    if (not isinstance(value, list) or not 1 <= len(value) <= board.size**2 // 2
            or any(not isinstance(pair, list) or len(pair) != 2 for pair in value)):
        raise ValueError("Eye pairs must be a nonempty list of coordinate pairs.")
    return tuple((point_from_json(board, a), point_from_json(board, b)) for a, b in value)


def position_from_json(value: object) -> Diagram:
    if not isinstance(value, dict) or value.get("rules") != "no-suicide/positional-superko":
        raise ValueError("Missing position or unsupported proof rules.")
    if set(value) != {"rows", "to_play", "target", "ko", "forbidden", "rules"}:
        raise ValueError("Incomplete or unknown fields in the proof position.")
    board = board_from_rows(value.get("rows"))
    if not isinstance(value.get("forbidden"), list):
        raise ValueError("Forbidden history must be a list of boards.")
    historical = set()
    for rows in value["forbidden"]:
        previous = board_from_rows(rows)
        if previous.size != board.size:
            raise ValueError("Historical board sizes must match the current board.")
        if previous.cells in historical:
            raise ValueError("Duplicate board in the forbidden position set.")
        historical.add(previous.cells)
    ko = value["ko"]
    return Diagram(
        board, points_from_json(board, value["target"]), value["to_play"],
        None if ko is None else point_from_json(board, ko), frozenset(historical),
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
    if set(value) != {"color", "chains", "regions"}:
        raise ValueError("Incomplete or unknown fields in a life certificate.")
    for key in ("chains", "regions"):
        groups = value[key]
        if not isinstance(groups, list) or len(groups) > board.size**2 or any(
            not isinstance(group, list) or not group for group in groups
        ) or sum(map(len, groups)) > board.size**2:
            raise ValueError("Certificate groups must be lists of nonempty board point sets.")
    return Certificate(value["color"],
        tuple(points_from_json(board, c) for c in value["chains"]),
        tuple(points_from_json(board, r) for r in value["regions"]))


def _validate_witness_fields(diagram: Diagram, proof: MoveProof) -> None:
    """Reject evidence unrelated to a rule, even when its main claim is valid."""
    if proof.rule in {"last-liberty", "join-chains", "capture-to-live", "connect-to-life"} and proof.eyespace:
        raise ValueError(f"The {proof.rule} rule has no eyespace witness.")
    if proof.goal == "kill" and proof.rule != "anchor-wall" and proof.life is not None:
        raise ValueError("A kill proof cannot claim a post-move life certificate.")
    support = proof.support
    if support is None:
        return
    if proof.rule in {"last-liberty", "join-chains", "capture-to-live", "split-eyespace", "extend-eye", "liberty-race", "sweep-race"}:
        raise ValueError(f"The {proof.rule} rule has no pre-move support witness.")
    # v1 writes an empty certificate when the sealed chamber has no outside
    # stones to protect. The rule checker below still enforces any required wall.
    if support.color != diagram.to_play or (
        (support.chains or support.regions) and not verify_certificate(diagram.board, support)
    ):
        raise ValueError("Invalid pre-move support certificate.")


def verify_plans(diagram: Diagram, values: object) -> None:
    from go_resilient import failures, verify_resilience

    board = diagram.board
    if not isinstance(values, list) or not 2 <= len(values) <= board.cells.count("."):
        raise ValueError("Expected a family of defensive plans.")
    plans = []
    for value in values:
        if not isinstance(value, dict) or set(value) not in (
            {"response", "blocked_by", "finishes"}, {"response", "blocked_by", "anchors"}
        ):
            raise ValueError("Expected a response, blocking set and gate options.")
        point = point_from_json(board, value["response"])
        if "finishes" in value:
            options = assignments_from_json(board, value["finishes"])
            plan = MoveProof("three-gates", point, "live", frozenset(dict(options)), finishes=options)
        else:
            anchors = anchors_from_json(board, value["anchors"])
            plan = MoveProof("four-gates", point, "live", frozenset(dict(anchors)), anchors=anchors)
        if points_from_json(board, value["blocked_by"]) != failures(plan):
            raise ValueError("Incorrect list of points blocking a defense.")
        plans.append(plan)
    if not verify_resilience(diagram, tuple(plans)):
        raise ValueError("The defensive plans do not cover every first attack.")


def verify_rectangle_defense(diagram: Diagram, value: object) -> None:
    from go_first_attack import sectors, verify_reserve

    if not isinstance(value, dict) or set(value) != {"frame", "sectors"}:
        raise ValueError("A rectangle defense needs a frame and its attack zones.")
    frame = frame_from_json(diagram.board, value["frame"])
    if not verify_reserve(diagram, frame):
        raise ValueError("The rectangle cannot guarantee life against the first attack.")
    if value["sectors"] != sectors(diagram, frame):
        raise ValueError("The defensive sectors do not match the rectangle frame.")


def verify_bundle(bundle: object, expected: Diagram | None = None) -> dict:
    """Check the submitted claims, optionally bound to an independent puzzle.

    Equality here includes the orientation, complete chain, turn, ko and history.
    An unresolved result has no claims to check. Never call find_moves().
    """
    if not isinstance(bundle, dict) or bundle.get("schema") != SCHEMA:
        raise ValueError("Unsupported proof bundle schema.")
    diagram = position_from_json(bundle.get("position"))
    if expected is not None and diagram != expected:
        raise ValueError("The proof position does not match the expected diagram, target, turn, ko or history.")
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
    if not isinstance(moves, list) or len(moves) > board.cells.count("."):
        raise ValueError("Proof moves must be a list no longer than the number of empty points.")
    if status != "TARGET_ALREADY_ALIVE" and bundle.get("life_certificate_now") is not None:
        raise ValueError("Only an already-alive claim can include a current life certificate.")
    capture = bundle.get("capture_certificate")
    defenses = {"reply_certificate", "defense_plans", "rectangle_defense", "eye_pairs"}.intersection(bundle)
    if status == "FORCED_LIFE":
        if moves or goal != "kill" or capture is not None:
            raise ValueError("Forced life requires the attacker to play and no winning attack.")
        if len(defenses) != 1:
            raise ValueError("Forced life needs exactly one type of defense certificate.")
        if "eye_pairs" in defenses:
            if not verify_links(diagram, None, links_from_json(board, bundle["eye_pairs"])):
                raise ValueError("The submitted pairs do not guarantee two eyes.")
        elif "rectangle_defense" in defenses:
            verify_rectangle_defense(diagram, bundle["rectangle_defense"])
        elif "defense_plans" in defenses:
            verify_plans(diagram, bundle["defense_plans"])
        else:
            from go_safe_reply import verify_replies

            table = assignments_from_json(board, bundle.get("reply_certificate"))
            if not verify_replies(diagram, table):
                raise ValueError("The forced life responses failed verification.")
        return {"valid": True, "claims_verified": 1, "message": "Verified life with a response after the attack."}
    if defenses:
        raise ValueError("Only forced life can include a defense certificate.")
    if status == "FORCED_CAPTURE":
        required = {"rule", "area", "support"}
        if (isinstance(capture, dict) and isinstance(capture.get("rule"), str)
                and capture["rule"] in PAIRED_RULES):
            required.add("pairs")
        if (moves or goal != "live" or not isinstance(capture, dict)
                or set(capture) != required or not isinstance(capture["rule"], str)):
            raise ValueError("Forced capture requires a defender-to-play certificate and no moves.")
        area = points_from_json(board, capture["area"])
        support = certificate_from_json(board, capture["support"])
        pairs = assignments_from_json(board, capture["pairs"]) if "pairs" in capture else ()
        if capture_rule(diagram, area, support, pairs) != capture["rule"]:
            raise ValueError("The forced capture certificate failed verification.")
        return {"valid": True, "claims_verified": 1, "message": "Verified forced capture even with the defender to play."}
    if capture is not None:
        raise ValueError("Only forced capture can include a capture certificate.")
    if status == "UNRESOLVED":
        if moves:
            raise ValueError("An unresolved result cannot claim winning moves.")
        return {"valid": True, "claims_verified": 0, "message": "No winning claim was submitted. The outcome remains unresolved."}
    if status == "TARGET_ALREADY_ALIVE":
        certificate = certificate_from_json(board, bundle.get("life_certificate_now"))
        if moves or certificate is None or certificate.color != board.cells[min(diagram.target)]:
            raise ValueError("Invalid already-alive proof.")
        if diagram.target not in certificate.chains or not verify_certificate(board, certificate):
            raise ValueError("The current life certificate failed verification.")
        return {"valid": True, "claims_verified": 1, "message": "Verified the target's current life certificate."}
    if not moves:
        raise ValueError("Winning status requires at least one matching move proof.")
    seen = set()
    for value in moves:
        if not isinstance(value, dict) or not isinstance(value.get("rule"), str) or value["rule"] not in RULE_REASONS:
            raise ValueError("Unknown move rule.")
        rule = value["rule"]
        if status != STRATEGY_STATUS.get(rule, f"PROVEN_{goal.upper()}_MOVE"):
            raise ValueError("The result status does not match the rule's guarantee.")
        allowed = {"move", "rule", "reason", "eyespace", "life_certificate_after_move", "support_certificate_before_move"}
        if value["rule"] in PAIR_RULES:
            allowed.add("pairs")
        if rule == "three-gates":
            allowed.add("finishes")
        if rule == "four-gates":
            allowed.add("anchors")
        if rule == "strip-life":
            allowed.add("strips")
        if rule in {"rectangle-life", "rectangle-response", "three-sides",
                    "diagonal-life", "flank-life", "bridge-life"}:
            allowed.add("frame")
        if rule == "pair-life":
            allowed.add("eye_pairs")
        if set(value) - allowed:
            raise ValueError("Unknown field in move proof.")
        point = point_from_json(board, value.get("move"))
        if point in seen:
            raise ValueError("Duplicate winning move.")
        seen.add(point)
        proof = MoveProof(value["rule"], point, goal,
            points_from_json(board, value.get("eyespace")),
            certificate_from_json(board, value.get("life_certificate_after_move")),
            certificate_from_json(board, value.get("support_certificate_before_move")),
            pairs=assignments_from_json(board, value.get("pairs")) if value["rule"] in PAIR_RULES else (),
            finishes=assignments_from_json(board, value.get("finishes")) if rule == "three-gates" else (),
            anchors=anchors_from_json(board, value.get("anchors")) if rule == "four-gates" else (),
            strips=strips_from_json(board, value.get("strips")) if rule == "strip-life" else (),
            frame=frame_from_json(board, value.get("frame")) if "frame" in allowed else None,
            links=links_from_json(board, value.get("eye_pairs")) if rule == "pair-life" else ())
        _validate_witness_fields(diagram, proof)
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
    suggested_target: frozenset[int] = frozenset()


def marked_chain(board: Board, triangles: list[str]) -> frozenset[int]:
    """Suggest a target only if every triangle belongs to one stone chain."""
    points = sgf_points(triangles, board.size)
    if not points or board.cells[min(points)] == ".":
        return frozenset()
    chain = board.component(min(points))
    return chain if points <= chain else frozenset()


def load_sgf(source: str, node: int | str = 0, variation: tuple[int, ...] = ()) -> LoadedPosition:
    """Load the root, a recorded position, or the setup preceding the first move."""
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
    if node not in ("last", "setup") and (type(node) is not int or node < 0):
        raise ValueError("SGF node must be a nonnegative index, 'setup', or 'last'.")
    if any(type(v) is not int or v < 0 for v in variation):
        raise ValueError("Variation indices must be nonnegative integers.")
    to_play, ko = "X", None
    handicap_seen = player_set = False
    forbidden: set[str] = set()
    warnings = []
    triangles = []
    current, index, branch = root, 0, 0
    while True:
        properties = current.properties
        if "RU" in properties:
            warnings.append("The solver uses no suicide and positional superko regardless of the SGF rules label.")
        unknown = sorted(set(properties) - KNOWN_SGF_PROPERTIES)
        if unknown:
            warnings.append("Ignored unknown SGF properties: " + ", ".join(unknown) + ".")
        if index and any(k in properties for k in ("SZ", "GM", "FF", "CA")):
            raise ValueError("SGF root properties cannot be changed along a selected line.")
        if "HA" in properties:
            if handicap_seen or forbidden:
                raise ValueError("An SGF handicap may be specified only once, before play begins.")
            try:
                handicap = int(scalar(properties, "HA", "0"))
            except ValueError:
                raise ValueError("Invalid SGF handicap.") from None
            if handicap == 1 or handicap < 0:
                raise ValueError("An SGF handicap must be zero or at least two.")
            handicap_seen = True
            if not player_set and handicap >= 2:
                to_play = "O"
        edits = any(k in properties for k in ("AB", "AW", "AE"))
        moves = [k for k in ("B", "W") if k in properties]
        if len(moves) > 1 or (moves and (edits or "PL" in properties)):
            raise ValueError("SGF setup and move properties cannot share a node, nor can B and W.")
        if node == "setup" and moves:
            raise ValueError("The SGF root already contains a move. Use --node 0 to load it.")
        if edits:
            if forbidden:
                raise ValueError(f"SGF node {index} edits stones after play began. Export it as a fresh puzzle.")
            occupied: set[int] = set()
            cells = list(board.cells)
            for prop, color in (("AB", "X"), ("AW", "O"), ("AE", ".")):
                points = sgf_points(properties.get(prop, []), board.size)
                if points & occupied:
                    raise ValueError(f"Conflicting SGF setup properties at node {index}.")
                occupied.update(points)
                for point in points:
                    cells[point] = color
            # A setup may temporarily have no liberties until a later AE edit.
            # Validate the assembled position before play or at the chosen node.
            board = Board(board.size, "".join(cells))
        if node != "setup" or edits or "TR" in properties:
            triangles = properties.get("TR", [])
        if "PL" in properties:
            player_set = True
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
            board.validate()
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
        if index == node or (node in ("last", "setup") and not current.children):
            break
        if not current.children:
            raise ValueError(f"SGF selected line ends at node {index}, before requested node {node}.")
        # A fork containing only moves belongs to the recorded solution. Do not
        # select a variation or infer the player from any of its children.
        if node == "setup" and all("B" in child.properties or "W" in child.properties
                                   for child in current.children):
            break
        selected = 0
        if len(current.children) > 1:
            if branch < len(variation):
                selected = variation[branch]
                branch += 1
            else:
                warnings.append("Selected the first child at an SGF fork; use --variation to choose another.")
        if selected >= len(current.children):
            raise ValueError("SGF variation index is outside the available children.")
        child = current.children[selected]
        if node == "setup" and ("B" in child.properties or "W" in child.properties):
            break
        current = child
        index += 1
    if branch < len(variation):
        raise ValueError("The variation path has indices beyond the selected SGF node.")
    if forbidden:
        warnings.append("Recorded history is retained; non-immediate kill theorems may remain unresolved.")
    diagram = Diagram(board, to_play=to_play, ko=ko, forbidden=frozenset(forbidden))
    try:
        target = marked_chain(board, triangles)
    except ValueError as error:
        warnings.append(f"Ignored invalid SGF triangle marks. {error}")
        target = frozenset()
    return LoadedPosition(diagram, tuple(dict.fromkeys(warnings)), target)


def load_position(path: Path, node: int | str = 0, variation: tuple[int, ...] = ()) -> LoadedPosition:
    source = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".sgf" or source.lstrip().startswith("("):
        return load_sgf(source, node, variation)
    if node != 0 or variation:
        raise ValueError("--node and --variation require an SGF input.")
    return LoadedPosition(Diagram(Board.parse(source)))


def eye_instructions(links: list[list[str]]) -> list[str]:
    """Use the same pair numbers in the text and on the SGF board."""
    guide = ("After an attack in an untouched pair take its mate. "
             "Otherwise choose one point of any untouched pair.")
    return [guide] + [f"Pair {i} joins {a} and {b}." for i, (a, b) in enumerate(links, 1)]


def rectangle_instructions(defense: dict) -> list[str]:
    """Give one reply per sector, plus a default when the outer band stays clear."""
    sectors = defense["sectors"]
    if "diagonal" in sectors[0]:
        lines = []
        for s in sectors:
            a, b = s["diagonal"]["reserve"]
            lines.append(f"After {s['from']} or {s['to']}, defend at {s['response']}. "
                         f"Keep {a} and {b} in reserve.")
        lines.append(f"After a pass or a play elsewhere, defend at {sectors[0]['response']}. "
                     "Follow the diagonal strategy in DIAGONAL.md.")
        return lines
    lines = [
        f"If the attack is in the rectangle from {s['from']} to {s['to']}, respond at {s['response']}."
        for s in sectors
    ]
    lines.append(f"After a pass or a play elsewhere, respond at {sectors[0]['response']}.")
    return lines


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

    def eye_labels(links: list[list[str]]) -> str:
        return "LB" + "".join(f"[{coord(board.point(p))}:{i}]"
                              for i, pair in enumerate(links, 1) for p in pair)

    def pair_instructions(record: dict) -> str:
        return "".join(f" Reach {point} via {' or '.join(ports)}." for point, ports in record.get("pairs", {}).items())

    message = report["status"] + ". " + (report.get("capture_reason") or "Target stones are marked.")
    message += pair_instructions(report.get("capture_certificate") or {})
    if report.get("eye_pairs"):
        properties += eye_labels(report["eye_pairs"])
        message += " " + " ".join(eye_instructions(report["eye_pairs"]))
    if report.get("defense_plans"):
        message += " " + DEFENSE_GUIDE
        for plan in report["defense_plans"]:
            message += " " + " ".join(plan_instructions(plan))
    if report.get("rectangle_defense"):
        defense = report["rectangle_defense"]
        replies = dict.fromkeys(s["response"] for s in defense["sectors"])
        properties += "SQ" + "".join(f"[{coord(board.point(p))}]" for p in replies)
        message += " Squares mark the defensive replies. " + " ".join(rectangle_instructions(defense))
        if "diagonal" not in defense["sectors"][0]:
            message += " See FIRST_ATTACK.md."
    if report.get("reply_certificate"):
        table = report["reply_certificate"]
        properties += "SQ" + "".join(f"[{coord(board.point(p))}]" for p in table)
        message += " After the attack, the defender takes an empty marked point."
        for p, options in table.items():
            message += f" After {p}, finish at {' or '.join(options)}." if options else f" {p} secures two eyes."
    properties += "C[" + escape(message) + "]"
    variants = []
    for move in report["moves"]:
        color = "B" if diagram.to_play == "X" else "W"
        point = coord(board.point(move["move"]))
        comment = move["rule"] + " · " + move["reason"]
        comment += pair_instructions(move)
        marks = ""
        if move.get("eye_pairs"):
            marks = eye_labels(move["eye_pairs"])
            comment += " " + " ".join(eye_instructions(move["eye_pairs"]))
        if move["rule"] in MIAI_RULES or move["rule"] in {"three-gates", "four-gates"}:
            comment += " Response points · " + ", ".join(move["eyespace"])
            marks = "SQ" + "".join(f"[{coord(board.point(p))}]" for p in move["eyespace"])
        for y, options in move.get("finishes", {}).items():
            comment += f" After {y}, finish at {' or '.join(options)}."
        for y, anchors in move.get("anchors", {}).items():
            for a, options in anchors.items():
                comment += f" After {y}, connect at {a}, then finish at {' or '.join(options)}."
        for i, strip in enumerate(move.get("strips", [])):
            name = f"Reserve {i}" if i else "First strip"
            comment += f" {name} · edge {' '.join(strip['edge'])} · backing {' '.join(strip['backing'])}."
        if move.get("frame"):
            origin, end, across = move["frame"]
            guide = "FIRST_ATTACK.md" if move["rule"] == "rectangle-response" else "RECTANGLES.md"
            shape = "Rectangle"
            if move["rule"] == "three-sides":
                shape, guide = "Three sides", "THREE_SIDES.md"
            if move["rule"] == "diagonal-life":
                shape, guide = "Diagonal", "DIAGONAL.md"
            if move["rule"] == "flank-life":
                shape, guide = "Flank", "FLANK.md"
            if move["rule"] == "bridge-life":
                shape, guide = "Bridge", "BRIDGE.md"
            comment += f" {shape} from {origin} toward {end}, across to {across}. See {guide}."
            marks = "SQ" + "".join(f"[{coord(board.point(p))}]" for p in move["frame"])
        variants.append(f"(;{color}[{point}]{marks}C[{escape(comment)}])")
    return "(;" + properties + "".join(variants) + ")\n"
