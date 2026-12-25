# HYP-5b. A stop that is proved, where the warning is rare

**Status: Proposed. A question for research, not a decision to build anything. Registered before its run; nothing here has been run.** Written 24 December 2026 for [S8-T26](../../tasks/S8-T26.md). It is the second registration of [HYP-5](hyp-5-a-stop-that-is-proved.md). The first stays readable as it is, with its marks and its run.

**Added 24 December 2026, S8-T28:** a small count on a real collection is registered beside this page, [a count before the run](hyp-5b-count-before-the-run.md). It says beforehand which result puts this run off. It changes no word, mark, grid or seed here, and its result is not this page's result. The count that this page calls "still owed" has since been made in part ([S8-T24](../../tasks/S8-T24.md)): it counted what cards rule out, not how many parts a whole question asks.

**Added 24 December 2026, S8-T30:** that count has been run once ([as run](hyp-5b-count-before-the-run.md#as-run)). Its row: at least one of 4, 16 and 64 parts speaks for this run (64 does), so it is **not put off by that count.** That is no result of this page: it stays registered and not run, and its hours are the maintainer's to grant.

**Whose a figure is:** *(seen)* was printed by an earlier run on invented data, by the hand named. *(timed)* is a duration on a Mac (Apple M5 Pro). *(arithmetic)* is worked out from the settings, and no world was drawn for it. *(proposal)* is the author's choice. *(reasoning)* is neither run nor counted.

## Why a second one

The first run said *refuted*. Its grid held the warning word in 1 file of 5 in 64 of its 66 dear cells, and that one value decided the verdict. The page's own table had two values. So HYP-5 is not decided.

The runs outside that grid suggested *where* the rule pays. This page turns that into a sentence that can be wrong, over a table with every value kept.

The goal, the outcomes (`none`, `found`, `warned`), the bounds, the order and the cost are HYP-5's, unchanged.

## The sentence a run can refute

> **Over many parts that are dear to ask, where a passage with all the words is to be expected and a part holds on average fewer than one file with the warning, the proved stop costs at least 25 % less than the plain way in turn, in at least three of four cells, whichever single value of any setting is looked at, and its outcome is never wrong.**

**Why it might be true:** there the plain way asks part after part for a warning that the cards already deny.
**Why it might be false:** all the figures seen have a warning that falls by chance. If the warning sits on the very files that are asked for, the plain way meets it soon and stops too. And with four parts there is little to save.

## The settings

**Every setting of [proved_stop.py](../../../scripts/research/proved_stop.py), and what the first grid did with it.** "Thinned" means that HYP-5's table had more values than most dear cells were given.

| Setting | HYP-5's table | The first grid, 66 dear cells | |
| --- | --- | --- | --- |
| **Warning word, in a file** | 1 in 5, 1 in 100 | 1 in 5 in 64 cells, 1 in 100 in 2 | **Thinned. It decided the verdict** |
| **A word, in a passage** | 1 in 1,000, 1 in 100, 1 in 10 | 1 in 100 in 62 cells, each other value in 2 | **Thinned** |
| **Words asked** | 2, 3, 4 | 2 in 62 cells, each other value in 2 | **Thinned** |
| **Parts away** | none, 1 in 10 | none in 64 cells, 1 in 10 in 2 | **Thinned** |
| **Files in a part** | "1 to 40" | 1 to 40, drawn evenly, fixed in the program | **One reading of an open choice.** Drawn by logarithm the verdict was *open* *(seen)* |
| Parts; price; bounds; how the words come together | 3; 4; 3; 3 values | All, but only with the values above | Kept, not crossed with the thinned ones |
| **Where the warning falls** | Not named | By chance, whatever the file holds | **Never varied, never said** |

**Held at one value, then and now:** passages in a file, 1 to 6; prices in one world, up to ten times apart; false alarms of a card, 1 %; "often", 0.9; "one part in eight without a card". HYP-5's table gives each of these one value too. The verdict holds for these values and says nothing of others.

## The full table

| Setting | Values, **all kept** | Number |
| --- | --- | ---: |
| Parts | 4, 16, 64 | 3 |
| Files in a part | 1 to 40, even; 1 to 40, by logarithm; 100 to 300, even; 300 to 900, even | 4 |
| Words asked | 2, 3, 4 | 3 |
| A word, in a passage | 1 in 1,000, 1 in 100, 1 in 10 | 3 |
| How the words come together, and where the warning falls | By chance, often: each with the warning *by chance* and *tied*. Never in one passage: by chance only | 5 |
| Warning word, in a file | 1 in 5, 1 in 20, 1 in 100, 1 in 1,000, 1 in 10,000 | 5 |
| Price | 0; 1,000; 100,000; 10,000,000 | 4 |
| Parts away | none; 1 in 10 | 2 |
| Bounds | Dictionary; card; card, with one part in eight without | 3 |

- **Tied:** the warning falls by chance first. Then each file that has a passage with all the words, and no warning yet, gets one with chance 1 in 5 *(proposal)*. Where the words never share a passage there is no such file, so "tied" has no meaning and is not a second cell.
- **By logarithm:** the whole part of 41 to the power of a number drawn evenly from 0 up to 1. The mean is 10.3 files *(arithmetic)*.

**64,800 cells, 32,400 of them dear** (price 100,000 or more) *(arithmetic: 3 × 4 × 3 × 3 × 5 × 5 × 4 × 2 × 3)*. HYP-5's table had 3,888 and 1,944. Each cell is run with 200 worlds for each of three seeds. No cell is left out, and none may be left out later to save time.

**Where the values come from:** HYP-5's table, and every value of rate and size that was tried after it. Only "tied" is new. Parts of more than 900 files stand in no earlier table and are not in this one. [H0](../h0-route-on-paper.md) has a cut with a median of 5,594 texts in a part *(repo)*; the verdict says nothing of it.

## The four kinds of cell

A mean over all cells hides the cells where it matters, and a share of all cells can be moved by adding rows. So each cell gets its kind **from its settings alone, before the run**, by two sums that the program prints:

- **Expected passages,** *E*: parts × mean files × 3.5 × the chance that a passage holds all *k* words. That chance is *p* to the power *k* by chance, *p* × 0.9 to the power *k* − 1 when often together, and 0 when never.
- **Expected files with the warning in one part,** *m*: mean files × the chance that a file carries it. By chance that is the rate. Tied, it is the rate, and a fifth of the files with a passage that the rate left out. The chance that a file has a passage is the mean over 1 to 6 passages.

| Kind | Settings | Dear cells, none away *(arithmetic)* | What is read there |
| --- | --- | ---: | --- |
| **The claim** | *E* is 3 or more, *m* is under 1 | **2,538** | **The verdict** |
| Warning common | *E* is 3 or more, *m* is 1 or more | 3,822 | Printed. Expected: a median saving under 10 % |
| Passage seldom | *E* is under 3, *m* is under 1 | 5,706 | Printed. Expected: from nothing to much, by the number of worlds with a passage |
| Both | *E* is under 3, *m* is 1 or more | 4,134 | Printed. Expected: almost nothing |

*E* of 3 means that a world is without any passage in about 5 of 100 cases, if passages fall independently *(arithmetic)*. An *m* of 1 is where a card can still rule out about a third of the parts. The lines are *(proposal)*, and earlier figures were in sight when they were drawn (below).

**The verdict is read from dear cells with no part away.** With a part away the plain way often cannot decide at all, and a saving over the few worlds that both ways decide would be a figure of chance. Those 16,200 dear cells are run and printed whole, by kind: how often each way proves its outcome, how many worlds both decide, and the saving over them. No mark stands on them. The cells with a price of 0 and 1,000 are printed too, without a mark.

**What the claim's cells hold** *(arithmetic)*:

| Setting | Cells of the claim by value |
| --- | --- |
| Parts | 4: 462; 16: 942; 64: 1,134 |
| Files | 1 to 40 even: 630; by logarithm: 798; 100 to 300: 492; 300 to 900: 618 |
| Words asked | 2: 960; 3: 804; 4: 774 |
| A word in a passage | 1 in 10: 1,278; 1 in 100: 792; 1 in 1,000: 468 |
| Shape | Often: 1,296; often, tied: 720; by chance: 306; by chance, tied: 216; never: 0 |
| Warning word | 1 in 5: 0; 1 in 20: 186; 1 in 100: 402; 1 in 1,000: 966; 1 in 10,000: 984 |
| Price; bounds | 1,269 for each of two prices; 846 for each of three bounds |

Two values have no cell of the claim: 1 in 5, and "never in one passage". So the sentence claims nothing for them. That is said here, before the run.

## The ways compared

All of HYP-5's ways, and one more. **Highest first** is the candidate. **Plain in turn** is the registered rival, unchanged, one at a time and four at a time. The **floor** is printed beside each kind.

**Two questions, by hand.** What a host would do with no proof at all, from ordinary skipping by cards:

1. Ask for the words *and* the warning in one file. Ask only the parts whose card allows all of them, or that have no card; cheapest first; stop at the first hit. That is `warned`.
2. Only if there was none, ask for the words alone. Ask the parts whose card allows them; cheapest first; stop at the first hit. That is `found`; with no hit it is `none`.

A part asked in both rounds is paid for twice, and each look-up is counted. It is run one at a time and four at a time. **It must be able to win.**

## The marks

All *(proposal)*. Fixed now. None moves after the first figure.

**"Saves enough"** is a saving of 25 % or more in one cell and one seed. **Why a quarter:** it is HYP-5's mark, so the two registrations can be laid side by side. And of four parts, a quarter is one ask. Less is not worth cards that must be kept true.

| Mark | When |
| --- | --- |
| **Fault** | One decided outcome, of any way in any of the 64,800 cells, that differs from the oracle's although all bounds are true; one read outside the scope; the floor's formula unequal to the best of all subsets. **The run ends, the verdict is *refuted*, and nothing else is read from it** |
| **Passed** | No fault. For each of three seeds, and **for each single value of each setting that has cells of the claim**, at least three of four of those cells save enough. And, at four at a time, at least three of four of the claim's cells with 16 parts, and of those with 64, save 10 % or more |
| **Refuted** | A fault. Or, for each of three seeds, fewer than half of the claim's cells save enough |
| **Open** | Anything between. The program names each value that failed |

**Both counts must agree.** The program reads the marks twice: over all 2,538 cells of the claim, and over the 2,406 that nobody has looked at (below). Passed, or refuted for the savings, needs both. If they differ, the verdict is open.

**Four at a time is read at 16 and 64 parts only.** Four parts asked four at a time are one round, and there is nothing to stop. That is so by construction, and it was seen.

**Can it pass?** On the first grid it could not: even the floor was too low. Here the program prints for each value how many of the claim's cells the *floor* brings to 25 %. If that is under three of four, the page of the result says "could not be reached for this value". The verdict is not changed by it.

### What ends the idea

- **Refuted** ends it for this goal. No third table is registered.
- **By hand is as good.** If, for each of three seeds, two questions by hand cost at most 10 % more than the candidate in at least three of four of the claim's cells, then the proved stop is **not proposed for the design, even if it passed.** A true thing that a host has already is not built. Why 10 %: it is less than one ask in ten, and the prices of the parts themselves differ by up to ten times. Counted over all the claim's cells and over the unseen ones, like the verdict.
- **Passed, and by hand clearly dearer,** ends nothing and builds nothing. The next step is then the count on a real collection.

**The author expects** *passed* or *open*, with four parts or "tied" as the value that fails, and expects "by hand is as good" to end the idea.

## What has already been seen

All on invented data. None of it may be quoted as a result of this page.

| Seen | By | What it showed |
| --- | --- | --- |
| The first grid: 120 cells, seeds 1, 2, 3 ([as run](hyp-5-a-stop-that-is-proved.md#5a-as-run)) | Builder; tester again | 0 to 6.4 % in 66 dear cells |
| Twelve cells with the warning at 1 in 100: 4, 16 and 64 parts, by chance and often, words at 1 in 100 and 1 in 10 ([after the test](hyp-5-a-stop-that-is-proved.md#5a-after-the-test)) | Tester; two of them the orchestrator again | 0.2 to 81.0 % |
| The first grid with the two warning rates exchanged | Tester, orchestrator | 25 % or more in 20 or 21 of 66 dear cells |
| All 1,944 dear cells of HYP-5's table, in a model of the tester's own | Tester | Only counts: 325, 328 and 329 at 25 % or more, none with the warning at 1 in 5 |
| The 66 dear cells with files drawn by logarithm, the same model | Tester | 8 to 10 cells at 10 % or more, best 17.7 % |
| Sixteen parts, two words at 1 in 100, often: five rates by three sizes ([the exploration](../../tasks/S8-T15.md#an-exploration-which-rescues-nothing)) | Tester | 0.0 to 96.1 %. **The sentence of this page comes from here** |
| Asks at equal prices, with dictionaries, on the fifth comment's worlds of 20 and 550 files ([section 11](../reviews/2026-12-24-purpose-bounded-evidence-search-answered.md#11-a-fifth-comment)) | Author of S8-T16 | Better cards cut the asks. **With those cards, two questions asked at most 7 % more than the proved stop where the warning is rare** |

In that exploration, *m* of about 0.2 went with savings of 74 to 84 %, 0.6 with 55 to 57 %, *m* of about 1 with 28 to 34 %, and *m* of 2 with 14 to 21 %. So the line at 1 was drawn with those figures in sight.

### How it is still a test

1. **The sentence is narrower than what was seen, and the table is wider.** One column of rates, at 16 parts with two words, suggested it. It must now hold for 4 and 64 parts, three and four words, three bounds, four sizes and a tied warning, each alone.
2. **Fresh seeds, named now: 51001, 51002, 51003.** No earlier run that this repository records used them. No further seed is added after the first figure.
3. **Most cells are new.** At most 2,131 of the 64,800 were looked at, most of them only inside a count; of the 2,538 cells of the claim, 132 *(arithmetic, from the rows above; a cell counts as seen if it was in any sum; the last row's worlds come from another generator and are not cells of this table)*. The marks must hold on the other 2,406 alone.
4. **By the record, nobody has looked at** these, on this program's worlds: any cell with a tied warning (936 of the claim's); any cell with files by logarithm and a rarer warning, but for one dear pair at 1 in 100; any part of 100 files or more with other than 16 parts, two words at 1 in 100, often together, and cards; any cell at 1 in 20, 1 in 1,000 or 1 in 10,000 outside that same column; and, on any worlds, "two questions by hand" with prices that differ, with cards or without a card.
5. **What it is not.** It is not blind. The author read every figure above. It tests whether a condition, once written down, foretells the saving. It cannot say that the condition is common.

After S8-T15 the orchestrator ruled that a grid chosen after these figures would prove nothing, and that a count on a real collection comes first (its ruling 22). [S8-T26](../../tasks/S8-T26.md) asks for this registration all the same. Points 1 to 4 are the answer to that objection, and they answer half of it. The other half is the count, and it is still owed.

## The challenge

**What is published does this already.**

- **Sending questions on between search sites.** A site works out the best score that a document elsewhere could have, and asks the others only if that could enter the list. Junqueira, Leroy, Morel, [Reactive Index Replication for Distributed Search Engines](https://static.aminer.org/pdf/20170130/pdfs/sigir/7gzc4dtlwa1fx2x60uwg3e5crjvusqi8.pdf), SIGIR 2012, say of such rules: "they can generate false positives, but no false negatives" *(part, by the tester of S8-T15)*. That is a bound from a word index, a dear remote read, and a safe stop.
- Cambazoglu and others, [Query forwarding in geographically distributed search engines](https://repository.bilkent.edu.tr/items/4f6f7d33-9322-4f42-b690-f94038c89244/full), SIGIR 2010: such thresholds set by linear programming, in simulations with a large log of real questions **[check]** *(the abstract, through a tool that sums up; the full text refused us)*. They judged on real questions. We have none.
- **The rule itself** is Olston and Widom's for a maximum, VLDB 2000 *(two thirds, by HYP-5's author)*.
- **In a product.** Elasticsearch's [search call](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-search) has a round before the search that leaves out shards by rewriting the question. By default it runs above 128 shards, among other cases **[check]**. That is the plain way's skipping.

What each source says, and how much was read, is in [the fourth file](sources-4-stopping-and-sufficiency.md#7a-found-by-the-tester-questions-sent-on-between-search-sites). Nothing here is claimed as new.

**What a host does by hand** is the two questions above. In the claim's cells hardly any part can hold the warning, so the first question goes to few parts, and the second ends at its first hit. By reasoning, both ways then ask nearly the same parts. All that the proof saves is asking a part twice. So the better this page's sentence holds, the less the proof may be needed.

**And the plain way is a weak rival by choice.** It does not read what a card says of the warning. HYP-5 fixed that, and it is kept so that the two runs can be compared. A pass against it alone would flatter the idea. That is why the second rival can end it.

## The run

### How long

The first run took 541 s for 120 cells, three seeds and 1,000 worlds, so 1.5 ms a world. Three cells were timed for this page, durations only; their savings were dropped unread, and their seed, 990001, is not registered. They were taken as heavy ones: four words at 1 in 10, never together, one part in eight without a card, 1 to 40 files.

| Parts | A world, both goals *(timed, a Mac)* |
| ---: | ---: |
| 4 | 0.55 ms |
| 16 | 2.24 ms |
| 64 | 16.9 ms |

The rest is *(arithmetic)*. The table is 64,800 × 3 × 200 = 38,880,000 worlds. At these times, with 1 to 40 files everywhere, it is 17.8 hours. Time is taken to grow with the files of a part, which is a careful guess for the larger sizes. With a quarter more for the new way:

| Files in a part | Hours, one process |
| --- | ---: |
| 1 to 40, by logarithm | 11 |
| 1 to 40, even | 22 |
| 100 to 300 | 217 |
| 300 to 900 | 650 |
| **All** | **about 900** |

The three heavy cells are 4.4 times as slow as the first run's mean. If the table is as light as that grid was, the whole is about 205 hours. **So it is between 200 and 900 hours of one process, and far over twelve either way.**

### How it is split

1. **Into shares, not into parts of the question.** The cells are numbered in the order of the table. Share *i* of *n* takes every *n*-th cell. So each share holds a mixture of settings, and no share is a verdict.
2. **The number of shares is fixed before the first one,** from a timing of the changed program that prints durations only, with seed 990001. At most twelve hours a share: about 75 shares at the upper figure, about 17 at the lower.
3. **Each share writes its sums to a file and prints only its number, its time and whether there was a fault.** Savings are read once, when all shares are there.
4. **Shares may run side by side.** Six at a time on one Mac are about 13 nights at the upper figure and 3 at the lower *(arithmetic; six slow each other by an unknown amount)*.
5. **If that is too long, it is run on more nights or made faster.** A faster way of drawing worlds is allowed if it is fixed and tested before the first share. Fewer cells are not allowed.

**Why 200 worlds and not 1,000.** That is a number of repeats, not a value of a setting. At 200 the tester's three seeds differed by at most 4.2 points in one cell. The marks are read over hundreds of cells and not from one.

### What the program needs first

**`proved_stop.py` cannot express this table without a change.** The change is another task. It needs:

1. **The size of a part as a setting.** Now fixed at 1 to 40, drawn evenly, inside `make_world`.
2. **The tied warning.** Now by chance only.
3. **Another table, other seeds and shares.** `grid()` and `SEEDS` are fixed, and no option chooses them.
4. **The two questions by hand,** as a way of its own, with hard cases of its own.
5. **The kinds, the marks of this page and the list of seen cells,** worked out from the settings.
6. **The points owed** under [Before this program is used again](hyp-5-a-stop-that-is-proved.md#before-this-program-is-used-again).

`make_cell` can already express the other values: rates, rarity, words, parts, prices, bounds, parts away. The first grid and its held figures must still come out unchanged.

**Smallest cell that speaks against it,** printed first when all shares are in: 16 parts, 1 to 40 files even, two words at 1 in 100, often, tied, the warning at 1 in 1,000, cards, price 100,000, none away. *E* is 10.3 and *m* is 0.15 *(arithmetic)*. Nobody has looked at it. If it saves under 25 %, the sentence is in trouble; the verdict is still read by the marks.

- **Data and licence:** invented; the repository's own.
- **Cost:** the change to the program with its test, and the nights above.
- **The maintainer's before it starts:** the nights of a Mac. *(Changed at the orchestrator's review, 24 December 2026, before any run: time on this scale is his to grant, and it is asked only after the count on a real collection has been read.)* By the track's rules nothing else, since all data is invented.

## What each result would mean

- **Refuted:** the saving seen was of a few cells. HYP-5 ends for this goal.
- **Open:** the values that failed are named. The rule is not proposed.
- **Passed, but by hand is as good:** a host is told the two questions. Nothing is built.
- **Passed, and by hand is clearly dearer:** the count on a real collection comes next ([the track](README.md#exploratory-from-the-fifth-comment)). What share of questions would then be enough is [VQ-365](../open-questions.md). No design follows from a pass alone.

**What it leaves out:** time and waiting; real folders and real questions; ranked lists; parts of more than 900 files; a warning that keeps *away* from the files asked for; the better cards of the fifth comment.

## Weakest point

The kinds are drawn from the figures they must foretell, by an author who knew them. The fresh cells are fresh in their settings, but the worlds come from the same generator with the same habits. "Tied" at 1 in 5 is one guess at how a real warning falls. And a pass would say only that the rule pays where it should. **Nobody has counted whether a real collection is ever such a place.**
