//! S6-T64: an open from a folder decodes and checksums `MANIFEST` once. It decodes the bytes read,
//! copies them into its block and moves the decoded value onto the copy (`manifest.rebind`); the
//! read buffer is freed before the open returns. Tests of ruling 3 of `docs/tasks/S6-T64.md`.
const std = @import("std");
const apply = @import("core").apply;
const chunker = @import("core").chunker;
const hybrid = @import("core").hybrid;
const incremental_state = @import("core").incremental_state;
const lexical_segment = @import("core").lexical_segment;
const manifest = @import("core").manifest;
const postings = @import("core").postings;
const publication = @import("core").publication;
const segment = @import("core").segment;
const service_module = @import("operations").service;
const snapshot_open = @import("core").snapshot_open;
const state_section = @import("core").state_section;

const io = std.testing.io;

fn b64(a: std.mem.Allocator, text: []const u8) ![]const u8 {
    const out = try a.alloc(u8, std.base64.standard.Encoder.calcSize(text.len));
    return std.base64.standard.Encoder.encode(out, text);
}

fn add(a: std.mem.Allocator, path: []const u8, text: []const u8) ![]const u8 {
    return std.fmt.allocPrint(a, "{{\"op\":\"add\",\"root_id\":\"home\",\"path\":\"{s}\",\"mtime_ms\":1700000000000,\"content_base64\":\"{s}\"}}", .{ path, try b64(a, text) });
}

const roots = "\"roots\":[{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\"}]";

/// A folder written by an update: two read files and `waiting` pending entries, with the file-name,
/// state, profile and source bindings. `generations` updates are made, so that the older numbers
/// are retained (`keep_generations` 4).
fn buildFolder(a: std.mem.Allocator, dir: std.Io.Dir, waiting: usize, generations: usize) !void {
    try buildFolderWith(a, dir, waiting, generations, true);
}

/// `buildFolder` with the file-name sections asked for or not.
fn buildFolderWith(a: std.mem.Allocator, dir: std.Io.Dir, waiting: usize, generations: usize, filename_index: bool) !void {
    var changes: std.ArrayList(u8) = .empty;
    try changes.appendSlice(a, try add(a, "week.md", "# Week\n\nThe tide table for the harbour walk.\n\n## Friday\n\nBring the blue folder.\n"));
    try changes.append(a, ',');
    try changes.appendSlice(a, try add(a, "list.txt", "flour\neggs\nthe blue folder\n"));
    for (0..waiting) |i| try changes.print(a, ",{{\"op\":\"pending\",\"root_id\":\"home\",\"path\":\"waiting/a-rather-long-invented-name-for-entry-{d:0>4}.pdf\",\"size\":1000,\"mtime_ms\":1700000000000}}", .{i});
    const request = try std.fmt.allocPrint(a, "{{{s},\"changes\":[{s}]}}", .{ roots, changes.items });
    for (0..generations) |n| {
        const next = if (n == 0) request else try std.fmt.allocPrint(a, "{{\"changes\":[{s}]}}", .{try add(a, try std.fmt.allocPrint(a, "more-{d}.md", .{n}), "harbour lantern more\n")});
        switch (try apply.applyChanges(a, io, dir, next, .{ .filename_index = filename_index, .keep_generations = 4 })) {
            .ok => {},
            .failed => |failure| {
                std.debug.print("unexpected refusal: {s}\n", .{failure.message});
                return error.TestUnexpectedResult;
            },
        }
    }
}

fn readManifestBytes(a: std.mem.Allocator, dir: std.Io.Dir) ![]u8 {
    return dir.readFileAlloc(io, publication.current_manifest_file, a, .unlimited);
}

// --- the re-bind against the type -----------------------------------------------------------

/// Every slice field of the manifest's types, by its path: the walk below marks those it saw
/// non-empty, and the test fails for a field that no form fills.
fn slicePaths(comptime T: type, comptime prefix: []const u8) []const []const u8 {
    comptime {
        var out: []const []const u8 = &.{};
        for (@typeInfo(T).@"struct".fields) |field| {
            const path = prefix ++ field.name;
            const Inner = switch (@typeInfo(field.type)) {
                .optional => |o| o.child,
                else => field.type,
            };
            if (Inner == []const u8) {
                out = out ++ &[_][]const u8{path};
            } else if (@typeInfo(Inner) == .@"struct") {
                out = out ++ slicePaths(Inner, path ++ ".");
            }
        }
        return out;
    }
}

const slice_paths = slicePaths(manifest.Manifest, "");

fn inside(slice: []const u8, bytes: []const u8) bool {
    const start = @intFromPtr(slice.ptr);
    const base = @intFromPtr(bytes.ptr);
    return start >= base and start + slice.len <= base + bytes.len;
}

fn walk(comptime T: type, comptime prefix: []const u8, decoded: T, moved: T, from: []const u8, to: []const u8, seen: *[slice_paths.len]bool) !void {
    inline for (@typeInfo(T).@"struct".fields) |field| {
        const path = prefix ++ field.name;
        const a = @field(decoded, field.name);
        const b = @field(moved, field.name);
        const Inner = switch (@typeInfo(field.type)) {
            .optional => |o| o.child,
            else => field.type,
        };
        if (field.type == []const u8) {
            if (a.len == 0) {
                try std.testing.expectEqual(@as(usize, 0), b.len);
            } else {
                if (!inside(a, from) or !inside(b, to)) {
                    std.debug.print("{s}: decoded inside {}, moved inside the copy {}\n", .{ path, inside(a, from), inside(b, to) });
                    return error.TestUnexpectedResult;
                }
                try std.testing.expectEqual(@intFromPtr(a.ptr) - @intFromPtr(from.ptr), @intFromPtr(b.ptr) - @intFromPtr(to.ptr));
                try std.testing.expectEqual(a.len, b.len);
                try std.testing.expectEqualStrings(a, b);
                inline for (slice_paths, 0..) |known, index| if (comptime std.mem.eql(u8, known, path)) {
                    seen[index] = true;
                };
            }
        } else if (@typeInfo(Inner) == .@"struct") {
            if (@typeInfo(field.type) == .optional) {
                try std.testing.expectEqual(a == null, b == null);
                if (a != null) try walk(Inner, path ++ ".", a.?, b.?, from, to, seen);
            } else try walk(Inner, path ++ ".", a, b, from, to, seen);
        } else switch (@typeInfo(Inner)) {
            .int, .bool => try std.testing.expectEqual(a, b),
            else => @compileError("manifest field " ++ path ++ " is of a kind this walk does not know: say how the re-bind treats it"),
        }
    }
}

fn checkForm(a: std.mem.Allocator, bytes: []const u8, seen: *[slice_paths.len]bool) !void {
    const from = try a.dupe(u8, bytes);
    const decoded = try manifest.decode(from);
    const to = try a.dupe(u8, from);
    const moved = manifest.rebind(decoded, from, to);
    try walk(manifest.Manifest, "", decoded, moved, from, to, seen);
}

/// A v1 manifest and a v2 manifest with no binding, over a one-document index.
fn directForms(a: std.mem.Allocator) ![2][]const u8 {
    const documents = try a.alloc(hybrid.Document, 1);
    documents[0] = .{ .id = "one", .text = "harbour lantern" };
    const documents_encoded = try segment.encode(documents, try a.alloc(u8, 4096));
    const index = try postings.build(documents, try a.alloc(postings.TermEntry, 16), try a.alloc(postings.Posting, 16), try a.alloc(u32, 1), try a.alloc(usize, 16));
    const lexical_encoded = try lexical_segment.encode(index, try a.alloc(u8, 4096));
    const v1 = try manifest.create(1, "analyzer-v2", "none", "documents-1.hybseg", "lexical-1.hyblex", documents_encoded, lexical_encoded);
    const v2 = try manifest.createV2(1, "analyzer-v2", "none", "documents-1.hybseg", "lexical-1.hyblex", "", "{\"manifest_meta\":2}", documents_encoded, lexical_encoded, null);
    return .{ try manifest.encode(v1, try a.alloc(u8, 4096)), try manifest.encode(v2, try a.alloc(u8, 4096)) };
}

test "S6-T64: the re-bind moves every field of a decoded manifest that points into its bytes, and no other" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var seen: [slice_paths.len]bool = @splat(false);
    for (try directForms(a)) |bytes| try checkForm(a, bytes, &seen);
    // A folder with every binding, with `meta` (waiting entries, the profile key).
    var full = std.testing.tmpDir(.{ .iterate = true });
    defer full.cleanup();
    try buildFolder(a, full.dir, 3, 1);
    const full_bytes = try readManifestBytes(a, full.dir);
    const full_decoded = try manifest.decode(full_bytes);
    try std.testing.expect(full_decoded.filename != null and full_decoded.state != null and full_decoded.hasSource());
    try std.testing.expect((try manifest.profileBinding(a, full_decoded.meta)) != null);
    try checkForm(a, full_bytes, &seen);
    // An empty index.
    var empty = std.testing.tmpDir(.{ .iterate = true });
    defer empty.cleanup();
    switch (try apply.applyChanges(a, io, empty.dir, "{" ++ roots ++ ",\"changes\":[]}", .{ .filename_index = true })) {
        .ok => {},
        .failed => return error.TestUnexpectedResult,
    }
    const empty_bytes = try readManifestBytes(a, empty.dir);
    try std.testing.expectEqual(@as(usize, 0), (try manifest.decode(empty_bytes)).document_count);
    try checkForm(a, empty_bytes, &seen);
    for (slice_paths, seen) |path, was| if (!was) {
        std.debug.print("no form fills {s}\n", .{path});
        return error.TestUnexpectedResult;
    };
}

// --- an open after its read buffer is gone --------------------------------------------------

/// Gives blocks from an arena and never takes one back: a freed block is filled with 0xAA and no
/// address is given out again, so a value that still points into it reads 0xAA.
const Poisoned = struct {
    arena: std.heap.ArenaAllocator,
    freed_lengths: [64]usize = @splat(0),
    frees: usize = 0,

    fn allocator(self: *Poisoned) std.mem.Allocator {
        return .{ .ptr = self, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }
    fn alloc(ctx: *anyopaque, len: usize, alignment: std.mem.Alignment, ret_addr: usize) ?[*]u8 {
        const self: *Poisoned = @ptrCast(@alignCast(ctx));
        return self.arena.allocator().rawAlloc(len, alignment, ret_addr);
    }
    fn resize(_: *anyopaque, _: []u8, _: std.mem.Alignment, _: usize, _: usize) bool {
        return false;
    }
    fn remap(_: *anyopaque, _: []u8, _: std.mem.Alignment, _: usize, _: usize) ?[*]u8 {
        return null;
    }
    fn free(ctx: *anyopaque, memory: []u8, _: std.mem.Alignment, _: usize) void {
        const self: *Poisoned = @ptrCast(@alignCast(ctx));
        @memset(memory, 0xAA);
        if (self.frees < self.freed_lengths.len) self.freed_lengths[self.frees] = memory.len;
        self.frees += 1;
    }
    fn freedOnce(self: Poisoned, len: usize) bool {
        for (self.freed_lengths[0..@min(self.frees, self.freed_lengths.len)]) |freed| if (freed == len) return true;
        return false;
    }
};

/// A content query, a `find` (where the generation retains its source) and a file-name query (where
/// it has file-name sections) through `opened`, as text.
fn answers(a: std.mem.Allocator, opened: snapshot_open.Scoped, has_source: bool, has_names: bool) ![]const u8 {
    var text: std.ArrayList(u8) = .empty;
    const scoped = service_module.ScopedService{ .service = .{ .engine = opened.engine, .folder = opened.folder } };
    const hits = try scoped.searchKnowledge(a, "harbour folder", &.{}, .{ .retrieval_mode = .lexical }, .{}, try a.alloc(hybrid.Result, 4), try a.alloc(@import("core").engine.Evidence, 4), null);
    try std.testing.expect(hits.len > 0);
    for (hits) |hit| try text.print(a, "{s}|{d}|{s}\n", .{ hit.chunk_id, hit.lexical_score, hit.content });
    if (has_source) {
        const found = (try scoped.find(a, .{ .query = "blue folder", .mode = .phrase }, .{})).ok;
        try std.testing.expect(found.hits.len > 0);
        for (found.hits) |hit| try text.print(a, "{s}|{d}|{s}\n", .{ hit.chunk_id, hit.score, hit.snippet });
    }
    if (has_names) {
        const named = try opened.engine.queryFields(a, "week", .filename, .{ .retrieval_mode = .lexical, .top_k = 5 });
        try std.testing.expect(named.len > 0);
        for (named) |hit| try text.print(a, "{d}|{d}\n", .{ hit.document_index, hit.fused_score });
    }
    return text.items;
}

test "S6-T64: an engine opened from a folder answers as before with its read buffer freed and poisoned" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try buildFolder(a, tmp.dir, 3, 1);
    const bytes = try readManifestBytes(a, tmp.dir);
    const disk = try manifest.decode(bytes);

    // The control: the sections in memory, which this change does not touch.
    const sections = snapshot_open.Sections{
        .manifest = bytes,
        .documents = try tmp.dir.readFileAlloc(io, disk.documents_file, a, .unlimited),
        .lexical = try tmp.dir.readFileAlloc(io, disk.lexical_file, a, .unlimited),
        .source = try tmp.dir.readFileAlloc(io, disk.source_file, a, .unlimited),
        .catalog = try tmp.dir.readFileAlloc(io, disk.filename.?.catalog_file, a, .unlimited),
        .filename_lexical = try tmp.dir.readFileAlloc(io, disk.filename.?.lexical_file, a, .unlimited),
    };
    const control = try snapshot_open.openScopedDetached(a, io, sections);
    const expected = try answers(a, control, true, true);
    snapshot_open.close(control.engine, control.folder);

    var poisoned = Poisoned{ .arena = std.heap.ArenaAllocator.init(std.testing.allocator) };
    defer poisoned.arena.deinit();
    const opened = try snapshot_open.openScopedWith(.{ .blocks = poisoned.allocator(), .arena = a }, io, tmp.dir);
    defer snapshot_open.close(opened.engine, opened.folder);
    // The read buffer, of the file's size, is gone before the open returns.
    try std.testing.expect(poisoned.freedOnce(bytes.len));
    try std.testing.expectEqualStrings(expected, try answers(a, opened, true, true));
    // The manifest's own fields, read back from what the handle kept.
    const kept = opened.folder.loads.filename_manifest.?;
    try std.testing.expectEqualStrings(disk.analyzer_id, opened.engine.analyzer_id);
    try std.testing.expectEqualStrings(disk.embedding_model_id, opened.engine.embedding_model_id);
    try std.testing.expectEqualStrings(disk.filename.?.policy_id, opened.engine.filename_policy_id);
    inline for (.{ "analyzer_id", "embedding_model_id", "documents_file", "lexical_file", "source_file", "meta" }) |name|
        try std.testing.expectEqualStrings(@field(disk, name), @field(kept, name));
    try std.testing.expectEqualStrings(disk.filename.?.catalog_file, kept.filename.?.catalog_file);
    try std.testing.expectEqualStrings(disk.filename.?.lexical_file, kept.filename.?.lexical_file);
    try std.testing.expectEqualStrings(disk.filename.?.policy_id, kept.filename.?.policy_id);
    try std.testing.expectEqualStrings(disk.state.?.file, kept.state.?.file);
    // The one-shot open, every allocation of it from the same poisoning allocator.
    var once = Poisoned{ .arena = std.heap.ArenaAllocator.init(std.testing.allocator) };
    defer once.arena.deinit();
    const eager = try snapshot_open.open(once.allocator(), io, tmp.dir);
    try std.testing.expect(once.freedOnce(bytes.len));
    try std.testing.expectEqualStrings(disk.analyzer_id, eager.analyzer_id);
    try std.testing.expectEqualStrings(disk.filename.?.policy_id, eager.filename_policy_id);
    try std.testing.expectEqualStrings("home", eager.roots[0].root_id);
    const eager_named = try eager.queryFields(a, "week", .filename, .{ .retrieval_mode = .lexical, .top_k = 5 });
    try std.testing.expect(eager_named.len > 0);
}

var loaded_manifest: ?[]const u8 = null;
var loaded_calls: usize = 0;

fn noteLoaded(snapshot: publication.LoadedSnapshot) void {
    loaded_calls += 1;
    loaded_manifest = snapshot.manifest_encoded;
}

test "S6-T65 (S6-T64 T3): the loaded snapshot's manifest bytes are the file's after the open returns, with freed memory poisoned" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try buildFolder(a, tmp.dir, 3, 1);
    const bytes = try readManifestBytes(a, tmp.dir);

    loaded_manifest = null;
    loaded_calls = 0;
    snapshot_open.test_loaded_snapshot = noteLoaded;
    defer snapshot_open.test_loaded_snapshot = null;
    var poisoned = Poisoned{ .arena = std.heap.ArenaAllocator.init(std.testing.allocator) };
    defer poisoned.arena.deinit();
    const opened = try snapshot_open.openScopedWith(.{ .blocks = poisoned.allocator(), .arena = a }, io, tmp.dir);
    defer snapshot_open.close(opened.engine, opened.folder);
    try std.testing.expectEqual(@as(usize, 1), loaded_calls);
    try std.testing.expect(poisoned.freedOnce(bytes.len));
    try std.testing.expectEqualSlices(u8, bytes, loaded_manifest.?);
}

// --- the older forms of a folder (S6-T67 b) -------------------------------------------------

const OlderForm = enum {
    /// A version 1 manifest over a documents and a lexical section.
    v1,
    /// A version 2 folder without file-name sections.
    v2_without_names,
    /// A state section as writers before v2.6 left it.
    state_v2,
    /// A state section as 0.3.0 left it: the JSON one, bound by the manifest.
    state_v1,
};

fn publishV1(a: std.mem.Allocator, dir: std.Io.Dir) !void {
    const documents = try a.alloc(hybrid.Document, 2);
    documents[0] = .{ .id = "one", .text = "harbour lantern folder", .path = "old/one.md", .start_line = 1, .end_line = 1 };
    documents[1] = .{ .id = "two", .text = "the blue folder for the harbour", .path = "old/two.md", .start_line = 1, .end_line = 1 };
    const documents_encoded = try segment.encode(documents, try a.alloc(u8, 4096));
    const index = try postings.build(documents, try a.alloc(postings.TermEntry, 32), try a.alloc(postings.Posting, 32), try a.alloc(u32, 2), try a.alloc(usize, 32));
    const lexical_encoded = try lexical_segment.encode(index, try a.alloc(u8, 4096));
    const v1 = try manifest.create(1, "analyzer-v2", "none", "documents-1.hybseg", "lexical-1.hyblex", documents_encoded, lexical_encoded);
    try publication.publish(dir, io, try manifest.encode(v1, try a.alloc(u8, 4096)), documents_encoded, lexical_encoded);
}

/// The folder's state section rewritten in an older form (`state_v2` or `state_v1`) and bound again.
fn olderState(a: std.mem.Allocator, dir: std.Io.Dir, form: OlderForm) !void {
    const metadata = try manifest.decode(try readManifestBytes(a, dir));
    const state = (try incremental_state.loadBound(a, io, dir)).?;
    const section = if (form == .state_v2)
        try incremental_state.encodeSection(a, state)
    else
        try state_section.encode(a, try incremental_state.encode(a, state));
    try std.testing.expectEqualStrings(if (form == .state_v2) "HYBSTA02" else "HYBSTA01", section[0..8]);
    try dir.writeFile(io, .{ .sub_path = metadata.state.?.file, .data = section });
    const rebound = try manifest.withState(metadata, metadata.state.?.file, section);
    const buffer = try a.alloc(u8, try manifest.encodedLength(rebound));
    try publication.writeAtomicFile(dir, io, publication.current_manifest_file, try manifest.encode(rebound, buffer), true);
}

test "S6-T67 b: an engine opened from a folder of each older form answers as before with its read buffer freed and poisoned" {
    for (std.enums.values(OlderForm)) |form| {
        errdefer std.debug.print("form {s}\n", .{@tagName(form)});
        var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
        defer arena_state.deinit();
        const a = arena_state.allocator();
        var tmp = std.testing.tmpDir(.{ .iterate = true });
        defer tmp.cleanup();
        switch (form) {
            .v1 => try publishV1(a, tmp.dir),
            .v2_without_names => try buildFolderWith(a, tmp.dir, 3, 1, false),
            .state_v2, .state_v1 => {
                try buildFolder(a, tmp.dir, 3, 1);
                try olderState(a, tmp.dir, form);
            },
        }
        const bytes = try readManifestBytes(a, tmp.dir);
        const disk = try manifest.decode(bytes);
        // The form is the one asked for.
        try std.testing.expectEqual(if (form == .v1) manifest.version else manifest.version_v2, disk.format_version);
        try std.testing.expectEqual(form != .v1, disk.state != null);
        try std.testing.expectEqual(form == .state_v2 or form == .state_v1, disk.filename != null);
        try std.testing.expect(!disk.state_v3 or form == .v2_without_names);

        const control = try snapshot_open.openScopedDetached(a, io, .{
            .manifest = bytes,
            .documents = try tmp.dir.readFileAlloc(io, disk.documents_file, a, .unlimited),
            .lexical = try tmp.dir.readFileAlloc(io, disk.lexical_file, a, .unlimited),
            .source = if (disk.hasSource()) try tmp.dir.readFileAlloc(io, disk.source_file, a, .unlimited) else null,
            .catalog = if (disk.filename) |f| try tmp.dir.readFileAlloc(io, f.catalog_file, a, .unlimited) else null,
            .filename_lexical = if (disk.filename) |f| try tmp.dir.readFileAlloc(io, f.lexical_file, a, .unlimited) else null,
        });
        const expected = try answers(a, control, disk.hasSource(), disk.filename != null);
        snapshot_open.close(control.engine, control.folder);

        var poisoned = Poisoned{ .arena = std.heap.ArenaAllocator.init(std.testing.allocator) };
        defer poisoned.arena.deinit();
        const opened = try snapshot_open.openScopedWith(.{ .blocks = poisoned.allocator(), .arena = a }, io, tmp.dir);
        defer snapshot_open.close(opened.engine, opened.folder);
        try std.testing.expect(poisoned.freedOnce(bytes.len));
        try std.testing.expectEqualStrings(disk.analyzer_id, opened.engine.analyzer_id);
        try std.testing.expectEqualStrings(disk.embedding_model_id, opened.engine.embedding_model_id);
        try std.testing.expectEqualStrings(expected, try answers(a, opened, disk.hasSource(), disk.filename != null));
        if (disk.filename) |f| {
            try std.testing.expectEqualStrings(f.policy_id, opened.engine.filename_policy_id);
            const kept = opened.folder.loads.filename_manifest.?;
            inline for (.{ "analyzer_id", "embedding_model_id", "documents_file", "lexical_file", "source_file", "meta" }) |name|
                try std.testing.expectEqualStrings(@field(disk, name), @field(kept, name));
            try std.testing.expectEqualStrings(f.catalog_file, kept.filename.?.catalog_file);
            try std.testing.expectEqualStrings(f.lexical_file, kept.filename.?.lexical_file);
            try std.testing.expectEqualStrings(disk.state.?.file, kept.state.?.file);
        }
        // The one-shot open, every allocation of it from the same poisoning allocator.
        var once = Poisoned{ .arena = std.heap.ArenaAllocator.init(std.testing.allocator) };
        defer once.arena.deinit();
        const eager = try snapshot_open.open(once.allocator(), io, tmp.dir);
        try std.testing.expect(once.freedOnce(bytes.len));
        try std.testing.expectEqualStrings(disk.analyzer_id, eager.analyzer_id);
        try std.testing.expectEqualStrings(disk.embedding_model_id, eager.embedding_model_id);
        if (disk.filename) |f| try std.testing.expectEqualStrings(f.policy_id, eager.filename_policy_id);
    }
}

// --- how often MANIFEST is decoded ----------------------------------------------------------

fn decodes() usize {
    return manifest.test_decodes.load(.monotonic);
}

test "S6-T64: one open from a folder decodes MANIFEST once; the opens over memory and of the source are as before" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try buildFolder(a, tmp.dir, 0, 1);
    var before = decodes();
    const scoped = try snapshot_open.openScoped(a, io, tmp.dir);
    try std.testing.expectEqual(before + 1, decodes());
    snapshot_open.close(scoped.engine, scoped.folder);
    before = decodes();
    _ = try snapshot_open.open(a, io, tmp.dir);
    try std.testing.expectEqual(before + 1, decodes());
    before = decodes();
    _ = try snapshot_open.openSource(a, io, tmp.dir);
    try std.testing.expectEqual(before + 1, decodes());
    // Over sections in memory (not this task's): two, as before.
    const bytes = try readManifestBytes(a, tmp.dir);
    const disk = try manifest.decode(bytes);
    before = decodes();
    _ = try snapshot_open.openDetached(a, io, .{
        .manifest = bytes,
        .documents = try tmp.dir.readFileAlloc(io, disk.documents_file, a, .unlimited),
        .lexical = try tmp.dir.readFileAlloc(io, disk.lexical_file, a, .unlimited),
        .catalog = try tmp.dir.readFileAlloc(io, disk.filename.?.catalog_file, a, .unlimited),
        .filename_lexical = try tmp.dir.readFileAlloc(io, disk.filename.?.lexical_file, a, .unlimited),
    });
    try std.testing.expectEqual(before + 2, decodes());
}

// --- damaged files --------------------------------------------------------------------------

/// S6-T60's validation's damaged files of `MANIFEST`, and the errors the open before this change
/// gave for them (measured at main `00dccf89`).
const Damage = enum { flip0, flip10, flip24, flip_middle, flip_5000_from_end, flip_last, cut_one, cut_half, one_longer, empty, older_generation };

fn damaged(a: std.mem.Allocator, good: []const u8, older: []const u8, damage: Damage) ![]const u8 {
    const flip = struct {
        fn at(all: std.mem.Allocator, bytes: []const u8, offset: usize) ![]const u8 {
            const out = try all.dupe(u8, bytes);
            out[offset] ^= 0x01;
            return out;
        }
    }.at;
    return switch (damage) {
        .flip0 => flip(a, good, 0),
        .flip10 => flip(a, good, 10),
        .flip24 => flip(a, good, 24),
        .flip_middle => flip(a, good, good.len / 2),
        .flip_5000_from_end => flip(a, good, good.len - 5000),
        .flip_last => flip(a, good, good.len - 1),
        .cut_one => good[0 .. good.len - 1],
        .cut_half => good[0 .. good.len / 2],
        .one_longer => std.mem.concat(a, u8, &.{ good, "x" }),
        .empty => "",
        .older_generation => older,
    };
}

test "S6-T64: a damaged MANIFEST is refused by an open and by an update with the errors of before" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try buildFolder(a, tmp.dir, 120, 1);
    const older = try readManifestBytes(a, tmp.dir);
    switch (try apply.applyChanges(a, io, tmp.dir, try std.fmt.allocPrint(a, "{{\"changes\":[{s}]}}", .{try add(a, "later.md", "harbour later\n")}), .{ .filename_index = true, .keep_generations = 4 })) {
        .ok => {},
        .failed => return error.TestUnexpectedResult,
    }
    const good = try readManifestBytes(a, tmp.dir);
    try std.testing.expect(good.len > 5000);
    const expected = [_]?anyerror{
        error.BadMagic, // flip0
        error.ChecksumMismatch, // flip10, a flag bit
        error.ChecksumMismatch, // flip24
        error.ChecksumMismatch,
        error.ChecksumMismatch,
        error.ChecksumMismatch,
        error.Truncated, // cut_one
        error.Truncated,
        error.TrailingData, // one_longer
        error.Truncated, // empty
        null, // older_generation: its files are retained, it opens as that generation
    };
    for (std.enums.values(Damage), expected) |damage, want| {
        errdefer std.debug.print("damage {s}\n", .{@tagName(damage)});
        try tmp.dir.writeFile(io, .{ .sub_path = "MANIFEST", .data = try damaged(a, good, older, damage) });
        if (want) |err| {
            try std.testing.expectError(err, snapshot_open.openScoped(a, io, tmp.dir));
            try std.testing.expectError(err, snapshot_open.open(a, io, tmp.dir));
            try std.testing.expectError(err, apply.applyChanges(a, io, tmp.dir, "{\"changes\":[]}", .{ .filename_index = true }));
        } else {
            const opened = try snapshot_open.openScoped(a, io, tmp.dir);
            try std.testing.expectEqual(@as(u64, 1), opened.engine.generation);
            snapshot_open.close(opened.engine, opened.folder);
        }
    }
}
