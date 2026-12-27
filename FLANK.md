# A defense against invaders along the sides

In [Occupied flank](examples/occupied_flank.txt), Black **[D4](docs/flank.png)**
gives a defense against five stones along the sides. The upper
and right connections play different roles. A reflection exchanges
them, so check all eight orientations.

Use the same labels and wall as in the [diagonal proof](DIAGONAL.md).
The defender moves first. All sixteen exterior neighbors belong to the
same target chain T. Inside, only a,d,e,h,j can be enemy stones.
All eleven other points must be empty.

    a b c d       5   ? . . ?
    e P f g       4   ? . . .
    h i Q j       3   ? . . ?
    k l m n       2   . . . .
                      B C D E

Play **f**. Attach to T through **g** if possible. Only if g was
blocked, take **c**. These are two distinct liberties of f. The
opening must be legal and free of friendly stones in the supplied
history. All later friendly placements are on fresh points and f
stays on the board. We use no suicide and positional superko.

## Preferred connection g

The two sets of interest are **{b,c}** and **{P,Q,l}**.
Taking one point in each closes d or c,d and covers the center i.
The first two opposing turns can remove at most two points.

* If both sets have a free point, at most one set has just one.
  Secure the last choice in that set first. The other set has
  at least two choices, so one stays free. If neither set is
  down to one point, start in either.
* If b and c were both blocked, the rest of the required points
  are undisturbed. Take i. It has at least P,Q,l as liberties.
  Attach at l if free. If l is blocked, take Q to join f and i.
  Both k and n are then free, so either can complete the defense
  after one more opposing turn.

## Other connection c

The first attack must have been at g. If Q is still free, take
it. Only two opposing turns since c can have interfered with
n,m,l. Any remaining one closes an eye on the right.

If Q was blocked, the two attacks so far were g and Q. Take i.
Both P and l are free liberties. Attach at l if possible. If l
is blocked, take P to join i to f. Now k and m are free. Take
either available point to seal the left pocket.

## Checking the boundaries

At least seven points b,c,g,k,l,m,n start as liberties of T.
The construction needs at most five friendly placements. Before
each opposing turn at most two original wall liberties have been
used by the defender and three by the opponent. Thus T has at least
two liberties. The only potentially detached stones f and i also
have at least two liberties while exposed.

The table gives the complete possible sets of friendly additions.
Each separates the chamber into two regions. In every row all
remaining vertices touch the extended T, including points where
enemy stones could be captured. A fully occupied region loses its
stones on closure. Each region is therefore vital.

| Friendly set | One of the two pockets |
| --- | --- |
| f,g,b and one of P,Q,l | c,d |
| f,g,c and one of P,Q,l | d |
| f,g,i,l | Q,j,m,n |
| f,g,i,Q,k | j,l,m,n |
| f,g,i,Q,n | j |
| f,c,Q,n | d,g,j |
| f,c,Q,m | d,g,j,n |
| f,c,Q,l | d,g,j,m,n |
| f,c,i,l | d,g,Q,j,m,n |
| f,c,i,P,k | a,b,e,h |
| f,c,i,P,m | a,b,e,h,k,l |

The [geometry tests](test_flank_geometry.py) check all fifteen
sets in each of the eight orientations by flooding the remaining
vertices. The [recognizer tests](test_flank.py) check all 248
placement and opening pairs on 169 distinct starting diagrams.
No response boards are generated.
