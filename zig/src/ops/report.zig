//! S2-T4: the additive tail of an `ss_query` report -- `warnings`, `request`
//! and (only on request) `profile`. They are appended after `answer_policy`,
//! so everything the report carried before is untouched and in the same
//! order; removing these three top-level keys gives the previous output.
//!
//! Emission per retrieval mode (terms are only used, and only warned about,
//! where the mode uses them):
//!
//! | code                         | lexical | hybrid | vector |
//! | ---------------------------- | ------- | ------ | ------ |
//! | `query_term_unmatched`       | yes     | yes    | no     |
//! | `query_term_expanded` (S5-T3) | yes    | yes    | no     |
//! | `query_term_grouped` (S5-T4) | yes     | yes    | no     |
//! | `query_empty_after_analysis` | yes     | yes    | no     |
//! | `vector_ignored`             | when a vector was passed | when passed and the snapshot has no vectors | same |
//! | `candidate_depth_cut`        | only if candidate_k < top_k | each channel, when both channels offered candidates | only if candidate_k < top_k |

const hybrid = @import("core").api.hybrid;
const passages = @import("core").api.passages;
const std = @import("std");

pub const Extras = struct {
    trace: *const hybrid.Trace,
    mode: hybrid.RetrievalMode,
    analyzer_id: []const u8,
    top_k: usize,
    candidate_k: usize,
    path_prefix: ?[]const u8,
    /// Set when the caller passed a query vector that was not used.
    vector_ignored: ?VectorIgnored = null,
    /// `trace.stamp` taken when serialization began (0 with profile off).
    serialize_start: u64 = 0,
    /// S6-T27: echoed in `request` only when set away from the default.
    per_file: u8 = passages.default_per_file,
    collapse: passages.Collapse = .none,
};

pub const VectorIgnored = enum {
    lexical_mode,
    no_vectors_in_snapshot,

    fn message(reason: VectorIgnored) []const u8 {
        return switch (reason) {
            .lexical_mode => "the query vector was ignored: retrieval_mode is lexical",
            .no_vectors_in_snapshot => "the query vector was ignored: this snapshot stores no vectors",
        };
    }
};

fn warning(json: *std.json.Stringify, code: []const u8, message: []const u8, term: ?[]const u8) !void {
    try json.beginObject();
    try json.objectField("code");
    try json.write(code);
    try json.objectField("message");
    try json.write(message);
    if (term) |value| {
        try json.objectField("term");
        try json.write(value);
    }
    try json.endObject();
}

/// S5-T3: `query_term_expanded`, the typed term and its fuzzy-v1
/// expansions best first (`fuzzy.zig`).
fn expandedWarning(json: *std.json.Stringify, allocator: std.mem.Allocator, expanded: hybrid.Trace.Expanded) !void {
    try json.beginObject();
    try json.objectField("code");
    try json.write("query_term_expanded");
    try json.objectField("message");
    var message = std.Io.Writer.Allocating.init(allocator);
    defer message.deinit();
    try message.writer.writeAll("also searched: ");
    for (expanded.expansions, 0..) |e, i| {
        if (i != 0) try message.writer.writeAll(", ");
        try message.writer.writeAll(e);
    }
    try json.write(message.written());
    try json.objectField("term");
    try json.write(expanded.term);
    try json.objectField("expansions");
    try json.beginArray();
    for (expanded.expansions) |e| try json.write(e);
    try json.endArray();
    try json.endObject();
}

/// S5-T4: `query_term_grouped`, the term and the words that share its key
/// (fold-groups-v1, `fold.zig`), in the group's order, the term left out.
fn groupedWarning(json: *std.json.Stringify, allocator: std.mem.Allocator, grouped: hybrid.Trace.Grouped) !void {
    try json.beginObject();
    try json.objectField("code");
    try json.write("query_term_grouped");
    try json.objectField("message");
    var message = std.Io.Writer.Allocating.init(allocator);
    defer message.deinit();
    try message.writer.writeAll("also searched as: ");
    for (grouped.members, 0..) |m, i| {
        if (i != 0) try message.writer.writeAll(", ");
        try message.writer.writeAll(m);
    }
    try json.write(message.written());
    try json.objectField("term");
    try json.write(grouped.term);
    try json.objectField("members");
    try json.beginArray();
    for (grouped.members) |m| try json.write(m);
    try json.endArray();
    try json.endObject();
}

fn isUnmatched(trace: *const hybrid.Trace, term: []const u8) bool {
    for (trace.unmatched.items) |item| if (std.mem.eql(u8, item.term, term)) return true;
    return false;
}

/// Whether a channel that offered `offered` candidates gets a
/// `candidate_depth_cut`: only when the cut can change the returned list. In
/// hybrid mode that needs both channels to have offered candidates (a hybrid
/// query on a snapshot without vectors is one channel); in a single-channel
/// mode it needs `candidate_k < top_k`. Either way `candidate_k < top_k` counts.
fn depthCutApplies(extras: Extras, offered: usize) bool {
    if (offered <= extras.trace.depth) return false;
    if (extras.candidate_k < extras.top_k) return true;
    return extras.mode == .hybrid and extras.trace.lexical_candidates > 0 and extras.trace.semantic_candidates > 0;
}

fn depthCut(json: *std.json.Stringify, channel: []const u8, offered: usize, extras: Extras) !void {
    const depth = extras.trace.depth;
    if (!depthCutApplies(extras, offered)) return;
    var buffer: [160]u8 = undefined;
    const message = try std.fmt.bufPrint(&buffer, "candidate_k {d} kept {d} of {d} {s} candidates", .{ extras.candidate_k, depth, offered, channel });
    try warning(json, "candidate_depth_cut", message, null);
}

pub fn hasWarnings(extras: Extras) bool {
    const trace = extras.trace;
    if (extras.vector_ignored != null) return true;
    if (extras.mode != .vector) {
        if (trace.unique_terms == 0 or trace.unmatched.items.len != 0 or trace.grouped.items.len != 0) return true;
        if (depthCutApplies(extras, trace.lexical_candidates)) return true;
    }
    if (extras.mode != .lexical and depthCutApplies(extras, trace.semantic_candidates)) return true;
    return false;
}

pub fn writeWarnings(json: *std.json.Stringify, extras: Extras) !void {
    const trace = extras.trace;
    if (extras.mode != .vector) {
        if (trace.unique_terms == 0) {
            try warning(json, "query_empty_after_analysis", "the query has no searchable terms after analysis", null);
        }
        for (trace.unmatched.items) |item| {
            try warning(json, "query_term_unmatched", "the term was not found in the searched files", item.term);
            // S5-T3: followed by the spellings it was also searched as.
            for (trace.expanded.items) |expanded| if (std.mem.eql(u8, expanded.term, item.term)) {
                try expandedWarning(json, trace.allocator, expanded);
            };
            // S5-T4: or by the words that share its key.
            for (trace.grouped.items) |grouped| if (std.mem.eql(u8, grouped.term, item.term)) {
                try groupedWarning(json, trace.allocator, grouped);
            };
        }
        // S5-T4: a grouped term the files hold has no other warning; its
        // group follows the unmatched terms', in query order.
        for (trace.grouped.items) |grouped| if (!isUnmatched(trace, grouped.term)) {
            try groupedWarning(json, trace.allocator, grouped);
        };
    }
    if (extras.vector_ignored) |reason| try warning(json, "vector_ignored", reason.message(), null);
    if (extras.mode != .vector) try depthCut(json, "lexical", trace.lexical_candidates, extras);
    if (extras.mode != .lexical) try depthCut(json, "vector", trace.semantic_candidates, extras);
}

/// What a result writer appends when it is given `Extras` (S6-T26):
/// `ss_query`'s whole tail (`write`: `warnings`, `request`, `profile`), or
/// the `warnings` field alone (`writeField`), which `search_knowledge` on
/// RPC, HTTP and MCP and the command line's `--json` outputs write. A
/// compile-time choice, so `ss_query`'s writers compile from the code they
/// had before.
pub const Tail = enum { report, warnings };

/// The `warnings` field alone, as a further field of the object `json` is
/// inside: `ss_query`'s field, byte for byte (`[]` when there is none).
/// S6-T26: `search_knowledge` on RPC, HTTP and MCP and the command line's
/// `--json` outputs write it after their own fields. `inline` so that
/// `write`, `ss_query`'s path, compiles from the same code as before.
pub inline fn writeField(json: *std.json.Stringify, extras: Extras) !void {
    try json.objectFieldRaw("\"warnings\"");
    if (hasWarnings(extras)) {
        try json.beginArray();
        try writeWarnings(json, extras);
        try json.endArray();
    } else {
        try json.print("[]", .{});
    }
}

/// Write `warnings`, `request` and, if the trace profiles, `profile` as
/// further fields of the report object that `json` is inside.
pub fn write(json: *std.json.Stringify, extras: Extras) !void {
    const trace = extras.trace;
    try writeField(json, extras);

    // One formatted write: this is on the path of every query, and the
    // field-by-field `Stringify` calls cost measurably more than the lexical
    // search of a one-word query. Strings still go through the JSON encoder.
    try json.objectFieldRaw("\"request\"");
    if (extras.per_file == passages.default_per_file and extras.collapse == .none) {
        try json.print(
            "{{\"analyzer_id\":{f},\"retrieval_mode\":\"{s}\",\"top_k\":{d},\"candidate_k\":{d},\"path_prefix\":{f}}}",
            .{ std.json.fmt(extras.analyzer_id, .{}), @tagName(extras.mode), extras.top_k, extras.candidate_k, std.json.fmt(extras.path_prefix, .{}) },
        );
    } else {
        // S6-T27: `per_file` and `collapse`, each only when set.
        try json.print(
            "{{\"analyzer_id\":{f},\"retrieval_mode\":\"{s}\",\"top_k\":{d},\"candidate_k\":{d},\"path_prefix\":{f}",
            .{ std.json.fmt(extras.analyzer_id, .{}), @tagName(extras.mode), extras.top_k, extras.candidate_k, std.json.fmt(extras.path_prefix, .{}) },
        );
        // The rest of the same value, straight to the writer (the
        // encoder holds `request`'s value as written).
        if (extras.per_file != passages.default_per_file) try json.writer.print(",\"per_file\":{d}", .{extras.per_file});
        if (extras.collapse != .none) try json.writer.print(",\"collapse\":\"{s}\"", .{@tagName(extras.collapse)});
        try json.writer.writeByte('}');
    }

    if (trace.profile) {
        // `serialize_us` is the time to write everything before this field;
        // the profile cannot time its own serialization.
        const serialize_ns = hybrid.Trace.stamp(trace) - extras.serialize_start;
        try json.objectField("profile");
        try json.beginObject();
        try json.objectField("tokenize_us");
        try json.write(trace.tokenize_ns / 1000);
        try json.objectField("score_us");
        try json.write(trace.score_ns / 1000);
        try json.objectField("rank_us");
        try json.write(trace.rank_ns / 1000);
        try json.objectField("serialize_us");
        try json.write(serialize_ns / 1000);
        try json.objectField("matched_chunks");
        try json.write(trace.matched_chunks);
        try json.endObject();
    }
}
