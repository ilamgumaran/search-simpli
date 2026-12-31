//! S8-T65, Part 1: two ordinary indexes and a list of dead files answer a
//! `content` question as one fresh index of the live files does: the same
//! results in the same order, the same bits of every score, the same ranks and
//! citations. The join is `two_parts_join_test.zig`. Every file and word here
//! is invented.
const std = @import("std");
const apply = @import("core").apply;
const hybrid = @import("core").hybrid;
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

test "S8-T65: forty seeded random splits of an invented set of files answer as a fresh index" {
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
