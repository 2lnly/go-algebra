# Life in a 5×5 chamber after an arbitrary first attack

## Statement

Number the chamber rows from top to bottom and columns from left to
right. Every point immediately outside the square by orthogonal
adjacency exists and belongs to the same defending chain T. Use
no-suicide and positional superko. At the defender's turn all 25 points
are empty except for at most one opposing stone P. Reflect the board
so that P, if present, has row ≥ 3 and column ≥ 3. **Every such
orientation works.** The opening is (1,2). Require it to be legal,
and require that the supplied history have no defending stone in the
square.

The defender can force two vital regions for T. In particular this
covers an initially empty chamber with the opponent to play, including
a pass or outside play. A single attack cannot capture the enclosing
chain. Every friendly placement is the first friendly occupation of
its point, so none can repeat an earlier board.

A pocket enclosed by T is vital if it has a vacancy and every vacancy
touches T. Once such a pocket exists, the enemy cannot fill its last
vacancy while T has another liberty. The entire enemy interior would
lose its last liberty without a capture. Several arguments below use
the following consequence. Once there is a first eye, if **all other
vacancies in the square touch T** and at least one exists, any component
outside the first eye containing a vacancy supplies a second vital
region. Components here include invading stones.

## Strip facts used below

These are the same local facts as for a five-column rectangle. A
straight edge strip consists of consecutive target liberties capped
at both ends by T, with a parallel backing row one point inward. For
a clear strip both rows are free and the first backing point touches T.
Take the first backing point. At every step close at the next edge
point if free. If the opponent blocked that point, extend one step
on the backing. Both the next edge and next backing point are free
liberties before that reply. The last backing point seals the whole
edge. A fully occupied closed prefix is captured on closure. Thus
even a one-point strip makes one vital region.

For a strip ending in a single enemy obstruction, use the following
local coordinates. March along b = 1 from a = n through a = 1,
backed by b = 2, with n ≥ 3. The far corner is u. Both exterior
walls beyond a = 1 and b = 1 belong to T. There is a T cap behind
the first edge point and the first backing point touches T.

    a \ b     5    4    3    2    1
      1       q    z    w    v    u
      2       x    y    W    V    U
      3       ·    ·    r    s    p

Assume just one enemy among u,v,U,V, a clear approach, and free extra
points w,W,r,z except for the variations specified below. March through
s or close earlier. For a three-point strip **open at s itself**.
After the answer to s take U if free. This encloses the edge through p.

* If U is occupied and V free, play V. After the reply take the first
  free point among u,v,w. Each joins T. Taking u caps the edge,
  taking v completes the backing, and w encloses the edge plus v.
  At most three opposing stones are available for U,u,v,w, counting
  the initial obstruction and the answers to s and V.
* If U,V are both occupied they account for the initial obstruction
  and the answer to s. Take W, which has the two liberties w and r.
  If w remains free take it. This joins W to T and encloses the
  edge plus v,V. If the opponent took w, take r instead, joining
  W to s. Then close at v if free, otherwise at z. The latter pocket
  contains the edge plus V,v,w. The only inner point V touches s.
* If z is already T, the play at r suffices. If z is initially
  hostile, require y,q free, x free or T, and a T wall beyond b = 5.
  In the last alternative when the opponent blocked v, take y next
  to W. If x is T the eye is complete. Otherwise take q if free
  after the reply, or x if q was taken. These moves enclose the
  longer pocket including z, and also q when x closes. All enemy
  plays since s were forced to reach this alternative.

T cannot be captured during this process. The first eye persists.
Before the reply to s the starting edge point and at least one of
u,v are free. In the V-free case at least two of those three remain
free before the reply to V, since U accounts for a prior placement.
In the W case the starting edge point and u remain free throughout
the forced plays at w and v. The temporary chain W always has two
liberties before the opposing play and is connected immediately after.

## First strip

Start at (1,2) and march down column 1 backed by column 2. Let t be
the enclosed prefix length. The backing occupies rows 1 through t
and the cap is (t+1,1) for t < 5. The opponent was forced to fill
column 1 in rows 2 through t. There can be at most two further
enemy placements outside these forced points, one deviation permitting
closure and one turn after closure. Together with P there are **at
most three** outside disturbances.

For t = 5 the whole backing was completed without deviation. The enemy
chain in column 1 has only the liberty (1,1) and cannot fill it, since
T has other liberties on the right. Capture it at (1,1). The released
four-point path has two internal cut vertices. One opponent cannot
occupy both. A free cut separates two vital regions, capturing any
invader that filled a resulting singleton.

## Four-point first eye

For t = 4 the residual area consists of columns 3…5 plus (5,2).
That extra point is backed by (4,2) and capped by (5,1), both T.
Only (2,4), (3,4), (4,4) might lack contact with T.

If the top or bottom two rows in columns 3…5 are clear, take that
horizontal strip from the right. On Bottom the backing through (4,3)
already encloses (5,2) with the rest of the bottom row, regardless of
whether an enemy is at (5,2).

If both strips are disturbed but row 3 in columns 3…5 is clear, play
(3,4). It has two distinct liberties (3,3),(3,5) touching T. One
opponent play cannot capture it or occupy both. Join T through a free
one. All residual vacancies now touch T.

If row 3 is disturbed too, each of the three disjoint sets has
exactly one enemy. Start by taking a free one of (3,3),(3,5).
This covers (3,4) whether or not it was occupied. Choose two free
points from each of the following triples, which is possible since
each triple belongs to a different once-disturbed strip.

* For (2,4) choose from (1,4),(2,3),(2,5).
* For (4,4) choose from (5,4),(4,3),(4,5).

All four chosen points are target liberties. If an opponent threatens
a fresh pair by playing one member, take the mate. Otherwise take
one point in any fresh pair. After securing one point per pair all
three initially uncovered locations touch T. Throughout this argument
there are sixteen residual points, at most three initial disturbances,
at most three friendly plays and at most two additional opposing plays.
At least eight vacancies remain, of which at most three can lack
contact with T. Thus a second vital region is secured.

## Prefix length 1 through 3

Two initially independent reserve strips are Top, rows 1 and 2 in
columns 5 down to 3, and Left, columns 1 and 2 in rows 5 up through
t+2. Their far caps are (1,2) and (t+1,1). They start on the backing
at (2,5) and (5,2). Neither contains P. Use either clear strip if
possible. Otherwise exactly one disturbance A is in Top and one B
in Left. There have been no spare opposing moves. Let TR, BL and BR
denote the upper-right and lower-left and lower-right 2×2 squares.

### No P or P in column 3

Use Right from the bottom along column 5 backed by column 4. Its only
possible obstruction is A in TR. For that end w = (1,3), W = (2,3)
and z = (1,2) is T. No r is needed, even if P = (3,3). In the U,V
occupied case play W. If t ≥ 2 it attaches to (2,2), sealing through
w against z. Otherwise both w and (2,2) are free, touch T and touch
W. Take a remaining one after the reply, sealing the top.

### P in row 3 of column 4 or 5

Use Bottom from the right, with backing row 4. If t ≤ 2 only B in BL
can obstruct the strip. The terminal points u,v,w,z are (5,1),(4,1),
(3,1),(2,1), while U,V,W are (5,2),(4,2),(3,2). The point r is (3,3).

* If t = 1 the ordinary corner proof applies with z already T.
* If t = 2 the cap w is T. At s take U if free. If U is occupied
  take V if available, enclosing through v against w. If U,V are both
  occupied play W attached to w, completing the pocket with v and V.
* If t = 3 the cap v and backing W are T, and B is either u or U.
  If u is occupied take U to make a singleton eye. Otherwise U is
  occupied. Reach s or close earlier. Take V if free, completing the
  backing against v. If V is occupied the bottom row and V are already
  enclosed by v,W,s. The point w inside the first eye is never used.

### P in BR

If A misses TR, use Right downward to BR. The extra points w,W,r,z
are (5,3),(4,3),(3,3),(5,2). If B is at z the occupied-z variation
applies with y = (4,2), q = (5,1), x = (4,1). Here x is the first
cap at t = 3 and otherwise free.

Otherwise if B misses BL it must be in row 3, and t = 1. Use Bottom
from the left toward BR. The extra points w,W,r,z are (3,5),(3,4),
(3,3),(2,5). If A is at z, the occupied-z variation uses y = (2,4),
q = (1,5), x = (1,4), all free.

Suppose A lies in TR and B in BL. For t ≥ 2 use Top from the left
to TR. The opening s = (2,3) joins (2,2). Its extra points w,W,r,z
are (3,5),(3,4),(3,3),(4,5). If P is at z, use y = (4,4), q = (5,5),
x = (5,4), all free.

## A singleton first eye and three obstructed corners

Now t = 1, A lies in TR, B in BL and P in BR. Play D = (2,2), joining
both earlier stones. The two possible strips of length three from
this new anchor are reflections in the main diagonal. Use the diagram
below, where a prime denotes the reflected point.

    eye   T    p    U    u
     T    D    s    V    v
     p'   s'   r    W    w
     U'   V'   W'   J    z
     u'   v'   w'   z'   q

Here r = (3,3) and J = (4,4). The enemy at A occupies one of u,v,U,V,
the enemy at B one of their reflections, and P lies in {J,z,z',q}.
The opponent now has one turn after D.

### If the opponent does not take r

The set {p,s,U,V,u,v,W,w} and its reflection are disjoint. At least
one has not been disturbed by this new turn. Work on that side, using
unprimed names after reflection if needed. Open at s. Use the ordinary
length-three corner argument, with the following replacement for the
last closure at z. This removes any need for a free z, y, q or x.

In the only branch needing that last closure, U,V were occupied, W
was met by w, and the joining play r was met by v. At least one of
s' and W' is still free, because neither original corner obstruction
can occupy them, only the single reply to D was unaccounted for, and
every reply since s was forced. Take a free one. It joins r and covers
V'. Now all remaining vacancies touch T. Indeed the nine inner points
are D,s,V,s',r,W,V',W',J. D,s,r,W and the last stone are in T. Both
s' and W' touch r, V touches s, V' touches the last stone, and J
touches W. Every other point touches the outer wall.

### If the opponent takes r

Play s. Take U if free after the reply. If U is occupied and V free,
play V and take the first free of u,v,w, as before. The only way to
stop these closures is for U,V to be occupied together. This uses
both A and the reply to s. Now play s' and apply precisely the same
argument on that side. Unless an eye is already secured, U',V' are
both occupied, accounting for B and the reply to s'. In particular
W,w,W',w' are all free.

Take w. If W is free after the reply, play W, joining w. This encloses
the pocket {p,U,u,V,v} against s,W,w and the exterior walls. Every
point in it touches T, including V via s. Otherwise the opponent used
the reply at W. Take w' and apply the reflected argument. If neither
closure succeeds, both W and W' now contain opponents.

At this point the only possible interior vacancy is J. The stones
D,s,s' are friendly and r,V,V',W,W' are opposing stones. The connected
enemy group through r still has free liberties p and p', so it has
not been captured. If J is occupied every vacancy already touches T.
If J is empty, take a free one of z,z'. At most one of them contains
P, and every other reply was forced. This last stone joins the outer
wall and covers J. No enemy group through r is captured, because p
and p' remain free. Thus every residual vacancy touches T.

In this last case beginning with D, the target retains ample liberties.
At most eight friendly and eight opposing stones are placed in the
square, of which at least D, s and r are internal in the two branches
that use full coverage. Thus at least three of the sixteen outer points
remain vacant in those branches, including the first eye. The earlier
closures have the usual strip liberties. The second eye always stays
separate from the first.
