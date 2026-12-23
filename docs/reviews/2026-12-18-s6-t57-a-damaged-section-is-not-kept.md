**MAY MERGE WITH FOLLOW-UPS.**

# Review of S6-T57: a generation with a damaged section file is not kept (18 Dec 2026)

The mend is right. I damaged every file of a generation one byte at a time, on two small bases of my own, and ran the same update on 0.13.15, 0.13.16 and the head:

- **7,243 cells per build.** In each of the 7,237 cells that hold a real damage, the head does what 0.13.15 does: the same outcome (publish, or the same error), the same generation number, and the same sha256 for every file of the folder after the call.
- **0.13.16 differs from the head in 1,614 cells.** All of them are the two file-name sections: 0.13.16 keeps the damage, the head and 0.13.15 publish.
- **Nothing else is lost.** I found no other file, and no other damage a disk, a crash or a copy can make, that 0.13.15's update mended and this head keeps.
- **Every whole index is kept where 0.13.16 keeps it.** I tried 12 whole indexes, among them an empty root, two roots declared out of order, files with no chunk, a walk whose every file is over the cap, and a root removed.

What this check does not see needs a section whose checksum was made by hand to match. The validator's V2 is one; R4 lists the rest. That is the same trust the write itself has placed in a checksum since S4-T13 ruling 2.

What is wrong is in the words:

- **R2.** The changelog says 0.13.16 "did not look at the generation's section files". It read and checked five of them.
- **R3.** FR-58 states no limit, though V1 and V2 are known exceptions to its sentence.

One finding is in the code:

- **R1.** A grown catalog is read whole before its size is compared. With 300 MB appended, the peak footprint rose to 310.9 MiB, against 10.7 MiB for 0.13.15. The update still publishes the right generation, so this is a follow-up.

**Before the merge.** Corrections (1) and (2) below. Both files are outside the stamp, so `3f019182…` and the three natives do not move.

**Follow-ups.** R1 and R5 to R8.

**What was reviewed.** Branch `verify/S6-T57-r1` at the task head `64718521`, against `main` at `e2af194a` (0.13.16). In SCRATCH (my scratch folder):

- **Read whole:** the task file (rulings 1 to 14, the Report, Validation 1) and the diff of `apply.zig`, `filename_field.zig`, `manifest.zig`, `kept_generation_test.zig`, the header, `abi.zig`, `cli.zig`, `test_folders.py`, the changelog, CAP-28 and the registers.
- **Read for the claims:** `keepsGeneration` and the `keep:` block (`apply.zig` 1406–1666), `openPrevious` (1782–1913) and `loadProfileSection`, all of which run before the keep. Also `buildFilenames` (2495), `orderedFiles`, `scope.recordPath`, and in `filename_field.zig`: `group`, `samePaths`, `carryLexical`, `buildCarried`, `buildFromCatalog`, `validateBuilt`, `validateCarried`, `load` and `loadBytes`. Also `segment.inspectCatalog`, and `manifest.zig`'s flags, `flagsOf` and `decode`.
- **Built** `ReleaseFast` libraries, each from a detached tree copy of its own with its own cache folders:
  - 0.13.15 (`7ff55b0e`, `SCRATCH/b15`);
  - 0.13.16 (`e2af194a`, `SCRATCH/b16`; its macOS dylib is `cmp`-equal to 0.13.16's committed native);
  - the head (`SCRATCH/bh`; its macOS dylib is `cmp`-equal to the committed 0.13.17 native);
  - a head `searchd` for the Python suite;
  - one plant tree (`SCRATCH/tp1`).

## Findings

### R1, low: a grown file-name catalog is read whole before its size is compared (measured)

`keepsGeneration` calls `readWhole` on the catalog and on the word section, then `sectionsKept` compares their lengths with the manifest's. `readWhole` allocates the file's current size. The reader (`filename_field.load`, line 575) does it the other way round: it compares the `stat` size first.

My case appends 300 MB of zero bytes to `filenames-2.hybseg` of a small host base (24 documents) and sends one empty `ss_apply_changes` per process (`SCRATCH/drv/pk.py`). Lifetime peak physical footprint:

| build | result | peak |
| --- | --- | --- |
| 0.13.15 | publishes generation 3 | 10.7 MiB |
| 0.13.16 | keeps generation 2 | 10.5 MiB |
| head | publishes generation 3 (right) | **310.9 MiB** |
| head, the same base unharmed | keeps | 10.6 MiB |

0.13.15's write never read the catalog. By reading, it did read a grown word section whole in `buildFilenames`, so only the catalog read is new. Nothing a writer or a crash makes grows a catalog. A sync tool or a hand could, and on a phone a large transient read is a jetsam risk rather than an error.

- **Do (follow-up):** compare `dir.statFile` sizes with `f.catalog_bytes` and `f.lexical_bytes` before the two `readWhole` calls, as `load` does. Add a test that a grown section is refused without being read.

### R2, low: the changelog says 0.13.16 did not look at the section files (by reading and measured)

The 0.13.17 entry says 0.13.16 "decided from the manifest, the state and the changes handed in, and it did not look at the generation's section files". That is not so. Every update, 0.13.16's included, runs `openPrevious` and `loadProfileSection` before `keepsGeneration`:

- the documents, word, source and state sections are read, and their size and checksum are compared with the manifest's;
- the profile is compared with its record in the meta.

My sweep shows the effect: a damage to any of those five is refused or rewritten by 0.13.16 exactly as by 0.13.15. Only the two file-name files went unread. A host could take the sentence to mean that every section of a kept generation was unchecked in 0.13.16.

- **Do (before the merge):** correction (1).

### R3, low: FR-58 states no limit (measured, and the validator's V1 and V2)

FR-58 says that a damaged or absent file "is a change, or the error it was: the update publishes the generation 0.13.15 writes, byte for byte". Two known cases do not do that:

- **V2.** A catalog with other content whose checksum, manifest record and manifest checksum were all forged is kept. By rulings 10 and 11 these stay as built, but the record should say so.
- **V1.** A section that is a symbolic link to a whole copy is kept. My cases (`SCRATCH/res`, the `lnk2-*` runs) show this is not special to the file-name sections. A link to a whole copy of the documents, word, state, profile or catalog section is kept by 0.13.16 and by the head (5 of 5) and published by 0.13.15 (5 of 5), so V1 is S6-T56's rule applied to two more files.

- **Do (before the merge):** correction (2).

### R4, info: what a kept update still relies on without reading, all of it forgery-only (by reading)

Beyond the checks it shares with the write, a kept update relies on these, by reading:

- **The word section.** 0.13.15's write walks every posting of a `HYBLEX04` section in the merge (`Stream.next`, `finish`: S6-T38 ruling 12) and refuses a malformed one.
- **The documents.** It decodes them and encodes them again, validating what it writes.
- **The catalog.** It encodes the catalog from the documents (V2).
- **The profile and source records.** The keep reads them only for the files the state lists, so it would not see an extra record.

Each of these differs from what the write would make only when the section's checksum, recorded in the manifest, was made to match: a wrong writer or a hand. The write itself has trusted such a checksum since S4-T13 ruling 2.

I did not forge one. Correction (2)'s limit sentence covers them.

### R5, info: the changelog's "tests and text only" (by reading)

The "What changed" paragraph lists the first commit's items as "tests and text only". It then names a compile-time check. That commit also replaces the keep's eight flag terms with one comparison against `manifest.flagsOf`, which is code. The code changes no behaviour; see item 4.

- **Do (follow-up):** the wording under "Corrections".

### R6, info: the changelog's parenthetical on other files (measured)

"A damaged documents, lexical, state, source or manifest file fails with the error it failed with" holds for a changed, cut or grown file: in my sweep 4,579 cells give the same error on the head and on 0.13.15. An absent one does not fail. It is recovered as an empty index (`recovered`: `missing_section` or `missing_manifest`; ruling 14) in all three builds. The entry's first paragraph speaks of "damaged … or absent", so a host may read the parenthetical as covering both.

- **Do (follow-up):** add "(an absent one is recovered as before, and the report's `recovered` names it)".

### R7, info: V3, no test owed before the merge (by reading, one plant run)

**The runtime flag comparison.** It cannot be reached by any index a writer made. A kept generation must hold a profile section (`held.profile != null`). The profile came with S6-T28, and S6-T9 (`catalog_v6`, `state_v3`, the last two flags) is its ancestor (`git merge-base --is-ancestor 1439d6ae 31afbf7f`). So every index that reaches the comparison was written with every flag its options decide.

The comparison guards only a forged manifest, and the next flag. A test today could only clear `catalog_v6` in a re-encoded manifest, and that is caught first by `sectionsKept`'s record-version term (the validator's q18 needs both removed).

- **Owed when the next flag is added:** a test in `kept_generation_test.zig`. It builds an index whose writer sets every flag but the new one, runs an empty update with the new writer, and asserts that the update publishes and writes what the forced write writes.
- **Do (follow-up):** the `@compileError` text could say "and add a kept-generation test for an index without it".

**`fileCount`'s order condition.** It cannot be reached either. A writer's documents ascend by record path (`orderedFiles`, bytewise), each document's `path` is its record (`apply.zig` 4551, 4581), and `pathLess` is bytewise. My whole cases include names that order differently by bytes and by components (`a-b.md` beside `a/x.md`), and two roots declared `zeta` then `alpha`. Every one was kept on the head as on 0.13.16.

Dropping the condition (plant q7) errs toward keeping, and only on a forged generation.

- **A test, if ever wanted:** it would build a host index, decode its documents, encode them in reverse path order, write the section with its manifest checksum patched, and assert that an empty update does not keep. It also needs the source section rebound, since `HYBSRC02` is bound to the documents. Optional follow-up.

### R8, info: the Python reference's test probes `builtins.open` only (by reading)

`test_a_kept_generation_has_no_file_name_section_to_be_damaged` records calls to `builtins.open`. `folders.py` reads a `file` change through `os.open` and `os.fdopen` (lines 179–186), which the probe does not see.

The claim still holds by reading: `FolderIndex` holds no section and no folder, and an empty update reads nothing. The suite passes.

- **Do (follow-up, optional):** patch `os.open` too, or drop the probe and keep the attribute check.

## 1. Is the mend right and complete for the file-name sections?

**By reading.** `sectionsKept` holds exactly when the write would carry the word section and write the same catalog:

- **The word section.** It is `carryLexical` itself, with `catalog_len` from `fileCount`. On an update that changes nothing, the write's catalog is `group(prev.documents)`. `samePaths` is then true, so the write would call `carryLexical` with the same length.
- **The catalog.** The write encodes it again (`encodeCatalogV6(group(documents))`). The check compares the reader's header terms (`loadBytes`) with the manifest's record: size, checksum computed once by `inspectCatalog`, record v6 against bit 9, document count, vectors. A catalog that passes is the one a writer encoded from these documents.
- **The encoders have not changed.** Neither `group` nor `encodeCatalogV6` has changed since S6-T9 (`git log` of both files: S6-T9, then the S6-T14 move, then this task). So that catalog is also what today's writer encodes.
- **What the reader adds** is the structural decode and the cross-check against the documents (`FilenameCatalogMismatch`), which only a forged pair fails (V2).
- **A failed read writes.** `readWhole … catch return false`, then the write gives 0.13.15's answer. Measured below for mode 000, absent, directory (validator) and grown files.

**The sweep** (`SCRATCH/drv/mk.py`, `sweep.py`, `an.py`; rows `SCRATCH/res/sweep-{15,16,h}.jsonl`).

- **The text.** 12 invented files in four folders, 2 to 30 lines of invented syllables; markdown and text; names with an accent, a space, capitals, and `a-b.md` beside `a/x.md`.
- **Base A.** Made by 0.13.15 through two `ss_apply_changes` batches (a `local` root retaining its source, file-name index on, `keep_generations` 1, generation 2). It takes an empty list.
- **Base W.** Made by one `ss_index_folder` walk with the file-name index on, generation 1. It takes a walk with `update` over the same folder.
- **The damages.** For every file but `WRITER.LOCK`, one at a time:
  - one bit (XOR 1) at every offset of a file up to 700 bytes; for a larger file, the first 192 offsets, the last 64 and 160 spread between;
  - the file absent;
  - one byte cut;
  - one byte appended;
  - the same-named file of an index of other text with the same file names (`A2`, `W2`).
- **The run.** Each cell is a fresh copy, then one call by the library in one process per build. Recorded: outcome, error text, `generation`, `published`, `recovered`, and the sha256 of every file after the call.

| | cells | head = 0.13.15 (outcome and every file) | 0.13.16 keeps, head publishes |
| --- | --- | --- | --- |
| clean | 2 | no: kept, as 0.13.16 (S6-T56) | 0 |
| damaged | 7,241 | 7,237 | 1,614 |

- **The four other cells** are the "foreign" `INDEX-STATE.json` and word section on each base. They are byte-identical to the originals (`cmp`): the pointer names only the generation, the analyzer and the state file, and the word section depends only on the files' stems. So they are not damage, and the head keeps them.
- **The 1,614 cells** are every damage to `filenames-N.hybseg` (596 on A, 536 on W) and to `filename-lexical-N.hyblex` (241 on each). Every offset of both sections is covered by its checksum.
- **The head's classes over the damaged cells:** 4,579 errors and 2,658 publishes, each equal to 0.13.15's; 4 kept (the identical files above).

**Whole indexes that must still be kept** (`SCRATCH/drv/prep.py`, `runc.py`; rows `SCRATCH/res/cases-{15,16,h}.jsonl`). Each was made by 0.13.15, then given one update by each build. The head keeps in the same 12 cases as 0.13.16. In the ten cases of `runc.py` the folder's listing is unchanged (name, mode, sha256, before against after). The two sweep bases are kept with the same 10 files as 0.13.16 keeps. 0.13.15 publishes in all 12. The cases:

- c1, a declared root with no file (0 documents; the file-name sections hold no file);
- c2, two roots declared `zeta` then `alpha`, names `a-b.md` and `a/b.md`;
- c3, an empty file, a blank file and one real file (1 document);
- c4, a walk where every file is over `max_file_bytes` (0 documents);
- c5, a walked folder emptied, then walked again;
- c6, labels on the root and on files;
- c7, a root removed, then an empty update;
- c8-v0, three generations on disk;
- c8-v3, `MANIFEST` and pointer restored to generation 2 with generation 3's files present;
- c8-v4, stray `documents-9` and `filenames-9` files;
- base A and base W, whole.

**Published cases.** Every one is byte-identical to 0.13.15 after the call:

- the pointer of generation 2 under `MANIFEST` 3, and the reverse;
- the catalog or the word section mode 000 (on two bases);
- the catalog or the word section of generation 2 under generation 3's name;
- the profile mode 000.

**Older forms.** By reading, an index of an older form is refused before the new block, as in 0.13.16: no profile, no bound state, or a flag missing. The new block cannot turn a keep into a write except through the two sections. The six older fixtures run in the Python suite (green, item 8).

## 2. What else does a kept update not look at?

Each file of a generation, what the head relies on before keeping, and what 0.13.15's write did with a damage there. "Sweep" is the table above. "Cases" is item 1's list.

| file | what the keep reads | 0.13.15's write | the head, measured |
| --- | --- | --- | --- |
| `MANIFEST` | decoded whole, own checksum (`openPrevious`) | refuses (`ChecksumMismatch`, `BadMagic`, `Truncated`, `TrailingData`, `UnsupportedVersion`); absent: recovers an empty index | same in all 420 cells per base (416 bits, absent, cut, grown, foreign) |
| `documents-N` | size, stored checksum against the manifest's, checksum over the bytes, decode | the same refusals; absent: recovers empty | same (420 cells per base) |
| `lexical-N` (`HYBLEX04`) | size, checksum against the manifest's, header counts; **not** the posting walk | the same, plus the merge's walk of every posting | same in every cell (the walk only matters for a checksum-valid malformed section: R4) |
| `source-N` | size, checksum, `HYBSRC02` under text-once, the table bound to the documents | the same; line maps carried as they are by both (S4-T14) | same |
| `state-N` | size, header, checksum against the manifest's (`validateState`) | the same | same (616 cells on A, 613 on W) |
| `profile-N` | size and checksum against the meta's record; else none, and the keep refuses | rebuilt | same: published, byte-identical, in every cell (420 per base) |
| `filenames-N`, `filename-lexical-N` | **new:** item 1 | catalog encoded again; word section carried after `carryLexical`, or rebuilt | same in every damaged cell (0.13.16: kept) |
| `INDEX-STATE.json` | compared byte for byte with the pointer the write would write | rewritten | same (98 cells per base; the foreign one is byte-identical and kept) |
| `MANIFEST` and pointer whole but disagreeing | the pointer comparison | publishes | publishes, byte-identical (c8-v1, c8-v2) |
| a whole earlier generation made current again, later files present | as for a whole index | publishes the next number | kept, as 0.13.16 (c8-v3): whole, not damage |
| stray files of another generation | not read | **not removed** by 0.13.15 either (c8-v4: `documents-9` and `filenames-9` still there after its publish) | kept, the strays stay; nothing lost |
| older generations | not read | pruned only when `keep_generations` asks | a kept update prunes nothing (CFT-45, D10 open) |
| a section that is a link to a whole copy | read through the link | writes a regular file | kept, as 0.13.16, for every section (R3) |

**Damages that keep a file's size** are not beyond the checksums. A byte changed inside the postings, the documents' text or the profile is one of the "bit" cells, and the sweep put one at every offset of the files up to 700 bytes and at 416 offsets of each larger file. Each is refused, or rewritten, as in 0.13.15.

**A section of the right number from another index** is refused by its checksum against the manifest's, or is byte-identical. **A stale state section** under the current manifest fails its checksum (the "foreign" state cells: `StateSectionChecksumMismatch` in all three builds).

**So the only silent mends that 0.13.15 made and the head no longer makes are on forged checksums (R4).** I found none that a disk, a crash or a copy makes.

## 3. Rulings 10 to 12

- **V1: accept.** A link to a whole copy holds the writer's bytes, and every check passes. 0.13.16 keeps such a link for every section, and so does the head (5 of 5 measured). Treating the two file-name sections differently would be a rule of its own. Record it as a limit (correction 2).
- **V2: accept as ruled.** It needs three hand-made checksums, and the reader names it at the first file-name search. Record it as a limit (correction 2).
- **V3: no test is owed before the merge** (R7). The runtime flag comparison is unreachable by a writer-made index, because a profile is required and came after the last flag. Its test is owed with the next flag. The order condition is unreachable by any writer; its test is optional.

## 4. Ruling 1's commit

- **`flagsOf`.** It is the ten `if` lines of `encodeV2` before the commit, moved verbatim (I compared the two by reading, line for line), and `encodeV2` calls it. No other use of the flags in the encoder changed. The validator's 200 lockstep steps (0 differences in files) agree.
- **The keep's flag terms.** The old terms were `xxh3`, `lexical_v3`, `lexical_v4`, `text_once`, `state_v3`, `has_positions`, `state != null`, `catalog_v6 == (filename != null)`, `filename == option` and `hasSource == any_retain`. They require exactly `flagsOf(mf) == kept_flags_always | filename_flags | source_flag`, so they are equivalent, by reading.
- **The compile-time tie.** My plant `tp1` adds `flag_future_plant = 1024` to `known_flags_v2` only. `zig build lib` stops: `src/core/apply.zig:1513:9: error: manifest.known_flags_v2 has a flag keepsGeneration does not account for (S6-T57)` (`SCRATCH/res/plant-p1-build.txt`). A flag added to `flagsOf` but not to `known_flags_v2` makes every manifest undecodable (`UnsupportedFlags`), so the suite fails. The tie does not cover an encoder change that sets no flag (the second half of S6-T56's R6). For the catalog, no such change has happened since S6-T9 (item 1).
- **The five texts:**
  - (5) The header's `ss_apply_changes` paragraph is the correction word for word. "Until then" became "Until a reopen", which is right now that the sentence before it has two cases.
  - (6) `abi.zig` and `cli.zig` are word for word; the usage is rewrapped.
  - (7) The `ss_index_folder` sentence drops "unless the batch removed a root…". That is right for a walk, which removes no root.
  - (R8) `abi.zig` passes `zig fmt --check`.

## 5. The record and the words

- **FR-58** holds against the code and against my measurements for every damage a disk or crash makes. That includes the validator's remark that its first sentence is wider than the code: the sweep shows the other files already pass "those checks" in the open, equal to 0.13.15 in every cell. It lacks the limit of V1 and V2 (R3).
- **The register rows** (`docs/requirements/README.md`, the capability row and FR-58; `docs/recreation/specification.md`) and **section 12's note** say what ruling 7 asks. `check_requirements.py` is OK.
- **The changelog** tells a host plainly what 0.13.16 got wrong (kept damage that every earlier update mended) and what it sees now. It says, in effect, that there is nothing to do but take 0.13.17, though not in those words: "Such an update publishes the next generation…".
- **The changelog's cost sentences** equal the Report's and Validation 1's figures.
- **Its first paragraph** has R2's false clause. R5 and R6 are wording.

## 6. The cost

I did not rerun it. The two measurements agree within 0.1 ms on two different 48,000-file bases:

- **the builder's:** `genz.py z`, 0.8 ms raise in the empty-list cell, none in the walk;
- **the validator's:** kind `e`, a 30,000-word vocabulary, 10 kept rounds, 0.9 ms and none.

Both are far from ruling 8's 5 ms. By reading, the added work is two reads of 2.5 to 2.7 MB, one XXH3 pass over the catalog and `carryLexical`'s pass over the word section. There is no allocation that outlives the call.

What neither measured, and I could not either, is a cold read (no `purge`) and a phone. R1 is the one input where the cost is not small.

## 7. The package

| check | result |
| --- | --- |
| `source_digest.py` against `native/SOURCE-SHA256` | equal, `3f019182a205295fbc94b796619dcadd50e0333a6b598eb7841af7cfa017e8aa` |
| macOS dylib built from this head in my own tree copy | `cmp`-equal to the committed native, 2,111,336 B |
| sha256 of the committed natives | `4dce442d…` (iOS), `5dd93526…` (macOS), `e75777a3…` (Android, and the `jniLibs` copy), as in the Report's table |
| sizes (`stat -f %z`) | 2,072,008 / 2,111,336 / 2,128,040 B, as the root `README.md` says |
| `nm -gU` exported names, sorted | 21 each, `cmp`-equal: the head build, the committed 0.13.17 native, and 0.13.16's build |
| `pubspec.yaml` | `version: 0.13.17` |
| `contracts/CONTRACTS_VERSION` | `2.12.0`; no file under `contracts/` in the diff |

My macOS dylib from a tree copy at another path is byte-identical to the committed one. The validator saw two tree copies differ from byte 65; I did not look into that.

Nothing in the package claims more than was measured, apart from R2.

## 8. Suites and hygiene

| check | result |
| --- | --- |
| `zig build test --summary all` (Debug, through the gate, own caches) | `Build Summary: 17/17 steps succeeded; 825/834 tests passed (9 skipped)` |
| `zig build test-abi --summary all` | `abi_test: 26/26 checks passed`, `Build Summary: 8/8 steps succeeded` |
| Python suite (`SEARCHD_BINARY` = head ReleaseFast `searchd`, through the gate) | `Ran 1001 tests in 303.543s`, `OK (skipped=1)` |
| `flutter pub get`, `dart analyze` | `No issues found!` |
| `dart test` (through the gate, `SEARCH_SIMPLI_LIBRARY_PATH` unset) | `+124: All tests passed!` |
| `python3 -m unittest tests.test_native_freshness` | `Ran 3 tests`, `OK` |
| `check_no_home_paths.py` | prints nothing, exit 0 |
| `check_requirements.py` | `Requirements register OK` |
| `check_layers.py` | `OK (… 89 files hold 834 tests …)` |
| `git diff --check e2af194a..HEAD` | prints nothing |
| `zig fmt --check` on `filename_field.zig`, `manifest.zig`, `kept_generation_test.zig`, `abi.zig` | clean |
| `zig fmt --check` on `apply.zig` and `cli.zig` | fail on `main` too. The only formatting differences in the head's `apply.zig` are the older struct at line 3292, and in `cli.zig` the usage strings (`zig fmt --stdin` and `diff`) |
| trailers, `e2af194a..64718521` (8 commits) | exactly one `Co-Authored-By` each, no `Claude-Session:` |
| names | home paths: none (checker); personal names in the added lines: none found |

## Corrections (exact text)

**(1) R2, before the merge, `bindings/dart/search_simpli/CHANGELOG.md`, the 0.13.17 entry, first paragraph.** Old:

> It decided from the manifest, the state and the changes handed in, and it did not look at the generation's section files.

New:

> It decided from the manifest, the state, the changes handed in and the sections every update reads and checks before it decides (documents, words, state, source, profile), and it did not read the generation's two file-name section files.

**(2) R3, before the merge, `docs/requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md`, FR-58's row.** Old:

> An index with every file whole is kept exactly as before. |

New:

> An index with every file whole is kept exactly as before. Its limit (S6-T57 rulings 10 and 11 and its review): a section is judged by the size and checksum its manifest records, as the write and the reader judge it, not against the documents; so a section that is a symbolic link to a whole copy is kept (0.13.15 wrote a regular file in the next generation, and 0.13.16 kept such a link for every section), and a section whose checksum, its record in the manifest and the manifest's own checksum were all made by hand to match other content is kept (for the catalog, a file-name search then fails with `FilenameCatalogMismatch`). |

**(3) R5, follow-up, the changelog's "What changed" paragraph.** Old:

> and, from S6-T56's review, tests and text only:

New:

> and, from S6-T56's review, with no change of behaviour:

**(4) R6, follow-up, the changelog's second paragraph.** Old:

> (a damaged documents, lexical, state, source or manifest file fails with the error it failed with;

New:

> (a damaged documents, lexical, state, source or manifest file fails with the error it failed with, and an absent one is recovered as before, the report's `recovered` naming it;

The task file's Report and Validation 1 are records. They stay as written.

## What I did not check

- **Forging.** A forged word section or documents section, with checksums made to match (R4): by reading only.
- **Larger bases.** A base larger than 24 documents in the sweep. The checks are per file, not per size, and the validator's 1,040 damaged cells were on bases of 200 files.
- **Cost and platforms.** A cold read, a phone, Android, iOS, Linux. I rebuilt the macOS library only; the validator rebuilt all three natives byte-identical.
- **Older fixtures through the keep.** The six older fixture indexes through my own harness: by reading, and the Python suite.
- **Other paths.** `serve`, `mcp` and `searchd apply`: the update path is the same function. My runs were through the library.
- **The rest.** Concurrent writers, a read-only folder, the host's own tests, and GitHub's jobs on the head.

## For the maintainer

- 0.13.17 does what it says. An update that changes nothing again mends a damaged file-name section, exactly as 0.13.15 did, byte for byte. It still keeps every whole index 0.13.16 keeps.
- I found no other file whose damage 0.13.15 mended and 0.13.17 keeps. What a kept update cannot see needs checksums forged by hand.
- Before merging, fix one sentence in the changelog and add one sentence to FR-58. Neither moves the library.
- One follow-up in code: compare a file-name section's size before reading it (R1).

## How each figure was made

Everything is in SCRATCH:

- **Builds:** `b15`, `b16`, `bh` (libraries) and `bhx` (`searchd`), from the tree copies `t15`, `t16` and `th` and the review worktree; the plant is `tp1` → `res/plant-p1-build.txt`.
- **Exports:** `res/syms-{16,h,pkg}.txt`.
- **Sweep:** `drv/mk.py` (bases), `drv/sweep.py`, `drv/an.py`. Rows in `res/sweep-15.jsonl`, `res/sweep-16.jsonl`, `res/sweep-h.jsonl`; the per-class table in `res/an-15-h.txt`.
- **Cases:** `drv/prep.py`, `drv/runc.py`. Rows in `res/cases-15.jsonl`, `res/cases-16.jsonl`, `res/cases-h.jsonl`.
- **R1 and the links:** `drv/pk.py`, the runs `grow2-*` and `lnk2-*`; their lines are quoted above.
- **Suites:** `res/zigtest-head.txt`, `res/testabi-head.txt`, `res/pytest-head.txt`, `res/dart-analyze.txt`, `res/dart-test.txt`.

The bases are generated again by the scripts. The orchestrator's cleaner removed the first ones during the session.
