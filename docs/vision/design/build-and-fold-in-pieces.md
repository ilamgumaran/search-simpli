# Build and fold in pieces: memory that does not follow the library

**Status: Proposed. Nothing here is adopted or built.** Part of the [design](README.md). Written 31 December 2026 for [S8-T72](../../tasks/S8-T72.md) by Claude Opus 5.6, against package 0.14.11. It answers AG-6 of the [agenda](../../../research/agenda.md). [Incremental updates](incremental-updates.md) bounds what a change **writes**. This page bounds what a build and a fold **hold**.

Marks: *(code)* read in today's engine; *(measured)* taken by a run whose record is named; *(model)* arithmetic of [`build_memory_model.py`](../../../scripts/research/build_memory_model.py) on measured sizes, **no measurement of an engine**; *(arithmetic)*; *(reasoning)*. MB are decimal, MiB binary. **Every figure at 10 GB is a forecast:** ten times the counts of 1 GB. "Held" is the footprint: memory written and not given back. Mapped files that are only read are not in it.

## In short

1. Today a build of 1 GB of text holds 5,789 MiB *(measured)*. Nearly all of it is explained by the code: the sum gives 5,735 ([the table](../../tasks/S8-T72.md#where-the-memory-goes-author-31-dec-2026)).
2. Most of it is held long after its last use. The call's arena gives nothing back until the call ends.
3. Of the two known slopes of an update's memory, **the lower one is true on this corpus**: about 0.5 MiB for each MB already in the index, not 2.06.
4. Three options, each going further than the one before: **early** (let go at the last use), **runs** (text in pieces, joined on disk), **pieces** (the tables of files go to disk too).
5. By the model `runs` and `pieces` stay within 512 MiB at 1 GB. **Only `pieces` does at 10 GB:** 326 MiB for a build, 317 for an update, 75 for a fold.
6. Every section can come out the same to the byte *(reasoning, a sketch below)*. So no new form on disk is needed.
7. The price is writing: 4,225 MB with scratch for a build at 1 GB where today writes 1,871 *(model)*. Time is not known. It must be measured.
8. **One join serves the build, the update and the fold.** It is also the new code that [step 3 of incremental updates](incremental-updates.md#a-path-of-steps) needs.
9. The first three steps need no decision. The first alone takes about a third off a build.

## What holds the memory today

At the peak of a 1 GB build, while the `lexical` section is made *(code, arithmetic)*:

| What | MiB | Last needed |
| --- | ---: | --- |
| The two large sections, encoded whole | 1,746 | At the publish |
| The lists in memory: postings, words, places, offsets | 1,647 | When `lexical` is encoded |
| The text of every file | 954 | When `documents` and `source` are encoded |
| A copy of each passage cut by lines | 608 | When `documents` is encoded. Not needed at all: the text is there |
| The passage list and the lists it outgrew | 372 | The outgrown ones (253): at once |
| Parts of `lexical` before they are copied | 241 | At the copy |
| Files, ids, words | 167 | Various |
| **Together** | **5,735** | |

An update maps the old files and writes the two large sections through scratch files. It still holds, for the **whole index**, the decoded passage records, a new list of them (often twice) and tables of all files. At the end it makes the small sections in lists that grow and keep what they outgrew. A change of **one file** in 1 GB therefore holds 500 MiB *(measured)*. For the **batch** it holds token lists of 24 bytes a word through the whole merge *(code)*.

### How the sum was held against runs

| | Sum, MiB *(model)* | Measured, MiB | Where |
| --- | ---: | ---: | --- |
| Build, 100 MB | 595 | 601.3 | [100 MB stage](../../tasks/S9-T28.md) |
| Build, 537 MB | 2,934 | 3,017.5 | [1 GB stage](../../../benchmarks/ladder/1gb/README.md), way c |
| Build, 1 GB | 5,735 | 5,788.6 | The same, way b; run again for this task with the same peak |
| Eight batches to 1 GB | 1,198 to 2,559 | 1,285.5 to 2,646.0 | The same, way a: 0.91 to 0.99 of the measured |
| One file changed, 100 MB | 58 | 55.2 | Run for this task |
| One file changed, 1 GB | 494 | 500.0 | The same. **No check:** two figures of the sum were taken from it |

For the 1 GB build the footprint was also read every millisecond and laid against the engine's own stage times *(measured, S8-T72)*:

| Moment | Sum, MiB | Measured, MiB |
| --- | ---: | ---: |
| Texts read | 1,025 | 1,020 |
| Passages cut, words numbered | 3,075 | 3,154 |
| Words sorted | 4,573 | 4,623 |
| Lists made | 5,692 | 5,737 |
| `lexical` made, the peak | 5,735 | 5,789 |
| Published | 5,698 | 5,730 |

## The options

Each keeps what the one before it does.

| | **Early** | **Runs** | **Pieces** |
| --- | --- | --- | --- |
| The idea | Today's one pass. Each thing is let go at its last use. No passage is copied. Large sections go through scratch as an update's do | The text is cut into runs of bounded size, in path order. Each run leaves sorted lists and records on disk. A join reads all runs in step and writes the sections | As runs, and what is known of each **file** goes through the runs too |
| Held, and grows with the library | The text, all pairs of words, all passages, all files | 1,316 bytes a file while building (1,450 for a file of the old index); 1.5 KB a file for the names; the small sections, 2.5 times their size; 4 to 8 bytes a passage | A path a file, 70 bytes *(assumed)*. In an update or fold, 4 bytes a passage; in a fold a bit more for the dead |
| Held, and fixed | — | One run (275 MiB for 64 MiB of text) or the join (32 MiB of buffers) | The same |
| An update | The batch's words are numbered at once, so no token lists stay | The old index is one more run, read in step. The batch is cut into runs | The same, with tables of files read in step |
| A fold | The small part's words are held whole | Two parts read in step, dead files skipped | The same |
| New form on disk | None | None | None |

### What each holds at most

*(model; 10 GB and the last column are forecasts)*

| Build, MiB | 100 MB | 1 GB | 10 GB | Within 512 MiB up to |
| --- | ---: | ---: | ---: | ---: |
| Today | 595 | 5,735 | 57,680 | 0.09 GB |
| Early | 383 | 3,712 | 37,099 | 0.14 GB |
| Runs | 288 | 373 | 2,973 | 1.7 GB |
| **Pieces** | **279** | **282** | **326** | 48 GB |

| Update, MiB, by a batch of 131 MB, without the host's request | 100 MB | 1 GB | 10 GB | Within 512 MiB up to |
| --- | ---: | ---: | ---: | ---: |
| Today | 1,164 | 2,008 | 7,775 | 0.04 GB |
| Early | 415 | 902 | 6,086 | 0.12 GB |
| Runs | 298 | 400 | 3,174 | 1.5 GB |
| **Pieces** | **278** | **282** | **317** | 59 GB |

At 100 MB the batch is as large as the index. At 1 and 10 GB it is 131 MB.

| Fold, MiB, when it falls due | 100 MB | 1 GB | 10 GB | Within 512 MiB up to |
| --- | ---: | ---: | ---: | ---: |
| Today | 80 | 753 | 7,391 | 0.7 GB |
| Early | 62 | 600 | 5,935 | 0.9 GB |
| Runs | 45 | 318 | 3,150 | 1.6 GB |
| **Pieces** | **34** | **38** | **75** | 117 GB |

A fold is due after 384 single changes at 1 GB ([the model of incremental updates](incremental-updates.md#the-model)). "Today" is today's update with the small part as its batch. No such fold exists and none was measured.

**The host is not in these figures.** It makes a request with the batch's text in it. The ladder's host held about 2.4 times its request, 493 MiB for the largest batch *(measured at 100 MB, arithmetic)*. The engine cannot bound that. A host that wants a bound sends smaller batches.

### What each writes

MB with scratch *(model)*:

| | Build, 1 GB | Build, 10 GB | Fold, 1 GB |
| --- | ---: | ---: | ---: |
| Today | 1,871 | 18,712 | 2,366 |
| Early | 2,354 | 23,539 | 2,366 |
| Runs, Pieces | 4,225 | 42,251 | 2,366 |

- A fold writes no more than today: its two inputs are on disk already.
- A build in runs writes the index about 2.3 times: the runs, three parts of the word lists, and the sections.
- **A saving to try:** two passes over the runs' dictionaries give the lengths first, and the parts need no file of their own. That is 3,743 MB at 1 GB *(arithmetic)*, for more reading.
- **Free disk:** scratch of up to 1.26 times the new index, beside the new index and the old one *(arithmetic)*. At 1 GB that is 2.4 GB of scratch.

### Time

Not modelled, since no run of such a join exists.

| | Figure |
| --- | --- |
| Today's build, 1 GB | 24.89 s *(measured, way b)* |
| The agenda's bound, twice that | 49.8 s |
| The nearest thing to a join: an update that rewrites the whole index | 5.42 s with 47 MB of new text *(measured, way a, batch 8)* |
| So a build in runs, one build and one or two such rewrites | about 30 to 35 s *(arithmetic, a guess at best)* |

What could make it wrong: 15 runs are read in step and not two; a slow disk; the same word met in every run.

### How the figures move

`pieces`, build, MiB *(model)*:

| Changed | 1 GB | 10 GB |
| --- | ---: | ---: |
| As above: runs of 64 MiB of text | 282 | 326 |
| Runs of 16 MiB | 76 | 120, with 597 runs to join |
| Runs of 32 MiB | 144 | 189, with 299 runs |
| Runs of 128 MiB | 556, **over the bound** | 601, with 75 runs |
| A run with twice the different words assumed | | 368 |
| Paths four times as long | | 474 |

A run of 32 MiB leaves more room than one of 64. The size need not be right the first time: it changes no byte of the result.

## The same bytes

**Claim *(reasoning)*: a build in runs gives the same files, byte for byte, as today's build of the same input.** This is a sketch of a proof and not a proof. A test must hold it.

**What it leans on** *(code)*: a passage's number is its place in path order. A passage is cut from its own file only. Its id comes from its path, its lines and its text.

**Setting.** The files in path order are cut into runs R1, R2, … Rk, each a stretch of neighbouring files. Run Ri has nᵢ passages. Its first passage has the number sᵢ = n₁ + … + nᵢ₋₁.

| Step | What is said | Why |
| --- | --- | --- |
| 1 | Passage j of run Ri is passage sᵢ + j of the whole | Runs are neighbouring files in the same order, and no file is in two runs |
| 2 | Its words, places, offsets, length and record are the same | They come from the file alone. Places and offsets count from the passage's own start |
| 3 | The set of words is the union of the runs' words, in byte order | The join takes the smallest word of all runs, again and again |
| 4 | A word's number of passages is the sum over the runs | No passage is in two runs |
| 5 | A word's list is the runs' lists, one after another | All numbers of Ri are below all of Ri+1, by step 1 |
| 6 | Only the **first** entry of each run's list is coded anew | A list stores gaps. Inside a run the gap is the same. At a border it is the next number less the last one |
| 7 | A word's places are the runs' places, one after another | Steps 2 and 5 |
| 8 | Lengths and offsets are the runs' own, one after another | Step 1 |
| 9 | The average length is the same to the bit | The total is a whole number, added up exactly and divided **once**. An average of averages would not be |
| 10 | The heads and checksums are the same | They are worked out of the same bytes |

**With dead files (a fold, an update):** step 1 changes. A passage's new number is its old one less the dead before it, plus the living of the other part before it. The two parts are not neighbouring stretches, since a file of the small part sorts between files of the base. So a list is **merged** by new number and not joined end to end. All gaps next to a skipped or inserted passage are coded anew. Counts are of the living entries only: a word whose entries are all dead leaves the dictionary. Today's merge does this for one old index and one batch *(code, `mergeStreamedMode`)*.

### Section by section

| Section | How it is joined | Coded anew at a border | Watch |
| --- | --- | --- | --- |
| `documents` | Table of files, then records, end to end | Each file's path stores what it shares with the path before: the first of each run | The table stands before the records, so the records wait in a file. A stored number of a source record is a running count |
| `lexical` | Steps 3 to 9 | **Every word of the dictionary** (it stores what it shares with the word before), and the first gap of each list | Lengths of all parts stand in the head |
| `source` | Records, line maps and rests end to end | Counts and lengths in the head | Records carried from an old index are copied, as today |
| `profile` | End to end | The first path of each run | — |
| `state` | End to end | The number of a source record in each entry | **Its table of shared strings is in the order of first use.** The join must give the strings their numbers in that order again |
| `filenames`, `filename-lexical` | As `documents` and `lexical` | As those | Each name is tied to a passage's number: add sᵢ |
| `MANIFEST` | Written once, last | — | Lists of waiting and left-out names must come out in today's order |

**Which bytes cannot be the same?** None was found *(reasoning)*. The two likeliest places for a surprise are the table of strings in `state` and any list that today is in the order of the walk and not of the paths.

**Held against what?** Against today's operation on the same input: a build against a build, an update against an update. A fold has no twin today. It is held against a fresh index, with the [named exceptions](incremental-updates.md#the-exceptions) of the other page.

## If it is killed

| Killed while | On disk | Next time |
| --- | --- | --- |
| A run is made | Scratch with no name vanishes with the process. Named `ss-tmp-….part` files stay | The next writer removes them, as today *(code)* |
| The runs are joined | The same | The same. **The work begins again:** runs are not kept for a second try |
| Sections are renamed, `MANIFEST` not yet | New files that nothing names | As today |
| `MANIFEST` is renamed | The new index, whole | — |

No option touches the old index before the last rename, so the old or the new index is there, whole. That is today's rule and it stays. `pieces` keeps up to seven named files where today keeps two. Going on from finished runs after a kill would be worth something at 10 GB. It needs a record on disk, and is **not proposed**.

A full disk is likelier than today, by the scratch above. It must end as a refused write with the old index whole.

## The agenda's sentence, held against the options

*"No more than 512 MiB at 1 GB and at 10 GB alike, every answer equal to the byte, no more than twice today's time at 1 GB"* (the figures are the agenda's proposals).

| | Today | Early | Runs | Pieces |
| --- | --- | --- | --- | --- |
| 512 MiB at 1 GB *(model)* | No | No | **Yes**, 373 | **Yes**, 282 |
| 512 MiB at 10 GB *(forecast)* | No | No | No, 2,973 | **Yes**, 326 |
| The same bytes *(reasoning)* | — | Yes | Yes | Yes |
| Twice the time at 1 GB | — | Likely | **Not known** | **Not known** |
| New code | — | Small | A join | The join, over seven sections |

**`pieces` is the only one that could meet it.** To know, these must be measured, on the ladder's corpus:

| Measure | Where | It fails if |
| --- | --- | --- |
| Peak footprint of a build, an update and a fold | 100 MB and 1 GB | Above 512 MiB; or 1 GB holds over 60 MiB more than 100 MB (the model says 3 for a build) |
| Every file against today's | 100 MB and 1 GB | One byte differs with no named reason |
| Time, in quiet | 1 GB | Over 49.8 s |
| Bytes written and free disk needed | 1 GB | Over the model by a tenth |
| Peak at 10 GB | 10 GB | Above 512 MiB. **Until that runs, 10 GB is a forecast** |

## A path of steps

Smallest first. Gains at 1 GB *(model)*.

| Step | What changes | Gain | Needs |
| --- | --- | --- | --- |
| **1. Let go early** | In a build: the lists are freed when `lexical` is encoded, the pairs' memory at its last use, passages borrow the file's text, `documents` and `lexical` go through scratch. In an update: the batch's words are numbered at once, so no token lists stay; the cutter's working memory is let go after each file; the list of new passages is made once at its full size | Build 5,735 → 3,712. Update 2,008 → 902 | **Nothing.** Same bytes, same doors |
| **2. The join, tests only** | One function that takes sorted runs, with a list of dead files, and writes the sections. No door leads to it | None. It shows whether the bytes are the same | **Nothing.** |
| **3. The join measured** | The same function on runs made from the ladder's 1 GB | None. It gives the time and the peak that all later choices lack | **Nothing** (minutes of the machine) |
| **4. A build in runs** | The writer's fresh build goes through runs and the join | 3,712 → 373 | The bound, the size of a run, whether the old path stays: [questions](#what-it-needs-from-the-maintainer) 1 to 3 |
| **5. An update in runs** | The old index becomes one of the inputs | 902 → 400 | As 4 |
| **6. The fold** | [Step 3 of incremental updates](incremental-updates.md#a-path-of-steps), with this join | 753 → 318 | The form of that page, [VQ-400](../open-questions.md#questions-of-the-design) |
| **7. Tables of files in the runs** | `pieces` | At 10 GB 2,973 → 326. At 1 GB 373 → 282 | A need above about 1.5 GB of text |

**Step 1 first,** since it is small, helps every host now, and is not undone by the rest. **Step 2 decides:** if the bytes are not the same, all the rest falls.

### What proves each step, and what would stop it

| Step | Proof | Stop |
| --- | --- | --- |
| 1 | Every file the same to the byte on the existing fixtures and on the ladder's 100 MB. Peak read before and after. A failed allocation at each point leaks nothing | A build more than 5 % slower. Less than a fifth saved at 1 GB |
| 2 | Any cut of a set of files into runs gives the same bytes as one run: one file a run; an empty run; a run whose words are all new; a word in every run; a border between `a` and `a-b`; a file with no passage. With dead files: equal to a fresh index | One byte differs with no named reason |
| 3 | The table [above](#the-agendas-sentence-held-against-the-options), at 1 GB | Over twice today's time, or the join holds more than 64 MiB |
| 4, 5 | As 2, through the real doors. A kill at each step. A full disk at each file. Readers beside it | As the agenda's sentence |
| 6 | The proofs of step 3 of the other page, and the peak | As there |
| 7 | As 4 and 5. Then 10 GB, if the maintainer lets it run | 1 GB holds over 60 MiB more than 100 MB |

**Faults to plant in step 2, one each:** the first gap of a run not coded anew; a count that takes a dead passage; a word left in the dictionary with no living entry; an average of averages; a running number of a source record that starts again at each run; a string of `state` numbered by run; two runs in the wrong order.

### How it joins the path of incremental updates

| Incremental updates | This page |
| --- | --- |
| 1, a question over two parts | Apart. Either may go first |
| 2, the form | Not touched. This page needs no form |
| **3, the small part and the fold: "passages carried from a second earlier index"** | **Is the join of step 2 here.** Written once. Its inputs are parts with a list of dead files, whoever made them |
| Its [checks V1 to V8](incremental-updates.md#one-live-version-of-each-file) before a fold is published | Several run over **all live files** at a fold. They must read the parts in step, as the join does. Held in tables they would bring the memory back. Not in the model |
| Its rule I7: memory at a fold "has a stated limit" | This page gives the limit |
| 7, bases of a bounded size | Less pressing: a fold in pieces has a bound without them. They would still save writing |

## What it costs, and what gets worse

- More is written in a build: 2.3 times. On a phone's storage that counts.
- More free disk is needed while it runs.
- A small library gains little. At 100 MB a build goes from 595 to 279 MiB, and one under 64 MiB of text is a single run.
- A build in runs is probably slower. How much is not known.
- Two paths to the same bytes must be kept equal, if the old one stays.

## What it needs from the maintainer

The questions stand with options and a recommendation in the [Report of S8-T72](../../tasks/S8-T72.md#report-author-31-dec-2026). They are not yet on the page of open questions.

1. The bound: is it 512 MiB?
2. Is twice the writing accepted for it?
3. Does today's path stay beside the new one?
4. How far: `runs` or `pieces`?
5. Does the ladder's 10 GB stage run for this?

## Not checked, and least certain

- **Time.** The weakest point. No join of many runs was made or timed.
- **10 GB.** Ten times 1 GB in every count. Different words probably grow more slowly, so `today` and `early` may be a little dear.
- **"Within 512 MiB up to" 48 GB and more** speaks of memory alone. Other limits come first: time, disk, 2³² words in one build of today's shape ([the forecast](../reviews/2026-12-27-a-seventeenth-comment-and-a-100-gb-plan-answered.md#what-stops-it-first)).
- **The different words of one run.** Taken as twice the rate of the 100 MB stage. Real text in many languages may have more.
- **The small sections' 2.5 times** was measured at 1 GB and is 0.9 at 100 MB. It decides `runs` at 10 GB, and does not touch `pieces`.
- **The host's 2.4 times** comes from one small program at 100 MB.
- **The options' figures leave out** what an allocator loses between blocks. For today's build that was about 1 %.
- **One corpus,** invented, on one machine with one system. Many rare words cost more: 11.8 MiB for each MB of text against 4.8 to 6.0 in [an earlier measurement](../reviews/2026-12-27-a-seventeenth-comment-and-a-100-gb-plan-answered.md).
- **The published method** (sorted runs joined on disk) was not looked up. No page was opened for it.
