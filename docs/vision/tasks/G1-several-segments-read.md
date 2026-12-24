# G1. An index made of several smaller ones, read

- **Step:** G1 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for its trigger, E1, B2
- **Depends on:** E1, B2
- **Needs from the maintainer:** a real library that meets [the trigger](../design/small-writes.md#step-2-segments-drawn), or the start of phase 7; [VD-08](../decisions.md); later a yes to a one-way step for those who use it
- **Size:** L: part of about 3,000 lines for G1 to G4 (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** segment numbers above 0 in B1's table; the natives, the package number
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

One changed note rewrites all sections of an index; at 100,000 read files that was 166.9 MB (7 December). If an index may be several small ones, a change writes one small one. For a phone this is not needed: there the waiting list was the cost, and B1 and B2 take it out. **So this waits for a real library that suffers.**

## What

The trigger, one of two: (a) phase 7 starts and copies are to be sent piece by piece; (b) a real library, not a made one, where one small change writes over 50 MB *and* its owner sees the delay or the wear ([VQ-28](../open-questions.md)). Then: the leaf runs one plan over each segment and calls E1's join, inside one handle. No writer yet; the tests make the segments.

## Tests named in the plan

VT-SEG-01: 1, 3 and 8 segments against one, D-J2 and D-PROSE 12,000: answers equal byte for byte. **0 differ.** Tools: TB-14, TB-10.

## What must be designed before this is cut in detail

- Title, name and profile sections for each segment: the design names some of them and not how the title's statistics are joined.
- First-use tables for each of eight segments, by memory.
- `find`, `scan`, `list_files` over segments of one index, in one order.

## Least sure of

Whether anybody will ever need it here.
