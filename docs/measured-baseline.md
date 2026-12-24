# The measured baseline: what today's `searchd` costs, from outside the process

S7-T3. **Read this first.** These tables were taken on a machine that was not quiet. Across the 203 cells of the main run the
1-minute load average at a cell's start or end ran from 2.46 to 4.79 (median at the start 3.08; the larger of the two for
each cell, share of cells by load band: under 3: 24 %; 3 to under 4: 72 %; 4 to under 5: 4 %; 5 and over: 0 %). The processes the cells most often recorded as busiest, apart from the
harness, were `fseventsd` (a system service, the file-system event service; in 203 cells, 52 % to 119 % of a core by `ps`)
and, in 178 cells, `other`, which stands for processes outside the system directories (their names are not kept in this
repository). `fseventsd` could not be stopped without a restart by the maintainer and was not measured further. **The machine's
memory was also under pressure** (this is not in the cells: no memory-pressure figure from the run itself exists).
At review time, swap was 7.6 of 8 GB used and the file cache held less than the 100,000-file folder needs with this file
system's page size, so three plain reads of that folder in a row each read it from storage; that is why three cells
cannot be warmed here (they are marked NOT WARM) and why their times include storage reads. Recording memory pressure
per cell is a harness change for the rerun (not done here). So no cell is labelled baseline (load under 2.0 at its
start and end): 203 cells are labelled **loaded** (load from 2.0 up to 7.0 at both ends), 0 **trial** (7.0 or more),
and each table is headed by how many of its cells carry each label and the range of load they saw. Sizes, bytes written
and peak memory do not depend on that load. **Times do**: section 7.6 gives how far repeated cells differ. A rerun on a
restarted machine is owed and is one command: `python3 scripts/measured_baseline.py --searchd BIN --scratch SCRATCH
--rerun-loaded` (it replaces each loaded cell with a baseline cell if the machine is quiet).

This document says what each table measures and what it does not, on what machine and folders, and how to run it
again. It sets no target and gives no verdict on the engine: thresholds belong to the tasks that will be judged by
these numbers. The harness is `scripts/measured_baseline.py` (standard library only, no engine code changed). The
203 cells of the main run were taken by commit `c1ef0eb4` (`docs/evidence/s7-t3/environment.json`, `tracked_tree_changed:
false`); six small cells added in the second rework (`sharing/f10000/{first,middle,last}-file`, `sharing/f10000/one-small`
again, `growth/f10000/ten-apply`, `floor/serve`) by commit `04bef8a3` (`docs/evidence/s7-t3/rework2/environment.json`,
`tracked_tree_changed: false`). The cells' summaries are in [`docs/evidence/s7-t3/`](evidence/s7-t3/). Each cell also
records the two busiest other processes (system processes by name, anything else as `other`, with the CPU share from
`ps`) at its start.

S7-T4 puts SQLite FTS5 beside the engine on the same folders, with the same harness: [`engine-comparison-fts5.md`](engine-comparison-fts5.md).

## 1. The machine and the build

| | |
| --- | --- |
| Model | an Apple-silicon Mac, model identifier family Mac17 |
| Memory, CPUs | 48 GiB, 18 |
| Operating system | macOS 26 (Darwin 25.6) |
| File system | APFS (the scratch volume) |
| Python (harness) | 3.9.6 |
| `searchd` | `zig build -Doptimize=ReleaseFast` from the commit named in `docs/evidence/s7-t3/environment.json`, with its sha256 |

No machine name, serial number, user name or home path is recorded. Linux figures are not part of this task; the
harness imports and starts on Linux, and the measures that exist only on macOS (the storage counters, the exit clock)
read "not measured on this platform" there.

## 2. What is measured, and how

- **Wall time** of a child: this process's monotonic clock from just before the spawn to the child's exit (macOS:
  `kqueue` `NOTE_EXIT`, so the clock stops at the exit). Of a `serve` request: at the client, from the write of the
  request line to the end of the response line, the client's pipe round trip and read loop included: the harness's own floor against a stand-in server that answers at once is the cell `floor/serve` (section 6, above the answering table).
- **CPU time and peak memory** of a child: `wait4` resource usage of that child alone (`ru_utime`, `ru_stime`,
  `ru_maxrss`). For `serve`: the peak at exit. Under memory compression a resident peak can read lower than the process's footprint (not measured here).
- **Bytes written** to the index: the bytes of the files an operation created or changed in the index directory (a
  listing of name, size and modification time before and after). Beside it, two process counters (macOS
  `proc_pid_rusage`, read from the exited, not yet reaped child): bytes sent to the storage device and bytes the
  process asked to write.
- **Bytes read**: the same call's count of bytes that came from the storage device. It counts in 4 KiB units per small
  file and reads about zero for a warm file cache. **"Bytes the process asked to read" is not measured**: macOS offers no
  counter for it without elevated rights (`ru_inblock` and `ru_oublock` are zero, `fs_usage` needs root).
- **Warm** (what a cell's "warm" column says). Every cell is a new process (or, for `serve`, a new session) started with
  the file cache as the system leaves it; **nothing here empties the cache**, and nothing can promise what the system
  keeps. The harness reads the files a cell will need once, unmeasured, before the timed runs: the source folder before a
  build and before an update-family cell, the cloned index and the changed files before each timed update, apply,
  `apply_changes` or keep-generations run, and it sends one unmeasured request of the same kind before the timed
  requests of a `query` or no-index `search` cell. Every timed run records the bytes the child read from storage (the
  macOS counter above); the tables print their median, and a cell is marked **NOT WARM** if that median exceeds 5 % of
  its index directory (update, apply, keep-generations, `query`) or its source folder (build, no-index `search`) and
  64 KiB. `serve` cells have no per-request counter and read "n/a (serve)".
- **A cell** is p50 and p95 over its n runs or requests with the minimum and maximum beside them (nearest-rank
  percentiles), the load average at its start and end, the time, and the label.
- **Index size by section**: measured since S7-T3a (section 9). The tables give the index directory's size by file
  (documents, lexical, profile, source, state, manifest) and, since S7-T3a, one table of it by file and share for each
  build cell.

## 3. The folders

All generated, none committed; the generators and their arguments are in the evidence. `f1000`, `f10000` and
`f100000` come from `scripts/gen_timing_corpus.py` (Markdown files of 0.9 to 1.7 KB with 24 vocabulary words per file, drawn from a pool that grows with the file count
but not in proportion past 10,000 files: the engine's `terms` count is 24,057 for 1,000 files (24.1 per file; `build/f1000`), 240,057 for 10,000 files (24.0 per file; `build/f10000`), 1,331,057 for 100,000 files (13.3 per file; `build/f100000`);
the lexicon, and so the index, grow with the generator's vocabulary, not as a natural folder's would);
`heavy` from `scripts/gen_heavy_tail_corpus.py` (10,000 files, log-normal sizes with median 3 KiB, eight fixed tail
files of 2 to 8 MiB, just under and just over the 10 MiB per-file limit, 830 nested directories of uneven depth and
width, Markdown, plain text and source files; its eight largest files hold 54.5 % of its bytes, so its build, memory and index against `f10000` are mostly those eight files); `judged-text` and `judged-local` from the generators of the two judged
sets (the 270-file folder of the 181 questions and the 198-file folder of the 58 cases).

| Folder | Generator and arguments | Files | Bytes | Largest file | Generation time |
| --- | --- | ---: | ---: | ---: | ---: |
| `f1000` | `gen_timing_corpus.py 1000 24000` | 1,000 | 916,353 | 1,629 | 0.11 s |
| `f10000` | `gen_timing_corpus.py 10000 240000` | 10,000 | 8,932,167 | 1,751 | 1.01 s |
| `f100000` | `gen_timing_corpus.py 100000 1331000` | 100,000 | 82,786,726 | 1,743 | 10.52 s |
| `heavy` | `gen_heavy_tail_corpus.py 10000` | 10,000 | 111,587,601 | 10,489,856 | 3.16 s |
| `judged-text` | `gen_text_search_corpus.py ` | 270 | 141,870 | 28,338 | 0.04 s |
| `judged-local` | `gen_local_context_corpus.py ` | 198 | 14,793,227 | 11,534,336 | 0.48 s |

**What the generated folders lack, from counts the harness computes** (`docs/evidence/s7-t3/requests/<folder>.df-profile.json`, words of 3 letters or more; df is the number of files holding a word):

| folder | files | widest gap between two consecutive df values (from 2 up) | words at the df below / above it | band `in-2-to-0.5pct`: words, df range, df of its requests | band `in-0.5-to-10pct`: words, df range, df of its requests |
| --- | ---: | --- | --- | --- | --- |
| `f1000` | 1,000 | 125 to 698 files (nothing between) | 1 / 1 | 18,255 words, 2 to 5, requests 2 to 5 | 4,611 words, 6 to 63, requests 6 to 8 |
| `f10000` | 10,000 | 14 to 625 files (nothing between) | 4 / 30 | 227,378 words, 2 to 14, requests 2 to 6 | 30 words, 625 to 625, requests 625 to 625 |
| `f100000` | 100,000 | 21 to 6,250 files (nothing between) | 2 / 30 | 1,324,101 words, 2 to 21, requests 4 to 9 | 30 words, 6250 to 6250, requests 6250 to 6250 |
| `heavy` | 9,998 | 2 to 3 files (nothing between) | 276 / 240 | 937 words, 2 to 49, requests 2 to 12 | 19,672 words, 53 to 998, requests 112 to 375 |

So on the timing folders there are words in a handful of files and words at a fixed share of them, and the band's requests (spread evenly over the band's words, which are mostly the rarest) show only the lowest df of the band. The judged folders carry no bands.

## 4. The requests, and the bands they are grouped by

On the four folders that are not judged, the harness derives a fixed list of requests from the folder's own text
(same folder, same list; `requests/<folder>.json` in the evidence). Each request carries the number of files that hold
its words (`df`), and the tables group requests by that number, not by a word like "rare":

| Band | Requests | Rule |
| --- | --- | --- |
| `in-1-file` | up to 5 single words | held by 1 file |
| `in-2-to-0.5pct` | up to 5 | held by 2 files, up to 0.5 % of the folder's readable files |
| `in-0.5-to-10pct` | up to 5 | above 0.5 % up to 10 % |
| `in-over-10pct` | up to 5 | above 10 % |
| `in-no-file` | 2 | a word that occurs nowhere |
| `phrase` | 3 | two adjacent words that occur (the files that hold them adjacent are counted) |
| `never-together` | 3 | two words each in 1 to 3 files that share no file |

A band for which a folder has no word is printed empty. Single words are spread evenly over the band's words (sorted
by number of files, then alphabetically). On the two judged folders the requests are the judged ones: the 181
questions' `query` field, and the 58 cases' requests in the "nearest today" way (the scorer's own request table,
imported); they carry no band.

## 5. The cells and the three ways of answering

- `build/<folder>`: `searchd index <folder> --out <new directory>`, five runs; the index's size by file.
- `update/<folder>/<operation>`: `searchd index <folder> --out <copy of the starting index> --update` after the folder
  was changed (one small file; on `heavy`, one of the largest that stays under the limit after the change; 1 % of the
  files changed, deleted or renamed, every 100th readable file from the 8th; one renamed; nothing). Five runs, each on
  a fresh copy of the same starting index (a copy-on-write clone), the folder put back after each run.
- `apply/<folder>/<operation>`: the path of a host that hands the engine the changes itself, `searchd apply <copy>
  --changes <file>`. The harness writes the request file (size in the table); a changed file travels as base64 content
  on the index's own root. One small file, 1 % changed, 1 % deleted. Five runs from a fresh copy.
- `applyserve/<folder>/<operation>`: the same request as one `apply_changes` call to `searchd serve --allow-write`
  (the server offers it without a host library); the time is the request's, at the client, the process's own wall
  time is in the cell file as `process_wall_ms`.
  *7 Dec 2026:* the `applyserve` rows (peak memory and wall time), section 7.1's `applyserve` timings and section 7.3's memory of `serve` are `main`'s figures from before [S6-T33](tasks/S6-T33.md), which changed a server's memory and its write time (a write on a 20,002-document index is about 14 ms slower, and memory no longer climbs across writes). No figure here is edited.
  *7 Dec 2026:* the update memory figures here (peak memory of the `update`, `apply` and `applyserve` rows) are `main`'s from before [S6-T34](tasks/S6-T34.md), which streamed the merge: at 100,000 files the peaks of one changed file fell by about a third (1,010 to 669 MiB, 890 to 549, 1,209 to 867) and the wall times stayed within 6 % of `main`'s. No figure here is edited.
  *10 Dec 2026 (dated notes added after S6-T32 and S6-T35 to S6-T39; no figure here is edited and none was measured again for them; each figure below is quoted from the task's Merge section, except S6-T32's limit, which is `rpc.max_line_bytes`, `zig/src/interfaces/rpc.zig` line 441; macOS arm64):*
  - [S6-T32](tasks/S6-T32.md) (merged 7 Dec; the limit is `rpc.max_line_bytes`, `zig/src/interfaces/rpc.zig` line 441): a request line of 8 MiB (8,388,608 bytes) or more is refused on `searchd serve`, its HTTP front end and `searchd mcp` alike; `serve` answers with an error and reads on. Section 7.1's statement that `serve` exits at 1 MiB with no answer is `main`'s before this change.
  - [S6-T35](tasks/S6-T35.md) (merged 8 Dec): an open handle's footprint (the Merge section's figures, from the Report's `measure_open.py`; `docs/zig-engine-api.md` and `docs/zig-rpc-service.md` quote `tests/test_library_memory.py`'s 211.5, 29.5 and 91.1: two measurements of the same thing): 29.5 MiB against 91.2 at 24,000 files of text with natural word frequencies, 211.4 against 299.3 at 24,000 term-heavy files, 344.4 against 488.5 at 2,000 larger files.
  - [S6-T36](tasks/S6-T36.md) (merged 8 Dec): a fresh build's peak physical footprint (`searchd`): 598.8 MiB against 1,122.0 at 24,000 small files; 899.2 against 1,475.9 at 2,000 larger files; 149.1 against 222.2 for one file just under 10 MiB; build time unchanged within 3 %.
  - [S6-T37](tasks/S6-T37.md) (merged 8 Dec): the rise of a write over an existing index, at the twelfth slice of twelve through the library: 155.2 MiB against 240.3 on term-heavy small files, 128.9 against 187.0 on text with natural word frequencies, 225.4 against 403.0 on larger files; the write's time unchanged within 5 %.
  - [S6-T38](tasks/S6-T38.md) (merged 9 Dec): the rise at the twelfth call of 2,000 files, by the kernel's per-call maximum (a different measure from S6-T37's rise above): 91.0 MiB against 155.3, 72.0 against 129.0, 101.2 against 225.4; 139.3 against 305.0 at the twenty-fourth call of the term-heavy series.
  - [S6-T39](tasks/S6-T39.md) (merged 9 Dec): the space and bytes a write over an existing index needs, at the twelfth call of 2,000 files: free space 97.5 MB against 189.7 on term-heavy small files, 66.4 to 69.9 against 134.5 on natural text, 190.0 to 190.5 against 379.9 on larger files (the builder 190.0, the validator 190.2, the reviewer's generation 190.5; `docs/zig-engine-api.md` quotes the builder's 190.0); bytes written 136.7 MB against 228.9, 80.9 against 145.4, 270.5 against 460.5; memory unchanged. Section 7.1's 166.9 MB written for one changed file at 100,000 files is from before these changes and was not taken again.
  - [S6-T49](tasks/S6-T49.md) (package 0.13.11): the same peaks, lower by three small releases in the fresh build (`searchd`): 574.4 MiB at 24,000 small files, 1,145.2 at 48,000, 853.7 at 2,000 larger files, 115.5 for one file just under 10 MiB; a fresh build of 28,000 small files 684.1 MiB (712.5 before); the real update (`searchd index --update`, 4,000 small files onto 24,000) 211.0 MiB (215.7 before); build time not higher (interleaved medians 0.94 to 0.97 of before).
  - [S6-T51](tasks/S6-T51.md) (package 0.13.12): the fresh documents' token lists released after the occurrence pass (`searchd index`): 572.6 MiB at 24,000 small files, 1,082.7 at 48,000, 721.9 at 2,000 larger files, 113.6 for one file just under 10 MiB; the update of 2,000 small files onto 24,000 unchanged (146.7 MiB against 146.6); build time not higher (seven interleaved runs each, medians 3.65 against 3.69 s at 24,000 small files, 5.56 against 5.58 s at 2,000 larger files). Also measured there: what an update costs as the index grows (for one changed or deleted file, or none, the peak, the time and the bytes written about double with each doubling of the index; with 2,000 new files the peak grows 1.4 to 1.9 times; the table is in `docs/zig-engine-api.md`).
  - [S6-T52](tasks/S6-T52.md) (package 0.13.13): the memory of an update (macOS arm64, the lifetime peak of the physical footprint, two runs each; Part 1's corpora of invented words, the base of 24,000 or 48,000 small files, an update proved to be one). **Through the library** (`ss_apply_changes`, a Python 3 `ctypes` driver whose own 13.5 MiB, 36.7 at 2,000 new files, are inside every figure): 96.9 MiB against 128.6 at 48,000 files with nothing changed or one file changed, 54.9 against 67.9 at 24,000, 160.3 against 171.4 with 2,000 new files at 48,000 (121.4 against 127.2 at 24,000). **Through `searchd index --update`:** 99.9 against 227.1 at 48,000 with nothing changed (50.3 against 113.6 at 24,000), 140.6 against 245.8 with 2,000 new files (93.6 against 146.2). A fresh build not above 0.13.12's (565.4 against 572.6 at 24,000 small files, 1,068.2 against 1,082.7 at 48,000, 721.0 against 721.9 at 2,000 larger files, 113.6 both for one file). Time within 3 % of 0.13.12's (seven interleaved runs each, medians: `searchd` 1.36 against 1.42 s with nothing changed at 48,000, 1.65 against 1.68 with 2,000 new; the library 0.71 against 0.70 and 0.99 against 1.00; a fresh build of 24,000 small files 3.70 against 3.72). Bytes written unchanged. The table with the library's column is in `docs/zig-engine-api.md`.
  - [S6-T53](tasks/S6-T53.md) (package 0.13.14): a read-ahead hint (`madvise`, `WILLNEED`) on the sections an update and an open map (its files are term-heavy, about 150 new terms a file; see the S6-T54 entry below). **Where the index files are not in the system's file cache, measured on a Mac only (macOS arm64, a new `cp -c` clone of the index, 16 interleaved rounds, two sets, medians):** `ss_apply_changes` with nothing changed 0.317 to 0.278 s at 24,000 small files and 0.622 to 0.544 at 48,000 (set A; set B 0.317 to 0.276 and 0.640 to 0.549), `ss_open` 107.4 to 89.9 ms at 24,000 and 202.7 to 168.4 at 48,000 (set A), each outside the spread. **Warm: an update unchanged** (-0.8 to +0.4 % at forty rounds; sixteen cannot resolve 1 %), **`ss_open` about 3 % (2 to 5 ms) shorter**, the first query after it about 0.5 % longer (+0.44 to +0.52 % at forty rounds) and the next twenty 0.4 to 0.6 % shorter; a build of the same code whose advice the system refuses shows the same against 0.13.13, so this follows the library's code placement, not the read-ahead (the review's three sets). The lifetime peak of the physical footprint and the peak resident size equal to 0.1 MiB in every cell. No phone, Android or Linux measured. The cells are in the task's Reports and its review.
  - [S6-T54](tasks/S6-T54.md) (a measurement; no package, nothing built): **what the text is made of decides these figures.** The cells of S6-T49 to S6-T53 above that say "small files" (and the 0.13.14 changelog's "small files of 1 to 3 KB of invented words") are term-heavy: about 150 new terms a file (7,168,164 terms for 48,000 files), where text with natural word frequencies has a few tens of thousands of terms for the same files. They are true of that text and are not a library's figures. Side by side at 48,000 small files (macOS arm64, package 0.13.14, through the library, warm unless stated, medians of 16 rounds, ms; the validator's bases and figures, the term-heavy update cells the builder's; an update's time moves by up to about a fifth between sets on the same base; **every base is generated, none is a real library, and every base is ASCII text**):

    | | term-heavy (S6-T52's base) | natural frequencies, 60,000 words | natural frequencies, 120,000 words, 12 % plurals | natural with numbers and identifiers mixed in | prose (`scripts/gen_prose_corpus.py`) |
    |---|---|---|---|---|---|
    | terms in the dictionary | 7,168,164 | 66,716 | 127,402 | 386,747 | 3,115 |
    | `ss_open`, warm / a new clone | 142.3 / 166.9 | 27.9 / 58.0 | 30.2 / 61.2 | 34.3 / 66.5 | 42.2 / 75.9 |
    | the first query after an open | 214.0 | 6.9 | 12.5 | 15.6 | 11.8 |
    | a later query (`ss_query` alone, median of queries 11 to 23, half of them misspellings) | 5.9 | 0.13 | 0.15 | 0.09 | 0.12 |
    | an update with nothing changed | 490.7 to 493.0 (two sets) | 251.5 | 229.6 | 230.3 | 309.4 |
    | an update adding 2,000 files | 730.5 to 812.0 (two sets) | 388.1 | 366.6 | 382.9 | not measured |
    | bytes such an update writes, nothing changed | 193,948,262 | 139,499,603 | 140,725,342 | 145,630,310 | 148,602,971 |
    | bytes written, 2,000 files added | 200,093,895 | 145,323,986 | 146,601,966 | 151,633,246 | not measured |

    The first query's one-time work is done once for each open handle: a pass that derives a fold key for every dictionary term and every file-name token (27 to 34 ns an entry on ASCII text, 48 where 11 % of terms end in `s`) and the title field's derive (0.8 ms at 12,000 files, 3.0 at 48,000, 8.9 with long hyphenated file names; 10.1 on the prose base). That is `ss_query` with no option. Other first uses are once a handle too (the review, 8 rounds): a first query that names its roots, as the app's does, derives the statistics groups (15.4 ms on the 60,000-word base, 24.8 on prose), and the first `ss_find` validates and tables every position (47 to 53 ms on the 60,000-word and mixed bases, 75 to 79 on prose; 0.1 to 0.3 ms the second time). **Outside this grid, and not ASCII:** on 12,000 files whose 32,416 terms are half accented Latin the first query is 71.5 ms through the library, about 4.2 microseconds an accented term, against 3.2 ms for a base of the same generator without accents (61,344 terms); the cause is the library's allocator, not the text (three page mappings a term in the key pass): with the same allocations on the stack the review measured 12.6 ms and the same key map; Tamil script is fast (6.1 ms for 32,043 terms at 12,000 files, about 130 ns a term). An accented library of 48,000 files was not measured. Cold is a new clone of the index, not an evicted cache; no phone was measured.
  - [S6-T55](tasks/S6-T55.md) (package 0.13.15; 18 Dec 2026): the first query after an open on text with accented Latin letters (macOS arm64, through the library, warm, 16 interleaved rounds, generated text, medians): 75.1 to 13.2 ms at 12,000 files of which half the terms carry an accent (49,093 page faults to 281), 57.2 to 15.6 ms on a mixed base of 6,000 files (15 % of the terms not ASCII), 293.6 to 51.1 ms at 48,000 accented files; ASCII natural text (48,000 files), the prose base and Tamil script within 0.4 %; a later query and the peak of the physical footprint not different (0.1 MiB). Index bytes and answers unchanged. No phone measured.
  - [S6-T56](tasks/S6-T56.md) (package 0.13.16; 18 Dec 2026): an update that changes nothing writes nothing (macOS arm64, warm, through the library and `searchd`, 8 interleaved rounds of 0.13.15 and this version after one discarded, the 1-minute load 1.6 to 2.6; generated text of natural word frequencies, 48,000 files, 31,369 terms, 6,175,417 postings; medians). Nothing changed, 0.13.15 to this version: `ss_apply_changes` with an empty list 269.3 to 31.7 ms, peak footprint 73.60 to 53.90 MiB, 139,197,992 bytes written to none; a walk through `ss_index_folder` with `update` 1,088.8 to 844.3 ms, 109.10 to 72.78 MiB, 138,814,125 bytes to none (the walk still reads every file). An update that changes something is the same as before (one file 282.5 and 275.9 ms; 2,000 files added 432.9 and 434.0 ms; one file in a walk 1,091.2 and 1,105.4 ms; bytes equal to 0.13.15's). No phone, no other platform.
  - [S6-T57](tasks/S6-T57.md) (package 0.13.17; 18 Dec 2026): the cost of keeping a generation only when its file-name sections are whole (macOS arm64, warm, through the library, 8 interleaved rounds of 0.13.16 and this version after one discarded, the 1-minute load 2.8 to 3.8; generated text of natural word frequencies, 48,000 files, 31,369 terms, 6,175,417 postings; medians; every run kept its generation and left the folder's listing equal). File-name index on: `ss_apply_changes` with an empty list 32.2 to 33.0 ms (the check reads the two file-name sections, 2,733,203 bytes), a walk through `ss_index_folder` with `update` 857.1 to 856.1 ms (2,493,203 bytes); file-name index off: 32.3 to 32.4 ms and 854.6 to 859.0 ms (nothing read); peak footprint the same to 0.1 MiB (53.9 and 72.7 MiB). No phone, no other platform.
  - [S6-T59](tasks/S6-T59.md) (package 0.13.18; 19 Dec 2026): the cost of a waiting entry (`pending`), before (0.13.17) and after (macOS arm64, ReleaseFast, through the library, warm, 8 interleaved rounds after one discarded, a new `cp -c` clone for each run with every file read whole, the 1-minute load 1.6 to 2.6; medians; base of 80,000 waiting entries and 1,700 read files, paths of 48 bytes, and 148 bytes for the long-name cells). Handle at rest after `ss_open` in a new process 106.4 to 32.8 MiB. `ss_apply_changes` turning one waiting entry into a read file: 158.6 to 129.8 ms, peak 223.4 to 132.3 MiB (319.3 to 154.6 with a handle held); with an empty list 83.6 to 66.1 ms (the highest of eight runs 71.3), peak 174.5 to 115.2 MiB. Long paths (148 bytes, 80,000 entries): that update's peak 294.8 to 202.1 MiB (405.9 to 239.6 held); empty list 204.9 to 137.9 (316.0 to 175.3). 160,000 entries: that update's peak 408.0 to 248.7 MiB. 200 updates one after another with `keep_generations: 2` and a reopen between (the round): wall 42.5 to 35.4 s, library calls 31.8 to 24.6 s, reopens 10.47 to 10.69 s, highest peak 224.9 to 134.1 MiB. **One open's own peak rises**: +3.0 % (20,000 entries), +4.1 % (80,000), +4.4 % (160,000), +4.0 % (escaped names), +9.8 % on long names (121.7 to 133.6 MiB), and by the Validation +14.0 % at 240-byte paths (135.8 to 154.7 MiB): about 0.08 MiB for each byte of strings per entry at 80,000 entries; an open about 1 to 2 % longer; a second open with the first held 26 to 36 % lower (21 % at 240-byte paths). Bases with no waiting entries: update peaks equal, times within the spread. No phone, Android, Linux or Windows.
  - [S6-T61](tasks/S6-T61.md) (package 0.13.19; 20 Dec 2026, reworked 21 Dec): an update gives four of its buffers back before its highest point, before (0.13.18) and after (macOS arm64, ReleaseFast, through the library, warm, interleaved runs after one discarded, a new `cp -c` clone for each run with every file read whole, the 1-minute load 3.6 to 5.3; medians; 1,700 read files and 80,000 waiting entries). `ss_apply_changes` turning one waiting entry into a read file, peak at paths of 48 bytes 132.3 to 115.3 MiB (154.2 to 137.5 with a handle held), at paths of 110 bytes 170.8 to 129.5 MiB (202.2 to 161.1 held). Time of that update (paired median over the same rounds' head run): 48-byte paths 132.3 to 132.9 ms (+0.15 %, 70 pairs; minor faults 16,332 to 16,509), 110-byte paths 175.6 to 176.4 ms (+0.57 %, 210 pairs; faults 19,396 to 19,838); the first build of the package was 1.6 to 2.2 % longer (faults 18,405), from the two growing buffers on the page allocator, and was mended by arenas over the same allocator; at 240-byte paths the reworked update is +1.18 % (70 pairs, load 1.8 to 2.5; faults 25,598 to 26,310; the review); 200 updates with `keep_generations: 2`, library calls only: 26,388 to 26,362 ms (+0.89 % paired, 9 rounds) and 27,011 to 27,037 ms (-0.27 %, 9 rounds). First build only (8 rounds, 48 bytes): a waiting entry removed 130.1 to 115.0 (a removal that publishes; one that changes nothing is kept and peaks 115 for both), a read file changed 130.4 to 115.2, ten of each 140.7 to 115.3, 5,000 new waiting entries 138.7 to 120.5, an empty list 115.0 to 115.0 (equal); the host cycle (a handle held, an update, an open) 153.6 to 136.8; one open's own peak, a handle at rest and a second open with the first held equal (110.6 and 110.7; 32.6 and 32.7 MiB); 20,000 read files, an update's peak 78.7 to 75.5 MiB (a new file); 1,700 read files equal. Every published file of 30 cells, 12 with `keep_generations: 2`, 12 on pristine 0.13.15 and 0.13.17 indexes and 16 sequences of 36 updates equal to 0.13.18's. No phone, Android, Linux or Windows.
  - [S6-T62](tasks/S6-T62.md) (package 0.13.20; 22 Dec 2026): `meta` is parsed without a tree, before (0.13.19) and after (macOS arm64, ReleaseFast, through the library, warm, interleaved runs after one discarded, a `cp -c` clone read whole, the 1-minute load 1.9 to 5.3; medians; 1,700 read files and 80,000 waiting entries unless said; paths of 48, 110 and 240 bytes). One open's highest point (physical footprint, a new process, 20 rounds): 110.7 to 38.8 MiB, 124.9 to 48.3, 154.7 to 68.2 (0.13.17: 106.4, 115.8, 135.7); 20,000 entries 37.3 to 19.9; 154,386 entries 196.9 to 62.4. A second open with the first held: 132.9 to 61.0, 156.5 to 80.0, 206.2 to 119.7. One open's time: 58.7 to 55.2, 79.3 to 75.5, 125.7 to 121.7 ms (taken while the build's suites ran; the test's quiet runs, 16 rounds, load 2.3 to 2.5: 54.7 to 52.5, 73.3 to 71.2, 116.5 to 113.8 ms). The handle at rest: unchanged (32.7, 42.2, 62.0 MiB). `parseMeta` alone (a driver, 8 rounds of 9 repetitions): 29.3 to 26.6 ms at 80,000 entries, 56.0 to 52.0 ms at 154,386. `ss_apply_changes` turning one waiting entry into a read file (16 rounds): highest point 115.3 to 106.3, 129.5 to 128.2, 188.0 to 188.0 MiB (handle held: 137.5 to 128.5, 161.1 to 159.8, 239.4 to 239.4); time not longer (141.9 to 138.4, 181.1 to 179.8, 275.0 to 273.8 ms). Other kinds at 48 bytes (8 rounds): a waiting entry removed 115.2 to 105.8, a read file changed 115.3 to 106.5, ten of each 115.5 to 106.6, 5,000 new waiting entries 120.7 to 113.4, an empty list 115.2 to 92.1 MiB. The host's cycle (handle held, update, second open, close; 8 rounds): highest point 139.4 to 128.0, 163.2 to 159.2, 238.9 to 238.9 MiB. 200 updates with `keep_generations: 2` (library calls, 8 rounds, run in two overlapping halves): 25.74 to 25.34 s (paired -1.6 %), highest point 115.8 to 109.3 MiB. 1,700 read files and no waiting entry, and `old-v17-small`: equal. No phone, Android, Linux or Windows.
  - [S6-T48](tasks/S6-T48.md) (23 Dec 2026): an open handle keeps the dictionary and posting lists encoded, before (0.13.24, `7cab43f4`) and after (macOS arm64, ReleaseFast through the library, a new process a run, interleaved, 6 to 12 rounds, 1-minute load 2.6 to 4.0; a Mac's figures): held after `ss_open` 211.45 -> 5.84 MiB at 24,000 term-heavy files, 421.10 -> 11.59 at 48,000, 29.53 -> 3.89 at 24,000 Zipf files, 344.41 -> 3.70 at 2,000 larger files; open 78.7 -> 69.0, 147.2 -> 129.5, 14.2 -> 13.2, 111.4 -> 96.8 ms; first query 107.8 -> 127.4, 213.8 -> 249.4, 2.46 -> 2.70, 179.3 -> 205.8 ms; the highest point of a host that writes 200 files with a handle open and opens again 429.0 -> 49.5, 851.7 -> 97.8, 73.1 -> 58.2 MiB (term-heavy 24,000, 48,000, Zipf 24,000); a fresh `searchd index` of 24,000 term-heavy files unchanged (2.81 -> 2.80 s, 450.8 MiB both). The handle figures dated above are the decoded handle's and are not edited.
  - [S6-T63](tasks/S6-T63.md) (package 0.13.21; 22 Dec 2026): an update gives the previous state's file array and the previous `meta`'s lists back before it builds, before (0.13.20) and after (macOS arm64, ReleaseFast, through the library, warm, interleaved runs after one discarded, a `cp -c` clone read whole, the 1-minute load 1.8 to 2.7; medians; 1,700 read files and 80,000 waiting entries; paths of 48, 110 and 240 bytes). `ss_apply_changes` turning one waiting entry into a read file: highest point 106.3 to 92.3, 128.1 to 106.5, 187.9 to 152.1 MiB (30 pairs; handle held, 8 rounds: 128.6 to 114.5, 159.8 to 138.1, 239.4 to 203.6); time 132.1 to 133.7, 180.5 to 177.8, 268.5 to 266.5 ms (paired +0.85 %, -1.39 %, -0.53 %). Other kinds at 48 bytes (8 rounds): a waiting entry removed 105.8 to 92.2, a read file changed 106.5 to 92.3, ten of each 106.7 to 92.5, 5,000 new waiting entries 113.5 to 98.3, an empty list 92.0 to 92.1 MiB. The host's cycle (8 rounds): highest point 127.9 to 113.9, 159.2 to 137.6, 238.9 to 202.9 MiB. 200 updates with `keep_generations: 2` (library calls, 8 pairs): 24.82 to 24.92 s (paired +0.52 %), highest point 109.3 to 95.4 MiB. One open, a handle at rest and a second open with the first held: equal on the three bases above, on 20,000 and 154,386 entries, on 1,700 read files with none waiting and on `old-v17-small`. No phone, Android, Linux or Windows.
  - [S6-T64](tasks/S6-T64.md) (package 0.13.22; 23 Dec 2026): an open from a folder decodes and checksums `MANIFEST` once, before (0.13.21) and after (macOS arm64, ReleaseFast, through the library, warm, a new process for each open, 40 interleaved pairs a base after one discarded, the bases opened in place and read whole just before, the 1-minute load 2.1 to 3.1; medians, paired median of the difference with its 95 % interval; 1,700 read files). One open's time: 80,000 waiting entries at paths of 48 bytes 52.0 to 43.6 ms (-8.45, -8.55 to -8.35), at 110 bytes 71.2 to 58.1 (-13.10, -13.35 to -12.90), at 240 bytes 113.7 to 91.3 (-22.30, -22.45 to -21.85); 20,000 entries 14.3 to 12.2 (-2.10, -2.15 to -2.00); 154,386 entries 97.9 to 81.8 (-16.15, -16.55 to -16.00); none waiting 1.4 to 1.4. Highest point, handle at rest and a second open with the first held: equal (within 0.2 MiB). The host's cycle (handle held, update, second open, close; load 1.8 to 2.5): 232.8 to 217.2 ms at 48 bytes (10 rounds; -16.1, -18.2 to -12.5), 483.3 to 438.5 at 240 (8 rounds; -42.3, -48.1 to -27.2). An update alone is not faster (30 pairs, and 10 with a handle held, 48 and 240 bytes: every paired interval holds zero). 200 updates with `keep_generations: 2`, each followed by an open and a close (6 pairs, 48 bytes): 35.64 to 33.97 s (paired -4.5 %, -5.2 to -4.4), highest point 95.4 to 95.5 MiB. No phone, Android, Linux or Windows.
  - [S6-T65](tasks/S6-T65.md) (package 0.13.23; 23 Dec 2026): an update reads the previous generation's profile binding from the value its parse kept, with no second scan of `meta`, before (0.13.22) and after (macOS arm64, ReleaseFast, through the library, warm, 28 interleaved pairs a cell after one discarded, a `cp -c` clone read whole, the 1-minute load 2.8 to 3.2; medians, paired median of the difference with its 95 % interval; 1,700 read files). `ss_apply_changes` removing 20 waiting entries: 102.23 to 95.21 ms at 60,000 waiting (-7.50, -8.38 to -6.20), 128.87 to 119.43 at 80,000 (-9.57, -10.80 to -6.71); 20 waiting entries turned into read files: 107.64 to 100.32 (-6.65, -8.10 to -5.33), 133.60 to 124.87 (-9.68, -11.85 to -6.36). Update highest point: 94.00 to 94.28 MiB at 60,000 removing (+0.05, +0.01 to +0.30: a miss of the task's not-worse bar), the other three cells equal. The cause is the measuring process, not the engine: the host's footprint before the call falls in two groups (about 28.1 and 28.4 MiB) and what the update adds is equal in both builds (65.91 MiB; +0.000, -0.002 to +0.002, 120 pairs, the Test); two repeats of 60 pairs did not show it. One open, its highest point, the handle at rest and a second open with the first held (load 3.2 to 3.6; 20,000, 60,000, 80,000 and 80,000 at 240-byte paths): equal (every interval reaches zero). Fresh `searchd index` of 48,000 files of 1 to 3 KB (24 pairs, load 2.2 to 3.9): 4.172 to 4.106 s (-0.050, -0.072 to -0.033). No phone, Android, Linux or Windows.
  - [S6-T66](tasks/S6-T66.md) (package 0.13.24; 23 Dec 2026): a first build from nothing (macOS arm64, ReleaseFast, interleaved, a new process and folder a run, medians; corpora N1 to N4, M2 and TH of the task file). **The head after 0.13.23 was merged in (`6f6750dd`), against 0.13.23**, 10 pairs, load 2.5 to 3.4: `searchd index` with file-name sections N2 4,109 to 2,598 ms (paired -36.9 %) and M2 4,396 to 3,269 (-25.0 %), highest point 860.1 to 580.6 and 796.9 to 553.4 MiB; the library in slices of 2,000 N2 9,133 to 7,682 ms (-15.6 %) and M2 9,306 to 8,321 (-10.4 %, -1,070 to -881 ms), highest point equal; a 12,000,000 B `.txt` of short lines last of 201 files 123.2 to 120.2 MiB, a 10,000,000 B `.txt` of prose 94.5 to 69.0 MiB; updates of 20 waiting entries at 60,000 and one open unchanged (30 and 40 pairs). **Before that merge (`f4116c88`, against 0.13.22)**, medians of 10: `searchd index` N1 1,037 to 637 ms, N3 2,881 to 1,570, N4 534 to 298, TH 8,739 to 6,951, highest point 218 to 146 MiB, 688 to 384, 124 to 74, 1,237 to 1,131; slices N1 1,255 to 910 ms, N3 3,045 to 1,796, N4 591 to 373, TH 14,582 to 13,123 (6 runs), highest point equal on N1 and TH, 1,146 to 842 MiB on N3, 219 to 170 on N4; an update of 1,000 files over 20,000 waiting entries 121 to 96 ms (20 runs), 65.9 MiB both; a handle at rest and the first query on N2 unchanged. No phone, Android, Linux or Windows.
- `keepgen/f10000/one-small`: `index --update --keep-generations 1`.
- `answer/<folder>/query/<band>`: `searchd query <index> <text>`, a new process per request, with an index; one unmeasured request, then at least 20
  requests (the band's requests repeated to reach 20).
- `answer/<folder>/search/<band>`: `searchd search <folder> <text>`, no index, a new process per request; **on the
  100,000-file folder 5 requests per band**.
- `answer/<folder>/serve-<tool>/<band>`: one `searchd serve <index>`, requests timed at the client after one unmeasured
  request, at least 200 timed (`scan`: at least 100), tools `search_knowledge` (top 10), `find` (page of 20, phrase mode
  for phrases) and `scan` (the text as an exact string).
- `sharing/f10000/{first,middle,last}-file` (second rework): the same comparison when the one changed file is the first,
  the middle or the last by path.
- `growth/f10000/ten-apply` (second rework): ten one-file updates through `searchd apply`, one after the other, on a clone
  of the 10,000-file index: the directory's size, file count and generations after each.
- `floor/serve` (second rework): `ServeSession` against a stand-in server (a small C program built at run time) that
  answers each request line at once with 939 bytes: 400 requests after one unmeasured request.
- `start/process`: `searchd --help`, a call that does no work, 30 runs: the cost of starting a process, which the `query` and
  `search` cells (a new process per request) include.
- `sharing/<folder>/<operation>`: after one `index --update` (one changed file; or nothing changed) on the 10,000 and
  100,000-file folders, how many bytes of each new section file the old generation holds by a common prefix and a common
  suffix, and which sections are byte-identical. One run each (sizes, not times).
- `sample/<folder>/<case>`: see section 8.


## 6. The tables (baseline and loaded cells)

0 baseline and 203 loaded cells printed; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 0 planned cells not run; 3 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

In every table of five-run cells (build, update, apply, apply over `serve`, keep-generations) **p95 is the largest of the five runs**, so the p95 and max columns are equal there; in the cells of 20 or 21 requests it is the second-largest value; p50 and p95 of the 200-request `serve` cells are nearest-rank values of 200.


#### Process start: `searchd --help`, a call that does no work (wall ms)

Cells in this table: 1 loaded; 1-minute load from 2.94 to 2.94 at the cells' starts and ends.

| cell | label | n | wall p50 | p95 | min | max | peak memory MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| start/process | loaded | 30 | 2.53 | 2.83 | 2.26 | 3.30 | 1.8 | 0.0 | 2.94 -> 2.94 |

The cells of the one-process-per-request ways (`query` and `search`, in the answering table) include this cost: a reader can take its p50 off theirs.

#### Build: `searchd index <folder> --out <new dir>` (wall ms)

Cells in this table: 6 loaded; 1-minute load from 2.94 to 3.30 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| build/f1000 | loaded | warm | 5 | 60.4 | 65.7 | 57.6 | 65.7 | 55 | 21.5 | 1,802,165 | 1.8 | 0.0 | 3.15 -> 3.15 |
| build/f10000 | loaded | warm | 5 | 593.0 | 603.7 | 553.1 | 603.7 | 578 | 189.4 | 17,838,917 | 17.9 | 0.0 | 3.15 -> 3.3 |
| build/f100000 | loaded | NOT WARM | 5 | 7191.0 | 8471.0 | 5934.8 | 8471.0 | 5772 | 1474.2 | 166,922,903 | 166.9 | 175.0 | 3.3 -> 3.13 |
| build/heavy | loaded | warm | 5 | 3605.9 | 3735.5 | 3514.6 | 3735.5 | 3536 | 1319.2 | 160,371,595 | 160.4 | 0.0 | 3.13 -> 3.02 |
| build/judged-local | loaded | warm | 5 | 154.4 | 155.0 | 151.7 | 155.0 | 146 | 77.9 | 6,541,967 | 6.6 | 0.0 | 3.02 -> 2.94 |
| build/judged-text | loaded | warm | 5 | 15.4 | 16.2 | 15.1 | 16.2 | 14 | 7.4 | 307,007 | 0.3 | 0.0 | 3.02 -> 3.02 |

#### Update: `searchd index <folder> --out <copy of the starting index> --update` (wall ms)

Cells in this table: 19 loaded; 1-minute load from 2.80 to 4.79 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| update/f10000/nothing | loaded | warm | 5 | 0 | 191.1 | 192.3 | 169.2 | 192.3 | 123.9 | 17,838,917 | no file touched | 17,838,917 -> 35,677,004 | [1, 2] | 0.0 | none (no request file) | 2.94 -> 2.86 |
| update/f10000/one-rename | loaded | warm | 5 | 1 | 204.0 | 208.5 | 200.9 | 208.5 | 124.9 | 17,838,933 | 17,838,933 | 17,838,917 -> 35,677,020 | [1, 2] | 0.0 | none (no request file) | 2.87 -> 2.87 |
| update/f10000/one-small | loaded | warm | 5 | 1 | 196.8 | 221.2 | 167.4 | 221.2 | 124.9 | 17,838,990 | 17,838,990 | 17,838,917 -> 35,677,077 | [1, 2] | 0.0 | none (no request file) | 2.86 -> 2.86 |
| update/f10000/pct-change | loaded | warm | 5 | 100 | 227.6 | 268.4 | 199.2 | 268.4 | 127.8 | 17,843,692 | 178,437 | 17,838,917 -> 35,681,779 | [1, 2] | 0.0 | none (no request file) | 2.86 -> 2.86 |
| update/f10000/pct-delete | loaded | warm | 5 | 100 | 231.7 | 271.3 | 203.1 | 271.3 | 123.5 | 17,674,713 | 176,747 | 17,838,917 -> 35,512,800 | [1, 2] | 0.0 | none (no request file) | 2.86 -> 2.87 |
| update/f10000/pct-rename | loaded | warm | 5 | 100 | 210.5 | 213.8 | 189.6 | 213.8 | 127.7 | 17,840,517 | 178,405 | 17,838,917 -> 35,678,604 | [1, 2] | 0.0 | none (no request file) | 2.87 -> 2.87 |
| update/f100000/nothing | loaded | warm | 5 | 0 | 1889.8 | 5024.8 | 1839.8 | 5024.8 | 1055.6 | 166,922,903 | no file touched | 166,922,903 -> 333,844,975 | [1, 2] | 0.1 | none (no request file) | 2.87 -> 3.03 |
| update/f100000/one-rename | loaded | warm | 5 | 1 | 1862.9 | 1970.2 | 1831.5 | 1970.2 | 1059.5 | 166,922,919 | 166,922,919 | 166,922,903 -> 333,844,991 | [1, 2] | 0.0 | none (no request file) | 2.84 -> 2.96 |
| update/f100000/one-small | loaded | warm | 5 | 1 | 1978.5 | 2771.0 | 1922.1 | 2771.0 | 1059.5 | 166,922,971 | 166,922,971 | 166,922,903 -> 333,845,043 | [1, 2] | 0.0 | none (no request file) | 3.03 -> 3.03 |
| update/f100000/pct-change | loaded | warm | 5 | 1000 | 1989.7 | 2180.2 | 1935.8 | 2180.2 | 1080.9 | 166,971,771 | 166,972 | 166,922,903 -> 333,893,843 | [1, 2] | 0.0 | none (no request file) | 3.03 -> 2.8 |
| update/f100000/pct-delete | loaded | warm | 5 | 1000 | 2148.2 | 2950.6 | 1958.0 | 2950.6 | 1050.8 | 165,353,723 | 165,354 | 166,922,903 -> 332,275,795 | [1, 2] | 0.0 | none (no request file) | 2.8 -> 2.84 |
| update/f100000/pct-rename | loaded | warm | 5 | 1000 | 2096.5 | 2764.5 | 2013.0 | 2764.5 | 1080.7 | 166,938,903 | 166,939 | 166,922,903 -> 333,860,975 | [1, 2] | 0.0 | none (no request file) | 2.96 -> 3.12 |
| update/heavy/nothing | loaded | warm | 5 | 0 | 514.2 | 547.0 | 461.1 | 547.0 | 724.1 | 160,371,595 | no file touched | 160,371,595 -> 320,742,085 | [1, 2] | 0.0 | none (no request file) | 3.12 -> 4.79 |
| update/heavy/one-large | loaded | warm | 5 | 1 | 825.6 | 835.8 | 801.5 | 835.8 | 805.3 | 160,371,666 | 160,371,666 | 160,371,595 -> 320,742,156 | [1, 2] | 0.0 | none (no request file) | 4.79 -> 4.57 |
| update/heavy/one-rename | loaded | warm | 5 | 1 | 470.9 | 498.6 | 430.6 | 498.6 | 725.6 | 160,371,611 | 160,371,611 | 160,371,595 -> 320,742,101 | [1, 2] | 0.0 | none (no request file) | 4.25 -> 4.25 |
| update/heavy/one-small | loaded | warm | 5 | 1 | 480.6 | 500.7 | 460.4 | 500.7 | 725.6 | 160,371,662 | 160,371,662 | 160,371,595 -> 320,742,152 | [1, 2] | 0.0 | none (no request file) | 4.79 -> 4.79 |
| update/heavy/pct-change | loaded | warm | 5 | 100 | 526.6 | 533.6 | 496.8 | 533.6 | 734.2 | 160,376,119 | 1,603,761 | 160,371,595 -> 320,746,609 | [1, 2] | 0.0 | none (no request file) | 4.57 -> 4.44 |
| update/heavy/pct-delete | loaded | warm | 5 | 100 | 497.8 | 501.4 | 473.5 | 501.4 | 721.9 | 159,477,989 | 1,594,780 | 160,371,595 -> 319,848,479 | [1, 2] | 0.0 | none (no request file) | 4.44 -> 4.25 |
| update/heavy/pct-rename | loaded | warm | 5 | 100 | 579.5 | 714.0 | 526.1 | 714.0 | 734.1 | 160,373,195 | 1,603,732 | 160,371,595 -> 320,743,685 | [1, 2] | 0.0 | none (no request file) | 4.25 -> 4.07 |

#### Update: `searchd apply <copy> --changes <request file>`, the changes handed over (wall ms)

Cells in this table: 9 loaded; 1-minute load from 3.24 to 3.98 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| apply/f10000/one-small | loaded | warm | 5 | 1 | 55.5 | 63.0 | 54.6 | 63.0 | 111.5 | 17,838,907 | 17,838,907 | 17,838,917 -> 35,676,994 | [1, 2] | 0.0 | 1849 | 3.98 -> 3.82 |
| apply/f10000/pct-change | loaded | warm | 5 | 100 | 64.2 | 66.1 | 63.0 | 66.1 | 114.7 | 17,843,015 | 178,430 | 17,838,917 -> 35,681,102 | [1, 2] | 0.0 | 129381 | 3.82 -> 3.82 |
| apply/f10000/pct-delete | loaded | warm | 5 | 100 | 60.4 | 66.2 | 56.7 | 66.2 | 110.3 | 17,674,636 | 176,746 | 17,838,917 -> 35,512,723 | [1, 2] | 0.0 | 6813 | 3.82 -> 3.82 |
| apply/f100000/one-small | loaded | warm | 5 | 1 | 485.1 | 691.8 | 456.4 | 691.8 | 933.5 | 166,922,888 | 166,922,888 | 166,922,903 -> 333,844,960 | [1, 2] | 0.0 | 1986 | 3.82 -> 3.5 |
| apply/f100000/pct-change | loaded | warm | 5 | 1000 | 548.7 | 804.8 | 517.7 | 804.8 | 957.3 | 166,965,694 | 166,966 | 166,922,903 -> 333,887,766 | [1, 2] | 0.0 | 1208629 | 3.5 -> 3.32 |
| apply/f100000/pct-delete | loaded | warm | 5 | 1000 | 542.9 | 746.8 | 493.8 | 746.8 | 927.0 | 165,353,646 | 165,354 | 166,922,903 -> 332,275,718 | [1, 2] | 0.0 | 68913 | 3.32 -> 3.47 |
| apply/heavy/one-small | loaded | warm | 5 | 1 | 309.7 | 320.0 | 280.6 | 320.0 | 630.2 | 160,371,579 | 160,371,579 | 160,371,595 -> 320,742,069 | [1, 2] | 0.0 | 7526 | 3.47 -> 3.35 |
| apply/heavy/pct-change | loaded | warm | 5 | 100 | 332.4 | 372.0 | 321.3 | 372.0 | 640.1 | 160,375,442 | 1,603,754 | 160,371,595 -> 320,745,932 | [1, 2] | 0.0 | 687060 | 3.35 -> 3.35 |
| apply/heavy/pct-delete | loaded | warm | 5 | 100 | 299.5 | 312.9 | 295.9 | 312.9 | 627.1 | 159,477,912 | 1,594,779 | 160,371,595 -> 319,848,402 | [1, 2] | 0.0 | 8520 | 3.35 -> 3.24 |

#### Update: one `apply_changes` request to `searchd serve --allow-write` (request time at the client, ms)

Cells in this table: 9 loaded; 1-minute load from 2.86 to 3.25 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| applyserve/f10000/one-small | loaded | warm | 5 | 1 | 70.5 | 75.2 | 69.2 | 75.2 | 194.8 | 17,838,907 | 17,838,907 | 17,838,917 -> 35,676,994 | [1, 2] | 0.0 | 1849 | 3.24 -> 3.24 |
| applyserve/f10000/pct-change | loaded | warm | 5 | 100 | 81.0 | 81.6 | 77.5 | 81.6 | 197.8 | 17,843,015 | 178,430 | 17,838,917 -> 35,681,102 | [1, 2] | 0.0 | 129381 | 3.24 -> 3.24 |
| applyserve/f10000/pct-delete | loaded | warm | 5 | 100 | 87.1 | 90.1 | 73.2 | 90.1 | 193.4 | 17,674,636 | 176,746 | 17,838,917 -> 35,512,723 | [1, 2] | 0.0 | 6813 | 3.24 -> 3.24 |
| applyserve/f100000/one-small | loaded | warm | 5 | 1 | 643.8 | 843.2 | 603.9 | 843.2 | 1617.0 | 166,922,888 | 166,922,888 | 166,922,903 -> 333,844,960 | [1, 2] | 0.0 | 1986 | 3.24 -> 3.11 |
| applyserve/f100000/pct-change | loaded | n/a | 0 | - | - | - | - | - | - | - | - | - | - | - | not measured: the `serve` process exited on this request (1208629 bytes, 1000 changes) without an answer | 3.11 -> 2.86 |
| applyserve/f100000/pct-delete | loaded | warm | 5 | 1000 | 639.2 | 1050.6 | 626.0 | 1050.6 | 1615.5 | 165,353,646 | 165,354 | 166,922,903 -> 332,275,718 | [1, 2] | 0.0 | 68913 | 2.86 -> 3.18 |
| applyserve/heavy/one-small | loaded | warm | 5 | 1 | 389.5 | 395.2 | 375.2 | 395.2 | 1178.3 | 160,371,579 | 160,371,579 | 160,371,595 -> 320,742,069 | [1, 2] | 0.1 | 7526 | 3.18 -> 3.25 |
| applyserve/heavy/pct-change | loaded | warm | 5 | 100 | 436.3 | 468.2 | 431.7 | 468.2 | 1189.9 | 160,375,442 | 1,603,754 | 160,371,595 -> 320,745,932 | [1, 2] | 0.0 | 687060 | 3.25 -> 3.15 |
| applyserve/heavy/pct-delete | loaded | warm | 5 | 100 | 400.2 | 411.3 | 396.2 | 411.3 | 1173.6 | 159,477,912 | 1,594,779 | 160,371,595 -> 319,848,402 | [1, 2] | 0.0 | 8520 | 3.15 -> 3.15 |

#### Update with `--keep-generations 1` (wall ms)

Cells in this table: 1 loaded; 1-minute load from 3.98 to 4.07 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| keepgen/f10000/one-small | loaded | warm | 5 | 1 | 202.8 | 205.0 | 180.1 | 205.0 | 124.9 | 17,838,990 | 17,838,990 | 17,838,917 -> 17,838,990 | [2] | 0.0 | none (no request file) | 4.07 -> 3.98 |

#### Sharing between generations: after one `index --update`, how much of each new section file the old one holds by a common prefix and suffix

Cells in this table: 4 loaded; 1-minute load from 3.15 to 3.98 at the cells' starts and ends.

| cell | label | new sections bytes | shared by prefix and suffix | share | byte-identical sections | files written in index dir | old generation files touched | per section (shared / size, bytes) |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| sharing/f10000/nothing | loaded | 17,838,087 | 17,838,070 | 100.0 % | documents, lexical, profile, source | 7 | 2 | documents 9,693,600 / 9,693,600; lexical 6,403,513 / 6,403,513; profile 830,752 / 830,752; source 550,063 / 550,063; state 360,142 / 360,159 |
| sharing/f10000/one-small | loaded | 17,838,160 | 8,236,839 | 46.2 % | none | 7 | 2 | documents 6,405,765 / 9,693,623; lexical 921,114 / 6,403,561; profile 553,335 / 830,752; source 116,600 / 550,065; state 240,025 / 360,159 |
| sharing/f100000/nothing | loaded | 166,922,072 | 166,922,055 | 100.0 % | documents, lexical, profile, source | 7 | 2 | documents 90,395,571 / 90,395,571; lexical 59,224,524 / 59,224,524; profile 8,300,971 / 8,300,971; source 5,400,847 / 5,400,847; state 3,600,142 / 3,600,159 |
| sharing/f100000/one-small | loaded | 166,922,140 | 77,209,806 | 46.2 % | none | 7 | 2 | documents 59,698,316 / 90,395,594; lexical 8,476,316 / 59,224,567; profile 5,534,554 / 8,300,971; source 1,100,595 / 5,400,849; state 2,400,025 / 3,600,159 |

#### Client floor for the `serve` cells: the harness against a stand-in server that answers at once (us)

Cells in this table: 1 loaded; 1-minute load from 2.91 to 2.91 at the cells' starts and ends.

| cell | label | n | p50 | p95 | min | max | load start -> end |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| floor/serve | loaded | 400 | 3.3 | 5.1 | 3.2 | 14.9 | 2.91 -> 2.91 |

The `serve` cells in the answering table include this floor: a reader can take its p50 off theirs.

#### Answering (process cells: wall ms per request, the cost of starting a process included; serve cells: request time at the client, us)

Cells in this table: 150 loaded; 1-minute load from 2.46 to 3.65 at the cells' starts and ends.

| cell | label | warm | n | unit | p50 | p95 | min | max | peak memory MB (process: the child's peak; serve: peak at exit) | serve: resident MB after the last request | storage read MB (p50) | note | load start -> end |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| answer/f1000/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 5.0 | 5.1 | 4.8 | 5.1 | 7.4 | - | 0.0 | 5 distinct requests | 3.08 -> 3.08 |
| answer/f1000/query/in-1-file | loaded | warm | 20 | ms | 5.1 | 5.4 | 4.8 | 5.5 | 7.4 | - | 0.0 | 5 distinct requests | 3.08 -> 3.08 |
| answer/f1000/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 5.0 | 5.2 | 4.9 | 5.6 | 7.4 | - | 0.0 | 5 distinct requests | 3.08 -> 3.08 |
| answer/f1000/query/in-no-file | loaded | warm | 20 | ms | 5.0 | 5.2 | 4.8 | 5.2 | 7.4 | - | 0.0 | 2 distinct requests | 3.08 -> 3.08 |
| answer/f1000/query/in-over-10pct | loaded | warm | 20 | ms | 5.1 | 5.2 | 4.9 | 5.2 | 7.4 | - | 0.0 | 5 distinct requests | 3.08 -> 3.08 |
| answer/f1000/query/never-together | loaded | warm | 21 | ms | 4.9 | 5.0 | 4.8 | 5.0 | 7.4 | - | 0.0 | 3 distinct requests | 3.08 -> 3.08 |
| answer/f1000/query/phrase | loaded | warm | 21 | ms | 5.0 | 5.1 | 4.7 | 5.3 | 7.4 | - | 0.0 | 3 distinct requests | 3.08 -> 3.08 |
| answer/f1000/search/in-0.5-to-10pct | loaded | warm | 20 | ms | 50.2 | 51.4 | 49.8 | 51.7 | 23.6 | - | 0.0 | 5 distinct requests | 3.07 -> 3.07 |
| answer/f1000/search/in-1-file | loaded | warm | 20 | ms | 49.7 | 50.0 | 49.2 | 50.2 | 23.6 | - | 0.0 | 5 distinct requests | 3.08 -> 3.07 |
| answer/f1000/search/in-2-to-0.5pct | loaded | warm | 20 | ms | 50.0 | 50.5 | 49.4 | 50.8 | 23.6 | - | 0.0 | 5 distinct requests | 3.07 -> 3.07 |
| answer/f1000/search/in-no-file | loaded | warm | 20 | ms | 49.7 | 50.1 | 49.2 | 51.5 | 23.6 | - | 0.0 | 2 distinct requests | 3.07 -> 3.07 |
| answer/f1000/search/in-over-10pct | loaded | warm | 20 | ms | 50.0 | 50.6 | 49.2 | 51.2 | 23.6 | - | 0.0 | 5 distinct requests | 3.07 -> 3.07 |
| answer/f1000/search/never-together | loaded | warm | 21 | ms | 50.1 | 50.7 | 49.5 | 50.8 | 23.6 | - | 0.0 | 3 distinct requests | 3.07 -> 3.07 |
| answer/f1000/search/phrase | loaded | warm | 21 | ms | 50.3 | 53.9 | 49.8 | 54.2 | 23.6 | - | 0.0 | 3 distinct requests | 3.07 -> 3.07 |
| answer/f1000/serve-find/in-0.5-to-10pct | loaded | n/a | 200 | us | 16.3 | 20.0 | 12.9 | 33.8 | 7.3 | 7.3 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-find/in-1-file | loaded | n/a | 200 | us | 7.5 | 9.5 | 7.0 | 25.2 | 7.3 | 7.3 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-find/in-2-to-0.5pct | loaded | n/a | 200 | us | 10.8 | 14.8 | 8.2 | 24.3 | 7.3 | 7.3 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-find/in-no-file | loaded | n/a | 200 | us | 6.2 | 8.5 | 5.7 | 29.5 | 7.2 | 7.2 | n/a (serve) | 2 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-find/in-over-10pct | loaded | n/a | 200 | us | 197.4 | 210.5 | 187.3 | 244.4 | 7.8 | 7.8 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-find/never-together | loaded | n/a | 201 | us | 6.5 | 8.3 | 6.0 | 48.1 | 7.2 | 7.2 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-find/phrase | loaded | n/a | 201 | us | 7.5 | 8.2 | 7.2 | 18.1 | 7.3 | 7.3 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-scan/in-0.5-to-10pct | loaded | n/a | 100 | us | 3472.9 | 3860.6 | 3154.2 | 8942.0 | 8.4 | 8.4 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.07 -> 3.07 |
| answer/f1000/serve-scan/in-1-file | loaded | n/a | 100 | us | 3353.8 | 10924.0 | 3157.0 | 11078.6 | 8.4 | 8.4 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.07 -> 3.07 |
| answer/f1000/serve-scan/in-2-to-0.5pct | loaded | n/a | 100 | us | 3561.1 | 11151.0 | 3309.1 | 11551.2 | 8.4 | 8.4 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.07 -> 3.07 |
| answer/f1000/serve-scan/in-no-file | loaded | n/a | 100 | us | 8804.0 | 8873.9 | 8714.3 | 8897.3 | 8.4 | 8.3 | n/a (serve) | 2 distinct requests, at least 100 timed | 3.07 -> 3.22 |
| answer/f1000/serve-scan/in-over-10pct | loaded | n/a | 100 | us | 212.8 | 316.0 | 192.0 | 376.5 | 8.5 | 8.5 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.07 -> 3.07 |
| answer/f1000/serve-scan/never-together | loaded | n/a | 102 | us | 10821.4 | 11026.2 | 3148.9 | 11099.0 | 8.4 | 8.4 | n/a (serve) | 3 distinct requests, at least 100 timed | 3.22 -> 3.22 |
| answer/f1000/serve-scan/phrase | loaded | n/a | 102 | us | 3529.1 | 11057.5 | 3142.0 | 11198.9 | 8.4 | 8.4 | n/a (serve) | 3 distinct requests, at least 100 timed | 3.22 -> 3.22 |
| answer/f1000/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 14.1 | 17.7 | 11.0 | 27.8 | 7.3 | 7.3 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 7.8 | 9.7 | 7.4 | 27.0 | 7.3 | 7.3 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 13.5 | 15.4 | 10.2 | 22.9 | 7.3 | 7.3 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 6.9 | 8.8 | 6.5 | 42.0 | 7.3 | 7.3 | n/a (serve) | 2 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 46.2 | 53.0 | 37.2 | 66.6 | 7.3 | 7.3 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 9.2 | 10.6 | 8.7 | 22.0 | 7.3 | 7.3 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f1000/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 21.4 | 46.9 | 18.2 | 70.2 | 7.3 | 7.3 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/f10000/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 28.5 | 29.4 | 27.9 | 29.4 | 47.9 | - | 0.0 | 5 distinct requests | 3.36 -> 3.36 |
| answer/f10000/query/in-1-file | loaded | warm | 20 | ms | 30.5 | 31.4 | 29.5 | 31.6 | 47.8 | - | 0.0 | 5 distinct requests | 3.22 -> 3.36 |
| answer/f10000/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 30.3 | 31.2 | 28.6 | 31.4 | 47.8 | - | 0.0 | 5 distinct requests | 3.36 -> 3.36 |
| answer/f10000/query/in-no-file | loaded | warm | 20 | ms | 27.1 | 27.4 | 26.4 | 27.6 | 47.8 | - | 0.0 | 2 distinct requests | 3.36 -> 3.36 |
| answer/f10000/query/in-over-10pct | loaded | warm | 20 | ms | 28.7 | 29.3 | 27.9 | 30.2 | 48.2 | - | 0.0 | 5 distinct requests | 3.36 -> 3.36 |
| answer/f10000/query/never-together | loaded | warm | 21 | ms | 26.8 | 27.3 | 26.1 | 27.5 | 47.8 | - | 0.0 | 3 distinct requests | 3.36 -> 3.36 |
| answer/f10000/query/phrase | loaded | warm | 21 | ms | 27.4 | 28.7 | 26.8 | 28.9 | 47.8 | - | 0.0 | 3 distinct requests | 3.36 -> 3.36 |
| answer/f10000/search/in-0.5-to-10pct | loaded | warm | 20 | ms | 517.2 | 540.5 | 512.4 | 551.8 | 202.2 | - | 0.0 | 5 distinct requests | 3.1 -> 3.09 |
| answer/f10000/search/in-1-file | loaded | warm | 20 | ms | 518.2 | 537.4 | 510.3 | 578.8 | 202.1 | - | 0.0 | 5 distinct requests | 3.36 -> 3.21 |
| answer/f10000/search/in-2-to-0.5pct | loaded | warm | 20 | ms | 525.8 | 569.5 | 516.1 | 573.0 | 202.1 | - | 0.0 | 5 distinct requests | 3.21 -> 3.1 |
| answer/f10000/search/in-no-file | loaded | warm | 20 | ms | 516.9 | 531.6 | 513.2 | 533.7 | 202.2 | - | 0.0 | 2 distinct requests | 3.14 -> 3.11 |
| answer/f10000/search/in-over-10pct | loaded | warm | 20 | ms | 520.3 | 528.8 | 517.4 | 537.2 | 202.5 | - | 0.0 | 5 distinct requests | 3.09 -> 3.14 |
| answer/f10000/search/never-together | loaded | warm | 21 | ms | 518.7 | 526.3 | 512.3 | 526.6 | 202.1 | - | 0.0 | 3 distinct requests | 3.01 -> 2.93 |
| answer/f10000/search/phrase | loaded | warm | 21 | ms | 519.7 | 563.8 | 513.9 | 571.2 | 202.1 | - | 0.0 | 3 distinct requests | 3.11 -> 3.01 |
| answer/f10000/serve-find/in-0.5-to-10pct | loaded | n/a | 200 | us | 219.2 | 228.9 | 205.3 | 290.5 | 47.4 | 47.4 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-find/in-1-file | loaded | n/a | 200 | us | 8.2 | 10.2 | 7.8 | 27.6 | 46.4 | 46.4 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-find/in-2-to-0.5pct | loaded | n/a | 200 | us | 12.0 | 17.4 | 8.7 | 36.5 | 46.4 | 46.4 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-find/in-no-file | loaded | n/a | 200 | us | 6.4 | 8.5 | 6.2 | 27.0 | 46.3 | 46.3 | n/a (serve) | 2 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-find/in-over-10pct | loaded | n/a | 200 | us | 2154.8 | 2336.9 | 2078.8 | 2743.8 | 53.5 | 53.5 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-find/never-together | loaded | n/a | 201 | us | 6.8 | 8.7 | 6.5 | 25.4 | 46.3 | 46.3 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-find/phrase | loaded | n/a | 201 | us | 9.4 | 19.0 | 7.7 | 41.8 | 46.4 | 46.4 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-scan/in-0.5-to-10pct | loaded | n/a | 100 | us | 2610.0 | 3105.1 | 1860.6 | 3113.0 | 56.0 | 55.9 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.26 -> 3.26 |
| answer/f10000/serve-scan/in-1-file | loaded | n/a | 100 | us | 27175.7 | 91344.4 | 26273.6 | 92019.9 | 55.9 | 55.9 | n/a (serve) | 5 distinct requests, at least 100 timed | 2.93 -> 2.94 |
| answer/f10000/serve-scan/in-2-to-0.5pct | loaded | n/a | 100 | us | 26448.2 | 27137.0 | 25906.7 | 30668.2 | 55.9 | 55.9 | n/a (serve) | 5 distinct requests, at least 100 timed | 2.94 -> 3.26 |
| answer/f10000/serve-scan/in-no-file | loaded | n/a | 100 | us | 84152.8 | 85458.5 | 83456.7 | 85868.7 | 55.9 | 55.9 | n/a (serve) | 2 distinct requests, at least 100 timed | 3.26 -> 3.32 |
| answer/f10000/serve-scan/in-over-10pct | loaded | n/a | 100 | us | 1659.0 | 1700.0 | 1637.9 | 1872.3 | 56.0 | 56.0 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.26 -> 3.26 |
| answer/f10000/serve-scan/never-together | loaded | n/a | 102 | us | 26592.7 | 27292.8 | 26179.2 | 27464.6 | 55.9 | 55.9 | n/a (serve) | 3 distinct requests, at least 100 timed | 3.12 -> 3.12 |
| answer/f10000/serve-scan/phrase | loaded | n/a | 102 | us | 91378.7 | 92330.0 | 26208.7 | 92779.3 | 55.9 | 55.9 | n/a (serve) | 3 distinct requests, at least 100 timed | 3.32 -> 3.12 |
| answer/f10000/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 47.8 | 51.0 | 42.2 | 74.9 | 45.6 | 45.5 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 8.5 | 10.7 | 8.1 | 33.4 | 45.5 | 45.5 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 12.0 | 15.8 | 8.9 | 32.8 | 45.6 | 45.5 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 7.4 | 9.1 | 7.1 | 27.9 | 45.6 | 45.6 | n/a (serve) | 2 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 119.3 | 125.2 | 116.7 | 140.3 | 45.6 | 45.6 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 9.5 | 11.6 | 9.2 | 49.0 | 45.6 | 45.5 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f10000/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 21.6 | 131.4 | 17.6 | 161.2 | 45.6 | 45.5 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.93 -> 2.93 |
| answer/f100000/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 206.1 | 212.8 | 200.1 | 218.0 | 374.4 | - | 0.0 | 5 distinct requests | 3.16 -> 3.07 |
| answer/f100000/query/in-1-file | loaded | warm | 20 | ms | 198.6 | 208.6 | 195.1 | 214.6 | 374.0 | - | 0.0 | 5 distinct requests | 3.12 -> 3.17 |
| answer/f100000/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 202.2 | 210.3 | 194.1 | 215.3 | 374.0 | - | 0.0 | 5 distinct requests | 3.17 -> 3.16 |
| answer/f100000/query/in-no-file | loaded | warm | 20 | ms | 196.5 | 205.2 | 192.6 | 219.3 | 374.0 | - | 0.0 | 2 distinct requests | 2.98 -> 2.9 |
| answer/f100000/query/in-over-10pct | loaded | warm | 20 | ms | 213.6 | 220.7 | 209.0 | 221.2 | 377.3 | - | 0.0 | 5 distinct requests | 3.07 -> 2.98 |
| answer/f100000/query/never-together | loaded | warm | 21 | ms | 195.7 | 201.8 | 190.3 | 204.8 | 374.0 | - | 0.0 | 3 distinct requests | 2.9 -> 3.15 |
| answer/f100000/query/phrase | loaded | warm | 21 | ms | 207.3 | 213.1 | 201.7 | 228.8 | 377.3 | - | 0.0 | 3 distinct requests | 2.9 -> 2.9 |
| answer/f100000/search/in-0.5-to-10pct | loaded | warm | 5 | ms | 5376.5 | 5688.4 | 5260.6 | 5688.4 | 1661.4 | - | 0.0 | 5 distinct requests, capped at 5 requests | 3.03 -> 2.74 |
| answer/f100000/search/in-1-file | loaded | NOT WARM | 5 | ms | 8275.8 | 8981.7 | 7491.2 | 8981.7 | 1661.0 | - | 311.6 | 5 distinct requests, capped at 5 requests | 2.77 -> 2.46 |
| answer/f100000/search/in-2-to-0.5pct | loaded | NOT WARM | 5 | ms | 6260.1 | 6331.9 | 5488.4 | 6331.9 | 1661.0 | - | 63.6 | 5 distinct requests, capped at 5 requests | 2.46 -> 3.03 |
| answer/f100000/search/in-no-file | loaded | warm | 5 | ms | 5558.6 | 5651.6 | 5287.4 | 5651.6 | 1639.0 | - | 0.0 | 2 distinct requests, capped at 5 requests | 2.55 -> 2.76 |
| answer/f100000/search/in-over-10pct | loaded | warm | 5 | ms | 5515.7 | 5689.2 | 5324.2 | 5689.2 | 1640.3 | - | 0.0 | 5 distinct requests, capped at 5 requests | 2.74 -> 2.55 |
| answer/f100000/search/never-together | loaded | warm | 5 | ms | 5574.1 | 5890.4 | 5371.5 | 5890.4 | 1633.6 | - | 0.0 | 3 distinct requests, capped at 5 requests | 2.8 -> 2.86 |
| answer/f100000/search/phrase | loaded | warm | 5 | ms | 5587.8 | 5705.6 | 5470.6 | 5705.6 | 1634.5 | - | 0.0 | 3 distinct requests, capped at 5 requests | 2.76 -> 2.8 |
| answer/f100000/serve-find/in-0.5-to-10pct | loaded | n/a | 200 | us | 2632.4 | 2856.1 | 2484.7 | 3210.8 | 362.1 | 362.1 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.03 -> 3.03 |
| answer/f100000/serve-find/in-1-file | loaded | n/a | 200 | us | 7.8 | 9.5 | 7.3 | 56.3 | 355.5 | 355.5 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.03 -> 3.03 |
| answer/f100000/serve-find/in-2-to-0.5pct | loaded | n/a | 200 | us | 15.5 | 21.4 | 12.2 | 58.7 | 355.6 | 355.5 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.03 -> 3.03 |
| answer/f100000/serve-find/in-no-file | loaded | n/a | 200 | us | 6.5 | 7.9 | 6.2 | 51.0 | 355.4 | 355.4 | n/a (serve) | 2 distinct requests, at least 200 timed | 3.11 -> 3.11 |
| answer/f100000/serve-find/in-over-10pct | loaded | n/a | 200 | us | 27077.6 | 28120.4 | 26683.1 | 29457.2 | 486.4 | 486.4 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.03 -> 3.11 |
| answer/f100000/serve-find/never-together | loaded | n/a | 201 | us | 6.8 | 10.3 | 6.5 | 50.0 | 355.4 | 355.4 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.11 -> 3.11 |
| answer/f100000/serve-find/phrase | loaded | n/a | 201 | us | 302.0 | 9198.5 | 277.9 | 11596.2 | 400.4 | 400.4 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.11 -> 3.11 |
| answer/f100000/serve-scan/in-0.5-to-10pct | loaded | n/a | 100 | us | 18698.6 | 19544.0 | 17420.6 | 21835.7 | 445.7 | 445.6 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.4 -> 3.52 |
| answer/f100000/serve-scan/in-1-file | loaded | n/a | 100 | us | 258800.5 | 848314.5 | 226524.1 | 855524.0 | 445.6 | 231.6 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.11 -> 3.19 |
| answer/f100000/serve-scan/in-2-to-0.5pct | loaded | n/a | 100 | us | 240852.9 | 848946.3 | 230261.0 | 861214.5 | 445.6 | 223.4 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.19 -> 3.4 |
| answer/f100000/serve-scan/in-no-file | loaded | n/a | 100 | us | 796099.2 | 805636.2 | 785850.5 | 812465.6 | 445.6 | 223.4 | n/a (serve) | 2 distinct requests, at least 100 timed | 3.52 -> 3.6 |
| answer/f100000/serve-scan/in-over-10pct | loaded | n/a | 100 | us | 17692.6 | 18011.8 | 17112.7 | 22343.0 | 445.7 | 445.6 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.52 -> 3.52 |
| answer/f100000/serve-scan/never-together | loaded | n/a | 102 | us | 824894.5 | 833609.7 | 231220.4 | 844179.8 | 445.6 | 223.4 | n/a (serve) | 3 distinct requests, at least 100 timed | 3.48 -> 3.05 |
| answer/f100000/serve-scan/phrase | loaded | n/a | 102 | us | 238114.3 | 841692.8 | 29129.8 | 844057.6 | 445.6 | 226.0 | n/a (serve) | 3 distinct requests, at least 100 timed | 3.6 -> 3.48 |
| answer/f100000/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 145.7 | 158.7 | 139.4 | 395.4 | 360.8 | 360.8 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.03 -> 3.03 |
| answer/f100000/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 8.8 | 10.5 | 8.1 | 48.5 | 360.8 | 360.8 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.86 -> 2.86 |
| answer/f100000/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 14.6 | 19.0 | 10.9 | 62.6 | 360.8 | 360.7 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.03 -> 3.03 |
| answer/f100000/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 7.2 | 9.1 | 6.9 | 49.8 | 360.8 | 360.8 | n/a (serve) | 2 distinct requests, at least 200 timed | 3.03 -> 3.03 |
| answer/f100000/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 770.0 | 801.3 | 759.0 | 939.2 | 360.8 | 360.8 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.03 -> 3.03 |
| answer/f100000/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 9.8 | 13.6 | 9.2 | 57.9 | 360.8 | 360.7 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.03 -> 3.03 |
| answer/f100000/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 888.0 | 2116.5 | 867.7 | 2272.1 | 360.8 | 360.7 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.03 -> 3.03 |
| answer/heavy/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 134.0 | 140.4 | 131.5 | 140.6 | 279.0 | - | 0.0 | 5 distinct requests | 2.83 -> 2.84 |
| answer/heavy/query/in-1-file | loaded | warm | 20 | ms | 133.4 | 135.4 | 132.6 | 135.8 | 279.1 | - | 0.0 | 5 distinct requests | 3.15 -> 2.83 |
| answer/heavy/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 134.3 | 136.2 | 133.7 | 136.5 | 279.0 | - | 0.0 | 5 distinct requests | 2.83 -> 2.83 |
| answer/heavy/query/in-no-file | loaded | warm | 20 | ms | 131.3 | 134.0 | 130.5 | 136.9 | 279.0 | - | 0.0 | 2 distinct requests | 2.84 -> 2.77 |
| answer/heavy/query/in-over-10pct | loaded | warm | 20 | ms | 131.4 | 141.5 | 129.5 | 145.5 | 279.1 | - | 0.0 | 5 distinct requests | 2.84 -> 2.84 |
| answer/heavy/query/never-together | loaded | warm | 21 | ms | 130.6 | 137.3 | 129.6 | 145.9 | 279.0 | - | 0.0 | 3 distinct requests | 2.79 -> 2.79 |
| answer/heavy/query/phrase | loaded | warm | 21 | ms | 135.9 | 164.4 | 129.2 | 172.3 | 280.1 | - | 0.0 | 3 distinct requests | 2.77 -> 2.79 |
| answer/heavy/search/in-0.5-to-10pct | loaded | warm | 20 | ms | 3288.2 | 3351.3 | 3188.4 | 3433.7 | 1301.4 | - | 0.0 | 5 distinct requests | 2.68 -> 3.05 |
| answer/heavy/search/in-1-file | loaded | warm | 20 | ms | 3255.5 | 3345.3 | 3156.0 | 3441.6 | 1301.4 | - | 0.0 | 5 distinct requests | 3.65 -> 2.92 |
| answer/heavy/search/in-2-to-0.5pct | loaded | warm | 20 | ms | 3270.9 | 3380.7 | 3196.8 | 3532.3 | 1301.4 | - | 0.0 | 5 distinct requests | 2.92 -> 2.68 |
| answer/heavy/search/in-no-file | loaded | warm | 20 | ms | 3210.7 | 3504.5 | 3188.4 | 3766.5 | 1301.4 | - | 0.0 | 2 distinct requests | 3.08 -> 3.15 |
| answer/heavy/search/in-over-10pct | loaded | warm | 20 | ms | 3285.8 | 3461.4 | 3194.5 | 3622.7 | 1301.4 | - | 0.0 | 5 distinct requests | 3.05 -> 3.08 |
| answer/heavy/search/never-together | loaded | warm | 21 | ms | 3260.4 | 3480.4 | 3184.8 | 3559.4 | 1301.4 | - | 0.0 | 3 distinct requests | 3.1 -> 3.24 |
| answer/heavy/search/phrase | loaded | warm | 21 | ms | 3259.1 | 3457.7 | 3187.8 | 3483.1 | 1301.4 | - | 0.0 | 3 distinct requests | 3.15 -> 3.1 |
| answer/heavy/serve-find/in-0.5-to-10pct | loaded | n/a | 200 | us | 91.2 | 534.2 | 66.1 | 777.2 | 277.4 | 277.4 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-find/in-1-file | loaded | n/a | 200 | us | 8.2 | 10.3 | 7.1 | 40.9 | 275.8 | 275.8 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-find/in-2-to-0.5pct | loaded | n/a | 200 | us | 13.8 | 668.4 | 10.9 | 947.9 | 277.2 | 277.2 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-find/in-no-file | loaded | n/a | 200 | us | 6.5 | 7.9 | 6.3 | 37.7 | 275.7 | 275.7 | n/a (serve) | 2 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-find/in-over-10pct | loaded | n/a | 200 | us | 872.7 | 3390.1 | 488.9 | 4375.5 | 282.9 | 282.9 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-find/never-together | loaded | n/a | 201 | us | 7.2 | 9.1 | 6.8 | 46.0 | 275.7 | 275.7 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-find/phrase | loaded | n/a | 201 | us | 588.3 | 1007.0 | 12.6 | 1386.3 | 283.0 | 283.0 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-scan/in-0.5-to-10pct | loaded | n/a | 100 | us | 33357.4 | 58714.2 | 12367.2 | 59124.0 | 288.7 | 288.6 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.09 -> 3.08 |
| answer/heavy/serve-scan/in-1-file | loaded | n/a | 100 | us | 209772.0 | 215189.5 | 208572.6 | 220001.0 | 299.0 | 182.2 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.24 -> 3.19 |
| answer/heavy/serve-scan/in-2-to-0.5pct | loaded | n/a | 100 | us | 29094.8 | 206562.0 | 2957.0 | 212136.0 | 309.8 | 309.8 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.19 -> 3.09 |
| answer/heavy/serve-scan/in-no-file | loaded | n/a | 100 | us | 818468.1 | 833078.3 | 810983.5 | 836044.3 | 298.9 | 141.1 | n/a (serve) | 2 distinct requests, at least 100 timed | 3.08 -> 3.32 |
| answer/heavy/serve-scan/in-over-10pct | loaded | n/a | 100 | us | 4737.4 | 6301.7 | 3469.8 | 6437.9 | 288.7 | 288.7 | n/a (serve) | 5 distinct requests, at least 100 timed | 3.08 -> 3.08 |
| answer/heavy/serve-scan/never-together | loaded | n/a | 102 | us | 205157.9 | 212245.5 | 204287.6 | 213145.3 | 298.9 | 198.8 | n/a (serve) | 3 distinct requests, at least 100 timed | 3.07 -> 2.84 |
| answer/heavy/serve-scan/phrase | loaded | n/a | 102 | us | 207392.0 | 295428.2 | 77013.0 | 306246.7 | 299.0 | 191.7 | n/a (serve) | 3 distinct requests, at least 100 timed | 3.32 -> 3.07 |
| answer/heavy/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 33.2 | 43.2 | 23.7 | 70.2 | 278.0 | 278.0 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 10.2 | 13.3 | 8.9 | 36.7 | 278.0 | 278.0 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 13.3 | 59.6 | 10.0 | 121.2 | 278.0 | 278.0 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 7.2 | 8.7 | 6.8 | 33.7 | 278.0 | 278.0 | n/a (serve) | 2 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 58.8 | 111.4 | 45.8 | 199.2 | 278.0 | 278.0 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 10.0 | 12.7 | 9.3 | 31.8 | 278.0 | 278.0 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/heavy/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 385.6 | 717.7 | 68.0 | 773.6 | 278.0 | 278.0 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.24 -> 3.24 |
| answer/judged-local/query/scan | loaded | warm | 21 | ms | 5.6 | 34.9 | 4.7 | 35.3 | 14.4 | - | 0.0 | 7 distinct requests | 2.89 -> 2.89 |
| answer/judged-local/query/search | loaded | warm | 51 | ms | 9.3 | 10.9 | 8.4 | 11.5 | 14.5 | - | 0.0 | 51 distinct requests | 2.89 -> 2.89 |
| answer/judged-local/search/scan | loaded | warm | 21 | ms | 3.3 | 33.4 | 2.9 | 33.5 | 2.7 | - | 0.0 | 7 distinct requests | 3.62 -> 3.62 |
| answer/judged-local/search/search | loaded | warm | 51 | ms | 141.2 | 148.4 | 2.6 | 149.8 | 77.7 | - | 0.0 | 51 distinct requests | 2.89 -> 3.62 |
| answer/judged-local/serve-scan/scan | loaded | n/a | 105 | us | 122.3 | 29132.5 | 48.9 | 29464.9 | 17.8 | 17.8 | n/a (serve) | 7 distinct requests, at least 100 timed | 3.62 -> 3.62 |
| answer/judged-local/serve-search_knowledge/search | loaded | n/a | 204 | us | 19.1 | 47.5 | 9.5 | 101.4 | 14.5 | 14.5 | n/a (serve) | 51 distinct requests, at least 200 timed | 3.62 -> 3.62 |
| answer/judged-text/query/judged | loaded | warm | 181 | ms | 3.4 | 3.6 | 3.1 | 3.8 | 3.4 | - | 0.0 | 181 distinct requests | 2.79 -> 2.79 |
| answer/judged-text/search/judged | loaded | warm | 181 | ms | 12.4 | 12.7 | 11.6 | 13.5 | 8.1 | - | 0.0 | 181 distinct requests | 2.79 -> 2.89 |
| answer/judged-text/serve-find/judged | loaded | n/a | 362 | us | 7.3 | 18.6 | 5.9 | 255.4 | 3.6 | 3.6 | n/a (serve) | 181 distinct requests, at least 200 timed | 2.89 -> 2.89 |
| answer/judged-text/serve-search_knowledge/judged | loaded | n/a | 362 | us | 21.6 | 38.7 | 8.2 | 46.2 | 3.7 | 3.7 | n/a (serve) | 181 distinct requests, at least 200 timed | 2.89 -> 2.89 |

#### Sampled split (ReleaseSafe build made only for sampling; samples are 1 ms apart, 3 s each)

Cells in this table: 4 loaded; 1-minute load from 2.83 to 3.05 at the cells' starts and ends.

| cell | label | sample | total samples | idle or waiting | group counts (inclusive) | other |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| sample/judged-local/direct-search | loaded | 1 | 129 | 0 | building_in_memory_index 124, opening_snapshot_and_query 5, writing_answer 0 | 0 |
| sample/judged-local/direct-search | loaded | 2 | 119 | 0 | building_in_memory_index 114, opening_snapshot_and_query 5, writing_answer 0 | 0 |
| sample/judged-local/direct-search | loaded | 3 | 115 | 0 | building_in_memory_index 110, opening_snapshot_and_query 5, writing_answer 0 | 0 |
| sample/judged-local/serve-scan | loaded | 1 | 2279 | 6 | scan_operation 2270, reading_stored_source (inside scan_operation) 175, snapshot_check_per_request 0, writing_response 1 | 2 |
| sample/judged-local/serve-scan | loaded | 2 | 2282 | 5 | scan_operation 2274, reading_stored_source (inside scan_operation) 159, snapshot_check_per_request 1, writing_response 1 | 1 |
| sample/judged-local/serve-scan | loaded | 3 | 2291 | 7 | scan_operation 2281, reading_stored_source (inside scan_operation) 166, snapshot_check_per_request 1, writing_response 2 | 0 |
| sample/judged-local/serve-search | loaded | 1 | 2285 | 991 | finding 436, building_answer_json 428, snapshot_check_per_request 262, writing_response 92 | 76 |
| sample/judged-local/serve-search | loaded | 2 | 2294 | 990 | finding 477, building_answer_json 434, snapshot_check_per_request 230, writing_response 89 | 74 |
| sample/judged-local/serve-search | loaded | 3 | 2291 | 982 | finding 445, building_answer_json 469, snapshot_check_per_request 243, writing_response 81 | 71 |
| sample/judged-text/serve-search | loaded | 1 | 2320 | 859 | finding 432, building_answer_json 536, snapshot_check_per_request 287, writing_response 109 | 97 |
| sample/judged-text/serve-search | loaded | 2 | 2324 | 862 | finding 473, building_answer_json 530, snapshot_check_per_request 260, writing_response 96 | 103 |
| sample/judged-text/serve-search | loaded | 3 | 2325 | 878 | finding 432, building_answer_json 547, snapshot_check_per_request 280, writing_response 88 | 100 |

#### Sharing between generations: after one `index --update`, how much of each new section file the old one holds by a common prefix and suffix (second rework; commit `04bef8a3`)

Cells in this table: 4 loaded; 1-minute load from 2.81 to 2.91 at the cells' starts and ends.

| cell | label | new sections bytes | shared by prefix and suffix | share | byte-identical sections | files written in index dir | old generation files touched | per section (shared / size, bytes) |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| sharing/f10000/middle-file | loaded | 17,838,164 | 6,187,506 | 34.7 % | none | 7 | 2 | documents 4,806,235 / 9,693,623; lexical 691,328 / 6,403,565; profile 415,001 / 830,752; source 94,929 / 550,065; state 180,013 / 360,159 |
| sharing/f10000/one-small | loaded | 17,838,160 | 8,236,839 | 46.2 % | none | 7 | 2 | documents 6,405,765 / 9,693,623; lexical 921,114 / 6,403,561; profile 553,335 / 830,752; source 116,600 / 550,065; state 240,025 / 360,159 |
| sharing/f10000/first-file | loaded | 17,838,156 | 12,354,265 | 69.3 % | none | 7 | 2 | documents 9,620,357 / 9,693,623; lexical 1,383,244 / 6,403,557; profile 830,632 / 830,752; source 160,019 / 550,065; state 360,013 / 360,159 |
| sharing/f10000/last-file | loaded | 17,838,164 | 30,166 | 0.2 % | none | 7 | 2 | documents 47 / 9,693,623; lexical 16 / 6,403,565; profile 26 / 830,752; source 30,028 / 550,065; state 49 / 360,159 |

#### Growth: ten one-file updates through `searchd apply`, one after the other (second rework; commit `04bef8a3`)

Cells in this table: 1 loaded; 1-minute load from 2.91 to 2.91 at the cells' starts and ends.

| cell | label | updates | index dir bytes before -> after | files before -> after | generations after | wall p50 per update (ms) | load start -> end |
| --- | --- | ---: | --- | --- | --- | ---: | --- |
| growth/f10000/ten-apply | loaded | 10 | 17,838,917 -> 196,220,199 | 8 -> 58 | [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11] | 68.1 | 2.91 -> 2.91 |

## 7. What stands out

Measured facts, each with the cell it comes from (cell ids as in `docs/evidence/s7-t3/results.json` and the tables above). All cells are labelled loaded; times carry that load, sizes and bytes written do not. No target and no verdict.

### 7.1 Updates

- **One changed file publishes a whole new generation, and that is the documented design.** `docs/architecture.md` lists, among the limits of the reference design, "every update still publishes a complete snapshot"; `docs/incremental-indexing.md` says "No delta segments ... Every generation still writes whole sections"; `docs/generation-lifecycle.md` says nothing is deleted unless the caller asks. The cells show what that costs: `update/f10000/one-small` wrote 17,838,990 bytes to the index directory of 17,838,917 bytes, in 7 files, the directory going from 17,838,917 to 35,677,077 bytes with generations [1, 2] (`update/f10000/one-small`); `update/f100000/one-small` wrote 166,922,971 of 166,922,903 bytes (`update/f100000/one-small`); `update/heavy/one-small` wrote 160,371,662 of 160,371,595 (`update/heavy/one-small`). The sections are `documents`, `lexical`, `profile`, `source` and `state`; their new copies are 9,693,623, 6,403,561, 830,752, 550,065 and 360,159 bytes on 10,000 files (`sharing/f10000/one-small`), plus a manifest and the state file.
- **The new section files share bytes with the old ones only up to where the changed file sorts, so the shared-bytes figure describes the position of the change, not updates.** On the 10,000-file folder, one changed file: first file by path 69.3 % of the new section bytes shared by common prefix plus suffix (12,354,265 of 17,838,156 bytes; `sharing/f10000/first-file`), middle file 34.7 % (`sharing/f10000/middle-file`), last file 0.2 % (30,166 of 17,838,164 bytes; `sharing/f10000/last-file`), the harness's own pick (position 3,334 of 10,000 by path) 46.2 % (`sharing/f10000/one-small`; `sharing/f10000/one-small` and `sharing/f100000/one-small` of the main run: 46.2 % and 46.2 %). Every section's common prefix ends within its first 16 to 32 bytes (`common_prefix` in each cell's `sections`), so what is shared is the part of each file after the changed file's records. A prefix-and-suffix comparison says nothing about what a writer that reused unchanged parts could save. On 100,000 files the harness's pick shares 46.2 % by section: `documents` 66 %; `lexical` 14 %; `profile` 67 %; `source` 20 %; `state` 67 % (`sharing/f100000/one-small`). None of the five sections is byte-identical to its predecessor after a change.
- **"Nothing changed" also publishes a whole new generation**: 166,922,903 bytes written, the directory 166,922,903 to 333,844,975 bytes (`update/f100000/nothing`); four sections come out byte-identical to the old generation's (documents, lexical, profile, source) and only `state` differs (3,600,142 of its 3,600,159 bytes shared; `sharing/f100000/nothing`; on 10,000 files the same four, `sharing/f10000/nothing`). No document says whether it should; it is a consequence of the design above that is undecided, not a fault.
- **Bytes written per changed file** follow from that design: 166,922,971 bytes for 1 file (`update/f100000/one-small`), 166,971,771 bytes in total for 1 % changed (1,000 files; 166,972 per file, rounded; `update/f100000/pct-change`).
- **Renames** wrote 166,922,919 bytes for one file on 100,000 files (`update/f100000/one-rename`) and 166,938,903 for 1 % (`update/f100000/pct-rename`).
- **The directory over repeated updates** (`growth/f10000/ten-apply`, second rework; ten one-file updates through `searchd apply`, one after the other, on the 10,000-file index): 17,838,917 bytes in 8 files with generation 1, then 196,220,199 bytes in 58 files with generations 1 to 11 after the tenth (17,838,128 bytes added per update; wall p50 68 ms per update). Nothing in `searchd apply` or in the `apply_changes` of `serve` and `mcp` takes a retention option, so they never prune (`docs/generation-lifecycle.md`). The callers that can set `keep_generations`: `ss_index_folder` and `ss_apply_changes` (options), `ss_import_json` (a field of its payload), `searchd index` and `searchd import-json` (`--keep-generations N`), and the Dart binding's `IndexFolderOptions`, `ApplyChangesOptions` and `SnapshotInterchangeV1` (same document). [CAP-23](requirements/cap-23-cli-generation-retention.md) (Proposed, not approved) is where retention is being decided.
- **The host paths** (`searchd apply` and `apply_changes` over `serve --allow-write`) wrote 166,922,888 and 166,922,888 bytes for one file on 100,000 files (`apply/f100000/one-small`, `applyserve/f100000/one-small`), p50 485 ms and 644 ms (at the client) against 1,979 ms for `index --update` (`update/f100000/one-small`); on 10,000 files 56 ms, 70 ms and 197 ms (`apply/f10000/one-small`, `applyserve/f10000/one-small`, `update/f10000/one-small`). Request files: 1,986 bytes for one file, 1,208,629 for 1,000 changed files, 68,913 for 1,000 deleted (`apply/f100000/one-small`, `apply/f100000/pct-change`, `apply/f100000/pct-delete`).
- **The `serve` request limit** (`applyserve/f100000/pct-change`, "not measured": the process exited without an answer on the one request size sent, 1,208,629 bytes). Before S6-T32, `searchd serve` read a request line into a 1 MiB buffer (`zig/src/interfaces/main.zig`) and exited with `StreamTooLong` and no answer at 1,048,576 bytes or more; `searchd mcp` has an 8 MiB limit (`max_line_bytes`, `zig/src/interfaces/mcp.zig`) and answers a parse error and goes on (the validator's trials, in the task file's Validation, not cells). The same 1,000 changes through `searchd apply` worked (`apply/f100000/pct-change`). Follow-up: S6-T32, done: merged 7 Dec 2026, the limit is now 8 MiB and `serve` answers with an error and goes on ([S6-T32](tasks/S6-T32.md); see the note at the harness description).
- **`--keep-generations 1`** (`keepgen/f10000/one-small`): the directory went 17,838,917 to 17,838,990 bytes with generations [2], and the 5 files of generation 1 were gone (documents-1.hybseg, lexical-1.hyblex, profile-1.hybprf, source-1.hybsrc, state-1.hybstate). The engine's report says `pruned_files` 2 and `prune_failures` 0: `pruned_files` counts the documents and lexical files only, a known limit listed in `docs/generation-lifecycle.md` ("What a report says") and put to the maintainer by CAP-23; the other three sections' deletions are not counted. Without the option the directory went 17,838,917 to 35,677,077 bytes with generations [1, 2] (`update/f10000/one-small`). That the older generation is removed after the new one is written, so the peak on disk is still two, follows from `lifecycle.publishLeasedKeepingWithProfile` (the reviewer's reading of the code); no cell measures the peak.
- **Two existing files change** besides the new generation's files (`old_generation_files_touched` 2 in `sharing/f10000/one-small`): the manifest and the state file, which are replaced by rename, not rewritten in place.
- **The largest file that stays under the limit** (`update/heavy/one-large`): p50 826 ms against 481 ms for a small file (`update/heavy/one-small`); bytes written 160,371,666 against 160,371,662.
- **Warm**: the update, apply and keep-generations cells read 0 to 967 KB from storage at the median (`update/*`, `apply/*`, `applyserve/*`, `keepgen/*`; none is marked NOT WARM among them).

### 7.2 Build: growth from 1,000 to 100,000 files

| folder | files | wall p50 | peak memory | index bytes | warm | cell |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| f1000 | 1,000 | 60 ms | 22 MB | 1,802,165 | warm | `build/f1000` |
| f10000 | 10,000 | 593 ms | 189 MB | 17,838,917 | warm | `build/f10000` |
| f100000 | 100,000 | 7,191 ms | 1474 MB | 166,922,903 | NOT WARM (median storage read 175 MB) | `build/f100000` |
| heavy | 10,000 | 3,606 ms | 1319 MB | 160,371,595 | warm | `build/heavy` |

- From `build/f1000` to `build/f100000` the files grow 100 times, the wall time 119 times, the peak memory 69 times and the index 93 times (the 100,000-file build is marked NOT WARM: its runs read 175 MB at the median, and their wall times were, in order, 8,471, 8,303, 7,191, 6,295, 5,935 ms; `build/f100000`).
- `build/heavy` (10,000 files like `f10000`, with eight files of 2 to 8 MiB and uneven sizes): index 160,371,595 bytes against 17,838,917 for `build/f10000`, peak memory 1319 MB against 189 MB, wall 3,606 ms against 593 ms.
- **The two files over the limit** (`build/heavy`): the engine reports `files_indexed` 9998 and `too_large` 2 of 10,000 files.

### 7.3 Answering

- **The cost of starting a process** (`start/process`): `searchd --help` takes p50 2.53 ms, p95 2.83 ms, peak memory 2 MB; it is inside every wall time of the `query` and `search` cells and can be taken off them.
- **`searchd query`** (a new process, with an index; no `answer/*/query/*` cell is marked NOT WARM): 100,000 files p50 196 ms to 214 ms over the bands (`answer/f100000/query/in-no-file`: 197 ms; `answer/f100000/query/in-1-file`: 199 ms; `answer/f100000/query/in-over-10pct`: 214 ms), peak memory 374 MB; 10,000 files 27 ms to 30 ms; judged text (270 files) 3.4 ms (`answer/judged-text/query/judged`).
- **`searchd search`** (no index; builds in memory per request): 100,000 files (5 requests per band): p50 5,559 ms (`answer/f100000/search/in-no-file`) to 8,276 ms (`answer/f100000/search/in-1-file`), peak memory 1661 MB; on the heavy folder 3,255 ms to 3,286 ms (`answer/heavy/search/in-1-file`, `answer/heavy/search/in-over-10pct`), 1301 MB; judged text 12.4 ms against 3.4 ms for `query` (`answer/judged-text/search/judged`, `answer/judged-text/query/judged`).
- **Which `search` cells are warm**: `answer/f100000/search/in-1-file` NOT WARM (median storage read 312 MB, 3.76 of the source folder); `answer/f100000/search/in-2-to-0.5pct` NOT WARM (median storage read 64 MB, 0.77 of the source folder); every other `answer/*/search/*` and `answer/*/query/*` cell is warm. Their runs' reads fall from run to run (`answer/f100000/search/in-1-file`: 410, 312, 312, 312, 232 MB, in order), so the p50 of a NOT WARM cell includes reading; the cause is the machine's memory pressure (first paragraph).
- **A held-open `serve`** (after the unmeasured first request; one request at a time): `search_knowledge` on 100,000 files p50 8.8 us in 1 file, 14.6 us in 4 to 9 files, 145.7 us in 6,250 files, 770.0 us in over 10 % of files, 888.0 us for a phrase (`answer/f100000/serve-search_knowledge/in-1-file`, `.../in-2-to-0.5pct`, `.../in-0.5-to-10pct`, `.../in-over-10pct`, `.../phrase`); `find` 7.8 us, 2,632.4 us, 27,077.6 us (`answer/f100000/serve-find/in-1-file`, `.../in-0.5-to-10pct`, `.../in-over-10pct`).
- **`serve` `scan`** on 100,000 files: p50 796 ms for a word in no file, 825 ms for two words that never share a file, 259 ms for a word in 1 file (p95 848 ms), 18 ms for a word in over 10 % of files (`answer/f100000/serve-scan/in-no-file`, `.../never-together`, `.../in-1-file`, `.../in-over-10pct`); heavy folder, no file: 818 ms (`answer/heavy/serve-scan/in-no-file`).
- **The floor under every `serve` cell** (`floor/serve`, second rework): the harness's `ServeSession` against a stand-in server that answers each line at once with 939 bytes takes p50 3.33 us (p95 5.12 us, min 3.21 us, 400 requests); a `serve` cell's p50 includes it. Each `serve` cell repeats 2 to 5 distinct requests 40 to 100 times in the same order after one unmeasured request, so it measures a warmed path: the reviewer measured, from the builder's per-request arrays (not committed), that the first pass over a cell's distinct requests had a median 2.2 times the cell's p50 across the 44 cells whose p50 is under 50 us (up to 5.0 times), so a newly started server's first requests cost about twice as much (the reviewer's figure, Verdict section 1, not a cell of this document).
- **Memory of `serve` on 100,000 files**: resident after the last request 361 MB, peak at exit 361 MB (`answer/f100000/serve-search_knowledge/in-1-file`); 486 MB and 486 MB after `find` on a word in over 10 % of files (`answer/f100000/serve-find/in-over-10pct`); 223 MB and 446 MB after `scan` (`answer/f100000/serve-scan/in-no-file`).
- **No index, 100,000 files, against a build**: `searchd search` p50 5,559 ms (`answer/f100000/search/in-no-file`, warm) and the build p50 7,191 ms (`build/f100000`, NOT WARM); peak memory 1639 MB and 1474 MB.

### 7.4 The sampled split (taken on a ReleaseSafe build made only for sampling; counts of three samples added)

Shares move with the build mode, the request mix and the load; they are not the shipped build's shares.

- `sample/judged-text/serve-search`: 6969 samples, idle 2599 (37 %), busy 4370: finding 1337 (31 % of busy), building_answer_json 1613 (37 % of busy), snapshot_check_per_request 827 (19 % of busy), writing_response 293 (7 % of busy); unmatched 300; 400372 requests sent over the three windows.
- `sample/judged-local/serve-search`: 6870 samples, idle 2963 (43 %), busy 3907: finding 1358 (35 % of busy), building_answer_json 1331 (34 % of busy), snapshot_check_per_request 735 (19 % of busy), writing_response 262 (7 % of busy); unmatched 221; 403155 requests sent over the three windows.
- `sample/judged-local/serve-scan`: 6852 samples, idle 18 (0 %), busy 6834: scan_operation 6825 (100 % of busy), reading_stored_source (inside scan_operation) 500 (7 % of busy), snapshot_check_per_request 2 (0 % of busy), writing_response 4 (0 % of busy); unmatched 3; 1365 requests sent over the three windows.
- `sample/judged-local/direct-search`: 363 samples, idle 0 (0 %), busy 363: building_in_memory_index 348 (96 % of busy), opening_snapshot_and_query 15 (4 % of busy), writing_answer 0 (0 % of busy); unmatched 0.

### 7.5 The machine during the run

The two busiest other processes at each cell's start (`busiest_processes_at_start` in every cell): `fseventsd` in 203 cells, 52 % to 119 % of a core; `other` in 178 cells, 2 % to 23 % of a core; `Finder` in 15 cells, 8 % to 98 % of a core; `launchd` in 3 cells, 7 % to 19 % of a core; `mds_stores` in 1 cells, 27 % to 27 % of a core.
The 1-minute load at cells' starts and ends ran from 2.46 to 4.79; labels: 203 loaded.

### 7.6 How far repeated cells differ (the load's effect on times)

The three cells below were taken in the run and twice more at its end (`docs/evidence/s7-t3/repeats/`), at loads 3.30, 2.85, 2.80.

| cell | p50, three runs | spread of p50 (max / min) | p95, three runs |
| --- | --- | ---: | --- |
| `build/f10000` | 593.0 ms, 558.3 ms, 558.0 ms | 1.06 | 603.7, 596.1, 560.3 |
| `answer/f10000/serve-find/in-1-file` | 8.2 us, 7.4 us, 7.4 us | 1.11 | 10.2, 9.0, 9.0 |
| `answer/f10000/serve-search_knowledge/in-over-10pct` | 119.3 us, 118.9 us, 118.6 us | 1.01 | 125.2, 125.5, 122.8 |

These three cells were all taken at loads 2.5 to 3.3; none spans the load of 4 to 5 that other cells saw, so a larger spread for those cannot be excluded. The validator's slice rerun on the earlier run's cells (task file, Validation section 8) had p50 ratios of 0.73 to 1.14 at load 3.2 to 3.6.



## 8. Where a request's time goes (ruling 7, as found)

- **Per-request time at the client for `serve`**: the `answer/<folder>/serve-<tool>/<band>` cells above (microseconds
  from the write of the request line to the end of the response line).
- **What `search_knowledge` returns, and from where.** Each result carries the chunk's text as it is stored in the
  index (`content`), with the citation (path, start and end line), scores and the section path; the answer does not
  read the source file again. There is no separate step that reads the cited lines back: a host that wants the lines
  from the source sends `read_span` as its own request. The engine has no byte budget for an answer (`top_k` is the
  only size control).
- **The stage line of `SEARCH_SIMPLI_APPLY_STAGES=1`** for the no-index `search` (it builds the index in memory through
  the apply path): see the example in section 8.1. It covers the build and not the query or the writing of the
  answer, and prints nothing for `serve`, `query` or `scan`.
- **The sampled split** is in the table headed "Sampled split" in section 6. **It is taken on a ReleaseSafe build made only
  for sampling**, because the shipped ReleaseFast binary is stripped (`zig/build.zig`) and its samples carry no
  function names; ReleaseSafe code is slower and runs safety checks. The sampler (`sample`, macOS) takes a sample
  every 1 ms for 3 s; three samples per case. The counts are samples of the main thread; "idle" is the wait for the
  next request (`readv`), shown apart; the other groups are inclusive counts of the top-most matching frame; the
  `scan` group "reading the stored source" lies inside the scan operation's count. **The shares move with the build
  mode and with the machine's load** and a 0.2 s process gives about 110 samples.

### 8.1 The stage line, an example

`SEARCH_SIMPLI_APPLY_STAGES=1 searchd search <folder> "<query>"` prints one line on standard error, milliseconds per
stage of the in-memory build. This is a single run on the judged local folder, not a table cell (the machine's load
was about 4); it shows what the line holds and that it ends at the build: the query and the writing of the answer
are not in it.

```
apply-stages {"setup":0.000,"parse_committed":0.101,"load_previous":0.010,"changes":13.038,"next_free_generation":0.000,"build_documents":99.861,"build_lexical":28.123,"encode_sections":12.620,"profile_encode":0.016,"meta":0.351,"state_encode":0.029,"filename_build":0.547,"filename_validate":0.045,"manifest_bind":0.005,"report":0.005,"total":154.750}
```

## 9. What could not be measured

- **Bytes the process asked to read** (not measured; see section 2).
- **Index size by section**: measured since S7-T3a: each build cell's JSON (`index_size_budget`) holds every file of the index split into named parts that sum to its size (`scripts/index_size_budget.py budget`); the S7-T3 numbers in section 6 were taken before it, so the split of the six folders is in the rerun.

  The split of one index, taken in S7-T3a outside the cell run (`gen_timing_corpus.py` with 10,000 files and 240,000
  terms, `searchd index --filename-index`, then `index_size_budget.py budget`; one generation, 18,422,025 bytes):

  | File | Bytes | Share of the index |
  | --- | ---: | ---: |
  | documents-1.hybseg | 9,693,600 | 52.62 % |
  | lexical-1.hyblex | 6,403,513 | 34.76 % |
  | profile-1.hybprf | 830,752 | 4.51 % |
  | source-1.hybsrc | 550,063 | 2.99 % |
  | filenames-1.hybseg | 490,036 | 2.66 % |
  | state-1.hybstate | 360,159 | 1.96 % |
  | filename-lexical-1.hyblex | 92,952 | 0.50 % |
  | MANIFEST, INDEX-STATE.json, WRITER.LOCK | 950 | 0.01 % |
- **Linux figures**: not in this task; not measured on this platform for the storage counters.
- **A cold file cache**: nothing here empties the file cache (that needs the maintainer); cells are warmed as far as plain reads allow and marked NOT WARM where the storage counter says they were not (section 2).
- **Peak disk use during an update with `--keep-generations 1`**: not measured (only the directory before and after).
- **What the engine's `pruned_files` counts**: observed (2 while five files disappeared), not explained.
- **The `serve --http` front end's request limit**: not tried.
- **Where a request's time goes, exactly.** Finding and writing the answer can be separated from outside only
  approximately, by sampling a build the project does not ship. **A proposal, not built:** an opt-in per-request record
  of monotonic nanosecond marks, printed as one line on standard error (a switch like `SEARCH_SIMPLI_APPLY_STAGES`)
  or as one field of the answer, at four points (request parsed, search or scan finished, answer built, response
  written) plus the bytes read from the source for a request that reads it, would make the split exact and
  independent of the build mode.
- **The `serve` process's resident size**: the tables print the resident size after the last request and the peak at exit, in two columns.

## 10. How to run it again

From the repository root, with `searchd` built (`cd zig && zig build -Doptimize=ReleaseFast`) and a scratch
directory outside the repository (`SCRATCH`):

```
python3 scripts/measured_baseline.py --searchd zig/zig-out/bin/searchd --scratch SCRATCH --list
python3 scripts/measured_baseline.py --searchd zig/zig-out/bin/searchd --scratch SCRATCH --make-folders
python3 scripts/measured_baseline.py --searchd zig/zig-out/bin/searchd --scratch SCRATCH --cells 'start/*,build/*'
python3 scripts/measured_baseline.py --searchd zig/zig-out/bin/searchd --scratch SCRATCH --cells 'sample/*' --sample-searchd SAFE/bin/searchd
python3 scripts/measured_baseline.py --searchd zig/zig-out/bin/searchd --scratch SCRATCH --rerun-trials
python3 scripts/measured_baseline.py --searchd zig/zig-out/bin/searchd --scratch SCRATCH --rerun-loaded   # on a quiet machine
python3 scripts/measured_baseline.py --searchd zig/zig-out/bin/searchd --scratch SCRATCH --quick     # about 80 s, every table row says quick
python3 scripts/measured_baseline.py --searchd zig/zig-out/bin/searchd --scratch SCRATCH --clean
```

`SAFE` is `cd zig && zig build -Doptimize=ReleaseSafe --prefix SAFE`. Results go to `SCRATCH/results/` (one JSON file
per cell, `results.json`, `tables.md`); a rerun skips the cells already there. Read `uptime` before each group: a cell is
labelled baseline if the 1-minute load is under 2.0 at its start and end, loaded if under 7.0 at both ends, else trial. The groups used for the
tables are listed in `docs/evidence/s7-t3/commands.txt`; none takes more than about eight minutes. The test
(`tests/test_measured_baseline.py`) runs one cell of each group in quick mode on folders of a few dozen files.

## 11. Follow-ups named here, not done here

- **Index size by section**: measured since S7-T3a: each build cell's JSON (`index_size_budget`) holds every file of the index split into named parts that sum to its size (`scripts/index_size_budget.py budget`); the S7-T3 numbers in section 6 were taken before it, so the split of the six folders is in the rerun.
- **S6-T32**: done, merged 7 Dec 2026 ([S6-T32](tasks/S6-T32.md)): the `serve` request limit is 8 MiB and a longer line is answered with an error (section 7.1 states `main`'s earlier behaviour: a 1 MiB buffer, exit with `StreamTooLong` and no answer).
- **Memory pressure per cell**: a harness change for the rerun (compressor size, file-backed pages and swap used, from `vm_stat` and `sysctl vm.swapusage`, recorded with each cell); not done here.
- **S7-T4** (the second engine): the harness is written to `searchd`'s commands; S7-T4 adds an engine adapter and a start-cost cell per engine, and decides the harness's exit status when cells hold errors (today `main` returns 0).
- **Maintainer's questions**, put by the orchestrator in the plan: whether "nothing changed" should publish a generation, and retention for `apply` and `apply_changes` (CAP-23).
- **The rerun on a restarted machine** (`--rerun-loaded`, one command, section 10).
