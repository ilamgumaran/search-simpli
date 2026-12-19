//! S6-T59 (review of S6-T58, R4 and R5): an update reads and decodes `MANIFEST` once, right after
//! the writer lease, and the prune does not decode again the bytes the publish has just decoded.
//!
//! The counters are test-build only: `snapshot_open.test_manifest_reads` (reads of `MANIFEST` that
//! returned bytes, through `readManifest` or `apply`'s whole-file read of that name) and
//! `manifest.test_decodes` (calls of `manifest.decode`). `apply.test_after_changes` runs right
//! before the generation is built, which is "before the build" in the rulings: a read or a decode
//! put back anywhere before it, or in the prune after the publish, moves a figure below.
//!
//! What each error of the four former reads still returns (the reads are one now, so each is the
//! first read's error, as it was the first read's before):
//! - the read of `MANIFEST` by `currentGeneration` (an unreadable file): `AccessDenied` (test
//!   "an unreadable MANIFEST");
//! - its decode (a damaged file): `ChecksumMismatch` (test "a damaged MANIFEST");
//! - the check of `expect_generation`: the refusal "stale: generation is N" (test "a stale
//!   expect_generation");
//! - the file-name setting's read and decode (filename_index named or omitted): the same bytes the
//!   first read decoded, so only `FilenameSettingMismatch` remains (test "the file-name setting");
//! - `openPrevious`'s read and decode: a missing `MANIFEST` is `recovered` (`missing_manifest` with
//!   a state pointer left, none on a fresh folder), as before (test "a folder with no MANIFEST");
//! - `nextFreeGeneration`'s read: the number still starts above `MANIFEST`'s, a section file
//!   ahead of it and `INDEX-STATE.json` ahead of it (test "the next number").
const std = @import("std");
const apply = @import("apply.zig");
const generation_alloc = @import("generation_alloc.zig");
const lifecycle = @import("lifecycle.zig");
const manifest = @import("manifest.zig");
const snapshot_open = @import("snapshot_open.zig");

const io = std.testing.io;

fn b64(a: std.mem.Allocator, text: []const u8) ![]const u8 {
    const out = try a.alloc(u8, std.base64.standard.Encoder.calcSize(text.len));
    return std.base64.standard.Encoder.encode(out, text);
}

fn add(a: std.mem.Allocator, path: []const u8, text: []const u8) ![]const u8 {
    return std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"home\",\"path\":\"{s}\",\"mtime_ms\":1700000000000,\"content_base64\":\"{s}\"}}", .{ path, try b64(a, text) });
}

const roots = "\"roots\":[{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\"}],";

const Counts = struct {
    reads_before_build: usize = 0,
    decodes_before_build: usize = 0,
    reads: usize = 0,
    decodes: usize = 0,
    build_hooks: usize = 0,
};

var at_build: Counts = .{};
var base_reads: usize = 0;
var base_decodes: usize = 0;

fn atBuild() void {
    at_build.build_hooks += 1;
    at_build.reads_before_build = snapshot_open.test_manifest_reads.load(.monotonic) - base_reads;
    at_build.decodes_before_build = manifest.test_decodes.load(.monotonic) - base_decodes;
}

const Run = struct { counts: Counts, outcome: apply.Outcome };

/// One update with the counters taken at the build and at the end.
fn counted(a: std.mem.Allocator, dir: std.Io.Dir, request: []const u8, options: apply.Options) !Run {
    at_build = .{};
    base_reads = snapshot_open.test_manifest_reads.load(.monotonic);
    base_decodes = manifest.test_decodes.load(.monotonic);
    apply.test_after_changes = atBuild;
    defer apply.test_after_changes = null;
    const outcome = try apply.applyChanges(a, io, dir, request, options);
    var counts = at_build;
    counts.reads = snapshot_open.test_manifest_reads.load(.monotonic) - base_reads;
    counts.decodes = manifest.test_decodes.load(.monotonic) - base_decodes;
    return .{ .counts = counts, .outcome = outcome };
}

fn okReport(outcome: apply.Outcome) !apply.Report {
    return switch (outcome) {
        .ok => |report| report,
        .failed => |failure| {
            std.debug.print("unexpected refusal: {s}\n", .{failure.message});
            return error.TestUnexpectedResult;
        },
    };
}

fn buildTwo(a: std.mem.Allocator, dir: std.Io.Dir) !void {
    inline for (.{ "one", "two" }, 0..) |name, n| {
        const request = try std.fmt.allocPrint(a, "{{{s}\"changes\":[{s}]}}", .{ roots, try add(a, name ++ ".md", "# Note\n\nharbour lantern " ++ name ++ "\n") });
        const report = try okReport(try apply.applyChanges(a, io, dir, request, .{ .filename_index = true }));
        try std.testing.expectEqual(@as(u64, n + 1), report.generation);
    }
}

test "S6-T59 R4: an update that publishes reads and decodes MANIFEST once before the build, and the prune decodes nothing" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try buildTwo(a, tmp.dir);
    const request = try std.fmt.allocPrint(a, "{{\"changes\":[{s}]}}", .{try add(a, "three.md", "# Three\n\nharbour lantern three\n")});
    // keep_generations 1 prunes generation 1 after the publish of 3.
    const run = try counted(a, tmp.dir, request, .{ .filename_index = true, .keep_generations = 1 });
    const report = try okReport(run.outcome);
    try std.testing.expect(!report.kept);
    try std.testing.expectEqual(@as(u64, 3), report.generation);
    try std.testing.expect(report.pruned_files > 0);
    try std.testing.expectEqual(@as(usize, 1), run.counts.build_hooks);
    try std.testing.expectEqual(@as(usize, 1), run.counts.reads_before_build);
    try std.testing.expectEqual(@as(usize, 1), run.counts.decodes_before_build);
    try std.testing.expectEqual(@as(usize, 1), run.counts.reads);
    // The one decode after the build is the publish's own; the prune adds none.
    try std.testing.expectEqual(@as(usize, 2), run.counts.decodes);
}

test "S6-T59 R4: an update that keeps its generation reads and decodes MANIFEST once, and writes none" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try buildTwo(a, tmp.dir);
    const run = try counted(a, tmp.dir, "{\"changes\":[]}", .{ .filename_index = true });
    const report = try okReport(run.outcome);
    try std.testing.expect(report.kept);
    try std.testing.expectEqual(@as(u64, 2), report.generation);
    try std.testing.expectEqual(@as(usize, 1), run.counts.build_hooks);
    try std.testing.expectEqual(@as(usize, 1), run.counts.reads_before_build);
    try std.testing.expectEqual(@as(usize, 1), run.counts.decodes_before_build);
    try std.testing.expectEqual(@as(usize, 1), run.counts.reads);
    try std.testing.expectEqual(@as(usize, 1), run.counts.decodes);
}

test "S6-T59 R4: a folder with no MANIFEST keeps today's path: no read returns bytes, openPrevious finds it missing, the publish decodes once" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const request = try std.fmt.allocPrint(a, "{{{s}\"changes\":[{s}]}}", .{ roots, try add(a, "one.md", "# One\n\nharbour lantern\n") });
    // A fresh folder.
    const fresh = try counted(a, tmp.dir, request, .{});
    const first = try okReport(fresh.outcome);
    try std.testing.expectEqual(@as(u64, 1), first.generation);
    try std.testing.expect(first.recovered == null);
    try std.testing.expectEqual(@as(usize, 0), fresh.counts.reads_before_build);
    try std.testing.expectEqual(@as(usize, 0), fresh.counts.decodes_before_build);
    try std.testing.expectEqual(@as(usize, 1), fresh.counts.decodes);
    // A folder that lost its MANIFEST but kept INDEX-STATE.json: recovered, and numbered above it.
    try tmp.dir.deleteFile(io, "MANIFEST");
    const lost = try counted(a, tmp.dir, request, .{});
    const second = try okReport(lost.outcome);
    try std.testing.expectEqualStrings("missing_manifest", second.recovered.?);
    try std.testing.expectEqual(@as(u64, 2), second.generation);
    try std.testing.expectEqual(@as(usize, 0), lost.counts.reads_before_build);
    try std.testing.expectEqual(@as(usize, 0), lost.counts.decodes_before_build);
    try std.testing.expectEqual(@as(usize, 1), lost.counts.decodes);
}

test "S6-T59 R4: a damaged MANIFEST is refused with ChecksumMismatch, an unreadable one with AccessDenied, as before the fold" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try buildTwo(a, tmp.dir);
    const bytes = try tmp.dir.readFileAlloc(io, "MANIFEST", a, .unlimited);
    const changed = try a.dupe(u8, bytes);
    changed[changed.len / 2] ^= 0xff;
    try tmp.dir.writeFile(io, .{ .sub_path = "MANIFEST", .data = changed });
    try std.testing.expectError(error.ChecksumMismatch, apply.applyChanges(a, io, tmp.dir, "{\"changes\":[]}", .{ .filename_index = true }));
    try std.testing.expectError(error.ChecksumMismatch, apply.applyChanges(a, io, tmp.dir, "{\"changes\":[]}", .{}));
    // The folder is as it was left: the same bytes.
    try std.testing.expectEqualSlices(u8, changed, try tmp.dir.readFileAlloc(io, "MANIFEST", a, .unlimited));
    // Unreadable (mode 000). Skipped where the process can read it anyway (a superuser).
    try tmp.dir.writeFile(io, .{ .sub_path = "MANIFEST", .data = bytes });
    try tmp.dir.setFilePermissions(io, "MANIFEST", .fromMode(0), .{});
    defer tmp.dir.setFilePermissions(io, "MANIFEST", .fromMode(0o644), .{}) catch {};
    if (tmp.dir.openFile(io, "MANIFEST", .{})) |readable| {
        readable.close(io);
        return error.SkipZigTest;
    } else |_| {}
    try std.testing.expectError(error.AccessDenied, apply.applyChanges(a, io, tmp.dir, "{\"changes\":[]}", .{ .filename_index = true }));
}

test "S6-T59 R4: a stale expect_generation is refused as before, and the file-name setting is checked against the one read" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try buildTwo(a, tmp.dir);
    switch (try apply.applyChanges(a, io, tmp.dir, "{\"expect_generation\":1,\"changes\":[]}", .{ .filename_index = true })) {
        .failed => |failure| try std.testing.expectEqualStrings("stale: generation is 2", failure.message),
        .ok => return error.TestUnexpectedResult,
    }
    // The setting: the index was built with the file-name index on; `false` is a mismatch, an omitted
    // setting keeps it (the update that changes nothing is kept, and the generation stays 2).
    try std.testing.expectError(error.FilenameSettingMismatch, apply.applyChanges(a, io, tmp.dir, "{\"changes\":[]}", .{ .filename_index = false }));
    const kept = try okReport(try apply.applyChanges(a, io, tmp.dir, "{\"changes\":[]}", .{}));
    try std.testing.expectEqual(@as(u64, 2), kept.generation);
    try std.testing.expect(kept.kept);
}

test "S6-T59 R4: the next number starts above MANIFEST's, above a section file ahead of it and above INDEX-STATE.json ahead of it" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try buildTwo(a, tmp.dir);
    const one = try std.fmt.allocPrint(a, "{{\"changes\":[{s}]}}", .{try add(a, "three.md", "# Three\n\nharbour lantern three\n")});
    // A crash orphan ahead of MANIFEST: generation 6 is taken by it, so the next is 6.
    try tmp.dir.writeFile(io, .{ .sub_path = "documents-5.hybseg", .data = "orphan" });
    const after_orphan = try okReport(try apply.applyChanges(a, io, tmp.dir, one, .{ .filename_index = true }));
    try std.testing.expectEqual(@as(u64, 6), after_orphan.generation);
    // The explicit-number form of the function agrees with the one that reads.
    try std.testing.expectEqual(@as(u64, 7), try generation_alloc.nextFreeGenerationAbove(a, io, tmp.dir, 6));
    try std.testing.expectEqual(@as(u64, 7), try generation_alloc.nextFreeGeneration(a, io, tmp.dir));
    // A MANIFEST that is lower than what the folder says (the number given is only one of the traces).
    try std.testing.expectEqual(@as(u64, 7), try generation_alloc.nextFreeGenerationAbove(a, io, tmp.dir, 2));
    try std.testing.expectEqual(@as(u64, 1), blk: {
        var empty = std.testing.tmpDir(.{ .iterate = true });
        defer empty.cleanup();
        break :blk try generation_alloc.nextFreeGenerationAbove(a, io, empty.dir, 0);
    });
}

test "S6-T59 V11: an update refused for the writer lease has read no MANIFEST and decoded none" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try buildTwo(a, tmp.dir);
    const request = try std.fmt.allocPrint(a, "{{\"changes\":[{s}]}}", .{try add(a, "three.md", "# Three\n\nharbour lantern three\n")});
    var lease = (try lifecycle.acquireWriter(tmp.dir, io)).?;
    defer lease.release(io);
    const reads = snapshot_open.test_manifest_reads.load(.monotonic);
    const decodes = manifest.test_decodes.load(.monotonic);
    try std.testing.expectError(error.WriterBusy, apply.applyChanges(a, io, tmp.dir, request, .{ .filename_index = true }));
    // The read is made under the lease: a refused update has read nothing it could use stale.
    try std.testing.expectEqual(reads, snapshot_open.test_manifest_reads.load(.monotonic));
    try std.testing.expectEqual(decodes, manifest.test_decodes.load(.monotonic));
}
