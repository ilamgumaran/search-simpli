//! S6-T52 (ruling 16): each release an update makes earlier than the end of its call
//! fails a test when it is removed. The tests count what is still held at a named point
//! of the write; none reads a clock or samples a footprint.
//!
//! E2 (ruling 14). The three work tables (`files`, `initial`, `order`) live in an
//! allocator of their own. `initial` is released after the counts, before the build
//! (`test_after_changes`); all three are released when the profile inputs have been
//! copied out of them, before the publish (`test_before_publish`); and on every way out,
//! an error return from the load of the previous generation included.
const std = @import("std");
const apply = @import("apply.zig");
const engine = @import("engine.zig");
const mapping = @import("write_mapping_test.zig");
const scope = @import("scope.zig");
const checksum = @import("checksum.zig");
const profile_section = @import("profile_section.zig");
const snapshot_open = @import("snapshot_open.zig");

const io = std.testing.io;

/// An allocator over the testing allocator that counts what is live, poisons what is freed
/// and fails the allocation numbered `fail_at` (counted from zero over the calls to `alloc`).
pub const Counting = struct {
    backing: std.mem.Allocator,
    live_allocs: usize = 0,
    live_bytes: usize = 0,
    /// S6-T59: the largest single allocation asked so far.
    max_len: usize = 0,
    calls: usize = 0,
    fail_at: usize = std.math.maxInt(usize),
    /// S6-T53 (V1): when an allocation of exactly `trigger_len` bytes is asked (once), `on_trigger` runs
    /// first, on the caller's own thread, so a test can change a file between a read's `stat` and its
    /// buffer, with no race.
    trigger_len: usize = 0,
    on_trigger: ?*const fn () void = null,
    triggered: usize = 0,

    pub fn allocator(self: *Counting) std.mem.Allocator {
        return .{ .ptr = self, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }

    fn alloc(ctx: *anyopaque, len: usize, alignment: std.mem.Alignment, ret_addr: usize) ?[*]u8 {
        const self: *Counting = @ptrCast(@alignCast(ctx));
        const call = self.calls;
        self.calls += 1;
        if (call == self.fail_at) return null;
        if (len == self.trigger_len and self.triggered == 0) if (self.on_trigger) |fire| {
            self.triggered += 1;
            fire();
        };
        const pointer = self.backing.rawAlloc(len, alignment, ret_addr) orelse return null;
        if (len > self.max_len) self.max_len = len;
        self.live_allocs += 1;
        self.live_bytes += len;
        return pointer;
    }

    // Growth always moves (alloc, copy, free), so every block is counted once.
    fn resize(_: *anyopaque, _: []u8, _: std.mem.Alignment, _: usize, _: usize) bool {
        return false;
    }

    fn remap(_: *anyopaque, _: []u8, _: std.mem.Alignment, _: usize, _: usize) ?[*]u8 {
        return null;
    }

    fn free(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, ret_addr: usize) void {
        const self: *Counting = @ptrCast(@alignCast(ctx));
        self.live_allocs -= 1;
        self.live_bytes -= memory.len;
        @memset(memory, 0xAA);
        self.backing.rawFree(memory, alignment, ret_addr);
    }
};

var tables: Counting = undefined;
var changes_allocs: usize = 0;
var changes_calls: usize = 0;
var publish_allocs: usize = 0;
var publish_bytes: usize = 0;
var publish_calls: usize = 0;

fn atChanges() void {
    changes_calls += 1;
    changes_allocs = tables.live_allocs;
}

fn atPublish() void {
    publish_calls += 1;
    publish_allocs = tables.live_allocs;
    publish_bytes = tables.live_bytes;
}

fn reset() void {
    changes_allocs = 0;
    changes_calls = 0;
    publish_allocs = 0;
    publish_bytes = 0;
    publish_calls = 0;
}

fn install() void {
    apply.test_tables_allocator = tables.allocator();
    apply.test_after_changes = atChanges;
    apply.test_before_publish = atPublish;
}

fn uninstall() void {
    apply.test_tables_allocator = null;
    apply.test_after_changes = null;
    apply.test_before_publish = null;
}

test "S6-T52 ruling 16 (E2): `initial` is released before the build and the three tables before the publish" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    tables = .{ .backing = std.testing.allocator };
    install();
    defer uninstall();
    const all = try mapping.requests(arena);
    for (all, 0..) |one, step| {
        reset();
        _ = try mapping.okReport(try apply.applyChanges(arena, io, out, one, .{}));
        try std.testing.expectEqual(@as(usize, 1), changes_calls);
        try std.testing.expectEqual(@as(usize, 1), publish_calls);
        // Before the build: `files` and `order` are held, `initial` is not (the first write
        // has no previous generation, so no `initial` and no `order` to hold).
        if (step > 0) try std.testing.expectEqual(@as(usize, 2), changes_allocs);
        // Before the publish: none of the three.
        try std.testing.expectEqual(@as(usize, 0), publish_allocs);
        try std.testing.expectEqual(@as(usize, 0), publish_bytes);
        try std.testing.expectEqual(@as(usize, 0), tables.live_allocs);
    }
}

test "S6-T52 ruling 14 (E2): an allocation of the tables that fails part-way through the load of the previous generation leaves nothing held" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    var first_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer first_state.deinit();
    const all = try mapping.requests(first_state.allocator());
    // The first write builds the index (tables of the default allocator).
    _ = try mapping.okReport(try apply.applyChanges(first_state.allocator(), io, out, all[0], .{}));
    var failed: usize = 0;
    var succeeded = false;
    var at: usize = 0;
    // The second request is an update: its tables are made by the load of the previous
    // generation (`ensureTotalCapacity` of `files`, `initial` and `order`, in turn) and grown
    // by the change loop. The allocation numbered `at` fails, for each `at` until none does.
    while (!succeeded and at < 64) : (at += 1) {
        var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena_state.deinit();
        tables = .{ .backing = std.testing.allocator, .fail_at = at };
        install();
        defer uninstall();
        reset();
        if (apply.applyChanges(arena_state.allocator(), io, out, all[1], .{})) |outcome| {
            switch (outcome) {
                .ok => succeeded = true,
                .failed => failed += 1,
            }
        } else |_| failed += 1;
        // Whatever way out the write took, nothing of the tables is held.
        try std.testing.expectEqual(@as(usize, 0), tables.live_allocs);
        try std.testing.expectEqual(@as(usize, 0), tables.live_bytes);
        if (!succeeded) try std.testing.expectEqual(@as(usize, 0), publish_calls);
    }
    try std.testing.expect(succeeded);
    // At least the three allocations of the load itself failed in turn.
    try std.testing.expect(failed >= 3);
}

// E3 (ruling 15). The previous generation's profile section is mapped, not read: its range is
// made by `loadProfileSection` through `mapOrRead`, is as long as the file, and is unmapped when
// `buildGeneration` has returned, before the publish whose prune unlinks the file it maps.

fn isMapped(bytes: engine.MappedBytes) bool {
    const result = std.posix.system.msync(bytes.ptr, bytes.len, std.posix.MSF.ASYNC);
    return std.posix.errno(result) == .SUCCESS;
}

var profile_mapped_at_publish = false;

fn profileAtPublish() void {
    const range = apply.test_write_ranges[4];
    profile_mapped_at_publish = range.len != 0 and isMapped(range);
}

test "S6-T52 ruling 15 (E3): the previous profile section is mapped whole, not read, and is unmapped before the publish removes its file" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    apply.test_before_publish = profileAtPublish;
    defer apply.test_before_publish = null;
    const all = try mapping.requests(arena);
    for (all, 0..) |one, step| {
        profile_mapped_at_publish = true;
        // `keep_generations` 1: the publish unlinks the previous generation's files.
        _ = try mapping.okReport(try apply.applyChanges(arena, io, out, one, .{ .keep_generations = 1 }));
        if (step == 0) {
            // No previous generation: nothing is mapped.
            try std.testing.expectEqual(@as(usize, 0), apply.test_write_ranges[4].len);
            continue;
        }
        // The range the write made is the whole previous profile file (generation `step`).
        var name_buffer: [32]u8 = undefined;
        const name = try std.fmt.bufPrint(&name_buffer, "profile-{d}.hybprf", .{step});
        try std.testing.expectError(error.FileNotFound, out.statFile(io, name, .{}));
        const range = apply.test_write_ranges[4];
        try std.testing.expect(range.len != 0);
        // Unmapped: asked in the hook, right after the release and before the publish
        // (`profileAtPublish`). Not asked again here (S6-T73): the publish allocates after the
        // release, so a later mapping may have been given the address.
        try std.testing.expect(!profile_mapped_at_publish);
    }
}

test "S6-T52 ruling 15 (E3): where the profile section cannot be mapped it is read, and the files are the same" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var listings: [2][]const u8 = undefined;
    for ([_]bool{ false, true }) |refuse| {
        var tmp = std.testing.tmpDir(.{ .iterate = true });
        defer tmp.cleanup();
        try tmp.dir.createDir(io, "out", .default_dir);
        var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
        defer out.close(io);
        apply.test_refuse_write_map = .{ false, false, false, false, refuse };
        defer apply.test_refuse_write_map = .{ false, false, false, false, false };
        const all = try mapping.requests(arena);
        for (all, 0..) |one, step| {
            _ = try mapping.okReport(try apply.applyChanges(arena, io, out, one, .{}));
            if (step > 0) try std.testing.expectEqual(!refuse, apply.test_write_ranges[4].len != 0);
        }
        listings[@intFromBool(refuse)] = try mapping.listing(arena, out);
    }
    try std.testing.expectEqualStrings(listings[0], listings[1]);
}

// E1 (ruling 13). The text of an unchanged file, read to hash it, is released at the hash when the
// previous source section's record agrees with it; with the engine's allocator counting, what the
// change loop still holds is told by the allocator, never by a clock. Each case is run twice, with
// the release and with `test_keep_unchanged_text` (today's path, the text kept to the build): the
// two write the same files, and what they hold after the change loop differs by exactly the text
// of the files the release applies to, or by nothing where the text is kept.
//
// S6-T53 (S6-T52's ruling 29) adds, each with the plant it was shown to catch (the Report of
// S6-T53 lists them): R1 (a damaged previous profile), R2a (a real arena, walked files), R2b (the
// tables' allocator when no test names one), R4 (a root that retains no source, a file not named),
// V1 (a file that shrinks between its size and its read) and V2 (the kept cases one by one).

var held: Counting = undefined;
var held_after_changes: usize = 0;

fn heldAtChanges() void {
    held_after_changes = held.live_bytes;
}

const Case = enum {
    local_files,
    local_one_changed,
    host_bytes,
    local_root_retains_nothing,
    /// R1: the previous generation's profile section has one byte flipped before the update.
    local_profile_damaged,
    /// V2: the first file is moved in the batch and named again at its new path.
    local_moved,
    /// V2: the update writes no profile section.
    local_profile_off,
};

const file_count = 12;

fn fileText(arena: std.mem.Allocator, index: usize) ![]const u8 {
    var text = std.ArrayList(u8).empty;
    try text.print(arena, "# File {d}\n\n", .{index});
    var line: usize = 0;
    while (text.items.len < 5000 + index * 37) : (line += 1)
        try text.print(arena, "harbour lantern {d} entry {d} of the tide table for file {d}\n", .{ line, line * 7, index });
    return text.items;
}

const Held = struct { live: usize, listing: []const u8, text_bytes: usize, report: apply.Report };

/// One first write and one update that names every file again with the same bytes; what the
/// update holds after its change loop, the files it wrote, and the bytes of the texts.
/// `page_tables` names `std.heap.page_allocator` as the tables' allocator (what the product uses
/// when no test names one); false leaves it unnamed.
fn runCase(arena: std.mem.Allocator, case: Case, keep: bool, page_tables: bool) !Held {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    try tmp.dir.createDir(io, "desk", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    const base = try tmp.dir.realPathFileAlloc(io, ".", arena);
    const desk = try std.fmt.allocPrint(arena, "{s}/desk", .{base});
    const retain = if (case == .local_root_retains_nothing) ",\"retain_source\":false" else ",\"retain_source\":true";
    const roots = try std.fmt.allocPrint(arena, "[{{\"root_id\":\"desk\",\"label\":\"Desk\",\"kind\":\"local\",\"path\":\"{s}\"{s}}}]", .{ desk, retain });
    const declared = if (case == .host_bytes) mapping.roots else roots;
    const options = apply.Options{ .allow_file_reads = true };
    var update_options = options;
    if (case == .local_profile_off) update_options.profile = false;
    var first = std.ArrayList([]const u8).empty;
    var texts: [file_count][]const u8 = undefined;
    var names: [file_count][]const u8 = undefined;
    for (0..file_count) |i| {
        texts[i] = try fileText(arena, i);
        names[i] = try std.fmt.allocPrint(arena, "f{d:0>2}.md", .{i});
        if (case == .host_bytes) {
            try first.append(arena, try mapping.change(arena, "add", names[i], texts[i]));
        } else {
            try tmp.dir.writeFile(io, .{ .sub_path = try std.fmt.allocPrint(arena, "desk/{s}", .{names[i]}), .data = texts[i] });
            try first.append(arena, try fileChange(arena, "add", desk, names[i], texts[i]));
        }
    }
    const first_request = try std.fmt.allocPrint(arena, "{{\"roots\":{s},\"changes\":[{s}]}}", .{ declared, try std.mem.join(arena, ",", first.items) });
    _ = try mapping.okReport(try apply.applyChanges(arena, io, out, first_request, options));
    if (case == .local_profile_damaged) {
        // One byte in the middle of generation 1's profile section: its checksum no longer holds,
        // so the update cannot take a file's profile record from it and builds it from the source.
        const bytes = try out.readFileAlloc(io, "profile-1.hybprf", arena, .unlimited);
        bytes[bytes.len / 2] ^= 0x5A;
        try out.writeFile(io, .{ .sub_path = "profile-1.hybprf", .data = bytes });
    }
    // The update names every file again; in `local_one_changed` the first one has new text.
    var second = std.ArrayList([]const u8).empty;
    var unchanged_bytes: usize = 0;
    for (0..file_count) |i| {
        if (case == .local_one_changed and i == 0) {
            texts[0] = try std.mem.concat(arena, u8, &.{ texts[0], "one more line, so this file is not the unchanged kind\n" });
            try tmp.dir.writeFile(io, .{ .sub_path = try std.fmt.allocPrint(arena, "desk/{s}", .{names[0]}), .data = texts[0] });
        } else if (!(case == .local_moved and i == 0)) unchanged_bytes += texts[i].len;
        if (case == .local_moved and i == 0) {
            // The file goes to "m00.md" (its bytes are on the desk there) and is named again at its new path.
            try tmp.dir.writeFile(io, .{ .sub_path = "desk/m00.md", .data = texts[0] });
            try second.append(arena, "{\"op\":\"move\",\"root_id\":\"desk\",\"path\":\"m00.md\",\"moved_from\":\"f00.md\"}");
            try second.append(arena, try fileChange(arena, "change", desk, "m00.md", texts[0]));
            continue;
        }
        try second.append(arena, if (case == .host_bytes)
            try mapping.change(arena, "change", names[i], texts[i])
        else
            try fileChange(arena, "change", desk, names[i], texts[i]));
    }
    const second_request = try std.fmt.allocPrint(arena, "{{\"roots\":{s},\"changes\":[{s}]}}", .{ declared, try std.mem.join(arena, ",", second.items) });
    held = .{ .backing = arena };
    held_after_changes = 0;
    apply.test_keep_unchanged_text = keep;
    defer apply.test_keep_unchanged_text = false;
    apply.test_after_changes = heldAtChanges;
    defer apply.test_after_changes = null;
    if (page_tables) apply.test_tables_allocator = std.heap.page_allocator;
    defer apply.test_tables_allocator = null;
    const report = try mapping.okReport(try apply.applyChanges(held.allocator(), io, out, second_request, update_options));
    const changed: usize = if (case == .local_one_changed) 1 else 0;
    if (case != .local_moved) {
        try std.testing.expectEqual(@as(usize, file_count - changed), report.unchanged);
        try std.testing.expectEqual(changed, report.changed);
    }
    return .{ .live = held_after_changes, .listing = try mapping.listing(arena, out), .text_bytes = unchanged_bytes, .report = report };
}

fn fileChange(arena: std.mem.Allocator, op: []const u8, desk: []const u8, name: []const u8, text: []const u8) ![]const u8 {
    var digest: [32]u8 = undefined;
    std.crypto.hash.sha2.Sha256.hash(text, &digest, .{});
    return std.fmt.allocPrint(arena, "{{\"op\":\"{s}\",\"root_id\":\"desk\",\"path\":\"{s}\",\"file\":\"{s}/{s}\",\"sha256\":\"{x}\"}}", .{ op, name, desk, name, digest });
}

fn heldDifference(case: Case) !struct { difference: usize, text_bytes: usize } {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const released = try runCase(arena, case, false, false);
    const kept = try runCase(arena, case, true, false);
    // The two write the same files: the release changes memory, never a byte.
    try std.testing.expectEqualStrings(kept.listing, released.listing);
    try std.testing.expect(kept.live >= released.live);
    try std.testing.expect(kept.text_bytes > 50_000 or case == .local_profile_off);
    return .{ .difference = kept.live - released.live, .text_bytes = kept.text_bytes };
}

test "S6-T52 ruling 16 (E1): an unchanged file's text, read to hash it, is released at the hash: the change loop holds none of it" {
    // The twelve texts are all freed: the update holds exactly their bytes less than the path that keeps them.
    const held_difference = try heldDifference(.local_files);
    try std.testing.expectEqual(held_difference.text_bytes, held_difference.difference);
    // A file that changed is not released: its text is the chunker's; only the eleven unchanged ones are.
    const one_changed = try heldDifference(.local_one_changed);
    try std.testing.expectEqual(one_changed.text_bytes, one_changed.difference);
}

test "S6-T52 ruling 13 (E1): the text is kept where the host's bytes, or a root that retains no source, give nothing to compare it with" {
    try std.testing.expectEqual(@as(usize, 0), (try heldDifference(.host_bytes)).difference);
    try std.testing.expectEqual(@as(usize, 0), (try heldDifference(.local_root_retains_nothing)).difference);
}

test "S6-T53 R1 (E1): a text read after its release shows: the same update over a damaged previous profile writes the same files with and without the release" {
    // The previous profile section is unreadable, so each unchanged file's profile record is built from
    // the previous source section (the rebuild path), where a text freed and still read would be poisoned
    // (Debug) or stale (release builds). The listing compared inside `heldDifference` holds every byte.
    const damaged = try heldDifference(.local_profile_damaged);
    try std.testing.expectEqual(damaged.text_bytes, damaged.difference);
}

test "S6-T53 V2 (E1): the host's bytes are never released: the update that names bytes holds what the update that keeps the text holds, each file one by one" {
    const host = try heldDifference(.host_bytes);
    try std.testing.expectEqual(@as(usize, 0), host.difference);
}

test "S6-T53 V2 (E1): a moved file's text is kept, the eleven others are released" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const moved = try heldDifference(.local_moved);
    // `text_bytes` is the eleven files that are not the moved one.
    try std.testing.expectEqual(moved.text_bytes, moved.difference);
    const first_text = try fileText(arena, 0);
    try std.testing.expect(first_text.len > 4000);
    // The batch did move the file: one moved, none lost.
    const report = (try runCase(arena, .local_moved, false, false)).report;
    try std.testing.expectEqual(@as(usize, 1), report.moved);
    try std.testing.expectEqual(@as(usize, 0), report.removed);
}

test "S6-T53 V2 (E1): where the update writes no profile section no text is released" {
    const off = try heldDifference(.local_profile_off);
    try std.testing.expectEqual(@as(usize, 0), off.difference);
    // The control: with the profile on, the same files release every text.
    try std.testing.expect((try heldDifference(.local_files)).difference > 50_000);
}

// R2b. `Work.tables` is the page allocator unless a test names one. `Work` and `tablesAllocator` are
// private, so the check is made through what the call's own allocator holds: two updates of the same
// index, one with `test_tables_allocator` unnamed and one naming `std.heap.page_allocator`, hold the
// same bytes in the call's allocator at the end of the change loop. Tables on the call's allocator (P4)
// would make the unnamed run hold them too.
test "S6-T53 R2b (E2): with no test naming an allocator the tables are not the call's allocator's: they hold nothing of it at the end of the change loop" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const unnamed = try runCase(arena, .local_files, false, false);
    const page = try runCase(arena, .local_files, false, true);
    try std.testing.expectEqualStrings(unnamed.listing, page.listing);
    try std.testing.expect(page.live > 0);
    try std.testing.expectEqual(page.live, unnamed.live);
}

// R2a. The same release over a real `std.heap.ArenaAllocator` as the call's allocator and walked files
// (`.walk` content, as `searchd index` reads them): the arena frees only its last block, so the text must
// be the last allocation when it is freed; what the arena holds (`queryCapacity`, its nodes) after the
// change loop is told against the run that keeps the texts, and the difference is about the texts' bytes.

/// The lines of a listing that name the sections whose bytes do not depend on when the files were
/// written (a walked file's modification time is in the state, the profile and the manifest).
fn sectionLines(allocator: std.mem.Allocator, listing: []const u8) ![]const u8 {
    var out = std.ArrayList(u8).empty;
    var lines = std.mem.splitScalar(u8, listing, '\n');
    while (lines.next()) |line| {
        if (std.mem.startsWith(u8, line, "documents-") or std.mem.startsWith(u8, line, "lexical-") or std.mem.startsWith(u8, line, "source-")) {
            try out.appendSlice(allocator, line);
            try out.append(allocator, '\n');
        }
    }
    return out.items;
}

const walked_files = 24;
const walked_text_bytes = 40_000;

fn walkedName(arena: std.mem.Allocator, index: usize) ![]const u8 {
    return std.fmt.allocPrint(arena, "w{d:0>3}.md", .{index});
}

fn walkedText(arena: std.mem.Allocator, index: usize) ![]const u8 {
    var text = std.ArrayList(u8).empty;
    try text.print(arena, "# Walked {d}\n\n", .{index});
    var line: usize = 0;
    while (text.items.len < walked_text_bytes + index * 11) : (line += 1)
        try text.print(arena, "anchor buoy {d} course {d} of the chart for walked file {d}\n", .{ line, line * 3, index });
    return text.items;
}

fn walkedBatch(arena: std.mem.Allocator, desk: std.Io.Dir, names: []const []const u8) !apply.Batch {
    const changes = try arena.alloc(apply.Change, names.len);
    for (names, changes) |name, *change| {
        change.* = .{ .op = .change, .root_id = scope.legacy_root_id, .path = name, .content = .{ .walk = .{ .dir = desk, .sub_path = name } } };
    }
    const declared = try arena.create([1]apply.RootDecl);
    declared.* = .{.{ .root_id = scope.legacy_root_id, .label = "folder", .kind = "local", .retain_source = true }};
    return .{ .roots = declared, .changes = changes };
}

var probed_arena: *std.heap.ArenaAllocator = undefined;
var probed_capacity: usize = 0;

fn probeArena() void {
    probed_capacity = probed_arena.queryCapacity();
}

fn walkedCapacity(parent: std.mem.Allocator, keep: bool) !struct { capacity: usize, listing: []const u8, text_bytes: usize } {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    try tmp.dir.createDir(io, "desk", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    var desk = try tmp.dir.openDir(io, "desk", .{});
    defer desk.close(io);
    var names: [walked_files][]const u8 = undefined;
    var text_bytes: usize = 0;
    for (&names, 0..) |*name, i| {
        name.* = try walkedName(parent, i);
        const text = try walkedText(parent, i);
        text_bytes += text.len;
        try desk.writeFile(io, .{ .sub_path = name.*, .data = text });
    }
    const batch = try walkedBatch(parent, desk, &names);
    _ = try mapping.okReport(try apply.applyBatch(parent, io, out, batch, .{}));
    // The update: every file read again, none changed. Its allocator is a real arena.
    var measured = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer measured.deinit();
    probed_arena = &measured;
    probed_capacity = 0;
    apply.test_keep_unchanged_text = keep;
    defer apply.test_keep_unchanged_text = false;
    apply.test_after_changes = probeArena;
    defer apply.test_after_changes = null;
    const report = try mapping.okReport(try apply.applyBatch(measured.allocator(), io, out, batch, .{}));
    try std.testing.expectEqual(@as(usize, walked_files), report.unchanged);
    return .{ .capacity = probed_capacity, .listing = try mapping.listing(parent, out), .text_bytes = text_bytes };
}

test "S6-T53 R2a (E1): through a real arena, walked files' texts are given back at the hash: the arena holds less after the change loop by about the texts' bytes" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const parent = arena_state.allocator();
    const released = try walkedCapacity(parent, false);
    const kept = try walkedCapacity(parent, true);
    try std.testing.expectEqualStrings(try sectionLines(parent, kept.listing), try sectionLines(parent, released.listing));
    try std.testing.expect(kept.text_bytes > 900_000);
    try std.testing.expect(kept.capacity > released.capacity);
    // About the texts' bytes: all of them less what the arena still holds for the one text being read
    // (and the rounding of its nodes), well under a third of them.
    const saved = kept.capacity - released.capacity;
    try std.testing.expect(saved + kept.text_bytes / 3 >= kept.text_bytes);
}

// R4. A root that retains no source has nothing to rebuild an unread file's profile record from, so an
// update that names one file takes every other file's record from the previous profile section; where
// that section cannot be mapped it must be read, not given up. The files are compared with the section
// mapped and with it refused.
test "S6-T53 R4 (E3): where the previous profile cannot be mapped and the root retains no source, it is read: a file not named keeps its profile record" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var listings: [2][]const u8 = undefined;
    for ([_]bool{ false, true }) |refuse| {
        var tmp = std.testing.tmpDir(.{ .iterate = true });
        defer tmp.cleanup();
        try tmp.dir.createDir(io, "out", .default_dir);
        try tmp.dir.createDir(io, "desk", .default_dir);
        var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
        defer out.close(io);
        const base = try tmp.dir.realPathFileAlloc(io, ".", arena);
        const desk = try std.fmt.allocPrint(arena, "{s}/desk", .{base});
        const declared = try std.fmt.allocPrint(arena, "[{{\"root_id\":\"desk\",\"label\":\"Desk\",\"kind\":\"local\",\"path\":\"{s}\",\"retain_source\":false}}]", .{desk});
        const options = apply.Options{ .allow_file_reads = true };
        var first = std.ArrayList([]const u8).empty;
        for (0..6) |i| {
            const name = try std.fmt.allocPrint(arena, "r{d}.md", .{i});
            const text = try fileText(arena, i);
            try tmp.dir.writeFile(io, .{ .sub_path = try std.fmt.allocPrint(arena, "desk/{s}", .{name}), .data = text });
            try first.append(arena, try fileChange(arena, "add", desk, name, text));
        }
        _ = try mapping.okReport(try apply.applyChanges(arena, io, out, try std.fmt.allocPrint(arena, "{{\"roots\":{s},\"changes\":[{s}]}}", .{ declared, try std.mem.join(arena, ",", first.items) }), options));
        // The update names one file, with new text; the other five are not named.
        const changed = try std.mem.concat(arena, u8, &.{ try fileText(arena, 0), "a new last line for the one named file\n" });
        try tmp.dir.writeFile(io, .{ .sub_path = "desk/r0.md", .data = changed });
        const second = try fileChange(arena, "change", desk, "r0.md", changed);
        apply.test_refuse_write_map = .{ false, false, false, false, refuse };
        defer apply.test_refuse_write_map = .{ false, false, false, false, false };
        const report = try mapping.okReport(try apply.applyChanges(arena, io, out, try std.fmt.allocPrint(arena, "{{\"roots\":{s},\"changes\":[{s}]}}", .{ declared, second }), options));
        try std.testing.expectEqual(@as(usize, 1), report.changed);
        try std.testing.expectEqual(!refuse, apply.test_write_ranges[4].len != 0);
        listings[@intFromBool(refuse)] = try mapping.listing(arena, out);
    }
    try std.testing.expectEqualStrings(listings[0], listings[1]);
}

// V1. The guard `bytes.len != owned_length` (a text is freed only when it is the whole buffer the engine
// allocated) is reached only by a walked file that is shorter when read than when its size was taken,
// and whose short text is exactly what the previous generation holds. The file is made so with no race:
// the call's own allocator rewrites it when the read asks for its buffer (after the size was taken, before
// the read). Without the guard the release frees `bytes[0..owned_length]`, longer than the text read.

const shrink_short = 3000;
const shrink_long = shrink_short + 777;

var shrink_desk: std.Io.Dir = undefined;
var shrink_short_text: []const u8 = "";

fn shrinkTheFile() void {
    shrink_desk.writeFile(io, .{ .sub_path = "s.md", .data = shrink_short_text }) catch @panic("the test could not rewrite its file");
}

fn shrunkRun(parent: std.mem.Allocator, keep: bool) !struct { live: usize, listing: []const u8, others: usize, triggered: usize } {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    try tmp.dir.createDir(io, "desk", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    var desk = try tmp.dir.openDir(io, "desk", .{});
    defer desk.close(io);
    var names = std.ArrayList([]const u8).empty;
    var others: usize = 0;
    for (0..6) |i| {
        const name = try std.fmt.allocPrint(parent, "o{d}.md", .{i});
        const text = try fileText(parent, i);
        others += text.len;
        try desk.writeFile(io, .{ .sub_path = name, .data = text });
        try names.append(parent, name);
    }
    // "s.md" sorts after "o*.md". Its first text is `shrink_short` bytes.
    var short = std.ArrayList(u8).empty;
    var line: usize = 0;
    while (short.items.len + 60 < shrink_short) : (line += 1) try short.print(parent, "a short text, line {d}, that the previous generation holds\n", .{line});
    try short.appendNTimes(parent, 'x', shrink_short - short.items.len - 1);
    try short.append(parent, '\n');
    shrink_short_text = short.items;
    try std.testing.expectEqual(@as(usize, shrink_short), shrink_short_text.len);
    try desk.writeFile(io, .{ .sub_path = "s.md", .data = shrink_short_text });
    try names.append(parent, "s.md");
    const batch = try walkedBatch(parent, desk, names.items);
    _ = try mapping.okReport(try apply.applyBatch(parent, io, out, batch, .{}));
    // Now the file is longer when the update takes its size ...
    const long = try std.mem.concat(parent, u8, &.{ shrink_short_text, try parent.dupe(u8, &[_]u8{'y'} ** (shrink_long - shrink_short - 1)), "\n" });
    try std.testing.expectEqual(@as(usize, shrink_long), long.len);
    try desk.writeFile(io, .{ .sub_path = "s.md", .data = long });
    // ... and is the previous text again when the read asks for its buffer.
    shrink_desk = desk;
    held = .{ .backing = parent, .trigger_len = shrink_long, .on_trigger = shrinkTheFile };
    held_after_changes = 0;
    apply.test_keep_unchanged_text = keep;
    defer apply.test_keep_unchanged_text = false;
    apply.test_after_changes = heldAtChanges;
    defer apply.test_after_changes = null;
    const report = try mapping.okReport(try apply.applyBatch(held.allocator(), io, out, batch, .{}));
    try std.testing.expectEqual(@as(usize, 7), report.unchanged);
    return .{ .live = held_after_changes, .listing = try mapping.listing(parent, out), .others = others, .triggered = held.triggered };
}

test "S6-T53 V1 (E1): a walked file that is shorter when read than when sized is kept, not freed as a whole buffer" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const parent = arena_state.allocator();
    const released = try shrunkRun(parent, false);
    const kept = try shrunkRun(parent, true);
    try std.testing.expectEqual(@as(usize, 1), released.triggered);
    try std.testing.expectEqual(@as(usize, 1), kept.triggered);
    try std.testing.expectEqualStrings(try sectionLines(parent, kept.listing), try sectionLines(parent, released.listing));
    // The six whole texts are released; the short one is kept.
    try std.testing.expectEqual(released.others, kept.live - released.live);
}

// S6-T53 ruling 12: the read-ahead hint (`snapshot_open.adviseWillNeed`). Its effect is the system's and
// cannot be seen by a test, so the test hook counts its calls per site and section and can report every
// advice refused; each test fails when its call line is removed, and the refused run shows the result of
// the call is ignored.

fn adviceRun(arena: std.mem.Allocator, refused: bool) !struct { counts: [5][5]u32, listing: []const u8 } {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    snapshot_open.test_advice_refused = refused;
    defer snapshot_open.test_advice_refused = false;
    var counts: [5][5]u32 = undefined;
    const all = try mapping.requests(arena);
    for (all, 0..) |one, step| {
        snapshot_open.test_advice_calls = .{ .{ 0, 0, 0, 0, 0 }, .{ 0, 0, 0, 0, 0 } };
        _ = try mapping.okReport(try apply.applyChanges(arena, io, out, one, .{}));
        counts[step] = snapshot_open.test_advice_calls[@intFromEnum(snapshot_open.AdviceSite.update)];
        // S6-T53 ruling 20: what each call was handed is the whole mapped range and `WILLNEED`.
        if (step > 0) for (snapshot_open.test_advice_seen[@intFromEnum(snapshot_open.AdviceSite.update)], apply.test_write_ranges) |seen, range| {
            try std.testing.expect(range.len != 0);
            try std.testing.expectEqual(@intFromPtr(range.ptr), seen.address);
            try std.testing.expectEqual(range.len, seen.len);
            try std.testing.expectEqual(@as(u32, @intCast(std.posix.MADV.WILLNEED)), seen.advice);
        };
        // An update never advises as a handle does.
        for (snapshot_open.test_advice_calls[@intFromEnum(snapshot_open.AdviceSite.open)]) |n| try std.testing.expectEqual(@as(u32, 0), n);
    }
    return .{ .counts = counts, .listing = try mapping.listing(arena, out) };
}

test "S6-T53 ruling 12 (U): an update advises each of the five sections it maps of the previous generation, once, and the first write none" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const run = try adviceRun(arena_state.allocator(), false);
    try std.testing.expectEqual([5]u32{ 0, 0, 0, 0, 0 }, run.counts[0]);
    for (run.counts[1..]) |counts| try std.testing.expectEqual([5]u32{ 1, 1, 1, 1, 1 }, counts);
}

test "S6-T53 ruling 12 (U): with every advice refused the update succeeds and writes the same files" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const advised = try adviceRun(arena, false);
    const refused = try adviceRun(arena, true);
    // The refused run still reaches every call (the count is taken before the refusal) and writes the same bytes.
    try std.testing.expectEqual(advised.counts, refused.counts);
    try std.testing.expectEqualStrings(advised.listing, refused.listing);
}

test "S6-T53 ruling 20: a range of no length is not advised: no call, nothing recorded" {
    snapshot_open.test_advice_calls = .{ .{ 0, 0, 0, 0, 0 }, .{ 0, 0, 0, 0, 0 } };
    snapshot_open.test_advice_seen = snapshot_open.no_advice_seen;
    snapshot_open.adviseWillNeed(&.{}, .update, 2);
    snapshot_open.adviseWillNeed(&.{}, .open, 1);
    try std.testing.expectEqual([5]u32{ 0, 0, 0, 0, 0 }, snapshot_open.test_advice_calls[0]);
    try std.testing.expectEqual([5]u32{ 0, 0, 0, 0, 0 }, snapshot_open.test_advice_calls[1]);
    try std.testing.expectEqual(@as(usize, 0), snapshot_open.test_advice_seen[0][2].address);
    try std.testing.expectEqual(@as(usize, 0), snapshot_open.test_advice_seen[1][1].len);
}

// S6-T53 ruling 21 (the review's M8 and M9, checks of the previous profile's read that no test guarded):
// `loadProfileSection` accepts the file only if its length and its header's checksum are the ones the
// manifest binds. M9: a profile section that is whole and sealed, with a content of its own and the length the
// manifest binds, but a checksum the manifest does not bind, is not used: the update writes the files a clean one
// writes. M8, the length check on its own, cannot be shown by a test: `profile_section.open` then compares the
// header's body length with the file's, and a section that passes it with a length other than the bound one has
// another checksum than the bound one, so the length check is a second line behind the checksum check and
// `open`'s (the same position as the host's check of S6-T53 ruling 17).

fn tamperedProfileListing(arena: std.mem.Allocator, tamper: bool) ![]const u8 {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    const all = try mapping.requests(arena);
    for (all, 0..) |one, step| {
        if (tamper and step == 3) {
            var name_buffer: [32]u8 = undefined;
            const name = try std.fmt.bufPrint(&name_buffer, "profile-{d}.hybprf", .{step});
            const original = try out.readFileAlloc(io, name, arena, .unlimited);
            const bytes = try arena.dupe(u8, original);
            const flags = std.mem.readInt(u16, bytes[10..12], .little);
            var position = bytes.len;
            var found = false;
            while (position > profile_section.header_len) {
                position -= 1;
                @memcpy(bytes, original);
                bytes[position] ^= 0x01;
                const sealed = checksum.compute(checksum.kindOfFlags(flags), bytes[0..24], bytes[profile_section.header_len..]);
                std.mem.writeInt(u64, bytes[24..32], sealed, .little);
                // The same length, whole and sealed, and not the section the manifest binds.
                if (profile_section.open(arena, bytes)) |_| {
                    found = true;
                    break;
                } else |_| {}
            }
            try std.testing.expect(found);
            try out.writeFile(io, .{ .sub_path = name, .data = bytes });
        }
        // `keep_generations` 1: the tampered file is pruned, so only the carried content can differ.
        _ = try mapping.okReport(try apply.applyChanges(arena, io, out, one, .{ .keep_generations = 1 }));
    }
    return mapping.listing(arena, out);
}

test "S6-T53 ruling 21 (M9): a previous profile section that is whole and sealed but is not the one the manifest binds is not used: the files written are a clean update's" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const clean = try tamperedProfileListing(arena, false);
    const tampered = try tamperedProfileListing(arena, true);
    try std.testing.expectEqualStrings(clean, tampered);
}
