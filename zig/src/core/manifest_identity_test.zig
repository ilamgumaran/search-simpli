//! S6-T62 (ruling 8, SB4): `manifest.parseMeta` builds no tree of the file lists; it must accept
//! and refuse exactly what the tree parse of 0.13.19 did, with field-equal results. This file holds
//! a copy of that tree parse, and compares the two on a fixed corpus: hand-made inputs, every cut
//! of one meta (alone and closed), and 5,000 metas of a generator with a fixed seed, one in three
//! mutated at the token level. Each parse's scratch is `update_release_test.zig`'s `Counting`
//! (freed memory is filled with 0xAA), which must hold nothing after every parse.
const std = @import("std");
const manifest = @import("manifest.zig");
const release = @import("update_release_test.zig");

const Counting = release.Counting;
const Meta = manifest.Meta;
const ChunkerEntry = manifest.ChunkerEntry;
const RootEntry = manifest.RootEntry;
const PendingEntry = manifest.PendingEntry;

// ------------------------------------------------- the reference's own types ---

/// S6-T65 ruling 23: `T` with the same fields and no default values. The reference below writes
/// each of its four values through it, so a field added to one of those types and not given there
/// is a "missing struct field" at compile time, not a default that both sides hold.
fn Strict(comptime T: type) type {
    const fields = @typeInfo(T).@"struct".fields;
    var names: [fields.len][]const u8 = undefined;
    var types: [fields.len]type = undefined;
    for (fields, &names, &types) |field, *name, *Type| {
        name.* = field.name;
        Type.* = field.type;
    }
    return @Struct(.auto, null, &names, &types, &@splat(.{}));
}

fn real(comptime T: type, given: Strict(T)) T {
    var out: T = undefined;
    inline for (@typeInfo(T).@"struct".fields) |field| @field(out, field.name) = @field(given, field.name);
    return out;
}

// ------------------------------------------------- the tree parse of 0.13.19 ---

/// `manifest.parseMeta` at `7e5c6998` (package 0.13.19), the tree parse, copied with one change:
/// the scratch's backing is the argument `backing`.
fn parseMetaTree(allocator: std.mem.Allocator, backing: std.mem.Allocator, meta: []const u8) error{ OutOfMemory, InvalidMeta }!Meta {
    var scratch_state = std.heap.ArenaAllocator.init(backing);
    defer scratch_state.deinit();
    const scratch = scratch_state.allocator();
    // Query readers need the routing metadata, not the writer's potentially
    // large recovery state. Skip unknown values without building their trees.
    const Envelope = struct {
        manifest_meta: std.json.Value = .null,
        chunkers: std.json.Value = .null,
        roots: std.json.Value = .null,
        pending: ?std.json.Value = null,
        unchunked: ?std.json.Value = null,
        skipped: ?std.json.Value = null,
        readable: ?std.json.Value = null,
        source_section_version: std.json.Value = .{ .integer = 0 },
    };
    const envelope = std.json.parseFromSliceLeaky(Envelope, scratch, meta, .{ .ignore_unknown_fields = true }) catch |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        else => return error.InvalidMeta,
    };
    var object: std.json.ObjectMap = .empty;
    try object.put(scratch, "manifest_meta", envelope.manifest_meta);
    try object.put(scratch, "chunkers", envelope.chunkers);
    try object.put(scratch, "roots", envelope.roots);
    if (envelope.pending) |v| try object.put(scratch, "pending", v);
    if (envelope.unchunked) |v| try object.put(scratch, "unchunked", v);
    if (envelope.skipped) |v| try object.put(scratch, "skipped", v);
    try object.put(scratch, "source_section_version", envelope.source_section_version);
    const marker = object.get("manifest_meta") orelse return error.InvalidMeta;
    if (marker != .integer or marker.integer != 2) return error.InvalidMeta;
    const chunker_values = object.get("chunkers") orelse return error.InvalidMeta;
    if (chunker_values != .array) return error.InvalidMeta;
    const chunkers = try allocator.alloc(ChunkerEntry, chunker_values.array.items.len);
    for (chunker_values.array.items, chunkers) |item, *entry| {
        if (item != .object) return error.InvalidMeta;
        const id = item.object.get("id") orelse return error.InvalidMeta;
        const params = item.object.get("params") orelse return error.InvalidMeta;
        if (id != .string or id.string.len == 0 or params != .object) return error.InvalidMeta;
        entry.* = real(ChunkerEntry, .{
            .id = try allocator.dupe(u8, id.string),
            .max_chars = try positiveField(params.object, "max_chars"),
            .overlap_lines = try nonNegativeField(params.object, "overlap_lines"),
        });
    }
    const root_values = object.get("roots") orelse return error.InvalidMeta;
    if (root_values != .array) return error.InvalidMeta;
    const roots = try allocator.alloc(RootEntry, root_values.array.items.len);
    for (root_values.array.items, roots) |item, *entry| {
        if (item != .object) return error.InvalidMeta;
        const root_id = item.object.get("root_id") orelse return error.InvalidMeta;
        const label = item.object.get("label") orelse return error.InvalidMeta;
        const kind = item.object.get("kind") orelse return error.InvalidMeta;
        if (root_id != .string or root_id.string.len == 0 or label != .string or kind != .string) return error.InvalidMeta;
        const retain = item.object.get("retain_source") orelse std.json.Value{ .bool = false };
        if (retain != .bool) return error.InvalidMeta;
        const origin = item.object.get("origin") orelse std.json.Value{ .string = "folder" };
        if (origin != .string or origin.string.len == 0) return error.InvalidMeta;
        entry.* = real(RootEntry, .{
            .root_id = try allocator.dupe(u8, root_id.string),
            .label = try allocator.dupe(u8, label.string),
            .kind = try allocator.dupe(u8, kind.string),
            .required_labels = try parseLabels(allocator, item.object.get("required_labels")),
            .retain_source = retain.bool,
            .origin = try allocator.dupe(u8, origin.string),
        });
    }
    for (roots, 0..) |root, index| {
        for (roots[0..index]) |earlier| if (std.mem.eql(u8, earlier.root_id, root.root_id)) return error.InvalidMeta;
    }
    const pending = try parseFileList(allocator, object.get("pending"));
    const unchunked = try parseFileList(allocator, object.get("unchunked"));
    const skipped = try parseFileList(allocator, object.get("skipped"));
    const source_version = object.get("source_section_version") orelse std.json.Value{ .integer = 0 };
    // S6-T7: 2 is `HYBSRC02`.
    if (source_version != .integer or source_version.integer < 0 or source_version.integer > 2) return error.InvalidMeta;
    // S6-T65: the two fields the 0.13.19 parse did not have, worked out here by a different
    // route than the product's scanner: one struct parse refuses `profile` given twice, and
    // another, with the last key winning, holds its value.
    const Skipped = struct {
        pub fn jsonParse(_: std.mem.Allocator, source: anytype, _: std.json.ParseOptions) !@This() {
            try source.skipValue();
            return .{};
        }
    };
    const Once = struct { profile: ?Skipped = null };
    const repeated = if (std.json.parseFromSliceLeaky(Once, scratch, meta, .{ .ignore_unknown_fields = true })) |_| false else |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        error.DuplicateField => true,
        else => return error.InvalidMeta,
    };
    // `number_string` "absent" is what no JSON text parses to: the key is not there.
    const Last = struct { profile: std.json.Value = .{ .number_string = "absent" } };
    const last = std.json.parseFromSliceLeaky(Last, scratch, meta, .{ .ignore_unknown_fields = true, .duplicate_field_behavior = .use_last }) catch |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        else => return error.InvalidMeta,
    };
    const absent = last.profile == .number_string and std.mem.eql(u8, last.profile.number_string, "absent");
    return real(Meta, .{
        .profile_value = if (absent) null else try std.json.Stringify.valueAlloc(allocator, last.profile, .{}),
        .profile_repeated = repeated,
        .chunkers = chunkers,
        .roots = roots,
        .source_section_version = @intCast(source_version.integer),
        .pending = pending,
        .unchunked = unchunked,
        .skipped = skipped,
        // A shape this reader does not know is read as no rule: the key is
        // descriptive, never needed to open or update the index.
        .readable = if (envelope.readable) |value| switch (value) {
            .object => |object_value| if (object_value.get("id")) |id| switch (id) {
                .string => |text| try allocator.dupe(u8, text),
                else => null,
            } else null,
            else => null,
        } else null,
    });
}

fn parseFileList(allocator: std.mem.Allocator, value: ?std.json.Value) error{ OutOfMemory, InvalidMeta }![]PendingEntry {
    var entries: []PendingEntry = &.{};
    if (value) |list| {
        if (list != .array) return error.InvalidMeta;
        entries = try allocator.alloc(PendingEntry, list.array.items.len);
        for (list.array.items, entries) |item, *entry| {
            if (item != .object) return error.InvalidMeta;
            const root_id = item.object.get("root_id") orelse return error.InvalidMeta;
            const path = item.object.get("path") orelse return error.InvalidMeta;
            if (root_id != .string or path != .string or path.string.len == 0) return error.InvalidMeta;
            const size_value = item.object.get("size") orelse std.json.Value.null;
            const size: ?u64 = switch (size_value) {
                .null => null,
                .integer => |n| std.math.cast(u64, n) orelse return error.InvalidMeta,
                else => return error.InvalidMeta,
            };
            entry.* = real(PendingEntry, .{
                .root_id = try allocator.dupe(u8, root_id.string),
                .path = try allocator.dupe(u8, path.string),
                .size = size,
                .required_labels = try parseLabels(allocator, item.object.get("required_labels")),
                .reason = if (item.object.get("reason")) |r| (if (r == .string) try allocator.dupe(u8, r.string) else return error.InvalidMeta) else null,
            });
        }
    }
    return entries;
}

fn parseLabels(allocator: std.mem.Allocator, value: ?std.json.Value) error{ OutOfMemory, InvalidMeta }![]const []const u8 {
    const present = value orelse return &.{};
    if (present != .array) return error.InvalidMeta;
    const labels = try allocator.alloc([]const u8, present.array.items.len);
    for (present.array.items, labels) |item, *label| {
        if (item != .string or item.string.len == 0) return error.InvalidMeta;
        label.* = try allocator.dupe(u8, item.string);
    }
    return labels;
}

fn positiveField(object: std.json.ObjectMap, name: []const u8) error{InvalidMeta}!usize {
    const value = try nonNegativeField(object, name);
    if (value == 0) return error.InvalidMeta;
    return value;
}

fn nonNegativeField(object: std.json.ObjectMap, name: []const u8) error{InvalidMeta}!usize {
    const value = object.get(name) orelse return error.InvalidMeta;
    if (value != .integer or value.integer < 0) return error.InvalidMeta;
    return std.math.cast(usize, value.integer) orelse error.InvalidMeta;
}

// ------------------------------------------------------------ the comparison ---

/// S6-T65: `same` walks every field of `Meta`, and the reference above fills each one. A field
/// added later must be named here, which is where its reference value is to be given above:
/// until then this does not compile.
const compared_fields = [_][]const u8{ "chunkers", "roots", "source_section_version", "pending", "unchunked", "skipped", "readable", "profile_value", "profile_repeated" };

comptime {
    const fields = @typeInfo(Meta).@"struct".fields;
    if (fields.len != compared_fields.len) @compileError("Meta has a field the identity test does not compare");
    for (fields, compared_fields) |field, name| {
        if (!std.mem.eql(u8, field.name, name)) @compileError("Meta's fields differ from those the identity test compares: " ++ field.name);
    }
}

/// The `profile` value's text written again as `std.json.Value` writes it, so that the product's
/// slice of `meta` and the reference's tree can be compared byte for byte.
fn canonical(allocator: std.mem.Allocator, text: []const u8) ![]const u8 {
    const value = try std.json.parseFromSliceLeaky(std.json.Value, allocator, text, .{ .duplicate_field_behavior = .use_last });
    return std.json.Stringify.valueAlloc(allocator, value, .{});
}

/// Field-equal, by a walk over every field of the type (no field is named here).
fn same(a: anytype, b: @TypeOf(a)) bool {
    switch (@typeInfo(@TypeOf(a))) {
        .@"struct" => |info| {
            inline for (info.fields) |field| if (!same(@field(a, field.name), @field(b, field.name))) return false;
            return true;
        },
        .pointer => |info| {
            comptime std.debug.assert(info.size == .slice);
            if (a.len != b.len) return false;
            for (a, b) |x, y| if (!same(x, y)) return false;
            return true;
        },
        .optional => {
            if (a == null or b == null) return a == null and b == null;
            return same(a.?, b.?);
        },
        .int, .bool => return a == b,
        else => @compileError("a field this walk does not compare: " ++ @typeName(@TypeOf(a))),
    }
}

const Counts = struct { inputs: usize = 0, parsed: usize = 0, refused: usize = 0 };

/// Parse `text` both ways and require the same outcome; each scratch is empty afterwards.
fn compare(counts: *Counts, text: []const u8) !void {
    var tree_scratch: Counting = .{ .backing = std.testing.allocator };
    var new_scratch: Counting = .{ .backing = std.testing.allocator };
    var tree_arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer tree_arena.deinit();
    var new_arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer new_arena.deinit();
    const want = parseMetaTree(tree_arena.allocator(), tree_scratch.allocator(), text);
    manifest.test_scratch_allocator = new_scratch.allocator();
    defer manifest.test_scratch_allocator = null;
    const got = manifest.parseMeta(new_arena.allocator(), text);
    errdefer std.debug.print("S6-T62 identity: the input was {d} bytes: {s}\n", .{ text.len, text[0..@min(text.len, 600)] });
    try std.testing.expectEqual(@as(usize, 0), tree_scratch.live_allocs);
    try std.testing.expectEqual(@as(usize, 0), new_scratch.live_allocs);
    counts.inputs += 1;
    if (want) |w| {
        var g = got catch return error.TheNewParseRefusesWhatTheTreeAccepts;
        if (g.profile_value) |value| g.profile_value = try canonical(new_arena.allocator(), value);
        if (!same(w, g)) return error.TheResultsDiffer;
        counts.parsed += 1;
    } else |refusal| {
        if (got) |_| return error.TheNewParseAcceptsWhatTheTreeRefuses else |other| try std.testing.expectEqual(refusal, other);
        counts.refused += 1;
    }
}

// ------------------------------------------------------------ hand-made inputs ---

const marker_member = "\"manifest_meta\":2";
const base = marker_member ++ ",\"chunkers\":[],\"roots\":[]";
const one_entry = "{\"root_id\":\"a\",\"path\":\"x\"}";
const one_list = "[" ++ one_entry ++ "]";
const one_root = "[{\"root_id\":\"a\",\"label\":\"A\",\"kind\":\"host\"}]";
const one_chunker = "[{\"id\":\"c\",\"params\":{\"max_chars\":9,\"overlap_lines\":0}}]";

fn top(comptime members: []const u8) []const u8 {
    return "{" ++ base ++ "," ++ members ++ "}";
}

/// A list element: `members` inside one object of the pending list.
fn element(comptime members: []const u8) []const u8 {
    return top("\"pending\":[{" ++ members ++ "}]");
}

fn sized(comptime literal: []const u8) []const u8 {
    return element("\"root_id\":\"a\",\"path\":\"x\",\"size\":" ++ literal);
}

fn pathed(comptime literal: []const u8) []const u8 {
    return element("\"root_id\":\"a\",\"path\":\"" ++ literal ++ "\"");
}

/// A known top-level key given twice, in each combination with `null`, and once as `null` alone.
fn twice(comptime key: []const u8, comptime value: []const u8) [5][]const u8 {
    const k = "\"" ++ key ++ "\":";
    const others = if (std.mem.eql(u8, key, "chunkers")) "\"roots\":[]," ++ marker_member ++ "," else if (std.mem.eql(u8, key, "roots")) "\"chunkers\":[]," ++ marker_member ++ "," else if (std.mem.eql(u8, key, "manifest_meta")) "\"chunkers\":[],\"roots\":[]," else base ++ ",";
    return .{
        "{" ++ others ++ k ++ value ++ "," ++ k ++ value ++ "}",
        "{" ++ others ++ k ++ value ++ "," ++ k ++ "null}",
        "{" ++ others ++ k ++ "null," ++ k ++ value ++ "}",
        "{" ++ others ++ k ++ "null," ++ k ++ "null}",
        "{" ++ others ++ k ++ "null}",
    };
}

const hand_made = twice("manifest_meta", "2") ++
    twice("chunkers", one_chunker) ++
    twice("roots", one_root) ++
    twice("pending", one_list) ++
    twice("unchunked", one_list) ++
    twice("skipped", one_list) ++
    twice("readable", "{\"id\":\"text-sniff-v1\"}") ++
    twice("source_section_version", "1") ++
    [_][]const u8{
        // A key twice inside an element, a root, a chunker, `readable`.
        element("\"root_id\":\"a\",\"root_id\":\"a\",\"path\":\"x\""),
        element("\"root_id\":\"a\",\"path\":\"x\",\"path\":\"y\""),
        element("\"root_id\":\"a\",\"path\":\"x\",\"size\":1,\"size\":null"),
        element("\"root_id\":\"a\",\"path\":\"x\",\"required_labels\":[],\"required_labels\":[\"l\"]"),
        element("\"root_id\":\"a\",\"path\":\"x\",\"reason\":\"r\",\"reason\":\"r\""),
        element("\"root_id\":\"a\",\"path\":\"x\",\"other\":1,\"other\":2"),
        element("\"root_id\":\"a\",\"path\":\"x\",\"other\":{\"k\":1,\"k\":2}"),
        top("\"readable\":{\"id\":\"a\",\"id\":\"b\"}"),
        "{" ++ marker_member ++ ",\"chunkers\":[],\"roots\":[{\"root_id\":\"a\",\"label\":\"A\",\"kind\":\"k\",\"kind\":\"k\"}]}",
        "{" ++ marker_member ++ ",\"chunkers\":[{\"id\":\"c\",\"params\":{\"max_chars\":9,\"max_chars\":9,\"overlap_lines\":0}}],\"roots\":[]}",
        // Unknown keys of every shape, twice and nested.
        top("\"x\":1"),
        top("\"x\":\"s\""),
        top("\"x\":true"),
        top("\"x\":null"),
        top("\"x\":[]"),
        top("\"x\":{}"),
        top("\"x\":[1,[2,[3,{\"a\":[]}]]]"),
        top("\"x\":{\"a\":{\"a\":1,\"a\":2}}"),
        top("\"x\":1,\"x\":{},\"x\":null"),
        top("\"x\":1.5e99999"),
        top("\"x\":\"\\ud800\""),
        top("\"x\":[1,]"),
        top("\"x\":{,}"),
        top("\"x\":tru"),
        element("\"root_id\":\"a\",\"path\":\"x\",\"unknown\":{\"deep\":[[[{}]]]}"),
        // Escaped keys, at both levels.
        top("\"pend\\u0069ng\":" ++ one_list),
        top("\"pending\":[],\"pend\\u0069ng\":[]"),
        "{\"manifest\\u005fmeta\":2,\"chunk\\u0065rs\":[],\"r\\u006fots\":[]}",
        element("\"root\\u005fid\":\"a\",\"p\\u0061th\":\"x\""),
        element("\"root_id\":\"a\",\"path\":\"x\",\"p\\u0061th\":\"y\""),
        // Near names.
        top("\"Pending\":[{}]"),
        top("\"pending \":[{}]"),
        top("\"pendin\":[{}]"),
        top("\"pendings\":[{}]"),
        top("\"pending\\u0000\":[{}]"),
        top("\"\":1"),
        element("\"root_id\":\"a\",\"Path\":\"x\""),
        element("\"root_id\":\"a\",\"path \":\"x\""),
        // The kinds of `size`.
        sized("1"),
        sized("0"),
        sized("-0"),
        sized("-1"),
        sized("1.0"),
        sized("1.5"),
        sized("-0.0"),
        sized("1e3"),
        sized("1E3"),
        sized("1e400"),
        sized("007"),
        sized("00"),
        sized("+1"),
        sized("1."),
        sized(".5"),
        sized("9223372036854775807"),
        sized("9223372036854775808"),
        sized("18446744073709551615"),
        sized("123456789012345678901234567890"),
        sized("-9223372036854775809"),
        sized("\"5\""),
        sized("true"),
        sized("null"),
        sized("[]"),
        sized("{}"),
        sized("NaN"),
        sized("Infinity"),
        // Surrogates: lone, paired, doubled.
        pathed("\\ud800"),
        pathed("\\udc00"),
        pathed("\\ud83d\\ude00"),
        pathed("\\ud800\\ud800"),
        pathed("\\udc00\\ud800"),
        pathed("\\ud800x"),
        pathed("\\u0000"),
        pathed("\\u00"),
        pathed("\\q"),
        // Control bytes, raw and escaped.
        pathed("\x01"),
        pathed("\x1f"),
        pathed("\t"),
        pathed("\n"),
        pathed("\x00"),
        pathed("\x7f"),
        pathed("\\t\\n\\/\\b\\f\\r\\\"\\\\"),
        // Invalid UTF-8.
        pathed("\xc0\xaf"),
        pathed("\xed\xa0\x80"),
        pathed("\xf4\x90\x80\x80"),
        pathed("\xff"),
        pathed("\xc3"),
        pathed("\xe0\x80\x80"),
        pathed("\x80"),
        pathed("caf\xc3\xa9 \xe0\xae\x95"),
        top("\"\xff\":1"),
        // Empty strings.
        pathed(""),
        element("\"root_id\":\"\",\"path\":\"x\""),
        element("\"root_id\":\"a\",\"path\":\"x\",\"reason\":\"\""),
        element("\"root_id\":\"a\",\"path\":\"x\",\"required_labels\":[\"\"]"),
        "{" ++ marker_member ++ ",\"chunkers\":[{\"id\":\"\",\"params\":{\"max_chars\":9,\"overlap_lines\":0}}],\"roots\":[]}",
        "{" ++ marker_member ++ ",\"chunkers\":[],\"roots\":[{\"root_id\":\"a\",\"label\":\"\",\"kind\":\"\",\"origin\":\"\"}]}",
        // `null` and wrong types in each position.
        element("\"root_id\":null,\"path\":\"x\""),
        element("\"root_id\":5,\"path\":\"x\""),
        element("\"root_id\":\"a\",\"path\":null"),
        element("\"root_id\":\"a\",\"path\":[\"x\"]"),
        element("\"root_id\":\"a\""),
        element("\"path\":\"x\""),
        element(""),
        element("\"root_id\":\"a\",\"path\":\"x\",\"required_labels\":null"),
        element("\"root_id\":\"a\",\"path\":\"x\",\"required_labels\":\"l\""),
        element("\"root_id\":\"a\",\"path\":\"x\",\"required_labels\":[null]"),
        element("\"root_id\":\"a\",\"path\":\"x\",\"required_labels\":[1]"),
        element("\"root_id\":\"a\",\"path\":\"x\",\"reason\":null"),
        element("\"root_id\":\"a\",\"path\":\"x\",\"reason\":5"),
        top("\"pending\":5"),
        top("\"pending\":\"x\""),
        top("\"pending\":{}"),
        top("\"pending\":true"),
        top("\"unchunked\":{}"),
        top("\"skipped\":0"),
        top("\"pending\":[null]"),
        top("\"pending\":[5]"),
        top("\"pending\":[\"x\"]"),
        top("\"pending\":[[]]"),
        top("\"readable\":5"),
        top("\"readable\":{}"),
        top("\"readable\":{\"id\":5}"),
        top("\"readable\":[]"),
        top("\"source_section_version\":3"),
        top("\"source_section_version\":-1"),
        top("\"source_section_version\":2.0"),
        top("\"source_section_version\":\"1\""),
        "{\"manifest_meta\":\"2\",\"chunkers\":[],\"roots\":[]}",
        "{\"manifest_meta\":3,\"chunkers\":[],\"roots\":[]}",
        "{\"manifest_meta\":2.0,\"chunkers\":[],\"roots\":[]}",
        "{\"manifest_meta\":2,\"chunkers\":{},\"roots\":[]}",
        "{\"manifest_meta\":2,\"chunkers\":[],\"roots\":null}",
        "{\"manifest_meta\":2,\"chunkers\":[],\"roots\":" ++ one_root ++ "," ++ "\"x\":0}",
        "{\"manifest_meta\":2,\"chunkers\":[],\"roots\":[{\"root_id\":\"a\",\"label\":\"A\",\"kind\":\"k\"},{\"root_id\":\"a\",\"label\":\"B\",\"kind\":\"k\"}]}",
        // Trailing and leading commas, missing punctuation.
        top("\"pending\":[" ++ one_entry ++ ",]"),
        top("\"pending\":[," ++ one_entry ++ "]"),
        top("\"pending\":[" ++ one_entry ++ ",," ++ one_entry ++ "]"),
        top("\"pending\":[" ++ one_entry ++ " " ++ one_entry ++ "]"),
        top("\"pending\":[,]"),
        top("\"pending\":[] ,"),
        element("\"root_id\":\"a\",\"path\":\"x\","),
        element(",\"root_id\":\"a\",\"path\":\"x\""),
        element("\"root_id\" \"a\""),
        "{" ++ base ++ ",}",
        "{," ++ base ++ "}",
        // The top-level shapes.
        "",
        " ",
        "null",
        "true",
        "5",
        "\"s\"",
        "[]",
        "[" ++ "{" ++ base ++ "}]",
        "{}",
        "{",
        "}",
        "{\"manifest_meta\"",
        "{\"manifest_meta\":",
        "{}{}",
        "{" ++ base ++ "}{}",
        "{" ++ base ++ "} x",
        "{" ++ base ++ "}]",
        "{" ++ base ++ "},",
        "{" ++ base ++ "}\x00",
        " \r\n\t{" ++ base ++ "} \r\n\t",
        "\xef\xbb\xbf{" ++ base ++ "}",
        "{" ++ base ++ "\x0c}",
        "{1:2}",
        "{" ++ base ++ "}",
        "{\"chunkers\":[],\"roots\":[]}",
    };

/// Inputs too long to be literals: deep nesting in each place, a long path, a long list.
fn longOnes(a: std.mem.Allocator) ![]const []const u8 {
    var all = std.ArrayList([]const u8).empty;
    for ([_]usize{ 1_000, 100_000 }) |depth| {
        for ([_][]const u8{ "[", "{\"a\":" }) |open| {
            var nest = std.ArrayList(u8).empty;
            for (0..depth) |_| try nest.appendSlice(a, open);
            try nest.appendSlice(a, "1");
            for (0..depth) |_| try nest.append(a, if (open[0] == '[') ']' else '}');
            const n = nest.items;
            for ([_][]const u8{ "\"x\"", "\"readable\"", "\"source_section_version\"", "\"manifest_meta\"" }) |key| {
                try all.append(a, try std.fmt.allocPrint(a, "{{" ++ base ++ ",{s}:{s}}}", .{ key, n }));
            }
            try all.append(a, try std.fmt.allocPrint(a, "{{" ++ base ++ ",\"pending\":[{{\"root_id\":\"a\",\"path\":\"x\",\"u\":{s}}}]}}", .{n}));
            try all.append(a, try std.fmt.allocPrint(a, "{{" ++ base ++ ",\"pending\":[{s}]}}", .{n}));
            try all.append(a, try std.fmt.allocPrint(a, "{s}", .{n}));
        }
    }
    const long = try a.alloc(u8, 100_000);
    @memset(long, 'p');
    try all.append(a, try std.fmt.allocPrint(a, "{{" ++ base ++ ",\"pending\":[{{\"root_id\":\"a\",\"path\":\"{s}\"}}]}}", .{long}));
    // S6-T62 ruling 19: a string longer than `std.json`'s own default limit (4 MiB), plain (a slice of
    // the input) and with an escape (copied by the scanner), so that a limit below the input's length shows.
    const longer = try a.alloc(u8, std.json.default_max_value_len + 100);
    @memset(longer, 'q');
    try all.append(a, try std.fmt.allocPrint(a, "{{" ++ base ++ ",\"pending\":[{{\"root_id\":\"a\",\"path\":\"{s}\"}}]}}", .{longer}));
    try all.append(a, try std.fmt.allocPrint(a, "{{" ++ base ++ ",\"pending\":[{{\"root_id\":\"a\",\"path\":\"{s}\\n\"}}]}}", .{longer}));
    var many = std.ArrayList(u8).empty;
    try many.appendSlice(a, "{" ++ base ++ ",\"skipped\":[");
    for (0..3_000) |n| try many.print(a, "{s}{{\"root_id\":\"a\",\"path\":\"p{d}\",\"size\":{d},\"reason\":\"unreadable\"}}", .{ if (n == 0) "" else ",", n, n });
    try many.appendSlice(a, "]}");
    try all.append(a, many.items);
    return all.items;
}

// ------------------------------------------------------------------ the cuts ---

fn cutMeta(a: std.mem.Allocator) ![]const u8 {
    const labels = [_][]const u8{ "l \"q\"", "caf\u{e9}" };
    const entries = [_]PendingEntry{
        .{ .root_id = "root-one", .path = "a/b \\ \t\u{1}.txt", .size = 12, .required_labels = &labels },
        .{ .root_id = "root-one", .path = "\u{b95}\u{bb2}\u{bc8}.md", .size = null },
    };
    const skipped = [_]PendingEntry{.{ .root_id = "root-one", .path = "big.bin", .size = 1 << 40, .reason = "too_large" }};
    const roots = [_]RootEntry{.{ .root_id = "root-one", .label = "One", .kind = "host", .required_labels = &labels, .retain_source = true, .origin = "host" }};
    const chunkers = [_]ChunkerEntry{.{ .id = "line-window-v1", .max_chars = 1600, .overlap_lines = 3 }};
    const plain = try manifest.writeMetaPending(a, &chunkers, &roots, entries[0..], entries[1..], &skipped, 2, true);
    return manifest.withProfileMeta(a, plain, .{ .file = "profile-3.hybprf", .bytes = 77, .checksum = 0x1234abcd });
}

// ------------------------------------------------------------- the generator ---

const Generator = struct {
    random: std.Random,
    a: std.mem.Allocator,
    out: std.ArrayList(u8) = .empty,

    fn chance(g: *Generator, percent: u32) bool {
        return g.random.uintLessThan(u32, 100) < percent;
    }

    fn pick(g: *Generator, choices: []const []const u8) []const u8 {
        return choices[g.random.uintLessThan(usize, choices.len)];
    }

    fn put(g: *Generator, text: []const u8) !void {
        try g.out.appendSlice(g.a, text);
    }

    fn space(g: *Generator) !void {
        if (g.chance(4)) try g.put(g.pick(&.{ " ", "\n", "\t", "\r", "  " }));
        if (g.random.uintLessThan(u32, 2000) == 0) try g.put(g.pick(&.{ "\x0c", "\x0b", "/**/" }));
    }

    fn comma(g: *Generator, first: *bool) !void {
        if (!first.*) try g.put(",");
        first.* = false;
        try g.space();
    }

    /// One character of a string: mostly ASCII; escapes, UTF-8 valid and, rarely, not.
    fn character(g: *Generator) !void {
        if (g.chance(75)) return g.out.append(g.a, "abcdefgh ./-_"[g.random.uintLessThan(usize, 13)]);
        if (g.chance(60)) return g.put(g.pick(&.{ "\\\"", "\\\\", "\\/", "\\n", "\\t", "\\u0041", "\\u00e9", "\\ud83d\\ude00", "\xc3\xa9", "\xe0\xae\x95", "\xf0\x9f\x98\x80", "\x7f" }));
        if (g.chance(1)) return g.put(g.pick(&.{ "\\u0000", "\\ud800", "\\udc00", "\x01", "\xff", "\xc0\xaf", "\xed\xa0\x80", "\\q", "\"" }));
        try g.put("z");
    }

    fn string(g: *Generator) !void {
        try g.put("\"");
        if (!g.chance(1)) {
            for (0..1 + g.random.uintLessThan(usize, 5)) |_| try g.character();
        }
        try g.put("\"");
    }

    fn number(g: *Generator) !void {
        if (g.chance(95)) return g.out.print(g.a, "{d}", .{g.random.uintLessThan(u32, 5000)});
        try g.put(g.pick(&.{ "0", "1", "2", "-0", "-1", "1.0", "0.5", "-0.0", "1e3", "1E+3", "1e-3", "1e400", "007", "01", "+1", "1.", ".1", "9223372036854775807", "9223372036854775808", "18446744073709551615", "18446744073709551616", "-9223372036854775808", "123456789012345678901234567890", "2.0", "3", "4", "65536", "4294967296", "-", "0x1", "NaN", "Infinity", "- 1", "1_000", "2e0", "0e0", "100000" }));
    }

    /// A value of any shape, a few levels deep.
    fn any(g: *Generator, depth: usize) !void {
        switch (g.random.uintLessThan(u32, if (depth < 3) 7 else 5)) {
            0 => try g.string(),
            1 => try g.number(),
            2 => try g.put(g.pick(&.{ "null", "true", "false" })),
            3 => try g.put("[]"),
            4 => try g.put("{}"),
            5 => {
                try g.put("[");
                var first = true;
                for (0..g.random.uintLessThan(usize, 3)) |_| {
                    try g.comma(&first);
                    try g.any(depth + 1);
                }
                try g.put("]");
            },
            else => {
                try g.put("{");
                var first = true;
                for (0..g.random.uintLessThan(usize, 3)) |_| {
                    try g.comma(&first);
                    try g.put(g.pick(&.{ "\"a\"", "\"b\"", "\"id\"", "\"a\"" }));
                    try g.put(":");
                    try g.any(depth + 1);
                }
                try g.put("}");
            },
        }
    }

    /// `"name":`, the name sometimes escaped, rarely a near name.
    fn key(g: *Generator, name: []const u8) !void {
        try g.put("\"");
        if (g.random.uintLessThan(u32, 30) == 0) {
            const at = g.random.uintLessThan(usize, name.len);
            try g.out.print(g.a, "{s}\\u{x:0>4}{s}", .{ name[0..at], name[at], name[at + 1 ..] });
        } else if (g.random.uintLessThan(u32, 150) == 0) {
            try g.put(name[0 .. name.len - 1]);
            try g.put(g.pick(&.{ "", " ", "S" }));
        } else try g.put(name);
        try g.put("\"");
        try g.space();
        try g.put(":");
        try g.space();
    }

    fn labelList(g: *Generator) !void {
        if (g.chance(1)) return g.any(0);
        try g.put("[");
        var first = true;
        for (0..g.random.uintLessThan(usize, 3)) |_| {
            try g.comma(&first);
            if (g.chance(1)) try g.any(0) else try g.string();
        }
        try g.put("]");
    }

    fn stringOrAny(g: *Generator) !void {
        if (g.chance(1)) try g.any(0) else try g.string();
    }

    fn numberOrAny(g: *Generator) !void {
        if (g.chance(1)) try g.any(0) else try g.number();
    }

    const Field = enum { root_id, path, size, required_labels, reason, label, kind, retain_source, origin, id, params, unknown };

    fn field(g: *Generator, first: *bool, f: Field) !void {
        try g.comma(first);
        try g.key(if (f == .unknown) g.pick(&.{ "extra", "x", "ignored" }) else @tagName(f));
        switch (f) {
            .root_id, .path, .label, .kind, .origin, .id, .reason => try g.stringOrAny(),
            .size => if (g.chance(10)) try g.put("null") else try g.numberOrAny(),
            .required_labels => try g.labelList(),
            .retain_source => if (g.chance(5)) try g.any(0) else try g.put(g.pick(&.{ "true", "false" })),
            .params => if (g.chance(3)) try g.any(0) else {
                try g.put("{");
                var inner = true;
                for ([_][]const u8{ "max_chars", "overlap_lines" }) |name| {
                    if (g.chance(2)) continue;
                    try g.comma(&inner);
                    try g.key(name);
                    try g.numberOrAny();
                    if (g.chance(1)) {
                        try g.comma(&inner);
                        try g.key(name);
                        try g.number();
                    }
                }
                try g.put("}");
            },
            .unknown => try g.any(0),
        }
    }

    /// An object of the fields, in a random order, some left out, some twice.
    fn object(g: *Generator, fields: []const Field) !void {
        if (g.chance(1)) return g.any(0);
        var order: [8]Field = undefined;
        @memcpy(order[0..fields.len], fields);
        g.random.shuffle(Field, order[0..fields.len]);
        try g.put("{");
        var first = true;
        for (order[0..fields.len]) |f| {
            if (g.random.uintLessThan(u32, 100) == 0) continue;
            try g.field(&first, f);
            if (g.random.uintLessThan(u32, 200) == 0) try g.field(&first, f);
        }
        if (g.chance(6)) try g.field(&first, .unknown);
        try g.space();
        try g.put("}");
    }

    fn array(g: *Generator, max: usize, fields: []const Field) !void {
        if (g.chance(1)) return g.any(0);
        try g.put("[");
        var first = true;
        for (0..g.random.uintLessThan(usize, max + 1)) |_| {
            try g.comma(&first);
            try g.object(fields);
        }
        try g.space();
        try g.put("]");
    }

    fn member(g: *Generator, first: *bool, name: []const u8) !void {
        try g.comma(first);
        try g.key(name);
        if (std.mem.eql(u8, name, "manifest_meta")) {
            try g.put(if (g.chance(97)) "2" else g.pick(&.{ "1", "3", "2.0", "\"2\"", "null", "-2" }));
        } else if (std.mem.eql(u8, name, "chunkers")) {
            try g.array(2, &.{ .id, .params });
        } else if (std.mem.eql(u8, name, "roots")) {
            try g.array(2, &.{ .root_id, .label, .kind, .required_labels, .retain_source, .origin });
        } else if (std.mem.eql(u8, name, "readable")) {
            if (g.chance(60)) {
                try g.put("{\"id\":");
                try g.stringOrAny();
                try g.put(",\"head_bytes\":8192}");
            } else try g.any(0);
        } else if (std.mem.eql(u8, name, "source_section_version")) {
            try g.put(if (g.chance(92)) g.pick(&.{ "0", "1", "2" }) else g.pick(&.{ "3", "-1", "1.0", "null", "\"1\"" }));
        } else if (g.chance(4)) {
            if (g.chance(50)) try g.put("null") else try g.any(0);
        } else try g.array(4, &.{ .root_id, .path, .size, .required_labels, .reason });
    }

    /// One `meta`: every known key present or not, in any order, some twice, unknown keys between.
    fn meta(g: *Generator) ![]const u8 {
        var names = [_][]const u8{ "manifest_meta", "chunkers", "roots", "pending", "unchunked", "skipped", "readable", "source_section_version" };
        g.random.shuffle([]const u8, &names);
        g.out.clearRetainingCapacity();
        try g.space();
        try g.put("{");
        var first = true;
        for (names) |name| {
            const required = std.mem.eql(u8, name, "manifest_meta") or std.mem.eql(u8, name, "chunkers") or std.mem.eql(u8, name, "roots");
            if (g.chance(if (required) 1 else 30)) continue;
            try g.member(&first, name);
            if (g.chance(1)) try g.member(&first, name);
            if (g.chance(4)) {
                try g.comma(&first);
                try g.key(g.pick(&.{ "profile", "note", "x" }));
                try g.any(0);
            }
        }
        try g.space();
        try g.put("}");
        try g.space();
        return g.out.items;
    }

    /// A token-level mutation: a cut, a structural character removed or doubled, the whole wrapped,
    /// bytes before or after, a colon and a comma traded, a closing bracket of the other kind.
    fn mutate(g: *Generator, text: []const u8) ![]const u8 {
        var out = std.ArrayList(u8).empty;
        try out.appendSlice(g.a, text);
        if (out.items.len == 0) return out.items;
        var structural = std.ArrayList(usize).empty;
        for (out.items, 0..) |c, i| if (std.mem.indexOfScalar(u8, "{}[],:\"", c) != null) try structural.append(g.a, i);
        const at: usize = if (structural.items.len == 0) 0 else structural.items[g.random.uintLessThan(usize, structural.items.len)];
        switch (g.random.uintLessThan(u32, 7)) {
            0 => out.items.len = g.random.uintLessThan(usize, out.items.len),
            1 => _ = out.orderedRemove(at),
            2 => try out.insert(g.a, at, out.items[at]),
            3 => {
                try out.insert(g.a, 0, if (g.chance(50)) '[' else '{');
                try out.append(g.a, if (g.chance(50)) ']' else '}');
            },
            4 => if (g.chance(50)) {
                try out.insertSlice(g.a, 0, g.pick(&.{ "x", "1", ",", "{}", " " }));
            } else try out.appendSlice(g.a, g.pick(&.{ "x", "1", ",", "{}", "}", "]", "\x00" })),
            5 => out.items[at] = switch (out.items[at]) {
                ':' => ',',
                ',' => ':',
                else => ':',
            },
            else => out.items[at] = switch (out.items[at]) {
                '}' => ']',
                ']' => '}',
                else => ']',
            },
        }
        return out.items;
    }
};

// ------------------------------------------------------------------- the test ---

test "S6-T62 ruling 8: the parse and the tree parse of 0.13.19 accept and refuse the same, with equal results" {
    var corpus = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer corpus.deinit();
    const a = corpus.allocator();
    var hand: Counts = .{};
    for (hand_made) |text| try compare(&hand, text);
    for (try longOnes(a)) |text| try compare(&hand, text);
    try std.testing.expect(hand.inputs >= 100);

    var cuts: Counts = .{};
    const whole = try cutMeta(a);
    for (0..whole.len + 1) |length| {
        try compare(&cuts, whole[0..length]);
        for ([_][]const u8{ "]}", "}]}", "\"}]}" }) |close| {
            try compare(&cuts, try std.mem.concat(a, u8, &.{ whole[0..length], close }));
        }
    }

    var generated: Counts = .{};
    var prng = std.Random.DefaultPrng.init(0x5601_6262);
    var scratch = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer scratch.deinit();
    for (0..5_000) |n| {
        _ = scratch.reset(.retain_capacity);
        var g: Generator = .{ .random = prng.random(), .a = scratch.allocator() };
        var text = try g.meta();
        if (n % 3 == 2) text = try g.mutate(text);
        try compare(&generated, text);
    }

    var all: Counts = .{};
    for ([_]Counts{ hand, cuts, generated }) |c| {
        all.inputs += c.inputs;
        all.parsed += c.parsed;
        all.refused += c.refused;
    }
    std.debug.print("S6-T62 identity: {d} inputs, {d} parsed by both, {d} refused by both (hand-made {d}: {d}/{d}; cuts {d}: {d}/{d}; generated {d}: {d}/{d})\n", .{ all.inputs, all.parsed, all.refused, hand.inputs, hand.parsed, hand.refused, cuts.inputs, cuts.parsed, cuts.refused, generated.inputs, generated.parsed, generated.refused });
    try std.testing.expect(all.parsed > 0 and all.refused > 0);
    try std.testing.expect(generated.parsed > 500 and generated.refused > 500);
}

// ------------------------------------------------------- the profile binding ---

const BindingOutcome = union(enum) {
    none,
    invalid,
    some: struct { file: []const u8, bytes: u64, checksum: u64 },
};

fn bindingOutcome(result: error{ OutOfMemory, InvalidMeta }!?manifest.ProfileBinding) !BindingOutcome {
    const binding = result catch |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        error.InvalidMeta => return .invalid,
    };
    const b = binding orelse return .none;
    return .{ .some = .{ .file = b.file, .bytes = b.bytes, .checksum = b.checksum } };
}

test "S6-T65 ruling 14: the binding read from the kept value is the binding read from the whole meta" {
    const good = "{\"file\":\"profile-5.hybprf\",\"bytes\":12,\"checksum\":\"972e94326e687b2c\"}";
    const values = [_][]const u8{
        good,
        "null",
        "5",
        "-1.5e3",
        "true",
        "\"x\"",
        "[]",
        "[1,{\"file\":2}]",
        "{}",
        "{\"bytes\":1,\"checksum\":\"972e94326e687b2c\"}",
        "{\"file\":\"profile-x.hybprf\",\"bytes\":1,\"checksum\":\"972e94326e687b2c\"}",
        "{\"file\":\"profile-05.hybprf\",\"bytes\":1,\"checksum\":\"972e94326e687b2c\"}",
        "{\"file\":\"profile-5.hybprf\",\"bytes\":-1,\"checksum\":\"00\"}",
        "{\"file\":\"profile-5.hybprf\",\"bytes\":1,\"checksum\":\"zzzzzzzzzzzzzzzz\"}",
        "{\"file\":\"profile-5.hybprf\",\"bytes\":\"12\",\"checksum\":\"972e94326e687b2c\"}",
        "{\"file\":\"profile-5.hybprf\",\"bytes\":12.5,\"checksum\":\"972e94326e687b2c\"}",
        "{\"file\":\"profile-5.hybprf\",\"bytes\":18446744073709551616,\"checksum\":\"972e94326e687b2c\"}",
        "{\"file\":\"profile-5.hybprf\",\"bytes\":1,\"bytes\":2,\"checksum\":\"972e94326e687b2c\"}",
        "{\"file\":\"profile-5.hybprf\",\"bytes\":1,\"checksum\":\"972e94326e687b2c\",\"later\":{\"a\":[1]}}",
        "{\"fil\\u0065\":\"profile-5.hybprf\",\"bytes\":1,\"checksum\":\"972e94326e687b2c\"}",
        "{\"file\":\"profile-5\\u002ehybprf\",\"bytes\":1,\"checksum\":\"972e94326e687b2c\"}",
        " \n\t " ++ good ++ " \n",
    };
    const keys = [_][]const u8{ "\"profile\"", "\"profil\\u0065\"", "\"Profile\"" };
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var metas: std.ArrayList([]const u8) = .empty;
    try metas.append(a, "{" ++ base ++ "}");
    for (values) |v| for (keys) |k| {
        try metas.append(a, try std.fmt.allocPrint(a, "{{{s},{s}:{s}}}", .{ base, k, v }));
        try metas.append(a, try std.fmt.allocPrint(a, "{{{s}:{s},{s}}}", .{ k, v, base }));
        try metas.append(a, try std.fmt.allocPrint(a, "{{{s},{s} :\n{s} ,\"pending\":[]}}", .{ base, k, v }));
        for (values) |w| try metas.append(a, try std.fmt.allocPrint(a, "{{{s},{s}:{s},\"profile\":{s}}}", .{ base, k, v, w }));
    };
    var seen = [_]usize{ 0, 0, 0 };
    var refused: usize = 0;
    for (metas.items) |meta| {
        const parsed = manifest.parseMeta(a, meta) catch {
            refused += 1;
            continue;
        };
        const whole = try bindingOutcome(manifest.profileBinding(a, meta));
        const kept = try bindingOutcome(manifest.profileBindingOfValue(a, parsed));
        std.testing.expectEqualDeep(whole, kept) catch |err| {
            std.debug.print("S6-T65: the two bindings differ for {s}\n", .{meta});
            return err;
        };
        seen[@intFromEnum(whole)] += 1;
    }
    // Every shape parses (a `profile` value is skipped, not checked, by the parse), and each
    // outcome is among them.
    try std.testing.expectEqual(@as(usize, 0), refused);
    for (seen) |count| try std.testing.expect(count > 0);
    std.debug.print("S6-T65: {d} metas, no binding {d}, invalid {d}, bound {d}\n", .{ metas.items.len, seen[0], seen[1], seen[2] });
}
