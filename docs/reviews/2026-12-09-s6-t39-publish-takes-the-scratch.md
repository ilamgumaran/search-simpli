**THE REPORT STANDS WITH CORRECTIONS.** Way (a) is the right way and its prototype does what the Report says on the path it adds (one copy of the sections on disk, the bytes written once, every generation file identical); the build should go ahead with the changes in R1 to R4, and the Report's figures and claims named in R5 to R10 are corrected here. Nothing found would lose a generation, break the durability order or delete a file the engine did not create in the build as corrected.

# Review of S6-T39's stop point: the publish takes the scratch itself (9 Dec 2026)

**What was reviewed.** Branch `task/S6-T39` at `8a40a1c6` (the Report at the stop point), in the worktree
`verify/S6-T39-review1`, against `main` at `c71d54bd`. Read whole: [the task file](../tasks/S6-T39.md)
(rulings 1 to 6 and the Report), the prototype `proto-a-named-scratch.patch` (84 lines added, 6 removed,
four files) and the builder's `zigtest-proto.log`, `zig/src/core/write_scratch.zig`,
`zig/src/core/publication.zig`, `zig/src/core/write_scratch_test.zig`, `zig/src/core/lifecycle.zig`
(lease, prune, scan), [publication and recovery](../publication-recovery.md),
[generation lifecycle](../generation-lifecycle.md). Read in part: `apply.zig` 795 to 870 (the lease, the
scratch's `defer`), 1295 to 1360 (build, publish, release, pointer), 2210 to 2247 (the fallback of the
merge), 2982 to 3060 and 3196 to 3305 (the parts and the section's assembly), 4150 to 4180 (the documents
and their fallback); `segment_v5.encodeStreamed`; `incremental_state.save` and `savePointer`;
`importer.zig` 155 to 186; `manifest.zig` 1170 to 1180 (the name check); `core.zig` 579 to 588 (the public
Zig API); `tests/test_write_scratch.py` (the patterns and the assertion of the kill rounds);
[S6-T38](../tasks/S6-T38.md) rulings 30 to 38 and "## Merge"; [its review](2026-12-09-s6-t38-spill-and-single-walk.md)
R2, R3, R9. In Zig 0.16.0's standard library: `Io/Threaded.zig` `dirRenamePreserve` (7368 to 7382),
`dirRenamePreserveLinux` (7568), `fileSyncPosix` (8518), `fileTryLock` (`flock`), the iterator's kind
mapping. The Apple SDK headers of this machine's Xcode (macOS and iOS 27.0): `sys/fcntl.h`,
`sys/clonefile.h`, `sys/stdio.h`, `sys/attr.h`. Written by the reviewer (Opus 5.5); `<scratch>` is the
builder's scratch folder (read only), `<review-scratch>` mine.

**What I ran** (section 3): `main` and the prototype built ReleaseFast in two detached worktrees of
`c71d54bd` under `<review-scratch>`, each with its own empty caches; a twelve-call series of my own (not
one of the builder's) on both libraries, on a 2 GB sparse APFS image made and attached inside
`<review-scratch>` without `sudo`, one image per run, detached and deleted after it; byte identity of
every file after every call; the space during every call; one SIGKILL during the twelfth call of each
library and the write after it. **What I only read:** everything else, including the three failing Zig
tests (from the builder's log and the test file), the time and the memory (the builder's one set: sizing,
not acceptance), the full-disk runs.

## Findings

**R1 (Medium; a change to the build).** The prototype finds the section file again **by its name** at the
publish (`dir.openFile(io, &entry.name, .{})`, then `sync`, then `renamePreserve` by name). With way (a) the
name exists for the whole build (seconds to minutes) instead of the microseconds of today's publish
temporary, so: (i) anything that removes the name meanwhile (a host that deletes unknown files, a sweep by a
writer that does not hold the lock, a sync tool) now makes the write **fail** with `FileNotFound`, where
the unlinked scratch of 0.13.7 was immune; (ii) anything that **replaces** the name meanwhile is synced
and renamed into place in its stead, after the publish validated the checksums of the mapping, not of the
file (a reader would refuse it at open, so no wrong answer, but the generation would be unreadable);
(iii) `openFile` follows a symbolic link. Recommended: record the file's identity (device and inode,
`fstat` of the creating descriptor before it is closed, or keep that descriptor open until the publish);
at the publish open the name without following links, compare the identity, `fsync` that descriptor and
rename; **when the name is gone or is another file, fall back to today's copy from the mapping**, which is
still valid (a mapping holds the file, not its name: POSIX `mmap`, "an extra reference to the file ...
not removed by a subsequent close()"). Then a vanished name costs what it costs today and never fails a
write. About 25 lines.

**R2 (Medium; a change to the build).** The sweep must also leave alone **every name the current
`MANIFEST` binds**. `manifest.zig` accepts any safe file name (1176 to 1179 refuse only an empty name, `/`,
`\`, NUL and line breaks), and the public Zig API publishes a caller's own manifest bytes
(`core.zig` 588, `lifecycle.publishSerialized`): a caller that names a section `ss-tmp-<16 hex>.part`
publishes a generation whose file the next write's sweep would unlink (the write then reports
`missing_section` and indexes everything again). The engine's own writers always use canonical names
(`importer.zig` 159 to 175, `apply.zig`), so this needs a caller outside them, but it is a generation lost by
the engine's own hand. The write reads `MANIFEST` under the lease already (`apply.zig` 821 and 824): skip
its names. (Refusing the shape in `manifest.decode` would change what a manifest may hold, a format
question; not recommended here.)

**R3 (Medium; documents and changelog).** A named section file of up to the two large sections now exists
in the index folder for the whole build. What a host must be told, and today's documents do not say: the
index folder must **never be in iCloud Drive or any synced or backed-up-while-writing folder** (the
documents say "a sync or backup tool must be pointed away from a live index folder" and "not ... a network
share", `generation-lifecycle.md` 89; they do not name iCloud Drive, and a family app could be tempted to
put an index beside the documents it indexes). In such a folder the named file would be uploaded while it
is written, a conflict copy (`... 2.part` style names) would not match the sweep's shape and would stay
forever, and a delete arriving from another device follows the item, which by then may carry a canonical
name. Also: never delete `ss-tmp-<16 hex>.part` while a write may run (with R1 built, the write then falls
back to the copy instead of failing; without R1 it fails); a folder's byte count during a write now
includes these files. The example app keeps its index under the application support directory
(`bindings/dart/search_simpli/example/lib/main.dart` 76), which iOS includes in device backups unless the
app excludes it: a backup taken during a write may hold a named temporary, which the next write after a
restore sweeps.

**R4 (Low; a change to the build).** The prototype's `Scratch.release` unmaps the named ranges **without
setting `unmapped`**, so `test_after_release` never runs for them: S6-T38 ruling 31's check "nothing is
mapped, asked at the release itself" is silently skipped for both sections. This, not a name, is why
`write_scratch_test.zig` "ruling 10: a write whose scratch is made, written and mapped and then fails at
the publish..." fails (line 328, `scratch_release_calls` expected 1, found 0, in `zigtest-proto.log`), and
the first failing test ("rulings 10 and 16") fails first on the same count (its line 258) before it would
fail on the stray names. Set `unmapped = true` for a named range; then the second test passes unchanged and
only the tests about names are rewritten.

**R5 (Low; the Report corrected).** Of the three failing Zig tests, only "ruling 36: every scratch file is
made in the index folder..." fails because a file keeps its name (388: 6 strays where 5: the lexical
section's named file is still there when the documents' file is made). See R4 for the other two. The claim
"the three failures are the three tests that assert a scratch file has no name" is true of one of them.

**R6 (Low; the Report corrected).** "A kill during the build leaves up to two named files together of the
size of the two large sections (190 MB to 380 MB in these series)": 190 to 380 MB is today's peak (twice
the sections). The two large sections are 92.2 MB (term-heavy, call 12) and 190 MB (larger files, 89.0 and
100.9). My kill (section 4) left two names, 21.5 MB together, at that moment of the call. Also "the existing
kill test passes on the prototype" is no evidence about the new state: the test asserts at most one stray
(`tests/test_write_scratch.py` 162), so its six rounds simply did not land while both named files existed;
my targeted kill did (two names), and that test would have failed.

**R7 (Low; the Report's ruling 1 corrected).** (i) The prune runs **inside** the publish's call
(`lifecycle.zig` 357 to 360, from `apply.zig` 1319), so **before** the scratch is released (1323) and before
`INDEX-STATE.json` (1331); the table lists it last. (ii) `finish` maps the file and **then** closes the
descriptor (its `defer w.deinit()` runs after `mapReadOnly`, `write_scratch.zig` 250 and 262); "the
descriptor closed before" is the wrong order (the module comment at 18 to 19 says the same wrong thing; a
mapping needs an open descriptor). (iii) A state is missing: on macOS and iOS `renamePreserve` is **a hard
link and then an unlink of the old name, whose failure is ignored** (Zig `dirRenamePreserve`,
`Io/Threaded.zig` 7376 to 7382; only Linux uses `renameat2` with `RENAME_NOREPLACE`). A kill between the
two, or a failed unlink, leaves the temporary's name as a **second link to the published section file**.
That is today's behaviour too; under (a) it matters for the sweep (section 4): the sweep may unlink such a
name and must never open, truncate or write what it removes.

**R8 (Low; the Report corrected).** "The lexical section is written twice because its header, which comes
first, holds the parts' lengths" is half the reason. The three parts (dictionary, coded lists, positions)
are produced **interleaved**, term by term, so the offset of the second and third is not known until the
merge ends; a header written last with `pwrite` (it is already fixed size, `header_length_v3`, and its
checksum is already written last) would fix only the header. Writing the section once needs the parts at
offsets known in advance (a format with per-part offsets and room, or the parts in their own files: a format
change) or a second pass that measures first (a second walk of the previous lexical section, which S6-T38
removed). What it would save: the parts' bytes once more, 39.2 MB and 80.0 MB of the 136.7 and 270.5 MB the
prototype writes at call 12 (the builder's figures), about 29 % of the bytes written; it would not lower the
peak space (each part is freed as it is copied). Not worth a format change now.

**R9 (Low; a way the Report missed, considered and not recommended).** The final name is known before the
bytes: the generation is chosen at `apply.zig` 1300, before the build at 1306. The sections could be
created `exclusive` directly as `documents-N.hybseg` and `lexical-N.hyblex`, with no rename and no new name
shape; a kill would leave canonical orphans, which numbering already steps over and `keep_generations`
already prunes. Not recommended: it puts partial bytes under a canonical name, which ends "every writer
writes a section to a new name and links it" (`generation-lifecycle.md` 83) and adds a crash state to
`publication-recovery.md`'s matrix; and a kill that leaves both names makes the prune count a never-published
generation as complete and keep it instead of the real previous one (`lifecycle.zig` 264 to 282; today only
a kill after both renames does that). The hybrid (unlinked where the file can be linked later) works only
on Linux outside Android's app storage, as the Report says.

**R10 (Low; existing, not this task's).** No engine code uses `F_FULLFSYNC` or `F_BARRIERFSYNC` (searched:
only a comment, `publication.zig` 205 to 209); Apple's `fsync(2)` says it does not make the drive write its
cache and points to `F_FULLFSYNC`. The comment's reason, "macOS is a development host here, the target is
Linux/Android", is out of date: the consumer app runs on iPhones. Way (a) keeps exactly today's strength
(the same `fsync` on the same file before the same rename). Whether the phone needs more is a task of its
own; the changelog should not claim more than `fsync`.

**R11 (Low; the build's tests).** Every temporary must take the new shape, the three merge parts included
(they have a name between their create and their unlink, and a kill or a failed unlink leaves it: S6-T38's
R3), so that no build after this one ever makes a bare 16-hexadecimal-digit name, and every leftover of
this engine is swept. The Report lists the publish's, the section files' and `INDEX-STATE.json`'s, not the
parts'.

## 1. Ruling 1's table against the code

Row by row (lines at `c71d54bd`):

| Report row | the code | verdict |
| --- | --- | --- |
| lease | `apply.zig` 806 (`tryAcquireWriter`, `flock` exclusive non-blocking, `lifecycle.zig` 363 to 370), released by the `defer` at 807 | right; it covers every step, the prune and the pointer included; the fresh build takes the same lease (806 runs for any `dir`); `import-json` and `init-demo` take it in `publishSerialized*` (`lifecycle.zig` 324, 380, 626) |
| 1 to 3, the parts | `Writer.create` at 3047, 3049, 3053; unlinked at `write_scratch.zig` 157; written by `writeOut` 203 | right |
| 4, the lexical section's file | created 3232, written 3236 to 3274, sealed 257, mapped 262, kept | right, but the descriptor closes after the mapping (R7 ii) |
| 5, the documents' file | `segment_v5.zig` 296 to 319, `finish(48, true)` | right |
| 6, 7, the publish's copies | `publication.zig` 151 and 153 through `writeAtomicFileRecorded` 313 to 352: temp `exclusive` 326, write 337, `sync` 338, note, close, `renamePreserve` 346, note | right; missing the macOS and iOS link-then-unlink (R7 iii) |
| 8, the other sections | 155 to 177, from memory | right |
| directory sync, `MANIFEST`, directory sync | 179, 180 (replacing rename 344), 185 | right |
| 10, `INDEX-STATE.json` | `apply.zig` 1331, `incremental_state.zig` 931 | right |
| prune | `lifecycle.zig` 358 to 360, inside the publish's call | **out of order** in the table (R7 i); it also syncs the directory once more (290), not recorded |
| the scratch's release | `apply.zig` 1323 after the publish and the prune; the `defer` at 852 | right |
| the fallback | `apply.zig` 2225 to 2232 (the merge), 4164 to 4169 (the documents); not for the publish | right |

Nothing else creates a file in the index folder during a write. The order of creates, writes, syncs and
renames is right, and the lease is held over all of it.

## 2. The prototype, line by line

The patch adds `Writer.createNamed` (no unlink), `Named` slots in `Scratch` (`pending`, `renamed`), a
`takeNamed` lookup by pointer and length, a thread-local `active` scratch (a prototype shortcut; the Report
says a build passes it as a parameter, and it should), the branch in `writeAtomicFileRecorded` (only when
`replace_existing` is false: `MANIFEST` and `INDEX-STATE.json` never take it), an unlink of a pending name
in `Scratch.release`, and an unlink in `Writer.deinit` of a named file not handed over.

**(i) Durability order.** The section's bytes reach the file only through `write` and one positional
`pwrite` of the checksum (`writeOut` 203, `finish` 257), never through a mapping: the mapping is made
afterwards, `PROT_READ` and `MAP_PRIVATE` (`snapshot_open.mapReadOnly`), and nothing writes through it. So
there are no dirty mapped pages and **no `msync` is needed on any platform**; the dirty pages are the page
cache's, and `fsync` on any descriptor of the file flushes them: Linux `fsync(2)` "all modified in-core
data of ... the file referred to by the file descriptor", and it does not require a descriptor open for
writing (only System V did, "forbidden by POSIX", same page). The prototype's `fsync` is on a **read-only
descriptor** opened by name (`openFile` defaults to read-only); that it succeeds on macOS APFS is shown by
the prototype's runs (the write fails otherwise), and Apple's `fsync(2)` names only "not a valid
descriptor" for `EBADF`. The order stays: the section's `fsync`, its rename, the directory's `fsync` after
both renames, `MANIFEST` last; the `Recorder` notes `file_sync` and `rename` in the same places. On macOS
and iOS it is plain `fsync`, as today (R10). R1's version (the creating descriptor, or one checked to be
the same file) keeps all of this.

**(ii) The mapping across the rename.** After the rename **nothing reads the mapping**: the publish checks
every section against the manifest first (`publication.zig` 135 to 144, before any rename), then writes the
other sections from memory; `apply.zig` 1320 to 1323 releases the mappings and says the bytes are not read
again. Were they read, it would be defined: a mapping holds the file, not its name (POSIX `mmap`, quoted in
R1), on macOS and iOS a link and an unlink, on Linux and Android a `renameat2`, none of which changes the
file. The mapping is unmapped by `release` after the prune, which never touches the new generation's names.

**(iii) Failure paths.** At each step:

| where | a returned failure leaves | a kill leaves |
| --- | --- | --- |
| `createNamed` refused or its buffer not allocated | nothing (the name is unlinked at once on the buffer failure); fallback | an empty name |
| a write, the seal or the map refused | the `defer section.deinit()` unlinks the name (`handed` false); fallback | the name with part of the section, not synced |
| after `finish`, any later error of the build | the `defer` at 852 runs `release`, which unlinks every `pending` name | both names, the documents' partial (measured, section 4) |
| the publish's checks fail | `release` unlinks both | as above |
| the open, `fsync` or rename of the documents fail | the name stays `pending`; `release` unlinks it | as above |
| documents renamed, the lexical step fails | the publish's `errdefer` (152) unlinks `documents-N.hybseg`; `release` unlinks the lexical name | `documents-N.hybseg` (an orphan, as today) and the lexical name |
| later sections, the first directory sync | the `errdefer`s unlink every canonical name made | canonical orphans, as today ("after only document file", "two safe orphans"); on macOS and iOS possibly a second link to one of them (R7 iii) |
| after the `MANIFEST` rename | nothing removed (`manifest_visible`) | the new generation |

Every error path removes the named files; I found none that leaves one. A **failure** cannot leave a
renamed section whose manifest never appears (the `errdefer`s); a **kill** can, which is today's state and
is in `publication-recovery.md`'s matrix. What is new and must be added there: the named temporaries,
their size, and that the next write sweeps them.

**(iv) The fallback.** Taken exactly where it was: a create, a write, the seal or the map refused, in
either section, falls back to memory (`createMode` maps every failure of the create to
`ScratchUnavailable` as before; the unlink of a named file is best effort and returns nothing). The
suite's refusal tests (`write_scratch_test.zig` 111 and 163, every combination) pass on the prototype
(the log). No new fallback is taken and none is lost; the publish still does not fall back (R1 adds one
case: the name gone).

**(v) The three failing tests.** Not only the tests about names: R4 and R5.

## 3. Rerun, small

Built `main` and the prototype, ReleaseFast, each in its own detached worktree of `c71d54bd` under
`<review-scratch>` with its own empty caches (`zig build lib -Doptimize=ReleaseFast --cache-dir ...
--global-cache-dir ...`; the prototype is the builder's patch applied with `git apply`). One series of my
own, not the builder's: twelve calls of `ss_apply_changes` with `keep_generations` 2, each adding 2,000
files of 1 to 3 KB whose words are drawn with Zipf weights from 30,000 syllable words (seed 23), so text
with natural word frequencies (the series the Report did not run). One Python child per library, on its
own 2 GB sparse APFS image attached inside `<review-scratch>` without `sudo`, detached and deleted after
the run. Load at the start 16.09 13.61 9.78 (other agents' work); these are counts of bytes, not times.

**Byte identity.** The sha-256 of **every** regular file in the index folder after every call
(`WRITER.LOCK` aside): the newest generation, the one `keep_generations` retains, `MANIFEST` and
`INDEX-STATE.json`: **139 files compared over the twelve calls, 0 different**; the same names after each
call.

**The space during the twelfth call.** A sampler thread in the child, every 2 ms, read `statvfs` of the
image's volume: allocated blocks, so the blocks of an unlinked file count until it is closed and unmapped
(they are not in a listing); the same sampler listed the folder and summed the sizes of the names that are
not a generation's. "Over before": the peak less the used space before the call (the free space the call
needs); "over after": less the space after it (the prune has run).

| call 12 | peak over before | peak over after | largest sum of named non-generation files during the call |
| --- | --- | --- | --- |
| `main` | 133.5 MB | 122.0 MB | 48.6 MB (one name: the publish's temporary of the documents section) |
| prototype (a) | **69.4 MB** | 57.9 MB | 64.1 MB (two names: the documents and lexical sections, 48,557,003 and 15,540,689 bytes) |

The difference, 64.1 MB, is the two large sections exactly; the prototype needs the generation once (69.4
MB: the two sections and about 5 MB of source, state and profile), `main` 1.92 times. Calls 2 to 11 show
the same pattern (`main` 22.5 to 122.5 MB, the prototype 11.7 to 63.7 MB). This agrees with the builder's
1.00 and about 2 times on two other series. A bound for a build's documents: the peak is the generation
once only while the documents section is at least as large as the lexical section's largest part; during
the lexical section's assembly the parts not yet copied and the section so far are on disk together
(`apply.zig` 3244 to 3261). Not measured on a corpus where that differs.

**A kill.** One SIGKILL per library during the twelfth call, sent by the parent when it saw, listing the
folder every millisecond, as many non-generation names over 1 MB as that library can hold (two for the
prototype, one for `main`); then the folder was listed, a thirteenth call run in a new child, and the
folder listed again. One kill each: illustrative, not a rate.

| library | killed | left | after the next write |
| --- | --- | --- | --- |
| prototype | 4.66 s into the call, both named sections present | two 16-hex names, 5,996,287 bytes (part of the documents) and 15,540,689 (the whole lexical section): 21.5 MB | both still there (the prototype has no sweep); the write succeeded and published generation 12 |
| `main` | 7.10 s in, inside the publish | one 16-hex name, 48,557,003 bytes (the whole documents section) | still there (nothing removes it today); the write succeeded |

Not rerun: the time (the builder's one set of seven interleaved runs is sizing, not acceptance), the
memory, the full-disk images, the Zig suite (read from the builder's log).

## 4. The leftovers and the sweep

**(i) The shape against every name in the folder.** The names the engine and its documents put in an index
folder: `MANIFEST`, `WRITER.LOCK`, `INDEX-STATE.json` (`lifecycle.zig` 7, `publication.zig` 9,
`incremental_state`); the seven section kinds, `documents-N.hybseg`, `lexical-N.hyblex`,
`source-N.hybsrc`, `filenames-N.hybseg`, `filename-lexical-N.hyblex`, `state-N.hybstate`,
`profile-N.hybprf` (`lifecycle.zig` 57 to 130); the temporaries and scratch names of 0.13.7 and earlier,
16 lowercase hexadecimal digits from `std.fmt.hex` (`write_scratch.zig` 150, `publication.zig` 324); before
S1-T3, `Dir.createFileAtomic`'s temporaries (its own random names, not of this shape). The scan's classes
(`lifecycle.zig` 434 to 495) go by these and by the suffixes `.hybseg`, `.hyblex`, `.hybsrc`; `.part` is none
of them, so the new names count in `unknown_files` and are never taken for a section. What a platform or a
tool adds beside them: `.DS_Store`, AppleDouble `._<name>` on a non-Apple volume, iCloud's `.<name>.icloud`
placeholders, a sync tool's conflict copies; none matches `^ss-tmp-[0-9a-f]{16}\.part$` tested on the whole
name, byte for byte, lowercase only (on a case-insensitive volume only a name the listing returns in lower
case is taken, and it is unlinked as returned). The documents tell a host to put nothing in the folder; a
host that names a file of exactly this shape loses it, which the documents must say. One more name the
sweep must spare: any name the current `MANIFEST` binds (R2).

**(ii) A concurrent writer.** Every writer in the engine takes the lease before it writes anything:
`applyParsed` for updates and fresh builds alike (806), `publishSerialized*` for `import-json` and
`init-demo`; `publication.publish` without a lease is reached only from tests and from `publishSerialized`
(the public Zig API exposes only that one, `core.zig` 588). A writer that ignores the lease, or a second
machine on a file system where `flock` does not hold between clients (some network and FUSE mounts), can
have its in-flight temporary unlinked by another writer's sweep. What it then sees: its rename (Linux) or
link (macOS, iOS) fails with `FileNotFound`, the `errdefer`s remove what it had linked, and it reports an
error; its file's blocks are freed when it unmaps them. No generation is lost and no published file is
touched, because a temporary name is never a name a manifest uses (R2 makes that hold for any manifest),
and on macOS and iOS a temporary name that is a second link to a published file (R7 iii) only loses that
link. Two smaller effects: a swept `INDEX-STATE.json` temporary makes that writer report an error after its
`MANIFEST` moved (the stale pointer is the documented case, `publication-recovery.md` 18); and with R1 a
swept section name costs that writer a copy instead of a failure. **The shared iCloud Drive case:** the
documents rule it out only implicitly (R3). If an index lived there, two devices would already overwrite
each other's `MANIFEST` and prune each other's files (no lock crosses devices), so the index is unsupported
there with or without (a); what (a) adds is a large named file per write, uploaded and possibly
conflict-copied under a name the sweep does not take. Say it in the documents.

**(iii) What the sweep's code must check.** Open the folder for iteration (`openDir(".", .{ .iterate =
true })`, as the prune does at `lifecycle.zig` 198); for each entry: the whole name byte for byte against
the shape (no prefix test, no case folding); the entry's kind is a regular file (`.file`); for `.unknown`
(file systems that do not fill `d_type`; Zig's iterator does not look further) `fstatat` with
`AT_SYMLINK_NOFOLLOW`, else skip; not a name the current `MANIFEST` binds; then `unlinkat` without
`AT_REMOVEDIR` (a directory of that name is refused by the kind test, and would be by `unlinkat` too).
Never open, read, truncate or write a candidate (it may be a second link to a published file, R7 iii); no
recursion; no following of a link (a link of that name is skipped: unlinking it would remove a name the
engine did not make); a failed unlink is counted and ignored; the sweep fails no write. A directory sync
after it is not needed for correctness.

**(iv) What a kill leaves under (a), and when it goes.** During the build: up to two named files, the
lexical section's (complete or partial) and the documents' (partial or complete), together at most the two
large sections (92.2 MB and 190 MB at call 12 in the builder's series, 64.1 MB in mine; 21.5 MB measured at
my one kill); during the publish: at most one named section not yet renamed, or one publish temporary,
plus canonical orphans as today. Today (0.13.7): nothing during the build, at most one temporary of up to a
section during the publish, which nothing ever removes (48.6 MB left at my kill). With the sweep every such
name goes at the next write, before that write needs the space; today's leftover never goes. The next write
is soon enough: the space comes back exactly when a write needs it, and in between it costs only other
apps' space. An open must not remove (readers hold no lease, and a write of another process may be running);
a report of leftovers at open would add a field to a contract, which ruling 5 forbids. The host can list
the folder itself: in the consumer app, which writes in-process, a name of this shape while none of its
writes runs is a leftover it may delete (say so in the documents).

**(v) The older bare 16-hexadecimal-digit names.** Leave them; I agree. They cannot be told from a host's
file by name, size or age; the engine has never removed a name it did not make by a rule it controls; and
R11 makes sure the engine never makes such a name again, so their number can only fall (when a host deletes
them). The rule the documents give a host (exactly 16 lowercase hexadecimal digits, no extension, while no
write runs) is the host's to apply.

**(vi) `unknown_files` and a host that deletes.** `lifecycle.scan` counts each `ss-tmp-...part` name as one
unknown file while a write runs and after a kill; nothing else changes (and `scan` has no caller outside
the tests, `generation-lifecycle.md` 37). The documents never tell a host it may delete unknown files
("Why scanning does not delete"; "never let anything rewrite, truncate, restore or sync an index's files ...
while a write is running"); the consumer app is not in this repository, so whether it deletes is not known
here. A host that deletes unknown files during a write would, with the prototype, now make the write fail
(the named file is gone at the publish); with R1, cost one copy and nothing else.

## 5. The ways not chosen

Checked where I could:

- **macOS and iOS have no way to name an unlinked file**: neither SDK's `sys/fcntl.h` defines `O_TMPFILE`
  or `AT_EMPTY_PATH` (the `AT_` flags are `EACCESS`, `SYMLINK_NOFOLLOW`, `SYMLINK_FOLLOW`, `REMOVEDIR`,
  `REALDEV`, `FDONLY`, `SYMLINK_NOFOLLOW_ANY`, `RESOLVE_BENEATH`, `NODELETEBUSY`, `UNIQUE`). The Report's
  "from memory" cell stands, now from the headers.
- **Linux**: `open(2)` (man7.org): `O_TMPFILE` since 3.11, linked by `linkat(fd, "", AT_FDCWD, path,
  AT_EMPTY_PATH)` unless `O_EXCL`; ext2, ext3, ext4, UDF, Minix, tmpfs, then XFS 3.15, Btrfs and F2FS 3.16,
  ubifs 4.9. `link(2)`: `AT_EMPTY_PATH` needs `CAP_DAC_READ_SEARCH`; `/proc/self/fd/N` with
  `AT_SYMLINK_FOLLOW` instead; linking "will generally not work if the file has a link count of zero (files
  created with `O_TMPFILE` and without `O_EXCL` are an exception)", and `ENOENT` for a deleted file through
  `/proc/self/fd`. So the Report's "only a file made by `O_TMPFILE` can be linked" is right, now from the
  manual.
- **Android**: the note in `publication.zig` 288 to 302 is about `O_TMPFILE`, denied by the app's SELinux
  policy in its private directory on an API 34 emulator (S1-T2), not about hard links; the task's wording
  ("a restriction on hard links") is loose. The engine's no-replace rename on Android is `renameat2`, not a
  link. On macOS and iOS it **is** a link (R7 iii).
- **`fclonefileat`** takes the source as a descriptor (`clonefile(2)` on manpagez.com; the SDK header,
  iOS 10 and macOS 10.12 on), so an unlinked scratch can be its source; "not all volumes support
  clonefile()", tested by `VOL_CAP_INT_CLONE`. Right as stated; a clone saves the second write and the
  space but needs (a)'s rename anyway and a copy elsewhere.
- **Also there:** `renamex_np` and `renameatx_np` with `RENAME_EXCL` (`sys/stdio.h` 37; volume capability
  `VOL_CAP_INT_RENAME_EXCL`, `sys/attr.h` 397) would give macOS and iOS a one-step no-replace rename
  without the transient second link; Zig does not use it. Not needed for (a); worth a line in the build's
  notes.
- **Writing under the final name** (R9) and **writing the lexical section once** (R8): considered above.

No better way than (a) for every platform that has a scratch.

## 6. What the build must hold to, and the tests I would require

Ruling 5's limits: **already shown by the prototype** (and by my rerun): byte identity (144 files by the
builder on two series, 139 by me on a third, 0 different); the fallback's refusal tests pass; the space
1.00 times; no format, C function or contract touched (the patch touches none). **Only a build can show:**
the publication order on the new path (no `Recorder` test runs it); the recovery states with the sweep;
the 42 damage cases (run apart and compared with `main`'s); the memory rise against `main` within the
spread of three runs (the builder's three runs were at a load of 6 to 12); the time by S6-T38's rulings 26
and 29, pooled as well.

Tests I would require:

1. **`Recorder` through a write.** A test-build hook that hands a `Recorder` to the publish of an update
   with a scratch; assert `file_sync, rename documents-N, file_sync, rename lexical-N, ..., dir_sync,
   file_sync, rename MANIFEST, dir_sync`, and have the `file_sync` entry carry the temporary's name so the
   test shows the synced file is the renamed one. Plants: the sync after the rename, the sync removed.
2. **Kill rounds at each new step**, in the style of `tests/test_write_scratch.py` but placed, not timed:
   a test-build hook (or an environment-gated pause in a test library) at the lexical file's creation,
   during its assembly, after the documents' seal, between the documents' sync and rename, after the
   documents' rename, after the lexical rename, after the directory sync; at each, SIGKILL, list (only
   canonical names and the new shape; at most two of the new shape), then the next write succeeds, leaves
   no name of the new shape, and its files equal an uninterrupted run's. Rewrite the `TEMPORARY` pattern and
   the "at most one" assertion (R6).
3. **The sweep's refusals**, each planted before a write: a regular file of the shape (goes); a directory of
   that name, a symbolic link of that name (to a file outside the folder, which must keep its bytes), a bare
   16-digit name, `SS-TMP-...PART`, `ss-tmp-` with 15 and 17 digits, an upper-case digit, `.part` missing,
   `.partx`, a `._` prefix (all stay); a name of the shape that is a hard link to a canonical file (the
   canonical file keeps its bytes); a `MANIFEST` naming a section `ss-tmp-<16 hex>.part` through
   `publishSerialized` (stays, R2); an unlink refused (a folder made read-only between the listing and the
   unlink, or a seam: the write succeeds and counts it).
4. **R1's fallback**: the named file deleted, and replaced by another file, between the build and the
   publish (a test-build hook at `test_before_publish`): the write succeeds with the same bytes as `main`.
5. **The release hook** (R4): the rewritten "rulings 10 and 16" and "ruling 36" tests, the "ruling 10" test
   unchanged; and the refusals of create, write, seal and map leave no name of the new shape.
6. **A full folder.** Without `sudo` a real full disk is possible on macOS only (a small sparse image made
   and attached by the user, as the builder and I did); it needs `hdiutil` and takes seconds: an opt-in
   Python test, skipped elsewhere. On GitHub's Linux runner mounting a small file system needs privilege or
   an unprivileged user namespace, which recent Ubuntu restricts; `RLIMIT_FSIZE` gives `EFBIG`, not
   `ENOSPC`. So for CI **a fake is the honest choice**: the existing `test_refuse` seams for the scratch, a
   new seam that refuses the named file's `fsync` or rename with `NoSpaceLeft` (the write fails, nothing is
   published, no name of the new shape remains), and a test-only count of the bytes the write holds in the
   folder at once (named and unlinked files), asserted at most the generation plus the lexical parts.

## 7. Recommendation

**Build (a) with changes:** R1 (identity checked at the publish, copy from the mapping when the name is gone
or is another file), R2 (the sweep spares the current `MANIFEST`'s names), R4 (the release hook), R11 (every
temporary, the merge parts included, takes the new shape), the sweep exactly as in section 4 (iii), the
section file passed to the publish as a parameter (no thread-local), and the tests of section 6. Leave the
older bare names. Keep R8 and R10 for later tasks.

**What the changelog must tell a host (the consumer app):** a write over an existing index needs free space
for its new generation once again, as 0.13.6 did (no longer twice, as 0.13.7); the large sections are now
written once. While a write runs, the index folder holds up to two files named `ss-tmp-<16 hexadecimal
digits>.part` of up to the size of the new documents and lexical sections; never delete, move or sync them
while a write may run. A kill or a power loss can leave such files; the next write removes every name of
exactly that shape (lowercase, whole name, regular files only), so a host must never give a file of its own
such a name, and a host that writes in-process may also delete them itself whenever none of its writes runs.
Names of exactly 16 hexadecimal digits left by 0.13.7 and earlier are not removed by the engine; a host may
delete them while no write runs. Keep the index folder out of iCloud Drive and any folder a sync or backup
tool works on while a write runs. Durability is unchanged (`fsync` before each rename, the directory synced,
`MANIFEST` last; on Apple platforms `fsync` does not force the drive's cache, as before).

## Not checked

- The time and the memory of the prototype (the builder's one set; not rerun); the Zig suite (read from the
  builder's log, not rerun); the 42 damage cases; the Python kill test against the prototype (my one kill
  per library is not that test).
- Linux, Android, iOS: nothing run. The `fsync` on a read-only descriptor is shown on macOS APFS only; on
  Linux it is from the manual. Whether an Android app's SELinux policy allows anything (a) uses that today's
  publish does not: (a) uses only calls today's publish uses (an `exclusive` create, `fsync`, `renameat2`),
  argued, not run.
- The term-heavy and larger-files series (the builder's); the full-disk images (the builder's; not rerun).
- The consumer app's code (not in this repository): whether it deletes unknown files, where its index lives
  on the phone, whether it excludes the folder from backups.
- iCloud Drive's behaviour with a named temporary, a conflict copy, and a remote delete of a renamed item:
  from how the service is described, not tested.
- `renamex_np` with `RENAME_EXCL`: from the SDK header only, not called.
