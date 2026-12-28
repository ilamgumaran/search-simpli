# Two comments on the 100 GB plan answered: the forecast accepted, and incremental updates asked for first

**Status: Proposed; nothing here is adopted, registered, designed or run.** Written 27 December 2026 for [S8-T55](../../tasks/S8-T55.md) by Claude Opus 5.6. Two comments of the reviewer on pull request 39, both of 28 December 2026 UTC, are kept whole [below](#the-two-comments-whole). They follow [the answer to the plan](2026-12-27-a-seventeenth-comment-and-a-100-gb-plan-answered.md), called *the answer* here.

**Whose a figure is:** *(the answer's)* stands in that answer, where nearly all are scaled from smaller measurements. *(the comment's)* is the reviewer's. *(the page's)* stands in the page linked beside it. *(arithmetic)* is a plain sum. *(code)* was read in the source. *(reasoning)* is none of these. **Nothing was built, run or timed for this page.**

**Named without a link,** because they are on their own branches: S8-T49 (the research agenda), S9-T26, S9-T27 and S9-T28 (the ladder's corpus, harness and driver).

## In short

Today, when one file changes, the engine reads only that file's text anew, but then writes the whole index again. The reviewer asks to replace that: a large part that stays as it is, and one small part that holds the changes.

| | What was said | Is it right? | What follows |
| --- | --- | --- | --- |
| **The first comment** | The forecast is accepted. No 25 GB and more on today's writer. The next question is a build and an update with bounded memory | **Right** in what it says of the engine and of the answer. Two sentences were overtaken by events | [The table](#the-statements-one-by-one) |
| **The second comment** | True incremental updates first: a detailed design and a model on paper, reviewed, before any code. The ladder beyond a small baseline comes after it | **Right about today's engine,** and every page it names exists. **Wrong in part:** those pages are not one design but two | [The inventory](#the-inventory-for-the-design) |
| **Its requirements** | About twenty things a design must specify | Most are touched by some page. **Four large ones are open** ([below](#the-largest-things-open)) | The design of Thursday, 31 December 2026 |
| **Its gates** | Seventeen, read out of its text | Three are held as it states them, twelve in part, two nowhere | [The gates](#the-gates-it-asks-for) |

**What the maintainer has said himself.** On 27 December 2026, about 19:52 Eastern time: "yes to your recommendations, go to 10 GB and stop". The same evening, about 21:10, after the second comment: "Also the other agent mentioned we re-write the whole index for every update.. so our next priority should be to add incremental update... so we can keep the index updated with latest info.. this we can start on Thursday". **So the priority is his, and so is the start.**

**What is put to him:** one question, [VQ-395](../open-questions.md). Does the ladder's 10 GB stage run before that design, beside it, or after it? He has not said. Recommended: beside it.

**Nothing is adopted.** No design is begun, no form on disk chosen, no gate added, no order of work set.

## The two comments, whole

### 28 December 2026, 02:03:50 UTC

By the reviewer, [on pull request 39](https://github.com/ilamgumaran/search-simpli/pull/39#issuecomment-8136240992).

> ## Independent follow-up on the S8-T50 forecast (before running B0)
>
> I read the S8-T50 report and its answer on the task branch. Agree that we should not start 25–100 GB with today's monolithic writer. The 16–17 TB generation-write estimate and 23–24 TB including scratch are **scaled estimates**, not device measurements; at 100 GB the two retained generations plus actual corpus alone would be roughly 452–464 GB, exceeding the presently available internal space even before margin/model. The 6–21 GB memory crossover is also an estimate; the pilot should identify the actual slope. A 25 GB run is not proven impossible, but it is not a safe next experiment under the proposed cap.
>
> I accept the corrections: the default folder cap does not guarantee incremental progress, and B3 is where the 1 GB report belongs. Test one bulk-build and explicit named-batch path at 1 GB; after the cap/projection checks, characterize 10 GB only if measured headroom warrants it. Keep open questions across ladder stages; judge a fresh frozen set once at the chosen target, not repeatedly tuning on it. VQ-386–389 remain the maintainer's decisions (including disk/time, model installation, numerical gates and logging). I recommend the initial path in S8-T50, not changing the 100 GB objective.
>
> The first research question after small pilot is **bounded-memory construction and updates**, not more ranking work to hide a storage failure. Compare (a) present bulk build, (b) named small batches with two retained generations, (c) a scratch sorted-run/streaming merge model with bounded buffers, and (d) immutable base plus bounded delta with the current full-rebuild oracle. For (c)/(d) explicitly account for dictionaries, source locators, waiting/state metadata, deletion/label stats, compaction, active reader retention, temp bytes, final on-disk bytes and exact output. Use an artificial large offset/section boundary test (>4 GiB only in isolated generated scratch if approved), rather than discovering an overflow after writing 100 GB. A segmented build that changes ranking by computing per-segment rarity is not equivalent: pin global statistics and compare exact original ranks/citations against full sort. Distinguish external merge construction from distributed search; no network or new implementation dependency is required. Name the smallest blocker and propose a pilot with measured bytes and RSS before any new format. Existing local phone gates must remain intact.

### 28 December 2026, 02:05:58 UTC

By the reviewer, [on pull request 39](https://github.com/ilamgumaran/search-simpli/pull/39#issuecomment-8136283436). What it says the maintainer wants is its own wording; his words stand [above](#in-short).

> ## Maintainer's priority update, 27 Dec (incremental updates before write optimization)
>
> The maintainer explicitly wants **true incremental index updates**, not another optimization of the whole-index rewrite. The current code already reanalyzes only changed files but republishes every section when a change occurs. That is the behavior we need to replace. Please prioritize an implementable incremental-update design and its correctness harness ahead of further optimization of the monolithic publish path and before scaling the 100 GB benchmark.
>
> Use the existing proposed `small-writes.md`, HYP-2, G1/G2/G3 and independent delta-statistics record from #37 rather than a second competing storage design. First cut the smallest useful slice: an immutable base and one bounded, immediately searchable change part, with a separate bounded waiting/state update. Reuse unchanged sections by identity. Add/update/delete/rename/relabel must publish a single atomic snapshot; unchanged source passages and their postings are never rewritten on an ordinary small update. Fold/compact only as separately accounted, budgeted work, with explicit thresholds, bounded buffers and preserved old-reader safety. A rename must not silently duplicate a document. A no-op must not publish. An acknowledged change must survive restart (subject to the documented durability guarantee); removed/revoked content must not appear in a new authorized reader. Physical erasure policy and retained/open old handles must be explicit, not confused with logical deletion.
>
> Before runtime work: file the detailed design and executable scratch model (HYP-2 2c + widened model already requested). Specify stable IDs/locations, exact global and scoped counts including titles/filename/folded words and `retain_source:false`, tombstones/overrides and re-adds, old/new reader compatibility, checksum-bound publication, crash oracle, waiting list/state, memory and disk bounds, and how to rollback/export. State the format decisions the maintainer still needs. No extra network, mandatory vector model, or heavyweight dependency. Compare with today's whole-generation writer, FTS5, and the base+delta control. Use the existing HYP-2 registered marks unchanged; additionally report total physical/logical bytes inclusive of state, metadata, scratch, compaction and retained generations, not just text bytes. For 1/10/100 GB projection, show that single-file work is bounded by delta/changed content and not by total corpus; distinguish worst compaction from steady updates, and prove exact fixed-plan answers and citations after every mutation in a fresh oracle. Preserve small local performance and keep the format step unapproved until reviewed.
>
> Recommended sequence: 1) the small 100 MB/1 GB baseline (no large stress); 2) correctness and cost model of true incremental writes; 3) bounded-memory incremental prototype after design/format decision; 4) test updates and compaction against independent oracle; 5) revisit the 10/25/50/100 GB ladder. The 100 GB initial build also needs bounded-memory construction, but optimizing today's full rewrite is no longer the priority. Please return a detailed task/design with acceptance gates for external review before implementing the runtime change.

## The statements, one by one

**1** is the comment of 02:03:50, **2** that of 02:05:58. Proposals, requests and rules for a design are not in the table; they are in the next three parts.

| # | Where | Statement | |
| --- | --- | --- | --- |
| 1 | 1 | It read the report and the answer on the task's branch | **Not checkable.** What it says of them fits |
| 2 | 1 | 16 to 17 TB for all generations is scaled, not measured | **Right,** and the answer said so: its head tells that no index was built, and its table is *(arithmetic on the ratios)* |
| 3 | 1 | So is 23 to 24 TB with scratch | **Right,** the same. Its factor (1.40 and 1.42) was measured on small indexes |
| 4 | 1 | Two generations and the text at 100 GB: about 452 to 464 GB | **Right** *(arithmetic: 100 and twice 176 to 182)*. The answer rounds to 460 |
| 5 | 1 | That is more than the machine has free, before margin and model | **Right:** about 390 GB free *(the answer's)* |
| 6 | 1 | The crossing of 16 GiB at 6 to 21 GB is an estimate | **Right.** The answer marks it *(scaled)* and names it first among its least certain |
| 7 | 1 | 25 GB is not proven impossible | **Right.** The answer's table says a flat "no" (19 to 53 GiB); its last part says that small batches and the lower slope would stand "just at 16 GiB". The comment reads it more carefully than our table does |
| 8 | 1 | 25 GB is no safe next step under the plan's cap | **Right** by the same forecast |
| 9 | 1 | The default folder limit does not guarantee progress | **Right** *(code)*. At 1 GB a second run stands still |
| 10 | 1 | The 1 GB report belongs to B3 | **Right:** the plan's own table |
| 11 | 1 | VQ-386 to VQ-389 remain the maintainer's decisions | **Stale.** The subjects are his, and he answered about 70 minutes before. The reviewer could not see it: [the page of questions](../open-questions.md) records no answer yet. It stands in the task files S9-T26 to S9-T28 |
| 12 | 1 | "before running B0" | **Stale by minutes.** By its commits, S9-T26 had the preflight and the 100 MB corpus built and run at 02:00:17 |
| 13 | 1 | A bulk build is there today | **Right.** From 1 GB on it needs an openly raised limit |
| 14 | 1 | Named batches with two kept generations are possible today | **Right:** `ss_apply_changes` with `keep_generations: 2` ([generation lifecycle](../../generation-lifecycle.md)) |
| 15 | 1 | There is a full rebuild to check against | **Right:** "an update equals a fresh build byte for byte" is today's strongest test ([writes at scale](../writes-at-scale.md#does-the-store-have-to-change)) |
| 16 | 1 | An overflow past 4 GiB could be met late | **Right.** The answer says that a section file over 4 GiB was never tried and comes first at 10 GB |
| 17 | 1 | Rarity counted for each piece alone changes the ranking | **Right:** [small writes](../design/small-writes.md#counting-right) refuses it for that reason |
| 18 | 1 | A build in sorted runs needs no network and no new dependency | **Not checkable:** no such build exists. An update already writes its word lists in parts to scratch files and joins them, with neither |
| 19 | 1 | There are gates for the phone | **Right:** the phone's shape not worse than before ([small writes](../design/small-writes.md#what-a-search-pays), [G4](../tasks/G4-a-month-of-changes.md)) |
| 20 | 1 | A fresh set is judged once | **Right:** [rule 3](../../../research/README.md#the-rules-for-everything-in-this-folder) |
| 21 | 2 | The maintainer wants incremental updates, as a priority | **Right,** by his own word about five minutes later |
| 22 | 2 | "not another optimization of the whole-index rewrite" is his wish | **Not checkable.** His words do not say it |
| 23 | 2 | Its heading gives the order "before write optimization", and so before the larger ladder, as his | **Not checkable.** He named the next priority. Of the ladder he had said "go to 10 GB and stop" |
| 24 | 2 | Today's code analyses only changed files again | **Right** *(code)*, with three rare exceptions: another way of cutting, an older index without positions, and a passage that is carried twice. The *folder command* still reads every file and takes its checksum |
| 25 | 2 | It republishes every section when something changes | **Right.** "Every generation still writes whole sections" ([incremental indexing](../../incremental-indexing.md#what-this-is-not)) |
| 26 | 2 | There is a proposed `small-writes.md` | **Right:** [the page](../design/small-writes.md), Proposed |
| 27 | 2 | There is HYP-2 | **Right:** [the page](../research-track/hyp-2-a-small-delta.md), registered and not run. It calls itself "a question for research, not a design" |
| 28 | 2 | There are G1, G2 and G3 | **Right:** [G1](../tasks/G1-several-segments-read.md), [G2](../tasks/G2-removal-marks.md), [G3](../tasks/G3-merging-segments.md); none started. [G4](../tasks/G4-a-month-of-changes.md), which releases them, is not named |
| 29 | 2 | There is a record on delta statistics from pull request 37 | **Right:** [the record](../research-track/independent/2026-12-27-delta-statistics.md), on `main` |
| 30 | 2 | These are one storage design to be used, with no second beside it | **Wrong in part.** They hold **two shapes**. HYP-2: one base and one small part, rewritten whole each time. Small writes and G1 to G3: up to eight segments. Which, is open ([VQ-343](../open-questions.md)). Step 2 of small writes is also "not to be built until its trigger is met" |
| 31 | 2 | HYP-2's step 2c and a wider model were asked for already | **Right.** 2c is registered. The wider model was asked for in the sixteenth comment and [set out in its answer](2026-12-27-a-sixteenth-comment-answered.md#1-make-the-model-again-and-widen-it). Neither is run, and the wider model is not filed |
| 32 | 2 | HYP-2 has registered marks | **Right.** One of them, the second stop of 2a, has no number and does not count until it gets one |
| 33 | 2 | Those marks speak of text bytes only | **Right:** "bytes of text index per change" |
| 34 | 2 | There is a documented guarantee of durability | **Right:** [publication and recovery](../../publication-recovery.md), with a stated gap on Apple systems |
| 35 | 2 | Erasing from the disk is not the same as removing from the answers | **Right,** also today: an old generation keeps the text until it is pruned and no reader holds it |
| 36 | 2 | The first build of 100 GB needs bounded memory too | **Right:** 465 to 590 GiB in one go *(the answer's)* |
| 37 | 2 | Optimizing today's rewrite "is no longer the priority" | **Not checkable** as his word. As the reviewer's advice it needs no check |
| 38 | 2 | The step in the form on disk is not approved | **Right:** every decision it needs is recommended and none is taken ([decisions](../decisions.md)) |
| 39 | 2 | A baseline at 100 MB and 1 GB is no large stress | **Right** by the forecast: at most 5.9 GiB and under a minute |

**Right 31, wrong in part 1, wrong 0, stale 2, not checkable 5.**

**The two comments differ from each other in one point.** The first would try 10 GB after the 1 GB report "only if measured headroom warrants it". The second, two minutes later, puts it after the design, a prototype and its test.

## The inventory for the design

**This is no design.** It says what is there and what is missing. It chooses no form and no shape.

- **Stands today:** in the engine or a format page that describes it.
- **Only drawn:** in a page marked *Proposed*, not built.
- **Registered:** in HYP-2, and not to be changed after the fact.
- **His:** a decision of the maintainer: a form on disk, a contract word, a default, a yes to a release.

| # | Asked for | Stands today | Only drawn | Registered (HYP-2) | Open | His |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | **A base and one bounded change part, searchable at once** | — | [Small writes](../design/small-writes.md#step-2-segments-drawn): up to 8 segments, a changed file written whole into the new one | The question itself: one base, one delta rewritten whole, at least 5 times fewer bytes | Two parts or eight ([VQ-343](../open-questions.md)). How large the change part may grow, as a bound and not as a rule of folding | [VD-08](../decisions.md) ("not now" is recommended), [VQ-28](../open-questions.md) (the trigger) |
| 2 | **Unchanged sections reused by identity** | — (each is written again; the file names' word list is copied, into a new file) | [The store, 2](../design/store.md#2-a-file-may-stay-when-its-bytes-stay): a file may stay when length and checksum are equal | 2a's baseline: the whole rewrite *after* this step | It still **reads** the old files whole to check them. Not reading them "gives up the first check and must say so" | VD-52, VD-86 |
| 3 | **Stable ids and places** | A passage's id is made of path, lines and text ([record v5](../../documents-v5-source-v2-format.md#records)). Its *number* is its place in path order and moves with any insertion | A file is wholly in one segment. Giving new passages the last numbers is refused: it changes the order of ties | — | How numbers in two parts give one order for ties, and one order for `find`, `scan` and `list_files` (G1) | — |
| 4 | **Exact counts, for all and for each caller** | Counted over the files the caller may see. A path prefix does not narrow them ([title field](../../title-field-v1.md#the-score)) | [Counting right](../design/small-writes.md#counting-right): the sum over the parts, less a correction for removed passages | Every answer equals a fresh index's bit for bit. 2c: corrections under 5 % at 20 % removed, stop over 20 % | Corrections written at once, or worked out when asked ([the record](../research-track/independent/2026-12-27-delta-statistics.md)). How they are kept for each set of labels. Their growth ([VQ-212](../open-questions.md)) | — |
| 5 | **Titles and file names** | Titles have their own counts, made from paths. File names have a catalogue and a word list of their own, each entry tied to a passage of the body | Each segment has its own profile section | Only through "every answer" | **How the statistics of titles are joined** (G1), and the file names likewise. The model of pull request 37 has neither | — |
| 6 | **Folded, near and verb forms** | Made from the index's one dictionary | Only words whose corrected count is above 0 exist | Only through "every answer" | What a mark does to verb forms, near words and first dates (G2). The cost of a map for each part, at each open | — |
| 7 | **`retain_source: false`** | The *file's bytes* are not kept. **The passage's text is,** in the documents section ([below](#one-open-question-that-may-be-smaller-than-it-looks)) | Removed words are found from "its stored text" | — | G2 asks where the words come from. By the code the text is there; to be confirmed by the design | — |
| 8 | **Marks, overrides, adding again** | — | Kind 17: a bit for each passage, and the corrections | "1,000 random changes", kinds not named | A written rule for a file replaced twice, removed and added again. The record gives one for files of one passage: a re-add "never unmasks an earlier version". Nothing for many passages | A new kind of section (VD-52) |
| 9 | **Rename, relabel, nothing changed** | Nothing changed: nothing is published ([CAP-28](../../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md)). Rename: a host's `move`, or equal content in its batch, is one event; the folder command sees a removal and an addition. Both carry the passages and write everything | — | — | What a relabel or a rename costs in two parts: is every passage of the file written again? No page says | — |
| 10 | **Old and new programs together** | An older library refuses what it does not know | The section table with its three classes; `ss_merge` to one segment as the way back | Oracle, point 4: an old base is never joined to a new delta | An older library that *imports* over a newer index destroys it. Libraries already out cannot be mended | VD-51, VD-80, VD-82, VD-98; **a one-way step** |
| 11 | **Publishing bound by checksums** | `MANIFEST` names every section with its checksum and is replaced in one step ([manifest](../../manifest-format-v2.md)) | The table gives each file its generation, length and checksum | Oracle, point 3. The delta "should carry the checksum of the base it belongs to" | What a whole checksum costs when the base is large and one file changed | — |
| 12 | **A crash oracle** | [The crash matrix](../../publication-recovery.md#crash-visibility-matrix), and tests that kill a writer | VT-SEG-03: a kill at each step of a merge | **All four points** ([the oracle](../research-track/hyp-2-a-small-delta.md#the-crash-oracle)); 2b's marks | VT-SEG-03 names merges. A kill while a first small part is added is named in no test | — |
| 13 | **A confirmed change survives** | Files and folder are synced with `fsync` before the call returns | — | 2b: a barrier, 0 bad states, at most 10 % longer | Whether renames reach the drive in order after a power cut | `F_FULLFSYNC` ([S6-T39](../../tasks/S6-T39.md)); [VQ-342](../open-questions.md) |
| 14 | **The waiting list and the state, bounded** | Written whole at each change; the list twice | The list once (ds), or with a file of changes (d3) ([the store, 3](../design/store.md#3-the-waiting-list-once)) | 2a's second stop, still without a number | **The state of the files already read is written whole in every form drawn.** No page bounds it | The choice of [S6-T68](../../tasks/S6-T68.md); VD-51, VD-62 |
| 15 | **A bound on memory** | Limits on what a run reads in, none on the tables over the index ([what an update holds](../../incremental-indexing.md#what-an-update-holds-in-memory-s6-t34)) | — | — (HYP-2 counts writing) | **No page has a build, an update or a fold whose memory does not grow with the index.** The agenda on its own branch names it as AG-6 | — (memory is reported at 1 and 10 GB and becomes a gate afterwards, by his word on VQ-388) |
| 16 | **A bound on the disk** | `keep_generations`, for hosts that ask | [Nine rules](../design/store.md#2a-which-generations-stay-once-files-are-shared) for files that several generations share, run as a model | — | How many files one kept generation holds on to when there are several parts; free space for a fold (G3) | VD-86 |
| 17 | **When to fold, and its budget** | — | More than 8 parts, or a fifth marked; past 16 the next update does it; `max_bytes` for each merge. All "first values" | 2a's rule, fold at about √(2·N·k) files; 2d: within 1.5 times of the best fixed rule | Which of these. A host that never folds; how long a fold may delay a write | `ss_merge`, a contract word |
| 18 | **Going back, and getting out** | No call opens an older generation. Nothing exports an index | Merging to one segment | — | Whether the merged one is opened *and updated* by the libraries before (G4) | [VQ-331](../open-questions.md) (an export); G4's yes to release |
| 19 | **Erasing against removing** | Removed text is gone from the disk when its last generation is pruned and no handle holds it | The messages `erase` and `erased`; a merge that rewrites the part | — | Marked text still lies in the base. "When is it gone, and what is a person told?" (G2) | [VQ-08](../open-questions.md), VD-92 |
| 20 | **Removed or forbidden text not in a new reader** | Rights are checked before ranking. `serve` and `mcp` open the new generation before the next answer | Only words with a corrected count above 0 exist | Only through "every answer" | A handle of the library goes on with its old generation until the host opens again. That is so today, and must be said again | — |

**Of the 20 things: something stands today for 16, something is drawn for 17, something is registered for 13, something is open for all 20, and 10 need a decision of the maintainer.** None is fixed in full for an index of two parts.

### The largest things open

1. **Work that follows the change and not the library.** All pages count what is *written*. None bounds what is *read or held*: at each update today the old sections are read whole for their checksums, and tables are made over all files and passages *(code)*.
2. **A fold with bounded memory.** HYP-2's fold makes the whole base anew. With today's way of building, that moves the cliff from every change to every fold. No page on `main` has the subject.
3. **The state of files already read.** It is written whole at each change in every form drawn, and so are marks of one bit a passage. At about 109 million passages *(the answer's, for 100 GB)* the marks alone would be some 14 MB for each change *(arithmetic, on the drawn form)*.
4. **Titles, file names and word forms over two parts,** and what a change of label does to them. The one rule is that answers stay equal. How, no page says.

### One open question that may be smaller than it looks

G2 asks: from what are a removed passage's words found when a root does not keep its text? The second comment and the record of pull request 37 carry the question on.

**By the code the words are there.** `retain_source: false` leaves the file's own bytes out of the *source* section. The passage's text is written into the *documents* section in every case, since the answers show it (`segment_v5.zig` writes it with every record; `apply.zig` asks for `retain_source` only when it fills the source section). The [format page](../../documents-v5-source-v2-format.md#the-hard-cases) says the same. And when a passage is carried twice, today's update already analyses that stored text again *(code)*. The analyser's name is in the manifest, and an update by another one is refused.

So for this case the question may reduce to the time and memory of reading that text. *(One reading, not a test. G2's page is not changed here.)*

### The first comment's four arms

| Arm | There today | Missing |
| --- | --- | --- |
| **(a)** The bulk build | Yes. About 16 GiB at 3 GB of text *(the answer's)* | A measurement above 112 MB, except the runs of S9-T26 to T28 |
| **(b)** Named batches, two kept generations | Yes. 16 GiB between 6 and 21 GB *(the answer's)* | The same |
| **(c)** Sorted runs joined with bounded buffers, as a model | No. An update joins two inputs through scratch files, with tables over all passages in memory | A page, a task, a bound. Named as AG-6 on the agenda's branch |
| **(d)** A base and a bounded delta, checked against a full rebuild | As HYP-2, registered, with a first model that leaves out much | The real sizes, the corrections, the overhead: 2c, then 2a |

**What it wants counted for (c) and (d):**

| | For (c) | For (d) |
| --- | --- | --- |
| Dictionaries | No page | HYP-2 counts them inside "text index"; the model has one figure for each file |
| Source locators | No page | No page: a source record is found by its number (row 3) |
| Waiting list and state | No page | Left out of HYP-2's model, and said so there |
| Statistics of removals and labels | Not needed for a first build | 2c, and the wider model. By label: only the wider model |
| Folding | It is the arm itself | 2a and 2d, in bytes. Not in memory |
| Readers on an older generation | As today | The nine rules; not yet for several parts (G3) |
| Scratch | Factor 1.40 to 1.42 for today's update | Not in HYP-2 |
| Bytes at the end | 1.76 to 1.82 of the text for today's form | Two dictionaries in place of one: not counted |
| Exact output | Today's test: equal to the byte | HYP-2: equal answers, bit for bit. Not equal files |

**A test past 4 GiB** with made-up offsets, as it proposes: no page has one. The 10 GB stage would be the first real file of that size.

## The gates it asks for

As the second comment states them. The last column says whether a page holds the gate already. **None is added here.**

| # | The gate, in its words | Held already? |
| --- | --- | --- |
| 1 | "unchanged source passages and their postings are never rewritten on an ordinary small update" | **In part.** HYP-2: "at least 5 times fewer text bytes". A factor, not "never". Under its rule a fold does rewrite them |
| 2 | "publish a single atomic snapshot" | **Yes.** HYP-2: "The state read is one that some publish wrote. Mixed states: 0." |
| 3 | "A no-op must not publish" | **Yes.** [CAP-28](../../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md): "An update that changes nothing publishes nothing" |
| 4 | "A rename must not silently duplicate a document" | **No.** The engine handles a rename today; no gate names it for two parts |
| 5 | "An acknowledged change must survive restart (subject to the documented durability guarantee)" | **In part.** HYP-2's oracle allows "the old or … the new generation" after a crash; it does not ask for the new one once the call has returned. The order of [publishing](../../publication-recovery.md#publication) gives that today |
| 6 | "removed/revoked content must not appear in a new authorized reader" | **In part.** The protocol's gate on rights is 0. HYP-2 has it only through "every answer" |
| 7 | "explicit thresholds, bounded buffers and preserved old-reader safety" for a fold | **In part.** Thresholds: small writes' first values and 2a's rule. Readers: VT-SEG-03, "with readers beside it". Buffers: nowhere |
| 8 | "Use the existing HYP-2 registered marks unchanged" | **Yes, they are these.** 2a: "at least 5 times fewer text bytes for a change of one file at 1,700 files; all answers equal after 1,000 random changes; no mixed state in the crash model", stop "under 3 times". 2b: "0 states in which neither generation is whole; the median time of 200 publishes at most 10 % longer". 2c: "at 20 % removed, corrections under 5 % of the base's lexical bytes", stop "over 20 %". 2d: "within 1.5 times of the best fixed rule for every load" |
| 9 | "report total physical/logical bytes inclusive of state, metadata, scratch, compaction and retained generations" | **In part.** HYP-2 counts "count corrections and file overhead". [G4](../tasks/G4-a-month-of-changes.md): "bytes written for each byte changed under 10 over the month". State, scratch and kept generations: nowhere together |
| 10 | "single-file work is bounded by delta/changed content and not by total corpus", at 1, 10 and 100 GB | **In part, and it needs care.** G4: "one change under 1 MB" at 100,000 files. That is a number at one size. **By HYP-2's own model the mean still grows with the library,** about as the square root: 0.167 MB at 1,700 files, 1.702 MB at 170,000 *(the page's; invented data)* |
| 11 | "distinguish worst compaction from steady updates" | **In part.** HYP-2 says that the worst publish is a whole rewrite of the base, about 17 times in 1,000. It sets no mark on it |
| 12 | "prove exact fixed-plan answers and citations after every mutation in a fresh oracle" | **In part.** HYP-2: "every answer after 1,000 random changes equals that of a fresh index bit for bit". VT-SEG-02 compares after each hundred. After *every* change, and citations by name: nowhere |
| 13 | "Compare with today's whole-generation writer, FTS5, and the base+delta control" | **In part.** HYP-2's baselines are the whole rewrite *after* steps B1b and B2, eight segments, and FTS5. Today's writer as it is, is not among them |
| 14 | "No extra network, mandatory vector model, or heavyweight dependency" | **In part.** Principle 1: a lone instance is complete, and the network is never required. A new dependency is the maintainer's to allow ([governance](../governance.md)). A model: not in the pages on small writes |
| 15 | "Preserve small local performance" | **In part.** Small writes: "search at most 15 % slower at 8 segments", "the phone-shaped base not worse than after step 1". For two parts HYP-2 has "no mark for search time yet" |
| 16 | "keep the format step unapproved until reviewed" | **In part.** A one-way step waits for the maintainer's yes (G4). An outside review before it: not in those pages |
| 17 | "a detailed task/design with acceptance gates for external review before implementing" | **No.** HYP-2 puts a prototype last, after its models. No page asks for an outside review of the design |

**Held as stated 3, in part 12, nowhere 2.**

**Two of them ask more than HYP-2 registered** (10 and 12). HYP-2's marks stay as they are. If the maintainer wants the stricter ones, they are the new design's gates and not a change of HYP-2.

## The two orders of work

| | The second comment's | What stands |
| --- | --- | --- |
| **First** | 1. The baseline at 100 MB and 1 GB | The maintainer: "go to 10 GB and stop". S9-T26 and S9-T27 are built, with 100 MB run. S9-T28 joins them and is filed. Then the 1 GB stage |
| **Then** | 2. A model of correctness and cost | **The 10 GB stage,** in a quiet window, after the 1 GB report is read |
| **Then** | 3. A prototype with bounded memory, after the design and the decision on the form | From Thursday, 31 December: incremental updates, "our next priority". The agenda, a proposal written before that word, puts a design for bounded memory together with HYP-2's steps 2c and 2a |
| **Then** | 4. Tests of updates and folds against a separate oracle | G1 to G4 have such tests in their plan |
| **Last** | 5. The ladder again: **10,** 25, 50 and 100 GB | 25 GB and more: not granted. The agenda puts them behind the bounded build |

**They agree:** 1 GB first; the design and its model before any code; the form on disk only by his word; 25 GB and more only after the engine can build and update with bounded memory.

**They differ in one place: 10 GB before or after the design.**

### What 10 GB on today's writer would tell such a design

From the answer's forecast alone:

| It would tell | It would not tell |
| --- | --- |
| **Which slope of memory is right:** 9 or 23 GiB at the peak of an update. So how hard a fold that makes the whole base anew would hit, at that size | Anything about a small part: its size, its corrections, when to fold |
| Whether a section file over 4 GiB works at all. A base is such a file in either shape | Whether answers stay equal after changes. The stage adds files and removes none |
| The yardstick: bytes and seconds that today's whole rewrite costs at 10 GB (forecast: 19 batches, about 10 minutes, 250 to 260 GB written with scratch) | How the engine behaves after a crash |
| Whether the forecast's straight line holds over a hundred times | What a phone pays: there the waiting list is the larger share of a change |

**What it costs** *(the answer's)*: about 10 minutes of writing, 46 GB of disk at the peak, a quarter of the 1 TB he granted, and a machine that does nothing else meanwhile. It may stop at the memory limit. That too would be an answer.

**No priority is set here.** The question is the maintainer's.

## What goes to the maintainer

| | The question | Recommended |
| --- | --- | --- |
| [VQ-395](../open-questions.md) | Does the 10 GB stage run before the design of incremental updates, beside it, or after it? | **Beside it.** It is granted already, the design does not wait for it, and it needs one quiet window. The design fixes no bound of memory before it has read the figure |

**No second question.** Two things are his and are asked already:

- **Does his word lift the wait on segments?** [VD-08](../decisions.md) recommends "not now", and small writes waits for its trigger. His word of 21:10 speaks for a start. Neither page records it yet.
- **Two parts or eight:** [VQ-343](../open-questions.md), whose own advice is to decide after HYP-2's model.

## What this agreement is worth

The comments are written by a model, and so is this page. That both know the repository well shows careful reading. It does not show that the shape they prefer is the right one.

**Not checked.** Nothing was run. The maintainer's words are taken from the task file. The sources HYP-2 cites were not opened. The branches of S8-T49 and S9-T26 to T28 were read in part. The code was read along the path of an update, not in whole.

**Least certain.**

- **That the inventory is complete.** "No page says" means that a search and the pages named did not show it.
- **What counts as "in part"** among the gates. Another reader may move two or three.
- **The case of `retain_source: false`.** The code is plain, but nobody has tried a removal that way.
- **10 GB as a yardstick.** The corpus of S9-T26 has far more different words than the texts under the forecast, by its own report. Its figures may lie off the line for that reason and not because of size.
