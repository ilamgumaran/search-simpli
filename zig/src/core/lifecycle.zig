const generation_alloc = @import("generation_alloc.zig");
const incremental_state = @import("incremental_state.zig");
const manifest = @import("manifest.zig");
const publication = @import("publication.zig");
const std = @import("std");
const write_scratch = @import("write_scratch.zig");

pub const writer_lock_file = "WRITER.LOCK";

pub const WriterLease = struct {
    file: std.Io.File,
    held: bool = true,

    pub fn release(lease: *WriterLease, io: std.Io) void {
        if (lease.held) {
            lease.file.unlock(io);
            lease.file.close(io);
            lease.held = false;
        }
    }
};

pub const ScanReport = struct {
    current_generation: ?u64,
    current_files: usize,
    /// Unreferenced `documents-N.hybseg` / `lexical-N.hyblex` files that are
    /// NOT a well-formed older generation (`N` below the current generation):
    /// a crash leftover at or past the current generation, an oddly named
    /// section file, or every section file when no valid `MANIFEST` exists.
    orphan_document_files: usize,
    orphan_lexical_files: usize,
    /// Older generations' files (`N` below the current generation), i.e. the
    /// retained history `keep_generations` leaves behind and the files it
    /// prunes (S2-T5). Reported separately so a deliberately retained
    /// generation is not an anomaly.
    superseded_document_files: usize = 0,
    superseded_lexical_files: usize = 0,
    unknown_files: usize,
    /// S3-T1: `source-N.hybsrc` files, counted apart so the document and
    /// lexical counters above keep their meaning. `current_files` counts the
    /// current generation's document and lexical files only.
    current_source_files: usize = 0,
    current_filename_files: usize = 0,
    orphan_filename_files: usize = 0,
    superseded_filename_files: usize = 0,
    orphan_source_files: usize = 0,
    superseded_source_files: usize = 0,
    /// S4-T2 R3: `state-N.hybstate` recovery-state sections.
    current_state_files: usize = 0,
    orphan_state_files: usize = 0,
    superseded_state_files: usize = 0,
    /// S6-T28: `profile-N.hybprf` profile sections (CAP-27).
    current_profile_files: usize = 0,
    orphan_profile_files: usize = 0,
    superseded_profile_files: usize = 0,
};

pub const document_prefix = "documents-";
pub const document_suffix = ".hybseg";
pub const lexical_prefix = "lexical-";
pub const lexical_suffix = ".hyblex";
pub const source_prefix = "source-";
pub const source_suffix = ".hybsrc";

/// The generation number of a canonical `source-<N>.hybsrc` name (same
/// digit rules as `sectionGeneration`), or null.
pub fn sourceGeneration(name: []const u8) ?u64 {
    if (!std.mem.startsWith(u8, name, source_prefix) or !std.mem.endsWith(u8, name, source_suffix) or
        name.len <= source_prefix.len + source_suffix.len) return null;
    const digits = name[source_prefix.len .. name.len - source_suffix.len];
    for (digits) |c| if (c < '0' or c > '9') return null;
    if (digits.len > 1 and digits[0] == '0') return null;
    return std.fmt.parseInt(u64, digits, 10) catch null;
}

/// The generation number of a canonical section file name
/// (`documents-<N>.hybseg` or `lexical-<N>.hyblex`, `N` plain decimal, no
/// leading zeros), or null for any other name. This is the only shape
/// pruning will ever touch.
pub fn sectionGeneration(name: []const u8) ?u64 {
    const digits = blk: {
        if (std.mem.startsWith(u8, name, document_prefix) and std.mem.endsWith(u8, name, document_suffix) and
            name.len > document_prefix.len + document_suffix.len)
            break :blk name[document_prefix.len .. name.len - document_suffix.len];
        if (std.mem.startsWith(u8, name, lexical_prefix) and std.mem.endsWith(u8, name, lexical_suffix) and
            name.len > lexical_prefix.len + lexical_suffix.len)
            break :blk name[lexical_prefix.len .. name.len - lexical_suffix.len];
        return null;
    };
    for (digits) |c| if (c < '0' or c > '9') return null;
    if (digits.len > 1 and digits[0] == '0') return null;
    return std.fmt.parseInt(u64, digits, 10) catch null;
}

pub const state_prefix = "state-";
pub const state_suffix = ".hybstate";

/// The generation number of a canonical `state-<N>.hybstate` name (S4-T2
/// R3: the generation's recovery-state section; same digit rules as
/// `sectionGeneration`), or null.
pub fn stateGeneration(name: []const u8) ?u64 {
    if (!std.mem.startsWith(u8, name, state_prefix) or !std.mem.endsWith(u8, name, state_suffix) or
        name.len <= state_prefix.len + state_suffix.len) return null;
    const digits = name[state_prefix.len .. name.len - state_suffix.len];
    for (digits) |c| if (c < '0' or c > '9') return null;
    if (digits.len > 1 and digits[0] == '0') return null;
    return std.fmt.parseInt(u64, digits, 10) catch null;
}

/// S6-T28 (CAP-27): the generation of a `profile-N.hybprf` file name.
pub fn profileGeneration(name: []const u8) ?u64 {
    const prefix = "profile-";
    const suffix = ".hybprf";
    if (!std.mem.startsWith(u8, name, prefix) or !std.mem.endsWith(u8, name, suffix) or name.len <= prefix.len + suffix.len) return null;
    const digits = name[prefix.len .. name.len - suffix.len];
    for (digits) |c| if (c < '0' or c > '9') return null;
    if (digits.len > 1 and digits[0] == '0') return null;
    return std.fmt.parseInt(u64, digits, 10) catch null;
}

pub fn filenameGeneration(name: []const u8) ?u64 {
    inline for (.{ .{ "filenames-", ".hybseg" }, .{ "filename-lexical-", ".hyblex" } }) |parts| {
        if (std.mem.startsWith(u8, name, parts[0]) and std.mem.endsWith(u8, name, parts[1]) and name.len > parts[0].len + parts[1].len) {
            const digits = name[parts[0].len .. name.len - parts[1].len];
            if (digits.len > 1 and digits[0] == '0') return null;
            for (digits) |c| if (c < '0' or c > '9') return null;
            return std.fmt.parseInt(u64, digits, 10) catch null;
        }
    }
    return null;
}

pub const PruneReport = struct {
    /// Superseded document and lexical section files unlinked.
    deleted: usize = 0,
    deleted_filename: usize = 0,
    /// S3-T1: superseded `source-N.hybsrc` files unlinked with them (kept
    /// apart so `deleted`, reported as `pruned_files`, keeps its meaning).
    deleted_source: usize = 0,
    /// S4-T2 R3: superseded `state-N.hybstate` files unlinked with them.
    deleted_state: usize = 0,
    /// S6-T28: superseded `profile-N.hybprf` files unlinked with them.
    deleted_profile: usize = 0,
    /// Deletions that failed (or could not be attempted); the publish itself
    /// still succeeded and the files remain for a later run.
    failed: usize = 0,
};

/// Delete the section files of generations older than the newest `keep`
/// (`keep >= 1`; the current generation always counts as one of them).
///
/// Conservative by construction:
/// - only canonical `documents-N.hybseg` / `lexical-N.hyblex` names with
///   `N` strictly below `current_generation` are candidates, so a crash
///   leftover at or past the current generation, `MANIFEST`, `WRITER.LOCK`,
///   `INDEX-STATE.json`, temp files and unknown files are never touched;
/// - the current generation's two files (by name, from its manifest) are
///   never touched whatever their numbers;
/// - the kept set is the current generation plus the newest `keep - 1`
///   COMPLETE older generations (both section files present). An incomplete
///   older leftover (one lone section file) is never counted and is always
///   deleted; and
/// - no error is returned: a failed unlink is counted in `failed`.
///
/// A reader in another process that already opened an older generation keeps
/// working: on macOS/Linux/Android unlinking an open file only removes the
/// name. A reader that opens `MANIFEST` and then the sections can lose that
/// race only if it started before the publish that superseded the generation
/// it chose; retention `keep >= 2` leaves the newest complete older generation for it.
pub fn pruneSuperseded(
    allocator: std.mem.Allocator,
    dir: std.Io.Dir,
    io: std.Io,
    keep: usize,
    current_generation: u64,
    current_documents_file: []const u8,
    current_lexical_file: []const u8,
) PruneReport {
    return pruneSupersededWithSource(allocator, dir, io, keep, current_generation, current_documents_file, current_lexical_file, "");
}

/// `pruneSuperseded` that also removes `source-N.hybsrc` files (S3-T1) of
/// every generation it removes, never the current generation's
/// (`current_source_file`, empty when it has none). A source file never
/// makes an older generation count as complete: completeness stays "both
/// the document and the lexical file exist".
pub fn pruneSupersededWithSource(
    allocator: std.mem.Allocator,
    dir: std.Io.Dir,
    io: std.Io,
    keep: usize,
    current_generation: u64,
    current_documents_file: []const u8,
    current_lexical_file: []const u8,
    current_source_file: []const u8,
) PruneReport {
    var report = PruneReport{};
    if (keep == 0) return report;
    var iterable = dir.openDir(io, ".", .{ .iterate = true }) catch {
        report.failed += 1;
        return report;
    };
    defer iterable.close(io);

    // Per generation number below the current one: which of its two section
    // files exist. A generation counts toward `keep` only when BOTH exist; a
    // lone leftover (a crash between the two section links) is never
    // counted and is always pruned.
    const Seen = struct { number: u64, documents: bool, lexical: bool };
    var seen = std.ArrayList(Seen).empty;
    defer seen.deinit(allocator);
    var names = std.ArrayList([]u8).empty;
    defer {
        for (names.items) |name| allocator.free(name);
        names.deinit(allocator);
    }

    var iterator = iterable.iterate();
    while (true) {
        const entry = (iterator.next(io) catch {
            report.failed += 1;
            return report;
        }) orelse break;
        if (entry.kind != .file) continue;
        if (sourceGeneration(entry.name) orelse filenameGeneration(entry.name) orelse stateGeneration(entry.name) orelse profileGeneration(entry.name)) |source_number| {
            if (source_number >= current_generation or std.mem.eql(u8, entry.name, current_source_file)) continue;
            const owned_source = allocator.dupe(u8, entry.name) catch {
                report.failed += 1;
                return report;
            };
            names.append(allocator, owned_source) catch {
                allocator.free(owned_source);
                report.failed += 1;
                return report;
            };
            continue;
        }
        const number = sectionGeneration(entry.name) orelse continue;
        if (number >= current_generation) continue;
        if (std.mem.eql(u8, entry.name, current_documents_file) or std.mem.eql(u8, entry.name, current_lexical_file)) continue;
        const is_documents = std.mem.startsWith(u8, entry.name, document_prefix);
        var slot: ?*Seen = null;
        for (seen.items) |*item| {
            if (item.number == number) slot = item;
        }
        if (slot == null) {
            seen.append(allocator, .{ .number = number, .documents = false, .lexical = false }) catch {
                report.failed += 1;
                return report;
            };
            slot = &seen.items[seen.items.len - 1];
        }
        if (is_documents) slot.?.documents = true else slot.?.lexical = true;
        const owned = allocator.dupe(u8, entry.name) catch {
            report.failed += 1;
            return report;
        };
        names.append(allocator, owned) catch {
            allocator.free(owned);
            report.failed += 1;
            return report;
        };
    }

    // Complete older generations, newest first; the newest `keep - 1` of
    // them survive beside the current generation.
    var complete = std.ArrayList(u64).empty;
    defer complete.deinit(allocator);
    for (seen.items) |item| {
        if (item.documents and item.lexical) complete.append(allocator, item.number) catch {
            report.failed += 1;
            return report;
        };
    }
    std.mem.sort(u64, complete.items, {}, std.sort.desc(u64));
    const survivors = @min(keep - 1, complete.items.len);
    for (names.items) |name| {
        const is_source = sourceGeneration(name) != null;
        const is_filename = filenameGeneration(name) != null;
        const is_state = stateGeneration(name) != null;
        const is_profile = profileGeneration(name) != null;
        const number = if (is_source) sourceGeneration(name).? else if (is_filename) filenameGeneration(name).? else if (is_state) stateGeneration(name).? else if (is_profile) profileGeneration(name).? else sectionGeneration(name).?;
        if (std.mem.indexOfScalar(u64, complete.items[0..survivors], number) != null) continue;
        dir.deleteFile(io, name) catch {
            report.failed += 1;
            continue;
        };
        if (is_source) report.deleted_source += 1 else if (is_filename) report.deleted_filename += 1 else if (is_state) report.deleted_state += 1 else if (is_profile) report.deleted_profile += 1 else report.deleted += 1;
    }
    // Make the unlinks durable; best effort, the publish already succeeded.
    if (report.deleted + report.deleted_source + report.deleted_filename + report.deleted_state + report.deleted_profile > 0) publication.syncDirectory(dir, io, null) catch {
        report.failed += 1;
    };
    return report;
}

/// `publishSerialized`, then (when `keep_generations` is set) prune
/// superseded generations while still holding the writer lease. A pruning
/// problem never fails the publish; see `PruneReport`.
pub fn publishSerializedKeeping(
    allocator: std.mem.Allocator,
    dir: std.Io.Dir,
    io: std.Io,
    manifest_encoded: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
    keep_generations: ?usize,
) !PruneReport {
    return publishSerializedKeepingWithSource(allocator, dir, io, manifest_encoded, documents_encoded, lexical_encoded, null, keep_generations);
}

/// `publishSerializedKeeping` for a generation that may bind a source
/// section (S3-T1, `publication.publishWithSource`).
pub fn publishSerializedKeepingWithSource(
    allocator: std.mem.Allocator,
    dir: std.Io.Dir,
    io: std.Io,
    manifest_encoded: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
    source_encoded: ?[]const u8,
    keep_generations: ?usize,
) !PruneReport {
    if (keep_generations) |keep| if (keep == 0) return error.InvalidKeepGenerations;
    var lease = (try acquireWriter(dir, io)) orelse return error.WriterBusy;
    defer lease.release(io);
    try requireCallerNumberAboveFloor(allocator, dir, io, manifest_encoded);
    return publishLeasedKeepingWithSource(allocator, dir, io, manifest_encoded, documents_encoded, lexical_encoded, source_encoded, keep_generations);
}

/// `publishSerializedKeepingWithSource` for a caller that already holds the
/// writer lease (S3-T3: `apply.zig` takes `WRITER.LOCK` before it reads the
/// current generation, so the `expect_generation` check, the reading of the
/// previous generation and the publication are one critical section).
pub fn publishLeasedKeepingWithSource(
    allocator: std.mem.Allocator,
    dir: std.Io.Dir,
    io: std.Io,
    manifest_encoded: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
    source_encoded: ?[]const u8,
    keep_generations: ?usize,
) !PruneReport {
    return publishLeasedKeepingWithExtras(allocator, dir, io, manifest_encoded, documents_encoded, lexical_encoded, source_encoded, null, null, null, keep_generations);
}

/// `publishLeasedKeepingWithSource` for a generation that may also bind the
/// v2.2 filename sections and the recovery-state section (S4-T2).
pub fn publishLeasedKeepingWithExtras(allocator: std.mem.Allocator, dir: std.Io.Dir, io: std.Io, manifest_encoded: []const u8, documents_encoded: []const u8, lexical_encoded: []const u8, source_encoded: ?[]const u8, catalog: ?[]const u8, filename_lexical: ?[]const u8, state_encoded: ?[]const u8, keep_generations: ?usize) !PruneReport {
    return publishLeasedKeepingWithProfile(allocator, dir, io, manifest_encoded, documents_encoded, lexical_encoded, source_encoded, catalog, filename_lexical, state_encoded, null, keep_generations);
}

/// S6-T28: `publishLeasedKeepingWithExtras` for a generation that may also
/// bind the profile section (`profile-N.hybprf`, by its meta key).
pub fn publishLeasedKeepingWithProfile(allocator: std.mem.Allocator, dir: std.Io.Dir, io: std.Io, manifest_encoded: []const u8, documents_encoded: []const u8, lexical_encoded: []const u8, source_encoded: ?[]const u8, catalog: ?[]const u8, filename_lexical: ?[]const u8, state_encoded: ?[]const u8, profile_encoded: ?[]const u8, keep_generations: ?usize) !PruneReport {
    return publishLeasedKeepingWithScratch(allocator, dir, io, manifest_encoded, documents_encoded, lexical_encoded, source_encoded, catalog, filename_lexical, state_encoded, profile_encoded, null, keep_generations);
}

/// S6-T39: `publishLeasedKeepingWithProfile` for a write whose two large
/// sections may be named scratch files the publish renames into place.
pub fn publishLeasedKeepingWithScratch(allocator: std.mem.Allocator, dir: std.Io.Dir, io: std.Io, manifest_encoded: []const u8, documents_encoded: []const u8, lexical_encoded: []const u8, source_encoded: ?[]const u8, catalog: ?[]const u8, filename_lexical: ?[]const u8, state_encoded: ?[]const u8, profile_encoded: ?[]const u8, scratch: ?*write_scratch.Scratch, keep_generations: ?usize) !PruneReport {
    if (keep_generations) |keep| if (keep == 0) return error.InvalidKeepGenerations;
    // S6-T59: the prune takes the manifest the publish decoded and validated from these bytes.
    const metadata = try publication.publishDecoded(dir, io, manifest_encoded, documents_encoded, lexical_encoded, source_encoded, catalog, filename_lexical, state_encoded, profile_encoded, scratch, null);
    const keep = keep_generations orelse return .{};
    return pruneSupersededWithSource(allocator, dir, io, keep, metadata.generation, metadata.documents_file, metadata.lexical_file, metadata.source_file);
}

/// Test builds only: the sweep's unlink of a name fails (as a read-only folder).
pub var test_sweep_unlink_fails: bool = false;

pub const SweepReport = struct { removed: usize = 0, failed: usize = 0 };

/// S6-T39 ruling 12: remove the engine's own temporaries left by a write that
/// was killed (names of `write_scratch.isTempName`'s shape, whole name only).
/// Called with the writer lease held, before anything is created. A name is
/// unlinked if and only if it is a regular file by a lookup that does not follow
/// links and the current `MANIFEST` binds no section to it (a caller's own
/// manifest may name anything safe). Nothing is opened, read or truncated (a
/// leftover can be a second link to a published file: only the name goes); no
/// recursion; a failed unlink is counted and ignored; a folder that cannot be
/// listed, or a `MANIFEST` that cannot be read or decoded, sweeps nothing.
/// Bare 16-hexadecimal-digit names of older versions are not touched.
pub fn sweepTemporaries(dir: std.Io.Dir, io: std.Io) SweepReport {
    var report = SweepReport{};
    var iterable = dir.openDir(io, ".", .{ .iterate = true }) catch return report;
    defer iterable.close(io);
    var found: [64][write_scratch.temp_name_len]u8 = undefined;
    var count: usize = 0;
    var it = iterable.iterate();
    while (it.next(io) catch return report) |entry| {
        if (!write_scratch.isTempName(entry.name)) continue;
        if (entry.kind != .file) {
            if (entry.kind != .unknown) continue;
            const stat = iterable.statFile(io, entry.name, .{ .follow_symlinks = false }) catch continue;
            if (stat.kind != .file) continue;
        }
        if (count == found.len) break; // the rest at the next write
        @memcpy(&found[count], entry.name);
        count += 1;
    }
    if (count == 0) return report;
    const page = std.heap.page_allocator;
    var arena = std.heap.ArenaAllocator.init(page);
    defer arena.deinit();
    const allocator = arena.allocator();
    var bound: [8][]const u8 = undefined;
    var bound_count: usize = 0;
    if (dir.statFile(io, publication.current_manifest_file, .{})) |stat| {
        const bytes = allocator.alloc(u8, @intCast(stat.size)) catch return report;
        const read = dir.readFile(io, publication.current_manifest_file, bytes) catch return report;
        const metadata = manifest.decode(read) catch return report;
        bound[0] = metadata.documents_file;
        bound[1] = metadata.lexical_file;
        bound[2] = metadata.source_file;
        bound_count = 3;
        if (metadata.filename) |f| {
            bound[3] = f.catalog_file;
            bound[4] = f.lexical_file;
            bound_count = 5;
        }
        if (metadata.state) |state| {
            bound[bound_count] = state.file;
            bound_count += 1;
        }
        const profile = manifest.profileBinding(allocator, metadata.meta) catch return report;
        if (profile) |binding| {
            bound[bound_count] = binding.file;
            bound_count += 1;
        }
    } else |_| {}
    for (found[0..count]) |*name| {
        var is_bound = false;
        for (bound[0..bound_count]) |one| if (std.mem.eql(u8, one, name)) {
            is_bound = true;
        };
        if (is_bound) continue;
        // A lookup that does not follow links, again, right before the unlink.
        const stat = dir.statFile(io, name, .{ .follow_symlinks = false }) catch continue;
        if (stat.kind != .file) continue;
        if (@import("builtin").is_test and test_sweep_unlink_fails) {
            report.failed += 1;
            continue;
        }
        if (dir.deleteFile(io, name)) |_| report.removed += 1 else |_| report.failed += 1;
    }
    return report;
}

/// The writer lease, and with it the sweep of the engine's leftover temporaries.
pub fn acquireWriter(dir: std.Io.Dir, io: std.Io) !?WriterLease {
    var report: SweepReport = .{};
    return acquireWriterReporting(dir, io, &report);
}

/// `acquireWriter`, with the sweep's counts left in `report` (S6-T45 ruling 7:
/// the opt-in stage output says how many leftovers were removed and how many
/// could not be).
pub fn acquireWriterReporting(dir: std.Io.Dir, io: std.Io, report: *SweepReport) !?WriterLease {
    const lease = (try tryAcquireWriter(dir, io)) orelse return null;
    report.* = sweepTemporaries(dir, io);
    return lease;
}

pub fn tryAcquireWriter(dir: std.Io.Dir, io: std.Io) !?WriterLease {
    const file = try dir.createFile(io, writer_lock_file, .{ .read = true, .truncate = false });
    errdefer file.close(io);
    if (!try file.tryLock(io, .exclusive)) {
        file.close(io);
        return null;
    }
    return .{ .file = file };
}

pub fn publishSerialized(
    dir: std.Io.Dir,
    io: std.Io,
    manifest_encoded: []const u8,
    documents_encoded: []const u8,
    lexical_encoded: []const u8,
) !void {
    var lease = (try acquireWriter(dir, io)) orelse return error.WriterBusy;
    defer lease.release(io);
    try requireCallerNumberAboveFloor(std.heap.page_allocator, dir, io, manifest_encoded);
    try publication.publish(dir, io, manifest_encoded, documents_encoded, lexical_encoded);
}

/// S6-T21 (decision 0004): the serialized publishes carry their caller's
/// number in `manifest_encoded` (the importer, `init-demo`); it must be above
/// the directory's highest trace (`generation_alloc.requireAboveFloor`). Called
/// under the writer lease, before any link. A manifest that does not decode is
/// left to the publish, which refuses it as before.
fn requireCallerNumberAboveFloor(allocator: std.mem.Allocator, dir: std.Io.Dir, io: std.Io, manifest_encoded: []const u8) !void {
    const metadata = manifest.decode(manifest_encoded) catch return;
    try generation_alloc.requireAboveFloor(allocator, io, dir, metadata.generation);
}

/// Classify generation files without deleting anything. Orphans may still be
/// held by readers of an older immutable manifest, so cleanup requires an
/// external retention/lease policy. `MANIFEST`, `WRITER.LOCK`, and
/// `INDEX-STATE.json` (S1-T4 criterion 3, round-B non-blocking finding 3)
/// are all known, non-generation files and never counted under
/// `unknown_files`: an incrementally indexed directory's own bookkeeping
/// file is not an operator-facing anomaly.
pub fn scan(
    iterable_dir: std.Io.Dir,
    io: std.Io,
    manifest_buffer: []u8,
    documents_buffer: []u8,
    lexical_buffer: []u8,
) !ScanReport {
    // S6-T13: only a missing `MANIFEST` means "no current generation". A
    // `MANIFEST` whose documents or lexical file is missing returns that
    // error (`FileNotFound`), as an invalid one returns its own; before, every
    // `FileNotFound` was taken for a missing `MANIFEST` and the current
    // generation's remaining files were reported as orphans.
    const current_metadata: ?manifest.Manifest = if (iterable_dir.readFile(io, publication.current_manifest_file, manifest_buffer)) |manifest_encoded| blk: {
        const metadata = try manifest.decode(manifest_encoded);
        const documents_encoded = try iterable_dir.readFile(io, metadata.documents_file, documents_buffer);
        const lexical_encoded = try iterable_dir.readFile(io, metadata.lexical_file, lexical_buffer);
        try manifest.validateSnapshot(metadata, documents_encoded, lexical_encoded);
        break :blk metadata;
    } else |err| switch (err) {
        error.FileNotFound => null,
        else => return err,
    };
    var report = ScanReport{
        .current_generation = if (current_metadata) |metadata| metadata.generation else null,
        .current_files = 0,
        .orphan_document_files = 0,
        .orphan_lexical_files = 0,
        .unknown_files = 0,
    };

    var iterator = iterable_dir.iterate();
    while (try iterator.next(io)) |entry| {
        if (entry.kind != .file) continue;
        if (std.mem.eql(u8, entry.name, publication.current_manifest_file) or
            std.mem.eql(u8, entry.name, writer_lock_file) or
            std.mem.eql(u8, entry.name, incremental_state.state_file)) continue;
        if (current_metadata) |metadata| {
            if (std.mem.eql(u8, entry.name, metadata.documents_file) or
                std.mem.eql(u8, entry.name, metadata.lexical_file))
            {
                report.current_files += 1;
                continue;
            }
            if (metadata.filename) |f| {
                if (std.mem.eql(u8, entry.name, f.catalog_file) or std.mem.eql(u8, entry.name, f.lexical_file)) {
                    report.current_filename_files += 1;
                    continue;
                }
            }
            if (metadata.hasSource() and std.mem.eql(u8, entry.name, metadata.source_file)) {
                report.current_source_files += 1;
                continue;
            }
            if (metadata.state) |state| if (std.mem.eql(u8, entry.name, state.file)) {
                report.current_state_files += 1;
                continue;
            };
        }
        if (profileGeneration(entry.name)) |number| {
            if (current_metadata) |metadata| if (number == metadata.generation) {
                report.current_profile_files += 1;
                continue;
            };
            if (current_metadata != null and number < current_metadata.?.generation) report.superseded_profile_files += 1 else report.orphan_profile_files += 1;
            continue;
        }
        if (stateGeneration(entry.name)) |number| {
            if (current_metadata != null and number < current_metadata.?.generation) report.superseded_state_files += 1 else report.orphan_state_files += 1;
            continue;
        }
        if (filenameGeneration(entry.name)) |number| {
            if (current_metadata != null and number < current_metadata.?.generation) report.superseded_filename_files += 1 else report.orphan_filename_files += 1;
            continue;
        }
        if (std.mem.endsWith(u8, entry.name, source_suffix)) {
            const older = if (current_metadata) |metadata|
                (if (sourceGeneration(entry.name)) |number| number < metadata.generation else false)
            else
                false;
            if (older) report.superseded_source_files += 1 else report.orphan_source_files += 1;
            continue;
        }
        const superseded = if (current_metadata) |metadata|
            (if (sectionGeneration(entry.name)) |number| number < metadata.generation else false)
        else
            false;
        if (std.mem.endsWith(u8, entry.name, ".hybseg")) {
            if (superseded) report.superseded_document_files += 1 else report.orphan_document_files += 1;
        } else if (std.mem.endsWith(u8, entry.name, ".hyblex")) {
            if (superseded) report.superseded_lexical_files += 1 else report.orphan_lexical_files += 1;
        } else {
            report.unknown_files += 1;
        }
    }
    return report;
}

test "writer lease serializes publication attempts" {
    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    var first = (try tryAcquireWriter(tmp.dir, io)).?;
    defer first.release(io);
    try std.testing.expect((try tryAcquireWriter(tmp.dir, io)) == null);
    first.release(io);
    var second = (try tryAcquireWriter(tmp.dir, io)).?;
    second.release(io);
}

test "scanner distinguishes current generation and conservative orphans" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const io = std.testing.io;

    const documents = [_]@import("hybrid.zig").Document{.{ .id = "one", .text = "search evidence" }};
    var document_storage: [256]u8 = undefined;
    const documents_encoded = try @import("segment.zig").encode(&documents, &document_storage);
    var terms: [8]@import("postings.zig").TermEntry = undefined;
    var posting_storage: [8]@import("postings.zig").Posting = undefined;
    var lengths: [1]u32 = undefined;
    var fills: [8]usize = undefined;
    const index = try @import("postings.zig").build(&documents, &terms, &posting_storage, &lengths, &fills);
    var lexical_storage: [512]u8 = undefined;
    const lexical_encoded = try @import("lexical_segment.zig").encode(index, &lexical_storage);
    const metadata = try manifest.create(1, "ascii-v1", "none", "documents-1.hybseg", "lexical-1.hyblex", documents_encoded, lexical_encoded);
    var manifest_storage: [512]u8 = undefined;
    const manifest_encoded = try manifest.encode(metadata, &manifest_storage);
    try publishSerialized(tmp.dir, io, manifest_encoded, documents_encoded, lexical_encoded);

    try tmp.dir.writeFile(io, .{ .sub_path = "documents-0.hybseg", .data = "orphan" });
    try tmp.dir.writeFile(io, .{ .sub_path = "lexical-0.hyblex", .data = "orphan" });
    try tmp.dir.writeFile(io, .{ .sub_path = "README.txt", .data = "unknown" });
    // A leftover at or past the current generation (crash orphan) stays an
    // orphan.
    try tmp.dir.writeFile(io, .{ .sub_path = "documents-7.hybseg", .data = "orphan" });

    var manifest_read: [512]u8 = undefined;
    var document_read: [256]u8 = undefined;
    var lexical_read: [512]u8 = undefined;
    const report = try scan(tmp.dir, io, &manifest_read, &document_read, &lexical_read);
    try std.testing.expectEqual(@as(?u64, 1), report.current_generation);
    try std.testing.expectEqual(@as(usize, 2), report.current_files);
    // Generation 0 is older than the current generation 1: superseded, not
    // an orphan (S2-T5).
    try std.testing.expectEqual(@as(usize, 1), report.orphan_document_files);
    try std.testing.expectEqual(@as(usize, 0), report.orphan_lexical_files);
    try std.testing.expectEqual(@as(usize, 1), report.superseded_document_files);
    try std.testing.expectEqual(@as(usize, 1), report.superseded_lexical_files);
    try std.testing.expectEqual(@as(usize, 1), report.unknown_files);
}

test "scanner does not count INDEX-STATE.json as an unknown file" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const io = std.testing.io;

    const documents = [_]@import("hybrid.zig").Document{.{ .id = "one", .text = "search evidence" }};
    var document_storage: [256]u8 = undefined;
    const documents_encoded = try @import("segment.zig").encode(&documents, &document_storage);
    var terms: [8]@import("postings.zig").TermEntry = undefined;
    var posting_storage: [8]@import("postings.zig").Posting = undefined;
    var lengths: [1]u32 = undefined;
    var fills: [8]usize = undefined;
    const index = try @import("postings.zig").build(&documents, &terms, &posting_storage, &lengths, &fills);
    var lexical_storage: [512]u8 = undefined;
    const lexical_encoded = try @import("lexical_segment.zig").encode(index, &lexical_storage);
    const metadata = try manifest.create(1, "analyzer-v2", "none", "documents-1.hybseg", "lexical-1.hyblex", documents_encoded, lexical_encoded);
    var manifest_storage: [512]u8 = undefined;
    const manifest_encoded = try manifest.encode(metadata, &manifest_storage);
    try publishSerialized(tmp.dir, io, manifest_encoded, documents_encoded, lexical_encoded);

    try incremental_state.save(io, tmp.dir, std.testing.allocator, .{
        .generation = 1,
        .analyzer_id = "analyzer-v2",
        .files = &.{},
    });

    var manifest_read: [512]u8 = undefined;
    var document_read: [256]u8 = undefined;
    var lexical_read: [512]u8 = undefined;
    const report = try scan(tmp.dir, io, &manifest_read, &document_read, &lexical_read);
    try std.testing.expectEqual(@as(usize, 0), report.unknown_files);
}

test "scanner treats generation files as orphans when no manifest exists" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const io = std.testing.io;
    try tmp.dir.writeFile(io, .{ .sub_path = "documents-9.hybseg", .data = "orphan" });
    try tmp.dir.writeFile(io, .{ .sub_path = "lexical-9.hyblex", .data = "orphan" });

    var manifest_read: [128]u8 = undefined;
    var document_read: [128]u8 = undefined;
    var lexical_read: [128]u8 = undefined;
    const report = try scan(tmp.dir, io, &manifest_read, &document_read, &lexical_read);
    try std.testing.expectEqual(@as(?u64, null), report.current_generation);
    try std.testing.expectEqual(@as(usize, 1), report.orphan_document_files);
    try std.testing.expectEqual(@as(usize, 1), report.orphan_lexical_files);
}

test "pruning removes superseded source sections and scan counts them apart (S3-T1)" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const io = std.testing.io;
    inline for (.{ "documents-1.hybseg", "lexical-1.hyblex", "source-1.hybsrc", "documents-2.hybseg", "lexical-2.hyblex", "source-2.hybsrc", "source-3.hybsrc", "source-9.hybsrc", "source-04.hybsrc" }) |name| {
        try tmp.dir.writeFile(io, .{ .sub_path = name, .data = "x" });
    }
    const report = pruneSupersededWithSource(std.testing.allocator, tmp.dir, io, 2, 3, "documents-3.hybseg", "lexical-3.hyblex", "source-3.hybsrc");
    try std.testing.expectEqual(@as(usize, 2), report.deleted);
    try std.testing.expectEqual(@as(usize, 1), report.deleted_source);
    try std.testing.expectEqual(@as(usize, 0), report.failed);
    inline for (.{ "documents-1.hybseg", "lexical-1.hyblex", "source-1.hybsrc" }) |gone| {
        try std.testing.expectError(error.FileNotFound, tmp.dir.statFile(io, gone, .{}));
    }
    inline for (.{ "source-2.hybsrc", "source-3.hybsrc", "source-9.hybsrc", "source-04.hybsrc" }) |kept| {
        _ = try tmp.dir.statFile(io, kept, .{});
    }
    try std.testing.expectEqual(@as(?u64, 12), sourceGeneration("source-12.hybsrc"));
    try std.testing.expectEqual(@as(?u64, null), sourceGeneration("source-012.hybsrc"));
    try std.testing.expectEqual(@as(?u64, null), sourceGeneration("documents-1.hybseg"));
}

pub fn publishSerializedWithFilenameKeeping(allocator: std.mem.Allocator, dir: std.Io.Dir, io: std.Io, manifest_encoded: []const u8, documents_encoded: []const u8, lexical_encoded: []const u8, catalog: []const u8, filename_lexical: []const u8, keep: ?usize) !PruneReport {
    var lease = (try acquireWriter(dir, io)) orelse return error.WriterBusy;
    defer lease.release(io);
    try requireCallerNumberAboveFloor(allocator, dir, io, manifest_encoded);
    return publishLeasedKeepingWithExtras(allocator, dir, io, manifest_encoded, documents_encoded, lexical_encoded, null, catalog, filename_lexical, null, keep);
}
