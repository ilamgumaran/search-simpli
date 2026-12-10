**MAY MERGE WITH FOLLOW-UPS.** The code does what ruling 1 asked: for the two section files of a write over an existing index, a file put at the temporary's name at any point up to the rename is never published (the write's own bytes are, byte for byte), a deletion there fails the write cleanly, and the durability order, the format and every byte written are unchanged. **Before the merge (words only):** the header, the Dart comment, the changelog and `generation-lifecycle.md` say this of every `ss-tmp-*.part` name, and it is false for the engine's other temporaries of that shape, the `MANIFEST`'s among them (R1: my RV-T3, write success then `BadMagic`); the header is inside the source digest, so its correction either rebuilds the natives now or waits for the next rebuild, the orchestrator's choice. **May follow:** R1's code for the publish's own temporaries, R2's sentence, the tests of R3 and R4 (the inode half and the real `fsync` are pinned by no test: my plants A, B and J survived), R5 to R7.

# Review of S6-T41's build: the swap window of the named sections (10 Dec 2026)

**What was reviewed.** Branch `verify/S6-T41-review1`, made from the builder's head `fdf2601f` on
`task/S6-T41`, against `main` at `7cec7d9a`. Read whole: [the task file](../tasks/S6-T41.md) (rulings 1 to 11,
the Report); [the review of S6-T39's build](2026-12-09-s6-t39-the-build.md) and S6-T39's rulings 23 to 28 and
Merge section; `docs/publication-recovery.md` and `docs/generation-lifecycle.md` (the changed paragraphs and the
recovery matrix); `docs/process/ROLES.md`; `git diff origin/main HEAD -- zig bindings docs/generation-lifecycle.md
docs/publication-recovery.md`; `zig/src/core/publication.zig` and `write_scratch.zig` whole; every new or changed
test of `named_scratch_test.zig`. Around it: the sweep and the lease (`lifecycle.zig` 385 to 456), the write's
lease, publish and release (`apply.zig` 800 to 812, 1300 to 1330), the open's checks (`snapshot_open.zig` 154 to
200, `manifest.zig` 636 to 662, `engine.zig` `openWith`), `generation_alloc.requireAboveFloor`, the stage line
(`apply.zig` 636 to 746). In Zig 0.16.0's standard library: `Io/Dir.zig` `renamePreserve` (1133),
`Io/Threaded.zig` `dirRenamePreserve` (7368: Windows its own, Linux `renameat2(RENAME_NOREPLACE)`, every other
system a hard link without following links and then an unlink whose failure is ignored) and
`dirRenamePreserveLinux` (7568: `EINVAL` is `errnoBug`). Written by the reviewer (Opus 5.5); `<review-scratch>`
is my scratch folder outside the repository.

**What I ran** (macOS on APFS, Debug, one detached worktree of `fdf2601f` under `<review-scratch>` with its own
cache folders, through the machine's gate for heavy runs; removed at the end). The scratch tree's `build.zig` got
one extra step that runs the core module's tests with a name filter, and its `publication.zig` one test-only hook
in `writeAtomicFileRecorded` (after the publish's own temporary is synced and closed, before its rename), both for
throwaway tests only. Each plant run: the filters `S6-T41`, `S6-T39`, `S6-T38`, `RV-T1` and `publish` (every test
of `named_scratch_test.zig` and `write_scratch_test.zig`, the publication tests, my RV-T1 and RV-T3; 45 tests). Not run: the whole
suites, the Python suite, ReleaseFast, `test-abi`, `check_native.sh`, the byte-identity series, timing, memory
(the validator's, and the task's).

- **NONE:** 45 of 45 tests passed (the filters above). RV-T2 and RV-T4 ran in runs of their own on the unplanted tree.
- **Throwaway tests** (in the scratch tree only, never committed):
  - **RV-T1:** at `checked`, the temporary replaced (rename-over) by a file of 0xAB bytes **of exactly the
    section's size** and another inode, for the documents and the lexical section: the write succeeds and the
    folder's listing (every file's size and SHA-256) equals the write with no scratch; a reader opens generation 3.
    Passed: the inode half of the identity works.
  - **RV-T2:** at the lexical section's `synced` point (after the documents section's check after its rename),
    `documents-3.hybseg` replaced by a same-size file: **the write reports success** (generation 3), a reader's open
    fails `InvalidDocumentSection`, the next write fails `DocumentSectionChecksumMismatch`.
  - **RV-T3:** with the scratch-only hook in `writeAtomicFileRecorded`, the temporary of `MANIFEST` replaced by a
    same-size file after its sync and before its rename: **the write reports success** (generation 3), a reader's
    open fails `BadMagic`, the next write fails `BadMagic`.
  - **RV-T4:** in a forked child, at `checked`, the write's own temporary (same inode) truncated to 0 bytes
    through its name: the child printed that it truncated, the write returned (exit 3), a reader in the parent
    opened generation 3 (whose checksums the open verifies), no temporary left. macOS only.
- **Five plants of my own**, each alone (table below).
- `nm` on the branch's macOS library (no `test_*` symbol), `cmp` of the example app's Android library with
  `native/android-arm64` (equal), the stamp `bea3499c…` read.

## The deciding questions

### 1. Is the window closed, or only narrowed?

**Narrowed for the two named section files, to what no engine can close; not closed for the publish's own
temporaries, which carry the same name shape (R1).**

One section's life in a write over an existing index (`publication.zig` 365 to 389; `write_scratch.zig` 252 to
403), with another process with write access to the folder acting in each gap:

- **create** `ss-tmp-<16 hex>.part`, `O_CREAT|O_EXCL`, read and write (`write_scratch.zig` 264); the
  descriptor is held to the release;
- **write** the section, the checksum last (positional), **map** it read-only and private, `fstat` the
  descriptor for the inode, the size is the bytes written (`write_scratch.zig` 375 to 403);
- the publish **validates the mapping** like any byte string (`publication.zig` 153 to 157: sizes, header
  checksums against the manifest);
- **sync** the held descriptor (`syncFileNoted`, 360 to 363, 368);
- **check** the name: `fstatat` without following links, a regular file of the held inode and size (`holdsFile`,
  352 to 355; 372); on a mismatch return to the copy from the mapping (`writeSectionRecorded` 343 to 348);
- **rename** without replacing (374): Linux and Android `renameat2(RENAME_NOREPLACE)`; macOS and iOS
  `linkat` (no link following) then `unlinkat` of the old name, its failure ignored;
- mark the entry renamed (377), so the release never unlinks the temporary's name after this point;
- **check the final name** the same way (382); on a mismatch **unlink** the final name (a missing name is no
  error, any other error fails the publish) and **copy from the mapping** with `writeAtomicFileRecorded` (383 to
  387: a new temporary, write, `fsync`, close, no-replace rename by name);
- the second section the same; then the source, file-name, state and profile files by `writeAtomicFileRecorded`;
  the **folder sync**; `MANIFEST` by `writeAtomicFileRecorded` with a replacing rename; the folder sync again
  (`publication.zig` 164 to 198).

| Gap (between) | Interposed action | Outcome |
| --- | --- | --- |
| create and the publish's sync | delete; replace (other inode, any size); rename-over; symlink | the check sees another inode or no file: copy from the mapping; generation correct (ruling 9 test, test (i) for replace) |
| create and the publish's sync | write into the file through its name (same inode), truncate, append | **not detectable by identity**. Before the validation at 153: a changed byte fails the validation (the write fails cleanly); a truncation makes the mapping's pages past the end fault (by reading: `SIGBUS` on a read in the process). After 153: a changed byte is published; a reader's open refuses it by checksum. Size changed by truncate/append: a check fails and the section is copied from the mapping (RV-T4 truncated at `checked`: the check after the rename caught it, macOS) |
| sync and check | delete, replace, rename-over, symlink | check fails, copy: generation correct (test (i), measured) |
| check and rename | replace or rename-over (other inode) | the rename moves the foreign file to the final name; the check after the rename sees another inode, unlinks it, copies: **generation correct** (test (ii), measured; RV-T1 with a file of the same size, measured) |
| check and rename | delete | the rename fails `FileNotFound` (both platforms); the write fails cleanly, previous generation whole (test (iii), measured) |
| check and rename | a directory put at the name | Linux: the directory is moved to the final name; the check after the rename sees no regular file; the unlink fails (`IsDir`), the publish fails and leaves the directory at the canonical name of an unpublished generation (an orphan above the current generation; the next generation is numbered above every trace, `generation_alloc`): clean failure, by reading. macOS/iOS: `link` of a directory is refused: clean failure |
| check and rename | hard link of the write's own file kept elsewhere | nothing changes at the name; published correctly |
| link and unlink (macOS, iOS only) | replace the temporary's name | the engine's unlink removes the other process's file at the engine's temporary name; the final name holds the write's file; correct |
| rename and the check after it | replace the final name by a rename-over (other inode) | check fails, unlink, copy: correct (by reading; same code as test (ii)) |
| unlink and the fallback's rename | create the final name | the no-replace rename fails `PathAlreadyExists`: clean failure, the planted file kept |
| the fallback's own temporary (create to rename) | replace it | **published by name, no check**: as RV-T3 below (R1) |
| check after the rename and `MANIFEST` | replace the final name, any size | **published**: the write reports success; RV-T2 (measured): reader `InvalidDocumentSection`, next write `DocumentSectionChecksumMismatch`. No engine can close this: the name is canonical and is the published file from here on |
| `MANIFEST`'s temporary (write, sync, close to rename) | replace it | **published by name**: RV-T3 (measured): write reports success, reader `BadMagic`, next write `BadMagic` (R1) |
| any time after the publish | change or replace a published file | readers verify both sections' checksums at every open, read or mapped (`snapshot_open.zig` 168 to 175, `manifest.zig` 649 to 660): the open fails; no wrong answer is served |

**Can a different file pass the check after the rename?** Not on APFS, ext4 or F2FS while the write holds the
descriptor: an inode with an open descriptor is not freed, so its number cannot be given to another file, and
RV-T1 (a file of exactly the section's size and another inode) is caught. The device is not compared (Zig's
`File.Stat` has none); a regular file at a name of the folder is on the folder's device unless a privileged process
bind-mounted a file over that very name. A file system that invents inode numbers (some FUSE or network mounts)
could in principle repeat one; the family's indexes live in an app's private folder on the phone's own file system.
A file changed in place (same inode, same size) passes every identity check by design.

**What the engine can promise against a process with write access to the folder**, and only this: it never
renames into a section's canonical name a file at its named scratch's name that is not the file it wrote, and it
never serves answers from a section whose bytes differ from the manifest's checksum. It cannot promise that what it
published stays what it wrote (a later replacement or an in-place write of a canonical name, or of `MANIFEST`), and
**as built it does not protect its other `ss-tmp-*.part` temporaries** (the publish's own: `MANIFEST`, the state
file and pointer, source, file-name and profile sections, sections built in memory, and the fallback copy itself).
The documents say "from 0.13.9 a file swapped in at such a name is not published (the engine publishes its own
bytes)" of every `ss-tmp-*.part` name (header 903 to 906, the Dart comment, the changelog's 0.13.9 "For hosts",
`generation-lifecycle.md` line 23): **that is more than the code does** (R1). `publication-recovery.md` says it of
the two section files only, which is exact.

### 2. The fallback

- **The mapping is valid and complete.** `bytes` is the mapping of the write's own file, made from the
  descriptor (`write_scratch.zig` 388, `MAP_PRIVATE`, read only), and `takeNamed` matches it by address and
  length (167 to 173). The descriptor stays open until `Scratch.release` (187 to 210), which the write calls
  after the publish returns (`apply.zig` 1314); so the inode and its pages survive any unlink or rename of a name.
  A swap at a name cannot touch it. Only an in-place write or truncation of that same inode can (a row of the
  table above): a truncation is the one way to make the mapping fault. RV-T4 truncated the file at the `checked`
  point in a forked child: the write completed and a reader opened generation 3 whole on macOS (APFS kept the private mapping's pages readable after the truncation; RV-T4 above). On Linux and Android a truncation drops the pages from the mapping (by reading), so the copy would fail or the process take a `SIGBUS` (R7); never a wrong section published.
- **The copy is synced** (`writeAtomicFileRecorded` 415, through `syncFileNoted`) before its no-replace rename;
  **the unlink and the rename are made durable by the folder sync** that precedes `MANIFEST` (192): no separate
  sync is needed, and none was before for the section renames.
- **Whose name is unlinked.** The final name is the canonical name of a generation not yet published; the
  no-replace rename proved it was absent a moment before, so what the unlink removes is either the file the
  rename moved there (one put at the engine's temporary name) or one put at the canonical name after the rename.
  Both are names the documents reserve to the engine. Acceptable.
- **No space for the copy.** `writeAtomicFileRecorded` fails, its `defer` unlinks its own temporary (408 to 411),
  the final name is already unlinked; for the lexical section the documents section's `errdefer` (165) unlinks
  `documents-N`; `MANIFEST` is untouched. Previous generation whole, nothing of the new one named. The held
  inode keeps its blocks until the release, so this write needed the section's space twice, as every copy
  fallback since 0.13.8 (by reading; no test fills a disk here).
- **The unlink fails with anything but `FileNotFound`** (a directory at the name, `EACCES`, `EIO`): the publish
  fails and the file stays at the canonical name of the unpublished generation, an orphan the next generation
  numbers above. Not cleaned by the `errdefer` of that section (registered after `writeSectionRecorded`
  returns); harmless.
- **Loop or twice?** No: `renameNamed` runs once per section, the check after the rename runs once and the
  copy is not checked again. The only loop is `writeAtomicFileRecorded`'s retry on a temporary-name collision
  (unchanged).

### 3. Durability and crash safety

The order of `fsync`s and renames is unchanged: each section synced on its own descriptor before its rename or
link, the folder synced after the sections and before `MANIFEST`, `MANIFEST` synced then renamed, the folder
synced again (`publication.zig` 164 to 198; the recovery document's matrix). The change moves a read-only
`fstatat` after the `fsync` and adds one after the rename; on a mismatch it adds an unlink and a copy whose own
sync precedes its rename. **A power cut** between any two steps: before the folder sync the old `MANIFEST` is
current and whatever of the new generation reached the disk is an orphan or a temporary (the foreign file at the
canonical name, or nothing, or the copy) which no reader reads; the next write's sweep takes only names of the
temporary shape that the current `MANIFEST` does not bind, and numbers its generation above every trace, so an
orphan at `documents-N` cannot block it. After the folder sync and the `MANIFEST` rename: as before. **The
sweep** (`lifecycle.zig` 385 to 450) runs under the lease (`acquireWriter`, 452 to 456) before anything is
created; another process's writer holds the lease for its whole write (`apply.zig` 806), so its named files are
never swept; a name the current `MANIFEST` binds is spared, the names an older kept generation binds are not (only
a caller's own manifest can bind such a name; S6-T39 R6, now documented). Unchanged by this task.

### 4. Byte identity and format

On the normal path the renamed file is the file the merge wrote, as in 0.13.8. On the fallback the copy is the
mapping's bytes, which are that file's bytes as validated at line 153, so the published file is the same byte for
byte (test (ii) compares every file's size and SHA-256 with a write that has no scratch, for both sections; RV-T1
the same with a same-size swap). No path writes different bytes. The builder's 216 files, 0 different: not rerun
by me. **Changed beyond the code:** `search_simpli.h` (comment lines only; no declaration changed), the Dart
binding's documentation comment on `applyChanges` (comment lines only), the changelog, the two documents, the
version (0.13.9), the four native files and the digest (`bea3499c…`, equal to the stamp by the builder; the
macOS library contains no `test_*` symbol, by `nm`; the example app's Android copy is byte-equal to
`native/android-arm64`). No contract, header meaning, format or answer changed.

### 5. The tests

- **They exercise the real path.** The swap tests run `apply.applyChanges` on a real folder; the hook only
  interposes the other process's action at a point of the real `renameNamed`. `Point.checked` is called at
  `publication.zig` 373 as the other points are: `if (builtin.is_test) if (write_scratch.test_at_point) |hook|
  ...`. `builtin.is_test` is comptime-known false in a library build, so the branch is not analysed or compiled;
  `test_at_point` is a plain (not `export`) variable nothing in a release build reads, and the macOS dylib of
  this branch has no symbol named `test_*` (`nm`). Inert, by reading and by `nm`.
- **The changed ruling 9 test** now expects two syncs that carry a temporary's name (the lexical section's
  descriptor is synced before its name fails the check) and `renames + 1 == syncs`. That is the consequence of
  ruling 1(a), not a weakening: the byte-for-byte listing against a write with no scratch, and "no name of the
  shape left", still hold, and `renames + 1 == syncs` is a new line that fails if the swapped file is renamed
  (the builder's first plant).
- **Test (iii) accepts any error** (`expectFails`, 478 to 480). The hook's own count (`swap_done == 1`) shows the
  deletion happened, and the listing shows the folder unchanged, so the test is not vacuous; pinning
  `error.FileNotFound` would also catch a write failing earlier for an unrelated reason. Low (R4), or moot if R5's
  change is made.
- **The P8 source-text test** (738 to 753) holds what it says: one `file.sync(io)` in the file, inside
  `syncFileNoted`, before its one note, and two call sites. It does not hold that the real sync runs whenever the
  note is made: my plant J (the `fsync` made only when a recorder is given, so a release build would never sync) and plant B (the `fsync`'s error swallowed) both pass every test (R3).
- **Every swap test uses a file of another size** (56 bytes against a section of 1,204 or 3,235 bytes), so the
  inode half of the identity is pinned by no committed test: my plant A (`holdsFile` comparing the kind and the size, not the inode) passes every committed test and fails only my RV-T1 (R2).
- Plants: below.

### 6. Ruling 5: can a host learn that leftovers were removed or a fallback happened?

The builder's answer, no numbers-only place without a new report field, is **right for a host** and **too narrow
for a developer**. The only numbers-only output that is not part of a contract is the `apply-stages` line on
stderr (`apply.zig` 636 to 746), opt-in by `SEARCH_SIMPLI_APPLY_STAGES=1`; it is not in `contracts/`. A stage
mark (for example `publish_copy_after_identity` with its milliseconds) placed only when the copy fallback runs, and
one when the sweep removed or failed to remove something, would fit it with no contract, ABI or result change; its
presence is the signal. That is what S6-T39's R5 suggested. It helps a developer running `searchd` or a test with
the variable set; it does not reach the phone app (no stderr a user or the app reads). For the app to learn it, a
field in the `ss_apply_changes` report is needed, which is a contract change (an additive optional key, a minor
version) and the maintainer's decision. What I would put to him: "Should a write tell the app that something else
touched its index folder (sections copied after a failed identity check, temporaries removed or not removable)? If
yes: one optional object in the report, `interference: {sections_copied, temporaries_removed,
temporaries_not_removed}`, present only when non-zero, contract 2.12.0. My advice: not now; first the stage marks,
which cost nothing, and the app's own rule that nothing but the engine touches the folder." Not a blocker (R6).

### 7. For the consumer app

The list is under "For the consumer app" below.

## Findings

**R1 (Medium; words before the merge, code later. Not reachable on a family device today).** The documents say
of every `ss-tmp-*.part` name that "from 0.13.9 a file swapped in at such a name is not published (the engine
publishes its own bytes)": `zig/include/search_simpli.h` 903 to 906, the Dart comment on `applyChanges`
(`search_simpli_base.dart` 522 to 524), the changelog's 0.13.9 "For hosts", `docs/generation-lifecycle.md` line 23
("so a file swapped in at a temporary's name is not published"). The code protects only the **two named section
files** of a write over an existing index. Every other temporary of that shape is the publish's own
(`writeAtomicFileRecorded`, `publication.zig` 391 to 428): created, written, synced, closed and then renamed **by
name** with no identity check: `MANIFEST` (a replacing rename), the source, file-name, state and profile files,
both sections whenever no scratch is used (an index's first write, a fresh build, a fallback to memory), the
`INDEX-STATE.json` pointer, and **the fallback copy of this very task**. RV-T3 (measured): a file of the same size
put at `MANIFEST`'s temporary after its sync and before its rename: **the write reports success**, a reader's open
fails `BadMagic`, the next write fails `BadMagic`: the index is unusable until rebuilt, the outcome R1 of S6-T39 set
out to remove. The window there is the temporary's write and `fsync` (for `MANIFEST`, small; for a section built in
memory, up to its size). Not a regression: 0.13.7 and 0.13.8 had it. Only a process that writes inside the app's
private index folder in that instant can enter it; on the phone that is the app itself. **Before the merge**
(words): say the protection exactly, e.g. "from 0.13.9 a file swapped in at the name of one of the two section
files a write over an existing index makes is not published (the engine publishes its own bytes); the engine's
other temporaries of that shape are still renamed by name, and nothing protects a file already published: the rule
for hosts is what protects them". The changelog, the Dart comment and the lifecycle document are outside the source
digest; the header is inside it, so its correction needs the natives rebuilt and restamped by the script (the code
does not change): now, or at the next rebuild with the changelog saying so; the orchestrator's choice. **Later**
(code, a task of its own): the same check after the rename in `writeAtomicFileRecorded` (`fstat` the descriptor
before closing it; after a no-replace rename, the final name must hold that inode and size, else unlink it and
write again; for `MANIFEST`'s replacing rename, a check after it and a rewrite on a mismatch). That narrows the
publish's own temporaries to the same limit as the named files; it cannot close the canonical names (R2).

**R2 (Low; documents, with R1's words).** What no engine can close, and the documents do not say: a canonical
section name replaced after the check after the rename and before `MANIFEST` is published as it is (RV-T2,
measured: write success, reader `InvalidDocumentSection`, next write `DocumentSectionChecksumMismatch`), and an
in-place write into the write's own file (same inode, same size) after the validation at `publication.zig` 153 is
published; in both cases every reader refuses the index by its checksums (`snapshot_open.zig` 168 to 175,
`manifest.zig` 649 to 660), so no wrong answer is served, but the write reported success. One sentence: "the
engine checks a file's identity, not its bytes after its own validation; a file changed in place, or put at a
canonical name or at `MANIFEST`, is found only by the next open's checksums, which then refuse the index".

**R3 (Low; tests later).** No committed test pins the inode half of the identity: every swap puts a 56-byte file
where the section is 1,204 or 3,235 bytes, so the size alone tells them apart. My plant A (the inode comparison removed from `holdsFile`, so both checks compare kind and size only) passes all 43 committed tests of the run; my RV-T1 (same size, other inode) fails it: a file of the section's size put at the name is then published. Add a swap with a
file of exactly the section's size to tests (i) and (ii) (my RV-T1 is such a test and catches it).

**R4 (Low; tests later).** The P8 source-text test (`named_scratch_test.zig` 738 to 753) pins where the call and
the note are, not that the real `fsync` runs and its error is returned. My plant J (`if (recorder != null) try file.sync(io)`: the tests that read a recorder sync, a release build never does) and plant B (`file.sync(io) catch {}`) pass every test of the run, the P8 test included. Nothing inside the process
can observe an `fsync`; the honest wording is "the one function makes the note and the call inseparable at a call
site; the function's own body is held by review", which the Report's last paragraph nearly says. Also pin
`error.FileNotFound` in test (iii) (480: any error passes).

**R5 (Low; behaviour, later).** A name deleted between the check and the rename fails the write (test (iii)),
while the same deletion a moment earlier, before the check, publishes by the copy. The write's own bytes are still
in the mapping in both cases: treating `FileNotFound` from the rename (`publication.zig` 374) as the copy fallback
would make a cleaner's deletion harmless instead of a failed write. Harmless as it is (clean failure, the next
write publishes); the ruling chose "fails cleanly", so this is the orchestrator's to take or leave; test (iii)
would change.

**R6 (Low; ruling 5, the maintainer's).** The builder's "no numbers-only place without a new field" is right for a
host and too narrow for a developer: the opt-in `apply-stages` line (not in `contracts/`) can carry a stage mark
when the copy fallback runs and when the sweep removes or fails to remove names, without any contract change; it
does not reach the phone app. A host-visible count is a report field, a contract change: put to the maintainer as
in question 6. Not before the merge.

**R7 (Low; record).** A truncation of the write's own file (same inode) is outside identity: on macOS (RV-T4) the write completed with the right bytes and a reader opened the new generation. On Linux
and Android truncation removes the pages from every mapping (by reading), so the copy's `write` from the mapping
would get `EFAULT` (Zig's `errnoBug`: a panic in Debug, `error.Unexpected` in a release build) and a read of the
mapping a `SIGBUS`: a failed write or a crashed host process, never a published wrong section. Present since
0.13.8's mappings; not this task's, not reachable without another process writing in the private folder.

## Plants

In one detached worktree of `fdf2601f` with its own cache folders; each plant alone on `publication.zig`, the
file restored between plants; the core tests filtered on `S6-T41`, `S6-T39`, `S6-T38`, `RV-T1` and `publish` (45
tests: every test of `named_scratch_test.zig` and `write_scratch_test.zig`, the publication tests, my RV-T1 and
RV-T3; 43 of them committed). Different from the builder's eleven and the validator's eight.

| # | Plant | Where | Result |
| --- | --- | --- | --- |
| NONE | none | | 45 of 45 pass |
| A | `holdsFile` compares kind and size, not the inode (both checks) | `publication.zig` 354 | **survived** every committed test (43 of 43); only my RV-T1 fails (the listing differs: a same-size foreign file published) (R3) |
| B | the real `fsync`'s error swallowed (`file.sync(io) catch {}`) in `syncFileNoted` | 361 | **survived**: 45 of 45 pass (R4) |
| C | the first identity check removed (only the check after the rename remains) | 372 | **caught**: `S6-T39 ruling 9` and `S6-T41 ruling 2 (i)` fail |
| D | the check after the rename looks up the temporary's name instead of the final name (so every section is copied a second time) | 382 | **caught**: `S6-T39 ruling 14` (the sections written once) fails; `S6-T41 ruling 2 (ii)` passes, as it should (the bytes are right) |
| J | the `fsync` made only when a recorder is given (`if (recorder != null) try file.sync(io)`) | 361 | **survived**: 45 of 45 pass, the P8 source-text test included (R4) |

## For the consumer app (0.13.9 pin task)

- Take the natives of the merge commit and the package 0.13.9; the source identity is the digest beginning
  `bea3499c` (`native/SOURCE-SHA256`); 0.13.8's was `702cbccc`. Check the app's own pin record and any check it
  makes of the digest, and install on the phone as its usual steps say (the signing profile's expiry first).
- Indexes written by 0.13.8 and earlier open unchanged: no format, manifest or section change (by reading the
  diff; the builder compared 216 generation files, 0 different). Nothing to migrate; no re-index.
- No Dart API, C function, report field or answer changed: no code change in the app is needed for the engine's
  sake.
- The host's duties **stay exactly as for 0.13.8**: nothing of the app's may delete, move, replace, sync or count
  as junk an `ss-tmp-<16 hex>.part` file in the index folder while a write may run, and the app never names a file
  of its own that way. 0.13.9 protects only the two large section files against a swap (R1): the engine's other
  temporaries of the same shape, and every canonical file and `MANIFEST`, are protected only by that rule.
- Words: anything in the app (comments, a help text, a log message) that repeats the old "the next write removes
  every such name" now reads "up to 64 such names a write (a kill leaves at most two)".
- The index folder stays out of iCloud Drive and any folder a tool syncs; the backup question put to the
  maintainer at 0.13.8 (S6-T39 review, "For the maintainer") is still open and unchanged by this release.
- An open or a write that fails with a section size or checksum mismatch or `BadMagic` still means the index must
  be rebuilt; the engine does not fall back to the previous generation's files by itself (unchanged).

## Not checked

- Linux, Android and iOS: nothing run. The `renameat2(RENAME_NOREPLACE)` path, F2FS, the hard-link path on iOS and
  the behaviour of a truncated mapping there are by reading (and, for which file systems support the flag, by the
  Linux `rename(2)` manual page: ext4 3.15; btrfs, tmpfs, cifs 3.17; xfs 4.0; "many others" 4.9; `EINVAL`
  otherwise, which Zig turns into `errnoBug`: a panic in Debug, `error.Unexpected` in a release build, so the
  publish fails and never replaces; unchanged since S1).
- The whole Zig suites, ReleaseFast, `test-abi`, `check_native.sh`, the Python suite, the byte-identity series
  (the builder's 216 files), the natives' rebuild from source: the validator's and the builder's; I checked only
  the digest file's value, the Android copy's equality and the macOS library's symbols.
- Timing and memory: not measured (as ordered).
- A real other process racing the publish (my interpositions are hooks at fixed points in one process, like the
  builder's); a real full disk during the fallback copy.
- The consumer app's code: where its index lives, whether anything of its own touches the folder.
- GitHub's checks on the branch: not read.
