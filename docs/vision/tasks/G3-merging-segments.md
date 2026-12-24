# G3. Putting segments together again

- **Step:** G3 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for G2
- **Depends on:** G2
- **Needs from the maintainer:** nothing beyond G1's
- **Size:** L: part of about 3,000 lines for G1 to G4 (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** `ss_merge`; the natives, the package number. Each is the maintainer's
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Segments pile up, and each makes every search a little slower. Merging puts neighbours together in quiet hours. It must never change an answer, and a crash in it must cost nothing.

## What

By [merging](../design/small-writes.md#merging): the host starts it with a limit of bytes; over 16 segments the next update does it and says so. Result: one new segment in a new generation, published by B1's rules. Which files stay: by [the seven rules in B1a](B1a-section-table-and-readers.md#the-rules-for-which-files-stay), whose model gains the case of several segments first.

## Tests named in the plan

VT-SEG-03: a kill at each step with readers beside it, over 16 segments: the old set or the new, answers the same before and after. **0 mixed states.** Tool: TB-09.

## What must be designed before this is cut in detail

- The retention model with several segments: how many files can one kept generation hold on to?
- Free space: a merge needs room for the new piece beside the old ones.
- A host that never calls it.
- One writer: a long merge delays a new note. For how long is that bearable?

## Least sure of

The first values (8 segments, a fifth marked, a factor of ten). None was measured.
