# Review of S6-T58: a small update on an index that is mostly waiting entries (19 Dec 2026)

**MAY MERGE AS A RECORD WITH FOLLOW-UPS.**

Reviewer: Opus 5.5, on `verify/S6-T58-r1` from `376e077c`. I read the code before the Report, the Validation and the rulings. Nothing under `zig/`, `bindings/` or `contracts/` changed; the only tracked change is this file. `SCRATCH` below is this review's own scratch folder; every patched build was a tree copy cut with `git archive` from `376e077c`, built through the gate with its own cache.

## Summary

**What was measured.** On a Mac, the task timed and weighed an update on an index of 1,700 read files plus W waiting entries. A waiting entry is a file known by name, size and time whose text has not been read yet. A second agent checked the figures on bases of its own. Two figures held, both within 3 % in every cell I compared: at 80,000 waiting entries an update takes about 155 ms, and an open handle holds about 113 MiB. Most of that memory turned out to be a leftover: the parse tree of the waiting list in `MANIFEST`. It is built when the list is read and then never used again, but it is kept for as long as the handle is open, and until the end of an update.

**What holds.**

- Freeing that tree is safe and keeps every published byte and answer the same. I checked this by reading the code, by running the full test suite on the patch (825 of 834 pass and 9 are skipped, the same as `main`), and with three tests of my own:
  - a lifetime test: names that need escaping in every field, and the freed memory overwritten;
  - a run of 40 updates while six threads open, query and close handles;
  - a measurement of the open's peak.
- Reading `MANIFEST` once per update instead of four times is also safe. Under the writer's lock nothing else in the library can change `MANIFEST`, and no read is compared with another. It saves 25 ms and 21 MiB of an update at 80,000.
- **Neither scratch patch can be built as written.** Each keeps a piece of state shared by the whole process. The library allows two folders to be opened at once from two threads, and that shared state would then be a data race.

**What should be built first, and why.** One package, after S6-T57's owed follow-ups, in two commits:

1. The parse tree freed (memory first, as ruling 12 ranks it).
2. `MANIFEST` read once, together with the prune's extra decode (V4).

Both keep every byte. The package lowers a held handle from 106.3 to 32.7 MiB in my process at 80,000, and an update's peak from 223 to 132 MiB in the validation's figures. It does **not** lower the peak of a single open: 106.3 MiB on `main`, 110.7 with the patch (R3). The package's acceptance must read that figure too, because a phone ends a process on its peak, not on what it holds at rest.

**What is the maintainer's.**

- Whether the publish may skip re-checking the bytes the library has just written (V7). Today it re-checks them, and both the publication protocol and a comment in the writer rely on that check.
- The two format steps already put to him: a faster checksum for `MANIFEST`, and the waiting list kept in one place instead of two.
- Whether a waiting entry's name should be found by the file-name search. The capability record says no today (R7).

## Findings

### R1 (medium; run and read): the validator's V1 patch is right in effect but cannot be built as written

**Evidence, read.** `SCRATCH/drv/mkpatch-c2.py` (copied from the validator's `drv` after reading; my patched sources equal its `trees/c2`):

- `var own_meta: []const u8 = &.{};` is a module-level variable, set by `own_meta = meta;` at the start of every parse and read by `own()` for every string. `zig/include/search_simpli.h` ("Threads") says "`ss_open()`/`ss_import_json()` may be called concurrently with unrelated directories". Two concurrent parses therefore race on that variable, which is illegal behaviour in Zig.
  - If one thread's freed `meta` range is handed back by the system to another thread's scratch arena while `own_meta` still names it, `own()` returns a scratch string without copying it, and the string dangles after `scratch.deinit()`.
  - My stress test did not hit that interleaving: 9,120 parses on 8 threads, 0 wrong.
- `parseMetaReader` with `std.c.getenv("SS_V_SKIP")` and `SkipValue` (part 2b) sit on the open's path. They are a measuring ceiling whose answers are wrong on purpose.
- The aliasing branch of `own()` (`if (... p >= lo and p + s.len <= lo + own_meta.len) return s;`) never fires. Zig 0.16's `std.json.Value.jsonParse` asks the scanner for `.alloc_always` on every string and key (`lib/std/json/dynamic.zig`, lines 88, 105 and 163). Every string of a `Value` tree is therefore a copy inside the tree's allocator, and none lies inside `meta`.
  - Measured: 0 of the strings of 20,000 entries lie inside `meta`, on `main` and on the patch (`SCRATCH/drv/r_meta_test.zig`).

**Evidence, run.**

- `zig build test` on the patch: 17/17 steps, 825 of 834 passed, 9 skipped, as on pristine `main`.
- My lifetime test, on a `meta` written by `writeMetaPending` with `"`, `\`, a tab, a `\u0001`, accented and Tamil letters in every string field (root id, label, kind, origin, required labels, path, reason, chunker id): all 20,000 entries' strings equal their expected values after the freed tree's ranges were mapped again and filled with `0xAA`. That holds on both `main` and the patch.
- The arena that holds the result after the parse at 80,000 entries (Debug): 105,049,660 bytes on `main`, 24,002,874 bytes with the patch.

**Do.** Build V1 as this, and nothing more:

- `parseMeta` keeps its signature. The tree is built in a scratch arena over `page_allocator`. Every string of the result (chunker id, root fields and labels, each entry's root id, path, labels and reason, `readable`) is copied with `allocator.dupe` into the caller's allocator, with no range test. The scratch is released by `defer`, so every error return releases it too.
- No module-level variable, no environment read, no second reader function.
- The doc comment changes from "strings borrow from the parse arena" to "owned by `allocator` (an arena: on error, what was copied is left to it); the parse tree is released before the return".
- A test-build hook names the scratch's backing allocator, as `apply.test_tables_allocator` does. The test uses `update_release_test.zig`'s `Counting` (it counts what is live, fills freed memory with `0xAA`, and fails the allocation numbered `fail_at`) and asserts three things:
  1. after a successful parse the scratch has 0 live allocations;
  2. every string of the result, on a `meta` with escapes in every field, equals its expected value: a string left in the freed tree reads `0xAA` and fails;
  3. for each `fail_at` from 0 to the last allocation, the parse returns `OutOfMemory` and the scratch has 0 live allocations; the same for an `InvalidMeta` placed at the 3rd entry of the list.
- One test runs parses from several threads at once, to pin the absence of shared state.

### R2 (medium; read and run): V1's text in the task file states the wrong mechanism, and a builder who follows it would free every string

V1 says `parseMeta` "copies out `PendingEntry` values whose strings point into `meta`". On `main` they point into the tree: R1's evidence, measured 0 of 20,000 inside `meta`. If they pointed into `meta`, freeing the tree alone would be safe. Because they point into the tree, freeing it without copying leaves every path, root id and label dangling. The patch is safe only because `own()` copies every string. A test on one ASCII base would show this only by chance.

**Do.** In the next rulings, record the correction. Old text (V1): "then copies out `PendingEntry` values whose strings point into `meta`." New text: "then copies out `PendingEntry` values whose strings point into the tree (Zig 0.16's `std.json.Value` copies every string), so the tree can be freed only after every string is copied."

### R3 (medium; run): V1 lowers what a handle holds, not the peak of one open

**Evidence.** `SCRATCH/drv/opeak.py`, W = 80,000, a clone of the validator's base `v-w80000`, ReleaseFast builds of pristine `main` and of the V1 patch. Each row is the median of 5 new processes, in MiB, read from `proc_pid_rusage` (`ri_phys_footprint` and `ri_lifetime_max_phys_footprint`, the ledger the validation read). Each process held 10.5 MiB before its first call.

| cell | `main` | V1 patch |
|---|---|---|
| `ss_open` time, ms | 55.6 [55.3-77.0] | 56.6 [56.5-57.4] |
| footprint after `ss_open` | 106.3 | **32.7** |
| lifetime peak after `ss_open` | 106.3 | **110.7** [110.6-110.8] |
| a second `ss_open` with the first held: footprint / peak | 202.2 / 202.2 | 54.9 / **132.9** |
| after both are closed | 10.5 | 10.5 |

The handle's net cost falls from 95.8 to 22.2 MiB, which agrees with the validation's 95.9 and 22.2. The open's own peak rises by 4.4 MiB, because the strings are copied while the tree is still alive. A host that opens the new generation while it still holds the old handle has its peak fall by 69 MiB. The figures return to 10.5 MiB after `ss_close` because both arenas sit on `page_allocator`, which unmaps on free (`abi.zig`: `handle_allocator` and `write_allocator`). The freed tree therefore leaves the footprint; it does not only become reusable.

**Do.** The package's acceptance reads the open's lifetime peak in a new process at every W, besides the handle at rest, and says in its Report that a single open's peak does not fall. What lowers that peak, and the 24 ms of the parse, is a parse of the three file lists that builds no tree (candidate 2's reader half). Measure it after this package; do not build it in this package.

### R4 (medium; read and run): reading `MANIFEST` once is safe, but the patch's global must become a parameter

**Why each of the four reads exists** (all after `lifecycle.acquireWriterReporting` at `apply.zig:879`):

1. `generation_alloc.currentGeneration` (`apply.zig:882`) gives the number that `expect_generation` is checked against, and whether the folder is fresh.
2. The file-name setting (`apply.zig:894`, or `897` to `898` when `filename_index` is sent) keeps the folder's setting or refuses a mismatch (S4-T2 R6).
3. `openPrevious` (`apply.zig:1783`) gives the previous generation's file names, checksums and `meta`.
4. `nextFreeGeneration` gives `MANIFEST`'s generation as one of the traces the next number must exceed (S2-T14). The scan of `INDEX-STATE.json` and of the canonical section names stays.

**What the reads guard against.** In the library only the publish writes `MANIFEST` (`publication.zig:231`; `generation_alloc.writeManifestGeneration` is a test helper). Every folder writer takes `WRITER.LOCK` first (`docs/generation-lifecycle.md`, line 29). A crashed writer has released its lock and can write nothing more; its leftovers are swept before the first read (`sweepTemporaries`, which reads `MANIFEST` only when a leftover exists). So no library process can change `MANIFEST` between the four reads.

Against anything else (a person, a restore, a file system where the advisory lock does not hold), the later reads are not a guard either: no result of one read is compared with another's. The one comparison, `keepsGeneration`'s `prev.generation != current or mf.generation != current` (`apply.zig:1547`), makes a kept update write instead. With one read it is always consistent, and the update then merges against the generation its own `expect_generation` check saw. Today a replacement between read 1 and read 3 would check one generation and merge another.

All four reads may therefore be folded into one, with no promise weakened. The promise is "One writer: the lease is held from the generation check through the publication" (`apply.zig:875`) and the header's "one succeeds, the other observes SS_ERR_IO". The sweep's read and `requireAboveFloor`'s read (taken only with a caller's own `generation`) stay as they are.

**The patch.** `SCRATCH/drv/mkpatch-c1.py` (the validator's) adds `pub var known_current: ?u64 = null;` in `generation_alloc.zig`, set before `nextFreeGeneration` and cleared by `defer`. That is the same kind of shared state as R1. Two updates on two folders in one process race on it. One of them can take the other's generation as `MANIFEST`'s; that is harmless while the current generation's files carry canonical names (the scan finds them), and wrong when they do not.

**Run.** `zig build test` on the patch: 825 of 834 passed, 9 skipped. The same with V1 and it together. With V1 and it together in a Debug build, R6's 40 updates gave the same files and answers as `main`.

**Do.** Read and decode `MANIFEST` once, right after the lease, through `snapshot_open.readManifest` (the read through one handle of S6-T17). Pass the bytes and the decoded value as parameters to the file-name check, to `openPrevious` and to a `nextFreeGenerationAbove(current)` (or an equivalent parameter), never through a module variable. A missing `MANIFEST` keeps today's path (`openPrevious` reads, `FileNotFound`, `recovered`).

Tests:

- a test-build counter of `MANIFEST` reads and of `manifest.decode` calls in one update, asserting 1 read before the build;
- today's results for a missing `MANIFEST` (fresh, and `missing_manifest` with a state left), for an unreadable one, a damaged one (`ChecksumMismatch`), a stale `expect_generation`, and every `nextFreeGeneration` test (orphans, `INDEX-STATE.json` ahead, `NoFreeGeneration`).

### R5 (low; read): ruling 22's three are (a), (b) and (c)

- **V4, the prune's decode (`lifecycle.zig:366`): (a), safe, and it belongs in the same package.** It decodes the same `manifest_encoded` that `publishWithScratchRecorded` decoded and validated at `publication.zig:148` in the same call. Those bytes are constant memory. The prune needs only the generation and three file names, and its `catch return .{ .failed = 1 }` cannot be reached after a successful publish. No record promises this decode; `docs/generation-lifecycle.md`, lines 70 to 74, describes only what the prune deletes. **Do:** the publish returns the `Manifest` it decoded (or the prune takes it), and the decode counter of R4 counts no decode after the publish's.
- **V3, the open's two decodes (`snapshot_open.zig:186` and `200`): (b), safe, as its own task.** The second decode reads a `@memcpy` of bytes the first one has just checked. It exists so that the slices point into the open's block, because the read buffer is freed before the open returns. `docs/publication-recovery.md` ("Reader", steps 1 and 2) says "Read `MANIFEST` once" and "Validate its checksum", so one check keeps the promise. It is the reader's path (the S4-T9 block, mapped sections, every old index read in place), with its own tests (`nfr13_arena_test.zig` replays this open). Do it as its own small task after the package: decode once, then move the decoded slices into the block by offset, with a test that the moved `Manifest` equals a decode of the copy field by field. Do not add a public decode without the checksum.
- **V7, the publish's decode of the bytes it was just given (`publication.zig:148` to `157`): (c), the maintainer's.** It is the last check before `MANIFEST` becomes visible. `docs/publication-recovery.md` step 1 says "Encode and validate the section and manifest bytes", and `publication.publish`'s doc comment says "make them visible only by an atomic replacement of MANIFEST after all bytes and metadata validate". The writer leans on it: `apply.zig:4778` to `4780` says "`manifest.createV2` without re-reading the sections: ... `publication.publishWithSource` validates every one against the bytes before anything is linked". The same publish also takes a caller's own bytes (an import, `init-demo`). The decode cannot go anyway, because the publish needs the file names in it; only its FNV pass (8.1 ms) and its profile scan (8.3 ms) could. Taking the binding from the writer instead would check the profile bytes against what the writer meant, not against what `MANIFEST` says. Candidate 3 (a faster checksum kind, already the maintainer's) cheapens this check, and every other pass of R4 and V3, without removing any of them.

### R6 (low; run): the identity checks so far used names that need no escaping

The validation's bases (`common.py`) use names made of ASCII syllables, so its `cmp`-equal files and hash-equal answers never sent a `"`, a `\` or a control byte through `meta`.

**Run.** `SCRATCH/drv/abirun.py` builds a base with pristine `main` (Debug): 300 read files and 6,000 waiting entries whose paths, labels and root label all need escapes, 2,252 of each kind in `MANIFEST`. It then runs 40 updates (`keep_generations: 2`; a waiting entry becomes a read file, one is removed, ten are added, an empty list, in turn), each with a handle opened before it, held and asked the same questions after it. Meanwhile six threads open, ask (status, four `list_files` pages, content, file-name, `find`, with `principal_labels`) and close.

| library (Debug) | reader opens / calls | failed opens, null results, bad JSON | held handle changed by an update | files at the end (16, `WRITER.LOCK` aside) | answers at the end |
|---|---|---|---|---|---|
| pristine `main` | 360 / 9,720 | 0, 0, 0 | 0 of 40 | hash `e6c3b83ef28b0aee` | hash `f8fdfc8a2de440f9` |
| V1 and candidate 1 together | 348 / 9,396 | 0, 0, 0 | 0 of 40 | **equal, file by file** | **equal** |

**Do.** The package's acceptance includes such a base (R8 below).

### R7 (low; read): ruling 13's question is answered by CAP-16

`docs/requirements/cap-16-directory-filename-search.md`, FR-16 and "Retrieval policy: `filename-field-v1`": "One filename record per root-relative POSIX path that has at least one indexed body chunk." A waiting entry has no body chunk, so on `main` the file-name search leaves it out by specification, not by a gap. CAP-19 §11 (open decisions), item 6, adds "`list_files` is a listing, not filename search". Finding a waiting name by the file-name search would be a change of CAP-16. The file-name sections would then grow with W; they do not today (90,136 bytes at every W in the Report). That would be a new capability, the maintainer's.

**Do.** Old text (ruling 13): "Whether a waiting entry's name should be found by the file-name search is a question of what the library promises, and the maintainer's." New text: "CAP-16's FR-16 keeps a file-name record only for a path with at least one indexed body chunk, so a waiting entry is left out as specified. Finding it would change CAP-16 (and make the file-name sections grow with the waiting list): a new capability, the maintainer's."

### R8 (low; read): ruling 23 says the doubled list no longer costs held memory; it does

After V1, an update still holds the waiting list several times when its peak comes, at the end of the build:

- the written `meta`, as the `std.Io.Writer.Allocating` buffer in the arena (its earlier sizes are not given back);
- `withProfileMeta`'s whole copy (`apply.zig:4757`);
- the `MANIFEST` buffer (`apply.zig:4823`);
- the state section twice: the payload, then `encodeForm`'s copy of it behind its header (`incremental_state.encodeSectionRefs` calls `state_section.encodeBinaryV3`).

The validation's stage figures put +22.5 MB on `meta`, +26.0 on `state_encode` and +8.9 on `manifest_bind` at 80,000.

**Do.** Old text (ruling 23): "With V1 mended, what the doubled waiting list still costs is disk and write time, not held memory; the figure after the build goes to him with the question." New text: "With V1 mended, the doubled waiting list still costs disk, write time and the update's write-side buffers (the written `meta`, its profile copy, `MANIFEST`, the state's two buffers); the figure after the build goes to him with the question."

### R9 (low; read): numbers in the task file that disagree

- "A factor of 190" (Report, the 200-update round, and its candidate 8) against "a factor of 263" (Validation, point 5), for the same comparison. 190 is the sum of the calls alone against one update (29.95 s / 159.5 ms = 188). The Report's sentence sets it beside "41 s", which includes the reopens (40.6 s / 159.5 ms = 255). Ruling 14 quotes "41 s".
- The update's peak at W = 80,000 is 223.2 MiB in the preamble of rulings 19 to 23 (Point 6 (ii)), and 223.1 in ruling 19 and ruling 20 (Point 7): one cell, two figures.
- "88.1 MB of each is the parse tree" sits beside figures in MiB (88.1 MB = 84.0 MiB). Subtracting it from 113.3 MiB does not give the patch's 39.6, because the strings are copied (about 10 MiB, R3).
- The handle's cost is "93 MiB" in the Report (against an open at W = 0) and "95.9 MiB" in the Validation (against a process with no handle): the same thing, measured from two different starting points.

**Do.** One line in the next rulings: "190 compares the calls alone (30 s) with one update; with the reopens (41 s) the factor is 255 to 263", and the cell of each memory figure, in MiB.

### R10 (information; read and run): the rest of the memory, and the floor

After V1 and candidate 1, by the validation's stage figures and my reading:

- **The update's peak is at the end of the build.** The file table (+44.1 MB) is given back at `profile_encode` (`work.releaseTables()`, −30.1), before the peak. What is held at the peak is mostly R8's write-side buffers (written `meta` and its copies, state ×2, `MANIFEST`), the decoded old state (+10.7), `build_documents` (+18.0) and the old `MANIFEST`.
- **The next largest avoidable part is R8's duplicate buffers,** about 20 to 30 MB at 80,000 by reading: the meta writer sized ahead from the previous meta's length; the profile key written inside `writeMetaJson` instead of by a copy; the state payload encoded behind room left for its header. Every published byte stays the same, and none of it is a format question. Once they are gone, the file table's full `File` record for every waiting entry (about 540 bytes a record by the validation) becomes the binding part. A compact record for an entry the batch does not touch is a design change, not a format change.
- **The only format questions are candidates 3 and 4.** Candidate 4 (the list in one place) would remove about 116 bytes an entry from each `MANIFEST` read and written, and from each generation on disk.
- **The floor of a waiting entry with today's format.**
  - In a handle: the `MANIFEST` bytes the open block keeps (116 bytes an entry, the Report's accounting), plus one `PendingEntry` (88 bytes, by its fields) and its copied path. That is about 270 bytes, against the 250 measured after V1 ((22.2 − 2.9) MiB / 80,000, R3 and the validation's W = 0 handle). A handle after V1 is at its floor for an eager list.
  - In an update: the old `MANIFEST` (116), the new `meta` and `MANIFEST` written once (116), the new state (124), and one compact record each in the table and the list (about 250). That is about 600 bytes an entry, roughly 46 MiB at 80,000, against about 1.4 KiB after V1 and candidate 1 ((132.2 − 17.4 − 5.5) MiB / 80,000). Computed by reading, not measured.

## Answers to the questions put

1. **V1:** see R1, R2 and R3. Safe in effect (`zig build test` 825 of 834 passed, 9 skipped; my lifetime test; 40 updates on six threads, files and answers equal). Unsafe as written: a global and an environment read. It must copy every string, use no shared state, and be tested with `Counting`.
2. **Candidate 1:** see R4. All four reads may be folded into one, with no promise weakened; the global must become a parameter. The sweep's read and `requireAboveFloor`'s stay.
3. **Ruling 22:** V4 (a), V3 (b), V7 (c); see R5.
4. **The order:** see "The package" below.
5. **What the figures do not show:** see "What differs on a phone" below.
6. **The rest of the memory:** see R10.
7. **Rulings 11 to 23:** see the table below.
8. **Hygiene:** see R2, R7, R8 and R9. `python3 -I scripts/check_no_home_paths.py` is silent on this tree. The task file holds no home path, machine name or person's name; "this Mac" names no machine.

## The package (ruling 20)

**One package, three commits, in this order.** Each commit is complete and acceptable alone, so that the second can be dropped without holding the first.

1. S6-T57 ruling 18's follow-ups, as owed: the catalog's size compared before its read (R1 there), the changelog's two clauses (R5 and R6), the Python probe (R8).
2. V1, as R1's "Do".
3. Candidate 1 with V4, as R4's and R5's "Do".

**Why one package and not two.** Both changes publish the same bytes and are checked by the same tools. Every package costs the phone a pin, a build and an install with the owner's trust step. The Mac can separate their effects: the validation measured V1 alone, candidate 1 alone and both, and the acceptance repeats that. Memory comes first (ruling 12), so V1 is the first product commit.

**Acceptance** (ReleaseFast, medians of at least 8 interleaved rounds after one discarded run, one-minute load under 6, the spread named; `main` = pristine 0.13.17 built the same way):

- **Bases.** The validation's W = 0, 20,000, 80,000 and 160,000, its 80,000 with long names, its 80,000 read files with no waiting entry, and a base whose names need escapes (as R6's).
- **Memory, for V1 alone and for the package.**
  - The handle at rest after `ss_open`.
  - The lifetime peak of one `ss_open` in a new process.
  - The peak of a second open with the first held.
  - The peak of updates (a), (b), (e), (f), with no handle and with a handle held.
  - Bars: at 80,000 the handle at rest is at most 45 MiB (`main` 113 in the validation's process). The update's peak (a) is at most 160 MiB with V1 alone and at most 140 with the package (`main` 223). The open's own peak is not above `main`'s by more than 5 % in any cell (R3 measured +4.1 %), and the Report says it does not fall.
- **Time.** Updates (a), (b), (e), (f); the open; the 200-update round with `keep_generations: 2`. Nothing above `main`'s spread, except that the open may be up to 3 % slower (copies). Candidate 1 at 80,000: (a) at most 140 ms and (f) at most 70 (the validation's 132.1 and 64.8).
- **Identity.**
  - Every file of the folder (`WRITER.LOCK` aside) `cmp`-equal to `main`'s after updates (a) to (f) on every base, with no retention and with `keep_generations: 2`.
  - The same after R6's 40-update sequence on the escaped base.
  - Answers hash-equal (status, `list_files` pending pages with and without `principal_labels`, content, file-name, `find`) through a handle held across the update, one opened after it, and on real index folders written by 0.13.10 to 0.13.17 read in place.
- **Tests.** R1's lifetime, failure and thread tests; R4's read and decode counter and its error paths; V4's "no decode after the publish's".
- **Must not get worse.** The 80,000-read-files base (open, update (a) and (f), their peaks) and the W = 0 base (update (a) about 14 ms, open about 1.4 ms).

**Risk to an index a phone holds:** none found by reading. No byte format changes, and the parse's acceptance is the same code: the same `Value` parse and the same checks, only where the results live changes. So a `meta` written by an older package parses as before. The compatibility tests (`compat_*_test.zig`) passed on both patches together. Candidate 1 reads the same bytes once instead of four times, under the same lease.

## What differs on a phone (question 5)

- **The allocator does not change.** Both arenas sit on `page_allocator` on every platform (`abi.zig`), and a freed arena is unmapped. My figures go back to the process's own 10.5 MiB after `ss_close`. "The footprint falls by the size of the tree" therefore carries over in kind for what a handle holds and for an update's peak. It does not hold for one open's peak (R3).
- **What differs in kind.**
  - A phone ends a process on its peak footprint, so the peaks of R3 and of the update are the figures that matter, not the handle at rest.
  - Under memory pressure a phone compresses idle memory, so on `main` the dead tree may cost a phone less at rest than it costs this Mac right after the open. The saving at rest may be smaller there, while the saving at the peak (the tree being built and copied) is not. I did not check this on any phone.
  - Syncs: Android's `fsync` is a full barrier, so the publish's 10 syncs weigh more there. That is a time question, not a memory one.
- **One measurement that would settle it.** The host's own per-update log line, the same download-round shape and the same index (60,000 to 80,000 waiting entries), before and after the package: the median footprint between updates, and the highest footprint during each update. If the line logs the current footprint only, it cannot show a peak; it must log the process's lifetime maximum since the last line. On this Mac at 80,000 the package predicts about −74 MiB at rest (the handle) and about −91 MiB at an update's peak with no handle held. A phone's figures need not match this Mac's, but the direction and the order of magnitude should.

## Rulings 11 to 23

| ruling | my view |
|---|---|
| 11 (the Why overstated the cost) | Agree. 583 × 0.565 s = 329 s, 3.2 % of 168 minutes. |
| 12 (memory first) | Agree, with one addition: rank by peaks (R3). The phone's 814 MiB was a peak during an update, and V5's handle-held update (319 MiB at 80,000) is the shape a host that writes with a handle open has. |
| 13 (waiting names not found by file-name search) | Agree that nothing follows here, but CAP-16 answers it (R7): no gap, a specified exclusion; changing it is a new capability. |
| 14 (batching is the host's practice) | Agree; the sentence should carry R9's factor. |
| 15 (candidates 3 and 4 are format steps) | Agree. Add for the maintainer that candidate 3 cheapens every remaining check (V3, V7, the encode) without removing any. |
| 16, 17, 18 | Agree; done. |
| 19 (V1 is the finding) | Agree on the finding. Correct the mechanism (R2), state that the peak of one open does not fall (R3), and state that the patch's shape cannot ship (R1). |
| 20 (one package, V1 and candidate 1) | Agree, as three commits with V4 added (see "The package"). |
| 21 (candidate 5 dropped; lazy reader and splice wait) | Agree. The lazy or tree-free reader is the next measurement (R3). |
| 22 (to the reviewer) | V4 (a), V3 (b), V7 (c), as R5. |
| 23 (3 and 4 stay the maintainer's) | Agree, with the sentence corrected (R8). |

## What I ran

| what | where | final lines |
|---|---|---|
| `zig build test`, pristine | `SCRATCH/trees/base` | `Build Summary: 17/17 steps succeeded; 825/834 tests passed (9 skipped)` (165 s) |
| `zig build test`, V1 patch | `SCRATCH/trees/c2` | `Build Summary: 17/17 steps succeeded; 825/834 tests passed (9 skipped)` (164 s) |
| `zig build test`, candidate 1 patch | `SCRATCH/trees/c1` | `Build Summary: 17/17 steps succeeded; 825/834 tests passed (9 skipped)` (162 s) |
| `zig build test`, both | `SCRATCH/trees/c12` | `Build Summary: 17/17 steps succeeded; 825/834 tests passed (9 skipped)` (163 s) |
| lifetime test (`--test-filter R1`, Debug), pristine | `SCRATCH/trees/rt-base` | `R1 lifetime: 20000 entries checked, strings inside meta: 0, final arena capacity 30445790 bytes for meta of 2251942 bytes`; `R1 held: 80,000 entries, meta 9039442 bytes, final arena capacity 105049660 bytes`; `R1 threads: 9120 parses, 0 wrong or failed results`; `All 3 tests passed.` |
| lifetime test (`--test-filter R1`, Debug), V1 patch | `SCRATCH/trees/rt-c2` | `... strings inside meta: 0, final arena capacity 6021312 bytes ...`; `... final arena capacity 24002874 bytes`; `R1 threads: 9120 parses, 0 wrong or failed results`; `All 3 tests passed.` |
| escaped base, 40 updates, six readers (Debug) | `SCRATCH/drv/abirun.py` | pristine and both patches: `files_hash e6c3b83ef28b0aee`, `answers_hash f8fdfc8a2de440f9`, `held_handle_changed 0`, no failure (R6) |
| open peak, W = 80,000 (ReleaseFast, 5 + 5 processes) | `SCRATCH/drv/opeak.py` | R3's table |

The macOS Debug libraries were built; the same command's iOS Debug target fails to link (`undefined symbol: __dyld_get_image_header_containing_address`) on pristine `main` as on the patch, which is unrelated to this review. The ReleaseFast builds succeeded for every target.

## What I did not check

- A phone, Android, Linux.
- Compression of idle memory.
- The update's figures re-timed: I used the validation's, which it measured on these same patches.
- Candidate 1's time saving.
- V3 and V4 patched.
- A parse that builds no tree.
- R8's buffers patched.
- Real index folders written by earlier packages, opened with the patches.
- Two processes writing one folder.
- A file system on which the advisory lock does not hold.
- The thread interleaving that R1 describes was not provoked; it is shown by reading.
