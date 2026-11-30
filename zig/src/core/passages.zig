//! S6-T27 (CAP-26): more than one passage per file (`per_file`) and exact
//! copies collapse (`collapse`). The two request fields, the whitespace rule
//! two passages are compared by, and the `also_in` list of a kept result.
//! docs/tasks/S6-T27-note.md, sections 3 and 6.
//!
//! The whitespace rule: a passage's text as bytes; the six ASCII whitespace
//! bytes (tab, line feed, vertical tab, form feed, carriage return, space) are
//! whitespace; every run of them becomes one space; a leading and a trailing
//! run are removed. Nothing else changes (no case fold, no Unicode space, no
//! NFC). Two passages are copies when the results are equal byte for byte.
//! The comparison streams both texts and allocates nothing.

const std = @import("std");
const hybrid = @import("hybrid.zig");
const manifest = @import("manifest.zig");
const scope = @import("scope.zig");

/// `collapse`: `none` (the default) keeps every result; `exact` keeps the
/// best-ranked of results whose passages are copies.
pub const Collapse = enum { none, exact };

/// `per_file`'s bounds and default (ruling 2).
pub const min_per_file: u8 = 1;
pub const max_per_file: u8 = 5;
pub const default_per_file: u8 = 1;
/// An extra chunk of a file must score at least this share of the body score
/// of the file's best chunk (ruling 2).
pub const extra_floor: f32 = 0.5;
/// `also_in` lists at most this many copies; `also_in_more` counts the rest.
pub const max_also_in: usize = 20;

/// One copy of a kept result's passage: a chunk in the request's scope.
pub const Copy = struct {
    document_index: u32,
    root_id: []const u8,
};

/// A kept result's copies: at most `max_also_in`, in `copyBefore` order, and
/// how many more there were.
pub const Copies = struct {
    list: []const Copy = &.{},
    more: usize = 0,
};

pub fn isSpace(byte: u8) bool {
    return switch (byte) {
        '\t', '\n', 0x0B, 0x0C, '\r', ' ' => true,
        else => false,
    };
}

/// A text as the whitespace rule sees it, one byte at a time.
const Normalised = struct {
    text: []const u8,
    at: usize = 0,

    fn init(text: []const u8) Normalised {
        var stream = Normalised{ .text = text };
        while (stream.at < text.len and isSpace(text[stream.at])) stream.at += 1;
        return stream;
    }

    fn next(stream: *Normalised) ?u8 {
        if (stream.at >= stream.text.len) return null;
        const byte = stream.text[stream.at];
        if (!isSpace(byte)) {
            stream.at += 1;
            return byte;
        }
        while (stream.at < stream.text.len and isSpace(stream.text[stream.at])) stream.at += 1;
        // A trailing run is removed.
        if (stream.at >= stream.text.len) return null;
        return ' ';
    }
};

/// Whether `a` and `b` are copies under the whitespace rule. Allocates
/// nothing; stops at the first byte that differs.
pub fn equalNormalised(a: []const u8, b: []const u8) bool {
    var x = Normalised.init(a);
    var y = Normalised.init(b);
    while (true) {
        const p = x.next();
        const q = y.next();
        if (p == null or q == null) return p == null and q == null;
        if (p.? != q.?) return false;
    }
}

/// `text` under the whitespace rule, into `allocator` (tests and tools).
pub fn normalise(allocator: std.mem.Allocator, text: []const u8) ![]u8 {
    var out = std.ArrayList(u8).empty;
    var stream = Normalised.init(text);
    while (stream.next()) |byte| try out.append(allocator, byte);
    return out.toOwnedSlice(allocator);
}

/// Whether a request sets either field away from its default.
pub fn active(options: hybrid.SearchOptions) bool {
    return options.per_file != default_per_file or options.collapse != .none;
}

/// The root id a record path belongs to, as every interface writes `root_id`
/// (`scope.rootOfPath`, else the legacy root).
pub fn rootIdOf(roots: []const manifest.RootEntry, path: []const u8) []const u8 {
    return if (scope.rootOfPath(roots, path)) |i| roots[i].root_id else scope.legacy_root_id;
}

const CopyOrder = struct { documents: []const hybrid.Document };

/// `also_in`'s order: root id, then path (bytes), then first line, then last
/// line, then chunk id (a chunk is one entry, so the order is total).
fn copyBefore(order: CopyOrder, a: Copy, b: Copy) bool {
    switch (std.mem.order(u8, a.root_id, b.root_id)) {
        .lt => return true,
        .gt => return false,
        .eq => {},
    }
    const da = order.documents[a.document_index];
    const db = order.documents[b.document_index];
    switch (std.mem.order(u8, da.path, db.path)) {
        .lt => return true,
        .gt => return false,
        .eq => {},
    }
    if (da.start_line != db.start_line) return da.start_line < db.start_line;
    if (da.end_line != db.end_line) return da.end_line < db.end_line;
    return std.mem.order(u8, da.id, db.id) == .lt;
}

/// The copies of each kept chunk `chunks[j]` (indexes into `documents`):
/// every other chunk in the request's scope (`hybrid.inScope`: its roots,
/// labels and path prefix, the test that admits a candidate) whose passage
/// equals it. A chunk out of scope is never compared, listed or counted
/// (ruling 4). One pass over the documents; the lists are owned by
/// `allocator`.
pub fn findCopies(
    allocator: std.mem.Allocator,
    documents: []const hybrid.Document,
    roots: []const manifest.RootEntry,
    options: hybrid.SearchOptions,
    chunks: []const usize,
) ![]Copies {
    const lists = try allocator.alloc(std.ArrayList(Copy), chunks.len);
    for (lists) |*list| list.* = .empty;
    for (documents, 0..) |document, i| {
        for (chunks, lists) |chunk, *list| {
            if (i == chunk) continue;
            if (!equalNormalised(document.text, documents[chunk].text)) continue;
            if (!hybrid.inScope(document, i, options)) continue;
            try list.append(allocator, .{ .document_index = @intCast(i), .root_id = rootIdOf(roots, document.path) });
        }
    }
    const out = try allocator.alloc(Copies, chunks.len);
    for (lists, out) |*list, *copies| {
        std.mem.sort(Copy, list.items, CopyOrder{ .documents = documents }, copyBefore);
        const kept = @min(list.items.len, max_also_in);
        copies.* = .{ .list = list.items[0..kept], .more = list.items.len - kept };
    }
    return out;
}

/// The content query's collapse walk: `ranked` in rank order into `output`,
/// leaving out a result whose passage equals one already kept; stops when
/// `output` is full. Returns how many were kept.
pub fn collapseInto(documents: []const hybrid.Document, ranked: []const hybrid.Result, output: []hybrid.Result) usize {
    var kept: usize = 0;
    for (ranked) |result| {
        if (kept == output.len) break;
        const text = documents[result.document_index].text;
        const copy = for (output[0..kept]) |held| {
            if (equalNormalised(documents[held.document_index].text, text)) break true;
        } else false;
        if (copy) continue;
        output[kept] = result;
        kept += 1;
    }
    return kept;
}

test "the whitespace rule" {
    try std.testing.expect(equalNormalised("a b", "a b"));
    try std.testing.expect(equalNormalised("  a\t\tb\r\n", "a b"));
    try std.testing.expect(equalNormalised("a\x0B\x0Cb", "a b"));
    try std.testing.expect(equalNormalised("", " \n\t"));
    try std.testing.expect(!equalNormalised("a b", "ab"));
    try std.testing.expect(!equalNormalised("a b", "a b c"));
    try std.testing.expect(!equalNormalised("a b ", "a bc"));
    try std.testing.expect(!equalNormalised("A b", "a b"));
    // A Unicode space (U+00A0) is not whitespace here.
    try std.testing.expect(!equalNormalised("a\xC2\xA0b", "a b"));
    const a = std.testing.allocator;
    const n = try normalise(a, "\t one  two\nthree \r\n");
    defer a.free(n);
    try std.testing.expectEqualStrings("one two three", n);
}

test "copies: only in scope, ordered, capped at 20" {
    const a = std.testing.allocator;
    var arena_state = std.heap.ArenaAllocator.init(a);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var docs: [30]hybrid.Document = undefined;
    for (&docs, 0..) |*d, i| {
        const path = try std.fmt.allocPrint(arena, "notes/{c}/{d:0>2}.md", .{ @as(u8, if (i % 2 == 0) 'b' else 'a'), 29 - i });
        d.* = .{ .id = try std.fmt.allocPrint(arena, "c{d}", .{i}), .text = if (i == 7) "other" else "same  words\n", .path = path, .start_line = 1, .end_line = 2 };
    }
    docs[3].required_labels = "staff";
    const copies = try findCopies(arena, &docs, &.{}, .{}, &.{0});
    // 30 chunks; itself, the different one and the labelled one are not copies.
    try std.testing.expectEqual(@as(usize, 20), copies[0].list.len);
    try std.testing.expectEqual(@as(usize, 7), copies[0].more);
    for (copies[0].list[1..], copies[0].list[0 .. copies[0].list.len - 1]) |later, earlier| {
        try std.testing.expect(std.mem.order(u8, docs[earlier.document_index].path, docs[later.document_index].path) == .lt);
        try std.testing.expectEqualStrings("r-legacy", later.root_id);
    }
    for (copies[0].list) |c| try std.testing.expect(c.document_index != 3 and c.document_index != 7 and c.document_index != 0);
    const labelled = try findCopies(arena, &docs, &.{}, .{ .principal_labels = &.{"staff"} }, &.{0});
    try std.testing.expectEqual(@as(usize, 8), labelled[0].more);
    const prefixed = try findCopies(arena, &docs, &.{}, .{ .path_prefix = "notes/a/" }, &.{0});
    // 15 under the prefix, less the labelled one and the different one.
    try std.testing.expectEqual(@as(usize, 13), prefixed[0].list.len);
    try std.testing.expectEqual(@as(usize, 0), prefixed[0].more);
}
