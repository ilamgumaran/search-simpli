# Review of S6-T35: an open index maps its two largest files (7 Dec 2026)

**What was reviewed.** Branch `task/S6-T35` at `b9935b51` against `origin/main`. Read whole:
[the task file](../tasks/S6-T35.md) (rulings 1 to 19, the stop-point report, "After the rulings 9
to 19"), `git diff origin/main..HEAD -- zig bindings/dart/search_simpli/lib`, and beyond the diff
`zig/src/core/snapshot_open.zig` (every function), `engine.zig` (`Engine`, `openWith`),
`publication.zig` (`LoadedSnapshot`, the publish, `writeAtomicFileRecorded`), `lifecycle.zig`
(the prune, `WRITER.LOCK`), `generation_alloc.zig`, `manifest.validateSnapshotHeaders`, the four
section `inspect` functions and `decodeWith`/`decodeV3`, `fastmem.zig`, `interfaces/abi.zig`
(`ss_open`, `ss_close`, `runOperation`), `interfaces/rpc.zig` (`Generation`, `Current`,
`Served`), `interfaces/mcp.zig` (the line loop), `interfaces/main.zig` (`serveHttp`), the CLI's
opens, `core/core.zig`'s `snapshot_open` names, Zig 0.16's `std.posix.mmap`/`munmap`,
`zig/include/search_simpli.h`, [generation-lifecycle.md](../generation-lifecycle.md),
[ROLES.md](../process/ROLES.md), `CONTRIBUTING.md`, the 0.13.4 changelog entry and the rewritten
memory paragraphs. Reviewed on macOS arm64 with Zig 0.16.0, `SEARCH_SIMPLI_LIBRARY_PATH` unset,
in a worktree of the head; plants, one probe test and one library build in a detached copy of the
head with fresh Zig caches, removed afterwards. Written by the reviewer (Opus 5.5). The
validator's measurements and answer comparisons run separately and are not repeated here.

## Result: PASS WITH FINDINGS

The code does what rulings 11 to 13 ask. Every path out of the open unmaps what it mapped once
(Q1); nothing that outlives `close` holds a slice into a mapping, and the servers close an old
generation only after the request that used it has been written out (Q1). Nothing writes through
the mapping: every function the bytes reach takes `[]const u8` (Q2), though the types that carry
them are still mutable (R5). The mapping is read-only and private, never of zero bytes, never past
the file's end at open, and no decoder assumes alignment (Q3). The checksum runs over the
mapping before any decode, and every header value read before it is bounded (Q6). No writer or
recovery path changes a linked section file (Q5). No C function, contract field or format changes
(Q10). On the timing, the ruling as written lets it pass (Q9).

What is wrong is mostly in what a host is told. The documents say a host that changes a file under
a mapping makes "the process fault"; on macOS my probe of a private mapping showed neither an
in-place write nor a truncation faulting (the old bytes stayed readable), and on Linux and
Android POSIX leaves it open whether the changed bytes are read, unchecked, instead. A read error
of the storage, which `main` returned as an error from `ss_open`, is now a fault and is not
stated (R1). And two of my three plants failed no test: a checksum skipped for a mapped section
(R2) and a mapping never unmapped (R3).

**Before the merge:** R1 (the paragraph of `docs/generation-lifecycle.md` and the matching
sentences of the 0.13.4 changelog; no native rebuild) and R2 (one test in a `*_test.zig` file,
which the source digest leaves out: no native rebuild).
**May follow:** R3 to R11 (R11 changes the header, which is in the source digest, so it waits
for the next rebuild of the natives).

## What was run

| Command | Outcome |
| --- | --- |
| `python3 -I scripts/check_layers.py` | OK: 49 files in layers, 83 files hold 715 tests, the public core API 116 names in 26 namespaces |
| `python3 -I scripts/check_requirements.py` | OK, exit 0 |
| `python3 -I scripts/check_no_home_paths.py` | exit 0, no output |
| `python3 -I scripts/check_test_counts.py --run` (Debug) | OK: 6 steps, 715 tests; core 321 pass, operations 9, interfaces 52, tests 323 (314 pass, 9 skip), fastmem 6, profile 4 |
| `zig build test-abi` (in `zig/`) | `abi_test: 26/26 checks passed` |
| Three plants, each alone, `check_test_counts.py --run` with fresh caches (scratch copy) | Q8's table |
| A probe test (scratch only): a scoped open of a documents section with one text byte flipped, length kept | head: refused, `InvalidDocumentSection`; under plant 3: opens (the test fails) |
| `zig build lib -Doptimize=ReleaseFast -j1` from the head (scratch, NDK set) | compiles for `aarch64-macos`, `aarch64-linux-android`, `aarch64-ios.17.0`, `x86_64-linux-gnu`; the macOS `.dylib` and the Android `.so` are byte-identical (`cmp`) to the committed ones |
| Three Python probes of a private read-only mapping on macOS (Q5) | an in-place write of the same length and a truncation do not show through it and do not fault; the same truncation under a shared mapping ends the process with `SIGBUS` (exit 138) |

Not run (as briefed): the Python suite, the timing, the byte comparison of answers.

## Q1. Lifetime and ownership of a mapping

**Who owns it.** The engine: `Engine.mapped_sections`, two slices, empty where a section was read
(`engine.zig:55`). They are set only after `decodeLoaded` returns (`snapshot_open.zig:217-219`),
so an `Engine` either owns both mappings it was built from or has its `errdefer`s still armed.

**Every path out of the open** (`loadEngine`, `snapshot_open.zig:177-221`):

- each mapping gets its own `errdefer unmap` the line after it exists (`187-190`), so a failure of
  the second `mapSection` (it returns null, never an error), of `OpenBlock.of` (`194`), of the
  block allocation (`196`), of `manifest.decode` (`200`), of a fallback `readFile` (`208-209`) or
  of `decodeLoaded` (`217`) unmaps what was mapped, and the block's own `errdefer` (`197`) frees it;
- after `loadEngine` returns, `openScopedFrom` arms `errdefer releaseOpen(loaded.engine, …)`
  (`410`), which frees the block and unmaps both (`511-514`); `loaded.engine` already carries
  `mapped_sections`, so a failure of `parseMeta`, `Folder.build` or an allocation after it
  releases them once; the file `errdefer`s (`446`, `470-471`, `489`) are separate;
- one section mapped and the other read: each is decided alone (`192-193`, `208-209`); the read
  one's bytes live in the block, the mapped one's slice in `mapped_sections`; `releaseOpen`
  unmaps only non-empty slices (`unmap`, `246-248`), so the read section is never unmapped;
- the descriptor: `mapSection` opens the file, `stat`s it, maps it and closes it on every path by
  `defer` (`239-240`); a mapping keeps its own reference to the file (POSIX, Q5), so no
  descriptor is held for the life of the handle.

**Exactly once.** `close` (`503-507`) is the only caller of `releaseOpen` after a successful open.
`abi.closeWith` calls it once and destroys the handle (`abi.zig:174-178`); `rpc.Generation.close`
calls it once per generation (`rpc.zig:89-93`), and every path of `Current.openStable`
(`258-303`), `reload` (`352-356`) and `drop` (`359-363`) closes each generation it opened once.

**What outlives `close`.** Nothing I could find:

- every C function that answers returns a copy from the C allocator (`runOperation`,
  `abi.zig:410-424`, `dupeZ`); `ss_version` is static and `ss_last_error` thread-local;
- the title field, the position tables, the statistics, the file-name index and the decoded term
  text are allocated in the handle's arena (or the source and file-name blocks), which the owner
  releases after `close`; they may point into the mapping, and they die with it;
- the servers keep nothing of a generation across a reload: `rpc.Current` holds the `MANIFEST`
  identity, a fingerprint and its own message buffer (`rpc.zig:120-150`); `mcp.Session` holds
  flags and `unavailable`, which points into `Current` (`mcp.zig:130-142`); the server state
  `rpc.Server` holds no slice of a generation (`rpc.zig:20-36`);
- the write path does not borrow the open generation: `apply.openPrevious` reads its own copies
  (`apply.readWhole`, `apply.zig:1334-1339`).

**A request in flight while a reload closes the generation.** All three servers answer one request
at a time on one thread: `serve` over standard input and `--http` through `Served.handle`
(`rpc.zig:407-410`; `serveHttp` accepts one connection at a time, `main.zig:338-347`), `mcp`
through its loop (`mcp.zig:810-821`). The answer is written into the output writer (a copy:
`std.Io.Writer` copies into its buffer or drains it) before `reload` closes the old generation
(`rpc.zig:409`, `mcp.zig:817`); over HTTP the answer is in an allocating writer, copied, and
written after (`main.zig`, `handleHttpConnection`). Nothing of the old generation is read after
its `close`.

**`ss_close` twice, a handle used after close.** Undefined before and after. Before, the block was
freed through the library's page allocator, so a later use usually faulted; now the mappings are
unmapped too, which faults the same way. A second `ss_close` first reads the destroyed handle
(`closeWith`, `abi.zig:175`), so it is undefined before it reaches `munmap`; if it did reach it, a
second `munmap` of a range since reused by another mapping would silently remove that one. The
header already says both are undefined and "usually fault" (`search_simpli.h:288-293`); the Dart
class refuses both (`_closed`, `search_simpli_base.dart:91`, `538-541`). No change of failure mode
a host needs to be told about.

**Owners that never call `close`.** `openScoped` (one allocator) now maps too, and the CLI never
closes it: `cli.openService` (`cli.zig:1535-1540`, every scoped command) and `query`/`evidence`
for the `both` and `filename` fields (`cli.zig:1054-1057`, `1182-1185`). These are one-shot
processes, so the system releases the mappings at exit; the test suites leak one pair per such
open in their process. The core API still says of `openScoped` that "everything is allocated from
`allocator`" and of `close` that it releases "the folder's open files and the exact blocks"
(`core.zig:50-72`). R6.

## Q2. Nothing writes through the read-only mapping

By reading: no write, no in-place decode, no sort or byte swap over section memory, no
`@constCast` on it.

- The mapping enters `publication.LoadedSnapshot`, whose fields are `[]u8`
  (`publication.zig:11-16`), and `engine.MappedBytes` is `[]align(page_size_min) u8`
  (`engine.zig:37`): **the types do not forbid a write.** Every function the bytes are passed to
  takes `[]const u8`: `manifest.validateSnapshotHeaders` (`manifest.zig:649-653`),
  `segment.inspect` (`segment.zig:228`), `decodeInspected`/`decodeInspectedWith` (`293`, `372`),
  `segment_v5.parseHeader`/`decode`, `lexical_segment.inspect` and `decodeWith` (`265`, `354`),
  `decodeV3` (`1188`); what the engine keeps is const too (`hybrid.Document.text`,
  `postings.Index.positions`/`offsets`, `scope.Loads.documents_encoded`,
  `source_v2` `Bound.documents_encoded`). The one mutable use of `mapped_sections` is `unmap`.
  So a write needs a cast someone adds; R5 asks for the types to say it.
- The only `@constCast` in that path is `loadEngineMemory`'s (`snapshot_open.zig:298-299`), for
  the in-memory open, unchanged and not mapped.
- `std.mem.sort` and `std.mem.swap` in `lexical_segment.zig` (`928`, `1062`, `1401`, `1598`) work
  on copies, test arrays or the stream's own buffers, not on section bytes. No `byteSwap`,
  `bytesAsSlice` or pointer cast reads section bytes in `segment*.zig`, `lexical_segment.zig`,
  `checksum.zig`, `postings.zig` or `source_v2.zig`.
- The checksum (`checksum.compute`) only reads.

A write would be a fault (the mapping has `PROT_READ` only), not a silent change.

## Q3. The mapping call

- **Flags:** `.{ .READ = true }`, `.{ .TYPE = .PRIVATE }`, offset 0, length the manifest's
  section length (`snapshot_open.zig:243`).
- **Length zero:** never mapped (`237`); the section is then "read" into a zero-length area,
  `validateSnapshotHeaders` refuses it with a size or header error, as `main` did. A valid section
  is never empty (each has a header).
- **Past the end:** a file shorter than the manifest says is not mapped (`242`), so no mapped page
  lies past the file's end at open. The slice is the manifest's length; `validateSnapshotHeaders`
  requires it equal to the manifest's (`manifest.zig:655-656`), and each `inspect` requires the
  header's declared total to equal the slice exactly (`segment.zig:265-266`,
  `lexical_segment.zig:299-300`, `1154-1155`), so no decoder is told of bytes past the length; the
  bytes after it in the last page are never addressed by a valid decode. A file longer than the
  manifest is mapped for the manifest's length only, which is what `main`'s read did too.
- **Which size:** the `stat` is of the descriptor that is then mapped (`241-243`); the size used
  for the mapping and the checksum is the manifest's, not the `stat`'s.
- **Widths:** lengths are `usize` and the `stat` size `u64`; the four targets are 64-bit; no 32-bit
  length in the new code.
- **Alignment:** a mapping is page-aligned. In `main` the section areas of the block were placed at
  byte alignment (`OpenBlock.place(&size, u8, …)`, `snapshot_open.zig:135-136`), so no decoder could
  rely on more; none does (no pointer cast of section bytes, Q2; `fastmem`'s loads are
  `align(1)`, `fastmem.zig:31-37`, and read no byte outside the range they are given).
- **Page sizes:** `std.heap.page_size_min` is the type's alignment; the kernel returns addresses
  aligned to the real page (4 KiB or 16 KiB), which satisfies it; `munmap` is given the mapped
  length, which the system rounds up.
- **`std.posix.mmap`'s contract** (Zig 0.16 `lib/std/posix.zig:642-676`): with libc it calls
  `mmap` (`mmap64` on Android: the `.so` imports `mmap64@LIBC`); `EACCES`, `EPERM`, `EAGAIN`,
  `ENODEV`, `ENOMEM`, `EMFILE`, `ENFILE` and unknown values are errors, which `mapSection` turns
  into the fallback; **`EINVAL` and `EBADF` are `unreachable`**, undefined behaviour in the shipped
  ReleaseFast. With a length above zero, offset 0, a valid read-only descriptor and valid flags
  neither should occur on macOS, iOS, Linux or Android; but "never an error" rests on that, not on
  the code (R4).
- **The targets:** `tool/build_native.sh` builds `zig build lib -Doptimize=ReleaseFast`, which
  makes `aarch64-macos`, `aarch64-ios` (17.0), `aarch64-linux-android` and `x86_64-linux`
  (`zig/build.zig:117`, `244-254`); `map_supported` is false only for Windows, WASI and
  freestanding (`snapshot_open.zig:228-231`), so the mapping is compiled for all three shipped
  targets. I built the libraries from the head: all four compiled, and the macOS and Android
  libraries are byte-identical to the committed ones (the iOS framework is assembled from the
  static library by `xcrun` and was not reassembled).

## Q4. The fallback

- **When:** `mapSection` returns null (`236-244`) when the platform has no `mmap`, the length is
  zero, the file cannot be opened or `stat`ed, the file is shorter than the manifest says, or
  `mmap` returns an error (R4 for the two it does not return). Then the section is read into the
  block exactly as `main` did (`208-209`), with the block's area sized for it (`192-194` leave its
  length in the layout).
- **Complete:** the same `readFile` into the same area, then the same `decodeLoaded`, checks and
  decoders; `nfr13_arena_test`'s replay maps both sections, so if the real open fell back on a
  test machine its peak would differ from the replay's and three tests would fail (a guard
  against a silent fallback on macOS and Linux).
- **One mapped, one read:** possible and handled (Q1); not tested (R10).
- **Tested by:** the test option only, which refuses both sections
  (`snapshot_open.zig:545-591`), and the real condition "file shorter than the manifest"
  (`593-624`). No real refusal of `mmap` is tested (R10).
- **Can a host reach the option:** no. `test_refuse_map` is read only under
  `builtin.is_test` (`238`), so the check is not compiled into the libraries or `searchd`; it is
  not exported through the C ABI or `core.zig`, and no command-line flag or environment variable
  reads it.

## Q5. "A section file is never changed under a mapping"

**Writers.** Every section is written by `writeAtomicFileRecorded`
(`publication.zig:314-347`): a new random name created with `.exclusive = true` (`322`), written,
synced, then linked with `renamePreserve` (`342`), which refuses to replace. Only `MANIFEST`
(and `INDEX-STATE.json`) are renamed over (`340`), and neither is mapped. `WRITER.LOCK` is
created with `.truncate = false` (`lifecycle.zig:364`). The `grep` of the brief over `zig/src`
finds no other `createFile`, rename, truncate, `setEndPos` or write-mode open of a section outside
tests (`generation_alloc.zig`, `lifecycle.zig` and `source.zig:1937` write sections only inside
tests).

**Deletions and recovery.** The publish deletes the files it linked itself only while its
`MANIFEST` is not visible (`publication.zig:148-172`); nobody can have opened them, since no
`MANIFEST` names them. The prune unlinks older generations and incomplete leftovers
(`lifecycle.zig:283`). A crash leftover is never reused: the next number is above every trace
(`generation_alloc.zig`), and a caller's own number must be above them (S6-T21). So a writer or a
recovery path in another process only ever unlinks a file another process may have mapped.

**An unlinked mapped file stays readable.** POSIX `mmap`: the call "shall add an extra reference to
the file associated with the file descriptor … which is not removed by a subsequent close() on
that file descriptor", removed when no mappings remain; POSIX `unlink`: when references remain
"the removal of the file contents shall be postponed until there are no such references to the
file" (The Open Group Base Specifications, Issue 8, `mmap` and `unlink`). macOS and iOS (XNU) and
Linux and Android follow this; the branch's test shows it on macOS within one process
(`abi.zig:1325-1376`), and my probes on macOS showed it again. Two processes (the app and
`searchd` on one index on a Mac): the same rule, not tested across processes.

**What was safe on `main` and is not now** (`main` held a private copy after the open):

| Situation | `main` | head | Stated? |
| --- | --- | --- | --- |
| an outside tool truncates a section file (a copy over a live folder with `cp`, an editor) | went on | Linux/Android: `SIGBUS` on a page past the new end (POSIX `mmap`); macOS: my probe of a private mapping kept the old bytes and did not fault; a shared mapping did | lifecycle doc and changelog say "the process faults": true on Linux by POSIX, not what macOS did here (R1) |
| an outside tool rewrites a section file in place with the same length (a sync or backup tool, a restore, a copy) | went on | POSIX leaves unspecified whether the new bytes show; on Linux unmodified private pages are the page cache's, so later queries may read changed bytes the checksum never saw (document text, positions, offsets read after open); macOS: my probe kept the old bytes | the documents promise a fault only; the silent case is not stated; sync and backup tools are not named (R1) |
| the storage goes away (removable card, network share) | went on | a fault on the next page that has to be read | stated in the lifecycle doc, the changelog and the header ("lost") |
| a read error of the storage (a bad block) | `ss_open` returned an error (`readFile`) | at open the checksum pass touches every page, so a read error there is a `SIGBUS` inside `ss_open`; later, a fault on a page dropped and re-read | not stated anywhere (R1) |
| iOS: a file protection class that locks with the screen | `ss_open` before the lock held a copy and kept answering | a query that needs a page not resident while locked cannot read it; what XNU does then (most likely a fault) is not measured | stated as "cannot be searched, or written, in the background"; a host could read that as an error, not a crash; not in the header (R1, R11) |

## Q6. The checksum over the mapping

Before any decode, on every path that maps, the servers' reload included (`rpc.Generation.open`
calls `openScopedWith`, `rpc.zig:72`): `decodeLoaded` → `Engine.openWith` calls
`validateSnapshotHeaders` first (`engine.zig:123`), which calls each section's `inspect`
(`manifest.zig:657-658`). Each `inspect` reads the header through a bounded cursor (`take`,
`readU16/32/64`), checks the declared lengths with checked additions, requires the total to equal
the slice, then computes the checksum over the whole slice and compares it
(`segment.zig:253-270`, `segment_v5.zig:292-296`, `lexical_segment.zig:265-302`, `1128-1157`);
only then are counts used to size anything (`term_text_bytes` is bounded at `1169` before
`decodeV3` allocates from it). The block is sized from the manifest, not from a section header.
After the check the bytes can change only by an outside writer (Q5). On the head a scoped open of
a documents section with one text byte flipped is refused (`InvalidDocumentSection`, my probe);
no test of the branch holds that (R2).

## Q7. The one-shot and in-memory opens

`snapshot_open.open` (`openFrom`, `snapshot_open.zig:67-92`, `map = false`) is used by the CLI's
`query` and `evidence` for the `content` field (`cli.zig:1057`, `1185`), by `find_bench` and by
tests; `openDetached` and `openScopedDetached` (`searchd search`) read memory the caller holds.
The write path uses none of them (`apply.readWhole`). Nothing a phone or a server runs is left on
the read path: `ss_open` (`abi.zig:160`) and the servers (`rpc.zig:72`) are scoped opens. The
reverse is the gap: the CLI's scoped commands map without `close` (Q1, R6), and
`docs/generation-lifecycle.md:19` says only that the one-shot `open` reads.

## Q8. The tests

- `snapshot_open.zig:545-591`: one folder index opened scoped twice, mapped and refused; holds
  that `mapped_sections` is non-empty exactly when mapped, that the block is freed (the testing
  allocator), and that chunk ids, scores and text are equal. It does not hold that the mappings
  are released.
- `snapshot_open.zig:593-624`: a documents file cut by one byte fails the scoped open with the
  same error mapped or refused (the real "shorter than the manifest" fallback).
- `abi.zig:1325-1376`: a mapped handle answers byte-identically after two writes with
  `keep_generations` 1 unlink its generation; a fresh open answers the new one; after
  `closeWith` no generation-1 file is listed. A listing cannot see an unlinked file whether or not
  it is still mapped, so "leaves no file behind" holds nothing about the unmapping (plant 1).

**Plants** (each alone in the scratch copy, `check_test_counts.py --run`, Debug, fresh caches):

| Plant | Tests that fail |
| --- | --- |
| 1. `close` unmaps the documents mapping only; the lexical one is never unmapped (`releaseOpen`) | **NONE** (715 pass; `test-abi` 26 of 26) |
| 3. the section checksum comparison skipped while a scoped open decodes from a mapping (a thread-local flag set around `decodeLoaded`, read in the four `inspect` comparisons) | **NONE** (715 pass); the probe test above fails under it |
| 2. the fallback of a scoped open returns the documents section one byte short | 1: "S6-T35: a scoped open maps the documents and lexical sections; a refused mapping reads them and answers the same" |

**`nfr13_arena_test`'s figures.** The replay now maps as `loadEngine` does (`mapReplay`), so the
block loses the two sections' bytes (2,211,006 on the family folder, 12,267,645 on the
10,000-file index, per the Report) and the replay's peak equals the real open's again, which the
three tests require. The bar drops the two sections and keeps the 1 MiB slack: on the
10,000-file index 13.46 MB against a peak of 13.04 MB, a margin of 0.42 MB (1 MiB less the
arena's overhead). Each change follows from the mapping; the margin is deterministic for these
fixtures. The bar no longer bounds the sections at all; the replay-equals-real check is what now
catches a silent fallback (Q4).

**The memory tests' bounds.** 250 MiB against the head's 211.5 (1.18 times) and `main`'s 299.3;
50 MiB against 29.5 (1.69 times) and `main`'s 91.1. Both fail on `main`'s library and pass on the
head's with margin, and the builder's five runs gave the same figure each time. Sensible. Not run
by me (Python suite).

## Q9. The timing stop condition

ROLES' rule (2026-11-17) judges a cell by the five-run medians of one gated set; it has no repeat
clause, so by the rule as written each of the five cells (54, 33, 114, 137, 158) **failed** in its
set. Ruling 15 adds the stop condition "a cell that fails in two counted runs stops the task". A
cell cannot fail "in a run" under ROLES (failure is a property of five runs), so the only reading
that gives the condition a meaning is "in two counted sets", the builder's; under it no cell
failed twice in seven sets (about 1,380 cells), and the task is not stopped. **By the ruling it
passes**; the orchestrator should say in the rulings that this is the reading (R9). The five
cells are 2 to 5 ms queries where T is 1 % (20 to 50 microseconds) and the controls themselves
moved by 20 to 60 microseconds between sets; the aggregate sums are within +0.8 % to -0.7 %.

**A real cost.** The one path the change touches at query time is reading the answer's text from
the mapped documents section. Cell 164 (ten chunks, 14,086 bytes) was +0.0072 and +0.0041 ms in
the two sets and +0.004 to +0.010 ms in the builder's probe (2 to 4 % of 0.23 ms): small,
positive each time, under T. It is stated in the changelog only, and with a cause the builder did
not isolate ("copied from file-backed pages", R7); `docs/zig-engine-api.md` does not state it
(R8).

## Q10. Contract and documents

- **No C function, contract field or format changes.** The header's diff is comment only; no
  prototype, `contracts/` or format document changes; the Dart change is a doc comment. No
  capability document is needed (`CONTRIBUTING.md:144-152`).
- **What a host can observe that changed:** the footprint (in every memory paragraph and the
  changelog, by corpus); resident size as `ps` shows it does not fall (stated); a first query
  after pressure (stated in the changelog, `zig-rpc-service.md` and `mcp-server.md`, not in
  `zig-engine-api.md`, R8); `ss_open` faster (stated); a fault where there was none (stated, but
  wrong in its details: R1).
- **Untrue or stronger than measured in the 0.13.4 entry** (R1, R7):
  - "the process would fault where 0.13.3 would have gone on": not what a private mapping did on
    macOS in my probe; on Linux, a same-length rewrite may be read silently (R1);
  - "48,000 such files 58.1 MiB (181.3)": the Report's table gives `main` 181.2
    (`S6-T35.md:396`);
  - "the answer text is copied from file-backed pages, which costs about 2 to 4 %": the cost is
    measured, the cause is not (the Report: "I did not isolate its cause");
  - "1,143 answers each": 762 of each 1,143 are the error answers of `both` and `filename` on
    indexes without file-name sections; the real comparison is 381 answers each;
  - "the physical footprint, which is what the iOS limit is read against on macOS" reads as if it
    were measured on iOS; the footprint was measured on macOS, the iOS limit was not.
- **The header** still says, in its design summary, that `ss_open` reads the snapshot "into
  freshly allocated, immutable, in-memory workspaces" and that later calls "touch the filesystem"
  no more (`search_simpli.h:13-17`; the second was already untrue of the source section since
  S4-T1), and `ss_open` "decode[s] its current generation into freshly allocated workspaces"
  (`258-260`). A host reads these first (R11).

## Findings

**R1 (Medium). The documents tell a host the wrong consequence of changing a file under a
mapping, and leave out a read error.** `docs/generation-lifecycle.md:79` and the 0.13.4 changelog
say that copying over, truncating or editing a section file makes "the process fault". On macOS a
private read-only mapping kept the old bytes after a same-length in-place write and after a
truncation (Python probes, a 1,024,000-byte file; the same truncation under a shared mapping ended
the process with `SIGBUS`). On Linux and Android a truncation faults (POSIX `mmap`: pages past the
end of the object give `SIGBUS`), but a same-length rewrite may be read through the mapping,
unchecked by any checksum (POSIX leaves it unspecified). A read error of the storage at `ss_open`
was an error on `main` and is now a fault inside `ss_open` (the checksum pass), and later queries
can fault the same way; this is stated nowhere. The phone sentence says an index under a
protection class that locks with the screen "cannot be searched"; a host can read that as an
error, where the likely result is a crash (not measured). **Closes with:** one paragraph and the
changelog's matching sentences: the rule as it is, then "the process may fault, or, on Linux and
Android, read the changed bytes unchecked; on macOS a private mapping was seen to keep the old
bytes; a read error of the storage is a fault, also inside `ss_open`"; name sync and backup tools
that rewrite in place; on a phone, "a query may end the app" and the class that is safe (one that
stays readable after the first unlock). No native rebuild (the header part is R11).

**R2 (Medium). No test holds the checksum over a mapping.** Ruling 11's one safety condition (the
check runs over the mapping before anything is decoded) can be removed for mapped sections and
all 715 tests and 26 C checks pass (plant 3). **Closes with:** a test in a `*_test.zig` file
(outside the source digest: no rebuild): a scoped open (through `openScopedWith`, mapped, with
`mapped_sections` asserted non-empty before the damage on a second copy, or simply after an
undamaged open) of a documents section and of a lexical section each with one body byte flipped,
length kept, refused; my probe (a flipped text byte, `InvalidDocumentSection` on the head) is
one half of it.

**R3 (Medium). No test holds that `close` unmaps.** A handle that never unmaps its lexical section
passes everything (plant 1). On a phone that reopens after every write, each leak keeps a pruned
generation's disk space and address space until the app ends. **Closes with:** a test-only count
of live mappings (incremented in `mapSection`, decremented in `unmap`, as `source.zig`'s
`test_map_checks`) asserted zero after `close`, in the existing S6-T35 tests.

**R4 (Low). "Never an error" depends on `std.posix.mmap` treating `EINVAL` and `EBADF` as
`unreachable`** (Zig `posix.zig:666`, `669`): undefined behaviour in ReleaseFast if a file system
ever answers them. **Closes with:** calling the libc `mmap` and treating `MAP_FAILED` of any
cause as the fallback, or a comment that records why neither can occur.

**R5 (Low). The types allow a write through the mapping.** `LoadedSnapshot`'s three slices
(`publication.zig:13-15`) and `MappedBytes` (`engine.zig:37`) are mutable; every reader happens to
take `[]const u8`. **Closes with:** `[]const u8` in `LoadedSnapshot` (which also removes
`loadEngineMemory`'s `@constCast`) and `[]align(page_size_min) const u8` for `MappedBytes`
(`std.posix.munmap` takes const).

**R6 (Low). Owners of `openScoped` that never close now leak mappings, and the core API does not
say a scoped open maps.** The CLI's scoped commands (`cli.zig:1054-1057`, `1182-1185`,
`1535-1540`) and many tests never call `close`; harmless at process exit. `core.zig:50-72` says
everything comes from the allocator and that `close` releases files and blocks. **Closes with:**
the two doc comments naming the mappings, and `generation-lifecycle.md:19` saying the CLI's
scoped commands map; optionally `close` in `cli.openService`'s callers.

**R7 (Low). Four sentences of the changelog are stronger or other than measured** (Q10): 181.3
for 181.2; the cause of the 2 to 4 %; "1,143 answers each"; the iOS-limit sentence. **Closes
with:** the measured wording, with R1.

**R8 (Low). `docs/zig-engine-api.md`, the library's document, states neither the pressure cost
nor the read cost**, which the phone pays; ruling 16 asks for the first "in the documents".
**Closes with:** one sentence each, as in `zig-rpc-service.md`.

**R9 (Low, process). Ruling 15's "fails in two counted runs" needs its reading recorded.** By
ROLES as written five cells failed in their sets; by the builder's reading none failed twice.
**Closes with:** the orchestrator's sentence in the task file (and, if it is to last, in ROLES).

**R10 (Low). The fallback is tested only by the test option and by a short file**, both sections
together; one mapped and one read, and a real refusal by the system, are not tested. **Closes
with:** the test option per section (two flags), which also shows the mixed layout.

**R11 (Low, at the next native rebuild). The header's design summary and `ss_open` comment still
describe an in-memory copy** (`search_simpli.h:13-17`, `258-260`), and its new sentence does not
carry R1's corrections or the phone sentence. **Closes with:** those lines rewritten with R1's
words, at the next rebuild (the header is in the source digest).

## Not checked

- Linux and Android behaviour of a private mapping under truncation, an in-place rewrite and an
  unlink (read from POSIX and Linux's documentation only; no Linux machine was used); iOS under a
  file protection class; a read error of real storage; a cross-process prune.
- The iOS framework binary reassembled from the head (the static library was compiled; the
  framework was not rebuilt or compared).
- The Python suite, `tests/test_library_memory.py`'s figures, the footprints, the answers, the
  servers' figures, the timing and the pressure measurements (the validator's).
- ReleaseFast runs of the Zig suites and of the plants (Debug only here).
- `serve --http` under a reload with a client still sending (read only).

## Second look (reviewer, 7 Dec 2026, at `6faa3d38`)

**Not yet, and only for the timing (item 5): nothing in the branch must change.** The code and the
documents of rework 1 may merge with the follow-ups S1 to S3. The orchestrator's ruling on the
timing is sound engineering but a deviation from `docs/process/ROLES.md`'s rule as written, so it
is the maintainer's to accept. If he accepts it: **may merge with follow-ups** (S1 to S3).

Read: "### Rulings 20 to 31", "### Rework 1", "#### The orchestrator's ruling on the timing",
the validator's V1 to V7, and `git diff d0c2efc8..6faa3d38` in full. My worktree fast-forwarded
to `6faa3d38`. Plants and a library build in a detached copy of the head with fresh Zig caches,
removed afterwards.

### What was run

| Command | Outcome |
| --- | --- |
| `check_layers.py`, `check_requirements.py`, `check_no_home_paths.py` | OK (84 files hold 719 tests); OK; exit 0 |
| `check_test_counts.py --run` (Debug) | OK: 719 tests; core 325, operations 9, interfaces 52, tests 323 (314 pass, 9 skip), fastmem 6, profile 4 |
| `source_digest.py` against `native/SOURCE-SHA256` | equal, `a5e6b154…e4927e` |
| `zig build lib -Doptimize=ReleaseFast -j1` from the head (NDK set; the diff touches target-specific code: `mmap64` where `lfs64_abi`, the `link_libc` branch) | compiles for `aarch64-macos`, `aarch64-linux-android`, `aarch64-ios.17.0`, `x86_64-linux-gnu`; the macOS `.dylib` and the Android `.so` byte-identical to the committed ones (the iOS framework not reassembled) |
| Plant 1 of the first look (`close` unmaps the documents mapping only) | 2 fail: "close unmaps the two mapped ranges" and "a mixed open, one section mapped and one read, … closes both kinds" (708 pass, 9 skip) |
| Plant 3 of the first look (the checksum comparison skipped while a scoped open decodes from a mapping, in `segment.zig`, `segment_v5.zig` and both comparisons of `lexical_segment.zig`) | 1 fails: "a damaged section is refused through the mapped open with the read path's error" (709 pass, 9 skip) |
| NONE (the head) | 719: all pass, 9 skip as before |

### 1. Ruling 22 (R4): the mapping and the unmap

`mapReadOnly` (`snapshot_open.zig:257-270`) calls `std.posix.system.mmap`, or `mmap64` where
`std.posix.lfs64_abi` (Linux with libc and a GNU or Android ABI: so `mmap64` on Android, as the
`.so`'s import shows). With libc (every library target links it) failure is recognised only by
`MAP_FAILED` (`264`); without libc (a test binary on Linux, if it links none) by
`std.posix.errno(result) != .SUCCESS`. Every failure value is `null`, so the fallback; nothing in
`mapSection` (`opens`, `stat`, `mapReadOnly`) is `unreachable` or panics on a refusal. On success
the `@alignCast` holds (the system returns a page-aligned address). The test "a mapping the
system refuses, whatever the reason, is null" (`661-680`) gives a bad descriptor, a length of
zero and an impossible length (the three classes `std.posix.mmap` would have made undefined or
an error) and maps a real file: it holds the refusal path for the call itself.

`unmap` (`277-280`) calls `std.posix.system.munmap` and ignores the result. A real failure can
only be `EINVAL` (a wrong address or length): a bug of ours, which would leave the range mapped
(a leak, not a fault). No assertion catches it, in Debug or otherwise; the two `msync` tests
would see an ineffective unmap of the ranges they check, on the systems they run on. S1.

### 2. Ruling 23 (R5): the types

`LoadedSnapshot`'s three slices are `[]const u8` (`publication.zig:15-20`), `MappedBytes` is
`[]align(page_size_min) const u8` (`engine.zig:38`), and `loadEngineMemory`'s two `@constCast`
are gone. A search of the rework's code finds no `@constCast`, no `@ptrCast` and no mutable alias
on section bytes; the one `@ptrCast` added is in `mapReadOnly`, to a `const` many-pointer. A write
through a mapping now needs a cast. Closed.

### 3. The new tests

- **"a damaged section is refused through the mapped open with the read path's error"**
  (`mapped_sections_test.zig:58-103`): requires the undamaged index to open with both sections
  mapped; then for each section file, one bit flipped at nine positions (first byte, 9, 40, an
  eighth, a quarter, a half, three quarters, the last two bytes), the scoped open (mapped) must
  fail with the same error as the same open with both mappings refused; restored, it opens again.
  Holds the checksum (and header checks) over a mapping. It does not assert that the damaged
  open mapped, but `mapSection` maps whenever the file is long enough, which a flipped byte keeps.
- **"close unmaps the two mapped ranges"** (`105-130`): 50 opens; each range must be mapped
  while open (`msync` succeeds) and not after `close`.
- **"a mixed open, …"** (`132-170`): the four combinations of the two-flag test option;
  `mapped_sections` empty exactly where refused; mapped ranges mapped while open and not after
  `close`; the block from the testing allocator freed; the answers (ids, scores, text) equal.
- **The refusal test** (`snapshot_open.zig:661-680`): above.

**Is the `msync` check sound?** On an unmapped range `msync` answers `ENOMEM`: POSIX ("one or more
pages that are not mapped"), the Linux manual ("the indicated memory (or part of it) was not
mapped"; Android uses the same kernel) and macOS; the ranges are page-aligned, so Linux's
`EINVAL` for an unaligned address cannot arise. Within one test nothing can take the address in
between: the checks follow `close` directly on the one thread, `close` frees the block before it
unmaps and allocates nothing after, and the arena is released only after the checks. Sound on all
three. It ran on macOS here; Linux runs it in CI (not read by me). **The "test-only accessor"** is
`Engine.mapped_sections`, an ordinary field of the Zig `Engine` that `close` needs anyway: it is in
production builds as a field, but not in the C interface, the header or the Dart package, so no
host can reach it. `test_refuse_map` is still read only under `builtin.is_test`.

### 4. Rulings 25 and 26 (R1, R7, R8, R11): what a host is told

`docs/generation-lifecycle.md` ("Files under a mapping"), the header (design summary and
`ss_open`), the changelog's 0.13.4 entry, `docs/zig-engine-api.md`, `docs/zig-rpc-service.md` and
`docs/mcp-server.md` now give the rule in words a host can act on (never let anything rewrite,
truncate, restore or sync an index's files in place while a handle is open; close first; point
sync and backup tools away; storage that stays), then by platform: macOS measured (no fault, same
answers, pages resident; pressure not measured), Linux and Android from POSIX and the manual (not
measured), the read error at open and after, the refused mapping, the phone. "The process
faults" as a flat promise is gone everywhere. Measured and sourced are kept apart. My list of
untrue sentences: 181.2 (fixed); "1,143 answers each, of which 762 are the same error answer …
381 content answers each" (fixed); the 2 to 4 % now "measured and its cause was not isolated",
with the validator's -0.8 % to +0.5 % (fixed); the iOS-limit sentence (fixed: "whether the iOS
memory limit counts them was not measured"); the header's design summary and `ss_open` comment
(fixed); `zig-engine-api.md` now has the pressure and read costs and "a scoped open maps, and must
be closed" (fixed); `core.zig`'s `openScoped` and `close` comments name the mappings (fixed).
Two sentences are still stated as fact without a source or a measurement: "a read error of the
storage ends the process" (expected from how a mapping is read, not measured on any system; my
first look said it as fact too), and "the default class on iOS, readable after the first unlock,
does not lock a file again" (Apple's documentation, not cited). S3.

### 5. The timing ruling

**A deviation that the maintainer must decide.** By ROLES' rule as written (2026-11-17), cell 9
of `small-24000` fails in both of the validator's gated sets, against the controls the rule names
("builds of `main` plus never-run code, … `main2`"), fixed before the first run. The ruling
reaches "does not fail" by two steps the rule does not have: a new control chosen after the
failure (the head's source with the mapping always refused: code that runs, not `main` plus
never-run code), and the cell judged on the medians of six further sets rather than on one
five-run set. Both are reasonable, and the evidence supports them: the no-mapping build is as slow
or slower on cells 9, 107, 198 and 152; a second build of `main` moves a cell by up to 0.037 ms;
over the 23 cells the head (+0.057 ms) equals `main2` (+0.058) and beats the no-mapping build
(+0.132); and the validator's 20 longest answers per set show nothing (-0.8 % to +0.5 %). I would
accept it. But each earlier change to what the timing rule compares against was the maintainer's
decision (2026-11-16, 2026-11-17), so this one is his too.

### 6. Checks

All pass: the table above.

### The first look's findings

| | Status |
| --- | --- |
| R1 | **Closed** (item 4; S3 for two sentences) |
| R2 | **Closed**: the damaged-section test fails with my plant 3 |
| R3 | **Closed**: two tests fail with my plant 1 |
| R4 | **Closed** (item 1; S1 for the unmap's ignored result) |
| R5 | **Closed** (item 2) |
| R6 | **Closed** in the documents and `core.zig`; the CLI still does not call `close` (documented; one-shot processes) |
| R7 | **Closed** |
| R8 | **Closed** |
| R9 | **Carried** into item 5: the maintainer's decision |
| R10 | **Closed**: the mixed open is tested; the system's refusal is tested at `mapReadOnly`, not through a whole open (enough) |
| R11 | **Closed** (the header was rebuilt into the natives; the digest matches) |

### New

**S1 (Low). `unmap` ignores a failure with no check at all.** `snapshot_open.zig:279`. A wrong
address or length (a bug of ours) would leave the range mapped silently. **Closes with:** an
assertion in Debug builds only (`if (builtin.mode == .Debug) std.debug.assert(errno == .SUCCESS)`),
since the shipped build must not turn it into undefined behaviour.

**S2 (Low). The `msync` tests' Linux run is unread.** The reasoning holds for Linux and Android
(item 3), but the tests ran on macOS only here. **Closes with:** the `checks` workflow's run for
`6faa3d38` read before the merge, as ROLES requires anyway.

**S3 (Low). Two sentences without a source or a measurement** (item 4): the read error that "ends
the process", and the iOS default protection class. **Closes with:** "(not measured)" on the first
and a citation of Apple's documentation for the second, at the next document change; neither is a
promise the code makes.

### Not checked (second look)

The whole Python suite, `tests/test_library_memory.py`, the answers, the footprints, the `ss_open`
times and the timing sets (the builder's and the validator's); ReleaseFast runs of the Zig suites
and of the plants; the iOS framework reassembled; the `checks` workflow on GitHub; Linux, Android
and iOS behaviour of `msync`, truncation and rewrite (read only).
