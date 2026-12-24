# H0. Whom not to ask, measured on paper

- **Step:** H0 of the [order of work](../design/order.md)
- **State:** Filed as [S9-T3](../../tasks/S9-T3.md) (24 Dec 2026); counted, tested and merged the same day ([the figures](../h0-route-on-paper.md)). Proposed, not approved
- **Ready:** yes. **No collection for it is chosen, and that is its first part**
- **Depends on:** nothing
- **Needs from the maintainer:** a word on the collection, if it is somebody's own
- **Size:** M: about 400 lines of Python (TB-16), a guess, and some days of reading
- **Who:** builder Sonnet 5.6; one tester Opus 5.6, who runs it on a second collection; the orchestrator reviews and merges
- **What moves:** nothing. No product code; scripts and one document of numbers
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

A network of thousands is only worth building if a question need not go to everybody. A short card of each part could rule many out, but only for questions with a required word; for plain language no card can. How much is saved can be counted today, on one machine, without a network. **It is the cheapest work that can stop the dearest.**

## What

1. **The collection, D-ROUTE, then stop.** Texts by many owners, public and allowed to be kept, with real questions. Propose two with their licences; [the data table](../test-plan/data.md) has no choice yet.
2. Cut by owner into 100, 1,000 and 10,000 parts. Cards by the design's form: how many parts are left, median and 90th percentile, for questions with a required word; how much is found when only the likeliest 1, 5 and 20 % are asked, for others. With a bootstrap spread.
3. A trial on paper with the host app's own code ([VQ-215](../open-questions.md)): who wakes, who carries, who proves who is speaking. A list, answered line by line.

It meets no other task's files and can run beside anything.

## Tests named in the plan

VT-NET-01 (numbers with spread; **a warning line and no bar:** more than half the parts left at 1,000 for questions with a required word means that cards are not worth building), VT-NET-02 (the paper trial).

## What must be designed before this is cut in detail

- Nothing in the engine. Missing are the collection and a rule for what "required word" is in a real question that has no such mark.
- How "the likeliest" are ranked: the design has cards and no ranking of parts. Two simple rules, named beforehand, would do.

## Least sure of

Whether any public collection is cut by owners the way people's notes are.
