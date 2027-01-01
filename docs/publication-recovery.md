# Atomic publication and recovery protocol

Status: implemented and filesystem-tested in `zig/src/core/publication.zig`, using a portable named-temp-file-plus-rename sequence (`publication.writeAtomicFile`) rather than Zig 0.16.0's `Dir.createFileAtomic` directly.

## Publication

For generation `G`:

1. Encode and validate the section and manifest bytes. They are built in memory; since 0.13.8 (S6-T38, S6-T39), in a write over an existing index the lexical and documents sections are instead streamed into named `ss-tmp-<16 hex>.part` files, mapped read-only and validated as a byte string (see "A write over an existing index since 0.13.8" below).
2. Write the generation-unique document file through a named temporary file in the same directory (`Dir.createFile` with `.exclusive = true`, i.e. `open(O_CREAT|O_EXCL)`).
3. Sync its file contents and atomically rename it into place without replacement (`Dir.renamePreserve`), failing with `PathAlreadyExists` if that name is already taken.
4. Repeat for the generation-unique lexical file.
5. **fsync the directory** (S2-T5), so both section renames are durable before `MANIFEST` can name them.
6. Write and sync the manifest through its own named temporary file.
7. Atomically rename it over the fixed `MANIFEST` filename (replacing).
8. **fsync the directory again**, so the `MANIFEST` rename is durable before the publish returns.

Every publish path (`searchd index`, `searchd index --update`, `searchd import-json`, `ss_index_folder`, `ss_import_json`, `init-demo`) goes through `publication.publish`, so the order above holds for all of them. `INDEX-STATE.json` is written with the same temp-file-plus-rename helper but is not a publish step. Since S3-T3 (`apply.zig`, INDEX-STATE v2) a state whose `generation` differs from `MANIFEST`'s (a crash or power cut after the manifest rename and before the state write) is not trusted: the next `apply_changes` or `--update` rebuilds the file table from the generation itself (records, the source section's hashes, the manifest's roots and pending list), so it reports unchanged files as `unchanged`; only files whose bytes were not retained lose their hash and are re-chunked once. Test: `apply_test.zig`, "a crash between the manifest and the state write leaves a readable generation; the next call reports unchanged". Since manifest v2.2 (S4-T2) the generation also binds its own state as `state-N.hybstate`, published with the other sections before the `MANIFEST` rename, and the writer reads that first; since S4-T4 `INDEX-STATE.json` is only a version 3 pointer to it (`{"state_version":3,"generation":N,"analyzer_id":"…","state_file":"state-N.hybstate"}`), still written after the rename. A crash between the rename and the pointer write leaves the previous pointer, which names a section the new `MANIFEST` does not bind: it loads as nothing, and the next writer reads the new generation's bound section. A deleted or damaged pointer changes nothing either (tests: `apply_test.zig`, "S4-T4 R2: …"). Only the generation number in it is still read on its own (`generation_alloc`), so a lost `MANIFEST` cannot make the counter start over.

### Directory sync: what the code does where

Zig 0.16's `std.Io.Dir` has no sync method, and `File.sync` documents that it does not make the containing directory's metadata durable. A `Dir.Handle` is the plain POSIX descriptor, so `publication.syncDirectory` calls `fsync(dir.handle)` itself (retrying `EINTR`) rather than going through `File.sync`, which treats `EINVAL` as a programmer bug and panics in Debug builds.

- **Linux and Android:** `fsync` on a directory descriptor is the documented way to make renames in it durable (ext4, f2fs, xfs). It is a full barrier there.
- **macOS:** the same `fsync` call is used, for consistency with the file syncs. `F_FULLFSYNC` (which also flushes the drive's write cache) is **not** used: the file syncs use plain `fsync` too (the engine runs in an app on iPhones, where `fsync` does not force the drive's cache either: whether it needs `F_FULLFSYNC` is the maintainer's question, [S6-T39](tasks/S6-T39.md), "Not done"), and mixing a stronger directory sync with weaker file syncs would not make the sequence stronger.
- **A filesystem that cannot sync a directory** (some FUSE, network and overlay mounts) answers `EINVAL`, `ENOTSUP` or `EOPNOTSUPP`. Those three are ignored; any other error (`EIO`, `ENOSPC`, `EDQUOT`, anything unexpected) fails the publish, with cleanup that depends on *when* it happens:
  - **First directory sync fails** (before `MANIFEST` moves): `MANIFEST` is untouched and still names the previous generation; the two section files this call created are removed. Test `failed directory sync before MANIFEST leaves it untouched and cleans new sections`.
  - **Second directory sync fails** (after the `MANIFEST` rename): the error is returned to the caller, because the new generation is visible but not known to be durable, but **nothing is deleted**. `MANIFEST` names the new generation and both of its sections stay, so `loadCurrent`/`ss_open` work. (An earlier build deleted the sections here, leaving a `MANIFEST` that named missing files; the cleanup is now disarmed once `MANIFEST` is renamed in.) Test `failed directory sync after MANIFEST keeps the new generation complete`.
- **Windows and WASI:** the function does nothing. NTFS journals directory metadata and a directory cannot be flushed by handle the POSIX way; WASI has no directory durability to ask for. The ordering of the renames is unchanged.

The test `publish syncs the directory after the section renames and again after MANIFEST` runs the real publish with a `publication.Recorder` and asserts the exact sequence: file sync, rename documents, file sync, rename lexical, **directory sync**, file sync, rename `MANIFEST`, **directory sync**.

Immutable generation files never overwrite an existing name. Reusing a filename fails with `PathAlreadyExists`, which protects already-published snapshots. Since S6-T21 a caller's own number (`--generation`, an import, `init-demo`) at or below the highest generation the directory has any trace of is refused before that, under the writer lock and before any link, with `StaleGeneration` ([generation-lifecycle.md](generation-lifecycle.md#generation-numbering-s2-t14)); `PathAlreadyExists` stays for a number above it whose name is taken by something that is not a trace (a `source-N.hybsrc` leftover, a link or a directory).

### No `O_TMPFILE` (S1-T3, docs/tasks/S1-T3.md criterion 6)

Zig's `Dir.createFileAtomic` opens an *unnamed* temporary file with `O_TMPFILE` on Linux whenever its `replace` option is `false` -- exactly the option every immutable-section write here uses. S1-T2's builder found this fails with `AccessDenied` on an Android emulator (API 34, Android 14): the app's SELinux policy denies `O_TMPFILE` inside the app's own private data directory, even though the identical code works on macOS, Linux desktop, and every other emulator version tested. `publication.writeAtomicFile` sidesteps the problem entirely by never calling `Dir.createFileAtomic`: it always creates a *named* temporary file (`ss-tmp-` and 16 lower-case hexadecimal digits and `.part`, `Dir.createFile` with `.exclusive = true`) and renames it into place (`Dir.rename` when replacing, `Dir.renamePreserve` when not) -- the same fallback sequence `Dir.createFileAtomic`/`File.Atomic.link` themselves only reach once a named temp file already exists. No code path here issues `O_TMPFILE`, on any platform, so behavior is identical everywhere the library runs, private Android app storage included. `incremental_state.zig`'s `INDEX-STATE.json` write (S1-T3) uses the same helper for the same reason, even though its own `replace: true` option was never affected (`Dir.createFileAtomic` only takes the `O_TMPFILE` path when `replace` is `false`) -- consistency, and one fewer thing to re-audit if that std library behavior ever changes.

This was built and its unit tests run on macOS (no Android emulator in this environment); `zig build lib` cross-compiles it clean for `aarch64-linux-android` (see `docs/tasks/S1-T3.md`'s Report), but on-device confirmation on the S1-T2 example app is left to the tester.

## Reader

1. Read `MANIFEST` once into caller-owned memory.
2. Validate its checksum, ids, counts, and safe filenames.
3. Open exactly the referenced immutable section files (read into memory, or, since S6-T35, mapped read-only).
4. Validate section byte lengths, checksums, versions, and cross-section counts.
5. Decode aligned document vectors, terms, postings, and document lengths into caller-owned workspaces, or read them from the mapping.
6. Query the loaded snapshot without consulting mutable source files.

Readers that already hold an older manifest and section handles can continue using that immutable generation while a new manifest is published.

## Crash visibility matrix

| Interruption point | Visible snapshot |
|---|---|
| before either generation file is linked | old `MANIFEST` |
| after only document file | old manifest; one orphan |
| after both immutable files | old manifest; two safe orphans |
| while replacing `MANIFEST` | old or new complete manifest, never partial |
| after manifest replacement | new complete generation |

The table speaks of two section files; a generation has up to seven files (documents, lexical, source, the two file-name sections, state and profile: the file table in [generation lifecycle](generation-lifecycle.md)), and the same order holds for each: every file is synced, then renamed, the directory synced, then `MANIFEST` last. A kill before the `MANIFEST` rename leaves the old generation whole and any number of orphans and `ss-tmp-<16 hex>.part` names.

The implementation uses error cleanup for newly linked files when later publication steps fail normally. Process/power interruption may leave unreferenced immutable files; readers ignore them because only `MANIFEST` grants visibility. The names a kill can leave that belong to no generation (a temporary of the shape `ss-tmp-<16 hex>.part`: the publish's own, or one of the two large sections of a write, which the merge writes under that name and the publish syncs and renames into place; an empty scratch name of 0.13.7) are described once, in [generation lifecycle](generation-lifecycle.md), "Names that belong to no generation". **A write over an existing index since 0.13.8 (S6-T39)**: the documents and lexical sections are not written by the publish; each is the file the merge wrote, created `exclusive` under a temporary name at the start of its own build, mapped, synced through the descriptor the write holds and renamed with the same no-replace rename. The states a kill can leave are those of the matrix above, with these names added: during the build, up to two temporaries holding part or all of the two sections (a state with the old `MANIFEST`, no canonical orphan); between the two syncs and renames of the publish, one temporary and the canonical name of the section already renamed; after both, none. The next write removes the temporaries of the shape, up to 64 per write (a kill leaves at most two, so the next write removes them) (`lifecycle.sweepTemporaries`, under the writer lease, before it creates anything). On macOS and iOS the no-replace rename is a hard link followed by an unlink of the old name (Zig's `dirRenamePreserve`; Linux and Android use `renameat2` with `RENAME_NOREPLACE`): a kill between the two, or a failed unlink, leaves the temporary's name as a second link to the published section, which the sweep removes by unlinking the name only (it never opens or writes what it removes). If, between its creation and the publish, a temporary was deleted or replaced by another file (a host's doing), the publish detects it by the file's identity (inode and size, name looked up without following links) and copies the section from the mapping into its own temporary as 0.13.7 did. The check follows the sync of the descriptor, and since 0.13.9 (S6-T41) a second check follows the rename: the final name, looked up without following links, must hold the file the write made (its inode and size); if it holds another (a file put at the temporary's name after the first check and before the rename, a host's doing) the name is unlinked and the section is written from the mapping, no-replace, so what is published is the write's own bytes. This holds for the two section files of a write over an existing index in 0.13.9; **since 0.13.10 (S6-T45) every temporary the publish renames is checked the same way** (the section copies, the source, state, profile and file-name files, `INDEX-STATE.json` and `MANIFEST`): the file is kept open from its sync until the look before `MANIFEST` is done (a descriptor that holds a file keeps its inode number from any other file; without it some Linux file systems give the number of a file unlinked just before to the next file, and inode and size alone could not tell a replacement of the same size from the write's own file: found by GitHub's Linux jobs on this task's RV-T2 test), the temporary's name must hold it (inode, size, no second name) just before the rename and the final name just after it, a mismatch writes the bytes again once from memory (after `MANIFEST`'s replacing rename the second write replaces the foreign file atomically, so the name is never unlinked while it could be the generation in force) and a second mismatch fails the publish (for `MANIFEST` after a foreign file took its name by the replacing rename, a failure before the second rename leaves that file at the name, or none: the index must be rebuilt; the `INDEX-STATE.json` pointer is a replacing rename written after `MANIFEST`, so its second mismatch fails a write whose generation is published), and each file renamed into place is looked at once more just before `MANIFEST` is written. None of this adds, removes or reorders a sync or a rename on the engine's own path, so the matrix above is unchanged. The file's identity is checked, not its bytes: a published file or the manifest changed in place or replaced afterwards, or in the instant between the last look and the `MANIFEST` rename, is found by the checksum `MANIFEST` records for it when that file is next read: the documents and lexical sections at the next open (which fails), the file-name sections at the open or the first file-name query, the source section at its first read (`read_span` and `outline` answer `CAPACITY`) and at the next write (which fails), the state section only at the next write (which fails), and the profile section at each use (a damaged one is ignored and the next write writes it anew); the write may have reported success. A name deleted in that instant makes the rename fail with `FileNotFound`, which takes the same copy from the mapping (the write publishes); any other error of the rename fails the publish as any failed rename does: the folder as before, `MANIFEST` untouched. The rule for hosts stands unchanged.

## Tested invariants

- generation 1 publishes, loads, decodes, scores, and returns the expected hybrid top result;
- generation 2 atomically replaces manifest selection;
- conflicting immutable filenames fail and leave generation 1 selected;
- a corrupted document section is rejected before `MANIFEST` exists;
- manifest and both sections are validated again on every load.

## Remaining durability and lifecycle work

File contents are synced before atomic materialization and the directory is synced after the section renames and after the `MANIFEST` rename (S2-T5, above). The tests establish the call order and process-level atomic visibility; they are not a proof against every filesystem/power-loss combination (no power was cut). Windows has no directory sync.

### Recovering an update (`"recovered"`)

`--update` / `ss_index_folder` with `"update": true` never trusts `INDEX-STATE.json` without a previous engine to load. The report field `"recovered"` is absent on an ordinary run and otherwise one of:

- `"missing_section"`: `MANIFEST` exists but a section it names is missing or unreadable. Cost: every file is read and indexed again (a full index), and a full generation is published.
- `"missing_manifest"` (S2-T12): no `MANIFEST`, but `INDEX-STATE.json` exists (an outside deletion, or a filesystem that ignored directory sync). Cost: the same full re-index. Earlier builds published an empty generation here. With `keep_generations`, older generations are pruned only after the full generation has been published.

*Dated line, 1 January 2027 ([S8-T83](tasks/S8-T83.md), ruling 22):* the two lines above are true of an update from a folder. They are not true of a batch (`ss_apply_changes`, `searchd apply`, the `apply_changes` tool). Today a batch has no folder to read again: it starts from an empty table and publishes what it holds alone, and the report says the same `"recovered"`. So the host must send its files again. (A batch of files whose root it does not declare is refused.) The runs are in [the answer to pull request 46](vision/reviews/2027-01-01-pull-request-46-answered.md). What a batch should do there is open ([VQ-405](vision/open-questions.md)).

An update publishes zero documents only when the folder holds zero indexable files. Details: `docs/incremental-indexing.md`.

Garbage collection is opt-in and conservative (S2-T5): `keep_generations: N` deletes section files of generations older than the newest N after a successful publish; see `docs/generation-lifecycle.md`. By default nothing is deleted. Deleting all files not named by the current manifest would still race readers holding an older snapshot, which is why the policy is retention by generation number, not "everything unreferenced".

Writer serialization is now implemented through an advisory exclusive `WRITER.LOCK`; see `docs/generation-lifecycle.md`. Recovery scanning classifies unreferenced generation files but intentionally does not delete them. Reader leases/epochs, compare-and-publish generation checks for distributed failover, and safe garbage collection remain.
