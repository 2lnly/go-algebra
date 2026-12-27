# Life after one invasion in a rectangle

For chambers four or five points wide and at least five points long,
use the [four-column argument](FOUR_COLUMNS.md),
[five-column argument](FIVE_COLUMNS.md) or the [5×5 case](FIVE_SQUARE.md).
These require a different way to choose the opening. Divide each axis
into halves, assigning an odd middle line to the second half. Reflect
the chamber so the chosen quadrant is in the lower right. The attack
then has row and column at least 3. Open at (1,2) in this orientation.
For example, in [Corner thirty](examples/corner_thirty.txt) the
intruder at E2 leaves Black the opening C7. The larger rectangles
below use rotations instead.

Try [Safe square](examples/safe_square.txt) with White to attack.
For example, G2 is in the zone with corners D3 and G2. Black can
defend at C7 and work down the left side from B7 to B2. Rotating
this zone and its opening through four quarter turns partitions the
outer two layers. After a pass or any play outside these layers,
the ordinary [rectangle proof](RECTANGLES.md) still applies.

## Statement

Let R have h rows numbered downwards and d columns numbered to the
right, with **h and d both at least 6**. Every orthogonal neighbor just
outside R exists and belongs to the same connected defending chain T.
Coordinates may be rotated or reflected before applying the proof.

Protect these points of R.

* The two outer layers, consisting of rows 1, 2, h−1, h and columns
  1, 2, d−1, d.
* The four points with row in {3,h−2} and column in {3,d−2}.
  These are the connection points r used at the four corners.

At the defender's turn all protected points are empty except for at
most one opposing stone. Other central points may contain stones of
either color or be empty. Assume no suicide, a legal first friendly
move in the orientation specified below, and no supplied previous
board with a friendly stone at a protected point.

The defender can force two vital regions for T. In particular, starting
with all protected points clear, **one arbitrary opposing play or pass
can precede the defense**. It can occupy at most one protected point,
and cannot capture T, which has many liberties around the rectangle.
The added historical board has no friendly stone at a protected point.
Under ordinary positional superko the first defense therefore cannot
repeat that board. A separately supplied immediate ko prohibition on
the defender's actual opening must still be respected.

Every friendly play in the strategy is the first friendly occupation
of its point. Thus it cannot repeat an earlier position, even when an
invader was just captured there. A change in the unprotected center
cannot occupy another protected point. Only the wall T, its permanent
extensions, and the protected vacancies specified below are relied on.

## A clear strip

Take a straight edge of n consecutive target liberties, capped at both
ends by T. The parallel backing row immediately inside the edge is
empty, and its starting point touches T. Start there. After each
backing stone, occupy the next edge point if free, sealing the prefix
abreast of the backing. Otherwise the opponent just blocked there.
Advance one step on the backing. Its last point seals the whole edge.
Before each opposing turn the next edge and next backing point are
distinct free liberties. If the enclosed edge is full of intruders,
closure captures them. Every vacancy inside touches T, giving a vital
region. For n = 1 the starting stone completes the eye immediately.

An eye already enclosed by T with all its vacancies touching T
persists while T has another liberty. Filling the eye completely would
be suicide, since no boundary stone would be captured.

## A strip ending at a single obstruction

Use local coordinates (a,b) for this paragraph only. The strip runs
from a = n down to a = 1 with n ≥ 4, along b = 1, backed by b = 2.
The last corner is (1,1). The exterior walls beyond a = 1 and b = 1
belong to T. At the start, the first edge point has a T cap behind
it and the first backing point touches T. There is exactly one enemy
in the last 2×2 corner. The rest of both rows and **four additional
points w, W, r, z** are empty. No other interior point is needed.

    a \ b    4    3    2    1
      1      z    w    v    u
      2      ·    W    V    U
      3      ·    r    s    t'

March as for a clear strip through s = (3,2), unless an earlier
closure succeeds. Getting there requires every intervening opponent
play to be on the next edge point, through t'. The first edge point
(n,1) is still free. At n = 4 this takes just the opening at (4,2),
the forced block at (3,1) and the extension to s.

After the answer to s, take U if free. This encloses the edge from
a = n through a = 3. When U is occupied, check V.

* **V free.** Play V, joining s. After the answer, take u if free,
  otherwise v if free. The former caps the edge just before u, the
  latter completes its backing. If both are occupied, play w instead.
  The three intruders U, u, v account for the initial obstruction and
  the answers to s and V, so w is free. This closes around the entire
  edge plus v. All those points touch T.
* **U and V occupied.** They account for the initial obstruction and
  the answer to s. In particular u, v, w, W, r, z are free. Play W.
  Even if detached, it has the two liberties w and r. If w remains
  free, take w. It joins W to T and encloses the edge plus v and V.
  If the opponent takes w, take r. This stone touches both W and s,
  joining them. The two points v and z are now available. Take v if
  free, enclosing the edge plus V. Otherwise take z, enclosing the
  edge plus V, v and w. The extra upper edge points touch the exterior
  wall. The inner point V touches s and W.

Throughout, the previously secured eye and untouched edge liberties
protect T. At s, (n,1) and at least one of u, v are free. In the V-free
case U accounts for one of the two prior disturbances, so at least two
of (n,1), u, v remain free before the reply to V.
In the W case (n,1) and u are both free until at least the answer to W.
If the opponent uses that answer on w, both remain free through r.
In every case a completely filled pocket would itself be captured by
the closing play. The two eyes then have boundaries in the same chain.

## Orientation and the first eye

If the sole protected invader is in a corner 2×2 square, put that
square at bottom right (BR). If it is on the outer two layers outside
all these squares, put it in row h−1 or h and a column from 3 to d−2.
Both choices keep the entire left strip clear. If the outer layers
are empty, use any orientation with (3,d−2) clear. This is possible
even if one of the four inner connection points is occupied.

Start at (1,2) and march down the left edge. Let t be the length of
the closed prefix. Its backing consists of (i,2) through row t, and
the cap for t < h is (t+1,1). All enemy plays during this construction
were at (i,1) for i = 2,…,t except at most one deviation permitting
closure. A further enemy turn is possible immediately after closure.
Thus besides the original invader there are at most two disturbances
away from the forced edge placements.

For t ≥ 5 the prefix alone suffices. If the enemy took (1,1) on the
deviation, closure captures the entire prefix, leaving t empty points.
Otherwise the invaders occupying rows 2 through t have only (1,1)
as a liberty. They cannot fill it because T retains other liberties,
including on the right edge. Capture there. Either way an empty path
of length at least four remains with the opponent to play. At least
two internal cuts exist. Play a free cut to give two vital regions.
An intrusion filling a resulting singleton is captured by that play.

## Short prefix, 1 ≤ t ≤ 4

Use the following reserve strips. Each range includes both endpoints.
The top and left can first be used in the listed direction without
any further preparation.

| Reserve | Edge | Backing | Starting point on backing |
| --- | --- | --- | --- |
| Top | row 1, columns d down to 3 | row 2 | (2,d) |
| Left | column 1, rows h down to t+2 | column 2 | (h,2) |
| Right | column d, all rows | column d−1 | either end |
| Bottom | row h, all columns | row h−1 | either end if clear |

Top ends at the cap (1,2) and Left at (t+1,1). Neither initial
obstruction placement can touch Top or Left. The two strips are
disjoint. If either is clear, use it for the second eye. Otherwise
there is exactly one disturbance in each. No other protected point
has been touched outside the forced first strip and the one possible
initial invader. The unprotected center can still contain other stones.
If h = 6 and t = 4, Left is just (6,1)
with backing (6,2). This is still a valid one-point strategy.

The following table gives the four extra points of each obstructed
strip in global coordinates. The two rows of the strip itself are
specified by its route.

| Route | w | W | r | z |
| --- | --- | --- | --- | --- |
| Right upward to TR | (1,d−2) | (2,d−2) | (3,d−2) | (1,d−3) |
| Right downward to BR | (h,d−2) | (h−1,d−2) | (h−2,d−2) | (h,d−3) |
| Bottom rightward to BR | (h−2,d) | (h−2,d−1) | (h−2,d−2) | (h−3,d) |
| Top rightward to TR | (3,d) | (3,d−1) | (3,d−2) | (4,d) |
| Left downward to BL | (h,3) | (h−1,3) | (h−2,3) | (h,4) |

### No initial corner invader

If Right is clear use it. Otherwise the disturbance in Top must be
in the upper-right 2×2 corner (TR), since neither Left nor the
possible initial lower-middle invader meets Right. Use Right upward
from BR to TR. Its only obstruction is that single TR stone. All
four extra points in the first table row are free. In particular z
has column d−3 ≥ 3, and r is clear by the choice of orientation.

### One initial invader at BR

If the Top disturbance misses TR, use Right downward from TR to BR.
Only the original BR stone obstructs this strip. Its four extra points
are right of column 2 and below row 2, away from the two disturbances.
Here and below all four inner connection points were initially clear.

Otherwise, if the Left disturbance misses the bottom-left 2×2 corner
(BL), use Bottom rightward from BL to BR. The only obstruction is at
BR, and all four extra points avoid Top and Left. This branch requires
t ≤ h−3, since at t = h−2 the entire Left strip is in BL. Consequently
(h−1,1) is free and attached to the left wall at the start of Bottom.

It remains that the two disturbances are at TR and BL. When t ≥ 2,
use Top in reverse, from the left toward TR. Its opening (2,3) joins
(2,2), part of the first backing. Its only obstruction is at TR. All
four extra points are free since their rows are 3 or 4, above the
bottom two rows. At d = 6 this strip has the minimum length four.

When t = 1, take (2,2). It is free because both disturbances have
been located and it joins the opening. This gives two choices.

* Top toward TR, starting at (2,3) next to (2,2).
* Left toward BL, starting at (3,2) next to (2,2). Its cap behind the
  first edge point is (2,1), already played to close the first eye.

Both strips have length at least four. Each has just one obstruction
in its terminal corner. The Top footprint, including its four extra
points, lies in rows 1–2 from column 3 on, plus (3,d), (3,d−1),
(3,d−2), (4,d). The Left footprint lies in columns 1–2 from row 3
on, plus (h,3), (h−1,3), (h−2,3), (h,4). These sets are disjoint
even at h = d = 6, and neither touches BR. All other required cells
are free. One opposing play can interfere with at most one footprint,
so the other supplies the second eye.

In all short-prefix branches the first eye remains independent. The
new edge and its backing never enter it, and until the next strip
begins there are still many free liberties around the rectangle.
