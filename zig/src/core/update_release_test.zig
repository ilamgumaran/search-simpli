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

const io = std.testing.io;

/// An allocator over the testing allocator that counts what is live, poisons what is freed
/// and fails the allocation numbered `fail_at` (counted from zero over the calls to `alloc`).
pub const Counting = struct {
    backing: std.mem.Allocator,
    live_allocs: usize = 0,
    live_bytes: usize = 0,
    calls: usize = 0,
    fail_at: usize = std.math.maxInt(usize),

    pub fn allocator(self: *Counting) std.mem.Allocator {
        return .{ .ptr = self, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }

    fn alloc(ctx: *anyopaque, len: usize, alignment: std.mem.Alignment, ret_addr: usize) ?[*]u8 {
        const self: *Counting = @ptrCast(@alignCast(ctx));
        const call = self.calls;
        self.calls += 1;
        if (call == self.fail_at) return null;
        const pointer = self.backing.rawAlloc(len, alignment, ret_addr) orelse return null;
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
        try std.testing.expect(!profile_mapped_at_publish);
        try std.testing.expect(!isMapped(range));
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

var held: Counting = undefined;
var held_after_changes: usize = 0;

fn heldAtChanges() void {
    held_after_changes = held.live_bytes;
}

const Case = enum { local_files, local_one_changed, host_bytes, local_root_retains_nothing };

const file_count = 12;

fn fileText(arena: std.mem.Allocator, index: usize) ![]const u8 {
    var text = std.ArrayList(u8).empty;
    try text.print(arena, "# File {d}\n\n", .{index});
    var line: usize = 0;
    while (text.items.len < 5000 + index * 37) : (line += 1)
        try text.print(arena, "harbour lantern {d} entry {d} of the tide table for file {d}\n", .{ line, line * 7, index });
    return text.items;
}

/// One first write and one update that names every file again with the same bytes; what the
/// update holds after its change loop, the files it wrote, and the bytes of the texts.
fn runCase(arena: std.mem.Allocator, case: Case, keep: bool) !struct { live: usize, listing: []const u8, text_bytes: usize } {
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
    // The update names every file again; in `local_one_changed` the first one has new text.
    var second = std.ArrayList([]const u8).empty;
    var unchanged_bytes: usize = 0;
    for (0..file_count) |i| {
        if (case == .local_one_changed and i == 0) {
            texts[0] = try std.mem.concat(arena, u8, &.{ texts[0], "one more line, so this file is not the unchanged kind\n" });
            try tmp.dir.writeFile(io, .{ .sub_path = try std.fmt.allocPrint(arena, "desk/{s}", .{names[0]}), .data = texts[0] });
        } else unchanged_bytes += texts[i].len;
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
    const report = try mapping.okReport(try apply.applyChanges(held.allocator(), io, out, second_request, options));
    const changed: usize = if (case == .local_one_changed) 1 else 0;
    try std.testing.expectEqual(@as(usize, file_count - changed), report.unchanged);
    try std.testing.expectEqual(changed, report.changed);
    return .{ .live = held_after_changes, .listing = try mapping.listing(arena, out), .text_bytes = unchanged_bytes };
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
    const released = try runCase(arena, case, false);
    const kept = try runCase(arena, case, true);
    // The two write the same files: the release changes memory, never a byte.
    try std.testing.expectEqualStrings(kept.listing, released.listing);
    try std.testing.expect(kept.live >= released.live);
    try std.testing.expect(kept.text_bytes > 50_000);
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
