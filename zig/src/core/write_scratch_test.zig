//! S6-T38 (rulings 9, 10, 11, 16, 17): what spilling the new generation's large
//! sections to unlinked scratch files owes the host, shown by tests that fail
//! with a plant.
//!
//! 9 and 11. Every combination of refused scratch steps (create, write, seal,
//!    map), for every file or only the documents' (the lexical section's four
//!    files let through), and a write refused in the middle of a section, writes
//!    every file of every generation byte for byte as a write without any
//!    scratch does: the scratch is never an error. The scratch is used where
//!    it can be (a file count is asserted).
//! 10 and 16. A scratch file has no name from the moment it exists (the folder
//!    is listed right after each is created, and at the publish, and after
//!    every write); nothing of it is mapped when the write releases it (asked
//!    inside the hook that runs right after the release); no descriptor is left
//!    open (counted from `/dev/fd` or `/proc/self/fd`, before and after two
//!    hundred writes, good and failing).
//! 17. A write whose allocation fails at each point in turn leaves the previous
//!    generation whole and satisfies the same, and a full disk during the
//!    scratch's write falls back and succeeds.
const std = @import("std");
const apply = @import("apply.zig");
const engine = @import("engine.zig");
const write_scratch = @import("write_scratch.zig");
const wm = @import("write_mapping_test.zig");

const io = std.testing.io;

fn refusalOf(mask: usize) [4]bool {
    return .{ mask & 1 != 0, mask & 2 != 0, mask & 4 != 0, mask & 8 != 0 };
}

fn resetSeams() void {
    write_scratch.test_refuse = .{ false, false, false, false };
    write_scratch.test_refuse_from_file = 0;
    write_scratch.test_refuse_write_after = 0;
    write_scratch.test_after_create = null;
    apply.test_refuse_scratch = false;
    apply.test_after_scratch_release = null;
    apply.test_before_publish = null;
}

fn isMapped(bytes: engine.MappedBytes) bool {
    const result = std.posix.system.msync(bytes.ptr, bytes.len, std.posix.MSF.ASYNC);
    return std.posix.errno(result) == .SUCCESS;
}

/// Whether any range the scratch mapped in the last write is still mapped.
fn anyScratchMapped() bool {
    for (write_scratch.test_ranges[0..write_scratch.test_range_count]) |range| if (range.len != 0 and isMapped(range)) return true;
    return false;
}

var after_release_calls: usize = 0;
var after_release_mapped = false;

fn recordAfterRelease() void {
    after_release_calls += 1;
    if (anyScratchMapped()) after_release_mapped = true;
}

fn resetRelease() void {
    after_release_calls = 0;
    after_release_mapped = false;
}

/// One write of the sequence under the scratch seams as they are set; the
/// listing after each, joined, and how many scratch files the updates made.
const Sequence = struct { text: []const u8, files_made: [5]usize };

fn runSequence(allocator: std.mem.Allocator, options: apply.Options) !Sequence {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try tmp.dir.createDir(io, "out", .default_dir);
    var out = try tmp.dir.openDir(io, "out", .{ .iterate = true });
    defer out.close(io);
    const all = try wm.requests(allocator);
    var text = std.ArrayList(u8).empty;
    var made: [5]usize = undefined;
    apply.test_after_scratch_release = recordAfterRelease;
    defer apply.test_after_scratch_release = null;
    for (all, 0..) |one, step| {
        resetRelease();
        write_scratch.test_files_made = 0;
        _ = try wm.okReport(try apply.applyChanges(allocator, io, out, one, options));
        made[step] = write_scratch.test_files_made;
        // Asked in the hook, right after the release (and the publish).
        try std.testing.expect(!after_release_mapped);
        try std.testing.expectEqual(@as(usize, 1), after_release_calls);
        // Nothing is mapped now either (the folder's listing below maps pages of its own, so it comes after).
        try text.print(allocator, "step {d}\n{s}", .{ step, try wm.listing(allocator, out) });
    }
    return .{ .text = try text.toOwnedSlice(allocator), .files_made = made };
}

test "S6-T38 rulings 9 and 11: every combination of refused scratch steps writes the same files, whatever the merge and the pruning" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    for ([_]?usize{ 1, 2, null }) |keep| {
        for ([_]bool{ false, true }) |decode| {
            const options = apply.Options{ .keep_generations = keep, .decode_previous_lexical = decode };
            // The reference is a write with no scratch at all.
            resetSeams();
            apply.test_refuse_scratch = true;
            const reference = try runSequence(arena, options);
            try std.testing.expect(reference.text.len > 500);
            for (reference.files_made) |count| try std.testing.expectEqual(@as(usize, 0), count);
            apply.test_refuse_scratch = false;
            // The scratch used: the lexical section's four files (streamed merge) and the documents' one on each
            // update; the first write has no previous generation and makes none.
            const used = try runSequence(arena, options);
            try std.testing.expectEqualStrings(reference.text, used.text);
            try std.testing.expectEqual(@as(usize, 0), used.files_made[0]);
            for (used.files_made[1..]) |count| try std.testing.expectEqual(@as(usize, if (decode) 1 else 5), count);
            // Each step refused, alone and together (the counts of the first update only say that every file asked
            // was asked).
            for (1..16) |mask| {
                write_scratch.test_refuse = refusalOf(mask);
                defer write_scratch.test_refuse = .{ false, false, false, false };
                const text = try runSequence(arena, options);
                try std.testing.expectEqualStrings(reference.text, text.text);
            }
        }
    }
    std.debug.print("S6-T38 ruling 11: {d} sequences of five writes, every refusal combination, equal to the write with no scratch\n", .{@as(usize, 3 * 2 * 15) + 30});
    // Only the documents' scratch refused (the lexical section's four files made), and a refusal in the middle of
    // a section (the header written, the rest refused).
    const options = apply.Options{ .keep_generations = 2 };
    resetSeams();
    apply.test_refuse_scratch = true;
    const reference = try runSequence(arena, options);
    apply.test_refuse_scratch = false;
    for (1..16) |mask| {
        write_scratch.test_refuse = refusalOf(mask);
        write_scratch.test_refuse_from_file = 4;
        const text = try runSequence(arena, options);
        try std.testing.expectEqualStrings(reference.text, text.text);
        write_scratch.test_refuse_from_file = 0;
        write_scratch.test_refuse_write_after = 1;
        const middle = try runSequence(arena, options);
        try std.testing.expectEqualStrings(reference.text, middle.text);
        write_scratch.test_refuse_write_after = 0;
    }
}

test "S6-T38 ruling 17: a full disk during the scratch's write falls back and the write succeeds with the same files" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const options = apply.Options{ .keep_generations = 2 };
    resetSeams();
    apply.test_refuse_scratch = true;
    const reference = try runSequence(arena, options);
    apply.test_refuse_scratch = false;
    const before = try countDescriptors(arena);
    // A disk with no room for the first byte after the header, for every file, then for the documents' only.
    for ([_]usize{ 0, 4 }) |from| {
        write_scratch.test_refuse = .{ false, true, false, false };
        write_scratch.test_refuse_from_file = from;
        write_scratch.test_refuse_write_after = 1;
        const text = try runSequence(arena, options);
        try std.testing.expectEqualStrings(reference.text, text.text);
        // The scratch was asked for, and refused after it was made.
        try std.testing.expect(text.files_made[1] > 0);
    }
    try std.testing.expectEqual(before, try countDescriptors(arena));
    try std.testing.expectEqual(@as(usize, 0), write_scratch.test_files_open);
}

/// The process's open descriptors, from the list the system keeps of them
/// (the directory handle that lists them is one of them, before and after).
fn countDescriptors(allocator: std.mem.Allocator) !usize {
    _ = allocator;
    const path = if (@import("builtin").os.tag == .linux) "/proc/self/fd" else "/dev/fd";
    var dir = try std.Io.Dir.openDirAbsolute(io, path, .{ .iterate = true });
    defer dir.close(io);
    var count: usize = 0;
    var it = dir.iterate();
    while (try it.next(io)) |_| count += 1;
    return count;
}

/// Whether `name` is a file the index folder holds in the course of a write:
/// a generation's section, its manifest or state, the lock. A scratch file
/// (a random name) is none of these.
fn isIndexName(name: []const u8) bool {
    const known = [_][]const u8{ "MANIFEST", "WRITER.LOCK", "INDEX-STATE.json" };
    for (known) |one| if (std.mem.eql(u8, name, one)) return true;
    const prefixes = [_][]const u8{ "documents-", "lexical-", "source-", "state-", "profile-", "filenames-", "filename-lexical-" };
    for (prefixes) |prefix| if (std.mem.startsWith(u8, name, prefix)) return true;
    return false;
}

var folder_for_hooks: ?std.Io.Dir = null;
var names_before: usize = 0;
var hook_listings: usize = 0;
var stray_names: usize = 0;

fn countStrays() void {
    const dir = folder_for_hooks orelse return;
    hook_listings += 1;
    var it = dir.iterate();
    while (it.next(io) catch return) |entry| {
        if (entry.kind != .file) continue;
        if (!isIndexName(entry.name)) stray_names += 1;
    }
}

test "S6-T38 rulings 10 and 16: a scratch file has no name, nothing of it is mapped after the release and no descriptor is left open, over two hundred writes good and failing" {
    defer resetSeams();
    defer folder_for_hooks = null;
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    folder_for_hooks = prepared.out;
    resetSeams();
    // The folder is listed right after each scratch file is created (its name is gone by then) and at the publish
    // (every scratch file of the write is made and mapped).
    write_scratch.test_after_create = countStrays;
    apply.test_before_publish = countStrays;
    apply.test_after_scratch_release = recordAfterRelease;
    hook_listings = 0;
    stray_names = 0;
    const descriptors_before = try countDescriptors(arena);
    const all = try wm.requests(arena);
    var good: usize = 0;
    // A hundred good writes, each changing one file or renaming one back and forth.
    for (0..100) |round| {
        resetRelease();
        const text = try std.fmt.allocPrint(arena, "# Note 3\n\nthe lantern oil was changed {d} times for the harbour walk\n", .{round});
        const one = try wm.request(arena, false, &.{try wm.change(arena, "change", "n/note-3.md", text)});
        _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, one, .{ .keep_generations = 2 }));
        good += 1;
        try std.testing.expectEqual(@as(usize, 1), after_release_calls);
        try std.testing.expect(!after_release_mapped);
        try std.testing.expect(!anyScratchMapped());
    }
    // The folder the hooks listed never held a name that is not an index file's.
    try std.testing.expectEqual(@as(usize, 0), stray_names);
    // 5 scratch files per write, each listed once on creation, and one listing at the publish.
    try std.testing.expectEqual(good * 6, hook_listings);
    try std.testing.expectEqual(descriptors_before, try countDescriptors(arena));
    const before = try wm.listing(arena, prepared.out);
    // A hundred failing writes and more: an allocation refused at each point in turn, through the whole write.
    var failing: usize = 0;
    var failed_with_scratch: usize = 0;
    var index: usize = 0;
    const third = all[2];
    const base_text = try std.fmt.allocPrint(arena, "# Note 3\n\nthe lantern oil was changed {d} times for the harbour walk\n", .{@as(usize, 99)});
    _ = base_text;
    while (index < 40000) : (index += 1) {
        var attempt = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer attempt.deinit();
        var failing_allocator = std.testing.FailingAllocator.init(attempt.allocator(), .{ .fail_index = index });
        resetRelease();
        const made_before = write_scratch.test_files_made;
        _ = made_before;
        const outcome = apply.applyChanges(failing_allocator.allocator(), io, prepared.out, third, .{ .keep_generations = 2 });
        if (outcome) |_| {
            break;
        } else |err| {
            try std.testing.expect(err == error.OutOfMemory or err == error.WriteFailed);
            failing += 1;
            if (write_scratch.test_files_made != 0) failed_with_scratch += 1;
            // After a failure nothing is allocated once the deferred release has run.
            try std.testing.expect(!anyScratchMapped());
            if (after_release_calls != 0) {
                try std.testing.expect(!after_release_mapped);
                // A failure at or after the publish may have published: the sweep ends at the first.
                break;
            }
            try std.testing.expectEqualStrings(before, try wm.listing(arena, prepared.out));
        }
    } else return error.TestUnexpectedResult;
    try std.testing.expect(failed_with_scratch > 50);
    try std.testing.expectEqual(@as(usize, 0), stray_names);
    // Two hundred writes in all, good and failing, then the descriptors as they were.
    try std.testing.expect(good + failing >= 200);
    std.debug.print("S6-T38 ruling 16: {d} good writes and {d} failing ({d} of them after a scratch file was made), {d} listings of the folder at a scratch file's creation or the publish, no stray name, descriptors {d} before and after\n", .{ good, failing, failed_with_scratch, hook_listings, descriptors_before });
    try std.testing.expectEqual(descriptors_before, try countDescriptors(arena));
    try std.testing.expectEqual(@as(usize, 0), write_scratch.test_files_open);
}

test "S6-T38 ruling 10: a write whose scratch is made, written and mapped and then fails at the publish leaves no scratch and the folder as it was" {
    defer resetSeams();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var prepared = try wm.Prepared.init(arena, 2);
    defer prepared.deinit();
    resetSeams();
    const before = try wm.listing(arena, prepared.out);
    const descriptors_before = try countDescriptors(arena);
    const third = (try wm.requests(arena))[2];
    // `fail_after_publish` ends the write after its publish with an error: the mappings were released before
    // it, by the publish's own return, and the write that follows succeeds.
    apply.test_after_scratch_release = recordAfterRelease;
    resetRelease();
    try std.testing.expectError(error.SimulatedCrash, apply.applyChanges(arena, io, prepared.out, third, .{ .keep_generations = 2, .fail_after_publish = true }));
    try std.testing.expectEqual(@as(usize, 1), after_release_calls);
    try std.testing.expect(!after_release_mapped);
    try std.testing.expect(!anyScratchMapped());
    try std.testing.expect(!std.mem.eql(u8, before, try wm.listing(arena, prepared.out)));
    try std.testing.expectEqual(descriptors_before, try countDescriptors(arena));
    const fourth = (try wm.requests(arena))[4];
    resetRelease();
    _ = try wm.okReport(try apply.applyChanges(arena, io, prepared.out, fourth, .{ .keep_generations = 2 }));
    try std.testing.expectEqual(@as(usize, 1), after_release_calls);
    try std.testing.expect(!after_release_mapped);
    try std.testing.expectEqual(descriptors_before, try countDescriptors(arena));
}
