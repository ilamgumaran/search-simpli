//! S2-T4 (contract 1.2.0): `warnings`, `request` and the opt-in `profile` in
//! the `ss_query` report. Each warning code has a test that fails when its
//! emission is removed; `report.zig` is the emitter, `engine.queryTraced`
//! the source of the unmatched terms, `hybrid.searchSparseTraced` of the
//! candidate counts.
const std = @import("std");
const abi = @import("interfaces").abi;
const hybrid_module = @import("core").hybrid;
const report_module = @import("operations").report;

const ascii_docs =
    \\{"format_version":1,"generation":1,"analyzer_id":"ascii-alnum-v1","embedding_model_id":"none","documents":[
    \\{"id":"a","path":"public/a.md","start_line":1,"end_line":1,"text":"hybrid retrieval ranks chunks","vector":[],"required_labels":[]},
    \\{"id":"b","path":"public/b.md","start_line":1,"end_line":1,"text":"hybrid search ranks","vector":[],"required_labels":[]},
    \\{"id":"c","path":"private/c.md","start_line":1,"end_line":1,"text":"secret hybrid Zebra","vector":[],"required_labels":[]},
    \\{"id":"d","path":"public/d.md","start_line":1,"end_line":1,"text":"retrieval of things","vector":[],"required_labels":[]},
    \\{"id":"e","path":"public/e.md","start_line":1,"end_line":1,"text":"labelled Quokka","vector":[],"required_labels":["tenant:acme"]}
    \\]}
;

const vector_docs =
    \\{"format_version":1,"generation":1,"analyzer_id":"ascii-alnum-v1","embedding_model_id":"manual-v1","documents":[
    \\{"id":"a","path":"a.md","start_line":1,"end_line":1,"text":"hybrid retrieval","vector":[1,0],"required_labels":[]},
    \\{"id":"b","path":"b.md","start_line":1,"end_line":1,"text":"hybrid search","vector":[0.5,0.5],"required_labels":[]},
    \\{"id":"c","path":"c.md","start_line":1,"end_line":1,"text":"other words","vector":[0,1],"required_labels":[]}
    \\]}
;

const v2_docs =
    \\{"format_version":1,"generation":1,"analyzer_id":"analyzer-v2","embedding_model_id":"none","documents":[
    \\{"id":"t","path":"t.md","start_line":1,"end_line":1,"text":"caf\u00e9 \u0ba4\u0bae\u0bbf\u0bb4\u0bcd \u0bae\u0bca\u0bb4\u0bbf","vector":[],"required_labels":[]}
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

    /// The raw report text (caller frees with `abi.ss_free`).
    fn raw(fixture: Fixture, text: [:0]const u8, vector: []const f32, top_k: usize, options: ?[:0]const u8) ![:0]u8 {
        const out = abi.ss_query(
            fixture.handle,
            text.ptr,
            if (vector.len == 0) null else vector.ptr,
            vector.len,
            top_k,
            if (options) |o| o.ptr else null,
        ) orelse return error.QueryFailed;
        return std.mem.span(out);
    }
};

const Parsed = std.json.Parsed(std.json.Value);

fn parse(text: []const u8) !Parsed {
    return std.json.parseFromSlice(std.json.Value, std.testing.allocator, text, .{});
}

/// How many warnings with `code` (and, when given, `term`) the report holds.
fn countWarnings(report: std.json.Value, code: []const u8, term: ?[]const u8) usize {
    var count: usize = 0;
    for (report.object.get("warnings").?.array.items) |item| {
        if (!std.mem.eql(u8, item.object.get("code").?.string, code)) continue;
        if (term) |wanted| {
            const found = item.object.get("term") orelse continue;
            if (!std.mem.eql(u8, found.string, wanted)) continue;
        }
        count += 1;
    }
    return count;
}

fn run(fixture: Fixture, text: [:0]const u8, vector: []const f32, top_k: usize, options: ?[:0]const u8) !Parsed {
    const out = try fixture.raw(text, vector, top_k, options);
    defer abi.ss_free(out.ptr);
    return parse(out);
}

test "query_term_unmatched names every word that matches no chunk (lexical, hybrid)" {
    var fixture = try Fixture.open(ascii_docs);
    defer fixture.close();

    var lexical = try run(fixture, "Hybrid DINOSAURUS ranks dinosaurus zzz", &.{}, 5, "{\"retrieval_mode\":\"lexical\"}");
    defer lexical.deinit();
    try std.testing.expectEqual(@as(usize, 1), countWarnings(lexical.value, "query_term_unmatched", "dinosaurus"));
    try std.testing.expectEqual(@as(usize, 1), countWarnings(lexical.value, "query_term_unmatched", "zzz"));
    try std.testing.expectEqual(@as(usize, 2), countWarnings(lexical.value, "query_term_unmatched", null));
    try std.testing.expect(lexical.value.object.get("results").?.array.items.len > 0);

    // Hybrid mode (no vectors in this snapshot) uses the words too.
    var hybrid = try run(fixture, "hybrid dinosaurus", &.{}, 5, null);
    defer hybrid.deinit();
    try std.testing.expectEqual(@as(usize, 1), countWarnings(hybrid.value, "query_term_unmatched", "dinosaurus"));

    // A word that exists is not reported.
    var clean = try run(fixture, "hybrid ranks", &.{}, 5, "{\"retrieval_mode\":\"lexical\"}");
    defer clean.deinit();
    try std.testing.expectEqual(@as(usize, 0), clean.value.object.get("warnings").?.array.items.len);
}

test "query_term_unmatched also covers a term present only outside the searched scope" {
    var fixture = try Fixture.open(ascii_docs);
    defer fixture.close();

    // `zebra` is only in private/c.md, `quokka` only in a chunk needing a label.
    var scoped = try run(fixture, "hybrid zebra quokka", &.{}, 5, "{\"retrieval_mode\":\"lexical\",\"path_prefix\":\"public/\"}");
    defer scoped.deinit();
    try std.testing.expectEqual(@as(usize, 1), countWarnings(scoped.value, "query_term_unmatched", "zebra"));
    try std.testing.expectEqual(@as(usize, 1), countWarnings(scoped.value, "query_term_unmatched", "quokka"));
    try std.testing.expectEqual(@as(usize, 0), countWarnings(scoped.value, "query_term_unmatched", "hybrid"));

    // With the label and without the prefix both are reachable.
    var open_scope = try run(fixture, "zebra quokka", &.{}, 5, "{\"retrieval_mode\":\"lexical\",\"principal_labels\":[\"tenant:acme\"]}");
    defer open_scope.deinit();
    try std.testing.expectEqual(@as(usize, 0), open_scope.value.object.get("warnings").?.array.items.len);
}

test "query terms are neither looked up nor warned about in vector mode" {
    var fixture = try Fixture.open(vector_docs);
    defer fixture.close();
    var vector = try run(fixture, "dinosaurus !!!", &.{ 1, 0 }, 3, "{\"retrieval_mode\":\"vector\"}");
    defer vector.deinit();
    try std.testing.expectEqual(@as(usize, 0), vector.value.object.get("warnings").?.array.items.len);
    try std.testing.expect(vector.value.object.get("results").?.array.items.len > 0);
    // The same query in hybrid mode does warn.
    var hybrid = try run(fixture, "dinosaurus", &.{ 1, 0 }, 3, null);
    defer hybrid.deinit();
    try std.testing.expectEqual(@as(usize, 1), countWarnings(hybrid.value, "query_term_unmatched", "dinosaurus"));
}

test "query_empty_after_analysis for punctuation, an empty query and unsearchable script" {
    var fixture = try Fixture.open(ascii_docs);
    defer fixture.close();
    for ([_][:0]const u8{ "?!... --", "", "   " }) |text| {
        var report = try run(fixture, text, &.{}, 5, "{\"retrieval_mode\":\"lexical\"}");
        defer report.deinit();
        try std.testing.expectEqual(@as(usize, 1), countWarnings(report.value, "query_empty_after_analysis", null));
        try std.testing.expectEqual(@as(usize, 0), countWarnings(report.value, "query_term_unmatched", null));
    }
    // ascii-alnum-v1 analyses Tamil to nothing.
    var tamil = try run(fixture, "\u{0ba4}\u{0bae}\u{0bbf}\u{0bb4}\u{0bcd}", &.{}, 5, null);
    defer tamil.deinit();
    try std.testing.expectEqual(@as(usize, 1), countWarnings(tamil.value, "query_empty_after_analysis", null));
    // A query with a word is not empty.
    var word = try run(fixture, "hybrid", &.{}, 5, null);
    defer word.deinit();
    try std.testing.expectEqual(@as(usize, 0), countWarnings(word.value, "query_empty_after_analysis", null));

    // Vector mode does not use the words: no warning even for "".
    var vector_fixture = try Fixture.open(vector_docs);
    defer vector_fixture.close();
    var vector = try run(vector_fixture, "?!", &.{ 1, 0 }, 3, "{\"retrieval_mode\":\"vector\"}");
    defer vector.deinit();
    try std.testing.expectEqual(@as(usize, 0), vector.value.object.get("warnings").?.array.items.len);
}

test "analyzer-v2 reports Unicode terms that match nothing" {
    var fixture = try Fixture.open(v2_docs);
    defer fixture.close();
    // NFC and case folding: "CAFE" + combining acute matches the stored "café".
    var report = try run(fixture, "CAFE\u{0301} dinosaur\u{00e9}s", &.{}, 5, "{\"retrieval_mode\":\"lexical\"}");
    defer report.deinit();
    try std.testing.expectEqual(@as(usize, 1), countWarnings(report.value, "query_term_unmatched", null));
    try std.testing.expectEqual(@as(usize, 1), countWarnings(report.value, "query_term_unmatched", "dinosaur\u{00e9}s"));
    try std.testing.expectEqualStrings("analyzer-v2", report.value.object.get("request").?.object.get("analyzer_id").?.string);
}

test "vector_ignored when a vector is passed and not used" {
    var fixture = try Fixture.open(vector_docs);
    defer fixture.close();
    var lexical = try run(fixture, "hybrid", &.{ 1, 0 }, 3, "{\"retrieval_mode\":\"lexical\"}");
    defer lexical.deinit();
    try std.testing.expectEqual(@as(usize, 1), countWarnings(lexical.value, "vector_ignored", null));
    // Used in hybrid and vector mode: no warning. None passed in lexical mode: none.
    var hybrid = try run(fixture, "hybrid", &.{ 1, 0 }, 3, null);
    defer hybrid.deinit();
    try std.testing.expectEqual(@as(usize, 0), countWarnings(hybrid.value, "vector_ignored", null));
    var none = try run(fixture, "hybrid", &.{}, 3, "{\"retrieval_mode\":\"lexical\"}");
    defer none.deinit();
    try std.testing.expectEqual(@as(usize, 0), countWarnings(none.value, "vector_ignored", null));

    // A snapshot without vectors ignores a passed vector in every mode.
    var plain = try Fixture.open(ascii_docs);
    defer plain.close();
    var plain_hybrid = try run(plain, "hybrid", &.{ 1, 0 }, 3, null);
    defer plain_hybrid.deinit();
    try std.testing.expectEqual(@as(usize, 1), countWarnings(plain_hybrid.value, "vector_ignored", null));
}

test "candidate_depth_cut in hybrid mode, for each channel that offered more than candidate_k" {
    var fixture = try Fixture.open(vector_docs);
    defer fixture.close();
    // `hybrid` is in 2 chunks and the query vector scores 2 chunks above zero.
    var cut = try run(fixture, "hybrid", &.{ 1, 0 }, 1, "{\"candidate_k\":1}");
    defer cut.deinit();
    try std.testing.expectEqual(@as(usize, 2), countWarnings(cut.value, "candidate_depth_cut", null));
    // candidate_k equal to the candidates, or above, cuts nothing.
    var exact = try run(fixture, "hybrid", &.{ 1, 0 }, 1, "{\"candidate_k\":2}");
    defer exact.deinit();
    try std.testing.expectEqual(@as(usize, 0), countWarnings(exact.value, "candidate_depth_cut", null));
    var deep = try run(fixture, "hybrid", &.{ 1, 0 }, 1, null);
    defer deep.deinit();
    try std.testing.expectEqual(@as(usize, 0), countWarnings(deep.value, "candidate_depth_cut", null));
}

test "candidate_depth_cut stays quiet in single-channel modes when candidate_k >= top_k" {
    var fixture = try Fixture.open(ascii_docs);
    defer fixture.close();
    // `hybrid` is in 3 chunks; candidate_k 2 cuts the list, but top_k 1 <= 2
    // so the returned list cannot change: no warning.
    var cut = try run(fixture, "hybrid", &.{}, 1, "{\"retrieval_mode\":\"lexical\",\"candidate_k\":2}");
    defer cut.deinit();
    try std.testing.expectEqual(@as(usize, 0), countWarnings(cut.value, "candidate_depth_cut", null));
    var deep = try run(fixture, "hybrid", &.{}, 1, "{\"retrieval_mode\":\"lexical\"}");
    defer deep.deinit();
    try std.testing.expectEqual(@as(usize, 0), countWarnings(deep.value, "candidate_depth_cut", null));

    var vectors = try Fixture.open(vector_docs);
    defer vectors.close();
    var vector_cut = try run(vectors, "zzz", &.{ 1, 1 }, 1, "{\"retrieval_mode\":\"vector\",\"candidate_k\":1}");
    defer vector_cut.deinit();
    try std.testing.expectEqual(@as(usize, 0), countWarnings(vector_cut.value, "candidate_depth_cut", null));
}

/// The ABI rejects `candidate_k < top_k`, so the single-channel positive case
/// is tested on the writer directly.
fn depthCutCount(mode: hybrid_module.RetrievalMode, top_k: usize, candidate_k: usize, offered: usize, semantic: usize) !usize {
    var trace = hybrid_module.Trace{ .allocator = std.testing.allocator, .io = std.testing.io };
    trace.unique_terms = 1;
    trace.depth = @min(candidate_k, offered);
    trace.lexical_candidates = offered;
    trace.semantic_candidates = semantic;
    var out: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer out.deinit();
    var json = std.json.Stringify{ .writer = &out.writer };
    try json.beginObject();
    try report_module.write(&json, .{ .trace = &trace, .mode = mode, .analyzer_id = "ascii-alnum-v1", .top_k = top_k, .candidate_k = candidate_k, .path_prefix = null });
    try json.endObject();
    var parsed = try parse(out.written());
    defer parsed.deinit();
    return countWarnings(parsed.value, "candidate_depth_cut", null);
}

test "candidate_depth_cut in lexical mode needs candidate_k < top_k" {
    try std.testing.expectEqual(@as(usize, 1), try depthCutCount(.lexical, 5, 2, 9875, 0));
    try std.testing.expectEqual(@as(usize, 0), try depthCutCount(.lexical, 5, 100, 9875, 0));
    try std.testing.expectEqual(@as(usize, 0), try depthCutCount(.lexical, 5, 5, 9875, 0));
    // Hybrid: only when both channels contributed (or candidate_k < top_k).
    try std.testing.expectEqual(@as(usize, 1), try depthCutCount(.hybrid, 5, 100, 9875, 40));
    try std.testing.expectEqual(@as(usize, 0), try depthCutCount(.hybrid, 5, 100, 9875, 0));
    try std.testing.expectEqual(@as(usize, 1), try depthCutCount(.hybrid, 5, 2, 9875, 0));
}

fn manyDocs(allocator: std.mem.Allocator, count: usize) ![]u8 {
    var out: std.Io.Writer.Allocating = .init(allocator);
    errdefer out.deinit();
    try out.writer.writeAll("{\"format_version\":1,\"generation\":1,\"analyzer_id\":\"ascii-alnum-v1\",\"embedding_model_id\":\"none\",\"documents\":[");
    for (0..count) |i| {
        if (i != 0) try out.writer.writeAll(",");
        try out.writer.print("{{\"id\":\"d{d}\",\"path\":\"p/{d}.md\",\"start_line\":1,\"end_line\":1,\"text\":\"common filler {d}\",\"vector\":[],\"required_labels\":[]}}", .{ i, i, i });
    }
    try out.writer.writeAll("]}");
    return out.toOwnedSlice();
}

test "hybrid on a snapshot without vectors is one channel: a common word does not warn" {
    const json = try manyDocs(std.testing.allocator, 400);
    defer std.testing.allocator.free(json);
    var fixture = try Fixture.open(json);
    defer fixture.close();
    // Default mode (hybrid), default depth, 400 matches against candidate_k 100.
    var report = try run(fixture, "common", &.{}, 5, null);
    defer report.deinit();
    try std.testing.expectEqual(@as(usize, 0), report.value.object.get("warnings").?.array.items.len);
    var lexical = try run(fixture, "common", &.{}, 5, "{\"retrieval_mode\":\"lexical\",\"profile\":true}");
    defer lexical.deinit();
    try std.testing.expectEqual(@as(usize, 0), lexical.value.object.get("warnings").?.array.items.len);
    try std.testing.expectEqual(@as(i64, 400), lexical.value.object.get("profile").?.object.get("matched_chunks").?.integer);
}

fn warningsText(report: std.json.Value, buffer: []u8) ![]const u8 {
    var writer: std.Io.Writer = .fixed(buffer);
    var json = std.json.Stringify{ .writer = &writer };
    try json.write(report.object.get("warnings").?);
    return writer.buffered();
}

test "a word hidden by labels or prefix and a word absent everywhere get identical warnings" {
    var fixture = try Fixture.open(ascii_docs);
    defer fixture.close();
    // `quokka` exists only in a chunk that needs tenant:acme; `zzmiss` nowhere.
    // Same single-word shape, and the same term text so the bytes can be compared.
    var hidden = try run(fixture, "quokka", &.{}, 5, "{\"retrieval_mode\":\"lexical\",\"profile\":true}");
    defer hidden.deinit();
    var absent = try run(fixture, "zzmiss", &.{}, 5, "{\"retrieval_mode\":\"lexical\",\"profile\":true}");
    defer absent.deinit();
    var a: [512]u8 = undefined;
    var b: [512]u8 = undefined;
    const hidden_text = try warningsText(hidden.value, &a);
    const absent_text = try warningsText(absent.value, &b);
    // Only the echoed term differs.
    const expected_hidden = "[{\"code\":\"query_term_unmatched\",\"message\":\"the term was not found in the searched files\",\"term\":\"quokka\"}]";
    try std.testing.expectEqualStrings(expected_hidden, hidden_text);
    try std.testing.expectEqualStrings(
        "[{\"code\":\"query_term_unmatched\",\"message\":\"the term was not found in the searched files\",\"term\":\"zzmiss\"}]",
        absent_text,
    );
    // The profile crosses the same wall: a hidden word counts 0, like an absent one.
    try std.testing.expectEqual(@as(i64, 0), hidden.value.object.get("profile").?.object.get("matched_chunks").?.integer);
    try std.testing.expectEqual(@as(i64, 0), absent.value.object.get("profile").?.object.get("matched_chunks").?.integer);
    // Hidden by path prefix: `zebra` is only under private/.
    var by_path = try run(fixture, "zebra", &.{}, 5, "{\"retrieval_mode\":\"lexical\",\"path_prefix\":\"public/\",\"profile\":true}");
    defer by_path.deinit();
    try std.testing.expectEqual(@as(i64, 0), by_path.value.object.get("profile").?.object.get("matched_chunks").?.integer);
    try std.testing.expectEqual(@as(usize, 1), countWarnings(by_path.value, "query_term_unmatched", "zebra"));
    // With the label, the chunk is in scope and counted.
    var visible = try run(fixture, "quokka", &.{}, 5, "{\"retrieval_mode\":\"lexical\",\"principal_labels\":[\"tenant:acme\"],\"profile\":true}");
    defer visible.deinit();
    try std.testing.expectEqual(@as(i64, 1), visible.value.object.get("profile").?.object.get("matched_chunks").?.integer);
}

test "the term of a filtered-out word is the analysed query term, not the dictionary's spelling" {
    var fixture = try Fixture.open(ascii_docs);
    defer fixture.close();
    // The corpus spells them `Zebra` and `Quokka`.
    var report = try run(fixture, "zebra ZEBRA Quokka", &.{}, 5, "{\"retrieval_mode\":\"lexical\",\"path_prefix\":\"public/\"}");
    defer report.deinit();
    try std.testing.expectEqual(@as(usize, 1), countWarnings(report.value, "query_term_unmatched", "zebra"));
    try std.testing.expectEqual(@as(usize, 1), countWarnings(report.value, "query_term_unmatched", "quokka"));
    try std.testing.expectEqual(@as(usize, 0), countWarnings(report.value, "query_term_unmatched", "Zebra"));
}

test "warnings come in query order, each term once" {
    var fixture = try Fixture.open(ascii_docs);
    defer fixture.close();
    // miss, hidden by path, miss, hidden by label, repeated miss, visible word.
    var report = try run(fixture, "zzmiss Zebra yymiss Quokka ZZMISS hybrid", &.{}, 5, "{\"retrieval_mode\":\"lexical\",\"path_prefix\":\"public/\"}");
    defer report.deinit();
    const items = report.value.object.get("warnings").?.array.items;
    try std.testing.expectEqual(@as(usize, 4), items.len);
    const want = [_][]const u8{ "zzmiss", "zebra", "yymiss", "quokka" };
    for (items, want) |item, term| try std.testing.expectEqualStrings(term, item.object.get("term").?.string);
}

test "request echoes what was used, defaults included" {
    var fixture = try Fixture.open(ascii_docs);
    defer fixture.close();
    var report = try run(fixture, "hybrid", &.{}, 3, null);
    defer report.deinit();
    const request = report.value.object.get("request").?.object;
    try std.testing.expectEqualStrings("ascii-alnum-v1", request.get("analyzer_id").?.string);
    try std.testing.expectEqualStrings("hybrid", request.get("retrieval_mode").?.string);
    try std.testing.expectEqual(@as(i64, 3), request.get("top_k").?.integer);
    try std.testing.expectEqual(@as(i64, 100), request.get("candidate_k").?.integer);
    try std.testing.expect(request.get("path_prefix").? == .null);

    var set = try run(fixture, "hybrid", &.{}, 2, "{\"retrieval_mode\":\"lexical\",\"candidate_k\":7,\"path_prefix\":\"public/\"}");
    defer set.deinit();
    const used = set.value.object.get("request").?.object;
    try std.testing.expectEqualStrings("lexical", used.get("retrieval_mode").?.string);
    try std.testing.expectEqual(@as(i64, 2), used.get("top_k").?.integer);
    try std.testing.expectEqual(@as(i64, 7), used.get("candidate_k").?.integer);
    try std.testing.expectEqualStrings("public/", used.get("path_prefix").?.string);
}

test "profile appears only when asked for, and leaves the rest of the report unchanged" {
    var fixture = try Fixture.open(ascii_docs);
    defer fixture.close();

    const plain = try fixture.raw("hybrid retrieval", &.{}, 5, "{\"retrieval_mode\":\"lexical\"}");
    defer abi.ss_free(plain.ptr);
    try std.testing.expect(std.mem.indexOf(u8, plain, "\"profile\"") == null);
    const off = try fixture.raw("hybrid retrieval", &.{}, 5, "{\"retrieval_mode\":\"lexical\",\"profile\":false}");
    defer abi.ss_free(off.ptr);
    try std.testing.expectEqualStrings(plain, off);

    const profiled = try fixture.raw("hybrid retrieval", &.{}, 5, "{\"retrieval_mode\":\"lexical\",\"profile\":true}");
    defer abi.ss_free(profiled.ptr);
    // The profile is the last field; everything before it is the plain report.
    const marker = ",\"profile\":{\"tokenize_us\":";
    const at = std.mem.indexOf(u8, profiled, marker) orelse return error.NoProfile;
    try std.testing.expectEqualStrings(plain[0 .. plain.len - 1], profiled[0..at]);

    var parsed = try parse(profiled);
    defer parsed.deinit();
    const profile = parsed.value.object.get("profile").?.object;
    for ([_][]const u8{ "tokenize_us", "score_us", "rank_us", "serialize_us" }) |key| {
        try std.testing.expect(profile.get(key).?.integer >= 0);
    }
    // `hybrid` or `retrieval` is in chunks a, b, c and d.
    try std.testing.expectEqual(@as(i64, 4), profile.get("matched_chunks").?.integer);
}

test "vector mode reports zero matched chunks" {
    var fixture = try Fixture.open(vector_docs);
    defer fixture.close();
    var report = try run(fixture, "hybrid", &.{ 1, 0 }, 3, "{\"retrieval_mode\":\"vector\",\"profile\":true}");
    defer report.deinit();
    try std.testing.expectEqual(@as(i64, 0), report.value.object.get("profile").?.object.get("matched_chunks").?.integer);
}

test "an unknown option is still rejected" {
    var fixture = try Fixture.open(ascii_docs);
    defer fixture.close();
    try std.testing.expect(abi.ss_query(fixture.handle, "hybrid", null, 0, 3, "{\"bogus\":1}") == null);
    try std.testing.expect(abi.ss_query(fixture.handle, "hybrid", null, 0, 3, "{\"profile\":\"yes\"}") == null);
}

// === S1-T23 (PR #11): ss_index_folder routes around symlinked slots =========
// Lives here because this file is the C ABI's general test file (S2-T4: it
// drives `ss_import_json`/`ss_open`/`ss_query` and reads `ss_last_error`
// through `abi.zig`), unlike the policy-specific fuzzy, fold-group and
// UTF-8 watchdog files; and, as a `*_test.zig`, it is outside the source
// digest (S4-T8 ruling 7), so the natives do not move.
test "S1-T23 3(c): ss_index_folder update skips a dangling and a self-referential section link, keeps both, publishes generation 4" {
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "notes", .default_dir);
    try tmp.dir.writeFile(io, .{ .sub_path = "notes/a.md", .data = "alpha beta\n" });
    const notes_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/notes", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(notes_z);
    const out_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/out", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(out_z);

    const first = abi.ss_index_folder(out_z, notes_z, null) orelse {
        std.debug.print("ss_index_folder failed: {s}\n", .{abi.ss_last_error()});
        return error.IndexFailed;
    };
    {
        defer abi.ss_free(first);
        var parsed = try parse(std.mem.span(first));
        defer parsed.deinit();
        try std.testing.expectEqual(@as(i64, 1), parsed.value.object.get("generation").?.integer);
    }
    var manifest_buffer: [4096]u8 = undefined;
    const old_manifest = try std.testing.allocator.dupe(u8, try tmp.dir.readFile(io, "out/MANIFEST", &manifest_buffer));
    defer std.testing.allocator.free(old_manifest);
    try tmp.dir.symLink(io, "absent-target", "out/lexical-2.hyblex", .{});
    try tmp.dir.symLink(io, "documents-3.hybseg", "out/documents-3.hybseg", .{});
    // S6-T56 (CAP-28): a file changes, or the update would keep generation 1.
    try tmp.dir.writeFile(io, .{ .sub_path = "notes/a.md", .data = "alpha beta gamma\n" });

    const result = abi.ss_index_folder(out_z, notes_z, "{\"update\":true}") orelse {
        std.debug.print("ss_index_folder failed: {s}\n", .{abi.ss_last_error()});
        return error.IndexFailed;
    };
    defer abi.ss_free(result);
    {
        // 4, exactly: generation 1 is the highest trace (the links are not
        // traces), 2 is blocked by the dangling lexical-2.hyblex and 3 by the
        // self-referential documents-3.hybseg; 4's six names are free.
        var parsed = try parse(std.mem.span(result));
        defer parsed.deinit();
        try std.testing.expectEqual(@as(i64, 4), parsed.value.object.get("generation").?.integer);
    }
    try std.testing.expectEqualStrings("", std.mem.span(abi.ss_last_error()));
    var target_buffer: [64]u8 = undefined;
    const dangling_len = try tmp.dir.readLink(io, "out/lexical-2.hyblex", &target_buffer);
    try std.testing.expectEqualStrings("absent-target", target_buffer[0..dangling_len]);
    const looping_len = try tmp.dir.readLink(io, "out/documents-3.hybseg", &target_buffer);
    try std.testing.expectEqualStrings("documents-3.hybseg", target_buffer[0..looping_len]);
    var probe: [1]u8 = undefined;
    try std.testing.expectError(error.FileNotFound, tmp.dir.readFile(io, "out/absent-target", &probe));
    try std.testing.expect(!std.mem.eql(u8, old_manifest, try tmp.dir.readFile(io, "out/MANIFEST", &manifest_buffer)));

    const handle = abi.ss_open(out_z) orelse return error.OpenFailed;
    defer abi.ss_close(handle);
    const query = abi.ss_query(handle, "alpha", null, 0, 1, "{\"retrieval_mode\":\"lexical\"}") orelse return error.QueryFailed;
    defer abi.ss_free(query);
    var report = try parse(std.mem.span(query));
    defer report.deinit();
    const results = report.value.object.get("results").?.array.items;
    try std.testing.expectEqual(@as(usize, 1), results.len);
    try std.testing.expectEqualStrings("a.md", results[0].object.get("citation").?.object.get("path").?.string);
}
