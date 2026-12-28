# The ladder's 1 GB stage (28 December 2026)

One laptop indexed and searched 1,000,000,000 bytes of invented text. This page says what was run, what was measured, and what that does not show. [`docs/ladder/README.md`](../../../docs/ladder/README.md) says how a stage is run, and [`harness.md`](../../../docs/ladder/harness.md) what each figure means. The task is [S9-T29](../../../docs/tasks/S9-T29.md).

**Every figure of the report was held against the runs' own records, and counted again where they allow it. Nothing differs, in a gate or elsewhere.** The records keep no single time of the load's or FTS5's questions, so those percentiles, and the load's counts of answers in time, are as the harness worked them out. Three things in the report are easy to misread:

- **The MCP call's 0.409 s is way c's**, on an index with 54 % of the text. The report keeps only the last run's call. On the whole index it took 0.929 s (way a) and 0.906 s (way b) (`check.json`, `mcp.seconds`).
- **"Files indexed 73,773" counts one control**, an empty file with no passage. The eligible files are 73,772, and all are indexed.
- **Way a's 49.2 s is the sum of its eight batches.** The whole step took 98.0 s (the step log): the rest is the harness's own work.

The two report files are as the tools wrote them, byte for byte:

| File | SHA-256 |
| --- | --- |
| [`report.md`](report.md) | `d078bdf1f898950a8492fdb7dadc0f28ff7b22eda3f39b8298a8ff11ecd52c00` |
| [`report.json`](report.json) | `2561f1006e73ba90069f6ca7b4c604dd0529198a6b7d2b2d7815949b8031f32d` |

The records themselves (`settings.json`, `corpus.json`, `build.json`, `check.json`, `load.json`, `control.json`, `ledger.jsonl`) stay on the machine. Below, a file name with `g1a`, `g1b` or `g1c` means that run's record. MB and GB are decimal; MiB and GiB are binary.

## What was run

- **Commit** `f352e04fb0ce9f39f2121f489fd5ae694e113df8` (`build.json`, `commit`, all three runs). The engine is package 0.14.8, built from it in ReleaseFast. The tools are those of [S9-T28](../../../docs/tasks/S9-T28.md).
- **Machine:** Apple M5 Pro, 48 GiB, macOS 26.6.2, zig 0.16.0 (`report.json`, `machine`).
- **Three runs,** one for each way of writing: `g1a` (way a: batches named by a host), `g1b` (way b: one bulk build with the limit raised), `g1c` (way c: the folder command at its default limit, a control expected to stand still).

The steps ran one after another, while no other gated work ran:

| Step | Seconds | Load average (1 min) at its end |
| --- | --- | --- |
| preflight | 0.1 | 4.69 |
| `g1a` corpus (made) | 69.2 | 18.56 |
| `g1a` validate | 3.1 | 18.56 |
| `g1a` build | 98.0 | 12.94 |
| `g1a` check | 405.3 | 2.32 |
| `g1a` load | 151.9 | 2.67 |
| `g1a` control (FTS5) | 417.2 | 2.40 |
| `g1b` corpus (found), validate | 0.2, 3.0 | 2.40, 2.29 |
| `g1b` build | 73.3 | 2.19 |
| `g1b` check | 828.7 | 3.97 |
| `g1c` corpus (found), validate | 0.2, 3.1 | 3.97, 3.97 |
| `g1c` build | 41.5 | 3.69 |
| `g1c` check | 182.1 | 3.58 |
| report | 0.5 | 3.58 |

Source: the step log, which stays on the machine. Every step ended with status 0. Way c's build is reported *failed* in its record, as a control that stands still should be.

**No run's index was cleared between the ways,** though [the ladder's page](../../../docs/ladder/README.md) says to. The three indexes and the control lay on the disk together: 8.61 GB, or 9.67 GB with the corpus and the records (the files' sizes, added up; 9.2 GiB as the disk counts blocks).

**Settings** (`settings.json`; the three runs differ only in the way): seed 20261227; rare share 0.1; scale 1; batches of at most 536,870,912 bytes; way b's and way c's limits not given (the tool then gave way b 1,062,065,688 bytes, `g1b/build.json`, `max_total_bytes`); memory line 25,769,803,776 bytes (24 GiB); 6 hours for one engine process; index ratio 1.886, measured at 100 MB; load rates 10 and 100 a second for 60 s each; 20 s on the library; 3 questions of each kind for the search without an index; 10 results asked, 50 kept for the exact plan.

## The figures

### Files and bytes

| | Files | Bytes | Read from |
| --- | --- | --- | --- |
| Offered | 73,778 | 1,010,492,488 | the manifest |
| Eligible | 73,772 | 1,000,000,000 | the manifest |
| Indexed, ways a and b | 73,773 | 1,000,000,000 | `g1a`, `g1b` `build.json`, `indexed_paths` |
| Indexed, way c | 40,376 | 536,863,431 | `g1c/build.json`, `indexed_paths` |

Way a left out five files, all of them controls (`g1a/build.json`, `left_out`): three `invalid_utf8`, one `too_large`, one left out by the host because it could not be read. Of the six controls, way a has 3 that do not agree with the manifest (a PDF and an image called `invalid_utf8`, and the empty file listed as indexed). Ways b and c have 1 (the empty file) (`build.json`, `corpus_controls`).

### The builds

From each run's `build.json`:

| | Way a | Way b | Way c |
| --- | --- | --- | --- |
| Status | done | done | failed: no progress |
| Batches or runs | 8 | 1 | 2 |
| Seconds, added over them | 49.2 | 24.9 | 14.2 |
| Bytes written | 11,162,164,234 | 1,871,990,784 | 988,921,856 |
| Highest footprint, MiB | 2,646.0 | 5,788.6 | 3,017.5 |
| Highest folder size, bytes | 5,119,940,019 | 1,871,226,012 | 988,345,783 |
| Passages | 1,036,061 | 1,036,061 | 580,045 |
| Index bytes for each byte of text | 1.8713 | 1.8712 | 1.8320 |

Way a's footprint includes the host's request. Way b was followed by one more run with `--update`, for the reasons of the files left out: 2.06 s, 40,960 bytes written (`reasons_call`; its bytes are in the table, its seconds are not).

Way a, first and last batches (`g1a/build.json`, `rows`):

| Batch | New text, MB | Files | Passages held after it | Generation, MB | Written, MB | Highest footprint, MiB | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 131.2 | 9,995 | 133,545 | 247.0 | 247.3 | 1,285.5 | 4.39 |
| 7, the last full one | 146.1 | 10,000 | 985,889 | 1,783.4 | 2,245.4 | 2,646.0 | 8.13 |
| 8 | 47.3 | 3,778 | 1,036,061 | 1,871.3 | 2,355.9 | 1,336.3 | 5.42 |

Each batch writes the whole index again: batch 8 added 47.3 MB of text and wrote 2,355.9 MB.

The whole stage wrote 22,580,798,864 bytes (`ledger.jsonl`, its five lines added up): corpus 1.03 GB, way a 11.16, FTS5 7.53, way b 1.87, way c 0.99.

### The gates

| Gate | Failures | Taken over | Made of |
| --- | --- | --- | --- |
| Expected place missing | 0 | 4,436 answers | 402 way a's check, 3,632 the load, 402 way b's check |
| Citation unreadable | 0 | 52,320 passages | 5,360, 42,270, 4,690 |
| Label leak (way a only) | 0 | 47,630 passages | 5,360, 42,270 |
| Difference from the exact plan | 0 | 1,227 comparisons | 402 way a against way b; 21 way b against the search without an index; 402 and 402 the serve door against the command line |
| File silently missing | 0 | 147,544 | 73,772 files, for way a and for way b |

Counted from `serve_checks`, `plan_answers`, `oracle` and `doors` in `check.json`, `checks` in `g1a/load.json`, and `build.json` against the manifest. Ways a and b also agree on all 402 questions at 50 results deep.

Two notes that the gates do not show:

- **67 labelled files of way a are counted as indexed by name,** not by asking the index: `list-files` shows them to no caller without the label (`g1a/build.json`, `labelled_by_name`). Each is the only place of one labelled question, and way a's check found all 67 in the first ten.
- **No answer had fewer than ten results,** in 5,232 answers (`results`).

These recounts trust what the harness recorded for each answer: whether a place was found, whether a passage read back. The passages were not read against the corpus a second time.

**The two rules for reading a report** ([S9-T28](../../../docs/tasks/S9-T28.md), ruling 52):

1. *"Correctness: pass" is believed only when ways a and b are both named and checked, and the list of what was not measured has no line beginning "the comparison of way".* Both are named and checked. The list has nine lines and none begins so. **The rule holds.**
2. *The load's table is read beside the verdict.* It shows no error, no refusal and no wrong answer. It also shows that at 100 questions a second almost nothing was answered in time, **which the verdict "pass" does not say.**

### The load

From `g1a/load.json`, `rows`. A question's time counts from when it was due. The deadline is 0.25 s.

| | Serve, 10 a second | Serve, 100 a second | Library, 4 threads, 100 a second |
| --- | --- | --- | --- |
| Offered | 600 | 6,000 | 2,000 |
| Offered with an answer in the corpus | 515 | 5,141 | 1,708 |
| Whole, in time | 451 | 5 | 0 |
| Part, in time | 64 | 2 | 0 |
| No answer expected, in time | 85 | 1 | 0 |
| Wrong, refused, error | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| Too late | 0 | 1,640 | 1,979 |
| Never sent | 0 | 4,352 | 21 |
| Answered in time, of those offered | 100.00 % | 0.13 % | 0.00 % |
| Whole and in time, of those offered | 75.17 % | 0.08 % | 0.00 % |
| p50 / p95 / p99, ms | 47.7 / 59.7 / 60.9 | 10,209.3 / 10,371.3 / 10,418.9 | 1,996.1 / 2,882.8 / 2,917.0 |
| Sent after due, p95, ms | 0.5 | 10,218.5 | 2,838.4 |

The times are of answered questions only. All 4,227 answers that arrived were judged, late ones too: 3,201 whole, 431 part, 595 to questions with no answer; 0 leaks and 0 unreadable citations. Every "part" is a two-file question with one of its two places.

### Found in the first ten

Needles found whole, of 67 of each kind (`check.json`, `serve_checks`; `control.json`, `checks`). Ways a and b have the same figures.

| Kind | Ways a and b: first 1 / 3 / 10 | FTS5: first 1 / 3 / 10 |
| --- | --- | --- |
| identifier | 55 / 67 / 67 | 55 / 67 / 67 |
| name | 32 / 66 / 67 | 30 / 66 / 67 |
| changed | 60 / 67 / 67 | 57 / 67 / 67 |
| labelled | 32 / 63 / 67 | 30 / 59 / 67 |
| two files, both places | 0 / 8 / 19 | 0 / 8 / 19 |
| file name only (file found) | 67 / 67 / 67 | 0 / 0 / 0 |

FTS5 as built here does not index file names. Of the 67 two-file questions, ways a and b have at least one place in the first ten for all 67.

### The controls

- **SQLite FTS5** (`g1a/control.json`): built in 41.5 s; 2,095,259,648 bytes; 7,532,079,404 bytes written; 1,036,061 passages. A question: p50 767.8 ms, p95 1,081.3 ms. Settings: SQLite 3.51.0, `unicode61`, detail full, its own copy of the text, WAL, `synchronous` FULL, default merges with no `optimize` run, one checkpoint at the end, counted in the build.
- **The engine's search without an index** (`g1b/check.json`, `oracle.seconds`): 21 questions, median 19.95 s, from 19.87 to 20.07 s. Each reads the whole folder.
- **MCP:** one call for each way, answered. Only that a reply came is checked.

## Way c's stand-still

The folder command was given the whole folder, `--keep-generations 2 --filename-index`, and no `--max-total-bytes` (`g1c/build.json`, `arguments`, `limit_bytes`). So the engine's default held: 512 MiB, or 536,870,912 bytes.

- **Run 1** indexed 40,376 files with 536,863,431 bytes and named 33,397 as `budget_exhausted`. It stopped 7,481 bytes short of the limit; the next file in path order has 139,084 bytes. Every file it took comes before every file it left, in path order.
- **Run 2,** the same with `--update`, reported 40,376 unchanged, 33,397 `budget_exhausted` and nothing added. It published no generation. The harness then stopped, with 463,136,569 bytes owed.

Two sentences of [`docs/incremental-indexing.md`](../../../docs/incremental-indexing.md) explain it:

- on `max_total_bytes`: "once this many bytes have been read from disk in *this run*, every remaining candidate file is left out of this generation and reported as `budget_exhausted`";
- on an update: every candidate file "is still **read and SHA-256 hashed on every run**".

So the second run spends its whole allowance reading again what is already indexed. **The behaviour follows from the page, but the page does not say it plainly.** It also says a file left over "is eligible again on the next run", and calls it "skipped for now, try `--update` again". A reader could take that to mean that repeating the command finishes the folder. At the same limit it does not. No page was found that says so outside the ladder's own pages and the task files. This is reported here and not mended.

## Where a question's time goes at 1 GB

A small measurement by the author of this page, after the stage. It is no part of the report. Way b's index, the same library, one handle, one thread, while no other gated work ran (load average 3.64 at the start, 3.52 at the end). The clock holds the `ss_query` call alone: no door, no queue, no reading of the answer. The search field is `both` and ten results are asked, as in the harness. Each question was asked once unmeasured, then 21 times in a row; the figure is the median. The three needles of each kind are the first, the middle and the last.

**The passages that hold a word.** No documented call gives this number directly. `status` gives totals only, and `find` leaves out a second passage that holds the same lines. The counts here are from the FTS5 control, which holds the same passages. Its totals equal the index's `status` exactly: 6,288,189 terms and 132,195,047 postings.

| Question | Median, ms | Passages holding each word, added up |
| --- | --- | --- |
| (i) one made-up word, in one file | 0.05 | 1 |
| (ii) one identifier (`QXL-00000-4255`) | 0.12 | 279 |
| (v) `the` alone | 6.33 | 872,197 |

| Kind, three questions each | (iii) Whole question, ms | Passages, added up | (iv) Common words out, ms | Passages, added up |
| --- | --- | --- | --- | --- |
| identifier | 18.00 to 18.04 | 1.65 million | 0.38 to 0.40 | 10,669 to 11,206 |
| name | 29.70 to 30.03 | 2.77 million | 0.19 to 0.20 | 7,416 |
| two files | 15.13 to 15.22 | 1.31 million | 0.55 to 0.58 | 14,890 to 14,891 |
| changed | 34.58 to 34.61 | 2.83 million | 2.61 to 2.74 | 137,036 to 137,037 |
| no answer | 30.70 to 30.77 | 2.71 million | 0.18 | 242 to 243 |
| file name only | 34.94 to 35.43 | 2.89 to 2.96 million | 2.17 to 2.56 | 113,224 to 178,230 |
| labelled | 30.31 to 30.39 | 2.80 million | 0.12 to 0.13 | 225 |

The words of the first question of each kind, with the passages that hold each (of 1,036,061):

| Kind | Words taken out in (iv) | Words left |
| --- | --- | --- |
| identifier | which 422,411; has 341,783; the 872,197 | pump 153; service 10,083; tag 154; qxl 228; 00000 2; 4255 49 |
| name | who 277,966; is 752,754; the 872,197; of 855,404 | keeper 7,259; jawuhaxu 2; lighthouse 155 |
| two files | which 422,411; the 872,197 | town 14,583; hosts 76; hejohoji 3; festival 228 |
| changed | on 648,291; which 422,411; is 752,754; the 872,197 | day 19,921; woqiquwu 3; meeting 57,225; held 48,689; now 11,198 |
| no answer | what 318,186; was 667,611; the 872,197; of 855,404 | colour 81; handle 80; quhixehi 1; lantern 80 |
| file name only | which 422,411; that 731,568; the 872,197; is 752,754 | file 24,767; records 6,368; qejejiqo 0; shelf 73,178; 10 73,917; sealed 0 |
| labelled | what 318,186; is 752,754; the 872,197; of 855,404 | combination 75; jixawaxe 2; vault 148 |

The words taken out are the ten that stand in more than 100,000 passages. They were chosen from the counts, before any time was seen.

**What it shows.** On this index a question's time follows the number of passages that hold its words. Whole questions took 15 to 35 ms, 10.7 to 12.2 ns for each passage counted. Without the ten common words the same questions took 0.12 to 2.7 ms.

**What it does not show:**

- *Whether the answers stay as good without those words.* The two answers were not compared.
- *Why the load's p50 at 10 a second (47.7 ms) is longer.* That was way a's index, which holds labels, through the HTTP door, with the reply read. The parts of the difference were not measured.
- *A question asked cold.* The handle's first question took 250.1 ms. Asked in turn with the other 44 rather than in a row, the whole questions keep their times (15.2 to 35.1 ms), the shortened ones take longer (0.14 to 4.02 ms), and `the` alone takes 11.53 ms. The handle keeps some decoded lists; how much each case owes to that was not measured.

## What this stage does not show

- **The gates speak of ways a and b.** Way c's index holds 40,375 of 73,772 eligible files (54.7 %) and 53.7 % of the bytes: the first part of the folder in path order, with none of the rare track and no labelled file. Its "found" figures in the report are of that part. It holds the places of 48 identifier, 49 name and 39 changed needles, and found all of them in the first ten. It holds no labelled and no file-name needle. Of the two-file questions it holds both places for 35 and found both for 11.
- **The load asked 469 distinct questions again and again:** 8,600 were offered in three rows, all from the same 469.
- **The FTS5 time and the engine's times are not like for like.**
  - *FTS5's clock* starts before a Python function and stops after it: cutting the words, the SQL query, ten passages fetched, Python objects made. One thread, one question at a time, each asked once, in the process that had just built the index. No door and no JSON.
  - *The engine's clock in the load* starts when the question was due and stops when the reply has been read as JSON: the wait in the queue, a thread's start, the call, and on the HTTP arm a new connection. The library arm holds no connection, but four threads call at once.
  - The `check` step kept no time for a question.
- **One run, no repeat.** No spread is known for any time or footprint.
- **The load average was high at the start:** 17.40 when way a's build began, 12.94 when it ended, 14.79 when its check began, 2.32 when that ended (`g1a`, `loads`). What raised it was not recorded. It could touch the making of the corpus, way a's build seconds and way a's check. The load step began at 2.32. Way a's batches used 48.2 s of processor time in 49.2 s.
- **Every question with no answer got results:** 729 of 729 answers, of 67 distinct questions. No gate counts that.
- **Nothing here is a phone's.**
- **The text is invented and English.** Every place is a planted line.
- **No updates, no deletions, no reader held open during a write, no model.** The report's own list of what was not measured is longer.

## Forecasts for 10 GB

**Nothing in this section is a result.** Each line is arithmetic from smaller sizes.

### Way b's footprint: about 56 GiB

| Text, MB | Highest footprint, MiB | Source | The fitted line gives |
| --- | --- | --- | --- |
| 12 | 74.4 | S9-T28, Test, point 4 | 83.6 |
| 25 | 153.5 | the same | 158.7 |
| 50 | 309.0 | the same | 303.1 |
| 100 | 601.3 | the same | 591.8 |
| 1,000 | 5,788.6 | `g1b/build.json` | 5,789.6 |

- **The line** (least squares, five points): MiB = 14.3 + 5.775 × MB.
- **At 10,000 MB:** 14.3 + 57,753 = 57,767 MiB, or **56.4 GiB.** The machine has 48 GiB, the memory line is 24, and the laptop of the plan has 16.
- **It passes** 16 GiB near 2.8 GB of text, 24 GiB near 4.3 GB and 48 GiB near 8.5 GB.
- **A check inside the range:** way c's first run, the same command over 536.9 MB, took 3,017.5 MiB. The line gives 3,114.9.

*What would make it wrong:* the 1 GB point decides the line almost alone; 10 GB is ten times beyond it; the number of new words may grow otherwise; and the footprint may stop growing in a line once memory is short.

### Way a's bytes written: about 890 GB

- **Measured:** batch 1 wrote 1.884 bytes for each byte of text held; batches 2 to 8 wrote 2.359 for each byte of text held after them (all between 2.352 and 2.374).
- **Batches:** 737,720 files (ten times this stage's) at 10,000 changes a batch make 74, each of 135.6 MB. The text held after each batch, added over the 74, is 376.1 GB.
- **Bytes:** 1.884 × 0.136 GB + 2.359 × 376.0 GB = **887 GB.** With the mean of this stage's full batches (136.9 MB) it is 896 GB.
- **Against the limit of 1 TB:** 887 GB is under it. The tools add a fifth before they compare: 1,065 GB, over it.
- **By the tool's own rule** (the index at the measured ratio 1.871, times 1.42 for scratch, for each batch): 985 to 1,009 GB for 73 or 74 batches, and 1,182 to 1,211 GB with the fifth. **The tool refuses it.**

*What would make it wrong:* another batch size (fewer and larger batches write less, but 10,000 changes is the engine's cap); a file count that is not ten times this one; another ratio of index to text.

### Way a's seconds: about 30 to 65 minutes

- **From the per-batch rows:** seconds = 0.08 + 3.94 for each GB held after the batch + 29.8 for each GB new in it. The fit is within 0.15 s of all eight rows. Over the 74 batches it gives 1,787 s, **30 minutes;** the last full batch takes about 44 s.
- **In proportion to bytes written,** the rule S9-T28 used: 49.2 s for 11.16 GB gives 3,914 s for 887 GB, **65 minutes.**
- The harness's own work between batches is not in either.

*What would make it wrong:* this stage's index fitted in memory many times over. At 10 GB one generation is about 19 GB and three can lie on the disk, so reads may come from the disk. Way a's seconds were also taken under the high load average.

### A question's time: 150 to 350 ms, if the words stay as common

- **From the 21 whole questions:** ms = −0.9 + 11.78 for each million passages counted (within 2.2 ms of all 21).
- **If each word stands in the same share of passages,** ten times the text gives 13.1 to 29.6 million, so **153 to 347 ms** for one question alone on one handle. No door and no queue are in it.

*What would make it wrong:* it is a line through one size, carried ten times. The one growth that was measured is smaller: the serve door's p50 at 10 a second went from 7.2 and 8.3 ms (100 MB, two runs) to 47.7 ms here, about six times for ten times the text. If the index no longer fits in memory it could be longer.

## What a 10 GB stage would add, and what it would not

It would add:

- a measured footprint, time and bytes written at 10 GB, for a way that can be run there, or the point where it stops;
- whether an index with a section file over 4 GiB opens and answers; this stage's largest was 1.16 GB;
- a measured question time at ten times the passages;
- the gates over needles planted through ten times the text.

It would not add:

- questions of another kind, another language or a real person's text;
- a spread, unless it is run more than once;
- updates, deletions or a reader held open during a write;
- anything about a phone;
- a like-for-like time beside FTS5, unless the clocks are changed.

## Questions for the reviewing agent

1. **Are the gates' denominators the right ones?** 4,436 answers come from 402 distinct questions with a place, asked of two ways and repeated by the load. 73,772 files are counted twice.
2. **Does the narrowed gate "expected place missing" hide a fault at this size?** It asks for one of the two places of a two-file question (S9-T28, rulings 27 and 34). Both were in the first ten in 202 of 729 answers: 19 of 67 distinct questions, against 13 of 20 at 100 MB.
3. **Can this load say anything about 100 questions a second when a question takes about 48 ms?** The serve door answers one connection at a time. At 100 a second it answered 1,648 of 6,000, almost all late. Is a rate near what the door can do the more useful one?
4. **Is the FTS5 control a fair one, and what would make it fairer?** For example the same clock and door for both, file names indexed, an `optimize` run, a larger page cache, more than one repeat, a second process.
5. **Does the forecasts' arithmetic hold?** In particular the line for way b, which rests on one large point, and the two rules for way a's seconds, which differ by a factor of two.
6. **Does it matter that no index was cleared between the ways,** or that way a ran first, under the high load average?
7. **Should 729 answers to questions with no answer stay outside every gate?**
8. **Is it enough that the recount trusts the harness's own judgement of each answer?** The kept answers and the corpus allow an independent check.
