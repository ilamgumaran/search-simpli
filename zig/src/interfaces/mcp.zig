//! `searchd mcp <dir> [--roots a,b] [--labels l1,l2] [--baseline]
//! [--allow-write] [--allow-file-reads]`: the index as a Model Context
//! Protocol server over stdio (S3-T6; CAP-19 FR-24 realizing CAP-13;
//! `docs/folder-knowledge-implementation.md` section 11, `docs/mcp-server.md`).
//!
//! **Transport.** Newline-delimited JSON-RPC 2.0 on stdin/stdout, as MCP's
//! stdio transport specifies: one message per line, no embedded newline,
//! nothing but protocol messages on stdout. The protocol revision is pinned
//! (`protocol_version`); `initialize` answers it whatever the client asks
//! (MCP's negotiation: a server that does not support the requested
//! revision answers one it does, and the client decides).
//!
//! **Methods.** `initialize`, `notifications/initialized`, `ping`,
//! `tools/list`, `tools/call`, `resources/list`, `resources/read`,
//! `resources/templates/list` (one template, `search://{root_id}/{path}`);
//! `notifications/cancelled` is accepted and ignored (every request is
//! answered before the next line is read, so nothing is ever in flight).
//! Any other request is `-32601`; any other notification is ignored.
//!
//! **Tools.** The read tools by default (eight, `scan` since S6-T24, `profile`
//! and `folder_profile` since S6-T28: eleven); `--baseline` lists exactly
//! CAP-13's four (`search_knowledge`, `read_chunk`, `list_sources`,
//! `index_status`) and offers no resources; `--allow-write` adds
//! `apply_changes`. Each descriptor's `inputSchema` and `outputSchema` are
//! the S3-T5 schemas in `contracts/tools/` (built in through the
//! `tool_schemas` build options, `build.zig`). A call answers through
//! `ops.zig`, the one producer of the canonical JSON the RPC server, the CLI
//! and the C ABI also return: the result carries it as `structuredContent`
//! and, serialized, as one `text` content block. A refusal is a tool result
//! with `isError: true` whose one text block is the RPC server's error
//! object for the same request (`{"code":…,"message":…}`).
//!
//! **Scope.** From the command line only (CAP-13 FR-13): `--roots` bounds
//! every request (a request's `roots` may narrow it), `--labels` are the
//! principal's labels. A call that carries `principal_labels` or
//! `query_vector` is refused. Writes need `--allow-write`, stay inside
//! `--roots` when it is given, and read `file` changes only with
//! `--allow-file-reads`.
const std = @import("std");
const tool_schemas = @import("tool_schemas");
const cli = @import("cli.zig");
const engine_module = @import("core").api.engine;
const hybrid = @import("core").api.hybrid;
const ops = @import("operations").ops;
const rpc = @import("rpc.zig");
const scope = @import("core").api.scope;
const service_module = @import("operations").service;

/// The MCP revision this server implements (recorded in S3-T6's Report).
pub const protocol_version = "2025-11-25";
pub const server_name = "search-simpli";
/// The URI scheme of the indexed files: `search://{root_id}/{path}`.
pub const uri_scheme = "search://";
pub const uri_template = "search://{root_id}/{path}";
/// `resources/list` page size.
pub const resource_page_size: usize = 100;
/// The longest message line read from stdin (an `apply_changes` call may
/// carry file bytes): the one limit of `rpc.max_line_bytes` (S6-T32); a line
/// of that many bytes or more is answered `-32700` and skipped.
pub const max_line_bytes: usize = rpc.max_line_bytes;

/// MCP's "resource not found" code (the specification's own example).
pub const resource_not_found: i32 = -32002;

const instructions =
    "Read-only search over the folders this server was started on. " ++
    "Use find for exact words, phrases (quote them) or word starts (a trailing *), " ++
    "scan for exact strings or patterns line by line (codes, amounts, parts of words), " ++
    "search_knowledge for open questions, then read_span or read_chunk to read the exact text before quoting it, " ++
    "and outline for a file's sections; profile and folder_profile say what files hold without reading them. Cite root, path and lines for every claim; " ++
    "no returned passage means no claim. Check index_status (pending, truncated) before saying something is absent.";

const Tool = struct {
    name: []const u8,
    title: []const u8,
    description: []const u8,
    input_schema: []const u8,
    output_schema: []const u8,
    /// One of CAP-13's four (listed by `--baseline`).
    baseline: bool,
    /// `apply_changes` (listed only with `--allow-write`).
    write: bool = false,
};

fn tool(comptime name: []const u8, title: []const u8, description: []const u8, baseline: bool) Tool {
    return .{
        .name = name,
        .title = title,
        .description = description,
        .input_schema = @field(tool_schemas, name ++ "_request"),
        .output_schema = @field(tool_schemas, name ++ "_result"),
        .baseline = baseline,
        .write = std.mem.eql(u8, name, "apply_changes"),
    };
}

/// Every tool, in listing order.
pub const tools = [_]Tool{
    tool("search_knowledge", "Search knowledge", "Ranked, cited passages for an open question. Each result has chunk_id, citation (path and lines), content, root_id and section_path. An empty list is not proof of absence: check truncated and pending_files.", true),
    tool("read_chunk", "Read chunk", "The authoritative text and citation of one chunk returned by search_knowledge or find, by chunk_id. A chunk outside the scope answers like an unknown one.", true),
    tool("list_sources", "List sources", "The indexed source paths with their chunk counts, sorted; no content.", true),
    tool("index_status", "Index status", "Readiness and freshness of the selected folders: generation, counts, pending files, truncated, roots, and whether exact spans are available.", true),
    tool("find", "Find", "Exact finding: every word (words), an exact phrase (a quoted query) or word starts (a trailing *). Hits with root, path, section, lines and a snippet; per-file counts; a cursor for the next page.", false),
    tool("outline", "Outline", "The headings (level, text, line range) and front matter of one indexed file.", false),
    tool("read_span", "Read span", "The exact original text of lines start_line..end_line of one file (1-based, inclusive), with up to 20 lines of context and its sha256; at most 400 lines and 256 KiB.", false),
    tool("list_files", "List files", "A listing (not a search) of the indexed and pending files by root and path, with sizes, chunk counts and chunker; paged.", false),
    tool("scan", "Scan", "Every line holding an exact string (literal) or matching a pattern (regex subset), in path then line order: path, line, text (at most 512 bytes; in regex mode at most 16 matches a line are listed and text ends where a 17th starts, matches_truncated), code-point match offsets, optional context; per-file cap, a time budget and a cursor for the next page. Not ranked and not tokenized: use it for codes, amounts, punctuation and parts of words.", false),
    tool("profile", "Profile", "What one file holds, without reading it: kind, size, lines, scripts, title, headings, its distinctive terms, dates and months, numbers, table shape, modified time, content hash and exact copies in scope. profile is null (warning not_profiled) when the file has no record.", false),
    tool("folder_profile", "Folder profile", "What the files in scope hold: counts by kind, first script and top folder, the date range, the scope's 20 distinctive terms and exact copies. Counts, not a listing.", false),
    tool("apply_changes", "Apply changes", "Host-fed changes: add, change, remove, move or mark pending files, publishing one new index generation. Present only when the server runs with --allow-write.", false),
};

/// What the server was started with.
pub const Options = struct {
    /// `--roots`, `--labels`; a request never states labels.
    caller: ops.Caller = .{},
    baseline: bool = false,
    allow_write: bool = false,
    allow_file_reads: bool = false,
    /// The served index directory (`apply_changes` publishes into it).
    dir_path: ?[]const u8 = null,
    io: ?std.Io = null,
    /// S6-T33: as `rpc.Server.write_allocator`: where a write's working
    /// memory comes from (`run` passes `std.heap.page_allocator`); null: the
    /// request's own allocator.
    write_allocator: ?std.mem.Allocator = null,
};

/// One client's session (one stdio stream).
pub const Session = struct {
    options: Options,
    /// `initialize` was answered.
    initialized: bool = false,
    /// `notifications/initialized` arrived.
    client_ready: bool = false,
    /// Set by a successful `apply_changes`: reopen the index before the
    /// next message.
    reopen: bool = false,
    /// S6-T31: the words of the refusal while the index is not available
    /// (`rpc.Current.refresh`), else null. Set before each line; it points
    /// into the server's state, never into a generation.
    unavailable: ?[]const u8 = null,

    pub fn listed(session: Session, entry: Tool) bool {
        if (entry.write) return session.options.allow_write and !session.options.baseline;
        return entry.baseline or !session.options.baseline;
    }
};

pub fn toolNamed(name: []const u8) ?Tool {
    for (tools) |entry| if (std.mem.eql(u8, entry.name, name)) return entry;
    return null;
}

// ------------------------------------------------------------ messages ---

/// Answer one stdin line. Returns whether a response was written (a
/// notification, or a response sent by the client, gets none). The line's
/// JSON and everything allocated come from `allocator` (an arena per line).
pub fn handleLine(
    session: *Session,
    service: ?service_module.Service,
    workspaces: ?ops.Workspaces,
    line: []const u8,
    allocator: std.mem.Allocator,
    output: *std.Io.Writer,
) !bool {
    const value = std.json.parseFromSliceLeaky(std.json.Value, allocator, line, .{}) catch |err| switch (err) {
        error.OutOfMemory => return err,
        else => {
            try writeError(output, null, -32700, "Parse error", null);
            return true;
        },
    };
    const message = switch (value) {
        .object => |object| object,
        .array => {
            // MCP (since 2025-06-18) does not use JSON-RPC batches.
            try writeError(output, null, -32600, "Invalid Request: batches are not supported", null);
            return true;
        },
        else => {
            try writeError(output, null, -32600, "Invalid Request", null);
            return true;
        },
    };
    const id = message.get("id");
    const usable_id: ?std.json.Value = if (id) |v| (if (validId(v)) v else null) else null;
    const jsonrpc_ok = if (message.get("jsonrpc")) |v| v == .string and std.mem.eql(u8, v.string, "2.0") else false;
    const method_value = message.get("method");
    if (method_value == null) {
        // A response from the client (this server sends no requests): ignored.
        if (jsonrpc_ok and id != null and (message.get("result") != null or message.get("error") != null)) return false;
        try writeError(output, usable_id, -32600, "Invalid Request", null);
        return true;
    }
    if (!jsonrpc_ok or method_value.? != .string) {
        try writeError(output, usable_id, -32600, "Invalid Request", null);
        return true;
    }
    const method = method_value.?.string;
    const params: std.json.ObjectMap = if (message.get("params")) |p| switch (p) {
        .object => |object| object,
        .null => .empty,
        else => {
            if (id == null) return false;
            try writeError(output, usable_id, -32602, "Invalid params: params must be an object", null);
            return true;
        },
    } else .empty;

    if (id == null) {
        // A notification: never answered.
        if (std.mem.eql(u8, method, "notifications/initialized")) session.client_ready = true;
        return false;
    }
    if (usable_id == null) {
        // MCP request ids are strings or integers, never null.
        try writeError(output, null, -32600, "Invalid Request: id must be a string or an integer", null);
        return true;
    }

    if (std.mem.eql(u8, method, "ping")) {
        try writeResultRaw(output, usable_id, "{}");
        return true;
    }
    if (std.mem.eql(u8, method, "initialize")) {
        try initialize(session, params, usable_id, output);
        return true;
    }
    if (!session.initialized) {
        try writeError(output, usable_id, -32600, "Invalid Request: send initialize first", null);
        return true;
    }
    if (std.mem.eql(u8, method, "tools/list")) {
        try listTools(session.*, params, usable_id, output);
    } else if (std.mem.eql(u8, method, "tools/call")) {
        try callTool(session, service, workspaces, params, usable_id, allocator, output);
    } else if (!session.options.baseline and std.mem.eql(u8, method, "resources/list")) {
        const opened = service orelse return refuseUnavailable(session.*, output, usable_id);
        try listResources(session.*, opened, params, usable_id, allocator, output);
    } else if (!session.options.baseline and std.mem.eql(u8, method, "resources/read")) {
        const opened = service orelse return refuseUnavailable(session.*, output, usable_id);
        try readResource(session.*, opened, params, usable_id, allocator, output);
    } else if (!session.options.baseline and std.mem.eql(u8, method, "resources/templates/list")) {
        try listTemplates(params, usable_id, output);
    } else {
        try writeError(output, usable_id, -32601, "Method not found", null);
    }
    return true;
}

fn initialize(session: *Session, params: std.json.ObjectMap, id: ?std.json.Value, output: *std.Io.Writer) !void {
    if (session.initialized) return writeError(output, id, -32600, "Invalid Request: initialize was already answered", null);
    const requested = params.get("protocolVersion") orelse return writeError(output, id, -32602, "Invalid params: protocolVersion is required", null);
    if (requested != .string) return writeError(output, id, -32602, "Invalid params: protocolVersion must be a string", null);
    session.initialized = true;
    var json = std.json.Stringify{ .writer = output };
    try responseStart(&json, id);
    try json.objectField("result");
    try json.beginObject();
    try json.objectField("protocolVersion");
    try json.write(protocol_version);
    try json.objectField("capabilities");
    try json.beginObject();
    try json.objectField("tools");
    try json.write(.{ .listChanged = false });
    if (!session.options.baseline) {
        try json.objectField("resources");
        try json.write(.{ .subscribe = false, .listChanged = false });
    }
    try json.endObject();
    try json.objectField("serverInfo");
    try json.write(.{ .name = server_name, .title = "Search Simpli", .version = tool_schemas.contracts_version });
    try json.objectField("instructions");
    try json.write(instructions);
    try json.endObject();
    try json.endObject();
}

/// MCP's opaque pagination: every listed tool fits one page, so any cursor
/// is unknown.
fn listTools(session: Session, params: std.json.ObjectMap, id: ?std.json.Value, output: *std.Io.Writer) !void {
    if (params.get("cursor")) |cursor| if (cursor != .null)
        return writeError(output, id, -32602, "Invalid params: unknown cursor", null);
    var json = std.json.Stringify{ .writer = output };
    try responseStart(&json, id);
    try json.objectField("result");
    try json.beginObject();
    try json.objectField("tools");
    try json.beginArray();
    for (tools) |entry| {
        if (!session.listed(entry)) continue;
        try json.beginObject();
        try json.objectField("name");
        try json.write(entry.name);
        try json.objectField("title");
        try json.write(entry.title);
        try json.objectField("description");
        try json.write(entry.description);
        try json.objectField("inputSchema");
        try writeRaw(&json, entry.input_schema);
        try json.objectField("outputSchema");
        try writeRaw(&json, entry.output_schema);
        try json.objectField("annotations");
        if (entry.write) {
            try json.write(.{ .readOnlyHint = false, .destructiveHint = true, .idempotentHint = false, .openWorldHint = false });
        } else {
            try json.write(.{ .readOnlyHint = true, .destructiveHint = false, .idempotentHint = true, .openWorldHint = false });
        }
        try json.endObject();
    }
    try json.endArray();
    try json.endObject();
    try json.endObject();
}

// ----------------------------------------------------------- tools/call ---

/// The outcome of one tool call: the canonical JSON, or the RPC server's
/// error object for the same request.
const Outcome = union(enum) {
    ok: []const u8,
    refused: struct { code: i32, message: []const u8 },
};

/// S6-T31: a resources request while no index is available: a JSON-RPC
/// error, `-32005` "index not available: ...".
fn refuseUnavailable(session: Session, output: *std.Io.Writer, id: ?std.json.Value) !bool {
    try writeError(output, id, rpc.unavailable_code, session.unavailable orelse "index not available", null);
    return true;
}

fn callTool(
    session: *Session,
    service: ?service_module.Service,
    workspaces: ?ops.Workspaces,
    params: std.json.ObjectMap,
    id: ?std.json.Value,
    allocator: std.mem.Allocator,
    output: *std.Io.Writer,
) !void {
    const name_value = params.get("name") orelse return writeError(output, id, -32602, "Invalid params: name is required", null);
    if (name_value != .string) return writeError(output, id, -32602, "Invalid params: name must be a string", null);
    const name = name_value.string;
    const entry = toolNamed(name) orelse return unknownTool(output, id, name, allocator);
    if (!session.listed(entry)) return unknownTool(output, id, name, allocator);
    const arguments_value: ?std.json.Value = params.get("arguments");
    const arguments: std.json.ObjectMap = if (arguments_value) |v| switch (v) {
        .object => |object| object,
        .null => .empty,
        else => return writeError(output, id, -32602, "Invalid params: arguments must be an object", null),
    } else .empty;
    // S6-T31: no index, no answer: an `isError` result with the same
    // `{code,message}` object a refused call carries.
    const outcome = if (service) |opened|
        try runTool(session, opened, workspaces.?, entry, arguments, allocator)
    else
        refusal(rpc.unavailable_code, session.unavailable orelse "index not available");
    try writeToolResult(output, id, outcome, allocator);
}

fn unknownTool(output: *std.Io.Writer, id: ?std.json.Value, name: []const u8, allocator: std.mem.Allocator) !void {
    try writeError(output, id, -32602, try std.fmt.allocPrint(allocator, "Unknown tool: {s}", .{name}), null);
}

/// Run `entry` on `arguments` (exactly what the RPC server would run for
/// the method of the same name, with the server's scope).
pub fn runTool(
    session: *Session,
    service: service_module.Service,
    workspaces: ops.Workspaces,
    entry: Tool,
    arguments: std.json.ObjectMap,
    allocator: std.mem.Allocator,
) !Outcome {
    // CAP-13 FR-13: the principal and the query vector are never the caller's.
    if (arguments.get("principal_labels") != null)
        return refusal(-32602, "Invalid params: principal_labels comes from the server's command line (--labels), never from a request");
    if (arguments.get("query_vector") != null)
        return refusal(-32602, "Invalid params: query_vector is not accepted over MCP (CAP-13: no caller-supplied vectors)");
    const caller = session.options.caller;
    const name = entry.name;
    const result: ops.Result = if (std.mem.eql(u8, name, "search_knowledge"))
        ops.searchKnowledge(allocator, service, arguments, caller, workspaces) catch |err| switch (err) {
            error.OutOfMemory => return err,
            error.OperationFailed => return refusal(-32603, "Internal error"),
        }
    else if (std.mem.eql(u8, name, "read_chunk"))
        try ops.readChunk(allocator, service, arguments, caller)
    else if (std.mem.eql(u8, name, "list_sources"))
        ops.listSources(allocator, service, arguments, caller, workspaces) catch |err| switch (err) {
            error.OutOfMemory => return err,
            error.OperationFailed => return refusal(-32603, "Internal error"),
        }
    else if (std.mem.eql(u8, name, "index_status"))
        try ops.indexStatus(allocator, service, arguments, caller)
    else if (std.mem.eql(u8, name, "find"))
        try ops.find(allocator, service, arguments, caller)
    else if (std.mem.eql(u8, name, "outline"))
        try ops.outline(allocator, service, arguments, caller)
    else if (std.mem.eql(u8, name, "read_span"))
        try ops.readSpan(allocator, service, arguments, caller)
    else if (std.mem.eql(u8, name, "list_files"))
        try ops.listFiles(allocator, service, arguments, caller)
    else if (std.mem.eql(u8, name, "scan"))
        try ops.scan(allocator, service, arguments, caller)
    else if (std.mem.eql(u8, name, "profile"))
        try ops.profileOf(allocator, service, arguments, caller)
    else if (std.mem.eql(u8, name, "folder_profile"))
        try ops.folderProfile(allocator, service, arguments, caller)
    else if (std.mem.eql(u8, name, "apply_changes"))
        return applyChanges(session, arguments, allocator)
    else
        unreachable;
    return outcomeOf(result, allocator);
}

fn refusal(code: i32, message: []const u8) Outcome {
    return .{ .refused = .{ .code = code, .message = message } };
}

/// The RPC server's mapping (`rpc.errorCodeOf`, "Invalid params: <reason>").
fn outcomeOf(result: ops.Result, allocator: std.mem.Allocator) !Outcome {
    return switch (result) {
        .ok => |text| .{ .ok = text },
        .failed => |failure| .{ .refused = .{
            .code = rpc.errorCodeOf(failure.code),
            .message = if (failure.code == .invalid_argument) try std.fmt.allocPrint(allocator, "Invalid params: {s}", .{failure.message}) else failure.message,
        } },
    };
}

/// `apply_changes` (only with `--allow-write`): the arguments are the change
/// request itself (section 6). Every root it names, declared or changed,
/// must be inside `--roots` when that is given (FR-24: host-authorized
/// roots); `file` changes are read only with `--allow-file-reads`.
fn applyChanges(session: *Session, arguments: std.json.ObjectMap, allocator: std.mem.Allocator) !Outcome {
    if (session.options.caller.roots) |bound| {
        for ([_][]const u8{ "roots", "changes" }) |field| {
            const list = arguments.get(field) orelse continue;
            if (list != .array) continue;
            for (list.array.items) |item| {
                if (item != .object) continue;
                const root_value = item.object.get("root_id") orelse continue;
                if (root_value != .string) continue;
                for (bound) |allowed| {
                    if (std.mem.eql(u8, allowed, root_value.string)) break;
                } else return refusal(-32602, try std.fmt.allocPrint(allocator, "Invalid params: root \"{s}\" is outside the server's --roots", .{root_value.string}));
            }
        }
    }
    const io = session.options.io orelse return refusal(-32603, "Internal error");
    // S6-T33: the copy of the request and the build's working memory come
    // from an allocator that unmaps on free; the answer is copied into
    // `allocator` before the arena goes.
    var write_arena: ?std.heap.ArenaAllocator = if (session.options.write_allocator) |w| std.heap.ArenaAllocator.init(w) else null;
    defer if (write_arena) |*w| w.deinit();
    const work = if (write_arena) |*w| w.allocator() else allocator;
    const request_json = try std.json.Stringify.valueAlloc(work, std.json.Value{ .object = arguments }, .{});
    var dir = std.Io.Dir.cwd().openDir(io, session.options.dir_path orelse ".", .{ .iterate = true }) catch return refusal(-32603, "Internal error");
    defer dir.close(io);
    const result = ops.applyChanges(work, io, dir, request_json, .{ .allow_file_reads = session.options.allow_file_reads, .write_roots = session.options.caller.roots, .write_labels = if (session.options.caller.roots != null or session.options.caller.labels.len != 0) session.options.caller.labels else null }) catch |err| {
        if (err == error.OutOfMemory) return err;
        if (err == error.WriterBusy) return refusal(-32006, "Writer busy: another writer holds WRITER.LOCK");
        return refusal(-32603, try std.fmt.allocPrint(allocator, "Internal error: {s}", .{@errorName(err)}));
    };
    if (result == .ok and !ops.keptGeneration(result)) session.reopen = true;
    const outcome = try outcomeOf(result, allocator);
    if (write_arena == null) return outcome;
    return switch (outcome) {
        .ok => |text| .{ .ok = try allocator.dupe(u8, text) },
        .refused => |refused| .{ .refused = .{ .code = refused.code, .message = try allocator.dupe(u8, refused.message) } },
    };
}

fn writeToolResult(output: *std.Io.Writer, id: ?std.json.Value, outcome: Outcome, allocator: std.mem.Allocator) !void {
    var json = std.json.Stringify{ .writer = output };
    try responseStart(&json, id);
    try json.objectField("result");
    try json.beginObject();
    try json.objectField("content");
    try json.beginArray();
    try json.beginObject();
    try json.objectField("type");
    try json.write("text");
    try json.objectField("text");
    switch (outcome) {
        .ok => |text| try json.write(text),
        .refused => |refused| try json.write(try std.json.Stringify.valueAlloc(allocator, .{ .code = refused.code, .message = refused.message }, .{})),
    }
    try json.endObject();
    try json.endArray();
    switch (outcome) {
        .ok => |text| {
            try json.objectField("structuredContent");
            try writeRaw(&json, text);
            try json.objectField("isError");
            try json.write(false);
        },
        .refused => {
            try json.objectField("isError");
            try json.write(true);
        },
    }
    try json.endObject();
    try json.endObject();
}

// ------------------------------------------------------------ resources ---

fn serverScope(session: Session) scope.Request {
    return .{ .roots = session.options.caller.roots, .principal_labels = session.options.caller.labels };
}

/// `resources/list`: the visible indexed files whose bytes the index
/// retained (the ones `resources/read` can answer), by root then path,
/// `resource_page_size` per page; the cursor is `"<generation>:<offset>"`.
fn listResources(session: Session, service: service_module.Service, params: std.json.ObjectMap, id: ?std.json.Value, allocator: std.mem.Allocator, output: *std.Io.Writer) !void {
    const generation = service.engine.generation;
    var offset: usize = 0;
    if (params.get("cursor")) |cursor| switch (cursor) {
        .null => {},
        .string => |text| offset = parseCursor(text, generation) orelse
            return writeError(output, id, -32602, "Invalid params: unknown or stale cursor", null),
        else => return writeError(output, id, -32602, "Invalid params: cursor must be a string", null),
    };
    const folder = service.folder orelse return writeError(output, id, -32603, "Internal error", null);
    const files = try (service_module.ScopedService{ .service = service }).listFiles(allocator, serverScope(session), null, null);
    var readable = std.ArrayList(Readable).empty;
    if (try folder.sourceSection()) |section| {
        for (files) |file| {
            if (!std.mem.eql(u8, file.status, "indexed")) continue;
            const record = try scope.recordPath(allocator, file.root_id, file.path);
            const entry = section.find(record) orelse continue;
            try readable.append(allocator, .{ .root_id = file.root_id, .path = file.path, .size = entry.text_length });
        }
    }
    const start = @min(offset, readable.items.len);
    const end = @min(start + resource_page_size, readable.items.len);
    var json = std.json.Stringify{ .writer = output };
    try responseStart(&json, id);
    try json.objectField("result");
    try json.beginObject();
    try json.objectField("resources");
    try json.beginArray();
    for (readable.items[start..end]) |file| {
        try json.beginObject();
        try json.objectField("uri");
        try json.write(try uriOf(allocator, file.root_id, file.path));
        try json.objectField("name");
        try json.write(file.path);
        try json.objectField("title");
        try json.write(try std.fmt.allocPrint(allocator, "{s}/{s}", .{ file.root_id, file.path }));
        try json.objectField("mimeType");
        try json.write(mimeTypeOf(file.path));
        try json.objectField("size");
        try json.write(file.size);
        try json.endObject();
    }
    try json.endArray();
    if (end < readable.items.len) {
        try json.objectField("nextCursor");
        try json.write(try std.fmt.allocPrint(allocator, "{d}:{d}", .{ generation, end }));
    }
    try json.endObject();
    try json.endObject();
}

const Readable = struct { root_id: []const u8, path: []const u8, size: usize };

fn parseCursor(text: []const u8, generation: u64) ?usize {
    const colon = std.mem.indexOfScalar(u8, text, ':') orelse return null;
    const cursor_generation = std.fmt.parseInt(u64, text[0..colon], 10) catch return null;
    if (cursor_generation != generation) return null;
    return std.fmt.parseInt(usize, text[colon + 1 ..], 10) catch null;
}

fn listTemplates(params: std.json.ObjectMap, id: ?std.json.Value, output: *std.Io.Writer) !void {
    if (params.get("cursor")) |cursor| if (cursor != .null)
        return writeError(output, id, -32602, "Invalid params: unknown cursor", null);
    var json = std.json.Stringify{ .writer = output };
    try responseStart(&json, id);
    try json.objectField("result");
    try json.beginObject();
    try json.objectField("resourceTemplates");
    try json.beginArray();
    try json.write(.{
        .uriTemplate = uri_template,
        .name = "indexed-file",
        .title = "An indexed file",
        .description = "The retained bytes of one indexed file, whole: at most 400 lines and 256 KiB (read_span's limits); longer files are read with read_span. root_id and path are percent-encoded; path keeps its slashes.",
    });
    try json.endArray();
    try json.endObject();
    try json.endObject();
}

/// `resources/read`: the whole file through `read_span`'s limits (one span
/// from line 1 to the last line, no context): a file over 400 lines or
/// 256 KiB is `-32005` naming the limits; a hidden, unknown or not retained
/// file is `-32002` "Resource not found" alike.
fn readResource(session: Session, service: service_module.Service, params: std.json.ObjectMap, id: ?std.json.Value, allocator: std.mem.Allocator, output: *std.Io.Writer) !void {
    const uri_value = params.get("uri") orelse return writeError(output, id, -32602, "Invalid params: uri is required", null);
    if (uri_value != .string) return writeError(output, id, -32602, "Invalid params: uri must be a string", null);
    const uri = uri_value.string;
    const parsed = (try parseUri(allocator, uri)) orelse
        return writeError(output, id, -32602, "Invalid params: expected search://{root_id}/{path}", null);
    const scoped = service_module.ScopedService{ .service = service };
    const span = try scoped.readSpan(allocator, serverScope(session), parsed.root_id, parsed.path, 1, std.math.maxInt(u32), 0);
    const text: []const u8 = switch (span) {
        .ok => |found| found.text,
        .failed => |failure| switch (failure.code) {
            .not_found => return writeError(output, id, resource_not_found, "Resource not found", uri),
            .capacity => return writeError(output, id, rpc.errorCodeOf(.capacity), failure.message, uri),
            // Line 1 of a visible file is past its end only when it is empty.
            .invalid_argument => "",
        },
    };
    var json = std.json.Stringify{ .writer = output };
    try responseStart(&json, id);
    try json.objectField("result");
    try json.beginObject();
    try json.objectField("contents");
    try json.beginArray();
    try json.write(.{ .uri = uri, .mimeType = mimeTypeOf(parsed.path), .text = text });
    try json.endArray();
    try json.endObject();
    try json.endObject();
}

const ParsedUri = struct { root_id: []const u8, path: []const u8 };

/// `search://{root_id}/{path}`, both percent-decoded; null when malformed.
pub fn parseUri(allocator: std.mem.Allocator, uri: []const u8) !?ParsedUri {
    if (!std.mem.startsWith(u8, uri, uri_scheme)) return null;
    const rest = uri[uri_scheme.len..];
    const slash = std.mem.indexOfScalar(u8, rest, '/') orelse return null;
    const root_id = (try percentDecode(allocator, rest[0..slash])) orelse return null;
    const path = (try percentDecode(allocator, rest[slash + 1 ..])) orelse return null;
    if (root_id.len == 0 or path.len == 0 or std.mem.indexOfScalar(u8, root_id, '/') != null) return null;
    return .{ .root_id = root_id, .path = path };
}

fn percentDecode(allocator: std.mem.Allocator, text: []const u8) !?[]const u8 {
    if (std.mem.indexOfScalar(u8, text, '%') == null) return text;
    var out = try std.ArrayList(u8).initCapacity(allocator, text.len);
    var i: usize = 0;
    while (i < text.len) : (i += 1) {
        if (text[i] != '%') {
            try out.append(allocator, text[i]);
            continue;
        }
        if (i + 2 >= text.len) return null;
        const byte = std.fmt.parseInt(u8, text[i + 1 .. i + 3], 16) catch return null;
        try out.append(allocator, byte);
        i += 2;
    }
    return out.items;
}

/// The URI of a file: every byte outside RFC 3986's unreserved set is
/// percent-encoded, except the path's slashes.
pub fn uriOf(allocator: std.mem.Allocator, root_id: []const u8, path: []const u8) ![]const u8 {
    var out = std.ArrayList(u8).empty;
    try out.appendSlice(allocator, uri_scheme);
    try percentEncode(allocator, &out, root_id, false);
    try out.append(allocator, '/');
    try percentEncode(allocator, &out, path, true);
    return out.items;
}

fn percentEncode(allocator: std.mem.Allocator, out: *std.ArrayList(u8), text: []const u8, keep_slash: bool) !void {
    for (text) |byte| {
        const plain = std.ascii.isAlphanumeric(byte) or byte == '-' or byte == '.' or byte == '_' or byte == '~' or (keep_slash and byte == '/');
        if (plain) {
            try out.append(allocator, byte);
        } else {
            const hex = "0123456789ABCDEF";
            try out.appendSlice(allocator, &.{ '%', hex[byte >> 4], hex[byte & 0x0F] });
        }
    }
}

fn mimeTypeOf(path: []const u8) []const u8 {
    if (std.ascii.endsWithIgnoreCase(path, ".md") or std.ascii.endsWithIgnoreCase(path, ".markdown")) return "text/markdown";
    return "text/plain";
}

// --------------------------------------------------------------- writing ---

fn validId(value: std.json.Value) bool {
    return switch (value) {
        .integer, .string => true,
        else => false,
    };
}

fn responseStart(json: *std.json.Stringify, id: ?std.json.Value) !void {
    try json.beginObject();
    try json.objectField("jsonrpc");
    try json.write("2.0");
    try json.objectField("id");
    if (id) |value| try json.write(value) else try json.write(null);
}

fn writeRaw(json: *std.json.Stringify, text: []const u8) !void {
    try json.beginWriteRaw();
    try json.writer.writeAll(text);
    json.endWriteRaw();
}

fn writeResultRaw(output: *std.Io.Writer, id: ?std.json.Value, result: []const u8) !void {
    var json = std.json.Stringify{ .writer = output };
    try responseStart(&json, id);
    try json.objectField("result");
    try writeRaw(&json, result);
    try json.endObject();
}

/// A JSON-RPC error; `uri` adds `data: {uri}` (resources).
fn writeError(output: *std.Io.Writer, id: ?std.json.Value, code: i32, message: []const u8, uri: ?[]const u8) !void {
    var json = std.json.Stringify{ .writer = output };
    try responseStart(&json, id);
    try json.objectField("error");
    if (uri) |text| {
        try json.write(.{ .code = code, .message = message, .data = .{ .uri = text } });
    } else {
        try json.write(.{ .code = code, .message = message });
    }
    try json.endObject();
}

// ----------------------------------------------------------------- stdio ---

const Context = struct {
    service: service_module.Service,
    workspaces: ops.Workspaces,
};

fn splitList(allocator: std.mem.Allocator, text: []const u8) ![]const []const u8 {
    var items = std.ArrayList([]const u8).empty;
    var parts = std.mem.splitScalar(u8, text, ',');
    while (parts.next()) |part| try items.append(allocator, part);
    return items.items;
}

/// The options `searchd mcp` was started with.
pub fn optionsOf(allocator: std.mem.Allocator, io: std.Io, args: cli.McpArgs) !Options {
    var options = Options{
        .baseline = args.baseline,
        .allow_write = args.allow_write,
        .allow_file_reads = args.allow_file_reads,
        .dir_path = args.path,
        .io = io,
        .write_allocator = std.heap.page_allocator,
    };
    if (args.roots) |text| options.caller.roots = try splitList(allocator, text);
    if (args.labels) |text| options.caller.labels = try splitList(allocator, text);
    return options;
}

/// `searchd mcp`: serve one client on stdin/stdout until stdin closes.
/// Returns the process exit status (1 when the index cannot be opened).
pub fn run(io: std.Io, gpa: std.mem.Allocator, args: cli.McpArgs) !u8 {
    var options_arena = std.heap.ArenaAllocator.init(gpa);
    defer options_arena.deinit();
    var session = Session{ .options = try optionsOf(options_arena.allocator(), io, args) };

    // S4-T6: the served generation owns its arena (`rpc.Generation`), which
    // the lazy loads allocate through; a reload closes the old one.
    // S6-T31: `rpc.Current` also finds out, before each line, whether
    // another process published.
    var current = rpc.Current.open(std.heap.page_allocator, io, args.path) catch |err| {
        var buffer: [512]u8 = undefined;
        var stderr = std.Io.File.stderr().writerStreaming(io, &buffer);
        // S6-T25 (S1): a file-system error is told as every command tells
        // one (the path and its cause); any other error as before.
        if (!try cli.writePathFailure(&stderr.interface, io, .{ .err = err, .step = .open_index, .path = args.path }))
            try stderr.interface.print("searchd: cannot open the index at {s}: {s}\n", .{ args.path, @errorName(err) });
        try stderr.flush();
        return 1;
    };
    defer current.close();

    const line_buffer = try gpa.alloc(u8, max_line_bytes);
    defer gpa.free(line_buffer);
    var stdin_reader = std.Io.File.stdin().readerStreaming(io, line_buffer);
    const reader = &stdin_reader.interface;
    const output_buffer = try gpa.alloc(u8, 64 * 1024);
    defer gpa.free(output_buffer);
    var stdout_writer = std.Io.File.stdout().writerStreaming(io, output_buffer);
    const output = &stdout_writer.interface;

    while (true) {
        const line = reader.takeDelimiter('\n') catch |err| switch (err) {
            error.StreamTooLong => {
                _ = reader.discardDelimiterInclusive('\n') catch {};
                var message_buffer: [512]u8 = undefined;
                try writeError(output, null, -32700, rpc.lineTooLongMessage(&message_buffer, max_line_bytes), null);
                try output.writeByte('\n');
                try output.flush();
                continue;
            },
            else => return err,
        } orelse break;
        if (std.mem.trim(u8, line, " \t\r").len == 0) continue;
        // S6-T33: a long line is a write: its parse tree goes back to the
        // system too; and the request's arena is freed before the reload.
        const backing = if (line.len >= rpc.large_request_bytes) (session.options.write_allocator orelse gpa) else gpa;
        var request_arena = std.heap.ArenaAllocator.init(backing);
        const wrote = answerLine(&current, &session, line, request_arena.allocator(), output) catch |err| {
            request_arena.deinit();
            return err;
        };
        request_arena.deinit();
        if (session.reopen) try current.reload();
        if (wrote) {
            try output.writeByte('\n');
            try output.flush();
        }
    }
    return 0;
}

/// S6-T31: one stdin line, the loop's whole body (and the tests'): find out
/// whether another process published or removed the index and, if so, open
/// the published generation (or, with none, answer `index not available`)
/// before answering; handle the line from that one generation; after the
/// server's own `apply_changes` reopen (the old generation stays served until
/// the new one is open). Returns whether a response was written.
pub fn serveLine(
    current: *rpc.Current,
    session: *Session,
    line: []const u8,
    allocator: std.mem.Allocator,
    output: *std.Io.Writer,
) !bool {
    const wrote = try answerLine(current, session, line, allocator, output);
    if (session.reopen) try current.reload();
    return wrote;
}

/// `serveLine` without the reload: `run` frees the request's arena first
/// (S6-T33), then reloads when `session.reopen` is set.
fn answerLine(
    current: *rpc.Current,
    session: *Session,
    line: []const u8,
    allocator: std.mem.Allocator,
    output: *std.Io.Writer,
) !bool {
    session.unavailable = current.refresh();
    session.reopen = false;
    const wrote = if (current.generation) |generation|
        try handleLine(session, generation.service, generation.workspaces, line, allocator, output)
    else
        try handleLine(session, null, null, line, allocator, output);
    return wrote;
}

// ----------------------------------------------------------------- tests ---

const apply = @import("core").api.apply;
const snapshot_open = @import("core").api.snapshot_open;

const TestServer = struct {
    arena_state: std.heap.ArenaAllocator,
    tmp: std.testing.TmpDir,
    context: Context = undefined,

    fn init() !*TestServer {
        const self = try std.testing.allocator.create(TestServer);
        self.* = .{ .arena_state = std.heap.ArenaAllocator.init(std.testing.allocator), .tmp = std.testing.tmpDir(.{ .iterate = true }) };
        const a = self.arena_state.allocator();
        const io = std.testing.io;
        // "# Week 7\n\n## Dates\nBand concert: count me in.\n", "# Plan\n\ntide secret\n", ""
        const request =
            \\{"roots":[{"root_id":"school","kind":"host"},{"root_id":"vault","kind":"host","required_labels":["adults"]}],
            \\"changes":[{"op":"add","root_id":"school","path":"week 7.md","content_base64":"IyBXZWVrIDcKCiMjIERhdGVzCkJhbmQgY29uY2VydDogY291bnQgbWUgaW4uCg=="},
            \\{"op":"add","root_id":"school","path":"empty.txt","content_base64":""},
            \\{"op":"pending","root_id":"school","path":"later.md","size":7},
            \\{"op":"add","root_id":"vault","path":"plan.md","content_base64":"IyBQbGFuCgp0aWRlIHNlY3JldAo="}]}
        ;
        switch (try apply.applyChanges(a, io, self.tmp.dir, request, .{})) {
            .ok => {},
            .failed => |failure| {
                std.debug.print("{s}\n", .{failure.message});
                return error.TestUnexpectedResult;
            },
        }
        const opened = try snapshot_open.openScoped(a, io, self.tmp.dir);
        const service = service_module.Service{ .engine = opened.engine, .folder = opened.folder };
        const count = service.engine.documents.len;
        self.context = .{ .service = service, .workspaces = .{
            .query_vector = &.{},
            .results = try a.alloc(hybrid.Result, count),
            .evidence = try a.alloc(engine_module.Evidence, count),
            .sources = try a.alloc(service_module.Source, count),
        } };
        return self;
    }

    fn deinit(self: *TestServer) void {
        self.tmp.cleanup();
        self.arena_state.deinit();
        std.testing.allocator.destroy(self);
    }

    /// The response line, or null when none was written.
    fn send(self: *TestServer, session: *Session, line: []const u8) !?[]const u8 {
        const a = self.arena_state.allocator();
        var out: std.Io.Writer.Allocating = .init(a);
        if (!try handleLine(session, self.context.service, self.context.workspaces, line, a, &out.writer)) return null;
        const text = out.written();
        try std.testing.expect(std.mem.indexOfScalar(u8, text, '\n') == null);
        return text;
    }

    fn ready(self: *TestServer, options: Options) !Session {
        var session = Session{ .options = options };
        _ = (try self.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":0,\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"" ++ protocol_version ++ "\",\"capabilities\":{},\"clientInfo\":{\"name\":\"t\",\"version\":\"1\"}}}")).?;
        try std.testing.expect((try self.send(&session, "{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}")) == null);
        return session;
    }
};

fn contains(haystack: []const u8, needle: []const u8) !void {
    if (std.mem.indexOf(u8, haystack, needle) == null) {
        std.debug.print("missing {s}\nin {s}\n", .{ needle, haystack });
        return error.TestUnexpectedResult;
    }
}

test "S3-T6: the handshake, ping, the pinned revision and the lifecycle errors" {
    const server = try TestServer.init();
    defer server.deinit();
    var session = Session{ .options = .{} };
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}")).?, "send initialize first");
    try std.testing.expectEqualStrings("{\"jsonrpc\":\"2.0\",\"id\":\"p\",\"result\":{}}", (try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":\"p\",\"method\":\"ping\"}")).?);
    const answer = (try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"1999-01-01\",\"capabilities\":{}}}")).?;
    try std.testing.expect(std.mem.startsWith(u8, answer, "{\"jsonrpc\":\"2.0\",\"id\":2,\"result\":{\"protocolVersion\":\"2025-11-25\",\"capabilities\":{\"tools\":{\"listChanged\":false},\"resources\":{\"subscribe\":false,\"listChanged\":false}},\"serverInfo\":{\"name\":\"search-simpli\""));
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"2025-11-25\"}}")).?, "already answered");
    try std.testing.expect((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"method\":\"notifications/cancelled\",\"params\":{\"requestId\":2}}")) == null);
    try std.testing.expect((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":9,\"result\":{}}")) == null);
    try std.testing.expectEqualStrings("{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32700,\"message\":\"Parse error\"}}", (try server.send(&session, "{\"jsonrpc\":")).?);
    try contains((try server.send(&session, "[{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"ping\"}]")).?, "-32600");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":null,\"method\":\"ping\"}")).?, "-32600");
    try contains((try server.send(&session, "{\"jsonrpc\":\"1.0\",\"id\":4,\"method\":\"ping\"}")).?, "\"id\":4,\"error\":{\"code\":-32600");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"prompts/list\"}")).?, "\"id\":5,\"error\":{\"code\":-32601,\"message\":\"Method not found\"}");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"tools/list\",\"params\":[]}")).?, "-32602");
}

test "S3-T6: tools/list per mode carries the S3-T5 schemas" {
    const server = try TestServer.init();
    defer server.deinit();
    const a = server.arena_state.allocator();
    const Case = struct { options: Options, count: usize };
    for ([_]Case{ .{ .options = .{ .baseline = true }, .count = 4 }, .{ .options = .{}, .count = 11 }, .{ .options = .{ .allow_write = true }, .count = 12 } }) |case| {
        var session = try server.ready(case.options);
        const text = (try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}")).?;
        const parsed = try std.json.parseFromSliceLeaky(std.json.Value, a, text, .{});
        const listed = parsed.object.get("result").?.object.get("tools").?.array.items;
        try std.testing.expectEqual(case.count, listed.len);
        for (listed) |item| {
            const entry = toolNamed(item.object.get("name").?.string).?;
            const schema = try std.json.Stringify.valueAlloc(a, item.object.get("inputSchema").?, .{});
            try std.testing.expectEqualStrings(entry.input_schema, schema);
        }
    }
    var session = try server.ready(.{});
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/list\",\"params\":{\"cursor\":\"x\"}}")).?, "unknown cursor");
}

test "S3-T6: tools/call answers the canonical JSON of ops and refuses forged scope" {
    const server = try TestServer.init();
    defer server.deinit();
    const a = server.arena_state.allocator();
    var session = try server.ready(.{});
    const text = (try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"find\",\"arguments\":{\"query\":\"count me in\",\"mode\":\"phrase\"}}}")).?;
    const direct = (try ops.find(a, server.context.service, (try ops.parseObject(a, "{\"query\":\"count me in\",\"mode\":\"phrase\"}")).ok, .{})).ok;
    const parsed = try std.json.parseFromSliceLeaky(std.json.Value, a, text, .{});
    const result = parsed.object.get("result").?.object;
    try std.testing.expectEqualStrings(direct, result.get("content").?.array.items[0].object.get("text").?.string);
    try std.testing.expectEqualStrings(direct, try std.json.Stringify.valueAlloc(a, result.get("structuredContent").?, .{}));
    try std.testing.expect(!result.get("isError").?.bool);
    try contains(direct, "\"root_id\":\"school\",\"path\":\"week 7.md\"");
    // search_knowledge carries the S3-T6 fields.
    const knowledge = (try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/call\",\"params\":{\"name\":\"search_knowledge\",\"arguments\":{\"query\":\"concert\",\"retrieval_mode\":\"lexical\"}}}")).?;
    try contains(knowledge, "\\\"root_id\\\":\\\"school\\\",\\\"section_path\\\":[\\\"Week 7\\\",\\\"Dates\\\"]");
    try contains(knowledge, "\\\"truncated\\\":false,\\\"pending_files\\\":1");
    // Forged principal and vector, unknown tools, a write without the flag.
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"tools/call\",\"params\":{\"name\":\"find\",\"arguments\":{\"query\":\"tide\",\"principal_labels\":[\"adults\"]}}}")).?, "\"isError\":true");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"tools/call\",\"params\":{\"name\":\"search_knowledge\",\"arguments\":{\"query\":\"tide\",\"query_vector\":[1]}}}")).?, "query_vector is not accepted");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"tools/call\",\"params\":{\"name\":\"apply_changes\",\"arguments\":{\"changes\":[]}}}")).?, "{\"code\":-32602,\"message\":\"Unknown tool: apply_changes\"}");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"tools/call\",\"params\":{\"name\":\"read_file\"}}")).?, "Unknown tool: read_file");
    // A core refusal is the RPC error object inside an isError result.
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"tools/call\",\"params\":{\"name\":\"outline\",\"arguments\":{\"root_id\":\"vault\",\"path\":\"plan.md\"}}}")).?, "\"text\":\"{\\\"code\\\":-32004,\\\"message\\\":\\\"not indexed or not retained: vault/plan.md\\\"}\"}],\"isError\":true}");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":8,\"method\":\"tools/call\",\"params\":{\"name\":\"find\",\"arguments\":{\"query\":\"tide\",\"bogus\":1}}}")).?, "Invalid params: unknown field");
    // The command line's labels open the vault; a baseline server has no find.
    var labelled = try server.ready(.{ .caller = .{ .labels = &.{"adults"} } });
    try contains((try server.send(&labelled, "{\"jsonrpc\":\"2.0\",\"id\":9,\"method\":\"tools/call\",\"params\":{\"name\":\"find\",\"arguments\":{\"query\":\"tide\"}}}")).?, "vault");
    var baseline = try server.ready(.{ .baseline = true });
    try contains((try server.send(&baseline, "{\"jsonrpc\":\"2.0\",\"id\":10,\"method\":\"tools/call\",\"params\":{\"name\":\"find\",\"arguments\":{\"query\":\"tide\"}}}")).?, "Unknown tool: find");
    // S6-T24: scan is a read tool: the same JSON as ops.scan, read-only hints, absent from the baseline.
    const scanned = (try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":12,\"method\":\"tools/call\",\"params\":{\"name\":\"scan\",\"arguments\":{\"pattern\":\"tide\"}}}")).?;
    const scan_direct = (try ops.scan(a, server.context.service, (try ops.parseObject(a, "{\"pattern\":\"tide\"}")).ok, .{})).ok;
    const scan_result = (try std.json.parseFromSliceLeaky(std.json.Value, a, scanned, .{})).object.get("result").?.object;
    try std.testing.expectEqualStrings(scan_direct, scan_result.get("content").?.array.items[0].object.get("text").?.string);
    try contains(scan_direct, "\"source\":\"index\"");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":13,\"method\":\"tools/call\",\"params\":{\"name\":\"scan\",\"arguments\":{\"pattern\":\"a(\",\"mode\":\"regex\"}}}")).?, "Invalid params: pattern not supported at byte 1: a group is not closed");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":14,\"method\":\"tools/list\"}")).?, "\"name\":\"scan\"");
    try contains((try server.send(&baseline, "{\"jsonrpc\":\"2.0\",\"id\":15,\"method\":\"tools/call\",\"params\":{\"name\":\"scan\",\"arguments\":{\"pattern\":\"tide\"}}}")).?, "Unknown tool: scan");
    try contains((try server.send(&baseline, "{\"jsonrpc\":\"2.0\",\"id\":11,\"method\":\"resources/list\"}")).?, "-32601");
}

test "S3-T6: resources list, read and refuse through read_span's limits" {
    const server = try TestServer.init();
    defer server.deinit();
    var session = try server.ready(.{});
    const listed = (try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"resources/list\"}")).?;
    try std.testing.expectEqualStrings("{\"jsonrpc\":\"2.0\",\"id\":1,\"result\":{\"resources\":[" ++
        "{\"uri\":\"search://school/empty.txt\",\"name\":\"empty.txt\",\"title\":\"school/empty.txt\",\"mimeType\":\"text/plain\",\"size\":0}," ++
        "{\"uri\":\"search://school/week%207.md\",\"name\":\"week 7.md\",\"title\":\"school/week 7.md\",\"mimeType\":\"text/markdown\",\"size\":46}]}}", listed);
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"resources/read\",\"params\":{\"uri\":\"search://school/week%207.md\"}}")).?, "\"text\":\"# Week 7\\n\\n## Dates\\nBand concert: count me in.\\n\"");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"resources/read\",\"params\":{\"uri\":\"search://school/empty.txt\"}}")).?, "\"text\":\"\"");
    const hidden = (try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"resources/read\",\"params\":{\"uri\":\"search://vault/plan.md\"}}")).?;
    const absent = (try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"resources/read\",\"params\":{\"uri\":\"search://vault/nope.md\"}}")).?;
    try contains(hidden, "{\"code\":-32002,\"message\":\"Resource not found\"");
    try std.testing.expectEqualStrings(hidden[0..std.mem.indexOf(u8, hidden, "\"data\"").?], absent[0..std.mem.indexOf(u8, absent, "\"data\"").?]);
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"resources/read\",\"params\":{\"uri\":\"file:///etc/hosts\"}}")).?, "-32602");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"resources/read\",\"params\":{\"uri\":\"search://school/week%2\"}}")).?, "-32602");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":7,\"method\":\"resources/templates/list\"}")).?, "\"uriTemplate\":\"search://{root_id}/{path}\"");
    try contains((try server.send(&session, "{\"jsonrpc\":\"2.0\",\"id\":8,\"method\":\"resources/list\",\"params\":{\"cursor\":\"9:0\"}}")).?, "stale cursor");
    // The command line's scope: only the vault, with its label.
    var labelled = try server.ready(.{ .caller = .{ .labels = &.{"adults"}, .roots = &.{"vault"} } });
    const vault = (try server.send(&labelled, "{\"jsonrpc\":\"2.0\",\"id\":9,\"method\":\"resources/list\"}")).?;
    try contains(vault, "\"uri\":\"search://vault/plan.md\"");
    try std.testing.expect(std.mem.indexOf(u8, vault, "school") == null);
    try contains((try server.send(&labelled, "{\"jsonrpc\":\"2.0\",\"id\":10,\"method\":\"resources/read\",\"params\":{\"uri\":\"search://vault/plan.md\"}}")).?, "tide secret");
}

test "S3-T6: URIs round-trip through percent-encoding" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const uri = try uriOf(a, "home", "trips/தமிழ் notes#1.md");
    try std.testing.expect(std.mem.indexOfAny(u8, uri[uri_scheme.len..], " #") == null);
    const back = (try parseUri(a, uri)).?;
    try std.testing.expectEqualStrings("home", back.root_id);
    try std.testing.expectEqualStrings("trips/தமிழ் notes#1.md", back.path);
    try std.testing.expect((try parseUri(a, "search://home")) == null);
    try std.testing.expect((try parseUri(a, "search:///x.md")) == null);
    try std.testing.expect((try parseUri(a, "search://home/%zz")) == null);
    try std.testing.expect((try parseUri(a, "search://home/a%2")) == null);
}

// ---------------------------------------------------- S6-T31 tests ---
//
// `searchd mcp` answers from the generation another process published
// (`docs/tasks/S6-T31.md` ruling 5); `serveLine` is the loop's own body.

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
// week.md holds "# Week\n\nheron ledger: the tide table.\n".
const s6_t31_text = "ledger: the tide";
const s6_t31_name = "week.md";

const S6T31Mcp = struct {
    tmp: std.testing.TmpDir,
    arena_state: std.heap.ArenaAllocator,
    path: []const u8,
    current: rpc.Current,
    session: Session,
    next_id: u32 = 1,

    fn init(self: *S6T31Mcp) !void {
        self.arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
        self.tmp = std.testing.tmpDir(.{ .iterate = true });
        const a = self.arena_state.allocator();
        _ = (try apply.applyChanges(a, std.testing.io, self.tmp.dir, s6_t31_first, .{})).ok;
        self.path = try std.fmt.allocPrint(a, ".zig-cache/tmp/{s}", .{self.tmp.sub_path});
        self.current = try rpc.Current.open(std.testing.allocator, std.testing.io, self.path);
        self.session = Session{ .options = .{} };
        _ = try self.step("{\"jsonrpc\":\"2.0\",\"id\":0,\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"" ++ protocol_version ++ "\",\"capabilities\":{},\"clientInfo\":{\"name\":\"t\",\"version\":\"1\"}}}");
        _ = try self.step("{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}");
    }

    fn deinit(self: *S6T31Mcp) void {
        self.current.close();
        self.tmp.cleanup();
        self.arena_state.deinit();
    }

    /// `run`'s per-line body (`serveLine`).
    fn step(self: *S6T31Mcp, line: []const u8) ![]const u8 {
        const a = self.arena_state.allocator();
        var out: std.Io.Writer.Allocating = .init(a);
        const wrote = try serveLine(&self.current, &self.session, line, a, &out.writer);
        return if (wrote) out.written() else "";
    }

    fn call(self: *S6T31Mcp, name: []const u8, arguments: []const u8) ![]const u8 {
        self.next_id += 1;
        const line = try std.fmt.allocPrint(self.arena_state.allocator(), "{{\"jsonrpc\":\"2.0\",\"id\":{d},\"method\":\"tools/call\",\"params\":{{\"name\":\"{s}\",\"arguments\":{s}}}}}", .{ self.next_id, name, arguments });
        return self.step(line);
    }

    fn method(self: *S6T31Mcp, name: []const u8, params: []const u8) ![]const u8 {
        self.next_id += 1;
        const line = try std.fmt.allocPrint(self.arena_state.allocator(), "{{\"jsonrpc\":\"2.0\",\"id\":{d},\"method\":\"{s}\",\"params\":{s}}}", .{ self.next_id, name, params });
        return self.step(line);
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

    const read_week = "{\"root_id\":\"school\",\"path\":\"week.md\",\"start_line\":1,\"end_line\":5}";
    const week_resource = "{\"uri\":\"search://school/week.md\"}";

    /// Every read for the removed file, against generation `generation`.
    fn expectRemoved(self: *S6T31Mcp, generation: []const u8) !void {
        // Text and name are in none of these answers. (A refusal of `read_span`,
        // `profile` or `resources/read` names the path the caller asked for;
        // only the text is checked there.)
        note(try self.call("read_span", read_week), s6_t31_text);
        note(try self.method("resources/read", week_resource), s6_t31_text);
        note(try self.call("profile", "{\"root_id\":\"school\",\"path\":\"week.md\"}"), s6_t31_text);
        for ([_][]const u8{ "{\"query\":\"heron\"}", "{\"query\":\"heron ledger\",\"mode\":\"phrase\"}" }) |query| {
            const found = try self.call("find", query);
            note(found, s6_t31_text);
            note(found, s6_t31_name);
        }
        const scanned = try self.call("scan", "{\"pattern\":\"heron\"}");
        note(scanned, s6_t31_text);
        note(scanned, s6_t31_name);
        const knowledge = try self.call("search_knowledge", "{\"query\":\"heron ledger\",\"retrieval_mode\":\"lexical\"}");
        note(knowledge, s6_t31_text);
        note(knowledge, s6_t31_name);
        note(try self.call("list_files", "{}"), s6_t31_name);
        note(try self.method("resources/list", "{}"), s6_t31_name);
        const status = try self.call("index_status", "{}");
        const generation_ok = std.mem.indexOf(u8, status, generation) != null;
        if (!generation_ok) std.debug.print("the answer is not from generation {s}: {s}\n", .{ generation, status });
        if (violations != 0 or !generation_ok) return error.TestUnexpectedResult;
    }
};

test "S6-T31: mcp answers from generation N+1 after another process publishes it" {
    var server: S6T31Mcp = undefined;
    try server.init();
    defer server.deinit();
    const a = server.arena_state.allocator();
    try contains(try server.call("read_span", S6T31Mcp.read_week), s6_t31_text);
    try contains(try server.call("index_status", "{}"), "\"generation\":1,");
    // Another writer (not this server) publishes generation 2 without the file.
    _ = (try apply.applyChanges(a, std.testing.io, server.tmp.dir, s6_t31_remove_week, .{})).ok;
    try std.testing.expectEqual(@as(usize, 1), server.current.opens);
    try server.expectRemoved("\"generation\":2,");
    // One reopen for the generation the first request met, none for the rest.
    try std.testing.expectEqual(@as(usize, 2), server.current.opens);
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

test "S6-T56 FR-55: a running mcp server does not open the index again after an update that kept its generation, and does after one that published" {
    var server: S6T31Mcp = undefined;
    try server.init();
    defer server.deinit();
    server.session = Session{ .options = .{ .allow_write = true, .dir_path = server.path, .io = std.testing.io } };
    _ = try server.step("{\"jsonrpc\":\"2.0\",\"id\":0,\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"" ++ protocol_version ++ "\",\"capabilities\":{},\"clientInfo\":{\"name\":\"t\",\"version\":\"1\"}}}");
    _ = try server.step("{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}");
    const opens = server.current.opens;
    const before = try server.call("list_files", "{}");
    const folder_before = try keptListing(server.arena_state.allocator(), server.tmp.dir);
    const kept = try server.call("apply_changes", "{\"expect_generation\":1,\"changes\":[]}");
    try std.testing.expectEqualStrings(folder_before, try keptListing(server.arena_state.allocator(), server.tmp.dir));
    try contains(kept, "\\\"generation\\\":1,");
    try contains(kept, "\\\"published\\\":false");
    try std.testing.expectEqual(opens, server.current.opens);
    const after = try server.call("list_files", "{}");
    try std.testing.expectEqual(opens, server.current.opens);
    // The two answers differ only in the id of the request that asked.
    try std.testing.expectEqualStrings(before[std.mem.indexOf(u8, before, "\"result\"").?..], after[std.mem.indexOf(u8, after, "\"result\"").?..]);
    const published = try server.call("apply_changes", "{\"expect_generation\":1,\"changes\":[{\"op\":\"remove\",\"root_id\":\"school\",\"path\":\"week.md\"}]}");
    try contains(published, "\\\"generation\\\":2,");
    try S6T31Mcp.absent(published, "published");
    _ = try server.call("list_files", "{}");
    try std.testing.expectEqual(opens + 1, server.current.opens);
}

test "S6-T31: mcp refuses a resource list cursor of the earlier generation as stale" {
    var server: S6T31Mcp = undefined;
    try server.init();
    defer server.deinit();
    const a = server.arena_state.allocator();
    // The cursor is "generation:offset": one taken at generation 1, after a publish.
    try contains(try server.method("resources/list", "{\"cursor\":\"1:1\"}"), "\"resources\":[");
    _ = (try apply.applyChanges(a, std.testing.io, server.tmp.dir, s6_t31_remove_week, .{})).ok;
    try contains(try server.method("resources/list", "{\"cursor\":\"1:1\"}"), "stale cursor");
}

test "S6-T31: mcp after two publishes in a row with no request between" {
    var server: S6T31Mcp = undefined;
    try server.init();
    defer server.deinit();
    const a = server.arena_state.allocator();
    _ = (try apply.applyChanges(a, std.testing.io, server.tmp.dir, s6_t31_remove_week, .{})).ok;
    _ = (try apply.applyChanges(a, std.testing.io, server.tmp.dir, s6_t31_add_fourth, .{})).ok;
    try server.expectRemoved("\"generation\":3,");
    // Two publishes with no request between: one reopen, not two.
    try std.testing.expectEqual(@as(usize, 2), server.current.opens);
    try contains(try server.call("list_files", "{}"), "fourth.md");
}

test "S6-T31: mcp with MANIFEST removed, the folder removed, then the index published again" {
    var server: S6T31Mcp = undefined;
    try server.init();
    defer server.deinit();
    const a = server.arena_state.allocator();
    const io = std.testing.io;
    try contains(try server.call("read_span", S6T31Mcp.read_week), s6_t31_text);
    // MANIFEST gone: -32005 "index not available: ...", no old text, the
    // generation closed (nothing is held), and what needs none still answers.
    try server.tmp.dir.deleteFile(io, "MANIFEST");
    for ([_][]const u8{ "read_span", "find", "list_files", "index_status", "folder_profile" }) |tool_name| {
        const arguments = if (std.mem.eql(u8, tool_name, "read_span")) S6T31Mcp.read_week else if (std.mem.eql(u8, tool_name, "find")) "{\"query\":\"heron\"}" else "{}";
        const answer = try server.call(tool_name, arguments);
        try S6T31Mcp.absent(answer, s6_t31_text);
        try S6T31Mcp.absent(answer, s6_t31_name);
        try contains(answer, "\"isError\":true");
        try contains(answer, "-32005");
        try contains(answer, "index not available: no MANIFEST in the index folder; publish the index, then ask again");
    }
    try std.testing.expect(server.current.generation == null);
    const resource = try server.method("resources/read", S6T31Mcp.week_resource);
    try S6T31Mcp.absent(resource, s6_t31_text);
    try contains(resource, "\"error\":{\"code\":-32005,\"message\":\"index not available: no MANIFEST");
    try contains(try server.method("resources/list", "{}"), "\"error\":{\"code\":-32005");
    // What needs no generation still answers.
    try contains(try server.method("tools/list", "{}"), "\"name\":\"find\"");
    try std.testing.expectEqualStrings("{\"jsonrpc\":\"2.0\",\"id\":\"p\",\"result\":{}}", try server.step("{\"jsonrpc\":\"2.0\",\"id\":\"p\",\"method\":\"ping\"}"));
    // The whole folder gone: the same.
    try server.tmp.parent_dir.deleteTree(io, &server.tmp.sub_path);
    const gone = try server.call("read_span", S6T31Mcp.read_week);
    try S6T31Mcp.absent(gone, s6_t31_text);
    try contains(gone, "index not available: no MANIFEST in the index folder");
    // A MANIFEST that cannot be opened is told with the error's name.
    try server.tmp.parent_dir.createDir(io, &server.tmp.sub_path, .default_dir);
    var again = try server.tmp.parent_dir.openDir(io, &server.tmp.sub_path, .{ .iterate = true });
    defer again.close(io);
    try again.writeFile(io, .{ .sub_path = "MANIFEST", .data = "not a manifest" });
    const damaged = try server.call("read_span", S6T31Mcp.read_week);
    try contains(damaged, "index not available: the index could not be opened (");
    try S6T31Mcp.absent(damaged, s6_t31_text);
    try again.deleteFile(io, "MANIFEST");
    // Published again at the same path: answers come back.
    _ = (try apply.applyChanges(a, io, again, s6_t31_first, .{})).ok;
    const back = try server.call("read_span", S6T31Mcp.read_week);
    try contains(back, s6_t31_text);
    try S6T31Mcp.absent(back, "\"isError\":true");
}

test "S6-T31: mcp does not reopen for 1,000 requests with no publish" {
    // The check is a stat; exactly one open, the start-up's.
    var server: S6T31Mcp = undefined;
    try server.init();
    defer server.deinit();
    var request: usize = 0;
    while (request < 1000) : (request += 1) _ = try server.call("index_status", "{}");
    try std.testing.expectEqual(@as(usize, 1), server.current.opens);
}

test "S6-T31: mcp with the index gone still answers initialize, ping and tools/list, and refuses a tool call" {
    var server: S6T31Mcp = undefined;
    try server.init();
    defer server.deinit();
    const a = server.arena_state.allocator();
    try server.tmp.dir.deleteFile(std.testing.io, "MANIFEST");
    // A client that connects now: a fresh session over the same server state.
    var session = Session{ .options = .{} };
    const Line = struct {
        fn send(current: *rpc.Current, s: *Session, allocator: std.mem.Allocator, line: []const u8) ![]const u8 {
            var out: std.Io.Writer.Allocating = .init(allocator);
            const wrote = try serveLine(current, s, line, allocator, &out.writer);
            return if (wrote) out.written() else "";
        }
    };
    const initialized = try Line.send(&server.current, &session, a, "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"" ++ protocol_version ++ "\",\"capabilities\":{},\"clientInfo\":{\"name\":\"t\",\"version\":\"1\"}}}");
    try contains(initialized, "\"result\":{\"protocolVersion\":\"" ++ protocol_version ++ "\"");
    try S6T31Mcp.absent(initialized, "\"error\"");
    try std.testing.expectEqualStrings("", try Line.send(&server.current, &session, a, "{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}"));
    try std.testing.expectEqualStrings("{\"jsonrpc\":\"2.0\",\"id\":2,\"result\":{}}", try Line.send(&server.current, &session, a, "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"ping\"}"));
    const listed = try Line.send(&server.current, &session, a, "{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"tools/list\"}");
    try contains(listed, "\"name\":\"find\"");
    try S6T31Mcp.absent(listed, "\"error\"");
    const refused = try Line.send(&server.current, &session, a, "{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"tools/call\",\"params\":{\"name\":\"find\",\"arguments\":{\"query\":\"tide\"}}}");
    try contains(refused, "\"isError\":true");
    try contains(refused, "-32005");
    try contains(refused, "index not available: no MANIFEST in the index folder");
    try std.testing.expect(server.current.generation == null);
}
