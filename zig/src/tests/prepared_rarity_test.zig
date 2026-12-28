//! S6-T90: the BM25 rarity of a word is prepared once a question, from the
//! collection the caller may see. A caller who lacks a label must get what an
//! index of the visible chunks alone gives, and the next question on the same
//! handle, with the label, what an index without labels gives.
const std = @import("std");
const abi = @import("interfaces").abi;

const Chunk = struct { id: []const u8, text: []const u8, hidden: bool = false };

const chunks = [_]Chunk{
    .{ .id = "a", .text = "tide table for the harbour" },
    .{ .id = "b", .text = "the harbour wall and the lantern" },
    .{ .id = "c", .text = "tide tide tide at noon" },
    .{ .id = "d", .text = "bread and salt" },
    .{ .id = "e", .text = "a lantern in the window" },
    .{ .id = "f", .text = "harbour harbour harbour lantern tide ledger of the keeper", .hidden = true },
    .{ .id = "g", .text = "harbour ledger", .hidden = true },
    .{ .id = "h", .text = "the harbour ledger again and the harbour once more", .hidden = true },
    .{ .id = "i", .text = "tide ledger", .hidden = true },
};

const Which = enum {
    /// Every chunk; the hidden ones need the label `keys`.
    labelled,
    /// Every chunk, none labelled.
    open,
    /// The chunks that are not hidden, alone.
    visible,
};

const Fixture = struct {
    tmp: std.testing.TmpDir,
    path_z: [:0]u8,
    handle: *abi.Handle,

    fn open(which: Which) !Fixture {
        const allocator = std.testing.allocator;
        var json = std.ArrayList(u8).empty;
        defer json.deinit(allocator);
        try json.appendSlice(allocator, "{\"format_version\":1,\"generation\":1,\"analyzer_id\":\"analyzer-v2\",\"embedding_model_id\":\"none\",\"documents\":[");
        var first = true;
        for (chunks) |chunk| {
            if (which == .visible and chunk.hidden) continue;
            const labels = if (which == .labelled and chunk.hidden) "\"keys\"" else "";
            const one = try std.fmt.allocPrint(allocator, "{s}{{\"id\":\"{s}\",\"path\":\"{s}.md\",\"start_line\":1,\"end_line\":1,\"text\":\"{s}\",\"vector\":[],\"required_labels\":[{s}]}}", .{ if (first) "" else ",", chunk.id, chunk.id, chunk.text, labels });
            defer allocator.free(one);
            try json.appendSlice(allocator, one);
            first = false;
        }
        try json.appendSlice(allocator, "]}");
        try json.append(allocator, 0);

        var tmp = std.testing.tmpDir(.{ .iterate = true });
        errdefer tmp.cleanup();
        const path_z = try std.fmt.allocPrintSentinel(allocator, ".zig-cache/tmp/{s}", .{tmp.sub_path}, 0);
        errdefer allocator.free(path_z);
        try std.testing.expectEqual(@as(i64, 1), abi.ss_import_json(path_z, json.items.ptr, json.items.len - 1));
        const handle = abi.ss_open(path_z) orelse return error.OpenFailed;
        return .{ .tmp = tmp, .path_z = path_z, .handle = handle };
    }

    fn close(fixture: *Fixture) void {
        abi.ss_close(fixture.handle);
        std.testing.allocator.free(fixture.path_z);
        fixture.tmp.cleanup();
    }
};

/// The answer's array `key` (a query's results, a find's hits) as text: ids
/// and scores.
fn results(report: ?[*:0]u8, key: []const u8) ![]u8 {
    const out = std.mem.span(report orelse return error.CallFailed);
    defer abi.ss_free(out.ptr);
    const parsed = try std.json.parseFromSlice(std.json.Value, std.testing.allocator, out, .{});
    defer parsed.deinit();
    const list = parsed.value.object.get(key).?;
    try std.testing.expect(list.array.items.len > 0);
    return std.json.Stringify.valueAlloc(std.testing.allocator, list, .{});
}

fn query(fixture: Fixture, words: [:0]const u8, keyed: bool) ![]u8 {
    const options = if (keyed) "{\"retrieval_mode\":\"lexical\",\"principal_labels\":[\"keys\"]}" else "{\"retrieval_mode\":\"lexical\"}";
    return results(abi.ss_query(fixture.handle, words.ptr, null, 0, 9, options), "results");
}

fn find(fixture: Fixture, words: []const u8, keyed: bool) ![]u8 {
    const request = try std.fmt.allocPrintSentinel(std.testing.allocator, "{{\"query\":\"{s}\",\"mode\":\"words\"{s}}}", .{ words, if (keyed) ",\"principal_labels\":[\"keys\"]" else "" }, 0);
    defer std.testing.allocator.free(request);
    return results(abi.ss_find(fixture.handle, request.ptr), "hits");
}

/// `ask` on the labelled index without the label, with it, and without it
/// again, each beside the index that holds just what that caller may see.
fn alternate(comptime ask: anytype, words: []const [:0]const u8) !void {
    var labelled = try Fixture.open(.labelled);
    defer labelled.close();
    var open_index = try Fixture.open(.open);
    defer open_index.close();
    var visible = try Fixture.open(.visible);
    defer visible.close();
    for (words) |text| {
        for ([_]bool{ false, true, false }) |keyed| {
            const got = try ask(labelled, text, keyed);
            defer std.testing.allocator.free(got);
            const want = try ask(if (keyed) open_index else visible, text, false);
            defer std.testing.allocator.free(want);
            try std.testing.expectEqualStrings(want, got);
        }
    }
}

test "S6-T90: a question's rarity is the visible collection's, and the next caller's its own" {
    try alternate(query, &.{ "tide harbour", "harbour", "the lantern tide" });
}

test "S6-T90: a grouped question's rarity is the visible collection's" {
    // `harbuor` is in no chunk, so it is searched as its nearest spelling.
    try alternate(query, &.{ "harbuor", "harbuor tide" });
}

test "S6-T90: find's rarity is the visible collection's" {
    try alternate(find, &.{ "tide harbour", "harbour" });
}
