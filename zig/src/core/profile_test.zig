//! S6-T28 (CAP-27, NFR-22): `profile.zig` gives the reference's fields.
//!
//! `fixtures/profile/expected.jsonl` holds the expected record of each of the
//! twenty-two fixture files (`scripts/gen_profile_fixtures.py`, written before
//! the engine was built); the stored fields (`kind` to `headings`, `dates`,
//! `numbers`, `table`) are compared here as JSON, and `kind` with its rule on
//! the 37 invented files of ruling P10 against the reference's run
//! (`docs/evidence/s6-t28/part2/kinds-p10.json`).
const std = @import("std");
const profile = @import("profile.zig");

const expected_path = "../fixtures/profile/expected.jsonl";
const folder_path = "../fixtures/profile/folder/";
const kinds_path = "../docs/evidence/s6-t28/part2/kinds-p10.json";
const kinds_folder = "../fixtures/profile/kinds/";

fn readAll(arena: std.mem.Allocator, path: []const u8) ![]u8 {
    const io = std.testing.io;
    const cwd = std.Io.Dir.cwd();
    const stat = try cwd.statFile(io, path, .{});
    const size = std.math.cast(usize, stat.size) orelse return error.FileTooBig;
    const buffer = try arena.alloc(u8, size);
    return cwd.readFile(io, path, buffer);
}

const stored_keys = [_][]const u8{ "kind", "bytes", "lines", "scripts", "title", "headings", "dates", "numbers", "table" };

fn expectedJson(arena: std.mem.Allocator, record: std.json.ObjectMap) ![]const u8 {
    var out: std.Io.Writer.Allocating = .init(arena);
    var json = std.json.Stringify{ .writer = &out.writer };
    try json.beginObject();
    for (stored_keys) |key| {
        try json.objectField(key);
        try json.write(record.get(key).?);
    }
    try json.endObject();
    return out.written();
}

fn computedJson(arena: std.mem.Allocator, f: profile.Fields) ![]const u8 {
    var out: std.Io.Writer.Allocating = .init(arena);
    var json = std.json.Stringify{ .writer = &out.writer };
    try json.beginObject();
    try profile.writeHead(&json, f);
    try profile.writeTail(&json, f);
    try json.endObject();
    return out.written();
}

test "profile fields match the reference's expected record of every fixture" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const text = try readAll(arena, expected_path);
    var lines = std.mem.splitScalar(u8, text, '\n');
    var compared: usize = 0;
    while (lines.next()) |line| {
        if (line.len == 0) continue;
        const item = try std.json.parseFromSliceLeaky(std.json.Value, arena, line, .{});
        const record = item.object.get("record").?.object;
        const path = record.get("path").?.string;
        const data = try readAll(arena, try std.mem.concat(arena, u8, &.{ folder_path, path }));
        const f = try profile.fields(arena, path, data);
        const decided = try profile.decide(arena, path, data);
        try std.testing.expectEqualStrings(item.object.get("rule").?.string, decided.rule);
        std.testing.expectEqualStrings(try expectedJson(arena, record), try computedJson(arena, f)) catch |err| {
            std.debug.print("fixture {s}\n", .{path});
            return err;
        };
        compared += 1;
    }
    try std.testing.expectEqual(@as(usize, 22), compared);
}

test "kind and rule match the reference's run on the 37 files of ruling P10" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const parsed = try std.json.parseFromSliceLeaky(std.json.Value, arena, try readAll(arena, kinds_path), .{});
    const files = parsed.object.get("files").?.object;
    var it = files.iterator();
    var misses: usize = 0;
    while (it.next()) |entry| {
        const path = entry.key_ptr.*;
        const want = entry.value_ptr.object;
        const data = try readAll(arena, try std.mem.concat(arena, u8, &.{ kinds_folder, path }));
        const decided = try profile.decide(arena, path, data);
        std.testing.expectEqualStrings(want.get("kind").?.string, decided.kind.name()) catch |err| {
            std.debug.print("file {s}\n", .{path});
            return err;
        };
        try std.testing.expectEqualStrings(want.get("rule").?.string, decided.rule);
        if (!std.mem.eql(u8, want.get("expected").?.string, decided.kind.name())) misses += 1;
    }
    try std.testing.expectEqual(@as(usize, 37), files.count());
    try std.testing.expectEqual(@as(i64, @intCast(misses)), 37 - parsed.object.get("exact").?.integer);
}

test "the script names are in name order (ties rank by name)" {
    for (profile.script_names[1..], 0..) |name, k| {
        try std.testing.expect(std.mem.order(u8, profile.script_names[k], name) == .lt);
    }
}

test "the title cap counts code points and keeps a letter with its marks" {
    try std.testing.expectEqualStrings("ab", profile.cap("ab", 120));
    try std.testing.expectEqualStrings("ab", profile.cap("abc", 2));
    // Rework 2, ruling T7: a cut after a letter whose mark follows takes the
    // letter back too (Tamil MA and its vowel sign I, an Mc).
    try std.testing.expectEqualStrings("\u{0BA4}", profile.cap("\u{0BA4}\u{0BAE}\u{0BBF}", 2));
    try std.testing.expectEqualStrings("\u{0BA4}\u{0BAE}\u{0BBF}", profile.cap("\u{0BA4}\u{0BAE}\u{0BBF}x", 3));
    // An e, two combining marks (Mn), then f: the cut inside the marks goes back to before the e.
    try std.testing.expectEqualStrings("a", profile.cap("ae\u{0301}\u{0302}f", 3));
    try std.testing.expectEqualStrings("ae\u{0301}\u{0302}", profile.cap("ae\u{0301}\u{0302}f", 4));
}

test "the script shares never sum above 100" {
    // Rework 2, ruling T7: 101 Latin and 99 Tamil letters are 50.5 % and 49.5 %, rounded half up 51 and 50; the
    // last share rounded up (Tamil's) is lowered to 49.
    var text = std.ArrayList(u8).empty;
    defer text.deinit(std.testing.allocator);
    for (0..101) |_| try text.append(std.testing.allocator, 'a');
    try text.append(std.testing.allocator, ' ');
    for (0..99) |_| try text.appendSlice(std.testing.allocator, "\u{0B95}");
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const out = try profile.fields(arena.allocator(), "shares.txt", text.items);
    try std.testing.expectEqual(@as(usize, 2), out.scripts.len);
    try std.testing.expectEqual(@as(u8, 51), out.scripts[0].percent);
    try std.testing.expectEqual(@as(u8, 49), out.scripts[1].percent);
}

test "terms keep two code points with a letter" {
    try std.testing.expect(profile.termKept("ab"));
    try std.testing.expect(!profile.termKept("a"));
    try std.testing.expect(!profile.termKept("2026"));
    try std.testing.expect(profile.termKept("x1"));
}

test "S6-T28 rework Q1: with the chunker's work the record of every fixture and P10 file is the same" {
    const chunker = @import("chunker.zig");
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const io = std.testing.io;
    var compared: usize = 0;
    for ([_][]const u8{ folder_path, kinds_folder }) |folder| {
        var dir = try std.Io.Dir.cwd().openDir(io, folder, .{ .iterate = true });
        defer dir.close(io);
        var walker = try dir.walk(arena);
        defer walker.deinit();
        while (try walker.next(io)) |entry| {
            if (entry.kind != .file) continue;
            const path = try arena.dupe(u8, entry.path);
            const data = try readAll(arena, try std.mem.concat(arena, u8, &.{ folder, path }));
            var kept = chunker.Kept{};
            _ = chunker.chunkForPathKeeping(arena, path, data, chunker.default_max_chars, chunker.default_overlap_lines, &kept) catch {
                kept = .{};
            };
            const plain = profile.fields(arena, path, data) catch |err| {
                try std.testing.expectError(err, profile.fieldsKept(arena, path, data, &kept));
                continue;
            };
            const shared = try profile.fieldsKept(arena, path, data, &kept);
            std.testing.expectEqualStrings(try computedJson(arena, plain), try computedJson(arena, shared)) catch |err| {
                std.debug.print("file {s}{s}\n", .{ folder, path });
                return err;
            };
            compared += 1;
        }
    }
    try std.testing.expect(compared >= 22 + 37);
}
