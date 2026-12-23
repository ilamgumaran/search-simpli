const engine_module = @import("core").api.engine;
const hybrid = @import("core").api.hybrid;
const postings = @import("core").api.postings;
const report = @import("operations").report;
const scoring = @import("core").api.scoring;
const service_module = @import("operations").service;
const ops = @import("operations").ops;
const apply = @import("core").api.apply;
const scope = @import("core").api.scope;
const snapshot_open = @import("core").api.snapshot_open;
const builtin = @import("builtin");
const std = @import("std");

/// S3-T4: what `searchd serve` was started with. The scope comes from the
/// command line (`--roots`, `--labels`): a request may narrow the roots but
/// never widen them. Without `--labels` the raw service keeps accepting a
/// request's `principal_labels` (bounded as before); with it, a request that
/// states them is refused. `apply_changes` exists only with `--allow-write`
/// (`--allow-file-reads` lets its `file` changes be read).
pub const Server = struct {
    caller: ops.Caller = .{ .request_labels = true },
    allow_write: bool = false,
    allow_file_reads: bool = false,
    /// The served index directory (`apply_changes` publishes into it).
    dir_path: ?[]const u8 = null,
    io: ?std.Io = null,
    /// S6-T33: where a write's working memory (the parsed request, the copy
    /// of it, the index being built) comes from, when the process wants it
    /// back at once: an allocator that unmaps on free (`main.zig` passes
    /// `std.heap.page_allocator`). Null: the request's own allocator, as
    /// before (the unit tests' testing allocator).
    write_allocator: ?std.mem.Allocator = null,
    /// Set by a successful `apply_changes`: the caller reopens the index so
    /// the next request reads the new generation.
    reopen: bool = false,
};

/// S3-T6: the scratch now lives with the operations (`ops.Workspaces`).
pub const Workspaces = ops.Workspaces;

/// S4-T6: one opened generation and the arena that holds what its open
/// keeps beside the exact blocks (S4-T9: the sections it reads and the
/// tables decoded from them are blocks from `gpa`, `snapshot_open.Allocators`,
/// freed by `close`). The arena is on the heap and never moves:
/// `snapshot_open.openScoped` keeps `arena.allocator()`, a pointer to this
/// arena, in the generation's `scope.Loads`, and the lazy loads (the source
/// section, the statistics groups, the position tables, the filename
/// sections) allocate through it for as long as the generation is served.
/// Before S4-T6 the server moved the arena by value into its own field and
/// freed the place it had been opened in, so every lazy load after an
/// `apply_changes` called through a freed `ArenaAllocator` (a crash in a
/// release build, `docs/tasks/S4-T6.md`). `close` releases the generation's
/// files and its memory; nothing of it may be used afterwards.
pub const Generation = struct {
    arena: *std.heap.ArenaAllocator,
    service: service_module.Service,
    workspaces: Workspaces,

    /// Open the current generation in `path`; everything from a new arena
    /// over `gpa`.
    pub fn open(gpa: std.mem.Allocator, io: std.Io, path: []const u8) !Generation {
        const arena = try gpa.create(std.heap.ArenaAllocator);
        arena.* = std.heap.ArenaAllocator.init(gpa);
        errdefer {
            arena.deinit();
            gpa.destroy(arena);
        }
        const a = arena.allocator();
        var dir = try std.Io.Dir.cwd().openDir(io, path, .{});
        defer dir.close(io);
        // S4-T9: the exact blocks from `gpa`, freed by `close`.
        const opened = try snapshot_open.openScopedWith(.{ .blocks = gpa, .arena = a }, io, dir);
        errdefer snapshot_open.close(opened.engine, opened.folder);
        const count = opened.engine.documents.len;
        return .{
            .arena = arena,
            .service = .{ .engine = opened.engine, .folder = opened.folder },
            .workspaces = .{
                .query_vector = try a.alloc(f32, opened.engine.vector_dimensions),
                .results = try a.alloc(hybrid.Result, count),
                .evidence = try a.alloc(engine_module.Evidence, count),
                .sources = try a.alloc(service_module.Source, count),
            },
        };
    }

    /// Release the files the open kept (the source and filename sections),
    /// its exact blocks (S4-T9) and the arena.
    pub fn close(generation: Generation, gpa: std.mem.Allocator) void {
        if (generation.service.folder) |folder| snapshot_open.close(generation.service.engine, folder);
        generation.arena.deinit();
        gpa.destroy(generation.arena);
    }
};

/// S6-T31: what identifies the `MANIFEST` a generation was opened from. A
/// publish replaces `MANIFEST` by rename, so the file at the path is a
/// different file afterwards: another inode, and (on a file system that
/// reuses inodes) another size or modification time in nanoseconds.
pub const ManifestIdentity = struct {
    inode: std.Io.File.INode,
    size: u64,
    mtime_ns: i96,

    pub fn of(stat: std.Io.File.Stat) ManifestIdentity {
        return .{ .inode = stat.inode, .size = stat.size, .mtime_ns = stat.mtime.nanoseconds };
    }

    pub fn eql(a: ManifestIdentity, b: ManifestIdentity) bool {
        return a.inode == b.inode and a.size == b.size and a.mtime_ns == b.mtime_ns;
    }
};

/// S6-T31: the server's state about the index it serves: the folder's path,
/// the opened generation (none while the index is not available), the
/// identity of the `MANIFEST` that generation was read from, and how many
/// times a generation was opened. One place decides, for the standard-input
/// and HTTP servers (`Served`) and for `searchd mcp`, which generation a
/// request is answered from.
pub const Current = struct {
    gpa: std.mem.Allocator,
    io: std.Io,
    /// `<index folder>/MANIFEST`, joined once so the check allocates nothing.
    manifest_path: []u8,
    path: []const u8,
    generation: ?Generation,
    /// Of the `MANIFEST` the open read (see `openStable`).
    identity: ?ManifestIdentity,
    /// Generation opens since start, the first included; not in any response.
    opens: usize,
    /// The words of the last `unavailable` answer (`refresh` points into it).
    message_buffer: [192]u8 = undefined,
    /// The name of the last `stat` error that was not "not found".
    stat_error: []const u8 = "",
    /// Tests only: called between the steps of `openStable`, so a test can
    /// publish at an exact point (no threads, no sleeps). Never called in a
    /// non-test build.
    hook: ?*const fn (current: *Current, step: Step, attempt: usize) void = null,
    /// Tests only: the wall clock in nanoseconds since 1970, when set.
    clock: ?*const fn () i96 = null,
    /// A hash and the length of the `MANIFEST` bytes read when the identity was
    /// recorded; none when the file could not be read.
    fingerprint: ?Fingerprint = null,
    /// Set by the first request that finds the clock 2 s or more past the
    /// recorded file's modification time: from then on the unchanged path is
    /// one `stat` (no clock, no read) until the next record.
    trusted: bool = false,
    /// Reads of `MANIFEST` made to confirm an unchanged identity inside the
    /// window (`refresh`); not in any response.
    confirms: usize = 0,

    /// The `MANIFEST` is hashed in pieces of this size through one stack buffer,
    /// so there is no size limit. Tests use a small piece so that a small file
    /// has several.
    pub const fingerprint_block: usize = if (builtin.is_test) 64 else 64 * 1024;
    /// git's "racily clean" window: an identity whose file was modified less
    /// than this long ago cannot be trusted by its time.
    pub const racy_window_ns: i96 = 2 * std.time.ns_per_s;

    pub const Fingerprint = struct { hash: u64, len: usize };

    pub const Step = enum { before_open, open_failed, after_open, before_recheck, before_confirm };

    const OpenError = error{ ManifestGone, ManifestUnreadable, IndexKeptChanging };

    pub fn open(gpa: std.mem.Allocator, io: std.Io, path: []const u8) !Current {
        const manifest_path = try std.fs.path.join(gpa, &.{ path, "MANIFEST" });
        errdefer gpa.free(manifest_path);
        var current = Current{ .gpa = gpa, .io = io, .manifest_path = manifest_path, .path = path, .generation = null, .identity = null, .opens = 0 };
        const opened = current.openStable() catch |err| switch (err) {
            // Start-up tells a missing index as it always did: by the error
            // of the open itself (`cli.writePathFailure`).
            error.ManifestGone, error.ManifestUnreadable => {
                const generation = try Generation.open(gpa, io, path);
                generation.close(gpa);
                return err;
            },
            else => return err,
        };
        current.adopt(opened);
        return current;
    }

    fn adopt(current: *Current, opened: Opened) void {
        current.generation = opened.generation;
        current.identity = opened.identity;
        current.fingerprint = opened.fingerprint;
        current.trusted = false;
    }

    fn nowNs(current: *Current) i96 {
        if (comptime builtin.is_test) if (current.clock) |clock| return clock();
        return std.Io.Timestamp.now(current.io, .real).nanoseconds;
    }

    /// Hash `MANIFEST` in pieces of `fingerprint_block` through one stack buffer
    /// (no allocation, no size limit). Null when it cannot be read.
    fn fingerprintNow(current: *Current) ?Fingerprint {
        var buffer: [fingerprint_block]u8 = undefined;
        const file = std.Io.Dir.cwd().openFile(current.io, current.manifest_path, .{}) catch return null;
        defer file.close(current.io);
        var reader = file.reader(current.io, &.{});
        var hasher = std.hash.Wyhash.init(0);
        var total: usize = 0;
        while (true) {
            const length = reader.interface.readSliceShort(&buffer) catch return null;
            hasher.update(buffer[0..length]);
            total += length;
            if (length < buffer.len) break;
        }
        return .{ .hash = hasher.final(), .len = total };
    }

    pub fn close(current: *Current) void {
        if (current.generation) |generation| generation.close(current.gpa);
        current.generation = null;
        current.gpa.free(current.manifest_path);
    }

    fn statManifest(current: *Current) OpenError!ManifestIdentity {
        const stat = std.Io.Dir.cwd().statFile(current.io, current.manifest_path, .{}) catch |err| switch (err) {
            error.FileNotFound, error.NotDir => return error.ManifestGone,
            // Any other failure is not "no MANIFEST": it is told with its name.
            else => {
                current.stat_error = @errorName(err);
                return error.ManifestUnreadable;
            },
        };
        return ManifestIdentity.of(stat);
    }

    fn call(current: *Current, step: Step, attempt: usize) void {
        if (comptime builtin.is_test) if (current.hook) |hook| hook(current, step, attempt);
    }

    const Opened = struct { generation: Generation, identity: ManifestIdentity, fingerprint: ?Fingerprint };

    /// Open the published generation and learn which `MANIFEST` it was read
    /// from, without reading `MANIFEST` a second time (the library's open
    /// is not changed). `stat` the path (S1), open, `stat` again (S2). A
    /// publish replaces `MANIFEST` by rename, so a replaced file has another
    /// inode; if S1 and S2 are equal in inode, size and modification time,
    /// no publish landed between them, the open read that file, and S2 is its
    /// identity. If they differ, a publish landed during the open: what was
    /// opened is closed, S2 (a `stat` taken before the next open) is the next
    /// S1, and the open is tried again, three tries in all. If the third
    /// still differs the generation is not served: the request is answered
    /// `index not available` and the next request tries again. (The
    /// orchestrator's ruling 16 would keep the third open and record S2 when
    /// a fourth `stat` equals it; but the open may then have read the older
    /// file, and the server would serve it under the newer file's identity
    /// with no later check to correct it, the fault this task removes. Not
    /// serving is the one choice that cannot answer the wrong generation.)
    /// An open that fails while `MANIFEST` has changed since S1 is retried the
    /// same way (a publish that pruned the generation under the open). Not
    /// handled, and named: an identity that repeats after the racy window
    /// (`refresh`; `docs/generation-lifecycle.md`, "A running server").
    fn openStable(current: *Current) !Opened {
        var s1 = try current.statManifest();
        var attempt: usize = 0;
        while (attempt < 3) : (attempt += 1) {
            current.call(.before_open, attempt);
            // An open that fails because a publish pruned the generation under it
            // (the open read the old `MANIFEST`, then found its sections gone) is
            // the race these tries exist for: if `MANIFEST` is not what S1 saw,
            // try again; if it is, or cannot be read, the failure is real.
            const generation = Generation.open(current.gpa, current.io, current.path) catch |err| {
                current.call(.open_failed, attempt);
                const now = current.statManifest() catch return err;
                if (now.eql(s1) or attempt + 1 == 3) return err;
                s1 = now;
                continue;
            };
            current.opens += 1;
            current.call(.after_open, attempt);
            const s2 = current.statManifest() catch |err| {
                generation.close(current.gpa);
                return err;
            };
            if (!s1.eql(s2)) {
                generation.close(current.gpa);
                s1 = s2;
                continue;
            }
            // S1 equals S2: the open read that file. Fingerprint its bytes
            // (the window rule in `refresh` compares them) and `stat` once
            // more (S3): a publish landing between S2 and the read is a
            // mismatch, and the tries go round again.
            const fingerprint = current.fingerprintNow();
            current.call(.before_recheck, attempt);
            const s3 = current.statManifest() catch |err| {
                generation.close(current.gpa);
                return err;
            };
            if (!s2.eql(s3)) {
                generation.close(current.gpa);
                s1 = s3;
                continue;
            }
            return .{ .generation = generation, .identity = s2, .fingerprint = fingerprint };
        }
        return error.IndexKeptChanging;
    }

    /// Before a request: one `stat` of `MANIFEST` by path; equal to what the
    /// open recorded means nothing changed, and nothing is read or allocated,
    /// except inside the racy window (less than 2 s past the recorded file's
    /// modification time), where the file's bytes are read into a stack
    /// buffer and their fingerprint compared. Covered: any replacement whose
    /// identity differs, and any replacement within the window. Not covered:
    /// a replacement with an identical inode, size and modification time
    /// after the window (only where a later write can carry an earlier or
    /// equal timestamp), and a file system whose `stat` or read is stale (a
    /// network share's attribute cache).
    /// Otherwise another process published (or removed) the index: the old
    /// generation is closed and the published one opened before the request
    /// is answered. Returns null when a generation is served, else the words
    /// of the refusal (`index not available: ...`): the generation is then
    /// closed and `generation` is none, and the next request tries again.
    pub fn refresh(current: *Current) ?[]const u8 {
        const seen = current.statManifest() catch |err| {
            current.drop();
            return current.unavailable(err);
        };
        if (current.generation != null and current.identity != null and current.identity.?.eql(seen)) {
            if (current.trusted) return null;
            // Racily clean (git's rule): a file modified within the window
            // cannot be trusted by its time, since a later write in the same
            // time unit can carry the same identity. Confirm by the bytes.
            if (current.nowNs() - seen.mtime_ns >= racy_window_ns) {
                current.trusted = true;
                return null;
            }
            current.confirms += 1;
            current.call(.before_confirm, 0);
            if (current.fingerprint != null) {
                if (current.fingerprintNow()) |now| {
                    const recorded = current.fingerprint.?;
                    if (now.hash == recorded.hash and now.len == recorded.len) return null;
                }
            }
        }
        current.drop();
        const opened = current.openStable() catch |err| return current.unavailable(err);
        current.adopt(opened);
        return null;
    }

    /// After the server's own `apply_changes`: the old generation stays
    /// served until the new one is open; a failed open leaves it served and
    /// returns the error.
    pub fn reload(current: *Current) !void {
        const next = try current.openStable();
        if (current.generation) |old| old.close(current.gpa);
        current.adopt(next);
    }

    /// Close the served generation: nothing of it is answered again.
    fn drop(current: *Current) void {
        if (current.generation) |old| old.close(current.gpa);
        current.generation = null;
        current.identity = null;
    }

    fn unavailable(current: *Current, err: anyerror) []const u8 {
        const prefix = "index not available: ";
        const suffix = "; publish the index, then ask again";
        const words: []const u8 = switch (err) {
            error.ManifestGone => "no MANIFEST in the index folder",
            error.IndexKeptChanging => "the index changed while it was being opened",
            error.ManifestUnreadable => return std.fmt.bufPrint(&current.message_buffer, prefix ++ "the index could not be read ({s})" ++ suffix, .{current.stat_error}) catch prefix ++ "the index could not be read" ++ suffix,
            else => return std.fmt.bufPrint(&current.message_buffer, prefix ++ "the index could not be opened ({s})" ++ suffix, .{@errorName(err)}) catch prefix ++ "the index could not be opened" ++ suffix,
        };
        return std.fmt.bufPrint(&current.message_buffer, prefix ++ "{s}" ++ suffix, .{words}) catch prefix ++ "unknown" ++ suffix;
    }
};

/// `-32005`: over a limit, or the index cannot serve the request.
pub const unavailable_code: i32 = -32005;

/// S4-T6: `searchd serve`'s state (stdio and `--http`): the server's scope
/// and permissions and the served index (`Current`). A request that
/// publishes (`apply_changes`) is answered from the old generation; then
/// `reload` opens the new one and closes the old one, so no `scope.Loads`
/// of a closed generation stays reachable. S6-T31: and before every request
/// `Current.refresh` finds out whether another process published.
pub const Served = struct {
    gpa: std.mem.Allocator,
    server: Server,
    current: Current,

    pub fn open(gpa: std.mem.Allocator, io: std.Io, path: []const u8, server: Server) !Served {
        return openWith(gpa, gpa, io, path, server);
    }

    /// S6-T33: `generation_gpa` is where the served generation's memory comes
    /// from (`main.zig` passes `std.heap.page_allocator`, so a reload gives
    /// the old generation's memory back to the system); `gpa` is the
    /// per-request allocator of the read path.
    pub fn openWith(gpa: std.mem.Allocator, generation_gpa: std.mem.Allocator, io: std.Io, path: []const u8, server: Server) !Served {
        return .{ .gpa = gpa, .server = server, .current = try Current.open(generation_gpa, io, path) };
    }

    /// Answer one request line; reload after a successful `apply_changes`.
    /// S6-T33: the request's arena is freed before the reload, so the peak of
    /// a write never holds the request and two generations at once.
    pub fn handle(served: *Served, line: []const u8, output: *std.Io.Writer) !void {
        try served.answer(line, output);
        if (served.server.reopen) try served.current.reload();
    }

    fn answer(served: *Served, line: []const u8, output: *std.Io.Writer) !void {
        served.server.reopen = false;
        // A long line is a write: its parse tree goes back to the system too.
        const backing = if (line.len >= large_request_bytes) (served.server.write_allocator orelse served.gpa) else served.gpa;
        var request_arena = std.heap.ArenaAllocator.init(backing);
        defer request_arena.deinit();
        if (served.current.refresh()) |message| {
            try handleUnavailable(line, message, request_arena.allocator(), output);
            return;
        }
        const generation = served.current.generation.?;
        try handleLineWith(generation.service, &served.server, line, request_arena.allocator(), generation.workspaces, output);
    }

    pub fn close(served: *Served) void {
        served.current.close();
    }
};

/// S6-T33: a request line of this many bytes or more is taken to be a write:
/// its arena is backed by `Server.write_allocator`.
pub const large_request_bytes: usize = 64 * 1024;

/// S6-T32: the longest request line a server reads: a line (or an HTTP body)
/// of this many bytes or more is refused (one byte less is answered). One
/// constant for `serve` over standard input, `serve --http` and `mcp`. The
/// engine's batch caps (10,000 changes, 10 MiB a file, 512 MiB a batch) are
/// per batch, not per line: a batch whose request does not fit goes in
/// several requests, or through `searchd apply`, `file` changes or the library.
pub const max_line_bytes: usize = 8 * 1024 * 1024;

/// The `-32700` message for a request of `limit` bytes or more, written into
/// `buffer` (512 bytes is enough). The same text for the three servers.
pub fn lineTooLongMessage(buffer: []u8, limit: usize) []const u8 {
    return std.fmt.bufPrint(
        buffer,
        "Parse error: a request must be shorter than {d} bytes; split the batch into several requests, or send it another way (searchd apply, file changes with --allow-file-reads, the library)",
        .{limit},
    ) catch "Parse error: the request is too long; split the batch";
}

/// The over-long request's answer: `-32700`, `id` null.
pub fn writeLineTooLong(output: *std.Io.Writer, limit: usize) !void {
    var buffer: [512]u8 = undefined;
    try writeError(output, null, -32700, lineTooLongMessage(&buffer, limit));
}

/// S6-T32: `searchd serve`'s loop over standard input, as a function of any
/// reader and writer so a test can drive it. One request per line; a blank
/// line is skipped; each answer is written and flushed. A line of `limit`
/// bytes or more (the reader's buffer must hold `limit` bytes) is answered
/// `-32700`, skipped up to and including its newline, and the next request is
/// read; a last line with no newline is answered the same way and the loop
/// ends at the end of the input.
pub fn serveLines(served: *Served, reader: *std.Io.Reader, output: *std.Io.Writer, limit: usize) !void {
    std.debug.assert(reader.buffer.len >= limit);
    while (true) {
        const taken = reader.takeDelimiter('\n') catch |err| switch (err) {
            error.StreamTooLong => {
                // The buffer filled with no newline: drop the rest of the line.
                _ = reader.discardDelimiterInclusive('\n') catch {};
                try writeLineTooLong(output, limit);
                try output.writeByte('\n');
                try output.flush();
                continue;
            },
            else => return err,
        };
        const line = taken orelse break;
        if (line.len >= limit) {
            try writeLineTooLong(output, limit);
        } else {
            if (std.mem.trim(u8, line, " \t\r").len == 0) continue;
            try served.handle(line, output);
        }
        try output.writeByte('\n');
        try output.flush();
    }
}

/// S6-T31: a request while no index is available. The JSON-RPC server has
/// no method that needs no generation, so a well-formed request is answered
/// `-32005` "index not available: ..."; a malformed one as always.
pub fn handleUnavailable(line: []const u8, message: []const u8, allocator: std.mem.Allocator, output: *std.Io.Writer) !void {
    var parsed = std.json.parseFromSlice(std.json.Value, allocator, line, .{}) catch |err| switch (err) {
        error.OutOfMemory => return err,
        else => return writeError(output, null, -32700, "Parse error"),
    };
    defer parsed.deinit();
    const request = switch (parsed.value) {
        .object => |object| object,
        else => return writeError(output, null, -32600, "Invalid Request"),
    };
    const id = request.get("id");
    if (id == null or !validId(id.?)) return writeError(output, null, -32600, "Invalid Request");
    const jsonrpc = valueString(request.get("jsonrpc"));
    if (jsonrpc == null or !std.mem.eql(u8, jsonrpc.?, "2.0") or valueString(request.get("method")) == null)
        return writeError(output, id, -32600, "Invalid Request");
    try writeError(output, id, unavailable_code, message);
}

pub fn handleLine(
    service: service_module.Service,
    line: []const u8,
    allocator: std.mem.Allocator,
    workspaces: Workspaces,
    output: *std.Io.Writer,
) !void {
    var server = Server{};
    return handleLineWith(service, &server, line, allocator, workspaces, output);
}

/// `handleLine` for a server started with a scope and write permissions.
pub fn handleLineWith(
    service: service_module.Service,
    server: *Server,
    line: []const u8,
    caller_allocator: std.mem.Allocator,
    workspaces: Workspaces,
    output: *std.Io.Writer,
) !void {
    // The operations (`ops.zig`) allocate from an arena released here.
    var arena_state = std.heap.ArenaAllocator.init(caller_allocator);
    defer arena_state.deinit();
    const allocator = arena_state.allocator();
    var parsed = std.json.parseFromSlice(std.json.Value, allocator, line, .{}) catch |err| switch (err) {
        error.OutOfMemory => return err,
        else => {
            try writeError(output, null, -32700, "Parse error");
            return;
        },
    };
    defer parsed.deinit();

    const request = switch (parsed.value) {
        .object => |object| object,
        else => {
            try writeError(output, null, -32600, "Invalid Request");
            return;
        },
    };
    const id = request.get("id");
    if (id == null or !validId(id.?)) {
        try writeError(output, null, -32600, "Invalid Request");
        return;
    }
    const jsonrpc = valueString(request.get("jsonrpc")) orelse {
        try writeError(output, id, -32600, "Invalid Request");
        return;
    };
    const method = valueString(request.get("method")) orelse {
        try writeError(output, id, -32600, "Invalid Request");
        return;
    };
    if (!std.mem.eql(u8, jsonrpc, "2.0")) {
        try writeError(output, id, -32600, "Invalid Request");
        return;
    }
    const params = paramsObject(request.get("params")) orelse {
        try writeError(output, id, -32602, "Invalid params");
        return;
    };

    // S3-T6: CAP-13's operations answer through `ops.zig`, as the folder
    // methods do, so the MCP server shares every byte of their results.
    if (std.mem.eql(u8, method, "search_knowledge")) {
        try writeFallible(output, id, ops.searchKnowledge(allocator, service, params, server.caller, workspaces));
    } else if (std.mem.eql(u8, method, "read_chunk")) {
        try writeOperation(output, id, try ops.readChunk(allocator, service, params, server.caller));
    } else if (std.mem.eql(u8, method, "list_sources")) {
        try writeFallible(output, id, ops.listSources(allocator, service, params, server.caller, workspaces));
    } else if (std.mem.eql(u8, method, "index_status")) {
        if (service.folder == null) {
            if (!onlyFields(params, &.{})) {
                try writeError(output, id, -32602, "Invalid params");
                return;
            }
            try writeStatus(output, id, service.indexStatus());
            return;
        }
        try writeOperation(output, id, try ops.indexStatus(allocator, service, params, server.caller));
    } else if (std.mem.eql(u8, method, "find")) {
        try runOperation(service, server.*, allocator, id, params, output, ops.find);
    } else if (std.mem.eql(u8, method, "scan")) {
        try runOperation(service, server.*, allocator, id, params, output, ops.scan);
    } else if (std.mem.eql(u8, method, "outline")) {
        try runOperation(service, server.*, allocator, id, params, output, ops.outline);
    } else if (std.mem.eql(u8, method, "profile")) {
        try runOperation(service, server.*, allocator, id, params, output, ops.profileOf);
    } else if (std.mem.eql(u8, method, "folder_profile")) {
        try runOperation(service, server.*, allocator, id, params, output, ops.folderProfile);
    } else if (std.mem.eql(u8, method, "read_span")) {
        try runOperation(service, server.*, allocator, id, params, output, ops.readSpan);
    } else if (std.mem.eql(u8, method, "list_files")) {
        try runOperation(service, server.*, allocator, id, params, output, ops.listFiles);
    } else if (std.mem.eql(u8, method, "roots")) {
        try runOperation(service, server.*, allocator, id, params, output, ops.visibleRoots);
    } else if (std.mem.eql(u8, method, "apply_changes") and server.allow_write) {
        try handleApply(server, allocator, id, parsed.value.object.get("params"), output);
    } else {
        // `apply_changes` without `--allow-write` does not exist.
        try writeError(output, id, -32601, "Method not found");
    }
}

/// S3-T4: the folder-knowledge read methods (`ops.zig`).
fn runOperation(
    service: service_module.Service,
    server: Server,
    allocator: std.mem.Allocator,
    id: ?std.json.Value,
    params: std.json.ObjectMap,
    output: *std.Io.Writer,
    comptime operation: anytype,
) !void {
    if (service.folder == null) {
        try writeError(output, id, -32603, "Internal error");
        return;
    }
    try writeOperation(output, id, try operation(allocator, service, params, server.caller));
}

/// The JSON-RPC error code of a core refusal (`docs/tool-protocol.md`).
pub fn errorCodeOf(code: ops.Code) i32 {
    return switch (code) {
        .invalid_argument => -32602,
        .not_found => -32004,
        .capacity => -32005,
    };
}

/// An operation that can fail inside the engine: "Internal error" (-32603).
fn writeFallible(output: *std.Io.Writer, id: ?std.json.Value, outcome: ops.OperationError!ops.Result) !void {
    const result = outcome catch |err| switch (err) {
        error.OutOfMemory => return err,
        error.OperationFailed => return writeError(output, id, -32603, "Internal error"),
    };
    try writeOperation(output, id, result);
}

fn writeOperation(output: *std.Io.Writer, id: ?std.json.Value, result: ops.Result) !void {
    switch (result) {
        .failed => |failure| {
            var buffer: [1024]u8 = undefined;
            const message = if (failure.code == .invalid_argument)
                std.fmt.bufPrint(&buffer, "Invalid params: {s}", .{failure.message}) catch failure.message
            else
                failure.message;
            try writeError(output, id, errorCodeOf(failure.code), message);
        },
        .ok => |json_text| {
            var json = std.json.Stringify{ .writer = output };
            try responseStart(&json, id);
            try json.objectField("result");
            try json.beginWriteRaw();
            try output.writeAll(json_text);
            json.endWriteRaw();
            try json.endObject();
        },
    }
}

/// `apply_changes` (only with `serve --allow-write`): the params object is
/// the change request itself (implementation section 6).
fn handleApply(server: *Server, allocator: std.mem.Allocator, id: ?std.json.Value, params: ?std.json.Value, output: *std.Io.Writer) !void {
    const value = params orelse {
        try writeError(output, id, -32602, "Invalid params: apply_changes needs the change request as params");
        return;
    };
    // S6-T33: the copy of the request and the build's working memory come
    // from an allocator that unmaps on free; the answer is written before
    // the arena goes.
    var write_arena: ?std.heap.ArenaAllocator = if (server.write_allocator) |w| std.heap.ArenaAllocator.init(w) else null;
    defer if (write_arena) |*w| w.deinit();
    const work = if (write_arena) |*w| w.allocator() else allocator;
    const request_json = try std.json.Stringify.valueAlloc(work, value, .{});
    const gio = server.io orelse {
        try writeError(output, id, -32603, "Internal error");
        return;
    };
    var dir = std.Io.Dir.cwd().openDir(gio, server.dir_path orelse ".", .{ .iterate = true }) catch {
        try writeError(output, id, -32603, "Internal error");
        return;
    };
    defer dir.close(gio);
    const result = ops.applyChanges(work, gio, dir, request_json, .{ .allow_file_reads = server.allow_file_reads, .write_roots = server.caller.roots, .write_labels = if (server.caller.roots != null or server.caller.labels.len != 0) server.caller.labels else null }) catch |err| {
        var buffer: [256]u8 = undefined;
        const message = std.fmt.bufPrint(&buffer, "Internal error: {s}", .{@errorName(err)}) catch "Internal error";
        try writeError(output, id, if (err == error.WriterBusy) -32006 else -32603, if (err == error.WriterBusy) "Writer busy: another writer holds WRITER.LOCK" else message);
        return;
    };
    if (result == .ok and !ops.keptGeneration(result)) server.reopen = true;
    try writeOperation(output, id, result);
}

/// The `result` value of a `search_knowledge` JSON-RPC response on a service
/// without scope data, shared with the C ABI (`abi.zig`'s `ss_query`) so it
/// emits byte-identical JSON for the same query (`ops.writeSearchResult`).
pub fn writeSearchResultValue(
    json: *std.json.Stringify,
    service: service_module.Service,
    query: []const u8,
    mode: hybrid.RetrievalMode,
    principal_label_count: usize,
    evidence: []const engine_module.Evidence,
) !void {
    return ops.writeSearchResult(json, service, query, mode, principal_label_count, evidence, null, null);
}

/// `writeSearchResultValue` plus, when `extras` is set (the C ABI, S2-T4), the
/// `warnings`, `request` and optional `profile` fields appended last. The C
/// ABI does not add S3-T6's folder fields (`ops.FolderFields`): its
/// contract-2.0.0 output is unchanged.
pub fn writeSearchResultValueWith(
    json: *std.json.Stringify,
    service: service_module.Service,
    query: []const u8,
    mode: hybrid.RetrievalMode,
    principal_label_count: usize,
    evidence: []const engine_module.Evidence,
    extras: ?report.Extras,
) !void {
    return ops.writeSearchResult(json, service, query, mode, principal_label_count, evidence, extras, null);
}

fn writeStatus(output: *std.Io.Writer, id: ?std.json.Value, status: service_module.Status) !void {
    var json = std.json.Stringify{ .writer = output };
    try responseStart(&json, id);
    try json.objectField("result");
    try json.write(status);
    try json.endObject();
}

/// The fields of one chunk (chunk_id, citation, content), shared by
/// `read_chunk` and the C ABI's `ss_evidence` (`ops.writeChunkFields`).
pub fn writeChunkFields(json: *std.json.Stringify, chunk: service_module.Chunk) !void {
    return ops.writeChunkFields(json, chunk);
}

fn responseStart(json: *std.json.Stringify, id: ?std.json.Value) !void {
    try json.beginObject();
    try json.objectField("jsonrpc");
    try json.write("2.0");
    try json.objectField("id");
    if (id) |value| try json.write(value) else try json.write(null);
}

fn writeError(output: *std.Io.Writer, id: ?std.json.Value, code: i32, message: []const u8) !void {
    var json = std.json.Stringify{ .writer = output };
    try responseStart(&json, id);
    try json.objectField("error");
    try json.write(.{ .code = code, .message = message });
    try json.endObject();
}

fn paramsObject(value: ?std.json.Value) ?std.json.ObjectMap {
    if (value == null) return .empty;
    return switch (value.?) {
        .object => |object| object,
        else => null,
    };
}

fn valueString(value: ?std.json.Value) ?[]const u8 {
    if (value == null) return null;
    return switch (value.?) {
        .string => |string| string,
        else => null,
    };
}

/// Shared with the C ABI (`abi.zig`) so `ss_query`'s `retrieval_mode` option
/// accepts exactly the same three strings as `search_knowledge`.
pub fn parseMode(value: []const u8) ?hybrid.RetrievalMode {
    return ops.parseRetrievalMode(value);
}

fn validId(value: std.json.Value) bool {
    return switch (value) {
        .null, .integer, .string => true,
        else => false,
    };
}

fn onlyFields(object: std.json.ObjectMap, allowed: []const []const u8) bool {
    var iterator = object.iterator();
    while (iterator.next()) |entry| {
        var found = false;
        for (allowed) |name| {
            if (std.mem.eql(u8, entry.key_ptr.*, name)) {
                found = true;
                break;
            }
        }
        if (!found) return false;
    }
    return true;
}

test "JSON RPC search returns scoped cited evidence" {
    const documents = [_]hybrid.Document{
        .{ .id = "public-lexical", .text = "exact search phrase", .vector = &.{ 0, 1 }, .path = "public/a.md", .start_line = 1, .end_line = 2 },
        .{ .id = "public-vector", .text = "different wording", .vector = &.{ 1, 0 }, .path = "public/b.md", .start_line = 3, .end_line = 4 },
        .{ .id = "private", .text = "exact search phrase private", .vector = &.{ 1, 0 }, .path = "private/secret.md", .start_line = 1, .end_line = 1 },
    };
    var terms: [16]postings.TermEntry = undefined;
    var posting_storage: [24]postings.Posting = undefined;
    var lengths: [documents.len]u32 = undefined;
    var fills: [16]usize = undefined;
    const index = try postings.build(&documents, &terms, &posting_storage, &lengths, &fills);
    const service = service_module.Service{ .engine = .{
        .generation = 9,
        .analyzer_id = "ascii-v1",
        .embedding_model_id = "manual-v1",
        .vector_dimensions = 2,
        .documents = &documents,
        .lexical_index = index,
    } };
    var query_vector: [2]f32 = undefined;
    var results: [documents.len]hybrid.Result = undefined;
    var evidence: [documents.len]engine_module.Evidence = undefined;
    var sources: [documents.len]service_module.Source = undefined;
    var output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer output.deinit();
    try handleLine(
        service,
        "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"search_knowledge\",\"params\":{\"query\":\"exact search\",\"retrieval_mode\":\"vector\",\"path_prefix\":\"public/\",\"query_vector\":[1,0],\"top_k\":1}}",
        std.testing.allocator,
        .{ .query_vector = &query_vector, .results = &results, .evidence = &evidence, .sources = &sources },
        &output.writer,
    );
    var parsed = try std.json.parseFromSlice(std.json.Value, std.testing.allocator, output.written(), .{});
    defer parsed.deinit();
    const result = parsed.value.object.get("result").?.object;
    const first = result.get("results").?.array.items[0].object;
    try std.testing.expectEqualStrings("public-vector", first.get("chunk_id").?.string);
    try std.testing.expectEqualStrings("public/b.md", first.get("citation").?.object.get("path").?.string);
}

test "JSON RPC validates vectors methods scoped reads and principal labels" {
    const documents = [_]hybrid.Document{.{ .id = "private", .text = "secret", .vector = &.{ 1, 0 }, .path = "private/secret.md", .start_line = 1, .end_line = 1, .required_labels = "tenant:acme" }};
    var terms: [4]postings.TermEntry = undefined;
    var posting_storage: [4]postings.Posting = undefined;
    var lengths: [1]u32 = undefined;
    var fills: [4]usize = undefined;
    const index = try postings.build(&documents, &terms, &posting_storage, &lengths, &fills);
    const service = service_module.Service{ .engine = .{
        .generation = 1,
        .analyzer_id = "ascii-v1",
        .embedding_model_id = "manual-v1",
        .vector_dimensions = 2,
        .documents = &documents,
        .lexical_index = index,
    } };
    var vector: [2]f32 = undefined;
    var results: [1]hybrid.Result = undefined;
    var evidence: [1]engine_module.Evidence = undefined;
    var sources: [1]service_module.Source = undefined;
    const workspaces = Workspaces{ .query_vector = &vector, .results = &results, .evidence = &evidence, .sources = &sources };

    var missing_vector_output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer missing_vector_output.deinit();
    try handleLine(service, "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"search_knowledge\",\"params\":{\"query\":\"secret\"}}", std.testing.allocator, workspaces, &missing_vector_output.writer);
    try std.testing.expect(std.mem.indexOf(u8, missing_vector_output.written(), "-32602") != null);

    var invalid_candidate_output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer invalid_candidate_output.deinit();
    try handleLine(service, "{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"search_knowledge\",\"params\":{\"query\":\"secret\",\"retrieval_mode\":\"lexical\",\"top_k\":2,\"candidate_k\":1}}", std.testing.allocator, workspaces, &invalid_candidate_output.writer);
    try std.testing.expect(std.mem.indexOf(u8, invalid_candidate_output.written(), "-32602") != null);

    var scoped_read_output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer scoped_read_output.deinit();
    try handleLine(service, "{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"read_chunk\",\"params\":{\"chunk_id\":\"private\",\"path_prefix\":\"public/\"}}", std.testing.allocator, workspaces, &scoped_read_output.writer);
    try std.testing.expect(std.mem.indexOf(u8, scoped_read_output.written(), "-32004") != null);

    var denied_read_output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer denied_read_output.deinit();
    try handleLine(service, "{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"read_chunk\",\"params\":{\"chunk_id\":\"private\"}}", std.testing.allocator, workspaces, &denied_read_output.writer);
    try std.testing.expect(std.mem.indexOf(u8, denied_read_output.written(), "-32004") != null);

    var allowed_read_output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer allowed_read_output.deinit();
    try handleLine(service, "{\"jsonrpc\":\"2.0\",\"id\":8,\"method\":\"read_chunk\",\"params\":{\"chunk_id\":\"private\",\"principal_labels\":[\"tenant:acme\"]}}", std.testing.allocator, workspaces, &allowed_read_output.writer);
    try std.testing.expect(std.mem.indexOf(u8, allowed_read_output.written(), "\"content\":\"secret\"") != null);

    var denied_search_output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer denied_search_output.deinit();
    try handleLine(service, "{\"jsonrpc\":\"2.0\",\"id\":9,\"method\":\"search_knowledge\",\"params\":{\"query\":\"secret\",\"retrieval_mode\":\"lexical\"}}", std.testing.allocator, workspaces, &denied_search_output.writer);
    try std.testing.expect(std.mem.indexOf(u8, denied_search_output.written(), "\"results\":[]") != null);

    var allowed_search_output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer allowed_search_output.deinit();
    try handleLine(service, "{\"jsonrpc\":\"2.0\",\"id\":10,\"method\":\"search_knowledge\",\"params\":{\"query\":\"secret\",\"retrieval_mode\":\"lexical\",\"principal_labels\":[\"tenant:acme\"]}}", std.testing.allocator, workspaces, &allowed_search_output.writer);
    try std.testing.expect(std.mem.indexOf(u8, allowed_search_output.written(), "\"chunk_id\":\"private\"") != null);

    var invalid_labels_output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer invalid_labels_output.deinit();
    try handleLine(service, "{\"jsonrpc\":\"2.0\",\"id\":11,\"method\":\"list_sources\",\"params\":{\"principal_labels\":[\"tenant:acme\",\"tenant:acme\"]}}", std.testing.allocator, workspaces, &invalid_labels_output.writer);
    try std.testing.expect(std.mem.indexOf(u8, invalid_labels_output.written(), "-32602") != null);

    var unknown_output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer unknown_output.deinit();
    try handleLine(service, "{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"read_file\",\"params\":{}}", std.testing.allocator, workspaces, &unknown_output.writer);
    try std.testing.expect(std.mem.indexOf(u8, unknown_output.written(), "-32601") != null);
}

test "JSON RPC returns parse errors and status" {
    const service = service_module.Service{ .engine = .{
        .generation = 4,
        .analyzer_id = "ascii-v1",
        .embedding_model_id = "none",
        .vector_dimensions = 0,
        .documents = &.{},
        .lexical_index = .{ .terms = &.{}, .postings = &.{}, .document_lengths = &.{}, .average_document_length = 0 },
    } };
    var no_vectors: [0]f32 = .{};
    var no_results: [0]hybrid.Result = .{};
    var no_evidence: [0]engine_module.Evidence = .{};
    var no_sources: [0]service_module.Source = .{};
    const workspaces = Workspaces{ .query_vector = &no_vectors, .results = &no_results, .evidence = &no_evidence, .sources = &no_sources };
    var parse_output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer parse_output.deinit();
    try handleLine(service, "not-json", std.testing.allocator, workspaces, &parse_output.writer);
    try std.testing.expect(std.mem.indexOf(u8, parse_output.written(), "-32700") != null);

    var status_output: std.Io.Writer.Allocating = .init(std.testing.allocator);
    defer status_output.deinit();
    try handleLine(service, "{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"index_status\",\"params\":{}}", std.testing.allocator, workspaces, &status_output.writer);
    try std.testing.expect(std.mem.indexOf(u8, status_output.written(), "\"generation\":4") != null);
}

test "S3-T4: the RPC folder methods, the command-line scope and apply_changes gating" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const request =
        \\{"roots":[{"root_id":"school","kind":"host"},{"root_id":"vault","kind":"host","required_labels":["adults"]}],
        \\"changes":[{"op":"add","root_id":"school","path":"week.md","content_base64":"IyBXZWVrCgp0aWRlIHRhYmxlCg=="},
        \\{"op":"add","root_id":"vault","path":"plan.md","content_base64":"IyBQbGFuCgp0aWRlIHNlY3JldAo="}]}
    ;
    _ = (try apply.applyChanges(a, io, tmp.dir, request, .{})).ok;
    const opened = try @import("core").api.snapshot_open.openScoped(a, io, tmp.dir);
    const service = service_module.Service{ .engine = opened.engine, .folder = opened.folder };
    const count = service.engine.documents.len;
    const workspaces = Workspaces{
        .query_vector = &.{},
        .results = try a.alloc(hybrid.Result, count),
        .evidence = try a.alloc(engine_module.Evidence, count),
        .sources = try a.alloc(service_module.Source, count),
    };
    const Call = struct {
        fn run(svc: service_module.Service, server: *Server, ws: Workspaces, allocator: std.mem.Allocator, line: []const u8) ![]const u8 {
            var out: std.Io.Writer.Allocating = .init(allocator);
            try handleLineWith(svc, server, line, allocator, ws, &out.writer);
            return out.written();
        }
    };
    var raw = Server{};
    // Each new method answers with the canonical result.
    for ([_][]const u8{ "find", "roots", "list_files" }) |method| {
        const line = try std.fmt.allocPrint(a, "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"{s}\",\"params\":{s}}}", .{ method, if (std.mem.eql(u8, method, "find")) "{\"query\":\"tide\"}" else "{}" });
        const answer = try Call.run(service, &raw, workspaces, a, line);
        try std.testing.expect(std.mem.startsWith(u8, answer, "{\"jsonrpc\":\"2.0\",\"id\":1,\"result\":{\"request\":"));
        try std.testing.expect(std.mem.indexOf(u8, answer, "vault") == null);
    }
    const span = try Call.run(service, &raw, workspaces, a, "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"read_span\",\"params\":{\"root_id\":\"school\",\"path\":\"week.md\",\"start_line\":3,\"end_line\":3}}");
    try std.testing.expect(std.mem.indexOf(u8, span, "\"text\":\"tide table\\n\"") != null);
    const missing = try Call.run(service, &raw, workspaces, a, "{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"outline\",\"params\":{\"root_id\":\"vault\",\"path\":\"plan.md\"}}");
    try std.testing.expectEqualStrings("{\"jsonrpc\":\"2.0\",\"id\":3,\"error\":{\"code\":-32004,\"message\":\"not indexed or not retained: vault/plan.md\"}}", missing);
    // The raw service keeps request labels; the scoped status counts them.
    const labelled = try Call.run(service, &raw, workspaces, a, "{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"index_status\",\"params\":{\"principal_labels\":[\"adults\"]}}");
    try std.testing.expect(std.mem.indexOf(u8, labelled, "\"files\":2,") != null);
    const plain = try Call.run(service, &raw, workspaces, a, "{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"index_status\",\"params\":{}}");
    try std.testing.expect(std.mem.indexOf(u8, plain, "\"documents\":1,") != null);
    // apply_changes does not exist without --allow-write.
    const refused = try Call.run(service, &raw, workspaces, a, "{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"apply_changes\",\"params\":{\"changes\":[]}}");
    try std.testing.expect(std.mem.indexOf(u8, refused, "-32601") != null);
    try std.testing.expect(!raw.reopen);
    // --labels: the server's; a request stating labels is refused.
    var scoped = Server{ .caller = .{ .labels = &.{"adults"}, .roots = &.{"vault"} } };
    const vault = try Call.run(service, &scoped, workspaces, a, "{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"find\",\"params\":{\"query\":\"tide\",\"roots\":[\"school\",\"vault\"]}}");
    try std.testing.expect(std.mem.indexOf(u8, vault, "\"scope\":{\"roots\":[\"vault\"]") != null);
    const forged = try Call.run(service, &scoped, workspaces, a, "{\"jsonrpc\":\"2.0\",\"id\":8,\"method\":\"read_chunk\",\"params\":{\"chunk_id\":\"x\",\"principal_labels\":[]}}");
    try std.testing.expect(std.mem.indexOf(u8, forged, "-32602") != null);
    const hidden_search = try Call.run(service, &scoped, workspaces, a, "{\"jsonrpc\":\"2.0\",\"id\":9,\"method\":\"search_knowledge\",\"params\":{\"query\":\"tide\",\"retrieval_mode\":\"lexical\"}}");
    try std.testing.expect(std.mem.indexOf(u8, hidden_search, "vault/plan.md") != null);
    try std.testing.expect(std.mem.indexOf(u8, hidden_search, "school/week.md") == null);
    // With --allow-write: published, and the caller is told to reopen.
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var writer = Server{ .allow_write = true, .dir_path = path, .io = io };
    const applied = try Call.run(service, &writer, workspaces, a, "{\"jsonrpc\":\"2.0\",\"id\":10,\"method\":\"apply_changes\",\"params\":{\"expect_generation\":1,\"changes\":[{\"op\":\"remove\",\"root_id\":\"school\",\"path\":\"week.md\"}]}}");
    try std.testing.expect(std.mem.indexOf(u8, applied, "\"result\":{\"generation\":2,") != null);
    try std.testing.expect(writer.reopen);
    // S6-T56 (CAP-28, FR-55): an update that changes nothing keeps generation 2, says so, and the
    // caller is not told to reopen; what the server answers is the same before and after it.
    writer.reopen = false;
    const find_line = "{\"jsonrpc\":\"2.0\",\"id\":11,\"method\":\"find\",\"params\":{\"query\":\"tide\"}}";
    const answer_before = try Call.run(service, &writer, workspaces, a, find_line);
    const kept = try Call.run(service, &writer, workspaces, a, "{\"jsonrpc\":\"2.0\",\"id\":12,\"method\":\"apply_changes\",\"params\":{\"expect_generation\":2,\"changes\":[]}}");
    try std.testing.expect(std.mem.indexOf(u8, kept, "\"result\":{\"generation\":2,") != null);
    try std.testing.expect(std.mem.endsWith(u8, kept, ",\"published\":false}}"));
    try std.testing.expect(!writer.reopen);
    try std.testing.expectEqualStrings(answer_before, try Call.run(service, &writer, workspaces, a, find_line));
}

// ---------------------------------------------------- S6-T31 tests ---
//
// A running server answers from the generation another process published
// (`docs/tasks/S6-T31.md` ruling 5).

const s6_t31_first =
    \\{"roots":[{"root_id":"school","kind":"host"}],
    \\"changes":[{"op":"add","root_id":"school","path":"week.md","content_base64":"IyBXZWVrCgpoZXJvbiBsZWRnZXI6IHRoZSB0aWRlIHRhYmxlLgo="},
    \\{"op":"add","root_id":"school","path":"keep.md","content_base64":"IyBLZWVwCgp0aWRlIGtlcHQgc3RpbGwK"},
    \\{"op":"add","root_id":"school","path":"third.md","content_base64":"IyBUaGlyZAoKYSB0aGlyZCB0aWRlCg=="}]}
;
const s6_t31_remove_week =
    \\{"changes":[{"op":"remove","root_id":"school","path":"week.md"}]}
;
const s6_t31_add_fourth =
    \\{"changes":[{"op":"add","root_id":"school","path":"fourth.md","content_base64":"IyBGb3VydGgKCmEgZm91cnRoIHRpZGUK"}]}
;
// "# Week\n\nheron ledger: the tide table.\n" is what the first request's
// week.md holds: its text is `heron ledger`, its name `week.md`.
const s6_t31_text = "ledger: the tide";
const s6_t31_name = "week.md";

const S6T31Rpc = struct {
    fn raw(served: *Served, a: std.mem.Allocator, line: []const u8) ![]const u8 {
        var out: std.Io.Writer.Allocating = .init(a);
        try served.handle(line, &out.writer);
        return out.written();
    }

    fn ask(served: *Served, a: std.mem.Allocator, method: []const u8, params: []const u8) ![]const u8 {
        const line = try std.fmt.allocPrint(a, "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"{s}\",\"params\":{s}}}", .{ method, params });
        var out: std.Io.Writer.Allocating = .init(a);
        try served.handle(line, &out.writer);
        return out.written();
    }

    /// Counts a stale answer and goes on, so one run names every read that is stale.
    var violations: usize = 0;

    fn note(answer: []const u8, needle: []const u8) void {
        absent(answer, needle) catch {
            violations += 1;
        };
    }

    fn absent(answer: []const u8, needle: []const u8) !void {
        if (std.mem.indexOf(u8, answer, needle) != null) {
            std.debug.print("a removed file is still answered: {s} is in\n{s}\n", .{ needle, answer });
            return error.TestUnexpectedResult;
        }
    }

    fn present(answer: []const u8, needle: []const u8) !void {
        if (std.mem.indexOf(u8, answer, needle) == null) {
            std.debug.print("missing {s}\nin {s}\n", .{ needle, answer });
            return error.TestUnexpectedResult;
        }
    }

    /// Every read method for the removed file, against generation `generation`.
    fn expectRemoved(served: *Served, a: std.mem.Allocator, generation: []const u8) !void {
        // Text and name are in none of these answers. (A refusal of `read_span`
        // or `profile` names the path the caller asked for; only the text
        // is checked there.)
        const span = try ask(served, a, "read_span", "{\"root_id\":\"school\",\"path\":\"week.md\",\"start_line\":1,\"end_line\":5}");
        note(span, s6_t31_text);
        const profile = try ask(served, a, "profile", "{\"root_id\":\"school\",\"path\":\"week.md\"}");
        note(profile, s6_t31_text);
        const found = try ask(served, a, "find", "{\"query\":\"heron\"}");
        note(found, s6_t31_text);
        note(found, s6_t31_name);
        const scanned = try ask(served, a, "scan", "{\"pattern\":\"heron\"}");
        note(scanned, s6_t31_text);
        note(scanned, s6_t31_name);
        const knowledge = try ask(served, a, "search_knowledge", "{\"query\":\"heron ledger\",\"retrieval_mode\":\"lexical\"}");
        note(knowledge, s6_t31_text);
        note(knowledge, s6_t31_name);
        const listed = try ask(served, a, "list_files", "{}");
        note(listed, s6_t31_name);
        const status = try ask(served, a, "index_status", "{}");
        const generation_ok = std.mem.indexOf(u8, status, generation) != null;
        if (!generation_ok) std.debug.print("the answer is not from generation {s}: {s}\n", .{ generation, status });
        if (violations != 0 or !generation_ok) return error.TestUnexpectedResult;
    }
};

test "S6-T31: rpc.Served answers from generation N+1 after another process publishes it" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var served = try Served.open(std.testing.allocator, io, path, .{});
    defer served.close();
    // Generation 1 answers with the file.
    try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "read_span", "{\"root_id\":\"school\",\"path\":\"week.md\",\"start_line\":1,\"end_line\":5}"), s6_t31_text);
    try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "index_status", "{}"), "\"generation\":1,");
    // Another writer (not this server) publishes generation 2 without it.
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_remove_week, .{})).ok;
    try std.testing.expectEqual(@as(usize, 1), served.current.opens);
    try S6T31Rpc.expectRemoved(&served, a, "\"generation\":2,");
    // One reopen for the generation the first request met, none for the rest.
    try std.testing.expectEqual(@as(usize, 2), served.current.opens);
}

test "S6-T31: rpc.Served refuses a list_files cursor of the earlier generation as stale" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var served = try Served.open(std.testing.allocator, io, path, .{});
    defer served.close();
    // The cursor is "generation:offset": one taken at generation 1, after a publish.
    try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "list_files", "{\"cursor\":\"1:1\",\"page_size\":1}"), "\"files\":[");
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_remove_week, .{})).ok;
    try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "list_files", "{\"cursor\":\"1:1\",\"page_size\":1}"), "stale cursor");
}

test "S6-T31: rpc.Served after two publishes in a row with no request between" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var served = try Served.open(std.testing.allocator, io, path, .{});
    defer served.close();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_remove_week, .{})).ok;
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_add_fourth, .{})).ok;
    try S6T31Rpc.expectRemoved(&served, a, "\"generation\":3,");
    // Two publishes with no request between: one reopen, not two.
    try std.testing.expectEqual(@as(usize, 2), served.current.opens);
    try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "list_files", "{}"), "fourth.md");
}

/// S6-T56 test helper: every entry of `dir` with what a listing shows (name, size, inode, modification
/// and change time), in name order.
fn keptListing(a: std.mem.Allocator, dir: std.Io.Dir) ![]const u8 {
    const io_ = std.testing.io;
    var names = std.ArrayList([]const u8).empty;
    var it = dir.iterate();
    while (try it.next(io_)) |entry| try names.append(a, try a.dupe(u8, entry.name));
    std.mem.sort([]const u8, names.items, {}, struct {
        fn lessThan(_: void, x: []const u8, y: []const u8) bool {
            return std.mem.order(u8, x, y) == .lt;
        }
    }.lessThan);
    var out = std.ArrayList(u8).empty;
    for (names.items) |name| {
        const stat = try dir.statFile(io_, name, .{});
        try out.print(a, "{s} {d} {d} {d} {d}\n", .{ name, stat.size, stat.inode, stat.mtime.nanoseconds, stat.ctime.nanoseconds });
    }
    return out.toOwnedSlice(a);
}

test "S6-T56 FR-55: a running server does not open the index again after an update that kept its generation, and does after one that published" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var served = try Served.open(std.testing.allocator, io, path, .{ .allow_write = true, .dir_path = path, .io = io });
    defer served.close();
    const opens = served.current.opens;
    const before = try S6T31Rpc.ask(&served, a, "list_files", "{}");
    const folder_before = try keptListing(a, tmp.dir);
    const kept = try S6T31Rpc.ask(&served, a, "apply_changes", "{\"expect_generation\":1,\"changes\":[]}");
    try std.testing.expectEqualStrings(folder_before, try keptListing(a, tmp.dir));
    try S6T31Rpc.present(kept, "\"generation\":1,");
    try S6T31Rpc.present(kept, ",\"published\":false}}");
    try std.testing.expectEqual(opens, served.current.opens);
    try std.testing.expectEqualStrings(before, try S6T31Rpc.ask(&served, a, "list_files", "{}"));
    // The same call with a change publishes, and the server opens the new generation.
    const published = try S6T31Rpc.ask(&served, a, "apply_changes", "{\"expect_generation\":1,\"changes\":[{\"op\":\"remove\",\"root_id\":\"school\",\"path\":\"week.md\"}]}");
    try S6T31Rpc.present(published, "\"generation\":2,");
    try S6T31Rpc.absent(published, "published");
    try std.testing.expectEqual(opens + 1, served.current.opens);
}

test "S6-T31: rpc.Served with MANIFEST removed, the folder removed, then the index published again" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var served = try Served.open(std.testing.allocator, io, path, .{});
    defer served.close();
    const read_week = "{\"root_id\":\"school\",\"path\":\"week.md\",\"start_line\":1,\"end_line\":5}";
    try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "read_span", read_week), s6_t31_text);
    // MANIFEST gone: an error that says the index is not available, no old text.
    try tmp.dir.deleteFile(io, "MANIFEST");
    for ([_][]const u8{ "read_span", "find", "list_files" }) |method| {
        const params = if (std.mem.eql(u8, method, "read_span")) read_week else if (std.mem.eql(u8, method, "find")) "{\"query\":\"heron\"}" else "{}";
        const answer = try S6T31Rpc.ask(&served, a, method, params);
        try S6T31Rpc.absent(answer, s6_t31_text);
        try S6T31Rpc.absent(answer, s6_t31_name);
        try S6T31Rpc.present(answer, "\"error\":{\"code\":-32005,\"message\":\"index not available: no MANIFEST in the index folder; publish the index, then ask again\"}");
    }
    // The generation is closed, not kept.
    try std.testing.expect(served.current.generation == null);
    // The whole folder gone: the same.
    try tmp.parent_dir.deleteTree(io, &tmp.sub_path);
    const gone = try S6T31Rpc.ask(&served, a, "read_span", read_week);
    try S6T31Rpc.absent(gone, s6_t31_text);
    try S6T31Rpc.present(gone, "index not available: no MANIFEST in the index folder");
    // A MANIFEST that cannot be opened is told with the error's name.
    try tmp.parent_dir.createDir(io, &tmp.sub_path, .default_dir);
    var again = try tmp.parent_dir.openDir(io, &tmp.sub_path, .{ .iterate = true });
    defer again.close(io);
    try again.writeFile(io, .{ .sub_path = "MANIFEST", .data = "not a manifest" });
    const damaged = try S6T31Rpc.ask(&served, a, "read_span", read_week);
    try S6T31Rpc.present(damaged, "index not available: the index could not be opened (");
    try again.deleteFile(io, "MANIFEST");
    // A malformed line is still told as before.
    try S6T31Rpc.present(try S6T31Rpc.raw(&served, a, "{\"jsonrpc\":"), "-32700");
    // Published again at the same path: answers come back.
    _ = (try apply.applyChanges(a, io, again, s6_t31_first, .{})).ok;
    const back = try S6T31Rpc.ask(&served, a, "read_span", read_week);
    try S6T31Rpc.present(back, s6_t31_text);
    try S6T31Rpc.absent(back, "\"error\"");
}

test "S6-T31: rpc.Served does not reopen for 1,000 requests with no publish" {
    // The check is a stat; exactly one open, the start-up's.
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var served = try Served.open(std.testing.allocator, io, path, .{});
    defer served.close();
    var request: usize = 0;
    while (request < 1000) : (request += 1) {
        var request_arena = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer request_arena.deinit();
        _ = try S6T31Rpc.ask(&served, request_arena.allocator(), "index_status", "{}");
    }
    try std.testing.expectEqual(@as(usize, 1), served.current.opens);
}

// S6-T31 ruling 16 and 17: a publish that lands during an open, made exact
// by `Current.hook` (no threads, no sleeps).
const S6T31Hook = struct {
    var allocator: std.mem.Allocator = undefined;
    var dir: std.Io.Dir = undefined;
    var step: Current.Step = .before_open;
    /// Attempts 0 .. publishes - 1 publish a generation at `step`.
    var publishes: usize = 0;

    fn run(current: *Current, at: Current.Step, attempt: usize) void {
        if (at != step or attempt >= publishes) return;
        const request = std.fmt.allocPrint(allocator, "{{\"changes\":[{{\"op\":\"add\",\"root_id\":\"school\",\"path\":\"extra-{d}.md\",\"content_base64\":\"IyBGb3VydGgKCmEgZm91cnRoIHRpZGUK\"}}]}}", .{attempt}) catch @panic("hook");
        switch (apply.applyChanges(allocator, current.io, dir, request, .{}) catch @panic("hook publish failed")) {
            .ok => {},
            .failed => @panic("hook publish failed"),
        }
    }

    fn arm(a: std.mem.Allocator, d: std.Io.Dir, at: Current.Step, count: usize, served: *Served) void {
        allocator = a;
        dir = d;
        step = at;
        publishes = count;
        served.current.hook = run;
    }
};

fn s6t31StatNow(served: *Served) !ManifestIdentity {
    return ManifestIdentity.of(try std.Io.Dir.cwd().statFile(served.current.io, served.current.manifest_path, .{}));
}

test "S6-T31: rpc.Current, a publish between the first stat and the open, and between the open and the second stat" {
    for ([_]Current.Step{ .before_open, .after_open }) |at| {
        var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena_state.deinit();
        const a = arena_state.allocator();
        const io = std.testing.io;
        var tmp = std.testing.tmpDir(.{ .iterate = true });
        defer tmp.cleanup();
        _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
        const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
        var served = try Served.open(std.testing.allocator, io, path, .{});
        defer served.close();
        // Generation 2 is published before the request; generation 3 lands during its open.
        _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_remove_week, .{})).ok;
        S6T31Hook.arm(a, tmp.dir, at, 1, &served);
        const status = try S6T31Rpc.ask(&served, a, "index_status", "{}");
        try S6T31Rpc.present(status, "\"generation\":3,");
        // One extra open: the first (generation 3 read under generation 2's check, or
        // generation 2 read under generation 3's) was closed and opened again.
        try std.testing.expectEqual(@as(usize, 3), served.current.opens);
        // The identity recorded is the published file's, which is the opened generation's.
        try std.testing.expect(served.current.identity.?.eql(try s6t31StatNow(&served)));
        // Nothing more to do on the next request: one stat, no open.
        _ = try S6T31Rpc.ask(&served, a, "index_status", "{}");
        try std.testing.expectEqual(@as(usize, 3), served.current.opens);
        try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "list_files", "{}"), "extra-0.md");
    }
}

test "S6-T31: rpc.Current, three publishes during three opens: not served, the next request opens the newest" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var served = try Served.open(std.testing.allocator, io, path, .{});
    defer served.close();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_remove_week, .{})).ok;
    S6T31Hook.arm(a, tmp.dir, .after_open, 3, &served);
    const refused = try S6T31Rpc.ask(&served, a, "read_span", "{\"root_id\":\"school\",\"path\":\"keep.md\",\"start_line\":1,\"end_line\":3}");
    try S6T31Rpc.present(refused, "\"code\":-32005");
    try S6T31Rpc.present(refused, "index not available: the index changed while it was being opened");
    try S6T31Rpc.absent(refused, "tide kept still");
    try std.testing.expect(served.current.generation == null);
    try std.testing.expectEqual(@as(usize, 4), served.current.opens);
    // The next request tries again (the hook publishes no more) and answers from the newest.
    S6T31Hook.publishes = 0;
    try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "index_status", "{}"), "\"generation\":5,");
    try std.testing.expect(served.current.identity.?.eql(try s6t31StatNow(&served)));
}

// S6-T31 ruling 23: an open that fails because a publish pruned the
// generation under it. The hook moves generation 2's documents section away
// before the open (the open reads `MANIFEST`, then cannot find the section:
// what a prune does), and moves it back after the failed open, publishing
// generation 3 first when `publish_after` is set.
const S6T31Prune = struct {
    var allocator: std.mem.Allocator = undefined;
    var dir: std.Io.Dir = undefined;
    var publish_after: bool = false;
    var restore: bool = true;
    var tries: usize = 0;

    fn run(current: *Current, at: Current.Step, attempt: usize) void {
        if (at == .before_open) tries += 1;
        if (attempt != 0) return;
        switch (at) {
            .before_open => dir.rename("documents-2.hybseg", dir, "documents-2.hold", current.io) catch @panic("hook"),
            .open_failed => {
                if (restore) dir.rename("documents-2.hold", dir, "documents-2.hybseg", current.io) catch @panic("hook");
                if (publish_after) switch (apply.applyChanges(allocator, current.io, dir, s6_t31_add_fourth, .{}) catch @panic("hook publish failed")) {
                    .ok => {},
                    .failed => @panic("hook publish failed"),
                };
            },
            .after_open, .before_recheck, .before_confirm => {},
        }
    }
};

test "S6-T31: rpc.Current, an open that fails while MANIFEST has changed is retried" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var served = try Served.open(std.testing.allocator, io, path, .{});
    defer served.close();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_remove_week, .{})).ok;
    S6T31Prune.allocator = a;
    S6T31Prune.dir = tmp.dir;
    S6T31Prune.publish_after = true;
    S6T31Prune.restore = true;
    S6T31Prune.tries = 0;
    served.current.hook = S6T31Prune.run;
    // The first open fails (generation 2's section is not there); generation 3 was
    // published meanwhile, so the second try opens it and answers from it.
    try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "index_status", "{}"), "\"generation\":3,");
    try std.testing.expectEqual(@as(usize, 2), S6T31Prune.tries);
    // Opens counted: the start-up's and the one that succeeded.
    try std.testing.expectEqual(@as(usize, 2), served.current.opens);
    try std.testing.expect(served.current.identity.?.eql(try s6t31StatNow(&served)));
    try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "list_files", "{}"), "fourth.md");
}

test "S6-T31: rpc.Current, an open that fails while MANIFEST is unchanged is refused after one try" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var served = try Served.open(std.testing.allocator, io, path, .{});
    defer served.close();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_remove_week, .{})).ok;
    S6T31Prune.allocator = a;
    S6T31Prune.dir = tmp.dir;
    S6T31Prune.publish_after = false;
    S6T31Prune.restore = false;
    S6T31Prune.tries = 0;
    served.current.hook = S6T31Prune.run;
    const refused = try S6T31Rpc.ask(&served, a, "read_span", "{\"root_id\":\"school\",\"path\":\"keep.md\",\"start_line\":1,\"end_line\":3}");
    try S6T31Rpc.present(refused, "\"code\":-32005");
    try S6T31Rpc.present(refused, "index not available: the index could not be opened (FileNotFound)");
    try S6T31Rpc.absent(refused, "tide kept still");
    try std.testing.expectEqual(@as(usize, 1), S6T31Prune.tries);
    try std.testing.expect(served.current.generation == null);
    try std.testing.expectEqual(@as(usize, 1), served.current.opens);
    // Put the section back: the next request opens generation 2.
    try tmp.dir.rename("documents-2.hold", tmp.dir, "documents-2.hybseg", io);
    served.current.hook = null;
    try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "index_status", "{}"), "\"generation\":2,");
}

test "S6-T31: rpc.Current, a stat that fails but not for a missing file is told with its name" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var served = try Served.open(std.testing.allocator, io, path, .{});
    defer served.close();
    // A name no file system accepts: `stat` fails with NameTooLong, not FileNotFound.
    const long = try std.testing.allocator.alloc(u8, 5000);
    @memset(long, 'x');
    std.testing.allocator.free(served.current.manifest_path);
    served.current.manifest_path = long;
    const answer = try S6T31Rpc.ask(&served, a, "index_status", "{}");
    try S6T31Rpc.present(answer, "index not available: the index could not be read (NameTooLong); publish the index, then ask again");
    try S6T31Rpc.absent(answer, "no MANIFEST");
    try std.testing.expect(served.current.generation == null);
}

// S6-T31 ruling 29: the racy window. The clock is the test's (`Current.clock`).
const S6T31Clock = struct {
    var now_ns: i96 = 0;
    fn read() i96 {
        return now_ns;
    }
};

const S6T31Racy = struct {
    served: Served,
    tmp: std.testing.TmpDir,
    arena_state: std.heap.ArenaAllocator,

    fn init(self: *S6T31Racy) !void {
        self.arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
        self.tmp = std.testing.tmpDir(.{ .iterate = true });
        const a = self.arena_state.allocator();
        _ = (try apply.applyChanges(a, std.testing.io, self.tmp.dir, s6_t31_first, .{})).ok;
        const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{self.tmp.sub_path});
        self.served = try Served.open(std.testing.allocator, std.testing.io, path, .{});
        self.served.current.clock = S6T31Clock.read;
    }

    fn deinit(self: *S6T31Racy) void {
        self.served.close();
        self.tmp.cleanup();
        self.arena_state.deinit();
    }

    /// The test's clock reads `offset_ns` after the modification time of the
    /// `MANIFEST` now in the folder.
    fn clockAt(self: *S6T31Racy, offset_ns: i96) !void {
        S6T31Clock.now_ns = (try s6t31StatNow(&self.served)).mtime_ns + offset_ns;
    }

    /// Publish generation 2 without week.md, then overwrite what the server
    /// recorded with the new file's identity: the file system "reused everything".
    fn publishAndReuse(self: *S6T31Racy) !void {
        const a = self.arena_state.allocator();
        _ = (try apply.applyChanges(a, std.testing.io, self.tmp.dir, s6_t31_remove_week, .{})).ok;
        self.served.current.identity = try s6t31StatNow(&self.served);
        self.served.current.trusted = false;
    }
};

test "S6-T31: rpc.Current, inside the racy window an identity that repeats is confirmed by the bytes and the server reopens" {
    var racy: S6T31Racy = undefined;
    try racy.init();
    defer racy.deinit();
    const a = racy.arena_state.allocator();
    try racy.publishAndReuse();
    try racy.clockAt(1 * std.time.ns_per_s);
    const status = try S6T31Rpc.ask(&racy.served, a, "index_status", "{}");
    try S6T31Rpc.present(status, "\"generation\":2,");
    try std.testing.expectEqual(@as(usize, 2), racy.served.current.opens);
    try std.testing.expectEqual(@as(usize, 1), racy.served.current.confirms);
    try S6T31Rpc.absent(try S6T31Rpc.ask(&racy.served, a, "find", "{\"query\":\"heron\"}"), s6_t31_name);
}

test "S6-T31: rpc.Current, past the window nothing is confirmed, and an identity that repeats is the documented residual" {
    var racy: S6T31Racy = undefined;
    try racy.init();
    defer racy.deinit();
    const a = racy.arena_state.allocator();
    try racy.publishAndReuse();
    try racy.clockAt(10 * std.time.ns_per_s);
    // The first request finds the clock past the window and trusts the record;
    // the file system said "unchanged", so the old generation is what answers.
    const stale = try S6T31Rpc.ask(&racy.served, a, "read_span", "{\"root_id\":\"school\",\"path\":\"week.md\",\"start_line\":1,\"end_line\":5}");
    try S6T31Rpc.present(stale, s6_t31_text);
    var request: usize = 0;
    while (request < 1000) : (request += 1) _ = try S6T31Rpc.ask(&racy.served, a, "index_status", "{}");
    try std.testing.expectEqual(@as(usize, 0), racy.served.current.confirms);
    try std.testing.expectEqual(@as(usize, 1), racy.served.current.opens);
    try std.testing.expect(racy.served.current.trusted);
}

test "S6-T31: rpc.Current, inside the window with nothing published: confirmations, no reopen" {
    var racy: S6T31Racy = undefined;
    try racy.init();
    defer racy.deinit();
    const a = racy.arena_state.allocator();
    try racy.clockAt(1 * std.time.ns_per_s);
    var request: usize = 0;
    while (request < 10) : (request += 1) try S6T31Rpc.present(try S6T31Rpc.ask(&racy.served, a, "index_status", "{}"), "\"generation\":1,");
    try std.testing.expectEqual(@as(usize, 10), racy.served.current.confirms);
    try std.testing.expectEqual(@as(usize, 1), racy.served.current.opens);
}

test "S6-T31: rpc.Current, a publish between the read of MANIFEST and the last stat is retried" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const io = std.testing.io;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
    const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
    var served = try Served.open(std.testing.allocator, io, path, .{});
    defer served.close();
    _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_remove_week, .{})).ok;
    S6T31Hook.arm(a, tmp.dir, .before_recheck, 1, &served);
    try S6T31Rpc.present(try S6T31Rpc.ask(&served, a, "index_status", "{}"), "\"generation\":3,");
    // Start-up, the attempt that met generation 2 (S3 differed), and the one that read generation 3.
    try std.testing.expectEqual(@as(usize, 3), served.current.opens);
    try std.testing.expect(served.current.identity.?.eql(try s6t31StatNow(&served)));
}

// S6-T31 ruling 30: a read of `MANIFEST` that fails inside the window. The hook
// makes the file unreadable (mode 0) at the window's read; `stat` still works.
const S6T31Unreadable = struct {
    var dir: std.Io.Dir = undefined;
    var restore_at_open: bool = false;

    fn run(current: *Current, at: Current.Step, attempt: usize) void {
        _ = attempt;
        switch (at) {
            .before_confirm => dir.setFilePermissions(current.io, "MANIFEST", std.Io.File.Permissions.fromMode(0), .{}) catch @panic("hook"),
            .before_open => if (restore_at_open) dir.setFilePermissions(current.io, "MANIFEST", std.Io.File.Permissions.default_file, .{}) catch @panic("hook"),
            else => {},
        }
    }
};

test "S6-T31: rpc.Current, a read of MANIFEST that fails inside the window reopens, and answers -32005 if the open fails too" {
    if (builtin.os.tag == .windows) return error.SkipZigTest;
    // A mode-0 file is still readable by root: nothing to show then.
    if (builtin.os.tag != .windows and std.c.geteuid() == 0) return error.SkipZigTest;
    var racy: S6T31Racy = undefined;
    try racy.init();
    defer racy.deinit();
    const a = racy.arena_state.allocator();
    S6T31Unreadable.dir = racy.tmp.dir;
    racy.served.current.hook = S6T31Unreadable.run;
    try racy.clockAt(1 * std.time.ns_per_s);
    // The read fails, the file is readable again when the open comes: reopened, answered.
    S6T31Unreadable.restore_at_open = true;
    try S6T31Rpc.present(try S6T31Rpc.ask(&racy.served, a, "index_status", "{}"), "\"generation\":1,");
    try std.testing.expectEqual(@as(usize, 2), racy.served.current.opens);
    try std.testing.expectEqual(@as(usize, 1), racy.served.current.confirms);
    // The read fails and so does the open: not the old generation, an error.
    S6T31Unreadable.restore_at_open = false;
    const refused = try S6T31Rpc.ask(&racy.served, a, "read_span", "{\"root_id\":\"school\",\"path\":\"week.md\",\"start_line\":1,\"end_line\":5}");
    try S6T31Rpc.present(refused, "\"code\":-32005");
    try S6T31Rpc.present(refused, "index not available: the index could not be opened (");
    try S6T31Rpc.absent(refused, s6_t31_text);
    try std.testing.expect(racy.served.current.generation == null);
    // Readable again: the next request opens it.
    try racy.tmp.dir.setFilePermissions(std.testing.io, "MANIFEST", std.Io.File.Permissions.default_file, .{});
    racy.served.current.hook = null;
    try S6T31Rpc.present(try S6T31Rpc.ask(&racy.served, a, "index_status", "{}"), "\"generation\":1,");
}

test "S6-T31: rpc.Current, a MANIFEST of several blocks is confirmed unchanged without a reopen, and reopened when a byte past the first block differs" {
    var racy: S6T31Racy = undefined;
    try racy.init();
    defer racy.deinit();
    const a = racy.arena_state.allocator();
    // The test build hashes in blocks of 64 bytes (the real one, 64 KiB, is the
    // same loop); the MANIFEST is several blocks long.
    const manifest = try racy.tmp.dir.statFile(std.testing.io, "MANIFEST", .{});
    try std.testing.expect(manifest.size > 2 * Current.fingerprint_block);
    try racy.clockAt(1 * std.time.ns_per_s);
    var request: usize = 0;
    while (request < 5) : (request += 1) try S6T31Rpc.present(try S6T31Rpc.ask(&racy.served, a, "index_status", "{}"), "\"generation\":1,");
    try std.testing.expectEqual(@as(usize, 5), racy.served.current.confirms);
    try std.testing.expectEqual(@as(usize, 1), racy.served.current.opens);
    // Flip the last byte in place (far past the first block), and make the
    // recorded identity equal to the file's: only the bytes tell.
    var file = try racy.tmp.dir.openFile(std.testing.io, "MANIFEST", .{ .mode = .read_write });
    defer file.close(std.testing.io);
    var last: [1]u8 = undefined;
    _ = try file.readPositionalAll(std.testing.io, &last, manifest.size - 1);
    last[0] ^= 0x01;
    try file.writePositionalAll(std.testing.io, &last, manifest.size - 1);
    racy.served.current.identity = try s6t31StatNow(&racy.served);
    try racy.clockAt(1 * std.time.ns_per_s);
    const refused = try S6T31Rpc.ask(&racy.served, a, "read_span", "{\"root_id\":\"school\",\"path\":\"week.md\",\"start_line\":1,\"end_line\":5}");
    try S6T31Rpc.present(refused, "\"code\":-32005");
    try S6T31Rpc.absent(refused, s6_t31_text);
    try std.testing.expectEqual(@as(usize, 6), racy.served.current.confirms);
}

// ------------------------------------------------------------- S6-T32 ---
// `serveLines` over a real file reader whose buffer (8,192 bytes) is larger
// than the limit under test (4,096): a line of 4,096 to 8,191 bytes is
// refused by the limit, one that fills the buffer by `StreamTooLong`; both
// are answered `-32700` and skipped to their newline.

const s6_t32_limit: usize = 4096;
const s6_t32_buffer: usize = 8192;
const s6_t32_answers_capacity: usize = 64 * 1024;

const S6T32 = struct {
    /// The answers `serveLines` wrote for `input`, one per line; the error if it returned one.
    fn run(a: std.mem.Allocator, input: []const u8, tmp: *std.testing.TmpDir) !struct { answers: []const u8, result: anyerror!void } {
        const io = std.testing.io;
        _ = (try apply.applyChanges(a, io, tmp.dir, s6_t31_first, .{})).ok;
        try tmp.dir.writeFile(io, .{ .sub_path = "stdin.txt", .data = input });
        const path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{tmp.sub_path});
        var served = try Served.open(std.testing.allocator, io, path, .{});
        defer served.close();
        const file = try tmp.dir.openFile(io, "stdin.txt", .{});
        defer file.close(io);
        var buffer: [s6_t32_buffer]u8 = undefined;
        var reader = file.readerStreaming(io, &buffer);
        // A bounded writer: a loop that answers without reading on (a missing
        // discard) fills it and fails with a message instead of growing for good.
        var out_buffer: [s6_t32_answers_capacity]u8 = undefined;
        var out: std.Io.Writer = .fixed(&out_buffer);
        const result = serveLines(&served, &reader.interface, &out, s6_t32_limit);
        return .{ .answers = try a.dupe(u8, out.buffered()), .result = result };
    }

    fn padded(a: std.mem.Allocator, id: u32, length: usize) ![]u8 {
        const head = try std.fmt.allocPrint(a, "{{\"jsonrpc\":\"2.0\",\"id\":{d},\"method\":\"index_status\",\"params\":{{}},\"pad\":\"", .{id});
        const tail = "\"}";
        const line = try a.alloc(u8, length);
        @memcpy(line[0..head.len], head);
        @memset(line[head.len .. length - tail.len], 'x');
        @memcpy(line[length - tail.len ..], tail);
        return line;
    }

    /// `serveLines` must end by itself at the end of the input, not with an error.
    fn ended(result: anyerror!void) !void {
        result catch |err| {
            if (err == error.WriteFailed) {
                std.debug.print("serveLines wrote more than {d} bytes of answers: it answers without reading its input on (the rest of an over-long line is not skipped?)\n", .{s6_t32_answers_capacity});
            } else {
                std.debug.print("serveLines returned the error {s}; it should answer and read on\n", .{@errorName(err)});
            }
            return err;
        };
    }

    fn expectRefused(answer: []const u8) !void {
        try std.testing.expect(std.mem.indexOf(u8, answer, "\"id\":null,\"error\":{\"code\":-32700,") != null);
        try std.testing.expect(std.mem.indexOf(u8, answer, "must be shorter than 4096 bytes; split the batch") != null);
    }

    const ordinary = "{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"index_status\",\"params\":{}}";
};

test "S6-T32: rpc.serveLines answers a line of the limit or more with -32700, giving the limit, and reads the next request" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    // One byte under the limit (answered), at the limit, past it but inside the
    // buffer, exactly the buffer, one past it, and far over it (each -32700),
    // each followed by a request that must be answered, not swallowed.
    const lengths = [_]usize{ s6_t32_limit, s6_t32_limit + 1, s6_t32_buffer - 1, s6_t32_buffer, s6_t32_buffer + 1, s6_t32_buffer * 5 + 11 };
    var parts: std.ArrayList([]const u8) = .empty;
    try parts.append(a, try S6T32.padded(a, 1, s6_t32_limit - 1));
    for (lengths, 0..) |length, index| {
        try parts.append(a, try S6T32.padded(a, @intCast(100 + index), length));
        try parts.append(a, try std.fmt.allocPrint(a, "{{\"jsonrpc\":\"2.0\",\"id\":{d},\"method\":\"index_status\",\"params\":{{}}}}", .{200 + index}));
    }
    try parts.append(a, "");
    const run = try S6T32.run(a, try std.mem.join(a, "\n", parts.items), &tmp);
    try S6T32.ended(run.result);
    var lines = std.mem.splitScalar(u8, run.answers, '\n');
    try std.testing.expect(std.mem.indexOf(u8, lines.next().?, "\"id\":1,") != null);
    for (lengths, 0..) |_, index| {
        const refused = lines.next().?;
        S6T32.expectRefused(refused) catch |err| {
            std.debug.print("line {d} of the input (length {d}) was answered: {s}\n", .{ index, lengths[index], refused });
            return err;
        };
        const next = lines.next().?;
        const want = try std.fmt.allocPrint(a, "\"id\":{d},\"result\"", .{200 + index});
        if (std.mem.indexOf(u8, next, want) == null) {
            std.debug.print("the request after the over-long line {d} was not answered: {s}\n", .{ index, next });
            return error.TestUnexpectedResult;
        }
    }
    try std.testing.expectEqualStrings("", lines.next().?);
    try std.testing.expect(lines.next() == null);
}

test "S6-T32: rpc.serveLines, a last line with no newline: answered if short, -32700 and a clean end if over the limit" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const short = try S6T32.run(a, S6T32.ordinary, &tmp);
    try S6T32.ended(short.result);
    try std.testing.expect(std.mem.indexOf(u8, short.answers, "\"id\":7,\"result\"") != null);
    const lengths = [_]usize{ s6_t32_limit, s6_t32_buffer - 1, s6_t32_buffer, s6_t32_buffer * 3 };
    for (lengths) |length| {
        var tmp_long = std.testing.tmpDir(.{ .iterate = true });
        defer tmp_long.cleanup();
        const long = try S6T32.run(a, try S6T32.padded(a, 8, length), &tmp_long);
        try S6T32.ended(long.result);
        try S6T32.expectRefused(std.mem.trimEnd(u8, long.answers, "\n"));
        try std.testing.expectEqual(@as(usize, 1), std.mem.count(u8, long.answers, "\n"));
    }
}

test "S6-T32: rpc.serveLines, a line one byte under the limit is answered whole" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const input = try std.mem.join(a, "\n", &.{ try S6T32.padded(a, 1, s6_t32_limit - 1), S6T32.ordinary, "" });
    const run = try S6T32.run(a, input, &tmp);
    try S6T32.ended(run.result);
    try std.testing.expect(std.mem.indexOf(u8, run.answers, "\"id\":1,") != null);
    try std.testing.expect(std.mem.indexOf(u8, run.answers, "\"id\":7,\"result\"") != null);
}

test "S6-T32: the over-long message names the limit in bytes, for the three servers" {
    var buffer: [512]u8 = undefined;
    const message = lineTooLongMessage(&buffer, max_line_bytes);
    try std.testing.expect(std.mem.indexOf(u8, message, "shorter than 8388608 bytes") != null);
    try std.testing.expect(std.mem.indexOf(u8, message, "split the batch") != null);
    try std.testing.expectEqual(@as(usize, 8 * 1024 * 1024), max_line_bytes);
}
