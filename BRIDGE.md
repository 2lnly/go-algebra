# Two adjacent central invaders

In [Adjacent centers](examples/adjacent_centers.txt) the two lower
points of the central 2×2 are occupied. Black can play either of
the two above them, **C4 or D4**. In [Central bridge](examples/central_bridge.txt)
five more points are occupied. **[D4](docs/bridge.png)** still works.

## The nine required vacancies

Use the [diagonal notation](DIAGONAL.md) and any of the eight
symmetries of the square. T is the same defending chain along all
four walls. All exterior neighbors must be present and belong to T.
A dot must be empty. A question mark may be empty or hostile.

    a b c d       5   ? . . ?
    e P f g       4   . . . .
    h i Q j       3   . ? ? .
    k l m n       2   ? . ? ?
                      B C D E

The defender plays **f** first. Require a legal opening on a point
that never held a friendly stone in the supplied history. The rule
uses no suicide and positional superko. The opening stays on the
board and every friendly play occupies a fresh point.

## A pair and a triple

Connect f to the wall through c or g. A single attack cannot take
both liberties. Now use the corresponding row.

| Connection | Close the upper corner | Cover i |
| --- | --- | --- |
| c (D5) | g or j | P, h or l |
| g (E4) | c or b | P, h or l |

The two sets in each row are disjoint. By the defender's third
turn there have been at most two opposing placements. If each set
has a free point, at most one set can be down to its last choice.
Take that choice first. If both have at least two choices, start in
either. One more opposing play cannot exhaust the other set.

Taking one point from each set gives two vital regions. With both c
and g, the small pocket is d. With c and j it is d,g. With g and b
it is c,d. The triple guarantees contact with i even when an enemy
there is later captured. Every vertex on the perimeter touches T,
and P and Q both touch f.

## If the pair is blocked

Two attacks on the pair leave **P, e and h** free. Extend from f
to P and then take either e or h. The latter two choices both touch
the wall. The following pockets result.

| Existing connection | Closing at e | Closing at h |
| --- | --- | --- |
| c | a,b | a,b,e |
| g | a,b,c,d | a,b,c,d,e |

Every pocket has a second region outside it containing m. The two
central points i and Q touch P and f respectively. All other points
outside the friendly chain touch T as well. A full region loses its
stones on closure, leaving a liberty. Both regions are vital.

The target started with at least seven distinct wall liberties.
Before any opposing turn at most two were used by the defender
and two by the opponent. The opponent cannot capture T during the
construction. The only detached stone f is safe until it attaches.
At most four friendly placements are needed, including the opening.

## What the tests count

The [geometry checks](test_bridge_geometry.py) independently flood
all sixteen closure descriptions in all eight orientations. The
[solver checks](test_bridge.py) verify **896 distinct placement and
opening pairs** across 656 starting diagrams for the bridge alone.

The bridge, diagonal and side arguments overlap. Taking the union
of their permitted starting diagrams gives 1,304 placements in
188 symmetry classes, with 1,664 distinct placement and opening
pairs. Other rules, including the four-gate proof, cover additional
positions. The solver stops at the first successful family, so it
need not return every possible winning move.
