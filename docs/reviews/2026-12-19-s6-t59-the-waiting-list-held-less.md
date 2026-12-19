**MAY MERGE WITH FOLLOW-UPS.**

# Review of S6-T59: a handle and an update hold less for each waiting entry, and an update reads `MANIFEST` once (19 Dec 2026)

The code is right. I traced every string `parseMeta` returns, every caller and every way out, and found nothing that still points into the released tree. An update's one read of `MANIFEST` is made under the lease on every path, and every error it returns is the error `main` returned. I ran the package against `main` (0.13.17) myself:

- **No byte and no answer differs.** I ran a sequence of 14 mixed updates of my own design on two bases of 80,000 waiting entries. At every step the reports, the errors, the sha256 of every file and the answers were the same. The final folders are `cmp`-equal.
- **A Debug build with eight reader threads** gives the same hashes as `main`.
- **The memory figures the package claims reproduce to 0.1 to 0.3 MiB.** The handle at rest falls 106.5 to 32.5 MiB. An update with a handle held falls 314.1 to 150.1 MiB.
- **Where the first host actually lives, the peak falls too.** The app opens a search while a write runs with a handle held. That peak falls 410.3 to 233.3 MiB (48-byte paths) and 619.2 to 350.5 MiB (240-byte paths).

The rise of one open's own peak is real: +4.3 MiB at 48-byte paths and +19.0 MiB at 240. It is the one cost, and I accept it for this package (point 3 below).

What needs doing is in the tests and the words:

- **R1 (medium).** No test guards the saving the package exists for. In my plant the parse's scratch arena takes the caller's allocator in place of the page allocator. With it the whole Zig suite passes (836/845), and a handle at rest holds 139.8 MiB: more than `main`'s 106.5, against the package's 32.5.
- **R2 (low).** Nine places in the changelog and `docs/measured-baseline.md` are corrected below (C1 to C9). They include one false claim: the 200-update round's reopens are "equal within the spread", but they are 2 % longer, outside both spreads. They also include the load range, and the open's time, which rises 1 to 2 % and is said nowhere.

**Before the merge.** Apply corrections C1 to C9. They touch only `CHANGELOG.md` and `docs/measured-baseline.md`, both outside the stamp, so `d51d3c47…` and the three natives do not move. Merge with a merge commit (R6).

**Follow-ups.** R1's test, then the order in "Follow-ups" below.

## What was reviewed and run

Branch `verify/S6-T59-r1` at the task head `95df6dca`, against `main` at `77aff639` (0.13.17).

**Read whole:**

- `docs/tasks/S6-T59.md`, `docs/tasks/S6-T58.md` and the S6-T58 review;
- the product diff of `apply.zig`, `manifest.zig`, `generation_alloc.zig`, `lifecycle.zig`, `publication.zig`, `snapshot_open.zig` and `core.zig`;
- `meta_release_test.zig`, `apply_manifest_once_test.zig`, and the additions to `kept_generation_test.zig`, `update_release_test.zig` and `tests/test_folders.py`;
- the changelog entry, the README change and the `docs/measured-baseline.md` cell.

**Read for the claims:**

- `applyParsed` from the lease to the publish (`apply.zig` 869 to 1480);
- `openPrevious`, `keepsGeneration`, `readWhole` and `readWholeOfSize`;
- `snapshot_open.readManifest`, `openFrom` and `openScopedFrom` (the three callers of `parseMeta`);
- `generation_alloc.currentGeneration`, `highestGenerationOnDisk`, `highestAbove` and `nextFreeGeneration` on `main` and at the head;
- `publication.publishDecoded`;
- `docs/generation-lifecycle.md` on numbering under the lease;
- `.github/workflows/checks.yml` and `scripts/check_test_counts.py`.

The machine is a Mac (macOS arm64, Zig 0.16.0). **No phone was measured, and no Android, Linux or Windows.** I built in tree copies cut with `git archive`, each with its own cache folders in the reviewer's scratch, through the gate, one at a time.

### Builds and checks

| what | result |
| --- | --- |
| `zig build test --summary all` at `95df6dca` | `Build Summary: 17/17 steps succeeded; 836/845 tests passed (9 skipped)` (the two `failed command:` lines the Validation's V2 explains, as on `main`) |
| `scripts/check_test_counts.py --log` of that run | `check_test_counts: OK (6 steps, 845 tests: every step ran the tests the listing has, and the static checker passes)` (GitHub's engine job runs this; the new tests are in the `core` step) |
| stamp | `native/SOURCE-SHA256` = `python3 -I bindings/dart/search_simpli/tool/source_digest.py` = `d51d3c476275a8a18358ddf5d4967ff3f589e2bd6865c38c963d10d61e09595b`; `python3 -m unittest tests.test_native_freshness`: `Ran 3 tests`, `OK` |
| `zig build lib -Doptimize=ReleaseFast` of `main` and of the head | each macOS dylib `cmp`-equal to the committed native (0.13.17's and 0.13.18's) |
| exported names (`nm -gU`, macOS) | 21, the same list on both |
| contracts, `zig/include` | not in the diff (2.12.0) |
| `zig build lib -Doptimize=Debug` | the macOS dylib is built. The iOS library fails to link (`undefined symbol: __dyld_get_image_header_containing_address`) on `main` and on the head alike, so it is not this change |
| `python3 -I scripts/check_no_home_paths.py`; `check_requirements.py`; `check_layers.py`; `git diff --check 77aff639..HEAD` | silent; OK; OK (91 files hold 845 tests); clean |
| commit trailers, `77aff639..95df6dca` | exactly one `Co-Authored-By:` on each of the 12 commits, no other trailer |
| `python3 -m unittest tests.test_folders` at the head | `OK` |

### Identity (`rid.py`, the reviewer's scratch)

One process per build, on a new `cp -c` clone of the Validation's `l160` base (80,000 waiting entries of 160-byte paths, 1,700 read files) and of its `l048` base (48-byte paths). A handle is opened before step 0 and held to the end. Fourteen steps:

0. one waiting entry becomes a read file;
1. ten waiting entries are removed, `keep_generations: 2`;
2. 300 new waiting entries whose paths and labels need JSON escapes (quote, backslash, tab, a control byte, accents, Tamil), some with two required labels;
3. an empty list with `keep_generations: 1` (kept);
4. a waiting entry declared again with another size and time, `keep_generations: 3`;
5. a read file becomes waiting;
6. a stale `expect_generation` (refused);
7. the right `expect_generation`, with a read file changed and one added, `keep_generations: 1`;
8. the same request again (kept);
9. a removal of a path that is not there and of an escaped entry, `keep_generations: 2`;
10. the root declared again with a new label (with a quote and an accent) and a required label;
11. 5,000 new waiting entries, `keep_generations: 2`;
12. an empty list with no options;
13. `filename_index: false` over an index that has it (refused).

After every step the driver records:

- the report (times removed);
- the sha256 of every file but `WRITER.LOCK`;
- a hash of nine answers through a handle opened after the step: `status`; four `list_files` pending pages; one with `principal_labels`; a content query; a file-name query; `find`.

At the end it asks the held handle again.

**Result: the two result files are byte-identical between `main` and the head on both bases.** That covers 14 reports, among them the same two refusals ("stale: generation is 23" and `FilenameSettingMismatch`), 266 file hashes per base, 14 answer hashes, and the held handle's answers, which are equal before and after. The final folders are `cmp`-equal (16 files and a `WRITER.LOCK`; generation 27 on both).

**Debug build, reader threads** (the S6-T58 review's `abirun.py`, a copy):

- Setup: a clone of the Validation's `abi6000` base (300 read files and 6,000 waiting entries with escapes in every name and label); 40 updates with `keep_generations: 2`; a handle held across each update; **eight** threads opening, asking and closing meanwhile.
- The head's Debug dylib gives `files_hash e6c3b83ef28b0aee` and `answers_hash f8fdfc8a2de440f9`, with `held_handle_changed 0`. Opens and calls 456 and 12,312; failed opens, null results and bad JSON 0, 0 and 0.
- `main` (ReleaseFast, the same driver) gives the same two hashes and zeros (542 and 14,634).

### Measurements

Setup:

- `main` and the head, ReleaseFast, through the library, warm.
- Builds interleaved, the order reversed in odd rounds; **8 rounds after one discarded** (6 for the last table).
- A new `cp -c` clone for every run, every file read whole just before it.
- The Validation's `op.py` and `ud.py`, copied.
- Footprint is the system's physical footprint for the process, in MiB.
- Results are in the reviewer's scratch (`res/`).
- **The one-minute load:** opens 2.0 to 2.1; updates 1.8 to 2.0; the concurrent cells 2.6 to 3.0 (footprints only are used from those).

| cell (80,000 waiting entries, 1,700 read files) | `main` median [range] | head median [range] | Validation (`main` / package) | Report |
| --- | --- | --- | --- | --- |
| 48-byte paths: handle at rest after `ss_open` | 106.5 [106.4-106.5] | **32.5** [32.5-32.6] | 106.5 / 32.5 | 106.4 / 32.8 |
| 48-byte: one open's own peak | 106.5 [106.4-106.5] | **110.8** [110.7-110.8] | 106.5 / 110.8 | 106.4 / 110.8 |
| 48-byte: second open, first held, peak | 202.3 [202.2-202.4] | 132.8 [132.7-132.8] | 202.3 / 132.7 | 202.3 / 133.0 |
| 48-byte: `ss_open` ms | 52.7 [52.2-52.9] | 53.5 [53.0-55.6] (+1.5 %) | 51.8 / 52.7 | 52.3 / 53.2 |
| 240-byte paths: handle at rest | 135.8 [135.7-135.8] | **61.9** [61.8-61.9] | 135.8 / 61.9 | — |
| 240-byte: one open's own peak | 135.8 [135.7-135.8] | **154.8** [154.7-154.8] | 135.8 / 154.7 | — |
| 240-byte: second open, first held, peak | 260.9 [260.9-261.0] | 206.0 [206.0-206.1] | 260.9 / 206.0 | — |
| 240-byte: `ss_open` ms | 115.5 [115.0-115.9] | 116.0 [115.2-117.2] (+0.4 %) | 115.3 / 115.7 | — |
| 48-byte: update (a), a handle held: peak | 314.1 [314.1-314.4] | **150.1** [149.9-150.2] | 314.4 / 150.1 | 319.3 / 154.6 |
| 48-byte: update (a), a handle held: ms | 149.6 [145.4-153.6] | 120.7 [118.4-125.9] | — | — |
| 240-byte: update (a), a handle held: peak | 493.9 [493.9-494.2] | **293.6** [293.5-293.9] | 495.2 / 294.8 (point 5c) | — |
| 48-byte: update (a), no handle: peak; ms | 218.4 [218.4-218.7]; 161.6 [157.9-164.4] | 128.1 [128.0-128.4]; 132.1 [130.9-134.6] | 218.6 / 128.2; 153.4 / 124.5 | 223.4 / 132.3; 158.6 / 129.8 |
| 48-byte: update (f), empty list: peak; ms | 170.4 [170.2-170.5]; 81.0 [80.6-83.6] | 110.9 [110.8-111.1]; 63.5 [63.3-64.3] | 170.2 / 110.8; 84.2 / 66.1 | 174.5 / 115.2; 83.6 / 66.1 |

My figures agree with the Validation's to 0.1 to 1.3 MiB and with the Report's to 2 to 4 % (the Report's driver holds 17.4 MiB of its own, mine and the Validation's about 10.6). The bars of ruling 6 hold in my runs:

| bar | allowed | measured |
| --- | --- | --- |
| handle at rest | at most 45 | 32.5 |
| update (a)'s peak | at most 140 | 128.1 |
| update (a)'s time | at most 140 ms | 132.1 |
| update (f)'s time | at most 70 ms | 63.5; no run above 64.3 |
| the open's time | at most +3 % | +1.5 % and +0.4 % |

**A host pattern nobody had measured:** a host that holds a handle, starts an update (a) on one thread and opens a second handle on another at the same moment. It is a search screen opened while a write runs (`cc.py`; 6 rounds after one discarded):

| base | lifetime peak, `main` | lifetime peak, head | footprint at the end, both handles held |
| --- | --- | --- | --- |
| 48-byte paths | 410.3 [410.1-410.4] | **233.3** [233.2-233.5] (-43 %) | 205.0 to 57.1 |
| 240-byte paths | 619.2 [619.2-619.5] | **350.5** [345.3-350.7] (-43 %) | 263.4 to 115.9 |

## Findings

### R1, medium: no test guards the handle-at-rest saving (plant, measured)

The package exists to stop a handle from keeping the parse tree. Every test of the release sets `manifest.test_scratch_allocator`, so every test exercises the hook's path, and none exercises the path a host runs. My plant `callerscratch` makes the scratch arena take the caller's allocator whenever the hook is unset. The tree then lies in the handle's arena again, and the child arena's `deinit` cannot give it back to a parent arena. Three runs on a clone of `l048`:

| measured with the plant's ReleaseFast library | result |
| --- | --- |
| the whole Zig suite | `17/17 steps succeeded; 836/845 tests passed (9 skipped)` |
| handle at rest, 3 runs | 139.8, 139.9 and 139.8 MiB (`main` 106.5, the package 32.5) |
| second open, first held | 269.1 MiB (`main` 202.3) |

The suite cannot tell this build from the package, though it is worse than 0.13.17.

- **Do (follow-up, test only, outside the stamp):** add a test to `meta_release_test.zig`, the first commit of the next change to `parseMeta`, which ruling 21's no-tree parse is.
  - With the hook unset, parse a `meta` of 20,000 waiting entries into an `ArenaAllocator` over `Counting`.
  - Assert that `Counting.live_bytes` after the parse is at most twice the result's own bytes: 20,000 × `@sizeOf(PendingEntry)` plus the strings' bytes, plus 64 KiB.
  - It fails on this plant, because the tree is about 1.1 KB per entry.
  - The next task's bar ("one open's own peak not above 0.13.17's") will need the same guard.

### R2, low: the words (C1 to C9 below)

- **The reopens.** The changelog says the reopens of the 200-update round are "10.47 to 10.69 s (equal within the spread)". The Report's ranges are 10.41 to 10.62 and 10.64 to 10.91: they do not overlap. That is the open's own time, +1 to 2 %, which the changelog says nowhere. A host author should read that an open takes slightly longer, beside the open's peak.
- **The load.** The changelog's "1.8 to 2.6" is the 200-update round's load. The open and update cells it quotes ran at 1.6 to 2.4 (the Report's first set), so the range is 1.6 to 2.6. `docs/measured-baseline.md` still says 1.9 to 2.6.
- **"an empty folder".** No empty folder was measured for memory or time; the Validation's empty folder is an identity cell.
- **"on an index of read files it is the same".** It reads as "the rise is the same"; the measurement says the open's peak is unchanged (0.0 %).
- **"refuse a file-name section grown by megabytes by its size before it is read".** That holds for the keep check only. A grown word section is then read whole by the write, as in 0.13.15 (R3).
- **The baseline's open rise.** The baseline gives no length rule, though the open's rise follows the strings' bytes (+14.0 % at 240-byte paths).

### R3, note: the word section's size comparison is guarded by no test and saves nothing measurable (plant)

My plant `lexnosize` reads the word section whole in `keepsGeneration`, as before the change: `836/845`, **not caught**. That is close to an equivalent mutant. A grown word section makes the check refuse the keep either way, and the write that follows reads it whole (`carryLexical`, the builder's own note), so the peak is the same. The comparison is still right to keep, since it matches the reader. Nothing to do.

### R4, note: a full rebuild over an existing folder keeps the old `MANIFEST`'s bytes for the whole call (by reading)

On `main`, `currentGeneration` freed its buffer at once, and the call's arena reused it. Now the bytes stay in `KnownManifest` to the end of the call, also when `options.fresh` (`ss_index_folder` without `update`, `searchd index` without `--update`) never uses them past the file-name setting check.

- On a walked folder's index `MANIFEST` is 791 bytes (the Validation's `r80k`), so nothing.
- Only a rebuild into a host's folder that holds waiting entries would carry 9 to 25 MB more for the rebuild.
- Not measured.
- **Do:** nothing, unless a host rebuilds in place. The mend is one line (free the bytes after the setting check when `options.fresh`), with the next change to `applyParsed`.

### R5, note: the number is no longer chosen from a `MANIFEST` read after the build (by reading)

`main` read `MANIFEST` a third time in `nextFreeGeneration`, after the build. A `MANIFEST` changed during the build by something that ignores `WRITER.LOCK` (a sync tool, a hand) was seen there and is not now. Three things keep this safe:

- the directory scan (`highestAbove`) still sees every section file and `INDEX-STATE.json` ahead;
- `docs/generation-lifecycle.md` and decision 0003 already place a writer that ignores the lock outside the guarantee that `MANIFEST` only goes up;
- nothing in the same call writes `MANIFEST` between the read and the publish (I read every write in `applyParsed`).

`main`'s later read was not a safety check: its own doc comment says every caller holds the lease since S6-T20. No document needs a change.

### R6, note: the branch's diff against `main` shows three files going back; the merge keeps `main`'s

`git diff 77aff639..95df6dca` shows `PROJECT-STATE.md`, `docs/journey/03-next.md` and `docs/tasks/S6-T58.md` losing S6-T58's merge record. The task was filed from `9df82d1b`, before that record (the merge base). The branch did not touch those files after it, and `git merge-tree --write-tree 77aff639 95df6dca` is clean, keeping `main`'s three files. **Merge with a merge commit; do not take the branch's copies of these files.**

### What I checked and found right (commits 1 to 3)

**Commit 2 (`parseMeta`).** Every field of `Meta` that holds a string is a `dupe` into the caller's allocator:

- `chunkers[].id`;
- `roots[].root_id`, `label`, `kind` and `origin` (the default `"folder"` is a literal);
- `roots[].required_labels` (`parseLabels`);
- `pending`, `unchunked` and `skipped` entries' `root_id`, `path`, `required_labels` and `reason` (only on skipped entries; copied inside its `if`);
- `readable`.

The slices themselves are allocated in the caller's allocator. `std.json.Value` copies every string into the tree (the S6-T58 review's R1), so nothing could have lain in `meta` either.

The callers:

- `openFrom` keeps `.roots` only;
- `openScopedFrom` gives the whole `Meta` to the handle (`allocators.arena`, the handle's own arena);
- `applyParsed` keeps `previous_meta` in the call's arena.

The `Manifest` an update keeps (`previous_manifest`, `previous_filename`) points into `KnownManifest.bytes`, which live in the call's arena to the end of the call, as `openPrevious`'s buffer did on `main`.

On an error, the copies made so far stay in the caller's arena. Every caller is an arena that the failed open or update releases, as the tree was on `main`, so there is no double free and no growth of a live handle. The copies cost a handle nothing the tree did not hold: the tree contained the same bytes.

The scratch is an `ArenaAllocator` over the page allocator, released by `defer` on every return. The hook is a comptime `builtin.is_test` branch, so a release build carries one unused global and no code path.

The one cost is the open's peak (point 3). With a shared scratch (my plant `sharedscratch`), the thread test fails, as it should.

**Commit 3 (one read).** The read is right after `acquireWriterReporting` (`orelse return error.WriterBusy` before it) and is the code `currentGeneration` ran, so the first read's errors are `main`'s first read's errors. The test the rework added (V11) holds the lease and sees no read.

The decoded value feeds:

- `expect_generation`;
- both branches of the file-name setting;
- `openPrevious`, which reads by itself only when `MANIFEST` was missing, as `main` did, and still falls into the `recovered` branch;
- `nextFreeGenerationAbove`, which is `nextFreeGeneration` without its read, and `resetCause()` moved with it (plant `noreset` shows three tests guard that).

The kept path decides from the same `current`. The prune takes `publishDecoded`'s return, the manifest the publish decoded from the bytes it then wrote, instead of decoding them again. `main`'s `catch return .{ .failed = 1 }` there could not fire after a successful publish, so no outcome changes.

`buildDetached` (`dir == null`) reads nothing. `ss_import_json` does not pass through `applyParsed`.

**Commit 1 (`readWholeOfSize`).** At the edges:

- an absent file is `FileNotFound` from `statFile`, so not kept and published, as before;
- a smaller or larger file is `SizeNotRecorded` before any allocation, so not kept;
- a recorded size of zero with a zero-length file reads nothing and lets `sectionsKept` decide.

A damaged section of the right size is still read and refused by `sectionsKept`'s checksum, so it is repaired as 0.13.17 repairs it. The Validation's plant 11 (inverted) fails nine tests; its plant 12 (relaxed) is an equivalent mutant.

## Plants of my own

None of these repeats the builder's nine or the Validation's fourteen. Each was cut from my tree copy of `95df6dca` into its own folder and Zig cache. Each ran the whole Zig suite, `zig build test --summary all`, through the gate.

| # | plant | summary line | the test that fails |
| --- | --- | --- | --- |
| P1 | `callerscratch`: `parseMeta`'s scratch arena over the caller's allocator whenever the test hook is unset | `17/17 steps succeeded; 836/845 tests passed (9 skipped)` | **NOT CAUGHT** (R1). Its ReleaseFast library holds 139.8 MiB at rest on `l048` |
| P2 | `lexnosize`: the word section read whole before its size is compared (`readWhole` in `keepsGeneration`) | `17/17 steps succeeded; 836/845 tests passed (9 skipped)` | **NOT CAUGHT** (R3; near-equivalent: the write reads it whole after) |
| P3 | `sharedscratch`: one module-level scratch arena shared by every parse and reset after each, the hook's path kept | `15/17 steps succeeded (1 failed); 835/845 tests passed (9 skipped, 1 crashed)` | `meta_release_test` "S6-T59 R1 (iv): parses from several threads at once are all right" (SEGV), alone |
| P4 | `noreset`: `resetCause()` dropped from `nextFreeGenerationAbove` | `14/17 steps succeeded (2 failed); 833/845 tests passed (9 skipped, 3 failed)` | older tests only: `abi_index_folder_test` "ss_index_folder lists every max trace and resets the list between calls"; `generation_alloc` "NoFreeGeneration lists all tied canonical traces in fixed order" and "NoFreeGeneration lists a tied section subset above a lower manifest" |
| P5 | `fnomit`: an omitted file-name setting taken as on whenever `MANIFEST` was read (`manifest_read != null`) | `13/17 steps succeeded (3 failed); 808/845 tests passed (9 skipped, 28 failed)` | 28 older tests (among them `abi` "keep_generations prunes through ss_index_folder and ss_import_json…", `compat_292cb568_test` "S4-T1: …", `filename_field_test` "opt-in folder index publishes filename channel…"); none of the new ones (their index has the file-name index on) |
| P6 | Python: `folders.py`'s `apply_changes` opens `/` through `os.open` on every call | `test_folders`: `FAILED (failures=1)`, `test_a_kept_generation_has_no_file_name_section_to_be_damaged` | caught by the head's probe; **the same plant passes `main`'s probe** (`OK`), which is what R8 of S6-T57's review asked for |

## Point 3: the ruling put to me (rulings 15 and 16)

**My ruling: merge as it is.** Apply the word corrections at the merge and make R1's test the first commit of the next change to `parseMeta`. The no-tree parse is rightly the next engine task, not part of this package.

**The measure.** "The highest point of a process's life, for each way a host uses the library" is the right measure for a phone, which ends a process for its footprint at any instant. The first host holds a handle, updates in small batches and reopens. Every pattern of it falls:

| host pattern | `main` | head | source |
| --- | --- | --- | --- |
| update with a handle held, 48-byte paths | 314.1 | 150.1 | mine |
| update with a handle held, 240-byte paths | 493.9 | 293.6 | mine |
| a new handle opened before the old is closed | -40 to -52 % | | Validation 5c |
| two to eight handles | -21 to -66 % | | Validation 5b |
| a search opened while a write runs, a handle held, 48-byte paths | 410.3 | 233.3 | mine, measured here for the first time |
| a search opened while a write runs, a handle held, 240-byte paths | 619.2 | 350.5 | mine |

By the Mac's figures at 80,000 entries the app's rest should fall by about 74 MiB and its write's peak by about 160. A phone was not measured.

**The one pattern that rises.** A process that opens one handle and never updates rises by +4.3 MiB (48-byte paths) to +19.0 MiB (240-byte paths), for one open (53 to 116 ms on a Mac), then holds 74 MiB less. That is a reader process: on a phone, an app extension (a share sheet, a widget, a search importer), which runs under a far lower memory limit than the app.

- If the app has or plans one that opens this index, the open's peak is its highest point and the package is worse there (for example 112.8 to 120.3 MiB at 90-byte paths, the Validation).
- **The orchestrator should confirm with the app's owner that no process but the app opens the index.** If one does, the no-tree parse becomes the next task before anything else.

**The other patterns asked about:**

- **A process already near its limit at its first open:** that is the reader pattern above, for the length of the open.
- **An open while an update's buffers are held:** measured, falls 43 %.
- **A new handle before the old is closed:** falls (Validation 5c).
- **Read files with long paths and labels and no waiting entries:** a read file's path is not in `meta` (only `pending`, `unchunked` and `skipped` are), so nothing changes. The Validation's 80,000-read-file base: 0.0 %.
- **A large `meta` that is not waiting entries:**
  - the `skipped` (over the cap) and `unchunked` (blank) lists go through the same `parseFileList`, so a host with many too-large files sees the same per-byte rise, its `reason` adding a few bytes an entry;
  - the writer's recovery state and unknown keys are skipped without a tree, as before.

**Can the rise be removed in this package?** Not by a change small enough to review now.

- The tree is one arena that `std.json.Value` fills, with every string a copy. No order of copying frees part of an arena.
- Routing the tree's one-byte-aligned allocations, its strings, into the caller's allocator would rely on the standard library's internals. It would also put every object key (80,000 × the five key names) into the handle.
- A typed parse of the three lists is the no-tree parse itself. It accepts and refuses other texts than `std.json.Value` does (a size written `1.0`, a duplicate key, a `null` label), so it needs its own identity campaign on odd metas.

## Point 4: ruling 15's restated bar

**Sound as a description, and met.** The bar is: one open's own peak not above `main`'s by more than 0.08 MiB for each byte of strings per entry at 80,000 entries, plus 1 MiB.

| base | strings per entry | allowed | measured rise |
| --- | --- | --- | --- |
| 48-byte paths (root id 8) | 56 bytes | 5.5 MiB | 4.3 |
| 240-byte paths | 248 bytes | 20.8 MiB | 19.0 |
| 20,000 entries (the Report), scaled | | 2.1 | 1.1 |
| 160,000 entries (the Report), scaled | | 10.0 | 8.7 |

It is fitted to the measurement it judges (slope 0.076 measured, 0.08 allowed; intercept 0.7, 1 allowed), so it can fail now only by noise. Its worth is as a guard against the next change making the rise worse. The real target is ruling 21's: not above 0.13.17's at any length.

## Corrections (exact text; outside the stamp)

**C1**, `bindings/dart/search_simpli/CHANGELOG.md`, 0.13.18, "What this is":
- old: `the 1-minute load 1.8 to 2.6; medians)`
- new: `the 1-minute load 1.6 to 2.6; medians)`

**C2**, same entry, "What a host gains":
- old: `**a second open with the first held** peaks 26 to 36 % lower.`
- new: `**a second open with the first held** peaks 26 to 36 % lower (21 % at 240-byte paths).`

**C3**, same paragraph:
- old: `the reopens 10.47 to 10.69 s (equal within the spread).`
- new: `the reopens 10.47 to 10.69 s (2 % longer, outside both spreads: an open takes about 1 to 2 % longer, below).`

**C4**, same paragraph:
- old: `Where there are no waiting entries (a base of read files, an empty folder) nothing changes`
- new: `Where there are no waiting entries (bases of 1,700 and of 80,000 read files) nothing changes`

**C5**, "What does not fall, said plainly":
- old: `+4.0 % with escaped names); on an index of read files it is the same.`
- new: `+4.0 % with escaped names); on an index of read files with no waiting entry it does not rise (0.0 %). **An open also takes about 1 to 2 % longer** (52.3 to 53.2 ms at 80,000 entries of 48-byte paths; +0.4 to +2.4 % on the bases measured): the time of the copies.`

**C6**, "What changed":
- old: `and refuse a file-name section grown by megabytes by its size before it is read (S6-T57's review R1).`
- new: `and refuse a file-name section grown by megabytes by its size before the keep check reads it (S6-T57's review R1; a grown word section is still read whole by the write that follows, as in 0.13.15, so only a grown catalog costs less).`

**C7**, `docs/measured-baseline.md`, the S6-T59 cell:
- old: `the 1-minute load 1.9 to 2.6; medians;`
- new: `the 1-minute load 1.6 to 2.6; medians;`

**C8**, same cell:
- old: `160,000 entries: 408.0 to 248.7 MiB.`
- new: `160,000 entries: that update's peak 408.0 to 248.7 MiB.`

**C9**, same cell:
- old: `+9.8 % on long names (121.7 to 133.6 MiB); a second open with the first held 26 to 36 % lower.`
- new: `+9.8 % on long names (121.7 to 133.6 MiB), and by the Validation +14.0 % at 240-byte paths (135.8 to 154.7 MiB): about 0.08 MiB for each byte of strings per entry at 80,000 entries; an open about 1 to 2 % longer; a second open with the first held 26 to 36 % lower (21 % at 240-byte paths).`

The README's three sizes equal the committed natives' (`stat -f %z`: 2,072,016, 2,111,336 and 2,130,360 B). Every other figure of the entry and the cell has its cell in the Report or the Validation and equals it. No requirement or capability text is made false by this change (CAP-28's FR-58 sentence holds; `docs/generation-lifecycle.md` on numbering under the lease holds, R5).

## The tests (point 6)

- **`meta_release_test`** asserts what its names say: the scratch empty after a parse and after each refused allocation and `InvalidMeta`, every string equal under a poisoning free, and eight threads.
  - Its weakness is R1: every test sets the hook, so the host's path (the page allocator) is not exercised for where the tree lies.
  - Plant P3 shows the thread test does its job.
- **`apply_manifest_once_test`** counts one read and one decode before the build and two decodes in all when the prune runs. It covers the error paths of the four former reads, and, since the rework, a refused lease with no read.
  - Its counters are global atomics, sound because the test runner runs tests one at a time.
  - Older tests, not these, guard the numbering (P4) and the omitted setting (P5). That is acceptable: they are there.
- **`kept_generation_test`**'s new test catches the catalog read (the builder's plant) but not the word section's (P2, near-equivalent).
- **`tests/test_folders.py`**: P6 shows the wider probe has teeth.
- **Release builds.** The hooks (`test_scratch_allocator`, `test_decodes`, `test_manifest_reads`, the `readWhole` count) are each behind a comptime `builtin.is_test`, so a release build runs none of them.
- **GitHub.** GitHub's engine job runs `check_test_counts.py --run` (the new files are in its listing) and the Python suite.
- I did not read GitHub's own run of this branch (no outside service). The orchestrator reads its jobs before the merge, as for every engine merge.

## Follow-ups, ordered by the owner's aim

The first host is a phone with about 1,700 read files and 60,000 to 80,000 waiting entries; its app holds 476 to 560 MiB at rest and peaks near 814 MiB in a write.

1. **R1's test**, test only, as the first commit of the next change to `parseMeta`. Nothing to measure.
2. **Ask the app's owner whether any process but the app opens the index** (point 3). If one does, item 4 comes first.
3. **Measure, in one scratch task, where an update's highest point is reached** at 80,000 entries (S6-T58 rulings 27 and 31: the update's write-side buffers), together with item 4's parse.
   - The app's highest point is a write. At the head an update still rises 115 MiB above a 13 MiB process (128.1 at 48-byte paths; 150.1 with a handle held).
   - Which buffers make it is not known, so the saving is not known until measured.
4. **A parse of `MANIFEST`'s lists that builds no tree** (ruling 21; measured first).
   - It removes the open's rise (+4 to +19 MiB for one open) and the tree from every open: about 78 MiB transient at 80,000 entries of 48-byte paths (110.8 − 32.5).
   - It removes the same tree from every update's parse of the previous `meta`, and the parse's time (about 24 ms of an open at 80,000, by S6-T58).
   - Whether the update's peak falls depends on where it is reached (item 3).
   - It needs an identity campaign on odd metas (point 3).
   - Build it, or the write-side change, first, whichever item 3 says lowers the write's peak more. Absent such a figure, this one is certain.
5. **The open's two decodes of `MANIFEST`** (S6-T58's V3). It saves one checksum pass and one copy of `MANIFEST` held beside the read buffer during the open: 9.3 MB at 48-byte paths, 24.6 MB at 240 (the files' sizes), transient. Small; measure the open's peak and time first.
6. **R4** (free the old `MANIFEST`'s bytes on a full rebuild), only if a host rebuilds into its folder.

## What I did not do

- No phone, Android, Linux or Windows; no cold file cache.
- No C ABI suite (`zig build test-abi`), no whole Python suite and no Dart suite at the head. The rework and the Validation ran them, and nothing they build changed after `1b80e354` but a Zig test file.
- The Android and iOS natives not rebuilt (the Validation rebuilt all three byte-equal; I rebuilt and compared the macOS one).
- No old-package index folders (the Report and the Validation covered 0.13.10 to 0.13.17).
- No timing from the concurrent cells (load 2.6 to 3.0; footprints only).
- R4 not measured.
- GitHub's checks of this branch not read.

Left in the reviewer's scratch:

- the tree copies `main`, `head`, `pl-callerscratch`, `pl-lexnosize`, `pl-sharedscratch`, `pl-noreset`, `pl-fnomit`, `pl-pyopen-head` and `pl-pyopen-main`;
- their Zig caches (`zcache/`), libraries (`pfx/`), drivers (`drv/`) and results (`res/`);
- clones under `runs/` (the cleaner's).

I deleted nothing.
