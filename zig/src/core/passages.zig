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
const builtin = @import("builtin");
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

/// S6-T27 rework (ruling R3): the work the comparisons did, counted in test
/// builds only (`passages_test.zig` reads it; nothing else does).
pub const Work = struct {
    /// Texts whose first bytes were read (`frontOf`).
    texts_read: usize = 0,
    /// Texts streamed whole for a hash.
    texts_hashed: usize = 0,
    /// `equalNormalised` calls that confirmed a hash match (or refuted one).
    compared: usize = 0,
};
pub var work: Work = .{};

/// How many normalised bytes from each end make a passage's key, and how
/// many from its start are looked at first.
const end_len = 15;
const short_len = 7;

/// A passage's first `len` normalised bytes, and how many there were in the
/// top byte. The first `short_len` are read first: most texts that are no
/// copy differ there.
fn frontOf(text: []const u8, comptime len: u7) u128 {
    if (builtin.is_test and len == short_len) work.texts_read += 1;
    var stream = Normalised.init(text);
    var key: u128 = 0;
    var n: u7 = 0;
    while (n < len) : (n += 1) {
        const byte = stream.next() orelse break;
        key |= @as(u128, byte) << (8 * n);
    }
    return key | @as(u128, n) << 120;
}

/// The last `end_len` normalised bytes, read backwards (the trailing run is
/// removed; a run inside, never the leading one, is one space), and how
/// many: texts that open alike (a shared heading) rarely close alike too.
fn backOf(text: []const u8) u128 {
    var last = text.len;
    while (last > 0 and isSpace(text[last - 1])) last -= 1;
    var first: usize = 0;
    while (first < last and isSpace(text[first])) first += 1;
    var at = last;
    var key: u128 = 0;
    var n: u7 = 0;
    while (n < end_len and at > first) : (n += 1) {
        var byte: u8 = undefined;
        if (isSpace(text[at - 1])) {
            while (at > first and isSpace(text[at - 1])) at -= 1;
            byte = ' ';
        } else {
            at -= 1;
            byte = text[at];
        }
        key |= @as(u128, byte) << (8 * n);
    }
    return key | @as(u128, n) << 120;
}

/// A hash of the whole normalised text (Wyhash over the stream).
fn hashOf(text: []const u8) u64 {
    if (builtin.is_test) work.texts_hashed += 1;
    var hasher = std.hash.Wyhash.init(0);
    var buffer: [256]u8 = undefined;
    var n: usize = 0;
    var stream = Normalised.init(text);
    while (stream.next()) |byte| {
        buffer[n] = byte;
        n += 1;
        if (n == buffer.len) {
            hasher.update(&buffer);
            n = 0;
        }
    }
    hasher.update(buffer[0..n]);
    return hasher.final();
}

/// S6-T27 rework (ruling R3): a request's kept passages, each found in one
/// step whatever their number. A text is looked up by its first
/// `short_len` normalised bytes (`frontOf`), then by its first and last
/// `end_len` (`backOf`); only when a kept passage shares them is the text
/// streamed whole for its hash,
/// and only a kept passage with the same hash is compared byte for byte
/// (`equalNormalised`).
/// So each candidate is read at most twice and compared only against an
/// equal-hash passage, never against every kept result in turn. Nothing is
/// stored per chunk in the index; the set lives for one request.
pub const Seen = struct {
    shorts: std.AutoHashMapUnmanaged(u128, void) = .empty,
    ends: std.AutoHashMapUnmanaged([2]u128, void) = .empty,
    heads: std.AutoHashMapUnmanaged(u64, u32) = .empty,
    entries: std.ArrayList(Entry) = .empty,

    const Entry = struct { text: []const u8, owner: usize, next: u32 };
    const none = std.math.maxInt(u32);

    pub fn deinit(seen: *Seen, allocator: std.mem.Allocator) void {
        seen.shorts.deinit(allocator);
        seen.ends.deinit(allocator);
        seen.heads.deinit(allocator);
        seen.entries.deinit(allocator);
    }

    /// The owner of a kept passage equal to `text` under the whitespace
    /// rule, or null.
    pub fn find(seen: *const Seen, text: []const u8) ?usize {
        if (seen.entries.items.len == 0) return null;
        if (!seen.shorts.contains(frontOf(text, short_len))) return null;
        if (!seen.ends.contains(.{ frontOf(text, end_len), backOf(text) })) return null;
        var at = seen.heads.get(hashOf(text)) orelse return null;
        while (at != none) : (at = seen.entries.items[at].next) {
            const entry = seen.entries.items[at];
            if (builtin.is_test) work.compared += 1;
            if (equalNormalised(entry.text, text)) return entry.owner;
        }
        return null;
    }

    /// Keep `text`, owned by `owner` (a caller's index).
    pub fn add(seen: *Seen, allocator: std.mem.Allocator, text: []const u8, owner: usize) !void {
        try seen.shorts.put(allocator, frontOf(text, short_len), {});
        try seen.ends.put(allocator, .{ frontOf(text, end_len), backOf(text) }, {});
        const slot = try seen.heads.getOrPut(allocator, hashOf(text));
        const index: u32 = @intCast(seen.entries.items.len);
        try seen.entries.append(allocator, .{ .text = text, .owner = owner, .next = if (slot.found_existing) slot.value_ptr.* else none });
        slot.value_ptr.* = index;
    }
};

/// The copies of each kept chunk `chunks[j]` (indexes into `documents`) that
/// takes part (`takes_part[j]`; S6-T27 rework, ruling R1: a result whose
/// text matched the query, or with a query vector one the vector ranked):
/// every other chunk in the request's scope (`hybrid.inScope`: its roots,
/// labels and path prefix, the test that admits a candidate) whose passage
/// equals it. A kept result is never another's copy, and a chunk that takes
/// no part has no copies (an empty list).
///
/// Scope is tested first (ruling R2): the text of a chunk out of scope is
/// never read, compared, listed or counted. Each chunk in scope is then
/// looked up once among the kept passages (`Seen`), so the cost is one pass
/// over the chunks in scope, not `chunks.len` passes. Copies of a passage
/// that matched the query's text are chunks whose text matched it too: the
/// whitespace rule changes no word, so a copy has the same words. The lists
/// are owned by `allocator`.
pub fn findCopies(
    allocator: std.mem.Allocator,
    documents: []const hybrid.Document,
    roots: []const manifest.RootEntry,
    options: hybrid.SearchOptions,
    chunks: []const usize,
    takes_part: []const bool,
) ![]Copies {
    std.debug.assert(chunks.len == takes_part.len);
    const lists = try allocator.alloc(std.ArrayList(Copy), chunks.len);
    for (lists) |*list| list.* = .empty;
    var seen = Seen{};
    defer seen.deinit(allocator);
    for (chunks, takes_part, 0..) |chunk, part, j| if (part) try seen.add(allocator, documents[chunk].text, j);
    if (seen.entries.items.len != 0) {
        for (documents, 0..) |document, i| {
            if (!hybrid.inScope(document, i, options)) continue;
            const j = seen.find(document.text) orelse continue;
            const kept = for (chunks) |chunk| {
                if (chunk == i) break true;
            } else false;
            if (kept) continue;
            try lists[j].append(allocator, .{ .document_index = @intCast(i), .root_id = rootIdOf(roots, document.path) });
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

/// Whether a `content` result takes part in `collapse` (ruling R1): its text
/// matched the query (a body score beside any title part), or, with a query
/// vector, the vector channel ranked it. A result found by its file's title
/// alone takes no part: it is never left out as a copy, is never another's
/// copy, and lists none. Beside a title part the body match is
/// `body_matched`, the body scorer's own answer (S6-T94): a small body score
/// can be lost in the f32 sum that `lexical_score` is.
pub fn takesPart(result: hybrid.Result, with_vector: bool) bool {
    if (if (result.title_score != null) result.body_matched else result.lexical_score > 0) return true;
    return with_vector and result.semantic_rank != null;
}

/// The content query's collapse walk: `ranked` in rank order into `output`,
/// leaving out a result that takes part (`takesPart`) whose passage equals
/// one already kept that takes part; stops when `output` is full. Each
/// result is looked up once among the kept passages (`Seen`). Returns how
/// many were kept.
pub fn collapseInto(allocator: std.mem.Allocator, documents: []const hybrid.Document, ranked: []const hybrid.Result, output: []hybrid.Result, with_vector: bool) !usize {
    var seen = Seen{};
    defer seen.deinit(allocator);
    var kept: usize = 0;
    for (ranked) |result| {
        if (kept == output.len) break;
        if (takesPart(result, with_vector)) {
            const text = documents[result.document_index].text;
            if (seen.find(text) != null) continue;
            try seen.add(allocator, text, kept);
        }
        output[kept] = result;
        kept += 1;
    }
    return kept;
}

test "takesPart: a body match lost in the sum beside the title part still takes part (S6-T94)" {
    // A body score under half a unit of the title part: the f32 sum is the
    // title part, bit for bit.
    const title: f32 = 72.0;
    const sum: f32 = title + @as(f32, 3.0e-6);
    try std.testing.expectEqual(@as(u32, @bitCast(title)), @as(u32, @bitCast(sum)));
    var result = hybrid.Result{ .document_index = 0, .document_id = "a", .path = "a.md", .start_line = 1, .end_line = 1, .lexical_score = sum, .semantic_score = 0, .lexical_rank = 1, .semantic_rank = null, .fused_score = 1, .title_score = title, .body_matched = true };
    try std.testing.expect(takesPart(result, false));
    // Found by its title alone: the same scores, no body match.
    result.body_matched = false;
    try std.testing.expect(!takesPart(result, false));
    // The vector clause stands.
    result.semantic_rank = 1;
    try std.testing.expect(takesPart(result, true));
    // No title part: the score is the body's.
    result.semantic_rank = null;
    result.title_score = null;
    try std.testing.expect(takesPart(result, false));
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
    const copies = try findCopies(arena, &docs, &.{}, .{}, &.{0}, &.{true});
    // 30 chunks; itself, the different one and the labelled one are not copies.
    try std.testing.expectEqual(@as(usize, 20), copies[0].list.len);
    try std.testing.expectEqual(@as(usize, 7), copies[0].more);
    for (copies[0].list[1..], copies[0].list[0 .. copies[0].list.len - 1]) |later, earlier| {
        try std.testing.expect(std.mem.order(u8, docs[earlier.document_index].path, docs[later.document_index].path) == .lt);
        try std.testing.expectEqualStrings("r-legacy", later.root_id);
    }
    for (copies[0].list) |c| try std.testing.expect(c.document_index != 3 and c.document_index != 7 and c.document_index != 0);
    const labelled = try findCopies(arena, &docs, &.{}, .{ .principal_labels = &.{"staff"} }, &.{0}, &.{true});
    try std.testing.expectEqual(@as(usize, 8), labelled[0].more);
    const prefixed = try findCopies(arena, &docs, &.{}, .{ .path_prefix = "notes/a/" }, &.{0}, &.{true});
    // 15 under the prefix, less the labelled one and the different one.
    try std.testing.expectEqual(@as(usize, 13), prefixed[0].list.len);
    try std.testing.expectEqual(@as(usize, 0), prefixed[0].more);
}

test "a passage's ends are its normalised text's, so copies share them" {
    const a = std.testing.allocator;
    var prng = std.Random.DefaultPrng.init(0x5627);
    const random = prng.random();
    const alphabet = "ab \t\n\r\x0b\x0c"; // every byte isSpace takes (S6-T27 rework 2, ruling S5)
    var buffer: [40]u8 = undefined;
    for (0..20000) |_| {
        const len = random.uintLessThan(usize, buffer.len);
        for (buffer[0..len]) |*byte| byte.* = alphabet[random.uintLessThan(usize, alphabet.len)];
        const text = buffer[0..len];
        const flat = try normalise(a, text);
        defer a.free(flat);
        const head = @min(flat.len, end_len);
        var front: u128 = @as(u128, head) << 120;
        var back: u128 = @as(u128, head) << 120;
        for (0..head) |i| {
            front |= @as(u128, flat[i]) << @intCast(8 * i);
            back |= @as(u128, flat[flat.len - 1 - i]) << @intCast(8 * i);
        }
        try std.testing.expectEqual(front, frontOf(text, end_len));
        var short: u128 = @as(u128, @min(flat.len, short_len)) << 120;
        for (0..@min(flat.len, short_len)) |i| short |= @as(u128, flat[i]) << @intCast(8 * i);
        try std.testing.expectEqual(short, frontOf(text, short_len));
        try std.testing.expectEqual(back, backOf(text));
    }
}

test "two different texts under one hash are not copies: the bytes are compared" {
    const a = std.testing.allocator;
    var seen = Seen{};
    defer seen.deinit(a);
    // The same first and last bytes, so only the hash and the comparison can
    // tell them apart.
    const kept = "the same opening words, then one: the same closing words";
    const other = "the same opening words, then two: the same closing words";
    try seen.add(a, kept, 0);
    // Make `other`'s hash lead to the kept passage, as a collision would.
    try seen.heads.put(a, hashOf(other), 0);
    try std.testing.expectEqual(@as(?usize, null), seen.find(other));
    try std.testing.expectEqual(@as(?usize, 0), seen.find(kept));
}
