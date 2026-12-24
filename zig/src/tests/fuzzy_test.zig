//! S5-T3: `fuzzy-v1` (`fuzzy.zig`, `docs/fuzzy-v1.md`): the bounded OSA,
//! the trigger, the scan (range, order, cut, title-only candidates,
//! privacy, the path prefix), the group scoring, and the
//! `query_term_expanded` warnings of the `ss_query` report.
const std = @import("std");
const abi = @import("interfaces").abi;
const analyzer_v2 = @import("core").analyzer_v2;
const engine_module = @import("core").engine;
const filename_field = @import("core").filename_field;
const fuzzy = @import("core").fuzzy;
const hybrid = @import("core").hybrid;
const lexical_build = @import("core").lexical_build;
const manifest = @import("core").manifest;
const postings = @import("core").postings;
const title_field = @import("core").title_field;

const golden_path = "../fixtures/fuzzy-golden.json";

// ---------------------------------------------------------------- OSA

/// The full optimal-string-alignment table on code points.
fn fullOsa(a: []const u8, b: []const u8) !usize {
    const allocator = std.testing.allocator;
    var ca = std.ArrayList(u21).empty;
    defer ca.deinit(allocator);
    var cb = std.ArrayList(u21).empty;
    defer cb.deinit(allocator);
    var it = (try std.unicode.Utf8View.init(a)).iterator();
    while (it.nextCodepoint()) |c| try ca.append(allocator, c);
    it = (try std.unicode.Utf8View.init(b)).iterator();
    while (it.nextCodepoint()) |c| try cb.append(allocator, c);
    const w = cb.items.len + 1;
    const d = try allocator.alloc(usize, (ca.items.len + 1) * w);
    defer allocator.free(d);
    for (0..ca.items.len + 1) |i| d[i * w] = i;
    for (0..w) |j| d[j] = j;
    for (1..ca.items.len + 1) |i| for (1..w) |j| {
        const x = ca.items;
        const y = cb.items;
        const cost: usize = @intFromBool(x[i - 1] != y[j - 1]);
        var v = @min(@min(d[(i - 1) * w + j] + 1, d[i * w + j - 1] + 1), d[(i - 1) * w + j - 1] + cost);
        if (i > 1 and j > 1 and x[i - 1] == y[j - 2] and x[i - 2] == y[j - 1]) v = @min(v, d[(i - 2) * w + j - 2] + 1);
        d[i * w + j] = v;
    };
    return d[ca.items.len * w + cb.items.len];
}

fn expectBanded(a: []const u8, b: []const u8) !void {
    const full = try fullOsa(a, b);
    for ([_]u8{ 1, 2 }) |k| {
        const banded = try fuzzy.distanceWithin(std.testing.allocator, a, b, k);
        const expected: ?u8 = if (full <= k) @intCast(full) else null;
        try std.testing.expectEqual(expected, banded);
    }
}

test "OSA: the banded table with its early exit equals the full table" {
    const pairs = [_][2][]const u8{
        .{ "tournamnet", "tournament" }, // a swap
        .{ "choclate", "chocolate" }, // a deletion
        .{ "sandwitches", "sandwiches" }, // an insertion
        .{ "mikroscope", "microscope" }, // a substitution
        .{ "brekfest", "breakfast" }, // two edits
        .{ "acb", "abcx" }, // a swap plus an insertion
        .{ "abdc", "bacd" }, // two swaps
        .{ "ca", "abc" }, // OSA 3: no substring is edited twice
        .{ "fruhling", "frühling" }, // an accented pair, on code points
        .{ "pâté", "pate" },
        .{ "பாடல்", "பால்" }, // Tamil: never reached (not Latin), still exact
        .{ "same", "same" },
        .{ "", "ab" },
    };
    for (pairs) |p| try expectBanded(p[0], p[1]);
    try std.testing.expectEqual(@as(?u8, 1), try fuzzy.distanceWithin(std.testing.allocator, "tournamnet", "tournament", 2));
    try std.testing.expectEqual(@as(usize, 3), try fullOsa("ca", "abc"));
    try std.testing.expectEqual(@as(?u8, null), try fuzzy.distanceWithin(std.testing.allocator, "ca", "abc", 2));
    try std.testing.expectEqual(@as(?u8, 1), try fuzzy.distanceWithin(std.testing.allocator, "fruhling", "frühling", 1));

    // 3,000 random pairs over a small alphabet with multi-byte letters.
    const alphabet = [_][]const u8{ "a", "b", "c", "d", "é", "ß" };
    var prng = std.Random.DefaultPrng.init(0x5e53);
    const random = prng.random();
    var buffers: [2][64]u8 = undefined;
    for (0..3000) |_| {
        var words: [2][]const u8 = undefined;
        for (&words, &buffers) |*word, *buffer| {
            var len: usize = 0;
            for (0..random.uintLessThan(usize, 9)) |_| {
                const letter = alphabet[random.uintLessThan(usize, alphabet.len)];
                @memcpy(buffer[len .. len + letter.len], letter);
                len += letter.len;
            }
            word.* = buffer[0..len];
        }
        try expectBanded(words[0], words[1]);
    }
}

// ------------------------------------------------------------- a corpus

const roots = [_]manifest.RootEntry{.{ .root_id = "r-home", .label = "home", .kind = "local", .retain_source = true }};

const docs = [_]hybrid.Document{
    .{ .id = "a1", .text = "the dinosaur museum trip", .path = "r-home/school/trip.md", .start_line = 1, .end_line = 1 },
    .{ .id = "a2", .text = "dinosaur bones and fossils", .path = "r-home/school/fossils.md", .start_line = 1, .end_line = 1 },
    .{ .id = "a3", .text = "a dinosaurs poster", .path = "r-home/home/poster.md", .start_line = 1, .end_line = 1 },
    .{ .id = "h1", .text = "secret notes", .path = "r-home/private/notes.md", .start_line = 1, .end_line = 1, .required_labels = "private" },
    .{ .id = "c1", .text = "école lunch menu", .path = "r-home/school/lunch.md", .start_line = 1, .end_line = 1 },
    .{ .id = "b1", .text = "baker baked", .path = "r-home/kitchen/one.md", .start_line = 1, .end_line = 1 },
    .{ .id = "b2", .text = "baker bakel", .path = "r-home/kitchen/two.md", .start_line = 1, .end_line = 1 },
    .{ .id = "b3", .text = "baker bakes", .path = "r-home/kitchen/three.md", .start_line = 1, .end_line = 1 },
    .{ .id = "e1", .text = "heath walk", .path = "r-home/walks/heath.md", .start_line = 1, .end_line = 1 },
    .{ .id = "e2", .text = "a heath again", .path = "r-home/walks/again.md", .start_line = 1, .end_line = 1 },
    .{ .id = "t1", .text = "appointment at nine", .path = "r-home/health/doctor-visits.md", .start_line = 1, .end_line = 1 },
    .{ .id = "t2", .text = "rotor blades", .path = "r-home/private/helicopter-plans.md", .start_line = 1, .end_line = 1, .required_labels = "private" },
    .{ .id = "n1", .text = "naive tamil பழங்கள் café", .path = "r-home/notes/misc.md", .start_line = 1, .end_line = 1 },
};

const Corpus = struct {
    engine: engine_module.Engine,
    field: title_field.Field,
};

fn makeCorpus(a: std.mem.Allocator, documents: []const hybrid.Document) !Corpus {
    const token_lists = try a.alloc([][]const u8, documents.len);
    for (documents, token_lists) |doc, *tokens_out| tokens_out.* = try analyzer_v2.tokenize(a, doc.text);
    const index = try lexical_build.build(a, documents, token_lists);
    const derived = try title_field.derive(a, a, documents, &roots);
    return .{
        .engine = .{ .generation = 1, .analyzer_id = analyzer_v2.analyzer_id, .embedding_model_id = "", .vector_dimensions = 0, .documents = documents, .lexical_index = index, .roots = &roots },
        .field = derived.field,
    };
}

/// The same corpus with its dictionary sorted bytewise (as HYBLEX02 is).
fn sortedCorpus(a: std.mem.Allocator, documents: []const hybrid.Document) !Corpus {
    var corpus = try makeCorpus(a, documents);
    const terms = try a.dupe(postings.TermEntry, corpus.engine.lexical_index.terms);
    std.mem.sort(postings.TermEntry, terms, {}, struct {
        fn less(_: void, x: postings.TermEntry, y: postings.TermEntry) bool {
            return std.mem.order(u8, x.term, y.term) == .lt;
        }
    }.less);
    corpus.engine.lexical_index.terms = terms;
    corpus.engine.lexical_index.sorted_terms = true;
    return corpus;
}

fn context(corpus: *const Corpus, options: hybrid.SearchOptions) fuzzy.Context {
    return .{ .index = corpus.engine.lexical_index, .documents = corpus.engine.documents, .title = &corpus.field, .options = options };
}

fn expectMembers(a: std.mem.Allocator, ctx: fuzzy.Context, typed: []const u8, expected: []const []const u8) !void {
    const members = (try fuzzy.scan(a, ctx, typed)).members;
    if (members.len != expected.len) {
        std.debug.print("{s}: got", .{typed});
        for (members) |m| std.debug.print(" {s}({d},{d})", .{ m.term, m.distance, m.key_df });
        std.debug.print("\n", .{});
    }
    try std.testing.expectEqual(expected.len, members.len);
    for (members, expected) |m, e| try std.testing.expectEqualStrings(e, m.term);
}

// ------------------------------------------------------------ the trigger

test "trigger: 5 code points and Latin script; never below, never Tamil or mixed" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const corpus = try sortedCorpus(arena.allocator(), &docs);
    const ctx = context(&corpus, .{});
    try std.testing.expect(!(try ctx.triggers("dino"))); // 4 code points
    try std.testing.expect((try ctx.triggers("dinox"))); // 5
    try std.testing.expect((try ctx.triggers("fruhling")));
    try std.testing.expect((try ctx.triggers("naïve"))); // accented Latin, df 0
    try std.testing.expect(!(try ctx.triggers("naive"))); // held
    try std.testing.expect(!(try ctx.triggers("பழங்கல்"))); // Tamil
    try std.testing.expect(!(try ctx.triggers("caféபழ"))); // mixed script
    try std.testing.expect(!(try ctx.triggers("dinosaur"))); // held in scope
}

test "trigger: a term held only outside the scope triggers; a visible title guards, a hidden one does not" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const corpus = try sortedCorpus(arena.allocator(), &docs);
    // `bones` is only under school/ (and in no file's name): outside the
    // prefix it is unmatched. `fossils` is also a visible file's name, so
    // the title guard (roots and labels, no prefix) holds it.
    try std.testing.expect(!(try context(&corpus, .{}).triggers("bones")));
    try std.testing.expect((try context(&corpus, .{ .path_prefix = "r-home/home/" }).triggers("bones")));
    try std.testing.expect(!(try context(&corpus, .{ .path_prefix = "r-home/home/" }).triggers("fossils")));
    // `health` is only a visible file's folder name: the title guard holds.
    try std.testing.expect(!(try context(&corpus, .{}).triggers("health")));
    // `helicopter` is only in a label-hidden file's name: it triggers
    // without the label, and is guarded with it.
    try std.testing.expect((try context(&corpus, .{}).triggers("helicopter")));
    try std.testing.expect(!(try context(&corpus, .{ .principal_labels = &.{"private"} }).triggers("helicopter")));
}

// --------------------------------------------------------------- the scan

test "scan: the first-letter range, the order (distance, key df, bytes) and N = 3" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    for ([_]bool{ true, false }) |sorted| {
        const corpus = if (sorted) try sortedCorpus(a, &docs) else try makeCorpus(a, &docs);
        const ctx = context(&corpus, .{});
        // dinosaur (1, df 2) before dinosaurs (2, df 1).
        try expectMembers(a, ctx, "dinosuar", &.{ "dinosaur", "dinosaurs" });
        // A multi-byte first code point: é... reaches école; e... does not.
        try expectMembers(a, ctx, "écolz", &.{"école"});
        try expectMembers(a, ctx, "ecolz", &.{});
        // baker (df 3) first, then df 1 by bytes: baked, bakel; bakes is cut.
        try expectMembers(a, ctx, "bakex", &.{ "baker", "baked", "bakel" });
        const members = (try fuzzy.scan(a, ctx, "bakex")).members;
        try std.testing.expectEqual(@as(u32, 3), members[0].key_df);
        for (members) |m| try std.testing.expectEqual(@as(f32, 1.0), m.weight);
        // Distance 2 weighs 0.5.
        const two = (try fuzzy.scan(a, ctx, "dinosuar")).members;
        try std.testing.expectEqual(@as(f32, 0.5), two[1].weight);
    }
}

const opening_docs = [_]hybrid.Document{
    .{ .id = "o1", .text = "roast chicken on tuesday", .path = "r-home/home/lunch.md", .start_line = 1, .end_line = 1 },
    .{ .id = "o2", .text = "the purple scooter", .path = "r-home/home/jobs.md", .start_line = 1, .end_line = 1 },
    .{ .id = "o3", .text = "the plumber comes monday", .path = "r-home/home/pipes.md", .start_line = 1, .end_line = 1 },
    .{ .id = "o4", .text = "crumble with custard", .path = "r-home/home/food.md", .start_line = 1, .end_line = 1 },
    .{ .id = "o5", .text = "the heating system", .path = "r-home/home/heat.md", .start_line = 1, .end_line = 1 },
    .{ .id = "o6", .text = "my sisters", .path = "r-home/home/family.md", .start_line = 1, .end_line = 1 },
};

test "fuzzy-v1 kept (S5-T8 re-ruling): a second-letter typo of a short word reaches the word; a first-letter typo reaches nothing" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    for ([_]bool{ true, false }) |sorted| {
        const corpus = if (sorted) try sortedCorpus(a, &opening_docs) else try makeCorpus(a, &opening_docs);
        const ctx = context(&corpus, .{});
        // J2's misspelling-opening rows: two edits, the second letter wrong.
        try expectMembers(a, ctx, "cikken", &.{"chicken"});
        try expectMembers(a, ctx, "skootur", &.{"scooter"});
        try expectMembers(a, ctx, "pulmer", &.{"plumber"});
        // The distance-2 word of another two-letter opening stays beside the near one.
        try expectMembers(a, ctx, "sistems", &.{ "sisters", "system" });
        // A first-letter typo: no candidate shares its first code point.
        try expectMembers(a, ctx, "kustad", &.{});
    }
}

test "scan: a title-only candidate at key df 1, after a body word at a higher df" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    const corpus = try sortedCorpus(a, &docs);
    const members = (try fuzzy.scan(a, context(&corpus, .{}), "helth")).members;
    try std.testing.expectEqual(@as(usize, 2), members.len);
    try std.testing.expectEqualStrings("heath", members[0].term);
    try std.testing.expectEqual(@as(u32, 2), members[0].key_df);
    try std.testing.expect(members[0].body != null);
    try std.testing.expectEqualStrings("health", members[1].term);
    try std.testing.expectEqual(@as(u32, 1), members[1].key_df);
    try std.testing.expect(members[1].body == null);
}

test "scan privacy: a word held only by a label-hidden chunk or file is neither used nor reported" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    const corpus = try sortedCorpus(a, &docs);
    try expectMembers(a, context(&corpus, .{}), "secrat", &.{});
    try expectMembers(a, context(&corpus, .{ .principal_labels = &.{"private"} }), "secrat", &.{"secret"});
    // A hidden file's name is no candidate either.
    try expectMembers(a, context(&corpus, .{}), "helicoptr", &.{});
    try expectMembers(a, context(&corpus, .{ .principal_labels = &.{"private"} }), "helicoptr", &.{"helicopter"});
    // And no group, no warning, no hit through the engine.
    const out = try a.alloc(hybrid.Result, docs.len);
    var trace = hybrid.Trace{ .allocator = a, .io = std.testing.io };
    const results = try corpus.engine.queryTraced(a, "secrat", &.{}, out, .{ .retrieval_mode = .lexical, .title = &corpus.field }, &trace);
    try std.testing.expectEqual(@as(usize, 0), results.len);
    try std.testing.expectEqual(@as(usize, 0), trace.expanded.items.len);
    try std.testing.expectEqual(@as(usize, 1), trace.unmatched.items.len);
}

test "privacy through the engine: the order's key df counts only the chunks the caller can see" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    // Visible: baker, baked, bakel and bakes once each. Hidden: bakes three
    // times more. Counted over what the caller sees the four tie at df 1 and
    // bytes keep baked, bakel, baker; counted over the whole index bakes
    // (df 4) would lead, and its rank would tell of the hidden files.
    const hidden = [_]hybrid.Document{
        .{ .id = "v1", .text = "baker", .path = "r-home/v/one.md", .start_line = 1, .end_line = 1 },
        .{ .id = "v2", .text = "baked", .path = "r-home/v/two.md", .start_line = 1, .end_line = 1 },
        .{ .id = "v3", .text = "bakel", .path = "r-home/v/three.md", .start_line = 1, .end_line = 1 },
        .{ .id = "v4", .text = "bakes", .path = "r-home/v/four.md", .start_line = 1, .end_line = 1 },
        .{ .id = "h1", .text = "bakes", .path = "r-home/h/one.md", .start_line = 1, .end_line = 1, .required_labels = "private" },
        .{ .id = "h2", .text = "bakes", .path = "r-home/h/two.md", .start_line = 1, .end_line = 1, .required_labels = "private" },
        .{ .id = "h3", .text = "bakes", .path = "r-home/h/three.md", .start_line = 1, .end_line = 1, .required_labels = "private" },
    };
    const corpus = try sortedCorpus(a, &hidden);
    const expect = struct {
        fn order(engine: engine_module.Engine, allocator: std.mem.Allocator, options: hybrid.SearchOptions, want: []const []const u8) !void {
            var trace = hybrid.Trace{ .allocator = allocator, .io = std.testing.io };
            _ = try engine.queryTraced(allocator, "bakex", &.{}, try allocator.alloc(hybrid.Result, 8), options, &trace);
            try std.testing.expectEqual(@as(usize, 1), trace.expanded.items.len);
            const got = trace.expanded.items[0].expansions;
            try std.testing.expectEqual(want.len, got.len);
            for (want, got) |w, g| try std.testing.expectEqualStrings(w, g);
        }
    };
    try expect.order(corpus.engine, a, .{ .retrieval_mode = .lexical }, &.{ "baked", "bakel", "baker" });
    try expect.order(corpus.engine, a, .{ .retrieval_mode = .lexical, .principal_labels = &.{"private"} }, &.{ "bakes", "baked", "bakel" });
}

test "scan under a path prefix: the key df is the scope's, the candidate must be held under the prefix" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    // baker is held by 4 chunks, one of them under kitchen/b/; bakes, baked
    // and bakel by 2 each, all under it. The whole-scope df keeps baker
    // first (4) and cuts bakes by bytes; a prefix-narrowed df would put
    // baker last (1) and cut it.
    const prefixed = [_]hybrid.Document{
        .{ .id = "p1", .text = "baker", .path = "r-home/kitchen/a/one.md", .start_line = 1, .end_line = 1 },
        .{ .id = "p2", .text = "baker", .path = "r-home/kitchen/a/two.md", .start_line = 1, .end_line = 1 },
        .{ .id = "p3", .text = "baker", .path = "r-home/kitchen/a/three.md", .start_line = 1, .end_line = 1 },
        .{ .id = "q1", .text = "baker bakes baked bakel", .path = "r-home/kitchen/b/one.md", .start_line = 1, .end_line = 1 },
        .{ .id = "q2", .text = "bakes baked bakel", .path = "r-home/kitchen/b/two.md", .start_line = 1, .end_line = 1 },
        .{ .id = "q3", .text = "bakery only", .path = "r-home/kitchen/a/four.md", .start_line = 1, .end_line = 1 },
    };
    const corpus = try sortedCorpus(a, &prefixed);
    const options = hybrid.SearchOptions{ .path_prefix = "r-home/kitchen/b/" };
    try expectMembers(a, context(&corpus, options), "bakex", &.{ "baker", "baked", "bakel" });
    // A word held only outside the prefix is no candidate there.
    try expectMembers(a, context(&corpus, .{}), "bakeryy", &.{ "bakery", "baker" });
    try expectMembers(a, context(&corpus, options), "bakeryy", &.{"baker"});
}

// ---------------------------------------------------------- the scoring

test "group scoring: the best member per chunk at one df, never the sum; no group ranks as before" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    const corpus = try sortedCorpus(a, &docs);
    const out = try a.alloc(hybrid.Result, docs.len);
    // bakex: baker, baked, bakel at df_g 3 (baker's). b1 holds baker and
    // baked: one member counts, so its score equals b3's (baker alone).
    const results = try corpus.engine.queryTokenized(a, "bakex", &.{}, out, .{ .retrieval_mode = .lexical });
    try std.testing.expectEqual(@as(usize, 3), results.len);
    var by_id = std.StringHashMap(f32).init(a);
    for (results) |r| try by_id.put(r.document_id, r.lexical_score);
    try std.testing.expectEqual(by_id.get("b1").?, by_id.get("b3").?);
    try std.testing.expectEqual(by_id.get("b2").?, by_id.get("b3").?);
    // The one plain term "baker" scores each chunk as the group does
    // (weight 1, the same df 3).
    const plain = try corpus.engine.queryTokenized(a, "baker", &.{}, try a.alloc(hybrid.Result, docs.len), .{ .retrieval_mode = .lexical });
    try std.testing.expectEqual(plain[0].lexical_score, by_id.get("b1").?);
    // fuzzy off: nothing found, as before S5-T3.
    try std.testing.expectEqual(@as(usize, 0), (try corpus.engine.queryTokenized(a, "bakex", &.{}, out, .{ .retrieval_mode = .lexical, .fuzzy = false })).len);
    // A query with no triggering term is identical with fuzzy on and off.
    for ([_][]const u8{ "dinosaur museum", "baker heath", "the a of" }) |q| {
        const on = try corpus.engine.queryTokenized(a, q, &.{}, try a.alloc(hybrid.Result, docs.len), .{ .retrieval_mode = .lexical, .title = &corpus.field });
        const off = try corpus.engine.queryTokenized(a, q, &.{}, try a.alloc(hybrid.Result, docs.len), .{ .retrieval_mode = .lexical, .title = &corpus.field, .fuzzy = false });
        try std.testing.expectEqual(off.len, on.len);
        for (on, off) |x, y| {
            try std.testing.expectEqualStrings(y.document_id, x.document_id);
            try std.testing.expectEqual(y.lexical_score, x.lexical_score);
            try std.testing.expectEqual(y.fused_score, x.fused_score);
        }
    }
}

test "group scoring: a distance-2 member weighs half; a title-only member scores in the title part" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    const corpus = try sortedCorpus(a, &docs);
    const out = try a.alloc(hybrid.Result, docs.len);
    // helth: heath (body) and health (the title of doctor-visits.md).
    const results = try corpus.engine.queryTokenized(a, "helth", &.{}, out, .{ .retrieval_mode = .lexical, .title = &corpus.field });
    var title_hit = false;
    for (results) |r| if (std.mem.eql(u8, r.document_id, "t1")) {
        title_hit = true;
        try std.testing.expect(r.title_score != null and r.title_score.? > 0);
    };
    try std.testing.expect(title_hit);
    try std.testing.expect(results.len == 3);
}

test "both: the body scoring and the title part share the groups; the filename channel is not expanded" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    var corpus = try sortedCorpus(a, &docs);
    const built = try filename_field.build(a, &docs, analyzer_v2.analyzer_id);
    const decoded = try filename_field.decode(a, &docs, corpus.engine.lexical_index, built.catalog, built.lexical);
    corpus.engine.filename_index_enabled = true;
    corpus.engine.filename_decoded = decoded;
    const options = hybrid.SearchOptions{ .top_k = 10, .candidate_k = 10, .retrieval_mode = .lexical, .title = &corpus.field };
    const hits = try corpus.engine.queryFields(a, "helth", .both, options);
    try std.testing.expectEqual(@as(usize, 3), hits.len);
    for (hits) |hit| try std.testing.expect(hit.filename_score == 0 and hit.filename_rank == null);
    const doctor = for (hits) |hit| {
        if (std.mem.eql(u8, docs[hit.document_index].id, "t1")) break hit;
    } else return error.TestUnexpectedResult;
    try std.testing.expect(doctor.title_score != null and doctor.body_score == 0);
    // The filename field alone is never expanded.
    try std.testing.expectEqual(@as(usize, 0), (try corpus.engine.queryFields(a, "helth", .filename, options)).len);
    // fuzzy off: only nothing.
    var off = options;
    off.fuzzy = false;
    try std.testing.expectEqual(@as(usize, 0), (try corpus.engine.queryFields(a, "helth", .both, off)).len);
}

// ------------------------------------------------------------ the report

const v2_docs =
    \\{"format_version":1,"generation":1,"analyzer_id":"analyzer-v2","embedding_model_id":"none","documents":[
    \\{"id":"a","path":"public/a.md","start_line":1,"end_line":1,"text":"the dinosaur museum","vector":[],"required_labels":[]},
    \\{"id":"b","path":"public/b.md","start_line":1,"end_line":1,"text":"dinosaurs and tournament","vector":[],"required_labels":[]},
    \\{"id":"c","path":"public/c.md","start_line":1,"end_line":1,"text":"secret plan","vector":[],"required_labels":["tenant:acme"]}
    \\]}
;

const Fixture = struct {
    tmp: std.testing.TmpDir,
    path_z: [:0]u8,
    handle: *abi.Handle,

    fn open(json: []const u8) !Fixture {
        var tmp = std.testing.tmpDir(.{ .iterate = true });
        errdefer tmp.cleanup();
        const path_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}", .{tmp.sub_path}, 0);
        errdefer std.testing.allocator.free(path_z);
        try std.testing.expectEqual(@as(i64, 1), abi.ss_import_json(path_z, json.ptr, json.len));
        const handle = abi.ss_open(path_z) orelse return error.OpenFailed;
        return .{ .tmp = tmp, .path_z = path_z, .handle = handle };
    }

    fn close(fixture: *Fixture) void {
        abi.ss_close(fixture.handle);
        std.testing.allocator.free(fixture.path_z);
        fixture.tmp.cleanup();
    }

    fn run(fixture: Fixture, text: [:0]const u8, options: [:0]const u8) !std.json.Parsed(std.json.Value) {
        const out = abi.ss_query(fixture.handle, text.ptr, null, 0, 5, options.ptr) orelse return error.QueryFailed;
        defer abi.ss_free(out);
        return std.json.parseFromSlice(std.json.Value, std.testing.allocator, std.mem.span(out), .{});
    }
};

test "warnings: query_term_unmatched kept, followed by query_term_expanded with its expansions, in query order" {
    var fixture = try Fixture.open(v2_docs);
    defer fixture.close();
    var report = try fixture.run("tournamnet dino dinosuar", "{\"retrieval_mode\":\"lexical\"}");
    defer report.deinit();
    const warnings = report.value.object.get("warnings").?.array.items;
    const expected = [_][2][]const u8{
        .{ "query_term_unmatched", "tournamnet" },
        .{ "query_term_expanded", "tournamnet" },
        .{ "query_term_unmatched", "dino" },
        .{ "query_term_unmatched", "dinosuar" },
        .{ "query_term_expanded", "dinosuar" },
    };
    try std.testing.expectEqual(expected.len, warnings.len);
    for (expected, warnings) |e, w| {
        try std.testing.expectEqualStrings(e[0], w.object.get("code").?.string);
        try std.testing.expectEqualStrings(e[1], w.object.get("term").?.string);
    }
    const expansions = warnings[4].object.get("expansions").?.array.items;
    try std.testing.expectEqual(@as(usize, 2), expansions.len);
    try std.testing.expectEqualStrings("dinosaur", expansions[0].string);
    try std.testing.expectEqualStrings("dinosaurs", expansions[1].string);
    try std.testing.expectEqualStrings("also searched: dinosaur, dinosaurs", warnings[4].object.get("message").?.string);
    try std.testing.expect(report.value.object.get("results").?.array.items.len == 2);
    // Contract 2.4.0: the policy id sits beside title_policy_id.
    try std.testing.expectEqualStrings(fuzzy.policy_id, report.value.object.get("retrieval").?.object.get("fuzzy_policy_id").?.string);
    var vector = try fixture.run("dinosuar", "{\"retrieval_mode\":\"vector\"}");
    defer vector.deinit();
    try std.testing.expect(vector.value.object.get("retrieval").?.object.get("fuzzy_policy_id") == null);
}

test "warnings: a word held only by a hidden chunk is never named as an expansion" {
    var fixture = try Fixture.open(v2_docs);
    defer fixture.close();
    var hidden = try fixture.run("secrat", "{\"retrieval_mode\":\"lexical\"}");
    defer hidden.deinit();
    const warnings = hidden.value.object.get("warnings").?.array.items;
    try std.testing.expectEqual(@as(usize, 1), warnings.len);
    try std.testing.expectEqualStrings("query_term_unmatched", warnings[0].object.get("code").?.string);
    try std.testing.expectEqual(@as(usize, 0), hidden.value.object.get("results").?.array.items.len);
    var labelled = try fixture.run("secrat", "{\"retrieval_mode\":\"lexical\",\"principal_labels\":[\"tenant:acme\"]}");
    defer labelled.deinit();
    try std.testing.expectEqual(@as(usize, 2), labelled.value.object.get("warnings").?.array.items.len);
    try std.testing.expectEqual(@as(usize, 1), labelled.value.object.get("results").?.array.items.len);
}

// ------------------------------------------------------------ the golden

fn jsonFloat(value: std.json.Value) !f64 {
    return switch (value) {
        .float => |f| f,
        .integer => |n| @floatFromInt(n),
        else => error.TestUnexpectedResult,
    };
}

fn near(got: f64, want: f64) bool {
    return @abs(got - want) <= 1e-4 * @max(1.0, @abs(want));
}

test "the expansions and the lexical and title scores match the Python reference's golden" {
    const io = std.testing.io;
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const bytes = std.Io.Dir.cwd().readFileAlloc(io, golden_path, a, .unlimited) catch |err| switch (err) {
        error.FileNotFound => {
            std.debug.print("skipping: {s} not found (run scripts/gen_fuzzy_golden.py)\n", .{golden_path});
            return;
        },
        else => return err,
    };
    const golden = try std.json.parseFromSliceLeaky(std.json.Value, a, bytes, .{});
    try std.testing.expectEqualStrings(fuzzy.policy_id, golden.object.get("policy_id").?.string);
    var golden_roots = std.ArrayList(manifest.RootEntry).empty;
    for (golden.object.get("roots").?.array.items) |root| try golden_roots.append(a, .{ .root_id = root.string, .label = root.string, .kind = "host", .retain_source = true });
    // The reference's own term counts: the two analyzers' folding difference
    // (ß) never reaches the comparison.
    const golden_chunks = golden.object.get("chunks").?.array.items;
    const documents = try a.alloc(hybrid.Document, golden_chunks.len);
    const token_lists = try a.alloc([][]const u8, golden_chunks.len);
    for (golden_chunks, documents, token_lists) |chunk, *document, *tokens| {
        document.* = .{
            .id = chunk.object.get("id").?.string,
            .text = "",
            .path = chunk.object.get("path").?.string,
            .start_line = @intCast(chunk.object.get("start_line").?.integer),
            .end_line = @intCast(chunk.object.get("end_line").?.integer),
        };
        var list = std.ArrayList([]const u8).empty;
        var it = chunk.object.get("terms").?.object.iterator();
        while (it.next()) |entry| for (0..@intCast(entry.value_ptr.integer)) |_| try list.append(a, entry.key_ptr.*);
        tokens.* = list.items;
    }
    var index = try lexical_build.build(a, documents, token_lists);
    const terms = try a.dupe(postings.TermEntry, index.terms);
    std.mem.sort(postings.TermEntry, terms, {}, struct {
        fn less(_: void, x: postings.TermEntry, y: postings.TermEntry) bool {
            return std.mem.order(u8, x.term, y.term) == .lt;
        }
    }.less);
    index.terms = terms;
    index.sorted_terms = true;
    const derived = try title_field.derive(a, a, documents, golden_roots.items);
    const engine = engine_module.Engine{ .generation = 1, .analyzer_id = analyzer_v2.analyzer_id, .embedding_model_id = "", .vector_dimensions = 0, .documents = documents, .lexical_index = index, .roots = golden_roots.items };

    var compared: usize = 0;
    var expanded_queries: usize = 0;
    var planted: usize = 0;
    for (golden.object.get("queries").?.array.items) |q| {
        const query = q.object.get("query").?.string;
        if (!std.mem.eql(u8, q.object.get("kind").?.string, "j2")) planted += 1;
        const out = try a.alloc(hybrid.Result, documents.len);
        var trace = hybrid.Trace{ .allocator = a, .io = io };
        // S5-T4: the golden is fuzzy-v1's alone (fold-groups-v1 off, as the
        // reference that wrote it).
        const results = try engine.queryTraced(a, query, &.{}, out, .{ .top_k = documents.len, .candidate_k = documents.len, .retrieval_mode = .lexical, .title = &derived.field, .fold = false }, &trace);
        // The expansions, exactly, in query order against the golden's map.
        const want_expansions = q.object.get("expansions").?.object;
        if (want_expansions.count() != trace.expanded.items.len) {
            std.debug.print("query {s}: zig expanded {d} terms, python {d}\n", .{ query, trace.expanded.items.len, want_expansions.count() });
            return error.TestExpectedEqual;
        }
        for (trace.expanded.items) |expanded| {
            const want = (want_expansions.get(expanded.term) orelse {
                std.debug.print("query {s}: zig expanded {s}, python did not\n", .{ query, expanded.term });
                return error.TestUnexpectedResult;
            }).array.items;
            try std.testing.expectEqual(want.len, expanded.expansions.len);
            for (want, expanded.expansions) |w, g| try std.testing.expectEqualStrings(w.string, g);
        }
        if (want_expansions.count() > 0) expanded_queries += 1;
        // Every chunk with a positive lexical score, its score and its part.
        const want_chunks = q.object.get("chunks").?.array.items;
        var positive: usize = 0;
        for (results) |r| {
            if (r.lexical_score > 0) positive += 1;
        }
        if (positive != want_chunks.len) {
            std.debug.print("query {s}: zig scored {d} chunks, python {d}\n", .{ query, positive, want_chunks.len });
            return error.TestExpectedEqual;
        }
        for (want_chunks) |chunk| {
            const id = chunk.object.get("id").?.string;
            const got = for (results) |r| {
                if (std.mem.eql(u8, r.document_id, id)) break r;
            } else {
                std.debug.print("query {s}: chunk {s} missing in zig\n", .{ query, id });
                return error.TestUnexpectedResult;
            };
            const want_lexical = try jsonFloat(chunk.object.get("lexical").?);
            if (!near(got.lexical_score, want_lexical)) {
                std.debug.print("query {s} chunk {s}: zig {d} python {d}\n", .{ query, id, got.lexical_score, want_lexical });
                return error.TestExpectedEqual;
            }
            switch (chunk.object.get("title").?) {
                .null => try std.testing.expect(got.title_score == null or got.title_score.? == 0),
                else => |value| {
                    const want_title = try jsonFloat(value);
                    if (got.title_score == null or !near(got.title_score.?, want_title)) {
                        std.debug.print("query {s} chunk {s}: zig title {?d} python {d}\n", .{ query, id, got.title_score, want_title });
                        return error.TestExpectedEqual;
                    }
                },
            }
            compared += 1;
        }
    }
    try std.testing.expect(compared > 1000 and expanded_queries > 30 and planted >= 9);
    std.debug.print("S5-T3 fuzzy golden: {d} chunk scores in {d} expanded queries ({d} planted cases) within 1e-4\n", .{ compared, expanded_queries, planted });
}

// ------------------------------------------------- S6-T48: the run skip

const lexical_segment = @import("core").lexical_segment;

/// The members `scan` must give, by the definition: every dictionary term
/// that shares the typed word's first code point, within the distance.
fn bruteMembers(a: std.mem.Allocator, index: postings.Index, typed: []const u8, k: u8) ![]const []const u8 {
    const first = typed[0..try std.unicode.utf8ByteSequenceLength(typed[0])];
    const Found = struct { term: []const u8, distance: u8, df: u32 };
    var found = std.ArrayList(Found).empty;
    for (index.terms) |entry| {
        if (!std.mem.startsWith(u8, entry.term, first)) continue;
        const d = (try fuzzy.distanceWithin(a, typed, entry.term, k)) orelse continue;
        if (d != 0) try found.append(a, .{ .term = entry.term, .distance = d, .df = entry.document_frequency });
    }
    std.mem.sort(Found, found.items, {}, struct {
        fn less(_: void, x: Found, y: Found) bool {
            if (x.distance != y.distance) return x.distance < y.distance;
            if (x.df != y.df) return x.df > y.df;
            return std.mem.order(u8, x.term, y.term) == .lt;
        }
    }.less);
    const out = try a.alloc([]const u8, @min(found.items.len, fuzzy.max_expansions));
    for (out, found.items[0..out.len]) |*to, from| to.* = from.term;
    return out;
}

test "S6-T48: the scan over an encoded dictionary, which skips the runs a prefix rules out, finds what measuring every term finds" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var prng = std.Random.DefaultPrng.init(6);
    const random = prng.random();
    // Few letters, so that many terms are near each other and prefixes are long runs.
    const letters = [_][]const u8{ "a", "b", "c", "d", "é", "ß" };
    var words = std.ArrayList([]const u8).empty;
    for (0..4000) |_| {
        var word = std.ArrayList(u8).empty;
        for (0..3 + random.uintLessThan(usize, 9)) |_| try word.appendSlice(a, letters[random.uintLessThan(usize, if (random.boolean()) 3 else letters.len)]);
        try words.append(a, try word.toOwnedSlice(a));
    }
    const documents = try a.alloc(hybrid.Document, 40);
    const tokens = try a.alloc([][]const u8, documents.len);
    for (documents, tokens, 0..) |*document, *list, i| {
        list.* = try a.alloc([]const u8, 100);
        for (list.*) |*token| token.* = words.items[random.uintLessThan(usize, words.items.len)];
        document.* = .{ .id = try std.fmt.allocPrint(a, "d{d}", .{i}), .text = "", .path = "r-home/x.md", .start_line = 1, .end_line = 1 };
    }
    const built = try lexical_segment.sortedForV3(a, try lexical_build.build(a, documents, tokens));
    const bytes = try lexical_segment.encodeV3Alloc(a, built);
    var no_terms: [0]postings.TermEntry = .{};
    var no_postings: [0]postings.Posting = .{};
    const opened = try lexical_segment.decodeWith(bytes, &no_terms, &no_postings, try a.alloc(u32, documents.len), .{ .encoded = .{ .io = std.testing.io, .allocator = std.testing.allocator } });
    defer opened.dictionary.?.destroy();
    try std.testing.expect(built.terms.len > 64 * 20);
    var with_members: usize = 0;
    for (0..600) |round| {
        var word = std.ArrayList(u8).empty;
        if (round % 3 == 0) {
            for (0..5 + random.uintLessThan(usize, 7)) |_| try word.appendSlice(a, letters[random.uintLessThan(usize, letters.len)]);
        } else {
            // A dictionary word with a letter added or one put in front of its end.
            const base = words.items[random.uintLessThan(usize, words.items.len)];
            try word.appendSlice(a, base);
            if (round % 3 == 1) try word.appendSlice(a, "d") else try word.appendSlice(a, "éa");
        }
        const typed = word.items;
        const k = fuzzy.maxDistance(fuzzy.codePointCount(typed));
        if (k == 0) continue;
        const want = try bruteMembers(a, built, typed, k);
        const got = (try fuzzy.scan(a, .{ .allocator = a, .index = opened, .documents = documents, .options = .{} }, typed)).members;
        try std.testing.expectEqual(want.len, got.len);
        for (want, got) |w, g| try std.testing.expectEqualStrings(w, g.term);
        if (got.len != 0) with_members += 1;
    }
    try std.testing.expect(with_members > 100);
}

test "S6-T48 ruling 31: a mistyped word over terms changed under the handle answers or errs, never ends the process" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var prng = std.Random.DefaultPrng.init(31);
    const random = prng.random();
    const letters = [_][]const u8{ "a", "b", "c", "d", "é" };
    const documents = try a.alloc(hybrid.Document, 4);
    const tokens = try a.alloc([][]const u8, documents.len);
    for (documents, tokens, 0..) |*document, *list, i| {
        list.* = try a.alloc([]const u8, 300);
        for (list.*) |*token| {
            var word = std.ArrayList(u8).empty;
            for (0..3 + random.uintLessThan(usize, 6)) |_| try word.appendSlice(a, letters[random.uintLessThan(usize, letters.len)]);
            token.* = try word.toOwnedSlice(a);
        }
        document.* = .{ .id = try std.fmt.allocPrint(a, "d{d}", .{i}), .text = "", .path = "r-home/x.md", .start_line = 1, .end_line = 1 };
    }
    const built = try lexical_segment.sortedForV3(a, try lexical_build.build(a, documents, tokens));
    const bytes = try lexical_segment.encodeV3Alloc(a, built);
    var no_terms: [0]postings.TermEntry = .{};
    var no_postings: [0]postings.Posting = .{};
    const opened = try lexical_segment.decodeWith(bytes, &no_terms, &no_postings, try a.alloc(u32, documents.len), .{ .encoded = .{ .io = std.testing.io, .allocator = std.testing.allocator } });
    defer opened.dictionary.?.destroy();
    const entries: []u8 = @constCast(opened.dictionary.?.entries);
    const copy = try a.dupe(u8, entries);
    var refused: usize = 0;
    for (0..1500) |_| {
        @memcpy(entries, copy);
        const bad = [_]u8{ 0x80, 0xC3, 0xE0, 0xF0, 0xFF };
        for (0..1 + random.uintLessThan(usize, 8)) |_| entries[random.uintLessThan(usize, entries.len)] = bad[random.uintLessThan(usize, bad.len)];
        var typed = std.ArrayList(u8).empty;
        for (0..6) |_| try typed.appendSlice(a, letters[random.uintLessThan(usize, letters.len)]);
        if (fuzzy.scan(a, .{ .allocator = a, .index = opened, .documents = documents, .options = .{} }, typed.items)) |_| {} else |_| refused += 1;
    }
    @memcpy(entries, copy);
    try std.testing.expect(refused > 100);
}
