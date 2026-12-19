//! Picks a generation number that will not collide with an existing
//! `documents-N.hybseg`/`lexical-N.hyblex` pair when publishing into a
//! directory that already holds a snapshot (S1-T3, `docs/tasks/S1-T3.md`
//! criterion 5: `searchd index --out <existing dir>` must re-publish, not
//! fail with `PathAlreadyExists`).
//!
//! Also the recovery half of S1-T3's crash-mid-publication story: a process
//! that crashes between linking an immutable generation file and replacing
//! `MANIFEST` (see `docs/publication-recovery.md`'s crash-visibility matrix)
//! leaves an orphan `documents-K.hybseg`/`lexical-K.hyblex` on disk for the
//! generation it was trying to publish. `lifecycle.scan` already gives an
//! operator visibility into that orphan; `nextFreeGeneration` gives the next
//! automated indexing run a way to route around it instead of failing again
//! with the exact same `PathAlreadyExists`.
const std = @import("std");
const manifest = @import("manifest.zig");
const publication = @import("publication.zig");
const lifecycle = @import("lifecycle.zig");
const incremental_state = @import("incremental_state.zig");
const snapshot_open = @import("snapshot_open.zig");

/// Canonical trace kinds at the highest generation. Kept thread-local because
/// the CLI and ABI read the diagnostic immediately after allocation fails.
const Cause = enum(u16) {
    manifest = 1,
    index_state = 2,
    documents = 4,
    lexical = 8,
    filename_catalog = 16,
    filename_lexical = 32,
    state = 64,
    /// Only at the exhausted candidate: `source-N.hybsrc` is probed but is
    /// not a trace (S5-T5, plan ruling 8; filed by S1-T23).
    source = 128,
    /// Only at the exhausted candidate, as `source`: a leftover
    /// `profile-N.hybprf` is probed but is not a trace (S6-T28).
    profile = 256,
};

threadlocal var cause_mask: u16 = 0;
threadlocal var cause_generation: u64 = 0;

fn resetCause() void {
    cause_mask = 0;
    cause_generation = 0;
}

fn recordCause(cause: Cause, generation: u64) void {
    if (generation > cause_generation) {
        cause_generation = generation;
        cause_mask = 0;
    }
    if (generation == cause_generation) cause_mask |= @intFromEnum(cause);
}

fn appendGeneratedCauseName(buffer: []u8, used: *usize, comptime pattern: []const u8) void {
    if (used.* != 0) {
        @memcpy(buffer[used.* .. used.* + 2], ", ");
        used.* += 2;
    }
    const name = std.fmt.bufPrint(buffer[used.*..], pattern, .{cause_generation}) catch return;
    used.* += name.len;
}

/// The trace names recorded at `cause_generation`, comma-separated, in `buffer`.
fn causeNames(buffer: *[320]u8) []const u8 {
    var used: usize = 0;
    if (cause_mask & 1 != 0) appendLiteralCauseName(buffer, &used, "MANIFEST");
    if (cause_mask & 2 != 0) appendLiteralCauseName(buffer, &used, "INDEX-STATE.json");
    if (cause_mask & 4 != 0) appendGeneratedCauseName(buffer, &used, "documents-{d}.hybseg");
    if (cause_mask & 8 != 0) appendGeneratedCauseName(buffer, &used, "lexical-{d}.hyblex");
    if (cause_mask & 128 != 0) appendGeneratedCauseName(buffer, &used, "source-{d}.hybsrc");
    if (cause_mask & 16 != 0) appendGeneratedCauseName(buffer, &used, "filenames-{d}.hybseg");
    if (cause_mask & 32 != 0) appendGeneratedCauseName(buffer, &used, "filename-lexical-{d}.hyblex");
    if (cause_mask & 64 != 0) appendGeneratedCauseName(buffer, &used, "state-{d}.hybstate");
    if (cause_mask & 256 != 0) appendGeneratedCauseName(buffer, &used, "profile-{d}.hybprf");
    return buffer[0..used];
}

/// One line for `error.NoFreeGeneration`, formatted into `buffer`.
pub fn describeNoFreeGeneration(buffer: []u8) []const u8 {
    var names_buffer: [320]u8 = undefined;
    return std.fmt.bufPrint(
        buffer,
        "NoFreeGeneration: no generation number above {d} (traces: {s}); use a fresh output directory; inspect listed traces before repair",
        .{ cause_generation, causeNames(&names_buffer) },
    ) catch "NoFreeGeneration";
}

/// S6-T21: the number this thread's last `error.StaleGeneration` refused.
threadlocal var stale_generation: u64 = 0;

/// One line for `error.StaleGeneration`, formatted into `buffer`: the number
/// refused, the floor and the traces at it (decision 0004, section 3).
pub fn describeStaleGeneration(buffer: []u8) []const u8 {
    var names_buffer: [320]u8 = undefined;
    return std.fmt.bufPrint(
        buffer,
        "StaleGeneration: generation {d} is not above {d}, the highest generation in this directory (traces: {s}); publish a higher number",
        .{ stale_generation, cause_generation, causeNames(&names_buffer) },
    ) catch "StaleGeneration";
}

/// S6-T21 (decision 0004): a caller's own generation number (`searchd index
/// --generation`, an import, `init-demo`) must be above the highest generation
/// the directory has any trace of, the floor `nextFreeGeneration` starts above,
/// or the call fails with `error.StaleGeneration` and
/// `describeStaleGeneration` names the floor. The caller holds the writer
/// lease, so no cooperating writer can move the floor before the publish. A
/// `MANIFEST` that cannot be decoded counts as absent here (its own section
/// files are still traces); a read failure is returned. Nothing is written.
/// The reads go to an arena of `allocator`, freed on return (the importer
/// passes a general allocator; `recordedGeneration` does not free).
pub fn requireAboveFloor(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, generation: u64) !void {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    resetCause();
    const floor = try highestAbove(arena, io, dir, try decodableManifestGeneration(arena, io, dir));
    if (generation > floor) return;
    stale_generation = generation;
    return error.StaleGeneration;
}

/// `currentGeneration`, with a `MANIFEST` that fails to decode as `0`.
fn decodableManifestGeneration(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir) !u64 {
    const read = snapshot_open.readManifest(allocator, io, dir) catch |err| switch (err) {
        error.FileNotFound => return 0,
        else => return err,
    };
    defer allocator.free(read.buffer);
    const metadata = manifest.decode(read.bytes) catch return 0;
    return metadata.generation;
}

fn appendLiteralCauseName(buffer: []u8, used: *usize, name: []const u8) void {
    if (used.* != 0) {
        @memcpy(buffer[used.* .. used.* + 2], ", ");
        used.* += 2;
    }
    @memcpy(buffer[used.* .. used.* + name.len], name);
    used.* += name.len;
}

/// The current generation recorded by `MANIFEST` in `dir`, or `0` if `dir`
/// has no manifest yet (a fresh output directory).
///
/// S6-T17: `MANIFEST` is read through the handle its size came from
/// (`snapshot_open.readManifest`, S6-T13). A full rebuild called this before
/// it took `WRITER.LOCK` (`nextFreeGeneration`), and before S6-T17, a second
/// writer's publish between a `stat` and a second open by name gave a
/// `MANIFEST` longer than the `stat` said, cut to that size (`Truncated`;
/// `manifest_read_test.zig`). Now the read is the old `MANIFEST`, whole.
/// Since S6-T20 every caller in the library holds the lease (`apply.zig`).
pub fn currentGeneration(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir) !u64 {
    const read = snapshot_open.readManifest(allocator, io, dir) catch |err| switch (err) {
        error.FileNotFound => return 0,
        else => return err,
    };
    defer allocator.free(read.buffer);
    const metadata = try manifest.decode(read.bytes);
    return metadata.generation;
}

fn pathExists(dir: std.Io.Dir, io: std.Io, name: []const u8) !bool {
    _ = dir.statFile(io, name, .{ .follow_symlinks = false }) catch |err| switch (err) {
        error.FileNotFound => return false,
        else => return err,
    };
    return true;
}

/// The highest generation number the directory has any trace of: the
/// `MANIFEST`'s, any canonical `documents-N.hybseg` / `lexical-N.hyblex`
/// present (complete or not), and the one `INDEX-STATE.json` names. `0` for
/// a fresh directory. A lost `MANIFEST` therefore cannot make the counter
/// start over (S2-T14).
pub fn highestGenerationOnDisk(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir) !u64 {
    resetCause();
    return highestAbove(allocator, io, dir, try currentGeneration(allocator, io, dir));
}

/// `highestGenerationOnDisk` given `MANIFEST`'s generation (`0` if absent).
fn highestAbove(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, manifest_generation: u64) !u64 {
    var highest = manifest_generation;
    if (highest != 0) recordCause(.manifest, highest);
    // S4-T4: the generation number only (a version 3 pointer carries it; a
    // version 1 or 2 file is parsed as before), never the section it names.
    if (incremental_state.recordedGeneration(allocator, io, dir)) |generation| {
        recordCause(.index_state, generation);
        highest = @max(highest, generation);
    }
    var iterable = try dir.openDir(io, ".", .{ .iterate = true });
    defer iterable.close(io);
    var iterator = iterable.iterate();
    while (try iterator.next(io)) |entry| {
        if (entry.kind != .file) continue;
        if (lifecycle.filenameGeneration(entry.name)) |number| {
            recordCause(if (std.mem.startsWith(u8, entry.name, "filenames-")) .filename_catalog else .filename_lexical, number);
            highest = @max(highest, number);
        }
        if (lifecycle.stateGeneration(entry.name)) |number| {
            recordCause(.state, number);
            highest = @max(highest, number);
        }
        if (lifecycle.sectionGeneration(entry.name)) |number| {
            if (std.mem.startsWith(u8, entry.name, "documents-")) {
                recordCause(.documents, number);
            } else {
                recordCause(.lexical, number);
            }
            highest = @max(highest, number);
        }
    }
    return highest;
}

/// The smallest generation number strictly greater than everything
/// `highestGenerationOnDisk` finds whose `documents-*.hybseg` /
/// `lexical-*.hyblex` filenames are both free. `allocator` is used only for
/// transient reads; an arena is fine. At `u64` max there is no next number:
/// `error.NoFreeGeneration` (previously an integer-overflow panic).
pub fn nextFreeGeneration(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir) !u64 {
    return nextFreeGenerationAbove(allocator, io, dir, try currentGeneration(allocator, io, dir));
}

/// `nextFreeGeneration` given `MANIFEST`'s generation (`0` if there is none), which a caller that
/// has read and decoded `MANIFEST` under the writer lease already holds (S6-T59): the scan of
/// `INDEX-STATE.json` and of the canonical section names is the same.
pub fn nextFreeGenerationAbove(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, manifest_generation: u64) !u64 {
    resetCause();
    const highest = try highestAbove(allocator, io, dir, manifest_generation);
    var candidate = std.math.add(u64, highest, 1) catch return error.NoFreeGeneration;
    var attempts: usize = 0;
    while (attempts < 1_000_000) : (attempts += 1) {
        var name_buffer: [64]u8 = undefined;
        const documents_name = try std.fmt.bufPrint(&name_buffer, "documents-{d}.hybseg", .{candidate});
        const documents_taken = try pathExists(dir, io, documents_name);
        var lexical_buffer: [64]u8 = undefined;
        const lexical_name = try std.fmt.bufPrint(&lexical_buffer, "lexical-{d}.hyblex", .{candidate});
        const lexical_taken = try pathExists(dir, io, lexical_name);
        // S3-T1: a leftover `source-N.hybsrc` (a crash between section
        // links) blocks the number too, since sections are never replaced.
        var source_buffer: [64]u8 = undefined;
        const source_name = try std.fmt.bufPrint(&source_buffer, "source-{d}.hybsrc", .{candidate});
        const source_taken = try pathExists(dir, io, source_name);
        var catalog_buffer: [80]u8 = undefined;
        const catalog_name = try std.fmt.bufPrint(&catalog_buffer, "filenames-{d}.hybseg", .{candidate});
        const catalog_taken = try pathExists(dir, io, catalog_name);
        var filename_buffer: [80]u8 = undefined;
        const filename_name = try std.fmt.bufPrint(&filename_buffer, "filename-lexical-{d}.hyblex", .{candidate});
        const filename_taken = try pathExists(dir, io, filename_name);
        // S4-T2 R3: so does a leftover recovery-state section.
        var state_buffer: [80]u8 = undefined;
        const state_name = try std.fmt.bufPrint(&state_buffer, "state-{d}.hybstate", .{candidate});
        const state_taken = try pathExists(dir, io, state_name);
        // S6-T28: and a leftover profile section (sections are never
        // replaced, so a stray one would refuse every publish at the number).
        var profile_buffer: [80]u8 = undefined;
        const profile_name = try std.fmt.bufPrint(&profile_buffer, "profile-{d}.hybprf", .{candidate});
        const profile_taken = try pathExists(dir, io, profile_name);
        if (!documents_taken and !lexical_taken and !source_taken and !catalog_taken and !filename_taken and !state_taken and !profile_taken) return candidate;
        if (std.math.add(u64, candidate, 1)) |next| {
            candidate = next;
        } else |_| {
            // The exhausted candidate itself is blocked by these taken
            // sections, even when the previous highest generation was lower.
            cause_generation = candidate;
            cause_mask = 0;
            if (catalog_taken) recordCause(.filename_catalog, candidate);
            if (filename_taken) recordCause(.filename_lexical, candidate);
            if (state_taken) recordCause(.state, candidate);
            if (documents_taken) cause_mask |= @intFromEnum(Cause.documents);
            if (lexical_taken) cause_mask |= @intFromEnum(Cause.lexical);
            if (source_taken) cause_mask |= @intFromEnum(Cause.source);
            if (profile_taken) cause_mask |= @intFromEnum(Cause.profile);
            return error.NoFreeGeneration;
        }
    }
    return error.NoFreeGeneration;
}

test "nextFreeGeneration is 1 for a fresh directory" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const generation = try nextFreeGeneration(std.testing.allocator, std.testing.io, tmp.dir);
    try std.testing.expectEqual(@as(u64, 1), generation);
}

test "nextFreeGeneration skips a crash orphan past the current generation" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    // Simulate a manifest at generation 1 by writing raw MANIFEST bytes is
    // more setup than needed here; instead simulate "current=0, but
    // generation 1's files already exist" (a crash before any manifest was
    // ever published, on the very first publish attempt).
    try tmp.dir.writeFile(io, .{ .sub_path = "documents-1.hybseg", .data = "orphan" });
    const generation = try nextFreeGeneration(std.testing.allocator, io, tmp.dir);
    try std.testing.expectEqual(@as(u64, 2), generation);
}

test "nextFreeGeneration skips a leftover source section (S3-T1)" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    try tmp.dir.writeFile(io, .{ .sub_path = "source-1.hybsrc", .data = "orphan" });
    try std.testing.expectEqual(@as(u64, 2), try nextFreeGeneration(std.testing.allocator, io, tmp.dir));
}

test "nextFreeGeneration skips a leftover profile section (S6-T28)" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    try tmp.dir.writeFile(io, .{ .sub_path = "profile-1.hybprf", .data = "orphan" });
    try std.testing.expectEqual(@as(u64, 2), try nextFreeGeneration(std.testing.allocator, io, tmp.dir));
}

test "nextFreeGeneration numbers above a lone higher section file and above INDEX-STATE" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const io = std.testing.io;
    try tmp.dir.writeFile(io, .{ .sub_path = "lexical-7.hyblex", .data = "half" });
    try std.testing.expectEqual(@as(u64, 8), try nextFreeGeneration(arena_state.allocator(), io, tmp.dir));
    try tmp.dir.writeFile(io, .{ .sub_path = "INDEX-STATE.json", .data = "{\"generation\":11,\"analyzer_id\":\"analyzer-v2\",\"files\":[]}" });
    try std.testing.expectEqual(@as(u64, 12), try nextFreeGeneration(arena_state.allocator(), io, tmp.dir));
}

test "nextFreeGeneration at u64 max is an error, not a panic" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const io = std.testing.io;
    try tmp.dir.writeFile(io, .{ .sub_path = "documents-18446744073709551615.hybseg", .data = "x" });
    try std.testing.expectError(error.NoFreeGeneration, nextFreeGeneration(arena_state.allocator(), io, tmp.dir));
}

test "NoFreeGeneration names the file and the generation read from it" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const io = std.testing.io;
    try tmp.dir.writeFile(io, .{ .sub_path = "lexical-18446744073709551615.hyblex", .data = "x" });
    try std.testing.expectError(error.NoFreeGeneration, nextFreeGeneration(arena_state.allocator(), io, tmp.dir));
    var buffer: [256]u8 = undefined;
    const line = describeNoFreeGeneration(&buffer);
    try std.testing.expect(std.mem.indexOf(u8, line, "lexical-18446744073709551615.hyblex") != null);
    try std.testing.expect(std.mem.indexOf(u8, line, "18446744073709551615") != null);
    try std.testing.expect(std.mem.indexOfScalar(u8, line, '\n') == null);
    try std.testing.expect(std.mem.indexOfScalar(u8, line, '/') == null);
}

fn writeManifestGeneration(io: std.Io, dir: std.Io.Dir, generation: u64) !void {
    const value = manifest.Manifest{
        .generation = generation,
        .document_count = 0,
        .vector_dimensions = 0,
        .term_count = 0,
        .posting_count = 0,
        .documents_bytes = 0,
        .documents_checksum = 0,
        .lexical_bytes = 0,
        .lexical_checksum = 0,
        .analyzer_id = "analyzer-v2",
        .embedding_model_id = "test-model",
        .documents_file = "documents-test.hybseg",
        .lexical_file = "lexical-test.hyblex",
    };
    var encoded: [256]u8 = undefined;
    try dir.writeFile(io, .{ .sub_path = publication.current_manifest_file, .data = try manifest.encode(value, &encoded) });
}

test "NoFreeGeneration lists all tied canonical traces in fixed order" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const io = std.testing.io;
    const max = std.math.maxInt(u64);
    const documents_name = "documents-18446744073709551615.hybseg";
    const lexical_name = "lexical-18446744073709551615.hyblex";
    try writeManifestGeneration(io, tmp.dir, max);
    try tmp.dir.writeFile(io, .{ .sub_path = "INDEX-STATE.json", .data = "{\"generation\":18446744073709551615,\"analyzer_id\":\"analyzer-v2\",\"files\":[]}" });
    try tmp.dir.writeFile(io, .{ .sub_path = documents_name, .data = "x" });
    try tmp.dir.writeFile(io, .{ .sub_path = lexical_name, .data = "x" });
    // These parse as lower or noncanonical names and must not enter the list.
    try tmp.dir.writeFile(io, .{ .sub_path = "documents-9.hybseg", .data = "x" });
    try tmp.dir.writeFile(io, .{ .sub_path = "lexical-018446744073709551615.hyblex", .data = "x" });
    try tmp.dir.createDir(io, "documents-77.hybseg", .default_dir);

    try std.testing.expectError(error.NoFreeGeneration, nextFreeGeneration(arena_state.allocator(), io, tmp.dir));
    var buffer: [256]u8 = undefined;
    const line = describeNoFreeGeneration(&buffer);
    try std.testing.expectEqualStrings(
        "NoFreeGeneration: no generation number above 18446744073709551615 (traces: MANIFEST, INDEX-STATE.json, documents-18446744073709551615.hybseg, lexical-18446744073709551615.hyblex); use a fresh output directory; inspect listed traces before repair",
        line,
    );

    // A second scan in this thread must replace the previous scan's ties.
    try tmp.dir.deleteFile(io, "MANIFEST");
    try tmp.dir.deleteFile(io, "INDEX-STATE.json");
    try tmp.dir.deleteFile(io, documents_name);
    try tmp.dir.deleteFile(io, lexical_name);
    try tmp.dir.deleteDir(io, "documents-77.hybseg");
    try tmp.dir.writeFile(io, .{ .sub_path = lexical_name, .data = "x" });
    try std.testing.expectError(error.NoFreeGeneration, nextFreeGeneration(arena_state.allocator(), io, tmp.dir));
    try std.testing.expectEqualStrings(
        "NoFreeGeneration: no generation number above 18446744073709551615 (traces: lexical-18446744073709551615.hyblex); use a fresh output directory; inspect listed traces before repair",
        describeNoFreeGeneration(&buffer),
    );
}

test "NoFreeGeneration lists a tied section subset above a lower manifest" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const io = std.testing.io;
    const max = std.math.maxInt(u64);
    const max_minus_one = max - 1;
    try writeManifestGeneration(io, tmp.dir, max_minus_one);
    try tmp.dir.writeFile(io, .{ .sub_path = "documents-18446744073709551615.hybseg", .data = "x" });
    try tmp.dir.writeFile(io, .{ .sub_path = "lexical-18446744073709551615.hyblex", .data = "x" });
    try std.testing.expectError(error.NoFreeGeneration, nextFreeGeneration(arena_state.allocator(), io, tmp.dir));
    var buffer: [256]u8 = undefined;
    try std.testing.expectEqualStrings(
        "NoFreeGeneration: no generation number above 18446744073709551615 (traces: documents-18446744073709551615.hybseg, lexical-18446744073709551615.hyblex); use a fresh output directory; inspect listed traces before repair",
        describeNoFreeGeneration(&buffer),
    );
}

test "filename generation slots respect dangling symlink directory entries" {
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{}); defer tmp.cleanup();
    try tmp.dir.symLink(io, "missing", "filenames-1.hybseg", .{});
    try tmp.dir.symLink(io, "missing", "filename-lexical-2.hyblex", .{});
    try std.testing.expectEqual(@as(u64, 3), try nextFreeGeneration(std.testing.allocator, io, tmp.dir));
    // Nothing repairs or replaces the reserved entries.
    try std.testing.expectEqual(std.Io.File.Kind.sym_link, (try tmp.dir.statFile(io, "filenames-1.hybseg", .{ .follow_symlinks = false })).kind);
}
