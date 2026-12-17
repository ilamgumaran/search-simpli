**MAY MERGE WITH FOLLOW-UPS.**

# Review of S6-T51 Part 2: the fresh documents' token lists released (16 to 17 Dec 2026)

The engine change is correct. I traced every caller that receives the token arena, and no path reads a token list after a release. The spilled merge is given `null`, and that is the one call a second merge can follow. The guard is the standard map's real limit.

Every file of every generation was byte-identical to `main`'s on paths neither agent ran:
- my own mixed corpus, fresh and through three updates in a row, with both analyzers;
- the same four calls with every scratch file refused, which forces the in-memory streamed merge, the path that receives the arena on an update;
- the decoded carried merge, over two older-form fixtures with 400 of my files added;
- one fresh build and one update through each committed macOS library.

The three committed natives are byte-identical to a build of the head, **the iOS framework binary included**.

**What is not guarded:** this task's gain. If the release is removed, all 787 tests still pass in Debug (R1). A 20-line deterministic test catches that, and it passes on the head.

**Before the merge (words only, no code, no restamp):** one phrase in `docs/zig-engine-api.md` and `docs/measured-baseline.md` (R2). **Follow-ups:** R1 and R3 at the next engine change; R4 to R7 are information.

**What was reviewed.** Branch `verify/S6-T51-r1` at the task head `79938c29`, against `main` at `0aa5ba79` (0.13.11).
- **Read whole:** the task file (rulings 1 to 30, the Report of Part 1, the Report of Part 2, Validation 1); `git diff 0aa5ba79 79938c29` of every text file.
- **Read in `zig/src/core/apply.zig` at the head:**
  - `buildPositionalMerged` (2239 to 2278), `verifiedFirst` (2289 to 2297), `mapCapacityHint` (2334 to 2346), `buildPositionalFresh` (2348 to 2516);
  - `mergeCarried` (2654 to 2880) and `mergeStreamedMode` (3053 to 3400): parts (a), (b) and (d), and every `.fresh` arm;
  - `buildGeneration` (4002 to 4330), the call in `applyParsed` (1320 to 1340), and `write_scratch.zig` (1 to 300).
- **Read in the installed Zig 0.16.0 standard library:**
  - `heap/ArenaAllocator.zig`: `deinit` 51, `reset` 112 to 140;
  - `hash_map.zig`: `capacityForSize` 734 to 738, `ensureTotalCapacityContext` 745 to 750, `growIfNeeded` 1293 to 1296, `grow` and `allocate` 1427 to 1480;
  - `math.zig`: `ceilPowerOfTwo` 1228 to 1239;
  - `compiler/build_runner.zig` 1381 to 1389 and 1442 to 1524, and `Build/Step/Run.zig` 1539 to 1544;
  - `scripts/check_test_counts.py`, `.github/workflows/checks.yml`, `native-package.yml`, `tool/build_native.sh`, `tool/check_native.sh`.

Written by the reviewer (Opus 5.5). `SCRATCH/` is my scratch folder outside the repository. The two agents' folders and corpora were only read; nothing was deleted.

**What I ran** (macOS arm64, Zig 0.16.0):
- Every build and every measured or indexing command went through the machine's gate, one at a time, in the foreground. The 1-minute load was 1.30 to 3.91 between 23:50 and 00:25.
- `searchd` was built ReleaseFast from `git archive` of each commit into new folders.
- Plain Debug `zig build test` of the head and of `main`.
- Three plant copies of the head, plus two copies carrying a proposed test.
- Two copies (main and head) that refuse every scratch file and print the merge path.
- One `zig build lib -Doptimize=ReleaseFast` of the head, and the iOS framework's link done by hand.
- The checks of item 5.

## Findings

**R1. This task's gain is guarded by no test. With the release removed, the build passes all 787 tests. A deterministic test of about 20 lines catches it. Follow-up, at the next change under `zig/`.** I agree with ruling 28 that no footprint test should be added. I do not agree that nothing should guard the release.

- **Plant C** (`SCRATCH/plant-c`): line 2424, `if (token_arena) |arena| _ = arena.reset(.free_all);`, replaced by `_ = token_arena;`. This puts back exactly `main`'s memory on every fresh build. Debug `zig build test --summary all`: `17/17 steps succeeded; 778/787 tests passed (9 skipped)` (`SCRATCH/test-plant-c.log`), so nothing fails.
- **Plant A** (`SCRATCH/plant-a`): `buildGeneration`'s final reset (4294) changed to an `errdefer`. Also `778/787 passed` (`SCRATCH/test-plant-a.log`).
- **Why no test sees either.** The unit tests that call `buildPositionalFresh`, `mergeCarried` and `mergeStreamed` directly all pass `null`. The tests that go through `buildGeneration` check bytes and errors, and S6-T36's tally tests (`zig/src/tests/apply_test.zig` 3428 to 3515) read `tally.live` only after the call, and test (c)'s bound on `tally.peak` still holds with the release removed (plant C passes it).
- **The test that would catch plant C.** I added it in a scratch copy of the head and in a copy of plant C (`SCRATCH/addtest.py`). It sits in `apply.zig` beside the S6-T51 test, so that it can call the private function:

  ```zig
  // lists in an ArenaAllocator `lists` over std.testing.allocator, four documents
  const expected = try lexical_segment.encodeV3Alloc(a, try buildPositionalFresh(a, sources, &no_stages, 0, null));
  try std.testing.expect(lists.queryCapacity() > 0);
  const built = try buildPositionalFresh(a, sources, &no_stages, 0, &lists);
  try std.testing.expectEqual(@as(usize, 0), lists.queryCapacity());
  try std.testing.expectEqualSlices(u8, expected, try lexical_segment.encodeV3Alloc(a, built));
  ```

  - On the head: `779/788 tests passed (9 skipped)` (`SCRATCH/test-head-t.log`).
  - On plant C: `'apply.test.R51 (review): the fresh build releases the token arena it is given …' failed: expected 0, found 636` (`SCRATCH/test-plant-c-t.log`).
  - The test reads no clock and no footprint, so it cannot flake on a busy machine.
- **Plant A needs a seam to be caught**, for example a test hook after `stages.mark("build_lexical")` with the token arena's blocks counted. Plant A costs almost nothing, though: at 48,000 + 2,000 files it peaks at 245.7 MiB against the head's 245.6 (two runs each, R4). So I would not add that seam for its own sake.
- **When.** Adding the test changes a file under `zig/`, which moves the source stamp and so rebuilds the natives. It belongs with the next engine change, not before this merge.

**R2. "The peak, the time and the bytes written double with each doubling of the index" is wrong for an update of 2,000 new files. Before the merge, words only.** It appears in `docs/zig-engine-api.md` (the paragraph above the update table) and in `docs/measured-baseline.md` (the S6-T51 line).

| | peak, per doubling (6k to 12k / 12k to 24k / 24k to 48k / 48k to 96k) | bytes written, per doubling |
| --- | --- | --- |
| one changed file, one deleted file, nothing changed | 1.93 to 2.03 | 1.98 to 2.01 |
| 2,000 new files | 1.42, 1.37, 1.68, 1.90 | 1.76, 1.86, 1.91, 1.94 |

The ratios come from A3 of the task file. Time per doubling is 2.0 to 2.4 for the small updates, and 1.51 to 2.12 for 2,000 new files. Below 48,000 files the 2,000-file batch is a large part of the peak (A3's own sentence).

A correct line: "for one changed or deleted file, or none, the peak, the time and the bytes written about double with each doubling of the index; with 2,000 new files they grow 1.4 to 1.9 times, and approach a doubling as the index grows".

**R3. Three comments in `apply.zig` are now stale or loose. Follow-up, with the next change under `zig/`.** Each needs a source change and therefore a restamp.
- 4061 to 4066 still says the tokens "live in `build_arena`". Since this change they live in `token_arena`.
- 4325 to 4327, at the `build_arena` reset, still names "the tokens" among what that arena holds.
- `mapCapacityHint`'s comment (2339 to 2340) says that above the limit the standard map's function "panics". That is true in Debug and ReleaseSafe. In the ReleaseFast the natives ship, `catch unreachable` (`hash_map.zig` 736) is undefined behaviour, which makes the guard more needed, not less.

**R4. Information: the final reset in `buildGeneration` buys nothing measurable at the measured shapes.** The update's lists, kept alive for the spilled merge's fallback, are released after the merge and before the encode. I built plant A (that reset made an `errdefer`) ReleaseFast and ran `--update` with 2,000 new files onto 48,000 (Part 1's `c48000-add2000` folder, on a new clone of `base-48000`, two runs each, load 1.72 to 1.79). It peaked at 257,655,576 and 257,639,168 B (245.7 MiB) against the head's 257,573,584 B twice (245.6 MiB).

The update's peak is in the merge (A4 of the task file), and what follows the reset stays lower even with about 8 MiB of lists alive. This agrees with the changelog's "an update's peak is unchanged". It also means the release on the spilled path that ruling 26 carries would need more than that reset to show.

**R5. Information: the fallback path peaks 75 MiB above the spilled path, on both builds.** Ruling 23 deliberately gives the arena to the in-memory streamed merge. That merge runs after a scratch file cannot be made, written or mapped (a full disk), and wherever `write_scratch.supported` is false.

I forced it with two scratch-only edits, made identically in copies of `main` and of the head (`SCRATCH/mknos.py`):
- `write_scratch.refused` returns true for `.create` outside tests;
- one `std.debug.print` names the merge each call takes.

The update of 2,000 onto 24,000 peaked at 221.5 MiB on both builds (two runs each, load 2.08), against 146.6 and 146.7 on the spilled path. The files equal a fresh build of the 26,000 files.

So on that path too the release does not move the peak, and the peak lies elsewhere (not located). `docs/zig-engine-api.md` says a scratch that cannot be had "builds the section in memory as before", and gives no figure. A host on a nearly full disk pays about 75 MiB more at this shape. This is input for the update task of ruling 22 (a), not a defect of this change.

**R6. Information: the two "failed command" lines are Zig 0.16's build runner. `main` prints the same, and CI is not blind to a real failure.**
- **Head and `main`.** Plain `zig build test`, Debug, one run each, printed one line after the `core` step (line 91 of each log) and one after the `tests` step (line 212). Both returned 0 (`SCRATCH/test-head-plain.log`, `SCRATCH/test-main-plain.log`; 157.0 s and 158.7 s).
- **The cause.** `Run.zig` 1539 to 1544 sets the step's `result_failed_command` before it spawns the test binary ("If an error occurs, it's caused by this command") and does not clear it on success. `build_runner.zig` 1381 to 1389 calls `printErrorMessages` "no matter the result" for any step with stderr output. That function prints the stderr and then `failed command: …` (1514 to 1520). The `core` and `tests` binaries write diagnostic lines to stderr (for example "S6-T38 ruling 11: 120 sequences …"), so the footer appears on a step that passed. The other four steps print nothing to stderr, and no line appears for them.
- **CI.** `checks.yml`'s native-linux job runs `scripts/check_test_counts.py --run -- -j2`. That script fails on the build's exit status (`build_code`, 320 to 356) and on the summary's counts. It looks at `failed command` lines (256 to 260) only when the build has failed (294), to annotate them. A real failure would still fail the job.
- **Coverage.** That job runs every Debug test, including the new S6-T51 test and the 35 tests that take the in-memory streamed merge with the arena (plant B, below). The changed build also runs in the native CLI Python suite.

**R7. Information: ruling 30's iOS question is answered.** The framework binary is byte-identical to a fresh link of the head.
- `zig build lib -Doptimize=ReleaseFast` of `git archive` of the head (`SCRATCH/src-head`, with the NDK from the environment file) built all four targets.
- I then ran `build_native.sh`'s iOS steps by hand, without its `rm` lines, into new folders:
  - `ar x` of `aarch64-ios/libsearch_simpli.a`;
  - `chmod 644` of the three members;
  - `xcrun nmedit -R` of `_memcpy`, `_memmove` and `_memset` on `compiler_rt.o`;
  - `xcrun --sdk iphoneos clang -target arm64-apple-ios17.0 -dynamiclib` over the three objects, with the script's install name, versions, `-dead_strip` and `-no_adhoc_codesign`.
- **Result:** `cmp` identical, 2,071,944 B, sha256 `f5159eb0ee5c…` for both; the committed one is "not signed at all", as the script leaves it.
- The macOS dylib, the Android `.so` and the example app's `jniLibs` copy are also `cmp` identical.

## The code, line by line

**The arena.**
- `buildGeneration` makes `token_arena` over `blocks` (4077) and frees it by `defer` (4078). The chunk loop takes each fresh chunk's `[]PositionedToken` from it (4187).
- Each token's `bytes` is the interned key, duplicated into `build_arena` (4189 to 4191). So the slices inside the lists, the `names` that `buildPositionalFresh` keeps (2412), and the output's `terms[r].term` (2503) all point into `build_arena`, never into the released arena.
- `build_arena` is reset only after the lexical section is encoded (4328), as before.
- The non-interned lists, made for a previous document that is not carried (4216), come from `allocator`. No release touches them.

**Every caller that receives the arena non-null.** `buildGeneration` passes `&token_arena` once, to `buildPositionalMerged` (4289). Its one caller is `applyParsed` (1328), which returns any error and never retries. Inside `buildPositionalMerged`, the loop body at 2241 runs at most once, because every branch returns.
- **Spilled merge** (2257): gets `null`.
- **In-memory streamed merge** (2264): gets the arena. It is final: its error goes through `verifiedFirst`, which rewinds and verifies the previous section only (2289 to 2297).
- **`mergeCarried`** (2266): gets the arena and has no fallback.
- **The fresh branch** (2277): gets the arena; it is the last statement.

Each of these reaches `buildPositionalFresh` once: directly, at 2703 in `mergeCarried`, or at 3106 in `mergeStreamedMode`. The release is at 2424, after the two loops that read every list (2392 to 2395 for the totals; 2399 to 2419 for lengths, offsets tables and ids). After it the function reads `names`, `ids`, `rank`, `fill`, `sorted`, `bucket_start` and `order`, never a list.

**What reads the sources after the fresh build.**
- **`mergeCarried`:** the lists are read before its call, as `tokens.len` and as the header copied into `fresh_sources` (2685 to 2690). The later `.fresh` arms (2842, 2867) take no payload, and 2878 reads only the `.carried` tag.
- **`mergeStreamedMode`:** the same holds, at 3087 to 3092 and in the arms at 3272, 3338 and 3384.
- **`buildGeneration`:** after the merge it reads `merged_lexical`, `documents`, `retained`, the profile records and the state lists. None of these is a token list, and `sources` is not read again.

**The one second merge.** When the spilled merge fails with `ScratchUnavailable` after its fresh build (2259 to 2263), the in-memory merge runs over the same sources. That spilled call was given `null`, so the lists are still alive.

**Errors after a release.** If `buildPositionalFresh` fails after 2424 (an allocation of `order`, `rank`, `bucket_start`, `fill`, `sorted`, `terms`, the postings or the sections), the error leaves through its own `defer`s, which free its own slices only. It then leaves through `mergeCarried`'s or `mergeStreamedMode`'s `defer`s (their own scratch, plus `fresh_arena.deinit`), through `verifiedFirst` (the stream only), and out of `buildGeneration`. No `defer` or `errdefer` on that way reads `sources`. `buildGeneration`'s `defer`s free `scratch`, `interned`, `build_arena`, `token_arena` and `profile_scratch`, and none walks a list.

**`reset(.free_all)` cannot fail and touches nothing else.** In Zig 0.16.0, `free_all` is `deinit` followed by `state = .init` (`ArenaAllocator.zig` 136 to 140), and the function returns true. `deinit` only `rawFree`s the arena's own nodes to the child (51 to 62). A second reset, and the `defer`'d `deinit` after a reset, walk empty lists and do nothing.
- The child is `blocks`: the page allocator, or in the S6-T36 ruling 27 tests a `Tally` over a `DebugAllocator`.
- Freeing nodes to it changes no other arena's nodes. `build_arena`, the interner and the encoder's lists hold allocations of their own from the same child.

**The guard.** `capacityForSize` (`hash_map.zig` 734 to 738) computes `@intCast(size * 100 / 80 + 1)` to `u32`, then `ceilPowerOfTwo(u32, …) catch unreachable`. It is reached through `ensureTotalCapacity` → `growIfNeeded(new_count)` with `load() == 0` on a new map (1293 to 1296).

| count | `size * 100 / 80 + 1` | result |
| --- | --- | --- |
| 1,717,986,917 | 2,147,483,647 | rounds up to 2^31 |
| 1,717,986,918 | 2,147,483,648 = 2^31 | taken |
| 1,717,986,919 | 2,147,483,649 | rounds up to 2^32: overflow, `unreachable` |

The capacity function does not depend on the key and value types, so `StringHashMap(u32)` has the same limit. `mapCapacityHint` returns null for 0 and for `> max_map_hint`, so the comparison is right at the limit. A hint at the limit asks for 2^31 slots of 21 bytes each (about 42 GiB), which fails with `OutOfMemory` and is caught.

The validator also ran the two counts on either side of the limit. Its plants P4b and P4c (the comparison inverted, the limit one too high) were caught by the new test.

## Identity (sha256 of every file of the index folder after every call, head against `main`)

**My corpus.** `SCRATCH/gen_r.py`, seed 5151, invented text. It mixes a Zipf-weighted common vocabulary, words with numbers, and Greek, Cyrillic, Devanagari, Tamil, Thai (no spaces), Hangul, Han, Arabic and Hebrew. It also has emoji, combining marks, `ß` and `İ`, ligatures and full-width forms, Markdown headings, CRLF, one-line files of 30,000 words, and non-ASCII and spaced names in nested folders.

| state | files | bytes | how it differs from the state before |
| --- | --- | --- | --- |
| `f0` | 2,455 | 37,531,890 | five files over 1 MiB, 79 empty, 1,782 of at most 400 B |
| `f1` | 2,730 | 42,063,203 | 300 added (one over 1 MiB), 40 changed, 25 deleted |
| `f2` | 2,730 | 42,063,064 | a line appended to a file over 1 MiB, one deleted, one added with a non-ASCII name, ten renamed |
| `f3` | 3,630 | 43,456,729 | 1,000 added (one over 1 MiB), 200 changed, 5 emptied, 100 deleted |

**Results.** Driver `SCRATCH/ident.py`, results `SCRATCH/results-ident.jsonl`, `results-fixt.jsonl`, `lib-*.json`.

| path | runs | result |
| --- | --- | --- |
| `searchd`, `--analyzer v2 --filename-index`: fresh `f0`, then `--update` with `f1`, `f2`, `f3` into one folder | 4 calls by each build; folders of 9, 16, 23 and 30 files | identical after every call; generation 4 equals a fresh build of `f3` given `--generation 4` (9 files) |
| the same with `--analyzer v1` (no file-name sections) | 4 calls by each build; 7, 12, 17, 22 files | identical; generation 4 equals the fresh build |
| **the in-memory streamed merge forced** (the builds that refuse every scratch file), both settings above | the same 16 calls; every update printed `streamed merge, spilled=true`, then `streamed merge, spilled=false` | identical, and the folders equal the plain builds' folders (30 and 22 files) |
| **the decoded carried merge**: the fixtures `index-98c4a2b` (`HYBLEX02`) and `index-v3-s6t4` (`HYBLEX03`), copied, then `--update` with the family folder plus 400 of `f0`'s files (one over 1 MiB) and one family file changed | 4 builds per fixture (plain and scratch-refusing, `main` and head); the refusing builds printed `carried merge (decoded)` | identical, 15 files each; report: added 400, changed 1, unchanged 15, documents 7,854 |
| **the library**, committed `macos-arm64` dylibs of `0aa5ba79` and `79938c29`: one process adds `f0` (2,455 changes, generation 1), then hands the differences to `f1` (365 changes, generation 2) | `{"analyzer":"v2","filename_index":true}` and `{"analyzer":"v1","filename_index":false}` | identical after both calls (9 then 16 files; 7 then 12) |
| the figures' runs below: `large-2000`, `small-24000`, the update of 2,000 onto 24,000 | 14 and 4 fresh builds, 6 updates, 4 forced in-memory updates | one file set per shape (150,202,826 and 97,597,134 B); every update's generation 2 equals a fresh build of the 26,000 files given `--generation 2` |

**Each update was proved to be an update.**
- Every command carried `--update`. Each report gave the next generation and carried the unchanged files:
  - `f1`: generation 2, added 300, changed 40, removed 25, unchanged 2,390, documents 43,403;
  - `f2`: generation 3, added 11, changed 1, removed 11 (the ten renames are reported as added and removed), unchanged 2,718;
  - `f3`: generation 4, added 1,000, changed 205, removed 100, unchanged 2,425, documents 45,145.
- The last generation equals a fresh build.
- In the library the second call reported added 299, removed 24 and moved 1 (rename detection paired one deleted file and one added file). Both builds reported the same.

**How the engine chooses the merge** (`buildPositionalMerged` 2241 to 2277; `applyParsed` 1325 to 1327).
- No carried document: the fresh build.
- A carried document and a `HYBLEX04` previous section opened as a `Stream`: the spilled merge when `scratch_files` is set, and the in-memory streamed merge only after `ScratchUnavailable`.
- Any older previous section: `mergeCarried`.
- `scratch_files` is set for every write into a folder over a previous index (outside tests that set `test_refuse_scratch`). So in production the in-memory streamed merge runs only on a full disk, a refused create or map, or a platform without scratch. Plant B shows that 35 tests take that path in Debug.

## The plants (scratch copies of the head; Debug `zig build test --summary all`)

| plant | what | result |
| --- | --- | --- |
| A | `buildGeneration`'s final reset (4294) made `errdefer _ = token_arena.reset(.free_all);` | **not caught**: 778/787 pass, 9 skipped; ReleaseFast cost +0.1 MiB at 48,000 + 2,000 (R4) |
| B | a later reader in the in-memory merge: `mergeStreamedMode`'s section (d) arm at 3272 recomputes each fresh document's offsets table from its token list, instead of taking `fresh_starts` | **caught**: 743/787 pass, 35 crashed (26 in `core`, 9 in `tests`); segmentation fault in `postings.appendOffsetsTable` (`postings.zig:102`), from `apply.zig:3275` through `mergeStreamed` (2264) |
| C | the release inside `buildPositionalFresh` (2424) removed | **not caught**: 778/787 pass; caught by the proposed test (R1) |

Plant B is the kind of edit a later task could make in the path that holds the arena: a reader of the lists after the fresh build. On the spilled path it would pass, because that path got `null` and its lists are alive. It is caught by the tests that take the in-memory path:
- `S6-T38 rulings 9 and 11: every combination of refused scratch steps …`;
- `S6-T38 ruling 17: a full disk during the scratch's write …`;
- 24 named-scratch tests of S6-T39, S6-T41 and S6-T45 (whose reference writes refuse the scratch);
- 9 in `apply_test`: `S6-T38 ruling 12` (two) and `S6-T44` rows 1, 2, 4, 7, 9, 10 and 15.

The catch relies on the freed nodes being unmapped. A reader whose read memory had been mapped again, and whose result did not change a byte, would pass. The validator's plants P1 to P5 and mine cover every placement of the release that I can see a later editor making.

## The figures (my runs beside the documents')

`/usr/bin/time -l`, "peak memory footprint" in MiB; "real" in seconds. Every run went to a new folder; the 1-minute `uptime` load was taken before each run (`SCRATCH/results-fig.jsonl`, driver `SCRATCH/fig.py`).

| cell (corpus) | head, mine | `main`, mine | documents (head / `main`) |
| --- | --- | --- | --- |
| `searchd index`, 2,000 files of 20 to 60 KB (79,155,672 B of text) | 721.9 in all 7 runs | 853.7 in all 7 | 721.9 / 853.7 |
| `searchd index`, 24,000 small files (47,995,245 B) | 572.6, 572.6 | 574.4, 574.4 | 572.6 / 574.4 |
| update, 2,000 small files onto 24,000, three interleaved runs | 146.7, 146.7, 146.7 | 146.6, 146.6, 146.6 | 146.7 / 146.6 |
| update time, same runs | 2.23 (the first run, cold), 0.97, 0.97 | 0.98, 0.97, 0.98 | 0.96 / 0.97 (builder), 1.04 / 1.02 (validator) |
| time, 2,000 larger files, five interleaved runs (head first in odd rounds; load 1.30 to 2.03) | 5.51, 5.55, 5.60, 5.55, 5.56 (median 5.55) | 5.52, 5.55, 5.63, 5.63, 5.58 (median 5.58) | 5.56 / 5.58 (builder), 5.61 / 5.63 (validator) |
| time, 24,000 small files, the two memory runs | 5.00 (cold), 3.65 | 3.66, 3.65 | 3.65 / 3.69 (builder, seven runs) |
| update with every scratch refused (the in-memory merge, R5) | 221.5, 221.5 | 221.5, 221.5 | not in the documents |
| update, 2,000 onto 48,000 (plant A against the head, R4) | 245.6, 245.6 | plant A 245.7, 245.7 | 245.6 (Part 1, `main`) |
| the library, committed dylibs, one process: fresh `f0` then the update to `f1`; the process's lifetime high-water, which includes the host's request; one run each | 687.3 (v2 and file-name sections), 673.5 (v1) | 759.0, 738.3 | not in the documents |

The documents' `searchd` figures reproduce to 0.1 MiB, and no head median is more than 0.5 % above `main`'s. On my mixed corpus the committed library is 71.7 and 64.8 MiB lower over a fresh build of 37.5 MB of text and one update. That is one run each, and the load was not taken beside those runs (it was 1.48 to 2.36 in the runs just before and after). It agrees in direction with ruling 27's corrected figures.

## The package and the checks (in the worktree)

| check | result |
| --- | --- |
| `python3 -I bindings/dart/search_simpli/tool/source_digest.py` | `7995a70a3a32…99ca84`, equal to `native/SOURCE-SHA256` |
| `python3 -m unittest tests.test_native_freshness` | `OK` (3 tests) |
| `tool/check_native.sh` (read first: it only reads and checks) | `check_native: ok (macos-arm64, android-arm64, ios-arm64 framework; 4 segments 16 KiB aligned; memcpy word-wise in all three)` |
| the three natives against a build of the head | all `cmp` identical (R7) |
| `python3 -I scripts/check_no_home_paths.py` | prints nothing |
| `check_requirements.py` | `Requirements register OK …` |
| `check_layers.py` | `OK (50 files in layers … 87 files hold 787 tests …)` |
| `python3 -u scripts/check_test_counts.py --run` (Debug) | `check_test_counts: OK (6 steps, 787 tests …)`; the two `failed command` lines are present and are not counted against it (R6) |
| `dart pub get --offline`, `dart analyze lib test tool`, `dart test` | `No issues found!`; `+122: All tests passed!` |

`git status` was clean after the checks.

## The words

Checked against the Reports, Validation 1 and my runs:
- **The changelog's `searchd` figures, `docs/measured-baseline.md` and `docs/zig-engine-api.md`:**
  - 572.6 / 574.4, 1,082.7 / 1,145.2, 721.9 / 853.7, 113.6 / 115.5;
  - the update, 146.7 / 146.6;
  - "up to 15.4 %" (853.7 to 721.9 is 15.44 %); "about 10 to 13 times the text";
  - the medians 3.65 / 3.69 and 5.56 / 5.58; `search` at 689.6 MiB, 3.74 / 3.77.
- **The library's differences** of ruling 27: 1.8, 62.4, 131.9 and 1.9 MiB.
- **The 500-file sets:** 163.2 to 180.9 and 165.3 to 171.6, against 195.8 to 215.4 and 195.5 to 215.4.
- **`README.md`'s sizes:** 2,071,944, 2,094,840 and 2,115,392 B now, and 2,055,560, 2,094,840 and 2,113,904 B at 0.13.11 (`stat -f %z`).

All of these agree. **The update table in `docs/zig-engine-api.md` equals A2's rows**, rounded to one decimal. So do its corpora (6,000 to 96,000 files, with their bytes of text), its two "except" notes (sign 3 not run at 96,000, which was built from twelve calls of 8,000 files) and the slice figures of A5 (2,433.6 MB, 12.5 times, 238.4 MiB, 40.0 s). "Read to hash it" is right by the code: a walk reads every file and never decides a change by its modification time (`apply.zig` 1144 to 1200, S6-T28 ruling P12).

Not as measured:
- **"Double with each doubling"** (R2).
- **"Its own work records"** (82.5 MiB) names a tag that Part 1's own Doubts call "everything without a more specific tag". "Records and other allocations of the call not yet attributed" would be exact. This can wait for the next document change.

**Rulings 27 and 28.**
- **27:** I agree. The lifetime high-water is the measure that separates the builds, and my library runs agree in direction.
- **28:** I agree that no footprint test should be added. A test with a margin of a few MiB over its own noise would fail on a busy machine. I disagree that the task leaves its gain unguarded, for the reasons in R1.

## What should follow (by the owner's aim, from measured figures only)

1. **Do not hold the text of unchanged files for the whole update. No change of format.**
   - **The cost:** a walk reads every file to hash it and keeps its bytes in the call's arena to the end. Part 1 tagged 91.5 MiB at 48,000 files for an update that changes nothing (40 % of 227.1 MiB), and 49.6 MiB of the 146.7 MiB peak at 24,000 + 2,000.
   - **Expected gain:** up to that much, where nothing still reads the bytes once the file is known unchanged. For such a file the source record is carried (`carried_record`, 4127 to 4145) and the profile is carried by name (4244 to 4249).
   - **Risk to identity:** low if the bytes are dropped only where the carried record is used. `retained.bytes`, `sameChunks` and the profile's fallback need reading.
   - **Measure first:** a tagged run that names every reader of an unchanged file's bytes after its hash, then a scratch experiment with sha256 of every file against `main` on Part 1's update cells.
   - Deciding a change by size and modification time, without reading, is not in this item. That would change S6-T28's rule P12, and it is the owner's decision.
2. **Name `work_files`: 82.5 MiB at 48,000 files, about 1.8 KiB a file, not yet attributed.**
   - **Gain:** unknown until the allocations are tagged (the work entries, the previous documents' list and map, the state entries, the documents list of carried chunks).
   - **Risk:** none for the measurement itself.
   - **Measure first:** S6-T49's instrument with finer tags.
3. **The owner's decisions, from Part 1's figures.**
   - **(a) D9: whether an update that changes nothing should publish nothing.** At 48,000 files that would save 193.9 MB written and most of the call's 1.56 s; the report's generation would not advance.
   - **(b) Whether an update may write less than a whole generation.** This is a change of format. 24 slices of 2,000 files write 2,433.6 MB, 12.5 times a fresh build.
   - **(c) For the app, with no engine change:** slice size against bytes written (24 calls of 2,000 files write 12.5 times one build; the write grows with the square of the folder over the slice), and `keep_generations` (the folder keeps every generation unless the host prunes). The slice trade (2,000, 4,000 and 8,000 files at 48,000) is measurable today with `searchd` and needs nothing new.
4. **With the next change under `zig/`:** R1's test and R3's comments.
5. **Later, for the fresh build:** experiment (ii) redesigned (ruling 13). Part 1 measured −41.7 MiB at 24,000 files and −83.3 at 48,000, but with `build_documents` raised by 60 to 121 MiB. A host that writes in slices pays updates, not fresh builds, so items 1 to 3 come first.

## What I could not do

- **I did not read GitHub's checks for `task/S6-T51`.** This review sends nothing to an outside service. The merger should read them before the merge. `native-package.yml` runs only on a pull request that touches `zig/`.
- **I did not run `tool/build_native.sh` itself,** because it deletes (`rm -rf` of `native/ios-arm64`, a `trap` on its temporary folder). I ran its iOS steps by hand instead (R7).
- **Not run by me:**
  - the whole Python suite (999 tests; both agents ran it);
  - the library in Debug, or a library update at 24,000 files or more;
  - any Linux or Android run, or any phone;
  - the 48,000-file and one-file shapes (both agents ran them).

## Doubts

- Plant B's catch rests on freed arena nodes being unmapped. A read of memory that had been mapped again, and that changed no byte, would pass every test. R1's test does not depend on that.
- The library figures on my corpus are one run each.
- Where the fallback path's 221.5 MiB peak lies was not located (R5).
- The first head runs of two cells were cold (5.00 s and 2.23 s). I excluded them from nothing and show them as they came.
