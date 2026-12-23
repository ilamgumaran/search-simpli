//! S6-T59 (review of S6-T58, R1): `manifest.parseMeta` works in a scratch arena and releases it
//! before it returns (a whole parse tree until S6-T62; since then one list element at a time and
//! the small fields); every string of the result is a copy owned by the caller's allocator. Four tests, each with `update_release_test.zig`'s `Counting` allocator under the
//! scratch (`manifest.test_scratch_allocator`): it counts what is live, fills freed memory with
//! 0xAA, and fails the allocation numbered `fail_at`.
//!
//! 1. After a successful parse the scratch holds nothing.
//! 2. Every string of the result, on a `meta` with escapes in every field, is what was written (a
//!    string left in the freed tree reads the fill).
//! 3. For every allocation of the result, a refusal returns `OutOfMemory`; for every allocation of
//!    the scratch, `OutOfMemory` or, where the parse does not need the refused block, the exact
//!    result (S6-T62 ruling 7); the scratch holds nothing either way, nor after an `InvalidMeta`
//!    placed at the third entry of a list.
//! 4. Parses from several threads at once are all right (no state is shared).
//!
//! S6-T60 (ruling 1; S6-T59's review, R1): a fifth test, with the hook unset (the path a host runs),
//! guards what the release is for: the parse's scratch must not sit on the caller's allocator.
//!
//! S6-T62 (rulings 9 to 11; no tree of the lists is built): three more tests, on a meta of 20,000
//! waiting, 5,000 unchunked and 5,000 skipped entries with labels and reasons:
//! RV1, what the parse leaves alive and asks of the caller's allocator; RV2, that the scratch is
//! given back with the hook unset; RV3, that the scratch's backing is asked fewer than 1,000 times.
const std = @import("std");
const manifest = @import("manifest.zig");
const release = @import("update_release_test.zig");

const Counting = release.Counting;

/// A string that needs an escape in JSON: a quote, a backslash, a tab, a control byte, accented
/// and Tamil letters; `n` and `field` tell the strings apart.
fn tricky(a: std.mem.Allocator, field: []const u8, n: usize) ![]const u8 {
    return std.fmt.allocPrint(a, "{s}-{d} \"q\" \\b\\ \t\u{1}\u{1f} caf\u{e9} \u{b95}\u{bb2}\u{bc8} /{d}", .{ field, n, n * 7 });
}

const Fixture = struct {
    meta: []const u8,
    chunkers: []const manifest.ChunkerEntry,
    roots: []const manifest.RootEntry,
    pending: []const manifest.PendingEntry,
    unchunked: []const manifest.PendingEntry,
    skipped: []const manifest.PendingEntry,
};

fn labelsOf(a: std.mem.Allocator, field: []const u8, n: usize) ![]const []const u8 {
    const labels = try a.alloc([]const u8, n % 3 + 1);
    for (labels, 0..) |*label, k| label.* = try tricky(a, field, n * 10 + k);
    return labels;
}

fn entries(a: std.mem.Allocator, field: []const u8, count: usize, with_reason: bool) ![]const manifest.PendingEntry {
    const list = try a.alloc(manifest.PendingEntry, count);
    for (list, 0..) |*entry, n| entry.* = .{
        .root_id = try tricky(a, "root", n % 2),
        .path = try tricky(a, field, n),
        .size = if (n % 5 == 0) null else n * 1000,
        .required_labels = try labelsOf(a, "label", n),
        .reason = if (with_reason) try tricky(a, "reason", n) else null,
    };
    return list;
}

fn fixture(a: std.mem.Allocator, count: usize) !Fixture {
    const chunkers = try a.dupe(manifest.ChunkerEntry, &.{
        .{ .id = try tricky(a, "chunker", 0), .max_chars = 1600, .overlap_lines = 3 },
        .{ .id = try tricky(a, "chunker", 1), .max_chars = 800, .overlap_lines = 0 },
    });
    const roots = try a.dupe(manifest.RootEntry, &.{
        .{ .root_id = try tricky(a, "root", 0), .label = try tricky(a, "rootlabel", 0), .kind = try tricky(a, "kind", 0), .required_labels = try labelsOf(a, "required", 1), .retain_source = true, .origin = try tricky(a, "origin", 0) },
        .{ .root_id = try tricky(a, "root", 1), .label = try tricky(a, "rootlabel", 1), .kind = try tricky(a, "kind", 1), .required_labels = &.{}, .retain_source = false, .origin = try tricky(a, "origin", 1) },
    });
    const pending = try entries(a, "pending", count, false);
    const unchunked = try entries(a, "unchunked", count / 2 + 1, false);
    const skipped = try entries(a, "skipped", count / 3 + 1, true);
    const meta = try manifest.writeMetaPending(a, chunkers, roots, pending, unchunked, skipped, 2, true);
    return .{ .meta = meta, .chunkers = chunkers, .roots = roots, .pending = pending, .unchunked = unchunked, .skipped = skipped };
}

fn expectLabels(want: []const []const u8, got: []const []const u8) !void {
    try std.testing.expectEqual(want.len, got.len);
    for (want, got) |w, g| try std.testing.expectEqualStrings(w, g);
}

fn expectEntries(want: []const manifest.PendingEntry, got: []const manifest.PendingEntry) !void {
    try std.testing.expectEqual(want.len, got.len);
    for (want, got) |w, g| {
        try std.testing.expectEqualStrings(w.root_id, g.root_id);
        try std.testing.expectEqualStrings(w.path, g.path);
        try std.testing.expectEqual(w.size, g.size);
        try expectLabels(w.required_labels, g.required_labels);
        try std.testing.expectEqual(w.reason == null, g.reason == null);
        if (w.reason) |reason| try std.testing.expectEqualStrings(reason, g.reason.?);
    }
}

fn expectSame(f: Fixture, got: manifest.Meta) !void {
    try std.testing.expectEqual(f.chunkers.len, got.chunkers.len);
    for (f.chunkers, got.chunkers) |w, g| {
        try std.testing.expectEqualStrings(w.id, g.id);
        try std.testing.expectEqual(w.max_chars, g.max_chars);
        try std.testing.expectEqual(w.overlap_lines, g.overlap_lines);
    }
    try std.testing.expectEqual(f.roots.len, got.roots.len);
    for (f.roots, got.roots) |w, g| {
        try std.testing.expectEqualStrings(w.root_id, g.root_id);
        try std.testing.expectEqualStrings(w.label, g.label);
        try std.testing.expectEqualStrings(w.kind, g.kind);
        try expectLabels(w.required_labels, g.required_labels);
        try std.testing.expectEqual(w.retain_source, g.retain_source);
        try std.testing.expectEqualStrings(w.origin, g.origin);
    }
    try expectEntries(f.pending, got.pending);
    try expectEntries(f.unchunked, got.unchunked);
    try expectEntries(f.skipped, got.skipped);
    try std.testing.expectEqualStrings("text-sniff-v1", got.readable.?);
}

/// A meta of `count` waiting entries with the `at`th (from 0) of the pending list made invalid.
fn invalidAt(a: std.mem.Allocator, count: usize, at: usize) ![]const u8 {
    const f = try fixture(a, count);
    const broken = try a.dupe(manifest.PendingEntry, f.pending);
    broken[at].path = "";
    return manifest.writeMetaPending(a, f.chunkers, f.roots, broken, f.unchunked, f.skipped, 2, true);
}

test "S6-T59 R1 (i) and (ii): after a parse the scratch holds nothing, and every string of the result is what was written" {
    var truth = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer truth.deinit();
    const f = try fixture(truth.allocator(), 40);
    var scratch: Counting = .{ .backing = std.testing.allocator };
    manifest.test_scratch_allocator = scratch.allocator();
    defer manifest.test_scratch_allocator = null;
    var result = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer result.deinit();
    const got = try manifest.parseMeta(result.allocator(), f.meta);
    try std.testing.expect(scratch.calls > 0);
    try std.testing.expectEqual(@as(usize, 0), scratch.live_allocs);
    try std.testing.expectEqual(@as(usize, 0), scratch.live_bytes);
    try expectSame(f, got);
    // The same parse of the older shapes: no list, no readable, no escapes.
    const small = try manifest.parseMeta(result.allocator(), "{\"manifest_meta\":2,\"chunkers\":[],\"roots\":[{\"root_id\":\"a\",\"label\":\"A\",\"kind\":\"host\"}],\"source_section_version\":0}");
    try std.testing.expectEqualStrings("folder", small.roots[0].origin);
    try std.testing.expectEqual(@as(usize, 0), scratch.live_allocs);
}

test "S6-T59 R1 (iii): a refusal of any allocation, or an InvalidMeta at the third entry, leaves the scratch empty" {
    var truth = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer truth.deinit();
    const f = try fixture(truth.allocator(), 200);
    const bad = try invalidAt(truth.allocator(), 200, 2);
    defer manifest.test_scratch_allocator = null;

    // The number of allocations a whole parse asks of the scratch's backing, and of the result's
    // allocator (an arena's own are fewer than the result's strings: the result side is refused
    // one string at a time, through an allocator that sits over an arena).
    var probe: Counting = .{ .backing = std.testing.allocator };
    manifest.test_scratch_allocator = probe.allocator();
    var result_count: usize = 0;
    {
        var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena.deinit();
        var counting = std.testing.FailingAllocator.init(arena.allocator(), .{});
        _ = try manifest.parseMeta(counting.allocator(), f.meta);
        result_count = counting.alloc_index;
    }
    try std.testing.expect(probe.calls > 4);
    try std.testing.expect(result_count > 1000);

    // Each allocation of the scratch's backing refused in turn. S6-T62 (ruling 7): a refusal ends
    // in OutOfMemory, or, where the parse does not need the refused block (the consolidating
    // allocation of the element arena's reset), in the fixture's exact result; the scratch is empty
    // either way, and at least one refusal of the sweep ends in OutOfMemory.
    var refused_out_of_memory: usize = 0;
    for (0..probe.calls) |at| {
        var scratch: Counting = .{ .backing = std.testing.allocator, .fail_at = at };
        manifest.test_scratch_allocator = scratch.allocator();
        var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena.deinit();
        if (manifest.parseMeta(arena.allocator(), f.meta)) |got| {
            try expectSame(f, got);
        } else |err| {
            try std.testing.expectEqual(error.OutOfMemory, err);
            refused_out_of_memory += 1;
        }
        try std.testing.expectEqual(@as(usize, 0), scratch.live_allocs);
    }
    try std.testing.expect(refused_out_of_memory >= 1);

    // Each allocation of the result refused in turn (every 7th of the first 1,000, then the rest
    // at a stride: all of them is quadratic in the list).
    var at: usize = 0;
    while (at < result_count) : (at += if (at < 1000) 1 else 97) {
        var scratch: Counting = .{ .backing = std.testing.allocator };
        manifest.test_scratch_allocator = scratch.allocator();
        var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena.deinit();
        var failing = std.testing.FailingAllocator.init(arena.allocator(), .{ .fail_index = at });
        try std.testing.expectError(error.OutOfMemory, manifest.parseMeta(failing.allocator(), f.meta));
        try std.testing.expectEqual(@as(usize, 0), scratch.live_allocs);
    }

    // An invalid entry (the third of the waiting list), and two other refusals the parse makes late.
    const invalid = [_][]const u8{
        bad,
        "{\"manifest_meta\":2,\"chunkers\":[],\"roots\":[],\"pending\":[{\"root_id\":\"a\",\"path\":\"x\"},{\"root_id\":\"a\",\"path\":\"y\"},{\"root_id\":\"a\"}]}",
        "{\"manifest_meta\":3,\"chunkers\":[],\"roots\":[]}",
        "{\"manifest_meta\":2,\"chunkers\":[],\"roots\":[",
    };
    for (invalid) |text| {
        var scratch: Counting = .{ .backing = std.testing.allocator };
        manifest.test_scratch_allocator = scratch.allocator();
        var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena.deinit();
        try std.testing.expectError(error.InvalidMeta, manifest.parseMeta(arena.allocator(), text));
        try std.testing.expect(scratch.calls > 0);
        try std.testing.expectEqual(@as(usize, 0), scratch.live_allocs);
    }
}

const Shared = struct {
    fixture: Fixture,
    wrong: std.atomic.Value(usize) = .init(0),
    parses: std.atomic.Value(usize) = .init(0),
};

fn parseMany(shared: *Shared) void {
    for (0..40) |_| {
        var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
        defer arena.deinit();
        const got = manifest.parseMeta(arena.allocator(), shared.fixture.meta) catch {
            _ = shared.wrong.fetchAdd(1, .monotonic);
            continue;
        };
        _ = shared.parses.fetchAdd(1, .monotonic);
        expectSame(shared.fixture, got) catch {
            _ = shared.wrong.fetchAdd(1, .monotonic);
        };
    }
}

test "S6-T59 R1 (iv): parses from several threads at once are all right" {
    var truth = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer truth.deinit();
    var shared = Shared{ .fixture = try fixture(truth.allocator(), 60) };
    var threads: [8]std.Thread = undefined;
    for (&threads) |*thread| thread.* = try std.Thread.spawn(.{}, parseMany, .{&shared});
    for (threads) |thread| thread.join();
    try std.testing.expectEqual(@as(usize, 8 * 40), shared.parses.load(.monotonic));
    try std.testing.expectEqual(@as(usize, 0), shared.wrong.load(.monotonic));
}

test "S6-T60 R1: with the hook unset, a parse of 20,000 waiting entries leaves no more alive than twice its result" {
    // The path a host runs: no test scratch, so the tree is built over the page allocator and given
    // back. A build whose scratch took the caller's allocator would leave the tree (about 1.1 KB
    // an entry) in the caller's arena, which a child arena's `deinit` cannot give back.
    manifest.test_scratch_allocator = null;
    var truth = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer truth.deinit();
    const a = truth.allocator();
    const count: usize = 20_000;
    const pending = try a.alloc(manifest.PendingEntry, count);
    var string_bytes: usize = 0;
    for (pending, 0..) |*entry, n| {
        entry.* = .{
            .root_id = "hostroot",
            .path = try std.fmt.allocPrint(a, "folder-{d:0>4}/name-{d:0>6}.txt", .{ n % 1500, n }),
            .size = 1000 + n,
        };
        string_bytes += entry.root_id.len + entry.path.len;
    }
    const meta = try manifest.writeMetaPending(a, &.{}, &.{}, pending, &.{}, &.{}, 2, true);

    var counting: Counting = .{ .backing = std.testing.allocator };
    var result = std.heap.ArenaAllocator.init(counting.allocator());
    defer result.deinit();
    const got = try manifest.parseMeta(result.allocator(), meta);
    try std.testing.expectEqual(count, got.pending.len);
    try std.testing.expectEqualStrings(pending[count - 1].path, got.pending[count - 1].path);

    const own = count * @sizeOf(manifest.PendingEntry) + string_bytes;
    try std.testing.expect(counting.live_bytes > 0);
    try std.testing.expect(counting.live_bytes <= 2 * own + 64 * 1024);
}

const ThirtyThousand = struct {
    meta: []const u8,
    /// The bytes of the result's own lists and strings.
    own: usize,
};

/// 20,000 waiting, 5,000 unchunked and 5,000 skipped entries with labels, the skipped ones with
/// reasons.
fn thirtyThousand(a: std.mem.Allocator) !ThirtyThousand {
    const counts = [_]usize{ 20_000, 5_000, 5_000 };
    var lists: [3][]manifest.PendingEntry = undefined;
    var own: usize = 0;
    for (counts, 0..) |count, k| {
        lists[k] = try a.alloc(manifest.PendingEntry, count);
        for (lists[k], 0..) |*entry, n| {
            const labels = try a.alloc([]const u8, n % 2 + 1);
            for (labels, 0..) |*label, j| label.* = try std.fmt.allocPrint(a, "label-{d}-{d}", .{ j, n % 7 });
            entry.* = .{
                .root_id = "hostroot",
                .path = try std.fmt.allocPrint(a, "folder-{d:0>4}/name-{d}-{d:0>6}.txt", .{ n % 1500, k, n }),
                .size = 1000 + n,
                .required_labels = labels,
                .reason = if (k == 2) "unreadable" else null,
            };
            own += @sizeOf(manifest.PendingEntry) + entry.root_id.len + entry.path.len + labels.len * @sizeOf([]const u8);
            for (labels) |label| own += label.len;
            if (entry.reason) |reason| own += reason.len;
        }
    }
    return .{ .meta = try manifest.writeMetaPending(a, &.{}, &.{}, lists[0], lists[1], lists[2], 2, true), .own = own };
}

fn expectCounts(got: manifest.Meta) !void {
    try std.testing.expectEqual(@as(usize, 20_000), got.pending.len);
    try std.testing.expectEqual(@as(usize, 5_000), got.unchunked.len);
    try std.testing.expectEqual(@as(usize, 5_000), got.skipped.len);
}

test "S6-T62 RV1: with the hook unset, a parse of 30,000 entries holds and asks little more than its result" {
    manifest.test_scratch_allocator = null;
    var truth = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer truth.deinit();
    const big = try thirtyThousand(truth.allocator());

    // An arena over a counter: what stays alive in the caller's arena.
    var under: Counting = .{ .backing = std.testing.allocator };
    var arena = std.heap.ArenaAllocator.init(under.allocator());
    defer arena.deinit();
    try expectCounts(try manifest.parseMeta(arena.allocator(), big.meta));
    const held = under.live_bytes;

    // A counter over an arena: what the parse asks of the caller's allocator.
    var behind = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer behind.deinit();
    var over: Counting = .{ .backing = behind.allocator() };
    try expectCounts(try manifest.parseMeta(over.allocator(), big.meta));
    const asked = over.live_bytes;

    std.debug.print("S6-T62 RV1: result {d} bytes; arena holds {d} ({d:.3} times); the parse asks {d} ({d:.4} times)\n", .{ big.own, held, ratio(held, big.own), asked, ratio(asked, big.own) });
    try std.testing.expect(held > 0 and asked > 0);
    try std.testing.expect(held <= 2 * big.own + 64 * 1024);
    try std.testing.expect(asked <= big.own + 64 * 1024);
}

fn ratio(part: usize, whole: usize) f64 {
    return @as(f64, @floatFromInt(part)) / @as(f64, @floatFromInt(whole));
}

test "S6-T62 RV2: with the hook unset, the scratch gives every page back" {
    manifest.test_scratch_allocator = null;
    var truth = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer truth.deinit();
    const big = try thirtyThousand(truth.allocator());
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();

    const before = manifest.test_page_live.load(.monotonic);
    try expectCounts(try manifest.parseMeta(arena.allocator(), big.meta));
    try std.testing.expectEqual(before, manifest.test_page_live.load(.monotonic));

    // A cut, which the parse refuses midway through the lists.
    try std.testing.expectError(error.InvalidMeta, manifest.parseMeta(arena.allocator(), big.meta[0 .. big.meta.len / 2]));
    try std.testing.expectEqual(before, manifest.test_page_live.load(.monotonic));
}

test "S6-T62 RV3: the scratch's backing is asked fewer than 1,000 times for 30,000 entries" {
    var truth = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer truth.deinit();
    const big = try thirtyThousand(truth.allocator());
    var scratch: Counting = .{ .backing = std.testing.allocator };
    manifest.test_scratch_allocator = scratch.allocator();
    defer manifest.test_scratch_allocator = null;
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    try expectCounts(try manifest.parseMeta(arena.allocator(), big.meta));
    std.debug.print("S6-T62 RV3: the scratch's backing was asked {d} times\n", .{scratch.calls});
    try std.testing.expect(scratch.calls > 0 and scratch.calls < 1000);
    try std.testing.expectEqual(@as(usize, 0), scratch.live_allocs);
}
