**MAY MERGE WITH FOLLOW-UPS.**

# Review of S6-T54: what the text is made of, the first query and the merge (18 Dec 2026)

The central reading holds. On ASCII text with natural word frequencies, the first `ss_query` after an open costs one thing done once a handle: the fold key pass plus the title field's derive. My spot checks on the validator's bases reproduce the table to within 5 %: 6.91 ms at 60,000 words, 12.34 at 120,000, 11.46 on prose, 106.3 on the term-heavy 24,000. Rulings 14, 15, 20 and 21 are right.

Three things change what the engine should do next.

- **The accented cost has a cause, and it is not the text (R1).** The key pass's scratch is the handle's allocator. Since S6-T34 that allocator is the page allocator, so each accented term pays three fresh mappings, three first-touch faults and three unmaps inside `nfc.normalize`. A scratch build that puts those transient allocations on a 512-byte stack buffer takes the accented base's first query from 75.4 to 12.6 ms. The key map stays byte for byte the same, and ASCII and Tamil bases do not move. Ruling 19's next task can be a build, not a measurement.
- **The first query is not the largest first-use cost a phone host pays (R2).** The first `ss_find` after an open takes 47 to 79 ms on the natural 48,000-file bases. That is more than the open, and 4 to 7 times the first query, and nobody measured it. The app's own first query names its roots, which moves the statistics derive into it: 15.4 and 24.8 ms against the table's 6.9 and 11.8.
- **One cell of the table was not measured as it says (R4).** The term-heavy "update with nothing changed" ran through a symlink, in place, onto S6-T52's base. That base now holds 18 generations.

**Before the merge** (documents only, the entry being merged; no product file, the stamp does not move): R2's sentence, R4's cell, and R1, R5 and R6's wording. The exact old and new text is under "Corrections to the table". **Follow-ups:** R1's build, R2's measurement, R3, R7 to R10.

**What was reviewed.** Branch `verify/S6-T54-r1` at the task head `bf5b7b8a`, against `main` at `6303fca5` (0.13.14). `git diff --stat` shows the task file and `docs/measured-baseline.md` only.
- **Read whole:** the task file (rulings 1 to 24, both Reports, Validation 1) and the new entry.
- **Read for the claims:**
  - `zig/src/core/fold.zig`: K, the key map;
  - `zig/src/core/nfc.zig`;
  - `zig/src/core/scope.zig`: the first-use loads;
  - `zig/src/interfaces/abi.zig`: the allocators;
  - `zig/src/ops/service.zig`: `find`'s loads;
  - `zig/src/core/lexical_segment.zig` and `zig/src/core/postings.zig`: the positions walks;
  - `zig/src/core/apply.zig`: `mergeStreamedMode`;
  - `zig/src/core/title_field.zig` and `zig/src/core/analyzer_v2.zig`: the precedents;
  - the Dart binding's request builders;
  - the phone app's search calls (another repository, read at its current main).
- **Measured** (macOS arm64, ReleaseFast, through the library with a Python `ctypes` driver of my own, warm, a new `cp -c` clone for each run under `SCRATCH-R/runs/`, interleaved rounds rotated and reversed, one discarded run, the 1-minute load 1.9 to 4.2 at every set start and end):
  - five library builds: `m`, the validator's pristine `main` library, copied; `p`, `main` plus a probe; `c` and `s`, the two controls; `q`, timers on the first find's loads;
  - one new base of my own (`z60f`: the validator's `z60` text with the file-name channel).
- Patches and rows are in `SCRATCH-R/` (`patch-p.diff`, `patch-c.diff`, `patch-s.diff`, `patch-q.diff`, `res/*.jsonl`).

## Findings

### R1, high: the accented key pass is an allocator cost, introduced by S6-T34; a six-line change removes 83 % of it (checked by running and by reading)

**By reading:**
- Through the library, `ss_open` passes `handle_allocator` as the open's `blocks` (`zig/src/interfaces/abi.zig` lines 75 and 160).
- Since S6-T34 step 2 (`63e52031`, 7 Dec), that allocator is `std.heap.page_allocator`: memory "unmaps on free".
- `Folder.keyMap` derives the key map with `deriveIndexed(loads.blocks, loads.blocks, …)` (`zig/src/core/scope.zig` line 705). That second argument is the scratch, so the page allocator backs the `Keyer` (`fold.zig` line 648).
- The Keyer's own buffers are kept across terms (`clearRetainingCapacity`).
- Each non-ASCII, non-Tamil term runs `appendPiecesFull` (line 356), and `nfc.normalize` allocates on every call:
  - F's NFC (line 369) is the full path (`hasAnyCombiningOrDecomposable` is true for a precomposed `é`). It allocates `out` (`nfc.zig` line 60) and a code point list (lines 62-63). Its `toOwnedSlice` shrinks in place.
  - A's NFC (`fold.zig` line 431) runs on what is now ASCII and `dupe`s it (`nfc.zig` line 45).
- Three allocations a term, each a new mapping from the page allocator, touched once and unmapped.

The fault count says the same: 49,004 minor faults in the first query on `a12`, for 16,240 accented entries, is 3.02 a term.

**Not the cause:**
- Decomposition (`decomposeInto` appends to the kept `marks` buffer).
- The tables (binary searches, about 0.7 µs a term in all; below).
- The write path: K runs only in `KeyMap.deriveWith` (the first content or both query of each handle) and `fold.compute` (each query, on its own few tokens, in the query's arena over `malloc`: `abi.zig` line 273).
- The indexer tokenizes with `analyzer_v2.tokenizePositioned`, which S6-T34 itself gave a 32 KiB stack fallback (`analyzer_v2.zig` line 151). The title field resets an arena with `.retain_capacity` (`title_field.zig` lines 181-184).

So the cost is paid once per handle, at the first query, and again after every write, because a host reopens. It is not paid on every query or every write. The command line (`rpc.zig` line 72, the process's general allocator) does not pay it, by reading. Not run.

**By running** (12 interleaved rounds per base, medians, ms; "derive" is `deriveIndexed` timed by the probe; the hash is Wyhash over the map's keys, offsets and term numbers):

| base (validator's) | `m` first query | `p` derive | `c`: scratch from `malloc` | `s`: NFC transients on a 512-byte stack | faults in the first query, `m` / `s` | key map hash `p` = `c` = `s` |
|---|---|---|---|---|---|---|
| `a12` (12,000 files, half the terms accented) | 75.37 [75.01-76.70] | 74.64 | 13.59 (derive 12.70) | **12.62** (derive 11.72) | 49,004 / 288 | yes (16,269 entries kept) |
| `x6` (6,000 files, mixed scripts) | 51.91 | 49.76 | 12.44 (10.49) | **12.04** (10.09) | 28,832 / 208 | yes (12,588) |
| `t12` (Tamil) | 6.30 | 5.62 | 6.51 (5.65) | 6.54 (5.67) | 243 / 247 | yes (7,587) |
| `z12` (ASCII) | 3.19 | 2.30 | 3.21 (2.31) | 3.21 (2.30) | 185 / 186 | yes (86) |
| `z60`, `e120`, `pr48`, term-heavy 24k | 6.91, 12.34, 11.46, 106.33 | | | 6.88, 12.34, 11.47, 106.12 | equal | yes on all four |

`p` and `m` agree to within the spread on every base, so the probe costs nothing visible. The golden test of K, `zig test src/core/fold_test.zig` (`K equals the Python mirror's golden on every term, byte for byte`: 49,409 terms), passes on the `s` tree, and so do the 17 other tests that file pulls in.

**Per accented term:** about 4.5 µs before (74.6 ms less about 0.85 ms of ASCII entries, over 16,240), 0.67 µs after. ASCII is 27 to 34 ns. The residual is about 22 times an ASCII term, and it is the code path itself: per code point, `foldOutput` and `simpleFold` binary searches, then UTF-8 validation, the NFC pre-check, decomposition, ordering and composition, `isLetterOrDigit` range searches, and A's decomposition and second NFC. That is about seventy table searches for a word of eight letters.

**Do:**
- **Follow-up (re-scope ruling 19):** the next engine task builds the change, not a measurement first (section "The next task" below).
- **Before the merge:** the entry's accented sentence carries the cause (correction 4).

### R2, high: the first `ss_find`, and the app's first query, carry one-time costs nobody measured (checked by running; the app by reading)

`ss_find` loads the statistics groups and the position tables at its first call (`zig/src/ops/service.zig` lines 518-519). The position tables come "after validating the lexical section's positions and offsets" (`scope.zig` lines 914-931). That walk covers every position varint and every offset in the generation (`lexical_segment.zig` lines 459-500), and `buildPositionTables` walks both sections again (`postings.zig` lines 416-434). Both walks are proportional to the corpus's tokens.

Measured (8 rounds, warm, ms, medians):

| base | open | first `ss_query`, no roots (the app's other options, or none) | first `ss_query` as the app asks it (lexical, `candidate_k` 100, its roots named) | first `ss_find` | second `ss_find` | the first find's parts (`q` build: statistics / validate / tables) | footprint after open, then after the first find (MiB; the Python driver's own memory included) |
|---|---|---|---|---|---|---|---|
| `z60` (48,000 files) | 26.6-26.9 | 6.83 | 15.39 | 47.1 to 51.1 | 0.09-0.22 | 8.6 / 28.5 / 9.9 | 70.0, 84.2 |
| `m48` (48,000) | 32.1 | 15.3 | | 48.7 to 53.0 | 0.09-0.21 | 8.6 / 28.6 / 10.8 | 85.5, 103.4 |
| `pr48` (48,000 notes) | 39.9-40.4 | 11.51 | 24.83 | 75.1 to 79.5 | 0.32 | 13.1 / 47.2 / 14.4 | 107.1, 120.5 |
| term-heavy 24k | 75.3 | 105.8 | | 30.5 | 0.02 | 4.2 / 13.9 / 11.9 | 222.1, 265.1 |
| `a12` (12,000) | 6.8 | 75.4 | 77.4 (smoke, one round) | 11.2 | 2.1 | 1.7 / 6.8 / 2.6 | 25.6, 32.9 |

- With the roots named, the first query pays the statistics derive (8.6 / 13.1 ms), and a later first find no longer does (38.6 / 61.7 ms).
- A first query on both content and file names (`z60f`, my base with the channel) is 10.14 ms against 6.86 content-only: the file-name sections load in about 3.3 ms.
- A first `ss_evidence` costs what every later one does: 1.8 to 2.0 ms on `z60` for ten ids, 3.8 to 3.9 on `pr48`.

**What the app sends, by reading the app at its current main:**
- `ss_query` with `retrieval_mode` lexical, `candidate_k`, `roots` (the scope, when one is given) and `search_field` (`both` by default in its tool router), then `ss_evidence` of every result;
- `ss_find` from its find client and its tool router.

Which of these a person's first search after a start reaches was not checked.

So on natural text at 48,000 files, the first search after an open can cost 15 to 25 ms (roots), or 47 to 79 ms (a find), not 6.9 to 11.8.

**Do:**
- **Before the merge:** one sentence in the entry (correction 2).
- **Follow-up:** a measurement task (ranked list, item 2).

### R3, medium: the first Report's reading of what the app sends is not right (by reading)

"The Dart binding sends no options, so the default hybrid mode applies." The binding sends what its caller passes (`bindings/dart/search_simpli/lib/src/search_simpli_base.dart` lines 222-228), and the app passes four options (R2). The builder's own variant table already held the consequence: "option `roots`" +10 ms at term-heavy 48k. On natural text that is +8.6 and +13.3 ms (R2), more than the whole first query the table prints.

**Do:**
- **Follow-up:** the orchestrator's next ruling says the app's first query names its roots and is lexical. The task that measures R2 times that query.

### R4, medium: the term-heavy "update with nothing changed" (466.6 ms) was measured in place, through a symlink, on S6-T52's base (checked by reading the files and rows)

- The validator's `idx/b48000` is a symlink to S6-T52's `base/b48000`.
- Its `brun.py` clones `idx/NAME` with `cp -c -R <symlink> <run>`, which copies the link, not the folder.
- Each of the set `B3-b48000`'s 17 runs (one discarded, 16 rounds) therefore applied its update to S6-T52's base itself, one on top of the other.
- Round 1's report says `"generation": 3`. The base now holds generations 1 to 18, generations 2 to 18 written on 18 Dec in ten seconds, and `MANIFEST` names generation 18.
- The rows' sha and bytes were read from `lexical-2`/`documents-2` every time (the driver assumes generation 2), so they describe the warm-up's output only.

No figure is wrong by much:
- generation 18's lexical and documents files equal generation 1's byte for byte (I compared the sha);
- 466.6 lies within 6 % of the builder's 490.7 and 493.0 on real clones.

But the cell is not "a new clone, warm". The base the task said is read only was written: 17 extra generations, 3.3 GB on disk where it held about 0.2.

**Do:**
- **Before the merge:** the cell becomes the builder's two sets (correction 3), as the 2,000-file cell already is.
- **Follow-up:** the orchestrator decides what happens to S6-T52's base (its generation 1 is intact; a later open reads generation 18).
- The standing rule gains: never clone a symlink with `cp -c -R`; clone the real path.

### R5, low: "a later query" is one call with an unstated mix; a host's later search is a query and its evidence (checked by running)

The row is the median of queries 11 to 23, half of them misspellings (V8, accepted as wording by ruling 22 but not carried into the table). A host that shows results asks `ss_evidence` after each query. That call is 1.8 to 3.9 ms on these bases, 10 to 30 times the query.

**Do:**
- **Before the merge:** correction 5.

### R6, low: two phrases in the entry are not as written (by reading)

- "that read 'small files of 1 to 3 KB of invented words'" is not a quote from `docs/measured-baseline.md`; no entry above uses it. The cells say "small files". The phrase is the 0.13.14 changelog's.
- "the same shape without accents" is `z12`: the first 12,000 files of `z60`, 61,344 terms against `a12`'s 32,416, from another vocabulary. It is a base of the same generator with more terms: a conservative comparison, not the same shape.

**Do:**
- **Before the merge:** corrections 1 and 4.

### R7, low: an update's time moves 10 to 20 % between sets on the same base (checked by running)

On the validator's `z60` and `pr48` (8 runs each, warm clones, empty batch, `m`), the update with nothing changed took 286.4 ms [283.2-287.6] and 364.5 [361.1-373.4]. The table has 251.5 and 309.4. The bytes written are exactly the table's: 139,499,603 and 148,602,971. The same cell differs by 14 and 18 % between my set and the validator's, as `n2000` differed by 11 % between the builder's two sets.

After the update, the reopen took 26.8 and 40.1 ms and the first query on the new generation 6.8 and 11.5. A person who writes then searches waits about 320 and 416 ms on this Mac.

**Do:**
- **Follow-up:** say beside the update rows that they are good to about 20 % from set to set (or with correction 3, if the orchestrator prefers).

### R8, low: by reading, a removal or a shift changes the delta that straddles it, not only the first gap

`mergeStreamedMode` (`apply.zig` lines 3311-3317) codes each list as gaps from the previous document of the same list. A removed document, or a change that moves later document numbers, changes:
- the first gap of every list that lies wholly after it;
- the one gap that straddles it in every list with postings on both sides.

On term-heavy text (one posting a list) only the first case exists. On natural text, 255 postings a list at `zs48000`, most common lists straddle. The first Report's "copying a kept list needs a patch of its first gap" holds only for term-heavy text. An append at the end changes no old gap, which is why V3's prefix share is 96 %.

**Do:**
- **Follow-up:** the append-copy task (ruling 21) takes adds at the end as its case. A removal needs a splice at the straddling gap, not only at the first.

### R9, low: where an earlier record reads as a library's figure (by reading; nothing changed)

- **No word yet:**
  - `bindings/dart/search_simpli/CHANGELOG.md`, the 0.13.14 entry (line 6): "a base of N small files of 1 to 3 KB of invented words", with `ss_open` 168 ms and the update 0.54 s at 48,000 files, and no word that the text is term-heavy;
  - `docs/measured-baseline.md`, the S6-T53 entry (line 153), the same figures.
- **Already said:**
  - the 0.13.11 to 0.13.13 changelog entries (lines 14, 23 and 31: "nearly every token a new term");
  - `docs/zig-engine-api.md` line 115;
  - the S6-T35 to S6-T39 entries of the baseline (each names "term-heavy" or "natural").

The new entry's first sentence covers S6-T49 to S6-T53 in the baseline.

**Do:**
- **Follow-up:** with the next release's changelog, one clause under 0.13.14 ("term-heavy text: see S6-T54's entry").

### R10, nit: one scratch path in the task file is not written as `SCRATCH/…` (by reading)

Line 645 names S6-T49's scratch by its folder (`…/s6t49/gen.py`, under the agents' scratch folder). The home-path check passes, since it is not a home path, but the standing rule writes agents' scratch as `SCRATCH-…/`.

**Do:**
- **Follow-up**, or with the corrections.

## Hygiene (checked by running on `bf5b7b8a`)

- `python3 -I scripts/check_no_home_paths.py`: prints nothing.
- `check_requirements.py`: OK. `check_layers.py`: OK (808 tests in 88 files).
- `git diff --check 6303fca5 bf5b7b8a`: clean.
- `source_digest.py` = `native/SOURCE-SHA256` = `7f0795cd…ae64`.
- No home path, machine or person's name in the two files. Invented words and repository fixture names only.

## Rulings 14, 15, 19, 20 and 21, weighed

- **14 (nothing built for ASCII):** right. The ASCII key pass is 1.7 to 11.7 ms at 48,000 files and the filter saves 0.7 to 7.1 ms on the Mac. No candidate on ASCII text passes the absolute bound.
- **15 and 20 (the filter ready, not built):** right. I would not build it now. It is exact and its proof is done, but it saves under 10 ms on every base measured. "Rule the smallest change" argues against riding it along with R1's fix, which touches the same loop.

  Its fate belongs with the phone's figures:
  - the repository's records give **no** Mac-to-phone factor (I searched `docs/` for iPhone, Pixel and Android figures in ms and found none paired with a Mac figure);
  - so the 10 ms bound on a Mac figure is a Mac bound;
  - a factor of two or three, which is not a measured figure, would carry `m48`'s 7.1 ms across it.

  R1's fix needs no factor: it saves 62.8 ms on a 12,000-file Mac base.
- **19 (the accented cost next):** right in priority, wrong in shape now. The cause is tested (R1), so the next task is a build with a stop point after the identity proof, followed by a measurement of the residual and of a Latin fast path.
- **21 (append-copy recorded):** right. R8 narrows it to adds at the end.
- **D9 (not decided here).** On natural text at 48,000 files on this Mac, an update that changes nothing:
  - costs 230 to 365 ms (my sets and the validator's) and writes 139.5 to 148.6 MB, the whole generation;
  - is then followed by a reopen (27 to 40 ms) and first uses again (7 to 25 ms for the first query, 39 to 79 for a first find).

  How often the app sends an empty batch, or an update that changes nothing, was not checked. That frequency decides whether D9 is the largest item for a phone, since it is the largest single figure here and the only one that writes. The open is the next largest one-time figure on natural text (27 to 42 ms warm, 58 to 76 on a new clone).

## The next task (point 2): the accented key pass

**Cause** (tested): `nfc.normalize` allocates three times per accented term, and the key map's scratch is the page allocator (`scope.zig` line 705, `abi.zig` line 75, since `63e52031`). Each allocation is a new mapping, a fault and an unmap: 3.02 faults a term measured, about 3.9 µs of the 4.5.

**Smallest change** (tested in scratch, `SCRATCH-R/patch-s.diff`, six lines in `fold.zig` only). In `appendPiecesFull` and in `finishPiece`, wrap the allocator of the two `nfc.normalize` calls (and their frees) in `std.heap.stackFallback(512, a)`, the pattern S6-T34 put in `analyzer_v2.tokenizePositioned`. A term longer than the buffer falls back to the same allocator as today.

- Rejected alternative: a `malloc` scratch in `Folder.keyMap` (`patch-c.diff`, one line, 13.6 ms). It works, but it reverses S6-T34's rule for a handle's memory.
- Not recommended as the first step: an arena in `deriveWith`. The Keyer's buffers live in the same allocator, so an arena reset would free them.

**Risk to answers:** none by construction. An allocator does not enter an output byte: `normalize` writes computed code points into whichever buffer it was given.

**Proof of byte identity:**
1. the K golden test (`fold_test.zig`, 49,409 terms) passes unchanged;
2. the key map's keys, offsets and term numbers hash-equal before and after on every base at hand. Done here on eight: `a12`, `x6`, `t12`, `z12`, `z60`, `e120`, `pr48` and term-heavy 24k;
3. the 48-query answer digest of the earlier tasks;
4. the natives rebuilt and the stamp moved as usual.

Add a regression test: `deriveWith` over N accented terms through a counting allocator, asserting the number of allocations does not grow with N (today it is 3N plus a few).

**What to measure:**
- the first query, its faults and the footprint's peak on `a12`, `x6` and a 48,000-file accented base (none exists yet), before and after;
- the remaining 0.67 µs a term, split by stage.

Then, at a stop point, whether a Latin fast path is worth building. That path would cover a term of `[a-z0-9]` and lowercase precomposed Latin letters whose F is themselves and whose A is one ASCII letter or the eight-letter table. `ß`, whose F is `ss`, stays on the full path. It would remove most of the 0.67 µs and needs an exhaustive differential proof against `appendPiecesFull` (every such code point alone and in pairs with `[a-z0-9]`, plus the golden).

**How accented text enters a library** (what is known, and what is a guess):
- **Known, by reading:** the analyzer keeps accented letters in terms, and they come from names of people and places, loan words (café, résumé, naïve), and text in another Latin-script language. File names count too: each title-field token is an entry.
- **Guess, not measured:**
  - an English library of 48,000 files holds hundreds to a few thousand accented terms: 0.4 to 13 ms today on the Mac, 2 ms or less after the change;
  - a French, Spanish, German or Vietnamese library holds a large share: at 100,000 accented terms, about 450 ms today and 67 ms after.

The `a12` base (half its terms accented) is the only accented base measured, at 12,000 files.

## What the engine should do next, for a phone host (ranked)

1. **R1's fix** (above). Saves 62.8 ms of a 75.4 ms first query on `a12` and 39.9 of 51.9 on `x6`, byte-identical, with ASCII and Tamil unchanged.
   - Needs from the maintainer: a patch release only.
2. **The first-use loads that are not the key map** (R2): the statistics groups (8.6 to 13.1 ms at 48,000 natural files, paid by the first query that names roots or the first find), the positions validation (28.5 to 47.2) and the position tables (9.9 to 14.4). First measure which of these the app's first search reaches. Candidates, by reading, none measured:
   - skip the statistics derive when the scope is every document of a single root and label set;
   - one walk instead of two (validate and build together);
   - validate each term's positions at first use instead of all at the first find;
   - write the tables at write time (a format change).

   Needs from the maintainer: whether the whole-section validation at the first find, an integrity choice of S4-T1, may become per-term or move to the write.
3. **The phone's own figures** (ruling 18; the app's open line). They gate every first-query and open item below. No phone was used here.
   - Needs from the maintainer: the install and the phone.
4. **D9.** The largest single figure on natural text, and the only one that writes (above).
   - Needs from the maintainer: the decision. The engine needs from the app how often it sends a no-change batch.
5. **Where the open's 27 to 42 ms and 70 to 107 MiB go on natural text.** By reading, the open checksums both mapped sections and decodes every term entry and every posting into its block (`snapshot_open.zig` lines 386-400). Never taken apart on natural text.
   - Needs from the maintainer: nothing for a measurement.
6. **The append-copy** (ruling 21), for adds at the end only (R8). At most about a quarter of a 366 to 388 ms call.
   - Needs from the maintainer: nothing for a measurement.
7. **`ss_evidence` per search** (1.8 to 3.9 ms for ten ids, every search the app makes).
   - Needs from the maintainer: nothing.
8. **Last, until the phone's figures say otherwise:** the title field's derive on long names (8.9 to 10.1 ms) and the ASCII fold key filter (1.3 to 7.1 ms).

## What was not measured and matters (point 5)

- **A phone:** none used. Every figure here is this Mac's, and no Mac-to-phone factor is recorded in the repository.
- **An evicted cache:** "cold" here and in both Reports is a new clone.
- **A real library:** none. Every base is generated.
- **Memory on natural text:** partly. My rows give the footprint after the open and after the first find (table in R2). Neither the first query's peak nor a merge's memory was taken on natural text.

**What gates what:**
- R1's build is gated by nothing: the Mac shows it, and the proof is byte identity.
- The first-find, open and filter work is gated by the phone's figures and an evicted-cache run.
- D9 is gated by the maintainer's decision.

## Corrections to the table (exact text; all before the merge, in `docs/measured-baseline.md`'s S6-T54 entry)

1. Old: `The cells of S6-T49 to S6-T53 above that read "small files of 1 to 3 KB of invented words" are term-heavy`
   New: `The cells of S6-T49 to S6-T53 above that say "small files" (and the 0.13.14 changelog's "small files of 1 to 3 KB of invented words") are term-heavy`
2. Old: `and the title field's derive (0.8 ms at 12,000 files, 3.0 at 48,000, 8.9 with long hyphenated file names; 10.1 on the prose base).`
   New: ``and the title field's derive (0.8 ms at 12,000 files, 3.0 at 48,000, 8.9 with long hyphenated file names; 10.1 on the prose base). That is `ss_query` with no option. Other first uses are once a handle too (the review, 8 rounds): a first query that names its roots, as the app's does, derives the statistics groups (15.4 ms on the 60,000-word base, 24.8 on prose), and the first `ss_find` validates and tables every position (47 to 53 ms on the 60,000-word and mixed bases, 75 to 79 on prose; 0.1 to 0.3 ms the second time).``
3. Old: `| an update with nothing changed | 466.6 | 251.5 |`
   New: `| an update with nothing changed | 490.7 to 493.0 (two sets) | 251.5 |`
4. Old: `the first query is 71.5 ms, about 4.2 microseconds an accented term, against 3.2 ms for the same shape without accents;`
   New: `the first query is 71.5 ms through the library, about 4.2 microseconds an accented term, against 3.2 ms for a base of the same generator without accents (61,344 terms); the cause is the library's allocator, not the text (three page mappings a term in the key pass): with the same allocations on the stack the review measured 12.6 ms and the same key map;`
5. Old: `| a later query | 5.9 | 0.13 |`
   New: ``| a later query (`ss_query` alone, median of queries 11 to 23, half of them misspellings) | 5.9 | 0.13 |``

## What I did not check

- A phone, Android or Linux.
- An evicted cache.
- Cold cells of my own.
- A 48,000-file accented base.
- The command line's first query on accented text (by reading only).
- The merge's timings and slot tables (by reading of `mergeStreamedMode` only; the Reports' and the Validation's figures were not rerun).
- The bytes-kept tables.
- The 24,000-file update cells.
- The exhaustive filter check (not rerun; read in Validation 1).
- Which of the app's calls a first search reaches; whether the app sends empty batches.
- The memory peak of the controls (the stack buffer adds 1 KiB of stack, by reading).
- The full `zig build test` on the control tree (only `fold_test.zig` and the files it pulls in).
- The second Report's prose base build and the repository fixture rows.
- D9 itself.
