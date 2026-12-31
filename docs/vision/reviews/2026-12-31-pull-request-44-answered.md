# Pull request 44 answered: ranking over segments without renumbering every passage

**Status: Proposed; nothing here is adopted, registered, designed or run.** Written 31 December 2026 for [S8-T64](../../tasks/S8-T64.md) by Claude Opus 5.6. It answers the reviewer's page [exact local ranking without global passage renumbering](../research-track/independent/2026-12-31-segment-rank-without-renumbering.md), which is not edited.

*(code)* was read in the engine's source. *(arithmetic)* is a plain sum. *(reasoning)* is neither. *(our probe)* is a program on invented data. **No index was built, no engine was asked and no web page was opened.**

## In short

**The page is right in its main point.** An index of several segments can choose, rank and join exactly as one fresh index does, with today's bounded heaps and no number for every passage. Our own oracle found no difference in 264 cells, and it caught all five planted faults.

**The proof covers one part of the engine: choosing the first K of each channel, and joining by rank.** Around that part the code has rules that the page does not name:

| | What the code has | What follows |
| --- | --- | --- |
| **Equal scores** | Not one order but several. The page describes the one of `content` | [The orders](#i-what-orders-equal-scores) |
| **The key** | The root and path as **one** string of bytes. Root first and path second is another order | [The key](#the-order-key-and-the-builder) |
| **An import** | Its input's order. No path key gives it back | The same |
| **Before the cut** | The best passage of a file is chosen, and the title's part is added to it | [Joins and drops](#ii-what-joins-groups-or-drops) |
| **After the cut** | Exact copies can be dropped, and one channel then asks deeper | The same |

No answer of the engine was found wrong. **Nothing goes to the maintainer.**

## The description, whole

> Proposed docs-only research for S8-T56. Preserve today's bounded heap when segmenting the index: use checked segment-local locators and canonical logical tie order, filter obsolete/hidden passages before candidate selection, merge global channel prefixes before RRF. 32 invented cells: zero prefix/final-top-ten differences for both correct arms; physical segment tie ordering failed 15 cells, capping before filtering failed 9. These are synthetic ranking checks, not engine performance. Includes exact proof, runnable probe, prior art and acceptance tests; accepts S8-T63's corrections and requests independent reproduction plus build/import order verification. No format/runtime or registered gate changes.

## The statements, one by one

**D** is the description, **P** the page. Demands on a design are no statements of fact; they come [later](#the-proposals-beside-the-rules).

| # | Statement | |
| --- | --- | --- |
| D1 | Documents only; no format, runtime or registered gate changes | **Right**. Two commits: the page, and four lines in that folder's README |
| D2 | Today's heap is bounded | **Right**. `TopK` in [`hybrid.zig`](../../../zig/src/core/hybrid.zig), one for each channel, `candidate_k` places at most |
| D3 | 32 cells, no difference in either right arm; 15 and 9 cells for the two wrong ones | **Right**. [The port](#the-port) gives the same four numbers |
| D4 | The checks are of ranking on invented data and not of the engine's speed | **Right**. The program holds no scorer, list or file |
| D5 | It includes a proof, prior art and acceptance tests | **Right**. All three are there |
| D6 | The probe is runnable | **Not checkable here**. The file was not run; its logic was ported |
| D7 | It accepts S8-T63's corrections and asks for a second probe and a check of the build's and the import's order | **Right**. The page's last point and its handoff |
| P1 | The baseline is S8-T63's merge | **Right**. `23385ccd` |
| P2 | `candidateBefore` and `fusedBefore` break equal scores by the global document index | **Right**. Lines 273 and 363. It is the rule of `content` only: [the others](#i-what-orders-equal-scores) |
| P3 | `searchSparseTraced` uses bounded heaps for each channel, then global ranks, then reciprocal-rank fusion | **Right**. Lines 487 to 570 |
| P4 | It reports the other channel's score even beyond the candidate depth | **Right**. Lines 576 to 592 |
| P5 | A comment "before PreviousDocuments, around line 2181" of `apply.zig` tells a folder's path order from an import's input order | **Wrong in part**. Place and content are right; the struct is named `PreviousDocs` |
| P6 | S8-T63 notes the matter of ties | **Right**. [Its answer](2026-12-31-two-later-comments-answered.md) names the passage's number in the whole index |
| P7 | Small writes leaves segments drawn, with exact live counts and ties | **Right**. [Counting right](../design/small-writes.md#counting-right); it refuses last numbers for new passages because ties would move |
| P8 | Several indexes joins the channels before fusion | **Right**. Lists of one channel are [joined](../design/several-indexes.md#joining-mergezig) first; ranks are joined [once, at the end](../design/several-indexes.md#finish-once) |
| P9 | Neither needs a dense map of global numbers for local segments | **Right**. No such map stands in either |
| P10 | What Lucene's two pages say | **Not checkable here** |
| P11 | What the paper on reciprocal-rank fusion says | **Not checkable here** |
| P12 | The sources were read at the parts that matter | **Not checkable here** |
| P13 | In one ordered segment the local place is as good as the path order | **Right**. *(reasoning, our probe)* |
| P14 | A place in a segment is enough to know the same live passage in both channels | **Right**. *(reasoning)*, while one version is alive |
| P15 | The first K of each segment hold the first K of all; a heap of K places keeps them | **Right**. *(reasoning, our probe)* |
| P16 | If lists and ranks agree with a full sort, so does the end | **Right**. *(reasoning, our probe)* |
| P17 | The proof does not reach scores counted in one segment, copies in several places, or grouping after the cut | **Right**. The last one is real today: [below](#ii-what-joins-groups-or-drops) |
| P18 | First and second counterexample: segment order picks the wrong one of two equals; a cap before rights loses the allowed answer | **Right**. Both worked by hand and by program |
| P19 | Third counterexample: ranks inside segments put A first, whole ranks put B first | **Right**. A gets 2/62 and B 2/61 *(arithmetic)* |
| P20 | The cells: 2 × 4 × 2 × 2; three passages a file but for the last; paths spread over segments; each segment in order | **Right**. By reading. The last file has 2 passages of 1,700, and 1 of 100,000 |
| P21 | Live and visible are set for each passage; scores are positive whole numbers; the oracle sorts by the generator's number | **Right**. By reading |
| P22 | The program ran in V8 | **Not checkable here** |
| P23 | A map of 32-bit numbers takes 400,000 bytes; 100 places against 800; 2K suffice one after another | **Right**. *(arithmetic)* |
| P24 | 34,552 comparisons of equals across segments, against 270 | **Not checkable here**. They depend on how V8 sorts |
| P25 | Today's engine has a heap of K places already | **Right**. As D2 |
| P26 | S8-T63 corrected the reviewer on ties, and found the report of a rename onto an occupied path and the unreadable files counted page by page in `scan` | **Right**. [That answer](2026-12-31-two-later-comments-answered.md) |
| P27 | S8-T51 now refuses changed digests between tuning and judging, for both trials | **Right**. [S8-T51](../../tasks/S8-T51.md), ruling 29, for HYP-9 "as HYP-7b has it" |
| P28 | No held-out case was read and no engine was run | **Not checkable here** |

**35 statements: right 27, wrong in part 1, wrong 0, stale 0, not checkable here 7.**

## The probe

The reviewer's program is JavaScript. **It was not run,** and no JavaScript engine was used. Three things were done in Python instead.

### The port

The same generator, seed (173921), order of draws, cells and 32-bit sums, written over by hand. *(our probe)*

| | The page | The port |
| --- | --- | --- |
| Cells | 32 | 32 |
| A right arm differs | 0 | 0 |
| Segment number breaks ties: cells that differ | 15 | 15 |
| Cap before filter: cells that differ | 9 | 9 |

Two things the counts do not say by themselves:

- **The 15 are of 24.** The other 8 cells have one segment and cannot show that fault.
- **Of the 9, 8 have one segment and one has two.** With 8 or 32 segments the fault never showed. Many segments each bring K, so enough allowed ones are left over. A test of this fault needs a narrow scope or few segments, or it passes by luck.

### Our own oracle

It shares no code with the port. *(our probe)*

- **Data.** Files of 1 to 7 passages under five roots, among them `a`, `a-b` and `a.b`. Names that begin alike, hold Tamil, or differ only by Unicode form. Whole files hidden. Older versions of changed files, and files that are gone, lie dead in other segments. Some scores are 0 and must not be offered. The last segment is left in no order and says so.
- **The truth** never sees a segment. It sorts the files by their bytes, numbers all passages, sorts everything, cuts and joins.
- **The two arms** know only (segment, place): one heap over all, and one for each segment and then a join. Compared are both channels' whole lists with scores, and of the last ten the order, both ranks, both scores with those read back, and the bits of the joined score.
- **Cells.** 1,700 passages with ten seeds (6400 to 6409) and 100,000 with one (7301); 1, 2, 8 and 32 segments; many ties and few; depths 1, 10 and 100: 11 × 4 × 2 × 3 = 264.

**No difference in 264 cells, in either arm.** In 208 a score was read back from beyond the depth.

### Planted faults

Each stands in its own copy of our program. **All five are caught.** *(our probe)*

| Fault | Caught in, of 264 | By depth 1, 10, 100 (of 88 each) |
| --- | --- | --- |
| Equal scores ordered by segment number | 161 | 42, 64, 55 |
| Cap before hidden and removed ones are left out | 213 | 37, 88, 88 |
| Ranks given inside each segment | 131 | 0, 65, 66 |
| One passage of one replaced file alive beside the new version | 29 | 0, 8, 21 |
| A segment in no order uses its local place | 111 | 24, 42, 45 |

One segment cannot show the first and the third. Depth 1 cannot show the third: a list of one has only rank 1. **The fourth is the quiet one:** at 100,000 passages it never showed. A second live version is found by checking that each passage lives once, and not by looking at answers.

## The proof beside today's engine

### (i) What orders equal scores

*(code)* Scores of 0 and below are never offered, and an import's vectors are checked to be finite, so each order is total.

| Where | On equal scores | Folder index | Import |
| --- | --- | --- | --- |
| `content`: each channel, and after fusion | The passage's number (`candidateBefore`, `fusedBefore`) | Record path by bytes, then place in the file | **The input's order** |
| `both`, `filename`: files against files | The record path by bytes; after fusion the file's number in the list of names, which is the same order (`lessCandidate`, `mergedBefore` in [`filename_field.zig`](../../../zig/src/core/filename_field.zig)) | The same | **Path, not input** |
| Which passage of a file is its best | **The smaller passage id, a hash** (`Titled.better`, `rankChannels`) | Neither early nor late | The same |
| `find` | **Root, then path**, then line, then number (`rankedBefore`) | Another order than `content`'s with several roots | The same rule |

**What stands:** the page's order is that of `content`. **What the design must state:** the order for each way of asking, and that the id decides inside a file until that moves once to "the earliest" ([plan and scoring](../design/plan-and-scoring.md), SPEC-SCORE-11). A fresh index gives the same ids, so an updated one can match it in both cases.

Two channels need vectors, and an index built from folders has none. **So today two channels are joined by rank only on an import,** where the number is not the path *(code)*.

### (ii) What joins, groups or drops

*(code)*

| When | What | For segments |
| --- | --- | --- |
| **Before the cut** | `content` adds the title's part to the file's best allowed passage. `both` keeps one result a file | Right only if **all passages of a file lie in one segment** |
| **After the cut** | `collapse: exact` drops copies. With one channel the depth doubles and the search runs again until enough are left. With two it stays inside `candidate_k` and may return fewer | The page's exception is real. The asking again must go over the joined list and not over one segment |
| **After the cut** | `per_file` adds a chosen file's next passages; `also_in` names a passage's copies | The first stays in the file's segment. The second must look in all |
| **No cut** | `find` scores all, drops overlapping passages of a file, sorts, then pages | The proof is not needed, but the order is |

**What stands:** the proof, for the choice of K. **What the design must state:** a file is wholly in one segment. [Small writes](../design/small-writes.md#on-disk) says so already; here is a second reason to keep it.

### (iii) Rights and removed files

*(code)* **Rights come before the choice.** `searchSparseTraced` asks `inScope` before each offer, in both channels; the title's part and `find` ask before they score. Counts are taken over what the asker may see.

**Removed files do not exist today.** Each state of the index is written whole without them. So leaving them out is a new rule. **The design must state** that it happens where rights are asked, before the offer, and in the counts too.

### (iv) The other channel's score

*(code)* **The page is right** for `content` with two channels: the score is given and the rank is null. When only one channel is asked, the other score is 0. `both` also gives both scores whatever the rank.

`SparseScorer.scoreOf` finds the passage in the word lists by its number. **The design must state** that this is asked of the passage's own segment, by its place there, with the whole index's counts and with the title's part.

### (v) A number in public

*(code)* **No result shows a passage's or a file's number in the index.** The result schemas of the tools were listed field by field. Two places come near:

- **Cursors.** `scan`'s holds a file's place in the list the asker sees; `find` and `list_files` hold how far one has read. Each names its generation and is refused in another.
- **Inside the engine** the Zig result has `document_index`, and the layers of this repository use it to fetch the text.

**The design must state** what replaces that number between the layers. There is no question of a public promise.

## The order key and the builder

**The rule as the code has it** *(code)*. [`apply.zig`](../../../zig/src/core/apply.zig), `orderedFiles`, sorts files by the bytes of their **record path**. That is root, `/`, path as one string; for an index made without roots it is the bare path. `buildGeneration` then adds each file's passages in the order they were cut. There is no change of case or Unicode form.

| Index | Does "path by bytes, then place in the file" give it back? |
| --- | --- |
| One root | **Yes** |
| Several roots | **Yes, if root and path are one string. No, if the root is compared first** |
| Without roots | **Yes**, the bare path |
| Import | **No.** The input's order stands, and passages of one path need not lie together |

**Why one string matters.** A root's id may hold `-` and `.`, and both sort before `/`. With the roots `a` and `a-b`, `content` puts `a-b/x.md` before `a/x.md`; root first gives the other way round, and that is `find`'s order. *(code, our probe)* The page warns against joining root and path "in a new way". This is the case it warns of.

**An import's order lasts until its first update.** The index is then written anew in path order *(code)*, so ties of `content` can move once. No contract promises otherwise, and [plan and scoring](../design/plan-and-scoring.md#what-changes-once-for-one-phone) already lists ties in imports among what may change once.

**Start lines** rise strictly inside a file cut by the engine's own cutters. An import promises nothing, so the page's caution is right: use the place, not the line.

## The proposals beside the rules

| Proposal | Whose |
| --- | --- |
| Places in segments, one heap or one a segment, order as in a fresh index, one fusion | **The design's** (S8-T56). It agrees with [several indexes](../design/several-indexes.md), where segments use the same join |
| The gate: no difference in results, bits of scores, ranks and citations against a fresh index | **The design's.** Small writes promises it already, "bit for bit" |
| The cases to accept | **The design's.** To add: roots that begin alike, `collapse`, and one live version checked by itself |
| Heap over all, or one a segment, by measured memory and time | **A later registered trial's**, with bounds set before the run |
| Keep the import path whole until a rule is approved | **The design's** for now. A new promise on an import's order would be the maintainer's |
| HYP-2's marks, the order of phases and the format stay | **Agreed.** Any change of them is the maintainer's |
| Next research: exact counts over live changes | **Later**, and only if the design leaves a gap, as the page says |

On [VQ-398](../open-questions.md) the reviewer's recommendation is his view and decides nothing. The question is the maintainer's.

**The handoff** asked for two things. The key against the real order: done above, by reading. A second probe with planted faults: done above.

## For the maintainer

**Nothing.** No new question is put.

## What S8-T56 should take

1. The order key of `content` is the whole record path as one string of bytes and then the passage's place in its file, never the root apart and never a segment's number; `both`, `filename` and `find` keep their own rules.
2. All passages of a file lie in one segment, because its best passage and the title's part are decided before the cut.
3. Hidden and removed passages are left out before any offer and out of the counts, and that each passage lives once is checked by itself, since answers seldom show a second version.
4. Each channel's list is joined over all segments, then ranked, then fused once; the other channel's score is read from the passage's own segment, and `collapse` asks again over the joined list.
5. An import stays whole or stores its own order, and the design says what its first update does to ties.

## Not checked, and least certain

**Not checked.** The reviewer's program itself, his two counters and his three sources. Whether an import with vectors can be updated at all was not followed to its end. No index was built with the roots `a` and `a-b`: that order was read in the code.

**What the agreement is worth.** The port was copied from the page, so it shows only that the page prints what its program gives. Our oracle is a second program on a second set of data, but the same model wrote its truth and its arms. Neither is the engine.

**Least certain.**

- **That the table of orders is whole.** It was made by reading the source files that rank, most of them in part.
- **That ids stay the same in an updated index.** They hash path, lines and text; a design that changes any of these moves ties inside a file.
