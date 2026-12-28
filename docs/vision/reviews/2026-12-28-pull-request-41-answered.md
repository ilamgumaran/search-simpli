# Pull request 41 answered: two facts for one question, and why a matched word is not a found fact

**Status: Proposed; nothing here is adopted, registered, designed or run.** Written 28 December 2026 for [S8-T59](../../tasks/S8-T59.md) by Claude Opus 5.6. The pull request's one file is taken unchanged, at `198a222a`: the page on [anchored multi-fact retrieval](../research-track/independent/2026-12-28-anchored-facet-retrieval.md), called *the page* here.

**Whose a figure is:** *(page)* is the reviewer's page. *(stage)* was measured in [the ladder's 1 GB stage](../../../benchmarks/ladder/1gb/README.md). *(toy)* is the reviewer's program on invented rows, made again here outside the repository. *(arithmetic)* is a plain sum on figures that stand elsewhere. *(reasoning)* is none of these. **No index was built, no question asked of an engine or a model, and no web page opened for this answer.**

## In short

Some questions need two facts that stand in different files. The reviewer asks whether a search finds both more often if it takes results in turn from each requested word's own ranking, instead of from one ranking of the whole question. On invented rows it hardly does. The page's second point is the more useful one: that every word was matched somewhere does not show that every fact was found.

| | What was said | Is it right? | What follows |
| --- | --- | --- | --- |
| **The starting point** | At 1 GB both places of a two-file question were found for 19 of 67 | **The count is right. What it is taken for is not:** those questions ask for **one** fact, said in two files, and either file answers | [Below](#what-the-19-of-67-counts) |
| **The toy** | Taking turns completes 15 more cases of 1,000 | **Right to the last digit,** every cell *(toy)* | [The toy](#the-toy-made-again). It also has counts that the page does not print |
| **The warning** | "Each word was matched" is no sign that each fact was found | **Right,** and our pages say the same | Nothing to mend |
| **The proposals** | The reader's ceiling first, then five ways compared on fresh cases | **They fit** the rules here. A host can try most of them today | [The proposals](#the-proposals-beside-the-rules) |

**Two things found beside the page:**

- **All 67 two-file questions had at least one of their places in the first ten** *(stage)*, and each place holds the whole answer. So the stage shows no question left half answered. It has no question that needs two different facts, and so says nothing on how often such questions fail.
- **In the toy a shuffle does better than either ranking.** Ten matching rows drawn blindly would hold all facts in about 120 of the 1,000 two-fact worlds *(arithmetic)*. One ranking does so in 34, taking turns in 49.

**No question goes to the maintainer.**

## The description, whole

> Docs-only, separate from incremental storage PR #40. The 1 GB report finds both places in only 19/67 distinct two-file needles. A rank-balanced lexical facet test on 2,000 invented worlds found only +15 complete cases out of 1,000 answerable two-fact worlds vs joint BM25-like rank, and both terms appeared despite a missing required fact in 497/500 negative worlds. This is a deliberately difficult toy, not actual relevance or latency measurement. Do not ship lexical coverage as a sufficiency proof or balance heuristic solely from this result.
>
> Compare bounded host reranking and selective, anchor-preserving missing-fact follow-ups against joint retrieval, with true scope/qualifier/fact coverage and same context budget; test the reader ceiling first and register fresh data and marks. Primary proceedings abstracts linked, reproducible snippet, limitations. No new runtime, format, judged run, mandatory model or claim of novelty.

## The statements, one by one

**H** is the page's head, **1** to **4** its sections (Why, Mechanism, Next candidate, Reproduce), **PR** the description. Proposals and requests are not in the table; they are [further down](#the-proposals-beside-the-rules).

| # | Where | Statement | |
| --- | --- | --- | --- |
| 1 | H | `7acea82a` is `main`, package 0.14.10 | **Right** |
| 2 | H, PR | Documents only, apart from pull request 40; no engine, form on disk, mark or registration changes | **Right:** one new page of 57 lines, on `main` |
| 3 | H | What the reviewer read; no held-out text opened; no engine or model run | **Not checkable** |
| 4 | H | The user asked to challenge and redesign algorithms where a measured limit requires it | **Not checkable:** a search of the pages found no such words |
| 5 | 1, PR | Both places found for 19 of 67 two-file questions in each finished way of building | **Right:** ways a and b. Way c, which did not finish, has 11 of 67 |
| 6 | 1 | Both places are "required" | **Wrong in part.** The harness asks for both before it says "whole". The question does not need both: [one fact is said in two files](../../ladder/README.md) |
| 7 | 1 | A packer can only choose from what was found | **Right.** But the stage asked for ten results, and a host may ask for 100. So the 19 is no limit for a packer |
| 8 | 1 | The earlier probe on packing took labelled candidates as given | **Right:** [its record](../research-track/independent/2026-12-27-evidence-packing.md) says so |
| 9 | 1 | What the three papers say | **Not checkable** here. The page says that it opened abstracts only |
| 10 | 1 | Purpose-bounded search and evidence packing exist and touch the same question | **Right,** as research pages. [One](2026-12-24-purpose-bounded-evidence-search-answered.md) and [the other](2026-12-27-a-fifteenth-comment-answered.md) are answered. Neither is built |
| 11 | 2 | Scoring of the BM25 family, k1 1.2 and b 0.75 | **Right,** read in the code. They are the engine's values too |
| 12 | 2 | The anchor is the same for every way; pools of 30 and of all; at most ten out; the marks of true facts never reach the scoring | **Right,** read in the code |
| 13 | 2 | 2,000 worlds of 100 rows, one seed, four classes of 500 | **Right** *(toy)* |
| 14 | 2 | True rows hold their word 1 to 4 times, popular distractors often more | **Right** *(toy)*: up to 6 times, up to 5 in the class with one fact |
| 15 | 2 | The table, 16 cells | **Right:** every cell, to the digit *(toy)* |
| 16 | 2, PR | 15 more complete cases in 1,000, which is 1.5 points; none lost in this draw | **Right** *(toy)*. "None lost" is this draw's luck: [below](#is-what-is-printed-a-fair-picture) |
| 17 | 2 | Taking turns over all matching rows adds no complete case | **Right** *(toy)*. In 622 of the 1,000 worlds there was nothing to add: 30 rows or fewer matched |
| 18 | 2 | 824 worlds hold both facts in the first 30; an upper bound | **Right** *(toy)*: 472 and 352 |
| 19 | 2, PR | With the second fact absent, both words show in 497 of 500 answers, in both ways | **Right** *(toy)* |
| 20 | 2 | With overlapping distractors the flag stands in 500 of 500, and all facts in 0 or 7 | **Right** *(toy)* |
| 21 | 2 | A count of words, a gap in scores or a list of matched words cannot certify that a fact is stated | **Right.** Eighteen rules of this kind missed their bar in [S6-T83](../../tasks/S6-T83.md), and our [thirteenth answer](2026-12-26-a-thirteenth-comment-answered.md) says that a result claims a place and a score and no meaning |
| 22 | 2 | Two passages with equal features cannot be told apart by a ranking made of those features | **Right** *(reasoning)* |
| 23 | 2 | Inspections: 27,046 against 28,006, and 28,196 against 30,086 | **Right** *(toy)* |
| 24 | 2 | All rows were scored before, so this compares no time | **Right,** read in the code |
| 25 | 2 | "The negative signal is clear": balancing words is not the missing layer of meaning | **Wrong in part.** True in the toy, where it is built in: a true row differs from a false one in nothing that a score can see. Of the engine it shows nothing |
| 26 | 2 | What the toy leaves out: prose, scope, time, related names, bytes, answers, meaning | **Right** |
| 27 | 3, PR | HYP-10 asks for the reader's ceiling | **Right:** [registered, not run](../research-track/hyp-10-the-readers-ceiling.md). It waits for C0 and for a named person |
| 28 | 3 | The marked places give the reader's ceiling and are no label a product has | **Right:** HYP-10's arm *right* is made so |
| 29 | 3 | Set 1 and C0 are not to be used again once seen | **Right:** [the folder's rule 3](../../../research/README.md#the-rules-for-everything-in-this-folder). Set 1 is not frozen, and C0 is not started |
| 30 | 3 | Incremental storage is the priority | **Right:** the maintainer's word ([S8-T55](../../tasks/S8-T55.md)) |
| 31 | 4 | The program needs no file, network or library | **Right,** read in the code |
| 32 | 4 | It was tested in a hosted V8 | **Not checkable.** The page's figures are those the program gives |

**Right 26, wrong in part 2, wrong 0, stale 0, not checkable 4.** The two that are wrong in part touch the page's reason, not its conclusion: it asks for nothing to be built, and that stands.

## What the 19 of 67 counts

The generator plants [seven kinds](../../ladder/README.md) of questions. The kind `two_files` is "one fact said in two files; both are places". The corpus's own checker refuses a place whose lines do not hold the answer. So:

| | Two-file questions of the stage | What the page needs |
| --- | --- | --- |
| Facts asked for | One | Two or more, different |
| One place found | The question can be answered | It is half answered |
| Both places found | The answer has a second witness | The question can be answered |
| Of 67, at least one place in the first ten | **67** | — |
| Of 67, both in the first ten | **19** | — |

**The harness's words invite the mistake.** It calls an answer with one of the two places "part". At 10 questions a second, 64 answers were "part" and 451 "whole" *(stage)*. For a reader who wants the fact, all 515 held a place that states it.

**We made the same mistake an hour earlier.** [The answer to pull request 40](2026-12-28-pull-request-40-answered.md) called the count right, which it is, and let the words "complete two-source evidence" pass. The words are wrong in the same way.

### Why the second place ranks low

[S9-T28](../../tasks/S9-T28.md) looked into it at 100 MB (rulings 25 and 34, and the Test):

- The question is worded like one of its two lines. The other line says the same fact without the question's verb.
- The lines of that wording about *other* names hold the verb and the common nouns. So they pass above it.
- With the verb left out of the question, a plain BM25 of the tester's lost no second place.

So this is **one fact in other words, outranked by near copies about other names.** It is not a missing second fact. Finding it does not need the question to be cut in parts.

## The toy made again

Written again in Python from the page's program. No JavaScript was run. **All 16 cells of the table agree to the digit, and so does every count in the text:** 15, 824, 497 of 500, 500 of 500 beside 0 and 7, and the four counts of inspections.

**What had to be got right** *(each was turned wrong once, to see)*:

| Detail | Turned wrong |
| --- | --- |
| `>>>` moves zeros in from the left; `<<` keeps 32 bits | Cells change (split, one ranking: 44 for 34) |
| A row's counts are drawn before its length | Cells change (29 for 34) |
| The second draw is made only when the first is under its bound | Cells change (38 for 34) |
| Equal scores go by the drawn key | One cell changes (473 for 472) |
| The logarithm's last bit | **No cell changes,** one step up or one step down |

Signed or unsigned numbers make no difference while 32 bits are kept. That the sort keeps equal rows in order is never needed, since the drawn keys settle every tie.

### What the program counts and the page does not print

*(toy)* "One ranking" is the page's joint top 10. "In turn" takes turns within the first 30, "in turn, all" over every matching row. Rows marked * are counts of ours; the page's program does not make them.

| | One fact | Two, skewed | Two, overlapping | Second missing |
| --- | ---: | ---: | ---: | ---: |
| Cases won / lost, in turn | 0 / 0 | 8 / 0 | 7 / 0 | — |
| Cases won / lost, in turn, all | 0 / 0 | 8 / 0 | 7 / 0 | — |
| Facts there to find | 500 | 1,000 | 1,000 | 500 |
| Facts found, one ranking | 260 | 466 | 0 | 66 |
| Facts found, in turn | 260 | 498 | 133 | 67 |
| Facts found, in turn, all | 260 | 498 | 134 | 67 |
| Single facts won / lost, in turn * | 0 / 0 | 54 / 22 | 133 / 0 | 3 / 2 |
| Rows returned, each way * | 4,990 | 5,000 | 5,000 | 5,000 |
| Of them without a fact, one ranking | 4,730 | 4,534 | 5,000 | 4,934 |
| Of them without a fact, in turn | 4,730 | 4,502 | 4,867 | 4,933 |
| Of them without a fact, in turn, all | 4,730 | 4,502 | 4,866 | 4,933 |
| Worlds with no fact in the ten, one ranking * | 240 | 68 | 500 | 434 |
| Worlds with no fact in the ten, in turn * | 240 | 44 | 374 | 433 |
| "Complete" by words, one ranking / in turn | 500 / 500 | 499 / 500 | 500 / 500 | 497 / 497 |
| Of these false, one ranking / in turn | 240 / 240 | 465 / 458 | 500 / 493 | 497 / 497 |
| Matching rows, mean * | 17.2 | 28.0 | 30.1 | 27.0 |
| Worlds with 30 matching rows or fewer * | 500 | 360 | 262 | 393 |
| All facts, if ten matching rows were drawn blindly * | 306.0 | 64.6 | 55.8 | — |

### Is what is printed a fair picture?

**For its conclusion, yes.** It leaves out nothing that would speak for building the heuristic as a way to complete cases. Five things a reader should know beside it:

- **Taking turns does more for single facts than for whole cases.** Over the two-fact worlds it finds 631 facts where one ranking finds 466, of 2,000. The page prints whole cases only, so it looks weaker than it was.
- **It also loses facts.** Under skewed mentions 22 facts fall out of the ten. No *complete* case was lost, because none of those worlds was complete.
- **"No case lost" belongs to this seed.** With 20 other seeds, each a new 2,000 worlds, taking turns gained 12 to 28 complete cases net (mean 21.7), and in 17 of the 20 it lost one to four. The page's 15 is at the low end.
- **"All candidates" is nearly the same pool.** In 622 of 1,000 worlds 30 rows or fewer match, so the third column repeats the second. For the same reason "the first 30 hold both" says little: 30 is about every row that matches.
- **The rows are built to defeat the score.** True rows hold one of the two words, at most 4 times. Overlapping distractors mostly hold both, up to 6 times. So both ways do worse than a blind draw, in every class with an answer. The page calls the toy "deliberately difficult"; it is more than that. **A ranking that is worse than chance cannot show how much a better way of choosing would bring.**

**The false flag is the strongest result.** Over all 2,000 worlds one ranking showed every asked word in 1,996, and in 1,702 of these a needed fact was not there.

## What the toy can and cannot say of this engine

| | The toy | The stage, and the engine | So |
| --- | --- | --- | --- |
| **What is asked** | One or two facts, each with a word of its own | One fact, said in two files | The toy's two-fact classes have no counterpart in the ladder |
| **How it is planted** | A true row holds one asked word and not the other | Both lines hold the name, the answer and the nouns. One lacks the verb | In the ladder a line that lacks a word still answers |
| **What else holds the words** | 30 of 100 rows share the anchor; most hold an asked word | The name stands in three passages: both places and one distractor. The verb of one question stands in 76 passages of 1,036,061 *(stage)* | The ladder's rare word is far stronger than any in the toy |
| **The anchor** | Hard: a row without it is never ranked | None as such. `search_knowledge` has roots and a path prefix. `find` requires *all* its words | With the name as a hard anchor, three passages would be left, and both places would always be there *(arithmetic)* |
| **Scoring** | BM25 over one field; k1 1.2, b 0.75; rarity from 100 rows | The same formula and values, over the passages the asker may see | Alike in kind |
| **File names** | None | With the field `both` a file's name and folders add to its score ([title field](../../title-field-v1.md)) | Not in the toy |
| **Word forms** | None | Forms of a word are joined in groups | Not in the toy |
| **Results from one file** | A row is a row | With `both`, one passage a file unless `per_file` says more | Two facts in one file can hide each other. The toy cannot show it |
| **Depth** | First 10 of a pool of 30 | The stage reports the first 1, 3 and 10 | [Below](#is-the-second-place-lower-down-or-not-there) |

### Is the second place lower down, or not there?

**At 1 GB nothing published says.** The report has the first ten only.

**At 100 MB it was lower down, each time.** 13 of 20 questions had both places in the first ten. In the other seven the second stood at 13 to 19 ([S9-T28](../../tasks/S9-T28.md), Test). So there the first 30 held both for 20 of 20, where the toy has 824 of 1,000.

**The missing count:** for each of the 67 questions, the rank of the lower of its two places in a list asked deeper than ten, or "not in the list".

| | |
| --- | --- |
| **From a record that exists** | The stage's step `check` asked every question that no label guards once more with 50 results. It kept path, lines, score and a digest of the text for each (`plan_answers` in `check.json` of ways a and b). The records stay on the machine. With the needles' places a small program can count the rank within 50. **No index, no run and no question is needed** |
| **With which tool** | `places_found` in `harness_check.py` takes any depth. The report uses only 1, 3 and 10 |
| **What it must keep apart** | With `both` a file gives its best passage only. So "the file is there with another passage" is a third outcome, beside "found" and "not in the 50" |
| **Where 50 may be too few** | At 1 GB there are up to 66 lines of the better wording about other names, where 100 MB had 19. If they all pass above, the second place stands beyond 50 *(reasoning)*. Then the question must be asked again with 100 results, the most a call gives, on a kept or new index |

It was not made here: this task measures nothing. It would say how a fact in other words is outranked as the corpus grows. It would **not** say how often two different facts are found.

## The proposals beside the rules

| The page asks | Beside the rules here | |
| --- | --- | --- |
| The reader's ceiling first | HYP-10 is place 3 of [the agenda's order](../../../research/agenda.md#7-one-order-of-work), for the same reason | **Agrees** |
| Fresh cases, written independently, marks and size fixed before | Rules 2 and 3 of [the research folder](../../../research/README.md#the-rules-for-everything-in-this-folder) | **Agrees** |
| Set 1 and C0 not used again | The same rules. C0 also takes only trials written down **before its freeze** ([C0](../tasks/C0-held-out-evidence-set.md)). This one is not in its table | **Agrees.** To use C0 it would have to be registered in time |
| Five ways compared, at pools of 20, 50 and 100 | A registration needs one sentence a run can refute, a baseline that can win, a pass mark and a stop mark ([the track](../research-track/README.md#how-a-hypothesis-is-registered)). The page names the baseline and sets no number | **A step is missing.** One main comparison must be named |
| Record postings visited, bytes decoded, the host's memory, tokens, the cost of each grounded answer | [The protocol](../research-track/benchmark-protocol.md) asks for most of it. Postings visited and bytes decoded are not in it, nor in the ladder's report | **Asks more** |
| A host passes typed requirements: entity, relation, value, time, polarity | Kept inside the host: nothing is needed. **Handed to the engine: a word of a contract.** Goals declared by a host were proposed on [24 December](2026-12-24-research-design-extension.md#5-pack-evidence-by-task-coverage-rather-than-score-alone), neither adopted nor refused | **His word,** if the engine is to take them |
| Mark each requirement supported, contradicted or unknown | In a host: its own business. In the engine's answer: a new word of the contract, and a claim on meaning that the engine does not make today | The same |
| One further question for the missing fact, with the same anchors, rights and state of the index | **By a host: possible today,** as a second `search_knowledge` with the same roots and prefix. Rights are set outside the call. The host can compare the generation that each answer names; it cannot hold one fast. **By the engine by itself: a new ability.** Up to eight questions in one call are drawn as [C3](../tasks/C3-several-questions-all-doors.md) and not built | A host: nothing needed. The engine: **his word** |
| A bounded reranker in the host | A host can ask for up to 100 results and order them. A model for it is a download. The one allowed is for HYP-10 only | **His word** for a model |
| No absence claimed unless a complete search proves it | Our pages go further. A complete search by words shows that the *words* are absent, not that the *fact* is, which may stand in other words | **Agrees,** and is a little too generous |
| No new model in Zig; a question for one fact pays nothing more | INV-01 | **Agrees** |
| Stop if the simple ranking does as well | The track's rule that the baseline must be able to win | **Agrees** |

**The smallest honest trial needs nothing from the engine.** A host asks once, asks again for what it misses, and joins the two answers under one limit of bytes.

## What goes to the maintainer

**Nothing.** What is his in the proposals (a word in a contract, a model, a further question asked by the engine) is asked by nobody yet. It would be asked when a host's trial has shown a gain. That the ladder has no question needing two different facts is a matter of a tool and its corpus, and so the orchestrator's; it is named here and not filed.

## What a later trial should take from the page

Offered to it, and binding it in nothing:

1. The reader's ceiling comes first, since better finding is worth nothing to a reader who cannot use it.
2. Its cases need two *different* facts in different files, each marked, which the ladder's two-file questions do not have.
3. "Every word matched" is counted beside "every fact present" and is never used in its place.
4. Cases where the second fact is absent though its words are present belong in it in numbers.
5. Whole cases and single facts are both reported, and what was won and what was lost apart.
6. A blind draw from the same pool stands beside the ways compared, and the pool is much larger than what is returned.
7. For each miss it says whether the fact stood lower in the list, stood in the same file behind another passage, or was not there.
8. The further question is tried in a host first, once, with the same rights and prefix and within the first answer's limit of bytes.

## What this agreement is worth

The toy was copied from the page's own program. That every cell agrees shows that it was copied rightly and that the page prints what its program gives. It shows nothing of the engine. The page and this answer are both written by models.

**Not checked.** The three papers. The stage's raw records: its page, report and tools were read, not its files. That the 50 results kept there are enough for the missing count.

**Least certain.**

- **That the second place of a 1 GB question ranks low for the reason found at 100 MB.** The questions and lines are made by the same rule, but nobody looked at 1 GB.
- **"Up to 66 lines."** It takes one such line for each of the other 66 questions of the stage.
- **The blind draw** is an expected value, worked out from the number of matching rows in each world, and not a run.
