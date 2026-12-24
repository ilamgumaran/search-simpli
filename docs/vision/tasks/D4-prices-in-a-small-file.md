# D4. A price change writes a small file

- **Step:** D4 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for B2, D1, VD-56
- **Depends on:** B2, D1
- **Tools first:** T-09, T-13
- **Needs from the maintainer:** [VD-56](../decisions.md). Written on the recommendation: prices and stock are a small file written anew with each change. *If numbers are to be changed in place:* new locking, new crash cases and a new design; this file falls
- **Size:** S: about 250 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** section kind 11 is written, a sequence number in the answer, contracts, the package number. Each is the maintainer's
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Prices change many times a day, descriptions seldom. Today any change writes everything. With B2 the text may stay; here prices and stock get a file of their own, so that new prices for 100,000 items write under 2 MB, and a customer never sees half of them old and half new.

## What

By [side values](../design/commerce.md#on-disk-hybval01-kinds-10-and-11-of-the-store).

1. **What such a change writes, before a line is changed, then stop.** The side file (0.4 MB by arithmetic), `MANIFEST`, and the *state section*, which holds each record and may be the largest of the three. The bar does not count it. Report it all the same: a host pays for it.
2. Values declared `side: true` go into kind 11, by D1's writer. Which files the next generation keeps: by B2's writer and [the nine rules in B1a](B1a-section-table-and-readers.md#the-rules-for-which-files-stay). A fresh build keeps none.
3. A change of side values only does not build text, words or titles.
4. The sequence number (SPEC-DATA-12) and the prices' own time, if the host sent one, stand in the answer.

## Not in this task

Writing in place. A price for each seller. A change of `keep_generations`' meaning.

## Acceptance

1. VT-VALUE-07: 100,000 prices of D-CAT 100,000 changed: **under 2 MB** written, the state not counted, in all five runs; and the state's bytes beside it.
2. The same test: eight readers ask during it, 10,000 answers: each has all old prices or all new ones. **0 mixed.** A kill at each step: the old state or the new.
3. VT-VALUE-01 again, with side values among the random changes.
4. An answer names the sequence number it read. The document's hash, group and place under a cap do not move with a price.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-VALUE-07 | crash | D-CAT 100,000 |

**Tools needed first:** TB-09 ([T-09](T-09-faults-for-kept-files.md)), TB-13 ([T-13](T-13-catalogues-and-plain-walk.md)).

## Stop and ask

- One mixed answer.
- The state makes the whole change larger than 10 MB at 100,000 items: then the step helps less than its title says, and the orchestrator must know before the rest is built.

## For the tester

- **Make "mixed" visible:** all prices change from an even to an odd number in one batch; every answer must be all even or all odd, across filter, order and counts, and not only in the numbers shown.
- **Price and text of one record in one batch;** a price for a record that does not exist; a price removed; a side field without any value.
- **Thirty price changes** with `keep_generations` 1 and 3 and a reader on the oldest: which files stay?
- **A damaged side file kept for ten generations.** Is it named, and does a fresh build mend it?
- **Planted faults:** the side file of the generation before beside the new text; the sequence number not raised.
- **A price every second for an hour:** disk, open files, time.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** the state section makes a "small" change large.
- Can cause F-87 and F-86. It is the reason B2 exists for shops.

## Least sure of

How often a shop's prices change. Once a minute this is enough; once a second it is not.
