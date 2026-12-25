# Move rules and their proof obligations

These rules are sufficient conditions, not a complete classification of Go.
The engine derives candidate points from a graph and checks each candidate
once as a move. It never expands an opponent reply. The separate verifier may
recompute the same one-move result to validate a certificate.

`verify_certificate` checks a structural life witness. `verify_move_proof`
checks a move's legality, rule hypotheses, and attached witnesses. These are
ordinary Python checkers backed by the arguments below, not a formalization in
a proof assistant. Tests check applications, invariance, and counterexamples;
tests alone do not prove the general theorems.

## Common setting

The board is a finite square grid with orthogonal adjacency. Suicide is illegal.
The target `T` is one entire chain, and `L(T)` is its set of liberties.
The outside of the supplied board is a real board edge.

A **life certificate** consists of same-colored chains and empty regions:

- Each region's entire boundary consists of certified chains.
- Every certified chain has two distinct certified regions whose every point
  is a liberty of that chain.

The first such region to be completely filled by the opponent could not capture
any boundary chain, since those chains retain liberties in another region.
Filling it would therefore be suicide. No certified chain can be captured before
two of its regions are filled. This is the structural pass-life argument.

Legal-move checking places the stone, removes all captured opponent chains, then
rejects suicide. It also rejects the supplied ko point and any resulting board
listed in the positional-superko history. There is no legal-move enumerator.

## Split an eyespace

Let `R` be an entire connected empty region bounded only by the target `T`.
An articulation vertex `v` of its graph is a point whose removal disconnects `R`.
Tarjan's algorithm finds these points directly from graph connectivity.

Playing a friendly stone at `v` separates the empty space into smaller regions.
This alone is **not sufficient**: the separated areas might not be secure eyes.
The checker must find and verify a life certificate for `T` on the resulting
board. Only then is `v` returned as a living move.

For a three-point path `a — v — b`, the two single-point regions at `a` and `b`
supply the witness. Straight three and bent three have the same graph. Larger
spaces can have several valid cut points; each is checked independently.

The new stone need not connect to `T` immediately. In a cross-five space, a
center stone and its surrounding chain can support the same separate eye
regions; the certificate must include both chains.

## Connect to life

Let `A` be an already certified friendly chain and `T` the target. Candidate
points come from `L(A) ∩ L(T)`. Exclude points contained in the certificate's
supporting regions: filling one of those could destroy the life proof.

A legal move at a remaining common liberty joins `A` and `T`. The original
supporting regions remain empty and their liberties remain available to the
merged chain. The implementation additionally recomputes and verifies a life
certificate containing the target after the move.

The rule does not treat a merely promising or loosely connected neighboring
group as alive.

## Capture at the last liberty

If it is the attacker's turn and `L(T) = {v}`, playing at `v` removes every
stone of `T`, provided that move is legal. The verifier checks the actual
resulting board, including captures before suicide, ko, and supplied history.

The conclusion is capture of this target chain. It does not evaluate a possible
subsequent recapture, material exchange, or the overall score.

## Sealed-star nakade

An empty eyespace has graph `K1,k` when it has one center `c`, `k` leaves,
each leaf is adjacent to `c`, and leaves are not adjacent to one another. On
this grid `k <= 4`. The implemented starting shapes use `2 <= k <= 4`:

| Graph | Usual shape | Candidate |
| --- | --- | --- |
| `K1,2` | Straight three or bent three | Middle of the path |
| `K1,3` | T four | Branching point |
| `K1,4` | Cross five | Center |

The following guards are all required:

1. `R` is an entire connected empty component, with exactly this star graph.
2. Every boundary stone of `R` belongs to the one target chain `T`.
3. Every leaf is a liberty of `T`, and **all** liberties of `T` are in `R`.
4. Every opponent stone touching `T` belongs to a verified pass-alive chain.
   If there are no such stones, this condition is vacuous.
5. It is the attacker's turn, and playing at `c` is legal.
6. No prior forbidden positions have been supplied. Their effect on future
   captures is beyond this static rule.

The surrounding chains cannot be captured by the defender, and there is no
outside liberty through which the target could expand. The attacker's moves
inside `R` do not fill the surrounding chains' supporting regions.

**Theorem.** Under these guards, the center move allows the attacker to force
capture of `T`.

**Argument by a decreasing quantity.** After occupying the center, the attacker
can occupy any remaining leaf on each turn. These stones form one connected
chain. A non-final leaf move has another empty leaf as a liberty. If the
attacker occupies the final leaf, it captures `T` and is legal.

The defender cannot split this connected invading chain. Its only local moves
occupy leaves, consuming its own liberties. If the defender occupies the final
leaf instead, it captures the invading chain. The newly empty space consists
of the center and the leaves that the attacker occupied: another star, with
**strictly fewer points**, because at least the defender's last leaf now
belongs to `T`. The attacker moves next and occupies the center again.

Repeat this argument on the smaller space. A single-point eye is captured
directly; a two-point space is the one-leaf base case of the same argument.
The size strictly decreases each time the defender captures, so the defender
cannot repeat this defense indefinitely. If it does not capture, the attacker
fills the finite remaining leaves and captures `T`. Moves elsewhere cannot
give `T` outside liberties or remove its pass-alive surrounding chains.

This supplies an induction proof for the whole shape family. The program checks
the graph and guards; it does **not** run this strategy, unroll its induction, or
enumerate the defender's choices at runtime. Starting without previous history,
local boards do not repeat: stones are added during a phase, and each defensive
capture leaves additional permanent defender stones and a smaller eyespace.

The three-point vital-point technique and the condition on surrounding stones
are discussed in Richard Hunter's
[British Go Journal 204 article](https://www.britgo.org/files/bgj/bgj204yly.pdf#page=8).
The graph formulation here states the narrower conditions the code actually
checks. It does not cover all techniques called nakade.

## Symmetry and limits

The four rule families use adjacency, connectivity, set containment, and
certificates. Those properties are preserved by every square-board rotation
and reflection. Thus a valid move `v` on `P` becomes `g(v)` on `g(P)`. Ko points,
targets, and all forbidden historical boards must receive the **same** `g`.

An open outside liberty, an unsafe surrounding chain, a non-star eyespace, a
failed life certificate, or a repetition restriction can prevent a conclusion.
The engine returns unresolved in these cases. It does not infer death from
failure to prove life, claim that the center of every shape is a vital point,
or promise that a finite rule library will solve arbitrary tsumego.
