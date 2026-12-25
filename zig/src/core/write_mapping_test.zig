//! S6-T37 (rulings 10, 11, 14, 17): what mapping the previous generation's
//! five section files (four, and from S6-T52 the profile) during a write owes the host, shown by tests that fail
//! with a plant.
//!
//! 11 and 14. Every one of the thirty-two combinations of refused mappings
//!    (documents, lexical, source, state, and from S6-T52 the profile), with the lexical merge streamed and
//!    decoded, and with `keep_generations` 1, 2 and unlimited, writes every
//!    file of every generation byte for byte as the combination with nothing
//!    refused does: a first write, an update that changes, adds and removes,
//!    a rename, an update that changes nothing, and a second rename. A
//!    refused section is read (its range is empty), a mapped one is mapped.
//! 17. A write that fails after the mappings are made (the analyzer does not
//!    match; an allocation fails at each point in turn) leaves the previous
//!    generation whole and readable and no range mapped, two hundred times
//!    over; a write that succeeds leaves no range mapped either; and the
//!    ranges are already unmapped when the write reaches its publish, which
//!    is where the prune of `keep_generations` 1 unlinks the files they map.
//!    A report's strings outlive the mappings: an ambiguous move names its
//!    paths after the write returned.
//! 25. After one update that fills every list the report can carry, no string
//!    or slice of the report lies inside a range the write mapped.
const std = @import("std");
const apply = @import("apply.zig");
const engine = @import("engine.zig");
const snapshot_open = @import("snapshot_open.zig");

const io = std.testing.io;

pub const roots = "[{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\"}]";

fn b64(allocator: std.mem.Allocator, text: []const u8) ![]const u8 {
    const out = try allocator.alloc(u8, std.base64.standard.Encoder.calcSize(text.len));
    return std.base64.standard.Encoder.encode(out, text);
}

pub fn change(allocator: std.mem.Allocator, op: []const u8, path: []const u8, text: []const u8) ![]const u8 {
    return std.fmt.allocPrint(allocator, "{{\"op\":\"{s}\",\"root_id\":\"home\",\"path\":\"{s}\",\"content_base64\":\"{s}\"}}", .{ op, path, try b64(allocator, text) });
}

pub fn body(allocator: std.mem.Allocator, index: usize) ![]const u8 {
    return std.fmt.allocPrint(allocator, "# Note {d}\n\nharbour lantern {d} evidence for the tide table, entry {d}\n\n## Part {d}\n\nflour eggs and the blue folder {d}\n", .{ index, index * 7, index * 13, index, index });
}

pub fn request(allocator: std.mem.Allocator, with_roots: bool, changes: []const []const u8) ![]const u8 {
    const joined = try std.mem.join(allocator, ",", changes);
    if (with_roots) return std.fmt.allocPrint(allocator, "{{\"roots\":{s},\"changes\":[{s}]}}", .{ roots, joined });
    return std.fmt.allocPrint(allocator, "{{\"changes\":[{s}]}}", .{joined});
}

/// The five requests of the sequence, the first of which builds the index.
pub fn requests(allocator: std.mem.Allocator) ![5][]const u8 {
    var first: [12][]const u8 = undefined;
    for (&first, 0..) |*slot, i| slot.* = try change(allocator, "add", try std.fmt.allocPrint(allocator, "n/note-{d}.md", .{i}), try body(allocator, i));
    return .{
        try request(allocator, true, &first),
        // Changes one file, adds two and removes one.
        try request(allocator, false, &.{
            try change(allocator, "change", "n/note-3.md", "# Note 3\n\nthe lantern oil was changed for the harbour walk\n"),
            try change(allocator, "add", "n/extra-1.md", "# Extra\n\nnew words about the harbour wicks\n"),
            try change(allocator, "add", "n/extra-2.txt", "plain text with lanterns\nand tide tables\n"),
            "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"n/note-5.md\"}",
        }),
        // A rename.
        try request(allocator, false, &.{"{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"n/note-7-renamed.md\",\"moved_from\":\"n/note-7.md\"}"}),
        // S6-T56 (CAP-28): an update that changes nothing keeps its generation, so this step changes
        // one file: the sequence still publishes a generation at every step.
        try request(allocator, false, &.{try change(allocator, "change", "n/note-2.md", "# Note 2\n\nthe tide table was copied out again\n")}),
        // A second rename, then a change.
        try request(allocator, false, &.{
            "{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"n/note-8-renamed.md\",\"moved_from\":\"n/note-8.md\"}",
            try change(allocator, "change", "n/note-1.md", "# Note 1\n\nfewer words now\n"),
        }),
    };
}

/// Every file of the index folder with its bytes' hash (the writer's lock
/// aside), as text: equal text is equal bytes.
pub fn listing(allocator: std.mem.Allocator, dir: std.Io.Dir) ![]const u8 {
    var names = std.ArrayList([]const u8).empty;
    var it = dir.iterate();
    while (try it.next(io)) |entry| {
        if (entry.kind != .file or std.mem.eql(u8, entry.name, "WRITER.LOCK")) continue;
        try names.append(allocator, try allocator.dupe(u8, entry.name));
    }
    std.mem.sort([]const u8, names.items, {}, struct {
        fn lessThan(_: void, a: []const u8, b: []const u8) bool {
            return std.mem.order(u8, a, b) == .lt;
        }
    }.lessThan);
    var out = std.ArrayList(u8).empty;
    for (names.items) |name| {
        const bytes = try dir.readFileAlloc(io, name, allocator, .unlimited);
        var digest: [32]u8 = undefined;
        std.crypto.hash.sha2.Sha256.hash(bytes, &digest, .{});
        try out.print(allocator, "{s} {d} {x}\n", .{ name, bytes.len, digest });
    }
    return out.toOwnedSlice(allocator);
}

/// Whether the system still has `bytes` mapped in this process (`msync`
/// answers ENOMEM for a range with no mapping), as `mapped_sections_test.zig`
/// asks it.
fn isMapped(bytes: engine.MappedBytes) bool {
    const result = std.posix.system.msync(bytes.ptr, bytes.len, std.posix.MSF.ASYNC);
    return std.posix.errno(result) == .SUCCESS;
}

fn anyMapped() bool {
    for (apply.test_write_ranges) |range| if (range.len != 0 and isMapped(range)) return true;
    return false;
}

/// What the `test_before_publish` hook saw. The hook runs after the write released its mappings and before
/// anything else is allocated, so the system's answer there cannot be a new mapping at a released address
/// (a question asked after the write returned could be: the write allocates after its release).
var hook_calls: usize = 0;
var hook_saw_mapped = false;

fn recordMapped() void {
    hook_calls += 1;
    if (anyMapped()) hook_saw_mapped = true;
}

fn resetHook() void {
    hook_calls = 0;
    hook_saw_mapped = false;
}

pub fn okReport(outcome: apply.Outcome) !apply.Report {
    switch (outcome) {
        .ok => |report| return report,
        .failed => |failure| {
            std.debug.print("unexpected refusal: {s}\n", .{failure.message});
            return error.TestUnexpectedResult;
        },
    }
}

fn refusal(mask: usize) [5]bool {
    return .{ mask & 1 != 0, mask & 2 != 0, mask & 4 != 0, mask & 8 != 0, mask & 16 != 0 };
}

/// The sequence under one combination of refused mappings; the listing after
/// each write, joined. Also checks, after each update and before the listing
/// is built, that a refused section was read, a section not refused was
/// mapped, and nothing is mapped now.
fn runSequence(allocator: std.mem.Allocator, mask: usize, options: apply.Options) ![]const u8 {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    const all = try requests(allocator);
    var text = std.ArrayList(u8).empty;
    apply.test_refuse_write_map = refusal(mask);
    defer apply.test_refuse_write_map = .{ false, false, false, false, false };
    apply.test_before_publish = recordMapped;
    defer apply.test_before_publish = null;
    for (all, 0..) |one, step| {
        resetHook();
        _ = try okReport(try apply.applyChanges(allocator, io, out, one, options));
        // Before the listing is built: the listing's reads and allocations map pages of their own.
        try std.testing.expectEqual(@as(usize, 1), hook_calls);
        if (step > 0) { // the first write maps nothing: there is no previous generation
            for (apply.test_write_ranges, 0..) |range, which| {
                // The state section is bound whenever a source section is written, and both are here.
                try std.testing.expectEqual(!refusal(mask)[which], range.len != 0);
            }
            // Asked in the hook, after the release and before the publish.
            try std.testing.expect(!hook_saw_mapped);
        }
        try text.print(allocator, "step {d}\n{s}", .{ step, try listing(allocator, out) });
    }
    return text.toOwnedSlice(allocator);
}

test "S6-T37 rulings 11 and 14: the thirty-two combinations of refused mappings write the same files, whatever the merge and the pruning" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const keeps = [_]?usize{ 1, 2, null };
    for (keeps) |keep| {
        for ([_]bool{ false, true }) |decode| {
            const options = apply.Options{ .keep_generations = keep, .decode_previous_lexical = decode };
            const reference = try runSequence(arena, 0, options);
            try std.testing.expect(reference.len > 500);
            for (1..32) |mask| {
                const text = try runSequence(arena, mask, options);
                try std.testing.expectEqualStrings(reference, text);
            }
        }
    }
}

test "S6-T37 ruling 14: the file-name sections on and off write the same files mapped and read" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    for ([_]bool{ false, true }) |names| {
        const options = apply.Options{ .keep_generations = 2, .filename_index = names };
        const reference = try runSequence(arena, 0, options);
        try std.testing.expectEqualStrings(reference, try runSequence(arena, 15, options));
        try std.testing.expectEqualStrings(reference, try runSequence(arena, 5, options));
    }
}

/// A folder with two generations, ready for a third write.
pub const Prepared = struct {
    tmp: std.testing.TmpDir,
    out: std.Io.Dir,

    pub fn init(allocator: std.mem.Allocator, keep: ?usize) !Prepared {
        var tmp = std.testing.tmpDir(.{ .iterate = true });
        errdefer tmp.cleanup();
        try tmp.dir.createDir(io, "out", .default_dir);
        var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
        errdefer out.close(io);
        const all = try requests(allocator);
        for (all[0..2]) |one| _ = try okReport(try apply.applyChanges(allocator, io, out, one, .{ .keep_generations = keep }));
        return .{ .tmp = tmp, .out = out };
    }

    pub fn deinit(p: *Prepared) void {
        p.out.close(io);
        p.tmp.cleanup();
    }
};

fn queryCount(allocator: std.mem.Allocator, dir: std.Io.Dir) !usize {
    const opened = try snapshot_open.openScopedWith(.{ .blocks = std.testing.allocator, .arena = allocator }, io, dir);
    defer snapshot_open.close(opened.engine, opened.folder);
    return (try engine.queryOneShot(opened.engine, allocator, "harbour evidence", 5)).len;
}

test "S6-T37 ruling 17: two hundred writes that fail after the mappings are made leave the generation whole and nothing mapped" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try Prepared.init(arena, 2);
    defer prepared.deinit();
    const before = try listing(arena, prepared.out);
    const found = try queryCount(arena, prepared.out);
    try std.testing.expect(found > 0);
    const third = (try requests(arena))[2];
    for (0..200) |round| {
        // The previous generation's sections are all mapped when this fails: the analyzer is not the index's.
        try std.testing.expectError(error.AnalyzerMismatch, apply.applyChanges(arena, io, prepared.out, third, .{ .analyzer = .v1 }));
        for (apply.test_write_ranges) |range| try std.testing.expect(range.len != 0);
        try std.testing.expect(!anyMapped());
        if (round % 50 == 0) {
            try std.testing.expectEqualStrings(before, try listing(arena, prepared.out));
            try std.testing.expectEqual(found, try queryCount(arena, prepared.out));
        }
    }
    try std.testing.expectEqualStrings(before, try listing(arena, prepared.out));
    // The write that follows the failures succeeds, and nothing is mapped when it publishes.
    apply.test_before_publish = recordMapped;
    defer apply.test_before_publish = null;
    resetHook();
    _ = try okReport(try apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2 }));
    try std.testing.expectEqual(@as(usize, 1), hook_calls);
    try std.testing.expect(!hook_saw_mapped);
}

var reached_publish = false;
var mapped_at_publish = false;

fn noteReachedPublish() void {
    reached_publish = true;
    if (anyMapped()) mapped_at_publish = true;
}

test "S6-T37 ruling 17: a write whose allocation fails at each point in turn leaves the previous generation whole and nothing mapped" {
    var prepared_arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer prepared_arena.deinit();
    var prepared = try Prepared.init(prepared_arena.allocator(), 2);
    defer prepared.deinit();
    const before = try listing(prepared_arena.allocator(), prepared.out);
    const third = (try requests(prepared_arena.allocator()))[2];
    apply.test_before_publish = noteReachedPublish;
    defer apply.test_before_publish = null;
    var failed_after_mapping: usize = 0;
    var index: usize = 0;
    while (index < 20000) : (index += 1) {
        // Every allocation of the write counts: the arena only keeps what the write does not free.
        var attempt = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer attempt.deinit();
        var failing = std.testing.FailingAllocator.init(attempt.allocator(), .{ .fail_index = index });
        reached_publish = false;
        mapped_at_publish = false;
        // S6-T73: a write that fails before it records its ranges leaves the earlier write's here,
        // which were unmapped long ago: only this write's ranges are asked about.
        apply.test_write_ranges = .{ &.{}, &.{}, &.{}, &.{}, &.{} };
        const outcome = apply.applyChanges(failing.allocator(), io, prepared.out, third, .{ .keep_generations = 2 });
        if (outcome) |_| {
            // The allocation that was to fail was never asked for: the write is done. Asked in the hook,
            // after the release (the write allocates after it).
            try std.testing.expect(reached_publish);
            try std.testing.expect(!mapped_at_publish);
            break;
        } else |err| {
            // A refused allocation reaches the caller as `OutOfMemory`, or as `WriteFailed` where a writer met it.
            try std.testing.expect(err == error.OutOfMemory or err == error.WriteFailed);
            for (apply.test_write_ranges) |range| if (range.len != 0) {
                failed_after_mapping += 1;
                break;
            };
            // S6-T73: asked here only of a write that did not reach the hook. From the hook on, the
            // publish allocates after the release, and the hook's answer, below, holds the fact.
            if (!reached_publish) try std.testing.expect(!anyMapped());
            // Whenever the write got as far as the hook, its answer there was: nothing mapped.
            if (reached_publish) try std.testing.expect(!mapped_at_publish);
            // `reached_publish` is set by the hook, just before the publish starts. A failure from there on
            // (the manifest, the state pointer) may or may not have published the generation, so the sweep
            // ends at the first one. Every point before the hook leaves the previous generation as it was.
            if (reached_publish) break;
            try std.testing.expectEqualStrings(before, try listing(prepared_arena.allocator(), prepared.out));
        }
    } else return error.TestUnexpectedResult;
    // Most of the points are after the mappings were made.
    try std.testing.expect(failed_after_mapping > 20);
}

var at_publish_checks: usize = 0;
var at_publish_mapped: usize = 0;

fn atPublish() void {
    at_publish_checks += 1;
    if (anyMapped()) at_publish_mapped += 1;
    for (apply.test_write_ranges) |range| if (range.len != 0) return;
    at_publish_mapped += 1000; // nothing was mapped: the check says nothing
}

test "S6-T37 ruling 17: the ranges are unmapped before the publish, whose prune may unlink what they map, and a write with keep_generations 1 succeeds" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try Prepared.init(arena, 1);
    defer prepared.deinit();
    apply.test_before_publish = atPublish;
    defer apply.test_before_publish = null;
    at_publish_checks = 0;
    at_publish_mapped = 0;
    const all = try requests(arena);
    for (all[2..]) |one| {
        const report = try okReport(try apply.applyChanges(arena, io, prepared.out, one, .{ .keep_generations = 1 }));
        try std.testing.expect(report.pruned_files > 0);
        try std.testing.expectEqual(@as(usize, 0), report.prune_failures);
    }
    try std.testing.expectEqual(@as(usize, 3), at_publish_checks);
    try std.testing.expectEqual(@as(usize, 0), at_publish_mapped);
    try std.testing.expect(try queryCount(arena, prepared.out) > 0);
}

test "S6-T37 ruling 10: an ambiguous move's paths are readable after the write returned and its mappings are gone" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    const same = "# Same\n\nthe same words in two files for the harbour\n";
    _ = try okReport(try apply.applyChanges(arena, io, out, try request(arena, true, &.{
        try change(arena, "add", "a/one.md", same),
        try change(arena, "add", "a/two.md", same),
        try change(arena, "add", "a/other.md", "# Other\n\nnothing alike\n"),
    }), .{}));
    // Both files are removed and two files with the same bytes are added: two sources, two targets, ambiguous.
    apply.test_before_publish = recordMapped;
    defer apply.test_before_publish = null;
    resetHook();
    const report = try okReport(try apply.applyChanges(arena, io, out, try request(arena, false, &.{
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"a/one.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"a/two.md\"}",
        try change(arena, "add", "b/one.md", same),
        try change(arena, "add", "b/two.md", same),
    }), .{ .keep_generations = 1 }));
    try std.testing.expectEqual(@as(usize, 1), hook_calls);
    try std.testing.expect(!hook_saw_mapped);
    for (apply.test_write_ranges) |range| try std.testing.expect(range.len != 0);
    try std.testing.expectEqual(@as(usize, 1), report.ambiguous_moves.len);
    const move = report.ambiguous_moves[0];
    try std.testing.expectEqualStrings("home", move.root_id);
    try std.testing.expectEqual(@as(usize, 64), move.sha256.len);
    try std.testing.expectEqual(@as(usize, 2), move.from.len);
    try std.testing.expectEqualStrings("a/one.md", move.from[0]);
    try std.testing.expectEqualStrings("a/two.md", move.from[1]);
    try std.testing.expectEqualStrings("b/one.md", move.to[0]);
    try std.testing.expectEqualStrings("b/two.md", move.to[1]);
    try std.testing.expectEqual(@as(usize, 2), move.pairs.len);
    try std.testing.expectEqualStrings("a/one.md", move.pairs[0].from);
    try std.testing.expectEqualStrings("b/two.md", move.pairs[1].to);
}

/// Which recorded range (0 documents, 1 lexical, 2 source, 3 state) the bytes of `text` overlap, if any. Only
/// addresses are compared: nothing is read through them.
fn insideRange(text: []const u8) ?usize {
    if (text.len == 0) return null;
    const start = @intFromPtr(text.ptr);
    for (apply.test_write_ranges, 0..) |range, which| {
        if (range.len == 0) continue;
        const from = @intFromPtr(range.ptr);
        if (start < from + range.len and from < start + text.len) return which;
    }
    return null;
}

/// Every string of `value`, wherever it sits, must lie outside the recorded ranges. The walk goes over the
/// structure's own fields with `inline for` over `@typeInfo`, so a list or a field added to `Report` (or to
/// anything it holds) later is walked without anyone remembering to add it here; a kind of field this does
/// not know stops the test's build instead of being skipped. Returns how many strings it looked at.
fn walkStrings(allocator: std.mem.Allocator, comptime T: type, value: T, path: []const u8) !usize {
    switch (@typeInfo(T)) {
        .int, .float, .bool, .@"enum", .void, .comptime_int => return 0,
        .optional => |o| return if (value) |inner| try walkStrings(allocator, o.child, inner, path) else 0,
        .pointer => |p| {
            comptime std.debug.assert(p.size == .slice);
            if (p.child == u8) {
                if (insideRange(value)) |which| {
                    std.debug.print("`{s}` is a string of the previous generation: it lies inside the range of section {d} (0 documents, 1 lexical, 2 source, 3 state) the write mapped and released\n", .{ path, which });
                    return error.TestUnexpectedResult;
                }
                return 1;
            }
            var count: usize = 0;
            for (value, 0..) |item, i| count += try walkStrings(allocator, p.child, item, try std.fmt.allocPrint(allocator, "{s}[{d}]", .{ path, i }));
            return count;
        },
        .@"struct" => |s| {
            var count: usize = 0;
            inline for (s.fields) |field| {
                count += try walkStrings(allocator, field.type, @field(value, field.name), try std.fmt.allocPrint(allocator, "{s}.{s}", .{ path, field.name }));
            }
            return count;
        },
        .@"union" => switch (value) {
            inline else => |payload, tag| return try walkStrings(allocator, @TypeOf(payload), payload, try std.fmt.allocPrint(allocator, "{s}.{s}", .{ path, @tagName(tag) })),
        },
        else => @compileError("walkStrings does not know the kind of " ++ @typeName(T)),
    }
}

fn withFile(allocator: std.mem.Allocator, root_id: []const u8, path: []const u8, file: []const u8, text: []const u8) ![]const u8 {
    return std.fmt.allocPrint(allocator, "{{\"op\":\"add\",\"root_id\":\"{s}\",\"path\":\"{s}\",\"file\":\"{s}\",\"sha256\":\"{x}\"}}", .{ root_id, path, file, hashOf(text) });
}

fn hashOf(text: []const u8) [32]u8 {
    var digest: [32]u8 = undefined;
    std.crypto.hash.sha2.Sha256.hash(text, &digest, .{});
    return digest;
}

// Beside this test, for `apply.zig` (a comment there would move the source digest, which the
// libraries are stamped with, so it is written here instead): `Built.state_roots` and
// `Built.state_files` still hold strings that point into the mapped state section after the
// write has released the mappings. Nothing reads them after the release (only `buildDetached`
// returns a `Built`, and it maps nothing). They must not be read once `previous_maps.release()`
// has run; this test does not see them, since they are not part of what the call returns.
test "S6-T37 ruling 25: nothing the report holds lies inside a section the write mapped, whichever list holds it" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    try tmp.dir.createDir(io, "desk", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    const first_file = "# First\n\n" ++ "a" ** 240 ++ "\n";
    const second_file = "# Second\n\n" ++ "b" ** 239 ++ "\n";
    try tmp.dir.writeFile(io, .{ .sub_path = "desk/first.md", .data = first_file });
    try tmp.dir.writeFile(io, .{ .sub_path = "desk/second.md", .data = second_file });
    const base = try tmp.dir.realPathFileAlloc(io, ".", arena);
    const desk = try std.fmt.allocPrint(arena, "{s}/desk", .{base});
    const both = try std.fmt.allocPrint(arena, "[{{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\"}},{{\"root_id\":\"desk\",\"label\":\"Desk\",\"kind\":\"local\",\"path\":\"{s}\"}}]", .{desk});
    const same = "# Same\n\nthe same words in two files for the harbour\n";
    // The previous generation: files the update will grow, remove and re-add, with every section written.
    const built = try std.fmt.allocPrint(arena, "{{\"roots\":{s},\"changes\":[{s}]}}", .{ both, try std.mem.join(arena, ",", &.{
        try change(arena, "add", "n/note-3.md", try body(arena, 3)),
        try change(arena, "add", "a/one.md", same),
        try change(arena, "add", "a/two.md", same),
        try change(arena, "add", "a/other.md", "# Other\n\nnothing alike\n"),
    }) });
    _ = try okReport(try apply.applyChanges(arena, io, out, built, .{}));
    // One update that fills every list the report can carry: a file grown past the cap that was indexed
    // before and one that is new (too large), a file that is not there (unreadable), a second file read
    // past the byte budget (budget exhausted), a path touched twice (conflict), three refusals (rejected),
    // two removed files whose bytes come back in two new ones (an ambiguous move). One call holds them
    // all: the engine allows each of these together, so there is no second call.
    const too_big = "x" ** 400;
    const update = try std.fmt.allocPrint(arena, "{{\"roots\":{s},\"changes\":[{s}]}}", .{ both, try std.mem.join(arena, ",", &.{
        try change(arena, "change", "n/note-3.md", too_big),
        try change(arena, "add", "n/note-new.md", too_big),
        try withFile(arena, "desk", "missing.md", try std.fmt.allocPrint(arena, "{s}/missing.md", .{desk}), "missing"),
        try withFile(arena, "desk", "first.md", try std.fmt.allocPrint(arena, "{s}/first.md", .{desk}), first_file),
        try withFile(arena, "desk", "second.md", try std.fmt.allocPrint(arena, "{s}/second.md", .{desk}), second_file),
        try change(arena, "add", "n/twice.md", "# Twice\n\nthe first words\n"),
        try change(arena, "change", "n/twice.md", "# Twice\n\nthe second words\n"),
        "{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"n/moved.md\",\"moved_from\":\"n/nothing.md\"}",
        try change(arena, "add", "n/not-text.md", "\xff\xfe"),
        try std.fmt.allocPrint(arena, "{{\"op\":\"add\",\"root_id\":\"home\",\"path\":\"n/claimed.md\",\"content_base64\":\"{s}\",\"sha256\":\"{x}\"}}", .{ try b64(arena, "# Claimed\n"), hashOf("other bytes") }),
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"a/one.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"a/two.md\"}",
        try change(arena, "add", "b/one.md", same),
        try change(arena, "add", "b/two.md", same),
    }) });
    apply.test_before_publish = recordMapped;
    defer apply.test_before_publish = null;
    resetHook();
    const report = try okReport(try apply.applyChanges(arena, io, out, update, .{
        .allow_file_reads = true,
        .budget = .exhaust,
        .max_file_bytes = 300,
        .max_total_bytes = 400,
        .keep_generations = 2,
    }));
    // The scenario still fills every list (else the walk would pass over empty ones), and all four sections were mapped.
    for (apply.test_write_ranges) |range| try std.testing.expect(range.len != 0);
    try std.testing.expectEqual(@as(usize, 1), hook_calls);
    try std.testing.expect(!hook_saw_mapped);
    try std.testing.expectEqual(@as(usize, 2), report.too_large_paths.len);
    try std.testing.expectEqual(@as(usize, 1), report.unreadable_paths.len);
    try std.testing.expectEqual(@as(usize, 1), report.budget_exhausted_paths.len);
    try std.testing.expectEqual(@as(usize, 3), report.rejected.len);
    try std.testing.expectEqual(@as(usize, 1), report.conflicts.len);
    try std.testing.expectEqual(@as(usize, 1), report.ambiguous_moves.len);
    // The control: a string inside a recorded range is seen by the check.
    const state_range = apply.test_write_ranges[3];
    try std.testing.expectEqual(@as(?usize, 3), insideRange(state_range.ptr[0..4]));
    // Every string of what the call returned, the report and anything else in the outcome.
    const walked = try walkStrings(arena, apply.Outcome, .{ .ok = report }, "outcome");
    // Two too-large, one unreadable, one exhausted (root and path each), three refusals (and a reason each),
    // a conflict, an ambiguous move and the analyzer: 30 strings today.
    try std.testing.expect(walked >= 25);
}
