# Go Algebra Lab

Version 0.38.0 · [Rule proofs](RULES.md) · [Changelog](CHANGELOG.md)

Find a move to live or kill in Go using geometry, graph theory and
symmetry. The solver checks each proposed opening on its own.
**No move-sequence search, training data or neural networks.**
It runs on Python 3.10+ with the standard library.

The solver gives a checkable mathematical reason for a recommendation.
Some strategies need further friendly moves. It can also prove that a
side has no winning move, or report `UNRESOLVED` when no rule applies.

**For a clear rectangle completely surrounded by one chain**, the
solver now covers every size from 1×1 to 23×23 on either turn. In that
isolated setting without ko or prior history, only four dimensions
lose with the defender first. With the attacker first, six lose.
See the [full breakdown](#rectangle-coverage).

With one opposing stone already inside and the defender to move, the
solver finds a verified defense for every placement in rectangles
with both sides from 3 to 23. Try [Diagonal answer](examples/diagonal_answer.txt).
White C4 leaves Black D3 in the 4×4 space.

For **two intruders in a 4×4 chamber**, Black has a verified defense
in all 120 placements under the same assumptions. Try [Adjacent
centers](examples/adjacent_centers.txt) to see how the two central
vacancies give Black a choice of openings.

## Run it

```bash
git clone https://github.com/2lnly/go-algebra.git
cd go-algebra
python3 go_algebra.py serve
```

Open [the local editor](http://127.0.0.1:8765/). Use `serve --port 0`
for a free port, then open the URL printed by the command. Press Ctrl+C
in the terminal to stop. The editor runs on this computer, uses no external
scripts and keeps edits in memory until the page closes or reloads.

![White plays F6 and makes two eyes inside a 28-liberty enclosure](docs/inner-wall.png)

1. Choose an example or import a text board or SGF setup. To draw your own,
   choose **New board** and place stones using the black and white tools.
2. Choose **Target** and click a stone. Switch the player to try saving
   or attacking the same chain. A triangle marks the target.
3. Preview a move to see captures or protected regions. Try rotating or
   reflecting the board. The target and any ko mark move with it.
4. Download a proof or save an SGF puzzle with the recommendations as
   variations. Ko restrictions require JSON. Use the CLI for game history.

Try **Symmetric square** and open **Proof details**. All eight symmetries
preserve the marked chain, even though the triangle may change corners.
Mark B3 as a forbidden ko point and just two symmetries remain. Use
**Swap colors and turn** to see the same puzzle from the other side.

## Beyond seven points

| Try this puzzle | What to look for |
| --- | --- |
| [Eight intruders](examples/eight_intruders.txt) | Black D4 starts between two opposing stones. B3 and C2 protect the opposite diagonal. |
| [Private seventeen](examples/private_seventeen.txt) | White C3 starts a kill in a heavily invaded 17×17 chamber. All 19 Black liberties remain open. |
| [Busy bays](examples/busy_bays.txt) | Black B3 or M3 works despite two invasions. The far end of the same strip can supply a second eye. |
| [Occupied pocket](examples/occupied_pocket.txt) | After Black C7, select G7 to see the pocket containing the invader at G8. |
| [Defended link](examples/defended_link.txt) | In [Twin squares](examples/twin_squares.txt) White D7 kills. Black E7 in this setup gives Black a defense at D7 or D6. |
| [Open ends](examples/open_ends.txt) | Black C12 starts a defense along three sides, with the right wall five points shorter than the left. |
| [Invaded pairs](examples/invaded_pairs.txt) | Black D4 starts a pairing strategy even with White at B4, C4 and C5. |
| [Nine intruders](examples/nine_intruders.txt) | Six disjoint pairs guarantee two eyes even with White moving first. |
| [Safe square](examples/safe_square.txt) | White attacks first. Select an attack zone to see Black's defense. |
| [Corner intruder](examples/corner_intruder.txt) | White is already at G2. Black can start at C7 or B6. |
| [Side seven](examples/side_7.txt) | Black C7 starts a strip of life in a 21-point space ending at the board edge. |
| [Private eye](examples/private_eye.txt) | White C5 secures capture without taking any of Black's five liberties. |
| [Four bays](examples/four_bays.txt) | B11 starts a defense in a single 115-point region. |
| [Open seventeen](examples/open_seventeen.txt) | C18 starts a defense in a 17×17 chamber. Explore both cases with the slider. |
| [Solid center](examples/solid_center.txt) | The boundary alone can prove life even with 25 enemy stones in the center. |
| [Square sixteen](examples/square_sixteen.txt) | Choose White and compare the defensive plans after an attack at C4. |

<details>
<summary>Walk through the larger puzzles</summary>

**Side seven** has three columns and seven rows. Black C7 starts the
first strip. Close it at B6 if free, or extend at C6 if blocked.
The [edge proof](RECTANGLES.md#a-three-wide-chamber-at-the-board-edge)
uses B1 and D1 as a pair because C1 has no stone behind it.

In **Square sixteen**, switch to White and choose C4 under **First
attack**. The D3 defense is still available. The [blocking sets](RULES.md#blocking-sets)
show why no single attack spoils every plan. Changing the selection
filters an existing proof table without playing any stones.

**Two pockets** works on both turns. Black can save the marked chain.
Switch to White and the editor shows [why there is no forced kill](RULES.md#when-the-attacker-moves-first).
Select a defensive response to see any required finishing move.

Choose **Open seventeen** for a 17×17 chamber. Black C18 starts a
strip inside a 289-point region. Slide the [eye length control](docs/rectangle.png)
to compare the short and long cases. The [rectangle proof](RECTANGLES.md)
uses the positions of three corners and requires all four sides to be
stones of the same target chain. C18 starts a strategy. It takes further
moves to make the two eyes.

For rectangles at least 6×5 in either orientation, **only the outer
two layers have to be clear**. Try **Solid center** and select
**Show the required empty points**. See the [marked board](docs/solid-center.png).
All 25 central points can be opposing stones. **Mixed center** includes friendly stones as well.
In **Blocked ring** one more enemy stone interrupts the perimeter.
Black can still play C2 or J2 using the [three-sided proof](THREE_SIDES.md).
In **Open ends** the entire space between the two ends can be open.
Choose **Show the required empty points** to see [which strips matter](docs/open-ends.png).

**Even if White plays first**, Black can force life in a clear
rectangle at least 4×4. In **Open seventeen**, switch the turn to
White. Each of the [four zones](docs/attack-zones.png) covering the outer two layers has a
safe response. One example is Black C18 for any attack in the box
from D3 to S2. The red dots show alternative first attacks on the
original board. [The proof](FIRST_ATTACK.md) also allows a partially
occupied center, as in **Central cross**.

In **Safe thirty**, the four zones are quadrants formed by reflecting
across the middle of each axis. **Corner thirty** shows the answer to
an invasion at E2. Black C7 starts a strip from B7 toward B2.
The [five-column proof](FIVE_COLUMNS.md) handles the shorter end.
The [5×5 proof](FIVE_SQUARE.md) also handles the shared center.
In **Four corner**, Black C6 starts a defense after White E2.
The [four-column proof](FOUR_COLUMNS.md) shows how to live even
when both ends of the rectangle have been disturbed.

**[Private seventeen](docs/private-seventeen.png)** has the same 289-point interior as **Open
seventeen**. Now 268 points already contain White stones. White C3
leaves C4 private. To cover B2, secure B3 or C2. To cover S2, secure
S3 or R2. Answer a threat to a fresh pair by taking its mate, then
fill Black's liberties once both pairs are secured. The same
[matching proof](RULES.md#pairing-the-escape-points-and-the-private-eye)
works in a [529-point chamber](examples/private_twenty_three.txt)
on a 25×25 board.

**Private eye** is a 20-point invaded rectangle. White C5 leaves all
five of Black's liberties untouched. It closes off C4, giving White
one private eye. Each Black liberty is also a White liberty, so White
can safely fill them. [The proof](RULES.md#one-private-eye-and-shared-liberties)
works regardless of the chamber's size.

Try **Four bays** for a single 115-point region. Select Black B11 to start a
[strip](RULES.md#making-eyes-along-strips). Try C12 to close an eye.
If blocked, extend at C11 and repeat one column farther along. When the
first eye is secure, start a second on an untouched reserve strip.
Choose a strip in the editor to see the [closing and extension
points](docs/four-bays.png). **Second eye** shows the same rule with
an existing eye.

In **[Busy bays](docs/busy-bays.png)**, start with Black B3. If C2 is available, close
there. You now have three places to make the second eye. The two
upper bays are independent, and you can also work back from M3.
If White keeps blocking along the bottom, a long first eye can
instead [split into two](RULES.md#using-the-tail-as-a-reserve).

Try **Inner wall**. White F6 makes two eyes at E6 and G6 inside Black's
enclosure. The attacking chain can now fill all 28 of Black's liberties
without losing its own eyes. Preview the move to see those liberties as
rings. The previous seven-point argument still applies to its original
shapes. The [wall proof](RULES.md#advancing-a-living-wall) has no
fixed limit on area.

For a large empty chamber choose **Two pockets**. Black C7 protects C8.
The opponent can occupy only one of G7, G6 and E3. Black can take another
to secure a second eye. Select each response in the editor to inspect the
two regions it seals. No algorithm plays out the opponent's turn.

**Staircase** uses [Hall's marriage theorem](RULES.md#pairing-routes-with-halls-theorem).
Each interior point gets its own two routes from the attacking wall.
Try selecting a pair to highlight both routes. The opponent can block
at most one before the attacker takes the other.

In **Two gates**, A2 is the only certified opening for either side.
Black needs one follow-up at H9 or H8 to live. White can instead
secure E6 or D5 and close a final eye at H8 and H7. **Narrow race**
combines this [partial pairing](RULES.md#partial-pairings) with a count
of the outside liberties of the surrounding stones.

Try **Rectangle twelve** for an empty 3×4 eye space. Three points are
enough to secure two eyes. After the opening, select a response in the
table. Diamonds show the finishing points for that response. Both later
plays matter. The solver proves enough choices will remain by counting
overlapping [sets of three points](RULES.md#three-gates).
The same calculation finds E12 and L12 in **Long bridge**, a 37-point
chamber. It has no region size cutoff. To keep large proofs readable,
the editor and CLI list at most eight choices per level after each opening.

**Square sixteen** has a 4×4 empty chamber. C4 starts inside it.
Select D4 as a neighbor and B4 as the connection to see five ways
to finish. See the [annotated board](docs/square-sixteen.png).
The [four-gate proof](RULES.md#four-gates) counts how many
choices survive each opposing turn.

In **Race gate** both players want F8. White can seal a 16-point space
before Black can exhaust the surrounding chain's outside liberties.
Switch to Black and F8 immediately splits the space into two eyes.
**Corridor** shows the [counting argument](RULES.md#counting-outside-liberties-during-a-sweep)
with two separate walls and eight points to close.

</details>

## Command line

```bash
python3 go_algebra.py demo
python3 go_algebra.py solve examples/sealed_three.txt --target A7 --turn black
python3 go_algebra.py solve examples/sealed_three.txt --target A7 --turn white
python3 go_algebra.py solve examples/connect_to_life.txt --target C3
python3 go_algebra.py solve examples/miai_connect.txt --target F3
python3 go_algebra.py solve examples/invaded_seven.txt --target A9 --turn white
python3 go_algebra.py solve examples/inner_wall.txt --target A11 --turn white
python3 go_algebra.py solve examples/open_seventeen.txt --target A19 --turn black
python3 go_algebra.py solve examples/private_eye.txt --target A7 --turn white
python3 go_algebra.py solve examples/capture.txt --target C3 --json
python3 go_algebra.py solve examples/sealed_three.sgf --target A7 --output proof.json --sgf-out result.sgf
python3 go_algebra.py verify proof.json
python3 go_algebra.py solve examples/marked_setup.sgf --node setup --target marked --output marked.json
python3 go_algebra.py verify marked.json --against examples/marked_setup.sgf --node setup --target marked
python3 go_algebra.py analyze examples/two_eyes.txt --target A5
python3 go_algebra.py symmetries examples/straight_three.txt
python3 go_algebra.py analyze examples/two_eyes.txt --json
python3 -m unittest -v
python3 benchmark.py --symmetries
python3 audit_small.py
python3 audit_rectangles.py
python3 audit_intrusions.py --max-side 23 --jobs 4
```

GitHub Actions runs the unit tests, regression corpus, and demo on Python 3.10
and 3.13 for pushes and pull requests. The project uses only Python's standard
library. The 168 authored regression cases cover 1344 checks under all eight
symmetries. They measure performance on these specific positions, including
expected refusals. They cannot estimate accuracy on arbitrary tsumego.

### Rectangle coverage

`python3 audit_rectangles.py` checks all **529 ordered pairs of side
lengths from 1 to 23**. Each fixture is an isolated empty rectangle
inside a single chain, with no ko and no prior history. Each fills
the rest of a square board with friendly stones. Both turns are
checked for **1,058** marked puzzles. With the defender first the
results are as follows.

| Result | Dimensions checked |
| --- | ---: |
| Life immediately | 42 |
| Life with a required response | 43 |
| Three gates | 2 |
| Four gates | 3 |
| Rectangle strategy | 435 |
| Forced capture | 4 |

The four losses are **1×1, 1×2, 2×1 and 2×2**. With the attacker
first, **1×3 and 3×1** also lose to a central invasion. This gives
six dimensions with killing moves and 523 with a guaranteed defense.
The latter require a response.

On each turn the audit solves 276 shapes directly and transposes
253 proofs. It verifies 4,380 defender-first and 534 attacker-first
claims against independently constructed boards. The expected
outcomes come from the same mathematical arguments. This measures
proof consistency and coverage of this specific puzzle family.

### One invasion

The [intrusion audit](audit_intrusions.py) places one white stone
anywhere in each otherwise empty rectangle with sides from 3 through
23. The rest of the board is one black chain. Black moves first,
without a ko restriction or history. All **74,529** starting diagrams
have a verified defense.

| Proof | Starting diagrams |
| --- | ---: |
| [Rectangle](FIRST_ATTACK.md) | 72,884 |
| [Pairing and 2-SAT](EYE_PAIRS.md) | 1,596 |
| [Three gates](RULES.md#three-gates) | 24 |
| [Two protected pockets](RULES.md#two-protected-pockets-in-a-larger-region) | 9 |
| [Four gates](RULES.md#four-gates) | 16 |

There are 273 choices of side length and stone location on each
axis. Reflection reduces these to 142. Transposition makes the two
axes interchangeable, leaving 142 × 143 / 2 = **10,153** direct
solves. The audit transforms their proofs to the other 64,376
placements. It reconstructs each board independently and checks
379,276 move claims altogether. It fails on any invalid proof or
unresolved position. The default command checks sides up to seven,
and GitHub Actions checks through eleven.

### Several invaders

The [4×4 tests](test_bridge.py) put two or three opposing stones
inside a single defending wall, with the defender to play and no
ko or history. Each diagram is a separate starting position.

| Result | Two invaders | Three invaders |
| --- | ---: | ---: |
| Four gates | 102 | 160 |
| [Diagonal](DIAGONAL.md) | 2 | 84 |
| [Side connection](FLANK.md) | 12 | 48 |
| [Central bridge](BRIDGE.md) | 4 | 40 |
| Unresolved | 0 | 228 |
| **Total** | **120** | **560** |

The table counts the first successful rule for each diagram. An
unresolved result gives no conclusion about whether the target lives.

In [Blocked diagonal](examples/blocked_diagonal.txt), White already
occupies C4 and D3. Black can play **D4 or C3**. The [diagonal
proof](DIAGONAL.md) uses a reflection to exchange two ways of
connecting. It covers **880 distinct starting diagrams** in the
4×4 chamber, including four with eight opposing stones. The tests
check all 1,024 certified openings. Other shapes can still give
`UNRESOLVED`, including [Double intrusion](examples/double_intrusion.txt).

In **[Four intruders](docs/diagonal-attack.png)**, switch to White. Even with all four
corners occupied, Black can survive a fifth attack. [Quarter
turns](DIAGONAL.md#when-the-attacker-moves-first) pair up every
point with another attack that allows the same defense. For
example, either B4 or C4 leaves Black D4.

In [Occupied flank](examples/occupied_flank.txt), Black D4 must
prefer the connection at E4, using D5 when E4 is blocked. The
[side defense](FLANK.md) handles five possible occupied points.
Rotations and reflections matter because the two connections have
different roles.

### Exhaustive small-board check

`audit_small.py` enumerates **starting grids** only. It independently
computes chains and liberties, excludes zero-liberty setups, then checks
every target chain with either side to play and no ko or history. These
counts include diagrams without a reconstructed legal game history.

| Size | All grids | Valid setups | Marked inputs | Distinct up to symmetry and color | Unresolved inputs |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2×2 | 81 | 57 | 176 | 16 | 16 |
| 3×3 | 19,683 | 12,675 | 78,244 | 5,216 | 44,416 |

The audit checks every submitted proof and compares the solver's results
across each orbit. It also counts orbits independently by Burnside's lemma
([details](RULES.md#counting-puzzles-with-burnsides-lemma)). Consistency
checks cannot establish the correct answer to an unresolved position.

## Board input

Input is a square text board: `X` is Black, `O` is White, `.` is empty.
Coordinates start at A1 at the bottom left; column I is skipped.
`--target` selects the entire chain containing that stone.
For `solve`, the target is required. The side to play determines the objective:
save a target of your color, or kill a target of the opposite color.

On `sealed_three.txt`, Black to play returns **C6 to live**, and White to play
returns **C6 to kill**. The same vital point has different consequences depending
on who occupies it.

Try **Miai connect** to see a different kind of solution. Black plays **F4**,
leaving **F5** and **E4** as two ways to join a living chain. White can block
at most one. Black must use a remaining connection on the next turn to secure
life. The preview shows those choices as blue squares. The solver proves this
from the shared liberties alone.

In **Square four**, switch the player to Black. The solver reports
**No saving move**. Black can fill any corner, but doing so leaves a
three-point path whose center White can take. Passing allows White to
invade the original square. Either way, the surrounding wall has independent
life and White can force capture. Compare this with **Open straight three**
with White to play, where the rules leave the outcome unresolved.

**Every diagram is an entire board.** Its outer edges are real Go board edges.
Cropping a 19×19 puzzle into a 5×5 board changes its liberties and can change the
answer. Use the full board when analyzing an actual position. Setup validation
rejects zero-liberty chains but does not reconstruct a legal move history.

## Rules that find moves

| Rule | Candidate comes from | What must be verified |
| --- | --- | --- |
| Split an eyespace | Empty articulation vertices of a color-enclosed graph, including invaders | The resulting target has a structural life certificate. |
| Connect to life | Shared liberties with a proved-alive friendly chain | The move preserves support and the joined target is certified alive. |
| Join chains | Shared liberties of two friendly chains, even if neither is proved alive | Their combined support supplies a life certificate after joining. |
| Capture to live | Last liberties of nearby opposing chains in atari | The capture gives the target a life certificate. |
| Capture at the last liberty | The target's sole liberty | The move is legal and actually removes the target. |
| Extend an eye | A liberty next to every uncovered empty point in a region | The resulting chain has two certified vital regions. |
| Miai connection | An extension toward living stones | At least two ways to connect remain outside the supporting regions. |
| Miai split | An extension sealing a region, sometimes by capture | The enclosed region has two safe cuts, either of which secures eyes. |
| Two protected pockets | A vertex belonging to at least two pairs of separating points | Each pair cuts off two vital regions. Other parts of the chamber can stay exposed. |
| Three gates | Overlapping sets of three separating points | At least two responses remain before opposition and each has at least three possible finishes. |
| Four gates | An adjacent pair linked to the target by an anchor | Enough neighbors, anchors and finishes survive interference to secure two vital regions. |
| Edge strips | The first point in a row backing a line of liberties | Each block leaves the extension free. A second eye can come from a separate region, a long first eye or an untouched reserve. |
| Rectangle | A point next to the corner of a sealed rectangle | A long first eye splits into two. A short eye leaves room for another strip or a connection. In large chambers only the outer two layers need to be vacant. |
| Star nakade | The center of an eyespace graph `K1,k`, with 2–4 leaves | The chamber is sealed, its leaves are target liberties, and the wall is secure. |
| Small-eye capture | Points in a sealed one- or two-point chamber | The decreasing-size capture theorem applies. |
| Square-four capture | Corners of a sealed four-cycle | The square-four theorem applies with a safe outside wall. |
| Continue nakade | Empty leaves around an existing invading center | The star capture invariant still holds. |
| Bulky five or rabbity six | The hub of a square with one or two extra arms | The sealed chamber has two paths from the hub to the opposite corner. |
| Connected invasion | A hub or arm that guarantees access to every remaining vacancy | A defensive capture can leave only a previously proved shape, in chambers of up to seven points. |
| Private eye | Join or extend the invaders to protect a private eye | The invasion covers every reachable vacancy and every point in one private component. Disjoint pairs can establish the missing contacts. |
| Liberty race | A vital point of a supported chamber shape | Every outside chain has enough liberties to outlast the capture bound. |
| Shared liberties | A target liberty touching a living attacker | An independently secure wall seals all exits and leaves at most one small internal eye. |
| Advance a wall | A point adjoining certified stones | The entire reachable space can be closed except for at most two adjacent points. |
| Win a race along the wall | An extension closing a large enclosure | Outside liberties outlast the maximum number of defending turns. |
| Establish a wall | A move making the attacking chain pass-alive | The attacking wall can close the target's enclosure without filling its own eyes. |
| Paired routes | An extension leaving two disjoint routes to every uncovered point | A bipartite matching certifies the routes and the verifier checks the assignments directly. |
| Partial pairing | Two routes per point except for a singleton or adjacent pair | The sweep ends with at most one small eye. The wall can be protected by life or a liberty count. |

The star family includes straight three, bent three, T four, and cross five.
It is a graph rule, not a learned pattern table. Its proof also handles a
defender temporarily capturing the invading stones. See [RULES.md](RULES.md)
for the hypotheses and mathematical arguments.

**What “no move-sequence search” means here:** the program derives candidates
from graph structure and checks each proposed move independently, including its
legality and any resulting life certificate. Multiple candidates can be checked.
It does not generate opponent replies, recursively apply moves, run minimax, or
enumerate all legal moves. A graph traversal visits intersections on one board;
it is not a traversal of possible games.

When the whole marked position has symmetries, the engine checks one winning
move per orbit and transports its certificate to equivalent moves. For example,
`examples/symmetric_square.txt` has four killing moves but needs just one
candidate check. The JSON field `symmetry_moves_reused` records this reuse.

## Solve a folder with group theory

```bash
python3 go_algebra.py batch examples/pack
python3 go_algebra.py batch examples/pack --json > batch.json
python3 go_algebra.py verify batch.json --against examples/pack
```

The six sample files require only four solver calls. The first three puzzles
are equivalent. White C6 becomes White F5 under rotation and Black E6 under
reflection with color exchange. The program transforms the proof along with
the move, then verifies it against each original board. The fourth puzzle
changes just the turn, so it requires a fresh solution.

For your own folder, use one UTF-8 SGF per file, set `PL` for the player to
move and mark one target chain with triangles (`TR`). The editor exports this
format. The command reads the setup nodes of each top-level SGF file in
filename order and skips recorded play. It reports errors per file and
exits with code 1 for any file errors or an empty folder. An unresolved
puzzle is a valid result. Folder verification requires every SGF to have
an entry without errors. It checks the target, diagram, turn and claims
for every file, as well as the symmetry sources and totals.

## SGF and proof files

ASCII input remains supported. UTF-8 SGF FF[4] input accepts square boards of
size 2–25, root setup (`AB`, `AW`, `AE`), compressed point ranges, `PL`, handicap
turn defaults, captures, passes, and selected recorded variations.

The default loads **only the root node**. Use `--node setup` to assemble
several setup nodes, stopping before recorded play. With `--target marked`,
SGF triangles (`TR`) must identify stones on just one chain. Ambiguous marks
require an explicit coordinate. To inspect an already recorded position, use
an index or `last`.

```bash
python3 go_algebra.py analyze game.sgf --node last
python3 go_algebra.py solve game.sgf --node 20 --variation 1,0 --target D4
```

Node indices count along the selected line, starting at zero. Variation indices
select children at forks, also starting at zero. Without an explicit child,
the first is selected and reported. Replaying supplied moves loads a position;
it does not search future play. `--turn` overrides the imported side to play.
Imported ko and past boards are retained. Illegal moves, setup edits after play,
conflicting setup, rectangular boards, and illegal-move `KO` overrides are
rejected. `RU` labels are reported but do not change this engine's fixed rules;
`VW` never crops the board. The engine never reads a solution to infer a move.

`solve --output proof.json` writes the exact input position, repetition context,
rule identifiers, and witnesses. `verify proof.json` checks the submitted
certificates without calling the solver or reselecting moves. It rejects altered
moves, invalid certificates, and inconsistent objectives. An unresolved bundle
contains **zero proved claims**. A valid bundle proves its own embedded input;
it does not authenticate who produced the file. Human explanations and timing
fields are descriptive metadata. To bind the proof to a particular puzzle,
use `verify --against` with the same target, turn, ko and history options.

`--sgf-out result.sgf` writes a standalone puzzle with target marks and one-move
recommendation variations. This is not a lossless edit of the original SGF.
It refuses snapshots with ko or repetition history because ordinary setup SGF
would lose that context; use the JSON bundle for those positions. Output paths
must differ from the input and from one another.

## Results and repetition rules

| Result | Meaning |
| --- | --- |
| `PROVEN_LIVE_MOVE` | A recommended move makes the target pass-alive immediately. |
| `PROVEN_MIAI_MOVE` | Life can be forced with one further friendly play. Respond at a free point in the move's `eyespace` list. |
| `PROVEN_THREE_GATE_MOVE` | Two further friendly plays guarantee life. Choose an empty key from `finishes` on the next turn. Take an empty point from that key's list on the following turn. |
| `PROVEN_FOUR_GATE_MOVE` | Three further friendly plays guarantee life. In `anchors`, take a free neighbor, then a free anchor under that neighbor, then a free finish in that row. |
| `PROVEN_STRIP_MOVE` | Follow the ordered rows in `strips` or the three sides indicated by `frame`. The number of required plays depends on which closing points get blocked. |
| `PROVEN_PAIR_MOVE` | After the opening secure one point in each of the [eye_pairs](EYE_PAIRS.md). Answer a move in an untouched pair by taking its mate. |
| `PROVEN_DIAGONAL_MOVE` | Keep the reserve pair available while following the [diagonal proof](DIAGONAL.md) oriented by the three corners in `frame`. |
| `PROVEN_FLANK_MOVE` | Connect on the preferred side if free. The [side defense](FLANK.md) gives the two sets of points to secure. |
| `PROVEN_BRIDGE_MOVE` | Use either free connection. The [bridge argument](BRIDGE.md) gives a pair and a triple or a way to close the upper edge. |
| `PROVEN_RECTANGLE_MOVE` | The three corners in `frame` orient the [rectangle strategy](RECTANGLES.md). Further friendly moves are required. |
| `PROVEN_KILL_MOVE` | The move captures the target or a structural rule proves that capture can be forced. |
| `TARGET_ALREADY_ALIVE` | A current structural certificate proves pass-life. |
| `FORCED_LIFE` | The defender can force life despite the attacker moving first. Use the `reply_certificate` table, an unblocked entry in [defense_plans](RULES.md#blocking-sets), the [eye_pairs](EYE_PAIRS.md), or the attack zones in [rectangle_defense](FIRST_ATTACK.md). |
| `FORCED_CAPTURE` | Even playing first, the target owner cannot prevent capture. The `capture_certificate` records the area, rule and supporting wall. |
| `UNRESOLVED` | No rule proves a move. The position might still have a solution. |

The output only covers the marked chain. Other winning moves may exist.

Rules assume no suicide and a standalone starting position. For an existing
game, `--ko C6` prohibits a current ko point. Repeated `--history prior.txt`
options provide full-board positions forbidden under **positional superko**.
The board size must match. Situational-superko rules are not implemented.

Living moves and immediate captures check their resulting boards against this
history. A forced kill also requires that no earlier forbidden board has an
attacking stone anywhere in the rule's invasion area. This conservative test
rules out repetitions even after a defender temporarily captures an invasion.
Supplied ko points and historical boards transform with the current diagram.

## What the mathematics does

### 1. Group theory: equivalent diagrams

The rotations and reflections of a square form the dihedral group `D4`, of
order 8 (also called `D8` in another naming convention). If `r` is a quarter-turn
and `s` a reflection, then:

```text
r⁴ = e       s² = e       s r s = r⁻¹
```

For a diagram `P`, its orbit is `{g·P : g ∈ D4}`. The program chooses the
lexicographically smallest transformed encoding as the canonical representative.
The marked target chain transforms with the board, and the side to play is
preserved. The stabilizer consists of transformations leaving that whole marked
diagram unchanged. The output checks the orbit–stabilizer identity:

```text
number of distinct orientations × size of stabilizer = 8
```

A proved statement about one orientation can be transported to the others.
The solver now uses the stabilizer of the full marked position to reuse move
proofs, including its ko and history constraints. Symmetry does **not**
tell us whether that fact is true in the first place. The orbit has at most eight
members; symmetry alone does not remove the general difficulty of Go.

Canonical keys include the target, side to play, ko point, and supplied forbidden
boards. Every historical board receives the same transformation as the current
board; independently canonicalizing historical boards would be unsound. The
current fixed rules and full-board boundaries are part of the program's contract.

### 2. Graph theory: a structural proof of life

Stone chains are connected components of the board graph. Liberties are adjacent
empty points. A color-enclosed region may contain empty points and opposing
stones. It is *vital* to a chain when **every empty point in that region is a
liberty of that chain**.

The analyzer starts with all chains of one color and complementary regions
bounded only by that color. It repeatedly removes chains with fewer than two
vital regions, and regions whose boundary includes a removed chain. When this
stops, every surviving chain has two vital regions with surviving support.

This implements the color-enclosed region elimination of
[Benson's structural life method](https://webdocs.cs.ualberta.ca/~games/go/seminar/2002/020717/benson.pdf).
Opponent-containing eyespaces are included; occupied points are not counted as
liberties. The method assumes suicide is prohibited. A confirmed group is
**pass-alive**: its owner can keep passing and it still cannot be captured.
It is not a claim that arbitrary self-destructive moves preserve its life.

Why the certificate works: consider the first certified region the opponent
would completely fill while the owner passes. No supported chain can have been
captured earlier: that would already require both of its vital regions to have
been filled. Every chain bordering this first region still has a liberty in a
different, unfilled vital region. Filling it therefore captures none of its
boundary chains and leaves the invading stones without liberties: an illegal
suicide. Thus no certified region can be the first filled, and no supported
chain can be captured. This also permits mutually supporting, disconnected chains.

The output contains the supporting chains and regions. A separate verifier
checks their connectivity, boundary support, and two-region conditions without
rerunning the elimination algorithm. Iteration counts are elimination rounds,
not game turns. The move rules use these witnesses to certify their conclusions.

## What the examples establish

| Example | Result | What it demonstrates |
| --- | --- | --- |
| `two_eyes.txt` | Black proved alive | Two separate vital regions supply a certificate. |
| `straight_three.txt` | C4 lives; killing unresolved | A split proves life, but outside liberties prevent a kill claim. |
| `false_eyes.txt` | All chains unresolved | Apparent eyes with unsupported boundary chains must not produce a false proof. |
| `sealed_three.txt` | C6 lives or kills | A closed straight-three eyespace, with safe surrounding White stones. |
| `sealed_bent_three.txt` | B6 lives or kills | A bent eyespace has the same three-vertex path graph. |
| `sealed_t_four.txt` | C6 lives or kills | The center of a three-leaf star. |
| `sealed_cross_five.txt` | C7 lives or kills | A four-leaf star; a living center stone can initially be disconnected. |
| `connect_to_life.txt` | Black C4 saves C3 | Joining a separate pass-alive chain saves the target. |
| `capture.txt` | Black D3 captures White C3 | The target's sole liberty gives an immediate capture. |
| `invaded_four.txt` | Black D5 lives | Separates a secure region containing an invader from a second eye. |
| `invaded_eyes.txt` | Black already alive | A trapped opposing stone does not invalidate the structural life proof. |
| `join_eyes.txt` | Black D7, D6, or D5 lives | Two initially unproved chains combine their eyes. |
| `sealed_two.txt` | White B6 or C6 kills | A fully sealed two-point chamber. |
| `sealed_square.txt` | Four White killing moves | The four-cycle capture theorem. |
| `sealed_square.txt` | Black cannot save the target | A corner play leaves a three-point path. |
| `finish_nakade.txt` | White B6 or D6 continues the kill | Preserves the existing invading center. |
| `bulky_five.txt` | C6 lives or kills | The hub connects two paths to the far corner. |
| `rabbity_six.txt` | C5 lives or kills | The six-point chamber has the same two paths. |
| `invaded_seven.txt` | White D7 kills | The invaders can leave F7 until last. |
| `twin_squares.txt` | White D7 kills | Either E7 or D6 gives access to the far corner. |
| `uncovered_seven.txt` | Unresolved | Removing the D8 invader breaks the proof. |
| `short_race.txt` | White C6 kills | Outside liberties protect the wall long enough. |
| `extend_eye.txt` | Four Black living moves | A stone can bring the last uncovered point within reach. |
| `shared_wall.txt` | Six White killing moves | The living wall can close all six exits. |

These are synthetic full-board structural examples, not an imported tsumego
collection. The straight-three example has outside space and is not presented
as an enclosed kill puzzle. The static `analyze` command still reports it as
unresolved; the `solve` command now derives the living move C4.

## Can group theory alone eventually solve the puzzles?

There is no established general method supplied here that derives Go life and
death purely from group-theoretic invariants. This is a limitation of this
approach, not a proof that every possible algebraic approach is impossible.
Connected stone “groups” are not algebraic groups. Legal Go moves also do not
naturally form a group: they are state-dependent and captures have no general
inverse legal move. Board symmetries do form a group.

A continuing research direction is **a library of proved structural rules,
organized by symmetry**:

1. Build on the existing life, cut, connection, and sealed-star certificates.
2. Extend restricted local puzzles with explicit surrounding-group assumptions.
3. Prove additional rules for larger eyespaces and capture races. State when a rule
   requires a player to move first, or requires a particular response.
4. Store each rule once up to symmetry; transform its conclusion and any suggested
   move back to the original orientation.
5. Return unresolved whenever no theorem applies, including unsupported ko,
   seki, capture races, and dependence on play elsewhere.

This keeps runtime analysis free of move-tree search. Finding and proving the
rules may still require reasoning about possible replies; matching a theorem
does not make that underlying game-theoretic content disappear. Do not assume
that arbitrary eyespaces can be classified by eye count or symmetry alone.

If broader algebra is acceptable, **combinatorial game theory** is a closer
match for local games and their interactions. Howard Landman's
*Eyespace Values in Go* (in *Games of No Chance*, 1996) specifically studies
eyemaking values. Computing such values is not automatically search-free, and
local pieces cannot simply be added when they interact.

An optional later direction is an explicitly bounded, rules-based proof search.
That would use no machine learning, though game-tree search is traditionally
part of classical AI. It is deliberately not implemented in this version.

## References

- David B. Benson, [Life in the Game of Go](https://webdocs.cs.ualberta.ca/~games/go/seminar/2002/020717/benson.pdf), 1976: structural life theorem and algorithm.
- [Benson's algorithm overview](https://en.wikipedia.org/wiki/Benson%27s_algorithm_(Go)): chain/region elimination and the distinction between unconditional and ordinary tactical life.
- Richard Hunter, [British Go Journal 204, three-point nakade](https://www.britgo.org/files/bgj/bgj204yly.pdf#page=8): the vital point and the need for safe surrounding stones.
- [SGF FF[4] specification](https://www.red-bean.com/sgf/sgf4.html), [properties](https://www.red-bean.com/sgf/properties.html), and [Go conventions](https://www.red-bean.com/sgf/go.html): input syntax and setup/move semantics. This solver implements the supported subset described above, not a general SGF editor.
- Martin Müller's [Computer Go bibliography](https://webdocs.cs.ualberta.ca/~mmueller/cgo/survey/references.html): reference 47 identifies Landman's eyespace chapter; references 55–57 cover local-game decomposition.

No claim of novel group theory, complete tsumego coverage, or a general
search-free solution is made by this prototype.
