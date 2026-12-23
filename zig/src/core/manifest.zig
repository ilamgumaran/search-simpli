const hybrid = @import("hybrid.zig");
const lexical_segment = @import("lexical_segment.zig");
const postings = @import("postings.zig");
const segment = @import("segment.zig");
const source_section = @import("source.zig");
const state_section = @import("state_section.zig");
const std = @import("std");

pub const magic = "HYBMAN01";
pub const version: u16 = 1;
pub const header_length: usize = 88;

/// Manifest v2 (S3-T1, `docs/manifest-format-v2.md`): flags `has_source` and
/// `has_positions`, a bound source section (count, filename, byte length,
/// checksum) and a `meta` JSON object naming the chunkers and roots. The v1
/// header fields keep their offsets; the source length and checksum are
/// inserted at 76 and 84, so the header is 104 bytes.
pub const magic_v2 = "HYBMAN02";
pub const version_v2: u16 = 2;
pub const header_length_v2: usize = 104;
pub const flag_has_source: u16 = 1;
pub const flag_has_positions: u16 = 2;
/// S4-T1 (`docs/manifest-format-v2.md` v2.1): at least one bound section
/// carries an XXH3-64 checksum (`checksum.zig`). Readers before v2.1 refuse
/// the manifest on this bit (`UnsupportedFlags`) instead of failing later on
/// a section; a reader since v2.1 refuses an XXH3 section under a manifest
/// that does not set it. The manifest's own checksum stays FNV-1a 64.
pub const flag_xxh3_sections: u16 = 4;
/// S4-T2 (`docs/manifest-format-v2.md` v2.2, CAP-16): the generation binds
/// the two filename sections (`docs/filename-field-format-v1.md`). The
/// header grows by `filename_header_bytes` before its payload length and the
/// payload by three strings (catalog file, filename lexical file, policy
/// id). Readers before v2.2 refuse the manifest on this bit
/// (`UnsupportedFlags`). PR #21 first wrote this extension as `HYBMAN03`
/// version 3; no released library wrote that, and v2.2 replaces it.
pub const flag_filename_sections: u16 = 8;
/// The bytes the filename extension adds to the v2 header: file, term and
/// posting counts, then each section's length and checksum.
pub const filename_header_bytes: usize = 48;
/// S4-T2 R3 (v2.2): the generation binds its recovery state as a section,
/// `state-N.hybstate` (`state_section.zig`): 16 header bytes (its length and
/// checksum) after the filename fields, if any, and one payload string (its
/// file name) after every other. Only writers read the section; an open
/// never does. Every folder writer since v2.2 sets it.
pub const flag_state_section: u16 = 16;
pub const state_header_bytes: usize = 16;
/// Every v2 flag this reader knows; any other bit is `UnsupportedFlags`.
/// v2.3 (S6-T4): the lexical sections (content and file-name) are
/// `HYBLEX03`. Readers before v2.3 refuse the manifest on this bit
/// (`UnsupportedFlags`) before reading any section.
pub const flag_lexical_v3: u16 = 32;
/// v2.4 (S6-T7, `docs/documents-v5-source-v2-format.md`): the documents
/// section is record v5 (`HYBSEG01` version 5, with the file table) and the
/// source section, if bound, is `HYBSRC02`. Readers before v2.4 refuse the
/// manifest on this bit (`UnsupportedFlags`) before reading any section.
pub const flag_text_once: u16 = 64;
/// v2.5 (S6-T8, `docs/lexical-segment-format-v4.md`): the content lexical
/// section is `HYBLEX04` (section 5 at one byte per token); set only with
/// `flag_lexical_v3`, under which a file-name section stays `HYBLEX03`.
/// Readers before v2.5 refuse the manifest on this bit (`UnsupportedFlags`)
/// before reading any section.
pub const flag_lexical_v4: u16 = 128;
/// v2.6 (S6-T9, `docs/state-section-format-v3.md`): the bound state section
/// is `HYBSTA03`; set only with `flag_state_section`. Readers before v2.6
/// refuse the manifest on this bit (`UnsupportedFlags`) before reading any
/// section.
pub const flag_state_v3: u16 = 256;
/// v2.6 (S6-T9, `docs/filename-catalog-format-v6.md`): the bound file-name
/// catalog is record v6; set only with `flag_filename_sections`.
pub const flag_catalog_v6: u16 = 512;
pub const known_flags_v2: u16 = flag_has_source | flag_has_positions | flag_xxh3_sections | flag_filename_sections | flag_state_section | flag_lexical_v3 | flag_text_once | flag_lexical_v4 | flag_state_v3 | flag_catalog_v6;

pub const StateMetadata = struct {
    file: []const u8,
    bytes: usize,
    checksum: u64,
};

pub const FilenameMetadata = struct {
    file_count: usize,
    term_count: usize,
    posting_count: usize,
    catalog_bytes: usize,
    catalog_checksum: u64,
    lexical_bytes: usize,
    lexical_checksum: u64,
    catalog_file: []const u8,
    lexical_file: []const u8,
    policy_id: []const u8,
};

pub const Manifest = struct {
    generation: u64,
    document_count: usize,
    vector_dimensions: usize,
    term_count: usize,
    posting_count: usize,
    documents_bytes: usize,
    documents_checksum: u64,
    lexical_bytes: usize,
    lexical_checksum: u64,
    analyzer_id: []const u8,
    embedding_model_id: []const u8,
    documents_file: []const u8,
    lexical_file: []const u8,
    /// 1 or 2. Version 1 has none of the fields below.
    format_version: u16 = version,
    filename: ?FilenameMetadata = null,
    /// v2.2 (S4-T2 R3): the bound recovery-state section, writers only.
    state: ?StateMetadata = null,
    has_positions: bool = false,
    /// v2.1 (S4-T1): `flag_xxh3_sections`; set by the writer exactly when
    /// one of the bound sections' headers selects XXH3-64.
    xxh3_sections: bool = false,
    /// v2.3 (S6-T4): `flag_lexical_v3`; set by the writer exactly when the
    /// lexical sections are `HYBLEX03`.
    lexical_v3: bool = false,
    /// v2.4 (S6-T7): `flag_text_once`; set by the writer exactly when the
    /// documents section is record v5 (and the source section `HYBSRC02`).
    text_once: bool = false,
    /// v2.5 (S6-T8): `flag_lexical_v4`; set by the writer exactly when the
    /// content lexical section is `HYBLEX04`.
    lexical_v4: bool = false,
    /// v2.6 (S6-T9): `flag_state_v3`; set by the writer exactly when the
    /// bound state section is `HYBSTA03`.
    state_v3: bool = false,
    /// v2.6 (S6-T9): `flag_catalog_v6`; set by the writer exactly when the
    /// bound file-name catalog is record v6.
    catalog_v6: bool = false,
    /// Empty when the generation binds no source section.
    source_file: []const u8 = "",
    source_bytes: usize = 0,
    source_checksum: u64 = 0,
    /// v2: a UTF-8 JSON object (`manifest_meta`, `chunkers`, `roots`,
    /// `source_section_version`); parse with `parseMeta`.
    meta: []const u8 = "",

    pub fn hasSource(value: Manifest) bool {
        return value.source_file.len != 0;
    }
};

pub const ManifestError = error{
    BufferTooSmall,
    BadMagic,
    UnsupportedVersion,
    UnsupportedFlags,
    Truncated,
    TrailingData,
    ChecksumMismatch,
    SizeOverflow,
    CountOverflow,
    GenerationZero,
    InvalidIdentifier,
    UnsafeFilename,
    SameFilename,
    InvalidDocumentSection,
    InvalidLexicalSection,
    DocumentCountMismatch,
    VectorDimensionMismatch,
    TermCountMismatch,
    PostingCountMismatch,
    DocumentSectionSizeMismatch,
    LexicalSectionSizeMismatch,
    DocumentSectionChecksumMismatch,
    LexicalSectionChecksumMismatch,
    FilenameSectionsRequired,
    InvalidFilenameCatalog,
    InvalidFilenameLexicalSection,
    FilenameCountMismatch,
    FilenameTermCountMismatch,
    FilenamePostingCountMismatch,
    FilenameCatalogSizeMismatch,
    FilenameLexicalSizeMismatch,
    FilenameCatalogChecksumMismatch,
    FilenameLexicalChecksumMismatch,
    InvalidFilenamePolicy,
    InvalidMeta,
    InvalidSourceSection,
    SourceSectionMissing,
    SourceSectionUnexpected,
    SourceSectionSizeMismatch,
    SourceSectionChecksumMismatch,
    InvalidStateSection,
    StateSectionMissing,
    StateSectionUnexpected,
    StateSectionSizeMismatch,
    StateSectionChecksumMismatch,
    // S6-T9 (v2.6): rules M1 to M4 of `docs/manifest-format-v2.md`.
    StateVersionFlagWithoutSection,
    CatalogVersionFlagWithoutSection,
    StateSectionVersionMismatch,
    FilenameCatalogVersionMismatch,
};

pub fn create(
    generation: u64,
    analyzer_id: []const u8,
    embedding_model_id: []const u8,
    documents_file: []const u8,
    lexical_file: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
) ManifestError!Manifest {
    const value = try sectionFields(generation, analyzer_id, embedding_model_id, documents_file, lexical_file, documents_encoded, lexical_encoded);
    // S3-T2: a v1 manifest cannot say `has_positions`, so it cannot bind a
    // `HYBLEX02` section (`createV2` can).
    if (value.has_positions or value.lexical_v3 or value.text_once or value.lexical_v4) return error.UnsupportedVersion;
    try validateFields(value);
    return value;
}

/// The fields every manifest version takes from its two sections.
/// `has_positions` is set exactly when the lexical section is `HYBLEX02`.
fn sectionFields(
    generation: u64,
    analyzer_id: []const u8,
    embedding_model_id: []const u8,
    documents_file: []const u8,
    lexical_file: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
) ManifestError!Manifest {
    const document_header = segment.inspect(documents_encoded) catch return error.InvalidDocumentSection;
    const lexical_header = lexical_segment.inspect(lexical_encoded) catch return error.InvalidLexicalSection;
    if (document_header.document_count != lexical_header.document_count) return error.DocumentCountMismatch;
    return .{
        .generation = generation,
        .document_count = document_header.document_count,
        .vector_dimensions = document_header.vector_dimensions,
        .term_count = lexical_header.term_count,
        .posting_count = lexical_header.posting_count,
        .documents_bytes = documents_encoded.len,
        .documents_checksum = document_header.checksum,
        .lexical_bytes = lexical_encoded.len,
        .lexical_checksum = lexical_header.checksum,
        .analyzer_id = analyzer_id,
        .embedding_model_id = embedding_model_id,
        .documents_file = documents_file,
        .lexical_file = lexical_file,
        .has_positions = lexical_header.hasPositions(),
        .xxh3_sections = document_header.checksum_kind == .xxh3_64 or lexical_header.checksum_kind == .xxh3_64,
        .lexical_v3 = lexical_header.version == lexical_segment.version_v3 or lexical_header.version == lexical_segment.version_v4,
        .lexical_v4 = lexical_header.version == lexical_segment.version_v4,
        .text_once = document_header.format_version == segment.version_v5,
    };
}

/// A v2 manifest over the three sections (`source_encoded` null and
/// `source_file` empty when the generation retains no source bytes).
pub fn createV2(
    generation: u64,
    analyzer_id: []const u8,
    embedding_model_id: []const u8,
    documents_file: []const u8,
    lexical_file: []const u8,
    source_file: []const u8,
    meta: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
    source_encoded: ?[]const u8,
) ManifestError!Manifest {
    var value = try sectionFields(generation, analyzer_id, embedding_model_id, documents_file, lexical_file, documents_encoded, lexical_encoded);
    value.format_version = version_v2;
    value.meta = meta;
    if (source_encoded) |bytes| {
        const header = source_section.inspect(bytes) catch return error.InvalidSourceSection;
        if ((header.format == 2) != value.text_once) return error.InvalidSourceSection;
        value.source_file = source_file;
        value.source_bytes = bytes.len;
        value.source_checksum = header.checksum;
        if (header.checksum_kind == .xxh3_64) value.xxh3_sections = true;
    } else if (source_file.len != 0) return error.SourceSectionMissing;
    try validateFields(value);
    return value;
}

pub fn withFilename(
    base: Manifest,
    catalog_file: []const u8,
    filename_lexical_file: []const u8,
    catalog_encoded: []const u8,
    filename_lexical_encoded: []const u8,
) ManifestError!Manifest {
    const catalog = segment.inspectCatalog(catalog_encoded) catch return error.InvalidFilenameCatalog;
    const lexical = lexical_segment.inspect(filename_lexical_encoded) catch return error.InvalidFilenameLexicalSection;
    if (catalog.vector_dimensions != 0 or catalog.document_count != lexical.document_count) return error.FilenameCountMismatch;
    if ((lexical.version == lexical_segment.version_v3) != base.lexical_v3) return error.InvalidFilenameLexicalSection;
    var value = base;
    value.format_version = version_v2;
    // S6-T9 (v2.6): bit 9 exactly for a record v6 catalog.
    value.catalog_v6 = catalog.format_version == segment.version_catalog_v6;
    if (catalog.checksum_kind == .xxh3_64 or lexical.checksum_kind == .xxh3_64) value.xxh3_sections = true;
    if (value.meta.len == 0) value.meta = "{\"manifest_meta\":2,\"chunkers\":[{\"id\":\"line-window-v1\",\"params\":{\"max_chars\":1600,\"overlap_lines\":3}}],\"roots\":[{\"root_id\":\"r-legacy\",\"label\":\"folder\",\"kind\":\"local\",\"required_labels\":[]}],\"source_section_version\":0}";
    value.filename = .{
        .file_count = catalog.document_count,
        .term_count = lexical.term_count,
        .posting_count = lexical.posting_count,
        .catalog_bytes = catalog_encoded.len,
        .catalog_checksum = catalog.checksum,
        .lexical_bytes = filename_lexical_encoded.len,
        .lexical_checksum = lexical.checksum,
        .catalog_file = catalog_file,
        .lexical_file = filename_lexical_file,
        .policy_id = "filename-field-v1",
    };
    try validateFields(value);
    return value;
}

pub fn validateSnapshotWithFilename(
    value: Manifest,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
    catalog_encoded: []const u8,
    filename_lexical_encoded: []const u8,
) ManifestError!void {
    try validateSnapshot(value, documents_encoded, lexical_encoded);
    try validateFilenameSections(value, catalog_encoded, filename_lexical_encoded);
}
pub fn validateFilenameSections(value: Manifest, catalog_encoded: []const u8, filename_lexical_encoded: []const u8) ManifestError!void {
    const filename = value.filename orelse return error.InvalidFilenamePolicy;
    if (catalog_encoded.len != filename.catalog_bytes) return error.FilenameCatalogSizeMismatch;
    if (filename_lexical_encoded.len != filename.lexical_bytes) return error.FilenameLexicalSizeMismatch;
    const catalog = segment.inspectCatalog(catalog_encoded) catch return error.InvalidFilenameCatalog;
    const lexical = lexical_segment.inspect(filename_lexical_encoded) catch return error.InvalidFilenameLexicalSection;
    if (!value.xxh3_sections and (catalog.checksum_kind != .fnv1a64 or lexical.checksum_kind != .fnv1a64)) return error.InvalidFilenameCatalog;
    // S6-T9 (v2.6, M4): record v6 exactly under bit 9.
    if ((catalog.format_version == segment.version_catalog_v6) != value.catalog_v6) return error.FilenameCatalogVersionMismatch;
    if ((lexical.version == lexical_segment.version_v3) != value.lexical_v3) return error.InvalidFilenameLexicalSection;
    if (catalog.checksum != filename.catalog_checksum) return error.FilenameCatalogChecksumMismatch;
    if (lexical.checksum != filename.lexical_checksum) return error.FilenameLexicalChecksumMismatch;
    if (catalog.document_count != filename.file_count or lexical.document_count != filename.file_count) return error.FilenameCountMismatch;
    if (catalog.vector_dimensions != 0) return error.InvalidFilenameCatalog;
    if (lexical.term_count != filename.term_count) return error.FilenameTermCountMismatch;
    if (lexical.posting_count != filename.posting_count) return error.FilenamePostingCountMismatch;
}

/// The payload strings in order: v1's four, v2's source file and meta, the
/// v2.2 filename extension's three, then the v2.2 state file.
fn payloadStrings(value: Manifest, out: *[10][]const u8) []const []const u8 {
    out[0..4].* = .{ value.analyzer_id, value.embedding_model_id, value.documents_file, value.lexical_file };
    if (value.format_version < version_v2) return out[0..4];
    out[4] = value.source_file;
    out[5] = value.meta;
    var count: usize = 6;
    if (value.filename) |f| {
        out[6..9].* = .{ f.catalog_file, f.lexical_file, f.policy_id };
        count = 9;
    }
    if (value.state) |state| {
        out[count] = state.file;
        count += 1;
    }
    return out[0..count];
}

fn headerLengthOf(value: Manifest) usize {
    if (value.format_version < version_v2) return header_length;
    return header_length_v2 + (if (value.filename != null) filename_header_bytes else 0) + (if (value.state != null) state_header_bytes else 0);
}

pub fn encodedLength(value: Manifest) ManifestError!usize {
    try validateFields(value);
    var payload_length: usize = 0;
    var strings_storage: [10][]const u8 = undefined;
    for (payloadStrings(value, &strings_storage)) |field| {
        payload_length = try checkedAdd(payload_length, @sizeOf(u32));
        payload_length = try checkedAdd(payload_length, field.len);
    }
    return checkedAdd(headerLengthOf(value), payload_length);
}

pub fn encode(value: Manifest, output: []u8) ManifestError![]u8 {
    if (value.format_version >= version_v2) return encodeV2(value, output);
    const required = try encodedLength(value);
    if (output.len < required) return error.BufferTooSmall;
    const payload_length = required - header_length;

    @memcpy(output[0..magic.len], magic);
    var header_offset: usize = magic.len;
    writeU16(output, &header_offset, version);
    writeU16(output, &header_offset, 0);
    writeU64(output, &header_offset, value.generation);
    writeU32(output, &header_offset, @intCast(value.document_count));
    writeU32(output, &header_offset, @intCast(value.vector_dimensions));
    writeU32(output, &header_offset, @intCast(value.term_count));
    writeU32(output, &header_offset, 0);
    writeU64(output, &header_offset, @intCast(value.posting_count));
    writeU64(output, &header_offset, @intCast(value.documents_bytes));
    writeU64(output, &header_offset, value.documents_checksum);
    writeU64(output, &header_offset, @intCast(value.lexical_bytes));
    writeU64(output, &header_offset, value.lexical_checksum);
    writeU32(output, &header_offset, @intCast(payload_length));
    const checksum_offset = header_offset;
    writeU64(output, &header_offset, 0);
    std.debug.assert(header_offset == header_length);

    var payload_offset = header_length;
    inline for (.{ value.analyzer_id, value.embedding_model_id, value.documents_file, value.lexical_file }) |field| {
        writeU32(output, &payload_offset, @intCast(field.len));
        @memcpy(output[payload_offset .. payload_offset + field.len], field);
        payload_offset += field.len;
    }
    std.debug.assert(payload_offset == required);

    var checksum_write_offset = checksum_offset;
    writeU64(output, &checksum_write_offset, manifestChecksum(output[0..checksum_offset], output[header_length..required]));
    return output[0..required];
}

/// The v2 header's flags a manifest value is written with (S6-T57 ruling 1: also what
/// `apply.zig`'s test of a kept generation compares, so that it and the encoder read the same bits).
pub fn flagsOf(value: Manifest) u16 {
    var flags: u16 = 0;
    if (value.hasSource()) flags |= flag_has_source;
    if (value.has_positions) flags |= flag_has_positions;
    if (value.xxh3_sections) flags |= flag_xxh3_sections;
    if (value.lexical_v3) flags |= flag_lexical_v3;
    if (value.text_once) flags |= flag_text_once;
    if (value.lexical_v4) flags |= flag_lexical_v4;
    if (value.state_v3) flags |= flag_state_v3;
    if (value.catalog_v6) flags |= flag_catalog_v6;
    if (value.filename != null) flags |= flag_filename_sections;
    if (value.state != null) flags |= flag_state_section;
    return flags;
}

fn encodeV2(value: Manifest, output: []u8) ManifestError![]u8 {
    const header_len = headerLengthOf(value);
    const required = try encodedLength(value);
    if (output.len < required) return error.BufferTooSmall;
    const payload_length = required - header_len;
    const flags = flagsOf(value);

    @memcpy(output[0..magic_v2.len], magic_v2);
    var header_offset: usize = magic_v2.len;
    writeU16(output, &header_offset, value.format_version);
    writeU16(output, &header_offset, flags);
    writeU64(output, &header_offset, value.generation);
    writeU32(output, &header_offset, @intCast(value.document_count));
    writeU32(output, &header_offset, @intCast(value.vector_dimensions));
    writeU32(output, &header_offset, @intCast(value.term_count));
    writeU32(output, &header_offset, if (value.hasSource()) 1 else 0);
    writeU64(output, &header_offset, @intCast(value.posting_count));
    writeU64(output, &header_offset, @intCast(value.documents_bytes));
    writeU64(output, &header_offset, value.documents_checksum);
    writeU64(output, &header_offset, @intCast(value.lexical_bytes));
    writeU64(output, &header_offset, value.lexical_checksum);
    writeU64(output, &header_offset, @intCast(value.source_bytes));
    writeU64(output, &header_offset, value.source_checksum);
    if (value.filename) |f| {
        writeU32(output, &header_offset, @intCast(f.file_count));
        writeU32(output, &header_offset, @intCast(f.term_count));
        writeU64(output, &header_offset, @intCast(f.posting_count));
        writeU64(output, &header_offset, @intCast(f.catalog_bytes));
        writeU64(output, &header_offset, f.catalog_checksum);
        writeU64(output, &header_offset, @intCast(f.lexical_bytes));
        writeU64(output, &header_offset, f.lexical_checksum);
    }
    if (value.state) |state| {
        writeU64(output, &header_offset, @intCast(state.bytes));
        writeU64(output, &header_offset, state.checksum);
    }
    writeU32(output, &header_offset, @intCast(payload_length));
    const checksum_offset = header_offset;
    writeU64(output, &header_offset, 0);
    std.debug.assert(header_offset == header_len);

    var payload_offset = header_len;
    var strings_storage: [10][]const u8 = undefined;
    for (payloadStrings(value, &strings_storage)) |field| {
        writeU32(output, &payload_offset, @intCast(field.len));
        @memcpy(output[payload_offset .. payload_offset + field.len], field);
        payload_offset += field.len;
    }
    std.debug.assert(payload_offset == required);

    var checksum_write_offset = checksum_offset;
    writeU64(output, &checksum_write_offset, manifestChecksum(output[0..checksum_offset], output[header_len..required]));
    return output[0..required];
}

fn decodeV2(encoded: []const u8) ManifestError!Manifest {
    var cursor = Cursor{ .bytes = encoded, .offset = magic_v2.len };
    const format = try cursor.readU16();
    if (format != version_v2) return error.UnsupportedVersion;
    const flags = try cursor.readU16();
    if (flags & ~known_flags_v2 != 0) return error.UnsupportedFlags;
    const has_filename = flags & flag_filename_sections != 0;
    const has_state = flags & flag_state_section != 0;
    const header_len: usize = header_length_v2 + (if (has_filename) filename_header_bytes else 0) + (if (has_state) state_header_bytes else 0);
    const generation = try cursor.readU64();
    const document_count = try castToUsize(try cursor.readU32());
    const vector_dimensions = try castToUsize(try cursor.readU32());
    const term_count = try castToUsize(try cursor.readU32());
    const source_count = try cursor.readU32();
    const posting_count = try castToUsize(try cursor.readU64());
    const documents_bytes = try castToUsize(try cursor.readU64());
    const documents_checksum = try cursor.readU64();
    const lexical_bytes = try castToUsize(try cursor.readU64());
    const lexical_checksum = try cursor.readU64();
    const source_bytes = try castToUsize(try cursor.readU64());
    const source_checksum = try cursor.readU64();
    var filename: ?FilenameMetadata = null;
    if (has_filename) filename = .{
        .file_count = try castToUsize(try cursor.readU32()),
        .term_count = try castToUsize(try cursor.readU32()),
        .posting_count = try castToUsize(try cursor.readU64()),
        .catalog_bytes = try castToUsize(try cursor.readU64()),
        .catalog_checksum = try cursor.readU64(),
        .lexical_bytes = try castToUsize(try cursor.readU64()),
        .lexical_checksum = try cursor.readU64(),
        .catalog_file = "",
        .lexical_file = "",
        .policy_id = "",
    };
    var state: ?StateMetadata = null;
    if (has_state) state = .{
        .bytes = try castToUsize(try cursor.readU64()),
        .checksum = try cursor.readU64(),
        .file = "",
    };
    const payload_length = try castToUsize(try cursor.readU32());
    const expected_checksum = try cursor.readU64();
    std.debug.assert(cursor.offset == header_len);

    const expected_total = try checkedAdd(header_len, payload_length);
    if (encoded.len < expected_total) return error.Truncated;
    if (encoded.len > expected_total) return error.TrailingData;
    if (manifestChecksum(encoded[0 .. header_len - @sizeOf(u64)], encoded[header_len..]) != expected_checksum) {
        return error.ChecksumMismatch;
    }

    var payload = Cursor{ .bytes = encoded[header_len..] };
    const analyzer_id = try readString(&payload);
    const embedding_model_id = try readString(&payload);
    const documents_file = try readString(&payload);
    const lexical_file = try readString(&payload);
    const source_file = try readString(&payload);
    const meta = try readString(&payload);
    if (filename) |*f| {
        f.catalog_file = try readString(&payload);
        f.lexical_file = try readString(&payload);
        f.policy_id = try readString(&payload);
    }
    if (state) |*bound| bound.file = try readString(&payload);
    if (payload.offset != payload.bytes.len) return error.TrailingData;
    const has_source = flags & flag_has_source != 0;
    if (has_source != (source_count == 1) or source_count > 1 or has_source != (source_file.len != 0)) return error.InvalidSourceSection;
    if (!has_source and (source_bytes != 0 or source_checksum != 0)) return error.InvalidSourceSection;
    const value = Manifest{
        .generation = generation,
        .document_count = document_count,
        .vector_dimensions = vector_dimensions,
        .term_count = term_count,
        .posting_count = posting_count,
        .documents_bytes = documents_bytes,
        .documents_checksum = documents_checksum,
        .lexical_bytes = lexical_bytes,
        .lexical_checksum = lexical_checksum,
        .analyzer_id = analyzer_id,
        .embedding_model_id = embedding_model_id,
        .documents_file = documents_file,
        .lexical_file = lexical_file,
        .format_version = format,
        .filename = filename,
        .state = state,
        .has_positions = flags & flag_has_positions != 0,
        .xxh3_sections = flags & flag_xxh3_sections != 0,
        .lexical_v3 = flags & flag_lexical_v3 != 0,
        .text_once = flags & flag_text_once != 0,
        .lexical_v4 = flags & flag_lexical_v4 != 0,
        .state_v3 = flags & flag_state_v3 != 0,
        .catalog_v6 = flags & flag_catalog_v6 != 0,
        .source_file = source_file,
        .source_bytes = source_bytes,
        .source_checksum = source_checksum,
        .meta = meta,
    };
    try validateFields(value);
    return value;
}

/// S6-T64: `value`, decoded by `decode` from `from`, with every field that points into `from` moved to
/// the same offset and length in `to`, a copy of `from` (the same length and content). Every other
/// field is as it was, so `from` may then be freed. The owner of the type does this, field by field: a
/// field that points into the bytes and is added to `Manifest`, `FilenameMetadata` or `StateMetadata`
/// is moved here too (`tests/open_once_test.zig` fails otherwise). `value` must come from
/// `decode(from)`.
pub fn rebind(value: Manifest, from: []const u8, to: []const u8) Manifest {
    std.debug.assert(from.len == to.len);
    var moved = value;
    moved.analyzer_id = movedField(value.analyzer_id, from, to);
    moved.embedding_model_id = movedField(value.embedding_model_id, from, to);
    moved.documents_file = movedField(value.documents_file, from, to);
    moved.lexical_file = movedField(value.lexical_file, from, to);
    moved.source_file = movedField(value.source_file, from, to);
    moved.meta = movedField(value.meta, from, to);
    if (moved.filename) |*filename| {
        filename.catalog_file = movedField(filename.catalog_file, from, to);
        filename.lexical_file = movedField(filename.lexical_file, from, to);
        filename.policy_id = movedField(filename.policy_id, from, to);
    }
    if (moved.state) |*state| state.file = movedField(state.file, from, to);
    return moved;
}

/// `field`, a slice of `from` or empty, as the same slice of `to`. An empty field (a v1 manifest's
/// defaults point at no bytes of `from`) is the empty string.
fn movedField(field: []const u8, from: []const u8, to: []const u8) []const u8 {
    if (field.len == 0) return "";
    return to[@intFromPtr(field.ptr) - @intFromPtr(from.ptr) ..][0..field.len];
}

/// S6-T59, test builds only: how many times `decode` has been called (the counters of an update's
/// reads of `MANIFEST`, `apply_manifest_once_test.zig`). Atomic: other tests decode on threads.
pub var test_decodes: std.atomic.Value(usize) = .init(0);

pub fn decode(encoded: []const u8) ManifestError!Manifest {
    if (@import("builtin").is_test) _ = test_decodes.fetchAdd(1, .monotonic);
    var cursor = Cursor{ .bytes = encoded };
    const actual_magic = try cursor.take(magic.len);
    if (std.mem.eql(u8, actual_magic, magic_v2)) return decodeV2(encoded);
    if (!std.mem.eql(u8, actual_magic, magic)) return error.BadMagic;
    if (try cursor.readU16() != version) return error.UnsupportedVersion;
    if (try cursor.readU16() != 0) return error.UnsupportedFlags;
    const generation = try cursor.readU64();
    const document_count = try castToUsize(try cursor.readU32());
    const vector_dimensions = try castToUsize(try cursor.readU32());
    const term_count = try castToUsize(try cursor.readU32());
    _ = try cursor.readU32();
    const posting_count = try castToUsize(try cursor.readU64());
    const documents_bytes = try castToUsize(try cursor.readU64());
    const documents_checksum = try cursor.readU64();
    const lexical_bytes = try castToUsize(try cursor.readU64());
    const lexical_checksum = try cursor.readU64();
    const payload_length = try castToUsize(try cursor.readU32());
    const expected_checksum = try cursor.readU64();
    std.debug.assert(cursor.offset == header_length);

    const expected_total = try checkedAdd(header_length, payload_length);
    if (encoded.len < expected_total) return error.Truncated;
    if (encoded.len > expected_total) return error.TrailingData;
    if (manifestChecksum(encoded[0 .. header_length - @sizeOf(u64)], encoded[header_length..]) != expected_checksum) {
        return error.ChecksumMismatch;
    }

    var payload = Cursor{ .bytes = encoded[header_length..] };
    const analyzer_id = try readString(&payload);
    const embedding_model_id = try readString(&payload);
    const documents_file = try readString(&payload);
    const lexical_file = try readString(&payload);
    if (payload.offset != payload.bytes.len) return error.TrailingData;
    const value = Manifest{
        .generation = generation,
        .document_count = document_count,
        .vector_dimensions = vector_dimensions,
        .term_count = term_count,
        .posting_count = posting_count,
        .documents_bytes = documents_bytes,
        .documents_checksum = documents_checksum,
        .lexical_bytes = lexical_bytes,
        .lexical_checksum = lexical_checksum,
        .analyzer_id = analyzer_id,
        .embedding_model_id = embedding_model_id,
        .documents_file = documents_file,
        .lexical_file = lexical_file,
    };
    try validateFields(value);
    return value;
}

pub fn validateSnapshot(
    value: Manifest,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
) ManifestError!void {
    _ = try validateSnapshotHeaders(value, documents_encoded, lexical_encoded);
}

/// The two section headers `validateSnapshotHeaders` checked (each
/// section's checksum computed once, against its bytes).
pub const SnapshotHeaders = struct {
    documents: segment.Header,
    lexical: lexical_segment.Header,
};

/// `validateSnapshot`, returning the headers it inspected so a decoder can
/// skip a second checksum pass (S4-T1: `snapshot_open` computes each
/// section's checksum once; it used to compute it three times).
pub fn validateSnapshotHeaders(
    value: Manifest,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
) ManifestError!SnapshotHeaders {
    try validateFields(value);
    if (documents_encoded.len != value.documents_bytes) return error.DocumentSectionSizeMismatch;
    if (lexical_encoded.len != value.lexical_bytes) return error.LexicalSectionSizeMismatch;
    const document_header = segment.inspect(documents_encoded) catch return error.InvalidDocumentSection;
    const lexical_header = lexical_segment.inspect(lexical_encoded) catch return error.InvalidLexicalSection;
    if (document_header.checksum != value.documents_checksum) return error.DocumentSectionChecksumMismatch;
    if (lexical_header.checksum != value.lexical_checksum) return error.LexicalSectionChecksumMismatch;
    if (document_header.document_count != value.document_count or lexical_header.document_count != value.document_count) {
        return error.DocumentCountMismatch;
    }
    if (document_header.vector_dimensions != value.vector_dimensions) return error.VectorDimensionMismatch;
    if (lexical_header.term_count != value.term_count) return error.TermCountMismatch;
    if (lexical_header.posting_count != value.posting_count) return error.PostingCountMismatch;
    // S3-T2: the flag and the section agree (`HYBLEX02` exactly when set).
    if (lexical_header.hasPositions() != value.has_positions) return error.InvalidLexicalSection;
    // S6-T8: `HYBLEX04` exactly under bit 7, and only with bit 5 (the v3
    // family: `HYBLEX03` or `HYBLEX04` exactly under bit 5).
    const lexical_v4 = lexical_header.version == lexical_segment.version_v4;
    if ((lexical_header.version == lexical_segment.version_v3 or lexical_v4) != value.lexical_v3) return error.InvalidLexicalSection;
    if (lexical_v4 != value.lexical_v4) return error.InvalidLexicalSection;
    // S6-T7: record v5 exactly when the flag says so.
    if ((document_header.format_version == segment.version_v5) != value.text_once) return error.InvalidDocumentSection;
    // S4-T1: an XXH3 section only under a manifest that says so.
    if (!value.xxh3_sections) {
        if (document_header.checksum_kind != .fnv1a64) return error.InvalidDocumentSection;
        if (lexical_header.checksum_kind != .fnv1a64) return error.InvalidLexicalSection;
    }
    return .{ .documents = document_header, .lexical = lexical_header };
}

/// Check the source section bytes a generation names (null when the
/// manifest binds none) against the manifest's length and checksum.
pub fn validateSource(value: Manifest, source_encoded: ?[]const u8) ManifestError!void {
    if (!value.hasSource()) {
        if (source_encoded != null) return error.SourceSectionUnexpected;
        return;
    }
    const bytes = source_encoded orelse return error.SourceSectionMissing;
    if (bytes.len != value.source_bytes) return error.SourceSectionSizeMismatch;
    const header = source_section.inspect(bytes) catch return error.InvalidSourceSection;
    if (header.checksum != value.source_checksum) return error.SourceSectionChecksumMismatch;
    if (!value.xxh3_sections and header.checksum_kind != .fnv1a64) return error.InvalidSourceSection;
    // S6-T7: `HYBSRC02` exactly when the flag says so.
    if ((header.format == 2) != value.text_once) return error.InvalidSourceSection;
}

/// Check the recovery-state section bytes a generation names (null when
/// the manifest binds none) against the manifest's length and checksum
/// (v2.2, S4-T2 R3). Writers only.
pub fn validateState(value: Manifest, state_encoded: ?[]const u8) ManifestError!void {
    const state = value.state orelse {
        if (state_encoded != null) return error.StateSectionUnexpected;
        return;
    };
    const bytes = state_encoded orelse return error.StateSectionMissing;
    if (bytes.len != state.bytes) return error.StateSectionSizeMismatch;
    const header = state_section.inspect(bytes) catch |err| switch (err) {
        error.ChecksumMismatch => return error.StateSectionChecksumMismatch,
        else => return error.InvalidStateSection,
    };
    if (header.checksum != state.checksum) return error.StateSectionChecksumMismatch;
    if (!value.xxh3_sections and header.checksum_kind != .fnv1a64) return error.InvalidStateSection;
    // S6-T9 (v2.6, M3): `HYBSTA03` exactly under bit 8.
    if ((header.form == .binary_v3) != value.state_v3) return error.StateSectionVersionMismatch;
}

/// `base` binding the recovery-state section `state_encoded` as `file`.
pub fn withState(base: Manifest, file: []const u8, state_encoded: []const u8) ManifestError!Manifest {
    const header = state_section.inspect(state_encoded) catch return error.InvalidStateSection;
    var value = base;
    value.state = .{ .file = file, .bytes = state_encoded.len, .checksum = header.checksum };
    value.state_v3 = header.form == .binary_v3;
    if (header.checksum_kind == .xxh3_64) value.xxh3_sections = true;
    try validateFields(value);
    return value;
}

fn validateFields(value: Manifest) ManifestError!void {
    if (value.generation == 0) return error.GenerationZero;
    // S6-T9 (v2.6, M1 and M2): each version bit needs its section.
    if (value.state_v3 and value.state == null) return error.StateVersionFlagWithoutSection;
    if (value.catalog_v6 and value.filename == null) return error.CatalogVersionFlagWithoutSection;
    if (value.document_count > std.math.maxInt(u32) or
        value.vector_dimensions > std.math.maxInt(u32) or
        value.term_count > std.math.maxInt(u32)) return error.CountOverflow;
    try validateIdentifier(value.analyzer_id);
    try validateIdentifier(value.embedding_model_id);
    try validateFilename(value.documents_file);
    try validateFilename(value.lexical_file);
    if (std.mem.eql(u8, value.documents_file, value.lexical_file)) return error.SameFilename;
    if (value.filename) |filename| {
        if (filename.file_count > std.math.maxInt(u32) or filename.term_count > std.math.maxInt(u32) or
            filename.posting_count > std.math.maxInt(u64) or filename.catalog_bytes > std.math.maxInt(u64) or
            filename.lexical_bytes > std.math.maxInt(u64)) return error.CountOverflow;
        try validateFilename(filename.catalog_file);
        try validateFilename(filename.lexical_file);
        try validateIdentifier(filename.policy_id);
        if (!std.mem.eql(u8, filename.policy_id, "filename-field-v1")) return error.InvalidFilenamePolicy;
        const names = .{ value.documents_file, value.lexical_file, filename.catalog_file, filename.lexical_file };
        if (value.hasSource() and (std.mem.eql(u8, value.source_file, filename.catalog_file) or std.mem.eql(u8, value.source_file, filename.lexical_file))) return error.SameFilename;
        inline for (0..4) |i| inline for (i + 1..4) |j| {
            if (std.mem.eql(u8, names[i], names[j])) return error.SameFilename;
        };
    }
    if (value.format_version < version_v2) {
        if (value.format_version != version or value.hasSource() or value.meta.len != 0 or value.has_positions or value.xxh3_sections or value.filename != null or value.state != null)
            return error.UnsupportedVersion;
        return;
    }
    if (value.format_version != version_v2) return error.UnsupportedVersion;
    if (value.state) |state| {
        try validateFilename(state.file);
        if (state.bytes < state_section.header_length) return error.InvalidStateSection;
        if (std.mem.eql(u8, state.file, value.documents_file) or std.mem.eql(u8, state.file, value.lexical_file) or
            (value.hasSource() and std.mem.eql(u8, state.file, value.source_file))) return error.SameFilename;
        if (value.filename) |f| if (std.mem.eql(u8, state.file, f.catalog_file) or std.mem.eql(u8, state.file, f.lexical_file)) return error.SameFilename;
    }
    if (value.hasSource()) {
        try validateFilename(value.source_file);
        if (std.mem.eql(u8, value.source_file, value.documents_file) or std.mem.eql(u8, value.source_file, value.lexical_file))
            return error.SameFilename;
    } else if (value.source_bytes != 0 or value.source_checksum != 0) return error.InvalidSourceSection;
    if (value.meta.len < 2 or value.meta.len > std.math.maxInt(u32) or value.meta[0] != '{' or value.meta[value.meta.len - 1] != '}' or
        !std.unicode.utf8ValidateSlice(value.meta) or std.mem.indexOfScalar(u8, value.meta, 0) != null)
        return error.InvalidMeta;
}

// ------------------------------------------------------------------ meta ---

pub const ChunkerEntry = struct {
    id: []const u8,
    max_chars: usize,
    overlap_lines: usize,
};

pub const RootEntry = struct {
    root_id: []const u8,
    label: []const u8,
    kind: []const u8,
    /// S3-T3: labels every document of the root also requires (they add to
    /// each document's own labels, `docs/authorization.md`).
    required_labels: []const []const u8 = &.{},
    retain_source: bool,
    /// S3-T3: where the root came from: `folder` (`index_folder`'s walk) or
    /// `host` (`apply_changes`). Absent in S3-T1 metas: read as `folder`.
    origin: []const u8 = "folder",
};

/// S3-T3: a file the host named but whose bytes have not arrived
/// (`apply_changes` op `pending`): listed by name in the generation so a
/// reader can count it without `INDEX-STATE.json`.
pub const PendingEntry = struct {
    root_id: []const u8,
    path: []const u8,
    size: ?u64 = null,
    required_labels: []const []const u8 = &.{},
    /// `skipped` entries only: `too_large`, `unreadable` or `budget_exhausted`.
    reason: ?[]const u8 = null,
};

pub const Meta = struct {
    chunkers: []ChunkerEntry,
    roots: []RootEntry,
    source_section_version: u32,
    pending: []PendingEntry = &.{},
    /// S3-T3: indexed files that produced no chunk (an empty or blank file),
    /// listed so a reader can list them and knows their labels.
    unchunked: []PendingEntry = &.{},
    /// S3-T3: files a writer was given but could not index in full (too
    /// large: absent; unreadable or over the run's byte budget: their
    /// previous chunks, if any, kept), until a later change of the path. A
    /// result over a scope holding one says `truncated`.
    skipped: []PendingEntry = &.{},
    /// S6-T23 (CAP-24 FR-36): the id of the rule a walk chose this
    /// generation's files by (`readable.id`, `text-sniff-v1`); null when no
    /// walk did (a host batch, an import) or an engine before contract 2.9.0
    /// wrote it.
    readable: ?[]const u8 = null,
    /// The text of the `profile` value as it stands in `meta`, and whether the key was given twice:
    /// what an update reads the previous generation's binding from (`profileBindingOfValue`, S6-T65),
    /// so that it does not scan `meta` a second time.
    profile_value: ?[]const u8 = null,
    profile_repeated: bool = false,

    /// The chunker id a record's `chunker_index` names, or null.
    pub fn chunkerId(meta: Meta, index: u16) ?[]const u8 {
        if (index >= meta.chunkers.len) return null;
        return meta.chunkers[index].id;
    }
};

/// Write the `meta` object (keys in the order of
/// `docs/manifest-format-v2.md`). Owned by `allocator`.
pub fn writeMeta(
    allocator: std.mem.Allocator,
    chunkers: []const ChunkerEntry,
    roots: []const RootEntry,
    source_section_version: u32,
) error{OutOfMemory}![]u8 {
    return writeMetaPending(allocator, chunkers, roots, &.{}, &.{}, &.{}, source_section_version, false);
}

/// `writeMeta` plus the generation's pending files (S3-T3), written as
/// `pending` after `roots` only when there is at least one. `readable`
/// (S6-T23, FR-36): the generation's files were chosen by a walk under
/// `text-sniff-v1`, written as `readable` after `chunkers`.
pub fn writeMetaPending(
    allocator: std.mem.Allocator,
    chunkers: []const ChunkerEntry,
    roots: []const RootEntry,
    pending: []const PendingEntry,
    unchunked: []const PendingEntry,
    skipped: []const PendingEntry,
    source_section_version: u32,
    readable: bool,
) error{OutOfMemory}![]u8 {
    var out: std.Io.Writer.Allocating = .init(allocator);
    errdefer out.deinit();
    var json = std.json.Stringify{ .writer = &out.writer };
    writeMetaJson(&json, chunkers, roots, pending, unchunked, skipped, source_section_version, readable) catch return error.OutOfMemory;
    return out.toOwnedSlice() catch error.OutOfMemory;
}

fn writeLabels(json: *std.json.Stringify, labels: []const []const u8) !void {
    try json.beginArray();
    for (labels) |label| try json.write(label);
    try json.endArray();
}

fn writeFileList(json: *std.json.Stringify, name: []const u8, entries: []const PendingEntry) !void {
    if (entries.len == 0) return;
    try json.objectField(name);
    try json.beginArray();
    for (entries) |entry| {
        try json.beginObject();
        try json.objectField("root_id");
        try json.write(entry.root_id);
        try json.objectField("path");
        try json.write(entry.path);
        try json.objectField("size");
        try json.write(entry.size);
        try json.objectField("required_labels");
        try writeLabels(json, entry.required_labels);
        if (entry.reason) |reason| {
            try json.objectField("reason");
            try json.write(reason);
        }
        try json.endObject();
    }
    try json.endArray();
}

/// The walk's readable-set rule (S6-T23, FR-36), as the meta records it.
/// `indexer.zig` holds the rule; its id and parameters are repeated here so
/// the format module imports no writer.
pub const readable_meta = "{\"id\":\"text-sniff-v1\",\"head_bytes\":8192,\"control_share_max\":0.01}";

fn writeMetaJson(json: *std.json.Stringify, chunkers: []const ChunkerEntry, roots: []const RootEntry, pending: []const PendingEntry, unchunked: []const PendingEntry, skipped: []const PendingEntry, source_section_version: u32, readable: bool) !void {
    try json.beginObject();
    try json.objectField("manifest_meta");
    try json.write(@as(u32, 2));
    try json.objectField("chunkers");
    try json.beginArray();
    for (chunkers) |entry| {
        try json.beginObject();
        try json.objectField("id");
        try json.write(entry.id);
        try json.objectField("params");
        try json.beginObject();
        try json.objectField("max_chars");
        try json.write(entry.max_chars);
        try json.objectField("overlap_lines");
        try json.write(entry.overlap_lines);
        if (std.mem.eql(u8, entry.id, "md-section-v1")) {
            try json.objectField("front_matter");
            try json.write("yaml-v1");
        }
        try json.endObject();
        try json.endObject();
    }
    try json.endArray();
    if (readable) {
        try json.objectField("readable");
        try json.print("{s}", .{readable_meta});
    }
    try json.objectField("roots");
    try json.beginArray();
    for (roots) |root| {
        try json.beginObject();
        try json.objectField("root_id");
        try json.write(root.root_id);
        try json.objectField("label");
        try json.write(root.label);
        try json.objectField("kind");
        try json.write(root.kind);
        try json.objectField("required_labels");
        try writeLabels(json, root.required_labels);
        try json.objectField("retain_source");
        try json.write(root.retain_source);
        try json.objectField("origin");
        try json.write(root.origin);
        try json.endObject();
    }
    try json.endArray();
    try writeFileList(json, "pending", pending);
    try writeFileList(json, "unchunked", unchunked);
    try writeFileList(json, "skipped", skipped);
    try json.objectField("source_section_version");
    try json.write(source_section_version);
    try json.endObject();
}

/// S6-T28 (CAP-27, FR-49): the profile section a generation binds, by the
/// meta's `profile` key, not a manifest flag bit: a reader that does not know
/// the key ignores it (`parseMeta` skips unknown keys), where an unknown flag
/// bit is refused. The checksum is the section header's, as 16 lowercase hex
/// digits.
pub const ProfileBinding = struct { file: []const u8, bytes: u64, checksum: u64 };

pub const ProfileBindingError = error{
    InvalidProfileSection,
    ProfileSectionMissing,
    ProfileSectionUnexpected,
    ProfileSectionSizeMismatch,
    ProfileSectionChecksumMismatch,
};

/// A `profile-N.hybprf` name (no directory, no other file).
pub fn isProfileFileName(name: []const u8) bool {
    const prefix = "profile-";
    const suffix = ".hybprf";
    if (!std.mem.startsWith(u8, name, prefix) or !std.mem.endsWith(u8, name, suffix) or name.len <= prefix.len + suffix.len) return false;
    const digits = name[prefix.len .. name.len - suffix.len];
    for (digits) |c| if (c < '0' or c > '9') return false;
    return !(digits.len > 1 and digits[0] == '0');
}

/// S6-T65, test builds only: how often a binding was read by scanning the whole `meta`
/// (`profileBinding`) and from the kept `profile` value (`profileBindingOfValue`).
pub var test_binding_scans: std.atomic.Value(usize) = .init(0);
pub var test_binding_reads: std.atomic.Value(usize) = .init(0);

/// The binding in `meta` (an empty meta, as a v1 manifest has, binds none).
pub fn profileBinding(allocator: std.mem.Allocator, meta: []const u8) error{ OutOfMemory, InvalidMeta }!?ProfileBinding {
    if (@import("builtin").is_test) _ = test_binding_scans.fetchAdd(1, .monotonic);
    if (meta.len == 0) return null;
    const Binding = struct { file: []const u8, bytes: u64, checksum: []const u8 };
    const Envelope = struct { profile: ?Binding = null };
    const envelope = std.json.parseFromSliceLeaky(Envelope, allocator, meta, .{ .ignore_unknown_fields = true }) catch |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        else => return error.InvalidMeta,
    };
    return try checkedBinding(envelope.profile orelse return null);
}

const RawBinding = struct { file: []const u8, bytes: u64, checksum: []const u8 };

/// `profileBinding` from the `profile` value alone, as `parseMetaWith` kept it.
pub fn profileBindingOfValue(allocator: std.mem.Allocator, parsed: Meta) error{ OutOfMemory, InvalidMeta }!?ProfileBinding {
    if (@import("builtin").is_test) _ = test_binding_reads.fetchAdd(1, .monotonic);
    const value = parsed.profile_value orelse return null;
    if (parsed.profile_repeated) return error.InvalidMeta;
    const binding = std.json.parseFromSliceLeaky(?RawBinding, allocator, value, .{ .ignore_unknown_fields = true }) catch |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        else => return error.InvalidMeta,
    };
    return try checkedBinding(binding orelse return null);
}

fn checkedBinding(binding: anytype) error{InvalidMeta}!ProfileBinding {
    if (!isProfileFileName(binding.file) or binding.checksum.len != 16) return error.InvalidMeta;
    const value = std.fmt.parseInt(u64, binding.checksum, 16) catch return error.InvalidMeta;
    return .{ .file = binding.file, .bytes = binding.bytes, .checksum = value };
}

/// `meta` with the `profile` key appended (its last key). Owned by `allocator`.
pub fn withProfileMeta(allocator: std.mem.Allocator, meta: []const u8, binding: ProfileBinding) error{OutOfMemory}![]u8 {
    std.debug.assert(meta.len >= 2 and meta[meta.len - 1] == '}');
    return std.fmt.allocPrint(allocator, "{s},\"profile\":{{\"file\":\"{s}\",\"bytes\":{d},\"checksum\":\"{x:0>16}\"}}}}", .{ meta[0 .. meta.len - 1], binding.file, binding.bytes, binding.checksum });
}

/// Check the profile section bytes against the binding (writers only).
pub fn validateProfile(binding: ?ProfileBinding, bytes: ?[]const u8) ProfileBindingError!void {
    const bound = binding orelse {
        if (bytes != null) return error.ProfileSectionUnexpected;
        return;
    };
    const encoded = bytes orelse return error.ProfileSectionMissing;
    if (encoded.len != bound.bytes) return error.ProfileSectionSizeMismatch;
    if (encoded.len < 32 or !std.mem.eql(u8, encoded[0..8], "HYBPRF01")) return error.InvalidProfileSection;
    if (std.mem.readInt(u64, encoded[24..32], .little) != bound.checksum) return error.ProfileSectionChecksumMismatch;
    // The bytes against their own header (XXH3-64, seed 0, as `checksum.compute`).
    var state = std.hash.XxHash3.init(0);
    state.update(encoded[0..24]);
    state.update(encoded[32..]);
    if (state.final() != bound.checksum) return error.ProfileSectionChecksumMismatch;
}

/// S6-T59: test builds only: the allocator under `parseMeta`'s scratch, so that a test can count
/// what the parse still holds when it returns. Null is the page allocator.
pub var test_scratch_allocator: ?std.mem.Allocator = null;

/// S6-T62 (RV2), test builds only: the bytes of the page allocator that the parse's scratch holds
/// when `test_scratch_allocator` is null, the path a host runs. Atomic: parses run from threads.
pub var test_page_live: std.atomic.Value(usize) = .init(0);

/// The page allocator, counted into `test_page_live`; test builds only.
const CountedPages = struct {
    fn alloc(_: *anyopaque, len: usize, alignment: std.mem.Alignment, ret_addr: usize) ?[*]u8 {
        const pointer = std.heap.page_allocator.rawAlloc(len, alignment, ret_addr) orelse return null;
        _ = test_page_live.fetchAdd(len, .monotonic);
        return pointer;
    }
    fn resize(_: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret_addr: usize) bool {
        if (!std.heap.page_allocator.rawResize(memory, alignment, new_len, ret_addr)) return false;
        account(memory.len, new_len);
        return true;
    }
    fn remap(_: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret_addr: usize) ?[*]u8 {
        const pointer = std.heap.page_allocator.rawRemap(memory, alignment, new_len, ret_addr) orelse return null;
        account(memory.len, new_len);
        return pointer;
    }
    fn free(_: *anyopaque, memory: []u8, alignment: std.mem.Alignment, ret_addr: usize) void {
        _ = test_page_live.fetchSub(memory.len, .monotonic);
        std.heap.page_allocator.rawFree(memory, alignment, ret_addr);
    }
    fn account(old_len: usize, new_len: usize) void {
        if (new_len >= old_len) {
            _ = test_page_live.fetchAdd(new_len - old_len, .monotonic);
        } else _ = test_page_live.fetchSub(old_len - new_len, .monotonic);
    }
    const allocator: std.mem.Allocator = .{ .ptr = undefined, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
};

fn scratchBacking() std.mem.Allocator {
    if (@import("builtin").is_test) {
        if (test_scratch_allocator) |named| return named;
        return CountedPages.allocator;
    }
    return std.heap.page_allocator;
}

/// A JSON step's error as `parseMeta` reports it: out of memory, else a `meta` it refuses.
fn scanned(result: anytype) error{ OutOfMemory, InvalidMeta }!@typeInfo(@TypeOf(result)).error_union.payload {
    return result catch |err| switch (@as(anyerror, err)) {
        error.OutOfMemory => error.OutOfMemory,
        else => error.InvalidMeta,
    };
}

/// S6-T63: where `parseMetaWith` puts the three file lists, for a caller that gives them back before
/// the rest of the result. Both are arenas of the caller's: nothing of them is freed one by one.
pub const ListAllocators = struct {
    /// The three lists' arrays (`pending`, `unchunked`, `skipped`).
    arrays: std.mem.Allocator,
    /// The strings and label arrays of the `pending` and `unchunked` entries. Those of `skipped`
    /// are in the result's allocator: a writer keeps them (`apply.loadPrevious`).
    pending_strings: std.mem.Allocator,
};

/// `parseMetaWith` with everything in `allocator`.
pub fn parseMeta(allocator: std.mem.Allocator, meta: []const u8) error{ OutOfMemory, InvalidMeta }!Meta {
    return parseMetaWith(allocator, .{ .arrays = allocator, .pending_strings = allocator }, meta);
}

/// Parse a v2 manifest's `meta`. The result is owned by `allocator` (an arena: on an error, what
/// was copied before it is left to the arena), except the lists' parts that `into` names. No tree of the file lists is built (S6-T62): the
/// top level is read by a scanner; `manifest_meta`, `chunkers`, `roots`, `source_section_version`
/// and `readable` are each read as one small `std.json.Value`; each element of `pending`,
/// `unchunked` and `skipped` is one `Value` in an arena reset after each, checked and copied by
/// `parseEntry`. A known top-level key given twice is refused, `null` included; an unknown key is
/// skipped, and `profile`'s value is kept as text besides (`Meta.profile_value`). Every string of the result is a copy in `allocator`, each list is allocated once, and
/// every other allocation is over the page allocator and released before the return, on every way
/// out, so nothing of the result points into the scratch. A parse holds no state shared with
/// another.
pub fn parseMetaWith(allocator: std.mem.Allocator, into: ListAllocators, meta: []const u8) error{ OutOfMemory, InvalidMeta }!Meta {
    const backing = scratchBacking();
    var small_state = std.heap.ArenaAllocator.init(backing);
    defer small_state.deinit();
    const small = small_state.allocator();
    var element_state = std.heap.ArenaAllocator.init(backing);
    defer element_state.deinit();
    var scanner = std.json.Scanner.initCompleteInput(small, meta);
    defer scanner.deinit();
    const options: std.json.ParseOptions = .{ .ignore_unknown_fields = true, .max_value_len = meta.len, .allocate = .alloc_if_needed };

    const Key = enum { manifest_meta, chunkers, roots, pending, unchunked, skipped, readable, source_section_version };
    var seen = std.EnumSet(Key).empty;
    var marker: std.json.Value = .null;
    var chunker_values: std.json.Value = .null;
    var root_values: std.json.Value = .null;
    var source_version: std.json.Value = .{ .integer = 0 };
    var readable_value: ?std.json.Value = null;
    var pending: []PendingEntry = &.{};
    var unchunked: []PendingEntry = &.{};
    var skipped: []PendingEntry = &.{};
    var profile_value: ?[]const u8 = null;
    var profile_repeated = false;

    if (try scanned(scanner.next()) != .object_begin) return error.InvalidMeta;
    while (true) {
        const name = switch (try scanned(scanner.nextAllocMax(small, .alloc_if_needed, meta.len))) {
            .object_end => break,
            .string, .allocated_string => |text| text,
            else => return error.InvalidMeta,
        };
        const key = std.meta.stringToEnum(Key, name) orelse {
            if (std.mem.eql(u8, name, "profile")) {
                _ = try scanned(scanner.peekNextTokenType());
                const start = scanner.cursor;
                try scanned(scanner.skipValue());
                profile_repeated = profile_value != null;
                profile_value = try allocator.dupe(u8, meta[start..scanner.cursor]);
            } else try scanned(scanner.skipValue());
            continue;
        };
        if (seen.contains(key)) return error.InvalidMeta;
        seen.insert(key);
        switch (key) {
            .manifest_meta => marker = try scanned(std.json.innerParse(std.json.Value, small, &scanner, options)),
            .chunkers => chunker_values = try scanned(std.json.innerParse(std.json.Value, small, &scanner, options)),
            .roots => root_values = try scanned(std.json.innerParse(std.json.Value, small, &scanner, options)),
            .source_section_version => source_version = try scanned(std.json.innerParse(std.json.Value, small, &scanner, options)),
            // A `null` here is the key absent.
            .readable => if (try scanned(scanner.peekNextTokenType()) == .null) {
                _ = try scanned(scanner.next());
            } else {
                readable_value = try scanned(std.json.innerParse(std.json.Value, small, &scanner, options));
            },
            .pending, .unchunked, .skipped => {
                const token = try scanned(scanner.peekNextTokenType());
                if (token == .null) {
                    _ = try scanned(scanner.next());
                    continue;
                }
                if (token != .array_begin) return error.InvalidMeta;
                _ = try scanned(scanner.next());
                // The working list is on the scratch's backing; the result's list is exact.
                var working: std.ArrayList(PendingEntry) = .empty;
                defer working.deinit(backing);
                while (try scanned(scanner.peekNextTokenType()) != .array_end) {
                    const item = try scanned(std.json.innerParse(std.json.Value, element_state.allocator(), &scanner, options));
                    try working.append(backing, try parseEntry(if (key == .skipped) allocator else into.pending_strings, item));
                    // `false` (the one consolidating allocation was refused) leaves the arena its
                    // last node, so the next element allocates what it needs: the result is the same.
                    _ = element_state.reset(.retain_capacity);
                }
                _ = try scanned(scanner.next());
                const exact = try into.arrays.dupe(PendingEntry, working.items);
                switch (key) {
                    .pending => pending = exact,
                    .unchunked => unchunked = exact,
                    else => skipped = exact,
                }
            },
        }
    }
    if (try scanned(scanner.next()) != .end_of_document) return error.InvalidMeta;

    if (marker != .integer or marker.integer != 2) return error.InvalidMeta;
    if (chunker_values != .array) return error.InvalidMeta;
    const chunkers = try allocator.alloc(ChunkerEntry, chunker_values.array.items.len);
    for (chunker_values.array.items, chunkers) |item, *entry| {
        if (item != .object) return error.InvalidMeta;
        const id = item.object.get("id") orelse return error.InvalidMeta;
        const params = item.object.get("params") orelse return error.InvalidMeta;
        if (id != .string or id.string.len == 0 or params != .object) return error.InvalidMeta;
        entry.* = .{
            .id = try allocator.dupe(u8, id.string),
            .max_chars = try positiveField(params.object, "max_chars"),
            .overlap_lines = try nonNegativeField(params.object, "overlap_lines"),
        };
    }
    if (root_values != .array) return error.InvalidMeta;
    const roots = try allocator.alloc(RootEntry, root_values.array.items.len);
    for (root_values.array.items, roots) |item, *entry| {
        if (item != .object) return error.InvalidMeta;
        const root_id = item.object.get("root_id") orelse return error.InvalidMeta;
        const label = item.object.get("label") orelse return error.InvalidMeta;
        const kind = item.object.get("kind") orelse return error.InvalidMeta;
        if (root_id != .string or root_id.string.len == 0 or label != .string or kind != .string) return error.InvalidMeta;
        const retain = item.object.get("retain_source") orelse std.json.Value{ .bool = false };
        if (retain != .bool) return error.InvalidMeta;
        const origin = item.object.get("origin") orelse std.json.Value{ .string = "folder" };
        if (origin != .string or origin.string.len == 0) return error.InvalidMeta;
        entry.* = .{
            .root_id = try allocator.dupe(u8, root_id.string),
            .label = try allocator.dupe(u8, label.string),
            .kind = try allocator.dupe(u8, kind.string),
            .required_labels = try parseLabels(allocator, item.object.get("required_labels")),
            .retain_source = retain.bool,
            .origin = try allocator.dupe(u8, origin.string),
        };
    }
    for (roots, 0..) |root, index| {
        for (roots[0..index]) |earlier| if (std.mem.eql(u8, earlier.root_id, root.root_id)) return error.InvalidMeta;
    }
    // S6-T7: 2 is `HYBSRC02`.
    if (source_version != .integer or source_version.integer < 0 or source_version.integer > 2) return error.InvalidMeta;
    return .{
        .chunkers = chunkers,
        .roots = roots,
        .source_section_version = @intCast(source_version.integer),
        .pending = pending,
        .unchunked = unchunked,
        .skipped = skipped,
        .profile_value = profile_value,
        .profile_repeated = profile_repeated,
        // A shape this reader does not know is read as no rule: the key is
        // descriptive, never needed to open or update the index.
        .readable = if (readable_value) |value| switch (value) {
            .object => |object_value| if (object_value.get("id")) |id| switch (id) {
                .string => |text| try allocator.dupe(u8, text),
                else => null,
            } else null,
            else => null,
        } else null,
    };
}

/// One element of `pending`, `unchunked` or `skipped`, checked and copied into `allocator`.
fn parseEntry(allocator: std.mem.Allocator, item: std.json.Value) error{ OutOfMemory, InvalidMeta }!PendingEntry {
    if (item != .object) return error.InvalidMeta;
    const root_id = item.object.get("root_id") orelse return error.InvalidMeta;
    const path = item.object.get("path") orelse return error.InvalidMeta;
    if (root_id != .string or path != .string or path.string.len == 0) return error.InvalidMeta;
    const size_value = item.object.get("size") orelse std.json.Value.null;
    const size: ?u64 = switch (size_value) {
        .null => null,
        .integer => |n| std.math.cast(u64, n) orelse return error.InvalidMeta,
        else => return error.InvalidMeta,
    };
    return .{
        .root_id = try allocator.dupe(u8, root_id.string),
        .path = try allocator.dupe(u8, path.string),
        .size = size,
        .required_labels = try parseLabels(allocator, item.object.get("required_labels")),
        .reason = if (item.object.get("reason")) |r| (if (r == .string) try allocator.dupe(u8, r.string) else return error.InvalidMeta) else null,
    };
}

fn parseLabels(allocator: std.mem.Allocator, value: ?std.json.Value) error{ OutOfMemory, InvalidMeta }![]const []const u8 {
    const present = value orelse return &.{};
    if (present != .array) return error.InvalidMeta;
    const labels = try allocator.alloc([]const u8, present.array.items.len);
    for (present.array.items, labels) |item, *label| {
        if (item != .string or item.string.len == 0) return error.InvalidMeta;
        label.* = try allocator.dupe(u8, item.string);
    }
    return labels;
}

fn positiveField(object: std.json.ObjectMap, name: []const u8) error{InvalidMeta}!usize {
    const value = try nonNegativeField(object, name);
    if (value == 0) return error.InvalidMeta;
    return value;
}

fn nonNegativeField(object: std.json.ObjectMap, name: []const u8) error{InvalidMeta}!usize {
    const value = object.get(name) orelse return error.InvalidMeta;
    if (value != .integer or value.integer < 0) return error.InvalidMeta;
    return std.math.cast(usize, value.integer) orelse error.InvalidMeta;
}

fn validateIdentifier(value: []const u8) ManifestError!void {
    if (value.len == 0 or value.len > std.math.maxInt(u32)) return error.InvalidIdentifier;
    for (value) |byte| {
        if (byte == 0 or byte == '\n' or byte == '\r') return error.InvalidIdentifier;
    }
}

fn validateFilename(value: []const u8) ManifestError!void {
    if (value.len == 0 or value.len > std.math.maxInt(u32) or std.mem.eql(u8, value, ".") or std.mem.eql(u8, value, "..")) {
        return error.UnsafeFilename;
    }
    for (value) |byte| {
        if (byte == 0 or byte == '/' or byte == '\\' or byte == '\n' or byte == '\r') return error.UnsafeFilename;
    }
}

fn readString(cursor: *Cursor) ManifestError![]const u8 {
    const length = try castToUsize(try cursor.readU32());
    return cursor.take(length);
}

fn checkedAdd(left: usize, right: usize) ManifestError!usize {
    return std.math.add(usize, left, right) catch error.SizeOverflow;
}

fn castToUsize(value: anytype) ManifestError!usize {
    return std.math.cast(usize, value) orelse error.SizeOverflow;
}

fn manifestChecksum(header_without_checksum: []const u8, payload: []const u8) u64 {
    var value: u64 = 14_695_981_039_346_656_037;
    value = checksumUpdate(value, header_without_checksum);
    value = checksumUpdate(value, payload);
    return value;
}

fn checksumUpdate(initial: u64, bytes: []const u8) u64 {
    var value = initial;
    for (bytes) |byte| {
        value ^= byte;
        value *%= 1_099_511_628_211;
    }
    return value;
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

    fn take(cursor: *Cursor, length: usize) ManifestError![]const u8 {
        const end = try checkedAdd(cursor.offset, length);
        if (end > cursor.bytes.len) return error.Truncated;
        defer cursor.offset = end;
        return cursor.bytes[cursor.offset..end];
    }

    fn readU16(cursor: *Cursor) ManifestError!u16 {
        const bytes = try cursor.take(2);
        return @as(u16, bytes[0]) | (@as(u16, bytes[1]) << 8);
    }

    fn readU32(cursor: *Cursor) ManifestError!u32 {
        const bytes = try cursor.take(4);
        var value: u32 = 0;
        inline for (0..4) |index| value |= @as(u32, bytes[index]) << @intCast(index * 8);
        return value;
    }

    fn readU64(cursor: *Cursor) ManifestError!u64 {
        const bytes = try cursor.take(8);
        var value: u64 = 0;
        inline for (0..8) |index| value |= @as(u64, bytes[index]) << @intCast(index * 8);
        return value;
    }
};

const SnapshotFixture = struct {
    documents: [3]hybrid.Document,
    document_bytes: [512]u8,
    lexical_bytes: [2048]u8,
    document_length: usize,
    lexical_length: usize,

    fn init() !SnapshotFixture {
        var fixture = SnapshotFixture{
            .documents = .{
                .{ .id = "both", .text = "hybrid retrieval combines ranks", .vector = &.{ 0.8, 0.2 } },
                .{ .id = "lexical", .text = "hybrid hybrid exact", .vector = &.{ 0, 1 } },
                .{ .id = "semantic", .text = "meaning based result", .vector = &.{ 1, 0 } },
            },
            .document_bytes = undefined,
            .lexical_bytes = undefined,
            .document_length = 0,
            .lexical_length = 0,
        };
        fixture.document_length = (try segment.encode(&fixture.documents, &fixture.document_bytes)).len;
        var terms: [24]postings.TermEntry = undefined;
        var posting_storage: [32]postings.Posting = undefined;
        var lengths: [fixture.documents.len]u32 = undefined;
        var fills: [24]usize = undefined;
        const index = try postings.build(&fixture.documents, &terms, &posting_storage, &lengths, &fills);
        fixture.lexical_length = (try lexical_segment.encode(index, &fixture.lexical_bytes)).len;
        return fixture;
    }

    fn documentsEncoded(fixture: *SnapshotFixture) []u8 {
        return fixture.document_bytes[0..fixture.document_length];
    }

    fn lexicalEncoded(fixture: *SnapshotFixture) []u8 {
        return fixture.lexical_bytes[0..fixture.lexical_length];
    }
};

test "manifest round trip validates both immutable sections" {
    var fixture = try SnapshotFixture.init();
    const documents_encoded = fixture.documentsEncoded();
    const lexical_encoded = fixture.lexicalEncoded();
    const source = try create(
        7,
        "ascii-alnum-v1",
        "manual-test-vectors-v1",
        "documents-7.hybseg",
        "lexical-7.hyblex",
        documents_encoded,
        lexical_encoded,
    );
    var encoded_storage: [512]u8 = undefined;
    const encoded = try encode(source, &encoded_storage);
    const decoded = try decode(encoded);
    try std.testing.expectEqual(@as(u64, 7), decoded.generation);
    try std.testing.expectEqualStrings("ascii-alnum-v1", decoded.analyzer_id);
    try std.testing.expectEqualStrings("manual-test-vectors-v1", decoded.embedding_model_id);
    try validateSnapshot(decoded, documents_encoded, lexical_encoded);
}

test "manifest rejects cross-section document count disagreement" {
    var fixture = try SnapshotFixture.init();
    const lexical_encoded = fixture.lexicalEncoded();
    const shorter_documents = [_]hybrid.Document{ fixture.documents[0], fixture.documents[1] };
    var shorter_storage: [512]u8 = undefined;
    const shorter_encoded = try segment.encode(&shorter_documents, &shorter_storage);
    try std.testing.expectError(error.DocumentCountMismatch, create(
        1,
        "ascii-alnum-v1",
        "manual-test-vectors-v1",
        "documents-1.hybseg",
        "lexical-1.hyblex",
        shorter_encoded,
        lexical_encoded,
    ));
}

test "manifest checksum detects metadata and payload corruption" {
    var fixture = try SnapshotFixture.init();
    const documents_encoded = fixture.documentsEncoded();
    const lexical_encoded = fixture.lexicalEncoded();
    const source = try create(1, "ascii-v1", "none", "documents-1.hybseg", "lexical-1.hyblex", documents_encoded, lexical_encoded);
    var metadata_storage: [512]u8 = undefined;
    const metadata = try encode(source, &metadata_storage);
    metadata[12] ^= 0xff;
    try std.testing.expectError(error.ChecksumMismatch, decode(metadata));

    var payload_storage: [512]u8 = undefined;
    const payload = try encode(source, &payload_storage);
    payload[payload.len - 1] ^= 0xff;
    try std.testing.expectError(error.ChecksumMismatch, decode(payload));
}

test "snapshot validation detects wrong or corrupted section" {
    var fixture = try SnapshotFixture.init();
    const documents_encoded = fixture.documentsEncoded();
    const lexical_encoded = fixture.lexicalEncoded();
    const source = try create(1, "ascii-v1", "none", "documents-1.hybseg", "lexical-1.hyblex", documents_encoded, lexical_encoded);
    documents_encoded[documents_encoded.len - 1] ^= 0xff;
    try std.testing.expectError(error.InvalidDocumentSection, validateSnapshot(source, documents_encoded, lexical_encoded));
}

test "manifest rejects unsafe filenames and invalid identifiers" {
    var fixture = try SnapshotFixture.init();
    const documents_encoded = fixture.documentsEncoded();
    const lexical_encoded = fixture.lexicalEncoded();
    try std.testing.expectError(error.UnsafeFilename, create(1, "ascii-v1", "none", "../documents", "lexical", documents_encoded, lexical_encoded));
    try std.testing.expectError(error.SameFilename, create(1, "ascii-v1", "none", "same", "same", documents_encoded, lexical_encoded));
    try std.testing.expectError(error.InvalidIdentifier, create(1, "", "none", "documents", "lexical", documents_encoded, lexical_encoded));
}

fn v2Meta(allocator: std.mem.Allocator) ![]u8 {
    return writeMeta(allocator, &.{
        .{ .id = "line-window-v1", .max_chars = 1600, .overlap_lines = 3 },
        .{ .id = "md-section-v1", .max_chars = 1600, .overlap_lines = 3 },
    }, &.{.{ .root_id = "r-legacy", .label = "folder", .kind = "local", .retain_source = true }}, 1);
}

test "S3-T3: meta keeps root labels and origin, pending and unchunked files" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const meta = try writeMetaPending(
        arena,
        &.{.{ .id = "line-window-v1", .max_chars = 1600, .overlap_lines = 3 }},
        &.{
            .{ .root_id = "r-6f1a", .label = "School", .kind = "icloud", .required_labels = &.{"cloud-ok"}, .retain_source = true, .origin = "host" },
            .{ .root_id = "r-legacy", .label = "folder", .kind = "local", .retain_source = false },
        },
        &.{.{ .root_id = "r-6f1a", .path = "week-08.md", .size = 3900, .required_labels = &.{"family"} }},
        &.{.{ .root_id = "r-legacy", .path = "empty.txt", .size = 0 }},
        &.{.{ .root_id = "r-6f1a", .path = "huge.md", .size = 99, .reason = "too_large" }},
        0,
        false,
    );
    try std.testing.expect(std.mem.indexOf(u8, meta, "\"required_labels\":[\"cloud-ok\"],\"retain_source\":true,\"origin\":\"host\"") != null);
    const parsed = try parseMeta(arena, meta);
    try std.testing.expectEqual(@as(usize, 2), parsed.roots.len);
    try std.testing.expectEqualStrings("cloud-ok", parsed.roots[0].required_labels[0]);
    try std.testing.expectEqualStrings("host", parsed.roots[0].origin);
    try std.testing.expectEqualStrings("folder", parsed.roots[1].origin);
    try std.testing.expectEqualStrings("week-08.md", parsed.pending[0].path);
    try std.testing.expectEqual(@as(?u64, 3900), parsed.pending[0].size);
    try std.testing.expectEqualStrings("family", parsed.pending[0].required_labels[0]);
    try std.testing.expectEqualStrings("empty.txt", parsed.unchunked[0].path);
    try std.testing.expectEqualStrings("too_large", parsed.skipped[0].reason.?);
    // An S3-T1 meta (no origin, no labels, no lists) still parses.
    const old = try parseMeta(arena, "{\"manifest_meta\":2,\"chunkers\":[],\"roots\":[{\"root_id\":\"r-legacy\",\"label\":\"folder\",\"kind\":\"local\",\"required_labels\":[],\"retain_source\":true}],\"source_section_version\":0}");
    try std.testing.expectEqualStrings("folder", old.roots[0].origin);
    try std.testing.expectEqual(@as(usize, 0), old.pending.len);
    try std.testing.expectError(error.InvalidMeta, parseMeta(arena, "{\"manifest_meta\":2,\"chunkers\":[],\"roots\":[{\"root_id\":\"a\",\"label\":\"A\",\"kind\":\"host\"},{\"root_id\":\"a\",\"label\":\"A\",\"kind\":\"host\"}]}"));
    try std.testing.expectError(error.InvalidMeta, parseMeta(arena, "{\"manifest_meta\":2,\"chunkers\":[],\"roots\":[],\"pending\":[{\"root_id\":\"a\",\"path\":\"\"}]}"));
}

test "S6-T23: a walk's meta records the readable rule after the chunkers; a reader ignores what it does not know" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const chunkers = [_]ChunkerEntry{.{ .id = "line-window-v1", .max_chars = 1600, .overlap_lines = 3 }};
    const roots = [_]RootEntry{.{ .root_id = "r-legacy", .label = "folder", .kind = "local", .retain_source = true }};
    const walked = try writeMetaPending(arena, &chunkers, &roots, &.{}, &.{}, &.{}, 2, true);
    try std.testing.expect(std.mem.indexOf(u8, walked, "\"overlap_lines\":3}}],\"readable\":{\"id\":\"text-sniff-v1\",\"head_bytes\":8192,\"control_share_max\":0.01},\"roots\":[") != null);
    try std.testing.expectEqualStrings("text-sniff-v1", (try parseMeta(arena, walked)).readable.?);
    // A host batch's meta has no key, and reads as no rule.
    const host = try writeMetaPending(arena, &chunkers, &roots, &.{}, &.{}, &.{}, 2, false);
    try std.testing.expect(std.mem.indexOf(u8, host, "readable") == null);
    try std.testing.expectEqual(@as(?[]const u8, null), (try parseMeta(arena, host)).readable);
    // A key this reader does not know, and a `readable` of a shape it does
    // not know, are ignored: what an engine before 2.9.0 does with the key.
    const later = try parseMeta(arena, "{\"manifest_meta\":2,\"chunkers\":[],\"readable\":[\"text-sniff-v9\"],\"a_later_key\":{\"x\":1},\"roots\":[],\"source_section_version\":0}");
    try std.testing.expectEqual(@as(?[]const u8, null), later.readable);
}

test "manifest v2 round trip binds the source section and the meta" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var fixture = try SnapshotFixture.init();
    const documents_encoded = fixture.documentsEncoded();
    const lexical_encoded = fixture.lexicalEncoded();
    const source_encoded = try source_section.encode(arena, &.{.{ .path = "a.md", .bytes = "# A\r\nbody\r\n" }});
    const meta = try v2Meta(arena);
    const value = try createV2(9, "analyzer-v2", "none", "documents-9.hybseg", "lexical-9.hyblex", "source-9.hybsrc", meta, documents_encoded, lexical_encoded, source_encoded);
    var storage: [1024]u8 = undefined;
    const encoded = try encode(value, &storage);
    try std.testing.expectEqualStrings(magic_v2, encoded[0..8]);
    try std.testing.expectEqual(header_length_v2 + 6 * 4 + "analyzer-v2".len + "none".len + "documents-9.hybseg".len + "lexical-9.hyblex".len + "source-9.hybsrc".len + meta.len, encoded.len);
    const decoded = try decode(encoded);
    try std.testing.expectEqual(@as(u16, 2), decoded.format_version);
    try std.testing.expect(decoded.hasSource());
    try std.testing.expect(!decoded.has_positions);
    try std.testing.expectEqualStrings("source-9.hybsrc", decoded.source_file);
    try std.testing.expectEqual(source_encoded.len, decoded.source_bytes);
    try std.testing.expectEqualStrings(meta, decoded.meta);
    try validateSnapshot(decoded, documents_encoded, lexical_encoded);
    try validateSource(decoded, source_encoded);
    try std.testing.expectError(error.SourceSectionMissing, validateSource(decoded, null));
    try std.testing.expectError(error.SourceSectionSizeMismatch, validateSource(decoded, source_encoded[0 .. source_encoded.len - 1]));

    const parsed = try parseMeta(arena, decoded.meta);
    try std.testing.expectEqual(@as(usize, 2), parsed.chunkers.len);
    try std.testing.expectEqualStrings("md-section-v1", parsed.chunkerId(1).?);
    try std.testing.expect(parsed.chunkerId(2) == null);
    try std.testing.expectEqual(@as(usize, 1600), parsed.chunkers[1].max_chars);
    try std.testing.expectEqualStrings("r-legacy", parsed.roots[0].root_id);
    try std.testing.expect(parsed.roots[0].retain_source);
    try std.testing.expectEqual(@as(u32, 1), parsed.source_section_version);
}

test "manifest v2 without a source section and v1 still decode" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var fixture = try SnapshotFixture.init();
    const meta = try writeMeta(arena, &.{.{ .id = "line-window-v1", .max_chars = 1600, .overlap_lines = 3 }}, &.{}, 0);
    const value = try createV2(2, "analyzer-v2", "none", "documents-2.hybseg", "lexical-2.hyblex", "", meta, fixture.documentsEncoded(), fixture.lexicalEncoded(), null);
    var storage: [1024]u8 = undefined;
    const decoded = try decode(try encode(value, &storage));
    try std.testing.expect(!decoded.hasSource());
    try validateSource(decoded, null);
    try std.testing.expectError(error.SourceSectionUnexpected, validateSource(decoded, "x"));

    const legacy = try create(3, "analyzer-v2", "none", "documents-3.hybseg", "lexical-3.hyblex", fixture.documentsEncoded(), fixture.lexicalEncoded());
    var legacy_storage: [512]u8 = undefined;
    const legacy_encoded = try encode(legacy, &legacy_storage);
    try std.testing.expectEqualStrings(magic, legacy_encoded[0..8]);
    try std.testing.expectEqual(@as(usize, header_length + 4 * 4 + 11 + 4 + 18 + 16), legacy_encoded.len);
    const legacy_decoded = try decode(legacy_encoded);
    try std.testing.expectEqual(@as(u16, 1), legacy_decoded.format_version);
    try std.testing.expect(!legacy_decoded.hasSource());
    try std.testing.expect(!legacy_decoded.has_positions);
    try std.testing.expectEqual(@as(usize, 0), legacy_decoded.meta.len);
}

test "manifest v2 checksum detects corruption of the new fields" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var fixture = try SnapshotFixture.init();
    const source_encoded = try source_section.encode(arena, &.{.{ .path = "a.md", .bytes = "x\n" }});
    const value = try createV2(4, "analyzer-v2", "none", "documents-4.hybseg", "lexical-4.hyblex", "source-4.hybsrc", try v2Meta(arena), fixture.documentsEncoded(), fixture.lexicalEncoded(), source_encoded);
    var storage: [1024]u8 = undefined;
    const encoded = try encode(value, &storage);
    // flags, source count, source length, source checksum, the source
    // filename and the last byte of meta.
    const meta_end = encoded.len - 1;
    const name_at = std.mem.indexOf(u8, encoded, "source-4.hybsrc").?;
    for ([_]usize{ 10, 32, 76, 84, name_at, meta_end }) |at| {
        const copy = try arena.dupe(u8, encoded);
        copy[at] ^= 0x01;
        try std.testing.expectError(error.ChecksumMismatch, decode(copy));
    }
    try std.testing.expectError(error.Truncated, decode(encoded[0 .. encoded.len - 1]));
}

test "manifest v2 rejects bad meta, unsafe source names and stray flags" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var fixture = try SnapshotFixture.init();
    const source_encoded = try source_section.encode(arena, &.{.{ .path = "a.md", .bytes = "x\n" }});
    const meta = try v2Meta(arena);
    try std.testing.expectError(error.InvalidMeta, createV2(1, "a", "none", "d", "l", "", "not json", fixture.documentsEncoded(), fixture.lexicalEncoded(), null));
    try std.testing.expectError(error.UnsafeFilename, createV2(1, "a", "none", "d", "l", "../s", meta, fixture.documentsEncoded(), fixture.lexicalEncoded(), source_encoded));
    try std.testing.expectError(error.SameFilename, createV2(1, "a", "none", "d", "l", "d", meta, fixture.documentsEncoded(), fixture.lexicalEncoded(), source_encoded));
    try std.testing.expectError(error.SourceSectionMissing, createV2(1, "a", "none", "d", "l", "s", meta, fixture.documentsEncoded(), fixture.lexicalEncoded(), null));
    try std.testing.expectError(error.InvalidMeta, parseMeta(arena, "{\"manifest_meta\":1,\"chunkers\":[],\"roots\":[]}"));
    try std.testing.expectError(error.InvalidMeta, parseMeta(arena, "{\"manifest_meta\":2,\"chunkers\":[{\"id\":\"x\",\"params\":{\"max_chars\":0,\"overlap_lines\":3}}],\"roots\":[]}"));

    const value = try createV2(1, "a", "none", "d", "l", "", meta, fixture.documentsEncoded(), fixture.lexicalEncoded(), null);
    var storage: [1024]u8 = undefined;
    const encoded = try encode(value, &storage);
    // A stray flag bit with a recomputed checksum is refused as unsupported
    // (bit 3 is the v2.2 filename extension; bit 6 is v2.4's `text_once`,
    // bit 7 v2.5's `lexical_v4`; bits 8 and 9 v2.6's `state_v3` and
    // `catalog_v6`; bit 10 is unassigned).
    encoded[11] = 0x04;
    var checksum_offset: usize = header_length_v2 - 8;
    writeU64(encoded, &checksum_offset, manifestChecksum(encoded[0 .. header_length_v2 - 8], encoded[header_length_v2..]));
    try std.testing.expectError(error.UnsupportedFlags, decode(encoded));
}

// ------------------------------------------------- v2.2: flag 8 (S4-T2) ---

const filename_test_meta = "{\"manifest_meta\":2,\"chunkers\":[],\"roots\":[]}";

fn filenameTestManifest(fixture: *SnapshotFixture) !Manifest {
    var value = try createV2(3, "analyzer-v2", "none", "documents-3.hybseg", "lexical-3.hyblex", "", filename_test_meta, fixture.documentsEncoded(), fixture.lexicalEncoded(), null);
    value.filename = .{
        .file_count = 3,
        .term_count = 5,
        .posting_count = 6,
        .catalog_bytes = 101,
        .catalog_checksum = 0x1111_2222_3333_4444,
        .lexical_bytes = 202,
        .lexical_checksum = 0x5555_6666_7777_8888,
        .catalog_file = "filenames-3.hybseg",
        .lexical_file = "filename-lexical-3.hyblex",
        .policy_id = "filename-field-v1",
    };
    return value;
}

/// Recompute a v2 manifest's checksum after a test edited it.
fn resealV2(encoded: []u8) void {
    const header_len = header_length_v2 + (if (std.mem.readInt(u16, encoded[10..12], .little) & flag_filename_sections != 0) filename_header_bytes else 0);
    var offset: usize = header_len - 8;
    writeU64(encoded, &offset, manifestChecksum(encoded[0 .. header_len - 8], encoded[header_len..]));
}

/// A v2.2 filename manifest written byte by byte, so a test can give it
/// payload strings `encode` would refuse.
fn craftFilenameManifest(allocator: std.mem.Allocator, fixture: *SnapshotFixture, catalog_file: []const u8, lexical_file: []const u8) ![]u8 {
    var base_storage: [1024]u8 = undefined;
    var value = try filenameTestManifest(fixture);
    value.filename = null;
    const base = try encode(value, &base_storage);
    var out = std.ArrayList(u8).empty;
    try out.appendSlice(allocator, base[0..92]);
    var fields: [filename_header_bytes]u8 = undefined;
    var at: usize = 0;
    writeU32(&fields, &at, 3);
    writeU32(&fields, &at, 5);
    inline for (.{ 6, 101, 0x1111, 202, 0x2222 }) |field| writeU64(&fields, &at, field);
    try out.appendSlice(allocator, &fields);
    try out.appendSlice(allocator, base[92..header_length_v2]);
    try out.appendSlice(allocator, base[header_length_v2..]);
    for ([_][]const u8{ catalog_file, lexical_file, "filename-field-v1" }) |field| {
        var length: [4]u8 = undefined;
        std.mem.writeInt(u32, &length, @intCast(field.len), .little);
        try out.appendSlice(allocator, &length);
        try out.appendSlice(allocator, field);
    }
    const bytes = try out.toOwnedSlice(allocator);
    std.mem.writeInt(u16, bytes[10..12], std.mem.readInt(u16, bytes[10..12], .little) | flag_filename_sections, .little);
    const header_len = header_length_v2 + filename_header_bytes;
    std.mem.writeInt(u32, bytes[header_len - 12 ..][0..4], @intCast(bytes.len - header_len), .little);
    resealV2(bytes);
    return bytes;
}

test "S4-T2 manifest v2.2: round trip with and without flag 8, same magic and version" {
    var fixture = try SnapshotFixture.init();
    const with = try filenameTestManifest(&fixture);
    var with_storage: [1024]u8 = undefined;
    const encoded = try encode(with, &with_storage);
    try std.testing.expectEqualStrings(magic_v2, encoded[0..8]);
    try std.testing.expectEqual(version_v2, std.mem.readInt(u16, encoded[8..10], .little));
    try std.testing.expect(std.mem.readInt(u16, encoded[10..12], .little) & flag_filename_sections != 0);
    try std.testing.expectEqual(header_length_v2 + filename_header_bytes + 9 * 4 + "analyzer-v2".len + "none".len + "documents-3.hybseg".len +
        "lexical-3.hyblex".len + filename_test_meta.len + "filenames-3.hybseg".len + "filename-lexical-3.hyblex".len + "filename-field-v1".len, encoded.len);
    const decoded = try decode(encoded);
    try std.testing.expectEqual(version_v2, decoded.format_version);
    const f = decoded.filename.?;
    try std.testing.expectEqual(@as(usize, 3), f.file_count);
    try std.testing.expectEqual(@as(usize, 5), f.term_count);
    try std.testing.expectEqual(@as(usize, 6), f.posting_count);
    try std.testing.expectEqual(@as(usize, 101), f.catalog_bytes);
    try std.testing.expectEqual(@as(u64, 0x1111_2222_3333_4444), f.catalog_checksum);
    try std.testing.expectEqual(@as(usize, 202), f.lexical_bytes);
    try std.testing.expectEqual(@as(u64, 0x5555_6666_7777_8888), f.lexical_checksum);
    try std.testing.expectEqualStrings("filenames-3.hybseg", f.catalog_file);
    try std.testing.expectEqualStrings("filename-lexical-3.hyblex", f.lexical_file);
    try std.testing.expectEqualStrings("filename-field-v1", f.policy_id);
    try std.testing.expectEqualStrings(filename_test_meta, decoded.meta);
    try validateSnapshot(decoded, fixture.documentsEncoded(), fixture.lexicalEncoded());

    var without = with;
    without.filename = null;
    var without_storage: [1024]u8 = undefined;
    const plain = try encode(without, &without_storage);
    try std.testing.expectEqual(@as(u16, 0), std.mem.readInt(u16, plain[10..12], .little) & flag_filename_sections);
    try std.testing.expectEqual(encoded.len - filename_header_bytes - 3 * 4 - "filenames-3.hybseg".len - "filename-lexical-3.hyblex".len - "filename-field-v1".len, plain.len);
    try std.testing.expect((try decode(plain)).filename == null);
    // A "HYBMAN03" manifest (PR #21's unreleased draft) is not a format.
    var draft = try std.testing.allocator.dupe(u8, encoded);
    defer std.testing.allocator.free(draft);
    @memcpy(draft[0..8], "HYBMAN03");
    try std.testing.expectError(error.BadMagic, decode(draft));
}

test "S4-T2 manifest v2.2: the checksum covers every filename header field and payload string" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var fixture = try SnapshotFixture.init();
    var storage: [1024]u8 = undefined;
    const encoded = try encode(try filenameTestManifest(&fixture), &storage);
    // file count 92, term count 96, posting count 100, catalog length 108,
    // catalog checksum 116, lexical length 124, lexical checksum 132, then
    // the three payload strings.
    var offsets = std.ArrayList(usize).empty;
    try offsets.appendSlice(arena, &.{ 92, 96, 100, 108, 116, 124, 132 });
    for ([_][]const u8{ "filenames-3.hybseg", "filename-lexical-3.hyblex", "filename-field-v1" }) |name| try offsets.append(arena, std.mem.lastIndexOf(u8, encoded, name).?);
    for (offsets.items) |at| {
        const copy = try arena.dupe(u8, encoded);
        copy[at] ^= 0x01;
        try std.testing.expectError(error.ChecksumMismatch, decode(copy));
    }
    try std.testing.expectError(error.Truncated, decode(encoded[0 .. encoded.len - 1]));
}

test "S4-T2 manifest v2.2: stray flag bits, duplicate names and missing filename names are refused" {
    // Bits 0 to 9 are known (bit 4: the recovery-state section, below; bit
    // 5: `HYBLEX03`, v2.3; bit 6: record v5 and `HYBSRC02`, v2.4; bit 7:
    // `HYBLEX04`, v2.5; bits 8 and 9: `HYBSTA03` and catalog v6, v2.6).
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var fixture = try SnapshotFixture.init();
    var storage: [1024]u8 = undefined;
    const encoded = try encode(try filenameTestManifest(&fixture), &storage);
    var bit: u4 = 10;
    while (true) : (bit += 1) {
        const copy = try arena.dupe(u8, encoded);
        std.mem.writeInt(u16, copy[10..12], std.mem.readInt(u16, copy[10..12], .little) | (@as(u16, 1) << bit), .little);
        resealV2(copy);
        try std.testing.expectError(error.UnsupportedFlags, decode(copy));
        if (bit == 15) break;
    }
    // Duplicate names, written past `encode`'s own check.
    try std.testing.expectError(error.SameFilename, decode(try craftFilenameManifest(arena, &fixture, "documents-3.hybseg", "filename-lexical-3.hyblex")));
    try std.testing.expectError(error.SameFilename, decode(try craftFilenameManifest(arena, &fixture, "filenames-3.hybseg", "lexical-3.hyblex")));
    try std.testing.expectError(error.SameFilename, decode(try craftFilenameManifest(arena, &fixture, "filenames-3.hybseg", "filenames-3.hybseg")));
    try std.testing.expect((try decode(try craftFilenameManifest(arena, &fixture, "filenames-3.hybseg", "filename-lexical-3.hyblex"))).filename != null);
    // Flag 8 without both names.
    try std.testing.expectError(error.UnsafeFilename, decode(try craftFilenameManifest(arena, &fixture, "", "filename-lexical-3.hyblex")));
    try std.testing.expectError(error.UnsafeFilename, decode(try craftFilenameManifest(arena, &fixture, "filenames-3.hybseg", "")));
    var bad = try filenameTestManifest(&fixture);
    bad.filename.?.catalog_file = "lexical-3.hyblex";
    try std.testing.expectError(error.SameFilename, encode(bad, &storage));
}

test "S4-T2 manifest v2.2: what older readers do with a generation this one writes" {
    // The flag check each older reader runs first (`decodeV2`): the 292cb568
    // library (v2.0) knows bits 0 and 1, the 0.2.1 library (v2.1, f45c06d)
    // bits 0 to 2. Every folder generation this library writes binds its
    // recovery-state section (bit 4, R3), so both refuse every one of them
    // with `UnsupportedFlags`, with or without filename sections (bit 3):
    // the rollback is a fresh index directory, never a downgrade in place.
    // (Measured with both libraries' `searchd` in the S4-T2 Report.)
    const v2_0_known: u16 = flag_has_source | flag_has_positions;
    const v2_1_known: u16 = v2_0_known | flag_xxh3_sections;
    var fixture = try SnapshotFixture.init();
    const state_bytes = try state_section.encode(std.testing.allocator, "{\"state_version\":2}");
    defer std.testing.allocator.free(state_bytes);
    var with = try withState(try filenameTestManifest(&fixture), "state-3.hybstate", state_bytes);
    var storage: [1024]u8 = undefined;
    const flags_with = std.mem.readInt(u16, (try encode(with, &storage))[10..12], .little);
    try std.testing.expect(flags_with & ~v2_1_known != 0);
    try std.testing.expect(flags_with & ~v2_0_known != 0);
    with.filename = null;
    const flags_without = std.mem.readInt(u16, (try encode(with, &storage))[10..12], .little);
    try std.testing.expectEqual(flag_state_section, flags_without & ~v2_1_known);
    try std.testing.expect(flags_without & ~v2_0_known != 0);
}

test "S4-T2 manifest v2.2: the recovery-state binding (flag 16) round trips, is checksummed and validated" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var fixture = try SnapshotFixture.init();
    const state_bytes = try state_section.encode(arena, "{\"state_version\":2,\"generation\":3}");
    var plain = try filenameTestManifest(&fixture);
    plain.filename = null;
    var plain_storage: [1024]u8 = undefined;
    const plain_encoded = try encode(plain, &plain_storage);
    for ([_]bool{ false, true }) |with_filename| {
        var base = try filenameTestManifest(&fixture);
        if (!with_filename) base.filename = null;
        const bound = try withState(base, "state-3.hybstate", state_bytes);
        var storage: [1024]u8 = undefined;
        const encoded = try encode(bound, &storage);
        var base_storage: [1024]u8 = undefined;
        // 16 header bytes and one payload string over the same manifest.
        try std.testing.expectEqual((try encode(base, &base_storage)).len + state_header_bytes + 4 + "state-3.hybstate".len, encoded.len);
        try std.testing.expect(std.mem.readInt(u16, encoded[10..12], .little) & flag_state_section != 0);
        const decoded = try decode(encoded);
        try std.testing.expectEqualStrings("state-3.hybstate", decoded.state.?.file);
        try std.testing.expectEqual(state_bytes.len, decoded.state.?.bytes);
        try std.testing.expectEqual((try state_section.inspect(state_bytes)).checksum, decoded.state.?.checksum);
        try std.testing.expectEqual(with_filename, decoded.filename != null);
        if (with_filename) try std.testing.expectEqualStrings("filename-field-v1", decoded.filename.?.policy_id);
        try validateState(decoded, state_bytes);
        // The state fields sit after the filename fields, if any.
        const state_at = header_length_v2 - 12 + (if (with_filename) filename_header_bytes else 0);
        for ([_]usize{ state_at, state_at + 8, std.mem.lastIndexOf(u8, encoded, "state-3.hybstate").? }) |at| {
            const copy = try arena.dupe(u8, encoded);
            copy[at] ^= 0x01;
            try std.testing.expectError(error.ChecksumMismatch, decode(copy));
        }
        // The section bytes against the binding.
        try std.testing.expectError(error.StateSectionMissing, validateState(decoded, null));
        try std.testing.expectError(error.StateSectionSizeMismatch, validateState(decoded, state_bytes[0 .. state_bytes.len - 1]));
        const flipped = try arena.dupe(u8, state_bytes);
        flipped[flipped.len - 1] ^= 0x01;
        try std.testing.expectError(error.StateSectionChecksumMismatch, validateState(decoded, flipped));
        const bad_magic = try arena.dupe(u8, state_bytes);
        bad_magic[0] = 'X';
        try std.testing.expectError(error.InvalidStateSection, validateState(decoded, bad_magic));
    }
    try std.testing.expectError(error.StateSectionUnexpected, validateState(try decode(plain_encoded), state_bytes));
    try validateState(try decode(plain_encoded), null);
    // The state file name is distinct from every other section's.
    try std.testing.expectError(error.SameFilename, withState(plain, "documents-3.hybseg", state_bytes));
    try std.testing.expectError(error.SameFilename, withState(try filenameTestManifest(&fixture), "filenames-3.hybseg", state_bytes));
    try std.testing.expectError(error.UnsafeFilename, withState(plain, "../state-3.hybstate", state_bytes));
    // A v1 manifest cannot bind one.
    var v1 = plain;
    v1.format_version = version;
    v1.meta = "";
    v1.has_positions = false;
    v1.xxh3_sections = false;
    v1.state = .{ .file = "state-3.hybstate", .bytes = state_bytes.len, .checksum = 1 };
    try std.testing.expect(std.meta.isError(encode(v1, &plain_storage)));
}
