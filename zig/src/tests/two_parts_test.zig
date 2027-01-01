//! S8-T65, Part 1: two ordinary indexes and a list of dead files answer a
//! `content` question, with `fold` and `fuzzy` off, which is not the default,
//! as one fresh index of the live files does: the same results in the same
//! order, the same bits of every score, the same ranks and citations. The join
//! is `two_parts_join_test.zig`. Every file and word here is invented.
const std = @import("std");
const analyzer_v2 = @import("core").analyzer_v2;
const apply = @import("core").apply;
const hybrid = @import("core").hybrid;
const postings = @import("core").postings;
const scope = @import("core").scope;
const engine_module = @import("core").engine;
const join = @import("two_parts_join_test.zig");

const Evidence = engine_module.Evidence;
const File = join.File;
const Scenario = join.Scenario;
const declared_roots = join.declared_roots;
const Opened = join.Opened;
const askFresh = join.askFresh;

const Asker = struct {
    labels: []const []const u8 = &.{},
    roots: ?[]const []const u8 = null,
};

const everything = Asker{ .labels = &.{ "family", "adults" } };

const askers = [_]Asker{
    .{},
    .{ .labels = &.{"family"} },
    .{ .labels = &.{"adults"} },
    everything,
    .{ .labels = &.{ "family", "adults" }, .roots = &.{"a-b"} },
    .{ .labels = &.{ "family", "adults" }, .roots = &.{ "a", "vault" } },
};

/// (`top_k`, `candidate_k`).
const depths = [_][2]usize{ .{ 1, 1 }, .{ 3, 2 }, .{ 3, 100 }, .{ 10, 5 }, .{ 50, 100 } };

fn options(mode: hybrid.RetrievalMode, depth: [2]usize) hybrid.SearchOptions {
    return .{ .retrieval_mode = mode, .top_k = depth[0], .candidate_k = depth[1], .fold = false, .fuzzy = false };
}

fn bits(value: ?f32) ?u32 {
    return if (value) |v| @bitCast(v) else null;
}

fn same(a: Evidence, b: Evidence) bool {
    return std.mem.eql(u8, a.chunk_id, b.chunk_id) and std.mem.eql(u8, a.path, b.path) and
        a.start_line == b.start_line and a.end_line == b.end_line and std.mem.eql(u8, a.content, b.content) and
        bits(a.fused_score) == bits(b.fused_score) and bits(a.lexical_score) == bits(b.lexical_score) and
        bits(a.semantic_score) == bits(b.semantic_score) and bits(a.title_score) == bits(b.title_score) and
        a.lexical_rank == b.lexical_rank and a.semantic_rank == b.semantic_rank and a.also_in == null and b.also_in == null;
}

/// What the comparisons of one scenario met, so that a test can show it
/// compared something.
const Seen = struct {
    questions: usize = 0,
    differing: usize = 0,
    results: usize = 0,
    titled: usize = 0,
    /// Neighbours in an answer with one score and files in two parts.
    ties_across_parts: usize = 0,

    fn add(seen: *Seen, other: Seen) void {
        seen.questions += other.questions;
        seen.differing += other.differing;
        seen.results += other.results;
        seen.titled += other.titled;
        seen.ties_across_parts += other.ties_across_parts;
    }
};

fn partOf(scenario: Scenario, path: []const u8) !usize {
    var found: ?usize = null;
    for (scenario.parts, scenario.dead, 0..) |files, dead, p| {
        for (files) |file| {
            if (!std.mem.startsWith(u8, path, file.root) or path.len != file.root.len + 1 + file.path.len or !std.mem.endsWith(u8, path, file.path)) continue;
            for (dead) |gone| {
                if (std.mem.eql(u8, gone, path)) break;
            } else {
                // One live version of each file.
                try std.testing.expectEqual(@as(?usize, null), found);
                found = p;
            }
        }
    }
    return found.?;
}

/// Every query for every asker at every depth, in both retrieval modes that
/// rank by words alone: the two parts against the fresh index.
fn compare(opened: *Opened, scenario: Scenario, queries: []const []const u8, fault: join.Fault) !Seen {
    var seen = Seen{};
    var scratch_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer scratch_state.deinit();
    for (queries) |query| {
        for (askers) |asker| {
            for (depths) |depth| {
                for ([_]hybrid.RetrievalMode{ .lexical, .hybrid }) |mode| {
                    _ = scratch_state.reset(.retain_capacity);
                    const scratch = scratch_state.allocator();
                    const asked = options(mode, depth);
                    const want = try askFresh(scratch, opened.fresh, query, .{ .roots = asker.roots, .principal_labels = asker.labels }, asked);
                    const got = try join.ask(scratch, opened.set, query, .{ .roots = asker.roots, .principal_labels = asker.labels }, asked, fault);
                    seen.questions += 1;
                    seen.results += want.len;
                    var equal = want.len == got.len;
                    if (equal) for (want, got) |a, b| {
                        if (!same(a, b)) equal = false;
                    };
                    if (!equal) {
                        seen.differing += 1;
                        if (fault == .none and seen.differing == 1) {
                            std.debug.print("\nquery \"{s}\", labels {d}, top {d} of {d}: fresh {d}, two parts {d}\n", .{ query, asker.labels.len, depth[0], depth[1], want.len, got.len });
                            for (want) |e| std.debug.print("  fresh {s}:{d} {d} title {?d}\n", .{ e.path, e.start_line, e.lexical_score, e.title_score });
                            for (got) |e| std.debug.print("  two   {s}:{d} {d} title {?d}\n", .{ e.path, e.start_line, e.lexical_score, e.title_score });
                        }
                        continue;
                    }
                    for (want) |e| seen.titled += @intFromBool(e.title_score != null);
                    if (fault == .none and want.len > 1) for (want[1..], want[0 .. want.len - 1]) |b, a| {
                        if (bits(a.lexical_score) == bits(b.lexical_score) and try partOf(scenario, a.path) != try partOf(scenario, b.path)) seen.ties_across_parts += 1;
                    };
                }
            }
        }
    }
    return seen;
}

/// Build the scenario, demand equal answers, and hand back what was met and
/// the two-part answer of `query` for an asker who sees everything.
fn expectAsFresh(opened: *Opened, scenario: Scenario, queries: []const []const u8) !Seen {
    const seen = try compare(opened, scenario, queries, .none);
    try std.testing.expectEqual(@as(usize, 0), seen.differing);
    try std.testing.expect(seen.results > 0);
    return seen;
}

fn answer(opened: *Opened, query: []const u8, asker: Asker) ![]Evidence {
    return join.ask(opened.arena(), opened.set, query, .{ .roots = asker.roots, .principal_labels = asker.labels }, options(.lexical, .{ 50, 100 }), .none);
}

fn expectPaths(found: []const Evidence, paths: []const []const u8) !void {
    try std.testing.expectEqual(paths.len, found.len);
    for (found, paths) |item, path| try std.testing.expectEqualStrings(path, item.path);
}

// ------------------------------------------------------------ named cases ---

const kept_tarn = File{ .root = "a", .path = "notes/tarn.md", .text = "# Tarn\n\nThe brindle heron keeps to the tarn.\n\nPlumbex reeds line the north bank of it.\n" };
const kept_quay = File{ .root = "a-b", .path = "log/quay.md", .text = "# Quay\n\nA brindle skiff is tied at the quay.\nThe skiff leaks.\n" };

test "S8-T65: a changed file answers with its new version only" {
    const old = File{ .root = "a", .path = "notes/lamp.md", .text = "# Lamp\n\nThe brass lamp needs a glorb wick.\n" };
    const new = File{ .root = "a", .path = "notes/lamp.md", .text = "# Lamp\n\nThe brass lamp needs a vemt wick.\n" };
    const scenario = Scenario{ .parts = .{ &.{ old, kept_tarn, kept_quay }, &.{new} }, .dead = .{ &.{"a/notes/lamp.md"}, &.{} }, .live = &.{ new, kept_tarn, kept_quay } };
    var opened: Opened = undefined;
    try opened.init(scenario, .none);
    defer opened.deinit();
    _ = try expectAsFresh(&opened, scenario, &.{ "lamp wick", "glorb", "vemt", "brass lamp brindle" });
    try expectPaths(try answer(&opened, "glorb", everything), &.{});
    try expectPaths(try answer(&opened, "vemt", everything), &.{"a/notes/lamp.md"});
}

test "S8-T65: a removed file is answered nowhere" {
    const gone = File{ .root = "a", .path = "notes/shed.md", .text = "# Shed\n\nThe quass barrel stands in the shed with the brindle cat.\n" };
    const scenario = Scenario{ .parts = .{ &.{ gone, kept_tarn, kept_quay }, &.{} }, .dead = .{ &.{"a/notes/shed.md"}, &.{} }, .live = &.{ kept_tarn, kept_quay } };
    var opened: Opened = undefined;
    try opened.init(scenario, .none);
    defer opened.deinit();
    _ = try expectAsFresh(&opened, scenario, &.{ "brindle", "shed", "quass barrel tarn", "brindle skiff" });
    try expectPaths(try answer(&opened, "shed quass", everything), &.{});
}

test "S8-T65: a replacement with no passages leaves the file with none" {
    const old = File{ .root = "a", .path = "notes/shed.md", .text = "# Shed\n\nThe quass barrel stands in the shed with the brindle cat.\n" };
    const empty = File{ .root = "a", .path = "notes/shed.md", .text = "" };
    const scenario = Scenario{ .parts = .{ &.{ old, kept_tarn, kept_quay }, &.{empty} }, .dead = .{ &.{"a/notes/shed.md"}, &.{} }, .live = &.{ empty, kept_tarn, kept_quay } };
    var opened: Opened = undefined;
    try opened.init(scenario, .none);
    defer opened.deinit();
    _ = try expectAsFresh(&opened, scenario, &.{ "brindle", "shed", "quass barrel tarn" });
    try expectPaths(try answer(&opened, "shed quass", everything), &.{});
}

test "S8-T65: a file that sorts first, held by the small part, comes out where a fresh index puts it" {
    const first = File{ .root = "a", .path = "0/first.md", .text = "The skiff leaks.\n" };
    const later = File{ .root = "a", .path = "z/later.md", .text = "The skiff leaks.\n" };
    const scenario = Scenario{ .parts = .{ &.{ later, kept_tarn }, &.{first} }, .live = &.{ first, later, kept_tarn } };
    var opened: Opened = undefined;
    try opened.init(scenario, .none);
    defer opened.deinit();
    const seen = try expectAsFresh(&opened, scenario, &.{ "skiff leaks", "tarn" });
    try std.testing.expect(seen.ties_across_parts > 0);
    try expectPaths(try answer(&opened, "skiff leaks", everything), &.{ "a/0/first.md", "a/z/later.md" });
}

test "S8-T65: roots a and a-b with equal scores come out in the order of the whole path's bytes" {
    // As bytes "a-b/" is before "a/"; as roots "a" is before "a-b".
    const in_a = File{ .root = "a", .path = "same.md", .text = "The vemt wick burns.\n" };
    const in_a_b = File{ .root = "a-b", .path = "same.md", .text = "The vemt wick burns.\n" };
    for ([_]Scenario{
        .{ .parts = .{ &.{in_a}, &.{in_a_b} }, .live = &.{ in_a, in_a_b } },
        .{ .parts = .{ &.{in_a_b}, &.{in_a} }, .live = &.{ in_a, in_a_b } },
    }) |scenario| {
        var opened: Opened = undefined;
        try opened.init(scenario, .none);
        defer opened.deinit();
        const seen = try expectAsFresh(&opened, scenario, &.{ "vemt wick", "same" });
        try std.testing.expect(seen.ties_across_parts > 0);
        try expectPaths(try answer(&opened, "vemt wick", everything), &.{ "a-b/same.md", "a/same.md" });
    }
}

test "S8-T65: equal scores across the two parts come out in path order whichever part holds which" {
    const bell = "The plim bell rings.\n";
    const files = [_]File{
        .{ .root = "a", .path = "b/one.md", .text = bell },
        .{ .root = "a", .path = "c/two.md", .text = bell },
        .{ .root = "a", .path = "d/three.md", .text = bell },
        .{ .root = "a", .path = "e/four.md", .text = bell },
    };
    const scenario = Scenario{ .parts = .{ &.{ files[1], files[3] }, &.{ files[0], files[2] } }, .live = &files };
    var opened: Opened = undefined;
    try opened.init(scenario, .none);
    defer opened.deinit();
    const seen = try expectAsFresh(&opened, scenario, &.{ "plim bell", "rings" });
    try std.testing.expect(seen.ties_across_parts > 0);
    try expectPaths(try answer(&opened, "plim bell", everything), &.{ "a/b/one.md", "a/c/two.md", "a/d/three.md", "a/e/four.md" });
}

test "S8-T65: a word that lives in dead files only is unknown, in text and in a title" {
    const gone = File{ .root = "a", .path = "gravel/pit.md", .text = "# Gravel\n\nGravel by the cartload beside the brindle tarn.\n" };
    const scenario = Scenario{ .parts = .{ &.{ gone, kept_tarn, kept_quay }, &.{} }, .dead = .{ &.{"a/gravel/pit.md"}, &.{} }, .live = &.{ kept_tarn, kept_quay } };
    var opened: Opened = undefined;
    try opened.init(scenario, .none);
    defer opened.deinit();
    _ = try expectAsFresh(&opened, scenario, &.{ "gravel", "gravel brindle", "pit tarn", "brindle skiff quay" });
    try expectPaths(try answer(&opened, "gravel pit cartload", everything), &.{});
}

const open_file = File{ .root = "a", .path = "notes/open.md", .text = "# Open\n\nThe zorv key hangs by the door.\n" };
const grown = File{ .root = "a", .path = "notes/grown.md", .text = "# Grown\n\nThe zorv ledger is for the grown ones.\n", .labels = &.{"adults"} };
const family = File{ .root = "vault", .path = "plan/trip.md", .text = "# Trip\n\nThe zorv ferry goes on Friday.\n" };
const family_old = File{ .root = "vault", .path = "plan/trip.md", .text = "# Trip\n\nThe zorv ferry goes on Sunday, with a gravel lorry.\n" };
const labelled_scenario = Scenario{ .parts = .{ &.{ grown, family_old, kept_tarn }, &.{ family, open_file } }, .dead = .{ &.{"vault/plan/trip.md"}, &.{} }, .live = &.{ grown, family, open_file, kept_tarn } };

test "S8-T65: an asker who holds one label and not another sees what that label shows" {
    var opened: Opened = undefined;
    try opened.init(labelled_scenario, .none);
    defer opened.deinit();
    _ = try expectAsFresh(&opened, labelled_scenario, &.{ "zorv", "zorv ledger ferry", "trip plan", "gravel" });
    const found = try answer(&opened, "zorv", .{ .labels = &.{"family"} });
    try std.testing.expectEqual(@as(usize, 2), found.len);
    for (found) |item| try std.testing.expect(!std.mem.eql(u8, item.path, "a/notes/grown.md"));
    try std.testing.expectEqual(@as(usize, 1), (try answer(&opened, "zorv", .{})).len);
}

test "S8-T65: an asker who sees everything gets no dead file and no dead count" {
    var opened: Opened = undefined;
    try opened.init(labelled_scenario, .none);
    defer opened.deinit();
    _ = try expectAsFresh(&opened, labelled_scenario, &.{ "zorv", "sunday gravel lorry", "trip", "the" });
    try std.testing.expectEqual(@as(usize, 3), (try answer(&opened, "zorv", everything)).len);
    try expectPaths(try answer(&opened, "sunday gravel", everything), &.{});
}

// ----------------------------------------------------------- random splits ---

const words = [_][]const u8{ "brindle", "plim", "quass", "vemt", "glorb", "tarn", "zorv", "plumbex", "skiff", "wick" };
/// Words that only a dead version of a file holds.
const dead_words = [_][]const u8{ "gravel", "cartload" };
const folders = [_][]const u8{ "", "tarn/", "zorv/", "notes/", "0/", "brindle/plim/" };
const labelled = [_][]const []const u8{ &.{}, &.{}, &.{}, &.{"adults"} };

fn pick(random: std.Random, comptime T: type, items: []const T) T {
    return items[random.uintLessThan(usize, items.len)];
}

/// Lines of a few words from a small store, so that equal passages, equal
/// scores and words in both parts are common.
fn text(arena: std.mem.Allocator, random: std.Random, dead_version: bool) ![]const u8 {
    var out = std.ArrayList(u8).empty;
    const lines = random.intRangeAtMost(usize, 1, 6);
    for (0..lines) |_| {
        const count = random.intRangeAtMost(usize, 1, 5);
        for (0..count) |i| {
            if (i != 0) try out.append(arena, ' ');
            try out.appendSlice(arena, if (dead_version and random.uintLessThan(u8, 5) == 0) pick(random, []const u8, &dead_words) else pick(random, []const u8, &words));
        }
        try out.appendSlice(arena, if (random.boolean()) "\n\n" else "\n");
    }
    return out.items;
}

fn randomScenario(arena: std.mem.Allocator, random: std.Random) !Scenario {
    var parts = [2]std.ArrayList(File){ .empty, .empty };
    var dead = [2]std.ArrayList([]const u8){ .empty, .empty };
    var live = std.ArrayList(File).empty;
    const count = random.intRangeAtMost(usize, 4, 24);
    // Some seeds repeat one text often: equal scores.
    const common = try text(arena, random, false);
    for (0..count) |n| {
        const root = pick(random, apply.RootDecl, &declared_roots).root_id;
        const path = try std.fmt.allocPrint(arena, "{s}{s}{d}.md", .{ pick(random, []const u8, &folders), pick(random, []const u8, &words), n });
        const record = try scope.recordPath(arena, root, path);
        const labels = pick(random, []const []const u8, &labelled);
        const now = File{ .root = root, .path = path, .labels = labels, .text = if (random.uintLessThan(u8, 3) == 0) common else try text(arena, random, false) };
        const old = File{ .root = root, .path = path, .labels = pick(random, []const []const u8, &labelled), .text = try text(arena, random, true) };
        switch (random.uintLessThan(u8, 8)) {
            // Untouched, in the base.
            0, 1 => {
                try parts[0].append(arena, now);
                try live.append(arena, now);
            },
            // Added: in the small part alone.
            2, 3 => {
                try parts[1].append(arena, now);
                try live.append(arena, now);
            },
            // Changed: the old version dead in the base.
            4 => {
                try parts[0].append(arena, old);
                try dead[0].append(arena, record);
                try parts[1].append(arena, now);
                try live.append(arena, now);
            },
            // Removed.
            5 => {
                try parts[0].append(arena, old);
                try dead[0].append(arena, record);
            },
            // Replaced by nothing.
            6 => {
                const nothing = File{ .root = root, .path = path, .labels = labels, .text = "" };
                try parts[0].append(arena, old);
                try dead[0].append(arena, record);
                try parts[1].append(arena, nothing);
                try live.append(arena, nothing);
            },
            // The other way round, for a third part's sake: dead in the
            // second index, live in the first.
            else => {
                try parts[1].append(arena, old);
                try dead[1].append(arena, record);
                try parts[0].append(arena, now);
                try live.append(arena, now);
            },
        }
    }
    return .{ .parts = .{ parts[0].items, parts[1].items }, .dead = .{ dead[0].items, dead[1].items }, .live = live.items };
}

/// One to four words: of the live store, of the dead one, of file names and
/// folders, one no file has, and a repeat.
fn randomQueries(arena: std.mem.Allocator, random: std.Random, count: usize) ![]const []const u8 {
    const extra = [_][]const u8{ "gravel", "cartload", "notes", "nowhere", "0", "md" };
    const queries = try arena.alloc([]const u8, count);
    for (queries) |*query| {
        var out = std.ArrayList(u8).empty;
        for (0..random.intRangeAtMost(usize, 1, 4)) |i| {
            if (i != 0) try out.append(arena, ' ');
            try out.appendSlice(arena, if (random.uintLessThan(u8, 5) == 0) pick(random, []const u8, &extra) else pick(random, []const u8, &words));
        }
        query.* = out.items;
    }
    return queries;
}

const seeds = 40;
const queries_a_seed = 8;

test "S8-T65: forty seeded random splits of an invented set of files answer as a fresh index, fold and fuzzy off" {
    var total = Seen{};
    for (0..seeds) |seed| {
        var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena_state.deinit();
        var prng = std.Random.DefaultPrng.init(0x865 + seed);
        const random = prng.random();
        const scenario = try randomScenario(arena_state.allocator(), random);
        const queries = try randomQueries(arena_state.allocator(), random, queries_a_seed);
        var opened: Opened = undefined;
        try opened.init(scenario, .none);
        defer opened.deinit();
        const seen = try compare(&opened, scenario, queries, .none);
        if (seen.differing != 0) std.debug.print("seed {d}: {d} of {d} questions differ\n", .{ seed, seen.differing, seen.questions });
        total.add(seen);
    }
    try std.testing.expectEqual(@as(usize, seeds * queries_a_seed * askers.len * depths.len * 2), total.questions);
    try std.testing.expectEqual(@as(usize, 0), total.differing);
    // The comparisons were of something.
    try std.testing.expect(total.results > 40_000);
    try std.testing.expect(total.titled > 4_000);
    try std.testing.expect(total.ties_across_parts > 400);
    std.debug.print("S8-T65: {d} seeds, {d} questions, {d} results equal ({d} with a title score), {d} equal-score neighbours across the parts\n", .{ seeds, total.questions, total.results, total.titled, total.ties_across_parts });
}

test "S8-T65: two passages of one file with equal scores come out in the order of their places" {
    // Two lines of the same words, each long enough to be a passage of its own.
    const line = "The plim bell rings over the brindle water at the first of the morning light.\n\n";
    const twice = File{ .root = "a", .path = "two.md", .text = line ++ line };
    const scenario = Scenario{ .parts = .{ &.{kept_tarn}, &.{twice} }, .live = &.{ twice, kept_tarn } };
    var opened: Opened = undefined;
    try opened.init(scenario, .none);
    defer opened.deinit();
    _ = try expectAsFresh(&opened, scenario, &.{ "plim bell rings", "morning water" });
    const found = try answer(&opened, "plim bell rings", everything);
    try expectPaths(found, &.{ "a/two.md", "a/two.md" });
    try std.testing.expectEqual(bits(found[0].lexical_score), bits(found[1].lexical_score));
    try std.testing.expect(found[0].start_line < found[1].start_line);
}

test "S8-T65: a file whose label changes and whose text does not is dead in one part and live in the other under one passage id" {
    const closed = File{ .root = "a", .path = "notes/door.md", .text = "The zorv key hangs by the door.\n", .labels = &.{"adults"} };
    const opened_up = File{ .root = "a", .path = "notes/door.md", .text = "The zorv key hangs by the door.\n" };
    for ([_][2]File{ .{ closed, opened_up }, .{ opened_up, closed } }) |versions| {
        const scenario = Scenario{ .parts = .{ &.{ versions[0], kept_tarn }, &.{versions[1]} }, .dead = .{ &.{"a/notes/door.md"}, &.{} }, .live = &.{ versions[1], kept_tarn } };
        var opened: Opened = undefined;
        try opened.init(scenario, .none);
        defer opened.deinit();
        // The shape: one id, dead in the base and live in the small part.
        const small = opened.set.parts[1].opened.engine.documents;
        var shared: usize = 0;
        for (opened.set.parts[0].opened.engine.documents, opened.set.parts[0].dead) |document, dead| {
            if (dead and std.mem.eql(u8, document.id, small[0].id)) shared += 1;
        }
        try std.testing.expectEqual(@as(usize, 1), shared);
        _ = try expectAsFresh(&opened, scenario, &.{ "zorv key door", "brindle" });
        try expectPaths(try answer(&opened, "zorv", everything), &.{"a/notes/door.md"});
    }
}

test "S8-T65: a dead path is dead under its own root only" {
    const in_a = File{ .root = "a", .path = "same.md", .text = "The vemt wick burns.\n" };
    const in_a_b = File{ .root = "a-b", .path = "same.md", .text = "The vemt wick burns low.\n" };
    for ([_]Scenario{
        .{ .parts = .{ &.{ in_a, in_a_b }, &.{} }, .dead = .{ &.{"a/same.md"}, &.{} }, .live = &.{in_a_b} },
        .{ .parts = .{ &.{ in_a, in_a_b }, &.{} }, .dead = .{ &.{"a-b/same.md"}, &.{} }, .live = &.{in_a} },
    }) |scenario| {
        var opened: Opened = undefined;
        try opened.init(scenario, .none);
        defer opened.deinit();
        _ = try expectAsFresh(&opened, scenario, &.{ "vemt wick", "same" });
        try std.testing.expectEqual(@as(usize, 1), (try answer(&opened, "vemt", everything)).len);
    }
}

test "S8-T65: parts that declare different roots answer as a fresh index that declares them all" {
    // The base is older than two of the roots; the small part lists them in
    // another order, so a root's number differs from part to part.
    const a = declared_roots[0];
    const a_b = declared_roots[1];
    const vault = declared_roots[2];
    const old_note = File{ .root = "a", .path = "notes/shed.md", .text = "The quass barrel stands in the shed.\n" };
    const trip = File{ .root = "vault", .path = "plan/trip.md", .text = "The quass ferry goes on Friday.\n" };
    const quay = File{ .root = "a-b", .path = "log/quay.md", .text = "A quass skiff is tied at the quay.\n" };
    const note = File{ .root = "a", .path = "notes/oar.md", .text = "A quass oar leans on the wall.\n" };
    const scenario = Scenario{
        .parts = .{ &.{ old_note, kept_tarn }, &.{ trip, quay, note } },
        .live = &.{ old_note, kept_tarn, trip, quay, note },
        .roots = .{ &.{a}, &.{ vault, a_b, a }, &.{ a, a_b, vault } },
    };
    var opened: Opened = undefined;
    try opened.init(scenario, .none);
    defer opened.deinit();
    _ = try expectAsFresh(&opened, scenario, &.{ "quass", "quass ferry skiff", "trip quay shed" });
    try std.testing.expectEqual(@as(usize, 4), (try answer(&opened, "quass", everything)).len);
    try std.testing.expectEqual(@as(usize, 3), (try answer(&opened, "quass", .{})).len);
}

test "S8-T65: the lengths are summed over the parts before the one division, not the averages combined" {
    // One passage of 3 words and eleven of 47 in all: each part's average times
    // its count, added and divided, is not 50 / 12 as an f32.
    const lone = File{ .root = "a", .path = "lone.md", .text = "vemt tarn plim\n" };
    var many: [11]File = undefined;
    const four = [_][]const u8{ "vemt glorb zorv skiff\n", "tarn tarn wick quass\n", "plim brindle vemt wick\n", "glorb glorb glorb zorv\n", "skiff wick tarn plim\n" };
    for (&many, 0..) |*file, i| file.* = .{
        .root = "a",
        .path = try std.fmt.allocPrint(std.testing.allocator, "n{d:0>2}.md", .{i}),
        .text = if (i == 10) "vemt wick tarn plim glorb zorv quass\n" else four[i % four.len],
    };
    defer for (many) |file| std.testing.allocator.free(file.path);
    var live: [12]File = undefined;
    live[0] = lone;
    live[1..].* = many;
    const scenario = Scenario{ .parts = .{ &.{lone}, &many }, .live = &live };
    var opened: Opened = undefined;
    try opened.init(scenario, .none);
    defer opened.deinit();
    var averages: f32 = 0;
    for (opened.set.parts, [_]usize{ 1, 11 }, [_]u64{ 3, 47 }) |part, passages, in_all| {
        const lengths = part.opened.engine.lexical_index.document_lengths;
        try std.testing.expectEqual(passages, lengths.len);
        var sum: u64 = 0;
        for (lengths) |length| sum += length;
        try std.testing.expectEqual(in_all, sum);
        const average = @as(f32, @floatFromInt(sum)) / @as(f32, @floatFromInt(lengths.len));
        averages += average * @as(f32, @floatFromInt(lengths.len));
    }
    try std.testing.expect(@as(u32, @bitCast(averages / 12)) != @as(u32, @bitCast(@as(f32, 50) / 12)));
    _ = try expectAsFresh(&opened, scenario, &.{ "vemt", "tarn", "wick", "glorb zorv", "plim skiff quass", "brindle", "vemt tarn plim" });
}

test "S8-T65: a part whose every file is dead adds nothing" {
    const old = File{ .root = "a", .path = "notes/shed.md", .text = "The quass barrel stands in the gravel shed.\n" };
    const older = File{ .root = "a-b", .path = "log/pit.md", .text = "Gravel by the cartload.\n" };
    const gone = &[_][]const u8{ "a/notes/shed.md", "a-b/log/pit.md" };
    for ([_]Scenario{
        .{ .parts = .{ &.{ old, older }, &.{ kept_tarn, kept_quay } }, .dead = .{ gone, &.{} }, .live = &.{ kept_tarn, kept_quay } },
        .{ .parts = .{ &.{ kept_tarn, kept_quay }, &.{ old, older } }, .dead = .{ &.{}, gone }, .live = &.{ kept_tarn, kept_quay } },
    }) |scenario| {
        var opened: Opened = undefined;
        try opened.init(scenario, .none);
        defer opened.deinit();
        _ = try expectAsFresh(&opened, scenario, &.{ "brindle", "gravel shed brindle", "quass skiff", "pit log quay" });
        try expectPaths(try answer(&opened, "gravel cartload", everything), &.{});
    }
}

// ------------------------------------------------------------ every word ---

/// A word's live entries, each written out as one line.
const Words = std.StringArrayHashMapUnmanaged(std.ArrayList([]const u8));

/// Add the live entries of every word of one index: the file, the passage, its
/// length, the word's count in it and every place with its span in the text.
fn addEntries(arena: std.mem.Allocator, into: *Words, engine: engine_module.Engine, dead: ?[]const bool) !void {
    const index = engine.lexical_index;
    const tables = try postings.buildPositionTables(arena, index);
    var cursor = try index.cursorFrom(0, try index.allocTermBuffer(arena));
    while (try cursor.next()) |entry| {
        var list = try index.listOf(entry, arena);
        defer list.release();
        var at = tables.term_starts[entry.ordinal];
        for (list.items) |posting| {
            const places = try arena.alloc(u32, posting.term_frequency);
            var place: u32 = 0;
            for (places) |*out| {
                place += postings.readVarint(index.positions.?.positions, &at).?;
                out.* = place;
            }
            const d = posting.document_index;
            if (dead) |flags| if (flags[d]) continue;
            const document = engine.documents[d];
            const length = index.document_lengths[d];
            const spans = postings.readTokenSpans(index, tables, d, try arena.alloc(postings.TokenSpan, length));
            var line = std.ArrayList(u8).empty;
            try line.print(arena, "{s} {s} {d}-{d} length {d} count {d} at", .{ document.path, document.id, document.start_line, document.end_line, length, posting.term_frequency });
            for (places) |p| try line.print(arena, " {d}:{d}+{d}", .{ p, spans[p].start, spans[p].length });
            const found = try into.getOrPut(arena, entry.term);
            if (!found.found_existing) {
                found.key_ptr.* = try arena.dupe(u8, entry.term);
                found.value_ptr.* = .empty;
            }
            try found.value_ptr.append(arena, line.items);
        }
    }
}

fn lineBefore(_: void, a: []const u8, b: []const u8) bool {
    return std.mem.order(u8, a, b) == .lt;
}

test "S8-T65: every word's live entries in the two parts are the fresh index's, over the forty seeds" {
    var words_compared: usize = 0;
    var entries: usize = 0;
    var unasked: usize = 0;
    for (0..seeds) |seed| {
        var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena_state.deinit();
        const arena = arena_state.allocator();
        var prng = std.Random.DefaultPrng.init(0x865 + seed);
        const random = prng.random();
        const scenario = try randomScenario(arena, random);
        const queries = try randomQueries(arena, random, queries_a_seed);
        var asked: std.StringHashMapUnmanaged(void) = .empty;
        for (queries) |query| {
            for (try analyzer_v2.tokenize(arena, query)) |token| try asked.put(arena, token, {});
        }
        var opened: Opened = undefined;
        try opened.init(scenario, .none);
        defer opened.deinit();
        var fresh: Words = .empty;
        try addEntries(arena, &fresh, opened.fresh.service.engine, null);
        var parts: Words = .empty;
        for (opened.set.parts) |part| try addEntries(arena, &parts, part.opened.engine, part.dead);
        try std.testing.expectEqual(fresh.count(), parts.count());
        for (fresh.keys(), fresh.values()) |word, want| {
            const got = parts.get(word) orelse {
                std.debug.print("seed {d}: no live entry of \"{s}\" in the parts\n", .{ seed, word });
                return error.TestUnexpectedResult;
            };
            std.sort.pdq([]const u8, want.items, {}, lineBefore);
            std.sort.pdq([]const u8, got.items, {}, lineBefore);
            std.testing.expectEqual(want.items.len, got.items.len) catch |err| {
                std.debug.print("seed {d}: word \"{s}\"\n", .{ seed, word });
                return err;
            };
            for (want.items, got.items) |a, b| try std.testing.expectEqualStrings(a, b);
            words_compared += 1;
            entries += want.items.len;
            if (!asked.contains(word)) unasked += want.items.len;
        }
    }
    std.debug.print("S8-T65: {d} words compared over {d} seeds, {d} live entries equal, {d} of them of a word no question of its seed asks\n", .{ words_compared, seeds, entries, unasked });
    // The comparisons were of something, words no question asks among them.
    try std.testing.expect(words_compared > 300);
    try std.testing.expect(entries > 2_000);
    try std.testing.expect(unasked > 300);
}

test "S8-T65: each planted fault of the join makes some answer differ from the fresh index's" {
    var differing = std.EnumArray(join.Fault, usize).initFill(0);
    const faults = std.enums.values(join.Fault);
    // A tie that the root's order and the path's order settle differently.
    const in_a = File{ .root = "a", .path = "same.md", .text = "The vemt wick burns.\n" };
    const in_a_b = File{ .root = "a-b", .path = "same.md", .text = "The vemt wick burns.\n" };
    const twins = Scenario{ .parts = .{ &.{in_a}, &.{in_a_b} }, .live = &.{ in_a, in_a_b } };
    for (faults) |fault| {
        if (fault == .none) continue;
        var opened: Opened = undefined;
        try opened.init(twins, fault);
        defer opened.deinit();
        differing.getPtr(fault).* += (try compare(&opened, twins, &.{"vemt wick"}, fault)).differing;
    }
    // A dead file in an index where no file requires a label: with a label
    // anywhere, the title scorer counts file by file whatever the table says.
    const gone = File{ .root = "a", .path = "notes/shed.md", .text = "# Shed\n\nA brindle cat.\n" };
    const unlabelled = Scenario{ .parts = .{ &.{ gone, kept_tarn, kept_quay }, &.{} }, .dead = .{ &.{"a/notes/shed.md"}, &.{} }, .live = &.{ kept_tarn, kept_quay } };
    for (faults) |fault| {
        if (fault == .none) continue;
        var opened: Opened = undefined;
        try opened.init(unlabelled, fault);
        defer opened.deinit();
        differing.getPtr(fault).* += (try compare(&opened, unlabelled, &.{ "brindle tarn", "quay shed" }, fault)).differing;
    }
    for (0..8) |seed| {
        var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena_state.deinit();
        var prng = std.Random.DefaultPrng.init(0x865 + seed);
        const random = prng.random();
        const scenario = try randomScenario(arena_state.allocator(), random);
        const queries = try randomQueries(arena_state.allocator(), random, queries_a_seed);
        for (faults) |fault| {
            if (fault == .none) continue;
            var opened: Opened = undefined;
            try opened.init(scenario, fault);
            defer opened.deinit();
            differing.getPtr(fault).* += (try compare(&opened, scenario, queries, fault)).differing;
        }
    }
    for (faults) |fault| {
        if (fault == .none) continue;
        std.testing.expect(differing.get(fault) > 0) catch |err| {
            std.debug.print("not seen: {s}\n", .{@tagName(fault)});
            return err;
        };
    }
}
