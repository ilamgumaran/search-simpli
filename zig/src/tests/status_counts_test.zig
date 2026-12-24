//! S6-T69: `ss_status`'s `terms` and `postings` when the default scope (every
//! root, no label) hides passages, before the first scored query (every
//! posting list read and counted against one bit per passage) and after it
//! (the statistics table). Each is held to a count made here from the text:
//! every file is one passage of invented words, so `terms` is the number of
//! different words the visible files hold and `postings` the sum over them of
//! each one's different words. `ss_roots` over the same scope gives no terms,
//! so its files and passages are held to the files the scope sees.

const std = @import("std");
const abi = @import("interfaces").abi;
const apply = @import("core").apply;

const io = std.testing.io;

/// Enough files for several blocks of the dictionary and for gaps between two
/// postings that take two bytes.
const file_count = 200;
const shared_words = [_][]const u8{ "zorv", "plim", "quass", "brindle", "vemt", "glorb", "tarn", "plumbex", "nid", "wexel" };

const Shape = struct {
    /// Whether file `i` requires a label of its own.
    labelled: *const fn (usize) bool,
    /// Whether file `i` lies in the root that requires a label.
    in_locked_root: *const fn (usize) bool = never,
    /// How many different labels the labelled files carry.
    labels: usize = 1,
};

fn never(_: usize) bool {
    return false;
}
fn always(_: usize) bool {
    return true;
}
fn everyTenth(i: usize) bool {
    return i % 10 == 0;
}
fn mostly(i: usize) bool {
    return i % 3 != 0;
}
fn thirdFile(i: usize) bool {
    return i % 3 == 1;
}

/// The words of file `i`, a word said twice where it is to have a term
/// frequency above one. The first two files at the ends share a word no other
/// holds.
fn wordsOf(a: std.mem.Allocator, i: usize, words: *std.ArrayList([]const u8)) !void {
    for (shared_words, 0..) |word, j| {
        if ((i * 7 + j * j) % (j + 2) == 0) {
            try words.append(a, word);
            if ((i + j) % 4 == 0) try words.append(a, word);
        }
    }
    try words.append(a, try std.fmt.allocPrint(a, "solo{d}mek", .{i}));
    if (i == 1 or i == file_count - 1) try words.append(a, "farapart");
}

fn expectCounts(shape: Shape) !void {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    const path = try std.fmt.allocPrintSentinel(a, ".zig-cache/tmp/{s}/out", .{tmp.sub_path}, 0);

    var terms = std.StringHashMapUnmanaged(void).empty;
    var postings: usize = 0;
    var visible_open: usize = 0;

    var request = std.ArrayList(u8).empty;
    try request.appendSlice(a,
        \\{"roots":[{"root_id":"open","kind":"host"},{"root_id":"locked","kind":"host","required_labels":["keys"]}],"changes":[
    );
    const encoder = std.base64.standard.Encoder;
    for (0..file_count) |i| {
        var words = std.ArrayList([]const u8).empty;
        try wordsOf(a, i, &words);
        const text = try std.mem.join(a, " ", words.items);
        const encoded = try a.alloc(u8, encoder.calcSize(text.len));
        _ = encoder.encode(encoded, text);
        const locked = shape.in_locked_root(i);
        const labelled = shape.labelled(i);
        if (i != 0) try request.append(a, ',');
        try request.print(a, "{{\"op\":\"add\",\"root_id\":\"{s}\",\"path\":\"f{d:0>3}.txt\",\"content_base64\":\"{s}\"", .{ if (locked) "locked" else "open", i, encoded });
        if (labelled) try request.print(a, ",\"required_labels\":[\"l{d}\"]", .{i % shape.labels});
        try request.append(a, '}');
        if (locked or labelled) continue;
        visible_open += 1;
        var own = std.StringHashMapUnmanaged(void).empty;
        for (words.items) |word| {
            try own.put(a, word, {});
            try terms.put(a, word, {});
        }
        postings += own.count();
    }
    try request.appendSlice(a, "]}");
    switch (try apply.applyChanges(a, io, out, request.items, .{})) {
        .ok => {},
        .failed => |failure| {
            std.debug.print("{s}\n", .{failure.message});
            return error.TestUnexpectedResult;
        },
    }

    const handle = abi.ss_open(path) orelse return error.OpenFailed;
    defer abi.ss_close(handle);
    const counts = try std.fmt.allocPrint(a, "\"documents\":{d},\"terms\":{d},\"postings\":{d},\"files\":{d},", .{ visible_open, terms.count(), postings, visible_open });
    const before = try statusOf(a, handle);
    try expectHolds(before, counts);
    try std.testing.expectEqualStrings(before, try statusOf(a, handle));

    const roots = abi.ss_roots(handle, "{}") orelse return error.RootsFailed;
    defer abi.ss_free(roots);
    try expectHolds(std.mem.span(roots), try std.fmt.allocPrint(a, "\"root_id\":\"open\",\"label\":\"open\",\"kind\":\"host\",\"files\":{d},\"documents\":{d},", .{ visible_open, visible_open }));

    const answer = abi.ss_query(handle, "zorv", null, 0, 5, "{\"retrieval_mode\":\"lexical\"}") orelse return error.QueryFailed;
    abi.ss_free(answer);
    try std.testing.expectEqualStrings(before, try statusOf(a, handle));
}

fn statusOf(a: std.mem.Allocator, handle: *abi.Handle) ![]const u8 {
    const json = abi.ss_status(handle) orelse return error.StatusFailed;
    defer abi.ss_free(json);
    return a.dupe(u8, std.mem.span(json));
}

fn expectHolds(text: []const u8, part: []const u8) !void {
    if (std.mem.indexOf(u8, text, part) != null) return;
    std.debug.print("expected {s}\nin {s}\n", .{ part, text });
    return error.TestUnexpectedResult;
}

test "S6-T69: status counts with no label" {
    try expectCounts(.{ .labelled = never });
}

test "S6-T69: status counts with one file in ten labelled" {
    try expectCounts(.{ .labelled = everyTenth });
}

test "S6-T69: status counts with every file labelled" {
    try expectCounts(.{ .labelled = always });
}

test "S6-T69: status counts with a root that requires a label" {
    try expectCounts(.{ .labelled = never, .in_locked_root = thirdFile });
}

test "S6-T69: status counts with more label sets than a root's statistics hold" {
    try expectCounts(.{ .labelled = mostly, .labels = 70 });
}
