//! S6-T35 rework 1 (rulings 20, 21 and 24): what the scoped open's mapping
//! owes the host, shown by tests that fail with a plant.
//!
//! 20. A damaged section is refused through the mapped open: one byte of
//!     either section flipped at positions spread over the file, and the
//!     scoped open (the mapping, not the one-shot open) fails with the error
//!     the read path gives. Plant: the checksum check skipped for a mapped
//!     section.
//! 21. `close` unmaps: after each of 50 opens and closes the two mapped
//!     ranges are no longer mapped. The system is asked (`msync` on the old
//!     address answers ENOMEM for a range that is not mapped), the ranges
//!     recorded from `Engine.mapped_sections`, which is not part of the C
//!     interface. Plant: `close` not unmapping.
//! 24. A mixed open: one section mapped and the other read (the test option
//!     refuses one of the two) answers as both mapped and both read do, and
//!     `close` releases both kinds.
const std = @import("std");
const chunker = @import("chunker.zig");
const engine = @import("engine.zig");
const indexer = @import("indexer.zig");
const manifest = @import("manifest.zig");
const publication = @import("publication.zig");
const snapshot_open = @import("snapshot_open.zig");

const io = std.testing.io;

/// A folder index of a few files, so both sections have a header, a body
/// and a tail to damage. The caller closes `out`.
fn buildIndex(arena: std.mem.Allocator, tmp: *std.testing.TmpDir) !std.Io.Dir {
    try tmp.dir.writeFile(io, .{ .sub_path = "note.md", .data = "# Tides\n\nsearch evidence combines lexical and semantic ranks\n\n## Harbour\n\nthe tide table for the harbour walk evidence\n" });
    try tmp.dir.writeFile(io, .{ .sub_path = "list.txt", .data = "flour\neggs\nthe blue folder with search notes\n" });
    try tmp.dir.writeFile(io, .{ .sub_path = "more.md", .data = "# Lanterns\n\nlantern oil and wicks for the harbour evidence shelf\n" });
    try tmp.dir.createDir(io, "out", .default_dir);
    const out = try tmp.dir.openDir(io, "out", .{});
    _ = try indexer.indexFolder(arena, io, tmp.dir, out, .v2, 1, chunker.default_max_chars, chunker.default_overlap_lines, .{});
    return out;
}

/// Whether the system still has `bytes` mapped in this process: `msync`
/// answers ENOMEM for a range with no mapping. Nothing is allocated between
/// a `close` and this call in the tests below, so the range cannot have been
/// mapped again by something else.
fn isMapped(bytes: engine.MappedBytes) bool {
    const result = std.posix.system.msync(bytes.ptr, bytes.len, std.posix.MSF.ASYNC);
    return std.posix.errno(result) == .SUCCESS;
}

/// The error a scoped open ends in, or null when it opened (and was closed).
fn openError(allocator: std.mem.Allocator, out: std.Io.Dir) ?anyerror {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    if (snapshot_open.openScopedWith(.{ .blocks = allocator, .arena = arena_state.allocator() }, io, out)) |opened| {
        snapshot_open.close(opened.engine, opened.folder);
        return null;
    } else |err| return err;
}

test "S6-T35 rework 1: a damaged section is refused through the mapped open with the read path's error" {
    const allocator = std.testing.allocator;
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    var out = try buildIndex(arena, &tmp);
    defer out.close(io);
    const metadata = try manifest.decode(try out.readFileAlloc(io, publication.current_manifest_file, arena, .unlimited));

    // The undamaged index opens through the mapping (both ranges mapped).
    {
        var opened_arena = std.heap.ArenaAllocator.init(allocator);
        defer opened_arena.deinit();
        const opened = try snapshot_open.openScopedWith(.{ .blocks = allocator, .arena = opened_arena.allocator() }, io, out);
        defer snapshot_open.close(opened.engine, opened.folder);
        try std.testing.expect(opened.engine.mapped_sections[0].len != 0);
        try std.testing.expect(opened.engine.mapped_sections[1].len != 0);
    }

    const files = [_][]const u8{ metadata.documents_file, metadata.lexical_file };
    for (files) |name| {
        const original = try out.readFileAlloc(io, name, arena, .unlimited);
        try std.testing.expect(original.len > 64);
        var damaged = try arena.dupe(u8, original);
        // The first byte, the header's end, spread positions over the body, the last byte.
        const positions = [_]usize{ 0, 9, 40, original.len / 8, original.len / 4, original.len / 2, original.len * 3 / 4, original.len - 2, original.len - 1 };
        for (positions) |position| {
            @memcpy(damaged, original);
            damaged[position] ^= 0x01;
            try out.writeFile(io, .{ .sub_path = name, .data = damaged });

            // The scoped open maps the file and must refuse it.
            const mapped_error = openError(allocator, out) orelse return error.OpenedADamagedSection;
            // The read path (the mapping refused) gives the error to expect.
            snapshot_open.test_refuse_map = .{ true, true };
            defer snapshot_open.test_refuse_map = .{ false, false };
            const read_error = openError(allocator, out) orelse return error.OpenedADamagedSection;
            try std.testing.expectEqual(read_error, mapped_error);
        }
        try out.writeFile(io, .{ .sub_path = name, .data = original });
    }
    // Restored, it opens again.
    try std.testing.expectEqual(@as(?anyerror, null), openError(allocator, out));
}

test "S6-T35 rework 1: close unmaps the two mapped ranges" {
    const allocator = std.testing.allocator;
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    var out = try buildIndex(arena, &tmp);
    defer out.close(io);

    for (0..50) |_| {
        var opened_arena = std.heap.ArenaAllocator.init(allocator);
        defer opened_arena.deinit();
        const opened = try snapshot_open.openScopedWith(.{ .blocks = allocator, .arena = opened_arena.allocator() }, io, out);
        const ranges = opened.engine.mapped_sections;
        // The check is valid only if the ranges are mapped while the handle is open.
        try std.testing.expect(ranges[0].len != 0 and isMapped(ranges[0]));
        try std.testing.expect(ranges[1].len != 0 and isMapped(ranges[1]));
        snapshot_open.close(opened.engine, opened.folder);
        // Nothing runs between `close` and these two calls.
        const documents_left = isMapped(ranges[0]);
        const lexical_left = isMapped(ranges[1]);
        try std.testing.expect(!documents_left);
        try std.testing.expect(!lexical_left);
    }
}

test "S6-T35 rework 1: a mixed open, one section mapped and one read, answers as the two pure opens do and closes both kinds" {
    const allocator = std.testing.allocator;
    var shared_state = std.heap.ArenaAllocator.init(allocator);
    defer shared_state.deinit();
    const shared = shared_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    var out = try buildIndex(shared, &tmp);
    defer out.close(io);

    // documents, lexical: refused (read) or not (mapped)
    const cases = [_][2]bool{ .{ false, false }, .{ true, false }, .{ false, true }, .{ true, true } };
    var answers: [cases.len][]const u8 = undefined;
    for (cases, 0..) |refuse, which| {
        snapshot_open.test_refuse_map = refuse;
        defer snapshot_open.test_refuse_map = .{ false, false };
        var arena_state = std.heap.ArenaAllocator.init(allocator);
        defer arena_state.deinit();
        const arena = arena_state.allocator();
        // The block comes from the testing allocator: a block `close` does not free is a leak.
        const opened = try snapshot_open.openScopedWith(.{ .blocks = allocator, .arena = arena }, io, out);
        const ranges = opened.engine.mapped_sections;
        try std.testing.expectEqual(!refuse[0], ranges[0].len != 0);
        try std.testing.expectEqual(!refuse[1], ranges[1].len != 0);
        for (ranges) |range| if (range.len != 0) try std.testing.expect(isMapped(range));
        const results = try engine.queryOneShot(opened.engine, arena, "harbour evidence", 5);
        try std.testing.expect(results.len > 0);
        var text: std.ArrayList(u8) = .empty;
        for (results) |result| {
            const e = opened.engine.evidence(result);
            try text.print(arena, "{s}|{d}|{s}\n", .{ e.chunk_id, result.lexical_score, e.content });
        }
        answers[which] = try shared.dupe(u8, text.items);
        snapshot_open.close(opened.engine, opened.folder);
        // The mapped ranges are gone; the read section's bytes were in the block, freed by `close`.
        for (ranges) |range| if (range.len != 0) try std.testing.expect(!isMapped(range));
    }
    for (answers[1..]) |answer| try std.testing.expectEqualStrings(answers[0], answer);
}

// S6-T53 ruling 12 (O): the read-ahead hint where a handle maps its sections. The test hook of
// `snapshot_open.adviseWillNeed` counts the calls per site and section.

fn openAdvice(allocator: std.mem.Allocator, out: std.Io.Dir, refused: bool, answer: *[]const u8, keep: std.mem.Allocator) ![2]u32 {
    snapshot_open.test_advice_calls = .{ .{ 0, 0, 0, 0, 0 }, .{ 0, 0, 0, 0, 0 } };
    snapshot_open.test_advice_refused = refused;
    defer snapshot_open.test_advice_refused = false;
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const opened = try snapshot_open.openScopedWith(.{ .blocks = allocator, .arena = arena }, io, out);
    defer snapshot_open.close(opened.engine, opened.folder);
    try std.testing.expect(opened.engine.mapped_sections[0].len != 0 and opened.engine.mapped_sections[1].len != 0);
    const results = try engine.queryOneShot(opened.engine, arena, "harbour evidence", 5);
    try std.testing.expect(results.len > 0);
    var text: std.ArrayList(u8) = .empty;
    for (results) |result| {
        const e = opened.engine.evidence(result);
        try text.print(arena, "{s}|{d}|{s}\n", .{ e.chunk_id, result.lexical_score, e.content });
    }
    answer.* = try keep.dupe(u8, text.items);
    const calls = snapshot_open.test_advice_calls;
    // S6-T53 ruling 20: what each call was handed is the whole mapped range and `WILLNEED`.
    for (snapshot_open.test_advice_seen[@intFromEnum(snapshot_open.AdviceSite.open)][0..2], opened.engine.mapped_sections) |seen, range| {
        try std.testing.expect(range.len != 0);
        try std.testing.expectEqual(@intFromPtr(range.ptr), seen.address);
        try std.testing.expectEqual(range.len, seen.len);
        try std.testing.expectEqual(@as(u32, @intCast(std.posix.MADV.WILLNEED)), seen.advice);
    }
    // An open never advises as an update does, and only its two sections.
    for (calls[@intFromEnum(snapshot_open.AdviceSite.update)]) |n| try std.testing.expectEqual(@as(u32, 0), n);
    for (calls[@intFromEnum(snapshot_open.AdviceSite.open)][2..]) |n| try std.testing.expectEqual(@as(u32, 0), n);
    return .{ calls[@intFromEnum(snapshot_open.AdviceSite.open)][0], calls[@intFromEnum(snapshot_open.AdviceSite.open)][1] };
}

test "S6-T53 ruling 12 (O): an open advises each section it maps once, a refused section none, and with every advice refused it opens and answers the same" {
    const allocator = std.testing.allocator;
    var shared_state = std.heap.ArenaAllocator.init(allocator);
    defer shared_state.deinit();
    const shared = shared_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    var out = try buildIndex(shared, &tmp);
    defer out.close(io);

    var advised: []const u8 = undefined;
    var refused: []const u8 = undefined;
    try std.testing.expectEqual([2]u32{ 1, 1 }, try openAdvice(allocator, out, false, &advised, shared));
    try std.testing.expectEqual([2]u32{ 1, 1 }, try openAdvice(allocator, out, true, &refused, shared));
    try std.testing.expectEqualStrings(advised, refused);

    // A section that is read, not mapped, is not advised (the map refused by the test option).
    snapshot_open.test_refuse_map = .{ true, false };
    defer snapshot_open.test_refuse_map = .{ false, false };
    snapshot_open.test_advice_calls = .{ .{ 0, 0, 0, 0, 0 }, .{ 0, 0, 0, 0, 0 } };
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const opened = try snapshot_open.openScopedWith(.{ .blocks = allocator, .arena = arena_state.allocator() }, io, out);
    defer snapshot_open.close(opened.engine, opened.folder);
    const open_site = snapshot_open.test_advice_calls[@intFromEnum(snapshot_open.AdviceSite.open)];
    try std.testing.expectEqual([2]u32{ 0, 1 }, .{ open_site[0], open_site[1] });
}
