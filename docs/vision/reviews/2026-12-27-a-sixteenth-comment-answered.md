# A sixteenth comment and pull request 37 answered: exact word counts over a small changing part, and a register of the reviewer's own research

**Status: Proposed; nothing here is adopted, and nothing is registered.** Written 27 December 2026 for [S8-T45](../../tasks/S8-T45.md) by Claude Opus 5.6. The comment stands [on pull request 36](https://github.com/ilamgumaran/search-simpli/pull/36#issuecomment-8132561981). Pull request 37's three pages are taken unchanged: [the register](../research-track/independent/README.md), [the statistics record](../research-track/independent/2026-12-27-delta-statistics.md), [the packing record](../research-track/independent/2026-12-27-evidence-packing.md).

**Whose a figure is:** *(comment)* is the comment's. *(page)* stands on a page of this repository. *(worked again)* was run here on invented records, outside the repository. *(arithmetic)* is worked out here. *(code)* was read in the source. *(reasoning)* is none of these.

**Two files are named without a link,** because they are on their own branches: S6-T88 (word counts kept on an open index) and S8-T44 (the maintainer's decisions of 27 December, and a research folder).

## In short

A search weighs a word by how many passages hold it. When one file changes, that count changes. Today a change writes the whole index anew. [HYP-2](../research-track/hyp-2-a-small-delta.md) asks whether a large part that never changes (the *base*) and a small part with the recent changes (the *delta*) would write less. Then the counts must be put right for the passages that were replaced. The reviewer compares two exact ways:

- **Eager:** at each change, take the old passage's words off the counts and add the new one's.
- **Lazy:** at a change, only mark the old passage as gone. Count a word when somebody asks for it, leaving out what is marked, and keep that count until the next change.

| | What was said | Is it right? | What follows, and where |
| --- | --- | --- | --- |
| **The model** | Both ways give the same counts as a fresh count, in 15,240 of 15,240 rows | **Right** *(worked again)*, every figure | Nothing in the engine |
| **Which is cheaper** | Eager touches far fewer entries, *if* the old passage's words are at hand | **Right for this model.** Lazy looks at 40 times as many | Eager stays the way to beat |
| **What to do next** | Three requests: a wider model; real sizes; HYP-2's marks unchanged | **Sound.** Most of it is HYP-2's own first step | [Each answered below](#the-three-requests). One next task is named, and not done here |
| **The register** | Three pages for the reviewer's own research | **Taken unchanged.** 53 statements are right, 3 are wrong in part, 7 have gone stale, 7 cannot be checked here | [The table](#the-statements-one-by-one) |

**Three things we found beside the comment:**

- **The lazy way would charge every caller, also one who may see everything.** Today such a caller's count is one number read from the dictionary *(code)*. With marks and no stored correction, that number is too high, and the word's list must be read.
- **What lazy could save is the stored corrections, and nobody has measured those.** HYP-2's step 2c does. If they are small, lazy has little left to save.
- **The model never folds the delta into the base.** At its end 45 % of the base is marked. HYP-2's own rule would fold at about 58 changed files. So the model's later steps are not the case HYP-2 asks about.

**What stays the maintainer's:** nothing new. No open question is added ([why](#no-new-question)).

## The two models made again

Both were written again in Python from the pages, with the same 32-bit arithmetic, and run in a scratch folder. No JavaScript was run.

### The statistics model

**Every count agrees** *(worked again)*.

| Count | The pages | Here |
| --- | ---: | ---: |
| Entries in the base's lists | 48,432 | 48,432 |
| Rows compared; of them wrong | 15,240; 0 | 15,240; 0 |
| Comparisons over the 16 sets of groups; wrong | 80,000; 0 | 80,000; 0 |
| Comparisons of passages and length by group; wrong | 1,000; 0 | 1,000; 0 |
| The planted fault (a count kept over changes) is wrong | 4,280 | 4,280 |
| Files in the delta at the end; base files marked | 573; 762 | 573; 762 |
| Most rows kept at once | 512 | 512 |

| Entries looked at | Lazy | Whole recount at each change | Eager | Agree? |
| --- | ---: | ---: | ---: | --- |
| Hot (3,200 asked) | 478,149 | 20,999,538 | 19,710 | all three |
| Mixed (1,600) | 185,056 | 23,694,110 | 18,932 | all three |
| Wide (200, and 20 full profiles) | 1,291,393 | 12,696,443 | 9,622 | all three |
| Total | 1,954,598 | 57,390,091 | 48,264 | all three |

My program checks the lazy and the eager counts apart, against a count of its own; neither was wrong once. With a fault planted (a file added again takes its old mark away) the lazy count is wrong in 14,717 rows, so the check can fail. With five other seeds there is no wrong count either, and lazy again looks at about 40 times as many entries as eager.

**What the figures hide** *(worked again; arithmetic)*:

| | |
| --- | --- |
| **Two thirds of the lazy work is the 20 full profiles** | 1,266,337 of 1,954,598. Without them lazy looks at 14 times as many entries as eager, not 40 |
| **For one change** | Eager 47 to 49 entries. Lazy about 1,195 in the hot part and 463 in the mixed part |
| **The planted fault: "4,280 of 5,000"** | In 501 of the 5,000 nothing had been kept yet, so the fault could not show. It is 4,280 of 4,499, or 95 % |
| **Passages and length by group** | The model corrects them eagerly in every arm. The lazy way has no way of its own for them. It needs one: a file's group and length, but not its words |
| **No fold** | HYP-2's rule folds at √(2 × 1,700 × 1), about 58 files. The model ends with 573 |

### The packing model

**Every count agrees** *(worked again, a second time in this repository after [S8-T43](../../tasks/S8-T43.md))*.

| Slots filled (complete packets), 1,000 cases each | Fill in order | Fill, skipping what adds nothing | Greedy | Exact table |
| --- | --- | --- | --- | --- |
| Many copies | 1,173 (0) | 3,310 (3) | 3,731 (10) | 3,753 (10) |
| Mixed | 3,305 (11) | 3,884 (56) | 4,753 (194) | 4,798 (213) |

1,000 of 1,000 equal the best subset. All 6,000 packets fit. At most 64 states, 88.7865 steps on average. The table beats greedy in 67 of 2,000. The page's figures are all here. The 3 and 56 are mine.

## The statements, one by one

**C** is the comment, **R** the register, **D** the statistics record, **P** the packing record, **PR** the pull request's description. *Stale* means: true when written, and moved since by no fault of the writer.

| # | Where | Statement | |
| --- | --- | --- | --- |
| 1 | C, R, D | `94814fea` is `main` as it was read | **Right** |
| 2 | C, R, P, PR | S8-T43 made the packing model again, and added a fill that uses the labels and a random order | **Right** |
| 3 | C | The packing model shows the optimiser only; nothing shows slots to beat the 18 rules on real requests | **Right:** S8-T43 says the same |
| 4 | C | [S6-T85](../../tasks/S6-T85.md) and [S6-T87](../../tasks/S6-T87.md) strengthen tests | **Right.** Tests only, both merged |
| 5 | C | S6-T88's kept counts take the first scoped question from 28.7 to 8.6 ms and from 194 to 60 | **Right:** its Report, for one who sees a part, at 15,000 and 100,000 files, on a Mac |
| 6 | C | No claim for a phone follows | **Right** |
| 7 | C | Ruling 18 of S6-T88 limits what is kept | **Right:** never more than today's whole table |
| 8 | C | S6-T81's copy saves 7.4 to 21.9 % on "relevant bases" | **Right** for natural-like, accented and Tamil-like text. **Left out:** 4.6 to 5.7 % on term-heavy text |
| 9 | C, D | It helps only where every new path sorts after the last old one | **Right** ([S6-T81](../../tasks/S6-T81.md), rulings 11 and 12); also, no old file may be removed or read again |
| 10 | C, D | HYP-2 is registered: one base that never changes, one small delta written whole | **Right** |
| 11 | C, D | HYP-2's first model leaves out corrections, state and overhead | **Right;** also the waiting list |
| 12 | C, D | [G2](../tasks/G2-removal-marks.md) leaves open where a removed passage's words come from if its text is not kept | **Right** |
| 13 | C | Section kind 17 with corrections is a proposal | **Right** ([small writes](../design/small-writes.md#on-disk)) |
| 14 | C, D | HYP-2's marks: 5 times fewer text bytes, equal answers, the crash oracle; under 3 refutes | **Right** |
| 15 | C, D | HYP-2 has parts 2a and 2c | **Right** |
| 16 | C | The form on disk is the maintainer's | **Right** |
| 17 | C, D | A group's count is the largest among its words, not the sum | **Right** *(code: `fuzzy.zig`)* and [the design](../design/plan-and-scoring.md) |
| 18 | C | A word with no visible passage stays out of the widening today | **Right** *(code)* |
| 19 | C, D | The counts are equal by a disjoint union, and by induction | **Right.** Each live file stands in one part, once |
| 20 | C, D | Equal counts do not prove equal ranking | **Right** |
| 21 | C, D | The lists hold 48,432 entries | **Right** |
| 22 | C, D | 15,240, 80,000 and 1,000 comparisons, none wrong | **Right** |
| 23 | C, D | The planted fault is wrong in 4,280 of 5,000 | **Right;** see the note on 4,499 above |
| 24 | C, D | 573 and 762 at the end; at most 512 rows | **Right** |
| 25 | C, D | The table of work, all twelve figures | **Right** |
| 26 | C, D | The whole recount overstates what eager costs | **Right:** 1,189 times eager's entries |
| 27 | C, D | Eager is cheaper if the old words are at hand | **Right,** in counted entries |
| 28 | C | The paragraph gives the figures again | **Right.** It says what the code on the page does |
| 29 | C, D | There is an invented corpus of the phone's shape | **Right:** `scripts/gen_phone_shape.py` |
| 30 | R | HYP-2 is not decided | **Right** |
| 31 | R | 6 of 7 pairs fall together under the long list | **Right** ([the fourteenth answer](2026-12-27-a-fourteenth-comment-answered.md)) |
| 32 | R | A gain on generated text alone does not justify dropping small words | **Right:** [S8-T42](../../tasks/S8-T42.md) and VQ-384 say so |
| 33 | R | Four layers taught by the files failed their gates | **Right** ([HYP-8](../research-track/hyp-8-a-small-layer-of-meaning.md)) |
| 34 | R | The Tamil result of joining by beginnings is a signal, not a win | **Right:** +0.0411, and it misses the mark of harm |
| 35 | R | Likeness of company accepts opposites | **Right** ([the twelfth answer](2026-12-26-a-twelfth-comment-answered.md)) |
| 36 | R | The small published models help when joined by place, with no clear gain on commerce | **Right** ([S8-T40](../../tasks/S8-T40.md)) |
| 37 | R | Their stored entries can be much larger than their weights | **Right:** 160.6 MB against 0.85 on the commerce set |
| 38 | R | The proved stop is safe under its bounds; a general saving is not shown | **Right** ([HYP-5](../research-track/hyp-5-a-stop-that-is-proved.md)) |
| 39 | R | The costly grids wait | **Right:** [VQ-373 and VQ-375](../open-questions.md) are open |
| 40 | R | The five links to comments lead to what they name | **Right,** held against our kept copies of comments 3, 10, 12 and 14 |
| 41 | D | S6-T81's copy gives the same bytes | **Right:** 48 of 48 combinations |
| 42 | D | S6-T88 counts on demand on an index that does not change | **Right** |
| 43 | P | `81cda767` was the baseline | **Right** |
| 44 | P | S6-T82 saw the neighbours after its figures | **Right:** "a candidate, not a result" ([S6-T82](../../tasks/S6-T82.md)) |
| 45 | P | S6-T83's eighteen rules missed the gate | **Right** ([S6-T83](../../tasks/S6-T83.md)) |
| 46 | P | New are the labels for each candidate and an exact solver | **Right** |
| 47 | P | The proof, the steps and the states | **Right,** for costs that add. The slots need not be independent |
| 48 | P | The example at a limit of 8 | **Right** |
| 49 | P | The table of results; 1,000 of 1,000; 6,000; 64; 88.7865; 67 | **Right** |
| 50 | P | 3,310 and 3,884 against 3,731 and 4,753 | **Right** |
| 51 | P | Being exact adds little here | **Right** |
| 52 | P | At most 16,384 steps for 8 slots and 64 passages | **Right** |
| 53 | PR | Three new pages; no engine file, contract, test, default or older research page changes | **Right** |
| 54 | P | "**The design** already holds host-declared goals, states and a greedy choice" | **Wrong in part.** They stand in [an outside reading of 24 December](2026-12-24-research-design-extension.md#5-pack-evidence-by-task-coverage-rather-than-score-alone), neither adopted nor refused. [Our design](../design/evidence.md#alternatives-refused) has several questions in one call, fills in order, and refused the best filling |
| 55 | P | A random order "improves naive fill" | **Wrong in part.** With many copies it doubles the fill (1,173 to 2,330). In the mixed half it does not: 3,305 to 3,282 |
| 56 | C | HYP-2 "already cites these topics" | **Wrong in part.** It cites the paper on deletes. The paper on rights is on [another page](../research-track/sources-4-stopping-and-sufficiency.md). What HYP-2 cites of those two authors is a report on when to clean up |
| 57 | C | S6-T86 and S6-T88 wait for the maintainer | **Stale.** He said yes on 27 December. [S6-T86](../../tasks/S6-T86.md) is merged as 0.14.7, and the class S6-T88 names is accepted |
| 58 | D | S6-T86 is work in progress | **Stale,** the same. S6-T88 is still on its branch |
| 59 | C | "no ... request to bypass pending T86/88 rulings" | **Stale,** the same. None is pending there |
| 60 | C | Agrees with VQ-385 (b) *if* VD-84 and authors are there | **Stale.** He said yes to both; S8-T44 is to record it |
| 61 | R | The packing question waits for VQ-385 and VD-84 | **Stale,** the same. The set itself is not written |
| 62 | R | The question on small words waits for VQ-384 | **Stale.** He said yes to (b). Its trial has not been run |
| 63 | PR | The statistics model waits to be made again | **Stale:** done above |
| 64 | C, D | What the paper on deletes says, and on which pages | **Not checkable** here. Our page on sources read a large part of it and says the same of deletes |
| 65 | C, D | What the paper on rights says | **Not checkable** here. Two of our pages read parts of it and agree |
| 66 | P | What the 1999 paper says | **Not checkable** here |
| 67 | P | What the ACL 2025 paper says | **Not checkable** here |
| 68 | P | HALT is in the Findings of EMNLP 2026 | **Not checkable** here. S8-T43 confirmed a preprint only |
| 69 | C, D, P | The programs were run in V8 | **Not checkable.** The counts are right |
| 70 | C, R, D, P, PR | No held-out data was used | **Not checkable.** Nothing in the text speaks against it |

**Right 53, wrong in part 3, stale 7, not checkable 7.** Proposals and rules of method are not in the table: they are answered below. The twelve web links on the three pages were checked for their form and not opened; seven of them lead to comments on pull request 36. The fourteen links inside the repository all lead to a page that is there.

## What is already here

| In the proposal | Where it stands |
| --- | --- |
| One base, one small delta, a mark once for a replaced file | [HYP-2](../research-track/hyp-2-a-small-delta.md), 2a: registered, not run |
| Eager corrections, stored with the marks | [Small writes](../design/small-writes.md#counting-right): the count in the dictionary less the correction. Not built. The old words come from the stored text, analysed again |
| Counting a word when first asked, and keeping it | S6-T88, on its branch, for an index that does **not** change. A new generation starts anew |
| What corrections cost | HYP-2, 2c: under 5 % of the lexical bytes at 20 % removed is a pass, over 20 % a stop. Not run |
| Equal answers and the crash oracle | HYP-2, [its four points](../research-track/hyp-2-a-small-delta.md#the-crash-oracle) |

## What is new in it

**The lazy arm: marks and no stored corrections.** It answers G2's open point by going round it. If nothing is corrected, nobody needs the removed passage's words, and no text or copy of words has to be kept. No page of ours has this arm. The record also lists what a kept count must be bound to: part, dictionary, marks, map of groups, rules of counting.

**What it leaves out:**

1. **Who pays.** For one who may see everything, the engine today reads a word's count from the dictionary and builds no table *(code: `fuzzy.zig`, `service.zig`)*. After one lazy change, each word asked needs its list read against the marks, for every caller, also the words that the search adds for spelling and folded forms. A stored correction keeps it one subtraction. The question's own lists are read for the scores in any case, so the extra is the added words and the profiles *(reasoning)*.
2. **A third source of the old words.** The comment speaks of a "mandatory forward duplicate". No page of ours asks for one. Besides the stored text there is a plain walk over all lists of the base at the change: it needs no copy of the words. Today's update reads every list already ([S6-T81](../../tasks/S6-T81.md)). A walk of that kind, the whole table of counts, takes about 21 ms at 15,000 files and 139 at 100,000 on a Mac ([S6-T86](../../tasks/S6-T86.md), Part 1) *(page)*. That is reading and not writing, and HYP-2 counts writing. It reads as much as the "whole recount" that the comment sets aside as no real rival *(reasoning)*.
3. **What lazy can save at most.** Marks are written in both ways. Lazy saves the stored corrections and the work to find the old words. 2c would give the first figure. **So 2c comes before any prototype of the lazy arm** *(reasoning)*.
4. **The fold.** Folding often keeps marks few. Then both ways are cheap, and the difference shrinks.

## The three requests

### 1. Make the model again and widen it

**Made again: yes, above. The wider model: named as a next task, not done here.** It is research in scratch and changes no format. By [the track's rule](../research-track/README.md#how-a-hypothesis-is-registered) a model on invented data may start when its task is filed.

**What such a task must fix before it starts:**

| | |
| --- | --- |
| **The sentence a run can refute** | For example: "In every state, each way gives the counts of a fresh index, in every field and for every caller." One wrong count refutes it |
| **The arms, by where the old words come from** | Eager from the stored text; eager from a walk over the lists; eager from a kept copy, with its bytes; lazy; the whole recount as the check |
| **What is counted, and for whom** | Words in the text and in titles and names apart. Roots and label sets as the engine has them, also a root with more than 64 label sets. A path prefix does not narrow the count today *(code)* and must not in the model |
| **Passages and length** | How each arm gets them, the lazy one too |
| **Files** | Several passages a file, and one very large file replaced often ([VQ-212](../open-questions.md)). Sizes from the invented phone shape. Changes of 1 and of 50 files |
| **Events** | Repeated changes to one file, removal, adding again, a new label or root, a fold, reopening, a reader on the older generation |
| **The fold** | HYP-2's rule, and none as a second case |
| **Faults that must be caught** | A count kept from the wrong generation, or under an old map of groups; a mark taken away when a file comes back; a mark counted twice; a length not corrected. The version without a fault is run first |
| **Refusals** | A damaged list must refuse and never become a wrong count. In a model this can only be a rule that is checked, not the engine's behaviour |
| **Seeds, units and the end** | Fixed seeds. Entries read and bytes stored, apart. A number at which the lazy arm is dropped, chosen before the run |

**What it must not be read as:** a measurement of the engine; a time; bytes on a disk; a pass of HYP-2; a proof that ranking is equal; a reason for a format.

**What it would cost to try:** one program and its test in `scripts/research/`, if its figures are to be used. No download, no phone, no decision. It does not touch the engine.

### 2. Read the real sizes on the invented phone shape

**Left for HYP-2's own first step, which already asks for it.** 2a wants the model "with the real sizes of sections, the corrections and the file overhead put in", and 2c counts the corrections. Neither needs a decision. The comment's list is a good check on it: state, waiting list, manifest and kept generations each apart.

- **The order:** 2c first, for the reason above, then 2a. HYP-2 names 2a first and says that 2c's figure goes into it. This page changes nothing there.
- **"Stop if 2a's gain is under its threshold": agreed.** It is HYP-2's own mark.
- **Times, cold and warm, and real writes: not before 2a passes.** They need a prototype. HYP-2 puts one last, and only after the waiting list is mended.

### 3. Keep HYP-2's marks, and work out the cost of each grounded answer

- **The marks: kept, all of them.** Nothing here moves one. A comparison with the lazy arm would be exploratory and apart, as the comment says.
- **One gap in them stands.** 2a's second stop (the gain cannot be seen because the waiting list hides it) has no number. HYP-2 says so. It must get one before its step 2b, or it does not count.
- **"Prefer eager if it is cheap": agreed.** The model leans that way.
- **The cost of each correctly grounded answer: left.** It needs judged questions and a model that answers. [The protocol](../research-track/benchmark-protocol.md) allows no run by itself, and the set it would use is not written. A change in how an index is written can be judged by bytes and equal answers long before.
- **The worst publish, crashes, the waiting list:** in HYP-2. **What is kept and for how long, and rights taken back:** an open point of [G2](../tasks/G2-removal-marks.md) (when is marked text gone from the disk). Lazy and eager are alike in that.

## Pull request 37

- **Taken as it is.** The repository's checkers and the tests of the vision pass with the three pages in the tree. They hold no home path, no text of a downloaded collection and no held-out case.
- **Its corrections stand here** (rows 54 to 63), and not in its pages.
- **The register binds nobody, and says so.** Its order of six questions is the reviewer's own. We neither take it over nor refuse it. It fits what is written here in one point that matters: evidence first, writes second, and no format from a model.
- **Its last request, that later independent research be kept there:** nothing stands against it. S8-T44 makes a research folder at the root, on the maintainer's word, so that others see what is being tried. How the two point to each other is settled there and not here.

## No new question

A request goes to the maintainer if it needs a format, a contract word, a download, or a registration with fresh data. None of the three does, as far as it is taken up here. What would come later is already asked:

| | |
| --- | --- |
| Two parts or eight segments, and the right target for writes | [VQ-343](../open-questions.md) |
| How corrections grow when one large file is replaced often | [VQ-212](../open-questions.md), for a measurement |
| Any form on disk | [G1](../tasks/G1-several-segments-read.md) to G4, and what they wait for |

## What this agreement is worth

The comment is written by a model, and so is this page. My programs follow the reviewer's own code, so equal figures show that it was run and copied rightly. They do not show that its cases are like a real folder. The five other seeds and the planted fault are a little more than that.

**Not checked.** The papers. Any time, memory or byte in the engine. Whether a real host changes files in the way the model does.

**Least certain.**

- That the lazy way's extra cost falls on the added words and the profiles only. It is read from the code and not measured.
- That a walk over the lists at each change is cheap enough at a phone's size. Its two figures are for a table on a Mac, at larger sizes.
- That stored corrections are small. If 2c finds them large, the lazy arm deserves a second look.
