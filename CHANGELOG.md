# Changelog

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
