**MAY MERGE WITH FOLLOW-UPS.**

# Review of S6-T52 Part 2: what an update holds, the three releases (17 Dec 2026)

The three releases are correct. I read every reader of each released thing on every path the brief names, and none comes after its release. Every file of every generation was byte-identical to `main`'s on 29 update steps of my own that neither agent ran, and on 18 measured runs. The three committed natives' stamp equals the source digest, and the macOS library equals my build of the head.

**What is not guarded:** the tests prove that each release is *called*, not that it *lowers* anything, and no test reaches a reader of a released text. Five plants of mine, each a one- or two-line edit, pass all 786 tests. One of them (P5) makes the head write a wrong profile section in ReleaseFast, silently (R1). Another (P1) puts back 48.4 MiB of the 63.3 MiB the command line gains at 24,000 files (R2).

**Ruling 24:** the cost is real but small, and it is the map, not the page allocator. Mapping the previous profile section costs about 11 ms at 48,000 files when that file is not in the system's file cache, as in every timing set (they all run on a new clone). With the file cached, the map is 0.3 ms faster than the read. My two sets of sixteen give the head +0.9 % and +0.7 % on the call's own wall, not +2.9 %. The changelog's quote can stay.

**Before the merge:** nothing is owed. **Follow-ups, with the next change under `zig/`:** R1 and R2 (tests), R4 (a test), R6 (a one-line read-ahead hint, measured −10 % of the call on a cold update). **Words, with the merge or the next document change:** R5. R3 and R7 are information.

**What was reviewed.** Branch `verify/S6-T52-r1` at the task head `2f045981`, against `main` at `0b17ca80` (0.13.12).
- **Read whole:** the task file (rulings 1 to 26, both Reports, Validation 1); `git diff 0b17ca80 2f045981` of every text file; `zig/src/core/update_release_test.zig`.
- **Read in `zig/src/core/apply.zig` at the head:**
  - `Work`, `releaseTables` (579 to 612);
  - `releasableAtHash` and `previousRecordAgrees` (646 to 671);
  - `applyParsed` (861 to 1454): the previous generation, the change loop, the counts, the call of `buildGeneration`, the publish;
  - `mapOrRead`, `readWhole` (1531 to 1558); `readChecked`, `readContent` (1797 to 1830);
  - `loadPrevious` and `putLoaded` (2097 to 2240); `buildPositionalMerged` (2317 to 2350);
  - `detectRenames` (3800 to 3890); `loadProfileSection` (3925 to 3945); `orderedFiles` (3967 to 4006); `SourceWalk` (4105 to 4133);
  - `buildGeneration` (4164 to 4630).
- **Read elsewhere:**
  - `source.zig` `carriedRecord` (115); `source_v2.zig` `rebuildChecked` (229 to 254) and `encodeMarked` (320 to 400);
  - `profile_section.zig` `open` (377 to 400); `snapshot_open.zig` `mapReadOnly` (257 to 269); `interfaces/abi.zig` `ss_apply_changes` (55 to 75, 520 to 560).
- **Read in the installed Zig 0.16.0 standard library:**
  - `heap/ArenaAllocator.zig`: `alloc` 332 to 549, `free` 608 to 633;
  - `mem/Allocator.zig` `free` 448 to 449: in Debug a freed block is filled with `0xAA` before it is given back;
  - `heap/PageAllocator.zig` `free` 180 to 194.

Written by the reviewer (Opus 5.5). `SCRATCH/` is my scratch folder outside the repository; `SCRATCH-1/` is Part 1's builder's and `SCRATCH-B/` Part 2's builder's. The other agents' folders were only read. Nothing was deleted.

**What I ran** (macOS arm64, Zig 0.16.0; every build, test run and series through the machine's gate, one at a time, in the foreground):
- **ReleaseFast builds** of `searchd` and the library from `git archive` of:
  - `main`, `7c21a7ad` (E2 alone), `37a92186` (E2 and E3), and the head;
  - package 0.13.9 (`1fcb2a07`);
  - two plants, and one experiment.
- **My builds against the others'.** `main`'s `searchd` is `c785d209…`, the head's `8fef24bd…`, the same as the validator's. The head's macOS library is `b96c3668…`, equal to the committed one.
- **Debug `zig build test --summary all`:** NONE, then five plants, each in its own copy of the head and its own cache.
- **Four timing sets, three memory cases, 29 update steps,** and the package checks.
- The 1-minute load was 2.4 to 6.6 over the session (6.6 only while my first builds ran). Free disk stayed above 115 GB.

## Findings

**R1. Medium. No test reaches a reader of an unchanged file's text after E1 releases it. A use after the release passes every test, and in ReleaseFast it writes a wrong profile section without an error. Do: a follow-up test, with the next change under `zig/`.**

- **Plant P5** (`SCRATCH/plants/p5-released-text-still-read.diff`, one added line at `apply.zig` 1306): the text is freed, and the slice is still kept as `carried.read`. Debug: `786/795 tests passed (9 skipped)`, the same as NONE.
- **The same plant built ReleaseFast** (`SCRATCH/pfx-p5`), run on my scenario "profile damaged" (below):
  - `profile-2.hybprf` and `MANIFEST` differ from `main`'s, and so does `profile-3.hybprf` after a second update;
  - every exit status is 0;
  - the head itself is identical to `main` there.
- **Why the suite is blind.**
  - The released text has one reader left, `buildGeneration` 4283 to 4308 (`bytes = file.fresh orelse file.read`). It reads the bytes only:
    - where the chunks are not the previous ones (no `carried_v2`, 4391 to 4401);
    - or where the previous profile has no entry for the file (4414 to 4425).
  - No test updates read, unchanged files over a previous generation whose profile is unreadable or whose chunks differ (P5 passes all 786), so the dangling slice is never read.
  - In Debug the arena's memory stays mapped (the freed block is filled with `0xAA`, then reused by the next read), so nothing faults.
- **Do.** `update_release_test.zig`'s `runCase` already writes the same update with and without the release (`test_keep_unchanged_text`) and compares the listings. One more case, the previous `profile-N.hybprf` damaged by one byte before the update, catches P5. (By reading: P5 then computes the profile from poisoned bytes, and the listings differ. I did not build that test.)

**R2. Low. The tests of E1 and E2 run over a counting allocator that frees any block, so they cannot see whether a release lowers anything in the allocators the product uses. The command line's path, where E1's measured gain is, is not tested at all. Do: a follow-up with R1.**

Ruling 16 as written is met: each release removed fails a named test (the builder's plants 1, 2, 3, 5, 6 and 8; for a release moved, the builder's 4 and 7 and the validator's b, c and e1). What follows is about the effect, not the call.


Three plants, each passing all tests in Debug (`786/795`, 9 skipped):
- **P1** (`p1-hash-dupe-before-release.diff`, two lines). The 64-byte hash copy is moved back above the carried check, where `main` had it. The text's buffer is then no longer the arena's last allocation, and the arena's `free` does nothing (`ArenaAllocator.zig` 620 to 622).
  - Built ReleaseFast, `searchd index --update` with nothing changed at 24,000 files peaks at **98.7 MiB**, against the head's 50.3 (two runs each).
  - 98.7 is exactly the build with E2 and E3 alone, so E1's whole gain is gone.
  - `update_release_test`'s E1 test passes because its call allocator is `Counting` over an arena, and `Counting.free` frees any block.
- **P2** (`p2-walk-never-released.diff`). `owned_length` is 0 for `.walk` content, so a walked file's text is never released. Every E1 test uses `.file` content; nothing walks.
- **P4** (`p4-tables-on-arena-outside-tests.diff`). The tables go back on the call's arena unless a test names an allocator. All of E2's gain is gone outside tests.
- **Do.**
  - Run the E1 case once more through a real `std.heap.ArenaAllocator` as the call's allocator, with `.walk` content (as `searchd` walks). Assert that the arena's end, or `queryCapacity`, after the change loop is below the kept run's by the texts' bytes.
  - For E2, a one-line test that `tablesAllocator()` is the page allocator when no test allocator is named.
  - No clock and no footprint is needed for either.

**R3. Low, information (ruling 24). E3's map costs about 11 ms at 48,000 files when the previous profile file is not in the file cache, and nothing measurable when it is. E2 costs nothing measurable. My two cold sets give the head +0.9 % and +0.7 %, not the validator's +2.9 %.** The full answer is below, under "Ruling 24".

**R4. Low. The test of E3's fall-back cannot tell a profile section that was read from one recomputed from the source. That difference matters only for a root that retains no source, and that root is not in the test. Do: a follow-up test.**
- **Plant P3** (`p3-refused-profile-map-not-read.diff`, one line). Where the profile map is refused, `loadProfileSection` returns null (no previous profile) instead of reading the file. Debug: `786/795`, nothing fails.
- **Why.**
  - "S6-T52 ruling 15 (E3): where the profile section cannot be mapped it is read …" compares the listings of a refused and a mapped run.
  - With the source retained, `buildGeneration` rebuilds every unread file's profile record from the previous source section (4414 to 4418), so the files are the same either way.
  - For a root that retains no source (a `local` root by default, `defaultRetain`, 252 to 254), an unread file would lose its profile record.
- **Do.** Run that test once more with a root declared `"retain_source":false` and at least one file not named in the update.

**R5. Low, words. Do: one sentence each, with the merge or the next document change.**
- **"E1 … is the command line's only … a host never held it"** (changelog 0.13.13; the same idea in `docs/zig-engine-api.md`'s last update paragraph). E1 also applies to a host that names files by path (`file` content, `allow_file_reads`) under a root that retains source. I measured it with `searchd apply --allow-file-reads`, 6,000 small files, the same request of 6,000 `change`s with the same bytes, two runs each (`SCRATCH/results/mem.jsonl`):

  | root | `main` | E2 and E3 only | head |
  | --- | --- | --- | --- |
  | declared `"retain_source":true` | 31.4 MiB | 28.0 | 16.2 |
  | a `local` root as declared by default (no source retained) | 28.7 | 25.8 | 25.4 |

  - With the source retained, E1 is worth 11.8 MiB (the text is 11,963,943 bytes).
  - With the default root, E1 does not apply: there is no record to compare with. The 0.4 MiB left is the 64-byte hash copies the carried file no longer makes.
  - The Dart binding exposes `allowFileReads`, so a host can be in the first case.
- **`docs/measured-baseline.md`, "Time not higher (…the library 0.71 against 0.70…)".** The line contradicts its own figure. "Within 3 %" would be exact.

**R6. Information, a candidate for the next engine task, measured in scratch only.** One line in `mapOrRead`, `std.posix.madvise(range, WILLNEED)` after the map (`SCRATCH/src-willneed`), cut a cold update with nothing changed at 48,000 files through the library:
- the call's median from 0.659 to 0.591 s (−10.3 %);
- `open_previous` from 135.8 to 48.4 ms;
- the profile step from 15.0 to 5.6 ms, which removes R3's cost;
- the peak unchanged (96.9 MiB).

This was ten interleaved runs each (set W), on a Mac, not a phone, and the bytes written were not compared. Most of the gain is in the checksum passes over the four sections S6-T37 already maps. With their pages cached (set B), those passes take 6.6 to 6.9 ms, against 35 to 68 ms cold.

**R7. Information. V1 and V2 of Validation 1 are follow-ups, as ruling 25 says.**
- **V1, the whole-buffer guard.** It is defence in depth, by construction:
  - `.file` content cannot have a short read, because `readContent` refuses a size that changed (1822 to 1823);
  - `.walk` content can read short only if the file shrank between its `statFile` and its read;
  - without the guard, that race would free `bytes[0..owned_length]`. That is still the whole block in ReleaseFast, and a bounds panic in Debug.
- **V2.** It is covered by R1 to R4's tests better than by the unit test alone.

## The three releases, line by line

**E1: an unchanged file's text, freed at its hash** (`apply.zig` 1282 to 1311, `releasableAtHash` 657, `previousRecordAgrees` 668).

- **What is freed.** `bytes[0..owned_length]`, the buffer `readContent` allocated (1816) at the file's stated size, to the call's arena.
  - The free is made only when:
    - the content is the engine's;
    - the file is not a move, and the profile is on;
    - the buffer is whole;
    - the previous source section is `HYBSRC02` and holds the record, with an equal `text_length` and digest.
  - The block is filled in one call (`readFile` or `readSliceAll`), never read in pieces and never grown.
- **Is it the arena's last allocation?** Yes, by construction today. Between `readContent`'s `alloc` and the `free`, the code makes no allocation:
  - `readChecked`'s sniff and UTF-8 check, `hashHex` (stack), `kindForPath`;
  - `releasableAtHash`: `held.find` and `bytesToHex` (stack).
  - The table put after the free goes to the page allocator (E2).
- **What the arena does with a block that is not its last:** nothing (`ArenaAllocator.zig` 620 to 622). So the saving depends on this order, which no test holds (P1, R2).
- **Alternating changed and unchanged files.** Measured, not assumed: 24,000 small files with every other file (in path order) given one more line, `searchd index --update`, two runs each, `SCRATCH/mem.py`:
  - `main` 351.8 MiB, E2 and E3 only 346.1, the head **322.8**, files identical;
  - E1 saves 23.3 MiB, about the 12,000 unchanged files' text plus their hash copies;
  - a kept text does not stop the next file's block from being reclaimed, because each block is freed right after it is allocated.
  - What is freed goes back to the arena, not to the system. A node grown for a large text stays held, so the footprint keeps the largest single text.
- **Readers after the free.** `carried.size = bytes.len` is taken before it. `File.read` is read only at 4283. The release leaves `read` null, so `buildGeneration` takes the `unread_v2` path, and three things change there:
  - the record is `carriedRecord(entry, true)` (`bytes_from_section`, used only to skip a UTF-8 check, `source_v2.zig` 359);
  - where the chunks are the previous ones, the record is copied (`carried_v2`), as `main` did for the read text;
  - otherwise, and for a missing profile entry, the text is rebuilt from the previous section and SHA-256 checked (`rebuildChecked`). Its bytes are the ones read, because the digest was compared at the hash.
  - `SourceWalk.find` (4111) finds an entry exactly when `Section.find` does, since the files come in path order (`orderedFiles`). So a file released at the hash always takes `unread_v2`, and never loses its retained source.
- **On other paths:**
  - **the two merges and the fall-back after `ScratchUnavailable`:** read `sources`, never `File.read`;
  - **an error return:** leaves the freed block in the arena;
  - **the host's bytes:** never freed;
  - **rename detection:** works on `from_content` files only, which a carried file is not;
  - **file-name sections:** read documents only;
  - **a root that retains no source, or the older section form:** kept.
- **A chunker or analyzer change between runs.** The carried branch needs the state's chunker id to equal the file's (1284), so a file whose chunker changed is chunked afresh and never released. An analyzer change is refused before any file is read (`AnalyzerMismatch`, 950; my scenario).
- **How a use after it would show.** It would not fault in Debug or in ReleaseFast, because the block stays mapped. It shows only as different output bytes, and no test reaches such a reader (R1).

**E2: three tables on the page allocator** (`Work.tables` 589; `releaseTables` 605 to 612; `defer` 971; `initial` 1387 to 1389; the rest 4529 to 4530).

- **What is freed.** The three tables' own storage: `File` values, keys' pointers, and the order list. The strings they point to are in the arena and stay.
- **Every reader comes before its release.**
  - `initial` is last read by the counts (1360 to 1385). `detectRenames` (1356) runs before them.
  - `files` and `order` are last read through `orderedFiles`' pointers. The last such reader is `profile_inputs` (4523 to 4528), which copies `record` (an arena slice) and `mtime_ms`.
  - After 4530, `buildGeneration` reads `documents`, `retained`, `state_files`, `profile_fields` and `prev`, none of them in a table.
  - `applyParsed` reads no `work.` after the call (1403 to 1454).
- **On other paths.**
  - The `ScratchUnavailable` fall-back and every encode come before 4530.
  - An error part-way leaves through the `defer`. `releaseTables` sets `.empty` after each `deinit`, and a `deinit` of `.empty` frees nothing, so a second release is a no-op.
  - A failed growth (`put`, `ensureTotalCapacity`) leaves the old table whole. The builder's test fails allocations 0, 1, 2 … in turn.
  - I found no table put through another allocator outside test code: every `put`, `ensureTotalCapacity` and `append` names `work.tables`.
- **How a use after it would show.** Freed pages are unmapped (`PageAllocator.zig` 194), so a read faults in Debug and in ReleaseFast. The validator's plant b and the builder's plant 4 show it.
- **The system calls.** One `mmap` per table at the load (sized once from the state), and one `munmap` each at the release. A hash map grows by doubling, so a fresh build or a batch past the load factor adds a few more pairs. `load_previous` was 5.58 ms on `main` and 5.68 ms on E2 alone (medians of 16, set A).

**E3: the previous profile section mapped** (`loadProfileSection` 3925; `mapOrRead` 1538).

- **When it is unmapped.** By `previous_maps.release()` at 1408, right after `buildGeneration`. That comes before:
  - the publish at 1415, which writes the remaining sections, renames `MANIFEST` and prunes;
  - `INDEX-STATE.json` at 1427.

  This holds for `searchd` and through `ss_apply_changes` alike: both reach `applyParsed`. The writer writes no file while the map is held, except its own new scratch files.
- **Who reads it.** `profile_section.open` checks the whole range (its checksum touches every page) and copies the paths. The entries' `fields` point into the map and are copied by `appendSlice` (4409). Nothing of it is in `Built`.
- **My `keep1` scenario** (`--keep-generations 1`, the previous generation pruned at each step) was identical to `main`.
- **A reader the host opens during the update** maps or reads the current generation's files on its own. Two private read-only maps do not interact. A prune that unlinks a file a reader still maps is the behaviour S6-T37 already documents, not new.
- **A refused map.** `mapOrRead` falls through to `readWhole`. On a phone with the file under a protection class that is locked, the `open` fails, so the read is reached and fails too. `loadProfileSection` then returns null (`else => return null`), exactly as `main`'s read did, and the profile records are recomputed from the source.
- **What is new.**
  - The window in which a locked file or a truncation by another process can end the process grows by one file (7.25 MB at 48,000 files) for the length of one build. That is the same kind of exposure as the four sections S6-T37 maps, documented there.
  - No descriptor is held: `mapOrRead` closes the file after the map.
  - The address space grows by the file's length. Every shipped target is 64-bit, and a refused map reads as before.
  - On iOS and macOS clean mapped pages are outside the physical footprint, which is why the measured gain is real there. On Android they count in the resident size: not measured.
- **How a use after it would show.** A fault in any build (the validator's plant c).

## Ruling 24: the library with nothing changed at 48,000 files

**Method.**
- `SCRATCH/t24.py`, through `libdrive.py` (Part 1's driver, copied).
- Every run on a new `cp -c` clone of Part 1's base of 48,000 small files, after one discarded warm-up per build.
- Rounds interleaved, the order of the builds rotated and reversed every other round.
- The library's own stage timer is on (`SEARCH_SIMPLI_APPLY_STAGES=1`).
- I read three times for each run: the call's own wall (`time.monotonic` around `ss_apply_changes`, in ms), the process's `real`, and the stages.

| set | builds, rounds | load at start / end | call median, s (against `main`) | process `real` median | the profile step, ms (median) |
| --- | --- | --- | --- | --- | --- |
| A, cold clone | `main`, E2, E2+E3, head; 16 each | 4.06 / 3.11 | 0.637, 0.631 (−0.9 %), 0.6405 (+0.5 %), 0.6425 (+0.9 %) | 0.695, 0.685, 0.695, 0.70 | 4.50, 4.53, 15.94, 15.41 |
| A2, cold clone | `main`, head; 16 each | 2.63 / 2.38 | 0.6115, 0.6155 (+0.7 %) | 0.67, 0.67 | 4.52, 15.35 |
| B, the clone read once before the call | the four; 16 each | 3.56 / 3.12 | 0.510, 0.5175, 0.5285, 0.517 (+1.4 %) | 0.565, 0.57, 0.585, 0.57 | 4.17, 4.22, 3.88, 3.86 |

"The profile step" is the part of `open_previous` after its last sub-stage, where `loadProfileSection` runs.

- **What costs it: E3, about 11 ms, only when the previous profile file is not in the file cache.**
  - The profile step goes from 4.5 ms (read whole) to 15.4 ms (mapped) in both cold sets: page-ins by fault against one large read.
  - With the clone's pages cached (B), the map is faster than the read (3.9 against 4.2 ms).
  - 11 ms is 1.7 % of the call, under what a set of 16 resolves: the call's spread within one build is 0.56 to 0.68 s in A.
- **E2 costs nothing these sets resolve.** E2 alone is −0.9 % (A) and +1.5 % (B). `load_previous` rises by 0.1 ms. `profile_encode`, where the tables are unmapped, falls from 3.25 to 3.01 ms.
- **The +2.9 %** of the validator's two sets is 0.02 s at the clock's 0.01 s resolution on the process's `real`. My process medians give 0.0 % and +0.7 %, so I do not reproduce it. Its direction matches R3's 11 ms.
- **The changelog's "0.70 / 0.71" is the builder's set and agrees with mine.** It does not need the correction ruling 24 holds in reserve. R6 removes the cost if wanted.
- Every timing set measures the cold case, because every run is on a new clone. On a phone, the first update after the app was in the background is probably the same case. Not measured on a phone.

## Identity (sha256 of every file of the index folder after every step; `main` against the head)

**My corpus.** `SCRATCH/mkmixed.py`: 492 files, 4,180,440 bytes, of invented words. It has:
- Markdown with deep headings, plain text, Python, JSON and CSV, so `line-window-v1` as well as `md-section-v1` (every earlier scenario folder is `*.md` only);
- a BOM, CRLF lines, an empty file, a file of one newline, two files of the same bytes;
- Tamil and Han text, a 3 MB text, a 200 KB line with no newline, a `Note.md`.

`SCRATCH/rs.py`, results in `SCRATCH/results/rs.jsonl`. Every step runs on a clone per build and is chained, and every update is checked by its report (the generation advances, `unchanged` counts the carried files).

| scenario (none is in the builder's or the validator's lists) | steps | result |
| --- | --- | --- |
| mixed corpus: nothing; one `.py` and the BOM file changed; nothing | 3 | identical; `unchanged` 492, then `changed` 2 `unchanged` 490, then 492 |
| **the previous profile section damaged** (one byte flipped): every unchanged file then takes the rebuild-from-source path for its profile | 2 on the mixed corpus, 2 on S6-T49's one file of 10,484,736 bytes | identical (and P5 differs here, R1) |
| **base built by package 0.13.9**, updated by each build: nothing, one `.txt` changed, nothing; the same with `--filename-index` | 3 + 2 | identical |
| the chunker's settings changed between base and update: `--max-chars 300`; `--overlap-lines 4` then default | 4 | identical; both carry the old chunks (documents 3,441 throughout) |
| the analyzer changed between base and update, both ways | 4 | both builds refuse with `AnalyzerMismatch`, exit 1, nothing written: an analyzer change cannot reach an update |
| a file renamed by case only (`Note.md` to `note.md`, case-insensitive APFS) | 2 | identical; `added` 1 `removed` 1, then nothing |
| **`searchd apply --allow-file-reads`** (`file` content, a local root): every file named again unchanged; then one changed, twice | 3 | identical; `unchanged` 492, then `changed` 1 `unchanged` 491 |
| `--keep-generations 1` on each update (the prune removes the previous generation whose profile the head mapped) | 2 | identical; the folder holds one generation |
| one file of 10,484,736 bytes, nothing changed, twice | 2 | identical |

In all: **29 steps, 29 identical.** The four steps with exit 1 are the analyzer refusals, on both builds. The 18 memory runs of `mem.py` (alternating changes at 24,000; `searchd apply` at 6,000, with and without retained source) wrote files identical to `main`'s in every run.

## The plants (copies of the head; Debug `zig build test --summary all`, each in its own Zig cache)

None is among the builder's nine or the validator's seven.

| plant | edit | result |
| --- | --- | --- |
| NONE | | `17/17 steps succeeded; 786/795 tests passed (9 skipped)`, 2 min 40 s |
| P1 | the hash copy moved back before the carried check: the text is no longer the arena's last block | **not caught** (786/795). ReleaseFast: 98.7 MiB against the head's 50.3, `searchd`, 24,000, nothing changed (R2) |
| P2 | a walked file's text never released (`owned_length` 0 for `.walk`) | **not caught** (R2) |
| P3 | a refused profile map taken as no previous profile, not read | **not caught** (R4) |
| P4 | the tables on the call's arena unless a test names an allocator | **not caught** (R2) |
| P5 | the text freed and still kept as `read` | **not caught**. ReleaseFast: a wrong `profile-2.hybprf` when the previous profile is damaged (R1) |

The diffs are `SCRATCH/plants/*.diff`, the logs `SCRATCH/plants/*.log`. The two "failed command" lines in every log are the build runner's footer on steps that wrote to stderr (S6-T51's R6); every run returned 0.

## The test hooks (item 5)

The three `pub var`s (`test_keep_unchanged_text` 646, `test_tables_allocator` 1516, `test_after_changes` 1520) are read only behind `@import("builtin").is_test`. So they are compile-time false or null in a release build, and `tablesAllocator()` is the page allocator.

They are right for this file: ten such hooks were there before, and the tests need a seam to count. They do not change a release build: the macOS and iOS libraries are the size of `main`'s, and the validator found no symbol or string.

On thread safety: each test binary runs its tests one after another, and every test that sets a hook clears it in a `defer`. A failing `try` still runs the `defer`. Tests run in parallel threads would break all thirteen hooks alike, and none of the new ones is worse.

## The package and the words

| check | result |
| --- | --- |
| `python3 -I bindings/dart/search_simpli/tool/source_digest.py` | `66e02348…eb51`, equal to `native/SOURCE-SHA256` |
| `python3 -m unittest tests.test_native_freshness` | `OK` (3 tests) |
| the committed macOS library against my ReleaseFast build of the head | the same sha256, `b96c3668…` |
| sizes (`stat -f %z`) | iOS 2,071,944, macOS 2,094,840, Android 2,116,768 B, as `README.md` says |
| `check_no_home_paths.py`, `check_requirements.py`, `check_layers.py` | nothing; `Requirements register OK …`; `OK (… 795 tests …)` |

**The figures.** I checked every figure of the changelog entry, `docs/zig-engine-api.md`'s two tables and `docs/measured-baseline.md`'s line against the builder's rows (`SCRATCH-B/results/head.jsonl`; `SCRATCH-1/results/main.jsonl`). They agree:
- 99.9 / 227.1, 107.7 / 228.9, 140.6 / 245.8, 50.3 / 113.6, 54.8 / 115.4, 93.6 / 146.2;
- the library's 96.9 / 128.6, 160.3 / 171.4, 54.9 / 67.9, 121.4 / 127.2;
- the warm times of the 24,000 rows, 0.78 / 0.88, 0.36 / 0.35 and 0.62 / 0.63;
- the bytes written.

My own runs reproduce the 48,000 library peak (96.9 in all 32 head runs of sets A and A2) and `searchd`'s 50.3 / 113.6 at 24,000.

**What the entry says first.** It says first what a host gains and what it does not, after one paragraph on identity: "With 2,000 new files it gains little: 160.3 MiB against 171.4 …". It also says what is not changed (the whole index is still written).

The wrong words are R5's two.

## What should come next (the maintainer's aim, the phone first)

1. **Ruling 22's task (a host's slice of new files: release before the lexical build) is the right next memory step, but its gain is smaller than its list suggests.** The previous profile is now mapped, so it is no longer in an iOS footprint. What is left to release from Part 1's tags is:
   - the work tables, `work_files_tab` 14.6 and `work_order` 0.7 MiB (`initial` already goes after the counts);
   - `prev_docs_index` 2.7 and `prev_source_table` 3.3.

   That is about 21 MiB at 48,000 files, against a library peak of 160.3 MiB at 2,000 new files (123.6 less the driver's 36.7). Measure first, as ruled. Carry R1, R2 and R4's tests with it, since they need a change under `zig/` anyway.
2. **R6's read-ahead hint gains a host more for less, in time:**
   - one line, 10 % of a cold update's call at 48,000 files on a Mac;
   - it also removes E3's cost.

   It should be measured as its own task: identity, a phone, and the read path's `ss_open`, which maps the same way.
3. **The owner's D9 is still the largest lever for an app that rescans an unchanged folder.** The library now has its own figure: an empty batch writes the whole generation, 193.9 MB at 48,000 files, in 0.61 to 0.64 s of call. That is the owner's decision, not an engine task.

## What I did not check

- **Suites I did not rerun** (the builder and the validator ran them, and their logs agree):
  - the whole Python suite (999 tests) and `tests.test_library_memory`;
  - `dart analyze` and `dart test`;
  - `check_test_counts.py`, `zig build test-abi`, `tool/check_native.sh`;
  - a fresh build of the iOS framework or the Android library.
- **GitHub's checks** on `78a792c9`. This review sends nothing to an outside service. The merger reads them.
- **Not driven:**
  - a file that shrinks between `statFile` and its read (V1's race);
  - a damaged record inside a checksum-valid `HYBSRC02` section;
  - the 96,000-file base; the library in Debug; Linux or Android; any phone, locked or not;
  - a base built by 0.13.10 or 0.13.11 (I built 0.13.9's `searchd`; 0.13.12 is `main`, the base of every other scenario).
- **The extra cost of the rebuild-from-source path when the previous profile is missing.** Each released file is rebuilt and hashed again, which `main` avoided by using the read text. It is correct by my "profile damaged" runs, but I did not time it. It happens once, since the next generation has the profile again.
- **R6:** one set of ten runs, the bytes not compared, the read path not touched.
- **The tests proposed in R1, R2 and R4** were not built. That each would catch its plant is by reading.
