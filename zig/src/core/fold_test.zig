//! S5-T4: K (`fold.zig`, fold-groups-v1's key, kept by fold-groups-v2) against the Python mirror's golden
//! (`fixtures/analyzer-v3-golden.json`, `scripts/gen_analyzer_v3_golden.py`):
//! every listed term's pieces, byte for byte, and the fold table's shape.
const std = @import("std");
const fold = @import("fold.zig");
const tables = @import("unicode_tables.zig");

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

// S6-T55 ruling 3: the key pass's normalisation takes its memory from a 512-byte stack buffer (it serves a term up to about 300 bytes: the buffer
// also holds the allocator's own bookkeeping and the pass's other uses)
// (`std.heap.stackFallback`) at the two sites of `fold.zig` that call `nfc.normalize`; a term whose
// normalised form does not fit falls back to the allocator, and its key is the one the full path gives.

/// A pass-through allocator that counts the allocations asked of it.
const AllocCount = struct {
    parent: std.mem.Allocator,
    allocs: usize = 0,

    fn allocator(self: *AllocCount) std.mem.Allocator {
        return .{ .ptr = self, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }
    fn alloc(ctx: *anyopaque, len: usize, alignment: std.mem.Alignment, ret_addr: usize) ?[*]u8 {
        const self: *AllocCount = @ptrCast(@alignCast(ctx));
        self.allocs += 1;
        return self.parent.rawAlloc(len, alignment, ret_addr);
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
    // (by measurement the buffer serves terms up to about 300 bytes), so the fallback is taken.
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
