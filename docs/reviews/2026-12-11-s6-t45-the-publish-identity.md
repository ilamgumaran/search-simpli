**MAY MERGE WITH FOLLOW-UPS.** The identity is sound now: with the descriptor held, "same inode, same size, one name, a regular file" at a name of the folder means "the file this write wrote" on every local file system the engine runs on, and the three looks (before the rename, after it, before `MANIFEST`) each compare a live name with a file the write still holds. No byte of a generation, no ABI line, no error code changed. **Before the merge (words only, outside the source digest; the header's copy at the next rebuild, the orchestrator's choice):** "found by the next open's checksums" is false for four of the seven files (R1, the validator's V3), and "no foreign file left at its name" is false for `MANIFEST` when its second attempt fails otherwise than by a mismatch after its rename (R2, measured). **May follow:** R2's code or a ruling, R4 (V1, one line), R5 to R10.

# Review of S6-T45's build: the publish identity (11 Dec 2026)

**What was reviewed.** Branch `verify/S6-T45-review1` at the task's head `e9699dbd` (the build `93b4b9c0` and the
validation), against `main` at `9cbd80da` (0.13.9). Read whole: [the task file](../tasks/S6-T45.md) (rulings 1 to 11,
the Report, the rework, the Validation with V1 to V8 and its plants); [S6-T41](../tasks/S6-T41.md) and
[its review](2026-12-10-s6-t41-the-swap-window.md) (RV-T2, RV-T3); `docs/generation-lifecycle.md` and
`docs/publication-recovery.md` (the changed paragraphs); `git diff 9cbd80da..HEAD` of `zig/src`, `zig/include`, the
Dart comment, README and changelog, the two documents and the generated bindings; `zig/src/core/publication.zig`,
`write_scratch.zig` and every S6-T45 test of `named_scratch_test.zig` as they stand. Around it: where each file is
read again (`snapshot_open.zig` 505 to 525, `scope.zig` 555 to 590 and 828 to 845, `filename_field.zig` 540 to 575,
`manifest.zig` 631 to 720 and 987 to 1022, `apply.zig` 820 to 935, 1338 to 1360 and 3660 to 3680,
`generation_alloc.zig` 155 to 215, `incremental_state.zig` 155 to 200), the ABI's error mapping (`abi.zig` 597 to
721). Written by the reviewer (Opus 5.5); `<review-scratch>` is my scratch folder outside the repository.

**What I ran** (macOS 26 on APFS, Zig 0.16.0, `SEARCH_SIMPLI_LIBRARY_PATH` unset, every build through the
machine's gate, own cache folders under `<review-scratch>`; 1-minute load 5.5 to 6.1):

- A detached plants worktree of `e9699dbd`, its `build.zig` filtered to the core step and to test names beginning
  `s6t45_r1_` (removed at the end). In it: one test I commit (below), three probes I do not commit (two fail on
  head on purpose: they assert what the words promise; quoted under R2 and R4), one descriptor probe run on head and
  on `9cbd80da`'s source (R5), and one plant (the validator's P17).
- On this branch with my one test added: `check_test_counts.py --run` Debug: `check_test_counts: OK (6 steps, 782
  tests: every step ran the tests the listing has, and the static checker passes)` (2 min 40 s); ReleaseFast
  (`-- -Doptimize=ReleaseFast`): the same line. `check_layers.py`: `87 files hold 782 tests`.
- Not run again (the builder's and the validator's, quoted in the task file): `test-abi`, `check_native.sh`, the
  Python suite, the byte-identity series, timing, memory, `nm`.

**The test I commit** (`named_scratch_test.zig` 1704, passes on head; it needs no registration: the listing is
read from the source, and both counts moved from 781 to 782 together):
`s6t45_r1_ a kill after a restored MANIFEST took the name by the replacing rename and before the second write's
rename ...`: in a forked child, `MANIFEST`'s temporary is replaced at its `checked` point by a copy of generation
2's `MANIFEST` (a host that restores a file), so the replacing rename moves it over the generation in force; the
child ends at the second attempt's `synced` point. The parent's reader opens generation 2, and the next write
publishes above every trace and leaves no temporary. **With the validator's plant P17** (the name unlinked at the
first mismatch) **it fails**: the reader gets `FileNotFound` (measured). So P17 is not an equivalent mutant: it
was a hole in the tests, closed by this one (question 2).

## Findings

**R1 (Medium; words before the merge; a task for the open after it). "Found by the next open's checksums" is true
of two files of seven.** Every sentence that says a file changed in place or replaced after the last look "is found
by the next open's checksums" (changelog 0.13.10 "For hosts"; header 931 to 937; Dart comment on `applyChanges`;
`generation-lifecycle.md` "Names that belong to no generation"; `publication-recovery.md` the S6-T45 paragraph)
holds for the documents and lexical sections only. By reading, and matching the validator's measurements:

| File | What `MANIFEST` records | When its bytes are checked again, and what then |
| --- | --- | --- |
| `MANIFEST` itself | its own checksum (FNV-1a) | every open and every write: refused (`BadMagic` or a checksum error); the index must be rebuilt |
| documents, lexical | length and checksum (header fields) | every open (`snapshot_open`, `manifest.validateSnapshotHeaders` 649 to 660): the open fails (V3: `InvalidDocumentSection`, `InvalidLexicalSection`) |
| file-name catalog and lexical | length and checksum (header fields) | the one-shot open loads them (`snapshot_open.zig` 72 to 85); the scoped open at the first file-name query (`filename_field.zig` 544 to 567): size and checksum |
| source | length and checksum (header) | not at the open (S4-T1: read at first use); at the first `read_span` or `outline` (`scope.zig` 520 to 559: the answer is `CAPACITY`, source unavailable; `index_status` says `unverified` until then); the next write fails (V3: `BadMagic`) |
| state | length and checksum (header) | never by a reader; the next write refuses it and fails (V3: `InvalidStateSection`) |
| profile | length and checksum (in `meta`, `manifest.zig` 989 to 1004) | at each first use by a reader (`scope.zig` 565 to 579: size and checksum; a damaged one is set aside and the fields are computed from the source section, `service.zig` 834 to 850) and by the next write (`apply.zig` 3666 to 3680: set aside, recomputed, written anew). So V3's "nothing ever notices" is not quite so: the engine notices every time and quietly does without it. No wrong answer, nothing reported, healed by the next write |

Whose this is: the window that produces such a file (between the last look and the `MANIFEST` rename, or any time
after the publish) is not this task's to close, and the open's choices are S4-T1's and S6-T28's. The words are
this task's: they were added here. **What the words should say** (one sentence that fits all five places):
"The engine checks a file's identity, not its bytes. A file changed in place, or put at a canonical name or at
`MANIFEST` after the last look, is found by the checksum `MANIFEST` records for it when that file is next read:
the documents and lexical sections at the next open (which fails), the file-name sections at the open or the first
file-name query, the source section at its first read (`read_span` and `outline` answer `CAPACITY`) and at the
next write (which fails), the state section only at the next write (which fails), and the profile section at each
use (a damaged one is ignored and the next write writes it anew). The write may have reported success." Four of
the five places are outside the digest (changelog, Dart comment, both documents); the header goes with the next
rebuild. **The task to file:** "the open checks the size of every file `MANIFEST` binds" (one `fstat` each of the
up-to-five files it does not read, which the scoped open already opens: about five system calls, no read). That
catches a swap of another size at the open, not one of the same size. Checking every checksum at the open costs a
full read and hash of the source section (the bulk of a generation's bytes) at every open, undoing S4-T1's lazy
open; I would not file that. Whether the next write should fail or rebuild on a damaged source or state section is
the maintainer's (below).

**R2 (Low to Medium; words before the merge, then the code or a ruling). After a foreign file has taken
`MANIFEST`'s name, a second attempt that fails otherwise than by a mismatch after its rename leaves the foreign
file there.** `writeAtomicIdentified` (`publication.zig` 586 to 593) unlinks the final name only on a *second*
mismatch *after* a rename. After the first post-rename mismatch of the replacing rename the foreign file is at
`MANIFEST` and the generation in force is gone. If the second attempt then fails by a mismatch before its rename
(573: `return error.FileNotFound`) or by any error of its create, write, sync, `stat` or rename (`try` at 553 to
556, `return e` at 568), the function returns with the foreign file at `MANIFEST`. Then the publish's `errdefer`s
(176 to 211) delete the new generation's sections because `manifest_visible` is still false. Measured (probe,
not committed; it fails on head on purpose):

```
r1 probe mismatch_before: the write failed FileNotFound
r1 probe mismatch_before: MANIFEST holds 38 bytes, the foreign file: true; documents-3 present: false
r1 probe mismatch_before: reader fails BadMagic
r1 probe mismatch_before: next write error BadMagic
r1 probe sync_error: the write failed InputOutput
r1 probe sync_error: MANIFEST holds 38 bytes, the foreign file: true; documents-3 present: false
r1 probe sync_error: reader fails BadMagic
r1 probe sync_error: next write error BadMagic
```

The header (931 to 933) says that a second mismatch leaves "the previous generation whole, or, for the manifest's
own replacing rename, no foreign file left at its name", and the changelog says "a file that is not the write's own
is never left at the final name". Both are false on these two paths. It is reachable only by a host that replaces
`MANIFEST`'s file twice in one write, or once together with an I/O error, so it is not urgent. **Smallest fix,
either:** (a) the words say it: "after a foreign file has taken the manifest's name, a write that then fails leaves
that file or no `MANIFEST`; either way the index must be rebuilt"; or (b) in `writeAtomicIdentified`, a flag set at
the first post-rename mismatch of a replacing rename and an `errdefer` that unlinks the final name while it is set,
so every failure from there on leaves no foreign file, as the second mismatch does. Which is better depends on R3's
trade-off (a question for the maintainer, below).

**R3 (Low; test added, record). P17 is not equivalent, and the design's choice is a trade-off.** Keeping the
foreign file at `MANIFEST` until the second write replaces it (586 to 587: no unlink at the first mismatch of a
replacing rename) is better when the foreign file is a valid manifest: my committed test shows that a kill at that
moment leaves a readable index, where P17 leaves none. It is worse when the foreign file is junk: a kill there, or
R2's paths, leave `BadMagic` at every later open and write (probe, measured: `reader fails BadMagic`, `next write
error BadMagic`). P17 leaves no `MANIFEST`, so the next write starts without a previous generation. In this fixture
that fails `invalid_argument: changes[0] names an undeclared root` (measured under the plant), because the request
updates a root that only the lost generation declared. In both cases the host rebuilds. The Report's claim "the name
is never unlinked while it could be the generation in force" is borne out by the code (and now by a test). There is
no moment with no `MANIFEST` on the engine's own path: rename(2) replaces atomically, "so that there is no point at
which another process attempting to access newpath will find it missing" (the Linux `rename(2)` page). With a host's
interference the previous generation is not readable from the replacing rename of a foreign file until the second
write's rename (one small file's create, write and `fsync`), and never again after R2's paths or the second mismatch.
The Report and the documents say so.

**R4 (Low; follow-up, one line each; the validator's V1). `publish_copies` misses the commonest copy.**
`renameNamed` returns null without counting at `publication.zig` 477 (the first look fails: the named temporary
swapped, deleted, linked or grown before its rename) and at 483 (the rename's `FileNotFound`). `writeSectionRecorded`
(387) then copies through `writeAtomicIdentified` with no mismatch. Measured (probe, fails on head on purpose):
`r1 probe V1: swap done 1, copies_taken 0`. **The right place:** `copies_taken += 1` at 477 and at 483 (not at
471: an entry with no descriptor is not interference). Two smaller points of the same mark: it is recorded at
`apply.zig` 1349, after `prune = try published` (1347), so a write that fails after copies never shows them; and the
pointer's rewrites (written at 1354, after the mark) are never counted. Moving the mark into a `defer` placed just
before the publish call, and after the pointer, would show both.

**R5 (Low; words; the validator's V5, now measured). The descriptor figures.** At most seven files are held at once
by `landed` (`publication.zig` 166 to 227: source, catalog, file-name lexical, state, profile, and each named section
that fell back to a copy; the two named descriptors are the scratch's in addition, `write_scratch.zig` 191 to 205),
plus the lease. With no scratch, also seven. The rewrite in the look loop releases the old descriptor before it
opens the new one (219), so it adds none. My probe (`setrlimit(RLIMIT_NOFILE)` in a forked child so that exactly
*k* descriptor numbers are free, the fixture's third write, which has no file-name sections) measured the fewest
free descriptors a write needs: **0.13.9 (`9cbd80da`): 3 with scratch, 2 without; this head: 6 with scratch, 6
without.** With file-name sections it is two more by reading (8). Short of it, both versions fail with
`ProcessFdQuotaExceeded` (to a host `SS_ERR_INTERNAL`, `abi.zig` 721; no new code), the previous generation opens
(reader generation 2), no temporary is left (measured at every *k* below the threshold, both versions). The
changelog's "at most five descriptors at once besides the scratch's two, seven when a write uses no scratch" should
read "at most seven besides the scratch's two and the lease (a write now needs up to six more free descriptors than
0.13.9)". Against a soft limit of 256 (macOS's default for a process that does not raise it; iOS's I did not check)
this matters only to a host that already holds nearly all of its descriptors.

**R6 (Low; follow-up). The atomic route's size is read after the write, not taken from the bytes.**
`writeAtomicIdentified` takes `own.size` from `file.stat` after the write and the sync (556 and 557). The named route
takes the bytes written (`write_scratch.zig` 404: `.size = w.total`). A same-inode write through the temporary's name
that changes its length (an append, a truncation) before that `fstat` is then the identity, passes every look, and
is published. The same change a moment later is caught by the size. Not reachable without a host writing into the
engine's temporary (outside the rule, and named as "a file changed in place"). **Fix:** fail the look (count it a
mismatch) unless `stat.size == bytes.len`, and use `bytes.len` as the size. By reading only (no hook sits between the
write and the `fstat`).

**R7 (Low; record). Every error of a look is a mismatch.** `holdsIdentity` (438 to 441) returns false on any `stat`
error (`catch return false`). An `EIO` or `EACCES` at a look becomes a rewrite and, the second time, a failed write
reported as `FileNotFound` or `PathAlreadyExists`, which hides the cause. It is safe (a rewrite or a clean failure,
never a wrong file). S6-T41's named route had the same pattern. **Fix if wanted:** `FileNotFound` means false; any
other error is returned.

**R8 (Low; words). "ext4 and tmpfs reuse an inode number at once."** Nothing here shows tmpfs. To my knowledge
(not checked here) tmpfs takes numbers from a counter and does not give a freed number to the next file. ext4's
reuse is what GitHub's failure points to: the test folder is under the checkout, on the runner's disk. That is an
inference too, since no one here ran Linux. **Say:** "some Linux file systems (ext4, and F2FS on Android, by their
design) give a freed inode number to the next file", or drop the names.

**R9 (Low; follow-up, design). The window left open can be shortened.** The look before `MANIFEST` (217 to 226) comes
before the folder sync (229) and before `MANIFEST`'s create, write and `fsync` (230), so the unclosed window holds two
`fsync`s. Looking again after `MANIFEST`'s temporary is synced and just before its rename, and syncing the folder a
second time only when a file was rewritten, would shrink it to a loop of `stat`s and one rename, at no cost when
nothing happened. That needs a hook between `writeAtomicIdentified`'s look and its rename for `MANIFEST` only. It
narrows the window; it does not close it.

**R10 (Low; words; the validator's V8 and more). The pointer.** `INDEX-STATE.json` is always a replacing rename
(`incremental_state.zig` 905 and 931 pass `true`). The Report's ruling 2 paragraph lists it among the no-replace
writes and, a sentence later, among the replacing ones. It is written after `MANIFEST` (`apply.zig` 1354), so a
second mismatch there fails the write *after* the new generation is published. The header's "the previous generation
whole" is not what it gives; the generation is new and whole and the write reports a failure (as for the pointer's
failed sync, which the V6 test already allows). A foreign pointer is harmless: `recordedGeneration` ignores what it
cannot parse (`incremental_state.zig` 164 to 168).

**R11 (record). The device.** Zig 0.16's `File.Stat` has no device field. Nothing compares one. A name of the folder
looked up from the write's directory handle is on the folder's device. The exception is a mount put on that very
name (a bind mount of a file, which needs `CAP_SYS_ADMIN`; no app can). Then the look crosses the mount and could, by
a coincidence of numbers, match. A mount over the folder itself does not matter: every lookup is relative to the
handle the write opened, which still names the directory underneath. A file moved in from another file system is a
copy with a new inode: rename(2) fails `EXDEV` across mounts (the Linux page: "rename() does not work across
different mount points"). Overlay: the engine's files and any file a host makes through the overlay are on the upper
layer, and `fstat` and `stat` go through the same overlay inode. Comparing the device would need a raw
`fstatat`/`statx`. Not worth it for the phone; a line in the code comment is enough (it has one).

**R12 (record). The validator's kill test** forks the test process and runs a whole write in the child without
`exec`, as S6-T39's kill tests already do. If `std.testing.io` ever ran worker threads holding a lock at the fork,
the child could hang. Not seen here (both runs passed); noted for when a CI run hangs.

## Answers to the ten questions

1. **The identity.** Yes, for the three looks of `writeAtomicIdentified`: `own` is `fstat` of the descriptor the
   function holds (556), and the looks are `fstatat(..., AT_SYMLINK_NOFOLLOW)` of the temporary's name (561) and of
   the final name (580), with the descriptor still open (closed only after 580, or handed to the caller at 582 to
   584). The look before `MANIFEST` (218) compares the name with the *remembered* inode and size, but against a file
   still held: `landed[i].identity.file` for files written by the atomic route (released at 227, after the loop) and
   the scratch's descriptor for the two named sections (`write_scratch.zig` 196, released after the publish,
   `apply.zig` 1345). While a descriptor holds an inode, the file system cannot give its number to another file. On
   APFS (numbers are not reused anyway), ext4, F2FS (node ids are reused only once freed), tmpfs and an overlay's
   upper layer, "regular file, same inode, same size, one link" at a name of the folder therefore means the write's
   own file, except a same-inode change in place (R6, and named in the words) and a mount on the name (R11).
   Nothing is compared against remembered numbers without a live descriptor: not the named sections (scratch-held),
   not the pointer (its own two looks, held), not a rewritten file's first copy (its identity is dropped at the
   rewrite; the new copy is held and not looked at again, which is why P1 is equivalent). Comparing a fresh `fstat`
   of the held descriptor with the name's `stat`, instead of the remembered pair, would be the same test except
   that the remembered size also catches an in-place length change after the write, so what the code does is
   slightly stricter. The device: R11.
2. **The replacing renames.** `MANIFEST`: (a) a mismatch before the rename leaves the previous `MANIFEST` in place at
   every instant; a second one fails with it in place, and the new sections are deleted: previous generation whole.
   (b) A foreign file moved by the rename: from that rename until the second write's rename the name holds the
   foreign file, and the previous generation is not readable. A kill there leaves the foreign file (a restored
   manifest: readable, my test; junk: `BadMagic` forever, probe). (c) A replacement after the engine's own rename:
   the new generation was in force, then the foreign file, then the engine's again. (d) A second mismatch after the
   rename: no `MANIFEST` and the new sections deleted, so no index (said in the docs). (e) R2's paths: the foreign
   file stays, the new sections are deleted. There is no moment with no `MANIFEST` on the engine's own path (rename(2)
   above); with interference, from (d) on. The pointer: the same mechanism, after the publish, harmless (R10). P17 is
   **not equivalent** (R3): a kill between its unlink and the second rename, with a valid foreign manifest, tells them
   apart. My committed test does exactly that and fails under P17.
3. **V3:** R1. `MANIFEST` records length and checksum for all seven files. The open verifies two eagerly and the
   file-name pair (one-shot open) or lazily. Source and profile are checked at first use, state only by the next
   write. The words are corrected here; a task is filed for the open to compare every bound file's size (about five
   `fstat`s). A checksum of every file at the open would cost a full read of the source section per open, so I do not
   advise it.
4. **V1:** R4. `copies_taken += 1` at `publication.zig` 477 and 483.
5. **The validator's tests** are right and belong. They swap at the real hook point while the descriptors are held,
   compare digests with a write that had no interference, and kill P2 to P6, which the builder's tests let through.
   The descriptor count (`fcntl` over 0 to 1023) covers a clean write, rewrites and second mismatches. It does not
   cover a failure in the middle of `landed` (a sync error at the fourth file with three held), a named section that
   fell back and then fails, or `MANIFEST`'s second attempt failing (R2's paths). By reading they are released by
   the `defer` at 173 and the function's own `defer` at 548, but no count shows it. Still untested: R6 (no hook
   between the write and the `fstat`), R2 (my probe; not committed because it fails on head), the device. P1 is
   equivalent (agreed). P15 being caught only by S6-T38's counts is enough: those tests run in the same step.
6. **Descriptors:** R5. At most seven held besides the scratch's two and the lease; measured, six free descriptors
   needed against 0.13.9's three or two on the fixture. At the limit: `ProcessFdQuotaExceeded` (`SS_ERR_INTERNAL`),
   previous generation whole, no temporary, measured on both versions. No leak path found by reading:
   `releaseIdentity` clears `file`, the loop at 219 releases before the rewrite, and a failed `try` inside
   `landed[...] = .{...}` leaves `landed_count` unchanged while the callee's `defer` closes its own descriptor.
7. **What stays open.** The words name the window between the last look and the `MANIFEST` rename, a change in
   place, and the identity-not-bytes rule honestly. Sentences the code does not bear out: "found by the next open's
   checksums" (R1, five places); "a file that is not the write's own is never left at the final name" (changelog)
   and "no foreign file left at its name" (header) (R2, and the window of R3 (b), when a reader can open the foreign
   `MANIFEST`); "a file put at one of those names by anyone else is never published" (header, Dart comment, README),
   true only when the write succeeds, not of the instant in R3 (b) nor after R2; "at most five descriptors ...
   seven when a write uses no scratch" (R5); "every temporary a write renames is held open ... until the look
   before `MANIFEST`" (changelog, header): `MANIFEST`'s and the pointer's are held only to their own last look, and
   the named sections by the scratch; "ext4 and tmpfs" (R8); "the previous generation whole" for a second mismatch
   (header) is false for `MANIFEST` (no index) and the pointer (new generation, failed write) (R10); the Report's
   pointer as "no-replace" (R10). A host with two writers: the lease (`acquireWriterReporting`) is unchanged, so a
   second writer in another process gets `WriterBusy` and sweeps nothing (S6-T41 V5's test); a second writer that
   ignores the lease is a host replacing files, which the words cover.
8. **Bytes.** The rewrite in the loop writes `one.bytes` (225), the slice validated at 152 to 156: the engine's own
   buffer for every atomic file, and for a named section the scratch's read-only mapping of the engine's own inode,
   still mapped and held until `Scratch.release` after the publish. The bytes written again are those validated,
   unless a host wrote *into that same inode* through a name (in place: the mapping shows the change; a truncation
   faults on Linux, S6-T41's R7). That is the named "changed in place" case, not a new path. The previous
   generation's mappings are released before the publish (`apply.zig` 1337), so no rewrite reads them. The three
   corpora take only the no-interference path; the rewrite paths are covered by the tests that compare every file's
   digest with the reference (rulings 2 and 5, RV-T2, the validator's 1 and 2, the fallback test).
9. **ABI and contract.** `git diff 9cbd80da..HEAD -- zig/include` and `bindings_generated.dart`: comment lines only (no
   line outside a comment changed); nothing under `zig/src/interfaces` or `contracts/`. The errors a host can now get
   from this path (`FileNotFound`, `PathAlreadyExists`, `ProcessFdQuotaExceeded`, a `stat` error) all map through the
   existing `errorCode` (`abi.zig` 597 to 721) to existing codes. `test-abi` 26/26 is the builder's and the validator's.
10. **Anything else.** No `unreachable` a host can reach on the changed lines: `landed` has 8 slots for at most 7
    files, and `catalog.?`, `state_encoded.?`, `profile_encoded.?` are guarded by the validations at 152 to 156. No
    `defer` closes a descriptor before a look (548 to 551 run at the end of the loop body, after 580). Every test hook
    is read only under `builtin.is_test` (`test_atomic_hook` 558, 562, 579; `test_before_recheck` 216;
    `test_held_files` 407, 583); none is `export`; the validator's `nm` found none in the ReleaseFast library.
    `copies_taken` is a production thread-local, reset at the start of each `applyParsed` (824), and other callers
    of the publish never read it. Errors swallowed: R7.

## For the maintainer to decide

- When a foreign file has taken `MANIFEST`'s name and the write then fails, should the engine leave that file (a
  restored manifest stays readable; junk leaves `BadMagic` until a rebuild) or unlink it on every failure, as it does
  on a second mismatch (no index, so the host rebuilds)? The words must say whichever is chosen (R2, R3).
- Should the open compare every bound file's size with `MANIFEST` (about five `fstat`s), and should the next write
  rebuild, rather than fail, when the previous source or state section does not match its checksum (R1)?
- Is a write that needs up to six more free descriptors than 0.13.9 acceptable for the phone app, or should the
  held descriptors be bounded (for example only the files whose look comes last) (R5)?
- Is it worth shortening the unclosed window by moving the last look to just before `MANIFEST`'s rename (R9)?
- Should the device be compared (a raw `fstatat`), given that only a privileged mount on a name could make it matter
  (R11)?

## Not checked

- Linux, Android and iOS: nothing run. Inode reuse on ext4 and F2FS, tmpfs's numbering, overlay behaviour and iOS's
  default descriptor limit are from my knowledge, not checked; the `rename(2)` and `EXDEV` sentences are from the
  Linux `rename(2)` manual page (man7.org). Apple's `renamex_np` page: not read.
- GitHub's checks on `93b4b9c0` or `e9699dbd`: not read (nothing sent to an outside service).
- The Python suite, `test-abi`, `check_native.sh`, Dart tests, `dart analyze`, the byte-identity series, timing,
  memory, `nm` and the natives' digest: the builder's and the validator's, not repeated.
- A real second process racing the publish: every interposition is a hook at a fixed point (mine too); the kills
  are `fork` plus `_exit` in one machine.
- R6 and R7 by reading only.
