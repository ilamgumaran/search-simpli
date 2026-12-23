# SQLite FTS5 beside the engine: the same folders, the same passages, the same request

S7-T4. **Read this first.** Every cell in this document is labelled as the harness labels it, and all 290 cells of this run are labelled
**loaded**: the machine was not quiet (287 cells were taken in the first run; three were added and one taken again in the rework, section 14). The one-minute load average at the start or end of a cell ran from 2.02 to 3.87
(median at the start 3.12), and the machine's swap was 19,062.69 to 19,070.69 MB used of 20,480 MB before every command of the first run (18,926.69 MB before each command of the rework). No cell is a
`baseline` cell. Sizes and bytes written do not depend on that load; times do. Peak memory was read as the resident set while the machine was swapping; whether that held it down is not shown (section 5). A run on a restarted machine is owed for this
task as for S7-T3, and is one command (section 14). The document sets no target, gives no recommendation and says nothing about which
engine is better: it gives two columns and the ratio of the comparator's over the engine's.

The engine is `searchd` of this tree (`main` at `5815da0b`, `zig build -Doptimize=ReleaseFast`, sha256 in
[`evidence/s7-t4/environment.json`](evidence/s7-t4/environment.json)) and the macOS library committed with it. **[S6-T35](tasks/S6-T35.md) was not merged when
this run was taken.** It changes what an open index holds and how long an open takes, so the engine's session-memory cells
(`answer/*/serve-*`, `applyserve*/*`) and start cells are to be taken again after it merges. The comparator is SQLite's FTS5 in
Python's standard library, driven by `scripts/fts5_comparator.py` and the harness `scripts/measured_baseline.py` (the same harness and the
same cells as [the measured baseline](measured-baseline.md), S7-T3, with a second adapter).

All figures are in [`evidence/s7-t4/`](evidence/s7-t4/) (`results.json`: 290 cells, in the summary form that committed evidence keeps; `not-warm-runs.json`; `rework1/`; `commands.md`; `overlap.json`; `text-search-scores.json`;
`machine.md`). Times are wall time in milliseconds unless the header says microseconds (`us`); p50 with the p95 in brackets; "ratio" is the comparator's
figure over the engine's, to two significant figures (one rule: a ratio of 100 or more is rounded to the tens, so 110 and 150) and "n/c" where this document calls the two figures not comparable (the table's note says why); "minus start" is the cell's p50 less the p50 of the same engine's start cell
(section 4), so it is the cell with the cost of starting its process taken out. Memory is the peak resident set of the process (MB = 10^6 bytes)
unless it says footprint. Storage written is the macOS counter of bytes the process sent to the storage device.

## 1. What is compared, and what is not

Compared: for the same folders (S7-T3's generators and seeds: 1,000, 10,000 and 100,000 files, the heavy-tailed 10,000, and the two judged
folders), the same passages, and the same kind of request:

- **Passages.** The comparator indexes the passages the repository's own splitter (`search_platform.core`) cuts, with the engine's per-file
  limit applied. At every comparator build the harness reads the engine's index of the same folder and compares **every** passage (id, path, first
  line, last line, text), in a child of its own, outside the timed part. The result is in each build cell and in section 3: the six folders agree.
- **A request** asks for up to 10 passages and returns, for each, the engine's chunk id, path, first and last line, text and a score, from text held
  in the index (the engine answers from the text in its index, and so does the comparator). The engine's answer carries more fields (ranking
  parts, retrieval policy names, a generation); the comparator's does not, and the response sizes in section 8 say so.
- **The requests** are S7-T3's, by its bands (the number of files that hold the word), and the 181 judged text questions and the 51 `search` cases of the
  local-context set for the judged folders.
- **Operations:** build; update from the folder; the change list handed to a new process; the change list handed to a held-open session; a request in a
  new process; a request in a held-open session; the start cost of each process; and the consumer application's shape (section 9).

Not compared: the engine's no-index `search` way, its `scan` and `find` tools, `--keep-generations`, the sharing and growth cells, the harness's floor and the
`sample` cells (they have no counterpart: section 13 lists them); the semantic paths; any tuning of either side.

**What the comparator does not do that the engine does** (named, not imitated): the engine scores a title field (file names and headings beside the body,
`title-field-v1`); it expands words fuzzily (`fuzzy-v1`); it folds groups of equivalent characters (`fold-groups-v3`) and keeps a file-name index. FTS5 has
none of these. The comparator indexes the passage text only, and stores the path without indexing it. Both read a request as any-of-the-words (a passage needs
one word, not all; a quoted phrase is not a phrase; punctuation separates words): the comparator cuts the request into words as the engine's analyzer does and
passes each to FTS5 as a quoted string joined by `OR`. The ranks differ even where the matches are the same (section 10).

**Tamil.** FTS5's `unicode61` treats Tamil vowel signs and the virama as separators, so a Tamil word is cut into consonant fragments and a Tamil request matches
fragments; the engine keeps Tamil words whole. That holds for requests that hold Tamil script: the judged-local folder's cases (every table below that holds such a request says so). The judged-text
folder holds Tamil script in 7 of its 270 files; its `tamil-latin` band of questions holds none: its ten questions are Latin transliterations of Tamil words, so this document does not put that
band's gap down to the tokenizer (section 10 says what the band is and gives its counts). The labelled variant (Tamil marks as token characters) was run as follows: the harness's cells on the judged-local
folder (a build, requests in a new process and in a session), and the overlap of section 10 on the questions and cases of both judged folders.

## 2. The machine and the build

| | |
| --- | --- |
| Model | an Apple-silicon Mac, model identifier family Mac17 |
| Memory, CPUs | 48 GiB, 18 |
| Operating system | macOS 26 (Darwin 25.6) |
| File system | APFS (the scratch volume) |
| Python (harness and comparator) | 3.9.6 (the system interpreter) |
| SQLite | 3.51.0, the build inside that Python (`sqlite3.sqlite_version`); FTS5 enabled |
| `searchd` and library | `zig build -Doptimize=ReleaseFast` of this tree; sha256 in `environment.json` |

No machine name, serial number, user name or home path is recorded. Load: the busiest other processes the cells recorded at their start, apart from the
harness, were `fseventsd` (in 287 of the 287 cells of the first run), `other` (processes outside the system directories, names not kept: in 237 cells) and `Finder` (35 cells), the same
service S7-T3 recorded. Disk: about 20 GB free; one full-size folder and its indexes were held at a time and removed when its cells were written. **Four cells are marked NOT WARM** (the mark follows each of them, in every table and sentence that cites it) by the harness's rule (a median storage read above 5 % of the
source folder or index directory and above 64 KiB): `build/f100000`, `fts5/build/f100000` and `update/f100000/nothing` (the 100,000-file folder is 82.8 MB and the engine's index 166.9 MB; the harness read medians of 291.2, 417.8 and 324.5 MB from storage in them) and `fts5/build/f1000` (94,208 bytes read against a limit of 65,536). Their times include storage
reads; their per-run times and reads are in `not-warm-runs.json`. What was seen is the mark and the reads, and no cause is given for them. For the engine's `update/f100000/nothing` the first take's five runs read 328.5, 327.3, 324.5, 70.6 and 2.2 MB, and the retake's five runs each read between 331.4 and 335.3 MB; whether that is the file cache giving pages up under this machine's memory pressure or reads the engine makes on that path every time was not found out. **`update/f100000/nothing` was taken again for both engines** in the rework (the folder generated again for it, removed after; section 14): the engine's was
NOT WARM again (p50 6,601 ms, min 6,410, max 7,643; a median of 331.4 MB read against a 166.9 MB index; every run read between 331.4 and 335.3 MB), so the tables keep the first run's cell with its mark; the comparator's was warm
(p50 1,522 ms, min 1,491, max 1,630; a median of 0 bytes read), as its cell of the first run was (1,512 ms).

## 3. The comparator's configuration, in full

| Setting | Value |
| --- | --- |
| Index | one directory, one database file `passages.sqlite` (the `-wal` and `-shm` files are removed after the last connection closes) |
| Table | `fts5(text, chunk_id UNINDEXED, path UNINDEXED, start_line UNINDEXED, end_line UNINDEXED)`: one indexed column; the path and ids are stored, not indexed; plus a `files` table (path, size, modification time) so that an update can tell what changed |
| Tokenizer | `unicode61` (the default, `remove_diacritics 1`); variant `tamil-marks`: `unicode61` with U+0B82, U+0BBE to U+0BC2, U+0BC6 to U+0BC8, U+0BCA to U+0BCD and U+0BD7 as `tokenchars` (run as: the judged-local folder's build and request cells, and the overlap of section 10 on both judged folders' questions) |
| Ranking | `bm25(passages)`, default weights, one column; ties by row id |
| Query | the request cut into words as the engine's analyzer cuts it; `"w1" OR "w2" OR ...`, each word a quoted string; a request with no word has no result |
| Journal | write-ahead log; `wal_checkpoint(TRUNCATE)` inside the timed part at the end of every build and update |
| Ready | a build writes a `complete` row into `meta` as the last row of its last transaction (a build killed part way leaves a valid database without it); every open of an index checks the row and refuses one that lacks it, and the harness's `ready` is the same check |
| A session (`serve`) | a line that is not a JSON object, an unknown method, a request that fails and a count (`top_k`) below 1 each get an error answer, and the session goes on; an empty request is answered with an empty list (the engine answers an error: section 13) |
| Durability | `synchronous=FULL`, `fullfsync=OFF`, `checkpoint_fullfsync=OFF`: the setting that promises what the engine's publish promises (file and directory `fsync`, never `F_FULLFSYNC`); variant "no sync": `synchronous=OFF` (judged folders, build and one-changed-file cells) |
| Page and cache size | the defaults (4,096-byte pages, `cache_size` 2000 as printed) |
| Passages | `search_platform.core`'s walk and splitter with the engine's per-file limit; checked against the engine's index at every build (section 3 table below) |
| Build batches | a commit after every 2,000 files (a bound on the log, not a tuning) |
| Update from the folder | walks the folder; a file whose size and modification time equal the `files` table is not opened; a rename is a removal and an addition |
| Update from a change list | the list in the form the harness writes for the engine; the modification time is stored as 0, so a later rescan reads those files again |

SQLite's compile options, as `pragma compile_options` prints them in the interpreter the run used:
`ATOMIC_INTRINSICS=1, BUG_COMPATIBLE_20160819, CCCRYPT256, CODEC=see-cccrypt, COMPILER=clang-21.0.0, DEFAULT_AUTOVACUUM, DEFAULT_CACHE_SIZE=2000, DEFAULT_CKPTFULLFSYNC, DEFAULT_FILE_FORMAT=4, DEFAULT_JOURNAL_SIZE_LIMIT=32768, DEFAULT_LOOKASIDE=1200,102, DEFAULT_MEMSTATUS=0, DEFAULT_MMAP_SIZE=0, DEFAULT_PAGE_SIZE=4096, DEFAULT_PCACHE_INITSZ=20, DEFAULT_RECURSIVE_TRIGGERS, DEFAULT_SECTOR_SIZE=4096, DEFAULT_SYNCHRONOUS=2, DEFAULT_WAL_AUTOCHECKPOINT=1000, DEFAULT_WAL_SYNCHRONOUS=1, DEFAULT_WORKER_THREADS=0, DIRECT_OVERFLOW_READ, DQS=3, ENABLE_API_ARMOR, ENABLE_BYTECODE_VTAB, ENABLE_COLUMN_METADATA, ENABLE_DBSTAT_VTAB, ENABLE_FTS3, ENABLE_FTS3_PARENTHESIS, ENABLE_FTS3_TOKENIZER, ENABLE_FTS4, ENABLE_FTS5, ENABLE_LOCKING_STYLE=1, ENABLE_MATH_FUNCTIONS, ENABLE_NORMALIZE, ENABLE_PREUPDATE_HOOK, ENABLE_RTREE, ENABLE_SESSION, ENABLE_SETLK_TIMEOUT, ENABLE_SNAPSHOT, ENABLE_SQLLOG, ENABLE_STMT_SCANSTATUS, ENABLE_UNKNOWN_SQL_FUNCTION, ENABLE_UPDATE_DELETE_LIMIT, HAS_CODEC_RESTRICTED, HAVE_ISNAN, MALLOC_SOFT_LIMIT=1024, MAX_ATTACHED=10, MAX_COLUMN=2000, MAX_COMPOUND_SELECT=500, MAX_DEFAULT_PAGE_SIZE=8192, MAX_EXPR_DEPTH=1000, MAX_FUNCTION_ARG=127, MAX_LENGTH=2147483645, MAX_LIKE_PATTERN_LENGTH=50000, MAX_MMAP_SIZE=1073741824, MAX_PAGE_COUNT=1073741823, MAX_PAGE_SIZE=65536, MAX_SQL_LENGTH=1000000000, MAX_TRIGGER_DEPTH=1000, MAX_VARIABLE_NUMBER=500000, MAX_VDBE_OP=250000000, MAX_WORKER_THREADS=8, MUTEX_UNFAIR, OMIT_AUTORESET, OMIT_LOAD_EXTENSION, STMTJRNL_SPILL=131072, SYSTEM_MALLOC, TEMP_STORE=1, THREADSAFE=2, USE_URI`.

The engine's durability, for the comparison: every section file is written to a temporary name, `fsync`ed and renamed; one directory `fsync`; `MANIFEST` the same way;
a second directory `fsync`; plain `fsync`, not `F_FULLFSYNC`. A publish writes a whole generation of new files and keeps the old one; a SQLite commit writes the pages
that changed. Both are one durable step per update, and the byte columns below mean different things for them (section 6 says how).

### 3.1 The passages, checked

Cells `fts5/build/<folder>`; the check is outside the timed part. "Read by" is `load_index` where the engine's documents and source sections together are under 96 MiB,
and `list_sources` plus `read_chunk` of every id above it. No check passed 2 GB. The two clocks are the comparator's own inside the timed child (p50).

| folder | files | passages (comparator) | passages (`searchd`) | equal | read by | check peak MB | check wall ms | Python cut ms p50 | SQLite ms p50 | cell |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1,000 files | 1,000 | 2,071 | 2,071 | yes | `load_index` | 36.5 | 169 | 79.4 | 30.6 | `fts5/build/f1000` (NOT WARM) |
| 10,000 files | 10,000 | 20,002 | 20,002 | yes | `load_index` | 161.9 | 1,042 | 558 | 394 | `fts5/build/f10000` |
| 10,000 files, heavy-tailed | 10,000 | 95,670 | 95,670 | yes | `list_sources+read_chunk` | 277.4 | 7,182 | 1,058 | 1,882 | `fts5/build/heavy` |
| 100,000 files | 100,000 | 200,100 | 200,100 | yes | `load_index` | 934.6 | 8,885 | 10,457 | 4,449 | `fts5/build/f100000` (NOT WARM) |
| judged-text (270 files) | 270 | 454 | 454 | yes | `load_index` | 25.9 | 97.0 | 47.8 | 4.03 | `fts5/build/judged-text` |
| judged-local (198 files) | 198 | 2,578 | 2,578 | yes | `load_index` | 85.3 | 346 | 56.5 | 40.6 | `fts5/build/judged-local` |


## 4. The cost of starting each process

`searchd --help` and `fts5_comparator.py start` each start, do nothing and exit (30 runs). The comparator's process is the Python interpreter and what a request imports.
Every one-process cell below is given with this cost and without it ("minus start").

| process | wall ms p50 (p95) | min | max | peak MB | runs | label | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `searchd --help` | 2.58 (2.77) | 2.39 | 3.51 | 1.8 | 30 | loaded | `start/process` |
| `fts5_comparator.py start` | 75.1 (81.8) | 73.1 | 82.0 | 21.9 | 30 | loaded | `fts5/start/process` |
| `fts5_comparator.py start --splitter` | 113 (119) | 107 | 120 | 25.4 | 30 | loaded | `fts5/start/splitter` |
| ratio, comparator over `searchd` | 29 | | | 12 | | | |
| ratio, comparator with the splitter imported, over `searchd` | 44 | | | 14 | | | |

**What the start cell does not hold.** The comparator's build, update and change-list processes import the repository's splitter (`search_platform.core`) when they first cut a file; `fts5_comparator.py start` does not. `start --splitter` imports it and does nothing:
112.6 ms (p50, 30 runs, taken in the rework) against 76.5 ms for `fts5/start/process` taken in the same command (75.1 ms in the first run, in the table above), so the import is 36.1 ms. "Minus start" in sections 5 and 6 takes out the start cell and not this import; the columns "splitter imported"
take out `fts5/start/splitter` instead. That cell was taken in another command than the cells it is taken from, so a difference of a few milliseconds between them is within the start cell's own spread (107 to 120 ms). Where the remainder after taking out `fts5/start/splitter` is of the order of that spread or smaller (the largest such remainder is 13.9 ms), the ratio in the "splitter imported" column of section 6 is printed "n/c" and the two figures stay.


## 5. Build, and what an index holds

**Python's share of the comparator's build.** Apart from SQLite's inserts, commit and checkpoint, the comparator's build is the repository's Python splitter walking, reading and cutting the files: the two clocks beside its whole are its own, inside the child (at 100,000 files 10,457 of 14,951 ms inside the child are the cut; at 1,000 files 79.4 of 112 ms), and "minus start" does not take out the import of the splitter (the last two columns do, section 4).

| folder | `searchd` p50 (p95) ms | comparator p50 (p95) ms | ratio | `searchd` minus start | comparator minus start | ratio without start | comparator: Python cut ms p50 | comparator: SQLite ms p50 | comparator minus start, splitter imported | ratio without start, splitter imported | n | label | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1,000 files | 53.4 (53.9) | 189 (192) | 3.5 | 50.8 | 114 | 2.2 | 79.4 | 30.6 | 76.1 | 1.5 | 5, 5 | loaded | `build/f1000` ; `fts5/build/f1000` (NOT WARM) ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files | 526 (531) | 1,043 (1,099) | 2.0 | 523 | 967 | 1.8 | 558 | 394 | 930 | 1.8 | 5, 5 | loaded | `build/f10000` ; `fts5/build/f10000` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files, heavy-tailed | 3,677 (3,785) | 3,026 (3,187) | 0.82 | 3,675 | 2,951 | 0.80 | 1,058 | 1,882 | 2,913 | 0.79 | 5, 5 | loaded | `build/heavy` ; `fts5/build/heavy` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 100,000 files | 9,391 (10,940) | 15,041 (15,317) | 1.6 | 9,389 | 14,966 | 1.6 | 10,457 | 4,449 | 14,928 | 1.6 | 5, 5 | loaded | `build/f100000` (NOT WARM) ; `fts5/build/f100000` (NOT WARM) ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-text (270 files) | 14.8 (16.1) | 128 (136) | 8.7 | 12.2 | 53.4 | 4.4 | 47.8 | 4.03 | 15.8 | 1.3 | 5, 5 | loaded | `build/judged-text` ; `fts5/build/judged-text` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-local (198 files) | 149 (152) | 175 (176) | 1.2 | 146 | 99.9 | 0.68 | 56.5 | 40.6 | 62.3 | 0.43 | 5, 5 | loaded | `build/judged-local` ; `fts5/build/judged-local` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |

The folders are generated, none committed. The index is one database file for the comparator and a directory of section files for the engine. Peak memory,
the index's bytes and the process's storage written:

| folder | `searchd` peak MB | comparator peak MB | ratio | `searchd` index bytes | comparator index bytes | ratio | `searchd` storage written MB | comparator storage written MB | ratio | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1,000 files | 20.8 | 30.9 | 1.5 | 1,802,165 | 1,974,272 | 1.1 | 1.8 | 4.1 | 2.3 | `build/f1000` ; `fts5/build/f1000` (NOT WARM) |
| 10,000 files | 188.6 | 43.6 | 0.23 | 17,838,917 | 19,845,120 | 1.1 | 17.9 | 57.0 | 3.2 | `build/f10000` ; `fts5/build/f10000` |
| 10,000 files, heavy-tailed | 1318.5 | 192.5 | 0.15 | 160,371,595 | 177,614,848 | 1.1 | 160.4 | 473.8 | 3.0 | `build/heavy` ; `fts5/build/heavy` |
| 100,000 files | 1423.3 | 95.7 | 0.067 | 166,922,903 | 176,881,664 | 1.1 | 166.9 | 878.3 | 5.3 | `build/f100000` (NOT WARM) ; `fts5/build/f100000` (NOT WARM) |
| judged-text (270 files) | 6.2 | 27.0 | 4.3 | 307,007 | 335,872 | 1.1 | 0.3 | 0.8 | 2.5 | `build/judged-text` ; `fts5/build/judged-text` |
| judged-local (198 files) | 75.3 | 48.2 | 0.64 | 6,541,967 | 7,413,760 | 1.1 | 6.6 | 15.0 | 2.3 | `build/judged-local` ; `fts5/build/judged-local` |

**How the peaks were read** (here and in the tables below). A one-process cell's peak is the child's `ru_maxrss`, which `wait4` returns for that child alone when it exits, as the p50 over the runs; a session cell's peak is the same call on the session process
at its exit; the slices use the process's physical footprint (`proc_pid_rusage`, section 9). The machine was swapping while they were taken (19,062 to 19,071 MB of its 20,480 MB used), and a resident set can be held down by compression and paging, so these peaks may be
lower than what a process asked for; how much is not shown. The one place a footprint was read beside a resident set outside the slices is the sample below: 99,238,248 bytes of footprint against 104,005,632 of resident set for the comparator's 100,000-file build.

The comparator's peak at 100,000 files was sampled before its first
build cell by `/usr/bin/time -l` around one build of that folder: 104,005,632 bytes maximum resident set, 99,238,248 bytes peak memory footprint, 14.86 s
(`commands.md`, command 5); it did not pass 2 GB, so the cell was run.

## 6. Updating

**One process per update** (the engine's `searchd index --update`, the comparator's `update --folder`: both walk the folder). **Python's share:** the comparator's time inside the child is Python's walk, read and cut for the most part in every row but `update/heavy/one-large`, where it is 41 % (the share column is its own clock: 95 % at 100,000 files with one file changed, 1,397 of 1,475 ms; SQLite's part is 3.5 ms), and "minus start" does not take out the import of the splitter (the last two columns do, section 4). Bytes: "written to the index directory" is the
bytes of the files an operation created or changed (the engine writes the files of a new generation and keeps the old generation; the comparator changes one database
file, whose whole size counts); the comparable figure is "storage written", the process's own counter, and the ratio of the "written to the index directory" columns is printed as n/c. `f1000` has no update cells (S7-T3 has none).

| folder | change | `searchd` p50 (p95) ms | comparator p50 (p95) ms | ratio | `searchd` minus start | comparator minus start | ratio without start | comparator: walk, read and cut, share of its time inside the child (p50) | comparator minus start, splitter imported | ratio without start, splitter imported | label | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 10,000 files | nothing changed | 207 (209) | 261 (270) | 1.3 | 205 | 186 | 0.91 | 95 % | 149 | 0.73 | loaded | `update/f10000/nothing` ; `fts5/update/f10000/nothing` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files | one changed file | 219 (224) | 254 (271) | 1.2 | 217 | 179 | 0.83 | 91 % | 141 | 0.65 | loaded | `update/f10000/one-small` ; `fts5/update/f10000/one-small` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files | 1 % changed | 232 (237) | 284 (319) | 1.2 | 230 | 209 | 0.91 | 81 % | 171 | 0.75 | loaded | `update/f10000/pct-change` ; `fts5/update/f10000/pct-change` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files | 1 % deleted | 214 (220) | 278 (289) | 1.3 | 211 | 202 | 0.96 | 83 % | 165 | 0.78 | loaded | `update/f10000/pct-delete` ; `fts5/update/f10000/pct-delete` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files | one renamed | 203 (244) | 258 (274) | 1.3 | 200 | 183 | 0.92 | 93 % | 146 | 0.73 | loaded | `update/f10000/one-rename` ; `fts5/update/f10000/one-rename` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files | 1 % renamed | 228 (233) | 298 (308) | 1.3 | 225 | 223 | 0.99 | 80 % | 185 | 0.82 | loaded | `update/f10000/pct-rename` ; `fts5/update/f10000/pct-rename` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files, heavy-tailed | nothing changed | 595 (640) | 314 (319) | 0.53 | 592 | 239 | 0.40 | 85 % | 201 | 0.34 | loaded | `update/heavy/nothing` ; `fts5/update/heavy/nothing` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files, heavy-tailed | one changed file | 546 (638) | 317 (322) | 0.58 | 544 | 242 | 0.44 | 84 % | 204 | 0.38 | loaded | `update/heavy/one-small` ; `fts5/update/heavy/one-small` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files, heavy-tailed | 1 % changed | 577 (604) | 432 (680) | 0.75 | 575 | 357 | 0.62 | 61 % | 320 | 0.56 | loaded | `update/heavy/pct-change` ; `fts5/update/heavy/pct-change` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files, heavy-tailed | 1 % deleted | 564 (624) | 402 (405) | 0.71 | 561 | 327 | 0.58 | 66 % | 289 | 0.52 | loaded | `update/heavy/pct-delete` ; `fts5/update/heavy/pct-delete` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files, heavy-tailed | one renamed | 557 (637) | 311 (315) | 0.56 | 554 | 236 | 0.43 | 84 % | 198 | 0.36 | loaded | `update/heavy/one-rename` ; `fts5/update/heavy/one-rename` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files, heavy-tailed | 1 % renamed | 585 (679) | 412 (417) | 0.70 | 583 | 337 | 0.58 | 62 % | 300 | 0.51 | loaded | `update/heavy/pct-rename` ; `fts5/update/heavy/pct-rename` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files, heavy-tailed | one large file changed (the largest readable file under the limit, one line appended) | 900 (977) | 685 (729) | 0.76 | 897 | 610 | 0.68 | 41 % | 572 | 0.64 | loaded | `update/heavy/one-large` ; `fts5/update/heavy/one-large` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 100,000 files | nothing changed | 5,842 (6,335) | 1,512 (1,606) | 0.26 | 5,839 | 1,437 | 0.25 | 95 % | 1,399 | 0.24 | loaded | `update/f100000/nothing` (NOT WARM) ; `fts5/update/f100000/nothing` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 100,000 files | one changed file | 2,146 (2,327) | 1,557 (1,734) | 0.73 | 2,144 | 1,482 | 0.69 | 95 % | 1,444 | 0.67 | loaded | `update/f100000/one-small` ; `fts5/update/f100000/one-small` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 100,000 files | 1 % changed | 2,204 (2,307) | 1,894 (1,962) | 0.86 | 2,201 | 1,819 | 0.83 | 77 % | 1,781 | 0.81 | loaded | `update/f100000/pct-change` ; `fts5/update/f100000/pct-change` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 100,000 files | 1 % deleted | 2,015 (3,431) | 1,776 (1,822) | 0.88 | 2,012 | 1,701 | 0.85 | 78 % | 1,664 | 0.83 | loaded | `update/f100000/pct-delete` ; `fts5/update/f100000/pct-delete` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 100,000 files | one renamed | 2,570 (3,073) | 1,494 (1,535) | 0.58 | 2,567 | 1,419 | 0.55 | 95 % | 1,381 | 0.54 | loaded | `update/f100000/one-rename` ; `fts5/update/f100000/one-rename` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 100,000 files | 1 % renamed | 2,174 (3,131) | 1,994 (2,247) | 0.92 | 2,172 | 1,919 | 0.88 | 75 % | 1,881 | 0.87 | loaded | `update/f100000/pct-rename` ; `fts5/update/f100000/pct-rename` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-text (270 files) | nothing changed | 9.40 (9.71) | 119 (132) | 13 | 6.82 | 44.4 | 6.5 | 95 % | 6.86 | n/c | loaded | `update/judged-text/nothing` ; `fts5/update/judged-text/nothing` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-text (270 files) | one changed file | 9.41 (9.55) | 116 (116) | 12 | 6.84 | 41.0 | 6.0 | 93 % | 3.39 | n/c | loaded | `update/judged-text/one-small` ; `fts5/update/judged-text/one-small` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-text (270 files) | 1 % changed | 9.44 (9.64) | 117 (124) | 12 | 6.87 | 42.2 | 6.1 | 93 % | 4.62 | n/c | loaded | `update/judged-text/pct-change` ; `fts5/update/judged-text/pct-change` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-text (270 files) | 1 % deleted | 9.44 (9.94) | 117 (120) | 12 | 6.86 | 42.1 | 6.1 | 93 % | 4.49 | n/c | loaded | `update/judged-text/pct-delete` ; `fts5/update/judged-text/pct-delete` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-text (270 files) | one renamed | 9.45 (9.64) | 116 (119) | 12 | 6.88 | 41.4 | 6.0 | 93 % | 3.87 | n/c | loaded | `update/judged-text/one-rename` ; `fts5/update/judged-text/one-rename` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-local (198 files) | nothing changed | 21.2 (21.3) | 117 (121) | 5.5 | 18.6 | 42.3 | 2.3 | 90 % | 4.70 | n/c | loaded | `update/judged-local/nothing` ; `fts5/update/judged-local/nothing` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-local (198 files) | one changed file | 21.5 (21.7) | 117 (121) | 5.5 | 18.9 | 42.0 | 2.2 | 90 % | 4.43 | n/c | loaded | `update/judged-local/one-small` ; `fts5/update/judged-local/one-small` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-local (198 files) | 1 % changed | 21.2 (26.3) | 118 (119) | 5.5 | 18.7 | 42.8 | 2.3 | 89 % | 5.20 | n/c | loaded | `update/judged-local/pct-change` ; `fts5/update/judged-local/pct-change` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-local (198 files) | 1 % deleted | 21.0 (21.7) | 116 (118) | 5.5 | 18.4 | 41.3 | 2.2 | 90 % | 3.76 | n/c | loaded | `update/judged-local/pct-delete` ; `fts5/update/judged-local/pct-delete` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-local (198 files) | one renamed | 21.3 (21.5) | 123 (132) | 5.8 | 18.7 | 47.9 | 2.6 | 89 % | 10.3 | n/c | loaded | `update/judged-local/one-rename` ; `fts5/update/judged-local/one-rename` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |

| folder | change | `searchd` bytes written to the index directory | comparator bytes written to the index directory | ratio | `searchd` storage written MB | comparator storage written MB | ratio | `searchd` peak MB | comparator peak MB | ratio | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 10,000 files | nothing changed | 17,838,917 | 0 | n/c | 17.9 | 0.0 | 0.0018 | 76.6 | 37.8 | 0.49 | `update/f10000/nothing` ; `fts5/update/f10000/nothing` |
| 10,000 files | one changed file | 17,838,990 | 19,845,120 | n/c | 17.9 | 0.3 | 0.015 | 77.0 | 38.1 | 0.50 | `update/f10000/one-small` ; `fts5/update/f10000/one-small` |
| 10,000 files | 1 % changed | 17,843,692 | 20,164,608 | n/c | 17.9 | 8.3 | 0.46 | 79.5 | 38.9 | 0.49 | `update/f10000/pct-change` ; `fts5/update/f10000/pct-change` |
| 10,000 files | 1 % deleted | 17,674,713 | 20,078,592 | n/c | 17.7 | 8.1 | 0.46 | 76.0 | 38.6 | 0.51 | `update/f10000/pct-delete` ; `fts5/update/f10000/pct-delete` |
| 10,000 files | one renamed | 17,838,933 | 19,845,120 | n/c | 17.9 | 0.3 | 0.015 | 77.0 | 38.4 | 0.50 | `update/f10000/one-rename` ; `fts5/update/f10000/one-rename` |
| 10,000 files | 1 % renamed | 17,840,517 | 20,320,256 | n/c | 17.9 | 8.5 | 0.47 | 79.5 | 40.3 | 0.51 | `update/f10000/pct-rename` ; `fts5/update/f10000/pct-rename` |
| 10,000 files, heavy-tailed | nothing changed | 160,371,595 | 0 | n/c | 160.4 | 0.0 | 0.00020 | 470.1 | 39.5 | 0.084 | `update/heavy/nothing` ; `fts5/update/heavy/nothing` |
| 10,000 files, heavy-tailed | one changed file | 160,371,662 | 177,614,848 | n/c | 160.4 | 0.5 | 0.0030 | 471.0 | 39.8 | 0.085 | `update/heavy/one-small` ; `fts5/update/heavy/one-small` |
| 10,000 files, heavy-tailed | 1 % changed | 160,376,119 | 177,729,536 | n/c | 160.4 | 18.8 | 0.12 | 478.7 | 44.6 | 0.093 | `update/heavy/pct-change` ; `fts5/update/heavy/pct-change` |
| 10,000 files, heavy-tailed | 1 % deleted | 159,477,989 | 177,614,848 | n/c | 159.5 | 15.0 | 0.094 | 468.6 | 42.4 | 0.090 | `update/heavy/pct-delete` ; `fts5/update/heavy/pct-delete` |
| 10,000 files, heavy-tailed | one renamed | 160,371,611 | 177,614,848 | n/c | 160.4 | 0.5 | 0.0034 | 471.0 | 40.1 | 0.085 | `update/heavy/one-rename` ; `fts5/update/heavy/one-rename` |
| 10,000 files, heavy-tailed | 1 % renamed | 160,373,195 | 178,331,648 | n/c | 160.4 | 19.2 | 0.12 | 478.7 | 46.0 | 0.096 | `update/heavy/pct-rename` ; `fts5/update/heavy/pct-rename` |
| 10,000 files, heavy-tailed | one large file changed | 160,371,666 | 188,039,168 | n/c | 160.4 | 82.0 | 0.51 | 550.4 | 111.8 | 0.20 | `update/heavy/one-large` ; `fts5/update/heavy/one-large` |
| 100,000 files | nothing changed | 166,922,903 | 0 | n/c | 166.9 | 0.0 | 0.00020 | 686.6 | 134.3 | 0.20 | `update/f100000/nothing` (NOT WARM) ; `fts5/update/f100000/nothing` |
| 100,000 files | one changed file | 166,922,971 | 176,881,664 | n/c | 166.9 | 0.3 | 0.0018 | 701.2 | 134.5 | 0.19 | `update/f100000/one-small` ; `fts5/update/f100000/one-small` |
| 100,000 files | 1 % changed | 166,971,771 | 178,257,920 | n/c | 167.0 | 82.7 | 0.50 | 722.2 | 159.7 | 0.22 | `update/f100000/pct-change` ; `fts5/update/f100000/pct-change` |
| 100,000 files | 1 % deleted | 165,353,723 | 177,979,392 | n/c | 165.4 | 81.1 | 0.49 | 694.2 | 133.7 | 0.19 | `update/f100000/pct-delete` ; `fts5/update/f100000/pct-delete` |
| 100,000 files | one renamed | 166,922,919 | 176,881,664 | n/c | 166.9 | 0.3 | 0.0018 | 690.9 | 134.4 | 0.19 | `update/f100000/one-rename` ; `fts5/update/f100000/one-rename` |
| 100,000 files | 1 % renamed | 166,938,903 | 179,494,912 | n/c | 167.0 | 88.7 | 0.53 | 722.0 | 141.6 | 0.20 | `update/f100000/pct-rename` ; `fts5/update/f100000/pct-rename` |
| judged-text (270 files) | nothing changed | 307,007 | 0 | n/c | 0.3 | 0.0 | 0.10 | 4.5 | 26.2 | 5.9 | `update/judged-text/nothing` ; `fts5/update/judged-text/nothing` |
| judged-text (270 files) | one changed file | 307,052 | 339,968 | n/c | 0.3 | 0.2 | 0.55 | 4.7 | 26.4 | 5.7 | `update/judged-text/one-small` ; `fts5/update/judged-text/one-small` |
| judged-text (270 files) | 1 % changed | 307,128 | 339,968 | n/c | 0.3 | 0.3 | 0.81 | 4.7 | 26.4 | 5.6 | `update/judged-text/pct-change` ; `fts5/update/judged-text/pct-change` |
| judged-text (270 files) | 1 % deleted | 306,247 | 339,968 | n/c | 0.3 | 0.2 | 0.75 | 4.5 | 26.3 | 5.9 | `update/judged-text/pct-delete` ; `fts5/update/judged-text/pct-delete` |
| judged-text (270 files) | one renamed | 307,023 | 339,968 | n/c | 0.3 | 0.2 | 0.55 | 4.7 | 26.4 | 5.7 | `update/judged-text/one-rename` ; `fts5/update/judged-text/one-rename` |
| judged-local (198 files) | nothing changed | 6,541,967 | 0 | n/c | 6.6 | 0.0 | 0.0050 | 20.6 | 31.3 | 1.5 | `update/judged-local/nothing` ; `fts5/update/judged-local/nothing` |
| judged-local (198 files) | one changed file | 6,542,004 | 7,413,760 | n/c | 6.6 | 0.2 | 0.028 | 20.8 | 31.5 | 1.5 | `update/judged-local/one-small` ; `fts5/update/judged-local/one-small` |
| judged-local (198 files) | 1 % changed | 6,542,041 | 7,413,760 | n/c | 6.6 | 0.2 | 0.035 | 20.8 | 31.4 | 1.5 | `update/judged-local/pct-change` ; `fts5/update/judged-local/pct-change` |
| judged-local (198 files) | 1 % deleted | 6,541,225 | 7,413,760 | n/c | 6.6 | 0.2 | 0.032 | 20.5 | 31.4 | 1.5 | `update/judged-local/pct-delete` ; `fts5/update/judged-local/pct-delete` |
| judged-local (198 files) | one renamed | 6,541,983 | 7,413,760 | n/c | 6.6 | 0.2 | 0.028 | 20.8 | 31.4 | 1.5 | `update/judged-local/one-rename` ; `fts5/update/judged-local/one-rename` |

**The change list handed to a new process** (`searchd apply --changes FILE`; the comparator's `update --changes FILE`; the same request file, one changed file, 1 % changed, 1 % deleted). "Minus start" does not take out the import of the splitter, which a change list that adds or changes a file triggers (37.8 of 41.2 ms inside the child at the judged-text one-file change, SQLite 1.2 ms; the last two columns take out `fts5/start/splitter`); a list of removals only does not import it, and its splitter columns are "-".

| folder | change | `searchd` p50 (p95) ms | comparator p50 (p95) ms | ratio | `searchd` minus start | comparator minus start | ratio without start | comparator minus start, splitter imported | ratio without start, splitter imported | label | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 10,000 files | one changed file | 57.5 (60.1) | 116 (125) | 2.0 | 54.9 | 41.2 | 0.75 | 3.60 | n/c | loaded | `apply/f10000/one-small` ; `fts5/apply/f10000/one-small` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files | 1 % changed | 61.9 (73.3) | 144 (158) | 2.3 | 59.3 | 69.2 | 1.2 | 31.6 | 0.53 | loaded | `apply/f10000/pct-change` ; `fts5/apply/f10000/pct-change` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files | 1 % deleted | 54.0 (57.1) | 105 (110) | 1.9 | 51.4 | 29.5 | 0.57 | - | - | loaded | `apply/f10000/pct-delete` ; `fts5/apply/f10000/pct-delete` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files, heavy-tailed | one changed file | 348 (438) | 143 (144) | 0.41 | 346 | 68.1 | 0.20 | 30.5 | 0.088 | loaded | `apply/heavy/one-small` ; `fts5/apply/heavy/one-small` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files, heavy-tailed | 1 % changed | 350 (361) | 234 (235) | 0.67 | 347 | 159 | 0.46 | 121 | 0.35 | loaded | `apply/heavy/pct-change` ; `fts5/apply/heavy/pct-change` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 10,000 files, heavy-tailed | 1 % deleted | 321 (323) | 178 (183) | 0.56 | 318 | 103 | 0.32 | - | - | loaded | `apply/heavy/pct-delete` ; `fts5/apply/heavy/pct-delete` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 100,000 files | one changed file | 647 (757) | 142 (187) | 0.22 | 645 | 67.3 | 0.10 | 29.8 | 0.046 | loaded | `apply/f100000/one-small` ; `fts5/apply/f100000/one-small` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 100,000 files | 1 % changed | 555 (653) | 565 (996) | 1.0 | 553 | 490 | 0.89 | 452 | 0.82 | loaded | `apply/f100000/pct-change` ; `fts5/apply/f100000/pct-change` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| 100,000 files | 1 % deleted | 545 (755) | 451 (465) | 0.83 | 542 | 375 | 0.69 | - | - | loaded | `apply/f100000/pct-delete` ; `fts5/apply/f100000/pct-delete` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-text (270 files) | one changed file | 5.32 (5.76) | 127 (194) | 24 | 2.74 | 51.5 | 19 | 13.9 | n/c | loaded | `apply/judged-text/one-small` ; `fts5/apply/judged-text/one-small` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-text (270 files) | 1 % changed | 5.36 (5.59) | 125 (140) | 23 | 2.78 | 50.2 | 18 | 12.6 | n/c | loaded | `apply/judged-text/pct-change` ; `fts5/apply/judged-text/pct-change` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-text (270 files) | 1 % deleted | 5.65 (5.66) | 84.8 (86.8) | 15 | 3.07 | 9.76 | 3.2 | - | - | loaded | `apply/judged-text/pct-delete` ; `fts5/apply/judged-text/pct-delete` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-local (198 files) | one changed file | 16.8 (16.9) | 121 (125) | 7.2 | 14.2 | 45.9 | 3.2 | 8.32 | n/c | loaded | `apply/judged-local/one-small` ; `fts5/apply/judged-local/one-small` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-local (198 files) | 1 % changed | 16.8 (17.1) | 119 (125) | 7.1 | 14.2 | 44.2 | 3.1 | 6.65 | n/c | loaded | `apply/judged-local/pct-change` ; `fts5/apply/judged-local/pct-change` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |
| judged-local (198 files) | 1 % deleted | 16.8 (18.6) | 82.8 (85.7) | 4.9 | 14.2 | 7.71 | 0.54 | - | - | loaded | `apply/judged-local/pct-delete` ; `fts5/apply/judged-local/pct-delete` ; `start/process` ; `fts5/start/process` ; `fts5/start/splitter` |

| folder | change | `searchd` bytes written to the index directory | comparator bytes written to the index directory | ratio | `searchd` storage written MB | comparator storage written MB | ratio | `searchd` peak MB | comparator peak MB | ratio | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 10,000 files | one changed file | 17,838,907 | 19,845,120 | n/c | 17.9 | 0.3 | 0.015 | 63.7 | 35.0 | 0.55 | `apply/f10000/one-small` ; `fts5/apply/f10000/one-small` |
| 10,000 files | 1 % changed | 17,843,015 | 20,164,608 | n/c | 17.9 | 8.3 | 0.46 | 66.5 | 35.5 | 0.53 | `apply/f10000/pct-change` ; `fts5/apply/f10000/pct-change` |
| 10,000 files | 1 % deleted | 17,674,636 | 20,078,592 | n/c | 17.7 | 8.1 | 0.46 | 62.9 | 31.6 | 0.50 | `apply/f10000/pct-delete` ; `fts5/apply/f10000/pct-delete` |
| 10,000 files, heavy-tailed | one changed file | 160,371,579 | 177,614,848 | n/c | 160.4 | 0.5 | 0.0030 | 375.7 | 35.1 | 0.093 | `apply/heavy/one-small` ; `fts5/apply/heavy/one-small` |
| 10,000 files, heavy-tailed | 1 % changed | 160,375,442 | 177,729,536 | n/c | 160.4 | 18.8 | 0.12 | 384.6 | 37.4 | 0.097 | `apply/heavy/pct-change` ; `fts5/apply/heavy/pct-change` |
| 10,000 files, heavy-tailed | 1 % deleted | 159,477,912 | 177,614,848 | n/c | 159.5 | 15.0 | 0.094 | 373.9 | 31.9 | 0.085 | `apply/heavy/pct-delete` ; `fts5/apply/heavy/pct-delete` |
| 100,000 files | one changed file | 166,922,888 | 176,881,664 | n/c | 166.9 | 0.3 | 0.0018 | 575.3 | 35.0 | 0.061 | `apply/f100000/one-small` ; `fts5/apply/f100000/one-small` |
| 100,000 files | 1 % changed | 166,965,694 | 178,257,920 | n/c | 167.0 | 82.7 | 0.50 | 598.7 | 60.3 | 0.10 | `apply/f100000/pct-change` ; `fts5/apply/f100000/pct-change` |
| 100,000 files | 1 % deleted | 165,353,646 | 177,979,392 | n/c | 165.4 | 81.1 | 0.49 | 570.3 | 52.2 | 0.092 | `apply/f100000/pct-delete` ; `fts5/apply/f100000/pct-delete` |
| judged-text (270 files) | one changed file | 306,969 | 339,968 | n/c | 0.3 | 0.2 | 0.55 | 4.5 | 26.3 | 5.9 | `apply/judged-text/one-small` ; `fts5/apply/judged-text/one-small` |
| judged-text (270 files) | 1 % changed | 307,033 | 339,968 | n/c | 0.3 | 0.3 | 0.81 | 4.5 | 26.3 | 5.9 | `apply/judged-text/pct-change` ; `fts5/apply/judged-text/pct-change` |
| judged-text (270 files) | 1 % deleted | 306,170 | 339,968 | n/c | 0.3 | 0.2 | 0.75 | 4.2 | 22.6 | 5.4 | `apply/judged-text/pct-delete` ; `fts5/apply/judged-text/pct-delete` |
| judged-local (198 files) | one changed file | 6,541,921 | 7,413,760 | n/c | 6.6 | 0.2 | 0.028 | 17.4 | 31.3 | 1.8 | `apply/judged-local/one-small` ; `fts5/apply/judged-local/one-small` |
| judged-local (198 files) | 1 % changed | 6,541,952 | 7,413,760 | n/c | 6.6 | 0.2 | 0.035 | 17.5 | 31.3 | 1.8 | `apply/judged-local/pct-change` ; `fts5/apply/judged-local/pct-change` |
| judged-local (198 files) | 1 % deleted | 6,541,148 | 7,413,760 | n/c | 6.6 | 0.2 | 0.032 | 17.2 | 27.7 | 1.6 | `apply/judged-local/pct-delete` ; `fts5/apply/judged-local/pct-delete` |

**The change list handed to a held-open session** (`apply_changes` to `searchd serve --allow-write`; the comparator's `serve --allow-write`). The comparator's cell sends
one unmeasured search first and then times the change; S7-T3's cell for the engine sends the change as the session's first request (its time carries what the first
request carries). For the comparison the engine's cell was taken the same way as the comparator's: a session that is open and has answered one request, then the change, timed
(`applyserve-open/*`, new for this task; S7-T3's `applyserve/*` and its commands are unchanged and are shown as they were). The ratio is over the same-shape cell. Peak MB is the
session process's peak resident set at its exit. The comparator's min to max column is printed because its figure at this scale moves between runs: on the judged-local folder its p50s are 1.14, 1.28 and 1.45 ms here, and a validator's rerun on the same machine (loaded too) measured 2.81, 2.81 and 2.62 ms ([the task file](tasks/S7-T4.md), "Validation", V5; factors 2.5, 2.2 and 1.8); the engine's after one search at that folder are 15.8, 15.7 and 15.5 ms. Bytes written to the index directory are not given as a ratio (n/c, section 13).

| folder | change | `searchd`, first request is the change, p50 (p95) ms | `searchd`, after one search, p50 (p95) ms | comparator, after one search, p50 (p95) ms | comparator, after one search, min to max ms | ratio (comparator over `searchd` after one search) | `searchd` bytes written to the index directory (after one search) | comparator bytes written to the index directory | `searchd` session peak MB (after one search) | comparator session peak MB | label | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 10,000 files | one changed file | 78.9 (84.9) | 65.0 (72.3) | 1.52 (1.57) | 1.19 to 1.57 | 0.023 | 17,838,907 | 19,845,120 | 105.2 | 26.2 | loaded | `applyserve/f10000/one-small` ; `applyserve-open/f10000/one-small` ; `fts5/applyserve/f10000/one-small` |
| 10,000 files | 1 % changed | 83.2 (87.2) | 68.6 (70.2) | 24.2 (25.2) | 23.8 to 25.2 | 0.35 | 17,843,015 | 20,164,608 | 108.4 | 30.0 | loaded | `applyserve/f10000/pct-change` ; `applyserve-open/f10000/pct-change` ; `fts5/applyserve/f10000/pct-change` |
| 10,000 files | 1 % deleted | 77.1 (80.8) | 61.0 (66.3) | 22.5 (23.0) | 22.1 to 23.0 | 0.37 | 17,674,636 | 20,078,592 | 104.5 | 29.5 | loaded | `applyserve/f10000/pct-delete` ; `applyserve-open/f10000/pct-delete` ; `fts5/applyserve/f10000/pct-delete` |
| 10,000 files, heavy-tailed | one changed file | 437 (485) | 510 (552) | 4.21 (4.75) | 3.36 to 4.75 | 0.0083 | 160,371,579 | 177,614,848 | 648.7 | 26.4 | loaded | `applyserve/heavy/one-small` ; `applyserve-open/heavy/one-small` ; `fts5/applyserve/heavy/one-small` |
| 10,000 files, heavy-tailed | 1 % changed | 489 (668) | 433 (530) | 100 (110) | 96.2 to 110 | 0.23 | 160,375,442 | 177,729,536 | 659.5 | 37.0 | loaded | `applyserve/heavy/pct-change` ; `applyserve-open/heavy/pct-change` ; `fts5/applyserve/heavy/pct-change` |
| 10,000 files, heavy-tailed | 1 % deleted | 465 (519) | 409 (459) | 72.8 (75.5) | 71.0 to 75.5 | 0.18 | 159,477,912 | 177,614,848 | 647.1 | 33.9 | loaded | `applyserve/heavy/pct-delete` ; `applyserve-open/heavy/pct-delete` ; `fts5/applyserve/heavy/pct-delete` |
| 100,000 files | one changed file | 737 (825) | 565 (665) | 2.35 (4.09) | 2.17 to 4.09 | 0.0042 | 166,922,888 | 176,881,664 | 916.8 | 26.3 | loaded | `applyserve/f100000/one-small` ; `applyserve-open/f100000/one-small` ; `fts5/applyserve/f100000/one-small` |
| 100,000 files | 1 % changed | 744 (948) | 708 (1,071) | 352 (383) | 345 to 383 | 0.50 | 166,965,694 | 178,257,920 | 945.7 | 61.5 | loaded | `applyserve/f100000/pct-change` ; `applyserve-open/f100000/pct-change` ; `fts5/applyserve/f100000/pct-change` |
| 100,000 files | 1 % deleted | 752 (1,188) | 612 (657) | 311 (322) | 305 to 322 | 0.51 | 165,353,646 | 177,979,392 | 912.6 | 56.0 | loaded | `applyserve/f100000/pct-delete` ; `applyserve-open/f100000/pct-delete` ; `fts5/applyserve/f100000/pct-delete` |
| judged-text (270 files) | one changed file | 3.94 (4.16) | 2.86 (2.91) | 1.04 (1.13) | 0.797 to 1.13 | 0.36 | 306,969 | 339,968 | 5.5 | 26.1 | loaded | `applyserve/judged-text/one-small` ; `applyserve-open/judged-text/one-small` ; `fts5/applyserve/judged-text/one-small` |
| judged-text (270 files) | 1 % changed | 3.95 (4.04) | 2.88 (2.97) | 1.10 (1.24) | 0.744 to 1.24 | 0.38 | 307,033 | 339,968 | 5.5 | 26.2 | loaded | `applyserve/judged-text/pct-change` ; `applyserve-open/judged-text/pct-change` ; `fts5/applyserve/judged-text/pct-change` |
| judged-text (270 files) | 1 % deleted | 3.96 (6.47) | 2.84 (2.90) | 1.21 (2.59) | 1.01 to 2.59 | 0.43 | 306,170 | 339,968 | 5.3 | 26.2 | loaded | `applyserve/judged-text/pct-delete` ; `applyserve-open/judged-text/pct-delete` ; `fts5/applyserve/judged-text/pct-delete` |
| judged-local (198 files) | one changed file | 18.3 (21.1) | 15.8 (17.3) | 1.14 (3.25) | 1.07 to 3.25 | 0.072 | 6,541,921 | 7,413,760 | 29.1 | 26.1 | loaded | `applyserve/judged-local/one-small` ; `applyserve-open/judged-local/one-small` ; `fts5/applyserve/judged-local/one-small` |
| judged-local (198 files) | 1 % changed | 18.4 (18.5) | 15.7 (18.0) | 1.28 (1.36) | 1.06 to 1.36 | 0.082 | 6,541,952 | 7,413,760 | 29.1 | 26.2 | loaded | `applyserve/judged-local/pct-change` ; `applyserve-open/judged-local/pct-change` ; `fts5/applyserve/judged-local/pct-change` |
| judged-local (198 files) | 1 % deleted | 18.2 (18.4) | 15.5 (15.6) | 1.45 (3.20) | 1.19 to 3.20 | 0.094 | 6,541,148 | 7,413,760 | 29.0 | 26.2 | loaded | `applyserve/judged-local/pct-delete` ; `applyserve-open/judged-local/pct-delete` ; `fts5/applyserve/judged-local/pct-delete` |


## 7. A request in a new process

A new process per request, against an index that exists (`searchd query INDEX TEXT`; `fts5_comparator.py query INDEX TEXT`). The cell's wall time holds the process's start;
"minus start" is the cell less its engine's start cell (a negative figure means the start cell's p50 was above the cell's p50, and the ratio is not given). `n` is the number of requests.

| folder | requests | `searchd` p50 (p95) ms | comparator p50 (p95) ms | ratio | `searchd` minus start | comparator minus start | ratio without start | `searchd` peak MB | comparator peak MB | label | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1,000 files | word in 1 file (n 20) | 5.08 (5.26) | 77.5 (79.6) | 15 | 2.51 | 2.47 | 0.98 | 7.3 | 22.3 | loaded | `answer/f1000/query/in-1-file` ; `fts5/answer/f1000/query/in-1-file` ; `start/process` ; `fts5/start/process` |
| 1,000 files | word in 2 files to 0.5 % (n 20) | 5.08 (5.20) | 75.7 (80.1) | 15 | 2.50 | 0.606 | 0.24 | 7.3 | 22.4 | loaded | `answer/f1000/query/in-2-to-0.5pct` ; `fts5/answer/f1000/query/in-2-to-0.5pct` ; `start/process` ; `fts5/start/process` |
| 1,000 files | word in 0.5 % to 10 % (n 20) | 5.03 (5.16) | 75.5 (79.5) | 15 | 2.46 | 0.483 | 0.20 | 7.3 | 22.4 | loaded | `answer/f1000/query/in-0.5-to-10pct` ; `fts5/answer/f1000/query/in-0.5-to-10pct` ; `start/process` ; `fts5/start/process` |
| 1,000 files | word in over 10 % (n 20) | 5.13 (5.24) | 78.4 (80.8) | 15 | 2.55 | 3.32 | 1.3 | 7.4 | 22.6 | loaded | `answer/f1000/query/in-over-10pct` ; `fts5/answer/f1000/query/in-over-10pct` ; `start/process` ; `fts5/start/process` |
| 1,000 files | word in no file (n 20) | 5.07 (5.17) | 78.2 (80.2) | 15 | 2.49 | 3.16 | 1.3 | 7.4 | 22.3 | loaded | `answer/f1000/query/in-no-file` ; `fts5/answer/f1000/query/in-no-file` ; `start/process` ; `fts5/start/process` |
| 1,000 files | two-word phrase (n 21) | 5.17 (5.45) | 75.8 (80.0) | 15 | 2.59 | 0.768 | 0.30 | 7.3 | 22.5 | loaded | `answer/f1000/query/phrase` ; `fts5/answer/f1000/query/phrase` ; `start/process` ; `fts5/start/process` |
| 1,000 files | two words never together (n 21) | 5.09 (5.20) | 75.9 (80.3) | 15 | 2.51 | 0.829 | 0.33 | 7.3 | 22.3 | loaded | `answer/f1000/query/never-together` ; `fts5/answer/f1000/query/never-together` ; `start/process` ; `fts5/start/process` |
| 10,000 files | word in 1 file (n 20) | 26.6 (28.3) | 76.3 (80.4) | 2.9 | 24.0 | 1.20 | 0.050 | 47.8 | 22.4 | loaded | `answer/f10000/query/in-1-file` ; `fts5/answer/f10000/query/in-1-file` ; `start/process` ; `fts5/start/process` |
| 10,000 files | word in 2 files to 0.5 % (n 20) | 26.9 (28.6) | 76.3 (79.6) | 2.8 | 24.3 | 1.29 | 0.053 | 47.8 | 22.4 | loaded | `answer/f10000/query/in-2-to-0.5pct` ; `fts5/answer/f10000/query/in-2-to-0.5pct` ; `start/process` ; `fts5/start/process` |
| 10,000 files | word in 0.5 % to 10 % (n 20) | 26.7 (27.1) | 79.2 (89.0) | 3.0 | 24.1 | 4.15 | 0.17 | 47.8 | 22.9 | loaded | `answer/f10000/query/in-0.5-to-10pct` ; `fts5/answer/f10000/query/in-0.5-to-10pct` ; `start/process` ; `fts5/start/process` |
| 10,000 files | word in over 10 % (n 20) | 27.4 (28.1) | 85.1 (91.7) | 3.1 | 24.8 | 10.1 | 0.41 | 48.1 | 23.0 | loaded | `answer/f10000/query/in-over-10pct` ; `fts5/answer/f10000/query/in-over-10pct` ; `start/process` ; `fts5/start/process` |
| 10,000 files | word in no file (n 20) | 26.5 (27.7) | 77.0 (84.3) | 2.9 | 23.9 | 1.90 | 0.079 | 47.8 | 22.3 | loaded | `answer/f10000/query/in-no-file` ; `fts5/answer/f10000/query/in-no-file` ; `start/process` ; `fts5/start/process` |
| 10,000 files | two-word phrase (n 21) | 26.4 (27.2) | 79.6 (86.7) | 3.0 | 23.8 | 4.51 | 0.19 | 47.8 | 22.6 | loaded | `answer/f10000/query/phrase` ; `fts5/answer/f10000/query/phrase` ; `start/process` ; `fts5/start/process` |
| 10,000 files | two words never together (n 21) | 26.2 (27.3) | 77.0 (79.5) | 2.9 | 23.6 | 1.97 | 0.084 | 47.8 | 22.4 | loaded | `answer/f10000/query/never-together` ; `fts5/answer/f10000/query/never-together` ; `start/process` ; `fts5/start/process` |
| 10,000 files, heavy-tailed | word in 1 file (n 20) | 136 (139) | 78.7 (81.3) | 0.58 | 133 | 3.65 | 0.027 | 279.1 | 22.4 | loaded | `answer/heavy/query/in-1-file` ; `fts5/answer/heavy/query/in-1-file` ; `start/process` ; `fts5/start/process` |
| 10,000 files, heavy-tailed | word in 2 files to 0.5 % (n 20) | 140 (182) | 79.3 (85.3) | 0.57 | 137 | 4.25 | 0.031 | 279.0 | 22.5 | loaded | `answer/heavy/query/in-2-to-0.5pct` ; `fts5/answer/heavy/query/in-2-to-0.5pct` ; `start/process` ; `fts5/start/process` |
| 10,000 files, heavy-tailed | word in 0.5 % to 10 % (n 20) | 141 (145) | 79.9 (85.1) | 0.57 | 138 | 4.82 | 0.035 | 279.0 | 23.4 | loaded | `answer/heavy/query/in-0.5-to-10pct` ; `fts5/answer/heavy/query/in-0.5-to-10pct` ; `start/process` ; `fts5/start/process` |
| 10,000 files, heavy-tailed | word in over 10 % (n 20) | 130 (142) | 84.3 (89.8) | 0.65 | 128 | 9.23 | 0.072 | 279.0 | 24.0 | loaded | `answer/heavy/query/in-over-10pct` ; `fts5/answer/heavy/query/in-over-10pct` ; `start/process` ; `fts5/start/process` |
| 10,000 files, heavy-tailed | word in no file (n 20) | 131 (143) | 78.4 (80.3) | 0.60 | 128 | 3.32 | 0.026 | 279.0 | 22.3 | loaded | `answer/heavy/query/in-no-file` ; `fts5/answer/heavy/query/in-no-file` ; `start/process` ; `fts5/start/process` |
| 10,000 files, heavy-tailed | two-word phrase (n 21) | 135 (140) | 96.3 (126) | 0.71 | 132 | 21.2 | 0.16 | 280.0 | 24.7 | loaded | `answer/heavy/query/phrase` ; `fts5/answer/heavy/query/phrase` ; `start/process` ; `fts5/start/process` |
| 10,000 files, heavy-tailed | two words never together (n 21) | 135 (139) | 78.6 (80.4) | 0.58 | 133 | 3.57 | 0.027 | 279.0 | 22.5 | loaded | `answer/heavy/query/never-together` ; `fts5/answer/heavy/query/never-together` ; `start/process` ; `fts5/start/process` |
| 100,000 files | word in 1 file (n 20) | 217 (240) | 76.6 (81.7) | 0.35 | 215 | 1.50 | 0.0070 | 374.0 | 22.5 | loaded | `answer/f100000/query/in-1-file` ; `fts5/answer/f100000/query/in-1-file` ; `start/process` ; `fts5/start/process` |
| 100,000 files | word in 2 files to 0.5 % (n 20) | 199 (207) | 79.9 (84.8) | 0.40 | 197 | 4.86 | 0.025 | 374.0 | 22.6 | loaded | `answer/f100000/query/in-2-to-0.5pct` ; `fts5/answer/f100000/query/in-2-to-0.5pct` ; `start/process` ; `fts5/start/process` |
| 100,000 files | word in 0.5 % to 10 % (n 20) | 199 (208) | 95.2 (110) | 0.48 | 196 | 20.2 | 0.10 | 374.4 | 26.0 | loaded | `answer/f100000/query/in-0.5-to-10pct` ; `fts5/answer/f100000/query/in-0.5-to-10pct` ; `start/process` ; `fts5/start/process` |
| 100,000 files | word in over 10 % (n 20) | 208 (212) | 167 (205) | 0.80 | 206 | 91.7 | 0.45 | 377.3 | 26.5 | loaded | `answer/f100000/query/in-over-10pct` ; `fts5/answer/f100000/query/in-over-10pct` ; `start/process` ; `fts5/start/process` |
| 100,000 files | word in no file (n 20) | 199 (203) | 82.3 (85.6) | 0.41 | 196 | 7.27 | 0.037 | 374.0 | 22.4 | loaded | `answer/f100000/query/in-no-file` ; `fts5/answer/f100000/query/in-no-file` ; `start/process` ; `fts5/start/process` |
| 100,000 files | two-word phrase (n 21) | 212 (219) | 184 (208) | 0.87 | 209 | 109 | 0.52 | 377.3 | 26.7 | loaded | `answer/f100000/query/phrase` ; `fts5/answer/f100000/query/phrase` ; `start/process` ; `fts5/start/process` |
| 100,000 files | two words never together (n 21) | 199 (211) | 76.7 (82.7) | 0.39 | 196 | 1.69 | 0.0086 | 374.0 | 22.5 | loaded | `answer/f100000/query/never-together` ; `fts5/answer/f100000/query/never-together` ; `start/process` ; `fts5/start/process` |
| judged-text (270 files) | the 181 judged questions (n 181) | 2.56 (3.47) | 76.4 (81.0) | 30 | -0.0140 | 1.30 | n/a | 3.4 | 22.4 | loaded | `answer/judged-text/query/judged` ; `fts5/answer/judged-text/query/judged` ; `start/process` ; `fts5/start/process` |
| judged-local (198 files) | the 51 `search` cases (n 51) | 8.99 (9.34) | 80.7 (87.3) | 9.0 | 6.42 | 5.60 | 0.87 | 14.5 | 22.5 | loaded | `answer/judged-local/query/search` ; `fts5/answer/judged-local/query/search` ; `start/process` ; `fts5/start/process` |


## 8. A request in a held-open session

One `searchd serve` and one comparator `serve` per cell, requests timed at the client from the write of the request line to the end of the response line (the client's pipe and read loop included;
the comparator's Python work inside its session, reading the request, building the answer and writing JSON, is on its side of the table), after one unmeasured request. Microseconds. Session peak
is the resident set at the process's exit. `n` is requests (engine, comparator).

| folder | requests | `searchd` p50 (p95) us | comparator p50 (p95) us | ratio | `searchd` response bytes p50 | comparator response bytes p50 | `searchd` session peak MB | comparator session peak MB | ratio | label | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1,000 files | word in 1 file (n 200, 200) | 19.2 (21.2) | 34.4 (38.5) | 1.8 | 1,325 | 709 | 7.2 | 22.7 | 3.2 | loaded | `answer/f1000/serve-search_knowledge/in-1-file` ; `fts5/answer/f1000/serve-search_knowledge/in-1-file` |
| 1,000 files | word in 2 files to 0.5 % (n 200, 200) | 21.8 (24.1) | 44.7 (53.9) | 2.1 | 3,754 | 2,689 | 7.2 | 22.6 | 3.1 | loaded | `answer/f1000/serve-search_knowledge/in-2-to-0.5pct` ; `fts5/answer/f1000/serve-search_knowledge/in-2-to-0.5pct` |
| 1,000 files | word in 0.5 % to 10 % (n 200, 200) | 22.2 (25.5) | 52.0 (65.8) | 2.3 | 4,829 | 3,461 | 7.3 | 22.8 | 3.1 | loaded | `answer/f1000/serve-search_knowledge/in-0.5-to-10pct` ; `fts5/answer/f1000/serve-search_knowledge/in-0.5-to-10pct` |
| 1,000 files | word in over 10 % (n 200, 200) | 46.6 (51.8) | 623 (681) | 13 | 7,129 | 5,173 | 7.3 | 23.2 | 3.2 | loaded | `answer/f1000/serve-search_knowledge/in-over-10pct` ; `fts5/answer/f1000/serve-search_knowledge/in-over-10pct` |
| 1,000 files | word in no file (n 200, 200) | 17.5 (18.9) | 27.6 (36.1) | 1.6 | 687 | 119 | 7.2 | 22.4 | 3.1 | loaded | `answer/f1000/serve-search_knowledge/in-no-file` ; `fts5/answer/f1000/serve-search_knowledge/in-no-file` |
| 1,000 files | two-word phrase (n 201, 201) | 27.9 (58.0) | 90.8 (500) | 3.3 | 7,693 | 5,751 | 7.2 | 23.0 | 3.2 | loaded | `answer/f1000/serve-search_knowledge/phrase` ; `fts5/answer/f1000/serve-search_knowledge/phrase` |
| 1,000 files | two words never together (n 201, 201) | 20.9 (22.5) | 40.6 (45.0) | 1.9 | 2,240 | 1,486 | 7.2 | 22.5 | 3.1 | loaded | `answer/f1000/serve-search_knowledge/never-together` ; `fts5/answer/f1000/serve-search_knowledge/never-together` |
| 10,000 files | word in 1 file (n 200, 200) | 8.29 (15.2) | 42.5 (46.4) | 5.1 | 1,398 | 784 | 45.0 | 22.7 | 0.50 | loaded | `answer/f10000/serve-search_knowledge/in-1-file` ; `fts5/answer/f10000/serve-search_knowledge/in-1-file` |
| 10,000 files | word in 2 files to 0.5 % (n 200, 200) | 12.0 (17.9) | 56.4 (68.4) | 4.7 | 4,004 | 2,944 | 45.0 | 22.9 | 0.51 | loaded | `answer/f10000/serve-search_knowledge/in-2-to-0.5pct` ; `fts5/answer/f10000/serve-search_knowledge/in-2-to-0.5pct` |
| 10,000 files | word in 0.5 % to 10 % (n 200, 200) | 47.2 (50.3) | 585 (891) | 12 | 5,504 | 3,583 | 45.0 | 23.9 | 0.53 | loaded | `answer/f10000/serve-search_knowledge/in-0.5-to-10pct` ; `fts5/answer/f10000/serve-search_knowledge/in-0.5-to-10pct` |
| 10,000 files | word in over 10 % (n 200, 200) | 119 (125) | 5,844 (8,767) | 49 | 6,622 | 4,699 | 45.0 | 24.0 | 0.53 | loaded | `answer/f10000/serve-search_knowledge/in-over-10pct` ; `fts5/answer/f10000/serve-search_knowledge/in-over-10pct` |
| 10,000 files | word in no file (n 200, 200) | 7.04 (8.92) | 27.7 (33.4) | 3.9 | 687 | 119 | 45.0 | 22.5 | 0.50 | loaded | `answer/f10000/serve-search_knowledge/in-no-file` ; `fts5/answer/f10000/serve-search_knowledge/in-no-file` |
| 10,000 files | two-word phrase (n 201, 201) | 21.5 (125) | 98.9 (4,700) | 4.6 | 7,781 | 5,811 | 45.0 | 23.3 | 0.52 | loaded | `answer/f10000/serve-search_knowledge/phrase` ; `fts5/answer/f10000/serve-search_knowledge/phrase` |
| 10,000 files | two words never together (n 201, 201) | 9.92 (13.2) | 49.4 (52.7) | 5.0 | 2,033 | 1,277 | 45.0 | 22.6 | 0.50 | loaded | `answer/f10000/serve-search_knowledge/never-together` ; `fts5/answer/f10000/serve-search_knowledge/never-together` |
| 10,000 files, heavy-tailed | word in 1 file (n 200, 200) | 12.0 (15.1) | 52.3 (54.9) | 4.3 | 2,457 | 1,822 | 277.2 | 22.7 | 0.082 | loaded | `answer/heavy/serve-search_knowledge/in-1-file` ; `fts5/answer/heavy/serve-search_knowledge/in-1-file` |
| 10,000 files, heavy-tailed | word in 2 files to 0.5 % (n 200, 200) | 14.9 (67.0) | 62.2 (1,668) | 4.2 | 4,361 | 3,627 | 277.2 | 24.1 | 0.087 | loaded | `answer/heavy/serve-search_knowledge/in-2-to-0.5pct` ; `fts5/answer/heavy/serve-search_knowledge/in-2-to-0.5pct` |
| 10,000 files, heavy-tailed | word in 0.5 % to 10 % (n 200, 200) | 34.2 (47.6) | 406 (699) | 12 | 9,472 | 7,062 | 277.2 | 25.3 | 0.091 | loaded | `answer/heavy/serve-search_knowledge/in-0.5-to-10pct` ; `fts5/answer/heavy/serve-search_knowledge/in-0.5-to-10pct` |
| 10,000 files, heavy-tailed | word in over 10 % (n 200, 200) | 56.8 (112) | 1,481 (5,579) | 26 | 8,500 | 6,129 | 277.2 | 25.8 | 0.093 | loaded | `answer/heavy/serve-search_knowledge/in-over-10pct` ; `fts5/answer/heavy/serve-search_knowledge/in-over-10pct` |
| 10,000 files, heavy-tailed | word in no file (n 200, 200) | 7.71 (9.21) | 35.2 (38.8) | 4.6 | 686 | 119 | 277.2 | 22.6 | 0.082 | loaded | `answer/heavy/serve-search_knowledge/in-no-file` ; `fts5/answer/heavy/serve-search_knowledge/in-no-file` |
| 10,000 files, heavy-tailed | two-word phrase (n 201, 201) | 381 (723) | 19,661 (47,156) | 52 | 9,581 | 7,239 | 277.2 | 26.1 | 0.094 | loaded | `answer/heavy/serve-search_knowledge/phrase` ; `fts5/answer/heavy/serve-search_knowledge/phrase` |
| 10,000 files, heavy-tailed | two words never together (n 201, 201) | 10.0 (11.0) | 63.6 (249) | 6.4 | 3,500 | 2,709 | 277.2 | 22.8 | 0.082 | loaded | `answer/heavy/serve-search_knowledge/never-together` ; `fts5/answer/heavy/serve-search_knowledge/never-together` |
| 100,000 files | word in 1 file (n 200, 200) | 8.46 (10.8) | 56.7 (59.4) | 6.7 | 1,402 | 791 | 356.5 | 23.1 | 0.065 | loaded | `answer/f100000/serve-search_knowledge/in-1-file` ; `fts5/answer/f100000/serve-search_knowledge/in-1-file` |
| 100,000 files | word in 2 files to 0.5 % (n 200, 200) | 14.4 (17.2) | 79.5 (95.3) | 5.5 | 5,426 | 4,052 | 356.5 | 23.4 | 0.066 | loaded | `answer/f100000/serve-search_knowledge/in-2-to-0.5pct` ; `fts5/answer/f100000/serve-search_knowledge/in-2-to-0.5pct` |
| 100,000 files | word in 0.5 % to 10 % (n 200, 200) | 164 (197) | 10,212 (11,014) | 62 | 5,384 | 3,398 | 356.5 | 27.8 | 0.078 | loaded | `answer/f100000/serve-search_knowledge/in-0.5-to-10pct` ; `fts5/answer/f100000/serve-search_knowledge/in-0.5-to-10pct` |
| 100,000 files | word in over 10 % (n 200, 200) | 786 (803) | 88,148 (127,766) | 110 | 6,576 | 4,619 | 356.5 | 29.7 | 0.083 | loaded | `answer/f100000/serve-search_knowledge/in-over-10pct` ; `fts5/answer/f100000/serve-search_knowledge/in-over-10pct` |
| 100,000 files | word in no file (n 200, 200) | 7.25 (8.96) | 36.7 (40.4) | 5.1 | 687 | 119 | 356.5 | 22.5 | 0.063 | loaded | `answer/f100000/serve-search_knowledge/in-no-file` ; `fts5/answer/f100000/serve-search_knowledge/in-no-file` |
| 100,000 files | two-word phrase (n 201, 201) | 853 (2,116) | 126,981 (220,110) | 150 | 7,482 | 5,533 | 356.5 | 28.8 | 0.081 | loaded | `answer/f100000/serve-search_knowledge/phrase` ; `fts5/answer/f100000/serve-search_knowledge/phrase` |
| 100,000 files | two words never together (n 201, 201) | 9.79 (12.6) | 64.5 (76.5) | 6.6 | 2,092 | 1,335 | 356.5 | 22.7 | 0.064 | loaded | `answer/f100000/serve-search_knowledge/never-together` ; `fts5/answer/f100000/serve-search_knowledge/never-together` |
| judged-text (270 files) | the 181 judged questions (n 362, 362) | 21.6 (41.9) | 65.5 (195) | 3.0 | 4,840 | 2,507 | 3.8 | 23.3 | 6.2 | loaded | `answer/judged-text/serve-search_knowledge/judged` ; `fts5/answer/judged-text/serve-search_knowledge/judged` |
| judged-local (198 files) | the 51 `search` cases, as the engine is asked them: with the scope keys the case names (`path_prefix`, `kind`, times) (n 204) | 18.5 (47.4) | - | n/c | 3,442 | - | 14.5 | - | - | loaded | `answer/judged-local/serve-search_knowledge/search` |
| judged-local (198 files) | the 51 `search` cases, as the comparator is asked them: the query alone (n 204) | - | 95.3 (206) | n/c | - | 3,504 | - | 23.6 | 1.6 | loaded | `fts5/answer/judged-local/serve-search_knowledge/search` |


**The judged-local rows are not one request.** The engine's session is asked the 51 `search` cases with the scope keys each case names (`path_prefix`, `kind`, times), as the local-context scorer asks them; the comparator is asked the query alone. The two rows are given separately and the ratio is n/c.

**What was not tried.** The comparator ran with SQLite's default cache size (2,000 pages) and no memory mapping (`mmap_size` 0), and without `optimize` after a build; the reviewer's probe on a synthetic index of 120,000 invented passages saw a request on a word in 18,084 of them go from 12.1 to 4.9 ms with `mmap_size` set; none of these was measured in the harness. The comparator's session time and its session memory are both figures of this one configuration. No second configuration is added here: whether one is measured is the maintainer's to say.

## 9. The consumer application's shape

Twelve slices of 2,000 new small files (1 to 3 KB, generated as `tests/test_library_memory.py` generates them, the same bytes for every way) handed one after another to an index that starts
empty; three runs of each way, a child process per run. The engine: the committed macOS library's `ss_apply_changes`, with the handle kept open after the first slice and with it closed
before each write and opened, asked a status and a query, and closed again after it (the "open, ask, close" column is that extra time and is not in the write time). **The library keeps every
generation unless it is told how many to keep; the consumer application tells it to keep 2, and the rows below are taken that way (`keep_generations` 2 in the options of every `ss_apply_changes`).** The comparator:
twelve transactions on one open connection, a checkpoint after each. **One clock for the three ways:** the write's time covers the same span, from before the request's JSON is parsed to after the write (the library parses it inside
`ss_apply_changes`; the comparator parses the same bytes with `json.loads` inside its clock; the comparator's earlier figures, taken without the parse inside, were replaced by a new run of `slices/fts5`).
Per slice, p50 over the runs: the write's wall time, the process's storage counter, the bytes of the newest generation (the sizes of every file in the index directory that is new or whose size or modification time differs from before the write, as `slices_shape.py` sums them: the new generation's files and any file every write rewrites, such as `MANIFEST` and the state files; for the comparator the whole database file, which every write
changes), the whole index directory's bytes, and the process's physical footprint (`proc_pid_rusage`; the footprint, and not the resident set, is what the slices tables use for memory). No run passed 2 GB (the "runs stopped over 2 GB" column).

**With every generation kept (the library's default, the earlier run: `slices/searchd-kept`, `slices/searchd-reopened`)** the directory holds 633,781,005 bytes after twelve slices, of which the newest generation is 97,439,090; twelve slices took 7,419 ms (handle kept) and 8,892 ms (handle closed around each write), and the process peak was 348.0 and 383.9 MB. No ratio is printed between a directory that holds many generations and one database file.

| way | twelve slices: process wall ms p50 (p95) | process peak MB (resident set) | storage written MB (whole process) | label | runs stopped over 2 GB | cell |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| library, `keep_generations` 2, handle kept open | 7,176 (7,549) | 376.4 | 634.0 | loaded | 0 | `slices/searchd-kept-keep2` |
| library, `keep_generations` 2, handle closed around each write | 8,676 (8,737) | 382.7 | 634.0 | loaded | 0 | `slices/searchd-reopened-keep2` |
| comparator, one connection, one transaction per slice | 4,496 (4,561) | 104.3 | 369.9 | loaded | 0 | `slices/fts5` |
| library, every generation kept, handle kept open (the earlier run) | 7,419 (8,279) | 348.0 | 634.0 | loaded | 0 | `slices/searchd-kept` |
| library, every generation kept, handle closed around each write (the earlier run) | 8,892 (9,732) | 383.9 | 634.0 | loaded | 0 | `slices/searchd-reopened` |

Time and storage written, per slice (the library with `keep_generations` 2):

| slice | kept: write ms p50 (p95) | reopened: write ms p50 (p95) | reopened: open, ask, close ms p50 | comparator: write ms p50 (p95) | ratio comparator over kept | ratio comparator over reopened | kept: storage written MB | reopened: storage written MB | comparator: storage written MB | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 224 (244) | 223 (225) | 17.5 | 159 (167) | 0.71 | 0.72 | 8.3 | 8.3 | 20.3 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 2 | 260 (279) | 257 (263) | 33.2 | 152 (158) | 0.58 | 0.59 | 16.4 | 16.4 | 26.8 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 3 | 281 (322) | 286 (303) | 51.4 | 128 (147) | 0.46 | 0.45 | 24.4 | 24.4 | 23.5 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 4 | 310 (321) | 338 (340) | 73.2 | 150 (150) | 0.48 | 0.44 | 32.3 | 32.3 | 27.0 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 5 | 355 (357) | 366 (368) | 89.1 | 204 (218) | 0.57 | 0.56 | 40.5 | 40.5 | 43.8 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 6 | 386 (421) | 384 (385) | 111 | 143 (161) | 0.37 | 0.37 | 48.8 | 48.8 | 25.7 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 7 | 432 (456) | 410 (427) | 135 | 134 (136) | 0.31 | 0.33 | 57.0 | 57.0 | 25.4 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 8 | 438 (468) | 463 (465) | 153 | 190 (192) | 0.43 | 0.41 | 65.0 | 65.0 | 38.6 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 9 | 466 (507) | 476 (483) | 161 | 183 (185) | 0.39 | 0.38 | 73.2 | 73.2 | 38.4 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 10 | 505 (547) | 494 (515) | 177 | 136 (143) | 0.27 | 0.28 | 81.3 | 81.3 | 24.0 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 11 | 528 (566) | 520 (529) | 198 | 168 (171) | 0.32 | 0.32 | 89.4 | 89.4 | 30.9 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 12 | 566 (586) | 547 (557) | 217 | 211 (213) | 0.37 | 0.39 | 97.5 | 97.5 | 45.4 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |

What is on disk after each slice (`keep_generations` 2 for the library). "Newest generation" is the sum of the sizes of every file in the index directory that is new or whose size or modification time differs from before the write (`slices_shape.py`, `index_dir_changed_bytes`): the files of the newest generation and the files that every write rewrites (`MANIFEST` and the state files), so the figures of two slices added together are not the two-generation directory to the byte; "directory" is every file in the index directory (the newest generation and the one before it, and `MANIFEST` and the lock and state files); for the comparator the database file and, beside it while the connection is open, its `-shm` file (32,768 bytes) and the log's files. The ratio is the comparator's database over the engine's newest generation: two indexes of one state of the files.

| slice | kept: newest generation bytes | kept: directory bytes | reopened: newest generation bytes | reopened: directory bytes | comparator: database file bytes | comparator: directory bytes | ratio comparator database over kept newest generation | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 8,246,362 | 8,246,362 | 8,246,362 | 8,246,362 | 10,108,928 | 10,141,696 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 2 | 16,358,445 | 24,604,067 | 16,358,445 | 24,604,067 | 19,955,712 | 19,988,480 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 3 | 24,355,484 | 40,713,189 | 24,355,484 | 40,713,189 | 28,557,312 | 28,590,080 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 4 | 32,296,222 | 56,650,966 | 32,296,222 | 56,650,966 | 38,907,904 | 38,940,672 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 5 | 40,525,414 | 72,820,895 | 40,525,414 | 72,820,895 | 47,452,160 | 47,452,160 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 6 | 48,762,049 | 89,286,722 | 48,762,049 | 89,286,722 | 56,590,336 | 56,655,872 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 7 | 56,978,351 | 105,739,659 | 56,978,351 | 105,739,659 | 65,802,240 | 65,867,776 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 8 | 65,002,583 | 121,980,193 | 65,002,583 | 121,980,193 | 75,194,368 | 75,259,904 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 9 | 73,126,821 | 138,128,663 | 73,126,821 | 138,128,663 | 84,660,224 | 84,725,760 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 10 | 81,293,560 | 154,419,640 | 81,293,560 | 154,419,640 | 93,585,408 | 93,650,944 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 11 | 89,404,786 | 170,697,598 | 89,404,786 | 170,697,598 | 104,325,120 | 104,390,656 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 12 | 97,439,090 | 186,843,128 | 97,439,090 | 186,843,128 | 113,307,648 | 113,373,184 | 1.2 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |

Footprint (peak is the process's lifetime high-water mark, MB; "at the end" is the footprint when the slice's write finished):

| slice | kept: peak footprint MB | reopened: peak footprint MB | comparator: peak footprint MB | ratio comparator over kept | ratio comparator over reopened | kept: footprint MB at the end of the slice | reopened: footprint MB at the end of the slice | comparator: footprint MB at the end of the slice | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 132.7 | 132.7 | 62.5 | 0.47 | 0.47 | 69.2 | 42.8 | 51.4 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 2 | 184.5 | 158.1 | 77.0 | 0.42 | 0.49 | 81.8 | 55.4 | 63.0 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 3 | 198.9 | 172.5 | 81.0 | 0.41 | 0.47 | 86.9 | 60.5 | 68.8 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 4 | 213.2 | 186.8 | 83.4 | 0.39 | 0.45 | 87.5 | 61.4 | 69.5 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 5 | 227.4 | 201.4 | 92.4 | 0.41 | 0.46 | 87.6 | 61.5 | 70.0 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 6 | 250.4 | 226.4 | 92.4 | 0.37 | 0.41 | 93.6 | 67.6 | 75.7 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 7 | 277.6 | 253.6 | 92.4 | 0.33 | 0.36 | 93.6 | 68.1 | 75.8 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 8 | 291.4 | 279.6 | 95.6 | 0.33 | 0.34 | 93.7 | 68.2 | 75.8 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 9 | 311.1 | 305.9 | 95.6 | 0.31 | 0.31 | 93.7 | 68.2 | 75.8 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 10 | 333.9 | 332.4 | 95.6 | 0.29 | 0.29 | 93.7 | 68.2 | 75.9 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 11 | 352.8 | 358.7 | 95.6 | 0.27 | 0.27 | 93.7 | 68.3 | 75.9 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |
| 12 | 371.1 | 384.7 | 99.3 | 0.27 | 0.26 | 93.5 | 68.1 | 76.1 | `slices/searchd-kept-keep2` ; `slices/searchd-reopened-keep2` ; `slices/fts5` |


## 10. What each returns

The 181 text questions and the 51 local-context `search` cases were asked of `searchd serve` (`search_knowledge`, top 10, as the harness asks; for the local-context cases the engine gets its request
with the scope it can say, the comparator the query alone) and of the comparator's index. The overlap at k is the number of chunk ids in both first-k lists over the number the engine returned in its first k
(counts; the share is the counts divided). Held-out cases are counts only, as their rule says.

| set | tokenizer | requests | `searchd` returned nothing | comparator returned nothing | overlap at 1 | at 3 | at 10 | evidence |
| --- | --- | ---: | ---: | ---: | --- | --- | --- | --- |
| the 181 text questions | `unicode61` (measured) | 181 | 11 | 44 | 101 of 170 (59.4 %) | 309 of 439 (70.4 %) | 863 of 1,158 (74.5 %) | `overlap.json` |
| the 181 text questions | Tamil marks as token characters (variant) | 181 | 11 | 45 | 102 of 170 (60.0 %) | 309 of 439 (70.4 %) | 862 of 1,158 (74.4 %) | `overlap.json` |
| the 51 local-context `search` cases | `unicode61` (measured) | 51 | 4 | 6 | 30 of 47 (63.8 %) | 86 of 109 (78.9 %) | 227 of 274 (82.8 %) | `overlap.json` |
| the 51 local-context `search` cases | Tamil marks as token characters (variant) | 51 | 4 | 6 | 30 of 47 (63.8 %) | 86 of 109 (78.9 %) | 227 of 274 (82.8 %) | `overlap.json` |

The text questions' `tamil-latin` band. Its ten questions are Latin transliterations of Tamil words and hold no Tamil script (the judged-text folder holds Tamil script in 7 of its 270 files, which these questions do not name); the band is given as counts, and no cause is put to its gap. Where the comparator's 44 empty answers on the 181 questions fall (`overlap.json`): `misspelt` 12 of 12, `word-form` 10 of 13, `tamil-latin` 8 of 10, `filename` 4 of 12, and 10 in five other bands together (the engine's 11: `no-answer` 4, `tamil-latin` 3, `word-form` 2, `misspelt` 1, `synonym` 1).

| tokenizer | `tamil-latin` requests | `searchd` returned nothing | comparator returned nothing | overlap at 1 | at 3 | at 10 | evidence |
| --- | ---: | ---: | ---: | --- | --- | --- | --- |
| `unicode61` (measured) | 10 | 3 | 8 | 0 of 7 | 3 of 13 | 5 of 28 | `overlap.json` |
| Tamil marks as token characters (variant) | 10 | 3 | 8 | 1 of 7 | 3 of 13 | 5 of 28 | `overlap.json` |

**The text-search scorer** (`scripts/text_search_score.py`) takes the comparator with no change to the scorer or to how it scores: its `--searchd` is run as `index`, `list-files`, `evidence` and `search`, and the
comparator answers those four commands. Same arguments for both (top 10, 181 questions, 169 with an answer, 12 with none; `direct` equals `index` in every question for both). "Typed" sends the question as a person typed
it, "query" the words a caller would pick. "Complete within 4,096 bytes" depends on what each prints around a passage (the comparator's envelope holds `results` only), so it is not a like-for-like size.

| measure (index, content field) | `searchd` typed | comparator typed | `searchd` query | comparator query | evidence |
| --- | ---: | ---: | ---: | ---: | --- |
| file at 1 | 97 of 169 | 71 of 169 | 130 of 169 | 76 of 169 | `text-search-scores.json` |
| file at 3 | 123 of 169 | 97 of 169 | 147 of 169 | 97 of 169 | `text-search-scores.json` |
| file at 10 | 138 of 169 | 112 of 169 | 154 of 169 | 107 of 169 | `text-search-scores.json` |
| passage at 1 | 90 of 169 | 64 of 169 | 118 of 169 | 67 of 169 | `text-search-scores.json` |
| passage at 3 | 115 of 169 | 91 of 169 | 136 of 169 | 89 of 169 | `text-search-scores.json` |
| passage at 10 | 132 of 169 | 105 of 169 | 145 of 169 | 101 of 169 | `text-search-scores.json` |
| complete | 120 of 169 | 90 of 169 | 137 of 169 | 90 of 169 | `text-search-scores.json` |
| complete within 4,096 bytes | 94 of 169 | 71 of 169 | 102 of 169 | 67 of 169 | `text-search-scores.json` |
| no-answer questions that returned something | 11 of 12 (mean 9.17 results) | 12 of 12 (mean 9.42 results) | 8 of 12 (mean 4.67 results) | 7 of 12 (mean 3.75 results) | `text-search-scores.json` |

**The local-context scorer cannot take the comparator and was not changed**: it feeds the index through `searchd apply --allow-file-reads`, asks `scan` and the scope keys (`path_prefix`, `kind`, `mtime_from`, `mtime_to`, `file`)
and reads the coverage the engine prints; a comparator that answered those would emulate the engine's command surface. The overlap on its 51 `search` cases (table above) is what can be said of them.

The comparator's answer on the text questions returned nothing in 44 of 181 questions against 11 for `searchd` (their bands are listed above).

## 11. The labelled variants

Judged folders only. "No sync" is `synchronous=OFF`; "Tamil marks" is the tokenizer variant. The ratio is the variant's over the measured comparator's, to two significant figures; read it against the min to max columns, which overlap for the builds. A validator's rerun of these cells ([the task file](tasks/S7-T4.md), "Validation", findings V4 and V5), on the same machine and loaded too, measured the builds' ratios at 1.00 (no sync, both folders) and 1.03 (Tamil marks) against the 1.1 here, the one-file `apply` ratios at 0.97 and 0.98 against 0.89 and 0.94, and the session writes at 0.41 and 0.15 against 0.33 and 0.35: the builds of the variants are within the spread of one run, and this table draws no conclusion about either setting.

| folder | cell | variant | measured comparator p50 (p95) | measured: min to max | variant p50 (p95) | variant: min to max | ratio variant over measured | index bytes (variant) | cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| judged-text (270 files) | build | no sync | 128 (136) | 128 to 136 | 139 (146) | 134 to 146 | 1.1 | 335,872 | `fts5/build/judged-text` ; `fts5-nosync/build/judged-text` |
| judged-local (198 files) | build | no sync | 175 (176) | 174 to 176 | 193 (199) | 185 to 199 | 1.1 | 7,413,760 | `fts5/build/judged-local` ; `fts5-nosync/build/judged-local` |
| judged-local (198 files) | build | Tamil marks | 175 (176) | 174 to 176 | 196 (207) | 188 to 207 | 1.1 | 7,413,760 | `fts5/build/judged-local` ; `fts5-tamil/build/judged-local` |
| judged-text (270 files) | one changed file, `update --folder` | no sync | 116 (116) | 116 to 116 | 119 (124) | 116 to 124 | 1.0 | - | `fts5/update/judged-text/one-small` ; `fts5-nosync/update/judged-text/one-small` |
| judged-text (270 files) | one changed file, `apply` in a new process | no sync | 127 (194) | 124 to 194 | 113 (114) | 111 to 114 | 0.89 | - | `fts5/apply/judged-text/one-small` ; `fts5-nosync/apply/judged-text/one-small` |
| judged-text (270 files) | one changed file, in a session after one search | no sync | 1.04 (1.13) | 0.797 to 1.13 | 0.340 (0.372) | 0.338 to 0.372 | 0.33 | - | `fts5/applyserve/judged-text/one-small` ; `fts5-nosync/applyserve/judged-text/one-small` |
| judged-local (198 files) | one changed file, `update --folder` | no sync | 117 (121) | 116 to 121 | 119 (122) | 118 to 122 | 1.0 | - | `fts5/update/judged-local/one-small` ; `fts5-nosync/update/judged-local/one-small` |
| judged-local (198 files) | one changed file, `apply` in a new process | no sync | 121 (125) | 120 to 125 | 114 (115) | 112 to 115 | 0.94 | - | `fts5/apply/judged-local/one-small` ; `fts5-nosync/apply/judged-local/one-small` |
| judged-local (198 files) | one changed file, in a session after one search | no sync | 1.14 (3.25) | 1.07 to 3.25 | 0.397 (0.422) | 0.386 to 0.422 | 0.35 | - | `fts5/applyserve/judged-local/one-small` ; `fts5-nosync/applyserve/judged-local/one-small` |
| judged-local (198 files) | a request in a new process (51 cases) (ms) | Tamil marks | 80.7 (87.3) | 75.3 to 91.9 | 76.7 (81.2) | 75.8 to 82.1 | 0.95 | - | `fts5/answer/judged-local/query/search` ; `fts5-tamil/answer/judged-local/query/search` |
| judged-local (198 files) | a request in a session (51 cases) (us) | Tamil marks | 95.3 (206) | 31.2 to 1,957 | 97.8 (212) | 30.0 to 2,000 | 1.0 | - | `fts5/answer/judged-local/serve-search_knowledge/search` ; `fts5-tamil/answer/judged-local/serve-search_knowledge/search` |


## 12. What stands out (measured facts, each with its cell; a cell that was not warm carries its mark and, where an item rests on it, its runs)

- A process that does nothing takes 2.58 ms for `searchd` and 75.1 ms for the comparator, ratio 29; with the splitter imported the comparator's takes 112.6 ms, ratio 44 (`start/process`, `fts5/start/process`, `fts5/start/splitter`).
- Build at 100,000 files: `searchd` 9,391 ms and 1423.3 MB peak, the comparator 15,041 ms and 95.7 MB peak; both cells are NOT WARM (`build/f100000` (NOT WARM): five runs 9,141, 9,364, 10,940, 9,391, 9,434 ms, with 278.9, 291.2, 319.9, 265.9, 292.1 MB read; `fts5/build/f100000` (NOT WARM): five runs 13,902, 15,318, 14,392, 15,041, 15,077 ms, with 348.6, 419.8, 417.8, 419.7, 417.7 MB read). Of the comparator's 14,951 ms inside the child, 10,457 are Python's cut and 4,449 SQLite's.
- Build of the heavy-tailed folder: `searchd` 3,677 ms and 1318.5 MB peak, the comparator 3,026 ms and 192.5 MB peak; of the comparator's inside-the-child time, Python's cut is 1,058 ms and SQLite's 1,882 (`build/heavy`, `fts5/build/heavy`).
- The comparator's index is 1.1 times the engine's on all six folders; a size does not depend on a warm cache, and three of the cells it comes from are NOT WARM (`fts5/build/*` against `build/*`, `index_bytes`: `build/f100000` (NOT WARM), `fts5/build/f100000` (NOT WARM), `fts5/build/f1000` (NOT WARM)).
- One changed file at 100,000 files: `searchd index --update` 2,146 ms, `update --folder` 1,557 ms (95 % of the comparator's time inside the child is Python's walk, read and cut); handed to a new process `apply` 647 ms against 142 ms; in a session after one search 565 ms against 2.35 ms (`update/f100000/one-small`, `fts5/update/f100000/one-small`, `apply/f100000/one-small`, `fts5/apply/f100000/one-small`, `applyserve-open/f100000/one-small`, `fts5/applyserve/f100000/one-small`).
- One large file changed in the heavy-tailed folder: `searchd index --update` 900 ms, `update --folder` 685 ms (`update/heavy/one-large`, `fts5/update/heavy/one-large`).
- The engine's one-file update at 100,000 files wrote 166.9 MB to storage (a new generation) and the comparator's 0.3 MB (`update/f100000/one-small`, `fts5/update/f100000/one-small`); 1 % changed: 167.0 MB and 82.7 MB (`update/f100000/pct-change`, `fts5/update/f100000/pct-change`).
- Nothing changed, 100,000 files: `searchd` 5,842 ms, comparator 1,512 ms. The engine's cell is NOT WARM (`update/f100000/nothing` (NOT WARM): five runs 6,335, 5,842, 5,917, 2,989, 2,098 ms, with 328.5, 327.3, 324.5, 70.6, 2.2 MB read; retaken in the rework, NOT WARM again: five runs 7,644, 6,494, 6,601, 6,410, 7,031 ms, with 335.3, 331.5, 331.4, 331.4, 331.4 MB read, p50 6,601 ms); the comparator's is warm (`fts5/update/f100000/nothing`; retaken in the rework, warm: p50 1,522 ms).
- At 10,000 files a request in a new process takes 26.6 ms (`searchd`, word in 1 file) and 76.3 ms (comparator); with each start taken out, 24.0 ms and 1.20 ms (`answer/f10000/query/in-1-file`, `fts5/answer/f10000/query/in-1-file`).
- In a held-open session at 100,000 files, p50 of a request: word in 1 file 8.46 us against 56.7 us; word in over 10 % of files 786 us against 88,148 us; two-word phrase 853 us against 126,981 us (`answer/f100000/serve-search_knowledge/in-1-file`, `fts5/answer/f100000/serve-search_knowledge/in-1-file`, `answer/f100000/serve-search_knowledge/in-over-10pct`, `fts5/answer/f100000/serve-search_knowledge/in-over-10pct`, `answer/f100000/serve-search_knowledge/phrase`, `fts5/answer/f100000/serve-search_knowledge/phrase`).
- Session peak at 100,000 files: `searchd` 356.5 MB, comparator 23.1 MB (`answer/f100000/serve-search_knowledge/in-1-file`, `fts5/answer/f100000/serve-search_knowledge/in-1-file`); at 10,000 files 45.0 MB and 22.7 MB (`answer/f10000/serve-search_knowledge/in-1-file`, `fts5/answer/f10000/serve-search_knowledge/in-1-file`).
- Twelve slices of 2,000 files, the library told to keep 2 generations as the consumer application tells it: the process took 7,176 ms (handle kept) and 8,676 ms (handle closed around each write), the comparator 4,496 ms; the twelfth slice's write took 566, 547 and 211 ms; after it the engine's newest generation is 97,439,090 bytes and its directory 186,843,128 bytes (two generations), the comparator's database 113,307,648 bytes; the peak footprint was 371.1, 384.7 and 99.3 MB (`slices/searchd-kept-keep2`, `slices/searchd-reopened-keep2`, `slices/fts5`). With every generation kept (the library's default) the directory holds 633,781,005 bytes after twelve slices, of which the newest generation is 97,439,090 (`slices/searchd-kept`, `slices/searchd-reopened`).
- The two engines' first ten passages share 863 of 1,158 ids over the 181 text questions (74.5 %), and 227 of 274 over the 51 local-context cases (82.8 %) (`overlap.json`).
- The text scorer, query form, passage at 10: `searchd` 145 of 169, comparator 101 of 169 (`text-search-scores.json`).

## 13. What is not comparable, and why

- **Python's start and its work inside a session.** The comparator is a Python program; its interpreter starts in 75.1 ms (`fts5/start/process`) against 2.58 ms for `searchd`. Every one-process cell is given with and without that
  start. In a session the comparator's Python reads the request, builds the answer with `json` and writes it; that work is on its side of the session tables. The comparator's `serve --allow-write` loads the splitter at its start. Outside a session, Python's walk, read and cut are most of the comparator's time inside the child in every build except the heavy-tailed one (1,058 of 2,937 ms; 10,457 of 14,951 ms at 100,000 files, 79.4 of 112 ms at 1,000) and in every update-from-folder row except `update/heavy/one-large` (41 %; the share column of section 6 gives each row), and the first import of the splitter stays inside "minus start" (section 4): those columns are "FTS5 driven from Python with the repository's Python splitter", not FTS5's own cost.
- **The session-write cells.** S7-T3's `applyserve/*` for the engine sends the change as the session's first request; the comparator's `fts5/applyserve/*` sends one unmeasured search first. The comparison uses the engine's
  `applyserve-open/*` (the same shape as the comparator's). Both are shown in section 6.
- **The local-context scorer** needs the engine's `apply`, `scan`, scope keys and coverage; it cannot take the comparator and no second scorer was written. Section 10 gives the overlap on those cases.
- **Cells with no counterpart:** the engine's no-index `search` way (`answer/*/search/*`); its `scan` way and tool (`answer/*/query/scan`, `answer/*/serve-scan/*`, the `scan` cases of the judged-local folder); its `find` tool
  (`answer/*/serve-find/*`); `keepgen/*`; `sharing/*` (one database file has no generations); `growth/*`; `floor/serve`; `sample/*`. The no-sync and Tamil variants have the cells section 11 lists and no others.
- **Bytes "written to the index directory".** For the engine it is the files of a new generation (the old generation stays in the directory); for the comparator it is the one database file whenever it changed, at its whole size.
  The storage-written column is the process's own counter and is the comparable one; the ratio of the "written to the index directory" columns is printed as n/c. Slices: the engine's directory holds the generations the library was told to keep, the comparator's database one file; no ratio is printed between them (section 9). A rescan of the comparator that finds nothing changed writes nothing.
- **Ranking.** The comparator ranks by `bm25` over one column; the engine sums BM25 contributions per word and adds a title field, fuzzy expansions and fold groups. Equal matches can rank differently, and FTS5's
  `unicode61` removes diacritics where the engine does not. The overlap and the scorer's counts in section 10 are what the two return; they are not a measure of which ranking is right.
- **Tamil.** `unicode61` cuts Tamil words at their marks. The judged-local folder's Tamil requests measure fragments for the comparator. The text questions' `tamil-latin` band holds no Tamil script (its questions are Latin transliterations): it is not a measure of the tokenizer on Tamil, and its counts are given without a cause (section 10).
- **An empty request.** The engine answers an error (`Invalid params: query must not be empty`); the comparator answers an empty list. Both are as found; nothing was changed to make them agree. A request of blanks or punctuation only (`!!!`) returns an empty result from both.
- **FTS5 as it could be configured.** One configuration was measured: the default cache size, no memory mapping, no `optimize` after a build (section 8, "What was not tried").
- **The update from a folder** of the comparator reads its own `files` table, built by its own build; the engine's reads its index. A folder the comparator never built has no such cell.
- **Machine state.** All 290 cells are `loaded`; S7-T3's section 7.6 gives how far repeated cells of this harness differ on this machine; nothing here repeats a cell on a quiet machine.
- **The engine's memory cells** are for the engine before S6-T35 (see the first paragraph).

## 14. How to run it again

From the repository root, with the Zig 0.16 binary directory on `PATH`, `SEARCH_SIMPLI_LIBRARY_PATH` unset and the engine built (`cd zig && zig build -Doptimize=ReleaseFast`):

```
COMMON="--searchd zig/zig-out/bin/searchd --scratch SCRATCH --out OUT --engines searchd,fts5"
python3 scripts/measured_baseline.py $COMMON --cells 'build/f1000,fts5/build/f1000,answer/f1000/query/*,fts5/answer/f1000/query/*,answer/f1000/serve-search_knowledge/*,fts5/answer/f1000/serve-search_knowledge/*'
python3 scripts/measured_baseline.py $COMMON --cells 'start/process,fts5/start/process,build/f10000,fts5/build/f10000,update/f10000/*,fts5/update/f10000/*,apply/f10000/*,fts5/apply/f10000/*,applyserve/f10000/*,fts5/applyserve/f10000/*,applyserve-open/f10000/*,answer/f10000/query/*,fts5/answer/f10000/query/*,answer/f10000/serve-search_knowledge/*,fts5/answer/f10000/serve-search_knowledge/*'
```

then the same cells with `heavy` for `f10000`, and `f100000` in three commands (build and requests; `update/*`; `apply/*`, `applyserve/*` and `applyserve-open/*`, each for both engines). Remove each folder's indexes (`SCRATCH/full/indexes/<name>` and `SCRATCH/full/indexes/fts5-<name>`, and for the large folders the folder, `SCRATCH/full/folders/<name>`) when its cells are
written. `--cells 'slices/*'` runs the consumer application's shape; `--engines searchd,fts5,fts5-nosync,fts5-tamil --cells '*judged-*'` the judged folders and their variants; `scripts/fts5_overlap.py` and
`scripts/text_search_score.py` (with `--searchd scripts/fts5_comparator.py` for the comparator) section 10. The harness is resumable by cell: run the same command again after an interruption. On a restarted machine add
`--rerun-loaded`: each loaded cell is replaced by a baseline cell if the machine is quiet. Before the first comparator build at 100,000 files, sample its peak (`/usr/bin/time -l` around one `fts5_comparator.py build`): the series
is stopped if a process passes 2 GB. `commands.md` in the evidence lists the commands of this run with their wall time, load and swap.

**The evidence is in the summary form.** `evidence/s7-t4/results.json` is the harness's `results-summary.json` (every cell without its per-run and per-request arrays), as S7-T3 committed; the table writer (`tables.md`) and every figure here come from it. The harness writes the full form, `results.json` with every run of every cell, beside it into the `--out` directory of any run: the cells of `commands.md` (commands 1 to 10) and of the rework below, run again, make it. The 290 cells are those of the first run, `fts5/start/splitter` and the two `keep_generations` 2 slices cells added, and `slices/fts5` replaced, by the rework; `rework1/results.json` holds everything the rework measured, including its own `fts5/start/process` and its retake of `update/f100000/nothing` for both engines. The second builder's `builder2/judged-results.json` was reduced to the same form; the rest of that folder holds no per-run records.

The rework's commands (the same `COMMON`; `--out` a directory of its own; `commands.md` lists them with load and swap):

```
python3 scripts/measured_baseline.py $COMMON --cells 'fts5/start/process,fts5/start/splitter'
python3 scripts/measured_baseline.py $COMMON --cells 'slices/searchd-kept-keep2,slices/searchd-reopened-keep2,slices/fts5'
python3 scripts/measured_baseline.py $COMMON --cells 'update/f100000/nothing,fts5/update/f100000/nothing'
```
