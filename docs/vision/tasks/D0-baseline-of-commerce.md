# D0. The baseline of commerce

- **Step:** D0 of the [order of work](../design/order.md)
- **State:** Filed as [S9-T17](../../tasks/S9-T17.md), 25 Dec 2026; the number is in [the baseline of commerce](../../commerce-baseline.md)
- **Ready:** yes
- **Depends on:** nothing
- **Tools first:** T-13, its first half (the maker of D-CAT)
- **Needs from the maintainer:** nothing. The person who runs it fetches the public judged set by hand; no agent downloads it
- **Size:** S: about 100 lines of scripts, beside T-13's (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. Scripts, their tests, one document of numbers
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Everything that follows for shops is judged by "better than today". Today's number does not exist: the one trial used 47 of the 480 judged questions over 10,000 chosen products and gave nDCG@10 0.6866 with one short passage a product ([benchmark](../../relevance-benchmark.md)). This task writes down the number for all 480 and how much it swings by chance, and it makes a catalogue to measure time on, since the project has none.

## What

**Part 1. Two ways of putting products in, then stop.** The trial's: one bounded passage a product (0.6866), and its earlier form with several passages a product (0.5562). Which of the two is "today's engine" for D1 to beat? Propose one, with the reason, **before** seeing all 480. The orchestrator rules.

1. `scripts/prepare_wands_smoke.py` for all 480 questions and all 42,994 products, from files the person has fetched; their digests in the document.
2. Index through `searchd import-json`, questions through `searchd`, nDCG@10 with `src/search_platform/evaluation.py`.
3. The spread: 10,000 resamplings of the questions, seed fixed. The rows of the set are kept outside the repository; ids and one number a question may be tracked if its licence (MIT) is named.
4. D-CAT from T-13 at 10,000, 100,000 and a million, with digests.

## Not in this task

Any change to raise the number. Titles, values, filters.

## Acceptance

1. VT-QUAL-09: nDCG@10 on 480 of 480 questions with its 95 % bootstrap interval, the engine's version, the commands. **No bar: it is the bar of D1.**
2. The tester gets the same number to the last digit from the commands alone.
3. The questions that fall to 0, counted, with the reason where it can be seen (a word nobody holds, no judged product).
4. VT-DATA-01: equal digests of D-CAT 10,000 on two runs and two machines.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-QUAL-09 | quality | D-WANDS, 480 |
| VT-DATA-01 | unit | D-CAT 10,000 |

**Tools needed first:** TB-13 ([T-13](T-13-catalogues-and-plain-walk.md)), its maker.

## Stop and ask

- The files fetched have other digests or counts than the repository's notes.
- The trial, run again as it was (10,000 products, 47 questions), no longer gives 0.6866: find out why before going on. Over all 42,994 products another number is to be expected.

## For the tester

- **Compute nDCG once with ten lines of your own:** gains for the three grades, ideal order from *all* judged products and not from those found, products without a judgement as 0.
- **How many results in the first ten have no judgement at all?** That share limits what any later gain can mean.
- **Ties** at place ten: broken by the product's key, or by chance?
- **Look at twenty questions by eye.** Is the index the one you think it is?
- **Planted fault:** the judgements shifted by one line; the number must fall far.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** two preparations are tried, the better one is kept, and D1's bar has been chosen by looking.
- Guards against F-69.

## Least sure of

Whether a furniture shop from abroad says anything about the first real shop.
