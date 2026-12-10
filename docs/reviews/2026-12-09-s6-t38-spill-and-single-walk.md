**PASS WITH FINDINGS.** It may merge once the validator's timing passes and R1, R2's sentences, R6 and R7 are closed; nothing found publishes wrong bytes, accepts a damaged previous generation, or leaves a mapping or a descriptor behind.

# Review of S6-T38's build: the new generation's large sections spilled to unlinked scratch files, and the previous lexical section walked once (9 Dec 2026)

**What was reviewed.** Branch `task/S6-T38` at `c60c82b1` (package 0.13.7), in the worktree
`verify/S6-T38-review2`, against `main` at `f0ff5023`. Read whole: the diff of `apply.zig`,
`segment_v5.zig`, `write_scratch.zig`, `write_scratch_test.zig`, the added tests of `apply_test.zig`,
`write_mapping_test.zig`, `tests/test_write_scratch.py`, `tests/test_library_memory.py`, the
changelog, `docs/generation-lifecycle.md`, `docs/incremental-indexing.md`, `docs/zig-engine-api.md`.
Read around it: [the task file](../tasks/S6-T38.md) (rulings 9 to 29 and the Report after them),
[the stop point's review](2026-12-09-s6-t38-write-memory-and-time.md), [S6-T37](../tasks/S6-T37.md)
rulings 10 to 22 and 30; in the code `applyParsed`, `openPrevious`, `buildPositionalMerged`,
`mergeStreamedMode` whole, `buildGeneration` from the merge to `Built`, `lexical_segment.Stream`
(`open`, `next`, `finish`, `verify`, `rewind`), `inspectV3`, `writeHeaderV4`, `sealV4`,
`checksum.compute`, `segment_v5.planSection`, `writeRecord`, `recordLength`,
`publication.publishWithProfileRecorded` and `writeAtomicFileRecorded`, `manifest.validateSnapshot`
and `validateSnapshotWithFilename`, `lifecycle.publishLeasedKeepingWithProfile`,
`snapshot_open.mapReadOnly` and `unmap`, `abi.errorCode`, `.github/workflows/checks.yml`'s Python
steps. In Zig 0.16.0's standard library: `Io/Threaded.zig` `dirCreateFilePosix`,
`Io/Dir.zig` `CreateFileOptions`, `Io/File.zig` `writeStreamingAll`, `writePositionalAll`, `close`,
`fmt.hex`. **Nothing was built or run** (a validator was taking timing measurements on the machine):
every statement below is from reading the code, and every figure is the builder's or marked
estimated. Written by the reviewer (Opus 5.5).

**In short.** The design is the one the stop point's review recommended, built carefully. The scratch
file is created `O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC` with a random 64-bit name in the index folder and
unlinked before its first byte is written; it is written only through `write`, sealed by one
positional write, mapped `PROT_READ`/`MAP_PRIVATE` after the last write, and its descriptor is closed
right after the mapping. The kept mappings are released right after the publish and by a `defer` on
every other way out; I found no path that leaves one. The spilled bytes are the in-memory bytes by
construction (same header struct, same varint coding, same part order, same XXH3 state over the
same bytes). The removed verify is exactly the merge's own walk plus `finish`, which the merge now
calls; every write that publishes from a `HYBLEX04` previous section walks it whole, so no damaged
section that `main` refused is published. The findings are about the edges: a test that can fail on
a correct build (the hazard S6-T37's ruling 30 removed, and my best guess for the Linux failure on
`b3447e86`), a near-full disk where the scratch makes the publish fail where 0.13.6 succeeded, a
named file left if the unlink fails, untested and invisible fallbacks, and documents.

## 1. The scratch's life, path by path

**Created** (`write_scratch.zig:123-156`): in `scratch.dir`, which is `applyParsed`'s `dir`, the index
folder handle the publish itself writes through (`apply.zig:1303-1305`), and only for an update (a
previous generation was opened, `previous_engine != null`) with a folder; a fresh build and the
detached path (`dir == null`) make none. The name is `std.fmt.hex` of 64 bits from `io.random`: 16
lowercase hexadecimal digits, the same shape as the publish's own temporary names
(`publication.zig:322-324`). Zig 0.16's `dirCreateFilePosix` opens with `CREAT`, `EXCL` (from
`.exclusive = true`), `RDWR` (from `.read = true`), `CLOEXEC` and `LARGEFILE` where they exist, mode
0666 before the umask; `EXCL` does not follow a symbolic link. A name that exists is retried, up to
eight times, then `ScratchUnavailable`. Any other create error is `ScratchUnavailable`.

**Unlinked** at once, before the 256 KiB buffer is allocated and before any byte is written. If the
unlink fails, the descriptor is closed and `ScratchUnavailable` returned, **but the file keeps its
name**: a zero-byte file with a publish-temporary-like name stays in the folder (R3). The same
zero-byte name survives a kill, or a power loss whose journal commit falls between the create and the
unlink, in the microseconds between the two system calls. It cannot hold data: nothing is written
before the unlink.

**Written** through a 256 KiB buffer from the page allocator. `put` writes a piece at least as long as
the buffer directly after a flush, and otherwise copies it into the buffer, flushing first when it
does not fit; `varint` (ruling 25) flushes when fewer than 5 bytes remain, then stores at most 5 bytes
(a `u32` varint is at most 5), so it never writes past the buffer. `flush` zeroes `fill` before the
write, so a failed write is never written twice. `writeStreamingAll` loops on short writes and retries
`EINTR`; `ENOSPC` or any error ends in `ScratchUnavailable`. The checksum state is fed by `writeOut`,
i.e. only the bytes written after `startHash`; both callers write the header, flush, and only then call
`startHash` with the header less its checksum field, so the header is hashed exactly once and in
`checksum.compute`'s order.

**Mapped** in `finish`: flush, then the 8-byte checksum by `writePositionalAll` inside the header (offset
80 of 88 for the lexical section, 48 of 56 for the documents section, both inside what was written),
then `mapReadOnly(handle, total)` where `total` counts exactly the bytes put. The mapping is made after
the last write. Length zero is never mapped (an empty part returns an empty slice). A length that is
not a page multiple maps the last page partly; the slice stops at `total`, so nothing beyond the end of
the file is ever read. `PROT_READ` and `MAP_PRIVATE`: nothing is ever written through the mapping.

**Closed**: `finish` defers `deinit`, which closes the descriptor and frees the buffer, so every scratch
descriptor is closed before `finish` returns, mapped or not; on an error before `finish`, the
`defer ... .deinit()` of each writer in `mergeStreamedMode` (`apply.zig:3047-3054`, `3233`) and
`encodeStreamed` closes it. `deinit` is idempotent.

**Released.** The three part mappings (dictionary, coded lists, section 4) are each unmapped right after
they are copied into the section's file, with a `defer` on the earlier exits (`apply.zig:3182-3183`,
`:3246-3261`). The two kept mappings (lexical and documents) are recorded by
`Scratch.keep` in four slots (two are ever used; a fifth would be `unreachable`, not reachable from one
`applyParsed`). Every return after `Scratch.init` in `applyParsed`:

| Way out | Release |
| --- | --- |
| `buildGeneration` fails (any error, `TooManyLabels` as `.failed`) | `defer` at `apply.zig:852` |
| publish fails | explicit `release()` at `:1323` right after `publishLeasedKeepingWithProfile` returns, before `try published` |
| publish succeeds, then `fail_after_publish`, `savePointer` or a report allocation fails | the release at `:1323` already ran; the `defer` is a no-op |
| success | as above |

The `defer`s run in the order stream, scratch, previous maps; none of them reads another's memory. The
scratch's mappings are held through the publish's prune; the prune unlinks only generation files, never
a scratch (which has no name). After the release nothing reads `built.documents` or `built.lexical`
(only counts go into the report), and no code frees either with an allocator (the write's
allocator is an arena).

**What a signal, a crash or a power loss leaves.** A signal or crash: the kernel closes the descriptors
and unmaps at exit, the inode's link count is already zero, so its blocks are returned then. A power
loss: an orphan inode, reclaimed by the file system's orphan handling at the next mount (APFS, ext4,
f2fs all have one; not checked on a device). Only the create-to-unlink window can leave a name (R3).

**iOS and Android.** The app's container (Application Support on iOS; `/data/user/0/...` on Android,
ext4 or f2fs) is an ordinary POSIX file system: create, unlink of an open file and `mmap` behave as on
the Mac; the publish already does create, rename and delete in the same folder, and the scratch uses no
`O_TMPFILE` (the call that failed on Android in S2, `publication.zig:295-302`). On iOS the file takes
the container's default data-protection class; under `NSFileProtectionComplete` a page-in after the
lock discards the keys ends the process, exactly the exposure S6-T37 already has for the previous
generation's mappings (not measured). **A sync agent on a Mac** (the folder in iCloud Drive or another
File Provider): it is told of a create and a delete within microseconds and finds no name; to hold or
upload the scratch it would have to open it inside that window, and it would then see an empty file
(nothing is written before the unlink). The host rule (a sync tool is pointed away from a live index
folder) already excludes this; the publish's own temporaries are far more exposed. On an SMB share,
where deleting an open file can be refused, every update would leave two zero-byte names (R3); a
network share is already outside the host rule. **Windows, wasi and freestanding** have
`supported = false` at compile time (`write_scratch.zig:33-36`), so `create` returns
`ScratchUnavailable` and every section is built in memory; that is correct, but each update there
builds the slice's fresh lexical index and plans the documents section twice (R5).

## 2. Reading a mapping of an unlinked file through the publish

The publish reads each section twice, in `validateSnapshot`'s checksum and in `writeAtomicFileRecorded`'s
copy (three times with the file-name sections on, since `validateSnapshotWithFilename` repeats
`validateSnapshot`), and does not re-read what it wrote. Can a read fault where a heap read could not?

- **The disk filling after the write:** no. APFS, ext4 (delayed allocation reserves at `write`) and f2fs
  reserve the blocks when `write` returns, which is where `ENOSPC` would have surfaced (and fallen back).
- **A sparse or unwritten region:** no. The code maps exactly the bytes written, after the last write.
- **Memory pressure evicting pages:** a dirty page is written back to its reserved blocks before it is
  dropped and is read back from the unlinked inode later; no fault on these file systems.
- **Truncation:** nobody else can name the file, and this process never truncates it; no fault.
- **The volume vanishing, or a read error of the storage:** a fault (`SIGBUS`) where 0.13.6's heap copy
  would have let the publish fail with an error. The same holds since S6-T37 for the previous
  generation's mappings, and the documents say so for those; they do not yet extend it to the scratch
  (R6). Bytes that change between the checksum and the copy would need the storage to return other
  bytes on a re-read: a published section with a wrong checksum is then possible in principle, as it is
  for a heap bit flip; nothing new on the target file systems.

**The gain on iOS is real by construction**: the sections reach the file only by `write`, the pages are
the file cache's, and the mapping is read-only and private, so no page is dirtied through it; clean or
dirty file-cache pages are not in the physical footprint (the builder's kernel figures on macOS,
91.0 against 155.3 MiB, are that accounting; a phone is not measured). On Android the page cache is
charged to the app's memory cgroup and resident mapped file pages count in PSS, so the gain there may
read smaller in its tools (estimated, not measured).

## 3. The fallback

Any scratch failure in the merge (create, write, seal, map; the four seams) returns
`ScratchUnavailable` from `mergeStreamedMode(true, ...)`; `buildPositionalMerged` then rewinds the
stream and runs the in-memory merge from the start (`apply.zig:2224-2233`). **It is from clean state:**
every working structure of the spilled attempt is local to it and freed by its `defer`s (the document
map, the fresh index's arena, the parts, `Refusals`); the spilled attempt allocates nothing from the
write's allocator; `Stream.rewind` resets every cursor (`at`, `text_at`, `posting_start`,
`coded_start`, `term_index`, both term buffers); the inputs it reads (the previous mappings, `sources`,
the document lengths) are not consumed, because S6-T37's mappings are released only after
`buildGeneration` returns. A half-written scratch is never read: its descriptor is closed by the
writer's `defer`, and `keep` happens only after a successful map, the last scratch step. Nothing is
counted twice: the report's term and posting counts come from the attempt that succeeded. For the
documents section, `encodeStreamed` fails before `keep` and `encodeAlloc` starts over.

**"A write that today succeeds never fails because of the scratch"** holds for every scratch failure, but
not for one thing the scratch does when it succeeds: it holds the two sections' bytes on disk until
the publish has copied them. On a disk whose free space lies between what 0.13.6 needed and that plus
the two sections (92.2 MB at slice 12 of the term-heavy series, about 190 MB at slice 12 of larger
files by the Report's byte counts), the publish's own temporary file now gets `ENOSPC` and the write
fails (`NoSpaceLeft`, which `abi.errorCode` maps to `SS_ERR_INTERNAL`); nothing is published and the
previous generation is whole. The same happens when the lexical scratch succeeds and the documents
scratch is refused for space: the fallback builds the documents in memory, but the lexical scratch
still holds its bytes through the publish (R2).

**Cost and visibility.** A scratch failure in the middle of the merge runs the merge twice (the
term-heavy slice 12's merge is about 300 ms, the timers table) and puts the peak back to 0.13.6's. A
refused create costs the fresh index of the slice and `planSection` twice, because the writers are
made after them. Nothing records that a fallback happened: no counter, no report field, no log line,
so a host on a full disk sees only a slower write with a higher peak (R5).

## 4. The removed verify

`Stream.verify` is `while (next) {}; finish(); rewind()`. The merge's loop
(`apply.zig:3073-3174`) calls `next(walk)` with the same `walk` length until it returns null, whatever
the fresh terms (when `current` is null it stays null; a fresh-only term does not advance the stream),
and then calls `finish()` (`:3177`, new). `next` decodes every term's list, kept or dropped, so every
check `verify` made is made, in the same order, on the same bytes. The checks `verify` did not make
(section 4's ordinals of dropped postings, section 5's values) it still does not make, and the merge
still walks section 4's structure for every posting and section 5's tables for every document, as
before. The section's checksum, its length and trailing bytes after section 5 are checked at the open
(`inspectV3`, `Stream.open`), unchanged. The header's counts and lengths that the merge uses to size
its in-memory buffers before the walk are bounded by `inspectV3` (`posting_count <= postings_bytes`,
`term_text_bytes <= term_count * max_shared + dictionary_bytes`) and `term_count` and `posting_count`
are checked against the manifest first, so the bound arithmetic that now runs before any walk cannot
overflow.

**Where a damaged section can still be refused differently:** the merge's own errors before the
stream's are `InvalidLexicalSection` (section 4 runs, the fixed buffers of the in-memory path), which
`verifiedFirst` turns back into the stream's error by verifying; `OutOfMemory` and `DocumentCountOverflow`
are not turned back (an allocation failure is the write's own failure). **Damage met after part of
the new section is written to scratch**: the error propagates out of `mergeStreamedMode`, every writer
and part mapping is closed and unmapped by its `defer`, nothing was kept, and nothing is published.
**A write that merges nothing** (no carried document, the stream open) verifies in
`buildPositionalMerged` (`:2241-2245`). **The open's count checks** walk the stream first through
`streamFirst` only when they fail. **Every path that publishes** goes through `buildGeneration`, which
always calls `buildPositionalMerged` with the stream; `applyParsed` has no return between the open and
the publish that succeeds without building. I found no damaged previous lexical section that 0.13.6
refused and 0.13.7 publishes from.

**Ruling 27, for callers.** The new pairs put a caller's mistake or a refused change before the
corruption: `AnalyzerMismatch` (`SS_ERR_INVALID_ARGUMENT`) or a `.failed` outcome for a scope or a
budget, where 0.13.6 said a dictionary or list error (`SS_ERR_CORRUPT_SNAPSHOT`). A host that rebuilds
on `SS_ERR_CORRUPT_SNAPSHOT` gets that code on its next write once its own argument is right; nothing
is published either way and no error becomes a success. The C header's documented errors and the
Dart binding's mapping do not change; the order is the only change, and the changelog says it.

The damaged-section tests (748 flips, the cut and added bytes) run on the spilled path only; the
in-memory path (a fallback, and every update on Windows and wasi), whose route to the stream's error
goes through the fixed buffers' bound and `verifiedFirst`, is argued above and not tested (R4).

## 5. Byte identity by construction

**Lexical section:** the header comes from the same `PartsV4` (whose part lengths are the `used`
counters, which `SpillBytes` and `SpillSink` keep exactly as `FixedBytes` and `ByteSink` do);
`writeHeaderV4` writes a zero checksum in both; the document lengths go through the same LEB128 loop
(`Writer.varint` against the inline loop); the parts follow in the same order (dictionary, coded
lists, section 4) and section 5 through the same `sources` loop; the checksum is one XXH3-64 state, seed
0, over the header's first 80 bytes and then the payload, which is `sealV4`'s `checksum.compute`; XXH3's
streaming state gives the same digest whatever the piece boundaries. `SpillSink` joins runs that are
contiguous in memory, which changes the calls, not the bytes. **Documents section:** `planSection` is
shared by both encoders; the header is the same fields with a zero checksum; the file table is built by
the same loop into its own buffer; each record is written by `writeRecord` into a block starting at 0,
and `writeRecord` has no padding or alignment that depends on the offset; the checksum covers header
bytes 0 to 48 then the payload, as `encodeAlloc` computes it. **Where they could differ:** a length
written before its body and patched after (only the checksum is, at its fixed offset); padding (none
in either format); a piece written twice after a failed flush (prevented by zeroing `fill` first); and
the part order when copying back (fixed in code). The builder's ruling 13 tables (0 of 2,904 + 2,904 +
288 + 216 + 153 files different, and the six older-format fixtures) agree; I did not rerun them.

## 6. The tests

- **Ruling 16, nothing mapped after the release.** The success path asks inside
  `test_after_scratch_release`, which runs right after the release and before the write allocates
  again: right. But three checks are also made **after the call returned**, by `anyScratchMapped()`
  (`write_scratch_test.zig:240` after each of a hundred successful writes, `:270` after a failure that
  may come after the publish, `:306` after `SimulatedCrash`). After the release the write allocates
  (`savePointer`, the report's slices); a mapping made without an address hint can land on a released
  range, and `msync` then answers "mapped" on a correct build. The scratch ranges in these tests are a
  page or two, the size of a small allocator page. That is S6-T37's ruling 30 hazard, which that task
  removed from `write_mapping_test.zig`; the checks add nothing that the hook does not already ask (R1).
- **Descriptors** are counted by the test itself, from `/dev/fd` or `/proc/self/fd`, before and after,
  and `test_files_open` is checked: right.
- **The allocation sweep** wraps the write's allocator and reaches every allocation from it until the
  write succeeds, with `failed_with_scratch > 50` showing failures while a scratch exists. The scratch
  code's own allocations are from the page allocator (the writers' buffers, `mergeStreamedMode`'s
  working memory, `encodeStreamed`'s record block) and the sweep cannot fail them; inside the new code
  it reaches only `planSection`'s list and `encodeStreamed`'s file table. A failed buffer allocation
  falls back; a failed record block is `OutOfMemory`, an error and not a fallback (R8).
- **The kill test** (`tests/test_write_scratch.py`) kills a looping child with `SIGKILL` at six delays and
  checks the listing, that the next write succeeds and adds no stray, and, in rounds not killed inside
  the publish, byte identity with an uninterrupted run. Rounds killed inside the publish are skipped for
  the comparison because the next write takes a higher number: an honest limit, and the test still
  checks the next write succeeds and adds no name. Holes: the stray pattern (`[0-9a-f]{8,}`, at most one)
  accepts a scratch name as readily as a publish temporary, so "no scratch name was ever found" rests on
  the printed sizes, not on an assertion; nothing shows that a kill landed while a scratch was mapped;
  and on GitHub's Linux job `library_path()` is None (the workflow unsets `SEARCH_SIMPLI_LIBRARY_PATH`),
  so the test is skipped there and runs on macOS only (R9).
- **The memory test**: `ri_lifetime_max_phys_footprint` less the footprint before the twelfth call can
  only overstate that call's rise (an earlier, higher peak raises the figure), so it fails on a bad
  build and is at worst conservative on a good one: sound. 106 MiB is 90.7 x 1.16 rounded up. It is
  `skipUnless` Darwin arm64, so it cannot be what failed on GitHub's Linux runners.
- **What I would expect of the Linux failure on `b3447e86`** (which changed only that Darwin-only test):
  a Zig test, and among the new ones the after-return checks of R1, where Linux's top-down `mmap` places
  a new page in the hole a released one-page mapping left. This is from the code; the validator has the
  log.

## 7. Time and ruling 25

`Writer.varint` is correct at a flush boundary (it flushes when fewer than 5 bytes remain, and a `u32`
needs at most 5) and counts `total` as `put` does. On the scratch path the lexical bytes are written
three times (the three parts, then the assembled section, then the publish's copy) and read three times
(the parts once through their mappings, the section twice by the publish); the documents' twice
written and twice read. Possible follow-ups, none for this task:

1. **The publish takes a section as pieces** (header, lengths, the three part mappings, section 5's
   ranges), checksums them as a stream (the hash is already known) and writes them with gathered
   writes into its own temporary. That removes the assembled section's scratch file, which is where
   ruling 9's merge cost sits (43.6 MB at slice 12 term-heavy, written and read once more). Risk: a change
   to the publish's interface, not to its order of write, sync and rename.
2. **The publish links or clones the scratch instead of copying it**: Linux `linkat` through
   `/proc/self/fd` (or `O_TMPFILE`, which failed on Android in S2), macOS `fclonefileat` from the
   descriptor (APFS only; whether it accepts an unlinked source is not checked), `copy_file_range` or
   `fcopyfile` (saves the user-space copy, not the I/O). It needs the scratch's descriptor kept open, the
   file synced before the link, and a different answer on each platform; or a named scratch renamed into
   place, which gives up ruling 10 and needs a cleanup rule. It would also remove the doubled storage of
   ruling 18. Risk: the publish's atomicity and per-platform behaviour; it needs its own task and tests.
3. **The duplicate checksum** of the documents and lexical sections when the file-name sections are on
   (`validateSnapshotWithFilename` repeats `validateSnapshot`), about 92 MB hashed twice at slice 12
   (a few milliseconds, estimated).

## 8. Documents and package

The changelog entry for 0.13.7 is true where I could check it: the byte identity it lists matches the
Report's tables, the doubled storage is said with measured bytes (92.2 MB and 183.3 MB of scratch), the
changed error of ruling 27 is said with "nothing is published", and "no Dart API, C ABI, contract,
index format or answer changed". Missing: the near-full-disk failure of R2; the time figures ruling 21
asks for (it points to the task file, where the builder's final set is an over-limit stop awaiting the
validator's sets) (R7). `docs/generation-lifecycle.md` and `docs/incremental-indexing.md` state the
design, the release, the fallback and the bytes. Three corrections (R6): both, and
`docs/zig-engine-api.md`, say ruling 5's aim of 1.5 "is not reached on text with natural word
frequencies", when it is also missed on term-heavy text (1.63 at slice 12 over 2, 1.53 at 24 over 12;
only larger files, 1.04, meet it); the S6-T37 sentence that a storage read error on a mapped section
ends the process is not extended to the scratch's mappings; and the lifecycle's "one temporary of the
publish itself, made by S6-T37's publish and never a scratch file" claims more than the test shows (the
temporary is `writeAtomicFileRecorded`'s, older than S6-T37, and the test cannot tell the two names
apart). **The host's duty is unchanged**: the scratch is private, unlinked and the writer's; the rule
that a sync or backup tool stays away from a live index folder already covers the create-and-unlink.

## 9. For the consumer app

When it takes 0.13.7:

- **Free space.** During a write the app's container needs room for the new generation's lexical and
  documents sections twice: about 92 MB extra at the term-heavy slice 12, about 190 MB at the larger-file
  slice 12 (the Report's byte counts), less on natural text. On a phone close to full, a write that
  0.13.6 completed can now fail with `SS_ERR_INTERNAL` and `ss_last_error` naming `NoSpaceLeft`; the
  index is whole and the next write after space is freed succeeds (R2). Worth a check of free space, or
  a retry after freeing caches, in the app.
- **No new log line, no new report field, no API change.** A fallback to memory is silent: watch the
  write's duration and the footprint peak; a sudden return to 0.13.6's peak on a phone that is low on
  space is the sign (R5).
- **The error order** of a doubly damaged index (ruling 27): an analyzer mismatch or a refused change is
  reported before the corruption code.
- **Unchanged:** closing the handle around each write; the index in Application Support; the write off
  the thread that draws the screen.
- **Watch on the phone:** jetsam reports during writes (the gain is the footprint's, which is what
  jetsam reads); the write's time (ruling 26 is the validator's); the container's data-protection class
  (a write across a screen lock under `NSFileProtectionComplete` can end the process, as with S6-T37's
  mappings); and stray 16-digit hexadecimal names in the index folder (none expected; R3).

## Findings

**R1 (Medium; close before the merge).** `write_scratch_test.zig:240`, `:270` and `:306` ask
`anyScratchMapped()` after the write returned, after the write has allocated again; a correct build can
fail them when a new mapping lands on a released range. S6-T37's ruling 30 removed exactly this from
`write_mapping_test.zig` ("a test that can fail on a correct build is not merged"). Keep the hook's
answers (`after_release_mapped`, recorded inside `test_after_scratch_release`), and for failures before
the publish ask inside a hook too, or keep the after-return check only where nothing is allocated
after the deferred release (failures before the publish, as S6-T37's review established for its own),
saying why. Likely the cause of the Linux failure on `b3447e86`; the validator's log decides.

**R2 (Medium; the sentences close before the merge, the code may be carried by a ruling).** A scratch
that succeeds holds its bytes on disk through the publish, so on a disk with between N and N plus the
two sections free (N: what 0.13.6 needed) the publish fails with `NoSpaceLeft` where 0.13.6 succeeded,
contrary to ruling 11's "never fails because of the scratch"; also when the documents' scratch is
refused for space after the lexical one succeeded. Nothing is lost. Say it in the changelog,
`docs/generation-lifecycle.md`, `docs/incremental-indexing.md` and the Report. A code remedy (for
example: spill only when `fstatvfs` shows room for the sections twice; or on `NoSpaceLeft` from the
publish with a scratch held, rebuild in memory once and publish again) is the orchestrator's to rule.

**R3 (Low; may be carried).** If the unlink fails, `Writer.create` closes the file and leaves it named
(`write_scratch.zig:141-144`): a zero-byte file with a 16-digit hexadecimal name, two per update on such
a file system. The create-to-unlink window leaves the same name after a kill or a power loss. Delete
again after the close; and a distinct prefix for scratch names (no format is touched) would let the kill
test, `lifecycle.scan` and a host tell a scratch from a publish temporary.

**R4 (Low; may be carried).** The ruling 12 damage tests run only with the scratch on. Run the 748-flip
and cut-and-added tests once more with `apply.test_refuse_scratch = true`, to pin the in-memory route
(`FixedBytes` bound, then `verifiedFirst`) used by every fallback and on Windows and wasi.

**R5 (Low; may be carried).** A fallback is invisible to a host and costs a second merge; a refused
create (always, on Windows and wasi) costs the slice's fresh index and `planSection` twice because the
writers are made after them. Make the writers first (or test `write_scratch.supported` before choosing
the spilled mode), and consider a count of fallbacks in the report (a contract addition: the
orchestrator's call).

**R6 (Low; close before the merge, documents only).** Ruling 5's aim is described as missed only on
natural text; it is also missed on term-heavy text (1.63, 1.53) in `docs/incremental-indexing.md`,
`docs/zig-engine-api.md`, the changelog's wording around it and the Report. Extend S6-T37's "a storage
read error on a mapped section during a write ends the process" to the scratch mappings. Correct the
lifecycle's attribution of the leftover temporary and its "never a scratch file".

**R7 (Low; close before the merge).** The changelog has no time figures (ruling 21 asks for ruling 15's,
with corpora and method); fill them from the validator's deciding sets of ruling 29.

**R8 (Low; may be carried).** The allocation sweep cannot reach the scratch code's page-allocator
allocations; `encodeStreamed`'s record block (`segment_v5.zig:310`) fails the write with `OutOfMemory`
where every other scratch failure falls back. Map that failure to `ScratchUnavailable`, or say why not.

**R9 (Low; may be carried).** The kill test cannot tell a scratch name from a publish temporary, does not
show that any kill landed while a scratch was mapped, and is skipped on GitHub's Linux job; the
lifecycle document's "macOS and Linux" is macOS in practice.

### Not checked

- Nothing was built, run or measured: not the Zig suites, not the Python tests, not byte identity, not
  memory, not time, not the plants; every figure here is the builder's or is marked estimated.
- The Linux failure on `b3447e86`: its log was not read (the validator's).
- Whether `fclonefileat` accepts an unlinked source, and the other follow-ups of section 7.
- iOS and Android: no device, no measurement of footprint, PSS or cgroup charging, data protection,
  orphan reclamation, or whether the scratch's pages reach flash.
- `searchd`'s paths beyond their call of `applyParsed`; `indexFolderIncremental` was not traced to it.
- The Dart binding's source and the consumer app's code; the native libraries' bytes and
  `SOURCE-SHA256` (`check_native.sh` not run).
- `docs/process/ROLES.md`, `source_v2`, `loadPrevious` and the parts of `buildGeneration` before the merge.
