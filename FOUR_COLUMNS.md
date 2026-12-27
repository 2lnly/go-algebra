# A four-column rectangle after an arbitrary first attack

In [Four corner](examples/four_corner.txt), an invader at E2 leaves
Black C6. Follow the left side from B6 to B2. The proof explains how
the short end of this 20-point chamber can still give a second eye.

## Hypotheses

Number rows 1 through h from top to bottom and columns 1 through 4
from left to right. Let **h ≥ 5**. Every orthogonal neighbor immediately
outside this rectangle must exist and belong to the same connected
defending chain T. Assume no suicide and positional superko.

At the defender's turn the rectangle is empty except for at most one
opponent stone P. Use reflections to put P, if present, in **row ≥ 3
and column ≥ 3**. Any orientation satisfying this condition works.
Assume the opening (1,2) is legal and no prior supplied board contains
a friendly stone in the rectangle.

The defender can secure two vital regions for T. This includes the
case of an initially empty rectangle with the attacker to play. One
opposing placement cannot capture T or occupy more than one point,
and the previous empty rectangle in the history does not obstruct any
friendly placement. A pass or an outside play leaves the same empty
rectangle. Every friendly move in the proof is the first friendly
occupation of that point, so none can repeat an earlier board.

When one eye has been secured, a second eye follows if every remaining
vacancy in the rectangle touches T and at least one exists outside
the first eye. A connected component of nonfriendly points outside
that eye containing a vacancy then gives another vital region. Enemy
stones may be present inside it. A vital region bounded solely by T
cannot be filled while T has another liberty. Filling the last vacancy
would leave the entire opposing interior without a liberty and would
capture nothing.

## First strip

Walk down column 1 with a backing in column 2. Start at (1,2).
After backing through row i, close the eye at (i+1,1) if available.
Otherwise extend to (i+1,2). These two points are distinct liberties
before every opposing turn. The last backing stone seals the whole
column. All edge points touch T. If an enclosed prefix is completely
occupied, the closing move captures it before checking suicide.
The same strip argument applies to any clear straight row of target
liberties with a T cap at each end and a clear parallel backing whose
first point joins T. A one-point strip closes immediately.

Let t be the closed prefix length. The backing occupies rows 1…t.
The cap for t < h is (t+1,1). Every opposing move needed to reach
this length was forced at (i,1) for i = 2,…,t. Besides P there can be
at most two further disturbances outside these forced edge placements,
one deviation that permitted closure and one reply after closure.

If t ≥ h−1 all other vacancies already touch T. Column 3 touches the
backing or the bottom wall, and the only possible remaining point of
column 2 is on the bottom wall. The four-column room still has many
vacancies outside the first eye.

If 5 ≤ t ≤ h−2, the closed prefix suffices by itself. Either the
deviation at (1,1) caused the closure to capture the entire prefix
or the enemy chain occupying rows 2…t has (1,1) as its only liberty.
The opponent cannot fill it because T retains other liberties. Take
(1,1) to release that chain. An empty path of length at least four
now remains with the opponent to play. After one reply a free internal
cut still exists. Occupying it creates two vital regions, capturing a
lone intruder if it filled a resulting singleton.

## Short prefix and notation

It remains to consider 1 ≤ t ≤ min(4,h−2). Top is the upper-right
2×2 square. Its edge is row 1 from column 4 to 3, backed by row 2
and capped by the opening. Left uses column 1 from row h up through
t+2, backed by column 2 and capped by the first eye's closing stone.
Left can have length one. These two strips are disjoint and neither
contains P. If either is clear use it to make the second eye.

Otherwise there is exactly one disturbance A in Top and one B in
Left. The two free opposing turns have been accounted for. Write BL
and BR for the bottom-left and bottom-right 2×2 corners. The following
names are used near the top.

    row 1     (1,1)     T       a       b
    row 2     (2,1)     D       c       d
    row 3       p       Q       e       f

Here D = (2,2), Q = (3,2), e = (3,3). For t = 1 the first eye is
(1,1) and the cap is (2,1). For t ≥ 2, D is in T. For t ≥ 3, Q is
in T as well. Names at the bottom will be given by coordinates, since
some rows can coincide on a short rectangle.

## Case 1. P absent or in rows 3…h−2

Use the bottom edge from the right to the left, backed by row h−1.
If t ≤ h−3 this is an ordinary clear strip unless B is in BL.
When t = h−2, only (h−1,3) might lack contact with T. Take (h−1,4),
which P, A and B all missed. This covers the whole remaining chamber.
For the rest of this case t ≤ h−3.
At the obstructed end use these local names.

    u = (h,1)      v = (h−1,1)   w = (h−2,1)
    U = (h,2)      V = (h−1,2)   W = (h−2,2)
    p0 = (h,3)     s = (h−1,3)

With B in BL, start at (h−1,4). Take p0 if free, else
play s. Take U if free after the next reply.

* If U is occupied and V free, play V. This seals the pocket if w
  is already the friendly cap. Otherwise take the first free point
  among u,v,w on the next turn. At most three opposing placements
  were available for U,u,v,w, namely B and the two replies to s and V.
  Taking u caps the edge, v completes the backing, and w also encloses v.
* If U,V are both occupied they account for B and the answer to s.
  When w is the existing cap, take W next to it to complete the eye.
  Otherwise play W and continue up column 2. At each tip (j,2) with
  j ≥ t+2, the points (j,1) and (j−1,2) are free. If (j,1) stays free,
  occupy it to connect the extension to T and close the pocket.
  If the opponent occupies it, extend to (j−1,2). Every opposing
  reply needed to reach the new tip was forced beside the previous
  tip, so the next pair remains available. Reaching (t+1,2) joins
  the original backing and closes against the cap (t+1,1).

The second case requires no point in column 3 above s, even if P is
there. The detached tip always has two liberties before the opposing
turn. All enclosed points touch the outer wall except V, which
touches s. The starting corner (h,4) and u remain free through every
forced extension in the second case.

## Case 2. P in BR and t ≥ 2

Here D belongs to T, and e,f are clear. Top has one intruder.

* If A = a, play c and take b if free, otherwise d.
* If A = b, play d and take a if free, otherwise c.
* If A = d, play c and take b if free, otherwise f.
* If A = c, play d and take a if free, otherwise e.

In the first two cases the reply closes a corner eye or completes the
backing, capturing the two upper stones if necessary. In the third,
b isolates a, or f encloses a,b,d. In the fourth, a isolates b, or e
encloses a,b,c. For this last closure e joins Q if t ≥ 3. If t = 2,
both Q and f are free, because B lies in rows ≥ 4 and the answer to
d was a. They are distinct common liberties of e and T. Attach at a
remaining one after the reply. The inside vacancy b cannot be filled
by suicide while T and e retain their outside liberties.

## Case 3. P in BR, t = 1, B outside BL

Here B is in rows 3…h−2, columns 1…2. Start from the bottom left at
(h−1,1). Close on (h,2) if free, otherwise advance to s = (h−1,2).
The only pre-existing obstruction at the right end is P.

    u = (h,4)      v = (h−1,4)   w = (h−2,4)
    U = (h,3)      V = (h−1,3)   W = (h−2,3)
    r = (h−2,2)    z = (h−3,4)

After the reply take U if free. If U is occupied but V free, take V
and then the first free of u,v,w as in Case 1. The remaining branch
has U,V both occupied, accounting for P and the reply to s.

### Height five

Here W = e and w = f. The only possible vacancies that might lack
contact with T are c and e. Indeed D touches the opening, Q touches
s, and V touches s. If A is c, take f, covering e. Otherwise take D
to cover c. Both c and f are then free liberties of T. Occupy one
that remains free to cover e. If A is c, that intruder cannot be
captured by f, since a is still vacant beside c. No unprotected vacancy
is released.

### Height at least six

If r is free, play W. It has liberties w and r. If w remains free,
take it to connect W and close the edge plus v,V. Otherwise take r,
joining W to s. Take v if free after the next reply, otherwise z.
The latter encloses the edge plus V,v,w. The point z is free when
needed since h−3 ≥ 3 and B is on the other side.

If r is occupied, B must be r. Begin at W and extend up column 3.
At each tip (j,3) through row 4, both (j,4) and (j−1,3) are free.
Join the right wall at (j,4) if possible, enclosing the bottom edge
and the right edge up to that point, plus V. Otherwise extend to
(j−1,3). Every earlier enemy answer was on the right edge beside a
tip. No turn is available to block the next extension as well.

At e = (3,3), both f and Q are free, even if A occupies c, since
B is r in row h−2 ≥ 4. Connect directly through f if free. If f was
blocked, take Q. Now D and p are two free liberties of this chain
and of T. Join at one after the reply. The upper corner need not be
sealed. The whole segment of column 3 from row 3 through h−2 now
belongs to T. It covers c and every vacancy in column 2 on these rows.
D touches the original opening, and V touches s. Every remaining
vacancy therefore touches T.

## A coverage observation for the last case

Suppose t = 1 and the second column is backed by T through row h−2.
Then W = (h−1,3) is the only possible vacancy without T contact.
Even (h−1,2) touches the last backing point. All four neighbors of W

    (h−2,3), (h−1,2), (h−1,4), (h,3)

are T liberties when free. If W is occupied and not captured, the
whole remaining chamber is already covered. Otherwise it suffices to
take one free neighbor of W.

## Case 4. P in BR, t = 1, B in BL

### A is a, b or d

Play D. If the opponent leaves the other Top points clear, use Case 2.
For A = d this also requires f to be clear. If the reply hits one of
those necessary points, play Q and advance along the left edge, with
column 2 as the backing. The starting cap is (2,1).

For each backing through row j < h−2, close at (j+1,1) if free or
extend through (j+1,2). No disturbance has touched this approach.
When the backing reaches row h−2 apply the coverage observation after
the reply. This includes h = 5, where Q itself reaches that row.
Among the four neighbors of W, B can have occupied only (h−1,2),
P can occupy at most one, and the latest reply one more. The reply to
D hit Top or f, outside all four points. Thus a free neighbor remains.

### A is c

Change the order of construction. First play d. If a remains free,
take it to isolate b. Otherwise a was the reply. Now play Q, **before
playing D**. The points D,p,e are free, so Q cannot be captured by a
single play.

If e remains free, play e next to Q. The three points D,p,f are
adjacent to Q or e and to T. At most two have been occupied by the
replies to Q and e. Take one remaining point, attaching the pair.
The pocket consists of a,b,c, together with D when D is not friendly.
Its entire boundary belongs to T. In particular c touches d and e, and D is
surrounded by the two original friendly stones, Q and c. Every
inside vacancy touches T. If the pocket was filled, the closure
captures it.

If the opponent took e instead, play D, attaching Q. Advance along
the left exactly as in the preceding branch. For h ≥ 6 the enemy at
e is outside all four neighbors of W. The same count secures an
available contact even when the march reaches row h−2.

For h = 5 the enemy at e is one of the four neighbors. After the
reply to D, take (4,1) if free, isolating p between the first cap,
Q and this new stone. If (4,1) is occupied, at least one of B and
the reply to D was spent there. Thus among (4,2),(4,4),(5,3) those
two turns can account for at most one point, and P for at most one
more. A free neighbor of W remains. Take it to complete coverage.

## Survival during construction

Throughout all local closures T has liberties in addition to its
first eye. In a straight march the next edge point and the next
backing point suffice. At entry to the obstructed end, the first
edge point and at least one of u,v are free. When U,V were both
occupied, the first edge and u remain free through the forced tip
extensions. Every temporary unattached extension has two liberties
before the enemy turn, or already touches T.

For clarity in the full-coverage branches, after t = 1 the opening
and cap consume two points and there are at most three initial
invaders. In Case 3 the bottom approach through s and the two forced
replies occupy four more. Continuing through W up to row 3 needs at
most h−4 extensions and h−4 answers, plus Q, one answer, and an
attachment. Thus even this branch consumes at most 2h+4 of the 4h
points. In Case 4 the longest route uses d, the answer at a, Q,
the answer at e and D. Advancing from Q to row h−2 adds at most
h−5 friendly stones and h−4 enemy plays, and the final contact at
most one more. This accounts for at most 2h+2 points. Captures only
increase the vacancies. The first eye is separate from the covered
remainder, which therefore supplies another vital region.
