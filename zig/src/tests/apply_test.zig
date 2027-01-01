//! S3-T3 ruling 4: roots, `apply_changes` and visible-scope statistics,
//! tested through the request JSON and the scoped operations' payloads.
const std = @import("std");
const apply = @import("core").apply;
const chunker = @import("core").chunker;
const hybrid = @import("core").hybrid;
const incremental_state = @import("core").incremental_state;
const indexer = @import("core").indexer;
const lexical_build = @import("core").lexical_build;
const manifest = @import("core").manifest;
const ops = @import("operations").ops;
const publication = @import("core").publication;
const report = @import("operations").report;
const rpc = @import("interfaces").rpc;
const scope = @import("core").scope;
const service_module = @import("operations").service;
const snapshot_open = @import("core").snapshot_open;
const source = @import("core").source;
const find_module = @import("core").find;

const io = std.testing.io;

const Fixture = struct {
    arena_state: std.heap.ArenaAllocator,
    tmp: std.testing.TmpDir,
    out: std.Io.Dir,

    fn init() !Fixture {
        var tmp = std.testing.tmpDir(.{ .iterate = true });
        errdefer tmp.cleanup();
        try tmp.dir.createDir(io, "out", .default_dir);
        const out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
        return .{ .arena_state = std.heap.ArenaAllocator.init(std.testing.allocator), .tmp = tmp, .out = out };
    }

    fn deinit(f: *Fixture) void {
        f.out.close(io);
        f.tmp.cleanup();
        f.arena_state.deinit();
    }

    fn arena(f: *Fixture) std.mem.Allocator {
        return f.arena_state.allocator();
    }

    fn applyOk(f: *Fixture, request: []const u8, options: apply.Options) !apply.Report {
        switch (try apply.applyChanges(f.arena(), io, f.out, request, options)) {
            .ok => |r| return r,
            .failed => |failure| {
                std.debug.print("unexpected refusal: {s}\n", .{failure.message});
                return error.TestUnexpectedResult;
            },
        }
    }

    fn applyFail(f: *Fixture, request: []const u8, options: apply.Options) !source.Failure {
        switch (try apply.applyChanges(f.arena(), io, f.out, request, options)) {
            .ok => return error.TestUnexpectedResult,
            .failed => |failure| return failure,
        }
    }

    /// Every file of the index directory with its bytes' hash (WRITER.LOCK
    /// aside): equal before and after means nothing was published.
    fn listing(f: *Fixture) ![]const u8 {
        var names = std.ArrayList([]const u8).empty;
        var it = f.out.iterate();
        while (try it.next(io)) |entry| {
            if (entry.kind != .file or std.mem.eql(u8, entry.name, "WRITER.LOCK")) continue;
            try names.append(f.arena(), try f.arena().dupe(u8, entry.name));
        }
        std.mem.sort([]const u8, names.items, {}, lessThan);
        var out = std.ArrayList(u8).empty;
        for (names.items) |name| {
            const bytes = try f.out.readFileAlloc(io, name, f.arena(), .unlimited);
            var digest: [32]u8 = undefined;
            std.crypto.hash.sha2.Sha256.hash(bytes, &digest, .{});
            try out.print(f.arena(), "{s} {x}\n", .{ name, digest });
        }
        return out.toOwnedSlice(f.arena());
    }

    fn opened(f: *Fixture) !service_module.ScopedService {
        const scoped = try snapshot_open.openScoped(f.arena(), io, f.out);
        return .{ .service = .{ .engine = scoped.engine, .folder = scoped.folder } };
    }
};

fn lessThan(_: void, a: []const u8, b: []const u8) bool {
    return std.mem.order(u8, a, b) == .lt;
}

fn b64(allocator: std.mem.Allocator, text: []const u8) ![]const u8 {
    const out = try allocator.alloc(u8, std.base64.standard.Encoder.calcSize(text.len));
    return std.base64.standard.Encoder.encode(out, text);
}

fn hex(text: []const u8) [64]u8 {
    var digest: [32]u8 = undefined;
    std.crypto.hash.sha2.Sha256.hash(text, &digest, .{});
    return std.fmt.bytesToHex(digest, .lower);
}

/// One `add` change with `content_base64` (and labels when given).
fn add(allocator: std.mem.Allocator, root_id: []const u8, path: []const u8, text: []const u8, labels: []const u8) ![]const u8 {
    const labels_field = if (labels.len == 0) "" else try std.fmt.allocPrint(allocator, ",\"required_labels\":{s}", .{labels});
    return std.fmt.allocPrint(allocator, "{{\"op\":\"add\",\"root_id\":\"{s}\",\"path\":\"{s}\",\"content_base64\":\"{s}\"{s}}}", .{ root_id, path, try b64(allocator, text), labels_field });
}

fn joinChanges(allocator: std.mem.Allocator, roots: []const u8, changes: []const []const u8) ![]const u8 {
    const body = try std.mem.join(allocator, ",", changes);
    return std.fmt.allocPrint(allocator, "{{\"roots\":{s},\"changes\":[{s}]}}", .{ roots, body });
}

const two_roots =
    \\[{"root_id":"home","label":"Home","kind":"host"},{"root_id":"school","label":"School","kind":"icloud"}]
;

fn searchPaths(scoped: service_module.ScopedService, allocator: std.mem.Allocator, query: []const u8, request: scope.Request) ![]const []const u8 {
    const results = try allocator.alloc(hybrid.Result, 50);
    const evidence = try allocator.alloc(@import("core").engine.Evidence, 50);
    const found = try scoped.searchKnowledge(allocator, query, &.{}, .{ .retrieval_mode = .lexical, .top_k = 50 }, request, results, evidence, null);
    const paths = try allocator.alloc([]const u8, found.len);
    for (found, paths) |item, *path| path.* = item.path;
    return paths;
}

fn contains(paths: []const []const u8, wanted: []const u8) bool {
    for (paths) |path| if (std.mem.eql(u8, path, wanted)) return true;
    return false;
}

/// Every operation's payload for `request`, as one JSON document:
/// `search_knowledge` (with the trace's warnings and counts) for each query,
/// `read_chunk` for each id, `list_sources`, `list_files`, `index_status`,
/// `read_span` and `outline` for each file, and whether each probe word is a
/// visible term (the prefix-expansion hook).
fn payloads(
    allocator: std.mem.Allocator,
    scoped: service_module.ScopedService,
    request: scope.Request,
    queries: []const []const u8,
    chunk_ids: []const []const u8,
    files: []const [2][]const u8,
    probes: []const []const u8,
) ![]const u8 {
    const svc = scoped.service;
    var out: std.Io.Writer.Allocating = .init(allocator);
    var json = std.json.Stringify{ .writer = &out.writer };
    try json.beginObject();
    for (queries) |query| {
        var trace = hybrid.Trace{ .allocator = allocator, .io = io };
        const results = try allocator.alloc(hybrid.Result, 10);
        const evidence = try allocator.alloc(@import("core").engine.Evidence, 10);
        const found = try scoped.searchKnowledge(allocator, query, &.{}, .{ .retrieval_mode = .lexical, .top_k = 10 }, request, results, evidence, &trace);
        try json.objectField(try std.fmt.allocPrint(allocator, "search {s}", .{query}));
        try rpc.writeSearchResultValueWith(&json, svc, query, .lexical, request.principal_labels.len, found, .{
            .trace = &trace,
            .mode = .lexical,
            .analyzer_id = svc.engine.analyzer_id,
            .top_k = 10,
            .candidate_k = 100,
            .path_prefix = null,
        });
        try json.objectField("matched_chunks");
        try json.write(trace.matched_chunks);
    }
    // `find` (S3-T2) in each mode over the same scope.
    for (queries) |query| {
        for ([_]find_module.Mode{ .words, .prefix, .phrase }) |mode| {
            const text = if (mode == .prefix) try std.fmt.allocPrint(allocator, "{s}*", .{query[0..@min(query.len, 3)]}) else query;
            try json.objectField(try std.fmt.allocPrint(allocator, "find {s} {s}", .{ @tagName(mode), text }));
            switch (try scoped.find(allocator, .{ .query = text, .mode = mode }, request)) {
                .ok => |answer| try find_module.writeJson(&json, answer),
                .failed => |failure| try json.write(failure),
            }
        }
    }
    try json.objectField("read_chunk");
    try json.beginArray();
    for (chunk_ids) |id| try json.write(try scoped.readChunk(allocator, id, null, request));
    try json.endArray();
    try json.objectField("list_sources");
    try json.write(try scoped.listSources(allocator, null, request));
    try json.objectField("list_files");
    try service_module.writeFilesJson(&json, try scoped.listFiles(allocator, request, null, null));
    try json.objectField("index_status");
    try service_module.writeScopedStatusJson(&json, try scoped.indexStatus(allocator, request));
    try json.objectField("files");
    try json.beginArray();
    for (files) |file| {
        switch (try scoped.readSpan(allocator, request, file[0], file[1], 1, 3, 0)) {
            .ok => |span| try source.writeSpanJson(&json, span),
            .failed => |failure| try json.write(failure),
        }
        switch (try scoped.outline(allocator, request, file[0], file[1])) {
            .ok => |data| try source.writeOutlineJson(&json, data),
            .failed => |failure| try json.write(failure),
        }
    }
    try json.endArray();
    try json.objectField("visible_terms");
    try json.beginArray();
    // S3-T4: the hook `find`'s prefix expansion runs (`find.termInScope`).
    const resolved = try service_module.resolve(svc, allocator, request);
    const find_request = find_module.Request{ .query = "", .principal_labels = request.principal_labels, .visible_roots = resolved.mask() };
    for (probes) |probe| {
        var visible = false;
        {
            const index = svc.engine.lexical_index;
            const text = try index.allocTermBuffer(allocator);
            if (try index.lookup(probe, text)) |entry| {
                visible = try find_module.entryInScope(allocator, &svc.engine, &find_request, entry);
            }
        }
        try json.write(visible);
    }
    try json.endArray();
    try json.endObject();
    return out.written();
}

// ------------------------------------------------------------------ roots ---

test "S3-T3: two roots indexed and queried together and apart; a root is its own corpus" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    const school_files = [_][2][]const u8{
        .{ "tides.md", "# Tides\n\nThe tide table for the coast trip.\n" },
        .{ "spelling.md", "# Spelling\n\nThe spelling test is on Friday.\n" },
    };
    const home_files = [_][2][]const u8{
        .{ "trips/seaside.md", "# Seaside\n\nCheck the tide table before the walk.\n" },
        .{ "chores.md", "# Chores\n\nFeed the cat, then the tide of laundry.\n" },
    };
    var changes = std.ArrayList([]const u8).empty;
    for (school_files) |file| try changes.append(a, try add(a, "school", file[0], file[1], ""));
    for (home_files) |file| try changes.append(a, try add(a, "home", file[0], file[1], ""));
    const first = try f.applyOk(try joinChanges(a, two_roots, changes.items), .{});
    try std.testing.expectEqual(@as(u64, 1), first.generation);
    try std.testing.expectEqual(@as(usize, 4), first.added);

    const scoped = try f.opened();
    const together = try searchPaths(scoped, a, "tide", .{});
    try std.testing.expect(contains(together, "school/tides.md"));
    try std.testing.expect(contains(together, "home/trips/seaside.md"));
    const school_only = try searchPaths(scoped, a, "tide", .{ .roots = &.{"school"} });
    try std.testing.expectEqual(@as(usize, 1), school_only.len);
    try std.testing.expectEqualStrings("school/tides.md", school_only[0]);
    const home_only = try searchPaths(scoped, a, "tide", .{ .roots = &.{"home"} });
    try std.testing.expectEqual(@as(usize, 2), home_only.len);
    for (home_only) |path| try std.testing.expect(std.mem.startsWith(u8, path, "home/"));
    try std.testing.expectEqual(@as(usize, 0), (try searchPaths(scoped, a, "tide", .{ .roots = &.{"nowhere"} })).len);

    // Per-root statistics: the school root searched alone scores exactly as
    // an index holding only the school root (BM25 idf over the visible scope).
    var g = try Fixture.init();
    defer g.deinit();
    var school_changes = std.ArrayList([]const u8).empty;
    for (school_files) |file| try school_changes.append(g.arena(), try add(g.arena(), "school", file[0], file[1], ""));
    _ = try g.applyOk(try joinChanges(g.arena(), two_roots, school_changes.items), .{});
    const queries = [_][]const u8{ "tide table", "spelling friday", "the" };
    const alone = try payloads(a, scoped, .{ .roots = &.{"school"} }, &queries, &.{}, &.{}, &.{});
    const only_school = try payloads(a, try g.opened(), .{}, &queries, &.{}, &.{}, &.{});
    // The status names the visible roots, so compare the searches only.
    const cut_a = std.mem.indexOf(u8, alone, "\"read_chunk\"").?;
    const cut_b = std.mem.indexOf(u8, only_school, "\"read_chunk\"").?;
    try std.testing.expectEqualStrings(only_school[0..cut_b], alone[0..cut_a]);
}

test "S3-T3: remove_root leaves no term, count, state, source or meta of the root" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    const changes = [_][]const u8{
        try add(a, "home", "garden.md", "# Garden\n\nPlant the beans by the fence.\n", ""),
        try add(a, "school", "robots.md", "# Robots\n\nThe rover motors need new gears.\n", ""),
    };
    _ = try f.applyOk(try joinChanges(a, two_roots, &changes), .{});
    const removed = try f.applyOk("{\"changes\":[{\"op\":\"remove_root\",\"root_id\":\"school\"}]}", .{});
    try std.testing.expectEqual(@as(usize, 1), removed.roots_removed);
    try std.testing.expectEqual(@as(u64, 2), removed.generation);

    const scoped = try f.opened();
    const engine = scoped.service.engine;
    for (engine.lexical_index.terms) |term| {
        for ([_][]const u8{ "rover", "motors", "gears", "robots" }) |gone| try std.testing.expect(!std.mem.eql(u8, term.term, gone));
    }
    for (engine.documents) |document| try std.testing.expect(std.mem.startsWith(u8, document.path, "home/"));
    try std.testing.expectEqual(@as(usize, 0), (try searchPaths(scoped, a, "rover motors", .{})).len);
    const status = try scoped.indexStatus(a, .{});
    try std.testing.expectEqual(@as(usize, 1), status.roots.len);
    try std.testing.expectEqualStrings("home", status.roots[0].root_id);
    try std.testing.expectEqual(@as(usize, 1), status.files);
    try std.testing.expectEqual(@as(usize, 1), scoped.service.folder.?.roots.len);
    const section = (try scoped.service.folder.?.sourceSection()).?;
    try std.testing.expectEqual(@as(usize, 1), section.file_count);
    try std.testing.expect(section.find("school/robots.md") == null);
    const state = (try incremental_state.load(a, io, f.out)).?;
    try std.testing.expectEqual(@as(usize, 1), state.roots.len);
    for (state.files) |entry| try std.testing.expectEqualStrings("home", entry.root_id);
    const meta_bytes = try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited);
    try std.testing.expect(std.mem.indexOf(u8, meta_bytes, "school") == null);
    // An unknown root is not an error: it removes nothing.
    const again = try f.applyOk("{\"changes\":[{\"op\":\"remove_root\",\"root_id\":\"school\"}]}", .{});
    try std.testing.expectEqual(@as(usize, 0), again.roots_removed);
}

// ----------------------------------------------------- hidden versus absent ---

const domain_roots =
    \\[{"root_id":"home","label":"Home","kind":"host"},{"root_id":"school","label":"School","kind":"icloud"}]
;

fn publicChanges(a: std.mem.Allocator) ![]const []const u8 {
    const list = [_][]const u8{
        try add(a, "home", "chores.md", "# Chores\n\nWash the dishes and feed the cat.\nThe dishes go on the rack.\n", ""),
        try add(a, "home", "garden.md", "# Garden\n\nWater the beans after school.\n", ""),
        try add(a, "home", "empty.txt", "", ""),
        try add(a, "school", "menu.md", "# Lunch\n\nSoup and dishes of rice on Monday.\n", ""),
    };
    return a.dupe([]const u8, &list);
}

fn hiddenChanges(a: std.mem.Allocator) ![]const []const u8 {
    const list = [_][]const u8{
        try add(a, "home", "money/budget.md", "# Budget\n\nThe salary pays for dishes and the mortgage.\nSalary day is Friday.\n", "[\"adults\"]"),
        try add(a, "home", "money/notes.txt", "salary review and dishes\n", "[\"adults\"]"),
        try add(a, "home", "money/blank.txt", "", "[\"adults\"]"),
    };
    return a.dupe([]const u8, &list);
}

test "S3-T3: a hidden label domain inside one root is indistinguishable from absent in every payload" {
    // A: both domains in root `home`. B: the public domain only.
    var with_hidden = try Fixture.init();
    defer with_hidden.deinit();
    var without = try Fixture.init();
    defer without.deinit();
    const a = with_hidden.arena();
    const both = try std.mem.concat(a, []const u8, &.{ try publicChanges(a), try hiddenChanges(a) });
    _ = try with_hidden.applyOk(try joinChanges(a, domain_roots, both), .{});
    _ = try without.applyOk(try joinChanges(without.arena(), domain_roots, try publicChanges(without.arena())), .{});

    const scoped_a = try with_hidden.opened();
    const scoped_b = try without.opened();
    var hidden_ids = std.ArrayList([]const u8).empty;
    for (scoped_a.service.engine.documents) |document| {
        if (document.required_labels.len != 0) try hidden_ids.append(a, document.id);
    }
    try std.testing.expect(hidden_ids.items.len >= 2);
    try hidden_ids.append(a, "0123456789abcdef0123"); // never existed
    const queries = [_][]const u8{ "dishes", "salary", "salary dishes cat", "friday", "mortgage review" };
    const files = [_][2][]const u8{
        .{ "home", "money/budget.md" },  .{ "home", "money/notes.txt" }, .{ "home", "money/blank.txt" },
        .{ "home", "never-was.md" },      .{ "home", "chores.md" },       .{ "home", "empty.txt" },
        .{ "vault", "money/budget.md" },
    };
    const probes = [_][]const u8{ "salary", "mortgage", "dishes", "rack", "review" };
    const public_request = scope.Request{};
    const outsider = scope.Request{ .principal_labels = &.{"kids"} };
    for ([_]scope.Request{ public_request, outsider }) |request| {
        const payload_a = try payloads(a, scoped_a, request, &queries, hidden_ids.items, &files, &probes);
        const payload_b = try payloads(a, scoped_b, request, &queries, hidden_ids.items, &files, &probes);
        try std.testing.expectEqualStrings(payload_b, payload_a);
    }
    // The hidden-only term does not expand and the shared term's idf is the
    // visible scope's: the scores above are equal, and so is this.
    const salary = try payloads(a, scoped_a, .{}, &.{}, &.{}, &.{}, &.{"salary"});
    try std.testing.expect(std.mem.endsWith(u8, salary, "\"visible_terms\":[false]}"));
    // With the label the domain is visible again (the comparison is not vacuous).
    const adult = try payloads(a, scoped_a, .{ .principal_labels = &.{"adults"} }, &queries, hidden_ids.items, &files, &probes);
    const adult_b = try payloads(a, scoped_b, .{ .principal_labels = &.{"adults"} }, &queries, hidden_ids.items, &files, &probes);
    try std.testing.expect(!std.mem.eql(u8, adult, adult_b));
    try std.testing.expect(std.mem.indexOf(u8, adult, "money/budget.md") != null);

    // The RPC/ABI path (no precomputed statistics, labels only) counts the
    // visible scope exactly and scores the same as the precomputed groups.
    var plain = scoped_a.service.engine;
    plain.statistics = null;
    plain.labeled_documents = null;
    const results = try a.alloc(hybrid.Result, 10);
    const exact = try plain.queryTokenized(a, "salary dishes cat", &.{}, results, .{ .retrieval_mode = .lexical });
    const grouped_results = try a.alloc(hybrid.Result, 10);
    const grouped = try scoped_b.service.engine.queryTokenized(a, "salary dishes cat", &.{}, grouped_results, .{ .retrieval_mode = .lexical });
    try std.testing.expectEqual(grouped.len, exact.len);
    for (grouped, exact) |left, right| {
        try std.testing.expectEqualStrings(left.document_id, right.document_id);
        try std.testing.expectEqual(left.lexical_score, right.lexical_score);
    }
}

test "S3-T3: a root with more than 64 label sets counts exactly and scores like the visible corpus" {
    var many = try Fixture.init();
    defer many.deinit();
    var few = try Fixture.init();
    defer few.deinit();
    const a = many.arena();
    var all = std.ArrayList([]const u8).empty;
    var visible = std.ArrayList([]const u8).empty;
    const public_text = "# Shared\n\nThe orchard has apple trees and pear trees.\n";
    try all.append(a, try add(a, "home", "orchard.md", public_text, ""));
    try visible.append(a, try add(a, "home", "orchard.md", public_text, ""));
    for (0..70) |i| {
        const label = try std.fmt.allocPrint(a, "[\"set-{d}\"]", .{i});
        const text = try std.fmt.allocPrint(a, "apple note {d} with secret word w{d}\n", .{ i, i });
        const path = try std.fmt.allocPrint(a, "notes/n{d}.txt", .{i});
        try all.append(a, try add(a, "home", path, text, label));
        if (i == 3) try visible.append(a, try add(a, "home", path, text, label));
    }
    _ = try many.applyOk(try joinChanges(a, domain_roots, all.items), .{});
    _ = try few.applyOk(try joinChanges(a, domain_roots, visible.items), .{});
    const scoped_many = try many.opened();
    try std.testing.expect((try scoped_many.service.folder.?.statistics()).exact_roots[0]);
    const request = scope.Request{ .principal_labels = &.{"set-3"} };
    const queries = [_][]const u8{ "apple", "apple w3 w4", "trees" };
    const left = try payloads(a, scoped_many, request, &queries, &.{}, &.{}, &.{ "w3", "w4" });
    const right = try payloads(a, try few.opened(), request, &queries, &.{}, &.{}, &.{ "w3", "w4" });
    try std.testing.expectEqualStrings(right, left);
}

test "S3-T3: forged principal_labels in a host-fed request are rejected and nothing is published" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{try add(a, "home", "a.md", "# A\n\nalpha\n", "")}), .{});
    const before = try f.listing();
    const top = try std.fmt.allocPrint(a, "{{\"principal_labels\":[\"adults\"],\"changes\":[{s}]}}", .{try add(a, "home", "b.md", "beta\n", "")});
    const refused = try f.applyFail(top, .{});
    try std.testing.expectEqual(source.Code.invalid_argument, refused.code);
    try std.testing.expect(std.mem.indexOf(u8, refused.message, "principal_labels") != null);
    const inner = try std.fmt.allocPrint(a, "{{\"changes\":[{{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"a.md\",\"principal_labels\":[\"adults\"]}}]}}", .{});
    try std.testing.expectEqual(source.Code.invalid_argument, (try f.applyFail(inner, .{})).code);
    const in_root = "{\"roots\":[{\"root_id\":\"home\",\"principal_labels\":[\"adults\"]}],\"changes\":[]}";
    try std.testing.expectEqual(source.Code.invalid_argument, (try f.applyFail(in_root, .{})).code);
    try std.testing.expectEqualStrings(before, try f.listing());
}

// ------------------------------------------------------------ the operations ---

test "S3-T3: add, change, move, pending, add, remove and remove_root, one call each" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    const roots = "[{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\"}]";
    const added = try f.applyOk(try joinChanges(a, roots, &.{try add(a, "home", "recipes/soup.md", "# Soup\n\nLentils and carrots simmer slowly.\n", "")}), .{});
    try std.testing.expectEqual(@as(usize, 1), added.added);

    const change = try std.fmt.allocPrint(a, "{{\"changes\":[{{\"op\":\"change\",\"root_id\":\"home\",\"path\":\"recipes/soup.md\",\"content_base64\":\"{s}\",\"sha256\":\"{s}\",\"mtime_ms\":1761900000000}}]}}", .{ try b64(a, "# Soup\n\nLentils, carrots and leeks simmer slowly.\n"), &hex("# Soup\n\nLentils, carrots and leeks simmer slowly.\n") });
    const changed = try f.applyOk(change, .{});
    try std.testing.expectEqual(@as(usize, 1), changed.changed);
    try std.testing.expectEqual(@as(usize, 0), changed.added);

    const moved = try f.applyOk("{\"changes\":[{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"recipes/soup-v2.md\",\"moved_from\":\"recipes/soup.md\"}]}", .{});
    try std.testing.expectEqual(@as(usize, 1), moved.moved);
    try std.testing.expectEqual(@as(usize, 0), moved.added);
    try std.testing.expectEqual(@as(usize, 0), moved.removed);
    {
        const scoped = try f.opened();
        const hits = try searchPaths(scoped, a, "leeks", .{});
        try std.testing.expectEqual(@as(usize, 1), hits.len);
        try std.testing.expectEqualStrings("home/recipes/soup-v2.md", hits[0]);
        const document = scoped.service.engine.documents[0];
        var id: [20]u8 = undefined;
        chunker.chunkId(&id, "home/recipes/soup-v2.md", document.start_line, document.end_line, document.text);
        try std.testing.expectEqualStrings(&id, document.id); // re-keyed
        const section = (try scoped.service.folder.?.sourceSection()).?;
        try std.testing.expectEqualStrings("# Soup\n\nLentils, carrots and leeks simmer slowly.\n", (try section.fileBytes(a, section.find("home/recipes/soup-v2.md").?)).ok);
        const state = (try incremental_state.load(a, io, f.out)).?;
        try std.testing.expectEqualStrings("recipes/soup.md", state.files[0].moved_from.?);
        try std.testing.expectEqual(@as(?i64, 1761900000000), state.files[0].mtime_ms);
    }

    // `pending` over an indexed file removes its chunks and lists it by name.
    const pending = try f.applyOk("{\"changes\":[{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"recipes/soup-v2.md\",\"size\":5000}]}", .{});
    try std.testing.expectEqual(@as(usize, 1), pending.pending);
    try std.testing.expectEqual(@as(usize, 0), pending.documents);
    {
        const scoped = try f.opened();
        try std.testing.expectEqual(@as(usize, 0), (try searchPaths(scoped, a, "leeks", .{})).len);
        const status = try scoped.indexStatus(a, .{});
        try std.testing.expectEqual(@as(usize, 1), status.pending);
        try std.testing.expectEqualStrings("recipes/soup-v2.md", status.pending_paths[0].path);
        const files = try scoped.listFiles(a, .{}, null, null);
        try std.testing.expectEqual(@as(usize, 1), files.len);
        try std.testing.expectEqualStrings("pending", files[0].status);
    }
    const arrived = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "recipes/soup-v2.md", "# Soup\n\nLentil soup, now with barley.\n", "")}), .{});
    try std.testing.expectEqual(@as(usize, 1), arrived.added);
    try std.testing.expectEqual(@as(usize, 0), arrived.pending);

    const removed = try f.applyOk("{\"changes\":[{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"recipes/soup-v2.md\"}]}", .{});
    try std.testing.expectEqual(@as(usize, 1), removed.removed);
    try std.testing.expectEqual(@as(usize, 0), removed.documents);

    const gone = try f.applyOk("{\"changes\":[{\"op\":\"remove_root\",\"root_id\":\"home\"}]}", .{});
    try std.testing.expectEqual(@as(usize, 1), gone.roots_removed);
    try std.testing.expectEqual(@as(u64, 7), gone.generation);
    const unknown = try f.applyFail("{\"changes\":[{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"x.md\"}]}", .{});
    try std.testing.expect(std.mem.indexOf(u8, unknown.message, "undeclared root") != null);
}

test "S6-T92: today a move onto an occupied path replaces the file there and the report counts one moved and no removed" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    const roots = "[{\"root_id\":\"home\",\"kind\":\"host\"}]";
    const moving = "# Draft\n\nThe kestrel count for the orchard.\n";
    const replaced = "# Plan\n\nThe quincunx layout for the beds.\n";
    _ = try f.applyOk(try joinChanges(a, roots, &.{
        try add(a, "home", "draft.md", moving, ""),
        try add(a, "home", "plan.md", replaced, ""),
        try add(a, "home", "other.md", "# Other\n\nA ledger of seed packets.\n", ""),
    }), .{});
    // Before the move the word is found, and the chunk that holds it can be read.
    var replaced_id: []const u8 = "";
    {
        const scoped = try f.opened();
        try std.testing.expectEqual(@as(usize, 1), (try searchPaths(scoped, a, "quincunx", .{})).len);
        for (scoped.service.engine.documents) |document| {
            if (std.mem.eql(u8, document.path, "home/plan.md")) replaced_id = try a.dupe(u8, document.id);
        }
        try std.testing.expect((try scoped.readChunk(a, replaced_id, null, .{})) != null);
    }

    const report_of_move = try f.applyOk("{\"changes\":[{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"plan.md\",\"moved_from\":\"draft.md\"}]}", .{});
    try std.testing.expectEqual(@as(usize, 1), report_of_move.moved);
    try std.testing.expectEqual(@as(usize, 0), report_of_move.removed);
    try std.testing.expectEqual(@as(usize, 0), report_of_move.added);
    try std.testing.expectEqual(@as(usize, 0), report_of_move.changed);
    try std.testing.expectEqual(@as(usize, 1), report_of_move.unchanged);
    try std.testing.expectEqual(@as(usize, 0), report_of_move.rejected.len);
    try std.testing.expectEqual(@as(usize, 0), report_of_move.conflicts.len);
    try std.testing.expectEqual(@as(usize, 2), report_of_move.documents);

    const scoped = try f.opened();
    // Nothing of the replaced file answers.
    try std.testing.expectEqual(@as(usize, 0), (try searchPaths(scoped, a, "quincunx", .{})).len);
    switch (try scoped.find(a, .{ .query = "quincunx" }, .{})) {
        .ok => |answer| try std.testing.expectEqual(@as(usize, 0), answer.hits.len),
        .failed => return error.TestUnexpectedResult,
    }
    try std.testing.expect((try scoped.readChunk(a, replaced_id, null, .{})) == null);
    const service = scoped.service;
    for ([_][]const u8{ "quincunx", "kestrel" }, [_]usize{ 0, 1 }) |word, wanted| {
        const request = try std.fmt.allocPrint(a, "{{\"pattern\":\"{s}\"}}", .{word});
        const text = switch (try ops.scan(a, service, (try ops.parseObject(a, request)).ok, .{})) {
            .ok => |text| text,
            .failed => return error.TestUnexpectedResult,
        };
        const value = try std.json.parseFromSliceLeaky(std.json.Value, a, text, .{});
        const hits = value.object.get("hits").?.array.items;
        try std.testing.expectEqual(wanted, hits.len);
        if (wanted == 1) try std.testing.expectEqualStrings("plan.md", hits[0].object.get("path").?.string);
    }

    // The moved file answers under the new path, with its passages; the old path is gone.
    const found = try searchPaths(scoped, a, "kestrel", .{});
    try std.testing.expectEqual(@as(usize, 1), found.len);
    try std.testing.expectEqualStrings("home/plan.md", found[0]);
    var moved_chunks: usize = 0;
    for (scoped.service.engine.documents) |document| {
        try std.testing.expect(!std.mem.eql(u8, document.path, "home/draft.md"));
        if (!std.mem.eql(u8, document.path, "home/plan.md")) continue;
        moved_chunks += 1;
        try std.testing.expect(std.mem.indexOf(u8, document.text, "kestrel") != null);
        try std.testing.expect(std.mem.indexOf(u8, document.text, "quincunx") == null);
        try std.testing.expect((try scoped.readChunk(a, document.id, null, .{})) != null);
    }
    try std.testing.expectEqual(@as(usize, 1), moved_chunks);
    const files = try scoped.listFiles(a, .{}, null, null);
    try std.testing.expectEqual(@as(usize, 2), files.len);
    try std.testing.expectEqualStrings("other.md", files[0].path);
    try std.testing.expectEqualStrings("plan.md", files[1].path);
    switch (try scoped.readSpan(a, .{}, "home", "plan.md", 1, 3, 0)) {
        .ok => |span| try std.testing.expectEqualStrings(moving, span.text),
        .failed => return error.TestUnexpectedResult,
    }
    switch (try scoped.readSpan(a, .{}, "home", "draft.md", 1, 1, 0)) {
        .ok => return error.TestUnexpectedResult,
        .failed => |failure| try std.testing.expectEqual(source.Code.not_found, failure.code),
    }
    // The profile under the new path is the moved file's; the old path is refused.
    {
        const request = (try ops.parseObject(a, "{\"root_id\":\"home\",\"path\":\"plan.md\"}")).ok;
        const text = switch (try ops.profileOf(a, scoped.service, request, .{})) {
            .ok => |text| text,
            .failed => return error.TestUnexpectedResult,
        };
        const profile = (try std.json.parseFromSliceLeaky(std.json.Value, a, text, .{})).object.get("profile").?.object;
        try std.testing.expectEqualStrings(&hex(moving), profile.get("content_hash").?.string);
        // The stored part of the record: the title and the headings are the moved file's.
        try std.testing.expectEqualStrings("Draft", profile.get("title").?.string);
        const headings = profile.get("headings").?.array.items;
        try std.testing.expectEqual(@as(usize, 1), headings.len);
        try std.testing.expectEqualStrings("Draft", headings[0].string);
        var kestrel = false;
        for (profile.get("terms").?.array.items) |term| {
            try std.testing.expect(!std.mem.eql(u8, term.string, "quincunx"));
            if (std.mem.eql(u8, term.string, "kestrel")) kestrel = true;
        }
        try std.testing.expect(kestrel);
        const old = (try ops.parseObject(a, "{\"root_id\":\"home\",\"path\":\"draft.md\"}")).ok;
        switch (try ops.profileOf(a, scoped.service, old, .{})) {
            .ok => return error.TestUnexpectedResult,
            .failed => |failure| try std.testing.expectEqual(ops.Code.not_found, failure.code),
        }
    }
}

test "S6-T92: today a move onto an occupied path keeps the moved file's labels, not those of the file it replaces" {
    for ([_]bool{ true, false }) |moving_labelled| {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        const roots = "[{\"root_id\":\"home\",\"kind\":\"host\"}]";
        const moving = "# Draft\n\nThe kestrel count for the orchard.\n";
        _ = try f.applyOk(try joinChanges(a, roots, &.{
            try add(a, "home", "draft.md", moving, if (moving_labelled) "[\"adults\"]" else ""),
            try add(a, "home", "plan.md", "# Plan\n\nThe quincunx layout for the beds.\n", if (moving_labelled) "" else "[\"adults\"]"),
        }), .{});
        const moved = try f.applyOk("{\"changes\":[{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"plan.md\",\"moved_from\":\"draft.md\"}]}", .{});
        try std.testing.expectEqual(@as(usize, 1), moved.moved);
        try std.testing.expectEqual(@as(usize, 1), moved.documents);

        const scoped = try f.opened();
        for ([_]scope.Request{ .{}, .{ .principal_labels = &.{"adults"} } }) |caller| {
            const sees: usize = if (!moving_labelled or caller.principal_labels.len != 0) 1 else 0;
            for ([_][]const u8{ "kestrel", "quincunx" }, [_]usize{ sees, 0 }) |word, wanted| {
                try std.testing.expectEqual(wanted, (try searchPaths(scoped, a, word, caller)).len);
                switch (try scoped.find(a, .{ .query = word }, caller)) {
                    .ok => |answer| try std.testing.expectEqual(wanted, answer.hits.len),
                    .failed => return error.TestUnexpectedResult,
                }
                const scanned = try scoped.scan(a, .{ .pattern = word }, caller);
                try std.testing.expectEqual(wanted, scanned.outcome.ok.hits.len);
            }
            try std.testing.expectEqual(sees, (try scoped.listFiles(a, caller, null, null)).len);
            switch (try scoped.readSpan(a, caller, "home", "plan.md", 1, 3, 0)) {
                .ok => |span| {
                    try std.testing.expectEqual(@as(usize, 1), sees);
                    try std.testing.expectEqualStrings(moving, span.text);
                },
                .failed => |failure| {
                    try std.testing.expectEqual(@as(usize, 0), sees);
                    try std.testing.expectEqual(source.Code.not_found, failure.code);
                },
            }
        }
    }
}

test "S3-T3: a content hash mismatch rejects that change; the rest is published" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    const bad = try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"home\",\"path\":\"x.md\",\"content_base64\":\"{s}\",\"sha256\":\"{s}\"}}", .{ try b64(a, "real bytes\n"), &hex("other bytes\n") });
    const wrong_size = try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"home\",\"path\":\"y.md\",\"content_base64\":\"{s}\",\"size\":99}}", .{try b64(a, "four\n")});
    const not_utf8 = try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"home\",\"path\":\"z.md\",\"content_base64\":\"{s}\"}}", .{try b64(a, "\xff\xfe broken\n")});
    const good = try add(a, "home", "good.md", "# Good\n\nkept words\n", "");
    const result = try f.applyOk(try joinChanges(a, domain_roots, &.{ bad, wrong_size, not_utf8, good }), .{});
    try std.testing.expectEqual(@as(usize, 1), result.added);
    try std.testing.expectEqual(@as(usize, 3), result.rejected.len);
    try std.testing.expectEqualStrings("hash_mismatch", result.rejected[0].reason);
    try std.testing.expectEqualStrings("x.md", result.rejected[0].path);
    try std.testing.expectEqualStrings("size_mismatch", result.rejected[1].reason);
    try std.testing.expectEqualStrings("invalid_utf8", result.rejected[2].reason);
    const scoped = try f.opened();
    try std.testing.expectEqual(@as(usize, 0), (try searchPaths(scoped, a, "real", .{})).len);
    try std.testing.expectEqual(@as(usize, 1), (try searchPaths(scoped, a, "kept", .{})).len);
}

test "S4-T2 R5: a root whose path has a linked prefix is read, a link below the root is still refused" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try f.tmp.dir.createDirPath(io, "real/desk/notes");
    try f.tmp.dir.createDirPath(io, "elsewhere");
    const words = "harbour tide words\n";
    try f.tmp.dir.writeFile(io, .{ .sub_path = "real/desk/notes/words.txt", .data = words });
    try f.tmp.dir.writeFile(io, .{ .sub_path = "elsewhere/secret.txt", .data = "outside words\n" });
    // `alias` -> `real`: the declared root is `<tmp>/alias/desk`, the way a
    // root under `/tmp` or `/var` on macOS reaches its real folder.
    try f.tmp.dir.symLink(io, "real", "alias", .{});
    try f.tmp.dir.symLink(io, "../../elsewhere", "real/desk/linked", .{});
    const base = try f.tmp.dir.realPathFileAlloc(io, ".", a);
    const desk = try std.fmt.allocPrint(a, "{s}/alias/desk", .{base});
    const roots = try std.fmt.allocPrint(a, "[{{\"root_id\":\"desk\",\"kind\":\"local\",\"path\":\"{s}\"}}]", .{desk});
    const change = try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"notes/words.txt\",\"file\":\"{s}/notes/words.txt\",\"sha256\":\"{s}\"}}", .{ desk, &hex(words) });
    const applied = try f.applyOk(try joinChanges(a, roots, &.{change}), .{ .allow_file_reads = true });
    try std.testing.expectEqual(@as(usize, 1), applied.added);
    try std.testing.expectEqual(@as(usize, 0), applied.unreadable_paths.len);
    try std.testing.expectEqual(@as(u64, words.len), applied.bytes_read);
    const scoped = try f.opened();
    try std.testing.expectEqual(@as(usize, 1), (try searchPaths(scoped, a, "harbour", .{})).len);
    // Below the root nothing is followed.
    const linked = try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"s.txt\",\"file\":\"{s}/linked/secret.txt\",\"sha256\":\"{s}\"}}", .{ desk, &hex("outside words\n") });
    try std.testing.expectEqual(source.Code.invalid_argument, (try f.applyFail(try joinChanges(a, roots, &.{linked}), .{ .allow_file_reads = true })).code);
}

test "S3-T3: unsafe paths, a file outside its root, a symlink and disabled file reads are refused whole" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try f.tmp.dir.createDirPath(io, "desk/notes");
    try f.tmp.dir.createDirPath(io, "elsewhere");
    try f.tmp.dir.writeFile(io, .{ .sub_path = "desk/notes/words.txt", .data = "spelling words list\n" });
    try f.tmp.dir.writeFile(io, .{ .sub_path = "elsewhere/secret.txt", .data = "outside words\n" });
    try f.tmp.dir.symLink(io, "../elsewhere/secret.txt", "desk/link.txt", .{});
    try f.tmp.dir.symLink(io, "../elsewhere", "desk/linked", .{});
    const desk = try f.tmp.dir.realPathFileAlloc(io, "desk", a);
    const outside = try f.tmp.dir.realPathFileAlloc(io, "elsewhere/secret.txt", a);
    const roots = try std.fmt.allocPrint(a, "[{{\"root_id\":\"desk\",\"label\":\"Desk\",\"kind\":\"local\",\"path\":\"{s}\"}}]", .{desk});
    const words = "spelling words list\n";

    // A good batch first, so there is a generation to keep.
    const ok_change = try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"lists/words.txt\",\"file\":\"{s}/notes/words.txt\",\"sha256\":\"{s}\"}}", .{ desk, &hex(words) });
    const first = try f.applyOk(try joinChanges(a, roots, &.{ok_change}), .{ .allow_file_reads = true });
    try std.testing.expectEqual(@as(usize, 1), first.added);
    try std.testing.expectEqual(@as(u64, words.len), first.bytes_read);
    const before = try f.listing();

    const cases = [_][]const u8{
        // a `..` path, a NUL, a leading slash, an empty component
        try add(a, "desk", "../escape.md", "x\n", ""),
        try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"a\\u0000b.md\",\"content_base64\":\"{s}\"}}", .{try b64(a, "x\n")}),
        try add(a, "desk", "/abs.md", "x\n", ""),
        try add(a, "desk", "a//b.md", "x\n", ""),
        // a file outside the root, a symlinked file, a symlinked directory,
        // a `..` inside the file path
        try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"s.txt\",\"file\":\"{s}\",\"sha256\":\"{s}\"}}", .{ outside, &hex("outside words\n") }),
        try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"s.txt\",\"file\":\"{s}/link.txt\",\"sha256\":\"{s}\"}}", .{ desk, &hex("outside words\n") }),
        try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"s.txt\",\"file\":\"{s}/linked/secret.txt\",\"sha256\":\"{s}\"}}", .{ desk, &hex("outside words\n") }),
        try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"s.txt\",\"file\":\"{s}/notes/../../elsewhere/secret.txt\",\"sha256\":\"{s}\"}}", .{ desk, &hex("outside words\n") }),
        // both content fields, neither, `file` without sha256, non-strict base64
        try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"b.txt\",\"file\":\"{s}/notes/words.txt\",\"content_base64\":\"eA==\",\"sha256\":\"{s}\"}}", .{ desk, &hex(words) }),
        "{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"b.txt\"}",
        try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"b.txt\",\"file\":\"{s}/notes/words.txt\"}}", .{desk}),
        "{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"b.txt\",\"content_base64\":\"eA=\"}",
        "{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"b.txt\",\"content_base64\":\"eB==\"}",
        "{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"b.txt\",\"content_base64\":\"e A==\"}",
        // an unknown op, an unknown field, a bad root id, an undeclared root
        "{\"op\":\"rename\",\"root_id\":\"desk\",\"path\":\"b.txt\"}",
        "{\"op\":\"remove\",\"root_id\":\"desk\",\"path\":\"b.txt\",\"force\":true}",
        "{\"op\":\"remove\",\"root_id\":\"de/sk\",\"path\":\"b.txt\"}",
        "{\"op\":\"remove\",\"root_id\":\"vault\",\"path\":\"b.txt\"}",
    };
    for (cases) |case| {
        const refused = try f.applyFail(try joinChanges(a, roots, &.{ try add(a, "desk", "fine.md", "fine words\n", ""), case }), .{ .allow_file_reads = true });
        try std.testing.expectEqual(source.Code.invalid_argument, refused.code);
        try std.testing.expectEqualStrings(before, try f.listing());
    }
    // File reads disabled.
    const disabled = try f.applyFail(try joinChanges(a, roots, &.{ok_change}), .{});
    try std.testing.expect(std.mem.indexOf(u8, disabled.message, "file reads are not enabled") != null);
    // A root that is not local cannot take `file`; r-legacy is reserved.
    const icloud_roots = "[{\"root_id\":\"desk\",\"kind\":\"icloud\"}]";
    try std.testing.expectEqual(source.Code.invalid_argument, (try f.applyFail(try joinChanges(a, icloud_roots, &.{ok_change}), .{ .allow_file_reads = true })).code);
    try std.testing.expectEqual(source.Code.invalid_argument, (try f.applyFail("{\"roots\":[{\"root_id\":\"r-legacy\",\"kind\":\"local\"}],\"changes\":[]}", .{})).code);
    try std.testing.expectEqualStrings(before, try f.listing());
}

test "S3-T3: a batch over the caps is refused whole" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{try add(a, "home", "a.md", "alpha words\n", "")}), .{});
    const before = try f.listing();
    var many = std.ArrayList([]const u8).empty;
    for (0..apply.max_changes + 1) |i| try many.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"f{d}.md\"}}", .{i}));
    const over_count = try f.applyFail(try joinChanges(a, "[]", many.items), .{});
    try std.testing.expectEqual(source.Code.capacity, over_count.code);
    // Exactly 10,000 is accepted.
    _ = try f.applyOk(try joinChanges(a, "[]", many.items[0..apply.max_changes]), .{});
    const after_ok = try f.listing();
    const big = [_][]const u8{
        try add(a, "home", "b.md", "0123456789 0123456789\n", ""),
        try add(a, "home", "c.md", "0123456789 0123456789\n", ""),
    };
    const over_bytes = try f.applyFail(try joinChanges(a, "[]", &big), .{ .max_total_bytes = 30 });
    try std.testing.expectEqual(source.Code.capacity, over_bytes.code);
    try std.testing.expectEqualStrings(after_ok, try f.listing());
    // S6-T56 (CAP-28): 10,000 removes of files the index does not hold change nothing, so the
    // batch is accepted and writes nothing.
    try std.testing.expectEqualStrings(before, after_ok);
    // One file over max_file_bytes is too_large, not a refusal.
    const one = try f.applyOk(try joinChanges(a, "[]", big[0..1]), .{ .max_file_bytes = 10 });
    try std.testing.expectEqual(@as(usize, 1), one.too_large_paths.len);
    try std.testing.expectEqualStrings("b.md", one.too_large_paths[0].path);
}

test "S3-T3: a stale expect_generation is refused first, naming the current generation" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{try add(a, "home", "a.md", "alpha\n", "")}), .{});
    const before = try f.listing();
    const stale = try f.applyFail(try std.fmt.allocPrint(a, "{{\"expect_generation\":0,\"changes\":[{s}]}}", .{try add(a, "home", "b.md", "beta\n", "")}), .{});
    try std.testing.expectEqual(source.Code.invalid_argument, stale.code);
    try std.testing.expectEqualStrings("stale: generation is 1", stale.message);
    // Checked before the rest of the request: a stale and malformed request says stale.
    const both = try f.applyFail("{\"expect_generation\":7,\"changes\":[{\"op\":\"nope\"}],\"extra\":1}", .{});
    try std.testing.expectEqualStrings("stale: generation is 1", both.message);
    try std.testing.expectEqualStrings(before, try f.listing());
    const fresh = try f.applyOk(try std.fmt.allocPrint(a, "{{\"expect_generation\":1,\"changes\":[{s}]}}", .{try add(a, "home", "b.md", "beta\n", "")}), .{});
    try std.testing.expectEqual(@as(u64, 2), fresh.generation);
}

test "S3-T3: duplicate and conflicting changes apply in array order and are reported" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{try add(a, "home", "b.md", "beta words\n", "")}), .{});
    const changes = [_][]const u8{
        try add(a, "home", "a.md", "first words\n", ""),
        try add(a, "home", "a.md", "second words\n", ""),
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"b.md\"}",
        try add(a, "home", "b.md", "beta again\n", ""),
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"c.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"c.md\"}",
    };
    const result = try f.applyOk(try joinChanges(a, "[]", &changes), .{});
    try std.testing.expectEqual(@as(usize, 3), result.conflicts.len);
    try std.testing.expectEqualStrings("a.md", result.conflicts[0].path);
    try std.testing.expectEqual(apply.Op.add, result.conflicts[0].replaced);
    try std.testing.expectEqual(apply.Op.add, result.conflicts[0].by);
    try std.testing.expectEqualStrings("b.md", result.conflicts[1].path);
    try std.testing.expectEqual(apply.Op.remove, result.conflicts[1].replaced);
    try std.testing.expectEqualStrings("c.md", result.conflicts[2].path);
    try std.testing.expectEqual(@as(usize, 1), result.added);
    try std.testing.expectEqual(@as(usize, 1), result.changed);
    try std.testing.expectEqual(@as(usize, 0), result.removed);
    const scoped = try f.opened();
    try std.testing.expectEqual(@as(usize, 0), (try searchPaths(scoped, a, "first", .{})).len);
    try std.testing.expectEqual(@as(usize, 1), (try searchPaths(scoped, a, "second", .{})).len);
    try std.testing.expectEqual(@as(usize, 1), (try searchPaths(scoped, a, "again", .{})).len);
}

test "S3-T3: rename detection pairs equal hashes by sorted path and reports ambiguous moves" {
    const same = "# Same\n\nidentical words in two files\n";
    var outcomes: [2][]const u8 = undefined;
    for ([_]bool{ false, true }, 0..) |reversed, run| {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        _ = try f.applyOk(try joinChanges(a, domain_roots, &.{
            try add(a, "home", "x.md", same, ""),
            try add(a, "home", "y.md", same, ""),
            try add(a, "home", "keep.md", "kept words\n", ""),
        }), .{});
        const remove_x = "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"x.md\"}";
        const remove_y = "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"y.md\"}";
        const add_z = try add(a, "home", "z.md", same, "");
        const order: []const []const u8 = if (reversed) &.{ add_z, remove_y, remove_x } else &.{ remove_x, remove_y, add_z };
        const result = try f.applyOk(try joinChanges(a, "[]", order), .{});
        try std.testing.expectEqual(@as(usize, 1), result.moved);
        try std.testing.expectEqual(@as(usize, 1), result.removed);
        try std.testing.expectEqual(@as(usize, 0), result.added);
        try std.testing.expectEqual(@as(usize, 1), result.unchanged);
        try std.testing.expectEqual(@as(usize, 1), result.ambiguous_moves.len);
        const ambiguous = result.ambiguous_moves[0];
        try std.testing.expectEqual(@as(usize, 2), ambiguous.from.len);
        try std.testing.expectEqualStrings("x.md", ambiguous.from[0]);
        try std.testing.expectEqualStrings("y.md", ambiguous.from[1]);
        try std.testing.expectEqualStrings("x.md", ambiguous.pairs[0].from);
        try std.testing.expectEqualStrings("z.md", ambiguous.pairs[0].to);
        const state = (try incremental_state.load(a, io, f.out)).?;
        var moved_from: ?[]const u8 = null;
        for (state.files) |entry| if (std.mem.eql(u8, entry.path, "z.md")) {
            moved_from = entry.moved_from;
        };
        try std.testing.expectEqualStrings("x.md", moved_from.?);
        var out: std.Io.Writer.Allocating = .init(a);
        var json = std.json.Stringify{ .writer = &out.writer };
        try json.write(result.ambiguous_moves);
        outcomes[run] = try std.testing.allocator.dupe(u8, out.written());
    }
    defer for (outcomes) |o| std.testing.allocator.free(o);
    try std.testing.expectEqualStrings(outcomes[0], outcomes[1]);

    // One removed and one added with the same hash: a plain move, nothing ambiguous.
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{try add(a, "home", "old.md", same, "")}), .{});
    const plain = try f.applyOk(try joinChanges(a, "[]", &.{ "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"old.md\"}", try add(a, "home", "new.md", same, "") }), .{});
    try std.testing.expectEqual(@as(usize, 1), plain.moved);
    try std.testing.expectEqual(@as(usize, 0), plain.ambiguous_moves.len);
    // An explicit move from an unknown path is rejected.
    const unknown = try f.applyOk("{\"changes\":[{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"b.md\",\"moved_from\":\"nowhere.md\"}]}", .{});
    try std.testing.expectEqualStrings("move_source_unknown", unknown.rejected[0].reason);
}

test "S3-T3: a crash between the manifest and the state write leaves a readable generation; the next call reports unchanged" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{
        try add(a, "home", "a.md", "# A\n\nalpha words\n", ""),
        try add(a, "home", "b.md", "# B\n\nbeta words\n", ""),
    }), .{});
    const crash = try joinChanges(a, "[]", &.{try add(a, "home", "b.md", "# B\n\nbeta words, edited\n", "")});
    try std.testing.expectError(error.SimulatedCrash, apply.applyChanges(a, io, f.out, crash, .{ .fail_after_publish = true }));
    // The new generation is published and readable; the state names the old one.
    const scoped = try f.opened();
    try std.testing.expectEqual(@as(u64, 2), scoped.service.engine.generation);
    try std.testing.expectEqual(@as(usize, 1), (try searchPaths(scoped, a, "edited", .{})).len);
    // S4-T4: the pointer still names generation 1's section, which the
    // MANIFEST no longer binds, so it loads as nothing (never a stale state).
    try std.testing.expectEqual(@as(?u64, 1), incremental_state.recordedGeneration(a, io, f.out));
    try std.testing.expect((try incremental_state.load(a, io, f.out)) == null);
    // The host retries the same content: nothing changed since generation 2.
    const retry = try f.applyOk(try joinChanges(a, "[]", &.{
        try add(a, "home", "a.md", "# A\n\nalpha words\n", ""),
        try add(a, "home", "b.md", "# B\n\nbeta words, edited\n", ""),
    }), .{});
    try std.testing.expectEqual(@as(usize, 2), retry.unchanged);
    try std.testing.expectEqual(@as(usize, 0), retry.changed);
    try std.testing.expectEqual(@as(usize, 0), retry.added);
    try std.testing.expectEqual(@as(u64, 3), retry.generation);
    try std.testing.expectEqual(@as(u64, 3), (try incremental_state.load(a, io, f.out)).?.generation);
}

test "S3-T3: index_folder's root and host roots share an index; --update leaves host roots alone" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try f.tmp.dir.createDirPath(io, "folder/notes");
    var folder = try f.tmp.dir.openDir(io, "folder", .{ .iterate = true });
    defer folder.close(io);
    try folder.writeFile(io, .{ .sub_path = "notes/plan.md", .data = "# Plan\n\nThe walk plan for Saturday.\n" });
    const first = try indexer.indexFolderIncremental(a, io, folder, f.out, .v2, chunker.default_max_chars, chunker.default_overlap_lines, .{});
    try std.testing.expectEqual(@as(usize, 1), first.added);
    // A host root beside the folder root; a root id equal to a folder
    // directory would make record paths ambiguous and is refused.
    const collide = try f.applyFail(try joinChanges(a, "[{\"root_id\":\"notes\",\"kind\":\"host\"}]", &.{try add(a, "notes", "x.md", "x\n", "")}), .{});
    try std.testing.expect(std.mem.indexOf(u8, collide.message, "collides") != null);
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{try add(a, "home", "walk.md", "# Walk\n\nA walk by the canal.\n", "")}), .{});
    const second = try indexer.indexFolderIncremental(a, io, folder, f.out, .v2, chunker.default_max_chars, chunker.default_overlap_lines, .{});
    try std.testing.expectEqual(@as(usize, 1), second.unchanged);
    try std.testing.expectEqual(@as(usize, 0), second.removed);
    const scoped = try f.opened();
    const hits = try searchPaths(scoped, a, "walk", .{});
    try std.testing.expect(contains(hits, "notes/plan.md"));
    try std.testing.expect(contains(hits, "home/walk.md"));
    const legacy_only = try searchPaths(scoped, a, "walk", .{ .roots = &.{"r-legacy"} });
    try std.testing.expectEqual(@as(usize, 1), legacy_only.len);
    try std.testing.expectEqualStrings("notes/plan.md", legacy_only[0]);
    // The state is version 2 and names both roots.
    const state = (try incremental_state.load(a, io, f.out)).?;
    try std.testing.expectEqual(@as(u32, 2), state.version);
    try std.testing.expectEqual(@as(usize, 3), state.roots.len);
}

test "S3-T3: the report JSON carries every section 6 field" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    const result = try f.applyOk(try joinChanges(a, domain_roots, &.{try add(a, "home", "a.md", "alpha\n", "")}), .{});
    var out: std.Io.Writer.Allocating = .init(a);
    var json = std.json.Stringify{ .writer = &out.writer };
    try apply.writeReportJson(&json, result);
    const text = out.written();
    inline for (.{ "generation", "added", "changed", "removed", "moved", "pending", "unchanged", "too_large", "too_large_paths", "unreadable", "unreadable_paths", "rejected", "conflicts", "ambiguous_moves", "roots_removed", "budget_exhausted", "bytes_read", "ms" }) |name| {
        try std.testing.expect(std.mem.indexOf(u8, text, "\"" ++ name ++ "\":") != null);
    }
}

// ------------------------------------------------- the judgment pack (UC-007) ---

fn hitOverlaps(root_id: []const u8, path: []const u8, start: u32, end: u32, expected: std.json.ObjectMap) bool {
    return std.mem.eql(u8, root_id, expected.get("root_id").?.string) and std.mem.eql(u8, path, expected.get("path").?.string) and
        start <= expected.get("end_line").?.integer and expected.get("start_line").?.integer <= end;
}

const PackHit = struct { root_id: []const u8, path: []const u8, start_line: u32, end_line: u32 };

/// `words` as the lifecycle steps use it: BM25 over the scope, then only
/// chunks holding every analyzed query term (S3-T2 owns the real `find`).
fn packFind(a: std.mem.Allocator, scoped: service_module.ScopedService, query: []const u8, roots: ?[]const []const u8) ![]PackHit {
    const results = try a.alloc(hybrid.Result, 100);
    const evidence = try a.alloc(@import("core").engine.Evidence, 100);
    const found = try scoped.searchKnowledge(a, query, &.{}, .{ .retrieval_mode = .lexical, .top_k = 100 }, .{ .roots = roots }, results, evidence, null);
    const terms = try indexer.tokenize(a, .v2, query);
    var hits = std.ArrayList(PackHit).empty;
    const folder = scoped.service.folder.?;
    for (found, 0..) |item, i| {
        const tokens = try indexer.tokenize(a, .v2, item.content);
        var all = true;
        for (terms) |term| {
            var present = false;
            for (tokens) |token| if (std.mem.eql(u8, token, term)) {
                present = true;
            };
            all = all and present;
        }
        if (!all) continue;
        const root = folder.roots[folder.document_roots[results[i].document_index]];
        try hits.append(a, .{ .root_id = root.root_id, .path = scope.relativePath(root, item.path), .start_line = item.start_line, .end_line = item.end_line });
    }
    return hits.toOwnedSlice(a);
}

test "S3-T3: the family-folder lifecycle scenarios (UC-007 q11-q13) through apply_changes" {
    const pack = "../fixtures/family-folder";
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const judgments = try std.json.parseFromSliceLeaky(std.json.Value, a, try std.Io.Dir.cwd().readFileAlloc(io, pack ++ "/judgments.json", a, .unlimited), .{});
    var passed: usize = 0;
    for (judgments.object.get("scenarios").?.array.items) |scenario| {
        if (!std.mem.eql(u8, scenario.object.get("kind").?.string, "lifecycle")) continue;
        var f = try Fixture.init();
        defer f.deinit();
        // The three roots as `local` roots fed by `file` changes.
        var roots_json = std.ArrayList(u8).empty;
        var changes = std.ArrayList([]const u8).empty;
        try roots_json.append(a, '[');
        for (judgments.object.get("roots").?.array.items, 0..) |root_value, index| {
            const root_id = root_value.string;
            const folder_path = try std.Io.Dir.cwd().realPathFileAlloc(io, try std.fmt.allocPrint(a, "{s}/{s}", .{ pack, root_id }), a);
            if (index > 0) try roots_json.append(a, ',');
            try roots_json.print(a, "{{\"root_id\":\"{s}\",\"label\":\"{s}\",\"kind\":\"local\",\"retain_source\":true,\"path\":\"{s}\"}}", .{ root_id, root_id, folder_path });
            var folder = try std.Io.Dir.cwd().openDir(io, folder_path, .{ .iterate = true });
            defer folder.close(io);
            for (try indexer.collectCandidatePaths(a, io, folder)) |path| {
                const bytes = try folder.readFileAlloc(io, path, a, .unlimited);
                try changes.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"{s}\",\"path\":\"{s}\",\"file\":\"{s}/{s}\",\"sha256\":\"{s}\"}}", .{ root_id, path, folder_path, path, &hex(bytes) }));
            }
        }
        try roots_json.append(a, ']');
        const first = try f.applyOk(try joinChanges(a, roots_json.items, changes.items), .{ .allow_file_reads = true });
        try std.testing.expectEqual(changes.items.len, first.added);

        var ok = true;
        for (scenario.object.get("steps").?.array.items) |step_value| {
            const step = step_value.object;
            const op = step.get("op").?.string;
            if (std.mem.eql(u8, op, "apply_changes")) {
                var batch = std.ArrayList([]const u8).empty;
                for (step.get("changes").?.array.items) |change| {
                    if (change.object.get("text")) |text| {
                        try batch.append(a, try add(a, change.object.get("root_id").?.string, change.object.get("path").?.string, text.string, ""));
                    } else {
                        var out: std.Io.Writer.Allocating = .init(a);
                        var json = std.json.Stringify{ .writer = &out.writer };
                        try json.write(change);
                        try batch.append(a, out.written());
                    }
                }
                const result = try f.applyOk(try joinChanges(a, "[]", batch.items), .{});
                var it = step.get("expect_report").?.object.iterator();
                while (it.next()) |entry| {
                    const want: usize = @intCast(entry.value_ptr.integer);
                    const got: usize = inline for (.{ "added", "changed", "removed", "pending", "moved", "roots_removed" }) |name| {
                        if (std.mem.eql(u8, entry.key_ptr.*, name)) break @field(result, name);
                    } else return error.UnknownReportField;
                    if (want != got) ok = false;
                }
            } else if (std.mem.eql(u8, op, "find")) {
                var roots: ?[]const []const u8 = null;
                if (step.get("roots")) |value| {
                    const list = try a.alloc([]const u8, value.array.items.len);
                    for (value.array.items, list) |item, *slot| slot.* = item.string;
                    roots = list;
                }
                const hits = try packFind(a, try f.opened(), step.get("query").?.string, roots);
                if (step.get("expect_hits")) |expected| {
                    for (expected.array.items) |e| {
                        var any = false;
                        for (hits) |h| any = any or hitOverlaps(h.root_id, h.path, h.start_line, h.end_line, e.object);
                        ok = ok and any;
                    }
                    for (hits) |h| {
                        var any = false;
                        for (expected.array.items) |e| any = any or hitOverlaps(h.root_id, h.path, h.start_line, h.end_line, e.object);
                        ok = ok and any;
                    }
                }
                if (step.get("expect_hits_include")) |expected| for (expected.array.items) |e| {
                    var any = false;
                    for (hits) |h| any = any or hitOverlaps(h.root_id, h.path, h.start_line, h.end_line, e.object);
                    ok = ok and any;
                };
                if (step.get("expect_paths_include")) |paths| for (paths.array.items) |p| {
                    var any = false;
                    for (hits) |h| any = any or std.mem.eql(u8, h.path, p.string);
                    ok = ok and any;
                };
                if (step.get("expect_paths_exclude")) |paths| for (paths.array.items) |p| {
                    for (hits) |h| ok = ok and !std.mem.eql(u8, h.path, p.string);
                };
                if (step.get("expect_empty") != null) ok = ok and hits.len == 0;
            } else if (std.mem.eql(u8, op, "index_status")) {
                const status = try (try f.opened()).indexStatus(a, .{});
                const expect = step.get("expect").?.object;
                if (expect.get("pending_paths")) |expected| {
                    ok = ok and expected.array.items.len == status.pending_paths.len;
                    for (expected.array.items, 0..) |e, i| {
                        if (i >= status.pending_paths.len) break;
                        ok = ok and std.mem.eql(u8, e.object.get("path").?.string, status.pending_paths[i].path) and
                            std.mem.eql(u8, e.object.get("root_id").?.string, status.pending_paths[i].root_id);
                    }
                }
                if (expect.get("roots")) |expected| {
                    ok = ok and expected.array.items.len == status.roots.len;
                    for (expected.array.items, 0..) |e, i| {
                        if (i < status.roots.len) ok = ok and std.mem.eql(u8, e.string, status.roots[i].root_id);
                    }
                }
                if (expect.get("no_trace_of_roots")) |gone| for (gone.array.items) |g| {
                    const state = (try incremental_state.load(a, io, f.out)).?;
                    for (state.roots) |root| ok = ok and !std.mem.eql(u8, root.root_id, g.string);
                    for (state.files) |file| ok = ok and !std.mem.eql(u8, file.root_id, g.string);
                    const scoped = try f.opened();
                    for (scoped.service.engine.documents) |document| ok = ok and !std.mem.startsWith(u8, document.path, g.string);
                    for (try scoped.listFiles(a, .{}, null, null)) |file| ok = ok and !std.mem.eql(u8, file.root_id, g.string);
                };
            } else return error.UnknownStep;
        }
        if (!ok) std.debug.print("lifecycle scenario {s} failed\n", .{scenario.object.get("id").?.string});
        try std.testing.expect(ok);
        passed += 1;
    }
    try std.testing.expectEqual(@as(usize, 3), passed);
    std.debug.print("S3-T3 family-folder lifecycle through apply_changes: {d}/3 scenarios\n", .{passed});
}

test "S3-T3: find and index_status say pending_files and truncated, over the visible scope only" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{
        try add(a, "home", "notes.md", "# Notes\n\nthe canal walk\n", ""),
        try std.fmt.allocPrint(a, "{{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"later.md\",\"size\":10}}", .{}),
        try std.fmt.allocPrint(a, "{{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"secret.md\",\"size\":10,\"required_labels\":[\"adults\"]}}", .{}),
    }), .{});
    {
        const scoped = try f.opened();
        const answer = (try scoped.find(a, .{ .query = "canal" }, .{})).ok;
        try std.testing.expectEqual(@as(usize, 1), answer.hits.len);
        try std.testing.expectEqualStrings("home", answer.hits[0].root_id);
        try std.testing.expectEqualStrings("notes.md", answer.hits[0].path);
        try std.testing.expectEqual(@as(usize, 1), answer.pending_files); // the labelled one is hidden
        try std.testing.expect(!answer.truncated);
        try std.testing.expectEqual(@as(usize, 2), (try scoped.find(a, .{ .query = "canal" }, .{ .principal_labels = &.{"adults"} })).ok.pending_files);
        try std.testing.expectEqual(@as(usize, 0), (try scoped.find(a, .{ .query = "canal" }, .{ .roots = &.{"school"} })).ok.pending_files);
    }
    // A file over max_file_bytes is skipped: results over its root are truncated
    // until the path changes again; a hidden skipped file does not show.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{
        try add(a, "home", "big.md", "0123456789 0123456789 0123456789\n", "[\"adults\"]"),
    }), .{ .max_file_bytes = 10 });
    {
        const scoped = try f.opened();
        try std.testing.expect(!(try scoped.find(a, .{ .query = "canal" }, .{})).ok.truncated);
        try std.testing.expect((try scoped.find(a, .{ .query = "canal" }, .{ .principal_labels = &.{"adults"} })).ok.truncated);
        try std.testing.expect((try scoped.indexStatus(a, .{ .principal_labels = &.{"adults"} })).truncated);
    }
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "plain.md", "plain\n", "")}), .{ .max_file_bytes = 10 });
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "huge.md", "0123456789 0123456789 0123456789\n", "")}), .{ .max_file_bytes = 10 });
    try std.testing.expect((try (try f.opened()).find(a, .{ .query = "canal" }, .{})).ok.truncated);
    try std.testing.expect(!(try (try f.opened()).find(a, .{ .query = "canal" }, .{ .roots = &.{"school"} })).ok.truncated);
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "huge.md", "small now\n", "")}), .{});
    try std.testing.expect(!(try (try f.opened()).find(a, .{ .query = "canal" }, .{})).ok.truncated);
}

/// S4-T11 ruling 2: the current generation's `lexical-N.hyblex` is byte
/// for byte what `lexical_build.buildPositional` gives over its documents'
/// tokens (every document re-tokenized: the oracle shares no code with the
/// writer's merge), in the format the writer publishes (`HYBLEX03` since
/// S6-T4). Returns that fresh index.
fn expectFreshParity(f: *Fixture) !@import("core").postings.Index {
    const a = f.arena();
    const scoped = try f.opened();
    const engine = scoped.service.engine;
    const lists = try a.alloc([]const @import("core").analysis.PositionedToken, engine.documents.len);
    for (engine.documents, lists) |document, *list| list.* = try indexer.tokenizePositioned(a, .v2, document.text);
    const fresh = try lexical_build.buildPositional(a, engine.documents, lists);
    const expected = try @import("core").lexical_segment.encodeV3Alloc(a, fresh);
    const metadata = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    try std.testing.expectEqualSlices(u8, expected, try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited));
    try std.testing.expect(metadata.has_positions);
    // S4-T11 ruling 3: the source section is what `source.encode` gives
    // over its files' bytes, every file hashed and scanned afresh.
    if (metadata.hasSource()) {
        // S6-T7: `HYBSRC02` over the generation's documents: each file
        // rebuilt, then located afresh.
        const written = try f.out.readFileAlloc(io, metadata.source_file, a, .unlimited);
        const section = (try snapshot_open.openSource(a, io, f.out)).source.?;
        const files = try a.alloc(source.InputFile, section.file_count);
        for (files, section.v2.?.files, 0..) |*file, bound, index| {
            const entry = section.file(index);
            file.* = .{ .path = entry.path, .bytes = try source.entryBytes(section, a, entry), .first_chunk = bound.first, .chunk_count = bound.chunks };
        }
        try std.testing.expectEqualSlices(u8, try @import("core").source_v2.encodeMarked(a, files, section.v2.?.documents, source.NoMarks{}), written);
    }
    return fresh;
}

/// The postings of `term` in `index` (sorted dictionary), as new document
/// paths in posting order.
fn termPaths(a: std.mem.Allocator, f: *Fixture, index: @import("core").postings.Index, term: []const u8) ![]const []const u8 {
    const scoped = try f.opened();
    for (index.terms) |entry| {
        if (!std.mem.eql(u8, entry.term, term)) continue;
        const paths = try a.alloc([]const u8, entry.postings_length);
        for (index.postings[entry.postings_start..][0..entry.postings_length], paths) |posting, *path| path.* = scoped.service.engine.documents[posting.document_index].path;
        return paths;
    }
    return &.{};
}

fn hasTerm(index: @import("core").postings.Index, term: []const u8) bool {
    for (index.terms) |entry| if (std.mem.eql(u8, entry.term, term)) return true;
    return false;
}

test "S3-T3: a generation carrying unchanged documents has the lexical section a fresh positional build gives" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{
        try add(a, "home", "a.md", "# A\n\nThe canal boat, the canal lock and Café rocks.\n", ""),
        try add(a, "home", "b.txt", "the the the boat\nboat lock\n", ""),
        try add(a, "school", "c.md", "# C\n\nபள்ளி விடுமுறை and a lock\n", ""),
    }), .{});
    _ = try f.applyOk(try joinChanges(a, "[]", &.{
        try add(a, "home", "b.txt", "a new boat with ducks\n", ""),
        "{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"z/a.md\",\"moved_from\":\"a.md\"}",
    }), .{});
    _ = try expectFreshParity(&f);
}

fn sections(a: std.mem.Allocator, title: []const u8, count: usize, words: []const u8) ![]const u8 {
    var out = std.ArrayList(u8).empty;
    // Letters, not digits, number the sections: "000" must sort first.
    const marks = "abcdefghij";
    for (0..count) |i| try out.print(a, "# {s} part {c}\n\nSection {c} of {s} keeps {s} and lantern{c}.\n\n", .{ title, marks[i], marks[i], title, words, marks[i] });
    return out.toOwnedSlice(a);
}

test "S4-T11 ruling 2: the carried merge writes a fresh build's lexical section at every step" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{
        try add(a, "home", "a.md", try sections(a, "alpha", 3, "canal boat lantern"), ""),
        try add(a, "home", "b.txt", "the the the boat\nboat lock lantern\n", ""),
        try add(a, "home", "m.md", "# M\n\nmiddle file with a canal lantern\n", ""),
        try add(a, "home", "p.md", "# P\n\nlantern in the middle of the list\n", ""),
        try add(a, "home", "q.md", "# Q\n\nlantern after the middle\n", ""),
        try add(a, "home", "zeta.md", "# Zeta\n\nthe last file speaks of quokka and boats\n", ""),
        try add(a, "school", "c.md", "# C\n\nபள்ளி விடுமுறை and a lock, wombat\n", ""),
    }), .{});
    const first = try expectFreshParity(&f);
    try std.testing.expect(hasTerm(first, "wombat"));

    // A changed file whose chunk count grows, then one whose count shrinks.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "a.md", try sections(a, "alpha", 6, "canal boat lantern"), "")}), .{});
    _ = try expectFreshParity(&f);
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "a.md", try sections(a, "alpha", 2, "canal boat"), "")}), .{});
    _ = try expectFreshParity(&f);

    // A term's carried postings interleaved with a fresh document's posting
    // in the middle of its list (the section-4 cursor splits there).
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "p.md", "# P\n\nlantern lantern twice now, in the middle\n", "")}), .{});
    {
        const index = try expectFreshParity(&f);
        const paths = try termPaths(a, &f, index, "lantern");
        try std.testing.expectEqual(@as(usize, 4), paths.len);
        try std.testing.expectEqualStrings("p.md", paths[2][paths[2].len - 4 ..]);
    }

    // A deleted file.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{"{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"b.txt\"}"}), .{});
    _ = try expectFreshParity(&f);

    // Renames (moved_from) to paths that sort elsewhere: the last file to
    // the front, a middle file to the end.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{
        "{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"0first.md\",\"moved_from\":\"zeta.md\"}",
        "{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"zz/m.md\",\"moved_from\":\"m.md\"}",
    }), .{});
    _ = try expectFreshParity(&f);

    // A term that disappears from the corpus.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "school", "c.md", "# C\n\nபள்ளி விடுமுறை and a lock\n", "")}), .{});
    try std.testing.expect(!hasTerm(try expectFreshParity(&f), "wombat"));

    // A new term before every previous term, and one after every one.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "q.md", "# Q\n\n000 lantern after the middle\n", "")}), .{});
    {
        const index = try expectFreshParity(&f);
        try std.testing.expectEqualStrings("000", index.terms[0].term);
    }
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "p.md", "# P\n\nlantern 힣힣 in the middle\n", "")}), .{});
    {
        const index = try expectFreshParity(&f);
        try std.testing.expectEqualStrings("힣힣", index.terms[index.terms.len - 1].term);
    }

    // Several changed files in one batch (a change, an add, a remove, a
    // move and another change).
    _ = try f.applyOk(try joinChanges(a, "[]", &.{
        try add(a, "home", "a.md", try sections(a, "alpha", 4, "boat quokka"), ""),
        try add(a, "home", "new.md", "# New\n\nan added file with canal boats\n", ""),
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"q.md\"}",
        "{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"b2.md\",\"moved_from\":\"0first.md\"}",
        try add(a, "school", "c.md", "# C\n\nwombat returns\n", ""),
    }), .{});
    try std.testing.expect(hasTerm(try expectFreshParity(&f), "wombat"));

    // The last files deleted: the empty generation.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"a.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"new.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"p.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"b2.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"zz/m.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"school\",\"path\":\"c.md\"}",
    }), .{});
    {
        const index = try expectFreshParity(&f);
        try std.testing.expectEqual(@as(usize, 0), index.document_lengths.len);
    }
    // And a file again after it.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "again.md", "# Again\n\ncanal\n", "")}), .{});
    _ = try expectFreshParity(&f);
}

test "S4-T11 ruling 2: a HYBLEX01 previous generation takes the fresh path and upgrades" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{
        try add(a, "home", "a.md", try sections(a, "alpha", 3, "canal boat lantern"), ""),
        try add(a, "home", "b.txt", "the the the boat\nboat lock lantern\n", ""),
        try add(a, "school", "c.md", "# C\n\nபள்ளி விடுமுறை and a lock\n", ""),
    }), .{});
    // Generation 1's lexical section re-written as HYBLEX01 (no positions)
    // and the manifest re-bound to it.
    const lexical_segment = @import("core").lexical_segment;
    var metadata = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    const encoded = try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited);
    var index = try lexical_segment.decodeWith(encoded, try a.alloc(@import("core").postings.TermEntry, metadata.term_count), try a.alloc(@import("core").postings.Posting, metadata.posting_count), try a.alloc(u32, metadata.document_count), .{ .term_text_allocator = a });
    index.positions = null;
    index.sorted_terms = false;
    const v1 = try lexical_segment.encode(index, try a.alloc(u8, try lexical_segment.encodedLength(index)));
    try std.testing.expectEqualStrings(lexical_segment.magic, v1[0..8]);
    try f.out.writeFile(io, .{ .sub_path = metadata.lexical_file, .data = v1 });
    metadata.lexical_bytes = v1.len;
    metadata.lexical_checksum = std.mem.readInt(u64, v1[lexical_segment.header_length - 8 ..][0..8], .little);
    metadata.has_positions = false;
    metadata.lexical_v3 = false;
    try f.out.writeFile(io, .{ .sub_path = "MANIFEST", .data = try manifest.encode(metadata, try a.alloc(u8, try manifest.encodedLength(metadata))) });
    try std.testing.expect(!(try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited))).has_positions);

    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "b.txt", "a new boat with ducks\n", "")}), .{});
    _ = try expectFreshParity(&f);
}

test "committed recovery state preserves own labels, hashes, mtimes, pending and moves without cache" {
    var f = try Fixture.init(); defer f.deinit();
    const a = f.arena();
    const initial = try joinChanges(a, "[{\"root_id\":\"home\",\"kind\":\"host\",\"retain_source\":false,\"required_labels\":[\"shared\"]}]", &.{
        try add(a, "home", "note.md", "copper recovery evidence", "[\"shared\"]"),
        try add(a, "home", "empty.txt", "", "[\"shared\"]"),
        "{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"waiting.txt\",\"size\":123,\"mtime_ms\":77,\"required_labels\":[\"shared\"]}",
    });
    _ = try f.applyOk(initial, .{});
    // S4-T2 R3: the committed state is the generation's own section, bound
    // by the manifest (flag bit 4), not a copy inside `meta`.
    const first = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    try std.testing.expectEqualStrings("state-1.hybstate", first.state.?.file);
    try std.testing.expect(std.mem.indexOf(u8, first.meta, "recovery_state") == null);
    const moved = "{\"changes\":[{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"moved.md\",\"moved_from\":\"note.md\",\"mtime_ms\":999}]}";
    try std.testing.expectError(error.SimulatedCrash, apply.applyChanges(a, io, f.out, moved, .{ .fail_after_publish = true }));
    // Neither the host bytes nor a matching mutable state are available.
    try f.out.deleteFile(io, incremental_state.state_file);
    _ = try f.applyOk("{\"changes\":[]}", .{});
    const recovered = (try incremental_state.load(a, io, f.out)).?;
    try std.testing.expectEqual(@as(usize, 3), recovered.files.len);
    for (recovered.files) |file| {
        try std.testing.expectEqual(@as(usize, 1), file.required_labels.len);
        try std.testing.expectEqualStrings("shared", file.required_labels[0]);
        if (std.mem.eql(u8, file.path, "moved.md")) {
            try std.testing.expectEqualStrings("note.md", file.moved_from.?);
            try std.testing.expectEqual(@as(i64, 999), file.mtime_ms.?);
            try std.testing.expect(file.hash.len == 64);
        } else if (std.mem.eql(u8, file.path, "waiting.txt")) {
            try std.testing.expectEqual(@as(i64, 77), file.mtime_ms.?);
            try std.testing.expectEqual(incremental_state.Status.pending, file.status);
        }
    }
    // Removing an inherited requirement must not strip an identical own label.
    _ = try f.applyOk("{\"roots\":[{\"root_id\":\"home\",\"required_labels\":[]}],\"changes\":[]}", .{});
    const scoped = try f.opened();
    const hidden = try searchPaths(scoped, a, "copper", .{});
    try std.testing.expectEqual(@as(usize, 0), hidden.len);
    // A corrupt compatibility cache also cannot replace committed authority.
    try f.out.writeFile(io, .{ .sub_path = incremental_state.state_file, .data = "not json" });
    const recovered_report = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "moved.md", "copper recovery evidence", "[\"shared\"]")}), .{});
    try std.testing.expect(recovered_report.unchanged >= 1);
}

test "S4-T2 R3: a damaged recovery-state section refuses the write and readers still open" {
    var f = try Fixture.init(); defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, "[{\"root_id\":\"home\",\"kind\":\"host\"}]", &.{try add(a, "home", "note.md", "copper harbour evidence", "[]")}), .{});
    const metadata = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    const bound = metadata.state.?;
    const original = try f.out.readFileAlloc(io, bound.file, a, .unlimited);
    try std.testing.expectEqual(bound.bytes, original.len);
    const next = "{\"changes\":[]}";

    // One flipped payload byte: the checksum no longer matches.
    const flipped = try a.dupe(u8, original);
    flipped[flipped.len - 2] ^= 0x01;
    try f.out.writeFile(io, .{ .sub_path = bound.file, .data = flipped });
    const before = try f.listing();
    try std.testing.expectError(error.StateSectionChecksumMismatch, apply.applyChanges(a, io, f.out, next, .{}));
    try std.testing.expectEqualStrings(before, try f.listing());
    // The reader never reads the section: the generation opens and answers.
    const scoped = try f.opened();
    try std.testing.expectEqual(@as(usize, 1), (try searchPaths(scoped, a, "copper", .{})).len);

    // A short file: the size no longer matches the manifest.
    try f.out.writeFile(io, .{ .sub_path = bound.file, .data = original[0 .. original.len - 1] });
    try std.testing.expectError(error.StateSectionSizeMismatch, apply.applyChanges(a, io, f.out, next, .{}));
    // A flipped magic byte with the size kept: the header is refused.
    const bad_magic = try a.dupe(u8, original);
    bad_magic[0] = 'X';
    try f.out.writeFile(io, .{ .sub_path = bound.file, .data = bad_magic });
    try std.testing.expectError(error.InvalidStateSection, apply.applyChanges(a, io, f.out, next, .{}));

    // Restored, the next write succeeds and binds its own state section;
    // pruning removes the superseded one with its generation.
    try f.out.writeFile(io, .{ .sub_path = bound.file, .data = original });
    // S6-T56 (CAP-28): the write changes a file, or it would keep the generation.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "second.md", "amber lantern evidence", "[]")}), .{ .keep_generations = 1 });
    const after = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    try std.testing.expect(after.generation > metadata.generation);
    try std.testing.expect(!std.mem.eql(u8, after.state.?.file, bound.file));
    try std.testing.expectError(error.FileNotFound, f.out.statFile(io, bound.file, .{}));
}

test "restricted writers cannot change root policy, hidden files or labels" {
    var f = try Fixture.init(); defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, two_roots, &.{ try add(a, "home", "public.md", "public copper", "[]"), try add(a, "home", "secret.md", "secret gold", "[\"secret\"]") }), .{});
    const options = apply.Options{ .write_roots = &.{"home"}, .write_labels = &.{} };
    const before = try f.listing();
    for ([_][]const u8{
        "{\"roots\":[{\"root_id\":\"home\",\"required_labels\":[]}],\"changes\":[]}",
        "{\"changes\":[{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"secret.md\"}]}",
        "{\"changes\":[{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"secret.md\",\"moved_from\":\"public.md\"}]}",
        "{\"changes\":[{\"op\":\"remove_root\",\"root_id\":\"home\"}]}",
        "{\"changes\":[{\"op\":\"remove_root\",\"root_id\":\"school\"}]}",
    }) |request| {
        _ = try f.applyFail(request, options);
        try std.testing.expectEqualStrings(before, try f.listing());
    }
    const changed = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "public.md", "public silver", "[]")}), options);
    try std.testing.expectEqual(@as(usize, 1), changed.changed);
}

// --- S4-T4 ruling 2: INDEX-STATE.json as a pointer to the bound section ---

const pointer_roots = "[{\"root_id\":\"home\",\"kind\":\"host\",\"retain_source\":false}]";

/// Generation 1 of a root whose bytes are not retained: a file with its own
/// label, a plain file and a pending file with an mtime. Only the committed
/// state knows the first file's hash and the pending file's mtime.
fn pointerFixture(f: *Fixture) !void {
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, pointer_roots, &.{
        try add(a, "home", "note.md", "copper recovery evidence", "[\"family\"]"),
        try add(a, "home", "plain.md", "tin harbour notes", ""),
        "{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"waiting.txt\",\"size\":123,\"mtime_ms\":77}",
    }), .{});
}

fn stateEntry(state: incremental_state.State, path: []const u8) ?incremental_state.Entry {
    for (state.files) |entry| if (std.mem.eql(u8, entry.path, path)) return entry;
    return null;
}

/// The current state (through the pointer) still carries what only the
/// committed state knew.
fn expectCommittedDetails(f: *Fixture) !void {
    const state = (try incremental_state.load(f.arena(), io, f.out)).?;
    try std.testing.expectEqual(@as(usize, 3), state.files.len);
    const note = stateEntry(state, "note.md").?;
    try std.testing.expectEqualStrings(&hex("copper recovery evidence"), note.hash);
    try std.testing.expectEqual(@as(usize, 1), note.required_labels.len);
    try std.testing.expectEqualStrings("family", note.required_labels[0]);
    const waiting = stateEntry(state, "waiting.txt").?;
    try std.testing.expectEqual(incremental_state.Status.pending, waiting.status);
    try std.testing.expectEqual(@as(?i64, 77), waiting.mtime_ms);
}

test "S4-T4 R2: INDEX-STATE.json is a version 3 pointer to the bound section, and loads through it" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try pointerFixture(&f);
    try std.testing.expectEqualStrings(
        "{\"state_version\":3,\"generation\":1,\"analyzer_id\":\"analyzer-v2\",\"state_file\":\"state-1.hybstate\"}",
        try f.out.readFileAlloc(io, incremental_state.state_file, a, .unlimited),
    );
    try expectCommittedDetails(&f);
    try std.testing.expectEqual(@as(?u64, 1), incremental_state.recordedGeneration(a, io, f.out));
    // A changed file: the next generation's pointer names its own section.
    const next = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "plain.md", "tin harbour notes, edited", "")}), .{});
    try std.testing.expectEqual(@as(usize, 1), next.changed);
    try std.testing.expectEqualStrings(
        "{\"state_version\":3,\"generation\":2,\"analyzer_id\":\"analyzer-v2\",\"state_file\":\"state-2.hybstate\"}",
        try f.out.readFileAlloc(io, incremental_state.state_file, a, .unlimited),
    );
    try expectCommittedDetails(&f);
}

test "S4-T4 R2: with the pointer deleted, the bound section carries the state into the next generation" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try pointerFixture(&f);
    try f.out.deleteFile(io, incremental_state.state_file);
    const next = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "plain.md", "tin harbour notes, edited", "")}), .{});
    try std.testing.expectEqual(@as(u64, 2), next.generation);
    try std.testing.expectEqual(@as(usize, 1), next.changed);
    try std.testing.expect(next.recovered == null);
    try expectCommittedDetails(&f);
}

test "S4-T4 R2: a pointer corrupted at any byte is never trusted over the bound section" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try pointerFixture(&f);
    const original = try f.out.readFileAlloc(io, incremental_state.state_file, a, .unlimited);
    for (0..original.len) |at| {
        // Each round starts from a fresh pointer (the last update wrote one).
        const pointer = try f.out.readFileAlloc(io, incremental_state.state_file, a, .unlimited);
        if (at >= pointer.len) break;
        const corrupted = try a.dupe(u8, pointer);
        corrupted[at] ^= 0x01;
        try f.out.writeFile(io, .{ .sub_path = incremental_state.state_file, .data = corrupted });
        const before = (try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited))).generation;
        const next = try f.applyOk("{\"changes\":[]}", .{ .keep_generations = 1 });
        try std.testing.expect(next.generation > before);
        try std.testing.expectEqual(@as(usize, 2), next.unchanged);
        try std.testing.expect(next.recovered == null);
        try expectCommittedDetails(&f);
    }
}

test "S4-T4 R2: a pointer to a section the MANIFEST does not bind loads as null; the writer reconstructs" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try pointerFixture(&f);
    // The section the pointer names is intact, but a MANIFEST that binds no
    // state (as a generation older than v2.2 has) does not vouch for it.
    const bound = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    var unbound = bound;
    unbound.state = null;
    unbound.state_v3 = false; // S6-T9: bit 8 needs a bound state (M1)
    const buffer = try a.alloc(u8, try manifest.encodedLength(unbound));
    try publication.writeAtomicFile(f.out, io, publication.current_manifest_file, try manifest.encode(unbound, buffer), true);
    try std.testing.expect((try incremental_state.load(a, io, f.out)) == null);
    try std.testing.expectEqual(@as(?u64, 1), incremental_state.recordedGeneration(a, io, f.out));
    // A pointer naming a section that does not exist, or another generation's.
    try f.out.writeFile(io, .{ .sub_path = incremental_state.state_file, .data = "{\"state_version\":3,\"generation\":1,\"analyzer_id\":\"analyzer-v2\",\"state_file\":\"state-9.hybstate\"}" });
    try std.testing.expect((try incremental_state.load(a, io, f.out)) == null);
    try f.out.writeFile(io, .{ .sub_path = incremental_state.state_file, .data = "{\"state_version\":3,\"generation\":1,\"analyzer_id\":\"analyzer-v2\",\"state_file\":\"state-1.hybstate\"}" });

    // The writer falls back to the conservative reconstruction: the update
    // succeeds, and what only the pointed-at section knew is not used.
    const next = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "plain.md", "tin harbour notes, edited", "")}), .{});
    try std.testing.expectEqual(@as(u64, 2), next.generation);
    const state = (try incremental_state.load(a, io, f.out)).?;
    try std.testing.expectEqual(@as(usize, 3), state.files.len);
    try std.testing.expectEqualStrings("", stateEntry(state, "note.md").?.hash);
    try std.testing.expectEqual(@as(?i64, null), stateEntry(state, "waiting.txt").?.mtime_ms);
    try std.testing.expectEqualStrings("{\"state_version\":3,\"generation\":2,\"analyzer_id\":\"analyzer-v2\",\"state_file\":\"state-2.hybstate\"}", try f.out.readFileAlloc(io, incremental_state.state_file, a, .unlimited));
}

test "S4-T4 R2: a version 2 INDEX-STATE.json (an older writer's) still loads and feeds the next writer" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try pointerFixture(&f);
    const committed = (try incremental_state.load(a, io, f.out)).?;
    // What 0.3.0 wrote beside the same generation: the full version 2 file.
    try incremental_state.save(io, f.out, a, committed);
    try std.testing.expect(std.mem.startsWith(u8, try f.out.readFileAlloc(io, incremental_state.state_file, a, .unlimited), "{\"state_version\":2,"));
    try std.testing.expectEqual(@as(?u64, 1), incremental_state.recordedGeneration(a, io, f.out));
    try expectCommittedDetails(&f);
    _ = try f.applyOk("{\"changes\":[]}", .{});
    try std.testing.expect(std.mem.startsWith(u8, try f.out.readFileAlloc(io, incremental_state.state_file, a, .unlimited), "{\"state_version\":3,"));
    try expectCommittedDetails(&f);
}

// --- S4-T4 ruling 3: the binary state section (HYBSTA02) ---

test "S4-T4 R3: writers publish HYBSTA03 (S6-T9; HYBSTA02 before); a HYBSTA01 section (0.3.0's) is still read" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try pointerFixture(&f);
    const metadata = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    const section = try f.out.readFileAlloc(io, metadata.state.?.file, a, .unlimited);
    try std.testing.expectEqualStrings("HYBSTA03", section[0..8]);
    // The same generation as 0.3.0 wrote it: the JSON section, bound by the
    // manifest, and a full version 2 INDEX-STATE.json.
    const committed = (try incremental_state.load(a, io, f.out)).?;
    const json_section = try @import("core").state_section.encode(a, try incremental_state.encode(a, committed));
    try std.testing.expect(json_section.len > section.len);
    try f.out.writeFile(io, .{ .sub_path = metadata.state.?.file, .data = json_section });
    const rebound = try manifest.withState(metadata, metadata.state.?.file, json_section);
    const buffer = try a.alloc(u8, try manifest.encodedLength(rebound));
    try publication.writeAtomicFile(f.out, io, publication.current_manifest_file, try manifest.encode(rebound, buffer), true);
    try incremental_state.save(io, f.out, a, committed);
    try expectCommittedDetails(&f);
    const next = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "plain.md", "tin harbour notes, edited", "")}), .{});
    try std.testing.expectEqual(@as(usize, 1), next.changed);
    try std.testing.expectEqual(@as(usize, 1), next.unchanged);
    try expectCommittedDetails(&f);
    const after = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    try std.testing.expectEqualStrings("HYBSTA03", (try f.out.readFileAlloc(io, after.state.?.file, a, .unlimited))[0..8]);
}

test "S4-T4 R3: a flipped byte anywhere in a HYBSTA02 section refuses the write with a stated code; readers still open" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try pointerFixture(&f);
    const metadata = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    const name = metadata.state.?.file;
    const original = try f.out.readFileAlloc(io, name, a, .unlimited);
    const next = "{\"changes\":[]}";
    for (0..original.len) |at| {
        const flipped = try a.dupe(u8, original);
        flipped[at] ^= 0x01;
        try f.out.writeFile(io, .{ .sub_path = name, .data = flipped });
        const before = try f.listing();
        if (apply.applyChanges(a, io, f.out, next, .{})) |_| {
            std.debug.print("byte {d}: the write was not refused\n", .{at});
            return error.TestUnexpectedResult;
        } else |err| switch (err) {
            error.StateSectionChecksumMismatch, error.InvalidStateSection => {},
            else => {
                std.debug.print("byte {d}: {s}\n", .{ at, @errorName(err) });
                return error.TestUnexpectedResult;
            },
        }
        try std.testing.expectEqualStrings(before, try f.listing());
    }
    const scoped = try f.opened();
    try std.testing.expectEqual(@as(usize, 1), (try searchPaths(scoped, a, "tin", .{})).len);
    try f.out.writeFile(io, .{ .sub_path = name, .data = original[0 .. original.len - 1] });
    try std.testing.expectError(error.StateSectionSizeMismatch, apply.applyChanges(a, io, f.out, next, .{}));
    try f.out.writeFile(io, .{ .sub_path = name, .data = original });
    _ = try f.applyOk(next, .{});
    try expectCommittedDetails(&f);
}

// ---------------------------------------------- S4-T13: the writer's open ---

const checksum_module = @import("core").checksum;
const lexical_segment_module = @import("core").lexical_segment;

/// Recompute a section's own header checksum (the kind its flags name)
/// after a test changed its bytes: a checksum-valid section, as only a wrong
/// writer could produce.
fn resealSection(bytes: []u8, header_length: usize) void {
    const flags = std.mem.readInt(u16, bytes[10..12], .little);
    const value = checksum_module.compute(checksum_module.kindOfFlags(flags), bytes[0 .. header_length - 8], bytes[header_length..]);
    std.mem.writeInt(u64, bytes[header_length - 8 ..][0..8], value, .little);
}

fn currentManifest(f: *Fixture) !manifest.Manifest {
    return manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", f.arena(), .unlimited));
}

fn writeManifest(f: *Fixture, metadata: manifest.Manifest) !void {
    const buffer = try f.arena().alloc(u8, try manifest.encodedLength(metadata));
    try f.out.writeFile(io, .{ .sub_path = "MANIFEST", .data = try manifest.encode(metadata, buffer) });
}

fn storedSectionChecksum(bytes: []const u8, header_length: usize) u64 {
    return std.mem.readInt(u64, bytes[header_length - 8 ..][0..8], .little);
}

/// Three files, one with repeated words (postings of term frequency 2 and
/// more), each of several lines.
fn writerOpenFixture(f: *Fixture) !void {
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{
        try add(a, "home", "a.md", "# A\n\ncanal canal canal boat\nthe canal lock\n", ""),
        try add(a, "home", "b.txt", "first line of b\nsecond line of b\n", ""),
        try add(a, "school", "c.md", "# C\n\nபள்ளி விடுமுறை and a lock\n", ""),
    }), .{});
}

fn changeB(f: *Fixture) ![]const u8 {
    const a = f.arena();
    return joinChanges(a, "[]", &.{try add(a, "home", "b.txt", "first line of b\nsecond line of b\na third line\n", "")});
}

/// Where section 4 (positions) of a `HYBLEX02` or `HYBLEX03` section starts, and its length.
fn positionsRange(bytes: []const u8) struct { start: usize, len: usize } {
    const header = lexical_segment_module.inspect(bytes) catch unreachable;
    return .{ .start = lexical_segment_module.headerLengthOfBytes(bytes) + header.document_lengths_bytes + header.dictionary_bytes + header.postings_bytes, .len = header.positions_bytes };
}

test "S4-T13 ruling 2(a): a previous lexical section with a flipped byte, or one that disagrees with the manifest, is refused at open" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try writerOpenFixture(&f);
    const metadata = try currentManifest(&f);
    const original = try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited);
    const before = try f.listing();
    const range = positionsRange(original);
    // A flipped byte in section 4: the section's own checksum.
    const flipped = try a.dupe(u8, original);
    flipped[range.start] ^= 0x01;
    try f.out.writeFile(io, .{ .sub_path = metadata.lexical_file, .data = flipped });
    const flipped_listing = try f.listing();
    try std.testing.expectError(error.ChecksumMismatch, apply.applyChanges(a, io, f.out, try changeB(&f), .{}));
    try std.testing.expectEqualStrings(flipped_listing, try f.listing());
    // The same byte re-sealed in the section, not in the manifest.
    resealSection(flipped, lexical_segment_module.headerLengthOfBytes(flipped));
    try f.out.writeFile(io, .{ .sub_path = metadata.lexical_file, .data = flipped });
    const resealed_listing = try f.listing();
    try std.testing.expectError(error.LexicalSectionChecksumMismatch, apply.applyChanges(a, io, f.out, try changeB(&f), .{}));
    try std.testing.expectEqualStrings(resealed_listing, try f.listing());
    // Put back, the update publishes.
    try f.out.writeFile(io, .{ .sub_path = metadata.lexical_file, .data = original });
    try std.testing.expectEqualStrings(before, try f.listing());
    _ = try f.applyOk(try changeB(&f), .{});
    _ = try expectFreshParity(&f);
}

test "S4-T13 ruling 2(b): a re-sealed repeated ordinal in a carried posting is refused before anything is published" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try writerOpenFixture(&f);
    var metadata = try currentManifest(&f);
    const bytes = try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited);
    const header = try lexical_segment_module.inspect(bytes);
    const index = try lexical_segment_module.decodeWith(bytes, try a.alloc(@import("core").postings.TermEntry, header.term_count), try a.alloc(@import("core").postings.Posting, header.posting_count), try a.alloc(u32, header.document_count), .{ .inspected = header, .term_text_allocator = a });
    const documents = (try f.opened()).service.engine.documents;
    // The second ordinal of a posting of `a.md` (carried: only b.txt
    // changes), a one-byte gap set to zero: a repeated ordinal.
    const positions = index.positions.?.positions;
    var at: usize = 0;
    var target: ?usize = null;
    for (index.postings) |posting| {
        for (0..posting.term_frequency) |k| {
            const here = at;
            const value = @import("core").postings.readVarint(positions, &at).?;
            if (target == null and k == 1 and at == here + 1 and value != 0 and std.mem.endsWith(u8, documents[posting.document_index].path, "a.md")) target = here;
        }
    }
    const range = positionsRange(bytes);
    bytes[range.start + target.?] = 0;
    resealSection(bytes, lexical_segment_module.headerLengthOfBytes(bytes));
    try f.out.writeFile(io, .{ .sub_path = metadata.lexical_file, .data = bytes });
    metadata.lexical_checksum = storedSectionChecksum(bytes, lexical_segment_module.headerLengthOfBytes(bytes));
    try writeManifest(&f, metadata);
    const before = try f.listing();
    // S4-T13: the open no longer walks the positions; the merged index's
    // `validateIndex` (in `encodeAllocMarked`) refuses it, before publish.
    try std.testing.expectError(error.InvalidPositions, apply.applyChanges(a, io, f.out, try changeB(&f), .{}));
    try std.testing.expectEqualStrings(before, try f.listing());
    try std.testing.expectEqual(metadata.generation, (try currentManifest(&f)).generation);
}

test "S4-T13 ruling 2(c): a re-sealed byte appended to section 4 is refused by the merge's end-of-walk check" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try writerOpenFixture(&f);
    var metadata = try currentManifest(&f);
    const bytes = try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited);
    const range = positionsRange(bytes);
    const longer = try std.mem.concat(a, u8, &.{ bytes[0 .. range.start + range.len], &.{0x00}, bytes[range.start + range.len ..] });
    // Section 4's length (header offset 56) grows by the byte.
    std.mem.writeInt(u64, longer[56..64], range.len + 1, .little);
    resealSection(longer, lexical_segment_module.headerLengthOfBytes(longer));
    try f.out.writeFile(io, .{ .sub_path = metadata.lexical_file, .data = longer });
    metadata.lexical_bytes = longer.len;
    metadata.lexical_checksum = storedSectionChecksum(longer, lexical_segment_module.headerLengthOfBytes(longer));
    try writeManifest(&f, metadata);
    const before = try f.listing();
    try std.testing.expectError(error.InvalidLexicalSection, apply.applyChanges(a, io, f.out, try changeB(&f), .{}));
    try std.testing.expectEqualStrings(before, try f.listing());
}

// ---- S6-T38 ruling 12: the verify pass before the merge is gone -----------

/// What the write said of a previous lexical section before ruling 12 took the
/// verify out of the open (`openPrevious`'s order): the header, the capacity
/// checks against the manifest, the stream's open and `verify`, then the counts
/// and the positions flag against the manifest. An independent statement of
/// that order; the write is held to it.
fn oldOpenOrder(bytes: []const u8, metadata: manifest.Manifest) anyerror!void {
    const header = try lexical_segment_module.inspect(bytes);
    if (metadata.term_count < header.term_count) return error.TermCapacityTooSmall;
    if (metadata.posting_count < header.posting_count) return error.PostingCapacityTooSmall;
    if (metadata.document_count < header.document_count) return error.DocumentLengthCapacityTooSmall;
    const lengths = try std.testing.allocator.alloc(u32, metadata.document_count);
    defer std.testing.allocator.free(lengths);
    var stream = try lexical_segment_module.Stream.open(bytes, header, lengths, std.testing.allocator);
    defer stream.deinit();
    const walk = try std.testing.allocator.alloc(@import("core").postings.Posting, header.document_count);
    defer std.testing.allocator.free(walk);
    try stream.verify(walk);
    if (header.document_count != metadata.document_count) return error.DocumentCountMismatch;
    if (header.term_count != metadata.term_count) return error.TermCountMismatch;
    if (header.posting_count != metadata.posting_count) return error.PostingCountMismatch;
    if (header.positions_flag != metadata.has_positions) return error.InvalidLexicalSection;
}

/// A damaged previous lexical section, re-sealed in its own header and in the
/// manifest, so that only the stream's and the merge's checks can refuse it.
fn installLexical(allocator: std.mem.Allocator, f: *Fixture, metadata: *manifest.Manifest, bytes: []u8) !void {
    const header_length = lexical_segment_module.headerLengthOfBytes(bytes);
    resealSection(bytes, header_length);
    try f.out.writeFile(io, .{ .sub_path = metadata.lexical_file, .data = bytes });
    metadata.lexical_bytes = bytes.len;
    metadata.lexical_checksum = storedSectionChecksum(bytes, header_length);
    const buffer = try allocator.alloc(u8, try manifest.encodedLength(metadata.*));
    try f.out.writeFile(io, .{ .sub_path = "MANIFEST", .data = try manifest.encode(metadata.*, buffer) });
}

/// The listing of the folder as `Fixture.listing`, in `allocator`.
fn listingIn(allocator: std.mem.Allocator, f: *Fixture) ![]const u8 {
    var names = std.ArrayList([]const u8).empty;
    var it = f.out.iterate();
    while (try it.next(io)) |entry| {
        if (entry.kind != .file or std.mem.eql(u8, entry.name, "WRITER.LOCK")) continue;
        try names.append(allocator, try allocator.dupe(u8, entry.name));
    }
    std.mem.sort([]const u8, names.items, {}, lessThan);
    var out = std.ArrayList(u8).empty;
    for (names.items) |name| {
        const bytes = try f.out.readFileAlloc(io, name, allocator, .unlimited);
        var digest: [32]u8 = undefined;
        std.crypto.hash.sha2.Sha256.hash(bytes, &digest, .{});
        try out.print(allocator, "{s} {x}\n", .{ name, digest });
    }
    return out.toOwnedSlice(allocator);
}

/// A write over the damaged section: the error it gives, which must be
/// `expected`'s by name, with the folder as it was.
fn expectRefusedAs(allocator: std.mem.Allocator, f: *Fixture, request: []const u8, expected: anyerror) !void {
    const before = try listingIn(allocator, f);
    if (apply.applyChanges(allocator, io, f.out, request, .{})) |_| {
        std.debug.print("S6-T38: a write over a section the verify refused with {s} did not fail\n", .{@errorName(expected)});
        return error.TestUnexpectedResult;
    } else |err| {
        std.testing.expectEqualStrings(@errorName(expected), @errorName(err)) catch |mismatch| {
            std.debug.print("S6-T38: the old open said {s}, the write said {s}\n", .{ @errorName(expected), @errorName(err) });
            return mismatch;
        };
    }
    try std.testing.expectEqualStrings(before, try listingIn(allocator, f));
}

const lexical_errors_required = [_][]const u8{ "InvalidTerm", "UnsortedTerms", "DocumentFrequencyMismatch", "InvalidPostingRange", "InvalidPosting", "InvalidSectionLength" };

/// S6-T38 R4: the damaged-previous-section tests run on both paths of the
/// write: with the scratch (the spilled merge) and with `test_refuse_scratch`
/// (every section in memory, as on a platform with no scratch and as every
/// fallback), under the same expectations.
fn flipBody(refuse_scratch: bool) !void {
    apply.test_refuse_scratch = refuse_scratch;
    defer apply.test_refuse_scratch = false;
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try writerOpenFixture(&f);
    var metadata = try currentManifest(&f);
    const original = try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited);
    const request = try changeB(&f);
    const before = try f.listing();
    var seen = std.StringHashMap(usize).init(a);
    var refused: usize = 0;
    var accepted: usize = 0;
    const fallbacks_before = apply.test_verify_fallbacks;
    // Every byte of the section but its magic and its own checksum (re-sealed
    // below): the header's counts and lengths, the lengths, the dictionary,
    // the lists, sections 4 and 5.
    for (8..original.len) |at| {
        if (at >= 80 and at < 88) continue;
        for ([_]u8{ 0x01, 0x02, 0x10, 0x80, 0xff }) |mask| {
            var round = std.heap.ArenaAllocator.init(std.testing.allocator);
            defer round.deinit();
            const bytes = try round.allocator().dupe(u8, original);
            bytes[at] ^= mask;
            try installLexical(round.allocator(), &f, &metadata, bytes);
            oldOpenOrder(bytes, metadata) catch |expected| {
                try expectRefusedAs(round.allocator(), &f, request, expected);
                refused += 1;
                const slot = try seen.getOrPut(@errorName(expected));
                if (!slot.found_existing) slot.value_ptr.* = 0;
                slot.value_ptr.* += 1;
                continue;
            };
            accepted += 1;
        }
    }
    for (lexical_errors_required) |name| {
        if (!seen.contains(name)) {
            std.debug.print("S6-T38 ruling 12: no flip was refused with {s}\n", .{name});
            return error.TestUnexpectedResult;
        }
    }
    std.debug.print("S6-T38 ruling 12 ({s}): {d} flips refused with the old open's error ({d} kinds; {d} by the merge's own error first, then the verify), {d} accepted by the verify and not written\n", .{ if (refuse_scratch) "in memory" else "scratch", refused, seen.count(), apply.test_verify_fallbacks - fallbacks_before, accepted });
    // Put back: the same update publishes.
    var round = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer round.deinit();
    try installLexical(round.allocator(), &f, &metadata, try round.allocator().dupe(u8, original));
    try std.testing.expectEqualStrings(before, try f.listing());
    _ = try f.applyOk(request, .{});
}

test "S6-T38 ruling 12: a re-sealed byte flip anywhere in a carried previous section is refused with the error the verify gave, and nothing is published, with the scratch and in memory" {
    try flipBody(false);
    try flipBody(true);
}

fn anotherReasonBody(refuse_scratch: bool) !void {
    apply.test_refuse_scratch = refuse_scratch;
    defer apply.test_refuse_scratch = false;
    // The pair: a dictionary or list error the old open gave (its `verify`
    // ran first) and `AnalyzerMismatch` (the write asked for the other
    // analyzer). Since ruling 12 the open no longer walks the section before the
    // analyzer check, so the write says `AnalyzerMismatch`.
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try writerOpenFixture(&f);
    var metadata = try currentManifest(&f);
    const original = try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited);
    const request = try changeB(&f);
    var pairs: usize = 0;
    for (8..original.len) |at| {
        if (at >= 80 and at < 88) continue;
        var round = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer round.deinit();
        const bytes = try round.allocator().dupe(u8, original);
        bytes[at] ^= 0x10;
        try installLexical(round.allocator(), &f, &metadata, bytes);
        // Only a section whose header the open accepts: a refusal of the header
        // itself came first before ruling 12 and comes first now.
        _ = lexical_segment_module.inspect(bytes) catch continue;
        const old = if (oldOpenOrder(bytes, metadata)) |_| continue else |err| err;
        switch (old) {
            error.InvalidTerm, error.UnsortedTerms, error.DocumentFrequencyMismatch, error.InvalidPostingRange, error.InvalidPosting, error.InvalidSectionLength => {},
            else => continue,
        }
        const before = try listingIn(round.allocator(), &f);
        try std.testing.expectError(error.AnalyzerMismatch, apply.applyChanges(round.allocator(), io, f.out, request, .{ .analyzer = .v1 }));
        try std.testing.expectEqualStrings(before, try listingIn(round.allocator(), &f));
        pairs += 1;
        if (pairs == 20) break;
    }
    try std.testing.expect(pairs >= 5);
}

test "S6-T38 ruling 27: a damaged previous lexical section that is also refused earlier for another reason reports the other reason, and nothing is published, with the scratch and in memory" {
    try anotherReasonBody(false);
    try anotherReasonBody(true);
}

/// `original` with bytes added to or cut from the end of the dictionary or of
/// the lists, the header's lengths following (the shapes of
/// `lexical_segment.zig`'s `V3Edit`).
fn editLexicalParts(allocator: std.mem.Allocator, original: []const u8, dictionary_extra: usize, dictionary_cut: usize, lists_extra: usize) ![]u8 {
    const header = try lexical_segment_module.inspect(original);
    const dictionary_at = lexical_segment_module.headerLengthOfBytes(original) + header.document_lengths_bytes;
    const lists_at = dictionary_at + header.dictionary_bytes;
    const rest_at = lists_at + header.postings_bytes;
    var out = std.ArrayList(u8).empty;
    try out.appendSlice(allocator, original[0 .. lists_at - dictionary_cut]);
    try out.appendNTimes(allocator, 0, dictionary_extra);
    try out.appendSlice(allocator, original[lists_at..rest_at]);
    try out.appendNTimes(allocator, 1, lists_extra);
    try out.appendSlice(allocator, original[rest_at..]);
    std.mem.writeInt(u64, out.items[40..48], header.dictionary_bytes + dictionary_extra - dictionary_cut, .little);
    std.mem.writeInt(u64, out.items[48..56], header.postings_bytes + lists_extra, .little);
    return out.items;
}

fn changeAllThree(f: *Fixture) ![]const u8 {
    const a = f.arena();
    return joinChanges(a, "[]", &.{
        try add(a, "home", "a.md", "# A\n\nnothing of the old text\n", ""),
        try add(a, "home", "b.txt", "second text entirely\n", ""),
        try add(a, "school", "c.md", "# C\n\nanother text\n", ""),
    });
}

fn removeAllThree(f: *Fixture) ![]const u8 {
    const a = f.arena();
    return joinChanges(a, "[]", &.{
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"a.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"b.txt\"}",
        "{\"op\":\"remove\",\"root_id\":\"school\",\"path\":\"c.md\"}",
    });
}

fn cutAndAddedBody(refuse_scratch: bool) !void {
    apply.test_refuse_scratch = refuse_scratch;
    defer apply.test_refuse_scratch = false;
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try writerOpenFixture(&f);
    var metadata = try currentManifest(&f);
    const original = try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited);
    const requests = [_][]const u8{ try changeB(&f), try changeAllThree(&f), try removeAllThree(&f) };
    const edits = [_][3]usize{ .{ 1, 0, 0 }, .{ 0, 1, 0 }, .{ 0, 0, 1 }, .{ 2, 0, 3 }, .{ 0, 2, 0 } };
    var checked: usize = 0;
    for (edits) |edit| {
        for (requests) |request| {
            var round = std.heap.ArenaAllocator.init(std.testing.allocator);
            defer round.deinit();
            const bytes = try editLexicalParts(round.allocator(), original, edit[0], edit[1], edit[2]);
            try installLexical(round.allocator(), &f, &metadata, bytes);
            const expected = if (oldOpenOrder(bytes, metadata)) |_| return error.TestUnexpectedResult else |err| err;
            try expectRefusedAs(round.allocator(), &f, request, expected);
            checked += 1;
        }
    }
    // The untouched section: the update publishes.
    var round = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer round.deinit();
    try installLexical(round.allocator(), &f, &metadata, try round.allocator().dupe(u8, original));
    _ = try f.applyOk(requests[0], .{});
    try std.testing.expectEqual(@as(usize, 15), checked);
}

test "S6-T38 ruling 12: bytes added to or cut from the dictionary or the lists are refused with the verify's error, by an update that carries documents and by one that carries none, with the scratch and in memory" {
    try cutAndAddedBody(false);
    try cutAndAddedBody(true);
}

// ---- S6-T44: one write-level test for each of the merge's unpinned checks -----
//
// S6-T38 ruling 35 named seven checks of `Stream.next` and `Stream.finish`
// that no write-level test failed without: rows 1, 2, 4, 7, 9, 10 and 15. A
// section that breaks only one of them is crafted here from the fixture's own
// section: its dictionary is rebuilt entry by entry (the document-frequency
// and coded-length varints of every term kept, so the lists, sections 4 and 5
// stay what the merge expects), the header's lengths follow, and
// `installLexical` re-seals it in its own header and in the manifest.

/// One dictionary entry as the writer lays it out: the shared prefix length,
/// the suffix text (its length is written before it), the document frequency
/// and the coded length of the term's list.
const DictEntry = struct { shared: u32, suffix: []const u8, df: u32, coded: u32 };

/// The (document frequency, coded length) pair of every term of `original`'s
/// dictionary, with a synthetic ascending term `c000`, `c001`, ... in its
/// place: terms whose text the crafted sections choose.
fn syntheticEntries(allocator: std.mem.Allocator, original: []const u8) ![]DictEntry {
    const header = try lexical_segment_module.inspect(original);
    const at0 = lexical_segment_module.headerLengthOfBytes(original) + header.document_lengths_bytes;
    const dictionary = original[at0..][0..header.dictionary_bytes];
    const entries = try allocator.alloc(DictEntry, header.term_count);
    var at: usize = 0;
    const core_postings = @import("core").postings;
    for (entries, 0..) |*entry, i| {
        _ = core_postings.readVarint(dictionary, &at).?;
        const suffix_length = core_postings.readVarint(dictionary, &at).?;
        at += suffix_length;
        const df = core_postings.readVarint(dictionary, &at).?;
        const coded = core_postings.readVarint(dictionary, &at).?;
        // Front-coded as the writer does: the shared prefix with the term
        // before, and a suffix whose first byte is above that term's.
        const text = try std.fmt.allocPrint(allocator, "c{d:0>3}", .{i});
        const shared: usize = if (i == 0) 0 else std.mem.indexOfDiff(u8, text, try std.fmt.allocPrint(allocator, "c{d:0>3}", .{i - 1})).?;
        entry.* = .{ .shared = @intCast(shared), .suffix = text[shared..], .df = df, .coded = coded };
    }
    try std.testing.expectEqual(dictionary.len, at);
    return entries;
}

/// `original` with its dictionary replaced by `entries`; the header's
/// dictionary length, term-text length (the entries' terms' lengths added
/// up, unless `term_text_bytes` is given) and, when given, posting count
/// follow. Nothing else of the section changes.
fn withDictionary(allocator: std.mem.Allocator, original: []const u8, entries: []const DictEntry, term_text_bytes: ?usize, posting_count: ?usize) ![]u8 {
    return withDictionaryJunk(allocator, original, entries, term_text_bytes, posting_count, null);
}

/// The varint `readVarint` cannot read (a sixth byte): five 0xff bytes, then 0x0f.
const unreadable_varint = [_]u8{ 0xff, 0xff, 0xff, 0xff, 0xff, 0x0f };

/// `withDictionary`, with the six bytes of `unreadable_varint` standing in
/// place of one varint of entry 1: its shared-prefix length (`field` 0), its
/// suffix length (1) or its document frequency (2).
fn withDictionaryJunk(allocator: std.mem.Allocator, original: []const u8, entries: []const DictEntry, term_text_bytes: ?usize, posting_count: ?usize, junk_field: ?usize) ![]u8 {
    const header = try lexical_segment_module.inspect(original);
    const dictionary_at = lexical_segment_module.headerLengthOfBytes(original) + header.document_lengths_bytes;
    const lists_at = dictionary_at + header.dictionary_bytes;
    var dictionary = std.ArrayList(u8).empty;
    var text: usize = 0;
    const core_postings = @import("core").postings;
    for (entries, 0..) |entry, i| {
        const here: ?usize = if (i == 1) junk_field else null;
        if (here == 0) try dictionary.appendSlice(allocator, &unreadable_varint) else try core_postings.appendVarint(&dictionary, allocator, entry.shared);
        if (here == 1) try dictionary.appendSlice(allocator, &unreadable_varint) else try core_postings.appendVarint(&dictionary, allocator, @intCast(entry.suffix.len));
        try dictionary.appendSlice(allocator, entry.suffix);
        if (here == 2) try dictionary.appendSlice(allocator, &unreadable_varint) else try core_postings.appendVarint(&dictionary, allocator, entry.df);
        try core_postings.appendVarint(&dictionary, allocator, entry.coded);
        text += entry.shared + entry.suffix.len;
    }
    var out = std.ArrayList(u8).empty;
    try out.appendSlice(allocator, original[0..dictionary_at]);
    try out.appendSlice(allocator, dictionary.items);
    try out.appendSlice(allocator, original[lists_at..]);
    std.mem.writeInt(u64, out.items[40..48], dictionary.items.len, .little);
    std.mem.writeInt(u64, out.items[72..80], term_text_bytes orelse text, .little);
    if (posting_count) |count| std.mem.writeInt(u64, out.items[20..28], count, .little);
    return out.items;
}

/// The crafted sections, one for each row of ruling 35 that a write can tell
/// from a later check (its numbering).
const GapRow = enum {
    /// Row 4: the second term shares 256 bytes with a first term of 300.
    shared_over_maximum,
    /// Row 9: the second term shares exactly 255 bytes with the first, and
    /// sorts before it.
    unsorted_at_maximum,
    /// Row 7: the header's term-text length is the least it may be, so a
    /// term's text overruns it early; a later term has another fault.
    text_over_header,
    /// Row 15: the header's posting count (and the manifest's) is the least
    /// it may be, so a term's postings overrun it early; a later term has
    /// another fault.
    postings_over_header,
    /// Rows 2 (and, as pairs, 1 and 10): entry 1's suffix length, shared-prefix
    /// length or document frequency is the six bytes `ff ff ff ff ff 0f`,
    /// which `readVarint` refuses.
    unreadable_suffix_length,
    unreadable_shared_length,
    unreadable_document_frequency,
};

/// The crafted section of `row`; for `postings_over_header` also `metadata`'s
/// posting count follows the header's.
fn craftGapRow(allocator: std.mem.Allocator, original: []const u8, row: GapRow, metadata: *manifest.Manifest) ![]u8 {
    const entries = try syntheticEntries(allocator, original);
    try std.testing.expect(entries.len >= 4);
    switch (row) {
        .shared_over_maximum, .unsorted_at_maximum => {
            entries[0].suffix = try allocator.dupe(u8, "a" ** 300);
            entries[1].shared = if (row == .shared_over_maximum) 256 else 255;
            entries[1].suffix = if (row == .shared_over_maximum) "b" else "A";
            // The third term shares nothing with the second.
            entries[2].shared = 0;
            entries[2].suffix = "c002";
            return withDictionary(allocator, original, entries, null, null);
        },
        .text_over_header => {
            // Four bytes of text a term, room for one a term: the overrun is
            // before the last term, which has a fault of its own.
            entries[entries.len - 1].df = 0;
            return withDictionary(allocator, original, entries, entries.len, null);
        },
        .postings_over_header => {
            entries[entries.len - 1].df = 0;
            // The list the overrun is found at must not be the last term's.
            var sum: usize = 0;
            var at: usize = entries.len;
            for (entries, 0..) |entry, i| {
                sum += entry.df;
                if (sum > entries.len) {
                    at = i;
                    break;
                }
            }
            try std.testing.expect(at < entries.len - 1);
            metadata.posting_count = entries.len;
            return withDictionary(allocator, original, entries, null, entries.len);
        },
        .unreadable_shared_length => return withDictionaryJunk(allocator, original, entries, null, null, 0),
        .unreadable_suffix_length => return withDictionaryJunk(allocator, original, entries, null, null, 1),
        .unreadable_document_frequency => return withDictionaryJunk(allocator, original, entries, null, null, 2),
    }
}

fn gapRowBody(row: GapRow, expected: anyerror, refuse_scratch: bool) !void {
    apply.test_refuse_scratch = refuse_scratch;
    defer apply.test_refuse_scratch = false;
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try writerOpenFixture(&f);
    var metadata = try currentManifest(&f);
    const original = try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited);
    const posting_count = metadata.posting_count;
    const generation = metadata.generation;
    const lexical_file = metadata.lexical_file;
    const request = try changeB(&f);
    const bytes = try craftGapRow(a, original, row, &metadata);
    try installLexical(a, &f, &metadata, bytes);
    // The section breaks the row's check and no other: the stream alone, which
    // the open used to walk first, gives the row's error.
    if (oldOpenOrder(bytes, metadata)) |_| return error.TestUnexpectedResult else |err| try std.testing.expectEqualStrings(@errorName(expected), @errorName(err));
    // The write over it: the row's error, nothing written or renamed; by an
    // update that carries documents (the merge reads the section, and its own
    // checks of what it writes could refuse a disordered one anyway) and by
    // one that carries none (nothing but the walk of the section refuses it).
    try expectRefusedAs(a, &f, request, expected);
    try expectRefusedAs(a, &f, try changeAllThree(&f), expected);
    const after = try currentManifest(&f);
    try std.testing.expectEqual(generation, after.generation);
    try std.testing.expectEqualStrings(lexical_file, after.lexical_file);
    // The section put back (its manifest too): the same update publishes the
    // next generation, which the manifest then names.
    metadata.posting_count = posting_count;
    try installLexical(a, &f, &metadata, try a.dupe(u8, original));
    _ = try f.applyOk(request, .{});
    try std.testing.expectEqual(generation + 1, (try currentManifest(&f)).generation);
}

test "S6-T44 row 4 (ruling 35): a previous section whose second term shares more than 255 bytes with a first term of 300 is refused with InvalidTerm, and nothing is published, with the scratch and in memory" {
    try gapRowBody(.shared_over_maximum, error.InvalidTerm, false);
    try gapRowBody(.shared_over_maximum, error.InvalidTerm, true);
}

test "S6-T44 row 9 (ruling 35): a previous section whose second term shares exactly 255 bytes with a first term of 300 and sorts before it is refused with UnsortedTerms, and nothing is published, with the scratch and in memory" {
    try gapRowBody(.unsorted_at_maximum, error.UnsortedTerms, false);
    try gapRowBody(.unsorted_at_maximum, error.UnsortedTerms, true);
}

test "S6-T44 row 7 (ruling 35): a previous section whose term text overruns the header's term-text length before a later term's own fault is refused with InvalidSectionLength, and nothing is published, with the scratch and in memory" {
    try gapRowBody(.text_over_header, error.InvalidSectionLength, false);
    try gapRowBody(.text_over_header, error.InvalidSectionLength, true);
}

test "S6-T44 row 15 (ruling 35): a previous section whose postings overrun the header's posting count before a later term's own fault is refused with InvalidPostingRange, and nothing is published, with the scratch and in memory" {
    try gapRowBody(.postings_over_header, error.InvalidPostingRange, false);
    try gapRowBody(.postings_over_header, error.InvalidPostingRange, true);
}

test "S6-T44 row 2 (ruling 35): a previous section whose second term's suffix length is an unreadable varint is refused with InvalidTerm, and nothing is published, with the scratch and in memory" {
    try gapRowBody(.unreadable_suffix_length, error.InvalidTerm, false);
    try gapRowBody(.unreadable_suffix_length, error.InvalidTerm, true);
}

test "S6-T44 row 1, with row 2 (ruling 35): a previous section whose second term's shared-prefix length is an unreadable varint is refused with InvalidTerm, and nothing is published, with the scratch and in memory" {
    try gapRowBody(.unreadable_shared_length, error.InvalidTerm, false);
    try gapRowBody(.unreadable_shared_length, error.InvalidTerm, true);
}

test "S6-T44 row 10, with row 11 (ruling 35): a previous section whose second term's document frequency is an unreadable varint is refused with InvalidTerm, and nothing is published, with the scratch and in memory" {
    try gapRowBody(.unreadable_document_frequency, error.InvalidTerm, false);
    try gapRowBody(.unreadable_document_frequency, error.InvalidTerm, true);
}

test "S4-T13 ruling 2(d) (and 3(c)): an untouched previous generation gives a fresh index's sections" {
    var f = try Fixture.init();
    defer f.deinit();
    try writerOpenFixture(&f);
    _ = try f.applyOk(try changeB(&f), .{});
    _ = try expectFreshParity(&f);
    try std.testing.expect((try currentManifest(&f)).hasSource());
}
test "S4-T13 ruling 3(a): a previous source section with a flipped byte, or one that disagrees with the manifest, is refused at open" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try writerOpenFixture(&f);
    const metadata = try currentManifest(&f);
    try std.testing.expect(metadata.hasSource());
    const original = try f.out.readFileAlloc(io, metadata.source_file, a, .unlimited);
    const flipped = try a.dupe(u8, original);
    flipped[flipped.len - 2] ^= 0x01; // a byte of the text area
    try f.out.writeFile(io, .{ .sub_path = metadata.source_file, .data = flipped });
    const flipped_listing = try f.listing();
    try std.testing.expectError(error.ChecksumMismatch, apply.applyChanges(a, io, f.out, try changeB(&f), .{}));
    try std.testing.expectEqualStrings(flipped_listing, try f.listing());
    resealSection(flipped, source.header_length);
    try f.out.writeFile(io, .{ .sub_path = metadata.source_file, .data = flipped });
    const resealed_listing = try f.listing();
    try std.testing.expectError(error.SourceSectionChecksumMismatch, apply.applyChanges(a, io, f.out, try changeB(&f), .{}));
    try std.testing.expectEqualStrings(resealed_listing, try f.listing());
    try f.out.writeFile(io, .{ .sub_path = metadata.source_file, .data = original });
    _ = try f.applyOk(try changeB(&f), .{});
    _ = try expectFreshParity(&f);
}

/// S4-T14: the current source section with `delta` added to its byte `at`,
/// re-sealed with the manifest: a checksum-valid section, as only a wrong
/// writer could write it.
fn resealedSource(f: *Fixture, at: usize, delta: u8) !void {
    var metadata = try currentManifest(f);
    const bytes = try f.out.readFileAlloc(io, metadata.source_file, f.arena(), .unlimited);
    bytes[at] +%= delta;
    resealSection(bytes, source.header_length);
    try f.out.writeFile(io, .{ .sub_path = metadata.source_file, .data = bytes });
    metadata.source_checksum = storedSectionChecksum(bytes, source.header_length);
    try writeManifest(f, metadata);
}

/// The current source section as the writer opens it (no map checked
/// against its bytes; S6-T7: a `HYBSRC02` section bound to its documents).
fn currentSource(f: *Fixture) !source.Section {
    const opened = try snapshot_open.openSource(f.arena(), io, f.out);
    if (opened.source_error) |name| {
        std.debug.print("source unavailable: {s}\n", .{name});
        return error.TestUnexpectedResult;
    }
    return opened.source.?;
}

/// S6-T7: the offset in the section of a `HYBSRC02` record's line count
/// (after its SHA-256, its one-byte flags and its length varint).
fn lineCountOffset(entry: source.FileEntry) usize {
    return source.header_length + entry.v2_record + 33 + @import("core").segment_v5.varintLength(entry.text_length);
}

test "S4-T14 ruling 3(a): a re-sealed bad line map is carried by an update of another file, refused per file by the reader, and replaced by an update of its file" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try writerOpenFixture(&f);
    const section = try currentSource(&f);
    // `a.md`'s line map: line 2's delta (one byte) off by one, the map's
    // length unchanged (S4-T13 3(b)'s damage).
    const entry = section.find("home/a.md").?;
    const at = source.header_length + section.files_table.len + entry.line_map_offset + 1;
    try std.testing.expect(section.encoded[at] < 0x7f and section.encoded[at - 1] == 0);
    try resealedSource(&f, at, 1);
    // S6-T7: a `HYBSRC02` section's open checks each map's bounds only
    // (every reader checks a map where it reads its file).
    try std.testing.expect(section.v2 != null);
    _ = try currentSource(&f);
    // An update of b.txt publishes, carrying a.md's record as it is.
    const damaged_map = (try source.carriedRecord((try currentSource(&f)).find("home/a.md").?, true)).line_map;
    try std.testing.expect(!std.mem.eql(u8, (try source.carriedRecord(entry, true)).line_map, damaged_map));
    const generation = (try currentManifest(&f)).generation;
    _ = try f.applyOk(try changeB(&f), .{});
    try std.testing.expectEqual(generation + 1, (try currentManifest(&f)).generation);
    try std.testing.expectEqualSlices(u8, damaged_map, (try source.carriedRecord((try currentSource(&f)).find("home/a.md").?, true)).line_map);
    const expected = "re-index required: source section unavailable (InvalidLineMap)";
    {
        const scoped = try f.opened();
        defer scoped.service.folder.?.close();
        for (0..2) |_| {
            const span = (try scoped.readSpan(a, .{}, "home", "a.md", 1, 1, 0)).failed;
            try std.testing.expectEqual(source.Code.capacity, span.code);
            try std.testing.expectEqualStrings(expected, span.message);
            const lines = (try scoped.outline(a, .{}, "home", "a.md")).failed;
            try std.testing.expectEqual(source.Code.capacity, lines.code);
            try std.testing.expectEqualStrings(expected, lines.message);
        }
        switch (try scoped.readSpan(a, .{}, "home", "b.txt", 3, 3, 0)) {
            .ok => |span| try std.testing.expectEqualStrings("a third line\n", span.text),
            .failed => return error.TestUnexpectedResult,
        }
        switch (try scoped.readSpan(a, .{}, "school", "c.md", 1, 1, 0)) {
            .ok => |span| try std.testing.expectEqualStrings("# C\n", span.text),
            .failed => return error.TestUnexpectedResult,
        }
        try std.testing.expectEqual(@as(u32, 3), (try scoped.outline(a, .{}, "school", "c.md")).ok.lines);
        try std.testing.expectEqualStrings("verified", (try scoped.indexStatus(a, .{})).source);
    }
    // An update of a.md itself scans its bytes afresh: its map is replaced.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "a.md", "# A\n\ncanal canal canal boat\nthe canal lock\nand a new line\n", "")}), .{});
    {
        const scoped = try f.opened();
        defer scoped.service.folder.?.close();
        switch (try scoped.readSpan(a, .{}, "home", "a.md", 5, 5, 0)) {
            .ok => |span| try std.testing.expectEqualStrings("and a new line\n", span.text),
            .failed => return error.TestUnexpectedResult,
        }
    }
    _ = try expectFreshParity(&f);
}

test "S4-T14 ruling 3(c): a previous source section whose last map runs past the maps region is refused at the writer's open" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try writerOpenFixture(&f);
    const section = try currentSource(&f);
    try std.testing.expectEqualStrings("school/c.md", section.file(2).path);
    // c.md (the last record) line count 3 made 4: its varints run past the
    // maps region.
    try std.testing.expect(section.encoded[lineCountOffset(section.file(2))] == 3);
    try resealedSource(&f, lineCountOffset(section.file(2)), 1);
    const before = try f.listing();
    try std.testing.expectError(error.InvalidLineMap, apply.applyChanges(a, io, f.out, try changeB(&f), .{}));
    try std.testing.expectEqualStrings(before, try f.listing());
}

// ------------------------------- S4-T13 ruling 4: the carried filename index ---

const filename_field = @import("core").filename_field;
const with_filenames = apply.Options{ .filename_index = true };

/// The published filename sections equal a full build (`filename_field.build`
/// over the generation's body documents) byte for byte.
fn expectFilenameParity(f: *Fixture) !void {
    const a = f.arena();
    const metadata = try currentManifest(f);
    const sections_bound = metadata.filename.?;
    const documents = (try f.opened()).service.engine.documents;
    const full = try filename_field.build(a, documents, metadata.analyzer_id);
    try std.testing.expectEqualSlices(u8, full.catalog, try f.out.readFileAlloc(io, sections_bound.catalog_file, a, .unlimited));
    try std.testing.expectEqualSlices(u8, full.lexical, try f.out.readFileAlloc(io, sections_bound.lexical_file, a, .unlimited));
}

fn filenameFixture(f: *Fixture) !void {
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, domain_roots, &.{
        try add(a, "home", "a.md", try sections(a, "alpha", 3, "canal boat lantern"), ""),
        try add(a, "home", "b.txt", "first line of b\nsecond line of b\n", ""),
        try add(a, "home", "money/budget.md", "# Budget\n\nThe salary pays for the boat.\n", "[\"adults\"]"),
        try add(a, "home", "zeta-notes.md", "# Zeta\n\nquokka and boats\n", ""),
        try add(a, "school", "c.md", "# C\n\nபள்ளி விடுமுறை and a lock\n", ""),
    }), with_filenames);
    try expectFilenameParity(f);
}

test "S4-T13 ruling 4: the filename sections equal a full build at every step" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    try filenameFixture(&f);
    // One changed file, its chunk count unchanged (the carried path).
    _ = try f.applyOk(try changeB(&f), with_filenames);
    try expectFilenameParity(&f);
    // A changed chunk count: the file's anchor and the others' move.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "a.md", try sections(a, "alpha", 6, "canal boat"), "")}), with_filenames);
    try expectFilenameParity(&f);
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "a.md", try sections(a, "alpha", 1, "canal"), "")}), with_filenames);
    try expectFilenameParity(&f);
    // An added file, a removed file.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "new-plan.md", "# Plan\n\na new plan\n", "")}), with_filenames);
    try expectFilenameParity(&f);
    _ = try f.applyOk(try joinChanges(a, "[]", &.{"{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"zeta-notes.md\"}"}), with_filenames);
    try expectFilenameParity(&f);
    // A rename, then an add and a remove in one batch (the file count kept).
    _ = try f.applyOk(try joinChanges(a, "[]", &.{"{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"renamed-plan.md\",\"moved_from\":\"new-plan.md\"}"}), with_filenames);
    try expectFilenameParity(&f);
    _ = try f.applyOk(try joinChanges(a, "[]", &.{
        try add(a, "home", "other-list.md", "# List\n\nanother list\n", ""),
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"renamed-plan.md\"}",
    }), with_filenames);
    try expectFilenameParity(&f);
    // A label change (same bytes, new labels).
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "b.txt", "first line of b\nsecond line of b\na third line\n", "[\"adults\"]")}), with_filenames);
    try expectFilenameParity(&f);
    // The empty generation, then a file again.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"a.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"b.txt\"}",
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"money/budget.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"other-list.md\"}",
        "{\"op\":\"remove\",\"root_id\":\"school\",\"path\":\"c.md\"}",
    }), with_filenames);
    try expectFilenameParity(&f);
    try std.testing.expectEqual(@as(usize, 0), (try currentManifest(&f)).filename.?.file_count);
    // Empty to empty (an empty file has no chunk): the carried path.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "blank.txt", "", "")}), with_filenames);
    try expectFilenameParity(&f);
    try std.testing.expectEqual(@as(usize, 0), (try currentManifest(&f)).filename.?.file_count);
    _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "again.md", "# Again\n\ncanal\n", "")}), with_filenames);
    try expectFilenameParity(&f);
}

const Forge = enum { resealed_with_manifest, resealed_without_manifest, flipped };

/// The previous generation's filename lexical section with one byte of its
/// first dictionary term changed: re-sealed in the section and the manifest
/// (a checksum-valid section only a wrong writer could produce), in the
/// section only, or not at all. Returns the changed bytes.
fn forgeFilenameLexical(f: *Fixture, forge: Forge) ![]const u8 {
    const a = f.arena();
    var metadata = try currentManifest(f);
    var bound = metadata.filename.?;
    const bytes = try f.out.readFileAlloc(io, bound.lexical_file, a, .unlimited);
    const header = try lexical_segment_module.inspect(bytes);
    try std.testing.expect(!header.hasPositions() and header.term_count > 0);
    // S6-T4: a `HYBLEX03` section (what the writer publishes): section 2's
    // first entry is a shared length of 0 and a one-byte suffix length,
    // then the term's bytes.
    try std.testing.expectEqual(lexical_segment_module.version_v3, header.version);
    const fixed = header.length();
    try std.testing.expectEqual(@as(u8, 0), bytes[fixed + header.document_lengths_bytes]);
    try std.testing.expect(bytes[fixed + header.document_lengths_bytes + 1] < 0x80);
    const at = fixed + header.document_lengths_bytes + 2;
    bytes[at] ^= 0x01;
    if (forge != .flipped) resealSection(bytes, fixed);
    try f.out.writeFile(io, .{ .sub_path = bound.lexical_file, .data = bytes });
    if (forge == .resealed_with_manifest) {
        bound.lexical_checksum = storedSectionChecksum(bytes, fixed);
        metadata.filename = bound;
        try writeManifest(f, metadata);
    }
    return bytes;
}

fn currentFilenameLexical(f: *Fixture) ![]const u8 {
    return f.out.readFileAlloc(io, (try currentManifest(f)).filename.?.lexical_file, f.arena(), .unlimited);
}

test "S4-T13 ruling 4: with no path changed the previous filename lexical section is carried byte for byte; its guard is the checksum" {
    var f = try Fixture.init();
    defer f.deinit();
    try filenameFixture(&f);
    const forged = try forgeFilenameLexical(&f, .resealed_with_manifest);
    // One changed file: the previous bytes are carried (a full build would
    // not write the forged term), and the catalog is rebuilt.
    _ = try f.applyOk(try changeB(&f), with_filenames);
    try std.testing.expectEqualSlices(u8, forged, try currentFilenameLexical(&f));
    const metadata = try currentManifest(&f);
    const full = try filename_field.build(f.arena(), (try f.opened()).service.engine.documents, metadata.analyzer_id);
    try std.testing.expect(!std.mem.eql(u8, full.lexical, forged));
    try std.testing.expectEqualSlices(u8, full.catalog, try f.out.readFileAlloc(io, metadata.filename.?.catalog_file, f.arena(), .unlimited));
    // A rename takes the full build: the forged term is gone.
    const a = f.arena();
    _ = try f.applyOk(try joinChanges(a, "[]", &.{"{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"zeta-renamed.md\",\"moved_from\":\"zeta-notes.md\"}"}), with_filenames);
    try expectFilenameParity(&f);
}

test "S4-T13 ruling 4: a damaged previous filename lexical section is rebuilt, never carried or refused" {
    for ([_]Forge{ .flipped, .resealed_without_manifest }) |forge| {
        var f = try Fixture.init();
        defer f.deinit();
        try filenameFixture(&f);
        const damaged = try forgeFilenameLexical(&f, forge);
        _ = try f.applyOk(try changeB(&f), with_filenames);
        try std.testing.expect(!std.mem.eql(u8, damaged, try currentFilenameLexical(&f)));
        try expectFilenameParity(&f);
    }
    // A lost previous section: rebuilt too.
    var f = try Fixture.init();
    defer f.deinit();
    try filenameFixture(&f);
    try f.out.deleteFile(io, (try currentManifest(&f)).filename.?.lexical_file);
    _ = try f.applyOk(try changeB(&f), with_filenames);
    try expectFilenameParity(&f);
}

test "S4-T13 ruling 4: samePaths compares paths in order and labels, every file's chunks adjacent" {
    const docs = [_]hybrid.Document{
        .{ .id = "1", .text = "x", .path = "home/a.md" },
        .{ .id = "2", .text = "y", .path = "home/a.md" },
        .{ .id = "3", .text = "z", .path = "home/b.md", .required_labels = "adults" },
    };
    const catalog = [_]hybrid.Document{
        .{ .id = "1", .text = "a", .path = "home/a.md" },
        .{ .id = "3", .text = "b", .path = "home/b.md", .required_labels = "adults" },
    };
    try std.testing.expect(filename_field.samePaths(&catalog, &docs));
    try std.testing.expect(!filename_field.samePaths(catalog[0..1], &docs));
    try std.testing.expect(!filename_field.samePaths(&catalog, docs[0..2]));
    var relabelled = catalog;
    relabelled[1].required_labels = "";
    try std.testing.expect(!filename_field.samePaths(&relabelled, &docs));
    var renamed = catalog;
    renamed[1].path = "home/c.md";
    try std.testing.expect(!filename_field.samePaths(&renamed, &docs));
    const split = [_]hybrid.Document{ docs[0], docs[2], docs[1] };
    try std.testing.expect(!filename_field.samePaths(&catalog, &split));
    try std.testing.expect(filename_field.samePaths(&.{}, &.{}));
}

// ------------------------------------------------------------------ S4-T16 ---

const segment_module = @import("core").segment;

test "S4-T16 finding 14: no stage name is dropped on the writer's longest paths" {
    apply.Stages.test_force_on = true;
    defer apply.Stages.test_force_on = false;
    apply.Stages.test_dropped = 0;
    apply.Stages.test_most = 0;
    for ([_]apply.Options{ .{}, with_filenames }) |options| {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        // A full index; one changed file (the carried lexical merge and, on,
        // the carried filename lexical section); a rename (the filename
        // sections' full build); every file changed (the fresh lexical path).
        _ = try f.applyOk(try joinChanges(a, domain_roots, &.{
            try add(a, "home", "a.md", try sections(a, "alpha", 3, "canal boat lantern"), ""),
            try add(a, "home", "b.txt", "the the the boat\nboat lock lantern\n", ""),
            try add(a, "school", "c.md", "# C\n\nபள்ளி விடுமுறை and a lock\n", ""),
        }), options);
        _ = try f.applyOk(try joinChanges(a, "[]", &.{try add(a, "home", "b.txt", "a new boat with ducks\n", "")}), options);
        _ = try f.applyOk(try joinChanges(a, "[]", &.{"{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"zz/a.md\",\"moved_from\":\"a.md\"}"}), options);
        _ = try f.applyOk(try joinChanges(a, "[]", &.{
            try add(a, "home", "zz/a.md", try sections(a, "beta", 2, "canal"), ""),
            try add(a, "home", "b.txt", "ducks again\n", ""),
            try add(a, "school", "c.md", "# C\n\nwombat\n", ""),
        }), options);
    }
    try std.testing.expectEqual(@as(usize, 0), apply.Stages.test_dropped);
    std.debug.print("S4-T16 finding 14: the most stage slots one apply_changes call used: {d}\n", .{apply.Stages.test_most});
}

/// S4-T16: a folder's files as a test keeps them, so the same files can be
/// indexed fresh and every section an update wrote compared with it.
const ModelFile = struct { root_id: []const u8, path: []const u8, text: []const u8, labels: []const u8 = "" };

const Model = struct {
    files: std.ArrayList(ModelFile) = .empty,

    fn set(m: *Model, a: std.mem.Allocator, file: ModelFile) !void {
        for (m.files.items) |*existing| if (std.mem.eql(u8, existing.root_id, file.root_id) and std.mem.eql(u8, existing.path, file.path)) {
            existing.* = file;
            return;
        };
        try m.files.append(a, file);
    }

    fn remove(m: *Model, root_id: []const u8, path: []const u8) !void {
        for (m.files.items, 0..) |existing, index| if (std.mem.eql(u8, existing.root_id, root_id) and std.mem.eql(u8, existing.path, path)) {
            _ = m.files.orderedRemove(index);
            return;
        };
        return error.TestUnexpectedResult;
    }

    fn rename(m: *Model, root_id: []const u8, from: []const u8, to: []const u8) !void {
        for (m.files.items) |*existing| if (std.mem.eql(u8, existing.root_id, root_id) and std.mem.eql(u8, existing.path, from)) {
            existing.path = to;
            return;
        };
        return error.TestUnexpectedResult;
    }

    fn get(m: *const Model, root_id: []const u8, path: []const u8) ModelFile {
        for (m.files.items) |existing| if (std.mem.eql(u8, existing.root_id, root_id) and std.mem.eql(u8, existing.path, path)) return existing;
        unreachable;
    }

    /// Every file as an `add` change.
    fn adds(m: *const Model, a: std.mem.Allocator) ![]const []const u8 {
        const out = try a.alloc([]const u8, m.files.items.len);
        for (m.files.items, out) |file, *change| change.* = try add(a, file.root_id, file.path, file.text, file.labels);
        return out;
    }

    /// `set` and the `add` change that does it.
    fn put(m: *Model, a: std.mem.Allocator, file: ModelFile) ![]const u8 {
        try m.set(a, file);
        return add(a, file.root_id, file.path, file.text, file.labels);
    }
};

/// S4-T16: the documents, lexical and source sections (and, when the
/// generation binds them, both filename sections) of `f`'s current
/// generation equal, byte for byte, those of a fresh index of `model`'s
/// files under `roots`.
fn expectFreshSections(f: *Fixture, roots: []const u8, model: *const Model, options: apply.Options) !void {
    var fresh = try Fixture.init();
    defer fresh.deinit();
    _ = try fresh.applyOk(try joinChanges(fresh.arena(), roots, try model.adds(fresh.arena())), options);
    const updated = try currentManifest(f);
    const expected = try currentManifest(&fresh);
    try expectSameSection(f, &fresh, updated.documents_file, expected.documents_file);
    try expectSameSection(f, &fresh, updated.lexical_file, expected.lexical_file);
    try std.testing.expectEqual(expected.hasSource(), updated.hasSource());
    if (updated.hasSource()) try expectSameSection(f, &fresh, updated.source_file, expected.source_file);
    try std.testing.expectEqual(expected.filename != null, updated.filename != null);
    if (updated.filename) |bound| {
        try expectSameSection(f, &fresh, bound.catalog_file, expected.filename.?.catalog_file);
        try expectSameSection(f, &fresh, bound.lexical_file, expected.filename.?.lexical_file);
    }
}

fn expectSameSection(f: *Fixture, fresh: *Fixture, updated_name: []const u8, expected_name: []const u8) !void {
    const expected = try fresh.out.readFileAlloc(io, expected_name, f.arena(), .unlimited);
    const updated = try f.out.readFileAlloc(io, updated_name, f.arena(), .unlimited);
    std.testing.expectEqualSlices(u8, expected, updated) catch |err| {
        std.debug.print("S4-T16: {s} differs from a fresh index's {s}\n", .{ updated_name, expected_name });
        return err;
    };
}

const s4t16_roots =
    \\[{"root_id":"home","label":"Home","kind":"host"},{"root_id":"school","label":"School","kind":"icloud"},{"root_id":"vault","label":"Vault","kind":"host","retain_source":false}]
;
const s4t16_roots_relabelled =
    \\[{"root_id":"home","label":"Home","kind":"host"},{"root_id":"school","label":"School","kind":"icloud","required_labels":["school"]},{"root_id":"vault","label":"Vault","kind":"host","retain_source":false}]
;

fn s4t16Folder(f: *Fixture, m: *Model, options: apply.Options) !void {
    const a = f.arena();
    const initial = [_]ModelFile{
        .{ .root_id = "home", .path = "a.md", .text = try sections(a, "alpha", 3, "canal boat lantern") },
        .{ .root_id = "home", .path = "b.txt", .text = "the the the boat\nboat lock lantern\n" },
        .{ .root_id = "home", .path = "m.md", .text = "# M\n\nmiddle file with a canal lantern\n" },
        .{ .root_id = "home", .path = "money/budget.md", .text = "# Budget\n\nThe salary pays for the boat.\n", .labels = "[\"adults\"]" },
        .{ .root_id = "home", .path = "zeta.md", .text = "# Zeta\n\nquokka and boats\n" },
        .{ .root_id = "school", .path = "c.md", .text = "# C\n\nபள்ளி விடுமுறை and a lock\n" },
        .{ .root_id = "school", .path = "d.md", .text = try sections(a, "delta", 2, "lock wombat") },
        .{ .root_id = "vault", .path = "v1.md", .text = "# V1\n\nvault notes on the canal\n" },
        .{ .root_id = "vault", .path = "v2.txt", .text = "vault list\nlantern oil\n" },
    };
    for (initial) |file| try m.set(a, file);
    _ = try f.applyOk(try joinChanges(a, s4t16_roots, try m.adds(a)), options);
}

test "S4-T16 rulings 2-4: every kind of update writes a fresh index's documents, lexical, source and filename sections" {
    for ([_]apply.Options{ .{}, with_filenames }) |options| {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        var m = Model{};
        try s4t16Folder(&f, &m, options);
        try expectFreshSections(&f, s4t16_roots, &m, options);

        // One changed file.
        _ = try f.applyOk(try joinChanges(a, "[]", &.{try m.put(a, .{ .root_id = "home", .path = "m.md", .text = "# M\n\nthe middle file changed its canal\n" })}), options);
        try expectFreshSections(&f, s4t16_roots, &m, options);

        // A file's own labels change, its bytes do not (carried records,
        // new labels).
        _ = try f.applyOk(try joinChanges(a, "[]", &.{try m.put(a, .{ .root_id = "home", .path = "b.txt", .text = m.get("home", "b.txt").text, .labels = "[\"kids\"]" })}), options);
        try expectFreshSections(&f, s4t16_roots, &m, options);

        // A root's labels change: every carried record of the root takes
        // them; another root's file changes in the same batch.
        _ = try f.applyOk(try joinChanges(a,
            \\[{"root_id":"school","required_labels":["school"]}]
        , &.{try m.put(a, .{ .root_id = "vault", .path = "v2.txt", .text = "vault list\nlamp oil\n" })}), options);
        try expectFreshSections(&f, s4t16_roots_relabelled, &m, options);

        // A retained file that sorts first: every later file's source index
        // moves by one.
        _ = try f.applyOk(try joinChanges(a, "[]", &.{try m.put(a, .{ .root_id = "home", .path = "0aa.md", .text = "# First\n\nsorts before the rest\n" })}), options);
        try expectFreshSections(&f, s4t16_roots_relabelled, &m, options);

        // A deleted file.
        _ = try f.applyOk(try joinChanges(a, "[]", &.{"{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"zeta.md\"}"}), options);
        try m.remove("home", "zeta.md");
        try expectFreshSections(&f, s4t16_roots_relabelled, &m, options);

        // Moves: a multi-record file to the end of its root, and a file of
        // the root whose bytes are not retained to the front of its root.
        _ = try f.applyOk(try joinChanges(a, "[]", &.{
            "{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"zz/a.md\",\"moved_from\":\"a.md\"}",
            "{\"op\":\"move\",\"root_id\":\"vault\",\"path\":\"0v.md\",\"moved_from\":\"v1.md\"}",
        }), options);
        try m.rename("home", "a.md", "zz/a.md");
        try m.rename("vault", "v1.md", "0v.md");
        try expectFreshSections(&f, s4t16_roots_relabelled, &m, options);

        // An unchanged file named in the batch with its bytes, beside an
        // edit, a shrinking file and a new last file.
        _ = try f.applyOk(try joinChanges(a, "[]", &.{
            try m.put(a, m.get("home", "b.txt")),
            try m.put(a, .{ .root_id = "home", .path = "money/budget.md", .text = "# Budget\n\nThe salary pays for the lantern.\n", .labels = "[\"adults\"]" }),
            try m.put(a, .{ .root_id = "school", .path = "d.md", .text = try sections(a, "delta", 1, "lock") }),
            try m.put(a, .{ .root_id = "school", .path = "zz-last.md", .text = "# Last\n\nsorts after the rest\n" }),
        }), options);
        try expectFreshSections(&f, s4t16_roots_relabelled, &m, options);
    }
}

/// S4-T16 ruling 3: roots whose bytes are not retained sort before, between
/// and after the retained ones, so the source walk meets files the section
/// does not hold at every position.
const s4t16_walk_roots =
    \\[{"root_id":"attic","label":"Attic","kind":"host","retain_source":false},{"root_id":"home","label":"Home","kind":"host"},{"root_id":"kitchen","label":"Kitchen","kind":"host","retain_source":false},{"root_id":"school","label":"School","kind":"icloud"},{"root_id":"zz","label":"Last","kind":"host","retain_source":false}]
;

test "S4-T16 ruling 3: the source walk over a section that holds only some roots' files writes a fresh index's sections" {
    for ([_]apply.Options{ .{}, with_filenames }) |options| {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        var m = Model{};
        for ([_]ModelFile{
            .{ .root_id = "attic", .path = "a.md", .text = "# Attic\n\nold boat\n" },
            .{ .root_id = "attic", .path = "b.txt", .text = "a lantern in the attic\n" },
            .{ .root_id = "home", .path = "a.md", .text = try sections(a, "alpha", 2, "canal") },
            .{ .root_id = "home", .path = "c.txt", .text = "the canal lock\n" },
            .{ .root_id = "kitchen", .path = "k.md", .text = "# Kitchen\n\nlamp oil\n" },
            .{ .root_id = "school", .path = "d.md", .text = "# D\n\nபள்ளி and a lock\n" },
            .{ .root_id = "school", .path = "e.txt", .text = "an e file\n" },
            .{ .root_id = "zz", .path = "z.txt", .text = "last of all\n" },
        }) |file| try m.set(a, file);
        _ = try f.applyOk(try joinChanges(a, s4t16_walk_roots, try m.adds(a)), options);
        try expectFreshSections(&f, s4t16_walk_roots, &m, options);
        // A retained file changes between two roots that retain nothing.
        _ = try f.applyOk(try joinChanges(a, "[]", &.{try m.put(a, .{ .root_id = "home", .path = "c.txt", .text = "the canal lock\nchanged\n" })}), options);
        try expectFreshSections(&f, s4t16_walk_roots, &m, options);
        // A non-retained file changes, a retained one moves past another, a
        // file is added to the first root.
        _ = try f.applyOk(try joinChanges(a, "[]", &.{
            try m.put(a, .{ .root_id = "kitchen", .path = "k.md", .text = "# Kitchen\n\nlamp oil and bread\n" }),
            "{\"op\":\"move\",\"root_id\":\"school\",\"path\":\"f.md\",\"moved_from\":\"d.md\"}",
            try m.put(a, .{ .root_id = "attic", .path = "0.txt", .text = "first in the attic\n" }),
        }), options);
        try m.rename("school", "d.md", "f.md");
        try expectFreshSections(&f, s4t16_walk_roots, &m, options);
    }
}

/// S4-T16 ruling 2: the current generation re-written with its records out
/// of path order (the lexical section rebuilt over the new order, the
/// source and state sections untouched, the manifest re-bound).
/// `.descending` keeps each file's records adjacent but lists the files in
/// descending path order; `.split` puts the next file's records between the
/// first record of a multi-record file and its others.
const Unsorted = enum { descending, split };

fn unsortGeneration(f: *Fixture, how: Unsorted) !void {
    const a = f.arena();
    var metadata = try currentManifest(f);
    // S6-T9: the state as a writer before v2.6 left it, `HYBSTA02` (its
    // references need the `HYBSRC02` section re-written below).
    const previous_state = (try incremental_state.loadBound(a, io, f.out)).?;
    const state_v2 = try incremental_state.encodeSection(a, previous_state);
    try f.out.writeFile(io, .{ .sub_path = metadata.state.?.file, .data = state_v2 });
    metadata = try manifest.withState(metadata, metadata.state.?.file, state_v2);
    const encoded = try f.out.readFileAlloc(io, metadata.documents_file, a, .unlimited);
    const documents = try segment_module.decodeInspectedWith(encoded, try segment_module.inspect(encoded), try a.alloc(hybrid.Document, metadata.document_count), try a.alloc(f32, metadata.document_count * metadata.vector_dimensions), a, metadata.hasSource());
    // S6-T7: record v5 cannot hold records out of path order, so the
    // generation is re-written as a writer before v2.4 left it: record v4
    // documents and a `HYBSRC01` source section over the same bytes.
    if (metadata.hasSource()) {
        const section = try currentSource(f);
        const files = try a.alloc(source.InputFile, section.file_count);
        for (files, 0..) |*file, index| {
            const entry = section.file(index);
            file.* = .{ .path = entry.path, .bytes = try source.entryBytes(section, a, entry) };
        }
        const old_source = try source.encode(a, files);
        try f.out.writeFile(io, .{ .sub_path = metadata.source_file, .data = old_source });
        metadata.source_bytes = old_source.len;
        metadata.source_checksum = storedSectionChecksum(old_source, source.header_length);
    }
    metadata.text_once = false;
    var order = std.ArrayList(hybrid.Document).empty;
    switch (how) {
        .descending => {
            var end = documents.len;
            while (end > 0) {
                var start = end - 1;
                while (start > 0 and std.mem.eql(u8, documents[start - 1].path, documents[end - 1].path)) start -= 1;
                try order.appendSlice(a, documents[start..end]);
                end = start;
            }
        },
        .split => {
            var first_end: usize = 1;
            while (first_end < documents.len and std.mem.eql(u8, documents[first_end].path, documents[0].path)) first_end += 1;
            try std.testing.expect(first_end >= 2);
            var second_end = first_end + 1;
            while (second_end < documents.len and std.mem.eql(u8, documents[second_end].path, documents[first_end].path)) second_end += 1;
            try order.append(a, documents[0]);
            try order.appendSlice(a, documents[first_end..second_end]);
            try order.appendSlice(a, documents[1..first_end]);
            try order.appendSlice(a, documents[second_end..]);
        },
    }
    try std.testing.expectEqual(documents.len, order.items.len);
    // The order really is out of the writer's order.
    var sorted = true;
    for (order.items[1..], order.items[0 .. order.items.len - 1]) |document, previous| {
        if (std.mem.order(u8, previous.path, document.path) == .gt) sorted = false;
    }
    try std.testing.expect(!sorted);

    const lists = try a.alloc([]const @import("core").analysis.PositionedToken, order.items.len);
    for (order.items, lists) |document, *list| list.* = try indexer.tokenizePositioned(a, .v2, document.text);
    const index = try lexical_build.buildPositional(a, order.items, lists);
    // S6-T4: in the format the writer publishes (`HYBLEX03`).
    const lexical = try lexical_segment_module.encodeV3Alloc(a, index);
    const documents_encoded = try a.alloc(u8, try segment_module.encodedLengthV4(order.items));
    _ = try segment_module.encodeV4(order.items, documents_encoded);
    try f.out.writeFile(io, .{ .sub_path = metadata.documents_file, .data = documents_encoded });
    try f.out.writeFile(io, .{ .sub_path = metadata.lexical_file, .data = lexical });
    metadata.documents_bytes = documents_encoded.len;
    metadata.documents_checksum = storedSectionChecksum(documents_encoded, segment_module.header_length);
    metadata.lexical_bytes = lexical.len;
    metadata.lexical_checksum = storedSectionChecksum(lexical, lexical_segment_module.headerLengthOfBytes(lexical));
    metadata.term_count = index.terms.len;
    metadata.posting_count = index.postings.len;
    try writeManifest(f, metadata);
}

test "S4-T16 ruling 2: an update of a generation whose records are out of path order writes a fresh index's sections" {
    for ([_]Unsorted{ .descending, .split }) |how| {
        for (0..3) |step| {
            var f = try Fixture.init();
            defer f.deinit();
            const a = f.arena();
            var m = Model{};
            for ([_]ModelFile{
                .{ .root_id = "home", .path = "a.md", .text = try sections(a, "alpha", 3, "canal boat lantern") },
                .{ .root_id = "home", .path = "b.txt", .text = "the the the boat\nboat lock lantern\n" },
                .{ .root_id = "home", .path = "c.md", .text = try sections(a, "gamma", 2, "lock canal") },
                .{ .root_id = "home", .path = "e.txt", .text = "an e file\nwith a lantern\n" },
                .{ .root_id = "school", .path = "d.md", .text = "# D\n\nபள்ளி விடுமுறை and a lock\n" },
            }) |file| try m.set(a, file);
            _ = try f.applyOk(try joinChanges(a, domain_roots, try m.adds(a)), .{});
            // The writer's own generation keeps the range form.
            const sorted_fallbacks = apply.test_previous_docs_fallbacks;
            _ = try f.applyOk(try joinChanges(a, "[]", &.{try m.put(a, .{ .root_id = "home", .path = "e.txt", .text = "an e file\nwith a lantern\nand a boat\n" })}), .{});
            try std.testing.expectEqual(sorted_fallbacks, apply.test_previous_docs_fallbacks);
            try unsortGeneration(&f, how);
            const fallbacks = apply.test_previous_docs_fallbacks;
            switch (step) {
                // Another file changes: the out-of-order records are carried.
                0 => _ = try f.applyOk(try joinChanges(a, "[]", &.{try m.put(a, .{ .root_id = "home", .path = "e.txt", .text = "an e file\nchanged\n" })}), .{}),
                // The multi-record file itself changes.
                1 => _ = try f.applyOk(try joinChanges(a, "[]", &.{try m.put(a, .{ .root_id = "home", .path = "a.md", .text = try sections(a, "alpha", 2, "canal") })}), .{}),
                // The multi-record file moves to the end, and a file is added.
                else => {
                    _ = try f.applyOk(try joinChanges(a, "[]", &.{
                        "{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"zz/a.md\",\"moved_from\":\"a.md\"}",
                        try m.put(a, .{ .root_id = "home", .path = "0new.md", .text = "# New\n\nfirst of all\n" }),
                    }), .{});
                    try m.rename("home", "a.md", "zz/a.md");
                },
            }
            // The out-of-order generation took the list fallback, once.
            try std.testing.expectEqual(fallbacks + 1, apply.test_previous_docs_fallbacks);
            expectFreshSections(&f, domain_roots, &m, .{}) catch |err| {
                std.debug.print("S4-T16 ruling 2: unsorted generation ({s}), step {d}\n", .{ @tagName(how), step });
                return err;
            };
        }
    }
}

/// S4-T16 ruling 5(c): the current generation's bound state section
/// re-written without `path`'s entry, the manifest re-bound.
fn dropStateEntry(f: *Fixture, root_id: []const u8, path: []const u8) !void {
    const a = f.arena();
    var metadata = try currentManifest(f);
    const bound = metadata.state.?;
    const state = (try incremental_state.loadBound(a, io, f.out)).?;
    var kept = std.ArrayList(incremental_state.Entry).empty;
    for (state.files) |entry| {
        if (std.mem.eql(u8, entry.root_id, root_id) and std.mem.eql(u8, entry.path, path)) continue;
        try kept.append(a, entry);
    }
    try std.testing.expectEqual(state.files.len - 1, kept.items.len);
    var trimmed = state;
    trimmed.files = kept.items;
    const bytes = try incremental_state.encodeSection(a, trimmed);
    try f.out.writeFile(io, .{ .sub_path = bound.file, .data = bytes });
    metadata = try manifest.withState(metadata, bound.file, bytes);
    try writeManifest(f, metadata);
}

/// S4-T16 ruling 5(b): the bound state section re-written with its entries
/// in reverse record order (a state no writer since S3-T3 writes), so the
/// walk over the previous runs stops at the second entry.
fn reverseStateEntries(f: *Fixture) !void {
    const a = f.arena();
    var metadata = try currentManifest(f);
    const bound = metadata.state.?;
    const state = (try incremental_state.loadBound(a, io, f.out)).?;
    const reversed = try a.dupe(incremental_state.Entry, state.files);
    std.mem.reverse(incremental_state.Entry, reversed);
    var rewritten = state;
    rewritten.files = reversed;
    const bytes = try incremental_state.encodeSection(a, rewritten);
    try f.out.writeFile(io, .{ .sub_path = bound.file, .data = bytes });
    metadata = try manifest.withState(metadata, bound.file, bytes);
    try writeManifest(f, metadata);
}

test "S4-T16 ruling 5(b): a state whose entries are out of record order runs the not-in-state loop and writes the same sections" {
    for ([_]apply.Options{ .{}, with_filenames }) |options| {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        var m = Model{};
        try s4t16Folder(&f, &m, options);
        try reverseStateEntries(&f);
        const walked = apply.test_not_in_state_walked;
        _ = try f.applyOk(try joinChanges(a, "[]", &.{try m.put(a, .{ .root_id = "home", .path = "m.md", .text = "# M\n\nchanged after a reversed state\n" })}), options);
        try std.testing.expectEqual(walked + 1, apply.test_not_in_state_walked);
        try expectFreshSections(&f, s4t16_roots, &m, options);
    }
}

test "S4-T16 ruling 5(c): a previous path the state does not name is rebuilt from the generation, and the output equals the update where none is missing" {
    for ([_]bool{ false, true }) |drop| {
        for ([_]apply.Options{ .{}, with_filenames }) |options| {
            var f = try Fixture.init();
            defer f.deinit();
            const a = f.arena();
            var m = Model{};
            try s4t16Folder(&f, &m, options);
            if (drop) {
                try dropStateEntry(&f, "school", "d.md");
                try dropStateEntry(&f, "vault", "v1.md");
            }
            const walked = apply.test_not_in_state_walked;
            const skipped = apply.test_not_in_state_skipped;
            _ = try f.applyOk(try joinChanges(a, "[]", &.{try m.put(a, .{ .root_id = "home", .path = "m.md", .text = "# M\n\nchanged once more\n" })}), options);
            // A missing path runs the loop; none missing skips it.
            try std.testing.expectEqual(walked + @intFromBool(drop), apply.test_not_in_state_walked);
            try std.testing.expectEqual(skipped + @intFromBool(!drop), apply.test_not_in_state_skipped);
            expectFreshSections(&f, s4t16_roots, &m, options) catch |err| {
                std.debug.print("S4-T16 ruling 5(c): state entries dropped: {}\n", .{drop});
                return err;
            };
        }
    }
}

// ======================================================= S6-T34 step 3 ==
// The streamed merge (`apply.zig` `mergeStreamed`) against the decoding path
// (`mergeCarried`, the reference): `Options.decode_previous_lexical` takes a
// `HYBLEX04` previous section through the decoding path.

const vocabulary_words = [_][]const u8{
    "ka",    "kal",   "kalo",   "kalon",  "kalonu", "mi",    "mira",  "mirak",  "tu",    "tuve",
    "tuven", "sol",   "solni",  "pad",    "padu",   "bez",   "bezo",  "fi",     "fig",   "figra",
    "plu",   "plus",  "plusten", "dor",   "dorq",   "quil",  "quila", "wam",    "wamhex", "hex",
    "alpha", "alps",  "beta",   "betas",  "canal",  "lock",  "boat",  "harbour", "lantern", "tide",
};

/// A random text of 4 to 40 words from `vocabulary_words`, some with a number
/// (new terms), in lines.
fn randomText(a: std.mem.Allocator, random: std.Random) ![]const u8 {
    var out = std.ArrayList(u8).empty;
    const words = random.intRangeAtMost(usize, 4, 40);
    for (0..words) |i| {
        try out.appendSlice(a, vocabulary_words[random.uintLessThan(usize, vocabulary_words.len)]);
        if (random.uintLessThan(u8, 4) == 0) try out.print(a, "{d}", .{random.uintLessThan(u32, 500)});
        try out.append(a, if (i % 9 == 8) '\n' else ' ');
    }
    return out.items;
}

fn opJson(a: std.mem.Allocator, op: []const u8, path: []const u8, text: []const u8) ![]const u8 {
    return std.fmt.allocPrint(a, "{{\"op\":\"{s}\",\"root_id\":\"home\",\"path\":\"{s}\",\"content_base64\":\"{s}\"}}", .{ op, path, try b64(a, text) });
}

const StreamModelFile = struct { path: []const u8, text: []const u8 };

/// One random round over `model`: new files, changes (some to the same text),
/// removals, moves and pending entries, each path at most once.
fn randomRound(a: std.mem.Allocator, random: std.Random, model: *std.ArrayList(StreamModelFile), counter: *usize, first: bool) ![]const u8 {
    var changes = std.ArrayList([]const u8).empty;
    if (first) {
        for (0..random.intRangeAtMost(usize, 8, 24)) |_| {
            counter.* += 1;
            const file = StreamModelFile{ .path = try std.fmt.allocPrint(a, "d{d}/f{d}.md", .{ counter.* % 3, counter.* }), .text = try randomText(a, random) };
            try model.append(a, file);
            try changes.append(a, try opJson(a, "add", file.path, file.text));
        }
        return joinChanges(a, "[{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\"}]", changes.items);
    }
    var touched = std.StringHashMap(void).init(a);
    const existing = model.items.len;
    for (0..random.uintLessThan(usize, 4)) |_| {
        if (existing == 0) break;
        const file = &model.items[random.uintLessThan(usize, existing)];
        if ((try touched.getOrPut(file.path)).found_existing) continue;
        // One in four changes writes the same text again.
        if (random.uintLessThan(u8, 4) != 0) file.text = try randomText(a, random);
        try changes.append(a, try opJson(a, "change", file.path, file.text));
    }
    for (0..random.uintLessThan(usize, 3)) |_| {
        if (model.items.len <= 4) break;
        const at = random.uintLessThan(usize, model.items.len);
        if ((try touched.getOrPut(model.items[at].path)).found_existing) continue;
        try changes.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"{s}\"}}", .{model.items[at].path}));
        _ = model.orderedRemove(at);
    }
    for (0..random.uintLessThan(usize, 3)) |_| {
        if (model.items.len == 0) break;
        const at = random.uintLessThan(usize, model.items.len);
        if ((try touched.getOrPut(model.items[at].path)).found_existing) continue;
        counter.* += 1;
        const to = try std.fmt.allocPrint(a, "mv/m{d}.md", .{counter.*});
        try changes.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"{s}\",\"moved_from\":\"{s}\"}}", .{ to, model.items[at].path }));
        _ = try touched.getOrPut(to);
        model.items[at].path = to;
    }
    for (0..random.uintLessThan(usize, 5)) |_| {
        counter.* += 1;
        const file = StreamModelFile{ .path = try std.fmt.allocPrint(a, "d{d}/f{d}.md", .{ counter.* % 3, counter.* }), .text = try randomText(a, random) };
        try model.append(a, file);
        try changes.append(a, try opJson(a, "add", file.path, file.text));
    }
    if (random.uintLessThan(u8, 4) == 0) {
        counter.* += 1;
        try changes.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"later/p{d}.md\",\"size\":{d},\"mtime_ms\":1000}}", .{ counter.*, 100 + counter.* }));
    }
    return joinChanges(a, "[]", changes.items);
}

test "S6-T34 ruling 12(iii): the streamed merge and the decoding path write the same bytes over random rounds" {
    var rounds: usize = 0;
    var files_compared: usize = 0;
    for (1..9) |seed| {
        var streamed = try Fixture.init();
        defer streamed.deinit();
        var decoded = try Fixture.init();
        defer decoded.deinit();
        const a = streamed.arena();
        var prng = std.Random.DefaultPrng.init(seed);
        const random = prng.random();
        var model = std.ArrayList(StreamModelFile).empty;
        var counter: usize = 0;
        for (0..10) |round| {
            const request = try randomRound(a, random, &model, &counter, round == 0);
            _ = try streamed.applyOk(request, .{});
            _ = try decoded.applyOk(request, .{ .decode_previous_lexical = true });
            const listing = try streamed.listing();
            try std.testing.expectEqualStrings(listing, try decoded.listing());
            rounds += 1;
            files_compared += std.mem.count(u8, listing, "\n");
        }
        // Every generation after the first was written over a HYBLEX04 section.
        try std.testing.expect((try currentManifest(&streamed)).lexical_v4);
    }
    std.debug.print("S6-T34 two paths: {d} rounds in 8 seeds, {d} files compared, no difference\n", .{ rounds, files_compared });
}

const WideFile = struct { root: []const u8, path: []const u8, text: []const u8, labels: []const u8 };

fn wideOp(a: std.mem.Allocator, op: []const u8, file: WideFile) ![]const u8 {
    const labels = if (file.labels.len == 0) "" else try std.fmt.allocPrint(a, ",\"required_labels\":{s}", .{file.labels});
    return std.fmt.allocPrint(a, "{{\"op\":\"{s}\",\"root_id\":\"{s}\",\"path\":\"{s}\",\"content_base64\":\"{s}\"{s}}}", .{ op, file.root, file.path, try b64(a, file.text), labels });
}

fn fillerText(a: std.mem.Allocator, random: std.Random, words: usize, extra: []const u8) ![]const u8 {
    var out = std.ArrayList(u8).empty;
    for (0..words) |i| {
        try out.appendSlice(a, vocabulary_words[random.uintLessThan(usize, vocabulary_words.len)]);
        if (random.uintLessThan(u8, 3) == 0) try out.print(a, "{d}", .{random.uintLessThan(u32, 900)});
        try out.append(a, if (i % 7 == 6) '\n' else ' ');
    }
    try out.appendSlice(a, extra);
    return out.items;
}

/// The shapes `randomText` cannot make (S6-T34 rework, R5): terms sharing a
/// prefix longer than 255 bytes, a word more than 127 times in a file (ordinals
/// of 128 and above), a term in documents 70 apart, a 400-byte token and runs
/// of blanks (section 5's escapes), three scripts, files of several chunks, a
/// file moved to a path that sorts earlier, two roots and a label, and rounds
/// that change every file.
fn wideShapes(a: std.mem.Allocator, random: std.Random, long_prefix: usize) !std.ArrayList(WideFile) {
    var files = std.ArrayList(WideFile).empty;
    for (0..160) |i| {
        const extra = if (i % 70 == 0) " widegap" else "";
        try files.append(a, .{ .root = "home", .path = try std.fmt.allocPrint(a, "d0/f{d:0>3}.md", .{i}), .text = try fillerText(a, random, random.intRangeAtMost(usize, 6, 30), extra), .labels = "" });
    }
    const x = try a.alloc(u8, long_prefix);
    @memset(x, 'x');
    const prefix_text = try std.fmt.allocPrint(a, "{s}alpha {s}alpine {s}beta {s}q{d} {s}\n", .{ x, x, x, x, long_prefix, x[0 .. long_prefix - 30] });
    try files.append(a, .{ .root = "home", .path = "p/prefix.md", .text = prefix_text, .labels = "" });
    var many = std.ArrayList(u8).empty;
    for (0..200) |_| try many.appendSlice(a, "repeat ");
    try many.appendSlice(a, "\n");
    for (0..131) |_| try many.appendSlice(a, "echo ");
    try files.append(a, .{ .root = "home", .path = "p/many.md", .text = many.items, .labels = "" });
    try files.append(a, .{ .root = "home", .path = "p/scripts.md", .text = "பள்ளி விடுமுறை நாள் 学校的假期 很长 مدرسة العطلة الصيف школа каникулы лето\nschool holiday\n", .labels = "" });
    const token = try a.alloc(u8, 400);
    @memset(token, 'k');
    const blanks = try a.alloc(u8, 200);
    @memset(blanks, ' ');
    try files.append(a, .{ .root = "home", .path = "p/escapes.md", .text = try std.mem.concat(a, u8, &.{ "before ", token, blanks, "after\t\t\t\tlast\n" }), .labels = "" });
    var chunks = std.ArrayList(u8).empty;
    for (0..60) |line| try chunks.print(a, "line {d} harbour lantern {s}\n", .{ line, vocabulary_words[line % vocabulary_words.len] });
    try files.append(a, .{ .root = "home", .path = "p/chunks.md", .text = chunks.items, .labels = "" });
    for (0..12) |i| {
        try files.append(a, .{ .root = "school", .path = try std.fmt.allocPrint(a, "s/s{d:0>2}.md", .{i}), .text = try fillerText(a, random, 12, " tide"), .labels = "[\"kids\"]" });
    }
    return files;
}

test "S6-T34 rework 5: the streamed merge and the decoding path write the same bytes over the shapes the random rounds cannot make" {
    var rounds: usize = 0;
    var files_compared: usize = 0;
    for ([_]usize{ 1, 2, 3 }, [_]usize{ 280, 300, 330 }) |seed, prefix| {
        var streamed = try Fixture.init();
        defer streamed.deinit();
        var decoded = try Fixture.init();
        defer decoded.deinit();
        const a = streamed.arena();
        var prng = std.Random.DefaultPrng.init(seed);
        const random = prng.random();
        var model = try wideShapes(a, random, prefix);
        const roots = "[{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\"},{\"root_id\":\"school\",\"label\":\"School\",\"kind\":\"icloud\"}]";
        var requests = std.ArrayList([]const u8).empty;

        var adds = std.ArrayList([]const u8).empty;
        for (model.items) |file| try adds.append(a, try wideOp(a, "add", file));
        try requests.append(a, try joinChanges(a, roots, adds.items));

        // Round 1: changes (a chunked file among them), removals from the
        // middle, files that sort before everything, a move to an earlier
        // path, a pending entry.
        var round = std.ArrayList([]const u8).empty;
        for ([_]usize{ 3, 71, 140, 164, 166 }) |at| {
            model.items[at].text = try fillerText(a, random, 20, " widegap");
            try round.append(a, try wideOp(a, "change", model.items[at]));
        }
        for ([_]usize{ 100, 99, 40 }) |at| {
            try round.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"{s}\"}}", .{model.items[at].path}));
            _ = model.orderedRemove(at);
        }
        for (0..6) |i| {
            const file = WideFile{ .root = "home", .path = try std.fmt.allocPrint(a, "a0/n{d}.md", .{i}), .text = try fillerText(a, random, 15, " alpha"), .labels = "" };
            try model.append(a, file);
            try round.append(a, try wideOp(a, "add", file));
        }
        const moved_from = model.items[110].path;
        model.items[110].path = "a/early.md";
        try round.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"a/early.md\",\"moved_from\":\"{s}\"}}", .{moved_from}));
        try round.append(a, "{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"later/p.md\",\"size\":100,\"mtime_ms\":1000}");
        try requests.append(a, try joinChanges(a, "[]", round.items));

        // Round 2: every file changed.
        round = std.ArrayList([]const u8).empty;
        for (model.items) |*file| {
            file.text = try std.mem.concat(a, u8, &.{ file.text, " harbour" });
            try round.append(a, try wideOp(a, "change", file.*));
        }
        try requests.append(a, try joinChanges(a, "[]", round.items));

        // Round 3: five files written again unchanged, the prefix file and
        // the repeat file removed (their terms vanish), one file added in
        // the middle of the widegap run.
        round = std.ArrayList([]const u8).empty;
        for ([_]usize{ 0, 10, 50, 90, 120 }) |at| try round.append(a, try wideOp(a, "change", model.items[at]));
        for ([_][]const u8{ "p/prefix.md", "p/many.md" }) |path| {
            try round.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"{s}\"}}", .{path}));
        }
        try round.append(a, try wideOp(a, "add", .{ .root = "home", .path = "d0/f070a.md", .text = "widegap middle", .labels = "" }));
        try requests.append(a, try joinChanges(a, "[]", round.items));

        for (requests.items) |request| {
            _ = try streamed.applyOk(request, .{});
            _ = try decoded.applyOk(request, .{ .decode_previous_lexical = true });
            const listing = try streamed.listing();
            try std.testing.expectEqualStrings(listing, try decoded.listing());
            rounds += 1;
            files_compared += std.mem.count(u8, listing, "\n");
        }
        try std.testing.expect((try currentManifest(&streamed)).lexical_v4);
    }
    std.debug.print("S6-T34 rework: {d} rounds of wide shapes in 3 seeds, {d} files compared, no difference\n", .{ rounds, files_compared });
}

/// What `applyChanges` came to, as text: "ok", the refusal's message, or the
/// error's name.
fn outcomeText(f: *Fixture, request: []const u8, options: apply.Options) ![]const u8 {
    const outcome = apply.applyChanges(f.arena(), io, f.out, request, options) catch |err| return std.fmt.allocPrint(f.arena(), "error.{s}", .{@errorName(err)});
    return switch (outcome) {
        .ok => "ok",
        .failed => |failure| std.fmt.allocPrint(f.arena(), "refused: {s}", .{failure.message}),
    };
}

const Damage = struct { name: []const u8, expected: []const u8 };

/// Header fields of a `HYBLEX03`/`04` section (`lexical_segment.zig`).
const lex_terms_at: usize = 16;
const lex_positions_len_at: usize = 56;
const lex_offsets_len_at: usize = 64;

fn setLexical(f: *Fixture, bytes: []u8, reseal: bool, sync_manifest: bool, good_manifest: manifest.Manifest) !void {
    // A flipped magic has no header length: nothing to re-seal, the manifest keeps its checksum.
    const header_length = lexical_segment_module.headerLengthOfBytes(bytes);
    if (reseal and header_length != 0) resealSection(bytes, header_length);
    var metadata = good_manifest;
    if (sync_manifest) {
        metadata.lexical_bytes = bytes.len;
        if (header_length != 0) metadata.lexical_checksum = storedSectionChecksum(bytes, header_length);
    }
    try f.out.writeFile(io, .{ .sub_path = good_manifest.lexical_file, .data = bytes });
    try writeManifest(f, metadata);
}

/// A base of 14 random files and one more round, so the previous section has
/// many terms with shared prefixes, then the update that merges over it.
fn damageFixture(f: *Fixture, random: std.Random, model: *std.ArrayList(StreamModelFile), counter: *usize) ![]const u8 {
    const a = f.arena();
    _ = try f.applyOk(try randomRound(a, random, model, counter, true), .{});
    _ = try f.applyOk(try randomRound(a, random, model, counter, false), .{});
    return joinChanges(a, "[]", &.{try opJson(a, "change", model.items[0].path, "alpha canal harbour fresh words only")});
}

test "S6-T34 ruling 12(ii): a damaged previous section is refused by the streamed merge with the error the decoding path gives, planted and truncated" {
    var streamed = try Fixture.init();
    defer streamed.deinit();
    var decoded = try Fixture.init();
    defer decoded.deinit();
    var model_s = std.ArrayList(StreamModelFile).empty;
    var model_d = std.ArrayList(StreamModelFile).empty;
    var counter_s: usize = 0;
    var counter_d: usize = 0;
    var prng_s = std.Random.DefaultPrng.init(77);
    var prng_d = std.Random.DefaultPrng.init(77);
    const request = try damageFixture(&streamed, prng_s.random(), &model_s, &counter_s);
    _ = try damageFixture(&decoded, prng_d.random(), &model_d, &counter_d);
    const a = streamed.arena();
    const good_manifest = try currentManifest(&streamed);
    const good_manifest_bytes = try streamed.out.readFileAlloc(io, "MANIFEST", a, .unlimited);
    const good = try streamed.out.readFileAlloc(io, good_manifest.lexical_file, a, .unlimited);
    try std.testing.expect(good_manifest.lexical_v4);
    const header = try lexical_segment_module.inspect(good);
    const range = positionsRange(good);

    // The planted corruptions of S4-T13's tests and a truncated section, each
    // run over both paths: the same outcome, and the one the test of its kind
    // expects.
    const planted = [_]struct { name: []const u8, expected: []const u8 }{
        .{ .name = "a flipped byte of section 4, not re-sealed", .expected = "error.ChecksumMismatch" },
        .{ .name = "the same byte re-sealed in the section, not in the manifest", .expected = "error.LexicalSectionChecksumMismatch" },
        .{ .name = "a re-sealed zero gap in a carried posting", .expected = "error.InvalidPositions" },
        .{ .name = "a re-sealed byte appended to section 4", .expected = "error.InvalidLexicalSection" },
        .{ .name = "section 4 one byte short, re-sealed", .expected = "error.InvalidLexicalSection" },
        .{ .name = "a re-sealed byte appended to section 5", .expected = "error.InvalidLexicalSection" },
        .{ .name = "section 5 one byte short, re-sealed", .expected = "error.InvalidLexicalSection" },
        .{ .name = "truncated by 7 bytes, manifest unchanged", .expected = "error.LexicalSectionSizeMismatch" },
        .{ .name = "truncated by 7 bytes, manifest follows", .expected = "error.Truncated" },
        .{ .name = "one term more than the manifest holds, re-sealed", .expected = "error.TermCapacityTooSmall" },
        .{ .name = "one term fewer than the section holds, re-sealed", .expected = "error.InvalidSectionLength" },
    };
    for (planted, 0..) |case, which| {
        const bytes = try a.dupe(u8, good);
        var reseal = true;
        var sync = true;
        var shaped: []u8 = bytes;
        switch (which) {
            0 => {
                bytes[range.start] ^= 0x01;
                reseal = false;
                sync = false;
            },
            1 => {
                bytes[range.start] ^= 0x01;
                sync = false;
            },
            2 => {
                // The second ordinal of a posting, a one-byte gap set to zero (S4-T13 ruling 2(b)).
                const index = try lexical_segment_module.decodeWith(good, try a.alloc(@import("core").postings.TermEntry, header.term_count), try a.alloc(@import("core").postings.Posting, header.posting_count), try a.alloc(u32, header.document_count), .{ .inspected = header, .term_text_allocator = a });
                var at: usize = 0;
                var target: ?usize = null;
                for (index.postings) |posting| {
                    for (0..posting.term_frequency) |k| {
                        const here = at;
                        const value = @import("core").postings.readVarint(index.positions.?.positions, &at).?;
                        if (target == null and k == 1 and at == here + 1 and value != 0) target = here;
                    }
                }
                bytes[range.start + target.?] = 0;
            },
            3, 4, 5, 6 => {
                const in_positions = which < 5;
                const grow = which == 3 or which == 5;
                const section_start = if (in_positions) range.start else range.start + range.len;
                const section_len = if (in_positions) range.len else header.offsets_bytes;
                const end = section_start + section_len;
                const field = if (in_positions) lex_positions_len_at else lex_offsets_len_at;
                shaped = if (grow)
                    try std.mem.concat(a, u8, &.{ good[0..end], &.{0x00}, good[end..] })
                else
                    try std.mem.concat(a, u8, &.{ good[0 .. end - 1], good[end..] });
                std.mem.writeInt(u64, shaped[field..][0..8], if (grow) section_len + 1 else section_len - 1, .little);
            },
            7 => {
                shaped = bytes[0 .. bytes.len - 7];
                reseal = false;
                sync = false;
            },
            8 => {
                shaped = bytes[0 .. bytes.len - 7];
                reseal = false;
            },
            9 => {
                std.mem.writeInt(u32, bytes[lex_terms_at..][0..4], @as(u32, @intCast(header.term_count + 1)), .little);
            },
            10 => {
                std.mem.writeInt(u32, bytes[lex_terms_at..][0..4], @as(u32, @intCast(header.term_count - 1)), .little);
            },
            else => unreachable,
        }
        try setLexical(&streamed, shaped, reseal, sync, good_manifest);
        try setLexical(&decoded, shaped, reseal, sync, good_manifest);
        const via_stream = try outcomeText(&streamed, request, .{});
        const via_decode = try outcomeText(&decoded, request, .{ .decode_previous_lexical = true });
        std.debug.print("S6-T34 planted: {s}: streamed {s}, decoding path {s}\n", .{ case.name, via_stream, via_decode });
        try std.testing.expectEqualStrings(via_decode, via_stream);
        try std.testing.expectEqualStrings(case.expected, via_stream);
        // Nothing was published, and the good section put back, the update runs.
        try streamed.out.writeFile(io, .{ .sub_path = good_manifest.lexical_file, .data = good });
        try streamed.out.writeFile(io, .{ .sub_path = "MANIFEST", .data = good_manifest_bytes });
        try decoded.out.writeFile(io, .{ .sub_path = good_manifest.lexical_file, .data = good });
        try decoded.out.writeFile(io, .{ .sub_path = "MANIFEST", .data = good_manifest_bytes });
    }
    try std.testing.expectEqualStrings(try decoded.listing(), try streamed.listing());
}

test "S6-T34 ruling 12(ii): any one byte of a previous section changed and re-sealed is refused alike by both paths, or merged to the same bytes" {
    var streamed = try Fixture.init();
    defer streamed.deinit();
    var decoded = try Fixture.init();
    defer decoded.deinit();
    var model_s = std.ArrayList(StreamModelFile).empty;
    var model_d = std.ArrayList(StreamModelFile).empty;
    var counter_s: usize = 0;
    var counter_d: usize = 0;
    var prng_s = std.Random.DefaultPrng.init(91);
    var prng_d = std.Random.DefaultPrng.init(91);
    _ = try damageFixture(&streamed, prng_s.random(), &model_s, &counter_s);
    _ = try damageFixture(&decoded, prng_d.random(), &model_d, &counter_d);
    var flips = std.Random.DefaultPrng.init(5);
    const random = flips.random();
    var refused: usize = 0;
    var accepted: usize = 0;
    var by_name = std.StringHashMap(usize).init(streamed.arena());
    const a = streamed.arena();
    const masks = [_]u8{ 0x01, 0x02, 0x04, 0x10, 0x80, 0xff };
    for (0..600) |round| {
        // S6-T56 (CAP-28): the request changes the file to words it has not held, every round, or a
        // round that follows an accepted one would change nothing and keep its generation.
        const request = try joinChanges(a, "[]", &.{try opJson(a, "change", model_s.items[0].path, try std.fmt.allocPrint(a, "alpha canal harbour fresh words only {d}", .{round}))});
        const good_manifest = try currentManifest(&streamed);
        const good_manifest_bytes = try streamed.out.readFileAlloc(io, "MANIFEST", a, .unlimited);
        const good = try streamed.out.readFileAlloc(io, good_manifest.lexical_file, a, .unlimited);
        const bytes = try a.dupe(u8, good);
        // Anywhere in the section but the checksum itself (re-sealed below).
        var at = random.uintLessThan(usize, bytes.len);
        while (at >= 80 and at < 88) at = random.uintLessThan(usize, bytes.len);
        bytes[at] ^= masks[random.uintLessThan(usize, masks.len)];
        try setLexical(&streamed, bytes, true, true, good_manifest);
        try setLexical(&decoded, bytes, true, true, good_manifest);
        const via_stream = try outcomeText(&streamed, request, .{});
        const via_decode = try outcomeText(&decoded, request, .{ .decode_previous_lexical = true });
        if (!std.mem.eql(u8, via_decode, via_stream)) {
            std.debug.print("S6-T34 flip at {d}: streamed {s}, decoding path {s}\n", .{ at, via_stream, via_decode });
            return error.TestUnexpectedResult;
        }
        if (std.mem.eql(u8, via_stream, "ok")) {
            // Another well-formed section: both published, the same bytes.
            try std.testing.expectEqualStrings(try decoded.listing(), try streamed.listing());
            accepted += 1;
        } else {
            refused += 1;
            const entry = try by_name.getOrPut(via_stream);
            if (!entry.found_existing) entry.value_ptr.* = 0;
            entry.value_ptr.* += 1;
            try streamed.out.writeFile(io, .{ .sub_path = good_manifest.lexical_file, .data = good });
            try streamed.out.writeFile(io, .{ .sub_path = "MANIFEST", .data = good_manifest_bytes });
            try decoded.out.writeFile(io, .{ .sub_path = good_manifest.lexical_file, .data = good });
            try decoded.out.writeFile(io, .{ .sub_path = "MANIFEST", .data = good_manifest_bytes });
        }
    }
    std.debug.print("S6-T34 flips: 600 re-sealed one-byte changes, {d} refused alike, {d} merged to the same bytes\n", .{ refused, accepted });
    var it = by_name.iterator();
    while (it.next()) |entry| std.debug.print("  {s}: {d}\n", .{ entry.key_ptr.*, entry.value_ptr.* });
    try std.testing.expect(refused > 0);
}

// S6-T36 ruling 27: the blocks a fresh build takes out of the call's arena (the
// interner's table, the build's child arena, the encoder's three lists) come
// from one allocator each, which a test build lets a test set.

/// An allocator that forwards to `parent` and counts: the bytes alive now, the
/// most that were alive at once, and the number of allocations.
const Tally = struct {
    parent: std.mem.Allocator,
    live: usize = 0,
    peak: usize = 0,
    allocations: usize = 0,

    fn allocator(t: *Tally) std.mem.Allocator {
        return .{ .ptr = t, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }

    fn grow(t: *Tally, by: usize) void {
        t.live += by;
        t.peak = @max(t.peak, t.live);
    }

    fn alloc(ctx: *anyopaque, len: usize, alignment: std.mem.Alignment, ra: usize) ?[*]u8 {
        const t: *Tally = @ptrCast(@alignCast(ctx));
        const result = t.parent.rawAlloc(len, alignment, ra) orelse return null;
        t.allocations += 1;
        t.grow(len);
        return result;
    }

    fn resize(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ra: usize) bool {
        const t: *Tally = @ptrCast(@alignCast(ctx));
        if (!t.parent.rawResize(memory, alignment, new_len, ra)) return false;
        if (new_len > memory.len) t.grow(new_len - memory.len) else t.live -= memory.len - new_len;
        return true;
    }

    fn remap(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ra: usize) ?[*]u8 {
        const t: *Tally = @ptrCast(@alignCast(ctx));
        const result = t.parent.rawRemap(memory, alignment, new_len, ra) orelse return null;
        if (new_len > memory.len) t.grow(new_len - memory.len) else t.live -= memory.len - new_len;
        return result;
    }

    fn free(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, ra: usize) void {
        const t: *Tally = @ptrCast(@alignCast(ctx));
        t.parent.rawFree(memory, alignment, ra);
        t.live -= memory.len;
    }
};

/// Both seams set to `allocator` for the rest of the scope; `restore` puts them back.
const BlockSeams = struct {
    build: ?std.mem.Allocator,
    encoder: ?std.mem.Allocator,

    fn set(allocator: std.mem.Allocator) BlockSeams {
        const saved = BlockSeams{ .build = apply.test_build_blocks_allocator, .encoder = @import("core").lexical_segment.test_encoder_lists_allocator };
        apply.test_build_blocks_allocator = allocator;
        @import("core").lexical_segment.test_encoder_lists_allocator = allocator;
        return saved;
    }

    fn restore(saved: BlockSeams) void {
        apply.test_build_blocks_allocator = saved.build;
        @import("core").lexical_segment.test_encoder_lists_allocator = saved.encoder;
    }
};

const seam_roots = "[{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\"}]";

/// A batch of `count` files of invented words, `words` of them each, all
/// different from file to file when `distinct`.
fn seamFiles(a: std.mem.Allocator, count: usize, words: usize, distinct: bool) ![]const []const u8 {
    const changes = try a.alloc([]const u8, count);
    for (changes, 0..) |*change, i| {
        var text = std.ArrayList(u8).empty;
        for (0..words) |k| {
            const n = if (distinct) i * words + k else k;
            try text.print(a, "w{d}x{d} ", .{ n, n % 7 });
        }
        change.* = try add(a, "home", try std.fmt.allocPrint(a, "d{d}.txt", .{i}), text.items, "");
    }
    return changes;
}

/// The same files in a root that requires 40 labels, and one last file that
/// brings 40 more: the build refuses it (a record holds at most 64 labels)
/// after the files before it are chunked, tokenized and interned.
fn refusedBatch(a: std.mem.Allocator, count: usize) ![]const u8 {
    var roots = std.ArrayList(u8).empty;
    try roots.appendSlice(a, "[{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\",\"required_labels\":[");
    for (0..40) |i| try roots.print(a, "{s}\"r{d}\"", .{ if (i == 0) "" else ",", i });
    try roots.appendSlice(a, "]}]");
    var more = std.ArrayList(u8).empty;
    try more.appendSlice(a, "[");
    for (0..40) |i| try more.print(a, "{s}\"f{d}\"", .{ if (i == 0) "" else ",", i });
    try more.appendSlice(a, "]");
    const changes = try a.alloc([]const u8, count + 1);
    for (changes[0..count], 0..) |*change, i| {
        var text = std.ArrayList(u8).empty;
        for (0..50) |k| try text.print(a, "t{d}y{d} ", .{ i * 50 + k, k });
        change.* = try add(a, "home", try std.fmt.allocPrint(a, "a{d:0>3}.txt", .{i}), text.items, "");
    }
    changes[count] = try add(a, "home", "zzz-last.txt", "the file that brings too many labels", more.items);
    return joinChanges(a, roots.items, changes);
}

test "S6-T36 ruling 27 (a): a fresh build, finished or refused partway, leaves nothing allocated in the blocks it moved" {
    var checked = std.heap.DebugAllocator(.{}){};
    var tally = Tally{ .parent = checked.allocator() };
    const saved = BlockSeams.set(tally.allocator());
    defer saved.restore();
    {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        _ = try f.applyOk(try joinChanges(a, seam_roots, try seamFiles(a, 12, 40, true)), .{});
        try std.testing.expect(tally.allocations > 6);
        try std.testing.expectEqual(@as(usize, 0), tally.live);
    }
    // The counters are read afresh for the refused build: what they say
    // from here on was allocated by it alone (nothing is alive between the two).
    try std.testing.expectEqual(@as(usize, 0), tally.live);
    tally.allocations = 0;
    tally.peak = 0;
    {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        const refused = try f.applyFail(try refusedBatch(a, 12), .{});
        try std.testing.expect(std.mem.indexOf(u8, refused.message, "more than 64 labels") != null);
        // The twelve files before the refused one were interned and chunked.
        try std.testing.expect(tally.allocations > 6);
        try std.testing.expect(tally.peak > 4096);
        try std.testing.expectEqual(@as(usize, 0), tally.live);
    }
    try std.testing.expectEqual(std.heap.Check.ok, checked.deinit());
}

test "S6-T36 ruling 27 (b): each allocation of a small fresh build fails in turn: OutOfMemory, and nothing is left allocated" {
    var checked = std.heap.DebugAllocator(.{}){};
    var failed_runs: usize = 0;
    var fail_index: usize = 0;
    while (true) : (fail_index += 1) {
        var failing = std.testing.FailingAllocator.init(checked.allocator(), .{ .fail_index = fail_index });
        const saved = BlockSeams.set(failing.allocator());
        defer saved.restore();
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        const request = try joinChanges(a, seam_roots, try seamFiles(a, 3, 12, true));
        if (apply.applyChanges(a, io, f.out, request, .{})) |result| {
            switch (result) {
                .ok => {},
                .failed => return error.TestUnexpectedResult,
            }
            // The index is built: no allocation was refused in this run.
            try std.testing.expect(!failing.has_induced_failure);
            try std.testing.expectEqual(failing.allocated_bytes, failing.freed_bytes);
            break;
        } else |err| {
            try std.testing.expectEqual(error.OutOfMemory, err);
            try std.testing.expect(failing.has_induced_failure);
            try std.testing.expectEqual(failing.allocated_bytes, failing.freed_bytes);
            failed_runs += 1;
        }
        try std.testing.expect(fail_index < 10_000);
    }
    std.debug.print("S6-T36 ruling 27 (b): {d} allocations refused in turn, each run ended in OutOfMemory with nothing left\n", .{failed_runs});
    // The interner's table, the arena's nodes and the encoder's three lists.
    try std.testing.expect(failed_runs >= 6);
    try std.testing.expectEqual(std.heap.Check.ok, checked.deinit());
}

test "S6-T36 ruling 27 (c): the interner's table is freed at each doubling, so the blocks alive at once stay under the bound" {
    var checked = std.heap.DebugAllocator(.{}){};
    var tally = Tally{ .parent = checked.allocator() };
    const saved = BlockSeams.set(tally.allocator());
    defer saved.restore();
    {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        // About 30,000 distinct terms: a table of 65,536 slots at the end.
        _ = try f.applyOk(try joinChanges(a, seam_roots, try seamFiles(a, 6, 5000, true)), .{});
    }
    std.debug.print("S6-T36 ruling 27 (c): the most bytes alive at once in the moved blocks: {d} over {d} allocations\n", .{ tally.peak, tally.allocations });
    try std.testing.expectEqual(@as(usize, 0), tally.live);
    // Measured on this corpus (6 files of 5,000 distinct terms; the numbers do not depend on
    // the machine): 2,998,206 bytes at most alive at once as the code stands, 8,260,395 with
    // the interner's tables kept until the end (a plant: the table on an arena, every table a
    // doubling outgrew alive with it). The bound is halfway.
    try std.testing.expect(tally.peak < 5_600_000);
    try std.testing.expectEqual(std.heap.Check.ok, checked.deinit());
}

// S6-T61 ruling 4 (FB4): at the write's highest point, the manifest's bind, the
// four buffers nothing reads any more are given back.

var bind_tally: ?*Tally = null;
var bind_calls: usize = 0;
var bind_live_sum: usize = 0;
var bind_live_max: usize = 0;

fn readBindTally() void {
    const t = bind_tally.?;
    bind_calls += 1;
    bind_live_sum += t.live;
    bind_live_max = @max(bind_live_max, t.live);
}

/// The ruling-4 update: a root that retains its source (c4) with read files, an empty file (an
/// `unchunked` entry, c8), two waiting entries (c8) and the profile on (c1, the default).
fn bufferBatch(a: std.mem.Allocator, round: usize) ![]const u8 {
    return bufferBatchWith(a, round, &.{});
}

/// `bufferBatch` with more changes after its own.
fn bufferBatchWith(a: std.mem.Allocator, round: usize, more: []const []const u8) ![]const u8 {
    var changes = std.ArrayList([]const u8).empty;
    try changes.appendSlice(a, try seamFiles(a, 6, 20, true));
    try changes.append(a, try add(a, "home", "empty.txt", "", ""));
    try changes.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"later/p{d}.md\",\"size\":100,\"mtime_ms\":1000}}", .{round}));
    try changes.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"later/q{d}.md\",\"size\":200,\"mtime_ms\":1000}}", .{round}));
    try changes.appendSlice(a, more);
    return joinChanges(a, seam_roots, changes.items);
}

test "S6-T61 ruling 4: the four write buffers are given back before the manifest is bound" {
    var checked = std.heap.DebugAllocator(.{}){};
    var tally = Tally{ .parent = checked.allocator() };
    const saved = BlockSeams.set(tally.allocator());
    defer saved.restore();
    bind_tally = &tally;
    bind_calls = 0;
    bind_live_sum = 0;
    bind_live_max = 0;
    apply.test_at_manifest_bind = readBindTally;
    defer apply.test_at_manifest_bind = null;
    apply.test_buffers_made = .{};
    incremental_state.test_payloads_made = 0;
    {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        _ = try f.applyOk(try bufferBatch(a, 0), .{});
        _ = try f.applyOk(try bufferBatch(a, 1), .{});
    }
    // Each of the four was made with something in it, in each of the two writes.
    try std.testing.expectEqual(@as(usize, 2), bind_calls);
    try std.testing.expectEqual(@as(usize, 2), apply.test_buffers_made.pending);
    try std.testing.expectEqual(@as(usize, 2), apply.test_buffers_made.unchunked);
    try std.testing.expectEqual(@as(usize, 2), apply.test_buffers_made.meta_first);
    try std.testing.expectEqual(@as(usize, 2), apply.test_buffers_made.heads);
    try std.testing.expectEqual(@as(usize, 2), apply.test_buffers_made.refs);
    try std.testing.expectEqual(@as(usize, 2), incremental_state.test_payloads_made);
    // Nothing of them was alive in the blocks when the manifest was bound, nor is anything after.
    try std.testing.expectEqual(@as(usize, 0), bind_live_max);
    try std.testing.expectEqual(@as(usize, 0), tally.live);
    try std.testing.expect(tally.allocations > 6);
    try std.testing.expectEqual(std.heap.Check.ok, checked.deinit());
}

/// The same pieces as `refusedBatch`, with a waiting entry in the batch ahead of the refused file.
fn refusedWithWaiting(a: std.mem.Allocator) ![]const u8 {
    const plain = try refusedBatch(a, 4);
    const marker = "{\"op\":\"add\",\"root_id\":\"home\",\"path\":\"zzz-last.txt\"";
    const at = std.mem.indexOf(u8, plain, marker).?;
    return std.fmt.allocPrint(a, "{s}{{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"a-wait.md\",\"size\":50,\"mtime_ms\":1000}},{s}", .{ plain[0..at], plain[at..] });
}

/// Each allocation of the blocks of the second update of `bufferBatch` (or of a refused batch)
/// is refused in turn: OutOfMemory every time, nothing left allocated.
fn failInTurn(refused: bool) !usize {
    var checked = std.heap.DebugAllocator(.{}){};
    var failed_runs: usize = 0;
    var fail_index: usize = 0;
    while (true) : (fail_index += 1) {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        {
            const saved = BlockSeams.set(checked.allocator());
            defer saved.restore();
            _ = try f.applyOk(try bufferBatch(a, 0), .{});
        }
        var failing = std.testing.FailingAllocator.init(checked.allocator(), .{ .fail_index = fail_index });
        const saved = BlockSeams.set(failing.allocator());
        defer saved.restore();
        const request = if (refused) try refusedWithWaiting(a) else try bufferBatch(a, 1);
        if (apply.applyChanges(a, io, f.out, request, .{})) |result| {
            switch (result) {
                .ok => if (refused) return error.TestUnexpectedResult,
                .failed => |failure| {
                    if (!refused) return error.TestUnexpectedResult;
                    try std.testing.expect(std.mem.indexOf(u8, failure.message, "more than 64 labels") != null);
                },
            }
            try std.testing.expect(!failing.has_induced_failure);
            try std.testing.expectEqual(failing.allocated_bytes, failing.freed_bytes);
            break;
        } else |err| {
            try std.testing.expectEqual(error.OutOfMemory, err);
            try std.testing.expect(failing.has_induced_failure);
            try std.testing.expectEqual(failing.allocated_bytes, failing.freed_bytes);
            failed_runs += 1;
        }
        try std.testing.expect(fail_index < 10_000);
    }
    try std.testing.expectEqual(std.heap.Check.ok, checked.deinit());
    return failed_runs;
}

test "S6-T61 ruling 5: each allocation in the blocks of such an update fails in turn: OutOfMemory, and nothing is left allocated" {
    const update_runs = try failInTurn(false);
    const refused_runs = try failInTurn(true);
    std.debug.print("S6-T61 ruling 5: {d} allocations of an update's blocks and {d} of a refused build's refused in turn, each run ended in OutOfMemory with nothing left\n", .{ update_runs, refused_runs });
    // The exact numbers of failure points (S6-T61 rework 1, ruling 14): every allocation that goes
    // through the seam before the build ends, each one refused in turn. A buffer taken from the
    // call's arena instead of the blocks, with its counter kept, lowers the count and fails here.
    // The update's 15 are made up (each part measured by taking that one buffer from the call's
    // arena, which lowers the count by the part): 3 for the two lists' arenas (the nodes the
    // `pending` and `unchunked` lists grow into), 1 for `first`'s arena (one node, sized before the
    // writer starts: S6-T62 ruling 3; it was 2), 2 for `heads` and `refs`,
    // 6 for the state payload (its string table, its lists and the payload), and since S6-T63
    // (12 to 15), for what the previous generation is read into: 1 for the state's `files` array and
    // 2 for the meta's lists. The batch's six files
    // are unchanged from the first update, so nothing is chunked or interned: no other block is
    // made. The refused build's count is not fixed (S6-T62 ruling 4): its blocks are the list
    // nodes of `pending` and `unchunked` (a carried empty file) and the chunk loop's blocks for the
    // four new files (the interner's table, the build's and the token lists' arenas); the refusal
    // is raised in the chunk loop, before the lexical build, so that all the run has to show is
    // that at least one of them was refused.
    try std.testing.expectEqual(@as(usize, 15), update_runs);
    try std.testing.expect(refused_runs >= 1);
}

// S6-T67 e (S6-T61's V3): the write buffers' error paths where the failing step is not the seam's.

/// The call's allocator of a write: an arena (so that a refused write leaks nothing of its own)
/// whose allocation numbered `fail_at`, and every one after it, is refused. A resize or a remap
/// is refused too, so that every growth is an allocation and a failure point.
const FailingCall = struct {
    arena: std.mem.Allocator,
    fail_at: usize,
    calls: usize = 0,
    refused: bool = false,

    fn allocator(self: *FailingCall) std.mem.Allocator {
        return .{ .ptr = self, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }
    fn alloc(ctx: *anyopaque, len: usize, alignment: std.mem.Alignment, ret_addr: usize) ?[*]u8 {
        const self: *FailingCall = @ptrCast(@alignCast(ctx));
        if (self.calls >= self.fail_at) {
            self.refused = true;
            return null;
        }
        self.calls += 1;
        return self.arena.rawAlloc(len, alignment, ret_addr);
    }
    fn resize(_: *anyopaque, _: []u8, _: std.mem.Alignment, _: usize, _: usize) bool {
        return false;
    }
    fn remap(_: *anyopaque, _: []u8, _: std.mem.Alignment, _: usize, _: usize) ?[*]u8 {
        return null;
    }
    fn free(_: *anyopaque, _: []u8, _: std.mem.Alignment, _: usize) void {}
};

test "S6-T67 e: each allocation of the call's own allocator in such an update fails in turn: nothing of the blocks is left or freed twice" {
    var failed_runs: usize = 0;
    var fail_at: usize = 0;
    while (true) : (fail_at += 1) {
        // Over the testing allocator: a second free of a block panics, a block never freed stays counted.
        var blocks = @import("core").update_release_test.Counting{ .backing = std.testing.allocator };
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        _ = try f.applyOk(try bufferBatch(a, 0), .{});
        // S6-T67 ruling 9: one file the first write did not have, so that the blocks hold fresh
        // terms when the call's allocator fails.
        const fresh = try add(a, "home", "fresh.md", "a quayside ledger of mackerel crates\n", "");
        const request = try bufferBatchWith(a, 1, &.{fresh});
        var call_arena = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer call_arena.deinit();
        var call = FailingCall{ .arena = call_arena.allocator(), .fail_at = fail_at };
        const saved = BlockSeams.set(blocks.allocator());
        const outcome = apply.applyChanges(call.allocator(), io, f.out, request, .{});
        saved.restore();
        if (outcome) |result| {
            try std.testing.expect(result == .ok);
        } else |err| {
            try std.testing.expect(err == error.OutOfMemory or err == error.WriteFailed);
            try std.testing.expect(call.refused);
            failed_runs += 1;
        }
        errdefer std.debug.print("allocation {d} of the call's allocator refused\n", .{fail_at});
        try std.testing.expectEqual(@as(usize, 0), blocks.live_allocs);
        try std.testing.expectEqual(@as(usize, 0), blocks.live_bytes);
        // Some refusals are answered by another way and the write ends well: the sweep ends at the
        // first run in which nothing was refused.
        if (!call.refused) break;
        try std.testing.expect(fail_at < 20_000);
    }
    std.debug.print("S6-T67 e: {d} of {d} points of the call's allocator ended the update in an error, each with nothing left in the blocks\n", .{ failed_runs, fail_at });
    // The write asks its allocator many times (129 when this was written): a sweep that stopped
    // early would show none of the steps after the early frees. The floor is under half of that.
    try std.testing.expect(failed_runs > 60);
}

test "S6-T62 ruling 19: the arena of the first manifest text is sized for the entries, so a long meta asks the blocks no more" {
    // A fresh build of waiting entries only: nothing is chunked or interned, and there is no
    // previous generation, so the counts are those of the build's own buffers. The blocks refuse
    // every resize, so that an arena that has to grow asks for another node, which shows here.
    var counting = @import("core").update_release_test.Counting{ .backing = std.testing.allocator };
    const saved = BlockSeams.set(counting.allocator());
    defer saved.restore();
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    var changes = std.ArrayList([]const u8).empty;
    for (0..300) |i| try changes.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"later/{d:0>4}-a-file-that-waits-for-its-bytes.md\",\"size\":100,\"mtime_ms\":1000}}", .{i}));
    _ = try f.applyOk(try joinChanges(a, seam_roots, changes.items), .{});
    // The text `meta` is made of is far longer than the 4 KiB the estimate starts from.
    const metadata = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    try std.testing.expect(metadata.meta.len > 4 * 4096);
    std.debug.print("S6-T62 ruling 19: {d} allocations in the blocks of a fresh build of 300 waiting entries, meta {d} bytes\n", .{ counting.calls, metadata.meta.len });
    try std.testing.expectEqual(@as(usize, 0), counting.live_bytes);
    // Exact: with the entries left out of the estimate, the text's arena grows node by node and the
    // count rises.
    try std.testing.expectEqual(@as(usize, 16), counting.calls);
}

// S6-T63: an update gives the previous state's `files` and the previous meta's lists back after the
// keep block.

/// The route an update takes its previous state by.
const PreviousRoute = enum {
    /// The generation's bound state section.
    bound,
    /// A `MANIFEST` that binds no state, beside a full version 2 `INDEX-STATE.json`.
    pointer,
    /// A `MANIFEST` that binds no state, and no usable `INDEX-STATE.json`: the reconstruction,
    /// which keeps the `pending` and `unchunked` strings.
    none,
    /// S6-T67 b: the bound section as writers before v2.6 left it, `HYBSTA02`.
    bound_sta02,
    /// S6-T67 b: the bound section as 0.3.0 left it, the JSON `HYBSTA01`.
    bound_sta01,
};

const lists_options = apply.Options{ .max_file_bytes = 200 };

/// A generation with read files, an empty one (`unchunked`), a too large one (`skipped`) and ten
/// waiting entries (`pending`).
fn listsFirst(a: std.mem.Allocator) ![]const u8 {
    var changes = std.ArrayList([]const u8).empty;
    for (0..4) |i| try changes.append(a, try add(a, "home", try std.fmt.allocPrint(a, "r{d}.md", .{i}), try std.fmt.allocPrint(a, "harbour note {d} about the lantern oil\n", .{i}), ""));
    try changes.append(a, try add(a, "home", "empty.txt", "", ""));
    try changes.append(a, try add(a, "home", "big.txt", "tide " ** 60, "[\"family\"]"));
    for (0..10) |i| try changes.append(a, try std.fmt.allocPrint(a, "{{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"later/p{d}.md\",\"size\":{d},\"mtime_ms\":1000,\"required_labels\":[\"family\"]}}", .{ i, 100 + i }));
    return joinChanges(a, seam_roots, changes.items);
}

/// The update kinds a to f of S6-T60, in order.
fn listsSteps(a: std.mem.Allocator) ![6][]const u8 {
    const pending = "{{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"later/{s}.md\",\"size\":7,\"mtime_ms\":2000}}";
    const remove = "{{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"later/{s}.md\"}}";
    return .{
        // a: a waiting entry becomes a read file.
        try joinChanges(a, "[]", &.{try add(a, "home", "later/p0.md", "the first waiting file arrived\n", "[\"family\"]")}),
        // b: a waiting entry removed.
        try joinChanges(a, "[]", &.{try std.fmt.allocPrint(a, remove, .{"p1"})}),
        // c: a read file changed.
        try joinChanges(a, "[]", &.{try add(a, "home", "r0.md", "harbour note 0 now about the tide tables\n", "")}),
        // d: several of a and of b.
        try joinChanges(a, "[]", &.{ try add(a, "home", "later/p2.md", "a second waiting file arrived\n", "[\"family\"]"), try add(a, "home", "later/p3.md", "a third waiting file arrived\n", "[\"family\"]"), try std.fmt.allocPrint(a, remove, .{"p4"}), try std.fmt.allocPrint(a, remove, .{"p5"}) }),
        // e: new waiting entries.
        try joinChanges(a, "[]", &.{ try std.fmt.allocPrint(a, pending, .{"n0"}), try std.fmt.allocPrint(a, pending, .{"n1"}) }),
        // f: an empty list.
        "{\"changes\":[]}",
    };
}

fn takeRoute(f: *Fixture, route: PreviousRoute) !void {
    if (route == .bound) return;
    const a = f.arena();
    const metadata = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    const committed = (try incremental_state.load(a, io, f.out)).?;
    if (route == .bound_sta02 or route == .bound_sta01) {
        const section = if (route == .bound_sta02)
            try incremental_state.encodeSection(a, committed)
        else
            try @import("core").state_section.encode(a, try incremental_state.encode(a, committed));
        try std.testing.expectEqualStrings(if (route == .bound_sta02) "HYBSTA02" else "HYBSTA01", section[0..8]);
        try f.out.writeFile(io, .{ .sub_path = metadata.state.?.file, .data = section });
        const rebound = try manifest.withState(metadata, metadata.state.?.file, section);
        const buffer = try a.alloc(u8, try manifest.encodedLength(rebound));
        try publication.writeAtomicFile(f.out, io, publication.current_manifest_file, try manifest.encode(rebound, buffer), true);
        return;
    }
    var unbound = metadata;
    unbound.state = null;
    unbound.state_v3 = false;
    const buffer = try a.alloc(u8, try manifest.encodedLength(unbound));
    try publication.writeAtomicFile(f.out, io, publication.current_manifest_file, try manifest.encode(unbound, buffer), true);
    if (route == .pointer) try incremental_state.save(io, f.out, a, committed);
}

var release_calls: usize = 0;
var release_before: [2]usize = .{ 0, 0 };
var release_after: [2]usize = .{ 0, 0 };

fn noteRelease(before: [2]usize, after: [2]usize) void {
    release_calls += 1;
    release_before = before;
    release_after = after;
}

test "S6-T63 ruling 5: the previous state's files and the previous lists are given back after the keep block, on each route" {
    apply.test_after_previous_release = noteRelease;
    defer apply.test_after_previous_release = null;
    for ([_]PreviousRoute{ .bound, .pointer, .none }) |route| {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        _ = try f.applyOk(try listsFirst(a), lists_options);
        try takeRoute(&f, route);
        release_calls = 0;
        _ = try f.applyOk((try listsSteps(a))[0], lists_options);
        try std.testing.expectEqual(@as(usize, 1), release_calls);
        // Only a bound section's decoded `files` come from the arena.
        try std.testing.expectEqual(route == .bound, release_before[0] != 0);
        try std.testing.expect(release_before[1] != 0);
        try std.testing.expectEqual([2]usize{ 0, 0 }, release_after);
    }
}

var lengths_calls: usize = 0;
var lengths_left: [4]?usize = .{ null, null, null, null };

fn noteLengths(lengths: [4]?usize) void {
    lengths_calls += 1;
    lengths_left = lengths;
}

test "S6-T65 (S6-T63 T4): after the release the previous state's files and the previous meta's three lists are empty" {
    apply.test_previous_lengths = noteLengths;
    defer apply.test_previous_lengths = null;
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try listsFirst(a), lists_options);
    // The generation released below holds files and all three lists, so that each length could be left full.
    const metadata = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    const before = try manifest.parseMeta(a, metadata.meta);
    try std.testing.expect(before.pending.len > 0 and before.unchunked.len > 0 and before.skipped.len > 0);
    lengths_calls = 0;
    _ = try f.applyOk((try listsSteps(a))[0], lists_options);
    try std.testing.expectEqual(@as(usize, 1), lengths_calls);
    try std.testing.expectEqual([4]?usize{ 0, 0, 0, 0 }, lengths_left);
}

test "S6-T65 ruling 14: an update reads the previous generation's profile binding with no second scan of meta" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try listsFirst(a), lists_options);
    const metadata = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
    // The generation updated below binds a profile section, so there is a binding to read.
    try std.testing.expect((try manifest.profileBinding(a, metadata.meta)) != null);
    const scans = manifest.test_binding_scans.load(.monotonic);
    const reads = manifest.test_binding_reads.load(.monotonic);
    _ = try f.applyOk((try listsSteps(a))[0], lists_options);
    // The one scan of a whole `meta` is the publish's check of what it is about to write; the
    // update itself reads the binding from the value kept by its one parse of the previous meta.
    try std.testing.expectEqual(scans + 1, manifest.test_binding_scans.load(.monotonic));
    try std.testing.expectEqual(reads + 1, manifest.test_binding_reads.load(.monotonic));
}

test "S6-T65 ruling 24: a refused profile binding counts as none, and the update goes on" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try listsFirst(a), lists_options);
    var metadata = try currentManifest(&f);
    // The section's name, in `meta`, changed to one the binding's check refuses.
    const meta = try a.dupe(u8, metadata.meta);
    const at = std.mem.indexOf(u8, meta, ".hybprf\"").?;
    meta[at + ".hybpr".len] = 'X';
    metadata.meta = meta;
    try writeManifest(&f, metadata);
    try std.testing.expectError(error.InvalidMeta, manifest.profileBinding(a, meta));
    _ = try f.applyOk((try listsSteps(a))[0], lists_options);
    // What the update published binds its own section again.
    try std.testing.expect((try manifest.profileBinding(a, (try currentManifest(&f)).meta)) != null);
}

/// The listing after each of the six update kinds over a new generation, each step taken by
/// `route`, with freed blocks filled with 0xAA.
fn listsRun(arena: std.mem.Allocator, route: PreviousRoute, keep: bool) ![6][]const u8 {
    var poison = @import("core").update_release_test.Counting{ .backing = std.testing.allocator };
    const saved = BlockSeams.set(poison.allocator());
    defer saved.restore();
    apply.test_keep_previous_lists = keep;
    defer apply.test_keep_previous_lists = false;
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    _ = try f.applyOk(try listsFirst(a), lists_options);
    // The first write passes the same point with nothing to give back.
    release_calls = 0;
    var listings: [6][]const u8 = undefined;
    for (try listsSteps(a), &listings) |step, *listing| {
        try takeRoute(&f, route);
        _ = try f.applyOk(step, lists_options);
        listing.* = try arena.dupe(u8, try f.listing());
        // S6-T67 ruling 8: the held and the released runs are only compared with each other, so
        // the too large file's record is asked for by itself. Lists given back too early lose it.
        const now = try manifest.decode(try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited));
        try std.testing.expectEqual(@as(usize, 1), (try manifest.parseMeta(a, now.meta)).skipped.len);
    }
    try std.testing.expectEqual(@as(usize, 0), poison.live_bytes);
    return listings;
}

test "S6-T63 ruling 5: with freed blocks poisoned, each update kind publishes what it publishes with the early release off" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    apply.test_after_previous_release = noteRelease;
    defer apply.test_after_previous_release = null;
    // S6-T67 b: the older bound sections too. A state rewritten older is not the writers' form, so
    // the last step (kind f) does not keep the generation there.
    for ([_]PreviousRoute{ .bound, .pointer, .none, .bound_sta02, .bound_sta01 }) |route| {
        const held = try listsRun(arena, route, true);
        try std.testing.expectEqual(@as(usize, 0), release_calls);
        const released = try listsRun(arena, route, false);
        // On a bound state the last step (kind f) keeps the generation and returns before the point.
        try std.testing.expectEqual(@as(usize, if (route == .bound) 5 else 6), release_calls);
        for (held, released) |want, got| try std.testing.expectEqualStrings(want, got);
    }
    // S6-T67 b: a version 1 folder, which has no `meta` and no state: the release runs over empty
    // lists. The generations after it are version 2 (the steps above).
    const held = try listsRunV1(arena, true);
    try std.testing.expectEqual(@as(usize, 0), release_calls);
    const released = try listsRunV1(arena, false);
    try std.testing.expectEqual(@as(usize, 2), release_calls);
    for (held, released) |want, got| try std.testing.expectEqualStrings(want, got);
}

/// S6-T67 b: `listsRun` over a version 1 folder: the listing after `listsFirst` (the write whose
/// previous generation is version 1) and after kind a.
fn listsRunV1(arena: std.mem.Allocator, keep: bool) ![2][]const u8 {
    var poison = @import("core").update_release_test.Counting{ .backing = std.testing.allocator };
    const saved = BlockSeams.set(poison.allocator());
    defer saved.restore();
    apply.test_keep_previous_lists = keep;
    defer apply.test_keep_previous_lists = false;
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    const documents = try a.alloc(hybrid.Document, 2);
    documents[0] = .{ .id = "one", .text = "harbour lantern", .path = "old/one.md", .start_line = 1, .end_line = 1 };
    documents[1] = .{ .id = "two", .text = "the tide tables", .path = "old/two.md", .start_line = 1, .end_line = 1 };
    const postings = @import("core").postings;
    const lexical_segment = @import("core").lexical_segment;
    const documents_encoded = try @import("core").segment.encode(documents, try a.alloc(u8, 4096));
    const index = try postings.build(documents, try a.alloc(postings.TermEntry, 32), try a.alloc(postings.Posting, 32), try a.alloc(u32, 2), try a.alloc(usize, 32));
    const lexical_encoded = try lexical_segment.encode(index, try a.alloc(u8, 4096));
    const v1 = try manifest.create(1, "analyzer-v2", "none", "documents-1.hybseg", "lexical-1.hyblex", documents_encoded, lexical_encoded);
    try publication.publish(f.out, io, try manifest.encode(v1, try a.alloc(u8, 4096)), documents_encoded, lexical_encoded);
    release_calls = 0;
    var listings: [2][]const u8 = undefined;
    _ = try f.applyOk(try listsFirst(a), lists_options);
    listings[0] = try arena.dupe(u8, try f.listing());
    try std.testing.expectEqual(@as(usize, if (keep) 0 else 1), release_calls);
    if (!keep) try std.testing.expectEqual([2]usize{ 0, 0 }, release_before);
    _ = try f.applyOk((try listsSteps(a))[0], lists_options);
    listings[1] = try arena.dupe(u8, try f.listing());
    try std.testing.expectEqual(@as(usize, 0), poison.live_bytes);
    return listings;
}

/// Each allocation of the blocks of update kind a over a generation with all three lists refused
/// in turn: OutOfMemory every time, nothing left allocated.
fn listsFailInTurn(route: PreviousRoute) !usize {
    var checked = std.heap.DebugAllocator(.{}){};
    var failed_runs: usize = 0;
    var fail_index: usize = 0;
    while (true) : (fail_index += 1) {
        var f = try Fixture.init();
        defer f.deinit();
        const a = f.arena();
        _ = try f.applyOk(try listsFirst(a), lists_options);
        try takeRoute(&f, route);
        var failing = std.testing.FailingAllocator.init(checked.allocator(), .{ .fail_index = fail_index });
        const saved = BlockSeams.set(failing.allocator());
        defer saved.restore();
        if (apply.applyChanges(a, io, f.out, (try listsSteps(a))[0], lists_options)) |result| {
            try std.testing.expect(result == .ok);
            try std.testing.expect(!failing.has_induced_failure);
            try std.testing.expectEqual(failing.allocated_bytes, failing.freed_bytes);
            break;
        } else |err| {
            try std.testing.expectEqual(error.OutOfMemory, err);
            try std.testing.expect(failing.has_induced_failure);
            try std.testing.expectEqual(failing.allocated_bytes, failing.freed_bytes);
            failed_runs += 1;
        }
        try std.testing.expect(fail_index < 10_000);
    }
    try std.testing.expectEqual(std.heap.Check.ok, checked.deinit());
    return failed_runs;
}

test "S6-T63 ruling 5: each allocation in the blocks of an update with all three previous lists fails in turn, and nothing is left" {
    const bound = try listsFailInTurn(.bound);
    const none = try listsFailInTurn(.none);
    std.debug.print("S6-T63 ruling 5: {d} allocations refused in turn with a bound state, {d} with none, each run ended in OutOfMemory with nothing left\n", .{ bound, none });
    try std.testing.expect(bound > 0 and none > 0);
}

fn listsThread(f: *Fixture, out: *[]const u8, failed: *bool) void {
    threadSteps(f, out) catch {
        failed.* = true;
    };
}

fn threadSteps(f: *Fixture, out: *[]const u8) !void {
    const a = f.arena();
    for (0..8) |_| {
        for (try listsSteps(a)) |step| _ = try f.applyOk(step, lists_options);
    }
    out.* = try f.listing();
}

test "S6-T63 ruling 5: two updates at once on two folders, from two threads, end as one at a time does" {
    var alone = try Fixture.init();
    defer alone.deinit();
    _ = try alone.applyOk(try listsFirst(alone.arena()), lists_options);
    var reference: []const u8 = "";
    try threadSteps(&alone, &reference);
    var fixtures: [2]Fixture = undefined;
    for (&fixtures) |*f| {
        f.* = try Fixture.init();
        _ = try f.applyOk(try listsFirst(f.arena()), lists_options);
    }
    defer for (&fixtures) |*f| f.deinit();
    var listings: [2][]const u8 = .{ "", "" };
    var failed: [2]bool = .{ false, false };
    var threads: [2]std.Thread = undefined;
    for (&threads, &fixtures, &listings, &failed) |*thread, *f, *listing, *bad| thread.* = try std.Thread.spawn(.{}, listsThread, .{ f, listing, bad });
    for (threads) |thread| thread.join();
    for (listings, failed) |listing, bad| {
        try std.testing.expect(!bad);
        try std.testing.expectEqualStrings(reference, listing);
    }
}

/// S6-T66: a batch of files for a fresh build: empty files, one-token files, a
/// file of one very long line (one chunk), the same text twice, and random
/// texts whose numbered words are first seen in later files, some not ASCII.
fn freshCorpus(a: std.mem.Allocator, random: std.Random) ![]const u8 {
    var changes = std.ArrayList([]const u8).empty;
    var long = std.ArrayList(u8).empty;
    for (0..4_000) |i| try long.print(a, "{s} {d} ", .{ vocabulary_words[random.uintLessThan(usize, vocabulary_words.len)], i % 700 });
    const twin = try randomText(a, random);
    for (0..30) |i| {
        const text = switch (i) {
            0, 17 => "",
            1 => "alpha",
            2 => "பள்ளி",
            3 => long.items,
            4, 29 => twin,
            // A chunk without a token.
            7 => "... --- !!!",
            else => if (i % 5 == 0) try std.fmt.allocPrint(a, "{s} caf\u{00E9} பள்ளி{d} late{d}", .{ try randomText(a, random), i % 3, i }) else try std.fmt.allocPrint(a, "{s} late{d}", .{ try randomText(a, random), i }),
        };
        try changes.append(a, try add(a, "home", try std.fmt.allocPrint(a, "f{d:0>2}.{s}", .{ i, if (i % 2 == 0) "md" else "txt" }), text, ""));
    }
    return joinChanges(a, seam_roots, changes.items);
}

test "S6-T66 ruling 14 (c1): a fresh build's lexical section is the reference path's, byte for byte" {
    var prng = std.Random.DefaultPrng.init(0x5366_5436_3602);
    const random = prng.random();
    for (0..12) |_| {
        var f = try Fixture.init();
        defer f.deinit();
        const before = apply.test_fresh_builds;
        _ = try f.applyOk(try freshCorpus(f.arena(), random), .{});
        try std.testing.expectEqual(before + 1, apply.test_fresh_builds);
        _ = try expectFreshParity(&f);
    }
}

var chunk_loop_tally: *const Tally = undefined;
var chunk_loop_live: usize = 0;

fn readChunkLoopTally() void {
    chunk_loop_live = chunk_loop_tally.live;
}

test "S6-T66 ruling 14 (c1): a fresh build keeps no token list to the end of its chunk loop" {
    var checked = std.heap.DebugAllocator(.{}){};
    var tally = Tally{ .parent = checked.allocator() };
    const saved = BlockSeams.set(tally.allocator());
    defer saved.restore();
    chunk_loop_tally = &tally;
    chunk_loop_live = std.math.maxInt(usize);
    apply.test_at_chunk_loop_end = readChunkLoopTally;
    defer apply.test_at_chunk_loop_end = null;
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    // 80,000 tokens of 40 words: their lists would be 1.9 MB of 24-byte
    // tokens in the blocks; the map and the terms' bytes are a few KiB.
    var changes = std.ArrayList([]const u8).empty;
    for (0..40) |i| {
        var text = std.ArrayList(u8).empty;
        for (0..2_000) |k| try text.print(a, "{s}{s}", .{ vocabulary_words[(i + k) % vocabulary_words.len], if (k % 9 == 8) "\n" else " " });
        try changes.append(a, try add(a, "home", try std.fmt.allocPrint(a, "d{d}.txt", .{i}), text.items, ""));
    }
    const before = apply.test_fresh_builds;
    _ = try f.applyOk(try joinChanges(a, seam_roots, changes.items), .{});
    try std.testing.expectEqual(before + 1, apply.test_fresh_builds);
    try std.testing.expect(chunk_loop_live < 256 * 1024);
}

test "S6-T66 ruling 14: an update of an existing index does not take the fresh build's path" {
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    var prng = std.Random.DefaultPrng.init(0x5366_5436_3603);
    const before = apply.test_fresh_builds;
    _ = try f.applyOk(try freshCorpus(a, prng.random()), .{});
    try std.testing.expectEqual(before + 1, apply.test_fresh_builds);
    // The chunk arena of the fresh build is not used by an update at all.
    var chunk_memory = Poisoned{ .arena = std.heap.ArenaAllocator.init(std.testing.allocator) };
    defer chunk_memory.arena.deinit();
    apply.test_chunk_arena_child = chunk_memory.allocator();
    defer apply.test_chunk_arena_child = null;
    // A change, an add, a removal and a waiting entry; then a batch that
    // changes every file, which carries no document.
    _ = try f.applyOk(try joinChanges(a, "[]", &.{
        try opJson(a, "change", "f05.txt", "alpha canal late99"),
        try opJson(a, "add", "new.txt", "lantern tide new1"),
        "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"f06.md\"}",
        "{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"later.md\",\"size\":10,\"mtime_ms\":1000}",
    }), .{});
    var all = std.ArrayList([]const u8).empty;
    for (0..30) |i| {
        if (i == 6) continue;
        try all.append(a, try opJson(a, "change", try std.fmt.allocPrint(a, "f{d:0>2}.{s}", .{ i, if (i % 2 == 0) "md" else "txt" }), try std.fmt.allocPrint(a, "boat harbour w{d}", .{i})));
    }
    _ = try f.applyOk(try joinChanges(a, "[]", all.items), .{});
    try std.testing.expectEqual(before + 1, apply.test_fresh_builds);
    try std.testing.expectEqual(@as(usize, 0), chunk_memory.allocations);
    _ = try expectFreshParity(&f);
}

/// S6-T66: memory that is filled with 0xAA when it is given back, and is not
/// used again while the test runs: a slice kept past its reset reads 0xAA.
const Poisoned = struct {
    arena: std.heap.ArenaAllocator,
    allocations: usize = 0,

    fn allocator(p: *Poisoned) std.mem.Allocator {
        return .{ .ptr = p, .vtable = &.{ .alloc = alloc, .resize = std.mem.Allocator.noResize, .remap = std.mem.Allocator.noRemap, .free = free } };
    }

    fn alloc(ctx: *anyopaque, len: usize, alignment: std.mem.Alignment, ra: usize) ?[*]u8 {
        const p: *Poisoned = @ptrCast(@alignCast(ctx));
        p.allocations += 1;
        return p.arena.allocator().rawAlloc(len, alignment, ra);
    }

    fn free(_: *anyopaque, memory: []u8, _: std.mem.Alignment, _: usize) void {
        @memset(memory, 0xAA);
    }
};

/// Markdown with CR LF, a byte-order mark, front matter and nested headings, a
/// file whose chunks are its own bytes, and texts of other kinds.
fn borrowingCorpus(a: std.mem.Allocator) ![]const u8 {
    const body = "intro line\n\n# One\n\nalpha canal\nlock boat\n\n## Two\n\nharbour lantern\n\n### Three\n\n" ++ ("tide alpha beta words of a long section\n" ** 90) ++ "\n# Four\n\n```\ncode here\n```\n\nlast line\n";
    const crlf = try std.mem.replaceOwned(u8, a, body, "\n", "\r\n");
    const front = "---\ntitle: Kalon\ntags: [mira, tuve]\nday: 3\n---\n\n";
    const files = [_]struct { path: []const u8, text: []const u8 }{
        .{ .path = "own.md", .text = body },
        .{ .path = "crlf.md", .text = crlf },
        .{ .path = "bom.md", .text = try std.mem.concat(a, u8, &.{ "\xEF\xBB\xBF", body }) },
        .{ .path = "front.md", .text = try std.mem.concat(a, u8, &.{ front, body }) },
        .{ .path = "front-crlf.md", .text = try std.mem.concat(a, u8, &.{ try std.mem.replaceOwned(u8, a, front, "\n", "\r\n"), crlf }) },
        .{ .path = "lines.txt", .text = body },
        .{ .path = "cr.md", .text = try std.mem.replaceOwned(u8, a, body, "\n", "\r") },
        .{ .path = "empty.md", .text = "" },
        .{ .path = "tamil.md", .text = "# பள்ளி\n\nவிடுமுறை பள்ளி\n\n## விடுமுறை\n\ncaf\u{00E9}\n" },
    };
    var changes = std.ArrayList([]const u8).empty;
    for (files) |file| try changes.append(a, try add(a, "home", file.path, file.text, ""));
    return joinChanges(a, seam_roots, changes.items);
}

test "S6-T66 ruling 14 (c4): with the chunk arena poisoned at each reset, a fresh build is the general path's, byte for byte" {
    // Both roots keep their source, so that the source section is compared too.
    var general = try Fixture.init();
    defer general.deinit();
    apply.test_general_path_only = true;
    const request = try borrowingCorpus(general.arena());
    _ = general.applyOk(request, .{}) catch |err| {
        apply.test_general_path_only = false;
        return err;
    };
    apply.test_general_path_only = false;

    var chunk_memory = Poisoned{ .arena = std.heap.ArenaAllocator.init(std.testing.allocator) };
    defer chunk_memory.arena.deinit();
    apply.test_chunk_arena_child = chunk_memory.allocator();
    defer apply.test_chunk_arena_child = null;
    var f = try Fixture.init();
    defer f.deinit();
    const before = apply.test_fresh_builds;
    _ = try f.applyOk(request, .{});
    try std.testing.expectEqual(before + 1, apply.test_fresh_builds);
    try std.testing.expect(chunk_memory.allocations > 0);
    try std.testing.expectEqualStrings(try general.listing(), try f.listing());
    _ = try expectFreshParity(&f);
}

/// S6-T66 ruling 20: a chunk arena's child that keeps what is alive, its
/// highest value, and how many fresh builds had begun at its last free.
const ChunkWatch = struct {
    live: usize = 0,
    peak: usize = 0,
    builds_at_last_free: usize = 0,

    fn allocator(w: *ChunkWatch) std.mem.Allocator {
        return .{ .ptr = w, .vtable = &.{ .alloc = alloc, .resize = std.mem.Allocator.noResize, .remap = std.mem.Allocator.noRemap, .free = free } };
    }

    fn alloc(ctx: *anyopaque, len: usize, alignment: std.mem.Alignment, ra: usize) ?[*]u8 {
        const w: *ChunkWatch = @ptrCast(@alignCast(ctx));
        const result = std.testing.allocator.rawAlloc(len, alignment, ra) orelse return null;
        w.live += len;
        w.peak = @max(w.peak, w.live);
        return result;
    }

    fn free(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, ra: usize) void {
        const w: *ChunkWatch = @ptrCast(@alignCast(ctx));
        std.testing.allocator.rawFree(memory, alignment, ra);
        w.live -= memory.len;
        w.builds_at_last_free = apply.test_fresh_builds;
    }
};

var chunk_watch: *const ChunkWatch = undefined;
var chunk_watch_at_loop_end: usize = 0;

fn readChunkWatch() void {
    chunk_watch_at_loop_end = chunk_watch.live;
}

/// A fresh build of `count` equal Markdown files with CR LF, watched.
fn watchedBuild(count: usize, watch: *ChunkWatch) !void {
    chunk_watch = watch;
    chunk_watch_at_loop_end = std.math.maxInt(usize);
    apply.test_chunk_arena_child = watch.allocator();
    defer apply.test_chunk_arena_child = null;
    apply.test_at_chunk_loop_end = readChunkWatch;
    defer apply.test_at_chunk_loop_end = null;
    var f = try Fixture.init();
    defer f.deinit();
    const a = f.arena();
    const text = "# One\r\n\r\n" ++ ("alpha canal lock boat harbour lantern\r\n" ** 200) ++ "## Two\r\n\r\ntide\r\n";
    var changes = std.ArrayList([]const u8).empty;
    for (0..count) |i| try changes.append(a, try add(a, "home", try std.fmt.allocPrint(a, "w{d:0>2}.md", .{i}), text, ""));
    const before = apply.test_fresh_builds;
    _ = try f.applyOk(try joinChanges(a, seam_roots, changes.items), .{});
    try std.testing.expectEqual(before + 1, apply.test_fresh_builds);
    // The arena's last memory came back before the lexical build began.
    try std.testing.expectEqual(@as(usize, 0), watch.live);
    try std.testing.expectEqual(before, watch.builds_at_last_free);
}

test "S6-T66 ruling 20: the chunk arena holds one file's at most, and nothing after the chunk loop" {
    var one = ChunkWatch{};
    try watchedBuild(1, &one);
    try std.testing.expect(one.peak > 0);
    const one_at_loop_end = chunk_watch_at_loop_end;
    var many = ChunkWatch{};
    try watchedBuild(40, &many);
    try std.testing.expect(many.peak <= one.peak);
    try std.testing.expect(chunk_watch_at_loop_end <= one_at_loop_end);
}
