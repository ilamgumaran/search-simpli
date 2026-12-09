//! S6-T38 ruling 9 to 11: the scratch files of a write.
//!
//! A write over an existing index builds the new generation's large sections
//! (the merged lexical section, the documents section) and used to hold each
//! whole in memory until the publish copied it into the index folder. Here a
//! section is written, as it is produced, into a file of the folder that is
//! **unlinked as soon as it is open** (the descriptor, then the mapping, keep
//! it alive: a writer that is killed leaves no file and no name that a reader,
//! a prune or a host can see), and the finished file is handed to the
//! **unchanged** publish as a read-only mapping, which checksums and copies it
//! exactly as it does a byte string. The mapping is of clean file pages: it is
//! not the process's footprint.
//!
//! Nothing here is an error to the write. A scratch that cannot be created,
//! written (no space) or mapped is `error.ScratchUnavailable`, and the caller
//! builds the section in memory as before. The mappings the write keeps for
//! the publish are released by `Scratch.release`, which the write calls right
//! after the publish and on every other way out; every descriptor is closed
//! before the file's mapping is made, or by `Writer.deinit`.
//!
//! The scratch files are the writer's own and private to the call: the folder
//! is the one directory the engine knows it may write, created under the
//! writer's lock, and no host duty grows (a host keeps nothing of its own at
//! these names; the names are random and live for microseconds).
const std = @import("std");
const engine_module = @import("engine.zig");
const snapshot_open = @import("snapshot_open.zig");

pub const Error = error{ScratchUnavailable};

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
/// something, with nothing allocated since the unmaps, so a test can ask the
/// system whether the ranges are still mapped where the answer cannot be
/// disturbed by a later mapping (S6-T38 ruling 31).
pub var test_after_release: ?*const fn () void = null;
/// Test builds only: scratch files made since the last `Scratch.init`.
pub var test_files_made: usize = 0;
/// Test builds only: scratch files created and not yet closed.
pub var test_files_open: usize = 0;
/// Test builds only: every range mapped since the last `Scratch.init`, so a
/// test can ask the system whether it is still mapped.
pub var test_ranges: [16]engine_module.MappedBytes = @splat(&.{});
pub var test_range_count: usize = 0;

fn refused(step: Step, file_index: usize) bool {
    if (!@import("builtin").is_test) return false;
    return test_refuse[@intFromEnum(step)] and file_index >= test_refuse_from_file;
}

/// One write's scratch: the directory the files are made in, and the mappings
/// the write keeps until its publish has read them.
pub const Scratch = struct {
    io: std.Io,
    dir: std.Io.Dir,
    kept: [4]engine_module.MappedBytes = .{ &.{}, &.{}, &.{}, &.{} },

    pub fn init(io: std.Io, dir: std.Io.Dir) Scratch {
        if (@import("builtin").is_test) {
            test_files_made = 0;
            test_range_count = 0;
        }
        return .{ .io = io, .dir = dir };
    }

    /// Unmap everything kept. Idempotent.
    pub fn release(scratch: *Scratch) void {
        var unmapped = false;
        for (&scratch.kept) |*range| {
            if (range.len != 0) {
                snapshot_open.unmap(range.*);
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

    /// A new scratch file in the folder, unlinked at once.
    pub fn create(scratch: *Scratch) Error!Writer {
        if (!supported) return error.ScratchUnavailable;
        const index = if (@import("builtin").is_test) blk: {
            defer test_files_made += 1;
            break :blk test_files_made;
        } else 0;
        if (refused(.create, index)) return error.ScratchUnavailable;
        var tries: usize = 0;
        const file = while (true) : (tries += 1) {
            if (tries == 8) return error.ScratchUnavailable;
            var random_integer: u64 = undefined;
            scratch.io.random(std.mem.asBytes(&random_integer));
            const name = std.fmt.hex(random_integer);
            const created = scratch.dir.createFile(scratch.io, &name, .{ .exclusive = true, .read = true }) catch |err| switch (err) {
                error.PathAlreadyExists => continue,
                else => return error.ScratchUnavailable,
            };
            if (@import("builtin").is_test) if (test_before_unlink) |hook| hook(scratch.dir);
            // Unlinked as soon as it is open: from here on it has no name.
            scratch.dir.deleteFile(scratch.io, &name) catch {
                created.close(scratch.io);
                return error.ScratchUnavailable;
            };
            break created;
        };
        const buffer = std.heap.page_allocator.alloc(u8, piece_bytes) catch {
            file.close(scratch.io);
            return error.ScratchUnavailable;
        };
        if (@import("builtin").is_test) {
            test_files_open += 1;
            if (test_after_create) |hook| hook();
        }
        return .{ .scratch = scratch, .file = file, .buffer = buffer, .index = index };
    }

    /// Close the file and free the buffer, if `finish` has not. Idempotent.
    pub fn deinit(w: *Writer) void {
        if (w.file) |file| {
            file.close(w.scratch.io);
            w.file = null;
            if (@import("builtin").is_test) test_files_open -= 1;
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
    /// (`snapshot_open.unmap`), or `keep`s for `Scratch.release`.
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
        if (@import("builtin").is_test and test_range_count < test_ranges.len) {
            test_ranges[test_range_count] = range;
            test_range_count += 1;
        }
        if (keep) w.scratch.keep(range);
        return range;
    }
};
