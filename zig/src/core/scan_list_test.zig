//! S6-T84: the list of files `scan` builds before its clock starts. `Section.findFrom` (the file after the
//! last one found, else `find`) against `find` alone, and `scan.indexSource`, which sorts only a list that is
//! out of order, against the sort done: on lists in order and out of it, with several roots whose ids order
//! otherwise than their record paths, with bare legacy paths beside others, with files appended at the end,
//! with a file the section does not hold, over both source layouts.
const std = @import("std");
const hybrid = @import("hybrid.zig");
const scan = @import("scan.zig");
const segment_v5 = @import("segment_v5.zig");
const source = @import("source.zig");
const source_v2 = @import("source_v2.zig");

const testing = std.testing;

/// Record paths in byte order. Roots `a`, `a-b`, `b`, and bare paths among them: `a-b/..` comes before `a/..`
/// in bytes and after it by root id. `a/two.md.bak` has `a/two.md` as its start.
const held = [_][]const u8{
    "a-b/four.md", "a-b/one.md", "a/one.md", "a/three.md", "a/two.md",  "a/two.md.bak",
    "b.md",        "b/one.md",   "b/two.md", "bare.md",    "c/last.md",
};

/// Record paths the section does not hold: before the first, between, after the last.
const absent = [_][]const u8{ "0.md", "a/four.md", "a/two", "zz.md" };

const Layout = enum { v1_indexed, v1_plain, v2 };

fn textOf(arena: std.mem.Allocator, path: []const u8) ![]const u8 {
    return std.fmt.allocPrint(arena, "the text of {s}\nand a second line\n", .{path});
}

/// A section of `layout` holding `held`.
fn sectionOf(arena: std.mem.Allocator, layout: Layout) !source.Section {
    return sectionHolding(arena, layout, &held);
}

/// A section of `layout` holding `paths`, which are in byte order.
fn sectionHolding(arena: std.mem.Allocator, layout: Layout, paths: []const []const u8) !source.Section {
    const inputs = try arena.alloc(source.InputFile, paths.len);
    const documents = try arena.alloc(hybrid.Document, paths.len);
    for (inputs, documents, paths, 0..) |*input, *document, path, index| {
        const text = try textOf(arena, path);
        input.* = .{ .path = path, .bytes = text, .first_chunk = @intCast(index), .chunk_count = 1 };
        const id = try std.fmt.allocPrint(arena, "{x:0>20}", .{index + 1});
        document.* = .{ .id = id, .text = text, .path = path, .start_line = 1, .end_line = 2, .source_doc_index = @intCast(index) };
    }
    switch (layout) {
        .v1_indexed => return source.openIndexed(arena, try source.encode(arena, inputs)),
        .v1_plain => return source.open(try source.encode(arena, inputs)),
        .v2 => {
            const bound = source.Bound{ .documents_encoded = try segment_v5.encodeAlloc(arena, documents, paths), .documents = documents };
            const encoded = try source_v2.encodeMarked(arena, inputs, documents, source.NoMarks{});
            return source.openIndexedBound(arena, encoded, bound);
        },
    }
}

fn expectSameEntry(expected: ?source.FileEntry, got: ?source.FileEntry) !void {
    try testing.expectEqual(expected == null, got == null);
    const want = expected orelse return;
    const have = got.?;
    try testing.expectEqualStrings(want.path, have.path);
    try testing.expectEqual(want.position, have.position);
    try testing.expectEqualSlices(u8, &want.sha256, &have.sha256);
    try testing.expectEqual(want.text_offset, have.text_offset);
    try testing.expectEqual(want.text_length, have.text_length);
    try testing.expectEqual(want.line_map_offset, have.line_map_offset);
    try testing.expectEqual(want.line_count, have.line_count);
    try testing.expectEqual(want.encoding, have.encoding);
    try testing.expectEqual(want.checkpoints.len, have.checkpoints.len);
    // The same file's checkpoints: short files all have equal ones, so the place they are read from is compared.
    if (want.checkpoints.len > 0) try testing.expectEqual(want.checkpoints.ptr, have.checkpoints.ptr);
    try testing.expectEqual(want.v2_whole, have.v2_whole);
    try testing.expectEqual(want.v2_record, have.v2_record);
    try testing.expectEqual(want.v2_record_end, have.v2_record_end);
    try testing.expectEqual(want.v2_chunks.len, have.v2_chunks.len);
}

test "S6-T84: findFrom answers as find, whatever was found last and wherever the next is looked for, in both layouts" {
    var state = std.heap.ArenaAllocator.init(testing.allocator);
    defer state.deinit();
    const arena = state.allocator();
    var random = std.Random.DefaultPrng.init(84);
    for ([_]Layout{ .v1_indexed, .v1_plain, .v2 }) |layout| {
        const section = try sectionOf(arena, layout);
        try testing.expectEqual(layout == .v2, section.v2 != null);
        const asked = held ++ absent;
        // Every path from every starting place, one past the end and far past it included.
        for (asked) |path| {
            for (0..held.len + 3) |start| {
                var next: usize = if (start == held.len + 2) std.math.maxInt(usize) else start;
                const before = next;
                const got = section.findFrom(path, &next);
                const want = section.find(path);
                try expectSameEntry(want, got);
                try testing.expectEqual(if (want) |w| w.position + 1 else before, next);
            }
        }
        // Long lists in random order, repeats and absent paths among them, one cursor throughout.
        var next: usize = 0;
        for (0..500) |_| {
            const path = asked[random.random().uintLessThan(usize, asked.len)];
            try expectSameEntry(section.find(path), section.findFrom(path, &next));
        }
    }
}

test "S6-T84: findFrom takes the file in step only where the whole path is the same" {
    var state = std.heap.ArenaAllocator.init(testing.allocator);
    defer state.deinit();
    const arena = state.allocator();
    // Equal lengths, alike at the start and at the end: they differ only in the middle, or only in the last byte.
    const alike = [_][]const u8{
        "notes/2026-note-00001-minutes.md",  "notes/2026-note-00002-minutes.md",
        "notes/2026-note-00003-minutes.mda", "notes/2026-note-00003-minutes.mdb",
    };
    // S6-T85: equal lengths that differ only near the start, with the last 16 bytes and more alike.
    const early = [_][]const u8{ "q1/shared/weekly-minutes.md", "q2/shared/weekly-minutes.md" };
    // S6-T85: equal lengths past 64 bytes that differ only in the last byte.
    const long = "notes/a-rather-long-folder-name-for-invented-minutes/2026-note-00007.md";
    comptime std.debug.assert(long.len > 64);
    const late = [_][]const u8{ long ++ "a", long ++ "b" };
    // S6-T87: equal lengths past 64 bytes that differ only in the first two bytes.
    const tail = "/a-rather-long-folder-name-for-invented-minutes/2026-note-00008.md";
    comptime std.debug.assert(tail.len > 64);
    const front = [_][]const u8{ "ab" ++ tail, "cd" ++ tail };
    // S6-T87: equal lengths that differ only in one letter's case.
    const cased = [_][]const u8{ "notes/2026-Harbor-minutes.md", "notes/2026-harbor-minutes.md" };
    // S6-T87: about 100 bytes, equal lengths, that differ only in one byte past the first 64 and before the last
    // 12.
    const head = "notes/a-long-invented-folder-of-harbor-minutes/inside-another-one/2026-";
    const foot = "-of-the-meadow-visit-day.md";
    comptime std.debug.assert(head.len >= 64 and foot.len >= 12 and head.len + 1 + foot.len >= 96);
    const middle = [_][]const u8{ head ++ "1" ++ foot, head ++ "2" ++ foot };
    // S6-T87: equal lengths that differ only in the byte at half the length.
    const before_half = "notes/harbor-";
    const after_half = "-minutes-v.md";
    comptime std.debug.assert((before_half.len + 1 + after_half.len) / 2 == before_half.len);
    const half = [_][]const u8{ before_half ++ "1" ++ after_half, before_half ++ "2" ++ after_half };
    const Case = struct { held: []const []const u8, others: []const []const u8 };
    // Beside the held paths: one before them, one after them, one not held.
    const cases = [_]Case{
        .{ .held = &alike, .others = &.{ "notes/2026-note-00000-minutes.md", "notes/2026-note-00004-minutes.md", "notes/2026-note-00003-minutes.mdc" } },
        .{ .held = &early, .others = &.{ "q0/shared/weekly-minutes.md", "q4/shared/weekly-minutes.md", "q3/shared/weekly-minutes.md" } },
        .{ .held = &late, .others = &.{ long ++ "0", long ++ "d", long ++ "c" } },
        .{ .held = &front, .others = &.{ "aa" ++ tail, "ef" ++ tail, "bc" ++ tail } },
        .{ .held = &cased, .others = &.{ "notes/2026-Anchor-minutes.md", "notes/2026-meadow-minutes.md", "notes/2026-haRbor-minutes.md" } },
        .{ .held = &middle, .others = &.{ head ++ "0" ++ foot, head ++ "4" ++ foot, head ++ "3" ++ foot } },
        .{ .held = &half, .others = &.{ before_half ++ "0" ++ after_half, before_half ++ "4" ++ after_half, before_half ++ "3" ++ after_half } },
    };
    for ([_]Layout{ .v1_indexed, .v1_plain, .v2 }) |layout| {
        for (cases) |case| {
            const section = try sectionHolding(arena, layout, case.held);
            // So that the checkpoints are compared somewhere.
            if (layout == .v1_indexed) try testing.expect(section.find(case.held[0]).?.checkpoints.len > 0);
            for ([_][]const []const u8{ case.held, case.others }) |asked| {
                for (asked) |path| {
                    for (0..case.held.len + 1) |start| {
                        var next: usize = start;
                        const want = section.find(path);
                        try expectSameEntry(want, section.findFrom(path, &next));
                        try testing.expectEqual(if (want) |w| w.position + 1 else start, next);
                    }
                }
            }
        }
    }
}

test "S6-T84: findFrom searches only where the next file is another one" {
    var state = std.heap.ArenaAllocator.init(testing.allocator);
    defer state.deinit();
    const arena = state.allocator();
    for ([_]Layout{ .v1_indexed, .v2 }) |layout| {
        const section = try sectionOf(arena, layout);
        const Count = struct {
            fn misses(of: source.Section, paths: []const []const u8) usize {
                const before = source.test_find_from_misses.load(.monotonic);
                var next: usize = 0;
                for (paths) |path| std.mem.doNotOptimizeAway(of.findFrom(path, &next) != null);
                return source.test_find_from_misses.load(.monotonic) - before;
            }
        };
        try testing.expectEqual(@as(usize, 0), Count.misses(section, &held));
        // Every second file: each but the first is one search, and the one after a search is found in step.
        try testing.expectEqual(@as(usize, 1), Count.misses(section, &.{ held[0], held[1], held[4], held[5], held[6] }));
        // A file not held is one search, and the next one is still found in step.
        try testing.expectEqual(@as(usize, 1), Count.misses(section, &.{ held[0], "a-b/no.md", held[1], held[2] }));
    }
}

const Reader = struct { root_id: []const u8, path: []const u8, record: []const u8, retained: bool = true };

fn lessThanReference(_: void, a: Reader, b: Reader) bool {
    return switch (std.mem.order(u8, a.root_id, b.root_id)) {
        .lt => true,
        .gt => false,
        .eq => std.mem.order(u8, a.path, b.path) == .lt,
    };
}

/// The candidate of record path `record`: its root is what is before the slash, the legacy root without one.
fn candidateOf(record: []const u8) Reader {
    const slash = std.mem.indexOfScalar(u8, record, '/') orelse return .{ .root_id = "r-legacy", .path = record, .record = record };
    return .{ .root_id = record[0..slash], .path = record[slash + 1 ..], .record = record };
}

/// `indexSource` over `list` against the sort done and `find` alone: the files, their entries' bytes and the
/// `not_retained` count; `sorts` is how many times it must have sorted.
fn expectSource(arena: std.mem.Allocator, section: source.Section, list: []const Reader, sorts: usize) !void {
    const candidates = try arena.alloc(scan.Candidate, list.len);
    for (list, candidates) |item, *candidate| candidate.* = .{ .root_id = item.root_id, .path = item.path, .record = item.record, .retained = item.retained };
    const reference = try arena.dupe(Reader, list);
    std.mem.sort(Reader, reference, {}, lessThanReference);

    const before = scan.test_candidate_sorts.load(.monotonic);
    const got = try scan.indexSource(arena, .{ .pattern = "text" }, section, 7, candidates, 0, .{});
    try testing.expectEqual(sorts, scan.test_candidate_sorts.load(.monotonic) - before);

    var index: usize = 0;
    var not_retained: usize = 0;
    for (reference) |item| {
        const entry = (if (item.retained) section.find(item.record) else null) orelse {
            not_retained += 1;
            continue;
        };
        try testing.expect(index < got.files.len);
        const file = got.files[index];
        try testing.expectEqualStrings(item.root_id, file.root_id);
        try testing.expectEqualStrings(item.path, file.path);
        try testing.expectEqual(index, file.key);
        const bytes = switch (try got.read(got.context, arena, file)) {
            .ok => |value| value,
            else => return error.TestUnexpectedResult,
        };
        try testing.expectEqualStrings(try textOf(arena, entry.path), bytes);
        index += 1;
    }
    try testing.expectEqual(index, got.files.len);
    try testing.expectEqual(not_retained, got.not_scanned.not_retained);
}

test "S6-T84: indexSource sorts only a list out of order, and answers as the sort and find would" {
    var state = std.heap.ArenaAllocator.init(testing.allocator);
    defer state.deinit();
    const arena = state.allocator();
    var random = std.Random.DefaultPrng.init(8406);

    var all: [held.len]Reader = undefined;
    for (&all, held) |*item, record| item.* = candidateOf(record);
    // By root id then path: not the section's order (`a` before `a-b`, `r-legacy` after `c`).
    var in_order = all;
    std.mem.sort(Reader, &in_order, {}, lessThanReference);
    try testing.expectEqualStrings("a/one.md", in_order[0].record);

    for ([_]Layout{ .v1_indexed, .v1_plain, .v2 }) |layout| {
        const section = try sectionOf(arena, layout);
        try expectSource(arena, section, &in_order, 0);
        // Empty and single lists.
        try expectSource(arena, section, &.{}, 0);
        try expectSource(arena, section, &.{candidateOf("b/one.md")}, 0);
        // The section's own order, which the sort changes.
        try expectSource(arena, section, &all, 1);
        // One root in order.
        const run = [_]Reader{ candidateOf("a/one.md"), candidateOf("a/three.md"), candidateOf("a/two.md"), candidateOf("a/two.md.bak") };
        try expectSource(arena, section, &run, 0);
        // Out of order only in the last pair, and only by the root id (the paths rise).
        try expectSource(arena, section, &.{ candidateOf("a/one.md"), candidateOf("a/three.md"), candidateOf("a/two.md"), candidateOf("a/one.md") }, 1);
        try expectSource(arena, section, &.{ candidateOf("b/one.md"), candidateOf("a/two.md") }, 1);
        // Files appended after a list in order, as unchunked files are.
        try expectSource(arena, section, &.{ candidateOf("a/one.md"), candidateOf("b/one.md"), candidateOf("b/two.md"), candidateOf("a/three.md"), candidateOf("a-b/one.md") }, 1);
        // Only the first of a run of neighbouring files is searched for (where the layout has places to look in).
        if (layout != .v1_plain) {
            var candidates: [run.len]scan.Candidate = undefined;
            for (&candidates, run) |*candidate, item| candidate.* = .{ .root_id = item.root_id, .path = item.path, .record = item.record, .retained = true };
            const before = source.test_find_from_misses.load(.monotonic);
            _ = try scan.indexSource(arena, .{ .pattern = "text" }, section, 7, &candidates, 0, .{});
            try testing.expectEqual(@as(usize, 1), source.test_find_from_misses.load(.monotonic) - before);
        }
        // A file the section does not hold, and one whose root keeps no bytes, in an ordered list.
        var lost = candidateOf("a/two.md");
        lost.retained = false;
        try expectSource(arena, section, &.{ candidateOf("a/four.md"), candidateOf("a/one.md"), lost, candidateOf("a/two.md.bak"), candidateOf("zz/none.md") }, 0);
        // Shuffled, and every other file.
        var shuffled = all;
        for (0..50) |_| {
            random.random().shuffle(Reader, &shuffled);
            const count = 1 + random.random().uintLessThan(usize, shuffled.len);
            const part = shuffled[0..count];
            try expectSource(arena, section, part, if (std.sort.isSorted(Reader, part, {}, lessThanReference)) 0 else 1);
        }
        var half: [held.len / 2]Reader = undefined;
        for (&half, 0..) |*item, index| item.* = in_order[2 * index + 1];
        try expectSource(arena, section, &half, 0);
    }
}
