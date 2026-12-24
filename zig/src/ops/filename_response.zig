const engine_module = @import("core").api.engine;
const filename_field = @import("core").api.filename_field;
const scope = @import("core").api.scope;
const hybrid = @import("core").api.hybrid;
const passages = @import("core").api.passages;
const report = @import("report.zig");
const std = @import("std");

/// Serialize the result object shared by the new filename search modes in
/// JSON-RPC, the native CLI and the C ABI. The caller owns the outer transport
/// envelope (JSON-RPC adds `jsonrpc` and `id`). S6-T26: with `warnings`
/// (JSON-RPC, MCP, the CLI's `--json`) the object ends with `ss_query`'s
/// `warnings` field for the same request, and no `request`; the human form
/// never carries them (the CLI prints them on stderr).
pub fn writeEvidence(
    output: *std.Io.Writer,
    allocator: std.mem.Allocator,
    engine: engine_module.Engine,
    query: []const u8,
    field: filename_field.Field,
    options: hybrid.SearchOptions,
    hits: []const filename_field.Hit,
    human_readable: bool,
    warnings: ?report.Extras,
) !void {
    if (human_readable) return writeHuman(output, allocator, engine, query, field, options, hits);
    return writeEvidenceInternal(.warnings, output, allocator, engine, query, field, options, hits, warnings);
}

/// ABI form of the same result. The ABI contract appends `warnings` and
/// `request` to every query result. S6-T5: the warnings are `report.zig`'s,
/// written by its own code from the trace `Engine.queryFieldsTraced` filled
/// (`extras.trace`), so their codes, order and wording are `content`'s.
pub fn writeAbiEvidence(
    output: *std.Io.Writer,
    allocator: std.mem.Allocator,
    engine: engine_module.Engine,
    query: []const u8,
    field: filename_field.Field,
    options: hybrid.SearchOptions,
    hits: []const filename_field.Hit,
    extras: report.Extras,
) !void {
    return writeEvidenceInternal(.report, output, allocator, engine, query, field, options, hits, extras);
}

fn writeEvidenceInternal(
    comptime tail_kind: report.Tail,
    output: *std.Io.Writer,
    allocator: std.mem.Allocator,
    engine: engine_module.Engine,
    query: []const u8,
    field: filename_field.Field,
    options: hybrid.SearchOptions,
    hits: []const filename_field.Hit,
    abi_report: ?report.Extras,
) !void {
    const query_terms = try filename_field.tokenize(allocator, engine.analyzer_id, query);
    var json = std.json.Stringify{ .writer = output };
    try json.beginObject();
    try json.objectField("tool");
    try json.write("search_knowledge");
    try json.objectField("query");
    try json.write(query);
    try json.objectField("index");
    try json.beginObject();
    try json.objectField("version");
    try json.write(@as(u16, 2));
    try json.objectField("generation");
    try json.write(engine.generation);
    try json.objectField("analyzer_id");
    try json.write(engine.analyzer_id);
    try json.objectField("embedding_model_id");
    try json.write(engine.embedding_model_id);
    try json.endObject();
    try json.objectField("retrieval");
    try json.beginObject();
    try json.objectField("mode");
    try json.write("lexical");
    try json.objectField("vector_dimensions");
    try json.write(engine.vector_dimensions);
    try json.objectField("authorization");
    try json.beginObject();
    try json.objectField("semantics");
    try json.write("all-required-labels-v1");
    try json.objectField("principal_label_count");
    try json.write(options.principal_labels.len);
    try json.endObject();
    try json.objectField("search_field");
    try json.write(@tagName(field));
    try json.objectField("candidate_k");
    try json.write(options.candidate_k);
    try json.objectField("filename_policy_id");
    try json.write(engine.filename_policy_id);
    const titled = engine.titleApplies(field, options);
    if (titled) {
        try json.objectField("title_policy_id");
        try json.write(@import("core").api.title_field.policy_id);
    }
    // S5-T3 (contract 2.4.0): both expands; filename never does.
    if (engine.fuzzyApplies(field, options)) {
        try json.objectField("fuzzy_policy_id");
        try json.write(@import("core").api.fuzzy.policy_id);
    }
    // S5-T4 (contract 2.5.0): content and both group; filename never does.
    if (engine.foldApplies(field, options)) {
        try json.objectField("fold_policy_id");
        try json.write(@import("core").api.fold.policy_id);
    }
    try json.endObject();
    try json.objectField("results");
    try json.beginArray();
    const copies: []const passages.Copies = if (options.collapse == .exact) try engine.hitCopies(allocator, hits, field, options) else &.{};
    for (hits, 0..) |hit, position| {
        if (hit.document_index >= engine.documents.len) return error.InvalidFilenameHit;
        const document = engine.documents[hit.document_index];
        // S5-T2: a channel matched when it scored the file, ranked within
        // its first `candidate_k` or not (`both` no longer cuts a channel).
        const matched_body = hit.body_rank != null or hit.body_score > 0;
        const matched_filename = hit.filename_rank != null or hit.filename_score > 0;
        try json.beginObject();
        try json.objectField("chunk_id");
        try json.write(document.id);
        try json.objectField("root_id");
        const root_index = @import("core").api.scope.rootOfPath(engine.roots, document.path);
        try json.write(if (root_index) |i| engine.roots[i].root_id else "r-legacy");
        try json.objectField("section_path");
        try json.beginArray();
        if (document.section_path.len != 0) {
            var sections = std.mem.splitScalar(u8, document.section_path, 0x1f);
            while (sections.next()) |part| try json.write(part);
        }
        try json.endArray();
        try json.objectField("citation");
        try json.beginObject();
        try json.objectField("path");
        try json.write(document.path);
        try json.objectField("start_line");
        try json.write(document.start_line);
        try json.objectField("end_line");
        try json.write(document.end_line);
        try json.endObject();
        try json.objectField("content");
        try json.write(document.text);
        try json.objectField("score");
        try json.write(hit.fused_score);
        try json.objectField("matched_in");
        try json.beginArray();
        if (matched_body) try json.write("content");
        if (matched_filename) try json.write("filename");
        try json.endArray();
        try json.objectField("basename");
        try json.write(basename(document.path));
        try json.objectField("match_sections");
        try json.beginObject();
        try json.objectField("filename");
        try writeSection(&json, allocator, engine.analyzer_id, query_terms, "File name", basename(document.path), filenameStem(document.path), document.path, null);
        try json.objectField("content");
        try writeSection(&json, allocator, engine.analyzer_id, query_terms, "Content", document.text, document.text, document.path, .{ .start_line = document.start_line, .end_line = document.end_line });
        try json.endObject();
        try json.objectField("ranking");
        try json.beginObject();
        try json.objectField("lexical");
        try json.beginObject();
        try json.objectField("rank");
        try json.write(hit.body_rank);
        try json.objectField("score");
        try json.write(hit.body_score);
        try json.endObject();
        try json.objectField("filename");
        try json.beginObject();
        try json.objectField("rank");
        try json.write(hit.filename_rank);
        try json.objectField("score");
        try json.write(hit.filename_score);
        try json.endObject();
        try json.objectField("vector");
        try json.write(.{ .rank = @as(?usize, null), .score = @as(?f32, null), .mode = "none" });
        // S5-T2: under `both`, every result names its title part (null
        // when its file's title took none).
        if (titled) {
            try json.objectField("title");
            try json.write(.{ .score = hit.title_score });
        }
        try json.endObject();
        // S6-T27: nothing to do, and nothing called, without the fields.
        if (hit.same_file_rank != null or copies.len != 0)
            try @call(.never_inline, writePassageFields, .{ &json, engine.documents, hit.same_file_rank, if (copies.len != 0) copies[position] else null });
        try json.endObject();
    }
    try json.endArray();
    var pending_files: usize = 0;
    var truncated = false;
    if (engine.folder) |folder| {
        for (folder.pending) |entry| if (entryVisible(folder.*, entry, options)) { pending_files += 1; };
        for (folder.skipped) |entry| if (entryVisible(folder.*, entry, options)) { truncated = true; };
    }
    try json.objectField("truncated");
    try json.write(truncated);
    try json.objectField("pending_files");
    try json.write(pending_files);
    try json.objectField("answer_policy");
    try json.write(.{
        .ground_in_results = true,
        .cite_path_and_lines = true,
        .say_when_evidence_is_insufficient = true,
        .filename_matches_are_navigation = true,
    });
    if (abi_report) |extras| {
        try json.objectField("warnings");
        try json.beginArray();
        if (report.hasWarnings(extras)) try report.writeWarnings(&json, extras);
        try json.endArray();
        if (tail_kind == .report) {
            try json.objectField("request");
            if (!(options.per_file != passages.default_per_file or options.collapse != .none)) {
                try json.write(.{
                    .analyzer_id = engine.analyzer_id,
                    .retrieval_mode = "lexical",
                    .top_k = options.top_k,
                    .candidate_k = options.candidate_k,
                    .path_prefix = options.path_prefix,
                    .search_field = @tagName(field),
                });
            } else {
                try json.beginObject();
                try json.objectField("analyzer_id");
                try json.write(engine.analyzer_id);
                try json.objectField("retrieval_mode");
                try json.write("lexical");
                try json.objectField("top_k");
                try json.write(options.top_k);
                try json.objectField("candidate_k");
                try json.write(options.candidate_k);
                try json.objectField("path_prefix");
                try json.write(options.path_prefix);
                try json.objectField("search_field");
                try json.write(@tagName(field));
                try writeRequestFields(&json, options.per_file, options.collapse);
                try json.endObject();
            }
        }
    }
    try json.endObject();
}

/// S6-T27 (CAP-26): a result's `same_file_rank` (with `per_file` above 1
/// under `both`), `also_in` and `also_in_more` (with `collapse = exact`; the
/// count only when there were more than `also_in` lists), written last in
/// the result object; nothing with both fields at their defaults. Shared
/// with `search_knowledge`'s `content` writer (`ops.zig`).
pub fn writePassageFields(json: *std.json.Stringify, documents: []const hybrid.Document, same_file_rank: ?u8, also_in: ?passages.Copies) !void {
    if (same_file_rank) |rank| {
        try json.objectField("same_file_rank");
        try json.write(rank);
    }
    const copies = also_in orelse return;
    try json.objectField("also_in");
    try json.beginArray();
    for (copies.list) |copy| {
        const document = documents[copy.document_index];
        try json.write(.{ .root_id = copy.root_id, .path = document.path, .start_line = document.start_line, .end_line = document.end_line });
    }
    try json.endArray();
    if (copies.more > 0) {
        try json.objectField("also_in_more");
        try json.write(copies.more);
    }
}

/// S6-T27: `per_file` and `collapse` in `ss_query`'s `request` echo, each
/// only when set away from its default.
pub fn writeRequestFields(json: *std.json.Stringify, per_file: u8, collapse: passages.Collapse) !void {
    if (per_file != passages.default_per_file) {
        try json.objectField("per_file");
        try json.write(per_file);
    }
    if (collapse != .none) {
        try json.objectField("collapse");
        try json.write(@tagName(collapse));
    }
}

/// S6-T27: the human form's lines for the same fields.
pub fn writeHumanPassageFields(output: *std.Io.Writer, documents: []const hybrid.Document, same_file_rank: ?u8, also_in: ?passages.Copies) !void {
    if (same_file_rank) |rank| try output.print("     same file: {d}\n", .{rank});
    const copies = also_in orelse return;
    if (copies.list.len == 0) return;
    try output.writeAll("     also in: ");
    for (copies.list, 0..) |copy, i| {
        const document = documents[copy.document_index];
        if (i != 0) try output.writeAll(", ");
        try output.print("{s}:{d}-{d}", .{ document.path, document.start_line, document.end_line });
    }
    if (copies.more > 0) try output.print(" (and {d} more)", .{copies.more});
    try output.writeByte('\n');
}

const LineCitation = struct { start_line: u32, end_line: u32 };

fn termPresent(tokens: []const []const u8, term: []const u8) bool {
    for (tokens) |token| if (std.mem.eql(u8, token, term)) return true;
    return false;
}

fn writeSection(
    json: *std.json.Stringify,
    allocator: std.mem.Allocator,
    analyzer_id: []const u8,
    query_terms: []const []const u8,
    label: []const u8,
    source: []const u8,
    analyzer_source: []const u8,
    path: []const u8,
    lines: ?LineCitation,
) !void {
    const source_terms = try filename_field.tokenize(allocator, analyzer_id, analyzer_source);
    try json.beginObject();
    try json.objectField("label");
    try json.write(label);
    try json.objectField("matched");
    var matched = false;
    for (query_terms) |term| if (termPresent(source_terms, term)) {
        matched = true;
        break;
    };
    try json.write(matched);
    try json.objectField("matched_terms");
    try json.beginArray();
    for (query_terms, 0..) |term, i| {
        var duplicate = false;
        for (query_terms[0..i]) |prior| if (std.mem.eql(u8, prior, term)) {
            duplicate = true;
            break;
        };
        if (!duplicate and termPresent(source_terms, term)) try json.write(term);
    }
    try json.endArray();
    try json.objectField("text");
    try json.write(source);
    try json.objectField("citation");
    try json.beginObject();
    try json.objectField("path");
    try json.write(path);
    if (lines) |citation| {
        try json.objectField("field");
        try json.write("content");
        try json.objectField("start_line");
        try json.write(citation.start_line);
        try json.objectField("end_line");
        try json.write(citation.end_line);
    } else {
        try json.objectField("field");
        try json.write("filename");
    }
    try json.endObject();
    try json.endObject();
}

fn writeHuman(
    output: *std.Io.Writer,
    allocator: std.mem.Allocator,
    engine: engine_module.Engine,
    query: []const u8,
    field: filename_field.Field,
    options: hybrid.SearchOptions,
    hits: []const filename_field.Hit,
) !void {
    const query_terms = try filename_field.tokenize(allocator, engine.analyzer_id, query);
    const copies = try engine.hitCopies(allocator, hits, field, options);
    try output.print("query: {s} (analyzer={s})\n", .{ query, engine.analyzer_id });
    for (hits, 0..) |hit, i| {
        if (hit.document_index >= engine.documents.len) return error.InvalidFilenameHit;
        const document = engine.documents[hit.document_index];
        try output.print("{d}. {s}\n", .{ i + 1, document.path });
        try writeHumanSection(output, allocator, engine.analyzer_id, query_terms, "File name", basename(document.path), filenameStem(document.path), document.path, null);
        try writeHumanSection(output, allocator, engine.analyzer_id, query_terms, "Content", document.text, document.text, document.path, .{ .start_line = document.start_line, .end_line = document.end_line });
        try writeHumanPassageFields(output, engine.documents, hit.same_file_rank, if (copies.len != 0) copies[i] else null);
    }
}

fn writeHumanSection(
    output: *std.Io.Writer,
    allocator: std.mem.Allocator,
    analyzer_id: []const u8,
    query_terms: []const []const u8,
    label: []const u8,
    source: []const u8,
    analyzer_source: []const u8,
    path: []const u8,
    lines: ?LineCitation,
) !void {
    const source_terms = try filename_field.tokenize(allocator, analyzer_id, analyzer_source);
    var matched = false;
    try output.print("   {s}: ", .{label});
    for (query_terms) |term| if (termPresent(source_terms, term)) {
        matched = true;
        break;
    };
    try output.writeAll(if (matched) "MATCH\n" else "no match\n");
    try output.writeAll("     matched terms: ");
    var first = true;
    for (query_terms, 0..) |term, i| {
        var duplicate = false;
        for (query_terms[0..i]) |prior| if (std.mem.eql(u8, prior, term)) {
            duplicate = true;
            break;
        };
        if (!duplicate and termPresent(source_terms, term)) {
            if (!first) try output.writeAll(", ");
            try output.writeAll(term);
            first = false;
        }
    }
    if (first) try output.writeAll("(none)");
    try output.writeByte('\n');
    if (lines) |citation| {
        try output.print("     citation: {s}:{d}-{d}\n", .{ path, citation.start_line, citation.end_line });
        try output.print("     text: {s}\n", .{source});
    } else {
        try output.print("     citation: {s} (filename)\n", .{path});
        try output.print("     text: {s}\n", .{source});
    }
}

fn basename(path: []const u8) []const u8 {
    return if (std.mem.lastIndexOfScalar(u8, path, '/')) |i| path[i + 1 ..] else path;
}

fn filenameStem(path: []const u8) []const u8 {
    const name = basename(path);
    const dot = std.mem.lastIndexOfScalar(u8, name, '.') orelse return name;
    return name[0..dot];
}

fn entryVisible(folder: scope.Folder, entry: @import("core").api.manifest.PendingEntry, options: hybrid.SearchOptions) bool {
    for (folder.roots, 0..) |root, index| {
        if (!std.mem.eql(u8, root.root_id, entry.root_id)) continue;
        if (options.visible_roots) |mask| if (index >= mask.allowed.len or !mask.allowed[index]) return false;
        return scope.holdsAll(root.required_labels, options.principal_labels) and scope.holdsAll(entry.required_labels, options.principal_labels);
    }
    return false;
}
