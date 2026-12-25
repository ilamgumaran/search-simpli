//! S6-T38 ruling 9 to 11: the scratch files of a write.
//!
//! A write over an existing index builds the new generation's large sections
//! (the merged lexical section, the documents section) and used to hold each
//! whole in memory until the publish copied it into the index folder. Here a
//! section is written, as it is produced, into a file of the folder.
//!
//! **The merge's three parts are unlinked as soon as they are open** (the
//! descriptor, then the mapping, keep them alive: a writer that is killed
//! leaves no file and no name that a reader, a prune or a host can see).
//!
//! **The two sections keep a name** (S6-T39): each is created `exclusive` under
//! a temporary name of `ss-tmp-<16 hex>.part`, written once with its checksum
//! last, mapped read-only (the mapping is made while the descriptor is open;
//! the descriptor is then kept, not closed), and handed to the publish, which
//! checks the mapping like a byte string, syncs the file through the held
//! descriptor and renames it into place: the bytes are written to storage once
//! and the space is needed once. The mapping is of clean file pages: it is not
//! the process's footprint. A kill can leave such a name (the next write's
//! sweep removes it, `lifecycle.sweepTemporaries`).
//!
//! Nothing here is an error to the write. A scratch that cannot be created,
//! written (no space) or mapped is `error.ScratchUnavailable`, and the caller
//! builds the section in memory as before. The mappings, the held descriptors
//! and any name the publish did not rename are released by `Scratch.release`,
//! which the write calls right after the publish and on every other way out; a
//! writer that did not hand its file over removes its own name in `deinit`.
//!
//! The files are the writer's own and private to the call: the folder is the
//! one directory the engine knows it may write, created under the writer's lock.
const std = @import("std");
const engine_module = @import("engine.zig");
const snapshot_open = @import("snapshot_open.zig");

pub const Error = error{ScratchUnavailable};

/// S6-T39 ruling 8: the one shape of every temporary file the engine creates
/// in an index folder: `ss-tmp-`, 16 lower-case hexadecimal digits, `.part`.
/// The publish's temporaries, the merge parts (before their unlink) and the
/// two named section files all take it; no bare 16-digit name is made any more
/// (0.13.7 and earlier made those and the engine never removes them).
pub const temp_prefix = "ss-tmp-";
pub const temp_suffix = ".part";
pub const temp_name_len = temp_prefix.len + 16 + temp_suffix.len;

pub fn makeTempName(io: std.Io) [temp_name_len]u8 {
    var random_integer: u64 = undefined;
    io.random(std.mem.asBytes(&random_integer));
    var name: [temp_name_len]u8 = undefined;
    @memcpy(name[0..temp_prefix.len], temp_prefix);
    @memcpy(name[temp_prefix.len..][0..16], &std.fmt.hex(random_integer));
    @memcpy(name[temp_prefix.len + 16 ..], temp_suffix);
    return name;
}

/// Whether the **whole** name has the shape (byte for byte, lower case only).
pub fn isTempName(name: []const u8) bool {
    if (name.len != temp_name_len) return false;
    if (!std.mem.startsWith(u8, name, temp_prefix) or !std.mem.endsWith(u8, name, temp_suffix)) return false;
    for (name[temp_prefix.len..][0..16]) |c| {
        if (!((c >= '0' and c <= '9') or (c >= 'a' and c <= 'f'))) return false;
    }
    return true;
}

/// A platform with neither `mmap` nor an unlink of an open file has no scratch
/// (the write holds its sections in memory there).
pub const supported = switch (@import("builtin").os.tag) {
    .windows, .wasi, .freestanding => false,
    else => true,
};

/// The bytes a `Writer` holds before it writes them out.
pub const piece_bytes: usize = 256 * 1024;

/// Test builds only: which steps of making a scratch file are refused, as a
/// full disk (`write`), a file system that will not give a file (`create`), a
/// failed seal (`seal`: the positional write of the checksum) or an address
/// space that cannot map (`map`) would. Read only when `builtin.is_test`.
pub const Step = enum(usize) { create, write, seal, map };
pub var test_refuse: [4]bool = .{ false, false, false, false };
/// Test builds only: the refusals apply to the scratch files made from this
/// one on (counted from the last `Scratch.init`), so a test can let the
/// lexical section's files through and refuse the documents'.
pub var test_refuse_from_file: usize = 0;
/// Test builds only: when set, the refusal of `write` happens at the first
/// write out after this many bytes were written to the file, so a failure
/// comes in the middle of a section and not only at its start.
pub var test_refuse_write_after: u64 = 0;
/// Test builds only: called right after a scratch file was created and
/// unlinked, so a test can list the folder where the file would be visible if
/// it had a name.
pub var test_after_create: ?*const fn () void = null;
/// Test builds only: called after a scratch file was created and before it is
/// unlinked, with the directory the file was made in, so a test can list the
/// index folder at the one moment the file has a name there (S6-T38 ruling 36:
/// the scratch is made in the index folder and nowhere else).
pub var test_before_unlink: ?*const fn (std.Io.Dir) void = null;
/// Test builds only: called at the end of a `Scratch.release` that unmapped
/// something, so a test can ask at the release itself (S6-T38 ruling 31) how
/// many scratch mappings are still living (`test_live_mappings`).
pub var test_after_release: ?*const fn () void = null;
/// Test builds only: scratch files made since the last `Scratch.init`.
pub var test_files_made: usize = 0;
/// Test builds only: scratch files created and not yet closed.
pub var test_files_open: usize = 0;
/// Test builds only (S6-T72): the scratch mappings that are living: raised
/// where `Writer.finish` maps one, lowered by `unmap`, through which every
/// scratch range is unmapped. A count, and not a question to the system about
/// the addresses, which a later mapping may have been given.
pub var test_live_mappings: usize = 0;
/// Test builds only (S6-T39 ruling 14): bytes written into the folder by named
/// section files (the merge's output, once), by the publish's own temporaries
/// (what it copies), and by the unlinked merge parts.
pub var test_named_bytes: u64 = 0;
pub var test_publish_bytes: u64 = 0;
pub var test_part_bytes: u64 = 0;
/// Test builds only: the publish's `fsync` of a named section is refused as a
/// full disk would (error.NoSpaceLeft).
pub var test_refuse_named_sync: bool = false;
/// Test builds only (S6-T41 ruling 14): the real file syncs of the publish,
/// counted, and the N-th (1-based, 0 = none) made to fail with `InputOutput`.
pub var test_file_syncs: usize = 0;
pub var test_fail_file_sync_at: usize = 0;
/// Test builds only (S6-T39 ruling 13): the steps of a named section file's
/// life, each reported with the file's name right after it: made, written
/// (sealed and mapped), synced and renamed (the last two by the publish), so a
/// test can place a failure or a kill at each. `checked` (S6-T41) is the
/// moment after the publish's identity check of the name and before its rename.
pub const Point = enum { created, written, synced, renamed, checked };
pub var test_at_point: ?*const fn (Point, [temp_name_len]u8) void = null;

/// Unmaps a scratch range (empty: nothing to do). Every unmap of a range
/// `Writer.finish` mapped comes through here.
pub fn unmap(range: engine_module.MappedBytes) void {
    snapshot_open.unmap(range);
    if (@import("builtin").is_test and range.len != 0) _ = @atomicRmw(usize, &test_live_mappings, .Sub, 1, .monotonic);
}

fn refused(step: Step, file_index: usize) bool {
    if (!@import("builtin").is_test) return false;
    return test_refuse[@intFromEnum(step)] and file_index >= test_refuse_from_file;
}

/// One write's scratch: the directory the files are made in, and the mappings
/// the write keeps until its publish has read them.
/// S6-T39 ruling 7 and 9: a section file that keeps its name from its creation
/// to the publish, which syncs it through `file` (the descriptor the write
/// holds) and renames it into place. Known by identity (the inode and the size
/// of the open descriptor; the name is a regular file of the index folder, so
/// the device is the folder's): if the name no longer names that file the
/// publish copies from `range` instead.
pub const Named = struct {
    pub const State = enum { free, pending, renamed };
    name: [temp_name_len]u8 = undefined,
    file: ?std.Io.File = null,
    inode: std.Io.File.INode = 0,
    size: u64 = 0,
    range: engine_module.MappedBytes = &.{},
    state: State = .free,
};

pub const Scratch = struct {
    io: std.Io,
    dir: std.Io.Dir,
    kept: [4]engine_module.MappedBytes = .{ &.{}, &.{}, &.{}, &.{} },
    named: [2]Named = .{ .{}, .{} },

    pub fn init(io: std.Io, dir: std.Io.Dir) Scratch {
        if (@import("builtin").is_test) {
            test_files_made = 0;
        }
        return .{ .io = io, .dir = dir };
    }

    /// The pending named file whose mapping is exactly `bytes`.
    pub fn takeNamed(scratch: *Scratch, bytes: []const u8) ?*Named {
        if (bytes.len == 0) return null;
        for (&scratch.named) |*entry| {
            if (entry.state == .pending and entry.range.ptr == bytes.ptr and entry.range.len == bytes.len) return entry;
        }
        return null;
    }

    fn keepNamed(scratch: *Scratch, entry: Named) void {
        for (&scratch.named) |*slot| {
            if (slot.state == .free) {
                slot.* = entry;
                return;
            }
        }
        unreachable; // a write keeps its two sections
    }

    /// Unmap everything kept, unlink every named file the publish did not
    /// rename and close the descriptors held. Idempotent.
    pub fn release(scratch: *Scratch) void {
        var unmapped = false;
        for (&scratch.named) |*entry| {
            if (entry.state == .free) continue;
            if (entry.state == .pending) scratch.dir.deleteFile(scratch.io, &entry.name) catch {};
            if (entry.file) |file| {
                file.close(scratch.io);
                if (@import("builtin").is_test) _ = @atomicRmw(usize, &test_files_open, .Sub, 1, .monotonic);
            }
            if (entry.range.len != 0) {
                unmap(entry.range);
                unmapped = true;
            }
            entry.* = .{};
        }
        for (&scratch.kept) |*range| {
            if (range.len != 0) {
                unmap(range.*);
                unmapped = true;
            }
            range.* = &.{};
        }
        if (@import("builtin").is_test) if (unmapped) if (test_after_release) |hook| hook();
    }

    fn keep(scratch: *Scratch, range: engine_module.MappedBytes) void {
        for (&scratch.kept) |*slot| {
            if (slot.len == 0) {
                slot.* = range;
                return;
            }
        }
        // Not reachable: a write keeps its two sections. A range with no
        // slot would stay mapped, so it is unmapped and the section lost.
        unreachable;
    }
};

/// A bounded-buffer writer of one scratch file that hashes what it writes
/// (XXH3-64, as the sections' own checksums), so a section's checksum is
/// known without reading it again.
pub const Writer = struct {
    scratch: *Scratch,
    file: ?std.Io.File,
    buffer: []u8,
    fill: usize = 0,
    total: u64 = 0,
    written_out: u64 = 0,
    index: usize,
    hash: ?std.hash.XxHash3 = null,
    named: bool = false,
    handed: bool = false,
    name: [temp_name_len]u8 = undefined,

    /// A new scratch file in the folder, unlinked at once.
    pub fn create(scratch: *Scratch) Error!Writer {
        return createMode(scratch, false);
    }

    /// S6-T39: a scratch file that keeps its name until the publish renames it
    /// (or the write releases the scratch).
    pub fn createNamed(scratch: *Scratch) Error!Writer {
        return createMode(scratch, true);
    }

    fn createMode(scratch: *Scratch, named: bool) Error!Writer {
        if (!supported) return error.ScratchUnavailable;
        const index = if (@import("builtin").is_test) blk: {
            defer test_files_made += 1;
            break :blk test_files_made;
        } else 0;
        if (refused(.create, index)) return error.ScratchUnavailable;
        var tries: usize = 0;
        var created_name: [temp_name_len]u8 = undefined;
        const file = while (true) : (tries += 1) {
            if (tries == 8) return error.ScratchUnavailable;
            const name = makeTempName(scratch.io);
            const created = scratch.dir.createFile(scratch.io, &name, .{ .exclusive = true, .read = true }) catch |err| switch (err) {
                error.PathAlreadyExists => continue,
                else => return error.ScratchUnavailable,
            };
            if (@import("builtin").is_test) if (test_before_unlink) |hook| hook(scratch.dir);
            // Unlinked as soon as it is open: from here on it has no name
            // (a named section file keeps it).
            if (!named) scratch.dir.deleteFile(scratch.io, &name) catch {
                created.close(scratch.io);
                return error.ScratchUnavailable;
            };
            created_name = name;
            break created;
        };
        const buffer = std.heap.page_allocator.alloc(u8, piece_bytes) catch {
            file.close(scratch.io);
            if (named) scratch.dir.deleteFile(scratch.io, &created_name) catch {};
            return error.ScratchUnavailable;
        };
        if (@import("builtin").is_test) {
            _ = @atomicRmw(usize, &test_files_open, .Add, 1, .monotonic);
            if (test_after_create) |hook| hook();
            if (named) if (test_at_point) |hook| hook(.created, created_name);
        }
        return .{ .scratch = scratch, .file = file, .buffer = buffer, .index = index, .named = named, .name = created_name };
    }

    /// Close the file and free the buffer, if `finish` has not. Idempotent.
    pub fn deinit(w: *Writer) void {
        // A named file that was not handed to the scratch is the writer's to
        // remove (every way out of the write that built it).
        if (w.named and !w.handed) {
            w.scratch.dir.deleteFile(w.scratch.io, &w.name) catch {};
            w.handed = true;
        }
        if (w.file) |file| {
            file.close(w.scratch.io);
            w.file = null;
            if (@import("builtin").is_test) _ = @atomicRmw(usize, &test_files_open, .Sub, 1, .monotonic);
        }
        if (w.buffer.len != 0) {
            std.heap.page_allocator.free(w.buffer);
            w.buffer = &.{};
        }
    }

    /// From here on the bytes written are hashed: `prefix` (the section's
    /// header without its checksum) first, which is itself written by `put`
    /// before or after.
    pub fn startHash(w: *Writer, prefix: []const u8) void {
        var state = std.hash.XxHash3.init(0);
        state.update(prefix);
        w.hash = state;
    }

    fn writeOut(w: *Writer, bytes: []const u8) Error!void {
        if (bytes.len == 0) return;
        if (@import("builtin").is_test) {
            if (refused(.write, w.index) and w.written_out >= test_refuse_write_after) return error.ScratchUnavailable;
        }
        const file = w.file orelse return error.ScratchUnavailable;
        if (w.hash) |*state| state.update(bytes);
        file.writeStreamingAll(w.scratch.io, bytes) catch return error.ScratchUnavailable;
        w.written_out += bytes.len;
        if (@import("builtin").is_test) {
            if (w.named) test_named_bytes += bytes.len else test_part_bytes += bytes.len;
        }
    }

    pub fn flush(w: *Writer) Error!void {
        if (w.fill == 0) return;
        const pending = w.fill;
        w.fill = 0;
        try w.writeOut(w.buffer[0..pending]);
    }

    pub fn put(w: *Writer, bytes: []const u8) Error!void {
        w.total += bytes.len;
        if (bytes.len >= w.buffer.len) {
            try w.flush();
            return w.writeOut(bytes);
        }
        if (bytes.len > w.buffer.len - w.fill) try w.flush();
        @memcpy(w.buffer[w.fill..][0..bytes.len], bytes);
        w.fill += bytes.len;
    }

    /// The varint's bytes are written straight into the buffer when it has
    /// room (the common case: one call per posting), else through `put`.
    /// Returns the number of bytes written.
    pub fn varint(w: *Writer, value: u32) Error!usize {
        if (w.buffer.len - w.fill < 5) try w.flush();
        var n: usize = 0;
        var remaining = value;
        const out = w.buffer[w.fill..];
        while (remaining >= 0x80) : (remaining >>= 7) {
            out[n] = @as(u8, @truncate(remaining)) | 0x80;
            n += 1;
        }
        out[n] = @truncate(remaining);
        n += 1;
        w.fill += n;
        w.total += n;
        return n;
    }

    /// Write what is held, optionally write the checksum (`seal_at`: where in
    /// the file the 8 bytes go; only after `startHash`), map the whole file
    /// read-only, close the descriptor and give the buffer back. The result is
    /// empty when nothing was written. A mapping is the caller's to unmap
    /// (`unmap`), or `keep`s for `Scratch.release`.
    pub fn finish(w: *Writer, seal_at: ?u64, keep: bool) Error!engine_module.MappedBytes {
        defer w.deinit();
        try w.flush();
        const file = w.file orelse return error.ScratchUnavailable;
        if (seal_at) |at| {
            if (refused(.seal, w.index)) return error.ScratchUnavailable;
            var tail: [8]u8 = undefined;
            std.mem.writeInt(u64, &tail, w.hash.?.final(), .little);
            file.writePositionalAll(w.scratch.io, &tail, at) catch return error.ScratchUnavailable;
        }
        if (w.total == 0) return &.{};
        if (refused(.map, w.index)) return error.ScratchUnavailable;
        const length = std.math.cast(usize, w.total) orelse return error.ScratchUnavailable;
        const range = snapshot_open.mapReadOnly(file.handle, length) orelse return error.ScratchUnavailable;
        if (@import("builtin").is_test) _ = @atomicRmw(usize, &test_live_mappings, .Add, 1, .monotonic);
        if (w.named) {
            // Mapped; the descriptor stays open (the publish syncs it) and the
            // file keeps its name. Handed to the scratch from here.
            const stat = file.stat(w.scratch.io) catch {
                unmap(range);
                return error.ScratchUnavailable;
            };
            w.scratch.keepNamed(.{ .name = w.name, .file = file, .inode = stat.inode, .size = w.total, .range = range, .state = .pending });
            w.file = null; // the scratch closes it (and counts it) at the release
            w.handed = true;
            if (@import("builtin").is_test) if (test_at_point) |hook| hook(.written, w.name);
        } else if (keep) w.scratch.keep(range);
        return range;
    }
};
