# A diagonal defense in a 4×4 chamber

In [Blocked diagonal](examples/blocked_diagonal.txt), Black can play
**D4 or C3**. In [Eight intruders](examples/eight_intruders.txt)
Black can still play **[D4](docs/diagonal.png)**. This argument uses two reflected ways
to connect, a reserved pair, and a count of the opponent's available
placements. It requires at most four friendly stones in total.

## Eight points must be empty

Use this orientation, or any rotation or reflection. The sixteen
orthogonal neighbors just outside the chamber must belong to a single
connected defending chain T. Each point inside must be empty or
occupied by the opponent. The defender moves first.

    a b c d       5   ? . . ?
    e P f g       4   ? ? . .
    h i Q j       3   . . ? .
    k l m n       2   ? . ? ?
                      B C D E

The dots b,c,f,g,h,i,j,l must be empty. The question marks are
independent. In particular, P and Q may both be occupied. Assume no
suicide and positional superko. Require f to be a legal opening and
free of friendly stones on every supplied earlier board.

## The strategy

Start at **f**. Keep **h and l** in reserve. The first time the
opponent takes either of these while the pair is untouched,
immediately take its mate. Resume the construction after that.
If both are still free at the end, take either to complete the proof.

1. Attach f to T through either free point c or g. One is always
   available. If the opponent took a reserve point first, both
   connections were still free on the turn spent taking its mate.
2. Use the row for the chosen connection. Take one free closing
   point. If both have been occupied, take **i**.

| Connection | Closing points | If both are occupied |
| --- | --- | --- |
| c (D5) | g (E4) or j (E3) | i (C3) |
| g (E4) | c (D5) or b (C5) | i (C3) |

The reflection through d and k exchanges the two rows and swaps
the reserve points. It fixes f and i. It suffices to check the
first row.

## Why i remains available when needed

Count only the opposing turns outside the reserve. Before the
connection there is at most one. Before closure there are at most
two. If g and j are both occupied, those two turns account for both
stones. Thus i is free. If a reserve point has already been secured,
i immediately joins it. Otherwise i has two liberties h and l, so
the opponent cannot take it or block both connections in one turn.

The first stone f is safe for the same reason until it joins T.
Before any opposing turn during construction at most three friendly
stones and two opposing stones have been added. Six points b,c,g,h,j,l
started as distinct liberties of T. The first friendly stone f
uses none of them. At least two such liberties therefore remain.

## Why there are two eyes

In the first row, the final friendly additions are f, c, a closing
point and one of the two reserve points. The table lists a complete
component cut off by those additions.

| Closing point | Reserve secured | One resulting pocket |
| --- | --- | --- |
| g | either | d |
| j | either | d,g |
| i | h | a,b,e,P |
| i | l | a,b,e,P,h,k |

Every other nonfriendly point belongs to a second component containing
m. Every vertex of both components touches T or its extensions.
The original wall covers the perimeter. The new stone f covers P and
Q, and the reserve covers i unless i has joined the chain. These
contacts hold even for points freed by captures. A completely
occupied component loses its stones at closure, leaving vacancies.
Both regions are therefore vital for the same chain. The final play
is legal even if it completes the boundary of a full pocket.

All friendly stones persist. In particular f distinguishes every
subsequent board from the supplied history. Each friendly move
occupies a new point, excluding repetition within the construction.

## When the attacker moves first

Allow enemies on any subset of the four corners a,d,k,n. Require
the other twelve points to be empty and all four central points to
be clear of earlier friendly occupation. In this setting one more
attack still leaves a defense.

Partition the square into the following pairs. Equal letters label
the two points of each pair.

    F F C H
    A A C H
    D G E E
    D G B B

In the orientation used above, **e and P** form the first pair
and **m and n** form the second. Either attack misses the eight
points required for opening f. Rotate both pairs and the opening
together by quarter turns. The eight resulting pairs cover every
point exactly once. The following table uses the coordinates of
[Four intruders](examples/four_intruders.txt).

| Attack in either pair | Defend | Reserve |
| --- | --- | --- |
| B4 or C4, D2 or E2 | D4 | B3 and C2 |
| D5 or D4, B3 or B2 | D3 | C5 and B4 |
| E3 or D3, C5 or B5 | C3 | E4 and D5 |
| C2 or C3, E4 or E5 | C4 | D2 and E3 |

Ignore occupied points. A pass or outside play permits any of the
four openings. The attack cannot capture T because the eight
noncorner points along the wall are liberties. Each defensive
opening lies outside its attack pair. It is a first friendly
occupation and stays on the board throughout the construction.

## Counting the covered positions

The group of eight rotations and reflections of the square acts on
the diagram. The reflection fixing f and i preserves the required
points, leaving four distinct choices for f. Each has eight optional
opponent locations. This gives **4 × 2⁸ = 1,024** pairs of a starting
diagram and a certified opening. The sets overlap across orientations.

| Existing invaders | Distinct starting diagrams | Classes up to symmetry |
| ---: | ---: | ---: |
| 0 | 1 | 1 |
| 1 | 16 | 3 |
| 2 | 76 | 13 |
| 3 | 180 | 26 |
| 4 | 249 | 36 |
| 5 | 212 | 30 |
| 6 | 110 | 16 |
| 7 | 32 | 5 |
| 8 | 4 | 1 |
| **Total** | **880** | **131** |

The [geometry tests](test_diagonal_geometry.py) flood the pockets
independently and count the union of the four families. The
[solver tests](test_diagonal.py) check all 1,024 openings against
the corresponding starting boards. Other rules may also apply.
These counts describe this theorem alone.
