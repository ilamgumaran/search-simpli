//! S6-T56 (CAP-28, FR-51 to FR-57): an update that changes nothing writes nothing.
//!
//! Each case builds an index, names an update, and says on which side of the definition the update
//! falls (`docs/tasks/S6-T56.md`, rulings 4 and 12). It is run twice over the same bytes: once as a
//! product runs it, and once with the test of `apply.keepsGeneration` switched off
//! (`apply.test_force_write`, a test build only), on a copy of the index folder.
//!
//! - `kept`: the call reports `kept` and the generation it found; the folder's listing (name, size,
//!   inode, modification and change time of every entry) is the same after it as before; and the
//!   forced write is the kept generation apart from the generation's number, the names that carry it
//!   and the checksums that follow from those two (ruling 12): every section file byte for byte, the
//!   state section but for its generation and its header checksum, the manifest field by field, the
//!   pointer file but for the number.
//! - `written`: the call publishes generation N+1, and every file of the folder is the file the
//!   forced write makes (the switch changes nothing for an update that writes).
//! - `refused`: the call fails and the listing is the same after it as before.
const std = @import("std");
const apply = @import("apply.zig");
const chunker = @import("chunker.zig");
const incremental_state = @import("incremental_state.zig");
const indexer = @import("indexer.zig");
const manifest = @import("manifest.zig");
const release = @import("update_release_test.zig");

const io = std.testing.io;

// ------------------------------------------------------------------ the folder ---

const t0: i96 = 1_700_000_000;

fn at(seconds: i96) std.Io.Timestamp {
    return .{ .nanoseconds = seconds * std.time.ns_per_s };
}

const Fixture = struct {
    arena_state: std.heap.ArenaAllocator,
    tmp: std.testing.TmpDir,
    /// The index folder, and a copy of it for the forced write.
    out: std.Io.Dir,
    clone: std.Io.Dir,
    /// The folder a walk reads.
    work: std.Io.Dir,
    base: []const u8,

    fn init() !*Fixture {
        const self = try std.testing.allocator.create(Fixture);
        errdefer std.testing.allocator.destroy(self);
        self.arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
        errdefer self.arena_state.deinit();
        self.tmp = std.testing.tmpDir(.{ .iterate = true });
        errdefer self.tmp.cleanup();
        try self.tmp.dir.createDir(io, "out", .default_dir);
        try self.tmp.dir.createDir(io, "clone", .default_dir);
        try self.tmp.dir.createDir(io, "work", .default_dir);
        self.out = try self.tmp.dir.openDir(io, "out", .{ .iterate = true });
        self.clone = try self.tmp.dir.openDir(io, "clone", .{ .iterate = true });
        self.work = try self.tmp.dir.openDir(io, "work", .{ .iterate = true });
        self.base = try self.tmp.dir.realPathFileAlloc(io, ".", self.arena_state.allocator());
        return self;
    }

    fn deinit(self: *Fixture) void {
        self.out.close(io);
        self.clone.close(io);
        self.work.close(io);
        self.tmp.cleanup();
        self.arena_state.deinit();
        std.testing.allocator.destroy(self);
    }

    fn arena(self: *Fixture) std.mem.Allocator {
        return self.arena_state.allocator();
    }

    /// A file of the walked folder, with its modification time set to `seconds`.
    fn put(self: *Fixture, path: []const u8, text: []const u8, seconds: i96) !void {
        if (std.fs.path.dirname(path)) |parent| try self.work.createDirPath(io, parent);
        try self.work.writeFile(io, .{ .sub_path = path, .data = text });
        try self.work.setTimestamps(io, path, .{ .modify_timestamp = .{ .new = at(seconds) } });
    }

    /// Every file of the index folder copied into the clone.
    fn copyOut(self: *Fixture) !void {
        var it = self.out.iterate();
        while (try it.next(io)) |entry| {
            if (entry.kind != .file) continue;
            const bytes = try self.out.readFileAlloc(io, entry.name, self.arena(), .unlimited);
            try self.clone.writeFile(io, .{ .sub_path = entry.name, .data = bytes });
        }
    }
};

/// Every entry of `dir` with what a listing shows: name, size, inode, modification and change time.
pub fn listing(a: std.mem.Allocator, dir: std.Io.Dir) ![]const u8 {
    var names = std.ArrayList([]const u8).empty;
    var it = dir.iterate();
    while (try it.next(io)) |entry| try names.append(a, try a.dupe(u8, entry.name));
    std.mem.sort([]const u8, names.items, {}, struct {
        fn lessThan(_: void, x: []const u8, y: []const u8) bool {
            return std.mem.order(u8, x, y) == .lt;
        }
    }.lessThan);
    var out = std.ArrayList(u8).empty;
    for (names.items) |name| {
        const stat = try dir.statFile(io, name, .{});
        try out.print(a, "{s} {d} {d} {d} {d}\n", .{ name, stat.size, stat.inode, stat.mtime.nanoseconds, stat.ctime.nanoseconds });
    }
    return out.toOwnedSlice(a);
}

// ------------------------------------------------------------------ requests ---

fn b64(a: std.mem.Allocator, text: []const u8) ![]const u8 {
    const out = try a.alloc(u8, std.base64.standard.Encoder.calcSize(text.len));
    return std.base64.standard.Encoder.encode(out, text);
}

/// One `add` or `change` of `text`; `mtime_ms` null leaves the field out.
fn put(a: std.mem.Allocator, op: []const u8, root: []const u8, path: []const u8, text: []const u8, mtime_ms: ?i64) ![]const u8 {
    if (mtime_ms) |m| return std.fmt.allocPrint(a, "{{\"op\":\"{s}\",\"root_id\":\"{s}\",\"path\":\"{s}\",\"mtime_ms\":{d},\"content_base64\":\"{s}\"}}", .{ op, root, path, m, try b64(a, text) });
    return std.fmt.allocPrint(a, "{{\"op\":\"{s}\",\"root_id\":\"{s}\",\"path\":\"{s}\",\"content_base64\":\"{s}\"}}", .{ op, root, path, try b64(a, text) });
}

fn request(a: std.mem.Allocator, head: []const u8, changes: []const []const u8) ![]const u8 {
    return std.fmt.allocPrint(a, "{{{s}\"changes\":[{s}]}}", .{ head, try std.mem.join(a, ",", changes) });
}

const two_roots = "\"roots\":[{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\"},{\"root_id\":\"docs\",\"label\":\"Docs\",\"kind\":\"host\"}],";

fn note(a: std.mem.Allocator, index: usize) ![]const u8 {
    return std.fmt.allocPrint(a, "# Note {d}\n\nharbour lantern {d} evidence for the tide table\n\n## Part {d}\n\nflour eggs and the blue folder {d}\n", .{ index, index * 7, index, index });
}

const m0: i64 = 1_700_000_000_000;
/// The cap the host base is built with: one file of the base is over it.
const base_cap: u64 = 300;
const big_text = "x" ** 400;

fn baseOptions() apply.Options {
    return .{ .max_file_bytes = base_cap };
}

/// The host base: two host roots, six notes with times, one file of the second root, one pending file,
/// one file over the cap (left out, a skipped entry), a file the second batch makes unreadable.
fn buildHost(fx: *Fixture, options: apply.Options) !void {
    try buildHostNamed(fx, options, "note");
}

/// `buildHost` with the six notes named `n/<stem>-<i>.md` (S6-T57: another index of the same shape).
fn buildHostNamed(fx: *Fixture, options: apply.Options, stem: []const u8) !void {
    const a = fx.arena();
    var changes = std.ArrayList([]const u8).empty;
    for (0..6) |i| try changes.append(a, try put(a, "add", "home", try std.fmt.allocPrint(a, "n/{s}-{d}.md", .{ stem, i }), try note(a, i), m0 + @as(i64, @intCast(i)) * 1000));
    try changes.append(a, try put(a, "add", "docs", "d/a.md", "# Docs\n\nthe docs say the same thing twice\n", m0));
    try changes.append(a, try put(a, "add", "home", "n/big.md", big_text, m0));
    try changes.append(a, "{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"n/later.md\",\"size\":1234,\"mtime_ms\":1700000100000}");
    try built(fx, fx.out, try request(a, two_roots, changes.items), options);
}

fn built(fx: *Fixture, dir: std.Io.Dir, text: []const u8, options: apply.Options) !void {
    switch (try apply.applyChanges(fx.arena(), io, dir, text, options)) {
        .ok => |report| try std.testing.expect(!report.kept),
        .failed => |failure| {
            std.debug.print("unexpected refusal: {s}\n", .{failure.message});
            return error.TestUnexpectedResult;
        },
    }
}

// ------------------------------------------------------------------ the cases ---

const Act = union(enum) {
    host: struct { request: []const u8, options: apply.Options = baseOptions() },
    walk: struct { caps: indexer.Caps = .{}, max_chars: usize = chunker.default_max_chars },
};

const Expect = enum { kept, written, refused };

const Result = struct { generation: u64, kept: bool, rejected: usize = 0, conflicts: usize = 0, unchanged: usize = 0 };

fn run(fx: *Fixture, dir: std.Io.Dir, act: Act, force: bool) !Result {
    apply.test_force_write = force;
    defer apply.test_force_write = false;
    switch (act) {
        .host => |h| switch (try apply.applyChanges(fx.arena(), io, dir, h.request, h.options)) {
            .ok => |r| return .{ .generation = r.generation, .kept = r.kept, .rejected = r.rejected.len, .conflicts = r.conflicts.len, .unchanged = r.unchanged },
            .failed => return error.Refused,
        },
        .walk => |w| {
            const r = try indexer.indexFolderIncremental(fx.arena(), io, fx.work, dir, .v2, w.max_chars, chunker.default_overlap_lines, w.caps);
            return .{ .generation = r.generation, .kept = r.kept, .unchanged = r.unchanged };
        },
    }
}

fn currentGeneration(fx: *Fixture, dir: std.Io.Dir) !u64 {
    const bytes = try dir.readFileAlloc(io, "MANIFEST", fx.arena(), .unlimited);
    return (try manifest.decode(bytes)).generation;
}

/// The name of a file that carries a generation's number, with `to` in place of `from`.
fn renumber(a: std.mem.Allocator, name: []const u8, from: u64, to: u64) ![]const u8 {
    const needle = try std.fmt.allocPrint(a, "-{d}.", .{from});
    const at_ = std.mem.indexOf(u8, name, needle) orelse return name;
    return std.fmt.allocPrint(a, "{s}-{d}.{s}", .{ name[0..at_], to, name[at_ + needle.len ..] });
}

fn carriesNumber(a: std.mem.Allocator, name: []const u8, number: u64) !bool {
    const needle = try std.fmt.allocPrint(a, "-{d}.", .{number});
    return std.mem.indexOf(u8, name, needle) != null;
}

fn sameNames(a: std.mem.Allocator, x: []const u8, n: u64, y: []const u8, m: u64) !void {
    try std.testing.expectEqualStrings(try renumber(a, x, n, m), y);
}

/// Ruling 12: generation `m` of `forced` is generation `n` of `kept` apart from its number, the names that
/// carry it and the checksums that follow from them.
fn expectDefinitionOnly(fx: *Fixture, kept: std.Io.Dir, n: u64, forced: std.Io.Dir, m: u64) !void {
    const a = fx.arena();
    var numbered: usize = 0;
    var it = kept.iterate();
    while (try it.next(io)) |entry| {
        if (entry.kind != .file) continue;
        if (std.mem.eql(u8, entry.name, "MANIFEST") or std.mem.eql(u8, entry.name, "WRITER.LOCK")) continue;
        const x = try kept.readFileAlloc(io, entry.name, a, .unlimited);
        if (std.mem.eql(u8, entry.name, "INDEX-STATE.json")) {
            // The pointer: the number and the state section's name.
            const y = try forced.readFileAlloc(io, entry.name, a, .unlimited);
            const from = try std.fmt.allocPrint(a, "\"generation\":{d},", .{n});
            const to = try std.fmt.allocPrint(a, "\"generation\":{d},", .{m});
            const renamed = try std.mem.replaceOwned(u8, a, try std.mem.replaceOwned(u8, a, x, from, to), try std.fmt.allocPrint(a, "state-{d}.", .{n}), try std.fmt.allocPrint(a, "state-{d}.", .{m}));
            try std.testing.expectEqualStrings(renamed, y);
            continue;
        }
        if (!try carriesNumber(a, entry.name, n)) continue;
        numbered += 1;
        const other = try renumber(a, entry.name, n, m);
        const y = try forced.readFileAlloc(io, other, a, .unlimited);
        if (std.mem.startsWith(u8, entry.name, "state-")) {
            // The state section: its header's checksum (24..32) and the generation (40..48).
            try std.testing.expectEqual(x.len, y.len);
            const xs = try a.dupe(u8, x);
            const ys = try a.dupe(u8, y);
            @memset(xs[24..32], 0);
            @memset(ys[24..32], 0);
            @memset(xs[40..48], 0);
            @memset(ys[40..48], 0);
            try std.testing.expectEqualSlices(u8, xs, ys);
            try std.testing.expectEqual(n, std.mem.readInt(u64, x[40..48], .little));
            try std.testing.expectEqual(m, std.mem.readInt(u64, y[40..48], .little));
        } else {
            try std.testing.expectEqualSlices(u8, x, y);
        }
    }
    var count_forced: usize = 0;
    var at_forced = forced.iterate();
    while (try at_forced.next(io)) |entry| {
        if (entry.kind == .file and try carriesNumber(a, entry.name, m)) count_forced += 1;
    }
    try std.testing.expectEqual(numbered, count_forced);

    const x = try manifest.decode(try kept.readFileAlloc(io, "MANIFEST", a, .unlimited));
    const y = try manifest.decode(try forced.readFileAlloc(io, "MANIFEST", a, .unlimited));
    try std.testing.expectEqual(n, x.generation);
    try std.testing.expectEqual(m, y.generation);
    try std.testing.expectEqual(x.format_version, y.format_version);
    try std.testing.expectEqual(x.document_count, y.document_count);
    try std.testing.expectEqual(x.vector_dimensions, y.vector_dimensions);
    try std.testing.expectEqual(x.term_count, y.term_count);
    try std.testing.expectEqual(x.posting_count, y.posting_count);
    try std.testing.expectEqual(x.documents_bytes, y.documents_bytes);
    try std.testing.expectEqual(x.documents_checksum, y.documents_checksum);
    try std.testing.expectEqual(x.lexical_bytes, y.lexical_bytes);
    try std.testing.expectEqual(x.lexical_checksum, y.lexical_checksum);
    try std.testing.expectEqualStrings(x.analyzer_id, y.analyzer_id);
    try std.testing.expectEqualStrings(x.embedding_model_id, y.embedding_model_id);
    try sameNames(a, x.documents_file, n, y.documents_file, m);
    try sameNames(a, x.lexical_file, n, y.lexical_file, m);
    try sameNames(a, x.source_file, n, y.source_file, m);
    try std.testing.expectEqual(x.source_bytes, y.source_bytes);
    try std.testing.expectEqual(x.source_checksum, y.source_checksum);
    try std.testing.expectEqual(x.has_positions, y.has_positions);
    try std.testing.expectEqual(x.xxh3_sections, y.xxh3_sections);
    try std.testing.expectEqual(x.lexical_v3, y.lexical_v3);
    try std.testing.expectEqual(x.lexical_v4, y.lexical_v4);
    try std.testing.expectEqual(x.text_once, y.text_once);
    try std.testing.expectEqual(x.state_v3, y.state_v3);
    try std.testing.expectEqual(x.catalog_v6, y.catalog_v6);
    try std.testing.expectEqual(x.filename == null, y.filename == null);
    if (x.filename) |fx_name| {
        const fy_name = y.filename.?;
        try std.testing.expectEqual(fx_name.file_count, fy_name.file_count);
        try std.testing.expectEqual(fx_name.term_count, fy_name.term_count);
        try std.testing.expectEqual(fx_name.posting_count, fy_name.posting_count);
        try std.testing.expectEqual(fx_name.catalog_bytes, fy_name.catalog_bytes);
        try std.testing.expectEqual(fx_name.catalog_checksum, fy_name.catalog_checksum);
        try std.testing.expectEqual(fx_name.lexical_bytes, fy_name.lexical_bytes);
        try std.testing.expectEqual(fx_name.lexical_checksum, fy_name.lexical_checksum);
        try sameNames(a, fx_name.catalog_file, n, fy_name.catalog_file, m);
        try sameNames(a, fx_name.lexical_file, n, fy_name.lexical_file, m);
        try std.testing.expectEqualStrings(fx_name.policy_id, fy_name.policy_id);
    }
    try std.testing.expectEqual(x.state.?.bytes, y.state.?.bytes);
    try sameNames(a, x.state.?.file, n, y.state.?.file, m);
    // The meta names the profile section by file name and checksum: the name carries the number.
    const renamed_meta = try std.mem.replaceOwned(u8, a, x.meta, try std.fmt.allocPrint(a, "-{d}.", .{n}), try std.fmt.allocPrint(a, "-{d}.", .{m}));
    try std.testing.expectEqualStrings(renamed_meta, y.meta);
}

/// Every file of the two folders is the same file.
fn expectSameFolders(fx: *Fixture, x: std.Io.Dir, y: std.Io.Dir) !void {
    const a = fx.arena();
    var names = std.ArrayList([]const u8).empty;
    var it = x.iterate();
    while (try it.next(io)) |entry| {
        if (entry.kind != .file or std.mem.eql(u8, entry.name, "WRITER.LOCK")) continue;
        try names.append(a, try a.dupe(u8, entry.name));
    }
    var count: usize = 0;
    var at_y = y.iterate();
    while (try at_y.next(io)) |entry| {
        if (entry.kind == .file and !std.mem.eql(u8, entry.name, "WRITER.LOCK")) count += 1;
    }
    try std.testing.expectEqual(names.items.len, count);
    for (names.items) |name| {
        try std.testing.expectEqualSlices(u8, try x.readFileAlloc(io, name, a, .unlimited), try y.readFileAlloc(io, name, a, .unlimited));
    }
}

fn hashOf(text: []const u8) [32]u8 {
    var digest: [32]u8 = undefined;
    std.crypto.hash.sha2.Sha256.hash(text, &digest, .{});
    return digest;
}

const Prep = *const fn (*Fixture) anyerror!void;

fn check(fx: *Fixture, name: []const u8, prep: ?Prep, act: Act, expect: Expect) !void {
    checkInner(fx, prep, act, expect) catch |err| {
        std.debug.print("S6-T56 case \"{s}\" failed: {s}\n", .{ name, @errorName(err) });
        return err;
    };
}

fn checkInner(fx: *Fixture, prep: ?Prep, act: Act, expect: Expect) !void {
    const a = fx.arena();
    if (prep) |p| try p(fx);
    const number = try currentGeneration(fx, fx.out);
    try fx.copyOut();
    const before = try listing(a, fx.out);
    const result = run(fx, fx.out, act, false) catch |err| {
        if (expect != .refused) return err;
        try std.testing.expectEqualStrings(before, try listing(a, fx.out));
        return;
    };
    try std.testing.expect(expect != .refused);
    const forced = try run(fx, fx.clone, act, true);
    try std.testing.expect(!forced.kept);
    switch (expect) {
        .kept => {
            // The forced write takes the next free number: one above the current generation.
            try std.testing.expectEqual(number + 1, forced.generation);
            try std.testing.expect(result.kept);
            try std.testing.expectEqual(number, result.generation);
            try std.testing.expectEqualStrings(before, try listing(a, fx.out));
            try expectDefinitionOnly(fx, fx.out, number, fx.clone, number + 1);
        },
        .written => {
            // The number is the next free one: above the current generation, and above any trace the
            // folder holds (a pointer that names another generation raises it).
            try std.testing.expect(!result.kept);
            try std.testing.expect(result.generation > number);
            try std.testing.expectEqual(forced.generation, result.generation);
            try expectSameFolders(fx, fx.out, fx.clone);
        },
        .refused => unreachable,
    }
}

/// A case on the host base.
fn hostCase(name: []const u8, request_text: []const u8, expect: Expect) !void {
    const fx = try Fixture.init();
    defer fx.deinit();
    try buildHost(fx, baseOptions());
    try check(fx, name, null, .{ .host = .{ .request = request_text } }, expect);
}

fn one(a: std.mem.Allocator, change_text: []const u8) ![]const u8 {
    return request(a, "", &.{change_text});
}

test "S6-T56 FR-51/FR-52: an empty list changes nothing; the forced write is the definition's fields only" {
    try hostCase("an empty list", "{\"changes\":[]}", .kept);
}

test "S6-T56 ruling 4: changes handed in, each on its side" {
    const fx = try Fixture.init();
    defer fx.deinit();
    const a = fx.arena();
    const same_note = try note(a, 2);
    const cases = [_]struct { name: []const u8, text: []const u8, expect: Expect }{
        .{ .name = "change with the stored bytes and the same time", .text = try one(a, try put(a, "change", "home", "n/note-2.md", same_note, m0 + 2000)), .expect = .kept },
        .{ .name = "change with the stored bytes and no time (the file had one)", .text = try one(a, try put(a, "change", "home", "n/note-2.md", same_note, null)), .expect = .written },
        .{ .name = "change with the stored bytes and another time", .text = try one(a, try put(a, "change", "home", "n/note-2.md", same_note, m0 + 9000)), .expect = .written },
        .{ .name = "add of an existing path, same bytes and time", .text = try one(a, try put(a, "add", "home", "n/note-3.md", try note(a, 3), m0 + 3000)), .expect = .kept },
        .{ .name = "remove of a path the index does not hold", .text = try one(a, "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"n/absent.md\"}"), .expect = .kept },
        .{ .name = "a rejected change: the hash does not match", .text = try one(a, try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"home\",\"path\":\"n/claimed.md\",\"content_base64\":\"{s}\",\"sha256\":\"{s}\"}}", .{ try b64(a, "# Claimed\n"), "0" ** 64 })), .expect = .kept },
        .{ .name = "a rejected change: bytes that are not text", .text = try one(a, try put(a, "add", "home", "n/not-text.md", "\xff\xfe", null)), .expect = .kept },
        .{ .name = "a rejected change: a move from a path the index does not hold", .text = try one(a, "{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"n/moved.md\",\"moved_from\":\"n/nothing.md\"}"), .expect = .kept },
        .{ .name = "a conflict: two equal changes of one path", .text = try request(a, "", &.{ try put(a, "change", "home", "n/note-2.md", same_note, m0 + 2000), try put(a, "change", "home", "n/note-2.md", same_note, m0 + 2000) }), .expect = .kept },
        .{ .name = "a conflict: remove, then add of the same bytes and time", .text = try request(a, "", &.{ "{\"op\":\"remove\",\"root_id\":\"home\",\"path\":\"n/note-2.md\"}", try put(a, "add", "home", "n/note-2.md", same_note, m0 + 2000) }), .expect = .written },
        .{ .name = "a conflict: change to other bytes, then back", .text = try request(a, "", &.{ try put(a, "change", "home", "n/note-2.md", "# Other\n\nother words\n", m0 + 2000), try put(a, "change", "home", "n/note-2.md", same_note, m0 + 2000) }), .expect = .written },
        .{ .name = "a change of the bytes (control)", .text = try one(a, try put(a, "change", "home", "n/note-2.md", "# Note 2\n\nthe words changed\n", m0 + 2000)), .expect = .written },
        .{ .name = "the file over the cap, again, with the same cap", .text = try one(a, try put(a, "add", "home", "n/big.md", big_text, m0)), .expect = .kept },
        .{ .name = "a second file over the cap (only the skipped list differs)", .text = try one(a, try put(a, "add", "home", "n/big-too.md", big_text, m0)), .expect = .written },
        .{ .name = "a pending file with the same size and time", .text = try one(a, "{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"n/later.md\",\"size\":1234,\"mtime_ms\":1700000100000}"), .expect = .kept },
        .{ .name = "a pending file with another size", .text = try one(a, "{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"n/later.md\",\"size\":99,\"mtime_ms\":1700000100000}"), .expect = .written },
        .{ .name = "a move (a rename keeps the bytes and changes the path)", .text = try one(a, "{\"op\":\"move\",\"root_id\":\"home\",\"path\":\"n/renamed.md\",\"moved_from\":\"n/note-1.md\"}"), .expect = .written },
        .{ .name = "expect_generation right", .text = "{\"expect_generation\":1,\"changes\":[]}", .expect = .kept },
        .{ .name = "expect_generation wrong", .text = "{\"expect_generation\":7,\"changes\":[]}", .expect = .refused },
    };
    for (cases) |case| {
        const sub = try Fixture.init();
        defer sub.deinit();
        try buildHost(sub, baseOptions());
        try check(sub, case.name, null, .{ .host = .{ .request = case.text } }, case.expect);
    }
}

test "S6-T56 ruling 4: the conflicts that cancel out say what they are, and a rejected change is reported" {
    const fx = try Fixture.init();
    defer fx.deinit();
    const a = fx.arena();
    try buildHost(fx, baseOptions());
    const rejected = try run(fx, fx.out, .{ .host = .{ .request = try one(a, try put(a, "add", "home", "n/not-text.md", "\xff\xfe", null)) } }, false);
    try std.testing.expect(rejected.kept);
    try std.testing.expectEqual(@as(usize, 1), rejected.rejected);
    try std.testing.expectEqual(@as(usize, 7), rejected.unchanged);
    const twice = try run(fx, fx.out, .{ .host = .{ .request = try request(a, "", &.{ try put(a, "change", "home", "n/note-2.md", try note(a, 2), m0 + 2000), try put(a, "change", "home", "n/note-2.md", try note(a, 2), m0 + 2000) }) } }, false);
    try std.testing.expectEqual(@as(usize, 1), twice.conflicts);
}

test "S6-T56 ruling 4: roots and labels" {
    const a_probe = try Fixture.init();
    defer a_probe.deinit();
    const a = a_probe.arena();
    const cases = [_]struct { name: []const u8, text: []const u8, expect: Expect }{
        .{ .name = "both roots declared again as they are", .text = "{\"roots\":[{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\"},{\"root_id\":\"docs\",\"label\":\"Docs\",\"kind\":\"host\"}],\"changes\":[]}", .expect = .kept },
        .{ .name = "one root declared again with no field", .text = "{\"roots\":[{\"root_id\":\"home\"}],\"changes\":[]}", .expect = .kept },
        .{ .name = "a root declared with another label", .text = "{\"roots\":[{\"root_id\":\"home\",\"label\":\"Home, renamed\"}],\"changes\":[]}", .expect = .written },
        .{ .name = "a root declared with required labels", .text = "{\"roots\":[{\"root_id\":\"home\",\"required_labels\":[\"family\"]}],\"changes\":[]}", .expect = .written },
        .{ .name = "a root that stops retaining source", .text = "{\"roots\":[{\"root_id\":\"home\",\"retain_source\":false}],\"changes\":[]}", .expect = .written },
        .{ .name = "a root declared again with the retention it has", .text = "{\"roots\":[{\"root_id\":\"home\",\"retain_source\":true}],\"changes\":[]}", .expect = .kept },
        .{ .name = "another kind for a root", .text = "{\"roots\":[{\"root_id\":\"home\",\"kind\":\"local\"}],\"changes\":[]}", .expect = .written },
        .{ .name = "a new, empty root", .text = "{\"roots\":[{\"root_id\":\"extra\",\"kind\":\"host\"}],\"changes\":[]}", .expect = .written },
        .{ .name = "a remove_root of a root that is not there", .text = "{\"changes\":[{\"op\":\"remove_root\",\"root_id\":\"absent\"}]}", .expect = .kept },
        .{ .name = "a remove_root of a root that is there", .text = "{\"changes\":[{\"op\":\"remove_root\",\"root_id\":\"docs\"}]}", .expect = .written },
    };
    for (cases) |case| {
        const fx = try Fixture.init();
        defer fx.deinit();
        try buildHost(fx, baseOptions());
        try check(fx, case.name, null, .{ .host = .{ .request = case.text } }, case.expect);
    }
    _ = a;
}

test "S6-T56 ruling 4: the options against what the generation records" {
    {
        const fx = try Fixture.init();
        defer fx.deinit();
        try buildHost(fx, baseOptions());
        const a = fx.arena();
        try check(fx, "the cap lifted", null, .{ .host = .{ .request = try one(a, try put(a, "add", "home", "n/big.md", big_text, m0)), .options = .{ .max_file_bytes = 10_000 } } }, .written);
    }
    {
        const fx = try Fixture.init();
        defer fx.deinit();
        try buildHost(fx, baseOptions());
        try check(fx, "other chunk sizes", null, .{ .host = .{ .request = "{\"changes\":[]}", .options = .{ .max_file_bytes = base_cap, .max_chars = 800 } } }, .written);
    }
    {
        const fx = try Fixture.init();
        defer fx.deinit();
        try buildHost(fx, baseOptions());
        try check(fx, "other overlap", null, .{ .host = .{ .request = "{\"changes\":[]}", .options = .{ .max_file_bytes = base_cap, .overlap_lines = 7 } } }, .written);
    }
    {
        const fx = try Fixture.init();
        defer fx.deinit();
        try buildHost(fx, baseOptions());
        try check(fx, "another analyzer", null, .{ .host = .{ .request = "{\"changes\":[]}", .options = .{ .max_file_bytes = base_cap, .analyzer = .v1 } } }, .refused);
    }
    {
        const fx = try Fixture.init();
        defer fx.deinit();
        try buildHost(fx, baseOptions());
        try check(fx, "the file-name channel asked for on an index without it", null, .{ .host = .{ .request = "{\"changes\":[]}", .options = .{ .max_file_bytes = base_cap, .filename_index = true } } }, .refused);
    }
    {
        // The channel on: kept, asked for or not.
        const fx = try Fixture.init();
        defer fx.deinit();
        try buildHost(fx, .{ .max_file_bytes = base_cap, .filename_index = true });
        try check(fx, "the channel kept, omitted", null, .{ .host = .{ .request = "{\"changes\":[]}", .options = .{ .max_file_bytes = base_cap } } }, .kept);
    }
    {
        const fx = try Fixture.init();
        defer fx.deinit();
        try buildHost(fx, .{ .max_file_bytes = base_cap, .filename_index = true });
        try check(fx, "the channel kept, asked for", null, .{ .host = .{ .request = "{\"changes\":[]}", .options = .{ .max_file_bytes = base_cap, .filename_index = true } } }, .kept);
    }
    {
        // A previous generation without the profile section: the update brings it in.
        const fx = try Fixture.init();
        defer fx.deinit();
        try buildHost(fx, .{ .max_file_bytes = base_cap, .profile = false });
        try check(fx, "the profile section absent before", null, .{ .host = .{ .request = "{\"changes\":[]}" } }, .written);
    }
    {
        // Times absent before (walk_mtimes is the walk's own: a host batch without times is the same shape).
        const fx = try Fixture.init();
        defer fx.deinit();
        try fx.put("a.md", "alpha lantern words\n", t0);
        try fx.put("b/c.md", "beta lantern words\n", t0);
        _ = try indexer.indexFolder(fx.arena(), io, fx.work, fx.out, .v2, null, chunker.default_max_chars, chunker.default_overlap_lines, .{ .walk_mtimes = false });
        try check(fx, "the walk's times absent before", null, .{ .walk = .{} }, .written);
    }
    {
        // The walk's rule for which files are text: a host batch over a walked index drops it.
        const fx = try Fixture.init();
        defer fx.deinit();
        try fx.put("a.md", "alpha lantern words\n", t0);
        try fx.put("b/c.md", "beta lantern words\n", t0);
        _ = try indexer.indexFolder(fx.arena(), io, fx.work, fx.out, .v2, null, chunker.default_max_chars, chunker.default_overlap_lines, .{});
        try check(fx, "a host batch over a walked index", null, .{ .host = .{ .request = "{\"changes\":[]}", .options = .{} } }, .written);
    }
    {
        // The reverse: a walk over an index a host batch built.
        const fx = try Fixture.init();
        defer fx.deinit();
        try fx.put("a.md", "alpha lantern words\n", t0);
        try buildHost(fx, baseOptions());
        try check(fx, "a walk over a host-built index", null, .{ .walk = .{} }, .written);
    }
}

// ------------------------------------------------------------------ walks ---

fn buildWalk(fx: *Fixture, caps: indexer.Caps) !void {
    try fx.put("a.md", "# Alpha\n\nthe harbour lantern burns all night\n", t0);
    try fx.put("b/c.md", "# Beta\n\nflour eggs and the blue folder\n", t0 + 1);
    try fx.put("b/notes.txt", "plain notes about the tide table\nand the ferry\n", t0 + 2);
    try fx.put("d/e/f.md", "# Deep\n\na deep file with accented words: caf\xc3\xa9 na\xc3\xafve\n", t0 + 3);
    try fx.put("tamil.txt", "\xe0\xae\xa4\xe0\xae\xae\xe0\xae\xbf\xe0\xae\xb4\xe0\xaf\x8d \xe0\xae\xae\xe0\xaf\x8a\xe0\xae\xb4\xe0\xae\xbf\n", t0 + 4);
    _ = try indexer.indexFolder(fx.arena(), io, fx.work, fx.out, .v2, null, chunker.default_max_chars, chunker.default_overlap_lines, caps);
}

fn walkCase(name: []const u8, prep: ?Prep, base_caps: indexer.Caps, act: Act, expect: Expect) !void {
    const fx = try Fixture.init();
    defer fx.deinit();
    try buildWalk(fx, base_caps);
    try check(fx, name, prep, act, expect);
}

fn touchLater(fx: *Fixture) !void {
    try fx.work.setTimestamps(io, "b/c.md", .{ .modify_timestamp = .{ .new = at(t0 + 10) } });
}

fn rewriteSame(fx: *Fixture) !void {
    try fx.put("b/c.md", "# Beta\n\nflour eggs and the blue folder\n", t0 + 20);
}

fn rename(fx: *Fixture) !void {
    try fx.work.rename("b/c.md", fx.work, "b/c-renamed.md", io);
}

fn removeAndRestore(fx: *Fixture) !void {
    try fx.work.deleteFile(io, "b/c.md");
    try fx.put("b/c.md", "# Beta\n\nflour eggs and the blue folder\n", t0 + 1);
}

fn edit(fx: *Fixture) !void {
    try fx.put("b/c.md", "# Beta\n\nflour eggs and the red folder\n", t0 + 1);
}

fn dropPointer(fx: *Fixture) !void {
    try fx.out.deleteFile(io, "INDEX-STATE.json");
}

fn otherPointer(fx: *Fixture) !void {
    const a = fx.arena();
    const bytes = try fx.out.readFileAlloc(io, "INDEX-STATE.json", a, .unlimited);
    try fx.out.writeFile(io, .{ .sub_path = "INDEX-STATE.json", .data = try std.mem.replaceOwned(u8, a, bytes, "\"generation\":1,", "\"generation\":9,") });
}

test "S6-T56 ruling 4: a walk, each case on its side" {
    try walkCase("every file the same bytes and time", null, .{}, .{ .walk = .{} }, .kept);
    try walkCase("one file's time changed, bytes equal", touchLater, .{}, .{ .walk = .{} }, .written);
    try walkCase("one file rewritten with the same bytes (new time)", rewriteSame, .{}, .{ .walk = .{} }, .written);
    try walkCase("one file renamed, same bytes", rename, .{}, .{ .walk = .{} }, .written);
    try walkCase("one file removed and put back, time restored", removeAndRestore, .{}, .{ .walk = .{} }, .kept);
    try walkCase("one file edited", edit, .{}, .{ .walk = .{} }, .written);
    try walkCase("other chunk sizes", null, .{}, .{ .walk = .{ .max_chars = 800 } }, .written);
    try walkCase("INDEX-STATE.json missing", dropPointer, .{}, .{ .walk = .{} }, .written);
    try walkCase("INDEX-STATE.json names another generation", otherPointer, .{}, .{ .walk = .{} }, .written);
    try walkCase("the profile absent before", null, .{ .profile = false }, .{ .walk = .{} }, .written);
    try walkCase("the times absent before", null, .{ .walk_mtimes = false }, .{ .walk = .{} }, .written);
    // A file over the cap: left out both times, and indexed once the cap is lifted.
    try walkCase("a file over the cap, the same cap", null, .{ .max_file_bytes = 30 }, .{ .walk = .{ .caps = .{ .max_file_bytes = 30 } } }, .kept);
    try walkCase("the cap lifted", null, .{ .max_file_bytes = 30 }, .{ .walk = .{} }, .written);
    // A budget: files past it are left for a later run, the same ones each time.
    try walkCase("past the budget, the same budget", null, .{ .max_total_bytes = 90 }, .{ .walk = .{ .caps = .{ .max_total_bytes = 90 } } }, .kept);
    try walkCase("the budget lifted", null, .{ .max_total_bytes = 90 }, .{ .walk = .{} }, .written);
    // The walk's rule drops a file whose bytes are binary: it stays out.
    try walkCase("the file-name channel, kept", null, .{ .filename_index = true }, .{ .walk = .{ .caps = .{ .filename_index = true } } }, .kept);
    try walkCase("the file-name channel, omitted", null, .{ .filename_index = true }, .{ .walk = .{} }, .kept);
    try walkCase("the file-name channel asked for on an index without it", null, .{}, .{ .walk = .{ .caps = .{ .filename_index = true } } }, .refused);
}

// A file left out for one reason and now left out for another is a change (Validation 1, V4; ruling 27).
// The validator's case is a walked file over the cap, then unreadable (mode 0) at the same size; a test's
// folder cannot hold a file it refuses to open, so the same change of reason is made through `file`
// changes, which the host names with a size: the path is first a file over the cap ("too_large"), then
// the same path and the same claimed size name a file that is not there ("unreadable"). The skipped
// list's entries then differ in their reason only, so a comparison that drops the reason keeps the
// generation and loses the change.
test "S6-T56 ruling 27: a file left out for another reason is a change: too_large, then unreadable, at the same size" {
    const options = apply.Options{ .allow_file_reads = true, .max_file_bytes = 100 };
    // Two fixtures: each case starts from its own index folder and its own clone.
    for ([_]struct { gone: bool, expect: Expect, name: []const u8 }{
        .{ .gone = false, .expect = .kept, .name = "too_large again" },
        .{ .gone = true, .expect = .written, .name = "too_large, then unreadable" },
    }) |c| {
        const fx = try Fixture.init();
        defer fx.deinit();
        const a = fx.arena();
        try fx.put("big.md", "x" ** 400, t0);
        const head = try std.fmt.allocPrint(a, "{{\"roots\":[{{\"root_id\":\"desk\",\"kind\":\"local\",\"path\":\"{s}/work\"}}],\"changes\":[", .{fx.base});
        const named = try std.fmt.allocPrint(a, "{s}{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"n/x.md\",\"file\":\"{s}/work/{s}\",\"size\":400,\"sha256\":\"{s}\"}}]}}", .{ head, fx.base, "big.md", "0" ** 64 });
        switch (try apply.applyChanges(a, io, fx.out, named, options)) {
            .ok => |r| try std.testing.expectEqual(@as(usize, 1), r.too_large_paths.len),
            .failed => return error.TestUnexpectedResult,
        }
        const again = if (c.gone) try std.fmt.allocPrint(a, "{s}{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"n/x.md\",\"file\":\"{s}/work/gone.md\",\"size\":400,\"sha256\":\"{s}\"}}]}}", .{ head, fx.base, "0" ** 64 }) else named;
        try check(fx, c.name, null, .{ .host = .{ .request = again, .options = options } }, c.expect);
    }
}

test "S6-T56 ruling 4: a file the update cannot read, still unreadable, keeps the generation" {
    const fx = try Fixture.init();
    defer fx.deinit();
    const a = fx.arena();
    try fx.put("locked.md", "locked words\n", t0);
    const base = try std.fmt.allocPrint(a, "{{\"roots\":[{{\"root_id\":\"desk\",\"kind\":\"local\",\"path\":\"{s}/work\"}}],\"changes\":[{s}]}}", .{ fx.base, try std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"missing.md\",\"file\":\"{s}/work/missing.md\",\"sha256\":\"{s}\"}}", .{ fx.base, "0" ** 64 }) });
    const options = apply.Options{ .allow_file_reads = true };
    switch (try apply.applyChanges(a, io, fx.out, base, options)) {
        .ok => |r| try std.testing.expectEqual(@as(usize, 1), r.unreadable_paths.len),
        .failed => return error.TestUnexpectedResult,
    }
    // The same call over an index where the file was not named: it appears as unreadable, a change.
    {
        const other = try Fixture.init();
        defer other.deinit();
        try other.put("locked.md", "locked words\n", t0);
        const first = try std.fmt.allocPrint(other.arena(), "{{\"roots\":[{{\"root_id\":\"desk\",\"kind\":\"local\",\"path\":\"{s}/work\"}}],\"changes\":[]}}", .{other.base});
        try built(other, other.out, first, options);
        const named = try std.fmt.allocPrint(other.arena(), "{{\"roots\":[{{\"root_id\":\"desk\",\"kind\":\"local\",\"path\":\"{s}/work\"}}],\"changes\":[{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"missing.md\",\"file\":\"{s}/work/missing.md\",\"sha256\":\"{s}\"}}]}}", .{ other.base, other.base, "0" ** 64 });
        try check(other, "an unreadable file appears", null, .{ .host = .{ .request = named, .options = options } }, .written);
    }
    try check(fx, "an unreadable file, still", null, .{ .host = .{ .request = base, .options = options } }, .kept);
}

test "S6-T56 ruling 4: a file change naming an unchanged file keeps the generation" {
    const fx = try Fixture.init();
    defer fx.deinit();
    const a = fx.arena();
    try fx.put("seen.md", "seen words about harbours\n", t0);
    const text = try std.fmt.allocPrint(a, "{{\"roots\":[{{\"root_id\":\"desk\",\"kind\":\"local\",\"path\":\"{s}/work\"}}],\"changes\":[{{\"op\":\"add\",\"root_id\":\"desk\",\"path\":\"seen.md\",\"file\":\"{s}/work/seen.md\",\"sha256\":\"{x}\"}}]}}", .{ fx.base, fx.base, hashOf("seen words about harbours\n") });
    const options = apply.Options{ .allow_file_reads = true };
    try built(fx, fx.out, text, options);
    try check(fx, "a file change naming an unchanged file", null, .{ .host = .{ .request = text, .options = options } }, .kept);
}

// ------------------------------------------------------------------ beside the generation ---

test "S6-T56 ruling 15: a kept update prunes nothing, with keep_generations given or not; the next that publishes does" {
    const fx = try Fixture.init();
    defer fx.deinit();
    const a = fx.arena();
    try buildHost(fx, baseOptions());
    for (0..2) |round| {
        try built(fx, fx.out, try one(a, try put(a, "change", "home", "n/note-0.md", try std.fmt.allocPrint(a, "# Note 0\n\nround {d}\n", .{round}), m0)), baseOptions());
    }
    try std.testing.expectEqual(@as(u64, 3), try currentGeneration(fx, fx.out));
    const before = try listing(a, fx.out);
    switch (try apply.applyChanges(a, io, fx.out, "{\"changes\":[]}", .{ .max_file_bytes = base_cap, .keep_generations = 1 })) {
        .ok => |r| {
            try std.testing.expect(r.kept);
            try std.testing.expectEqual(@as(usize, 0), r.pruned_files);
            try std.testing.expectEqual(@as(usize, 0), r.prune_failures);
        },
        .failed => return error.TestUnexpectedResult,
    }
    try std.testing.expectEqualStrings(before, try listing(a, fx.out));
    // Generations 1 and 2 are still there.
    try fx.out.access(io, "documents-1.hybseg", .{});
    try fx.out.access(io, "documents-2.hybseg", .{});
    switch (try apply.applyChanges(a, io, fx.out, try one(a, try put(a, "change", "home", "n/note-0.md", "# Note 0\n\nround three\n", m0)), .{ .max_file_bytes = base_cap, .keep_generations = 1 })) {
        .ok => |r| {
            try std.testing.expect(!r.kept);
            try std.testing.expectEqual(@as(u64, 4), r.generation);
            try std.testing.expect(r.pruned_files > 0);
        },
        .failed => return error.TestUnexpectedResult,
    }
    try std.testing.expectError(error.FileNotFound, fx.out.access(io, "documents-1.hybseg", .{}));
}

test "S6-T56 ruling 16: the lock and the sweep stay as today" {
    const fx = try Fixture.init();
    defer fx.deinit();
    const a = fx.arena();
    try buildHost(fx, baseOptions());
    // A leftover of the shape the sweep removes, and no lock file.
    try fx.out.writeFile(io, .{ .sub_path = "ss-tmp-0123456789abcdef.part", .data = "left by a crashed writer" });
    try fx.out.deleteFile(io, "WRITER.LOCK");
    const before = try listing(a, fx.out);
    switch (try apply.applyChanges(a, io, fx.out, "{\"changes\":[]}", baseOptions())) {
        .ok => |r| try std.testing.expect(r.kept),
        .failed => return error.TestUnexpectedResult,
    }
    const after = try listing(a, fx.out);
    // Only the two entries the lease touches differ: the leftover is gone, the lock is there.
    try std.testing.expect(std.mem.indexOf(u8, before, "ss-tmp-0123456789abcdef.part") != null);
    try std.testing.expect(std.mem.indexOf(u8, after, "ss-tmp-") == null);
    try std.testing.expect(std.mem.indexOf(u8, before, "WRITER.LOCK") == null);
    try std.testing.expect(std.mem.indexOf(u8, after, "WRITER.LOCK") != null);
    const again = try listing(a, fx.out);
    switch (try apply.applyChanges(a, io, fx.out, "{\"changes\":[]}", baseOptions())) {
        .ok => |r| try std.testing.expect(r.kept),
        .failed => return error.TestUnexpectedResult,
    }
    // With the lock there and no leftover, the listing is the same.
    try std.testing.expectEqualStrings(again, try listing(a, fx.out));
}

test "S6-T56 FR-51: a kept update is the same index for a reader: every answer equal, and the generation the report names is the one MANIFEST names" {
    const fx = try Fixture.init();
    defer fx.deinit();
    const a = fx.arena();
    try buildHost(fx, baseOptions());
    const snapshot_open = @import("snapshot_open.zig");
    const opened_before = try snapshot_open.open(a, io, fx.out);
    const before = try listing(a, fx.out);
    const report = try run(fx, fx.out, .{ .host = .{ .request = "{\"changes\":[]}" } }, false);
    try std.testing.expect(report.kept);
    try std.testing.expectEqual(opened_before.generation, report.generation);
    try std.testing.expectEqualStrings(before, try listing(a, fx.out));
    const opened_after = try snapshot_open.open(a, io, fx.out);
    try std.testing.expectEqual(opened_before.generation, opened_after.generation);
    try std.testing.expectEqual(opened_before.documents.len, opened_after.documents.len);
    for (opened_before.documents, opened_after.documents) |x, y| {
        try std.testing.expectEqualStrings(x.id, y.id);
        try std.testing.expectEqualStrings(x.text, y.text);
    }
}

test "S6-T56 FR-54: the report of a kept update says so; the field is in no other report" {
    const fx = try Fixture.init();
    defer fx.deinit();
    const a = fx.arena();
    try buildHost(fx, baseOptions());
    const ops = struct {
        fn text(allocator: std.mem.Allocator, report: apply.Report) ![]const u8 {
            var out: std.Io.Writer.Allocating = .init(allocator);
            var json = std.json.Stringify{ .writer = &out.writer };
            try apply.writeReportJson(&json, report);
            return out.written();
        }
    };
    const kept = switch (try apply.applyChanges(a, io, fx.out, "{\"changes\":[]}", baseOptions())) {
        .ok => |r| r,
        .failed => return error.TestUnexpectedResult,
    };
    const kept_text = try ops.text(a, kept);
    try std.testing.expect(std.mem.endsWith(u8, kept_text, ",\"published\":false}"));
    try std.testing.expectEqual(@as(usize, 1), std.mem.count(u8, kept_text, "published"));
    try std.testing.expect(std.mem.indexOf(u8, kept_text, "\"generation\":1,") != null);
    try std.testing.expect(std.mem.indexOf(u8, kept_text, try std.fmt.allocPrint(a, "\"documents\":{d},", .{kept.documents})) != null);
    try std.testing.expect(kept.documents > 6);
    const published = switch (try apply.applyChanges(a, io, fx.out, try one(a, try put(a, "change", "home", "n/note-0.md", "# Note 0\n\nchanged\n", m0)), baseOptions())) {
        .ok => |r| r,
        .failed => return error.TestUnexpectedResult,
    };
    try std.testing.expect(std.mem.indexOf(u8, try ops.text(a, published), "published") == null);
    try std.testing.expectEqual(@as(u64, 2), published.generation);
}

// ------------------------------------------------------------------ S6-T57: a damaged file-name section ---

// S6-T57 (CAP-28, FR-58): the write before 0.13.16 encoded the file-name catalog again from the
// documents on every update and carried the file-name word section only after `carryLexical`'s
// checks, so an update mended a damaged or absent section of either (docs/tasks/S6-T57.md, Part 1:
// the only rows in which 0.13.15 and 0.13.16 differ). Each case below builds an index with the
// file-name channel on, makes a clean copy, damages one section in the folder, and hands the update
// that changes nothing; the clean copy takes the forced write, which is the generation a fresh index
// of the same documents writes (the reference of ruling 3). The damaged folder must publish the next
// generation and every file of it must be the reference's, byte for byte.

const Section = enum { catalog, lexical };
const Damage = enum { flip, cut, grown, absent, swapped };
const Path = enum { host, walk };

fn sectionFile(fx: *Fixture, dir: std.Io.Dir, section: Section) ![]const u8 {
    const decoded = try manifest.decode(try dir.readFileAlloc(io, "MANIFEST", fx.arena(), .unlimited));
    const names = decoded.filename orelse return error.TestUnexpectedResult;
    return switch (section) {
        .catalog => names.catalog_file,
        .lexical => names.lexical_file,
    };
}

fn buildNames(fx: *Fixture, path: Path, renamed: bool) !void {
    switch (path) {
        .host => try buildHostNamed(fx, .{ .max_file_bytes = base_cap, .filename_index = true }, if (renamed) "memo" else "note"),
        .walk => {
            // `renamed` writes the same bytes under names of the same length: a valid section of the
            // same size, whose checksum is not the manifest's.
            try fx.put(if (renamed) "q.md" else "a.md", "# Alpha\n\nthe harbour lantern burns all night\n", t0);
            try fx.put(if (renamed) "b/z.md" else "b/c.md", "# Beta\n\nflour eggs and the blue folder\n", t0 + 1);
            try fx.put("b/notes.txt", "plain notes about the tide table\nand the ferry\n", t0 + 2);
            _ = try indexer.indexFolder(fx.arena(), io, fx.work, fx.out, .v2, null, chunker.default_max_chars, chunker.default_overlap_lines, .{ .filename_index = true });
        },
    }
}

fn namesAct(path: Path) Act {
    return switch (path) {
        .host => .{ .host = .{ .request = "{\"changes\":[]}", .options = .{ .max_file_bytes = base_cap, .filename_index = true } } },
        .walk => .{ .walk = .{ .caps = .{ .filename_index = true } } },
    };
}

fn damageSection(fx: *Fixture, section: Section, damage: Damage, path: Path) !void {
    const a = fx.arena();
    const file = try sectionFile(fx, fx.out, section);
    const bytes = try fx.out.readFileAlloc(io, file, a, .unlimited);
    switch (damage) {
        .absent => try fx.out.deleteFile(io, file),
        .cut => try fx.out.writeFile(io, .{ .sub_path = file, .data = bytes[0 .. bytes.len - 1] }),
        .grown => try fx.out.writeFile(io, .{ .sub_path = file, .data = try std.mem.concat(a, u8, &.{ bytes, "\x00" }) }),
        .flip => {
            const changed = try a.dupe(u8, bytes);
            changed[changed.len / 2] ^= 0xff;
            try fx.out.writeFile(io, .{ .sub_path = file, .data = changed });
        },
        .swapped => {
            const other = try Fixture.init();
            defer other.deinit();
            try buildNames(other, path, true);
            const swapped = try other.out.readFileAlloc(io, try sectionFile(fx, other.out, section), a, .unlimited);
            // A whole section of another index, the same length, a checksum of its own.
            try std.testing.expectEqual(bytes.len, swapped.len);
            try std.testing.expect(!std.mem.eql(u8, bytes, swapped));
            try fx.out.writeFile(io, .{ .sub_path = file, .data = swapped });
        },
    }
}

fn namesCase(section: Section, damage: Damage, path: Path) !void {
    namesCaseInner(section, damage, path) catch |err| {
        std.debug.print("S6-T57 case {s} {s} {s} failed: {s}\n", .{ @tagName(path), @tagName(section), @tagName(damage), @errorName(err) });
        return err;
    };
}

fn namesCaseInner(section: Section, damage: Damage, path: Path) !void {
    const fx = try Fixture.init();
    defer fx.deinit();
    try buildNames(fx, path, false);
    try fx.copyOut();
    const act = namesAct(path);
    const reference = try run(fx, fx.clone, act, true);
    try std.testing.expect(!reference.kept);
    try damageSection(fx, section, damage, path);
    const result = try run(fx, fx.out, act, false);
    try std.testing.expect(!result.kept);
    try std.testing.expectEqual(@as(u64, 1) + 1, result.generation);
    try std.testing.expectEqual(reference.generation, result.generation);
    try expectSameGeneration(fx, fx.out, fx.clone, result.generation);
}

/// Every file the generation `number` is made of (the names that carry it, `MANIFEST` and the pointer) is
/// the same file in the two folders. The older generations' files are not compared: the damaged folder
/// still holds its damaged one.
fn expectSameGeneration(fx: *Fixture, x: std.Io.Dir, y: std.Io.Dir, number: u64) !void {
    const a = fx.arena();
    var count: usize = 0;
    var it = x.iterate();
    while (try it.next(io)) |entry| {
        if (entry.kind != .file) continue;
        const wanted = std.mem.eql(u8, entry.name, "MANIFEST") or std.mem.eql(u8, entry.name, "INDEX-STATE.json") or try carriesNumber(a, entry.name, number);
        if (!wanted) continue;
        count += 1;
        try std.testing.expectEqualSlices(u8, try x.readFileAlloc(io, entry.name, a, .unlimited), try y.readFileAlloc(io, entry.name, a, .unlimited));
    }
    var other: usize = 0;
    var at_y = y.iterate();
    while (try at_y.next(io)) |entry| {
        if (entry.kind == .file and (std.mem.eql(u8, entry.name, "MANIFEST") or std.mem.eql(u8, entry.name, "INDEX-STATE.json") or try carriesNumber(a, entry.name, number))) other += 1;
    }
    try std.testing.expectEqual(count, other);
    // The generation holds its profile, source, state, documents, lexical and both file-name sections.
    try std.testing.expect(count >= 9);
}

test "S6-T57 FR-58: a damaged or absent file-name section is mended by an update that changes nothing, byte for byte as a fresh build writes it" {
    inline for (.{ Path.host, Path.walk }) |path| {
        inline for (.{ Section.catalog, Section.lexical }) |section| {
            inline for (.{ Damage.flip, Damage.cut, Damage.grown, Damage.absent, Damage.swapped }) |damage| {
                try namesCase(section, damage, path);
            }
        }
    }
}

test "S6-T57 FR-58: with both file-name sections whole the generation is kept on the same inputs, and a reader answers the same" {
    inline for (.{ Path.host, Path.walk }) |path| {
        const fx = try Fixture.init();
        defer fx.deinit();
        try buildNames(fx, path, false);
        try check(fx, "the file-name sections whole", null, namesAct(path), .kept);
    }
}

test "S6-T57 FR-58: a damaged file-name section that is kept today is one a later change would have mended; the write after a mend leaves the next update kept" {
    // The mend publishes once; the update after it, on the same inputs, is kept again.
    const fx = try Fixture.init();
    defer fx.deinit();
    try buildNames(fx, .host, false);
    try damageSection(fx, .catalog, .flip, .host);
    const act = namesAct(.host);
    const first = try run(fx, fx.out, act, false);
    try std.testing.expect(!first.kept);
    const second = try run(fx, fx.out, act, false);
    try std.testing.expect(second.kept);
    try std.testing.expectEqual(first.generation, second.generation);
}

test "S6-T59 (S6-T57 review R1): a file-name section grown by megabytes is refused by its size (the catalog: never read whole); the update still publishes the generation the write makes" {
    const grown_by: usize = 8 * 1024 * 1024;
    inline for (.{ Section.catalog, Section.lexical }) |section| {
        const fx = try Fixture.init();
        defer fx.deinit();
        try buildNames(fx, .host, false);
        try fx.copyOut();
        const act = namesAct(.host);
        const reference = try run(fx, fx.clone, act, true);
        const file = try sectionFile(fx, fx.out, section);
        const bytes = try fx.out.readFileAlloc(io, file, fx.arena(), .unlimited);
        const longer = try fx.arena().alloc(u8, bytes.len + grown_by);
        @memcpy(longer[0..bytes.len], bytes);
        @memset(longer[bytes.len..], 0);
        try fx.out.writeFile(io, .{ .sub_path = file, .data = longer });
        // The update runs over an allocator that records the largest single block it is asked for.
        var watch: release.Counting = .{ .backing = std.testing.allocator };
        var scratch = std.heap.ArenaAllocator.init(watch.allocator());
        defer scratch.deinit();
        const outcome = try apply.applyChanges(scratch.allocator(), io, fx.out, act.host.request, act.host.options);
        const generation = switch (outcome) {
            .ok => |r| blk: {
                try std.testing.expect(!r.kept);
                break :blk r.generation;
            },
            .failed => return error.Refused,
        };
        try std.testing.expectEqual(reference.generation, generation);
        // The catalog is the one file the write never reads (it encodes it again); a grown word
        // section is read whole by the write itself (`carryLexical`), so only its result is compared.
        if (section == .catalog) try std.testing.expect(watch.max_len < grown_by / 2);
        try expectSameGeneration(fx, fx.out, fx.clone, generation);
    }
}
