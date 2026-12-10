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
    try writeSectionRecorded(dir, io, metadata.documents_file, documents_encoded, scratch, recorder);
    errdefer if (!manifest_visible) dir.deleteFile(io, metadata.documents_file) catch {};
    try writeSectionRecorded(dir, io, metadata.lexical_file, lexical_encoded, scratch, recorder);
    errdefer if (!manifest_visible) dir.deleteFile(io, metadata.lexical_file) catch {};
    if (source_encoded) |bytes| {
        try writeAtomicFileRecorded(dir, io, metadata.source_file, bytes, false, recorder);
    }
    errdefer if (!manifest_visible and source_encoded != null) dir.deleteFile(io, metadata.source_file) catch {};
    if (metadata.filename) |f| {
        try writeAtomicFileRecorded(dir, io, f.catalog_file, catalog.?, false, recorder);
        errdefer if (!manifest_visible) dir.deleteFile(io, f.catalog_file) catch {};
        try writeAtomicFileRecorded(dir, io, f.lexical_file, filename_lexical.?, false, recorder);
    }
    errdefer if (!manifest_visible) {
        if (metadata.filename) |f| {
            dir.deleteFile(io, f.catalog_file) catch {};
            dir.deleteFile(io, f.lexical_file) catch {};
        }
    };
    if (metadata.state) |state| try writeAtomicFileRecorded(dir, io, state.file, state_encoded.?, false, recorder);
    errdefer if (!manifest_visible) {
        if (metadata.state) |state| dir.deleteFile(io, state.file) catch {};
    };
    if (profile_binding) |binding| try writeAtomicFileRecorded(dir, io, binding.file, profile_encoded.?, false, recorder);
    errdefer if (!manifest_visible) {
        if (profile_binding) |binding| dir.deleteFile(io, binding.file) catch {};
    };
    // Make both section renames durable before MANIFEST can name them.
    try syncDirectory(dir, io, recorder);
    try writeAtomicFileRecorded(dir, io, current_manifest_file, manifest_encoded, true, recorder);
    manifest_visible = true;
    // Make the MANIFEST rename itself durable before acknowledging. If this
    // fails the error is returned (the generation is visible but not known
    // to be durable), and the complete generation stays on disk.
    try syncDirectory(dir, io, recorder);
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
fn writeSectionRecorded(dir: std.Io.Dir, io: std.Io, filename: []const u8, bytes: []const u8, scratch: ?*write_scratch.Scratch, recorder: ?*Recorder) !void {
    if (scratch) |held| if (held.takeNamed(bytes)) |entry| {
        if (try renameNamed(dir, io, entry, filename, bytes, recorder)) return;
    };
    return writeAtomicFileRecorded(dir, io, filename, bytes, false, recorder);
}

/// Whether `name` is, by a lookup that does not follow links, the regular file
/// of this inode and size.
fn holdsFile(dir: std.Io.Dir, io: std.Io, name: []const u8, entry: *const write_scratch.Named) bool {
    const found = dir.statFile(io, name, .{ .follow_symlinks = false }) catch return false;
    return found.kind == .file and found.inode == entry.inode and found.size == entry.size;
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

fn renameNamed(dir: std.Io.Dir, io: std.Io, entry: *write_scratch.Named, filename: []const u8, bytes: []const u8, recorder: ?*Recorder) !bool {
    const file = entry.file orelse return false;
    if (builtin.is_test and write_scratch.test_refuse_named_sync) return error.NoSpaceLeft;
    try syncFileNoted(file, io, recorder, &entry.name);
    if (builtin.is_test) if (write_scratch.test_at_point) |hook| hook(.synced, entry.name);
    // The check is after the sync (S6-T41): a file put at the name while the
    // sync ran is seen here.
    if (!holdsFile(dir, io, &entry.name, entry)) return false;
    if (builtin.is_test) if (write_scratch.test_at_point) |hook| hook(.checked, entry.name);
    // A name deleted after the check is the same deletion as one a moment
    // earlier: the section is written from the mapping (S6-T41 ruling 15).
    // Any other error of the rename fails the publish.
    dir.renamePreserve(&entry.name, dir, filename, io) catch |err| switch (err) {
        error.FileNotFound => return false,
        else => |e| return e,
    };
    Recorder.note(recorder, .rename, filename);
    // Whatever the rename moved, the temporary's name is no longer in the folder.
    entry.state = .renamed;
    if (builtin.is_test) if (write_scratch.test_at_point) |hook| hook(.renamed, entry.name);
    // The final name must hold the file this write made. If it holds another
    // (one put at the temporary's name after the check), it is unlinked and the
    // section is written from the mapping: the write's own bytes.
    if (holdsFile(dir, io, filename, entry)) return true;
    dir.deleteFile(io, filename) catch |err| switch (err) {
        error.FileNotFound => {},
        else => |e| return e,
    };
    try writeAtomicFileRecorded(dir, io, filename, bytes, false, recorder);
    return true;
}

fn writeAtomicFileRecorded(
    dir: std.Io.Dir,
    io: std.Io,
    filename: []const u8,
    bytes: []const u8,
    replace_existing: bool,
    recorder: ?*Recorder,
) !void {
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
        file.close(io);
        file_open = false;

        if (replace_existing) {
            try dir.rename(&tmp_name, dir, filename, io);
        } else {
            try dir.renamePreserve(&tmp_name, dir, filename, io);
        }
        Recorder.note(recorder, .rename, filename);
        temp_exists = false;
        return;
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
