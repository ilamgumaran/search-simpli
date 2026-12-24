# D3. Facets: right counts beside each choice

- **Step:** D3 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for D2
- **Depends on:** D2
- **Tools first:** T-01, T-06, T-08, T-13
- **Needs from the maintainer:** nothing now. **If the library grows by a third** or a phone gets slower, values become a build option, and which package carries them is his
- **Size:** M: about 500 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges, and takes the phone figures
- **What moves:** fields of request and answer, contracts, the package number. Each is the maintainer's. No format
- **Phone:** yes, before release

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Before this task can start

If D1 let a field have several values: does a record with sizes 41 and 42 count once under each? And what does a sum over the list then mean ([VQ-113](../open-questions.md))? If D1 has one value a name, nothing is open.

## Why

"Blue (112), red (48)": a customer trusts such numbers and is annoyed when a click shows another. Counts must see every match and not the best hundred, and the list of colours must stay whole after the first tick. That is one more job for the walk that is already looking at each record.

## What

By [the walk](../design/commerce.md#the-walk) and SPEC-PLAN-23, SPEC-PLAN-24, SPEC-MERGE-15.

**Part 1. The time, then stop.** The walk with three clauses and five facets at 100,000 items, without the answer's JSON. The bar below is a target of the roadmap that nobody has tried.

1. *New* `core/facets.zig`: a `u32` a word of the field; above 65,536 words a table by hash; ranges in an array of their own.
2. The two marks: `counts` (under every filter, the default) and `left_out` (a facet ignores the filters on its own field), in **one** walk: a record whose failing clauses all lie on one field counts there and nowhere else. It goes by field, not by the number of failed clauses.
3. The first `most` by count, ties by word; `others_at_most`; ranges all listed; `adds_up` as the plan says.
4. The answer's part in `ops/`, contracts, Dart.
5. The same in the reference.

## Not in this task

Counts of groups (D5). Joining counts of several indexes (E1 has the join; this gives the least and the most each value can have).

## Acceptance

1. VT-VALUE-06: 10,000 random catalogues, both marks, two filters on one field, ranges, a list far shorter than the matches: every count equal to the plain count's; and the facet vectors.
2. VT-TIME-04: 200 questions with 3 filters and 5 facets on D-CAT 100,000, warm: the 95th percentile **under 50 ms** in the worst of five runs. At a million items: reported, no bar.
3. The library under **1.33 times** that of C3 (or of the newest release before D1, if C3 is not built: say which).
4. VT-PHONE-04: an index of files with this library, other figures as before.
5. Answers of questions without facets byte-equal to D2's, no cell of the five-run rule fails.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-VALUE-06 | property | 10,000 random catalogues; D-VEC |
| VT-TIME-04 | time | D-CAT 100,000 and a million |
| VT-PHONE-04 | device | D-PHONE |

**Tools needed first:** TB-01 ([T-01](T-01-vector-runner.md)), TB-06 ([T-06](T-06-phone-measures.md)), TB-08 ([T-08](T-08-phone-shaped-index.md)), TB-13 ([T-13](T-13-catalogues-and-plain-walk.md)).

## Stop and ask

- 50 ms missed, or the library a third larger: then it becomes a build option, and that is a ruling.
- A count that needs a second walk.

## For the tester

- **k of 1** with thousands of matches; a facet over a field nobody has; a facet over a field where everyone has the same; 16 facets of 1,000 values.
- **Both marks at once** on two facets, with two filters on one of the fields and one on the other. Work one such case out by hand on paper.
- **Rights:** a hidden record in no count, and no word of a hidden record in the list, not even with 0.
- **1 and 1.0** in two records: one row with 2.
- **65,535, 65,536 and 65,537 words** in a field: the change from array to table.
- **Planted faults:** counts from the best k; the clause tested by number and not by field; `others_at_most` one too small.
- **Time by skew:** a question that matches everything; a field with a million different words. The mean of 200 friendly questions hides both.

## On a phone

VT-PHONE-04: the four figures and the library's size, on an index of files, beside the package before.

## Risks

- **Most likely to go wrong:** the library's size. Everybody's phone carries what only shops use.
- Can cause F-93 and F-73. Helps against F-81.

## Least sure of

The 50 ms. All speeds of this part are guesses, and the design says so itself.
