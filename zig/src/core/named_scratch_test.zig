//! S6-T39 (rulings 9, 12, 13, 14, 15): what the publish taking the merge's own
//! file owes the host, shown by tests that fail with a plant.
//!
//! 9.  The two section files are known by identity: a name deleted, replaced
//!     by another file or by a symbolic link before the publish makes the
//!     publish copy from the mapping, and the write writes every file a write
//!     with no scratch writes.
//! 12. The sweep unlinks a name of the temporary shape only if it is a regular
//!     file by a lookup that does not follow links and no `MANIFEST` binds it;
//!     each refusal is a test.
//! 13. A kill, placed (a forked child of the test ends, `_exit`, at one step of
//!     a named file's life: created, written, synced, renamed), leaves the
//!     previous generation to a reader and names of known number and size; the
//!     next write removes every name of the shape and publishes.
//! 14. The `Recorder` of a real write shows the file synced is the file renamed,
//!     once each, and the bytes written to the folder show no second write.
//! 15. For the platforms where a full disk cannot be made without privilege
//!     (GitHub's Linux runner) a refused `fsync` of a named section stands in:
//!     the write fails with `NoSpaceLeft`, nothing is published and no name of
//!     the shape remains. The real full folder is the opt-in Python test
//!     `tests/test_write_scratch_full_folder.py` (macOS, a disk image in a
//!     scratch folder, no privilege).
//!
//! S6-T41 (rulings 1 to 3): the identity check is after the sync and there is a
//! check after the rename (a file put at a temporary's name after the first
//! check is never published), and the tests the reviews of S6-T39 found missing.
const std = @import("std");
const apply = @import("apply.zig");
const lifecycle = @import("lifecycle.zig");
const manifest = @import("manifest.zig");
const publication = @import("publication.zig");
const snapshot_open = @import("snapshot_open.zig");
const write_scratch = @import("write_scratch.zig");
const wm = @import("write_mapping_test.zig");

const io = std.testing.io;
const Name = [write_scratch.temp_name_len]u8;

fn resetSeams() void {
    write_scratch.test_refuse = .{ false, false, false, false };
    write_scratch.test_refuse_from_file = 0;
    write_scratch.test_refuse_write_after = 0;
    write_scratch.test_at_point = null;
    write_scratch.test_refuse_named_sync = false;
    write_scratch.test_file_syncs = 0;
    write_scratch.test_fail_file_sync_at = 0;
    lifecycle.test_sweep_unlink_fails = false;
    publication.test_recorder = null;
    publication.test_atomic_hook = null;
    publication.test_before_recheck = null;
    publication.test_after_rewrite = null;
    at_armed = false;
    at_done = 0;
    swap_active = false;
    apply.test_refuse_scratch = false;
    apply.test_before_publish = null;
}

fn tempNames(allocator: std.mem.Allocator, dir: std.Io.Dir) ![]const []const u8 {
    var names = std.ArrayList([]const u8).empty;
    var it = dir.iterate();
    while (try it.next(io)) |entry| {
        if (write_scratch.isTempName(entry.name)) try names.append(allocator, try allocator.dupe(u8, entry.name));
    }
    return names.toOwnedSlice(allocator);
}

fn exists(dir: std.Io.Dir, name: []const u8) bool {
    _ = dir.statFile(io, name, .{ .follow_symlinks = false }) catch return false;
    return true;
}

/// The third request over a folder with two generations, with `hook` as the
/// publish's hook, and the folder's listing afterwards (the lock aside).
const Reference = struct { listing: []const u8, generation: u64, documents: u64 };

fn reference(allocator: std.mem.Allocator) !Reference {
    resetSeams();
    apply.test_refuse_scratch = true;
    defer resetSeams();
    var prepared = try wm.Prepared.init(allocator, 2);
    defer prepared.deinit();
    const third = (try wm.requests(allocator))[2];
    const report = try wm.okReport(try apply.applyChanges(allocator, io, prepared.out, third, .{ .keep_generations = 2 }));
    return .{ .listing = try wm.listing(allocator, prepared.out), .generation = report.generation, .documents = report.documents };
}

var recorded: [2]Name = undefined;
var recorded_count: usize = 0;
var hook_dir: ?std.Io.Dir = null;
var hook_mode: enum { delete, replace, symlink } = .delete;

fn recordCreated(point: write_scratch.Point, name: Name) void {
    if (point != .created) return;
    if (recorded_count < recorded.len) recorded[recorded_count] = name;
    recorded_count += 1;
}

/// At the publish: the lexical section's file (the first made) is deleted,
/// replaced by a file of other bytes, or replaced by a symbolic link.
fn spoilLexical() void {
    const dir = hook_dir orelse return;
    dir.deleteFile(io, &recorded[0]) catch return;
    switch (hook_mode) {
        .delete => {},
        .replace => dir.writeFile(io, .{ .sub_path = &recorded[0], .data = "a file of another host, of other bytes" }) catch return,
        .symlink => dir.symLink(io, "documents-1.hybseg", &recorded[0], .{}) catch return,
    }
}

test "S6-T39 ruling 9: a section file deleted, replaced by another file or by a link before the publish is copied from the mapping and the write writes the same files" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    for ([_]@TypeOf(hook_mode){ .delete, .replace, .symlink }) |mode| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        hook_mode = mode;
        hook_dir = prepared.out;
        defer hook_dir = null;
        recorded_count = 0;
        write_scratch.test_at_point = recordCreated;
        apply.test_before_publish = spoilLexical;
        var recorder = publication.Recorder{};
        publication.test_recorder = &recorder;
        const third = (try wm.requests(arena))[2];
        const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 2), recorded_count);
        try std.testing.expectEqual(expected.generation, report.generation);
        // The same bytes as a write with no scratch; no name of the shape left (what a host put at it is removed too).
        try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        // The documents' file was synced and renamed (a file_sync that carries its name). The lexical section's
        // descriptor was synced too (S6-T41: the check is after the sync), then the name failed the check and the
        // section was written by the publish's own temporary (a sync that carries no name): three named-or-not
        // syncs for the two sections, and one rename fewer than syncs.
        var synced_named: usize = 0;
        var syncs: usize = 0;
        var renames: usize = 0;
        for (recorder.slice()) |entry| {
            if (entry.kind == .file_sync) syncs += 1;
            if (entry.kind == .rename) renames += 1;
            if (entry.kind == .file_sync and write_scratch.isTempName(entry.nameSlice())) {
                synced_named += 1;
                try std.testing.expect(std.mem.eql(u8, &recorded[1], entry.nameSlice()) or std.mem.eql(u8, &recorded[0], entry.nameSlice()));
            }
        }
        try std.testing.expectEqual(@as(usize, 2), synced_named);
        try std.testing.expectEqual(renames + 1, syncs);
    }
}

fn plant(dir: std.Io.Dir, name: []const u8, data: []const u8) !void {
    try dir.writeFile(io, .{ .sub_path = name, .data = data });
}

test "S6-T39 ruling 12: the sweep unlinks a regular file of the exact shape and nothing else" {
    defer resetSeams();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const dir = tmp.dir;
    // The one that goes.
    try plant(dir, "ss-tmp-0123456789abcdef.part", "leftover");
    // A directory, a symbolic link (to a file outside the name's reach), the shape of older versions, a name one
    // character off in each direction, upper-case digits, an upper-case shape, a prefix and a suffix.
    try dir.createDir(io, "ss-tmp-1111111111111111.part", .default_dir);
    try plant(dir, "target.txt", "the link's target keeps its bytes");
    try dir.symLink(io, "target.txt", "ss-tmp-2222222222222222.part", .{});
    const stay = [_][]const u8{
        "3333333333333333",
        "ss-tmp-444444444444444.part",
        "ss-tmp-44444444444444445.part",
        "ss-tmp-4444444444444444.partx",
        "ss-tmp-4444444444444444.par",
        "xss-tmp-4444444444444444.part",
        "ss-tmp-4444444444444444",
        "ss-tmp-ABCDEF0123456789.part",
        "ss-tmp-abcdefG123456789.part",
        "SS-TMP-fedcba9876543210.PART",
        "._ss-tmp-0123456789abcdef.part",
    };
    for (stay) |name| try plant(dir, name, "a host's file");
    const report = lifecycle.sweepTemporaries(dir, io);
    try std.testing.expectEqual(@as(usize, 1), report.removed);
    try std.testing.expectEqual(@as(usize, 0), report.failed);
    try std.testing.expect(!exists(dir, "ss-tmp-0123456789abcdef.part"));
    for (stay) |name| try std.testing.expect(exists(dir, name));
    try std.testing.expect(exists(dir, "ss-tmp-1111111111111111.part"));
    try std.testing.expect(exists(dir, "ss-tmp-2222222222222222.part"));
    var buffer: [64]u8 = undefined;
    try std.testing.expectEqualStrings("the link's target keeps its bytes", try dir.readFile(io, "target.txt", &buffer));
    // An unlink that fails is counted and ignored.
    try plant(dir, "ss-tmp-5555555555555555.part", "x");
    lifecycle.test_sweep_unlink_fails = true;
    const failed = lifecycle.sweepTemporaries(dir, io);
    try std.testing.expectEqual(@as(usize, 1), failed.failed);
    try std.testing.expect(exists(dir, "ss-tmp-5555555555555555.part"));
}

test "S6-T39 ruling 12: a leftover that is a second link to a published section loses its name and the section stays whole" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    const before = try wm.listing(arena, prepared.out);
    try std.Io.Dir.hardLink(prepared.out, "documents-2.hybseg", prepared.out, "ss-tmp-aaaaaaaaaaaaaaaa.part", io, .{});
    const stat = try prepared.out.statFile(io, "documents-2.hybseg", .{});
    try std.testing.expect(stat.nlink >= 2);
    const report = lifecycle.sweepTemporaries(prepared.out, io);
    try std.testing.expectEqual(@as(usize, 1), report.removed);
    try std.testing.expectEqualStrings(before, try wm.listing(arena, prepared.out));
    const after = try prepared.out.statFile(io, "documents-2.hybseg", .{});
    try std.testing.expectEqual(@as(@TypeOf(after.nlink), 1), after.nlink);
}

test "S6-T39 ruling 12: a name the current MANIFEST binds is never swept, whatever its shape" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    // A caller's own manifest (`publishSerialized`'s) may name any safe file: here the documents section.
    const encoded = try prepared.out.readFileAlloc(io, "MANIFEST", arena, .unlimited);
    var metadata = try manifest.decode(encoded);
    const bound = "ss-tmp-bbbbbbbbbbbbbbbb.part";
    try prepared.out.rename(metadata.documents_file, prepared.out, bound, io);
    metadata.documents_file = bound;
    const output = try arena.alloc(u8, encoded.len + 256);
    try prepared.out.writeFile(io, .{ .sub_path = "MANIFEST", .data = try manifest.encode(metadata, output) });
    try plant(prepared.out, "ss-tmp-cccccccccccccccc.part", "a leftover");
    const report = lifecycle.sweepTemporaries(prepared.out, io);
    try std.testing.expectEqual(@as(usize, 1), report.removed);
    try std.testing.expect(exists(prepared.out, bound));
    try std.testing.expect(!exists(prepared.out, "ss-tmp-cccccccccccccccc.part"));
}

test "S6-T39 ruling 12: every write that takes the lease sweeps, before it builds, and an unlink that fails does not fail it" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    try plant(prepared.out, "ss-tmp-dddddddddddddddd.part", "left by a killed write");
    try plant(prepared.out, "7777777777777777", "left by 0.13.7 and never removed");
    const third = (try wm.requests(arena))[2];
    lifecycle.test_sweep_unlink_fails = true;
    _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    try std.testing.expect(exists(prepared.out, "ss-tmp-dddddddddddddddd.part"));
    lifecycle.test_sweep_unlink_fails = false;
    const fourth = (try wm.requests(arena))[4];
    _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, fourth, .{ .keep_generations = 2 }));
    try std.testing.expect(!exists(prepared.out, "ss-tmp-dddddddddddddddd.part"));
    try std.testing.expect(exists(prepared.out, "7777777777777777"));
    // The lease helper that `import-json` and the prune take sweeps too.
    try plant(prepared.out, "ss-tmp-eeeeeeeeeeeeeeee.part", "x");
    var lease = (try lifecycle.acquireWriter(prepared.out, io)).?;
    lease.release(io);
    try std.testing.expect(!exists(prepared.out, "ss-tmp-eeeeeeeeeeeeeeee.part"));
}

test "S6-T39 ruling 14: the file synced is the file renamed, once each, and the call writes the two sections once" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    recorded_count = 0;
    write_scratch.test_at_point = recordCreated;
    var recorder = publication.Recorder{};
    publication.test_recorder = &recorder;
    write_scratch.test_named_bytes = 0;
    write_scratch.test_publish_bytes = 0;
    const third = (try wm.requests(arena))[2];
    const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    try std.testing.expectEqual(@as(usize, 2), recorded_count);
    // recorded[0]: the lexical section's file (made first); recorded[1]: the documents'. The publish does the
    // documents first: sync of its file, rename to `documents-N`, then the same for the lexical section.
    const entries = recorder.slice();
    try std.testing.expect(entries.len >= 8);
    try std.testing.expectEqual(publication.Recorder.Kind.file_sync, entries[0].kind);
    try std.testing.expectEqualSlices(u8, &recorded[1], entries[0].nameSlice());
    try std.testing.expectEqual(publication.Recorder.Kind.rename, entries[1].kind);
    const documents_name = try std.fmt.allocPrint(arena, "documents-{d}.hybseg", .{report.generation});
    const lexical_name = try std.fmt.allocPrint(arena, "lexical-{d}.hyblex", .{report.generation});
    try std.testing.expectEqualStrings(documents_name, entries[1].nameSlice());
    try std.testing.expectEqual(publication.Recorder.Kind.file_sync, entries[2].kind);
    try std.testing.expectEqualSlices(u8, &recorded[0], entries[2].nameSlice());
    try std.testing.expectEqualStrings(lexical_name, entries[3].nameSlice());
    // Each name synced once: no other sync carries a temporary's shape and none repeats.
    var named_syncs: usize = 0;
    var syncs: usize = 0;
    var renames: usize = 0;
    for (entries) |entry| switch (entry.kind) {
        .file_sync => {
            syncs += 1;
            if (write_scratch.isTempName(entry.nameSlice())) named_syncs += 1;
        },
        .rename => renames += 1,
        .dir_sync => {},
    };
    try std.testing.expectEqual(@as(usize, 2), named_syncs);
    try std.testing.expectEqual(syncs, renames);
    // The last entries are the order of the publish: directory sync, MANIFEST synced and renamed, directory sync.
    try std.testing.expectEqual(publication.Recorder.Kind.dir_sync, entries[entries.len - 4].kind);
    try std.testing.expectEqualStrings("MANIFEST", entries[entries.len - 2].nameSlice());
    try std.testing.expectEqual(publication.Recorder.Kind.dir_sync, entries[entries.len - 1].kind);
    // Bytes: the merge wrote the two sections once (into their own files); the publish and the pointer wrote what
    // is built in memory (source, state, profile, `MANIFEST`, `INDEX-STATE.json`) and not the two sections.
    var sections: u64 = 0;
    var others: u64 = 0;
    var it = prepared.out.iterate();
    const suffix = try std.fmt.allocPrint(arena, "-{d}.", .{report.generation});
    while (try it.next(io)) |entry| {
        if (entry.kind != .file) continue;
        const size = (try prepared.out.statFile(io, entry.name, .{})).size;
        if (std.mem.eql(u8, entry.name, documents_name) or std.mem.eql(u8, entry.name, lexical_name)) {
            sections += size;
        } else if (std.mem.eql(u8, entry.name, "MANIFEST") or std.mem.eql(u8, entry.name, "INDEX-STATE.json") or std.mem.indexOf(u8, entry.name, suffix) != null) {
            others += size;
        }
    }
    try std.testing.expectEqual(sections, write_scratch.test_named_bytes);
    try std.testing.expectEqual(others, write_scratch.test_publish_bytes);
}

test "S6-T39 ruling 15: a refused sync of a named section (a full disk) fails the write cleanly: nothing published, no name left" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    const before = try wm.listing(arena, prepared.out);
    write_scratch.test_refuse_named_sync = true;
    const third = (try wm.requests(arena))[2];
    try std.testing.expectError(error.NoSpaceLeft, apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    try std.testing.expectEqualStrings(before, try wm.listing(arena, prepared.out));
    try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
    try std.testing.expectEqual(@as(usize, 0), write_scratch.test_files_open);
    write_scratch.test_refuse_named_sync = false;
    _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
}

// --- ruling 13: a kill, placed -------------------------------------------

var kill_point: write_scratch.Point = .created;
var kill_occurrence: usize = 1;
var seen_points: [@typeInfo(write_scratch.Point).@"enum".fields.len]usize = @splat(0);

/// In the forked child: the process ends (`_exit`, no cleanup of any kind)
/// when the chosen step of the chosen occurrence is reached.
fn killHere(point: write_scratch.Point, name: Name) void {
    _ = name;
    seen_points[@intFromEnum(point)] += 1;
    if (point == kill_point and seen_points[@intFromEnum(point)] == kill_occurrence) std.c._exit(0);
}

const Left = struct { count: usize, bytes: u64, generation_before: u64 };

fn killedAt(arena: std.mem.Allocator, point: write_scratch.Point, occurrence: usize, prepared: *wm.Prepared) !Left {
    const third = (try wm.requests(arena))[2];
    seen_points = @splat(0);
    kill_point = point;
    kill_occurrence = occurrence;
    write_scratch.test_at_point = killHere;
    const pid = std.c.fork();
    if (pid == 0) {
        _ = apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }) catch std.c._exit(2);
        std.c._exit(3); // the write finished: the point was not reached
    }
    try std.testing.expect(pid > 0);
    var status: c_int = 0;
    _ = std.c.waitpid(pid, &status, 0);
    write_scratch.test_at_point = null;
    // `_exit(0)` at the point.
    try std.testing.expect(std.c.W.IFEXITED(@bitCast(status)) and std.c.W.EXITSTATUS(@bitCast(status)) == 0);
    // What a reader opens: the previous generation (2), whole.
    const opened = try snapshot_open.openScopedWith(.{ .blocks = std.testing.allocator, .arena = arena }, io, prepared.out);
    defer snapshot_open.close(opened.engine, opened.folder);
    // Which generation the reader opened (S6-T41, V4).
    var left = Left{ .count = 0, .bytes = 0, .generation_before = opened.engine.generation };
    for (try tempNames(arena, prepared.out)) |name| {
        left.count += 1;
        left.bytes += (try prepared.out.statFile(io, name, .{})).size;
    }
    return left;
}

test "S6-T39 ruling 13: a kill placed at each step of a named file's life leaves the previous generation to a reader, known names, and the next write removes them" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    // Points in the order of a write: the lexical section's file made (1st), written (1st), the documents' made
    // (2nd) and written (2nd), then in the publish the documents synced (1st) and renamed (1st), the lexical
    // synced (2nd) and renamed (2nd).
    const steps = [_]struct { point: write_scratch.Point, occurrence: usize, names: usize, canonical_orphans: usize }{
        .{ .point = .created, .occurrence = 1, .names = 1, .canonical_orphans = 0 },
        .{ .point = .written, .occurrence = 1, .names = 1, .canonical_orphans = 0 },
        .{ .point = .created, .occurrence = 2, .names = 2, .canonical_orphans = 0 },
        .{ .point = .written, .occurrence = 2, .names = 2, .canonical_orphans = 0 },
        .{ .point = .synced, .occurrence = 1, .names = 2, .canonical_orphans = 0 },
        .{ .point = .renamed, .occurrence = 1, .names = 1, .canonical_orphans = 1 },
        .{ .point = .synced, .occurrence = 2, .names = 1, .canonical_orphans = 1 },
        .{ .point = .renamed, .occurrence = 2, .names = 0, .canonical_orphans = 2 },
    };
    for (steps) |step| {
        std.debug.print("S6-T39 ruling 13: kill at {s} #{d}\n", .{ @tagName(step.point), step.occurrence });
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        const left = try killedAt(arena, step.point, step.occurrence, &prepared);
        std.debug.print("  left {d} names, {d} bytes, generation {d} current\n", .{ left.count, left.bytes, left.generation_before });
        // A kill at any step leaves generation 2 to a reader: the one `killedAt`'s reader opened.
        try std.testing.expectEqual(@as(u64, 2), left.generation_before);
        try std.testing.expectEqual(step.names, left.count);
        // A file just made holds no byte yet.
        if (step.names != 0 and !(step.point == .created and step.occurrence == 1)) try std.testing.expect(left.bytes > 0);
        // The orphans a rename leaves are canonical names of the generation that was never published.
        const orphan = try std.fmt.allocPrint(arena, "documents-{d}.hybseg", .{expected.generation});
        try std.testing.expectEqual(step.canonical_orphans >= 1, exists(prepared.out, orphan));
        // The next write sweeps, writes and publishes: no name of the shape remains. With no orphan the folder is
        // what an uninterrupted write leaves, byte for byte.
        resetSeams();
        const third = (try wm.requests(arena))[2];
        const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        try std.testing.expectEqual(expected.documents, report.documents);
        if (step.canonical_orphans == 0) {
            try std.testing.expectEqual(expected.generation, report.generation);
            try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        } else {
            try std.testing.expect(report.generation > expected.generation);
        }
    }
}

// --- S6-T41 ruling 1 and 2: a file swapped in at a temporary's name ---------

/// What the hook does at a point of a named file's life, to the chosen
/// occurrence (1 = the documents section, which the publish does first, 2 = the
/// lexical section).
const Swap = enum { replace, same_size, delete, dir_at_canonical, grow_in_place };
var same_size_bytes: [65536]u8 = @splat(0xAB);
var swap_active = false;
var swap_point: write_scratch.Point = .synced;
var swap_occurrence: usize = 1;
var swap_mode: Swap = .replace;
var swap_seen: [@typeInfo(write_scratch.Point).@"enum".fields.len]usize = @splat(0);
var swap_done: usize = 0;
var swap_dir: ?std.Io.Dir = null;

fn swapHere(point: write_scratch.Point, name: Name) void {
    swap_seen[@intFromEnum(point)] += 1;
    if (!swap_active or point != swap_point or swap_seen[@intFromEnum(point)] != swap_occurrence) return;
    const dir = swap_dir orelse return;
    if (swap_mode == .dir_at_canonical) {
        // A directory at the section's canonical name (generation 3 is the third write's).
        const canonical = if (swap_occurrence == 1) "documents-3.hybseg" else "lexical-3.hyblex";
        dir.createDir(io, canonical, .default_dir) catch return;
        swap_done += 1;
        return;
    }
    if (swap_mode == .grow_in_place) {
        // The engine's own file, through its final name, one byte longer: same inode, another size.
        const canonical = if (swap_occurrence == 1) "documents-3.hybseg" else "lexical-3.hyblex";
        const stat = dir.statFile(io, canonical, .{}) catch return;
        var f = dir.openFile(io, canonical, .{ .mode = .read_write }) catch return;
        defer f.close(io);
        const one = [_]u8{0x5A};
        f.writePositionalAll(io, &one, stat.size) catch return;
        swap_done += 1;
        return;
    }
    const size = (dir.statFile(io, &name, .{}) catch return).size;
    dir.deleteFile(io, &name) catch return;
    switch (swap_mode) {
        .replace => dir.writeFile(io, .{ .sub_path = &name, .data = "a file of another host, of other bytes than the section" }) catch return,
        // Exactly the section's size, another inode: only the inode tells it from the write's file.
        .same_size => dir.writeFile(io, .{ .sub_path = &name, .data = same_size_bytes[0..@min(size, same_size_bytes.len)] }) catch return,
        else => {},
    }
    swap_done += 1;
}

fn armSwap(point: write_scratch.Point, occurrence: usize, mode: Swap, dir: std.Io.Dir) void {
    swap_active = true;
    swap_point = point;
    swap_occurrence = occurrence;
    swap_mode = mode;
    swap_seen = @splat(0);
    swap_done = 0;
    swap_dir = dir;
    write_scratch.test_at_point = swapHere;
}

fn readerGeneration(arena: std.mem.Allocator, dir: std.Io.Dir) !u64 {
    const opened = try snapshot_open.openScopedWith(.{ .blocks = std.testing.allocator, .arena = arena }, io, dir);
    defer snapshot_open.close(opened.engine, opened.folder);
    return opened.engine.generation;
}

fn expectFails(result: anytype) !void {
    if (result) |_| return error.TestExpectedAFailedWrite else |_| {}
}

test "S6-T41 ruling 2 (i): a file swapped in at the temporary's name after the sync and before the check is not published: the copy from the mapping is, byte for byte as with no swap" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    // 1 = the documents section, 2 = the lexical section; a file of other bytes and size, and one of the
    // section's own size (S6-T41 ruling 13: only the inode tells it from the write's file).
    for ([_]Swap{ .replace, .same_size }) |mode| for ([_]usize{ 1, 2 }) |occurrence| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        armSwap(.synced, occurrence, mode, prepared.out);
        var recorder = publication.Recorder{};
        publication.test_recorder = &recorder;
        const third = (try wm.requests(arena))[2];
        const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 1), swap_done);
        try std.testing.expectEqual(expected.generation, report.generation);
        // The swapped file was synced as the descriptor's file, then failed the check and was not renamed: the
        // section was copied (one more sync than renames; had the swapped file been renamed, they would be equal).
        var syncs: usize = 0;
        var renames: usize = 0;
        for (recorder.slice()) |entry| switch (entry.kind) {
            .file_sync => syncs += 1,
            .rename => renames += 1,
            .dir_sync => {},
        };
        try std.testing.expectEqual(renames + 1, syncs);
        try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
    };
}

test "S6-T41 ruling 2 (ii): a file swapped in at the temporary's name after the check and before the rename is never published: the write succeeds with its own bytes, a reader opens the new generation and the next write succeeds" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    const plain_syncs = try namedWriteSyncs(arena);
    for ([_]Swap{ .replace, .same_size }) |mode| for ([_]usize{ 1, 2 }) |occurrence| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        armSwap(.checked, occurrence, mode, prepared.out);
        const third = (try wm.requests(arena))[2];
        const syncs_before = write_scratch.test_file_syncs;
        const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 1), swap_done);
        // The copy from the mapping is synced too (one more real file sync than a write with no swap).
        try std.testing.expectEqual(plain_syncs + 1, write_scratch.test_file_syncs - syncs_before);
        try std.testing.expectEqual(expected.generation, report.generation);
        // The published generation files are the bytes of a write with no swap (and of no file of the host's).
        try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
        write_scratch.test_at_point = null;
        swap_active = false;
        const fourth = (try wm.requests(arena))[4];
        const next = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, fourth, .{ .keep_generations = 2 }));
        try std.testing.expect(next.generation > report.generation);
        try std.testing.expectEqual(next.generation, try readerGeneration(arena, prepared.out));
    };
}

/// The real file syncs of the third write of the named-section path with nothing swapped.
fn namedWriteSyncs(arena: std.mem.Allocator) !usize {
    resetSeams();
    defer resetSeams();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    const third = (try wm.requests(arena))[2];
    const before = write_scratch.test_file_syncs;
    _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    return write_scratch.test_file_syncs - before;
}

test "S6-T41 ruling 18 (V2): the engine's own file made longer in place after the rename (same inode, another size) is not published: the copy from the mapping is, byte for byte as with no change" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    for ([_]usize{ 1, 2 }) |occurrence| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        armSwap(.renamed, occurrence, .grow_in_place, prepared.out);
        const third = (try wm.requests(arena))[2];
        const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 1), swap_done);
        try std.testing.expectEqual(expected.generation, report.generation);
        try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
    }
}

var probe_dir: ?std.Io.Dir = null;
var probe_ran = false;
var probe_got_lease = false;
var probe_temp_kept = false;

fn leaseProbe(point: write_scratch.Point, name: Name) void {
    if (point != .synced or probe_ran) return;
    const dir = probe_dir orelse return;
    probe_ran = true;
    // A second writer while the first holds the lease and its two large files stand under their temporary names.
    if (lifecycle.acquireWriter(dir, io) catch null) |lease| {
        var l = lease;
        l.release(io);
        probe_got_lease = true;
    }
    probe_temp_kept = exists(dir, &name);
}

test "S6-T41 ruling 18 (V5): a second writer that cannot take the lease sweeps nothing: the first writer's temporaries stand and its write publishes" {
    defer resetSeams();
    defer {
        probe_dir = null;
        probe_ran = false;
        probe_got_lease = false;
        probe_temp_kept = false;
    }
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    resetSeams();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    probe_dir = prepared.out;
    write_scratch.test_at_point = leaseProbe;
    const third = (try wm.requests(arena))[2];
    const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    try std.testing.expect(probe_ran);
    try std.testing.expect(!probe_got_lease);
    try std.testing.expect(probe_temp_kept);
    try std.testing.expectEqual(expected.generation, report.generation);
    try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
}

test "S6-T41 ruling 2 and 15 (iii): the temporary's name deleted after the check and before the rename takes the copy from the mapping: the write publishes the bytes of a write with no deletion" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    for ([_]usize{ 1, 2 }) |occurrence| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        armSwap(.checked, occurrence, .delete, prepared.out);
        const third = (try wm.requests(arena))[2];
        const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 1), swap_done);
        write_scratch.test_at_point = null;
        swap_active = false;
        try std.testing.expectEqual(expected.generation, report.generation);
        try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        try std.testing.expectEqual(@as(usize, 0), write_scratch.test_files_open);
        try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
        const fourth = (try wm.requests(arena))[4];
        const next = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, fourth, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(next.generation, try readerGeneration(arena, prepared.out));
    }
}

test "S6-T41 ruling 15: any other error of the rename (a directory at the canonical name: PathAlreadyExists) fails the write cleanly: the folder as before, the previous generation to a reader, the next write publishes" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    for ([_]usize{ 1, 2 }) |occurrence| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        const before = try wm.listing(arena, prepared.out);
        armSwap(.checked, occurrence, .dir_at_canonical, prepared.out);
        const third = (try wm.requests(arena))[2];
        try std.testing.expectError(error.PathAlreadyExists, apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 1), swap_done);
        write_scratch.test_at_point = null;
        swap_active = false;
        // The listing holds regular files: the planted directory is not one, and nothing of the write is.
        try std.testing.expectEqualStrings(before, try wm.listing(arena, prepared.out));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        try std.testing.expectEqual(@as(usize, 0), write_scratch.test_files_open);
        try std.testing.expectEqual(@as(u64, 2), try readerGeneration(arena, prepared.out));
        try prepared.out.deleteDir(io, if (occurrence == 1) "documents-3.hybseg" else "lexical-3.hyblex");
        const again = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(expected.generation, again.generation);
        try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
    }
}

test "S6-T41 ruling 14: a file sync that fails fails the write cleanly, whichever sync it is, and a write that passes no recorder makes every sync one that passes it makes" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    // With a recorder: the number of real syncs a write makes, and the recorder's own count of them.
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    var recorder = publication.Recorder{};
    publication.test_recorder = &recorder;
    write_scratch.test_file_syncs = 0;
    const third = (try wm.requests(arena))[2];
    _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    const total = write_scratch.test_file_syncs;
    var noted: usize = 0;
    for (recorder.slice()) |entry| if (entry.kind == .file_sync) {
        noted += 1;
    };
    // The recorder sees the publish's syncs; the pointer file written after the publish is one more, unrecorded.
    try std.testing.expect(noted >= 5 and noted <= total);
    // Without a recorder (as a release build runs): the same number of real syncs.
    resetSeams();
    var bare = try wm.Prepared.init(arena, 2);
    defer bare.deinit();
    write_scratch.test_file_syncs = 0;
    _ = try wm.okReport(try apply.applyChanges(arena, io, bare.out, third, .{ .keep_generations = 2 }));
    try std.testing.expectEqual(total, write_scratch.test_file_syncs);
    // Each sync in turn fails: the write fails, the folder is as before, and the next write publishes.
    var at: usize = 1;
    while (at <= noted) : (at += 1) {
        resetSeams();
        var again = try wm.Prepared.init(arena, 2);
        defer again.deinit();
        const before = try wm.listing(arena, again.out);
        write_scratch.test_file_syncs = 0;
        write_scratch.test_fail_file_sync_at = at;
        try std.testing.expectError(error.InputOutput, apply.applyChanges(arena, io, again.out, third, .{ .keep_generations = 2 }));
        write_scratch.test_fail_file_sync_at = 0;
        try std.testing.expectEqualStrings(before, try wm.listing(arena, again.out));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, again.out)).len);
        try std.testing.expectEqual(@as(u64, 2), try readerGeneration(arena, again.out));
        const retry = try wm.okReport(try apply.applyChanges(arena, io, again.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(expected.generation, retry.generation);
    }
}

// --- S6-T41 ruling 3: the tests the reviews found missing -------------------

test "S6-T41 ruling 3 (P2): a MANIFEST that cannot be decoded, or read, and a leftover temporary: the sweep removes nothing" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const dir = tmp.dir;
    try plant(dir, "ss-tmp-0123456789abcdef.part", "leftover");
    try plant(dir, "MANIFEST", "these bytes are no manifest");
    const report = lifecycle.sweepTemporaries(dir, io);
    try std.testing.expectEqual(@as(usize, 0), report.removed);
    try std.testing.expectEqual(@as(usize, 0), report.failed);
    try std.testing.expect(exists(dir, "ss-tmp-0123456789abcdef.part"));
    // A MANIFEST that is empty is no manifest either.
    try plant(dir, "MANIFEST", "");
    try std.testing.expectEqual(@as(usize, 0), lifecycle.sweepTemporaries(dir, io).removed);
    try std.testing.expect(exists(dir, "ss-tmp-0123456789abcdef.part"));
    // A MANIFEST that is a directory cannot be read: nothing goes.
    try dir.deleteFile(io, "MANIFEST");
    try dir.createDir(io, "MANIFEST", .default_dir);
    try std.testing.expectEqual(@as(usize, 0), lifecycle.sweepTemporaries(dir, io).removed);
    try std.testing.expect(exists(dir, "ss-tmp-0123456789abcdef.part"));
}

/// The current MANIFEST of `dir` rewritten by `rewrite`, with a leftover and the
/// bound file both of the temporary's shape: the sweep removes the leftover only.
fn sweepSpares(arena: std.mem.Allocator, comptime kind: []const u8) !void {
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    const dir = prepared.out;
    const encoded = try dir.readFileAlloc(io, "MANIFEST", arena, .unlimited);
    var metadata = try manifest.decode(encoded);
    const bound = "ss-tmp-" ++ "b0b0b0b0b0b0b0b0" ++ ".part";
    if (comptime std.mem.eql(u8, kind, "source")) {
        try std.testing.expect(metadata.hasSource());
        metadata.source_file = bound;
    } else if (comptime std.mem.eql(u8, kind, "state")) {
        var state = metadata.state.?;
        state.file = bound;
        metadata.state = state;
    } else if (comptime std.mem.eql(u8, kind, "catalog") or std.mem.eql(u8, kind, "filename_lexical")) {
        metadata.filename = .{
            .file_count = 1,
            .term_count = 1,
            .posting_count = 1,
            .catalog_bytes = 64,
            .catalog_checksum = 1,
            .lexical_bytes = 64,
            .lexical_checksum = 1,
            .catalog_file = if (comptime std.mem.eql(u8, kind, "catalog")) bound else "filenames-2.hybcat",
            .lexical_file = if (comptime std.mem.eql(u8, kind, "catalog")) "filenames-2.hyblex" else bound,
            .policy_id = "filename-field-v1",
        };
    }
    const output = try arena.alloc(u8, encoded.len + 1024);
    try dir.writeFile(io, .{ .sub_path = "MANIFEST", .data = try manifest.encode(metadata, output) });
    try plant(dir, bound, "the file the manifest binds");
    try plant(dir, "ss-tmp-cccccccccccccccc.part", "a leftover");
    const report = lifecycle.sweepTemporaries(dir, io);
    try std.testing.expectEqual(@as(usize, 1), report.removed);
    try std.testing.expect(exists(dir, bound));
    try std.testing.expect(!exists(dir, "ss-tmp-cccccccccccccccc.part"));
    var buffer: [64]u8 = undefined;
    try std.testing.expectEqualStrings("the file the manifest binds", try dir.readFile(io, bound, &buffer));
}

test "S6-T41 ruling 3 (P3): a manifest that binds a temporary-shaped name as the source, the state, or either file-name section: the sweep spares each" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    try sweepSpares(arena, "source");
    try sweepSpares(arena, "state");
    try sweepSpares(arena, "catalog");
    try sweepSpares(arena, "filename_lexical");
}

test "S6-T41 ruling 3 (P3): a profile binding that names a temporary-shaped name is no binding (a profile is `profile-N.hybprf`): the MANIFEST is refused and the sweep removes nothing" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    const dir = prepared.out;
    const encoded = try dir.readFileAlloc(io, "MANIFEST", arena, .unlimited);
    var metadata = try manifest.decode(encoded);
    const at = std.mem.indexOf(u8, metadata.meta, "profile-2.hybprf") orelse return error.TestProfileNotBound;
    const bound = "ss-tmp-b1b1b1b1b1b1b1b1.part";
    const meta = try std.mem.concat(arena, u8, &.{ metadata.meta[0..at], bound, metadata.meta[at + "profile-2.hybprf".len ..] });
    metadata.meta = meta;
    const output = try arena.alloc(u8, encoded.len + 1024);
    try dir.writeFile(io, .{ .sub_path = "MANIFEST", .data = try manifest.encode(metadata, output) });
    try plant(dir, bound, "named by the profile binding");
    try plant(dir, "ss-tmp-cccccccccccccccc.part", "a leftover");
    try std.testing.expectEqual(@as(usize, 0), lifecycle.sweepTemporaries(dir, io).removed);
    try std.testing.expect(exists(dir, bound));
    try std.testing.expect(exists(dir, "ss-tmp-cccccccccccccccc.part"));
}

var plant_dir: ?std.Io.Dir = null;
var plant_names: [2][]const u8 = .{ "documents-3.hybseg", "lexical-3.hyblex" };
var plant_which: usize = 0;

fn plantCanonical() void {
    const dir = plant_dir orelse return;
    dir.writeFile(io, .{ .sub_path = plant_names[plant_which], .data = "bytes of a file another host made" }) catch return;
}

test "S6-T41 ruling 3 (P4): a canonical section name created just before the publish is not replaced by the named rename: the publish fails and the file keeps its bytes" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    try std.testing.expectEqual(@as(u64, 3), expected.generation);
    for ([_]usize{ 0, 1 }) |which| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        plant_dir = prepared.out;
        plant_which = which;
        defer plant_dir = null;
        apply.test_before_publish = plantCanonical;
        const third = (try wm.requests(arena))[2];
        try expectFails(apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        var buffer: [64]u8 = undefined;
        try std.testing.expectEqualStrings("bytes of a file another host made", try prepared.out.readFile(io, plant_names[which], &buffer));
        // The other canonical name was not left, no temporary was, and a reader opens the previous generation.
        try std.testing.expect(!exists(prepared.out, plant_names[1 - which]));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        try std.testing.expectEqual(@as(u64, 2), try readerGeneration(arena, prepared.out));
    }
}

var first_created_leftover: ?[]const u8 = null;
var first_created_seen: bool = false;
var first_created_gone: bool = false;
var first_created_dir: ?std.Io.Dir = null;

fn atFirstCreated(point: write_scratch.Point, name: Name) void {
    _ = name;
    if (point != .created or first_created_seen) return;
    first_created_seen = true;
    const dir = first_created_dir orelse return;
    first_created_gone = !exists(dir, first_created_leftover.?);
}

test "S6-T41 ruling 3 (P5): a leftover temporary is gone at the first `created` point of the next write: the sweep runs before the build" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    const leftover = "ss-tmp-f0f0f0f0f0f0f0f0.part";
    try plant(prepared.out, leftover, "left by a killed write");
    first_created_leftover = leftover;
    first_created_seen = false;
    first_created_gone = false;
    first_created_dir = prepared.out;
    defer first_created_dir = null;
    write_scratch.test_at_point = atFirstCreated;
    const third = (try wm.requests(arena))[2];
    _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    try std.testing.expect(first_created_seen);
    try std.testing.expect(first_created_gone);
}

test "S6-T41 ruling 3 (P8): the sync and the recorder's note of it are one function, and every file sync of the publish goes through them" {
    // The source of the publish, read as text. It holds only where the call and the note sit: the one call of
    // `File.sync` is in `syncFileReal`, the one note of a file sync is in `syncFileNoted` right after its call of
    // `syncFileReal`, and the two sites call `syncFileNoted`. It does not hold that the real sync runs: that is the
    // test "S6-T41 ruling 14", which counts the real syncs of a write with no recorder and fails each in turn.
    const source = @embedFile("publication.zig");
    const sync_call = "file." ++ "sync(io)";
    const note_call = "Recorder.note(recorder, ." ++ "file_sync";
    try std.testing.expectEqual(@as(usize, 1), std.mem.count(u8, source, sync_call));
    try std.testing.expectEqual(@as(usize, 1), std.mem.count(u8, source, note_call));
    const sync_at = std.mem.indexOf(u8, source, sync_call).?;
    const note_at = std.mem.indexOf(u8, source, note_call).?;
    const real_at = std.mem.indexOf(u8, source, "fn syncFileReal(").?;
    const noted_at = std.mem.indexOf(u8, source, "fn syncFileNoted(").?;
    const real_call = std.mem.indexOf(u8, source, "try syncFileReal(file, io);").?;
    try std.testing.expect(noted_at < real_call and real_call < note_at and note_at - noted_at < 200);
    try std.testing.expect(real_at < sync_at and sync_at - real_at < 600);
    // And the calls of it: the two sites (a named section's sync, an atomic file's sync).
    try std.testing.expectEqual(@as(usize, 2), std.mem.count(u8, source, "try syncFileNoted(file, io, recorder"));
}

test "S6-T41 ruling 3 (V5): more than 64 leftovers: the next write removes 64, the one after removes the rest, and both publish" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    var i: usize = 0;
    while (i < 70) : (i += 1) {
        const name = try std.fmt.allocPrint(arena, "ss-tmp-{x:0>16}.part", .{0xa000 + i});
        try plant(prepared.out, name, "left by killed writes");
    }
    try std.testing.expectEqual(@as(usize, 70), (try tempNames(arena, prepared.out)).len);
    const all = try wm.requests(arena);
    const first = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, all[2], .{ .keep_generations = 2 }));
    try std.testing.expectEqual(@as(usize, 6), (try tempNames(arena, prepared.out)).len);
    try std.testing.expectEqual(first.generation, try readerGeneration(arena, prepared.out));
    const second = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, all[4], .{ .keep_generations = 2 }));
    try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
    try std.testing.expect(second.generation > first.generation);
    try std.testing.expectEqual(second.generation, try readerGeneration(arena, prepared.out));
}

// --- S6-T45: the publish's other temporaries --------------------------------

/// What the hook does to a name: the file removed and, for `replace` and
/// `same_size`, another file put at the name (same size: only the inode tells
/// it from the engine's file), or nothing for `delete`.
const Act = enum { replace, same_size, delete, lengthen, shorten };
var at_armed = false;
var at_victim: [64]u8 = undefined;
var at_victim_len: usize = 0;
var at_point: publication.AtomicPoint = .checked;
var at_mode: Act = .replace;
var at_times: usize = 1;
var at_done: usize = 0;
var at_dir: ?std.Io.Dir = null;
/// When set, the name swapped is this one (a file already in place), not the
/// temporary or the final name of the write the hook was called for.
var at_other: [64]u8 = undefined;
var at_other_len: usize = 0;
var at_finals: [32][64]u8 = undefined;
var at_final_lens: [32]usize = undefined;
var at_final_count: usize = 0;

fn atomicHook(point: publication.AtomicPoint, tmp: []const u8, final: []const u8) void {
    if (point == .synced and at_final_count < at_finals.len) {
        @memcpy(at_finals[at_final_count][0..final.len], final);
        at_final_lens[at_final_count] = final.len;
        at_final_count += 1;
    }
    if (!at_armed or at_done >= at_times or point != at_point) return;
    if (!std.mem.eql(u8, final, at_victim[0..at_victim_len])) return;
    const dir = at_dir orelse return;
    const target = if (at_other_len != 0) at_other[0..at_other_len] else if (point == .renamed) final else tmp;
    swapName(dir, target, at_mode);
    at_done += 1;
}

fn swapName(dir: std.Io.Dir, name: []const u8, mode: Act) void {
    const size = (dir.statFile(io, name, .{}) catch return).size;
    if (mode == .lengthen or mode == .shorten) {
        // The engine's own file, through its name: same inode, another size.
        var f = dir.openFile(io, name, .{ .mode = .read_write }) catch return;
        defer f.close(io);
        if (mode == .lengthen) f.writePositionalAll(io, "\x5A", size) catch return else f.setLength(io, size - 1) catch return;
        return;
    }
    dir.deleteFile(io, name) catch return;
    switch (mode) {
        .replace => dir.writeFile(io, .{ .sub_path = name, .data = "a file of another host, of other bytes" }) catch return,
        .same_size => dir.writeFile(io, .{ .sub_path = name, .data = same_size_bytes[0..@min(size, same_size_bytes.len)] }) catch return,
        .delete, .lengthen, .shorten => {},
    }
}

fn armAtomic(dir: std.Io.Dir, victim: []const u8, point: publication.AtomicPoint, mode: Act, times: usize) void {
    at_armed = true;
    @memcpy(at_victim[0..victim.len], victim);
    at_victim_len = victim.len;
    at_point = point;
    at_mode = mode;
    at_times = times;
    at_done = 0;
    at_dir = dir;
    at_other_len = 0;
    publication.test_atomic_hook = atomicHook;
}

/// The final names the third write's atomic writes carry, in order, for a write
/// with or without the named sections.
fn finalsOf(arena: std.mem.Allocator, with_scratch: bool) ![]const []const u8 {
    resetSeams();
    defer resetSeams();
    apply.test_refuse_scratch = !with_scratch;
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    at_final_count = 0;
    publication.test_atomic_hook = atomicHook;
    const third = (try wm.requests(arena))[2];
    _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    var names = std.ArrayList([]const u8).empty;
    for (0..at_final_count) |i| try names.append(arena, try arena.dupe(u8, at_finals[i][0..at_final_lens[i]]));
    return names.toOwnedSlice(arena);
}

test "S6-T45 rulings 2 and 5: a file put at the name of any temporary the publish renames, at any point up to the rename or after it, is never published: the write publishes its own bytes, a reader opens the new generation, the next write publishes" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    var swaps: usize = 0;
    for ([_]bool{ false, true }) |with_scratch| {
        const finals = try finalsOf(arena, with_scratch);
        // MANIFEST, the pointer file and (with no scratch) the two sections are among them.
        try std.testing.expect(finals.len >= 4);
        var has_manifest = false;
        for (finals) |one| if (std.mem.eql(u8, one, "MANIFEST")) {
            has_manifest = true;
        };
        try std.testing.expect(has_manifest);
        for (finals) |victim| for ([_]publication.AtomicPoint{ .synced, .checked, .renamed }) |point| for ([_]Act{ .replace, .same_size, .delete }) |mode| {
            resetSeams();
            apply.test_refuse_scratch = !with_scratch;
            var prepared = try wm.Prepared.init(arena, 2);
            defer prepared.deinit();
            armAtomic(prepared.out, victim, point, mode, 1);
            const third = (try wm.requests(arena))[2];
            const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
            try std.testing.expectEqual(@as(usize, 1), at_done);
            swaps += 1;
            publication.test_atomic_hook = null;
            at_armed = false;
            try std.testing.expectEqual(expected.generation, report.generation);
            try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
            try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
            try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
            const fourth = (try wm.requests(arena))[4];
            const next = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, fourth, .{ .keep_generations = 2 }));
            try std.testing.expectEqual(next.generation, try readerGeneration(arena, prepared.out));
        };
    }
    try std.testing.expect(swaps >= 4 * 9);
}

test "S6-T45 ruling 5 (RV-T3): MANIFEST's own temporary replaced by a file of its size between its sync and its rename: the write publishes its own MANIFEST and a reader opens it" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    resetSeams();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    armAtomic(prepared.out, "MANIFEST", .synced, .same_size, 1);
    const third = (try wm.requests(arena))[2];
    const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    try std.testing.expectEqual(@as(usize, 1), at_done);
    try std.testing.expectEqual(expected.generation, report.generation);
    try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
    try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
}

test "S6-T45 ruling 5: a second mismatch fails the publish cleanly: the error is the rename's, the folder as before, no foreign file at a final name, the previous generation to a reader, the next write publishes" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    const finals = try finalsOf(arena, false);
    for (finals) |victim| {
        // The pointer file is written after the publish: not part of what a publish fails on.
        if (std.mem.eql(u8, victim, "INDEX-STATE.json")) continue;
        for ([_]publication.AtomicPoint{ .synced, .renamed }) |point| {
            resetSeams();
            apply.test_refuse_scratch = true;
            var prepared = try wm.Prepared.init(arena, 2);
            defer prepared.deinit();
            const before = try wm.listing(arena, prepared.out);
            armAtomic(prepared.out, victim, point, .replace, 2);
            const third = (try wm.requests(arena))[2];
            const want = if (point == .synced) error.FileNotFound else error.PathAlreadyExists;
            try std.testing.expectError(want, apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
            try std.testing.expectEqual(@as(usize, 2), at_done);
            publication.test_atomic_hook = null;
            at_armed = false;
            try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
            if (std.mem.eql(u8, victim, "MANIFEST") and point == .renamed) {
                // Two foreign files after two renames over the one MANIFEST: nothing foreign is left at its name, so
                // there is no index (the generation in force was replaced by the first foreign file).
                try std.testing.expect(!exists(prepared.out, "MANIFEST"));
                continue;
            }
            try std.testing.expectEqualStrings(before, try wm.listing(arena, prepared.out));
            try std.testing.expectEqual(@as(u64, 2), try readerGeneration(arena, prepared.out));
            const again = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
            try std.testing.expectEqual(expected.generation, again.generation);
            try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        }
    }
}

test "S6-T45 ruling 5: the section's copy from the mapping (the fallback) is checked as every temporary is: its own temporary swapped once is written again, swapped twice fails the write cleanly" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    for ([_]usize{ 1, 2 }) |times| for ([_]usize{ 1, 2 }) |occurrence| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        const before = try wm.listing(arena, prepared.out);
        // The named file is swapped after its check: the final name holds the foreign file, which is unlinked and the
        // section is copied from the mapping through the atomic write, whose own temporary is swapped.
        armSwap(.checked, occurrence, .replace, prepared.out);
        const victim = if (occurrence == 1) "documents-3.hybseg" else "lexical-3.hyblex";
        armAtomic(prepared.out, victim, .synced, .replace, times);
        const third = (try wm.requests(arena))[2];
        if (times == 1) {
            const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
            try std.testing.expectEqual(expected.generation, report.generation);
            try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
            try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
        } else {
            try std.testing.expectError(error.FileNotFound, apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
            write_scratch.test_at_point = null;
            publication.test_atomic_hook = null;
            try std.testing.expectEqualStrings(before, try wm.listing(arena, prepared.out));
            try std.testing.expectEqual(@as(u64, 2), try readerGeneration(arena, prepared.out));
        }
        try std.testing.expectEqual(@as(usize, times), at_done);
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
    };
}

/// RV-T2: after a section has been renamed into place and before `MANIFEST`,
/// the section's final name is replaced.
var rv2_dir: ?std.Io.Dir = null;
var rv2_mode: Act = .same_size;
var rv2_done: usize = 0;

fn rv2Scratch(point: write_scratch.Point, name: Name) void {
    _ = name;
    swap_seen[@intFromEnum(point)] += 1;
    // The lexical section's sync is after the documents section's rename.
    if (point != .synced or swap_seen[@intFromEnum(point)] != 2) return;
    const dir = rv2_dir orelse return;
    swapName(dir, "documents-3.hybseg", rv2_mode);
    rv2_done += 1;
}

test "S6-T45 ruling 3 (RV-T2): a section replaced at its final name after its own rename and before MANIFEST is written is written again: the write publishes its own bytes and a reader opens the new generation" {
    defer resetSeams();
    defer rv2_dir = null;
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    for ([_]Act{ .same_size, .replace, .delete }) |mode| for ([_]bool{ true, false }) |with_scratch| {
        resetSeams();
        apply.test_refuse_scratch = !with_scratch;
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        rv2_dir = prepared.out;
        rv2_mode = mode;
        rv2_done = 0;
        swap_seen = @splat(0);
        if (with_scratch) {
            write_scratch.test_at_point = rv2Scratch;
        } else {
            // No scratch: the documents section is the first atomic write, the lexical section the second.
            const finals = try finalsOf(arena, false);
            try std.testing.expect(finals.len >= 2);
            resetSeams();
            apply.test_refuse_scratch = true;
            armAtomic(prepared.out, finals[1], .synced, mode, 1);
            @memcpy(at_other[0..finals[0].len], finals[0]);
            at_other_len = finals[0].len;
        }
        const third = (try wm.requests(arena))[2];
        const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 1), rv2_done + at_done);
        try std.testing.expectEqual(expected.generation, report.generation);
        try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
    };
}

/// V4: at the sync of a named section, the temporary's name is made a second
/// name of the engine's own file, or a symbolic link to such a second name.
var link_mode: enum { hard_link, symlink_to_hard_link } = .hard_link;
var link_dir: ?std.Io.Dir = null;
var link_done: usize = 0;

fn linkHere(point: write_scratch.Point, name: Name) void {
    if (point != .synced or link_done != 0) return;
    const dir = link_dir orelse return;
    switch (link_mode) {
        .hard_link => dir.hardLink(&name, dir, "kept.link", io, .{}) catch return,
        .symlink_to_hard_link => {
            dir.hardLink(&name, dir, "kept.link", io, .{}) catch return;
            dir.deleteFile(io, &name) catch return;
            dir.symLink(io, "kept.link", &name, .{}) catch return;
        },
    }
    link_done += 1;
}

test "S6-T45 ruling 6 (V4): a second name of the write's own file at the temporary's name, or a link to such a name, is not the engine's own entry: the section is copied from the mapping and published, and the other name is the host's" {
    defer resetSeams();
    defer link_dir = null;
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    for ([_]@TypeOf(link_mode){ .hard_link, .symlink_to_hard_link }) |mode| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        link_mode = mode;
        link_dir = prepared.out;
        link_done = 0;
        write_scratch.test_at_point = linkHere;
        var recorder = publication.Recorder{};
        publication.test_recorder = &recorder;
        const third = (try wm.requests(arena))[2];
        const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 1), link_done);
        try std.testing.expectEqual(expected.generation, report.generation);
        // One section was copied (a sync of the copy that carries no name, and its rename).
        var syncs: usize = 0;
        var renames: usize = 0;
        for (recorder.slice()) |entry| switch (entry.kind) {
            .file_sync => syncs += 1,
            .rename => renames += 1,
            .dir_sync => {},
        };
        try std.testing.expectEqual(renames + 1, syncs);
        try prepared.out.deleteFile(io, "kept.link");
        try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
    }
}

test "S6-T45 ruling 6 (V6): a swallowed sync error is seen on every route that syncs: the named section's, the atomic write's of each file, the copy's" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    // Both routes: the named sections (two syncs) and the atomic writes (the rest), then the same with no scratch (every file by the atomic route).
    for ([_]bool{ true, false }) |with_scratch| {
        resetSeams();
        apply.test_refuse_scratch = !with_scratch;
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        const third = (try wm.requests(arena))[2];
        write_scratch.test_file_syncs = 0;
        _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        const total = write_scratch.test_file_syncs;
        try std.testing.expect(total >= 5);
        var at: usize = 1;
        while (at <= total) : (at += 1) {
            resetSeams();
            apply.test_refuse_scratch = !with_scratch;
            var again = try wm.Prepared.init(arena, 2);
            defer again.deinit();
            const before = try wm.listing(arena, again.out);
            write_scratch.test_file_syncs = 0;
            write_scratch.test_fail_file_sync_at = at;
            const result = apply.applyChanges(arena, io, again.out, third, .{ .keep_generations = 2 });
            write_scratch.test_fail_file_sync_at = 0;
            if (result) |_| {
                // Only the pointer file's sync, after the publish, may be the failing one that is reported late;
                // the generation is then published whole.
                try std.testing.expect(at == total);
            } else |err| {
                try std.testing.expectEqual(error.InputOutput, err);
                if (at < total) try std.testing.expectEqualStrings(before, try wm.listing(arena, again.out));
            }
            try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, again.out)).len);
        }
    }
}

test "S6-T45 ruling 7: the stage output names the copy fallback and the sweep with a count and no path, and only when there is something to say" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    var stages = apply.Stages{ .on = true, .io = io };
    stages.count_of("a", 0);
    try std.testing.expectEqual(@as(usize, 0), stages.count);
    stages.count_of("sweep_removed", 3);
    try std.testing.expectEqual(@as(usize, 1), stages.count);
    try std.testing.expect(stages.is_count[0]);
    try std.testing.expectEqual(@as(u64, 3), stages.ns[0]);
    // The copy counter: one swapped named section is one copy.
    resetSeams();
    armSwap(.checked, 1, .replace, prepared.out);
    publication.copies_taken = 0;
    const third = (try wm.requests(arena))[2];
    _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    try std.testing.expectEqual(@as(usize, 1), publication.copies_taken);
    // The sweep's counts: two leftovers removed, one that cannot be.
    resetSeams();
    var swept = try wm.Prepared.init(arena, 2);
    defer swept.deinit();
    try plant(swept.out, "ss-tmp-0123456789abcdef.part", "x");
    try plant(swept.out, "ss-tmp-0123456789abcde0.part", "y");
    var report: lifecycle.SweepReport = .{};
    var lease = (try lifecycle.acquireWriterReporting(swept.out, io, &report)).?;
    lease.release(io);
    try std.testing.expectEqual(@as(usize, 2), report.removed);
    try std.testing.expectEqual(@as(usize, 0), report.failed);
    try plant(swept.out, "ss-tmp-0123456789abcdef.part", "x");
    lifecycle.test_sweep_unlink_fails = true;
    var lease2 = (try lifecycle.acquireWriterReporting(swept.out, io, &report)).?;
    lease2.release(io);
    try std.testing.expectEqual(@as(usize, 1), report.failed);
}

var held_seen: usize = 0;
var landed_seen: usize = 0;

fn recheckProbe(landed: usize) void {
    held_seen = publication.test_held_files;
    landed_seen = landed;
}

test "S6-T45 inode reuse (found by GitHub's Linux jobs): the publish holds the descriptor of every file it wrote until the look before MANIFEST is done, so an inode cannot be given to a file put at a name, and none is held after the write" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    for ([_]bool{ false, true }) |with_scratch| {
        resetSeams();
        apply.test_refuse_scratch = !with_scratch;
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        held_seen = 0;
        landed_seen = 0;
        publication.test_before_recheck = recheckProbe;
        const third = (try wm.requests(arena))[2];
        _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        // Every file but the two named sections (whose descriptors the scratch holds to the release) is held.
        try std.testing.expect(landed_seen >= 4);
        try std.testing.expectEqual(if (with_scratch) landed_seen - 2 else landed_seen, held_seen);
        try std.testing.expectEqual(@as(usize, 0), publication.test_held_files);
    }
    // The premise, on this file system: while a descriptor holds a file, the name's file unlinked and another of the
    // same size created, the new file has another inode.
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    var first = try tmp.dir.createFile(io, "held", .{ .read = true });
    defer first.close(io);
    try first.writeStreamingAll(io, "0123456789");
    const inode = (try first.stat(io)).inode;
    try tmp.dir.deleteFile(io, "held");
    var n: usize = 0;
    while (n < 50) : (n += 1) {
        var name: [8]u8 = undefined;
        const label = try std.fmt.bufPrint(&name, "f{d}", .{n});
        try tmp.dir.writeFile(io, .{ .sub_path = label, .data = "9876543210" });
        try std.testing.expect((try tmp.dir.statFile(io, label, .{})).inode != inode);
    }
}

// --- S6-T45 validation (v1): what the builder's tests leave --------------------

/// The look before `MANIFEST`: at the hook, the files renamed into place are
/// held open and not yet looked at again. The victim name is replaced (or
/// deleted) here; `bc_twice` also arms the atomic hook so the rewrite's own
/// temporary is replaced twice.
var bc_dir: ?std.Io.Dir = null;
var bc_victim: [64]u8 = undefined;
var bc_victim_len: usize = 0;
var bc_mode: Act = .same_size;
var bc_twice = false;
var bc_done: usize = 0;

fn beforeRecheckSwap(landed: usize) void {
    _ = landed;
    const dir = bc_dir orelse return;
    const victim = bc_victim[0..bc_victim_len];
    swapName(dir, victim, bc_mode);
    bc_done += 1;
    if (bc_twice) armAtomic(dir, victim, .synced, .replace, 2);
}

/// Every file the publish writes other than `MANIFEST` and the pointer: the two
/// sections (generation 3's names) and the atomic writes' finals.
fn recheckVictims(arena: std.mem.Allocator, with_scratch: bool) ![]const []const u8 {
    var out = std.ArrayList([]const u8).empty;
    for ([_][]const u8{ "documents-3.hybseg", "lexical-3.hyblex" }) |one| try out.append(arena, one);
    for (try finalsOf(arena, with_scratch)) |one| {
        if (std.mem.eql(u8, one, "MANIFEST") or std.mem.eql(u8, one, "INDEX-STATE.json")) continue;
        var seen = false;
        for (out.items) |have| if (std.mem.eql(u8, have, one)) {
            seen = true;
        };
        if (!seen) try out.append(arena, one);
    }
    return out.toOwnedSlice(arena);
}

fn armRecheck(dir: std.Io.Dir, victim: []const u8, mode: Act, twice: bool) void {
    bc_dir = dir;
    @memcpy(bc_victim[0..victim.len], victim);
    bc_victim_len = victim.len;
    bc_mode = mode;
    bc_twice = twice;
    bc_done = 0;
    publication.test_before_recheck = beforeRecheckSwap;
}

test "s6t45_v1_ the look before MANIFEST sees a swap (same size, other size, deleted) of every file the publish wrote, whichever kind: the write publishes its own bytes" {
    defer resetSeams();
    defer bc_dir = null;
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    var swaps: usize = 0;
    for ([_]bool{ true, false }) |with_scratch| {
        const victims = try recheckVictims(arena, with_scratch);
        // Documents, lexical, and at least the source, the state and the profile or file-name files.
        try std.testing.expect(victims.len >= 4);
        for (victims) |victim| for ([_]Act{ .same_size, .replace, .delete }) |mode| {
            resetSeams();
            apply.test_refuse_scratch = !with_scratch;
            var prepared = try wm.Prepared.init(arena, 2);
            defer prepared.deinit();
            armRecheck(prepared.out, victim, mode, false);
            const third = (try wm.requests(arena))[2];
            const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
            publication.test_before_recheck = null;
            try std.testing.expectEqual(@as(usize, 1), bc_done);
            swaps += 1;
            try std.testing.expectEqual(expected.generation, report.generation);
            // The listing holds each file's bytes by digest: the victim holds the write's own.
            try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
            try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
            try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
        };
    }
    try std.testing.expect(swaps >= 2 * 4 * 3);
}

test "s6t45_v1_ a file replaced before MANIFEST whose rewrite is itself replaced twice fails the write with the rename's error: the folder as before, the previous generation to a reader, the next write publishes" {
    defer resetSeams();
    defer bc_dir = null;
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    for ([_]bool{ true, false }) |with_scratch| {
        for (try recheckVictims(arena, with_scratch)) |victim| {
            resetSeams();
            apply.test_refuse_scratch = !with_scratch;
            var prepared = try wm.Prepared.init(arena, 2);
            defer prepared.deinit();
            const before = try wm.listing(arena, prepared.out);
            armRecheck(prepared.out, victim, .replace, true);
            const third = (try wm.requests(arena))[2];
            try std.testing.expectError(error.FileNotFound, apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
            publication.test_before_recheck = null;
            publication.test_atomic_hook = null;
            at_armed = false;
            try std.testing.expectEqual(@as(usize, 2), at_done);
            try std.testing.expectEqualStrings(before, try wm.listing(arena, prepared.out));
            try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
            try std.testing.expectEqual(@as(u64, 2), try readerGeneration(arena, prepared.out));
            try std.testing.expectEqual(@as(usize, 0), publication.test_held_files);
            const again = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
            try std.testing.expectEqual(expected.generation, again.generation);
            try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        }
    }
}

/// The descriptors this process holds open (0 to 1023).
fn openDescriptors() usize {
    var count: usize = 0;
    var fd: c_int = 0;
    while (fd < 1024) : (fd += 1) {
        if (std.c.fcntl(fd, std.c.F.GETFD) != -1) count += 1;
    }
    return count;
}

test "s6t45_v1_ no descriptor is left open by a write that succeeds, that rewrites a file, or that fails after a second mismatch" {
    defer resetSeams();
    defer bc_dir = null;
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    for ([_]bool{ true, false }) |with_scratch| {
        for ([_]u8{ 0, 1, 2, 3 }) |scenario| {
            resetSeams();
            apply.test_refuse_scratch = !with_scratch;
            var prepared = try wm.Prepared.init(arena, 2);
            defer prepared.deinit();
            const victims = try recheckVictims(arena, with_scratch);
            const third = (try wm.requests(arena))[2];
            resetSeams();
            apply.test_refuse_scratch = !with_scratch;
            const before = openDescriptors();
            switch (scenario) {
                0 => {},
                // one file rewritten at the look before MANIFEST (the last, then the first)
                1 => armRecheck(prepared.out, victims[victims.len - 1], .same_size, false),
                2 => armRecheck(prepared.out, victims[0], .replace, false),
                // the rewrite replaced twice: the write fails
                else => armRecheck(prepared.out, victims[victims.len - 1], .replace, true),
            }
            const result = apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 });
            if (scenario == 3) try expectFails(result) else _ = try wm.okReport(try result);
            publication.test_before_recheck = null;
            publication.test_atomic_hook = null;
            at_armed = false;
            try std.testing.expectEqual(before, openDescriptors());
            try std.testing.expectEqual(@as(usize, 0), publication.test_held_files);
        }
    }
    // A failing publish at every atomic point and every name (the second mismatch before the rename and after it).
    for (try finalsOf(arena, false)) |victim| {
        if (std.mem.eql(u8, victim, "INDEX-STATE.json")) continue;
        for ([_]publication.AtomicPoint{ .synced, .renamed }) |point| {
            resetSeams();
            apply.test_refuse_scratch = true;
            var prepared = try wm.Prepared.init(arena, 2);
            defer prepared.deinit();
            const third = (try wm.requests(arena))[2];
            const before = openDescriptors();
            armAtomic(prepared.out, victim, point, .replace, 2);
            try expectFails(apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
            publication.test_atomic_hook = null;
            at_armed = false;
            try std.testing.expectEqual(before, openDescriptors());
            try std.testing.expectEqual(@as(usize, 0), publication.test_held_files);
        }
    }
}

var kv_victim: [64]u8 = undefined;
var kv_victim_len: usize = 0;
var kv_point: ?publication.AtomicPoint = null;

fn killAtomic(point: publication.AtomicPoint, tmp: []const u8, final: []const u8) void {
    _ = tmp;
    if (kv_point) |want| if (point == want and std.mem.eql(u8, final, kv_victim[0..kv_victim_len])) std.c._exit(0);
}

fn killBeforeRecheck(landed: usize) void {
    _ = landed;
    std.c._exit(0);
}

test "s6t45_v1_ a kill at each new look (the temporary synced, checked, renamed, for every file; just before the look before MANIFEST): a reader opens a whole generation, the previous one unless MANIFEST had landed, and the next write sweeps and publishes" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    var kills: usize = 0;
    for ([_]bool{ true, false }) |with_scratch| {
        const finals = try finalsOf(arena, with_scratch);
        // The last entry is a kill just before the look (null name): the "point" after every file landed.
        for (0..finals.len + 1) |which| for ([_]publication.AtomicPoint{ .synced, .checked, .renamed }) |point| {
            if (which == finals.len and point != .synced) continue;
            resetSeams();
            apply.test_refuse_scratch = !with_scratch;
            var prepared = try wm.Prepared.init(arena, 2);
            defer prepared.deinit();
            const third = (try wm.requests(arena))[2];
            if (which == finals.len) {
                publication.test_before_recheck = killBeforeRecheck;
            } else {
                @memcpy(kv_victim[0..finals[which].len], finals[which]);
                kv_victim_len = finals[which].len;
                kv_point = point;
                publication.test_atomic_hook = killAtomic;
            }
            const pid = std.c.fork();
            if (pid == 0) {
                _ = apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }) catch std.c._exit(2);
                std.c._exit(3);
            }
            try std.testing.expect(pid > 0);
            var status: c_int = 0;
            _ = std.c.waitpid(pid, &status, 0);
            publication.test_atomic_hook = null;
            publication.test_before_recheck = null;
            kv_point = null;
            try std.testing.expect(std.c.W.IFEXITED(@bitCast(status)) and std.c.W.EXITSTATUS(@bitCast(status)) == 0);
            kills += 1;
            // MANIFEST renamed (or the pointer, written after it): generation 3 is in force; otherwise generation 2.
            const landed = which < finals.len and point == .renamed and (std.mem.eql(u8, finals[which], "MANIFEST") or std.mem.eql(u8, finals[which], "INDEX-STATE.json"));
            const after_pointer = which < finals.len and std.mem.eql(u8, finals[which], "INDEX-STATE.json");
            const want: u64 = if (landed or after_pointer) expected.generation else 2;
            try std.testing.expectEqual(want, try readerGeneration(arena, prepared.out));
            // The next write sweeps, publishes, and leaves no temporary.
            resetSeams();
            apply.test_refuse_scratch = !with_scratch;
            const next = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
            try std.testing.expect(next.generation >= expected.generation);
            try std.testing.expectEqual(next.generation, try readerGeneration(arena, prepared.out));
            try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        };
    }
    try std.testing.expect(kills >= 2 * 4 * 3);
}

// --- S6-T45 review (r1): what the builder's and the validator's tests leave ----

var r1_dir: ?std.Io.Dir = null;
var r1_stage: usize = 0;
var r1_previous: [262144]u8 = undefined;
var r1_previous_len: usize = 0;
var r1_foreign_valid = true;

/// At the first attempt's `checked` point of `MANIFEST`, its temporary is
/// replaced by a copy of the previous generation's `MANIFEST` (a host that
/// restores a file) or by bytes that are no manifest, so the replacing rename
/// moves that file over the generation in force; at the second attempt's
/// `synced` point the process ends.
fn r1KillAfterForeignManifest(point: publication.AtomicPoint, tmp: []const u8, final: []const u8) void {
    if (!std.mem.eql(u8, final, "MANIFEST")) return;
    const dir = r1_dir orelse return;
    if (r1_stage == 0 and point == .checked) {
        dir.deleteFile(io, tmp) catch return;
        const data: []const u8 = if (r1_foreign_valid) r1_previous[0..r1_previous_len] else "a file of another host, of other bytes";
        dir.writeFile(io, .{ .sub_path = tmp, .data = data }) catch return;
        r1_stage = 1;
        return;
    }
    if (r1_stage == 1 and point == .synced) std.c._exit(0);
}

/// Runs the third write in a child that the hook ends; returns once it has.
fn r1KilledThird(arena: std.mem.Allocator, prepared: *wm.Prepared, valid: bool) !void {
    r1_previous_len = (try prepared.out.readFile(io, "MANIFEST", &r1_previous)).len;
    r1_dir = prepared.out;
    r1_stage = 0;
    r1_foreign_valid = valid;
    publication.test_atomic_hook = r1KillAfterForeignManifest;
    const third = (try wm.requests(arena))[2];
    const pid = std.c.fork();
    if (pid == 0) {
        _ = apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }) catch std.c._exit(2);
        std.c._exit(3);
    }
    try std.testing.expect(pid > 0);
    var status: c_int = 0;
    _ = std.c.waitpid(pid, &status, 0);
    publication.test_atomic_hook = null;
    try std.testing.expect(std.c.W.IFEXITED(@bitCast(status)) and std.c.W.EXITSTATUS(@bitCast(status)) == 0);
}

test "s6t45_r1_ a kill after a restored MANIFEST took the name by the replacing rename and before the second write's rename: the name is not unlinked, a reader opens the restored generation, the next write publishes" {
    defer resetSeams();
    defer r1_dir = null;
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    resetSeams();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    try r1KilledThird(arena, &prepared, true);
    // The name holds the copy of generation 2's MANIFEST that the host put there: a reader opens generation 2. Had the
    // first mismatch unlinked the name (the validation's plant P17), there would be no MANIFEST here.
    try std.testing.expectEqual(@as(u64, 2), try readerGeneration(arena, prepared.out));
    resetSeams();
    const third = (try wm.requests(arena))[2];
    const next = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    try std.testing.expect(next.generation > 3);
    try std.testing.expectEqual(next.generation, try readerGeneration(arena, prepared.out));
    try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
}

// --- S6-T45 rework (rulings 14 to 16) ----------------------------------------

test "S6-T45 ruling 14 (R4, V1): every copy is counted: the temporary swapped after the sync (the first look fails), deleted before the check, deleted after it (the rename's FileNotFound), and a pointer file written again" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const Case = struct { point: write_scratch.Point, mode: Swap };
    for ([_]Case{
        .{ .point = .synced, .mode = .replace },
        .{ .point = .synced, .mode = .delete },
        .{ .point = .checked, .mode = .delete },
        .{ .point = .checked, .mode = .replace },
    }) |case| for ([_]usize{ 1, 2 }) |occurrence| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        armSwap(case.point, occurrence, case.mode, prepared.out);
        publication.copies_taken = 0;
        const third = (try wm.requests(arena))[2];
        _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 1), swap_done);
        try std.testing.expectEqual(@as(usize, 1), publication.copies_taken);
    };
    // The pointer: its own temporary swapped after its rename, written again: one copy.
    resetSeams();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    armAtomic(prepared.out, "INDEX-STATE.json", .renamed, .replace, 1);
    publication.copies_taken = 0;
    const third = (try wm.requests(arena))[2];
    _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    try std.testing.expectEqual(@as(usize, 1), at_done);
    try std.testing.expectEqual(@as(usize, 1), publication.copies_taken);
    // A write that fails after a copy still has the count (the stage mark is recorded on failure too).
    resetSeams();
    var failing = try wm.Prepared.init(arena, 2);
    defer failing.deinit();
    armAtomic(failing.out, "source-3.hybsrc", .synced, .replace, 2);
    publication.copies_taken = 0;
    try std.testing.expectError(error.FileNotFound, apply.applyChanges(arena, io, failing.out, third, .{ .keep_generations = 2 }));
    try std.testing.expectEqual(@as(usize, 1), publication.copies_taken);
}

test "S6-T45 ruling 15 (R6): on the atomic route the size is the bytes written: a temporary made longer or shorter through its name after the write and the sync is a mismatch, and the write publishes its own bytes" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    for ([_]bool{ false, true }) |with_scratch| {
        const finals = try finalsOf(arena, with_scratch);
        for (finals) |victim| for ([_]Act{ .lengthen, .shorten }) |mode| {
            resetSeams();
            apply.test_refuse_scratch = !with_scratch;
            var prepared = try wm.Prepared.init(arena, 2);
            defer prepared.deinit();
            armAtomic(prepared.out, victim, .synced, mode, 1);
            publication.copies_taken = 0;
            const third = (try wm.requests(arena))[2];
            const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
            try std.testing.expectEqual(@as(usize, 1), at_done);
            try std.testing.expect(publication.copies_taken >= 1);
            publication.test_atomic_hook = null;
            at_armed = false;
            try std.testing.expectEqual(expected.generation, report.generation);
            try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
            try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
            try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
        };
    }
}

var rw_dir: ?std.Io.Dir = null;
var rw_held_before: usize = 0;
var rw_held_after: usize = 0;
var rw_swaps: usize = 0;

fn rwBefore(landed: usize) void {
    _ = landed;
    rw_held_before = publication.test_held_files;
    // The first file landed is the documents section (no scratch): a file of its size put at its name.
    if (rw_dir) |dir| {
        swapName(dir, "documents-3.hybseg", .same_size);
        rw_swaps += 1;
    }
}

fn rwAfter(held: usize) void {
    rw_held_after = held;
}

test "S6-T45 ruling 16 (P1): a file written again at the look before MANIFEST is held with the others until that loop ends: the descriptors held after the rewrite are those held before it" {
    defer resetSeams();
    defer rw_dir = null;
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    resetSeams();
    apply.test_refuse_scratch = true;
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    rw_dir = prepared.out;
    rw_held_before = 0;
    rw_held_after = 0;
    rw_swaps = 0;
    publication.test_before_recheck = rwBefore;
    publication.test_after_rewrite = rwAfter;
    const third = (try wm.requests(arena))[2];
    _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    publication.test_after_rewrite = null;
    try std.testing.expectEqual(@as(usize, 1), rw_swaps);
    try std.testing.expect(rw_held_before >= 4);
    try std.testing.expectEqual(rw_held_before, rw_held_after);
    try std.testing.expectEqual(@as(usize, 0), publication.test_held_files);
}
