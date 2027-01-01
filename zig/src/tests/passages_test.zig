//! S6-T27 (CAP-26, contract 2.13.0): `per_file` and `collapse` through
//! `ss_query`, one test per ruling. docs/tasks/S6-T27.md, rulings 2 to 6.
//!
//! The folder is invented: a flapjack recipe, a copy of it in an archive, a
//! copy in a second root, a copy only a label sees, a handout that repeats one
//! section with different spacing, and two notes that only share a word.
const std = @import("std");
const abi = @import("interfaces").abi;
const passages = @import("core").passages;

const roots =
    \\[{"root_id":"home","label":"Home","kind":"host"},{"root_id":"school","label":"School","kind":"host"}]
;

const flapjack =
    \\# Flapjack
    \\
    \\## Oats
    \\
    \\Melt the butter with the golden syrup, then stir in the oats.
    \\
    \\## Baking
    \\
    \\Bake the oats in a flapjack tray for twenty minutes until golden.
    \\
    \\## Storing
    \\
    \\Keep the flapjack in a tin; oats go soft in the fridge.
    \\
    \\## Washing up
    \\
    \\Soak the tray in hot water with a little soap, then scrub the corners and
    \\rinse it twice; dry it by the stove and put the tray back in the cupboard
    \\under the sink, beside the cake tins and the old biscuit jar. Oats.
    \\
;

const File = struct { root: []const u8, path: []const u8, text: []const u8, labels: []const u8 = "" };

const files = [_]File{
    .{ .root = "home", .path = "recipes/flapjack.md", .text = flapjack },
    .{ .root = "home", .path = "archive/flapjack-copy.md", .text = flapjack },
    .{ .root = "home", .path = "private/flapjack-staff.md", .text = flapjack, .labels = "[\"tenant:acme\"]" },
    .{ .root = "school", .path = "flapjack.md", .text = flapjack },
    .{ .root = "home", .path = "notes/club-handout.md", .text = "# Club handout\n\n## Oats\n\nMelt the  butter with the golden syrup,\tthen stir in the oats.\n" },
    .{ .root = "home", .path = "notes/porridge.md", .text = "# Porridge\n\nOats and milk, stirred slowly over a low heat.\n" },
    .{ .root = "home", .path = "notes/muesli.md", .text = "# Muesli\n\nOats, raisins and seeds; no baking.\n" },
};

const Fixture = struct {
    tmp: std.testing.TmpDir,
    path_z: [:0]u8,
    handle: *abi.Handle,

    fn open(set: []const File) !Fixture {
        const a = std.testing.allocator;
        var tmp = std.testing.tmpDir(.{ .iterate = true });
        errdefer tmp.cleanup();
        const path_z = try std.fmt.allocPrintSentinel(a, ".zig-cache/tmp/{s}", .{tmp.sub_path}, 0);
        errdefer a.free(path_z);
        var changes: std.Io.Writer.Allocating = .init(a);
        defer changes.deinit();
        try changes.writer.print("{{\"roots\":{s},\"changes\":[", .{roots});
        for (set, 0..) |f, i| {
            const encoded = try a.alloc(u8, std.base64.standard.Encoder.calcSize(f.text.len));
            defer a.free(encoded);
            _ = std.base64.standard.Encoder.encode(encoded, f.text);
            if (i != 0) try changes.writer.writeByte(',');
            try changes.writer.print("{{\"op\":\"add\",\"root_id\":\"{s}\",\"path\":\"{s}\",\"content_base64\":\"{s}\"", .{ f.root, f.path, encoded });
            if (f.labels.len != 0) try changes.writer.print(",\"required_labels\":{s}", .{f.labels});
            try changes.writer.writeByte('}');
        }
        try changes.writer.writeAll("]}");
        const changes_z = try a.dupeZ(u8, changes.written());
        defer a.free(changes_z);
        const applied = abi.ss_apply_changes(path_z, changes_z, "{\"filename_index\":true}") orelse {
            std.debug.print("ss_apply_changes failed: {s}\n", .{abi.ss_last_error()});
            return error.ApplyFailed;
        };
        abi.ss_free(applied);
        const handle = abi.ss_open(path_z) orelse return error.OpenFailed;
        return .{ .tmp = tmp, .path_z = path_z, .handle = handle };
    }

    fn close(fixture: *Fixture) void {
        abi.ss_close(fixture.handle);
        std.testing.allocator.free(fixture.path_z);
        fixture.tmp.cleanup();
    }

    /// `ss_query`'s report, as bytes (owned by the testing allocator).
    fn raw(fixture: Fixture, text: []const u8, top_k: usize, options: []const u8) ![]u8 {
        const a = std.testing.allocator;
        const text_z = try a.dupeZ(u8, text);
        defer a.free(text_z);
        const options_z = try a.dupeZ(u8, options);
        defer a.free(options_z);
        const out = abi.ss_query(fixture.handle, text_z.ptr, null, 0, top_k, options_z.ptr) orelse {
            std.debug.print("ss_query failed: {s}\n", .{abi.ss_last_error()});
            return error.QueryFailed;
        };
        defer abi.ss_free(out);
        return a.dupe(u8, std.mem.span(out));
    }

    /// The results as one line each: `root:path:start-end`, then ` #n` for
    /// `same_file_rank`, then ` also[...]` for `also_in` and ` +n` for
    /// `also_in_more`.
    fn lines(fixture: Fixture, text: []const u8, top_k: usize, options: []const u8) ![]const u8 {
        const a = std.testing.allocator;
        const report = try fixture.raw(text, top_k, options);
        defer a.free(report);
        const parsed = try std.json.parseFromSlice(std.json.Value, a, report, .{});
        defer parsed.deinit();
        var out: std.Io.Writer.Allocating = .init(a);
        errdefer out.deinit();
        for (parsed.value.object.get("results").?.array.items) |r| {
            const c = r.object.get("citation").?.object;
            try out.writer.print("{s}:{d}-{d}", .{ c.get("path").?.string, c.get("start_line").?.integer, c.get("end_line").?.integer });
            if (r.object.get("same_file_rank")) |n| try out.writer.print(" #{d}", .{n.integer});
            if (r.object.get("also_in")) |list| {
                try out.writer.writeAll(" also[");
                for (list.array.items, 0..) |e, i| {
                    if (i != 0) try out.writer.writeByte(',');
                    try out.writer.print("{s}:{s}:{d}", .{ e.object.get("root_id").?.string, e.object.get("path").?.string, e.object.get("start_line").?.integer });
                }
                try out.writer.writeByte(']');
            }
            if (r.object.get("also_in_more")) |n| try out.writer.print(" +{d}", .{n.integer});
            try out.writer.writeByte('\n');
        }
        return out.toOwnedSlice();
    }

    /// The paths of the first result's passage and of its `also_in`, sorted,
    /// space-separated.
    fn family(fixture: Fixture, text: []const u8, options: []const u8) ![]u8 {
        const a = std.testing.allocator;
        const report = try fixture.raw(text, 1, options);
        defer a.free(report);
        const parsed = try std.json.parseFromSlice(std.json.Value, a, report, .{});
        defer parsed.deinit();
        const first = parsed.value.object.get("results").?.array.items[0].object;
        var paths: std.ArrayList([]const u8) = .empty;
        defer paths.deinit(a);
        try paths.append(a, first.get("citation").?.object.get("path").?.string);
        for (first.get("also_in").?.array.items) |e| try paths.append(a, e.object.get("path").?.string);
        std.mem.sort([]const u8, paths.items, {}, struct {
            fn less(_: void, x: []const u8, y: []const u8) bool {
                return std.mem.order(u8, x, y) == .lt;
            }
        }.less);
        return std.mem.join(a, " ", paths.items);
    }

    fn expectLines(fixture: Fixture, text: []const u8, top_k: usize, options: []const u8, expected: []const u8) !void {
        const got = try fixture.lines(text, top_k, options);
        defer std.testing.allocator.free(got);
        std.testing.expectEqualStrings(expected, got) catch |err| {
            std.debug.print("query {s}, options {s}\n", .{ text, options });
            return err;
        };
    }

    fn expectRefused(fixture: Fixture, options: []const u8, message: []const u8) !void {
        const options_z = try std.testing.allocator.dupeZ(u8, options);
        defer std.testing.allocator.free(options_z);
        try std.testing.expect(abi.ss_query(fixture.handle, "oats", null, 0, 5, options_z.ptr) == null);
        std.testing.expectEqualStrings(message, std.mem.span(abi.ss_last_error())) catch |err| {
            std.debug.print("options {s}\n", .{options});
            return err;
        };
    }
};

/// `both`, one result a file: the three visible flapjack files tie on the
/// body and are ordered by the merge.
const EXPECT_ONE =
    \\school/flapjack.md:1-2
    \\home/recipes/flapjack.md:1-2
    \\home/archive/flapjack-copy.md:1-2
    \\home/notes/club-handout.md:3-5
    \\home/notes/muesli.md:1-3
    \\home/notes/porridge.md:1-3
    \\
;
/// `per_file = 3` under `both`: each flapjack file's two best other chunks
/// (a tie on score is ordered by reading order: first line, then last line;
/// rework, ruling R6) follow its first.
const EXPECT_THREE =
    \\school/flapjack.md:1-2 #1
    \\school/flapjack.md:7-10 #2
    \\school/flapjack.md:11-14 #3
    \\home/recipes/flapjack.md:1-2 #1
    \\home/recipes/flapjack.md:7-10 #2
    \\home/recipes/flapjack.md:11-14 #3
    \\home/archive/flapjack-copy.md:1-2 #1
    \\home/archive/flapjack-copy.md:7-10 #2
    \\home/archive/flapjack-copy.md:11-14 #3
    \\home/notes/club-handout.md:3-5 #1
    \\
;
/// `collapse = exact` under `both`: two flapjack files leave as copies of the
/// first; the handout's section is a copy under the whitespace rule.
const EXPECT_COLLAPSED =
    \\school/flapjack.md:1-2 also[home:home/archive/flapjack-copy.md:1,home:home/recipes/flapjack.md:1]
    \\home/notes/club-handout.md:3-5 also[home:home/archive/flapjack-copy.md:3,home:home/recipes/flapjack.md:3,school:school/flapjack.md:3]
    \\home/notes/muesli.md:1-3 also[]
    \\home/notes/porridge.md:1-3 also[]
    \\
;
/// Both fields: collapse first (the copy files leave), then per_file (the
/// kept file's extras, each with its own copies).
const EXPECT_BOTH_FIELDS =
    \\school/flapjack.md:1-2 #1 also[home:home/archive/flapjack-copy.md:1,home:home/recipes/flapjack.md:1]
    \\school/flapjack.md:7-10 #2 also[home:home/archive/flapjack-copy.md:7,home:home/recipes/flapjack.md:7]
    \\school/flapjack.md:11-14 #3 also[home:home/archive/flapjack-copy.md:11,home:home/recipes/flapjack.md:11]
    \\home/notes/club-handout.md:3-5 #1 also[home:home/archive/flapjack-copy.md:3,home:home/recipes/flapjack.md:3,school:school/flapjack.md:3]
    \\home/notes/muesli.md:1-3 #1 also[]
    \\home/notes/porridge.md:1-3 #1 also[]
    \\
;

// ------------------------------------------------------------ ruling 5: defaults

test "the fields at their defaults, stated or not, give main's bytes" {
    var fixture = try Fixture.open(&files);
    defer fixture.close();
    const a = std.testing.allocator;
    const runs = [_][2][]const u8{ .{ "content", "lexical" }, .{ "content", "hybrid" }, .{ "both", "lexical" }, .{ "filename", "lexical" } };
    for (runs) |run| {
        const field, const mode = run;
        const unset = try std.fmt.allocPrint(a, "{{\"retrieval_mode\":\"{s}\",\"search_field\":\"{s}\"}}", .{ mode, field });
        defer a.free(unset);
        const x = try fixture.raw("oats flapjack", 6, unset);
        defer a.free(x);
        // Stated at the default, or null (absent, as for the other optional fields).
        for ([_][]const u8{ "\"per_file\":1,\"collapse\":\"none\"", "\"per_file\":null,\"collapse\":null" }) |fields| {
            const stated = try std.fmt.allocPrint(a, "{{\"retrieval_mode\":\"{s}\",\"search_field\":\"{s}\",{s}}}", .{ mode, field, fields });
            defer a.free(stated);
            const y = try fixture.raw("oats flapjack", 6, stated);
            defer a.free(y);
            try std.testing.expectEqualStrings(x, y);
            // None of the new fields, in a result or in the request echo.
            for ([_][]const u8{ "same_file_rank", "also_in", "per_file", "collapse" }) |name|
                try std.testing.expect(std.mem.indexOf(u8, x, name) == null);
        }
    }
}

// ------------------------------------- ruling U12: the default path's records

// What a ranked candidate is moved as, on the default path, is no larger than
// it was before S6-T27 (the sizes measured on `main`, 64-bit): copies are held
// beside the results (`Engine.resultCopies`, `Engine.hitCopies`), and the
// hit's two new fields sit in its padding.
test "the ranked records are no larger than before per_file and collapse" {
    comptime {
        if (@sizeOf(usize) == 8) {
            if (@sizeOf(@import("core").hybrid.Result) > 104) @compileError("hybrid.Result grew");
            if (@sizeOf(@import("core").filename_field.Hit) > 64) @compileError("filename_field.Hit grew");
        }
    }
}

// ------------------------------------------------------------ ruling 2: per_file

test "per_file: extra chunks follow the file's first result, each at least half its best body score, with same_file_rank" {
    var fixture = try Fixture.open(&files);
    defer fixture.close();
    // Each flapjack file has four chunks that hold `oats`; the washing-up
    // section holds it once in a long passage and scores under half the
    // file's best, so it is never an extra. The labelled copy is not seen.
    try fixture.expectLines("oats flapjack", 10, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\"}", EXPECT_ONE);
    // `top_k` counts results: the extras take places, the last files leave.
    try fixture.expectLines("oats flapjack", 10, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"per_file\":3}", EXPECT_THREE);
    // per_file 5 adds nothing more: the fourth chunk is under the floor.
    const five = try fixture.lines("oats flapjack", 10, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"per_file\":5}");
    defer std.testing.allocator.free(five);
    const three = try fixture.lines("oats flapjack", 10, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"per_file\":3}");
    defer std.testing.allocator.free(three);
    try std.testing.expectEqualStrings(three, five);
    try std.testing.expect(std.mem.indexOf(u8, five, ":15-") == null);
}

test "per_file: the floor is half the body score of the file's best chunk" {
    var fixture = try Fixture.open(&files);
    defer fixture.close();
    const a = std.testing.allocator;
    const report = try fixture.raw("oats flapjack", 10, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"per_file\":5}");
    defer a.free(report);
    const parsed = try std.json.parseFromSlice(std.json.Value, a, report, .{});
    defer parsed.deinit();
    var best: f64 = 0;
    var extras: usize = 0;
    for (parsed.value.object.get("results").?.array.items) |r| {
        const score = switch (r.object.get("ranking").?.object.get("lexical").?.object.get("score").?) {
            .float => |f| f,
            .integer => |i| @as(f64, @floatFromInt(i)),
            else => unreachable,
        };
        if (r.object.get("same_file_rank").?.integer == 1) {
            best = score;
        } else {
            try std.testing.expect(score >= passages.extra_floor * best);
            extras += 1;
        }
    }
    try std.testing.expectEqual(@as(usize, 6), extras);
    // The washing-up section alone, under content: it matches, under the floor.
    const all = try fixture.raw("oats flapjack", 30, "{\"retrieval_mode\":\"lexical\",\"path_prefix\":\"home/recipes/\"}");
    defer a.free(all);
    const whole = try std.json.parseFromSlice(std.json.Value, a, all, .{});
    defer whole.deinit();
    var washing: ?f64 = null;
    var top: f64 = 0;
    for (whole.value.object.get("results").?.array.items) |r| {
        const lexical = r.object.get("ranking").?.object.get("lexical").?.object.get("score").?.float;
        top = @max(top, lexical);
        if (r.object.get("citation").?.object.get("start_line").?.integer == 15) washing = lexical;
    }
    try std.testing.expect(washing.? > 0 and washing.? < passages.extra_floor * top);
}

test "per_file: no effect under content and filename; refused outside 1..5" {
    var fixture = try Fixture.open(&files);
    defer fixture.close();
    const a = std.testing.allocator;
    for ([_][]const u8{ "content", "filename" }) |field| {
        const plain = try std.fmt.allocPrint(a, "{{\"retrieval_mode\":\"lexical\",\"search_field\":\"{s}\"}}", .{field});
        defer a.free(plain);
        const five = try std.fmt.allocPrint(a, "{{\"retrieval_mode\":\"lexical\",\"search_field\":\"{s}\",\"per_file\":5}}", .{field});
        defer a.free(five);
        const x = try fixture.lines("oats flapjack", 6, plain);
        defer a.free(x);
        const y = try fixture.lines("oats flapjack", 6, five);
        defer a.free(y);
        try std.testing.expectEqualStrings(x, y);
        // The request echo names it.
        const report = try fixture.raw("oats flapjack", 6, five);
        defer a.free(report);
        try std.testing.expect(std.mem.indexOf(u8, report, "\"per_file\":5") != null);
    }
    const message = "ss_query: per_file must be 1..5 (InvalidPerFile)";
    for ([_][]const u8{ "0", "6", "-1", "2.5", "\"2\"", "true" }) |value| {
        const options = try std.fmt.allocPrint(a, "{{\"search_field\":\"both\",\"per_file\":{s}}}", .{value});
        defer a.free(options);
        try fixture.expectRefused(options, message);
    }
    // Refused under every field, as a request is checked before it runs.
    try fixture.expectRefused("{\"search_field\":\"content\",\"per_file\":9}", message);
}

// ------------------------------------------------------------ ruling 3: collapse

test "collapse: near and every other value are refused, naming the two accepted" {
    var fixture = try Fixture.open(&files);
    defer fixture.close();
    const message = "ss_query: collapse must be none or exact (InvalidCollapse)";
    for ([_][]const u8{ "\"near\"", "\"Exact\"", "\"\"", "1", "[\"exact\"]" }) |value| {
        const options = try std.fmt.allocPrint(std.testing.allocator, "{{\"collapse\":{s}}}", .{value});
        defer std.testing.allocator.free(options);
        try fixture.expectRefused(options, message);
    }
}

test "collapse: copies by the whitespace rule fold into the best-ranked; also_in lists them in order" {
    var fixture = try Fixture.open(&files);
    defer fixture.close();
    try fixture.expectLines("oats flapjack", 10, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"collapse\":\"exact\"}", EXPECT_COLLAPSED);
    // Under content: the same passages, ranked as content ranks them.
    const content = try fixture.lines("oats flapjack", 4, "{\"retrieval_mode\":\"lexical\",\"collapse\":\"exact\"}");
    defer std.testing.allocator.free(content);
    var seen = std.mem.splitScalar(u8, std.mem.trimEnd(u8, content, "\n"), '\n');
    var count: usize = 0;
    while (seen.next()) |line| : (count += 1) try std.testing.expect(std.mem.indexOf(u8, line, " also[") != null);
    try std.testing.expectEqual(@as(usize, 4), count);
}

test "collapse: also_in lists only chunks in scope (roots, labels, path prefix)" {
    var fixture = try Fixture.open(&files);
    defer fixture.close();
    const a = std.testing.allocator;
    // The first passage (lines 1-2) and its copies, kept or listed: the
    // labelled copy only with the label, the school copy only with its root.
    const cases = [_]struct { extra: []const u8, expected: []const u8 }{
        .{ .extra = "", .expected = "home/archive/flapjack-copy.md home/recipes/flapjack.md school/flapjack.md" },
        .{ .extra = ",\"principal_labels\":[\"tenant:acme\"]", .expected = "home/archive/flapjack-copy.md home/private/flapjack-staff.md home/recipes/flapjack.md school/flapjack.md" },
        .{ .extra = ",\"roots\":[\"home\"]", .expected = "home/archive/flapjack-copy.md home/recipes/flapjack.md" },
        .{ .extra = ",\"path_prefix\":\"home/recipes/\"", .expected = "home/recipes/flapjack.md" },
    };
    // (Under `filename` `collapse` has no effect: the test after next.)
    for ([_][]const u8{ "both", "content" }) |field| {
        for (cases) |c| {
            const options = try std.fmt.allocPrint(a, "{{\"retrieval_mode\":\"lexical\",\"search_field\":\"{s}\",\"collapse\":\"exact\"{s}}}", .{ field, c.extra });
            defer a.free(options);
            const got = try fixture.family("flapjack", options);
            defer a.free(got);
            std.testing.expectEqualStrings(c.expected, got) catch |err| {
                std.debug.print("{s}\n", .{options});
                return err;
            };
        }
    }
}

// ------------------------------------------------------------ rework, ruling R1: what takes part

test "collapse: no effect under filename (rework, ruling R1)" {
    var fixture = try Fixture.open(&files);
    defer fixture.close();
    const a = std.testing.allocator;
    for ([_][]const u8{ "flapjack", "oats flapjack", "porridge" }) |text| {
        const plain = try fixture.raw(text, 6, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"filename\"}");
        defer a.free(plain);
        const collapsed = try fixture.raw(text, 6, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"filename\",\"collapse\":\"exact\"}");
        defer a.free(collapsed);
        // The same bytes but `ss_query`'s request echo, which names the field.
        try std.testing.expectEqual(@as(usize, 1), std.mem.count(u8, collapsed, ",\"collapse\":\"exact\""));
        const unechoed = try std.mem.replaceOwned(u8, a, collapsed, ",\"collapse\":\"exact\"", "");
        defer a.free(unechoed);
        try std.testing.expectEqualStrings(plain, unechoed);
        try std.testing.expect(std.mem.indexOf(u8, collapsed, "also_in") == null);
    }
}

/// Two files with different names and the same first section, found by
/// their names alone: no word of the query is in their text.
const name_only = [_]File{
    .{ .root = "home", .path = "notes/kestrel-walk.md", .text = "# Morning\n\nWe left at dawn and came back by the river.\n" },
    .{ .root = "home", .path = "notes/kestrel-route.md", .text = "# Morning\n\nWe left at dawn and came back by the river.\n" },
    .{ .root = "home", .path = "notes/hawk.md", .text = "# Hawk\n\nA kestrel hovered over the field by the river.\n" },
    .{ .root = "school", .path = "hawk-copy.md", .text = "# Hawk\n\nA kestrel hovered over the field by the river.\n" },
};

test "collapse: a result found by its name alone is never collapsed and never a copy (rework, ruling R1)" {
    var fixture = try Fixture.open(&name_only);
    defer fixture.close();
    const a = std.testing.allocator;
    // Under both: the two name-only files stay two results with no copies;
    // the hawk passage (its text matched) keeps its copy in the other root.
    const both = try fixture.lines("kestrel", 10, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"collapse\":\"exact\"}");
    defer a.free(both);
    const plain = try fixture.lines("kestrel", 10, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\"}");
    defer a.free(plain);
    std.testing.expect(std.mem.indexOf(u8, both, "home/notes/kestrel-walk.md:1-3 also[]\n") != null and
        std.mem.indexOf(u8, both, "home/notes/kestrel-route.md:1-3 also[]\n") != null) catch |err| {
        std.debug.print("{s}\n", .{both});
        return err;
    };
    try std.testing.expect(std.mem.indexOf(u8, both, "also[school:school/hawk-copy.md:1]") != null or
        std.mem.indexOf(u8, both, "also[home:home/notes/hawk.md:1]") != null);
    // One result fewer than without collapse: the hawk copy, nothing else.
    try std.testing.expectEqual(std.mem.count(u8, plain, "\n") - 1, std.mem.count(u8, both, "\n"));
    // Under content, the same for results found by their title alone.
    const content = try fixture.lines("kestrel", 10, "{\"retrieval_mode\":\"lexical\",\"collapse\":\"exact\"}");
    defer a.free(content);
    const content_plain = try fixture.lines("kestrel", 10, "{\"retrieval_mode\":\"lexical\"}");
    defer a.free(content_plain);
    std.testing.expect(std.mem.indexOf(u8, content, "home/notes/kestrel-walk.md:1-3 also[]\n") != null and
        std.mem.indexOf(u8, content, "home/notes/kestrel-route.md:1-3 also[]\n") != null) catch |err| {
        std.debug.print("{s}\n", .{content});
        return err;
    };
    try std.testing.expectEqual(std.mem.count(u8, content_plain, "\n") - 1, std.mem.count(u8, content, "\n"));
}

// ------------------------------------------------------------ S6-T94: a body score lost beside the title part

test "collapse under content: a copy leaves when its body score is lost in the sum with the title part (S6-T94)" {
    // Two files with every name word of the question and one long text (500
    // words, `ledger` once) among one-word files that all hold `ledger`. Its
    // rarity, and so the body score, falls as the files grow: beside a title
    // part near 50 a body score under 1.9e-6 vanishes in the f32 sum. With the
    // 1,500 files everyone sees it does not; with the 2,000 more of the label
    // it does, and is then under 1.0e-6 too, so the flag must ask for a score
    // above zero. The same question with `ledger` misspelt reaches the body
    // through a fold group (`ledgers`) and through a fuzzy one (`ledgr`).
    const a = std.testing.allocator;
    var arena_state = std.heap.ArenaAllocator.init(a);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const stem = "quillon-brastle-vexmoor-tandrel-ospiry-fennick-golvane-drumlet";
    const long = "ledger" ++ " k" ** 499 ++ "\n";
    const set = try arena.alloc(File, 3500);
    set[0] = .{ .root = "home", .path = "alpha/" ++ stem ++ ".md", .text = long };
    set[1] = .{ .root = "home", .path = "beta/" ++ stem ++ ".md", .text = long };
    set[2] = .{ .root = "home", .path = "quillon-strayx.md", .text = "ledger\n" };
    for (set[3..], 3..) |*f, i| f.* = .{
        .root = "home",
        .path = try std.fmt.allocPrint(arena, "note{d}-slip.md", .{i}),
        .text = "ledger\n",
        .labels = if (i < 1500) "" else "[\"tenant:acme\"]",
    };
    var fixture = try Fixture.open(set);
    defer fixture.close();
    const names = " quillon brastle vexmoor tandrel ospiry fennick golvane drumlet";
    const want = "home/alpha/" ++ stem ++ ".md:1-1 also[home:home/beta/" ++ stem ++ ".md:1]\n" ++
        "home/quillon-strayx.md:1-1 also[";
    for (
        [_][]const u8{ "ledger" ++ names, "ledgers" ++ names, "ledgr" ++ names },
        // The misspelt questions do form a group: fold's, then fuzzy's.
        [_]?[]const u8{ null, "also searched as: ledger", "also searched: ledger" },
    ) |question, group| {
        for ([_][]const u8{
            "{\"retrieval_mode\":\"lexical\",\"collapse\":\"exact\"}",
            "{\"retrieval_mode\":\"lexical\",\"collapse\":\"exact\",\"principal_labels\":[\"tenant:acme\"]}",
        }) |options| {
            const report = try fixture.raw(question, 2, options);
            defer a.free(report);
            if (group) |message|
                try std.testing.expect(std.mem.indexOf(u8, report, message) != null)
            else
                try std.testing.expect(std.mem.indexOf(u8, report, "also searched") == null);
            const got = try fixture.lines(question, 2, options);
            defer a.free(got);
            std.testing.expect(std.mem.startsWith(u8, got, want)) catch |err| {
                std.debug.print("{s}\noptions {s}\n{s}\n", .{ question, options, got });
                return err;
            };
        }
    }
}

// ------------------------------------------------------------ rework, ruling R2: hidden chunks are not read

test "collapse: hidden copies change neither the answer nor the work done (rework, ruling R2)" {
    const a = std.testing.allocator;
    var arena_state = std.heap.ArenaAllocator.init(a);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const passage = "# Kettle\n\nDescale the kettle with white vinegar, then rinse it twice.\n";
    const near = "% Kettle\n\nDescale the kettle with white vinegar, then rinse it twice.\n";
    // Ten visible copies in `home`; then 40 hidden files in `school` (a root
    // the request leaves out) or behind a label it lacks: none, copies, or
    // the same text with its first byte changed.
    const Variant = struct { name: []const u8, text: ?[]const u8, labelled: bool };
    const variants = [_]Variant{
        .{ .name = "no hidden files", .text = null, .labelled = false },
        .{ .name = "hidden copies", .text = passage, .labelled = false },
        .{ .name = "hidden, first byte differs", .text = near, .labelled = false },
        .{ .name = "copies behind a label", .text = passage, .labelled = true },
        .{ .name = "behind a label, first byte differs", .text = near, .labelled = true },
    };
    const fields = [_][]const u8{
        "{\"retrieval_mode\":\"lexical\",\"collapse\":\"exact\",\"roots\":[\"home\"],\"path_prefix\":\"home/pub/\"}",
        "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"collapse\":\"exact\",\"roots\":[\"home\"],\"path_prefix\":\"home/pub/\"}",
        "{\"retrieval_mode\":\"lexical\",\"collapse\":\"exact\",\"roots\":[\"home\"]}",
        "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"collapse\":\"exact\",\"roots\":[\"home\"]}",
    };
    var answers: [fields.len][]const u8 = undefined;
    var works: [fields.len]passages.Work = undefined;
    for (variants, 0..) |v, vi| {
        var set: std.ArrayList(File) = .empty;
        for (0..10) |i| try set.append(arena, .{ .root = "home", .path = try std.fmt.allocPrint(arena, "pub/kettle-{d:0>2}.md", .{i}), .text = passage });
        if (v.text) |text| for (0..40) |i| {
            try set.append(arena, if (v.labelled)
                .{ .root = "home", .path = try std.fmt.allocPrint(arena, "staff/kettle-{d:0>2}.md", .{i}), .text = text, .labels = "[\"staff\"]" }
            else
                .{ .root = "school", .path = try std.fmt.allocPrint(arena, "kettle-{d:0>2}.md", .{i}), .text = text });
        };
        var fixture = try Fixture.open(set.items);
        defer fixture.close();
        for (fields, 0..) |options, fi| {
            // The path prefix leaves the labelled files out by itself; the
            // requests without it test the label alone.
            passages.work = .{};
            const got = try fixture.lines("kettle vinegar", 10, options);
            defer std.testing.allocator.free(got);
            const done = passages.work;
            if (vi == 0) {
                answers[fi] = try arena.dupe(u8, got);
                works[fi] = done;
                // One passage kept, its nine copies listed.
                try std.testing.expectEqual(@as(usize, 1), std.mem.count(u8, got, "\n"));
                try std.testing.expectEqual(@as(usize, 1 + 9), std.mem.count(u8, got, "pub/kettle-"));
            } else {
                std.testing.expectEqualStrings(answers[fi], got) catch |err| {
                    std.debug.print("{s}: {s}\n", .{ v.name, options });
                    return err;
                };
                std.testing.expectEqualDeep(works[fi], done) catch |err| {
                    std.debug.print("{s}: {s}\n", .{ v.name, options });
                    return err;
                };
            }
        }
    }
    // The work is counted: ten texts in scope, read once each for a key.
    try std.testing.expect(works[0].texts_read >= 10 and works[0].texts_hashed >= 10);
}

// ------------------------------------------------------------ rework, ruling R4: FR-45, an extra equal to a listed passage

/// One file that holds the same section twice, then a different one.
const twice = [_]File{
    .{ .root = "home", .path = "notes/twice.md", .text = "## Gasket\n\nThe quibble gasket seals the lid.\n\n## Gasket\n\nThe quibble gasket seals the lid.\n\n## Spare\n\nA spare quibble gasket for the lid.\n" },
};

test "collapse and per_file: an extra passage equal to one already listed is left out and named (FR-45; rework, ruling R4)" {
    // The two equal sections tie; the file's best is `main`'s choice (the
    // smaller chunk id), here the second; its equal extra leaves.
    var fixture = try Fixture.open(&twice);
    defer fixture.close();
    try fixture.expectLines("quibble gasket", 10, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"per_file\":3}",
        \\home/notes/twice.md:5-8 #1
        \\home/notes/twice.md:1-4 #2
        \\home/notes/twice.md:9-11 #3
        \\
    );
    try fixture.expectLines("quibble gasket", 10, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"per_file\":3,\"collapse\":\"exact\"}",
        \\home/notes/twice.md:5-8 #1 also[home:home/notes/twice.md:1]
        \\home/notes/twice.md:9-11 #2 also[]
        \\
    );
}

test "collapse: at most 20 in also_in, the rest counted in also_in_more" {
    const a = std.testing.allocator;
    var arena_state = std.heap.ArenaAllocator.init(a);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var set: [26]File = undefined;
    for (&set, 0..) |*f, i| f.* = .{ .root = if (i % 3 == 0) "school" else "home", .path = try std.fmt.allocPrint(arena, "copies/tide-{d:0>2}.md", .{i}), .text = "High tide at noon on the quay.\n" };
    var fixture = try Fixture.open(&set);
    defer fixture.close();
    const report = try fixture.raw("tide quay", 3, "{\"retrieval_mode\":\"lexical\",\"collapse\":\"exact\"}");
    defer a.free(report);
    const parsed = try std.json.parseFromSlice(std.json.Value, a, report, .{});
    defer parsed.deinit();
    const results = parsed.value.object.get("results").?.array.items;
    try std.testing.expectEqual(@as(usize, 1), results.len);
    const also = results[0].object.get("also_in").?.array.items;
    try std.testing.expectEqual(passages.max_also_in, also.len);
    try std.testing.expectEqual(@as(i64, 5), results[0].object.get("also_in_more").?.integer);
    // Ordered by root id, then path: every home copy before every school one.
    var previous: ?std.json.ObjectMap = null;
    for (also) |e| {
        if (previous) |p| {
            const order = std.mem.order(u8, p.get("root_id").?.string, e.object.get("root_id").?.string);
            try std.testing.expect(order == .lt or (order == .eq and std.mem.order(u8, p.get("path").?.string, e.object.get("path").?.string) == .lt));
        }
        previous = e.object;
    }
}

test "collapse: the engine fetches past candidate_k until top_k distinct passages" {
    var fixture = try Fixture.open(&files);
    defer fixture.close();
    // The first content results are copies; with candidate_k at top_k a
    // single round would keep fewer than four passages.
    for ([_][2][]const u8{ .{ "content", "lexical" }, .{ "content", "hybrid" }, .{ "both", "lexical" } }) |run| {
        const field, const mode = run;
        const options = try std.fmt.allocPrint(std.testing.allocator, "{{\"retrieval_mode\":\"{s}\",\"search_field\":\"{s}\",\"candidate_k\":4,\"collapse\":\"exact\"}}", .{ mode, field });
        defer std.testing.allocator.free(options);
        const got = try fixture.lines("oats flapjack", 4, options);
        defer std.testing.allocator.free(got);
        try std.testing.expectEqual(@as(usize, 4), std.mem.count(u8, got, "\n"));
        // Without the deeper fetch, fewer: the same request with candidate_k 4
        // and no collapse holds copies among its four.
        const plain = try std.mem.replaceOwned(u8, std.testing.allocator, options, ",\"collapse\":\"exact\"", "");
        defer std.testing.allocator.free(plain);
        const uncollapsed = try fixture.lines("oats flapjack", 4, plain);
        defer std.testing.allocator.free(uncollapsed);
        try std.testing.expect(!std.mem.eql(u8, uncollapsed, got));
    }
}

// ------------------------------------------------------------ ruling 6: order of operations

test "collapse first, then per_file: a copy file leaves, the kept file's extras carry their copies" {
    var fixture = try Fixture.open(&files);
    defer fixture.close();
    try fixture.expectLines("oats flapjack", 10, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"per_file\":3,\"collapse\":\"exact\"}", EXPECT_BOTH_FIELDS);
}

// ------------------------------------------------------------ ruling 3: what bounds the fetching

const vector_docs =
    \\{"format_version":1,"generation":1,"analyzer_id":"analyzer-v2","embedding_model_id":"model","documents":[
    \\{"id":"t1","path":"a/tide-1.md","start_line":1,"end_line":1,"text":"high tide at noon","vector":[1,0]},
    \\{"id":"t2","path":"a/tide-2.md","start_line":1,"end_line":1,"text":"high  tide at noon","vector":[1,0]},
    \\{"id":"t3","path":"a/tide-3.md","start_line":1,"end_line":1,"text":"high tide\tat noon","vector":[1,0]},
    \\{"id":"m1","path":"a/moon.md","start_line":1,"end_line":1,"text":"the tide follows the moon","vector":[0,1]}
    \\]}
;

test "collapse: with one channel the fetch goes deeper; with a query vector it stays within candidate_k" {
    // (Hybrid with no query vector, on a snapshot with no vectors, is one
    // channel too: the test above.)
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const a = std.testing.allocator;
    const path_z = try std.fmt.allocPrintSentinel(a, ".zig-cache/tmp/{s}", .{tmp.sub_path}, 0);
    defer a.free(path_z);
    try std.testing.expectEqual(@as(i64, 1), abi.ss_import_json(path_z, vector_docs.ptr, vector_docs.len));
    const handle = abi.ss_open(path_z) orelse return error.OpenFailed;
    defer abi.ss_close(handle);
    const vector = [_]f32{ 1, 0 };
    const Case = struct { mode: []const u8, vector: []const f32, results: usize };
    // candidate_k 2, top_k 2: the first two of each channel are copies.
    for ([_]Case{
        .{ .mode = "lexical", .vector = &.{}, .results = 2 },
        .{ .mode = "hybrid", .vector = &vector, .results = 1 },
    }) |c| {
        const options = try std.fmt.allocPrintSentinel(a, "{{\"retrieval_mode\":\"{s}\",\"candidate_k\":2,\"collapse\":\"exact\"}}", .{c.mode}, 0);
        defer a.free(options);
        const out = abi.ss_query(handle, "high tide noon", if (c.vector.len == 0) null else c.vector.ptr, c.vector.len, 2, options.ptr) orelse {
            std.debug.print("ss_query failed: {s}\n", .{abi.ss_last_error()});
            return error.QueryFailed;
        };
        defer abi.ss_free(out);
        const parsed = try std.json.parseFromSlice(std.json.Value, a, std.mem.span(out), .{});
        defer parsed.deinit();
        const results = parsed.value.object.get("results").?.array.items;
        std.testing.expectEqual(c.results, results.len) catch |err| {
            std.debug.print("{s} {d}\n", .{ options, c.vector.len });
            return err;
        };
        // The kept copy names the other two.
        try std.testing.expectEqual(@as(usize, 2), results[0].object.get("also_in").?.array.items.len);
    }
}

const vector_only_docs =
    \\{"format_version":1,"generation":1,"analyzer_id":"analyzer-v2","embedding_model_id":"model","documents":[
    \\{"id":"h1","path":"a/harbour-1.md","start_line":1,"end_line":1,"text":"quiet harbour at dusk","vector":[1,0]},
    \\{"id":"h2","path":"a/harbour-2.md","start_line":1,"end_line":1,"text":"quiet  harbour\tat dusk","vector":[1,0]},
    \\{"id":"t1","path":"a/tide.md","start_line":1,"end_line":1,"text":"the tide follows the moon","vector":[0,1]}
    \\]}
;

test "collapse under content: with a query vector a result the vector channel ranked takes part (rework 2, ruling S3)" {
    // The two harbour passages are equal under the whitespace rule and hold
    // none of the query's words: only the vector channel ranks them. With a
    // query vector they take part (`passages.takesPart`'s vector clause), so
    // one is kept and names the other; the tide passage matched the words.
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const a = std.testing.allocator;
    const path_z = try std.fmt.allocPrintSentinel(a, ".zig-cache/tmp/{s}", .{tmp.sub_path}, 0);
    defer a.free(path_z);
    try std.testing.expectEqual(@as(i64, 1), abi.ss_import_json(path_z, vector_only_docs.ptr, vector_only_docs.len));
    const handle = abi.ss_open(path_z) orelse return error.OpenFailed;
    defer abi.ss_close(handle);
    const vector = [_]f32{ 1, 0 };
    const out = abi.ss_query(handle, "tide", &vector, vector.len, 3, "{\"retrieval_mode\":\"hybrid\",\"collapse\":\"exact\"}") orelse {
        std.debug.print("ss_query failed: {s}\n", .{abi.ss_last_error()});
        return error.QueryFailed;
    };
    defer abi.ss_free(out);
    const parsed = try std.json.parseFromSlice(std.json.Value, a, std.mem.span(out), .{});
    defer parsed.deinit();
    const results = parsed.value.object.get("results").?.array.items;
    std.testing.expectEqual(@as(usize, 2), results.len) catch |err| {
        std.debug.print("{s}\n", .{std.mem.span(out)});
        return err;
    };
    var harbours: usize = 0;
    for (results) |result| {
        const path = result.object.get("citation").?.object.get("path").?.string;
        const also_in = result.object.get("also_in").?.array.items;
        if (std.mem.startsWith(u8, path, "a/harbour-")) {
            harbours += 1;
            try std.testing.expectEqual(@as(usize, 1), also_in.len);
            const named = also_in[0].object.get("path").?.string;
            try std.testing.expect(std.mem.startsWith(u8, named, "a/harbour-") and !std.mem.eql(u8, named, path));
        } else {
            try std.testing.expectEqualStrings("a/tide.md", path);
            try std.testing.expectEqual(@as(usize, 0), also_in.len);
        }
    }
    try std.testing.expectEqual(@as(usize, 1), harbours);
}

// ------------------------------------ the Test of 23 Dec 2026, findings 2 and 5

/// Two files with the same text; only the second by path is named for the
/// query's words, so it ranks first and has the higher document index.
const survivors = [_]File{
    .{ .root = "home", .path = "aa/note.md", .text = "# Note\n\nThe quibble gasket seals the lid.\n" },
    .{ .root = "home", .path = "zz/quibble-gasket.md", .text = "# Note\n\nThe quibble gasket seals the lid.\n" },
};

test "collapse: the copy kept is the best-ranked, not the first by document order" {
    var fixture = try Fixture.open(&survivors);
    defer fixture.close();
    for ([_][]const u8{ "content", "both" }) |field| {
        const a = std.testing.allocator;
        const plain = try std.fmt.allocPrint(a, "{{\"retrieval_mode\":\"lexical\",\"search_field\":\"{s}\"}}", .{field});
        defer a.free(plain);
        try fixture.expectLines("quibble gasket", 5, plain, "home/zz/quibble-gasket.md:1-3\nhome/aa/note.md:1-3\n");
        const exact = try std.fmt.allocPrint(a, "{{\"retrieval_mode\":\"lexical\",\"search_field\":\"{s}\",\"collapse\":\"exact\"}}", .{field});
        defer a.free(exact);
        try fixture.expectLines("quibble gasket", 5, exact, "home/zz/quibble-gasket.md:1-3 also[home:home/aa/note.md:1]\n");
    }
}

const gaskets = [_]File{
    .{ .root = "home", .path = "quibble-gasket.md", .text = "## One\n\nA quibble gasket for the lid.\n\n## Two\n\nA quibble gasket for the pan.\n\n## Three\n\nA quibble gasket for the urn, with a cord and a hook.\n" },
    .{ .root = "home", .path = "tins.md", .text = "# Tins\n\nOne tin has no lid.\n" },
};

test "per_file: an extra passage's score is its body score and its file's title part" {
    var fixture = try Fixture.open(&gaskets);
    defer fixture.close();
    const report = try fixture.raw("quibble gasket", 5, "{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"per_file\":3}");
    defer std.testing.allocator.free(report);
    const parsed = try std.json.parseFromSlice(std.json.Value, std.testing.allocator, report, .{});
    defer parsed.deinit();
    var extras: usize = 0;
    for (parsed.value.object.get("results").?.array.items) |result| {
        if (result.object.get("same_file_rank").?.integer == 1) continue;
        extras += 1;
        const ranking = result.object.get("ranking").?.object;
        const body = ranking.get("lexical").?.object.get("score").?.float;
        const title = ranking.get("title").?.object.get("score").?.float;
        try std.testing.expect(title > 0);
        try std.testing.expectApproxEqAbs(body + title, result.object.get("score").?.float, 0.0001);
    }
    try std.testing.expectEqual(@as(usize, 2), extras);
}

/// Four copies that rank above one other file: with `candidate_k` 2 that
/// file is found only by the deeper fetch.
const crowd = [_]File{
    .{ .root = "home", .path = "c1/gasket.md", .text = "gasket gasket gasket\n" },
    .{ .root = "home", .path = "c2/gasket.md", .text = "gasket gasket gasket\n" },
    .{ .root = "home", .path = "c3/gasket.md", .text = "gasket gasket gasket\n" },
    .{ .root = "home", .path = "c4/gasket.md", .text = "gasket gasket gasket\n" },
    .{ .root = "home", .path = "zz/spare gasket list for the old pantry shelf.md", .text = "One gasket among many other things kept on the shelf by the door.\n" },
};

test "collapse: a result found past candidate_k shows no rank" {
    var fixture = try Fixture.open(&crowd);
    defer fixture.close();
    for ([_]usize{ 2, 4, 10 }) |candidate_k| {
        const a = std.testing.allocator;
        const options = try std.fmt.allocPrint(a, "{{\"retrieval_mode\":\"lexical\",\"search_field\":\"both\",\"collapse\":\"exact\",\"candidate_k\":{d}}}", .{candidate_k});
        defer a.free(options);
        const report = try fixture.raw("gasket", 2, options);
        defer a.free(report);
        const parsed = try std.json.parseFromSlice(std.json.Value, a, report, .{});
        defer parsed.deinit();
        const results = parsed.value.object.get("results").?.array.items;
        try std.testing.expectEqual(@as(usize, 2), results.len);
        const ranking = results[1].object.get("ranking").?.object;
        for ([_][]const u8{ "lexical", "filename" }) |channel| {
            const rank = ranking.get(channel).?.object.get("rank").?;
            try std.testing.expect(ranking.get(channel).?.object.get("score").?.float > 0);
            std.testing.expectEqual(candidate_k < 5, rank == .null) catch |err| {
                std.debug.print("candidate_k {d}, {s}: {s}\n", .{ candidate_k, channel, report });
                return err;
            };
        }
    }
}

test "evidence by ids and the file list take neither per_file nor collapse" {
    var fixture = try Fixture.open(&survivors);
    defer fixture.close();
    for ([_][2][]const u8{ .{ "per_file", "2" }, .{ "collapse", "\"exact\"" } }) |field| {
        const name, const value = field;
        var buffer: [128]u8 = undefined;
        var words: [64]u8 = undefined;
        const refusal = try std.fmt.bufPrint(&words, "unknown field \"{s}\"", .{name});
        const ids = try std.fmt.bufPrintZ(&buffer, "{{\"ids\":[\"none\"],\"{s}\":{s}}}", .{ name, value });
        try std.testing.expect(abi.ss_evidence(fixture.handle, ids.ptr) == null);
        try std.testing.expect(std.mem.indexOf(u8, std.mem.span(abi.ss_last_error()), refusal) != null);
        const listing = try std.fmt.bufPrintZ(&buffer, "{{\"{s}\":{s}}}", .{ name, value });
        try std.testing.expect(abi.ss_list_files(fixture.handle, listing.ptr) == null);
        try std.testing.expect(std.mem.indexOf(u8, std.mem.span(abi.ss_last_error()), refusal) != null);
    }
    // Without them both calls answer.
    const found = abi.ss_evidence(fixture.handle, "{\"ids\":[\"none\"]}") orelse return error.EvidenceFailed;
    abi.ss_free(found);
    const listed = abi.ss_list_files(fixture.handle, "{}") orelse return error.ListFailed;
    abi.ss_free(listed);
}
