//! Shared "open a published generation for querying" logic (S1-T1), factored
//! out of `main.zig`'s original `serveSnapshot` so the new `query`/`evidence`
//! CLI commands and the BM25 cross-language conformance test can open a
//! snapshot the same way `serve` always has, without duplicating the
//! manifest-decode/buffer-sizing boilerplate.
const std = @import("std");
const engine = @import("engine.zig");
const hybrid = @import("hybrid.zig");
const manifest = @import("manifest.zig");
const postings = @import("postings.zig");
const publication = @import("publication.zig");
const scope = @import("scope.zig");
const segment = @import("segment.zig");
const source_section = @import("source.zig");
const filename_field = @import("filename_field.zig");
const lexical_segment = @import("lexical_segment.zig");

/// S4-T9: the two allocators of an open. `blocks` gives the exact blocks a
/// handle keeps (the open's, `OpenBlock`; later the source section's and the
/// filename sections' at their first use), each one allocation of the size
/// the manifest states, so none of them pays an arena's geometric growth;
/// `close` frees them. `arena` gives the rest (the parsed meta, the folder,
/// the per-load tables), released wholesale by the owner. A one-shot caller
/// passes one allocator for both (`Allocators.one`), usually an arena,
/// discarded wholesale with everything in it.
pub const Allocators = struct {
    blocks: std.mem.Allocator,
    arena: std.mem.Allocator,

    pub fn one(allocator: std.mem.Allocator) Allocators {
        return .{ .blocks = allocator, .arena = allocator };
    }
};

/// Open the current published generation in `dir`. All returned buffers
/// (and the decoded `Engine`) are allocated from `allocator`; the intended
/// use is a one-shot CLI command or test with an arena, discarded wholesale.
pub fn open(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir) !engine.Engine {
    return openFrom(allocator, io, .{ .dir = dir });
}

/// S6-T2: a generation's sections held in memory, never published
/// (`searchd search`: `apply.buildDetached`'s `Built`). The opens below read
/// them where `open` and `openScoped` read a directory's files; the decoded
/// engine points into them, so they must outlive it.
pub const Sections = struct {
    manifest: []const u8,
    documents: []const u8,
    lexical: []const u8,
    source: ?[]const u8 = null,
    catalog: ?[]const u8 = null,
    filename_lexical: ?[]const u8 = null,
};

/// Where an open reads the generation: a directory's current generation, or
/// sections in memory (S6-T2).
const From = union(enum) {
    dir: std.Io.Dir,
    memory: Sections,
};

/// S6-T2: `open` over sections in memory (the same checks, decode and
/// eager loads; nothing is read from disk).
pub fn openDetached(allocator: std.mem.Allocator, io: std.Io, sections: Sections) !engine.Engine {
    return openFrom(allocator, io, .{ .memory = sections });
}

fn openFrom(allocator: std.mem.Allocator, io: std.Io, from: From) !engine.Engine {
    // A one-shot open has no `close`, so it reads the sections (S6-T35).
    const loaded = try loadEngine(.one(allocator), io, from, .{}, false);
    var opened = loaded.engine;
    if (loaded.metadata.meta.len != 0) opened.roots = (try manifest.parseMeta(allocator, loaded.metadata.meta)).roots;
    // The one-shot open is eager: it also loads the filename sections now
    // (`openScoped` defers them to the first filename query, S4-T2 R4).
    if (loaded.metadata.filename) |f| switch (from) {
        .dir => |dir| {
            const catalog_file = try dir.openFile(io, f.catalog_file, .{});
            defer catalog_file.close(io);
            const lexical_file = try dir.openFile(io, f.lexical_file, .{});
            defer lexical_file.close(io);
            opened.filename_decoded = try filename_field.load(allocator, io, catalog_file, lexical_file, loaded.metadata, opened.documents, opened.lexical_index);
        },
        .memory => |sections| {
            const catalog = sections.catalog orelse return error.FileNotFound;
            const lexical = sections.filename_lexical orelse return error.FileNotFound;
            opened.filename_decoded = try filename_field.loadBytes(allocator, catalog, lexical, loaded.metadata, opened.documents, opened.lexical_index);
        },
    };
    // S3-T2: one pass over sections 4 and 5, so `find` reads only its own
    // terms' ordinals and its hits' offsets.
    if (opened.lexical_index.positions != null) opened.position_tables = try postings.buildPositionTables(allocator, opened.lexical_index);
    return opened;
}

const Loaded = struct {
    engine: engine.Engine,
    metadata: manifest.Manifest,
    /// S6-T7: the documents section's bytes (in the open block, or the
    /// caller's in memory): a `HYBSRC02` source section is bound to its
    /// file table (`scope.Loads.documents_encoded`).
    documents_encoded: []const u8,
};

/// S6-T48: whether this generation's lexical section is opened with its
/// dictionary encoded (`HYBLEX03`/`HYBLEX04`, which the manifest's flag names
/// and `validateSnapshotHeaders` checks against the section's header).
pub fn encodedLayout(metadata: manifest.Manifest) bool {
    return metadata.lexical_v3 and lexical_segment.encodedHandles();
}

/// S4-T9: where each part of the open's one block lies, from the manifest's
/// counts: the decoded tables (`hybrid.Document` × `document_count`, the
/// vectors, `postings.TermEntry` × `term_count`, `postings.Posting` ×
/// `posting_count`, the `u32` document lengths), each at its own alignment,
/// then the manifest's bytes and the documents and lexical sections as read
/// (S6-T35: a section that is mapped has no area here: its count is zero).
/// Nothing is reserved for a section the open does not read: the source
/// section and the filename sections get blocks of their own at their first
/// use (`scope.Loads`).
pub const OpenBlock = struct {
    documents: usize,
    terms: usize,
    vectors: usize,
    postings: usize,
    document_lengths: usize,
    manifest: usize,
    documents_section: usize,
    lexical_section: usize,
    /// The block's length in bytes.
    total: usize,

    pub fn of(metadata: manifest.Manifest, manifest_bytes: usize) error{IndexTooLarge}!OpenBlock {
        var size: usize = 0;
        const vector_count = std.math.mul(usize, metadata.document_count, metadata.vector_dimensions) catch
            return error.IndexTooLarge;
        var block: OpenBlock = undefined;
        block.documents = try place(&size, hybrid.Document, metadata.document_count);
        block.terms = try place(&size, postings.TermEntry, metadata.term_count);
        block.vectors = try place(&size, f32, vector_count);
        block.postings = try place(&size, postings.Posting, metadata.posting_count);
        block.document_lengths = try place(&size, u32, metadata.document_count);
        block.manifest = try place(&size, u8, manifest_bytes);
        block.documents_section = try place(&size, u8, metadata.documents_bytes);
        block.lexical_section = try place(&size, u8, metadata.lexical_bytes);
        block.total = size;
        return block;
    }

    fn place(size: *usize, comptime T: type, count: usize) error{IndexTooLarge}!usize {
        const start = std.mem.alignForward(usize, size.*, @alignOf(T));
        const bytes = std.math.mul(usize, count, @sizeOf(T)) catch return error.IndexTooLarge;
        size.* = std.math.add(usize, start, bytes) catch return error.IndexTooLarge;
        return start;
    }

    fn slice(comptime T: type, block: engine.OpenBlockBytes, offset: usize, count: usize) []T {
        if (count == 0) return &.{};
        const first: [*]T = @ptrCast(@alignCast(block.ptr + offset));
        return first[0..count];
    }
};

/// The manifest and the document and lexical sections, each section's
/// checksum computed once (S4-T1; `publication.loadCurrent` followed by
/// `Engine.open` computed it three times), with every check of
/// `manifest.validateSnapshot` and `Engine.open`.
///
/// S4-T9: everything the open keeps of them is one exact block from
/// `allocators.blocks` (`OpenBlock`), owned by the engine
/// (`Engine.open_block`) and freed by `close`; before, one arena request
/// held the two sections, and the arena sized its block at about 1.5 times
/// that (`docs/tasks/S4-T8.md`). The manifest is read once into a buffer of
/// its own, through the one handle whose `stat` sized it, and decoded and
/// checksummed there (its counts size the block). The bytes are then copied
/// into the block and the decoded value is moved onto the copy
/// (`manifest.rebind`, S6-T64); that buffer is freed before the open returns.
/// One checksum is enough: the file is read once, and the copy is a `@memcpy`
/// of the bytes the check was made on.
///
/// S6-T35: with `map` set (the scoped opens, which have a `close`) the
/// documents and lexical section files are mapped read-only and private
/// instead of read, and everything is decoded from the mappings (the
/// checksum check reads each page once, before anything is decoded). The
/// engine owns the mappings (`Engine.mapped_sections`) and `close` unmaps
/// them. A section whose mapping fails (the call refuses, the file system
/// does not support it, the address space is short, a file shorter than the
/// manifest says) is not an error here: it is read into the block as before
/// and the open's answers are the same (`mapSection`).
fn loadEngine(allocators: Allocators, io: std.Io, from: From, options: engine.Engine.OpenOptions, map: bool) !Loaded {
    const dir = switch (from) {
        .dir => |dir| dir,
        .memory => |sections| return loadEngineMemory(allocators, io, sections, options),
    };
    const blocks = allocators.blocks;
    const manifest_read = try readManifest(blocks, io, dir);
    defer blocks.free(manifest_read.buffer);
    const manifest_first = manifest_read.bytes;
    const decoded = try manifest.decode(manifest_first);
    var sized = decoded;
    const documents_map: ?engine.MappedBytes = if (map) mapSection(io, dir, sized.documents_file, sized.documents_bytes, 0) else null;
    errdefer if (documents_map) |m| unmap(m);
    const lexical_map: ?engine.MappedBytes = if (map) mapSection(io, dir, sized.lexical_file, sized.lexical_bytes, 1) else null;
    errdefer if (lexical_map) |m| unmap(m);
    // A mapped section has no area in the block.
    if (documents_map != null) sized.documents_bytes = 0;
    if (lexical_map != null) sized.lexical_bytes = 0;
    // S6-T48: an encoded dictionary has no term or posting arrays.
    if (encodedLayout(sized)) {
        sized.term_count = 0;
        sized.posting_count = 0;
    }
    const layout = try OpenBlock.of(sized, manifest_first.len);

    const block = try blocks.alignedAlloc(u8, .fromByteUnits(engine.open_block_alignment), layout.total);
    errdefer blocks.free(block);
    const manifest_encoded = block[layout.manifest..][0..manifest_first.len];
    @memcpy(manifest_encoded, manifest_first);
    const metadata = manifest.rebind(decoded, manifest_first, manifest_encoded);

    // PR #21's slab reserved the source section's buffer and S4-T2 R4 the
    // filename sections' beside the two sections read here; S4-T9 reserves
    // neither: each is one exact block at its first use (`scope.Loads`).
    const snapshot = publication.LoadedSnapshot{
        .metadata = metadata,
        .manifest_encoded = manifest_encoded,
        .documents_encoded = documents_map orelse try dir.readFile(io, metadata.documents_file, block[layout.documents_section..][0..metadata.documents_bytes]),
        .lexical_encoded = lexical_map orelse try dir.readFile(io, metadata.lexical_file, block[layout.lexical_section..][0..metadata.lexical_bytes]),
    };
    if (@import("builtin").is_test) if (test_loaded_snapshot) |hook| hook(snapshot);
    // S3-T4 (S3-T1 finding 2): the source section is not read here, and a
    // lost or damaged one does not fail the open: `query`, `find` and every
    // other operation that never reads it keep working, and only the
    // source-reading operations (`read_span`, `outline`) answer `CAPACITY`
    // (`openSource` reports why). A writer still treats it as a missing
    // section and heals it (`index --update`, `apply_changes`).
    var loaded = try decodeLoaded(allocators, io, block, layout, snapshot, options);
    if (documents_map) |m| loaded.engine.mapped_sections[0] = m;
    if (lexical_map) |m| loaded.engine.mapped_sections[1] = m;
    return loaded;
}

/// S6-T35, test builds only: which sections' mappings are refused, as a file
/// system that does not support `mmap` or an exhausted address space would
/// (ruling 12; documents, lexical). The open then reads each refused section
/// as before; one refused and one mapped is a mixed open (ruling 24).
pub var test_refuse_map: [2]bool = .{ false, false };

/// S6-T65 (S6-T64 T3), test builds only: handed the snapshot an open from a folder loaded, so a test
/// can read it after the open has returned.
pub var test_loaded_snapshot: ?*const fn (publication.LoadedSnapshot) void = null;

const map_supported = switch (@import("builtin").os.tag) {
    .windows, .wasi, .freestanding => false,
    else => true,
};

/// S6-T35: `name`'s first `len` bytes mapped read-only and private, or null
/// when they cannot be (the caller then reads the file, and a file shorter
/// than the manifest says fails there as it always did). Never an error.
/// `which` is 0 for the documents section and 1 for the lexical one.
fn mapSection(io: std.Io, dir: std.Io.Dir, name: []const u8, len: usize, which: usize) ?engine.MappedBytes {
    if (!map_supported or len == 0) return null;
    if (@import("builtin").is_test and test_refuse_map[which]) return null;
    const file = dir.openFile(io, name, .{}) catch return null;
    defer file.close(io);
    const stat = file.stat(io) catch return null;
    if (stat.size < len) return null;
    const range = mapReadOnly(file.handle, len) orelse return null;
    adviseWillNeed(range, .open, which);
    return range;
}

/// S6-T35 (ruling 22): `mmap` through the system's own interface, every
/// refusal whatever answered with null (the fallback of ruling 12). Zig
/// 0.16's `std.posix.mmap` returns an error for ACCES, TXTBSY, PERM, AGAIN,
/// NODEV, MFILE, NFILE, NOMEM and EXIST and for any other value through
/// `unexpectedErrno`, but marks **BADF, OVERFLOW and INVAL `unreachable`**,
/// which in a release build is undefined behaviour if a file system or a
/// kernel ever answers one of them; here no value is special, so none can be.
/// With the platform's libc a refusal is `MAP_FAILED`; without it, a negative
/// errno in the result.
pub fn mapReadOnly(fd: std.posix.fd_t, len: usize) ?engine.MappedBytes {
    const posix = std.posix;
    const prot: posix.PROT = .{ .READ = true };
    const flags: posix.MAP = .{ .TYPE = .PRIVATE };
    const mmap_symbol = if (posix.lfs64_abi) posix.system.mmap64 else posix.system.mmap;
    const result = mmap_symbol(null, len, prot, @bitCast(flags), fd, 0);
    if (@import("builtin").link_libc) {
        if (result == std.c.MAP_FAILED) return null;
        return @as([*]align(std.heap.page_size_min) const u8, @ptrCast(@alignCast(result)))[0..len];
    }
    if (posix.errno(result) != .SUCCESS) return null;
    return @as([*]align(std.heap.page_size_min) const u8, @ptrFromInt(result))[0..len];
}

/// Who asks for the advice of `adviseWillNeed`: an update that maps a section of
/// the previous generation (`apply.zig`, `mapOrRead`) or a handle that maps one
/// (`mapSection`).
pub const AdviceSite = enum { update, open };

/// S6-T53 (ruling 11, packaged as 0.13.14 by ruling 10): tells the system that
/// the whole of a range this code just mapped will be read, so it may fetch
/// the pages ahead of the checksum passes that read every page of it in order
/// (`madvise`, `WILLNEED`). It is advice: the raw system call is used because
/// `std.posix.madvise` marks a bad descriptor `unreachable`, and every result
/// is ignored, with no error path, no log line and no change to what a
/// refused map or a failed read does. `which` is the section's index (the
/// update's five, the open's two); it is only counted by the test hook.
pub fn adviseWillNeed(range: engine.MappedBytes, site: AdviceSite, which: usize) void {
    if (range.len == 0) return;
    if (@import("builtin").is_test) test_advice_site = .{ @intFromEnum(site), which };
    // S6-T55 rulings 1 and 9: one call expression for every build. The function is chosen at compile time (the
    // recording hook in a test build, the system's `madvise` otherwise), so a test that sees this line's
    // arguments sees the arguments of the call that ships. The result is ignored in every build.
    const callee = if (@import("builtin").is_test) test_madvise else std.posix.system.madvise;
    _ = callee(@constCast(range.ptr), range.len, std.posix.MADV.WILLNEED);
}

/// The system call's own signature and result (a C `int` through the platform's libc, a `usize` with a
/// negative errno through the kernel's call), for the test hook.
const SystemMadvise = @typeInfo(@TypeOf(std.posix.system.madvise)).@"fn";
const AdviceAddress = SystemMadvise.params[0].type.?;
const AdviceResult = SystemMadvise.return_type.?;

/// Test hooks of `adviseWillNeed` (S6-T53 rulings 12 and 20, S6-T55 ruling 1): `test_madvise` is the function
/// a test build calls in place of the system call; the default records the call (its count per site and
/// section, and the address, length and advice value it was really given) and forwards it, or, when
/// `test_advice_refused` is set, refuses it as the platform reports a refusal (-1 and `errno` through the
/// libc, a negative errno through the kernel's call), so that a result a caller started to use would show.
/// `test_advice_site` is the site and section of the call in progress, set by `adviseWillNeed`.
pub const AdviceSeen = struct { address: usize = 0, len: usize = 0, advice: u32 = 0 };
pub var test_advice_calls: [2][5]u32 = .{ .{ 0, 0, 0, 0, 0 }, .{ 0, 0, 0, 0, 0 } };
pub const no_advice_seen: [2][5]AdviceSeen = @splat(@splat(.{}));
pub var test_advice_seen: [2][5]AdviceSeen = no_advice_seen;
pub var test_advice_refused: bool = false;
var test_advice_site: [2]usize = .{ 0, 0 };
pub const MadviseFn = fn (address: AdviceAddress, len: usize, advice: u32) AdviceResult;
pub var test_madvise: *const MadviseFn = &recordingMadvise;

fn recordingMadvise(address: AdviceAddress, len: usize, advice: u32) AdviceResult {
    const site = test_advice_site[0];
    const which = test_advice_site[1];
    test_advice_calls[site][which] += 1;
    test_advice_seen[site][which] = .{ .address = @intFromPtr(address), .len = len, .advice = advice };
    if (test_advice_refused) {
        if (@import("builtin").link_libc) {
            std.c._errno().* = @intFromEnum(std.c.E.NOMEM);
            return -1;
        }
        return @bitCast(-@as(isize, @intFromEnum(std.posix.E.NOMEM)));
    }
    // Test-only code, seen by no test: the hook's own forwarding to the system. What the system receives in a
    // shipped build is the argument list of the one call line in `adviseWillNeed`, which the tests see through this hook.
    return std.posix.system.madvise(address, len, advice);
}

/// S6-T35 (ruling 22): `munmap` of a range this open mapped. `std.posix.munmap`
/// marks EINVAL and ENOMEM `unreachable` and any other value a panic or
/// `unreachable`; here the result is read and a failure is ignored: the
/// range then stays mapped (address space and the file's pages held until
/// the process ends, nothing read or written through it), which is a leak and
/// not a fault. `close` has no way to report it and nothing a caller could do.
/// S6-T35 rework 2 (ruling 32): in a Debug build and in the test builds a
/// failed unmap is a panic, because the range is one this code mapped, so a
/// failure can only mean a wrong address or length of ours; in a release build
/// the branch is not compiled (`comptime`), so the shipped `close` is as before.
pub fn unmap(bytes: engine.MappedBytes) void {
    if (bytes.len == 0) return;
    const result = std.posix.system.munmap(bytes.ptr, bytes.len);
    if (comptime (@import("builtin").mode == .Debug or @import("builtin").is_test)) {
        if (std.posix.errno(result) != .SUCCESS) @panic("snapshot_open.unmap: munmap failed on a range this open mapped");
    }
}

/// S6-T13: `MANIFEST` read whole from one open. The buffer is sized by a
/// `stat` of the handle that is then read, so a publish that renames a new
/// `MANIFEST` in between leaves the read on the file this open opened (the
/// old generation, whole). Before, the size came from one open and the bytes
/// from a second open by name, and a new `MANIFEST` longer than the old came
/// back cut to the old size (`Truncated`; `manifest_read_test.zig`).
/// `buffer` is the stat's size, to be freed whole; `bytes` is what was read
/// (shorter only if the file shrank in place, which `manifest.decode` refuses
/// as it refuses any cut `MANIFEST`). S6-T9: also the writer's previous-state
/// read (`incremental_state.resolvePointer`, `loadBound`).
pub const ManifestRead = struct { buffer: []u8, bytes: []u8 };

/// S6-T59, test builds only: how many reads of `MANIFEST` have returned bytes, through this
/// function or through `apply`'s whole-file read of that name.
pub var test_manifest_reads: std.atomic.Value(usize) = .init(0);

pub fn readManifest(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir) !ManifestRead {
    const file = try dir.openFile(io, publication.current_manifest_file, .{});
    defer file.close(io);
    const stat = try file.stat(io);
    const size = std.math.cast(usize, stat.size) orelse return error.IndexTooLarge;
    const buffer = try allocator.alloc(u8, size);
    errdefer allocator.free(buffer);
    // As `std.Io.Dir.readFile` reads, but through this handle.
    var reader = file.reader(io, &.{});
    const length = reader.interface.readSliceShort(buffer) catch |err| switch (err) {
        error.ReadFailed => return reader.err.?,
    };
    if (@import("builtin").is_test) _ = test_manifest_reads.fetchAdd(1, .monotonic);
    return .{ .buffer = buffer, .bytes = buffer[0..length] };
}

/// S6-T2: `loadEngine` over sections in memory: the manifest is copied into
/// the block as from its file, and the documents and lexical sections are
/// used in place, so the block holds the decoded tables and the manifest
/// (`OpenBlock`'s layout with the two section areas empty). Then the same
/// checks and decode (`decodeLoaded`).
fn loadEngineMemory(allocators: Allocators, io: std.Io, sections: Sections, options: engine.Engine.OpenOptions) !Loaded {
    var tables_only = try manifest.decode(sections.manifest);
    tables_only.documents_bytes = 0;
    tables_only.lexical_bytes = 0;
    if (encodedLayout(tables_only)) {
        tables_only.term_count = 0;
        tables_only.posting_count = 0;
    }
    const layout = try OpenBlock.of(tables_only, sections.manifest.len);
    const block = try allocators.blocks.alignedAlloc(u8, .fromByteUnits(engine.open_block_alignment), layout.total);
    errdefer allocators.blocks.free(block);
    const manifest_encoded = block[layout.manifest..][0..sections.manifest.len];
    @memcpy(manifest_encoded, sections.manifest);
    // The section lengths are checked against the manifest by `openWith`
    // (`manifest.validateSnapshotHeaders`). `LoadedSnapshot` holds read-only
    // slices (S6-T35), so the sections are used in place, not copied.
    return decodeLoaded(allocators, io, block, layout, .{
        .metadata = try manifest.decode(manifest_encoded),
        .manifest_encoded = manifest_encoded,
        .documents_encoded = sections.documents,
        .lexical_encoded = sections.lexical,
    }, options);
}

/// The decode both loads share: `Engine.openWith` into the block's tables.
/// S6-T4: a `HYBLEX03` section's decoded term text (its header's
/// `term_text_bytes`, unknown until the section is read, so not in the
/// block) comes from `arena`; v1 and v2 terms stay slices of the section.
fn decodeLoaded(allocators: Allocators, io: std.Io, block: engine.OpenBlockBytes, layout: OpenBlock, snapshot: publication.LoadedSnapshot, initial_options: engine.Engine.OpenOptions) !Loaded {
    const metadata = snapshot.metadata;
    const vector_count = metadata.document_count * metadata.vector_dimensions; // checked by `OpenBlock.of`
    var options = initial_options;
    const arena = allocators.arena;
    options.term_text_allocator = arena;
    options.documents_allocator = arena;
    if (encodedLayout(metadata)) options.encoded = .{ .io = io, .allocator = allocators.blocks };
    var opened = try engine.Engine.openWith(
        snapshot,
        OpenBlock.slice(hybrid.Document, block, layout.documents, metadata.document_count),
        OpenBlock.slice(f32, block, layout.vectors, vector_count),
        OpenBlock.slice(postings.TermEntry, block, layout.terms, metadata.term_count),
        OpenBlock.slice(postings.Posting, block, layout.postings, metadata.posting_count),
        OpenBlock.slice(u32, block, layout.document_lengths, metadata.document_count),
        options,
    );
    opened.open_block = block;

    // The policy comes from the manifest; `index_status` reports it without
    // reading the sections.
    opened.filename_index_enabled = metadata.filename != null;
    if (metadata.filename) |f| opened.filename_policy_id = f.policy_id;
    return .{ .engine = opened, .metadata = metadata, .documents_encoded = snapshot.documents_encoded };
}

/// The current generation's manifest and source section (S3-T1), validated
/// against the manifest and opened with a path index, or `source == null`
/// when the generation retains no source bytes (a v1 manifest or a v2
/// manifest without the flag): `read_span`/`outline` then answer
/// `CAPACITY` "re-index required: source absent". Buffers from `allocator`.
pub const OpenedSource = struct {
    metadata: manifest.Manifest,
    source: ?source_section.Section,
    /// S3-T4: the manifest binds a source section that could not be read
    /// or did not validate (a lost file, a wrong size, a bad checksum): the
    /// error's name. `source` is then null.
    source_error: ?[]const u8 = null,
};

pub fn openSource(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir) !OpenedSource {
    // S6-T13: one open, as `loadEngine`.
    const manifest_encoded = (try readManifest(allocator, io, dir)).bytes;
    const metadata = try manifest.decode(manifest_encoded);
    if (!metadata.hasSource()) return .{ .metadata = metadata, .source = null };
    const buffer = try allocator.alloc(u8, metadata.source_bytes);
    const bytes = (publication.loadSource(dir, io, metadata, buffer) catch |err|
        return .{ .metadata = metadata, .source = null, .source_error = @errorName(err) }).?;
    // S6-T7: a `HYBSRC02` section is bound to the documents section.
    var bound: ?source_section.Bound = null;
    if (std.mem.startsWith(u8, bytes, "HYBSRC02")) {
        const documents_encoded = try allocator.alloc(u8, metadata.documents_bytes);
        _ = try dir.readFile(io, metadata.documents_file, documents_encoded);
        const header = try segment.inspect(documents_encoded);
        if (header.checksum != metadata.documents_checksum) return error.DocumentSectionChecksumMismatch;
        const documents = try segment.decodeInspectedWith(documents_encoded, header, try allocator.alloc(hybrid.Document, header.document_count), try allocator.alloc(f32, header.document_count * header.vector_dimensions), allocator, true);
        bound = .{ .documents_encoded = documents_encoded, .documents = documents };
    }
    const section = source_section.openIndexedBound(allocator, bytes, bound) catch |err| switch (err) {
        error.OutOfMemory => return err,
        else => return .{ .metadata = metadata, .source = null, .source_error = @errorName(err) },
    };
    return .{ .metadata = metadata, .source = section };
}

/// S3-T3: the current generation with its roots, pending files, source
/// section and visible-scope statistics (`scope.Folder`). For the scoped
/// operations of `service.ScopedService`. Everything from `allocator`.
///
/// S4-T1: a lazy open. It validates the manifest and the document and
/// lexical sections (each checksum once) and decodes what `index_status`
/// needs; the source section (opened here, read at first use), the
/// statistics groups and the position tables (with the validation of the
/// lexical section's positions and offsets) load at first use through
/// `folder.loads` (`scope.Loads`). The engine's `statistics` and
/// `position_tables` stay null: an operation that needs them asks the
/// folder (`service.zig`), and until then nothing reads the positions.
/// `folder.close()` releases the source section's file handle.
pub const Scoped = struct {
    engine: engine.Engine,
    folder: *scope.Folder,
};

pub fn openScoped(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir) !Scoped {
    return openScopedWith(.one(allocator), io, dir);
}

/// S4-T9: `openScoped` with the exact blocks from `allocators.blocks` (the
/// handle's parent allocator: `ss_open`'s C allocator, `rpc.Generation`'s
/// `gpa`) and the rest from `allocators.arena`. The owner calls `close`
/// before it releases the arena.
pub fn openScopedWith(allocators: Allocators, io: std.Io, dir: std.Io.Dir) !Scoped {
    return openScopedFrom(allocators, io, .{ .dir = dir });
}

/// S6-T2: `openScoped` over sections in memory: the same checks, decode and
/// scope data; the source and filename sections are checked and decoded
/// from their bytes at their first use, as from their files.
pub fn openScopedDetached(allocator: std.mem.Allocator, io: std.Io, sections: Sections) !Scoped {
    return openScopedFrom(.one(allocator), io, .{ .memory = sections });
}

fn openScopedFrom(allocators: Allocators, io: std.Io, from: From) !Scoped {
    const allocator = allocators.arena;
    const loaded = try loadEngine(allocators, io, from, .{ .validate_positions = false }, true);
    errdefer releaseOpen(loaded.engine, allocators.blocks);
    var opened_engine = loaded.engine;
    const metadata = loaded.metadata;
    const meta: ?manifest.Meta = if (metadata.meta.len != 0) try manifest.parseMeta(allocator, metadata.meta) else null;
    opened_engine.roots = if (meta) |m| m.roots else &scope.legacy_roots;
    const loads = try allocator.create(scope.Loads);
    loads.* = .{
        .io = io,
        .allocator = allocator,
        .blocks = allocators.blocks,
        .documents = opened_engine.documents,
        .documents_encoded = loaded.documents_encoded,
        .index = opened_engine.lexical_index,
        .source_bytes = metadata.source_bytes,
        .source_checksum = metadata.source_checksum,
        .xxh3_sections = metadata.xxh3_sections,
    };
    if (metadata.hasSource()) switch (from) {
        .dir => |dir| if (dir.openFile(io, metadata.source_file, .{})) |file| {
            loads.source_file = file;
        } else |err| {
            // A lost file is known now: the source is unavailable from the
            // start, exactly as a failed load would leave it.
            loads.source_error = @errorName(err);
            loads.source_done.store(true, .release);
        },
        // S6-T2: the bytes, checked at the first use as the file's would be.
        .memory => |sections| if (sections.source) |bytes| {
            loads.source_memory = bytes;
        } else {
            loads.source_error = "FileNotFound";
            loads.source_done.store(true, .release);
        },
    } else {
        loads.source_done.store(true, .release);
    }
    errdefer if (loads.source_file) |file| file.close(io);
    // S4-T2 R4: the filename sections' files, opened (not read) like the
    // source section's, so the first filename query reads this generation's
    // own bytes even after a writer pruned them.
    if (metadata.filename) |f| switch (from) {
        .dir => |dir| {
            loads.filename_manifest = metadata;
            loads.filename_catalog_file = dir.openFile(io, f.catalog_file, .{}) catch |err| blk: {
                loads.filename_error = err;
                break :blk null;
            };
            if (loads.filename_error == null) loads.filename_lexical_file = dir.openFile(io, f.lexical_file, .{}) catch |err| blk: {
                loads.filename_error = err;
                break :blk null;
            };
        },
        .memory => |sections| {
            loads.filename_manifest = metadata;
            if (sections.catalog != null and sections.filename_lexical != null) {
                loads.filename_catalog_memory = sections.catalog;
                loads.filename_lexical_memory = sections.filename_lexical;
            } else loads.filename_error = error.FileNotFound;
        },
    };
    errdefer if (loads.filename_catalog_file) |file| file.close(io);
    errdefer if (loads.filename_lexical_file) |file| file.close(io);
    // S6-T28: the profile section's file, opened (not read) like the source
    // section's. A generation built in memory (S6-T2) writes none.
    loads.profile_binding = manifest.profileBinding(allocator, metadata.meta) catch |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        error.InvalidMeta => blk: {
            loads.profile_error = "InvalidMeta";
            break :blk null;
        },
    };
    if (loads.profile_binding) |binding| switch (from) {
        .dir => |dir| if (dir.openFile(io, binding.file, .{})) |file| {
            loads.profile_file = file;
        } else |err| {
            loads.profile_error = @errorName(err);
        },
        .memory => loads.profile_error = "FileNotFound",
    };
    errdefer if (loads.profile_file) |file| file.close(io);
    const folder = try allocator.create(scope.Folder);
    folder.* = try scope.Folder.build(allocator, meta, loads);
    folder.has_positions = metadata.has_positions;
    folder.source_bound = metadata.hasSource();
    opened_engine.folder = folder;
    return .{ .engine = opened_engine, .folder = folder };
}

/// S4-T9: release what `openScopedWith` keeps outside its arena: the files
/// (`scope.Folder.close`) and the exact blocks (the source and filename
/// sections' when a first use loaded them, `scope.Folder.releaseBlocks`,
/// then the open's), through the allocator the open was given. Nothing of the opened generation may be used afterwards;
/// the arena is the owner's to release after this.
pub fn close(opened_engine: engine.Engine, folder: *const scope.Folder) void {
    folder.close();
    folder.releaseBlocks();
    releaseOpen(opened_engine, folder.loads.blocks);
}

/// The open's block, then (S6-T35) the section mappings the decoded engine
/// pointed into: nothing of the engine may be used afterwards.
fn releaseOpen(opened_engine: engine.Engine, blocks: std.mem.Allocator) void {
    if (opened_engine.lexical_index.dictionary) |dictionary| dictionary.destroy();
    if (opened_engine.open_block) |block| blocks.free(block);
    for (opened_engine.mapped_sections) |mapped| unmap(mapped);
}

test "open reproduces a published demo generation" {
    const chunker = @import("chunker.zig");
    const indexer = @import("indexer.zig");

    const allocator = std.testing.allocator;
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();

    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const io = std.testing.io;

    try tmp.dir.writeFile(io, .{ .sub_path = "note.md", .data = "search evidence combines lexical and semantic ranks\n" });
    try tmp.dir.createDir(io, "out", .default_dir);
    var out_dir = try tmp.dir.openDir(io, "out", .{});
    defer out_dir.close(io);

    _ = try indexer.indexFolder(arena, io, tmp.dir, out_dir, .v2, 1, chunker.default_max_chars, chunker.default_overlap_lines, .{});

    const opened = try open(arena, io, out_dir);
    try std.testing.expectEqualStrings("analyzer-v2", opened.analyzer_id);
    try std.testing.expectEqual(@as(usize, 1), opened.documents.len);
}

// S6-T35 (rulings 11 and 12): the scoped open maps the documents and
// lexical section files; a mapping that is refused is not an error, the
// open reads the section into the block as before, and the answers are the
// same. The refusal is forced by `test_refuse_map`.
test "S6-T35: a scoped open maps the documents and lexical sections; a refused mapping reads them and answers the same" {
    const chunker = @import("chunker.zig");
    const indexer = @import("indexer.zig");

    const allocator = std.testing.allocator;
    var shared_state = std.heap.ArenaAllocator.init(allocator);
    defer shared_state.deinit();
    const shared = shared_state.allocator();

    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const io = std.testing.io;
    try tmp.dir.writeFile(io, .{ .sub_path = "note.md", .data = "# Tides\n\nsearch evidence combines lexical and semantic ranks\n\n## Harbour\n\nthe tide table for the harbour walk evidence\n" });
    try tmp.dir.writeFile(io, .{ .sub_path = "list.txt", .data = "flour\neggs\nthe blue folder with search notes\n" });
    try tmp.dir.createDir(io, "out", .default_dir);
    var out_dir = try tmp.dir.openDir(io, "out", .{});
    defer out_dir.close(io);
    _ = try indexer.indexFolder(shared, io, tmp.dir, out_dir, .v2, 1, chunker.default_max_chars, chunker.default_overlap_lines, .{});

    var answers: [2][]const u8 = undefined;
    for ([_]bool{ false, true }, 0..) |refuse, which| {
        test_refuse_map = .{ refuse, refuse };
        defer test_refuse_map = .{ false, false };
        var arena_state = std.heap.ArenaAllocator.init(allocator);
        defer arena_state.deinit();
        const arena = arena_state.allocator();
        // The block comes from the testing allocator: a block `close` does not
        // free fails this test as a leak.
        const opened = try openScopedWith(.{ .blocks = allocator, .arena = arena }, io, out_dir);
        defer close(opened.engine, opened.folder);
        const mapped = opened.engine.mapped_sections;
        try std.testing.expectEqual(!refuse, mapped[0].len != 0);
        try std.testing.expectEqual(!refuse, mapped[1].len != 0);
        const results = try engine.queryOneShot(opened.engine, arena, "search evidence", 5);
        try std.testing.expect(results.len > 0);
        var text: std.ArrayList(u8) = .empty;
        for (results) |result| {
            const e = opened.engine.evidence(result);
            try text.print(arena, "{s}|{d}|{s}\n", .{ e.chunk_id, result.lexical_score, e.content });
        }
        answers[which] = try shared.dupe(u8, text.items);
    }
    try std.testing.expectEqualStrings(answers[0], answers[1]);
}

// S6-T35 (ruling 12): a section file shorter than the manifest says is never
// mapped (a page past its end would fault): the open reads it and fails as it
// always did, with or without the mapping.
test "S6-T35: a documents file shorter than its manifest fails the open the same with or without a mapping" {
    const chunker = @import("chunker.zig");
    const indexer = @import("indexer.zig");

    const allocator = std.testing.allocator;
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const io = std.testing.io;
    try tmp.dir.writeFile(io, .{ .sub_path = "note.md", .data = "search evidence combines lexical and semantic ranks\n" });
    try tmp.dir.createDir(io, "out", .default_dir);
    var out_dir = try tmp.dir.openDir(io, "out", .{});
    defer out_dir.close(io);
    _ = try indexer.indexFolder(arena, io, tmp.dir, out_dir, .v2, 1, chunker.default_max_chars, chunker.default_overlap_lines, .{});
    const metadata = try manifest.decode(try out_dir.readFileAlloc(io, publication.current_manifest_file, arena, .unlimited));
    const bytes = try out_dir.readFileAlloc(io, metadata.documents_file, arena, .unlimited);
    try out_dir.writeFile(io, .{ .sub_path = metadata.documents_file, .data = bytes[0 .. bytes.len - 1] });

    var errors: [2]anyerror = undefined;
    for ([_]bool{ false, true }, 0..) |refuse, which| {
        test_refuse_map = .{ refuse, refuse };
        defer test_refuse_map = .{ false, false };
        errors[which] = if (openScopedWith(.{ .blocks = allocator, .arena = arena }, io, out_dir)) |opened| blk: {
            close(opened.engine, opened.folder);
            break :blk error.OpenedACutFile;
        } else |err| err;
    }
    try std.testing.expect(errors[0] != error.OpenedACutFile);
    try std.testing.expectEqual(errors[1], errors[0]);
}

// S6-T35 rework 1 (ruling 22): refusals that `std.posix.mmap` treats as
// `unreachable` (BADF, INVAL, OVERFLOW) are answered with null here, in every
// build mode: a bad descriptor, a length of zero (EINVAL) and a length no
// address space holds (ENOMEM, or EINVAL where the length is out of range).
test "S6-T35: a mapping the system refuses, whatever the reason, is null and never undefined behaviour" {
    if (!map_supported) return error.SkipZigTest;
    try std.testing.expect(mapReadOnly(-1, 4096) == null);
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    try tmp.dir.writeFile(io, .{ .sub_path = "f", .data = "0123456789" });
    const file = try tmp.dir.openFile(io, "f", .{});
    defer file.close(io);
    try std.testing.expect(mapReadOnly(file.handle, 0) == null);
    try std.testing.expect(mapReadOnly(file.handle, std.math.maxInt(usize) - 8191) == null);
    // And it maps when it should.
    const mapped = mapReadOnly(file.handle, 10) orelse return error.TestUnexpectedResult;
    defer unmap(mapped);
    try std.testing.expectEqualStrings("0123456789", mapped);
}
