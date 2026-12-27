"""A finite liberty race while an attacking wall sweeps a large enclosure.

Each attacking port play joins a boundary chain, so it stays on the board
until some boundary chain falls. Capturing detached defending stones can
reopen ports, but each port receives an attacker at most once. Count any
new ports reached by the opening in the same budget of n original vacancies.

After the sweep, at most two adjacent points remain open. With one target
liberty capture at once. With two, play one and keep the other as a liberty.
Any detached defender chain captured by this play touched neither the other
empty point nor any surviving defender. Its removal therefore gives no new
liberty to the target even if it extends at the other point. That extension
must take the invading stone to avoid suicide, leaving one final liberty.
This costs at most two attacks, even if both are at the same point.

Thus there are at most n attacking turns. Before the last, a defender can
consume at most n-1 original outside liberties of each wall chain, or n if
moving first. No chain can be the first to fall if each exceeds this bound.
Every attack except the final capture adds a previously absent attacker in
the area. The final position lacks the original target. Neither can repeat
a position in the strategy, and history_clear excludes supplied repetitions.
"""

from dataclasses import replace
from functools import lru_cache

from go_algebra import Diagram, history_clear, target_chain
from go_enclosure import Enclosure, reachable, small, sweep_points


@lru_cache(maxsize=128)
def race_sweep(
    diagram: Diagram, defender_first: bool = False,
) -> tuple[frozenset[int], frozenset[int]]:
    """Return the full reachable area and the ports justified by the race.

    On the defender's turn a nonempty port set certifies forced capture.
    The proof then needs a small interior before any attacking move.
    """
    if not diagram.target:
        return frozenset(), frozenset()
    board, target = diagram.board, target_chain(diagram)
    area = reachable(board, target)
    failed = area, frozenset()
    if defender_first != (diagram.to_play == target.color):
        return failed
    attacker = "O" if target.color == "X" else "X"
    boundary = board.boundary(target.stones | area)
    if not boundary or any(board.cells[p] != attacker for p in boundary):
        return failed

    wall = [chain for chain in board.chains() if chain.stones & boundary]
    budget = len(area) if defender_first else len(area) - 1
    if any(len(chain.liberties - area) <= budget for chain in wall):
        return failed
    attack = replace(diagram, to_play=attacker, ko=None) if defender_first else diagram
    if not history_clear(attack, area):
        return failed

    ports = area & frozenset().union(*(chain.liberties for chain in wall))
    zone = Enclosure(area, ports)
    if defender_first:
        return (area, ports) if small(board, zone.inside) else failed
    moves = sweep_points(board, zone)
    return area, moves if diagram.ko is None else moves - {diagram.ko}
