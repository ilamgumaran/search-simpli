//! S8-T65, Part 1: a `content` question with the word channel, asked of two or
//! more ordinary indexes and a list of dead files, joined into one answer.
//! Test code: named `*_test.zig` so that the native libraries' source stamp
//! does not take it; `two_parts_test.zig` holds it against a fresh index of
//! the live files.
//!
//! What is the engine's own: analysis, the dictionary lookups, the count of a
//! word over what a request may see, the body scorer, the title scorer and its
//! carrier, the bounded ranking. What is new here: dead files as a root nobody
//! may see, the sums over the parts, the joined title table and the join of the
//! lists. `fold` and `fuzzy` are not joined.
//!
//! Below the join, the two sides of a comparison: the parts and the fresh index
//! built from invented files, the fresh one asked through the door a host asks
//! through.
const std = @import("std");
const analyzer_v2 = @import("core").analyzer_v2;
const apply = @import("core").apply;
const engine_module = @import("core").engine;
const hybrid = @import("core").hybrid;
const lexical_build = @import("core").lexical_build;
const postings = @import("core").postings;
const scope = @import("core").scope;
const scoring = @import("core").scoring;
const service_module = @import("operations").service;
const snapshot_open = @import("core").snapshot_open;
const title_field = @import("core").title_field;

const Evidence = engine_module.Evidence;
const io = std.testing.io;

/// A wrong way to join, for the test that shows the comparison sees it.
pub const Fault = enum {
    none,
    /// The list of dead files is not read.
    dead_file_left_alive,
    /// The first passage of each dead file is left alive.
    one_dead_passage_left_alive,
    /// Each part's scorer takes the average and count of its own head.
    stored_average_and_count,
    /// Each part's scorer takes the word frequencies counted in that part.
    frequency_of_one_part,
    /// Each part's frequencies are its dictionary's stored ones, then summed.
    stored_frequency,
    /// The title table says which roots it holds, so a mask with only the dead
    /// files' extra root hides nothing from the title counts.
    dead_titles_counted,
    /// Equal scores are ordered by the part's number first.
    part_number_breaks_tie,
    /// Equal scores are ordered by the root and then the rest of the path.
    root_apart_breaks_tie,
    /// The joined list is not cut at `candidate_k` again.
    joined_list_not_cut,
};

pub const Part = struct {
    opened: snapshot_open.Scoped,
    /// One per passage: it belongs to a dead file.
    dead: []bool,
    /// The part's own title table (which passage carries a file's part).
    title: title_field.Field,
};

pub const Set = struct {
    parts: []Part,
    /// Every part's passages, one after the other; `bases[i]` is where part
    /// `i` begins. Only the title scorer reads it.
    documents: []const hybrid.Document,
    bases: []const usize,
    file_bases: []const usize,
    /// The parts' title tables as one.
    title: title_field.Field,

    pub fn close(set: Set) void {
        for (set.parts) |part| snapshot_open.close(part.opened.engine, part.opened.folder);
    }
};

/// Open each directory and mark the passages of its dead files (by record
/// path). Everything comes from `arena`.
pub fn open(arena: std.mem.Allocator, dirs: []const std.Io.Dir, dead_paths: []const []const []const u8, fault: Fault) !Set {
    std.debug.assert(dirs.len == dead_paths.len);
    const parts = try arena.alloc(Part, dirs.len);
    const bases = try arena.alloc(usize, dirs.len);
    const file_bases = try arena.alloc(usize, dirs.len);
    var all = std.ArrayList(hybrid.Document).empty;
    var files: usize = 0;
    for (parts, dirs, dead_paths, 0..) |*part, dir, list, i| {
        const opened = try snapshot_open.openScoped(arena, io, dir);
        const documents = opened.engine.documents;
        try std.testing.expectEqualStrings(analyzer_v2.analyzer_id, opened.engine.analyzer_id);
        // The part's cut at `candidate_k` breaks a tie by the passage's
        // number: that is the join's order only if numbers follow paths.
        for (documents, 0..) |document, d| if (d != 0) {
            try std.testing.expect(std.mem.order(u8, documents[d - 1].path, document.path) != .gt);
        };
        const dead = try arena.alloc(bool, documents.len);
        var spared: ?[]const u8 = null;
        for (documents, dead) |document, *flag| {
            flag.* = false;
            if (fault == .dead_file_left_alive) continue;
            for (list) |path| if (std.mem.eql(u8, path, document.path)) {
                flag.* = true;
            };
            if (flag.* and fault == .one_dead_passage_left_alive and (spared == null or !std.mem.eql(u8, spared.?, document.path))) {
                spared = document.path;
                flag.* = false;
            }
        }
        const derived = try title_field.derive(arena, arena, documents, opened.folder.roots);
        part.* = .{ .opened = opened, .dead = dead, .title = derived.field };
        bases[i] = all.items.len;
        file_bases[i] = files;
        try all.appendSlice(arena, documents);
        files += derived.field.files.len;
    }
    var set = Set{ .parts = parts, .documents = all.items, .bases = bases, .file_bases = file_bases, .title = undefined };
    set.title = try joinTitles(arena, set);
    if (fault == .dead_titles_counted) set.title.max_document_root = highestRoot(set);
    return set;
}

/// The highest real root ordinal in the joined numbering (the dead files' own
/// ordinal comes after every part's roots).
fn highestRoot(set: Set) u16 {
    var roots: usize = 0;
    for (set.parts) |part| roots += part.opened.folder.roots.len;
    return @intCast(roots - 1);
}

/// The title tables of the parts as one: the files one part after the other,
/// the terms in byte order, each term's files in file order.
fn joinTitles(arena: std.mem.Allocator, set: Set) !title_field.Field {
    var files = std.ArrayList(title_field.File).empty;
    var file_of = std.ArrayList(u32).empty;
    var total: u64 = 0;
    var labeled = false;
    for (set.parts, set.bases, set.file_bases) |part, base, file_base| {
        for (part.title.files) |file| try files.append(arena, .{ .first_chunk = @intCast(file.first_chunk + base), .length = file.length });
        for (part.title.file_of) |file| try file_of.append(arena, @intCast(file + file_base));
        total += part.title.total_length;
        labeled = labeled or part.title.labeled;
    }
    const at = try arena.alloc(usize, set.parts.len);
    @memset(at, 0);
    var terms = std.ArrayList(title_field.Term).empty;
    var out = std.ArrayList(title_field.Posting).empty;
    var bytes = std.ArrayList(u8).empty;
    while (true) {
        var least: ?[]const u8 = null;
        for (set.parts, at) |part, i| {
            if (i == part.title.terms.len) continue;
            const term = part.title.termBytes(part.title.terms[i]);
            if (least == null or std.mem.order(u8, term, least.?) == .lt) least = term;
        }
        const term = least orelse break;
        const start = out.items.len;
        for (set.parts, at, set.file_bases) |part, *i, file_base| {
            if (i.* == part.title.terms.len) continue;
            const entry = part.title.terms[i.*];
            if (!std.mem.eql(u8, part.title.termBytes(entry), term)) continue;
            for (part.title.termPostings(entry)) |posting| try out.append(arena, .{ .file = @intCast(posting.file + file_base), .frequency = posting.frequency });
            i.* += 1;
        }
        try terms.append(arena, .{ .bytes_start = @intCast(bytes.items.len), .bytes_len = @intCast(term.len), .postings_start = @intCast(start), .postings_len = @intCast(out.items.len - start) });
        try bytes.appendSlice(arena, term);
    }
    return .{ .files = files.items, .file_of = file_of.items, .postings = out.items, .terms = terms.items, .term_bytes = bytes.items, .total_length = total, .labeled = labeled };
}

const Ranked = struct {
    part: usize,
    result: hybrid.Result,
};

const Order = struct {
    fault: Fault,

    /// Score, then the whole record path as one string of bytes, then the
    /// passage's place (its number within the one part that holds the path).
    fn before(order: Order, a: Ranked, b: Ranked) bool {
        if (a.result.lexical_score != b.result.lexical_score) return a.result.lexical_score > b.result.lexical_score;
        if (order.fault == .part_number_breaks_tie and a.part != b.part) return a.part < b.part;
        if (order.fault == .root_apart_breaks_tie) {
            const root_a = std.mem.sliceTo(a.result.path, '/');
            const root_b = std.mem.sliceTo(b.result.path, '/');
            const by_root = std.mem.order(u8, root_a, root_b);
            if (by_root != .eq) return by_root == .lt;
        }
        const by_path = std.mem.order(u8, a.result.path, b.result.path);
        if (by_path != .eq) return by_path == .lt;
        return a.result.document_index < b.result.document_index;
    }
};

/// One `content` question over the set, as `ScopedService.searchKnowledge`
/// answers it over one index with no query vector, `fold` and `fuzzy` off.
pub fn ask(arena: std.mem.Allocator, set: Set, query: []const u8, request: scope.Request, options: hybrid.SearchOptions, fault: Fault) ![]Evidence {
    std.debug.assert(!options.fold and !options.fuzzy and options.collapse == .none);
    const tokens = try analyzer_v2.tokenize(arena, query);

    // 1. Each part's mask: the request's roots, and the dead files under one
    // root more that nobody is allowed. The joined mask is the same, the
    // parts' roots numbered one after the other.
    const masks = try arena.alloc(hybrid.RootMask, set.parts.len);
    var joined_allowed = std.ArrayList(bool).empty;
    var joined_roots = std.ArrayList(u16).empty;
    var dead_roots: usize = 0;
    for (set.parts) |part| dead_roots += part.opened.folder.roots.len;
    var root_base: usize = 0;
    for (set.parts, masks) |part, *mask| {
        const folder = part.opened.folder;
        const named = try folder.allowedRoots(arena, request);
        const allowed = try std.mem.concat(arena, bool, &.{ named, &.{false} });
        const document_roots = try arena.dupe(u16, folder.document_roots);
        for (document_roots, part.dead) |*root, dead| {
            try joined_roots.append(arena, if (dead) @intCast(dead_roots) else if (root.* == scope.no_root) scope.no_root else @intCast(root.* + root_base));
            if (dead) root.* = @intCast(folder.roots.len);
        }
        mask.* = .{ .document_roots = document_roots, .allowed = allowed, .rooted = false };
        try joined_allowed.appendSlice(arena, named);
        root_base += folder.roots.len;
    }
    try joined_allowed.append(arena, false);

    // 2. The counts over what the request may see, summed as whole numbers.
    var count: u64 = 0;
    var total: u64 = 0;
    for (set.parts, masks) |part, mask| {
        const engine = part.opened.engine;
        for (engine.documents, engine.lexical_index.document_lengths, 0..) |document, length, d| {
            if (!mask.allows(d) or !hybrid.isAuthorized(document.required_labels, request.principal_labels)) continue;
            count += 1;
            total += length;
        }
    }
    const average: f32 = if (count == 0) 0 else @as(f32, @floatFromInt(total)) / @as(f32, @floatFromInt(count));
    const collection = scoring.CollectionStatistics{ .document_count = @intCast(count), .average_document_length = average };

    const terms = try arena.alloc([]postings.TermEntry, set.parts.len);
    const counted = try arena.alloc([]u32, set.parts.len);
    var summed: std.StringHashMapUnmanaged(u32) = .empty;
    for (set.parts, masks, terms, counted) |part, mask, *part_terms, *frequencies| {
        const engine = part.opened.engine;
        part_terms.* = try lexical_build.resolveTokensTraced(arena, engine.lexical_index, tokens, null, true);
        frequencies.* = try arena.alloc(u32, part_terms.len);
        const view = scope.View{ .collection = collection, .statistics = null, .mask = mask, .labels = request.principal_labels };
        for (part_terms.*, frequencies.*) |entry, *frequency| {
            frequency.* = if (fault == .stored_frequency)
                entry.document_frequency
            else
                try scope.documentFrequency(arena, view, engine.lexical_index, engine.documents, entry);
            const sum = try summed.getOrPutValue(arena, entry.term, 0);
            sum.value_ptr.* += frequency.*;
        }
    }

    // 4 (before the parts are ranked). The title scores, once, over every file.
    var scoped = options;
    scoped.principal_labels = request.principal_labels;
    scoped.visible_roots = .{ .document_roots = joined_roots.items, .allowed = joined_allowed.items, .rooted = false };
    const title_parts = try title_field.scoreQuery(arena, &set.title, set.documents, query, scoped);

    // 3 and 5. Each part's body scores and its bounded list.
    var joined = std.ArrayList(Ranked).empty;
    for (set.parts, masks, terms, counted, set.file_bases, 0..) |part, mask, part_terms, frequencies, file_base, p| {
        const engine = part.opened.engine;
        const used = try arena.alloc(u32, part_terms.len);
        for (part_terms, frequencies, used) |entry, own, *frequency| {
            frequency.* = switch (fault) {
                .frequency_of_one_part => own,
                else => summed.get(entry.term).?,
            };
        }
        const cursors = try arena.alloc(usize, part_terms.len);
        const rarities = try arena.alloc(f32, part_terms.len);
        const stored = fault == .stored_average_and_count;
        var scorer = postings.SparseScorer.init(engine.lexical_index, part_terms, cursors, rarities, options.bm25, if (stored) null else collection, used);
        var gathered: ?postings.Gathered = null;
        defer if (gathered) |*g| g.deinit();
        if (engine.lexical_index.dictionary != null) {
            gathered = try postings.Gathered.init(arena, engine.lexical_index, scorer.terms);
            scorer.lists = gathered.?.lists;
        }
        var part_options = options;
        part_options.principal_labels = request.principal_labels;
        part_options.visible_roots = mask;
        part_options.top_k = options.candidate_k;
        const output = try arena.alloc(hybrid.Result, @min(part_options.top_k, engine.documents.len));
        const results = if (title_parts) |all| titled: {
            const files = part.title.files.len;
            var touched = std.ArrayList(u32).empty;
            for (all.touched) |file| {
                if (file >= file_base and file - file_base < files) try touched.append(arena, @intCast(file - file_base));
            }
            const own = title_field.Parts{ .scores = all.scores[file_base..][0..files], .touched = touched.items };
            var titled = try title_field.Titled(postings.SparseScorer).init(arena, &scorer, &part.title, own, engine.documents, part_options);
            defer titled.deinit(arena);
            const ranked = try hybrid.searchSparseTraced(title_field.Titled(postings.SparseScorer), arena, &titled, &.{}, engine.documents, output, part_options, null);
            for (ranked) |*result| result.title_score = titled.titleOf(result.document_index);
            break :titled ranked;
        } else try hybrid.searchSparseTraced(postings.SparseScorer, arena, &scorer, &.{}, engine.documents, output, part_options, null);
        for (results) |result| try joined.append(arena, .{ .part = p, .result = result });
    }

    // The join: one order, one cut at `candidate_k`, ranks, one fusion.
    std.sort.pdq(Ranked, joined.items, Order{ .fault = fault }, Order.before);
    const depth = if (fault == .joined_list_not_cut) joined.items.len else @min(options.candidate_k, joined.items.len);
    var answers = std.ArrayList(Evidence).empty;
    for (joined.items[0..depth], 1..) |ranked, rank| {
        if (answers.items.len == options.top_k) break;
        const result = ranked.result;
        const fused = scoring.reciprocalRankContribution(rank, options.rrf_k);
        if (!(fused > 0)) break;
        const document = set.parts[ranked.part].opened.engine.documents[result.document_index];
        try answers.append(arena, .{
            .chunk_id = document.id,
            .path = document.path,
            .start_line = document.start_line,
            .end_line = document.end_line,
            .content = document.text,
            .fused_score = fused,
            .lexical_score = result.lexical_score,
            .semantic_score = 0,
            .lexical_rank = rank,
            .semantic_rank = null,
            .title_score = result.title_score,
        });
    }
    return answers.items;
}

// ------------------------------------------------------------- the two sides ---

pub const File = struct {
    root: []const u8,
    path: []const u8,
    text: []const u8,
    labels: []const []const u8 = &.{},
};

/// Two parts as they would lie on disk, the record paths dead in each, and the
/// files a fresh index of the live ones holds.
pub const Scenario = struct {
    parts: [2][]const File,
    dead: [2][]const []const u8 = .{ &.{}, &.{} },
    live: []const File,
    /// The roots that the base, the small part and the fresh index declare.
    roots: [3][]const apply.RootDecl = .{ &declared_roots, &declared_roots, &declared_roots },
};

/// The roots an index declares unless a scenario says otherwise: all three;
/// `vault` requires a label.
pub const declared_roots = [_]apply.RootDecl{
    .{ .root_id = "a", .label = "A", .kind = "host" },
    .{ .root_id = "a-b", .label = "A B", .kind = "host" },
    .{ .root_id = "vault", .label = "Vault", .kind = "host", .required_labels = &.{"family"} },
};

fn build(arena: std.mem.Allocator, dir: std.Io.Dir, roots: []const apply.RootDecl, files: []const File) !void {
    const changes = try arena.alloc(apply.Change, files.len);
    for (files, changes) |file, *change| change.* = .{ .op = .add, .root_id = file.root, .path = file.path, .content = .{ .bytes = file.text }, .required_labels = file.labels };
    // Short passages, so that a file has several.
    switch (try apply.applyBatch(arena, io, dir, .{ .roots = roots, .changes = changes }, .{ .max_chars = 90, .overlap_lines = 0 })) {
        .ok => |report| try std.testing.expectEqual(@as(usize, 0), report.rejected.len),
        .failed => |failure| {
            std.debug.print("unexpected refusal: {s}\n", .{failure.message});
            return error.TestUnexpectedResult;
        },
    }
}

pub const Opened = struct {
    arena_state: std.heap.ArenaAllocator,
    tmp: std.testing.TmpDir,
    dirs: [3]std.Io.Dir,
    set: Set,
    fresh: service_module.ScopedService,

    pub fn arena(opened: *Opened) std.mem.Allocator {
        return opened.arena_state.allocator();
    }

    /// In place: the open generations point at the arena in `opened`.
    pub fn init(opened: *Opened, scenario: Scenario, fault: Fault) !void {
        opened.arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
        opened.tmp = std.testing.tmpDir(.{ .iterate = true });
        const a = opened.arena();
        for ([_][]const u8{ "base", "small", "fresh" }, &opened.dirs, [_][]const File{ scenario.parts[0], scenario.parts[1], scenario.live }, scenario.roots) |name, *dir, files, roots| {
            try opened.tmp.dir.createDir(io, name, .default_dir);
            dir.* = try opened.tmp.dir.openDir(io, name, .{ .iterate = true });
            try build(a, dir.*, roots, files);
        }
        opened.set = try open(a, opened.dirs[0..2], &scenario.dead, fault);
        const scoped = try snapshot_open.openScoped(a, io, opened.dirs[2]);
        opened.fresh = .{ .service = .{ .engine = scoped.engine, .folder = scoped.folder } };
    }

    pub fn deinit(opened: *Opened) void {
        opened.set.close();
        snapshot_open.close(opened.fresh.service.engine, opened.fresh.service.folder.?);
        for (opened.dirs) |dir| dir.close(io);
        opened.tmp.cleanup();
        opened.arena_state.deinit();
    }
};

/// The fresh index, asked through the door a host asks through.
pub fn askFresh(arena: std.mem.Allocator, fresh: service_module.ScopedService, query: []const u8, request: scope.Request, asked: hybrid.SearchOptions) ![]Evidence {
    const results = try arena.alloc(hybrid.Result, asked.top_k);
    const evidence = try arena.alloc(Evidence, asked.top_k);
    return fresh.searchKnowledge(arena, query, &.{}, asked, request, results, evidence, null);
}
