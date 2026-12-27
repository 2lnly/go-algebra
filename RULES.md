# Move rules and their proof obligations

The solver uses sufficient conditions to prove results about one target
chain. `UNRESOLVED` means the rules could not establish a result. In particular,
failure to prove life leaves open both life and death.

The solver derives candidate points from a board graph. It checks each proposed
move in isolation. The strategies described below prove whole families of
positions by induction. The program never builds a tree of possible replies.

## Board and objective

The board is a finite square grid with orthogonal adjacency and real edges.
Write `T` for the entire marked chain, `L(T)` for its empty neighbors, and
`N(S)` for points outside a set `S` adjacent to at least one point of `S`.
The owner of `T` is the defender.

A move must be on an empty point. Resolve all opponent captures before
checking suicide, which is forbidden. Reject the supplied ko point and
positions barred by the supplied positional-superko history. A killing move
guarantees capture of the original target. This objective ends at that
capture, regardless of later recapture, material exchange, or score.

## Pass-life certificates

A region for a color is a **whole connected component** of the grid after
removing that color's stones. It can include opposing stones. A certificate
lists complete friendly chains and distinct regions, each containing at least
one empty point. Every boundary chain of every listed region must be listed
too. A region is *vital* to a chain if all its empty points are liberties of
that chain. Each listed chain must have at least two distinct vital regions.

Suppose the owner always passes. Consider the first listed region the
opponent could fill completely. No listed chain could have been captured
before then, since capture would require filling both of its vital regions.
Every bordering chain still has a liberty in another region. The final stone
would leave the entire connected interior filled with opposing stones,
surrounded and without a liberty. It would capture nothing, so that move
would be suicide. This proves pass-life even with invaders already inside.

`certify_life` repeatedly removes chains lacking two vital regions and then
regions whose boundaries have lost support. To protect a wall independently
of points that the attacker intends to fill, its `exclude` argument drops
**entire regions** intersecting those points before elimination.
`verify_certificate` checks the supplied chains and regions directly.

## Moves that secure pass-life

Each rule below proposes a point. A legal move qualifies only if a verified
certificate on the resulting board includes the chain containing the original
target. The heuristic value of a shape never substitutes for that witness.

### Split an eyespace

`split-eyespace` uses empty articulation vertices of a region `R` whose
boundary touches `T`. Removing such a vertex disconnects the region.
Tarjan's algorithm finds the vertices by traversing the current board graph.
Captured invaders remain vertices of the complementary graph as empty points.

In a three-point path `a — v — b`, occupying `v` separates `a` and `b`.
The same argument applies to straight three and bent three. In cross five
the new center stone can be disconnected from the target. The two chains can
support each other's regions if both appear in the life certificate.

### Extend an eye

`extend-eye` handles regions where the target almost covers the available
space. Let `M` be the empty points of `R` that are not liberties of `T`.
For nonempty `M`, candidate points satisfy

```text
p ∈ R ∩ L(T)       and       M ⊆ N({p}).
```

The new stone connects to `T` and makes each formerly uncovered empty point
a liberty. At most three points can be missing, since one of the four
neighbors of `p` already belongs to `T`. For example, in a three-by-three
empty square bounded by one chain, only the center is missing. The four side
midpoints can each reach it. Any additional empties created by capture must
still pass the certificate check.

### Connect and capture

- `connect-to-life` uses a common liberty of `T` and an already certified
  friendly chain. The point must lie outside all supporting regions, so
  connecting preserves the existing witness.
- `join-chains` uses a common liberty of two friendly chains even when neither
  has a certificate. Two one-eye chains can combine into a two-eye chain.
- `capture-to-live` uses the sole liberty of an opposing chain touching `T`
  or sharing its capturing point with `L(T)`. Removing the invader can
  provide the missing support.

## Life with a required response

The solver prefers a direct pass-life certificate. If none succeeds, it
can prove a move by **miai**, two or more alternatives of which one must
remain available. The result is `PROVEN_MIAI_MOVE`. The move's `eyespace`
field contains the safe response points. No post-move pass-life certificate
is claimed. Only the proposed move is applied to the original board.

### Two ways to connect

For `miai-connect`, first certify independent friendly support. The
extension must join the target and preserve that certificate. Require at
least two different liberties common to the extended target and certified
chains, outside every supporting region. The supporting chains can differ.

One opponent play cannot capture the target because it has two liberties.
It cannot capture the support or fill a supporting region by the pass-life
argument. At most one common liberty is occupied. Connecting at a remaining
one joins the target to a living chain while leaving the supporting regions
intact. Merging chains preserves their liberties within those regions.

### Two ways to split

For `miai-split`, the new chain must surround an entirely empty region
whose every point is its liberty. The new stone touches this region, which
has at least two articulation vertices. Such a region contains at least
four points, so the opponent cannot capture the chain in one play.

Play any free marked cut after the opponent's turn. It joins the chain
and divides the region into at least two components. The opponent can
have occupied only one point. If that point fills a whole component,
the cut captures it. Otherwise the component still contains an empty
liberty. Each component now gives a vital region for the chain, proving
pass-life. This argument uses the fact that the region began empty.

Both rules discard response points containing a friendly stone in any
supplied prior board. Each retained point is also free of friendly stones
before and after the extension, and remains so during the opponent's turn.
A response there cannot repeat any of those positions.

### Two protected pockets in a larger region

A large area need not become entirely vital. For `miai-separator` take
a region `R` whose whole boundary belongs to the target `T`. Think of a
pair of vacant vertices `{x,y}` as gates. Require `x` to touch the
target and `y` to touch either the target or `x`. Remove the two vertices
from the graph. At least two of the remaining components must have
every point adjacent to `T ∪ {x,y}`. Other components may
have uncovered points or invaders.

Choose an opening `x` incident to at least two qualifying pairs whose
other endpoints are safe under the history test. Both endpoints are
liberties of the extended chain. One opposing play cannot capture the
chain or take both endpoints. Whichever free endpoint the owner fills,
the two associated components become vital. If a component is full
of invaders, closure captures them before checking suicide. Any point
emptied by a capture is also adjacent to the enlarged chain. The
opponent cannot fill the last liberty inside a sealed pocket while
another liberty remains. This proves the
response without constructing any opponent position.

The solver finds all qualifying endpoints in one depth-first traversal
per opening. Low-link numbers identify the pieces separated by each
possible endpoint. Subtree counts tell which pieces have every point
covered. The verifier independently removes the submitted vertices and
checks the resulting components directly. A subset of responses is a
valid witness if it still includes two safe, distinct choices.

In the 21-point region of `two_pockets.txt`, C7 seals C8. The pairs
with G7, G6 and E3 give the second regions {G8}, {G7,G8} and {E2}
respectively. The center can even contain an opponent, as shown in
`invaded_pockets.txt`. In `occupied_pocket.txt` the invader is at
G8 itself. Closing at G7 captures the stone, creating the second eye.

### Three gates

The same geometry gives a second theorem. Form a hypergraph whose
vertices are empty intersections of the target-enclosed region. A set
of three vertices is an edge if it joins the target and removing that
set leaves at least two fully covered components, counting every
point even if an invader occupies it at the start.
The solver works with unordered sets. It generates no opponent boards.

The opening `x` touches the target. Require at least two distinct
response points `y` touching the target or `x`. Each pair `{x,y}`
must belong to at least three edges, with distinct finishing points
`z` touching the target or one of the pair. Every response and finish
must pass the earlier-history test. The proposed opening receives the
ordinary legality check.

After the opening, the target has at least two liberties and cannot be
captured on the opponent's turn. One opponent play can block at most
one response. Whichever free response is chosen, at least two finishes
in its row are still free. They are liberties of the joined chain. The
second opponent play can block just one more, so an available finish
completes the three-point separator.

The opponent has had at most two additional placements.
A wholly occupied component is one connected enemy chain,
and closure captures it. A component sealed earlier cannot be filled
completely while the enclosing chain has spare liberties. Each of the
two components therefore gives a vital region even after interference.
Every added friendly stone remains connected to the target, and a new
friendly point excludes repetition of the intervening positions.

For example, G5 in `three_gates.txt` has the following witness.

| Free response | Possible finishes |
| --- | --- |
| C6 | F6, G6, F4 |
| F4 | C6, F6, G6 |

The verifier checks every listed edge by direct component counting,
independently of the hypergraph generator. The generator has no size
cutoff. It separates two cases.

* If any gates are adjacent or diagonally opposite in a complete unit
  square, use the first such pair in a fixed order. One low-link pass
  finds every third point giving enough covered components.
* Otherwise each gate must already touch the target. Group its neighbors
  by paths of length two bypassing the gate, taking the transitive
  closure. The intermediate corners on these paths cannot be other gates.
  With `k` groups, deletion adds at most `k − 1` components. Add these
  bounds for the three gates. A sum below one cannot produce two eyes.
  If more than nine points lack contact with the target, at least
  one component will fail the eye test. Each gate covers at most three
  new points. In this case the bound must reach two. On a tree of target
  liberties the sum gives the exact increase, by counting remaining
  vertices and edges. Else apply the same low-link test as above.

Large regions can have cubically many valid triples. Cache the finish
sets as bit masks. Retain every qualifying opening but present at most
eight responses and eight finishes per response. Even a subset suffices
when it passes the two and three thresholds. For full tables call
`go_triple_cut.triple_cuts(diagram)` directly.

### Four gates

In a region bounded only by the target chain, a defender can
start away from the wall. The following conditions on the initial graph
suffice for a `four-gates` certificate.

1. The opening `x` has at least two candidate neighbors `y`. The
   opening, neighbors, anchors and finishes must all start vacant.
2. For each pair `{x,y}`, at least three anchors `a` touch both the
   pair and the target. Each anchor is a liberty of both.
3. Each such triple has at least four finishes `z` touching the
   target or triple. Removing the four distinct points from the
   region leaves at least two components whose every point touches
   the enlarged target. Other components can remain open.

As before the opening is checked directly, and no later choice can
have held a friendly stone in the supplied history. An opponent has
one play between consecutive friendly turns. After `x` at least two
neighboring points are free, protecting the opening. The target has at
least three anchor liberties. One opposing move cannot take either
chain and leaves a free choice of neighbor.

Take any such neighbor. At least two of its anchors are still free,
so neither the pair nor the target can fall on the next enemy turn.
Take a free anchor to connect them. At most two of the four finishes
have been occupied. The two or more remaining liberties protect the
joined chain. One further enemy play leaves a finish available. As in
the three-gate proof, a fully occupied pocket is captured at closure
and both protected components become vital regions. Each friendly turn
adds a new friendly stone, excluding repetition within the strategy.

Existing enemy stones may lie inside the protected components. Count
every occupied point in the coverage test as if a capture might free
it. This ensures every resulting vacancy touches the enlarged target.
If a whole component is occupied when it closes, its invaders are
captured. For example, in [Diagonal answer](examples/diagonal_answer.txt)
White already occupies C4. Black D3 retains two neighboring choices,
each with enough unoccupied anchors and finishes. The verifier checks
all four-point cuts against the original chamber including C4.

In `square_sixteen.txt`, C4 has neighbors D4 and C3. With D4 the
anchors are C5, D5, B4 and E4. Choosing B4 gives five finishes,
C5, D5, E5, E4 and E3. The verifier floods the original graph for each
submitted set of four. The generator uses one low-link pass per
adjacent pair and anchor, at most quadratic work in the region size.

### A diagonal with two connections

In a 4×4 square the [diagonal proof](DIAGONAL.md) permits invaders
at eight specified points. A reserve pair covers the far center.
A reflection fixes the opening and exchanges the two connections
to the wall. Blocking both ways to close the eye uses all opposing
turns outside the reserve and leaves the far center free. The
verifier checks the submitted orientation against the original board.

### A preferred side connection

The [side defense](FLANK.md) covers attacks on the same or opposite
sides of a 4×4 square. With the preferred connection, the first two
opposing turns can leave at most one of two sets with a single choice.
Using both turns on the smaller set instead frees a central connection.
The full argument checks the other anchor and every eye boundary.

### A bridge across two central points

With two adjacent central vacancies in a 4×4 square, the
[bridge argument](BRIDGE.md) needs seven additional free points
along the wall. Each connection supplies a pair and a disjoint
triple. Attacks exhausting the pair leave the other central
vacancy and two ways to close the upper edge free.

### Making eyes along strips

Let `e₁…eₙ` be consecutive points in a straight line. All must be
vacant target liberties except that `e₁` can already contain an
opposing stone. The parallel backing row `b₁…bₙ` is empty,
with `bᵢ` next to `eᵢ`. Require `n ≥ 2`, and require `b₁` to touch
the target. The opposite flank and both ends of the edge row are
bounded by the target or by the edge of the board. Check prior friendly
occupation on every possible friendly placement, including all reserve
strips. The original ko prohibition only applies to the opening.

Start at `b₁`. After extending through `bᵢ`, take `eᵢ₊₁` on the next
friendly turn if it is free. This closes an eye along `e₁…eᵢ`. If
blocked, extend to `bᵢ₊₁`. At the end, the last backing stone closes
the whole strip. This is a single invariant for all lengths.

Before each opposing turn prior to closure, the earlier opposing plays
must have occupied exactly `e₂…eᵢ`. Otherwise the defender could have
closed already. Thus `eᵢ₊₁` and `bᵢ₊₁` are distinct liberties of
the enlarged target. The latter touches the current backing stone.
Occupying the edge leaves the next backing point free. Every friendly
stone joins the target. At closure a wholly occupied prefix is captured
before the suicide check, even if it began with a stone at `e₁`.
Each vacancy in the prefix touches the new backing, making this a
vital region.

One separate vital region bounded solely by the target suffices for
the other eye. Another sufficient condition is **three reserve strips**. All four
strips must be pairwise disjoint, including backing rows. The generator
finds a triangle in the disjointness graph of the possible reserves.
Only the last opponent play before closure can lie outside the starting
strip. One more play occurs before the next friendly turn. At most two
reserves can be touched, so repeat the strip argument on an untouched
one. The first eye persists. No opponent position is constructed.

The `strip-life` witness stores both rows in order. In `four_bays.txt`
one proposed opening is B11. Close at C12 if available. If C12
is blocked, take C11 and apply the same rule to the next column.

### Using the tail as a reserve

Two disjoint reserves suffice with one extra condition on the
starting strip. The far backing point bₙ must also touch T, and
the strip must be at least six points long. Five suffice if e₁
already contains an enemy. All three strips are disjoint.

Let t be the length of the first eye. Call it long at t ≥ 5, or
t ≥ 4 if e₁ began occupied.

* **Short eye.** Its closing stone eₜ₊₁ caps a tail of n−t−1 ≥ 1
  points. Use that tail in reverse from bₙ, or one of the two
  reserves. At most two opposing plays could have disturbed these
  three choices. A one-point tail closes as soon as bₙ is played.
* **Long eye.** The opponent occupied e₂ through eₜ to prevent
  earlier closure. If e₁ is occupied too, closure captures the whole
  prefix. Otherwise the opposing stones have only e₁ as a liberty.
  They cannot fill it. Each reserve originally supplied at least
  two liberties of T, its first backing point and second edge point,
  and at most two such liberties were taken. Capture at e₁.
  Either way, an empty path of length at least four remains with
  the opponent to play. Take an available internal cut to split the
  path, capturing a filled singleton if needed.

The permanent opening b₁ excludes all supplied earlier boards, even
if e₁ contained a friendly stone in a past position. Every subsequent
friendly play is the first friendly use of its point in this strategy.
In [Short intruder](examples/short_intruder.txt), B3 works on the
five-point strip because B2 already contains an opponent.

### Rectangular chambers

The [rectangle theorem](RECTANGLES.md) handles all empty rectangles
with one side at least six and the other at least three, plus 4×5
and 5×5. The four walls must exist and belong to a single target
chain. For a height of at least six and a width of at least five,
only the outer two layers must be empty. For other supported dimensions
the entire chamber must be empty. No required point may have held a
friendly stone in the supplied history. The center may include enemy
or friendly stones when all required points lie along the perimeter.
For smaller rectangles other rules can already prove life or capture.

A [three-wide chamber ending at the board edge](RECTANGLES.md#a-three-wide-chamber-at-the-board-edge)
also qualifies when the other three sides belong to T. The opening
starts at the middle of the end opposite the board edge. Include the
last row in the pairing argument because it has no backing wall.

The `rectangle-life` certificate is the ordered triple of corners
`[origin, end, across]`. Orient the chamber with the origin at top
left, the end at bottom left and the across point at top right.
The opening is the point immediately to the right of the origin.
Verify the interior, dimensions, exterior perimeter, history and
opening directly. The proof accounts for two opposing plays that can
interfere away from the first strip and the case where those plays
obstruct opposite corners. No future boards are checked.

### Three sides with independent lengths

The [three-sided proof](THREE_SIDES.md) uses two columns down each
side and two rows across the top. The left side needs six points,
the right needs three and the top needs four. Both side strips end
at two target stones. The center can open onto the rest of the board.
The `three-sides` frame records the start, left endpoint and top-right
corner. The verifier measures the opposite side from that corner and
checks both end caps, even if the strips have different lengths.

### When the attacker moves first

`FORCED_LIFE` guarantees the defender can live with a response.
It does not assert pass-life. A response table needs at least two
distinct keys `y`, each a current liberty of the marked chain T.
The goal is to secure two fully covered components
in a region bounded solely by T. A separate vital region
bounded solely by T can supply one of the two.

* An empty list at `y` means that removing `y` alone gives the
  required components.
* Otherwise at least three distinct finishes `z` must be listed.
  Each is an empty neighbor of T or `y`. For each pair, deleting
  both points provides the required components.

No response or finish may have held a defending stone in the supplied
history. The current ko prohibition applies to the attacker. Two free
response points protect T from capture. One attack can block only one,
so take a remaining key. If the row needs a finish, at least two are
still liberties. Another attack can block only one more. Take a free
finish. At closure any fully occupied pocket is captured. An independent
eye cannot be filled while T retains an outside liberty. The verifier
checks only the supplied point sets by direct component counting.

In `safe_six.txt` the defender can choose B3 or C3. After B3 the
finishes are C4, C3 and C2. After C3 they are B4, B3 and B2. The
attacker cannot fill all three before the defender chooses a finish.

### Pairing liberties to force two eyes

[The pairing proof](EYE_PAIRS.md) uses bipartite matching for coverage
and an implication graph for separation. The latter proves that avoiding
every singleton eye would force a Boolean variable to equal its own
negation. A `FORCED_LIFE` report can give the pairs directly. A
`pair-life` move proof includes a separate opening to play first.
Only the matching and the marked board are needed for verification.

### Eight pairs of attacks

In a 4×4 chamber the four rotations of a diagonal defense work
simultaneously when the only invaders are at corners. [Two pairs
per rotation](DIAGONAL.md#when-the-attacker-moves-first) partition
the chamber. Each pair avoids the eight points required for its
response. The `rectangle_defense` certificate includes these zones
and the corresponding reserve and connection points.

### Four attack zones

For a fully enclosed rectangle at least 6×6, protect the outer two
layers and the four points two steps inward from each corner along
both axes. All must start empty and free of prior friendly stones.
The [first attack proof](FIRST_ATTACK.md) partitions the outer layers
into four disjoint zones by rotation. For each zone it supplies an
opening on a side the attacker has left free. The resulting
`rectangle_defense` certificate contains the oriented rectangle and
the four responses. Its verifier reconstructs the zones from the three
corners without placing any stones.

In a puzzle already containing a single opposing stone in those layers,
`rectangle-response` verifies an actual opening. The frame must put
the intrusion on one of the last two rows, outside the first two
columns, with all other protected points clear. Reversing the order of
the axes before rotating gives a second family of valid orientations.

For a chamber four or five points wide and at least five points long, use
[reflections](FIRST_ATTACK.md) to divide the area into quadrants.
The initial intruder must be outside the first two rows and first
two columns. At width four the entire chamber is protected. At width
five the extra inner points coincide in the middle column, leaving
two distinct points to protect, or one for a square.

### Blocking sets

A second proof of `FORCED_LIFE` works with a family of three-gate
or four-gate certificates. Require at least two target liberties.
Every point in a plan, including its first response, must pass the
prior-history test for the defender. The attacker's ko restriction
does not constrain the defender's next turn.

Associate a set of blocking points to each choice. A finish is blocked
by its own point. A parent requiring at least `k` of its `n` choices
is blocked by its own point or any point belonging to **more than
`n − k` distinct child sets**. Count each point once per child even
when it occurs in several rows beneath that child. This is a sum of
incidence vectors followed by a threshold. For the whole family only
one intact plan is needed, so the final test is whether the intersection
of all the opening sets is empty.

One attack cannot capture T and occupies at most one point. The
intersection test guarantees an intact plan. Remove the first attack
from the table throughout. For three gates skip rows with fewer than
three finishes. For four gates discard anchors with fewer than four
finishes, then neighbors with fewer than three anchors left. Either
way, at least two choices remain after the plan's first response.
Use the ordinary gate proof on those surviving choices. The one extra
intruder does not change the closure argument for an initially empty
pocket. No attack positions are constructed to compute these sets.

For the 4×4 chamber `square_sixteen.txt`, each central defensive
response is blocked by itself and its two adjacent central neighbors.
No point is in every set. An initial attack at C4 leaves the plan
starting at D3. The same construction can fail on a nearby shape.
The 3×5 example has just one certified opening, so it cannot pass.

## Immediate capture

For `last-liberty` the attacker plays the only point in `L(T)`. The verifier
checks legality and that every original target stone disappears. The
longer capture strategies below have additional requirements.

## Sealed chambers

Let `R` be a region for the **defender's** color. The chamber rules require
`N(R) ⊆ T` and `L(T) ⊆ R`. The chamber is bounded by the target alone, and
the target has no outside liberties. The stones of `N(T) − R` are the
attacking wall. Invaders inside `R` are separate from that wall.

If the wall is empty, the board edges and target already seal the chamber.
Otherwise every outside chain touching the target must survive until the
target falls. The solver first tries an attacking pass-life certificate
independent of the target's liberties. If that fails, the finite
[liberty-race bound](#a-finite-liberty-race) can suffice. The same chamber
geometry, vital point, and [repetition check](#repetition) apply either way.

No outside chain has a liberty in `R`, since only `T` borders the chamber.
Any region for the attacker meeting `R` lies inside `T ∪ R` and contains an
empty point in `R` if it contains any empty point at all. Such a region
cannot be vital to an outside chain. Consequently, even if a supplied
certificate contains extra regions there, the outside chains keep their
own vital regions during the attack.

The defender cannot leave the chamber through the wall. Every local
defensive play used in the following arguments joins `T`, so the defender's
stones remain in place until `T` falls.

### Stars and small chambers

A star has a center adjacent to every leaf, with no edges between leaves.
Every leaf must be a liberty of `T`. The center need not touch `T`.

| Graph | Shape | First attacking move |
| --- | --- | --- |
| `K1,2` | Straight three or bent three | Middle of the path |
| `K1,3` | T four | Branching point |
| `K1,4` | Cross five | Center |

`star-nakade` takes the vacant center. If the center already contains an
attacker, `finish-nakade` takes any remaining leaf. All the invaders then
form a single chain adjacent to every vacant leaf. Each nonfinal attacking
extension has another leaf as a liberty. Filling the last one captures `T`.

A defender can capture the invading chain only by occupying the final leaf.
The newly vacated space consists of the center and the leaves previously
held by the attacker. This is a smaller star, possibly just one or two
points, because at least the defender's last stone now belongs to `T`.
That stone also makes the vacated center a liberty of `T` even when the
center initially had no contact with the target. The attacker moves first
in the smaller chamber. Its size strictly decreases at each defensive capture.

`small-nakade` handles the base cases directly when every empty point touches
`T`. One liberty gives immediate capture. In an empty adjacent pair either
point starts the attack. If the defender takes that stone, a single liberty
remains for the attacker to fill.

See Richard Hunter's [three-point nakade discussion in British Go Journal
204](https://www.britgo.org/files/bgj/bgj204yly.pdf#page=8) for the vital
point and the importance of the surrounding chains.

### Square four, including an invasion in progress

`square-nakade` recognizes a four-cycle, a two-by-two square on this grid.
Every vertex, including any occupied corner, must touch `T`.

- An empty square admits any corner. The opening stone has two liberties,
  so the defender cannot take it immediately. Extend along a vacant edge.
- With a single existing invader, choose either corner adjacent to it.
- With two or more existing invaders, any vacant corner completes or extends
  a connected chain, even if the two initial stones were diagonally opposite.

An adjacent pair touches both other corners. Once the attacker has such a
pair, its connected invasion reaches every remaining vacancy. The defender
can capture it only on the final empty point. Such a capture leaves a
connected proper subset of the cycle empty. It is a single point, an
adjacent pair, or a three-point path. The attacker moves next, and the
preceding induction applies.

### Bulky five and rabbity six

`bulky-nakade` requires an empty region of five or six vertices. A hub `h`
touches all other vertices except one opposite corner `d`. Two neighbors of
`h` also touch `d`. On the square grid no two neighbors of `h` are adjacent,
so this is a four-cycle with one or two extra leaves at the hub. All vertices
except possibly `h` must be liberties of `T`. The conventional shapes are
illustrated in [British Go Journal 163, diagrams 5 and
6](https://www.britgo.org/files/bgj/bgj163.pdf#page=8).

Take the hub. If the defender takes `d`, every remaining point touches the
hub. Otherwise at least one of the two common neighbors of `h` and `d`
remains free. Taking that neighbor gives the invading chain access to
every vacancy, including `d`. The hub initially has at least three liberties,
so the defender cannot stop this extension by capturing it immediately.

Fill the remaining hub neighbors before playing at `d`. If the attacker
occupies the final liberty, `T` falls. If the defender instead takes the
invaders, their stones occupy only the hub and some of its neighbors.
The vacated chamber is therefore a strictly smaller star. This order of
play is essential to the reduction.

### Connected invasions in chambers of up to seven points

The `cover-nakade` rule handles chambers that already contain attackers.
Choose a hub and call its neighbors inside the chamber the arms. All
vertices except possibly the hub must touch the target, even occupied
ones. After the proposed move the hub must be occupied by the attacker.
At most two points may lie beyond the hub and arms.

* One such point can be reserved until last. It must be vacant and
  either already touch the invasion or have two free arms leading to it.
* The other can be a corner of a square. Two arms touching that corner
  must already be occupied by attackers. The corner may itself be occupied.
  If there are only two arms, the hub must already touch the target.

Every invading stone now belongs to one chain. If the reserved point
does not yet touch that chain, its two free arms are both liberties.
The defender cannot capture the chain or block both arms in one play.
If the defender occupies the reserved point, coverage is complete.
Otherwise take a free arm. The reserved point is a liberty for that move.
For example, White D7 in `twin_squares.txt` can reach E6 via E7 or D6.

The chain now touches every vacancy. In graph theory this is a
*connected dominating set*. Every remaining
empty point also touches the target. Take available arms first, then the
square corner if available, and finally any reserved point. Each extension
stays connected. Before the last vacancy is filled the invasion always
has a liberty. Taking the final point captures the target.

If the defender instead takes the final vacancy, the invaders disappear
and the attacker plays first in a smaller empty chamber. The reserved
point cannot be among those vacated. Without the square corner, the
vacated points are a star or a one- or two-point base case. With the
corner they are a square plus zero, one or two extra arms. Both arms of
the square were occupied from the start. For a plain square the hub
touches the target either by the initial test or through a missing arm
now occupied by the defender. Thus all hypotheses of a previous case
hold, even when the defender has passed until the last vacancy.

For example, White D7 in `invaded_seven.txt` connects the invaders.
D6 is an arm, C8 is the square corner and F7 is reserved. A defensive
capture can expose at most six empty points. This also explains the
seven-point limit of **this reduction**. In a larger chamber a defender
passing until the final vacancy can leave at least seven empty points,
beyond the current empty-chamber theorems. No conclusion about such a
position follows from this limit.

### A finite liberty race

`liberty-race` applies the same capture strategy even if the attacking
wall lacks a pass-life proof. Let `n = |R|`, counting any existing invaders.
A phase begins with the attacker to play and ends when one side captures
inside the chamber. In a phase of size `k` the attacker fills one point
on each turn. There can be at most `k − 1` defender turns before the phase
ends. A defensive capture uses at least one of those turns **inside** the
chamber and leaves at most `k − 1` points for the next phase.

Thus an upper bound `U(k)` on defender plays **outside** the chamber obeys

```text
U(1) = 0
U(k) = max(k − 1, k − 2 + U(k − 1))
     = 1 + (k − 1)(k − 2)/2             for k ≥ 2.
```

| Chamber size | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | --- | --- | --- | --- | --- | --- |
| Maximum outside plays allowed by the bound | 1 | 2 | 4 | 7 | 11 | 16 |
| Sufficient liberties per outside chain | 2 | 3 | 5 | 8 | 12 | 17 |

The rule requires **each** wall chain to have strictly more than `U(n)`
liberties outside `R`. A defender move can consume at most one original
liberty of any given chain. The attacker plays only inside `R`, away from
those liberties. Even if a liberty is shared by several wall chains,
each chain retains at least one original liberty throughout. Equivalently,
if some wall chain were the first to fall, the chamber argument up to that
moment would already bound the number of outside plays below the number
needed to capture it. A tie supplies no proof.

### One private eye and shared liberties

Take a sealed chamber of **any** size containing invading stones.
Apply the full-area history guard and require independent pass-life for
any exterior wall. For `private-eye`, a proposed opening must touch all
invading chains, joining them into a single chain `A`. For
`dominant-invader` the defender moves first, and `A` must already be
connected. The following test uses the original graph, removing only
the proposed opening from the vacant points when applicable.

Flood every empty component touching the target. Call their union
`P`. It must be nonempty and every point in it must touch `A`. The
remaining vacancies are private. Choose one connected component
`Q` among them. It is bounded only by `A` and possibly the board
edge. **Every point of Q must touch A.** An uncovered point could
let the defender retain a liberty while occupying every adjacent
point of the invading chain. This would remove the private liberty
needed by the proof.

While the target lives it needs a liberty in `P`, which is therefore
also a liberty of `A`. The defender cannot fill a private component's
last vacancy. Doing so would capture nothing and leave a connected
group with no liberties. Conversely a play in `P` cannot capture
`A` because a liberty in `Q` remains. Thus the invader cannot be
the first chain captured.

Keep taking liberties of the target. Each attack joins `A` and
permanently occupies a fresh point in `P`. Removing detached defenders
can only reopen other points there. The marked chain must be captured
within `|P|` more attacks. Permanent growth excludes internal repetition.

In `private_eye.txt`, White C5 isolates C4 in a 4×5 invaded chamber.
Black still has all five liberties B6 through F6. White shares every
one and can keep C4 open. Filling C4 in the starting diagram would
remove the reason this proof works.

### Pairing the escape points and the private eye

`pair-private` and `paired-private` extend the argument to deeper
vacancies. Keep the same P and a chosen Q. For each point of their
union that does not touch A, assign two neighboring empty points
that already touch A. The pairs must be disjoint. The two endpoints
necessarily lie in the same component as the point they protect.
The generator uses a bipartite matching with two copies of each
uncovered point. The verifier checks the supplied pairs directly.

Before each defending turn, both points of every fresh pair are
liberties of A. If one is taken, claim its mate. Otherwise claim
either point of any fresh pair. Each claimed point joins A, and
the next untouched pair supplies two liberties. The last such play
leaves every residual point of P and Q touching A. If T is still
alive it has a liberty in P, which also protects A.

At least one point of Q remains outside A. If Q needed a pair, each
originally uncovered point is outside all pairs and stays outside A.
If it needed none, A never plays there. Any residual component in Q
completely filled with enemy stones loses those stones when enclosed.
Thus at least one private vacancy remains and the shared-liberty
argument applies. The proof needs at most one play per pair, then
at most |P| further attacks. A supplied attacker-first move must
first connect the invading chains. With the defender to play, A must
already be connected.

In [Deep corner](examples/deep_corner.txt), Q consists of A5, B5 and
A4. Its inner point A5 has no contact with White. White must first
secure B5 or A4, answering a threat to either by taking the other.
In [Private seventeen](examples/private_seventeen.txt), White C3
seals C4 and leaves nineteen reachable points. B2 needs a connection
via B3 or C2, and S2 needs S3 or R2. Taking one point from each pair
secures both ends before White fills the remaining liberties.

## Shared liberties against an independent wall

`shared-liberties` also handles targets with no sealed chamber. Let
`L = L(T)`, with at least two points, and let `S` be the union of the
attackers' certified chains. Require all of `N(T ∪ L)` to belong to `S`
and every supporting region to be disjoint from `L`. The attacker can then
extend the wall into `L` without spending its own life certificate.

Partition `L` into shared liberties `L ∩ N(S)` and the remaining inside
points. The rule needs at least one shared point. The inside set may be
empty, a singleton, or an adjacent pair. Two disconnected inside points
could be separate eyes and fail this test.

Play at any shared point and keep taking the original shared points that
remain free. These moves join the living wall. Every defender move in `L`
connects to `T` and consumes a liberty. The enclosure prevents escape, and
no wall stone can be captured. Once shared points are exhausted, at most
two adjacent liberties remain. A surviving point next to the extended wall
can be filled directly. Any remaining isolated eye or pair falls by the
small-chamber argument. The initial shared play remains attached to the
wall throughout.

## Advancing a living wall

Let `A` be the union of **complete empty components** touching the
target `T`. These include every point the target could approach through
empty space, even points several lines away. Require all of
`N(T ∪ A)` to belong to certified attacker chains `S`. None of their
supporting regions may intersect `A`. Board edges need no stones.

Call `P = A ∩ N(S)` the ports. Any play there is permanently connected
to the living wall. For `sweep-wall`, choose an opening `m` in `P`.
Its vacant neighbors are now ports too. Require the uncovered set
`A − (P ∪ N({m}))` to be empty, a singleton or an adjacent pair.
If that condition already holds for `A − P`, the proof also works
with the defender playing first (`swept-wall`).

On each attacking turn occupy a vacant port, including ports freed by
captures. Each such turn permanently adds a wall stone, so there are at
most as many such plays as ports. The target cannot connect through the
wall. Nor can it gain liberties beyond the enclosure. On the first
attacking turn with no vacant ports, only the uncovered set can supply
liberties. One liberty allows immediate capture.

If two liberties remain, both are points of the adjacent pair. Taking
one is legal via the other. Capturing any detached defender chain this
way cannot open a liberty for the target, since such a chain would
already belong to it. It cannot touch the second point either, since
that would have been another liberty of the detached chain. A defense
on the second point must therefore capture the first stone to avoid
suicide, leaving one final liberty. No other defense prevents capture.
The history guard covers all of `A`, including the distant points.

### Establishing the wall in one move

The `anchor-wall` rule derives candidate points from splits, connections
and eye extensions of attacking chains on the boundary. It checks one
proposed move, then requires an attacker life certificate that includes
the new stone. The entire post-move enclosure must satisfy the stronger
defender-first condition above. The attacking stone belongs to a wall
chain and remains permanently present, so later positions cannot equal
the original input. The earlier-history guard still applies.

In `inner_wall.txt`, White F6 separates E6 and G6. Both eyes are
independent of the 28 open points between White and Black. A capture
of the invading chain is impossible under the wall strategy. This
removes the need to classify a large empty chamber after a recapture.

### Pairing routes with Hall's theorem

There can be many interior points beyond the ports. An opening `m ∈ P`
attaches to the independent wall, giving direct access to any interior
neighbors of `m`. Let `U = A − (P ∪ N({m}))` be everything still
uncovered. Put two copies of each point of `U` on the left side of a
bipartite graph. On the right put the remaining ports. Join a copy to
each adjacent port. A matching covering the entire left side assigns
two **private, distinct** ports to every interior point.

By Hall's marriage theorem such a matching exists exactly when

```text
|N(B) ∩ (P − {m})| ≥ 2 |B|    for every B ⊆ U.
```

Each set of copies has the same neighbors as the whole set of copies
of its represented points, so testing both copies suffices. The solver
uses augmenting paths instead of enumerating subsets. A failure to
augment exposes a set of reachable demands with too few adjacent ports.
The JSON verifier needs only the selected edges. It checks adjacency,
coverage, two ports per demand, and disjointness across the assignment.

An untouched pair starts with both points free. If the defender takes
one, immediately claim the other. If no pair is threatened, claim one
point of any untouched pair. One defense can threaten at most one pair
because of disjointness. Each attacking stone joins the permanent wall.
After all pairs are secured, every remaining point in the enclosure
touches a permanent attacker. The wall can fill them in any order,
including points freed by captures. The number of permanent stones
strictly increases until the target falls.

`pair-wall` certifies the opening and its remaining assignment.
`paired-wall` uses both copies of **every** interior point with all ports
initially available. In that case even the first defender move cannot
defeat the pairing strategy. The same full-area history guard applies.

In `staircase.txt`, H9 covers H8 directly. White can still reach E5
using E6 or D5 and B2 using B3 or A2. In `staircase_gate.txt`, the
missing G8 route makes H9 the only opening certified by this rule.

### Partial pairings

The matching can omit a singleton or an adjacent pair of required
points. Secure an extension from each assigned pair as before. The
remaining unassigned points outside the reach of these extensions are
a subset of the omitted set. The small-eye argument closes this final
pocket. `pair-pocket` checks the assignment after the proposed opening,
and `paired-pocket` checks it with no port taken in advance. In
`two_gates.txt`, A2 leaves E5 covered by E6 or D5, with only H8 and H7
outside the sweep. Starting with the defender instead, A2 can save the
target with one more friendly play.

To find an omission, color the grid like a checkerboard. Each demand
uses ports of the opposite color, so the two matching problems are
independent. An adjacent pair omits at most one demand of each color.
After removing demands covered directly by the opening, repair the
maximum matching. More than two unmatched copies of one color cannot
be fixed by dropping a single demand of that color.

For each unmatched copy, follow alternating paths through the occupied
ports and their owners. Every neighboring port is used inside the
reached set of demands. At least one copy there is unmatched, so Hall's
condition fails inside that set. The one omitted demand of that color
must belong to **every** such set. Test the intersection and require
adjacency if both colors need an omission. The verifier needs only the
submitted disjoint edges and the geometry of what remains.

### Counting outside liberties during a sweep

Let `A` contain all empty components touching the target and let
`n = |A|`. The full boundary of the target together with `A` must
consist of opposing stones. Count liberties **outside** `A` separately
for each of their chains, including those touching only the target.
Require a port and the same history guard on all of `A` as above.

With the attacker first, `sweep-race` requires each count to exceed
`n − 1`. The opening extends a wall at a port. Add its neighbors in
`A` to the original ports. The remaining interior must consist of at
most two adjacent points. With the defender first, `swept-race` requires
each count to exceed `n` and the same small interior **before** any
extension. The current player's ko restriction applies to that turn only.

Suppose no wall has yet fallen. A play on a vacant port joins a wall,
so each port costs at most one attack. Captures of detached defenders
can reopen a port only if the attacker has yet to occupy it. The
adjacent-pair argument above costs at most two attacks, even if the
second takes back the first point. Thus capture takes at most `n`
attacks. Prior to that capture, the defender can play at most `n − 1`
times when second, or `n` when first. Each such play can consume at
most one original outside liberty of any one chain. This rules out a
first wall capture throughout the argument.

Each nonfinal attack occupies a point never previously attacked. A
final retake removes the marked target, present throughout. Neither
can repeat a board from this strategy.

The same budget works for `pair-race` and `paired-race`. Each secured
port persists while the wall stands, and every assigned point touches
a secured port. Every extension thus costs at most one attack per
point. If the matching is partial, charge the small-eye finish to the
one or two omitted points. The total still cannot exceed `n`.

## When the defender plays first

`FORCED_CAPTURE` claims that the opponent can force capture even when
the owner of the target plays first. It does not recommend a move. Its
`capture_certificate` identifies a rule, the complete area and any
supporting wall. The claim ends at capture of the marked chain.

For the first three cases the chamber must be sealed. Every outside wall
chain must have independent pass-life. Board edges can replace the wall.
The finite race bound used for an attacker moving first does not suffice.
A pass or a move outside the chamber leaves the existing attack intact.
The only local defenses are covered by these arguments.

* **One or two points.** A defending play in an adjacent pair either
  leaves one liberty or captures a single invader, again leaving one
  liberty. Filling a lone empty eye without a capture is suicide.
* **Empty square.** All four vertices must touch the target. Filling
  any one of them leaves a three-point path. The attacker takes its
  middle and the star proof applies.
* **Occupied center.** An invader occupies the center of a star. All
  leaves are empty liberties of the target. Filling one either leaves
  the center in place with fewer leaves or takes the invader on the
  last leaf. The latter leaves a single empty point for the attacker.

The fourth case uses the independent wall from the shared-liberties
theorem. Playing first cannot open an exit. Every local defense joins
the target and consumes one of the original liberties. If a shared
liberty remains, the wall can still advance. Otherwise only the small
internal eye can remain, and the attacker moves next.

The repetition test uses the attacker's color even with the defender to
play. A ko restriction on the defender's first move only removes a possible
defense. Every defending move inside the area adds a permanent target
stone until capture, preserving the argument below.

## Repetition

Every first move must pass the ordinary ko and positional-superko checks.
Immediate capture and pass-life proofs need no further attacking moves.
For a longer capture strategy, `history_clear` uses the original chamber
`R`, or the entire original liberty set `L` for `shared-liberties`.
Every board produced by an attacking play contains an attacker stone in
this set. If every supplied earlier board lacks such a stone there, no
attacking play can recreate one of those boards. Any earlier invasion
there blocks this particular argument, even when the actual position
might still be winnable.

Within a phase, each attack adds a stone. A defensive capture permanently
adds a defender stone to the target and shrinks the chamber. The same local
position cannot recur after an attacking move, even if the defender passes
or plays elsewhere. Final capture removes the original target, distinguishing
it from every preceding position in this strategy. These facts also apply to
the shared-liberty strategy, whose opening wall extension is permanent.

## Symmetry and verification

Rotations and reflections preserve adjacency, connectivity and set
containment. A valid move `v` on a position `P` transports to `g(v)` on
`g(P)`. The target, ko point, and all historical boards receive the same
transformation. Within one puzzle, the solver reuses proofs only for
symmetries preserving the complete input, including the side to play.

### Equivalent puzzles in a folder

Exchanging Black and White everywhere and changing the player to move
preserves the objective, liberties, legal moves and the certificate tests.
This operation has order two and commutes with every board symmetry.
Together they act as the direct product `D4 × C2`, with 16 elements.

For each diagram, normalize the colors so Black plays next, then choose
the smallest of its eight oriented keys. This gives equal keys precisely
for diagrams in the same orbit. If `g` takes the first puzzle to this
representative and `h` takes another puzzle there, the witness mapping
is `h⁻¹g`. The mapping acts on coordinates, including every region,
supporting chain and response point, and changes certificate colors as
needed. A nontrivial stabilizer can give several valid mappings.

Batch processing checks every transported proof against the original
input. Reusing an unresolved result proves nothing about life or death.
The folder verifier recomputes orbit membership and checks the supplied
claims without calling the solver.

### Counting puzzles with Burnside's lemma

For the finite set of marked diagrams on a fixed board size, count the
inputs left unchanged by each group element. A diagram includes the
**entire target chain** and the player to move. Exchanging colors changes
the turn, so each of the eight elements involving a swap fixes zero inputs.
For each purely geometric element, the grid and the target chain must both
map to themselves.

Burnside's lemma gives the number of orbits as the average of these fixed
counts. To see why, count pairs of a diagram and a symmetry fixing it.
Each diagram contributes its stabilizer size, so each orbit contributes
exactly 16 pairs by orbit–stabilizer. On 3×3 boards with no ko or prior
history the calculation in `audit_small.py` gives

```text
(78,244 + 20 + 228 + 20 + 1,324 + 1,148 + 1,324 + 1,148) / 16 = 5,216
```

The audit compares this count with direct canonicalization. It independently
generates the coordinates for each orientation and checks that status and
the set of suggested points agree within each orbit.

### Verifying a single puzzle

`solve` with `--output result.json` records the input and its witnesses.
`verify result.json` checks the embedded position, status, objective,
and individual move claims, including transported proofs. It never calls
`find_moves`. Add `--against` with a puzzle file and `--target` to check
the embedded input against an independent copy of the position. The
verifier shares board primitives and theorem checks
with the solver. The mathematical arguments above complement the executable
checks and regression tests. No rule promises to list every winning move.
