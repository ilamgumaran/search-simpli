const engine_module = @import("engine.zig");
const hybrid = @import("hybrid.zig");
const indexer = @import("indexer.zig");
const filename_field = @import("filename_field.zig");
const lexical_build = @import("lexical_build.zig");
const lexical_segment = @import("lexical_segment.zig");
const lifecycle = @import("lifecycle.zig");
const manifest = @import("manifest.zig");
const postings = @import("postings.zig");
const publication = @import("publication.zig");
const scoring = @import("scoring.zig");
const segment = @import("segment.zig");
const std = @import("std");

pub const format_version: u16 = 1;
/// The analyzer every interchange file named before contract 1.1.0, and
/// still the Python export's default: ASCII letters/digits, case-folded at
/// lookup (`analysis.zig`, `postings.build`).
pub const analyzer_id = "ascii-alnum-v1";
/// Accepted since contract 1.1.0 (S2-T1): the Unicode analyzer
/// `searchd index` uses by default. An import with this id is tokenized and
/// built exactly as `indexer.indexFolder` builds an `analyzer-v2` folder
/// (`indexer.tokenize(.v2, ...)` then `lexical_build.build`), and the
/// manifest records `analyzer-v2`, so the query path dispatches to the
/// Unicode tokenizer (`Engine.queryTokenized`).
pub const analyzer_v2_id = "analyzer-v2";

/// The two `analyzer_id` values `contracts/snapshot-interchange.schema.json`
/// accepts. Anything else is `error.UnsupportedAnalyzer`, as before.
const ImportAnalyzer = enum {
    ascii_alnum_v1,
    analyzer_v2,

    fn parse(text: []const u8) error{UnsupportedAnalyzer}!ImportAnalyzer {
        if (std.mem.eql(u8, text, analyzer_id)) return .ascii_alnum_v1;
        if (std.mem.eql(u8, text, analyzer_v2_id)) return .analyzer_v2;
        return error.UnsupportedAnalyzer;
    }
};

/// S6-T25 (S4): the largest generation number an import publishes,
/// `std.math.maxInt(i64)`: `ss_import_json` returns the number as an
/// `int64_t`. A payload's number above it is refused with
/// `error.GenerationTooLarge`, before anything is written.
const max_generation: u64 = std.math.maxInt(i64);

/// A payload's `generation` as `std.json` reads a `u64` (the same token
/// rules: a number, an integral float or a string of one), except that a
/// whole number above `max_generation` is recorded as `too_large` instead of
/// being read, or failing with `Overflow` when it is beyond `u64`.
const PayloadGeneration = struct {
    value: u64 = 0,
    too_large: bool = false,

    pub fn jsonParse(allocator: std.mem.Allocator, source: anytype, options: std.json.ParseOptions) std.json.ParseError(@TypeOf(source.*))!PayloadGeneration {
        const token = try source.nextAllocMax(allocator, .alloc_if_needed, options.max_value_len.?);
        defer switch (token) {
            .allocated_number, .allocated_string => |slice| allocator.free(slice),
            else => {},
        };
        const slice = switch (token) {
            inline .number, .allocated_number, .string, .allocated_string => |slice| slice,
            else => return error.UnexpectedToken,
        };
        const value = std.json.innerParseFromValue(u64, allocator, .{ .number_string = slice }, options) catch |err| switch (err) {
            // Beyond u64: too large when positive; a negative number fails as before.
            error.Overflow => if (slice.len > 0 and slice[0] != '-') return .{ .too_large = true } else return err,
            else => |e| return e,
        };
        if (value > max_generation) return .{ .too_large = true };
        return .{ .value = value };
    }
};

const ImportDocument = struct {
    id: []const u8,
    path: []const u8,
    start_line: u32,
    end_line: u32,
    text: []const u8,
    vector: []const f32,
    required_labels: []const []const u8 = &.{},
};

const ImportPayload = struct {
    format_version: u16,
    filename_policy_id: ?[]const u8 = null,
    generation: PayloadGeneration,
    analyzer_id: []const u8,
    embedding_model_id: []const u8,
    documents: []const ImportDocument,
    /// S2-T5, optional and opt-in: after a successful publish keep only the
    /// newest N generations (N >= 1). `ss_import_json` has no options
    /// argument, so this is where its caller sets it.
    keep_generations: ?u64 = null,
};

pub const Report = struct {
    generation: u64,
    documents: usize,
    terms: usize,
    postings: usize,
    vector_dimensions: usize,
    pruned_files: usize = 0,
    prune_failures: usize = 0,
};

pub fn importJson(
    dir: std.Io.Dir,
    io: std.Io,
    allocator: std.mem.Allocator,
    json_bytes: []const u8,
) !Report {
    return importJsonKeeping(dir, io, allocator, json_bytes, null);
}

/// `importJson` with an explicit `keep_generations` that overrides the
/// payload's own optional field (the CLI's `--keep-generations`).
pub fn importJsonKeeping(
    dir: std.Io.Dir,
    io: std.Io,
    allocator: std.mem.Allocator,
    json_bytes: []const u8,
    keep_override: ?usize,
) !Report {
    var parsed = try std.json.parseFromSlice(ImportPayload, allocator, json_bytes, .{});
    defer parsed.deinit();
    const payload = parsed.value;
    if (payload.format_version != format_version and payload.format_version != 2) return error.UnsupportedInterchangeVersion;
    const filename_enabled = payload.format_version == 2;
    if (filename_enabled) {
        if (payload.filename_policy_id == null or !std.mem.eql(u8, payload.filename_policy_id.?, filename_field.policy_id)) return error.UnsupportedFilenamePolicy;
    } else if (payload.filename_policy_id != null) return error.UnsupportedInterchangeVersion;
    const analyzer = try ImportAnalyzer.parse(payload.analyzer_id);
    if (payload.generation.too_large) return error.GenerationTooLarge;
    const generation = payload.generation.value;
    if (generation == 0) return error.GenerationZero;
    const keep: ?usize = if (keep_override) |k| k else if (payload.keep_generations) |k|
        (std.math.cast(usize, k) orelse return error.InvalidKeepGenerations)
    else
        null;
    if (keep != null and keep.? == 0) return error.InvalidKeepGenerations;
    if (payload.embedding_model_id.len == 0) return error.InvalidEmbeddingModel;

    const documents = try allocator.alloc(hybrid.Document, payload.documents.len);
    defer allocator.free(documents);
    const label_buffers = try allocator.alloc([]u8, payload.documents.len);
    defer allocator.free(label_buffers);
    var allocated_label_buffers: usize = 0;
    defer for (label_buffers[0..allocated_label_buffers]) |buffer| allocator.free(buffer);
    var vector_dimensions: usize = 0;
    for (payload.documents, documents, 0..) |source, *document, document_index| {
        if (source.id.len == 0 or source.path.len == 0) return error.InvalidDocument;
        if (source.vector.len != 0) {
            // S2-T13: a stored vector must have a finite L2 norm; nothing is
            // published otherwise (this runs before any file is written).
            if (!scoring.isValidVector(source.vector)) return error.VectorNormNotFinite;
            if (vector_dimensions == 0) vector_dimensions = source.vector.len;
            if (source.vector.len != vector_dimensions) return error.VectorDimensionsInconsistent;
        }
        const required_labels = try packRequiredLabels(allocator, source.required_labels);
        label_buffers[document_index] = required_labels;
        allocated_label_buffers += 1;
        document.* = .{
            .id = source.id,
            .path = source.path,
            .start_line = source.start_line,
            .end_line = source.end_line,
            .text = source.text,
            .vector = source.vector,
            .required_labels = required_labels,
        };
    }
    if ((vector_dimensions == 0) != std.mem.eql(u8, payload.embedding_model_id, "none")) {
        return error.EmbeddingMetadataMismatch;
    }

    const document_encoded_length = try segment.encodedLength(documents);
    const document_encoded_storage = try allocator.alloc(u8, document_encoded_length);
    defer allocator.free(document_encoded_storage);
    const documents_encoded = try segment.encode(documents, document_encoded_storage);

    // Both analyzers build through the hash-map path in `lexical_build.zig`;
    // the index lives in this arena until it has been encoded.
    var lexical_arena = std.heap.ArenaAllocator.init(allocator);
    defer lexical_arena.deinit();
    const lexical_index = switch (analyzer) {
        .ascii_alnum_v1 => try lexical_build.buildAscii(lexical_arena.allocator(), documents),
        .analyzer_v2 => try buildAnalyzerV2(lexical_arena.allocator(), documents),
    };

    const lexical_encoded = try lexical_segment.encodeAlloc(allocator, lexical_index);
    defer allocator.free(lexical_encoded);

    const documents_file = try std.fmt.allocPrint(allocator, "documents-{d}.hybseg", .{generation});
    defer allocator.free(documents_file);
    const lexical_file = try std.fmt.allocPrint(allocator, "lexical-{d}.hyblex", .{generation});
    defer allocator.free(lexical_file);
    var metadata = try manifest.create(
        generation,
        payload.analyzer_id,
        payload.embedding_model_id,
        documents_file,
        lexical_file,
        documents_encoded,
        lexical_encoded,
    );
    const filename_data = if (filename_enabled) try filename_field.buildV1(lexical_arena.allocator(), documents, payload.analyzer_id) else filename_field.Built{ .catalog = &.{}, .lexical = &.{} };
    const catalog_file = try std.fmt.allocPrint(allocator, "filenames-{d}.hybseg", .{generation});
    defer allocator.free(catalog_file);
    const filename_lexical_file = try std.fmt.allocPrint(allocator, "filename-lexical-{d}.hyblex", .{generation});
    defer allocator.free(filename_lexical_file);
    // S4-T2 R4: writers check the filename sections fully before publishing.
    if (filename_enabled) try filename_field.validate(lexical_arena.allocator(), documents, filename_data.catalog, filename_data.lexical, payload.analyzer_id);
    if (filename_enabled) metadata = try manifest.withFilename(metadata, catalog_file, filename_lexical_file, filename_data.catalog, filename_data.lexical);
    const manifest_encoded_length = try manifest.encodedLength(metadata);
    const manifest_encoded_storage = try allocator.alloc(u8, manifest_encoded_length);
    defer allocator.free(manifest_encoded_storage);
    const manifest_encoded = try manifest.encode(metadata, manifest_encoded_storage);
    const prune = if (filename_enabled)
        try lifecycle.publishSerializedWithFilenameKeeping(allocator, dir, io, manifest_encoded, documents_encoded, lexical_encoded, filename_data.catalog, filename_data.lexical, keep)
    else try lifecycle.publishSerializedKeeping(allocator, dir, io, manifest_encoded, documents_encoded, lexical_encoded, keep);

    return .{
        .generation = generation,
        .documents = documents.len,
        .terms = lexical_index.terms.len,
        .postings = lexical_index.postings.len,
        .vector_dimensions = vector_dimensions,
        .pruned_files = prune.deleted,
        .prune_failures = prune.failed,
    };
}

/// The `analyzer-v2` lexical build, step for step what `indexer.indexFolder`
/// does for a folder (`indexer.zig`, "token_lists" through
/// `lexical_build.buildPositional`): the same tokenizer over each document's
/// text, in document order, into the same build. Same chunks in, same sorted
/// dictionary, postings, document lengths and average length out. S3-T2:
/// the positions are dropped, because a v1 manifest (what `import-json`
/// writes) cannot bind a `HYBLEX02` section; the result is a `HYBLEX01`
/// section whose sections 1-3 equal the folder door's byte for byte, and
/// `find` answers `phrase` on it with `CAPACITY` "positions absent".
fn buildAnalyzerV2(arena: std.mem.Allocator, documents: []const hybrid.Document) !postings.Index {
    const token_lists = try arena.alloc([]const @import("analysis.zig").PositionedToken, documents.len);
    for (documents, token_lists) |document, *tokens| {
        tokens.* = try indexer.tokenizePositioned(arena, .v2, document.text);
    }
    var index = try lexical_build.buildPositional(arena, documents, token_lists);
    index.positions = null;
    return index;
}

fn packRequiredLabels(allocator: std.mem.Allocator, source: []const []const u8) ![]u8 {
    if (source.len > 64) return error.TooManyRequiredLabels;
    const labels = try allocator.dupe([]const u8, source);
    defer allocator.free(labels);
    var index: usize = 1;
    while (index < labels.len) : (index += 1) {
        const value = labels[index];
        var insertion = index;
        while (insertion > 0 and std.mem.order(u8, value, labels[insertion - 1]) == .lt) : (insertion -= 1) {
            labels[insertion] = labels[insertion - 1];
        }
        labels[insertion] = value;
    }
    var total: usize = if (labels.len == 0) 0 else labels.len - 1;
    for (labels, 0..) |label, label_index| {
        if (label.len == 0 or label.len > 256 or std.mem.indexOfAny(u8, label, "\x00\r\n") != null) {
            return error.InvalidRequiredLabel;
        }
        if (label_index > 0 and std.mem.eql(u8, labels[label_index - 1], label)) {
            return error.DuplicateRequiredLabel;
        }
        total = std.math.add(usize, total, label.len) catch return error.IndexTooLarge;
    }
    const output = try allocator.alloc(u8, total);
    var offset: usize = 0;
    for (labels, 0..) |label, label_index| {
        if (label_index > 0) {
            output[offset] = '\n';
            offset += 1;
        }
        @memcpy(output[offset .. offset + label.len], label);
        offset += label.len;
    }
    return output;
}

test "interchange imports into a published queryable snapshot" {
    const json =
        \\{"format_version":1,"generation":4,"analyzer_id":"ascii-alnum-v1","embedding_model_id":"semantic-test-v1","documents":[
        \\{"id":"both","path":"guides/hybrid.md","start_line":1,"end_line":3,"text":"hybrid retrieval combines ranks","vector":[1,0],"required_labels":["tenant:acme","group:search"]},
        \\{"id":"lexical","path":"guides/lexical.md","start_line":5,"end_line":6,"text":"hybrid hybrid exact","vector":[0,1],"required_labels":[]}
        \\]}
    ;
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    const report = try importJson(tmp.dir, io, std.testing.allocator, json);
    try std.testing.expectEqual(@as(u64, 4), report.generation);
    try std.testing.expectEqual(@as(usize, 2), report.documents);
    try std.testing.expectEqual(@as(usize, 2), report.vector_dimensions);

    var manifest_read: [512]u8 = undefined;
    var document_read: [1024]u8 = undefined;
    var lexical_read: [2048]u8 = undefined;
    const snapshot = try publication.loadCurrent(tmp.dir, io, &manifest_read, &document_read, &lexical_read);
    var documents: [2]hybrid.Document = undefined;
    var vectors: [4]f32 = undefined;
    var terms: [16]postings.TermEntry = undefined;
    var posting_values: [24]postings.Posting = undefined;
    var lengths: [2]u32 = undefined;
    const engine = try engine_module.Engine.open(snapshot, &documents, &vectors, &terms, &posting_values, &lengths);
    var scores: [2]f32 = undefined;
    var results: [2]hybrid.Result = undefined;
    const anonymous = try engine.query("hybrid", &.{ 1, 0 }, &scores, &results, .{ .candidate_k = 2 });
    try std.testing.expectEqualStrings("guides/lexical.md", engine.evidence(anonymous[0]).path);
    const ranked = try engine.query("hybrid", &.{ 1, 0 }, &scores, &results, .{
        .candidate_k = 2,
        .principal_labels = &.{ "group:search", "tenant:acme" },
    });
    const evidence = engine.evidence(ranked[0]);
    try std.testing.expectEqualStrings("guides/hybrid.md", evidence.path);
    try std.testing.expectEqualStrings("group:search\ntenant:acme", engine.documents[0].required_labels);
}

test "interchange rejects analyzer and vector metadata mismatches" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    try std.testing.expectError(error.UnsupportedAnalyzer, importJson(
        tmp.dir,
        io,
        std.testing.allocator,
        "{\"format_version\":1,\"generation\":1,\"analyzer_id\":\"other\",\"embedding_model_id\":\"none\",\"documents\":[]}",
    ));
    try std.testing.expectError(error.VectorDimensionsInconsistent, importJson(
        tmp.dir,
        io,
        std.testing.allocator,
        "{\"format_version\":1,\"generation\":1,\"analyzer_id\":\"ascii-alnum-v1\",\"embedding_model_id\":\"model\",\"documents\":[{\"id\":\"a\",\"path\":\"a.md\",\"start_line\":1,\"end_line\":1,\"text\":\"a\",\"vector\":[1,0]},{\"id\":\"b\",\"path\":\"b.md\",\"start_line\":1,\"end_line\":1,\"text\":\"b\",\"vector\":[1]}]}",
    ));
    try std.testing.expectError(error.DuplicateRequiredLabel, importJson(
        tmp.dir,
        io,
        std.testing.allocator,
        "{\"format_version\":1,\"generation\":1,\"analyzer_id\":\"ascii-alnum-v1\",\"embedding_model_id\":\"none\",\"documents\":[{\"id\":\"a\",\"path\":\"a.md\",\"start_line\":1,\"end_line\":1,\"text\":\"a\",\"vector\":[],\"required_labels\":[\"tenant:a\",\"tenant:a\"]}]}",
    ));
}
