# S7-T3a: the index size budget script reads today's index, and a test keeps it so

**State:** filed by the orchestrator, 7 Dec 2026, from `main` at `1b98fe64`, on a finding of [S7-T3](S7-T3.md)'s builder; branch `task/S7-T3a`; built, awaiting review · **Depends on:** nothing ([S7-T3](S7-T3.md)'s harness calls the script and records its failure until this is merged) · **Size:** S · **Builder:** Sonnet 5.5 · **Validator and reviewer:** one Opus 5.5 look (documents and a script; no engine code)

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

## Verdict (reviewer fills in)
