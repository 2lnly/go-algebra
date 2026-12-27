"""Search-free Go rules, symmetry, and checkable life/death move certificates.

Python standard library only. This is a partial rule engine, not a general tsumego
solver. It derives moves from structural rules and verifies one proposed move at
a time; it never explores replies. Unresolved does not mean dead.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

from go_strip import Plan as StripPlan
from go_rectangle import Frame
from go_twin import Links

VERSION = "0.38.0"
MIAI_RULES = frozenset({"miai-connect", "miai-split", "miai-separator"})
PAIR_RULES = frozenset({"pair-wall", "pair-pocket", "pair-race", "pair-private"})
PAIRED_RULES = frozenset({"paired-wall", "paired-pocket", "paired-race", "paired-private"})
STRATEGY_STATUS = {
    **{name: "PROVEN_MIAI_MOVE" for name in MIAI_RULES},
    "three-gates": "PROVEN_THREE_GATE_MOVE",
    "four-gates": "PROVEN_FOUR_GATE_MOVE",
    "strip-life": "PROVEN_STRIP_MOVE",
    "rectangle-life": "PROVEN_RECTANGLE_MOVE",
    "rectangle-response": "PROVEN_RECTANGLE_MOVE",
    "three-sides": "PROVEN_STRIP_MOVE",
    "pair-life": "PROVEN_PAIR_MOVE",
    "diagonal-life": "PROVEN_DIAGONAL_MOVE",
    "flank-life": "PROVEN_FLANK_MOVE",
    "bridge-life": "PROVEN_BRIDGE_MOVE",
}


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


def certify_life(
    board: Board, color: str, *, exclude: frozenset[int] = frozenset(),
) -> tuple[Certificate, tuple[int, ...]]:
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
        if region & exclude:
            continue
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
        original = self.key()
        keys = [original] + [self.transformed(g).key() for g in range(1, 8)]
        stabilizer = [g for g, key in enumerate(keys) if key == original]
        return {
            "group": "D4 (order 8)",
            "distinct_orientations": len(set(keys)),
            "stabilizer_size": len(stabilizer),
            "stabilizer": [SYMMETRIES[g] for g in stabilizer],
            "canonical_key": min(keys),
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


Assignments = tuple[tuple[int, frozenset[int]], ...]
AnchorPlans = tuple[tuple[int, Assignments], ...]


@dataclass(frozen=True)
class MoveProof:
    rule: str
    move: int
    goal: str
    eyespace: frozenset[int] = frozenset()
    life: Certificate | None = None
    support: Certificate | None = None
    pairs: Assignments = ()
    finishes: Assignments = ()
    anchors: AnchorPlans = ()
    strips: StripPlan = ()
    frame: Frame | None = None
    links: Links = ()


@dataclass(frozen=True)
class CaptureProof:
    """The opponent can force capture even with the target owner to move."""
    rule: str
    area: frozenset[int]
    support: Certificate | None
    pairs: Assignments = ()


@dataclass(frozen=True)
class Recommendation:
    status: str
    goal: str
    moves: tuple[MoveProof, ...]
    candidates_checked: int = 0
    rejected: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()
    symmetry_reused: int = 0
    capture: CaptureProof | None = None
    replies: Assignments = ()
    defenses: tuple[MoveProof, ...] = ()
    reserve: Frame | None = None
    links: Links = ()


def transform_certificate(source: Certificate | None, size: int, symmetry: int) -> Certificate | None:
    if source is None:
        return None
    mapping = permutation(size, symmetry)
    def points(group: frozenset[int]) -> frozenset[int]:
        return frozenset(mapping[p] for p in group)
    return Certificate(source.color, tuple(map(points, source.chains)), tuple(map(points, source.regions)))


def transform_assignments(assignments: Assignments, mapping: tuple[int, ...]) -> Assignments:
    return tuple(sorted((mapping[p], frozenset(mapping[q] for q in group)) for p, group in assignments))


def transform_move_proof(proof: MoveProof, size: int, symmetry: int) -> MoveProof:
    """Transport a witness through a board symmetry, without applying a move."""
    mapping = permutation(size, symmetry)
    return replace(
        proof, move=mapping[proof.move], eyespace=frozenset(mapping[p] for p in proof.eyespace),
        life=transform_certificate(proof.life, size, symmetry),
        support=transform_certificate(proof.support, size, symmetry),
        pairs=transform_assignments(proof.pairs, mapping),
        finishes=transform_assignments(proof.finishes, mapping),
        anchors=tuple(sorted((mapping[y], transform_assignments(rows, mapping))
                             for y, rows in proof.anchors)),
        strips=tuple((tuple(mapping[p] for p in edge), tuple(mapping[p] for p in backing))
                     for edge, backing in proof.strips),
        frame=tuple(mapping[p] for p in proof.frame) if proof.frame else None,
        links=tuple((mapping[a], mapping[b]) for a, b in proof.links),
    )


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


def history_clear(diagram: Diagram, region: frozenset[int]) -> bool:
    """Every attacking play in the strategy leaves an attacker in this region."""
    return all(
        all(past[p] != diagram.to_play for p in region)
        for past in diagram.forbidden
    )


def outside_budget(size: int) -> int:
    """Upper bound on outside defender plays during a chamber capture."""
    return 0 if size <= 1 else 1 + (size - 1) * (size - 2) // 2


def sealed_chamber(
    diagram: Diagram, region: frozenset[int], support: Certificate | None,
    *, race: bool = False,
) -> bool:
    """Check the enclosure and whether its wall lasts through capture."""
    board, target = diagram.board, target_chain(diagram)
    if region not in board.regions(target.color) or not target.liberties <= region:
        return False
    if not board.boundary(region) <= target.stones or not history_clear(diagram, region):
        return False
    outside_stones = board.boundary(target.stones) - region
    if race:
        # At most k-1 replies in a k-point phase. A defensive capture
        # spends one of them inside and leaves at most k-1 points.
        budget = outside_budget(len(region))
        return bool(outside_stones) and support is None and all(
            len(chain.liberties - region) > budget
            for chain in board.chains() if chain.stones & outside_stones
        )
    if not outside_stones:
        return True
    if support is None or support.color != diagram.to_play or not verify_certificate(board, support):
        return False
    return outside_stones <= frozenset().union(*support.chains)


def invasion_plans(
    board: Board, target: Chain, region: frozenset[int],
) -> dict[int, tuple[int, int | None, int | None]]:
    """Find invasions that cover the chamber directly or via two free arms.

    For each first move, record the hub, optional square corner and the
    vacancy to leave until last. All are vertices of the original graph.
    See RULES.md for the reduction after a defensive capture.
    """
    empty = board.empty_in(region)
    occupied = region - empty
    if not occupied or not 3 <= len(region) <= 7:
        return {}
    boundary = board.boundary(target.stones)
    graph = {p: region.intersection(adjacency(board.size)[p]) for p in region}
    plans = {}
    for hub in sorted(region):
        arms = graph[hub]
        far = region - arms - {hub}
        if len(far) > 2 or not region - {hub} <= boundary:
            continue
        # The proposed move must join all invaders. One reserved vacancy
        # may need either of two independent links to establish coverage.
        # A hub with no target contact must have an extra arm for the
        # square-four reduction to put the hub in contact with the target.
        for move in ({hub} if hub in empty else empty):
            attack = occupied | {move}
            if any(not graph[p] & attack and len(graph[p] & arms & empty) < 2
                   for p in far - attack):
                continue
            if len(far) <= 1 and far.isdisjoint(attack):
                plans.setdefault(move, (hub, None, next(iter(far), None)))
                continue
            if len(arms) == 2 and hub not in boundary:
                continue
            for corner in sorted(far):
                last = far - {corner}
                if last & attack:
                    continue
                # The corner must already have both connecting arms, even
                # if it is still vacant. It can later complete a square.
                if len(graph[corner] & arms & attack) == 2:
                    plans.setdefault(move, (hub, corner, next(iter(last), None)))
    return plans


def nakade_points(board: Board, target: Chain, region: frozenset[int]) -> tuple[str, frozenset[int]]:
    """Find vital vertices in a sealed region. Check the enclosure separately."""
    if len(region) > 7 or not target.liberties <= region:
        return "", frozenset()
    empty = board.empty_in(region)
    if len(region) <= 2 and empty <= target.liberties:
        return "small-nakade", empty
    center = star_center(board, region)
    if center is not None and region - {center} <= target.liberties:
        if center in empty:
            return "star-nakade", frozenset({center})
        return "finish-nakade", empty
    neighbors = {p: frozenset(adjacency(board.size)[p]) & region for p in region}
    if len(region) == 4 and region <= board.boundary(target.stones) and all(
        len(ns) == 2 for ns in neighbors.values()
    ):
        # In a square, an invading pair along one edge touches both other
        # corners. With an existing singleton, extend along an edge first.
        occupied = region - empty
        if len(occupied) == 1:
            return "square-nakade", neighbors[next(iter(occupied))]
        return "square-nakade", empty
    if len(region) in (5, 6) and empty == region:
        # The hub touches every vertex except the opposite square corner.
        # Two arms link that corner to the hub, so the defender cannot
        # disconnect both arms before the invasion covers the chamber.
        for hub, arms in neighbors.items():
            if len(arms) == len(region) - 2 and region - {hub} <= target.liberties:
                opposite, = region - arms - {hub}
                if len(neighbors[opposite] & arms) == 2:
                    return "bulky-nakade", frozenset({hub})
    plans = invasion_plans(board, target, region)
    if plans:
        return "cover-nakade", frozenset(plans)
    return "", frozenset()


def wall_points(diagram: Diagram, target: Chain, support: Certificate | None) -> frozenset[int]:
    """Target liberties that can be filled by extending an independent live wall."""
    board, liberties = diagram.board, target.liberties
    if len(liberties) < 2 or support is None or support.color != diagram.to_play:
        return frozenset()
    if not history_clear(diagram, liberties) or any(r & liberties for r in support.regions):
        return frozenset()
    wall = frozenset().union(*support.chains)
    if not board.boundary(target.stones | liberties) <= wall or not verify_certificate(board, support):
        return frozenset()
    shared = liberties & board.boundary(wall)
    inside = liberties - shared
    if len(inside) > 2:
        return frozenset()
    if len(inside) == 2 and max(inside) not in adjacency(board.size)[min(inside)]:
        return frozenset()
    return shared


def eye_extensions(board: Board, target: Chain, region: frozenset[int]) -> frozenset[int]:
    """Points that make every missing empty point adjacent to the extended chain."""
    missing = board.empty_in(region) - target.liberties
    if not 1 <= len(missing) <= 3:
        return frozenset()
    candidates = region & target.liberties
    for point in missing:
        candidates = candidates.intersection(adjacency(board.size)[point])
    return candidates


def capture_candidates(diagram: Diagram) -> frozenset[int]:
    target, board = target_chain(diagram), diagram.board
    boundary = board.boundary(target.stones)
    return frozenset(
        next(iter(chain.liberties)) for chain in board.chains()
        if chain.color != target.color and len(chain.liberties) == 1
        and (bool(chain.stones & boundary) or bool(chain.liberties & target.liberties))
    )


def miai_witness(diagram: Diagram, proof: MoveProof, after: Board) -> frozenset[int]:
    """Return independently usable responses, without playing any of them."""
    from go_eye_miai import splits
    from go_miai import bridges

    if proof.rule == "miai-connect":
        return bridges(diagram, proof.move, after, proof.support)
    if proof.rule == "miai-split" and proof.support is None:
        return splits(diagram, proof.move, after)
    return frozenset()


def verify_move_proof(diagram: Diagram, proof: MoveProof) -> bool:
    """Check rule hypotheses and its witness; never examine an opponent reply."""
    try:
        target = target_chain(diagram)
        if proof.goal != ("live" if target.color == diagram.to_play else "kill"):
            return False
        if proof.pairs and proof.rule not in PAIR_RULES:
            return False
        if proof.finishes and proof.rule != "three-gates":
            return False
        if proof.anchors and proof.rule != "four-gates":
            return False
        if proof.strips and proof.rule != "strip-life":
            return False
        if proof.frame is not None and proof.rule not in {
            "rectangle-life", "rectangle-response", "three-sides", "diagonal-life", "flank-life", "bridge-life",
        }:
            return False
        if proof.links and proof.rule != "pair-life":
            return False
        after = play_once(diagram, proof.move)
        if proof.rule in {"diagonal-life", "flank-life", "bridge-life"}:
            from go_diagonal import verify_diagonal
            from go_flank import verify_bridge, verify_flank

            check = {"diagonal-life": verify_diagonal, "flank-life": verify_flank,
                     "bridge-life": verify_bridge}[proof.rule]
            return (proof.goal == "live" and proof.life is None and proof.support is None
                    and not proof.eyespace and proof.frame is not None
                    and check(diagram, proof.move, proof.frame))
        if proof.rule == "three-sides":
            from go_three_sides import verify_sides

            return (proof.goal == "live" and proof.life is None and proof.support is None
                    and not proof.eyespace and proof.frame is not None
                    and verify_sides(diagram, proof.move, proof.frame))
        if proof.rule == "pair-life":
            from go_twin import verify_links

            return (proof.goal == "live" and proof.life is None and proof.support is None
                    and not proof.eyespace and verify_links(diagram, proof.move, proof.links))
        if proof.rule == "rectangle-response":
            from go_first_attack import verify_response

            return (proof.goal == "live" and proof.life is None and proof.support is None
                    and not proof.eyespace and proof.frame is not None
                    and verify_response(diagram, proof.move, proof.frame))
        if proof.rule == "rectangle-life":
            from go_rectangle import verify_rectangle

            return (proof.goal == "live" and proof.life is None and proof.support is None
                    and not proof.eyespace and proof.frame is not None
                    and verify_rectangle(diagram, proof.move, proof.frame))
        if proof.rule == "strip-life":
            from go_strip import verify_strip

            return (proof.goal == "live" and proof.life is None and proof.support is None
                    and not proof.eyespace and verify_strip(diagram, proof.move, proof.strips))
        if proof.rule == "four-gates":
            from go_four_cut import verify_four_cut

            return (proof.goal == "live" and proof.life is None and proof.support is None
                    and verify_four_cut(diagram, proof.move, proof.eyespace, proof.anchors))
        if proof.rule == "three-gates":
            from go_triple_cut import verify_triple_cut

            return (proof.goal == "live" and proof.life is None and proof.support is None
                    and verify_triple_cut(diagram, proof.move, proof.eyespace, proof.finishes))
        if proof.rule == "miai-separator":
            from go_double_cut import verify_double_cut

            return (proof.goal == "live" and proof.life is None and proof.support is None
                    and verify_double_cut(diagram, proof.move, proof.eyespace))
        if proof.rule in MIAI_RULES:
            return (
                proof.goal == "live" and proof.life is None and len(proof.eyespace) >= 2
                and proof.eyespace == miai_witness(diagram, proof, after)
            )
        if proof.goal == "kill":
            if proof.rule in {"private-eye", "pair-private"}:
                from go_dominance import verify_dominance

                if (proof.rule == "pair-private") != bool(proof.pairs):
                    return False
                return proof.life is None and verify_dominance(
                    diagram, proof.eyespace, proof.move, proof.support, proof.pairs)
            if proof.rule == "last-liberty":
                return target.liberties == {proof.move} and all(
                    after.cells[p] == "." for p in target.stones
                )
            if proof.rule == "shared-liberties":
                return proof.eyespace == target.liberties and proof.move in wall_points(diagram, target, proof.support)
            if proof.rule == "sweep-race":
                from go_sweep_race import race_sweep

                area, openings = race_sweep(diagram)
                return (proof.eyespace == area and proof.move in openings
                        and proof.life is None and proof.support is None)
            if proof.rule == "sweep-wall":
                from go_enclosure import enclosure, sweep_points

                zone = enclosure(diagram, proof.support)
                return bool(zone and proof.eyespace == zone.area and proof.life is None
                            and proof.move in sweep_points(diagram.board, zone))
            if proof.rule in PAIR_RULES:
                from go_routes import route_rule

                return proof.life is None and proof.rule == route_rule(
                    diagram, proof.eyespace, proof.support, proof.move, proof.pairs)
            if proof.rule == "anchor-wall":
                from go_enclosure import verify_anchor

                return proof.support is None and verify_anchor(diagram, proof.move, after, proof.eyespace, proof.life)
            race = proof.rule == "liberty-race"
            if not sealed_chamber(diagram, proof.eyespace, proof.support, race=race):
                return False
            rule, points = nakade_points(diagram.board, target, proof.eyespace)
            return (race or proof.rule == rule) and proof.move in points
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
        if proof.rule == "extend-eye":
            return (
                proof.eyespace in diagram.board.regions(target.color)
                and proof.move in eye_extensions(diagram.board, target, proof.eyespace)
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


CAPTURE_REASONS = {
    "dominant-invader": "Every escape point touches one invading chain. Its private eye keeps it safe while it fills the target's liberties, even if the target plays first.",
    "paired-private": "The invader can secure one point per pair, protect a private eye and fill every escape. Answer a threat to a fresh pair by taking its mate. Otherwise choose any fresh pair.",
    "paired-pocket": "At most one small eye remains when the living wall secures its paired routes.",
    "paired-race": "The wall can secure its paired routes and finish the sweep before losing its outside liberties.",
    "swept-race": "Each surrounding chain has more outside liberties than there are open points to close, even with the defender moving first.",
    "paired-wall": "The wall has two distinct ways to reach each interior point. The pairs are disjoint, so the defender can threaten only one at a time.",
    "swept-wall": "The independent wall can reach every escape route. After the wall advances, at most two adjacent points can remain.",
    "small-chamber": "The target has at most two adjacent points. Filling one leaves at most one liberty, and the opponent can force capture even after a pass.",
    "closed-square": "Taking any corner leaves a three-point path. The opponent can take its middle. Passing leaves the whole square open to invasion.",
    "occupied-hub": "An invader holds the center. Every defense inside the chamber consumes a leaf, and the opponent can force capture in the shrinking space.",
    "closed-wall": "A living wall seals every exit. Even moving first, the target can keep at most one small internal eye.",
}


def capture_rule(diagram: Diagram, area: frozenset[int], support: Certificate | None,
                 pairs: Assignments = ()) -> str | None:
    """Check a static certificate for the defender-to-play case.

    The extra defending turn is covered by a shape argument. Races and
    other attacker-first theorems do not establish this stronger claim.
    """
    board, target = diagram.board, target_chain(diagram)
    if target.color != diagram.to_play or not area:
        return None
    attacker = replace(diagram, to_play="O" if target.color == "X" else "X", ko=None)
    if pairs:
        from go_routes import route_rule
        from go_dominance import verify_dominance

        if verify_dominance(diagram, area, support=support, pairs=pairs):
            return "paired-private"
        return route_rule(diagram, area, support, None, pairs)
    if area == target.liberties and wall_points(attacker, target, support):
        return "closed-wall"
    if support and support.chains:
        from go_enclosure import enclosure, small

        zone = enclosure(attacker, support)
        if zone and zone.area == area and small(board, zone.inside):
            return "swept-wall"
    if support is None:
        from go_sweep_race import race_sweep

        exposed, ports = race_sweep(diagram, defender_first=True)
        if ports and area == exposed:
            return "swept-race"
    if target.liberties < area:
        from go_dominance import verify_dominance

        if verify_dominance(diagram, area, support=support):
            return "dominant-invader"
    if len(area) > 5 or not sealed_chamber(attacker, area, support):
        return None
    if support is not None and (any(r & area for r in support.regions)
                                or not board.boundary(target.stones) - area):
        return None
    if len(area) <= 2 and board.empty_in(area) <= target.liberties:
        return "small-chamber"
    if len(area) == 4 and area == target.liberties and all(
        len(area.intersection(adjacency(board.size)[p])) == 2 for p in area
    ):
        return "closed-square"
    center = star_center(board, area)
    if center is not None and board.cells[center] == attacker.to_play and area - {center} == target.liberties:
        return "occupied-hub"
    return None


def forced_capture(diagram: Diagram, target: Chain) -> CaptureProof | None:
    board = diagram.board
    opponent = "O" if target.color == "X" else "X"
    wall, _ = certify_life(board, opponent, exclude=target.liberties)
    areas = [target.liberties]
    if wall.chains:
        from go_enclosure import reachable

        exposed = reachable(board, target)
        if exposed != target.liberties:
            areas.append(exposed)
    areas.extend(r for r in board.regions(target.color) if target.liberties < r and len(r) <= 5)
    for area in areas:
        support = wall if board.boundary(target.stones) - area else None
        # A wall may touch only the target's liberties, with no direct
        # contact to the target. Its independent certificate is still needed.
        if wall.chains and board.boundary(target.stones | area):
            support = wall
        rule = capture_rule(diagram, area, support)
        if rule:
            return CaptureProof(rule, area, support)
    from go_routes import forced
    from go_sweep_race import race_sweep

    if wall.chains:
        proof = forced(diagram, wall)
        if proof:
            return proof
    area, ports = race_sweep(diagram, defender_first=True)
    if ports:
        return CaptureProof("swept-race", area, None)
    proof = forced(diagram, None)
    if proof:
        return proof
    for area in board.regions(target.color):
        if len(area) > 5 and target.liberties < area:
            support = wall if board.boundary(target.stones) - area else None
            if capture_rule(diagram, area, support) == "dominant-invader":
                return CaptureProof("dominant-invader", area, support)
            from go_dominance import paired_invasions

            pairs = paired_invasions(diagram, area, support, defender_first=True).get(None)
            if pairs and capture_rule(diagram, area, support, pairs) == "paired-private":
                return CaptureProof("paired-private", area, support, pairs)
    return None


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
    if goal == "kill":
        from go_first_attack import reserve

        frame = reserve(diagram)
        if frame is not None:
            return Recommendation("FORCED_LIFE", goal, (), reserve=frame)
    if goal == "live":
        loss = forced_capture(diagram, target)
        if loss is not None:
            return Recommendation("FORCED_CAPTURE", goal, (), capture=loss)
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
                candidates.extend(
                    MoveProof("extend-eye", point, goal, eyespace=region)
                    for point in sorted(eye_extensions(board, target, region))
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
        from go_enclosure import anchor_candidates, enclosure, sweep_points

        if len(target.liberties) == 1:
            candidates.append(MoveProof("last-liberty", next(iter(target.liberties)), goal))
        enemy_life, _ = certify_life(board, diagram.to_play, exclude=target.liberties)
        for region in regions:
            rule, points = nakade_points(board, target, region)
            if not points:
                continue
            if sealed_chamber(diagram, region, enemy_life):
                candidates.extend(MoveProof(rule, p, goal, region, support=enemy_life) for p in sorted(points))
            elif sealed_chamber(diagram, region, None, race=True):
                candidates.extend(MoveProof("liberty-race", p, goal, region) for p in sorted(points))
        candidates.extend(
            MoveProof("shared-liberties", p, goal, target.liberties, support=enemy_life)
            for p in sorted(wall_points(diagram, target, enemy_life))
        )
        from go_routes import attacks

        zone = enclosure(diagram, enemy_life)
        if zone:
            sweeps = sweep_points(board, zone)
            candidates.extend(
                MoveProof("sweep-wall", p, goal, zone.area, support=enemy_life)
                for p in sorted(sweeps)
            )
            candidates.extend(attacks(board, zone, enemy_life, sweeps))
        if not candidates:
            from go_sweep_race import race_sweep, race_zone

            area, openings = race_sweep(diagram)
            candidates.extend(MoveProof("sweep-race", p, goal, area) for p in sorted(openings))
            zone = race_zone(diagram)
            if zone:
                candidates.extend(attacks(board, zone, None, openings))
        if not candidates:
            candidates.extend(MoveProof("anchor-wall", p, goal) for p in sorted(anchor_candidates(diagram, target)))
    result = check_candidates(diagram, goal, candidates)
    if goal == "kill" and not result.moves:
        from go_dominance import dominance_points, paired_invasions

        invaders = []
        for area in regions:
            if target.liberties < area:
                support = enemy_life if board.boundary(target.stones) - area else None
                invaders.extend(MoveProof("private-eye", p, goal, area, support=support)
                                for p in sorted(dominance_points(diagram, area, support)))
                if not invaders:
                    invaders.extend(MoveProof("pair-private", p, goal, area, support=support, pairs=pairs)
                                    for p, pairs in paired_invasions(diagram, area, support).items())
        result = try_fallback(diagram, result, invaders)
        if not result.moves:
            from go_safe_reply import replies, verify_replies

            rows = tuple(sorted(replies(diagram).items()))
            if rows and verify_replies(diagram, rows):
                return replace(result, status="FORCED_LIFE", replies=rows, rejected=(), notes=())
            from go_resilient import resilient_plans, verify_resilience

            plans = resilient_plans(diagram)
            if plans and verify_resilience(diagram, plans):
                return replace(result, status="FORCED_LIFE", defenses=plans, rejected=(), notes=())
            from go_twin import strategies

            links = strategies(diagram).get(None)
            if links:
                return replace(result, status="FORCED_LIFE", links=links, rejected=(), notes=())
            if any(len(r) == 16 for r in regions):
                from go_diagonal import reserve as diagonal_reserve

                frame = diagonal_reserve(diagram)
                if frame is not None:
                    return replace(result, status="FORCED_LIFE", reserve=frame, rejected=(), notes=())
    if goal == "live" and not result.moves:
        from go_double_cut import double_cuts
        from go_eye_miai import split_candidates
        from go_miai import connection_candidates

        # A single large chamber containing at most one intruder often
        # admits a linear-size proof. Try it before computing separators.
        simple = (len(regions) == 1 and len(regions[0]) >= 20
                  and len(target.stones) + len(regions[0]) == board.size**2
                  and len(regions[0]) - len(board.empty_in(regions[0])) <= 1)
        if simple:
            result = rectangle_result(diagram, result)
            if result.moves:
                return result

        # An immediate proof always takes priority over a strategy that
        # requires another friendly play. Both start on the input board.
        fallback = [
            MoveProof("miai-connect", p, goal, support=friendly)
            for p in sorted(connection_candidates(diagram, friendly))
        ]
        fallback.extend(MoveProof("miai-split", p, goal) for p in sorted(split_candidates(diagram)))
        fallback.extend(MoveProof("miai-separator", p, goal, choices)
                        for p, choices in sorted(double_cuts(diagram).items()))
        result = try_fallback(diagram, result, fallback)
        if not result.moves:
            from go_triple_cut import triple_cuts

            triples = [
                MoveProof("three-gates", p, goal, frozenset(options),
                          finishes=tuple(sorted(options.items())))
                for p, options in sorted(triple_cuts(diagram, compact=True).items())
            ]
            result = try_fallback(diagram, result, triples)
        if not result.moves:
            result = try_fallback(diagram, result, four_gate_proofs(diagram, occupied=False))
        if not result.moves:
            from go_strip import strip_plans

            strips = [
                MoveProof("strip-life", p, goal, strips=plan)
                for p, plan in sorted(strip_plans(diagram).items())
            ]
            result = try_fallback(diagram, result, strips)
        if not result.moves and not simple:
            result = rectangle_result(diagram, result)
        if not result.moves:
            from go_three_sides import plans

            sides = [MoveProof("three-sides", p, goal, frame=frame)
                     for p, frame in sorted(plans(diagram).items())]
            result = try_fallback(diagram, result, sides)
        if not result.moves:
            from go_twin import strategies

            paired = [MoveProof("pair-life", p, goal, links=links)
                      for p, links in sorted(strategies(diagram).items())]
            result = try_fallback(diagram, result, paired)
        if not result.moves:
            result = try_fallback(diagram, result, four_gate_proofs(diagram, occupied=True))
        if not result.moves and any(len(r) == 16 for r in regions):
            from go_diagonal import plans as diagonal_plans
            from go_flank import bridge_plans, plans as flank_plans

            for rule, generate in (("diagonal-life", diagonal_plans), ("flank-life", flank_plans),
                                   ("bridge-life", bridge_plans)):
                proofs = [MoveProof(rule, p, goal, frame=frame)
                          for p, frame in sorted(generate(diagram).items())]
                result = try_fallback(diagram, result, proofs)
                if result.moves:
                    break
    return result


def four_gate_proofs(diagram: Diagram, *, occupied: bool) -> list[MoveProof]:
    """Prefer a compact strip or pairing certificate in an invaded chamber."""
    from go_four_cut import four_cuts

    return [
        MoveProof("four-gates", p, "live", frozenset(mates),
                  anchors=tuple((y, tuple(sorted(rows.items()))) for y, rows in sorted(mates.items())))
        for p, mates in sorted(four_cuts(diagram, occupied=occupied).items())
    ]


def rectangle_result(diagram: Diagram, result: Recommendation) -> Recommendation:
    """Check the ordinary rectangle before the single-invasion version."""
    from go_first_attack import responses
    from go_rectangle import rectangle_plans

    for rule, generator in (("rectangle-life", rectangle_plans), ("rectangle-response", responses)):
        proofs = [MoveProof(rule, p, result.goal, frame=frame)
                  for p, frame in sorted(generator(diagram).items())]
        result = try_fallback(diagram, result, proofs)
        if result.moves:
            break
    return result


def try_fallback(diagram: Diagram, prior: Recommendation, proofs: list[MoveProof]) -> Recommendation:
    """Check a weaker guarantee against the same original board."""
    if not proofs:
        return prior
    result = check_candidates(diagram, prior.goal, proofs)
    failures = () if result.moves else tuple(dict.fromkeys(prior.rejected + result.rejected))
    return replace(result, candidates_checked=prior.candidates_checked + result.candidates_checked,
                   rejected=failures)


def check_candidates(diagram: Diagram, goal: str, candidates: list[MoveProof]) -> Recommendation:
    """Certify one class of candidates and transport successes by symmetry."""
    board, target = diagram.board, target_chain(diagram)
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
            if candidate.rule in {"miai-split", "miai-connect"}:
                candidate = replace(candidate, eyespace=miai_witness(diagram, candidate, after))
            elif candidate.rule == "anchor-wall":
                from go_enclosure import anchor_certificate

                area, certificate = anchor_certificate(diagram, after)
                candidate = replace(candidate, eyespace=area, life=certificate)
            elif goal == "live" and candidate.rule not in STRATEGY_STATUS:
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
    if accepted:
        status = STRATEGY_STATUS.get(accepted[0].rule, status)
    notes = []
    if not accepted:
        notes.append("No implemented structural rule produced a verified winning move.")
        if goal == "kill":
            if diagram.forbidden:
                notes.append("A kill proof needs to exclude repetition of earlier invasions in the chamber.")
            notes.append("Check for escape liberties, an unsupported eyespace, or a wall that could fall before capture.")
        else:
            notes.append("The current life and separator rules do not establish a defense.")
    return Recommendation(status, goal, tuple(sorted(accepted, key=lambda p: p.move)), checked, tuple(dict.fromkeys(rejected)), tuple(notes), reused)


RULE_REASONS = {
    "bridge-life": "Either wall connection leaves a two-point set and a three-point set.",
    "flank-life": "Choose the preferred wall connection and protect two sets of closing points.",
    "diagonal-life": "Use the two sides of the diagonal to secure separate eyes.",
    "rectangle-life": "Force an eye along one side. If it spans at least five points, divide it. Otherwise use the remaining walls to make a second eye.",
    "rectangle-response": "Start away from the intruder. Split a first eye of at least five points. For a shorter eye, use a clear strip or wrap the backing around the obstructed corner.",
    "three-sides": "Divide a first eye of at least five points. For a shorter eye, use a clear strip on the same side or across the top. If both are disturbed, use the far strip.",
    "pair-life": "After the opening take one point from each pair. Every remaining vacancy will touch the chain. At least one tip must become a separate eye.",
    "private-eye": "One invading chain has a private eye and touches every escape point. Keep the eye intact and fill the target's liberties. The target cannot take the invaders first.",
    "pair-private": "Secure one point per pair to cover the escapes and protect the private eye. Answer a threat to a fresh pair by taking its mate. Otherwise choose any fresh pair. Then fill the target's liberties.",
    "strip-life": "Start on the backing row. At each next column, close the eye at the edge if free. If blocked, extend on the backing row. Reaching its last point closes the eye automatically.",
    "pair-pocket": "If the defender plays in an untouched pair, take the other end. Otherwise take a point in any fresh pair. Sweep from the living wall.",
    "pair-race": "If the defender plays in an untouched pair, take the other end. Otherwise secure any fresh pair. Advance the wall before its outside liberties run out.",
    "four-gates": "Three more friendly plays secure life. Take an empty neighbor, connect the pair to the target at a listed anchor, then take a free finish from that row.",
    "sweep-race": "Extend the wall here, then fill vacant points touching it. The outside liberties keep every wall standing through capture.",
    "three-gates": "Two more friendly plays secure life. At your next turn choose a free response. On the following turn take a free finish from that response's row. At most two finishes can be blocked.",
    "pair-wall": "Keep one point of each pair for the wall. If the defender occupies one end of a fresh pair, take its mate. Otherwise secure any untouched pair, then fill the remaining space from the wall.",
    "miai-separator": "This point and any listed response enclose two protected regions. After the opponent plays, take one listed point that remains empty. The rest of the space can stay open.",
    "anchor-wall": "This move secures two independent eyes for the attacking chain. The living wall can then advance until the target runs out of liberties.",
    "sweep-wall": "Extend the living wall at this point, then fill vacant points along its edge. At most one small eye can remain.",
    "cover-nakade": "The invaders form one chain touching every remaining vacancy. A defensive capture leaves a smaller chamber with a known vital point.",
    "miai-connect": "The extended chain has two ways to connect to living stones. After the opponent plays, connect at a listed point that remains empty.",
    "miai-split": "The enclosed region has two ways to split into eyes. After the opponent plays, split at a listed point that remains empty.",
    "extend-eye": "Extending the target covers every missing liberty in the region. The resulting chain is pass-alive.",
    "bulky-nakade": "Taking the hub of this bulky five or rabbity six lets the attacker cover the opposite corner and force capture.",
    "liberty-race": "The wall has more outside liberties than the defender can fill before this sealed eyespace falls.",
    "shared-liberties": "Extending an independently living wall consumes an escape liberty. The target has at most one small internal eye.",
    "split-eyespace": "A cut vertex splits a color-enclosed region, possibly containing invaders; the resulting target has a verified life certificate.",
    "connect-to-life": "This joins the target to a proved-alive chain without filling its supporting regions; life is verified after the move.",
    "last-liberty": "This occupies the target's only liberty and legally captures it immediately.",
    "star-nakade": "This is the center of a sealed K1,k eyespace (2 <= k <= 4); the target cannot escape or capture its surrounding opponent chains, so the star-nakade theorem applies.",
    "join-chains": "Joining the target to another friendly chain combines their support into a verified life certificate.",
    "capture-to-live": "Capturing a neighboring chain in atari creates a verified life certificate for the target.",
    "small-nakade": "A sealed one- or two-point chamber cannot make two eyes; filling it forces capture under the small-eye theorem.",
    "square-nakade": "This corner starts or extends a connected invasion of the sealed square four.",
    "finish-nakade": "The attacker already occupies the center of a sealed star; filling a leaf advances its decreasing-size capture strategy.",
}


def sweep_margin(diagram: Diagram, area: frozenset[int]) -> str:
    target = target_chain(diagram)
    boundary = diagram.board.boundary(target.stones | area)
    weakest = min(len(c.liberties - area) for c in diagram.board.chains() if c.stones & boundary)
    budget = len(area) - (diagram.to_play != target.color)
    return (f" The weakest wall has {weakest} outside liberties. "
            f"The defender has at most {budget} turns before capture.")


def private_eye_details(diagram: Diagram, area: frozenset[int], move: int | None,
                        pairs: Assignments = ()) -> str:
    from go_dominance import witness_space

    board = diagram.board
    reached, private = witness_space(board, target_chain(diagram), area, move, pairs)
    shared = len(reached)
    points = ", ".join(board.coord(p) for p in sorted(private))
    if pairs:
        return f" Private region · {points}. The target can reach {shared} " + ("point." if shared == 1 else "points.")
    return f" Keep {points} private. The target can reach {shared} shared " + ("point." if shared == 1 else "points.")


def explain_move(diagram: Diagram, proof: MoveProof) -> str:
    explanation = RULE_REASONS[proof.rule]
    if proof.rule in {"flank-life", "bridge-life"}:
        from go_flank import instructions

        return instructions(diagram.board, proof.frame, bridge=proof.rule == "bridge-life")
    if proof.rule == "diagonal-life":
        from go_diagonal import formation
        from go_rectangle import rows

        options = formation(rows(diagram.board, proof.frame)).guide(diagram.board)
        left, right = options["reserve"]
        first, second = options["anchors"]
        return (f"Keep {left} and {right} in reserve. If the opponent takes one before you "
                f"secure either, immediately take the other. Connect at {first} or {second}. "
                + " ".join(f"After {p}, try {a} or {b}." for p, (a, b) in options["anchors"].items())
                + f" If both are blocked, play {options['opposite']}. "
                "Finish by taking one reserve point if still needed.")
    if proof.rule in {"rectangle-life", "rectangle-response", "three-sides"}:
        from go_rectangle import ends_at_edge, required_points, rows

        grid = rows(diagram.board, proof.frame)
        coord = diagram.board.coord
        if proof.rule == "three-sides":
            from go_three_sides import geometry

            shape = geometry(diagram, proof.frame)
            explanation += f" Start that strip at {coord(shape.right_start)}."
        count = len(required_points(grid))
        if ends_at_edge(diagram.board, grid):
            explanation = ("If you reach the edge, both columns are eyes. Otherwise try to close "
                           "the opposite column at the same level. If blocked, secure one of each "
                           "remaining pair of side points down to the board edge.")
        if proof.rule == "rectangle-life" and count < len(grid) * len(grid[0]):
            explanation += f" Only the {count} points in the outer two layers have to start empty."
        return (f"Work from {coord(grid[0][0])} toward {coord(grid[-1][0])}. "
                f"Close at {coord(grid[1][0])} if free. If blocked, take {coord(grid[1][1])} "
                f"and repeat along that side. " + explanation)
    if proof.rule in {"private-eye", "pair-private"}:
        return explanation + private_eye_details(diagram, proof.eyespace, proof.move, proof.pairs)
    if proof.rule == "strip-life":
        edge, backing = proof.strips[0]
        if diagram.board.cells[edge[0]] != ".":
            explanation += (f" The intruder at {diagram.board.coord(edge[0])} is inside "
                            "the strip. Closing a completely occupied row captures it.")
        explanation += (f" First try {diagram.board.coord(edge[1])}. "
                        f"If blocked, take {diagram.board.coord(backing[1])}.")
        if len(proof.strips) == 1:
            return explanation + " The target already has a separate vital region."
        if len(proof.strips) == 3:
            threshold = 5 if diagram.board.cells[edge[0]] == "." else 4
            return (explanation + f" If the eye spans at least {threshold} points, capture the "
                    "edge stones if needed and split the empty path at a free internal point. "
                    f"Otherwise the tail starting at {diagram.board.coord(backing[-1])} "
                    "and the two reserves give three options. Use any untouched one.")
        return explanation + " Repeat on any untouched reserve strip. At most two of the three can be disturbed."
    if proof.rule in {"pair-pocket", "pair-race"}:
        from go_routes import remainder

        explanation += remainder(diagram, proof.support, proof.move, proof.pairs)
        if proof.rule == "pair-race":
            explanation += sweep_margin(diagram, proof.eyespace)
        return explanation
    if proof.rule == "sweep-race":
        return explanation + sweep_margin(diagram, proof.eyespace)
    if proof.rule in {"anchor-wall", "sweep-wall"}:
        return explanation + f" The enclosure covers {len(proof.eyespace)} open points."
    if proof.rule not in {"cover-nakade", "liberty-race"}:
        return explanation
    board = diagram.board
    target = target_chain(diagram)
    if proof.rule == "liberty-race":
        n = len(proof.eyespace)
        limit = outside_budget(n)
        outside = board.boundary(target.stones) - proof.eyespace
        weakest = min(len(c.liberties - proof.eyespace) for c in board.chains() if c.stones & outside)
        explanation += f" The weakest wall has {weakest} outside liberties. The defender has at most {limit} outside plays."
    plans = invasion_plans(board, target, proof.eyespace)
    if proof.move in plans:
        hub, corner, last = plans[proof.move]
        if last is not None:
            attack = (proof.eyespace - board.empty_in(proof.eyespace)) | {proof.move}
            if last not in board.boundary(attack):
                links = (set(adjacency(board.size)[last]) & set(adjacency(board.size)[hub])
                         & proof.eyespace)
                options = " or ".join(board.coord(p) for p in sorted(links))
                if proof.rule == "cover-nakade":
                    explanation = "The invasion has two routes to the far corner."
                explanation += (f" If {board.coord(last)} stays empty, first take a free link at "
                                f"{options}. One opposing play cannot block both.")
        if len(target.liberties) > 1:
            explanation += f" Fill remaining neighbors of {board.coord(hub)}."
            if corner is not None and board.cells[corner] == "." and corner != proof.move:
                explanation += f" Then take {board.coord(corner)} if free."
            if last is not None:
                explanation += f" Leave {board.coord(last)} until last."
    return explanation


def move_report(diagram: Diagram, recommendation: Recommendation | None = None) -> dict:
    from go_formats import SCHEMA, certificate_to_json, position_to_json

    if recommendation is None:
        recommendation = find_moves(diagram)
    board = diagram.board

    def coordinates(points: frozenset[int]) -> list[str]:
        return [board.coord(p) for p in sorted(points)]

    def certificate_json(certificate: Certificate | None) -> dict | None:
        return certificate_to_json(board, certificate)

    def pairs_json(pairs: Assignments) -> dict:
        return {"pairs": {board.coord(p): coordinates(ports) for p, ports in pairs}} if pairs else {}

    def gate_options(proof: MoveProof) -> dict:
        if proof.finishes:
            return {"finishes": {board.coord(p): coordinates(group) for p, group in proof.finishes}}
        if proof.anchors:
            return {"anchors": {board.coord(y): {board.coord(a): coordinates(zs) for a, zs in rows}
                                for y, rows in proof.anchors}}
        return {}

    def defensive_plan(proof: MoveProof) -> dict:
        from go_resilient import failures

        return {"response": board.coord(proof.move), "blocked_by": coordinates(failures(proof)),
                **gate_options(proof)}

    def rectangle_defense(frame: Frame) -> dict:
        from go_first_attack import sectors

        return {"frame": [board.coord(p) for p in frame], "sectors": sectors(diagram, frame)}

    def eye_pairs(links: Links) -> dict:
        return {"eye_pairs": [[board.coord(a), board.coord(b)] for a, b in links]} if links else {}

    capture = recommendation.capture
    capture_reason = CAPTURE_REASONS[capture.rule] if capture else None
    if capture and capture.rule in {"paired-pocket", "paired-race"}:
        from go_routes import remainder

        capture_reason += remainder(diagram, capture.support, None, capture.pairs)
    if capture and capture.rule in {"swept-race", "paired-race"}:
        capture_reason += sweep_margin(diagram, capture.area)
    if capture and capture.rule in {"dominant-invader", "paired-private"}:
        capture_reason += private_eye_details(diagram, capture.area, None, capture.pairs)
    return {
        "schema": SCHEMA,
        "engine_version": VERSION,
        "position": position_to_json(diagram),
        "status": recommendation.status,
        "goal": recommendation.goal,
        "to_play": "Black" if diagram.to_play == "X" else "White",
        "target": coordinates(diagram.target),
        **({"reply_certificate": {board.coord(y): coordinates(zs) for y, zs in recommendation.replies}}
           if recommendation.replies else {}),
        **({"defense_plans": [defensive_plan(plan) for plan in recommendation.defenses]}
           if recommendation.defenses else {}),
        **({"rectangle_defense": rectangle_defense(recommendation.reserve)}
           if recommendation.reserve else {}),
        **eye_pairs(recommendation.links),
        "capture_certificate": {
            "rule": capture.rule, "area": coordinates(capture.area),
            "support": certificate_json(capture.support),
            **pairs_json(capture.pairs),
        } if capture is not None else None,
        "capture_reason": capture_reason,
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
                "reason": explain_move(diagram, proof),
                "eyespace": coordinates(proof.eyespace),
                "life_certificate_after_move": certificate_json(proof.life),
                "support_certificate_before_move": certificate_json(proof.support),
                **pairs_json(proof.pairs),
                **eye_pairs(proof.links),
                **gate_options(proof),
                **({"strips": [
                    {"edge": [board.coord(p) for p in edge], "backing": [board.coord(p) for p in backing]}
                    for edge, backing in proof.strips
                ]} if proof.strips else {}),
                **({"frame": [board.coord(p) for p in proof.frame]} if proof.frame else {}),
            }
            for proof in recommendation.moves
        ],
        "rejected_candidates": list(recommendation.rejected),
        "notes": list(recommendation.notes),
        "unresolved_means": "No applicable verified rule, not a proof that the objective is impossible.",
    }


DEFENSE_GUIDE = (
    "Choose a plan the first attack does not block. Remove that point everywhere in its table. "
    "For three gates, skip rows with fewer than three finishes. For four gates, skip anchors "
    "with fewer than four finishes, then neighbors with fewer than three remaining anchors. "
    "On each later turn choose a free point from the remaining options."
)


def plan_instructions(plan: dict) -> list[str]:
    lines = [f"Respond at {plan['response']} unless the attack is at {' or '.join(plan['blocked_by'])}."]
    for gate, options in plan.get("finishes", {}).items():
        lines.append(f"Then take {gate} and finish at {' or '.join(options)}.")
    for neighbor, anchors in plan.get("anchors", {}).items():
        for anchor, options in anchors.items():
            lines.append(f"Then take {neighbor}, connect at {anchor} and finish at {' or '.join(options)}.")
    return lines


def print_moves(diagram: Diagram, report: dict | None = None) -> None:
    report = move_report(diagram) if report is None else report
    print(diagram.board.render())
    print(f"\n{report['to_play']} to {report['goal']}: {report['status']}")
    if report.get("capture_certificate"):
        print("  No saving move. " + report["capture_reason"])
        print("  Capture area · " + ", ".join(report["capture_certificate"]["area"]))
        for point, pair in report["capture_certificate"].get("pairs", {}).items():
            print(f"  To reach {point}, use {' or '.join(pair)}.")
    if report.get("reply_certificate"):
        print("  No forced kill. After the attack, the defender can take a free response.")
        for point, finishes in report["reply_certificate"].items():
            extra = " then finish at " + " or ".join(finishes) if finishes else " to secure two eyes"
            print(f"    Respond at {point}{extra}.")
    if report.get("eye_pairs"):
        from go_formats import eye_instructions

        print("  No forced kill. " + " ".join(eye_instructions(report["eye_pairs"])))
    if report.get("rectangle_defense"):
        from go_formats import rectangle_instructions

        print("  No forced kill. Match the attack to its zone.")
        for line in rectangle_instructions(report["rectangle_defense"]):
            print("    " + line)
    if report.get("defense_plans"):
        print("  No forced kill. " + DEFENSE_GUIDE)
        for plan in report["defense_plans"]:
            for line in plan_instructions(plan):
                print("    " + line)
    for proof in report["moves"]:
        print(f"  Play {proof['move']} [{proof['rule']}]")
        print(f"    {proof['reason']}")
        if proof.get("eye_pairs"):
            from go_formats import eye_instructions

            print("    " + " ".join(eye_instructions(proof["eye_pairs"])))
        for point, pair in proof.get("pairs", {}).items():
            print(f"    To reach {point}, use {' or '.join(pair)}.")
        for point, finishes in proof.get("finishes", {}).items():
            print(f"    Respond at {point}, then finish at {' or '.join(finishes)}.")
        for neighbor, anchors in proof.get("anchors", {}).items():
            for anchor, finishes in anchors.items():
                print(f"    After {neighbor}, connect at {anchor}, then finish at {' or '.join(finishes)}.")
        for i, strip in enumerate(proof.get("strips", ())):
            label = "First strip" if i == 0 else f"Reserve {i}"
            print(f"    {label} · edge {' '.join(strip['edge'])} · backing {' '.join(strip['backing'])}")
        if proof.get("frame"):
            origin, end, across = proof["frame"]
            doc = "FIRST_ATTACK.md" if proof["rule"] == "rectangle-response" else "RECTANGLES.md"
            if proof["rule"] == "three-sides":
                doc = "THREE_SIDES.md"
            if proof["rule"] == "diagonal-life":
                doc = "DIAGONAL.md"
            if proof["rule"] == "flank-life":
                doc = "FLANK.md"
            if proof["rule"] == "bridge-life":
                doc = "BRIDGE.md"
            print(f"    From {origin} toward {end}, across to {across}. See {doc}.")
        if proof["rule"] in MIAI_RULES:
            print("    Response points · " + ", ".join(proof["eyespace"]))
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


def read_puzzle(path: Path, args: argparse.Namespace) -> tuple[Diagram, tuple[str, ...]]:
    from go_formats import load_position

    node = args.node if args.node in ("last", "setup") else int(args.node)
    variation = tuple(int(p) for p in args.variation.split(",")) if args.variation else ()
    loaded = load_position(path, node, variation)
    board = loaded.diagram.board
    target = frozenset()
    if args.target == "marked":
        target = loaded.suggested_target
        if not target:
            raise ValueError("Mark stones of one chain with SGF triangles or supply a target coordinate.")
    elif args.target:
        point = board.point(args.target)
        if board.cells[point] == ".":
            raise ValueError("The target coordinate must contain a stone.")
        target = board.component(point)
    forbidden = loaded.diagram.forbidden | frozenset(
        Board.parse(previous.read_text(encoding="utf-8-sig")).cells for previous in args.history
    )
    turn = {"black": "X", "white": "O"}.get(args.turn, loaded.diagram.to_play)
    diagram = replace(
        loaded.diagram, target=target, to_play=turn, forbidden=forbidden,
        ko=loaded.diagram.ko if args.ko is None else board.point(args.ko),
    )
    return diagram, loaded.warnings


def main() -> None:
    from go_formats import export_sgf, parse_proof_json, verify_bundle

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=("demo", "analyze", "solve", "batch", "symmetries", "verify", "serve"), default="demo")
    parser.add_argument("--port", type=int, help="Local board editor port for serve (default 8765, 0 chooses a free port)")
    parser.add_argument("file", nargs="?", type=Path, help="ASCII/SGF board, folder of marked SGFs for batch, or JSON for verify")
    parser.add_argument("--version", action="version", version=f"Go Algebra Lab {VERSION}")
    parser.add_argument("--target", help="A stone such as A5, or 'marked' to use SGF triangle marks")
    parser.add_argument("--against", type=Path, help="Verify that a proof matches this independently supplied puzzle")
    parser.add_argument("--turn", choices=("black", "white"), help="Override the SGF side to play; ASCII defaults to Black")
    parser.add_argument("--ko", help="An immediately forbidden ko point, e.g. C4")
    parser.add_argument("--history", type=Path, action="append", default=[], help="Prior full-board file forbidden by positional superko; repeat as needed")
    parser.add_argument("--json", action="store_true", help="Print analysis or move recommendations and certificates as JSON")
    parser.add_argument("--node", default="0", help="SGF node index, setup before the first move, or last (default 0)")
    parser.add_argument("--variation", default="", help="Zero-based child choices at SGF forks, separated by commas")
    parser.add_argument("--output", type=Path, help="Save a self-contained JSON proof bundle (solve only)")
    parser.add_argument("--sgf-out", type=Path, help="Export standalone puzzle and recommended moves as SGF (solve only)")
    args = parser.parse_args()
    if args.against and args.command != "verify":
        parser.error("--against requires verify.")
    if args.port is not None and args.command != "serve":
        parser.error("--port requires serve.")
    try:
        if args.command in {"demo", "serve"}:
            if any((args.file, args.target, args.json, args.ko, args.history, args.turn, args.variation, args.output, args.sgf_out)) or args.node != "0":
                parser.error("Use analyze, solve, or symmetries with board options.")
            if args.command == "serve":
                from go_web import serve

                serve(8765 if args.port is None else args.port)
                return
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
            parser.error("Supply a folder of marked SGFs." if args.command == "batch" else "Supply a board file.")
        if args.command == "batch" or (args.against and args.against.is_dir()):
            from go_batch import print_batch, run_batch, verify_batch

            if any((args.target, args.ko, args.history, args.turn, args.variation, args.output, args.sgf_out)) or args.node != "0":
                parser.error("Folder commands use each SGF setup and target marks. Use --json to export.")
            if args.command == "batch":
                result = run_batch(args.file)
                if args.json:
                    print(json.dumps(result, indent=2))
                else:
                    print_batch(result)
                if not result["results"] or result["summary"]["errors"]:
                    raise SystemExit(1)
            else:
                result = verify_batch(parse_proof_json(args.file.read_text(encoding="utf-8")), args.against)
                print(json.dumps(result, indent=2) if args.json else result["message"])
            return
        if args.command == "verify":
            if args.output or args.sgf_out:
                parser.error("verify does not write output files.")
            expected = None
            if args.against:
                if not args.target:
                    parser.error("--against needs --target so the expected chain is explicit.")
                expected, _ = read_puzzle(args.against, args)
            elif any((args.target, args.ko, args.history, args.turn, args.variation)) or args.node != "0":
                parser.error("Supply --against to compare with a separate input.")
            result = verify_bundle(parse_proof_json(args.file.read_text(encoding="utf-8")), expected=expected)
            result["matched_input"] = expected is not None
            if expected is not None:
                result["message"] += " The puzzle and repetition context match."
            print(json.dumps(result, indent=2) if args.json else result["message"])
            return
        if (args.output or args.sgf_out) and args.command != "solve":
            parser.error("--output and --sgf-out require solve.")
        paths = [args.file, *args.history]
        for output in (args.output, args.sgf_out):
            if output is None:
                continue
            if any(output.resolve() == p.resolve() or
                   (output.exists() and p.exists() and output.samefile(p)) for p in paths):
                parser.error("Output files must be distinct from each input and from each other.")
            paths.append(output)
        diagram, warnings = read_puzzle(args.file, args)
        board = diagram.board
        report = move_report(diagram) if args.command == "solve" else None
        if report is not None:
            report["input_warnings"] = list(warnings)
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
            result["input_warnings"] = list(warnings)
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
            for warning in warnings:
                print("Input note: " + warning)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    import sys
    # Helpers import this module by name; share classes with the direct script.
    sys.modules.setdefault("go_algebra", sys.modules[__name__])
    main()
