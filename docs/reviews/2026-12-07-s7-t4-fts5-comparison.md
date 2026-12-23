**PASS WITH FINDINGS.** The comparison is built fairly where it matters most (the same passages, checked whole; the same request semantics; the same harness, clocks and warm-ups; no FTS5 query that a reasonable user would write was found faster), the code holds, and the numbers I checked are in the evidence. Five places in the document let a reader take from a table or a headline line something the method does not support (R1 to R5: one High, four Medium, all document edits from evidence already committed), and should be corrected before the merge.

# Review of S7-T4: SQLite FTS5 beside the engine (7 Dec 2026)

**What was reviewed.** Branch `task/S7-T4` at `e0adebef` against `main` at `5815da0b` (the three commits `ff93105c`, `b2e2a10e`, `e0adebef`). Read whole: [the task file](../tasks/S7-T4.md) (rulings 1 to 36, the stop-point report, the second and third builders' reports); [the comparison](../engine-comparison-fts5.md); `git diff origin/main..HEAD -- scripts tests docs/measured-baseline.md` (`scripts/fts5_comparator.py`, `scripts/slices_shape.py`, `scripts/fts5_overlap.py`, the harness's diff of 1,052 lines, `tests/test_fts5_comparator.py`); `docs/evidence/s7-t4/commands.md`, `environment.json`, `machine.md` and the shape of `results.json`, `overlap.json`, `text-search-scores.json`; the plan's E10, E11, the S7 table; `docs/process/ROLES.md`. On the engine's side: `zig/src/core/engine.zig` (`queryTraced`), `analyzer_v2.zig` (`tokenize`, the character classes), `publication.zig` (the two `syncDirectory` calls and the per-file `sync`), the library header's `keep_generations`, and `scripts/text_search_score.py` (what it runs and reads). The validator's results were not available to me when this was written.

**What I ran** (all small, in the foreground, on the loaded machine; nothing here is a measurement of either engine for the record): `python3 -m unittest tests.test_measured_baseline tests.test_fts5_comparator` with `SEARCHD_BINARY` a copy of the `searchd` whose sha256 is the evidence's (`99ed6938…`): **Ran 56 tests, OK** (17.5 s, peak 125 MB); two planted faults in a detached scratch worktree (section 6); the harness's `--list` against `main`'s; four SQLite probes on a synthetic index of 120,000 invented passages (section 1); a ten-line probe of the comparator's `serve` loop; a script that looks up 35 of the document's numbers and recomputes 16 ratios from `results.json`, `overlap.json` and `text-search-scores.json` (section 7); the repository's checkers (section 8).

## 1. Is each row like with like?

| Row | The engine, timed | The comparator, timed | Same work? |
| --- | --- | --- | --- |
| Build (§5) | `searchd index FOLDER --out DIR`: walk, read, cut, build in memory, publish one generation (file `fsync`s, two directory `fsync`s) | `fts5_comparator.py build`: the same walk rules, read, cut in Python, inserts, a commit (WAL `fsync`) every 2,000 files, the last commit and `wal_checkpoint(TRUNCATE)` | Yes, as ruled (16). Two differences of design, both visible: the engine holds the build in memory (1,423.3 MB at 100,000 files against 95.7 MB), the comparator writes through a log and merges segments (878.3 MB written against 166.9 MB). The comparator's cut is Python's, and at 100,000 files it is 10,457 of the 14,951 ms inside the child (R3). |
| Update from the folder (§6) | `searchd index … --update`: stat walk against its state, then **a whole new generation even when nothing changed** (17,838,917 bytes for `update/f10000/nothing`) | `update --folder`: `sorted(rglob)` and `stat` against the `files` table; an unchanged file is not opened; an empty transaction when nothing changed | Same detection (size and modification time; the engine's reports say `unchanged: 100000`, it reads 16 KB on a warm one-file run). The whole-generation write is a design difference and the byte columns show it. The comparator's time is almost all Python's walk: at 100,000 files 1,397 of 1,475 ms inside, SQLite 3.5 ms (R3). `update/f100000/nothing` of the engine is a cold cell (R2). |
| Apply, new process (§6) | `searchd apply COPY --changes FILE --json` | `update COPY --changes FILE` | The same request file, neither walks the folder. "Minus start" removes the interpreter but not the first import of `search_platform.core` (the comparator's own clock: 37.8 of 41.2 ms inside on the judged-text one-file change, SQLite 1.2 ms), so the small-folder "ratio without start" (19, 18, 3.2, 3.1) is mostly an import (R3). |
| Apply in a held-open session (§6, ruling 27) | `applyserve-open/*`: `serve --allow-write`, one unmeasured `search_knowledge {"query": "warm", "top_k": 1}`, the change timed at the client | `fts5/applyserve/*`: the same first request, the change timed | Same shape (I read both adapters' code; the cell ids differ as ruled, S7-T3's `applyserve/*` is unchanged). What is inside differs by design: the engine publishes a generation and its session moves to it; the comparator commits pages and checkpoints. No test holds the engine's first request (R6). |
| Durability (§3) | each section file `fsync`, a directory `fsync`, `MANIFEST` `fsync`, a second directory `fsync`; never `F_FULLFSYNC` | WAL, `synchronous=FULL` (log `fsync` at commit), `checkpoint_fullfsync=OFF`, `TRUNCATE` checkpoint (database `fsync`); never `F_FULLFSYNC` | The same promise: durable when it returns, plain `fsync` on both. Neither does markedly more per step: the engine has more `fsync` calls and keeps the old generation, the comparator writes each page twice (log, then database) and its per-update checkpoint is more than a usual FTS5 user would do (it costs the comparator, not the engine). One small difference not stated: SQLite syncs the directory when it creates a log, not when it creates the database file, so a fresh comparator build has one directory sync fewer than a fresh engine build. Not checked: whether Apple's SQLite build turns a plain sync into a barrier call. |
| Request, new process (§7) | `searchd query INDEX TEXT` (opens the index: 374.0 MB peak at 100,000 files) | `python3 -I fts5_comparator.py query INDEX TEXT` | Yes; one unmeasured request first on both; "minus start" is fair here because `start` imports what `query` imports. |
| Request, session (§8) | `search_knowledge`, top 10, the index held in memory (356.5 MB at 100,000 files) | the same method; SQLite with its default 2,000-page cache and `mmap_size` 0 | The same request and semantics (see below). The two columns, time and session memory, are one trade in this configuration and the document puts them in separate lines (R5). The judged-local row asks the engine with scope keys and the comparator without (R11). |
| Index bytes (§5) | one generation's files | one database file | Yes for builds. Not for the slices (R1). |
| Bytes written (§5, §6) | "written to the index directory" is a new generation | it is the whole database file whenever its time changed | The document says so and names the storage counter as the comparable one, but still prints a ratio on the non-comparable column (R13). |
| Peaks (§5 to §9) | resident set of each child (`ru_maxrss`), footprint in the slices | the same calls | Same measuring. |
| Slices (§9) | `ss_apply_changes(dir, json, NULL)` of the committed library, as the Dart binding calls it; the JSON is built before the clock and parsed inside the timed call | `apply_changes(conn, dict, …)` on one open connection; no JSON parse | Same files, same clock, same `proc_pid_rusage` footprint call, both in a Python process. Small asymmetry: the library's time holds a JSON parse of about 4 MB per slice that the comparator does not do (R14). The index-size column is not like with like (R1). |

**The request on a word in over 10 % of files** (786 us against 88,148 us at 100,000 files). I looked for a query a reasonable FTS5 user would write that returns the same answer faster, on a synthetic index of 120,000 passages of 150 invented words with one word in 18,084 passages, committed in batches of 4,000 rows as the comparator commits (p50 of 15, microseconds):

| Query | one word (18,084 matches) | two words | a rare word | Same ids in the same order as the committed query |
| --- | ---: | ---: | ---: | --- |
| committed: `ORDER BY bm25(passages), rowid LIMIT 10`, text selected | 10,992 | 16,323 | 990 | (reference) |
| `ORDER BY rank LIMIT 10` | 12,365 | 17,750 | 1,045 | yes |
| `ORDER BY bm25(passages) LIMIT 10` (no tie-break) | 10,953 | 15,436 | 983 | yes |
| ids and scores only (`SELECT rowid, bm25(…)`) | 11,382 | 15,407 | 948 | (ids) |

None is faster: SQLite does not fetch the text of every match here, and the cost is FTS5 scoring every matching passage. Python works on ten rows only. So I found **no fairer query** (no High finding on this point). Two settings did move it: `INSERT INTO passages(passages) VALUES('optimize')` (segments merged) took the one-word query from 14,120 to 10,918 us and the rare word from 1,007 to 651 us in a second run; `PRAGMA mmap_size=268435456` took the one-word query from 12,136 to 4,875 us, and its system time over 20 queries from 80 ms to 0 (a larger `cache_size` changed nothing: 12,148 us). In the committed cell the session process spent 6,920 ms of system time and 11,121 ms of user time over 200 requests. These are tunings, which ruling 5 rules out of the measured configuration, so this is R5 (say it), not a fault.

**Is the engine helped anywhere?** I found no warm cache the comparator lacks: both get `read_tree` on the source before builds and on the copied index before updates, one unmeasured request before every request cell, and the same client. The start cost is subtracted on both sides from the same kind of cell. The one place a side is helped is a cold engine cell that makes the comparator look better (R2), and the slices' directory size that makes the comparator look better (R1).

**The query semantics** (ruling 18, against the engine): `queryTraced` tokenizes with `analyzer_v2.tokenize`, `resolveTokensTraced` drops words no passage holds, and `SparseScorer` sums the words' BM25 parts over every passage that holds any of them, so "any word" is right, a quote is punctuation, punctuation separates. `request_words` restates `tokenize` (letters and digits L*/N* start a word; Mn/Mc and a ZWJ or ZWNJ followed by a letter, digit or mark continue it; variation selectors dropped; NFC first) and I found no difference in the rules. The engine has no stop words (none in `zig/src`), and neither has `unicode61`. Differences that change what is found, beyond the three named features: `unicode61` removes diacritics (named), treats marks as separators (named for Tamil; the same holds for every Indic script), treats private-use characters as word characters where the engine does not, and folds case by its own table where the engine uses simple case folding (Python's `casefold` is full folding, used only to drop repeated words); the engine's fold groups also include verb forms (`fold-groups-v2` and on). None of these besides Tamil and diacritics is likely to matter on these folders; not measured.

## 2. Python as the comparator's host

The document separates the start (§4, every one-process cell with and without it) and names Python's work in a session (§8, §13). That is enough for the session rows: my probe puts the comparator's in-process work on a no-hit request at 18.7 us, of which the SQL statement is 11.1 us, against 27.6 to 36.7 us measured at the client in the "word in no file" rows, so Python's fixed share inside the process is under 10 us per request and matters only in the bands where the comparator's figure is under about 100 us. It is not enough for the rows where Python dominates the timed child, and the document does not say so at those rows (R3): the build (Python cut 79.4 of 111.7 ms inside at 1,000 files, 10,457 of 14,951 ms at 100,000; SQLite is the larger part only at the heavy folder, 1,882 against 1,058), every update from the folder (Python's walk, read and cut are 84 % to 95 % of the time inside the child on the rows with nothing, one file or one rename changed, and 61 % to 83 % on the 1 % rows; SQLite is under 4 ms on a one-file change), and the one-file change lists in a new process (the first import of the splitter, 33 to 38 ms, stays inside "minus start"). The clocks are in `results.json` for every such cell; only §3.1 prints them, and only for builds.

## 3. The same passages and the same answer

`passages_check` by the reader (`check_by_reader`) compares, for every passage, the id, path, first and last line and the whole text, and both counts: it cannot pass when passages differ. By `serve` (`check_by_serve`, used at the heavy folder) it compares the count from `list_sources` and, for every comparator id, `read_chunk`'s path, lines and content: it cannot pass when a text differs either, but no test shows that (the planted fault A survived, R6), and a comparator that held one passage twice and lacked another would pass it (R9; the reader way catches that). The check runs once per build cell on the last run's index (ruling 28), outside the timed runs, in a child whose peak is recorded (934.6 MB at 100,000 files). The answer's fields are the engine's (`chunk_id`, `citation`, `content`, a score) plus `match`; the engine's answer carries more, and §8 shows the response sizes.

## 4. What each returns

The overlap tables and the scorer's counts are given without a conclusion, with the three named features, and §13 says the counts are "not a measure of which ranking is right". The scorer is run the same way for both: I read what `text_search_score.py` runs (`index … --filename-index`, `list-files`, `evidence`, `search … --evidence`) and reads (`results[*].citation`, `content`, the envelope's length); the comparator answers the same four shapes, ignores `--search-field` and `--filename-index`, and its smaller envelope helps it only on "complete within 4,096 bytes", which the document says. The 97/71, 130/76 and every other count in §10's scorer table are those of `text-search-scores.json` (`index/content/*`). The local-context scorer's exclusion (ruling 29) is sound: it needs `apply`, `scan`, scope keys and the engine's coverage line, and answering them would be emulating the engine.

Two things in §10 are wrong or missing (R4). The `tamil-latin` band holds **no Tamil script**: all ten questions are Latin transliterations (`fixtures/text-search/judgments.json`, ids `tam-01` to `tam-10`), and their files are mostly Latin-named (`paati/rasam.md`); so "the engine keeps Tamil words whole; `unicode61` cuts them at their marks" does not describe that band, and the comparator's 8 empty answers there are not fragment matches. And the judged-text corpus does hold Tamil script (7 of 270 files, 966 Tamil characters, generated by `gen_text_search_corpus.py`), so the second builder's "the judged-text folder holds no Tamil" is not right, and §3's "(judged-local only)" for the variant contradicts §10, where the variant is run on the text questions. A reader also needs where the comparator's 44 empty answers fall (from `overlap.json`): `misspelt` 12 of 12, `word-form` 10 of 13, `tamil-latin` 8 of 10, `filename` 4 of 12, five other bands 10 together; that places most of the gap in the bands of fuzzy expansions, fold groups and the title field, as measured facts, with no verdict.

## 5. The code

`scripts/fts5_comparator.py`. SQL is parameterised everywhere; the only formatted SQL is a `PRAGMA synchronous` and the tokenizer clause, both from fixed dictionaries; table names are fixed. The `MATCH` expression is built from words that hold only letters, digits, marks and joiners, each in double quotes with quotes doubled, so no request text is FTS5 syntax (tested). Transactions: one per update, a commit every 2,000 files in a build, `ROLLBACK` on a failed request in `serve`, the checkpoint after every commit. Error paths: a malformed request line ends the `serve` process with a traceback instead of an error answer (tried: `not json`), and `top_k` of 0 or less becomes `LIMIT -1` and returns every match (tried: `-1`); the harness sends neither (R7). File handling: the walk restates `core._walk`'s rules rather than calling it (the passage check guards it on these folders); symlinked files are followed, symlinked directories are not (`rglob` on 3.9); a file changed between its `stat` and its read is stored with the old `stat` and read again at the next rescan (safe); unreadable and over-limit files keep no passages. A database half-written by a killed build is taken as ready by `Fts5Adapter.ready` (the file exists) and used by later update and request cells without a check, where the engine's `ready` waits for `MANIFEST` (R8). `close_index` removes `-shm` unconditionally, which is safe only while one process has the database open; the harness never opens two at once. Resources: connections are closed in `finally`; the in-memory `search` command leaves its connection to the process's exit.

The harness's diff. The seam is clean: every `searchd` command line is in `SearchdAdapter`, and the commands are the old ones (I compared each removed `run_child` line with its adapter method). Nothing full-size-only changed: `reduced_to_three`, `cap_requests` and the sampling cells' paths are untouched, and `--list` of this harness and of `main`'s print the same cells, 208 full and 204 `--quick` (385 with the four engines). `Mutation`'s new skip of unreadable files can only change cells on a folder with unreadable files; the only generator that makes them is the local-context one, and S7-T3 has no update cell on that folder. `slices_shape.py` measures the three ways with the same files, clock and footprint call, and drives the library by directory as the Dart binding does (`ss_apply_changes(dirPtr, changesPtr, optsPtr)`), with no options, so `keep_generations` is off (R1).

## 6. The tests

The 20 tests hold: the passage a hand-made request names is found; the request is cut as the engine cuts it and FTS5 syntax is text; an over-limit file is left out; the Tamil variant finds a Tamil word; the sync settings are recorded; a delete, a rename and a change are honoured by a rescan, and a change list gives the answers of a fresh build; the session answers, applies and refuses an unknown method; a session past its limit is killed; the comparator's slices child writes every file; the passages equal the engine's by both ways and made-different passages are found; a build whose passages differ is an error; `--quick` with all four engines gives every cell its statistics, label and engine, and a rerun starts no child; Tamil notes are on the judged-local cells.

Planted in a detached worktree under my scratch (fresh run first: OK). **A:** `check_by_serve` compares path and lines but not the text: **56 tests, OK** (not held: the made-different test also deletes a file's passages, which the count catches). **B:** the engine's `applyserve-open` session skips its first search (ruling 27's shape gone): **56 tests, OK** (not held: no test runs an `applyserve-open` cell or reads `unmeasured_first_request_ms`). Other properties with no test: a same-size change caught by its modification time; the `serve` loop on a malformed line; `Fts5Adapter.ready` on a half-written database; `request_words` against the engine's own tokenizer on the same strings (the expectations are hand-written). No test asserts a time; one asserts a size loosely (`bytes_written_to_index_dir` p50 greater than 0 for the comparator's update cells), which is a presence check more than a size. CI: `checks.yml` runs `discover -s tests` in three Linux jobs with Python 3.11; in the Zig-less job the six tests that need `searchd` skip on `SEARCH_SIMPLI_NO_ZIG`, as the repository's other engine tests do, and they run in `native-linux` and `native-linux-release`. Without FTS5 every `WithFts5` test fails with a message naming it (no skip). Not checked: the GitHub run of the branch head.

## 7. The document

Numbers: 35 figures across §3.1, §4 to §10 looked up in the evidence (builds, peaks, index and storage bytes, updates, change lists, session writes, requests, session peaks, slices, overlap, scorer): **all 35 found**, to the printed precision. Ratios: 16 recomputed from the cells; 15 equal at two significant figures; the 16th, 112 (§8, 100,000 files, over 10 %), is printed with three, as is 149 in the next row, against the stated two (R13). The scorer table's 16 counts equal `text-search-scores.json`. The relative links resolve.

Words: no sentence says which engine is better, sets a target or recommends, and I found no adjective on a number. "What stands out" is a list of facts with cells and has items on both sides; it leaves out some where the engine does less (the build's storage written, 166.9 against 878.3 MB at 100,000 files; every small-folder update and change list) and it carries the two items R1 and R2 correct. Present and needed: the machine loaded, with the load range; one configuration, not tuned; the engine's commit and S6-T35; what has no counterpart. Missing or too weak: what load does to p95 in particular (the p95 of the comparator's session phrase row at 10,000 files is 4,700 us against a p50 of 98.9 us, the kind of tail an interfering process gives); the measured `update/heavy/one-large` pair (899.7 ms against 685.0 ms) is not in §6 and is not said to be left out (R12); "peak memory does not depend on that load" is asserted, not shown, on a machine with 19 of its 20 GB of swap in use (R15).

## 8. Hygiene and rules

`check_no_home_paths.py` prints nothing; `check_layers.py` OK (712 tests listed); `check_requirements.py` OK; the trailing-space grep prints nothing; nothing under `zig/`, `bindings/`, `contracts/` or `fixtures/` changed; no home path, user name or machine name in the diff or in the evidence's JSON (the model identifier `Mac17,9` is in `environment.json`, as in S7-T3's). The tests: 56, OK. Evidence size: 3,812,292 bytes are added under `docs/evidence/s7-t4/` against 496 KB for all of S7-T3's evidence. `results.json` (2,458,165 bytes) is the harness's full file with every run's record (1.1 MB of it is `runs`), where the harness's own `cell_summary` is "the summary the committed evidence keeps" and S7-T3 committed that form (282 KB compact for 203 cells); `builder2/overlap.json` and `overlap.md` are byte-for-byte copies of the top-level ones; `results.json` gzips to 222,037 bytes. Ruling 34 keeps the second builder's folder, so the copies are by ruling; the full `results.json` is not (R10).

## 9. What the maintainer can and cannot take from it

These tables can support:
- That the engine rewrites a whole generation for every write, including a rescan that finds nothing: storage written per one-file change is 166.9 MB at 100,000 files against 0.3 MB, and a session write takes 565 ms against 2.35 ms. This follows from the design, not from the machine.
- That the engine's build holds the index in memory: a peak of 1,423.3 MB at 100,000 files against 95.7 MB, and of 1,318.5 MB at the heavy folder.
- That the engine's open index is held in memory (session peak 356.5 MB at 100,000 files, 277.2 MB at the heavy folder) and answers common-word requests in under a millisecond, where FTS5 in this configuration scores every match from storage (88,148 us).
- That with the library's default `keep_generations` the consumer application's directory keeps every generation: 633,781,005 bytes after twelve slices, whose last generation is 97,439,090 bytes.
- That the two indexes are within about 10 % of each other in bytes (one generation against one database).
- That the two return different passages for the same requests (74.5 % of the engine's first ten ids shared on the 181 questions), and that the gap in the scorer's counts is concentrated in the bands of the engine's three extra features.

They cannot support:
- Any time as the machine's normal one: every cell is `loaded`, p95 more than p50, and the restart rerun is owed.
- FTS5's own cost where Python's is the larger part (builds below the heavy folder, every update from the folder, the small change lists): those columns are "FTS5 driven from Python with the repository's Python splitter".
- FTS5 as it could be configured: one configuration, default page cache, `mmap_size` 0, no `optimize`; a single pragma moved a common-word request 2.5 times in my probe.
- A ranking verdict: the overlap and the scorer measure what each returns with different features, and the Tamil and transliteration bands are not tokenizer effects alone.
- The engine's session memory and open time after S6-T35.

Decisions that belong to the maintainer: whether a labelled second FTS5 configuration (for example `mmap_size`, or `optimize` after a build) is worth one more variant (ruling 5 allows one and this run used it for "no sync"); whether the consumer application sets `keep_generations` (not checked here), which decides which slices column describes the phone; whether the whole-generation write is acceptable at the sizes the application reaches; and whether the run on a restarted machine is needed before any of this informs a design decision.

## Findings

**R1 (High). The slices' "index" sizes compare twelve retained generations with one database.** `ss_apply_changes` is called with no options, so `keep_generations` is off (opt-in, `zig/include/search_simpli.h`) and the directory keeps every generation: after slice 2 it is 24,604,067 bytes against two slice writes of 8,246,362 and 16,358,445; after slice 12 it is 633,781,005 bytes, where the slice's own write (the live generation) is 97,439,090 bytes. §9's "index directory bytes" column and its ratio (0.18 at slice 12), and §12's bullet "the index was 633,781,005, 633,781,005 and 113,373,184 bytes", read as the engine's index being 5.6 times the comparator's; the live generation is 0.86 times it. **Close:** say in §9 and §12 that the engine's directory holds every generation because pruning is opt-in, and give the live generation's bytes beside the directory's (`per_slice[*].index_dir_changed_bytes` of the engine's cells, already in `results.json`), with the ratio on the live figure. Before the merge.

**R2 (Medium). A cold engine cell is a headline line.** `update/f100000/nothing` is NOT WARM (a median of 324.5 MB read against a 166.9 MB index); its five runs are 6,335, 5,842, 5,917, 2,989 and 2,098 ms with 328, 327, 324, 71 and 2 MB read, so the last two, warm, are near the one-file change's 2,146 ms. §6 prints 5,842 against 1,512 (ratio 0.26) with no mark, and §12 lists it among what stands out; §2's note on the four NOT WARM cells is the only warning. **Close:** mark the four NOT WARM cells in their rows and drop or qualify the §12 bullet (or rerun the cell). Before the merge.

**R3 (Medium). Python's share is not said at the rows it dominates.** The comparator's own clocks, in `results.json` for every build and update cell: Python's cut is 10,457 of 14,951 ms inside the build at 100,000 files and 79.4 of 111.7 ms at 1,000; Python's walk, read and cut are 1,397 of 1,475 ms inside the one-file rescan at 100,000 files (SQLite 3.5 ms) and 162 of 178 ms at 10,000; the first import of the splitter is 33 to 38 ms of each one-file change list and stays inside "minus start" (judged-text: 37.8 of 41.2 ms inside, SQLite 1.2 ms). §5 and §6 give "ratio without start" columns a reader will take as the engines' work. **Close:** print the two clocks beside the comparator's column in §5 and §6 (or one sentence per table naming the share), and say that "minus start" does not remove the splitter's import. Before the merge.

**R4 (Medium). The Tamil band is misdescribed.** The `tamil-latin` questions hold no Tamil script (all ten are Latin), so §1's "the Tamil band of the judged-text questions" as a table that "holds a Tamil request" and §10's "the engine keeps Tamil words whole; `unicode61` cuts them at their marks" do not describe it; the judged-text corpus does hold Tamil script (7 of 270 files), contrary to the second builder's Report; §3 says the variant is judged-local only while §10 runs it on the text questions. **Close:** reword those sentences; give the comparator's empty answers per band (`misspelt` 12 of 12, `word-form` 10 of 13, `tamil-latin` 8 of 10, `filename` 4 of 12) as counts beside the overlap table; correct the Report's sentence. Before the merge.

**R5 (Medium). The session's time and memory are one trade in one configuration, and the document separates them.** The engine answers from an index held in memory (session peak 356.5 MB at 100,000 files); the comparator reads through system calls with a 2,000-page cache and `mmap_size` 0 (its session spent 6,920 ms of system time on 200 requests in `fts5/answer/f100000/serve-search_knowledge/in-over-10pct`). On a synthetic probe `mmap_size` cut a one-word request over 18,084 matches from 12,136 to 4,875 us; no rewritten query was faster (section 1). **Close:** one sentence beside §8 and in §13 naming the comparator's cache and `mmap` settings as not tried and pointing at the session-memory column; a labelled variant is the maintainer's decision. The sentence before the merge; a variant may follow.

**R6 (Low). Two properties have no test.** Planted faults A (the `serve` check ignores text) and B (the engine's same-shape session write skips its first search) both left 56 tests passing. **Close:** a made-different test that changes text only and runs the `serve` way; a quick-run assertion that `applyserve-open/*` carries `unmeasured_first_request_ms`. May follow.

**R7 (Low). The comparator's `serve` dies on a malformed line and accepts `top_k` of 0 or less as no limit.** Tried by hand; the harness sends neither. **Close:** parse inside the `try` and answer a parse error; clamp `top_k` to 1..100 as the engine's `parseSearch` does. May follow.

**R8 (Low). A half-written comparator database counts as ready.** `Fts5Adapter.ready` tests that the file exists; a build killed by its time limit leaves a valid, partial database (commits every 2,000 files) that a later command's `ensure_index` would use without the passage check. **Close:** write a completion row in the build's last transaction and test it in `ready`, or check on reuse. May follow.

**R9 (Low). The `serve` way of the passage check cannot see a duplicate paired with a missing passage.** It compares counts and each comparator row, not sets. **Close:** count distinct ids. May follow.

**R10 (Low). The evidence is larger than the convention.** 3.8 MB added; the full `results.json` (2.46 MB, 1.1 MB of it per-run records) where the harness's `cell_summary` names the summary as what committed evidence keeps; the bytes are already in the branch's history. **Close:** commit `results-summary.json`'s form in future tasks (or here, if the document's numbers resolve from it). May follow.

**R11 (Low). §8's judged-local session row compares a scoped request with an unscoped one.** The engine is sent `scorer.tool_call` with `path_prefix`, `kind` and times; the comparator the query alone; only §10 says it. **Close:** a note at the row. May follow.

**R12 (Low). A measured pair is left out without a word.** `update/heavy/one-large`: 899.7 ms against 685.0 ms (both warm). **Close:** a row in §6 or a line saying why not. May follow.

**R13 (Low). Ratios where the document says the figures are not comparable, and two ratios with three figures.** The "bytes written to the index directory" ratios (1.1 throughout) sit next to the comparable storage column; §8 prints 112 and 149 against the stated two significant figures. **Close:** "not comparable" in place of that ratio; 110 and 150. May follow.

**R14 (Low). The slices' write time holds a JSON parse for the library only, and no Python/SQLite split for the comparator.** **Close:** say so under §9; keep the comparator's `Clocks` in each slice row. May follow.

**R15 (Low). "Peak memory does not depend on that load" is not shown.** On a machine with 19 of 20 GB of swap in use the resident set can be held down by compression. **Close:** "not checked", or the footprint beside the resident set. May follow.

## Not checked

- The validator's reruns and its recomputation of every number (not available to me); I checked 35 numbers and 16 ratios.
- The GitHub `checks` run of the branch head.
- Any full-size cell, any timing of either engine on the harness's folders (I ran no harness cell; my probes are on a synthetic index and are not the comparator's folders).
- Whether the consumer application sets `keep_generations`, and how the application holds its handle around writes.
- Whether Apple's SQLite replaces a plain sync with a barrier call; SQLite's directory sync behaviour is from my reading of how SQLite works, not tried.
- The engine's `evidence` command's content windows against the comparator's whole passages in the scorer (the passage-byte means differ; not traced).
- The whole Python suite as CI runs it; the Zig tests (nothing under `zig/` changed).
- The table writer's output (`tables.md`) against the document beyond the numbers above.

## Second look (reviewer, 7 Dec 2026, at `91371d38`)

**May merge with follow-ups:** S1 to S6 below, all Low and all wording or hygiene. The two that bear on what the document asserts are S1, a cause given for one NOT WARM cell that the retake does not show, and S2, "most" said of Python's share where two rows show less than half. Neither changes a number.

I checked the rework only: `git diff bbe82f16..91371d38` read in full, the evidence JSON by its shape, and small runs. I took no harness cell.

### The items of the brief

1. **Slices with `keep_generations` 2 (R1, ruling 37).**
   - The new cells pass `{"keep_generations": 2}` as the options of every `ss_apply_changes`. The twelfth slice's directory is 186,843,128 bytes against 633,781,005 with every generation kept, so the option took effect.
   - The disk table has newest generation, directory and the comparator's database for each way. Its one ratio is database over newest generation (1.2), and the text says no ratio is printed between a directory and a database.
   - The library's default and the application's 2 are said at the head of section 9.
   - `slices_shape.py` now times the same span for all three ways. The library is handed the request bytes inside the clock. The comparator runs `json.loads(payload)` inside its clock. The options bytes are built before the clock for both.
2. **The NOT WARM marks (R2, ruling 38).**
   - Every citation of the four cells carries the mark, in tables, in section 12 and in section 13. The one bare `build/f100000` is the sentence that defines the four.
   - Section 12 lists the engine's runs and reads for both takes and gives the comparator's warm retake (1,522 ms).
   - Section 2 states the retake's reads: 331.4 to 335.3 MB on every run against a 166.9 MB index. The tables keep the first run's cell with its mark.
   - That is fair to both, with one exception, S1. Section 2's line 69 still says the folder and its index "did not stay in the file cache between runs" for all three 100,000-file cells. The retake does not show that for the engine's update: a constant 331 MB on five runs in a row fits eviction under swap and fits reads the engine always makes.
3. **Python's share (R3, ruling 39).**
   - The build tables carry both clocks at every folder: Python cut and SQLite.
   - The update-from-folder rows carry the share column. The change-list head gives 37.8 of 41.2 ms at judged-text.
   - `fts5/start/splitter` was measured. Section 4 gives 112.6 ms against 76.5 ms for `fts5/start/process` in the same command, an import of 36.1 ms.
   - The splitter is imported by every comparator update, including nothing-changed: `walk_files` calls `core()`. So subtracting the splitter start cell is right on those rows.
   - Residual, S3: the "splitter imported" columns at the two judged folders and the small change lists are remainders of 3 to 14 ms. The start cell's own spread is 13 ms (107 to 120), and section 4 says so, but those rows still print a two-figure ratio.
4. **Tamil and what was not tried (R4, R5, rulings 40, 41).**
   - Sections 1, 3, 10 and 13 now say the `tamil-latin` band holds no Tamil script and give it as counts without a cause. They say the judged-text folder holds Tamil script in 7 of 270 files. The variant's scope is stated the same way in sections 1 and 3.
   - The "What was not tried" paragraph in section 8 and the item in section 13 name the cache, `mmap_size` and `optimize`, with my probe's 12.1 to 4.9 ms marked as unmeasured in the harness.
   - `overlap.md` (the copy in the evidence root and the one in `builder2/` are the same file) says, of `unicode61`, "on Tamil requests it matches fragments". It says "requests of the folder include Tamil ones" only for judged-local. That is a general statement that stays true and does not claim the `tamil-latin` band is Tamil. It is acceptable as evidence of its time and need not change.
5. **`serve`, `ready`, the passage check, the tests (R6 to R9, rulings 42, 43).**
   - `handle` now parses inside its `try`. A non-object line, an unknown method, a failing request and `top_k` below 1 each get an error line, and the session goes on. A new test sends seven lines and checks all of that.
   - `ready` and every `open_index` require the `complete` row, which a build writes last.
   - `check_by_serve` counts distinct ids and duplicates. `equal` needs all of: distinct ids equal to the engine's count, rows equal to the engine's count, and no missing, differing or duplicate passage.
   - I re-planted both faults in a detached scratch worktree, since removed:
     - **A** (`check_by_serve` ignores the text) fails `test_the_serve_way_finds_a_passage_whose_text_alone_differs`.
     - **B** (the engine's same-shape session write skips its search) fails `test_quick_run_both_engines_and_a_rerun_starts_no_child` with `0.0 not greater than 0 : applyserve-open/f10000/one-small`.
     - Each plant gave 60 tests, 1 failure. With no plant: **Ran 60 tests, OK** (18.0 s, peak 125 MB), with the `searchd` whose sha256 is the evidence's.
   - A note, not a finding: `is_complete` closes through `close_index`, which removes `-shm`. That is harmless where the harness calls it (`ensure_index`, before a build, with no other connection open). It would not be harmless beside a live session.
6. **Ratios, the split row, `one-large`, peaks, evidence (R10 to R15, V1 to V5, rulings 44 to 46).**
   - Ratios are given to two figures with 110 and 150. "n/c" appears in the directory-bytes columns and the split judged-local session rows, which are given apart.
   - The `update/heavy/one-large` pair is in both section 6 tables and in section 12.
   - "How the peaks were read" names `wait4`'s `ru_maxrss` and `proc_pid_rusage`. It says that swapping may hold a resident set down and that how much is not shown.
   - The evidence directory is 1,683,811 bytes, as the rework says, with `results.json` in summary form.
   - I looked up 23 numbers and recomputed 11 ratios from `results.json`, `rework1/results.json` and `not-warm-runs.json`. Thirteen numbers and five ratios are from the new section 9 tables, the splitter cell, the `one-large` pair and the retake. All agree at the precision printed.
7. **The document from the top.**
   - I found no target and no recommendation. Apart from the opening disclaimer, I found no sentence saying which engine is better.
   - One adjective on a number remains, S4: "both are far below the engine's figures" in the note on the session-write table (section 6).
   - Two sentences the tables now contradict: S2, and S5, the newest-generation wording.
8. **Checks.**
   - `check_no_home_paths` printed nothing (exit 0). `check_layers` OK. `check_requirements` OK. The two modules ran 60 tests, OK.
   - Nothing under `zig/`, `bindings/`, `contracts/` or `fixtures/` differs from `origin/main`.
   - `git diff --check` flags one blank line at the end of `commands.md` (S6).
   - The rework commit ends with one trailer.
   - `pgrep -l searchd` printed nothing after my runs.

### R1 to R15

| finding | status | by |
| --- | --- | --- |
| R1 slices directory | closed | `-keep2` cells; three-column disk table; no directory-to-database ratio |
| R2 NOT WARM in "what stands out" | closed (S1 on one clause) | marks everywhere; retake; runs listed |
| R3 Python's share at the rows | closed (S3 on small rows) | two clocks, share column, splitter start cell |
| R4 Tamil statements | closed | sections 1, 3, 10, 13; dated note in the task file |
| R5 untried configuration | closed | section 8 paragraph, section 13 item |
| R6 two untested properties | closed | both plants now fail a test |
| R7 `serve` on bad input | closed | error answer and the session goes on; test |
| R8 `ready` on a partial build | closed | `complete` row checked by `ready` and every open; test |
| R9 duplicates in the `serve` check | closed | distinct ids and duplicates counted; test |
| R10 evidence size | closed | 1,683,811 bytes; summary form; how to make the full form said |
| R11 judged-local session row | closed | split into two rows, n/c |
| R12 `one-large` pair | closed | rows in section 6 and an item in section 12 |
| R13 ratios | closed (S3, S4 adjacent) | two figures; n/c where not comparable |
| R14 slices' clock | closed | same span for the three ways (ruling 45 asked no Python/SQLite split for slices) |
| R15 peaks | closed | the call named; "how much is not shown" |

### New

**S1 (Low). Section 2 gives a cause the retake does not show.** Line 69 says that the folder and its index "did not stay in the file cache between runs" for `build/f100000`, `fts5/build/f100000` and `update/f100000/nothing`. For the engine's update, the retake read 331.4 to 335.3 MB on each of five runs in a row, about twice the index. Nothing in the evidence separates eviction from reads the engine always makes. **Close:** state what was read and drop the cause for that cell, or say "not shown".

**S2 (Low). "Most" is untrue on two rows.** Section 13 says Python's walk, read and cut are "most of the comparator's time inside the child in the build and update cells". The heavy-tailed build's cut is 1,058 of 2,937 ms (36 %), and `update/heavy/one-large`'s share is 41 % (250.5 cut, 313.3 SQLite, 604.6 inside). **Close:** "most, except the heavy-tailed build and the one-large update", or give the range.

**S3 (Low). Ratios on remainders inside the subtracted cell's spread.** The "splitter imported" columns print two-figure ratios on remainders of 3.39 to 13.9 ms:
- the judged-text and judged-local update rows;
- the change-list rows at 3.60, 8.32, 6.65, 12.6 and 13.9 ms.

The subtracted `fts5/start/splitter` spans 107 to 120 ms, and its sibling start cell moved 1.4 ms between commands (75.1 and 76.5). Section 4 says this in general. **Close:** n/c or a mark on those rows.

**S4 (Low). An adjective on a number.** "both are far below the engine's figures" (the session-write note, section 6), against ruling 47. **Close:** give the engine's figures (15.5 to 15.8 ms after one search at judged-local) or drop the clause.

**S5 (Low). "Newest generation" is a little more than the files the write created.** The evidence key is `index_dir_changed_bytes`, and the slices table header says "bytes changed". Slice 12's 97,439,090 plus slice 11's 89,404,786 is 748 bytes more than the two-generation directory (186,843,128). The figure therefore also counts files every write rewrites, presumably `MANIFEST` and state. **Close:** "the files the write created or changed".

**S6 (Low). Hygiene.** `docs/evidence/s7-t4/commands.md` ends with a blank line, which `git diff --check` reports.

### Section 9, final: what the maintainer can and cannot take from this

**The tables support:**
- **The run itself.** What each operation took, held and wrote on this machine, loaded, for one configuration of each side: `searchd` at `5815da0b` before S6-T35, and FTS5 at SQLite's defaults driven from Python with the repository's splitter.
- **Passages.** The comparator indexes the same passages as the engine on all six folders, checked whole.
- **Index size.** The comparator's index is 1.1 times the engine's on all six folders. That does not depend on load.
- **Storage written per update.** The engine writes a whole generation, about its index's size, on every update, including nothing-changed. The comparator writes changed pages: 0.3 MB for one file at 100,000 files against 166.9 MB. Load-independent.
- **The application's shape with `keep_generations` 2.** Per-slice write times, storage written, the newest generation against the database (1.2) and footprints. Every-generation directories (633.8 MB after twelve slices) are given apart.
- **What each returns.** Overlap counts and the text scorer's counts, as what each returns. They are not a ruling on which ranking is right.

**The tables do not support:**
- Any figure for a quiet machine. All 290 cells are `loaded`, and the run on a restarted machine is owed.
- Any time from the four NOT WARM cells as a warm time.
- The engine's start and session-memory figures after S6-T35.
- FTS5's own cost apart from Python, except where the two clocks split it (builds and updates). Session and request times hold Python's `json` work.
- FTS5 tuned: cache size, `mmap_size`, `optimize`. My synthetic probe is a hint, not a measurement.
- Peaks free of swap. They are resident sets read while 19 of 20 GB of swap was in use.
- The tokenizer on Tamil-script questions in the text set. The `tamil-latin` band is transliteration.
- Comparator quality on the local-context scorer. It cannot take the comparator.
- Why the engine read about 331 MB on every nothing-changed update at 100,000 files.
- The "splitter imported" ratios on the small folders' rows (S3).
- The phone. Every figure is macOS.

**The questions that are his:**
1. Whether and when the run on a restarted machine is taken, and whether it waits for S6-T35 so that the engine's start and session cells are taken once.
2. Whether a second FTS5 configuration is measured (cache, `mmap_size`, `optimize`), or the comparison stays at the defaults.
3. Whether the engine's behaviour on a nothing-changed update at 100,000 files is looked into, as an engine question: about 331 MB read on every retake run, and a whole 166.9 MB generation written.
4. Whether the library's default of keeping every generation stays, given 633.8 MB against 186.8 MB after twelve slices, or remains for the caller to set.
5. Whether the Python share is acceptable for what he wants the comparison to inform, or whether a comparator outside Python is a task of its own.
6. Whether a local-context scorer for the comparator is wanted, at the cost of copying the engine's command surface.
7. What, if anything, this comparison is to decide. The document makes no recommendation by design.
8. Whether S1 to S6 land before the merge or follow it.

### Not checked (second look)

- Any harness cell. The rework's new cells and the retake were not re-taken. Their numbers were checked only against the committed JSON.
- The whole Python suite (the rework reports Ran 937, OK) and the GitHub checks of the branch head.
- `tables.md` against the document beyond the numbers above.
- Whether the consumer application passes `keep_generations` 2 (stated by ruling 37; I did not read the application).
- The dated notes under the second builder's report beyond reading them in the diff.
