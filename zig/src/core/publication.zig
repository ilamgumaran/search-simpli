const builtin = @import("builtin");
const hybrid = @import("hybrid.zig");
const lexical_segment = @import("lexical_segment.zig");
const manifest = @import("manifest.zig");
const postings = @import("postings.zig");
const segment = @import("segment.zig");
const std = @import("std");
const write_scratch = @import("write_scratch.zig");

pub const current_manifest_file = "MANIFEST";

/// S6-T35 (ruling 23): the encoded bytes are read-only, whether they were
/// read into a buffer or are a file mapped read-only: no reader of them
/// writes, and the type says so, so no code can write through a mapping
/// without a cast.
pub const LoadedSnapshot = struct {
    metadata: manifest.Manifest,
    manifest_encoded: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
};

/// Ordered record of the durability-relevant steps of one publish, for the
/// S2-T5 "recording shim" test. Production callers pass no recorder (`null`)
/// and pay nothing; a test passes one and reads back the exact order in
/// which files were synced, renamed into place, and the directory synced.
/// The recorder observes the real calls (they still run against the real
/// filesystem); it does not replace them.
/// Test builds only: the recorder a publish uses when its caller passes none
/// (a real write through `apply` passes none), so a test can read the order.
pub var test_recorder: ?*Recorder = null;

pub const Recorder = struct {
    pub const Kind = enum { file_sync, rename, dir_sync };
    pub const Entry = struct {
        kind: Kind,
        /// Destination name for `.rename`; empty otherwise.
        name: [48]u8 = [_]u8{0} ** 48,
        name_len: u8 = 0,

        pub fn nameSlice(entry: *const Entry) []const u8 {
            return entry.name[0..entry.name_len];
        }
    };

    entries: [32]Entry = undefined,
    len: usize = 0,
    /// Test-only fault injection: make the N-th (1-based) directory sync of
    /// this publish fail with `error.InputOutput` after it is recorded.
    /// 0 = never fail.
    fail_dir_sync: usize = 0,
    dir_syncs_seen: usize = 0,

    fn note(recorder: ?*Recorder, kind: Kind, name: []const u8) void {
        const self = recorder orelse return;
        if (self.len == self.entries.len) return;
        var entry = Entry{ .kind = kind };
        const n = @min(name.len, entry.name.len);
        @memcpy(entry.name[0..n], name[0..n]);
        entry.name_len = @intCast(n);
        self.entries[self.len] = entry;
        self.len += 1;
    }

    pub fn slice(self: *const Recorder) []const Entry {
        return self.entries[0..self.len];
    }
};

/// Publish immutable generation files first and make them visible only by an
/// atomic replacement of MANIFEST after all bytes and metadata validate.
/// Generation files use non-replacing links, preventing accidental mutation.
///
/// Durability order (S2-T5): each file is fsynced before its rename; the
/// *directory* is fsynced after the two section renames and again after the
/// MANIFEST rename. Without the directory syncs, ext4/f2fs may persist the
/// MANIFEST rename while losing the section renames before it.
pub fn publish(
    dir: std.Io.Dir,
    io: std.Io,
    manifest_encoded: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
) !void {
    try publishRecorded(dir, io, manifest_encoded, documents_encoded, lexical_encoded, null);
}

pub fn publishRecorded(
    dir: std.Io.Dir,
    io: std.Io,
    manifest_encoded: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
    recorder: ?*Recorder,
) !void {
    try publishWithSourceRecorded(dir, io, manifest_encoded, documents_encoded, lexical_encoded, null, recorder);
}

/// `publish` for a v2 manifest that may bind a source section (S3-T1):
/// the source file is linked with the other two sections, before the
/// directory sync that precedes the MANIFEST rename, so a reader that sees
/// the new MANIFEST always finds all three files.
pub fn publishWithSource(
    dir: std.Io.Dir,
    io: std.Io,
    manifest_encoded: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
    source_encoded: ?[]const u8,
) !void {
    try publishWithSourceRecorded(dir, io, manifest_encoded, documents_encoded, lexical_encoded, source_encoded, null);
}

pub fn publishWithSourceRecorded(
    dir: std.Io.Dir,
    io: std.Io,
    manifest_encoded: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
    source_encoded: ?[]const u8,
    recorder: ?*Recorder,
) !void {
    return publishWithExtrasRecorded(dir, io, manifest_encoded, documents_encoded, lexical_encoded, source_encoded, null, null, null, recorder);
}

/// `publishWithSourceRecorded` for a generation that may also bind the v2.2
/// filename sections and the recovery-state section (S4-T2 R3): every file
/// the manifest names is validated against it, linked and made durable
/// before the MANIFEST rename, and removed again if the publish fails
/// before that rename.
pub fn publishWithExtrasRecorded(dir: std.Io.Dir, io: std.Io, manifest_encoded: []const u8, documents_encoded: []const u8, lexical_encoded: []const u8, source_encoded: ?[]const u8, catalog: ?[]const u8, filename_lexical: ?[]const u8, state_encoded: ?[]const u8, recorder: ?*Recorder) !void {
    return publishWithProfileRecorded(dir, io, manifest_encoded, documents_encoded, lexical_encoded, source_encoded, catalog, filename_lexical, state_encoded, null, recorder);
}

/// S6-T28 (CAP-27): `publishWithExtrasRecorded` for a generation that may
/// also bind the profile section. Its binding is the manifest meta's
/// `profile` key (file, length, checksum), checked here against the bytes
/// like every other section before anything is linked.
pub fn publishWithProfileRecorded(dir: std.Io.Dir, io: std.Io, manifest_encoded: []const u8, documents_encoded: []const u8, lexical_encoded: []const u8, source_encoded: ?[]const u8, catalog: ?[]const u8, filename_lexical: ?[]const u8, state_encoded: ?[]const u8, profile_encoded: ?[]const u8, recorder: ?*Recorder) !void {
    return publishWithScratchRecorded(dir, io, manifest_encoded, documents_encoded, lexical_encoded, source_encoded, catalog, filename_lexical, state_encoded, profile_encoded, null, recorder);
}

/// S6-T39: `publishWithProfileRecorded` for a write whose documents and lexical
/// sections may be named scratch files (`scratch`): such a section is not
/// written again; the file the merge wrote is synced and renamed into place.
pub fn publishWithScratchRecorded(dir: std.Io.Dir, io: std.Io, manifest_encoded: []const u8, documents_encoded: []const u8, lexical_encoded: []const u8, source_encoded: ?[]const u8, catalog: ?[]const u8, filename_lexical: ?[]const u8, state_encoded: ?[]const u8, profile_encoded: ?[]const u8, scratch: ?*write_scratch.Scratch, recorder_given: ?*Recorder) !void {
    _ = try publishDecoded(dir, io, manifest_encoded, documents_encoded, lexical_encoded, source_encoded, catalog, filename_lexical, state_encoded, profile_encoded, scratch, recorder_given);
}

/// `publishWithScratchRecorded`, returning the manifest it decoded and validated from
/// `manifest_encoded` (S6-T59): its strings lie in `manifest_encoded`, which the caller still holds,
/// so a caller that needs the generation's file names after the publish (the prune) does not decode
/// the same bytes again.
pub fn publishDecoded(dir: std.Io.Dir, io: std.Io, manifest_encoded: []const u8, documents_encoded: []const u8, lexical_encoded: []const u8, source_encoded: ?[]const u8, catalog: ?[]const u8, filename_lexical: ?[]const u8, state_encoded: ?[]const u8, profile_encoded: ?[]const u8, scratch: ?*write_scratch.Scratch, recorder_given: ?*Recorder) !manifest.Manifest {
    const recorder = recorder_given orelse if (builtin.is_test) test_recorder else null;
    const metadata = try manifest.decode(manifest_encoded);
    var meta_arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer meta_arena.deinit();
    const profile_binding = manifest.profileBinding(meta_arena.allocator(), metadata.meta) catch return error.InvalidProfileSection;
    try manifest.validateProfile(profile_binding, profile_encoded);
    try manifest.validateSnapshot(metadata, documents_encoded, lexical_encoded);
    try manifest.validateSource(metadata, source_encoded);
    try manifest.validateState(metadata, state_encoded);
    if (metadata.filename != null) try manifest.validateSnapshotWithFilename(metadata, documents_encoded, lexical_encoded, catalog orelse return error.FilenameSectionsRequired, filename_lexical orelse return error.FilenameSectionsRequired);
    if (metadata.filename == null and (catalog != null or filename_lexical != null)) return error.InvalidFilenamePolicy;

    // Cleanup of the two section files is right only while MANIFEST has not
    // moved. Once the MANIFEST rename succeeds, the new generation is
    // visible and these files are what it names: nothing may be deleted
    // after that point, whatever happens (S2-T5 rework).
    var manifest_visible = false;
    // S6-T45 ruling 3: every file the publish has renamed into place, with the
    // identity it had when it landed, looked at again just before `MANIFEST`.
    var landed: [8]Landed = undefined;
    var landed_count: usize = 0;
    // S6-T45 (found by GitHub's Linux jobs): the descriptor of each file the
    // publish wrote stays open until the look before `MANIFEST` is done. An
    // inode that a descriptor holds is not given to another file, so on ext4 or
    // tmpfs (where a file created just after another was unlinked often gets
    // its number) "the same inode and size" at that look means the same file.
    defer for (landed[0..landed_count]) |*one| releaseIdentity(io, &one.identity);
    landed[landed_count] = .{ .name = metadata.documents_file, .bytes = documents_encoded, .identity = try writeSectionRecorded(dir, io, metadata.documents_file, documents_encoded, scratch, recorder) };
    landed_count += 1;
    errdefer if (!manifest_visible) dir.deleteFile(io, metadata.documents_file) catch {};
    landed[landed_count] = .{ .name = metadata.lexical_file, .bytes = lexical_encoded, .identity = try writeSectionRecorded(dir, io, metadata.lexical_file, lexical_encoded, scratch, recorder) };
    landed_count += 1;
    errdefer if (!manifest_visible) dir.deleteFile(io, metadata.lexical_file) catch {};
    if (source_encoded) |bytes| {
        landed[landed_count] = .{ .name = metadata.source_file, .bytes = bytes, .identity = try writeAtomicIdentified(dir, io, metadata.source_file, bytes, false, recorder) };
        landed_count += 1;
    }
    errdefer if (!manifest_visible and source_encoded != null) dir.deleteFile(io, metadata.source_file) catch {};
    if (metadata.filename) |f| {
        landed[landed_count] = .{ .name = f.catalog_file, .bytes = catalog.?, .identity = try writeAtomicIdentified(dir, io, f.catalog_file, catalog.?, false, recorder) };
        landed_count += 1;
        errdefer if (!manifest_visible) dir.deleteFile(io, f.catalog_file) catch {};
        landed[landed_count] = .{ .name = f.lexical_file, .bytes = filename_lexical.?, .identity = try writeAtomicIdentified(dir, io, f.lexical_file, filename_lexical.?, false, recorder) };
        landed_count += 1;
    }
    errdefer if (!manifest_visible) {
        if (metadata.filename) |f| {
            dir.deleteFile(io, f.catalog_file) catch {};
            dir.deleteFile(io, f.lexical_file) catch {};
        }
    };
    if (metadata.state) |state| {
        landed[landed_count] = .{ .name = state.file, .bytes = state_encoded.?, .identity = try writeAtomicIdentified(dir, io, state.file, state_encoded.?, false, recorder) };
        landed_count += 1;
    }
    errdefer if (!manifest_visible) {
        if (metadata.state) |state| dir.deleteFile(io, state.file) catch {};
    };
    if (profile_binding) |binding| {
        landed[landed_count] = .{ .name = binding.file, .bytes = profile_encoded.?, .identity = try writeAtomicIdentified(dir, io, binding.file, profile_encoded.?, false, recorder) };
        landed_count += 1;
    }
    errdefer if (!manifest_visible) {
        if (profile_binding) |binding| dir.deleteFile(io, binding.file) catch {};
    };
    // S6-T45 ruling 3 (the review's RV-T2): a file replaced at its final name
    // after its own rename and before `MANIFEST` is written is not named by
    // `MANIFEST`: its name is unlinked and the file is written again from
    // memory (one `stat` a file when nothing was touched).
    if (builtin.is_test) if (test_before_recheck) |hook| hook(landed_count);
    for (landed[0..landed_count]) |*one| {
        if (holdsIdentity(dir, io, one.name, one.identity)) continue;
        releaseIdentity(io, &one.identity);
        dir.deleteFile(io, one.name) catch |err| switch (err) {
            error.FileNotFound => {},
            else => |e| return e,
        };
        copies_taken += 1;
        one.identity = try writeAtomicIdentified(dir, io, one.name, one.bytes, false, recorder);
        if (builtin.is_test) if (test_after_rewrite) |hook| hook(test_held_files);
    }
    for (landed[0..landed_count]) |*one| releaseIdentity(io, &one.identity);
    // Make both section renames durable before MANIFEST can name them.
    try syncDirectory(dir, io, recorder);
    try writeAtomicFileRecorded(dir, io, current_manifest_file, manifest_encoded, true, recorder);
    manifest_visible = true;
    // Make the MANIFEST rename itself durable before acknowledging. If this
    // fails the error is returned (the generation is visible but not known
    // to be durable), and the complete generation stays on disk.
    try syncDirectory(dir, io, recorder);
    return metadata;
}

pub const DirSyncError = error{ InputOutput, NoSpaceLeft, DiskQuota, Unexpected };

/// fsync a directory so renames/links inside it reach stable storage.
///
/// Zig 0.16's `std.Io.Dir` has no sync method (`File.sync` only flushes a
/// file's own data and says so). Linux/Android directory handles may be
/// `O_PATH`, so open `.` relative to the same directory with iteration enabled
/// and fsync that owned, readable handle. macOS keeps using the supplied
/// directory handle. Both paths retry `EINTR` and deliberately avoid
/// `File.sync`, which treats `EINVAL` as a programmer bug (a panic in Debug).
///
/// `EINVAL` / `ENOTSUP` / `EOPNOTSUPP` mean "this filesystem cannot sync a
/// directory" (some FUSE, network and overlay mounts); those are ignored and
/// nothing else is. Every other error propagates and fails the publish.
/// On Windows (NTFS journals directory metadata; a directory handle cannot be
/// flushed the POSIX way) and WASI the function does nothing.
///
/// macOS: `fsync` there does not force the drive's write cache (that needs
/// `fcntl(F_FULLFSYNC)`). This code uses plain `fsync` for directories, the
/// same call `File.sync` already uses for the section files, so the two
/// stay consistent. The engine runs in an app on iPhones as well as on
/// Android and in tools; it uses `fsync` and never `F_FULLFSYNC` anywhere
/// (S6-T39 keeps that strength exactly). On Linux/Android `fsync` is the full
/// barrier; on Apple platforms it is not, and whether the phone needs
/// `F_FULLFSYNC` is the maintainer's question (docs/tasks/S6-T39.md, "Not done").
pub fn syncDirectory(dir: std.Io.Dir, io: std.Io, recorder: ?*Recorder) DirSyncError!void {
    Recorder.note(recorder, .dir_sync, "");
    if (recorder) |r| {
        r.dir_syncs_seen += 1;
        if (r.fail_dir_sync != 0 and r.dir_syncs_seen == r.fail_dir_sync) return error.InputOutput;
    }
    if (comptime builtin.os.tag == .windows or builtin.os.tag == .wasi) {
        return;
    } else {
        const posix = std.posix;
        var owned_dir: ?std.Io.Dir = null;
        defer if (owned_dir) |sync_dir| sync_dir.close(io);
        const sync_handle = if (comptime builtin.os.tag == .linux) blk: {
            owned_dir = dir.openDir(io, ".", .{ .iterate = true }) catch return error.Unexpected;
            break :blk owned_dir.?.handle;
        } else dir.handle;
        while (true) {
            const errno = posix.errno(posix.system.fsync(sync_handle));
            if (errno == .SUCCESS) return;
            if (errno == .INTR) continue;
            if (errno == .INVAL) return;
            if (comptime @hasField(posix.E, "NOTSUP")) {
                if (errno == .NOTSUP) return;
            }
            if (comptime @hasField(posix.E, "OPNOTSUPP")) {
                if (errno == .OPNOTSUPP) return;
            }
            return switch (errno) {
                .IO => error.InputOutput,
                .NOSPC => error.NoSpaceLeft,
                .DQUOT => error.DiskQuota,
                else => error.Unexpected,
            };
        }
    }
}

/// Load the atomically selected generation into caller-owned buffers, then
/// validate every manifest/section size, checksum, count, and version.
pub fn loadCurrent(
    dir: std.Io.Dir,
    io: std.Io,
    manifest_buffer: []u8,
    documents_buffer: []u8,
    lexical_buffer: []u8,
) !LoadedSnapshot {
    const manifest_encoded = try dir.readFile(io, current_manifest_file, manifest_buffer);
    const metadata = try manifest.decode(manifest_encoded);
    const documents_encoded = try dir.readFile(io, metadata.documents_file, documents_buffer);
    const lexical_encoded = try dir.readFile(io, metadata.lexical_file, lexical_buffer);
    try manifest.validateSnapshot(metadata, documents_encoded, lexical_encoded);
    return .{
        .metadata = metadata,
        .manifest_encoded = manifest_encoded,
        .documents_encoded = documents_encoded,
        .lexical_encoded = lexical_encoded,
    };
}

/// Read and validate the source section the current manifest names (S3-T1)
/// into `buffer` (at least `metadata.source_bytes` long). Null when the
/// generation binds none.
pub fn loadSource(dir: std.Io.Dir, io: std.Io, metadata: manifest.Manifest, buffer: []u8) !?[]u8 {
    if (!metadata.hasSource()) return null;
    if (buffer.len < metadata.source_bytes) return error.BufferTooSmall;
    const bytes = try dir.readFile(io, metadata.source_file, buffer[0..metadata.source_bytes]);
    try manifest.validateSource(metadata, bytes);
    return bytes;
}

/// Portable atomic file write: create a uniquely-named temporary file in
/// `dir` (`Dir.createFile` with `.exclusive = true`, i.e. plain
/// `open(O_CREAT|O_EXCL)`), write `bytes`, sync, then materialize it at
/// `filename` -- `dir.rename` (replacing) when `replace_existing` is true,
/// `dir.renamePreserve` (failing with `error.PathAlreadyExists` if
/// `filename` already exists, exactly as the immutable-section contract
/// requires) when false.
///
/// Deliberately does *not* use `Dir.createFileAtomic`: on Linux (Android
/// included), that function opens an *unnamed* temporary file with
/// `O_TMPFILE` whenever its `replace` option is false. Found on an Android
/// emulator (API 34/Android 14, S1-T2's builder): the app's SELinux policy denies
/// `O_TMPFILE` inside the app's own private data directory, so publishing
/// the immutable `documents-N.hybseg`/`lexical-N.hyblex` sections (and
/// therefore `ss_import_json`, `searchd index`, and `searchd index
/// --update`) failed with `AccessDenied` on-device even though the
/// identical code worked on macOS, Linux desktop, and every emulator
/// version tested before. This helper never issues `O_TMPFILE`, on any
/// platform -- it always goes straight to the named-temp-file-plus-rename
/// sequence that `Dir.createFileAtomic`/`File.Atomic.link` themselves only
/// fall back to once a named temp file already exists -- so behavior is
/// identical everywhere the library runs, including inside an Android
/// app's private storage. See `docs/publication-recovery.md`.
pub fn writeAtomicFile(
    dir: std.Io.Dir,
    io: std.Io,
    filename: []const u8,
    bytes: []const u8,
    replace_existing: bool,
) !void {
    try writeAtomicFileRecorded(dir, io, filename, bytes, replace_existing, null);
}

/// A section that may be a named scratch file (S6-T39 ruling 7 and 9, S6-T41
/// ruling 1). The file is known by identity: the descriptor the write holds is
/// synced, then the name is looked up without following a link and must be a
/// regular file with the inode and size of that descriptor, then the name is
/// renamed into place (no replacing, as every section), then the final name is
/// looked up the same way and must hold that file. If the name is gone or names
/// another file before the rename, the section is copied from the mapping into
/// the publish's own temporary exactly as 0.13.7 does and the wrong file is
/// never renamed. A name deleted after the check makes the rename fail with
/// `FileNotFound`, which takes the same copy. If a file was put at the name between the check and the
/// rename (a host's own doing: nothing may replace the engine's temporary while
/// a write may run), the check after the rename finds another file at the final
/// name: it is unlinked and the section is written from the mapping, so what is
/// published is the write's own bytes. Any other error of
/// the rename fails the publish, as any failed rename does. This is the identity
/// of the two section files of a write over an existing index; the publish's
/// other temporaries are renamed by name without it.
fn writeSectionRecorded(dir: std.Io.Dir, io: std.Io, filename: []const u8, bytes: []const u8, scratch: ?*write_scratch.Scratch, recorder: ?*Recorder) !Identity {
    if (scratch) |held| if (held.takeNamed(bytes)) |entry| {
        if (try renameNamed(dir, io, entry, filename, bytes, recorder)) |identity| return identity;
    };
    return writeAtomicIdentified(dir, io, filename, bytes, false, recorder);
}

/// The inode and size of a file the publish made: how the publish knows it
/// again by name (the device is not compared: a regular file at a name of the
/// folder is on the folder's device).
const Identity = struct {
    inode: std.Io.File.INode,
    size: u64,
    /// The descriptor of the file, open, when the publish made it and still
    /// holds it (see `releaseIdentity`); null for a named section, whose
    /// descriptor the write's scratch holds until the publish is over.
    file: ?std.Io.File = null,
};

/// Close the descriptor an identity holds, once.
fn releaseIdentity(io: std.Io, identity: *Identity) void {
    if (identity.file) |held| {
        held.close(io);
        identity.file = null;
        if (builtin.is_test) _ = @atomicRmw(usize, &test_held_files, .Sub, 1, .monotonic);
    }
}

/// Test-only: the descriptors the publish holds for the look before `MANIFEST`
/// (read by the tests; compiled out of a release build), and a hook that runs
/// just before that look with the number of files renamed into place.
pub var test_held_files: usize = 0;
pub var test_before_recheck: ?*const fn (usize) void = null;
/// Test-only: runs after a file is written again at the look before `MANIFEST`,
/// with the number of descriptors the publish then holds.
pub var test_after_rewrite: ?*const fn (usize) void = null;

/// A file the publish renamed into place, kept to be looked at again before
/// `MANIFEST` is written.
const Landed = struct { name: []const u8, bytes: []const u8, identity: Identity };

/// How many times this thread's publish wrote a file again from memory because
/// the file at a name was not the one it had made (S6-T45 ruling 7): the stage
/// output reads and zeroes it. A thread-local, as a write is one thread's.
pub threadlocal var copies_taken: usize = 0;

/// Test-only point of `writeAtomicIdentified`: after the file is synced, after
/// the look at the temporary's name, after the rename (the final name is not yet
/// looked at). It is read only in a test build.
pub const AtomicPoint = enum { synced, checked, renamed };
pub var test_atomic_hook: ?*const fn (AtomicPoint, []const u8, []const u8) void = null;

/// Whether `name` is, by a lookup that does not follow links, the regular file
/// of this inode and size, and the name is its only one. A second name of the
/// file (a hard link kept by another process, or a link at the temporary's name
/// that points to a hard link of the engine's file) is a way to write into it
/// later: the name is then no longer the engine's own entry (S6-T45 ruling 6,
/// the validation's V4), and the file is written again from memory.
fn holdsIdentity(dir: std.Io.Dir, io: std.Io, name: []const u8, identity: Identity) bool {
    const found = dir.statFile(io, name, .{ .follow_symlinks = false }) catch return false;
    return found.kind == .file and found.inode == identity.inode and found.size == identity.size and found.nlink == 1;
}

fn holdsFile(dir: std.Io.Dir, io: std.Io, name: []const u8, entry: *const write_scratch.Named) bool {
    return holdsIdentity(dir, io, name, .{ .inode = entry.inode, .size = entry.size });
}

/// The one place a file is synced: the call and the recorder's note of it are
/// one function, so no call site can sync without the note or note without the
/// sync (S6-T41 ruling 3, plant P8).
fn syncFileNoted(file: std.Io.File, io: std.Io, recorder: ?*Recorder, name: []const u8) !void {
    try syncFileReal(file, io);
    Recorder.note(recorder, .file_sync, name);
}

/// The real `fsync` of a file. Test builds only (S6-T41 ruling 14): the calls
/// are counted, so a test can show a write that passes no recorder syncs as
/// often as one that does, and the N-th call can be made to fail with
/// `InputOutput`, so a test can show that a failing sync fails the write. Both
/// lines are compiled out of a release build.
fn syncFileReal(file: std.Io.File, io: std.Io) !void {
    if (builtin.is_test) {
        write_scratch.test_file_syncs += 1;
        if (write_scratch.test_fail_file_sync_at == write_scratch.test_file_syncs) return error.InputOutput;
    }
    try file.sync(io);
}

/// The identity of the section's file once it is at `filename`, or null when the
/// section is to be written from the mapping instead.
fn renameNamed(dir: std.Io.Dir, io: std.Io, entry: *write_scratch.Named, filename: []const u8, bytes: []const u8, recorder: ?*Recorder) !?Identity {
    const file = entry.file orelse return null;
    if (builtin.is_test and write_scratch.test_refuse_named_sync) return error.NoSpaceLeft;
    try syncFileNoted(file, io, recorder, &entry.name);
    if (builtin.is_test) if (write_scratch.test_at_point) |hook| hook(.synced, entry.name);
    // The check is after the sync (S6-T41): a file put at the name while the
    // sync ran is seen here.
    if (!holdsFile(dir, io, &entry.name, entry)) {
        copies_taken += 1;
        return null;
    }
    if (builtin.is_test) if (write_scratch.test_at_point) |hook| hook(.checked, entry.name);
    // A name deleted after the check is the same deletion as one a moment
    // earlier: the section is written from the mapping (S6-T41 ruling 15).
    // Any other error of the rename fails the publish.
    dir.renamePreserve(&entry.name, dir, filename, io) catch |err| switch (err) {
        error.FileNotFound => {
            copies_taken += 1;
            return null;
        },
        else => |e| return e,
    };
    Recorder.note(recorder, .rename, filename);
    // Whatever the rename moved, the temporary's name is no longer in the folder.
    entry.state = .renamed;
    if (builtin.is_test) if (write_scratch.test_at_point) |hook| hook(.renamed, entry.name);
    // The final name must hold the file this write made. If it holds another
    // (one put at the temporary's name after the check), it is unlinked and the
    // section is written from the mapping: the write's own bytes.
    const own = Identity{ .inode = entry.inode, .size = entry.size };
    if (holdsIdentity(dir, io, filename, own)) return own;
    dir.deleteFile(io, filename) catch |err| switch (err) {
        error.FileNotFound => {},
        else => |e| return e,
    };
    copies_taken += 1;
    return try writeAtomicIdentified(dir, io, filename, bytes, false, recorder);
}

fn writeAtomicFileRecorded(
    dir: std.Io.Dir,
    io: std.Io,
    filename: []const u8,
    bytes: []const u8,
    replace_existing: bool,
    recorder: ?*Recorder,
) !void {
    var identity = try writeAtomicIdentified(dir, io, filename, bytes, replace_existing, recorder);
    releaseIdentity(io, &identity);
}

/// S6-T45 ruling 2: every temporary the publish renames is known by identity,
/// as the two section files are. The file is written and synced, and kept open
/// until its rename; its inode and size are read from the descriptor. Before
/// the rename the temporary's name, looked up without following links, must be
/// that file; after the rename the final name must be that file. A mismatch
/// before the rename leaves the foreign file where it is (the release or the
/// next sweep removes it) and the bytes are written again, once, to a new
/// temporary. A mismatch after a no-replace rename unlinks the final name (a
/// file that is not the engine's) and writes the bytes again once; after a
/// replacing rename (`MANIFEST`) the second write replaces the foreign file
/// atomically, so the name is never unlinked while it is the only copy of a
/// generation in force. A second mismatch fails the publish: `FileNotFound` (the
/// temporary was not the file, as a rename of a vanished name fails) or
/// `PathAlreadyExists` (the final name did not hold the file), and a file that
/// is not the engine's is not left at the final name.
fn writeAtomicIdentified(
    dir: std.Io.Dir,
    io: std.Io,
    filename: []const u8,
    bytes: []const u8,
    replace_existing: bool,
    recorder: ?*Recorder,
) !Identity {
    var mismatches: usize = 0;
    while (true) {
        const tmp_name = write_scratch.makeTempName(io);

        var file = dir.createFile(io, &tmp_name, .{ .exclusive = true }) catch |err| switch (err) {
            error.PathAlreadyExists => continue,
            else => |e| return e,
        };
        var file_open = true;
        var temp_exists = true;
        defer {
            if (file_open) file.close(io);
            if (temp_exists) dir.deleteFile(io, &tmp_name) catch {};
        }

        try file.writeStreamingAll(io, bytes);
        if (builtin.is_test) write_scratch.test_publish_bytes += bytes.len;
        try syncFileNoted(file, io, recorder, "");
        if (builtin.is_test) if (test_atomic_hook) |hook| hook(.synced, &tmp_name, filename);
        // The size of the identity is the bytes the write wrote (S6-T45 ruling
        // 15, as the named route's is); a file of another size after the write
        // and the sync was changed through its name: it is a mismatch.
        const stat = try file.stat(io);
        const own = Identity{ .inode = stat.inode, .size = bytes.len };

        var renamed = false;
        if (stat.size == bytes.len and holdsIdentity(dir, io, &tmp_name, own)) {
            if (builtin.is_test) if (test_atomic_hook) |hook| hook(.checked, &tmp_name, filename);
            const moved = if (replace_existing) dir.rename(&tmp_name, dir, filename, io) else dir.renamePreserve(&tmp_name, dir, filename, io);
            if (moved) |_| {
                renamed = true;
            } else |err| switch (err) {
                error.FileNotFound => {},
                else => |e| return e,
            }
        }
        if (!renamed) {
            mismatches += 1;
            if (mismatches >= 2) return error.FileNotFound;
            copies_taken += 1;
            continue;
        }
        temp_exists = false;
        Recorder.note(recorder, .rename, filename);
        if (builtin.is_test) if (test_atomic_hook) |hook| hook(.renamed, &tmp_name, filename);
        if (holdsIdentity(dir, io, filename, own)) {
            // The descriptor goes to the caller, which holds it until its own look is done.
            file_open = false;
            if (builtin.is_test) _ = @atomicRmw(usize, &test_held_files, .Add, 1, .monotonic);
            return .{ .inode = own.inode, .size = own.size, .file = file };
        }
        mismatches += 1;
        if (mismatches >= 2 or !replace_existing) {
            dir.deleteFile(io, filename) catch |err| switch (err) {
                error.FileNotFound => {},
                else => |e| return e,
            };
        }
        if (mismatches >= 2) return error.PathAlreadyExists;
        copies_taken += 1;
    }
}

const Fixture = struct {
    documents: [3]hybrid.Document,
    document_bytes: [512]u8,
    lexical_bytes: [2048]u8,
    document_length: usize,
    lexical_length: usize,

    fn init() !Fixture {
        var fixture = Fixture{
            .documents = .{
                .{ .id = "both", .text = "hybrid retrieval combines ranks", .vector = &.{ 0.8, 0.2 } },
                .{ .id = "lexical", .text = "hybrid hybrid exact", .vector = &.{ 0, 1 } },
                .{ .id = "semantic", .text = "meaning based result", .vector = &.{ 1, 0 } },
            },
            .document_bytes = undefined,
            .lexical_bytes = undefined,
            .document_length = 0,
            .lexical_length = 0,
        };
        fixture.document_length = (try segment.encode(&fixture.documents, &fixture.document_bytes)).len;
        var terms: [24]postings.TermEntry = undefined;
        var posting_storage: [32]postings.Posting = undefined;
        var lengths: [fixture.documents.len]u32 = undefined;
        var fills: [24]usize = undefined;
        const index = try postings.build(&fixture.documents, &terms, &posting_storage, &lengths, &fills);
        fixture.lexical_length = (try lexical_segment.encode(index, &fixture.lexical_bytes)).len;
        return fixture;
    }

    fn documentsEncoded(fixture: *Fixture) []u8 {
        return fixture.document_bytes[0..fixture.document_length];
    }

    fn lexicalEncoded(fixture: *Fixture) []u8 {
        return fixture.lexical_bytes[0..fixture.lexical_length];
    }

    fn encodeManifest(
        fixture: *Fixture,
        generation: u64,
        documents_file: []const u8,
        lexical_file: []const u8,
        output: []u8,
    ) ![]u8 {
        const metadata = try manifest.create(
            generation,
            "ascii-alnum-v1",
            "manual-test-vectors-v1",
            documents_file,
            lexical_file,
            fixture.documentsEncoded(),
            fixture.lexicalEncoded(),
        );
        return manifest.encode(metadata, output);
    }
};

test "publication atomically selects a complete generation" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    var fixture = try Fixture.init();
    var manifest_one_storage: [512]u8 = undefined;
    const manifest_one = try fixture.encodeManifest(1, "documents-1.hybseg", "lexical-1.hyblex", &manifest_one_storage);
    try publish(tmp.dir, io, manifest_one, fixture.documentsEncoded(), fixture.lexicalEncoded());

    var manifest_read_buffer: [512]u8 = undefined;
    var documents_read_buffer: [512]u8 = undefined;
    var lexical_read_buffer: [2048]u8 = undefined;
    const first = try loadCurrent(tmp.dir, io, &manifest_read_buffer, &documents_read_buffer, &lexical_read_buffer);
    try std.testing.expectEqual(@as(u64, 1), first.metadata.generation);

    var decoded_documents: [3]hybrid.Document = undefined;
    var vector_storage: [6]f32 = undefined;
    const documents = try segment.decode(first.documents_encoded, &decoded_documents, &vector_storage);
    var decoded_terms: [24]postings.TermEntry = undefined;
    var decoded_postings: [32]postings.Posting = undefined;
    var decoded_lengths: [3]u32 = undefined;
    const lexical_index = try lexical_segment.decode(first.lexical_encoded, &decoded_terms, &decoded_postings, &decoded_lengths);
    var score_storage: [3]f32 = undefined;
    const lexical_scores = try postings.scoreQuery(lexical_index, "hybrid", &score_storage, .{});
    var result_workspace: [3]hybrid.Result = undefined;
    const results = try hybrid.searchWithLexicalScores(&.{ 1, 0 }, documents, lexical_scores, &result_workspace, .{});
    try std.testing.expectEqualStrings("both", results[0].document_id);

    var manifest_two_storage: [512]u8 = undefined;
    const manifest_two = try fixture.encodeManifest(2, "documents-2.hybseg", "lexical-2.hyblex", &manifest_two_storage);
    try publish(tmp.dir, io, manifest_two, fixture.documentsEncoded(), fixture.lexicalEncoded());
    const second = try loadCurrent(tmp.dir, io, &manifest_read_buffer, &documents_read_buffer, &lexical_read_buffer);
    try std.testing.expectEqual(@as(u64, 2), second.metadata.generation);
    try std.testing.expectEqualStrings("documents-2.hybseg", second.metadata.documents_file);
}

test "failed immutable filename reuse leaves current generation unchanged" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    var fixture = try Fixture.init();
    var manifest_one_storage: [512]u8 = undefined;
    const manifest_one = try fixture.encodeManifest(1, "documents-1.hybseg", "lexical-1.hyblex", &manifest_one_storage);
    try publish(tmp.dir, io, manifest_one, fixture.documentsEncoded(), fixture.lexicalEncoded());

    var conflicting_storage: [512]u8 = undefined;
    const conflicting = try fixture.encodeManifest(2, "documents-1.hybseg", "lexical-1.hyblex", &conflicting_storage);
    try std.testing.expectError(error.PathAlreadyExists, publish(tmp.dir, io, conflicting, fixture.documentsEncoded(), fixture.lexicalEncoded()));

    var manifest_read_buffer: [512]u8 = undefined;
    var documents_read_buffer: [512]u8 = undefined;
    var lexical_read_buffer: [2048]u8 = undefined;
    const current = try loadCurrent(tmp.dir, io, &manifest_read_buffer, &documents_read_buffer, &lexical_read_buffer);
    try std.testing.expectEqual(@as(u64, 1), current.metadata.generation);
}

test "invalid snapshot is rejected before MANIFEST visibility" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    var fixture = try Fixture.init();
    var manifest_storage: [512]u8 = undefined;
    const manifest_encoded = try fixture.encodeManifest(1, "documents-1.hybseg", "lexical-1.hyblex", &manifest_storage);
    const documents_encoded = fixture.documentsEncoded();
    documents_encoded[documents_encoded.len - 1] ^= 0xff;
    try std.testing.expectError(error.InvalidDocumentSection, publish(tmp.dir, io, manifest_encoded, documents_encoded, fixture.lexicalEncoded()));
    try std.testing.expectError(error.FileNotFound, tmp.dir.openFile(io, current_manifest_file, .{}));
}

// S1-T3 (docs/tasks/S1-T3.md criterion 6, added by the orchestrator after
// S1-T2's builder found `ss_import_json` failing with AccessDenied on an
// Android emulator): `writeAtomicFile` must never depend on `O_TMPFILE`
// (SELinux denies it inside an app's private directory) and must leave no
// stray temp file behind, on both the success path and a `renamePreserve`
// failure.
test "writeAtomicFile materializes bytes at the destination and leaves no stray temp file" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const io = std.testing.io;

    try writeAtomicFile(tmp.dir, io, "dest.txt", "hello", false);

    var read_buffer: [16]u8 = undefined;
    const read_back = try tmp.dir.readFile(io, "dest.txt", &read_buffer);
    try std.testing.expectEqualStrings("hello", read_back);

    // Exactly one file exists: the destination itself. No leftover
    // 16-hex-character temp file from the create-temp/rename sequence.
    var count: usize = 0;
    var iterator = tmp.dir.iterate();
    while (try iterator.next(io)) |_| count += 1;
    try std.testing.expectEqual(@as(usize, 1), count);
}

test "writeAtomicFile with replace_existing=false fails closed and cleans up its temp file" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const io = std.testing.io;

    try writeAtomicFile(tmp.dir, io, "dest.txt", "first", false);
    try std.testing.expectError(error.PathAlreadyExists, writeAtomicFile(tmp.dir, io, "dest.txt", "second", false));

    // The original content is untouched, and the failed attempt's named
    // temp file was cleaned up rather than left as an orphan.
    var read_buffer: [16]u8 = undefined;
    const read_back = try tmp.dir.readFile(io, "dest.txt", &read_buffer);
    try std.testing.expectEqualStrings("first", read_back);

    var count: usize = 0;
    var iterator = tmp.dir.iterate();
    while (try iterator.next(io)) |_| count += 1;
    try std.testing.expectEqual(@as(usize, 1), count);
}

test "writeAtomicFile with replace_existing=true overwrites and leaves no stray temp file" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const io = std.testing.io;

    try writeAtomicFile(tmp.dir, io, "dest.txt", "first", true);
    try writeAtomicFile(tmp.dir, io, "dest.txt", "second-and-longer", true);

    var read_buffer: [32]u8 = undefined;
    const read_back = try tmp.dir.readFile(io, "dest.txt", &read_buffer);
    try std.testing.expectEqualStrings("second-and-longer", read_back);

    var count: usize = 0;
    var iterator = tmp.dir.iterate();
    while (try iterator.next(io)) |_| count += 1;
    try std.testing.expectEqual(@as(usize, 1), count);
}

// S2-T5 bar (a): the directory is fsynced after the section renames and
// again after the MANIFEST rename, in that order, with every file synced
// before its own rename. The recorder observes the real publish; removing
// either `syncDirectory` call from `publishRecorded` makes this fail.
test "publish syncs the directory after the section renames and again after MANIFEST" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    var fixture = try Fixture.init();
    var manifest_storage: [512]u8 = undefined;
    const manifest_encoded = try fixture.encodeManifest(1, "documents-1.hybseg", "lexical-1.hyblex", &manifest_storage);

    var recorder = Recorder{};
    try publishRecorded(tmp.dir, io, manifest_encoded, fixture.documentsEncoded(), fixture.lexicalEncoded(), &recorder);

    const K = Recorder.Kind;
    const expected = [_]struct { kind: K, name: []const u8 }{
        .{ .kind = .file_sync, .name = "" },
        .{ .kind = .rename, .name = "documents-1.hybseg" },
        .{ .kind = .file_sync, .name = "" },
        .{ .kind = .rename, .name = "lexical-1.hyblex" },
        .{ .kind = .dir_sync, .name = "" },
        .{ .kind = .file_sync, .name = "" },
        .{ .kind = .rename, .name = "MANIFEST" },
        .{ .kind = .dir_sync, .name = "" },
    };
    const entries = recorder.slice();
    try std.testing.expectEqual(expected.len, entries.len);
    for (expected, entries) |want, got| {
        try std.testing.expectEqual(want.kind, got.kind);
        try std.testing.expectEqualStrings(want.name, got.nameSlice());
    }
}

test "syncDirectory succeeds on a real directory handle" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    try syncDirectory(tmp.dir, std.testing.io, null);
}

fn manifestBytes(dir: std.Io.Dir, io: std.Io, buffer: []u8) ![]u8 {
    return dir.readFile(io, current_manifest_file, buffer);
}

// S2-T5 rework (a): the second directory sync fails after MANIFEST was
// renamed in. The error is returned, but the new generation stays complete.
test "failed directory sync after MANIFEST keeps the new generation complete" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    var fixture = try Fixture.init();
    var m1: [512]u8 = undefined;
    const manifest_one = try fixture.encodeManifest(1, "documents-1.hybseg", "lexical-1.hyblex", &m1);
    try publish(tmp.dir, io, manifest_one, fixture.documentsEncoded(), fixture.lexicalEncoded());

    var m2: [512]u8 = undefined;
    const manifest_two = try fixture.encodeManifest(2, "documents-2.hybseg", "lexical-2.hyblex", &m2);
    var recorder = Recorder{ .fail_dir_sync = 2 };
    try std.testing.expectError(error.InputOutput, publishRecorded(tmp.dir, io, manifest_two, fixture.documentsEncoded(), fixture.lexicalEncoded(), &recorder));

    var mb: [512]u8 = undefined;
    try std.testing.expectEqualSlices(u8, manifest_two, try manifestBytes(tmp.dir, io, &mb));
    _ = try tmp.dir.statFile(io, "documents-2.hybseg", .{});
    _ = try tmp.dir.statFile(io, "lexical-2.hyblex", .{});
    var manifest_read: [512]u8 = undefined;
    var documents_read: [512]u8 = undefined;
    var lexical_read: [2048]u8 = undefined;
    const loaded = try loadCurrent(tmp.dir, io, &manifest_read, &documents_read, &lexical_read);
    try std.testing.expectEqual(@as(u64, 2), loaded.metadata.generation);
}

// S2-T5 rework (b): the first directory sync fails, before MANIFEST moves.
// MANIFEST is byte-identical, the old generation answers, and the new
// section files are cleaned up.
test "failed directory sync before MANIFEST leaves it untouched and cleans new sections" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const io = std.testing.io;
    var fixture = try Fixture.init();
    var m1: [512]u8 = undefined;
    const manifest_one = try fixture.encodeManifest(1, "documents-1.hybseg", "lexical-1.hyblex", &m1);
    try publish(tmp.dir, io, manifest_one, fixture.documentsEncoded(), fixture.lexicalEncoded());

    var m2: [512]u8 = undefined;
    const manifest_two = try fixture.encodeManifest(2, "documents-2.hybseg", "lexical-2.hyblex", &m2);
    var recorder = Recorder{ .fail_dir_sync = 1 };
    try std.testing.expectError(error.InputOutput, publishRecorded(tmp.dir, io, manifest_two, fixture.documentsEncoded(), fixture.lexicalEncoded(), &recorder));

    var mb: [512]u8 = undefined;
    try std.testing.expectEqualSlices(u8, manifest_one, try manifestBytes(tmp.dir, io, &mb));
    try std.testing.expectError(error.FileNotFound, tmp.dir.statFile(io, "documents-2.hybseg", .{}));
    try std.testing.expectError(error.FileNotFound, tmp.dir.statFile(io, "lexical-2.hyblex", .{}));
    var manifest_read: [512]u8 = undefined;
    var documents_read: [512]u8 = undefined;
    var lexical_read: [2048]u8 = undefined;
    const loaded = try loadCurrent(tmp.dir, io, &manifest_read, &documents_read, &lexical_read);
    try std.testing.expectEqual(@as(u64, 1), loaded.metadata.generation);
    var count: usize = 0;
    var iterator = tmp.dir.iterate();
    while (try iterator.next(io)) |_| count += 1;
    try std.testing.expectEqual(@as(usize, 3), count); // MANIFEST, documents-1, lexical-1 (no temp files)
}
