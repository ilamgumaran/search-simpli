const checksum = @import("checksum.zig");
const postings = @import("postings.zig");
const std = @import("std");

pub const magic = "HYBLEX01";
pub const version: u16 = 1;
pub const header_length: usize = 64;
/// S3-T2 (`docs/lexical-segment-format-v2.md`): `HYBLEX02` adds sections 4
/// (token ordinals) and 5 (token offsets), sorts the dictionary by term
/// bytes and grows the header to 80 bytes (two section lengths before the
/// checksum). `encode` writes v2 exactly when the index carries positions.
pub const magic_v2 = "HYBLEX02";
pub const version_v2: u16 = 2;
pub const header_length_v2: usize = 80;
/// S6-T4 (`docs/lexical-segment-format-v3.md`): `HYBLEX03`, what the folder
/// writers publish. Varint document lengths, a front-coded dictionary
/// (shared prefix, suffix, df, the term's coded postings length), postings
/// as `(gap << 1) | (tf == 1)` varints with a tf varint when tf > 1;
/// sections 4 and 5 byte for byte `HYBLEX02`'s. 88-byte header: v2's 80
/// with the decoded term text length before the checksum. Decoded whole at
/// open into the same arrays as v1 and v2 (the S6-T4 ruling on Phase 1).
pub const magic_v3 = "HYBLEX03";
pub const version_v3: u16 = 3;
pub const header_length_v3: usize = 88;
/// v3 flags bit 1: sections 4 and 5 present (the content section).
pub const flag_positions_v3: u16 = 2;
/// v3: the longest shared prefix a dictionary entry records. A writer caps
/// longer common prefixes here (the suffix carries the rest); a reader
/// refuses more. It bounds the decoded term text by the section's size.
pub const max_shared_v3: usize = 255;
/// S6-T8 (`docs/lexical-segment-format-v4.md`): `HYBLEX04`, the content
/// section every folder writer publishes: v3's header and sections 1-4, with
/// section 5 at one byte per token (`postings.OffsetsCoding.one_byte`).
/// Flags exactly bits 0 and 1: a v4 section always carries sections 4 and 5.
pub const magic_v4 = "HYBLEX04";
pub const version_v4: u16 = 4;
const term_record_length: usize = 24;
const posting_record_length: usize = 8;

pub const EncodeError = error{
    BufferTooSmall,
    CountOverflow,
    FieldTooLarge,
    SizeOverflow,
    InvalidAverageDocumentLength,
    InvalidTerm,
    DuplicateTerm,
    InvalidPostingRange,
    DocumentFrequencyMismatch,
    InvalidPosting,
    /// v2: the dictionary is not strictly sorted by bytes, the term ranges are
    /// not contiguous in dictionary order, or sections 4/5 break a rule.
    UnsortedTerms,
    InvalidPositions,
    // S1-T3 (docs/tasks/S1-T3.md criterion 4): `validateIndex`'s duplicate-term
    // check now uses a hash set (page allocator, scoped to that one check)
    // instead of an O(terms^2) linear scan, so it can now fail with
    // OutOfMemory like any other allocating operation.
    OutOfMemory,
};

pub const DecodeError = postings.OffsetsError || error{
    BadMagic,
    UnsupportedVersion,
    UnsupportedFlags,
    Truncated,
    ChecksumMismatch,
    TrailingData,
    InvalidSectionLength,
    InvalidAverageDocumentLength,
    TermCapacityTooSmall,
    PostingCapacityTooSmall,
    DocumentLengthCapacityTooSmall,
    InvalidTerm,
    DuplicateTerm,
    InvalidPostingRange,
    DocumentFrequencyMismatch,
    InvalidPosting,
    UnsortedTerms,
    InvalidPositions,
    SizeOverflow,
    // S1-T3 (docs/tasks/S1-T3.md criterion 4): see EncodeError.OutOfMemory
    // above -- `decode`'s duplicate-term check was the same O(terms^2)
    // linear scan, on the hot path of every snapshot open, not just every
    // publish.
    OutOfMemory,
};

pub const Header = struct {
    version: u16 = version,
    document_count: usize,
    term_count: usize,
    posting_count: usize,
    average_document_length: f32,
    document_lengths_bytes: usize,
    dictionary_bytes: usize,
    postings_bytes: usize,
    positions_bytes: usize = 0,
    offsets_bytes: usize = 0,
    checksum: u64,
    /// S4-T1: header flags bit 0 (`checksum.flag_xxh3`).
    checksum_kind: checksum.Kind = .fnv1a64,
    /// v3: flags bit 1.
    positions_flag: bool = false,
    /// v3: the decoded dictionary's term bytes.
    term_text_bytes: usize = 0,

    pub fn hasPositions(header: Header) bool {
        return header.version == version_v2 or header.version == version_v4 or (header.version == version_v3 and header.positions_flag);
    }

    pub fn length(header: Header) usize {
        return headerLength(header.version);
    }
};

/// The section's length for `index`, after `validateIndex` (once).
pub fn encodedLength(index: postings.Index) EncodeError!usize {
    try validateIndex(index);
    return (try sizes(index)).total;
}

/// `encodeAllocMarked` and `validateIndexMarked` without marks.
pub const NoMarks = struct {
    pub fn mark(_: NoMarks, comptime _: []const u8) void {}
};

/// Write `index` as `HYBLEX01`, or as `HYBLEX02` when it carries positions
/// (its dictionary must then be sorted, its term ranges contiguous in
/// dictionary order and sections 4/5 valid: `validateIndex` checks), into
/// `output`. S4-T12 ruling 2: `validateIndex` runs once, here, not again
/// through `encodedLength`; an invalid index is refused before any byte is
/// written.
pub fn encode(index: postings.Index, output: []u8) EncodeError![]u8 {
    try validateIndex(index);
    const sized = try sizes(index);
    if (output.len < sized.total) return error.BufferTooSmall;
    return writeSized(index, sized, output);
}

/// S4-T12 ruling 2: `encode` into a buffer of exactly the section's length
/// from `allocator` (the returned slice is the whole allocation), with one
/// `validateIndex`: the writers' call (`apply`, `filename_field.build`,
/// `importer`), instead of `encodedLength` then `encode`, which validated
/// the index twice.
pub fn encodeAlloc(allocator: std.mem.Allocator, index: postings.Index) EncodeError![]u8 {
    return encodeAllocMarked(allocator, index, NoMarks{});
}

/// `encodeAlloc`, calling `marks.mark(name)` after each pass of
/// `validateIndex` (S4-T12 ruling 1: the writer's stage profile).
pub fn encodeAllocMarked(allocator: std.mem.Allocator, index: postings.Index, marks: anytype) EncodeError![]u8 {
    try validateIndexMarked(index, marks);
    const sized = try sizes(index);
    return writeSized(index, sized, try allocator.alloc(u8, sized.total));
}

/// The byte counts of the sections `writeSized` writes and their total,
/// with checked arithmetic; no validation (the callers run it first).
const Sizes = struct {
    document_lengths: usize,
    dictionary: usize,
    postings: usize,
    total: usize,
};

fn sizes(index: postings.Index) EncodeError!Sizes {
    // `HYBLEX02` holds section 5 only in v2's coding (S6-T8).
    if (index.positions) |sections| if (sections.coding != .pairs) return error.InvalidPositions;
    var dictionary_bytes: usize = 0;
    for (index.terms) |entry| {
        dictionary_bytes = try checkedAdd(dictionary_bytes, term_record_length);
        dictionary_bytes = try checkedAdd(dictionary_bytes, entry.term.len);
    }
    const document_lengths_bytes = try checkedMultiply(index.document_lengths.len, @sizeOf(u32));
    const postings_bytes = try checkedMultiply(index.postings.len, posting_record_length);
    var length = if (index.positions == null) header_length else header_length_v2;
    length = try checkedAdd(length, document_lengths_bytes);
    length = try checkedAdd(length, dictionary_bytes);
    length = try checkedAdd(length, postings_bytes);
    if (index.positions) |sections| {
        length = try checkedAdd(length, sections.positions.len);
        length = try checkedAdd(length, sections.offsets.len);
    }
    return .{ .document_lengths = document_lengths_bytes, .dictionary = dictionary_bytes, .postings = postings_bytes, .total = length };
}

/// The section's bytes for a validated `index` into `output`, at least
/// `sized.total` long (`sizes(index)`).
fn writeSized(index: postings.Index, sized: Sizes, output: []u8) []u8 {
    const required = sized.total;
    const v2 = index.positions != null;
    const fixed_length = if (v2) header_length_v2 else header_length;
    const dictionary_bytes = sized.dictionary;
    const document_lengths_bytes = sized.document_lengths;
    const postings_bytes = sized.postings;

    @memcpy(output[0..magic.len], if (v2) magic_v2 else magic);
    var header_offset: usize = magic.len;
    writeU16(output, &header_offset, if (v2) version_v2 else version);
    // Flags: bit 0 (S4-T1) = XXH3-64 checksum, set on `HYBLEX02` (the
    // folder writers); `HYBLEX01` (`import-json`) stays FNV-1a, flags zero.
    const kind: checksum.Kind = if (v2) .xxh3_64 else .fnv1a64;
    writeU16(output, &header_offset, checksum.flagsOf(kind));
    writeU32(output, &header_offset, @intCast(index.document_lengths.len));
    writeU32(output, &header_offset, @intCast(index.terms.len));
    writeU64(output, &header_offset, @intCast(index.postings.len));
    writeU32(output, &header_offset, @bitCast(index.average_document_length));
    writeU64(output, &header_offset, @intCast(document_lengths_bytes));
    writeU64(output, &header_offset, @intCast(dictionary_bytes));
    writeU64(output, &header_offset, @intCast(postings_bytes));
    if (index.positions) |sections| {
        writeU64(output, &header_offset, @intCast(sections.positions.len));
        writeU64(output, &header_offset, @intCast(sections.offsets.len));
    }
    const checksum_offset = header_offset;
    writeU64(output, &header_offset, 0);
    std.debug.assert(header_offset == fixed_length);

    var payload_offset = fixed_length;
    for (index.document_lengths) |document_length| writeU32(output, &payload_offset, document_length);
    for (index.terms) |entry| {
        writeU32(output, &payload_offset, @intCast(entry.term.len));
        writeU32(output, &payload_offset, entry.document_frequency);
        writeU64(output, &payload_offset, @intCast(entry.postings_start));
        writeU64(output, &payload_offset, @intCast(entry.postings_length));
        @memcpy(output[payload_offset .. payload_offset + entry.term.len], entry.term);
        payload_offset += entry.term.len;
    }
    for (index.postings) |posting| {
        writeU32(output, &payload_offset, posting.document_index);
        writeU32(output, &payload_offset, posting.term_frequency);
    }
    if (index.positions) |sections| {
        @memcpy(output[payload_offset .. payload_offset + sections.positions.len], sections.positions);
        payload_offset += sections.positions.len;
        @memcpy(output[payload_offset .. payload_offset + sections.offsets.len], sections.offsets);
        payload_offset += sections.offsets.len;
    }
    std.debug.assert(payload_offset == required);

    var checksum_write_offset = checksum_offset;
    writeU64(output, &checksum_write_offset, checksum.compute(kind, output[0..checksum_offset], output[fixed_length..required]));
    return output[0..required];
}

pub fn headerLength(found_version: u16) usize {
    return switch (found_version) {
        version_v3, version_v4 => header_length_v3,
        version_v2 => header_length_v2,
        else => header_length,
    };
}

/// The header length of the section `encoded` (by its magic), for readers
/// of the stored checksum; 0 when it is too short or unknown.
pub fn headerLengthOfBytes(encoded: []const u8) usize {
    if (encoded.len < 8) return 0;
    if (std.mem.eql(u8, encoded[0..8], magic_v3) or std.mem.eql(u8, encoded[0..8], magic_v4)) return header_length_v3;
    if (std.mem.eql(u8, encoded[0..8], magic_v2)) return header_length_v2;
    if (std.mem.eql(u8, encoded[0..8], magic)) return header_length;
    return 0;
}

pub fn inspect(encoded: []const u8) DecodeError!Header {
    if (encoded.len >= 8 and std.mem.eql(u8, encoded[0..8], magic_v3)) return inspectV3(encoded, version_v3);
    if (encoded.len >= 8 and std.mem.eql(u8, encoded[0..8], magic_v4)) return inspectV3(encoded, version_v4);
    var cursor = Cursor{ .bytes = encoded };
    const found_magic = try cursor.take(magic.len);
    const v2 = std.mem.eql(u8, found_magic, magic_v2);
    if (!v2 and !std.mem.eql(u8, found_magic, magic)) return error.BadMagic;
    const found_version = try cursor.readU16();
    if (found_version != (if (v2) version_v2 else version)) return error.UnsupportedVersion;
    // Flags: zero, or (S4-T1, `HYBLEX02` only) bit 0 for XXH3-64.
    const flags = try cursor.readU16();
    if (flags & ~(if (v2) checksum.flag_xxh3 else 0) != 0) return error.UnsupportedFlags;
    const kind = checksum.kindOfFlags(flags);
    const document_count = try castToUsize(try cursor.readU32());
    const term_count = try castToUsize(try cursor.readU32());
    const posting_count = try castToUsize(try cursor.readU64());
    const average_document_length: f32 = @bitCast(try cursor.readU32());
    if (!std.math.isFinite(average_document_length) or average_document_length < 0) {
        return error.InvalidAverageDocumentLength;
    }
    const document_lengths_bytes = try castToUsize(try cursor.readU64());
    const dictionary_bytes = try castToUsize(try cursor.readU64());
    const postings_bytes = try castToUsize(try cursor.readU64());
    const positions_bytes = if (v2) try castToUsize(try cursor.readU64()) else 0;
    const offsets_bytes = if (v2) try castToUsize(try cursor.readU64()) else 0;
    const expected_checksum = try cursor.readU64();
    const fixed_length = if (v2) header_length_v2 else header_length;
    std.debug.assert(cursor.offset == fixed_length);

    var expected_total = try decodeCheckedAdd(fixed_length, document_lengths_bytes);
    expected_total = try decodeCheckedAdd(expected_total, dictionary_bytes);
    expected_total = try decodeCheckedAdd(expected_total, postings_bytes);
    expected_total = try decodeCheckedAdd(expected_total, positions_bytes);
    expected_total = try decodeCheckedAdd(expected_total, offsets_bytes);
    if (encoded.len < expected_total) return error.Truncated;
    if (encoded.len > expected_total) return error.TrailingData;
    const actual_checksum = checksum.compute(kind, encoded[0 .. fixed_length - @sizeOf(u64)], encoded[fixed_length..]);
    if (actual_checksum != expected_checksum) return error.ChecksumMismatch;
    const expected_document_lengths_bytes = try decodeCheckedMultiply(document_count, @sizeOf(u32));
    const expected_postings_bytes = try decodeCheckedMultiply(posting_count, posting_record_length);
    if (document_lengths_bytes != expected_document_lengths_bytes or postings_bytes != expected_postings_bytes) {
        return error.InvalidSectionLength;
    }
    return .{
        .version = if (v2) version_v2 else version,
        .document_count = document_count,
        .term_count = term_count,
        .posting_count = posting_count,
        .average_document_length = average_document_length,
        .document_lengths_bytes = document_lengths_bytes,
        .dictionary_bytes = dictionary_bytes,
        .postings_bytes = postings_bytes,
        .positions_bytes = positions_bytes,
        .offsets_bytes = offsets_bytes,
        .checksum = expected_checksum,
        .checksum_kind = kind,
    };
}

pub fn decode(
    encoded: []const u8,
    term_output: []postings.TermEntry,
    posting_output: []postings.Posting,
    document_length_output: []u32,
) DecodeError!postings.Index {
    return decodeWith(encoded, term_output, posting_output, document_length_output, .{});
}

pub const DecodeOptions = struct {
    /// S4-T1: walk every varint of sections 4 and 5 now. A lazy reader
    /// (`snapshot_open.openScoped`) passes false and calls
    /// `validatePositionSections` before the first use of positions or
    /// offsets (`scope.Folder.positionTables`); until then nothing may read
    /// them. The term-contiguity rule (cheap, needed by every reader) is
    /// always checked here.
    validate_positions: bool = true,
    /// S4-T1: the header `inspect` already returned for these bytes (its
    /// checksum computed then), so it is not computed a second time.
    inspected: ?Header = null,
    /// S6-T4 (v3): where the front-coded dictionary's terms are written, at
    /// least the header's `term_text_bytes` long. Without it a v3 decode
    /// allocates exactly that from `term_text_allocator` once the header is
    /// inspected (checksum and bounds first); without either it is
    /// `TermCapacityTooSmall`. v1 and v2 terms are slices of the section and
    /// use neither.
    term_text: ?[]u8 = null,
    term_text_allocator: ?std.mem.Allocator = null,
    /// S6-T48: keep a `HYBLEX03`/`HYBLEX04` dictionary encoded (the handle's
    /// form): `term_output`, `posting_output` and `term_text` are not used
    /// and the returned index's `terms` and `postings` are empty; its
    /// `dictionary` holds the table. Every check `decodeV3` makes is made
    /// here, by the one walk that builds the table.
    encoded: ?EncodedTarget = null,
};

/// Where an encoded dictionary's table and cache are allocated. The
/// allocator is used at open and, under the cache's lock, by queries.
pub const EncodedTarget = struct {
    io: std.Io,
    allocator: std.mem.Allocator,
};

pub fn decodeWith(
    encoded: []const u8,
    term_output: []postings.TermEntry,
    posting_output: []postings.Posting,
    document_length_output: []u32,
    options: DecodeOptions,
) DecodeError!postings.Index {
    const header = options.inspected orelse try inspect(encoded);
    if (header.version == version_v3 or header.version == version_v4) {
        if (options.encoded) |target| return openEncoded(encoded, header, document_length_output, options, target);
        return decodeV3(encoded, header, term_output, posting_output, document_length_output, options);
    }
    if (term_output.len < header.term_count) return error.TermCapacityTooSmall;
    if (posting_output.len < header.posting_count) return error.PostingCapacityTooSmall;
    if (document_length_output.len < header.document_count) return error.DocumentLengthCapacityTooSmall;

    const v2 = header.hasPositions();
    var payload = Cursor{ .bytes = encoded, .offset = if (v2) header_length_v2 else header_length };
    const document_length_bytes = try payload.take(header.document_lengths_bytes);
    const dictionary_bytes = try payload.take(header.dictionary_bytes);
    const posting_bytes = try payload.take(header.postings_bytes);
    const positions_bytes = try payload.take(header.positions_bytes);
    const offsets_bytes = try payload.take(header.offsets_bytes);
    if (payload.offset != encoded.len) return error.TrailingData;

    var lengths_cursor = Cursor{ .bytes = document_length_bytes };
    for (document_length_output[0..header.document_count]) |*length| length.* = try lengths_cursor.readU32();
    if (lengths_cursor.offset != document_length_bytes.len) return error.InvalidSectionLength;

    var dictionary_cursor = Cursor{ .bytes = dictionary_bytes };
    // Same O(terms^2) -> O(terms) fix as `validateIndex` above: a
    // page-allocator hash set scoped to this one loop, not threaded through
    // `decode`'s own allocation-free signature.
    // v2 needs no hash set: a strictly sorted dictionary has no duplicates.
    var seen_terms = std.StringHashMap(void).init(std.heap.page_allocator);
    defer seen_terms.deinit();
    var previous_term: ?[]const u8 = null;
    for (term_output[0..header.term_count]) |*entry| {
        const term_length = try castToUsize(try dictionary_cursor.readU32());
        const document_frequency = try dictionary_cursor.readU32();
        const postings_start = try castToUsize(try dictionary_cursor.readU64());
        const postings_length = try castToUsize(try dictionary_cursor.readU64());
        const term = try dictionary_cursor.take(term_length);
        if (term.len == 0) return error.InvalidTerm;
        if (v2) {
            if (previous_term) |earlier| if (std.mem.order(u8, earlier, term) != .lt) return error.UnsortedTerms;
            previous_term = term;
        } else {
            const duplicate = seen_terms.getOrPut(term) catch return error.OutOfMemory;
            if (duplicate.found_existing) return error.DuplicateTerm;
        }
        const postings_end = try decodeCheckedAdd(postings_start, postings_length);
        if (postings_end > header.posting_count) return error.InvalidPostingRange;
        if (document_frequency != postings_length) return error.DocumentFrequencyMismatch;
        entry.* = .{
            .term = term,
            .document_frequency = document_frequency,
            .postings_start = postings_start,
            .postings_length = postings_length,
        };
    }
    if (dictionary_cursor.offset != dictionary_bytes.len) return error.InvalidSectionLength;

    var posting_cursor = Cursor{ .bytes = posting_bytes };
    for (posting_output[0..header.posting_count]) |*posting| {
        posting.* = .{
            .document_index = try posting_cursor.readU32(),
            .term_frequency = try posting_cursor.readU32(),
        };
        if (posting.document_index >= header.document_count or posting.term_frequency == 0) return error.InvalidPosting;
    }
    if (posting_cursor.offset != posting_bytes.len) return error.InvalidSectionLength;
    try validatePostingOrder(term_output[0..header.term_count], posting_output[0..header.posting_count]);

    const sections: ?postings.PositionSections = if (v2) .{ .positions = positions_bytes, .offsets = offsets_bytes } else null;
    if (sections) |present| {
        try validateTermRanges(term_output[0..header.term_count], posting_output[0..header.posting_count]);
        if (options.validate_positions) try validatePositions(
            term_output[0..header.term_count],
            posting_output[0..header.posting_count],
            document_length_output[0..header.document_count],
            present,
        );
    }
    return .{
        .terms = term_output[0..header.term_count],
        .postings = posting_output[0..header.posting_count],
        .document_lengths = document_length_output[0..header.document_count],
        .average_document_length = header.average_document_length,
        .positions = sections,
        .sorted_terms = v2,
    };
}

/// Term ranges contiguous in dictionary order (posting order is term-major,
/// so a term's ordinals are one run of section 4).
fn validateTermRanges(terms: []const postings.TermEntry, values: []const postings.Posting) DecodeError!void {
    var expected_start: usize = 0;
    for (terms) |entry| {
        if (entry.postings_start != expected_start) return error.UnsortedTerms;
        expected_start += entry.postings_length;
    }
    if (expected_start != values.len) return error.UnsortedTerms;
}

/// S4-T1: the deferred half of `decode` for an index decoded with
/// `validate_positions = false`: sections 4 and 5 against the decoded
/// postings and document lengths. A no-op without positions.
pub fn validatePositionSections(index: postings.Index) DecodeError!void {
    const sections = index.positions orelse return;
    if (index.dictionary) |dictionary| {
        // S6-T48: the same rules over an encoded dictionary.
        return walkPositions(dictionary, index.document_lengths, sections, null, null);
    }
    return validatePositions(index.terms, index.postings, index.document_lengths, sections);
}

/// The rules of sections 4 and 5 over an encoded dictionary, in one walk that
/// decodes each posting once and checks its ordinals there (term ranges are
/// contiguous by construction: a term's ordinals follow the previous term's),
/// and records, when given, where each term's ordinals and each document's
/// offsets begin. The text buffer is the walk's own: it runs outside the
/// cache's lock, so it does not use the dictionary's allocator.
fn walkPositions(
    dictionary: *const postings.Dictionary,
    document_lengths: []const u32,
    sections: postings.PositionSections,
    term_starts: ?[]usize,
    document_starts: ?[]usize,
) DecodeError!void {
    const allocator = std.heap.page_allocator;
    const text = allocator.alloc(u8, dictionary.max_term) catch return error.OutOfMemory;
    defer allocator.free(text);
    var cursor = dictionary.cursor(0, text) catch return error.InvalidTerm;
    var at: usize = 0;
    while (cursor.next() catch return error.InvalidTerm) |entry| {
        if (term_starts) |starts| starts[entry.ordinal] = at;
        const df: usize = entry.document_frequency;
        if (entry.postings_start > dictionary.coded.len or entry.postings_length > dictionary.coded.len - entry.postings_start or
            df > dictionary.document_count) return error.InvalidPosting;
        const coded = dictionary.coded[entry.postings_start..][0..entry.postings_length];
        var read: usize = 0;
        var previous: u32 = 0;
        for (0..df) |k| {
            const posting = postings.decodeOne(coded, &read, &previous, k, dictionary.document_count) catch return error.InvalidPosting;
            try checkOrdinals(&.{posting}, document_lengths, sections, &at);
        }
        if (read != coded.len) return error.InvalidPosting;
    }
    return validateOffsets(document_lengths, sections, at, document_starts);
}

/// S6-T48 ruling 28: `validatePositionSections` and
/// `postings.buildPositionTables` for an index with positions, over an
/// encoded dictionary in one walk of it and of the offsets (the first `find`
/// of a handle). Damage answers as the validation does.
pub fn validateAndBuildPositionTables(allocator: std.mem.Allocator, index: postings.Index) (DecodeError || postings.ListLookupError)!postings.PositionTables {
    const sections = index.positions.?;
    const dictionary = index.dictionary orelse {
        try validatePositionSections(index);
        return postings.buildPositionTables(allocator, index);
    };
    const term_starts = try allocator.alloc(usize, index.termCount());
    errdefer allocator.free(term_starts);
    const document_starts = try allocator.alloc(usize, index.document_lengths.len);
    errdefer allocator.free(document_starts);
    try walkPositions(dictionary, index.document_lengths, sections, term_starts, document_starts);
    return .{ .term_starts = term_starts, .document_starts = document_starts };
}

/// The v2 rules of sections 4 and 5 (`docs/lexical-segment-format-v2.md`):
/// term ranges contiguous in dictionary order (posting order is term-major,
/// so a term's ordinals are one run of section 4); per posting exactly
/// `term_frequency` well-formed varints whose ordinals strictly increase and
/// stay below the document's length; per document a token count equal to its
/// length and two varints per token, every length >= 1 and every end within
/// u32; no byte left over in either section. Allocation-free.
fn validatePositions(
    terms: []const postings.TermEntry,
    values: []const postings.Posting,
    document_lengths: []const u32,
    sections: postings.PositionSections,
) DecodeError!void {
    try validateTermRanges(terms, values);
    var at: usize = 0;
    try checkOrdinals(values, document_lengths, sections, &at);
    return validateOffsets(document_lengths, sections, at, null);
}

/// Per posting exactly `term_frequency` well-formed varints whose ordinals
/// strictly increase and stay below the document's length, from `at` on.
fn checkOrdinals(values: []const postings.Posting, document_lengths: []const u32, sections: postings.PositionSections, at: *usize) DecodeError!void {
    for (values) |posting| {
        const length = document_lengths[posting.document_index];
        var ordinal: u64 = 0;
        for (0..posting.term_frequency) |k| {
            const value = postings.readVarint(sections.positions, at) orelse return error.InvalidPositions;
            if (k == 0) {
                ordinal = value;
            } else {
                if (value == 0) return error.InvalidPositions;
                ordinal += value;
            }
            if (ordinal >= length) return error.InvalidPositions;
        }
    }
}

/// Section 4 used exactly (`at` is where its last ordinal ended), then
/// section 5's rules.
fn validateOffsets(document_lengths: []const u32, sections: postings.PositionSections, positions_end: usize, starts: ?[]usize) DecodeError!void {
    if (positions_end != sections.positions.len) return error.InvalidPositions;

    // S6-T8: section 5 at one byte per token, each rule with its own error.
    if (sections.coding == .one_byte) return postings.validateOneByteOffsets(sections.offsets, document_lengths, starts);
    var at: usize = 0;
    for (document_lengths, 0..) |length, document| {
        if (starts) |all| all[document] = at;
        if (sections.offsets.len - at < 4) return error.InvalidPositions;
        const count = std.mem.readInt(u32, sections.offsets[at..][0..4], .little);
        at += 4;
        if (count != length) return error.InvalidPositions;
        var start: u64 = 0;
        for (0..count) |_| {
            start += postings.readVarint(sections.offsets, &at) orelse return error.InvalidPositions;
            const token_length = postings.readVarint(sections.offsets, &at) orelse return error.InvalidPositions;
            if (token_length == 0 or start + token_length > std.math.maxInt(u32)) return error.InvalidPositions;
        }
    }
    if (at != sections.offsets.len) return error.InvalidPositions;
}

fn validateIndex(index: postings.Index) EncodeError!void {
    return validateIndexMarked(index, NoMarks{});
}

fn validateIndexMarked(index: postings.Index, marks: anytype) EncodeError!void {
    if (index.document_lengths.len > std.math.maxInt(u32) or index.terms.len > std.math.maxInt(u32)) {
        return error.CountOverflow;
    }
    if (!std.math.isFinite(index.average_document_length) or index.average_document_length < 0) {
        return error.InvalidAverageDocumentLength;
    }
    // Duplicate-term detection used to be an O(terms^2) linear scan
    // (`postings.findTerm` re-scanning every term seen so far for every
    // term) -- fine for a handful of terms, but the dominant cost of every
    // publish once a realistic-vocabulary corpus is indexed (S1-T3,
    // docs/tasks/S1-T3.md criterion 4: the same "superlinear in vocabulary"
    // class of bug the round-A verdict found in `lexical_build.build`,
    // just one layer further down the publish path). A hash set scoped to
    // this one check -- this function's own signature stays
    // allocation-free, matching `encode`/`encodedLength`'s existing
    // fixed-buffer/no-allocator contract used throughout the test suite --
    // makes it linear instead.
    //
    // S4-T12 ruling 3: an index with positions (`HYBLEX02`) must have a
    // strictly sorted dictionary, so its duplicates are adjacent: one pass
    // of neighbours names an equal pair `DuplicateTerm` and proves the order
    // (the `sorted_terms` flag is not read). Only a dictionary with a
    // descending pair, refused below as `UnsortedTerms` unless it also holds
    // a duplicate, falls back to the hash set from the start, so every input
    // gets the name it got before; a sorted dictionary (every writer's)
    // never builds one. `HYBLEX01` (no positions) keeps the hash set.
    var sorted = false;
    if (index.positions != null) {
        sorted = true;
        for (index.terms, 0..) |entry, position| {
            if (entry.term.len == 0 or entry.term.len > std.math.maxInt(u32)) return error.InvalidTerm;
            if (position == 0) continue;
            switch (std.mem.order(u8, index.terms[position - 1].term, entry.term)) {
                .lt => {},
                .eq => return error.DuplicateTerm,
                .gt => {
                    sorted = false;
                    break;
                },
            }
        }
    }
    if (!sorted) {
        var seen = std.StringHashMap(void).init(std.heap.page_allocator);
        defer seen.deinit();
        for (index.terms) |entry| {
            if (entry.term.len == 0 or entry.term.len > std.math.maxInt(u32)) return error.InvalidTerm;
            const duplicate = seen.getOrPut(entry.term) catch return error.OutOfMemory;
            if (duplicate.found_existing) return error.DuplicateTerm;
        }
    }
    marks.mark("dictionary");
    for (index.terms) |entry| {
        const postings_end = std.math.add(usize, entry.postings_start, entry.postings_length) catch
            return error.InvalidPostingRange;
        if (postings_end > index.postings.len) return error.InvalidPostingRange;
        if (entry.document_frequency != entry.postings_length) return error.DocumentFrequencyMismatch;
    }
    marks.mark("term_ranges");
    for (index.postings) |posting| {
        if (posting.document_index >= index.document_lengths.len or posting.term_frequency == 0) {
            return error.InvalidPosting;
        }
    }
    marks.mark("postings");
    validatePostingOrder(index.terms, index.postings) catch return error.InvalidPosting;
    marks.mark("posting_order");
    if (index.positions) |sections| {
        // The dictionary pass proved the order, or found a descending pair
        // (no duplicate, or the hash set would have named it).
        if (!sorted) return error.UnsortedTerms;
        validatePositions(index.terms, index.postings, index.document_lengths, sections) catch |err| return switch (err) {
            error.UnsortedTerms => error.UnsortedTerms,
            else => error.InvalidPositions,
        };
        marks.mark("positions");
    }
}

fn validatePostingOrder(terms: []const postings.TermEntry, values: []const postings.Posting) DecodeError!void {
    for (terms) |entry| {
        const range = values[entry.postings_start .. entry.postings_start + entry.postings_length];
        var previous: ?u32 = null;
        for (range) |posting| {
            if (previous != null and posting.document_index <= previous.?) return error.InvalidPosting;
            previous = posting.document_index;
        }
    }
}

fn checkedAdd(left: usize, right: usize) EncodeError!usize {
    return std.math.add(usize, left, right) catch error.SizeOverflow;
}

fn checkedMultiply(left: usize, right: usize) EncodeError!usize {
    return std.math.mul(usize, left, right) catch error.SizeOverflow;
}

fn decodeCheckedAdd(left: usize, right: usize) DecodeError!usize {
    return std.math.add(usize, left, right) catch error.SizeOverflow;
}

fn decodeCheckedMultiply(left: usize, right: usize) DecodeError!usize {
    return std.math.mul(usize, left, right) catch error.SizeOverflow;
}

fn castToUsize(value: anytype) DecodeError!usize {
    return std.math.cast(usize, value) orelse error.SizeOverflow;
}

fn writeU16(output: []u8, offset: *usize, value: u16) void {
    output[offset.*] = @truncate(value);
    output[offset.* + 1] = @truncate(value >> 8);
    offset.* += 2;
}

fn writeU32(output: []u8, offset: *usize, value: u32) void {
    inline for (0..4) |index| output[offset.* + index] = @truncate(value >> @intCast(index * 8));
    offset.* += 4;
}

fn writeU64(output: []u8, offset: *usize, value: u64) void {
    inline for (0..8) |index| output[offset.* + index] = @truncate(value >> @intCast(index * 8));
    offset.* += 8;
}

const Cursor = struct {
    bytes: []const u8,
    offset: usize = 0,

    fn take(cursor: *Cursor, length: usize) DecodeError![]const u8 {
        const end = try decodeCheckedAdd(cursor.offset, length);
        if (end > cursor.bytes.len) return error.Truncated;
        defer cursor.offset = end;
        return cursor.bytes[cursor.offset..end];
    }

    fn readU16(cursor: *Cursor) DecodeError!u16 {
        const bytes = try cursor.take(2);
        return @as(u16, bytes[0]) | (@as(u16, bytes[1]) << 8);
    }

    fn readU32(cursor: *Cursor) DecodeError!u32 {
        const bytes = try cursor.take(4);
        var value: u32 = 0;
        inline for (0..4) |index| value |= @as(u32, bytes[index]) << @intCast(index * 8);
        return value;
    }

    fn readU64(cursor: *Cursor) DecodeError!u64 {
        const bytes = try cursor.take(8);
        var value: u64 = 0;
        inline for (0..8) |index| value |= @as(u64, bytes[index]) << @intCast(index * 8);
        return value;
    }
};

test "lexical segment round trip preserves BM25 scores" {
    const hybrid = @import("hybrid.zig");
    const documents = [_]hybrid.Document{
        .{ .id = "engine", .text = "postings postings store identifiers for lexical retrieval" },
        .{ .id = "orchard", .text = "apples and pears grow here" },
        .{ .id = "other", .text = "retrieval finds useful evidence" },
    };
    var terms: [24]postings.TermEntry = undefined;
    var posting_storage: [32]postings.Posting = undefined;
    var lengths: [documents.len]u32 = undefined;
    var fills: [24]usize = undefined;
    const source = try postings.build(&documents, &terms, &posting_storage, &lengths, &fills);
    var expected_scores_storage: [documents.len]f32 = undefined;
    const expected_scores = try postings.scoreQuery(source, "postings retrieval", &expected_scores_storage, .{});

    var encoded_storage: [2048]u8 = undefined;
    const encoded = try encode(source, &encoded_storage);
    const header = try inspect(encoded);
    try std.testing.expectEqual(source.terms.len, header.term_count);
    try std.testing.expectEqual(source.postings.len, header.posting_count);

    var decoded_terms: [24]postings.TermEntry = undefined;
    var decoded_postings: [32]postings.Posting = undefined;
    var decoded_lengths: [documents.len]u32 = undefined;
    const decoded = try decode(encoded, &decoded_terms, &decoded_postings, &decoded_lengths);
    var actual_scores_storage: [documents.len]f32 = undefined;
    const actual_scores = try postings.scoreQuery(decoded, "postings retrieval", &actual_scores_storage, .{});
    for (expected_scores, actual_scores) |expected, actual| {
        try std.testing.expectApproxEqAbs(expected, actual, 0.000001);
    }
}

test "persisted lexical index preserves hybrid ordering" {
    const hybrid = @import("hybrid.zig");
    const documents = [_]hybrid.Document{
        .{ .id = "both", .text = "hybrid retrieval combines ranks", .vector = &.{ 0.8, 0.2 } },
        .{ .id = "lexical", .text = "hybrid hybrid exact", .vector = &.{ 0, 1 } },
        .{ .id = "semantic", .text = "meaning based result", .vector = &.{ 1, 0 } },
    };
    var terms: [24]postings.TermEntry = undefined;
    var posting_storage: [32]postings.Posting = undefined;
    var lengths: [documents.len]u32 = undefined;
    var fills: [24]usize = undefined;
    const source = try postings.build(&documents, &terms, &posting_storage, &lengths, &fills);
    var source_score_storage: [documents.len]f32 = undefined;
    const source_scores = try postings.scoreQuery(source, "hybrid", &source_score_storage, .{});
    var expected_workspace: [documents.len]hybrid.Result = undefined;
    const expected = try hybrid.searchWithLexicalScores(&.{ 1, 0 }, &documents, source_scores, &expected_workspace, .{});

    var encoded_storage: [2048]u8 = undefined;
    const encoded = try encode(source, &encoded_storage);
    var decoded_terms: [24]postings.TermEntry = undefined;
    var decoded_postings: [32]postings.Posting = undefined;
    var decoded_lengths: [documents.len]u32 = undefined;
    const decoded = try decode(encoded, &decoded_terms, &decoded_postings, &decoded_lengths);
    var decoded_score_storage: [documents.len]f32 = undefined;
    const decoded_scores = try postings.scoreQuery(decoded, "hybrid", &decoded_score_storage, .{});
    var actual_workspace: [documents.len]hybrid.Result = undefined;
    const actual = try hybrid.searchWithLexicalScores(&.{ 1, 0 }, &documents, decoded_scores, &actual_workspace, .{});

    try std.testing.expectEqual(expected.len, actual.len);
    for (expected, actual) |expected_result, actual_result| {
        try std.testing.expectEqualStrings(expected_result.document_id, actual_result.document_id);
        try std.testing.expectEqual(expected_result.lexical_rank, actual_result.lexical_rank);
        try std.testing.expectEqual(expected_result.semantic_rank, actual_result.semantic_rank);
        try std.testing.expectApproxEqAbs(expected_result.fused_score, actual_result.fused_score, 0.000001);
    }
}

test "lexical segment checksum covers metadata and payload" {
    const empty_index = postings.Index{
        .terms = &.{},
        .postings = &.{},
        .document_lengths = &.{0},
        .average_document_length = 0,
    };
    var header_corruption_storage: [128]u8 = undefined;
    const header_corruption = try encode(empty_index, &header_corruption_storage);
    header_corruption[12] = 2;
    try std.testing.expectError(error.ChecksumMismatch, inspect(header_corruption));

    var payload_corruption_storage: [128]u8 = undefined;
    const payload_corruption = try encode(empty_index, &payload_corruption_storage);
    payload_corruption[payload_corruption.len - 1] ^= 0xff;
    try std.testing.expectError(error.ChecksumMismatch, inspect(payload_corruption));
}

test "lexical segment validates caller capacities" {
    const index = postings.Index{
        .terms = &.{.{ .term = "search", .document_frequency = 1, .postings_start = 0, .postings_length = 1 }},
        .postings = &.{.{ .document_index = 0, .term_frequency = 1 }},
        .document_lengths = &.{1},
        .average_document_length = 1,
    };
    var encoded_storage: [256]u8 = undefined;
    const encoded = try encode(index, &encoded_storage);

    var no_terms: [0]postings.TermEntry = .{};
    var posting_storage: [1]postings.Posting = undefined;
    var lengths: [1]u32 = undefined;
    try std.testing.expectError(error.TermCapacityTooSmall, decode(encoded, &no_terms, &posting_storage, &lengths));

    var term_storage: [1]postings.TermEntry = undefined;
    var no_postings: [0]postings.Posting = .{};
    try std.testing.expectError(error.PostingCapacityTooSmall, decode(encoded, &term_storage, &no_postings, &lengths));

    var no_lengths: [0]u32 = .{};
    try std.testing.expectError(error.DocumentLengthCapacityTooSmall, decode(encoded, &term_storage, &posting_storage, &no_lengths));
}

test "lexical segment rejects inconsistent index metadata" {
    const bad_frequency = postings.Index{
        .terms = &.{.{ .term = "search", .document_frequency = 2, .postings_start = 0, .postings_length = 1 }},
        .postings = &.{.{ .document_index = 0, .term_frequency = 1 }},
        .document_lengths = &.{1},
        .average_document_length = 1,
    };
    var encoded_storage: [256]u8 = undefined;
    try std.testing.expectError(error.DocumentFrequencyMismatch, encode(bad_frequency, &encoded_storage));

    const duplicate_posting = postings.Index{
        .terms = &.{.{ .term = "search", .document_frequency = 2, .postings_start = 0, .postings_length = 2 }},
        .postings = &.{
            .{ .document_index = 0, .term_frequency = 1 },
            .{ .document_index = 0, .term_frequency = 2 },
        },
        .document_lengths = &.{1},
        .average_document_length = 1,
    };
    try std.testing.expectError(error.InvalidPosting, encode(duplicate_posting, &encoded_storage));
}

fn positionalFixture(arena: std.mem.Allocator) !postings.Index {
    const analyzer_v2 = @import("analyzer_v2.zig");
    const hybrid = @import("hybrid.zig");
    const lexical_build = @import("lexical_build.zig");
    const documents = [_]hybrid.Document{
        .{ .id = "a", .text = "count me in, count me in" },
        .{ .id = "b", .text = "the the dough rests" },
        .{ .id = "c", .text = "பள்ளி விடுமுறை" },
    };
    var lists: [documents.len][]const @import("analysis.zig").PositionedToken = undefined;
    for (documents, 0..) |document, i| lists[i] = try analyzer_v2.tokenizePositioned(arena, document.text);
    // v2's section 5 (the writer's is v4's since S6-T8).
    return postings.withOffsetsCoding(arena, try lexical_build.buildPositional(arena, &documents, &lists), .pairs);
}

fn rechecksum(encoded: []u8) void {
    const v2 = std.mem.eql(u8, encoded[0..8], magic_v2);
    const fixed = if (v2) header_length_v2 else header_length;
    const kind: checksum.Kind = if (v2) .xxh3_64 else .fnv1a64;
    var offset = fixed - 8;
    writeU64(encoded, &offset, checksum.compute(kind, encoded[0 .. fixed - 8], encoded[fixed..]));
}

test "HYBLEX02 round trip keeps positions, offsets and sorted terms (S3-T2)" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const index = try positionalFixture(arena_state.allocator());
    var storage: [4096]u8 = undefined;
    const encoded = try encode(index, &storage);
    const header = try inspect(encoded);
    try std.testing.expect(header.hasPositions());
    try std.testing.expectEqual(index.positions.?.positions.len, header.positions_bytes);
    try std.testing.expectEqual(index.positions.?.offsets.len, header.offsets_bytes);
    try std.testing.expectEqual(header_length_v2 + 3 * 4 + header.dictionary_bytes + header.postings_bytes + header.positions_bytes + header.offsets_bytes, encoded.len);

    var terms: [16]postings.TermEntry = undefined;
    var values: [16]postings.Posting = undefined;
    var lengths: [3]u32 = undefined;
    const decoded = try decode(encoded, &terms, &values, &lengths);
    try std.testing.expect(decoded.sorted_terms);
    try std.testing.expectEqualSlices(u8, index.positions.?.positions, decoded.positions.?.positions);
    try std.testing.expectEqualSlices(u8, index.positions.?.offsets, decoded.positions.?.offsets);
    // Zero-copy term slices, as in v1.
    const first = decoded.terms[0].term;
    try std.testing.expect(@intFromPtr(first.ptr) >= @intFromPtr(encoded.ptr) and @intFromPtr(first.ptr) < @intFromPtr(encoded.ptr) + encoded.len);

    const tables = try postings.buildPositionTables(std.testing.allocator, decoded);
    defer std.testing.allocator.free(tables.term_starts);
    defer std.testing.allocator.free(tables.document_starts);
    var spans: [8]postings.TokenSpan = undefined;
    const doc_spans = postings.readTokenSpans(decoded, tables, 0, &spans);
    try std.testing.expectEqual(@as(usize, 6), doc_spans.len);
    try std.testing.expectEqual(postings.TokenSpan{ .start = 13, .length = 5 }, doc_spans[3]);
    const tamil = postings.readTokenSpans(decoded, tables, 2, &spans);
    try std.testing.expectEqual(postings.TokenSpan{ .start = 6, .length = 8 }, tamil[1]);

    // A v1 section still decodes, without positions.
    var v1_index = index;
    v1_index.positions = null;
    v1_index.sorted_terms = false;
    var v1_storage: [4096]u8 = undefined;
    const v1 = try encode(v1_index, &v1_storage);
    try std.testing.expectEqualStrings(magic, v1[0..8]);
    try std.testing.expect(!(try inspect(v1)).hasPositions());
    const v1_decoded = try decode(v1, &terms, &values, &lengths);
    try std.testing.expect(v1_decoded.positions == null);
}

test "HYBLEX02 corruption: checksum first, then every section 4/5 rule (S3-T2)" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const index = try positionalFixture(arena_state.allocator());
    var pristine: [4096]u8 = undefined;
    const good = try encode(index, &pristine);
    var terms: [16]postings.TermEntry = undefined;
    var values: [16]postings.Posting = undefined;
    var lengths: [3]u32 = undefined;
    const positions_at = good.len - index.positions.?.offsets.len - index.positions.?.positions.len;
    const offsets_at = good.len - index.positions.?.offsets.len;

    // Header fields 56 and 64 and the payload of both sections are covered.
    for ([_]usize{ 56, 64, positions_at, offsets_at, good.len - 1 }) |at| {
        var copy: [4096]u8 = undefined;
        @memcpy(copy[0..good.len], good);
        copy[at] ^= 0x01;
        const result = inspect(copy[0..good.len]);
        if (at == 56 or at == 64) {
            try std.testing.expect(std.meta.isError(result));
        } else {
            try std.testing.expectError(error.ChecksumMismatch, result);
        }
    }

    // With the checksum recomputed, the structural rules still refuse.
    var copy: [4096]u8 = undefined;
    @memcpy(copy[0..good.len], good);
    copy[positions_at] = 0x7F; // an ordinal past the document's length
    rechecksum(copy[0..good.len]);
    try std.testing.expectError(error.InvalidPositions, decode(copy[0..good.len], &terms, &values, &lengths));

    @memcpy(copy[0..good.len], good);
    copy[offsets_at] +%= 1; // token count != document length
    rechecksum(copy[0..good.len]);
    try std.testing.expectError(error.InvalidPositions, decode(copy[0..good.len], &terms, &values, &lengths));

    @memcpy(copy[0..good.len], good);
    copy[good.len - 1] = 0x80; // a last varint that never ends
    rechecksum(copy[0..good.len]);
    try std.testing.expectError(error.InvalidPositions, decode(copy[0..good.len], &terms, &values, &lengths));

    // Unsorted dictionary: swap the first byte of the first two terms' text.
    @memcpy(copy[0..good.len], good);
    const first_term = header_length_v2 + 3 * 4 + term_record_length;
    copy[first_term] = 0xFF;
    rechecksum(copy[0..good.len]);
    try std.testing.expectError(error.UnsortedTerms, decode(copy[0..good.len], &terms, &values, &lengths));

    // The writer refuses an unsorted positional index.
    var unsorted = index;
    var swapped: [16]postings.TermEntry = undefined;
    @memcpy(swapped[0..index.terms.len], index.terms);
    std.mem.swap(postings.TermEntry, &swapped[0], &swapped[1]);
    unsorted.terms = swapped[0..index.terms.len];
    var out: [4096]u8 = undefined;
    try std.testing.expectError(error.UnsortedTerms, encode(unsorted, &out));
}

/// S4-T12: a minimal valid `HYBLEX02` index by hand: one token per
/// document, one term per document, `terms` in the given order (each term's
/// one posting is its own document).
fn handPositional(terms: []postings.TermEntry, values: []postings.Posting, lengths: []u32, positions: []u8, offsets: []u8, names: []const []const u8) postings.Index {
    for (names, 0..) |name, i| {
        terms[i] = .{ .term = name, .document_frequency = 1, .postings_start = i, .postings_length = 1 };
        values[i] = .{ .document_index = @intCast(i), .term_frequency = 1 };
        lengths[i] = 1;
        positions[i] = 0;
        @memcpy(offsets[i * 6 ..][0..6], &[_]u8{ 1, 0, 0, 0, 0, 1 });
    }
    return .{
        .terms = terms[0..names.len],
        .postings = values[0..names.len],
        .document_lengths = lengths[0..names.len],
        .average_document_length = 1,
        .positions = .{ .positions = positions[0..names.len], .offsets = offsets[0 .. names.len * 6] },
        .sorted_terms = true,
    };
}

/// S4-T12 ruling 2: `expected` through each public call a writer or a
/// caller uses: `encodedLength`, `encode` and `encodeAlloc`.
fn expectRefusedEverywhere(expected: EncodeError, index: postings.Index) !void {
    var out: [1024]u8 = undefined;
    try std.testing.expectError(expected, encodedLength(index));
    try std.testing.expectError(expected, encode(index, &out));
    try std.testing.expectError(expected, encodeAlloc(std.testing.allocator, index));
    try std.testing.expectError(expected, encodeAllocMarked(std.testing.allocator, index, NoMarks{}));
}

test "S4-T12 ruling 2: every refusal keeps its name through encodedLength, encode and encodeAlloc" {
    var terms: [3]postings.TermEntry = undefined;
    var values: [3]postings.Posting = undefined;
    var lengths: [3]u32 = undefined;
    var positions: [3]u8 = undefined;
    var offsets: [18]u8 = undefined;
    const valid = handPositional(&terms, &values, &lengths, &positions, &offsets, &.{ "alpha", "beta" });
    var v1 = valid;
    v1.positions = null;
    v1.sorted_terms = false;

    // Both valid indexes encode, and the three calls agree byte for byte.
    for ([_]postings.Index{ valid, v1 }) |index| {
        var out: [1024]u8 = undefined;
        const fixed = try encode(index, &out);
        try std.testing.expectEqual(fixed.len, try encodedLength(index));
        const owned = try encodeAlloc(std.testing.allocator, index);
        defer std.testing.allocator.free(owned);
        try std.testing.expectEqualSlices(u8, fixed, owned);
    }

    // CountOverflow: 2^32 document lengths (a slice over one u32, never read:
    // the length is refused first).
    const one = [_]u32{1};
    var huge = v1;
    huge.document_lengths = @as([*]const u32, &one)[0 .. @as(usize, std.math.maxInt(u32)) + 1];
    try expectRefusedEverywhere(error.CountOverflow, huge);

    for ([_]f32{ std.math.nan(f32), -1, std.math.inf(f32) }) |average| {
        var bad = valid;
        bad.average_document_length = average;
        try expectRefusedEverywhere(error.InvalidAverageDocumentLength, bad);
    }

    // InvalidTerm: an empty term, v1 and v2.
    var term_copy: [3]postings.TermEntry = undefined;
    for ([_]postings.Index{ valid, v1 }) |base| {
        @memcpy(term_copy[0..2], base.terms);
        term_copy[1].term = "";
        var bad = base;
        bad.terms = term_copy[0..2];
        try expectRefusedEverywhere(error.InvalidTerm, bad);
    }

    // DuplicateTerm: v1 with a non-adjacent duplicate, v2 with an adjacent one.
    {
        var t: [3]postings.TermEntry = undefined;
        var p: [3]postings.Posting = undefined;
        var l: [3]u32 = undefined;
        var s4: [3]u8 = undefined;
        var s5: [18]u8 = undefined;
        var bad = handPositional(&t, &p, &l, &s4, &s5, &.{ "alpha", "beta", "alpha" });
        bad.positions = null;
        bad.sorted_terms = false;
        try expectRefusedEverywhere(error.DuplicateTerm, bad);
        const adjacent = handPositional(&t, &p, &l, &s4, &s5, &.{ "alpha", "alpha" });
        try expectRefusedEverywhere(error.DuplicateTerm, adjacent);
    }

    // InvalidPostingRange: a range past the postings.
    @memcpy(term_copy[0..2], valid.terms);
    term_copy[1].postings_length = 2;
    term_copy[1].document_frequency = 2;
    var bad_range = valid;
    bad_range.terms = term_copy[0..2];
    try expectRefusedEverywhere(error.InvalidPostingRange, bad_range);

    // DocumentFrequencyMismatch.
    @memcpy(term_copy[0..2], valid.terms);
    term_copy[0].document_frequency = 2;
    var bad_frequency = valid;
    bad_frequency.terms = term_copy[0..2];
    try expectRefusedEverywhere(error.DocumentFrequencyMismatch, bad_frequency);

    // InvalidPosting: a document out of range, a zero term frequency, and a
    // term's postings out of document order.
    var posting_copy: [3]postings.Posting = undefined;
    @memcpy(posting_copy[0..2], valid.postings);
    posting_copy[1].document_index = 2;
    var bad_document = valid;
    bad_document.postings = posting_copy[0..2];
    try expectRefusedEverywhere(error.InvalidPosting, bad_document);
    @memcpy(posting_copy[0..2], valid.postings);
    posting_copy[0].term_frequency = 0;
    var bad_tf = valid;
    bad_tf.postings = posting_copy[0..2];
    try expectRefusedEverywhere(error.InvalidPosting, bad_tf);
    const one_term = [_]postings.TermEntry{.{ .term = "alpha", .document_frequency = 2, .postings_start = 0, .postings_length = 2 }};
    const descending = [_]postings.Posting{ .{ .document_index = 1, .term_frequency = 1 }, .{ .document_index = 0, .term_frequency = 1 } };
    var bad_order = v1;
    bad_order.terms = &one_term;
    bad_order.postings = &descending;
    try expectRefusedEverywhere(error.InvalidPosting, bad_order);

    // UnsortedTerms: descending terms, and sorted terms whose ranges are not
    // in dictionary order.
    @memcpy(term_copy[0..2], valid.terms);
    std.mem.swap([]const u8, &term_copy[0].term, &term_copy[1].term);
    var unsorted = valid;
    unsorted.terms = term_copy[0..2];
    try expectRefusedEverywhere(error.UnsortedTerms, unsorted);
    @memcpy(term_copy[0..2], valid.terms);
    term_copy[0].postings_start = 1;
    term_copy[1].postings_start = 0;
    var crossed = valid;
    crossed.terms = term_copy[0..2];
    try expectRefusedEverywhere(error.UnsortedTerms, crossed);

    // InvalidPositions: an ordinal past its document's length, and a byte
    // left over in section 4.
    const past = [_]u8{ 0, 1 };
    var bad_ordinal = valid;
    bad_ordinal.positions = .{ .positions = &past, .offsets = valid.positions.?.offsets };
    try expectRefusedEverywhere(error.InvalidPositions, bad_ordinal);
    const left_over = [_]u8{ 0, 0, 0 };
    var bad_tail = valid;
    bad_tail.positions = .{ .positions = &left_over, .offsets = valid.positions.?.offsets };
    try expectRefusedEverywhere(error.InvalidPositions, bad_tail);

    // BufferTooSmall: `encode` only (the others size their own buffer).
    var short: [1024]u8 = undefined;
    const needed = try encodedLength(valid);
    try std.testing.expectError(error.BufferTooSmall, encode(valid, short[0 .. needed - 1]));
}

fn ruling3Index(storage: anytype, names: []const []const u8, claimed: bool) postings.Index {
    var index = handPositional(&storage.terms, &storage.values, &storage.lengths, &storage.positions, &storage.offsets, names);
    index.sorted_terms = claimed;
    return index;
}

const Ruling3Storage = struct {
    terms: [3]postings.TermEntry = undefined,
    values: [3]postings.Posting = undefined,
    lengths: [3]u32 = undefined,
    positions: [3]u8 = undefined,
    offsets: [18]u8 = undefined,
};

test "S4-T12 ruling 3: a positional index with an adjacent duplicate is DuplicateTerm, whatever sorted_terms says" {
    var storage = Ruling3Storage{};
    for ([_]bool{ true, false }) |claimed| {
        try expectRefusedEverywhere(error.DuplicateTerm, ruling3Index(&storage, &.{ "alpha", "alpha", "beta" }, claimed));
        // The fallback: a descending pair plus a duplicate that is not
        // adjacent (`beta`, `alpha`, `beta`) is `DuplicateTerm`, as the hash
        // set named it before S4-T12.
        try expectRefusedEverywhere(error.DuplicateTerm, ruling3Index(&storage, &.{ "beta", "alpha", "beta" }, claimed));
    }
}

test "S4-T12 ruling 3: a positional index claiming sorted but descending is UnsortedTerms; a sorted one encodes" {
    var storage = Ruling3Storage{};
    for ([_]bool{ true, false }) |claimed| {
        try expectRefusedEverywhere(error.UnsortedTerms, ruling3Index(&storage, &.{ "beta", "alpha" }, claimed));
        try expectRefusedEverywhere(error.UnsortedTerms, ruling3Index(&storage, &.{ "alpha", "gamma", "beta" }, claimed));
        const owned = try encodeAlloc(std.testing.allocator, ruling3Index(&storage, &.{ "alpha", "beta", "gamma" }, claimed));
        std.testing.allocator.free(owned);
    }
}


// ===================================================================== v3 ==

fn inspectV3(encoded: []const u8, expected_version: u16) DecodeError!Header {
    var cursor = Cursor{ .bytes = encoded, .offset = magic_v3.len };
    if (try cursor.readU16() != expected_version) return error.UnsupportedVersion;
    const flags = try cursor.readU16();
    // Bit 0 (XXH3-64) is required, bit 1 names sections 4 and 5; v4
    // (S6-T8) requires both.
    if (flags & ~(checksum.flag_xxh3 | flag_positions_v3) != 0 or flags & checksum.flag_xxh3 == 0) return error.UnsupportedFlags;
    if (expected_version == version_v4 and flags != checksum.flag_xxh3 | flag_positions_v3) return error.UnsupportedFlags;
    const document_count = try castToUsize(try cursor.readU32());
    const term_count = try castToUsize(try cursor.readU32());
    const posting_count = try castToUsize(try cursor.readU64());
    const average_document_length: f32 = @bitCast(try cursor.readU32());
    if (!std.math.isFinite(average_document_length) or average_document_length < 0) return error.InvalidAverageDocumentLength;
    const document_lengths_bytes = try castToUsize(try cursor.readU64());
    const dictionary_bytes = try castToUsize(try cursor.readU64());
    const postings_bytes = try castToUsize(try cursor.readU64());
    const positions_bytes = try castToUsize(try cursor.readU64());
    const offsets_bytes = try castToUsize(try cursor.readU64());
    const term_text_bytes = try castToUsize(try cursor.readU64());
    const expected_checksum = try cursor.readU64();
    std.debug.assert(cursor.offset == header_length_v3);
    var expected_total = try decodeCheckedAdd(header_length_v3, document_lengths_bytes);
    expected_total = try decodeCheckedAdd(expected_total, dictionary_bytes);
    expected_total = try decodeCheckedAdd(expected_total, postings_bytes);
    expected_total = try decodeCheckedAdd(expected_total, positions_bytes);
    expected_total = try decodeCheckedAdd(expected_total, offsets_bytes);
    if (encoded.len < expected_total) return error.Truncated;
    if (encoded.len > expected_total) return error.TrailingData;
    const actual_checksum = checksum.compute(.xxh3_64, encoded[0 .. header_length_v3 - 8], encoded[header_length_v3..]);
    if (actual_checksum != expected_checksum) return error.ChecksumMismatch;
    const positions_flag = flags & flag_positions_v3 != 0;
    // Bounds every count implies: a varint is 1 to 5 bytes, a posting at
    // least one byte, a term at least one byte of text and four of entry.
    if (!positions_flag and (positions_bytes != 0 or offsets_bytes != 0)) return error.InvalidSectionLength;
    if (document_count > std.math.maxInt(u32) / 2) return error.InvalidSectionLength;
    if (document_lengths_bytes < document_count or document_lengths_bytes > try decodeCheckedMultiply(document_count, 5)) return error.InvalidSectionLength;
    if (postings_bytes < posting_count or term_text_bytes < term_count or dictionary_bytes < try decodeCheckedMultiply(term_count, 5)) return error.InvalidSectionLength;
    if (posting_count < term_count) return error.InvalidSectionLength;
    // The shared-prefix cap bounds the decoded text by the section: every
    // term is at most `max_shared_v3` bytes from its predecessor plus its
    // suffix, which is in the dictionary.
    if (term_text_bytes > try decodeCheckedAdd(try decodeCheckedMultiply(term_count, max_shared_v3), dictionary_bytes)) return error.InvalidSectionLength;
    return .{
        .version = expected_version,
        .document_count = document_count,
        .term_count = term_count,
        .posting_count = posting_count,
        .average_document_length = average_document_length,
        .document_lengths_bytes = document_lengths_bytes,
        .dictionary_bytes = dictionary_bytes,
        .postings_bytes = postings_bytes,
        .positions_bytes = positions_bytes,
        .offsets_bytes = offsets_bytes,
        .checksum = expected_checksum,
        .checksum_kind = .xxh3_64,
        .positions_flag = positions_flag,
        .term_text_bytes = term_text_bytes,
    };
}

fn decodeV3(
    encoded: []const u8,
    header: Header,
    term_output: []postings.TermEntry,
    posting_output: []postings.Posting,
    document_length_output: []u32,
    options: DecodeOptions,
) DecodeError!postings.Index {
    if (term_output.len < header.term_count) return error.TermCapacityTooSmall;
    if (posting_output.len < header.posting_count) return error.PostingCapacityTooSmall;
    if (document_length_output.len < header.document_count) return error.DocumentLengthCapacityTooSmall;
    const term_text = options.term_text orelse if (options.term_text_allocator) |a| try a.alloc(u8, header.term_text_bytes) else return error.TermCapacityTooSmall;
    if (term_text.len < header.term_text_bytes) return error.TermCapacityTooSmall;
    const document_count: u32 = @intCast(header.document_count);

    var payload = Cursor{ .bytes = encoded, .offset = header_length_v3 };
    const document_length_bytes = try payload.take(header.document_lengths_bytes);
    const dictionary_bytes = try payload.take(header.dictionary_bytes);
    const posting_bytes = try payload.take(header.postings_bytes);
    const positions_bytes = try payload.take(header.positions_bytes);
    const offsets_bytes = try payload.take(header.offsets_bytes);
    if (payload.offset != encoded.len) return error.TrailingData;

    // Section 1: one varint per document.
    var at: usize = 0;
    for (document_length_output[0..header.document_count]) |*length| {
        length.* = postings.readVarint(document_length_bytes, &at) orelse return error.InvalidSectionLength;
    }
    if (at != document_length_bytes.len) return error.InvalidSectionLength;

    // Sections 2 and 3: front-coded terms in strictly increasing byte order,
    // each followed by its list.
    at = 0;
    var text_at: usize = 0;
    var previous: []const u8 = &.{};
    var posting_start: usize = 0;
    var coded_start: usize = 0;
    for (term_output[0..header.term_count], 0..) |*entry, term_index| {
        const shared = postings.readVarint(dictionary_bytes, &at) orelse return error.InvalidTerm;
        const suffix_length = postings.readVarint(dictionary_bytes, &at) orelse return error.InvalidTerm;
        if (shared > previous.len or shared > max_shared_v3 or suffix_length == 0) return error.InvalidTerm;
        if (dictionary_bytes.len - at < suffix_length) return error.InvalidTerm;
        const suffix = dictionary_bytes[at..][0..suffix_length];
        at += suffix_length;
        const term_length = @as(usize, shared) + suffix_length;
        if (header.term_text_bytes - text_at < term_length) return error.InvalidSectionLength;
        const term = term_text[text_at..][0..term_length];
        std.mem.copyForwards(u8, term[0..shared], previous[0..shared]);
        @memcpy(term[shared..], suffix);
        text_at += term_length;
        // Strictly after the previous term, and `shared` its whole common
        // prefix unless capped: below the cap and the previous length, the
        // next byte must rise; at the cap, the whole terms are compared.
        if (term_index != 0) {
            if (shared < previous.len and shared < max_shared_v3) {
                if (suffix[0] <= previous[shared]) return error.UnsortedTerms;
            } else if (shared == max_shared_v3 and shared < previous.len) {
                if (std.mem.order(u8, previous, term) != .lt) return error.UnsortedTerms;
            }
        }
        const document_frequency = postings.readVarint(dictionary_bytes, &at) orelse return error.InvalidTerm;
        const coded_length = postings.readVarint(dictionary_bytes, &at) orelse return error.InvalidTerm;
        if (document_frequency == 0 or document_frequency > document_count) return error.DocumentFrequencyMismatch;
        if (coded_length < document_frequency) return error.InvalidPostingRange;
        if (header.posting_count - posting_start < document_frequency) return error.InvalidPostingRange;
        if (posting_bytes.len - coded_start < coded_length) return error.InvalidPostingRange;
        entry.* = .{
            .term = term,
            .document_frequency = document_frequency,
            .postings_start = posting_start,
            .postings_length = document_frequency,
        };
        postings.decodeList(posting_bytes[coded_start..][0..coded_length], document_frequency, document_count, posting_output[posting_start..][0..document_frequency]) catch return error.InvalidPosting;
        posting_start += document_frequency;
        coded_start += coded_length;
        previous = term;
    }
    if (at != dictionary_bytes.len or text_at != header.term_text_bytes) return error.InvalidSectionLength;
    if (posting_start != header.posting_count or coded_start != posting_bytes.len) return error.InvalidPostingRange;

    const index = postings.Index{
        .terms = term_output[0..header.term_count],
        .postings = posting_output[0..header.posting_count],
        .document_lengths = document_length_output[0..header.document_count],
        .average_document_length = header.average_document_length,
        .positions = if (header.positions_flag) .{
            .positions = positions_bytes,
            .offsets = offsets_bytes,
            .coding = if (header.version == version_v4) .one_byte else .pairs,
        } else null,
        .sorted_terms = true,
    };
    if (header.positions_flag and options.validate_positions) try validatePositions(index.terms, index.postings, index.document_lengths, index.positions.?);
    return index;
}

/// S6-T48: `decodeV3` without the arrays. The same walk (`Stream.next` is
/// `decodeV3`'s loop body, `Stream.finish` its checks after it) runs every
/// check at open and records, every `dictionary_block_terms` terms, where the
/// block starts and its first term in full; each list is decoded into one
/// reusable buffer and dropped.
fn openEncoded(
    encoded: []const u8,
    header: Header,
    document_length_output: []u32,
    options: DecodeOptions,
    target: EncodedTarget,
) DecodeError!postings.Index {
    const allocator = target.allocator;
    var stream = try Stream.open(encoded, header, document_length_output, allocator);
    defer stream.deinit();
    const out = allocator.alloc(postings.Posting, header.document_count) catch return error.OutOfMemory;
    defer allocator.free(out);
    var blocks = std.ArrayList(postings.Dictionary.Block).empty;
    errdefer blocks.deinit(allocator);
    var texts = std.ArrayList(u8).empty;
    errdefer texts.deinit(allocator);
    var max_term: usize = 0;
    // S6-T78: the one check of the later walks' cursor that `stream.next`
    // does not make.
    var later_walk_refuses = false;
    while (true) {
        const entry_at = stream.at;
        const coded_at = stream.coded_start;
        const ordinal = stream.term_index;
        const entry = (try stream.next(out)) orelse break;
        max_term = @max(max_term, entry.term.len);
        if (!std.unicode.utf8ValidateSlice(entry.term)) later_walk_refuses = true;
        if (ordinal % postings.dictionary_block_terms == 0) {
            if (texts.items.len + entry.term.len > std.math.maxInt(u32)) return error.InvalidSectionLength;
            blocks.append(allocator, .{
                .entry_at = entry_at,
                .coded_at = coded_at,
                .text_at = @intCast(texts.items.len),
                .text_len = @intCast(entry.term.len),
            }) catch return error.OutOfMemory;
            texts.appendSlice(allocator, entry.term) catch return error.OutOfMemory;
        }
    }
    try stream.finish();
    const block_slice = blocks.toOwnedSlice(allocator) catch return error.OutOfMemory;
    errdefer allocator.free(block_slice);
    const text_slice = texts.toOwnedSlice(allocator) catch return error.OutOfMemory;
    errdefer allocator.free(text_slice);
    const dictionary = allocator.create(postings.Dictionary) catch return error.OutOfMemory;
    dictionary.* = .{
        .io = target.io,
        .allocator = allocator,
        .entries = stream.dictionary,
        .coded = stream.coded,
        .document_count = stream.document_count,
        .term_count = header.term_count,
        .posting_count = header.posting_count,
        .max_term = max_term,
        .later_walk_refuses = later_walk_refuses,
        .blocks = block_slice,
        .first_text = text_slice,
    };
    var index = stream.view(document_length_output);
    index.dictionary = dictionary;
    if (header.positions_flag and options.validate_positions) validatePositionSections(index) catch |err| {
        // Ruling 32: the table and the text are freed by the `errdefer`s
        // above, and the cache holds nothing yet.
        allocator.destroy(dictionary);
        return err;
    };
    return index;
}

/// S6-T34 step 3: a `HYBLEX03` or `HYBLEX04` section read term by term, never
/// decoded whole. `decodeV3` turns the section into three arrays (a term
/// entry of 40 bytes and a posting of 8 for every one in the index); a writer
/// that merges the section with a batch walks it once, in order, so it needs
/// one term and its list at a time. `next` makes exactly the checks
/// `decodeV3` makes for a term, in its order and with its errors, and `finish`
/// the checks it makes after the last one, so a section `decodeV3` refuses is
/// refused here with the same error: `verify` is the whole of it, with no
/// array. `decodeV3` stays as the reference (the decoding path of every
/// reader, and of a writer over a section this does not take).
pub const Stream = struct {
    header: Header,
    document_count: u32,
    dictionary: []const u8,
    coded: []const u8,
    positions: []const u8,
    offsets: []const u8,
    at: usize = 0,
    text_at: usize = 0,
    posting_start: usize = 0,
    coded_start: usize = 0,
    term_index: usize = 0,
    previous: std.ArrayList(u8) = .empty,
    current: std.ArrayList(u8) = .empty,
    scratch: std.mem.Allocator,

    pub const Entry = struct {
        /// The term; valid until the next call of `next`.
        term: []const u8,
        document_frequency: u32,
        /// The term's decoded list: a slice of the `out` passed to `next`.
        postings: []const postings.Posting,
    };

    /// `decodeV3`'s work before its loops: the section's parts, and the
    /// document lengths decoded into `document_length_output` (at least
    /// `header.document_count` long). `header` is `inspect`'s.
    pub fn open(encoded: []const u8, header: Header, document_length_output: []u32, scratch: std.mem.Allocator) DecodeError!Stream {
        std.debug.assert(header.version == version_v3 or header.version == version_v4);
        if (document_length_output.len < header.document_count) return error.DocumentLengthCapacityTooSmall;
        var payload = Cursor{ .bytes = encoded, .offset = header_length_v3 };
        const document_length_bytes = try payload.take(header.document_lengths_bytes);
        const dictionary_bytes = try payload.take(header.dictionary_bytes);
        const posting_bytes = try payload.take(header.postings_bytes);
        const positions_bytes = try payload.take(header.positions_bytes);
        const offsets_bytes = try payload.take(header.offsets_bytes);
        if (payload.offset != encoded.len) return error.TrailingData;
        var at: usize = 0;
        for (document_length_output[0..header.document_count]) |*length| {
            length.* = postings.readVarint(document_length_bytes, &at) orelse return error.InvalidSectionLength;
        }
        if (at != document_length_bytes.len) return error.InvalidSectionLength;
        return .{
            .header = header,
            .document_count = @intCast(header.document_count),
            .dictionary = dictionary_bytes,
            .coded = posting_bytes,
            .positions = positions_bytes,
            .offsets = offsets_bytes,
            .scratch = scratch,
        };
    }

    pub fn deinit(stream: *Stream) void {
        stream.previous.deinit(stream.scratch);
        stream.current.deinit(stream.scratch);
    }

    /// Back to the first term.
    pub fn rewind(stream: *Stream) void {
        stream.at = 0;
        stream.text_at = 0;
        stream.posting_start = 0;
        stream.coded_start = 0;
        stream.term_index = 0;
        stream.previous.clearRetainingCapacity();
        stream.current.clearRetainingCapacity();
    }

    /// The next term and its list decoded into `out` (at least
    /// `header.document_count` long: a list is never longer), or null after
    /// the last term (call `finish`).
    pub fn next(stream: *Stream, out: []postings.Posting) DecodeError!?Entry {
        const header = stream.header;
        if (stream.term_index == header.term_count) return null;
        const dictionary_bytes = stream.dictionary;
        const previous = stream.previous.items;
        const shared = postings.readVarint(dictionary_bytes, &stream.at) orelse return error.InvalidTerm;
        const suffix_length = postings.readVarint(dictionary_bytes, &stream.at) orelse return error.InvalidTerm;
        if (shared > previous.len or shared > max_shared_v3 or suffix_length == 0) return error.InvalidTerm;
        if (dictionary_bytes.len - stream.at < suffix_length) return error.InvalidTerm;
        const suffix = dictionary_bytes[stream.at..][0..suffix_length];
        stream.at += suffix_length;
        const term_length = @as(usize, shared) + suffix_length;
        if (header.term_text_bytes - stream.text_at < term_length) return error.InvalidSectionLength;
        stream.current.clearRetainingCapacity();
        stream.current.appendSlice(stream.scratch, previous[0..shared]) catch return error.OutOfMemory;
        stream.current.appendSlice(stream.scratch, suffix) catch return error.OutOfMemory;
        const term = stream.current.items;
        stream.text_at += term_length;
        if (stream.term_index != 0) {
            if (shared < previous.len and shared < max_shared_v3) {
                if (suffix[0] <= previous[shared]) return error.UnsortedTerms;
            } else if (shared == max_shared_v3 and shared < previous.len) {
                if (std.mem.order(u8, previous, term) != .lt) return error.UnsortedTerms;
            }
        }
        const document_frequency = postings.readVarint(dictionary_bytes, &stream.at) orelse return error.InvalidTerm;
        const coded_length = postings.readVarint(dictionary_bytes, &stream.at) orelse return error.InvalidTerm;
        if (document_frequency == 0 or document_frequency > stream.document_count) return error.DocumentFrequencyMismatch;
        if (coded_length < document_frequency) return error.InvalidPostingRange;
        if (header.posting_count - stream.posting_start < document_frequency) return error.InvalidPostingRange;
        if (stream.coded.len - stream.coded_start < coded_length) return error.InvalidPostingRange;
        postings.decodeList(stream.coded[stream.coded_start..][0..coded_length], document_frequency, stream.document_count, out[0..document_frequency]) catch return error.InvalidPosting;
        stream.posting_start += document_frequency;
        stream.coded_start += coded_length;
        stream.term_index += 1;
        std.mem.swap(std.ArrayList(u8), &stream.previous, &stream.current);
        return .{ .term = stream.previous.items, .document_frequency = document_frequency, .postings = out[0..document_frequency] };
    }

    /// `decodeV3`'s checks after its last term.
    pub fn finish(stream: *Stream) DecodeError!void {
        if (stream.at != stream.dictionary.len or stream.text_at != stream.header.term_text_bytes) return error.InvalidSectionLength;
        if (stream.posting_start != stream.header.posting_count or stream.coded_start != stream.coded.len) return error.InvalidPostingRange;
    }

    /// Every check `decodeV3` makes of the dictionary and the lists
    /// (`validate_positions = false`, as a writer opens its previous
    /// generation), walked without an array; then back to the first term.
    pub fn verify(stream: *Stream, out: []postings.Posting) DecodeError!void {
        while (try stream.next(out)) |_| {}
        try stream.finish();
        stream.rewind();
    }

    /// The index `decodeV3` would return, but for its terms and postings,
    /// which stay empty: the document lengths, the average and the
    /// section-4 and 5 bytes.
    pub fn view(stream: *const Stream, document_lengths: []const u32) postings.Index {
        return .{
            .terms = &.{},
            .postings = &.{},
            .document_lengths = document_lengths[0..stream.header.document_count],
            .average_document_length = stream.header.average_document_length,
            .positions = if (stream.header.positions_flag) .{
                .positions = stream.positions,
                .offsets = stream.offsets,
                .coding = if (stream.header.version == version_v4) .one_byte else .pairs,
            } else null,
            .sorted_terms = true,
        };
    }
};

/// S6-T34 step 3: the sizes of a `HYBLEX04` section a writer has produced in
/// parts (`apply.zig`, the streamed merge), for `writeHeaderV4`.
pub const PartsV4 = struct {
    document_count: usize,
    term_count: usize,
    posting_count: usize,
    average_document_length: f32,
    lengths_bytes: usize,
    dictionary_bytes: usize,
    coded_bytes: usize,
    positions_bytes: usize,
    offsets_bytes: usize,
    term_text_bytes: usize,

    /// The section's whole length.
    pub fn total(parts: PartsV4) usize {
        return header_length_v3 + parts.lengths_bytes + parts.dictionary_bytes + parts.coded_bytes + parts.positions_bytes + parts.offsets_bytes;
    }
};

/// The 88-byte header `encodeV3AllocMarked` writes for an index with
/// positions at one byte per token, the checksum field zero; `sealV4` fills
/// it once the payload is in place.
pub fn writeHeaderV4(output: []u8, parts: PartsV4) void {
    var o: usize = 0;
    @memcpy(output[0..8], magic_v4);
    o = 8;
    writeU16(output, &o, version_v4);
    writeU16(output, &o, checksum.flag_xxh3 | flag_positions_v3);
    writeU32(output, &o, @intCast(parts.document_count));
    writeU32(output, &o, @intCast(parts.term_count));
    writeU64(output, &o, @intCast(parts.posting_count));
    writeU32(output, &o, @bitCast(parts.average_document_length));
    writeU64(output, &o, @intCast(parts.lengths_bytes));
    writeU64(output, &o, @intCast(parts.dictionary_bytes));
    writeU64(output, &o, @intCast(parts.coded_bytes));
    writeU64(output, &o, @intCast(parts.positions_bytes));
    writeU64(output, &o, @intCast(parts.offsets_bytes));
    writeU64(output, &o, @intCast(parts.term_text_bytes));
    writeU64(output, &o, 0);
    std.debug.assert(o == header_length_v3);
}

/// The checksum of a section whose header `writeHeaderV4` wrote and whose
/// payload is in place.
pub fn sealV4(output: []u8) void {
    const checksum_at = header_length_v3 - 8;
    var c: usize = checksum_at;
    writeU64(output, &c, checksum.compute(.xxh3_64, output[0..checksum_at], output[header_length_v3..]));
}

const ByteList = std.ArrayList(u8);

/// S6-T36 ruling 27, test builds only: the allocator the encoder's working
/// lists come from, so that a test can see them leak or fail. Null (and not
/// read at all outside a test build) means the page allocator.
pub var test_encoder_lists_allocator: ?std.mem.Allocator = null;

inline fn encoderListsAllocator() std.mem.Allocator {
    if (@import("builtin").is_test) {
        if (test_encoder_lists_allocator) |allocator| return allocator;
    }
    return std.heap.page_allocator;
}

/// Write `index` as `HYBLEX03` (positions when it carries them). Needs a
/// strictly sorted dictionary with term ranges contiguous in dictionary
/// order, every df >= 1 and fewer than 2^31 documents.
pub fn encodeV3Alloc(allocator: std.mem.Allocator, index: postings.Index) EncodeError![]u8 {
    return encodeV3AllocMarked(allocator, index, NoMarks{});
}

pub fn encodeV3AllocMarked(allocator: std.mem.Allocator, index: postings.Index, marks: anytype) EncodeError![]u8 {
    try validateIndexMarked(index, marks);
    if (index.document_lengths.len > std.math.maxInt(u32) / 2) return error.CountOverflow;
    var expected_start: usize = 0;
    for (index.terms, 0..) |entry, i| {
        if (i != 0 and std.mem.order(u8, index.terms[i - 1].term, entry.term) != .lt) return error.UnsortedTerms;
        if (entry.postings_start != expected_start or entry.postings_length == 0) return error.UnsortedTerms;
        expected_start += entry.postings_length;
    }
    if (expected_start != index.postings.len) return error.UnsortedTerms;

    // S6-T36: the three working lists are freed when this returns, which an
    // arena caller cannot do for blocks that are not its last: they come from
    // the page allocator, and only `output` from `allocator`.
    const tmp = encoderListsAllocator();
    var lengths = ByteList.empty;
    defer lengths.deinit(tmp);
    try lengths.ensureTotalCapacity(tmp, index.document_lengths.len + 16);
    for (index.document_lengths) |length| try postings.appendVarint(&lengths, tmp, length);

    var coded = ByteList.empty;
    defer coded.deinit(tmp);
    try coded.ensureTotalCapacity(tmp, index.postings.len * 2 + 16);
    var dictionary = ByteList.empty;
    defer dictionary.deinit(tmp);
    try dictionary.ensureTotalCapacity(tmp, index.terms.len * 8 + 16);
    var previous: []const u8 = &.{};
    var term_text: usize = 0;
    for (index.terms) |entry| {
        const before = coded.items.len;
        var last: u32 = 0;
        for (index.postings[entry.postings_start..][0..entry.postings_length], 0..) |posting, k| {
            const delta: u32 = if (k == 0) posting.document_index else posting.document_index - last;
            last = posting.document_index;
            const one: u32 = @intFromBool(posting.term_frequency == 1);
            try postings.appendVarint(&coded, tmp, (delta << 1) | one);
            if (one == 0) try postings.appendVarint(&coded, tmp, posting.term_frequency);
        }
        // The common prefix, capped at `max_shared_v3` (the suffix then
        // carries the rest of the term; nothing is truncated).
        var shared: usize = 0;
        const limit = @min(previous.len, entry.term.len, max_shared_v3);
        while (shared < limit and previous[shared] == entry.term[shared]) shared += 1;
        try postings.appendVarint(&dictionary, tmp, @intCast(shared));
        try postings.appendVarint(&dictionary, tmp, @intCast(entry.term.len - shared));
        try dictionary.appendSlice(tmp, entry.term[shared..]);
        try postings.appendVarint(&dictionary, tmp, entry.document_frequency);
        try postings.appendVarint(&dictionary, tmp, @intCast(coded.items.len - before));
        term_text += entry.term.len;
        previous = entry.term;
    }
    const positions_len = if (index.positions) |p| p.positions.len else 0;
    const offsets_len = if (index.positions) |p| p.offsets.len else 0;
    var total = header_length_v3;
    total = try checkedAdd(total, lengths.items.len);
    total = try checkedAdd(total, dictionary.items.len);
    total = try checkedAdd(total, coded.items.len);
    total = try checkedAdd(total, positions_len);
    total = try checkedAdd(total, offsets_len);
    const output = try allocator.alloc(u8, total);
    // S6-T8: section 5 at one byte per token makes the section `HYBLEX04`.
    const v4 = if (index.positions) |p| p.coding == .one_byte else false;
    @memcpy(output[0..8], if (v4) magic_v4 else magic_v3);
    var o: usize = 8;
    writeU16(output, &o, if (v4) version_v4 else version_v3);
    writeU16(output, &o, checksum.flag_xxh3 | (if (index.positions != null) flag_positions_v3 else 0));
    writeU32(output, &o, @intCast(index.document_lengths.len));
    writeU32(output, &o, @intCast(index.terms.len));
    writeU64(output, &o, @intCast(index.postings.len));
    writeU32(output, &o, @bitCast(index.average_document_length));
    writeU64(output, &o, @intCast(lengths.items.len));
    writeU64(output, &o, @intCast(dictionary.items.len));
    writeU64(output, &o, @intCast(coded.items.len));
    writeU64(output, &o, @intCast(positions_len));
    writeU64(output, &o, @intCast(offsets_len));
    writeU64(output, &o, @intCast(term_text));
    const checksum_at = o;
    writeU64(output, &o, 0);
    std.debug.assert(o == header_length_v3);
    for ([_][]const u8{ lengths.items, dictionary.items, coded.items }) |part| {
        @memcpy(output[o..][0..part.len], part);
        o += part.len;
    }
    if (index.positions) |p| {
        @memcpy(output[o..][0..p.positions.len], p.positions);
        o += p.positions.len;
        @memcpy(output[o..][0..p.offsets.len], p.offsets);
        o += p.offsets.len;
    }
    std.debug.assert(o == total);
    var c = checksum_at;
    writeU64(output, &c, checksum.compute(.xxh3_64, output[0..checksum_at], output[header_length_v3..]));
    return output;
}

/// `index` (a `lexical_build.build` index: first-seen dictionary order) with
/// its dictionary sorted by bytes and its postings term-major in that order,
/// for the v3 writer. Term bytes are not copied.
pub fn sortedForV3(allocator: std.mem.Allocator, index: postings.Index) !postings.Index {
    if (index.sorted_terms) return index;
    const order = try allocator.alloc(u32, index.terms.len);
    defer allocator.free(order);
    for (order, 0..) |*slot, i| slot.* = @intCast(i);
    std.mem.sort(u32, order, index.terms, struct {
        fn less(terms: []const postings.TermEntry, a: u32, b: u32) bool {
            return std.mem.order(u8, terms[a].term, terms[b].term) == .lt;
        }
    }.less);
    const terms = try allocator.alloc(postings.TermEntry, index.terms.len);
    const values = try allocator.alloc(postings.Posting, index.postings.len);
    var at: usize = 0;
    for (order, terms) |old, *entry| {
        const source = index.terms[old];
        @memcpy(values[at..][0..source.postings_length], index.postings[source.postings_start..][0..source.postings_length]);
        entry.* = .{ .term = source.term, .document_frequency = source.document_frequency, .postings_start = at, .postings_length = source.postings_length };
        at += source.postings_length;
    }
    var out = index;
    out.terms = terms;
    out.postings = values;
    out.sorted_terms = true;
    return out;
}

// ============================================================ v3 tests ==

fn v3Fixture(arena: std.mem.Allocator) !postings.Index {
    // Three documents; "alpha" in 0 (tf 1) and 2 (tf 3), "alps" in 1,
    // "beta" in all three: gaps, tf 1 and tf > 1, a shared prefix.
    const terms = try arena.alloc(postings.TermEntry, 3);
    terms[0] = .{ .term = "alpha", .document_frequency = 2, .postings_start = 0, .postings_length = 2 };
    terms[1] = .{ .term = "alps", .document_frequency = 1, .postings_start = 2, .postings_length = 1 };
    terms[2] = .{ .term = "beta", .document_frequency = 3, .postings_start = 3, .postings_length = 3 };
    const values = try arena.dupe(postings.Posting, &.{
        .{ .document_index = 0, .term_frequency = 1 }, .{ .document_index = 2, .term_frequency = 3 },
        .{ .document_index = 1, .term_frequency = 1 },
        .{ .document_index = 0, .term_frequency = 1 }, .{ .document_index = 1, .term_frequency = 2 }, .{ .document_index = 2, .term_frequency = 1 },
    });
    const lengths = try arena.dupe(u32, &.{ 2, 3, 5 });
    return .{ .terms = terms, .postings = values, .document_lengths = lengths, .average_document_length = 10.0 / 3.0, .sorted_terms = true };
}

fn rechecksumV3(encoded: []u8) void {
    var offset: usize = header_length_v3 - 8;
    writeU64(encoded, &offset, checksum.compute(.xxh3_64, encoded[0 .. header_length_v3 - 8], encoded[header_length_v3..]));
}

const V3Buffers = struct {
    terms: [64]postings.TermEntry = undefined,
    values: [128]postings.Posting = undefined,
    lengths: [128]u32 = undefined,
    text: [1024]u8 = undefined,
};

fn decodeV3Test(encoded: []const u8, buffers: *V3Buffers) DecodeError!postings.Index {
    const header = try inspect(encoded);
    if (header.term_text_bytes > buffers.text.len or header.term_count > buffers.terms.len or header.posting_count > buffers.values.len or header.document_count > buffers.lengths.len) return error.TermCapacityTooSmall;
    return decodeWith(encoded, &buffers.terms, &buffers.values, &buffers.lengths, .{ .inspected = header, .term_text = &buffers.text });
}

test "S6-T4: HYBLEX03 round trip, with and without positions" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    for ([_]postings.Index{ try v3Fixture(arena), try positionalFixture(arena) }) |index| {
        const encoded = try encodeV3Alloc(arena, index);
        try std.testing.expectEqualStrings(magic_v3, encoded[0..8]);
        var buffers: V3Buffers = .{};
        const decoded = try decodeV3Test(encoded, &buffers);
        try std.testing.expectEqual(index.positions != null, decoded.positions != null);
        try std.testing.expectEqualSlices(u32, index.document_lengths, decoded.document_lengths);
        try std.testing.expectEqualSlices(postings.Posting, index.postings, decoded.postings);
        try std.testing.expectEqual(index.terms.len, decoded.terms.len);
        for (index.terms, decoded.terms) |a, b| {
            try std.testing.expectEqualStrings(a.term, b.term);
            try std.testing.expectEqual(a.document_frequency, b.document_frequency);
            try std.testing.expectEqual(a.postings_start, b.postings_start);
        }
        if (index.positions) |p| {
            try std.testing.expectEqualSlices(u8, p.positions, decoded.positions.?.positions);
            try validatePositionSections(decoded);
        }
    }
}

test "S6-T4: HYBLEX03 damage is refused (checksum, truncation, zero gap, prefix, counts)" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const good = try encodeV3Alloc(arena, try v3Fixture(arena));
    const header = try inspect(good);
    var buffers: V3Buffers = .{};
    const dictionary_at = header_length_v3 + header.document_lengths_bytes;
    const postings_at = dictionary_at + header.dictionary_bytes;

    // A flipped payload byte without a new checksum.
    var bytes = try arena.dupe(u8, good);
    bytes[postings_at] ^= 1;
    try std.testing.expectError(error.ChecksumMismatch, decodeV3Test(bytes, &buffers));
    // Truncated and extended.
    try std.testing.expectError(error.Truncated, decodeV3Test(good[0 .. good.len - 1], &buffers));
    try std.testing.expectError(error.Truncated, decodeV3Test(good[0..40], &buffers));
    // "alpha": postings (0<<1|1) then (2<<1|0) tf 3; make the second gap 0.
    bytes = try arena.dupe(u8, good);
    try std.testing.expectEqual(@as(u8, 1), bytes[postings_at]);
    try std.testing.expectEqual(@as(u8, 4), bytes[postings_at + 1]);
    bytes[postings_at + 1] = 0;
    rechecksumV3(bytes);
    try std.testing.expectError(error.InvalidPosting, decodeV3Test(bytes, &buffers));
    // A document past the count: gap 3 from document 0.
    bytes = try arena.dupe(u8, good);
    bytes[postings_at + 1] = 6;
    rechecksumV3(bytes);
    try std.testing.expectError(error.InvalidPosting, decodeV3Test(bytes, &buffers));
    // tf 1 stored explicitly (low bit 0, then tf varint 1).
    bytes = try arena.dupe(u8, good);
    bytes[postings_at + 2] = 1;
    rechecksumV3(bytes);
    try std.testing.expectError(error.InvalidPosting, decodeV3Test(bytes, &buffers));
    // "alps" shares 3 bytes with "alpha"; claim 6 (longer than "alpha").
    bytes = try arena.dupe(u8, good);
    const second_entry = dictionary_at + 2 + 5 + 2;
    try std.testing.expectEqual(@as(u8, 3), bytes[second_entry]);
    bytes[second_entry] = 6;
    rechecksumV3(bytes);
    try std.testing.expectError(error.InvalidTerm, decodeV3Test(bytes, &buffers));
    // Claim 2 shared bytes: "al" + "s" < "alpha", out of order.
    bytes = try arena.dupe(u8, good);
    bytes[second_entry] = 2;
    rechecksumV3(bytes);
    try std.testing.expect(std.meta.isError(decodeV3Test(bytes, &buffers)));
    // A posting count too large, a term count too large.
    bytes = try arena.dupe(u8, good);
    bytes[20] += 1;
    rechecksumV3(bytes);
    try std.testing.expect(std.meta.isError(decodeV3Test(bytes, &buffers)));
    bytes = try arena.dupe(u8, good);
    bytes[16] += 1;
    rechecksumV3(bytes);
    try std.testing.expect(std.meta.isError(decodeV3Test(bytes, &buffers)));
    // An unknown flag, and the XXH3 flag cleared.
    bytes = try arena.dupe(u8, good);
    bytes[10] |= 4;
    rechecksumV3(bytes);
    try std.testing.expectError(error.UnsupportedFlags, decodeV3Test(bytes, &buffers));
    bytes[10] = 0;
    rechecksumV3(bytes);
    try std.testing.expectError(error.UnsupportedFlags, decodeV3Test(bytes, &buffers));
}

test "S6-T4: flipping any byte of a small HYBLEX03 section never crashes the reader" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var refused: usize = 0;
    var accepted: usize = 0;
    var unsealed: usize = 0;
    // S6-T4 rework: the last two end in a list longer than its df (the
    // verifier's P3 shape), so a flip of the last `list bytes` understates it.
    for ([_]postings.Index{ try v3Fixture(arena), try positionalFixture(arena), try sharedPrefixFixture(arena, 300), try lastListSmallFixture(arena), try lastListPositionalFixture(arena) }) |index| {
        const good = try encodeV3Alloc(arena, index);
        const bytes = try arena.dupe(u8, good);
        for (0..good.len) |at| {
            for ([_]u8{ 0x01, 0x02, 0x10, 0x80, 0xff }) |mask| {
                @memcpy(bytes, good);
                bytes[at] ^= mask;
                var buffers: V3Buffers = .{};
                // Without a new checksum every flip is refused.
                if (decodeV3Test(bytes, &buffers)) |_| unsealed += 1 else |_| {}
                if (at >= header_length_v3 - 8 and at < header_length_v3) continue;
                rechecksumV3(bytes);
                if (decodeV3Test(bytes, &buffers)) |decoded| {
                    // An accepted flip is another well-formed section (a
                    // changed tf, letter or length): it re-encodes to exactly
                    // these bytes, so nothing was read that is not there.
                    if (decoded.positions != null) validatePositionSections(decoded) catch {};
                    try std.testing.expectEqualSlices(u8, bytes, try encodeV3Alloc(arena, decoded));
                    accepted += 1;
                } else |_| refused += 1;
            }
        }
    }
    try std.testing.expectEqual(@as(usize, 0), unsealed);
    try std.testing.expect(refused > 0 and accepted > 0);
    std.debug.print("S6-T4 byte flips: {d} resealed flips, {d} refused, {d} accepted (each re-encodes to its own bytes); every unsealed flip refused\n", .{ refused + accepted, refused, accepted });

    // S6-T4 second rework (Q1): one byte left over after the last document's
    // offsets, sealed into section 5's length and the checksum, is refused
    // whatever its value.
    var leftover: usize = 0;
    for ([_]postings.Index{ try positionalFixture(arena), try lastListPositionalFixture(arena) }) |index| {
        const extra = try editV3(arena, try encodeV3Alloc(arena, index), .{ .offsets_extra = 1 });
        for ([_]u8{ 0x00, 0x01, 0x02, 0x10, 0x7f, 0x80, 0xff }) |value| {
            extra[extra.len - 1] = value;
            rechecksumV3(extra);
            var buffers: V3Buffers = .{};
            try std.testing.expectError(error.InvalidPositions, decodeV3Test(extra, &buffers));
            leftover += 1;
        }
    }
    std.debug.print("S6-T4 byte flips: {d} sections with a byte after the last offsets, all refused\n", .{leftover});
}

/// The decoding path's checks of a writer's previous section
/// (`validate_positions = false`), as an error or nothing.
fn decodedForWriter(encoded: []const u8, buffers: *V3Buffers) DecodeError!postings.Index {
    const header = try inspect(encoded);
    if (header.term_text_bytes > buffers.text.len or header.term_count > buffers.terms.len or header.posting_count > buffers.values.len or header.document_count > buffers.lengths.len) return error.TermCapacityTooSmall;
    return decodeWith(encoded, &buffers.terms, &buffers.values, &buffers.lengths, .{ .validate_positions = false, .inspected = header, .term_text = &buffers.text });
}

/// `Stream`'s: open, walk every term, the checks after the last.
fn streamedForWriter(encoded: []const u8, buffers: *V3Buffers) DecodeError!void {
    const header = try inspect(encoded);
    if (header.term_text_bytes > buffers.text.len or header.term_count > buffers.terms.len or header.posting_count > buffers.values.len or header.document_count > buffers.lengths.len) return error.TermCapacityTooSmall;
    var stream = try Stream.open(encoded, header, &buffers.lengths, std.testing.allocator);
    defer stream.deinit();
    try stream.verify(&buffers.values);
}

test "S6-T34: a streamed section is refused with the error the decoding path gives, and a section both accept gives the same terms and lists" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var refused: usize = 0;
    var accepted: usize = 0;
    var terms_read: usize = 0;
    for ([_]postings.Index{ try v3Fixture(arena), try positionalFixture(arena), try sharedPrefixFixture(arena, 300), try lastListSmallFixture(arena), try lastListPositionalFixture(arena) }) |index| {
        const good = try encodeV3Alloc(arena, index);
        const bytes = try arena.dupe(u8, good);
        for (0..good.len) |at| {
            for ([_]u8{ 0x01, 0x02, 0x10, 0x80, 0xff }) |mask| {
                @memcpy(bytes, good);
                bytes[at] ^= mask;
                // Re-sealed (a flip inside the checksum itself is left as it is, refused by both).
                if (at < header_length_v3 - 8 or at >= header_length_v3) rechecksumV3(bytes);
                var decode_buffers: V3Buffers = .{};
                var stream_buffers: V3Buffers = .{};
                const decoded = decodedForWriter(bytes, &decode_buffers);
                if (decoded) |index_read| {
                    try streamedForWriter(bytes, &stream_buffers);
                    // The same terms and lists, term by term.
                    const header = try inspect(bytes);
                    var stream = try Stream.open(bytes, header, &stream_buffers.lengths, std.testing.allocator);
                    defer stream.deinit();
                    var k: usize = 0;
                    while (try stream.next(&stream_buffers.values)) |entry| : (k += 1) {
                        try std.testing.expectEqualStrings(index_read.terms[k].term, entry.term);
                        try std.testing.expectEqual(index_read.terms[k].document_frequency, entry.document_frequency);
                        try std.testing.expectEqualSlices(postings.Posting, index_read.postings[index_read.terms[k].postings_start..][0..index_read.terms[k].postings_length], entry.postings);
                    }
                    try std.testing.expectEqual(index_read.terms.len, k);
                    try stream.finish();
                    try std.testing.expectEqualSlices(u32, index_read.document_lengths, stream_buffers.lengths[0..header.document_count]);
                    terms_read += k;
                    accepted += 1;
                } else |expected| {
                    try std.testing.expectError(expected, streamedForWriter(bytes, &stream_buffers));
                    refused += 1;
                }
            }
        }
    }
    try std.testing.expect(refused > 0 and accepted > 0);
    std.debug.print("S6-T34 Stream against decodeV3: {d} re-sealed flips, {d} refused with the same error, {d} accepted with the same {d} terms and lists\n", .{ refused + accepted, refused, accepted, terms_read });
}

// ---- S6-T4 rework: the last element of each section (the verifier's P3) --

/// The verifier's P3 shape: the last term ("zzzz", df 2, one posting with
/// tf 3) has a 3-byte list, so its `list bytes` can be one short and still
/// not below its df.
fn lastListSmallFixture(arena: std.mem.Allocator) !postings.Index {
    const terms = try arena.alloc(postings.TermEntry, 2);
    terms[0] = .{ .term = "alpha", .document_frequency = 1, .postings_start = 0, .postings_length = 1 };
    terms[1] = .{ .term = "zzzz", .document_frequency = 2, .postings_start = 1, .postings_length = 2 };
    const values = try arena.dupe(postings.Posting, &.{
        .{ .document_index = 0, .term_frequency = 1 },
        .{ .document_index = 0, .term_frequency = 1 }, .{ .document_index = 1, .term_frequency = 3 },
    });
    return .{ .terms = terms, .postings = values, .document_lengths = try arena.dupe(u32, &.{ 2, 3 }), .average_document_length = 2.5, .sorted_terms = true };
}

/// Every last element longer than one byte: 70 documents, the last one 400
/// tokens long (a 2-byte varint ending section 1); the last term in every
/// document with tf 2 (a 140-byte list, so the last dictionary entry ends in
/// a 2-byte `list bytes`, 0x8C 0x01).
fn lastListLargeFixture(arena: std.mem.Allocator) !postings.Index {
    const documents = 70;
    const terms = try arena.alloc(postings.TermEntry, 2);
    terms[0] = .{ .term = "alpha", .document_frequency = 1, .postings_start = 0, .postings_length = 1 };
    terms[1] = .{ .term = "zzzz", .document_frequency = documents, .postings_start = 1, .postings_length = documents };
    const values = try arena.alloc(postings.Posting, documents + 1);
    values[0] = .{ .document_index = 0, .term_frequency = 1 };
    for (values[1..], 0..) |*posting, d| posting.* = .{ .document_index = @intCast(d), .term_frequency = 2 };
    const lengths = try arena.alloc(u32, documents);
    @memset(lengths, 3);
    lengths[documents - 1] = 400;
    return .{ .terms = terms, .postings = values, .document_lengths = lengths, .average_document_length = (69.0 * 3.0 + 400.0) / 70.0, .sorted_terms = true };
}

/// A content section (positions and offsets) whose last term, "zebra", has
/// tf 2 and tf 3: a 4-byte list for df 2.
fn lastListPositionalFixture(arena: std.mem.Allocator) !postings.Index {
    const analyzer_v2 = @import("analyzer_v2.zig");
    const hybrid = @import("hybrid.zig");
    const lexical_build = @import("lexical_build.zig");
    const documents = [_]hybrid.Document{
        .{ .id = "a", .text = "alpha zebra zebra" },
        .{ .id = "b", .text = "zebra beta zebra zebra" },
    };
    var lists: [documents.len][]const @import("analysis.zig").PositionedToken = undefined;
    for (documents, 0..) |document, i| lists[i] = try analyzer_v2.tokenizePositioned(arena, document.text);
    // v2's section 5, as `HYBLEX03` carries it (S6-T8: the writer's is v4's).
    return postings.withOffsetsCoding(arena, try sortedForV3(arena, try lexical_build.buildPositional(arena, &documents, &lists)), .pairs);
}

/// What to change in an encoded `HYBLEX03` section: the last term's `list
/// bytes` (re-encoded as a varint), and bytes added at or cut from the end of
/// sections 1, 2 and 3. Every header length and the checksum follow, so only
/// the rule under test is broken.
const V3Edit = struct {
    last_list_delta: i64 = 0,
    lengths_extra: usize = 0,
    lengths_cut: usize = 0,
    dictionary_extra: usize = 0,
    dictionary_cut: usize = 0,
    postings_extra: usize = 0,
    /// Bytes appended after section 5 (the last section of a positional one).
    offsets_extra: usize = 0,
};

fn editV3(arena: std.mem.Allocator, good: []const u8, edit: V3Edit) ![]u8 {
    const header = try inspect(good);
    var at: usize = header_length_v3;
    const lengths = good[at..][0..header.document_lengths_bytes];
    at += lengths.len;
    const dictionary = good[at..][0..header.dictionary_bytes];
    at += dictionary.len;
    const coded = good[at..][0..header.postings_bytes];
    at += coded.len;
    const rest = good[at..];

    // Walk the dictionary to the last entry's `list bytes`.
    var walk: usize = 0;
    var last_at: usize = 0;
    var last_value: u32 = 0;
    for (0..header.term_count) |_| {
        _ = postings.readVarint(dictionary, &walk).?;
        const suffix = postings.readVarint(dictionary, &walk).?;
        walk += suffix;
        _ = postings.readVarint(dictionary, &walk).?;
        last_at = walk;
        last_value = postings.readVarint(dictionary, &walk).?;
    }
    std.debug.assert(walk == dictionary.len);
    var new_dictionary = ByteList.empty;
    try new_dictionary.appendSlice(arena, dictionary[0..last_at]);
    try postings.appendVarint(&new_dictionary, arena, @intCast(@as(i64, last_value) + edit.last_list_delta));
    try new_dictionary.appendNTimes(arena, 0, edit.dictionary_extra);
    new_dictionary.items.len -= edit.dictionary_cut;

    var out = ByteList.empty;
    try out.appendSlice(arena, good[0..header_length_v3]);
    try out.appendSlice(arena, lengths[0 .. lengths.len - edit.lengths_cut]);
    try out.appendNTimes(arena, 1, edit.lengths_extra);
    try out.appendSlice(arena, new_dictionary.items);
    try out.appendSlice(arena, coded);
    try out.appendNTimes(arena, 1, edit.postings_extra);
    try out.appendSlice(arena, rest);
    try out.appendNTimes(arena, 0, edit.offsets_extra);
    var offset: usize = 32;
    writeU64(out.items, &offset, @intCast(lengths.len - edit.lengths_cut + edit.lengths_extra));
    writeU64(out.items, &offset, @intCast(new_dictionary.items.len));
    writeU64(out.items, &offset, @intCast(coded.len + edit.postings_extra));
    if (edit.offsets_extra != 0) {
        std.debug.assert(header.positions_flag);
        offset = 64;
        writeU64(out.items, &offset, @intCast(header.offsets_bytes + edit.offsets_extra));
    }
    rechecksumV3(out.items);
    return out.items;
}

test "S6-T4 rework: the last list, the last dictionary entry and the last document length are held to their sections" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const fixtures = [_]postings.Index{ try lastListSmallFixture(arena), try lastListLargeFixture(arena), try lastListPositionalFixture(arena) };
    for (fixtures) |index| {
        const good = try encodeV3Alloc(arena, index);
        var buffers: V3Buffers = .{};
        // The shape under test: the last term's list is longer than its df.
        const last = index.terms[index.terms.len - 1];
        const decoded = try decodeV3Test(good, &buffers);
        try std.testing.expectEqualSlices(postings.Posting, index.postings, decoded.postings);
        try std.testing.expectEqualSlices(u32, index.document_lengths, decoded.document_lengths);
        try std.testing.expectEqualStrings(last.term, decoded.terms[decoded.terms.len - 1].term);
        try std.testing.expectEqualSlices(u8, good, try editV3(arena, good, .{}));
        try std.testing.expect(try lastListBytes(good) > last.document_frequency);

        // The last term's `list bytes` one short (still not below its df):
        // its list cannot hold its df postings.
        try std.testing.expectError(error.InvalidPosting, decodeV3Test(try editV3(arena, good, .{ .last_list_delta = -1 }), &buffers));
        // One long, with a byte added to section 3 so the sums agree: the
        // list has a byte left over.
        try std.testing.expectError(error.InvalidPosting, decodeV3Test(try editV3(arena, good, .{ .last_list_delta = 1, .postings_extra = 1 }), &buffers));
        // One long without that byte: past the end of section 3.
        try std.testing.expectError(error.InvalidPostingRange, decodeV3Test(try editV3(arena, good, .{ .last_list_delta = 1 }), &buffers));
        // A byte in section 3 after the last list that no term claims.
        try std.testing.expectError(error.InvalidPostingRange, decodeV3Test(try editV3(arena, good, .{ .postings_extra = 1 }), &buffers));
        // A byte after the last dictionary entry; the last entry cut short.
        try std.testing.expectError(error.InvalidSectionLength, decodeV3Test(try editV3(arena, good, .{ .dictionary_extra = 1 }), &buffers));
        try std.testing.expectError(error.InvalidTerm, decodeV3Test(try editV3(arena, good, .{ .dictionary_cut = 1 }), &buffers));
        // A byte after the last document length; the last one cut short.
        try std.testing.expectError(error.InvalidSectionLength, decodeV3Test(try editV3(arena, good, .{ .lengths_extra = 1 }), &buffers));
        try std.testing.expectError(error.InvalidSectionLength, decodeV3Test(try editV3(arena, good, .{ .lengths_cut = 1 }), &buffers));
    }
    // The large fixture's last elements are multi-byte varints, so the cuts
    // above split a varint rather than drop a whole one.
    const large = try encodeV3Alloc(arena, fixtures[1]);
    const header = try inspect(large);
    try std.testing.expectEqualSlices(u8, &.{ 0x90, 0x03 }, large[header_length_v3 + header.document_lengths_bytes - 2 ..][0..2]);
    try std.testing.expectEqualSlices(u8, &.{ 0x8c, 0x01 }, large[header_length_v3 + header.document_lengths_bytes + header.dictionary_bytes - 2 ..][0..2]);
}

test "S6-T4 second rework (Q1): a byte left over after the last document's offsets is refused, v2 and v3, at open and lazily" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    for ([_]postings.Index{ try positionalFixture(arena), try lastListPositionalFixture(arena) }) |index| {
        // v3: section 5 is the last section, so the byte is the file's last.
        const good = try encodeV3Alloc(arena, index);
        const extra = try editV3(arena, good, .{ .offsets_extra = 1 });
        const header = try inspect(extra);
        try std.testing.expectEqual((try inspect(good)).offsets_bytes + 1, header.offsets_bytes);
        var buffers: V3Buffers = .{};
        _ = try decodeV3Test(good, &buffers);
        try std.testing.expectError(error.InvalidPositions, decodeV3Test(extra, &buffers));
        // The lazy path (`validate_positions = false` at open, checked at the
        // first `find`) refuses it the same way.
        const lazy = try decodeWith(extra, &buffers.terms, &buffers.values, &buffers.lengths, .{ .inspected = header, .term_text = &buffers.text, .validate_positions = false });
        try std.testing.expectError(error.InvalidPositions, validatePositionSections(lazy));

        // v2 (HYBLEX02), whose rule this is: the same byte, header and
        // checksum rewritten.
        var v2 = std.ArrayList(u8).empty;
        try v2.appendSlice(arena, try encodeAlloc(arena, index));
        try std.testing.expectEqualStrings(magic_v2, v2.items[0..8]);
        const v2_offsets = (try inspect(v2.items)).offsets_bytes;
        try v2.append(arena, 0);
        var at: usize = 64;
        writeU64(v2.items, &at, @intCast(v2_offsets + 1));
        rechecksum(v2.items);
        var terms: [64]postings.TermEntry = undefined;
        var values: [128]postings.Posting = undefined;
        var lengths: [128]u32 = undefined;
        try std.testing.expectError(error.InvalidPositions, decodeWith(v2.items, &terms, &values, &lengths, .{}));
    }
}

/// The last term's `list bytes` as written.
fn lastListBytes(good: []const u8) !u32 {
    const header = try inspect(good);
    const dictionary = good[header_length_v3 + header.document_lengths_bytes ..][0..header.dictionary_bytes];
    var walk: usize = 0;
    var value: u32 = 0;
    for (0..header.term_count) |_| {
        _ = postings.readVarint(dictionary, &walk).?;
        const suffix = postings.readVarint(dictionary, &walk).?;
        walk += suffix;
        _ = postings.readVarint(dictionary, &walk).?;
        value = postings.readVarint(dictionary, &walk).?;
    }
    return value;
}

/// Two terms that share `shared` bytes ("x" repeated, then "a" and "b"),
/// each in its own document.
fn sharedPrefixFixture(arena: std.mem.Allocator, shared: usize) !postings.Index {
    const first = try arena.alloc(u8, shared + 1);
    @memset(first, 'x');
    first[shared] = 'a';
    const second = try arena.dupe(u8, first);
    second[shared] = 'b';
    const terms = try arena.alloc(postings.TermEntry, 2);
    terms[0] = .{ .term = first, .document_frequency = 1, .postings_start = 0, .postings_length = 1 };
    terms[1] = .{ .term = second, .document_frequency = 1, .postings_start = 1, .postings_length = 1 };
    const values = try arena.dupe(postings.Posting, &.{ .{ .document_index = 0, .term_frequency = 1 }, .{ .document_index = 1, .term_frequency = 1 } });
    return .{ .terms = terms, .postings = values, .document_lengths = try arena.dupe(u32, &.{ 1, 1 }), .average_document_length = 1, .sorted_terms = true };
}

test "S6-T4 ruling 3: the writer caps a shared prefix at 255 bytes and never truncates a term" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    for ([_]usize{ 254, 255, 256, 300 }) |shared| {
        const index = try sharedPrefixFixture(arena, shared);
        const encoded = try encodeV3Alloc(arena, index);
        const header = try inspect(encoded);
        try std.testing.expectEqual(@as(usize, 2 * (shared + 1)), header.term_text_bytes);
        // The second entry: `shared` capped at 255, the suffix the rest.
        const dictionary = encoded[header_length_v3 + header.document_lengths_bytes ..][0..header.dictionary_bytes];
        var at: usize = 0;
        _ = postings.readVarint(dictionary, &at);
        const first_suffix = postings.readVarint(dictionary, &at).?;
        at += first_suffix + 2;
        try std.testing.expectEqual(@as(u32, @intCast(@min(shared, max_shared_v3))), postings.readVarint(dictionary, &at).?);
        try std.testing.expectEqual(@as(u32, @intCast(shared + 1 - @min(shared, max_shared_v3))), postings.readVarint(dictionary, &at).?);
        var buffers: V3Buffers = .{};
        const decoded = try decodeV3Test(encoded, &buffers);
        for (index.terms, decoded.terms) |a, b| try std.testing.expectEqualStrings(a.term, b.term);
        try std.testing.expectEqualSlices(postings.Posting, index.postings, decoded.postings);
    }
}

test "S6-T4 ruling 3: the reader refuses a shared length above 255 or above the previous term's length" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    // Two terms sharing 300 bytes: the second entry says shared 255 (varint
    // FF 01) and a 46-byte suffix. Rewrite it as shared 256 (80 02) with the
    // 45-byte suffix that makes the same term, so only the cap is broken.
    const good = try encodeV3Alloc(arena, try sharedPrefixFixture(arena, 300));
    const header = try inspect(good);
    const dictionary_at = header_length_v3 + header.document_lengths_bytes;
    // The first entry: shared 0, suffix length 301 (AD 02), 301 bytes, df,
    // list bytes.
    const second = dictionary_at + 1 + 2 + 301 + 2;
    try std.testing.expectEqualSlices(u8, &.{ 0xff, 0x01, 46 }, good[second..][0..3]);
    var bytes = try arena.alloc(u8, good.len - 1);
    @memcpy(bytes[0..second], good[0..second]);
    bytes[second] = 0x80;
    bytes[second + 1] = 0x02;
    bytes[second + 2] = 45;
    @memcpy(bytes[second + 3 ..], good[second + 4 ..]);
    var offset: usize = 40;
    writeU64(bytes, &offset, header.dictionary_bytes - 1);
    rechecksumV3(bytes);
    var buffers: V3Buffers = .{};
    try std.testing.expectError(error.InvalidTerm, decodeV3Test(bytes, &buffers));
    // Shared 255 is still fine with the same bytes otherwise.
    try std.testing.expect(!std.meta.isError(decodeV3Test(good, &buffers)));
    // Shared longer than the previous term (301 bytes): 302.
    bytes = try arena.dupe(u8, good);
    bytes[second] = 0xae; // 302 = 0xAE 0x02
    bytes[second + 1] = 0x02;
    rechecksumV3(bytes);
    try std.testing.expectError(error.InvalidTerm, decodeV3Test(bytes, &buffers));
    // A header claiming more term text than the cap allows is refused
    // before anything is allocated or decoded.
    bytes = try arena.dupe(u8, good);
    offset = 72;
    writeU64(bytes, &offset, 2 * max_shared_v3 + header.dictionary_bytes + 1);
    rechecksumV3(bytes);
    try std.testing.expectError(error.InvalidSectionLength, inspect(bytes));
}

// ====================================================== S6-T48 tests ==

fn samePostings(a: []const postings.Posting, b: []const postings.Posting) bool {
    if (a.len != b.len) return false;
    for (a, b) |x, y| if (x.document_index != y.document_index or x.term_frequency != y.term_frequency) return false;
    return true;
}

/// A sorted index of invented terms (`wq0001x`, `wq0004x`, ...: gaps, so
/// absent neighbours exist, and shared prefixes) over `document_count`
/// documents: lists of 1 to 45 postings, tf 1 to 3, so some lists are above
/// the cache's smallest and some below.
fn dictionaryFixture(arena: std.mem.Allocator, term_count: usize, document_count: u32) !postings.Index {
    const terms = try arena.alloc(postings.TermEntry, term_count);
    var values = std.ArrayList(postings.Posting).empty;
    for (terms, 0..) |*entry, i| {
        const text = try std.fmt.allocPrint(arena, "wq{d:0>4}x", .{i * 3 + 1});
        const df: u32 = @min(@as(u32, @intCast(1 + (i * 7) % 45)), document_count);
        const step = document_count / df;
        const start: u32 = @intCast(i % step);
        const first = values.items.len;
        for (0..df) |j| try values.append(arena, .{ .document_index = start + @as(u32, @intCast(j)) * step, .term_frequency = @intCast(1 + (i + j) % 3) });
        entry.* = .{ .term = text, .document_frequency = df, .postings_start = first, .postings_length = df };
    }
    const lengths = try arena.alloc(u32, document_count);
    @memset(lengths, 6);
    return .{ .terms = terms, .postings = values.items, .document_lengths = lengths, .average_document_length = 6.0, .sorted_terms = true };
}

fn openEncodedForTest(bytes: []const u8, lengths: []u32) DecodeError!postings.Index {
    var no_terms: [0]postings.TermEntry = .{};
    var no_postings: [0]postings.Posting = .{};
    return decodeWith(bytes, &no_terms, &no_postings, lengths, .{ .encoded = .{ .io = std.testing.io, .allocator = std.testing.allocator } });
}

test "S6-T48: an encoded dictionary answers every lookup, range, cursor and list as the decoded arrays do" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const index = try dictionaryFixture(arena, 700, 60);
    const bytes = try encodeV3Alloc(arena, index);
    const lengths = try arena.alloc(u32, 60);
    const opened = try openEncodedForTest(bytes, lengths);
    defer opened.dictionary.?.destroy();
    try std.testing.expectEqual(@as(usize, 0), opened.terms.len);
    try std.testing.expectEqual(@as(usize, 0), opened.postings.len);
    try std.testing.expectEqual(index.terms.len, opened.termCount());
    try std.testing.expectEqual(index.postings.len, opened.postingCount());
    try std.testing.expectEqualSlices(u32, index.document_lengths, opened.document_lengths);
    const text = try opened.allocTermBuffer(arena);
    for (index.terms, 0..) |want, i| {
        const entry = try opened.entryAt(i, text);
        try std.testing.expectEqualStrings(want.term, entry.term);
        try std.testing.expectEqual(want.document_frequency, entry.document_frequency);
        try std.testing.expectEqual(@as(u32, @intCast(i)), entry.ordinal);
        var lease = try opened.listOf(entry, arena);
        defer lease.release();
        try std.testing.expectEqualSlices(postings.Posting, index.postings[want.postings_start..][0..want.postings_length], lease.items);
    }
    // Every term and 1,400 absent neighbours: the entry or null, and the
    // lower bound, as the array's binary search gives them.
    var probe_buffer: [16]u8 = undefined;
    var found: usize = 0;
    for (0..2200) |n| {
        const probe = std.fmt.bufPrint(&probe_buffer, "wq{d:0>4}x", .{n}) catch unreachable;
        const want = postings.lookupExact(index, probe);
        const got = try opened.lookup(probe, text);
        try std.testing.expectEqual(want != null, got != null);
        if (got) |entry| {
            found += 1;
            try std.testing.expectEqual(@as(u32, @intCast(want.?)), entry.ordinal);
            try std.testing.expectEqualStrings(probe, entry.term);
        }
        try std.testing.expectEqual(postings.lowerBound(index.terms, probe), try opened.lowerBoundOf(probe, text));
    }
    try std.testing.expectEqual(index.terms.len, found);
    for ([_][]const u8{ "", "w", "wq", "wq00", "wq0", "wq9", "wr", "zz", "wq2098x", "wq2098y", "wq2098xa" }) |probe| {
        try std.testing.expectEqual(postings.lowerBound(index.terms, probe), try opened.lowerBoundOf(probe, text));
        try std.testing.expectEqual(postings.lookupExact(index, probe) != null, (try opened.lookup(probe, text)) != null);
    }
    // A term longer than any the dictionary holds is not found, and does not read past anything.
    try std.testing.expect((try opened.lookup("wq0001x" ** 40, text)) == null);
    // Cursors from the block starts, their neighbours and the end.
    for ([_]usize{ 0, 1, 63, 64, 65, 127, 128, 640, 699 }) |from| {
        var cursor = try opened.cursorFrom(from, text);
        var at = from;
        while (try cursor.next()) |entry| : (at += 1) {
            try std.testing.expectEqualStrings(index.terms[at].term, entry.term);
            try std.testing.expectEqual(@as(u32, @intCast(at)), entry.ordinal);
        }
        try std.testing.expectEqual(index.terms.len, at);
    }
    // The reads that need every list: positions need none here (no positions); the statistics walk's listInto.
    const out = try arena.alloc(postings.Posting, 60);
    var cursor = try opened.cursorFrom(0, text);
    var sum: usize = 0;
    while (try cursor.next()) |entry| sum += (try opened.dictionary.?.listInto(entry, out)).len;
    try std.testing.expectEqual(index.postings.len, sum);
}

test "S6-T48: reads past what the open checked answer the section's errors and never index out of bounds" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const index = try dictionaryFixture(arena, 130, 60);
    const bytes = try encodeV3Alloc(arena, index);
    const opened = try openEncodedForTest(bytes, try arena.alloc(u32, 60));
    defer opened.dictionary.?.destroy();
    const d = opened.dictionary.?;
    const text = try opened.allocTermBuffer(arena);
    const good = try opened.entryAt(70, text);
    // An entry whose list lies outside the coded part, or whose length is under its df, or whose df is wrong.
    var bad = good;
    bad.postings_start = d.coded.len;
    try std.testing.expectError(error.InvalidPostingRange, opened.listOf(bad, arena));
    bad = good;
    bad.postings_length = d.coded.len;
    try std.testing.expectError(error.InvalidPostingRange, opened.listOf(bad, arena));
    bad = good;
    bad.postings_length = bad.document_frequency - 1;
    try std.testing.expectError(error.InvalidPostingRange, opened.listOf(bad, arena));
    bad = good;
    bad.document_frequency = 0;
    try std.testing.expectError(error.InvalidPostingRange, opened.listOf(bad, arena));
    bad = good;
    bad.document_frequency += 1; // the coded bytes then do not decode to that many postings
    try std.testing.expectError(error.InvalidPosting, opened.listOf(bad, arena));
    try std.testing.expectError(error.InvalidTerm, opened.entryAt(130, text));
    // A buffer shorter than the longest term is refused, not overrun.
    try std.testing.expectError(error.InvalidTerm, d.cursor(0, text[0 .. d.max_term - 1]));
    // A table or entries slice cut short after the open (a damaged mapping) ends the walk with an error.
    var cut = d.*;
    cut.entries = d.entries[0 .. d.entries.len / 2];
    var cursor = try cut.cursor(0, text);
    var failed = false;
    while (cursor.next() catch blk: {
        failed = true;
        break :blk null;
    }) |_| {}
    try std.testing.expect(failed);
    cut = d.*;
    cut.coded = d.coded[0 .. d.coded.len / 2];
    cursor = try cut.cursor(0, text);
    failed = false;
    while (cursor.next() catch blk: {
        failed = true;
        break :blk null;
    }) |_| {}
    try std.testing.expect(failed);
}

/// S6-T69: the cases of `countPostings`'s refusals. A list of `df` postings
/// in `coded` (its whole length taken), in a dictionary of `documents`
/// documents, must be refused with `expected` by `countPostings` and by
/// `listInto` alike.
const CountCase = struct {
    coded: []const u8,
    df: u32,
    documents: u32 = 60,
    start: usize = 0,
    length: ?usize = null,
    expected: anyerror,
};

fn anyOne(_: void, _: postings.Posting) bool {
    return true;
}

fn expectCountRefused(case: CountCase) !void {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const index = try dictionaryFixture(arena, 3, 60);
    const bytes = try encodeV3Alloc(arena, index);
    const opened = try openEncodedForTest(bytes, try arena.alloc(u32, 60));
    defer opened.dictionary.?.destroy();
    var dictionary = opened.dictionary.?.*;
    dictionary.coded = case.coded;
    dictionary.document_count = case.documents;
    const entry = postings.TermEntry{
        .term = "w",
        .document_frequency = case.df,
        .postings_start = case.start,
        .postings_length = case.length orelse case.coded.len,
    };
    const out = try arena.alloc(postings.Posting, 64);
    try std.testing.expectError(case.expected, dictionary.listInto(entry, out));
    try std.testing.expectError(case.expected, dictionary.countPostings(entry, {}, anyOne));
}

test "S6-T69: a list that starts past the coded part is refused" {
    try expectCountRefused(.{ .coded = &.{1}, .df = 1, .start = 2, .length = 1, .expected = error.InvalidPostingRange });
}

test "S6-T69: a list that runs past the coded part is refused" {
    try expectCountRefused(.{ .coded = &.{1}, .df = 1, .length = 2, .expected = error.InvalidPostingRange });
}

test "S6-T69: a list shorter than its document frequency is refused" {
    try expectCountRefused(.{ .coded = &.{ 1, 3 }, .df = 2, .length = 1, .expected = error.InvalidPostingRange });
}

test "S6-T69: a document frequency of zero is refused" {
    try expectCountRefused(.{ .coded = &.{}, .df = 0, .expected = error.InvalidPostingRange });
}

test "S6-T69: a document frequency over the document count is refused" {
    try expectCountRefused(.{ .coded = &.{ 1, 3, 3 }, .df = 3, .documents = 2, .expected = error.InvalidPostingRange });
}

test "S6-T69: a posting that is not a varint is refused" {
    try expectCountRefused(.{ .coded = &.{ 0x80, 0x80 }, .df = 1, .expected = error.InvalidPosting });
}

test "S6-T69: a second posting with no gap is refused" {
    try expectCountRefused(.{ .coded = &.{ 3, 1 }, .df = 2, .expected = error.InvalidPosting });
}

test "S6-T69: a document number that overflows is refused" {
    // Three gaps of 2^31 - 1 in a dictionary of 2^32 - 1 documents.
    const gap = [_]u8{ 0xFF, 0xFF, 0xFF, 0xFF, 0x0F };
    try expectCountRefused(.{ .coded = &(gap ++ gap ++ gap), .df = 3, .documents = std.math.maxInt(u32), .expected = error.InvalidPosting });
}

test "S6-T69: a document at or past the document count is refused" {
    try expectCountRefused(.{ .coded = &.{121}, .df = 1, .expected = error.InvalidPosting });
}

test "S6-T69: a term frequency that is not a varint is refused" {
    try expectCountRefused(.{ .coded = &.{ 2, 0x80 }, .df = 1, .expected = error.InvalidPosting });
    // The list ends where the tf should be: only this refusal sees it, the end check does not.
    try expectCountRefused(.{ .coded = &.{2}, .df = 1, .expected = error.InvalidPosting });
}

test "S6-T69: a written term frequency under two is refused" {
    try expectCountRefused(.{ .coded = &.{ 2, 1 }, .df = 1, .expected = error.InvalidPosting });
}

test "S6-T69: bytes left over after the last posting are refused" {
    try expectCountRefused(.{ .coded = &.{ 1, 3 }, .df = 1, .expected = error.InvalidPosting });
}

fn evenDocument(_: void, posting: postings.Posting) bool {
    return posting.document_index % 2 == 0;
}

test "S6-T69: countPostings counts what listInto lists and the predicate accepts" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const index = try dictionaryFixture(arena, 130, 60);
    const bytes = try encodeV3Alloc(arena, index);
    const opened = try openEncodedForTest(bytes, try arena.alloc(u32, 60));
    defer opened.dictionary.?.destroy();
    const d = opened.dictionary.?;
    const text = try opened.allocTermBuffer(arena);
    const out = try arena.alloc(postings.Posting, 60);
    var cursor = try opened.cursorFrom(0, text);
    var total: usize = 0;
    while (try cursor.next()) |entry| {
        var even: u32 = 0;
        for (try d.listInto(entry, out)) |posting| even += @intFromBool(posting.document_index % 2 == 0);
        try std.testing.expectEqual(even, try d.countPostings(entry, {}, evenDocument));
        try std.testing.expectEqual(entry.document_frequency, try d.countPostings(entry, {}, anyOne));
        total += even;
    }
    try std.testing.expect(total != 0);
}

/// Terms in long runs of shared prefixes (several blocks each, some shorter
/// than a block), with a two-byte letter among them; one posting each.
fn runFixture(arena: std.mem.Allocator) !postings.Index {
    var names = std.ArrayList([]const u8).empty;
    const stems = [_]struct { []const u8, usize }{ .{ "ab", 5 }, .{ "abba", 200 }, .{ "abbab", 70 }, .{ "abé", 130 }, .{ "b", 3 }, .{ "bcdefghij", 300 }, .{ "bcdefghik", 1 }, .{ "c", 64 }, .{ "d", 1 } };
    for (stems) |stem| for (0..stem[1]) |i| try names.append(arena, try std.fmt.allocPrint(arena, "{s}{d:0>3}", .{ stem[0], i }));
    std.mem.sort([]const u8, names.items, {}, struct {
        fn less(_: void, a: []const u8, b: []const u8) bool {
            return std.mem.order(u8, a, b) == .lt;
        }
    }.less);
    const terms = try arena.alloc(postings.TermEntry, names.items.len);
    const values = try arena.alloc(postings.Posting, names.items.len);
    for (terms, values, names.items, 0..) |*entry, *value, name, i| {
        value.* = .{ .document_index = 0, .term_frequency = 1 };
        entry.* = .{ .term = name, .document_frequency = 1, .postings_start = i, .postings_length = 1 };
    }
    const lengths = try arena.alloc(u32, 1);
    lengths[0] = @intCast(names.items.len);
    return .{ .terms = terms, .postings = values, .document_lengths = lengths, .average_document_length = @floatFromInt(names.items.len), .sorted_terms = true };
}

test "S6-T48: skipRun lands on the first term that does not begin with the prefix, from every term and at every prefix length" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const index = try runFixture(arena);
    const bytes = try encodeV3Alloc(arena, index);
    const opened = try openEncodedForTest(bytes, try arena.alloc(u32, 1));
    defer opened.dictionary.?.destroy();
    const text = try opened.allocTermBuffer(arena);
    var runs: usize = 0;
    for (index.terms, 0..) |from, i| {
        for (1..from.term.len + 1) |length| {
            var cursor = try opened.cursorFrom(i, text);
            try std.testing.expect(try cursor.advance());
            try cursor.skipRun(length);
            var want = i + 1;
            while (want < index.terms.len and std.mem.startsWith(u8, index.terms[want].term, from.term[0..length])) want += 1;
            if (try cursor.next()) |entry| {
                try std.testing.expectEqualStrings(index.terms[want].term, entry.term);
                try std.testing.expectEqual(@as(u32, @intCast(want)), entry.ordinal);
                // The list's place followed the skip: the term's own list.
                var lease = try opened.listOf(entry, arena);
                defer lease.release();
                try std.testing.expectEqual(@as(usize, 1), lease.items.len);
                try std.testing.expectEqual(@as(usize, index.terms[want].postings_start), entry.postings_start);
                // And the walk goes on from there.
                if (try cursor.next()) |after| try std.testing.expectEqualStrings(index.terms[want + 1].term, after.term);
            } else try std.testing.expectEqual(index.terms.len, want);
            runs += 1;
        }
    }
    try std.testing.expect(runs > 4000);
}

test "S6-T48: skipRun over bytes damaged after the open answers an error or stops, and never reads out of bounds" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const index = try runFixture(arena);
    const bytes = try encodeV3Alloc(arena, index);
    const opened = try openEncodedForTest(bytes, try arena.alloc(u32, 1));
    defer opened.dictionary.?.destroy();
    const d = opened.dictionary.?;
    const text = try opened.allocTermBuffer(arena);
    var failed: usize = 0;
    var damaged = d.*;
    const copy = try arena.dupe(u8, d.entries);
    damaged.entries = copy;
    var prng = std.Random.DefaultPrng.init(48);
    const random = prng.random();
    for (0..3000) |round| {
        @memcpy(copy, d.entries);
        damaged.entries = copy;
        damaged.coded = d.coded;
        switch (round % 3) {
            0 => copy[random.uintLessThan(usize, copy.len)] = random.int(u8),
            1 => damaged.entries = copy[0..random.uintLessThan(usize, copy.len)],
            else => damaged.coded = d.coded[0..random.uintLessThan(usize, d.coded.len)],
        }
        // A walk by `advance` alone, then one that skips runs.
        if (damaged.cursor(0, text)) |walk| {
            var plain = walk;
            var read: usize = 0;
            while (read <= index.terms.len) : (read += 1) {
                const more = plain.advance() catch {
                    failed += 1;
                    break;
                };
                if (!more) break;
            }
            try std.testing.expect(read <= index.terms.len);
        } else |_| {}
        var cursor = damaged.cursor(0, text) catch continue;
        var steps: usize = 0;
        while (steps <= index.terms.len) : (steps += 1) {
            const more = cursor.advance() catch {
                failed += 1;
                break;
            };
            if (!more) break;
            cursor.skipRun(1 + round % 3) catch {
                failed += 1;
                break;
            };
        }
        try std.testing.expect(steps <= index.terms.len);
    }
    try std.testing.expect(failed > 0);
}

/// One run of the cache's rules, with one of them left out (`plant`): the
/// first list a query pins is held while every other list passes through a
/// ceiling that holds three of them; the ceiling is never passed, the held
/// list survives whole, and every pin is back at zero.
fn cacheRules(plant: postings.Cache.Plant) !void {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const index = try dictionaryFixture(arena, 700, 60);
    const bytes = try encodeV3Alloc(arena, index);
    const opened = try openEncodedForTest(bytes, try arena.alloc(u32, 60));
    defer opened.dictionary.?.destroy();
    const d = opened.dictionary.?;
    d.cache.plant = plant;
    d.setCeilingForTest(1300);
    const text = try opened.allocTermBuffer(arena);
    var first_cacheable: ?usize = null;
    for (index.terms, 0..) |want, i| if (want.document_frequency >= postings.cache_min_postings) {
        first_cacheable = i;
        break;
    };
    const held_at = first_cacheable.?;
    var held = try d.list(try opened.entryAt(held_at, text), arena);
    if (held.pinned == null) return error.NotCached;
    if (held.pinned.?.pins != 1) return error.PinNotTaken;
    const held_want = index.postings[index.terms[held_at].postings_start..][0..index.terms[held_at].postings_length];
    var cached: usize = 0;
    for (index.terms, 0..) |want, i| {
        var lease = try d.list(try opened.entryAt(i, text), arena);
        if (!samePostings(index.postings[want.postings_start..][0..want.postings_length], lease.items)) return error.WrongList;
        if (lease.pinned != null) cached += 1;
        if (d.cache.bytes > d.cache.ceiling) return error.CeilingPassed;
        lease.release();
        if (!samePostings(held_want, held.items)) return error.PinnedListChanged;
    }
    if (cached == 0) return error.NothingCached;
    held.release();
    for (d.cache.ring.items) |entry| if (entry.pins != 0) return error.PinLeaked;
    if (d.cache.map.count() != d.cache.ring.items.len) return error.TableAndRingDisagree;
}

test "S6-T48 ruling 12: the cache holds its ceiling under a query set that would pass it, a pinned list is never evicted, every pin comes back; the plants are caught (NONE first)" {
    try cacheRules(.none);
    for ([_]postings.Cache.Plant{ .no_pin, .no_unpin, .no_ceiling }) |plant| {
        if (cacheRules(plant)) |_| {
            std.debug.print("S6-T48: the plant {s} was not caught\n", .{@tagName(plant)});
            return error.PlantNotCaught;
        } else |_| {}
    }
}

const CacheRacer = struct {
    dictionary: *postings.Dictionary,
    index: postings.Index,
    seed: u64,
    failed: bool = false,

    fn run(racer: *CacheRacer) void {
        racer.body() catch {
            racer.failed = true;
        };
    }

    fn body(racer: *CacheRacer) !void {
        var arena_state = std.heap.ArenaAllocator.init(std.heap.page_allocator);
        defer arena_state.deinit();
        const arena = arena_state.allocator();
        var prng = std.Random.DefaultPrng.init(racer.seed);
        const random = prng.random();
        const text = try arena.alloc(u8, racer.dictionary.max_term);
        var held: [3]?postings.ListLease = .{ null, null, null };
        var held_want: [3][]const postings.Posting = undefined;
        for (0..3000) |round| {
            const i = random.uintLessThan(usize, racer.index.terms.len);
            const want = racer.index.terms[i];
            const entry = try racer.dictionary.entryAt(i, text);
            const lease = try racer.dictionary.list(entry, arena);
            const expected = racer.index.postings[want.postings_start..][0..want.postings_length];
            if (!samePostings(expected, lease.items)) return error.WrongList;
            const slot = round % 3;
            if (held[slot]) |*old| {
                // A list held across other queries' evictions is still whole.
                if (!samePostings(held_want[slot], old.items)) return error.PinnedListChanged;
                old.release();
            }
            held[slot] = lease;
            held_want[slot] = expected;
        }
        for (&held) |*maybe| if (maybe.*) |*lease| lease.release();
    }
};

test "S6-T48 ruling 12: four threads read one handle's lists while the ceiling forces eviction; every list is the single-thread answer, the ceiling holds and every pin comes back" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const index = try dictionaryFixture(arena, 700, 60);
    const bytes = try encodeV3Alloc(arena, index);
    const opened = try openEncodedForTest(bytes, try arena.alloc(u32, 60));
    defer opened.dictionary.?.destroy();
    const d = opened.dictionary.?;
    d.setCeilingForTest(1300);
    var racers: [4]CacheRacer = undefined;
    var threads: [4]std.Thread = undefined;
    for (&racers, &threads, 0..) |*racer, *thread, n| {
        racer.* = .{ .dictionary = d, .index = index, .seed = 0x5eed + n };
        thread.* = try std.Thread.spawn(.{}, CacheRacer.run, .{racer});
    }
    for (&threads) |*thread| thread.join();
    for (racers) |racer| try std.testing.expect(!racer.failed);
    try std.testing.expect(d.cache.bytes <= d.cache.ceiling);
    for (d.cache.ring.items) |entry| try std.testing.expectEqual(@as(u32, 0), entry.pins);
}

/// An allocator that counts every block as the whole pages a handle's own
/// (the page allocator) maps for it.
const PageCounted = struct {
    child: std.mem.Allocator,
    held: usize = 0,
    peak: usize = 0,

    const page = 16 * 1024;

    fn allocator(self: *PageCounted) std.mem.Allocator {
        return .{ .ptr = self, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }
    fn whole(len: usize) usize {
        return std.mem.alignForward(usize, len, page);
    }
    fn move(self: *PageCounted, old: usize, new: usize) void {
        self.held = self.held - whole(old) + whole(new);
        self.peak = @max(self.peak, self.held);
    }
    fn alloc(context: *anyopaque, len: usize, alignment: std.mem.Alignment, ret: usize) ?[*]u8 {
        const self: *PageCounted = @ptrCast(@alignCast(context));
        const result = self.child.rawAlloc(len, alignment, ret) orelse return null;
        self.move(0, len);
        return result;
    }
    fn resize(context: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret: usize) bool {
        const self: *PageCounted = @ptrCast(@alignCast(context));
        if (!self.child.rawResize(memory, alignment, new_len, ret)) return false;
        self.move(memory.len, new_len);
        return true;
    }
    fn remap(context: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret: usize) ?[*]u8 {
        const self: *PageCounted = @ptrCast(@alignCast(context));
        const result = self.child.rawRemap(memory, alignment, new_len, ret) orelse return null;
        self.move(memory.len, new_len);
        return result;
    }
    fn free(context: *anyopaque, memory: []u8, alignment: std.mem.Alignment, ret: usize) void {
        const self: *PageCounted = @ptrCast(@alignCast(context));
        self.child.rawFree(memory, alignment, ret);
        self.move(memory.len, 0);
    }
};

test "S6-T48 ruling 27: many small and unlike lists take no more memory than the cache's ceiling allows" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const document_count: u32 = 210;
    const terms = try arena.alloc(postings.TermEntry, 2000);
    var values = std.ArrayList(postings.Posting).empty;
    for (terms, 0..) |*entry, i| {
        // Mostly lists at the cache's smallest, every ninth one longer.
        const df: u32 = @intCast(if (i % 9 == 0) 32 + (i * 37) % 170 else 32 + i % 3);
        const first = values.items.len;
        for (0..df) |j| try values.append(arena, .{ .document_index = @intCast(j), .term_frequency = @intCast(1 + (i + j) % 3) });
        entry.* = .{ .term = try std.fmt.allocPrint(arena, "t{d:0>5}", .{i}), .document_frequency = df, .postings_start = first, .postings_length = df };
    }
    const lengths = try arena.alloc(u32, document_count);
    @memset(lengths, 6);
    const index = postings.Index{ .terms = terms, .postings = values.items, .document_lengths = lengths, .average_document_length = 6.0, .sorted_terms = true };
    const bytes = try encodeV3Alloc(arena, index);
    var counted = PageCounted{ .child = std.testing.allocator };
    var no_terms: [0]postings.TermEntry = .{};
    var no_postings: [0]postings.Posting = .{};
    const opened = try decodeWith(bytes, &no_terms, &no_postings, try arena.alloc(u32, document_count), .{ .encoded = .{ .io = std.testing.io, .allocator = counted.allocator() } });
    defer opened.dictionary.?.destroy();
    const d = opened.dictionary.?;
    const ceiling = 256 * 1024;
    d.setCeilingForTest(ceiling);
    const at_open = counted.held;
    counted.peak = at_open;
    var prng = std.Random.DefaultPrng.init(27);
    const random = prng.random();
    const text = try opened.allocTermBuffer(arena);
    var kept: usize = 0;
    // Every list once, then as many again in no order, so that lists leave
    // the cache and others of other lengths come in.
    for (0..2 * terms.len) |step| {
        const i = if (step < terms.len) step else random.uintLessThan(usize, terms.len);
        var lease = try d.list(try opened.entryAt(i, text), arena);
        defer lease.release();
        if (!samePostings(index.postings[terms[i].postings_start..][0..terms[i].postings_length], lease.items)) return error.WrongList;
        if (lease.pinned != null) kept += 1;
        if (d.cache.bytes > ceiling) return error.CeilingPassed;
    }
    try std.testing.expect(kept > terms.len);
    if (counted.peak - at_open > 2 * ceiling) {
        std.debug.print("the cache took {d} bytes under a ceiling of {d}\n", .{ counted.peak - at_open, ceiling });
        return error.CeilingPassedInMemory;
    }
}

test "S6-T48 ruling 30: the walk that stops at the first posting wanted answers as the decoded list does" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const index = try dictionaryFixture(arena, 700, 60);
    const bytes = try encodeV3Alloc(arena, index);
    const opened = try openEncodedForTest(bytes, try arena.alloc(u32, 60));
    defer opened.dictionary.?.destroy();
    const d = opened.dictionary.?;
    const text = try opened.allocTermBuffer(arena);
    const Is = struct {
        fn document(want: u32, posting: postings.Posting) bool {
            return posting.document_index == want;
        }
    };
    for (index.terms, 0..) |term, i| {
        const entry = try opened.entryAt(i, text);
        const list = index.postings[term.postings_start..][0..term.postings_length];
        for ([_]u32{ 0, 1, 7, 30, 59 }) |want| {
            var there = false;
            for (list) |posting| there = there or posting.document_index == want;
            try std.testing.expectEqual(there, try d.anyPosting(entry, want, Is.document));
        }
    }
}

test "S6-T48 ruling 31: a term's bytes changed under an open dictionary answer InvalidTerm" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    // Terms of one, two and three bytes a character, many of which share a
    // part of a character with the term before.
    const letters = [_][]const u8{ "a", "b", "é", "è", "க", "ங", "ச" };
    var words = std.ArrayList([]const u8).empty;
    for (0..letters.len) |x| for (0..letters.len) |y| for (0..letters.len) |z|
        try words.append(arena, try std.mem.concat(arena, u8, &.{ letters[x], letters[y], letters[z] }));
    std.mem.sort([]const u8, words.items, {}, struct {
        fn less(_: void, a: []const u8, b: []const u8) bool {
            return std.mem.order(u8, a, b) == .lt;
        }
    }.less);
    const terms = try arena.alloc(postings.TermEntry, words.items.len);
    const values = try arena.alloc(postings.Posting, words.items.len);
    for (terms, values, words.items, 0..) |*entry, *value, word, i| {
        value.* = .{ .document_index = 0, .term_frequency = 1 };
        entry.* = .{ .term = word, .document_frequency = 1, .postings_start = i, .postings_length = 1 };
    }
    const lengths = try arena.alloc(u32, 1);
    lengths[0] = 6;
    const index = postings.Index{ .terms = terms, .postings = values, .document_lengths = lengths, .average_document_length = 6.0, .sorted_terms = true };
    const bytes = try encodeV3Alloc(arena, index);
    const opened = try openEncodedForTest(bytes, try arena.alloc(u32, 1));
    defer opened.dictionary.?.destroy();
    const d = opened.dictionary.?;
    const text = try opened.allocTermBuffer(arena);
    // Unchanged, every term reads back.
    var walk = try d.cursor(0, text);
    for (words.items) |word| try std.testing.expectEqualStrings(word, (try walk.next()).?.term);
    const entries: []u8 = @constCast(d.entries);
    var changed: usize = 0;
    for ([_]usize{ 1, 5, 62, 63, 65, 100, 200, 342 }) |at| {
        var cursor = try d.cursor(at - 1, text);
        _ = try cursor.next();
        // The entry of term `at`: its shared and suffix lengths take a byte
        // each here, so its suffix starts two bytes on.
        const head = at % postings.dictionary_block_terms == 0;
        if (head) continue;
        const suffix_length = entries[cursor.at + 1];
        for ([_]struct { offset: usize, byte: u8 }{
            .{ .offset = 0, .byte = 0xFF },
            // A character that says it is longer than the term.
            .{ .offset = suffix_length - 1, .byte = 0xF0 },
        }) |damage| {
            const target = cursor.at + 2 + damage.offset;
            const was = entries[target];
            entries[target] = damage.byte;
            defer entries[target] = was;
            var again = cursor;
            try std.testing.expectError(error.InvalidTerm, again.next());
            changed += 1;
        }
    }
    try std.testing.expect(changed >= 10);
}

test "S6-T48 ruling 32: an encoded open refused by the positions frees each of its blocks once" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const index = try lastListPositionalFixture(arena);
    const bytes = try encodeV3Alloc(arena, index);
    const header = try inspect(bytes);
    const lengths = try arena.alloc(u32, index.document_lengths.len);
    var no_terms: [0]postings.TermEntry = .{};
    var no_postings: [0]postings.Posting = .{};
    // The testing allocator ends the test on a block freed twice.
    var options: DecodeOptions = .{ .inspected = header, .validate_positions = false, .encoded = .{ .io = std.testing.io, .allocator = std.testing.allocator } };
    const opened = try decodeWith(bytes, &no_terms, &no_postings, lengths, options);
    // The first ordinal past every document's length, in place (the header
    // passed in keeps the checksum from being computed again).
    const positions: []u8 = @constCast(opened.positions.?.positions);
    opened.dictionary.?.destroy();
    positions[0] = 0x7F;
    options.validate_positions = true;
    try std.testing.expectError(error.InvalidPositions, decodeWith(bytes, &no_terms, &no_postings, lengths, options));
}

/// The testing allocator, refusing one allocation by its place or its size.
const Refusing = struct {
    child: std.mem.Allocator,
    /// Allocations left before the refused one.
    before: usize = std.math.maxInt(usize),
    at_least: usize = std.math.maxInt(usize),

    fn allocator(self: *Refusing) std.mem.Allocator {
        return .{ .ptr = self, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }
    fn alloc(context: *anyopaque, len: usize, alignment: std.mem.Alignment, ret: usize) ?[*]u8 {
        const self: *Refusing = @ptrCast(@alignCast(context));
        if (len >= self.at_least or self.before == 0) return null;
        self.before -= 1;
        return self.child.rawAlloc(len, alignment, ret);
    }
    fn resize(context: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret: usize) bool {
        const self: *Refusing = @ptrCast(@alignCast(context));
        return self.child.rawResize(memory, alignment, new_len, ret);
    }
    fn remap(context: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret: usize) ?[*]u8 {
        const self: *Refusing = @ptrCast(@alignCast(context));
        return self.child.rawRemap(memory, alignment, new_len, ret);
    }
    fn free(context: *anyopaque, memory: []u8, alignment: std.mem.Alignment, ret: usize) void {
        const self: *Refusing = @ptrCast(@alignCast(context));
        self.child.rawFree(memory, alignment, ret);
    }
};

/// One list of 40 documents read from a handle whose own allocator refuses as
/// `refusing` says: the answer is right, nothing stays marked in the cache and
/// (the testing allocator's check) nothing is left when the handle closes.
fn refusedInTheCache(refusing: *Refusing, before: usize, at_least: usize) !void {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var values: [40]postings.Posting = undefined;
    for (&values, 0..) |*value, i| value.* = .{ .document_index = @intCast(i), .term_frequency = 1 };
    var terms = [_]postings.TermEntry{.{ .term = "t", .document_frequency = 40, .postings_start = 0, .postings_length = 40 }};
    var all: [40]u32 = @splat(6);
    const index = postings.Index{ .terms = &terms, .postings = &values, .document_lengths = &all, .average_document_length = 6.0, .sorted_terms = true };
    const bytes = try encodeV3Alloc(arena, index);
    var no_terms: [0]postings.TermEntry = .{};
    var no_postings: [0]postings.Posting = .{};
    const opened = try decodeWith(bytes, &no_terms, &no_postings, try arena.alloc(u32, 40), .{ .encoded = .{ .io = std.testing.io, .allocator = refusing.allocator() } });
    const d = opened.dictionary.?;
    defer d.destroy();
    d.setCeilingForTest(256 * 1024);
    refusing.before = before;
    refusing.at_least = at_least;
    var lease = try d.list(try opened.entryAt(0, try opened.allocTermBuffer(arena)), arena);
    defer lease.release();
    try std.testing.expect(samePostings(&values, lease.items));
    try std.testing.expect(lease.pinned == null);
    for (d.cache.used) |word| try std.testing.expectEqual(@as(u64, 0), word);
}

test "S6-T48: a cache whose region is refused leaves nothing behind" {
    var refusing = Refusing{ .child = std.testing.allocator };
    try refusedInTheCache(&refusing, std.math.maxInt(usize), 256 * 1024);
}

test "S6-T48: a list whose place in the map is refused gives its run back" {
    var refusing = Refusing{ .child = std.testing.allocator };
    // The bitmap and the region are given; the map's first growth is not.
    try refusedInTheCache(&refusing, 2, std.math.maxInt(usize));
}

/// `lastListPositionalFixture` opened encoded with its positions unwalked, as
/// a handle's is until its first `find`.
fn openUnwalked(arena: std.mem.Allocator) !postings.Index {
    const index = try lastListPositionalFixture(arena);
    const bytes = try encodeV3Alloc(arena, index);
    var no_terms: [0]postings.TermEntry = .{};
    var no_postings: [0]postings.Posting = .{};
    return decodeWith(bytes, &no_terms, &no_postings, try arena.alloc(u32, index.document_lengths.len), .{ .inspected = try inspect(bytes), .validate_positions = false, .encoded = .{ .io = std.testing.io, .allocator = std.testing.allocator } });
}

test "S6-T48: the walk that builds the position tables refuses bytes left over in a list" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const opened = try openUnwalked(arena_state.allocator());
    defer opened.dictionary.?.destroy();
    const coded: []u8 = @constCast(opened.dictionary.?.coded);
    // The last list's second posting now says one occurrence, so the byte
    // that said three is left over.
    try std.testing.expectEqualSlices(u8, &.{ 0, 2, 2, 3 }, coded[coded.len - 4 ..]);
    coded[coded.len - 2] = 3;
    try std.testing.expectError(error.InvalidPosting, validateAndBuildPositionTables(std.testing.allocator, opened));
}

test "S6-T48: the walk that builds the position tables refuses a count past the documents before it reads a position" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const opened = try openUnwalked(arena_state.allocator());
    defer opened.dictionary.?.destroy();
    const entries: []u8 = @constCast(opened.dictionary.?.entries);
    try std.testing.expectEqualSlices(u8, &.{ 2, 4 }, entries[entries.len - 2 ..]);
    entries[entries.len - 2] = 3;
    // The same term's first ordinal is damaged too: the count is refused first.
    const positions: []u8 = @constCast(opened.positions.?.positions);
    positions[2] = 0x7F;
    try std.testing.expectError(error.InvalidPosting, validateAndBuildPositionTables(std.testing.allocator, opened));
}

test "S6-T48: the walk that stops at the first posting wanted refuses bytes left over" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const opened = try openUnwalked(arena);
    defer opened.dictionary.?.destroy();
    var found = try opened.entryAt(0, try opened.allocTermBuffer(arena));
    found.postings_length += 1;
    const None = struct {
        fn wanted(_: void, _: postings.Posting) bool {
            return false;
        }
    };
    try std.testing.expectError(error.InvalidPosting, opened.dictionary.?.anyPosting(found, {}, None.wanted));
}

test "S6-T48: a block's first term that is not UTF-8 answers InvalidTerm" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const opened = try openUnwalked(arena);
    defer opened.dictionary.?.destroy();
    const d = opened.dictionary.?;
    const first: []u8 = @constCast(d.first_text);
    first[0] = 0xFF;
    var cursor = try d.cursor(0, try opened.allocTermBuffer(arena));
    try std.testing.expectError(error.InvalidTerm, cursor.next());
}

test "S6-T48: a term cut inside a character by its shared length answers InvalidTerm, its new bytes being ASCII" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var values = [_]postings.Posting{ .{ .document_index = 0, .term_frequency = 1 }, .{ .document_index = 0, .term_frequency = 1 } };
    var terms = [_]postings.TermEntry{
        .{ .term = "é", .document_frequency = 1, .postings_start = 0, .postings_length = 1 },
        .{ .term = "éx", .document_frequency = 1, .postings_start = 1, .postings_length = 1 },
    };
    var lengths = [_]u32{6};
    const bytes = try encodeV3Alloc(arena, .{ .terms = &terms, .postings = &values, .document_lengths = &lengths, .average_document_length = 6.0, .sorted_terms = true });
    const opened = try openEncodedForTest(bytes, try arena.alloc(u32, 1));
    defer opened.dictionary.?.destroy();
    const d = opened.dictionary.?;
    const entries: []u8 = @constCast(d.entries);
    // The second term's shared length: two bytes, now one, half of the letter.
    try std.testing.expectEqual(@as(u8, 2), entries[6]);
    entries[6] = 1;
    var cursor = try d.cursor(0, try opened.allocTermBuffer(arena));
    _ = try cursor.next();
    try std.testing.expectError(error.InvalidTerm, cursor.next());
}

/// S6-T90: 80 chunks, the last alone in scope for a path prefix, a root mask
/// and a label. `zz` is in every chunk (its one posting in scope ends the
/// list), `out` in the first forty only.
const InScopeFixture = struct {
    const hybrid = @import("hybrid.zig");
    const lexical_build = @import("lexical_build.zig");
    const fuzzy = @import("fuzzy.zig");

    const Scope = enum { prefix, roots, labels };

    documents: []hybrid.Document,
    bytes: []u8,
    index: postings.Index,

    fn open(arena: std.mem.Allocator) !InScopeFixture {
        const documents = try arena.alloc(hybrid.Document, 80);
        const tokens = try arena.alloc([][]const u8, 80);
        for (documents, tokens, 0..) |*document, *list, n| {
            const last = n == 79;
            document.* = .{
                .id = try std.fmt.allocPrint(arena, "c{d}", .{n}),
                .text = "",
                .path = if (last) "yes/a.md" else "no/a.md",
                .start_line = 1,
                .end_line = 1,
                .required_labels = if (last) "" else "keys",
            };
            list.* = try arena.dupe([]const u8, if (n < 40) &.{ "out", "zz" } else &.{"zz"});
        }
        const built = try lexical_build.build(arena, documents, tokens);
        const bytes = try encodeV3Alloc(arena, built);
        const index = try openEncodedForTest(bytes, try arena.alloc(u32, 80));
        return .{ .documents = documents, .bytes = bytes, .index = index };
    }

    fn close(fixture: InScopeFixture) void {
        fixture.index.dictionary.?.destroy();
    }

    fn trace(fixture: InScopeFixture, arena: std.mem.Allocator, scope: Scope) !hybrid.Trace {
        const roots = try arena.alloc(u16, 80);
        @memset(roots, 0);
        roots[79] = 1;
        return .{
            .allocator = arena,
            .io = std.testing.io,
            .scope_documents = fixture.documents,
            .scope_prefix = if (scope == .prefix) "yes/" else "",
            .scope_labels = if (scope == .labels) &.{} else &.{"keys"},
            .scope_roots = if (scope == .roots) .{ .document_roots = roots, .allowed = &.{ false, true } } else null,
        };
    }

    /// The groups' context (`fuzzy.Context`) with `trace`'s scope (S6-T91).
    fn context(fixture: InScopeFixture, arena: std.mem.Allocator, scope: Scope) !fuzzy.Context {
        const scoped = try fixture.trace(arena, scope);
        return .{
            .allocator = arena,
            .index = fixture.index,
            .documents = fixture.documents,
            .options = .{ .path_prefix = scoped.scope_prefix, .principal_labels = scoped.scope_labels, .visible_roots = scoped.scope_roots },
        };
    }

    /// A trace under the path prefix, and the same scope's context that keeps
    /// its answers in `known` (S6-T91).
    fn knowing(fixture: InScopeFixture, arena: std.mem.Allocator, known: *postings.ScopeAnswers) !fuzzy.Context {
        var context_with = try fixture.context(arena, .prefix);
        context_with.known = known;
        return context_with;
    }

    fn entry(fixture: InScopeFixture, arena: std.mem.Allocator, term: []const u8) !postings.TermEntry {
        const text = try fixture.index.allocTermBuffer(arena);
        var found = (try fixture.index.lookup(term, text)).?;
        found.term = term;
        return found;
    }
};

test "S6-T90: a word out of scope is unmatched and one whose list ends in scope is not" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    for ([_]InScopeFixture.Scope{ .prefix, .roots, .labels }) |scope| {
        const fixture = try InScopeFixture.open(arena);
        defer fixture.close();
        // Cold (read from the bytes), then with both lists in the cache.
        for ([_]bool{ false, true }) |cached| {
            if (cached) for ([_][]const u8{ "zz", "out" }) |term| {
                var lease = try fixture.index.listOf(try fixture.entry(arena, term), arena);
                lease.release();
            };
            var trace = try fixture.trace(arena, scope);
            const resolved = try InScopeFixture.lexical_build.resolveTokensTraced(arena, fixture.index, &.{ "out", "zz" }, &trace, true);
            try std.testing.expectEqual(@as(usize, 2), resolved.len);
            try std.testing.expectEqual(@as(usize, 1), trace.unmatched.items.len);
            try std.testing.expectEqualStrings("out", trace.unmatched.items[0].term);
        }
    }
}

test "S6-T90: the in-scope check decodes no whole list and keeps none" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const fixture = try InScopeFixture.open(arena);
    defer fixture.close();
    const trace = try fixture.trace(arena, .prefix);
    for ([_][]const u8{ "zz", "out" }) |term| {
        const entry = try fixture.entry(arena, term);
        try std.testing.expect(entry.document_frequency >= postings.cache_min_postings);
        _ = try postings.hasInScopePosting(fixture.index, entry, &trace);
    }
    // A list decoded whole for the check would be in the cache.
    try std.testing.expectEqual(@as(usize, 0), fixture.index.dictionary.?.cache.bytes);
}

test "S6-T90: the in-scope check reads a cached list from the cache, and refuses a damaged one it reads" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    for ([_]bool{ true, false }) |cached| {
        const fixture = try InScopeFixture.open(arena);
        defer fixture.close();
        const entry = try fixture.entry(arena, "zz");
        if (cached) {
            var lease = try fixture.index.listOf(entry, arena);
            lease.release();
        }
        // Changed under the open handle: the first posting's gap (the two
        // bytes read as 161, a gap of 80) now runs past the last chunk.
        const coded = @constCast(fixture.index.dictionary.?.coded);
        coded[entry.postings_start..][0..2].* = .{ 0xA1, 0x01 };
        const trace = try fixture.trace(arena, .prefix);
        if (cached) {
            try std.testing.expect(try postings.hasInScopePosting(fixture.index, entry, &trace));
        } else {
            try std.testing.expectError(error.InvalidPosting, postings.hasInScopePosting(fixture.index, entry, &trace));
        }
    }
}

test "S6-T90: the in-scope check gives a cached list back, so the cache can put it out" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    {
        // A cached list with no passage in scope is given back too.
        const other = try InScopeFixture.open(arena);
        defer other.close();
        const out = try other.entry(arena, "out");
        var kept = try other.index.listOf(out, arena);
        kept.release();
        const unseen = try other.trace(arena, .prefix);
        try std.testing.expect(!try postings.hasInScopePosting(other.index, out, &unseen));
        try std.testing.expectEqual(@as(u32, 0), other.index.dictionary.?.cache.map.get(out.postings_start).?.pins);
    }
    const fixture = try InScopeFixture.open(arena);
    defer fixture.close();
    const cache = &fixture.index.dictionary.?.cache;
    const all = try fixture.entry(arena, "zz");
    const some = try fixture.entry(arena, "out");
    var first = try fixture.index.listOf(all, arena);
    first.release();
    const trace = try fixture.trace(arena, .prefix);
    try std.testing.expect(try postings.hasInScopePosting(fixture.index, all, &trace));
    try std.testing.expectEqual(@as(u32, 0), cache.map.get(all.postings_start).?.pins);
    // Room for the one list only: the next one kept has to put it out, and a
    // pinned list is passed over.
    cache.ceiling = cache.bytes;
    var second = try fixture.index.listOf(some, arena);
    second.release();
    try std.testing.expect(cache.map.get(all.postings_start) == null);
    try std.testing.expect(cache.map.get(some.postings_start) != null);
}

test "S6-T91: the groups' check finds a word with nothing in scope, under a path prefix, a root mask and a label, cold and cached" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    for ([_]InScopeFixture.Scope{ .prefix, .roots, .labels }) |scope| {
        const fixture = try InScopeFixture.open(arena);
        defer fixture.close();
        const context = try fixture.context(arena, scope);
        // Cold (read from the bytes), then with both lists in the cache.
        for ([_]bool{ false, true }) |cached| {
            if (cached) for ([_][]const u8{ "zz", "out" }) |term| {
                var lease = try fixture.index.listOf(try fixture.entry(arena, term), arena);
                lease.release();
            };
            // `zz`'s one posting in scope ends its list; `out` has none.
            try std.testing.expect(try context.heldInScope(try fixture.entry(arena, "zz")));
            try std.testing.expect(!try context.heldInScope(try fixture.entry(arena, "out")));
        }
    }
}

test "S6-T91: the groups' check keeps nothing after a walk and gives a cached list back" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const fixture = try InScopeFixture.open(arena);
    defer fixture.close();
    const cache = &fixture.index.dictionary.?.cache;
    const all = try fixture.entry(arena, "zz");
    const some = try fixture.entry(arena, "out");
    try std.testing.expect(all.document_frequency >= postings.cache_min_postings);
    try std.testing.expect(some.document_frequency >= postings.cache_min_postings);
    const context = try fixture.context(arena, .prefix);
    // One list in the cache and one not: the walk adds none and takes no byte.
    var first = try fixture.index.listOf(some, arena);
    first.release();
    const count = cache.map.count();
    const bytes = cache.bytes;
    try std.testing.expect(try context.heldInScope(all));
    try std.testing.expectEqual(count, cache.map.count());
    try std.testing.expectEqual(bytes, cache.bytes);
    // The cached one is read, and its pin given back.
    try std.testing.expect(!try context.heldInScope(some));
    try std.testing.expectEqual(@as(u32, 0), cache.map.get(some.postings_start).?.pins);
    try std.testing.expectEqual(count, cache.map.count());
    try std.testing.expectEqual(bytes, cache.bytes);
    // A cached list with a chunk in scope is given back too.
    var second = try fixture.index.listOf(all, arena);
    second.release();
    try std.testing.expect(try context.heldInScope(all));
    try std.testing.expectEqual(@as(u32, 0), cache.map.get(all.postings_start).?.pins);
    try std.testing.expectEqual(@as(u32, 0), cache.map.get(some.postings_start).?.pins);
}

test "S6-T91: the groups' check reads a cached list from the cache, and gives listOf's error for a damaged one it reads" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    for ([_]bool{ true, false }) |cached| {
        const fixture = try InScopeFixture.open(arena);
        defer fixture.close();
        const entry = try fixture.entry(arena, "zz");
        if (cached) {
            var lease = try fixture.index.listOf(entry, arena);
            lease.release();
        }
        // Changed under the open handle, as in the S6-T90 test: the first
        // posting's gap now runs past the last chunk.
        const coded = @constCast(fixture.index.dictionary.?.coded);
        coded[entry.postings_start..][0..2].* = .{ 0xA1, 0x01 };
        const context = try fixture.context(arena, .prefix);
        if (cached) {
            try std.testing.expect(try context.heldInScope(entry));
        } else {
            try std.testing.expectError(error.InvalidPosting, fixture.index.listOf(entry, arena));
            try std.testing.expectError(error.InvalidPosting, context.heldInScope(entry));
            var past = entry;
            past.postings_length = std.math.maxInt(u32);
            try std.testing.expectError(error.InvalidPostingRange, fixture.index.listOf(past, arena));
            try std.testing.expectError(error.InvalidPostingRange, context.heldInScope(past));
        }
    }
}

test "S6-T91: the unmatched-word check takes the groups' answer and does not read the list again" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const fixture = try InScopeFixture.open(arena);
    defer fixture.close();
    var known: postings.ScopeAnswers = .empty;
    defer known.deinit(arena);
    const context = try fixture.knowing(arena, &known);
    const zz = try fixture.entry(arena, "zz");
    const out = try fixture.entry(arena, "out");
    try std.testing.expect(try context.heldInScope(zz));
    try std.testing.expect(!try context.heldInScope(out));
    // Both lists changed under the open handle: a second read of either would
    // refuse it, so what follows comes from the answers.
    const coded = @constCast(fixture.index.dictionary.?.coded);
    coded[zz.postings_start..][0..2].* = .{ 0xA1, 0x01 };
    coded[out.postings_start..][0..2].* = .{ 0xA1, 0x01 };
    try std.testing.expect(try context.heldInScope(zz));
    try std.testing.expect(!try context.heldInScope(out));
    var trace = try fixture.trace(arena, .prefix);
    const resolved = try InScopeFixture.lexical_build.resolveTokensKnowing(arena, fixture.index, &.{ "out", "zz" }, &trace, true, &known);
    try std.testing.expectEqual(@as(usize, 2), resolved.len);
    try std.testing.expectEqual(@as(usize, 1), trace.unmatched.items.len);
    try std.testing.expectEqualStrings("out", trace.unmatched.items[0].term);
    // Without them the check reads, and refuses.
    var fresh = try fixture.trace(arena, .prefix);
    try std.testing.expectError(error.InvalidPosting, InScopeFixture.lexical_build.resolveTokensTraced(arena, fixture.index, &.{"out"}, &fresh, true));
}

test "S6-T91: two words with lists of one length and one frequency each get their own answer" {
    const hybrid = @import("hybrid.zig");
    const lexical_build = @import("lexical_build.zig");
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    // The last chunk alone is in scope: it holds `held` and not `gone`.
    const documents = try arena.dupe(hybrid.Document, &.{
        .{ .id = "c0", .text = "", .path = "no/a.md", .start_line = 1, .end_line = 1 },
        .{ .id = "c1", .text = "", .path = "no/b.md", .start_line = 1, .end_line = 1 },
        .{ .id = "c2", .text = "", .path = "yes/c.md", .start_line = 1, .end_line = 1 },
    });
    const tokens = try arena.alloc([][]const u8, documents.len);
    for (tokens, [_][]const []const u8{ &.{"gone"}, &.{ "gone", "held" }, &.{"held"} }) |*list, words| list.* = try arena.dupe([]const u8, words);
    const bytes = try encodeV3Alloc(arena, try lexical_build.build(arena, documents, tokens));
    const index = try openEncodedForTest(bytes, try arena.alloc(u32, documents.len));
    const fixture = InScopeFixture{ .documents = documents, .bytes = bytes, .index = index };
    defer index.dictionary.?.destroy();
    const held = try fixture.entry(arena, "held");
    const gone = try fixture.entry(arena, "gone");
    try std.testing.expectEqual(held.postings_length, gone.postings_length);
    try std.testing.expectEqual(held.document_frequency, gone.document_frequency);
    for ([_]bool{ true, false }) |held_first| {
        var known: postings.ScopeAnswers = .empty;
        defer known.deinit(arena);
        const context = try fixture.knowing(arena, &known);
        if (held_first) try std.testing.expect(try context.heldInScope(held));
        try std.testing.expect(!try context.heldInScope(gone));
        try std.testing.expect(try context.heldInScope(held));
        var trace = try fixture.trace(arena, .prefix);
        _ = try lexical_build.resolveTokensKnowing(arena, fixture.index, &.{ "gone", "held" }, &trace, true, &known);
        try std.testing.expectEqual(@as(usize, 1), trace.unmatched.items.len);
        try std.testing.expectEqualStrings("gone", trace.unmatched.items[0].term);
    }
}

test "S6-T91: on a decoded dictionary an empty list that starts where a held word's does takes no answer from it" {
    const engine_module = @import("engine.zig");
    const filename_field = @import("filename_field.zig");
    const hybrid = @import("hybrid.zig");
    const analyzer_v2 = @import("analyzer_v2.zig");
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const documents = [_]hybrid.Document{
        .{ .id = "c1", .text = "harbour", .path = "notes/one.md", .start_line = 1, .end_line = 1 },
        .{ .id = "c2", .text = "harbour", .path = "notes/two.md", .start_line = 1, .end_line = 1 },
    };
    // `quartz` has an empty list, and it starts where `harbour`'s does.
    const terms = [_]postings.TermEntry{
        .{ .term = "harbour", .document_frequency = 2, .postings_start = 0, .postings_length = 2 },
        .{ .term = "quartz", .document_frequency = 0, .postings_start = 0, .postings_length = 0 },
    };
    const values = [_]postings.Posting{ .{ .document_index = 0, .term_frequency = 1 }, .{ .document_index = 1, .term_frequency = 1 } };
    const encoded = try encodeAlloc(arena, .{ .terms = &terms, .postings = &values, .document_lengths = &.{ 1, 1 }, .average_document_length = 1 });
    var term_storage: [terms.len]postings.TermEntry = undefined;
    var posting_storage: [values.len]postings.Posting = undefined;
    var lengths: [documents.len]u32 = undefined;
    const index = try decode(encoded, &term_storage, &posting_storage, &lengths);
    try std.testing.expect(index.dictionary == null);
    const built = try filename_field.build(arena, &documents, analyzer_v2.analyzer_id);
    const engine = engine_module.Engine{
        .generation = 1,
        .analyzer_id = analyzer_v2.analyzer_id,
        .embedding_model_id = "",
        .vector_dimensions = 0,
        .documents = &documents,
        .lexical_index = index,
        .filename_index_enabled = true,
        .filename_decoded = try filename_field.decode(arena, &documents, index, built.catalog, built.lexical),
    };
    for ([_][]const u8{ "quartz harbour", "harbour quartz" }) |query| {
        var trace = hybrid.Trace{ .allocator = arena, .io = std.testing.io, .scope_documents = &documents };
        const hits = try engine.queryFieldsTraced(arena, query, .both, .{ .retrieval_mode = .lexical }, &trace);
        try std.testing.expectEqual(@as(usize, 2), hits.len);
        try std.testing.expectEqual(@as(usize, 1), trace.unmatched.items.len);
        try std.testing.expectEqualStrings("quartz", trace.unmatched.items[0].term);
    }
}
