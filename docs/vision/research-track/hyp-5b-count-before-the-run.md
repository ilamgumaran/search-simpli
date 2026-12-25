# A count before HYP-5b is run

**Status: Proposed. Registered before its run; nothing here has been run.** Added 24 December 2026, S8-T28 ([the task](../../tasks/S8-T28.md)), after [a seventh comment on pull request 36](../reviews/2026-12-24-three-follow-ups-answered.md). It stands beside [HYP-5b](hyp-5b-where-the-warning-is-rare.md), uses none of its seeds and moves none of its marks. **Its result is not HYP-5b's result.** It can only say whether that run's 200 to 900 hours are worth asking for.

**Whose a figure is:** *(count)* was printed by [S8-T24](../../tasks/S8-T24.md) or its test, on one real, public collection. *(arithmetic)* is worked out here from such figures. *(proposal)* is the author's choice.

## The question

S8-T24 counted how many parts a card rules out **for the warning**. A question must also find a passage, and a part ruled out for one may still be asked for the other. So: how many parts does the *whole* question ask, each way?

> **On a real collection cut into parts of one owner each, the proved stop with HYP-5b's own cards asks at least 25 % fewer parts than the plain way, and two ordinary questions by hand do not do nearly as well.**

A run can refute that. If it does, HYP-5b's run is put off, by the table [below](#what-the-result-does-to-hyp-5bs-run).

## What is known without it

- **HYP-5b does not use the card that S8-T24 praised.** Its cards are the ordinary ones: they know each word, and whether the part holds the warning at all. The "79 to 96 %" is of a second dictionary, of the warned files alone, which HYP-5b leaves out by its own words.
- **In large parts HYP-5b's cards can save next to nothing.** At 100 parts every part holds a closed post, and at 1,000 all but 4 do; for the low score, all but 2 *(count)*. So at 1,000 parts these cards, even as exact dictionaries, spare a question at most 4 asks. Over all pairs they strike out 0.2 to 0.4 % of the parts that the plain way would consider *(arithmetic)*.
- **In parts of one owner they strike out 44 to 59 %** *(arithmetic, 10,000 parts, both warnings, all bands)*. There the mean number of warned files in a part is 1.038 and 0.985 *(count)*, which is HYP-5b's line of 1. **Only there is the question open:** what finding the passage adds, whether fewer parts than 10,000 leave anything to save, and whether two questions by hand do as well.
- **On invented worlds the whole plan has been counted already** ([section 11](../reviews/2026-12-24-purpose-bounded-evidence-search-answered.md#11-a-fifth-comment)). More invented work would tell nothing new, and neither would HYP-5b's first cells, which are invented too. What they cannot have is a real skew: at 10,000 parts 5,783 hold no closed post, and 1,325 hold three or more *(count)*.

## What is counted

**The collection, the words, a file, a passage:** those of S8-T24: D-ROUTE ([data](../test-plan/data.md)), by H0's cut, without the held-out posts, with blocks numbered as its test says (only blocks with a word, from 0). A part answers with HYP-5's outcome: `none`, `found` or `warned`.

**The pairs of words** are drawn anew, by S8-T24's rule with `s8t28` in place of `s8t24` in every digest: 1,000 in each of four bands and two kinds. *Together* means from one passage, so the outcome is never `none`. The old pairs are counted once more as a check on the program, and nothing new is printed of them.

**Every value is kept:**

| Setting | Values | Number |
| --- | --- | ---: |
| Cut and number of parts | **One owner a part:** 4, 16, 64, 100, 1,000, 10,000. **The whole collection dealt out:** 4, 16, 64, 100, 1,000 | 11 |
| Warning | Closed; low score; closed, or an answer to a closed question (the choice that moved S8-T24's table most) | 3 |
| Kind of pair, and band | Together, apart; B1 to B4 | 8 |
| Cards | HYP-5b's three: exact dictionary; filter of 9.6 bits a word; the same with one part in eight without a card | 3 |
| Parts away | None; 1 in 10 | 2 |

**1,584 cells** *(arithmetic)*, 1,000 pairs in each.

- *Dealt out:* owner number modulo the parts, as in S8-T24.
- *One owner a part, fewer than 10,000:* the world is the *N* neighbouring owners among whom the pair's first passage stands. If that owner has number *o*, they begin at *N* × (*o* ÷ *N*, rounded down), or at 10,000 − *N* if that is lower.
- *The filter* is H0's own. In the ordinary card the warning is one word more. A part without a card has none of either kind.
- *Which part has no card, which is away:* `digest("s8t28:card:" + owner)` and `digest("s8t28:away:" + owner)`, read as fractions, lie under 1/8 and under 1/10; for a dealt part its number stands in place of the owner's.
- *An answer whose question is held out* counts as not warned, as in S8-T24's test, since that question is not looked at.

**The ways compared.** All go through the parts in one order, `digest("s8t28:order:" + pair + ":" + part)`. All parts cost the same: this is a count of asks. HYP-5b's prices differ up to ten times and have nothing to do with what a part holds, so they would touch all ways alike *(reasoning)*.

| Way | What it asks |
| --- | --- |
| **Plain** | Every part whose card allows both words, until a `warned`. HYP-5b's rival |
| **Proved, ordinary cards** | First the parts that could be `warned`, until one is. If none is, and nothing is found yet, the other parts that allow both words, until a `found`. HYP-5b's candidate |
| **By hand, ordinary cards** | The words with the warning, asked where the card allows all; if there is no hit, the words alone from the start of the order, until a hit. A part asked twice counts twice |
| **Proved, and by hand, with the dictionary of the warned files** | The same two, where "could be `warned`" is read from that second dictionary. The comment's "filtered" ways |
| **Floor** | HYP-5's formula, for both sets of cards |

Each is run one at a time and four at a time.

**Printed for each cell:** parts asked; different parts asked; parts asked twice; rounds; how often the outcome is proved (with a part away it may not be); how many pairs end `none`, `found` and `warned`; the bytes of the cards by filters; and, before any of these, the mean number of passages with both words in the world and the mean number of warned files in a part (HYP-5b's *E* and *m*). Never a word, a text, a name or an id.

**Every proved outcome is compared** with the truth from all parts, and every witness must hold both words in one passage, and be a warned file if the outcome says so.

## What the result does to HYP-5b's run

All marks are *(proposal)*. The two numbers are HYP-5b's own, 25 % and 10 %.

**Where it is read:** one owner a part, no part away, one at a time, pairs drawn *together* (HYP-5b claims nothing where no passage is to be expected), the warnings *closed* and *low* (HYP-5b's *m* near 1; with the answers too it is 4.6). For each number of parts that is 2 warnings × 4 bands × 3 cards = 24 cells.

- A cell **saves enough** if the proved stop with ordinary cards asks at least 25 % fewer parts than plain, summed over its 1,000 pairs.
- In a cell **by hand is as good** if the two questions with the same cards ask at most 10 % more than the proved stop.
- A number of parts **speaks for the run** if at least 12 of its 24 cells save enough, and by hand is as good in fewer than three of four of those that do.

| Result | HYP-5b's run |
| --- | --- |
| No number of parts speaks for it | **Put off.** There is nothing in the whole plan to win on this collection, or a host has it already |
| Only 100, 1,000 or 10,000 speak for it | **Put off as it is registered:** its grid ends at 64 parts. What would then be worth asking is another registration, with more parts |
| At least one of 4, 16 and 64 speaks for it | **Not put off by this count.** That is no more than it says: the hours remain the maintainer's to grant |
| A fault: a proved outcome that is wrong; the old pairs not giving S8-T24's counts; a held-out post opened | Nothing is read. The program is mended, and it is run again |

"Put off" is a proposal to the maintainer and no verdict: HYP-5b stays registered and not run. **The mark is lenient towards the run on purpose** (HYP-5b itself asks for three of four cells). A cheap count should stop a dear run only where little speaks for it.

**Read beside it, without a mark:** all other cells; the same table for pairs *apart*; and the ways with the second dictionary. Those belong to [VQ-354](../open-questions.md) and say nothing on HYP-5b. The figures are printed for the first and the second 500 pairs too, so that a result that hangs on the draw is seen.

**The author expects** 10,000 parts to save enough, 4 parts not to, and the result to hang on the two questions by hand. For common words those should do as well in many parts, since almost every such pair meets a warned file there. For rare words they may not: the few parts that hold a passage must be looked for twice.

## What was seen before this was written

All tables of S8-T24 and of its test; section 11's counts on invented worlds; HYP-5's runs. So that ordinary cards strike out about half at 10,000 parts was known, and the first half of the mark is nearly foreseen *there*. Nobody has counted: any whole plan on this collection; any cut of one owner a part below 10,000; two questions by hand on it.

## What it needs

- **A program** under `scripts/research/`, with a test, by a hand that did not write this page. It can take the cut, the words, the blocks and the draw from [warned_dictionary.py](../../../scripts/research/warned_dictionary.py). **That program does not hold enough:** it keeps passages of warned files only. So the collection is read a second time, once the pairs are known, for every passage with both words; and the parent's number is read for answers.
- **Data and licence:** the dump that is on the machine already (CC BY-SA). Nothing is downloaded. Counts only leave the program.
- **Time:** the cut once and the reading twice took 48 + 2 × 124 = 296 s there *(arithmetic from its times on a Mac)*. The counting is not timed. At 100, 1,000 and 10,000 dealt parts S8-T24's pairs had 19,970,456 candidate parts together *(arithmetic)*; five ways, two widths, three warnings, three cards and two states of "away" go through them at most 180 times, some 3.6 billion steps if nothing is shared. So it is minutes to a few hours, not hundreds. **The program is timed first with nothing printed but seconds. Over twelve hours: stop and ask. No cell is left out.**
- **The maintainer's before it starts:** nothing by [the track's rules](README.md#how-a-hypothesis-is-registered), as for S8-T24: no download, no held-out text, no paid call.

## Weakest point

It is one collection of public questions and answers, and "closed" is not "withdrawn". The worlds are built around a passage that exists, and nobody there asked for a warning. So it can show that there is nothing to win. **It cannot show that anyone needs it** ([VQ-365](../open-questions.md)).
