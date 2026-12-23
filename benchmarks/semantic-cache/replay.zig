// Offline synthetic replay. No production search, embedding, or cache code.
const std = @import("std");

const Key = struct {
    corpus: u8 = 1,
    snapshot: u8 = 1,
    policy: u8 = 1,
    scope: u8 = 1,
    filter: u8 = 1,
    ranking: u8 = 1,
    model: u8 = 1,
    byte_budget: u16 = 6000,
};

const Intent = struct {
    year: u16 = 2026,
    topic: enum { cancellation, renewal } = .cancellation,
    negated: bool = false,
    compare: bool = false,
};

const Query = struct {
    key: ?Key = .{},
    intent: ?Intent = .{},
    text: []const u8 = "Notice to cancel the 2026 contract?",
    embedding: [2]f64 = .{ 1, 0 },
    covered: bool = true,
};

const Entry = struct {
    query: Query,
    spans: []const u8,
};

const Case = struct {
    name: []const u8,
    query: Query,
    // A separate fixture judgment, never consulted by candidate selection.
    required: ?[]const u8,
};

const Mode = enum { exact, similarity_only, guarded_shadow };
const cutoff = 0.95; // Illustrative for these hand-set vectors, not calibrated.

const cache = [_]Entry{
    .{ .query = .{}, .spans = &.{1} },
    .{
        .query = .{
            .key = .{ .scope = 2 },
            .text = "Wording in the other folder",
            .embedding = .{ 1, 0.1 },
        },
        .spans = &.{2},
    },
};

const cases = [_]Case{
    .{ .name = "exact_repeat", .query = .{}, .required = &.{1} },
    .{ .name = "paraphrase", .query = .{ .text = "How much notice is required to cancel the 2026 agreement?", .embedding = .{ 1, 0.1 } }, .required = &.{1} },
    .{ .name = "replacement", .query = .{ .key = .{ .snapshot = 2 } }, .required = &.{3} },
    .{ .name = "deleted", .query = .{ .key = .{ .snapshot = 3 } }, .required = null },
    .{ .name = "revoked", .query = .{ .key = .{ .policy = 2 } }, .required = null },
    .{ .name = "different_corpus", .query = .{ .key = .{ .corpus = 2 } }, .required = &.{4} },
    .{ .name = "different_scope", .query = .{ .key = .{ .scope = 3 } }, .required = &.{5} },
    .{ .name = "scope_two_paraphrase", .query = .{ .key = .{ .scope = 2 }, .text = "Notice in folder two?", .embedding = .{ 1, 0.01 } }, .required = &.{2} },
    .{ .name = "different_filter", .query = .{ .key = .{ .filter = 2 } }, .required = &.{6} },
    .{ .name = "different_ranking", .query = .{ .key = .{ .ranking = 2 } }, .required = &.{7} },
    .{ .name = "different_model", .query = .{ .key = .{ .model = 2 } }, .required = &.{1} },
    .{ .name = "different_budget", .query = .{ .key = .{ .byte_budget = 4096 } }, .required = &.{1} },
    .{ .name = "unavailable_snapshot", .query = .{ .key = null }, .required = null },
    .{ .name = "incomplete_coverage", .query = .{ .covered = false }, .required = null },
    .{ .name = "unresolved_intent", .query = .{ .intent = null }, .required = null },
    .{ .name = "wrong_year", .query = .{ .intent = .{ .year = 2025 }, .text = "Notice for cancelling in 2025?" }, .required = &.{8} },
    .{ .name = "wrong_topic", .query = .{ .intent = .{ .topic = .renewal }, .text = "Renewal notice for the 2026 agreement?" }, .required = &.{9} },
    .{ .name = "negation", .query = .{ .intent = .{ .negated = true }, .text = "When is notice not required?" }, .required = &.{10} },
    .{ .name = "comparison_needs_two_spans", .query = .{ .intent = .{ .compare = true }, .text = "Compare notices for both agreements" }, .required = &.{ 1, 8 } },
    .{ .name = "low_similarity", .query = .{ .text = "List the amendments", .embedding = .{ 0, 1 } }, .required = &.{11} },
    .{ .name = "invalid_vector", .query = .{ .text = "Cancel agreement?", .embedding = .{ 0, 0 } }, .required = &.{1} },
};

fn cosine(a: [2]f64, b: [2]f64) ?f64 {
    const aa = a[0] * a[0] + a[1] * a[1];
    const bb = b[0] * b[0] + b[1] * b[1];
    if (aa <= 0 or bb <= 0 or !std.math.isFinite(aa) or !std.math.isFinite(bb)) return null;
    const score = (a[0] / @sqrt(aa)) * (b[0] / @sqrt(bb)) +
        (a[1] / @sqrt(aa)) * (b[1] / @sqrt(bb));
    return if (std.math.isFinite(score)) score else null;
}

fn eligible(q: Query, cached: Query) bool {
    return q.covered and cached.covered and
        std.meta.eql(q.key orelse return false, cached.key orelse return false) and
        std.meta.eql(q.intent orelse return false, cached.intent orelse return false);
}

fn candidate(mode: Mode, query: Query, entries: []const Entry) ?Entry {
    var best: ?Entry = null;
    var best_score: f64 = -2;
    for (entries) |entry| {
        if (mode != .similarity_only and !eligible(query, entry.query)) continue;
        if (mode == .exact) {
            if (std.mem.eql(u8, query.text, entry.query.text)) return entry;
            continue;
        }
        const score = cosine(query.embedding, entry.query.embedding) orelse continue;
        // Ties resolve in input order, not in hash iteration order.
        if (score >= cutoff and score > best_score) {
            best = entry;
            best_score = score;
        }
    }
    return best;
}

fn sufficient(required: ?[]const u8, candidate_spans: []const u8) bool {
    const spans = required orelse return false;
    if (spans.len == 0) return false;
    for (spans) |span| if (std.mem.indexOfScalar(u8, candidate_spans, span) == null) return false;
    return true;
}

const Counts = struct { hits: usize = 0, hard_mismatches: usize = 0, insufficient: usize = 0 };
fn replay(mode: Mode) Counts {
    var counts: Counts = .{};
    for (cases) |case| {
        const hit = candidate(mode, case.query, &cache) orelse continue;
        counts.hits += 1;
        if (!eligible(case.query, hit.query)) counts.hard_mismatches += 1;
        if (!sufficient(case.required, hit.spans)) counts.insufficient += 1;
    }
    return counts;
}

pub fn main(init: std.process.Init) !void {
    var buffer: [1024]u8 = undefined;
    var stdout = std.Io.File.stdout().writerStreaming(init.io, &buffer);
    const out = &stdout.interface;
    try out.print("Synthetic shadow replay: {d} requests, {d} seeded entries\n", .{ cases.len, cache.len });
    try out.writeAll("mode,hits,hard_mismatches,insufficient_spans\n");
    for ([_]Mode{ .exact, .similarity_only, .guarded_shadow }) |mode| {
        const n = replay(mode);
        try out.print("{s},{d},{d},{d}\n", .{ @tagName(mode), n.hits, n.hard_mismatches, n.insufficient });
    }
    try out.flush();
}

test "independent fixture outcomes" {
    try std.testing.expectEqual(Counts{ .hits = 1 }, replay(.exact));
    try std.testing.expectEqual(Counts{ .hits = 19, .hard_mismatches = 18, .insufficient = 16 }, replay(.similarity_only));
    try std.testing.expectEqual(Counts{ .hits = 3 }, replay(.guarded_shadow));
}

test "scope is filtered before scoring, not after the nearest match" {
    const q = cases[1].query;
    try std.testing.expectEqualSlices(u8, &.{2}, candidate(.similarity_only, q, &cache).?.spans);
    try std.testing.expectEqualSlices(u8, &.{1}, candidate(.guarded_shadow, q, &cache).?.spans);
}

test "same generation number in another corpus never yields a guarded hit" {
    const q = Query{ .key = .{ .corpus = 2 } };
    try std.testing.expect(candidate(.exact, q, &cache) == null);
    try std.testing.expect(candidate(.guarded_shadow, q, &cache) == null);
}

test "hard guards fail closed individually" {
    for (cases[2..]) |case| {
        if (std.mem.eql(u8, case.name, "scope_two_paraphrase")) continue;
        try std.testing.expect(candidate(.guarded_shadow, case.query, &cache) == null);
    }
}

test "sufficiency requires every judged span and excludes negatives" {
    try std.testing.expect(sufficient(&.{ 1, 8 }, &.{ 8, 1, 2 }));
    try std.testing.expect(!sufficient(&.{ 1, 8 }, &.{ 1, 2 }));
    try std.testing.expect(!sufficient(null, &.{1}));
    try std.testing.expect(!sufficient(&.{}, &.{1}));
}

test "zero and nonfinite vectors miss" {
    try std.testing.expect(cosine(.{ 0, 0 }, .{ 1, 0 }) == null);
    try std.testing.expect(cosine(.{ std.math.nan(f64), 0 }, .{ 1, 0 }) == null);
}
