# Changelog

## 0.38.0

- Use two adjacent central vacancies to bridge a 4×4 square.
  All 120 ways to place two invaders now have a verified defense
  when the enclosing chain moves first.
- Check all 560 starting positions with three invaders. The
  solver finds a defense in 332 and leaves 228 unresolved.
- Verify 896 bridge openings across 656 distinct placements,
  including the seven invaders in Central bridge.

## 0.37.0

- Use a preferred connection for side invasions. Resolve twelve
  more placements of two attacking stones in a 4×4 square.
- Check the fifteen possible eye boundaries under all eight
  symmetries. Compare the two connections in Occupied flank.

## 0.36.0

- Defend a 4×4 square with the attacker moving first and any
  subset of the corners already occupied by opponents.
- Show all eight pairs of attacks and their rotated answers in the
  editor. Check the partition and the answers without playing a move.

## 0.35.0

- Solve Blocked diagonal at D4 and C3. D4 also works with eight
  invaders. The editor highlights the two ways to connect, their
  closing points and the reserve pair.
- Verify 1,024 openings for 880 distinct starting positions. Of
  these, 632 returned unresolved in 0.34.0.

## 0.34.0

- Find a second eye by reversing the unused end of a long strip or
  splitting the first eye. Two separate reserves can now suffice.
- Find B3 and M3 in Busy bays. Show how each choice of closing point
  changes the length of the remaining strip in the editor.
- Check every first strip length from four through eleven with a
  clear or invaded start, including the one-point tail.

## 0.33.0

- Fix a gap in the private-eye proof. A private component can contain
  points that do not touch the invasion. The direct rule now requires
  full coverage of at least one such component. Recheck older proofs
  with the updated verifier.
- Match disjoint pairs to the missing contacts inside the private
  eye and along the target's escape routes. Support both turns,
  including the three-pair example in Private triple.
- Find White C3 in Private seventeen, leaving all 19 Black liberties
  untaken. Check this construction for every board size from 6 to 25.

## 0.32.0

- Allow pre-existing intruders inside protected pockets for two and
  three gates. Check the coverage of every vertex in each pocket.
  Only empty points can serve as gates.
- Extend the same argument to direct defenses against a first attack.
  Defended link changes the result of Twin squares with a single
  additional black stone at E7.
- Verify 72 more marked inputs in the exhaustive 3×3 audit and
  shorten the proof for 33 single-intruder rectangle placements.

## 0.31.0

- Cover existing invaders in four-gate proofs. Black D3 now answers
  White C4 even when the attack is already on the supplied board.
- Audit all 74,529 single-invader placements in enclosed rectangles
  of side lengths 3 through 23. Solve 10,153 symmetry classes and
  check all 379,244 move claims against the corresponding boards.
- Try a rectangle certificate before computing separators in a single
  large chamber with at most one invasion. Keep the immediate proof
  checks first and retain the pairing strategy in narrow chambers.

## 0.30.0

- Prove life in four-wide rectangles after a single invasion, including
  the cases where three corners are already obstructed after the first eye.
- Check all 529 isolated empty rectangle dimensions on **both** turns.
  The audit verifies 4,914 claims across 1,058 marked puzzles.
- Add 20- and 44-point examples with a first attack or an existing invader.

## 0.29.0

- Force two eyes with strips on three sides. The side lengths are
  independent and the fourth side can be open.
- Find C2 and J2 in Blocked ring. Show the required points and the
  start of the far strip in Open ends, Short turn and Uneven sides.
- Verify the side walls and end caps in all eight orientations.

## 0.28.0

- Extend the first attack proof to five-wide chambers by reflecting
  across the two axes. Include a separate proof for the 5×5 square,
  where the two turns around an obstructed corner share the center.
- Check the advertised answer to each possible single intrusion for
  lengths 5 through 23. Test the geometry of the extra connections
  and the shared-center cases separately.

## 0.27.0

- Match liberties to cover irregular chambers. Use a 2-SAT implication
  graph to prove that every selection of one point per pair isolates
  a separate eye. The proof permits enemy stones inside the chamber.
- Certify all three-wide empty rectangles with either player starting.
  Find D4 in Invaded pairs and prove life in Nine intruders.
- Mark mates in the editor and SGF. Check the pairings against their
  original board, including history, when reading a proof.
- Resolve 64 more marked starting positions on the 3×3 board.

## 0.26.0

- Prove that one arbitrary attack cannot kill the surrounding chain
  in a clear rectangle of at least 6×6. Only two outer layers and
  four extra connection points need to start empty.
- Show a safe response for each of four zones in the editor, CLI and
  SGF. Recompute every zone and its orientation during verification.
- Find two reflected openings when the puzzle already contains an
  intruder on the outer layers. Check the geometry for all 324 sizes
  from 6×6 to 23×23 and all 36 single-intruder setups on 6×6.

## 0.25.0

- Extend the three-wide rectangle rule to chambers ending at the
  physical board edge. The final pair of liberties now participates in
  the defense. Check both long walls, the starting cap and orientation.
- Add 12-, 21- and 36-point side examples and show which closing
  and extension points remain available on the last row.

## 0.24.0

- Count which first attacks can spoil a separator proof. An empty
  intersection of blocking sets certifies a family of defenses.
- Show how a selected point affects all options in the editor without
  playing a stone. Recompute each blocking set when checking a proof.
- Cover 3×3, 3×4, 4×3 and 4×4 rectangles with either player moving first.

## 0.23.0

- Add `FORCED_LIFE` for positions where the defender needs to respond
  and can survive any first attack. Show replies and any required
  finishes in the editor, JSON, SGF and command-line output.
- Audit all 88 attacker-first rectangular chambers one or two points
  wide, up to 23 in length. Check direct responses, rows with three
  or more finishes and optional independent eyes.

## 0.22.0

- Strengthen the rectangle proof for chambers at least 6×5 in either
  orientation. A connection along the second row removes the need for
  any open point in the center. Clear only the outer two layers of
  existing stones and prior friendly occupation.
- Show the required points in the editor. Add solid and mixed centers
  and a blocked perimeter where this proof correctly abstains.

## 0.21.0

- Extend the strip argument to an opposing stone on the first edge
  point. Add two 115-point examples with one and four intruders.
- Audit 529 defender-first rectangle dimensions up to 23×23, transport
  proofs across the diagonal and check every submitted claim. Run
  this audit in GitHub Actions.

## 0.20.0

- Prove life in fully surrounded empty rectangles with sides at least
  3 and 6, as well as 4×5 and 5×5. Use three ordered corners as the
  certificate, including after rotation or reflection.
- Document the geometric proof, including opposite-corner interference.
  Add a slider to explore how the length of the first eye affects the
  second-eye argument.
- Add five examples from 18 to 289 empty points and check the proof
  geometry up to the maximum supported board size.

## 0.19.0

- Prove captures inside invaded chambers of any size when one chain
  controls the target's escape space and keeps a private eye.
- Distinguish private from shared points in the preview. Add 9-, 12-
  and 20-point examples, including a move that leaves all five target
  liberties untouched.
- Verify the defender-first result independently. The exhaustive 3×3
  audit resolves 1,312 more marked positions.

## 0.18.0

- Prove life along a straight strip of any length. Require either a
  separate vital region or three mutually disjoint reserve strips.
- Add 35-point and 115-point examples and an interactive strip diagram.
  Keep the rows in order across symmetry transforms and exports.
- Give the strategy a distinct result and reject overlapping, reordered
  or missing rows in submitted proofs.

## 0.17.0

- Combine the pairing and small-eye theorems. Use the grid's two
  colors and deficient sets of a matching to identify possible gaps.
- Apply both complete and partial pairings with a finite outside-liberty
  budget. Report any remaining eye and the weakest wall's margin.
- Add the two-sided A2 puzzle and three races with 16–20 points.
  The earlier staircase gate now has four additional opening proofs
  and a defender-first forced capture proof.

## 0.16.0

- Remove the 32-point limit on three-gate life proofs. Bound the number
  of components a cut can create and skip geometrically impossible sets.
- Keep every qualifying opening. Limit large response tables in reports
  to eight choices per level, with complete tables available in Python.
- Compare every connected 3×3 subset, with and without a single invader,
  to direct flood counts. Add a 37-point bridge example.

## 0.15.0

- Prove life from an interior opening, even before joining the target.
  The new `PROVEN_FOUR_GATE_MOVE` status requires three further plays.
- Add a 4×4 square and a 3×5 rectangle. Show the neighbor, anchor and
  finish options in the editor and include them in exported proofs.
- Check all four-point separators by independent component counts.

## 0.14.0

- Bound the number of turns available to attack each surrounding chain.
  Compare the weakest wall's outside liberties with that bound. Allow
  an extra turn for the defender when moving first.
- Add six cases including an enclosure where both sides want F8. The
  exhaustive 3×3 audit resolves 336 additional marked positions.

## 0.13.0

- Prove life by unordered three-point separators. The distinct
  `PROVEN_THREE_GATE_MOVE` result requires two further friendly plays.
- Check every proposed separator directly without generating another
  board. Include the response and finish table in every output format.
- Add a 3×4 rectangle and two larger chambers. Qualifying triples can
  resolve a pair of joined squares where a single cut was insufficient.

## 0.12.0

- Apply Hall's marriage theorem to find disjoint routes for attacking
  multiple interior points. Display the pairings in the editor and CLI,
  and export them in SGF annotations and verifiable JSON.
- Verify matchings directly and carry their coordinates through rotations,
  reflections and color swaps.
- Compare the matching algorithm against Hall's condition on all 19,683
  assignments of three roles to a 3×3 grid.

## 0.11.0

- Prove life using pairs of separators that protect two small pockets
  even when a large central area remains exposed.
- Check separator certificates by a separate connected-component
  calculation. Compare the regions for each response in the editor.
- Add compact nine, wide fourteen and two 21-point chambers. Identify
  a second opening in the existing miai split puzzle.

## 0.10.0

- Prove attacks on enclosures of arbitrary size when an independent
  living wall can advance, including cases where the first move makes
  that wall alive. Check the full reachable area and repetition history.
- Show the attacking eyes and enclosure in the one-move editor preview.
- Add a 28-liberty attack, a 15-point enclosure, an 18-liberty gate,
  a full-width edge test and counterexamples with unsupported walls.

## 0.9.0

- Add an exhaustive static audit of all 2×2 and 3×3 setups to CI.
  Check independent chains and liberties, every proof, equivalent move
  sets and the orbit count from Burnside's lemma.
- Show the board's orbit and stabilizer under **Proof details** and add
  a color-and-turn swap to the editor. Compute the symmetry report in
  one pass over the eight orientations.

## 0.8.0

- Distinguish forced capture with the defender to move from an unresolved
  puzzle. Certify sealed one- and two-point chambers, a closed square,
  an invaded star and targets contained by independent living walls.
- Verify the outcome without playing any move. Transform the area and
  supporting chains for equivalent SGFs. The editor explains why the
  target cannot be saved.
- Check all claim types in the benchmark, including positions with no
  recommended move. Exercise 47 cases across 376 orientations and check
  folder proof transport on 720 generated SGFs.

## 0.7.0

- Prove connected invasions in sealed chambers up to seven points.
  The output identifies the hub and which vacancy to reserve.
- Report the weakest outside chain's liberty count and the bound on
  defensive plays in certified races.
- Check static occupancy and capture reductions on seven-point crosses.
  Add an invaded line, two seven-point kills and a closely related refusal.
  One kill proves that two free arms guarantee access to the far corner.

## 0.6.0

- Solve folders of marked SGF puzzles with `batch`. Share proof witnesses
  across rotations, reflections and simultaneous color and turn reversal.
- Add folder verification with `verify --against`, six sample puzzles and
  a regression test that generates all 16 images of each standalone case.

## 0.5.0

- Prove life by two independent connections or two eyespace cuts.
  The new `PROVEN_MIAI_MOVE` result requires a follow-up response.
  Immediate pass-life certificates retain priority.
- Verify the response set and repetition conditions in proof JSON.
  Show responses in the terminal, as squares in SGF and in board previews.
- Add five regression cases, bringing the symmetry suite to 320 checks.

## 0.4.0

- Add a local browser editor with setup tools, undo, rotation and reflection.
  Switch the side to play, compare proved moves and preview captures and
  protected regions on the board.
- Load SGF or text setups and export proof JSON or marked SGF variations.
  The server uses the standard library and listens only on 127.0.0.1.
- Add loopback tests for import, preview, export and request validation.

## 0.3.0

- Prove moves in bulky five, rabbity six and invaded square shapes. Count
  outside liberties to certify short capture races, close gaps against a
  living wall and recognize extensions that secure a vital region.
- Accept earlier history for forced kills when no prior board contains
  an invader in the relevant area.
- Assemble multi-node SGF setups before play and select a chain using
  triangle marks. Check proofs against independently supplied puzzles.
- Tighten proof parsing and protect input files and their hard links.
- Expand the suite to 89 unit tests and 35 regression cases in 8 orientations.

## 0.2.0

- Recognize pass-alive regions containing opposing stones, and verify their
  empty liberties rather than treating every occupied point as a liberty.
- Extend eyespace splitting to invaded regions and multiple friendly boundary
  chains. Add rules for joining unproved chains and capturing to live.
- Add sealed two-point and square-four capture rules, plus continuation of a
  star-shaped nakade whose center is already occupied by the attacker.
- Reuse winning certificates across move orbits of the complete position's
  stabilizer, including target, turn, ko, and supplied repetition history.
- Import UTF-8 SGF FF[4] root puzzles and explicitly selected recorded positions;
  preserve captures, turns, passes, ko, and history. Export standalone puzzles
  and one-move recommendations as SGF variations.
- Export versioned, self-contained JSON proof bundles and check them with
  `verify`, without calling the solver. Reject inconsistent or damaged proofs.
- Validate setup legality at the API boundary, provide more useful unresolved
  explanations, and cache immutable board components with bounded caches.
- Add 26 authored regression cases with 208 symmetry checks, and expand the
  unit suite to 62 tests. CI runs both suites and the demo on Python 3.10/3.13.

No move-sequence search or learned evaluation has been added. Unresolved cases
remain unresolved; this is not a complete tsumego solver.

## 0.1.0

- Initial square-board symmetry explorer, empty-region life certificates,
  four structural move rules, ASCII/JSON CLI, and 37 tests.
