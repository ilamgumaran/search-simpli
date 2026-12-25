//! `apply_changes`: host-fed changes in the core (S3-T3 ruling 2, CAP-19
//! FR-20/FR-21, `docs/folder-knowledge-implementation.md` section 6,
//! `docs/incremental-indexing.md`). One request names roots and a batch of
//! changes (`add | change | remove | move | pending | remove_root`); the
//! engine validates the whole request, applies the changes in array order
//! per `(root_id, path)`, pairs equal-content removes and adds into moves,
//! and publishes exactly one new generation through the existing atomic path
//! (`lifecycle.publishLeasedKeepingWithSource`: documents, lexical and source
//! sections bound by the manifest, and the recovery-state section), then
//! writes `INDEX-STATE.json` as a version 3 pointer to that section (S4-T4).
//! Unless the generation it would publish differs from the current one only
//! in its number and what carries it (S6-T56, CAP-28, `keepsGeneration`):
//! then it writes nothing, prunes nothing and reports `"published":false`
//! with the generation that stays current.
//!
//! `index_folder` (`indexer.zig`) is a walk that builds a batch of `walk`
//! changes for its one `local` root and calls `applyBatch`, so one code path
//! writes every generation.
//!
//! Whole-request refusals publish nothing and leave every file untouched:
//! `invalid_argument` for a malformed request (unknown field, a forged
//! `principal_labels`, an unsafe path, a bad root, content fields that are
//! not exactly one strict `content_base64` or one confined `file`), a stale
//! `expect_generation` (`"stale: generation is M"`, checked before anything
//! else), a `file` outside its declared local root, under a symlink, or with
//! file reads disabled; `capacity` for more than 10,000 changes or more than
//! `max_total_bytes` of content. Per-change outcomes are reported and the
//! rest of the batch is published: `rejected` (`hash_mismatch`,
//! `size_mismatch`, `invalid_utf8`, `move_source_unknown`, `root_removed`,
//! `path_collides_with_root`), `too_large` (the file's chunks are dropped,
//! S1-T4), `unreadable` and `budget_exhausted` (its previous chunks are kept).
const std = @import("std");
const analysis = @import("analysis.zig");
const chunker = @import("chunker.zig");
const engine_module = @import("engine.zig");
const generation_alloc = @import("generation_alloc.zig");
const hybrid = @import("hybrid.zig");
const incremental_state = @import("incremental_state.zig");
const indexer = @import("indexer.zig");
const lexical_segment = @import("lexical_segment.zig");
const lexical_build = @import("lexical_build.zig");
const lifecycle = @import("lifecycle.zig");
const manifest = @import("manifest.zig");
const postings = @import("postings.zig");
const profile = @import("profile");
const profile_section = @import("profile_section.zig");
const publication = @import("publication.zig");
const scope = @import("scope.zig");
const segment = @import("segment.zig");
const snapshot_open = @import("snapshot_open.zig");
const source = @import("source.zig");
const segment_v5 = @import("segment_v5.zig");
const source_v2 = @import("source_v2.zig");
const write_scratch = @import("write_scratch.zig");

pub const max_changes: usize = 10_000;
pub const default_max_file_bytes: u64 = 10 * 1024 * 1024;
pub const default_max_total_bytes: u64 = 512 * 1024 * 1024;
pub const max_path_bytes: usize = 4096;
pub const max_root_id_bytes: usize = 64;
comptime {
    // Rework 3, ruling V1: the profile section's reader refuses a record path
    // longer than the engine writes anywhere.
    std.debug.assert(profile_section.max_record_path_bytes == max_root_id_bytes + 1 + max_path_bytes);
}
pub const max_labels: usize = 64;
pub const max_label_bytes: usize = 256;

pub const Op = enum { add, change, remove, move, pending, remove_root };

pub const Content = union(enum) {
    none,
    /// Decoded `content_base64`.
    bytes: []const u8,
    /// An absolute path under the change's declared `local` root.
    file: []const u8,
    /// `index_folder`'s walk: a path relative to the walked folder (trusted:
    /// it came from the engine's own directory walk).
    walk: struct { dir: std.Io.Dir, sub_path: []const u8 },
};

pub const Change = struct {
    op: Op,
    root_id: []const u8,
    path: []const u8 = "",
    moved_from: ?[]const u8 = null,
    size: ?u64 = null,
    mtime_ms: ?i64 = null,
    /// Lowercase hex, when the host supplied one.
    sha256: ?[64]u8 = null,
    content: Content = .none,
    required_labels: []const []const u8 = &.{},
};

pub const RootDecl = struct {
    root_id: []const u8,
    label: ?[]const u8 = null,
    kind: ?[]const u8 = null,
    required_labels: ?[]const []const u8 = null,
    retain_source: ?bool = null,
    /// The absolute folder of a `local` root, required for `file` changes.
    path: ?[]const u8 = null,
};

pub const Batch = struct {
    expect_generation: ?u64 = null,
    roots: []const RootDecl = &.{},
    changes: []const Change = &.{},
};

pub const Options = struct {
    filename_index: ?bool = null,
    /// S6-T28 (CAP-27): write the profile section. Every published build and
    /// update does; `buildDetached` (`searchd search`, never published) does not.
    profile: bool = true,
    /// S6-T28 ruling P12: a walk records each file's modification time.
    /// False records none, as every writer before did (the compatibility
    /// tests reproduce that writer's bytes with it).
    walk_mtimes: bool = true,
    write_roots: ?[]const []const u8 = null,
    write_labels: ?[]const []const u8 = null,
    analyzer: indexer.AnalyzerId = .v2,
    max_chars: usize = chunker.default_max_chars,
    overlap_lines: usize = chunker.default_overlap_lines,
    max_file_bytes: u64 = default_max_file_bytes,
    max_total_bytes: u64 = default_max_total_bytes,
    /// `file` changes are refused unless the engine was opened with file
    /// reads enabled (`--allow-file-reads`, section 6).
    allow_file_reads: bool = false,
    keep_generations: ?usize = null,
    /// `origin` written for roots this request declares.
    origin: []const u8 = "host",
    /// `index_folder`'s walk sets the next four.
    /// `.reject`: content over `max_total_bytes` refuses the request
    /// (section 6). `.exhaust`: files past the budget are left for a later
    /// run and reported `budget_exhausted` (S1-T5).
    budget: enum { reject, exhaust } = .reject,
    detect_renames: bool = true,
    /// The batch names every file of this root: a file of it that no
    /// change names is removed (`index_folder`'s walk).
    complete_root: ?[]const u8 = null,
    /// Ignore the current generation and state (a full rebuild).
    fresh: bool = false,
    generation: ?u64 = null,
    /// S6-T23 (CAP-24 FR-34, FR-36): the batch is a walk under
    /// `text-sniff-v1`: a `walk` change outside the 19 known names whose
    /// bytes sniff binary is not indexed (`Report.walk_binary`), and the
    /// manifest meta records the rule (`readable`). A known name is read by
    /// valid UTF-8 alone. Host batches leave it false: the host chooses.
    readable: bool = false,
    /// Test hook (ruling 4, crash recovery): fail after the manifest is
    /// published and before `INDEX-STATE.json` is written.
    fail_after_publish: bool = false,
    /// S6-T34 step 3, test hook: decode a `HYBLEX04` previous lexical section
    /// whole and merge it with `mergeCarried`, the reference path, instead of
    /// the streamed merge. Both write the same bytes.
    decode_previous_lexical: bool = false,
};

pub const PathRef = struct { root_id: []const u8, path: []const u8 };
pub const Rejected = struct { root_id: []const u8, path: []const u8, reason: []const u8 };
pub const Conflict = struct { root_id: []const u8, path: []const u8, replaced: Op, by: Op };
pub const MovePair = struct { from: []const u8, to: []const u8 };
pub const AmbiguousMove = struct {
    root_id: []const u8,
    sha256: []const u8,
    from: []const []const u8,
    to: []const []const u8,
    pairs: []const MovePair,
};

pub const Report = struct {
    generation: u64,
    analyzer_id: []const u8,
    added: usize = 0,
    changed: usize = 0,
    removed: usize = 0,
    moved: usize = 0,
    pending: usize = 0,
    unchanged: usize = 0,
    too_large_paths: []const PathRef = &.{},
    unreadable_paths: []const PathRef = &.{},
    budget_exhausted_paths: []const PathRef = &.{},
    /// S6-T23: `walk` changes outside the known names whose bytes the sniff
    /// found binary on reading them (`Options.readable`); not indexed, a
    /// previous version removed.
    walk_binary: usize = 0,
    rejected: []const Rejected = &.{},
    conflicts: []const Conflict = &.{},
    ambiguous_moves: []const AmbiguousMove = &.{},
    roots_removed: usize = 0,
    bytes_read: u64 = 0,
    ms: u64 = 0,
    documents: usize = 0,
    terms: usize = 0,
    postings: usize = 0,
    pruned_files: usize = 0,
    prune_failures: usize = 0,
    recovered: ?[]const u8 = null,
    /// S6-T56 (CAP-28): the update changed nothing, so it kept the current generation and wrote
    /// nothing; `generation` is the one that stays current. Reported as `"published": false`,
    /// and in no other report.
    kept: bool = false,
};

pub const Outcome = union(enum) {
    ok: Report,
    failed: source.Failure,
};

pub const ParseResult = union(enum) {
    ok: Batch,
    failed: source.Failure,
};

fn failure(allocator: std.mem.Allocator, code: source.Code, comptime format: []const u8, args: anytype) !source.Failure {
    return .{ .code = code, .message = try std.fmt.allocPrint(allocator, format, args) };
}

// ------------------------------------------------------------ validation ---

pub fn validRootId(id: []const u8) bool {
    if (id.len == 0 or id.len > max_root_id_bytes) return false;
    if (std.mem.eql(u8, id, ".") or std.mem.eql(u8, id, "..")) return false;
    for (id) |byte| {
        if (!(std.ascii.isAlphanumeric(byte) or byte == '-' or byte == '_' or byte == '.')) return false;
    }
    return true;
}

/// Section 5: root-relative POSIX, no `..` (nor `.` or empty component), no
/// leading or trailing `/`, no NUL, no line break, valid UTF-8, bounded.
pub fn validRelativePath(path: []const u8) bool {
    if (path.len == 0 or path.len > max_path_bytes) return false;
    if (!std.unicode.utf8ValidateSlice(path)) return false;
    if (std.mem.indexOfAny(u8, path, "\x00\r\n") != null) return false;
    var parts = std.mem.splitScalar(u8, path, '/');
    while (parts.next()) |part| {
        if (part.len == 0 or std.mem.eql(u8, part, ".") or std.mem.eql(u8, part, "..")) return false;
    }
    return true;
}

fn validLabels(labels: []const []const u8) bool {
    if (labels.len > max_labels) return false;
    for (labels, 0..) |label, index| {
        if (label.len == 0 or label.len > max_label_bytes or std.mem.indexOfAny(u8, label, "\x00\r\n") != null) return false;
        if (!std.unicode.utf8ValidateSlice(label)) return false;
        for (labels[0..index]) |earlier| if (std.mem.eql(u8, earlier, label)) return false;
    }
    return true;
}

fn validKind(kind: []const u8) bool {
    return std.mem.eql(u8, kind, "local") or std.mem.eql(u8, kind, "icloud") or std.mem.eql(u8, kind, "host");
}

/// Section 4's per-kind default: retained for `host` and `icloud` roots, not
/// for `local` roots the engine may re-open.
pub fn defaultRetain(kind: []const u8) bool {
    return !std.mem.eql(u8, kind, "local");
}

// --------------------------------------------------------------- parsing ---

const request_fields = [_][]const u8{ "expect_generation", "roots", "changes" };
const root_fields = [_][]const u8{ "root_id", "label", "kind", "required_labels", "retain_source", "path" };

fn fieldAllowed(name: []const u8, allowed: []const []const u8) bool {
    for (allowed) |candidate| if (std.mem.eql(u8, candidate, name)) return true;
    return false;
}

fn opFields(op: Op) []const []const u8 {
    return switch (op) {
        .add, .change => &.{ "op", "root_id", "path", "size", "mtime_ms", "sha256", "content_base64", "file", "required_labels" },
        .remove => &.{ "op", "root_id", "path" },
        .move => &.{ "op", "root_id", "path", "moved_from", "size", "mtime_ms" },
        .pending => &.{ "op", "root_id", "path", "size", "mtime_ms", "required_labels" },
        .remove_root => &.{ "op", "root_id" },
    };
}

fn checkFields(allocator: std.mem.Allocator, object: std.json.ObjectMap, allowed: []const []const u8, where: []const u8) !?source.Failure {
    var it = object.iterator();
    while (it.next()) |entry| {
        const name = entry.key_ptr.*;
        if (std.mem.eql(u8, name, "principal_labels")) {
            return try failure(allocator, .invalid_argument, "principal_labels are not accepted in {s}: the scope comes from the trusted caller", .{where});
        }
        if (!fieldAllowed(name, allowed)) return try failure(allocator, .invalid_argument, "unknown field in {s}: {s}", .{ where, name });
    }
    return null;
}

fn keep(allocator: std.mem.Allocator, text: []const u8) ![]const u8 {
    return allocator.dupe(u8, text);
}

fn stringValue(value: ?std.json.Value) ?[]const u8 {
    const v = value orelse return null;
    return if (v == .string) v.string else null;
}

fn parseLabelArray(allocator: std.mem.Allocator, value: std.json.Value) !?[]const []const u8 {
    if (value != .array) return null;
    const labels = try allocator.alloc([]const u8, value.array.items.len);
    for (value.array.items, labels) |item, *label| {
        if (item != .string) return null;
        label.* = try keep(allocator, item.string);
    }
    if (!validLabels(labels)) return null;
    return labels;
}

fn parseHex(text: []const u8) ?[64]u8 {
    if (text.len != 64) return null;
    var out: [64]u8 = undefined;
    for (text, &out) |byte, *slot| {
        slot.* = switch (byte) {
            '0'...'9', 'a'...'f' => byte,
            'A'...'F' => byte + 32,
            else => return null,
        };
    }
    return out;
}

/// Strict base64 (RFC 4648 standard alphabet, padded, no whitespace,
/// canonical trailing bits): the input must equal the encoding of what it
/// decodes to.
pub fn decodeStrictBase64(allocator: std.mem.Allocator, text: []const u8) !?[]u8 {
    const decoder = std.base64.standard.Decoder;
    if (text.len % 4 != 0) return null;
    const size = decoder.calcSizeForSlice(text) catch return null;
    const out = try allocator.alloc(u8, size);
    decoder.decode(out, text) catch {
        allocator.free(out);
        return null;
    };
    // S6-T36: the re-encoding is compared a block at a time on the stack, so
    // no second block of the encoded size is asked of `allocator` (an arena
    // keeps it to the end of the call). A block is a multiple of three input
    // bytes, so only the last one is padded, as the whole encoding is.
    const block_in = 3 * 256;
    var again: [4 * 256]u8 = undefined;
    var at: usize = 0;
    while (at < out.len) {
        const piece = out[at..@min(at + block_in, out.len)];
        const encoded = std.base64.standard.Encoder.encode(&again, piece);
        if (!std.mem.eql(u8, encoded, text[at / 3 * 4 ..][0..encoded.len])) {
            allocator.free(out);
            return null;
        }
        at += piece.len;
    }
    return out;
}

/// The decoded size of a strict base64 string of this length, for the batch
/// cap check before anything is decoded (an upper bound; exact when padded).
fn decodedSizeBound(text: []const u8) u64 {
    return std.base64.standard.Decoder.calcSizeForSlice(text) catch (text.len / 4) * 3;
}

/// Parse a request (section 6). A JSON syntax error fails at once; every
/// other refusal is returned through `Parsed.deferred` so that the caller
/// can check `expect_generation` first.
pub const Parsed = struct {
    batch: Batch,
    deferred: ?source.Failure = null,
};

pub const ParseOutcome = union(enum) {
    ok: Parsed,
    failed: source.Failure,
};

pub fn parseRequest(allocator: std.mem.Allocator, request_json: []const u8, options: Options) !ParseOutcome {
    // The JSON tree lives in its own arena, released before the batch is
    // applied: every string the batch keeps is copied out (`keep`) and the
    // content is decoded into `allocator` (NFR-12's memory bound).
    var tree_arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer tree_arena.deinit();
    const value = std.json.parseFromSliceLeaky(std.json.Value, tree_arena.allocator(), request_json, .{ .duplicate_field_behavior = .@"error" }) catch |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        else => return .{ .failed = try failure(allocator, .invalid_argument, "request is not valid JSON: {s}", .{@errorName(err)}) },
    };
    if (value != .object) return .{ .failed = try failure(allocator, .invalid_argument, "request must be a JSON object", .{}) };
    var parsed = Parsed{ .batch = .{} };
    const object = value.object;
    if (object.get("expect_generation")) |g| {
        switch (g) {
            .integer => |n| if (n >= 0) {
                parsed.batch.expect_generation = @intCast(n);
            } else {
                return .{ .failed = try failure(allocator, .invalid_argument, "expect_generation must be a non-negative integer", .{}) };
            },
            .null => {},
            else => return .{ .failed = try failure(allocator, .invalid_argument, "expect_generation must be a non-negative integer", .{}) },
        }
    }
    parsed.deferred = try parseBody(allocator, object, options, &parsed.batch);
    return .{ .ok = parsed };
}

fn parseBody(allocator: std.mem.Allocator, object: std.json.ObjectMap, options: Options, batch: *Batch) !?source.Failure {
    if (try checkFields(allocator, object, &request_fields, "the request")) |f| return f;
    const changes_value = object.get("changes") orelse return try failure(allocator, .invalid_argument, "changes is required", .{});
    if (changes_value != .array) return try failure(allocator, .invalid_argument, "changes must be an array", .{});
    if (changes_value.array.items.len > max_changes) {
        return try failure(allocator, .capacity, "{d} changes is over the {d}-change batch cap", .{ changes_value.array.items.len, max_changes });
    }

    var roots = std.ArrayList(RootDecl).empty;
    if (object.get("roots")) |roots_value| {
        if (roots_value != .array) return try failure(allocator, .invalid_argument, "roots must be an array", .{});
        for (roots_value.array.items, 0..) |item, index| {
            if (item != .object) return try failure(allocator, .invalid_argument, "roots[{d}] must be an object", .{index});
            if (try checkFields(allocator, item.object, &root_fields, "a root")) |f| return f;
            const id = stringValue(item.object.get("root_id")) orelse return try failure(allocator, .invalid_argument, "roots[{d}].root_id is required", .{index});
            if (!validRootId(id)) return try failure(allocator, .invalid_argument, "invalid root_id: {s}", .{id});
            if (scope.isLegacy(id)) return try failure(allocator, .invalid_argument, "root_id {s} is reserved for index_folder", .{id});
            var decl = RootDecl{ .root_id = try keep(allocator, id) };
            if (item.object.get("label")) |v| {
                const text = stringValue(v) orelse return try failure(allocator, .invalid_argument, "roots[{d}].label must be a string", .{index});
                if (text.len == 0 or text.len > max_label_bytes or std.mem.indexOfAny(u8, text, "\x00\r\n") != null)
                    return try failure(allocator, .invalid_argument, "invalid label for root {s}", .{id});
                decl.label = try keep(allocator, text);
            }
            if (item.object.get("kind")) |v| {
                const text = stringValue(v) orelse "";
                if (!validKind(text)) return try failure(allocator, .invalid_argument, "kind of root {s} must be local, icloud or host", .{id});
                decl.kind = try keep(allocator, text);
            }
            if (item.object.get("required_labels")) |v| {
                decl.required_labels = (try parseLabelArray(allocator, v)) orelse
                    return try failure(allocator, .invalid_argument, "invalid required_labels for root {s}", .{id});
            }
            if (item.object.get("retain_source")) |v| {
                if (v != .bool) return try failure(allocator, .invalid_argument, "retain_source of root {s} must be a boolean", .{id});
                decl.retain_source = v.bool;
            }
            if (item.object.get("path")) |v| {
                const text = stringValue(v) orelse return try failure(allocator, .invalid_argument, "path of root {s} must be a string", .{id});
                if (!validAbsolutePath(text)) return try failure(allocator, .invalid_argument, "path of root {s} must be an absolute path without . or .. components", .{id});
                decl.path = try keep(allocator, text);
            }
            for (roots.items) |earlier| if (std.mem.eql(u8, earlier.root_id, id))
                return try failure(allocator, .invalid_argument, "root {s} is declared twice", .{id});
            try roots.append(allocator, decl);
        }
    }
    batch.roots = try roots.toOwnedSlice(allocator);

    var total: u64 = 0;
    const changes = try allocator.alloc(Change, changes_value.array.items.len);
    for (changes_value.array.items, changes, 0..) |item, *change, index| {
        if (item != .object) return try failure(allocator, .invalid_argument, "changes[{d}] must be an object", .{index});
        const o = item.object;
        const op_text = stringValue(o.get("op")) orelse return try failure(allocator, .invalid_argument, "changes[{d}].op is required", .{index});
        const op = std.meta.stringToEnum(Op, op_text) orelse return try failure(allocator, .invalid_argument, "changes[{d}].op is not one of add, change, remove, move, pending, remove_root: {s}", .{ index, op_text });
        if (try checkFields(allocator, o, opFields(op), "a change")) |f| return f;
        const root_id = stringValue(o.get("root_id")) orelse return try failure(allocator, .invalid_argument, "changes[{d}].root_id is required", .{index});
        if (!validRootId(root_id)) return try failure(allocator, .invalid_argument, "invalid root_id: {s}", .{root_id});
        change.* = .{ .op = op, .root_id = try keep(allocator, root_id) };
        if (op != .remove_root) {
            const path = stringValue(o.get("path")) orelse return try failure(allocator, .invalid_argument, "changes[{d}].path is required", .{index});
            if (!validRelativePath(path)) return try failure(allocator, .invalid_argument, "changes[{d}].path is not a safe root-relative path", .{index});
            change.path = try keep(allocator, path);
        }
        if (o.get("size")) |v| {
            if (v != .integer or v.integer < 0) return try failure(allocator, .invalid_argument, "changes[{d}].size must be a non-negative integer", .{index});
            change.size = @intCast(v.integer);
        }
        if (o.get("mtime_ms")) |v| switch (v) {
            .integer => |n| change.mtime_ms = n,
            .null => {},
            else => return try failure(allocator, .invalid_argument, "changes[{d}].mtime_ms must be an integer", .{index}),
        };
        if (o.get("required_labels")) |v| {
            change.required_labels = (try parseLabelArray(allocator, v)) orelse
                return try failure(allocator, .invalid_argument, "changes[{d}].required_labels is invalid", .{index});
        }
        switch (op) {
            .move => {
                const from = stringValue(o.get("moved_from")) orelse return try failure(allocator, .invalid_argument, "changes[{d}].moved_from is required", .{index});
                if (!validRelativePath(from)) return try failure(allocator, .invalid_argument, "changes[{d}].moved_from is not a safe root-relative path", .{index});
                if (std.mem.eql(u8, from, change.path)) return try failure(allocator, .invalid_argument, "changes[{d}] moves a path onto itself", .{index});
                change.moved_from = try keep(allocator, from);
            },
            .add, .change => {
                const has_content = o.get("content_base64") != null;
                const has_file = o.get("file") != null;
                if (has_content == has_file) return try failure(allocator, .invalid_argument, "changes[{d}] needs exactly one of content_base64 or file", .{index});
                if (o.get("sha256")) |v| {
                    const text = stringValue(v) orelse "";
                    change.sha256 = parseHex(text) orelse return try failure(allocator, .invalid_argument, "changes[{d}].sha256 must be 64 hex digits", .{index});
                }
                if (has_content) {
                    const text = stringValue(o.get("content_base64")) orelse return try failure(allocator, .invalid_argument, "changes[{d}].content_base64 must be a string", .{index});
                    const bound = decodedSizeBound(text);
                    // A file over max_file_bytes is not decoded: it is reported too_large.
                    if (bound <= options.max_file_bytes) {
                        total += bound;
                        if (total > options.max_total_bytes) {
                            return try failure(allocator, .capacity, "content over the {d}-byte batch cap", .{options.max_total_bytes});
                        }
                    }
                    const decoded = (try decodeStrictBase64(allocator, text)) orelse
                        return try failure(allocator, .invalid_argument, "changes[{d}].content_base64 is not strict base64", .{index});
                    change.content = .{ .bytes = decoded };
                } else {
                    if (!options.allow_file_reads) return try failure(allocator, .invalid_argument, "changes[{d}] uses file, but file reads are not enabled", .{index});
                    const text = stringValue(o.get("file")) orelse return try failure(allocator, .invalid_argument, "changes[{d}].file must be a string", .{index});
                    if (!validAbsolutePath(text)) return try failure(allocator, .invalid_argument, "changes[{d}].file must be an absolute path without . or .. components", .{index});
                    if (change.sha256 == null) return try failure(allocator, .invalid_argument, "changes[{d}].sha256 is required with file", .{index});
                    change.content = .{ .file = try keep(allocator, text) };
                }
            },
            else => {},
        }
    }
    batch.changes = changes;
    return null;
}

fn validAbsolutePath(path: []const u8) bool {
    if (path.len < 2 or path[0] != '/' or path.len > max_path_bytes) return false;
    if (std.mem.indexOfAny(u8, path, "\x00\r\n") != null) return false;
    var parts = std.mem.splitScalar(u8, path[1..], '/');
    while (parts.next()) |part| {
        if (std.mem.eql(u8, part, ".") or std.mem.eql(u8, part, "..")) return false;
    }
    return true;
}

// ----------------------------------------------------------- the working table ---

const Cause = enum { removed, too_large, moved, root };

const File = struct {
    root_id: []const u8,
    rel: []const u8,
    record: []const u8,
    status: incremental_state.Status,
    hash: []const u8,
    size: ?u64,
    mtime_ms: ?i64,
    labels: []const []const u8,
    chunker: ?[]const u8,
    /// Set by a move in this batch: the root-relative source path.
    moved_from: ?[]const u8 = null,
    /// `moved_from` as the state recorded it (kept while the file is not
    /// changed again).
    recorded_moved_from: ?[]const u8 = null,
    /// The previous generation's record path whose chunks (and retained
    /// bytes) this file carries; null when it has none to carry.
    prev_record: ?[]const u8,
    /// Bytes to chunk afresh (an add/change whose content changed).
    fresh: ?[]const u8 = null,
    /// Bytes read this run for a file whose content did not change, kept as
    /// the retained source.
    read: ?[]const u8 = null,
    /// The change in this batch set it pending.
    pending_set: bool = false,
    /// Carried because its change could not be applied (unreadable, budget).
    carried_after_failure: bool = false,
    /// Came from an add/change (rename-detection candidate when new).
    from_content: bool = false,
    /// S4-T16 ruling 3: this file's position in `Work.order` when the
    /// previous state put it there (`no_order` otherwise). A copy of the
    /// struct under another key keeps the number; `orderedFiles` trusts it
    /// only while `record` is the very slice `Work.order` holds there.
    order: u32 = no_order,
};

const no_order = std.math.maxInt(u32);

const Initial = struct { status: incremental_state.Status, hash: []const u8, root_id: []const u8, rel: []const u8 };

const WorkRoot = struct {
    entry: manifest.RootEntry,
    local_path: ?[]const u8 = null,
    declared: bool = false,
};

const Work = struct {
    allocator: std.mem.Allocator,
    /// S6-T52 ruling 14: the allocator under the three tables the write reads for a limited
    /// time (`files`, `initial`, `order`) is `std.heap.page_allocator`, not the call's arena:
    /// an arena returns nothing before its end, a table of pages goes back to the system when
    /// `releaseTables` runs (at the table's last reader; `initial` earlier, after the counts).
    /// Every table is allocated, grown and freed through this field and no other allocator.
    /// `releaseTables` runs on every way out of `applyParsed` (a `defer`), and is idempotent.
    /// Test builds may name another allocator (`test_tables_allocator`) to count what is held.
    tables: std.mem.Allocator = std.heap.page_allocator,
    roots: std.ArrayList(WorkRoot) = .empty,
    files: std.StringHashMapUnmanaged(File) = .empty,
    initial: std.StringHashMapUnmanaged(Initial) = .empty,
    gone: std.StringHashMapUnmanaged(Cause) = .empty,
    /// S4-T16 ruling 3: the record paths the previous state put, in its
    /// order, and whether they ascend strictly by bytes (the writer writes
    /// the state in record order since S3-T3).
    order: std.ArrayList([]const u8) = .empty,
    order_ascending: bool = false,
    touched: std.StringHashMapUnmanaged(Op) = .empty,
    removed_roots: std.StringHashMapUnmanaged(void) = .empty,
    /// Files given but not indexed in full (`manifest.Meta.skipped`), by
    /// record path; a later change of the path clears its entry.
    skipped: std.StringHashMapUnmanaged(manifest.PendingEntry) = .empty,

    fn releaseTables(work: *Work) void {
        work.files.deinit(work.tables);
        work.files = .empty;
        work.initial.deinit(work.tables);
        work.initial = .empty;
        work.order.deinit(work.tables);
        work.order = .empty;
    }

    fn skip(work: *Work, change: Change, record: []const u8, reason: []const u8) !void {
        try work.skipped.put(work.allocator, record, .{ .root_id = change.root_id, .path = change.path, .size = change.size, .required_labels = change.required_labels, .reason = reason });
    }

    fn rootIndex(work: *const Work, root_id: []const u8) ?usize {
        for (work.roots.items, 0..) |root, index| if (std.mem.eql(u8, root.entry.root_id, root_id)) return index;
        return null;
    }

    fn rootLabels(work: *const Work, root_id: []const u8) []const []const u8 {
        const index = work.rootIndex(root_id) orelse return &.{};
        return work.roots.items[index].entry.required_labels;
    }

    fn hasLegacy(work: *const Work) bool {
        return work.rootIndex(scope.legacy_root_id) != null;
    }

    /// A legacy path whose first component is another root's id would make
    /// record paths ambiguous (`scope.zig`).
    fn legacyCollides(work: *const Work, rel: []const u8) bool {
        const slash = std.mem.indexOfScalar(u8, rel, '/') orelse return false;
        const first = rel[0..slash];
        for (work.roots.items) |root| {
            if (!scope.isLegacy(root.entry.root_id) and std.mem.eql(u8, root.entry.root_id, first)) return true;
        }
        return false;
    }
};

/// S6-T52, test builds only: the release at the hash never happens, so a test can run one update
/// with and without it and count what is held after the change loop.
pub var test_keep_unchanged_text: bool = false;

/// S6-T52 ruling 13: whether the text of an unchanged file (same hash, same chunker, a previous
/// record) is released at its hash. Released only when everything `buildGeneration` would use
/// instead of the text is there and agrees with it: the previous source section is `HYBSRC02` and
/// holds the file's record, whose length is the length of what was read and whose digest is the
/// hash just taken (`buildGeneration` compared both before it carried the record; with the text
/// gone it could not). Kept, with today's path, when: the bytes are the host's (not the engine's
/// to free), the file is a move, the profile is off, the previous section is the older form or
/// holds no record (a root that retains no source), the two lengths or digests differ, or the
/// buffer is not the whole allocation (a file that shrank between its size and its read).
fn releasableAtHash(content: Content, old: File, options: Options, previous: ?source.Section, bytes: []const u8, owned_length: usize, digest: *const [64]u8) bool {
    if (@import("builtin").is_test and test_keep_unchanged_text) return false;
    if (content == .bytes or old.moved_from != null or !options.profile) return false;
    if (bytes.len != owned_length) return false;
    const held = previous orelse return false;
    if (held.v2 == null) return false;
    return previousRecordAgrees(held.find(old.prev_record orelse return false), bytes.len, digest);
}

/// S6-T52 ruling 13: the comparison `buildGeneration` makes before it carries a record (its length
/// and its digest against what was read), made at the hash instead. No record is no agreement.
fn previousRecordAgrees(entry: ?source.FileEntry, length: usize, digest: *const [64]u8) bool {
    const record = entry orelse return false;
    return record.text_length == length and std.mem.eql(u8, &std.fmt.bytesToHex(record.sha256, .lower), digest);
}

fn hashHex(content: []const u8) [64]u8 {
    var digest: [32]u8 = undefined;
    std.crypto.hash.sha2.Sha256.hash(content, &digest, .{});
    return std.fmt.bytesToHex(digest, .lower);
}

fn nowNs(io: std.Io) u64 {
    return @intCast(std.Io.Clock.awake.now(io).nanoseconds);
}

/// S4-T4 ruling 1: the wall time of each stage of one `apply_changes` call,
/// printed as one `apply-stages {...}` JSON line (milliseconds) on stderr
/// when the process environment sets `SEARCH_SIMPLI_APPLY_STAGES=1` (builds
/// that link libc: the shipped libraries and `searchd` on macOS). Off by
/// default; then the cost is one `getenv` per call and no clock is read.
pub const Stages = struct {
    on: bool = false,
    io: ?std.Io = null,
    started: u64 = 0,
    last: u64 = 0,
    /// S4-T11 ruling 1: the previous mark or sub-stage, where the next
    /// sub-stage starts.
    last_sub: u64 = 0,
    /// S4-T12 ruling 1: the previous mark, sub-stage or inner part, where
    /// the next inner part starts.
    last_inner: u64 = 0,
    names: [max][]const u8 = undefined,
    ns: [max]u64 = undefined,
    /// S6-T45 ruling 7: an entry that holds a count, not milliseconds.
    is_count: [max]bool = @splat(false),
    count: usize = 0,

    /// S4-T16 (finding 14): 48 slots were all taken on the longest path
    /// (S4-T13's verifier), so `load_previous`'s sub-stages need more.
    const max = 64;
    pub const variable = "SEARCH_SIMPLI_APPLY_STAGES";

    /// S4-T16, test builds only: `test_force_on` turns the timers on
    /// without the environment (the tests do not link libc) and without the
    /// print; `test_dropped` counts the names `mark`, `sub` or `inner` could
    /// not record because every slot was taken, and `test_most` is the most
    /// slots one call used. A test drives the writer's longest paths and
    /// requires no name dropped.
    pub var test_force_on: bool = false;
    pub var test_dropped: usize = 0;
    pub var test_most: usize = 0;

    pub fn init(io: std.Io) Stages {
        if (!enabled()) return .{};
        const now = nowNs(io);
        return .{ .on = true, .io = io, .started = now, .last = now, .last_sub = now, .last_inner = now };
    }

    fn enabled() bool {
        if (@import("builtin").is_test and test_force_on) return true;
        if (!@import("builtin").link_libc) return false;
        const value = std.c.getenv(variable) orelse return false;
        return value[0] == '1';
    }

    /// Close the stage `name`: the time since the previous mark.
    pub fn mark(stages: *Stages, name: []const u8) void {
        if (!stages.on) return;
        if (stages.count == max) return dropped();
        const now = nowNs(stages.io.?);
        stages.names[stages.count] = name;
        stages.ns[stages.count] = now - stages.last;
        stages.count += 1;
        stages.last = now;
        stages.last_sub = now;
        stages.last_inner = now;
    }

    /// S4-T11 ruling 1: close the sub-stage `name` (dotted, `parent.part`):
    /// the time since the previous mark or sub-stage. The parent's own
    /// `mark` still measures from the previous mark, so it stays the total
    /// S4-T4 reported and its sub-stages are printed before it.
    pub fn sub(stages: *Stages, name: []const u8) void {
        if (!stages.on) return;
        if (stages.count == max) return dropped();
        const now = nowNs(stages.io.?);
        stages.names[stages.count] = name;
        stages.ns[stages.count] = now - stages.last_sub;
        stages.count += 1;
        stages.last_sub = now;
        stages.last_inner = now;
    }

    /// S4-T12 ruling 1: close the inner part `name` (`parent.sub.part`) of
    /// the sub-stage being timed: the time since the previous mark,
    /// sub-stage or inner part. It does not move the sub-stage clock, so the
    /// enclosing sub-stage still measures its whole and its parts are
    /// printed before it.
    pub fn inner(stages: *Stages, name: []const u8) void {
        if (!stages.on) return;
        if (stages.count == max) return dropped();
        const now = nowNs(stages.io.?);
        stages.names[stages.count] = name;
        stages.ns[stages.count] = now - stages.last_inner;
        stages.count += 1;
        stages.last_inner = now;
    }

    /// S6-T45 ruling 7: a count `n` under `name` (a number of files, never a
    /// path), recorded only when it is not zero and the stages are on. It does
    /// not move any clock.
    pub fn count_of(stages: *Stages, name: []const u8, n: usize) void {
        if (!stages.on or n == 0) return;
        if (stages.count == max) return dropped();
        stages.names[stages.count] = name;
        stages.ns[stages.count] = n;
        stages.is_count[stages.count] = true;
        stages.count += 1;
    }

    fn dropped() void {
        if (@import("builtin").is_test) test_dropped += 1;
    }

    pub fn print(stages: *const Stages) void {
        if (!stages.on) return;
        if (@import("builtin").is_test) {
            test_most = @max(test_most, stages.count);
            if (test_force_on) return;
        }
        var buffer: [4096]u8 = undefined;
        var used: usize = 0;
        for (stages.names[0..stages.count], stages.ns[0..stages.count], stages.is_count[0..stages.count]) |name, ns, is_count| {
            const piece = if (is_count)
                std.fmt.bufPrint(buffer[used..], "\"{s}\":{d},", .{ name, ns }) catch break
            else
                std.fmt.bufPrint(buffer[used..], "\"{s}\":{d:.3},", .{ name, @as(f64, @floatFromInt(ns)) / 1e6 }) catch break;
            used += piece.len;
        }
        const total = @as(f64, @floatFromInt(stages.last - stages.started)) / 1e6;
        std.debug.print("apply-stages {{{s}\"total\":{d:.3}}}\n", .{ buffer[0..used], total });
    }
};

/// Parse and apply a request in `dir` (an index directory). See the file
/// comment for the refusals. `allocator` should be an arena.
pub fn applyChanges(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, request_json: []const u8, options: Options) !Outcome {
    const parsed = switch (try parseRequest(allocator, request_json, options)) {
        .ok => |p| p,
        .failed => |f| return .{ .failed = f },
    };
    return applyParsed(allocator, io, dir, parsed, options, null);
}

/// Apply an already parsed batch (`index_folder`'s walk has no deferred
/// refusal).
pub fn applyBatch(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, batch: Batch, options: Options) !Outcome {
    return applyParsed(allocator, io, dir, .{ .batch = batch }, options, null);
}

/// S6-T2: a generation built from `batch` in memory and not published.
pub const Detached = struct {
    report: Report,
    sections: Built,
};

pub const DetachedOutcome = union(enum) {
    ok: Detached,
    failed: source.Failure,
};

/// S6-T2 (`searchd search`): build the generation `applyBatch` would
/// publish from `batch` as a full rebuild (`options.fresh`) at
/// `options.generation`, and return its encoded sections instead of
/// publishing them. No directory is read or written: there is no lease, no
/// previous generation, no `MANIFEST`, no `INDEX-STATE.json`. The sections
/// are the bytes `applyBatch` with the same batch and options would write
/// into an empty directory (`report.ms` aside). `allocator` should be an
/// arena; the sections live in it.
pub fn buildDetached(allocator: std.mem.Allocator, io: std.Io, batch: Batch, options: Options) !DetachedOutcome {
    if (!options.fresh or options.generation == null or options.keep_generations != null) return error.DetachedNeedsFreshGeneration;
    var sections: Built = undefined;
    var detached_options = options;
    detached_options.profile = false;
    return switch (try applyParsed(allocator, io, null, .{ .batch = batch }, detached_options, &sections)) {
        .ok => |report| .{ .ok = .{ .report = report, .sections = sections } },
        .failed => |f| .{ .failed = f },
    };
}

/// `dir == null` only from `buildDetached` (a fresh build at a stated
/// generation): every step that reads or writes the directory is skipped,
/// and the built sections go to `detached` instead of being published.
fn applyParsed(allocator: std.mem.Allocator, io: std.Io, dir: ?std.Io.Dir, parsed: Parsed, initial_options: Options, detached: ?*Built) !Outcome {
    var options = initial_options;
    const started = nowNs(io);
    var stages = Stages.init(io);
    defer stages.print();
    if (options.keep_generations) |count| if (count == 0) return error.InvalidKeepGenerations;
    // One writer: the lease is held from the generation check through the
    // publication, so no other writer can publish in between.
    var sweep: lifecycle.SweepReport = .{};
    publication.copies_taken = 0;
    var lease: ?lifecycle.WriterLease = if (dir) |d| (try lifecycle.acquireWriterReporting(d, io, &sweep)) orelse return error.WriterBusy else null;
    defer if (lease) |*held| held.release(io);

    // S6-T59: `MANIFEST` is read once, through the handle its size came from, and decoded once, here
    // under the lease: the generation number, the file-name setting, the previous generation's file
    // names and the next free number all come from this read (the sweep's read and
    // `requireAboveFloor`'s are separate and stay). Nothing can change the file while the lease is
    // held. A missing `MANIFEST` is `current == 0` and `manifest_read == null`; `openPrevious` then reads
    // as it always did and finds it missing.
    var manifest_read: ?KnownManifest = null;
    const current: u64 = if (dir) |d| blk: {
        const read = snapshot_open.readManifest(allocator, io, d) catch |err| switch (err) {
            error.FileNotFound => break :blk 0,
            else => return err,
        };
        const decoded = try manifest.decode(read.bytes);
        manifest_read = .{ .bytes = read.bytes, .decoded = decoded };
        break :blk decoded.generation;
    } else 0;
    if (parsed.batch.expect_generation) |expected| {
        if (expected != current) return .{ .failed = try failure(allocator, .invalid_argument, "stale: generation is {d}", .{current}) };
    }
    // S6-T21: a caller's own number (`--generation`) must be above every trace,
    // checked here under the lease and before any file is read or built.
    if (dir) |d| if (options.generation) |g| try generation_alloc.requireAboveFloor(allocator, io, d, g);
    if (parsed.deferred) |f| return .{ .failed = f };
    const batch = parsed.batch;
    if (current != 0 and options.filename_index == null) {
        // S4-T2 R6: an omitted setting keeps the directory's, for a full
        // rebuild as for an update.
        options.filename_index = manifest_read.?.decoded.filename != null;
    } else if (current != 0 and options.filename_index != null) {
        const current_meta = manifest_read.?.decoded;
        if ((current_meta.filename != null) != options.filename_index.?) {
            if (!options.fresh) return error.FilenameSettingMismatch;
            return error.FilenameMigrationRequiresNewDirectory;
        }
        if (current_meta.filename != null and !std.mem.eql(u8, current_meta.analyzer_id, options.analyzer.label())) return error.FilenameMigrationRequiresNewDirectory;
    }

    // --- the previous generation --------------------------------------
    var recovered: ?[]const u8 = null;
    // S6-T63: the previous generation's two parts that are read only early, each in an arena of its
    // own over the blocks: the decoded state's `files` array, and the arrays of the previous meta's
    // three lists with the strings nothing keeps. Released after the keep block (their last reader);
    // the `defer`s then end empty arenas, and end them on every other way out.
    var previous_files_arena = std.heap.ArenaAllocator.init(buildBlocksAllocator());
    defer previous_files_arena.deinit();
    var previous_lists_arena = std.heap.ArenaAllocator.init(buildBlocksAllocator());
    defer previous_lists_arena.deinit();
    var previous_engine: ?engine_module.Engine = null;
    var previous_meta: ?manifest.Meta = null;
    var previous_source: ?source.Section = null;
    var previous_state: ?incremental_state.State = null;
    var previous_state_section: ?[]const u8 = null;
    var previous_filename: ?manifest.FilenameMetadata = null;
    var previous_profile: ?profile_section.Section = null;
    var previous_stream: ?lexical_segment.Stream = null;
    var previous_manifest: ?manifest.Manifest = null;
    // S6-T37: declared before the stream's `defer` so that on every way out
    // the stream is dropped first and the mappings after it.
    var previous_maps = PreviousMaps{};
    defer previous_maps.release();
    // S6-T38 ruling 9 and 10: the scratch of an update (a write over an
    // existing generation, with a folder): its mappings are kept for the
    // publish and released right after it, and by this `defer` on every other
    // way out. No file of it has a name (`write_scratch`).
    var scratch: ?write_scratch.Scratch = null;
    defer if (scratch) |*held| held.release();
    defer if (previous_stream) |*opened| opened.deinit();
    if (@import("builtin").is_test) test_write_ranges = .{ &.{}, &.{}, &.{}, &.{}, &.{} };
    stages.mark("setup");
    // S6-T45 ruling 7: counts, never a path, and only when there is something to say.
    stages.count_of("sweep_removed", sweep.removed);
    stages.count_of("sweep_failed", sweep.failed);
    if (!options.fresh) {
        const opened_previous: ?Previous = openPrevious(allocator, io, dir.?, manifest_read, &stages, options.decode_previous_lexical, &previous_maps) catch |err| switch (err) {
            error.FileNotFound, error.AccessDenied, error.InputOutput => blk: {
                // Nothing of what was mapped is used: the write goes on without a previous generation.
                previous_maps.release();
                const manifest_present = if (dir.?.statFile(io, publication.current_manifest_file, .{})) |_| true else |_| false;
                if (!manifest_present) {
                    const state_present = if (dir.?.statFile(io, incremental_state.state_file, .{})) |_| true else |_| false;
                    if (state_present) recovered = "missing_manifest";
                } else recovered = "missing_section";
                break :blk null;
            },
            else => return err,
        };
        if (opened_previous) |opened| {
            previous_state_section = opened.state;
            previous_engine = opened.engine;
            previous_stream = opened.stream;
            if (options.filename_index == null) options.filename_index = opened.engine.filename_index_enabled;
            previous_source = opened.source;
            previous_filename = opened.metadata.filename;
            previous_manifest = opened.metadata;
            // S6-T63: the `pending` and `unchunked` strings are released with the arrays only when the
            // generation binds a state section, so that `loadPrevious` takes its files from the
            // state; without one it keeps those strings in the work table.
            if (opened.metadata.meta.len != 0) previous_meta = try manifest.parseMetaWith(allocator, .{
                .arrays = previous_lists_arena.allocator(),
                .pending_strings = if (opened.state != null) previous_lists_arena.allocator() else allocator,
            }, opened.metadata.meta);
            if (previous_meta) |lists| previous_profile = try loadProfileSection(allocator, io, dir.?, lists, &previous_maps);
        }
        stages.mark("open_previous");
        if (previous_engine) |prev| {
            if (!std.mem.eql(u8, prev.analyzer_id, options.analyzer.label())) return error.AnalyzerMismatch;
            // Precedence (S4-T2 R3): the generation's bound recovery-state
            // section; else an `INDEX-STATE.json` naming this generation and
            // analyzer (generations that predate the section); else the
            // conservative reconstruction from the generation itself.
            // S6-T9: a `HYBSTA03` section's references resolve against the
            // source section just opened (walked after both checksums).
            if (previous_state_section) |bytes| {
                const table: ?incremental_state.SourceTable = if (previous_source) |*s| (if (s.v2 != null) .{ .section = s } else null) else null;
                previous_state = try incremental_state.decodeSectionInto(allocator, previous_files_arena.allocator(), bytes, table);
            }
            if (previous_state) |state| {
                if (state.generation != prev.generation or !std.mem.eql(u8, state.analyzer_id, prev.analyzer_id)) return error.InvalidState;
            } else if (incremental_state.load(allocator, io, dir.?) catch null) |state| {
                if (state.generation == prev.generation and std.mem.eql(u8, state.analyzer_id, prev.analyzer_id)) previous_state = state;
            }
        }
    }

    stages.mark("parse_committed");
    var work = Work{ .allocator = allocator, .tables = tablesAllocator() };
    defer work.releaseTables();
    var previous_docs = PreviousDocs{};
    if (previous_engine) |prev| {
        try loadPrevious(allocator, &work, prev, previous_meta, previous_source, previous_state, &previous_docs, &stages);
    }
    stages.mark("load_previous");

    if (options.write_roots != null or options.write_labels != null) {
        // Scoped tools can mutate bytes, not provision roots or filesystem grants.
        if (batch.roots.len != 0) return .{ .failed = try failure(allocator, .invalid_argument, "restricted writers cannot declare or change root policy", .{}) };
        const labels = options.write_labels orelse &.{};
        for (batch.changes) |change| {
            if (options.write_roots) |bound| {
                for (bound) |id| {
                    if (std.mem.eql(u8, id, change.root_id)) break;
                } else return .{ .failed = try failure(allocator, .invalid_argument, "root outside trusted write scope", .{}) };
            }
            const root_index = work.rootIndex(change.root_id) orelse return .{ .failed = try failure(allocator, .invalid_argument, "unknown or unauthorized write root", .{}) };
            if (!scope.holdsAll(work.roots.items[root_index].entry.required_labels, labels)) return .{ .failed = try failure(allocator, .invalid_argument, "unknown or unauthorized write root", .{}) };
            if (change.content == .file) return .{ .failed = try failure(allocator, .invalid_argument, "restricted writers cannot grant filesystem reads; feed bytes through the trusted host", .{}) };
            if (!scope.holdsAll(change.required_labels, labels)) return .{ .failed = try failure(allocator, .invalid_argument, "file labels outside trusted write scope", .{}) };
            // Both a move's endpoints and every file affected by root removal
            // must be visible before any change in the batch can be applied.
            var files = work.files.iterator();
            while (files.next()) |entry| {
                const file = entry.value_ptr.*;
                if (!std.mem.eql(u8, file.root_id, change.root_id)) continue;
                const affected = change.op == .remove_root or std.mem.eql(u8, file.rel, change.path) or (change.moved_from != null and std.mem.eql(u8, file.rel, change.moved_from.?));
                if (!affected) continue;
                if (!scope.holdsAll(file.labels, labels)) return .{ .failed = try failure(allocator, .invalid_argument, "unknown or unauthorized write path", .{}) };
                if (change.op == .add or change.op == .change or change.op == .pending) {
                    if (!labelSetsEqual(file.labels, change.required_labels)) return .{ .failed = try failure(allocator, .invalid_argument, "restricted writers cannot change file label policy", .{}) };
                }
            }
        }
    }

    // --- roots this request declares ----------------------------------
    for (batch.roots) |decl| {
        const kind = decl.kind;
        if (work.rootIndex(decl.root_id)) |index| {
            const root = &work.roots.items[index];
            if (decl.label) |v| root.entry.label = v;
            if (kind) |v| root.entry.kind = v;
            if (decl.required_labels) |v| root.entry.required_labels = v;
            if (decl.retain_source) |v| root.entry.retain_source = v;
            root.local_path = decl.path;
            root.declared = true;
        } else {
            const k = kind orelse return .{ .failed = try failure(allocator, .invalid_argument, "new root {s} needs a kind", .{decl.root_id}) };
            if (work.hasLegacy() and !scope.isLegacy(decl.root_id)) {
                var it = work.files.iterator();
                while (it.next()) |entry| {
                    const file = entry.value_ptr.*;
                    if (scope.isLegacy(file.root_id) and std.mem.startsWith(u8, file.rel, decl.root_id) and
                        file.rel.len > decl.root_id.len and file.rel[decl.root_id.len] == '/')
                    {
                        return .{ .failed = try failure(allocator, .invalid_argument, "root_id {s} collides with a folder path of root {s}", .{ decl.root_id, scope.legacy_root_id }) };
                    }
                }
            }
            try work.roots.append(allocator, .{
                .entry = .{
                    .root_id = decl.root_id,
                    .label = decl.label orelse decl.root_id,
                    .kind = k,
                    .required_labels = decl.required_labels orelse &.{},
                    .retain_source = decl.retain_source orelse defaultRetain(k),
                    .origin = options.origin,
                },
                .local_path = decl.path,
                .declared = true,
            });
        }
        const root = work.roots.items[work.rootIndex(decl.root_id).?];
        if (decl.path != null and !std.mem.eql(u8, root.entry.kind, "local")) {
            return .{ .failed = try failure(allocator, .invalid_argument, "root {s} has a path but is not kind local", .{decl.root_id}) };
        }
    }

    // --- whole-request checks against the roots, before any read ---------
    var file_sizes = try allocator.alloc(?u64, batch.changes.len);
    @memset(file_sizes, null);
    var planned: u64 = 0;
    for (batch.changes, 0..) |change, index| {
        // `remove_root` of a root the index does not hold removes nothing.
        const known = change.op == .remove_root or work.rootIndex(change.root_id) != null or rootDeclaredLater(batch, change.root_id);
        if (!known) return .{ .failed = try failure(allocator, .invalid_argument, "changes[{d}] names an undeclared root: {s}", .{ index, change.root_id }) };
        switch (change.content) {
            .file => |abs| {
                const root_index = work.rootIndex(change.root_id).?;
                const root = work.roots.items[root_index];
                if (!std.mem.eql(u8, root.entry.kind, "local") or root.local_path == null) {
                    return .{ .failed = try failure(allocator, .invalid_argument, "changes[{d}].file needs root {s} declared in this request with kind local and a path", .{ index, change.root_id }) };
                }
                switch (try confineFile(allocator, io, root.local_path.?, abs)) {
                    .outside => return .{ .failed = try failure(allocator, .invalid_argument, "changes[{d}].file is outside root {s}", .{ index, change.root_id }) },
                    .symlink => return .{ .failed = try failure(allocator, .invalid_argument, "changes[{d}].file passes through a symlink (refused)", .{index}) },
                    .missing => {},
                    .size => |size| {
                        file_sizes[index] = size;
                        if (size <= options.max_file_bytes) planned += size;
                    },
                }
            },
            .bytes => |bytes| if (bytes.len <= options.max_file_bytes) {
                planned += bytes.len;
            },
            else => {},
        }
    }
    if (options.budget == .reject and planned > options.max_total_bytes) {
        return .{ .failed = try failure(allocator, .capacity, "{d} bytes of content is over the {d}-byte batch cap", .{ planned, options.max_total_bytes }) };
    }

    // --- apply in array order -----------------------------------------
    var too_large = std.ArrayList(PathRef).empty;
    var unreadable = std.ArrayList(PathRef).empty;
    var exhausted = std.ArrayList(PathRef).empty;
    var rejected = std.ArrayList(Rejected).empty;
    var conflicts = std.ArrayList(Conflict).empty;
    var roots_removed: usize = 0;
    var bytes_read: u64 = 0;
    var budget_spent: u64 = 0;
    var over_budget = false;
    var walk_binary: usize = 0;

    for (batch.changes, 0..) |change, change_index| {
        if (change.op == .remove_root) {
            if (work.rootIndex(change.root_id)) |root_index| {
                var doomed = std.ArrayList([]const u8).empty;
                var it = work.files.iterator();
                while (it.next()) |entry| if (std.mem.eql(u8, entry.value_ptr.root_id, change.root_id)) try doomed.append(allocator, entry.key_ptr.*);
                for (doomed.items) |record| {
                    _ = work.files.remove(record);
                    try work.gone.put(allocator, record, .root);
                }
                _ = work.roots.orderedRemove(root_index);
                try work.removed_roots.put(allocator, change.root_id, {});
                var gone_skips = std.ArrayList([]const u8).empty;
                var skips = work.skipped.iterator();
                while (skips.next()) |entry| if (std.mem.eql(u8, entry.value_ptr.root_id, change.root_id)) try gone_skips.append(allocator, entry.key_ptr.*);
                for (gone_skips.items) |record| _ = work.skipped.remove(record);
                roots_removed += 1;
            }
            continue;
        }
        // A root removed earlier in this batch comes back only if this
        // request declares it.
        if (work.rootIndex(change.root_id) == null) {
            const decl = declaredRoot(batch, change.root_id) orelse {
                try rejected.append(allocator, .{ .root_id = change.root_id, .path = change.path, .reason = "root_removed" });
                continue;
            };
            try work.roots.append(allocator, .{
                .entry = .{
                    .root_id = decl.root_id,
                    .label = decl.label orelse decl.root_id,
                    .kind = decl.kind orelse "host",
                    .required_labels = decl.required_labels orelse &.{},
                    .retain_source = decl.retain_source orelse defaultRetain(decl.kind orelse "host"),
                    .origin = options.origin,
                },
                .local_path = decl.path,
                .declared = true,
            });
        }
        const record = try scope.recordPath(allocator, change.root_id, change.path);
        if (scope.isLegacy(change.root_id) and work.legacyCollides(change.path) and change.op != .remove) {
            if (change.content == .walk) {
                try unreadable.append(allocator, .{ .root_id = change.root_id, .path = change.path });
            } else {
                try rejected.append(allocator, .{ .root_id = change.root_id, .path = change.path, .reason = "path_collides_with_root" });
            }
            continue;
        }
        try noteTouch(allocator, &work, &conflicts, change.root_id, change.path, record, change.op);
        _ = work.skipped.remove(record);

        switch (change.op) {
            .remove => {
                if (work.files.fetchRemove(record)) |_| try work.gone.put(allocator, record, .removed);
            },
            .pending => {
                const previous = work.files.get(record);
                try work.files.put(work.tables, record, .{
                    .root_id = change.root_id,
                    .rel = change.path,
                    .record = record,
                    .status = .pending,
                    .hash = "",
                    .size = change.size,
                    .mtime_ms = change.mtime_ms,
                    .labels = change.required_labels,
                    .chunker = null,
                    .prev_record = null,
                    .pending_set = true,
                });
                _ = previous;
                _ = work.gone.remove(record);
            },
            .move => {
                const from_record = try scope.recordPath(allocator, change.root_id, change.moved_from.?);
                try noteTouch(allocator, &work, &conflicts, change.root_id, change.moved_from.?, from_record, change.op);
                _ = work.skipped.remove(from_record);
                const moving = work.files.fetchRemove(from_record) orelse {
                    try rejected.append(allocator, .{ .root_id = change.root_id, .path = change.path, .reason = "move_source_unknown" });
                    continue;
                };
                try work.gone.put(allocator, from_record, .moved);
                var file = moving.value;
                file.rel = change.path;
                file.record = record;
                file.moved_from = change.moved_from.?;
                if (change.mtime_ms) |m| file.mtime_ms = m;
                try work.files.put(work.tables, record, file);
                _ = work.gone.remove(record);
            },
            .add, .change => {
                const existing = work.files.get(record);
                var walk_mtime_ms: ?i64 = null;
                // Read or take the bytes.
                var bytes: []const u8 = undefined;
                // S6-T52: the length of the buffer the engine allocated for `bytes` (0 for the host's own
                // bytes, which it did not): a text is freed only when it is that whole buffer.
                var owned_length: usize = 0;
                switch (change.content) {
                    .bytes => |b| {
                        if (b.len > options.max_file_bytes) {
                            try tombstone(allocator, &work, &too_large, change, record);
                            continue;
                        }
                        bytes = b;
                    },
                    .file, .walk => {
                        const size = switch (change.content) {
                            .file => file_sizes[change_index],
                            .walk => |w| blk: {
                                const stat = w.dir.statFile(io, w.sub_path, .{}) catch break :blk null;
                                // S6-T28 ruling P12: the walk records the file's
                                // modification time (milliseconds, floored) in the
                                // state and the profile; it never decides a change.
                                if (options.walk_mtimes) walk_mtime_ms = std.math.cast(i64, @divFloor(stat.mtime.nanoseconds, std.time.ns_per_ms));
                                break :blk stat.size;
                            },
                            else => unreachable,
                        };
                        // S6-T23: a walked file outside the 19 known names
                        // (`indexer.default_extensions`) is sniffed again on
                        // the bytes just read, so a file that turned binary
                        // after the walk's head read is not indexed; its
                        // previous version leaves the index. A known name is
                        // never sniffed: valid UTF-8 decides, as before 2.9.0
                        // (rework 1, the Verdict's finding 1).
                        const caps = ReadCaps{
                            .max_file_bytes = options.max_file_bytes,
                            .budget = if (options.budget == .exhaust) .{ .spent = budget_spent, .max = options.max_total_bytes, .over = over_budget } else null,
                            .sniff = options.readable and change.content == .walk and
                                !indexer.hasAllowedExtension(std.fs.path.basename(change.path)),
                        };
                        // The root's local path is looked up only for `.file` content; a
                        // missing one fails at the read, as before.
                        const local_root: ?[]const u8 = if (change.content == .file) (if (work.rootIndex(change.root_id)) |i| work.roots.items[i].local_path else null) else null;
                        switch (try readChecked(allocator, io, change.content, local_root, size, caps)) {
                            .unreadable => {
                                try unreadable.append(allocator, .{ .root_id = change.root_id, .path = change.path });
                                try work.skip(change, record, "unreadable");
                                markCarried(&work, record);
                                continue;
                            },
                            .too_large => {
                                try tombstone(allocator, &work, &too_large, change, record);
                                continue;
                            },
                            .over_budget => {
                                over_budget = true;
                                try exhausted.append(allocator, .{ .root_id = change.root_id, .path = change.path });
                                try work.skip(change, record, "budget_exhausted");
                                markCarried(&work, record);
                                continue;
                            },
                            .binary => |length| {
                                budget_spent += length;
                                walk_binary += 1;
                                if (work.files.fetchRemove(record)) |_| try work.gone.put(allocator, record, .removed);
                                continue;
                            },
                            .ok => |got| {
                                budget_spent += got.len;
                                bytes = got;
                                owned_length = std.math.cast(usize, size.?) orelse 0;
                            },
                        }
                    },
                    .none => unreachable,
                }
                bytes_read += bytes.len;
                if (change.content == .bytes and !std.unicode.utf8ValidateSlice(bytes)) {
                    try rejected.append(allocator, .{ .root_id = change.root_id, .path = change.path, .reason = "invalid_utf8" });
                    continue;
                }
                const digest = hashHex(bytes);
                if (change.sha256) |claimed| if (!std.mem.eql(u8, &claimed, &digest)) {
                    try rejected.append(allocator, .{ .root_id = change.root_id, .path = change.path, .reason = "hash_mismatch" });
                    continue;
                };
                if (change.size) |claimed| if (claimed != bytes.len) {
                    try rejected.append(allocator, .{ .root_id = change.root_id, .path = change.path, .reason = "size_mismatch" });
                    continue;
                };
                const kind = chunker.kindForPath(change.path);
                if (existing) |old| {
                    if (old.status == .indexed and old.prev_record != null and old.fresh == null and
                        std.mem.eql(u8, old.hash, &digest) and old.chunker != null and std.mem.eql(u8, old.chunker.?, kind.id()))
                    {
                        // Same bytes, same chunker: carried, not re-chunked.
                        var carried = File{
                            .root_id = change.root_id,
                            .rel = change.path,
                            .record = record,
                            .status = .indexed,
                            .hash = old.hash,
                            .size = bytes.len,
                            .mtime_ms = change.mtime_ms orelse walk_mtime_ms,
                            .labels = change.required_labels,
                            .chunker = kind.id(),
                            .prev_record = old.prev_record,
                            .moved_from = old.moved_from,
                            .recorded_moved_from = old.recorded_moved_from,
                            .from_content = false,
                        };
                        // S6-T52 ruling 13: the text is released here, at the hash, only when the previous
                        // source section's record of the file agrees with what was read; else it is kept
                        // (`read`) and `buildGeneration` compares as it always did.
                        if (releasableAtHash(change.content, old, options, previous_source, bytes, owned_length, &digest)) {
                            allocator.free(@constCast(bytes[0..owned_length]));
                        } else carried.read = bytes;
                        try work.files.put(work.tables, record, carried);
                        _ = work.gone.remove(record);
                        continue;
                    }
                }
                const hash = try allocator.dupe(u8, &digest);
                var file = File{
                    .root_id = change.root_id,
                    .rel = change.path,
                    .record = record,
                    .status = .indexed,
                    .hash = hash,
                    .size = bytes.len,
                    .mtime_ms = change.mtime_ms orelse walk_mtime_ms,
                    .labels = change.required_labels,
                    .chunker = kind.id(),
                    .prev_record = null,
                    .from_content = true,
                };
                file.fresh = bytes;
                try work.files.put(work.tables, record, file);
                _ = work.gone.remove(record);
            },
            .remove_root => unreachable,
        }
    }

    if (options.complete_root) |complete| {
        var doomed = std.ArrayList([]const u8).empty;
        var it = work.files.iterator();
        while (it.next()) |entry| {
            if (std.mem.eql(u8, entry.value_ptr.root_id, complete) and !work.touched.contains(entry.key_ptr.*))
                try doomed.append(allocator, entry.key_ptr.*);
        }
        for (doomed.items) |record| {
            _ = work.files.remove(record);
            try work.gone.put(allocator, record, .removed);
        }
        var stale_skips = std.ArrayList([]const u8).empty;
        var skips = work.skipped.iterator();
        while (skips.next()) |entry| {
            if (std.mem.eql(u8, entry.value_ptr.root_id, complete) and !work.touched.contains(entry.key_ptr.*)) try stale_skips.append(allocator, entry.key_ptr.*);
        }
        for (stale_skips.items) |record| _ = work.skipped.remove(record);
    }

    // --- rename detection (section 6, FR-21) ---------------------------
    var ambiguous = std.ArrayList(AmbiguousMove).empty;
    if (options.detect_renames) try detectRenames(allocator, &work, &ambiguous);

    // --- counts -------------------------------------------------------
    var report = Report{ .generation = 0, .analyzer_id = options.analyzer.label() };
    {
        var it = work.files.iterator();
        while (it.next()) |entry| {
            const file = entry.value_ptr.*;
            // `index_folder` reports on its own root only (S1 fields).
            if (options.complete_root) |only| if (!std.mem.eql(u8, file.root_id, only)) continue;
            const initial = work.initial.get(file.record);
            if (file.moved_from != null) {
                report.moved += 1;
            } else if (file.status == .pending) {
                if (file.pending_set) report.pending += 1;
            } else if (initial == null or initial.?.status != .indexed) {
                report.added += 1;
            } else if (file.fresh != null) {
                report.changed += 1;
            } else if (!file.carried_after_failure) {
                report.unchanged += 1;
            }
        }
        var gone = work.gone.iterator();
        while (gone.next()) |entry| {
            if (entry.value_ptr.* != .removed) continue;
            if (work.files.contains(entry.key_ptr.*)) continue;
            if (work.initial.get(entry.key_ptr.*)) |_| report.removed += 1;
        }
    }

    // S6-T52 E2: `initial` has no reader after the counts.
    work.initial.deinit(work.tables);
    work.initial = .empty;
    if (@import("builtin").is_test) if (test_after_changes) |hook| hook();
    // --- build the generation -----------------------------------------
    // S6-T56 (CAP-28): an update that changes nothing writes nothing. Under the lease, before a
    // generation is numbered, merged or encoded: when the generation this call would publish
    // differs from the current one only in its number and what follows from it, the current
    // generation stays and the report says so (`Report.kept`).
    if (dir) |d| if (previous_engine) |prev| keep: {
        if (@import("builtin").is_test and test_force_write) break :keep;
        if (options.generation != null or recovered != null) break :keep;
        const held = KeptInputs{
            .manifest = previous_manifest orelse break :keep,
            .meta = previous_meta orelse break :keep,
            .state = previous_state orelse break :keep,
            .state_bound = previous_state_section != null,
            .profile = previous_profile,
            .source = previous_source,
        };
        if (!keepsGeneration(allocator, io, d, &work, options, prev, held, current)) break :keep;
        stages.mark("changes");
        report.generation = prev.generation;
        report.kept = true;
        report.too_large_paths = try too_large.toOwnedSlice(allocator);
        report.unreadable_paths = try unreadable.toOwnedSlice(allocator);
        report.budget_exhausted_paths = try exhausted.toOwnedSlice(allocator);
        report.walk_binary = walk_binary;
        report.rejected = try rejected.toOwnedSlice(allocator);
        report.conflicts = try conflicts.toOwnedSlice(allocator);
        report.ambiguous_moves = try ambiguous.toOwnedSlice(allocator);
        report.roots_removed = roots_removed;
        report.bytes_read = bytes_read;
        report.documents = held.manifest.document_count;
        report.terms = held.manifest.term_count;
        report.postings = held.manifest.posting_count;
        report.ms = (nowNs(io) - started) / std.time.ns_per_ms;
        stages.mark("report");
        return .{ .ok = report };
    };
    // S6-T63: `loadPrevious` and `keepsGeneration` were the last readers of the previous state's
    // `files` and of the previous meta's three lists (`buildGeneration` reads the meta's chunkers only).
    if (!(@import("builtin").is_test and test_keep_previous_lists)) {
        const held = if (@import("builtin").is_test) [2]usize{ previous_files_arena.queryCapacity(), previous_lists_arena.queryCapacity() } else {};
        _ = previous_files_arena.reset(.free_all);
        if (previous_state) |*state| state.files = &.{};
        _ = previous_lists_arena.reset(.free_all);
        if (previous_meta) |*meta| {
            meta.pending = &.{};
            meta.unchunked = &.{};
            meta.skipped = &.{};
        }
        if (@import("builtin").is_test) if (test_after_previous_release) |hook| hook(held, .{ previous_files_arena.queryCapacity(), previous_lists_arena.queryCapacity() });
        if (@import("builtin").is_test) if (test_previous_lengths) |hook| hook(.{
            if (previous_state) |state| state.files.len else null,
            if (previous_meta) |meta| meta.pending.len else null,
            if (previous_meta) |meta| meta.unchunked.len else null,
            if (previous_meta) |meta| meta.skipped.len else null,
        });
    }
    stages.mark("changes");
    const generation = options.generation orelse try generation_alloc.nextFreeGenerationAbove(allocator, io, dir.?, if (manifest_read) |read| read.decoded.generation else 0);
    stages.mark("next_free_generation");
    const carry_from: ?PreviousFilename = if (previous_filename) |sections| .{ .io = io, .dir = dir.?, .sections = sections } else null;
    if (dir) |d| if (previous_engine != null and !test_refuse_scratch) {
        scratch = write_scratch.Scratch.init(io, d);
    };
    const built = buildGeneration(allocator, &work, previous_engine, if (previous_stream) |*opened| opened else null, previous_meta, previous_source, previous_profile, carry_from, &previous_docs, options, generation, &stages, if (scratch) |*held| held else null) catch |err| switch (err) {
        error.TooManyLabels => return .{ .failed = try failure(allocator, .invalid_argument, "a file would require more than {d} labels (its root's and its own)", .{max_labels}) },
        else => return err,
    };
    // S6-T37: `buildGeneration` was the last reader of the mapped sections
    // (the generation it built is in memory of its own, and so are the
    // report's strings: `detectRenames` copies the ones it keeps). They are
    // released here, before the publish, whose prune may unlink a file one
    // of them maps.
    previous_maps.release();
    if (@import("builtin").is_test) if (test_before_publish) |hook| hook();
    var prune: lifecycle.PruneReport = .{};
    if (dir) |d| {
        // S6-T45 ruling 14: the count of files written again is recorded when the
        // write fails after copies too, and counts the pointer's rewrites.
        defer stages.count_of("publish_copies", publication.copies_taken);
        const published = lifecycle.publishLeasedKeepingWithScratch(allocator, d, io, built.manifest, built.documents, built.lexical, built.source, built.catalog, built.filename_lexical, built.state, built.profile, if (scratch) |*held| held else null, options.keep_generations);
        // S6-T38: the publish has read the scratch mappings (or has failed
        // having read them): released here, before anything else is done, and
        // `built.documents` and `built.lexical` are not read again.
        if (scratch) |*held| held.release();
        if (@import("builtin").is_test) if (test_after_scratch_release) |hook| hook();
        prune = try published;
        stages.mark("publish");
        if (options.fail_after_publish) return error.SimulatedCrash;
        // Only after the generation is published (`docs/publication-recovery.md`).
        // S4-T4 ruling 2: the generation binds its state (`state-N.hybstate`), so
        // `INDEX-STATE.json` is a version 3 pointer to it, not a second copy.
        try incremental_state.savePointer(io, d, allocator, .{
            .generation = generation,
            .analyzer_id = options.analyzer.label(),
            .state_file = built.state_file,
        });
        stages.mark("save_state");
    } else detached.?.* = built;

    report.generation = generation;
    report.too_large_paths = try too_large.toOwnedSlice(allocator);
    report.unreadable_paths = try unreadable.toOwnedSlice(allocator);
    report.budget_exhausted_paths = try exhausted.toOwnedSlice(allocator);
    report.walk_binary = walk_binary;
    report.rejected = try rejected.toOwnedSlice(allocator);
    report.conflicts = try conflicts.toOwnedSlice(allocator);
    report.ambiguous_moves = try ambiguous.toOwnedSlice(allocator);
    report.roots_removed = roots_removed;
    report.bytes_read = bytes_read;
    report.documents = built.document_count;
    report.terms = built.term_count;
    report.postings = built.posting_count;
    report.pruned_files = prune.deleted;
    report.prune_failures = prune.failed;
    report.recovered = recovered;
    report.ms = (nowNs(io) - started) / std.time.ns_per_ms;
    stages.mark("report");
    return .{ .ok = report };
}

/// S6-T63, test builds only: the early release of the previous generation's lists is switched off,
/// so a test can compare the files an update publishes with and without it.
pub var test_keep_previous_lists: bool = false;
/// S6-T63, test builds only: called right after that release with what the two arenas (the state's
/// `files`, the meta's lists) held before it and hold after it.
pub var test_after_previous_release: ?*const fn (before: [2]usize, after: [2]usize) void = null;
/// S6-T65 (S6-T63 T4), test builds only: called after the same release with the lengths left in the
/// previous state's `files` and the previous meta's `pending`, `unchunked` and `skipped` (null when
/// there is no state, or no meta).
pub var test_previous_lengths: ?*const fn (lengths: [4]?usize) void = null;

/// S6-T56, test builds only: the test of `keepsGeneration` is switched off, so a test can make the
/// write the call would make when it keeps (the forced write) and compare the two.
pub var test_force_write: bool = false;

/// S6-T57 ruling 1: the manifest flags a kept generation must carry whatever the options (the
/// writers' form of today); the file-name flags follow `options.filename_index`, the source flag
/// follows the roots. Together they are every flag the format has, checked at compile time: a new
/// flag in `known_flags_v2` stops the build until someone decides which of the three it is.
const kept_flags_always: u16 = manifest.flag_has_positions | manifest.flag_xxh3_sections | manifest.flag_lexical_v3 |
    manifest.flag_lexical_v4 | manifest.flag_text_once | manifest.flag_state_v3 | manifest.flag_state_section;
comptime {
    if ((kept_flags_always | manifest.flag_has_source | manifest.flag_filename_sections | manifest.flag_catalog_v6) != manifest.known_flags_v2)
        @compileError("manifest.known_flags_v2 has a flag keepsGeneration does not account for (S6-T57)");
}

const KeptInputs = struct {
    manifest: manifest.Manifest,
    meta: manifest.Meta,
    state: incremental_state.State,
    /// The state came from the generation's bound section, not from `INDEX-STATE.json` or a rebuild.
    state_bound: bool,
    profile: ?profile_section.Section,
    source: ?source.Section,
};

fn sameStrings(a: []const []const u8, b: []const []const u8) bool {
    if (a.len != b.len) return false;
    for (a, b) |x, y| if (!std.mem.eql(u8, x, y)) return false;
    return true;
}

fn sameOptional(a: ?[]const u8, b: ?[]const u8) bool {
    if (a == null or b == null) return a == null and b == null;
    return std.mem.eql(u8, a.?, b.?);
}

/// S6-T56 (CAP-28, FR-51): whether the generation `buildGeneration` would write from `work` is the
/// current one apart from its number and what follows from the number (docs/tasks/S6-T56.md,
/// rulings 12 and 13). True only when every term can be shown; where the test cannot tell it is
/// false and the call writes as it always did. Reads the work table and the previous generation's
/// decoded values; allocates nothing that outlives the call (the pointer's bytes are read into a
/// stack buffer).
fn keepsGeneration(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, work: *const Work, options: Options, prev: engine_module.Engine, held: KeptInputs, current: u64) bool {
    const mf = held.manifest;
    // The generation is the current one, bound to a state section, written in the form a writer
    // writes today (an older form is a change: the first update brings it up).
    if (!held.state_bound or current == 0 or prev.generation != current or mf.generation != current) return false;
    if (options.fresh or !options.profile or held.profile == null) return false;
    if (mf.format_version != manifest.version_v2 or mf.vector_dimensions != 0 or !std.mem.eql(u8, mf.embedding_model_id, "none")) return false;
    // S6-T57 ruling 1: the flags, as one comparison against the whole set the format has (see
    // `kept_flags_always`): a flag the writers set today and this test does not name is a change.
    const filename_flags: u16 = if (options.filename_index orelse false) manifest.flag_filename_sections | manifest.flag_catalog_v6 else 0;
    var any_retain = false;
    for (work.roots.items) |root| if (root.entry.retain_source) {
        any_retain = true;
    };
    const source_flag: u16 = if (any_retain) manifest.flag_has_source else 0;
    if (manifest.flagsOf(mf) != (kept_flags_always | filename_flags | source_flag)) return false;
    if (!std.mem.eql(u8, mf.analyzer_id, options.analyzer.label())) return false;
    if ((mf.filename != null) != (options.filename_index orelse false)) return false;
    if (held.state.generation != current or !std.mem.eql(u8, held.state.analyzer_id, mf.analyzer_id)) return false;

    // The options against what the generation records.
    const meta = held.meta;
    if ((meta.readable != null) != options.readable) return false;
    if (meta.readable) |id| if (!std.mem.eql(u8, id, "text-sniff-v1")) return false;
    if (meta.source_section_version != (if (any_retain) source_v2.version else 0)) return false;
    if (meta.chunkers.len == 0 or meta.chunkers.len > 2) return false;
    for (meta.chunkers, 0..) |entry, index| {
        const expected = if (index == 0) chunker.chunker_id else chunker.Kind.md_section.id();
        if (!std.mem.eql(u8, entry.id, expected) or entry.max_chars != options.max_chars or entry.overlap_lines != options.overlap_lines) return false;
    }
    // A second chunker is listed only while some document uses it.
    var uses_markdown = false;
    if (meta.chunkers.len == 2) {
        for (prev.documents) |document| if (document.chunker_index == 1) {
            uses_markdown = true;
            break;
        };
        if (!uses_markdown) return false;
    }

    // The roots, in order, against the manifest's record and the state's.
    if (work.roots.items.len != meta.roots.len or work.roots.items.len != held.state.roots.len) return false;
    for (work.roots.items, meta.roots, held.state.roots) |root, recorded, in_state| {
        const e = root.entry;
        if (!std.mem.eql(u8, e.root_id, recorded.root_id) or !std.mem.eql(u8, e.label, recorded.label) or !std.mem.eql(u8, e.kind, recorded.kind) or
            !sameStrings(e.required_labels, recorded.required_labels) or e.retain_source != recorded.retain_source or !std.mem.eql(u8, e.origin, recorded.origin)) return false;
        if (!std.mem.eql(u8, e.root_id, in_state.root_id) or !std.mem.eql(u8, e.label, in_state.label) or !std.mem.eql(u8, e.kind, in_state.kind) or
            !sameStrings(e.required_labels, in_state.required_labels) or e.retain_source != in_state.retain_source or !std.mem.eql(u8, e.origin, in_state.origin)) return false;
    }

    // The files, one by one, against the state the generation binds.
    if (work.files.count() != work.order.items.len) return false;
    var position: usize = 0;
    var last_root: ?[]const u8 = null;
    var last_retains = false;
    for (held.state.files) |entry| {
        if (work.rootIndex(entry.root_id) == null) return false;
        if (position >= work.order.items.len) return false;
        const file = work.files.get(work.order.items[position]) orelse return false;
        position += 1;
        if (!std.mem.eql(u8, file.root_id, entry.root_id) or !std.mem.eql(u8, file.rel, entry.path) or file.status != entry.status) return false;
        if (file.fresh != null or file.moved_from != null or file.size != entry.size or file.mtime_ms != entry.mtime_ms) return false;
        if (!sameStrings(file.labels, entry.required_labels) or !std.mem.eql(u8, file.hash, entry.hash)) return false;
        if (!sameOptional(file.recorded_moved_from, entry.moved_from) or !sameOptional(file.chunker, entry.chunker)) return false;
        if (file.status == .pending) {
            if (file.prev_record != null) return false;
            continue;
        }
        const previous_record = file.prev_record orelse return false;
        if (!std.mem.eql(u8, previous_record, file.record)) return false;
        // What the build would take from the files' bytes must already be in the generation: a
        // source record that agrees with a text read this run, a profile record that carries the
        // file's time. A file the build would profile or retain for the first time is a change.
        if (last_root == null or !std.mem.eql(u8, last_root.?, file.root_id)) {
            last_root = file.root_id;
            last_retains = work.roots.items[work.rootIndex(file.root_id).?].entry.retain_source;
        }
        const retains = last_retains;
        if (retains and file.read != null) {
            const section = held.source orelse return false;
            const record = section.find(file.record) orelse return false;
            if (record.text_length != file.read.?.len or !std.mem.eql(u8, &std.fmt.bytesToHex(record.sha256, .lower), file.hash)) return false;
        }
        if (held.profile.?.find(file.record)) |recorded| {
            if (recorded.modified_ms != file.mtime_ms) return false;
        } else if (file.read != null or (retains and if (held.source) |section| section.find(file.record) != null else false)) return false;
    }
    if (position != work.order.items.len) return false;

    // The files given but not indexed in full.
    var counted: usize = 0;
    for (meta.skipped) |entry| {
        if (work.rootIndex(entry.root_id) == null) continue;
        counted += 1;
        const record = scope.recordPath(allocator, entry.root_id, entry.path) catch return false;
        defer allocator.free(record);
        const now = work.skipped.get(record) orelse return false;
        if (!std.mem.eql(u8, now.root_id, entry.root_id) or !std.mem.eql(u8, now.path, entry.path) or now.size != entry.size or
            !sameStrings(now.required_labels, entry.required_labels) or !sameOptional(now.reason, entry.reason)) return false;
    }
    if (counted != work.skipped.count()) return false;

    // S6-T57 (FR-58): the write before 0.13.16 encoded the file-name catalog again from the documents
    // and carried the file-name word section only after `carryLexical`'s checks, so a damaged or
    // absent section was mended by any update. A generation is kept only when both are whole in
    // that sense; where a read fails the call writes, as it did.
    if (mf.filename) |names| {
        const filename_field = @import("filename_field.zig");
        const catalog_len = filename_field.fileCount(prev.documents) orelse return false;
        // S6-T59: each file's size is compared with the manifest's record before it is read, as the
        // reader does (`filename_field.load`), so a section grown by a sync tool or a hand is never
        // read whole.
        const catalog_bytes = readWholeOfSize(allocator, io, dir, names.catalog_file, names.catalog_bytes) catch return false;
        defer allocator.free(catalog_bytes);
        const lexical_bytes = readWholeOfSize(allocator, io, dir, names.lexical_file, names.lexical_bytes) catch return false;
        defer allocator.free(lexical_bytes);
        if (!filename_field.sectionsKept(catalog_bytes, lexical_bytes, mf, catalog_len)) return false;
    }

    // `INDEX-STATE.json` is the pointer this generation's write would have left.
    const bound = mf.state.?;
    const expected = incremental_state.encodePointer(allocator, .{ .generation = current, .analyzer_id = mf.analyzer_id, .state_file = bound.file }) catch return false;
    defer allocator.free(expected);
    var buffer: [512]u8 = undefined;
    const found = dir.readFile(io, incremental_state.state_file, &buffer) catch return false;
    return std.mem.eql(u8, found, expected);
}

const Previous = struct {
    engine: engine_module.Engine,
    metadata: manifest.Manifest,
    source: ?source.Section,
    /// S4-T2 R3: the generation's bound recovery-state section (`HYBSTA01`
    /// or, since S4-T4, `HYBSTA02`), checked against the manifest; null when
    /// it binds none.
    state: ?[]const u8 = null,
    /// S6-T34 step 3: the previous lexical section read term by term (a
    /// `HYBLEX04` section, checked as the merge reads it); `engine.lexical_index` is then
    /// `Stream.view`: its document lengths and its section 4 and 5 bytes, no
    /// terms and no postings.
    stream: ?lexical_segment.Stream = null,
};

/// S6-T37: the previous generation's section files, mapped for the
/// write instead of read whole (documents, lexical, source, state, and from
/// S6-T52 the profile: the order of `PreviousSection`). A range is never written through (`PROT_READ`,
/// `MAP_PRIVATE`). The write releases them with `release`, in two places: right
/// after `buildGeneration` returns (its last reader, and before the publish,
/// whose prune may unlink the file a range maps), and by a `defer` on every
/// other way out of `applyParsed`; `release` is idempotent.
const PreviousMaps = struct {
    ranges: [5]engine_module.MappedBytes = .{ &.{}, &.{}, &.{}, &.{}, &.{} },

    fn release(maps: *PreviousMaps) void {
        for (&maps.ranges) |*range| {
            if (range.len != 0) snapshot_open.unmap(range.*);
            range.* = &.{};
        }
    }
};

const PreviousSection = enum(usize) { documents, lexical, source, state, profile };

const map_supported = switch (@import("builtin").os.tag) {
    .windows, .wasi, .freestanding => false,
    else => true,
};

/// S6-T37, test builds only: which previous sections' mappings are refused
/// (documents, lexical, source, state, profile), as a file system without `mmap` or an
/// exhausted address space would; the write then reads each refused section.
pub var test_refuse_write_map: [5]bool = .{ false, false, false, false, false };

/// S6-T37, test builds only: the ranges the last write mapped, so a test can
/// ask the system whether they are still mapped after it returned.
pub var test_write_ranges: [5]engine_module.MappedBytes = .{ &.{}, &.{}, &.{}, &.{}, &.{} };

/// S6-T38, test builds only: the write makes no scratch (as a platform without
/// one would), so it holds every section in memory.
pub var test_refuse_scratch: bool = false;

/// S6-T38, test builds only: called right after the scratch mappings are
/// released, which is right after the publish (or its failure), where the
/// write has allocated nothing since the release.
pub var test_after_scratch_release: ?*const fn () void = null;

/// S6-T52, test builds only: the allocator under `Work.tables`, so that a test can count what the
/// tables still hold at a named point. Null is the page allocator.
pub var test_tables_allocator: ?std.mem.Allocator = null;

/// S6-T52, test builds only: called when the change loop and the counts are done and `initial` has
/// been released, right before the generation is built (the "changes" mark).
pub var test_after_changes: ?*const fn () void = null;

fn tablesAllocator() std.mem.Allocator {
    if (@import("builtin").is_test) if (test_tables_allocator) |named| return named;
    return std.heap.page_allocator;
}

/// S6-T37, test builds only: called when the write is about to publish, after
/// its mappings are released, so a test can ask the system whether they are.
pub var test_before_publish: ?*const fn () void = null;

/// `name` mapped read-only and private for its whole length (the length the
/// opened handle reports, so a section longer or shorter than the manifest
/// says is refused by the size checks as when it was read), or read whole
/// into `allocator` when it cannot be mapped (the call is refused, the file
/// is empty, the platform has no `mmap`). A file that cannot be opened or
/// stat-ed is read, which fails with the error it always did. The range is
/// recorded in `maps` for `release`.
fn mapOrRead(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, name: []const u8, which: PreviousSection, maps: *PreviousMaps) ![]const u8 {
    if (map_supported and !(@import("builtin").is_test and test_refuse_write_map[@intFromEnum(which)])) mapped: {
        const file = dir.openFile(io, name, .{}) catch break :mapped;
        defer file.close(io);
        const stat = file.stat(io) catch break :mapped;
        const size = std.math.cast(usize, stat.size) orelse break :mapped;
        if (size == 0) break :mapped;
        const range = snapshot_open.mapReadOnly(file.handle, size) orelse break :mapped;
        snapshot_open.adviseWillNeed(range, .update, @intFromEnum(which));
        maps.ranges[@intFromEnum(which)] = range;
        if (@import("builtin").is_test) test_write_ranges[@intFromEnum(which)] = range;
        return range;
    }
    return readWhole(allocator, io, dir, name);
}

fn readWhole(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, name: []const u8) ![]u8 {
    const stat = try dir.statFile(io, name, .{});
    const size = std.math.cast(usize, stat.size) orelse return error.IndexTooLarge;
    const buffer = try allocator.alloc(u8, size);
    const bytes = try dir.readFile(io, name, buffer);
    if (@import("builtin").is_test and std.mem.eql(u8, name, publication.current_manifest_file)) _ = snapshot_open.test_manifest_reads.fetchAdd(1, .monotonic);
    return bytes;
}

/// S6-T59: the current `MANIFEST` as one update read it: its bytes (which `decoded`'s strings lie
/// in, and which stay as long as the call's allocator holds them) and the value decoded from them.
const KnownManifest = struct { bytes: []const u8, decoded: manifest.Manifest };

/// `readWhole` of a file that must be `expected` bytes long: its size is compared first, and a file
/// of another size is refused (`error.SizeNotRecorded`) before a byte of it is allocated or read.
fn readWholeOfSize(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, name: []const u8, expected: usize) ![]u8 {
    const stat = try dir.statFile(io, name, .{});
    if (stat.size != expected) return error.SizeNotRecorded;
    return readWhole(allocator, io, dir, name);
}

/// The current generation, read once: each section's checksum is computed
/// once (by each section's `inspect`; S4-T13 ruling 3: the source section's
/// too, which `openIndexed` computed twice; S4-T14: and its line maps are
/// bounded, not walked against their bytes), where `snapshot_open.open` plus `openSource`
/// recompute the document and lexical checksums three times and the source
/// checksum twice. A writer reads the whole previous generation on every
/// call, so this is NFR-12's one-changed-file cost. Same errors as
/// `snapshot_open.open` for a lost file (`error.FileNotFound`: a missing
/// section, healed by a full re-index).
fn openPrevious(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, known: ?KnownManifest, stages: *Stages, decode_lexical: bool, maps: *PreviousMaps) !Previous {
    // S6-T59: the manifest the update read and decoded under the lease; without one (`MANIFEST` was
    // missing) the read is made here and fails as it always did.
    const metadata = if (known) |read| read.decoded else blk: {
        const manifest_encoded = try readWhole(allocator, io, dir, publication.current_manifest_file);
        break :blk try manifest.decode(manifest_encoded);
    };
    stages.sub("open_previous.manifest");
    const documents_encoded = try mapOrRead(allocator, io, dir, metadata.documents_file, .documents, maps);
    stages.sub("open_previous.documents_read");
    const lexical_encoded = try mapOrRead(allocator, io, dir, metadata.lexical_file, .lexical, maps);
    stages.sub("open_previous.lexical_read");
    var section: ?source.Section = null;
    var source_header: ?source.Header = null;
    var source_bytes: []const u8 = &.{};
    if (metadata.hasSource()) {
        const bytes = try mapOrRead(allocator, io, dir, metadata.source_file, .source, maps);
        stages.sub("open_previous.source_read");
        if (bytes.len != metadata.source_bytes) return error.SourceSectionSizeMismatch;
        // S4-T13 ruling 3: the checksum once (`openIndexed` computed it
        // twice). S4-T14: then the file table and each line map's varint
        // bounds (`source.openTable`), not every map against its bytes: the
        // checksum refuses a damaged section and the walk a malformed one; a
        // checksum-valid map that disagrees with its bytes (only a wrong
        // writer makes one) is carried as it is, and a reader refuses that
        // one file at its first read (`capacity`, `InvalidLineMap`) until an
        // update changes the file's bytes.
        const header = try source.inspect(bytes);
        if (header.checksum != metadata.source_checksum) return error.SourceSectionChecksumMismatch;
        if (!metadata.xxh3_sections and header.checksum_kind != .fnv1a64) return error.InvalidSourceSection;
        // S6-T7: `HYBSRC02` exactly under `flag_text_once`.
        if ((header.format == 2) != metadata.text_once) return error.InvalidSourceSection;
        stages.sub("open_previous.source_checksum");
        source_header = header;
        source_bytes = bytes;
    }
    // S4-T2 R3: the bound recovery state. A wrong size, header or checksum
    // refuses the write (`StateSectionSizeMismatch`,
    // `StateSectionChecksumMismatch`, `InvalidStateSection`); readers never
    // read the section, so the generation stays queryable.
    var state_bytes: ?[]const u8 = null;
    if (metadata.state) |bound| {
        const bytes = try mapOrRead(allocator, io, dir, bound.file, .state, maps);
        try manifest.validateState(metadata, bytes);
        state_bytes = bytes;
    }
    stages.sub("open_previous.state");
    // The checks of `manifest.validateSnapshot`, with the document section's
    // checksum computed once (by `segment.inspect`, against the stored value
    // that must equal the manifest's).
    if (documents_encoded.len != metadata.documents_bytes) return error.DocumentSectionSizeMismatch;
    if (lexical_encoded.len != metadata.lexical_bytes) return error.LexicalSectionSizeMismatch;
    if (storedChecksum(documents_encoded, documentsHeaderLength(documents_encoded)) != metadata.documents_checksum) return error.DocumentSectionChecksumMismatch;
    if (lexicalStoredChecksum(lexical_encoded) != metadata.lexical_checksum) return error.LexicalSectionChecksumMismatch;
    const vector_count = std.math.mul(usize, metadata.document_count, metadata.vector_dimensions) catch return error.IndexTooLarge;
    // S4-T13 ruling 1: `segment.decode` and `lexical_segment.decode` as
    // their parts (`inspect`, then the decode of the inspected bytes).
    const documents_header = try segment.inspect(documents_encoded);
    stages.sub("open_previous.documents_checksum");
    if ((documents_header.format_version == segment.version_v5) != metadata.text_once) return error.InvalidDocumentSection;
    const documents = try segment.decodeInspectedWith(documents_encoded, documents_header, try allocator.alloc(hybrid.Document, metadata.document_count), try allocator.alloc(f32, vector_count), allocator, metadata.hasSource());
    stages.sub("open_previous.documents_decode");
    // S6-T7: the source section after the documents, which a `HYBSRC02`
    // section is bound to.
    if (source_header) |header| {
        section = try source.openTableBound(allocator, source_bytes, header, .{ .documents_encoded = documents_encoded, .documents = documents });
        stages.sub("open_previous.source_open");
    }
    const lexical_header = try lexical_segment.inspect(lexical_encoded);
    stages.sub("open_previous.lexical_checksum");
    // S6-T34 step 3: a `HYBLEX04` section (every generation since S6-T8) is
    // not decoded: the merge reads it term by term, and `Stream.next` and
    // `finish` make every check `decodeV3` makes, in its order and with its
    // errors, without the arrays (S6-T38 ruling 12: the pass that did this
    // before the merge is gone, the merge's is the only one; see
    // `buildPositionalMerged` for a write that merges nothing). Any other
    // section is decoded as before.
    var stream: ?lexical_segment.Stream = null;
    errdefer if (stream) |*opened| opened.deinit();
    const lexical_index = if (lexical_header.version == lexical_segment.version_v4 and !decode_lexical) streamed: {
        // `decodeWith`'s capacity checks, in its order.
        if (metadata.term_count < lexical_header.term_count) return error.TermCapacityTooSmall;
        if (metadata.posting_count < lexical_header.posting_count) return error.PostingCapacityTooSmall;
        if (metadata.document_count < lexical_header.document_count) return error.DocumentLengthCapacityTooSmall;
        const lengths = try allocator.alloc(u32, metadata.document_count);
        // S6-T38 ruling 12: no `verify` walk here. The merge's own pass over
        // the section (`mergeStreamed`, then `finish`) makes the same checks
        // with the same errors, and a write that merges nothing
        // (`buildPositionalMerged`'s fresh branch) verifies there.
        var opened = try lexical_segment.Stream.open(lexical_encoded, lexical_header, lengths, std.heap.page_allocator);
        errdefer opened.deinit();
        stream = opened;
        break :streamed opened.view(lengths);
    } else try lexical_segment.decodeWith(lexical_encoded, try allocator.alloc(postings.TermEntry, metadata.term_count), try allocator.alloc(postings.Posting, metadata.posting_count), try allocator.alloc(u32, metadata.document_count), .{ .validate_positions = false, .inspected = lexical_header, .term_text_allocator = allocator });
    // S4-T13 ruling 2: without the walk of sections 4 and 5 (the reader's
    // deferred setting since S4-T1). The bytes' XXH3-64 checksum has just
    // matched the stored value, and the stored value the manifest's, so a
    // damaged section is already refused; what the walk would add is a
    // check of a checksum-valid section that is inconsistent, which only a
    // wrong writer produces. The writer still walks every position it
    // carries: the merge (`mergeStreamed` for a `HYBLEX04` section,
    // `mergeCarried` for an older one) counts each posting's ordinals and each
    // document's offsets and refuses a section that ends early or has bytes
    // left over (`InvalidLexicalSection`), and every ordinal and offset of
    // what it writes is validated before anything is published: by
    // `encodeV3AllocMarked`'s whole-index walk on the decoding path, by
    // `mergeStreamed`'s walk of what it writes (S6-T34 step 3) on the other.
    stages.sub("open_previous.lexical_decode");
    // S6-T38 ruling 12: these checks used to follow the stream's verify, so a
    // section the stream refuses was refused with the stream's error before
    // any of them. The verify is gone from the open (the merge reads the
    // section once), so a refusal here walks the section first (`streamFirst`)
    // and gives the stream's error if there is one: the same error as before,
    // and no cost on a write that goes on.
    if (documents.len != metadata.document_count or lexical_index.document_lengths.len != documents.len) return streamFirst(&stream, error.DocumentCountMismatch);
    // The counts the section holds (a streamed section's view has no terms).
    const lexical_terms = if (stream) |opened| opened.header.term_count else lexical_index.terms.len;
    const lexical_postings = if (stream) |opened| opened.header.posting_count else lexical_index.postings.len;
    if (lexical_terms != metadata.term_count) return streamFirst(&stream, error.TermCountMismatch);
    if (lexical_postings != metadata.posting_count) return streamFirst(&stream, error.PostingCountMismatch);
    if ((lexical_index.positions != null) != metadata.has_positions) return streamFirst(&stream, error.InvalidLexicalSection);
    var labeled = false;
    for (documents) |document| if (document.required_labels.len != 0) {
        labeled = true;
    };
    return .{ .engine = .{
        .generation = metadata.generation,
        .analyzer_id = metadata.analyzer_id,
        .embedding_model_id = metadata.embedding_model_id,
        .vector_dimensions = metadata.vector_dimensions,
        .documents = documents,
        .lexical_index = lexical_index,
        .filename_index_enabled = metadata.filename != null,
        .labeled_documents = labeled,
    }, .metadata = metadata, .source = section, .state = state_bytes, .stream = stream };
}

/// S6-T38 ruling 12: `err`, unless the previous lexical section, read as a
/// `Stream`, is itself refused: then the stream's error, as when the open
/// verified it before these checks. A section read by the decoding path
/// (`stream` null) was checked whole already, so `err` stands.
fn streamFirst(stream: *?lexical_segment.Stream, err: anytype) (@TypeOf(err) || lexical_segment.DecodeError) {
    if (@import("builtin").is_test) test_verify_fallbacks += 1;
    if (stream.*) |*opened| {
        const walk = std.heap.page_allocator.alloc(postings.Posting, opened.header.document_count) catch return err;
        defer std.heap.page_allocator.free(walk);
        opened.verify(walk) catch |found| return found;
    }
    return err;
}

/// S6-T7: the documents section's header length by its version (record
/// v5's is 56 bytes; v3 and v4's 36). The bytes' length was checked
/// against the manifest's; `storedChecksum` bounds the read.
fn documentsHeaderLength(encoded: []const u8) usize {
    if (encoded.len >= 10 and std.mem.readInt(u16, encoded[8..10], .little) == segment.version_v5) return segment_v5.header_length;
    return segment.header_length;
}

/// The checksum a section stores as the last eight bytes of its header
/// (`segment-format-v4.md`, `source-section-v1.md`); the decoder that reads
/// the section verifies it against the bytes.
fn lexicalStoredChecksum(encoded: []const u8) u64 {
    if (encoded.len < 8) return 0;
    // S6-T4: the header length by magic (`HYBLEX03`'s is 88 bytes).
    const length = lexical_segment.headerLengthOfBytes(encoded);
    if (length == 0) return 0;
    return storedChecksum(encoded, length);
}

fn storedChecksum(encoded: []const u8, header_length: usize) u64 {
    if (encoded.len < header_length) return 0;
    return std.mem.readInt(u64, encoded[header_length - 8 ..][0..8], .little);
}

fn rootDeclaredLater(batch: Batch, root_id: []const u8) bool {
    return declaredRoot(batch, root_id) != null;
}

fn declaredRoot(batch: Batch, root_id: []const u8) ?RootDecl {
    for (batch.roots) |decl| if (std.mem.eql(u8, decl.root_id, root_id)) return decl;
    return null;
}

fn noteTouch(allocator: std.mem.Allocator, work: *Work, conflicts: *std.ArrayList(Conflict), root_id: []const u8, path: []const u8, record: []const u8, op: Op) !void {
    const gop = try work.touched.getOrPut(allocator, record);
    if (gop.found_existing) try conflicts.append(allocator, .{ .root_id = root_id, .path = path, .replaced = gop.value_ptr.*, .by = op });
    gop.value_ptr.* = op;
}

fn tombstone(allocator: std.mem.Allocator, work: *Work, too_large: *std.ArrayList(PathRef), change: Change, record: []const u8) !void {
    try too_large.append(allocator, .{ .root_id = change.root_id, .path = change.path });
    try work.skip(change, record, "too_large");
    if (work.files.fetchRemove(record)) |_| try work.gone.put(allocator, record, .too_large);
}

fn markCarried(work: *Work, record: []const u8) void {
    if (work.files.getPtr(record)) |file| file.carried_after_failure = true;
}

/// What a file's read and caps decided (S6-T24: shared by `apply` and the
/// folder source of `scan`, `readChecked`).
pub const ReadOutcome = union(enum) {
    /// The bytes, valid UTF-8 (owned by the allocator passed in).
    ok: []const u8,
    /// Its size could not be stated, it could not be read, or it is not UTF-8.
    unreadable,
    /// Over `max_file_bytes`.
    too_large,
    /// The batch's byte budget is spent (`Budget.exhaust`).
    over_budget,
    /// Read, then sniffed binary (`ReadCaps.sniff`); the bytes read.
    binary: usize,
};

/// The caps `readChecked` applies.
pub const ReadCaps = struct {
    max_file_bytes: u64 = default_max_file_bytes,
    /// A byte budget across files, or null for none: `spent` so far, `max`
    /// the batch's cap, `over` once a file was refused for it (it stays so).
    budget: ?struct { spent: u64, max: u64, over: bool } = null,
    /// Sniff the bytes read (`indexer.sniff`): a walked name outside the 19.
    sniff: bool = false,
};

/// One file's read and caps, in `apply`'s order (S6-T24 ruling 8, moved out
/// of `applyParsed` with no change of behaviour): a size that could not be
/// stated (`size == null`) is `unreadable`; over `max_file_bytes` is
/// `too_large`; over the budget is `over_budget`; then the read (any error,
/// or a `.file` whose size changed, is `unreadable`), the sniff when asked
/// (`binary`) and the UTF-8 check (`unreadable`). `local_root` is the root's
/// local path for `.file` content, unused for `.walk`.
pub fn readChecked(allocator: std.mem.Allocator, io: std.Io, content: Content, local_root: ?[]const u8, size: ?u64, caps: ReadCaps) !ReadOutcome {
    const known_size = size orelse return .unreadable;
    if (known_size > caps.max_file_bytes) return .too_large;
    if (caps.budget) |b| if (b.over or b.spent + known_size > b.max) return .over_budget;
    const length = std.math.cast(usize, known_size) orelse return .unreadable;
    const read = readContent(allocator, io, content, local_root, length) catch null;
    const got = read orelse return .unreadable;
    if (caps.sniff and indexer.sniff(got[0..@min(got.len, indexer.sniff_head_bytes)], got.len) == .binary) return .{ .binary = got.len };
    if (!std.unicode.utf8ValidateSlice(got)) return .unreadable;
    return .{ .ok = got };
}

/// `readChecked` for a file of a walked folder: its size from `statFile`.
pub fn readWalkedFile(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, sub_path: []const u8, caps: ReadCaps) !ReadOutcome {
    const size: ?u64 = if (dir.statFile(io, sub_path, .{})) |stat| stat.size else |_| null;
    return readChecked(allocator, io, .{ .walk = .{ .dir = dir, .sub_path = sub_path } }, null, size, caps);
}

fn readContent(allocator: std.mem.Allocator, io: std.Io, content: Content, local_root: ?[]const u8, length: usize) !?[]const u8 {
    const buffer = try allocator.alloc(u8, length);
    switch (content) {
        .walk => |w| return try w.dir.readFile(io, w.sub_path, buffer),
        .file => |abs| {
            var file = try openConfined(io, local_root.?, abs);
            defer file.close(io);
            const stat = try file.stat(io);
            if (stat.size != length) return null;
            var reader = file.reader(io, &.{});
            try reader.interface.readSliceAll(buffer);
            return buffer;
        },
        else => unreachable,
    }
}

// Each component is opened relative to the previous pinned directory.
// A concurrent replacement can no longer redirect a multi-component open.
/// Open absolute `absolute` under the declared root `root_path` (S4-T2 R5):
/// the root itself is opened once, following links in its own path (a root
/// under `/tmp` on macOS, or any root reached through a linked folder, is a
/// real root), and every component below it is opened without following
/// links, so nothing under the root can lead outside it. PR #21 walked from
/// `/` without following links, which refused every root whose path has a
/// linked prefix.
fn openConfined(io: std.Io, root_path: []const u8, absolute: []const u8) !std.Io.File {
    const base = std.mem.trimEnd(u8, root_path, "/");
    if (absolute.len <= base.len + 1 or !std.mem.startsWith(u8, absolute, base) or absolute[base.len] != '/') return error.AccessDenied;
    var current = try std.Io.Dir.openDirAbsolute(io, if (base.len == 0) "/" else base, .{});
    defer current.close(io);
    var parts = std.mem.splitScalar(u8, absolute[base.len + 1 ..], '/');
    while (parts.next()) |part| {
        if (part.len == 0 or std.mem.eql(u8, part, ".") or std.mem.eql(u8, part, "..")) return error.AccessDenied;
        if (parts.peek() == null) return current.openFile(io, part, .{ .follow_symlinks = false });
        const next = try current.openDir(io, part, .{ .follow_symlinks = false });
        current.close(io);
        current = next;
    }
    return error.AccessDenied;
}

const Confinement = union(enum) { outside, symlink, missing, size: u64 };

/// Whether absolute `file` lies under `root_path` with no symlink below the
/// root (each component is checked without following links), and its size.
fn confineFile(allocator: std.mem.Allocator, io: std.Io, root_path: []const u8, file: []const u8) !Confinement {
    const base = std.mem.trimEnd(u8, root_path, "/");
    if (file.len <= base.len + 1 or !std.mem.startsWith(u8, file, base) or file[base.len] != '/') return .outside;
    const rest = file[base.len + 1 ..];
    if (!validRelativePath(rest)) return .outside;
    var root_dir = std.Io.Dir.openDirAbsolute(io, if (base.len == 0) "/" else base, .{}) catch return .missing;
    defer root_dir.close(io);
    var end: usize = 0;
    while (end <= rest.len) {
        const next = std.mem.indexOfScalarPos(u8, rest, end, '/') orelse rest.len;
        const prefix = rest[0..next];
        const stat = root_dir.statFile(io, prefix, .{ .follow_symlinks = false }) catch return .missing;
        if (stat.kind == .sym_link) return .symlink;
        if (next == rest.len) {
            if (stat.kind != .file) return .missing;
            return .{ .size = stat.size };
        }
        if (stat.kind != .directory) return .missing;
        end = next + 1;
    }
    _ = allocator;
    return .missing;
}

// ------------------------------------------------- the previous generation ---

/// S4-T16 ruling 2: the previous generation's documents by record path.
/// Every generation `buildGeneration` has written since S3-T3 (`b18c2bd`),
/// `searchd index` included, lists its files in record-path order and each
/// file's records together, so a path's records are one range
/// `[first, end)`. `build` checks that on every open: the paths of
/// consecutive runs strictly ascending (one compare per run) and no path
/// starting a second run (the map's own insert). A generation that breaks
/// either (an `import-json` generation keeps its input's order; a
/// hand-built one) takes the list of indices per path the writer used
/// before, with the same results.
/// S4-T16 ruling 2, test builds only: how many `PreviousDocs.build` calls
/// took the list fallback.
pub var test_previous_docs_fallbacks: usize = 0;

const PreviousDocs = struct {
    const Range = struct { first: u32, end: u32 };
    /// One path's records (the sorted form), in path order.
    const Run = struct { path: []const u8, range: Range };

    /// A path's record indices, ascending, in either form.
    const Indices = union(enum) {
        range: Range,
        list: []const usize,

        fn len(indices: Indices) usize {
            return switch (indices) {
                .range => |r| r.end - r.first,
                .list => |l| l.len,
            };
        }

        fn at(indices: Indices, k: usize) usize {
            return switch (indices) {
                .range => |r| r.first + k,
                .list => |l| l[k],
            };
        }
    };

    /// The invariant held: `runs` (path order) and `ranges` (by path).
    sorted: bool = false,
    runs: []const Run = &.{},
    ranges: std.StringHashMapUnmanaged(Range) = .empty,
    /// The fallback: every record's index per path, in record order.
    lists: std.StringHashMapUnmanaged(std.ArrayList(usize)) = .empty,

    fn build(allocator: std.mem.Allocator, documents: []const hybrid.Document) !PreviousDocs {
        // The runs, and the order between them.
        var run_count: usize = 0;
        var ordered = documents.len <= std.math.maxInt(u32);
        if (ordered) for (documents, 0..) |document, index| {
            if (index > 0) {
                const before = documents[index - 1].path;
                if (std.mem.eql(u8, before, document.path)) continue;
                if (std.mem.order(u8, before, document.path) != .lt) {
                    ordered = false;
                    break;
                }
            }
            run_count += 1;
        };
        if (ordered) {
            const runs = try allocator.alloc(Run, run_count);
            var ranges = std.StringHashMapUnmanaged(Range).empty;
            try ranges.ensureTotalCapacity(allocator, @intCast(run_count));
            var first: usize = 0;
            var run: usize = 0;
            const contiguous = while (first < documents.len) : (run += 1) {
                const path = documents[first].path;
                var end = first + 1;
                while (end < documents.len and std.mem.eql(u8, documents[end].path, path)) end += 1;
                const gop = ranges.getOrPutAssumeCapacity(path);
                if (gop.found_existing) break false;
                const range = Range{ .first = @intCast(first), .end = @intCast(end) };
                gop.value_ptr.* = range;
                runs[run] = .{ .path = path, .range = range };
                first = end;
            } else true;
            if (contiguous) return .{ .sorted = true, .runs = runs, .ranges = ranges };
        }
        if (@import("builtin").is_test) test_previous_docs_fallbacks += 1;
        var lists = std.StringHashMapUnmanaged(std.ArrayList(usize)).empty;
        for (documents, 0..) |document, index| {
            const gop = try lists.getOrPut(allocator, document.path);
            if (!gop.found_existing) gop.value_ptr.* = .empty;
            try gop.value_ptr.append(allocator, index);
        }
        return .{ .lists = lists };
    }

    fn get(docs: *const PreviousDocs, path: []const u8) ?Indices {
        if (docs.sorted) return if (docs.ranges.get(path)) |range| .{ .range = range } else null;
        return if (docs.lists.get(path)) |list| .{ .list = list.items } else null;
    }

    fn contains(docs: *const PreviousDocs, path: []const u8) bool {
        return if (docs.sorted) docs.ranges.contains(path) else docs.lists.contains(path);
    }

    /// The distinct paths.
    fn count(docs: *const PreviousDocs) usize {
        return if (docs.sorted) docs.runs.len else docs.lists.count();
    }

    const Entry = struct { path: []const u8, indices: Indices };

    /// Every path once: in path order (sorted form), or the list map's order.
    const Iterator = struct {
        docs: *const PreviousDocs,
        run: usize = 0,
        lists: std.StringHashMapUnmanaged(std.ArrayList(usize)).Iterator,

        fn next(it: *Iterator) ?Entry {
            if (it.docs.sorted) {
                if (it.run == it.docs.runs.len) return null;
                const run = it.docs.runs[it.run];
                it.run += 1;
                return .{ .path = run.path, .indices = .{ .range = run.range } };
            }
            const entry = it.lists.next() orelse return null;
            return .{ .path = entry.key_ptr.*, .indices = .{ .list = entry.value_ptr.items } };
        }
    };

    fn iterator(docs: *const PreviousDocs) Iterator {
        return .{ .docs = docs, .lists = docs.lists.iterator() };
    }
};

fn testDocument(path: []const u8) hybrid.Document {
    return .{ .id = "", .text = "", .vector = &.{}, .path = path, .start_line = 1, .end_line = 1 };
}

fn expectPreviousDocs(paths: []const []const u8, sorted: bool) !void {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    const documents = try a.alloc(hybrid.Document, paths.len);
    for (paths, documents) |path, *document| document.* = testDocument(path);
    const fallbacks = test_previous_docs_fallbacks;
    const docs = try PreviousDocs.build(a, documents);
    try std.testing.expectEqual(sorted, docs.sorted);
    try std.testing.expectEqual(fallbacks + @intFromBool(!sorted), test_previous_docs_fallbacks);
    // Every path's indices are exactly today's list: every record index
    // with that path, ascending.
    var distinct: usize = 0;
    for (paths, 0..) |path, index| {
        var expected = std.ArrayList(usize).empty;
        for (paths, 0..) |other, other_index| if (std.mem.eql(u8, other, path)) try expected.append(a, other_index);
        if (expected.items[0] == index) distinct += 1;
        const got = docs.get(path).?;
        try std.testing.expectEqual(expected.items.len, got.len());
        for (expected.items, 0..) |want, k| try std.testing.expectEqual(want, got.at(k));
        try std.testing.expect(docs.contains(path));
    }
    try std.testing.expectEqual(distinct, docs.count());
    try std.testing.expect(docs.get("not-a-path") == null);
    var seen: usize = 0;
    var it = docs.iterator();
    var last: ?[]const u8 = null;
    while (it.next()) |entry| {
        seen += 1;
        try std.testing.expectEqual(docs.get(entry.path).?.at(0), entry.indices.at(0));
        if (sorted) {
            if (last) |l| try std.testing.expect(std.mem.order(u8, l, entry.path) == .lt);
            last = entry.path;
        }
    }
    try std.testing.expectEqual(distinct, seen);
}

test "S4-T16 ruling 2: the previous documents by range, and the list fallback when the order or contiguity breaks" {
    try expectPreviousDocs(&.{}, true);
    try expectPreviousDocs(&.{"home/a.md"}, true);
    try expectPreviousDocs(&.{ "home/a.md", "home/a.md", "home/a.md", "home/b.txt", "school/c.md", "school/c.md" }, true);
    // Paths that share prefixes, in byte order (`.` 0x2e, `/` 0x2f, `0` 0x30).
    try expectPreviousDocs(&.{ "h/a", "h/a", "h/a.md", "h/a/b", "h/a/b", "h/a0" }, true);
    // Descending but contiguous: the order check alone sends it to the lists.
    try expectPreviousDocs(&.{ "h/c", "h/b", "h/b", "h/a" }, false);
    // One path's records split by another's: out of order and not contiguous.
    try expectPreviousDocs(&.{ "h/a", "h/b", "h/a", "h/c" }, false);
    // Equal neighbours only after a run ends: `a`, `b`, `b`, then `a` again.
    try expectPreviousDocs(&.{ "h/a", "h/b", "h/b", "h/a" }, false);
}

fn loadPrevious(
    allocator: std.mem.Allocator,
    work: *Work,
    prev: engine_module.Engine,
    meta: ?manifest.Meta,
    section: ?source.Section,
    state: ?incremental_state.State,
    previous_docs: *PreviousDocs,
    stages: *Stages,
) !void {
    const roots: []const manifest.RootEntry = if (meta) |m| m.roots else &scope.legacy_roots;
    for (roots) |root| try work.roots.append(allocator, .{ .entry = root });
    if (meta) |m| for (m.skipped) |entry| {
        if (work.rootIndex(entry.root_id) == null) continue;
        try work.skipped.put(allocator, try scope.recordPath(allocator, entry.root_id, entry.path), entry);
    };
    // S4-T16 ruling 1: `load_previous`'s parts as sub-stages.
    stages.sub("load_previous.roots");
    previous_docs.* = try PreviousDocs.build(allocator, prev.documents);
    stages.sub("load_previous.previous_docs");
    const meta_chunkers: ?manifest.Meta = meta;
    // S4-T16 ruling 5(c): set when every previous path is already a file of
    // the work table after the state loop (below).
    var all_named = false;

    if (state) |s| {
        // S4-T16 ruling 5(a): both tables sized once for the state's files
        // (`initial` is filled in the same loops as `files`, ruling 3).
        try work.files.ensureTotalCapacity(work.tables, @intCast(s.files.len));
        try work.initial.ensureTotalCapacity(work.tables, @intCast(s.files.len));
        try work.order.ensureTotalCapacityPrecise(work.tables, s.files.len);
        var ascending = true;
        // S4-T16 ruling 5(b): whether a state record has previous records
        // is needed only for an entry without a chunker. When the previous
        // documents are in the range form and the state's records ascend
        // strictly (the writer writes both in record order), one forward
        // walk over the runs answers it with a compare per record, and
        // `matched` counts the runs some state record named; otherwise it
        // is looked up only for an entry without a chunker.
        var walk = previous_docs.sorted;
        var run: usize = 0;
        var matched: usize = 0;
        var last: ?[]const u8 = null;
        for (s.files) |entry| {
            if (work.rootIndex(entry.root_id) == null) continue;
            const record = try scope.recordPath(allocator, entry.root_id, entry.path);
            if (last) |l| if (std.mem.order(u8, l, record) != .lt) {
                ascending = false;
                walk = false;
            };
            last = record;
            const position: u32 = @intCast(work.order.items.len);
            work.order.appendAssumeCapacity(record);
            var walked: ?PreviousDocs.Indices = null;
            if (walk) {
                const runs = previous_docs.runs;
                while (run < runs.len) {
                    if (std.mem.eql(u8, runs[run].path, record)) {
                        walked = .{ .range = runs[run].range };
                        matched += 1;
                        run += 1;
                        break;
                    }
                    if (std.mem.order(u8, runs[run].path, record) != .lt) break;
                    run += 1;
                }
            }
            const chunker_id = entry.chunker orelse chunker_id: {
                const indices = if (walk) walked else previous_docs.get(record);
                break :chunker_id if (indices) |found| chunkerOf(prev, meta_chunkers, found) else null;
            };
            try putLoaded(allocator, work, .{
                .root_id = entry.root_id,
                .rel = entry.path,
                .record = record,
                .status = entry.status,
                .hash = entry.hash,
                .size = entry.size,
                .mtime_ms = entry.mtime_ms,
                .labels = entry.required_labels,
                .chunker = chunker_id,
                .prev_record = if (entry.status == .indexed) record else null,
                .recorded_moved_from = entry.moved_from,
                .order = position,
            });
        }
        work.order_ascending = ascending;
        // S4-T16 ruling 5(c), why the skip is exact: `walk` still set means
        // the records put above ascend strictly (so each is one distinct
        // key of `work.files`) and the runs ascend strictly (the range
        // form), so the walk paired each matched run with exactly one of
        // those keys, equal by bytes. `matched` equal to the number of runs
        // therefore means every previous path is a key of `work.files`, so
        // every pass of the loop below would stop at its first `continue`
        // and change nothing. A state that misses a path (or a walk that
        // stopped) runs the loop as before.
        all_named = walk and matched == previous_docs.runs.len;
    } else if (meta) |m| {
        try work.files.ensureTotalCapacity(work.tables, @intCast(m.pending.len + m.unchunked.len));
        try work.initial.ensureTotalCapacity(work.tables, @intCast(m.pending.len + m.unchunked.len));
        for (m.pending) |entry| {
            if (work.rootIndex(entry.root_id) == null) continue;
            const record = try scope.recordPath(allocator, entry.root_id, entry.path);
            try putLoaded(allocator, work, .{ .root_id = entry.root_id, .rel = entry.path, .record = record, .status = .pending, .hash = "", .size = entry.size, .mtime_ms = null, .labels = entry.required_labels, .chunker = null, .prev_record = null });
        }
        for (m.unchunked) |entry| {
            if (work.rootIndex(entry.root_id) == null) continue;
            const record = try scope.recordPath(allocator, entry.root_id, entry.path);
            const retained = if (section) |sec| sec.find(record) else null;
            try putLoaded(allocator, work, .{
                .root_id = entry.root_id,
                .rel = entry.path,
                .record = record,
                .status = .indexed,
                .hash = if (retained) |r| try allocator.dupe(u8, &std.fmt.bytesToHex(r.sha256, .lower)) else "",
                .size = entry.size,
                .mtime_ms = null,
                .labels = entry.required_labels,
                .chunker = chunker.kindForPath(entry.path).id(),
                .prev_record = record,
            });
        }
    }
    stages.sub("load_previous.state_files");
    // Records the state does not name (no trusted state, or a state that
    // missed them): rebuilt from the generation (the source section's hash
    // when the bytes were retained).
    if (@import("builtin").is_test) {
        if (all_named) test_not_in_state_skipped += 1 else test_not_in_state_walked += 1;
    }
    var it = previous_docs.iterator();
    while (!all_named) {
        const entry = it.next() orelse break;
        const record = entry.path;
        if (work.files.contains(record)) continue;
        const root_index = scope.rootOfPath(roots, record) orelse continue;
        const root = roots[root_index];
        const first = prev.documents[entry.indices.at(0)];
        const retained = if (section) |sec| sec.find(record) else null;
        try putLoaded(allocator, work, .{
            .root_id = root.root_id,
            .rel = scope.relativePath(root, record),
            .record = record,
            .status = .indexed,
            .hash = if (retained) |r| try allocator.dupe(u8, &std.fmt.bytesToHex(r.sha256, .lower)) else "",
            .size = if (retained) |r| r.bytes.len else null,
            .mtime_ms = null,
            .labels = try scope.fileLabels(allocator, first.required_labels, &.{}),
            .chunker = chunkerOf(prev, meta_chunkers, entry.indices),
            .prev_record = record,
        });
    }
    stages.sub("load_previous.not_in_state");
}

/// S4-T16 ruling 5(c), test builds only: how many `loadPrevious` calls ran
/// the records-not-in-state loop, and how many skipped it.
pub var test_not_in_state_walked: usize = 0;
pub var test_not_in_state_skipped: usize = 0;

/// A file of the previous generation into the work table, and its initial
/// values (`work.initial`, which rename detection and the counts read) in
/// the same step: a path put twice keeps its last values in both, as the
/// second walk over `work.files` this replaced did (S4-T16 ruling 3).
fn putLoaded(allocator: std.mem.Allocator, work: *Work, file: File) !void {
    _ = allocator;
    try work.files.put(work.tables, file.record, file);
    try work.initial.put(work.tables, file.record, .{ .status = file.status, .hash = file.hash, .root_id = file.root_id, .rel = file.rel });
}

/// The chunker id that made a file's previous chunks (a v1 manifest has no
/// meta: `line-window-v1`), or null when they disagree.
fn chunkerOf(prev: engine_module.Engine, meta: ?manifest.Meta, indices: PreviousDocs.Indices) ?[]const u8 {
    var found: ?[]const u8 = null;
    for (0..indices.len()) |k| {
        const chunker_index = prev.documents[indices.at(k)].chunker_index;
        const id = if (meta) |m| (m.chunkerId(chunker_index) orelse return null) else chunker.chunker_id;
        if (found) |f| {
            if (!std.mem.eql(u8, f, id)) return null;
        } else found = id;
    }
    return found;
}

/// S4-T11 ruling 1: `source.encodeMarked`'s passes as sub-stages of
/// `encode_sections`.
const SourceMarks = struct {
    stages: *Stages,
    pub fn mark(marks: SourceMarks, comptime name: []const u8) void {
        marks.stages.sub("encode_sections." ++ name);
    }
};

/// S4-T12 ruling 1: the passes of the lexical section's `validateIndex` as
/// inner parts of the sub-stage that runs it.
const LexicalMarks = struct {
    stages: *Stages,
    pub fn mark(marks: LexicalMarks, comptime name: []const u8) void {
        marks.stages.inner("encode_sections.lexical." ++ name);
    }
};

/// S4-T13 ruling 4: the filename sections of a generation. The catalog is
/// grouped from this generation's documents (each file's anchor moves with
/// its chunks). When the files listed are the previous generation's, the
/// same paths with the same labels (`filename_field.samePaths`, against the
/// previous body documents already decoded), the previous filename lexical
/// section is read once and, its checks passed (`carryLexical`), carried
/// byte for byte instead of tokenizing every stem and building the index
/// again; otherwise, or when it cannot be read, the full build runs.
fn buildFilenames(allocator: std.mem.Allocator, documents: []const hybrid.Document, prev: ?engine_module.Engine, prev_filename: ?PreviousFilename, analyzer_id: []const u8, stages: *Stages) !@import("filename_field.zig").Built {
    const filename_field = @import("filename_field.zig");
    const marks = FilenameMarks{ .stages = stages };
    const catalog = try filename_field.group(allocator, documents);
    const same = if (prev) |engine| filename_field.samePaths(catalog, engine.documents) else false;
    marks.mark("grouping");
    if (same) if (prev_filename) |from| {
        if (readWhole(allocator, from.io, from.dir, from.sections.lexical_file)) |bytes| {
            if (filename_field.carryLexical(bytes, from.sections, catalog.len)) |carried|
                return filename_field.buildCarried(allocator, catalog, bytes, carried, marks);
        } else |err| switch (err) {
            error.OutOfMemory => return error.OutOfMemory,
            else => {},
        }
    };
    return filename_field.buildFromCatalog(allocator, catalog, analyzer_id, marks);
}

/// S4-T13 ruling 1: `filename_field.buildMarked`'s parts as sub-stages of
/// `filename_build`.
const FilenameMarks = struct {
    stages: *Stages,
    pub fn mark(marks: FilenameMarks, comptime name: []const u8) void {
        marks.stages.sub("filename_build." ++ name);
    }
};

/// Where a document of the new generation gets its positioned tokens: a
/// fresh chunk's, or a carried document of the previous (positional)
/// generation.
const DocSource = union(enum) {
    fresh: []const analysis.PositionedToken,
    carried: u32,
};

/// S6-T66 (c1): the occurrence pass of a fresh build (no previous generation),
/// made by the chunk loop as it tokenizes: a term id a token (ids in the order
/// of first sight), the offsets tables in document order and each document's
/// length. No token list is kept and `buildPositionalFresh`'s own map is not
/// built; `finish` goes on where that pass ends.
const ChunkTerms = struct {
    map: std.StringHashMapUnmanaged(u32) = .empty,
    names: std.ArrayList([]const u8) = .empty,
    ids: std.ArrayList(u32) = .empty,
    offsets: std.ArrayList(u8) = .empty,
    lengths: std.ArrayList(u32) = .empty,
    total_length: usize = 0,

    fn deinit(terms: *ChunkTerms, blocks: std.mem.Allocator) void {
        const scratch = std.heap.page_allocator;
        terms.map.deinit(blocks);
        terms.names.deinit(scratch);
        terms.ids.deinit(scratch);
        terms.offsets.deinit(scratch);
        terms.lengths.deinit(scratch);
    }

    /// One chunk's tokens: the map in `blocks`, a term's one copy in `bytes_of`.
    fn add(terms: *ChunkTerms, blocks: std.mem.Allocator, bytes_of: std.mem.Allocator, tokens: []const analysis.PositionedToken) !void {
        const scratch = std.heap.page_allocator;
        if (terms.lengths.items.len >= std.math.maxInt(u32) or tokens.len > std.math.maxInt(u32)) return error.DocumentCountOverflow;
        if (tokens.len > std.math.maxInt(u32) - terms.ids.items.len) return error.TermCountOverflow;
        try terms.lengths.append(scratch, @intCast(tokens.len));
        try postings.appendOffsetsTable(&terms.offsets, scratch, .one_byte, tokens);
        for (tokens) |token| {
            const gop = try terms.map.getOrPut(blocks, token.bytes);
            if (!gop.found_existing) {
                if (terms.names.items.len >= std.math.maxInt(u32)) return error.TermCountOverflow;
                gop.key_ptr.* = try bytes_of.dupe(u8, token.bytes);
                gop.value_ptr.* = @intCast(terms.names.items.len);
                try terms.names.append(scratch, gop.key_ptr.*);
            }
            try terms.ids.append(scratch, gop.value_ptr.*);
        }
        terms.total_length += tokens.len;
    }

    fn finish(terms: *ChunkTerms, allocator: std.mem.Allocator, stages: *Stages) !postings.Index {
        const scratch = std.heap.page_allocator;
        const document_lengths = try allocator.dupe(u32, terms.lengths.items);
        terms.lengths.clearAndFree(scratch);
        stages.sub("build_lexical.occurrences");
        const index = try finishFresh(allocator, stages, &terms.names, &terms.ids, terms.offsets.items, document_lengths, terms.total_length, document_lengths.len);
        // The index holds the terms' bytes and copies of the offsets.
        terms.names.clearAndFree(scratch);
        terms.offsets.clearAndFree(scratch);
        return index;
    }
};

/// S6-T66, test builds only: the allocator the fresh build's chunk arena takes
/// its memory from (each file's reset then gives all of it back, so that a test
/// can poison it), and a switch that sends a fresh build the general way.
pub var test_chunk_arena_child: ?std.mem.Allocator = null;
pub var test_general_path_only: bool = false;

inline fn chunkArenaChild() std.mem.Allocator {
    if (@import("builtin").is_test) {
        if (test_chunk_arena_child) |allocator| return allocator;
    }
    return std.heap.page_allocator;
}

/// S6-T66, test builds only: how many builds took the fresh build's path, and
/// a call at the end of the chunk loop (the token lists' last moment).
pub var test_fresh_builds: usize = 0;
pub var test_at_chunk_loop_end: ?*const fn () void = null;

/// `lexical_build.buildPositional` over `sources`, byte for byte. A
/// generation that carries documents of a positional previous generation
/// merges (S4-T11 ruling 2): streamed (`mergeStreamed`, S6-T34 step 3) when
/// the previous section is `HYBLEX04` and was opened as a `Stream`, by
/// `mergeCarried` (decoded) for any other; one that carries none (a full
/// index, a `HYBLEX01` previous generation, every file changed) builds
/// fresh, as before.
fn buildPositionalMerged(allocator: std.mem.Allocator, previous: ?postings.Index, stream: ?*lexical_segment.Stream, sources: []const DocSource, stages: *Stages, scratch_files: ?*write_scratch.Scratch, distinct_terms: usize, token_arena: ?*std.heap.ArenaAllocator) !Merged {
    if (sources.len > std.math.maxInt(u32)) return error.DocumentCountOverflow;
    for (sources) |item| if (item == .carried) {
        // S6-T34 step 3: a previous section that was verified, not decoded,
        // is merged as it is read.
        if (stream) |opened| {
            const lengths = (previous orelse return error.InvalidLexicalSection).document_lengths;
            // S6-T38 ruling 9 and 11: into scratch files where one can be had;
            // where one cannot (created, written or mapped), the section is
            // merged again in memory, as it was before: a write that succeeds
            // without the scratch never fails with it.
            if (scratch_files) |files| {
                // S6-T51: no token arena here. This merge can fail with
                // `ScratchUnavailable` after it has built the fresh index, and the
                // in-memory merge below then reads the same token lists again, so
                // they must still be there; the tests "S6-T38 rulings 9 and 11"
                // and "S6-T38 ruling 17" abort in Debug if this passes the arena.
                // `buildGeneration` releases the lists once this returns.
                if (mergeStreamedMode(true, files, allocator, opened, lengths, sources, stages, distinct_terms, null)) |done| {
                    return .{ .streamed = done };
                } else |err| {
                    if (err != error.ScratchUnavailable) return verifiedFirst(opened, err);
                    opened.rewind();
                }
            }
            return .{ .streamed = mergeStreamed(allocator, opened, lengths, sources, stages, distinct_terms, token_arena) catch |err| return verifiedFirst(opened, err) };
        }
        return .{ .index = try mergeCarried(allocator, previous orelse return error.InvalidLexicalSection, sources, stages, distinct_terms, token_arena) };
    };
    // S6-T38 ruling 12: this write reads nothing of the previous lexical
    // section, so nothing else would walk it: it is verified here, as the open
    // did, and a malformed one is refused with the same error (later in the
    // write, and still before anything is published).
    if (stream) |opened| {
        const walk = try std.heap.page_allocator.alloc(postings.Posting, opened.header.document_count);
        defer std.heap.page_allocator.free(walk);
        try opened.verify(walk);
    }
    return .{ .index = try buildPositionalFresh(allocator, sources, stages, distinct_terms, token_arena) };
}

/// S6-T38 ruling 12: the open used to verify the previous lexical section
/// (`Stream.verify`) before the merge, so a section the stream's checks refuse
/// was refused with the stream's error even when the merge, reading an earlier
/// term wrongly, would first have met an error of its own. The merge now makes
/// those checks itself, as it reads; when it fails with one of its own errors
/// (`InvalidLexicalSection`: its walk of section 4, its buffers) the section is
/// verified then, and the stream's error, if there is one, is the one raised:
/// the same error as before, at no cost on a write that succeeds. Any other
/// error, or a section that verifies, keeps the merge's error.
fn verifiedFirst(stream: *lexical_segment.Stream, err: anytype) @TypeOf(err) {
    if (err != error.InvalidLexicalSection) return err;
    if (@import("builtin").is_test) test_verify_fallbacks += 1;
    const walk = std.heap.page_allocator.alloc(postings.Posting, stream.header.document_count) catch return err;
    defer std.heap.page_allocator.free(walk);
    stream.rewind();
    stream.verify(walk) catch |found| return found;
    return err;
}

/// S6-T38, test builds only: how many times `verifiedFirst` re-verified a
/// section after the merge failed with its own error.
pub var test_verify_fallbacks: usize = 0;

/// What `buildPositionalMerged` made: an index in memory (the fresh build,
/// and `mergeCarried`'s, the reference), for `encodeV3AllocMarked` to
/// validate and encode; or a `HYBLEX04` section already written
/// (`mergeStreamed`).
const Merged = union(enum) {
    index: postings.Index,
    streamed: Streamed,

    fn termCount(merged: Merged) usize {
        return switch (merged) {
            .index => |index| index.terms.len,
            .streamed => |done| done.term_count,
        };
    }

    fn postingCount(merged: Merged) usize {
        return switch (merged) {
            .index => |index| index.postings.len,
            .streamed => |done| done.posting_count,
        };
    }

    /// Section 5 at one byte per token (manifest `lexical_v4`).
    fn oneByte(merged: Merged) bool {
        return switch (merged) {
            .index => |index| if (index.positions) |p| p.coding == .one_byte else false,
            .streamed => true,
        };
    }
};

/// S6-T51 (S6-T49 ruling 26): the size `buildPositionalFresh` asks of its
/// dictionary map for `distinct_terms` terms, or null when it asks for none.
/// Zero is "not known". A count above `max_map_hint` is one the standard map
/// cannot take: its capacity function computes `count * 100 / 80 + 1`, rounded
/// up to a power of two of 32 bits, so the limit is the largest count for which
/// that is at most 2^31 (2^31 * 4 / 5, rounded down); above it the function
/// panics in Debug and ReleaseSafe and, in ReleaseFast (the natives' build),
/// is undefined behaviour (`catch unreachable`), and an error return would not
/// have caught either. Memory only: the
/// bytes written do not depend on the size the map is given.
const max_map_hint: usize = 1_717_986_918;
fn mapCapacityHint(distinct_terms: usize) ?u32 {
    if (distinct_terms == 0 or distinct_terms > max_map_hint) return null;
    return @intCast(distinct_terms);
}

/// The fresh build (every source `.fresh`): the dictionary ranked by bytes,
/// occurrences laid out term-major, document then ordinal, exactly as
/// `lexical_build.buildPositional` does.
///
/// S6-T36: the same bytes from a smaller working set, and each piece of it
/// released where its last reader is. The tokens are read once, to give each
/// token a `u32` term id (one flat array, 4 bytes per token, where the
/// occurrences were 12) and to fill the dictionary; the dictionary's map is
/// freed as soon as that pass ends. The counting sort reads the ids again and
/// writes one (document, ordinal) pair per token (8 bytes, where the sorted
/// occurrences were 12), after which the ids are freed. Both counts are `u32`:
/// a build of more than 2^32 tokens is refused, as a term count past it
/// already was.
///
/// S6-T51: `token_arena`, when given, is the arena that holds the fresh
/// documents' token lists (the slices in `sources`); it is reset, every list
/// released, once the occurrence pass has read them, and no source's tokens
/// are read after this returns or is called again. A caller that may build
/// again over the same sources (the spilled streamed merge, which falls back
/// to the in-memory one) passes null.
fn buildPositionalFresh(allocator: std.mem.Allocator, sources: []const DocSource, stages: *Stages, distinct_terms: usize, token_arena: ?*std.heap.ArenaAllocator) !postings.Index {
    // S6-T34: the page allocator, not `smp_allocator` (its slabs are never given back).
    const scratch = std.heap.page_allocator;

    var names = std.ArrayList([]const u8).empty;
    defer names.deinit(scratch);
    var ids = std.ArrayList(u32).empty;
    defer ids.deinit(scratch);
    var offsets = std.ArrayList(u8).empty;
    defer offsets.deinit(scratch);
    var id_by_name = std.StringHashMap(u32).init(scratch);
    defer id_by_name.deinit();
    // S6-T49: the chunk loop's interner has seen every distinct term of the fresh
    // documents (`distinct_terms`, zero when not known): the map is made once at
    // that size instead of doubling (a doubling holds the old and the new table
    // together). Memory only: `mapCapacityHint` gives no size for a count the
    // map cannot take (the standard map's capacity function would panic on it,
    // which `catch` does not catch), and a size that cannot be allocated is
    // ignored: the map then grows as it always did.
    if (mapCapacityHint(distinct_terms)) |hint| id_by_name.ensureTotalCapacity(hint) catch {};
    const document_lengths = try allocator.alloc(u32, sources.len);
    var total_length: usize = 0;
    var token_total: usize = 0;
    for (sources) |item| switch (item) {
        .carried => unreachable,
        .fresh => |tokens| token_total += tokens.len,
    };
    if (token_total > std.math.maxInt(u32)) return error.TermCountOverflow;
    try ids.ensureTotalCapacityPrecise(scratch, token_total);

    for (sources, 0..) |item, document_index| {
        switch (item) {
            .carried => unreachable,
            .fresh => |tokens| {
                if (tokens.len > std.math.maxInt(u32)) return error.DocumentCountOverflow;
                document_lengths[document_index] = @intCast(tokens.len);
                // S6-T8: section 5 at one byte per token (`HYBLEX04`).
                try postings.appendOffsetsTable(&offsets, scratch, .one_byte, tokens);
                for (tokens) |token| {
                    const gop = try id_by_name.getOrPut(token.bytes);
                    if (!gop.found_existing) {
                        if (names.items.len >= std.math.maxInt(u32)) return error.TermCountOverflow;
                        gop.value_ptr.* = @intCast(names.items.len);
                        try names.append(scratch, token.bytes);
                    }
                    ids.appendAssumeCapacity(gop.value_ptr.*);
                }
            },
        }
        total_length += document_lengths[document_index];
    }
    // S6-T51: no token list is read after this loop (the offsets tables, the
    // ids and the lengths were taken from them above; `names` points into the
    // interned term bytes, which are not in this arena). When the caller gave
    // the arena that holds the lists they are released here, before the sort.
    if (token_arena) |arena| _ = arena.reset(.free_all);
    // The map is read nowhere after this loop: `names` and `ids` carry what
    // the later phases need.
    id_by_name.deinit();
    id_by_name = std.StringHashMap(u32).init(scratch);
    stages.sub("build_lexical.occurrences");
    return finishFresh(allocator, stages, &names, &ids, offsets.items, document_lengths, total_length, sources.len);
}

/// The fresh build from the end of the occurrence pass: `names` (the distinct
/// terms by id), `ids` (a term id a token, document then ordinal; freed here
/// after the sort), the offsets tables, the lengths, their total and the count
/// of documents.
fn finishFresh(allocator: std.mem.Allocator, stages: *Stages, names: *std.ArrayList([]const u8), ids: *std.ArrayList(u32), offsets_bytes: []const u8, document_lengths: []u32, total_length: usize, document_total: usize) !postings.Index {
    const scratch = std.heap.page_allocator;
    const Pair = struct { document: u32, ordinal: u32 };
    const token_total: usize = ids.items.len;
    // As `buildPositional`: rank terms by bytes, lay occurrences out
    // term-major with a stable counting sort (document, then ordinal order
    // within a document is already ascending per term).
    const order = try scratch.alloc(u32, names.items.len);
    defer scratch.free(order);
    for (order, 0..) |*slot, i| slot.* = @intCast(i);
    std.sort.pdq(u32, order, names.items, struct {
        fn lessThan(all: [][]const u8, a: u32, b: u32) bool {
            return std.mem.order(u8, all[a], all[b]) == .lt;
        }
    }.lessThan);
    var rank = try scratch.alloc(u32, names.items.len);
    defer scratch.free(rank);
    for (order, 0..) |term, r| rank[term] = @intCast(r);
    const bucket_start = try scratch.alloc(u32, names.items.len + 1);
    defer scratch.free(bucket_start);
    @memset(bucket_start, 0);
    for (ids.items) |id| bucket_start[rank[id] + 1] += 1;
    for (1..bucket_start.len) |i| bucket_start[i] += bucket_start[i - 1];
    var fill = try scratch.dupe(u32, bucket_start[0..names.items.len]);
    defer scratch.free(fill);
    const sorted = try scratch.alloc(Pair, token_total);
    defer scratch.free(sorted);
    var at: usize = 0;
    for (document_lengths, 0..) |length, document_index| {
        for (0..length) |ordinal| {
            const r = rank[ids.items[at]];
            at += 1;
            sorted[fill[r]] = .{ .document = @intCast(document_index), .ordinal = @intCast(ordinal) };
            fill[r] += 1;
        }
    }
    // Nothing reads the ids after the sort.
    ids.deinit(scratch);
    ids.* = .empty;
    // S6-T49: nor `rank` and `fill`, which only the placement loop above reads;
    // the `defer`s then free an empty slice.
    scratch.free(rank);
    rank = &.{};
    scratch.free(fill);
    fill = &.{};
    stages.sub("build_lexical.layout");
    var posting_total: usize = 0;
    for (0..names.items.len) |r| {
        const group = sorted[bucket_start[r]..bucket_start[r + 1]];
        for (group, 0..) |pair, i| {
            if (i == 0 or group[i - 1].document != pair.document) posting_total += 1;
        }
    }
    const terms = try allocator.alloc(postings.TermEntry, names.items.len);
    const all_postings = try allocator.alloc(postings.Posting, posting_total);
    var posting_count: usize = 0;
    var positions = std.ArrayList(u8).empty;
    defer positions.deinit(scratch);
    try positions.ensureTotalCapacity(scratch, token_total + token_total / 4);
    for (order, 0..) |term, r| {
        const group = sorted[bucket_start[r]..bucket_start[r + 1]];
        const postings_start = posting_count;
        var i: usize = 0;
        while (i < group.len) {
            var j = i + 1;
            while (j < group.len and group[j].document == group[i].document) : (j += 1) {}
            all_postings[posting_count] = .{ .document_index = group[i].document, .term_frequency = @intCast(j - i) };
            posting_count += 1;
            var last: u32 = 0;
            for (group[i..j], 0..) |pair, k| {
                try postings.appendVarint(&positions, scratch, if (k == 0) pair.ordinal else pair.ordinal - last);
                last = pair.ordinal;
            }
            i = j;
        }
        const postings_length = posting_count - postings_start;
        terms[r] = .{ .term = names.items[term], .document_frequency = @intCast(postings_length), .postings_start = postings_start, .postings_length = postings_length };
    }
    const average: f32 = if (document_total == 0) 0 else @as(f32, @floatFromInt(total_length)) / @as(f32, @floatFromInt(document_total));
    const sections: postings.PositionSections = .{ .positions = try allocator.dupe(u8, positions.items), .offsets = try allocator.dupe(u8, offsets_bytes), .coding = .one_byte };
    stages.sub("build_lexical.encode");
    return .{
        .terms = terms,
        .postings = all_postings,
        .document_lengths = document_lengths,
        .average_document_length = average,
        .positions = sections,
        .sorted_terms = true,
    };
}

/// S4-T11 ruling 2: section bytes that are copied in order, joined into one
/// copy while each piece starts where the previous one ended in memory.
const ByteSink = struct {
    out: []u8,
    used: usize = 0,
    pending: []const u8 = &.{},

    fn append(sink: *ByteSink, bytes: []const u8) error{InvalidLexicalSection}!void {
        if (bytes.len == 0) return;
        if (sink.pending.len != 0 and sink.pending.ptr + sink.pending.len == bytes.ptr) {
            sink.pending = sink.pending.ptr[0 .. sink.pending.len + bytes.len];
            return;
        }
        try sink.flush();
        sink.pending = bytes;
    }

    fn flush(sink: *ByteSink) error{InvalidLexicalSection}!void {
        if (sink.pending.len > sink.out.len - sink.used) return error.InvalidLexicalSection;
        @memcpy(sink.out[sink.used..][0..sink.pending.len], sink.pending);
        sink.used += sink.pending.len;
        sink.pending = &.{};
    }

    fn written(sink: *ByteSink) error{InvalidLexicalSection}![]u8 {
        try sink.flush();
        return sink.out[0..sink.used];
    }
};

/// S6-T38 ruling 9: `ByteSink`'s counterpart for a section part written to a
/// scratch file as it is produced (`write_scratch`): the same joining of runs
/// that are contiguous in memory, then one `put` of each.
const SpillSink = struct {
    out: write_scratch.Writer,
    used: usize = 0,
    pending: []const u8 = &.{},

    fn append(sink: *SpillSink, bytes: []const u8) error{ScratchUnavailable}!void {
        if (bytes.len == 0) return;
        if (sink.pending.len != 0 and sink.pending.ptr + sink.pending.len == bytes.ptr) {
            sink.pending = sink.pending.ptr[0 .. sink.pending.len + bytes.len];
            return;
        }
        try sink.flush();
        sink.pending = bytes;
    }

    fn flush(sink: *SpillSink) error{ScratchUnavailable}!void {
        const pending = sink.pending;
        sink.pending = &.{};
        try sink.out.put(pending);
        sink.used += pending.len;
    }

    /// Everything written, mapped read-only (the caller unmaps it).
    fn finish(sink: *SpillSink) error{ScratchUnavailable}!engine_module.MappedBytes {
        try sink.flush();
        return sink.out.finish(null, false);
    }
};

/// S6-T38 ruling 9: `FixedBytes`' counterpart for a part written to a scratch
/// file: `used` counts what was written.
const SpillBytes = struct {
    out: write_scratch.Writer,
    used: usize = 0,

    fn varint(part: *SpillBytes, value: u32) error{ScratchUnavailable}!void {
        part.used += try part.out.varint(value);
    }

    fn bytes(part: *SpillBytes, piece: []const u8) error{ScratchUnavailable}!void {
        try part.out.put(piece);
        part.used += piece.len;
    }

    /// Everything written, mapped read-only (the caller unmaps it).
    fn finish(part: *SpillBytes) error{ScratchUnavailable}!engine_module.MappedBytes {
        return part.out.finish(null, false);
    }
};

/// `source.varintsEnd` (sixteen end bytes at a time) for the lexical
/// sections: a section that ends first is `InvalidLexicalSection`, never a
/// read past it.
fn skipVarintsChecked(bytes: []const u8, at: usize, count: usize) error{InvalidLexicalSection}!usize {
    return source.varintsEnd(bytes, at, count) orelse error.InvalidLexicalSection;
}

/// Where each document's section-5 table starts in `sections.offsets`,
/// plus the end (`lengths.len + 1` entries): v2's coding, a `u32` count then
/// two varints per token; v4's (S6-T8), a varint count then per token one
/// byte and its escapes. The walk must end exactly at the end of the section.
fn offsetTableStarts(scratch: std.mem.Allocator, sections: postings.PositionSections, lengths: []const u32) ![]usize {
    const offsets = sections.offsets;
    const starts = try scratch.alloc(usize, lengths.len + 1);
    errdefer scratch.free(starts);
    var at: usize = 0;
    for (lengths, 0..) |length, document| {
        starts[document] = at;
        switch (sections.coding) {
            .pairs => {
                if (offsets.len - at < 4) return error.InvalidLexicalSection;
                at = try skipVarintsChecked(offsets, at + 4, @as(usize, length) * 2);
            },
            // S6-T8 (rulings on the Report, item 1b, made after measuring):
            // sixteen tokens at a time where none escapes.
            .one_byte => at = postings.oneByteTableEnd(offsets, at, length) orelse return error.InvalidLexicalSection,
        }
    }
    starts[lengths.len] = at;
    // S4-T12 ruling 4: a refusal in every build, not a Debug assert (which
    // `ReleaseSmall` may assume true and drop the check with it).
    if (at != offsets.len) return error.InvalidLexicalSection;
    return starts;
}

/// S4-T11 ruling 2: `lexical_build.buildPositional` over `sources`, byte
/// for byte, from the previous generation's decoded index and the fresh
/// documents' tokens, without re-sorting or re-encoding what is carried:
/// (a) the document map, previous index to new index (or removed), and the
/// lengths and average as the builder computes them; (b) the fresh
/// documents' own positional index (`buildPositionalFresh`); (c) the
/// dictionaries merged by bytes in one walk, each previous term's carried
/// postings with their document index remapped and term frequency kept,
/// their section-4 bytes copied as they are (a posting's ordinals are
/// relative to its document), merged in new-document order with the fresh
/// postings; a previous term with no posting left is dropped; (d) section 5,
/// each document's table copied from the previous or the fresh index.
/// Section 4 is term-major in dictionary order, so one cursor walks it with
/// the dictionary; a term whose postings are all kept, in order and not
/// shared with a fresh document is copied as one run (consecutive runs as
/// one copy), and only a term touched by a removed, moved or fresh document
/// is split per posting. Every varint walk is checked against the number of
/// ordinals it must hold, and must end at the end of its section.
fn mergeCarried(allocator: std.mem.Allocator, previous: postings.Index, sources: []const DocSource, stages: *Stages, distinct_terms: usize, token_arena: ?*std.heap.ArenaAllocator) !postings.Index {
    const none = std.math.maxInt(u32);
    // S6-T34: the page allocator, not `smp_allocator` (its slabs are never given back).
    const scratch = std.heap.page_allocator;
    const sections = previous.positions orelse return error.InvalidLexicalSection;
    if (!previous.sorted_terms) return error.InvalidLexicalSection;
    const old_count = previous.document_lengths.len;

    // (a) The document map, the lengths and the average.
    const new_of_old = try scratch.alloc(u32, old_count);
    defer scratch.free(new_of_old);
    @memset(new_of_old, none);
    var fresh_count: usize = 0;
    for (sources) |item| {
        if (item == .fresh) fresh_count += 1;
    }
    const new_of_fresh = try scratch.alloc(u32, fresh_count);
    defer scratch.free(new_of_fresh);
    const fresh_sources = try scratch.alloc(DocSource, fresh_count);
    defer scratch.free(fresh_sources);
    const document_lengths = try allocator.alloc(u32, sources.len);
    var total_length: usize = 0;
    var fresh_index: usize = 0;
    for (sources, 0..) |item, new_index| {
        switch (item) {
            .carried => |old| {
                // `buildGeneration` carries a previous document at most once.
                if (old >= old_count or new_of_old[old] != none) return error.InvalidLexicalSection;
                new_of_old[old] = @intCast(new_index);
                document_lengths[new_index] = previous.document_lengths[old];
            },
            .fresh => |tokens| {
                if (tokens.len > std.math.maxInt(u32)) return error.DocumentCountOverflow;
                new_of_fresh[fresh_index] = @intCast(new_index);
                fresh_sources[fresh_index] = item;
                fresh_index += 1;
                document_lengths[new_index] = @intCast(tokens.len);
            },
        }
        total_length += document_lengths[new_index];
    }
    // The builder's expression: the same f32 from the same integers.
    const average: f32 = if (sources.len == 0) 0 else @as(f32, @floatFromInt(total_length)) / @as(f32, @floatFromInt(sources.len));
    stages.sub("build_lexical.map");

    // (b) The fresh documents' index (fresh document i is fresh_sources[i]).
    var fresh_arena = std.heap.ArenaAllocator.init(scratch);
    defer fresh_arena.deinit();
    var no_stages = Stages{};
    const fresh = try buildPositionalFresh(fresh_arena.allocator(), fresh_sources, &no_stages, distinct_terms, token_arena);
    const fresh_sections = fresh.positions.?;
    stages.sub("build_lexical.fresh");

    // (c) The dictionary, the postings and section 4.
    const terms_out = try allocator.alloc(postings.TermEntry, previous.terms.len + fresh.terms.len);
    const postings_out = try allocator.alloc(postings.Posting, previous.postings.len + fresh.postings.len);
    var positions_sink = ByteSink{ .out = try allocator.alloc(u8, sections.positions.len + fresh_sections.positions.len) };
    const Kept = struct { document: u32, frequency: u32, bytes: []const u8 };
    var kept = std.ArrayList(Kept).empty;
    defer kept.deinit(scratch);
    var term_count: usize = 0;
    var posting_count: usize = 0;
    var cursor: usize = 0;
    var fresh_cursor: usize = 0;
    var previous_term: usize = 0;
    var fresh_term: usize = 0;
    while (previous_term < previous.terms.len or fresh_term < fresh.terms.len) {
        const order: std.math.Order = if (previous_term == previous.terms.len)
            .gt
        else if (fresh_term == fresh.terms.len)
            .lt
        else
            std.mem.order(u8, previous.terms[previous_term].term, fresh.terms[fresh_term].term);
        const postings_start = posting_count;
        var name: []const u8 = undefined;
        if (order == .gt) {
            // A term only fresh documents have: its run as it is.
            const entry = fresh.terms[fresh_term];
            name = entry.term;
            var ordinals: usize = 0;
            for (fresh.postings[entry.postings_start..][0..entry.postings_length]) |posting| {
                postings_out[posting_count] = .{ .document_index = new_of_fresh[posting.document_index], .term_frequency = posting.term_frequency };
                posting_count += 1;
                ordinals += posting.term_frequency;
            }
            const end = try skipVarintsChecked(fresh_sections.positions, fresh_cursor, ordinals);
            try positions_sink.append(fresh_sections.positions[fresh_cursor..end]);
            fresh_cursor = end;
            fresh_term += 1;
        } else {
            const entry = previous.terms[previous_term];
            name = entry.term;
            const list = previous.postings[entry.postings_start..][0..entry.postings_length];
            const shared = order == .eq;
            // Every posting kept, in order, no fresh posting to interleave:
            // the postings remapped, section 4 copied as one run.
            var whole = !shared;
            var ordinals: usize = 0;
            if (whole) {
                var last: u32 = 0;
                for (list, 0..) |posting, k| {
                    const new = new_of_old[posting.document_index];
                    if (new == none or (k != 0 and new <= last)) {
                        whole = false;
                        break;
                    }
                    postings_out[posting_count + k] = .{ .document_index = new, .term_frequency = posting.term_frequency };
                    ordinals += posting.term_frequency;
                    last = new;
                }
            }
            if (whole) {
                const end = try skipVarintsChecked(sections.positions, cursor, ordinals);
                try positions_sink.append(sections.positions[cursor..end]);
                cursor = end;
                posting_count += list.len;
            } else {
                // Split per posting: the kept ones (re-sorted when a moved
                // document changed their order), merged with the fresh
                // postings by new document index.
                kept.clearRetainingCapacity();
                var in_order = true;
                for (list) |posting| {
                    const end = try skipVarintsChecked(sections.positions, cursor, posting.term_frequency);
                    const new = new_of_old[posting.document_index];
                    if (new != none) {
                        if (kept.items.len != 0 and new < kept.items[kept.items.len - 1].document) in_order = false;
                        try kept.append(scratch, .{ .document = new, .frequency = posting.term_frequency, .bytes = sections.positions[cursor..end] });
                    }
                    cursor = end;
                }
                if (!in_order) std.sort.pdq(Kept, kept.items, {}, struct {
                    fn lessThan(_: void, a: Kept, b: Kept) bool {
                        return a.document < b.document;
                    }
                }.lessThan);
                const fresh_list: []const postings.Posting = if (shared) blk: {
                    const fresh_entry = fresh.terms[fresh_term];
                    break :blk fresh.postings[fresh_entry.postings_start..][0..fresh_entry.postings_length];
                } else &.{};
                var a: usize = 0;
                var b: usize = 0;
                while (a < kept.items.len or b < fresh_list.len) {
                    const take_fresh = a == kept.items.len or (b < fresh_list.len and new_of_fresh[fresh_list[b].document_index] < kept.items[a].document);
                    if (take_fresh) {
                        const posting = fresh_list[b];
                        const end = try skipVarintsChecked(fresh_sections.positions, fresh_cursor, posting.term_frequency);
                        postings_out[posting_count] = .{ .document_index = new_of_fresh[posting.document_index], .term_frequency = posting.term_frequency };
                        try positions_sink.append(fresh_sections.positions[fresh_cursor..end]);
                        fresh_cursor = end;
                        b += 1;
                    } else {
                        const item = kept.items[a];
                        postings_out[posting_count] = .{ .document_index = item.document, .term_frequency = item.frequency };
                        try positions_sink.append(item.bytes);
                        a += 1;
                    }
                    posting_count += 1;
                }
                if (shared) fresh_term += 1;
            }
            previous_term += 1;
        }
        const length = posting_count - postings_start;
        if (length == 0) continue;
        terms_out[term_count] = .{ .term = name, .document_frequency = @intCast(length), .postings_start = postings_start, .postings_length = length };
        term_count += 1;
    }
    // Every ordinal of both sections read, none left over (S4-T12 ruling 4:
    // a refusal in every build, not a Debug assert).
    if (cursor != sections.positions.len or fresh_cursor != fresh_sections.positions.len) return error.InvalidLexicalSection;
    const positions_out = try positions_sink.written();
    stages.sub("build_lexical.merge");

    // (d) Section 5: each document's table, previous or fresh.
    const old_starts = try offsetTableStarts(scratch, sections, previous.document_lengths);
    defer scratch.free(old_starts);
    const fresh_starts = try offsetTableStarts(scratch, fresh_sections, fresh.document_lengths);
    defer scratch.free(fresh_starts);
    // S6-T8 (rulings on the Report, item 1a): the walks and the copy or
    // transcode timed apart.
    stages.inner("build_lexical.offsets.starts");
    var offsets_out: []u8 = undefined;
    if (sections.coding == fresh_sections.coding) {
        var offsets_sink = ByteSink{ .out = try allocator.alloc(u8, sections.offsets.len + fresh_sections.offsets.len) };
        fresh_index = 0;
        for (sources) |item| switch (item) {
            .carried => |old| try offsets_sink.append(sections.offsets[old_starts[old]..old_starts[old + 1]]),
            .fresh => {
                try offsets_sink.append(fresh_sections.offsets[fresh_starts[fresh_index]..fresh_starts[fresh_index + 1]]);
                fresh_index += 1;
            },
        };
        offsets_out = try offsets_sink.written();
    } else {
        // S6-T8: the first publish over a v2/v3 generation transcodes each
        // carried document's table to the fresh coding, token by token (the
        // same starts and lengths), so the section is a fresh index's.
        var list = std.ArrayList(u8).empty;
        defer list.deinit(scratch);
        try list.ensureTotalCapacity(scratch, sections.offsets.len + fresh_sections.offsets.len);
        // The only coding change is v2 to v4 (every writer writes v4).
        if (sections.coding != .pairs or fresh_sections.coding != .one_byte) return error.InvalidLexicalSection;
        fresh_index = 0;
        for (sources) |item| switch (item) {
            // S6-T8 (rulings on the Report, item 1b, made after measuring;
            // the ruling after the Verdict, F1): v2 to v4 directly, refusing
            // with v2's error what v2's validation refuses, nothing repaired.
            .carried => |old| postings.transcodePairsTable(&list, scratch, sections.offsets, old_starts[old], old_starts[old + 1], previous.document_lengths[old]) catch |err| switch (err) {
                error.InvalidPositions => return error.InvalidPositions,
                error.GapNotRepresentable => return error.InvalidLexicalSection,
                error.OutOfMemory => return error.OutOfMemory,
            },
            .fresh => {
                try list.appendSlice(scratch, fresh_sections.offsets[fresh_starts[fresh_index]..fresh_starts[fresh_index + 1]]);
                fresh_index += 1;
            },
        };
        // The tables of the documents this publish removes are checked by
        // v2's rules and dropped: v2's reader refuses the whole section for
        // any one of them, so the writer does too (the ruling after the
        // Verdict, F1).
        var carried = try std.DynamicBitSetUnmanaged.initEmpty(scratch, previous.document_lengths.len);
        defer carried.deinit(scratch);
        for (sources) |item| if (item == .carried) carried.set(item.carried);
        for (previous.document_lengths, 0..) |length, old| {
            if (!carried.isSet(old)) try postings.checkPairsTable(sections.offsets, old_starts[old], old_starts[old + 1], length);
        }
        offsets_out = try allocator.dupe(u8, list.items);
    }
    stages.inner(if (sections.coding == fresh_sections.coding) "build_lexical.offsets.copy" else "build_lexical.offsets.transcode");
    stages.sub("build_lexical.offsets");

    return .{
        .terms = terms_out[0..term_count],
        .postings = postings_out[0..posting_count],
        .document_lengths = document_lengths,
        .average_document_length = average,
        .positions = .{ .positions = positions_out, .offsets = offsets_out, .coding = fresh_sections.coding },
        .sorted_terms = true,
    };
}

/// S6-T34 step 3: a `HYBLEX04` section written by `mergeStreamed`.
const Streamed = struct {
    /// In memory, or (S6-T38, spilled) a read-only mapping of an unlinked
    /// scratch file that `write_scratch.Scratch` keeps until the write has
    /// published.
    encoded: []const u8,
    term_count: usize,
    posting_count: usize,
    /// What `lexical_segment.validateIndexMarked` (and `encodeV3AllocMarked`
    /// after it) would have refused had the merged index been built whole;
    /// the build raises it where that call was.
    refusal: ?lexical_segment.EncodeError,
};

/// The refusals `validateIndexMarked` makes, by the pass that makes them, in
/// the order of its passes: the first of each pass is kept, and the earliest
/// pass's is the one raised, so a section refused for two reasons is refused
/// with the error the whole-index walk gave.
const Refusals = struct {
    average: ?lexical_segment.EncodeError = null,
    dictionary: ?lexical_segment.EncodeError = null,
    postings: ?lexical_segment.EncodeError = null,
    positions: ?lexical_segment.EncodeError = null,
    /// `encodeV3AllocMarked`'s own checks after the validation.
    late: ?lexical_segment.EncodeError = null,

    fn first(refusals: Refusals) ?lexical_segment.EncodeError {
        inline for (.{ "average", "dictionary", "postings", "positions", "late" }) |name| {
            if (@field(refusals, name)) |err| return err;
        }
        return null;
    }

    fn note(slot: *?lexical_segment.EncodeError, err: lexical_segment.EncodeError) void {
        if (slot.* == null) slot.* = err;
    }
};

/// A byte buffer of a fixed capacity (the bound of what a section part can
/// hold), written with checks: a write past it is `InvalidLexicalSection`,
/// never a write past the buffer.
const FixedBytes = struct {
    buffer: []u8,
    used: usize = 0,

    fn varint(out: *FixedBytes, value: u32) error{InvalidLexicalSection}!void {
        if (out.buffer.len - out.used < 5) return error.InvalidLexicalSection;
        var remaining = value;
        while (remaining >= 0x80) {
            out.buffer[out.used] = @as(u8, @truncate(remaining)) | 0x80;
            out.used += 1;
            remaining >>= 7;
        }
        out.buffer[out.used] = @truncate(remaining);
        out.used += 1;
    }

    fn bytes(out: *FixedBytes, piece: []const u8) error{InvalidLexicalSection}!void {
        if (piece.len > out.buffer.len - out.used) return error.InvalidLexicalSection;
        @memcpy(out.buffer[out.used..][0..piece.len], piece);
        out.used += piece.len;
    }

    fn written(out: *const FixedBytes) []const u8 {
        return out.buffer[0..out.used];
    }
};

/// `validatePositions`' rule for one posting: `frequency` well-formed
/// varints, the first an ordinal, each later one a gap of at least 1, every
/// ordinal below the document's length, and the bytes exactly those varints.
fn ordinalsValid(bytes: []const u8, frequency: u32, document_length: u32) bool {
    var at: usize = 0;
    var ordinal: u64 = 0;
    for (0..frequency) |k| {
        const value = postings.readVarint(bytes, &at) orelse return false;
        if (k == 0) {
            ordinal = value;
        } else {
            if (value == 0) return false;
            ordinal += value;
        }
        if (ordinal >= document_length) return false;
    }
    return at == bytes.len;
}

/// One term's merged postings as they are produced: each is checked as
/// `validateIndexMarked` checks the whole index (a document inside the index
/// and a frequency of at least 1; documents strictly increasing within the
/// term; the ordinals well-formed and inside the document), its ordinal
/// bytes are copied to section 4 and its entry kept for the term's coded
/// list.
fn TermWriter(comptime Sink: type) type {
    return struct {
    const Self = @This();
    lengths: []const u32,
    sink: *Sink,
    merged: *std.ArrayList(postings.Posting),
    scratch: std.mem.Allocator,
    refusals: *Refusals,
    last_document: ?u32 = null,

    fn begin(writer: *Self) void {
        writer.merged.clearRetainingCapacity();
        writer.last_document = null;
    }

    fn posting(writer: *Self, document: u32, frequency: u32, ordinals: []const u8) !void {
        if (document >= writer.lengths.len or frequency == 0) {
            Refusals.note(&writer.refusals.postings, error.InvalidPosting);
        } else if (writer.refusals.positions == null and !ordinalsValid(ordinals, frequency, writer.lengths[document])) {
            writer.refusals.positions = error.InvalidPositions;
        }
        if (writer.last_document) |last| if (document <= last) Refusals.note(&writer.refusals.postings, error.InvalidPosting);
        writer.last_document = document;
        try writer.sink.append(ordinals);
        try writer.merged.append(writer.scratch, .{ .document_index = document, .term_frequency = frequency });
    }
    };
}

/// S6-T34 step 3, ruling 12: `mergeCarried`'s output, byte for byte, as the
/// `HYBLEX04` section `encodeV3AllocMarked` would have encoded it, without
/// the previous section decoded into arrays, the merged index in arrays, or
/// the encoder's lists. The previous section (`stream`, checked as it is read) is
/// read term by term; each term's carried postings are merged with the
/// fresh documents' and written at once as a front-coded dictionary entry
/// and a coded list; section 4 is copied as `mergeCarried` copies it
/// (per-posting here, joined into runs by `ByteSink`), section 5 as it
/// copies it (the previous and the fresh section are both one byte per
/// token: the case this takes).
///
/// What `validateIndexMarked` walks over the whole merged index is walked
/// here over what is written, as it is written (`TermWriter`, the dictionary
/// order and the offsets below); its refusals are held (`Refusals`) and
/// raised after the build, in its order, where `encodeV3AllocMarked` was
/// called. `mergeCarried`'s own refusals (`InvalidLexicalSection`) are
/// raised at once, as `mergeCarried` raises them. The parts are written into
/// fixed buffers of the page allocator (their bounds; the pages not written
/// are never touched) and given back before this returns.
fn mergeStreamed(allocator: std.mem.Allocator, stream: *lexical_segment.Stream, previous_lengths: []const u32, sources: []const DocSource, stages: *Stages, distinct_terms: usize, token_arena: ?*std.heap.ArenaAllocator) !Streamed {
    return mergeStreamedMode(false, {}, allocator, stream, previous_lengths, sources, stages, distinct_terms, token_arena);
}

/// S6-T38 ruling 9: `mergeStreamed`, in either of two modes that write the same
/// bytes. `spilled == false` is as it was: the three parts in fixed buffers of
/// the page allocator, the section built whole in `allocator`'s memory.
/// `spilled == true`: each part goes to its own scratch file as it is produced
/// (`write_scratch`), the section is assembled in one more scratch file (the
/// parts read back through read-only mappings, each given back as it is
/// copied) with its checksum computed as the bytes go out and written last,
/// and `Streamed.encoded` is a read-only mapping of that file, kept by
/// `scratch_files` until the write has published. Any scratch that cannot be
/// had is `error.ScratchUnavailable`, and nothing of it is left: the caller
/// merges again in memory.
fn mergeStreamedMode(comptime spilled: bool, scratch_files: if (spilled) *write_scratch.Scratch else void, allocator: std.mem.Allocator, stream: *lexical_segment.Stream, previous_lengths: []const u32, sources: []const DocSource, stages: *Stages, distinct_terms: usize, token_arena: ?*std.heap.ArenaAllocator) !Streamed {
    const none = std.math.maxInt(u32);
    const scratch = std.heap.page_allocator;
    const header = stream.header;
    // The merge writes section 5 at one byte per token and the coded lists as
    // `HYBLEX04` codes them: any other section (a `Stream` also reads
    // `HYBLEX03`) is refused here, with the error the reader gives for a
    // version it does not take, whatever the caller checked.
    if (header.version != lexical_segment.version_v4) return error.UnsupportedVersion;
    const old_count = previous_lengths.len;

    // (a) The document map, the lengths and the average.
    const new_of_old = try scratch.alloc(u32, old_count);
    defer scratch.free(new_of_old);
    @memset(new_of_old, none);
    var fresh_count: usize = 0;
    for (sources) |item| {
        if (item == .fresh) fresh_count += 1;
    }
    const new_of_fresh = try scratch.alloc(u32, fresh_count);
    defer scratch.free(new_of_fresh);
    const fresh_sources = try scratch.alloc(DocSource, fresh_count);
    defer scratch.free(fresh_sources);
    const document_lengths = try scratch.alloc(u32, sources.len);
    defer scratch.free(document_lengths);
    var total_length: usize = 0;
    var fresh_index: usize = 0;
    for (sources, 0..) |item, new_index| {
        switch (item) {
            .carried => |old| {
                if (old >= old_count or new_of_old[old] != none) return error.InvalidLexicalSection;
                new_of_old[old] = @intCast(new_index);
                document_lengths[new_index] = previous_lengths[old];
            },
            .fresh => |tokens| {
                if (tokens.len > std.math.maxInt(u32)) return error.DocumentCountOverflow;
                new_of_fresh[fresh_index] = @intCast(new_index);
                fresh_sources[fresh_index] = item;
                fresh_index += 1;
                document_lengths[new_index] = @intCast(tokens.len);
            },
        }
        total_length += document_lengths[new_index];
    }
    const average: f32 = if (sources.len == 0) 0 else @as(f32, @floatFromInt(total_length)) / @as(f32, @floatFromInt(sources.len));
    var refusals = Refusals{};
    if (!std.math.isFinite(average) or average < 0) refusals.average = error.InvalidAverageDocumentLength;
    stages.sub("build_lexical.map");

    // (b) The fresh documents' index.
    var fresh_arena = std.heap.ArenaAllocator.init(scratch);
    defer fresh_arena.deinit();
    var no_stages = Stages{};
    const fresh = try buildPositionalFresh(fresh_arena.allocator(), fresh_sources, &no_stages, distinct_terms, token_arena);
    const fresh_sections = fresh.positions.?;
    stages.sub("build_lexical.fresh");

    // (c) The dictionary, the lists and section 4, term by term.
    var fresh_text: usize = 0;
    for (fresh.terms) |entry| fresh_text += entry.term.len;
    // A dictionary entry is at most 17 bytes and its term's suffix; a posting
    // at most 10; section 4 is the two sections' bytes at most.
    const dictionary_bound = header.term_text_bytes + fresh_text + 17 * (header.term_count + fresh.terms.len) + 16;
    const coded_bound = 10 * (header.posting_count + fresh.postings.len) + 16;
    const positions_bound = stream.positions.len + fresh_sections.positions.len;
    var dictionary = if (spilled) SpillBytes{ .out = try write_scratch.Writer.create(scratch_files) } else FixedBytes{ .buffer = try scratch.alloc(u8, dictionary_bound) };
    defer if (spilled) dictionary.out.deinit() else scratch.free(dictionary.buffer);
    var coded = if (spilled) SpillBytes{ .out = try write_scratch.Writer.create(scratch_files) } else FixedBytes{ .buffer = try scratch.alloc(u8, coded_bound) };
    defer if (spilled) coded.out.deinit() else scratch.free(coded.buffer);
    var positions_buffer: []u8 = if (spilled) &.{} else try scratch.alloc(u8, positions_bound);
    defer scratch.free(positions_buffer);
    var positions_sink = if (spilled) SpillSink{ .out = try write_scratch.Writer.create(scratch_files) } else ByteSink{ .out = positions_buffer };
    defer if (spilled) positions_sink.out.deinit();
    const walk = try scratch.alloc(postings.Posting, header.document_count);
    defer scratch.free(walk);

    const Kept = struct { document: u32, frequency: u32, bytes: []const u8 };
    var kept = std.ArrayList(Kept).empty;
    defer kept.deinit(scratch);
    var merged = std.ArrayList(postings.Posting).empty;
    defer merged.deinit(scratch);
    var last_term = std.ArrayList(u8).empty;
    defer last_term.deinit(scratch);
    var writer = TermWriter(@TypeOf(positions_sink)){ .lengths = document_lengths, .sink = &positions_sink, .merged = &merged, .scratch = scratch, .refusals = &refusals };
    var term_count: usize = 0;
    var posting_count: usize = 0;
    var term_text: usize = 0;
    var unsorted = false;
    var cursor: usize = 0;
    var fresh_cursor: usize = 0;
    var fresh_term: usize = 0;
    var current = try stream.next(walk);
    while (current != null or fresh_term < fresh.terms.len) {
        const order: std.math.Order = if (current == null)
            .gt
        else if (fresh_term == fresh.terms.len)
            .lt
        else
            std.mem.order(u8, current.?.term, fresh.terms[fresh_term].term);
        writer.begin();
        var name: []const u8 = undefined;
        if (order == .gt) {
            // A term only fresh documents have.
            const entry = fresh.terms[fresh_term];
            name = entry.term;
            for (fresh.postings[entry.postings_start..][0..entry.postings_length]) |posting| {
                const end = try skipVarintsChecked(fresh_sections.positions, fresh_cursor, posting.term_frequency);
                try writer.posting(new_of_fresh[posting.document_index], posting.term_frequency, fresh_sections.positions[fresh_cursor..end]);
                fresh_cursor = end;
            }
            fresh_term += 1;
        } else {
            const entry = current.?;
            name = entry.term;
            const shared = order == .eq;
            // The kept postings (re-sorted when a moved document changed
            // their order), merged with the fresh postings by new document
            // index.
            kept.clearRetainingCapacity();
            var in_order = true;
            for (entry.postings) |posting| {
                const end = try skipVarintsChecked(stream.positions, cursor, posting.term_frequency);
                const new = new_of_old[posting.document_index];
                if (new != none) {
                    if (kept.items.len != 0 and new < kept.items[kept.items.len - 1].document) in_order = false;
                    try kept.append(scratch, .{ .document = new, .frequency = posting.term_frequency, .bytes = stream.positions[cursor..end] });
                }
                cursor = end;
            }
            if (!in_order) std.sort.pdq(Kept, kept.items, {}, struct {
                fn lessThan(_: void, a: Kept, b: Kept) bool {
                    return a.document < b.document;
                }
            }.lessThan);
            const fresh_list: []const postings.Posting = if (shared) blk: {
                const fresh_entry = fresh.terms[fresh_term];
                break :blk fresh.postings[fresh_entry.postings_start..][0..fresh_entry.postings_length];
            } else &.{};
            var a: usize = 0;
            var b: usize = 0;
            while (a < kept.items.len or b < fresh_list.len) {
                const take_fresh = a == kept.items.len or (b < fresh_list.len and new_of_fresh[fresh_list[b].document_index] < kept.items[a].document);
                if (take_fresh) {
                    const posting = fresh_list[b];
                    const end = try skipVarintsChecked(fresh_sections.positions, fresh_cursor, posting.term_frequency);
                    try writer.posting(new_of_fresh[posting.document_index], posting.term_frequency, fresh_sections.positions[fresh_cursor..end]);
                    fresh_cursor = end;
                    b += 1;
                } else {
                    const item = kept.items[a];
                    try writer.posting(item.document, item.frequency, item.bytes);
                    a += 1;
                }
            }
            if (shared) fresh_term += 1;
        }
        if (merged.items.len != 0) {
            // The dictionary pass: a term is not empty and comes strictly
            // after the one before it (both inputs are sorted, so a merge
            // never writes a descending pair; the check is kept).
            if (name.len == 0 or name.len > std.math.maxInt(u32)) Refusals.note(&refusals.dictionary, error.InvalidTerm);
            if (term_count != 0) switch (std.mem.order(u8, last_term.items, name)) {
                .lt => {},
                .eq => Refusals.note(&refusals.dictionary, error.DuplicateTerm),
                .gt => unsorted = true,
            };
            // `encodeV3AllocMarked`'s entry: the common prefix capped at
            // `max_shared_v3`, the suffix, the frequency, the coded length.
            const coded_before = coded.used;
            var last_document: u32 = 0;
            for (merged.items, 0..) |posting, k| {
                const delta: u32 = if (k == 0) posting.document_index else posting.document_index -% last_document;
                last_document = posting.document_index;
                const one: u32 = @intFromBool(posting.term_frequency == 1);
                try coded.varint((delta << 1) | one);
                if (one == 0) try coded.varint(posting.term_frequency);
            }
            var shared_prefix: usize = 0;
            const limit = @min(last_term.items.len, name.len, lexical_segment.max_shared_v3);
            while (shared_prefix < limit and last_term.items[shared_prefix] == name[shared_prefix]) shared_prefix += 1;
            try dictionary.varint(@intCast(shared_prefix));
            try dictionary.varint(@intCast(name.len - shared_prefix));
            try dictionary.bytes(name[shared_prefix..]);
            try dictionary.varint(@intCast(merged.items.len));
            try dictionary.varint(@intCast(coded.used - coded_before));
            term_text += name.len;
            last_term.clearRetainingCapacity();
            try last_term.appendSlice(scratch, name);
            term_count += 1;
            posting_count += merged.items.len;
        }
        if (order != .gt) current = try stream.next(walk);
    }
    // S6-T38 ruling 12: `decodeV3`'s checks after the last term (they ran in
    // the `verify` that preceded this merge), before the merge's own.
    try stream.finish();
    // Every ordinal of both sections read, none left over.
    if (cursor != stream.positions.len or fresh_cursor != fresh_sections.positions.len) return error.InvalidLexicalSection;
    // Spilled: the positions part's mapping, unmapped when it is copied (or
    // here, on a way out before that).
    var positions_map: engine_module.MappedBytes = &.{};
    defer write_scratch.unmap(positions_map);
    const positions_out: []const u8 = if (spilled) blk: {
        positions_map = try positions_sink.finish();
        break :blk positions_map;
    } else try positions_sink.written();
    stages.sub("build_lexical.merge");

    // (d) Section 5: each document's table, previous or fresh (one byte per
    // token in both: a copy), straight into the section.
    const old_starts = try offsetTableStarts(scratch, .{ .positions = stream.positions, .offsets = stream.offsets, .coding = .one_byte }, previous_lengths);
    defer scratch.free(old_starts);
    const fresh_starts = try offsetTableStarts(scratch, fresh_sections, fresh.document_lengths);
    defer scratch.free(fresh_starts);
    stages.inner("build_lexical.offsets.starts");
    var offsets_length: usize = 0;
    fresh_index = 0;
    for (sources) |item| switch (item) {
        .carried => |old| offsets_length += old_starts[old + 1] - old_starts[old],
        .fresh => {
            offsets_length += fresh_starts[fresh_index + 1] - fresh_starts[fresh_index];
            fresh_index += 1;
        },
    };

    // The header's term count is a `u32`; `validateIndexMarked` refused more
    // (`CountOverflow`) and so does this. Not reachable: that many distinct
    // terms do not fit any memory this engine runs in, so no test is asked.
    _ = std.math.cast(u32, term_count) orelse return error.CountOverflow;

    // The document lengths, the section and its header.
    var lengths_bytes: usize = 0;
    for (document_lengths) |length| lengths_bytes += varintLength(length);
    const parts = lexical_segment.PartsV4{
        .document_count = sources.len,
        .term_count = term_count,
        .posting_count = posting_count,
        .average_document_length = average,
        .lengths_bytes = lengths_bytes,
        .dictionary_bytes = dictionary.used,
        .coded_bytes = coded.used,
        .positions_bytes = positions_out.len,
        .offsets_bytes = offsets_length,
        .term_text_bytes = term_text,
    };
    var offsets_start: usize = undefined;
    const output: []const u8 = if (spilled) spilled_output: {
        // The section goes to its own scratch file: the header (its checksum
        // field zero) and then the lengths, the three parts and section 5,
        // hashed as they go out; the checksum is written last, at its place.
        var section = try write_scratch.Writer.createNamed(scratch_files);
        defer section.deinit();
        var header_bytes: [lexical_segment.header_length_v3]u8 = undefined;
        lexical_segment.writeHeaderV4(&header_bytes, parts);
        try section.put(&header_bytes);
        try section.flush();
        section.startHash(header_bytes[0 .. header_bytes.len - 8]);
        var written: usize = lexical_segment.header_length_v3;
        for (document_lengths) |length| {
            _ = try section.varint(length);
            written += varintLength(length);
        }
        // Each part is given back (its mapping, then the file with it) as soon
        // as it is copied.
        var dictionary_map = try dictionary.finish();
        defer write_scratch.unmap(dictionary_map);
        try section.put(dictionary_map);
        written += dictionary_map.len;
        write_scratch.unmap(dictionary_map);
        dictionary_map = &.{};
        var coded_map = try coded.finish();
        defer write_scratch.unmap(coded_map);
        try section.put(coded_map);
        written += coded_map.len;
        write_scratch.unmap(coded_map);
        coded_map = &.{};
        try section.put(positions_out);
        written += positions_out.len;
        write_scratch.unmap(positions_map);
        positions_map = &.{};
        offsets_start = written;
        fresh_index = 0;
        for (sources) |item| {
            const piece = switch (item) {
                .carried => |old| stream.offsets[old_starts[old]..old_starts[old + 1]],
                .fresh => blk: {
                    defer fresh_index += 1;
                    break :blk fresh_sections.offsets[fresh_starts[fresh_index]..fresh_starts[fresh_index + 1]];
                },
            };
            try section.put(piece);
            written += piece.len;
        }
        std.debug.assert(written == parts.total());
        break :spilled_output try section.finish(lexical_segment.header_length_v3 - 8, true);
    } else memory_output: {
        const buffer = try allocator.alloc(u8, parts.total());
        lexical_segment.writeHeaderV4(buffer, parts);
        var at: usize = lexical_segment.header_length_v3;
        for (document_lengths) |length| {
            var remaining = length;
            while (remaining >= 0x80) : (remaining >>= 7) {
                buffer[at] = @as(u8, @truncate(remaining)) | 0x80;
                at += 1;
            }
            buffer[at] = @truncate(remaining);
            at += 1;
        }
        // S6-T37 (e): each part is given back as soon as it is copied (nothing
        // reads the dictionary, the coded lists or section 4 after this), freed
        // with the allocator that made it. The `defer`s above then free an empty
        // slice, which is nothing.
        const dictionary_part = dictionary.written();
        @memcpy(buffer[at..][0..dictionary_part.len], dictionary_part);
        at += dictionary_part.len;
        scratch.free(dictionary.buffer);
        dictionary.buffer = &.{};
        const coded_part = coded.written();
        @memcpy(buffer[at..][0..coded_part.len], coded_part);
        at += coded_part.len;
        scratch.free(coded.buffer);
        coded.buffer = &.{};
        @memcpy(buffer[at..][0..positions_out.len], positions_out);
        at += positions_out.len;
        scratch.free(positions_buffer);
        positions_buffer = &.{};
        offsets_start = at;
        fresh_index = 0;
        for (sources) |item| {
            const piece = switch (item) {
                .carried => |old| stream.offsets[old_starts[old]..old_starts[old + 1]],
                .fresh => blk: {
                    defer fresh_index += 1;
                    break :blk fresh_sections.offsets[fresh_starts[fresh_index]..fresh_starts[fresh_index + 1]];
                },
            };
            @memcpy(buffer[at..][0..piece.len], piece);
            at += piece.len;
        }
        std.debug.assert(at == buffer.len);
        lexical_segment.sealV4(buffer);
        break :memory_output buffer;
    };
    stages.inner("build_lexical.offsets.copy");
    stages.sub("build_lexical.offsets");

    // The rest of the validation: the offsets walk, and the order and the
    // size `encodeV3AllocMarked` holds the dictionary and the documents to.
    postings.validateOneByteOffsets(output[offsets_start..], document_lengths, null) catch Refusals.note(&refusals.positions, error.InvalidPositions);
    if (unsorted) refusals.positions = error.UnsortedTerms;
    if (sources.len > std.math.maxInt(u32) / 2) refusals.late = error.CountOverflow;
    return .{ .encoded = output, .term_count = term_count, .posting_count = posting_count, .refusal = refusals.first() };
}

/// The bytes of `value` as a varint.
fn varintLength(value: u32) usize {
    var length: usize = 1;
    var remaining = value;
    while (remaining >= 0x80) : (remaining >>= 7) length += 1;
    return length;
}

test "S6-T36: the fresh build, with its ids and pairs and its early frees, equals lexical_build.buildPositional byte for byte" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var prng = std.Random.DefaultPrng.init(36);
    const random = prng.random();
    const words = [_][]const u8{ "alpha", "beta", "gamma", "delta", "dough", "rests", "count", "me", "in", "பள்ளி", "விடுமுறை", "x" };
    var round: usize = 0;
    while (round < 40) : (round += 1) {
        const count = if (round == 0) 0 else random.intRangeAtMost(usize, 1, 60);
        const documents = try a.alloc(hybrid.Document, count);
        const lists = try a.alloc([]const analysis.PositionedToken, count);
        const sources = try a.alloc(DocSource, count);
        for (documents, lists, sources, 0..) |*document, *list, *item, i| {
            var text = std.ArrayList(u8).empty;
            const length = if (i % 7 == 3) 0 else random.intRangeAtMost(usize, 1, 40);
            for (0..length) |k| {
                if (k != 0) try text.append(a, ' ');
                try text.appendSlice(a, words[random.uintLessThan(usize, if (round % 2 == 0) words.len else 3)]);
                // Mostly repeated words, now and then a term of its own.
                if (random.uintLessThan(u8, 5) == 0) try text.print(a, "{d}", .{random.uintLessThan(u32, 1000)});
            }
            document.* = .{ .id = "d", .text = text.items };
            list.* = try @import("analyzer_v2.zig").tokenizePositioned(a, text.items);
            item.* = .{ .fresh = list.* };
        }
        const reference = try lexical_build.buildPositional(a, documents, lists);
        var no_stages = Stages{};
        const built = try buildPositionalFresh(a, sources, &no_stages, 0, null);
        const expected = try lexical_segment.encodeV3Alloc(a, reference);
        const actual = try lexical_segment.encodeV3Alloc(a, built);
        try std.testing.expectEqualSlices(u8, expected, actual);
        try std.testing.expectEqual(reference.postings.len, built.postings.len);
        try std.testing.expectEqual(reference.terms.len, built.terms.len);
    }
}

test "S6-T49: a wrong count of distinct terms changes the memory of the fresh build, never a byte" {
    var arena_state = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var prng = std.Random.DefaultPrng.init(49);
    const random = prng.random();
    const words = [_][]const u8{ "alpha", "beta", "gamma", "delta", "dough", "rests", "count", "me", "in", "பள்ளி", "விடுமுறை", "x" };
    var round: usize = 0;
    while (round < 30) : (round += 1) {
        const count = if (round == 0) 0 else random.intRangeAtMost(usize, 1, 80);
        const sources = try a.alloc(DocSource, count);
        for (sources, 0..) |*item, i| {
            var text = std.ArrayList(u8).empty;
            const length = if (i % 7 == 3) 0 else random.intRangeAtMost(usize, 1, 50);
            for (0..length) |k| {
                if (k != 0) try text.append(a, ' ');
                try text.appendSlice(a, words[random.uintLessThan(usize, if (round % 2 == 0) words.len else 3)]);
                if (random.uintLessThan(u8, 3) == 0) try text.print(a, "{d}", .{random.uintLessThan(u32, 2000)});
            }
            item.* = .{ .fresh = try @import("analyzer_v2.zig").tokenizePositioned(a, text.items) };
        }
        var no_stages = Stages{};
        const unknown = try buildPositionalFresh(a, sources, &no_stages, 0, null);
        const expected = try lexical_segment.encodeV3Alloc(a, unknown);
        const truth = unknown.terms.len;
        // Zero (not known), the true count, a tenth of it, ten times it, and
        // counts the map cannot take: S6-T51 adds the review's two (2,000,000,000
        // and 3,500,000,000, both above `max_map_hint`) and the first one over it.
        // None of these asks for a table, so none allocates one.
        for ([_]usize{ truth, truth / 10, truth * 10 + 1, max_map_hint + 1, 2_000_000_000, 3_500_000_000, std.math.maxInt(u32), std.math.maxInt(usize) }) |hint| {
            const built = try buildPositionalFresh(a, sources, &no_stages, hint, null);
            try std.testing.expectEqualSlices(u8, expected, try lexical_segment.encodeV3Alloc(a, built));
        }
    }
}

test "S6-T51: the dictionary map's size is asked for exactly where the standard map can take it" {
    try std.testing.expectEqual(@as(?u32, null), mapCapacityHint(0));
    try std.testing.expectEqual(@as(?u32, 1), mapCapacityHint(1));
    // Just under the limit and at it: asked (a build with it would ask for a
    // table of 2^31 slots, so only the function is run here); just over it,
    // and the counts of the S6-T49 review: not asked.
    try std.testing.expectEqual(@as(?u32, 1_717_986_917), mapCapacityHint(1_717_986_917));
    try std.testing.expectEqual(@as(?u32, 1_717_986_918), mapCapacityHint(max_map_hint));
    try std.testing.expectEqual(@as(?u32, null), mapCapacityHint(max_map_hint + 1));
    try std.testing.expectEqual(@as(?u32, null), mapCapacityHint(2_000_000_000));
    try std.testing.expectEqual(@as(?u32, null), mapCapacityHint(3_500_000_000));
    try std.testing.expectEqual(@as(?u32, null), mapCapacityHint(std.math.maxInt(u32)));
    try std.testing.expectEqual(@as(?u32, null), mapCapacityHint(std.math.maxInt(usize)));
    // The limit is the standard map's: the capacity it computes for the largest
    // count asked is 2^31 (a power of two of 32 bits), and the next count's is
    // not.
    try std.testing.expectEqual(@as(u64, 1) << 31, @as(u64, max_map_hint) * 100 / 80 + 1);
    try std.testing.expect(@as(u64, max_map_hint + 1) * 100 / 80 + 1 > @as(u64, 1) << 31);
}

test "S6-T52 (S6-T51 ruling 32): the fresh build releases the token arena it is given, and the same bytes come out" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    // The token lists live in `lists` (as `buildGeneration`'s `token_arena` holds them), their bytes in `a`.
    var lists = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer lists.deinit();
    const sources = try a.alloc(DocSource, 4);
    for (sources, 0..) |*item, i| {
        const text = try std.fmt.allocPrint(a, "alpha beta gamma {d} alpha delta beta {d} dough rests", .{ i, i * 3 });
        const positioned = try @import("analyzer_v2.zig").tokenizePositioned(a, text);
        item.* = .{ .fresh = try lists.allocator().dupe(analysis.PositionedToken, positioned) };
    }
    var no_stages = Stages{};
    const expected = try lexical_segment.encodeV3Alloc(a, try buildPositionalFresh(a, sources, &no_stages, 0, null));
    // Given no arena, the lists stay where they are; given it, the build has released them when it returns.
    try std.testing.expect(lists.queryCapacity() > 0);
    const built = try buildPositionalFresh(a, sources, &no_stages, 0, &lists);
    try std.testing.expectEqual(@as(usize, 0), lists.queryCapacity());
    try std.testing.expectEqualSlices(u8, expected, try lexical_segment.encodeV3Alloc(a, built));
}

test "S6-T52 ruling 13: the text of an unchanged file is released at its hash only when the previous record agrees with what was read" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const text = "# Note\n\nsome words on a page\n";
    const digest = hashHex(text);
    var raw: [32]u8 = undefined;
    std.crypto.hash.sha2.Sha256.hash(text, &raw, .{});
    const entry = source.FileEntry{ .path = "home/n.md", .bytes = "", .text_length = text.len, .line_count = 3, .line_map = "", .sha256 = raw, .encoding = .utf8 };
    // The comparison itself: the record agrees; its length differs; its digest differs; there is none.
    try std.testing.expect(previousRecordAgrees(entry, text.len, &digest));
    try std.testing.expect(!previousRecordAgrees(entry, text.len + 1, &digest));
    try std.testing.expect(!previousRecordAgrees(entry, text.len - 1, &digest));
    var other = entry;
    other.sha256[0] ^= 1;
    try std.testing.expect(!previousRecordAgrees(other, text.len, &digest));
    try std.testing.expect(!previousRecordAgrees(null, text.len, &digest));
    // The kept cases, each with everything else as it would be for a release. A previous section of
    // the older form that holds the record and agrees with it is not enough.
    const older = try source.open(try source.encode(a, &.{.{ .path = "home/n.md", .bytes = text }}));
    try std.testing.expect(older.v2 == null);
    try std.testing.expect(previousRecordAgrees(older.find("home/n.md"), text.len, &digest));
    const old = File{
        .root_id = "home",
        .rel = "n.md",
        .record = "home/n.md",
        .status = .indexed,
        .hash = &digest,
        .size = text.len,
        .mtime_ms = null,
        .labels = &.{},
        .chunker = "md_section",
        .prev_record = "home/n.md",
    };
    const content = Content{ .file = "/desk/n.md" };
    try std.testing.expect(!releasableAtHash(content, old, .{}, older, text, text.len, &digest)); // the older form
    try std.testing.expect(!releasableAtHash(content, old, .{}, null, text, text.len, &digest)); // no previous section
    // The same with the cheap conditions each broken in turn; every one is false before any section is asked.
    try std.testing.expect(!releasableAtHash(.{ .bytes = text }, old, .{}, older, text, text.len, &digest)); // the host's bytes
    var moved = old;
    moved.moved_from = "home/m.md";
    try std.testing.expect(!releasableAtHash(content, moved, .{}, older, text, text.len, &digest)); // a moved file
    try std.testing.expect(!releasableAtHash(content, old, .{ .profile = false }, older, text, text.len, &digest)); // no profile
    try std.testing.expect(!releasableAtHash(content, old, .{}, older, text, text.len + 4, &digest)); // not the whole buffer
}

test "S6-T36 ruling 28: the fresh build over documents of 65 to 200 tokens and one of more than 70,000 holds each term's positions as the token sequence gives them" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var prng = std.Random.DefaultPrng.init(28);
    const random = prng.random();
    // Thirty documents of 65 to 200 tokens, then one of 70,500 (past the 16 bits
    // an ordinal could be cut to). Words of an invented vocabulary of 300, so
    // that terms repeat inside a document and across them.
    const long_tokens: usize = 70_500;
    const count: usize = 31;
    const sources = try a.alloc(DocSource, count);
    for (sources, 0..) |*item, i| {
        const tokens: usize = if (i == count - 1) long_tokens else random.intRangeAtMost(usize, 65, 200);
        var text = std.ArrayList(u8).empty;
        for (0..tokens) |k| {
            if (k != 0) try text.append(a, ' ');
            try text.print(a, "wq{d}", .{random.uintLessThan(u32, 300)});
        }
        const list = try @import("analyzer_v2.zig").tokenizePositioned(a, text.items);
        try std.testing.expectEqual(tokens, list.len);
        item.* = .{ .fresh = list };
    }

    // What the index must hold, from the token sequence itself: for each term,
    // its (document, ordinal) pairs in document order, then ordinal order.
    const Pair = struct { document: u32, ordinal: u32 };
    var expected = std.StringHashMap(std.ArrayList(Pair)).init(a);
    for (sources, 0..) |item, document| {
        for (item.fresh, 0..) |token, ordinal| {
            const entry = try expected.getOrPut(token.bytes);
            if (!entry.found_existing) entry.value_ptr.* = .empty;
            try entry.value_ptr.append(a, .{ .document = @intCast(document), .ordinal = @intCast(ordinal) });
        }
    }
    var names = std.ArrayList([]const u8).empty;
    var keys = expected.keyIterator();
    while (keys.next()) |key| try names.append(a, key.*);
    std.mem.sort([]const u8, names.items, {}, struct {
        fn less(_: void, x: []const u8, y: []const u8) bool {
            return std.mem.lessThan(u8, x, y);
        }
    }.less);

    var no_stages = Stages{};
    const built = try buildPositionalFresh(a, sources, &no_stages, 0, null);
    try std.testing.expectEqual(names.items.len, built.terms.len);
    try std.testing.expectEqual(count, built.document_lengths.len);
    for (sources, built.document_lengths) |item, length| try std.testing.expectEqual(item.fresh.len, length);
    const sections = built.positions.?;
    var at: usize = 0;
    var longest_ordinal: u32 = 0;
    for (names.items, built.terms) |name, entry| {
        try std.testing.expectEqualStrings(name, entry.term);
        const wanted = expected.get(name).?.items;
        var seen: usize = 0;
        for (built.postings[entry.postings_start..][0..entry.postings_length]) |posting| {
            // The posting's positions: the first absolute, every later one a gap.
            var last: u32 = 0;
            for (0..posting.term_frequency) |k| {
                const value = postings.readVarint(sections.positions, &at) orelse return error.TestUnexpectedResult;
                const ordinal = if (k == 0) value else last + value;
                last = ordinal;
                try std.testing.expect(seen < wanted.len);
                try std.testing.expectEqual(wanted[seen].document, posting.document_index);
                try std.testing.expectEqual(wanted[seen].ordinal, ordinal);
                longest_ordinal = @max(longest_ordinal, ordinal);
                seen += 1;
            }
        }
        try std.testing.expectEqual(wanted.len, seen);
    }
    try std.testing.expectEqual(sections.positions.len, at);
    try std.testing.expect(longest_ordinal > 65_535);
}

test "S4-T12 ruling 4: the merge refuses a previous section 4 or 5 with a byte left over or missing, in every build" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const documents = [_]hybrid.Document{
        .{ .id = "a", .text = "count me in, count me in" },
        .{ .id = "b", .text = "the the dough rests" },
        .{ .id = "c", .text = "பள்ளி விடுமுறை" },
    };
    var lists: [documents.len][]const analysis.PositionedToken = undefined;
    for (documents, 0..) |document, i| lists[i] = try @import("analyzer_v2.zig").tokenizePositioned(a, document.text);
    const previous = try lexical_build.buildPositional(a, &documents, &lists);
    const sections = previous.positions.?;
    const sources = [_]DocSource{ .{ .carried = 0 }, .{ .carried = 1 }, .{ .carried = 2 } };
    var no_stages = Stages{};

    // The walk itself: every document carried gives the same sections back.
    const same = try mergeCarried(a, previous, &sources, &no_stages, 0, null);
    try std.testing.expectEqualSlices(u8, sections.positions, same.positions.?.positions);
    try std.testing.expectEqualSlices(u8, sections.offsets, same.positions.?.offsets);

    const positions_longer = try std.mem.concat(a, u8, &.{ sections.positions, &.{0x00} });
    const offsets_longer = try std.mem.concat(a, u8, &.{ sections.offsets, &.{0x00} });
    const cases = [_]postings.PositionSections{
        // Section 4 with one byte left over: the merge's end-of-walk check.
        .{ .positions = positions_longer, .offsets = sections.offsets },
        // Section 4 one byte short: the walk ends early.
        .{ .positions = sections.positions[0 .. sections.positions.len - 1], .offsets = sections.offsets },
        // Section 5 with one byte left over: `offsetTableStarts`' end check.
        .{ .positions = sections.positions, .offsets = offsets_longer },
        // Section 5 one byte short: the walk ends early.
        .{ .positions = sections.positions, .offsets = sections.offsets[0 .. sections.offsets.len - 1] },
    };
    for (cases) |damaged| {
        var bad = previous;
        bad.positions = damaged;
        try std.testing.expectError(error.InvalidLexicalSection, mergeCarried(a, bad, &sources, &no_stages, 0, null));
    }
}

test "S6-T34 rework 3: the streamed merge refuses a previous section that is not HYBLEX04 itself, with the reader's error for an unknown version" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    const documents = [_]hybrid.Document{
        .{ .id = "a", .text = "count me in, count me in" },
        .{ .id = "b", .text = "the the dough rests" },
    };
    var lists: [documents.len][]const analysis.PositionedToken = undefined;
    for (documents, 0..) |document, i| lists[i] = try @import("analyzer_v2.zig").tokenizePositioned(a, document.text);
    var previous = try lexical_build.buildPositional(a, &documents, &lists);
    var no_stages = Stages{};
    const sources = [_]DocSource{ .{ .carried = 0 }, .{ .carried = 1 } };

    // The section as HYBLEX04 is merged; the same index without positions is
    // written as HYBLEX03, which a `Stream` opens and the merge refuses.
    const v4 = try lexical_segment.encodeV3AllocMarked(a, previous, LexicalMarks{ .stages = &no_stages });
    try std.testing.expectEqual(lexical_segment.version_v4, (try lexical_segment.inspect(v4)).version);
    var lengths = try a.alloc(u32, documents.len);
    var stream = try lexical_segment.Stream.open(v4, try lexical_segment.inspect(v4), lengths, a);
    _ = try mergeStreamed(a, &stream, lengths, &sources, &no_stages, 0, null);

    previous.positions = null;
    const v3 = try lexical_segment.encodeV3AllocMarked(a, previous, LexicalMarks{ .stages = &no_stages });
    const header = try lexical_segment.inspect(v3);
    try std.testing.expectEqual(lexical_segment.version_v3, header.version);
    lengths = try a.alloc(u32, documents.len);
    var older = try lexical_segment.Stream.open(v3, header, lengths, a);
    try std.testing.expectError(error.UnsupportedVersion, mergeStreamed(a, &older, lengths, &sources, &no_stages, 0, null));
}

// -------------------------------------------------------- rename detection ---

fn lessThanString(_: void, a: []const u8, b: []const u8) bool {
    return std.mem.order(u8, a, b) == .lt;
}

fn detectRenames(
    allocator: std.mem.Allocator,
    work: *Work,
    ambiguous: *std.ArrayList(AmbiguousMove),
) !void {
    // Removed: indexed before, gone by a `remove` in this batch, hash known.
    // Added: absent (or not indexed) before, new content in this batch.
    const Key = struct { root_id: []const u8, hash: []const u8 };
    var removed = std.StringHashMapUnmanaged(std.ArrayList([]const u8)).empty;
    var added = std.StringHashMapUnmanaged(std.ArrayList([]const u8)).empty;
    var keys = std.ArrayList(Key).empty;
    var gone = work.gone.iterator();
    while (gone.next()) |entry| {
        if (entry.value_ptr.* != .removed or work.files.contains(entry.key_ptr.*)) continue;
        const initial = work.initial.get(entry.key_ptr.*) orelse continue;
        if (initial.status != .indexed or initial.hash.len == 0) continue;
        const key = try std.mem.concat(allocator, u8, &.{ initial.root_id, "\x00", initial.hash });
        const gop = try removed.getOrPut(allocator, key);
        if (!gop.found_existing) {
            gop.value_ptr.* = .empty;
            try keys.append(allocator, .{ .root_id = initial.root_id, .hash = initial.hash });
        }
        try gop.value_ptr.append(allocator, entry.key_ptr.*);
    }
    var files = work.files.iterator();
    while (files.next()) |entry| {
        const file = entry.value_ptr.*;
        if (!file.from_content or file.moved_from != null or file.status != .indexed) continue;
        if (work.initial.get(file.record)) |initial| if (initial.status == .indexed) continue;
        const key = try std.mem.concat(allocator, u8, &.{ file.root_id, "\x00", file.hash });
        const gop = try added.getOrPut(allocator, key);
        if (!gop.found_existing) gop.value_ptr.* = .empty;
        try gop.value_ptr.append(allocator, file.record);
    }
    std.mem.sort(Key, keys.items, {}, struct {
        fn lessThan(_: void, a: Key, b: Key) bool {
            const order = std.mem.order(u8, a.root_id, b.root_id);
            if (order != .eq) return order == .lt;
            return std.mem.order(u8, a.hash, b.hash) == .lt;
        }
    }.lessThan);
    for (keys.items) |key| {
        const joined = try std.mem.concat(allocator, u8, &.{ key.root_id, "\x00", key.hash });
        const from = removed.get(joined).?.items;
        const to_list = added.get(joined) orelse continue;
        const to = to_list.items;
        std.mem.sort([]const u8, from, {}, lessThanString);
        std.mem.sort([]const u8, to, {}, lessThanString);
        const count = @min(from.len, to.len);
        const pairs = try allocator.alloc(MovePair, count);
        for (0..count) |i| {
            const source_record = from[i];
            const target = work.files.getPtr(to[i]).?;
            const initial = work.initial.get(source_record).?;
            target.moved_from = initial.rel;
            target.from_content = false;
            // Copy the chunks (re-keyed) when the chunker is the same; a
            // different extension re-chunks the bytes it already has.
            if (chunker.kindForPath(initial.rel) == chunker.kindForPath(target.rel)) {
                target.prev_record = source_record;
                target.read = target.fresh;
                target.fresh = null;
            }
            try work.gone.put(allocator, source_record, .moved);
            pairs[i] = .{ .from = initial.rel, .to = target.rel };
        }
        if (from.len > 1 or to.len > 1) {
            const from_rel = try allocator.alloc([]const u8, from.len);
            for (from, from_rel) |record, *rel| rel.* = work.initial.get(record).?.rel;
            const to_rel = try allocator.alloc([]const u8, to.len);
            for (to, to_rel) |record, *rel| rel.* = work.files.get(record).?.rel;
            // S6-T37: the report outlives the write, and `initial`'s strings can be
            // slices of the previous sections, which are mapped during the write
            // and unmapped before it ends: the strings this keeps are copied.
            for (from_rel) |*rel| rel.* = try allocator.dupe(u8, rel.*);
            for (pairs) |*pair| pair.from = try allocator.dupe(u8, pair.from);
            try ambiguous.append(allocator, .{ .root_id = try allocator.dupe(u8, key.root_id), .sha256 = try allocator.dupe(u8, key.hash), .from = from_rel, .to = to_rel, .pairs = pairs });
        }
    }
}

// --------------------------------------------------------- the generation ---

pub const Built = struct {
    catalog: ?[]const u8 = null,
    /// S4-T2 R3: the generation's recovery-state section (`state-N.hybstate`).
    state: []const u8,
    /// Its file name, which the `INDEX-STATE.json` pointer names (S4-T4).
    state_file: []const u8,
    filename_lexical: ?[]const u8 = null,
    manifest: []const u8,
    documents: []const u8,
    lexical: []const u8,
    source: ?[]const u8,
    /// S6-T28: the profile section (`profile-N.hybprf`), bound by the meta.
    profile: ?[]const u8 = null,
    state_roots: []const incremental_state.Root,
    state_files: []const incremental_state.Entry,
    document_count: usize,
    term_count: usize,
    posting_count: usize,
};

/// S6-T28: one file's profile record: its fields' bytes in the build's list.
const ProfileSlot = struct { file: *const File, start: usize, end: usize };

/// S6-T28: the previous generation's profile section, opened and checked;
/// null when it binds none or the section cannot be read or is damaged (its
/// records are then computed again from the bytes).
fn loadProfileSection(allocator: std.mem.Allocator, io: std.Io, dir: std.Io.Dir, meta: manifest.Meta, maps: *PreviousMaps) !?profile_section.Section {
    const binding = (manifest.profileBindingOfValue(allocator, meta) catch |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        error.InvalidMeta => return null,
    }) orelse return null;
    // S6-T52 ruling 15: mapped read-only like the four sections, into `maps.ranges[.profile]`
    // (made here, by `mapOrRead`); where a map cannot be made it is read whole into the
    // arena, as before. Released with the four, by `previous_maps.release()` right after
    // `buildGeneration` and by the `defer` on every other way out, before the publish whose
    // prune may unlink the file. Its only reader is `buildGeneration` (`prev_profile`), and
    // that copies an entry's fields out (`appendSlice`), so the built profile holds no
    // slice of the range.
    const bytes = mapOrRead(allocator, io, dir, binding.file, .profile, maps) catch |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        else => return null,
    };
    if (bytes.len != binding.bytes or profile_section.sectionChecksum(bytes) != binding.checksum) return null;
    return profile_section.open(allocator, bytes) catch |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        else => null,
    };
}

fn lessThanFileRecord(_: void, a: *const File, b: *const File) bool {
    return std.mem.order(u8, a.record, b.record) == .lt;
}

fn chunkerIndex(kind: chunker.Kind) u16 {
    return switch (kind) {
        .line_window => 0,
        .md_section => 1,
    };
}

/// S4-T16 ruling 3 (finding 4): the work table's files in record-path
/// order, as sorting them all gives. When the previous state's records
/// ascend strictly (`Work.order`), every file still under the key the state
/// put it at, with the very record slice put there, takes that position;
/// the others (added, moved, changed into a new struct, or put by a copy
/// under another key) are sorted and merged in. Keys are unique, so the
/// placed files ascend and no merged pair compares equal: the result is
/// the sort's. Any other state takes the sort of every file.
fn orderedFiles(allocator: std.mem.Allocator, work: *const Work) ![]*const File {
    const files = try allocator.alloc(*const File, work.files.count());
    var it = work.files.iterator();
    if (!work.order_ascending) {
        var i: usize = 0;
        while (it.next()) |entry| : (i += 1) files[i] = entry.value_ptr;
        std.mem.sort(*const File, files, {}, lessThanFileRecord);
        return files;
    }
    const order = work.order.items;
    const placed = try allocator.alloc(?*const File, order.len);
    defer allocator.free(placed);
    @memset(placed, null);
    var touched = std.ArrayList(*const File).empty;
    defer touched.deinit(allocator);
    while (it.next()) |entry| {
        const file = entry.value_ptr;
        if (file.order < order.len and order[file.order].ptr == file.record.ptr and order[file.order].len == file.record.len) {
            placed[file.order] = file;
        } else try touched.append(allocator, file);
    }
    std.mem.sort(*const File, touched.items, {}, lessThanFileRecord);
    var out: usize = 0;
    var next_touched: usize = 0;
    for (placed) |slot| {
        const file = slot orelse continue;
        while (next_touched < touched.items.len and lessThanFileRecord({}, touched.items[next_touched], file)) : (next_touched += 1) {
            files[out] = touched.items[next_touched];
            out += 1;
        }
        files[out] = file;
        out += 1;
    }
    for (touched.items[next_touched..]) |file| {
        files[out] = file;
        out += 1;
    }
    std.debug.assert(out == files.len);
    return files;
}

fn testFile(record: []const u8, order: u32) File {
    return .{ .root_id = "r", .rel = record, .record = record, .status = .indexed, .hash = "", .size = null, .mtime_ms = null, .labels = &.{}, .chunker = null, .prev_record = record, .order = order };
}

fn testRecordName(a: std.mem.Allocator, random: std.Random) ![]u8 {
    // Short names over a small alphabet, so names share prefixes and
    // `.` (0x2e), `/` (0x2f) and `0` (0x30) meet at the same depth.
    const alphabet = "ab./0";
    const name = try a.alloc(u8, 1 + random.uintLessThan(usize, 5));
    for (name) |*c| c.* = alphabet[random.uintLessThan(usize, alphabet.len)];
    return name;
}

test "S4-T16 ruling 3 (finding 4): the merged file order equals the sort of every file over random batches" {
    var prng = std.Random.DefaultPrng.init(0x5416_0003);
    const random = prng.random();
    var merged: usize = 0;
    var moved_kept_order: usize = 0;
    for (0..400) |round| {
        var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena.deinit();
        const a = arena.allocator();
        var work = Work{ .allocator = a };
        // The previous state: distinct records, ascending.
        var names = std.ArrayList([]const u8).empty;
        for (0..random.uintLessThan(usize, 80)) |_| try names.append(a, try testRecordName(a, random));
        std.mem.sort([]const u8, names.items, {}, lessThanString);
        for (names.items, 0..) |name, index| {
            if (index > 0 and std.mem.eql(u8, names.items[index - 1], name)) continue;
            const position: u32 = @intCast(work.order.items.len);
            try work.order.append(a, name);
            try work.files.put(a, name, testFile(name, position));
        }
        // Every tenth round: a state out of order, the plain sort.
        work.order_ascending = round % 10 != 0;
        if (work.order_ascending) merged += 1;
        // The batch.
        for (0..random.uintLessThan(usize, 12)) |_| {
            const keys = try a.alloc([]const u8, work.files.count());
            var keys_it = work.files.keyIterator();
            var k: usize = 0;
            while (keys_it.next()) |key| : (k += 1) keys[k] = key.*;
            const existing: ?[]const u8 = if (keys.len == 0) null else keys[random.uintLessThan(usize, keys.len)];
            switch (random.uintLessThan(u8, 5)) {
                // Removed.
                0 => if (existing) |key| {
                    _ = work.files.remove(key);
                },
                // Added under a new name.
                1 => {
                    const name = try testRecordName(a, random);
                    if (!work.files.contains(name)) try work.files.put(a, name, testFile(name, no_order));
                },
                // Moved: the struct copied under a new name, keeping its
                // order number (the case the slice check exists for).
                2 => if (existing) |key| {
                    const name = try testRecordName(a, random);
                    if (!work.files.contains(name)) {
                        var file = work.files.fetchRemove(key).?.value;
                        file.record = name;
                        if (file.order != no_order) moved_kept_order += 1;
                        try work.files.put(a, name, file);
                    }
                },
                // Changed: a new struct under the same name, from a new
                // slice with the same bytes, the order number kept.
                3 => if (existing) |key| {
                    var file = work.files.get(key).?;
                    file.record = try a.dupe(u8, key);
                    try work.files.put(a, key, file);
                },
                // Unchanged but named: the same struct put again.
                else => if (existing) |key| try work.files.put(a, key, work.files.get(key).?),
            }
        }
        const expected = try a.alloc(*const File, work.files.count());
        var it = work.files.iterator();
        var i: usize = 0;
        while (it.next()) |entry| : (i += 1) expected[i] = entry.value_ptr;
        std.mem.sort(*const File, expected, {}, lessThanFileRecord);
        const got = try orderedFiles(a, &work);
        std.testing.expectEqualSlices(*const File, expected, got) catch |err| {
            std.debug.print("S4-T16 ruling 3: round {d}\n", .{round});
            return err;
        };
    }
    try std.testing.expect(merged >= 300);
    try std.testing.expect(moved_kept_order > 0);
}

/// S4-T16 ruling 3: the previous source section's files read in path order
/// beside the documents pass's files. A file looked up under its own path
/// (`in_order`: the pass visits those paths ascending) moves the cursor
/// forward past smaller paths and takes an equal one, the same entry
/// `Section.find`'s binary search returns; any other lookup (a moved or
/// renamed file's previous path) and a section opened without record
/// offsets take `Section.find`.
const SourceWalk = struct {
    section: source.Section,
    next: usize = 0,
    /// `section.file(next)`, once read.
    peeked: ?source.FileEntry = null,

    fn find(walk: *SourceWalk, path: []const u8, in_order: bool) ?source.FileEntry {
        const section = walk.section;
        if (!in_order or section.record_offsets.len != section.file_count) return section.find(path);
        while (walk.next < section.file_count) {
            const entry = walk.peeked orelse section.file(walk.next);
            switch (std.mem.order(u8, entry.path, path)) {
                .lt => {},
                .eq => {
                    walk.next += 1;
                    walk.peeked = null;
                    return entry;
                },
                .gt => {
                    walk.peeked = entry;
                    return null;
                },
            }
            walk.next += 1;
            walk.peeked = null;
        }
        return null;
    }
};

/// S6-T7: whether `now` are the very records `before` were (each text the
/// same bytes of the previous documents section, in order).
fn sameChunks(now: []const hybrid.Document, before: []const hybrid.Document) bool {
    if (now.len != before.len) return false;
    for (now, before) |a, b| if (a.text.ptr != b.text.ptr or a.text.len != b.text.len) return false;
    return true;
}

/// S4-T13 ruling 4: where the previous generation's filename sections are
/// (its manifest's values), for the carried filename lexical section.
const PreviousFilename = struct {
    io: std.Io,
    dir: std.Io.Dir,
    sections: manifest.FilenameMetadata,
};

/// S6-T36 ruling 27, test builds only: the allocator the blocks this task took
/// out of the call's arena come from (the interner's table, the build's child
/// arena), so that a test can see them leak or fail. Null (and not read at all
/// outside a test build) means the page allocator.
pub var test_build_blocks_allocator: ?std.mem.Allocator = null;

/// S6-T61, test builds only: called in `buildGeneration` just before the manifest's buffer is
/// allocated (the write's highest point), so that a test can read what is still allocated in the
/// blocks at that moment. Not read at all outside a test build.
pub var test_at_manifest_bind: ?*const fn () void = null;

/// S6-T61, test builds only: how many of each of the write buffers `buildGeneration` gave back
/// (each counted where it is freed; only `pending` and `unchunked` check a length, so
/// `meta_first`, `heads` and `refs` are counted whenever their block is left).
pub var test_buffers_made = struct { pending: usize = 0, unchunked: usize = 0, meta_first: usize = 0, heads: usize = 0, refs: usize = 0 }{};

inline fn buildBlocksAllocator() std.mem.Allocator {
    if (@import("builtin").is_test) {
        if (test_build_blocks_allocator) |allocator| return allocator;
    }
    return std.heap.page_allocator;
}

fn buildGeneration(
    allocator: std.mem.Allocator,
    work: *Work,
    prev: ?engine_module.Engine,
    prev_stream: ?*lexical_segment.Stream,
    prev_meta: ?manifest.Meta,
    prev_source: ?source.Section,
    prev_profile: ?profile_section.Section,
    prev_filename: ?PreviousFilename,
    previous_docs: *const PreviousDocs,
    options: Options,
    generation: u64,
    stages: *Stages,
    scratch_files: ?*write_scratch.Scratch,
) !Built {
    // In record-path order (S4-T16 ruling 3: the previous state's order with
    // the batch's files merged in, `orderedFiles`).
    const files = try orderedFiles(allocator, work);

    var documents = std.ArrayList(hybrid.Document).empty;
    // S3-T2: positioned tokens, so the lexical section is HYBLEX02. A
    // carried document's tokens are read back from the previous section's
    // positions (a HYBLEX01 generation is re-tokenized once, which upgrades it).
    var sources = std.ArrayList(DocSource).empty;
    const previous_positional = if (prev) |engine| engine.lexical_index.positions != null else false;
    // S4-T11 ruling 2: the merge carries a previous document at most once
    // (no path in this file carries one twice: a move removes its source,
    // a rename pairs one removed file with one added file); a second carry
    // would be re-tokenized.
    var carried_once = if (previous_positional) try std.DynamicBitSetUnmanaged.initEmpty(allocator, prev.?.documents.len) else std.DynamicBitSetUnmanaged{};
    var retained = std.ArrayList(source.InputFile).empty;
    // S6-T61: the two lists `writeMetaPending` alone reads, each in an arena of its own over the
    // blocks (so that they can be given back once `meta` is made), not in the call's arena. An arena,
    // not the blocks directly: the page allocator cannot grow a block in place, so a list that grows
    // by doubling 80,000 times touched fresh pages at each doubling (S6-T61 rework 1); an arena
    // grows its last allocation in place, as the call's arena did. One arena for each list, since
    // two lists growing in turn in one arena would stop either from growing in place. Released
    // (`reset(.free_all)`) right after `meta` is made; the function-scope `defer` then ends an
    // empty arena, as `build_arena`'s does.
    const blocks = buildBlocksAllocator();
    var pending_arena = std.heap.ArenaAllocator.init(blocks);
    defer pending_arena.deinit();
    var unchunked_arena = std.heap.ArenaAllocator.init(blocks);
    defer unchunked_arena.deinit();
    var pending = std.ArrayList(manifest.PendingEntry).empty;
    var unchunked = std.ArrayList(manifest.PendingEntry).empty;
    var state_files = std.ArrayList(incremental_state.Entry).empty;
    // S6-T9: each state entry's slot in `retained` (its source record), or
    // null, for the `HYBSTA03` references.
    var state_slots = std.ArrayList(?u32).empty;
    var any_retain = false;
    for (work.roots.items) |root| if (root.entry.retain_source) {
        any_retain = true;
    };
    // S4-T16 ruling 3: the four lists sized once: a record per previous
    // record (a changed file's new chunks usually replace about as many)
    // and an entry per file. Growth past that is still allowed.
    const previous_records = if (prev) |engine| engine.documents.len else 0;
    try documents.ensureTotalCapacityPrecise(allocator, previous_records + 64);
    try sources.ensureTotalCapacityPrecise(allocator, previous_records + 64);
    if (any_retain) try retained.ensureTotalCapacityPrecise(allocator, files.len);
    try state_files.ensureTotalCapacityPrecise(allocator, files.len);
    try state_slots.ensureTotalCapacityPrecise(allocator, files.len);
    // S4-T16 ruling 3: the previous source section read in step with the
    // files (both in path order) for every file that carries its own path.
    var source_walk: ?SourceWalk = if (prev_source) |section| SourceWalk{ .section = section } else null;

    // Fresh chunks are tokenized in a scratch arena reset per chunk and their
    // tokens interned (one copy per distinct term), so the token lists the
    // lexical build needs hold slices, not a copy of every token.
    var scratch = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer scratch.deinit();
    // S6-T36: the interner's table lives in the page allocator, not in the
    // call's arena (an arena keeps every table a doubling outgrew: half of
    // the final size again), and is freed when the chunk loop ends, its last
    // reader. The one copy of each distinct term, which the lexical build
    // reads, lives in `build_arena`, over the page allocator, reset once the
    // lexical section is encoded (its last reader). The fresh documents' token
    // lists live in `token_arena` (below), released earlier.
    var interned = std.StringHashMapUnmanaged(void).empty;
    defer interned.deinit(blocks);
    var build_arena = std.heap.ArenaAllocator.init(blocks);
    defer build_arena.deinit();
    const build_allocator = build_arena.allocator();
    // S6-T51: the fresh documents' token lists, in an arena of their own over
    // the same blocks, so that the lexical build can release them when it has
    // read them (the terms' bytes, which it reads to the end, stay in
    // `build_arena`). It is passed down by argument to `buildPositionalFresh`.
    var token_arena = std.heap.ArenaAllocator.init(blocks);
    defer token_arena.deinit();
    // S6-T66: with no previous generation every chunk is fresh and nothing is
    // carried: the chunk loop makes the occurrence pass itself (c1). An update
    // takes the path below it, as before.
    // It also gives the chunker an arena of one file's lifetime (c4).
    const fresh_build = prev == null and !(@import("builtin").is_test and test_general_path_only);
    var made = ChunkTerms{};
    defer made.deinit(blocks);
    var chunk_arena = std.heap.ArenaAllocator.init(chunkArenaChild());
    defer chunk_arena.deinit();
    // S6-T28 (CAP-27, FR-49): a profile record per indexed file, retained or
    // not: computed from bytes read this run, carried from the previous
    // section when the bytes and the base name are the same, else computed
    // from the previous source section's bytes; a file with none of these
    // (not retained, not read, under a generation without the section) has
    // no record and is reported as not profiled.
    var profile_fields = std.ArrayList(u8).empty;
    var profile_records = std.ArrayList(ProfileSlot).empty;
    try profile_records.ensureTotalCapacityPrecise(allocator, files.len);
    var profile_scratch = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer profile_scratch.deinit();

    for (files) |file_pointer| {
        const file = file_pointer.*;
        // The previous file's lines and structure (the profile read them last).
        if (fresh_build) _ = chunk_arena.reset(if (@import("builtin").is_test and test_chunk_arena_child != null) .free_all else .retain_capacity);
        const root_index = work.rootIndex(file.root_id).?;
        const root = work.roots.items[root_index].entry;
        if (file.status == .pending) {
            try pending.append(pending_arena.allocator(), .{ .root_id = file.root_id, .path = file.rel, .size = file.size, .required_labels = file.labels });
            try state_files.append(allocator, .{
                .root_id = file.root_id,
                .path = file.rel,
                .hash = "",
                .size = file.size,
                .mtime_ms = file.mtime_ms,
                .status = .pending,
                .moved_from = file.moved_from orelse file.recorded_moved_from,
                .required_labels = file.labels,
            });
            try state_slots.append(allocator, null);
            continue;
        }
        const labels = try scope.packLabels(allocator, root.required_labels, file.labels);
        // A record may require at most 64 labels (the principal side is
        // bounded to 64 too, `rpc.zig`): the root's and the file's together.
        if (std.mem.count(u8, labels, "\n") + 1 > max_labels and labels.len != 0) return error.TooManyLabels;
        // Bytes to retain: read this run, or the previous source section's.
        // S4-T11 ruling 3: bytes the previous section holds for this file
        // keep their record (digest, line map, encoding) instead of being
        // hashed and scanned again: the section's own copy, or bytes read
        // this run whose SHA-256 equals the record's (a rename, an
        // unchanged file the batch named).
        var bytes: ?[]const u8 = file.fresh orelse file.read;
        var carried_record: ?source.Carried = null;
        // S6-T7: the previous `HYBSRC02` entry of these same bytes, whose
        // record, map and residual run are copied when the chunks are the
        // previous ones too (checked below, once they are appended).
        var previous_v2: ?source.FileEntry = null;
        var unread_v2 = false;
        if (file.fresh == null) if (file.prev_record) |pr| if (source_walk) |*walk| if (walk.find(pr, std.mem.eql(u8, pr, file.record))) |entry| {
            const v2 = walk.section.v2 != null;
            if (bytes) |read| {
                if (read.len == entry.text_length and std.mem.eql(u8, file.hash, &std.fmt.bytesToHex(entry.sha256, .lower))) {
                    carried_record = source.carriedRecord(entry, false) catch return error.InvalidSourceSection;
                    if (v2) previous_v2 = entry;
                }
            } else if (v2) {
                // Not read this run: the record is copied below when the
                // chunks are the previous ones, else the bytes are rebuilt
                // from the previous generation (`unread_v2`).
                carried_record = source.carriedRecord(entry, true) catch return error.InvalidSourceSection;
                previous_v2 = entry;
                unread_v2 = true;
            } else {
                bytes = entry.bytes;
                carried_record = source.carriedRecord(entry, true) catch return error.InvalidSourceSection;
            }
        };
        var source_doc_index: u32 = hybrid.no_source_doc;
        var retained_slot: ?usize = null;
        if (root.retain_source and (bytes != null or unread_v2)) {
            source_doc_index = @intCast(retained.items.len);
            retained_slot = retained.items.len;
            try retained.append(allocator, .{ .path = file.record, .bytes = bytes orelse &.{}, .carried = carried_record });
        }
        const first_document = documents.items.len;
        var chunker_id: ?[]const u8 = file.chunker;
        // S6-T28 (rework ruling Q1): the lines or Markdown structure the
        // chunker makes of fresh bytes, which the profile below takes.
        var kept = chunker.Kept{ .borrow = fresh_build };
        if (file.fresh) |content| {
            const kind = chunker.kindForPath(file.rel);
            chunker_id = kind.id();
            const spans = chunker.chunkForPathKeeping(if (fresh_build) chunk_arena.allocator() else allocator, file.rel, content, options.max_chars, options.overlap_lines, if (options.profile or fresh_build) &kept else null) catch |err| switch (err) {
                error.OutOfMemory => return error.OutOfMemory,
                else => blk: {
                    kept = .{};
                    break :blk &.{};
                },
            };
            var path_seen: []const u8 = "";
            var path_kept: []const u8 = "";
            for (spans) |made_span| {
                var span = made_span;
                if (fresh_build) {
                    // What outlives the file leaves the chunk arena: a chunk
                    // that is not the file's own bytes, and the section path.
                    const from = @intFromPtr(span.text.ptr);
                    if (from < @intFromPtr(content.ptr) or from + span.text.len > @intFromPtr(content.ptr) + content.len) span.text = try allocator.dupe(u8, span.text);
                    if (span.section_path.ptr != path_seen.ptr or span.section_path.len != path_seen.len) {
                        path_seen = span.section_path;
                        path_kept = try allocator.dupe(u8, path_seen);
                    }
                    span.section_path = path_kept;
                }
                var id_hex: [20]u8 = undefined;
                chunker.chunkId(&id_hex, file.record, span.start_line, span.end_line, span.text);
                try documents.append(allocator, .{
                    .id = try allocator.dupe(u8, &id_hex),
                    .text = span.text,
                    .vector = &.{},
                    .path = file.record,
                    .start_line = span.start_line,
                    .end_line = span.end_line,
                    .required_labels = labels,
                    .chunker_index = chunkerIndex(kind),
                    .section_depth = span.section_depth,
                    .heading_line = span.heading_line,
                    .source_doc_index = source_doc_index,
                    .section_path = span.section_path,
                });
                _ = scratch.reset(.retain_capacity);
                const raw = try indexer.tokenizePositioned(scratch.allocator(), options.analyzer, span.text);
                if (fresh_build) {
                    try made.add(blocks, build_allocator, raw);
                    continue;
                }
                const tokens = try token_arena.allocator().alloc(analysis.PositionedToken, raw.len);
                for (raw, tokens) |token, *slot| {
                    const gop = try interned.getOrPut(blocks, token.bytes);
                    if (!gop.found_existing) gop.key_ptr.* = try build_allocator.dupe(u8, token.bytes);
                    slot.* = .{ .bytes = gop.key_ptr.*, .start = token.start, .length = token.length };
                }
                try sources.append(allocator, .{ .fresh = tokens });
            }
        } else if (file.prev_record) |pr| {
            if (prev) |engine| if (previous_docs.get(pr)) |indices| {
                const rekey = !std.mem.eql(u8, pr, file.record);
                for (0..indices.len()) |k| {
                    const old_index = indices.at(k);
                    var document = engine.documents[old_index];
                    if (rekey) {
                        var id_hex: [20]u8 = undefined;
                        chunker.chunkId(&id_hex, file.record, document.start_line, document.end_line, document.text);
                        document.id = try allocator.dupe(u8, &id_hex);
                        document.path = file.record;
                    }
                    // Chunker index: re-expressed in this generation's
                    // chunker table (line-window-v1 0, md-section-v1 1).
                    const id = if (prev_meta) |m| (m.chunkerId(document.chunker_index) orelse chunker.chunker_id) else chunker.chunker_id;
                    document.chunker_index = if (std.mem.eql(u8, id, chunker.Kind.md_section.id())) 1 else 0;
                    document.required_labels = labels;
                    document.source_doc_index = source_doc_index;
                    try documents.append(allocator, document);
                    const carry = previous_positional and !carried_once.isSet(old_index);
                    if (carry) carried_once.set(old_index);
                    try sources.append(allocator, if (carry) .{ .carried = @intCast(old_index) } else .{ .fresh = try indexer.tokenizePositioned(allocator, options.analyzer, document.text) });
                }
            };
        }
        const chunks = documents.items.len - first_document;
        if (retained_slot) |slot| {
            const input = &retained.items[slot];
            input.first_chunk = @intCast(first_document);
            input.chunk_count = @intCast(chunks);
            // S6-T7: the previous record is copied only when this file's
            // chunks are exactly the previous file's (the same texts, in
            // order: their recipe would be the same).
            if (previous_v2) |entry| {
                if (sameChunks(documents.items[first_document..], entry.v2_chunks)) {
                    input.carried_v2 = source_v2.carried(prev_source.?, entry) catch return error.InvalidSourceSection;
                } else if (unread_v2) {
                    // Rebuilt and SHA-256 checked; its map is carried as it
                    // is (S4-T14: a reader checks it where it reads it).
                    input.bytes = switch (try source_v2.rebuildChecked(prev_source.?, allocator, entry)) {
                        .ok => |rebuilt| rebuilt,
                        .failed => return error.InvalidSourceSection,
                    };
                }
            }
        }
        if (chunks == 0) try unchunked.append(unchunked_arena.allocator(), .{ .root_id = file.root_id, .path = file.rel, .size = file.size, .required_labels = file.labels });
        if (options.profile) profile_slot: {
            const start = profile_fields.items.len;
            if (file.fresh == null) if (file.prev_record) |pr| if (prev_profile) |section| if (section.find(pr)) |entry| {
                if (std.mem.eql(u8, std.fs.path.basename(pr), std.fs.path.basename(file.record))) {
                    try profile_fields.appendSlice(allocator, entry.fields);
                    try profile_records.append(allocator, .{ .file = file_pointer, .start = start, .end = profile_fields.items.len });
                    break :profile_slot;
                }
            };
            var content: ?[]const u8 = file.fresh orelse bytes;
            if (content == null and unread_v2) content = switch (try source_v2.rebuildChecked(prev_source.?, profile_scratch.allocator(), previous_v2.?)) {
                .ok => |rebuilt| rebuilt,
                .failed => return error.InvalidSourceSection,
            };
            const data = content orelse break :profile_slot;
            const computed = profile.fieldsKept(profile_scratch.allocator(), file.rel, data, if (file.fresh != null) &kept else null) catch |err| switch (err) {
                error.OutOfMemory => return error.OutOfMemory,
                error.InvalidUtf8 => break :profile_slot,
            };
            try profile_section.encodeFields(&profile_fields, allocator, computed);
            try profile_records.append(allocator, .{ .file = file_pointer, .start = start, .end = profile_fields.items.len });
            _ = profile_scratch.reset(.retain_capacity);
        }
        try state_files.append(allocator, .{
            .root_id = file.root_id,
            .path = file.rel,
            .hash = file.hash,
            .size = file.size,
            .mtime_ms = file.mtime_ms,
            .status = .indexed,
            .chunker = chunker_id,
            .chunks = @intCast(chunks),
            .moved_from = file.moved_from orelse file.recorded_moved_from,
            .required_labels = file.labels,
        });
        try state_slots.append(allocator, if (retained_slot) |slot| @intCast(slot) else null);
    }

    if (@import("builtin").is_test) if (test_at_chunk_loop_end) |hook| hook();
    // The chunk loop was the interner's only reader (and, in a fresh build,
    // that of `made`'s map).
    const distinct_terms = interned.count();
    interned.deinit(blocks);
    interned = .empty;
    made.map.deinit(blocks);
    made.map = .empty;
    // S6-T49: the tokenizer's and the profile's scratch arenas (kept, with their
    // capacity, between chunks and files) have no reader after the chunk loop.
    _ = scratch.reset(.free_all);
    _ = profile_scratch.reset(.free_all);
    _ = chunk_arena.reset(.free_all);
    stages.mark("build_documents");
    const merged_lexical: Merged = if (fresh_build) built: {
        if (@import("builtin").is_test) test_fresh_builds += 1;
        break :built .{ .index = try made.finish(allocator, stages) };
    } else try buildPositionalMerged(allocator, if (prev) |engine| engine.lexical_index else null, prev_stream, sources.items, stages, scratch_files, distinct_terms, &token_arena);
    // S6-T51: the lexical build has read every token list (`merged_lexical`
    // holds none: its terms point into `build_arena`); the lists the build did
    // not release itself (the spilled merge keeps them for its fallback) go now.
    // Releasing an arena already released does nothing.
    _ = token_arena.reset(.free_all);
    stages.mark("build_lexical");
    const lexical_terms = merged_lexical.termCount();
    const lexical_postings = merged_lexical.postingCount();
    const lexical_one_byte = merged_lexical.oneByte();
    // S4-T16 ruling 4(a): one validation walk, an exact buffer, the bytes.
    // S6-T7: record v5, its file table built from the records and the
    // retained paths (a record v5 cannot code fails the publish:
    // `error.RecordNotEncodableV5`).
    const retained_paths = try allocator.alloc([]const u8, retained.items.len);
    for (retained.items, retained_paths) |input, *path| path.* = input.path;
    // S6-T38 ruling 9: into a scratch file where one can be had, and read back
    // by the publish through its mapping; else in memory as before.
    const documents_encoded: []const u8 = if (scratch_files) |held_files| spilled: {
        break :spilled segment_v5.encodeStreamed(allocator, documents.items, retained_paths, held_files) catch |err| switch (err) {
            error.ScratchUnavailable => break :spilled try segment_v5.encodeAlloc(allocator, documents.items, retained_paths),
            else => |other| return other,
        };
    } else try segment_v5.encodeAlloc(allocator, documents.items, retained_paths);
    stages.sub("encode_sections.documents");
    // S4-T12 ruling 2: one `validateIndex` (its passes timed as inner parts),
    // the sizes, an exact buffer and the bytes, in one call.
    // S6-T4: the folder writers publish `HYBLEX03` (a v2 previous
    // generation is decoded as today and its successor written as v3).
    // S6-T34 step 3: a streamed section was validated as it was written; what
    // `validateIndexMarked` would have refused is raised here, where it was.
    const lexical_encoded = switch (merged_lexical) {
        .index => |lexical_index| try lexical_segment.encodeV3AllocMarked(allocator, lexical_index, LexicalMarks{ .stages = stages }),
        .streamed => |done| if (done.refusal) |refusal| return refusal else done.encoded,
    };
    stages.sub("encode_sections.lexical");
    // The terms' bytes are read by the lexical build (the merged index's
    // `terms` point into them) and by nothing after its section is encoded:
    // `merged_lexical` is not used below. (The token lists are in `token_arena`,
    // already released after the lexical build.)
    _ = build_arena.reset(.free_all);
    const source_encoded: ?[]const u8 = if (any_retain) try source_v2.encodeMarked(allocator, retained.items, documents.items, SourceMarks{ .stages = stages }) else null;
    stages.mark("encode_sections");

    var uses_markdown = false;
    for (documents.items) |document| if (document.chunker_index == 1) {
        uses_markdown = true;
    };
    const all_chunkers = [_]manifest.ChunkerEntry{
        .{ .id = chunker.chunker_id, .max_chars = options.max_chars, .overlap_lines = options.overlap_lines },
        .{ .id = chunker.Kind.md_section.id(), .max_chars = options.max_chars, .overlap_lines = options.overlap_lines },
    };
    const meta_roots = try allocator.alloc(manifest.RootEntry, work.roots.items.len);
    const state_roots = try allocator.alloc(incremental_state.Root, work.roots.items.len);
    for (work.roots.items, meta_roots, state_roots) |root, *meta_root, *state_root| {
        meta_root.* = root.entry;
        state_root.* = .{
            .root_id = root.entry.root_id,
            .label = root.entry.label,
            .kind = root.entry.kind,
            .required_labels = root.entry.required_labels,
            .retain_source = root.entry.retain_source,
            .origin = root.entry.origin,
        };
    }
    var skipped_records = std.ArrayList([]const u8).empty;
    var skipped_it = work.skipped.iterator();
    while (skipped_it.next()) |entry| try skipped_records.append(allocator, entry.key_ptr.*);
    std.mem.sort([]const u8, skipped_records.items, {}, lessThanString);
    const skipped_list = try allocator.alloc(manifest.PendingEntry, skipped_records.items.len);
    for (skipped_records.items, skipped_list) |record, *entry| entry.* = work.skipped.get(record).?;
    const profile_inputs = try allocator.alloc(profile_section.Input, profile_records.items.len);
    for (profile_records.items, profile_inputs) |slot, *input| input.* = .{
        .path = slot.file.record,
        .modified_ms = slot.file.mtime_ms,
        .fields = profile_fields.items[slot.start..slot.end],
    };
    // S6-T52 E2: `profile_inputs` copied the paths and times out of the file table, its last reader.
    work.releaseTables();
    const profile_encoded: ?[]const u8 = if (options.profile) try profile_section.encode(allocator, profile_inputs) else null;
    const profile_file = try std.fmt.allocPrint(allocator, "profile-{d}.hybprf", .{generation});
    stages.mark("profile_encode");
    // S6-T61: the meta made without the profile is read once, by `withProfileMeta`, which copies
    // it; it is in the blocks and given back when this block is left (not at the function's end),
    // on success and on error alike.
    const meta = if (profile_encoded) |bytes| with_profile: {
        // In an arena over the blocks (grown in place, as the call's arena did; see the lists
        // above), ended when this block is left, on success and on error alike.
        var first_arena = std.heap.ArenaAllocator.init(blocks);
        defer {
            first_arena.deinit();
            if (@import("builtin").is_test) test_buffers_made.meta_first += 1;
        }
        // Sized before the writer starts (S6-T62 ruling 3): one node large enough for the text,
        // made and freed at once, so that the writer grows in place instead of moving the text to
        // each new node. An estimate only: a longer text grows the arena as before.
        var estimate: usize = 4 * 1024;
        for ([_][]const manifest.PendingEntry{ pending.items, unchunked.items, skipped_list }) |list| {
            for (list) |entry| estimate += entry.path.len + entry.root_id.len + 96;
        }
        const room = try first_arena.allocator().alloc(u8, estimate);
        first_arena.allocator().free(room);
        const first = try manifest.writeMetaPending(
            first_arena.allocator(),
            all_chunkers[0..if (uses_markdown) 2 else 1],
            meta_roots,
            pending.items,
            unchunked.items,
            skipped_list,
            if (source_encoded != null) source_v2.version else 0,
            options.readable,
        );
        break :with_profile try manifest.withProfileMeta(allocator, first, .{
            .file = profile_file,
            .bytes = bytes.len,
            .checksum = profile_section.sectionChecksum(bytes).?,
        });
    } else try manifest.writeMetaPending(
        allocator,
        all_chunkers[0..if (uses_markdown) 2 else 1],
        meta_roots,
        pending.items,
        unchunked.items,
        skipped_list,
        if (source_encoded != null) source_v2.version else 0,
        options.readable,
    );
    // S6-T61: `writeMetaPending` was the lists' only reader (the entries' strings are not theirs).
    if (@import("builtin").is_test) {
        if (pending.items.len != 0) test_buffers_made.pending += 1;
        if (unchunked.items.len != 0) test_buffers_made.unchunked += 1;
    }
    _ = pending_arena.reset(.free_all);
    pending = .empty;
    _ = unchunked_arena.reset(.free_all);
    unchunked = .empty;
    // The exact mutation state is immutable generation data, not a mutable
    // post-publication cache: it preserves own labels, mtimes and hashes even
    // for files whose source bytes are not retained. S4-T2 R3: it is its own
    // section, `state-N.hybstate`, bound by the manifest (flag bit 4) and
    // read only by the next writer, not copied into `meta` where every open
    // would read it.
    // The "meta" stage now also times the release of the two list arenas above.
    stages.mark("meta");
    // S4-T4 ruling 3: the binary form. S6-T9: `HYBSTA03`, each retained
    // file's record referring to its record in the source section just
    // encoded (`stateRefs` reads each record's digest and length back).
    // S6-T61: the references (and the heads they are made from) are in the blocks and given back
    // when the state section is encoded, their last reader; so is the section's payload.
    const state_encoded = state_section: {
        const state_refs: []const ?incremental_state.SourceRef = if (source_encoded) |bytes| try stateRefs(blocks, bytes, retained.items, state_slots.items) else &.{};
        defer if (source_encoded != null) {
            blocks.free(state_refs);
            if (@import("builtin").is_test) test_buffers_made.refs += 1;
        };
        break :state_section try incremental_state.encodeSectionRefsScratch(allocator, blocks, .{ .generation = generation, .analyzer_id = options.analyzer.label(), .roots = state_roots, .files = state_files.items }, state_refs);
    };
    stages.mark("state_encode");
    const documents_file = try std.fmt.allocPrint(allocator, "documents-{d}.hybseg", .{generation});
    const lexical_file = try std.fmt.allocPrint(allocator, "lexical-{d}.hyblex", .{generation});
    const source_file = if (source_encoded != null) try std.fmt.allocPrint(allocator, "source-{d}.hybsrc", .{generation}) else "";
    // `manifest.createV2` without re-reading the sections: the encoders just
    // wrote each checksum into its header, and `publication.publishWithSource`
    // validates every one against the bytes before anything is linked.
    var metadata = manifest.Manifest{
        .format_version = manifest.version_v2,
        .generation = generation,
        .document_count = documents.items.len,
        .vector_dimensions = 0,
        .term_count = lexical_terms,
        .posting_count = lexical_postings,
        .documents_bytes = documents_encoded.len,
        .documents_checksum = storedChecksum(documents_encoded, segment_v5.header_length),
        .lexical_bytes = lexical_encoded.len,
        .lexical_checksum = lexicalStoredChecksum(lexical_encoded),
        // S6-T7: manifest v2.4, record v5 documents and `HYBSRC02`.
        .text_once = true,
        .has_positions = true,
        // S4-T1: record v4 documents (and `HYBLEX02`, `HYBSRC01`) carry
        // XXH3-64 checksums (`checksum.zig`, manifest v2.1).
        .xxh3_sections = true,
        // S6-T4: manifest v2.3, the lexical sections are `HYBLEX03`.
        .lexical_v3 = true,
        // S6-T8: manifest v2.5, the content section is `HYBLEX04` (section
        // 5 at one byte per token) whenever it carries positions.
        .lexical_v4 = lexical_one_byte,
        .analyzer_id = options.analyzer.label(),
        .embedding_model_id = "none",
        .documents_file = documents_file,
        .lexical_file = lexical_file,
        .source_file = source_file,
        .source_bytes = if (source_encoded) |bytes| bytes.len else 0,
        .source_checksum = if (source_encoded) |bytes| storedChecksum(bytes, source.header_length) else 0,
        .meta = meta,
    };
    const filename_data: ?@import("filename_field.zig").Built = if (options.filename_index orelse false) try buildFilenames(allocator, documents.items, prev, prev_filename, options.analyzer.label(), stages) else null;
    stages.mark("filename_build");
    // S4-T2 R4: the writer checks the filename sections here, after the build
    // and before the publish, not at every reader's open. S4-T4 ruling 4: by
    // decoding them and comparing with the catalog and index they were built
    // from (`validateBuilt`), not by re-tokenizing every name again.
    if (filename_data) |f| try @import("filename_field.zig").validateBuilt(allocator, documents.items, f);
    stages.mark("filename_validate");
    if (filename_data) |f| metadata = try manifest.withFilename(metadata, try std.fmt.allocPrint(allocator, "filenames-{d}.hybseg", .{generation}), try std.fmt.allocPrint(allocator, "filename-lexical-{d}.hyblex", .{generation}), f.catalog, f.lexical);
    const state_file = try std.fmt.allocPrint(allocator, "state-{d}.hybstate", .{generation});
    metadata = try manifest.withState(metadata, state_file, state_encoded);
    if (@import("builtin").is_test) if (test_at_manifest_bind) |hook| hook();
    const manifest_buffer = try allocator.alloc(u8, try manifest.encodedLength(metadata));
    const manifest_encoded = try manifest.encode(metadata, manifest_buffer);
    stages.mark("manifest_bind");
    return .{
        .catalog = if (filename_data) |f| f.catalog else null,
        .filename_lexical = if (filename_data) |f| f.lexical else null,
        .state = state_encoded,
        .state_file = state_file,
        .manifest = manifest_encoded,
        .documents = documents_encoded,
        .lexical = lexical_encoded,
        .source = source_encoded,
        .profile = profile_encoded,
        .state_roots = state_roots,
        .state_files = try state_files.toOwnedSlice(allocator),
        .document_count = documents.items.len,
        .term_count = lexical_terms,
        .posting_count = lexical_postings,
    };
}

/// S6-T9: for each state entry, its record in the encoded `HYBSRC02`
/// section `source_encoded` (built from `retained`, in its order): ordinal,
/// table path, SHA-256 and text length, read back from the bytes; null for
/// an entry with no record. `incremental_state.refers` decides which are
/// stored as references. S6-T61: `allocator` is the blocks; the caller gives the result back.
fn stateRefs(allocator: std.mem.Allocator, source_encoded: []const u8, retained: []const source.InputFile, slots: []const ?u32) ![]const ?incremental_state.SourceRef {
    const records_bytes: usize = @intCast(std.mem.readInt(u64, source_encoded[16..24], .little));
    const records = source_encoded[source.header_length..][0..records_bytes];
    const heads = try allocator.alloc(source_v2.Head, retained.len);
    defer {
        allocator.free(heads);
        if (@import("builtin").is_test) test_buffers_made.heads += 1;
    }
    var at: usize = 0;
    for (retained, heads) |input, *head| {
        const parsed = source_v2.parseRecord(records, at, input.chunk_count) catch return error.InvalidSourceSection;
        head.* = .{ .sha256 = parsed.sha256, .length = parsed.length };
        at = parsed.end;
    }
    if (at != records.len) return error.InvalidSourceSection;
    const refs = try allocator.alloc(?incremental_state.SourceRef, slots.len);
    errdefer allocator.free(refs);
    for (slots, refs) |slot, *ref| ref.* = if (slot) |s| .{ .ordinal = s, .path = retained[s].path, .sha256 = heads[s].sha256, .length = heads[s].length } else null;
    return refs;
}

// ------------------------------------------------------------------ report ---

/// The section 6 report as JSON (paths as `{root_id, path}` objects).
pub fn writeReportJson(json: *std.json.Stringify, report: Report) !void {
    try json.beginObject();
    try json.objectField("generation");
    try json.write(report.generation);
    try json.objectField("analyzer_id");
    try json.write(report.analyzer_id);
    inline for (.{ "added", "changed", "removed", "moved", "pending", "unchanged" }) |name| {
        try json.objectField(name);
        try json.write(@field(report, name));
    }
    try json.objectField("too_large");
    try json.write(report.too_large_paths.len);
    try json.objectField("too_large_paths");
    try json.write(report.too_large_paths);
    try json.objectField("unreadable");
    try json.write(report.unreadable_paths.len);
    try json.objectField("unreadable_paths");
    try json.write(report.unreadable_paths);
    try json.objectField("rejected");
    try json.write(report.rejected);
    try json.objectField("conflicts");
    try json.write(report.conflicts);
    try json.objectField("ambiguous_moves");
    try json.write(report.ambiguous_moves);
    try json.objectField("roots_removed");
    try json.write(report.roots_removed);
    try json.objectField("budget_exhausted");
    try json.write(report.budget_exhausted_paths.len);
    try json.objectField("budget_exhausted_paths");
    try json.write(report.budget_exhausted_paths);
    try json.objectField("bytes_read");
    try json.write(report.bytes_read);
    try json.objectField("ms");
    try json.write(report.ms);
    try json.objectField("documents");
    try json.write(report.documents);
    try json.objectField("terms");
    try json.write(report.terms);
    try json.objectField("postings");
    try json.write(report.postings);
    if (report.recovered) |value| {
        try json.objectField("recovered");
        try json.write(value);
    }
    // S6-T56 (CAP-28, contracts 2.12.0): present, and false, only when the update kept its
    // generation; absent from every report of an update that published.
    if (report.kept) {
        try json.objectField("published");
        try json.write(false);
    }
    try json.endObject();
}

fn labelSetsEqual(a: []const []const u8, b: []const []const u8) bool {
    return a.len == b.len and scope.holdsAll(a, b);
}
