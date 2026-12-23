**MAY MERGE WITH FOLLOW-UPS.**

# Review of S6-T55: the accented key pass on the stack, and the hint's one call line (18 Dec 2026)

The change is right, and the key does not move. Part 1 hands no slice of the stack buffer past its frame, frees every block through the allocator that made it, and gives the same key as `main` for 3,018,480 adversarial strings. The ReleaseSafe build agrees too. On my own runs the accented first query drops from 84.2 to 15.0 ms. The gain also shows on the app's kind of first query (roots named): 86.1 to 16.5 ms. ASCII text does not move, and neither does the peak footprint.

Part 0 now has one call line. With Part 0 applied alone to `main`, all four libraries the package's tool builds are byte-identical to `main`'s, so the shipped hint did not change by a single instruction.

Three things are wrong, and none of them is in the product code:

- **R1.** The changelog says a later query runs none of the changed functions. It does: every query keys its words through them.
- **R2.** "About 300 bytes" is not the buffer's reach. The reach is about 84 bytes for a run of accented, Greek or Vietnamese letters, about 365 bytes when the accents lie among ASCII letters, and 514 bytes for Cyrillic.
- **R3.** The long-term test's new count does not show that the fallback was taken. With the buffer at 8 KiB no fallback is made, and all 810 tests still pass.

**Before the merge** (the changelog only; it is not one of the files the stamp covers, so the stamp does not move): R1's sentence and R2's two clauses. The exact old and new text is under "Corrections". **Follow-ups:** R3's test, R4, and the list under "What else runs once a handle".

**What was reviewed.** Branch `verify/S6-T55-r1` at the task head `184ddf89`, against `main` at `576adba1` (0.13.14).

- **Read whole:** the task file (rulings 1 to 13, both Reports, Validation 1) and the diff.
- **Read for the claims:** `fold.zig` (K, the key map, `compute`); `nfc.zig` (`normalize`); Zig 0.16's `StackFallbackAllocator` and `FixedBufferAllocator`; `snapshot_open.zig`; `scope.zig` (the first-use loads); `title_field.zig` (`derive`); `abi.zig` (the handle's allocators); the Dart binding; the app's engine file (`search_simpli_engine.dart`).
- **Built:** in tree copies under SCRATCH-R, each with its own caches, through the gate.
  - The package's own `tool/build_native.sh` on `main`, on the head, and on `main` with the head's `snapshot_open.zig` only.
  - A key harness on `fold.key` and `Keyer.appendWord`, built against `main` and the head.
  - A reach probe: the head with a counter on the two buffers' fallback.
  - Twelve plants, each running the whole Debug suite.
  - A ReleaseFast library of one plant.

## Findings

### R1, low: the changelog says no later query runs the changed functions; every query does (by reading; measured as unchanged)

The 0.13.15 entry reads: "the change is in no function a later query runs".

That is wrong. `fold.compute` (`fold.zig` lines 810-865) runs on every query with the fold on, which is the default. For each distinct query word it calls `keyer.appendKey`, then `appendKey` again on the term equal to that key, then `appendVerbForms` → `appendWord`. All three go through `appendPiecesFull` and `finishPiece` whenever the word holds a non-ASCII letter. The allocator there is the query's, `malloc` (`abi.zig` line 60).

So every later query on an accented word now normalises on the stack. That costs nothing measurable:

- the later-query medians are equal in my cells (below) and in both earlier sets;
- the harness covers exactly these functions, with the same keys and the same `appendWord` words.

The words still matter. A maintainer reading the entry would take the query path as untouched, and it is not.

- **Do (before the merge):** the sentence under "Corrections" (1).

### R2, low: the buffer's reach is not "about 300 bytes"; it depends on what the term is made of (measured)

The figure of 300 came from Validation 1's count: 24 allocations for 50 terms at 302 bytes, against 12 at 7 bytes. Those counts mix two things:

- the fallback;
- the growth of the Keyer's own lists and of the output list (`fold.key` makes a fresh Keyer each call).

I put a counter on the fallback alone, in a scratch copy of the head (`SCRATCH-R/hk-probe`, `reach.zig`). For each kind of term below, the counter gives the shortest term that falls back, built by repeating a unit (ReleaseFast, page allocator):

| term | first fallback at | fallbacks at about 600 bytes |
| --- | --- | --- |
| ASCII with one `é` | 365 B | 2 |
| `café` repeated; `aé` repeated; `e` + U+0301 repeated | 365, 366, 366 B | 1 |
| `é` repeated (precomposed) | 84 B | 2 |
| `ệ` repeated (Vietnamese, stacked) | 84 B | 2 |
| `ά` repeated (Greek with tonos) | 84 B | 4 |
| `я` repeated (Cyrillic) | 514 B | 2 |
| `straße` repeated | 518 B | 1 |

The cause, by reading `nfc.normalize` (`nfc.zig` lines 60-95), is one buffer holding two things:

- **the output:** the text's length plus 16;
- **the code points of each region that can change:** four bytes per decomposed code point.

ASCII letters end a region. A run with no ASCII letter is one region, decomposed: `é` × 42 is 84 bytes of text, 84 code points and 336 bytes of list. Cyrillic has nothing to decompose, so it takes the copying fast path and fills the buffer to its 512 bytes.

**Is 512 the right size?** Yes, for what the bases hold.

- By my count of distinct words in the validator's folders, every generated base has terms of at most 33 bytes (`SCRATCH-R/res/tlen.txt`):
  - `a12`: 38,412 terms, median 11, max 16;
  - `x6`: 91,374 terms, max 33;
  - `t12`: 30,242 terms, max 33;
  - `z60`: 66,652 terms, max 15;
  - `a48`: 117,329 terms, max 16.
- Only `v1`'s planted long terms are over 300 bytes (135 of 14,929).
- Natural words are far below even the 84-byte limit. A Greek or Vietnamese word of 42 letters is not natural text.
- No change to the size is asked. Only the words.

- **Do (before the merge):** the changelog's two clauses, under "Corrections" (2) and (3).
- **Do (follow-up, with R3):** the test's comment (`fold_test.zig`, "by measurement the buffer serves terms up to about 300 bytes") says the same.

### R3, low: the long-term test's count does not show the fallback (measured: plant k7 survives)

Ruling 10 asked the long-term test to show, through the counting allocator, that its long terms really allocated.

The test compares the total allocations for the 600-byte term against the same term cut to 40 bytes. A 600-byte term grows the Keyer's lists and the output list in more steps than a 40-byte term does, whether or not the fallback is taken.

Plant k7 sets both buffers to 8,192 bytes. My probe built the same way shows **0** fallback allocations for every 600-byte kind in the table above (`SCRATCH-R/res/reach8k.txt`), yet the whole Debug suite passes (801/810). The builder's plant r3 (the terms cut to 20 letters) is caught only because cutting the terms makes the two counts equal.

The key is still checked, so this is a test that says more than it sees, not a defect in the product.

- **Do (follow-up):** count what the buffers hand to their fallback, not the total. One way: key the long term once through `Keyer.appendKey` into a list kept between calls, then count a second keying of the same term.
  - With no fallback, the second keying makes **0** allocations, because every list is already large enough.
  - With the fallback taken, it makes at least 1.
  - Plants: the 8 KiB buffer (must fail), and the terms cut to 20 letters (must fail).
- The test file is not covered by the stamp (`*_test.zig` is excluded by `tool/source_digest.py`), so this moves no native and no stamp.

### R4, info: Part 0's types, and what the tests cannot see (by reading; measured by bytes and one plant)

**The types.**

- On every target the package builds, the hook's types match the system call's: address `*align(page_size) anyopaque`, length `usize`, advice `u32`, result `c_int` (`std.c.madvise`, `c.zig` line 10437). That covers macOS, iOS and Android, which link libc, and every test build, which links libc too (`zig/build.zig` lines 72-76).
- For Linux without libc (`std.os.linux.madvise`, `linux.zig` line 2827), the address is `[*]u8` and the result `usize`, and those come from the signature. Length and advice are written out as `usize` and `u32`, which is the same.
- The calling conventions differ: `MadviseFn` is a Zig function, the system's an `extern "c"` one. That changes nothing in how the one argument list is coerced.
- The hook's kernel branch (a negative errno) is compiled by no test build of the project, since every test build links libc.

**The shipped code.**

- With the head's `snapshot_open.zig` alone applied to `main`, all four libraries `tool/build_native.sh` builds are byte-identical (`cmp`) to `main`'s: the macOS dylib, the Android `.so`, the iOS framework binary and the `x86_64-linux` library. `main`'s three natives are also byte-identical to its committed ones.
- **What that proves:** Part 0 changed no shipped instruction on any target.
- **What it does not prove:** that the shipped call is right. That rests on S6-T53's review and on reading.
- The head's committed natives are byte for byte what I rebuilt from a fresh cache. In the head's macOS library there are two calls to `_madvise`, each with `w2 = 3` (`WILLNEED` on Darwin), read from `otool -tv`.
- No test symbol is exported: `nm -gU` shows 21 exports, none named for a test.

**What the tests see.** My plants on the call line and around it are caught: r1 (the empty-range return removed), r2 (the site recorded after the call) and r4b (the section number dropped).

Plant r3 survives: it replaces the shipped branch of `callee` with a function that does nothing, and 801/810 tests pass. This is by construction, as ruling 11's sentence says. Its ReleaseFast macOS library is 2,094,840 B against 2,094,920 B and differs from the head's, so only a byte comparison with a known build would see it.

No test replaces `test_madvise`. Both tests that set `test_advice_refused` restore it with `defer` (`mapped_sections_test.zig` line 178, `update_release_test.zig` line 688).

- **Do:** nothing.

### R5, info: plants that survive in Part 1 (measured)

Three plants of mine pass the whole suite. Each is a lifetime or sharing fault that a single-threaded Debug suite cannot see:

- **k3:** the buffer declared inside the non-ASCII block, so its scope ends before the piece's last use and before the deferred free;
- **k4:** one buffer at file level, shared by both sites and every thread;
- **k6:** the piece freed only on the two success returns, so an error return leaks a fallback block.

The head has none of them. By reading:

- both buffers are declared at function scope, before the deferred free;
- `normalized` is dead after `decode` copies it, and `piece` is copied into `out` by `appendSlice`;
- every free goes through `na`, and an error out of `nfc.normalize` is freed by its own `errdefer`;
- neither function is reachable from itself (`decomposeInto` recurses, with no buffer);
- each thread has its own frames.

The faults that are visible are caught:

- k1 and k2: the free before the last use. Zig's `Allocator.free` writes undefined over the block in a Debug build, so 23 and 10 tests fail.
- k5: `na` used for the Keyer's kept code-point list (13 crash with "Invalid free").

- **Do:** nothing now. If the two functions are restructured, keep each buffer at function scope.

## Plants

Each plant is a tree copy of the head under SCRATCH-R/t-NAME, its diff in SCRATCH-R/plants. Each ran `zig build test --summary all` (Debug) with its own cache, through the gate. NONE, the head, passes: `17/17 steps succeeded; 801/810 tests passed (9 skipped)`, with `S5-T4 K golden: 49409 terms (42593 same, 6816 changed) equal`.

| plant | what is written | result |
| --- | --- | --- |
| k1 | `appendPiecesFull`: `na.free(normalized)` before `decode` (free before the last use) | caught: 778/810, 23 failed (fold groups, fuzzy, query report) |
| k2 | `finishPiece`: `owned` freed right after `piece = owned.?`, before it is appended | caught: 791/810, 10 failed (the golden, the long-term test, R's golden, fold groups) |
| k3 | `finishPiece`: the buffer declared inside `if (!isAscii(piece))`; its allocator kept for the deferred free | **survives**: 801/810 |
| k4 | one `StackFallbackAllocator(512)` at file level, reinitialised at both sites (shared by the sites and by threads) | **survives**: 801/810 |
| k5 | `decode(na, ...)`: the stack allocator used for the Keyer's kept list | caught: 786/810, 13 crashed ("Invalid free"), 2 failed |
| k6 | `finishPiece`: the deferred free replaced by frees on the two success returns (an error return leaks) | **survives**: 801/810 |
| k7 | both buffers 8,192 bytes (no fallback for the long-term test's terms; 0 fallbacks by the probe) | **survives**: 801/810 (R3) |
| r1 | `if (range.len == 0) return;` removed | caught: 800/810, "S6-T53 ruling 20: a range of no length is not advised" |
| r2 | `test_advice_site` set after the call | caught: 798/810, the three ruling 12 tests (O), (U), (U refused) |
| r3 | the shipped branch of `callee` a function that returns 0 | **survives**: 801/810 (by construction, R4); its macOS library differs from the head's |
| r4 | the site record's section written as `0` | did not compile (`which` then unused); replaced by r4b |
| r4b | the site record's section written as `which * 0` | caught: 798/810, the same three tests |

## The key, end to end (measured)

**The harness.** `SCRATCH-R/drv/keyharness.zig` is copied into `zig/src/core/` of a copy of `main` and a copy of the head and built `-OReleaseFast`; the head is also built `-OReleaseSafe`. Through the page allocator, as a handle's key pass, it runs `fold.key` and `Keyer.appendWord` on:

- **18,480 boundary strings:** 22 units repeated 1 to 420 times, bare and after `ab`. The units include `é`, `e` + U+0301, `É`, `ΐ` (folds to three code points), `ﬃ`, `ŉ`, `İ`, Hangul jamo, Tamil with virama, `я`, `ạ́`, `ᾀ`, `ß`, U+0344, `x` + U+0323, U+F900, U+212B, U+10400, U+FE0F and Devanagari with nukta.
- **3,000,000 random strings** of 1 to 359 code points from 45 ranges:
  - Latin-1 and Extended-A and -B, combining marks, Greek and Greek Extended, Cyrillic, Vietnamese;
  - ligatures, Hangul jamo and syllables, Tamil, Devanagari, Hebrew, Arabic, Thai, kana, CJK and CJK compatibility;
  - fullwidth, Deseret, math letters, emoji, variation selectors and joiners;
  - separators (4 % of positions), and an invalid UTF-8 sequence at about 0.25 % of positions.

**Totals.** 3,018,480 strings, 543,684 of them over 300 bytes, the longest 2,522 bytes. 2,660,922 keys were made and 357,558 were refused as invalid UTF-8.

**Result.** The hash of (outcome, length, bytes) is equal in all 13 blocks and in total (`181ebf8db64074cf`) for `main`, the head, and the head in ReleaseSafe (no safety panic). Wall time: `main` 166.0 s (83.1 s system), the head 85.4 s (18.6 s system).

**Why no allocator can enter a key byte** (by reading):

- every byte of `normalized` and `owned` is written by `nfc.normalize` before it is read: `appendSlice`, then `toOwnedSlice` of `items` only;
- the pass reads them only by `decode` and `appendSlice` copies;
- an allocation failure is the only way the two allocators could differ in effect, and the stack buffer fails less often.

The golden test passes on the head (above).

## Spot checks (measured)

The libraries are the package's own natives (`tool/build_native.sh`, fresh cache). The head's is byte for byte the committed one.

- **Driver:** the validator's `vrun.py` / `vdrive.py` (copied), on clones of the validator's indexes. Each base was cloned by its real path.
- **Runs:** warm, 16 interleaved rounds after one discarded. The 1-minute load was 1.78 to 2.11 at each start.
- **Reported:** medians; spread is max minus min.
- **The first query** is a misspelled word, so it runs the fuzzy scan and needs the keys.
- **The peak** is the lifetime peak of the physical footprint after the first query, the Python driver included.

| cell (what the text is made of) | `main` | head | head / `main` |
| --- | --- | --- | --- |
| `a12`: 12,000 files, 38,412 terms, every second word accented: first query, ms | 84.20 (spread 13.7) | 14.99 (9.1) | 17.8 % |
| `a12`: page faults of the first query | 57,720.5 | 307.5 | 0.53 % |
| `a12`: later query (median of queries 11 to 21), ms | 0.061 | 0.061 | equal |
| `a12`: peak, MiB (min to max of 16) | 27.6 (27.5 to 27.6) | 27.6 (27.5 to 27.6) | equal |
| `x6`: 6,000 files, 91,374 terms, mixed (accents, German, Turkish, Tamil, digits): first query, ms | 57.57 (12.2) | 16.00 (0.21) | 27.8 % |
| `x6`: faults; peak, MiB | 34,714; 23.3 | 244.5; 23.25 | |
| `z60`: 48,000 files, 66,652 ASCII terms of natural frequency: first query, ms | 6.846 (5.5) | 6.821 (0.49) | -0.4 % |
| `z60`: faults; peak, MiB | 626; 75.8 | 626.5; 75.85 | |

**First uses that are not a plain first query** (my driver `SCRATCH-R/drv/fdrive.py`): one handle, the first use timed, then the same use again.

- **The app's kind of first query** is a present word with `retrieval_mode` lexical, `candidate_k` 100 and `roots` `["r-legacy"]`. It runs without `search_field` "both", because these indexes have no filename index: with it the library answers `FilenameIndexUnavailable` and the app asks again without it.
- **The first `ss_find`** is `{"query": word}`.

| cell | `main` | head |
| --- | --- | --- |
| `a12`, the app's kind of first query (16 rounds), ms | 86.05 (spread 3.0), 57,730.5 faults | 16.53 (0.41), 316 faults |
| `x6`, the same (8 rounds), ms | 59.41 | 16.91 |
| `z60`, the same (8 rounds), ms | 15.02, 652 faults | 15.05, 651.5 faults |
| `a12`, first `ss_find` (16 rounds), ms | 13.66, 429 faults | 13.63, 427 faults |
| `z60`, first `ss_find` (8 rounds), ms | 45.47 (spread 1.4), 133 faults | 45.70 (2.1), 132 faults |
| second use: `a12` app's kind, `a12` find, `z60` find | 0.197, 2.289, 0.073 | 0.197, 2.289, 0.072 |

**What these show:**

- The gain reaches the app's own first query, because the fold, on by default, derives the key map there too.
- The first `ss_find` does not derive the key map. It neither gains nor loses, and its few faults (132 to 429) show that it does not pay a page mapping per item.

**Stack** (measured from `otool -tv` of the two macOS libraries):

- the only frames that changed are two that grew from 208 to 672 bytes, presumably `appendPiecesFull` and `finishPiece`;
- both are live at the deepest point, so the key pass needs **928 more bytes** of stack;
- the largest frame in the library is 61,440 bytes in both builds, and `analyzer_v2.tokenizePositioned` already puts a 32 KiB buffer on the caller's thread.

**How the host calls the library** (by reading):

- The Dart binding calls synchronously, on the caller's isolate.
- The app opens and queries on its main isolate (`search_simpli_engine.dart`, `_ensureOpen`, `handle.query`). Updates run on a helper isolate (`Isolate.run`, line 297).
- Neither repository records a thread's stack size.
- The validator ran the accented first query in Python threads of 32, 48 and 64 KiB.

## What else runs once a handle (for choosing the next tasks)

Ranked by what was measured. "Measured" means a figure from this review or S6-T54's review on a named base; "by reading" means not timed.

1. **The first `ss_find`:**
   - **Where:** statistics groups, position validation, position tables. `ops/service.zig` lines 516-519; `scope.zig` lines 903, 922 and 923; `lexical_segment.zig` `validatePositionSections`, line 463, allocation-free; `postings.zig` `buildPositionTables`, line 416.
   - **Measured:** 45.5 ms on `z60` and 13.6 ms on `a12` here, both builds; 47 to 79 ms on S6-T54's natural bases, parts 8.6-13.1 / 28.5-47.2 / 9.9-14.4 ms.
   - **Cause:** not a page mapping per item (132 to 429 faults). The work is a walk of every position varint, and the arena (`loads.allocator`) holds the tables.
   - **Candidates:** S6-T54's review, R2.
2. **The statistics groups on a first query that names roots:**
   - **Where:** `service.zig` lines 137-138, `scope.zig` line 903; the arena.
   - **Measured:** `z60` 15.0 ms against 6.8 for a first query without options, about 8 ms more. The two first queries differ in their word too (a present word against a misspelling), so the 8 ms is not the derive alone. On `a12` the head's 16.5 against 15.0.
   - **Cause:** real work, one pass over the postings.
3. **The key pass's normalisation on accented text:**
   - **Where:** `fold.zig` lines 356-452.
   - **Measured:** `a12` first query 15.0 ms on the head, against about 3.2 ms for an unaccented base of the same generator (S6-T54). This is the 0.67 microseconds a term left (ruling 13).
   - **Still falling back by reading:** terms longer than R2's reach still allocate through the page allocator, 1 to 4 times each by the probe. That is V3's 7 ms on `v1`'s 152 long terms.
4. **The key map's own working lists:**
   - **Where:** `fold.zig` lines 652-660 (Keyer lists, `buffer`, `entries`, `pool`) and 684-690 (three exact blocks), through `loads.blocks`, the page allocator.
   - **By reading:** geometric growth, so a mapping count logarithmic in the terms; the head's 307.5 faults for the whole first query on `a12` bound it.
5. **The title field's derive:**
   - **Where:** `scope.zig` line 724, `title_field.zig` lines 277-400, scratch through `loads.blocks`.
   - **By reading:** two arenas and tables sized up front. A non-ASCII file name goes through `analyzer_v2.tokenize` into an arena reset per name (`title_field.zig` lines 181-185), so no per-item mapping.
   - **Measured** by S6-T54's review on ASCII names only: 0.8 to 10.1 ms. Accented file names are not measured.
6. **A v1-format index:**
   - **Where:** `lexical_segment.zig` lines 385 and 561, a `StringHashMap` of every term through `std.heap.page_allocator`.
   - **By reading:** at decode, v1 only; growth is geometric. Not measured.

By reading, none of items 1, 2, 5 and 6 has the per-item page mapping that this task removed. Item 3's long terms are the one remaining place where it happens.

## The package and its words (by reading and by running)

- **Version:** `pubspec.yaml` 0.13.15. The root `README.md` sizes sentence names 0.13.15.
- **Natives:** sizes 2,094,920 B (macOS), 2,117,160 B (Android, and the example's `jniLibs` copy, equal by `cmp`) and 2,071,992 B (iOS binary), as `README.md` says.
- **Stamp:** `754cb4f6…532f`, equal to `tool/source_digest.py`, and to the stamp `build_native.sh` wrote in my rebuild.
- **The changelog's figures:** every one is in the builder's rows. I recomputed them from `SCRATCH/res/acc.jsonl` and `acc2.jsonl`:
  - `a12`: 75.08 to 13.18 ms, faults 49,093 to 281; set B 72.19 to 12.72;
  - `x6`: 57.16 to 15.64, faults 34,386 to 243; set B 57.08 to 15.75;
  - `a48`: 293.57 to 51.09; set B 286.76 to 51.38;
  - ASCII 6.796 to 6.820 ms (+0.4 %);
  - prose 11.687 to 11.694;
  - Tamil 6.127 to 6.112;
  - peaks equal to 0.1 MiB.
- **"Unchanged":** true for ASCII, prose and Tamil text.
- **"No index byte and no answer changed":** the builder and the validator showed it; my harness adds the keys.
- **"No phone, Android, Linux or Windows was measured":** true.
- **Wrong:** the clause in R1, and the reach in R2.
- **The hint's sentence:** right after ruling 11, and R4's byte identity backs it.
- **The two clauses added to earlier records** (the 0.13.14 entry and the baseline's S6-T53 line) say what S6-T54 found ("term-heavy, about 150 new terms a file"). The baseline's S6-T55 line is right as written.
- **For the app's maintainer:** the pin carries no change of answer, index or API. On accented text a reopen's first query is about a fifth of what it was. One thing to know: the long-term test does not prove the fallback (R3); the keys are right.

## The validator's work, weighed

**Strong:**

- twenty plants, four of them surviving, which found the real hole in Part 0 (V1);
- independent bases, among them a multi-script one with 152 long terms;
- answers through the committed natives;
- a reproducibility rebuild of all three natives;
- a first query in a 32 KiB thread;
- a new-clone cell and an update-then-reopen cell.

**Missed:**

- that `fold.compute` runs the changed functions on every query (R1);
- that its allocation counts at 302 bytes were mostly the Keyer's own growth, so "about 300 bytes" was the wrong figure to carry (R2);
- that a run of accented letters falls back at 84 bytes;
- lifetime and sharing plants (k3, k4) and the error path (k6).

**V3** is right: terms past the reach still allocate, 1 to 4 fallbacks each by my probe.

**Rulings 9 to 13:**

- Ruling 9 closed V1 as far as a test can. One line, plants r1/r2 caught; my r3 shows the selection's other branch, which only bytes can guard, and the bytes are unchanged.
- Ruling 10 closed V2's wording only in part (R2). Its test does not do what it says (R3).

## Corrections (exact text)

All three corrections are in `bindings/dart/search_simpli/CHANGELOG.md`, the 0.13.15 entry.

**(1)** R1.

Old:

> the change is in no function a later query runs, and the memory is not changed

New:

> a later query runs the changed functions too, for each query word with a non-ASCII letter (its key, the key of the term equal to it, and its verb-form word, through `malloc`), and a later query is not different on any base; the memory is not changed

**(2)** R2.

Old:

> those three buffers now come from a 512-byte stack buffer (which serves a term up to about 300 bytes; the allocator's own bookkeeping and the pass's other uses take the rest)

New:

> those three buffers now come from a 512-byte stack buffer (it holds the normalised text and, four bytes each, the code points of the parts that can change: it serves a term whose accented letters lie among ASCII letters up to about 365 bytes, a term with nothing to decompose (Cyrillic, `ß`) up to 512, and a run of accented, Greek or Vietnamese letters with no ASCII letter only up to about 84 bytes, measured by the review)

**(3)** R2.

Old:

> terms of more than about 300 bytes still make the three allocations

New:

> terms longer than the buffer serves still allocate as before

For R3, (4) is optional: the same entry's "a term of 600 bytes, which takes the fallback (counted through the allocator), gets the key written out by hand" can stay until R3's follow-up lands. If kept before it, the honest form is:

> a term of 600 bytes, which takes the fallback, gets the key written out by hand (the test's count of allocations does not yet tell the fallback from the pass's own lists growing)

The task file's Report sentences on "about 300 bytes" and Validation 1's V2 are records. They stay as written, and this review corrects them.

## What I did not check

- Android, iOS or Linux test builds of Part 0. I built only the release libraries for all four targets, and the Linux test build only by the validator.
- A phone, a real library, a cold cache (no purge), and the app's first query with `search_field` "both" on an index with a filename index.
- A thread smaller than 32 KiB, and the host's real thread sizes.
- `zig build test-abi`, the Python suite, `dart analyze` and `dart test`. The builder ran them and nothing they cover changed since.
- GitHub's four jobs.
- `a48`, `pr48` and `t12` cells myself. The builder's and validator's rows only.

## Hygiene (by running, at the head)

| check | result |
| --- | --- |
| `python3 -I scripts/check_no_home_paths.py` | prints nothing |
| `python3 -I scripts/check_requirements.py` | `Requirements register OK: …` |
| `python3 -I scripts/check_layers.py` | `check_layers: OK (50 files in layers, …; 88 files hold 810 tests, …)` |
| `git diff --check 576adba1 184ddf89` | prints nothing |
| `python3 -m unittest tests.test_native_freshness` | `Ran 3 tests`, `OK` |
| `native/SOURCE-SHA256` against `tool/source_digest.py` | equal (`754cb4f6…532f`) |
| `zig build test` (Debug, tree copy of the head) | `Build Summary: 17/17 steps succeeded; 801/810 tests passed (9 skipped)` |
| commit trailers, `38f1cd34..184ddf89` (10 commits) | exactly one `Co-Authored-By` each, no other trailer |
| invented words, home paths in the added lines | none found |

## How each figure was made

Everything is in SCRATCH-R:

- **Libraries:** `src-main`, `src-head` and `src-p0` (each `git archive`; `src-p0` is `main` plus the head's `snapshot_open.zig`), each built by `tool/build_native.sh` with its own `ZIG_LOCAL_CACHE_DIR` and `ZIG_GLOBAL_CACHE_DIR`. Logs: `natives-*.log`.
- **Key harness:** `drv/keyharness.zig` in `hk-main` and `hk-head`. Outputs in `res/kh-*.err` and `res/kh-*.blocks`.
- **Reach probe:** `hk-probe` (512) and `hk-probe8k` (8,192), `reach.zig`. Outputs in `res/reach*.txt`.
- **Plants:** `drv/plant.py`, trees in `t-*`, logs in `plant-*.log`, diffs in `plants/`.
- **Timing:** `drv/vrun.py` / `vdrive.py` (copied from the validator) and `drv/frun.py` / `fdrive.py` (mine); rows in `res/acc.jsonl` and `res/first.jsonl`; medians by `drv/summ.py`.
- **Term lengths:** `drv/tlen.py` over the validator's folders.
- **Disassembly:** `otool -tv`, in `res/dis-*.txt`.
