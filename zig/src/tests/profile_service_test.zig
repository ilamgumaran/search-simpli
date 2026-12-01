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
//!   `profile` key and the state binding, and the profile section.
//!
//! All content is invented.
const std = @import("std");
const apply = @import("core").apply;
const snapshot_open = @import("core").snapshot_open;
const ops = @import("operations").ops;
const service_module = @import("operations").service;
const incremental_state = @import("core").incremental_state;
const manifest = @import("core").manifest;
const compat = @import("compat_98c4a2b_test.zig");
const direct = @import("direct_search_test.zig");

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
