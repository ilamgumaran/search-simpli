# S7-T3a: the index size budget script reads today's index, and a test keeps it so

**State:** merged 7 Dec 2026 (built, one Opus review: PASS WITH FINDINGS; rework 1 under rulings 6 to 13; filed from `main` at `1b98fe64`) · **Depends on:** nothing ([S7-T3](S7-T3.md)'s harness calls the script and records its failure until this is merged) · **Size:** S · **Builder:** Sonnet 5.5 · **Validator and reviewer:** one Opus 5.5 look (documents and a script; no engine code)

## Why

`scripts/index_size_budget.py` ([S6-T3](S6-T3.md)) splits an index directory
into its parts, so every byte is accounted for. It stops on every index the
engine writes today with `documents-1.hybseg: payload length mismatch`: it
reads the documents record and the source section as they were, and the
engine has since moved both on. The script has no test and no CI step, so
nothing noticed. The measured baseline therefore reports an index's size by
file only.

## What

### Rulings (orchestrator, 7 Dec 2026)

1. The script reads every section the engine writes at `main`, by the format
   documents under `docs/` (name each document and version you used); where a
   format document is itself behind the code, say so and list it (do not
   rewrite format documents here beyond a note of what is missing).
2. `budget` still refuses when a file's parts do not sum to its size.
3. A test (`tests/test_index_size_budget.py`, run by CI as the others are)
   builds an index with the built `searchd` from a small generated folder,
   with and without the file-name index, after a full build and after an
   update, and asserts the script accounts for every byte of every file; it
   is skipped, as the repository's other engine tests are, when no engine can
   be built. Shown failing on `main`'s script first.
4. The measured baseline's harness needs no change to pick the split up
   (check that; if it does, say what).
5. No engine code changes.

### Rulings 6 to 13 (orchestrator, 7 Dec 2026, after the review)

6. **R1: `candidates` and `duplication` never print savings a file does not have.** On an index whose lexical file is `HYBLEX03` or `HYBLEX04` they refuse with the same clear message as for an index that stores text once (they measure remedies those formats already contain), whatever the source section's version. Test on the committed reference index the reviewer names (`index-v3-s6t4`) and on an engine-built one.
7. **R2, R3, R4, R9: every input it cannot read is refused in one line naming the file, never accepted and never a traceback.** An unknown magic in any section, the state section included; the source section's line maps are walked record by record so the boundary with the residual is checked, not taken from the header; a state header whose payload length disagrees with the file; an empty directory, a directory with no `MANIFEST`, and a `MANIFEST` with no section files (each its own message); `codec-blocks` on an index with no source section. Tests for each.
8. **R5:** documents records v1 and v2 are not claimed as readable unless they are read correctly: either read them with the widths the engine's decoder uses (12 and 24 bytes, the reviewer says: check the decoder) with a test on a hand-built record, or refuse them by name. Say which you chose.
9. **R7: generations are said.** `budget`'s output gives each file its generation (or none for the unnumbered files), a total per generation, the directory's total, and the generation `MANIFEST` binds. The other commands decode the generation the manifest binds, not the highest-numbered one present, and say which. A complete generation that no manifest binds is listed and marked as not bound. Test on an updated index (two generations) and on one where a newer generation's section files exist without a manifest naming them (copy and rename files in the test's temporary directory).
10. **R6: the test checks values, not only sums.** On a small folder the test writes itself, it counts independently and asserts: the chunk text bytes, the number of records, the path bytes, the section-path bytes of a Markdown file, the number of terms and postings (from the engine's own report or a count the test makes), the source section's digest bytes and line-map bytes, the state section's bytes per file. The reviewer's four plants that passed (section-path bytes moved into chunk text with the sum kept; the sum check removed; the newest-generation pick reverted to name order; the state's referring records given the wrong part name) each fail a test: apply each and record the failing test.
11. **The harness prints what it holds.** `scripts/measured_baseline.py`'s tables gain one table of index size by section per build cell (file, bytes, share), from the split it already stores; `--quick` shows it. No cell of the committed S7-T3 evidence is retaken; `docs/measured-baseline.md` section 9's "not measured" line and section 11's S7-T3a item are replaced by: "**Index size by section**: measured since S7-T3a: each build cell's JSON (`index_size_budget`) holds every file of the index split into named parts that sum to its size (`scripts/index_size_budget.py budget`); the S7-T3 numbers in section 6 were taken before it, so the split of the six folders is in the rerun.", and the split of the 10,000-file index you measured is added there as one small table, labelled as taken in S7-T3a outside the cell run.
12. **Not done here:** splitting `MANIFEST` and the profile section into parts (they stay one part each; say so in the script's header).
13. **Then** "### Rework 1" in the Report: per ruling what changed; the four plants' failing tests; `budget`'s new output on a two-generation index (a short excerpt); old against new on the committed reference indexes again (what differs now and why: the generation fields will); the test's run time with and without an engine.

## Standing rules

As [S7-T3](S7-T3.md).

## Report (builder fills in)

Builder: Sonnet 5.5, 7 Dec 2026, from `main` at `3abc574b`. Files changed: `scripts/index_size_budget.py`, the new
`tests/test_index_size_budget.py`, this file. Nothing under `zig/`, `bindings/`, `contracts/` or `fixtures/`.

### The reproduction

`searchd` built with `zig build -Doptimize=ReleaseFast`. An invented folder of six files (two Markdown, one with a
BOM, a CR LF file, an empty file, a text file, a Python file) was indexed into one directory with and without
`--filename-index` (`searchd index <folder> --out <dir> [--filename-index]`; the option is accepted by `index` but
the usage text for `index` does not list it, see "Unclear"), then one file was changed and `index --update` was run
(generation 2, generation 1 kept beside it). Files each directory held:

- without: `documents-N.hybseg`, `lexical-N.hyblex`, `source-N.hybsrc`, `state-N.hybstate`, `profile-N.hybprf`
  (N = 1, 2), `MANIFEST`, `INDEX-STATE.json`, `WRITER.LOCK` (0 bytes);
- with: those and `filenames-N.hybseg`, `filename-lexical-N.hyblex`.

On every one of them `index_size_budget.py budget <dir>` printed `documents-1.hybseg: payload length mismatch` and
exited 1. It would have stopped next on more than that one section (see below).

### Layouts, and where each came from

Every layout was taken from a current format document; no document had to be replaced by the Zig writer. Each parser
ends on the section's last byte exactly (the script refuses otherwise), and the engine's own counts agree (the
update report's documents, terms and postings equal the lexical section's counts here).

| File | Magic and version the engine writes now | Layout read from | Script before |
| --- | --- | --- | --- |
| `documents-N.hybseg` | `HYBSEG01`, record v5 | `docs/documents-v5-source-v2-format.md` (56-byte header, file table, varint records) | read v3 and v4 only: failed |
| `filenames-N.hybseg` | `HYBSEG01`, record v6 | `docs/filename-catalog-format-v6.md` (v3's record with id and text lengths 0) | v4 branch would have misread v6 (it took any version of 4 or more as v4) |
| `lexical-N.hyblex` | `HYBLEX04` | `docs/lexical-segment-format-v4.md` (88-byte header; sections 1 to 4 as `lexical-segment-format-v3.md`; section 5 one byte per token plus escapes) | read `HYBLEX01` and `02` only |
| `filename-lexical-N.hyblex` | `HYBLEX03` | `docs/lexical-segment-format-v3.md` (varint lengths, front-coded dictionary, gap-coded postings with the tf==1 flag in the low bit) | same |
| `source-N.hybsrc` | `HYBSRC02` | `docs/documents-v5-source-v2-format.md` (48-byte header; per retained file sha256, flags, length, line count, chunk count, recipe; line maps; residual bytes) | `HYBSRC01` only |
| `state-N.hybstate` | `HYBSTA03` | `docs/state-section-format-v3.md` (a 36-byte record that refers to a source record when flags bit 6 is set, else v2's 76 bytes) | `HYBSTA01` (one part) and `HYBSTA02`; any other magic was one part named "unknown" |
| `MANIFEST` (`HYBMAN02`), `profile-N.hybprf` (`HYBPRF01`), `INDEX-STATE.json`, `WRITER.LOCK` | | not split: one part, "whole file" (as before) | same |

Older formats kept (the code for each is a branch of the same parser): documents record v3 and v4, catalog record v3,
`HYBLEX01`, `02`, `03`, `HYBSRC01`, `HYBSTA01`, `HYBSTA02`. Cost: a few lines each. They are tested on the six
committed reference indexes under `tests/fixtures/` (the 98c4a2b, 292cb568, v3-s6t4, v5-s6t7, lex4-s6t8 and refs-s6t9
indexes), which between them hold every one of those formats. On `index-292cb568`, `index-98c4a2b` and
`import-filename-98c4a2b` the new script's `budget` and `duplication` output equals the old script's byte for byte,
except that the state section of `index-98c4a2b` now also lists a zero part ("referring to a source record") and a
zero count. `MANIFEST` and the profile section stay whole-file parts: neither is a section whose split was asked for,
and the harness and the 10,000-file table below work by section. Splitting them (the manifest's header and meta, the
profile's records) is a later change if wanted.

Two changes beyond the layouts. (1) `load_index` kept the last file by name for each kind, so with 10 or more
generations `lexical-10` would have sorted before `lexical-2`; it now keeps the highest generation number. The
budget lists every generation's files, as before (the directory's bytes). (2) `duplication`, `candidates` and
`codec-blocks` measure text stored twice (chunk text against the source section's copy of every file, and
prototype re-encodings of it). An index with documents record v5 and `HYBSRC02` stores the text once, so those three
now stop with a message that says so, instead of a payload error; they still run on an index written before S6-T7.
`budget` reads both. The docstring no longer says "one generation".

### Documents that are behind

None, for the layouts the script reads: every parser reached the end of its section exactly on real output
(a 10,000-file index, an updated index, and the committed reference indexes). `docs/manifest-format-v2.md` and
`docs/profile.md` were not read for layout (not split). The one gap found is in the usage text, not a format
document: `searchd`'s help for `index` omits `--filename-index`, which `index` accepts (`zig/src/tests/cli_test.zig`
line 345) and the help for `apply` lists. No document was edited.

### The test and its failure before the fix

`tests/test_index_size_budget.py` (7 tests; two groups). The six committed reference indexes need no engine; the
engine group builds `searchd` as `test_text_search_score.py` does (`SEARCHD_BINARY` names one, `zig` on PATH builds
one, `SEARCH_SIMPLI_NO_ZIG=1` skips that group) and, from an invented folder of twelve files (Markdown with front
matter and sections, a BOM file, an empty file, a blank file, CR LF and lone-CR files, a file with no final newline,
Python, Tamil text, a 160-line file that chunks into overlapping windows), builds an index with and without
`--filename-index`, then updates it (a file changed, one added, one removed), then updates again with nothing
changed. After each build and update it asserts: the script's file list equals the directory's; each file's `bytes`
is its size; each file's parts sum to its size; no part is named "unknown" (the script has always had one such part,
for an unrecognised state magic; no index here reaches it); expected parts exist per kind; and a copy of an index
with one byte appended to one section file makes the script exit non-zero naming that file.

Before the fix (against `main`'s script), 14 failures in 7 tests (13 for the script's fault; the 14th is the test's own mistake, below), for example:

```
AssertionError: 1 != 0 : index-fn: documents-1.hybseg: payload length mismatch      (full build + update, file-name index on)
AssertionError: 1 != 0 : index: documents-1.hybseg: payload length mismatch         (same, file-name index off)
AssertionError: 1 != 0 : index-refs-s6t9: documents-1.hybseg: payload length mismatch
AssertionError: 1 != 0 : index-v3-s6t4: filename-lexical-1.hyblex: not HYBLEX01/02
AssertionError: 1 != 0 : index-lex4-s6t8: documents-1.hybseg: payload length mismatch
Ran 7 tests in 1.346s   FAILED (failures=14)
```

(The 14th: the first version of the test expected a "4 positions" part in the import-json fixture, which has none
(`HYBLEX01`); fixed in the test before the script was changed.) After the fix: `Ran 7 tests ... OK`.

CI discovers tests by `unittest discover -s tests`; no list names test modules. `scripts/check_test_counts.py` is about
the Zig test steps (`check_layers.py --list-tests`); nothing there needs the new file. No new CI step was added: the
module runs in the existing Python job (and skips its engine group in the job that sets `SEARCH_SIMPLI_NO_ZIG=1`).

### The split on a 10,000-file index

`python3 scripts/gen_timing_corpus.py <dir> 10000 240000` (9,000,000 bytes of files), `searchd index --filename-index`
(one generation): 18,422,025 bytes in the directory (17,838,917 without the file-name index). Files and parts (bytes,
share of the file, share of the index; the budget script took about one second):

| File | Bytes | Share of index |
| --- | ---: | ---: |
| documents-1.hybseg | 9,693,600 | 52.62 % |
| lexical-1.hyblex | 6,403,513 | 34.76 % |
| profile-1.hybprf | 830,752 | 4.51 % |
| source-1.hybsrc | 550,063 | 2.99 % |
| filenames-1.hybseg | 490,036 | 2.66 % |
| state-1.hybstate | 360,159 | 1.96 % |
| filename-lexical-1.hyblex | 92,952 | 0.50 % |
| MANIFEST, INDEX-STATE.json, WRITER.LOCK | 856, 94, 0 | 0.00 % |

documents-1 (20,002 chunks, 10,000 files): chunk text 8,902,163 (91.8 % of the file, 48.32 % of the index); section
paths 339,427 (3.5 %); chunk ids 200,020 (2.1 %); text lengths 40,004; path suffix bytes 41,916; header 56; the other
varint fields 10,000 to 20,002 each (about 0.1 to 0.2 % each).

lexical-1 (240,057 terms, 1,250,375 postings, 1,363,423 tokens): postings document gaps 2,298,389 (35.9 % of the
file, 12.48 % of the index); positions first ordinals 1,250,375 (19.5 %, 6.79 %); offsets token bytes 1,363,423
(21.3 %, 7.40 %); dictionary suffix bytes 290,880, and four varints per term 240,057 / 240,057 / 240,114 / 240,114
(3.7 % each); positions later gaps 113,048; term frequencies 86,964; document lengths 20,002; offsets token counts
20,002; header 88.

source-1: sha256 320,000 (58.2 % of the file); line maps 130,009 (23.6 %); residual 30,004 (all 10,000 files
rebuilt, none kept whole); recipe 20,002; text lengths 20,000; flags, line counts, chunk counts 10,000 each; header 48.

state-1: 36-byte records 360,000 (all 10,000 refer to the source section); header and tables 159.

filenames-1 (record v6): paths 210,000; record lengths 200,000; lines 80,000; header 36.

filename-lexical-1: postings 31,744; dictionary suffix bytes 11,114 and four varints per term about 10,000 each;
document lengths 10,000; header 88.

profile-1 and MANIFEST: whole file (not split).

### What the harness prints now

`python3 scripts/measured_baseline.py --searchd <built> --scratch <scratch> --quick` (exit 0; 204 cells, 0 errors).
Its six build cells hold `index_size_budget` with `"available": true` and eight files (documents, lexical, source,
state, profile, MANIFEST, INDEX-STATE.json, WRITER.LOCK), documents split in 18 parts, lexical in 14, source in 10,
state in 9; none holds `"available": false` or a reason. The harness needed no change (ruling 4): it already stores
what `budget` prints and records the failure only when the script exits non-zero. It does not print the split in
`tables.md` (it never did; the JSON cell file holds it). `docs/measured-baseline.md` section 11 still names this
task as the reason the split is "not measured"; I did not edit it (the S7-T3 numbers it describes were taken
before this change), and the orchestrator may want that line updated when this merges.

### Unclear or wrong in the rulings

- Ruling 1 says "by the format documents ... name each document": done in the table above. Nothing needed the
  Zig writers.
- Ruling 3 says "after a full build and after an update": the engine keeps the old generation, so the updated
  directory holds two generations of every file, and `budget` accounts for both (the test asserts that both are
  there). It does not separate "the generation `MANIFEST` binds" from the files kept beside it; the old docstring
  said it read one generation but it never did.
- `searchd`'s usage text for `index` does not list `--filename-index` (accepted; see above).
- `MANIFEST` and the profile section stay unsplit; say if "every section" was meant to include them.

### Rework 1

Rulings 6 to 13, after the review. All done; one thing done differently is marked.

**6 (R1), done.** `duplication`, `candidates` (and `codec-blocks`) refuse an index with a `HYBLEX03` or `HYBLEX04`
lexical file (either the content or the file-name lexical file), whatever the source section's version, with a message that
says why; an index that stores text once keeps its own message. Tests: `index-v3-s6t4` (HYBLEX03 with `HYBSRC01`),
a copy of `index-292cb568` (HYBSRC01) with `index-lex4-s6t8`'s `HYBLEX04` lexical file put in, the three newer reference
indexes, and an engine-built index. `index-292cb568` (`HYBLEX02`, `HYBSRC01`) still runs both.

**7 (R2, R3, R4, R9), done.** Refused in one line naming the file, with no traceback (tests assert both):
an unknown magic in the documents, catalog, lexical, file-name lexical, source and state sections, in `MANIFEST` and
in a profile section (the state section's "unknown" part is gone; `HYBSTA01` JSON stays one part); a state header
whose payload length disagrees with the file; `HYBSRC02` and `HYBSRC01` line maps walked record by record (a
line-map length plus one with the residual or text length minus one is refused); an empty directory ("holds no
files"), a directory with no `MANIFEST`, a `MANIFEST` with no section files ("no section files beside it"), a path that
is not a directory; `codec-blocks` on an index with no source section ("no source section"). The `MANIFEST` is read
for its generation, which is also how a manifest alone is told from an index.

**8 (R5), done: read them.** I checked `segment.zig`'s decoder (`decodeInspected`): v1 has the id, text and vector
lengths (12 bytes), v2 adds the path length and the two line numbers and puts the path length second (24 bytes: id, path,
text, vector, start, end); neither has labels. The script reads them so, with a test on a hand-built record of each.

**9 (R7), done.** `budget` prints, besides `files` (each with `generation`, null for `MANIFEST`, `INDEX-STATE.json`,
`WRITER.LOCK` and anything unnumbered), `generations` (bytes, file count, `complete` = has a documents and a lexical
file, `bound`), `unnumbered_bytes`, `total_bytes` (the directory's) and `manifest_generation` (the N of the documents file
`MANIFEST` names). The other commands decode that generation and print it as `generation`; a manifest that binds a
generation with no documents file is refused. Tests: an updated engine-built index (generations 1 unbound, 2 bound); an
engine-built index with its generation 1 copied to 2 and 10 (both complete, not bound, manifest generation 1, the decoded
generation 1); a fixture with a different valid generation under the numbers 2 and 10 (`duplication` still reports
generation 1 and the data of generation 1).

**10 (R6), done.** On a folder of 20 one-chunk files the test writes itself (`test_the_parts_hold_the_values_counted_independently`):
chunk text = file bytes minus the 20 final newlines, which equal the residual of rebuilt files (and none kept whole);
records 20; the path-suffix bytes by a front coding written in the test; the catalog's path bytes; sha256 bytes 32 x 20;
line-map bytes 3 x 20 (and 40 lines); the state's 36 bytes x 20; terms, postings and tokens counted from the words
written, the first two also equal to the engine's own `--update` report; the dictionary's suffix bytes by a front coding
written in the test; positions first ordinals = postings; offsets token bytes = tokens; document lengths 20. A second test
(`test_the_section_path_bytes_of_a_markdown_file_are_its_heading_texts`) writes a Markdown file with four sections and
asserts 4 records and section-path bytes 6 + 12 + 17 + 11 (the heading texts joined by U+001F). A unit test that
`Budget.check` refuses; a test of the generation pick (item 9).

The four plants (each applied to the script alone, the module run, then undone; the script was compared with its
saved copy after):

| Plant | Failing test |
| --- | --- |
| P2: section-path bytes moved into chunk text, "section paths" set to 0, sum kept | `EngineIndexes.test_the_section_path_bytes_of_a_markdown_file_are_its_heading_texts` |
| P4: the sum check removed from `Budget.check` | `Budgets.test_the_budget_class_refuses_parts_that_do_not_sum_to_the_files_size` |
| P5: the decoded generation picked by name order (`max` of the numbers as text) instead of the manifest's | `Generations.test_a_complete_generation_no_manifest_names_is_listed_and_marked_not_bound` (2 failures: the subtests for generations 2 and 10) |
| P6: the state's referring records given the 44-byte v2 part name | `EngineIndexes.test_the_parts_hold_the_values_counted_independently` (an error: the part is missing) |

(The "newest-generation pick" of the review is now the manifest-bound pick; P5 is its name-order form.)

**11, done.** `scripts/measured_baseline.py`'s `tables()` gains "Index size by section" (cell, file, bytes, share of the
directory, and a total row) for the build cells, from the split each cell already stores (a cell without it, or whose
budget failed, prints "not measured" and the reason). `--quick` prints it (its 6 build cells; the output below).
`tests/test_measured_baseline.py` asserts it in the quick run, and one existing parser of the tables skips it. No
committed S7-T3 cell was retaken. `docs/measured-baseline.md`: section 9's line and section 11's item are the ruled
sentence, section 9 also holds the 10,000-file table (taken in S7-T3a, outside the cell run); section 2's line
(`Index size by section: not measured`, which said the same as section 9's) now points to section 9.

```
### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)
| cell | file | bytes | share of index |
| build/f1000 | documents-1.hybseg | 39,092 | 55.96 % |
| build/f1000 | lexical-1.hyblex | 22,703 | 32.50 % |
| build/f1000 | **total** | **69,856** | 100 % |
```

**12, done.** The script's header says `MANIFEST` and the profile section stay one part each (their magic is checked).

**13, this section.**

`budget` on the two-generation index of the reproduction (the file-name index on; excerpt):

```
"total_bytes": 5679, "manifest_generation": 2, "unnumbered_bytes": 1033,
"generations": [{"generation": 1, "bytes": 2400, "files": 7, "complete": true, "bound": false},
                {"generation": 2, "bytes": 2246, "files": 7, "complete": true, "bound": true}]
files: INDEX-STATE.json (generation null), MANIFEST (null), WRITER.LOCK (null), documents-1.hybseg (1), documents-2.hybseg (2), ...
```

Old (`1823b20b`) against new `budget` on the seven committed reference directories (the six indexes and
`import-filename-98c4a2b`): every file's bytes, parts and counts are equal; what differs is the new top-level keys
(`manifest_generation`, `generations`, `unnumbered_bytes`) and each file's `generation` field, 16 to 19 lines of
output each. `duplication` and `candidates` on `index-v3-s6t4` now refuse (R1); on the others they behave as before.

Test run time, `python3 -m unittest tests.test_index_size_budget`: 24 tests, 5.8 s with an engine (the `zig build`
inside it a cache hit; a cold build adds the build time), 3.7 s with `SEARCH_SIMPLI_NO_ZIG=1` (8 skipped).

## Verdict (reviewer fills in)

**PASS WITH FINDINGS: every current section's split agrees with its Zig writer field by field, and every part total I counted on my own (24) agrees to the byte; damage to a section is refused, naming the file, in 31 of my 35 damaged copies. No finding blocks the merge. One is worth fixing before anyone runs `candidates` on an older index: `candidates` and `duplication` used to refuse an index with `HYBLEX03` and now run on it, printing lexical "savings" that the file does not have (R1).**

Reviewer: Opus 5.5, 7 Dec 2026, on `verify/S7-T3a` at `1823b20b`. `searchd` built with `cd zig && zig build -Doptimize=ReleaseFast`.
Everything I generated is invented: a 400-file folder of lowercase words with every total counted while the files were
written (`c1`), and a mixed folder (`c2`) of 1,500 `gen_timing_corpus.py` files plus Markdown with three heading
levels, a BOM file, CR LF, Tamil, 34-character tokens and an empty file. `c2` was indexed with `--filename-index` and then
updated (one file changed, one added, one removed).

### 1. Is the split right, not merely summing?

I checked each layout against the writer, not the format document. The documents I read
(`documents-v5-source-v2-format.md`, `lexical-segment-format-v3.md`, `state-section-format-v3.md`) have the same header
tables as the code.

| Section | Writer read | Layout | Independent counts (script = mine unless noted) | Parts are what their names say? |
| --- | --- | --- | --- | --- |
| documents, record v5 | `segment_v5.zig` `encodeAlloc`, `recordLength`, `writeRecord` | 56-byte header (the checksum is in "header"); file table: shared, suffix length, suffix, chunks<<1\|retained; each record: flags, id (10 raw bytes, or a varint length and the bytes), text length, start, span, chunker, depth, heading back, the section path length only when depth > 0, labels only when flag 4 is set, `4 × dims` only when flag 2 is set, text, section path. Same order and conditions as the script. | `c1`: records 400; chunk text 23,637 = file bytes 24,037 − 400 final newlines; path suffix bytes 2,367 (my front coding); text-length varints 409 = 400 + 9 chunks of 128 bytes or more. `c2`: all 1,507 files rebuilt (from the chunk texts the script decodes, plus a `HYBSRC02` walk of my own) equal their bytes on disk, and the residual is used up exactly (4,483 of 4,483). The section-path lengths of a Markdown file with three heading levels are 12, 18, 23 and 17, which are its heading texts. | Yes |
| file-name catalog, record v6 | `segment.zig` `writeVersion` (`derived`) | 36-byte header; record v3's 28 fixed bytes; the id and text lengths written as 0 | `c1`: paths 7,200 = my path bytes; records 400; lengths 8,000 = 20 × 400; lines 3,200 = 8 × 400 | Yes. "chunk ids (20 hex)" and "chunk text" are listed as 0, which is true. |
| `HYBLEX04` | `lexical_segment.zig` `encodeV3AllocMarked`; `postings.zig` `appendOneByteToken` | 88-byte header (6 section lengths, the term-text bytes, the checksum); varint document lengths; front-coded dictionary (shared, suffix length, suffix, df, list bytes); postings `(gap<<1)\|(tf==1)`, then tf when tf is not 1; positions as v2; section 5 a varint count, then one byte per token (gap in the low nibble, length in the high), and escape varints in that order | `c1`: terms 544, postings 3,270, tokens 3,301 (also the engine's own line); dictionary suffix bytes 1,490; posting gap bytes 4,346; tf-not-1 bytes 30; first positions 3,270 = postings; later gaps 31 = tokens − postings; token bytes 3,301 = tokens; escapes 0 (`c2`, which has long tokens and a 40-space gap: 7) | Yes |
| `HYBLEX03` (file-name lexical) | the same writer, `HYBLEX03` magic | as above; section 5 not present | `c1`: 400 documents; 800 tokens = 2 per stem (`note-0001` gives two tokens); 401 terms = "note" + 400 numbers | Yes |
| `HYBSRC02` | `source_v2.zig` `encodeMarked` | 48-byte header; per file: sha256 (32), flags, length, line count, then the chunk count and a recipe only when the file is not kept whole; line maps; residual | `c1`: sha256 12,800 = 32 × 400; line maps 1,359 = 959 lines + 400 (one byte per varint); residual 400 = the final newlines. `c2` gen 1: "files kept whole" 22, which is the one CR LF file (22 bytes; the empty file adds 0). My own walk of the records area ends at its declared length (58,764). | Yes, but the boundary between line maps and residual is taken from the header and not walked (R3) |
| `HYBSTA03` | `incremental_state.zig` `encodePayload`; `state_section.zig` `encodeForm` | 32-byte header; 40-byte payload header; string table; 24-byte roots; per file the 36-byte referring record (root, flags, mtime, chunks, chunker, labels, source ordinal, moved length) when flags bit 6 is set, else v2's 76 bytes; label references; paths and moved-from | `c1`: 400 × 36 = 14,400; no full records | Yes |

The parsers end on each section's last byte and their counts agree with the engine's own report (documents, terms and
postings) on every index here. Records v1 and v2 are not read right (R5). No engine index has them.

### 2. Damaged input (copies of the `c1` index; `damage.py` in my scratch)

| Damage | What `budget` does |
| --- | --- |
| one byte cut or one byte added, each of the six section files (12 cases) | exit 1, one line naming the file ("payload length mismatch", "section lengths do not sum to the file's size", "area lengths do not sum …", "trailing bytes (14560 of 14561)"; a cut state file gives "does not read by its format's layout (error: unpack_from …)") |
| unknown magic in documents, catalog, lexical, file-name lexical or source | exit 1, "not HYBSEG01" and the like, naming the file |
| unknown magic in the state section | **exit 0**: the whole file becomes one part named "unknown" (R2; the old script behaved the same) |
| v5 `records_bytes` + 1; table + 1 and records − 1; chunk count + 1; the first record's text length + 1 | exit 1 each, naming the file (length mismatch, file table mismatch, chunk counts, IndexError caught and named) |
| catalog payload + 1; the first path length + 1 (alone, or with the second − 1) | exit 1, naming the file |
| lexical s1 + 1 with s2 − 1; s4 + 1 with s5 − 1; posting count + 1 | exit 1, naming the file |
| source v2: line-map bytes + 1 and residual − 1 (and ± 5) | **exit 0, wrong split**: the bytes move from "residual" to "line maps" (R3) |
| source v2 file count + 1 | exit 1 ("records length mismatch") |
| state: the header's payload length + 1 | exit 0, same split (the script does not read that field; the split is still right) |
| state: first string length + 1; file count + 1; bit 6 cleared on a referring record | exit 1, naming the file |
| empty directory; directory without `MANIFEST` | **Python traceback** (`FileNotFoundError: …/MANIFEST`), exit 1 (R4; the same in the old script) |
| `MANIFEST` alone | exit 0, total 761 (R4) |
| generation 2 being written: `documents-2` whole, `lexical-2` half written, no manifest naming them | exit 1, "lexical-2.hyblex: section lengths do not sum to the file's size" |
| generation 2 written whole, `MANIFEST` still binding 1 | exit 0; both generations listed with no word that 2 is not bound (Q3) |
| a `.tmp` file; a subdirectory | the `.tmp` is one "whole file" part; the subdirectory is skipped (its bytes are not in the total) |
| generation 10 beside 1 | exit 0; both listed |

Ruling 2 holds: `Budget.check` still raises "parts sum to X, file is Y". In practice each parser stops earlier with a
message about its own layout.

### 3. Two generations

After the update `c2` holds 17 files: `total_bytes` 4,925,551 = generation 1 2,462,318 + generation 2 2,462,193 + 1,040
unnumbered (`MANIFEST`, `INDEX-STATE.json`, `WRITER.LOCK`). Each file can be told apart by its name, so the output is not
wrong. But there is no generation field, and `total_bytes` is the directory's, not the index's. Nothing in the output
says which generation `MANIFEST` binds, so a reader who wants "the index's size" must parse the file names and still
cannot tell a bound generation from one left behind or half written. I would ask for a `generation` on each file (null
for the unnumbered ones), a `generations` object of bytes per generation, and `manifest_generation` (R7). I do not
require it: the harness only stores `files` from full builds (one generation), and the Report says plainly that both
generations are counted. The other commands decode the highest-numbered generation present, not the one the manifest
binds (also R7).

### 4. The older formats: old script against new, all four commands

`old_vs_new.py` ran both on every directory of section files in the repository (the seven under `tests/fixtures/`
and `bindings/dart/…/demo_snapshot`) and on `c1`. `candidates` was run with `--lz4`; the timing lines were dropped
before comparing.

| Index | budget | duplication | candidates | codec-blocks |
| --- | --- | --- | --- | --- |
| import-filename-98c4a2b | identical | identical | identical | both: KeyError 'source' traceback (R9) |
| index-292cb568 | identical | identical | identical | identical (output and the three files) |
| index-98c4a2b | 8 diff lines: the zero part "file records: referring to a source record (36 bytes)" and `"files_referring_to_source": 0` | identical | identical | identical (output and files) |
| demo_snapshot | identical | identical | identical | both: KeyError 'source' |
| index-v3-s6t4 | old exit 1, new 0 | old exit 1, **new 0 (R1)** | old exit 1, **new 0 (R1)** | old exit 1, new 0 |
| index-v5-s6t7, index-lex4-s6t8, index-refs-s6t9, `c1` | old exit 1 ("payload length mismatch"), new 0 | old 1, new 1 with the refusal | same | same |

The builder's claim (equal byte for byte except one zero part and one zero count) is confirmed, and it holds for
`candidates` and `codec-blocks` too.

### 5. The other commands

The refusal reads them rightly. `duplication` compares chunk text with the source section's copy, `candidates` A, A'
and B work on the `HYBSRC01` text area, and `codec-blocks` writes that text out. With `HYBSRC02` there is no copy, so
there is nothing to measure. The message is clear and names the command, the cause and `budget` as the alternative.
The gate is incomplete, though (R1). `index-v3-s6t4` (record v4, `HYBSRC01`, `HYBLEX03` for both lexical sections) used
to be refused and now runs, and its lexical figures assume `HYBLEX01`/`02`:

- `candidates` gives C2b postings "before 3,856, saved 3,327", but the file's postings are 529 bytes (482 + 47), already
  coded that way;
- C3 gives "before 192", but the lengths are 48 bytes of varints;
- `duplication`'s `dictionary_redundant` gives 2 × 2,680 bytes of u64 fields that `HYBLEX03` does not store (its whole
  dictionary is 2,926 bytes).

On the indexes the old script accepted, the output is unchanged (question 4).

### 6. The test

`tests/test_index_size_budget.py`: 7 tests, OK in 6.8 s with an engine (the `zig build` inside it was a cache hit) and
1.2 s with `SEARCH_SIMPLI_NO_ZIG=1` (3 skipped). With `main`'s script in its place: `FAILED (failures=13)`, which
confirms the Report. Plants, one at a time, each undone with `git checkout -- scripts/index_size_budget.py`:

| # | Plant | Failing tests |
| --- | --- | --- |
| P2 | v5 "chunk text" given the section-path bytes as well, "section paths" set to 0 (one part counted twice, another shortened; sums kept) | **NONE** |
| P4 | `Budget.check`'s refusal removed | **NONE**. Every parser stops on its own first, and the test checks the sum itself, so this check is a backstop no test reaches. |
| P5 | newest-generation pick reverted to name order | **NONE**: only `budget` is tested, and it lists every generation |
| P6 | state v3 referring records named as v2's 44-byte fields (sum kept) | **NONE** |
| P1 | v5 raw id width 10 → 20 bytes | 11 failures: every reference-index subtest with record v5, the newest-layout test, both engine channel tests, the output-file test, 4 damaged-file subtests |
| P3 | `source-N.hybsrc` files skipped | 10 failures: all six reference indexes, the newest-layout test, both engine channel tests, the damaged `source-1` subtest |
| P7 | catalog v6 read with the 44-byte v4 record | 6 failures: `index-refs-s6t9`, the newest-layout test, the engine test with the file-name index, 3 damaged-file subtests |

The test proves every byte is counted once by some part, and that each of the six layouts reads. It does not prove a
part holds what its name says (R6).

### 7. The harness

`python3 scripts/measured_baseline.py --searchd zig/zig-out/bin/searchd --scratch <scratch> --quick` took 99 s: 204 cells,
0 errors. All six build cells (`f1000`, `f10000`, `f100000`, `heavy`, `judged-local`, `judged-text`) hold
`index_size_budget` with `"available": true` and eight files. Every file's parts sum to its bytes, and every cell's total
equals the harness's own `index_sections_bytes` (for example `heavy`: 71,353,125; chunk text 45,454,428). The documents
section has 18 parts, as the Report says. Ruling 4 holds: no change was needed.

`docs/measured-baseline.md` says "not measured" in two places: section 9, "Index size by section", and section 11, the
S7-T3a item. At the merge, section 9's line should read:

> **Index size by section**: measured since S7-T3a: each build cell's JSON (`index_size_budget`) holds every file of
> the index split into named parts that sum to its size (`scripts/index_size_budget.py budget`); `tables.md` does not
> print it, and the S7-T3 numbers in section 6 were taken before it.

The S7-T3a item in section 11 should then be dropped, or marked done.

### 8. Hygiene

`python3 -I scripts/check_no_home_paths.py`: exit 0. `check_layers.py`: OK (49 files, 702 tests). `check_requirements.py`:
OK. `git grep -nP ' +$' -- '*.md' '*.py'`: nothing. Files changed against `origin/main`: `docs/tasks/S7-T3a.md`,
`scripts/index_size_budget.py`, `tests/test_index_size_budget.py`; nothing under `zig/`, `bindings/`, `contracts/` or
`fixtures/`. Whole suite as CI runs it (`python3 scripts/ci_unittest.py -- python3 -m unittest discover -s tests`):
`Ran 877 tests in 330.969s`, `OK`.

### Findings

- **R1 (Medium; does not block, but worth fixing in this branch first, since it is a few lines).** `duplication` and
  `candidates` run on an index with `HYBLEX03` and `HYBSRC01` (`index-v3-s6t4`), where they used to refuse. Their
  lexical figures (C1 to C3, C5b, `dictionary_redundant`) are computed as if the section were `HYBLEX01`/`02`, so they
  print savings the file does not have (section 5). Close by refusing those parts, or the commands, when the lexical
  magic is `HYBLEX03` or `HYBLEX04`, or by taking "before" from the budget's parts. A test should run `candidates` on
  `index-v3-s6t4` and assert the refusal.
- **R2 (Low; does not block).** A state section with an unknown magic is accepted as one part named "unknown" (exit 0).
  The test forbids that part name, but `budget` itself does not refuse it. This is from before the task. Close by
  refusing it, naming the file.
- **R3 (Low; does not block).** In `HYBSRC02` the boundary between line maps and residual comes from the header alone.
  Moving bytes from one declared length to the other gives a wrong split with exit 0. Close by walking the maps
  (`lines + 1` varints per file, line counts already read) and checking that they end at the declared length. The
  state header's payload length is not read either (harmless today).
- **R4 (Low; does not block; from before the task).** An empty directory, or one without `MANIFEST`, gives a Python
  traceback. A directory with only `MANIFEST` is accepted with a total of 761. Close with one refusal ("not an index
  directory: no MANIFEST" or "no documents section") before anything is read.
- **R5 (Low; does not block).** `parse_segment` lists records v1 and v2 as readable with v3's 28-byte record, but
  `segment.zig`'s decoder reads 12 bytes for v1 and 24 for v2. Such a file would most likely be refused on a
  desynchronised parse rather than misread. Close by dropping 1 and 2 from the accepted versions, or reading their
  widths.
- **R6 (Low; does not block).** The test pins sums, file lists and part-name prefixes, not values. Plants P2, P4, P5
  and P6 pass. Close with three additions:
  - one assertion of independent totals on the engine index (for example chunk text + residual = the folder's bytes,
    for files that are one chunk each, and postings, terms and tokens against the engine's own report line);
  - a unit test that `Budget.check` refuses;
  - a test of the newest-generation pick through `load_index` on a directory holding generations 2 and 10.
- **R7 (Low; does not block).** Two generations: no generation per file, no total per generation, nothing to show which
  generation `MANIFEST` binds. The other commands decode the highest-numbered generation present, even one no manifest
  binds yet (section 3). Ask for `generation`, `generations` and `manifest_generation` in the output.
- **R8 (Low; the orchestrator's edit at the merge).** `docs/measured-baseline.md` sections 9 and 11 still say "not
  measured" (wording in section 7).
- **R9 (Low; does not block; from before the task).** `codec-blocks` on an index with no source section
  (`import-filename-98c4a2b`, the Dart `demo_snapshot`) ends in `KeyError: 'source'`, as in the old script.

The builder's other notes stand as written: the `index` usage text omits `--filename-index`; `MANIFEST` and the profile
section stay whole-file parts.

### Not checked

- The CI job itself on GitHub (the suite was run here only).
- A test run on a machine with an empty `zig` cache (the engine group's time there).
- `docs/manifest-format-v2.md` and `docs/profile.md` (not split by the script).
- The Report's 10,000-file table (I built my own indexes instead).
- `HYBLEX02`'s and `HYBSRC01`'s layouts against their writers (unchanged code; covered by the old-against-new
  comparison only).
- The `tables` command.
- Labels and vectors in record v5 (no engine index here has either; those branches were read against the writer only).

## Merge (orchestrator, 7 Dec 2026)

Merged to `main` from `task/S7-T3a` at `3a656a19` (the reviewer's verdict at `fb40e493`, then rework 1).

- **The verdict at the merge.** PASS WITH FINDINGS, nothing blocking; R1 to R9 are closed by rework 1 (rulings 6 to 11), which the
  reviewer did not see: the four plants that had passed each fail a named test now, by the builder's run.
- **Checked on the merged tree before the push:** the home-path, layer and requirements checkers; no trailing whitespace; the whole Python
  suite as CI runs it (894 tests, OK); GitHub's `checks` on the task head `3a656a19` (run 47799852289): success. No file under `zig/`, `bindings/`, `contracts/` or `fixtures/` changes.
- **Left:** the split by section of the six measured-baseline folders comes with that baseline's rerun on a quiet machine;
  `MANIFEST` and the profile section stay one part each.

