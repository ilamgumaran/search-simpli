//! `searchd index|query|evidence` (S1-T1 acceptance criterion 3): native,
//! Python-free folder indexing and querying on top of `indexer.zig`,
//! `chunker.zig`, and the existing segment/manifest/engine machinery.
//!
//! Query-time analyzer awareness: a plain `Engine.query` call always
//! tokenizes the query text with the ASCII `analysis.zig` scanner, which is
//! correct for an `analyzer-v1` (or legacy `ascii-alnum-v1`) index but wrong
//! for an `analyzer-v2` (Unicode) index -- an ASCII scanner cannot see
//! Tamil, or accented Latin, in the query text at all. `Engine.queryTokenized`
//! (in `engine.zig`) checks `analyzer_id` and dispatches to
//! `analyzer_v2.tokenize` + `lexical_build.scoreQuery` for `analyzer-v2`
//! snapshots; `runQuery`/`runEvidence` below use it, and so does
//! `Service.searchKnowledge` (`service.zig`) -- which means `searchd serve`,
//! stdio and `--http` alike, is analyzer-aware too, not just this CLI path.
const apply_module = @import("core").api.apply;
const filename_field = @import("core").api.filename_field;
const filename_response = @import("operations").filename_response;
const std = @import("std");
const benchmark = @import("core").api.benchmark;
const chunker = @import("core").api.chunker;
const engine_module = @import("core").api.engine;
const hybrid = @import("core").api.hybrid;
const indexer = @import("core").api.indexer;
const snapshot_open = @import("core").api.snapshot_open;
const find_module = @import("core").api.find;
const ops = @import("operations").ops;
const expansion = @import("core").api.query_expansion;
const query_report = @import("operations").report;
const service_module = @import("operations").service;
const source = @import("core").api.source;

pub const IndexOptions = struct {
    analyzer: indexer.AnalyzerId = .v2,
    max_chars: usize = chunker.default_max_chars,
    overlap_lines: usize = chunker.default_overlap_lines,
    /// `null` means "pick the next generation not already used in `--out`"
    /// (S1-T3 criterion 5: re-running `index` into an existing directory
    /// re-publishes instead of failing with `PathAlreadyExists`); since
    /// S6-T20 the core picks it under `WRITER.LOCK`, the lease it publishes
    /// under. An explicit value is used as-is if it is above the highest
    /// generation `--out` has any trace of, checked under the same lease
    /// (S6-T21, decision 0004); at or below it the core refuses it with
    /// `StaleGeneration` (on disk at most a new empty `WRITER.LOCK`). Above it, a name taken by
    /// something that is not a trace is refused with `PathAlreadyExists`.
    generation: ?u64 = null,
    /// S1-T3 criterion 1: `searchd index --update` runs incremental
    /// indexing (`indexer.indexFolderIncremental`) instead of a full
    /// rebuild -- content hashes, unchanged files skipped, deleted files
    /// tombstoned, same atomic publication path.
    update: bool = false,
    caps: indexer.Caps = .{},
};

/// S1-T8 criterion 3: the usage text. `--help`/`-h`/`help` print it on stdout
/// (exit 0); a bare `searchd` prints it on stderr (exit 2).
pub const usage_text =
        \\searchd — standalone Zig hybrid search engine and indexer
        \\
        \\Commands:
        \\  index <folder> --out <dir> [--analyzer v1|v2] [--max-chars N]
        \\                       [--overlap-lines N] [--generation N]
        \\                       [--update] [--max-file-bytes N]
        \\                       [--max-total-bytes N] [--keep-generations N]
        \\                       chunk and index UTF-8 text/markdown/source
        \\                       files under <folder> (Markdown with
        \\                       md-section-v1, one chunk per heading
        \\                       section; every other file with
        \\                       line-window-v1), natively (no Python), and
        \\                       publish a lexical-only snapshot to <dir>
        \\                       that also keeps each file's original bytes
        \\                       (for read-span and outline). --analyzer
        \\                       selects the tokenizer/analyzer id recorded in
        \\                       the manifest: v1 is ASCII-only (analyzer-v1),
        \\                       v2 is Unicode-aware (analyzer-v2, NFC +
        \\                       case folding + Unicode letter/digit
        \\                       categories; default). Re-running `index`
        \\                       into an existing --out directory publishes
        \\                       the next generation instead of failing.
        \\                       --generation N publishes N, which must be
        \\                       above every generation <dir> has a trace
        \\                       of (else StaleGeneration, exit 1).
        \\                       --update runs incremental indexing instead
        \\                       of a full rebuild: per-file content hashes
        \\                       (persisted in <dir>/INDEX-STATE.json) skip
        \\                       unchanged files, deleted files are
        \\                       tombstoned, and a JSON report (added/
        \\                       changed/removed/unchanged/budget_exhausted/
        \\                       too_large/unreadable/too_large_paths/
        \\                       unreadable_paths/not_read/documents/terms/
        \\                       postings) is printed. An empty folder, or
        \\                       a folder whose last file was just deleted,
        \\                       publishes an empty generation instead of
        \\                       failing.
        \\                       --max-file-bytes/--max-total-bytes cap,
        \\                       respectively, one file's size (files over
        \\                       the cap are excluded, named in
        \\                       too_large_paths) and the total bytes read
        \\                       in one run (files left over count as
        \\                       budget_exhausted, default 10 MiB /
        \\                       512 MiB); both apply on a full rebuild and
        \\                       on --update alike (S1-T5). Without --update
        \\                       the summary line prints files_indexed/
        \\                       too_large/unreadable/budget_exhausted/
        \\                       not_read; only --update also prints the
        \\                       full JSON report above. A file is read when
        \\                       its bytes are text, any name (2.9.0,
        \\                       text-sniff-v1); not_read counts the rest by
        \\                       kind (bad_name, binary, image, document, ...).
        \\  query <dir> "<text>" [--json] [--top-k N]
        \\                       BM25 lexical query against a published
        \\                       snapshot; human-readable by default, or a
        \\                       JSON result list with --json.
        \\  evidence <dir> "<text>" [--json] [--top-k N]
        \\                       same query, always emitted as a JSON
        \\                       evidence envelope (citation + content +
        \\                       scores) intended for an LLM tool call;
        \\                       --json adds the query's warnings to it.
        \\  expand <dir> "<query>" [--alternate "<text>"] [--rules <file>]
        \\                       [--mini-vector <model> <intent> <vector-json>]
        \\                       [--path-prefix <prefix>] [--top-k N]
        \\                       experimental lexical-first cited passage search;
        \\                       local vector lookup is explicitly opt-in.
        \\  search <folder> "<query>" [--top-k N] [--json] [--evidence]
        \\                       [--search-field content|filename|both]
        \\                       [--max-file-bytes N] [--max-total-bytes N]
        \\                       search a folder directly, with no index
        \\                       directory: walk and read it by index's
        \\                       rules (same files, analyzer, chunker and
        \\                       caps), build the index in memory, answer,
        \\                       and exit; nothing is written anywhere.
        \\                       The answer is what `index <folder> --out X
        \\                       --filename-index` then `query X` (or
        \\                       `query X --json` with --json, `evidence X`
        \\                       with --evidence) prints with the same
        \\                       options. Every search reads and builds the
        \\                       whole folder again (measured: 1,000 files
        \\                       about 80 ms, 10,000 about 0.6 s); for a
        \\                       larger folder, or more than one question,
        \\                       build an index (docs/direct-search.md).
        \\                       A missing folder, a path that is not a
        \\                       folder, or an empty query is a usage error.
        \\  find <dir> "<query>" [--mode words|phrase|prefix] [--roots a,b]
        \\                       [--page-size N] [--cursor C] [--json]
        \\                       the search box: every word (words), the
        \\                       exact phrase ("quoted" forces it), or a
        \\                       word start (a trailing * forces prefix);
        \\                       hits with root, path, lines, section and a
        \\                       snippet, per-file counts, a cursor for the
        \\                       next page (page size 1-100, default 20).
        \\  scan <dir> "<pattern>" [--regex] [--case sensitive|insensitive|smart]
        \\                       [--word] [--roots a,b] [--path-prefix P]
        \\                       [--glob G] [--context N] [--max-per-file N]
        \\                       [--page-size N] [--cursor C] [--time-ms N]
        \\                       [--json]
        \\  scan --folder <folder> "<pattern>" [the same flags]
        \\                       [--max-file-bytes N]
        \\                       every line holding the exact string (or,
        \\                       with --regex, matching the pattern subset
        \\                       of docs/scan.md), in root, path and line
        \\                       order, printed path:line:text; not ranked
        \\                       and not tokenized, so codes, amounts and
        \\                       parts of words are found. --case smart
        \\                       (default) ignores case unless the pattern
        \\                       has an upper-case letter (one that case
        \\                       folding changes); --word wants no letter,
        \\                       digit or mark (any script; _ is not one) on
        \\                       either side; --glob matches file names (*
        \\                       and ?). Pages of --page-size lines (1-100,
        \\                       default 20), at most --max-per-file lines
        \\                       per file (default 50), each page within
        \\                       --time-ms (1-30000, default 2000); the next
        \\                       page's cursor, a stop for time and files not
        \\                       searched are told on stderr. --folder scans
        \\                       a folder with no index, walked and read by
        \\                       index's rules; nothing is written.
        \\  outline <dir> <root_id> <path> [--json]
        \\                       a file's headings and front matter.
        \\  read-span <dir> <root_id> <path> <start> <end> [--context N]
        \\                       [--json]
        \\                       lines start..end (1-based, inclusive) byte
        \\                       for byte, with up to 20 lines of context;
        \\                       at most 400 lines and 256 KiB.
        \\  profile <dir> <root_id> <path> [--json]
        \\                       what one file holds, without reading it:
        \\                       kind, size, lines, scripts, title, headings,
        \\                       terms, dates, numbers, table shape, modified
        \\                       time, content hash and copies (CAP-27).
        \\  folder-profile <dir> [--roots a,b] [--prefix P] [--json]
        \\                       what the files in scope hold: counts by kind,
        \\                       script and top folder, the date range, the
        \\                       scope's 20 terms and exact copies.
        \\  list-files <dir> [--root R] [--prefix P] [--status indexed|pending]
        \\                       [--page-size N] [--cursor C] [--json]
        \\                       the indexed and pending files, by root and
        \\                       path (page size 1-1000, default 100).
        \\  roots <dir> [--json] the roots and their file counts.
        \\  apply <dir> --changes <file> [--expect-generation N]
        \\                       [--allow-file-reads] [--filename-index] [--json]
        \\                       publish one new generation from host-fed
        \\                       changes (docs/folder-knowledge-
        \\                       implementation.md section 6); prints a
        \\                       summary, or the full report with --json.
        \\                       `file` changes are read only with
        \\                       --allow-file-reads. --filename-index on a
        \\                       directory with no index creates it with the
        \\                       file-name channel on (filename and both
        \\                       queries), with only the requested roots; an
        \\                       index that has the channel is applied to as
        \\                       without the flag; an index without it is
        \\                       refused (exit 2, nothing written).
        \\                       find, scan, outline, read-span, profile,
        \\                       folder-profile, list-files and roots print
        \\                       text, or with --json the same
        \\                       JSON the C ABI and `serve` return.
        \\  serve <dir> [--http 127.0.0.1:<port>] [--roots a,b]
        \\                       [--labels l1,l2] [--allow-write]
        \\                       [--allow-file-reads]
        \\                       serve JSON-RPC 2.0 requests. With no
        \\                       --http, reads requests as newline-delimited
        \\                       JSON on stdin and writes responses to
        \\                       stdout (unchanged). With --http, additionally
        \\                       accepts one JSON-RPC request per HTTP POST
        \\                       body on the given loopback address/port
        \\                       (127.0.0.1 only; refuses any other host).
        \\                       --roots and --labels set the scope of every
        \\                       request (a request may narrow the roots;
        \\                       with --labels it may not state labels).
        \\                       apply_changes exists only with
        \\                       --allow-write.
        \\  mcp <dir> [--roots a,b] [--labels l1,l2] [--baseline]
        \\                       [--allow-write] [--allow-file-reads]
        \\                       serve the index as a Model Context Protocol
        \\                       server on stdin/stdout (docs/mcp-server.md):
        \\                       the eleven read tools and the indexed files as
        \\                       resources; --baseline lists only CAP-13's
        \\                       four tools and no resources; apply_changes
        \\                       only with --allow-write (inside --roots).
        \\                       The scope comes from --roots and --labels
        \\                       only, never from a request.
        \\  demo                 run an in-memory cited hybrid query
        \\  benchmark <docs> <dimensions> <queries> <mode>
        \\                       benchmark the real in-memory engine query path
        \\  init-demo <dir>      publish a small persistent demo snapshot
        \\                       as generation 1 (so into a fresh <dir>)
        \\  import-json <dir> <file> [--keep-generations N]
        \\                       import neutral JSON and publish a snapshot
        \\                       under its generation, which must be above
        \\                       every generation <dir> has a trace of
        \\  help, --help, -h     show this message on stdout (exit 0)
        \\
        \\Vector/hybrid RPC requests must provide a query_vector matching the
        \\embedding dimensions recorded by the snapshot. Lexical mode does not.
        \\`index` never produces vectors (embedding_model_id "none"); its
        \\snapshots only support lexical (BM25) queries.
        \\
        \\`query`, `evidence` and `search` report the query's warnings, as
        \\`ss_query` does: with --json in a `warnings` field; without it one
        \\line each on stderr, `warning: <code>: '<term>': <message>`. A
        \\warning line that cannot be written is dropped; the exit status is
        \\the same.
        \\
        \\Exit status: 0 success; 1 the work failed (a missing folder or
        \\snapshot); 2 usage error (unknown command or flag, missing or invalid
        \\argument; one line on stderr). A bare `searchd` prints this text on
        \\stderr and exits 2. An unreadable file inside the folder does not fail
        \\`index`: it exits 0 and counts the file in `unreadable`.
        \\
    ;

/// Exit status of a usage error (S1-T8 criterion 1). A failure of the work
/// itself (a missing folder or snapshot) is not one; it keeps exit status 1.
pub const usage_exit_status: u8 = 2;

pub const UsageError = struct {
    /// Complete stderr text, ending in a newline: one line for every error
    /// except the bare invocation, which is the usage text.
    message: []const u8,
    status: u8 = usage_exit_status,
};

pub const BenchmarkArgs = struct {
    documents: usize,
    dimensions: usize,
    queries: usize,
    mode: hybrid.RetrievalMode,
};
pub const ImportArgs = struct { snapshot: []const u8, file: []const u8, keep_generations: ?usize = null };
pub const ServeArgs = struct {
    path: []const u8,
    http: ?[]const u8 = null,
    /// S3-T4: comma-separated root ids and labels (split by `splitList`).
    roots: ?[]const u8 = null,
    labels: ?[]const u8 = null,
    allow_write: bool = false,
    allow_file_reads: bool = false,
};
/// S3-T6: `searchd mcp` (`mcp.zig`).
pub const McpArgs = struct {
    path: []const u8,
    roots: ?[]const u8 = null,
    labels: ?[]const u8 = null,
    baseline: bool = false,
    allow_write: bool = false,
    allow_file_reads: bool = false,
};
/// S3-T4: the folder-knowledge commands.
pub const FindArgs = struct {
    path: []const u8,
    query: []const u8,
    mode: ?find_module.Mode = null,
    roots: ?[]const u8 = null,
    page_size: ?usize = null,
    cursor: ?[]const u8 = null,
    json: bool = false,
};
/// S6-T24: `searchd scan <dir> "<pattern>"` and `scan --folder <folder> "<pattern>"`.
pub const ScanArgs = struct {
    path: []const u8,
    pattern: []const u8,
    /// `--folder`: `path` is a folder to walk, not an index.
    folder: bool = false,
    regex: bool = false,
    case: ?[]const u8 = null,
    word: bool = false,
    roots: ?[]const u8 = null,
    path_prefix: ?[]const u8 = null,
    glob: ?[]const u8 = null,
    context: ?usize = null,
    max_per_file: ?usize = null,
    page_size: ?usize = null,
    cursor: ?[]const u8 = null,
    time_ms: ?usize = null,
    max_file_bytes: ?u64 = null,
    json: bool = false,
};
pub const OutlineArgs = struct { path: []const u8, root_id: []const u8, file: []const u8, json: bool = false };
pub const ReadSpanArgs = struct { path: []const u8, root_id: []const u8, file: []const u8, start: u32, end: u32, context: u32 = 0, json: bool = false };
/// S6-T28: `folder-profile <dir> [--roots a,b] [--prefix P] [--json]`.
pub const FolderProfileArgs = struct { path: []const u8, roots: ?[]const u8 = null, prefix: ?[]const u8 = null, json: bool = false };
pub const ListFilesArgs = struct {
    path: []const u8,
    root: ?[]const u8 = null,
    prefix: ?[]const u8 = null,
    status: ?[]const u8 = null,
    page_size: ?usize = null,
    cursor: ?[]const u8 = null,
    json: bool = false,
};
pub const RootsArgs = struct { path: []const u8, json: bool = false };
pub const ApplyArgs = struct {
    path: []const u8,
    changes: []const u8,
    expect_generation: ?u64 = null,
    allow_file_reads: bool = false,
    json: bool = false,
    /// S5-T11 (review R08): `--filename-index`. A directory with no index is
    /// created with the file-name channel on; an index that has it is applied
    /// to as without the flag; an index without it is refused (exit 2).
    filename_index: bool = false,
};
pub const IndexArgs = struct { folder: []const u8, out: []const u8, options: IndexOptions };
pub const QueryArgs = struct { path: []const u8, text: []const u8, options: QueryOptions };
/// S6-T2: `searchd search <folder> "<query>"`.
pub const SearchArgs = struct {
    folder: []const u8,
    text: []const u8,
    options: QueryOptions = .{},
    /// `--evidence`: answer as `evidence` does (else as `query`).
    evidence: bool = false,
    max_file_bytes: u64 = apply_module.default_max_file_bytes,
    max_total_bytes: u64 = apply_module.default_max_total_bytes,
};

pub const Command = union(enum) {
    help,
    demo,
    benchmark: BenchmarkArgs,
    init_demo: []const u8,
    import_json: ImportArgs,
    serve: ServeArgs,
    mcp: McpArgs,
    index: IndexArgs,
    query: QueryArgs,
    evidence: QueryArgs,
    expand: ExpandArgs,
    search: SearchArgs,
    find: FindArgs,
    scan: ScanArgs,
    outline: OutlineArgs,
    read_span: ReadSpanArgs,
    list_files: ListFilesArgs,
    /// S6-T28 (CAP-27).
    profile: OutlineArgs,
    folder_profile: FolderProfileArgs,
    roots: RootsArgs,
    apply: ApplyArgs,
    usage_error: UsageError,
};

/// Numbers on the command line are digits only: `[0-9]+` within the type's
/// range. No sign, underscore, space, prefix or empty string (S1-T8
/// criterion 2). Returns null for anything else, including out of range.
pub fn parseDigits(comptime T: type, value: []const u8) ?T {
    if (value.len == 0) return null;
    for (value) |byte| if (byte < '0' or byte > '9') return null;
    return std.fmt.parseInt(T, value, 10) catch null;
}

const Parser = struct {
    args: []const []const u8,
    index: usize = 0,
    buffer: []u8,
    message: []const u8 = "",

    fn next(self: *Parser) ?[]const u8 {
        if (self.index >= self.args.len) return null;
        defer self.index += 1;
        return self.args[self.index];
    }

    /// One line, built in the caller's buffer. The value is quoted (so an
    /// empty one shows as '') and cut to what the buffer can hold, with the
    /// cut marked, so the line is always one line naming the option.
    fn usage(self: *Parser, comptime what: []const u8, name: []const u8, value: ?[]const u8, comptime tail: []const u8) error{Usage} {
        const prefix = "searchd: " ++ what ++ " ";
        const reserve = prefix.len + " ''... (value truncated)".len + tail.len + 2;
        var writer = std.Io.Writer.fixed(self.buffer);
        const ok = blk: {
            writer.writeAll(prefix) catch break :blk false;
            writer.writeAll(name) catch break :blk false;
            if (value) |v| {
                writer.writeAll(if (name.len == 0) "'" else ": '") catch break :blk false;
                const room = self.buffer.len -| (writer.end + reserve);
                const shown = v[0..@min(v.len, room)];
                for (shown) |byte| {
                    // A control byte would break the one-line promise.
                    writer.writeByte(if (byte < 0x20 or byte == 0x7f) '?' else byte) catch break :blk false;
                }
                writer.writeAll(if (shown.len < v.len) "...' (value truncated)" else "'") catch break :blk false;
            }
            writer.writeAll(tail) catch break :blk false;
            writer.writeByte('\n') catch break :blk false;
            break :blk true;
        };
        if (ok) {
            self.message = writer.buffered();
        } else if (std.fmt.bufPrint(self.buffer, "searchd: {s} {s} (value truncated)\n", .{ what, name })) |short| {
            // The buffer cannot hold even the cut-down line: name the option only.
            self.message = short;
        } else |_| {
            self.message = "searchd: usage error (see searchd --help)\n";
        }
        return error.Usage;
    }

    fn missingValue(self: *Parser, option: []const u8) error{Usage} {
        return self.usage("missing value for", option, null, "");
    }

    fn missingArgument(self: *Parser, command: []const u8, what: []const u8) error{Usage} {
        _ = command;
        return self.usage("missing argument", what, null, " (see searchd --help)");
    }

    fn valueOf(self: *Parser, option: []const u8) error{Usage}![]const u8 {
        return self.next() orelse self.missingValue(option);
    }

    fn positive(self: *Parser, option: []const u8) error{Usage}!usize {
        const value = try self.valueOf(option);
        const parsed = parseDigits(usize, value) orelse
            return self.usage("invalid value for", option, value, " (expected a positive whole number)");
        if (parsed == 0) return self.usage("invalid value for", option, value, " (expected a positive whole number)");
        return parsed;
    }

    fn nonNegative(self: *Parser, option: []const u8) error{Usage}!usize {
        const value = try self.valueOf(option);
        return parseDigits(usize, value) orelse
            self.usage("invalid value for", option, value, " (expected a non-negative whole number)");
    }

    fn byteCount(self: *Parser, option: []const u8) error{Usage}!u64 {
        const value = try self.valueOf(option);
        return parseDigits(u64, value) orelse
            self.usage("invalid value for", option, value, " (expected a non-negative whole number of bytes)");
    }

    /// A comma-separated list of non-empty items (`--roots`, `--labels`).
    fn list(self: *Parser, option: []const u8) error{Usage}![]const u8 {
        const value = try self.valueOf(option);
        var items = std.mem.splitScalar(u8, value, ',');
        while (items.next()) |item| {
            if (item.len == 0) return self.usage("invalid value for", option, value, " (expected a comma-separated list without empty items)");
        }
        return value;
    }

    /// A whole number in `min..max`.
    fn ranged(self: *Parser, option: []const u8, comptime min: usize, comptime max: usize) error{Usage}!usize {
        const value = try self.valueOf(option);
        const parsed = parseDigits(usize, value) orelse
            return self.usage("invalid value for", option, value, std.fmt.comptimePrint(" (expected a whole number {d}-{d})", .{ min, max }));
        if (parsed < min or parsed > max)
            return self.usage("invalid value for", option, value, std.fmt.comptimePrint(" (expected a whole number {d}-{d})", .{ min, max }));
        return parsed;
    }

    fn noMoreArguments(self: *Parser, command: []const u8) error{Usage}!void {
        if (self.next()) |extra| return self.usage("unexpected argument for", command, extra, " (see searchd --help)");
    }
};

fn parseQueryFlags(p: *Parser, command: []const u8) error{Usage}!QueryOptions {
    var options = QueryOptions{};
    while (p.next()) |flag| {
        if (std.mem.eql(u8, flag, "--search-field")) {
            const value = p.next() orelse return p.missingArgument(command, "--search-field");
            options.search_field = std.meta.stringToEnum(filename_field.Field, value) orelse return p.usage("invalid value for", "--search-field", value, " (expected content, filename or both)");
        } else if (std.mem.eql(u8, flag, "--json")) {
            options.json = true;
        } else if (std.mem.eql(u8, flag, "--top-k")) {
            options.top_k = try p.positive("--top-k");
        } else {
            return p.usage("unknown flag for", command, flag, " (see searchd --help)");
        }
    }
    return options;
}

fn parseInner(p: *Parser) error{Usage}!Command {
    const command = p.next() orelse {
        p.message = usage_text;
        return error.Usage;
    };
    if (std.mem.eql(u8, command, "--help") or std.mem.eql(u8, command, "-h") or std.mem.eql(u8, command, "help")) {
        try p.noMoreArguments("help");
        return .help;
    }
    if (std.mem.eql(u8, command, "demo")) {
        try p.noMoreArguments("demo");
        return .demo;
    }
    if (std.mem.eql(u8, command, "benchmark")) {
        const documents = try benchmarkNumber(p, "<docs>", true);
        const dimensions = try benchmarkNumber(p, "<dimensions>", false);
        const queries = try benchmarkNumber(p, "<queries>", true);
        const mode_text = p.next() orelse return p.missingArgument("benchmark", "<mode>");
        const mode = parseRetrievalMode(mode_text) orelse
            return p.usage("invalid value for", "benchmark <mode>", mode_text, " (expected lexical, vector or hybrid)");
        // The limits `benchmark.run` enforces, judged here so nothing starts first.
        if (documents > benchmark.max_documents)
            return p.usage("invalid value for", "benchmark <docs>", null, " (at most 100000)");
        if (dimensions > benchmark.max_dimensions)
            return p.usage("invalid value for", "benchmark <dimensions>", null, " (at most 4096)");
        if (mode != .lexical and dimensions == 0)
            return p.usage("invalid value for", "benchmark <dimensions>", null, " (must be at least 1 for vector and hybrid)");
        if (queries > benchmark.max_queries)
            return p.usage("invalid value for", "benchmark <queries>", null, " (at most 10000)");
        try p.noMoreArguments("benchmark");
        return .{ .benchmark = .{ .documents = documents, .dimensions = dimensions, .queries = queries, .mode = mode } };
    }
    if (std.mem.eql(u8, command, "init-demo")) {
        const path = p.next() orelse return p.missingArgument("init-demo", "<dir>");
        try p.noMoreArguments("init-demo");
        return .{ .init_demo = path };
    }
    if (std.mem.eql(u8, command, "import-json")) {
        const snapshot = p.next() orelse return p.missingArgument("import-json", "<dir>");
        const file = p.next() orelse return p.missingArgument("import-json", "<file>");
        var keep: ?usize = null;
        while (p.next()) |flag| {
            if (std.mem.eql(u8, flag, "--keep-generations")) {
                keep = try p.positive("--keep-generations");
            } else {
                return p.usage("unexpected argument for", "import-json", flag, " (see searchd --help)");
            }
        }
        return .{ .import_json = .{ .snapshot = snapshot, .file = file, .keep_generations = keep } };
    }
    if (std.mem.eql(u8, command, "serve")) {
        const path = p.next() orelse return p.missingArgument("serve", "<dir>");
        var http: ?[]const u8 = null;
        var roots: ?[]const u8 = null;
        var labels: ?[]const u8 = null;
        var allow_write = false;
        var allow_file_reads = false;
        while (p.next()) |flag| {
            if (std.mem.eql(u8, flag, "--http")) {
                const address = try p.valueOf("--http");
                const colon = std.mem.lastIndexOfScalar(u8, address, ':');
                const host = if (colon) |c| address[0..c] else "";
                if (colon == null or parseDigits(u16, address[colon.? + 1 ..]) == null)
                    return p.usage("invalid value for", "--http", address, " (expected 127.0.0.1:<port>)");
                if (!std.mem.eql(u8, host, "127.0.0.1") and !std.mem.eql(u8, host, "localhost"))
                    return p.usage("invalid value for", "--http", address, " (only 127.0.0.1 or localhost are allowed)");
                http = address;
            } else if (std.mem.eql(u8, flag, "--roots")) {
                roots = try p.list("--roots");
            } else if (std.mem.eql(u8, flag, "--labels")) {
                labels = try p.list("--labels");
            } else if (std.mem.eql(u8, flag, "--allow-write")) {
                allow_write = true;
            } else if (std.mem.eql(u8, flag, "--allow-file-reads")) {
                allow_file_reads = true;
            } else {
                return p.usage("unknown flag for", "serve", flag, " (see searchd --help)");
            }
        }
        return .{ .serve = .{ .path = path, .http = http, .roots = roots, .labels = labels, .allow_write = allow_write, .allow_file_reads = allow_file_reads } };
    }
    if (std.mem.eql(u8, command, "mcp")) {
        const path = p.next() orelse return p.missingArgument("mcp", "<dir>");
        var args = McpArgs{ .path = path };
        while (p.next()) |flag| {
            if (std.mem.eql(u8, flag, "--roots")) {
                args.roots = try p.list("--roots");
            } else if (std.mem.eql(u8, flag, "--labels")) {
                args.labels = try p.list("--labels");
            } else if (std.mem.eql(u8, flag, "--baseline")) {
                args.baseline = true;
            } else if (std.mem.eql(u8, flag, "--allow-write")) {
                args.allow_write = true;
            } else if (std.mem.eql(u8, flag, "--allow-file-reads")) {
                args.allow_file_reads = true;
            } else {
                return p.usage("unknown flag for", "mcp", flag, " (see searchd --help)");
            }
        }
        // CAP-13's baseline is read-only; file reads only serve a write.
        if (args.baseline and args.allow_write) return p.usage("invalid value for", "mcp --baseline", null, " (the baseline is read-only: no --allow-write)");
        if (args.allow_file_reads and !args.allow_write) return p.usage("invalid value for", "mcp --allow-file-reads", null, " (needs --allow-write)");
        return .{ .mcp = args };
    }
    if (std.mem.eql(u8, command, "index")) {
        const folder = p.next() orelse return p.missingArgument("index", "<folder>");
        var options = IndexOptions{};
        var out: ?[]const u8 = null;
        while (p.next()) |flag| {
            if (std.mem.eql(u8, flag, "--out")) {
                out = try p.valueOf("--out");
            } else if (std.mem.eql(u8, flag, "--analyzer")) {
                const value = try p.valueOf("--analyzer");
                options.analyzer = indexer.AnalyzerId.parse(value) orelse
                    return p.usage("invalid value for", "--analyzer", value, " (expected v1 or v2)");
            } else if (std.mem.eql(u8, flag, "--max-chars")) {
                options.max_chars = try p.positive("--max-chars");
            } else if (std.mem.eql(u8, flag, "--overlap-lines")) {
                options.overlap_lines = try p.nonNegative("--overlap-lines");
            } else if (std.mem.eql(u8, flag, "--generation")) {
                const value = try p.valueOf("--generation");
                options.generation = parseDigits(u64, value) orelse
                    return p.usage("invalid value for", "--generation", value, " (expected a positive whole number)");
                if (options.generation.? == 0)
                    return p.usage("invalid value for", "--generation", value, " (expected a positive whole number)");
            } else if (std.mem.eql(u8, flag, "--filename-index")) {
                options.caps.filename_index = true;
            } else if (std.mem.eql(u8, flag, "--update")) {
                options.update = true;
            } else if (std.mem.eql(u8, flag, "--max-file-bytes")) {
                options.caps.max_file_bytes = try p.byteCount("--max-file-bytes");
            } else if (std.mem.eql(u8, flag, "--max-total-bytes")) {
                options.caps.max_total_bytes = try p.byteCount("--max-total-bytes");
            } else if (std.mem.eql(u8, flag, "--keep-generations")) {
                options.caps.keep_generations = try p.positive("--keep-generations");
            } else {
                return p.usage("unknown flag for", "index", flag, " (see searchd --help)");
            }
        }
        return .{ .index = .{
            .folder = folder,
            .out = out orelse return p.missingArgument("index", "--out <dir>"),
            .options = options,
        } };
    }
    const is_query = std.mem.eql(u8, command, "query");
    if (is_query or std.mem.eql(u8, command, "evidence")) {
        const name: []const u8 = if (is_query) "query" else "evidence";
        const path = p.next() orelse return p.missingArgument(name, "<dir>");
        const text = p.next() orelse return p.missingArgument(name, "\"<text>\"");
        // S2-T11: invalid UTF-8 is a usage error (exit 2), judged here with the others.
        if (!std.unicode.utf8ValidateSlice(text))
            return p.usage("invalid value for", "query text", null, " (not valid UTF-8)");
        const args = QueryArgs{ .path = path, .text = text, .options = try parseQueryFlags(p, name) };
        return if (is_query) .{ .query = args } else .{ .evidence = args };
    }
    if (std.mem.eql(u8, command, "expand")) return parseExpand(p);
    if (std.mem.eql(u8, command, "search")) return parseSearch(p);
    if (std.mem.eql(u8, command, "find")) return parseFind(p);
    if (std.mem.eql(u8, command, "scan")) return parseScan(p);
    if (std.mem.eql(u8, command, "outline")) {
        var args = OutlineArgs{
            .path = p.next() orelse return p.missingArgument("outline", "<dir>"),
            .root_id = p.next() orelse return p.missingArgument("outline", "<root_id>"),
            .file = p.next() orelse return p.missingArgument("outline", "<path>"),
        };
        while (p.next()) |flag| {
            if (std.mem.eql(u8, flag, "--json")) args.json = true else return p.usage("unknown flag for", "outline", flag, " (see searchd --help)");
        }
        return .{ .outline = args };
    }
    if (std.mem.eql(u8, command, "profile")) {
        var args = OutlineArgs{
            .path = p.next() orelse return p.missingArgument("profile", "<dir>"),
            .root_id = p.next() orelse return p.missingArgument("profile", "<root_id>"),
            .file = p.next() orelse return p.missingArgument("profile", "<path>"),
        };
        while (p.next()) |flag| {
            if (std.mem.eql(u8, flag, "--json")) args.json = true else return p.usage("unknown flag for", "profile", flag, " (see searchd --help)");
        }
        return .{ .profile = args };
    }
    if (std.mem.eql(u8, command, "folder-profile")) {
        var args = FolderProfileArgs{ .path = p.next() orelse return p.missingArgument("folder-profile", "<dir>") };
        while (p.next()) |flag| {
            if (std.mem.eql(u8, flag, "--json")) {
                args.json = true;
            } else if (std.mem.eql(u8, flag, "--roots")) {
                args.roots = try p.valueOf("--roots");
            } else if (std.mem.eql(u8, flag, "--prefix")) {
                args.prefix = try p.valueOf("--prefix");
            } else return p.usage("unknown flag for", "folder-profile", flag, " (see searchd --help)");
        }
        return .{ .folder_profile = args };
    }
    if (std.mem.eql(u8, command, "read-span")) return parseReadSpan(p);
    if (std.mem.eql(u8, command, "list-files")) {
        var args = ListFilesArgs{ .path = p.next() orelse return p.missingArgument("list-files", "<dir>") };
        while (p.next()) |flag| {
            if (std.mem.eql(u8, flag, "--json")) {
                args.json = true;
            } else if (std.mem.eql(u8, flag, "--root")) {
                args.root = try p.valueOf("--root");
            } else if (std.mem.eql(u8, flag, "--prefix")) {
                args.prefix = try p.valueOf("--prefix");
            } else if (std.mem.eql(u8, flag, "--status")) {
                const value = try p.valueOf("--status");
                if (!std.mem.eql(u8, value, "indexed") and !std.mem.eql(u8, value, "pending"))
                    return p.usage("invalid value for", "--status", value, " (expected indexed or pending)");
                args.status = value;
            } else if (std.mem.eql(u8, flag, "--page-size")) {
                args.page_size = try p.ranged("--page-size", 1, ops.max_list_page_size);
            } else if (std.mem.eql(u8, flag, "--cursor")) {
                args.cursor = try p.valueOf("--cursor");
            } else return p.usage("unknown flag for", "list-files", flag, " (see searchd --help)");
        }
        return .{ .list_files = args };
    }
    if (std.mem.eql(u8, command, "roots")) {
        var args = RootsArgs{ .path = p.next() orelse return p.missingArgument("roots", "<dir>") };
        while (p.next()) |flag| {
            if (std.mem.eql(u8, flag, "--json")) args.json = true else return p.usage("unknown flag for", "roots", flag, " (see searchd --help)");
        }
        return .{ .roots = args };
    }
    if (std.mem.eql(u8, command, "apply")) {
        const path = p.next() orelse return p.missingArgument("apply", "<dir>");
        var changes: ?[]const u8 = null;
        var args = ApplyArgs{ .path = path, .changes = "" };
        while (p.next()) |flag| {
            if (std.mem.eql(u8, flag, "--changes")) {
                changes = try p.valueOf("--changes");
            } else if (std.mem.eql(u8, flag, "--expect-generation")) {
                const value = try p.valueOf("--expect-generation");
                args.expect_generation = parseDigits(u64, value) orelse
                    return p.usage("invalid value for", "--expect-generation", value, " (expected a non-negative whole number)");
            } else if (std.mem.eql(u8, flag, "--allow-file-reads")) {
                args.allow_file_reads = true;
            } else if (std.mem.eql(u8, flag, "--filename-index")) {
                args.filename_index = true;
            } else if (std.mem.eql(u8, flag, "--json")) {
                args.json = true;
            } else return p.usage("unknown flag for", "apply", flag, " (see searchd --help)");
        }
        args.changes = changes orelse return p.missingArgument("apply", "--changes <file>");
        return .{ .apply = args };
    }
    return p.usage("unknown command", "", command, "; try searchd --help");
}

/// S6-T2: `search <folder> "<query>"` and its flags (`query`'s, plus
/// `--evidence` and `index`'s two byte caps).
fn parseSearch(p: *Parser) error{Usage}!Command {
    const folder = p.next() orelse return p.missingArgument("search", "<folder>");
    const text = p.next() orelse return p.missingArgument("search", "\"<query>\"");
    if (!std.unicode.utf8ValidateSlice(text))
        return p.usage("invalid value for", "query text", null, " (not valid UTF-8)");
    if (std.mem.trim(u8, text, " \t\r\n").len == 0)
        return p.usage("invalid value for", "search \"<query>\"", null, " (the query is empty)");
    var args = SearchArgs{ .folder = folder, .text = text };
    while (p.next()) |flag| {
        if (std.mem.eql(u8, flag, "--search-field")) {
            const value = p.next() orelse return p.missingArgument("search", "--search-field");
            args.options.search_field = std.meta.stringToEnum(filename_field.Field, value) orelse return p.usage("invalid value for", "--search-field", value, " (expected content, filename or both)");
        } else if (std.mem.eql(u8, flag, "--json")) {
            args.options.json = true;
        } else if (std.mem.eql(u8, flag, "--top-k")) {
            args.options.top_k = try p.positive("--top-k");
        } else if (std.mem.eql(u8, flag, "--evidence")) {
            args.evidence = true;
        } else if (std.mem.eql(u8, flag, "--max-file-bytes")) {
            args.max_file_bytes = try p.byteCount("--max-file-bytes");
        } else if (std.mem.eql(u8, flag, "--max-total-bytes")) {
            args.max_total_bytes = try p.byteCount("--max-total-bytes");
        } else return p.usage("unknown flag for", "search", flag, " (see searchd --help)");
    }
    return .{ .search = args };
}

fn parseFind(p: *Parser) error{Usage}!Command {
    const path = p.next() orelse return p.missingArgument("find", "<dir>");
    const query = p.next() orelse return p.missingArgument("find", "\"<query>\"");
    if (!std.unicode.utf8ValidateSlice(query))
        return p.usage("invalid value for", "query text", null, " (not valid UTF-8)");
    var args = FindArgs{ .path = path, .query = query };
    while (p.next()) |flag| {
        if (std.mem.eql(u8, flag, "--json")) {
            args.json = true;
        } else if (std.mem.eql(u8, flag, "--mode")) {
            const value = try p.valueOf("--mode");
            args.mode = find_module.Mode.parse(value) orelse
                return p.usage("invalid value for", "--mode", value, " (expected words, phrase or prefix)");
        } else if (std.mem.eql(u8, flag, "--roots")) {
            args.roots = try p.list("--roots");
        } else if (std.mem.eql(u8, flag, "--page-size")) {
            args.page_size = try p.ranged("--page-size", 1, find_module.max_page_size);
        } else if (std.mem.eql(u8, flag, "--cursor")) {
            args.cursor = try p.valueOf("--cursor");
        } else return p.usage("unknown flag for", "find", flag, " (see searchd --help)");
    }
    return .{ .find = args };
}

/// S6-T24: `scan <dir> "<pattern>"` or `scan --folder <folder> "<pattern>"`.
/// Ranges are the request's (`scan.zig`); a value out of range is a usage
/// error here, as `find --page-size` is.
fn parseScan(p: *Parser) error{Usage}!Command {
    var first = p.next() orelse return p.missingArgument("scan", "<dir>");
    const folder = std.mem.eql(u8, first, "--folder");
    if (folder) first = p.next() orelse return p.missingArgument("scan --folder", "<folder>");
    const pattern_text = p.next() orelse return p.missingArgument("scan", "\"<pattern>\"");
    if (!std.unicode.utf8ValidateSlice(pattern_text))
        return p.usage("invalid value for", "pattern", null, " (not valid UTF-8)");
    var args = ScanArgs{ .path = first, .pattern = pattern_text, .folder = folder };
    while (p.next()) |flag| {
        if (std.mem.eql(u8, flag, "--json")) {
            args.json = true;
        } else if (std.mem.eql(u8, flag, "--regex")) {
            args.regex = true;
        } else if (std.mem.eql(u8, flag, "--word")) {
            args.word = true;
        } else if (std.mem.eql(u8, flag, "--case")) {
            const value = try p.valueOf("--case");
            if (!std.mem.eql(u8, value, "sensitive") and !std.mem.eql(u8, value, "insensitive") and !std.mem.eql(u8, value, "smart"))
                return p.usage("invalid value for", "--case", value, " (expected sensitive, insensitive or smart)");
            args.case = value;
        } else if (std.mem.eql(u8, flag, "--roots")) {
            args.roots = try p.list("--roots");
        } else if (std.mem.eql(u8, flag, "--path-prefix")) {
            args.path_prefix = try p.valueOf("--path-prefix");
        } else if (std.mem.eql(u8, flag, "--glob")) {
            args.glob = try p.valueOf("--glob");
        } else if (std.mem.eql(u8, flag, "--context")) {
            args.context = try p.ranged("--context", 0, 20);
        } else if (std.mem.eql(u8, flag, "--max-per-file")) {
            args.max_per_file = try p.ranged("--max-per-file", 1, 1000);
        } else if (std.mem.eql(u8, flag, "--page-size")) {
            args.page_size = try p.ranged("--page-size", 1, 100);
        } else if (std.mem.eql(u8, flag, "--cursor")) {
            args.cursor = try p.valueOf("--cursor");
        } else if (std.mem.eql(u8, flag, "--time-ms")) {
            args.time_ms = try p.ranged("--time-ms", 1, 30_000);
        } else if (folder and std.mem.eql(u8, flag, "--max-file-bytes")) {
            args.max_file_bytes = try p.byteCount("--max-file-bytes");
        } else return p.usage("unknown flag for", "scan", flag, " (see searchd --help)");
    }
    return .{ .scan = args };
}

fn parseReadSpan(p: *Parser) error{Usage}!Command {
    const path = p.next() orelse return p.missingArgument("read-span", "<dir>");
    const root_id = p.next() orelse return p.missingArgument("read-span", "<root_id>");
    const file = p.next() orelse return p.missingArgument("read-span", "<path>");
    const start = try lineArgument(p, "<start>");
    const end = try lineArgument(p, "<end>");
    if (end < start) return p.usage("invalid value for", "read-span <end>", null, " (must be at least <start>)");
    var args = ReadSpanArgs{ .path = path, .root_id = root_id, .file = file, .start = start, .end = end };
    while (p.next()) |flag| {
        if (std.mem.eql(u8, flag, "--json")) {
            args.json = true;
        } else if (std.mem.eql(u8, flag, "--context")) {
            args.context = @intCast(try p.ranged("--context", 0, source.max_context_lines));
        } else return p.usage("unknown flag for", "read-span", flag, " (see searchd --help)");
    }
    return .{ .read_span = args };
}

fn lineArgument(p: *Parser, comptime what: []const u8) error{Usage}!u32 {
    const value = p.next() orelse return p.missingArgument("read-span", what);
    const parsed = parseDigits(u32, value) orelse
        return p.usage("invalid value for", "read-span " ++ what, value, " (expected a line number, 1 or more)");
    if (parsed == 0) return p.usage("invalid value for", "read-span " ++ what, value, " (expected a line number, 1 or more)");
    return parsed;
}

fn benchmarkNumber(p: *Parser, comptime what: []const u8, comptime positive: bool) error{Usage}!usize {
    const value = p.next() orelse return p.missingArgument("benchmark", what);
    const parsed = parseDigits(usize, value) orelse
        return p.usage("invalid value for", "benchmark " ++ what, value, if (positive) " (expected a positive whole number)" else " (expected a non-negative whole number)");
    if (positive and parsed == 0) return p.usage("invalid value for", "benchmark " ++ what, value, " (expected a positive whole number)");
    return parsed;
}

fn parseRetrievalMode(value: []const u8) ?hybrid.RetrievalMode {
    if (std.mem.eql(u8, value, "lexical")) return .lexical;
    if (std.mem.eql(u8, value, "vector")) return .vector;
    if (std.mem.eql(u8, value, "hybrid")) return .hybrid;
    return null;
}

/// S1-T8 criterion 1: the one place that decides what is a usage error, and
/// the line it prints. `args` excludes the program name. A usage error is
/// returned as `.usage_error` (message and status); `message` may point into
/// `buffer`. `main.zig` only prints it and exits.
pub fn parseArgs(args: []const []const u8, buffer: []u8) Command {
    var parser = Parser{ .args = args, .buffer = buffer };
    return parseInner(&parser) catch .{ .usage_error = .{ .message = parser.message } };
}

pub fn runIndex(
    io: std.Io,
    allocator: std.mem.Allocator,
    folder_path: []const u8,
    out_path: []const u8,
    options: IndexOptions,
    output: *std.Io.Writer,
) !void {
    var root = std.Io.Dir.cwd().openDir(io, folder_path, .{ .iterate = true }) catch |err| return failedAt(.open_folder, folder_path, "", err);
    defer root.close(io);
    var out_dir = std.Io.Dir.cwd().createDirPathOpen(io, out_path, .{ .open_options = .{ .iterate = true } }) catch |err| return failedAt(.open_out, out_path, "", err);
    defer out_dir.close(io);

    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();

    if (options.update) {
        const report = indexer.indexFolderIncremental(
            arena,
            io,
            root,
            out_dir,
            options.analyzer,
            options.max_chars,
            options.overlap_lines,
            options.caps,
        ) catch |err| return failedAt(.index_into, folder_path, out_path, err);
        var json = std.json.Stringify{ .writer = output };
        try json.beginObject();
        try json.objectField("generation");
        try json.write(report.generation);
        try json.objectField("analyzer_id");
        try json.write(report.analyzer_id);
        try json.objectField("added");
        try json.write(report.added);
        try json.objectField("changed");
        try json.write(report.changed);
        try json.objectField("removed");
        try json.write(report.removed);
        try json.objectField("unchanged");
        try json.write(report.unchanged);
        try json.objectField("budget_exhausted");
        try json.write(report.budget_exhausted);
        try json.objectField("too_large");
        try json.write(report.too_large);
        try json.objectField("unreadable");
        try json.write(report.unreadable);
        try json.objectField("too_large_paths");
        try json.beginArray();
        for (report.too_large_paths) |path| try json.write(path);
        try json.endArray();
        try json.objectField("unreadable_paths");
        try json.beginArray();
        for (report.unreadable_paths) |path| try json.write(path);
        try json.endArray();
        try json.objectField("not_read");
        try report.not_read.writeJson(&json);
        try json.objectField("documents");
        try json.write(report.documents);
        try json.objectField("terms");
        try json.write(report.terms);
        try json.objectField("postings");
        try json.write(report.postings);
        if (report.recovered) |why| {
            try json.objectField("recovered");
            try json.write(why);
        }
        if (options.caps.keep_generations != null) {
            try json.objectField("pruned_files");
            try json.write(report.pruned_files);
            try json.objectField("prune_failures");
            try json.write(report.prune_failures);
        }
        try json.endObject();
        try output.writeByte('\n');
        return;
    }

    // S6-T20: no number chosen here. `null` lets the core choose it under
    // the writer lease it publishes under (`apply.applyParsed`).
    const report = indexer.indexFolder(
        arena,
        io,
        root,
        out_dir,
        options.analyzer,
        options.generation,
        options.max_chars,
        options.overlap_lines,
        options.caps,
    ) catch |err| return failedAt(.index_into, folder_path, out_path, err);

    // S1-T5 criterion 1 (round-E rework): `too_large` and `unreadable` used
    // to be folded into one `files_skipped` count on this (non-`--update`)
    // path, which meant an operator could not tell "over a size cap" from
    // "could not be read at all" on a full rebuild -- the exact distinction
    // S1-T4 criterion 3 already gave `--update`.
    try output.print(
        "indexed {s}: analyzer={s} generation={d} files_indexed={d} too_large={d} unreadable={d} budget_exhausted={d} documents={d} terms={d} postings={d}",
        .{ folder_path, report.analyzer_id, report.generation, report.added, report.too_large, report.unreadable, report.budget_exhausted, report.documents, report.terms, report.postings },
    );
    // S6-T23 (FR-35): files the walk did not read (a bad name, a skip-listed
    // kind, binary bytes); `--update` lists them by kind.
    try output.print(" not_read={d}", .{report.not_read.total()});
    if (options.caps.keep_generations != null) {
        try output.print(" pruned_files={d} prune_failures={d}", .{ report.pruned_files, report.prune_failures });
    }
    try output.writeByte('\n');
}

pub const QueryOptions = struct {
    search_field: filename_field.Field = .content,
    top_k: usize = 10,
    json: bool = false,
};

pub fn runQuery(
    io: std.Io,
    allocator: std.mem.Allocator,
    path: []const u8,
    query_text: []const u8,
    options: QueryOptions,
    output: *std.Io.Writer,
    errors: *std.Io.Writer,
) !void {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();

    var dir = std.Io.Dir.cwd().openDir(io, path, .{}) catch |err| return failedAt(.open_index, path, "", err);
    defer dir.close(io);
    const opened = if (options.search_field != .content)
        if (snapshot_open.openScoped(arena, io, dir)) |scoped| scoped.engine else |err| err
    else
        snapshot_open.open(arena, io, dir);
    const engine = opened catch |err| return failedAt(.open_index, path, "", err);
    return answerQuery(arena, engine, query_text, options, output, errors);
}

/// S6-T26: the warnings `ss_query` gives for the request a command makes
/// (lexical, its `top_k` and `candidate_k`, no path prefix, no vector),
/// filled by the query into `trace`.
fn warningsOf(trace: *const hybrid.Trace, engine: engine_module.Engine, top_k: usize, candidate_k: usize) query_report.Extras {
    return .{ .trace = trace, .mode = .lexical, .analyzer_id = engine.analyzer_id, .top_k = top_k, .candidate_k = candidate_k, .path_prefix = null };
}

/// S6-T26 (ruling 3): without `--json`, each warning as one line on stderr,
/// `warning: <code>: '<term>': <message>`, or `warning: <code>: <message>`
/// for one with no term. The lines are read back from the JSON array
/// `ss_query` would write (`report.writeWarnings`), so their codes, order
/// and wording are its own; the term and the message are cleaned as a path
/// is (`writePath`, `writeCleaned`). Nothing is written when there is none.
/// Rework 1 (ruling 2): a line that cannot be written (stderr closed, or a
/// pipe with no reader) is dropped and never changes the exit code; the
/// caller's flush of `errors` ignores the failure too (`main.zig`).
fn writeWarningLines(arena: std.mem.Allocator, errors: *std.Io.Writer, warnings: query_report.Extras) !void {
    if (!query_report.hasWarnings(warnings)) return;
    var buffer: std.Io.Writer.Allocating = .init(arena);
    var json = std.json.Stringify{ .writer = &buffer.writer };
    try json.beginArray();
    try query_report.writeWarnings(&json, warnings);
    try json.endArray();
    const parsed = try std.json.parseFromSliceLeaky(std.json.Value, arena, buffer.written(), .{});
    writeLines(errors, parsed.array.items) catch {};
}

fn writeLines(errors: *std.Io.Writer, items: []const std.json.Value) std.Io.Writer.Error!void {
    for (items) |item| {
        const object = item.object;
        try errors.writeAll("warning: ");
        try writeCleaned(errors, object.get("code").?.string);
        try errors.writeAll(": ");
        if (object.get("term")) |term| {
            try writePath(errors, term.string);
            try errors.writeAll(": ");
        }
        try writeCleaned(errors, object.get("message").?.string);
        try errors.writeByte('\n');
    }
}

/// `query`'s answer over an opened generation (S6-T2: `search` answers
/// with it over the generation it built in memory). S6-T26: with `--json`
/// the object ends with `ss_query`'s `warnings` field; without it stdout is
/// as before and the warnings go to `errors` (`writeWarningLines`).
pub fn answerQuery(
    arena: std.mem.Allocator,
    engine: engine_module.Engine,
    query_text: []const u8,
    options: QueryOptions,
    output: *std.Io.Writer,
    errors: *std.Io.Writer,
) !void {
    var trace = hybrid.Trace{ .allocator = arena, .io = std.Io.failing };
    if (options.search_field != .content) {
        const query_options = hybrid.SearchOptions{ .top_k = options.top_k, .candidate_k = @max(options.top_k, 100), .retrieval_mode = .lexical };
        const hits = try engine.queryFieldsTraced(arena, query_text, options.search_field, query_options, &trace);
        const warnings = warningsOf(&trace, engine, query_options.top_k, query_options.candidate_k);
        try filename_response.writeEvidence(output, arena, engine, query_text, options.search_field, query_options, hits, !options.json, if (options.json) warnings else null);
        try output.writeByte('\n');
        if (!options.json) try writeWarningLines(arena, errors, warnings);
        return;
    }
    const results = try engine_module.queryOneShotTraced(engine, arena, query_text, options.top_k, &trace);
    const warnings = warningsOf(&trace, engine, options.top_k, @max(options.top_k, engine.documents.len));

    if (options.json) {
        var json = std.json.Stringify{ .writer = output };
        try json.beginObject();
        try json.objectField("query");
        try json.write(query_text);
        try json.objectField("analyzer_id");
        try json.write(engine.analyzer_id);
        try json.objectField("results");
        try json.beginArray();
        for (results) |result| {
            const evidence = engine.evidence(result);
            try json.beginObject();
            try json.objectField("chunk_id");
            try json.write(evidence.chunk_id);
            try json.objectField("path");
            try json.write(evidence.path);
            try json.objectField("start_line");
            try json.write(evidence.start_line);
            try json.objectField("end_line");
            try json.write(evidence.end_line);
            try json.objectField("score");
            try json.write(evidence.fused_score);
            try json.endObject();
        }
        try json.endArray();
        try query_report.writeField(&json, warnings);
        try json.endObject();
        try output.writeByte('\n');
        return;
    }

    try output.print("query: {s} (analyzer={s})\n", .{ query_text, engine.analyzer_id });
    for (results, 0..) |result, index| {
        try output.print("{d}. {s}:{d}-{d} score={d:.6}\n", .{ index + 1, result.path, result.start_line, result.end_line, result.fused_score });
    }
    try writeWarningLines(arena, errors, warnings);
}

pub fn runEvidence(
    io: std.Io,
    allocator: std.mem.Allocator,
    path: []const u8,
    query_text: []const u8,
    options: QueryOptions,
    output: *std.Io.Writer,
    errors: *std.Io.Writer,
) !void {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();

    var dir = std.Io.Dir.cwd().openDir(io, path, .{}) catch |err| return failedAt(.open_index, path, "", err);
    defer dir.close(io);
    const opened = if (options.search_field != .content)
        if (snapshot_open.openScoped(arena, io, dir)) |scoped| scoped.engine else |err| err
    else
        snapshot_open.open(arena, io, dir);
    const engine = opened catch |err| return failedAt(.open_index, path, "", err);
    return answerEvidence(arena, engine, query_text, options, output, errors);
}

/// `evidence`'s answer over an opened generation (S6-T2, as `answerQuery`).
/// S6-T26: `evidence` prints JSON either way and takes `--json` as `query`
/// does; with `--json` the object ends with `ss_query`'s `warnings` field,
/// and without it stdout is as before and the warnings go to `errors`.
pub fn answerEvidence(
    arena: std.mem.Allocator,
    engine: engine_module.Engine,
    query_text: []const u8,
    options: QueryOptions,
    output: *std.Io.Writer,
    errors: *std.Io.Writer,
) !void {
    var trace = hybrid.Trace{ .allocator = arena, .io = std.Io.failing };
    if (options.search_field != .content) {
        const query_options = hybrid.SearchOptions{ .top_k = options.top_k, .candidate_k = @max(options.top_k, 100), .retrieval_mode = .lexical };
        const hits = try engine.queryFieldsTraced(arena, query_text, options.search_field, query_options, &trace);
        const warnings = warningsOf(&trace, engine, query_options.top_k, query_options.candidate_k);
        try filename_response.writeEvidence(output, arena, engine, query_text, options.search_field, query_options, hits, false, if (options.json) warnings else null);
        try output.writeByte('\n');
        if (!options.json) try writeWarningLines(arena, errors, warnings);
        return;
    }
    const results = try engine_module.queryOneShotTraced(engine, arena, query_text, options.top_k, &trace);
    const warnings = warningsOf(&trace, engine, options.top_k, @max(options.top_k, engine.documents.len));

    var json = std.json.Stringify{ .writer = output };
    try json.beginObject();
    try json.objectField("query");
    try json.write(query_text);
    try json.objectField("analyzer_id");
    try json.write(engine.analyzer_id);
    try json.objectField("evidence");
    try json.beginArray();
    for (results) |result| {
        const evidence = engine.evidence(result);
        try json.beginObject();
        try json.objectField("chunk_id");
        try json.write(evidence.chunk_id);
        try json.objectField("path");
        try json.write(evidence.path);
        try json.objectField("start_line");
        try json.write(evidence.start_line);
        try json.objectField("end_line");
        try json.write(evidence.end_line);
        try json.objectField("content");
        try json.write(evidence.content);
        try json.objectField("fused_score");
        try json.write(evidence.fused_score);
        try json.objectField("lexical_score");
        try json.write(evidence.lexical_score);
        try json.endObject();
    }
    try json.endArray();
    if (options.json) try query_report.writeField(&json, warnings);
    try json.endObject();
    try output.writeByte('\n');
    if (!options.json) try writeWarningLines(arena, errors, warnings);
}

// === S6-T25 (S1): a failure to open, read, walk or write a path =============
//
// Each command that takes a folder, an index directory or a file notes, when
// an operation on that path fails, what it was doing and the path as the
// caller typed it (`failedAt`). `main.zig` and `mcp.zig` then print one line
// on stderr, `error: <ErrorName>: <what> '<path>': <cause>`, and exit 1, as
// the error trace did before. Only the file-system errors of `causeOf` are
// told this way; any other error (a refusal, a damaged index's format error,
// a usage error) reads as before. Standard output is not touched.

/// What the command was doing with the path when the error came.
pub const PathStep = enum {
    /// `index <folder>`, `search <folder>`, `scan --folder <folder>`: the open.
    open_folder,
    /// `search` and `scan --folder`: walking and reading the folder.
    read_folder,
    /// Every command that opens an index (`query`, `find`, `serve`, ...).
    open_index,
    /// `index --out`, `apply`, `import-json`, `init-demo`: the directory's
    /// open or creation.
    open_out,
    /// `index`: walking `path`, reading its files, publishing into `second`.
    index_into,
    /// `apply --changes <file>`, `import-json <dir> <file>`.
    read_file,
    /// `apply`: reading the index and publishing the new generation.
    apply_to,
    /// `import-json`: publishing the imported generation.
    import_into,
    /// `init-demo`: publishing the demo generation.
    publish_into,
};

pub const PathFailure = struct {
    err: anyerror,
    step: PathStep,
    /// As the caller typed it.
    path: []const u8,
    /// `index`'s `--out`, for `index_into`.
    second: []const u8 = "",
};

/// The last path failure noted on this thread (one command runs per process).
threadlocal var last_path_failure: ?PathFailure = null;

/// Note that `step` on `path` failed with `err`, and return `err`.
pub fn failedAt(step: PathStep, path: []const u8, second: []const u8, err: anytype) @TypeOf(err) {
    last_path_failure = .{ .err = err, .step = step, .path = path, .second = second };
    return err;
}

/// The failure noted for `err`, if the last one noted is for it.
pub fn pathFailureOf(err: anyerror) ?PathFailure {
    const failure = last_path_failure orelse return null;
    return if (failure.err == err) failure else null;
}

/// The plain-words cause of a file-system error, or null for any other error
/// (which then reads as before).
fn causeOf(err: anyerror, step: PathStep) ?[]const u8 {
    const opening = switch (step) {
        .open_folder, .open_index, .open_out, .read_file => true,
        else => false,
    };
    return switch (err) {
        error.FileNotFound => if (opening) "no such file or folder" else "a file or folder it needed is missing",
        error.NotDir => if (step == .read_file) "a part of the path is not a folder" else if (opening) "not a folder" else "a part of a path is not a folder",
        error.IsDir => "a folder, not a file",
        error.AccessDenied, error.PermissionDenied => "permission denied",
        error.NoSpaceLeft => "no space left on the device",
        error.DiskQuota => "the disk quota is used up",
        error.ReadOnlyFileSystem => "the file system is read-only",
        error.NameTooLong => "a name is too long",
        error.BadPathName => "a name is not allowed by the file system",
        error.SymLinkLoop => "too many levels of symbolic links",
        error.ProcessFdQuotaExceeded, error.SystemFdQuotaExceeded => "too many open files",
        error.SystemResources => "the system is out of resources",
        error.NoDevice => "no such device",
        error.DeviceBusy, error.FileBusy => "the file or device is busy",
        error.FileTooBig => "the file is too large",
        error.InputOutput => "an input/output error",
        error.ReadFailed => "a read failed",
        error.FileLocksUnsupported => "the file system does not support file locks",
        error.SharingViolation => "another program has the file open",
        else => null,
    };
}

/// The path as typed, single-quoted, with everything a terminal could act on
/// or hide shown as `?` (S6-T25 rework 1, ruling 3): a C0 control or DEL (a
/// newline would break the one-line promise), a C1 control (U+0080 to
/// U+009F; U+009B is CSI on some terminals), a bidirectional or invisible
/// format character (`unsafeCodePoint`), and each byte of a sequence that is
/// not valid UTF-8 (overlong forms and surrogates included). Anything else,
/// an apostrophe too, is written as typed: the line is for a person to read.
fn writePath(writer: *std.Io.Writer, path: []const u8) !void {
    try writer.writeByte('\'');
    try writeCleaned(writer, path);
    try writer.writeByte('\'');
}

/// `writePath` without the quotes (S6-T26: a warning's code and message).
fn writeCleaned(writer: *std.Io.Writer, path: []const u8) !void {
    var i: usize = 0;
    while (i < path.len) {
        const byte = path[i];
        if (byte < 0x80) {
            try writer.writeByte(if (byte < 0x20 or byte == 0x7f) '?' else byte);
            i += 1;
            continue;
        }
        const len = std.unicode.utf8ByteSequenceLength(byte) catch 0;
        const code_point: ?u21 = if (len == 0 or i + len > path.len) null else std.unicode.utf8Decode(path[i..][0..len]) catch null;
        if (code_point) |cp| {
            if (unsafeCodePoint(cp)) try writer.writeByte('?') else try writer.writeAll(path[i..][0..len]);
            i += len;
        } else {
            try writer.writeByte('?');
            i += 1;
        }
    }
}

/// C1 controls, and the format characters that reorder or hide text: the
/// Arabic letter mark, zero-width space to right-to-left mark, the line and
/// paragraph separators, the bidirectional embeddings and overrides, the
/// word joiner and invisible operators, the isolates, and the byte-order mark.
fn unsafeCodePoint(cp: u21) bool {
    return (cp >= 0x80 and cp <= 0x9f) or cp == 0x061c or (cp >= 0x200b and cp <= 0x200f) or
        (cp >= 0x2028 and cp <= 0x202e) or (cp >= 0x2060 and cp <= 0x2064) or (cp >= 0x2066 and cp <= 0x2069) or cp == 0xfeff;
}

/// Write `failure`'s line (ending in a newline) and return true, or write
/// nothing and return false when its error is not a file-system error. An
/// index whose open failed with `FileNotFound` is looked at once more to say
/// which file is missing: the folder, its `MANIFEST`, or a file it names.
pub fn writePathFailure(writer: *std.Io.Writer, io: std.Io, failure: PathFailure) !bool {
    var cause = causeOf(failure.err, failure.step) orelse return false;
    if (failure.step == .open_index and failure.err == error.FileNotFound) {
        const cwd = std.Io.Dir.cwd();
        if (cwd.statFile(io, failure.path, .{})) |_| {
            var dir = cwd.openDir(io, failure.path, .{}) catch null;
            if (dir) |*opened| {
                defer opened.close(io);
                cause = if (opened.statFile(io, "MANIFEST", .{})) |_|
                    "a file its MANIFEST names is missing"
                else |manifest_err|
                    if (manifest_err == error.FileNotFound) "not an index (no MANIFEST in it)" else cause;
            }
        } else |_| {}
    }
    try writer.print("error: {s}: ", .{@errorName(failure.err)});
    switch (failure.step) {
        .open_folder => try writer.writeAll("cannot open folder "),
        .read_folder => try writer.writeAll("cannot read folder "),
        .open_index => try writer.writeAll("cannot open index "),
        .open_out => try writer.writeAll("cannot open or create folder "),
        .index_into => try writer.writeAll("cannot index folder "),
        .read_file => try writer.writeAll("cannot read file "),
        .apply_to => try writer.writeAll("cannot apply changes to index "),
        .import_into => try writer.writeAll("cannot import into "),
        .publish_into => try writer.writeAll("cannot publish into "),
    }
    try writePath(writer, failure.path);
    if (failure.step == .index_into) {
        try writer.writeAll(" into ");
        try writePath(writer, failure.second);
    }
    try writer.print(": {s}\n", .{cause});
    return true;
}

// === S6-T2: search a folder directly ========================================

/// The detached build of `search`: the generation `index <folder> --out X
/// --filename-index` would publish into an empty `X` (generation 1, analyzer
/// v2, the default chunker sizes, the file-name channel, the caps given),
/// built in memory and opened there the way `query`/`evidence` open `X` for
/// the field (the eager open for `content`, the scoped open for `filename`
/// and `both`).
pub const Searched = struct {
    engine: engine_module.Engine,
    report: indexer.IncrementalReport,
};

pub fn buildAndOpen(arena: std.mem.Allocator, io: std.Io, root: std.Io.Dir, args: SearchArgs) !Searched {
    const search_field = args.options.search_field;
    const caps = indexer.Caps{
        .filename_index = true,
        .max_file_bytes = args.max_file_bytes,
        .max_total_bytes = args.max_total_bytes,
    };
    const detached = try indexer.buildFolderDetached(arena, io, root, .v2, chunker.default_max_chars, chunker.default_overlap_lines, caps);
    const built = detached.sections;
    const sections = snapshot_open.Sections{
        .manifest = built.manifest,
        .documents = built.documents,
        .lexical = built.lexical,
        .source = built.source,
        .catalog = built.catalog,
        .filename_lexical = built.filename_lexical,
    };
    const engine = if (search_field != .content) (try snapshot_open.openScopedDetached(arena, io, sections)).engine else try snapshot_open.openDetached(arena, io, sections);
    return .{ .engine = engine, .report = detached.report };
}

/// `searchd search <folder> "<query>"`: walk, build and open in memory,
/// answer with `query`'s or `evidence`'s code, exit. Nothing is written.
/// A missing folder or a path that is not a folder is a usage error (one
/// stderr line, status 2); files the caps or a failed read left out are
/// counted on one stderr line after the answer. S6-T26 rework 1: the
/// query's warning lines go to `warnings`, which `main.zig` flushes before
/// `errors` and whose failure it ignores (ruling 2), so only `errors` (a
/// usage line, the "files not searched" line) can change the exit code, as
/// on `main`. A test may pass one writer as both.
pub fn runSearchFolder(io: std.Io, allocator: std.mem.Allocator, args: SearchArgs, output: *std.Io.Writer, errors: *std.Io.Writer, warnings: *std.Io.Writer) !u8 {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var root = std.Io.Dir.cwd().openDir(io, args.folder, .{ .iterate = true }) catch |err| switch (err) {
        error.FileNotFound => return searchFolderUsage(errors, args.folder, "no such folder"),
        error.NotDir => return searchFolderUsage(errors, args.folder, "not a folder"),
        else => return failedAt(.open_folder, args.folder, "", err),
    };
    defer root.close(io);
    const searched = buildAndOpen(arena, io, root, args) catch |err| return failedAt(.read_folder, args.folder, "", err);
    if (args.evidence) {
        try answerEvidence(arena, searched.engine, args.text, args.options, output, warnings);
    } else {
        try answerQuery(arena, searched.engine, args.text, args.options, output, warnings);
    }
    const report = searched.report;
    // S6-T23 (FR-35): `not_read` counts the files the walk did not read (a
    // bad name, a skip-listed kind, binary bytes), by total.
    const not_read = report.not_read.total();
    if (report.too_large + report.unreadable + report.budget_exhausted + not_read > 0) {
        try errors.print("searchd: search: {d} files not searched (too_large={d} unreadable={d} budget_exhausted={d} not_read={d})\n", .{
            report.too_large + report.unreadable + report.budget_exhausted + not_read, report.too_large, report.unreadable, report.budget_exhausted, not_read,
        });
    }
    return 0;
}

fn searchFolderUsage(errors: *std.Io.Writer, folder: []const u8, comptime why: []const u8) !u8 {
    try errors.writeAll("searchd: invalid value for search <folder>: '");
    for (folder) |byte| try errors.writeByte(if (byte < 0x20 or byte == 0x7f) '?' else byte);
    try errors.writeAll("' (" ++ why ++ ")\n");
    return usage_exit_status;
}

// === S3-T4: find, outline, read-span, list-files, roots, apply ==============
//
// Each command opens the index with its scope data (`snapshot_open.openScoped`),
// builds the same request object the C ABI and the RPC server take, and runs
// the same `ops.zig` function, so `--json` prints exactly their JSON. The CLI
// runs as the index's owner: every root, no principal labels (the default
// scope of `ss_query`); `find --roots` narrows it. A refusal from the core
// (`INVALID_ARGUMENT`, `NOT_FOUND`, `CAPACITY`) prints one line on stderr and
// exits 1, like any other failure of the work; usage errors stay exit 2.

/// The CLI's scope: every root, no labels.
pub const cli_caller = ops.Caller{};

const Params = struct {
    arena: std.mem.Allocator,
    map: std.json.ObjectMap = .empty,

    fn string(params: *Params, name: []const u8, value: ?[]const u8) !void {
        if (value) |text| try params.map.put(params.arena, name, .{ .string = text });
    }

    fn integer(params: *Params, name: []const u8, value: anytype) !void {
        const present: ?u64 = value;
        if (present) |number| try params.map.put(params.arena, name, .{ .integer = @intCast(number) });
    }

    fn list(params: *Params, name: []const u8, comma_separated: ?[]const u8) !void {
        const text = comma_separated orelse return;
        var array = std.json.Array.init(params.arena);
        var items = std.mem.splitScalar(u8, text, ',');
        while (items.next()) |item| try array.append(.{ .string = item });
        try params.map.put(params.arena, name, .{ .array = array });
    }
};

/// The index at `path`, opened for the scoped operations (owned by `arena`).
pub fn openService(arena: std.mem.Allocator, io: std.Io, path: []const u8) !service_module.Service {
    var dir = std.Io.Dir.cwd().openDir(io, path, .{}) catch |err| return failedAt(.open_index, path, "", err);
    defer dir.close(io);
    const opened = snapshot_open.openScoped(arena, io, dir) catch |err| return failedAt(.open_index, path, "", err);
    return .{ .engine = opened.engine, .folder = opened.folder };
}

/// Print `result`: its JSON (with `json`) or `human`'s text; a refusal is one
/// stderr line and status 1.
fn finish(arena: std.mem.Allocator, result: ops.Result, json: bool, output: *std.Io.Writer, errors: *std.Io.Writer, comptime human: anytype) !u8 {
    switch (result) {
        .failed => |failure| {
            try errors.print("searchd: {s}: {s}\n", .{ failure.code.ssName(), oneLine(failure.message) });
            return 1;
        },
        .ok => |text| {
            if (json) {
                try output.writeAll(text);
                try output.writeByte('\n');
                return 0;
            }
            const value = try std.json.parseFromSliceLeaky(std.json.Value, arena, text, .{});
            try human(output, value);
            return 0;
        },
    }
}

fn oneLine(text: []const u8) []const u8 {
    return text[0 .. std.mem.indexOfAny(u8, text, "\r\n") orelse text.len];
}

fn field(value: std.json.Value, name: []const u8) std.json.Value {
    return value.object.get(name) orelse .null;
}

fn jsonText(value: std.json.Value) []const u8 {
    return switch (value) {
        .string => |s| s,
        else => "",
    };
}

fn jsonInt(value: std.json.Value) i64 {
    return switch (value) {
        .integer => |n| n,
        else => 0,
    };
}

fn jsonFloat(value: std.json.Value) f64 {
    return switch (value) {
        .float => |f| f,
        .integer => |n| @floatFromInt(n),
        else => 0,
    };
}

pub fn runFind(io: std.Io, allocator: std.mem.Allocator, args: FindArgs, output: *std.Io.Writer, errors: *std.Io.Writer) !u8 {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const service = try openService(arena, io, args.path);
    var params = Params{ .arena = arena };
    try params.string("query", args.query);
    if (args.mode) |mode| try params.string("mode", mode.label());
    try params.list("roots", args.roots);
    try params.integer("page_size", args.page_size);
    try params.string("cursor", args.cursor);
    return finish(arena, try ops.find(arena, service, params.map, cli_caller), args.json, output, errors, printFind);
}

fn printFind(output: *std.Io.Writer, value: std.json.Value) !void {
    const request = field(value, "request");
    const hits = field(value, "hits").array.items;
    var total: i64 = 0;
    for (field(value, "files").array.items) |file| total += jsonInt(field(file, "hits"));
    try output.print("find: {s} (mode {s}, generation {d}): {d} hits in {d} files", .{
        jsonText(field(request, "query")), jsonText(field(request, "mode")), jsonInt(field(value, "generation")), total, field(value, "files").array.items.len,
    });
    if (field(value, "exact_match") == .bool) try output.print(", exact match {s}", .{if (field(value, "exact_match").bool) "yes" else "no"});
    try output.writeByte('\n');
    const offset: i64 = if (field(request, "cursor") == .string) blk: {
        const cursor = jsonText(field(request, "cursor"));
        const colon = std.mem.indexOfScalar(u8, cursor, ':') orelse break :blk 0;
        break :blk std.fmt.parseInt(i64, cursor[colon + 1 ..], 10) catch 0;
    } else 0;
    for (hits, 0..) |hit, index| {
        try output.print("{d}. {s}/{s}:{d}-{d} score={d:.3}", .{
            offset + @as(i64, @intCast(index)) + 1, jsonText(field(hit, "root_id")), jsonText(field(hit, "path")), jsonInt(field(hit, "start_line")), jsonInt(field(hit, "end_line")), jsonFloat(field(hit, "score")),
        });
        const sections = field(hit, "section_path").array.items;
        if (sections.len > 0) {
            try output.writeAll(" [");
            for (sections, 0..) |part, at| {
                if (at > 0) try output.writeAll(" > ");
                try output.writeAll(jsonText(part));
            }
            try output.writeAll("]");
        }
        try output.writeAll("\n   ");
        for (jsonText(field(hit, "snippet"))) |byte| try output.writeByte(if (byte == '\n' or byte == '\r') ' ' else byte);
        try output.writeByte('\n');
    }
    if (field(value, "next_cursor") == .string) try output.print("next page: --cursor {s}\n", .{jsonText(field(value, "next_cursor"))});
    const pending = jsonInt(field(value, "pending_files"));
    if (pending > 0) try output.print("pending files: {d} (not indexed yet; the answer may be incomplete)\n", .{pending});
    if (field(value, "truncated") == .bool and field(value, "truncated").bool) try output.writeAll("truncated: a file in scope was not indexed in full\n");
}

/// S6-T24: `searchd scan`. The hits go to stdout as `path:line:text` (a
/// root other than `r-legacy` as `root/path`), context lines as
/// `path-line-text` with `--` between groups, as grep prints them; the next
/// page's cursor, a stop for time and the files not searched go to stderr,
/// so stdout holds only lines. `--json` prints the result object.
pub fn runScan(io: std.Io, allocator: std.mem.Allocator, args: ScanArgs, output: *std.Io.Writer, errors: *std.Io.Writer) !u8 {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var params = Params{ .arena = arena };
    try params.string("pattern", args.pattern);
    if (args.regex) try params.string("mode", "regex");
    try params.string("case", args.case);
    if (args.word) try params.map.put(arena, "whole_word", .{ .bool = true });
    try params.list("roots", args.roots);
    try params.string("path_prefix", args.path_prefix);
    try params.string("name_glob", args.glob);
    try params.integer("context_lines", args.context);
    try params.integer("max_hits_per_file", args.max_per_file);
    try params.integer("page_size", args.page_size);
    try params.string("cursor", args.cursor);
    try params.integer("time_budget_ms", args.time_ms);
    const result = if (args.folder) blk: {
        var root = std.Io.Dir.cwd().openDir(io, args.path, .{ .iterate = true }) catch |err| switch (err) {
            error.FileNotFound => return scanFolderUsage(errors, args.path, "no such folder"),
            error.NotDir => return scanFolderUsage(errors, args.path, "not a folder"),
            else => return failedAt(.open_folder, args.path, "", err),
        };
        defer root.close(io);
        break :blk ops.scanFolder(arena, io, root, params.map, args.max_file_bytes orelse apply_module.default_max_file_bytes) catch |err| return failedAt(.read_folder, args.path, "", err);
    } else try ops.scan(arena, try openService(arena, io, args.path), params.map, cli_caller);
    switch (result) {
        .failed => |failure| {
            try errors.print("searchd: {s}: {s}\n", .{ failure.code.ssName(), oneLine(failure.message) });
            return 1;
        },
        .ok => |text| {
            if (args.json) {
                try output.writeAll(text);
                try output.writeByte('\n');
                return 0;
            }
            try printScan(output, errors, try std.json.parseFromSliceLeaky(std.json.Value, arena, text, .{}));
            return 0;
        },
    }
}

fn scanFolderUsage(errors: *std.Io.Writer, folder: []const u8, comptime why: []const u8) !u8 {
    try errors.writeAll("searchd: invalid value for scan --folder <folder>: '");
    for (folder) |byte| try errors.writeByte(if (byte < 0x20 or byte == 0x7f) '?' else byte);
    try errors.writeAll("' (" ++ why ++ ")\n");
    return usage_exit_status;
}

fn printScanLine(output: *std.Io.Writer, hit: std.json.Value, line: std.json.Value, separator: u8) !void {
    const root_id = jsonText(field(hit, "root_id"));
    if (!std.mem.eql(u8, root_id, "r-legacy")) try output.print("{s}/", .{root_id});
    try output.print("{s}{c}{d}{c}{s}\n", .{ jsonText(field(hit, "path")), separator, jsonInt(field(line, "line")), separator, jsonText(field(line, "text")) });
}

fn printScan(output: *std.Io.Writer, errors: *std.Io.Writer, value: std.json.Value) !void {
    const context = jsonInt(field(field(value, "request"), "context_lines")) > 0;
    for (field(value, "hits").array.items, 0..) |hit, index| {
        if (context and index > 0) try output.writeAll("--\n");
        for (field(hit, "before").array.items) |line| try printScanLine(output, hit, line, '-');
        try printScanLine(output, hit, hit, ':');
        for (field(hit, "after").array.items) |line| try printScanLine(output, hit, line, '-');
    }
    if (field(value, "stopped") == .string and std.mem.eql(u8, jsonText(field(value, "stopped")), "time"))
        try errors.writeAll("searchd: scan: the page ran out of --time-ms; the next page continues it\n");
    if (field(value, "next_cursor") == .string) try errors.print("searchd: scan: next page: --cursor {s}\n", .{jsonText(field(value, "next_cursor"))});
    const counts = field(value, "not_scanned");
    const pending = jsonInt(field(value, "pending_files"));
    const not_scanned = jsonInt(field(counts, "too_large")) + jsonInt(field(counts, "unreadable")) + jsonInt(field(counts, "budget_exhausted")) + jsonInt(field(counts, "not_retained"));
    if (pending + not_scanned > 0) try errors.print("searchd: scan: {d} files not searched (pending={d} too_large={d} unreadable={d} budget_exhausted={d} not_retained={d})\n", .{
        pending + not_scanned, pending, jsonInt(field(counts, "too_large")), jsonInt(field(counts, "unreadable")), jsonInt(field(counts, "budget_exhausted")), jsonInt(field(counts, "not_retained")),
    });
}

pub fn runOutline(io: std.Io, allocator: std.mem.Allocator, args: OutlineArgs, output: *std.Io.Writer, errors: *std.Io.Writer) !u8 {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const service = try openService(arena, io, args.path);
    var params = Params{ .arena = arena };
    try params.string("root_id", args.root_id);
    try params.string("path", args.file);
    return finish(arena, try ops.outline(arena, service, params.map, cli_caller), args.json, output, errors, printOutline);
}

fn printOutline(output: *std.Io.Writer, value: std.json.Value) !void {
    const request = field(value, "request");
    try output.print("{s}/{s}: {d} lines, {s}\n", .{ jsonText(field(request, "root_id")), jsonText(field(request, "path")), jsonInt(field(value, "lines")), jsonText(field(value, "chunker")) });
    const front = field(value, "front_matter");
    if (front == .object) {
        try output.print("front matter: lines {d}-{d}", .{ jsonInt(field(front, "start_line")), jsonInt(field(front, "end_line")) });
        var fields = field(front, "fields").object.iterator();
        var first = true;
        while (fields.next()) |entry| {
            try output.print("{s}{s}: {s}", .{ if (first) " (" else ", ", entry.key_ptr.*, jsonText(entry.value_ptr.*) });
            first = false;
        }
        try output.writeAll(if (first) "\n" else ")\n");
    }
    for (field(value, "headings").array.items) |heading| {
        const level: usize = @intCast(@max(1, jsonInt(field(heading, "level"))));
        try output.splatByteAll(' ', 2 * (level - 1));
        try output.splatByteAll('#', level);
        try output.print(" {s} (lines {d}-{d})\n", .{ jsonText(field(heading, "text")), jsonInt(field(heading, "line")), jsonInt(field(heading, "end_line")) });
    }
}

/// S6-T28 (CAP-27): `searchd profile`.
pub fn runProfile(io: std.Io, allocator: std.mem.Allocator, args: OutlineArgs, output: *std.Io.Writer, errors: *std.Io.Writer) !u8 {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const service = try openService(arena, io, args.path);
    var params = Params{ .arena = arena };
    try params.string("root_id", args.root_id);
    try params.string("path", args.file);
    return finish(arena, try ops.profileOf(arena, service, params.map, cli_caller), args.json, output, errors, printProfile);
}

fn printProfile(output: *std.Io.Writer, value: std.json.Value) !void {
    const request = field(value, "request");
    const record = field(value, "profile");
    if (record != .object) {
        try output.print("{s}/{s}: not profiled\n", .{ jsonText(field(request, "root_id")), jsonText(field(request, "path")) });
        return;
    }
    try output.print("{s}/{s}: {s}, {d} bytes, {d} lines\n", .{ jsonText(field(record, "root_id")), jsonText(field(record, "path")), jsonText(field(record, "kind")), jsonInt(field(record, "bytes")), jsonInt(field(record, "lines")) });
    if (field(record, "title") == .string) try output.print("title: {s}\n", .{jsonText(field(record, "title"))});
    try printList(output, "headings", field(record, "headings"), "; ");
    const scripts = field(record, "scripts").array.items;
    if (scripts.len != 0) {
        try output.writeAll("scripts:");
        for (scripts, 0..) |share, k| try output.print("{s} {s} {d}%", .{ if (k == 0) "" else ",", jsonText(field(share, "script")), jsonInt(field(share, "percent")) });
        try output.writeByte('\n');
    }
    try printList(output, "terms", field(record, "terms"), ", ");
    const dates = field(record, "dates");
    if (jsonInt(field(dates, "count")) > 0) try output.print("dates: {d}, {s} to {s}\n", .{ jsonInt(field(dates, "count")), jsonText(field(dates, "earliest")), jsonText(field(dates, "latest")) });
    try printList(output, "months", field(dates, "months"), ", ");
    const numbers = field(record, "numbers");
    try output.print("numbers: {d} plain, {d} amounts\n", .{ jsonInt(field(numbers, "plain")), jsonInt(field(numbers, "amounts")) });
    const table = field(record, "table");
    if (table == .object) try output.print("table: {s}, {d} columns, {d} rows{s}\n", .{ jsonText(field(table, "delimiter")), jsonInt(field(table, "columns")), jsonInt(field(table, "rows")), if (field(table, "header") == .bool and field(table, "header").bool) ", header" else "" });
    if (field(record, "content_hash") == .string) try output.print("content: {s}, {d} copies in scope\n", .{ jsonText(field(record, "content_hash")), jsonInt(field(record, "same_as")) });
}

fn printList(output: *std.Io.Writer, name: []const u8, value: std.json.Value, separator: []const u8) !void {
    if (value != .array or value.array.items.len == 0) return;
    try output.print("{s}: ", .{name});
    for (value.array.items, 0..) |item, k| try output.print("{s}{s}", .{ if (k == 0) "" else separator, jsonText(item) });
    try output.writeByte('\n');
}

/// S6-T28 (CAP-27): `searchd folder-profile`.
pub fn runFolderProfile(io: std.Io, allocator: std.mem.Allocator, args: FolderProfileArgs, output: *std.Io.Writer, errors: *std.Io.Writer) !u8 {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const service = try openService(arena, io, args.path);
    var params = Params{ .arena = arena };
    try params.list("roots", args.roots);
    try params.string("path_prefix", args.prefix);
    return finish(arena, try ops.folderProfile(arena, service, params.map, cli_caller), args.json, output, errors, printFolderProfile);
}

fn printFolderProfile(output: *std.Io.Writer, value: std.json.Value) !void {
    try output.print("{d} files profiled, {d} not profiled\n", .{ jsonInt(field(value, "files")), jsonInt(field(value, "not_profiled")) });
    try output.writeAll("kinds:");
    var kinds = field(value, "kinds").object.iterator();
    var first = true;
    while (kinds.next()) |entry| {
        if (jsonInt(entry.value_ptr.*) == 0) continue;
        try output.print("{s} {s} {d}", .{ if (first) "" else ",", entry.key_ptr.*, jsonInt(entry.value_ptr.*) });
        first = false;
    }
    try output.writeByte('\n');
    for (field(value, "scripts").array.items) |item| try output.print("script {s}: {d} files\n", .{ jsonText(field(item, "script")), jsonInt(field(item, "files")) });
    for (field(value, "folders").array.items) |item| try output.print("folder {s}/{s}: {d} files\n", .{ jsonText(field(item, "root_id")), jsonText(field(item, "folder")), jsonInt(field(item, "files")) });
    const dates = field(value, "dates");
    if (jsonInt(field(dates, "files")) > 0) try output.print("dates: {d} files, {s} to {s}\n", .{ jsonInt(field(dates, "files")), jsonText(field(dates, "earliest")), jsonText(field(dates, "latest")) });
    try printList(output, "terms", field(value, "terms"), ", ");
    const copies = field(value, "copies");
    try output.print("copies: {d} files in {d} groups\n", .{ jsonInt(field(copies, "files")), jsonInt(field(copies, "groups")) });
}

pub fn runReadSpan(io: std.Io, allocator: std.mem.Allocator, args: ReadSpanArgs, output: *std.Io.Writer, errors: *std.Io.Writer) !u8 {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const service = try openService(arena, io, args.path);
    var params = Params{ .arena = arena };
    try params.string("root_id", args.root_id);
    try params.string("path", args.file);
    try params.integer("start_line", args.start);
    try params.integer("end_line", args.end);
    try params.integer("context_lines", args.context);
    return finish(arena, try ops.readSpan(arena, service, params.map, cli_caller), args.json, output, errors, printReadSpan);
}

/// The lines exactly as stored (context included when asked for).
fn printReadSpan(output: *std.Io.Writer, value: std.json.Value) !void {
    try output.writeAll(jsonText(field(value, "context_before")));
    try output.writeAll(jsonText(field(value, "text")));
    try output.writeAll(jsonText(field(value, "context_after")));
}

pub fn runListFiles(io: std.Io, allocator: std.mem.Allocator, args: ListFilesArgs, output: *std.Io.Writer, errors: *std.Io.Writer) !u8 {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const service = try openService(arena, io, args.path);
    var params = Params{ .arena = arena };
    try params.string("root_id", args.root);
    try params.string("path_prefix", args.prefix);
    try params.string("status", args.status);
    try params.integer("page_size", args.page_size);
    try params.string("cursor", args.cursor);
    return finish(arena, try ops.listFiles(arena, service, params.map, cli_caller), args.json, output, errors, printListFiles);
}

fn printListFiles(output: *std.Io.Writer, value: std.json.Value) !void {
    for (field(value, "files").array.items) |file| {
        try output.print("{s}/{s}  {s}  chunks={d}", .{ jsonText(field(file, "root_id")), jsonText(field(file, "path")), jsonText(field(file, "status")), jsonInt(field(file, "chunks")) });
        if (field(file, "chunker") == .string) try output.print("  {s}", .{jsonText(field(file, "chunker"))});
        if (field(file, "size") == .integer) try output.print("  {d} bytes", .{jsonInt(field(file, "size"))});
        try output.writeByte('\n');
    }
    try output.print("{d} files\n", .{jsonInt(field(value, "total"))});
    if (field(value, "next_cursor") == .string) try output.print("next page: --cursor {s}\n", .{jsonText(field(value, "next_cursor"))});
}

pub fn runRoots(io: std.Io, allocator: std.mem.Allocator, args: RootsArgs, output: *std.Io.Writer, errors: *std.Io.Writer) !u8 {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const service = try openService(arena, io, args.path);
    return finish(arena, try ops.visibleRoots(arena, service, .empty, cli_caller), args.json, output, errors, printRoots);
}

fn printRoots(output: *std.Io.Writer, value: std.json.Value) !void {
    for (field(value, "roots").array.items) |root| {
        try output.print("{s}  {s}  {s}  files={d} documents={d} pending={d}\n", .{
            jsonText(field(root, "root_id")), jsonText(field(root, "label")), jsonText(field(root, "kind")), jsonInt(field(root, "files")), jsonInt(field(root, "documents")), jsonInt(field(root, "pending")),
        });
    }
}

pub fn runApply(io: std.Io, allocator: std.mem.Allocator, args: ApplyArgs, output: *std.Io.Writer, errors: *std.Io.Writer) !u8 {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const cwd = std.Io.Dir.cwd();
    const stat = cwd.statFile(io, args.changes, .{}) catch |err| return failedAt(.read_file, args.changes, "", err);
    const size = std.math.cast(usize, stat.size) orelse return failedAt(.read_file, args.changes, "", error.FileTooBig);
    var request_json = cwd.readFile(io, args.changes, try arena.alloc(u8, size)) catch |err| return failedAt(.read_file, args.changes, "", err);
    if (args.expect_generation) |wanted| {
        // The flag sets the request's `expect_generation`; a request that
        // already states another one is refused rather than overridden.
        switch (try ops.parseObject(arena, request_json)) {
            .failed => |failure| return finish(arena, .{ .failed = failure }, args.json, output, errors, printApply),
            .ok => |object| {
                var copy = object;
                if (copy.get("expect_generation")) |stated| {
                    if (stated != .integer or stated.integer != @as(i64, @intCast(wanted))) {
                        try errors.print("searchd: SS_ERR_INVALID_ARGUMENT: --expect-generation {d} differs from the request's expect_generation\n", .{wanted});
                        return 1;
                    }
                }
                try copy.put(arena, "expect_generation", .{ .integer = @intCast(wanted) });
                request_json = try std.json.Stringify.valueAlloc(arena, std.json.Value{ .object = copy }, .{});
            },
        }
    }
    var dir = cwd.createDirPathOpen(io, args.path, .{ .open_options = .{ .iterate = true } }) catch |err| return failedAt(.open_out, args.path, "", err);
    defer dir.close(io);
    // S5-T11: `--filename-index` is the core's `filename_index: true` (what
    // `ss_apply_changes`'s `opts_json` sets); without it `null`, as before.
    const options: apply_module.Options = .{
        .allow_file_reads = args.allow_file_reads,
        .filename_index = if (args.filename_index) true else null,
    };
    const result = ops.applyChanges(arena, io, dir, request_json, options) catch |err| switch (err) {
        // The index exists without the channel: refused under the writer
        // lease before anything is read or written; a usage-class line.
        error.FilenameSettingMismatch => if (args.filename_index) {
            try errors.writeAll("searchd: invalid value for apply --filename-index: the index in '");
            for (args.path) |byte| try errors.writeByte(if (byte < 0x20 or byte == 0x7f) '?' else byte);
            try errors.writeAll("' has no file-name channel, and apply does not add one to an existing index (build a new directory)\n");
            return usage_exit_status;
        } else return err,
        // A channel index under another analyzer: refused as without the
        // flag (the CLI applies with analyzer-v2 only).
        error.FilenameMigrationRequiresNewDirectory => return if (args.filename_index) error.AnalyzerMismatch else err,
        else => return failedAt(.apply_to, args.path, "", err),
    };
    return finish(arena, result, args.json, output, errors, printApply);
}

fn printApply(output: *std.Io.Writer, value: std.json.Value) !void {
    try output.print("applied: generation={d}", .{jsonInt(field(value, "generation"))});
    for ([_][]const u8{ "added", "changed", "removed", "moved", "pending", "unchanged", "too_large", "unreadable", "budget_exhausted", "roots_removed" }) |name| {
        try output.print(" {s}={d}", .{ name, jsonInt(field(value, name)) });
    }
    try output.print(" rejected={d} conflicts={d}", .{ field(value, "rejected").array.items.len, field(value, "conflicts").array.items.len });
    if (field(value, "recovered") == .string) try output.print(" recovered={s}", .{jsonText(field(value, "recovered"))});
    try output.writeByte('\n');
}

pub const ExpandArgs = struct {
    path: []const u8,
    text: []const u8,
    top_k: usize = 10,
    prefix: ?[]const u8 = null,
    alternates: [expansion.max_alternatives][]const u8 = undefined,
    count: usize = 0,
    rules: ?[]const u8 = null,
    vector: ?VectorArgs = null,
};
const VectorArgs = struct { model: []const u8, intent: []const u8, json: []const u8 };

fn parseExpand(p: *Parser) error{Usage}!Command {
    const command = "expand";
    var args = ExpandArgs{
        .path = p.next() orelse return p.missingArgument(command, "<dir>"),
        .text = p.next() orelse return p.missingArgument(command, "<query>"),
    };
    if (!expansion.validText(args.text))
        return p.usage("invalid value for", "expand query", null, " (expected 1–512 bytes of UTF-8 text)");
    while (p.next()) |flag| {
        if (std.mem.eql(u8, flag, "--alternate")) {
            if (args.count == args.alternates.len)
                return p.usage("invalid value for", flag, null, " (at most four alternatives)");
            const alternate = try p.valueOf(flag);
            if (!expansion.validText(alternate))
                return p.usage("invalid value for", flag, null, " (expected 1–512 bytes of UTF-8 text)");
            args.alternates[args.count] = alternate;
            args.count += 1;
        } else if (std.mem.eql(u8, flag, "--rules") and args.rules == null) {
            args.rules = try p.valueOf(flag);
        } else if (std.mem.eql(u8, flag, "--path-prefix") and args.prefix == null) {
            args.prefix = try p.valueOf(flag);
            if (!expansion.validText(args.prefix.?))
                return p.usage("invalid value for", flag, null, " (expected a nonempty UTF-8 path prefix)");
        } else if (std.mem.eql(u8, flag, "--top-k")) {
            args.top_k = try p.ranged(flag, 1, expansion.max_top_k);
        } else if (std.mem.eql(u8, flag, "--mini-vector") and args.vector == null) {
            args.vector = .{
                .model = try p.valueOf(flag),
                .intent = try p.valueOf(flag),
                .json = try p.valueOf(flag),
            };
            if (!expansion.validText(args.vector.?.model) or !expansion.validText(args.vector.?.intent) or args.vector.?.json.len > 16384)
                return p.usage("invalid value for", flag, null, " (invalid model, intent or vector size)");
        } else return p.usage("unknown or repeated flag for", command, flag, " (see searchd --help)");
    }
    if (args.vector != null and args.rules == null)
        return p.usage("missing argument", "--rules", null, " (required with --mini-vector)");
    return .{ .expand = args };
}

const RewriteTable = struct {
    version: u32,
    model: ?[]const u8 = null,
    dimensions: usize = 0,
    minimum: f64 = 0.90,
    margin: f64 = 0.025,
    rows: []const Row,
    const Row = struct {
        query: []const u8,
        kind: enum { query, token } = .query,
        alternatives: []const []const u8,
        intent: []const u8 = "",
        vector: []const f32 = &.{},
    };
};

fn rewriteAlternatives(io: std.Io, arena: std.mem.Allocator, args: ExpandArgs, rules: []const u8, fallback: *[expansion.max_alternatives]expansion.Alternative) ![]const expansion.Alternative {
    const data = std.Io.Dir.cwd().readFileAlloc(io, rules, arena, .limited(4 * 1024 * 1024)) catch |err|
        return failedAt(.read_file, rules, "", err);
    const table = try std.json.parseFromSliceLeaky(RewriteTable, arena, data, .{});
    if (table.version != 1 or table.rows.len > expansion.max_rows or table.dimensions > expansion.max_dimensions or
        !std.math.isFinite(table.minimum) or table.minimum < 0 or table.minimum > 1 or
        !std.math.isFinite(table.margin) or table.margin <= 0 or table.margin > 1) return error.InvalidRewriteTable;

    var exact: ?usize = null;
    for (table.rows, 0..) |row, i| {
        if (!expansion.validText(row.query) or row.alternatives.len == 0 or row.alternatives.len > fallback.len or
            (row.intent.len != 0 and !expansion.validText(row.intent))) return error.InvalidRewriteTable;
        for (row.alternatives) |alternative| if (!expansion.validText(alternative)) return error.InvalidRewriteTable;
        if (row.kind == .query and std.mem.eql(u8, args.text, row.query) and matchesIntent(args.vector, row.intent))
        {
            if (exact != null) return error.AmbiguousRewriteRule;
            exact = i;
        }
    }
    if (exact) |i| return copyAlternatives(table.rows[i], fallback, .rule);

    // Rewrite one explicitly approved token at a time and keep every other
    // byte of the input. Never form a Cartesian product of alternatives.
    var tokens = std.mem.tokenizeAny(u8, args.text, " \t\r\n");
    var count: usize = 0;
    while (tokens.next()) |token| {
        for (table.rows) |row| {
            if (row.kind != .token or !matchesIntent(args.vector, row.intent) or !std.mem.eql(u8, token, row.query)) continue;
            const start = @intFromPtr(token.ptr) - @intFromPtr(args.text.ptr);
            for (row.alternatives) |replacement| {
                if (std.mem.eql(u8, token, replacement)) continue;
                if (args.text.len - token.len + replacement.len > expansion.max_text_bytes) continue;
                var buffer: [expansion.max_text_bytes]u8 = undefined;
                const rewritten = try std.fmt.bufPrint(&buffer, "{s}{s}{s}", .{
                    args.text[0..start], replacement, args.text[start + token.len ..],
                });
                for (fallback[0..count]) |existing| {
                    if (std.mem.eql(u8, existing.text, rewritten)) break;
                } else {
                    fallback[count] = .{ .text = try arena.dupe(u8, rewritten), .origin = .rule };
                    count += 1;
                    if (count == fallback.len) return fallback[0..count];
                }
            }
        }
    }
    if (count != 0) return fallback[0..count];

    const request = args.vector orelse return &.{};
    if (table.model == null or !std.mem.eql(u8, table.model.?, request.model) or table.dimensions == 0)
        return error.RewriteModelMismatch;
    const input = try std.json.parseFromSliceLeaky([]const f32, arena, request.json, .{});
    var packed_query: [expansion.max_dimensions]i8 = undefined;
    try expansion.quantize(input, packed_query[0..table.dimensions]);

    // Only rows in the supplied intent partition are packed or considered.
    const packed_rows = try arena.alloc(i8, table.rows.len * table.dimensions);
    const rows = try arena.alloc(expansion.PackedRow, table.rows.len);
    for (table.rows, rows, 0..) |row, *dst, i| {
        dst.* = .{ .intent = row.intent, .vector = &.{} };
        if (row.kind != .query or row.vector.len == 0 or !std.mem.eql(u8, row.intent, request.intent)) continue;
        const v = packed_rows[i * table.dimensions ..][0..table.dimensions];
        try expansion.quantize(row.vector, v);
        dst.vector = v;
    }
    const winner = expansion.nearest(packed_query[0..table.dimensions], request.intent, rows, table.minimum, table.margin) orelse return &.{};
    return copyAlternatives(table.rows[winner.row], fallback, .local_vector);
}

fn matchesIntent(request: ?VectorArgs, intent: []const u8) bool {
    return intent.len == 0 or (request != null and std.mem.eql(u8, request.?.intent, intent));
}

fn copyAlternatives(row: RewriteTable.Row, out: *[expansion.max_alternatives]expansion.Alternative, origin: expansion.Origin) []const expansion.Alternative {
    for (row.alternatives, out[0..row.alternatives.len]) |text, *alternate| alternate.* = .{ .text = text, .origin = origin };
    return out[0..row.alternatives.len];
}

const RuleFallback = struct {
    io: std.Io,
    arena: std.mem.Allocator,
    args: ExpandArgs,
    failed: bool = false,

    fn load(context: *anyopaque, out: *[expansion.max_alternatives]expansion.Alternative) anyerror![]const expansion.Alternative {
        const self: *RuleFallback = @ptrCast(@alignCast(context));
        return rewriteAlternatives(self.io, self.arena, self.args, self.args.rules.?, out) catch |err| {
            self.failed = true;
            return err;
        };
    }
};

pub fn runExpand(io: std.Io, allocator: std.mem.Allocator, args: ExpandArgs, output: *std.Io.Writer, errors: *std.Io.Writer) !u8 {
    var arena_state = std.heap.ArenaAllocator.init(allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var dir = std.Io.Dir.cwd().openDir(io, args.path, .{}) catch |err| return failedAt(.open_index, args.path, "", err);
    defer dir.close(io);
    const engine = snapshot_open.open(arena, io, dir) catch |err| return failedAt(.open_index, args.path, "", err);
    var alternate_storage: [expansion.max_alternatives]expansion.Alternative = undefined;
    for (args.alternates[0..args.count], alternate_storage[0..args.count]) |text, *item|
        item.* = .{ .text = text, .origin = .supplied };
    var provider: RuleFallback = .{ .io = io, .arena = arena, .args = args };
    var storage: [expansion.max_top_k]expansion.Hit = undefined;
    // This command returns body evidence, not navigation from a filename.
    // Leave title unset so path-only terms cannot create passage hits.
    const hits = expansion.run(engine, arena, args.text, alternate_storage[0..args.count], if (args.rules != null) .{ .context = &provider, .load = RuleFallback.load } else null, .{
        .top_k = args.top_k,
        .path_prefix = args.prefix,
    }, &storage) catch |err| {
        if (!provider.failed) return err;
        try errors.print("searchd: expand: rewrite configuration refused ({s})\n", .{@errorName(err)});
        return 1;
    };
    var json = std.json.Stringify{ .writer = output };
    try json.beginObject();
    try json.objectField("schema");
    try json.write("search-simpli.expansion.v1");
    try json.objectField("query");
    try json.write(args.text);
    try json.objectField("generation");
    try json.write(engine.generation);
    try json.objectField("evidence");
    try json.beginArray();
    for (hits) |hit| {
        const evidence = engine.evidence(hit.result);
        try json.write(.{
            .chunk_id = evidence.chunk_id,
            .path = evidence.path,
            .start_line = evidence.start_line,
            .end_line = evidence.end_line,
            .content = evidence.content,
            .origin = @tagName(hit.origin),
            .matched_query = hit.matched_query,
            .lexical_score = evidence.lexical_score,
        });
    }
    try json.endArray();
    try json.endObject();
    try output.writeByte('\n');
    return 0;
}
