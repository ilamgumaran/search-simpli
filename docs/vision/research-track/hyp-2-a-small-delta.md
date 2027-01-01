# HYP-2. A small delta beside a base that never changes

**Status: Proposed. A question for research, not a design.** Written 24 December 2026 for [S8-T14](../../tasks/S8-T14.md), from the [second researcher's file](sources-2-storing-and-changing.md). Nothing here is adopted.

**Whose a figure is:** *(source, whole / part / abstract)* is a published figure and how much of its source the researcher read. *(repo)* is a measurement of this repository. *(proposal)* is the researcher's own choice. *(model)* means **model, invented data, not a measurement of the engine**.

## The hypothesis

The [brief](../reviews/2026-12-24-evidence-product-design-brief.md) (section 2) asks for a small, bounded part that holds only recent changes and is searchable at once, beside a compact base that never changes. It wants this compared with a waiting list kept apart, with a delta that is only appended to, with compaction, and with SQLite FTS5, under repeated edits and publishes that are interrupted. Every step must have a crash oracle, a fence against an older writer and a bound on what is kept.

## The question registered

> **At 1,700 read files with one file changed at a time, does an index of one immutable base and one delta that is rewritten whole write at least 5 times fewer bytes of text index per change than a rewrite of the whole, with count corrections and file overhead counted in, while every answer after 1,000 random changes equals that of a fresh index bit for bit and no crash state mixes the two?**

A gain below 3 times refutes it. So does one unequal answer or one mixed state. The 5 and the 3 are proposals. Between them the result is open and the pilot says so.

## What is published

The shape is well supported and it is **not new**.

- **It ships on Android.** [Icing](https://android.googlesource.com/platform/external/icing/+/refs/heads/main/icing/index/lite/lite-index.h), the engine under AppSearch *(source code, headers in part)*: a "lite" index beside a compact main one, merged at 1 MiB by default. The source warns that a low limit means more delay and "flash wear", a high one more memory and slower questions. It gives no figures. *(At the test: the words on "flash wear" and the 1 MiB stand in `proto/icing/proto/initialize.proto` of the same source, not in the header linked.)* The lite part is changed in place, with "more possibility for corruption", and is rebuilt from a log of documents.
- **Two partitions.** Lester, Moffat, Zobel, [Geometric partitioning](https://web.archive.org/web/2010/http://goanna.cs.rmit.edu.au/~jz/fulltext/cikm05lmz.pdf), CIKM 2005, reviewed *(part)*: at most 20 % slower questions with two partitions, on 100 GB and a magnetic disk. No deletes.
- **Exact counts after a delete, on flash.** Anciaux and others, [A scalable search engine for mass storage smart objects](https://web.archive.org/web/2016/http://www.vldb.org/pvldb/vol8/p910-anciaux.pdf), PVLDB 2015, reviewed *(large part)*: a delete is a compensating entry, so scores stay right. 5 KB of memory. An insert takes 0.33 s against 30 s for a classic index; a question 0.18 s against 0.07 s. No crash oracle in the parts read.
- **The trade, said plainly.** Krüger and others, [Fast updates on read-optimized databases](https://arxiv.org/abs/1109.6885), PVLDB 2011, reviewed *(part)*: a small delta means frequent merges, a large one slower reads.
- **On a phone, for vectors.** [MicroNN](https://arxiv.org/abs/2504.05573), 2025, a vendor's preprint *(part)*: a delta scanned by every question; flushing it costs under 2 % of a full rebuild's writes.
- **The brief's own source.** Moffat, Mackenzie, [Efficient immediate-access dynamic indexing](https://arxiv.org/abs/2211.06030), IP&M 2023, reviewed *(large part)*: compact lists that can still grow, all in memory. "We have not considered document deletions nor updates." Nothing is kept on disk. So it does not answer this question.
- **How much engines write.** McCandless, [Lucene's segment merges](https://blog.mikemccandless.com/2011/02/visualizing-lucenes-segment-merges.html), 2011, the maker's own measurement *(whole)*: 6.19 times for appends, 13.6 to 14.5 times with frequent refresh and updates.
- **Crash order.** Pillai and others, [All file systems are not created equal](https://www.usenix.org/conference/osdi14/technical-sessions/presentation/pillai), OSDI 2014, reviewed *(part)*: 27 of 60 weaknesses came from calls that reached the disk out of order. Rebello and others, [fsync failures](https://www.usenix.org/conference/atc20/presentation/rebello), USENIX ATC 2020, reviewed *(part)*: after a failed `fsync`, trying again proves nothing.

**Contradictions, kept.**

- *Clean up early or late?* Büttcher and Clarke ([report](https://cs.uwaterloo.ca/research/tr/2005/UW-CS-2005-31.pdf), 2005, not reviewed, *part*) say eager clean-up seldom pays. [Lethe](https://arxiv.org/abs/2006.04777) (SIGMOD 2020, reviewed, *abstract and introduction*) pays 4 to 25 % more writes on purpose to be prompt. They count different things.
- *What do removal marks cost?* Half deleted costs [Lucene](https://www.elastic.co/blog/lucenes-handling-of-deleted-documents) 18 to 46 % of its rate (the maker's own measurement, *whole*). Anciaux: under 16 %. Different loads; they cannot be joined.
- *Which call on Apple systems?* The same vendor says that most apps can use the cheaper barrier, and in its forum goes no further than `F_FULLFSYNC`.

## What was not found

After 16 subjects searched (among them: Icing; Anciaux; mobile full-text index with flash writes; base plus delta with exact BM25 counts and crash recovery; LSM trees at small sizes on mobile; APFS power loss and rename order), no published work was found that reports, for a text index on a phone:

- bytes written for a small change, with the file system's own share apart;
- the size below 10 MB at which a second part begins to pay;
- what it costs to keep counts exact through marks;
- the order of renames on APFS under a real power cut;
- an older version of a program writing into a newer index.

OzoneKV and SQLiteKV, two stores for mobile devices, were seen in results and not opened. The next reader should start there.

## What the design already holds

- [Small writes](../design/small-writes.md), step 1: the waiting list once instead of twice. Step 2: up to 8 segments, kind 17 with removal marks **and exact corrections**, four rules of merging. It waits for a trigger: copies sent as segments, or a real library where one small change writes over 50 MB and its owner feels it.
- Its targets: one change under 1 MB at 100,000 files; bytes written for each byte changed under 10; search at most 15 % slower at 8 segments. [G4](../tasks/G4-a-month-of-changes.md) says of its numbers that none has been tried.
- [The store](../design/store.md): files kept from one generation to the next, and nine rules of what stays, run as a model in the repository's checks. **d3**, a base with a short list of changes, for the waiting list only: 5.2 to 5.5 MB against 19.6 at 60,000 waiting files *(repo, [S6-T68](../../tasks/S6-T68.md))*. It folds above the larger of 1,024 changes and an eighth of all entries.
- Tasks [G1](../tasks/G1-several-segments-read.md), [G2](../tasks/G2-removal-marks.md), [G3](../tasks/G3-merging-segments.md). Each names what must be designed first; for G2, from what a removed passage's words are found when a root does not keep its text.
- The [comparison with FTS5](../../engine-comparison-fts5.md).

**Not there:** two parts as a limit, and a point of folding computed from sizes.

## The model

**Model, invented data, not a measurement of the engine.** Each publish replaces files chosen at random. Each file has 2,900 bytes of index *(repo: about 139 MB at 48,000 files)*. Counted: index bytes and one mark bit a file. **Left out:** the state, `MANIFEST`, count corrections, the waiting list and all overhead of the file system. The program is [delta_model.py](../../../scripts/research/delta_model.py), with [a test](../../../tests/test_research_delta_model.py); the author of this page ran it again from the researcher's folder and got the same tables.

**One file changed for each publish, mean MB written** *(model, invented data, not a measurement of the engine)*

| Read files | Whole rewrite | Two parts, square-root fold | Two parts, d3's fold | Up to 8 segments |
| --- | --- | --- | --- | --- |
| 400 | 1.16 | 0.080 | 1.14 | 0.036 |
| 1,700 (the phone) | 4.93 | 0.167 | 1.69 | 0.093 |
| 4,000 | 11.60 | 0.257 | 1.56 | 0.187 |
| 17,000 | 49.30 | 0.533 | 3.13 | 0.515 |
| 48,000 | 139.20 | 0.899 | 8.65 | 0.573 |
| 170,000 | 493.00 | 1.702 | 27.89 | 0.679 |

**Fifty files changed for each publish, mean MB written** *(model, invented data, not a measurement of the engine)*

| Read files | Whole rewrite | Two parts, square-root fold | Up to 8 segments |
| --- | --- | --- | --- |
| 1,700 | 4.93 | 1.09 | 0.93 |
| 17,000 | 49.30 | 3.67 | 1.65 |
| 48,000 | 139.20 | 6.21 | 2.79 |
| 170,000 | 493.00 | 11.71 | 4.48 |

**The square-root rule.** With N read files and k changed for each publish, fold when the delta holds about √(2·N·k) files. A delta rewritten whole costs half its largest size on average, and a fold costs the base once for each cycle. The rule makes the two equal.

What the model says:

- Nearly all of the gain comes with the second part. At the phone's shape more segments save another 0.07 MB. By [Apple's own figures](https://developer.apple.com/documentation/xcode/reducing-disk-writes) *(whole)* a file made costs 8 KB of metadata and a rename up to 16 KB, so that rest is near the overhead that the model leaves out.
- **Where to fold matters more than how many parts.** d3's rule was made for small records of waiting files. For text it would write ten times more than the square-root rule at the phone's shape.
- Segments lead by more than twice for batches of fifty from about 17,000 files, and for single changes from about 170,000.
- **Both miss the design's "under 10 bytes for each byte changed"** when files change one at a time: about 57 for two parts, 32 for segments, at the phone's shape. MB for each change, or for each day, would be a fairer target ([VQ-343](../open-questions.md)).
- The worst single publish is still a whole rewrite of the base, about 17 times in 1,000 publishes at the phone's shape with two parts.
- The waiting list is the larger share of a change on the phone: 6.7 MB in the form ds with short records *(repo, by arithmetic)*. **A delta for text before that is mended would hardly be seen there.**

## The crash oracle

Whichever shape is chosen, all four must hold:

1. After a crash at any step, `ss_open` gives the answers of the old or of the new generation, equal bit for bit to a fresh index of that content.
2. The state read is one that some publish wrote. Mixed states: 0.
3. The files that a surviving `MANIFEST` names are all there and pass their checksums. This holds with the **order of syncs loosened to what each platform promises**, not only for a killed process.
4. After an older library has written, the next open finds a whole index or refuses it. It never joins an old base to a new delta. The delta should carry the checksum of the base it belongs to.

## The gap in order on Apple systems

**What the engine does** ([publication and recovery](../../publication-recovery.md)): each section file is written, synced with plain `fsync` and renamed; the directory is synced; `MANIFEST` is written, synced and renamed over the old one; the directory is synced again. Then old generations may be pruned.

**What Apple's `fsync(2)` page says** *(read whole on this Mac by the author)*: after `fsync` the drive "may also re-order the data so that later writes may be present, while earlier writes are not. This is not a theoretical edge case." Applications "that require a strict ordering of writes should use F_FULLFSYNC".

**What the `fcntl(2)` page says of `F_BARRIERFSYNC`** *(this entry read whole)*: it does an `fsync` and then sends the drive a barrier. What was synced before on the same device is "guaranteed to be persisted before any other I/O that would follow the barrier". It promises order, not that anything has already been stored. It is described for "two phases of operations on a set of file descriptors", on HFS and APFS, with hardware support that Apple's own drives give.

**What follows.** After a power cut a new `MANIFEST` may be there while a section file it names is not whole. Checksums find it, so no wrong answer is given. But if the old generation was pruned in the same publish, nothing whole is left and all must be indexed again. With `keep_generations: 2`, as the phone app has it, the previous files are still there, but no call opens an older generation, so this helps only a person who repairs by hand *(the author's reading of [the store](../design/store.md))*. Without the option nothing is pruned.

**What is not documented.** Whether a barrier, or a sync of the directory, puts *renames* and *removals* in order. The page speaks of file descriptors. An Apple engineer's [reply in the forum](https://developer.apple.com/forums/thread/849633) of October 2026 *(read through a summary; to be checked against the page)* names `F_FULLFSYNC` as the way to be sure and leaves the question about directories open. *(At the test: the page refused the tester too. A search summary shows a [second thread](https://developer.apple.com/forums/thread/857061) where an Apple engineer is said to answer it: no guarantee, sync all, then `F_FULLFSYNC` once. Neither page has been read; [VQ-342](../open-questions.md) stays open.)*

The repository knows part of this: whether `F_FULLFSYNC` is needed is already the maintainer's question ([S6-T39](../../tasks/S6-T39.md)), and a [review of 9 December](../../reviews/2026-12-09-s6-t39-the-build.md) calls the barrier a task of its own. The vision's pages did not name it. It is now [VQ-342](../open-questions.md).

## The candidates

All marks are the researcher's **proposals** unless a source is named.

### 2a. Two parts with a computed fold

- **Mechanism:** one base, one delta written whole each time, marks with exact corrections on the base, one rule for folding. A cut-down of G1 to G3.
- **Smallest refutation:** the model with the real sizes of sections, the corrections and the file overhead put in. No engine code. Only if it passes: a prototype that opens two indexes made by today's builder and joins them, to time a search.
- **Baseline:** the whole rewrite after [B1b](../tasks/B1b-one-waiting-list-and-prune.md) and [B2](../tasks/B2-unchanged-files-are-kept.md); the design's 8 segments; FTS5 through `scripts/fts5_comparator.py`.
- **Data and licence:** invented, by `scripts/gen_phone_shape.py` and `scripts/gen_heavy_tail_corpus.py`; the repository's own. 400, 1,700, 17,000 and 48,000 files, batches of 1 and 50.
- **Pass:** at least 5 times fewer text bytes for a change of one file at 1,700 files; all answers equal after 1,000 random changes; no mixed state in the crash model. **Stop:** under 3 times, or the gain cannot be seen in the whole change because the waiting list hides it. *(At the test: this second stop has no number. One is registered here before step 2b runs, or the stop does not count.)*
- **No mark for search time yet.** The design's 15 % is for 8 segments and was not measured. **Pilot:** time the existing question set on one index and on the same content split in two, on the Mac and one phone.
- **Cost:** the model, days *(a guess)*. The engine's part is most of G1 and G2.
- **The maintainer's:** nothing for the model. The form on disk is a format step; the phone is his.

### 2b. A barrier at the two points of order

- **Mechanism:** sync each new file, then one barrier before the `MANIFEST` rename and one before old files are pruned.
- **Smallest refutation:** a model that replays the publish's calls and lets any two writes change places unless a barrier stands between them. It should find a bad state with today's calls and none with barriers.
- **Baseline:** today's plain `fsync`; `F_FULLFSYNC` as the dear one. **Data:** the invented phone shape.
- **Pass:** 0 states in which neither generation is whole; the median time of 200 publishes at most 10 % longer. **Stop:** the model finds no bad state today, or Apple's rules do not cover renames.
- **The second stop is likely to stay open.** Without a statement or a real power cut, the result is "better ordered" and not "proven".
- **A cheaper part:** never prune the last generation in the same publish that replaces it. It helps only if something can open that generation.
- **Cost:** the model is small. **The maintainer's:** nothing for the model; the phone for times; whether the publish changes.

### 2c. What exact corrections cost

- **Mechanism:** corrections keep counts equal to a fresh index. They grow with the number of different words in removed passages.
- **Smallest refutation:** a script reads one built index, removes files at random and at worst (the largest file, 100 times), and counts the bytes of corrections and the time to apply them.
- **Baseline:** uncorrected counts, as Lucene has; compensating entries, as Anciaux has. **Data:** invented prose and heavy tail.
- **Pass:** at 20 % removed, corrections under 5 % of the base's lexical bytes. **Stop:** over 20 %; then the fold must come earlier.
- **Cost:** small. **The maintainer's:** nothing.

### 2d. Folding by what has been paid

- **Mechanism:** count the extra bytes written because a delta exists; fold when they reach the price of a fold. It need not know N or k. The rule is known (Nepomnyachiy and Suel 2016; Mathieu and others 2015).
- **Smallest refutation:** one more policy in the model, over steady loads, bursts and one large import.
- **Baseline:** the square-root rule with k known, and d3's rule. **Data:** invented.
- **Pass:** within 1.5 times of the best fixed rule for every load. **Stop:** worse than the square-root rule on two loads of three.
- **Cost:** small. **The maintainer's:** nothing.

## Not to be built, and what would reopen it

| Do not build | Why | What reopens it |
| --- | --- | --- |
| Merging in many levels, for phones | The phone's read index (4.7 MB, *repo*) is below one of Lucene's floor segments (16 MB, *source, part*). In the model it saves 0.07 MB more than two parts | 2a fails; a real library with batches of about fifty at 17,000 files or more; copies sent as segments |
| Another dictionary or list coding, for space alone | Lexical data is 1.26 MB of a change of 24.4 MB *(repo)*; halving it saves about 2.6 % | Recoded lists make the whole index at least 15 % smaller. Stop below 5 % |
| Cloned files, or a mapped file that is then changed | Linux offers clones on some file systems only, so there would be two ways to write. Icing's own source accepts corruption and leans on a log this engine does not have | The kept files of B2 fail on Android for a reason that a clone would not share |

## The order to try them

1. **2a's model with the real sizes, corrections and overhead.** It needs no decision, download or phone. It can refute the whole hypothesis for the price of a model.
2. 2c, because its figure goes into 2a. Then 2d.
3. 2b's model of order. It belongs to today's publish and need not wait for a delta.
4. A prototype of two parts, only if 2a passes, and after the waiting list is mended.

*(Added 31 December 2026, [S8-T66](../../tasks/S8-T66.md): the models of 2a, 2d and 2b were run once, by the marks above: [the models, run](hyp-2-the-models-run.md). 2c was not run.)*
