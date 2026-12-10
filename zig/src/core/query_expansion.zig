//! Opt-in query expansion. Alternatives generate lexical candidates only; no
//! vector score, prior result, or cached answer is eligible as evidence.
const std = @import("std");
const engine_module = @import("engine.zig");
const hybrid = @import("hybrid.zig");

pub const max_alternatives = 4;
pub const max_top_k = 100;
pub const max_text_bytes = 512;
pub const max_rows = 2048;
pub const max_dimensions = 384;

pub const Origin = enum { original, supplied, rule, local_vector, word_forms };
pub const Alternative = struct { text: []const u8, origin: Origin };
pub const Fallback = struct {
    context: *anyopaque,
    load: *const fn (*anyopaque, *[max_alternatives]Alternative) anyerror![]const Alternative,
};
pub const Hit = struct {
    result: hybrid.Result,
    origin: Origin,
    matched_query: []const u8,
};

pub fn validText(text: []const u8) bool {
    return text.len <= max_text_bytes and std.mem.trim(u8, text, " \t\r\n").len != 0 and std.unicode.utf8ValidateSlice(text);
}

/// The first pass is strict lexical. Later passes may fill unused slots but
/// never move an original hit down. Order alternatives by caller priority.
/// The same search scope and label options are used for every pass.
pub fn run(
    engine: engine_module.Engine,
    allocator: std.mem.Allocator,
    original: []const u8,
    supplied: []const Alternative,
    fallback: ?Fallback,
    options: hybrid.SearchOptions,
    output: []Hit,
) ![]Hit {
    if (!validText(original)) return error.InvalidExpansionQuery;
    if (options.top_k == 0 or options.top_k > max_top_k or supplied.len > max_alternatives)
        return error.ExpansionLimit;
    const capacity = @min(options.top_k, engine.documents.len);
    if (output.len < capacity) return error.ExpansionCapacity;
    try validateAlternatives(supplied);

    var scratch: [max_top_k]hybrid.Result = undefined;
    var strict = options;
    strict.retrieval_mode = .lexical;
    strict.fold = false;
    strict.fuzzy = false;
    strict.fuzzy_groups = null;
    var count: usize = 0;
    try appendPass(engine, allocator, &scratch, strict, original, .original, output[0..capacity], &count);
    if (count == capacity) return output[0..count];
    // Do not read rules, pack vectors, or call a host when strict matches
    // already fill top-k. Explicit alternatives take precedence over fallback.
    var storage: [max_alternatives]Alternative = undefined;
    const alternatives = if (supplied.len != 0) supplied else if (fallback) |provider|
        try provider.load(provider.context, &storage)
    else
        &.{};
    try validateAlternatives(alternatives);
    for (alternatives, 0..) |alternate, i| {
        if (count == capacity) break;
        if (std.mem.eql(u8, alternate.text, original)) continue;
        for (alternatives[0..i]) |earlier| {
            if (std.mem.eql(u8, earlier.text, alternate.text)) break;
        } else {
            try appendPass(engine, allocator, &scratch, strict, alternate.text, alternate.origin, output[0..capacity], &count);
        }
    }
    if (count < capacity and (options.fold or options.fuzzy)) {
        strict.fold = options.fold;
        strict.fuzzy = options.fuzzy;
        try appendPass(engine, allocator, &scratch, strict, original, .word_forms, output[0..capacity], &count);
    }
    return output[0..count];
}

fn validateAlternatives(alternatives: []const Alternative) !void {
    if (alternatives.len > max_alternatives) return error.ExpansionLimit;
    for (alternatives) |alternative| {
        if (!validText(alternative.text) or alternative.origin == .original or alternative.origin == .word_forms)
            return error.InvalidAlternative;
    }
}

fn appendPass(engine: engine_module.Engine, allocator: std.mem.Allocator, scratch: []hybrid.Result, options: hybrid.SearchOptions, text: []const u8, origin: Origin, output: []Hit, count: *usize) !void {
    if (count.* == output.len) return;
    const results = try engine.queryTokenized(allocator, text, &.{}, scratch, options);
    for (results) |result| {
        for (output[0..count.*]) |hit| {
            if (hit.result.document_index == result.document_index) break;
        } else {
            output[count.*] = .{ .result = result, .origin = origin, .matched_query = text };
            count.* += 1;
            if (count.* == output.len) return;
        }
    }
}

/// One signed byte per vector component. Quantize a unit-length vector;
/// compare the compact vectors by exact cosine in their quantized space.
/// This small search is for approved query rewrites, not corpus ANN.
pub fn quantize(input: []const f32, out: []i8) !void {
    if (input.len == 0 or input.len > max_dimensions or input.len != out.len)
        return error.InvalidVectorDimension;
    var sq: f64 = 0;
    for (input) |value| {
        if (!std.math.isFinite(value)) return error.InvalidVectorValue;
        const wide: f64 = value;
        sq += wide * wide;
    }
    if (!(sq > 0)) return error.InvalidVectorValue;
    const multiplier = 127 / @sqrt(sq);
    for (input, out) |value, *dst| dst.* = @intFromFloat(@round(@as(f64, value) * multiplier));
}

fn cosine(a: []const i8, b: []const i8) ?f64 {
    var ab: i64 = 0;
    var aa: i64 = 0;
    var bb: i64 = 0;
    for (a, b) |x, y| {
        ab += @as(i64, x) * @as(i64, y);
        aa += @as(i64, x) * @as(i64, x);
        bb += @as(i64, y) * @as(i64, y);
    }
    if (aa == 0 or bb == 0) return null;
    return @as(f64, @floatFromInt(ab)) / @sqrt(@as(f64, @floatFromInt(aa)) * @as(f64, @floatFromInt(bb)));
}

pub const Neighbor = struct { row: usize, score: f64 };
pub const PackedRow = struct { intent: []const u8, vector: []const i8 };
/// A hard intent key is supplied by the host; a similar vector cannot bypass
/// it. Ambiguity within the eligible partition is a miss, including ties.
pub fn nearest(query: []const i8, intent: []const u8, rows: []const PackedRow, minimum: f64, margin: f64) ?Neighbor {
    if (intent.len == 0 or query.len == 0 or query.len > max_dimensions or rows.len > max_rows or
        !std.math.isFinite(minimum) or !std.math.isFinite(margin) or minimum < 0 or minimum > 1 or margin <= 0 or margin > 1) return null;
    var best: ?Neighbor = null;
    var runner_up: f64 = -2;
    for (rows, 0..) |row, i| {
        if (query.len != row.vector.len or !std.mem.eql(u8, row.intent, intent)) continue;
        const score = cosine(query, row.vector) orelse continue;
        if (best == null or score > best.?.score) {
            if (best) |old| runner_up = old.score;
            best = .{ .row = i, .score = score };
        } else runner_up = @max(runner_up, score);
    }
    const winner = best orelse return null;
    return if (winner.score >= minimum and winner.score - runner_up >= margin) winner else null;
}

test "compact vectors are bounded and reject invalid inputs" {
    var out: [2]i8 = undefined;
    try quantize(&.{ 2, 0 }, &out);
    try std.testing.expectEqualSlices(i8, &.{ 127, 0 }, &out);
    try std.testing.expectError(error.InvalidVectorDimension, quantize(&.{1}, &out));
    try std.testing.expectError(error.InvalidVectorValue, quantize(&.{ 0, 0 }, &out));
    try std.testing.expectError(error.InvalidVectorValue, quantize(&.{ std.math.nan(f32), 0 }, &out));
}

test "apply intent before similarity and reject ambiguous neighbours" {
    const rows = [_]PackedRow{
        .{ .intent = "other", .vector = &.{ 127, 0 } },
        .{ .intent = "allowed", .vector = &.{ 120, 40 } },
        .{ .intent = "allowed", .vector = &.{ 0, 127 } },
    };
    try std.testing.expectEqual(@as(usize, 1), nearest(&.{ 127, 0 }, "allowed", &rows, 0.9, 0.02).?.row);
    try std.testing.expect(nearest(&.{ 127, 0 }, "allowed", &rows, 0.99, 0.02) == null);
    try std.testing.expect(nearest(&.{ 127, 0 }, "unknown", &rows, 0.9, 0.02) == null);
    try std.testing.expect(nearest(&.{ 127, 0 }, "allowed", &.{ rows[1], rows[1] }, 0.9, 0.02) == null);
}
