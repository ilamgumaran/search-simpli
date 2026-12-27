//! S6-T28 (CAP-27): `profile` and `folder_profile` through the operations layer (`ScopedService`,
//! `ops.profileOf`, `ops.folderProfile`) over real indexes, and the stored section (`profile-N.hybprf`):
//!
//! - ruling P4: a file hidden by its root's or its own labels answers exactly as an absent one, on both
//!   operations: the hidden caller's answers are byte-identical to the answers over an index built
//!   without the hidden files; a `path_prefix` narrows which files are summed, never N and df;
//! - a visible pending file answers `profile: null` with `not_profiled`; a root that keeps no bytes has a
//!   stored record with `content_hash` null; exact copies count in `same_as` and `copies`;
//! - ruling P2 / FR-49: an update carries an unchanged file's record, makes a changed one's again, and a
//!   move to another file name makes it again; two builds of the same request write the same section;
//!   older sections are pruned with their generation; an index without the section (or with a damaged
//!   one) answers from the source section with `modified_ms` null, and a file without a source record is
//!   then `not_profiled`;
//! - ruling P12 / FR-50: `mtime_ms` given to apply is the record's `modified_ms`; a walk's index is the
//!   writer before's (the committed fixtures) but for the state's modification times, the manifest's
//!   `profile` key and the state binding, and the profile section;
//! - rework 2, ruling T3: sections damaged from a fixed seed, their own checksum and the manifest's binding
//!   mended, never abort `profile`, `folder_profile` or `apply`; a section the reader refuses answers as an
//!   index without one, with the warning `profile_section_unusable`;
//! - rework 2, ruling T5: `apply` takes every 64-bit `mtime_ms` (the least and the greatest too).
//!
//! All content is invented.
const std = @import("std");
const apply = @import("core").apply;
const snapshot_open = @import("core").snapshot_open;
const ops = @import("operations").ops;
const service_module = @import("operations").service;
const hybrid = @import("core").hybrid;
const engine_module = @import("core").engine;
const incremental_state = @import("core").incremental_state;
const manifest = @import("core").manifest;
const compat = @import("compat_98c4a2b_test.zig");
const direct = @import("direct_search_test.zig");

const checksum = @import("core").checksum;
const profile_section = @import("core").profile_section;
const io = std.testing.io;
const testing = std.testing;

fn b64(a: std.mem.Allocator, text: []const u8) ![]const u8 {
    const out = try a.alloc(u8, std.base64.standard.Encoder.calcSize(text.len));
    _ = std.base64.standard.Encoder.encode(out, text);
    return out;
}

const z_text = "# Harbour plan\n\nThe kettle and the lantern on 2026-03-14.\nPay 12.50 GBP.\n";
const notes_text = "orchard ladder\norchard pebble meadow\nmeadow copper 2025-11-02\n";
const secret_text = "# Secret\n\nThe orchard key is under the copper pebble.\n";
const vault_text = "# Vault plans\n\nlantern lantern harbour\n";
const bare_text = "kept nowhere: copper kettle\n";

/// `b-open` (retained) with `z.md`, its copy `copy/z.md`, `a/notes.txt`, a pending `later.txt` and
/// (with `hidden`) `secret.txt` needing the label `adults`; `c-bare` keeps no bytes; with `hidden`, the
/// root `a-vault` needs `adults`.
fn indexRoots(a: std.mem.Allocator, out: std.Io.Dir, hidden: bool, options: apply.Options) !void {
    const roots = if (hidden)
        \\{"root_id":"b-open","kind":"host"},{"root_id":"a-vault","kind":"host","required_labels":["adults"]},{"root_id":"c-bare","kind":"host","retain_source":false}
    else
        \\{"root_id":"b-open","kind":"host"},{"root_id":"c-bare","kind":"host","retain_source":false}
    ;
    const extra = if (hidden) try std.fmt.allocPrint(a,
        \\,{{"op":"add","root_id":"b-open","path":"secret.txt","content_base64":"{s}","required_labels":["adults"]}},{{"op":"add","root_id":"a-vault","path":"plans.md","content_base64":"{s}"}}
    , .{ try b64(a, secret_text), try b64(a, vault_text) }) else "";
    const request = try std.fmt.allocPrint(a,
        \\{{"roots":[{s}],"changes":[
        \\{{"op":"add","root_id":"b-open","path":"z.md","content_base64":"{s}","mtime_ms":1790000000123}},
        \\{{"op":"add","root_id":"b-open","path":"copy/z.md","content_base64":"{s}"}},
        \\{{"op":"add","root_id":"b-open","path":"a/notes.txt","content_base64":"{s}"}},
        \\{{"op":"pending","root_id":"b-open","path":"later.txt","size":10}},
        \\{{"op":"add","root_id":"c-bare","path":"bare.txt","content_base64":"{s}"}}{s}
        \\]}}
    , .{ roots, try b64(a, z_text), try b64(a, z_text), try b64(a, notes_text), try b64(a, bare_text), extra });
    switch (try apply.applyChanges(a, io, out, request, options)) {
        .ok => {},
        .failed => |failure| {
            std.debug.print("apply refused: {s}\n", .{failure.message});
            return error.TestUnexpectedResult;
        },
    }
}

fn openService(a: std.mem.Allocator, dir: std.Io.Dir) !service_module.Service {
    const opened = try snapshot_open.openScoped(a, io, dir);
    return .{ .engine = opened.engine, .folder = opened.folder };
}

/// The operation's text, or `refused <code>: <message>`.
fn answer(a: std.mem.Allocator, service: service_module.Service, comptime operation: anytype, request: []const u8, caller: ops.Caller) ![]const u8 {
    return switch (try operation(a, service, (try ops.parseObject(a, request)).ok, caller)) {
        .ok => |text| text,
        .failed => |failure| try std.fmt.allocPrint(a, "refused {s}: {s}", .{ @tagName(failure.code), failure.message }),
    };
}

fn parsed(a: std.mem.Allocator, text: []const u8) !std.json.Value {
    return std.json.parseFromSliceLeaky(std.json.Value, a, text, .{});
}

fn record(a: std.mem.Allocator, service: service_module.Service, request: []const u8) !std.json.Value {
    return (try parsed(a, try answer(a, service, ops.profileOf, request, .{}))).object.get("profile").?;
}

test "S6-T28 P4: a hidden file answers as an absent one on profile and folder_profile; a prefix narrows the files, not N and df" {
    var arena_state = std.heap.ArenaAllocator.init(testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var with_hidden = testing.tmpDir(.{ .iterate = true });
    defer with_hidden.cleanup();
    var without = testing.tmpDir(.{ .iterate = true });
    defer without.cleanup();
    try indexRoots(a, with_hidden.dir, true, .{});
    try indexRoots(a, without.dir, false, .{});
    const hidden = try openService(a, with_hidden.dir);
    const absent = try openService(a, without.dir);

    for ([_][]const u8{
        "{\"root_id\":\"b-open\",\"path\":\"z.md\"}",
        "{\"root_id\":\"b-open\",\"path\":\"a/notes.txt\"}",
        "{\"root_id\":\"b-open\",\"path\":\"secret.txt\"}",
        "{\"root_id\":\"a-vault\",\"path\":\"plans.md\"}",
        "{\"root_id\":\"b-open\",\"path\":\"later.txt\"}",
        "{\"root_id\":\"c-bare\",\"path\":\"bare.txt\"}",
        "{\"root_id\":\"b-open\",\"path\":\"z.md\",\"roots\":[\"b-open\"]}",
    }) |request| {
        try testing.expectEqualStrings(try answer(a, absent, ops.profileOf, request, .{}), try answer(a, hidden, ops.profileOf, request, .{}));
    }
    for ([_][]const u8{ "{}", "{\"path_prefix\":\"a/\"}", "{\"roots\":[\"a-vault\"]}", "{\"path_prefix\":\"secret\"}" }) |request| {
        try testing.expectEqualStrings(try answer(a, absent, ops.folderProfile, request, .{}), try answer(a, hidden, ops.folderProfile, request, .{}));
    }
    try testing.expectEqualStrings("refused not_found: not indexed or not retained: b-open/secret.txt", try answer(a, hidden, ops.profileOf, "{\"root_id\":\"b-open\",\"path\":\"secret.txt\"}", .{}));

    // The labelled caller sees them, and the scope's N and df change with it.
    const adult: ops.Caller = .{ .labels = &.{"adults"} };
    const secret = (try parsed(a, try answer(a, hidden, ops.profileOf, "{\"root_id\":\"b-open\",\"path\":\"secret.txt\"}", adult))).object.get("profile").?;
    try testing.expectEqualStrings("# Secret", secret.object.get("title").?.string);
    const everything = try parsed(a, try answer(a, hidden, ops.folderProfile, "{}", adult));
    try testing.expectEqual(@as(i64, 6), everything.object.get("files").?.integer);

    // A prefix narrows the files summed; N and df stay the scope's, so a one-file folder's terms begin
    // with that file's terms in the same order.
    const notes = (try record(a, absent, "{\"root_id\":\"b-open\",\"path\":\"a/notes.txt\"}")).object.get("terms").?.array.items;
    const folder = (try parsed(a, try answer(a, absent, ops.folderProfile, "{\"path_prefix\":\"a/\"}", .{}))).object;
    try testing.expectEqual(@as(i64, 1), folder.get("files").?.integer);
    const folder_terms = folder.get("terms").?.array.items;
    try testing.expect(notes.len > 0 and folder_terms.len >= notes.len);
    for (notes, folder_terms[0..notes.len]) |x, y| try testing.expectEqualStrings(x.string, y.string);
}

test "S6-T28 FR-47/48: pending is not_profiled, copies count, a root without bytes has no hash, mtime_ms is modified_ms" {
    var arena_state = std.heap.ArenaAllocator.init(testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try indexRoots(a, tmp.dir, true, .{});
    const service = try openService(a, tmp.dir);

    const later = try parsed(a, try answer(a, service, ops.profileOf, "{\"root_id\":\"b-open\",\"path\":\"later.txt\"}", .{}));
    try testing.expect(later.object.get("profile").? == .null);
    try testing.expectEqualStrings("not_profiled", later.object.get("warnings").?.array.items[0].object.get("code").?.string);

    const z = (try record(a, service, "{\"root_id\":\"b-open\",\"path\":\"z.md\"}")).object;
    try testing.expectEqualStrings("markdown", z.get("kind").?.string);
    try testing.expectEqualStrings("Harbour plan", z.get("title").?.string);
    try testing.expectEqual(@as(i64, 1790000000123), z.get("modified_ms").?.integer);
    try testing.expectEqual(@as(i64, 1), z.get("same_as").?.integer);
    try testing.expectEqual(@as(usize, 64), z.get("content_hash").?.string.len);
    const copy = (try record(a, service, "{\"root_id\":\"b-open\",\"path\":\"copy/z.md\"}")).object;
    try testing.expect(copy.get("modified_ms").? == .null);
    try testing.expectEqual(@as(i64, 1), copy.get("same_as").?.integer);
    try testing.expectEqualStrings(z.get("content_hash").?.string, copy.get("content_hash").?.string);

    const bare = (try record(a, service, "{\"root_id\":\"c-bare\",\"path\":\"bare.txt\"}")).object;
    try testing.expectEqualStrings("prose", bare.get("kind").?.string);
    try testing.expect(bare.get("content_hash").? == .null);
    try testing.expectEqual(@as(i64, 0), bare.get("same_as").?.integer);

    const folder = (try parsed(a, try answer(a, service, ops.folderProfile, "{}", .{}))).object;
    try testing.expectEqual(@as(i64, 4), folder.get("files").?.integer);
    try testing.expectEqual(@as(i64, 1), folder.get("not_profiled").?.integer);
    try testing.expectEqualStrings("not_profiled", folder.get("warnings").?.array.items[0].object.get("code").?.string);
    try testing.expectEqual(@as(i64, 2), folder.get("copies").?.object.get("files").?.integer);
    try testing.expectEqual(@as(i64, 1), folder.get("copies").?.object.get("groups").?.integer);
    try testing.expectEqualStrings("2025-11-02", folder.get("dates").?.object.get("earliest").?.string);
    try testing.expectEqualStrings("2026-03-14", folder.get("dates").?.object.get("latest").?.string);
    const folders = folder.get("folders").?.array.items;
    try testing.expectEqual(@as(usize, 4), folders.len); // b-open: "", a, copy; c-bare: ""
    try testing.expectEqualStrings("", folders[0].object.get("folder").?.string);
    try testing.expectEqualStrings("a", folders[1].object.get("folder").?.string);

    for ([_][2][]const u8{
        .{ "{\"root_id\":\"b-open\",\"path\":\"z.md\",\"bogus\":1}", "refused invalid_argument: unknown field \"bogus\"" },
        .{ "{\"root_id\":\"b-open\"}", "refused invalid_argument: path is required" },
    }) |case| try testing.expectEqualStrings(case[1], try answer(a, service, ops.profileOf, case[0], .{}));
    try testing.expectEqualStrings("refused invalid_argument: unknown field \"path\"", try answer(a, service, ops.folderProfile, "{\"path\":\"x\"}", .{}));
}

fn sectionBytes(a: std.mem.Allocator, dir: std.Io.Dir, name: []const u8) ![]u8 {
    const stat = try dir.statFile(io, name, .{});
    const buffer = try a.alloc(u8, @intCast(stat.size));
    return dir.readFile(io, name, buffer);
}

fn countNamed(dir: std.Io.Dir, prefix: []const u8) !usize {
    var n: usize = 0;
    var it = dir.iterate();
    while (try it.next(io)) |entry| {
        if (std.mem.startsWith(u8, entry.name, prefix)) n += 1;
    }
    return n;
}

fn applyOk(a: std.mem.Allocator, dir: std.Io.Dir, request: []const u8) !void {
    switch (try apply.applyChanges(a, io, dir, request, .{})) {
        .ok => {},
        .failed => |failure| {
            std.debug.print("apply refused: {s}\n", .{failure.message});
            return error.TestUnexpectedResult;
        },
    }
}

test "S6-T28 FR-49: updates carry, remake and drop records; two builds write the same section; old sections are pruned" {
    var arena_state = std.heap.ArenaAllocator.init(testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var first = testing.tmpDir(.{ .iterate = true });
    defer first.cleanup();
    var second = testing.tmpDir(.{ .iterate = true });
    defer second.cleanup();
    try indexRoots(a, first.dir, true, .{});
    try indexRoots(a, second.dir, true, .{});
    try testing.expectEqualSlices(u8, try sectionBytes(a, first.dir, "profile-1.hybprf"), try sectionBytes(a, second.dir, "profile-1.hybprf"));

    // Generation 2: z.md changes (three lines now), notes.txt moves to a .csv name (its kind reads the name),
    // copy/z.md moves keeping its name, bare.txt is untouched; a new mtime for z.md.
    try applyOk(a, first.dir, try std.fmt.allocPrint(a,
        \\{{"changes":[
        \\{{"op":"change","root_id":"b-open","path":"z.md","content_base64":"{s}","mtime_ms":1790000009999}},
        \\{{"op":"move","root_id":"b-open","moved_from":"a/notes.txt","path":"a/notes.csv"}},
        \\{{"op":"move","root_id":"b-open","moved_from":"copy/z.md","path":"old/z.md"}},
        \\{{"op":"remove","root_id":"a-vault","path":"plans.md"}}
        \\]}}
    , .{try b64(a, "- one\n- two\n- three\n")}));
    const service = try openService(a, first.dir);
    const z = (try record(a, service, "{\"root_id\":\"b-open\",\"path\":\"z.md\"}")).object;
    try testing.expectEqualStrings("markdown", z.get("kind").?.string);
    try testing.expectEqual(@as(i64, 3), z.get("lines").?.integer);
    try testing.expectEqual(@as(i64, 1790000009999), z.get("modified_ms").?.integer);
    try testing.expectEqual(@as(i64, 0), z.get("same_as").?.integer);
    const moved = (try record(a, service, "{\"root_id\":\"b-open\",\"path\":\"old/z.md\"}")).object;
    try testing.expectEqualStrings("markdown", moved.get("kind").?.string);
    try testing.expectEqualStrings("Harbour plan", moved.get("title").?.string);
    const renamed = (try record(a, service, "{\"root_id\":\"b-open\",\"path\":\"a/notes.csv\"}")).object;
    try testing.expectEqualStrings("a/notes.csv", renamed.get("path").?.string);
    try testing.expect(renamed.get("lines").?.integer == 3);
    const bare = (try record(a, service, "{\"root_id\":\"c-bare\",\"path\":\"bare.txt\"}")).object;
    try testing.expectEqualStrings("prose", bare.get("kind").?.string);
    try testing.expectEqualStrings("refused not_found: not indexed or not retained: a-vault/plans.md", try answer(a, service, ops.profileOf, "{\"root_id\":\"a-vault\",\"path\":\"plans.md\"}", .{ .labels = &.{"adults"} }));

    // The same records as a fresh build of generation 2's files would give, apart from what an update
    // keeps by design (modified_ms carried for unchanged files).
    var fresh = testing.tmpDir(.{ .iterate = true });
    defer fresh.cleanup();
    try applyOk(a, fresh.dir, try std.fmt.allocPrint(a,
        \\{{"roots":[{{"root_id":"b-open","kind":"host"}}],"changes":[{{"op":"add","root_id":"b-open","path":"a/notes.csv","content_base64":"{s}"}}]}}
    , .{try b64(a, notes_text)}));
    const fresh_record = try record(a, try openService(a, fresh.dir), "{\"root_id\":\"b-open\",\"path\":\"a/notes.csv\"}");
    try testing.expectEqualStrings(fresh_record.object.get("kind").?.string, renamed.get("kind").?.string);
    try testing.expectEqual(fresh_record.object.get("table").? == .null, renamed.get("table").? == .null);

    // Each published generation keeps its section beside its source section; pruned with it.
    try applyOk(a, first.dir, "{\"changes\":[{\"op\":\"remove\",\"root_id\":\"b-open\",\"path\":\"old/z.md\"}]}");
    try applyOk(a, first.dir, "{\"changes\":[{\"op\":\"remove\",\"root_id\":\"b-open\",\"path\":\"a/notes.csv\"}]}");
    try testing.expectEqual(try countNamed(first.dir, "state-"), try countNamed(first.dir, "profile-"));
    try testing.expectEqual(try countNamed(first.dir, "lexical-"), try countNamed(first.dir, "profile-"));
}

test "S6-T28 FR-49: an index without the section, or with a damaged one, answers from the source section" {
    var arena_state = std.heap.ArenaAllocator.init(testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var stored = testing.tmpDir(.{ .iterate = true });
    defer stored.cleanup();
    var none = testing.tmpDir(.{ .iterate = true });
    defer none.cleanup();
    try indexRoots(a, stored.dir, true, .{});
    try indexRoots(a, none.dir, true, .{ .profile = false });
    try testing.expectEqual(@as(usize, 0), try countNamed(none.dir, "profile-"));
    const with = try openService(a, stored.dir);
    const without = try openService(a, none.dir);

    // Every field but modified_ms is the same; a root that keeps no bytes is then not profiled.
    var z_with = try record(a, with, "{\"root_id\":\"b-open\",\"path\":\"z.md\"}");
    var z_without = try record(a, without, "{\"root_id\":\"b-open\",\"path\":\"z.md\"}");
    try testing.expect(z_without.object.get("modified_ms").? == .null);
    _ = z_without.object.orderedRemove("modified_ms");
    _ = z_with.object.orderedRemove("modified_ms");
    try testing.expectEqualStrings(try std.json.Stringify.valueAlloc(a, z_with, .{}), try std.json.Stringify.valueAlloc(a, z_without, .{}));
    const bare = try parsed(a, try answer(a, without, ops.profileOf, "{\"root_id\":\"c-bare\",\"path\":\"bare.txt\"}", .{}));
    try testing.expect(bare.object.get("profile").? == .null);
    try testing.expectEqualStrings("not_profiled", bare.object.get("warnings").?.array.items[0].object.get("code").?.string);
    const folder = (try parsed(a, try answer(a, without, ops.folderProfile, "{}", .{}))).object;
    try testing.expectEqual(@as(i64, 3), folder.get("files").?.integer);
    try testing.expectEqual(@as(i64, 2), folder.get("not_profiled").?.integer);

    // A damaged section (one byte changed) is not used: the answer is the source section's.
    const bytes = try sectionBytes(a, stored.dir, "profile-1.hybprf");
    bytes[bytes.len - 1] ^= 0x5a;
    try stored.dir.writeFile(io, .{ .sub_path = "profile-1.hybprf", .data = bytes });
    const damaged = try openService(a, stored.dir);
    const z_damaged = try record(a, damaged, "{\"root_id\":\"b-open\",\"path\":\"z.md\"}");
    try testing.expect(z_damaged.object.get("modified_ms").? == .null);
    try testing.expectEqualStrings("ChecksumMismatch", damaged.folder.?.profileError().?);
}

test "S6-T28 P12: a walk's index is the writer before CAP-27's but for the state's modification times, the manifest and the profile section" {
    var arena_state = std.heap.ArenaAllocator.init(testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    var before = try compat.freshIndex(a, tmp, "before");
    defer before.close(io);
    var now = try compat.freshIndexWith(a, tmp, "now", .{ .filename_index = true });
    defer now.close(io);
    for ([_][]const u8{ "documents-1.hybseg", "lexical-1.hyblex", "source-1.hybsrc", "filenames-1.hybseg", "filename-lexical-1.hyblex" }) |name| {
        try testing.expectEqualSlices(u8, try sectionBytes(a, before, name), try sectionBytes(a, now, name));
    }
    // The state: every walked file has its modification time; without them, the same state.
    const old_state = (try incremental_state.loadBound(a, io, before)).?;
    const new_state = (try incremental_state.loadBound(a, io, now)).?;
    try testing.expectEqual(old_state.files.len, new_state.files.len);
    const cleared = try a.alloc(incremental_state.Entry, new_state.files.len);
    for (new_state.files, old_state.files, cleared) |entry, old, *copy| {
        try testing.expect(entry.mtime_ms != null and old.mtime_ms == null);
        copy.* = entry;
        copy.mtime_ms = null;
    }
    var without = new_state;
    without.files = cleared;
    try testing.expectEqualSlices(u8, try incremental_state.encodeSection(a, old_state), try incremental_state.encodeSection(a, without));
    try testing.expect(!std.mem.eql(u8, try sectionBytes(a, before, "state-1.hybstate"), try sectionBytes(a, now, "state-1.hybstate")));
    // The manifest: the meta's last key binds the profile section; the rest of the meta is the same.
    const old_manifest = try manifest.decode(try sectionBytes(a, before, "MANIFEST"));
    const new_manifest = try manifest.decode(try direct.withoutProfileKey(a, try sectionBytes(a, now, "MANIFEST")));
    try testing.expectEqualStrings(old_manifest.meta, new_manifest.meta);
    try testing.expectEqual(@as(usize, 0), try countNamed(before, "profile-"));
    try testing.expectEqual(@as(usize, 1), try countNamed(now, "profile-"));
}

/// `bytes` with its own header's checksum made again (when it has a header),
/// and the directory's manifest binding them (`profile-1.hybprf`, their
/// length and that checksum).
fn mendAndBind(a: std.mem.Allocator, dir: std.Io.Dir, original_manifest: []const u8, bytes: []u8, mend_length: bool) !void {
    if (bytes.len >= profile_section.header_len) {
        if (mend_length) std.mem.writeInt(u64, bytes[16..24], bytes.len - profile_section.header_len, .little);
        const flags = std.mem.readInt(u16, bytes[10..12], .little);
        std.mem.writeInt(u64, bytes[24..32], checksum.compute(checksum.kindOfFlags(flags), bytes[0..24], bytes[profile_section.header_len..]), .little);
    }
    var value = try manifest.decode(try direct.withoutProfileKey(a, original_manifest));
    value.meta = try manifest.withProfileMeta(a, value.meta, .{
        .file = "profile-1.hybprf",
        .bytes = bytes.len,
        .checksum = profile_section.sectionChecksum(bytes) orelse 0,
    });
    try dir.writeFile(io, .{ .sub_path = "MANIFEST", .data = try manifest.encode(value, try a.alloc(u8, try manifest.encodedLength(value))) });
    try dir.writeFile(io, .{ .sub_path = "profile-1.hybprf", .data = bytes });
}

/// `text` without the warning `code` (which must be there), re-serialised.
fn withoutWarning(a: std.mem.Allocator, text: []const u8, code: []const u8) ![]const u8 {
    var value = try parsed(a, text);
    const warnings = &value.object.getPtr("warnings").?.array;
    for (warnings.items, 0..) |warning, k| {
        if (std.mem.eql(u8, warning.object.get("code").?.string, code)) {
            _ = warnings.orderedRemove(k);
            return std.json.Stringify.valueAlloc(a, value, .{});
        }
    }
    std.debug.print("no warning {s} in {s}\n", .{ code, text });
    return error.TestUnexpectedResult;
}

fn reserialised(a: std.mem.Allocator, text: []const u8) ![]const u8 {
    return std.json.Stringify.valueAlloc(a, try parsed(a, text), .{});
}

test "S6-T28 rework 2 T3: damaged sections with mended checksums never abort profile, folder_profile or apply" {
    var arena_state = std.heap.ArenaAllocator.init(testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var none = testing.tmpDir(.{ .iterate = true });
    defer none.cleanup();
    try indexRoots(a, none.dir, true, .{ .profile = false });
    const without = try openService(a, none.dir);
    const requests = [_][]const u8{
        "{\"root_id\":\"b-open\",\"path\":\"z.md\"}",       "{\"root_id\":\"b-open\",\"path\":\"copy/z.md\"}",
        "{\"root_id\":\"b-open\",\"path\":\"a/notes.txt\"}", "{\"root_id\":\"c-bare\",\"path\":\"bare.txt\"}",
        "{\"root_id\":\"b-open\",\"path\":\"later.txt\"}",
    };
    var expected: [requests.len][]const u8 = undefined;
    for (requests, 0..) |request, k| expected[k] = try reserialised(a, try answer(a, without, ops.profileOf, request, .{}));
    const expected_folder = try reserialised(a, try answer(a, without, ops.folderProfile, "{}", .{}));

    var prng = std.Random.DefaultPrng.init(20261201);
    const random = prng.random();
    var refused: usize = 0;
    var accepted: usize = 0;
    for (0..60) |round| {
        var round_arena = std.heap.ArenaAllocator.init(testing.allocator);
        defer round_arena.deinit();
        const r = round_arena.allocator();
        var stored = testing.tmpDir(.{ .iterate = true });
        defer stored.cleanup();
        try indexRoots(r, stored.dir, true, .{});
        const original_manifest = try sectionBytes(r, stored.dir, "MANIFEST");
        const original = try sectionBytes(r, stored.dir, "profile-1.hybprf");
        const body = profile_section.header_len;
        var bytes: []u8 = try r.dupe(u8, original);
        var mend_length = false;
        switch (round % 6) {
            // One to three bytes of the records flipped.
            0 => for (0..random.intRangeAtMost(usize, 1, 3)) |_| {
                bytes[random.intRangeLessThan(usize, body, bytes.len)] ^= @as(u8, 1) << random.int(u3);
            },
            // One byte of the records set to any value.
            1 => bytes[random.intRangeLessThan(usize, body, bytes.len)] = random.int(u8),
            // Cut anywhere, the header too (shorter than 32 bytes included).
            2 => {
                bytes = bytes[0..random.intRangeLessThan(usize, 0, bytes.len)];
                mend_length = true;
            },
            // The header's version, flags, count or length changed.
            3 => bytes[random.intRangeLessThan(usize, 8, 24)] ^= @as(u8, 1) << random.int(u3),
            // Bytes added at the end, the length mended.
            4 => {
                const extra = try r.alloc(u8, random.intRangeAtMost(usize, 1, 8));
                random.bytes(extra);
                bytes = try std.mem.concat(r, u8, &.{ bytes, extra });
                mend_length = true;
            },
            // A varint's continuation bit set, or a count byte made large.
            else => bytes[random.intRangeLessThan(usize, body, bytes.len)] |= 0x80,
        }
        try mendAndBind(r, stored.dir, original_manifest, bytes, mend_length);
        const service = try openService(r, stored.dir);
        const folder_answer = try answer(r, service, ops.folderProfile, "{}", .{});
        var answers: [requests.len][]const u8 = undefined;
        for (requests, 0..) |request, k| answers[k] = try answer(r, service, ops.profileOf, request, .{});
        if (service.folder.?.profileError() != null) {
            refused += 1;
            try testing.expectEqualStrings(expected_folder, try withoutWarning(r, folder_answer, "profile_section_unusable"));
            for (answers, 0..) |text, k| try testing.expectEqualStrings(expected[k], try withoutWarning(r, text, "profile_section_unusable"));
        } else {
            // A change that leaves every field in range: still answers.
            accepted += 1;
            _ = try parsed(r, folder_answer);
            for (answers) |text| _ = try parsed(r, text);
        }
        // An update over the damaged section: no abort, and the next generation's section is sound.
        try applyOk(r, stored.dir, try std.fmt.allocPrint(r,
            \\{{"changes":[{{"op":"change","root_id":"b-open","path":"a/notes.txt","content_base64":"{s}","mtime_ms":{d}}}]}}
        , .{ try b64(r, notes_text ++ "orchard lantern\n"), random.int(i64) }));
        const next = try openService(r, stored.dir);
        try testing.expect(next.folder.?.profileError() == null);
        _ = try parsed(r, try answer(r, next, ops.folderProfile, "{}", .{}));
    }
    try testing.expect(refused >= 40);
    std.debug.print("S6-T28 rework 2 T3: 60 damaged sections, {d} refused (answered as without one), {d} still in range\n", .{ refused, accepted });
}

/// The directory's section re-encoded without the record of `drop`, bound with every checksum mended.
fn dropRecord(a: std.mem.Allocator, dir: std.Io.Dir, drop: []const u8) !void {
    const original_manifest = try sectionBytes(a, dir, "MANIFEST");
    const section = try profile_section.open(a, try sectionBytes(a, dir, "profile-1.hybprf"));
    var inputs = std.ArrayList(profile_section.Input).empty;
    var dropped = false;
    for (section.entries) |entry| {
        if (std.mem.eql(u8, entry.path, drop)) {
            dropped = true;
            continue;
        }
        try inputs.append(a, .{ .path = entry.path, .modified_ms = entry.modified_ms, .fields = entry.fields });
    }
    try testing.expect(dropped);
    try mendAndBind(a, dir, original_manifest, try profile_section.encode(a, inputs.items), false);
}

test "S6-T28 rework 3 V2, V3: a missing record makes the whole section unusable, for every caller" {
    var arena_state = std.heap.ArenaAllocator.init(testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var none = testing.tmpDir(.{ .iterate = true });
    defer none.cleanup();
    try indexRoots(a, none.dir, true, .{ .profile = false });
    const without = try openService(a, none.dir);
    const z = "{\"root_id\":\"b-open\",\"path\":\"z.md\"}";
    const expected_z = try reserialised(a, try answer(a, without, ops.profileOf, z, .{}));
    const expected_folder = try reserialised(a, try answer(a, without, ops.folderProfile, "{}", .{}));

    // The writer's own section: no warning.
    var whole = testing.tmpDir(.{ .iterate = true });
    defer whole.cleanup();
    try indexRoots(a, whole.dir, true, .{});
    const sound = try openService(a, whole.dir);
    try testing.expect(std.mem.indexOf(u8, try answer(a, sound, ops.folderProfile, "{}", .{}), "profile_section_unusable") == null);
    try testing.expect(sound.folder.?.profileError() == null);

    // A retained file's record dropped: the section is judged unusable once, as a whole; every answer is the
    // answer without a section, with the warning.
    var missing = testing.tmpDir(.{ .iterate = true });
    defer missing.cleanup();
    try indexRoots(a, missing.dir, true, .{});
    try dropRecord(a, missing.dir, "b-open/z.md");
    const service = try openService(a, missing.dir);
    try testing.expectEqualStrings(expected_z, try withoutWarning(a, try answer(a, service, ops.profileOf, z, .{}), "profile_section_unusable"));
    try testing.expectEqualStrings(expected_folder, try withoutWarning(a, try answer(a, service, ops.folderProfile, "{}", .{}), "profile_section_unusable"));
    try testing.expectEqualStrings("MissingRecord", service.folder.?.profileError().?);

    // V3: the record of a file the caller cannot see (a-vault needs the label `adults`) dropped. The section is
    // judged before any caller, so a caller without the label gets the warning too; the warning names no file.
    var hidden = testing.tmpDir(.{ .iterate = true });
    defer hidden.cleanup();
    try indexRoots(a, hidden.dir, true, .{});
    try dropRecord(a, hidden.dir, "a-vault/plans.md");
    const hidden_service = try openService(a, hidden.dir);
    const seen = try answer(a, hidden_service, ops.profileOf, z, .{});
    try testing.expect(std.mem.indexOf(u8, seen, "profile_section_unusable") != null);
    try testing.expect(std.mem.indexOf(u8, seen, "plans") == null);

    // A file whose root keeps no bytes may lack a record (a carried file under a generation without the
    // section has none): not damage.
    var bare = testing.tmpDir(.{ .iterate = true });
    defer bare.cleanup();
    try indexRoots(a, bare.dir, true, .{});
    try dropRecord(a, bare.dir, "c-bare/bare.txt");
    const bare_service = try openService(a, bare.dir);
    _ = try answer(a, bare_service, ops.folderProfile, "{}", .{});
    try testing.expect(bare_service.folder.?.profileError() == null);

    // V2: unknown header flag bits are damage.
    var flagged = testing.tmpDir(.{ .iterate = true });
    defer flagged.cleanup();
    try indexRoots(a, flagged.dir, true, .{});
    const flagged_bytes = try sectionBytes(a, flagged.dir, "profile-1.hybprf");
    std.mem.writeInt(u16, flagged_bytes[10..12], 0xFFFE, .little);
    try mendAndBind(a, flagged.dir, try sectionBytes(a, flagged.dir, "MANIFEST"), flagged_bytes, false);
    const flagged_service = try openService(a, flagged.dir);
    try testing.expectEqualStrings(expected_z, try withoutWarning(a, try answer(a, flagged_service, ops.profileOf, z, .{}), "profile_section_unusable"));
}

test "S6-T28 rework 2 T5: apply takes every 64-bit mtime_ms" {
    var arena_state = std.heap.ArenaAllocator.init(testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try applyOk(a, tmp.dir, try std.fmt.allocPrint(a,
        \\{{"roots":[{{"root_id":"b-open","kind":"host"}}],"changes":[
        \\{{"op":"add","root_id":"b-open","path":"least.txt","content_base64":"{s}","mtime_ms":-9223372036854775808}},
        \\{{"op":"add","root_id":"b-open","path":"most.txt","content_base64":"{s}","mtime_ms":9223372036854775807}},
        \\{{"op":"add","root_id":"b-open","path":"zero.txt","content_base64":"{s}","mtime_ms":0}},
        \\{{"op":"add","root_id":"b-open","path":"none.txt","content_base64":"{s}"}}]}}
    , .{ try b64(a, notes_text), try b64(a, bare_text), try b64(a, z_text), try b64(a, vault_text) }));
    const service = try openService(a, tmp.dir);
    try testing.expect(service.folder.?.profileError() == null);
    for ([_]struct { []const u8, ?i64 }{
        .{ "least.txt", std.math.minInt(i64) }, .{ "most.txt", std.math.maxInt(i64) }, .{ "zero.txt", 0 }, .{ "none.txt", null },
    }) |case| {
        const got = (try record(a, service, try std.fmt.allocPrint(a, "{{\"root_id\":\"b-open\",\"path\":\"{s}\"}}", .{case[0]}))).object.get("modified_ms").?;
        if (case[1]) |want| try testing.expectEqual(want, got.integer) else try testing.expect(got == .null);
    }
    // Carried through an update that leaves those files alone.
    try applyOk(a, tmp.dir, try std.fmt.allocPrint(a,
        \\{{"changes":[{{"op":"add","root_id":"b-open","path":"later.txt","content_base64":"{s}"}}]}}
    , .{try b64(a, secret_text)}));
    const after = try openService(a, tmp.dir);
    const least = (try record(a, after, "{\"root_id\":\"b-open\",\"path\":\"least.txt\"}")).object.get("modified_ms").?;
    try testing.expectEqual(@as(i64, std.math.minInt(i64)), least.integer);
}

/// Keeps every table on `service`, as an index does whose later walk would
/// refuse its dictionary.
fn keepEveryWalk(service: service_module.Service) void {
    service.engine.lexical_index.dictionary.?.later_walk_refuses = true;
}

fn hasTable(service: service_module.Service) bool {
    return service.folder.?.loadedStatistics() != null;
}

test "S6-T86: profile and folder_profile build no statistics table for a request that hides nothing" {
    var arena_state = std.heap.ArenaAllocator.init(testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var open = testing.tmpDir(.{ .iterate = true });
    defer open.cleanup();
    var labelled = testing.tmpDir(.{ .iterate = true });
    defer labelled.cleanup();
    try indexRoots(a, open.dir, false, .{});
    try indexRoots(a, labelled.dir, true, .{});

    const nobody: ops.Caller = .{};
    const adult: ops.Caller = .{ .labels = &.{"adults"} };
    const Case = struct { dir: std.Io.Dir, caller: ops.Caller, folder: []const u8, table: bool };
    for ([_]Case{
        .{ .dir = open.dir, .caller = nobody, .folder = "{}", .table = false },
        .{ .dir = open.dir, .caller = adult, .folder = "{\"path_prefix\":\"a/\"}", .table = false },
        .{ .dir = open.dir, .caller = nobody, .folder = "{\"roots\":[\"b-open\",\"c-bare\"]}", .table = false },
        .{ .dir = open.dir, .caller = nobody, .folder = "{\"roots\":[\"b-open\"]}", .table = true },
        .{ .dir = labelled.dir, .caller = adult, .folder = "{}", .table = false },
        .{ .dir = labelled.dir, .caller = adult, .folder = "{\"path_prefix\":\"a/\"}", .table = false },
        .{ .dir = labelled.dir, .caller = nobody, .folder = "{}", .table = true },
        .{ .dir = labelled.dir, .caller = adult, .folder = "{\"roots\":[\"b-open\"]}", .table = true },
    }) |case| {
        const kept = try openService(a, case.dir);
        keepEveryWalk(kept);
        const fresh = try openService(a, case.dir);
        try testing.expectEqualStrings(
            try answer(a, kept, ops.folderProfile, case.folder, case.caller),
            try answer(a, fresh, ops.folderProfile, case.folder, case.caller),
        );
        // Where a later walk would refuse, the table is built as before.
        try testing.expect(hasTable(kept));
        try testing.expectEqual(case.table, hasTable(fresh));
    }

    const file = "{\"root_id\":\"b-open\",\"path\":\"z.md\"}";
    for ([_]Case{
        .{ .dir = open.dir, .caller = nobody, .folder = file, .table = false },
        .{ .dir = labelled.dir, .caller = adult, .folder = file, .table = false },
        .{ .dir = labelled.dir, .caller = nobody, .folder = file, .table = true },
    }) |case| {
        const kept = try openService(a, case.dir);
        keepEveryWalk(kept);
        const fresh = try openService(a, case.dir);
        try testing.expectEqualStrings(
            try answer(a, kept, ops.profileOf, case.folder, case.caller),
            try answer(a, fresh, ops.profileOf, case.folder, case.caller),
        );
        try testing.expect(hasTable(kept));
        try testing.expectEqual(case.table, hasTable(fresh));
    }
}

/// A handle of `dir` that holds a statistics table: one who sees a part of the index has asked it a
/// question.
fn openAsked(a: std.mem.Allocator, dir: std.Io.Dir) !service_module.Service {
    const service = try openService(a, dir);
    var results: [10]hybrid.Result = undefined;
    var evidence: [10]engine_module.Evidence = undefined;
    var sources: [10]service_module.Source = undefined;
    const request = (try ops.parseObject(a, "{\"query\":\"amber\"}")).ok;
    switch (try ops.searchKnowledge(a, service, request, .{}, .{ .query_vector = &.{}, .results = &results, .evidence = &evidence, .sources = &sources })) {
        .ok => {},
        .failed => return error.TestUnexpectedResult,
    }
    try testing.expect(hasTable(service));
    return service;
}

test "S6-T86: a file hidden by its own label moves no term of profile or folder_profile, with no root labelled" {
    var arena_state = std.heap.ArenaAllocator.init(testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var with_hidden = testing.tmpDir(.{ .iterate = true });
    defer with_hidden.cleanup();
    var without = testing.tmpDir(.{ .iterate = true });
    defer without.cleanup();
    // Over the two open files "birch" comes before "amber" (N 2, df 1 and 2). Either of these alone, or
    // both, puts "amber" first: N counting the two labelled files (4), df counting them ("birch" 2).
    const open_files = try std.fmt.allocPrint(a,
        \\{{"op":"add","root_id":"b-open","path":"one.txt","content_base64":"{s}"}},
        \\{{"op":"add","root_id":"b-open","path":"two.txt","content_base64":"{s}"}}
    , .{ try b64(a, "amber amber birch\n"), try b64(a, "amber\n") });
    const labelled = try std.fmt.allocPrint(a,
        \\,{{"op":"add","root_id":"b-open","path":"three.txt","content_base64":"{s}","required_labels":["adults"]}},
        \\{{"op":"add","root_id":"b-open","path":"four.txt","content_base64":"{s}","required_labels":["adults"]}}
    , .{ try b64(a, "birch\n"), try b64(a, "cedar\n") });
    for ([_]struct { std.Io.Dir, []const u8 }{ .{ with_hidden.dir, labelled }, .{ without.dir, "" } }) |index| {
        try applyOk(a, index[0], try std.fmt.allocPrint(a,
            \\{{"roots":[{{"root_id":"b-open","kind":"host"}}],"changes":[{s}{s}]}}
        , .{ open_files, index[1] }));
    }

    const file = "{\"root_id\":\"b-open\",\"path\":\"one.txt\"}";
    // Each call is asked twice: of a fresh handle (a handle's first call, and one that may find what the
    // first left), and of a handle that already holds a table.
    for ([_]bool{ false, true }) |asked| {
        const profiled = if (asked) try openAsked(a, with_hidden.dir) else try openService(a, with_hidden.dir);
        const expected = try answer(a, try openService(a, without.dir), ops.profileOf, file, .{});
        for (0..2) |_| try testing.expectEqualStrings(expected, try answer(a, profiled, ops.profileOf, file, .{}));
        const summed = if (asked) try openAsked(a, with_hidden.dir) else try openService(a, with_hidden.dir);
        const expected_folder = try answer(a, try openService(a, without.dir), ops.folderProfile, "{}", .{});
        for (0..2) |_| try testing.expectEqualStrings(expected_folder, try answer(a, summed, ops.folderProfile, "{}", .{}));
    }
    // The order itself, and that the labelled files move it for one who sees them.
    const adult: ops.Caller = .{ .labels = &.{"adults"} };
    for ([_]struct { ops.Caller, []const u8 }{ .{ .{}, "birch" }, .{ adult, "amber" } }) |case| {
        const got = (try parsed(a, try answer(a, try openService(a, with_hidden.dir), ops.profileOf, file, case[0]))).object.get("profile").?;
        try testing.expectEqualStrings(case[1], got.object.get("terms").?.array.items[0].string);
        const folder = (try parsed(a, try answer(a, try openService(a, with_hidden.dir), ops.folderProfile, "{}", case[0]))).object;
        try testing.expectEqualStrings(case[1], folder.get("terms").?.array.items[0].string);
    }
}
