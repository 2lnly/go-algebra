# Life along three sides

In [Open ends](examples/open_ends.txt), play Black C12. The left
edge runs down from B12 to B5. The right side is much shorter. Its
first backing point is H10 and its far corner is J12. The empty
points between the two ends can connect to the rest of the board.

## Shape

Number rows downward and columns to the right, allowing rotation or
reflection. Let **d ≥ 4, h ≥ 6 and k ≥ 3**. The two side lengths h
and k are independent. The following points must exist.

| Side | Initially empty | Stones of the same connected target T |
| --- | --- | --- |
| Top | Rows 1 and 2 in columns 1 through d | Row 0 in columns 1 through d |
| Left | Columns 1 and 2 in rows 1 through h | Column 0 in those rows, plus (h+1,1) and (h+1,2) |
| Right | Columns d−1 and d in rows 1 through k | Column d+1 in those rows, plus (k+1,d−1) and (k+1,d) |

The defender can force two eyes by playing **(1,2)**. Require that
opening to be legal and no previous board to contain a friendly stone
on the listed empty points. No condition is imposed on the center
or the space between the lower ends. A bottom wall is unnecessary.

Use no suicide and positional superko. Every friendly placement is
the first friendly occupation of its point, so it cannot repeat a
previous board. In each pocket below every point touches T or its
permanent extensions. If the pocket is full, closure captures its
occupants. Once a pocket is sealed the opponent cannot fill its last
vacancy while T has another liberty.

## First eye

Use the [strip argument](RECTANGLES.md#a-strip) down column 1 with
column 2 as backing. After each backing stone, take the next edge
point if free. Otherwise extend the backing. The last backing stone
seals the whole edge. Before each reply the first edge point and
the next cap are both free. The closing prefix has length t and
the cap is (t+1,1), already T if t = h.

If t ≥ 5, the forced blocks in rows 2 through t form one chain.
If the opponent also took (1,1), closure captures them all.
Otherwise their sole liberty is (1,1). The opponent cannot fill it
because at least one of the k right-edge liberties is still free.
Capture there. In either case an empty path of at least four points
remains with the opponent to play. At least two internal cuts exist.
Take a free cut to split the path into two eyes, capturing an
intruder in a filled singleton if needed.

## Short first eye

For t ≤ 4, at most two opposing placements can interfere elsewhere,
one deviation permitting closure and one reply after it. Use either
of these disjoint strips if its edge and backing are clear.

* Top runs left along row 1 from column d through column 3, backed
  by row 2 and capped by (1,2).
* Left runs up column 1 from row h through row t+2, backed by
  column 2 and capped by (t+1,1). Its length h−t−1 is at least one.

Both starting backing points touch T. Either clear strip secures the
second eye. If both are disturbed, exactly one opponent is in each.
Use Right upward from row k along column d backed by column d−1.
Both starting points touch the lower cap. Left misses Right entirely.
Top meets Right only in the upper-right 2×2 corner. A clear Right
therefore works immediately. Otherwise use the following construction.

## One obstructed corner

    column     d−2   d−1   d
    row 1       w     v    u
    row 2       W     V    U
    row 3             s    p

Reach s or close earlier. At k = 3, s itself is the opening.
All preceding blocks were on the edge through p, leaving (k,d)
free. After the reply to s take U if free, sealing rows 3 through k.

If U is occupied and V free, take V. At d = 4, w is the opening,
so the edge plus v is enclosed. Otherwise take the first free point
among u, v and w after the reply. At most three opponents can occupy
U,u,v,w, counting the original obstruction and the replies to s and V.
The three closures respectively cap the edge before u, complete its
backing, or enclose it together with v.

If U and V are both occupied, they account for the corner obstruction
and the reply to s. At d = 4, W is either already T or can be taken
next to w. This encloses the edge with v and V.

At d ≥ 5 play W and extend leftward on row 2. At a tip (2,c),
stop if the point to its left is already in the first backing.
Otherwise both (1,c) and (2,c−1) are free liberties of the tip, even
if it is detached. Take (1,c) if still free after the reply. If
blocked there, extend to (2,c−1). Every further extension requires
a block directly above the previous tip. Hence no other interference
is possible. At column 2 the extension joins the opening.

At closure in column j the pocket consists of the right edge, V,
and row 1 in columns j+1 through d−1. Its only inner point V touches
s and W. The center cannot reach the pocket. During construction
T keeps other liberties besides the first eye. Before the reply to
s and any play at a free V, at least two of (k,d), u and v are free.
During the extensions all three remain free until a possible final
deviation. The two eyes are independent.
