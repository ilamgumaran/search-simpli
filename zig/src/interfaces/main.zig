const generation_alloc = @import("core").api.generation_alloc;
const engine_module = @import("core").api.engine;
const benchmark = @import("core").api.benchmark;
const chunker = @import("core").api.chunker;
const cli = @import("cli.zig");
const hybrid = @import("core").api.hybrid;
const importer = @import("core").api.importer;
const indexer = @import("core").api.indexer;
const lexical_segment = @import("core").api.lexical_segment;
const lifecycle = @import("core").api.lifecycle;
const mcp = @import("mcp.zig");
const manifest = @import("core").api.manifest;
const postings = @import("core").api.postings;
const rpc = @import("rpc.zig");
const segment = @import("core").api.segment;
const service_module = @import("operations").service;
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    // Every argument is judged by `cli.parseArgs` (S1-T8 criterion 1); this
    // function only prints what it returns and exits.
    var collected: std.ArrayList([]const u8) = .empty;
    defer collected.deinit(init.gpa);
    var arguments = init.minimal.args.iterate();
    _ = arguments.next();
    while (arguments.next()) |argument| try collected.append(init.gpa, argument);

    var message_buffer: [512]u8 = undefined;
    switch (cli.parseArgs(collected.items, &message_buffer)) {
        .usage_error => |usage| {
            std.debug.print("{s}", .{usage.message});
            std.process.exit(usage.status);
        },
        .help => try printHelp(init.io),
        .demo => try runDemo(),
        .benchmark => |b| try benchmark.run(init.io, init.gpa, b.documents, b.dimensions, b.queries, b.mode),
        .init_demo => |path| initDemoSnapshot(init.io, path) catch |err| {
            exitIfStaleGeneration(err);
            try exitIfPathFailure(init.io, err);
            return err;
        },
        .import_json => |i| importSnapshot(init.io, init.gpa, i.snapshot, i.file, i.keep_generations) catch |err| {
            exitIfStaleGeneration(err);
            try exitIfPathFailure(init.io, err);
            return err;
        },
        .serve => |s| (if (s.http) |address|
            serveHttp(init.io, init.gpa, s, address, httpIdleMs(init.environ_map))
        else
            serveSnapshot(init.io, init.gpa, s)) catch |err| {
            try exitIfPathFailure(init.io, err);
            return err;
        },
        // S3-T6: the MCP server; 1 when the index cannot be opened.
        .mcp => |m| {
            const status = try mcp.run(init.io, init.gpa, m);
            if (status != 0) std.process.exit(status);
        },
        .index => |i| {
            var stdout_buffer: [4096]u8 = undefined;
            var stdout_writer = std.Io.File.stdout().writerStreaming(init.io, &stdout_buffer);
            cli.runIndex(init.io, init.gpa, i.folder, i.out, i.options, &stdout_writer.interface) catch |err| {
                if (err == error.NoFreeGeneration) {
                    var line_buffer: [384]u8 = undefined;
                    std.debug.print("error: {s}\n", .{generation_alloc.describeNoFreeGeneration(&line_buffer)});
                    std.process.exit(1);
                }
                exitIfStaleGeneration(err);
                try exitIfPathFailure(init.io, err);
                return err;
            };
            try stdout_writer.flush();
        },
        .query => |q| {
            var stdout_buffer: [8192]u8 = undefined;
            var stdout_writer = std.Io.File.stdout().writerStreaming(init.io, &stdout_buffer);
            // S6-T26: without --json, the query's warnings, one line each.
            var stderr_buffer: [1024]u8 = undefined;
            var stderr_writer = std.Io.File.stderr().writerStreaming(init.io, &stderr_buffer);
            cli.runQuery(init.io, init.gpa, q.path, q.text, q.options, &stdout_writer.interface, &stderr_writer.interface) catch |err| {
                if (err == error.FilenameIndexUnavailable) { std.debug.print("error: FilenameIndexUnavailable: rebuild in a separate directory with --filename-index\n", .{}); std.process.exit(1); }
                try exitIfPathFailure(init.io, err);
                return err;
            };
            try stdout_writer.flush();
            // Rework 1 (ruling 2): only warning lines are in it, and one that
            // cannot be written never changes the exit code.
            stderr_writer.flush() catch {};
        },
        .evidence => |q| {
            var stdout_buffer: [8192]u8 = undefined;
            var stdout_writer = std.Io.File.stdout().writerStreaming(init.io, &stdout_buffer);
            // S6-T26: without --json, the query's warnings, one line each.
            var stderr_buffer: [1024]u8 = undefined;
            var stderr_writer = std.Io.File.stderr().writerStreaming(init.io, &stderr_buffer);
            cli.runEvidence(init.io, init.gpa, q.path, q.text, q.options, &stdout_writer.interface, &stderr_writer.interface) catch |err| {
                if (err == error.FilenameIndexUnavailable) { std.debug.print("error: FilenameIndexUnavailable: rebuild in a separate directory with --filename-index\n", .{}); std.process.exit(1); }
                try exitIfPathFailure(init.io, err);
                return err;
            };
            try stdout_writer.flush();
            // Rework 1 (ruling 2): only warning lines are in it, and one that
            // cannot be written never changes the exit code.
            stderr_writer.flush() catch {};
        },
        // S6-T2: search a folder directly; 2 after a usage line.
        .search => |a| try runSearchCommand(init, a),
        .expand => |a| try runFolderCommand(init, a, cli.runExpand),
        // S3-T4: the folder-knowledge commands; 1 after a refusal's stderr line.
        .find => |a| try runFolderCommand(init, a, cli.runFind),
        // S6-T24: scan an index or, with --folder, a folder.
        .scan => |a| try runFolderCommand(init, a, cli.runScan),
        .outline => |a| try runFolderCommand(init, a, cli.runOutline),
        // S6-T28: one file's profile, and the counts over the scope.
        .profile => |a| try runFolderCommand(init, a, cli.runProfile),
        .folder_profile => |a| try runFolderCommand(init, a, cli.runFolderProfile),
        .read_span => |a| try runFolderCommand(init, a, cli.runReadSpan),
        .list_files => |a| try runFolderCommand(init, a, cli.runListFiles),
        .roots => |a| try runFolderCommand(init, a, cli.runRoots),
        .apply => |a| try runFolderCommand(init, a, cli.runApply),
    }
}

fn runFolderCommand(init: std.process.Init, args: anytype, comptime run: anytype) !void {
    var stdout_buffer: [8192]u8 = undefined;
    var stdout_writer = std.Io.File.stdout().writerStreaming(init.io, &stdout_buffer);
    var stderr_buffer: [1024]u8 = undefined;
    var stderr_writer = std.Io.File.stderr().writerStreaming(init.io, &stderr_buffer);
    const status = run(init.io, init.gpa, args, &stdout_writer.interface, &stderr_writer.interface) catch |err| {
        try exitIfPathFailure(init.io, err);
        return err;
    };
    try stdout_writer.flush();
    try stderr_writer.flush();
    if (status != 0) std.process.exit(status);
}

/// `search`, as `runFolderCommand`, with its warning lines in a writer of
/// their own: flushed after stdout and before the other stderr lines (the
/// order is unchanged), and a failure to write them is ignored (S6-T26
/// rework 1, ruling 2), so the exit code is `main`'s. A usage line or the
/// "files not searched" line that cannot be written still exits 1.
fn runSearchCommand(init: std.process.Init, args: cli.SearchArgs) !void {
    var stdout_buffer: [8192]u8 = undefined;
    var stdout_writer = std.Io.File.stdout().writerStreaming(init.io, &stdout_buffer);
    var stderr_buffer: [1024]u8 = undefined;
    var stderr_writer = std.Io.File.stderr().writerStreaming(init.io, &stderr_buffer);
    var warnings_buffer: [1024]u8 = undefined;
    var warnings_writer = std.Io.File.stderr().writerStreaming(init.io, &warnings_buffer);
    const status = cli.runSearchFolder(init.io, init.gpa, args, &stdout_writer.interface, &stderr_writer.interface, &warnings_writer.interface) catch |err| {
        try exitIfPathFailure(init.io, err);
        return err;
    };
    try stdout_writer.flush();
    warnings_writer.flush() catch {};
    try stderr_writer.flush();
    if (status != 0) std.process.exit(status);
}

/// `--help` goes to stdout and exits 0 (S1-T8 criterion 3).
fn printHelp(io: std.Io) !void {
    var buffer: [256]u8 = undefined;
    var writer = std.Io.File.stdout().writerStreaming(io, &buffer);
    try writer.interface.writeAll(cli.usage_text);
    try writer.flush();
}

/// S6-T25 (S1): a failure to open, read, walk or write a path the caller
/// typed is one line naming it and its cause, and exit 1 (what returning the
/// error gave), with no error trace; for any other error this returns, and
/// `main` returns the error as before.
fn exitIfPathFailure(io: std.Io, err: anyerror) !void {
    const failure = cli.pathFailureOf(err) orelse return;
    var buffer: [1024]u8 = undefined;
    var stderr = std.Io.File.stderr().writerStreaming(io, &buffer);
    if (!try cli.writePathFailure(&stderr.interface, io, failure)) return;
    try stderr.flush();
    std.process.exit(1);
}

/// S6-T21: a caller's own generation number at or below the directory's
/// highest is one line naming the floor and exit 1, with no error trace;
/// for any other error this returns, and `main` returns the error as before.
fn exitIfStaleGeneration(err: anyerror) void {
    if (err != error.StaleGeneration) return;
    var line_buffer: [448]u8 = undefined;
    std.debug.print("error: {s}\n", .{generation_alloc.describeStaleGeneration(&line_buffer)});
    std.process.exit(1);
}

fn importSnapshot(
    io: std.Io,
    allocator: std.mem.Allocator,
    snapshot_path: []const u8,
    interchange_path: []const u8,
    keep_generations: ?usize,
) !void {
    const cwd = std.Io.Dir.cwd();
    var source_file = cwd.openFile(io, interchange_path, .{}) catch |err| return cli.failedAt(.read_file, interchange_path, "", err);
    const source_stat = source_file.stat(io) catch |err| {
        source_file.close(io);
        return cli.failedAt(.read_file, interchange_path, "", err);
    };
    source_file.close(io);
    const source_size = std.math.cast(usize, source_stat.size) orelse return error.IndexTooLarge;
    const source_buffer = try allocator.alloc(u8, source_size);
    defer allocator.free(source_buffer);
    const source = cwd.readFile(io, interchange_path, source_buffer) catch |err| return cli.failedAt(.read_file, interchange_path, "", err);

    var snapshot_dir = cwd.createDirPathOpen(io, snapshot_path, .{}) catch |err| return cli.failedAt(.open_out, snapshot_path, "", err);
    defer snapshot_dir.close(io);
    const report = importer.importJsonKeeping(snapshot_dir, io, allocator, source, keep_generations) catch |err| return cli.failedAt(.import_into, snapshot_path, "", err);
    std.debug.print(
        "imported generation {d}: documents={d} terms={d} postings={d} vector_dimensions={d}\n",
        .{ report.generation, report.documents, report.terms, report.postings, report.vector_dimensions },
    );
}

fn runDemo() !void {
    const documents = demoDocuments();
    var workspace: [documents.len]hybrid.Result = undefined;
    const results = try hybrid.search("hybrid ranking", &.{ 1, 0 }, &documents, &workspace, .{ .top_k = 3, .candidate_k = 2 });

    std.debug.print("query: hybrid ranking\n", .{});
    for (results, 0..) |result, index| {
        std.debug.print("{d}. {s} fused={d:.6}\n", .{ index + 1, result.document_id, result.fused_score });
        std.debug.print("   citation={s}:{d}-{d}\n", .{ result.path, result.start_line, result.end_line });
        if (result.lexical_rank) |rank| {
            std.debug.print("   lexical rank={d} score={d:.6}\n", .{ rank, result.lexical_score });
        }
        if (result.semantic_rank) |rank| {
            std.debug.print("   semantic rank={d} score={d:.6}\n", .{ rank, result.semantic_score });
        }
    }
}

fn initDemoSnapshot(io: std.Io, path: []const u8) !void {
    const documents = demoDocuments();
    var document_storage: [2048]u8 = undefined;
    const documents_encoded = try segment.encode(&documents, &document_storage);
    var terms: [64]postings.TermEntry = undefined;
    var posting_storage: [128]postings.Posting = undefined;
    var lengths: [documents.len]u32 = undefined;
    var fills: [64]usize = undefined;
    const lexical_index = try postings.build(&documents, &terms, &posting_storage, &lengths, &fills);
    var lexical_storage: [4096]u8 = undefined;
    const lexical_encoded = try lexical_segment.encode(lexical_index, &lexical_storage);
    const metadata = try manifest.create(
        1,
        "ascii-alnum-v1",
        "manual-demo-vectors-v1",
        "documents-1.hybseg",
        "lexical-1.hyblex",
        documents_encoded,
        lexical_encoded,
    );
    var manifest_storage: [512]u8 = undefined;
    const manifest_encoded = try manifest.encode(metadata, &manifest_storage);

    var dir = std.Io.Dir.cwd().createDirPathOpen(io, path, .{}) catch |err| return cli.failedAt(.open_out, path, "", err);
    defer dir.close(io);
    lifecycle.publishSerialized(dir, io, manifest_encoded, documents_encoded, lexical_encoded) catch |err| return cli.failedAt(.publish_into, path, "", err);
    std.debug.print("published demo generation 1 to {s}\n", .{path});
}

/// The server's scope and permissions from the command line (S3-T4).
fn serverOf(io: std.Io, allocator: std.mem.Allocator, args: cli.ServeArgs) !rpc.Server {
    var server = rpc.Server{
        .allow_write = args.allow_write,
        .allow_file_reads = args.allow_file_reads,
        .dir_path = args.path,
        .io = io,
        // S6-T33: a write's working memory and the served generation's
        // memory unmap when freed (see `rpc.Served.openWith`).
        .write_allocator = std.heap.page_allocator,
    };
    if (args.roots) |text| server.caller.roots = try splitList(allocator, text);
    if (args.labels) |text| {
        server.caller.labels = try splitList(allocator, text);
        server.caller.request_labels = false;
    }
    return server;
}

fn splitList(allocator: std.mem.Allocator, text: []const u8) ![]const []const u8 {
    var items = std.ArrayList([]const u8).empty;
    var parts = std.mem.splitScalar(u8, text, ',');
    while (parts.next()) |part| try items.append(allocator, part);
    return items.items;
}

fn serveSnapshot(io: std.Io, allocator: std.mem.Allocator, args: cli.ServeArgs) !void {
    var scope_arena = std.heap.ArenaAllocator.init(allocator);
    defer scope_arena.deinit();
    // S4-T6: the served generation owns its arena (`rpc.Generation`); a
    // successful `apply_changes` reloads it (`rpc.Served.handle`).
    var served = rpc.Served.openWith(allocator, std.heap.page_allocator, io, args.path, try serverOf(io, scope_arena.allocator(), args)) catch |err| return cli.failedAt(.open_index, args.path, "", err);
    defer served.close();

    // S6-T32: the one limit of `rpc.max_line_bytes`, as `searchd mcp` has had it; the
    // buffer is untouched until a line fills it, so an idle server holds no more.
    // One byte more than the limit, so that a line of exactly the limit fits the
    // buffer and `rpc.serveLines` itself refuses it.
    const request_buffer = try allocator.alloc(u8, rpc.max_line_bytes + 1);
    defer allocator.free(request_buffer);
    var stdin_reader = std.Io.File.stdin().readerStreaming(io, request_buffer);
    const response_buffer = try allocator.alloc(u8, 16 * 1024);
    defer allocator.free(response_buffer);
    var stdout_writer = std.Io.File.stdout().writerStreaming(io, response_buffer);

    try rpc.serveLines(&served, &stdin_reader.interface, &stdout_writer.interface, rpc.max_line_bytes);
}

/// `serve <dir> --http 127.0.0.1:<port>`: a minimal, loopback-only HTTP
/// front end over the same JSON-RPC handler as stdio `serve`. One
/// connection at a time (accept, read exactly one request, write exactly
/// one response, close); enough to let a local tool or browser issue a
/// request without opening a stdio pipe, without taking on a concurrent
/// server's complexity for a task about indexing, not serving. Only
/// 127.0.0.1 is accepted (an explicit host check, not just bind-address
/// discipline), matching the task's "local only" requirement.
fn serveHttp(io: std.Io, allocator: std.mem.Allocator, args: cli.ServeArgs, address_text: []const u8, idle_ms: u32) !void {
    // `cli.parseArgs` already judged the address (loopback host, numeric port).
    const colon = std.mem.lastIndexOfScalar(u8, address_text, ':').?;
    const port = cli.parseDigits(u16, address_text[colon + 1 ..]).?;

    var scope_arena = std.heap.ArenaAllocator.init(allocator);
    defer scope_arena.deinit();
    // S4-T6: the served generation owns its arena (`rpc.Generation`); a
    // successful `apply_changes` reloads it (`rpc.Served.handle`).
    var served = rpc.Served.openWith(allocator, std.heap.page_allocator, io, args.path, try serverOf(io, scope_arena.allocator(), args)) catch |err| return cli.failedAt(.open_index, args.path, "", err);
    defer served.close();

    var loopback = std.Io.net.IpAddress.fromIp6(std.Io.net.Ip6Address.fromIp4(std.Io.net.Ip4Address.loopback(port)));
    var server = try loopback.listen(io, .{});
    defer server.deinit(io);
    std.debug.print("serving http://127.0.0.1:{d} (POST a JSON-RPC request body to any path)\n", .{port});

    while (true) {
        var stream = server.accept(io) catch |err| {
            std.debug.print("accept failed: {t}\n", .{err});
            continue;
        };
        defer stream.close(io);
        handleHttpConnection(io, allocator, &served, stream, idle_ms) catch |err| {
            std.debug.print("http connection error: {t}\n", .{err});
        };
    }
}

/// S6-T32: how long a connection may send no bytes while the server reads its
/// headers or its body before it is answered 408 and closed.
const http_idle_ms_default: u32 = 30_000;

/// The idle limit in milliseconds: 30 s, or the environment's
/// `SEARCH_SIMPLI_HTTP_IDLE_MS` when it is a whole number from 1 to 600,000;
/// anything else (empty, zero, negative, not a number, larger) means 30 s. A
/// knob for the tests, which do not wait 30 s; only this front end reads it.
fn httpIdleMs(environ: *const std.process.Environ.Map) u32 {
    const text = environ.get("SEARCH_SIMPLI_HTTP_IDLE_MS") orelse return http_idle_ms_default;
    // Parsed wide and compared before narrowing: no value can overflow `poll`'s i32.
    const value = std.fmt.parseInt(i64, text, 10) catch return http_idle_ms_default;
    if (value < 1 or value > http_idle_ms_max) return http_idle_ms_default;
    return @intCast(value);
}

const http_idle_ms_max: i64 = 600_000;

/// A reader of an accepted connection that gives up when no byte arrives
/// within `idle_ms` (the standard library's stream reader has no time limit;
/// `SO_RCVTIMEO` is not usable with it: its `read` treats `EAGAIN` as a bug
/// and panics in Debug). Before each read of the socket it waits in `poll`;
/// on a timeout it fails with `error.ReadFailed` and sets `timed_out`.
const TimedReader = struct {
    io: std.Io,
    handle: std.Io.net.Socket.Handle,
    idle_ms: u32,
    timed_out: bool = false,
    interface: std.Io.Reader,

    fn init(stream: std.Io.net.Stream, io: std.Io, buffer: []u8, idle_ms: u32) TimedReader {
        return .{
            .io = io,
            .handle = stream.socket.handle,
            .idle_ms = idle_ms,
            .interface = .{
                .vtable = &.{ .stream = streamImpl, .readVec = readVec },
                .buffer = buffer,
                .seek = 0,
                .end = 0,
            },
        };
    }

    fn streamImpl(io_r: *std.Io.Reader, io_w: *std.Io.Writer, limit: std.Io.Limit) std.Io.Reader.StreamError!usize {
        const dest = limit.slice(try io_w.writableSliceGreedy(1));
        var data: [1][]u8 = .{dest};
        const n = try readVec(io_r, &data);
        io_w.advance(n);
        return n;
    }

    fn readVec(io_r: *std.Io.Reader, data: [][]u8) std.Io.Reader.Error!usize {
        const r: *TimedReader = @alignCast(@fieldParentPtr("interface", io_r));
        var fds = [1]std.posix.pollfd{.{ .fd = r.handle, .events = std.posix.POLL.IN, .revents = 0 }};
        const ready = std.posix.poll(&fds, @intCast(r.idle_ms)) catch return error.ReadFailed;
        if (ready == 0) {
            r.timed_out = true;
            return error.ReadFailed;
        }
        const io = r.io;
        var iovecs_buffer: [8][]u8 = undefined;
        const dest_n, const data_size = try io_r.writableVector(&iovecs_buffer, data);
        const dest = iovecs_buffer[0..dest_n];
        std.debug.assert(dest[0].len > 0);
        const n = io.vtable.netRead(io.userdata, r.handle, dest) catch return error.ReadFailed;
        if (n == 0) return error.EndOfStream;
        if (n > data_size) {
            io_r.end += n - data_size;
            return data_size;
        }
        return n;
    }
};

fn writeHttp(writer: *std.Io.Writer, status: []const u8, body: []const u8) !void {
    try writer.print(
        "HTTP/1.1 {s}\r\nContent-Type: application/json\r\nContent-Length: {d}\r\nConnection: close\r\n\r\n",
        .{ status, body.len },
    );
    try writer.writeAll(body);
    try writer.flush();
}

const http_timeout_body = "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32700,\"message\":\"Request timeout: the connection sent no bytes within the time limit; it is closed\"}}";

/// Reads the request line and the headers; returns the `Content-Length` (0 when
/// there is none).
fn readHttpHead(reader: *std.Io.Reader) !usize {
    // Minimal request parse: no keep-alive, no chunked transfer encoding, no
    // routing by path -- any method/path with a JSON-RPC body works, matching
    // this server's single purpose.
    _ = try reader.takeDelimiterInclusive('\n'); // the request line, not inspected
    var content_length: usize = 0;
    while (true) {
        const header_line = reader.takeDelimiterInclusive('\n') catch |err| switch (err) {
            error.ReadFailed => return err, // a time limit or a broken connection: not the end of the headers
            else => break,
        };
        const trimmed = std.mem.trim(u8, header_line, " \t\r\n");
        if (trimmed.len == 0) break;
        if (std.ascii.startsWithIgnoreCase(trimmed, "content-length:")) {
            const value = std.mem.trim(u8, trimmed["content-length:".len..], " \t");
            content_length = std.fmt.parseInt(usize, value, 10) catch 0;
        }
    }
    return content_length;
}

fn handleHttpConnection(
    io: std.Io,
    allocator: std.mem.Allocator,
    served: *rpc.Served,
    stream: std.Io.net.Stream,
    idle_ms: u32,
) !void {
    var read_buffer: [64 * 1024]u8 = undefined;
    var stream_reader = TimedReader.init(stream, io, &read_buffer, idle_ms);
    var write_buffer: [64 * 1024]u8 = undefined;
    var stream_writer = stream.writer(io, &write_buffer);

    const content_length = readHttpHead(&stream_reader.interface) catch |err| switch (err) {
        // No byte within the limit (or the connection broke): answer 408 if it can still be written.
        error.ReadFailed => {
            if (!stream_reader.timed_out) return err;
            writeHttp(&stream_writer.interface, "408 Request Timeout", http_timeout_body) catch {};
            return;
        },
        else => return err,
    };

    // S3-T4: a read_span answer can hold 256 KiB of text, so the response
    // grows as needed instead of a fixed 64 KiB buffer.
    var response: std.Io.Writer.Allocating = .init(allocator);
    defer response.deinit();
    const response_writer = &response.writer;
    if (content_length >= rpc.max_line_bytes) {
        // S6-T32: a body of the one limit's size or more (`rpc.max_line_bytes`,
        // as the other two servers) is 413, written before any of the body is
        // read. The body is then read and dropped, up to `http_discard_bytes`,
        // until the client closes or sends nothing for the time limit; past
        // that bound the connection is closed with the rest unread (a client
        // still sending may see a reset).
        try rpc.writeLineTooLong(response_writer, rpc.max_line_bytes);
        try writeHttp(&stream_writer.interface, "413 Payload Too Large", response.written());
        _ = stream_reader.interface.discardShort(@min(content_length, http_discard_bytes)) catch {};
        return;
    }
    if (content_length == 0) {
        try response_writer.writeAll("{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32700,\"message\":\"Parse error\"}}");
    } else {
        // Allocated for this request and freed after it: no standing buffer.
        const body = try allocator.alloc(u8, content_length);
        defer allocator.free(body);
        stream_reader.interface.readSliceAll(body) catch |err| switch (err) {
            error.ReadFailed => {
                if (!stream_reader.timed_out) return err;
                writeHttp(&stream_writer.interface, "408 Request Timeout", http_timeout_body) catch {};
                return;
            },
            else => return err,
        };
        try served.handle(body, response_writer);
    }
    try writeHttp(&stream_writer.interface, "200 OK", response.written());
}

/// How much of an over-long body `serve --http` reads and drops before it
/// answers 413 and closes (S6-T32).
const http_discard_bytes: usize = 64 * 1024 * 1024;

fn demoDocuments() [3]hybrid.Document {
    return .{
        .{ .id = "hybrid-guide", .text = "hybrid retrieval combines lexical and semantic ranks with reciprocal rank fusion", .vector = &.{ 0.9, 0.1 }, .path = "guides/hybrid.md", .start_line = 1, .end_line = 6 },
        .{ .id = "lexical-guide", .text = "BM25 is an exact lexical ranking function", .vector = &.{ 0.1, 0.9 }, .path = "guides/lexical.md", .start_line = 10, .end_line = 12 },
        .{ .id = "semantic-guide", .text = "meaning based retrieval finds paraphrases", .vector = &.{ 1, 0 }, .path = "guides/semantic.md", .start_line = 20, .end_line = 22 },
    };
}
