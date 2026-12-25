# HYP-5. A stop that is proved

**Status: Proposed. A question for research, not a decision to build anything.** Written 24 December 2026 for [S8-T15](../../tasks/S8-T15.md), from [three comments on pull request 36](../reviews/2026-12-24-purpose-bounded-evidence-search-comments.md) and [their answer](../reviews/2026-12-24-purpose-bounded-evidence-search-answered.md). Nothing here is adopted.

**A second registration, over the whole table and not run:** [HYP-5b](hyp-5b-where-the-warning-is-rare.md) ([S8-T26](../../tasks/S8-T26.md)).

**Whose a figure is:** *(source, whole / part / abstract)* is a published figure and how much of its source the author read. *(repo)* is this repository's. *(run)* is a program of this task on invented data. *(proposal)* is the author's own choice.

## The hypothesis

The comments propose a search that is told what must be covered, reads what promises most, and stops when nothing unread could change the answer. Where one index holds everything there is nothing to save. The hypothesis is about the other case: **many parts, some dear to ask, some away.** There a small card of each part may prove that the rest need not be asked, or that a missing part does not matter.

## The goal

One goal, in words a host can state:

> *In the files this asker may see under one folder, is there one passage that holds all the words asked? And does the file of such a passage also hold a warning word that the host named?*

| Outcome, from low to high | When |
| --- | --- |
| `none` | No passage holds all the words |
| `found` | Some passage does, and no file with such a passage holds the warning word |
| `warned` | Some file has such a passage and also holds the warning word |

**This order is a convention of the question** and says nothing about truth. "Warned" ranks first because one such file is what the asker must see. The words are those of the text rules; a word in the title counts for every passage, as `must` has it (SPEC-PLAN-08). The simpler goal without a warning word has two outcomes and is run beside it.

- **A fact:** this passage, or this file, holds this word.
- **A block:** one part of a set of indexes, or one instance.
- **A bound:** the highest outcome a part could still have. From its dictionary, exact. From its card, a filter of the words held with 1 % false alarms. From neither: `warned`.
- **A witness:** the place of the passage, the digest of its file, the generation of the part.

## Why it is only a maximum

Every document lies whole in one partition (SPEC-DATA-03). So no witness is put together from two parts, and the outcome of the whole is the highest outcome of any part. Let `best` be the highest outcome read, and `may` the highest any unread part could have.

1. **Stop when `best` ≥ `may`.** Nothing unread can change the outcome.
2. **Which reads no proof avoids.** If the final outcome is *v*, every part whose bound lies above *v* must be read. Beyond those, one witness of *v* is enough. This gives the cheapest possible proof as a formula. It equalled the best of all subsets of reads in 20,000 small invented worlds *(run)*.
3. **The best order.** Highest bound first, then the cheapest. By 1 and 2 it reads no part whose bound lies below *v*. Only the search for the one witness, among parts whose bound *is* *v*, can cost too much.

This is the rule of Olston and Widom for a maximum at full precision, taken one read at a time. Nothing in it is ours.

## The question registered

> **Over many parts of which some are dear to ask, does the proved stop with the order "highest possible outcome first, then cheapest" cost at least 25 % less than the plain way, for the goal with a warning word, and is its outcome never wrong?**

**The plain way** skips each part whose card or dictionary shows that one of the asked words is absent. It asks the others, cheapest first, and ends early only at `warned`. It does not use what a card says of the warning word.

| Mark | When |
| --- | --- |
| **Refuted** | One wrong outcome, one read over the budget, or one read outside the scope, with true bounds. Or under 10 % less cost in every dear cell |
| **Passed** | No such fault, and at least 25 % less cost in **at least half** of the dear cells, for each of three seeds |
| **Open** | Anything between. Also if the saving is there one by one and falls under 10 % when four parts are asked at once |

All numbers are proposals. "Cost" is the sum over the workloads that both ways decide, and those that only one decides are counted beside it. A *dear cell* is one where asking a part costs at least as much as 100,000 postings.

**Known before the run.** The check of the formula also printed costs: on its worlds, with every fourth bound at the top, the better order cost 84,535 against 98,349 for cheapest first with the same stop, 14 % less *(run)*. The marks were chosen with that in sight. The author expects the goal *without* a warning word to show nothing: the plain way stops at the first witness too.

## What is published

The [fourth file of sources](sources-4-stopping-and-sufficiency.md) has all of it. The nearest:

- **The certificate.** Nash, Ludäscher, [Processing Unions of Conjunctive Queries with Negation under Limited Access Patterns](https://users.sdsc.edu/~ludaesch/Paper/edbt04.pdf), EDBT 2004, reviewed *(whole)*. A least and a greatest answer are worked out at run time. If they are equal the user is told "answer is complete", although some source could not be asked. Otherwise he is told which rows may be part of it. No price, no order of reads.
- **Parts that are missing or late.** Vrbsky, Liu, [Producing Approximate Answers to Database Queries](https://ntrs.nasa.gov/api/citations/19930022961/downloads/19930022961.pdf), 1993 *(whole)*, on Smith, Liu, [Monotonically Improving Approximate Answers](https://ntrs.nasa.gov/api/citations/19890011346/downloads/19890011346.pdf), 1989 *(whole)*. A certain and a possible part, which close in on each other with every segment read. The first possible part comes from metadata. Built; no measurement in the parts read.
- **The cheapest proof.** Olston, Widom, [Offering a Precision-Performance Tradeoff for Aggregation Queries over Replicated Data](http://www.vldb.org/conf/2000/P144.pdf), VLDB 2000, reviewed *(about two thirds)*. Bounds near, exact values far and priced. For a minimum or maximum the set to fetch is known and is best whatever the prices. All reads are chosen before the first; one at a time is named as future work.
- **Necessary probes.** Chang, Hwang, Minimal Probing, SIGMOD 2002 *(a search summary only; the page refused us)*.
- **Greedy, with its limits.** Deshpande, Hellerstein, Kletenik, [Approximation Algorithms for Stochastic Boolean Function Evaluation](https://arxiv.org/abs/1303.0726), 2013 *(whole)*. For "X and Y of one entity" its guarantee for the greedy order grows with the number of entities.

**Contradictions, kept.** None between these. One warning: the cheapest certificate, chosen with full knowledge, is a lower limit that no honest order need reach *(Deshpande and others)*. So a distance from the floor is not by itself a fault of an order.

## What was not found

After the 17 searches listed in the sources file, no published work was found, in what was read, that uses a search index's word cards as such bounds and binds the certificate to a version *and* to an asker's rights. The tester then found the first half published: search engines over several sites bound, word by word, what another site could still give, and send a question on only if that could enter the list, with the same list as a single site would give (Junqueira, Leroy, Morel, [Reactive Index Replication for Distributed Search Engines](https://static.aminer.org/pdf/20170130/pdfs/sigir/7gzc4dtlwa1fx2x60uwg3e5crjvusqi8.pdf), SIGIR 2012, *part, by the tester*). What is left without a published work, as far as was read, is the binding to a version and to rights. **That is a gap in engineering, with every method known.** One search service, English only: weak evidence.

## What the design already holds

- **Skipping by cards** ([distributed search, 11](../distributed-search.md#11-routing-whom-not-to-ask)): "cannot match" is safe and counted as `skipped`; "unlikely to be good" is `not_asked`. [H0](../h0-route-on-paper.md) counted it: with a required word held by 1 text in 10,000, a median of 23.5 parts of 1,000 is left, where 13 hold it *(repo, on paper)*. **That saving is the plain way's and is not claimed here.**
- **What is missing, and whether it matters:** SPEC-ANSWER-10, 14 and 15 of [the answer](../spec/06-answer.md), and [VQ-103](../open-questions.md). They speak of a ranked list.
- **Final places in a stopped list:** [HYP-4](hyp-4-stop-and-go-on.md). It is the same idea with scores in place of outcomes and stands on [HYP-1](hyp-1-bounds-for-any-plan.md). HYP-5 has no score and needs neither.
- **An old card** (F-15 in [the failure register](../failure-register.md)) is false in one way: the part has a new word. So a card counts only for the sequence it names.

**Not there:** an answer that says the outcome is certain although the list is not ([VQ-349](../open-questions.md)); cards by set of labels ([VQ-350](../open-questions.md)); a warning word ([VQ-352](../open-questions.md)).

## The candidate

### 5a. A count on invented parts

A program of its own, to be named [`scripts/research/proved_stop.py`](../../../scripts/research/proved_stop.py), with a test beside it like the three that are there. Standard library only, a fixed seed, no engine. It is described here so that another hand can write it.

**The world.** A number of parts; in each, files; in each file, passages; in each passage, words. Every value comes from one generator with the seed given.

| Setting | Values *(proposal)* |
| --- | --- |
| Parts | 4, 16, 64 |
| Files in a part; passages in a file | 1 to 40; 1 to 6 |
| Words asked | 2, 3, 4 |
| A word stands in a passage with chance | 1 in 1,000, 1 in 100, 1 in 10 |
| The words come together | By chance; often (once the first is there, each other with 0.9); **never in one passage, though in one file** |
| The warning word, in a file | 1 in 100, 1 in 5 |
| Cost of asking a part, in postings | 0 (local); 1,000; 100,000; 10,000,000. Parts of one world differ by up to ten times |
| Parts that are away | none; 1 in 10 |
| Bounds | Dictionary; card with 1 % false alarms; for 1 part in 8 none |

A cell is one row of choices. A thousand workloads for each cell and seed; a grid too large is thinned by a rule fixed before the run and printed.

**The ways compared**

| Name | What it does |
| --- | --- |
| **Oracle** | Reads everything and evaluates the goal by its definition, with code of its own. Truth |
| **Fixed order** | By number, with the proved stop |
| **Plain, all at once** | Skips by the asked words; asks all the rest in one round, as the design does today |
| **Plain, in turn** | The registered rival, above |
| **Cheapest first** | With the proved stop |
| **Greedy** | The comment's: most new facts for each unit of cost |
| **Highest first** | Highest possible outcome, then cheapest. **The candidate** |
| **Floor** | The formula above. For worlds of up to 8 parts it is checked against every subset |

**Inside one index** a cell of its own: one part, its word lists as blocks of 128 postings, dictionary at hand. *Plain* is the intersection, shortest list first, and its cost is the postings it touches. The proof's own steps are counted as well. **If plain wins here, as expected, the page says so, and the proved stop is not proposed inside an index again.**

**The hard cases,** each a named test with its outcome written before the program:

| Case | Must give |
| --- | --- |
| No witness anywhere | `none`, only when every part is read or excluded |
| Correlated words: both in the part, never in one passage | `none`, and only after reading |
| The two words in two *parts* | `none`. Never joined |
| Ties: two parts with the same bound and cost | The one with the smaller name; the outcome does not depend on it |
| The warning comes late, in the last part | `warned` |
| A card that is false: a held word is not in it | With the control on: a wrong outcome is **expected**, and counted. If a read shows the lie, no outcome that leans on a bound of that part |
| No card, and the part is away | Undecided, unless `warned` is in hand |
| An old card: its sequence is not the part's | Counted as no card |
| Rights: the word stands only in a hidden file | The same bytes as without the file, cost and counts included |
| Rights taken away between two reads | The run ends; nothing read before is shown |
| An empty scope that is sealed; an empty scope that is not | `none`; undecided |
| The budget runs out before the last read | Undecided, with what is left |
| Cards that say "may hold" for every word | The same outcome as plain; cost at most plain's and the checks |
| A goal that cannot be proved: "all passages on this subject" | Refused before the first read |

**Counted for each run:** the outcome and whether it is right; decided or not; parts asked; rounds of asking; postings; cards and words checked, and the bytes of the cards; the steps of the proof itself. **Cost** is postings, plus the price of each part asked, plus one unit for each word looked up in a card or a dictionary. It is a count and never a time. Building and keeping the cards is given as bytes beside it, at 9.6 bits a word.

**Also reported, without a mark:** how often the outcome is proved although a part is away, by today's words and by this rule. It may be the more useful number.

- **Smallest refutation:** the cell of 16 parts, two words at 1 in 100, a warning word at 1 in 5, and a price of 100,000.
- **Baseline:** plain in turn. It is cheap, it stops early, and it may win.
- **Data and licence:** invented; the repository's own.
- **Pass, refuted, open:** the table above.
- **Stop:** at one wrong outcome with true bounds. Then the program or the proof is wrong, and nothing else is read from the run.
- **Cost:** a program of some hundred lines and its test; minutes of a Mac *(both guesses)*.
- **The maintainer's before it starts:** nothing.

### What it leaves out

- **Time.** Asking 20 parts one after another waits 20 times. All at once waits once, for the slowest. A saving in cost may be a loss in waiting. The run therefore also asks four at a time, and counts rounds.
- **What people ask, and what their folders hold.** No generator here was fitted to either.
- **Ranked lists, meaning, vectors, relations between files.** A warning kept in *another* file is the case that would need the larger machine ([VQ-346](../open-questions.md)).
- **What a stop reveals by its time or by the number of parts asked.** The rights case above looks at bytes only.

### 5a, as run

Run on 24 December 2026 for [S8-T15](../../tasks/S8-T15.md): `python3 scripts/research/proved_stop.py` ([test](../../../tests/test_research_proved_stop.py)). Every input is invented. A cost is a count and never a time. Every figure here is the program's. The grid had 120 cells, 66 of them dear, three seeds, and 1,000 workloads for each cell and seed.

**The verdict of this run, by the marks above, is refuted; and the grid decided it** (see [after the test](#5a-after-the-test)). The goal with a warning word cost under 10 % less than the plain way in every dear cell of every seed. No outcome was wrong. The grid sets no budget, so no read could go over one.

| Figure, goal with a warning word (seeds 1, 2, 3) | Saving against the plain way in turn |
| --- | --- |
| All dear cells together, one at a time | 0.5 %, 0.5 %, 0.5 % |
| The best dear cell, one at a time | 6.2 %, 6.1 %, 6.4 % |
| The smallest refutation | 0.2 %, 0.1 %, 0.3 % |
| All dear cells together, four at a time (against plain four at a time) | 0.4 %, 0.4 %, 0.4 % |
| The best dear cell, four at a time | 4.1 %, 4.2 %, 4.6 % |
| The floor, the cheapest possible proof, all dear cells together | 5.2 %, 5.3 %, 5.3 % |

- **The floor is low too.** On these worlds the formula's cheapest proof, which knows the outcome beforehand, saves about 5 % in the dear cells together.
- **Where asking is free,** the candidate cost more than the plain way in every cell, by up to 22.6 %. There the count is postings and words looked up, and it looks up the warning word as well.
- **Without a warning word** (no mark) the saving was 0.0 % in every dear cell.
- **A part away** (no mark). Of the workloads with a part away, the outcome was proved in 59.4, 58.0 and 56.5 % by this rule, and in 59.4, 57.9 and 56.5 % by the plain way.
- **Inside one index** (10,000 files, one setting) both ways touched the same postings. With the steps of the proof counted, the proved stop cost 1.0 % more (1.5 to 1.6 % more without a warning word). Plain wins, so by this page the proved stop is not proposed inside an index again.
- **The floor's formula** equalled the best of all subsets of reads in every world of 4 parts of the grid.

**Not said by this run:** anything about real folders, real questions, time, or goals other than this one.

### 5a, after the test

*Written by the orchestrator, 24 December 2026, from the [test](../../tasks/S8-T15.md) (Opus 5.6).*

**The grid was thinner than the table above, and that decided the verdict.** The table gives the warning word two values, 1 file in 100 and 1 in 5. To keep the run short the orchestrator's ruling 10 took 1 in 5 for the 108 core cells and put 1 in 100 into two dear cells only, both with words that come together by chance. The ruling was made before the run and nothing was bent. But in 64 of the 66 dear cells nearly every part held the warning word, and there no card can exclude a part.

| With the unchanged program, outside the grid (price 100,000, cards, two words, warning word 1 in 100; 200 workloads; seeds 1, 2, 3) | Saving, 4 parts | 16 parts | 64 parts |
| --- | --- | --- | --- |
| Words by chance, 1 in 100 | 0.2, 2.9, 2.1 % | 5.7, 5.5, 4.6 % | 19.8, 21.8, 23.7 % |
| Words by chance, 1 in 10 | 57.5, 57.8, 54.9 % | 80.0, 78.9, 79.5 % | 79.7, 79.3, 79.4 % |
| Words often together, 1 in 100 | 52.2, 52.4, 48.2 % | 76.5, 76.0, 75.6 % | 77.0, 75.3, 77.9 % |
| Words often together, 1 in 10 | 71.8, 73.2, 70.3 % | 80.7, 80.0, 79.5 % | 80.5, 81.0, 80.1 % |

*(The tester's runs. The orchestrator ran the two middle figures of 16 parts again and got 80.0, 78.9, 79.5 and 76.5, 76.0, 75.6.)*

- **The two warning rates exchanged in the same grid:** the program's own verdict is `open`, with 25 % or more in 20 or 21 of the 66 dear cells *(the tester at 150 and at 60 workloads a cell; the orchestrator at 60: 21, 21, 20)*.
- **Over the whole table above,** in a model of the tester's own: of 1,944 dear cells, 325, 328 and 329 reach 25 % (150 workloads, seeds 1, 2, 3), none of them with the warning word at 1 in 5. By the marks that is *open*. It is never *passed*.
- **"Passed" could not be reached on the grid that was run.** In 24 of its 66 dear cells the outcome is `none` in 99 of 100 workloads or more, and there no stop can save. Even the floor, which knows every outcome, saves 25 % in only 14 of the 66 *(the tester's model)*; the mark asks for 33.
- **One choice the page left open turns the verdict:** it says "1 to 40 files in a part". Drawn evenly, as built, the verdict stays; drawn by logarithm, so that small parts are common, 8 to 10 dear cells reach 10 % *(the tester's model)* and the verdict is *open*.

**What stands.** The outcome was never wrong. Inside one index the proved stop does not pay. Where nearly every part holds the warning word it saves nothing, and where fewer than about one file of a part holds it, with a passage usually found, it saves most of the cost of asking. **Which of these a real collection is, nobody has counted.** The state of this hypothesis is therefore **not decided**: the run that was registered says *refuted* on its grid, and the page's own table says *open*.

**What would come next** *(proposals; nothing is begun)*: first a count on a real, public collection of how often a word of the kind "withdrawn" stands in fewer than one file of a part, at the part sizes of [H0](../h0-route-on-paper.md) (its median part held 551.5 texts at 1,000 parts); only then a second run, with the whole table, the number of workloads and the marks fixed beforehand. A run made to fit what is now known would prove nothing.

### Before this program is used again

*Added 24 December 2026 by [S8-T16](../../tasks/S8-T16.md), from a [fifth comment](../reviews/2026-12-24-purpose-bounded-evidence-search-answered.md#11-a-fifth-comment). The program, its test and the recorded run are unchanged.* The task that uses [proved_stop.py](../../../scripts/research/proved_stop.py) next mends these first:

1. **Rights taken away.** The run returns a new, empty result, and what was spent is lost. Show the caller nothing, as now, and keep the inner count of asks, price and postings.
2. **Rights inside a batch.** All parts of a round are asked with no look at the rights in between: 4 asks, or all of them in "plain, all at once", after rights ended at 1. Look before each new ask, tell those already on their way apart, and look again before anything is shown. Test it at a width above 1 and with a late reply.
3. **The greedy order's look-ups** are not counted: one for each word and each part with a card that is trusted, 48 in a world of 16 parts and three words. Count them if orders are compared again.
4. **Ruling 27 of [S8-T15](../../tasks/S8-T15.md):** held figures of a cell with words often together, with one part in eight without a card and with a part away; and a check of the witness.

None of the first three touches the recorded verdict: that grid takes no rights away, and the greedy order bears no mark. **A better bound in place of a better order** is a question of its own, not registered: [the track's page](README.md#exploratory-from-the-fifth-comment).

## Not to be built, and what would reopen it

| Do not build | Why | What reopens it |
| --- | --- | --- |
| A certificate machine inside one index | The dictionary already proves absence, and the lists take microseconds *(repo)* | A question whose intersection passes its time limit |
| A greedy planner by new facts | For a maximum the order is known; elsewhere it can mislead without limit | A goal whose witnesses are spread over parts |
| A stop "when the evidence is enough", inside the engine | A judgement (INV-01), as HYP-4 says | A goal that can be counted |
| A filter by words before the pattern search | Left out on purpose ([decision 0006](../../decisions/0006-pattern-search.md)) | That page's own reasons |
| A new field in the answer now | Nobody has asked for it | 5a passes, **and** a host that shows the need ([VQ-349](../open-questions.md)) |

## The order to try them

1. **5a.** It needs no decision, no download, no phone.
2. If it passes: the rule for cards and rights ([VQ-350](../open-questions.md)), on paper, before any card is made.
3. Then the same count over the parts of the design's simulator, when that exists.
4. Nothing in the engine before a set of indexes is built (phase 3) and a host has a question of this kind.

## Weakest point

The goal was chosen because it can be proved, not because someone asked for it. If hosts want ranked passages and nothing else, HYP-4 is the page that matters, and this one is a small true thing beside it.
