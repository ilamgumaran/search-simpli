# D2. Filters and orders

- **Step:** D2 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for A3 and D1
- **Depends on:** A3, D1
- **Tools first:** T-01, T-05, T-13
- **Needs from the maintainer:** nothing new, if VQ-113 is answered for D1
- **Size:** M: about 600 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** fields of the request (filters, orders), contracts, the package number. Each is the maintainer's. No format
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Before this task can start

If D1 let a field have several values, three rules must be written first, with vectors: when a filter is true, by which value it sorts, what "missing" means ([VQ-113](../open-questions.md)). If D1 has one value a name, nothing is open.

## Why

"Under 100, in stock, cheapest first." D1 has stored the values; now a question can use them. And files gain from it too: sorting notes by date works through the same code, with the dates the index already keeps.

## What

By [the plan](../design/commerce.md#in-the-plan), [the walk](../design/commerce.md#the-walk) and [sorting](../design/commerce.md#sorting-beside-relevance); rules SPEC-PLAN-14 to SPEC-PLAN-16, SPEC-PLAN-22, SPEC-PLAN-25, SPEC-SCORE-10, SPEC-MERGE-02.

**Part 1. The loop, alone, then stop.** A benchmark of `leaf.run` with three clauses over 100,000 matches (VQ-209), and of a file index with the new code in and unused. The second must cost nothing: S6-T27 lost 6 % to a field nobody used.

1. `Filter`, `Clause`, `OrderKey` in `plan.zig`; the nine operations of a message become four at the door, as [the design](../design/commerce.md#in-the-plan) maps them; `starts_with` (SPEC-PLAN-25) is a range of neighbouring words. Limits: 32 filters of 256 values, 8 order entries.
2. The look at values in the walk of `leaf.zig`, after rights and before the top. An index without values takes a loop without it: one test before the loop, none in it.
3. Order entries first, then score, then key; a missing value last in both directions; an order by a `tag` or a `yes_no` is refused. By relevance with `score_step`, the quotient rounded to `f32` first.
4. For files: `0xFF01` time of change, `0xFF02` first date, from the profile section.
5. A question without words walks all records, score 0.
6. A field the index lacks, or an operation its kind does not know: refused by name.
7. The same in the Python reference.

## Not in this task

Counts (D3), caps (D5), the share that makes a step (D6). Lists of records for each value.

## Acceptance

1. VT-VALUE-04: 10,000 random catalogues, up to 32 filters, ties, missing values: the list equals the plain walk's, **0 of 10,000** differ.
2. VT-VALUE-05: the `plan` and `tree` vectors with filters, orders and steps, all equal in engine and reference.
3. VT-TIME-03 and VT-TIME-02: an index of files, no cell of the five-run rule fails, every answer byte-equal.
4. No result that breaks a filter in any of VT-QUAL-10's questions, run again with a filter on the product's class.
5. The time a clause and a match cost (VQ-209) is in the Report. No bar.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-VALUE-04 | property | 10,000 random catalogues to 200 items |
| VT-VALUE-05 | vectors | D-VEC |
| VT-TIME-03 | time | D-TIMING, five-run rule |

**Tools needed first:** TB-01 ([T-01](T-01-vector-runner.md)), TB-05 ([T-05](T-05-digest-of-bits.md)), TB-13 ([T-13](T-13-catalogues-and-plain-walk.md)).

## Stop and ask

- A file index slower by the rule.
- The plain walk and the engine agree and a vector does not: then the text was read wrongly twice.

## For the tester

- **Your own maker of small catalogues,** not T-13's, so that one fault is not in both. One afternoon.
- **Filters that contradict each other; the same filter twice; `not_in` on a missing value; a range with its ends swapped; an empty list of values.**
- **One number in two spellings:** 1 and 1.0, 0 and −0.0, in the catalogue and in the filter: one value.
- **Orders:** a `direction` on the score, and a `step` where none belongs (refused); an empty page (it has no cursor); all values equal; all missing; eight entries; an order by a field that is filtered to one value.
- **Rights with filters:** what may a caller learn from "refused: field unknown" about an index he sees only half?
- **Dates of files** that lie in the future or are missing: C1's `unknown_time` says one thing, the order "last" another. Do they fit?
- **Planted faults:** missing first when the order falls; a clause tested before rights (and counted); the tag of another spelling.
- **The first question with a filter on a new handle:** the check of the field's part happens then. How long at 100,000 items?

## On a phone

Nothing beyond the library's size.

## Risks

- **Most likely to go wrong:** files get slower by a few per cent through a test in the loop.
- Can cause F-94 and F-66. Helps against F-81.

## Least sure of

Whether a plan that looks every match's values up is fast enough at a million items. The numbers behind it are guesses.
