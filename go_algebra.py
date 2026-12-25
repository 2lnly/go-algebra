"""Search-free Go rules, symmetry, and checkable life/death move certificates.

Python standard library only. This is a partial rule engine, not a general tsumego
solver. It derives moves from structural rules and verifies one proposed move at
a time; it never explores replies. Unresolved does not mean dead.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

VERSION = "0.2.0"


COLUMNS = "ABCDEFGHJKLMNOPQRSTUVWXYZ"
SYMMETRIES = (
    "identity", "rotate 90", "rotate 180", "rotate 270",
    "reflect", "reflect + rotate 90", "reflect + rotate 180",
    "reflect + rotate 270",
)


@lru_cache(maxsize=25)
def adjacency(size: int) -> tuple[tuple[int, ...], ...]:
    return tuple(
        tuple(
            rr * size + cc
            for rr, cc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
            if 0 <= rr < size and 0 <= cc < size
        )
        for r in range(size) for c in range(size)
    )


@dataclass(frozen=True)
class Board:
    size: int
    cells: str

    def __post_init__(self) -> None:
        if type(self.size) is not int or not isinstance(self.cells, str):
            raise ValueError("Board size must be an integer and cells must be text.")
        if not 2 <= self.size <= 25 or len(self.cells) != self.size**2:
            raise ValueError("Use a square board with 2 to 25 rows.")
        if set(self.cells) - set(".XO"):
            raise ValueError("Use X for Black, O for White, and . for empty.")

    @classmethod
    def parse(cls, text: str) -> Board:
        rows = ["".join(row.split()) for row in text.splitlines() if row.strip()]
        if not rows or any(len(row) != len(rows) for row in rows):
            raise ValueError("Each row must have the same length as the number of rows.")
        board = cls(len(rows), "".join(rows))
        board.validate()
        return board

    def validate(self) -> None:
        if any(not chain.liberties for chain in self.chains()):
            raise ValueError("Invalid setup: a stone chain has zero liberties.")

    def rows(self) -> list[str]:
        return [self.cells[p:p+self.size] for p in range(0, len(self.cells), self.size)]

    def component(self, start: int) -> frozenset[int]:
        if type(start) is not int or not 0 <= start < len(self.cells):
            raise ValueError("Point is outside the board.")
        found, pending = {start}, [start]
        while pending:
            for point in adjacency(self.size)[pending.pop()]:
                if point not in found and self.cells[point] == self.cells[start]:
                    found.add(point)
                    pending.append(point)
        return frozenset(found)

    def boundary(self, points: frozenset[int]) -> frozenset[int]:
        return frozenset(
            neighbor for point in points for neighbor in adjacency(self.size)[point]
            if neighbor not in points
        )

    @lru_cache(maxsize=512)
    def components(self, symbols: str) -> tuple[frozenset[int], ...]:
        visited: set[int] = set()
        result = []
        for point, symbol in enumerate(self.cells):
            if symbol in symbols and point not in visited:
                component = self.component(point)
                visited.update(component)
                result.append(component)
        return tuple(result)

    @lru_cache(maxsize=256)
    def chains(self) -> tuple[Chain, ...]:
        return tuple(
            Chain(
                self.cells[min(stones)], stones,
                frozenset(p for p in self.boundary(stones) if self.cells[p] == "."),
            )
            for stones in self.components("XO")
        )

    @lru_cache(maxsize=512)
    def regions(self, color: str) -> tuple[frozenset[int], ...]:
        """Components of everything except this color, including enemy stones."""
        if color not in ("X", "O"):
            raise ValueError("Color must be X or O.")
        remaining = {p for p, cell in enumerate(self.cells) if cell != color}
        regions = []
        while remaining:
            start = min(remaining)
            region, pending = {start}, [start]
            remaining.remove(start)
            while pending:
                for point in adjacency(self.size)[pending.pop()]:
                    if point in remaining:
                        remaining.remove(point)
                        region.add(point)
                        pending.append(point)
            regions.append(frozenset(region))
        return tuple(regions)

    def empty_in(self, region: frozenset[int]) -> frozenset[int]:
        return frozenset(p for p in region if self.cells[p] == ".")

    def coord(self, point: int) -> str:
        if type(point) is not int or not 0 <= point < self.size**2:
            raise ValueError("Point is outside the board.")
        row, col = divmod(point, self.size)
        return f"{COLUMNS[col]}{self.size - row}"

    def point(self, coordinate: str) -> int:
        if not isinstance(coordinate, str):
            raise ValueError("Coordinates must be text, for example C4.")
        coordinate = coordinate.strip().upper()
        try:
            col = COLUMNS.index(coordinate[0])
            row = self.size - int(coordinate[1:])
        except (ValueError, IndexError):
            raise ValueError(f"Invalid coordinate: {coordinate!r}.") from None
        if not (0 <= row < self.size and 0 <= col < self.size):
            raise ValueError(f"Coordinate {coordinate} is outside this board.")
        return row * self.size + col

    def render(self) -> str:
        rows = [
            f"{self.size - row:2}  " + " ".join(self.cells[row*self.size:(row+1)*self.size])
            for row in range(self.size)
        ]
        return "\n".join(rows + ["    " + " ".join(COLUMNS[:self.size])])


@dataclass(frozen=True)
class Chain:
    color: str
    stones: frozenset[int]
    liberties: frozenset[int]


@dataclass(frozen=True)
class Certificate:
    color: str
    chains: tuple[frozenset[int], ...]
    regions: tuple[frozenset[int], ...]


def certify_life(board: Board, color: str) -> tuple[Certificate, tuple[int, ...]]:
    """Benson elimination over color-enclosed regions, including enemy stones.

    Each round removes chains lacking two vital regions, then regions whose
    boundary is no longer supported. This examines one board, never future moves.
    Every empty point of a vital region must be a liberty of its chain.
    Failure is not a proof of death or of absence of tactical life.
    """
    if color not in ("X", "O"):
        raise ValueError("Color must be X or O.")
    chains = board.chains()
    chain_at = {point: i for i, chain in enumerate(chains) for point in chain.stones}
    remaining = {i for i, chain in enumerate(chains) if chain.color == color}
    regions = []
    for region in board.regions(color):
        boundary = {chain_at[p] for p in board.boundary(region)}
        empty = board.empty_in(region)
        if empty and boundary and boundary <= remaining:
            vital = {i for i in boundary if empty <= chains[i].liberties}
            regions.append((region, boundary, vital))

    removed_per_round = []
    while True:
        removed = {
            i for i in remaining
            if sum(i in vital for _, _, vital in regions) < 2
        }
        if not removed:
            break
        removed_per_round.append(len(removed))
        remaining -= removed
        regions = [r for r in regions if r[1] <= remaining]

    certificate = Certificate(
        color,
        tuple(chains[i].stones for i in sorted(remaining)),
        tuple(region for region, _, vital in regions if vital & remaining),
    )
    return certificate, tuple(removed_per_round)


def verify_certificate(board: Board, certificate: Certificate) -> bool:
    """Check the claimed structural witness without running the eliminator."""
    if certificate.color not in ("X", "O") or not certificate.chains:
        return False
    if len(set(certificate.chains)) != len(certificate.chains):
        return False
    if len(set(certificate.regions)) != len(certificate.regions):
        return False
    actual_chains = {
        c.stones: c for c in board.chains() if c.color == certificate.color
    }
    if any(stones not in actual_chains for stones in certificate.chains):
        return False
    enclosed_regions = set(board.regions(certificate.color))
    supported_stones = frozenset().union(*certificate.chains)
    for region in certificate.regions:
        if region not in enclosed_regions or not board.empty_in(region):
            return False
        boundary = board.boundary(region)
        if not boundary or not boundary <= supported_stones:
            return False
    return all(
        sum(board.empty_in(region) <= actual_chains[stones].liberties for region in certificate.regions) >= 2
        for stones in certificate.chains
    )


@lru_cache(maxsize=200)
def permutation(size: int, symmetry: int) -> tuple[int, ...]:
    """D4 action: optional left/right reflection followed by clockwise turns."""
    if symmetry not in range(8):
        raise ValueError("A D4 symmetry is indexed from 0 through 7.")
    result = []
    for point in range(size**2):
        row, col = divmod(point, size)
        if symmetry >= 4:
            col = size - 1 - col
        for _ in range(symmetry % 4):
            row, col = col, size - 1 - row
        result.append(row * size + col)
    return tuple(result)


@dataclass(frozen=True)
class Diagram:
    board: Board
    target: frozenset[int] = frozenset()
    to_play: str = "X"
    ko: int | None = None
    forbidden: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        self.board.validate()
        if not isinstance(self.target, frozenset) or any(type(p) is not int for p in self.target):
            raise ValueError("Target must be a frozenset of integer board points.")
        if not isinstance(self.forbidden, frozenset):
            raise ValueError("Forbidden history must be an immutable set of board strings.")
        if self.to_play not in ("X", "O"):
            raise ValueError("Side to play must be X or O.")
        if self.ko is not None and (
            type(self.ko) is not int or not 0 <= self.ko < self.board.size**2 or self.board.cells[self.ko] != "."
        ):
            raise ValueError("The ko point must be an empty point on this board.")
        for cells in self.forbidden:
            Board(self.board.size, cells)
        if self.target:
            if any(p < 0 or p >= self.board.size**2 for p in self.target):
                raise ValueError("Target is outside the board.")
            point = min(self.target)
            if self.board.cells[point] == "." or self.target != self.board.component(point):
                raise ValueError("Target must mark one complete stone chain.")

    def transformed(self, symmetry: int) -> Diagram:
        mapping = permutation(self.board.size, symmetry)
        def transform_cells(source: str) -> str:
            cells = ["."] * len(source)
            for old, new in enumerate(mapping):
                cells[new] = source[old]
            return "".join(cells)
        return Diagram(
            Board(self.board.size, transform_cells(self.board.cells)),
            frozenset(mapping[p] for p in self.target), self.to_play,
            None if self.ko is None else mapping[self.ko],
            frozenset(transform_cells(cells) for cells in self.forbidden),
        )

    def key(self) -> tuple:
        return (
            self.board.cells, tuple(sorted(self.target)), self.to_play,
            -1 if self.ko is None else self.ko, tuple(sorted(self.forbidden)),
        )

    def canonical_key(self) -> tuple:
        return min(self.transformed(g).key() for g in range(8))

    def symmetry_report(self) -> dict:
        orbit = {self.transformed(g).key() for g in range(8)}
        stabilizer = [g for g in range(8) if self.transformed(g) == self]
        return {
            "group": "D4 (order 8)",
            "distinct_orientations": len(orbit),
            "stabilizer_size": len(stabilizer),
            "stabilizer": [SYMMETRIES[g] for g in stabilizer],
            "canonical_key": self.canonical_key(),
        }


def play_once(diagram: Diagram, move: int) -> Board:
    """Verify a specified move, not generate moves or explore continuations.

    Capture is simultaneous, before the suicide check. `forbidden` contains
    positions barred by positional superko; `ko` is an immediate ko restriction.
    """
    board, color = diagram.board, diagram.to_play
    if type(move) is not int or not 0 <= move < board.size**2 or board.cells[move] != ".":
        raise ValueError("The proposed move must be on an empty board point.")
    if move == diagram.ko:
        raise ValueError("The proposed move is prohibited by ko.")
    cells = list(board.cells)
    cells[move] = color
    for chain in board.chains():
        if chain.color != color and chain.liberties == frozenset({move}):
            for point in chain.stones:
                cells[point] = "."
    after = Board(board.size, "".join(cells))
    own_chain = after.component(move)
    if not any(after.cells[p] == "." for p in after.boundary(own_chain)):
        raise ValueError("The proposed move is suicide.")
    if after.cells in diagram.forbidden:
        raise ValueError("The proposed move repeats a supplied forbidden position.")
    return after


def cut_vertices(board: Board, region: frozenset[int]) -> frozenset[int]:
    """Tarjan articulation points of an empty-region graph, in O(V + E).

    This traverses intersections in the current board, not a tree of game moves.
    """
    discovered: dict[int, int] = {}
    low: dict[int, int] = {}
    result: set[int] = set()

    def visit(point: int, parent: int | None) -> None:
        discovered[point] = low[point] = len(discovered)
        children = 0
        for neighbor in adjacency(board.size)[point]:
            if neighbor not in region or neighbor == parent:
                continue
            if neighbor in discovered:
                low[point] = min(low[point], discovered[neighbor])
            else:
                children += 1
                visit(neighbor, point)
                low[point] = min(low[point], low[neighbor])
                if parent is not None and low[neighbor] >= discovered[point]:
                    result.add(point)
        if parent is None and children > 1:
            result.add(point)

    for point in sorted(region):
        if point not in discovered:
            visit(point, None)
    return frozenset(result)


@dataclass(frozen=True)
class MoveProof:
    rule: str
    move: int
    goal: str
    eyespace: frozenset[int] = frozenset()
    life: Certificate | None = None
    support: Certificate | None = None


@dataclass(frozen=True)
class Recommendation:
    status: str
    goal: str
    moves: tuple[MoveProof, ...]
    candidates_checked: int = 0
    rejected: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()
    symmetry_reused: int = 0


def transform_move_proof(proof: MoveProof, size: int, symmetry: int) -> MoveProof:
    """Transport a witness through a board symmetry, without applying a move."""
    mapping = permutation(size, symmetry)
    def points(source: frozenset[int]) -> frozenset[int]:
        return frozenset(mapping[p] for p in source)
    def certificate(source: Certificate | None) -> Certificate | None:
        if source is None:
            return None
        return Certificate(source.color, tuple(points(c) for c in source.chains), tuple(points(r) for r in source.regions))
    return MoveProof(proof.rule, mapping[proof.move], proof.goal, points(proof.eyespace), certificate(proof.life), certificate(proof.support))


def target_chain(diagram: Diagram) -> Chain:
    if not diagram.target:
        raise ValueError("Select a target chain with --target, for example --target A5.")
    return next(c for c in diagram.board.chains() if c.stones == diagram.target)


def star_center(board: Board, region: frozenset[int]) -> int | None:
    """Recognize K1,k for k = 2, 3, 4 directly from adjacency."""
    if len(region) not in (3, 4, 5):
        return None
    for center in sorted(region):
        leaves = region - {center}
        if set(adjacency(board.size)[center]) & region != leaves:
            continue
        if all(set(adjacency(board.size)[p]) & region == {center} for p in leaves):
            return center
    return None


def sealed_chamber(diagram: Diagram, region: frozenset[int], support: Certificate | None) -> bool:
    """Check a closed capture problem and the pass-life of its outside wall."""
    board, target = diagram.board, target_chain(diagram)
    # The finite nakade argument assumes a fresh local game. Arbitrary past
    # positions could forbid a later capturing move, not just today's move.
    # Live certificates and immediate captures can still honor such history.
    if diagram.forbidden:
        return False
    if region not in board.regions(target.color) or not target.liberties <= region:
        return False
    if not board.boundary(region) <= target.stones:
        return False
    outside_stones = board.boundary(target.stones) - region
    if not outside_stones:
        return True
    if support is None or support.color != diagram.to_play or not verify_certificate(board, support):
        return False
    return outside_stones <= frozenset().union(*support.chains)


def sealed_star(
    diagram: Diagram, region: frozenset[int], center: int, support: Certificate | None,
) -> bool:
    return (
        region in diagram.board.components(".")
        and star_center(diagram.board, region) == center
        and region - {center} <= target_chain(diagram).liberties
        and sealed_chamber(diagram, region, support)
    )


def compact_nakade(diagram: Diagram, proof: MoveProof) -> bool:
    board, target, region = diagram.board, target_chain(diagram), proof.eyespace
    if not sealed_chamber(diagram, region, proof.support) or proof.move not in region:
        return False
    if not board.empty_in(region) <= target.liberties:
        return False
    if proof.rule == "small-nakade":
        return 1 <= len(region) <= 2
    if proof.rule == "square-nakade":
        return len(region) == 4 and board.empty_in(region) == region and all(
            len(set(adjacency(board.size)[p]) & region) == 2 for p in region
        )
    if proof.rule == "finish-nakade":
        center = star_center(board, region)
        return center is not None and board.cells[center] == diagram.to_play
    return False


def capture_candidates(diagram: Diagram) -> frozenset[int]:
    target, board = target_chain(diagram), diagram.board
    boundary = board.boundary(target.stones)
    return frozenset(
        next(iter(chain.liberties)) for chain in board.chains()
        if chain.color != target.color and len(chain.liberties) == 1
        and (bool(chain.stones & boundary) or bool(chain.liberties & target.liberties))
    )


def verify_move_proof(diagram: Diagram, proof: MoveProof) -> bool:
    """Check rule hypotheses and its witness; never examine an opponent reply."""
    try:
        target = target_chain(diagram)
        if proof.goal != ("live" if target.color == diagram.to_play else "kill"):
            return False
        after = play_once(diagram, proof.move)
        if proof.goal == "kill":
            if proof.rule == "last-liberty":
                return target.liberties == {proof.move} and all(
                    after.cells[p] == "." for p in target.stones
                )
            if proof.rule == "star-nakade":
                return sealed_star(diagram, proof.eyespace, proof.move, proof.support)
            return compact_nakade(diagram, proof)
        if proof.life is None or proof.life.color != target.color:
            return False
        if not verify_certificate(after, proof.life):
            return False
        if after.component(min(target.stones)) not in proof.life.chains:
            return False
        if proof.rule == "split-eyespace":
            return (
                proof.eyespace in diagram.board.regions(target.color)
                and bool(diagram.board.boundary(proof.eyespace) & target.stones)
                and proof.move in cut_vertices(diagram.board, proof.eyespace)
            )
        if proof.rule == "capture-to-live":
            return proof.move in capture_candidates(diagram)
        if proof.rule == "join-chains":
            return proof.move in target.liberties and any(
                c.color == target.color and c.stones != target.stones and proof.move in c.liberties
                for c in diagram.board.chains()
            )
        if proof.rule == "connect-to-life":
            support = proof.support
            if support is None or support.color != target.color:
                return False
            if not verify_certificate(diagram.board, support):
                return False
            if proof.move not in target.liberties or any(proof.move in r for r in support.regions):
                return False
            return any(
                stones != target.stones and proof.move in diagram.board.boundary(stones)
                for stones in support.chains
            )
        return False
    except (ValueError, StopIteration):
        return False


def find_moves(diagram: Diagram) -> Recommendation:
    """Derive candidate moves from graph rules, then check certificates.

    No legal-move enumeration, minimax, rollouts, or recursive move application.
    Multiple structural candidates may be independently checked one move deep.
    """
    board, target = diagram.board, target_chain(diagram)
    goal = "live" if target.color == diagram.to_play else "kill"
    friendly, _ = certify_life(board, target.color)
    if target.stones in friendly.chains:
        return Recommendation("TARGET_ALREADY_ALIVE", goal, ())
    candidates: list[MoveProof] = []
    regions = board.regions(target.color)
    if goal == "live":
        for region in regions:
            if board.boundary(region) & target.stones:
                candidates.extend(
                    MoveProof("split-eyespace", point, goal, eyespace=region)
                    for point in sorted(cut_vertices(board, region))
                    if board.cells[point] == "."
                )
        protected = frozenset().union(*friendly.regions)
        connections = {
            point for stones in friendly.chains
            for point in board.boundary(stones) & target.liberties
            if point not in protected
        }
        candidates.extend(
            MoveProof("connect-to-life", point, goal, support=friendly)
            for point in sorted(connections)
        )
        joins = {
            point for chain in board.chains()
            if chain.color == target.color and chain.stones != target.stones
            for point in chain.liberties & target.liberties
        }
        candidates.extend(MoveProof("join-chains", p, goal) for p in sorted(joins - connections))
        candidates.extend(MoveProof("capture-to-live", p, goal) for p in sorted(capture_candidates(diagram)))
    else:
        if len(target.liberties) == 1:
            candidates.append(MoveProof("last-liberty", next(iter(target.liberties)), goal))
        enemy_life, _ = certify_life(board, diagram.to_play)
        for region in regions:
            center = star_center(board, region)
            if center is not None and sealed_star(diagram, region, center, enemy_life):
                candidates.append(MoveProof(
                    "star-nakade", center, goal, eyespace=region, support=enemy_life,
                ))
            if sealed_chamber(diagram, region, enemy_life):
                points = sorted(board.empty_in(region))
                for rule in ("small-nakade", "square-nakade", "finish-nakade"):
                    if points and compact_nakade(diagram, MoveProof(rule, points[0], goal, region, support=enemy_life)):
                        candidates.extend(MoveProof(rule, p, goal, region, support=enemy_life) for p in points)
    accepted, rejected = [], []
    successful_moves: set[int] = set()
    checked = 0
    reused = 0
    stabilizer = [g for g in range(8) if diagram.transformed(g) == diagram] if len(candidates) > 1 else [0]
    for candidate in candidates:
        if candidate.move in successful_moves:
            continue
        checked += 1
        try:
            after = play_once(diagram, candidate.move)
            if goal == "live":
                life, _ = certify_life(after, target.color)
                candidate = MoveProof(
                    candidate.rule, candidate.move, candidate.goal,
                    candidate.eyespace, life, candidate.support,
                )
            if verify_move_proof(diagram, candidate):
                for symmetry in stabilizer:
                    equivalent = transform_move_proof(candidate, board.size, symmetry)
                    if equivalent.move not in successful_moves:
                        accepted.append(equivalent)
                        successful_moves.add(equivalent.move)
                        reused += equivalent.move != candidate.move
            else:
                rejected.append(f"{board.coord(candidate.move)}: no verified {goal} certificate.")
        except ValueError as error:
            rejected.append(f"{board.coord(candidate.move)}: {error}")
    status = f"PROVEN_{goal.upper()}_MOVE" if accepted else "UNRESOLVED"
    notes = []
    if not accepted:
        notes.append("No implemented structural rule produced a verified winning move.")
        if goal == "kill":
            if diagram.forbidden:
                notes.append("Non-immediate kill theorems are disabled by supplied repetition history.")
            notes.append("A kill theorem needs a supported sealed shape, no outside liberties, and a proved-alive outside wall.")
        else:
            notes.append("A living move must yield a pass-life certificate; moves requiring later replies remain unresolved.")
    return Recommendation(status, goal, tuple(sorted(accepted, key=lambda p: p.move)), checked, tuple(dict.fromkeys(rejected)), tuple(notes), reused)


RULE_REASONS = {
    "split-eyespace": "A cut vertex splits a color-enclosed region, possibly containing invaders; the resulting target has a verified life certificate.",
    "connect-to-life": "This joins the target to a proved-alive chain without filling its supporting regions; life is verified after the move.",
    "last-liberty": "This occupies the target's only liberty and legally captures it immediately.",
    "star-nakade": "This is the center of a sealed K1,k eyespace (2 <= k <= 4); the target cannot escape or capture its surrounding opponent chains, so the star-nakade theorem applies.",
    "join-chains": "Joining the target to another friendly chain combines their support into a verified life certificate.",
    "capture-to-live": "Capturing a neighboring chain in atari creates a verified life certificate for the target.",
    "small-nakade": "A sealed one- or two-point chamber cannot make two eyes; filling it forces capture under the small-eye theorem.",
    "square-nakade": "A sealed square-four eyespace satisfies the cycle-four capture theorem; every corner is a killing move.",
    "finish-nakade": "The attacker already occupies the center of a sealed star; filling a leaf advances its decreasing-size capture strategy.",
}


def move_report(diagram: Diagram) -> dict:
    from go_formats import SCHEMA, position_to_json

    recommendation = find_moves(diagram)
    board = diagram.board

    def coordinates(points: frozenset[int]) -> list[str]:
        return [board.coord(p) for p in sorted(points)]

    def certificate_json(certificate: Certificate | None) -> dict | None:
        if certificate is None:
            return None
        return {
            "color": certificate.color,
            "chains": [coordinates(c) for c in certificate.chains],
            "regions": [coordinates(r) for r in certificate.regions],
        }

    return {
        "schema": SCHEMA,
        "engine_version": VERSION,
        "position": position_to_json(diagram),
        "status": recommendation.status,
        "goal": recommendation.goal,
        "to_play": "Black" if diagram.to_play == "X" else "White",
        "target": coordinates(diagram.target),
        "life_certificate_now": certificate_json(certify_life(board, board.cells[min(diagram.target)])[0])
            if recommendation.status == "TARGET_ALREADY_ALIVE" else None,
        "method": "Graph rules and single-move certificate checks; no move-sequence search",
        "candidates_checked": recommendation.candidates_checked,
        "symmetry_moves_reused": recommendation.symmetry_reused,
        "maximum_move_sequence_checked": 1 if recommendation.candidates_checked else 0,
        "assumptions": [
            "No suicide; the diagram is the entire board.",
            "Standalone starting position unless ko or forbidden history is supplied.",
            "Kill means force capture of this target, not win the whole game.",
        ],
        "moves": [
            {
                "move": board.coord(proof.move),
                "rule": proof.rule,
                "reason": RULE_REASONS[proof.rule],
                "eyespace": coordinates(proof.eyespace),
                "life_certificate_after_move": certificate_json(proof.life),
                "support_certificate_before_move": certificate_json(proof.support),
            }
            for proof in recommendation.moves
        ],
        "rejected_candidates": list(recommendation.rejected),
        "notes": list(recommendation.notes),
        "unresolved_means": "No applicable verified rule, not a proof that the objective is impossible.",
    }


def print_moves(diagram: Diagram, report: dict | None = None) -> None:
    report = move_report(diagram) if report is None else report
    print(diagram.board.render())
    print(f"\n{report['to_play']} to {report['goal']}: {report['status']}")
    for proof in report["moves"]:
        print(f"  Play {proof['move']} [{proof['rule']}]")
        print(f"    {proof['reason']}")
    for reason in report["rejected_candidates"]:
        print(f"  Rejected: {reason}")
    if report["status"] == "UNRESOLVED":
        for note in report["notes"]:
            print("  " + note)
    print(f"{report['method']}. Candidates checked: {report['candidates_checked']}.")
    if report["symmetry_moves_reused"]:
        print(f"Symmetry transported the proof to {report['symmetry_moves_reused']} additional move(s).")
    print("Assumptions: " + " ".join(report["assumptions"]))


def analyze(diagram: Diagram) -> dict:
    board = diagram.board
    certificates = {color: certify_life(board, color) for color in "XO"}
    for certificate, _ in certificates.values():
        if certificate.chains and not verify_certificate(board, certificate):
            raise RuntimeError("The structural life certificate failed verification.")
    chains = []
    for chain in board.chains():
        certificate, _ = certificates[chain.color]
        proven = chain.stones in certificate.chains
        chains.append({
            "color": "Black" if chain.color == "X" else "White",
            "stones": [board.coord(p) for p in sorted(chain.stones)],
            "liberties": [board.coord(p) for p in sorted(chain.liberties)],
            "status": "PROVEN ALIVE" if proven else "UNRESOLVED",
            "target": chain.stones == diagram.target,
            "vital_regions": [
                [board.coord(p) for p in sorted(region)]
                for region in certificate.regions if proven and board.empty_in(region) <= chain.liberties
            ],
        })
    return {
        "mode": "Static structural analysis; no move search or machine learning",
        "assumptions": "No suicide; the diagram is the entire square board, not a crop",
        "meaning": "PROVEN ALIVE means pass-alive. UNRESOLVED does not mean dead.",
        "symmetry": diagram.symmetry_report(),
        "chains": chains,
        "certificate": {
            color: {
                "chains": [[board.coord(p) for p in sorted(c)] for c in cert.chains],
                "regions": [[board.coord(p) for p in sorted(r)] for r in cert.regions],
                "removed_chains_per_round": rounds,
            }
            for color, (cert, rounds) in certificates.items()
        },
    }


def print_report(diagram: Diagram) -> None:
    report = analyze(diagram)
    print(diagram.board.render())
    print(f"\n{report['mode']}.")
    symmetry = report["symmetry"]
    print(
        f"D4: {symmetry['distinct_orientations']} distinct orientations x "
        f"{symmetry['stabilizer_size']} symmetries fixing this diagram = 8."
    )
    for chain in report["chains"]:
        marker = " [TARGET]" if chain["target"] else ""
        print(f"  {chain['color']} at {chain['stones'][0]}{marker}: {chain['status']}")
        if chain["vital_regions"]:
            print("    Supporting vital regions: " + "; ".join(
                " ".join(region) for region in chain["vital_regions"]
            ))
    print(report["meaning"])
    print("Assumptions: " + report["assumptions"] + ".")


def main() -> None:
    from dataclasses import replace
    from go_formats import export_sgf, load_position, verify_bundle

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=("demo", "analyze", "solve", "symmetries", "verify"), default="demo")
    parser.add_argument("file", nargs="?", type=Path, help="ASCII/SGF board, or a JSON bundle for verify")
    parser.add_argument("--version", action="version", version=f"Go Algebra Lab {VERSION}")
    parser.add_argument("--target", help="A stone in the target chain, e.g. A5; Go columns skip I")
    parser.add_argument("--turn", choices=("black", "white"), help="Override the SGF side to play; ASCII defaults to Black")
    parser.add_argument("--ko", help="An immediately forbidden ko point, e.g. C4")
    parser.add_argument("--history", type=Path, action="append", default=[], help="Prior full-board file forbidden by positional superko; repeat as needed")
    parser.add_argument("--json", action="store_true", help="Print analysis or move recommendations and certificates as JSON")
    parser.add_argument("--node", default="0", help="SGF selected-line node index, or last; default loads only the root")
    parser.add_argument("--variation", default="", help="Zero-based child choices at SGF forks, separated by commas")
    parser.add_argument("--output", type=Path, help="Save a self-contained JSON proof bundle (solve only)")
    parser.add_argument("--sgf-out", type=Path, help="Export standalone puzzle and recommended moves as SGF (solve only)")
    args = parser.parse_args()
    try:
        if args.command == "demo":
            if any((args.file, args.target, args.json, args.ko, args.history, args.turn, args.variation, args.output, args.sgf_out)) or args.node != "0":
                parser.error("Use analyze, solve, or symmetries with board options.")
            for filename, description in (
                ("two_eyes.txt", "Two separate eyes: a structural proof of life"),
                ("straight_three.txt", "Straight three: symmetry alone cannot choose the vital move"),
                ("false_eyes.txt", "Two apparent eye points: unsupported boundary chains"),
            ):
                print(f"\n{description}\n")
                board = Board.parse((Path(__file__).parent / "examples" / filename).read_text())
                print_report(Diagram(board))
            board = Board.parse((Path(__file__).parent / "examples" / "sealed_three.txt").read_text())
            for color in "XO":
                print("\nA sealed three-point eyespace: a move derived from a theorem\n")
                print_moves(Diagram(board, board.component(board.point("A7")), color))
            for filename, target, color in (("invaded_four.txt", "A6", "X"), ("sealed_square.txt", "A7", "O")):
                print("\nAn extended structural rule\n")
                board = Board.parse((Path(__file__).parent / "examples" / filename).read_text())
                print_moves(Diagram(board, board.component(board.point(target)), color))
            return
        if args.file is None:
            parser.error("Supply a board file.")
        if args.command == "verify":
            if any((args.target, args.ko, args.history, args.turn, args.variation, args.output, args.sgf_out)) or args.node != "0":
                parser.error("verify reads its complete position and rules from the JSON bundle.")
            result = verify_bundle(json.loads(args.file.read_text(encoding="utf-8")))
            print(json.dumps(result, indent=2) if args.json else result["message"])
            return
        if (args.output or args.sgf_out) and args.command != "solve":
            parser.error("--output and --sgf-out require solve.")
        destinations = [p.resolve() for p in (args.output, args.sgf_out) if p is not None]
        if args.file.resolve() in destinations or len(set(destinations)) != len(destinations):
            parser.error("Output files must be distinct from the input and from each other.")
        node = "last" if args.node == "last" else int(args.node)
        variation = tuple(int(p) for p in args.variation.split(",")) if args.variation else ()
        loaded = load_position(args.file, node, variation)
        board = loaded.diagram.board
        target = frozenset()
        if args.target:
            point = board.point(args.target)
            if board.cells[point] == ".":
                parser.error("The target coordinate must contain a stone.")
            target = board.component(point)
        forbidden = loaded.diagram.forbidden | frozenset(Board.parse(path.read_text()).cells for path in args.history)
        diagram = replace(
            loaded.diagram, target=target,
            to_play=loaded.diagram.to_play if args.turn is None else ("X" if args.turn == "black" else "O"),
            ko=loaded.diagram.ko if args.ko is None else board.point(args.ko), forbidden=forbidden,
        )
        report = move_report(diagram) if args.command == "solve" else None
        if report is not None:
            report["input_warnings"] = list(loaded.warnings)
            # Prepare both outputs before writing either one.
            sgf = export_sgf(diagram, report) if args.sgf_out else None
            if args.output:
                args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            if args.sgf_out:
                args.sgf_out.write_text(sgf, encoding="utf-8")
        if args.json:
            if args.command not in ("analyze", "solve"):
                parser.error("--json is supported by analyze and solve.")
            result = report if report is not None else analyze(diagram)
            result["input_warnings"] = list(loaded.warnings)
            print(json.dumps(result, indent=2))
        elif args.command == "analyze":
            print_report(diagram)
        elif args.command == "solve":
            print_moves(diagram, report)
        else:
            for g, name in enumerate(SYMMETRIES):
                transformed = diagram.transformed(g)
                print(f"\n{name}\n{transformed.board.render()}")
                if transformed.target:
                    print("Target chain: " + " ".join(
                        transformed.board.coord(p) for p in sorted(transformed.target)
                    ))
            print("\n" + json.dumps(diagram.symmetry_report(), indent=2))
        if not args.json:
            for warning in loaded.warnings:
                print("Input note: " + warning)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    import sys
    # Helpers import this module by name; share classes with the direct script.
    sys.modules.setdefault("go_algebra", sys.modules[__name__])
    main()
