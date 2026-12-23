# Review of S6-T49: three small releases in the fresh build (16 Dec 2026)

**MAY MERGE WITH FOLLOW-UPS.** The engine change is correct: nothing allocated from the two released arenas outlives the chunk loop, freeing `rank` and `fill` early and then an empty slice is defined, and the dictionary map's capacity cannot reach a byte of the output (it is never iterated). Every generation file was byte-identical to `main`'s on the two paths I chose that neither the builder nor the validator ran: the ASCII analyzer `v1`, an update in which every file changed, and three rounds of renames, edits and additions. I also ran the real update ten times, and the library's macOS binary is byte-identical to a build of the head. **Before the merge (words only, no code):** the 10,000-file library figure in `docs/zig-engine-api.md` (R4), and one recorded sentence on ruling 19, because the timing rule's `search` cells run the changed build (R2). **May follow:** R1 (the hint's guard lets a count from 1,717,986,919 up reach a panic, though no caller can make one), R3, and R5 to R8.

**What was reviewed.** Branch `verify/S6-T49-review1` at the task head `b880afc5`, against `main` at `0508c534` (0.13.10). Read whole: [the task file](../tasks/S6-T49.md) (Parts 1 and 1b, rulings 1 to 23, the Report of Part 2, Validation 1, the rework); `git diff origin/main...HEAD` of every file except the three binaries; in `zig/src/core/apply.zig` the whole of `buildPositionalMerged` (2239 to 2272), `buildPositionalFresh` (2341 to 2482), the parts (a) and (b) of `mergeCarried` (2620 to 2670) and `mergeStreamedMode` (3019 to 3073), `buildGeneration` from its start to the `build_arena` reset (3946 to 4261), the four touched tests; the call that makes `scratch_files` (`applyParsed`, 1320 to 1330); `profile_section.encodeFields`; `indexer.tokenizePositioned`. From the installed Zig 0.16.0 standard library: `mem/Allocator.zig` (`free`, 443 to 450), `heap/ArenaAllocator.zig` (`deinit`, `reset`, 51 to 141), `hash_map.zig` (`ensureTotalCapacity`, `capacityForSize`, `growIfNeeded`, `grow`, `allocate`: 300 to 312, 734 to 750, 1293 to 1298, 1427 to 1490). `docs/process/ROLES.md`, `docs/measured-baseline.md` section 5, `.github/workflows/native-package.yml`. Written by the reviewer (Opus 5.5). `SCRATCH/` below is my scratch folder outside the repository. The builder's corpora were only read; nothing was deleted.

**What I ran** (macOS 26 arm64, Zig 0.16.0, `SEARCH_SIMPLI_LIBRARY_PATH` unset, every build and run through the machine's gate, one at a time; 1-minute load 1.3 to 2.8 from 18:00 to 18:15): `searchd` built `-Doptimize=ReleaseFast` from `git archive` exports (`zig`, `contracts`) of the head and of `origin/main` into new folders; four plant copies of the head; one `zig build lib -Doptimize=ReleaseFast` of the head with fresh `--cache-dir` and `--global-cache-dir`; the one-file memory test's child five times, its lifetime high-water three times on each library, the test itself once; the checks of item 6.

## Findings

**R1. The hint's guard is wider than what the map can take: a count from 1,717,986,919 to 4,294,967,294 panics in Debug and is undefined behaviour in ReleaseFast. No caller can pass one today, and the comment and the Report overstate the guard.** This is a risk on an input that no path can produce. It is a follow-up, not needed before the merge.
- What I read: `apply.zig` 2359 guards only `distinct_terms < maxInt(u32)`. `ensureTotalCapacity` calls `growIfNeeded`, which calls `capacityForSize(size)` (`hash_map.zig` 734 to 738). That function does `@intCast` to `u32` of `size * 100 / 80 + 1`, then `ceilPowerOfTwo(u32, …) catch unreachable`. Neither is an error return, so `catch {}` at 2359 does not catch it.
- What I ran: a copy of the head whose new unit test also passes 2,000,000,000 panicked: "attempt to unwrap error: Overflow" at `hash_map.zig:736`, from `apply.zig:2359`. A copy with 3,500,000,000 panicked: "integer does not fit in destination type" at `hash_map.zig:735`. Both were `zig build test` in Debug, the test filtered to `S6-T49`, with a cache of their own. The committed test passes `maxInt(u32)` and `maxInt(usize)` only, and both are excluded by the guard before the call.
- Why no caller can reach it: the interner (`apply.zig` 4012) is a hash map with the same 80 % load factor. Its count therefore cannot pass 1,717,986,918, because the next insert hits the same `unreachable` inside the chunk loop, on `main` as on the head. A hint of exactly 1,717,986,918 maps to a capacity of 2^31 without overflow. Every path I traced also passes at most the true count (see the code section), so the hint is never larger than the map would grow to anyway.
- Memory, for the record: a too-large hint below the limit is not free. `allocate` reserves 21 bytes a slot, and `initMetadatas` writes 1 byte a slot. A hint of 100,000,000 would reserve 2^28 slots (about 5.25 GiB) and write 256 MiB. No traced path makes such a hint.
- Fix: guard at 1,717,986,918 (the largest count `capacityForSize` takes) or at `1 << 30`, add 2,000,000,000 to the test, and change the comment's "a count the map cannot take … is ignored" to match.

**R2. Ruling 19: the five-run timing rule is owed for the `search` cells, by the rule's letter. My proxy shows no slowdown.** This is a claim about process, not a code risk. Before the merge, one sentence in the Merge section is needed (either this proxy stands in for the rule, or the rule is run on those cells). I do not think a full run is needed.
- ROLES.md's rule of 2026-11-17 compares the head with the controls "for every request, changed path or not". The requests are the cells of `docs/measured-baseline.md` section 5, and these include `answer/<folder>/search/<band>`: `searchd search <folder> <text>`, a new process per request, with no index. That request runs `buildGeneration` and `buildPositionalFresh` (the validator's V2). The baseline's own sample says 96 % of a direct search is that build (`sample/judged-local/direct-search`: `building_in_memory_index` 348 of 363).
- S6-T36's ruling 30, which ruling 19 follows, says "no function a query can reach". `searchd search` is a query that reaches the changed functions. "On an opened index" is a new restriction, and the rule's text does not contain it.
- What I ran: seven interleaved rounds of `searchd search <the builder's small-24000> "bequilka38596 zovequil" --top-k 10 --json`, head first on odd rounds.

  | | median | runs |
  | --- | --- | --- |
  | head | 3.75 s | 3.72 to 3.87, and one of 5.04 (the first run of the set) |
  | `main` | 3.92 s | 3.90 to 4.06 |

  The stdout was 923 bytes and identical in all 14 runs. Load was 2.15 at the start and 1.94 at the end.
- My view: the `query` and `serve` cells cannot reach the changed functions, and the `search` cells are a build. The proxy and the build timings (the head 3 to 6 % faster at every shape) cover them in substance. The record should say so rather than "no query reaches it".

**R3. `searchd search`'s peak did not move: 689.6 MiB on the head and on `main` (all 14 runs above, `/usr/bin/time -l`, 24,000 small files).** This is information, not a defect. The changelog's heading "a fresh build peaks 4 to 22 % lower" is true for `searchd index` and the library. The in-memory build of `searchd search` holds its peak somewhere this task does not touch (not located), so a reader should not take the heading to cover it. A follow-up, words at the next package.

**R4. `docs/zig-engine-api.md`: "one run of 10,000 small files gave 226 to 232 against 226 to 242" is not a recorded measurement.** This is a claim that does not hold as written. Before the merge (words; ROLES.md lets the merger correct a document inside the merge).
- No table in the task file holds these figures. The Report gives them in its Doubts with no runs, and one run cannot give a range.
- The validator's three runs each are head 226.4, 230.1 and 229.5, against `main` 229.6, 241.1 and 250.2. `main`'s 250.2 lies outside "226 to 242".
- Fix: give the validator's three runs each, or drop the sentence.

**R5. The rework's check line "`git diff 53494073..HEAD --stat`: only `docs/tasks/S6-T49.md`" is not true of the head.** At `b880afc5` the command lists six files: `README.md`, the changelog, `docs/measured-baseline.md`, the task file, `docs/zig-engine-api.md` and `tests/test_library_memory.py`. The line was taken before the rework's own edits. What ruling 23 wanted (no file under `zig/`, `native/` or `android/`) does hold: I read the same stat, and none is listed. A nit; no fix needed.

**R6. The rulings 6 to 16 preamble still rests on the rebuild, and two requirements were met by a rebuild. I closed both measurements.** A nit for the record; the merge can add one line.
- The preamble still says "the peak of one update of 4,000 files onto 24,000 from 712.5 to 684.1 … 4 to 5 % at four of the five", with no "Corrected by ruling 17" line. The two Reports got that line; the preamble did not.
- Ruling 9 asked for identity on "the update of Part 1b's (d)". Ruling 10 asked for the build time of that update. The builder's runs were a rebuild for both, and the validator measured the real update's peak and identity but not its time.
- My runs of the real update, `searchd index --update`, 4,000 files of the builder's `upd` folder (`d024` to `d027`) added to a copy of its 24,000. The base index was built by `main` (598.8 MiB). There were five interleaved rounds, each on a new copy of the base:

  | | median | runs | peak |
  | --- | --- | --- | --- |
  | head | 1.11 s | 1.07 to 1.15 | 211.0 MiB |
  | `main` | 1.12 s | 1.09 to 1.17 | 215.6 to 215.7 MiB |

  Every report said added 4,000 and unchanged 24,000. All 10 runs wrote the same 13 files, by sha256. Load was 2.58 to 2.23.

**R7. Two loose phrases in the changelog.** A nit, words only.
- "4 to 22 %": 115.5 against 149.1 is 22.5 % lower (the others are 4.1, 4.4 and 5.1 %).
- "the two smallest shapes again with a Debug build": the Debug run used the one file and 6,000 small files, and 6,000 is not one of the four shapes.

**R8. The one-file memory test is a sound guard against a flake on the head. Its "fails on `main`" side is weaker than it looks.** A follow-up for the test, not for this merge.
- I read the child's lifetime high-water of the footprint (`ri_lifetime_max_phys_footprint`) before and after the call. It rose during the call in every run, so after-the-call minus before is the call's true peak. That peak is deterministic: 114.3 MiB on the head's committed library (3 of 3 runs) and 147.9 on `main`'s committed library (3 of 3).
- The 5 ms sampler can only under-read this: it read 102.3 to 112.3 on the head (my five) and 128.3 to 147.8 on `main` (the validator's). So the head cannot fail at 120 unless its true peak rises 5.7 MiB on the runner.
- On `main`, the test fails only while the sampler misses less than 27.9 MiB, and the validator's lowest `main` reading missed 19.6. A regression of up to 5.7 MiB passes at all times.
- Fix: assert on the lifetime figure when it rises during the call (it is exact). The bound could then sit nearer the head.
- Item 3 below has the runs and the `macos-14` question.

No finding is a wrong byte, a crash on a reachable input, a leak or a slower build.

## The code, line by line

**The two arenas.** `scratch` (`apply.zig` 4003) is used at 4123 (`reset(.retain_capacity)`) and 4124 (`tokenizePositioned(scratch.allocator(), …)`) only. Every token it returns is read at 4126 to 4130. A token's bytes reach `sources` only as `gop.key_ptr.*`, which is a `build_allocator.dupe` (4128) made on first sight.
- If that dupe fails, the map is left holding a key that points into `scratch`. The error returns at once, though, and `interned.deinit` (4013, 4220) never reads keys.
- The interner is deinitialized at 4220, before the reset, and `distinct_terms` is read at 4219, before that.

`profile_scratch` (4026) is used at three places in the loop:
- At 4190, `source_v2.rebuildChecked` rebuilds bytes into it. They go to `content`, then `data`, then `fieldsKept` only. The `retained` record's rebuild at 4172 uses `allocator`, not this arena.
- At 4195, `fieldsKept` computes into it.
- At 4199, `encodeFields` copies every field into `profile_fields` (`profile_section.zig` 119 to 150: `appendSlice` with the call's `allocator`). `profile_records` holds `file_pointer` and offsets only.
- The `InvalidUtf8` branch (4197) skips the reset at 4201, and that is harmless: nothing is kept.
- `kept` (4095) is from the chunker with `allocator`.

After 4224 and 4225 the two arenas are named only by their `defer deinit` (4004, 4027). `reset(.free_all)` is `deinit` followed by `state = .init` (`ArenaAllocator.zig` 136 to 140), so the later `deinit` walks two empty lists. Between 4225 and the function's end, no `errdefer` or later stage names either arena. `buildPositionalMerged`, the encodes and the publish read `sources`, `documents`, `retained`, `profile_fields` and `state_files`, and all of these live in `allocator` or `build_arena`. I found no reference that outlives the loop.

**`rank` and `fill`.** `Allocator.free` returns at once for a zero-length slice (`mem/Allocator.zig` 447: `if (bytes.len == 0) return;`), so the `defer`s at 2409 and 2417 are defined after `rank = &.{}` and `fill = &.{}`. This holds whatever the allocator.
- Allocation to the new frees: the only `try`s are `bucket_start` (2411), `fill` (2416) and `sorted` (2418). Each leaves `rank` and `fill` as they were, so their `defer`s free them once, as before.
- The frees themselves (2434 to 2437): no statement can fail between a `free` and its `= &.{}`.
- After 2437 no line reads either. The layout loop (2440 to 2470) reads `order`, `sorted`, `bucket_start` and `names`.
- With `names` empty, both slices have length zero from the start, which was already the case on `main`.

**What `interned.count()` counts.** It counts the distinct token bytes of the chunks of files with `file.fresh` (4127, the only `getOrPut`), and nothing else:
- File-name tokens are built elsewhere (`carry_from`) and never interned.
- Profiles do not tokenize into the interner.
- Carried documents are `.carried`.
- A previous document that is not carried (a `HYBLEX01` previous generation, or a second carry) is tokenized with `allocator` at 4154 and not interned.

Each fresh chunk is appended to `sources` as `.fresh` (4131). `mergeCarried` (2633 to 2659) and `mergeStreamedMode` (3034 to 3062) hand every `.fresh` source to `buildPositionalFresh` (2669, 3072); the fresh tail hands all of them (2271). So on every path the count is the true number of distinct terms that `buildPositionalFresh` sees, or less (the non-interned documents), and never more:
- a full index;
- every file changed (the fresh tail after `Stream.verify`, 2266 to 2271);
- an older form decoded (`mergeCarried`);
- a `HYBLEX01` previous generation (an undercount);
- the spilled merge and its retry after `ScratchUnavailable`, which hand the same `sources` and the same count (2251 to 2258).

The count is taken once per call, so it cannot be stale. An undercount is harmless: the map starts at `ceilPowerOfTwo(h * 1.25 + 1)` and grows by `capacityForSize(load + 1)` from there, which is the same chain of powers of two as from empty. Its last doubling and final capacity are therefore those of `main`. A failed `ensureTotalCapacity` (out of memory) leaves the map untouched: `grow` allocates the new table first and swaps only after (`hash_map.zig` 1433 to 1456). For R1's range, see R1.

**Iteration order.** `id_by_name` is used only by `getOrPut` (2379) and two `deinit`s (2353, 2393). Ids are `names.items.len` at first sight (2382), so they follow the order of the tokens, not the map. `order` is a sort of `names` by bytes (2403), and the names are distinct, so it is a total order and unique however `pdq` runs. Nothing reads the map's slots, so its capacity cannot reach the output on any input: byte identity holds by construction, not only by measurement.

**32-bit, Android, iOS.** On a 32-bit `usize` the guard and the `@intCast` are the same comparison. `allocate`'s size arithmetic can overflow `usize` only for capacities the map's own growth would reach first; that is unchanged from `main`. The committed natives are arm64 only (`check_native.sh`).

The page size (16 KB on macOS, iOS and newer Android) changes nothing in correctness. `free` of `rank` and `fill` unmaps page-rounded lengths as every other page-allocator free does. The arenas' `free_all` unmaps their nodes.

## Identity: two paths of my own

Corpus: `SCRATCH/genmessy.py`, 5,000 invented files, 15,391,883 bytes at state 1 (I regenerated it to count). It holds:
- Markdown with headings and fences, plain text, Python source, CRLF files;
- mixed case, accented Latin, a decomposed accent, Tamil and CJK words, numbers and punctuation;
- empty files, files with a NUL byte, and files that are not UTF-8 (54 reported unreadable).

The first path is the ASCII analyzer `--analyzer v1`, which neither earlier run used, beside the default `v2`. The second is `--update` after every file changed, then three rounds of a third of the files moved to new names in new folders, a tenth of the rest edited and 200 added (`SCRATCH/mutate*.py`). For each analyzer, both sides updated their own copy of `main`'s generation 1. Each comparison is the sha256 of every file in the index folder, head against `main` (`SCRATCH/cmpidx.py`).

| Path | Analyzer | Files, bytes of the index folder | Peak MiB, head / `main` | Result |
| --- | --- | --- | --- | --- |
| fresh, state 1 (5,000 files) | v1 | 8, 29,965,827 | 185.5 / 186.9 | identical |
| fresh, state 1 | v2 | 8, 29,978,040 | 185.7 / 187.1 | identical |
| `--update`, every file changed | v1 | 13, 60,306,739 | 185.8 / 188.8 | identical |
| `--update`, every file changed | v2 | 13, 60,348,116 | 186.2 / 189.3 | identical |
| `--update`, renames round 1 | v1 | 18, 90,767,946 | 100.3 / 101.7 | identical |
| `--update`, renames round 1 | v2 | 18, 90,837,227 | 100.5 / 101.9 | identical |
| `--update`, renames round 2 | v1 | 23, 121,332,850 | 98.9 / 100.2 | identical |
| `--update`, renames round 2 | v2 | 23, 121,428,702 | 99.0 / 100.4 | identical |
| `--update`, renames round 3 (report: added 1,975, changed 359, removed 1,775, unchanged 3,212, unreadable 54; equal on both sides) | v1 | 28, 151,998,609 | 99.1 / 100.4 | identical |
| `--update`, renames round 3 | v2 | 28, 152,119,733 | 99.3 / 100.6 | identical |
| fresh, after renames round 1 (5,200 files) | v1 | 8, 30,467,611 | 187.8 / 188.9 | identical |
| fresh, after renames round 1 | v2 | 8, 30,495,515 | 188.1 / 189.3 | identical |
| real update, 4,000 onto 24,000 (R6), 5 + 5 runs | v2 | 13 (all 10 runs equal) | 211.0 / 215.6 to 215.7 | identical |
| `searchd search`, 24,000 small files (R2), 7 + 7 runs | v2 | stdout 923 bytes | 689.6 / 689.6 | identical |

The library's macOS binary: `zig build lib -Doptimize=ReleaseFast` of the head, with empty `--cache-dir` and `--global-cache-dir`, gave a `.dylib` identical by `cmp` to the committed one.

## The plant

My plant was in a copy of the head, `SCRATCH/plant-cap`. In `buildPositionalFresh`'s first loop, once `id_by_name.count()` reaches a non-zero hint, a token not yet in the map is no longer inserted and is counted as term 0. This takes the hint as the map's final size and skips later inserts. The build was `zig build test --summary all`, Debug, `build.zig` filtered to `S6-T49`.
- Caught, with a fresh `--cache-dir`: "'apply.test.S6-T49: a wrong count of distinct terms changes the memory of the fresh build, never a byte' failed: slices differ. first difference occurs at index 16" (expected 3,091 bytes, found 1,749). The hint of a tenth of the truth is the case that sees it.
- My first run of the same plant shared its `--cache-dir` with the clean copy and reported "compile test core … cached" and a pass. ROLES.md's 10 Oct rule (fresh caches for every plant) is right, and I record the escape as a process slip of mine, not of the test.
- The clean copy (`plant-none`) passed: core step "3 pass".
- R1's two copies (hints 2,000,000,000 and 3,500,000,000) crashed as described there.

Existing tests: those that call `buildPositionalFresh`, `mergeCarried` or `mergeStreamed` directly pass 0, so they test the old behaviour exactly. Every `apply_test` that builds a generation passes the true count through `buildGeneration`. I found none that passes for a wrong reason.

## The one-file memory test, five runs

`SCRATCH/onefile5.py` runs the test's own child (`FRESH_CHILD`, one line of 10,484,736 bytes, the committed head library) and applies the test's comparison. Load was 2.82 at the start.

| Run | `during_call_mib` | `before_mib` | Against 120 |
| --- | --- | --- | --- |
| 1 | 105.3 | 84.1 | pass |
| 2 | 112.3 | 84.1 | pass |
| 3 | 107.9 | 84.1 | pass |
| 4 | 106.1 | 84.1 | pass |
| 5 | 102.3 | 84.1 | pass |

Then the test itself with `python3 -m unittest tests.test_library_memory.LibraryMemoryTest.test_a_fresh_build_of_one_file_just_under_10_mib_peaks_under_the_bound`: `OK` (`during_call_mib` 102.6).

Lifetime high-water (`SCRATCH/onefile_lifetime.py`, R8): head 114.3, 114.3, 114.3; `main`'s committed library 147.9, 147.9, 147.9 (its sampler read 138.7, 139.2 and 138.2).

`native-package.yml` runs the whole file on `macos-14` with Python 3.12, against the library it builds itself from the same source with pip's Zig 0.16.0, and only when `zig/**`, the tool, the test or the workflow change. The engine's allocations are the same code. The host's own allocations during the call (the sampler thread) are small. I judge it a sound guard with 5.7 MiB of room on this Mac; the runner's own figure cannot be read from here.

## The checks

- `python3 -I scripts/check_no_home_paths.py`: printed nothing, rc 0.
- `python3 -I scripts/check_layers.py`: `check_layers: OK (50 files in layers, 3 module roots, 6 allowed interface imports; 87 files hold 786 tests, each run by a step of `zig build test`; the public core API `api`: 116 names in 26 namespaces)`.
- `python3 -I scripts/check_requirements.py`: `Requirements register OK: consistent across register, specification, use-cases, contracts, and capability specs.`
- `python3 -I scripts/check_test_counts.py --run` (Debug): `check_test_counts: OK (6 steps, 786 tests: every step ran the tests the listing has, and the static checker passes)`.
- `cd zig && zig build test-abi`: `abi_test: 26/26 checks passed`.
- `git diff --check origin/main...HEAD`: no output, rc 0.
- `git grep -nP ' +$' -- '*.md' '*.py' '*.zig'`: no output (rc 1, nothing found).
- `tool/check_native.sh`: `check_native: ok (macos-arm64, android-arm64, ios-arm64 framework; 4 segments 16 KiB aligned; memcpy word-wise in all three)`.
- `tool/source_digest.py`: `210329772f4e2b519a04f2ad48409ef2db40a5df34ecc3e23bf8de3538dde6b8`, equal to `native/SOURCE-SHA256`.
- `nm -gU` of the committed macOS library against `main`'s committed one: 21 names each, `diff` empty.
- The example's `jniLibs` copy is `cmp`-equal to `native/android-arm64`. Sizes by `stat -f %z`: 2,094,840 (macOS), 2,113,904 (Android) and 2,055,560 (iOS), as `README.md` now says.
- `git grep -n "0\.13\.1[01]"`: 0.13.11 in `pubspec.yaml`, the changelog's first entry, `README.md` 122 and the test's comment. The remaining 0.13.10 lines are history: `PROJECT-STATE.md` and the journey (the orchestrator's at the merge), task and review files, and the header and Dart comments' "from 0.13.10".
- Not rerun: the Python suite (986 tests), `dart analyze` and `dart test`, and the ReleaseFast `check_test_counts`. Nothing I found gave a reason to doubt the builder's and the validator's lines.

Hygiene:
- No home path, no device or person's name in the diff (I searched the added lines).
- The scratch folders are named only by their short names.
- Every figure I checked in the documents names its corpus.
- Thirteen commits on `origin/main..HEAD`, each with exactly one `Co-Authored-By:` line and no `Claude-Session`.

**The documents' figures against the task file.**
- `searchd`: 574.4 / 598.8, 1,145.2 / 1,198.2, 853.7 / 899.2, 115.5 / 149.1, and 684.1 / 712.5 for the fresh build of 28,000 files. These are ruling 10's table and Validation 1's table 4.
- The real update, 211.0 / 215.7: Validation 1, and my R6.
- The library, one file, 102.3 to 113.2 against 128.3 to 147.8: Validation 1's table 7.
- The library, 2,000 larger files, 841.2 to 846.0 against 875.5 to 902.2: Validation 1.
- The medians 3.68 / 3.90, 5.62 / 5.82 and 4.42 / 4.58, and the ratios 0.944, 0.966 and 0.965: the Report.
- "11 to 13 times the text": 12.5, 12.5, 11.3 and 11.5 from the head's peaks and the corpora's bytes.
- Exceptions: R4 and R7.

## What should follow (the owner's aim: efficient and fast without affecting quality)

After this task, the small shapes are held by two heights at one level: the end of the encode (574 at 24,000 files, 1,145 at 48,000) and the dictionary phase (573, 1,083). Below them is `build_documents` (469, 941). At 2,000 larger files the end of the encode stands alone (854; the dictionary phase is 722). Nothing gains at the small shapes unless both top heights fall. Ranked by gain against risk to byte identity:

1. **Dictionary phase and token lists together.**
   - The change, in two parts:
     - The term ids are made in the chunk loop by its interner (first-sight order, which is the order `buildPositionalFresh` gives them today), so the second map `id_by_name` is never built.
     - The fresh token lists get an arena apart from the term bytes and are released after the occurrence pass.
   - Gain, sized from asked bytes only: the map is 2^23 slots × 21 B, about 168 MiB at 24,000 files once presized, and 225 at its doubling before. The token lists are 77.1 MiB at 24,000 files, 70.0 at larger files and 27.2 at the one file. At 24,000 files that would leave `build_documents` (469) as the height, and the release alone would take up to 70 MiB off the larger files' height.
   - Risk: the release is low risk. The ids are medium risk: an update's non-interned fresh documents need the map path kept for them.
   - Measure first: in a scratch build, each part alone and both together, the high-water of each phase at the four shapes, with sha256 identity. Also check, in `mergeCarried` and `mergeStreamedMode`, that nothing reads a fresh token list after `buildPositionalFresh`'s first loop.
2. **Step A** (the encode fused with its layout). After item 1 it holds `terms` (137.6, 273.4 and 225.9 MiB) and `all_postings` (27.7, 55.5 and 45.6) at the height of every shape.
   - Risk: the highest of the three, because it is a second encoder kept byte-identical with `encodeV3Alloc`, and it serves the pure fresh path only.
   - Measure first: the phase heights again after item 1, which tell whether A then gains anything at the small shapes.
3. **The build in bounded runs.**
   - Gain: the only change that alters the slope (13.1 MiB per MiB of text at small files on `main`, 12.5 now), which is what lets the consumer's per-call cap rise.
   - Risk: the largest of the three, because it adds scratch files and a merge, and it brings the S6-T36 review's seven requirements.
   - Measure first: the peak per MiB of text after items 1 and 2.

Small and separate: R1's guard and R8's lifetime figure in the memory test.

## Could not do

- GitHub's jobs on `b880afc5` (no outside service from here) and the `macos-14` runner's footprint (R8).
- The five-run timing rule with controls (R2); I ran a seven-round proxy instead.
- The library (`ss_apply_changes`) path for my identity runs: `searchd` only. The library was exercised by the memory test and by the `cmp` of the binary.
- A Debug `searchd` identity run, the Android and iOS libraries (only the committed ones were checked, by `check_native.sh` and `cmp` of the copies), and Linux.
- The Python suite and `dart test` (not rerun; see the checks).

## Doubts

- My identity corpus is 5,000 to 5,600 files: a shape for paths, not for scale. The scale shapes are the builder's and the validator's, and I did not repeat them beyond the 24,000-file update and search.
- The rename rounds were reported as added and removed (the report has no rename count). I did not confirm from the state file that rename detection paired any of them, so the re-keyed carry path may or may not have run.
- R3's peak location in `searchd search` was not found; I only know it is not in the phases this task changed.
- R1's reachability argument rests on the interner and `id_by_name` having the same load factor. That is true today (both are the standard library's default, 80) and would change if either were given another.
