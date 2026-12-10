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
    lifecycle.test_sweep_unlink_fails = false;
    publication.test_recorder = null;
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
const Swap = enum { replace, delete };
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
    dir.deleteFile(io, &name) catch return;
    if (swap_mode == .replace) dir.writeFile(io, .{ .sub_path = &name, .data = "a file of another host, of other bytes than the section" }) catch return;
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
    // 1 = the documents section, 2 = the lexical section.
    for ([_]usize{ 1, 2 }) |occurrence| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        armSwap(.synced, occurrence, .replace, prepared.out);
        const third = (try wm.requests(arena))[2];
        const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 1), swap_done);
        try std.testing.expectEqual(expected.generation, report.generation);
        try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
    }
}

test "S6-T41 ruling 2 (ii): a file swapped in at the temporary's name after the check and before the rename is never published: the write succeeds with its own bytes, a reader opens the new generation and the next write succeeds" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const expected = try reference(arena);
    for ([_]usize{ 1, 2 }) |occurrence| {
        resetSeams();
        var prepared = try wm.Prepared.init(arena, 2);
        defer prepared.deinit();
        armSwap(.checked, occurrence, .replace, prepared.out);
        const third = (try wm.requests(arena))[2];
        const report = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 1), swap_done);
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
    }
}

test "S6-T41 ruling 2 (iii): the temporary's name deleted after the check and before the rename fails the write cleanly: the folder as before, the previous generation to a reader, the next write publishes" {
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
        armSwap(.checked, occurrence, .delete, prepared.out);
        const third = (try wm.requests(arena))[2];
        try expectFails(apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(@as(usize, 1), swap_done);
        write_scratch.test_at_point = null;
        swap_active = false;
        try std.testing.expectEqualStrings(before, try wm.listing(arena, prepared.out));
        try std.testing.expectEqual(@as(usize, 0), (try tempNames(arena, prepared.out)).len);
        try std.testing.expectEqual(@as(usize, 0), write_scratch.test_files_open);
        try std.testing.expectEqual(@as(u64, 2), try readerGeneration(arena, prepared.out));
        const again = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
        try std.testing.expectEqual(expected.generation, again.generation);
        try std.testing.expectEqualStrings(expected.listing, try wm.listing(arena, prepared.out));
        try std.testing.expectEqual(expected.generation, try readerGeneration(arena, prepared.out));
    }
}
