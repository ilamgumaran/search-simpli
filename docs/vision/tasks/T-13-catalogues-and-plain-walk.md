# T-13. Catalogues, and a plain walk over them

- **Tool:** TB-13 of the [tools to build](../test-plan/to-build.md)
- **State:** Filed as [S9-T6](../../tasks/S9-T6.md) (24 Dec 2026), its two makers; built, tested and merged on 24 Dec 2026 as `scripts/gen_catalogue.py`. The walk is built, tested and merged on 24 Dec 2026 as `scripts/plain_walk.py` ([S9-T7](../../tasks/S9-T7.md)), for plans without words; its test listed fifteen places where the specification's words do not say what its schemas and vectors hold. Proposed, not approved
- **Ready:** yes for the maker of D-CAT; the walk follows the specification's rules and is due before D2
- **Depends on:** nothing
- **Waits for it:** D0 (its second half), D1, D2, then D3, D4, D5
- **Needs from the maintainer:** nothing for the maker. For the walk: whether a field may have several values (VQ-113), which D1 asks
- **Size:** M: about 500 lines of Python (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. Scripts and their tests
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Filters, sorting and counts are easy to get nearly right. The way to know is to do the same thing a second time in the dullest manner: read all items, throw out, sort, count, and compare. That second program must be written by someone who does not look at the engine, or both share one mistake. And there is no shop's catalogue in the project, so one has to be made.

## What

1. `scripts/gen_catalogue.py` (D-CAT): colour, size, brand, price, stock, date; groups of 1 to 40 variants; missing values; a few brands with very many items and many with few. 10,000, 100,000 and a million items, from a seed. Invented names.
2. A maker of random *small* catalogues, to 200 items, that goes for the edges: ties, values missing in half the items, one value for all, groups of one.
3. The plain walk: filter, order, facets, one cap, page. Written from parts [4](../spec/04-plan.md), [5](../spec/05-scoring.md) and [7](../spec/07-merging.md) of the specification only. Where the model of `tests/test_vision_spec_vectors.py` does the same, it is not copied.

## Not in this task

Any Zig. Several values of one field, until VQ-113 is answered: left out, and named in the program's first lines.

## Acceptance

1. VT-DATA-01: D-CAT at 10,000, equal digests on two runs and two machines.
2. The walk agrees with the specification's model on 10,000 small catalogues; each difference is looked at, and may be a fault of the text.
3. The planted fault is caught: a missing value sorted first.
4. The spread of the million items (items a brand, prices, group sizes) stands in the Report, with the words "a guess until a shop shows one".

## Tests to write

VT-DATA-01 (unit; D-CAT 10,000). It is the tool behind VT-VALUE-04, VT-VALUE-06, VT-VALUE-08 and VT-TIME-04.

**Tools needed first:** none.

## Stop and ask

- The specification can be read in two ways. Write both down; the text is mended by its own task.

## For the tester

- Write a second small walk for one hour, for filters and order only, without reading the first.
- Prices as decimals with a scale: the ends of 2^53 − 1, below zero, equal after scaling.
- Tags in Tamil; tags that differ only in case; an empty tag.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** the walk is written by the same hand and model as the specification's model, and repeats its reading.
- Helps against F-05, F-81 and F-94.

## Least sure of

Whether a made catalogue tells anything about time. Real shops are skewed in ways nobody here has seen.
