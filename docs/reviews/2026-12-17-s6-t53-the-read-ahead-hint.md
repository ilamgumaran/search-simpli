**MAY MERGE WITH FOLLOW-UPS.**

# Review of S6-T53: the tests an update's releases lacked, and the read-ahead hint (17 Dec 2026)

The hint is correct and safe to ship on every target the package builds, by reading. Its gain is real where measured. On my own runs, `ss_open` at 48,000 files is 16.7 % shorter cold (204.5 to 170.4 ms, the head lower in 24 of 24 rounds). The library's update with nothing changed is 12.7 % shorter cold (0.694 to 0.606 s, 16 of 16). Both are unchanged warm. Every file I compared was byte-identical to `main`'s, in the 16 timing rounds, 16 races of an update against open handles, and 20 chain steps through older builds. The three committed natives equal fresh builds made by the package's own tool.

**Validation 1's V3 is not the hint's.** The first query after an open is about 0.6 % longer, and the next twenty about 0.5 % shorter, in a build of the head's own code whose advice the system refuses (an invalid advice value; same code placement, no read-ahead). Against that build, the head's first query differs by −0.22 %, +0.05 % and +0.31 %, in three sets where none is significant. The shift comes from where the code is placed in the library, and the hint costs the first query nothing. The changelog and both documents say it is "with the hint" (R3).

**The rework (ruling 26).**
- Each of ruling 20's three caught plants fails as the builder says, and M9 fails its new test.
- M8 is an equivalent mutant, as claimed.
- The test hook records the function's local values, not the arguments the system call is given:
  - a plant that writes `length / 2` or `DONTNEED` into the call itself passes all 808 tests;
  - so does the call removed (R1).
- The hook's "refused" value is not how a C library reports a failure, so a result read the usual Zig way passes too (R2).
- None of this changes a shipped byte.

**Part 0** closes my S6-T52 findings R1, R2 and R4. P1 to P5 each fail a named test. Four new plants against S6-T52's three releases are each caught.

**Before the merge:** nothing is owed.
- **With the merge, recommended (documents only; the stamp does not move; 0.13.14 is not released):** R3 and R4, five sentences.
- **With the next change under `zig/`:** R1 and R2, test hooks only.
- R5 to R7 are information.

**What was reviewed.** Branch `verify/S6-T53-r1` at the task head `53981f79`, against `main` at `3495c930` (0.13.13).
- **Read whole:**
  - the task file (rulings 1 to 26, the three Reports, Validation 1);
  - `git diff 3495c930 53981f79` of every text file;
  - the changelog's 0.13.14 entry, and the added lines of `README.md`, `docs/zig-engine-api.md` and `docs/measured-baseline.md`.
- **Read around each call site:**
  - `snapshot_open.zig`: `open`'s two `mapSection` calls and their `errdefer`s (180 to 220), `mapSection` (238 to 248), `mapReadOnly` (259 to 271), `adviseWillNeed` and its hooks (273 to 310), `unmap` (312 to 328);
  - `apply.zig`: `PreviousMaps` (1471 to 1487), `mapOrRead` (1531 to 1551), `openPrevious` (1570 to 1640), the error branch that releases the maps (924 to 935), `loadProfileSection` (3926 to 3945);
  - `write_scratch.zig` 392, the write's own map, which is not advised;
  - `profile_section.zig`: `sectionChecksum` (313) and `open` (377 to 400).
- **Read in the installed Zig 0.16.0 standard library:**
  - `posix.zig` `madvise` (1408 to 1421; it marks `BADF` `unreachable`) and `MADV` (97);
  - `c.zig` `madvise` (10437: `c_int` result) and the Darwin `MADV` values (1543 to 1559);
  - `os/linux.zig` `madvise` (2827: `usize` result) and `MADV` (8630);
  - `compiler/test_runner.zig` (one test at a time per test binary).

Written by the reviewer (Opus 5.5). The scratch folders, outside the repository:
- `SCRATCH/` is mine for this review;
- `SCRATCH-R/` is mine from S6-T52;
- `SCRATCH-V/` is the validator's;
- `SCRATCH-P2/` is the builder's for Part 2;
- `SCRATCH-52/` holds S6-T52's corpora and base indexes.

The others were only read. Nothing was deleted.

**What I ran** (macOS arm64, Zig 0.16.0; every build, suite and series through the machine's gate, one at a time, in the foreground; the 1-minute load 1.5 to 3.8; free disk at least 114 GB):
- **Debug `zig build test --summary all`.** NONE, then 18 plants, each in its own `git archive` copy of the head and its own Zig cache (`SCRATCH/plant.sh`, `SCRATCH/mkplants.py`; the reviewer's S6-T52 diffs applied with `patch`).
- **ReleaseFast `searchd` and library of three trees:**
  - `main`: `searchd` `8fef24bd…`, library `b96c3668…`;
  - the head: `ac91423c…`, `ab90c382…`, the library equal to the committed macOS native;
  - **inval**: the head with `const advice = 999` in `adviseWillNeed`, a value no system knows, so the call returns `EINVAL` without touching the mapping. Its library is 2,094,920 B, the head's size, and differs from it in 84 bytes (the immediate and the signature).
- **Two control builds read, not made:** the validator's `nohint` and `normal` (`SCRATCH-V/drv/`).
- **Five timing sets** and two identity scenario sets of my own.
- **The package's checks.**

## Findings

**R1. Low. The rework's hook records the function's three local values, not the arguments the system call is given. A plant on the call's own arguments, or the call removed, passes all 808 tests. Ruling 20 asked that "a plant on the call's arguments shows". Do: with the next change under `zig/`, make the call in test builds through a replaceable function that records what it is actually given, then forwards it; and reword the changelog's "check that each was made over the whole mapped range with `WILLNEED`".**
- **Plants on the head** (`SCRATCH/plants/*.log`), each `17/17 steps succeeded; 799/808 tests passed (9 skipped)`, the same as NONE:
  - x1: `madvise(address, length / 2, advice)`;
  - x2: `madvise(address, length, std.posix.MADV.DONTNEED)`;
  - h8: the call replaced by a constant 0.
- **What is caught.** The builder's plants on the locals (`const length = range.len / 2`; `const advice = …DONTNEED`) fail three tests each, as the Report says.
- **The builder says h8 cannot be caught "by construction".** That holds for this hook, not for any hook. A sketch: `const call = if (is_test) test_madvise else std.posix.system.madvise;`, where `test_madvise` records `(address, length, advice)` and forwards to the system.
  - The call site, with its argument list, is then shared by test and release builds. x1, x2 and h8 would each fail the count and range assertions as they are written.
  - What stays invisible is only a plant in a branch a test build never takes, as with M6.
- **Severity: low.** A wrong advice cannot change a byte or an answer (64 + 29 + 80 + my scenarios, every one identical). It can only lose the gain, which no test can see.

**R2. Low. The "refused" hook replaces the call's result with `std.math.maxInt(@TypeOf(real))`. On every libc target (macOS, iOS, Android, Linux with glibc), that is `maxInt(c_int)`, a positive number. A C library reports failure as −1. A later edit that reads the result the way Zig code reads a libc result passes every test. If the system ever refuses an advice, such an edit would end the process in a shipped build. Do: in the same follow-up, use −1 where the result type is a signed C int, and keep `maxInt(usize)` (a negative errno) for the kernel's own call.**
- **Plant x3:** `_ = result;` replaced by `if (std.posix.errno(result) != .SUCCESS) @panic("advice refused");`. Result: `799/808`, nothing fails.
- With libc, `std.posix.errno` reads `errno` only when the result is −1. The validator's plant `if (result != 0) @panic` is caught. This one is not.

**R3. Low, words. The first query after an open is about 0.6 % longer, and the next twenty about 0.5 % shorter, in any build of the head's code, whether or not the read-ahead happens. The changelog, `docs/measured-baseline.md` and `docs/zig-engine-api.md` say it is "with the hint" and "at least in part the making of the call". Do: with the merge, replace that sentence in all three, e.g. "The first query after an open is about 0.5 % longer and the next twenty about 0.5 % shorter than with 0.13.13, warm or cold. A build of the same code whose advice the system refuses shows the same, so it follows the library's code placement, not the read-ahead. The hint itself changes neither (three sets, none significant)."**

The measurement is under "V3" below. In short:
- head against inval, same code placement: −0.22 %, +0.05 % and +0.31 % on the first query (p 0.15, 1.0, 0.064);
- inval against `main`: +0.62 %, +0.59 %, +0.45 % (p < 0.0001, 0.006, 0.02);
- the validator's `nohint` control, which makes no call but has different code placement from `main`, itself moves the warm open by −1.5 % and the first query by −0.3 %.

**R4. Low, words. Do: four corrections with the merge.**
- **`docs/zig-engine-api.md`:**
  - "`ss_apply_changes` with nothing changed takes 0.317 against 0.278 s … and `ss_open` 107.4 against 89.9 ms". The same paragraph writes the new figure first everywhere else ("96.9 MiB against 128.6"), so this reads as the hint making the call longer. Write "0.278 against 0.317 s … 89.9 against 107.4 ms", or "from … to".
  - The same sentence: "the open's map of the previous generation". An open maps the current generation. Say "the update's map of the previous generation and the open's map of its two sections".
- **`docs/measured-baseline.md`:** "The table is in `docs/zig-engine-api.md`". The diff adds no S6-T53 table there; the sentence was carried from the S6-T52 line. Drop it, or point to the task's Report.
- **The changelog:**
  - "and has run on a Mac only". GitHub's Linux jobs ran its tests on `7a4f1bb5` (the rulings after Validation 1). Say "has been timed on a Mac only".
  - "check that each was made over the whole mapped range with `WILLNEED`" says more than the tests see (R1). Say "check the range and the advice the function hands to the system".

**R5. Information. On a phone the hint is safe by reading, and its effect is not known. Do: before the gain is called a phone gain, have the app time `ss_open` and its first query on the iPhone, cold after a long time in the background. The engine's figures are a Mac's SSD.** The reading is under "Is the hint safe" below.

**R6. Information. Validation 1's M6 (the tables on the call's allocator in the branch a test build never takes) cannot fail a Zig test, as ruling 25 says. Something cheap would catch it in the library that ships. Do, if wanted: a case in `tests/test_library_memory.py`, which already runs the ReleaseFast library: an update with nothing changed over about 12,000 small files, with a bound halfway between the head's peak and a P4 build's.** Not built or measured by me. Whether such a bound resolves E2's tables at that size must be measured first, with a P4 build beside the head.

**R7. Information. Ruling 18's "396 of 552 ms in the lexical build's merge" mixes two timers. The builder's figure is `build_lexical` 396.1 ms, of which `merge` is 342.4. Do: when the figure is put to the maintainer, say "the lexical build, 396 ms (342 of them the merge)".** My own stage medians (head, 48,000 files, nothing changed):

| | total | `build_lexical` | of it `merge` |
| --- | --- | --- | --- |
| cold | 604.5 | 430.6 | 364.6 |
| warm | 551.5 | 422.2 | 357.0 |

## Is the hint safe everywhere it will run (by reading, unless "measured")

**The function.**
- `adviseWillNeed` returns `void`. It takes the range's address, length and advice once, records them in test builds only, makes the raw system call and discards the result.
- An empty range is skipped. Neither call site can reach that: `mapOrRead` refuses size 0, and `mapSection` refuses `len` 0.
- `@constCast` on the pointer is sound, because `madvise` writes nothing through it.
- `which` is at most 4 at the update's site and 1 at the open's, inside `[2][5]`.

**The system call on each target.** The raw call (`std.posix.system.madvise`) is right: `std.posix.madvise` marks `BADF` `unreachable`, which is undefined behaviour in a release build.

| target | `std.posix.system` | signature in Zig 0.16 | `WILLNEED` | `maxInt(@TypeOf(real))` |
| --- | --- | --- | --- | --- |
| macOS arm64, iOS arm64 | `std.c` (always libc) | `madvise(*align(page_size) anyopaque, usize, u32) c_int`; 0, or −1 and `errno` | 3 | 2,147,483,647: nonzero, but not a failure as libc reports one (R2) |
| Android arm64 | `std.c` (bionic) | the same `c_int` declaration; `MADV` is `linux.MADV` | 3 | as above |
| Linux, glibc (CI) | `std.c` | as above | 3 | as above |
| Linux without libc | `std.os.linux` | `madvise([*]u8, usize, u32) usize`; a negative errno in the result | 3 | `maxInt(usize)`, read as −1, `EPERM` |

The result is ignored correctly on all four. The validator compiled the tests for the last row. All three committed natives import `madvise` from the system library (`nm`: `U _madvise` on macOS and iOS, `U madvise@LIBC` on Android).

**What the advice does on a read-only private file mapping.**
- **macOS, measured.** It reads the pages in before it returns. With the hint, `open_previous.documents_read` takes 15.8 ms and `lexical_read` 13.7 ms (medians, head, cold, 48,000 files), against 0.03 and 0.02 ms for the bare map on `main`. The checksums that follow drop from 45.1 and 69.0 ms to 2.4 and 2.1. So the read is moved into the call, not added.
- **Linux and Android, by reading of the kernel's behaviour, not verified here.** The advice becomes an asynchronous read-ahead of the file's pages into the page cache, and does not enter them in the process's page tables.
- **On every target,** it changes no byte of the mapping. A refusal or an I/O error in the read-ahead is not reported to the process and is ignored.

**Can the advised range outlive its mapping, or be advised after an unmap?** No.
- The advice is on the line after `mapReadOnly` returns, before the range is stored (`maps.ranges`) or returned.
- Nothing unmaps in between. Every unmap comes later: `PreviousMaps.release`, the `errdefer`s in `open`, `close`.
- A read-ahead still in flight (Linux) fills the file's page cache, not the mapping, so a later unmap or a prune that unlinks the file is harmless.
- **The write's own scratch maps are not advised:** `write_scratch.zig` 392 calls `mapReadOnly` directly. The one-shot open (`snapshot_open.open`, used by `searchd query`) reads and never maps.

**On a phone, with the device locked and the file under data protection.**
- The advice opens nothing and reads no descriptor. It is made inside the same call as the map, right after an `open` of the file succeeded.
- If the file became unreadable in that instant, the read-ahead fails inside the kernel and is dropped. The checksum's fault then fails as it would without the hint.
- The exposure S6-T37 documents (a handle open at the lock may end the process at a later fault) is unchanged.
- Not measured.

**A file in iCloud or evicted.** The file is opened and mapped before it is advised, so whatever materialising a file costs happens before the advice, as before. The documents already say an index must not live in a synced folder. Not measured.

**Under memory pressure.**
- **Before the hint,** the checksum passes already read every page of every advised section, in order, within the same call:
  - `inspect` and `sectionChecksum` for the update's five;
  - `open`'s two checksums for the handle's two.
- **With the hint,** the set of pages brought in is the same. Only the moment changes: one request per section at the start, instead of faults through the pass. At 48,000 files, one `ss_open` advises 183 MB (documents 97,129,675 B, lexical 85,868,773 B).
- **These are clean file-backed pages.** iOS's memory limit counts the physical footprint, which leaves them out. On macOS I measured the footprint and the resident size unchanged to 0.04 MiB in every cell, like both agents. On Android the pages count in the resident size only once touched, and the checksum touches all of them either way.
- **So the hint should not raise the chance of a memory kill, by reading.** What a burst can do is push other clean pages out a few milliseconds earlier, or have its own read-ahead dropped before use and read again (time, not memory).
- **Not known, because no phone was measured:**
  - whether iOS or Android honour, cap or ignore a 100 to 200 MB advice;
  - the time on a phone's storage;
  - whether the burst triggers a memory-pressure notification sooner;
  - Android's resident size.

## The rework, as a validator would check it (ruling 26)

| check | result |
| --- | --- |
| ruling 20's plants, NONE first | h5, h7, h9 fail as the Report says; h8 passes, and so do x1, x2, x3 (R1, R2); table below |
| ruling 21 | M9 fails its test; M8 passes and is an equivalent mutant (below) |
| fresh natives by `tool/build_native.sh` in a scratch copy of the head (`SCRATCH/pkg`, NDK 28.2.13676358, all four targets compiled, the iOS framework linked by the script's own commands; `SCRATCH/pkg-build.log`) | sha256 equal to the committed files: macOS `ab90c382…`, Android `82275512…` (and the example's `jniLibs` copy), iOS framework binary `89ba29dc…` |
| sizes (`stat -f %z`) | 2,094,920 / 2,116,920 / 2,071,992 B, as `README.md` says |
| `python3 -I bindings/dart/search_simpli/tool/source_digest.py` | `7f0795cd…ae64`, equal to `native/SOURCE-SHA256` and to the fresh build's stamp |
| `python3 -m unittest tests.test_native_freshness` | `Ran 3 tests … OK` |
| the hook in the natives | `strings` and `nm` find no `test_advice`, `AdviceSite`, `adviseWillNeed` or `advice refused` in any of the three; `madvise` is imported in each |
| Debug `zig build test --summary all` (NONE) | `Build Summary: 17/17 steps succeeded; 799/808 tests passed (9 skipped)`, 2 min 40 s |
| `python3 -I scripts/check_test_counts.py --log` of that run | `check_test_counts: OK (6 steps, 808 tests: …)` |
| `zig build test-abi --summary all` | `abi_test: 26/26 checks passed`, `Build Summary: 8/8 steps succeeded` |
| `check_layers.py`, `check_requirements.py`, `check_no_home_paths.py`, `git diff --check 3495c930 53981f79` | OK (808 tests), OK, nothing, clean |

**M8, judged.** With the length check removed, a profile file of another length is still refused:
- if its stored checksum is not the bound one, by the manifest's checksum comparison;
- if it is, by `profile_section.open`. A different length means a different header (bytes 16 to 24 hold the body's length), so the file passes `open` only if its computed checksum equals the bound one: a 64-bit collision.

A file of the bound length plus trailing bytes fails `open`'s length check (`Truncated`). `sectionChecksum` returns null on a short file, so nothing reads past the end. I could not write a test that tells M8 from the head, and agree it is equivalent.

**h8, judged.** True for this hook; not true of every hook (R1).

## Part 0's tests, and new plants against S6-T52's three releases

Each plant is in its own copy of the head and its own Zig cache, Debug `zig build test --summary all`, out of 808 tests (9 skipped in every run):

| plant | edit | result | tests that fail |
| --- | --- | --- | --- |
| NONE | | 799, 17/17 steps | |
| P1 (`SCRATCH-R/plants/p1-…diff`) | hash copy before the release | 798 | R2a (E1), through a real arena |
| P2 | `owned_length` 0 for `.walk` | 797 | R2a; V1 (`expected 30754, found 0`) |
| P3 | refused profile map taken as no profile | 798 | R4 (E3) |
| P4 | tables on the call's arena unless a test names one | 798 | R2b (E2) (`expected 21671, found 29343`) |
| P5 | text freed and still kept as `read` | 798 | R1 (E1) |
| h5 (ruling 20) | `const length = range.len / 2` | 796 | the open's test (`expected 408, found 204`), the update's count and refused tests (`expected 2133, found 1066`) |
| h7 | the zero-length guard removed | 798 | ruling 20's zero-length test |
| h9 | `const advice = …DONTNEED` | 796 | the same three (`expected 3, found 4`) |
| h8 | the call replaced by a constant 0, record kept | **799, none** | (R1) |
| x1 | `length / 2` in the call only | **799, none** | (R1) |
| x2 | `DONTNEED` in the call only | **799, none** | (R1) |
| x3 | the result read through `std.posix.errno` | **799, none** | (R2) |
| M9 (ruling 21) | the manifest's checksum check removed | 798 | ruling 21 (M9) |
| M8 | the length check removed | **799, none** | none: equivalent |
| N1 (E1) | the previous record looked up by `old.rel`, not `old.prev_record` | 795 | S6-T52 ruling 16 (E1) (`expected 62796, found 0`), R1, V2 move, V2 profile off |
| N2 (E2) | `initial` freed after the counts but not emptied, so `releaseTables` frees it again | 430, 369 crashed | `panic: incorrect alignment` in `ops`, `abi` and most update tests |
| N3 (E3) | `PreviousMaps.release` leaves the profile's range mapped | 789, 10 failed | seven S6-T37 mapping tests, S6-T52 ruling 15 (E3), two S6-T38 scratch tests |
| N4 (E2) | the carried file put into the table through the call's allocator | 790, 9 crashed | `panic: incorrect alignment`: S4-T11 random mutations, S6-T52 rulings 13 and 16 (E1), R1, R2b, V2 |

- **My S6-T52 findings are closed.**
  - R1: the damaged-profile test catches P5.
  - R2: R2a catches P1 and P2 through a real arena with walked files; R2b catches P4.
  - R4: the test with a root that retains no source catches P3.
- **N1 to N4 are new:** neither agent tried them. Each is caught, N2 and N4 only by Debug's checks in the page allocator. In ReleaseFast they would be undefined behaviour, as for any double free.
- **M6** cannot be caught by a Zig test (R6 says what could catch it).
- **V1's test** is a fair stand-in for its race, for the validator's reasons. The guard it tests protects the Debug and ReleaseSafe builds, as ruling 25 records.

## The test hooks in `snapshot_open.zig`

- **Right for this file.** `test_refuse_map` already lives beside `mapSection`, and the counters are next to the one function that is counted.
- **Out of release builds.** Every read and write of the hooks is behind `@import("builtin").is_test`, which is known at compile time. The `pub var`s are then unreferenced and not emitted: no string in any native, and the head's library is byte-identical to the committed one.
- **Safe if tests ran in parallel?** They are plain globals, like the thirteen hooks before them.
  - Zig 0.16's test runner runs one test at a time in each test binary.
  - No test spawns a thread that opens or updates while another does. The three spawns (`lazy_open_test`, `abi_index_folder_test`, `query_utf8_test`) are loads of an opened folder, one write joined at once, and a query.
  - Tests run in parallel threads would break all the hooks alike.
- **One looseness.** `test_advice_seen` is cleared only by the zero-length test, so a later step could see an earlier step's record. The count assertions beside every range assertion close that.

## Measured claims (my runs; `SCRATCH/drv/results/*.jsonl`)

Drivers: the validator's `run.py`, `rd.py`, `rdrive.py` and `libdrive.py`, copied and read:
- a new `cp -c` clone of S6-T52's base for every run;
- one discarded run, then interleaved rounds, the order rotated and reversed in even rounds;
- warm means the clone read whole just before;
- the sha256 of every file after each update.

`SCRATCH/drv/pair.py` gives the paired per-round difference and an exact sign test. The 1-minute load at each set's start was under 6.

| set | builds, rounds | load start → end | result (medians) |
| --- | --- | --- | --- |
| library, nothing changed, **cold**, 48,000 | `main`, head, inval; 16 | 1.91 → 1.68 | `main` 0.6935 s, **head 0.6055 (−12.7 %; paired −11.9 %, lower in 16/16)**, inval 0.6975 (paired −0.5 %, 9/16, p 0.80); 0 rounds with differing bytes; footprint 96.89 / 96.88 / 96.92 MiB, resident 321.36 / 321.34 / 321.40 |
| library, nothing changed, **warm**, 48,000 | same; 16 | 1.63 → 1.53 | `main` 0.5635, head 0.5525 (paired −0.35 %, 9/16, p 0.80), inval 0.5550; 0 rounds differ; footprint 96.89 / 96.91 / 96.92 |
| `ss_open`, first query, twenty more, **cold**, 48,000 | `main`, head, inval; 24 | 2.00 → 2.02 | `ss_open` **204.5 → 170.4 ms (−16.7 %, 24/24)**, inval 203.3 (paired +0.02 %); first query 211.0 / 211.8 / 211.1; twenty 81.9 / 81.6 / 81.3 |
| the same, **warm**, 48,000 | `main`, head, inval, `normal`, `nohint`; 40 | 3.59 → 2.03 | `ss_open` 153.2 / 149.1 / 153.9 / 150.6 / 150.9 ms; first query 215.4 / 217.1 / 217.3 / 216.5 / 214.6; twenty 84.1 / 83.3 / 83.6 / 83.4 / 83.9 |
| the same, **warm**, 24,000 | `main`, head, inval; 40 | 1.94 → 1.90 | `ss_open` 81.8 / 79.3 / 81.5 ms (head −3.1 %, 39/40); first query 107.1 / 107.9 / 107.8; twenty 47.6 / 47.4 / 47.3 |

Every footprint and resident median agrees across builds to 0.04 MiB (438.4 and 617.2 MiB for the read path at 48,000; 225.9 and 318.1 at 24,000).

**V3: what moves the first query** (paired median difference, the share of rounds in which the first build named is lower, exact sign test):

| set | head − `main` | inval − `main` | **head − inval** (the read-ahead alone) |
| --- | --- | --- | --- |
| warm, 48,000 (40 rounds) | +1.43 ms, +0.66 %, 5/40, p < 0.0001 | +1.34 ms, +0.62 %, 7/40, p < 0.0001 | −0.48 ms, −0.22 %, 25/40, p 0.15 |
| warm, 24,000 (40) | +0.64, +0.60 %, 7/40, p < 0.0001 | +0.64, +0.59 %, 11/40, p 0.006 | +0.05, +0.05 %, 20/40, p 1.0 |
| cold, 48,000 (24) | +1.37, +0.65 %, 4/24, p 0.002 | +0.96, +0.45 %, 6/24, p 0.02 | +0.66, +0.31 %, 7/24, p 0.064 |

- **The twenty queries after it:**
  - head − `main` −0.60, −0.58 and −0.46 %;
  - inval − `main` −0.36, −0.45 and −0.72 %;
  - head − inval −0.13 % (p 0.27), 0.00 % (p 0.87) and +0.17 % (p 0.54).
- **The open, head − inval:** −3.35 % warm at 48,000 (40/40), −3.07 % warm at 24,000 (37/40), −16.6 % cold (24/24). inval − `main` on the open is +0.39 %, −0.05 % and +0.02 %, none significant.
- **The validator's controls,** compiled from different code (`nohint` differs from `main`'s library in 12,784 bytes at the same size):
  - `nohint` − `main` moves the warm open by −1.45 % (33/40) and the first query by −0.34 % (29/40, p 0.006) with no call at all;
  - `normal` − inval moves the open by −1.9 % (33/40) and the first query by −0.31 % (p 0.017).

**Answer.** V3 is real as a difference between the two libraries. It is not caused by the read-ahead, nor by "the making of a call": a call the system refuses at once produces the whole of it. Effects of up to 1.5 % in these cells follow where the code is placed. So:
- accepting it was right, and is right on the owner's aim: the hint costs the first query nothing measurable;
- the open's gain is the hint's alone (head against inval: 3 % warm, 17 % cold);
- **no variant is needed** to keep the open's gain without the first query's cost, because there is no such cost to remove. I measured no variant beyond inval.
- The words that attribute it to the hint are R3.

**The figures of the changelog and the documents.** I recomputed the builder's rows (`SCRATCH-P2/drv/results/run.jsonl`, `rd.jsonl`) with my paired script:
- the cold library cells: 0.3165 / 0.2780, 0.3170 / 0.2755, 0.6220 / 0.5435, 0.6395 / 0.5490;
- `ss_open` cold: 107.38 / 89.94, 107.89 / 90.49, 202.75 / 168.41, 203.31 / 168.71;
- the warm library cells: 0.2615 / 0.2515, 0.2830 / 0.2795, 0.5285 / 0.5165, 0.5275 / 0.5170, 0.7815 / 0.7635, 0.7970 / 0.7975;
- `ss_open` warm: 80.31 / 77.66, 79.90 / 77.79, 148.32 / 143.46, 149.73 / 144.61;
- the loads at the sets' starts, 1.66 to 3.08;
- the memory figures.

Every figure in the entry and the two documents equals these to its rounding, and the 40-round figures equal Validation 1's. My own sets agree in sign and size: cold −12.7 % and −16.7 % where the entry says 12.6 to 14.2 % and 17 %.

## Identity on scenarios of my own (sha256 of every file of the index folder; `main` against the head)

| scenario (`SCRATCH/drv/race.py`, `old.py`) | runs or steps | result |
| --- | --- | --- |
| **an update racing open handles, in one process through one library:**<br>• 2,000 new files onto 24,000 (`ss_apply_changes`);<br>• one thread queries a handle opened before the update;<br>• another opens, queries and closes new handles in a loop through the publish;<br>• with and without `{"keep_generations":1}` (the old handle's files pruned under it) | 16 (4 + 3 × 4) | **files identical** in every pair (two digests: one per keep setting). The old handle answered the pre-update bytes throughout and after. The looping thread opened 3 or 4 handles per run, none failed, and saw both generations' answers (two digests) in every RACE2 run. The new handle's answers are equal across builds and differ from before. |
| **a base written by the head (and by `main`), then updated by 0.13.12 and by 0.13.9** (`searchd`; `SCRATCH-R`'s mixed corpus of 492 files):<br>• nothing;<br>• a changed `.py`, a changed `.md`, one deleted, one new `.txt`;<br>• the head again with nothing;<br>• the old build back to the first folder;<br>• all of it without and with `--filename-index` | 20 steps | **identical** at every step; every exit status 0 |
| the timing rounds above (update) | 32 rounds, `main`, head, inval | 0 rounds with differing bytes |

## What should come next in the engine (the owner's aim: efficient and fast, without affecting quality)

**What a person waits for in the app is the open and the first query.** At 48,000 small files, warm, on a Mac:
- `ss_open` is 149 ms with the hint;
- the first query is 217 ms (107 at 24,000);
- the next twenty together are 83 ms.

The first query after an open costs more than the open and fifty times a later query. The header says the title field is derived from the generation's records at the first query on a handle. **What I would measure first:**
1. **Where the first query's one-time 217 ms goes** (stage timers inside it, at 24,000 and 48,000 files). It may be work that could be stored in the index or bounded. That is the read path a phone user feels, and the hint does nothing for it.
2. **For the update, how much of the new lexical section is byte for byte the old one's,** term by term, after an update with nothing changed and after 2,000 new files. Measured from two generations in scratch, no product change. The merge is 357 to 365 ms of a 552 to 605 ms call at 48,000 files (R7). If most of the postings are unchanged bytes, a copy path for unchanged terms is the cheapest large cut for every update that is not empty.
3. **On the phone, in the app:** `ss_open` and the first query, cold after a long background (R5).

**What I would not build:**
- more `madvise` variants: the open's gain is whole, and the update's last cold cost of `open_previous` is 49 ms;
- a parallel merge (threads and memory on a phone, for a cost the copy path may remove);
- anything that writes nothing on an empty update. That is D9, the maintainer's, and it is still the largest lever for an app that rescans an unchanged folder: 0.55 to 0.61 s of call and 193.9 MB written at 48,000 files, for no change. It should be put to him with those figures, and with R7's correction.

## What I did not check

- **Suites I did not rerun** (both agents ran them, and their logs agree):
  - the whole Python suite and `tests.test_library_memory`;
  - `dart analyze` and `dart test`;
  - `tool/check_native.sh` and `bundle_probe.sh`, which write into the repository.
- **GitHub's checks** on `53981f79`. Nothing is sent to an outside service by this review.
- **Not run anywhere:** a phone, Android, iOS or Linux; the 96,000-file base; a disk never read (every "cold" here is a new clone over recently read blocks).
- **Not timed:**
  - `searchd index --update` with the hint (identity only);
  - the library with 2,000 new files cold.
- **The kernels' behaviour under `madvise`** (Darwin's and Linux's, beyond what the stage timers show on macOS) is from my knowledge of them, not from sources read here.
- **The follow-ups proposed in R1, R2 and R6** were not built. That they would catch x1, x2, h8, x3 and M6 is by reading.
