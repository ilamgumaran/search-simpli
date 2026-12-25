# A count before HYP-5b is run

**Status: Proposed. Registered before its run, and run once on 24 December 2026.** [It gave the row](#as-run) "At least one of 4, 16 and 64 speaks for it": HYP-5b's run is **not put off by this count,** and that is no more than it says. Added 24 December 2026, S8-T28 ([the task](../../tasks/S8-T28.md)), after [a seventh comment on pull request 36](../reviews/2026-12-24-three-follow-ups-answered.md). It stands beside [HYP-5b](hyp-5b-where-the-warning-is-rare.md), uses none of its seeds and moves none of its marks. **Its result is not HYP-5b's result.** It can only say whether that run's 200 to 900 hours are worth asking for.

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

---

*Everything above is the registration, as it stood when the run was made; only the status line was changed. Everything below was added on 24 December 2026, after the run, by Claude Opus 5.6. No mark, setting or reading above was changed.*

## As run

**The row: "At least one of 4, 16 and 64 speaks for it." HYP-5b's run is not put off by this count.** Of the three, 64 speaks for it; 4 and 16 do not. The hours remain the maintainer's to grant.

Run once, on 24 December 2026, by the orchestrator ([S8-T30](../../tasks/S8-T30.md), ruling 14). Nothing was run again.

- **The program:** `scripts/research/whole_plan_count.py` as of commit `94a1eb9d`. The SHA-256 digests of the four files it is made of stand in that ruling.
- **The output,** kept outside the repository, counts only: `result.json`, SHA-256 `e77d08891e5a9826be9af7dd72c8ae7b003bc7972ea945f8ad7d4139b471bc7d`, and `table.md`, `1c31a02b299d808e57eb451e1bfa749bef45267a25564d213ffcba4ca8e796d5`.
- **Time,** one process on a Mac: the cut 43 s, first reading 112 s, draw 1 s, second reading 103 s, cards 189 s, counting 109 s; together 557 s. The memory was not noted.
- **The collection:** 566,112 texts of 10,000 owners, 2,434,775 passages, 601,192 different words; 5,000 held-out questions stayed out. These equal S8-T24's. All 1,584 cells are there, with 1,000 pairs in each.
- **No fault ended it.** No proved outcome differed from the truth from all parts, and every witness was good.
- **What was held before it:** S8-T24's old pairs, by the builder and again by the tester: 240 figures, 0 differ. A second count by another hand, on invented collections: 62,402,400 figures, 0 differ.

### The marks

One owner a part, none away, one at a time, pairs *together*, `closed` and `low`: 24 cells for each number of parts. In the columns for the halves stand the saving cells, those among them where by hand is as good, and whether the number speaks.

| Parts | All 1,000 pairs: saving cells | By hand as good among them | Speaks | First 500 | Second 500 |
| ---: | ---: | ---: | --- | --- | --- |
| 4 | 6 of 24 | 0 | no | 6; 0; no | 6; 0; no |
| 16 | 10 of 24 | 0 | no | 10; 0; no | 10; 0; no |
| 64 | 14 of 24 | 0 | **yes** | 14; 0; yes | 13; 0; yes |
| 100 | 15 of 24 | 0 | **yes** | 15; 0; yes | 15; 0; yes |
| 1,000 | 18 of 24 | 6 | **yes** | 18; 6; yes | 18; 6; yes |
| 10,000 | 19 of 24 | 11 | **yes** | 19; 11; yes | 18; 10; yes |

**The marks were worked three times:** by the program; by hand by the orchestrator, from the 144 cells; and by this section's author with a script of its own. All three agree, in every number of the table and in the row.

### What the check on faults does not cover

- The truth that every outcome was compared with comes from the same second reading as the outcomes. A passage lost there would be missed by both. Against such a loss speak the old pairs and the second count.
- Had a held-out post been opened, no alarm would have sounded unless it stood in the index. That none is opened rests on the code and its tests.

## Beyond the row

**Everything in this section was seen after the run. It decides nothing.** "Saves" is always the proved stop with ordinary cards against plain, in asks, unless a line says otherwise. The 24 cells are not 24 witnesses: the three cards and the two warnings share their pairs.

**1. Sixty-four parts pass the mark by two cells.** It has 14 where 12 are asked; 14 in the first half of the pairs and 13 in the second. The three weakest of the 14 save 25.7, 26.2 and 27.5 %. With a line at 28 % in place of 25 % there would be 11, and the row would be the second one, "put off as it is registered". The cell with 25.7 % falls under the line in the second half.

**2. By HYP-5b's own stricter line it would not have passed.** HYP-5b asks for three of four cells, which is 18 of 24. That is met at 1,000 parts (18) and 10,000 (19), and not at 4, 16, 64 or 100 (6, 10, 14, 15). HYP-5b asks for it for every single value as well. No number of parts here has that: the cards with one part in eight missing save enough in at most 3 of 8 cells. The mark of this page was set lenient on purpose, by its author, [before the run](#what-the-result-does-to-hyp-5bs-run); the orchestrator let it stand. These cells are not HYP-5b's cells, so this is no reading of HYP-5b.

**3. The saving sits with the common words.** Percent fewer asks than plain, over both warnings:

| Parts | Cards | B1 | B2 | B3 | B4 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 4 | every part has one | 0.2 to 1.1 | 2.1 to 3.4 | 12.9 to 15.0 | 36.7 to 40.3 |
|  | one in eight has none | 0.7 to 0.8 | 1.8 to 2.4 | 10.3 to 11.6 | 31.2 to 34.3 |
| 16 | every part has one | 0.6 to 4.6 | 9.6 to 14.2 | 30.1 to 34.6 | 48.4 to 53.7 |
|  | one in eight has none | 1.5 to 1.7 | 4.6 to 5.8 | 18.4 to 21.0 | 40.1 to 43.6 |
| 64 | every part has one | 2.3 to 13.9 | 22.9 to 30.6 | 41.4 to 48.8 | 50.1 to 56.4 |
|  | one in eight has none | 2.0 | 5.7 to 6.8 | 22.1 to 25.7 | 40.5 to 44.8 |
| 100 | every part has one | 2.7 to 17.3 | 26.8 to 35.5 | 43.0 to 50.4 | 50.0 to 56.7 |
|  | one in eight has none | 1.9 | 5.8 to 7.0 | 22.6 to 26.3 | 40.2 to 44.7 |
| 1,000 | every part has one | 22.6 to 39.7 | 41.6 to 52.0 | 46.4 to 57.5 | 49.1 to 57.7 |
|  | one in eight has none | 2.1 to 2.2 | 6.4 to 7.5 | 22.5 to 27.4 | 37.3 to 43.3 |
| 10,000 | every part has one | 39.5 to 50.9 | 44.7 to 57.9 | 46.2 to 59.0 | 48.5 to 58.0 |
|  | one in eight has none | 2.2 to 2.4 | 6.1 to 7.3 | 20.2 to 25.1 | 35.1 to 41.4 |

Cells that save enough:

| Parts | B1 | B2 | B3 | B4 | Exact | Filter | One in eight without | `closed` | `low` |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 0 of 6 | 0 of 6 | 0 of 6 | 6 of 6 | 2 of 8 | 2 of 8 | 2 of 8 | 3 of 12 | 3 of 12 |
| 16 | 0 of 6 | 0 of 6 | 4 of 6 | 6 of 6 | 4 of 8 | 4 of 8 | 2 of 8 | 5 of 12 | 5 of 12 |
| 64 | 0 of 6 | 3 of 6 | 5 of 6 | 6 of 6 | 5 of 8 | 6 of 8 | 3 of 8 | 8 of 12 | 6 of 12 |
| 100 | 0 of 6 | 4 of 6 | 5 of 6 | 6 of 6 | 6 of 8 | 6 of 8 | 3 of 8 | 8 of 12 | 7 of 12 |
| 1,000 | 3 of 6 | 4 of 6 | 5 of 6 | 6 of 6 | 7 of 8 | 8 of 8 | 3 of 8 | 10 of 12 | 8 of 12 |
| 10,000 | 4 of 6 | 4 of 6 | 5 of 6 | 6 of 6 | 8 of 8 | 8 of 8 | 3 of 8 | 10 of 12 | 9 of 12 |

- For the rarest words (B1) it is next to nothing up to 100 parts with exact cards. The world holds about two passages, and plain finds one of them with hardly an ask in vain. With filters it is up to 17.3 %, since false claims send plain to parts that hold nothing.
- **One part in eight without a card** takes much of the saving away. From 16 parts on, against filters that no part lacks, it is more than half in B1 and B2 and 39.3 to 57.0 % in B3. Such a part must be asked by every way. From 64 parts on most asks in B1 and B2 go there. In those bands 0.7 to 7.5 % is saved, at any number of parts.
- `closed` saves a little more than `low` in 69 of the 72 pairs of cells. The likely reason *(reasoning)*: fewer parts hold a closed post (4,217 of 10,000 against 4,675 in S8-T24's count).

**4. Two questions by hand are clearly dearer in small worlds, and as good in large ones only for words that are not rare.** Percent more asks than the proved stop, over both warnings and three cards:

| Parts | B1 | B2 | B3 | B4 | Within 10 %, of 24 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 40.7 to 56.7 | 40.0 to 56.3 | 43.6 to 55.8 | 44.7 to 51.4 | 0 |
| 16 | 40.7 to 54.7 | 41.8 to 55.5 | 45.9 to 54.7 | 27.6 to 30.8 | 0 |
| 64 | 41.3 to 56.0 | 46.4 to 56.9 | 36.3 to 43.2 | 13.7 to 16.8 | 0 |
| 100 | 41.1 to 56.6 | 46.1 to 54.8 | 32.8 to 39.5 | 10.8 to 13.5 | 0 |
| 1,000 | 45.3 to 58.0 | 30.1 to 39.4 | 11.1 to 14.7 | 2.1 to 2.4 | 6 |
| 10,000 | 35.2 to 45.4 | 14.2 to 18.1 | 2.7 to 3.1 | 0.2 to 0.3 | 12 |

- Up to 100 parts by hand is within 10 % in no cell at all. The nearest is 10.8 % (100 parts, B4).
- **Why:** about four or five of ten parts hold a warned file, so the first question goes to them, mostly in vain, and the second asks many of them again. At 64 parts by hand asks 52,540 more than the proved stop over the 24 cells, and 41,222 asks are of a part asked before.
- At 10,000 parts it is within 10 % in 11 of the 19 saving cells. Three of four would have been needed for the number not to speak.

**5. Even the floor leaves little room at 4 and 16 parts.** The floor is the fewest asks that could prove the outcome with these cards.

| Parts | Cells where the floor saves 25 % | Cells where the proved stop does | Proved stop above the floor, B1 to B3 | the same, B4 |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 6 | 6 | 0.0 to 4.6 % | 7.8 to 11.1 % |
| 16 | 11 | 10 | 0.2 to 13.2 % | 17.9 to 23.7 % |
| 64 | 16 | 14 | 0.4 to 16.8 % | 39.3 to 47.0 % |
| 100 | 16 | 15 | 0.5 to 18.7 % | 48.1 to 54.2 % |
| 1,000 | 20 | 18 | 1.5 to 40.8 % | 129.8 to 189.5 % |
| 10,000 | 21 | 19 | 3.9 to 144.8 % | 652.5 to 1,179.9 % |

- At 4 and 16 parts the floor itself has fewer than 12 saving cells. **No rule that proves its outcome from these cards could have made them speak.** At 64 and 100 it has 16, so the stricter 18 could not have been reached there either.
- The proved stop is near the floor for rare words and far from it for common ones in many parts. There the outcome is nearly always `warned`. The floor asks the one part that shows it; the rule must find it.

**6. Four at a time, less is saved in small worlds.** Counted in rounds:

| Parts | Rounds, all 24 cells: plain / proved / by hand | Saves 25 % in rounds | Saves 10 % | Asks of the proved stop, one at a time / four at a time |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 24,000 / 24,000 / 38,376 | 0 of 24 | 0 of 24 | 32,310 / 41,193 |
| 16 | 35,766 / 28,552 / 45,602 | 6 of 24 | 12 of 24 | 63,736 / 73,848 |
| 64 | 78,316 / 53,448 / 75,673 | 10 of 24 | 12 of 24 | 167,705 / 179,861 |
| 100 | 105,818 / 70,356 / 96,478 | 10 of 24 | 14 of 24 | 236,936 / 249,960 |
| 1,000 | 524,905 / 353,208 / 429,956 | 17 of 24 | 18 of 24 | 1,373,562 / 1,391,920 |
| 10,000 | 2,408,687 / 1,856,580 / 2,189,020 | 19 of 24 | 20 of 24 | 7,388,489 / 7,412,491 |

- Four parts are one round, so nothing can be saved, as HYP-5b says.
- Read in rounds, 64 parts would have 10 saving cells and would not speak. The page reads one at a time. HYP-5b's mark for four at a time is 10 % in three of four cells at 16 and at 64 parts; here it is 12 of 24 at each.

**7. With one part in ten away** many outcomes cannot be proved, by any way:

| Parts | Outcome proved, of 24,000: plain | proved stop | by hand | More asks than with none away: plain | proved stop | Saving cells, of 24 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 20,246 | 20,908 | 20,908 | 0.3 % | 1.5 % | 6 |
| 16 | 17,534 | 19,063 | 19,063 | 0.9 % | 2.3 % | 10 |
| 64 | 13,645 | 15,415 | 15,415 | 1.7 % | 2.6 % | 12 |
| 100 | 12,661 | 14,309 | 14,309 | 1.7 % | 2.4 % | 14 |
| 1,000 | 11,469 | 12,727 | 12,727 | 2.6 % | 2.4 % | 18 |
| 10,000 | 14,172 | 14,675 | 14,675 | 3.5 % | 3.0 % | 19 |

- The proved stop proves the outcome more often than plain, by 503 to 1,770 of 24,000. It needs no answer from a part that could only hold what is found already.
- By hand proves exactly as often as the proved stop, in every cell.
- The asks grow by 0.3 to 3.5 % in sum. Pairs that stay unproved are in these sums, so a saving here is not one at equal results.

**8. *E* and *m*.** HYP-5b's claim lives where *E* is 3 or more and *m* is under 1.

| Parts | *E*: B1 / B2 / B3 / B4 | *m*, `closed` | *m*, `low` | Saving cells where *E* is 3 or more | and *m* under 1 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 1.8 / 2.2 / 3.1 / 21.6 | 1.08 to 1.12 | 1.07 to 1.14 | 6 of 12 | no such cell |
| 16 | 1.9 / 2.3 / 3.9 / 61.9 | 1.04 to 1.06 | 1.00 to 1.02 | 10 of 12 | no such cell |
| 64 | 1.9 / 2.6 / 7.0 / 228.2 | 1.04 to 1.05 | 0.98 | 11 of 12 | 5 of 6 |
| 100 | 1.9 / 2.8 / 9.1 / 352.0 | 1.04 to 1.05 | 0.98 to 0.99 | 11 of 12 | 5 of 6 |
| 1,000 | 2.2 / 7.4 / 65.6 / 3,458.8 | 1.03 to 1.04 | 0.98 | 15 of 18 | 7 of 9 |
| 10,000 | 5.3 / 53.9 / 629.4 / 34,500.2 | 1.04 | 0.99 | 19 of 24 | 9 of 12 |

- *m* lies close to 1 everywhere, a little above for `closed`. So this collection stands on the edge of the claim and not inside it. At 4 and 16 parts no cell meets both conditions; at 64 only `low` in B3 and B4 does.
- Where a passage is to be expected (*E* of 3 or more), most cells save enough from 16 parts on. Where it is not, none or few do up to 100 parts (0, 0, 3 and 4 of 12). That is the direction of HYP-5b's sentence. But *E* goes with the band here, so the two cannot be told apart.
- HYP-5b takes *E* and *m* from its settings. Here they are counted, and every world was built around a passage. So the two may be laid side by side and not made equal.

**9. The other cells.**

| Parts | *Apart*: saving cells | by hand as good among them | Pairs with no passage, of 1,000: B1 / B2 / B3 / B4 | With the answers: saving cells of 12 | most saved in a cell | Dealt out: saving cells | most saved in a cell |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 5 of 24 | 0 | 952 / 923 / 829 / 356 | 0 | 10.1 % | 0 of 24 | 0.0 % |
| 16 | 6 of 24 | 0 | 952 / 903 / 726 / 181 | 0 | 12.4 % | 0 of 24 | 0.0 % |
| 64 | 10 of 24 | 0 | 950 / 830 / 542 / 57 | 0 | 12.5 % | 0 of 24 | 0.0 % |
| 100 | 10 of 24 | 0 | 943 / 781 / 488 / 31 | 0 | 12.6 % | 0 of 24 | 0.0 % |
| 1,000 | 14 of 24 | 6 | 876 / 504 / 184 / 0 | 0 | 11.9 % | 0 of 24 | 0.4 % |
| 10,000 | 16 of 24 | 10 | 686 / 216 / 32 / 0 | 0 | 12.9 % | the same cut |  |

- **Pairs *apart*** give the same picture, a little weaker. Only 1,000 and 10,000 parts would speak there. Many of these pairs have no passage in their world.
- **With the answers to closed questions warned too,** *m* is 4.6 to 5.4, and no cell saves enough.
- **The whole collection dealt out:** up to 100 parts the proved stop asks exactly what plain asks, in every cell, since every part holds a warned file. At 1,000 it saves at most 0.4 %. This is what the page [worked out beforehand](#what-is-known-without-it).
- **For whoever reads the dealt cells:** of 4 dealt parts none is without a card and none is away, by the registered digests. So those settings change nothing there.

**10. The dictionary of the warned files.** This belongs to [VQ-354](../open-questions.md) and says nothing on HYP-5b. Where every part has its cards (16 of the 24 cells):

| Parts | Proved stop with it, fewer asks than plain | Two questions with it, more than that stop | Two questions with it against the proved stop with ordinary cards: cells with fewer asks |
| ---: | ---: | ---: | ---: |
| 4 | 0.6 to 52.2 % | 0.0 to 7.6 % | 15 of 16 |
| 16 | 1.6 to 78.9 % | 0.0 to 9.7 % | 16 of 16 |
| 64 | 3.5 to 89.1 % | 0.0 to 10.7 % | 16 of 16 |
| 100 | 4.7 to 91.2 % | 0.0 to 12.7 % | 16 of 16 |
| 1,000 | 35.0 to 97.1 % | 0.3 to 9.5 % | 16 of 16 |
| 10,000 | 69.5 to 98.4 % | 0.1 to 6.8 % | 16 of 16 |

- Two ordinary questions with that dictionary ask fewer parts than the proved stop without it in 95 of these 96 cells. Where one part in eight has no card, they do so in 16 of 48.
- The dictionary takes 3.6 to 4.6 % of the bytes of the ordinary cards, by filters, on top of them.

### What the author of the page expected

| Expected | Came |
| --- | --- |
| 10,000 parts save enough | **Yes:** 19 of 24 |
| 4 parts do not | **Yes:** 6 of 24 |
| The result hangs on the two questions by hand | **No.** They changed no number's answer. The row hung on the first half of the mark: 14 cells at 64 parts where 12 are asked |
| For common words by hand does as well in many parts, since almost every such pair meets a warned file there | **Yes** at 1,000 and 10,000 parts: B4 within 2.4 and 0.3 %; 878 to 995 of 1,000 pairs end `warned`. **Not yet** at 100: 10.8 to 13.5 % |
| For rare words it may not | **Yes.** In B1 by hand asks 35.2 to 58.0 % more at every number of parts |

## What it means

- **By [the table above](#what-the-result-does-to-hyp-5bs-run), HYP-5b's run is not put off by this count. No more than that.** It stays registered and not run. Its 200 to 900 hours stay the maintainer's to grant ([VQ-373](../open-questions.md)).
- **What it tells about HYP-5b's grid of 4 to 64 parts:** on one real collection there is something to save there: at 4 parts for common words only (B4), at 16 for B3 as well, at 64 for part of B2 too. For rare words there is not. Two questions by hand did not do as well at any of the three. Where one part in eight has no card, much of the gain is lost at 16 and 64 parts, least for common words.
- **What it does not tell:** anything at prices that differ, with three or four words, with parts of more files, or with a warning rarer than here (about 1 file in 55). In 1,950 of the 2,538 cells of HYP-5b's claim it is 1 file in 1,000 or fewer. There fewer parts can hold the warning, so by hand should ask fewer of them twice *(reasoning)*. That by hand did worse here is therefore no forecast for HYP-5b.
- **[The weakest point](#weakest-point) stands.** The count did not show that there is nothing to win. It does not show that anyone needs it ([VQ-365](../open-questions.md)).
- Author, builder, tester and the writer of this result are models of one family.
