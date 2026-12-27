//! S6-T88: the statistics table whose rows are counted as they are asked.
//! A handle under test is held to one that built the whole table right after
//! its open, over the same index and the same calls.

const std = @import("std");
const abi = @import("interfaces").abi;
const apply = @import("core").apply;
const hybrid = @import("core").hybrid;
const find_module = @import("core").find;
const service = @import("operations").service;
const scope = @import("core").scope;

const io = std.testing.io;

const file_count = 90;
const shared_words = [_][]const u8{ "zorv", "plim", "quass", "brindle", "vemt", "glorb", "tarn", "plumbex" };

const Shape = enum {
    /// Every tenth file requires "keys".
    tenth,
    /// Every file requires "keys".
    every,
    /// Every tenth file requires "keys" and "zed", every other fifth "keys".
    pairs,
    /// Four sets, "a" to "d".
    sets,
    /// Two roots: in "open" one file in ten requires "keys"; in "side" every
    /// file requires a label of its own, more than the statistics of a root
    /// hold, so its documents are counted one by one.
    two_roots,
    /// Two roots, one file in five of each requiring "keys".
    split,

    fn files(shape: Shape) usize {
        return if (shape == .two_roots) 200 else file_count;
    }

    fn twoRoots(shape: Shape) bool {
        return shape == .two_roots or shape == .split;
    }

    fn labels(shape: Shape, a: std.mem.Allocator, i: usize) !?[]const u8 {
        return switch (shape) {
            .tenth => if (i % 10 == 0) "\"keys\"" else null,
            .every => "\"keys\"",
            .pairs => if (i % 10 == 0) "\"keys\",\"zed\"" else if (i % 5 == 0) "\"keys\"" else null,
            .sets => switch (i % 4) {
                0 => "\"a\"",
                1 => "\"b\"",
                2 => "\"d\"",
                else => "\"c\"",
            },
            .two_roots => if (i % 2 == 1) try std.fmt.allocPrint(a, "\"s{d}\"", .{i}) else if (i % 20 == 0) "\"keys\"" else null,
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

        const a = f.arena.allocator();
        var request = std.ArrayList(u8).empty;
        try request.appendSlice(a, "{\"roots\":[{\"root_id\":\"open\",\"kind\":\"host\"}");
        if (shape.twoRoots()) try request.appendSlice(a, ",{\"root_id\":\"side\",\"kind\":\"host\"}");
        try request.appendSlice(a, "],\"changes\":[");
        const encoder = std.base64.standard.Encoder;
        for (0..shape.files()) |i| {
            var words = std.ArrayList([]const u8).empty;
            for (shared_words, 0..) |word, j| {
                if ((i * 7 + j * j) % (j + 2) == 0) try words.append(a, word);
            }
            try words.append(a, try std.fmt.allocPrint(a, "solo{d}mek", .{i}));
            const text = try std.mem.join(a, " ", words.items);
            const encoded = try a.alloc(u8, encoder.calcSize(text.len));
            _ = encoder.encode(encoded, text);
            if (i != 0) try request.append(a, ',');
            const root = if (shape.twoRoots() and i % 2 == 1) "side" else "open";
            try request.print(a, "{{\"op\":\"add\",\"root_id\":\"{s}\",\"path\":\"f{d:0>3}.txt\",\"content_base64\":\"{s}\"", .{ root, i, encoded });
            if (try shape.labels(a, i)) |labels| try request.print(a, ",\"required_labels\":[{s}]", .{labels});
            try request.append(a, '}');
        }
        try request.appendSlice(a, "]}");
        switch (try apply.applyChanges(a, io, f.out, request.items, .{ .filename_index = true })) {
            .ok => {},
            .failed => return error.TestUnexpectedResult,
        }
    }

    fn deinit(f: *Fixture) void {
        f.out.close(io);
        f.tmp.cleanup();
        f.arena.deinit();
    }

    fn open(f: *Fixture) !*abi.Handle {
        return abi.ss_open(f.path) orelse error.OpenFailed;
    }

    /// A handle that holds the whole table from its open.
    fn openWhole(f: *Fixture) !*abi.Handle {
        const handle = try f.open();
        _ = try handle.folder.statistics();
        return handle;
    }
};

const Call = enum { question, misspelled, find_words, find_phrase, find_prefix, both, status, roots, profile, folder_profile };
const Caller = enum { nobody, some, all };

fn labelsOf(caller: Caller) []const u8 {
    return switch (caller) {
        .nobody => "",
        .some => "\"keys\",\"a\"",
        .all => "\"keys\",\"zed\",\"a\",\"b\",\"c\",\"d\"",
    };
}

fn ask(a: std.mem.Allocator, handle: *abi.Handle, call: Call, caller: Caller) ![]const u8 {
    const held = labelsOf(caller);
    const body = struct {
        fn of(alloc: std.mem.Allocator, members: []const u8, labels: []const u8) ![:0]const u8 {
            return std.fmt.allocPrintSentinel(alloc, "{{{s}{s}\"principal_labels\":[{s}]}}", .{ members, if (members.len == 0) "" else ",", labels }, 0);
        }
    };
    const answer: ?[*:0]u8 = switch (call) {
        .question => abi.ss_query(handle, "zorv brindle solo7mek", null, 0, 8, try body.of(a, "\"retrieval_mode\":\"lexical\"", held)),
        .misspelled => abi.ss_query(handle, "zorw plin glorv", null, 0, 8, try body.of(a, "\"retrieval_mode\":\"lexical\"", held)),
        .find_words => abi.ss_find(handle, try body.of(a, "\"query\":\"zorv plim\"", held)),
        .find_phrase => abi.ss_find(handle, try body.of(a, "\"query\":\"zorv plim\",\"mode\":\"phrase\"", held)),
        .find_prefix => abi.ss_find(handle, try body.of(a, "\"query\":\"pl*\",\"mode\":\"prefix\"", held)),
        .both => abi.ss_query(handle, "zorv plim", null, 0, 8, try body.of(a, "\"retrieval_mode\":\"lexical\",\"search_field\":\"both\"", held)),
        .status => abi.ss_status(handle),
        .roots => abi.ss_roots(handle, try body.of(a, "", held)),
        .profile => abi.ss_profile(handle, try body.of(a, "\"root_id\":\"open\",\"path\":\"f002.txt\"", held)),
        .folder_profile => abi.ss_folder_profile(handle, try body.of(a, "", held)),
    };
    const json = answer orelse return a.dupe(u8, std.mem.span(abi.ss_last_error()));
    defer abi.ss_free(json);
    return a.dupe(u8, std.mem.span(json));
}

/// Each order's first call meets a handle with no table.
const orders = [_][]const Call{
    &.{ .question, .find_words, .misspelled, .question, .find_phrase, .find_prefix, .status, .roots, .both },
    &.{ .find_prefix, .question, .find_words, .misspelled },
    &.{ .misspelled, .folder_profile, .question, .find_words, .status },
    &.{ .folder_profile, .question, .misspelled, .find_prefix },
    &.{ .question, .profile, .find_phrase, .misspelled },
    &.{ .profile, .find_words, .question },
};

test "S6-T88: answers are those of a handle that holds the whole table" {
    var answered: usize = 0;
    for (std.enums.values(Shape)) |shape| {
        var f: Fixture = undefined;
        try f.init(shape);
        defer f.deinit();
        const a = f.arena.allocator();
        for (std.enums.values(Caller)) |caller| {
            for (orders, 0..) |order, n| {
                const handle = try f.open();
                defer abi.ss_close(handle);
                const whole = try f.openWhole();
                defer abi.ss_close(whole);
                for (order, 0..) |call, k| {
                    const expected = try ask(a, whole, call, caller);
                    const found = try ask(a, handle, call, caller);
                    if (!std.mem.eql(u8, expected, found)) {
                        std.debug.print("{s}, {s}, order {d}, call {d} ({s}):\n{s}\n{s}\n", .{ @tagName(shape), @tagName(caller), n, k, @tagName(call), expected, found });
                        return error.TestUnexpectedResult;
                    }
                    if (std.mem.indexOf(u8, found, "\"chunk_id\"") != null) answered += 1;
                }
            }
        }
    }
    // The set reaches questions and finds with results.
    try std.testing.expect(answered > 200);
}

/// Every term's frequency asked through `documentFrequency`, last term first,
/// as one who holds no label asks it.
fn countEveryTerm(a: std.mem.Allocator, handle: *abi.Handle, table: *const scope.Statistics, limit: usize) !void {
    const index = handle.engine.lexical_index;
    var view = (try scope.visibleCollection(a, index, handle.engine.documents, table, null, null, &.{})) orelse return error.TestUnexpectedResult;
    defer view.deinit(a);
    const text = try index.allocTermBuffer(a);
    var i = index.termCount();
    var asked: usize = 0;
    while (i > 0 and asked < limit) : (asked += 1) {
        i -= 1;
        const entry = try index.entryAt(i, text);
        _ = try scope.documentFrequency(a, view, index, handle.engine.documents, entry);
    }
}

test "S6-T88: every term's kept count is the whole table's" {
    for (std.enums.values(Shape)) |shape| {
        var f: Fixture = undefined;
        try f.init(shape);
        defer f.deinit();
        const a = f.arena.allocator();
        const handle = try f.open();
        defer abi.ss_close(handle);
        const whole = try f.openWhole();
        defer abi.ss_close(whole);
        const expected = whole.folder.loadedStatistics().?;
        const table = try handle.folder.scoredStatistics();
        try std.testing.expect(!table.isComplete());
        try std.testing.expectEqual(expected.groups.len, table.groups.len);
        // Several groups, or a root counted one by one beside them.
        try std.testing.expect(expected.groups.len > 1 or shape == .every);
        try std.testing.expectEqual(shape == .two_roots, table.exact_documents.len != 0);
        for (expected.groups, table.groups) |one, other| {
            try std.testing.expectEqual(one.documents, other.documents);
            try std.testing.expectEqual(one.total_length, other.total_length);
            try std.testing.expectEqualStrings(one.labels, other.labels);
        }
        try std.testing.expectEqualSlices(u32, expected.document_groups, table.document_groups);
        for (0..table.term_count) |term| try std.testing.expect(!table.counted(term));

        const lists = handle.engine.lexical_index.dictionary.?;
        const resident = lists.residentBytes();
        try countEveryTerm(a, handle, table, table.term_count);
        for (0..table.term_count) |term| {
            try std.testing.expect(table.counted(term));
            for (0..table.groups.len) |group| {
                const at = group * table.term_count + term;
                try std.testing.expectEqual(expected.frequencies[at], table.frequencies[at]);
            }
        }
        // Counting keeps no list on the handle. (A document counted one by one
        // has its terms' lists read as before.)
        if (table.exact_documents.len == 0) try std.testing.expectEqual(resident, lists.residentBytes());

        // The whole table is the same arrays with the rest written: the handle
        // never holds two.
        const other = try f.open();
        defer abi.ss_close(other);
        const partial = try other.folder.scoredStatistics();
        try countEveryTerm(a, other, partial, 5);
        const frequencies = partial.frequencies.ptr;
        const completed = try other.folder.statistics();
        try std.testing.expectEqual(partial, completed);
        try std.testing.expectEqual(frequencies, completed.frequencies.ptr);
        try std.testing.expect(completed.isComplete());
        try std.testing.expectEqualSlices(u32, expected.frequencies, completed.frequencies);
        try std.testing.expectEqual(@as(u32, 1), other.folder.loads.statistics_loads);
    }
}

fn statusOf(a: std.mem.Allocator, handle: *abi.Handle, request: scope.Request) ![]const u8 {
    const scoped = service.ScopedService{ .service = .{ .engine = handle.engine, .folder = handle.folder } };
    const status = try scoped.indexStatus(a, request);
    return std.fmt.allocPrint(a, "documents {d} terms {d} postings {d} files {d}", .{ status.documents, status.terms, status.postings, status.files });
}

fn complete(handle: *abi.Handle) bool {
    return handle.folder.loadedStatistics().?.isComplete();
}

test "S6-T88: a status over a scope whose counts are not kept builds the whole table once" {
    const scoped = [_]struct { shape: Shape, request: scope.Request }{
        .{ .shape = .tenth, .request = .{ .roots = &.{"open"} } },
        .{ .shape = .pairs, .request = .{ .principal_labels = &.{"keys"} } },
        .{ .shape = .split, .request = .{ .roots = &.{"side"} } },
        .{ .shape = .sets, .request = .{ .principal_labels = &.{"a"} } },
    };
    for (scoped) |case| {
        var f: Fixture = undefined;
        try f.init(case.shape);
        defer f.deinit();
        const a = f.arena.allocator();
        const whole = try f.openWhole();
        defer abi.ss_close(whole);
        const handle = try f.open();
        defer abi.ss_close(handle);

        // Before any question there is no kept count and none is started.
        const early = try statusOf(a, handle, case.request);
        try std.testing.expect(handle.folder.loadedStatistics() == null);
        try std.testing.expectEqualStrings(try statusOf(a, whole, case.request), early);

        // By one who sees a part: with no label, or in `sets` with "a".
        _ = try ask(a, handle, .question, if (case.shape == .sets) .some else .nobody);
        try std.testing.expect(!complete(handle));
        // The default scope walks its lists once and leaves the table as it was.
        var bits = service.status_bit_walks;
        try std.testing.expectEqualStrings(try statusOf(a, whole, .{}), try statusOf(a, handle, .{}));
        _ = try statusOf(a, handle, .{});
        try std.testing.expect(!complete(handle));
        // (In `sets` the default scope sees no passage and reads no list.)
        try std.testing.expectEqual(bits + @intFromBool(case.shape != .sets), service.status_bit_walks);

        // Another scope completes it, once, and reads it from then on.
        bits = service.status_bit_walks;
        try std.testing.expectEqualStrings(early, try statusOf(a, handle, case.request));
        try std.testing.expect(complete(handle));
        try std.testing.expectEqualStrings(early, try statusOf(a, handle, case.request));
        try std.testing.expectEqual(bits, service.status_bit_walks);
        try std.testing.expectEqual(@as(u32, 1), handle.folder.loads.statistics_loads);
    }
}

test "S6-T88: where a later walk refuses the question builds the whole table" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    const handle = try f.open();
    defer abi.ss_close(handle);
    handle.engine.lexical_index.dictionary.?.later_walk_refuses = true;
    handle.folder.loads.index.dictionary.?.later_walk_refuses = true;
    _ = try ask(a, handle, .question, .nobody);
    try std.testing.expect(complete(handle));
    try std.testing.expect(handle.folder.loadedStatistics().?.kept == null);
}

/// The lists of `handle`, in memory of the test's own, so that one can be
/// changed under the open handle; `restore` puts the mapped ones back.
const Damage = struct {
    handle: *abi.Handle,
    mapped: []const u8,
    at: usize,
    own: []u8,

    /// Breaks the list of `term`: its last byte says that more follows.
    fn init(a: std.mem.Allocator, handle: *abi.Handle, term: []const u8) !Damage {
        const index = handle.engine.lexical_index;
        const dictionary = index.dictionary.?;
        const text = try index.allocTermBuffer(a);
        var cursor = try index.cursorFrom(0, text);
        const entry = while (try cursor.next()) |entry| {
            if (std.mem.eql(u8, entry.term, term)) break entry;
        } else return error.TestUnexpectedResult;
        const own = try a.dupe(u8, dictionary.coded);
        var damage: Damage = .{ .handle = handle, .mapped = dictionary.coded, .at = entry.postings_start + entry.postings_length - 1, .own = own };
        damage.apply();
        return damage;
    }

    fn apply(damage: *Damage) void {
        damage.own[damage.at] |= 0x80;
        damage.handle.engine.lexical_index.dictionary.?.coded = damage.own;
    }

    fn restore(damage: *Damage) void {
        damage.handle.engine.lexical_index.dictionary.?.coded = damage.mapped;
    }
};

test "S6-T88: a count that fails is the call's refusal, and the next call counts again" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    const whole = try f.openWhole();
    defer abi.ss_close(whole);
    const handle = try f.open();
    defer abi.ss_close(handle);

    // A list the question asks: refused with the words the whole build uses.
    const building = try f.open();
    defer abi.ss_close(building);
    var on_building = try Damage.init(a, building, "brindle");
    try std.testing.expectError(error.InvalidPosting, building.folder.statistics());
    on_building.restore();
    var on_handle = try Damage.init(a, handle, "brindle");
    try std.testing.expectEqualStrings("ss_query: InvalidPosting", try ask(a, handle, .question, .nobody));
    on_handle.restore();
    try std.testing.expectEqualStrings(try ask(a, whole, .question, .nobody), try ask(a, handle, .question, .nobody));
    try std.testing.expect(!complete(handle));

    // Where the count itself meets the list: a question loads a typed term's
    // list for its scores before it counts it, so this is asked of the count.
    const counting = try f.open();
    defer abi.ss_close(counting);
    const table = try counting.folder.scoredStatistics();
    const index = counting.engine.lexical_index;
    var view = (try scope.visibleCollection(a, index, counting.engine.documents, table, null, null, &.{})).?;
    defer view.deinit(a);
    const text = try index.allocTermBuffer(a);
    var cursor = try index.cursorFrom(0, text);
    const entry = while (try cursor.next()) |entry| {
        if (std.mem.eql(u8, entry.term, "brindle")) break entry;
    } else return error.TestUnexpectedResult;
    var on_counting = try Damage.init(a, counting, "brindle");
    try std.testing.expectError(error.InvalidPosting, scope.documentFrequency(a, view, index, counting.engine.documents, entry));
    try std.testing.expect(!table.counted(scope.termIndex(index, entry).?));
    on_counting.restore();
    try std.testing.expect(try scope.documentFrequency(a, view, index, counting.engine.documents, entry) > 0);
    try std.testing.expect(table.counted(scope.termIndex(index, entry).?));

    // A list already counted, changed later: the whole build reads it again
    // and refuses, the rows written stay, and a later call completes.
    const request: scope.Request = .{ .roots = &.{"open"} };
    on_handle.apply();
    try std.testing.expectError(error.InvalidPosting, statusOf(a, handle, request));
    try std.testing.expect(!complete(handle));
    on_handle.restore();
    try std.testing.expectEqualStrings(try statusOf(a, whole, request), try statusOf(a, handle, request));
    try std.testing.expect(complete(handle));
}

test "S6-T88: a find whose count finds no memory refuses and answers nothing else" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    for ([_]find_module.Mode{ .words, .prefix }) |mode| {
        const request: find_module.Request = .{ .query = if (mode == .words) "zorv plim" else "pl*", .mode = mode };
        const whole = try f.openWhole();
        defer abi.ss_close(whole);
        const expected = try findText(a, a, whole, request);
        var index: usize = 0;
        var refusals: usize = 0;
        while (index < 1000) : (index += 1) {
            const handle = try f.open();
            defer abi.ss_close(handle);
            // The title field and the positions are loaded, and the table held,
            // with no term of this find counted.
            _ = try handle.folder.scoredStatistics();
            var request_arena = std.heap.ArenaAllocator.init(std.testing.allocator);
            defer request_arena.deinit();
            // One allocation fails, and only that one: what is asked after it
            // is served, so an error that is dropped shows in the answer.
            var failing: FailsOnce = .{ .child = request_arena.allocator(), .left = index };
            if (findText(a, failing.allocator(), handle, request)) |found| {
                try std.testing.expectEqualStrings(expected, found);
                if (!failing.failed) break;
            } else |err| {
                try std.testing.expectEqual(error.OutOfMemory, err);
                refusals += 1;
                // The handle is as it was: the same find answers.
                try std.testing.expectEqualStrings(expected, try findText(a, request_arena.allocator(), handle, request));
            }
        }
        try std.testing.expect(index < 1000 and refusals > 0);
    }
}

/// Refuses the allocation after `left` others and serves every other one.
const FailsOnce = struct {
    child: std.mem.Allocator,
    left: usize,
    failed: bool = false,

    fn allocator(self: *FailsOnce) std.mem.Allocator {
        return .{ .ptr = self, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }

    fn alloc(context: *anyopaque, len: usize, alignment: std.mem.Alignment, at: usize) ?[*]u8 {
        const self: *FailsOnce = @ptrCast(@alignCast(context));
        if (!self.failed) {
            if (self.left == 0) {
                self.failed = true;
                return null;
            }
            self.left -= 1;
        }
        return self.child.rawAlloc(len, alignment, at);
    }

    fn resize(context: *anyopaque, memory: []u8, alignment: std.mem.Alignment, len: usize, at: usize) bool {
        const self: *FailsOnce = @ptrCast(@alignCast(context));
        return self.child.rawResize(memory, alignment, len, at);
    }

    fn remap(context: *anyopaque, memory: []u8, alignment: std.mem.Alignment, len: usize, at: usize) ?[*]u8 {
        const self: *FailsOnce = @ptrCast(@alignCast(context));
        return self.child.rawRemap(memory, alignment, len, at);
    }

    fn free(context: *anyopaque, memory: []u8, alignment: std.mem.Alignment, at: usize) void {
        const self: *FailsOnce = @ptrCast(@alignCast(context));
        self.child.rawFree(memory, alignment, at);
    }
};

fn findText(keep: std.mem.Allocator, scratch: std.mem.Allocator, handle: *abi.Handle, request: find_module.Request) ![]const u8 {
    const scoped = service.ScopedService{ .service = .{ .engine = handle.engine, .folder = handle.folder } };
    switch (try scoped.find(scratch, request, .{})) {
        .ok => |found| {
            var text = std.ArrayList(u8).empty;
            for (found.hits) |hit| try text.print(keep, "{s} {x} ", .{ hit.chunk_id, @as(u32, @bitCast(hit.score)) });
            return text.items;
        },
        .failed => return error.TestUnexpectedResult,
    }
}

test "S6-T88: a failed allocation leaves the handle as it was" {
    var f: Fixture = undefined;
    try f.init(.pairs);
    defer f.deinit();
    const a = f.arena.allocator();
    const whole = try f.openWhole();
    defer abi.ss_close(whole);
    const expected = whole.folder.loadedStatistics().?;
    const handle = try f.open();
    defer abi.ss_close(handle);
    const loads = handle.folder.loads;
    const own = loads.allocator;
    defer loads.allocator = own;

    // The table with no list read.
    var index: usize = 0;
    while (true) : (index += 1) {
        var failing = std.testing.FailingAllocator.init(own, .{ .fail_index = index });
        loads.allocator = failing.allocator();
        if (handle.folder.scoredStatistics()) |_| break else |err| {
            try std.testing.expectEqual(error.OutOfMemory, err);
            try std.testing.expect(handle.folder.loadedStatistics() == null);
        }
    }
    try std.testing.expect(index > 3);
    loads.allocator = own;

    // A term's row.
    const table = handle.folder.loadedStatistics().?;
    var failing = std.testing.FailingAllocator.init(a, .{ .fail_index = 0 });
    var view = (try scope.visibleCollection(a, handle.engine.lexical_index, handle.engine.documents, table, null, null, &.{})).?;
    defer view.deinit(a);
    const text = try handle.engine.lexical_index.allocTermBuffer(a);
    const entry = try handle.engine.lexical_index.entryAt(0, text);
    try std.testing.expectError(error.OutOfMemory, scope.documentFrequency(failing.allocator(), view, handle.engine.lexical_index, handle.engine.documents, entry));
    try std.testing.expect(!table.counted(0));

    // The rest of the table.
    index = 0;
    while (true) : (index += 1) {
        var none = std.testing.FailingAllocator.init(own, .{ .fail_index = index });
        loads.allocator = none.allocator();
        if (handle.folder.statistics()) |_| break else |err| {
            try std.testing.expectEqual(error.OutOfMemory, err);
            try std.testing.expect(!table.isComplete());
        }
    }
    try std.testing.expect(index > 0);
    try std.testing.expectEqualSlices(u32, expected.frequencies, table.frequencies);
}

fn askMany(handle: *abi.Handle, expected: *const [threaded.len][]const u8, go: *std.atomic.Value(bool), wrong: *std.atomic.Value(u32), slot: usize) void {
    while (!go.load(.acquire)) std.atomic.spinLoopHint();
    for (0..threaded.len) |i| {
        const k = (slot + i) % threaded.len;
        var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena.deinit();
        const got = ask(arena.allocator(), handle, threaded[k], .nobody) catch "";
        if (!std.mem.eql(u8, expected[k], got)) _ = wrong.fetchAdd(1, .monotonic);
    }
}

/// Questions and finds over shared words, and a profile, which counts the
/// rest of the table while they count their terms.
const threaded = [_]Call{ .question, .misspelled, .find_words, .find_prefix, .folder_profile };

test "S6-T88: threads asking a handle's first questions at once answer as one does" {
    var f: Fixture = undefined;
    try f.init(.pairs);
    defer f.deinit();
    const a = f.arena.allocator();
    const whole = try f.openWhole();
    defer abi.ss_close(whole);
    var expected: [threaded.len][]const u8 = undefined;
    for (&expected, threaded) |*answer, call| answer.* = try ask(a, whole, call, .nobody);
    var wrong: std.atomic.Value(u32) = .init(0);
    for (0..40) |_| {
        const handle = try f.open();
        defer abi.ss_close(handle);
        var go: std.atomic.Value(bool) = .init(false);
        var threads: [8]std.Thread = undefined;
        // All but the last start on a question or a find.
        for (&threads, 0..) |*thread, slot| thread.* = try std.Thread.spawn(.{}, askMany, .{ handle, &expected, &go, &wrong, if (slot == 7) 4 else slot % 4 });
        go.store(true, .release);
        for (threads) |thread| thread.join();
    }
    try std.testing.expectEqual(@as(u32, 0), wrong.load(.monotonic));
}

fn askInto(handle: *abi.Handle, out: *?[*:0]u8, done: *std.atomic.Value(bool)) void {
    out.* = abi.ss_query(handle, "plumbex solo4mek", null, 0, 8, "{\"retrieval_mode\":\"lexical\"}");
    done.store(true, .release);
}

test "S6-T88: a question with a new term does not wait on a busy handle" {
    var f: Fixture = undefined;
    try f.init(.tenth);
    defer f.deinit();
    const a = f.arena.allocator();
    const handle = try f.open();
    defer abi.ss_close(handle);
    _ = try ask(a, handle, .question, .nobody);
    const table = handle.folder.loadedStatistics().?;

    // The lock a load holds, the whole table's too, held by the test.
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
    try std.testing.expect(ended and got != null);
    try std.testing.expect(!table.isComplete());
}
