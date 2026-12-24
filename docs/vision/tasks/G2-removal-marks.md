# G2. Removal marks, and counts that stay true

- **Step:** G2 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for G1
- **Depends on:** G1
- **Needs from the maintainer:** nothing beyond G1's
- **Size:** L: part of about 3,000 lines for G1 to G4 (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** section kind 17; the natives, the package number
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

A changed file is written into a new segment, and its old text must vanish from the old one without rewriting it: by a mark. But its words still stand in the old counts, and wrong counts give other scores. Here every mark carries corrections, so that an index changed a thousand times answers like a fresh one, to the last bit.

## What

By [counting right](../design/small-writes.md#counting-right): kind 17, a bit a passage and for each word of a removed passage how many went; the writer that adds a segment. The old passage's words are found by analysing its stored text again.

## Tests named in the plan

VT-SEG-02: 1,000 random changes, compared with a fresh index after each hundred; **0 differences at ten points**. Tool: TB-17, its first part.

## What must be designed before this is cut in detail

- A root that does not keep its text (`retain_source: false`): from what are a removed passage's words found?
- What a mark does to titles, verb forms, near words and first dates.
- How fast corrections grow when one large file is replaced often ([VQ-212](../open-questions.md)).
- Erasing for good: marked text still lies on the disk. When is it gone, and what is a person told?

## Least sure of

That corrections stay exact. One drift by one shows only in the last bits of a score.
