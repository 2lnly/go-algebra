# Making two eyes by pairing liberties

Try [Invaded pairs](examples/invaded_pairs.txt) or see the [marked board](docs/eye-pairs.png). Black's move is **D4**.
After that, claim one point of each pair below. Whenever White takes
a point in a fresh pair, take its mate. Otherwise start any fresh pair.

| Pair | What it protects |
| --- | --- |
| B5 or D5 | C5 touches Black even if its invader is captured. |
| B3 or D3 | C3 touches Black. |
| C6 or C2 | Together with one of the first two pairs, this closes a corner. |

If Black gets C6, the B5/D5 pair guarantees B6 or D6 becomes an
eye. If Black gets C2, the B3/D3 pair does the same for B2 or D2.
Every remaining empty point touches Black, so a second region is safe
too. The engine checks this argument on the original diagram.

## Rectangles of width three

Number the rows 1 through h downwards and call the columns L, M, R.
Suppose a single defending chain T surrounds the rectangle on all four
sides, h ≥ 3. Pair L and R across each internal row, and pair the
two ends of column M. These h−1 pairs are disjoint and all their
points are liberties of T. The opponent can play first. Even the
[setup with nine invaders](examples/nine_intruders.txt) works. The
four corners and the internal points of M may contain enemy stones.

Each internal M point touches a claimed point in its row. If the
defender claims the top M, the claimed side in row 2 isolates the
corner above it. The bottom M works the same way with row h−1.
All other corners are outside this singleton. This argument needs
no upper bound on h.

## An arbitrary shape

Let R be a connected component of the points outside the defending
color, with its entire stone boundary in the marked chain T. R may
contain enemy stones and touch the board edge. If the defender moves
first, fix an opening in R that is a current liberty of T. The opening
will join T. Let G consist of the remaining points of R with their
orthogonal edges. Keep even occupied enemy points in G. They could
become vacant by capture.

Choose disjoint pairs of current T liberties in G and check three facts.

1. Every point of G touches T, the opening, or **both** endpoints
   of at least one pair.
2. Selecting one point per pair always isolates a vertex outside the
   pairs when the selected vertices are removed. The solver checks
   vertices with at most two neighbors in G.
3. At least two vertices remain after removing one point per pair.

Every friendly placement, including an optional opening, is the first
friendly occupation there. Reject any that had a friendly stone in
the supplied history and any opening forbidden by immediate ko.
The initial ko restriction applies to the side to play.

### Why this works

Before the opponent plays, each untouched pair supplies two liberties.
At most one point in one fresh pair can be taken. Taking its mate, or
one point in any untouched pair if none was disturbed, joins T and
leaves every other untouched pair free. An optional opening also leaves
all pairs free. An opponent cannot fill the last liberty of T in this
process.

At the last friendly placement an isolated point must be vacant or its
occupant captured. The rules remove captured stones before checking
suicide, so this placement is legal. There is at least one other
component outside the selected vertices. Each component has all its
stone boundary in the extended T and must have a vacancy. Otherwise
an enemy chain there would have zero liberties. Every vacancy touches
T by condition 1. These are two separate vital regions.

### Proving that some tip is isolated

Use one Boolean variable per pair. Its two possible values select the
two endpoints, so each endpoint is its mate's negation. For a vertex
outside the pairs, ask what must hold to **avoid** isolating it.

* No neighbors means it is already isolated.
* A sole neighbor a must be left unselected.
* With neighbors a and b, at least one must be left unselected.

Ignore tips with any neighbor outside the pairs. Such a neighbor is
never selected. Also ignore vertices of higher degree. The remaining
conditions form a 2-SAT formula. For two neighbors add implications
from a to the mate of b, and from b to the mate of a. For a single
neighbor add an implication to its own mate. If the two endpoints of
one pair imply each other, avoiding every isolated tip is impossible.
Either choice would require its own negation. This graph check needs
no enumeration of the Boolean assignments or future boards.

The generator first matches two neighboring liberties to each point
needing coverage. It also tries opposite neighbors to preserve choices
near corners. It can add a spare pair for the last isolation condition.
The verifier reads the submitted pairs directly and independently checks
coverage and the implication graph. Other pairings and other ways to
make eyes may exist.
