const std = @import("std");

pub const Bm25Parameters = struct {
    k1: f32 = 1.2,
    b: f32 = 0.75,
};

/// The collection statistics BM25 divides by (S3-T3): the document count and
/// average length of the documents a request may see. `scope.zig` computes
/// them over the visible scope (roots and labels, implementation section 7);
/// the whole index's values are the default when nothing is hidden.
pub const CollectionStatistics = struct {
    document_count: u32,
    average_document_length: f32,
};

/// S6-T90: the part of BM25 that is the same for every passage of a question,
/// prepared once. `contribution` with a word's `rarity` gives the bits of
/// `bm25Contribution`, which stays the plain statement of the rule: every
/// operation is in f32, bracketed and ordered as there.
pub const Bm25Shared = struct {
    average: f32,
    k1: f32,
    b: f32,
    k1_plus_1: f32,

    pub fn init(average_document_length: f32, document_count: u32, parameters: Bm25Parameters) Bm25Shared {
        // `bm25Contribution` gives 0 for a count of 0: the `average <= 0` test
        // below gives the same +0.0.
        return .{
            .average = if (document_count == 0) 0 else average_document_length,
            .k1 = parameters.k1,
            .b = parameters.b,
            .k1_plus_1 = parameters.k1 + 1.0,
        };
    }

    pub fn contribution(shared: Bm25Shared, idf: f32, term_frequency: f32, document_length: f32) f32 {
        if (term_frequency <= 0 or shared.average <= 0) return 0;
        const length_normalization = 1.0 - shared.b + shared.b * document_length / shared.average;
        return idf * (term_frequency * shared.k1_plus_1) /
            (term_frequency + shared.k1 * length_normalization);
    }
};

/// S6-T90: a word's rarity (BM25's IDF), once a word and not once a passage,
/// with `bm25Contribution`'s own operations.
pub fn rarity(document_frequency: u32, document_count: u32) f32 {
    const df: f32 = @floatFromInt(document_frequency);
    const count: f32 = @floatFromInt(document_count);
    return @log(1.0 + (count - df + 0.5) / (df + 0.5));
}

pub const VectorError = error{DimensionMismatch};

pub fn bm25Contribution(
    term_frequency: f32,
    document_length: f32,
    average_document_length: f32,
    document_frequency: u32,
    document_count: u32,
    parameters: Bm25Parameters,
) f32 {
    if (term_frequency <= 0 or average_document_length <= 0 or document_count == 0) return 0;
    const df: f32 = @floatFromInt(document_frequency);
    const count: f32 = @floatFromInt(document_count);
    const idf = @log(1.0 + (count - df + 0.5) / (df + 0.5));
    const length_normalization = 1.0 - parameters.b + parameters.b * document_length / average_document_length;
    return idf * (term_frequency * (parameters.k1 + 1.0)) /
        (term_frequency + parameters.k1 * length_normalization);
}

/// The corpus statistics a BM25 score is computed with (S3-T2 hook for
/// S3-T3's visible-scope statistics, `docs/folder-knowledge-implementation.md`
/// §7). `find` (S3-T2) takes its count, average length and document
/// frequencies from this (S6-T90: once a word, and scores through
/// `Bm25Shared`); the default (`global`) is the
/// whole generation, which is what every score was before. A provider that
/// knows the caller's scope supplies its own document count, average length
/// and, through `document_frequency_fn`, each term's document frequency
/// within the scope (given the dictionary index and the global frequency).
pub const CorpusStatistics = struct {
    document_count: u32,
    average_document_length: f32,
    context: ?*const anyopaque = null,
    document_frequency_fn: ?*const fn (context: ?*const anyopaque, term_index: usize, global: u32) u32 = null,

    pub fn global(document_count: usize, average_document_length: f32) CorpusStatistics {
        return .{ .document_count = @intCast(document_count), .average_document_length = average_document_length };
    }

    pub fn documentFrequency(statistics: CorpusStatistics, term_index: usize, global_frequency: u32) u32 {
        const provider = statistics.document_frequency_fn orelse return global_frequency;
        return provider(statistics.context, term_index, global_frequency);
    }

    /// `bm25Contribution` under these statistics, one posting at a time: with
    /// `global` statistics it is the same arithmetic as the dense and sparse
    /// BM25 paths.
    pub fn contribution(
        statistics: CorpusStatistics,
        term_frequency: u32,
        document_length: u32,
        term_index: usize,
        global_frequency: u32,
        parameters: Bm25Parameters,
    ) f32 {
        return bm25Contribution(
            @floatFromInt(term_frequency),
            @floatFromInt(document_length),
            statistics.average_document_length,
            statistics.documentFrequency(term_index, global_frequency),
            statistics.document_count,
            parameters,
        );
    }
};

/// A valid vector, for a query or a stored document (S2-T13): every component
/// is finite and the L2 norm is a finite `f32`, that is, the sum of squares
/// accumulated in `f32` (the way `cosineSimilarity` accumulates it) does not
/// overflow. Roughly: the norm stays below 1.8e19. An all-zero vector is valid
/// (its cosine is defined as 0).
pub fn isValidVector(values: []const f32) bool {
    var squared: f32 = 0;
    for (values) |value| {
        if (!std.math.isFinite(value)) return false;
        squared += value * value;
    }
    return std.math.isFinite(squared);
}

/// Cosine similarity. For every pair whose `f32` sums of squares, dot product
/// and denominator are finite (all vectors that pass `isValidVector`, and every
/// ordinary embedding) the arithmetic is the original `f32` loop, bit for bit.
/// If any of them overflows (components of about 1.8e19 and more, which only
/// snapshots written before S2-T13 can hold), the score is recomputed with
/// `f64` accumulation, which cannot overflow for finite `f32` inputs, so the
/// result is always a finite number in [-1, 1] and never NaN.
pub fn cosineSimilarity(left: []const f32, right: []const f32) VectorError!f32 {
    if (left.len != right.len) return error.DimensionMismatch;
    if (left.len == 0) return 0;

    var dot_product: f32 = 0;
    var left_squared: f32 = 0;
    var right_squared: f32 = 0;
    for (left, right) |left_value, right_value| {
        dot_product += left_value * right_value;
        left_squared += left_value * left_value;
        right_squared += right_value * right_value;
    }
    if (left_squared == 0 or right_squared == 0) return 0;
    const denominator = @sqrt(left_squared) * @sqrt(right_squared);
    if (std.math.isFinite(dot_product) and std.math.isFinite(left_squared) and
        std.math.isFinite(right_squared) and std.math.isFinite(denominator))
    {
        return dot_product / denominator;
    }
    return cosineWide(left, right);
}

fn cosineWide(left: []const f32, right: []const f32) f32 {
    var dot_product: f64 = 0;
    var left_squared: f64 = 0;
    var right_squared: f64 = 0;
    for (left, right) |left_value, right_value| {
        const l: f64 = left_value;
        const r: f64 = right_value;
        dot_product += l * r;
        left_squared += l * l;
        right_squared += r * r;
    }
    if (left_squared == 0 or right_squared == 0) return 0;
    const score = dot_product / (@sqrt(left_squared) * @sqrt(right_squared));
    if (std.math.isNan(score)) return 0;
    return @floatCast(@max(-1.0, @min(1.0, score)));
}

pub fn reciprocalRankContribution(rank: ?usize, k: f32) f32 {
    const present_rank = rank orelse return 0;
    if (present_rank == 0) return 0;
    return 1.0 / (k + @as(f32, @floatFromInt(present_rank)));
}

test "BM25 rewards a present term" {
    const missing = bm25Contribution(0, 100, 100, 3, 100, .{});
    const present = bm25Contribution(2, 100, 100, 3, 100, .{});
    try std.testing.expectEqual(@as(f32, 0), missing);
    try std.testing.expect(present > missing);
}

test "rarer terms receive a larger BM25 contribution" {
    const rare = bm25Contribution(1, 100, 100, 1, 100, .{});
    const common = bm25Contribution(1, 100, 100, 80, 100, .{});
    try std.testing.expect(rare > common);
}

test "cosine similarity validates dimensions and direction" {
    try std.testing.expectApproxEqAbs(@as(f32, 1), try cosineSimilarity(&.{ 1, 0 }, &.{ 3, 0 }), 0.0001);
    try std.testing.expectApproxEqAbs(@as(f32, 0), try cosineSimilarity(&.{ 1, 0 }, &.{ 0, 2 }), 0.0001);
    try std.testing.expectError(error.DimensionMismatch, cosineSimilarity(&.{1}, &.{ 1, 2 }));
}

test "cosine at f32 extremes is finite, not NaN (S2-T13)" {
    const big = std.math.floatMax(f32);
    // Squares overflow f32: the original loop gave inf / inf = NaN.
    const same = try cosineSimilarity(&.{ big, big }, &.{ big, big });
    try std.testing.expect(std.math.isFinite(same));
    try std.testing.expectApproxEqAbs(@as(f32, 1), same, 1e-6);
    const opposite = try cosineSimilarity(&.{ big, 0 }, &.{ -big, 0 });
    try std.testing.expectApproxEqAbs(@as(f32, -1), opposite, 1e-6);
    const orthogonal = try cosineSimilarity(&.{ big, 0 }, &.{ 0, big });
    try std.testing.expectEqual(@as(f32, 0), orthogonal);
    const mixed = try cosineSimilarity(&.{ 1e30, 1 }, &.{ 1e20, 0 });
    try std.testing.expect(std.math.isFinite(mixed));
    try std.testing.expectApproxEqAbs(@as(f32, 1), mixed, 1e-6);
    // Ordinary vectors keep the original f32 arithmetic exactly.
    const a = [_]f32{ 0.1, -0.7, 0.33 };
    const b = [_]f32{ 0.9, 0.2, -0.4 };
    var dot: f32 = 0;
    var ls: f32 = 0;
    var rs: f32 = 0;
    for (a, b) |x, y| {
        dot += x * y;
        ls += x * x;
        rs += y * y;
    }
    try std.testing.expectEqual(dot / (@sqrt(ls) * @sqrt(rs)), try cosineSimilarity(&a, &b));
}

test "isValidVector rejects non-finite components and an overflowing norm (S2-T13)" {
    try std.testing.expect(isValidVector(&.{}));
    try std.testing.expect(isValidVector(&.{ 0, 0 }));
    try std.testing.expect(isValidVector(&.{ 1.8e19, 0 }));
    try std.testing.expect(!isValidVector(&.{ 2e19, 0 }));
    try std.testing.expect(!isValidVector(&.{ std.math.floatMax(f32), 1 }));
    try std.testing.expect(!isValidVector(&.{ 1, std.math.nan(f32) }));
    try std.testing.expect(!isValidVector(&.{ std.math.inf(f32), 1 }));
    try std.testing.expect(!isValidVector(&.{-std.math.inf(f32)}));
}

test "reciprocal rank prefers earlier results and ignores absence" {
    const first = reciprocalRankContribution(1, 60);
    const tenth = reciprocalRankContribution(10, 60);
    try std.testing.expect(first > tenth);
    try std.testing.expectEqual(@as(f32, 0), reciprocalRankContribution(null, 60));
}

test "global corpus statistics reproduce bm25Contribution; a provider overrides frequency (S3-T2)" {
    const statistics = CorpusStatistics.global(100, 10);
    try std.testing.expectEqual(bm25Contribution(2, 12, 10, 7, 100, .{}), statistics.contribution(2, 12, 3, 7, .{}));
    const Provider = struct {
        fn halve(_: ?*const anyopaque, _: usize, global_frequency: u32) u32 {
            return global_frequency / 2;
        }
    };
    var scoped = statistics;
    scoped.document_frequency_fn = Provider.halve;
    try std.testing.expectEqual(bm25Contribution(2, 12, 10, 3, 100, .{}), scoped.contribution(2, 12, 3, 7, .{}));
}

test "S6-T90: a prepared contribution has bm25Contribution's bits" {
    var prng = std.Random.DefaultPrng.init(0x56_90);
    const random = prng.random();
    for (0..1_100_000) |n| {
        var count: u32 = 1 + random.uintLessThan(u32, 3_000_000);
        var df: u32 = random.uintLessThan(u32, count + 1);
        var average: f32 = 1 + random.float(f32) * 600;
        var parameters = Bm25Parameters{ .k1 = random.float(f32) * 3, .b = random.float(f32) };
        var tf: u32 = 1 + random.uintLessThan(u32, 40);
        const length: u32 = random.uintLessThan(u32, 4000);
        // The corners, forced in one draw of ten.
        if (n % 10 == 0) switch ((n / 10) % 7) {
            0 => count = 0,
            1 => average = 0,
            2 => parameters.b = 0,
            3 => parameters.b = 1,
            4 => parameters.k1 = 0,
            5 => tf = count,
            else => {
                df = count;
                tf = 0;
            },
        };
        const shared = Bm25Shared.init(average, count, parameters);
        const prepared = shared.contribution(rarity(df, count), @floatFromInt(tf), @floatFromInt(length));
        const plain = bm25Contribution(@floatFromInt(tf), @floatFromInt(length), average, df, count, parameters);
        try std.testing.expectEqual(@as(u32, @bitCast(plain)), @as(u32, @bitCast(prepared)));
    }
}
