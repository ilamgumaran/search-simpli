//! S5-T4: K (`fold.zig`, fold-groups-v1's key, kept by fold-groups-v2) against the Python mirror's golden
//! (`fixtures/analyzer-v3-golden.json`, `scripts/gen_analyzer_v3_golden.py`):
//! every listed term's pieces, byte for byte, and the fold table's shape.
const std = @import("std");
const fold = @import("fold.zig");
const tables = @import("unicode_tables.zig");
const analyzer_v2 = @import("analyzer_v2.zig");
const hybrid = @import("hybrid.zig");
const lexical_build = @import("lexical_build.zig");
const lexical_segment = @import("lexical_segment.zig");
const manifest = @import("manifest.zig");
const postings = @import("postings.zig");
const title_field = @import("title_field.zig");

const golden_path = "../fixtures/analyzer-v3-golden.json";

test {
    _ = fold;
}

fn expectPieces(term: []const u8, want: []const std.json.Value) !void {
    const a = std.testing.allocator;
    const got = try fold.keyTerms(a, term);
    defer fold.freePieces(a, got);
    var ok = got.len == want.len;
    if (ok) for (got, want) |g, w| {
        if (!std.mem.eql(u8, g, w.string)) ok = false;
    };
    if (!ok) {
        std.debug.print("K({s}): got {d} pieces:", .{ term, got.len });
        for (got) |g| std.debug.print(" [{s}]", .{g});
        std.debug.print("; want {d}:", .{want.len});
        for (want) |w| std.debug.print(" [{s}]", .{w.string});
        std.debug.print("\n", .{});
        return error.TestExpectedEqual;
    }
}

test "K equals the Python mirror's golden on every term, byte for byte" {
    const io = std.testing.io;
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const bytes = try std.Io.Dir.cwd().readFileAlloc(io, golden_path, a, .unlimited);
    const golden = try std.json.parseFromSliceLeaky(std.json.Value, a, bytes, .{});
    try std.testing.expectEqualStrings(fold.key_policy_id, golden.object.get("policy").?.string);
    try std.testing.expectEqualStrings(tables.unicode_version, golden.object.get("unicode").?.string);
    const same = golden.object.get("same").?.array.items;
    const changed = golden.object.get("changed").?.array.items;
    const count = golden.object.get("count").?.object;
    try std.testing.expectEqual(count.get("same").?.integer, @as(i64, @intCast(same.len)));
    try std.testing.expectEqual(count.get("changed").?.integer, @as(i64, @intCast(changed.len)));
    try std.testing.expectEqual(count.get("terms").?.integer, @as(i64, @intCast(same.len + changed.len)));
    var failures: usize = 0;
    for (same) |term| {
        const one = [_]std.json.Value{term};
        expectPieces(term.string, &one) catch {
            failures += 1;
        };
    }
    for (changed) |row| {
        const pair = row.array.items;
        expectPieces(pair[0].string, pair[1].array.items) catch {
            failures += 1;
        };
    }
    if (failures != 0) {
        std.debug.print("{d} of {d} terms differ from the golden\n", .{ failures, same.len + changed.len });
        return error.TestExpectedEqual;
    }
    std.debug.print("S5-T4 K golden: {d} terms ({d} same, {d} changed) equal\n", .{ same.len + changed.len, same.len, changed.len });
}

test "the fold table is sorted and every output is valid UTF-8 in the pool" {
    try std.testing.expectEqual(tables.fold_from.len, tables.fold_to.len);
    for (tables.fold_from[1..], tables.fold_from[0 .. tables.fold_from.len - 1]) |next, prev| try std.testing.expect(prev < next);
    try std.testing.expectEqual(@as(usize, tables.fold_pool.len), tables.fold_offsets[tables.fold_offsets.len - 1]);
    for (tables.fold_to) |k| {
        const out = tables.fold_pool[tables.fold_offsets[k]..tables.fold_offsets[k + 1]];
        try std.testing.expect(out.len > 0);
        try std.testing.expect(std.unicode.utf8ValidateSlice(out));
    }
}

// S6-T55 ruling 3: the key pass's normalisation takes its memory from a 512-byte stack buffer (`std.heap.stackFallback`)
// (its reach depends on what the term is made of, as the S6-T55 review measured it: about 365 bytes where accented
// letters lie among ASCII letters, 512 where nothing decomposes, about 84 for a run of accented, Greek or Vietnamese
// letters alone; the buffer holds the output and four bytes for each code point of a region that decomposes) at the two sites of `fold.zig` that call `nfc.normalize`; a term whose
// normalised form does not fit falls back to the allocator, and its key is the one the full path gives.

/// A pass-through allocator that counts the allocations it made (and the frees returned to it).
const AllocCount = struct {
    parent: std.mem.Allocator,
    allocs: usize = 0,
    frees: usize = 0,

    fn allocator(self: *AllocCount) std.mem.Allocator {
        return .{ .ptr = self, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }
    fn alloc(ctx: *anyopaque, len: usize, alignment: std.mem.Alignment, ret_addr: usize) ?[*]u8 {
        const self: *AllocCount = @ptrCast(@alignCast(ctx));
        const got = self.parent.rawAlloc(len, alignment, ret_addr);
        if (got != null) self.allocs += 1; // a refused request is not an allocation made
        return got;
    }
    fn resize(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret_addr: usize) bool {
        const self: *AllocCount = @ptrCast(@alignCast(ctx));
        return self.parent.rawResize(memory, alignment, new_len, ret_addr);
    }
    fn remap(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret_addr: usize) ?[*]u8 {
        const self: *AllocCount = @ptrCast(@alignCast(ctx));
        return self.parent.rawRemap(memory, alignment, new_len, ret_addr);
    }
    fn free(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, ret_addr: usize) void {
        const self: *AllocCount = @ptrCast(@alignCast(ctx));
        self.frees += 1;
        self.parent.rawFree(memory, alignment, ret_addr);
    }
};

test "S6-T55 ruling 3: the key map over accented terms makes fewer than one allocation for every ten terms" {
    const a = std.testing.allocator;
    var arena_state = std.heap.ArenaAllocator.init(a);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    // 3,000 distinct terms, each with an accented letter (so each takes the full path and both sites).
    const stems = [_][]const u8{ "caf\u{e9}", "na\u{ef}ve", "r\u{e9}sum\u{e9}", "\u{fc}ber", "se\u{f1}or", "gar\u{e7}on" };
    const n = 3000;
    const terms = try arena.alloc([]const u8, n);
    for (terms, 0..) |*term, i| {
        term.* = try std.fmt.allocPrint(arena, "{s}{c}{c}{c}", .{ stems[i % stems.len], 'a' + @as(u8, @intCast(i % 26)), 'a' + @as(u8, @intCast(i / 26 % 26)), 'a' + @as(u8, @intCast(i / 676)) });
    }
    var counted = AllocCount{ .parent = a };
    var map = try fold.KeyMap.derive(a, counted.allocator(), terms);
    defer map.deinit(a);
    // Each term's key differs from the term (the accent is dropped), so the map holds every term.
    try std.testing.expectEqual(@as(usize, n), map.len());
    // Before: three allocations for each term. Now: the buffers' growth only.
    try std.testing.expect(counted.allocs < n / 10);
}

test "S6-T55 ruling 3: a term too long for the stack buffer gets the key the full path gives it" {
    const a = std.testing.allocator;
    // 300 letters of two bytes: 600 bytes after F and after A's NFC, well over the buffer at both sites
    // (the reach is 84 to 512 bytes by the term's make-up, see the comment above), so the fallback is taken.
    const e_acute = "\u{e9}" ** 300;
    const e_upper = "\u{c9}" ** 300;
    const ya = "\u{44f}" ** 300;
    const cases = [_]struct { term: []const u8, want: []const u8 }{
        // the accent is dropped after a Latin letter, the fold lowercases
        .{ .term = e_acute, .want = "e" ** 300 },
        .{ .term = e_upper, .want = "e" ** 300 },
        // a Cyrillic letter keeps its form: the key is the folded term itself
        .{ .term = ya, .want = ya },
    };
    for (cases) |case| {
        const got = try fold.key(a, case.term);
        defer a.free(got);
        try std.testing.expectEqualStrings(case.want, got);
        // The fallback was taken: the long term made more allocations than the same term cut to 20 letters
        // (40 bytes, served by the stack buffer at both sites). Cut the terms and the two counts are equal.
        var long_count = AllocCount{ .parent = a };
        const long_key = try fold.key(long_count.allocator(), case.term);
        a.free(long_key);
        var short_count = AllocCount{ .parent = a };
        const short_key = try fold.key(short_count.allocator(), case.term[0..40]);
        a.free(short_key);
        try std.testing.expect(long_count.allocs > short_count.allocs);
    }
}

// S6-T56 ruling 1 (S6-T55 ruling 16: the review's R3 and R5). Tests only.

/// The allocations a second keying of `term` makes through a keyer and an output list that the first keying warmed:
/// where the stack buffer serves both sites every list is already large enough and the count is 0; each block the
/// fallback hands to the allocator is one more.
fn warmedKeyingAllocs(term: []const u8) !usize {
    var counted = AllocCount{ .parent = std.testing.allocator };
    const a = counted.allocator();
    var keyer = fold.Keyer.init(a);
    defer keyer.deinit();
    var out = std.ArrayList(u8).empty;
    defer out.deinit(a);
    try keyer.appendKey(term, &out);
    const first = try std.testing.allocator.dupe(u8, out.items);
    defer std.testing.allocator.free(first);
    out.clearRetainingCapacity();
    counted.allocs = 0;
    try keyer.appendKey(term, &out);
    try std.testing.expectEqualStrings(first, out.items);
    return counted.allocs;
}

test "S6-T56 ruling 1: a warmed keying makes no allocation where the buffer serves it, and one where the fallback is taken" {
    const long_e = "\u{e9}" ** 300; // 600 bytes, one region that decomposes
    const long_ya = "\u{44f}" ** 300; // 600 bytes, nothing decomposes
    const long_mixed = "caf\u{e9}" ** 100; // 500 bytes, accented letters among ASCII letters
    const short_e = "\u{e9}" ** 20; // 40 bytes
    const short_ya = "\u{44f}" ** 20;
    const short_mixed = "caf\u{e9}" ** 8; // 40 bytes
    try std.testing.expectEqual(@as(usize, 0), try warmedKeyingAllocs(short_e));
    try std.testing.expectEqual(@as(usize, 0), try warmedKeyingAllocs(short_ya));
    try std.testing.expectEqual(@as(usize, 0), try warmedKeyingAllocs(short_mixed));
    try std.testing.expect(try warmedKeyingAllocs(long_e) >= 1);
    try std.testing.expect(try warmedKeyingAllocs(long_ya) >= 1);
    try std.testing.expect(try warmedKeyingAllocs(long_mixed) >= 1);
}

test "S6-T56 ruling 1: the buffer's reach for each make-up of term, as the S6-T55 review measured it" {
    // Served by the buffer: no allocation in a warmed keying. Not served: at least one. The sizes sit well on each side
    // of the review's thresholds (about 365 bytes among ASCII letters, 512 where nothing decomposes, about 84 alone),
    // so a buffer of 8 KiB, or one a quarter of the size, fails here.
    try std.testing.expectEqual(@as(usize, 0), try warmedKeyingAllocs("\u{e9}" ** 30)); // 60 bytes
    try std.testing.expect(try warmedKeyingAllocs("\u{e9}" ** 60) >= 1); // 120 bytes
    try std.testing.expectEqual(@as(usize, 0), try warmedKeyingAllocs("\u{3ac}" ** 30));
    try std.testing.expect(try warmedKeyingAllocs("\u{3ac}" ** 60) >= 1);
    try std.testing.expectEqual(@as(usize, 0), try warmedKeyingAllocs("caf\u{e9}" ** 50)); // 250 bytes
    try std.testing.expect(try warmedKeyingAllocs("caf\u{e9}" ** 100) >= 1); // 500 bytes
    try std.testing.expectEqual(@as(usize, 0), try warmedKeyingAllocs("\u{44f}" ** 200)); // 400 bytes
    try std.testing.expect(try warmedKeyingAllocs("\u{44f}" ** 300) >= 1); // 600 bytes
}

test "S6-T56 ruling 1: an allocation that fails anywhere in the key pass gives back every block it took (a block from the fallback is freed on every return)" {
    // fail_index 0, 1, 2, ... fails the nth allocation of one keying; every error return must give back each block
    // already taken (the testing allocator reports a leak at the end of the test). The long terms take blocks from
    // the fallback; a free made on the success returns only would leak on the returns that follow them.
    const terms = [_][]const u8{
        "\u{e9}" ** 300,
        "\u{44f}" ** 300,
        "caf\u{e9}" ** 100,
        "caf\u{e9} " ** 60, // several pieces, each past the buffer
    };
    for (terms) |term| {
        var n: usize = 0;
        while (true) : (n += 1) {
            var failing = std.testing.FailingAllocator.init(std.testing.allocator, .{ .fail_index = n });
            var counted = AllocCount{ .parent = failing.allocator() };
            if (fold.key(counted.allocator(), term)) |k| {
                counted.allocator().free(k);
                try std.testing.expectEqual(counted.allocs, counted.frees);
                break;
            } else |err| {
                try std.testing.expectEqual(error.OutOfMemory, err);
                // every block taken before the failure was given back
                try std.testing.expectEqual(counted.allocs, counted.frees);
            }
            try std.testing.expect(n < 200);
        }
        try std.testing.expect(n >= 3);
    }
}

fn keyLoop(terms: []const []const u8, want: []const []const u8, rounds: usize, bad: *std.atomic.Value(usize)) void {
    var round: usize = 0;
    while (round < rounds) : (round += 1) {
        for (terms, want) |term, w| {
            const got = fold.key(std.heap.page_allocator, term) catch {
                _ = bad.fetchAdd(1, .monotonic);
                continue;
            };
            defer std.heap.page_allocator.free(got);
            if (!std.mem.eql(u8, got, w)) _ = bad.fetchAdd(1, .monotonic);
        }
    }
}

test "S6-T56 ruling 1: keys made on several threads at once are the keys made on one (no buffer is shared)" {
    const a = std.testing.allocator;
    var arena_state = std.heap.ArenaAllocator.init(a);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    // 64 terms of 20 to 160 bytes (inside the buffer), each different, accented letters among and between ASCII ones.
    const n = 64;
    const terms = try arena.alloc([]const u8, n);
    const want = try arena.alloc([]const u8, n);
    for (terms, want, 0..) |*term, *w, i| {
        var buf = std.ArrayList(u8).empty;
        const reps = 3 + i % 12;
        var r: usize = 0;
        while (r < reps) : (r += 1) {
            try buf.appendSlice(arena, if (i % 2 == 0) "caf\u{e9}" else "\u{c9}t\u{e9}");
            try buf.append(arena, 'a' + @as(u8, @intCast((i * 7 + r) % 26)));
        }
        term.* = buf.items;
        w.* = try fold.key(arena, term.*);
    }
    var bad = std.atomic.Value(usize).init(0);
    var threads: [4]std.Thread = undefined;
    for (&threads) |*t| t.* = try std.Thread.spawn(.{}, keyLoop, .{ terms, want, @as(usize, 3000), &bad });
    for (threads) |t| t.join();
    try std.testing.expectEqual(@as(usize, 0), bad.load(.monotonic));
}

// ------------------------------------- S6-T89: the title terms of the map --

const map_roots = [_]manifest.RootEntry{.{ .root_id = "r-home", .label = "home", .kind = "local", .retain_source = true }};

/// The body index of `documents`, its terms in byte order, and their title field.
fn corpusOf(a: std.mem.Allocator, documents: []const hybrid.Document) !struct { index: postings.Index, field: title_field.Field } {
    const tokens = try a.alloc([][]const u8, documents.len);
    for (documents, tokens) |doc, *out| out.* = try analyzer_v2.tokenize(a, doc.text);
    const index = try lexical_segment.sortedForV3(a, try lexical_build.build(a, documents, tokens));
    return .{ .index = index, .field = (try title_field.derive(a, a, documents, &map_roots)).field };
}

test "S6-T89: the key map is the one made by looking every title term up first" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const documents = [_]hybrid.Document{
        .{ .id = "a", .text = "sale of boxes", .path = "r-home/home/sale.md", .start_line = 1, .end_line = 1 },
        .{ .id = "b", .text = "one more", .path = "r-home/home/boxes.md", .start_line = 1, .end_line = 1 },
        .{ .id = "c", .text = "lunch at noon", .path = "r-home/visit/lunches.md", .start_line = 1, .end_line = 1 },
    };
    const corpus = try corpusOf(a, &documents);
    const bytes = try lexical_segment.encodeV3Alloc(a, corpus.index);
    const lengths = try a.alloc(u32, documents.len);
    const encoded = try lexical_segment.decodeWith(bytes, &.{}, &.{}, lengths, .{ .encoded = .{ .io = std.testing.io, .allocator = std.testing.allocator } });
    defer encoded.dictionary.?.destroy();
    const field = &corpus.field;

    // The four kinds of title term: its key equal or different, held by the body or not.
    for ([_][]const u8{ "sale", "boxes", "visit", "lunches" }) |term| try std.testing.expect(field.lookup(term) != null);
    for ([_][]const u8{ "sale", "boxes" }) |term| try std.testing.expect(postings.lookupExact(corpus.index, term) != null);
    for ([_][]const u8{ "visit", "lunches" }) |term| try std.testing.expect(postings.lookupExact(corpus.index, term) == null);

    var list = std.ArrayList([]const u8).empty;
    for (corpus.index.terms) |entry| try list.append(a, entry.term);
    for (field.terms) |term| {
        const text = field.termBytes(term);
        if (postings.lookupExact(corpus.index, text) == null) try list.append(a, text);
    }
    const want = try fold.KeyMap.derive(a, a, list.items);
    for ([_]postings.Index{ corpus.index, encoded }) |index| {
        const map = try fold.KeyMap.deriveIndexed(a, a, index, field);
        try std.testing.expectEqual(want.len(), map.len());
        var boxes: usize = 0;
        var lunches: usize = 0;
        for (0..map.len()) |i| {
            const n = map.term_of[i];
            const text = if (n < map.body_terms) corpus.index.terms[n].term else field.termBytes(field.terms[n - map.body_terms]);
            try std.testing.expectEqualStrings(want.keyOf(i), map.keyOf(i));
            try std.testing.expectEqualStrings(list.items[want.term_of[i]], text);
            if (std.mem.eql(u8, text, "boxes")) {
                boxes += 1;
                try std.testing.expect(n < map.body_terms);
            }
            if (std.mem.eql(u8, text, "lunches")) {
                lunches += 1;
                try std.testing.expect(n >= map.body_terms);
            }
            try std.testing.expect(!std.mem.eql(u8, text, "sale") and !std.mem.eql(u8, text, "visit"));
        }
        try std.testing.expectEqual(@as(usize, 1), boxes);
        try std.testing.expectEqual(@as(usize, 1), lunches);
    }
}

test "S6-T89: a dictionary changed under an open handle that a title term's lookup refuses still refuses the key map" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    // Body terms `aaa` and `b000` onwards, enough for three blocks of the table.
    const block = postings.dictionary_block_terms;
    const count = 2 * block + 8;
    var text = std.ArrayList(u8).empty;
    try text.appendSlice(a, "aaa aaa");
    for (0..count - 2) |i| try text.print(a, " b{d:0>3}", .{i});
    // A long term that sorts to the head of the second block, so its entry has bytes to give up.
    try text.print(a, " b{d:0>3}qqqq", .{block - 2});
    // Not a body term, and between two of the second block's.
    var probe_buffer: [4]u8 = undefined;
    const probe = try std.fmt.bufPrint(&probe_buffer, "b{d:0>2}x", .{(block + 6) / 10});
    // Title terms equal to their keys that the body does not hold: one falls in the second block, one in the last.
    const documents = [_]hybrid.Document{
        .{ .id = "a", .text = text.items, .path = try std.fmt.allocPrint(a, "{s}.md", .{probe}), .start_line = 1, .end_line = 1 },
        .{ .id = "b", .text = "aaa", .path = "zzzz.md", .start_line = 1, .end_line = 1 },
    };
    const corpus = try corpusOf(a, &documents);
    try std.testing.expectEqual(@as(usize, count), corpus.index.terms.len);
    for ([_][]const u8{ probe, "zzzz" }) |term| try std.testing.expect(corpus.field.lookup(term) != null);
    try std.testing.expect(std.mem.endsWith(u8, corpus.index.terms[block].term, "qqqq"));
    try std.testing.expect(std.mem.order(u8, corpus.index.terms[block].term, probe) == .lt);
    try std.testing.expect(std.mem.order(u8, probe, corpus.index.terms[2 * block - 1].term) == .lt);

    const Change = enum { list_offsets, entry_offsets };
    for ([_]Change{ .list_offsets, .entry_offsets }) |change| {
        const bytes = try lexical_segment.encodeV3Alloc(a, corpus.index);
        const lengths = try a.alloc(u32, documents.len);
        const index = try lexical_segment.decodeWith(bytes, &.{}, &.{}, lengths, .{ .encoded = .{ .io = std.testing.io, .allocator = std.testing.allocator } });
        const dictionary = index.dictionary.?;
        defer dictionary.destroy();
        const start = @intFromPtr(dictionary.entries.ptr) - @intFromPtr(bytes.ptr);
        const entries = bytes[start..][0..dictionary.entries.len];
        const buffer = try index.allocTermBuffer(a);
        var ends: [count]usize = undefined;
        var last_list: usize = 0;
        var walk = try index.cursorFrom(0, buffer);
        for (&ends) |*end| {
            last_list = (try walk.next()).?.postings_start;
            end.* = walk.encoded.at;
        }
        const refusal = switch (change) {
            // The first list one byte shorter, and the last one as long as the walk then still accepts.
            .list_offsets => blk: {
                entries[ends[0] - 1] -= 1;
                const longest = dictionary.coded.len - (last_list - 1);
                try std.testing.expect(longest < 128);
                entries[ends[count - 1] - 1] = @intCast(longest);
                break :blk error.InvalidPostingRange;
            },
            // The last entry of the first block takes one byte more (a two-byte count), and the first of the second one less.
            .entry_offsets => blk: {
                const at = ends[block - 1] - 2;
                @memcpy(entries[at..][0..10], &[_]u8{ 0x81, 0x00, 1, 0, 3, 'x', 'y', 'z', 1, 1 });
                // That entry's text in the table is its own, so the walk reads it as before.
                try std.testing.expectEqual(ends[block], at + 10);
                break :blk error.InvalidTerm;
            },
        };
        // The walk passes and the lookup refuses.
        var again = try index.cursorFrom(0, buffer);
        var terms: usize = 0;
        while (try again.next()) |_| terms += 1;
        try std.testing.expectEqual(@as(usize, count), terms);
        try std.testing.expectError(refusal, index.lookup(if (change == .list_offsets) "zzzz" else probe, buffer));
        try std.testing.expectError(refusal, fold.KeyMap.deriveIndexed(a, a, index, &corpus.field));
    }
}

/// The map of `index` and `field` held against the one made the old way: the
/// body's terms as a walk reads them, then each title term whose lookup in the
/// body dictionary finds nothing.
fn expectAsLookedUpFirst(a: std.mem.Allocator, index: postings.Index, field: *const title_field.Field) !void {
    const buffer = try index.allocTermBuffer(a);
    var list = std.ArrayList([]const u8).empty;
    var walk = try index.cursorFrom(0, buffer);
    while (try walk.next()) |entry| try list.append(a, try a.dupe(u8, entry.term));
    const body = list.items.len;
    var titles = std.ArrayList([]const u8).empty;
    for (field.terms) |term| {
        const text = field.termBytes(term);
        if ((try index.lookup(text, buffer)) == null) try list.append(a, text);
        try titles.append(a, text);
    }
    const want = try fold.KeyMap.derive(a, a, list.items);
    const map = try fold.KeyMap.deriveIndexed(a, a, index, field);
    try std.testing.expectEqual(body, @as(usize, map.body_terms));
    try std.testing.expectEqual(want.len(), map.len());
    for (0..map.len()) |i| {
        const n = map.term_of[i];
        try std.testing.expectEqualStrings(want.keyOf(i), map.keyOf(i));
        try std.testing.expectEqualStrings(list.items[want.term_of[i]], if (n < body) list.items[n] else titles.items[n - body]);
    }
}

test "S6-T89: a title term outside ASCII that the texts hold stands once in the key map" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const words = [_][]const u8{ "r\u{e9}sum\u{e9}s", "\u{bae}\u{bb0}\u{b99}\u{bcd}\u{b95}\u{bb3}\u{bcd}" };
    const documents = [_]hybrid.Document{
        .{ .id = "a", .text = "old " ++ words[0], .path = "r-home/home/" ++ words[0] ++ ".md", .start_line = 1, .end_line = 1 },
        .{ .id = "b", .text = "tall " ++ words[1], .path = "r-home/home/" ++ words[1] ++ ".md", .start_line = 1, .end_line = 1 },
    };
    const corpus = try corpusOf(a, &documents);
    for (words) |word| {
        // In a file name and in a text, and not its own key.
        try std.testing.expect(corpus.field.lookup(word) != null);
        try std.testing.expect(postings.lookupExact(corpus.index, word) != null);
        try std.testing.expect(!std.mem.eql(u8, word, try fold.key(a, word)));
    }
    const bytes = try lexical_segment.encodeV3Alloc(a, corpus.index);
    const lengths = try a.alloc(u32, documents.len);
    const encoded = try lexical_segment.decodeWith(bytes, &.{}, &.{}, lengths, .{ .encoded = .{ .io = std.testing.io, .allocator = std.testing.allocator } });
    defer encoded.dictionary.?.destroy();
    for ([_]postings.Index{ corpus.index, encoded }) |index| try expectAsLookedUpFirst(a, index, &corpus.field);
}

test "S6-T89: the guard looks at the last block's start, and keeps what its lookups find" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    // `aaa`, `apples`, `b000` onwards: two full blocks of the table and a short last one.
    const block = postings.dictionary_block_terms;
    const count = 2 * block + 8;
    const second = block + 10; // the ordinal of a term of the second block
    var text = std.ArrayList(u8).empty;
    try text.appendSlice(a, "aaa aaa apples");
    for (0..count - 2) |i| try text.print(a, " b{d:0>3}", .{i});
    // Twice in its text, so its list has a byte to give up.
    try text.print(a, " b{d:0>3}", .{second - 2});
    // `apples` is held by the texts and is not its own key; `zzzz` is not held and is.
    const documents = [_]hybrid.Document{
        .{ .id = "a", .text = text.items, .path = "apples.md", .start_line = 1, .end_line = 1 },
        .{ .id = "b", .text = "aaa", .path = "zzzz.md", .start_line = 1, .end_line = 1 },
    };
    const corpus = try corpusOf(a, &documents);
    try std.testing.expectEqual(@as(usize, count), corpus.index.terms.len);
    for ([_][]const u8{ "apples", "zzzz" }) |term| try std.testing.expect(corpus.field.lookup(term) != null);

    const Change = enum { last_block, nothing_refuses };
    for ([_]Change{ .last_block, .nothing_refuses }) |change| {
        const bytes = try lexical_segment.encodeV3Alloc(a, corpus.index);
        const lengths = try a.alloc(u32, documents.len);
        const index = try lexical_segment.decodeWith(bytes, &.{}, &.{}, lengths, .{ .encoded = .{ .io = std.testing.io, .allocator = std.testing.allocator } });
        const dictionary = index.dictionary.?;
        defer dictionary.destroy();
        try std.testing.expectEqual(@as(usize, 3), dictionary.blocks.len);
        const start = @intFromPtr(dictionary.entries.ptr) - @intFromPtr(bytes.ptr);
        const entries = bytes[start..][0..dictionary.entries.len];
        const buffer = try index.allocTermBuffer(a);
        var ends: [count]usize = undefined;
        var lists: [count]usize = undefined;
        var walk = try index.cursorFrom(0, buffer);
        for (&ends, &lists) |*end, *list| {
            list.* = (try walk.next()).?.postings_start;
            end.* = walk.encoded.at;
        }
        switch (change) {
            // A list of the second block one byte shorter, and one of the last block longer:
            // only the last block's start differs from the table, and its lookup refuses.
            .last_block => {
                entries[ends[second] - 1] -= 1;
                const longest = dictionary.coded.len - (lists[count - 1] - 1);
                try std.testing.expect(longest < 128);
                entries[ends[count - 1] - 1] = @intCast(longest);
            },
            // The first list one byte shorter: the later blocks' starts differ and no lookup refuses.
            .nothing_refuses => entries[ends[0] - 1] -= 1,
        }
        var again = try index.cursorFrom(0, buffer);
        var ordinal: usize = 0;
        var differing: usize = 0;
        while (true) : (ordinal += 1) {
            if (ordinal % block == 0 and ordinal < count) {
                if (again.encoded.coded_at != dictionary.blocks[ordinal / block].coded_at) differing += 1;
            }
            if (try again.next() == null) break;
        }
        try std.testing.expectEqual(@as(usize, count), ordinal);
        switch (change) {
            .last_block => {
                try std.testing.expectEqual(@as(usize, 1), differing);
                try std.testing.expectError(error.InvalidPostingRange, index.lookup("zzzz", buffer));
                try std.testing.expectError(error.InvalidPostingRange, fold.KeyMap.deriveIndexed(a, a, index, &corpus.field));
            },
            .nothing_refuses => {
                try std.testing.expectEqual(@as(usize, 2), differing);
                try expectAsLookedUpFirst(a, index, &corpus.field);
            },
        }
    }
}
