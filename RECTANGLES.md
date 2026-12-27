# Two eyes along the boundary of a rectangle

For a three-wide chamber ending at the board edge, see the
[separate edge argument](#a-three-wide-chamber-at-the-board-edge).

In **Open seventeen**, Black C18 starts a strip along the left wall.
Close at B17 if possible. If blocked, extend at C17. Repeat down the
side. The length of the first eye determines the next argument.

The `rectangle-life` rule checks only three ordered corners in the
original diagram, the enclosing stones, the history and the opening.
The proof below explains why that geometry always gives a strategy.
The program never constructs the opposing positions in the proof.

## Hypotheses and coordinates

Let R have rows 1 through h, top to bottom, and columns 1 through d,
left to right. Assume **h ≥ 6 and d ≥ 3, or h = 5 and d ∈ {4,5}**, allowing
rotations and reflections. If one side is five and the other is
longer, use the longer direction as the height. Every orthogonal neighbor
outside R exists and is a stone of the same connected friendly target
T. In particular the proof requires actual stones beyond all four sides.
Assume suicide is forbidden, the owner of T moves first at (1,2), this
opening is legal, and the following points start empty with no friendly
occupation in the supplied history.

* When h ≥ 6 and d ≥ 5, use the outer two layers of R. These are rows
  1, 2, h−1 and h, together with columns 1, 2, d−1 and d. The center
  can contain stones of either color, or any combination of vacancies
  and stones consistent with the input rules.
* In the smaller cases use all of R.

The owner can force two vital regions for T. For example, in
`solid_center.txt` an opposing 5×5 block occupies the middle of the
9×9 chamber. All 56 required points are free.

Every future friendly placement here is the first friendly occupation
of its point. This excludes repetitions in the strategy and the supplied
history. Each required friendly stone survives. A change to a central
group cannot occupy an additional boundary point. Once a pocket closes
all its neighbors are part of the enclosing chain.

## A strip

An edge row e1,…,en consists of liberties of T, with T on its outer
flank and at both ends. Its parallel inner backing row b1,…,bn must
be clear, and b1 must touch T. Both rows start empty. Play b1.
After b1 through bi, if i < n, take e(i+1) if free, sealing e1 through
ei. Otherwise the opponent just took this cap. Play b(i+1), connected
to bi. The last backing point closes the entire edge. Until closure
every earlier opposing play was on the designated next cap. Thus e1
and that next cap are both free liberties before each opposing turn.
Any opponent deviation can be followed by immediate closure. A fully
occupied prefix is captured by the closing stone. The entire prefix
is adjacent to T, so this is a vital region. No stone adjacent to
the far end of the **backing** row is required.

## First strip and the long-prefix case

Take ei = (i,1), bi = (i,2). Let t be the length of the closed prefix.
For t < h the cap is (t+1,1). For t = h the backing itself completes
the enclosure. Immediately before closure e2 through et contain enemy
stones, since the opponent had to block each earlier cap. They cannot
have been captured while e1 was still a liberty.

If t ≥ 5 and the opponent filled e1 on the deviation, the closure
captures the whole prefix and leaves a bare path of length t. Otherwise
the enemy chain e2 through et has only the liberty e1. The opponent
cannot fill it, as T has many outside liberties (for instance its
untouched right edge, except at most two disturbances). Take e1 to
capture it, leaving an empty path of length t−1 ≥ 4. In both cases the
opponent moves next. There are at least two internal cut vertices of
the path. Occupy a free one, separating two vital regions. A lone
invader occupying an entire resulting singleton is captured. This
also covers t = h and, for h ≥ 6, t = h−1.

## Three columns and a short first eye

Suppose d = 3 and t ≤ 4. At most two opposing plays can lie outside
the strip used for the first eye. These are the final deviation and
the reply to closing the eye. If t ≥ h−2, every remaining point
outside the eye already touches T. The only interior column is the
backing itself, and its first remaining point touches the new tip.

Otherwise take (t+1,3) if it is free. This seals the top of the right
column through row t against the backing. If that entire prefix is
occupied, its invaders are captured. This gives a second vital region.

If (t+1,3) is occupied, at most one opposing stone can have interfered
elsewhere. The only remaining points that might lack contact with T
are in column 2, rows t+2 through h−1. Assign to each such point the
pair of side liberties in its own row. These pairs are disjoint.
Occupy the mate of any disturbed pair immediately. Otherwise take
one point of any untouched pair. Repeat this pairing rule until every
row has a friendly side stone. Each one joins T through the side wall.

There are 3h−2t−1 residual points. Two possible initial opposing stones
and at most 2(h−t−2) further placements leave at least h+1 vacancies,
even ignoring captures. At every stage at most h−t−2 of these can
fail to touch T. Thus the first eye persists and T is safe throughout.
At completion every residual vacancy touches T. The enclosing wall
and the first eye's cap keep the two vital regions separate.

## Five rows with t = 4

The original eye has length four and its cap is (5,1). With width
four the remaining columns 3 and 4 plus (5,2) all touch T via the
backing or the exterior wall. A second vital region already exists.

With width five the remaining area consists of columns 3 through 5
and the extra point (5,2). At most two enemy placements can occur there,
the deviation allowing closure and one turn after closure.

Use either of two clear horizontal strips from the right, on rows
1–2 or 5–4 and columns 5 down to 3. Top has cap (1,2). Bottom has
an extra edge point (5,2) already backed by (4,2) and capped by
(5,1), so reaching (4,3) closes it too. This bonus point can be
ignored when checking whether the bottom strip is clear.

If both strips are hit, the three points (3,3), (3,4), (3,5) are
empty. Play (3,4). Both alternatives (3,3) and (3,5) are liberties
of this stone and of T. One enemy play can occupy at most one, so
join T at either remaining point. Every other residual point now
touches T, including (2,4) and (4,4) via the center. Of sixteen
residual points at most three contain enemies and two are friendly,
so a nonempty vital region exists outside the first eye.

## Short prefix and four possible reserves

Assume d ≥ 4 and 1 ≤ t ≤ min(4,h−2). The first eye stays vital while T has other liberties.
At most two enemy plays can interfere outside the first footprint,
one deviation allowing closure and one turn immediately after it.
Consider these strips, each listed from its starting corner.

| Strip | Edge | Backing | Far cap |
| --- | --- | --- | --- |
| Top | row 1, columns d down to 3 | row 2, same columns | (1,2) |
| Right | column d, rows h down to 1 | column d−1, same rows | (0,d) |
| Bottom | row h, columns d down to 1 | row h−1, same columns | (h,0) |
| Left | column 1, rows h down to t+2 | column 2, same rows | (t+1,1) |

Each starting backing point touches the external wall. Top terminates
against the opening stone, including when t = 1 and (2,2) is empty.
Left has h−t−1 ≥ 1 cells on each row. For h = 7 and t = 4 its
opening (7,2) touches (8,2), and backing through (6,2) suffices because
(5,1) is the cap. For t = h−2, Left is a singleton closed immediately
by (h,2). In this case the last backing point of Bottom, (h−1,1),
is already the friendly cap of the first eye. Stop at (h−1,2), which
completes the backing and seals the whole bottom row. Ignore this
already occupied friendly cap when checking for enemy interference.

An untouched strip makes the second eye by the strip argument. The
only intersections of footprints are Top with Right, Right with Bottom,
and Bottom with Left. Thus two stones meeting all four must consist
of one in the upper-right 2×2 corner and one in the lower-left 2×2
corner. Every other required point outside the first footprint is
still empty in this exceptional case.

## Rounding the obstructed corner

Use Right from the bottom up. Name the nine upper-right points

```text
             d−2   d−1    d
    row 1     w     v     u
    row 2     W     V     U
    row 3     ·     s     t'
```

Exactly one of u,v,U,V is initially obstructed. March up the right edge
until closure or until s has been played. All opposing replies needed
to get to s lie in column d from row h−1 through row 3. Neither other
corner disturbance nor the original left strip touches this march.

After the opponent's answer to s, take U if free. This closes the
edge through row 3. For width four, w is the friendly opening stone
(1,2). If U is occupied but V free, take V. This automatically closes
the edge plus v. If both U and V are occupied, W = (2,2) is already
friendly for t ≥ 2. For t = 1, take W directly next to w. In either
case the extra pocket V and v is now also enclosed and vital.

The remaining argument assumes width at least five.
If U is occupied but V free, play V. After the
reply take u if free, otherwise v if free. The former caps the edge,
and the latter completes its backing. If both are occupied, play w.
Indeed three enemy stones U,u,v are then accounted for by the original
corner disturbance and the replies to s and V. Thus w is free. The
boundary closes around the right edge and the extra point v, also
adjacent to T.

The only remaining case immediately after the answer to s has **both
U and V occupied**. They account for the original corner disturbance
and the reply to s. Thus all points of the first two rows in columns
3 through d−2 are clear, as are u and v.

Play W and extend to the left along row 2. At a tip (2,c) use these
conditions in order.

* If c = 3 and (2,2) already belongs to the first strip, the top is
  sealed via (2,2) and the opening at (1,2).
* Otherwise the points above and to the left of the tip are free.
  Both are liberties, even if the tip is a separate chain. Take (1,c)
  if it remains free. This joins T and closes the top.
* If the opponent occupies (1,c), immediately extend to (2,c−1).
  The opponent has had no spare turn to block that extension. At
  column 2 the new stone joins the opening, which closes the top.

Reaching a new tip required every opponent play since W to be directly
above an earlier tip. Hence these two liberties are available each time
we need them. When d = 5 the first tip W is already in column 3.
The same argument works whether or not a friendly group in the center
connects to the tip earlier. Continue until the top itself is closed.

At closure in column k, the second pocket consists of the right edge,
V, and the top row strictly to the right of k. The two orthogonal exits
from V into the center are W and s, both now on the wall. Every point
of this pocket therefore touches T and it has no route into the center.
The bottom-right corner is free throughout the forced extensions.
If the last reply occupies it, u and v are still free. The first eye
cannot be filled while another liberty of T remains. Both pockets
are now vital regions.

### A three-wide chamber at the board edge

Let an empty chamber of width three have h ≥ 2 rows. The upper end
and both long sides are physical stones of T. The lower end lies on
the board edge. Require the whole area clear of prior friendly stones
and the opening at (1,2) legal. The orientation can be rotated or
reflected. Check the far end by its actual grid coordinates, and
require exactly 2h+3 exterior neighbors, all belonging to T.

Use the first strip down column 1. The board edge closes its far end.
If all h backing stones are placed, columns 1 and 3 are separate
vital regions. If t = h−1, every remaining vacancy in the chamber
touches T, including (h,2) via (h−1,2). At most two opposing placements
can interfere with these h+1 remaining points.

For t ≤ h−2, use the same opposite cap at (t+1,3) as in the
three-column proof. If it is blocked, pair the side liberties in
rows t+2 through **h**, including the final row. Its center could be
missing contact with T because there are no friendly stones below it.
The number of unoccupied residual points is at least
`3h−2t−1 − 2 − 2(h−t−1) = h−1`. At most h−t−1 of these can initially
lack target contact. At least t outside liberties remain, protecting
the first eye. Once one point in each pair is secured, every vacancy
in the residual space touches T and there is a second vital region.
