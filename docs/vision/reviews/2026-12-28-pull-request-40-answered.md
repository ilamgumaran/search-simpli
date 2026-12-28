# Pull request 40 answered: an index in units of a bounded size, and the 1 GB stage read again

**Status: Proposed; nothing here is adopted, registered, designed or run.** Written 28 December 2026 for [S8-T58](../../tasks/S8-T58.md) by Claude Opus 5.6. The pull request's two files are taken unchanged, at `bb578ded`: the page on [bounded compaction units](../research-track/independent/2026-12-28-bounded-compaction-units.md), called *the page* here, and ten lines in [the reviewer's register](../research-track/independent/README.md).

**Whose a figure is:** *(page)* is the reviewer's page. *(stage)* was measured in [the ladder's 1 GB stage](../../../benchmarks/ladder/1gb/README.md). *(model)* is the reviewer's byte model on invented sizes, made again here outside the repository. *(arithmetic)* is a plain sum on figures that stand elsewhere. *(reasoning)* is none of these. **No index was built, no load offered and no web page opened for this answer.**

## In short

When one file changes, today's engine writes the whole index again. [HYP-2](../research-track/hyp-2-a-small-delta.md) asks whether a large part that stays and one small part with the changes would do better. Now and then the two must be joined, a **fold**, and that writes the whole large part again. The reviewer asks: could the index be cut into **units**, each with its own large and small part, so that no single fold is large?

| | What was said | Is it right? | What follows |
| --- | --- | --- | --- |
| **The 1 GB stage** | Batches wrote six times what one build wrote. At 100 questions a second almost nothing came in time. Both places of a two-file question were found for 19 of 67 | **Right,** but for two small counts | [The table](#the-statements-one-by-one) |
| **The byte model** | Smaller units write less and fold in smaller pieces, but a question must look in more places | **Right to the last digit,** every cell *(model)* | [The model](#the-byte-model-made-again). Five rows it left out are given |
| **What the model leaves out** | It says so itself | **Kinder than the engine in one large thing:** the list of files already read, which is written whole at each change | [The assumptions](#the-models-assumptions-beside-what-was-measured) |
| **The proposals** | One large and one small part first; units only if that fails a measured limit | **They fit** the rules here. They leave HYP-2's marks alone | [The proposals](#the-proposals-beside-the-rules) |
| **The load sweep** | Offer 10, 20, 30 and 40 questions a second with the newest package | **Cheap:** some six minutes, 11 GB written *(arithmetic)* | One question to the maintainer, [VQ-396](../open-questions.md) |

**Two things found beside the page:**

- **The stage's own record already says about where the HTTP door is full: near 25 questions a second** *(arithmetic, [below](#the-load-sweep))*.
- **Units do little while the list of read files is written whole.** With only that list added to the model, 64 units write about 3 times less than one unit, and not 8 times *(arithmetic on the model, [below](#the-list-of-read-files))*.

## The description, whole

> Docs-only independent research and register update. Main 0.14.10 at 7acea82a. Review of measured 1 GB stage: 1.87 GB bulk vs 11.16 GB batched writes, service saturates before 100 offered/s and complete two-source evidence only 19/67 distinct needles. Do not mistake canonical/at-least-one checks for complete evidence.
>
> A cost-only invented model of 100,000 files, 20,000 edits compares one base+delta to bounded range/stripe units, explicitly includes end drain. Smaller units reduce the largest fold, but can multiply query fan-out and still incur substantial write amplification. No winner or format decision. Recommendations: keep HYP-2 as the first slice, compare actual section costs and maintenance caps, only extend to multiple units when the simple approach fails the measured budget; preserve global/scoped exact ranking and rights, stable citations and crash consistency. Reproduce the byte model and review at Thursday's design alongside S8-T55. Recheck a compact 1 GB saturation sweep with 0.14.10 using same corpus rather than interpreting 100/s failure as supported. No new benchmark/model/held-out run or runtime change.

## The statements, one by one

**H** is the page's head, **1** to **5** its sections, **PR** the description, **R** the ten lines of the register. Proposals, requests and rules for a design are not in the table.

| # | Where | Statement | |
| --- | --- | --- | --- |
| 1 | H, PR | `7acea82a` is `main`, package 0.14.10 | **Right** |
| 2 | H, PR | Documents only: no engine, form on disk, mark or release changes | **Right:** one new page of 63 lines, ten lines added to the register |
| 3 | H | What the reviewer read; no held-out row was opened | **Not checkable** |
| 4 | 1 | The stage's engine was built from `f352e04f` and is not 0.14.10 | **Right:** package 0.14.8 |
| 5 | 1 | 1 billion eligible bytes in 73,773 files | **Wrong in part.** The eligible files are 73,772. The count 73,773 holds one empty control file. The stage's page warns of it |
| 6 | 1 | 1.036 million passages | **Right:** 1,036,061 |
| 7 | 1, PR | One build: 24.9 s, 5,789 MiB, 1.872 GB written | **Right** |
| 8 | 1, PR | Eight batches: 49.2 s, 2,646 MiB for engine and host together, 11.162 GB written | **Right.** The seconds are the batches' own; the whole step took 98.0 |
| 9 | 1 | That is 5.96 times the bytes of the one build | **Right:** 5.963 *(arithmetic)* |
| 10 | 1 | The folder command at its default limit stood still with 33,397 files owed | **Right** |
| 11 | 1 | One machine, with other load; no 10 GB run | **Right.** No other gated work ran, but the load average was 17.40 when the batches began, from a cause not recorded |
| 12 | 1, PR | The first failure by size is in answering, before 100 a second | **Right.** At 100 MB the same load was answered 100 % in time ([S9-T28](../../tasks/S9-T28.md)). The folder command at its default limit is a second failure that first shows at this size |
| 13 | 1 | At 10 a second: 600 in time, 451 whole, 75.17 %; 451 of 515 is 87.57 %; 85 with no answer expected | **Right.** The other 64 are "part" |
| 14 | 1 | At 100 a second: 8 of 6,000 in time, 5 whole, 4,352 never sent | **Right** |
| 15 | 1 | Four library threads at 100 a second: none in time | **Right:** 0 of 2,000; 1,979 late, 21 never sent |
| 16 | 1 | 0.14.9 and 0.14.10 make some first questions and some scoring cheaper | **Wrong in part.** So for 0.14.9. In 0.14.10 scoring is cheaper for `content` and `find`. The stage asks `both`, where scoring gains nothing. There whole questions are 6 to 24 % shorter because one check no longer reads whole lists ([S6-T90](../../tasks/S6-T90.md)) |
| 17 | 1 | Neither was measured with that load | **Right:** no record of one is here |
| 18 | 1, PR | Both places in the first ten: 202 of 729 answers, 19 of 67 questions in each full way of building | **Right** |
| 19 | 1, PR | The mended gate asks for at least one place, not for both | **Right** |
| 20 | 1, PR | The check of citations is not equality to the byte, and no proof of a model's answer | **Right.** The report says the first itself |
| 21 | 1 | Not measured: what MCP replies mean, updates, a reader held open, memory pressure | **Right** |
| 22 | 1 | There are three cells at 100 a second | **Wrong in part.** The table has three rows. Two are at 100 a second, one at 10 |
| 23 | 1 | The vision links the maintainer's statement and the agenda | **Right:** [its front page](../README.md) |
| 24 | 1 | There are AG-1 and AG-6 | **Right:** [the agenda](../../../research/agenda.md) has them at places 3 and 4 |
| 25 | 2 | HYP-2 spares unrelated bytes at an ordinary change; its fold is still a rewrite of the whole base | **Right.** HYP-2 says so: about 17 times in 1,000 changes at the phone's shape |
| 26 | 2 | HYP-2 cites geometric partitioning, Icing and exact corrections of counts | **Right** |
| 27 | 2 | What the pages on Lucene and RocksDB say | **Not checkable** here |
| 28 | 3 | The first lists of several units can be joined; a second cap set too early breaks that | **Right:** SPEC-MERGE-04 and SPEC-MERGE-07 ([merging](../spec/07-merging.md)) |
| 29 | 3 | The earlier record has the methods for exact counts, titles, file names and word forms among them | **Wrong in part.** [The record](../research-track/independent/2026-12-27-delta-statistics.md) has counts for groups of files. Of titles, names and grouped words it says that they "deserve separate" comparisons. They are open ([the inventory](2026-12-27-two-comments-on-the-100-gb-plan-answered.md#the-inventory-for-the-design), rows 5 and 6) |
| 30 | 3 | A question may have to look in every unit and every small part; a bound on bytes does not bound that | **Right** *(reasoning)*; [small writes](../design/small-writes.md#what-a-search-pays) says it of segments |
| 31 | 4 | The sizes: 10 to 67 KB, 2,962,826,893 bytes in all, median 25,239 | **Right** *(model)*: 10,240 to 67,581 |
| 32 | 4 | Changed bytes: 589,338,192 and 591,799,379 | **Right** *(model)* |
| 33 | 4, PR | The text says what the program does: the fold's rule, the marks, the cost of a publish, the drain at the end, stripes by remainder | **Right,** read in the code |
| 34 | 4 | The table, nine rows | **Right:** every cell, to the digit *(model)* |
| 35 | 4 | The row without a fold still owes 2.964 GB | **Right** *(model)* |
| 36 | 4 | 64 stripes write 57.55 and 28.21 "source-equivalent changed bytes per changed encoded byte" | **Wrong in part.** The numbers are right. They are bytes *written* for each changed byte *of the index*. For each byte of text they would be about 108 and 53 *(arithmetic, at the stage's 1.871)* |
| 37 | 4 | The design's target is ten times | **Right:** "under 10" in [small writes](../design/small-writes.md). Whether that is the right target is [VQ-343](../open-questions.md) |
| 38 | 4 | What the model leaves out | **Right.** The largest of these is [below](#the-list-of-read-files) |
| 39 | 4 | Lookups for a word rise from 2 to 128, up to 64 times | **Right,** as the worst case |
| 40 | 5 | S8-T55 asked for a scratch proof of one base and one small part | **Wrong in part.** The reviewer's own comment asked for it. [S8-T55](../../tasks/S8-T55.md) keeps and answers that comment, and asks for nothing |
| 41 | 5 | HYP-2 has marks at 1,700 files | **Right** |
| 42 | 5 | 1 and 10 GB are approved; 25 and 100 GB are not for today's writer | **Right:** the maintainer's "go to 10 GB and stop", and the forecast of [S8-T50](../../tasks/S8-T50.md). When 10 GB runs is [VQ-395](../open-questions.md) |
| 43 | PR | No benchmark, model or held-out run was made | **Not checkable.** None is on the page beyond the byte model |
| 44 | R | The maintainer put incremental updates before a better whole rewrite (comment 8136283436) | **Wrong in part.** The priority is his own word. The "before" stands in the reviewer's comment and not in his words ([S8-T55](../../tasks/S8-T55.md)) |
| 45 | R | Pull request 39 is merged; 100 MB and 1 GB are measured | **Right:** `2523f0ff`, `fe06a5d3`, `50316238` |
| 46 | R | 11.16 GB against 1.87 GB; the door is full at 100 a second | **Right** |
| 47 | R | The page on units covers small writes **and** a bounded first build | **Wrong in part.** Its model leaves the first build out, and says so. The page names sorted runs once, as something to compare with |
| 48 | R | HYP-10 is there | **Right:** [registered, not run](../research-track/hyp-10-the-readers-ceiling.md) |
| 49 | R | Pull request 38 is merged; both probes were made again; 34,137 pages agree under stated conditions | **Right:** `4a4c6bb0`, [the answer](2026-12-27-pull-request-38-answered.md) |
| 50 | R | The agenda and the restated vision are linked | **Right:** both links lead there |

**Right 39, wrong in part 8, wrong 0, stale 0, not checkable 3.** None of the eight touches the page's conclusion.

## The byte model made again

Written again in Python from the page's program: the same generator with JavaScript's signed and unsigned shifts, the same order of draws, the same rounding down. No JavaScript was run. **All 45 cells of the page's table agree to the last digit printed,** and so do the figures in its text. GB and MB are decimal.

**A last bit cannot matter.** The one step where two languages may differ is the power of two. Worked out again with 50 digits, all 100,000 sizes come out the same, and the nearest any of them comes to a whole number is 0.00001. A last bit there is about a million times smaller.

**All fourteen rows** *(model)*. The five in bold are not in the page's table.

| Trace | Units | Folds before the drain | GB written, drain and all | Largest fold, MB | Small parts at their peak, MB | Lookups, worst case | Bytes written for each changed byte |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| uniform | 1 | 48 | 267.631 | 2962.843 | 12.229 | 2 | 454.12 |
| uniform | 4 range | 94 | 133.390 | 745.250 | 22.223 | 8 | 226.34 |
| **uniform** | **4 stripe** | **93** | **133.164** | **743.179** | **23.040** | **8** | **225.96** |
| uniform | 16 range | 180 | 66.739 | 188.060 | 43.077 | 32 | 113.24 |
| **uniform** | **16 stripe** | **181** | **67.044** | **187.156** | **39.931** | **32** | **113.76** |
| uniform | 64 range | 344 | 34.039 | 47.590 | 75.537 | 128 | 57.76 |
| **uniform** | **64 stripe** | **341** | **33.917** | **48.047** | **69.897** | **128** | **57.55** |
| hot | 1 | 38 | 246.627 | 2962.843 | 12.228 | 2 | 416.74 |
| **hot** | **4 range** | **86** | **130.590** | **745.250** | **23.931** | **8** | **220.67** |
| hot | 4 stripe | 51 | 114.195 | 743.179 | 23.495 | 8 | 192.96 |
| **hot** | **16 range** | **173** | **65.894** | **188.060** | **29.754** | **32** | **111.35** |
| hot | 16 stripe | 15 | 50.038 | 187.156 | 42.711 | 32 | 84.55 |
| hot | 64 range | 353 | 34.466 | 47.590 | 29.499 | 128 | 58.24 |
| hot | 64 stripe | 0 | 16.692 | 48.047 | 57.825 | 128 | 28.21 |

**Are the nine a fair picture?**

- **For uniform changes, yes.** Range and stripe differ by at most half a per cent in bytes written.
- **For the hot trace, not quite.** At 4 and at 16 units the table shows only the stripes, the better of the two. The ranges it leaves out write 14 and 32 % more. So a reader may take for the gain of *units* what is partly the gain of *stripes*. At 64 units both are shown.
- **The text leans on a missing row.** Its 57.55 belongs to 64 stripes under uniform changes.

**What the fourteen say together** *(model)*:

- **Four times the units halve the bytes written, cut the largest fold to a quarter, and make four times the lookups.** So it goes at each step under uniform changes. It follows from the fold's rule.
- **The 64 hot stripes never fold because the trace touches few files.** It touches 1,989 different files in all, about 31 for each stripe. A small part keeps only the newest copy of each, and so never reaches its limit. That is a property of the trace, whose hot files have the numbers 0 to 999 and fall evenly on the stripes.

## The model's assumptions beside what was measured

| | The model | Measured or drawn here | The model is |
| --- | --- | --- | --- |
| **Index bytes a file** | 29.6 KB on average, 100,000 files | 25.4 KB *(stage: 1.871 GB over 73,772 files)*. HYP-2's model has 2.9 KB, the phone's shape | Near the stage. Ten times the phone |
| **A publish** | 16 KiB, 32 bytes a unit, 64 bytes | Every section is written whole. Batches 2 to 8 wrote 2.359 bytes for each byte of text held *(stage)* | **Not today's engine,** and it does not claim to be. See [the list of read files](#the-list-of-read-files) |
| **The list of read files** | Nothing | 36 bytes a file where the text is kept, else 76 and its path ([form 3](../../state-section-format-v3.md)). Whole at every change in every form drawn ([S8-T55](../../tasks/S8-T55.md)) | **Much kinder** |
| **A mark for a replaced file** | 16 bytes | One bit for each passage, written whole ([drawn](../design/small-writes.md#on-disk)): some 130 KB for the stage's index *(arithmetic)* | Kinder, by little beside 13 MB a change |
| **Corrections of counts** | Nothing | An entry for each different word of the removed passages. A file of the stage has about 1,800 postings in 14 passages, so up to 1,800 entries of at least two bytes *(arithmetic)* | **Kinder.** HYP-2's step 2c is to measure it |
| **A fold** | The unit's bytes, once | One build wrote its index once *(stage: 1.0004)*. A batch joined to an index wrote 1.26 times the new one, scratch and all *(stage, batches 2 to 8)* | Right for a fold made like a build; a quarter too kind for one made like today's update |
| **When to fold** | The square root of 2 × unit × median change, in bytes | HYP-2's rule: about √(2·N·k) files, here 447 | The same rule. In bytes it comes to about 413 files, since the median stands in place of the mean |
| **HYP-2's marks** | None are touched | 5 times fewer text bytes at **1,700** files, stop under 3 | It says nothing on them: 100,000 files, invented sizes, no corrections |
| **Worst lookups for a word** | 2 to 128 | [Below](#lookups-are-not-the-main-cost-of-a-long-question) | **Harsher** for long questions, about right for short ones |
| **Size of a file** | The same after each change | Files grow and shrink | Kinder |

### The list of read files

The engine keeps a record of each file it has read. Every change writes that list whole, and no page draws it otherwise. For 100,000 files whose text is kept it is at least 3.6 MB. Over 20,000 changes that makes 72 GB *(arithmetic)*.

| Uniform, range | The model, GB | With the list, GB |
| --- | ---: | ---: |
| 1 unit | 267.6 | 339.6 |
| 64 units | 34.0 | 106.0 |
| **One unit writes more by** | **7.9 times** | **3.2 times** |

At 64 units the list alone (3.6 MB a change) is twice what the model writes for everything else (1.7 MB). **So the list comes before the units.** It is the third of the largest open things of S8-T55's inventory.

### Lookups are not the main cost of a long question

At a million passages, a whole question in `both` spent about 62 % of its time reading lists and 23 % scoring, before 0.14.10 took part of the reading out ([S6-T90](../../tasks/S6-T90.md)). Cutting an index into units does not make those lists longer *(reasoning)*.

A whole question for one word in one file took 0.05 ms in `both` *(stage)*. If each of 128 parts cost as much as that, it would be 6.4 ms *(arithmetic, a careful upper guess)*. That is a fraction of a long question's 15 to 35 ms, and more than a hundred times a short one's.

**So many units would hurt the short, rare questions most.** The model cannot see that, nor what each part needs at its first use, nor what more parts do to the cache of decoded lists.

### What the model cannot say

Whether answers stay equal; time; memory, at a fold above all; how a crash ends; what a reader held open keeps on the disk; anything about labels, renames, removals or files that wait. The page says most of this itself.

## The proposals beside the rules

| The page asks | Beside the rules here |
| --- | --- |
| One large and one small part first, HYP-2's marks unchanged | **Agrees.** After a first run no mark may move, and these stay |
| A scratch proof as the design's first step on Thursday | **A different order.** HYP-2 puts the model with real sizes and corrections first (2a, 2c, 2d) and a prototype last. The start on Thursday, 31 December, is the maintainer's word |
| Units as a later, separate test | **Agrees,** as an experiment that is not registered. To count, it needs [a page of its own](../research-track/README.md#how-a-hypothesis-is-registered): one sentence a run can refute, a baseline that can win, two marks. The page sets no number |
| Real section sizes from 100 MB and 1 GB | **Agrees** with HYP-2's 2a |
| Equal answers after **every** change | **Asks more** than HYP-2, which compares after 1,000. S8-T55 found the same in the comment before |
| Stop at the first different answer; stop if two parts are enough | **Agrees.** One unequal answer refutes HYP-2 |
| Workload and stops fixed before a counted run | **Agrees:** it is the track's rule |
| Compare with FTS5, eight segments, sorted runs | **Agrees** for the first two. Sorted runs are AG-6 of the agenda and have no task |
| Refuse openly when a limit cannot be held | **Needs his word:** a new refusal is a word of the contract |
| Units on the disk at all | **Needs his word:** a form on disk (VD-08, VQ-28). It is also a third shape beside the two of [VQ-343](../open-questions.md) |
| No 25 or 100 GB on today's writer | **Agrees** with "go to 10 GB and stop" |
| Its byte model as evidence for a design | **One step is missing.** A program whose figure is used lies in the repository with a test. This one lies in the page |
| The register's order of priorities | **The reviewer's own,** and it says so. It sets nothing for the project |

## The load sweep

The page recommends the 1 GB corpus again with package 0.14.10, at 10, 20, 30 and 40 questions a second, with the same questions and the same deadline of 0.25 s.

### What the stage's record says already

- **The HTTP door is full near 25 a second.** At 100 a second it answered 1,648 questions. It was given 60 seconds of questions and 5 more to end: 25 a second, 39 ms each *(arithmetic)*. The queue holds 256 questions, which take 10.1 s at that rate. The median wait was 10.2 s, so the two agree.
- **The library, with four threads on one handle, is full near 79 a second.** It answered 1,979 in 25 seconds *(arithmetic)*.

So with the stage's package one would expect the door to hold 10 and 20 a second and to fail at 30 and 40. Questions in 0.14.10 are 6 to 24 % shorter. That may bring 30 to the edge *(reasoning, not a result)*.

### What it would take

| | |
| --- | --- |
| **The tool** | `harness_stage.py`, as it is. The rates are a setting of its first step: `--rates 10 20 30 40` |
| **There already** | The corpus, with its manifest and 469 questions. The step finds it and does not make it again |
| **To be made** | The engine of 0.14.10 in ReleaseFast; **a new run and a new index.** A run is bound to the engine it was set up with, and a step is not run twice, so the stage's own runs cannot be used |
| **The way** | Way a, as in the stage: only it holds labels |
| **Time** | Corpus and check of it 3 s, build 98 s, load about 270 s (four times 60 s, 20 s for the library, and what the stage's step took beside). **Some six minutes** *(arithmetic on the stage's steps)*. With the step `check`, seven more |
| **Written** | About 11.2 GB, under the ladder's scratch root and nowhere else. At most about 5.1 GB more on the disk at once |
| **Beside his limits** | 1 TB written in all, of which the stage used 22.6 GB; 100 GB at once, of which it used under 10 |
| **The report** | One of its own. The tool refuses to put runs of two engines into one report. Without `check` and way b it says "correctness: not judged", though every answer of the load is judged |

**The same questions?** The first rate uses the stage's own schedule, question for question. So the row at 10 a second would compare the two packages directly. The other rates draw the same 469 questions in an order of their own. The library is asked at the last rate only, 40.

### What it could and could not show

| It could show | It could not show |
| --- | --- |
| Between which two rates the door stops answering in time | A spread, from one run |
| What 0.14.10 changed at 10 a second through the door | **More complete evidence.** Without an error the answers are the same at every rate, so a two-file question is found whole as often as before. That needs another ranking or packing, not another load |
| That four threads in the library hold 40 a second, or not | Anything on units, updates during a load, a phone, or real text |
| A yardstick for a design that must not make questions slower | A "highest rate at which all is whole": at 10 a second only 75.17 % of all offers *can* be counted whole with today's answers. "In time" and "whole" must be read apart, as the report has them |

## What goes to the maintainer

| | The question | Recommended |
| --- | --- | --- |
| [VQ-396](../open-questions.md) | Is the 1 GB load offered again at 10, 20, 30 and 40 a second, with package 0.14.10? | **Yes, once,** in a quiet window, before the design of Thursday fixes a limit for a question's time. Nothing waits for it |

**No second question.** The form on disk, the number of parts and the time of the 10 GB stage are his and are asked already (VD-08, VQ-28, VQ-343, VQ-395).

## What Thursday's design should take from the page

Offered to it, and binding it in nothing:

1. One large and one small part come first, and units only when a measured limit fails.
2. Every figure of bytes counts the folds still owed at the end.
3. The list of files already read needs a small part of its own before units are worth much.
4. In the model four times the units halve the writing, quarter the largest fold and make four times the lookups.
5. A limit for a fold is given in bytes, and apart for what it writes, its scratch, its memory and what old readers keep.
6. Whether files go to units by range or by stripe matters only where changes gather on few files, so it is tried on such a load and not assumed.
7. Exact counts, titles, file names and word forms over two parts are still open, and more units make none of them easier.
8. Short, rare questions are timed by themselves, since they pay most for each further part.

## What this agreement is worth

The model was copied from the page's own program. That every cell agrees shows it was copied rightly and that the page prints what its program gives. It does not show that the engine would behave so. The page and this answer are both written by models.

**Not checked.** The pages on Lucene and RocksDB. The stage's raw records: its page and report were read, not its files. That the sweep's command works with these rates was read in the code and not tried.

**Least certain.**

- **The two rates at which the doors are full.** They rest on the longest time in which the tool still sends questions, 5 seconds after the last is due.
- **The sum with the list of read files.** It takes 36 bytes a file and today's habit of writing the list whole. A design may change both.
- **128 times the cost of a small question** as an upper guess for lookups. Nobody has timed an index in parts.
