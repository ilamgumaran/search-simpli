# Part g: small writes (phase 4)

**Status: Proposed.** Part of the [design](README.md). Step 1 is ready to be cut into tasks once the maintainer has chosen. Step 2 is drawn, **not to be built** until its trigger is met *(assumes VD-08 as recommended)*.

## What it is for

One new note should cost about one note's writing. Today it costs a whole new index: 24.4 MB on the project's phone shape, 166.9 MB at 100,000 read files (7 December, not taken again). On the phone most of that is the list of files whose text is *not* there; so step 1 takes that list out. Only large bodies of read text, or copies sent to other instances, need step 2: an index made of several smaller ones.

## What exists today

[`apply.zig`](../../../zig/src/core/apply.zig) reads the previous generation, carries unchanged passages, analyses changed files, merges, and writes every section anew. An update that changes nothing writes nothing (0.13.16). The figures are in [part b](store.md). An old study decided against segments "at sizes we do not have" ([Luxir learnings](../../research/2026-10-luxir-learnings.md)).

## Step 1: the waiting list once

It is the format step of [part b](store.md): the section table, the list in one place (ds, with a shorter record), counts in `MANIFEST`, kept files.

The path of one update after it:

1. Take `WRITER.LOCK`. Read `MANIFEST`: under 2 KB.
2. Read and check the state section. (d3: base and delta.)
3. Decide: does the call touch the text of any read file? **No:** new state, new `MANIFEST`, publish. Documents, lexical, source and names are kept by name.
4. **Yes:** as today, but the list is not put into `MANIFEST`.
5. Publish, prune, release.

| Base | Today | After, ds | After, d3 | Source |
| --- | --- | --- | --- | --- |
| 60,000 waiting: one change | 19.6 MB, 90 ms | 12.6 MB, 36 ms | 5.2 to 5.5 MB, 32–33 ms | S6-T68, prototypes |
| 80,000, paths of 240 bytes: cycle | 343 ms, highest 233 MiB | 84 ms, 186 MiB | 73–76 ms, 207–209 MiB | S6-T68 |
| **The phone shape, 80,000 waiting: one change** | 24.4 MB | **15.1 MB** plain; **about 11.9 MB** with the short record | about 5 MB | S6-T58; arithmetic |
| The same, waiting entries only | 24.4 MB | about 6.7 MB, short record | about 0.3 MB | Arithmetic |

**Proof and stop:** [part b](store.md), "How it is proven". The gate of the roadmap: under 15 MB, highest memory not higher, open not slower.

**A departure from the vision's text:** the roadmap wants the list "not rewritten with every change of text". ds rewrites it with each change (once in place of twice). Only d3 keeps the wording. ds keeps "equal to a fresh build". **But plain ds misses the measure by about 0.1 MB**; with the short record it passes ([part b, section 3](store.md#3-the-waiting-list-once)).

## Step 2: segments, drawn

**The trigger, exactly.** One of:

- (a) phase 7 starts, and copies are to be sent as segments;
- (b) a real library, not generated, where one small change writes over 50 MB **and** its owner sees the delay or the wear. Asked for by [VQ-28](../open-questions.md).

### The idea

**A segment is a small index, and an index is a set of segments.** The leaf runs one plan over each and calls `merge.join` ([part f](several-indexes.md)). No second rule of scoring or joining is needed: that is why step 2 comes after phase 3.

### On disk

- Each segment has its documents, lexical, source and profile sections, entries with its segment number (1, 2, …) in the table. Segment 0 means "the only one", as now.
- The state, waiting list and declaration belong to the index, not to a segment.
- **Kind 17, `removed`**, one file for each segment that has marks: header 48 bytes (magic, version, segment, passages, marks, checksum of the segment's documents file, own checksum), a bit for each passage, then the **corrections**: for each word of a removed passage (word ordinal gap, number of removed passages holding it), varints; and the sums of removed passages, files and lengths.
- A file is wholly in one segment. A changed file is removed in its old segment and written whole in the new one.

### Counting right

Counts must be those of a fresh index, or the same passage gets another score. So `Counts` over segments gives: sum over segments of (dictionary count − correction). When a passage is removed its words are found from its stored text by the same analyser, and the correction goes up by one for each. The average length likewise. Folded, near and verb forms: only words whose corrected count is above 0 exist.

That makes the promise testable: **the answers of an updated index equal those of a fresh one, bit for bit**, though its files do not.

### Merging

- **When:** more than 8 segments; or the four smallest are of about the same size (none over twice the next); or marks cover over 20 % of a segment. All first values.
- **Which:** the smallest neighbours in size, so that together they are at most ten times the largest of them.
- **How:** as `apply` merges the previous generation with fresh passages now; the result is one new segment in a new generation. A merge never changes an answer.
- **Who starts it:** the host, `ss_merge(dir, {"max_bytes": …})`, since it knows of power and quiet. If more than 16 segments pile up, the next update merges by itself and says so.
- **Work** *(arithmetic)*: with a factor of about four, 100,000 files reached by single changes: each byte written 5 to 9 times in all.

### Crash and way back

Publishing as today: new files, sync, `MANIFEST`. A crash in a merge leaves the old set. `ss_merge` with `"to": 1` gives one segment, a plain index that any library with the section table opens.

### What a search pays

Each word is looked up in each segment, each segment has its first-use tables: 8 segments, up to 8 key maps. On natural text a map costs 2.5 ms and small memory; on term-heavy text it would be felt.

**Proof and stop:** 1,000 random changes, compared with a fresh index after each hundred: all answers equal. One change at 100,000 files under 1 MB, seen by a search in under 100 ms; bytes written for each byte changed under 10 over a simulated month; search at most 15 % slower at 8 segments; the crash tests; **the phone-shaped base not worse than after step 1**. *Stop:* less than ten times less writing, or the phone base worse. Then segments stay an option of servers.

## Concurrency

One writer. Merging holds the writer's lock; a long merge therefore delays writes. First version: `max_bytes` bounds it. A merge beside writes would need two writers' hand-over, and is not drawn.

## What could go wrong

[F-55, F-57, F-58, F-66](../failure-register.md). New: [F-86, F-97](../failure-register.md#inside-one-engine-added-by-the-design).

## What it needs from the maintainer

VD-08; S6-T68's choice; [VD-51, VD-52, VD-62](../decisions.md). For step 2, a real library or the start of phase 7.

## Alternatives refused

- **A log of changes in memory, written out later.** A phone app is ended without warning; the change would be lost, or a second kind of file must be read at each open.
- **Marks without corrections** (counts stay a little too high until a merge, as many engines do). Simple, but the same passage then scores differently on two copies of one partition: the promise "same data, same answer" would fall.
- **Carrying lists in blocks shared between generations.** Less writing without segments; but every list moves when a passage is inserted in path order. It fails on the numbering, not on the copying.
- **Giving new passages the last numbers, breaking path order.** It makes appending cheap and changes the order of ties from one update to the next.

## Weakest point, by its author

Step 2 is written without any run, and the corrections cost most exactly when a large file is replaced often. A server with many such files may merge all day.
