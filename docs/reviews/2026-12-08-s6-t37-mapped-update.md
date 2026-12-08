# PASS WITH FINDINGS: review of S6-T37, a write maps the previous generation (8 Dec 2026)

**What was reviewed.** Branch `task/S6-T37` at `0fad544b` against `origin/main` (`9cae3c6a`), in a
worktree of the head (`verify/S6-T37-review`). Read whole: [the task file](../tasks/S6-T37.md)
(rulings 1 to 22, the stop point's attribution and proposals in outline, "After the rulings 10 to
22" in full); `git diff origin/main..HEAD -- zig`; in `zig/src/core/apply.zig` `applyParsed`,
`Previous`, `PreviousMaps`, `mapOrRead`, `readWhole`, `openPrevious`, `loadPrevious`, `putLoaded`,
`detectRenames`, `buildGeneration`, `buildFilenames`, `buildPositionalMerged`, `mergeStreamed`,
`mergeCarried` (in outline past its first part), `Built`, `Report`, `Stages`, `writeReportJson`;
`incremental_state.decodeBinaryWith` and `SourceTable.target`; `source_v2.walk` and
`segment_v5`'s retained-file paths; `lexical_segment.Stream` (`open`, `deinit`);
`snapshot_open.zig`'s `mapSection`, `mapReadOnly`, `unmap`; the hosts' use of the report
(`ops.applyChanges`, `indexer.reportOf`); `zig/src/core/write_mapping_test.zig` whole;
`mapped_sections_test.zig` and S6-T35's review in outline; `docs/generation-lifecycle.md`; the
0.13.6 changelog entry and the changed sentences of the four other documents;
`zig/include/search_simpli.h`'s duty paragraph and the Dart `open` and `applyChanges` comments.
macOS arm64, Zig 0.16.0, `SEARCH_SIMPLI_LIBRARY_PATH` unset. Plants in a detached worktree under
`S6-T37-review-scratch.noindex`, an empty `--cache-dir` and `--global-cache-dir` for every run,
`-j2`, removed afterwards with `git worktree remove --force`. The validator's measurements and
large-corpus byte comparisons are not repeated here. Written by the reviewer (Opus 5.5).

**In short.** The change is safe as built: every value that can point into the four mapped
sections is last read inside `buildGeneration`, before the release at `apply.zig:1305`, on every
path; the report a caller gets holds no such value now that `detectRenames` copies its strings.
The tests catch the one dangling use the builder found and a release moved into the build, in
Debug and ReleaseFast, but **not** a dangling string planted in the report's path lists (plant C):
nothing in the suite would see the next one of those. Two sentences of the documents are not what
was measured or what the code does (R1, R2: before the merge).

## 1. Use after release

Defers in `applyParsed`, declared in this order: `stages.print` (801), the lease (806),
`previous_maps.release` (845), the stream's `deinit` (846). On any exit they run in reverse: the
stream (its `deinit` frees only its two page-allocator lists, never the section bytes:
`lexical_segment.zig:1347`), then the unmap, then the lease, then the stage print. No `errdefer`
in `applyParsed`. The explicit releases are at 853 (a lost file: the write goes on without a
previous generation) and 1305 (after `buildGeneration`, before the publish at 1309). `release` is
idempotent (each range set empty after its `unmap`).

What points into the mapped bytes (proved where it mattered by reading the decoders; one probe):
the state section's strings (`root_id`, `label`, `kind`, `origin`, chunker ids, labels, a
`HYBSTA02` record's `path` and `moved_from`); the documents section's ids and, in text-once
generations, the source section's chunk texts; the source table's records and line maps; the
lexical `Stream`'s dictionary, coded lists, sections 4 and 5, and the `view`'s positions. **Not**
mapped: a retained file's path (record v5 file tables are prefix-coded, so `segment_v5` assembles
each path into the arena, and a `HYBSTA03` record's path is that copy), the manifest and everything
parsed from it (`previous_meta`, `work.roots`, `work.skipped`, `previous_filename`, the engine's
`analyzer_id`), the hex hashes (allocated by the state decoder), the profile and file-name sections
(read).

| value | last read | before the release on every path? | a test would see it today |
| --- | --- | --- | --- |
| `work.files` / `work.initial` (keys `record` are allocated; `root_id`, `rel`, `hash`, `chunker`, `labels`, `recorded_moved_from` may be mapped) | `buildGeneration`'s loops, `meta`, `encodeSectionRefs` (4009) | yes: nothing after 1305 reads `work` | yes: plant B (release moved to just before the meta and state encode) crashes 85 tests |
| `previous_engine.documents` (ids, texts, paths) and the carried `documents.items` | `segment_v5.encodeAlloc`, `source_v2.encodeMarked`, `buildFilenames` (`samePaths`, `group`) | yes | yes (plant B) |
| `previous_source` (records, maps, `carried_v2`) | `source_v2.encodeMarked`, `stateRefs` | yes | yes (plant B) |
| `previous_stream` and the lexical view | `mergeStreamed` / `mergeCarried`, `encodeV3AllocMarked` | yes; its `deinit` after the release reads no section byte | yes (plant B) |
| `previous_state` | `loadPrevious` | yes | yes |
| `Built` (manifest, documents, lexical, source, catalog, file-name lexical, state, profile, `state_file`) | the publish (1309), `savePointer` (1315) | all are new buffers of the call's allocator (checked for each encoder and `buildFilenames`' carried branch, which reads the file) | yes: test 1 compares every file with the read path's |
| `Built.state_roots`, `Built.state_files` | never after 1305 (only `buildDetached` returns a `Built`, and it is fresh: nothing mapped) | yes, but they still **hold** mapped strings after the release (R5) | n/a |
| (a) `Report.ambiguous_moves` | the caller, after the call | now copied (`apply.zig:3374-3376`); `to` and `pairs[].to` are request strings | yes: plant A crashes test 6 and `apply_test`'s S3-T3 rename test, Debug and ReleaseFast |
| (a) `too_large_paths`, `unreadable_paths`, `budget_exhausted_paths`, `rejected`, `conflicts` | the caller | safe: every string is the request's (`change.root_id`, `change.path`) or a literal | **no**: plant C (the previous file's `root_id` and `rel` put in `too_large_paths`) passes all 730 tests in both modes (R3) |
| (a) `analyzer_id`, `recovered`, counts | the caller | literal / static / numbers | n/a |
| (b) the publish and prune | `lifecycle.publishLeasedKeepingWithProfile` | reads `Built` and the directory; nothing mapped | yes (test 5's hook) |
| (c) error messages | `failure(...)` is `allocPrint` (a copy), and every one is before 1305; after 1305 only error values return | yes | n/a |
| (d) stages | `Stages.print`, deferred, runs last | names are literals or comptime concatenations | n/a |
| (e) the hosts | `ops.applyChanges` (`writeReportJson`), `indexer.reportOf`, the CLI | read only the report | as (a) |

With `main` every one of these was valid for the whole call; here all are still valid where read.
The one new hazard is structural: a future edit that puts a previous-generation string into the
report is not seen by any test (R3).

## 2. The mapping itself

- **Fallbacks** (`mapOrRead`, 1404-1417): open, stat, a size that does not fit `usize`, size 0,
  a refused `mmap`, a platform without `mmap` all break to `readWhole`, which is `main`'s read with
  `main`'s errors (a missing file still reaches the catch at 851). The refusal seam is read only
  in test builds.
- **Length:** the handle's `stat` size, not the manifest's (S6-T35 maps the manifest's length).
  Every size check `openPrevious` made on the read bytes is made on the mapped range: documents and
  lexical (1481-1482), source (1449), state (`validateState`); a shorter or longer file is refused
  as before (`apply_test`'s "truncated by 7 bytes" passes through the mapping).
- **Checksums:** unchanged functions over the mapped bytes (`segment.inspect`, `source.inspect`,
  `lexical_segment.inspect`, `validateState`), once, before anything is decoded; damaged-section
  refusals at the next write (`apply_test` 1267, 1583, 1674, 2708) run through the mapping.
- **Shared generation:** `PROT_READ`, `MAP_PRIVATE`; another process's handle mapping the same
  files is unaffected. The writer holds `WRITER.LOCK`, so no other writer runs.
- **`keep_generations` 1:** the release (1305) is before the publish and its prune (1309); test 5
  checks it with `msync` at the hook in three writes.
- **Mixed case:** a refused section is `readWhole` into the call's allocator, as on `main`; it is
  never freed individually (an arena, as `main` assumed: `applyChanges`' contract says the
  allocator should be an arena). The mapped ones are unmapped; `release` skips empty ranges.
- **Storage read error or truncation under the mapping:** stated in
  `docs/generation-lifecycle.md:89` as ruling 18 asks (the process ends where the read returned an
  error before; atomicity kept; a truncation not tested). One clause is wrong (R2). A related
  consequence not stated: the catch at 851 lists `error.InputOutput`, which turned a storage error
  into the "missing section" recovery; for a mapped section that path is now unreachable (the
  process ends instead). Covered by the general sentence; not a finding.
- **The duty's wording** is present in `generation-lifecycle.md:83`, `zig-engine-api.md:108`,
  `mcp-server.md:85`, `zig-rpc-service.md:80` and the changelog. It is **not** in
  `zig/include/search_simpli.h:43-45` (the C host's reference, where S6-T35 stated the duty) nor in
  the Dart `applyChanges` comment; ruling 22 forbids the header change and the changelog says so
  (R4).

## 3. Can the tests see a dangling read? (plants)

Full `zig build test`, each run with its own empty caches.

| plant | Debug | ReleaseFast |
| --- | --- | --- |
| NONE | 17 of 17 steps; 721 of 730 passed, 9 skipped | (the review worktree's `check_test_counts.py --run -- -Doptimize=ReleaseFast`: all pass) |
| A: `detectRenames`' copies removed | 2 crash (SIGSEGV): `write_mapping_test` "ruling 10: an ambiguous move's paths are readable after the write returned ..." and `apply_test` "S3-T3: rename detection pairs equal hashes by sorted path and reports ambiguous moves" | the same 2 (SIGSEGV) |
| B: the release moved into `buildGeneration`, after `profile_encode` and before the meta, state encode and file-name build (the latest point that still has mapped readers) | 85 crash: all six `write_mapping_test` tests, 60+ of `apply_test`, `compat_*`, `state_v3_test`, `profile_service_test`, `reload_test`, `incremental_indexing_test`, `rpc`, `mcp` | 85 crash, the same six `write_mapping_test` tests among them |
| C: in both too-large branches of the changes loop, the tombstone's `PathRef` takes the previous file's `root_id` and `rel` (equal bytes while mapped) | **none fail** | **none fail** |

Plant C was checked with a probe print: the walk branch is reached (`incremental_indexing_test`'s
`grows.md`), its `root_id` (`r-legacy`) lies inside a recorded range and its `rel` does not (a
retained path is an arena copy, above). The one test that reaches it reads only the relative path
(`indexer.reportOf` drops `root_id`), so the dangling `root_id`, which `ss_apply_changes` would
write into its JSON, is never read by a Zig test. Plant B moved earlier (before `buildGeneration`)
was not run: the late placement already fails 85 tests.

The builder's six plants of ruling 19 were not repeated.

## 4. `mergeStreamed`'s three early frees

Each of `dictionary.buffer`, `coded.buffer` and `positions_buffer` is made by `scratch`
(`std.heap.page_allocator`, 2877-2881) and freed by `scratch` (3065, 3070, 3074) right after its
`@memcpy` into `output`; each is then set empty, and the `defer`s (evaluated at scope exit) free
an empty slice, which `Allocator.free` returns from without a call. `positions_out` is
`positions_sink.written()`, a slice of `positions_buffer`, copied before that free. Nothing after
3075 reads a part: the offsets copy reads `stream.offsets` and `fresh_sections`, `sealV4` and
`validateOneByteOffsets` read `output`; no `return` after the first free, so no error path frees
twice. `mergeCarried` runs whenever the previous lexical section is older than `HYBLEX04` (the
first update of an index written before S6-T8: the `compat_*` suites) and under
`decode_previous_lexical`; the Report's "never runs" is true of the measured series only. It
returns an index that `encodeV3AllocMarked` encodes inside `buildGeneration`, so it holds no three
parts to give back; it did not need (e) and is not inconsistent with it. It reads the mapped
section only inside the build (plant B crashes the `compat_*` tests that take it).

## 5. `pub` on two functions, and the timing rule

`git diff origin/main..HEAD --stat -- zig`: `apply.zig`, `core.zig` (one `pub const` import and
one `_ =` line in the test-only `comptime` block), `snapshot_open.zig` (two `pub` keywords),
`write_mapping_test.zig`. Nothing a query runs changed. `pub` is a Zig visibility rule and does not
change linkage; the one possible effect is that `mapReadOnly` and `unmap` now have a second caller,
which can change LLVM's choice to inline them into `mapSection` and `close`. Both wrap a system
call (microseconds) where a call costs nanoseconds, so no query time can move by it. The committed
macOS libraries are the same length (2,045,592 bytes); `__text` is 1,662,184 on `main` and
1,663,380 at the head (+1,196: the write path's new code). The libraries are stripped, so the
open path's functions could not be sized from them; **the disassembly comparison was not done.**
I agree that the five-run timing rule is not owed.

## 6. Atomicity and failure

A failure after the mappings: every exit after 845 runs the `defer`; the catch at 851 releases
explicitly. A failure **between** two mappings: `mapOrRead` records each range in `maps` as soon
as it is mapped (1412), before the next call, so any error after it (a missing second file into
the catch, a size or checksum error into `else => return err`) releases the first. No allocation
of the call's allocator lies between two mappings, so test 4's sweep cannot place a failure
there; it is correct by construction, not by test. Test 4's `FailingAllocator` covers only the
call's allocator: not the page allocator (the stream's lists, the merge's scratch, the build
blocks) and not the mappings. Test 3 fails at `AnalyzerMismatch`, after all four mappings and
before the build. Test 4 ends its sweep at the first failure after the hook (`reached_publish` is
set before the publish starts), so failures inside the publish are not checked against the
listing; its comment says the sweep ends at "the failure after the publish (the state pointer's
write)" (R7). An interrupted write is unchanged from `main`: nothing is written through a mapping
(`PROT_READ`, `MAP_PRIVATE`), the files and the publish order are `main`'s, and a mapping ends
with its process.

## 7. The claims and the documents

- Changelog 0.13.6: the table's figures carry their corpora and match the Report's ruling 15
  table; the committed test's figures (155.1 three times, 239.8 twice) match. The heading says
  "peaks about 35 to 44 % lower": the Zipf series is 31.1 % lower, and the figures are rises over
  the level before, not peaks (R1).
- Ruling 21 is said plainly in the Report, the changelog ("about three times the second slice's at
  the twelfth, where it was about four times"), `incremental-indexing.md` (with the two-run ranges)
  and `zig-engine-api.md`; nothing claims the aim is met.
- `generation-lifecycle.md:89`: "the write's reads happen once, early" is not what the code does
  (R2).
- `msync` as the count of mapped regions: `msync` answers ENOMEM when any page of the range is
  unmapped, and success when a later mapping has taken the address. So it can report a released
  range as still mapped (a spurious failure), never a leaked range as released: sound for what
  ruling 17 asks, flaky in one direction. Test 1 builds a listing (allocations of the test
  allocator, which maps pages) between the write and its `anyMapped` check (write_mapping_test.zig
  139-145), the place where an address reuse would show (R6). It passed in every run here.
- The footprint over two hundred failing writes was not read. `msync` covers the mappings; a
  footprint reading would also have seen page-allocator blocks left behind on the failure path,
  which no test allocator tracks (R8).
- The fallback's byte identity over a small index only: sufficient. The fallback is `main`'s
  `readWhole`, the sixteen combinations cover every mixed case through both merges and three prune
  settings, and the large-corpus comparisons cover the mapped path, which is the new one.

## 8. Hygiene and checks (run at `0fad544b`)

`check_no_home_paths.py`: OK. `check_layers.py`: OK (85 files hold 730 tests). `check_requirements.py`: OK.
`source_digest.py` = `native/SOURCE-SHA256` = `e596bd26...febc6db`. `git grep -nP ' +$'` over
`*.md`, `*.py`, `*.zig`: nothing. `check_test_counts.py --run`: OK, 730 tests in 6 steps, all
pass (9 skipped as before); `--run -- -Doptimize=ReleaseFast`: OK, the same. Nothing under
`contracts/`, `fixtures/` or `zig/include/` changed. No instrumentation left: the three seams
(`test_refuse_write_map`, `test_write_ranges`, `test_before_publish`) are read or written only
under `@import("builtin").is_test`. Load 3.8 to 4.4, swap 29.15 GB used of 29.70 GB at the start.

## 9. Answer

**PASS WITH FINDINGS.** Before the merge: R1 and R2 (two sentences of documents). Everything else
may follow. For the consumer app's maintainer: **nothing changes** for a host that closes its
handle around every write, keeps two generations and never touches the index's files; the
extended duty ("nor while a write is running") is already met by such a host.

## Findings

**R1 (Low, before the merge). The changelog's heading overstates the result.** `bindings/dart/
search_simpli/CHANGELOG.md:3` "an update over an existing index peaks about 35 to 44 % lower": the
rises fall by 35.4, 31.1 and 44.1 % (the Report's ruling 15 table), and they are rises over the
level before the call; the child's whole peak falls less (290.6 to 205.8 MiB at the committed test,
29 %). Close: "an update's rise over its level before is about 31 to 44 % lower".

**R2 (Low, before the merge). One clause of the new storage-error paragraph is not what the code
does.** `docs/generation-lifecycle.md:89`: "the write's reads happen once, early, so the exposure
is the write's own few seconds". The mapped bytes are read from `openPrevious` until
`buildGeneration` returns (carried chunk texts from the source section, the merge's streamed pass
over the lexical section, the source records at encode, the file-name build), that is most of the
write; the Report itself says the merge reads pages again under pressure. Close: "the write reads
them from its start until the new generation is built, so the exposure is most of the write's own
time".

**R3 (Low, may follow). No test sees a dangling string in the report's path lists.** Plant C (a
previous file's mapped `root_id` put in `too_large_paths`) passes all 730 tests in Debug and
ReleaseFast. Nothing is wrong today (every such string is the request's, `apply.zig:1121`, 1163,
and the other appends), but only `ambiguous_moves` is guarded. Close: one test that, after
updates that exercise every report list (too large, unreadable, budget, rejected, conflicts,
ambiguous moves) over a mapped previous generation, walks the `Report` and asserts that no slice's
pointer lies inside `apply.test_write_ranges`: deterministic, independent of whether a freed
address is reused.

**R4 (Low, may follow). The C header and the Dart `applyChanges` comment do not state the write's
duty.** `zig/include/search_simpli.h:43-45` still says "while a handle is open"; the Dart
`applyChanges` comment states no duty. Ruling 22 forbade the header here and the changelog says
so. Close at the next task allowed to touch the header (a comment, no ABI change), with the Dart
comment.

**R5 (Low, may follow). `Built.state_roots` and `Built.state_files` hold mapped strings after the
release.** `apply.zig:3396-3397`, 4072-4073: nothing reads them after 1305 and `buildDetached`
maps nothing, so no fault; a later reader would dangle. Close: a comment on the fields, or drop
them if unused.

**R6 (Low, may follow). Test 1 may fail spuriously.** `write_mapping_test.zig:139-145` lists the
folder (test-allocator mappings) before asking `msync` about the released ranges; a reused address
reads as "still mapped". Close: ask `anyMapped()` before the listing.

**R7 (Low, may follow). Test 4's stop condition and its comment disagree.**
`write_mapping_test.zig:270-272`: the sweep stops at the first failure after the hook, which
precedes the publish, so failures inside the publish are not compared with the listing; the
comment says the sweep ends after the publish. Close: correct the comment, or stop on a published
`MANIFEST` instead.

**R8 (Low, may follow; the orchestrator's to accept). Ruling 17's footprint reading was not
made.** The builder disclosed it (Report, ruling 17). `msync` proves the mappings released; a
footprint over two hundred failing writes would also have shown page-allocator blocks left on the
failure path. Close: accept as stated, or read the footprint in a Python test over the library.

## Not checked

- The Python suite, `zig build test-abi`, `tests/test_library_memory.py` (not run; the validator
  runs them).
- The large-corpus byte comparisons, the rises and the times (the validator's).
- A disassembly comparison of the open path's functions (the shipped libraries are stripped).
- Linux, Android, iOS and Windows: everything here is macOS arm64; the mapping's footprint, a
  storage error and a truncation under a write on a phone are not measured.
- A footprint or `vmmap` reading over repeated failing writes.
- The builder's six plants of ruling 19 (not repeated); plant B before `buildGeneration` (the later
  placement already failed 85 tests).
- A failure combined with a refused mapping (a fallback read whose allocation fails).
- Whether `searchd`'s CLI JSON or the RPC and MCP replies read any report string other than those
  listed in section 1 (read for `ops.applyChanges` and `indexer.reportOf` only).

## Second look (8 Dec 2026, at `763974d4`)

**MAY MERGE WITH FOLLOW-UPS**, on the condition that GitHub's checks are green on `763974d4` (the
orchestrator reads them; not read here). The new test cannot fail on a correct build because of a
reused address; R1, R2, R3, R6 and R7 are closed; two Low findings may follow (S1, S2).

Read: rulings 23 to 29 and the Report's "### Rework 1"; R1 to R8 above and the Validation's V1 to
V6; `git diff 0fad544b..HEAD -- zig bindings docs ':!docs/tasks' ':!docs/reviews'` in full; the new
test in `zig/src/core/write_mapping_test.zig` (lines 356 to 493) with `anyMapped`, `okReport`,
`change`, `b64`, `body`; in `zig/src/core/apply.zig` `applyParsed` from 830 to 1342, `PreviousMaps`,
`mapOrRead`, `keep`, `tombstone`, `noteTouch`, `detectRenames`, `Built`; Zig 0.16.0's
`ArenaAllocator` (`alloc`, `resize`, `remap`) and `PageAllocator.map` (its address hint). Worktree
fast-forwarded from `cd5f1ee7` to `763974d4`. macOS arm64, Zig 0.16.0,
`SEARCH_SIMPLI_LIBRARY_PATH` unset; scratch runs in a detached worktree under
`S6-T37-review-scratch.noindex/second` with its own empty `--cache-dir` and `--global-cache-dir`,
removed afterwards. Written by the reviewer (Opus 5.5).

### 1. Can the new test fail when nothing is wrong?

**No: the walk is deterministic.** It compares addresses only (`insideRange`, 359 to 368: nothing is
read through them), and every string it visits was allocated before the explicit release at
`apply.zig:1305`, or is a constant of the program:

| string the walk visits | allocated | by |
| --- | --- | --- |
| `analyzer_id` | constant (`options.analyzer.label()`, 1263) | none (the program's data) |
| `recovered` | constant (`"missing_manifest"`, `"missing_section"`, 857 to 858) or null | none |
| `rejected[].reason` | constants (`"root_removed"`, `"move_source_unknown"`, `"invalid_utf8"`, `"hash_mismatch"`, ...: 1046 to 1198) | none |
| `root_id` and `path` of `too_large_paths` (`tombstone`, 1598), `unreadable_paths` (1065, 1157), `budget_exhausted_paths` (1168), `rejected` (1046 to 1198), `conflicts` (`noteTouch`, 1593) | at the parse, before `openPrevious` maps anything: the request's strings copied out of the JSON tree by `keep` (287 to 288) | the call's allocator (the test's arena) |
| `ambiguous_moves[]`: `root_id`, `sha256`, `from[]`, `pairs[].from` | in `detectRenames` (3374 to 3376), called at 1260 | the call's allocator, copies |
| `ambiguous_moves[]`: `to[]`, `pairs[].to` | the request's paths, at the parse | the call's allocator |

Between the release (1305) and the return (1341) the call allocates only the publish's own memory
(`lifecycle.publishLeasedKeepingWithProfile` with the arena, `lifecycle.zig:382` with the page
allocator, `savePointer`) and the six `toOwnedSlice` of the lists (1324 to 1330), which give back
the **outer** arrays of `PathRef`, `Rejected`, `Conflict` and `AmbiguousMove`; the walk does not
compare an outer array's address, only each `[]const u8` (378 to 386). So the arena **can** grow
after the release (a new node from `std.testing.allocator`, whose large blocks come from the page
allocator; or a node grown in place by `rawResize`, Zig's `ArenaAllocator.zig:397`, possibly into a
freed range) and a new block may sit at a released range's address on either system, but no
visited string can be in it: the arena never moves an allocation it has handed out (`remap` is
`resize` in place, 604 to 606), and while the ranges were mapped nothing else could occupy their
addresses. A string allocated before the mapping lives in an arena node that stays allocated until
the test's `deinit`, so the mapping could not have been placed over it either. A visited string
inside a recorded range is therefore either a slice of the mapping or a string in freed memory: a
defect either way. The deferred release (845) is a no-op on the success path (`release` set every
range to empty at 1305); on a failure path the test is not reached. Nothing of this depends on the
system's address reuse, so macOS and Linux behave alike for the walk.

**Shown, not only argued (scratch copy, macOS arm64, Debug, the test alone by a build filter).**
The test as committed: **200 runs of 200 passed**. A probe added after the update and before the
walk: for each of the four released ranges (460, 433, 223 and 345 bytes, one 16 KiB page each)
sixteen anonymous `mmap(NULL)` of its page size, sixteen `page_allocator` blocks and sixteen
`std.testing.allocator` blocks of four times it, all kept until the walk ends. Five runs: the first
`mmap(NULL)` for each range landed **exactly on it** every time (4 of 64), the page allocator and the
testing allocator never did (0 of 64: the page allocator hints its next block below its last one,
`PageAllocator.zig:113` to 155), and `anyMapped()` then answered **true**. The walk passed in all
five runs with the four ranges re-occupied, and with the plant below it still failed by its
assertion. Address reuse cannot make this test's walk fail, and cannot hide a planted string from it.

**Recommendation for the walk: none needed.** Candidates (a), (b) and (c) answer a problem the walk
does not have. They bear on the `anyMapped()` checks instead: S1.

### 2. What the test proves otherwise

- **The walk's coverage.** `inline for` over `@typeInfo` (374 to 403): an optional is entered when
  set; a nested struct field by field; a slice of structs item by item; a tagged union through its
  active arm (`inline else`, so both of `Outcome`'s arms are compiled); integers, floats, booleans,
  enums and `void` count nothing; a pointer that is not a slice fails a `comptime` assertion (379),
  and any other kind (an array, an error union, an untagged union, which `switch (value)` refuses)
  stops the build (401). Each `[]const u8` is one string; a slice of another element type is
  entered but its own address is not compared (none exists in `Report` today; noted, no finding).
  30 strings today, by my count of the scenario: 4 + 2 + 2 (three path lists), 9 (three refusals),
  2 (a conflict), 10 (an ambiguous move of two to two), 1 (the analyzer); the bound is `>= 25` and
  each list's count is asserted (479 to 484), so the scenario cannot shrink unseen. All four ranges
  are asserted mapped (477).
- **The control** (486 to 487): a slice of the state range is seen as section 3. Sound.
- **Plants (rerun, scratch, the test alone).** `detectRenames`' copy of `root_id` removed: the test
  fails **by its assertion**, "`outcome.ok.ambiguous_moves[0].root_id` is a string of the previous
  generation: it lies inside the range of section 3 ...", as the builder reported. Two more I tried
  (the copy of `pairs[].from`, and of `sha256`, removed) **pass**, correctly: on this format the
  state decoder builds `rel` and the hash text in memory of its own, so those strings are not slices
  of the mapping (the copies are a guard for a format where they are). The builder's plant C is
  accepted as reported.

### 3. R1, R2, V2, V6, R6, R7, ruling 27, the Dart comment

- **R1, V2 closed.** The changelog heading says the update "rises about 31 to 44 % less over its level
  before the call": the Report's and the Validation's 35.4, 31.1 and 44.1 %.
- **V6 closed.** The ratios against the tables: head term-heavy 3.14, 3.11 (Report, ruling 15
  table) and 3.12, 3.11 (Validation 3): "about 3.1"; Zipf 3.71, 3.97 and 3.89, 3.84: "3.7 to 4.0";
  larger files 2.51, 2.66 and 2.62, 2.62: "2.5 to 2.7"; `main` 4.18, 3.84, 3.96, 4.01: "3.8 to 4.2";
  4.83, 4.27, 4.84, 4.84: "4.3 to 4.8"; 3.71, 3.64, 3.49, 3.50: "3.5 to 3.7". The same figures in the
  changelog, `docs/zig-engine-api.md` and `docs/incremental-indexing.md` (which said "3.6 to 3.7"
  before: now right). No "about three times", "once, early" or "35 to 44" is left in a tracked
  document outside the task and review files.
- **R2 closed.** `docs/generation-lifecycle.md:89` now says the write reads the mapped sections
  until the new generation is built and releases them before it publishes: true of `apply.zig`,
  where the ranges are mapped in `openPrevious` (850) and released at 1305, right after
  `buildGeneration` returns (1296), whose last part is the file-name build (4048). "From its start"
  is loose by the parse that precedes the mapping; not worth a finding.
- **R6 closed as asked.** `runSequence` (142 to 150) asks `anyMapped()` before the listing. The
  check still follows the publish, which allocates after the release: S1.
- **R7 closed.** The comment (276 to 278) now matches the stop condition: the hook runs just before
  the publish, a failure from there on may or may not have published, and the sweep ends at the
  first one.
- **Ruling 27 (R5).** The note on `Built.state_roots` and `state_files` sits in the test file (415
  to 420) because a comment in `apply.zig` would move the source digest: right for this patch.
  The hazard is latent, not live (nothing reads the two fields after 1305; `buildDetached`, the only
  path that hands a `Built` out, maps nothing), but the note is where a maintainer of `apply.zig`
  will not see it: S2.
- **The Dart comment** (`search_simpli_base.dart`, `applyChanges`): accurate. The write maps the
  four sections read-only (when there is a previous generation and the system allows it) and
  unmaps them before it publishes; the duty "while a write is running" and the reference to "The
  rule for a host" agree with the documents. "For as long as it runs" is slightly wide (the parse
  comes first); acceptable.

### 4. Nothing else moved

`git diff 0fad544b..HEAD --stat -- zig contracts fixtures .github bindings/dart/search_simpli/native
':!zig/src/core/write_mapping_test.zig'` prints nothing: no engine source outside the test file, no
contract, fixture, header, workflow or library. The whole range touches the changelog, the Dart
comment, three documents, the task file, this review and the test file. `source_digest.py` =
`native/SOURCE-SHA256` = `e596bd26...febc6db`. `check_no_home_paths.py` rc 0; `check_layers.py`
OK (85 files hold 731 tests); `check_requirements.py` OK; the trailing-space grep prints nothing;
`check_test_counts.py --run` (Debug): OK, 731 tests in 6 steps (core 334, operations 9, interfaces
52, tests 326 of which 9 skip as before, fastmem 6, profile 4).

### Findings

**S1 (Low, may follow). The `anyMapped()` checks made after a successful write returns rest on
an allocator's habit, not on the code.** `write_mapping_test.zig:149, 237, 266, 312, 341` and the
new test's 478 ask `msync` about the released ranges after the call returned, and the call
allocates after its release (the publish). The probe above shows that on macOS an anonymous
`mmap(NULL)` of a range's size lands exactly on the released range, first time, every time, and
`anyMapped()` then answers true; the allocations the write makes today go through the arena, the
testing allocator and the page allocator, which hints below its last block and did not land on a
range in 64 tries. So the checks hold today (200 of 200 runs; the suite green in both modes), but
anything that maps with no hint between the release and the check (a C `malloc` of a large block,
a thread's stack, an allocator change) can make one fail on a correct build; on Linux the
page allocator's hint and top-down placement were not measured. The release itself is already
proved deterministically by the hook test (297 to 317), which asks with nothing allocated between
the release and the question (`apply.zig:1305` to 1306); the checks after a failing write (228,
275) have no allocation after the deferred release either. Close, if one of these ever fails
unexplained: move the success-path questions into `test_before_publish` (no product change), or
take candidate (b) at the next task that may restamp the libraries. If this morning's Linux Debug
failure named one of these lines, this is the likely cause (not checked: I did not read it).

**S2 (Low, may follow). The note on `Built.state_roots` and `state_files` belongs at their
declaration** (`apply.zig:3396` to 3397). Move it there, or drop the two fields from `Built` if
nothing outside needs them, at the next task that changes `apply.zig` and restamps the libraries.

R4's header half (the C header's duty) and V3 remain the follow-up already named; R8 is recorded in
the Report (ruling 28) and accepted.

### Not checked

- GitHub's checks on `763974d4` and this morning's Linux Debug failure (the orchestrator's).
- Linux, Android, iOS: the address-reuse probe and the 200 runs are macOS arm64 only; the walk's
  argument does not depend on the system, S1's likelihood on Linux does and is not measured.
- The ReleaseFast suite and the whole Python suite (left to GitHub's checks, as asked).
- `dart analyze` on the changed Dart comment (the builder reports no issues).
- The builder's plant C and NONE run (accepted as reported; one `detectRenames` plant rerun).
- An older state format in which `rel` or the hash text are slices of the mapping (the test covers
  the current format only).
