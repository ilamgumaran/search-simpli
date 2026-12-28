const analysis = @import("analysis.zig");
const hybrid = @import("hybrid.zig");
const scoring = @import("scoring.zig");
const segment = @import("segment.zig");
const std = @import("std");

pub const Posting = struct {
    document_index: u32,
    term_frequency: u32,
};

/// A dictionary entry. In a decoded index `postings_start` and
/// `postings_length` are the list's place in `Index.postings`; in an encoded
/// one (`Index.dictionary`, S6-T48) they are its place in the coded section
/// 3 (offset and bytes), `ordinal` is the term's position and `term` points
/// into the buffer the entry was read with.
pub const TermEntry = struct {
    term: []const u8,
    document_frequency: u32,
    /// Fits the padding after `document_frequency`: the entry stays 40 bytes.
    ordinal: u32 = no_ordinal,
    postings_start: usize,
    postings_length: usize,
};

pub const Index = struct {
    terms: []const TermEntry,
    postings: []const Posting,
    document_lengths: []const u32,
    average_document_length: f32,
    /// HYBLEX02 (S3-T2, `docs/lexical-segment-format-v2.md`): sections 4
    /// (token ordinals) and 5 (token offsets), in memory exactly as on disk.
    /// Null for a `HYBLEX01` section or an index built without positions.
    positions: ?PositionSections = null,
    /// True when `terms` is sorted by bytes (every `HYBLEX02` dictionary):
    /// lookups binary-search and a prefix is one contiguous range.
    sorted_terms: bool = false,
    /// S6-T48: a handle's encoded dictionary. When set, `terms` and
    /// `postings` are empty and every reader goes through the functions
    /// below (`termCount`, `entryAt`, `lookup`, `listOf`, `cursor`).
    dictionary: ?*Dictionary = null,

    /// The decoded arrays of an encoded handle's dictionary, all in
    /// `allocator` (an arena): what a test or a tool that wants the whole
    /// index at once reads. A decoded index is returned as it is.
    pub fn decodedCopy(index: Index, allocator: std.mem.Allocator) ListLookupError!Index {
        const d = index.dictionary orelse return index;
        const terms = try allocator.alloc(TermEntry, d.term_count);
        const values = try allocator.alloc(Posting, d.posting_count);
        const text = try allocator.alloc(u8, d.max_term);
        var cursor = try d.cursor(0, text);
        var at: usize = 0;
        var made: usize = 0;
        while (try cursor.next()) |entry| : (made += 1) {
            const list = try d.listInto(entry, values[at..]);
            terms[made] = .{ .term = try allocator.dupe(u8, entry.term), .document_frequency = entry.document_frequency, .postings_start = at, .postings_length = list.len };
            at += list.len;
        }
        var copy = index;
        copy.dictionary = null;
        copy.terms = terms;
        copy.postings = values[0..at];
        return copy;
    }

    pub fn termCount(index: Index) usize {
        return if (index.dictionary) |d| d.term_count else index.terms.len;
    }

    /// The postings in all: the header's count when the dictionary is encoded.
    pub fn postingCount(index: Index) usize {
        return if (index.dictionary) |d| d.posting_count else index.postings.len;
    }

    /// S6-T78: whether a walk of this dictionary after the open would refuse
    /// it (`Dictionary.later_walk_refuses`). Where it does, no walk and no
    /// statistics table is left out, so that every refusal stays.
    pub fn laterWalkRefuses(index: Index) bool {
        return if (index.dictionary) |d| d.later_walk_refuses else false;
    }

    /// The buffer length a reader of term text needs (0: none, decoded).
    pub fn termBufferLength(index: Index) usize {
        return if (index.dictionary) |d| d.max_term else 0;
    }

    /// Entry `ordinal`, its text (encoded) in `text`.
    pub fn entryAt(index: Index, ordinal: usize, text: []u8) DictionaryError!TermEntry {
        if (index.dictionary) |d| return d.entryAt(ordinal, text);
        if (ordinal >= index.terms.len) return error.InvalidTerm;
        var entry = index.terms[ordinal];
        entry.ordinal = @intCast(ordinal);
        return entry;
    }

    /// The ordinal of `entry`: carried by an encoded entry, found by its
    /// list's place in a decoded one.
    pub fn ordinalOf(index: Index, entry: TermEntry) ?usize {
        if (entry.ordinal != no_ordinal) return entry.ordinal;
        var low: usize = 0;
        var high: usize = index.terms.len;
        while (low < high) {
            const middle = low + (high - low) / 2;
            const start = index.terms[middle].postings_start;
            if (start == entry.postings_start) {
                return if (index.terms[middle].postings_length == entry.postings_length) middle else null;
            }
            if (start < entry.postings_start) low = middle + 1 else high = middle;
        }
        return null;
    }

    /// The entry of exactly `term`; its text (encoded) in `text`.
    pub fn lookup(index: Index, term: []const u8, text: []u8) DictionaryError!?TermEntry {
        if (index.dictionary) |d| return d.find(term, text);
        const at = lookupExact(index, term) orelse return null;
        var entry = index.terms[at];
        entry.ordinal = @intCast(at);
        return entry;
    }

    /// The entry whose term equals `token` ignoring ASCII case: the legacy
    /// analyzers' lookup (`findTerm`). An encoded dictionary (a `HYBLEX03`/04
    /// one, written lowercased) is searched for the lowercased token.
    pub fn lookupFolded(index: Index, token: []const u8, text: []u8) DictionaryError!?TermEntry {
        const d = index.dictionary orelse {
            const at = findTerm(index.terms, token) orelse return null;
            var entry = index.terms[at];
            entry.ordinal = @intCast(at);
            return entry;
        };
        var stack: [256]u8 = undefined;
        if (token.len > stack.len) {
            const heap = std.heap.page_allocator.alloc(u8, token.len) catch return null;
            defer std.heap.page_allocator.free(heap);
            for (heap, token) |*to, from| to.* = std.ascii.toLower(from);
            return d.find(heap, text);
        }
        for (stack[0..token.len], token) |*to, from| to.* = std.ascii.toLower(from);
        return d.find(stack[0..token.len], text);
    }

    /// `entry`'s list; `release` the lease after use.
    pub fn listOf(index: Index, entry: TermEntry, allocator: std.mem.Allocator) ListLookupError!ListLease {
        if (index.dictionary) |d| return d.list(entry, allocator);
        return .{ .items = index.postings[entry.postings_start .. entry.postings_start + entry.postings_length] };
    }

    /// A buffer for term text, from `allocator` (a decoded index needs none).
    pub fn allocTermBuffer(index: Index, allocator: std.mem.Allocator) std.mem.Allocator.Error![]u8 {
        const length = index.termBufferLength();
        if (length == 0) return &.{};
        return allocator.alloc(u8, length);
    }

    /// The first ordinal whose term is not less than `term` (bytes); the
    /// dictionary must be sorted. The text (encoded) uses `text`.
    pub fn lowerBoundOf(index: Index, term: []const u8, text: []u8) DictionaryError!usize {
        if (index.dictionary) |d| return d.lowerBound(term, text);
        return lowerBound(index.terms, term);
    }

    /// The terms from `ordinal` in order (see `IndexCursor`).
    pub fn cursorFrom(index: Index, ordinal: usize, text: []u8) DictionaryError!IndexCursor {
        if (index.dictionary) |d| return .{ .encoded = try d.cursor(ordinal, text) };
        return .{ .decoded = .{ .terms = index.terms, .ordinal = ordinal } };
    }
};

/// A walk over an index's terms in order, in either form; an encoded
/// term's text is valid until the next call.
pub const IndexCursor = union(enum) {
    encoded: TermCursor,
    decoded: struct { terms: []const TermEntry, ordinal: usize, current: usize = 0 },

    pub fn next(c: *IndexCursor) DictionaryError!?TermEntry {
        switch (c.*) {
            .encoded => |*e| return e.next(),
            .decoded => |*d| {
                if (d.ordinal >= d.terms.len) return null;
                var found = d.terms[d.ordinal];
                found.ordinal = @intCast(d.ordinal);
                d.ordinal += 1;
                return found;
            },
        }
    }

    /// Step to the next term; false at the end. `term` and `entry` then
    /// describe it.
    pub fn advance(c: *IndexCursor) DictionaryError!bool {
        switch (c.*) {
            .encoded => |*e| return e.advance(),
            .decoded => |*d| {
                if (d.ordinal >= d.terms.len) return false;
                d.current = d.ordinal;
                d.ordinal += 1;
                return true;
            },
        }
    }

    /// `TermCursor.skipRun` for an encoded walk; a decoded one has nothing
    /// to save by it.
    pub fn skipRun(c: *IndexCursor, length: usize) DictionaryError!void {
        switch (c.*) {
            .encoded => |*e| return e.skipRun(length),
            .decoded => {},
        }
    }

    pub fn term(c: *const IndexCursor) []const u8 {
        return switch (c.*) {
            .encoded => |*e| e.term(),
            .decoded => |d| d.terms[d.current].term,
        };
    }

    pub fn entry(c: *const IndexCursor) TermEntry {
        switch (c.*) {
            .encoded => |*e| return e.entry(),
            .decoded => |d| {
                var found = d.terms[d.current];
                found.ordinal = @intCast(d.current);
                return found;
            },
        }
    }

    pub fn ordinal(c: IndexCursor) usize {
        return switch (c) {
            .encoded => |e| e.ordinal,
            .decoded => |d| d.ordinal,
        };
    }
};

/// Section 4: for each posting in posting order, `term_frequency` unsigned
/// LEB128 varints, the term's token ordinals in the document, the first
/// absolute and every later one a gap >= 1. Section 5: for each document in
/// document order, a u32 token count (equal to its document length) and per
/// token two varints, the start codepoint as a delta from the previous
/// token's start (the first from 0) and the length in codepoints, into the
/// chunk's text. S6-T8 (`HYBLEX04`, `docs/lexical-segment-format-v4.md`):
/// section 5 may instead be coded at one byte per token (`coding`
/// `.one_byte`); every reader of section 5 goes through the functions below,
/// which take either coding.
pub const PositionSections = struct {
    positions: []const u8,
    offsets: []const u8,
    coding: OffsetsCoding = .pairs,
};

/// How section 5 is coded: `.pairs` is v2's (a u32 count, then per token
/// the start as a delta from the previous start and the length, two
/// varints); `.one_byte` is v4's (a varint count, then per token one byte,
/// the zigzag gap from the previous token's end in the low nibble and the
/// length in the high one, a nibble of 15 escaping to the whole value as a
/// varint after the byte, the gap's first).
pub const OffsetsCoding = enum { pairs, one_byte };

/// v4: the nibble value that means "the whole value follows as a varint".
pub const offsets_escape: u8 = 15;

/// v4 zigzag: 0 -> 0, -1 -> 1, 1 -> 2, ... (`docs/lexical-segment-format-v4.md`).
pub fn zigzag(gap: i64) u64 {
    return if (gap >= 0) @as(u64, @intCast(gap)) << 1 else (@as(u64, @intCast(-gap)) << 1) - 1;
}

pub fn unzigzag(z: u64) i64 {
    const half: i64 = @intCast(z >> 1);
    return if (z & 1 == 0) half else -half - 1;
}

/// Append one v4 token (`start`, `length`) after a token that ended at
/// `previous_end` (0 at a document's first token). Both values must fit
/// their varints: the caller keeps starts and ends below 2^31.
pub fn appendOneByteToken(list: *std.ArrayList(u8), allocator: std.mem.Allocator, previous_end: u32, start: u32, length: u32) std.mem.Allocator.Error!void {
    const z = zigzag(@as(i64, start) - @as(i64, previous_end));
    const g: u8 = if (z >= offsets_escape) offsets_escape else @intCast(z);
    const l: u8 = if (length >= offsets_escape) offsets_escape else @intCast(length);
    try list.append(allocator, g | (l << 4));
    if (g == offsets_escape) try appendVarint(list, allocator, @intCast(z));
    if (l == offsets_escape) try appendVarint(list, allocator, length);
}

/// The writers' section-5 table of one document in `coding`, from its
/// tokens' starts and lengths as the tokenizer gives them: every start kept
/// at or after the previous one, every length at least 1 (as `buildPositional`
/// always did).
pub fn appendOffsetsTable(
    list: *std.ArrayList(u8),
    allocator: std.mem.Allocator,
    coding: OffsetsCoding,
    tokens: anytype,
) std.mem.Allocator.Error!void {
    switch (coding) {
        .pairs => {
            var count_bytes: [4]u8 = undefined;
            std.mem.writeInt(u32, &count_bytes, @intCast(tokens.len), .little);
            try list.appendSlice(allocator, &count_bytes);
        },
        .one_byte => try appendVarint(list, allocator, @intCast(tokens.len)),
    }
    var previous_start: u32 = 0;
    var previous_end: u32 = 0;
    for (tokens) |token| {
        const start = @max(token.start, previous_start);
        const length = @max(token.length, 1);
        switch (coding) {
            .pairs => {
                try appendVarint(list, allocator, start - previous_start);
                try appendVarint(list, allocator, length);
            },
            .one_byte => try appendOneByteToken(list, allocator, previous_end, start, length),
        }
        previous_start = start;
        previous_end = start + length;
    }
}

/// S6-T8 (rulings on the Report, item 1b, made after measuring): where the
/// v4 table that starts at `at_start` ends, for a document of `length`
/// tokens, or null where the section ends first. The writer's carry walks
/// the previous generation with it (`apply.offsetTableStarts`). A varint is
/// its bytes up to the first below 0x80, as `source.varintsEnd` reads one;
/// no value is checked (that is `validateOneByteOffsets`). Sixteen tokens
/// at a time while none of their sixteen bytes holds an escape nibble: those
/// bytes are then sixteen whole tokens.
pub fn oneByteTableEnd(bytes: []const u8, at_start: usize, length: u32) ?usize {
    const lanes = 16;
    const Block = @Vector(lanes, u8);
    const escape: Block = @splat(offsets_escape);
    var at = skipOneVarint(bytes, at_start) orelse return null;
    var remaining: usize = length;
    while (remaining > 0) {
        if (remaining >= lanes and bytes.len - at >= lanes) {
            const block: Block = bytes[at..][0..lanes].*;
            const low = block & @as(Block, @splat(0x0F));
            const high = block >> @as(@Vector(lanes, u3), @splat(4));
            if (!@reduce(.Or, low == escape) and !@reduce(.Or, high == escape)) {
                at += lanes;
                remaining -= lanes;
                continue;
            }
        }
        if (at >= bytes.len) return null;
        const byte = bytes[at];
        at += 1;
        if (byte & 0x0F == offsets_escape) at = skipOneVarint(bytes, at) orelse return null;
        if (byte >> 4 == offsets_escape) at = skipOneVarint(bytes, at) orelse return null;
        remaining -= 1;
    }
    return at;
}

fn skipOneVarint(bytes: []const u8, at_start: usize) ?usize {
    var at = at_start;
    while (at < bytes.len) {
        const byte = bytes[at];
        at += 1;
        if (byte < 0x80) return at;
    }
    return null;
}

/// S6-T8 (the ruling after the Verdict, F1): v2's validation
/// (`lexical_segment.validatePositions`) of one document's table
/// (`offsets[at_start..end]`, `count` tokens), for a table the first publish
/// drops rather than transcodes: `InvalidPositions` where v2 refuses it.
pub fn checkPairsTable(offsets: []const u8, at_start: usize, end: usize, count: u32) error{InvalidPositions}!void {
    const bytes = offsets[0..end];
    if (bytes.len < at_start or bytes.len - at_start < 4) return error.InvalidPositions;
    if (std.mem.readInt(u32, bytes[at_start..][0..4], .little) != count) return error.InvalidPositions;
    var at = at_start + 4;
    var start: u64 = 0;
    for (0..count) |_| {
        start += readVarint(bytes, &at) orelse return error.InvalidPositions;
        const length = readVarint(bytes, &at) orelse return error.InvalidPositions;
        if (length == 0 or start + length > std.math.maxInt(u32)) return error.InvalidPositions;
    }
    if (at != end) return error.InvalidPositions;
}

/// S6-T8 (rulings on the Report, item 1b, made after measuring; the ruling
/// after the Verdict, F1): one document's v2 table (`offsets[at_start..end]`,
/// which must hold exactly `count` tokens) appended to `list` in v4's
/// coding, the same starts and lengths, without the spans between. It
/// accepts exactly what v2's validation (`lexical_segment.validatePositions`)
/// accepts of that table and refuses the rest with v2's error,
/// `InvalidPositions`: a count that is not `count`, a varint that does not
/// read, a length of 0, an end past a `u32`, or a table that does not end at
/// `end`. Nothing is clamped or repaired. One valid v2 table v4 cannot hold
/// is refused apart (`GapNotRepresentable`): a gap whose zigzag is 2^32 or
/// more (a token more than 2^31 codepoints after the previous token's end,
/// or that far before it), which v4's rule 5 forbids. The first publish over
/// a v2/v3 generation transcodes every carried table with it
/// (`apply.mergeCarried`).
pub fn transcodePairsTable(
    list: *std.ArrayList(u8),
    allocator: std.mem.Allocator,
    offsets: []const u8,
    at_start: usize,
    end: usize,
    count: u32,
) (std.mem.Allocator.Error || error{ InvalidPositions, GapNotRepresentable })!void {
    const bytes = offsets[0..end];
    if (bytes.len < at_start or bytes.len - at_start < 4) return error.InvalidPositions;
    if (std.mem.readInt(u32, bytes[at_start..][0..4], .little) != count) return error.InvalidPositions;
    var at = at_start + 4;
    // At most 5 bytes for the count and 11 per token (the byte and two
    // five-byte varints).
    try list.ensureUnusedCapacity(allocator, 5 + @as(usize, count) * 11);
    const out = list.unusedCapacitySlice();
    var w: usize = 0;
    putVarint(out, &w, count);
    var start: u64 = 0;
    var previous_end: u64 = 0;
    for (0..count) |_| {
        var delta: u32 = undefined;
        var length: u32 = undefined;
        if (bytes.len - at >= 2 and bytes[at] < 0x80 and bytes[at + 1] < 0x80) {
            delta = bytes[at];
            length = bytes[at + 1];
            at += 2;
        } else {
            delta = readVarint(bytes, &at) orelse return error.InvalidPositions;
            length = readVarint(bytes, &at) orelse return error.InvalidPositions;
        }
        start += delta;
        // v2's rules: every length at least 1, every end within a u32.
        if (length == 0 or start + length > std.math.maxInt(u32)) return error.InvalidPositions;
        const z = zigzag(@as(i64, @intCast(start)) - @as(i64, @intCast(previous_end)));
        if (z > std.math.maxInt(u32)) return error.GapNotRepresentable;
        const g: u8 = if (z >= offsets_escape) offsets_escape else @intCast(z);
        const l: u8 = if (length >= offsets_escape) offsets_escape else @intCast(length);
        out[w] = g | (l << 4);
        w += 1;
        if (g == offsets_escape) putVarint(out, &w, @intCast(z));
        if (l == offsets_escape) putVarint(out, &w, length);
        previous_end = start + length;
    }
    if (at != end) return error.InvalidPositions;
    list.items.len += w;
}

fn putVarint(out: []u8, w: *usize, value: u32) void {
    var remaining = value;
    while (remaining >= 0x80) {
        out[w.*] = @as(u8, @truncate(remaining)) | 0x80;
        w.* += 1;
        remaining >>= 7;
    }
    out[w.*] = @truncate(remaining);
    w.* += 1;
}

/// S6-T8: each section-5 rule of `HYBLEX04` and its own error
/// (`docs/lexical-segment-format-v4.md` § Validation).
pub const OffsetsError = error{
    OffsetsTruncated,
    OffsetsVarintOverflow,
    OffsetsCountMismatch,
    OffsetsNonCanonicalEscape,
    OffsetsZeroLength,
    OffsetsStartBeforeChunk,
    OffsetsStartDecreases,
    OffsetsEndOverflow,
    OffsetsTrailingData,
};

/// One varint of a v4 section 5, telling a section that ends inside it
/// (`OffsetsTruncated`) from a malformed one (`OffsetsVarintOverflow`).
fn readOffsetsVarint(bytes: []const u8, at: *usize) OffsetsError!u32 {
    var value: u64 = 0;
    var shift: u6 = 0;
    var i = at.*;
    while (true) {
        if (i >= bytes.len) return error.OffsetsTruncated;
        if (shift > 28) return error.OffsetsVarintOverflow;
        const byte = bytes[i];
        i += 1;
        value |= @as(u64, byte & 0x7F) << shift;
        if (byte & 0x80 == 0) break;
        shift += 7;
    }
    if (value > std.math.maxInt(u32)) return error.OffsetsVarintOverflow;
    at.* = i;
    return @intCast(value);
}

/// Every rule of a v4 section 5 against the document lengths of section 1
/// (rules 1-10 and 12; rule 11 needs the text, `checkSpansWithinText`).
/// Allocation-free.
pub fn validateOneByteOffsets(offsets: []const u8, document_lengths: []const u32, starts: ?[]usize) OffsetsError!void {
    var at: usize = 0;
    for (document_lengths, 0..) |length, document| {
        if (starts) |s| s[document] = at;
        const count = try readOffsetsVarint(offsets, &at);
        if (count != length) return error.OffsetsCountMismatch;
        var previous_start: i64 = 0;
        var previous_end: i64 = 0;
        for (0..count) |_| {
            if (at >= offsets.len) return error.OffsetsTruncated;
            const byte = offsets[at];
            at += 1;
            var g: u32 = byte & 0x0F;
            var l: u32 = byte >> 4;
            if (g == offsets_escape) {
                g = try readOffsetsVarint(offsets, &at);
                if (g < offsets_escape) return error.OffsetsNonCanonicalEscape;
            }
            if (l == offsets_escape) {
                l = try readOffsetsVarint(offsets, &at);
                if (l < offsets_escape) return error.OffsetsNonCanonicalEscape;
            }
            if (l == 0) return error.OffsetsZeroLength;
            const start = previous_end + unzigzag(g);
            if (start < 0) return error.OffsetsStartBeforeChunk;
            if (start < previous_start) return error.OffsetsStartDecreases;
            const end = start + l;
            if (end > std.math.maxInt(u32)) return error.OffsetsEndOverflow;
            previous_start = start;
            previous_end = end;
        }
    }
    if (at != offsets.len) return error.OffsetsTrailingData;
}

/// S6-T8 rule 11: every span's end at most `codepoints` (its document's
/// text). The spans come from `readTokenSpans`.
pub fn checkSpansWithinText(spans: []const TokenSpan, codepoints: usize) error{OffsetsPastText}!void {
    for (spans) |span| if (@as(usize, span.start) + span.length > codepoints) return error.OffsetsPastText;
}

/// One token's codepoint range in a chunk's text (section 5).
pub const TokenSpan = struct {
    start: u32,
    length: u32,
};

/// Where each term's ordinals and each document's offset table begin in
/// sections 4 and 5. Built once per opened generation
/// (`buildPositionTables`), so a query reads only the bytes of its own
/// terms and hits.
pub const PositionTables = struct {
    term_starts: []const usize,
    document_starts: []const usize,
};

/// Append `value` as an unsigned LEB128 varint.
pub fn appendVarint(list: *std.ArrayList(u8), allocator: std.mem.Allocator, value: u32) std.mem.Allocator.Error!void {
    var remaining = value;
    while (remaining >= 0x80) {
        try list.append(allocator, @as(u8, @truncate(remaining)) | 0x80);
        remaining >>= 7;
    }
    try list.append(allocator, @truncate(remaining));
}

/// Read one unsigned LEB128 varint of at most five bytes whose value fits a
/// u32, or null (truncated, too long, or overflowing).
pub fn readVarint(bytes: []const u8, offset: *usize) ?u32 {
    var value: u64 = 0;
    var shift: u6 = 0;
    var at = offset.*;
    while (true) {
        if (at >= bytes.len or shift > 28) return null;
        const byte = bytes[at];
        at += 1;
        value |= @as(u64, byte & 0x7F) << shift;
        if (byte & 0x80 == 0) break;
        shift += 7;
    }
    if (value > std.math.maxInt(u32)) return null;
    offset.* = at;
    return @intCast(value);
}

pub const ListError = error{InvalidPosting};

/// S6-T4 (`HYBLEX03` section 3): one term's `df` postings from exactly
/// `coded`: per posting a varint `(gap << 1) | (tf == 1)`, the gap the
/// document index itself for the first posting and the difference from the
/// previous one (>= 1) after it; when the low bit is clear a varint tf >= 2
/// follows. Every document index below `document_count`, so the list is
/// strictly rising and in range; no byte of `coded` left over.
pub fn decodeList(coded: []const u8, df: usize, document_count: u32, out: []Posting) ListError!void {
    var at: usize = 0;
    var previous: u32 = 0;
    for (out[0..df], 0..) |*posting, k| posting.* = try decodeOne(coded, &at, &previous, k, document_count);
    if (at != coded.len) return error.InvalidPosting;
}

/// Posting `k` of a list, from `at` on; `previous` is the document before it.
pub inline fn decodeOne(coded: []const u8, at: *usize, previous: *u32, k: usize, document_count: u32) ListError!Posting {
    const value = readVarint(coded, at) orelse return error.InvalidPosting;
    const gap = value >> 1;
    if (k != 0 and gap == 0) return error.InvalidPosting;
    const document = std.math.add(u32, previous.*, gap) catch return error.InvalidPosting;
    if (document >= document_count) return error.InvalidPosting;
    var tf: u32 = 1;
    if (value & 1 == 0) {
        tf = readVarint(coded, at) orelse return error.InvalidPosting;
        if (tf < 2) return error.InvalidPosting;
    }
    previous.* = document;
    return .{ .document_index = document, .term_frequency = tf };
}

/// Skip `count` varints already validated by the segment decoder.
pub fn skipVarints(bytes: []const u8, offset: *usize, count: usize) void {
    var remaining = count;
    var at = offset.*;
    while (remaining > 0) : (at += 1) {
        if (bytes[at] & 0x80 == 0) remaining -= 1;
    }
    offset.* = at;
}

/// The position tables of a validated positional index (see
/// `lexical_segment.decode`, which checks every rule this walk relies on:
/// term ranges contiguous in dictionary order, well-formed varints, token
/// counts equal to document lengths). Owned by `allocator`.
pub fn buildPositionTables(allocator: std.mem.Allocator, index: Index) ListLookupError!PositionTables {
    const sections = index.positions.?;
    const term_starts = try allocator.alloc(usize, index.termCount());
    errdefer allocator.free(term_starts);
    var at: usize = 0;
    if (index.dictionary) |dictionary| {
        // S6-T48: one walk over the encoded dictionary, each list decoded
        // into one buffer and dropped.
        const text = try allocator.alloc(u8, dictionary.max_term);
        defer allocator.free(text);
        const out = try allocator.alloc(Posting, dictionary.document_count);
        defer allocator.free(out);
        var cursor = try dictionary.cursor(0, text);
        while (try cursor.next()) |entry| {
            term_starts[entry.ordinal] = at;
            var ordinals: usize = 0;
            for (try dictionary.listInto(entry, out)) |posting| ordinals += posting.term_frequency;
            skipVarints(sections.positions, &at, ordinals);
        }
    } else for (index.terms, 0..) |entry, term_index| {
        term_starts[term_index] = at;
        var ordinals: usize = 0;
        for (index.postings[entry.postings_start .. entry.postings_start + entry.postings_length]) |posting| ordinals += posting.term_frequency;
        skipVarints(sections.positions, &at, ordinals);
    }
    const document_starts = try allocator.alloc(usize, index.document_lengths.len);
    at = 0;
    for (index.document_lengths, 0..) |length, document_index| {
        document_starts[document_index] = at;
        at = skipOffsetsTable(sections, at, length);
    }
    return .{ .term_starts = term_starts, .document_starts = document_starts };
}

/// Where the validated section-5 table that starts at `at` (of a document
/// of `length` tokens) ends, in either coding.
pub fn skipOffsetsTable(sections: PositionSections, at: usize, length: u32) usize {
    var i = at;
    switch (sections.coding) {
        .pairs => {
            i += 4;
            skipVarints(sections.offsets, &i, @as(usize, length) * 2);
        },
        .one_byte => {
            skipVarints(sections.offsets, &i, 1);
            const bytes = sections.offsets;
            for (0..length) |_| {
                const byte = bytes[i];
                i += 1;
                if (byte & 0x0F == offsets_escape) skipVarints(bytes, &i, 1);
                if (byte >> 4 == offsets_escape) skipVarints(bytes, &i, 1);
            }
        },
    }
    return i;
}

/// The token spans of `document_index` (section 5) into `output`, which must
/// hold its document length. Returns the filled prefix.
pub fn readTokenSpans(index: Index, tables: PositionTables, document_index: usize, output: []TokenSpan) []TokenSpan {
    return readOffsetsTable(index.positions.?, tables.document_starts[document_index], output);
}

/// The spans of the validated section-5 table that starts at `at`, in
/// either coding, into `output` (at least its token count long).
pub fn readOffsetsTable(sections: PositionSections, at_start: usize, output: []TokenSpan) []TokenSpan {
    const bytes = sections.offsets;
    var at = at_start;
    switch (sections.coding) {
        .pairs => {
            const count: usize = std.mem.readInt(u32, bytes[at..][0..4], .little);
            at += 4;
            var start: u32 = 0;
            for (output[0..count]) |*span| {
                start += readVarint(bytes, &at).?;
                span.* = .{ .start = start, .length = readVarint(bytes, &at).? };
            }
            return output[0..count];
        },
        .one_byte => {
            const count: usize = readVarint(bytes, &at).?;
            var end: i64 = 0;
            for (output[0..count]) |*span| {
                const byte = bytes[at];
                at += 1;
                var g: u32 = byte & 0x0F;
                var l: u32 = byte >> 4;
                if (g == offsets_escape) g = readVarint(bytes, &at).?;
                if (l == offsets_escape) l = readVarint(bytes, &at).?;
                const start: u32 = @intCast(end + unzigzag(g));
                span.* = .{ .start = start, .length = l };
                end = @as(i64, start) + l;
            }
            return output[0..count];
        },
    }
}

/// The dictionary index of exactly `term` (bytes): a binary search in a
/// sorted dictionary, else a scan.
pub fn lookupExact(index: Index, term: []const u8) ?usize {
    if (!index.sorted_terms) {
        for (index.terms, 0..) |entry, i| {
            if (std.mem.eql(u8, entry.term, term)) return i;
        }
        return null;
    }
    const position = lowerBound(index.terms, term);
    if (position < index.terms.len and std.mem.eql(u8, index.terms[position].term, term)) return position;
    return null;
}

/// The first dictionary index whose term is not less than `term` (bytes);
/// the dictionary must be sorted.
pub fn lowerBound(terms: []const TermEntry, term: []const u8) usize {
    var low: usize = 0;
    var high: usize = terms.len;
    while (low < high) {
        const middle = low + (high - low) / 2;
        if (std.mem.order(u8, terms[middle].term, term) == .lt) low = middle + 1 else high = middle;
    }
    return low;
}

// ============================================================ S6-T48 ======
//
// The encoded dictionary. A handle opened over a `HYBLEX03`/`HYBLEX04`
// section keeps the section's dictionary and lists as they are on disk (in
// the mapping) plus a table over them: every `dictionary_block_terms`-th
// term's offsets and its text in full. A term is found by a binary search
// over the table and a front-decode of at most one block; a list is decoded
// when a query asks, into the query's own memory or into the handle's
// bounded cache (`Dictionary.list`). Every check `decodeV3` makes is made at
// open, in the one walk that builds the table (`lexical_segment.openEncoded`,
// through `Stream.next` and `Stream.finish`); the readers below trust the
// bytes only as far as bounds: every offset is checked against its slice and
// a violation answers the section's own error, in every build mode.

pub const DictionaryError = error{ InvalidTerm, InvalidSectionLength, InvalidPostingRange, InvalidPosting };
pub const ListLookupError = DictionaryError || std.mem.Allocator.Error;

/// A `TermEntry.ordinal` that is not known (a decoded dictionary's entry:
/// `scope.termIndex` finds it by `postings_start`).
pub const no_ordinal: u32 = std.math.maxInt(u32);

/// Terms per block of the table: 64 holds 1.35 MiB of table at 24,000
/// term-heavy files against 5.4 MiB at 16 (S6-T35's prototype), and a lookup
/// decodes at most 64 terms (about 300 ns).
pub const dictionary_block_terms: usize = 64;

/// The ceiling of a handle's cache of decoded lists, in bytes: for each list
/// kept, the `cache_unit_bytes` units its record and postings take in the
/// cache's region plus `cache_entry_overhead`. The largest list of
/// a 100,000-chunk index holds one posting per chunk, 800 KB, so 8 MiB keeps
/// the few dozen commonest words of a natural-text index whole and costs a
/// handle at most 8 MiB more than its table. A constant, not a setting.
pub const cache_ceiling_bytes: usize = 8 * 1024 * 1024;
/// A list of fewer postings than this is decoded into the query's memory and
/// never cached: decoding 32 postings costs about 1.5 microseconds, less than
/// taking the cache's lock and finding the list in it.
pub const cache_min_postings: usize = 32;
/// What a kept list costs outside the region: its slot in the table and in
/// the ring, with their spare room.
const cache_entry_overhead: usize = 64;
/// The region is handed out in units of this size, so a list's record and
/// postings take their length rounded up to it, and no more.
const cache_unit_bytes: usize = 64;
/// Where a list's postings start in its allocation, after its record.
const cache_record_bytes: usize = std.mem.alignForward(usize, @sizeOf(Cache.Entry), @alignOf(Posting));

pub const Dictionary = struct {
    /// S6-T78: a term is not UTF-8. The open accepts such a dictionary and
    /// the term cursor of a later walk refuses it (`InvalidTerm`); the open
    /// notes it here and refuses nothing.
    later_walk_refuses: bool = false,
    io: std.Io,
    /// The allocator of the table, the first-term text and the cache; used
    /// only under `cache.mutex` after the open (so it need not be thread
    /// safe) and by `deinit`. Walks that decode every list allocate their
    /// buffers elsewhere.
    allocator: std.mem.Allocator,
    /// Section 2 (front-coded terms with their df and coded length) and 3
    /// (the coded lists): slices of the mapping or of the open block.
    entries: []const u8,
    coded: []const u8,
    document_count: u32,
    term_count: usize,
    posting_count: usize,
    max_term: usize,
    blocks: []const Block,
    first_text: []const u8,
    cache: Cache = .{},

    pub const Block = struct {
        /// Where the block's first entry starts in `entries`, and its first
        /// list in `coded`.
        entry_at: usize,
        coded_at: usize,
        /// The block's first term, in full, in `first_text`.
        text_at: u32,
        text_len: u32,
    };

    pub fn deinit(dictionary: *Dictionary) void {
        const allocator = dictionary.allocator;
        dictionary.cache.ring.deinit(allocator);
        dictionary.cache.map.deinit(allocator);
        dictionary.cache.freeRegion(allocator);
        allocator.free(dictionary.blocks);
        allocator.free(dictionary.first_text);
    }

    /// Free the table, the cache and the dictionary itself (through the
    /// allocator it was created with).
    pub fn destroy(dictionary: *Dictionary) void {
        const allocator = dictionary.allocator;
        dictionary.deinit();
        allocator.destroy(dictionary);
    }

    fn firstText(dictionary: *const Dictionary, block: usize) []const u8 {
        const b = dictionary.blocks[block];
        return dictionary.first_text[b.text_at..][0..b.text_len];
    }

    /// A cursor over the terms from `ordinal` (a multiple of the block size
    /// is free; any other costs up to one block's decoding). `text` holds
    /// the current term and must be `dictionary.max_term` long.
    pub fn cursor(dictionary: *const Dictionary, ordinal: usize, text: []u8) DictionaryError!TermCursor {
        if (text.len < dictionary.max_term) return error.InvalidTerm;
        var c = TermCursor{ .dictionary = dictionary, .text = text, .ordinal = ordinal - ordinal % dictionary_block_terms };
        if (c.ordinal < dictionary.term_count) {
            const block = dictionary.blocks[c.ordinal / dictionary_block_terms];
            c.at = block.entry_at;
            c.coded_at = block.coded_at;
        }
        while (c.ordinal < ordinal) {
            _ = try c.next() orelse return error.InvalidTerm;
        }
        return c;
    }

    /// The first ordinal whose term is not less than `term` (bytes).
    pub fn lowerBound(dictionary: *const Dictionary, term: []const u8, text: []u8) DictionaryError!usize {
        var low: usize = 0;
        var high: usize = dictionary.blocks.len;
        while (low < high) {
            const middle = low + (high - low) / 2;
            if (std.mem.order(u8, dictionary.firstText(middle), term) == .lt) low = middle + 1 else high = middle;
        }
        if (low == 0) return 0;
        const block = low - 1;
        var c = try dictionary.cursor(block * dictionary_block_terms, text);
        const end = @min(dictionary.term_count, (block + 1) * dictionary_block_terms);
        while (c.ordinal < end) {
            const entry = (try c.next()).?;
            if (std.mem.order(u8, entry.term, term) != .lt) return entry.ordinal;
        }
        return end;
    }

    /// The entry of exactly `term`, its text in `text`, or null.
    pub fn find(dictionary: *const Dictionary, term: []const u8, text: []u8) DictionaryError!?TermEntry {
        if (term.len > dictionary.max_term or dictionary.term_count == 0) return null;
        var low: usize = 0;
        var high: usize = dictionary.blocks.len;
        while (low < high) {
            const middle = low + (high - low) / 2;
            if (std.mem.order(u8, dictionary.firstText(middle), term) == .gt) high = middle else low = middle + 1;
        }
        if (low == 0) return null;
        const block = low - 1;
        var c = try dictionary.cursor(block * dictionary_block_terms, text);
        const end = @min(dictionary.term_count, (block + 1) * dictionary_block_terms);
        while (c.ordinal < end) {
            const entry = (try c.next()).?;
            switch (std.mem.order(u8, entry.term, term)) {
                .lt => {},
                .eq => return entry,
                .gt => return null,
            }
        }
        return null;
    }

    pub fn entryAt(dictionary: *const Dictionary, ordinal: usize, text: []u8) DictionaryError!TermEntry {
        if (ordinal >= dictionary.term_count) return error.InvalidTerm;
        var c = try dictionary.cursor(ordinal, text);
        return (try c.next()).?;
    }

    /// `entry`'s list, decoded: a cached list pinned for the caller, or a
    /// copy in `allocator`'s memory (a list below `cache_min_postings`, one
    /// that does not fit under the ceiling without evicting a pinned list,
    /// or one another query decoded first). `release` hands it back.
    pub fn list(dictionary: *Dictionary, entry: TermEntry, allocator: std.mem.Allocator) ListLookupError!ListLease {
        const df: usize = entry.document_frequency;
        const coded_at = entry.postings_start;
        if (coded_at > dictionary.coded.len or entry.postings_length > dictionary.coded.len - coded_at or
            entry.postings_length < df or df == 0 or df > dictionary.document_count) return error.InvalidPostingRange;
        const bytes = dictionary.coded[coded_at..][0..entry.postings_length];
        if (df < cache_min_postings) return dictionary.decodeOwned(bytes, df, allocator);
        const cache = &dictionary.cache;
        if (dictionary.cachedList(coded_at)) |lease| return lease;
        var lease = try dictionary.decodeOwned(bytes, df, allocator);
        errdefer lease.release();
        cache.lock(dictionary.io);
        defer cache.unlock(dictionary.io);
        if (cache.map.get(coded_at)) |hit| {
            // Another query decoded the same list first: its copy stays and
            // this query keeps its own.
            _ = hit;
            return lease;
        }
        const units = cacheUnits(df);
        const start = cache.reserve(dictionary.allocator, units) orelse return lease;
        cache.map.ensureUnusedCapacity(dictionary.allocator, 1) catch {
            cache.release(start, units);
            return lease;
        };
        cache.ring.ensureUnusedCapacity(dictionary.allocator, 1) catch {
            cache.release(start, units);
            return lease;
        };
        const at = cache.region.ptr + start * cache_unit_bytes;
        const record: *Cache.Entry = @ptrCast(@alignCast(at));
        const after: [*]Posting = @ptrCast(@alignCast(at + cache_record_bytes));
        const kept = after[0..df];
        @memcpy(kept, lease.items);
        record.* = .{ .key = coded_at, .postings = kept, .pins = if (cache.plant == .no_pin) 0 else 1, .referenced = true };
        cache.map.putAssumeCapacity(coded_at, record);
        cache.ring.appendAssumeCapacity(record);
        cache.bytes += cacheCharge(units);
        lease.release();
        return .{ .items = kept, .pinned = record, .dictionary = dictionary };
    }

    /// The cache's copy of the list that starts at `coded_at`, pinned, or
    /// null when the cache holds none; nothing is decoded or kept.
    pub fn cachedList(dictionary: *Dictionary, coded_at: usize) ?ListLease {
        const cache = &dictionary.cache;
        cache.lock(dictionary.io);
        defer cache.unlock(dictionary.io);
        const hit = cache.map.get(coded_at) orelse return null;
        if (cache.plant != .no_pin) hit.pins += 1;
        hit.referenced = true;
        return .{ .items = hit.postings, .pinned = hit, .dictionary = dictionary };
    }

    fn decodeOwned(dictionary: *const Dictionary, bytes: []const u8, df: usize, allocator: std.mem.Allocator) ListLookupError!ListLease {
        const out = try allocator.alloc(Posting, df);
        errdefer allocator.free(out);
        decodeList(bytes, df, dictionary.document_count, out) catch return error.InvalidPosting;
        return .{ .items = out, .owned = out, .owner = allocator };
    }

    /// Decode `entry`'s list into `out` (at least its df long), for a walk
    /// that reads every list once and keeps none.
    pub fn listInto(dictionary: *const Dictionary, entry: TermEntry, out: []Posting) DictionaryError![]const Posting {
        const df: usize = entry.document_frequency;
        const coded_at = entry.postings_start;
        if (coded_at > dictionary.coded.len or entry.postings_length > dictionary.coded.len - coded_at or
            entry.postings_length < df or df == 0 or df > dictionary.document_count or out.len < df) return error.InvalidPostingRange;
        decodeList(dictionary.coded[coded_at..][0..entry.postings_length], df, dictionary.document_count, out[0..df]) catch return error.InvalidPosting;
        return out[0..df];
    }

    /// Whether `entry`'s list has a posting `wanted` accepts: decoded one
    /// posting at a time up to the first that does, nothing kept (a prefix
    /// `find` asks this of every matching term). The rules of `decodeList`
    /// hold for what is read; the end of the list is checked when the walk
    /// reaches it.
    pub fn anyPosting(
        dictionary: *const Dictionary,
        entry: TermEntry,
        context: anytype,
        comptime wanted: fn (@TypeOf(context), Posting) bool,
    ) DictionaryError!bool {
        const df: usize = entry.document_frequency;
        const coded_at = entry.postings_start;
        if (coded_at > dictionary.coded.len or entry.postings_length > dictionary.coded.len - coded_at or
            entry.postings_length < df or df == 0 or df > dictionary.document_count) return error.InvalidPostingRange;
        const coded = dictionary.coded[coded_at..][0..entry.postings_length];
        var at: usize = 0;
        var previous: u32 = 0;
        for (0..df) |k| {
            const posting = try decodeOne(coded, &at, &previous, k, dictionary.document_count);
            if (wanted(context, posting)) return true;
        }
        if (at != coded.len) return error.InvalidPosting;
        return false;
    }

    /// How many of `entry`'s postings `wanted` accepts, decoded one at a
    /// time and none kept (S6-T69: the scoped status counts each term's
    /// visible documents). `listInto`'s refusals hold, with its errors: the
    /// entry's range, `decodeOne`'s rules for every posting, and no byte of
    /// the list left over.
    pub fn countPostings(
        dictionary: *const Dictionary,
        entry: TermEntry,
        context: anytype,
        comptime wanted: fn (@TypeOf(context), Posting) bool,
    ) DictionaryError!u32 {
        const df: usize = entry.document_frequency;
        const coded_at = entry.postings_start;
        if (coded_at > dictionary.coded.len or entry.postings_length > dictionary.coded.len - coded_at or
            entry.postings_length < df or df == 0 or df > dictionary.document_count) return error.InvalidPostingRange;
        const coded = dictionary.coded[coded_at..][0..entry.postings_length];
        var at: usize = 0;
        var previous: u32 = 0;
        var count: u32 = 0;
        for (0..df) |k| {
            const posting = try decodeOne(coded, &at, &previous, k, dictionary.document_count);
            count += @intFromBool(wanted(context, posting));
        }
        if (at != coded.len) return error.InvalidPosting;
        return count;
    }

    /// The bytes the handle holds for the dictionary now: the table, the
    /// first-term text and the cached lists (a test's and the report's view).
    pub fn residentBytes(dictionary: *Dictionary) usize {
        dictionary.cache.lock(dictionary.io);
        defer dictionary.cache.unlock(dictionary.io);
        return dictionary.blocks.len * @sizeOf(Block) + dictionary.first_text.len + dictionary.cache.bytes;
    }

    /// Test seam (S6-T48 ruling 12): lower the cache's ceiling.
    pub fn setCeilingForTest(dictionary: *Dictionary, bytes: usize) void {
        dictionary.cache.lock(dictionary.io);
        defer dictionary.cache.unlock(dictionary.io);
        dictionary.cache.ceiling = bytes;
    }
};

/// The units a list of `df` postings takes, with its record.
fn cacheUnits(df: usize) usize {
    return (cache_record_bytes + df * @sizeOf(Posting) + cache_unit_bytes - 1) / cache_unit_bytes;
}

fn cacheCharge(units: usize) usize {
    return units * cache_unit_bytes + cache_entry_overhead;
}

/// A handle's cache of decoded lists (S6-T48 rulings 12 and 27). One lock
/// covers the table; a list is decoded outside it. A query pins each cached
/// list it uses for as long as it holds the lease; eviction (a clock over the
/// ring) passes over pinned lists, and a list that cannot be kept without
/// evicting a pinned one is used from the query's own copy, so `bytes` never
/// passes `ceiling`.
///
/// Every kept list, with its record, lies in one region of `ceiling` bytes,
/// taken from the dictionary's allocator at the first list kept and handed out
/// here in units of `cache_unit_bytes`. Small lists share pages (an
/// allocator that maps each block, as a handle's does, would give each its
/// own), a page is charged by the system only when a list is first written
/// there, and `destroy` returns the whole region.
pub const Cache = struct {
    mutex: std.Io.Mutex = .init,
    map: std.AutoHashMapUnmanaged(usize, *Entry) = .empty,
    ring: std.ArrayList(*Entry) = .empty,
    hand: usize = 0,
    bytes: usize = 0,
    ceiling: usize = cache_ceiling_bytes,
    region: []u8 = &.{},
    /// One bit per unit of `region`, set while a list holds it.
    used: []u64 = &.{},
    /// Where the last search for free units ended.
    next_unit: usize = 0,
    /// Test plants (NONE first): each leaves one rule of ruling 12 out.
    plant: Plant = .none,

    pub const Plant = enum { none, no_pin, no_unpin, no_ceiling };

    pub const Entry = struct {
        key: usize,
        postings: []Posting,
        pins: u32,
        referenced: bool,
    };

    const region_alignment: std.mem.Alignment = .fromByteUnits(cache_unit_bytes);

    fn lock(cache: *Cache, io: std.Io) void {
        cache.mutex.lockUncancelable(io);
    }

    fn unlock(cache: *Cache, io: std.Io) void {
        cache.mutex.unlock(io);
    }

    fn unitCount(cache: *const Cache) usize {
        return cache.region.len / cache_unit_bytes;
    }

    fn isUsed(cache: *const Cache, unit: usize) bool {
        return cache.used[unit / 64] >> @as(u6, @intCast(unit % 64)) & 1 != 0;
    }

    fn mark(cache: *Cache, start: usize, count: usize, value: bool) void {
        for (start..start + count) |unit| {
            const bit = @as(u64, 1) << @as(u6, @intCast(unit % 64));
            if (value) cache.used[unit / 64] |= bit else cache.used[unit / 64] &= ~bit;
        }
    }

    /// The first run of `count` free units from `next_unit` on, then from the
    /// start.
    fn findRun(cache: *const Cache, count: usize) ?usize {
        const total = cache.unitCount();
        var from = cache.next_unit;
        var end = total;
        for (0..2) |_| {
            var run: usize = 0;
            var unit = from;
            while (unit < end) {
                if (unit % 64 == 0 and cache.used[unit / 64] == std.math.maxInt(u64)) {
                    run = 0;
                    unit += 64;
                    continue;
                }
                run = if (cache.isUsed(unit)) 0 else run + 1;
                unit += 1;
                if (run == count) return unit - count;
            }
            end = @min(total, from + count);
            from = 0;
        }
        return null;
    }

    /// A run of `count` free units that holds the units just freed at
    /// `start`, if the free units around them are that many.
    fn runAround(cache: *const Cache, start: usize, freed: usize, count: usize) ?usize {
        var first = start;
        while (first > 0 and start - first < count and !cache.isUsed(first - 1)) first -= 1;
        var last = start + freed;
        while (last < cache.unitCount() and last - first < count and !cache.isUsed(last)) last += 1;
        return if (last - first >= count) first else null;
    }

    /// `count` units for one more list, marked used: unpinned lists are
    /// evicted until the units are free in one run and the new charge is
    /// under the ceiling. Null when they cannot be.
    fn reserve(cache: *Cache, allocator: std.mem.Allocator, count: usize) ?usize {
        const charge = cacheCharge(count);
        const no_ceiling = cache.plant == .no_ceiling;
        if (charge > cache.ceiling and !no_ceiling) return null;
        if (cache.region.len == 0) {
            const units = (if (no_ceiling) cache_ceiling_bytes else cache.ceiling) / cache_unit_bytes;
            if (units == 0) return null;
            const used = allocator.alloc(u64, (units + 63) / 64) catch return null;
            @memset(used, 0);
            // The raw call: nothing is written over the region, so its pages
            // are not charged before a list is.
            const region = allocator.rawAlloc(units * cache_unit_bytes, region_alignment, @returnAddress()) orelse {
                allocator.free(used);
                return null;
            };
            cache.used = used;
            cache.region = region[0 .. units * cache_unit_bytes];
        }
        if (count > cache.unitCount()) return null;
        var found = cache.findRun(count);
        var steps: usize = 0;
        while (found == null or (cache.bytes + charge > cache.ceiling and !no_ceiling)) {
            if (cache.ring.items.len == 0 or steps > 2 * cache.ring.items.len + 2) return null;
            steps += 1;
            if (cache.hand >= cache.ring.items.len) cache.hand = 0;
            const candidate = cache.ring.items[cache.hand];
            if (candidate.pins != 0) {
                cache.hand += 1;
                continue;
            }
            if (candidate.referenced) {
                candidate.referenced = false;
                cache.hand += 1;
                continue;
            }
            _ = cache.map.remove(candidate.key);
            _ = cache.ring.swapRemove(cache.hand);
            const at = (@intFromPtr(candidate) - @intFromPtr(cache.region.ptr)) / cache_unit_bytes;
            const units = cacheUnits(candidate.postings.len);
            cache.release(at, units);
            cache.bytes -= cacheCharge(units);
            if (found == null) found = cache.runAround(at, units, count);
        }
        const start = found.?;
        cache.mark(start, count, true);
        cache.next_unit = start + count;
        return start;
    }

    fn release(cache: *Cache, start: usize, count: usize) void {
        cache.mark(start, count, false);
    }

    fn freeRegion(cache: *Cache, allocator: std.mem.Allocator) void {
        if (cache.region.len == 0) return;
        allocator.rawFree(cache.region, region_alignment, @returnAddress());
        allocator.free(cache.used);
        cache.region = &.{};
        cache.used = &.{};
    }
};

/// One list for as long as a reader needs it; `release` after use.
pub const ListLease = struct {
    items: []const Posting,
    owned: []Posting = &.{},
    owner: ?std.mem.Allocator = null,
    pinned: ?*Cache.Entry = null,
    dictionary: ?*Dictionary = null,

    pub fn release(lease: *ListLease) void {
        if (lease.pinned) |entry| {
            const dictionary = lease.dictionary.?;
            const cache = &dictionary.cache;
            if (cache.plant != .no_unpin) {
                cache.lock(dictionary.io);
                defer cache.unlock(dictionary.io);
                entry.pins -= 1;
            }
            lease.pinned = null;
        }
        if (lease.owner) |owner| owner.free(lease.owned);
        lease.owner = null;
        lease.owned = &.{};
        lease.items = &.{};
    }
};

/// A varint of at most five bytes: the one-byte case inline (almost every
/// term's lengths), else `readVarint`.
inline fn varintAt(bytes: []const u8, at: *usize) ?u32 {
    const i = at.*;
    if (i < bytes.len and bytes[i] < 0x80) {
        at.* = i + 1;
        return bytes[i];
    }
    return readVarint(bytes, at);
}

/// The terms of a dictionary in order, each with its text in the cursor's
/// buffer (valid until the next call). `advance` reads one term's fields
/// without building an entry (a scan that rejects most terms by their text
/// builds one for the survivors); `next` is `advance` and `entry`.
pub const TermCursor = struct {
    dictionary: *const Dictionary,
    text: []u8,
    text_len: usize = 0,
    ordinal: usize,
    at: usize = 0,
    coded_at: usize = 0,
    /// The term `advance` last read.
    current: usize = 0,
    current_coded_at: usize = 0,
    document_frequency: u32 = 0,
    coded_length: u32 = 0,
    /// Bytes it shares with the term before it.
    shared: u32 = 0,
    /// Bytes at the start of `text` that are known to be UTF-8 of the walk
    /// (a term's, or, after `skipRun`, its prefix).
    checked: usize = 0,

    pub fn advance(c: *TermCursor) DictionaryError!bool {
        const dictionary = c.dictionary;
        if (c.ordinal >= dictionary.term_count) return false;
        const bytes = dictionary.entries;
        var at = c.at;
        const shared = varintAt(bytes, &at) orelse return error.InvalidTerm;
        const suffix_length = varintAt(bytes, &at) orelse return error.InvalidTerm;
        if (suffix_length == 0 or bytes.len - at < suffix_length) return error.InvalidTerm;
        const suffix = bytes[at..][0..suffix_length];
        at += suffix_length;
        if (c.ordinal % dictionary_block_terms == 0) {
            const first = dictionary.firstText(c.ordinal / dictionary_block_terms);
            if (first.len > c.text.len) return error.InvalidTerm;
            @memcpy(c.text[0..first.len], first);
            c.text_len = first.len;
            c.shared = 0;
            if (!std.unicode.utf8ValidateSlice(c.text[0..first.len])) return error.InvalidTerm;
        } else {
            if (shared > c.text_len or c.text.len - shared < suffix_length) return error.InvalidTerm;
            const to = c.text[shared..][0..suffix_length];
            var high: u8 = 0;
            if (suffix_length <= 16) {
                for (suffix, to) |from, *out| {
                    out.* = from;
                    high |= from;
                }
            } else {
                @memcpy(to, suffix);
                for (to) |byte| high |= byte;
            }
            c.text_len = shared + suffix_length;
            c.shared = shared;
            // S6-T48 ruling 31: the bytes come from the mapping after the
            // open. An ASCII suffix after ASCII needs no look; otherwise the
            // term is checked from the last whole character before the new
            // bytes.
            var from = @min(shared, c.checked);
            if (high >= 0x80 or from != shared or (from > 0 and c.text[from - 1] >= 0x80)) {
                while (from > 0) {
                    from -= 1;
                    if (c.text[from] & 0xC0 != 0x80) break;
                }
                if (!std.unicode.utf8ValidateSlice(c.text[from..c.text_len])) return error.InvalidTerm;
            }
        }
        c.checked = c.text_len;
        const document_frequency = varintAt(bytes, &at) orelse return error.InvalidTerm;
        const coded_length = varintAt(bytes, &at) orelse return error.InvalidTerm;
        if (document_frequency == 0 or coded_length < document_frequency or
            c.coded_at > dictionary.coded.len or coded_length > dictionary.coded.len - c.coded_at) return error.InvalidPostingRange;
        c.at = at;
        c.current = c.ordinal;
        c.current_coded_at = c.coded_at;
        c.document_frequency = document_frequency;
        c.coded_length = coded_length;
        c.coded_at += coded_length;
        c.ordinal += 1;
        return true;
    }

    /// Step over every following term that begins with the current term's
    /// first `length` bytes, without rebuilding them: in a sorted
    /// dictionary they are one run, a term inside a block is in it when it
    /// shares at least `length` bytes with the one before, and every block
    /// but the last whose first term begins with those bytes lies in it
    /// whole. The first `length` bytes of the buffer stay as they are, so
    /// the next `advance` rebuilds the first term after the run.
    pub fn skipRun(c: *TermCursor, length: usize) DictionaryError!void {
        const dictionary = c.dictionary;
        if (length == 0 or length > c.text_len) return;
        const prefix = c.text[0..length];
        const bytes = dictionary.entries;
        while (c.ordinal < dictionary.term_count) {
            const head = c.ordinal % dictionary_block_terms == 0;
            if (head) {
                var block = c.ordinal / dictionary_block_terms;
                if (!std.mem.startsWith(u8, dictionary.firstText(block), prefix)) return;
                // The last block whose first term is in the run: gallop, then halve.
                var step: usize = 1;
                while (block + step < dictionary.blocks.len and std.mem.startsWith(u8, dictionary.firstText(block + step), prefix)) {
                    block += step;
                    step *= 2;
                }
                while (step > 1) {
                    step /= 2;
                    if (block + step < dictionary.blocks.len and std.mem.startsWith(u8, dictionary.firstText(block + step), prefix)) block += step;
                }
                if (block != c.ordinal / dictionary_block_terms) {
                    c.ordinal = block * dictionary_block_terms;
                    c.at = dictionary.blocks[block].entry_at;
                    c.coded_at = dictionary.blocks[block].coded_at;
                }
            }
            var at = c.at;
            const shared = varintAt(bytes, &at) orelse return error.InvalidTerm;
            if (!head and shared < length) return;
            const suffix_length = varintAt(bytes, &at) orelse return error.InvalidTerm;
            if (suffix_length == 0 or bytes.len - at < suffix_length) return error.InvalidTerm;
            at += suffix_length;
            const document_frequency = varintAt(bytes, &at) orelse return error.InvalidTerm;
            const coded_length = varintAt(bytes, &at) orelse return error.InvalidTerm;
            if (document_frequency == 0 or coded_length < document_frequency or
                c.coded_at > dictionary.coded.len or coded_length > dictionary.coded.len - c.coded_at) return error.InvalidPostingRange;
            if (!head) {
                if (shared > c.text_len or c.text.len - shared < suffix_length) return error.InvalidTerm;
                c.text_len = shared + suffix_length;
            } else {
                const first = dictionary.firstText(c.ordinal / dictionary_block_terms);
                if (first.len > c.text.len) return error.InvalidTerm;
                c.text_len = first.len;
            }
            c.at = at;
            c.coded_at += coded_length;
            c.ordinal += 1;
            c.checked = length;
        }
    }

    pub fn term(c: *const TermCursor) []const u8 {
        return c.text[0..c.text_len];
    }

    pub fn entry(c: *const TermCursor) TermEntry {
        return .{
            .term = c.text[0..c.text_len],
            .document_frequency = c.document_frequency,
            .ordinal = @intCast(c.current),
            .postings_start = c.current_coded_at,
            .postings_length = c.coded_length,
        };
    }

    pub fn next(c: *TermCursor) DictionaryError!?TermEntry {
        if (!try c.advance()) return null;
        return c.entry();
    }
};

pub const BuildError = error{
    DocumentCountOverflow,
    DocumentLengthOverflow,
    DocumentLengthCapacityTooSmall,
    TermCapacityTooSmall,
    PostingCapacityTooSmall,
    FillCapacityTooSmall,
    PostingCountOverflow,
};

pub const QueryError = error{ScoreCapacityTooSmall} || ListLookupError;

/// Build an allocation-free inverted index whose term slices borrow document
/// text. Terms are kept in first-seen order for now; a persistent dictionary
/// can sort or encode them without changing postings score behavior.
pub fn build(
    documents: []const hybrid.Document,
    term_output: []TermEntry,
    posting_output: []Posting,
    document_length_output: []u32,
    posting_fill_output: []usize,
) BuildError!Index {
    if (documents.len > std.math.maxInt(u32)) return error.DocumentCountOverflow;
    if (document_length_output.len < documents.len) return error.DocumentLengthCapacityTooSmall;

    var term_count: usize = 0;
    var total_document_length: usize = 0;
    for (documents, 0..) |document, document_index| {
        const document_length = analysis.tokenCount(document.text);
        if (document_length > std.math.maxInt(u32)) return error.DocumentLengthOverflow;
        document_length_output[document_index] = @intCast(document_length);
        total_document_length = std.math.add(usize, total_document_length, document_length) catch
            return error.DocumentLengthOverflow;

        var tokens = analysis.TokenIterator.init(document.text);
        while (tokens.next()) |token| {
            if (!analysis.isFirstOccurrence(document.text, token)) continue;
            const term_index = findTerm(term_output[0..term_count], token.bytes) orelse add: {
                if (term_count >= term_output.len) return error.TermCapacityTooSmall;
                term_output[term_count] = .{
                    .term = token.bytes,
                    .document_frequency = 0,
                    .postings_start = 0,
                    .postings_length = 0,
                };
                term_count += 1;
                break :add term_count - 1;
            };
            term_output[term_index].document_frequency += 1;
        }
    }

    if (posting_fill_output.len < term_count) return error.FillCapacityTooSmall;
    var posting_count: usize = 0;
    for (term_output[0..term_count], 0..) |*entry, term_index| {
        entry.postings_start = posting_count;
        entry.postings_length = entry.document_frequency;
        posting_count = std.math.add(usize, posting_count, entry.postings_length) catch
            return error.PostingCountOverflow;
        posting_fill_output[term_index] = 0;
    }
    if (posting_output.len < posting_count) return error.PostingCapacityTooSmall;

    for (documents, 0..) |document, document_index| {
        var tokens = analysis.TokenIterator.init(document.text);
        while (tokens.next()) |token| {
            if (!analysis.isFirstOccurrence(document.text, token)) continue;
            const term_index = findTerm(term_output[0..term_count], token.bytes).?;
            const entry = term_output[term_index];
            const posting_index = entry.postings_start + posting_fill_output[term_index];
            const frequency = analysis.termFrequency(document.text, token.bytes);
            posting_output[posting_index] = .{
                .document_index = @intCast(document_index),
                .term_frequency = @intCast(frequency),
            };
            posting_fill_output[term_index] += 1;
        }
    }

    const average_document_length = if (documents.len == 0)
        0
    else
        @as(f32, @floatFromInt(total_document_length)) / @as(f32, @floatFromInt(documents.len));
    return .{
        .terms = term_output[0..term_count],
        .postings = posting_output[0..posting_count],
        .document_lengths = document_length_output[0..documents.len],
        .average_document_length = average_document_length,
    };
}

/// Score only documents present in postings for unique query terms.
pub fn scoreQuery(
    index: Index,
    query: []const u8,
    score_output: []f32,
    parameters: scoring.Bm25Parameters,
) QueryError![]f32 {
    if (score_output.len < index.document_lengths.len) return error.ScoreCapacityTooSmall;
    const scores = score_output[0..index.document_lengths.len];
    @memset(scores, 0);

    // The dense reference path: an encoded dictionary is read through the
    // page allocator (nothing on a handle's query path uses this).
    const text = try index.allocTermBuffer(std.heap.page_allocator);
    defer std.heap.page_allocator.free(text);
    var query_tokens = analysis.TokenIterator.init(query);
    while (query_tokens.next()) |query_token| {
        if (!analysis.isFirstOccurrence(query, query_token)) continue;
        const entry = (try index.lookupFolded(query_token.bytes, text)) orelse continue;
        var lease = try index.listOf(entry, std.heap.page_allocator);
        defer lease.release();
        for (lease.items) |posting| {
            const document_index: usize = posting.document_index;
            scores[document_index] += scoring.bm25Contribution(
                @floatFromInt(posting.term_frequency),
                @floatFromInt(index.document_lengths[document_index]),
                index.average_document_length,
                entry.document_frequency,
                @intCast(index.document_lengths.len),
                parameters,
            );
        }
    }
    return scores;
}

/// The dictionary entries of a query's unique terms, in first-occurrence
/// order -- exactly the terms (and the order) `scoreQuery` accumulates over.
/// Caller frees the slice.
pub fn resolveQuery(allocator: std.mem.Allocator, index: Index, query: []const u8) ListLookupError![]TermEntry {
    return resolveQueryTraced(allocator, index, query, null, true);
}

/// `resolveQuery` that also records, in `trace` (S2-T4), how many unique terms
/// the query analysed to and which of them were not found in the files the
/// query may search: not in the dictionary, or only in chunks outside the
/// trace's path prefix and label scope. They are recorded as the analysed
/// (lowercased) query term, in query order. `lookup == false` still counts the
/// terms but skips the dictionary (vector mode never uses the result).
pub fn resolveQueryTraced(
    allocator: std.mem.Allocator,
    index: Index,
    query: []const u8,
    trace: ?*hybrid.Trace,
    lookup: bool,
) ListLookupError![]TermEntry {
    var resolved = std.ArrayList(TermEntry).empty;
    errdefer resolved.deinit(allocator);
    const text = try index.allocTermBuffer(allocator);
    defer allocator.free(text);
    var query_tokens = analysis.TokenIterator.init(query);
    while (query_tokens.next()) |query_token| {
        if (!analysis.isFirstOccurrence(query, query_token)) continue;
        if (trace) |t| t.unique_terms += 1;
        if (!lookup) continue;
        var entry = (try index.lookupFolded(query_token.bytes, text)) orelse {
            if (trace) |t| try noteUnmatched(t, query_token.bytes, true);
            continue;
        };
        // An encoded entry's text is the lookup buffer's: the query's own
        // token (the same word, ignoring case) outlives the resolved list.
        if (index.dictionary != null) entry.term = query_token.bytes;
        if (trace) |t| {
            if (!try hasInScopePosting(index, entry, t)) try noteUnmatched(t, query_token.bytes, true);
        }
        try resolved.append(allocator, entry);
    }
    return resolved.toOwnedSlice(allocator);
}

/// S6-T91: whether a chunk in scope is in a word's list, by where the list
/// starts, as one call's groups found it (`fuzzy.Context.known`), so that the
/// same call's unmatched-word check need not read the list again. It holds
/// for that call's scope only and is freed with the call.
///
/// Answers are kept for an encoded dictionary only: its open refuses a list
/// of no bytes and its lists lie end to end, so where a list starts is one
/// word's alone. A decoded dictionary keeps none: two of its words' lists
/// may start at the same place.
pub const ScopeAnswers = std.AutoHashMapUnmanaged(usize, bool);

/// Record `term` (copied, lowercased when `lower`) as unmatched in `trace`.
pub fn noteUnmatched(trace: *hybrid.Trace, term: []const u8, lower: bool) std.mem.Allocator.Error!void {
    const copy = try trace.allocator.dupe(u8, term);
    if (lower) for (copy) |*byte| {
        byte.* = std.ascii.toLower(byte.*);
    };
    try trace.unmatched.append(trace.allocator, .{ .term = copy });
}

/// Whether `entry` occurs in any chunk inside `trace`'s path prefix, root
/// mask and label scope. Stops at the first such chunk, so an unscoped query
/// reads one posting per term.
///
/// S6-T90: an encoded dictionary's list is not decoded whole for this. A list
/// the cache already holds is read from there; any other is read from its
/// bytes a posting at a time up to the first chunk in scope, and nothing is
/// kept (`Dictionary.anyPosting`, with `listOf`'s errors for what is read).
pub fn hasInScopePosting(index: Index, entry: TermEntry, trace: *const hybrid.Trace) ListLookupError!bool {
    const dictionary = index.dictionary orelse
        return anyInScope(trace, index.postings[entry.postings_start .. entry.postings_start + entry.postings_length]);
    if (dictionary.cachedList(entry.postings_start)) |found| {
        var lease = found;
        defer lease.release();
        return anyInScope(trace, lease.items);
    }
    return dictionary.anyPosting(entry, trace, postingInScope);
}

fn anyInScope(trace: *const hybrid.Trace, list: []const Posting) bool {
    for (list) |posting| if (postingInScope(trace, posting)) return true;
    return false;
}

fn postingInScope(trace: *const hybrid.Trace, posting: Posting) bool {
    if (trace.scope_roots) |mask| if (!mask.allows(posting.document_index)) return false; // S3-T3
    const document = trace.scope_documents[posting.document_index];
    return hybrid.matchesPath(document.path, trace.scope_prefix) and
        hybrid.isAuthorized(document.required_labels, trace.scope_labels);
}

/// Sparse BM25 scoring of a resolved query: yields only the chunks that
/// contain at least one query term, in ascending `document_index`, with the
/// per-term contributions summed in query-term order -- the same additions in
/// the same order as `scoreQuery`, so every score is bit-identical to the
/// dense array's entry. Needs each term's postings to be strictly ascending by
/// document (the segment decoder rejects anything else) and keeps no
/// per-chunk state: only one cursor per query term.
/// S5-T3 (`fuzzy.zig`): which of a `SparseScorer`'s terms are the members
/// of a typed term's group. A group's members are adjacent in `terms`; in a
/// chunk the group adds its best member's `weight` x BM25 (at the group's
/// one df, in `document_frequencies`), never their sum.
pub const Grouping = struct {
    pub const plain = std.math.maxInt(u32);
    /// Per term: its group, or `plain`.
    group_of: []const u32,
    weights: []const f32,
};

pub const SparseScorer = struct {
    index: Index,
    terms: []const TermEntry,
    cursors: []usize,
    /// S6-T90: prepared by `init` from the collection it is given (S3-T3: the
    /// caller's visible scope, `scope.zig`): the shared part, and each term's
    /// rarity in `terms` order.
    shared: scoring.Bm25Shared,
    rarities: []const f32,
    /// S5-T3: the fuzzy-v1 groups among `terms`; null scores every term as
    /// before (the code path of before S5-T3).
    grouping: ?Grouping = null,
    /// S6-T48: each term's decoded list, in `terms` order (`Gathered`),
    /// when the index's dictionary is encoded; null reads `index.postings`.
    lists: ?[]const []const Posting = null,

    /// `cursors` and `rarities` must hold `terms.len` entries. `collection`
    /// (null: the whole index) and `document_frequencies` (null: the
    /// dictionary's, else one a term) are the visible scope's.
    pub fn init(
        index: Index,
        terms: []const TermEntry,
        cursors: []usize,
        rarities: []f32,
        parameters: scoring.Bm25Parameters,
        collection: ?scoring.CollectionStatistics,
        document_frequencies: ?[]const u32,
    ) SparseScorer {
        std.debug.assert(cursors.len >= terms.len);
        std.debug.assert(rarities.len >= terms.len);
        @memset(cursors[0..terms.len], 0);
        const visible = collection orelse scoring.CollectionStatistics{
            .document_count = @intCast(index.document_lengths.len),
            .average_document_length = index.average_document_length,
        };
        for (terms, rarities[0..terms.len], 0..) |entry, *value, term_index| {
            const frequency = if (document_frequencies) |frequencies| frequencies[term_index] else entry.document_frequency;
            value.* = scoring.rarity(frequency, visible.document_count);
        }
        return .{
            .index = index,
            .terms = terms,
            .cursors = cursors[0..terms.len],
            .shared = .init(visible.average_document_length, visible.document_count, parameters),
            .rarities = rarities[0..terms.len],
        };
    }

    fn contribution(scorer: *const SparseScorer, term_index: usize, posting: Posting) f32 {
        return scorer.shared.contribution(
            scorer.rarities[term_index],
            @floatFromInt(posting.term_frequency),
            @floatFromInt(scorer.index.document_lengths[posting.document_index]),
        );
    }

    fn postingsOf(scorer: *const SparseScorer, term_index: usize, entry: TermEntry) []const Posting {
        if (scorer.lists) |lists| return lists[term_index];
        return scorer.index.postings[entry.postings_start .. entry.postings_start + entry.postings_length];
    }

    pub fn next(scorer: *SparseScorer) ?hybrid.LexicalMatch {
        var smallest: ?u32 = null;
        for (scorer.terms, scorer.cursors, 0..) |entry, cursor, term_index| {
            const list = scorer.postingsOf(term_index, entry);
            if (cursor >= list.len) continue;
            const candidate = list[cursor].document_index;
            if (smallest == null or candidate < smallest.?) smallest = candidate;
        }
        const document_index = smallest orelse return null;
        if (scorer.grouping) |grouping| return .{ .document_index = document_index, .score = scorer.groupedAt(grouping, document_index, true) };
        var score: f32 = 0;
        for (scorer.terms, scorer.cursors, 0..) |entry, *cursor, term_index| {
            const list = scorer.postingsOf(term_index, entry);
            if (cursor.* >= list.len or list[cursor.*].document_index != document_index) continue;
            score += scorer.contribution(term_index, list[cursor.*]);
            cursor.* += 1;
        }
        return .{ .document_index = document_index, .score = score };
    }

    /// The grouped score of `document_index`: plain terms summed in order,
    /// each group's best weighted member added where the group ends. With
    /// `advance`, the cursors at `document_index` move on (`next`);
    /// otherwise each list is searched (`scoreOf`).
    fn groupedAt(scorer: *SparseScorer, grouping: Grouping, document_index: u32, comptime advance: bool) f32 {
        var score: f32 = 0;
        var best: ?f32 = null;
        for (scorer.terms, 0..) |entry, term_index| {
            const group = grouping.group_of[term_index];
            if (best != null and (group == Grouping.plain or group != grouping.group_of[term_index - 1])) {
                score += best.?;
                best = null;
            }
            const list = scorer.postingsOf(term_index, entry);
            const at: usize = if (advance) scorer.cursors[term_index] else lowerPosting(list, document_index);
            if (at >= list.len or list[at].document_index != document_index) continue;
            if (advance) scorer.cursors[term_index] += 1;
            const part = scorer.contribution(term_index, list[at]);
            if (group == Grouping.plain) {
                score += part;
            } else {
                const weighted = grouping.weights[term_index] * part;
                if (best == null or weighted > best.?) best = weighted;
            }
        }
        if (best) |b| score += b;
        return score;
    }

    fn lowerPosting(list: []const Posting, document_index: usize) usize {
        var low: usize = 0;
        var high: usize = list.len;
        while (low < high) {
            const middle = low + (high - low) / 2;
            if (list[middle].document_index < document_index) low = middle + 1 else high = middle;
        }
        return low;
    }

    /// The score `next` yields for `document_index` (0 when no query term
    /// occurs in it), found by binary search; same summation order.
    pub fn scoreOf(scorer: *const SparseScorer, document_index: usize) f32 {
        if (scorer.grouping) |grouping| return @constCast(scorer).groupedAt(grouping, @intCast(document_index), false);
        var score: f32 = 0;
        for (scorer.terms, 0..) |entry, term_index| {
            const list = scorer.postingsOf(term_index, entry);
            var low: usize = 0;
            var high: usize = list.len;
            while (low < high) {
                const middle = low + (high - low) / 2;
                if (list[middle].document_index < document_index) low = middle + 1 else high = middle;
            }
            if (low < list.len and list[low].document_index == document_index) {
                score += scorer.contribution(term_index, list[low]);
            }
        }
        return score;
    }
};

/// S6-T48: the lists of a query's resolved terms, held for the query's run
/// (pinned in the cache, or decoded into `allocator`'s memory): what the
/// scorer reads when the dictionary is encoded. `deinit` after the query.
pub const Gathered = struct {
    allocator: std.mem.Allocator,
    lists: [][]const Posting,
    leases: []ListLease,

    pub fn init(allocator: std.mem.Allocator, index: Index, terms: []const TermEntry) ListLookupError!Gathered {
        const lists = try allocator.alloc([]const Posting, terms.len);
        errdefer allocator.free(lists);
        const leases = try allocator.alloc(ListLease, terms.len);
        errdefer allocator.free(leases);
        var done: usize = 0;
        errdefer for (leases[0..done]) |*lease| lease.release();
        for (terms, lists, leases) |entry, *list, *lease| {
            lease.* = try index.listOf(entry, allocator);
            list.* = lease.items;
            done += 1;
        }
        return .{ .allocator = allocator, .lists = lists, .leases = leases };
    }

    pub fn deinit(gathered: *Gathered) void {
        for (gathered.leases) |*lease| lease.release();
        gathered.allocator.free(gathered.leases);
        gathered.allocator.free(gathered.lists);
    }
};

pub fn findTerm(terms: []const TermEntry, term: []const u8) ?usize {
    for (terms, 0..) |entry, index| {
        if (analysis.eqlCaseFoldAscii(entry.term, term)) return index;
    }
    return null;
}

test "postings store document and term frequencies" {
    const documents = [_]hybrid.Document{
        .{ .id = "one", .text = "zig search zig" },
        .{ .id = "two", .text = "search platform" },
    };
    var terms: [8]TermEntry = undefined;
    var posting_storage: [8]Posting = undefined;
    var lengths: [documents.len]u32 = undefined;
    var fills: [8]usize = undefined;
    const index = try build(&documents, &terms, &posting_storage, &lengths, &fills);

    try std.testing.expectEqual(@as(usize, 3), index.terms.len);
    const zig_entry = index.terms[findTerm(index.terms, "ZIG").?];
    try std.testing.expectEqual(@as(u32, 1), zig_entry.document_frequency);
    try std.testing.expectEqual(@as(usize, 1), zig_entry.postings_length);
    const zig_posting = index.postings[zig_entry.postings_start];
    try std.testing.expectEqual(@as(u32, 0), zig_posting.document_index);
    try std.testing.expectEqual(@as(u32, 2), zig_posting.term_frequency);
}

test "postings BM25 matches the scan oracle" {
    const documents = [_]hybrid.Document{
        .{ .id = "engine", .text = "postings postings store identifiers for lexical retrieval" },
        .{ .id = "orchard", .text = "apples and pears grow here" },
        .{ .id = "other", .text = "retrieval finds useful evidence" },
    };
    var terms: [24]TermEntry = undefined;
    var posting_storage: [32]Posting = undefined;
    var lengths: [documents.len]u32 = undefined;
    var fills: [24]usize = undefined;
    const index = try build(&documents, &terms, &posting_storage, &lengths, &fills);
    var posting_scores_storage: [documents.len]f32 = undefined;
    const posting_scores = try scoreQuery(index, "postings retrieval", &posting_scores_storage, .{});

    var scan_workspace: [documents.len]hybrid.Result = undefined;
    const scan_results = try hybrid.search("postings retrieval", &.{}, &documents, &scan_workspace, .{});
    var scan_scores: [documents.len]f32 = @splat(0);
    for (scan_results) |result| scan_scores[result.document_index] = result.lexical_score;
    for (posting_scores, scan_scores) |posting_score, scan_score| {
        try std.testing.expectApproxEqAbs(scan_score, posting_score, 0.000001);
    }
}

test "postings scores preserve full hybrid ordering" {
    const documents = [_]hybrid.Document{
        .{ .id = "both", .text = "hybrid retrieval combines ranks", .vector = &.{ 0.8, 0.2 } },
        .{ .id = "lexical", .text = "hybrid hybrid exact", .vector = &.{ 0, 1 } },
        .{ .id = "semantic", .text = "meaning based result", .vector = &.{ 1, 0 } },
    };
    var terms: [24]TermEntry = undefined;
    var posting_storage: [32]Posting = undefined;
    var lengths: [documents.len]u32 = undefined;
    var fills: [24]usize = undefined;
    const index = try build(&documents, &terms, &posting_storage, &lengths, &fills);
    var scores_storage: [documents.len]f32 = undefined;
    const lexical_scores = try scoreQuery(index, "hybrid", &scores_storage, .{});

    var scan_workspace: [documents.len]hybrid.Result = undefined;
    const scan_results = try hybrid.search("hybrid", &.{ 1, 0 }, &documents, &scan_workspace, .{});
    var postings_workspace: [documents.len]hybrid.Result = undefined;
    const postings_results = try hybrid.searchWithLexicalScores(&.{ 1, 0 }, &documents, lexical_scores, &postings_workspace, .{});

    try std.testing.expectEqual(scan_results.len, postings_results.len);
    for (scan_results, postings_results) |scan_result, postings_result| {
        try std.testing.expectEqualStrings(scan_result.document_id, postings_result.document_id);
        try std.testing.expectEqual(scan_result.lexical_rank, postings_result.lexical_rank);
        try std.testing.expectEqual(scan_result.semantic_rank, postings_result.semantic_rank);
        try std.testing.expectApproxEqAbs(scan_result.fused_score, postings_result.fused_score, 0.000001);
    }
}

test "postings build reports caller capacity errors" {
    const documents = [_]hybrid.Document{.{ .id = "one", .text = "one two" }};
    var no_terms: [0]TermEntry = .{};
    var postings_storage: [2]Posting = undefined;
    var lengths: [1]u32 = undefined;
    var fills: [2]usize = undefined;
    try std.testing.expectError(error.TermCapacityTooSmall, build(&documents, &no_terms, &postings_storage, &lengths, &fills));

    var terms: [2]TermEntry = undefined;
    var no_postings: [0]Posting = .{};
    try std.testing.expectError(error.PostingCapacityTooSmall, build(&documents, &terms, &no_postings, &lengths, &fills));

    var no_lengths: [0]u32 = .{};
    try std.testing.expectError(error.DocumentLengthCapacityTooSmall, build(&documents, &terms, &postings_storage, &no_lengths, &fills));
}

test "decoded segment can rebuild postings and preserve hybrid results" {
    const source_documents = [_]hybrid.Document{
        .{ .id = "both", .text = "hybrid retrieval combines ranks", .vector = &.{ 0.8, 0.2 } },
        .{ .id = "lexical", .text = "hybrid hybrid exact", .vector = &.{ 0, 1 } },
        .{ .id = "semantic", .text = "meaning based result", .vector = &.{ 1, 0 } },
    };
    var scan_workspace: [source_documents.len]hybrid.Result = undefined;
    const expected = try hybrid.search("hybrid", &.{ 1, 0 }, &source_documents, &scan_workspace, .{});

    var encoded_storage: [512]u8 = undefined;
    const encoded = try segment.encode(&source_documents, &encoded_storage);
    var decoded_storage: [source_documents.len]hybrid.Document = undefined;
    var vector_storage: [source_documents.len * 2]f32 = undefined;
    const documents = try segment.decode(encoded, &decoded_storage, &vector_storage);

    var terms: [24]TermEntry = undefined;
    var posting_storage: [32]Posting = undefined;
    var lengths: [source_documents.len]u32 = undefined;
    var fills: [24]usize = undefined;
    const index = try build(documents, &terms, &posting_storage, &lengths, &fills);
    var score_storage: [source_documents.len]f32 = undefined;
    const scores = try scoreQuery(index, "hybrid", &score_storage, .{});
    var result_workspace: [source_documents.len]hybrid.Result = undefined;
    const actual = try hybrid.searchWithLexicalScores(&.{ 1, 0 }, documents, scores, &result_workspace, .{});

    try std.testing.expectEqual(expected.len, actual.len);
    for (expected, actual) |expected_result, actual_result| {
        try std.testing.expectEqualStrings(expected_result.document_id, actual_result.document_id);
        try std.testing.expectEqual(expected_result.lexical_rank, actual_result.lexical_rank);
        try std.testing.expectEqual(expected_result.semantic_rank, actual_result.semantic_rank);
        try std.testing.expectApproxEqAbs(expected_result.fused_score, actual_result.fused_score, 0.000001);
    }
}

/// `index` with section 5 in `coding` (the same spans, each document's
/// table transcoded); `index` itself when it already is. For writers of an
/// older format (`HYBLEX02`, `HYBLEX03`: tests and fixtures) and for the
/// tests that compare codings. Owned by `allocator`.
pub fn withOffsetsCoding(allocator: std.mem.Allocator, index: Index, coding: OffsetsCoding) std.mem.Allocator.Error!Index {
    const sections = index.positions orelse return index;
    if (sections.coding == coding) return index;
    var list = std.ArrayList(u8).empty;
    var at: usize = 0;
    for (index.document_lengths) |length| {
        const spans = try allocator.alloc(TokenSpan, length);
        defer allocator.free(spans);
        try appendOffsetsTable(&list, allocator, coding, readOffsetsTable(sections, at, spans));
        at = skipOffsetsTable(sections, at, length);
    }
    var out = index;
    out.positions = .{ .positions = sections.positions, .offsets = try list.toOwnedSlice(allocator), .coding = coding };
    return out;
}
