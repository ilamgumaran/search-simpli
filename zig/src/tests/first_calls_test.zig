//! S6-T78: the calls a host makes right after an open. A change that leaves a
//! walk out is held to the engine's own walking path: two handles of one
//! index, one of them marked as `open` marks a dictionary whose later walk
//! would refuse it (`Dictionary.later_walk_refuses`), which keeps every walk
//! and every table. Both are asked the same calls in the same order.

const std = @import("std");
const abi = @import("interfaces").abi;
const apply = @import("core").apply;
const checksum = @import("core").checksum;
const manifest = @import("core").manifest;
const lexical_segment = @import("core").lexical_segment;
const service = @import("operations").service;
const scope = @import("core").scope;

const io = std.testing.io;

const file_count = 90;
const shared_words = [_][]const u8{ "zorv", "plim", "quass", "brindle", "vemt", "glorb", "tarn", "plumbex" };
/// The last term of the dictionary, the one the damage tests change.
const last_word = "zzyqaqa";

const Shape = enum {
    /// No file requires a label.
    none,
    /// Every tenth file requires "keys".
    tenth,
    /// Every file requires "keys".
    every,
    /// Seventy labels, more than one root's statistics hold; every ninth
    /// file requires none.
    many,
    /// Every tenth file requires "keys" and "zed", every other fifth "keys".
    pairs,
    /// Four sets, met in the order "a", "b", "d", "c" (S6-T87: a set past
    /// the third).
    sets,
    /// Every file but one requires "keys".
    one,
    /// Two roots: in "open" one file in ten requires "keys"; in "side" every
    /// file requires a label of its own, more than the statistics of a root
    /// hold.
    two_roots,
    /// Every file requires "keys" and "zed" (S6-T79).
    every_needs_two,
    /// Every file requires one of seventy labels (S6-T79).
    many_all,
    /// Two roots, "open" and "side", one file in five of each requiring
    /// "keys" (S6-T80).
    split,

    fn files(shape: Shape) usize {
        return if (shape == .two_roots) 200 else file_count;
    }

    fn root(shape: Shape, i: usize) []const u8 {
        return if ((shape == .two_roots or shape == .split) and i % 2 == 1) "side" else "open";
    }

    /// The members of the file's `required_labels`, when it has any.
    fn labels(shape: Shape, a: std.mem.Allocator, i: usize) !?[]const u8 {
        return switch (shape) {
            .none => null,
            .tenth => if (i % 10 == 0) "\"keys\"" else null,
            .every => "\"keys\"",
            .many => if (i % 9 == 0) null else try std.fmt.allocPrint(a, "\"l{d}\"", .{i % 70}),
            .pairs => if (i % 10 == 0) "\"keys\",\"zed\"" else if (i % 5 == 0) "\"keys\"" else null,
            .sets => switch (i % 4) {
                0 => "\"a\"",
                1 => "\"b\"",
                2 => "\"d\"",
                else => "\"c\"",
            },
            .one => if (i == 3) null else "\"keys\"",
            .two_roots => if (i % 2 == 1) try std.fmt.allocPrint(a, "\"s{d}\"", .{i}) else if (i % 20 == 0) "\"keys\"" else null,
            .every_needs_two => "\"keys\",\"zed\"",
            .many_all => try std.fmt.allocPrint(a, "\"l{d}\"", .{i % 70}),
            .split => if (i % 5 == 0) "\"keys\"" else null,
        };
    }
};

const Fixture = struct {
    arena: std.heap.ArenaAllocator,
    tmp: std.testing.TmpDir,
    out: std.Io.Dir,
    path: [:0]const u8,

    fn init(f: *Fixture, shape: Shape) !void {
        f.arena = .init(std.testing.allocator);
        f.tmp = std.testing.tmpDir(.{ .iterate = true });
        try f.tmp.dir.createDir(io, "out", .default_dir);
        f.out = try f.tmp.dir.openDir(io, "out", .{ .iterate = true });
        f.path = try std.fmt.allocPrintSentinel(f.arena.allocator(), ".zig-cache/tmp/{s}/out", .{f.tmp.sub_path}, 0);
        try f.change(shape, 0, shape.files());
    }

    fn deinit(f: *Fixture) void {
        f.out.close(io);
        f.tmp.cleanup();
        f.arena.deinit();
    }

    /// Publishes a generation that adds files `from` up to `to`.
    fn change(f: *Fixture, shape: Shape, from: usize, to: usize) !void {
        const a = f.arena.allocator();
        var request = std.ArrayList(u8).empty;
        try request.appendSlice(a, "{\"roots\":[{\"root_id\":\"open\",\"kind\":\"host\"}");
        if (shape == .two_roots or shape == .split) try request.appendSlice(a, ",{\"root_id\":\"side\",\"kind\":\"host\"}");
        try request.appendSlice(a, "],\"changes\":[");
        const encoder = std.base64.standard.Encoder;
        for (from..to) |i| {
            var words = std.ArrayList([]const u8).empty;
            for (shared_words, 0..) |word, j| {
                if ((i * 7 + j * j) % (j + 2) == 0) try words.append(a, word);
            }
            try words.append(a, try std.fmt.allocPrint(a, "solo{d}mek", .{i}));
            try words.append(a, "caf\u{e9}nu");
            if (i % 7 == 0) try words.append(a, last_word);
            const text = try std.mem.join(a, " ", words.items);
            const encoded = try a.alloc(u8, encoder.calcSize(text.len));
            _ = encoder.encode(encoded, text);
            if (i != from) try request.append(a, ',');
            try request.print(a, "{{\"op\":\"add\",\"root_id\":\"{s}\",\"path\":\"f{d:0>3}.txt\",\"content_base64\":\"{s}\"", .{ shape.root(i), i, encoded });
            if (try shape.labels(a, i)) |labels| try request.print(a, ",\"required_labels\":[{s}]", .{labels});
            try request.append(a, '}');
        }
        try request.appendSlice(a, "]}");
        switch (try apply.applyChanges(a, io, f.out, request.items, .{ .filename_index = true })) {
            .ok => {},
            .failed => |failure| {
                std.debug.print("{s}\n", .{failure.message});
                return error.TestUnexpectedResult;
            },
        }
    }

    fn open(f: *Fixture) !*abi.Handle {
        return abi.ss_open(f.path) orelse error.OpenFailed;
    }
};

/// Keeps every walk and table on `handle`, as `open` does for a dictionary
/// whose later walk would refuse it.
fn keepEveryWalk(handle: *abi.Handle) void {
    handle.engine.lexical_index.dictionary.?.later_walk_refuses = true;
}

const Call = enum { status, roots, roots_keys, roots_two, question, question_keys, question_two, question_most, filename_keys, both, named_keys, question_gone, find, find_keys, find_early, vector_keys, question_last, roots_named, roots_named_keys, question_first, question_middle, question_third, roots_keys_zed };

/// The labels of `Shape.many` but "l18", which the fixture meets last: the
/// one set past the 64 a handle keeps.
const most_labels = blk: {
    @setEvalBranchQuota(100_000);
    var list: []const u8 = "\"l0\"";
    for (1..70) |i| {
        if (i != 18) list = list ++ std.fmt.comptimePrint(",\"l{d}\"", .{i});
    }
    break :blk list;
};

/// The answer of one call, or the words of its refusal.
fn ask(a: std.mem.Allocator, handle: *abi.Handle, call: Call) ![]const u8 {
    const words = "zorv plim " ++ last_word;
    const answer: ?[*:0]u8 = switch (call) {
        .status => abi.ss_status(handle),
        .roots => abi.ss_roots(handle, "{}"),
        .roots_keys => abi.ss_roots(handle, "{\"principal_labels\":[\"keys\"]}"),
        .roots_two => abi.ss_roots(handle, "{\"principal_labels\":[\"l1\",\"l2\"]}"),
        .question => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"lexical\"}"),
        .question_keys => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"lexical\",\"principal_labels\":[\"keys\"]}"),
        .question_two => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"lexical\",\"principal_labels\":[\"l1\",\"l2\"]}"),
        .question_most => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"lexical\",\"principal_labels\":[" ++ most_labels ++ "]}"),
        .filename_keys => abi.ss_query(handle, "f001", null, 0, 5, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"filename\",\"principal_labels\":[\"keys\"]}"),
        .both => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\"}"),
        .named_keys => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"lexical\",\"roots\":[\"open\"],\"principal_labels\":[\"keys\"]}"),
        .question_gone => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"lexical\",\"roots\":[\"gone\"],\"principal_labels\":[\"keys\"]}"),
        .question_last => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"lexical\",\"principal_labels\":[\"c\"]}"),
        .find => abi.ss_find(handle, "{\"query\":\"zorv\"}"),
        .roots_named => abi.ss_roots(handle, "{\"roots\":[\"open\"]}"),
        .roots_named_keys => abi.ss_roots(handle, "{\"roots\":[\"open\"],\"principal_labels\":[\"keys\"]}"),
        .roots_keys_zed => abi.ss_roots(handle, "{\"principal_labels\":[\"keys\",\"zed\"]}"),
        .question_first => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"lexical\",\"principal_labels\":[\"a\"]}"),
        .question_middle => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"lexical\",\"principal_labels\":[\"b\"]}"),
        .question_third => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"lexical\",\"principal_labels\":[\"d\"]}"),
        .vector_keys => abi.ss_query(handle, words, null, 0, 5, "{\"retrieval_mode\":\"vector\",\"principal_labels\":[\"keys\"]}"),
        .find_early => abi.ss_find(handle, "{\"query\":\"brindle\",\"principal_labels\":[\"keys\"]}"),
        .find_keys => abi.ss_find(handle, "{\"query\":\"" ++ last_word ++ "\",\"principal_labels\":[\"keys\"]}"),
    };
    return textOf(a, answer);
}

/// The text of `answer`, or of the refusal where there is none.
fn textOf(a: std.mem.Allocator, answer: ?[*:0]u8) ![]const u8 {
    const json = answer orelse return a.dupe(u8, std.mem.span(abi.ss_last_error()));
    defer abi.ss_free(json);
    return a.dupe(u8, std.mem.span(json));
}

const search_start = "{\"tool\":\"search_knowledge\",";
const roots_start = "{\"request\":{\"roots\":";

/// How the answer of `call` begins. A refusal begins with "ss_", and no
/// error object begins as one of these.
fn answerStart(call: Call) []const u8 {
    return switch (call) {
        .status => "{\"ready\":",
        .find, .find_keys, .find_early => "{\"request\":{\"query\":",
        .question, .question_keys, .question_two, .question_most, .question_gone, .question_last, .question_first, .question_middle, .question_third, .filename_keys, .both, .named_keys, .vector_keys => search_start,
        .roots, .roots_keys, .roots_two, .roots_named, .roots_named_keys, .roots_keys_zed => roots_start,
    };
}

/// Asks a call for what it leaves on the handle: it must be answered, not
/// refused, or what is checked after it says nothing. A question's answer
/// also holds results (S6-T87).
fn expectAnswered(a: std.mem.Allocator, handle: *abi.Handle, call: Call) !void {
    const got = try ask(a, handle, call);
    const start = answerStart(call);
    const results = !std.mem.eql(u8, start, search_start) or std.mem.indexOf(u8, got, "\"results\":") != null;
    if (std.mem.startsWith(u8, got, start) and results) return;
    std.debug.print("{s}: {s}\n", .{ @tagName(call), got });
    return error.TestUnexpectedResult;
}

/// Orders of a handle's calls: each kind first at least once, and a status
/// after each kind of question.
const orders = [_][]const Call{
    &.{ .status, .status, .roots, .roots_keys, .roots_two, .status },
    &.{ .question_keys, .status, .roots, .roots_two, .question, .status, .roots_keys, .find_keys, .find },
    &.{ .question, .status, .question_keys, .status, .roots_keys },
    &.{ .find_keys, .status, .roots_two, .find, .question_keys, .question_two, .status },
    &.{ .find, .find_keys, .status, .filename_keys, .both, .named_keys, .question_two, .status, .roots_two },
    &.{ .named_keys, .status, .question, .find_keys },
    &.{ .question_most, .status, .question },
    &.{ .question_gone, .status, .question_keys },
    &.{ .vector_keys, .status },
    &.{ .question_last, .status, .question },
};

/// Every order answers on a handle as it does on one that keeps every walk.
fn expectSameAsWalking(f: *Fixture) !void {
    const a = f.arena.allocator();
    for (orders, 0..) |order, n| {
        const handle = try f.open();
        defer abi.ss_close(handle);
        const walking = try f.open();
        defer abi.ss_close(walking);
        keepEveryWalk(walking);
        for (order, 0..) |call, k| {
            const expected = try ask(a, walking, call);
            const found = try ask(a, handle, call);
            if (!std.mem.eql(u8, expected, found)) {
                std.debug.print("order {d}, call {d} ({s}):\n{s}\n{s}\n", .{ n, k, @tagName(call), expected, found });
                return error.TestUnexpectedResult;
            }
        }
    }
}

test "S6-T78: every answer is that of a handle that keeps every walk" {
    for (std.enums.values(Shape)) |shape| {
        var f: Fixture = undefined;
        try f.init(shape);
        defer f.deinit();
        try expectSameAsWalking(&f);
    }
}

test "S6-T78: the fixture answers filename and both questions" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    const handle = try f.open();
    defer abi.ss_close(handle);
    // A question refused alike on both handles would compare nothing.
    for ([_]Call{ .filename_keys, .both }) |call| {
        const got = try ask(a, handle, call);
        try std.testing.expect(std.mem.indexOf(u8, got, "\"chunk_id\"") != null);
    }
}

test "S6-T78: a scope that sees no passage walks no list" {
    var f: Fixture = undefined;
    try f.init(.every);
    defer f.deinit();
    const a = f.arena.allocator();
    const handle = try f.open();
    defer abi.ss_close(handle);
    const walks = service.status_list_walks;
    const status = try ask(a, handle, .status);
    try std.testing.expect(std.mem.indexOf(u8, status, "\"documents\":0,\"terms\":0,\"postings\":0,") != null);
    _ = try ask(a, handle, .roots);
    try std.testing.expectEqual(walks, service.status_list_walks);
}

/// Changes byte `at` of the lexical section to `value` and makes the
/// section's checksum and the manifest's good again, so that only the walk
/// over the lists can refuse.
fn damage(f: *Fixture, at: usize, value: u8) !void {
    const a = f.arena.allocator();
    var metadata = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    const bytes = try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited);
    bytes[at] = value;
    const header = lexical_segment.headerLengthOfBytes(bytes);
    const flags = std.mem.readInt(u16, bytes[10..12], .little);
    const sum = checksum.compute(checksum.kindOfFlags(flags), bytes[0 .. header - 8], bytes[header..]);
    std.mem.writeInt(u64, bytes[header - 8 ..][0..8], sum, .little);
    try f.out.writeFile(io, .{ .sub_path = metadata.lexical_file, .data = bytes });
    metadata.lexical_checksum = sum;
    const buffer = try a.alloc(u8, try manifest.encodedLength(metadata));
    try f.out.writeFile(io, .{ .sub_path = "MANIFEST", .data = try manifest.encode(metadata, buffer) });
}

const Section = struct { bytes: []const u8, name: []const u8 };

fn lexicalSection(f: *Fixture) !Section {
    const a = f.arena.allocator();
    const metadata = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    return .{ .bytes = try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited), .name = metadata.lexical_file };
}

test "S6-T78: a term that is not UTF-8 is refused as before" {
    for ([_]Shape{ .tenth, .every, .many }) |shape| {
        var f: Fixture = undefined;
        try f.init(shape);
        defer f.deinit();
        const a = f.arena.allocator();
        const section = try lexicalSection(&f);
        // A term is stored as what differs from the one before it: the last
        // one, after "zorv", as all but its first byte.
        const at = std.mem.lastIndexOf(u8, section.bytes, last_word[1..]).?;
        try damage(&f, at + 2, 0xff);
        const handle = try f.open();
        defer abi.ss_close(handle);
        try std.testing.expect(handle.engine.lexical_index.laterWalkRefuses());
        for ([_]Call{ .status, .status, .roots }) |call| {
            const got = try ask(a, handle, call);
            try std.testing.expect(std.mem.endsWith(u8, got, "InvalidTerm"));
        }
        // The first question and the first find, each on a handle of its own,
        // also by one who sees every record. A vector question reads the term
        // only for the statistics table.
        for ([_]Call{ .question, .question_keys, .vector_keys, .find, .find_keys, .find_early }) |call| {
            const fresh = try f.open();
            defer abi.ss_close(fresh);
            const got = try ask(a, fresh, call);
            try std.testing.expect(std.mem.endsWith(u8, got, "InvalidTerm"));
        }
        try expectSameAsWalking(&f);
    }
}

test "S6-T78: damaged dictionaries answer or refuse as on a handle that keeps every walk" {
    var opened: usize = 0;
    var refused_later: usize = 0;
    for ([_]Shape{ .tenth, .every }) |shape| {
        var f: Fixture = undefined;
        try f.init(shape);
        defer f.deinit();
        const clean = try lexicalSection(&f);
        const metadata = try f.out.readFileAlloc(io, "MANIFEST", f.arena.allocator(), .unlimited);
        // The dictionary section follows the document lengths.
        const header = lexical_segment.headerLengthOfBytes(clean.bytes);
        const lengths: usize = @intCast(std.mem.readInt(u64, clean.bytes[32..40], .little));
        const size: usize = @intCast(std.mem.readInt(u64, clean.bytes[40..48], .little));
        var at = header + lengths;
        while (at < header + lengths + size) : (at += 11) {
            for ([_]u8{ clean.bytes[at] ^ 0x80, 0xc3 }) |value| {
                if (value == clean.bytes[at]) continue;
                try f.out.writeFile(io, .{ .sub_path = clean.name, .data = clean.bytes });
                try f.out.writeFile(io, .{ .sub_path = "MANIFEST", .data = metadata });
                try damage(&f, at, value);
                const handle = abi.ss_open(f.path) orelse continue;
                defer abi.ss_close(handle);
                opened += 1;
                const walking = try f.open();
                defer abi.ss_close(walking);
                keepEveryWalk(walking);
                var scratch = std.heap.ArenaAllocator.init(std.testing.allocator);
                defer scratch.deinit();
                const a = scratch.allocator();
                for ([_]Call{ .status, .roots, .question_keys, .status, .question, .find_keys }) |call| {
                    const expected = try ask(a, walking, call);
                    try std.testing.expectEqualStrings(expected, try ask(a, handle, call));
                    if (std.mem.endsWith(u8, expected, "InvalidTerm")) refused_later += 1;
                }
            }
        }
    }
    // The set reaches what it is for: indexes that open and are refused later.
    try std.testing.expect(opened > 0 and refused_later > 0);
}

test "S6-T78: a second status of the default scope walks nothing" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    const handle = try f.open();
    defer abi.ss_close(handle);
    const walks = service.status_list_walks;
    const first = try ask(a, handle, .status);
    try std.testing.expectEqual(walks + 1, service.status_list_walks);
    const visible = scope.visible_walks;
    try std.testing.expectEqualStrings(first, try ask(a, handle, .status));
    _ = try ask(a, handle, .roots);
    try std.testing.expectEqual(walks + 1, service.status_list_walks);
    try std.testing.expectEqual(visible, scope.visible_walks);
    // A request that names a label is walked each time, where it sees part.
    // (S6-T79: asked of `index_status`; `roots` no longer walks.)
    const labelled: scope.Request = .{ .principal_labels = &.{ "l1", "l2" } };
    _ = try statusOf(a, handle, labelled);
    _ = try statusOf(a, handle, labelled);
    try std.testing.expectEqual(walks + 3, service.status_list_walks);
}

fn askStatus(handle: *abi.Handle, expected: []const u8, wrong: *std.atomic.Value(u32)) void {
    for (0..40) |_| {
        var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena.deinit();
        const got = ask(arena.allocator(), handle, .status) catch "";
        if (!std.mem.eql(u8, expected, got)) _ = wrong.fetchAdd(1, .monotonic);
    }
}

test "S6-T78: threads making the first status at once answer alike" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    const walking = try f.open();
    defer abi.ss_close(walking);
    keepEveryWalk(walking);
    const expected = try ask(a, walking, .status);
    var wrong: std.atomic.Value(u32) = .init(0);
    for (0..5) |_| {
        const handle = try f.open();
        defer abi.ss_close(handle);
        var threads: [4]std.Thread = undefined;
        for (&threads) |*thread| thread.* = try std.Thread.spawn(.{}, askStatus, .{ handle, expected, &wrong });
        for (threads) |thread| thread.join();
    }
    try std.testing.expectEqual(@as(u32, 0), wrong.load(.monotonic));
}

test "S6-T78: a generation published beneath a handle leaves its counts its own" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    const early = try f.open();
    defer abi.ss_close(early);
    const late = try f.open();
    defer abi.ss_close(late);
    const before = try ask(a, early, .status);
    try f.change(.tenth, file_count, file_count + 30);
    // `late` makes its first status after the change, over what it opened.
    try std.testing.expectEqualStrings(before, try ask(a, late, .status));
    try std.testing.expectEqualStrings(before, try ask(a, early, .status));
    const next = try f.open();
    defer abi.ss_close(next);
    const after = try ask(a, next, .status);
    try std.testing.expect(!std.mem.eql(u8, before, after));
    const walking = try f.open();
    defer abi.ss_close(walking);
    keepEveryWalk(walking);
    try std.testing.expectEqualStrings(try ask(a, walking, .status), after);
}

test "S6-T78: past the statistics' label sets a status counts by bits after a question too" {
    var f: Fixture = undefined;
    try f.init(.many);
    defer f.deinit();
    const a = f.arena.allocator();
    const walking = try f.open();
    defer abi.ss_close(walking);
    keepEveryWalk(walking);
    const before = try f.open();
    defer abi.ss_close(before);
    const after = try f.open();
    defer abi.ss_close(after);

    var bits = service.status_bit_walks;
    const early = try ask(a, before, .status);
    try std.testing.expectEqual(bits + 1, service.status_bit_walks);
    try expectAnswered(a, after, .question);
    try std.testing.expect(after.folder.loadedStatistics().?.exact_documents.len != 0);
    bits = service.status_bit_walks;
    const late = try ask(a, after, .status);
    try std.testing.expectEqual(bits + 1, service.status_bit_walks);
    try expectAnswered(a, walking, .question);
    bits = service.status_bit_walks;
    try std.testing.expectEqualStrings(try ask(a, walking, .status), late);
    try std.testing.expectEqualStrings(early, late);
    try std.testing.expectEqual(bits, service.status_bit_walks);
}

fn hasTable(handle: *const abi.Handle) bool {
    return handle.folder.loadedStatistics() != null;
}

test "S6-T78: a request that hides nothing builds no statistics table" {
    for ([_]Shape{ .none, .tenth, .every }) |shape| {
        var f: Fixture = undefined;
        try f.init(shape);
        defer f.deinit();
        const a = f.arena.allocator();
        const handle = try f.open();
        defer abi.ss_close(handle);
        const calls: []const Call = if (shape == .none)
            &.{ .find, .question, .filename_keys, .both, .named_keys, .find_keys }
        else
            &.{ .find_keys, .question_keys, .filename_keys, .named_keys };
        for (calls) |call| {
            try expectAnswered(a, handle, call);
            try std.testing.expect(!hasTable(handle));
        }
        if (shape == .none) continue;
        try expectAnswered(a, handle, .question);
        // S6-T79: where every file requires a label, one with none sees no
        // passage and no table is built for that question either.
        try std.testing.expectEqual(shape == .tenth, hasTable(handle));
    }
}

test "S6-T78: a request that does not hold every label builds the table" {
    for ([_]Shape{ .tenth, .every, .many }) |shape| {
        var f: Fixture = undefined;
        try f.init(shape);
        defer f.deinit();
        const a = f.arena.allocator();
        for ([_]Call{ .question, .question_two, .question_most, .question_gone, .find }) |call| {
            // Seventy sets are all held by a holder of all but the last
            // only where there is no such label.
            if (call == .question_most and shape != .many) continue;
            const handle = try f.open();
            defer abi.ss_close(handle);
            try expectAnswered(a, handle, call);
            // S6-T79: where every file requires "keys", a request without it
            // sees no passage and builds none.
            const sees_nothing = shape == .every and (call == .question or call == .question_two or call == .find);
            try std.testing.expectEqual(!sees_nothing, hasTable(handle));
        }
    }
}

fn statusInto(handle: *abi.Handle, out: *?[*:0]u8, done: *std.atomic.Value(bool)) void {
    out.* = abi.ss_status(handle);
    done.store(true, .release);
}

test "S6-T78: a first status does not wait on a busy handle" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    const walking = try f.open();
    defer abi.ss_close(walking);
    keepEveryWalk(walking);
    const expected = try ask(a, walking, .status);
    const handle = try f.open();
    defer abi.ss_close(handle);

    // The lock a load holds, held by the test.
    const loads = handle.folder.loads;
    loads.mutex.lockUncancelable(loads.io);
    var got: ?[*:0]u8 = null;
    var done: std.atomic.Value(bool) = .init(false);
    const thread = try std.Thread.spawn(.{}, statusInto, .{ handle, &got, &done });
    // Bounded: a status that waits fails the test and does not hang it.
    var waits: u32 = 0;
    while (!done.load(.acquire) and waits < 2000) : (waits += 1) try io.sleep(.fromMilliseconds(5), .awake);
    const ended = done.load(.acquire);
    const kept_while_busy = handle.folder.defaultCounts() != null;
    loads.mutex.unlock(loads.io);
    thread.join();
    defer if (got) |json| abi.ss_free(json);
    try std.testing.expect(ended);
    try std.testing.expectEqualStrings(expected, std.mem.span(got.?));
    try std.testing.expect(!kept_while_busy);

    // With the lock free the next call walks and keeps, and no later one walks.
    const walks = service.status_list_walks;
    try std.testing.expectEqualStrings(expected, try ask(a, handle, .status));
    try std.testing.expect(handle.folder.defaultCounts() != null);
    try std.testing.expectEqualStrings(expected, try ask(a, handle, .status));
    try std.testing.expectEqual(walks + 1, service.status_list_walks);
}

test "S6-T78: index_status under named roots and labels is that of a handle that keeps every walk" {
    const requests = [_]scope.Request{
        .{},
        .{ .roots = &.{"open"} },
        .{ .roots = &.{"side"} },
        .{ .roots = &.{"gone"} },
        .{ .principal_labels = &.{"keys"} },
        .{ .principal_labels = &.{"c"} },
        .{ .roots = &.{"open"}, .principal_labels = &.{"keys"} },
        .{},
    };
    for (std.enums.values(Shape)) |shape| {
        var f: Fixture = undefined;
        try f.init(shape);
        defer f.deinit();
        const a = f.arena.allocator();
        // Before any question, and after one that builds the table.
        for ([_]bool{ false, true }) |asked| {
            const handle = try f.open();
            defer abi.ss_close(handle);
            const walking = try f.open();
            defer abi.ss_close(walking);
            keepEveryWalk(walking);
            if (asked) {
                try expectAnswered(a, handle, .question);
                try expectAnswered(a, walking, .question);
            }
            for (requests, 0..) |request, n| {
                const expected = try statusOf(a, walking, request);
                const found = try statusOf(a, handle, request);
                if (!std.mem.eql(u8, expected, found)) {
                    std.debug.print("{s}, request {d}:\n{s}\n{s}\n", .{ @tagName(shape), n, expected, found });
                    return error.TestUnexpectedResult;
                }
            }
        }
    }
}

/// What `index_status` counts in the request's scope.
fn statusOf(a: std.mem.Allocator, handle: *abi.Handle, request: scope.Request) ![]const u8 {
    const scoped = service.ScopedService{ .service = .{ .engine = handle.engine, .folder = handle.folder } };
    const status = try scoped.indexStatus(a, request);
    return std.fmt.allocPrint(a, "documents {d} terms {d} postings {d} files {d}", .{ status.documents, status.terms, status.postings, status.files });
}

fn gather(handle: *abi.Handle, started: *std.atomic.Value(bool), done: *std.atomic.Value(bool)) void {
    started.store(true, .release);
    _ = handle.folder.hidesNothing(null, &.{});
    done.store(true, .release);
}

test "S6-T78: the label sets are gathered under the handle's lock" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const handle = try f.open();
    defer abi.ss_close(handle);
    const loads = handle.folder.loads;
    loads.mutex.lockUncancelable(loads.io);
    var started: std.atomic.Value(bool) = .init(false);
    var done: std.atomic.Value(bool) = .init(false);
    const thread = try std.Thread.spawn(.{}, gather, .{ handle, &started, &done });
    while (!started.load(.acquire)) try io.sleep(.fromMilliseconds(1), .awake);
    try io.sleep(.fromMilliseconds(200), .awake);
    const gathered_while_held = done.load(.acquire);
    loads.mutex.unlock(loads.io);
    thread.join();
    try std.testing.expect(!gathered_while_held);
}

const first_questions = [_]Call{ .question_last, .question, .question_keys };

fn askFirst(handle: *abi.Handle, expected: *const [first_questions.len][]const u8, go: *std.atomic.Value(bool), wrong: *std.atomic.Value(u32), slot: usize, stagger: bool) void {
    while (!go.load(.acquire)) std.atomic.spinLoopHint();
    // A late thread arrives while an early one may still be gathering.
    if (stagger and slot != 0) io.sleep(.fromMilliseconds(@intCast(slot * 2)), .awake) catch {};
    for (0..first_questions.len) |i| {
        const k = (slot + i) % first_questions.len;
        var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena.deinit();
        const got = ask(arena.allocator(), handle, first_questions[k]) catch "";
        if (!std.mem.eql(u8, expected[k], got)) _ = wrong.fetchAdd(1, .monotonic);
    }
}

test "S6-T78: threads asking a handle's first questions at once answer as one does" {
    var f: Fixture = undefined;
    try f.init(.sets);
    defer f.deinit();
    const a = f.arena.allocator();
    const walking = try f.open();
    defer abi.ss_close(walking);
    keepEveryWalk(walking);
    var expected: [first_questions.len][]const u8 = undefined;
    for (&expected, first_questions) |*answer, call| answer.* = try ask(a, walking, call);
    var wrong: std.atomic.Value(u32) = .init(0);
    for (0..40) |round| {
        const handle = try f.open();
        defer abi.ss_close(handle);
        var go: std.atomic.Value(bool) = .init(false);
        var threads: [8]std.Thread = undefined;
        for (&threads, 0..) |*thread, slot| thread.* = try std.Thread.spawn(.{}, askFirst, .{ handle, &expected, &go, &wrong, slot, round % 2 == 1 });
        go.store(true, .release);
        for (threads) |thread| thread.join();
    }
    try std.testing.expectEqual(@as(u32, 0), wrong.load(.monotonic));
}

test "S6-T78: a term that is not UTF-8 is named before broken positions" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    // The first byte of the positions section: the first list's positions.
    const whole = try lexicalSection(&f);
    var positions: usize = lexical_segment.headerLengthOfBytes(whole.bytes);
    for (0..3) |i| positions += @intCast(std.mem.readInt(u64, whole.bytes[32 + 8 * i ..][0..8], .little));
    // A byte that says more follows: the list no longer ends where it should.
    try damage(&f, positions, 0xff);
    {
        const handle = try f.open();
        defer abi.ss_close(handle);
        try std.testing.expect(std.mem.endsWith(u8, try ask(a, handle, .find_keys), "InvalidPositions"));
    }
    const section = try lexicalSection(&f);
    const at = std.mem.lastIndexOf(u8, section.bytes, last_word[1..]).?;
    try damage(&f, at + 2, 0xff);
    // The statistics table is read before the positions, also for one who
    // sees every record.
    for ([_]Call{ .find_keys, .find_early }) |call| {
        const handle = try f.open();
        defer abi.ss_close(handle);
        try std.testing.expect(std.mem.endsWith(u8, try ask(a, handle, call), "InvalidTerm"));
    }
}

test "S6-T79: `roots` over a partly hidden scope walks no list" {
    for ([_]Shape{ .tenth, .many, .sets, .two_roots }) |shape| {
        var f: Fixture = undefined;
        try f.init(shape);
        defer f.deinit();
        const a = f.arena.allocator();
        // On a fresh handle, and after a question by one who sees part.
        for ([_]bool{ false, true }) |asked| {
            const handle = try f.open();
            defer abi.ss_close(handle);
            if (asked) try expectAnswered(a, handle, .question_keys);
            const walks = service.status_list_walks;
            const visible = scope.visible_walks;
            for ([_]Call{ .roots, .roots_keys, .roots_two, .roots }) |call| {
                const got = try ask(a, handle, call);
                try std.testing.expect(std.mem.indexOf(u8, got, "\"roots\"") != null);
            }
            try std.testing.expectEqual(walks, service.status_list_walks);
            try std.testing.expectEqual(visible, scope.visible_walks);
        }
    }
}

test "S6-T79: `roots` walks as before where a later walk refuses" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    const handle = try f.open();
    defer abi.ss_close(handle);
    keepEveryWalk(handle);
    const walks = service.status_list_walks;
    _ = try ask(a, handle, .roots);
    _ = try ask(a, handle, .roots);
    _ = try ask(a, handle, .roots_two);
    _ = try ask(a, handle, .roots_named);
    _ = try ask(a, handle, .roots_named_keys);
    // Four walks: the last asks with "keys", sees every passage and has no
    // list to walk.
    try std.testing.expectEqual(walks + 4, service.status_list_walks);

    // An index that does refuse, asked with roots named and with none.
    const section = try lexicalSection(&f);
    const at = std.mem.lastIndexOf(u8, section.bytes, last_word[1..]).?;
    try damage(&f, at + 2, 0xff);
    const damaged = try f.open();
    defer abi.ss_close(damaged);
    try std.testing.expect(damaged.engine.lexical_index.laterWalkRefuses());
    // Not asked with "keys": that one has no list to walk here, as above.
    for ([_]Call{ .roots_named, .roots, .roots_named }) |call| {
        const got = try ask(a, damaged, call);
        try std.testing.expect(std.mem.endsWith(u8, got, "InvalidTerm"));
    }
}

/// The roots a `roots` call over `split` can ask for, and which of the two
/// roots it then asks of. A root that does not exist is not listed.
const AskedRoots = struct { json: ?[]const u8, open: bool, side: bool };
const asked_roots = [_]AskedRoots{
    .{ .json = null, .open = true, .side = true },
    .{ .json = "[\"open\"]", .open = true, .side = false },
    .{ .json = "[\"side\"]", .open = false, .side = true },
    .{ .json = "[\"open\",\"side\"]", .open = true, .side = true },
    .{ .json = "[\"gone\"]", .open = false, .side = false },
    .{ .json = "[\"open\",\"gone\"]", .open = true, .side = false },
    .{ .json = "[]", .open = false, .side = false },
};

/// The labels a caller can hold. No file of `split` requires "zed" alone.
const HeldLabels = struct { json: ?[]const u8, keys: bool, zed: bool };
const held_labels = [_]HeldLabels{
    .{ .json = null, .keys = false, .zed = false },
    .{ .json = "[\"zed\"]", .keys = false, .zed = true },
    .{ .json = "[\"keys\"]", .keys = true, .zed = false },
    .{ .json = "[\"keys\",\"zed\"]", .keys = true, .zed = true },
};

fn rootsOptions(a: std.mem.Allocator, roots: ?[]const u8, labels: ?[]const u8) ![:0]const u8 {
    var members = std.ArrayList([]const u8).empty;
    if (roots) |json| try members.append(a, try std.fmt.allocPrint(a, "\"roots\":{s}", .{json}));
    if (labels) |json| try members.append(a, try std.fmt.allocPrint(a, "\"principal_labels\":{s}", .{json}));
    return std.fmt.allocPrintSentinel(a, "{{{s}}}", .{try std.mem.join(a, ",", members.items)}, 0);
}

const RootsAnswer = struct { roots: []const struct { root_id: []const u8, files: usize, documents: usize, pending: usize } };

test "S6-T80: `roots` that leaves a root out refuses a refusing index" {
    var f: Fixture = undefined;
    try f.init(.split);
    defer f.deinit();
    const a = f.arena.allocator();
    const section = try lexicalSection(&f);
    try damage(&f, std.mem.lastIndexOf(u8, section.bytes, last_word[1..]).? + 2, 0xff);
    // S6-T87: every pairing of the roots asked and the labels held, each on a
    // handle of its own, asked twice: as its first call and after that one.
    // Only one who holds "keys" and asks of both roots leaves none out, and is
    // answered; every other is refused. The same on a handle where one who is
    // answered asked `roots` first, and after a `status`, which is refused.
    for ([_]?Call{ null, .roots_keys, .status }) |before| {
        for (asked_roots) |asked| {
            for (held_labels) |held| {
                const options = try rootsOptions(a, asked.json, held.json);
                errdefer std.debug.print("{s} after {s}\n", .{ options, if (before) |call| @tagName(call) else "no call" });
                const answered = held.keys and asked.open and asked.side;
                const handle = try f.open();
                defer abi.ss_close(handle);
                try std.testing.expect(handle.engine.lexical_index.laterWalkRefuses());
                if (before) |call| {
                    if (call == .status) {
                        try std.testing.expectEqualStrings("ss_status: SS_ERR_INTERNAL: InvalidTerm", try ask(a, handle, call));
                    } else try expectAnswered(a, handle, call);
                }
                for (0..2) |time| {
                    errdefer std.debug.print("time {d}\n", .{time});
                    const got = try textOf(a, abi.ss_roots(handle, options));
                    if (!answered) {
                        try std.testing.expectEqualStrings("ss_roots: SS_ERR_INTERNAL: InvalidTerm", got);
                        continue;
                    }
                    try std.testing.expect(std.mem.startsWith(u8, got, roots_start));
                    const answer = try std.json.parseFromSliceLeaky(RootsAnswer, a, got, .{ .ignore_unknown_fields = true });
                    try std.testing.expectEqual(@as(usize, 2), answer.roots.len);
                    for (answer.roots, [_][]const u8{ "open", "side" }) |root, id| {
                        try std.testing.expectEqualStrings(id, root.root_id);
                        try std.testing.expectEqual(@as(usize, file_count / 2), root.documents);
                        try std.testing.expectEqual(@as(usize, file_count / 2), root.files);
                    }
                }
            }
        }
    }
}

/// Publishes a generation that adds one file waiting to be indexed to each of
/// `roots`, in the shape `split`, and to each of `keyed` one that requires
/// "keys", and to `both` one that requires "keys" and "zed".
fn wait(f: *Fixture, roots: []const []const u8, keyed: []const []const u8, both: []const u8) !void {
    const a = f.arena.allocator();
    var request = std.ArrayList(u8).empty;
    try request.appendSlice(a, "{\"roots\":[{\"root_id\":\"open\",\"kind\":\"host\"},{\"root_id\":\"side\",\"kind\":\"host\"}],\"changes\":[");
    for (roots, 0..) |root, i| {
        if (i != 0) try request.append(a, ',');
        try request.print(a, "{{\"op\":\"pending\",\"root_id\":\"{s}\",\"path\":\"wait{d}.txt\",\"size\":7}}", .{ root, i });
    }
    for (keyed) |root| try request.print(a, ",{{\"op\":\"pending\",\"root_id\":\"{s}\",\"path\":\"hidden.txt\",\"size\":7,\"required_labels\":[\"keys\"]}}", .{root});
    try request.print(a, ",{{\"op\":\"pending\",\"root_id\":\"{s}\",\"path\":\"both.txt\",\"size\":7,\"required_labels\":[\"keys\",\"zed\"]}}", .{both});
    try request.appendSlice(a, "]}");
    switch (try apply.applyChanges(a, io, f.out, request.items, .{ .filename_index = true })) {
        .ok => {},
        .failed => |failure| {
            std.debug.print("{s}\n", .{failure.message});
            return error.TestUnexpectedResult;
        },
    }
}

test "S6-T80: `roots` counts the files waiting in each root" {
    var f: Fixture = undefined;
    try f.init(.split);
    defer f.deinit();
    try wait(&f, &.{ "open", "side", "open" }, &.{ "open", "side" }, "open");
    const a = f.arena.allocator();
    // S6-T87: every pairing of the roots asked and the labels held, in each
    // round, each on a handle of its own. The rounds: a handle's first call;
    // after a status; after a question that builds the table; after one by a
    // holder of every label of an indexed file, which builds none; after a
    // `find` by one with no label, which builds it; after a `find` by a
    // holder; after `roots` by a holder of "keys", by one with no label and
    // by a holder of "keys" and "zed", who sees every waiting file, so that
    // what one caller is told is not told to the next.
    for ([_]?Call{ null, .status, .question, .question_keys, .find, .find_keys, .roots_keys, .roots, .roots_keys_zed }) |before| {
        for (asked_roots) |asked| {
            for (held_labels) |held| {
                const options = try rootsOptions(a, asked.json, held.json);
                errdefer std.debug.print("{s} after {s}\n", .{ options, if (before) |call| @tagName(call) else "no question" });
                // What the fixture makes of it: a root is listed where it is
                // named or none is. In each root one waiting file requires
                // "keys"; in "open" one more requires "keys" and "zed". Every
                // fifth indexed file requires "keys", half of them in each
                // root.
                const documents: usize = file_count / 2 - @as(usize, if (held.keys) 0 else file_count / 10);
                var open: usize = 2;
                var side: usize = 1;
                if (held.keys) {
                    open += 1;
                    side += 1;
                    if (held.zed) open += 1;
                }
                const handle = try f.open();
                defer abi.ss_close(handle);
                if (before) |call| {
                    try expectAnswered(a, handle, call);
                    try std.testing.expectEqual(call == .question or call == .find, hasTable(handle));
                }
                // Asked twice: the second answer counts as the first.
                for (0..2) |time| {
                    errdefer std.debug.print("time {d}\n", .{time});
                    const got = try textOf(a, abi.ss_roots(handle, options));
                    const answer = try std.json.parseFromSliceLeaky(RootsAnswer, a, got, .{ .ignore_unknown_fields = true });
                    var listed: usize = 0;
                    for ([_]struct { root_id: []const u8, asked: bool, pending: usize }{
                        .{ .root_id = "open", .asked = asked.open, .pending = open },
                        .{ .root_id = "side", .asked = asked.side, .pending = side },
                    }) |root| {
                        if (!root.asked) continue;
                        try std.testing.expect(listed < answer.roots.len);
                        try std.testing.expectEqualStrings(root.root_id, answer.roots[listed].root_id);
                        try std.testing.expectEqual(root.pending, answer.roots[listed].pending);
                        try std.testing.expectEqual(documents, answer.roots[listed].documents);
                        // Each indexed file of the fixture is one passage.
                        try std.testing.expectEqual(documents, answer.roots[listed].files);
                        listed += 1;
                    }
                    try std.testing.expectEqual(listed, answer.roots.len);
                }
            }
        }
    }
}

test "S6-T79: a status after `roots` of the default scope counts once" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    const walking = try f.open();
    defer abi.ss_close(walking);
    keepEveryWalk(walking);
    const expected = try ask(a, walking, .status);
    const handle = try f.open();
    defer abi.ss_close(handle);
    try expectAnswered(a, handle, .roots);
    try std.testing.expect(handle.folder.defaultCounts() == null);
    const walks = service.status_list_walks;
    try std.testing.expectEqualStrings(expected, try ask(a, handle, .status));
    try std.testing.expectEqualStrings(expected, try ask(a, handle, .status));
    try std.testing.expectEqual(walks + 1, service.status_list_walks);
}

/// The calls of one who holds no label or not all of a file's labels, over an
/// index on which that one then sees no passage.
const NothingSeen = struct { shape: Shape, calls: []const Call };
const nothing_seen = [_]NothingSeen{
    .{ .shape = .every, .calls = &.{ .question, .find, .question, .both, .question_two } },
    .{ .shape = .sets, .calls = &.{ .question, .find, .question_two, .question_keys } },
    .{ .shape = .every_needs_two, .calls = &.{ .question_keys, .find_keys, .question, .find } },
};

test "S6-T79: one who sees no passage builds no table and answers as before" {
    for (nothing_seen) |case| {
        var f: Fixture = undefined;
        try f.init(case.shape);
        defer f.deinit();
        const a = f.arena.allocator();
        const handle = try f.open();
        defer abi.ss_close(handle);
        const walking = try f.open();
        defer abi.ss_close(walking);
        keepEveryWalk(walking);
        for (case.calls) |call| {
            try std.testing.expectEqualStrings(try ask(a, walking, call), try ask(a, handle, call));
            try std.testing.expect(!hasTable(handle));
        }
        // The handle that keeps every walk built it, as before.
        try std.testing.expect(hasTable(walking));
    }
}

test "S6-T79: the table is built where the label sets cannot say a request sees nothing" {
    // A record that requires no label; more sets than are kept; a named root
    // that holds nothing, asked by one who holds the files' label.
    const cases = [_]struct { shape: Shape, call: Call }{
        .{ .shape = .one, .call = .question },
        .{ .shape = .one, .call = .find },
        .{ .shape = .many_all, .call = .question },
        .{ .shape = .many_all, .call = .find },
        .{ .shape = .every, .call = .question_gone },
        // The label held is that of the set met last.
        .{ .shape = .sets, .call = .question_last },
        // S6-T80: of the set met first, so every set is asked, not the last
        // one alone.
        .{ .shape = .sets, .call = .question_first },
        // S6-T85: of the set met second, so one between the first and the
        // last is asked too.
        .{ .shape = .sets, .call = .question_middle },
        // S6-T87: of the set met third. `question_last` holds the fourth, so
        // a set past the third is asked.
        .{ .shape = .sets, .call = .question_third },
    };
    for (cases) |case| {
        var f: Fixture = undefined;
        try f.init(case.shape);
        defer f.deinit();
        const a = f.arena.allocator();
        const handle = try f.open();
        defer abi.ss_close(handle);
        const walking = try f.open();
        defer abi.ss_close(walking);
        keepEveryWalk(walking);
        try std.testing.expectEqualStrings(try ask(a, walking, case.call), try ask(a, handle, case.call));
        try std.testing.expect(hasTable(handle));
    }
}

fn askInto(handle: *abi.Handle, out: *?[*:0]u8, done: *std.atomic.Value(bool)) void {
    out.* = abi.ss_query(handle, "zorv plim " ++ last_word, null, 0, 5, "{\"retrieval_mode\":\"lexical\"}");
    done.store(true, .release);
}

test "S6-T79: a question by one who sees no passage does not wait on a busy handle" {
    var f: Fixture = undefined;
    try f.init(.every);
    defer f.deinit();
    const a = f.arena.allocator();
    const walking = try f.open();
    defer abi.ss_close(walking);
    keepEveryWalk(walking);
    const expected = try ask(a, walking, .question);
    const handle = try f.open();
    defer abi.ss_close(handle);
    // A question by one who sees every record: the label sets and the title
    // field are loaded, no table.
    try expectAnswered(a, handle, .question_keys);
    try std.testing.expect(!hasTable(handle));

    // The lock a first `find` holds while it loads, held by the test.
    const loads = handle.folder.loads;
    loads.mutex.lockUncancelable(loads.io);
    var got: ?[*:0]u8 = null;
    var done: std.atomic.Value(bool) = .init(false);
    const thread = try std.Thread.spawn(.{}, askInto, .{ handle, &got, &done });
    var waits: u32 = 0;
    while (!done.load(.acquire) and waits < 2000) : (waits += 1) try io.sleep(.fromMilliseconds(5), .awake);
    const ended = done.load(.acquire);
    loads.mutex.unlock(loads.io);
    thread.join();
    defer if (got) |json| abi.ss_free(json);
    try std.testing.expect(ended);
    try std.testing.expectEqualStrings(expected, std.mem.span(got.?));
}
