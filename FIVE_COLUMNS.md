# A five-column rectangle after an arbitrary first attack

## Claim and hypotheses

Let a rectangle R have h rows, numbered from the top, and exactly five
columns, numbered from the left, with **h ≥ 6**. Every point immediately
outside R by orthogonal adjacency exists and belongs to a single defending
chain T. The claim concerns life of T under no-suicide and positional
superko rules. Rotating the diagram exchanges the roles of rows and
columns if necessary.

Protect the outer two layers and the two points (3,3) and (h−2,3).
Equivalently, only (i,3) for 4 ≤ i ≤ h−3 can be unprotected. On a
6×5 rectangle the entire rectangle is protected. Unprotected points
may contain stones of either color or be vacant.

At the defender's turn assume the protected set is empty except for
at most one opposing stone P. Reflect top to bottom and left to right
as necessary to put P in **row ≥ 3 and column ≥ 3**. Both inequalities
can always be attained simultaneously. The proof works in *any*
orientation satisfying them. Require that (1,2) be a legal opening
and that no supplied prior position contain a defending stone at any
protected point.

The defender can force two vital regions by starting at **(1,2)**.
In particular, with all protected points initially empty, the opponent
can play first anywhere or pass. This cannot capture T, which has many
distinct liberties. The resulting protected set has at most one invader.
The position before the attack adds no forbidden friendly occupation
inside the protected set. Each defending move below is its point's
first friendly occupation. No such move can reproduce an earlier
position, including a supplied historical position. An initial ko
restriction on the attacker only reduces available attacks. When
checking a diagram supplied for the defender to play, the defender's
actual opening must respect the given ko restriction.

Only the target, its permanent extensions and the specified protected
points are used. A capture in the center cannot put an additional
stone on an empty protected point. Apart from the temporary stone W
analyzed below, each placement joins T immediately. A vital region
bounded by T with every vacancy touching T cannot be filled by the
enemy while T has another liberty. Its final occupation would leave
the entire enemy interior without a liberty and capture nothing.

## Two local facts

### Straight strip

Take n edge liberties with an outer flank and two end caps belonging
to T. The parallel row one step inward is the backing. For a clear
strip both rows are empty, and the first backing point touches T.
Play that point. After each backing placement take the next edge point
if free to enclose the prefix already backed. Otherwise advance on
the backing. The last backing stone encloses the entire strip.

The next edge point and its backing are distinct liberties before
each opposing turn. To force continued advance, every opponent move
must have been on the next edge point. The enclosed edge is a vital
region, including when closure captures an entirely occupied prefix.
For n = 1 the first backing stone alone makes the eye.

### Strip ending at one invaded corner

Use local coordinates (a,b) for this fact. The strip goes from
a = n down to 1 on the edge b = 1 with backing b = 2. Here **n ≥ 3**
suffices. Beyond a = 1 and b = 1 the exterior consists of T stones.
The starting edge point has a T cap just behind it and the first
backing point touches T. Both rows are empty except for one enemy
in the final 2×2 corner {u,v,U,V}. Four extra empty points w,W,r,z
are needed in the ordinary case.

    a \ b     5    4    3    2    1
      1       q    z    w    v    u
      2       x    y    W    V    U
      3       ·    ·    r    s    p

March as on the clear strip through s = (3,2), unless closure is
available earlier. If n = 3, **s itself is the opening**, p is still
empty and no opposing move was needed to get there. For n > 3 the
opponent has been forced to occupy successive edge points through p.
The initial edge point (n,1) remains free in both cases.

After the reply to s, take U if free, enclosing the edge through
a = 3. Otherwise distinguish the following cases.

1. **V free.** Play V, joining s. After the answer take u if free,
   otherwise v if free. The former caps the edge and the latter
   completes its backing. If both are occupied, U,u,v account for all
   three possible enemy placements near the corner, namely the original
   obstruction and the answers to s and V. Thus w is free. Take w to
   enclose the edge plus v.
2. **U and V occupied.** They account for the original obstruction and
   the reply to s. In particular u,v,w,W,r and the initial edge point
   are free. Take W. Even if separated from T, it has liberties w and
   r. If w remains free, take it to join W to T and enclose the edge
   plus v and V. If the opponent takes w, play r, joining W to s.
   Now take v if free, enclosing the edge plus V. If the opponent
   has taken v instead, play z, enclosing the edge plus V,v,w.

All these extra points inside the pocket touch T or its extensions.
In particular V touches s and W in the second case. The first edge
point and at least one of u,v are free at s. If V is played, U
accounts for one of the two earlier disturbances, leaving at least
two points among (n,1),u,v free before the next reply. In the W case
(n,1) and u both remain free through any forced replies at w and v.
Thus T retains liberties during the construction. The first eye stays
independent. Closure captures a fully occupied interior if necessary.

### The five-wide end when z is occupied

This variation is used only when b = 5 is the opposite outer edge,
so there is a T wall just past q and x. Suppose z is already occupied
by an enemy, y and q are free, and x is free or already T. All other
requirements of the local fact hold. The initial obstruction in
{u,v,U,V} is distinct from the stone at z.

Nothing changes until the very last alternative, when U and V were
occupied, W was met by w, and r was met by v. We would normally close
at z. Instead play **y**, which joins W. The opponent has used every
intervening turn already, so q is still free and x still has its
original status. If x belongs to T, this already closes the pocket
including q. Otherwise q and x are both available. On the next turn
take q if free, or x if the opponent has occupied q. Playing q caps
the row after z. Playing x seals the row through q. Both q and x
join T through the exterior walls. Each of z and q touches T.
The first edge point and u were still free before this final reply.
Only one can have been taken.

If z is already **friendly**, stop immediately after r instead. The
friendly z already seals the row through w. This case needs no y,q,x.

## The first strip

March down column 1 backed by column 2, starting at (1,2). This strip
is clear by orientation. Let t be the length of its enclosed eye.
The backing now occupies rows 1 through t. For t < h the cap is
(t+1,1). The opponent was forced to occupy column 1 in rows 2 through
t. The only other opportunities for interference are the deviation
permitting closure, and the turn after closure. Thus at most two
further stones have been placed elsewhere in addition to P.

If t ≥ 5 and the opponent occupied (1,1) on the deviation, closure
captures the entire prefix. Otherwise, after closure the invading
chain in rows 2…t has only the liberty (1,1). The opponent cannot
take it, since T has other liberties, including on the right edge.
Take (1,1) to capture the invaders. Either way an empty path of at
least four points is left with the opponent to play. At least two
internal cut points exist. Take one remaining free cut to obtain two
vital regions. An invader occupying an entire resulting singleton is
captured. This includes t = h and t = h−1.

## Short prefixes

Now 1 ≤ t ≤ 4 and t ≤ h−2. Two reserve strips are always disjoint
and free of P.

* Top uses row 1 in columns 5,4,3, backed by row 2 and capped
  at (1,2). Its ordinary opening is (2,5).
* Left uses column 1 from row h up through row t+2, backed by
  column 2 and capped at (t+1,1). Its ordinary opening is (h,2).
  For h = 6 and t = 4 it is a singleton.

If either is clear, use it to make the second eye. Otherwise exactly
one of the two additional disturbances lies in each. No other enemy
turn has been available. Denote these points by A in Top and B in
Left. Write TR, BL and BR for the top-right, bottom-left and
bottom-right 2×2 squares. The following three cases cover every P.

### 1. No P, or P in column 3

The right strip on column 5 backed by column 4 is clear unless A is
in TR. If clear, use it. Otherwise march up the right edge from the
bottom toward TR. The only obstruction in the two rows is A.
The ordinary corner argument applies with w = (1,3), W = (2,3)
and z = (1,2) already T, with the following shortcut that does not
need r. This matters if P itself is at (3,3).

When U,V are both occupied, play W. For t ≥ 2 it attaches directly
to (2,2), and the opening (1,2) seals the top through w. For t = 1
both w and (2,2) are free and adjacent to W and T. Take either that
remains free after the reply. This both attaches W and seals the
top. All other corner cases use only points already known free.

### 2. P in rows 3…h−2 of column 4 or 5

Use the bottom row, backed by row h−1, starting at the right and
moving toward BL. Top's disturbance and P miss these rows. If
t ≤ h−3 the entire strip is clear unless B lies in BL. If t = h−2,
B necessarily lies in BL, and the final backing point (h−1,1)
is already T. Use the following local coordinates at the left end.

    u = (h,1)      v = (h−1,1)   w = (h−2,1)   z = (h−3,1)
    U = (h,2)      V = (h−1,2)   W = (h−2,2)
    p = (h,3)      s = (h−1,3)   r = (h−2,3)

For a blocked end, reach s or finish earlier. When t ≤ h−5 all
four extra points are free. When t = h−4, z is already the first
cap, so use the friendly-z shortcut. The two still shorter ends
need separate treatment.

* For t = h−3 the point w is the friendly cap. The point z lies in
  the first eye and is never needed. After s, take U if
  free. If U is occupied and V free, V joins s and seals through v
  against w. If both U and V are occupied, W is free. Play W next
  to w to enclose the edge together with v and V.
* For t = h−2 the Left singleton was disturbed at either u or U.
  The point v is the friendly cap, W already belongs to the first
  backing, and **w and z lie inside the first eye**. Never use them here.
  If u is occupied take U, capturing u to form the second eye.
  If U is occupied march through s. If V is free after the reply,
  take V to complete the backing against v. If V is occupied, the
  edge and V are already enclosed, since V is bounded on the inside
  by W and s and on the left by v. In particular u and (h,5)
  are free in this last case.

### 3. P in BR

If A is outside TR it has column 3. March down the right edge
from the top toward BR. Only P obstructs the two rows. The extra
points are

    w = (h,3)      W = (h−1,3)   r = (h−2,3)   z = (h,2).

Only z may already contain B. In that case the occupied-z variation
applies with y = (h−1,2), q = (h,1), x = (h−1,1). The point x is
the first cap if t = h−2 and is otherwise free. Since B is at z,
both y and q are free.

Otherwise A lies in TR. If B misses BL, march along the bottom row
from the left toward BR. Here t ≤ h−3, so (h−1,1) is free for the
opening. The only obstruction is P. The four extra points are
(h−2,5), (h−2,4), (h−2,3), (h−3,5) for w,W,r,z respectively. They
are all clear, including when h = 6 and h−3 = 3.

It remains that A lies in TR and B in BL. If t ≥ 2, march across
Top in reverse, toward TR. This strip has length three. Open at
s = (2,3), touching (2,2) in the first backing. Its edge starts
at (1,3) with the opening (1,2) as cap. Its extra points
w = (3,5), W = (3,4), r = (3,3), z = (4,5) are all free.
In particular z is above BR even at h = 6.

For t = 1 first take (2,2). This joins (1,2) and anchors both
Top toward TR and Left toward BL. Top has the length-three proof
just described. Left starts at (3,2), next to the new stone, with
(2,1) as its first cap. Its edge runs down column 1 from row 3,
so its length h−2 is at least four. Its terminal obstruction is B.
Its extra points are

    w = (h,3)      W = (h−1,3)   r = (h−2,3)   z = (h,4).

If P occupies z, use the occupied-z variation with y = (h−1,4),
q = (h,5) and x = (h−1,5). Otherwise z is free and those additional
three points are not used.

Count one last opposing turn after (2,2). The two possible strips
including their extra points are disjoint. Top uses rows 1–2 in
columns 3–5, points (3,3),(3,4),(3,5), and (4,5). Left uses rows
3…h in columns 1–2, points (h,3),(h−1,3),(h−2,3),(h,4), and only
if needed the three extra points in BR just specified. At h = 6
the highest extra point in Left is (4,3), distinct from (4,5).
Thus the last opposing turn can disturb at most one choice. Use
the other one.

In every short-prefix case T retains liberties beyond its first eye
until the second strip begins. For example after the two disturbances
and the possible turn after (2,2), the h points on the right edge
contain at most four opponents, leaving at least two free. The local
strip arguments maintain a further liberty through closure. No case
requires play in the unprotected center or in the first completed eye.
