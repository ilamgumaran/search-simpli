//! S9-T21 (the vision's tool T-01, first part): the specification's vectors, put
//! to the engine's own functions.
//!
//! It reads every `*.json` of the folder of vectors (zig/build.zig names it,
//! `-Dvectors=DIR` names another) and sends each vector by its kind through the
//! table `kinds` below: passed, failed or not claimed. It is a translator from a
//! vector to one call of the engine and back, and holds no rule of its own about
//! scoring or cutting. Bits are compared as bits; nothing has a tolerance.
//!
//! Run it alone with `zig build test-vectors` (it is also part of `zig build test`).

const std = @import("std");
const builtin = @import("builtin");
const core = @import("core");
const ops = @import("operations").ops;
const options = @import("build_options");

const chunker = core.chunker;
/// The engine's BM25 with the word's weight as a number of its own.
/// `scoring.bm25Contribution` takes counts and works the weight out itself, so a
/// vector's weight cannot be handed to it; this is the same operations in the
/// same order (core/title_field.zig; tests/title_field_test.zig holds the two
/// bit for bit).
const Bm25Term = core.title_field.Bm25Term;

const Allocator = std.mem.Allocator;
const Object = std.json.ObjectMap;
const Value = std.json.Value;

/// One vector put to the engine: null when it passed, else what differs.
/// `error.Malformed`: the vector itself is not of its kind's form.
const Runner = *const fn (Allocator, Object, Object) anyerror!?[]const u8;

const Kind = struct {
    name: []const u8,
    /// Null: not claimed.
    run: ?Runner = null,
    /// What a claimed kind is put to, where its name does not say it; printed.
    asks: []const u8 = "",
    /// For a kind not claimed, the step of docs/vision/tasks/ that brings it.
    step: []const u8 = "",
    /// Vectors the engine is known to answer otherwise: reported, counted as
    /// failed, and not a failure of the run. One that passes does fail it.
    known_differences: []const []const u8 = &.{},
};

/// Every kind the files hold. A kind that is not here fails the run.
const kinds = [_]Kind{
    .{ .name = "number", .run = runNumber, .asks = "the compiler's conversion of a count; the engine's reader of a decimal (ops.parseObject); the narrowing to binary32 and the refusal of an inexact number are the runner's own" },
    .{ .name = "contribution", .run = runContribution, .asks = "title_field.Bm25Term.contribution, not scoring.bm25Contribution" },
    // `chunkForPath` has no way to be told the owner's `cut_as`.
    .{ .name = "cut", .run = runCut, .known_differences = &.{ "V-CUT-056", "V-CUT-057" } },
    .{ .name = "plan", .step = "A2" },
    .{ .name = "plan_id", .step = "A2" },
    .{ .name = "score", .step = "A2" },
    .{ .name = "step", .step = "A2" },
    .{ .name = "bound", .step = "A2" },
    .{ .name = "words", .step = "A2" },
    .{ .name = "canonical", .step = "A2" },
    .{ .name = "tree", .step = "A3; with values D2, with vectors C4, with several leaves E1" },
    .{ .name = "pages", .step = "E1" },
    .{ .name = "unlike", .step = "E1" },
    .{ .name = "askers", .step = "E1" },
    .{ .name = "beat", .step = "E1" },
    .{ .name = "cover", .step = "E2" },
    .{ .name = "state", .step = "E2" },
    .{ .name = "fresh", .step = "E2" },
    .{ .name = "recompute", .step = "E2" },
    .{ .name = "message", .step = "H1" },
    .{ .name = "fetch", .step = "H1" },
    .{ .name = "children", .step = "H1" },
    .{ .name = "erase", .step = "H3" },
};

// ------------------------------------------------------- reading a vector ---

/// The object holds every name of `required`, and no other but those of `optional`.
fn closed(object: Object, required: []const []const u8, optional: []const []const u8) !void {
    for (required) |name| if (!object.contains(name)) return error.Malformed;
    for (object.keys()) |key| {
        for (required) |name| {
            if (std.mem.eql(u8, key, name)) break;
        } else for (optional) |name| {
            if (std.mem.eql(u8, key, name)) break;
        } else return error.Malformed;
    }
}

fn objectOf(value: ?Value) !Object {
    return switch (value orelse return error.Malformed) {
        .object => |object| object,
        else => error.Malformed,
    };
}

fn arrayOf(value: ?Value) ![]const Value {
    return switch (value orelse return error.Malformed) {
        .array => |array| array.items,
        else => error.Malformed,
    };
}

fn textOf(value: ?Value) ![]const u8 {
    return switch (value orelse return error.Malformed) {
        .string => |string| string,
        else => error.Malformed,
    };
}

fn countOf(value: ?Value) !u32 {
    return switch (value orelse return error.Malformed) {
        .integer => |integer| std.math.cast(u32, integer) orelse error.Malformed,
        else => error.Malformed,
    };
}

/// A binary32 written as its eight hexadecimal digits.
fn bitsOf(value: ?Value) !u32 {
    const text = try textOf(value);
    if (text.len != 8) return error.Malformed;
    for (text) |c| switch (c) {
        '0'...'9', 'a'...'f' => {},
        else => return error.Malformed,
    };
    return std.fmt.parseInt(u32, text, 16) catch error.Malformed;
}

fn floatOf(value: ?Value) !f32 {
    return @bitCast(try bitsOf(value));
}

fn bitsDiffer(a: Allocator, expected: u32, had: f32) !?[]const u8 {
    const got: u32 = @bitCast(had);
    if (got == expected) return null;
    return try std.fmt.allocPrint(a, "expected bits {x:0>8}, had {x:0>8}", .{ expected, got });
}

// -------------------------------------------------- one function per kind ---

/// `number`. A count becomes binary32 by the conversion the engine's scoring
/// uses, `@floatFromInt`. A decimal is read by the engine's reader of a request
/// (`ops.parseObject`) and narrowed with `@floatCast`, as `ops` narrows a
/// request's vector. The engine has no function that refuses a number that is
/// not exactly binary32 (SPEC-MSG-06): the comparison below is this program's.
fn runNumber(a: Allocator, input: Object, expected: Object) anyerror!?[]const u8 {
    if (input.contains("count")) {
        try closed(input, &.{"count"}, &.{});
        try closed(expected, &.{"bits"}, &.{});
        const count: f32 = @floatFromInt(try countOf(input.get("count")));
        return bitsDiffer(a, try bitsOf(expected.get("bits")), count);
    }
    try closed(input, &.{"decimal"}, &.{});
    try closed(expected, &.{ "accepted", "bits" }, &.{});
    const request = try std.fmt.allocPrint(a, "{{\"v\":{s}}}", .{try textOf(input.get("decimal"))});
    const object = switch (try ops.parseObject(a, request)) {
        .ok => |object| object,
        .failed => return error.Malformed,
    };
    if (object.count() != 1) return error.Malformed;
    const number: f64 = switch (object.get("v") orelse return error.Malformed) {
        .integer => |integer| @floatFromInt(integer),
        .float => |float| float,
        else => return error.Malformed,
    };
    const narrow: f32 = @floatCast(number);
    const accepted = std.math.isFinite(narrow) and @as(f64, narrow) == number;
    const want = switch (expected.get("accepted").?) {
        .bool => |b| b,
        else => return error.Malformed,
    };
    const want_bits: ?u32 = switch (expected.get("bits").?) {
        .null => null,
        else => |value| try bitsOf(value),
    };
    if (want != (want_bits != null)) return error.Malformed;
    if (accepted != want) {
        return try std.fmt.allocPrint(a, "expected accepted={}, had accepted={}", .{ want, accepted });
    }
    return if (want_bits) |bits| bitsDiffer(a, bits, narrow) else null;
}

/// `contribution`: the weight stands where the engine keeps the word's idf.
fn runContribution(a: Allocator, input: Object, expected: Object) anyerror!?[]const u8 {
    try closed(input, &.{ "weight", "count", "length", "average", "b", "k1" }, &.{});
    try closed(expected, &.{"bits"}, &.{});
    const term = Bm25Term{
        .idf = try floatOf(input.get("weight")),
        .average = try floatOf(input.get("average")),
        .parameters = .{ .k1 = try floatOf(input.get("k1")), .b = try floatOf(input.get("b")) },
    };
    const count: f32 = @floatFromInt(try countOf(input.get("count")));
    const length: f32 = @floatFromInt(try countOf(input.get("length")));
    return bitsDiffer(a, try bitsOf(expected.get("bits")), term.contribution(count, length));
}

/// One passage as a vector writes it.
const Passage = struct { first: u32, last: u32, characters: u32, text: ?[]const u8 };

fn written(a: Allocator, passages: []const Passage) ![]const u8 {
    var out: std.Io.Writer.Allocating = .init(a);
    try out.writer.writeByte('[');
    for (passages, 0..) |p, i| {
        if (i > 0) try out.writer.writeByte(',');
        try out.writer.print("[{d},{d},{d}", .{ p.first, p.last, p.characters });
        if (p.text) |text| {
            try out.writer.writeByte(',');
            try std.json.Stringify.value(text, .{}, &out.writer);
        }
        try out.writer.writeByte(']');
    }
    try out.writer.writeByte(']');
    return out.written();
}

/// `cut`: `chunker.chunkForPath` with the shipped sizes. The path is the
/// document's name, which is its key where no name is given. `cut_as` reaches no
/// engine function: `chunkForPath` chooses by the path alone.
fn runCut(a: Allocator, input: Object, expected: Object) anyerror!?[]const u8 {
    try closed(input, &.{ "key", "text" }, &.{ "name", "cut_as", "report" });
    try closed(expected, &.{"passages"}, &.{});
    const key = try textOf(input.get("key"));
    const path = if (input.contains("name")) try textOf(input.get("name")) else key;
    if (input.contains("cut_as")) _ = try textOf(input.get("cut_as"));
    var with_text = false;
    if (input.contains("report")) {
        const report = try arrayOf(input.get("report"));
        if (report.len != 1 or !std.mem.eql(u8, try textOf(report[0]), "text")) return error.Malformed;
        with_text = true;
    }

    const rows = try arrayOf(expected.get("passages"));
    const want = try a.alloc(Passage, rows.len);
    for (rows, want) |row, *passage| {
        const cells = try arrayOf(row);
        if (cells.len != @as(usize, if (with_text) 4 else 3)) return error.Malformed;
        passage.* = .{
            .first = try countOf(cells[0]),
            .last = try countOf(cells[1]),
            .characters = try countOf(cells[2]),
            .text = if (with_text) try textOf(cells[3]) else null,
        };
    }

    const spans = try chunker.chunkForPath(a, path, try textOf(input.get("text")), chunker.default_max_chars, chunker.default_overlap_lines);
    const got = try a.alloc(Passage, spans.len);
    for (spans, got) |span, *passage| passage.* = .{
        .first = span.start_line,
        .last = span.end_line,
        .characters = @intCast(try std.unicode.utf8CountCodepoints(span.text)),
        .text = if (with_text) span.text else null,
    };

    const want_written = try written(a, want);
    const got_written = try written(a, got);
    if (std.mem.eql(u8, want_written, got_written)) return null;
    return try std.fmt.allocPrint(a, "expected passages {s}, had {s}", .{ want_written, got_written });
}

// ------------------------------------------------------------- the files ---

const Tally = struct { count: u32 = 0, passed: u32 = 0, failed: u32 = 0, not_claimed: u32 = 0, broken: u32 = 0 };

const Run = struct {
    arena: Allocator,
    tallies: [kinds.len]Tally = @splat(.{}),
    /// Vectors of no kind of the table, or without the six fields.
    stray: u32 = 0,
    ids: std.StringHashMapUnmanaged(void) = .empty,
    /// Anything that fails the run, printed after the sums so that the end of
    /// the output names it.
    faults: std.ArrayList([]const u8) = .empty,

    fn fault(run: *Run, comptime format: []const u8, args: anytype) !void {
        try run.faults.append(run.arena, try std.fmt.allocPrint(run.arena, format, args));
    }

    /// The last `"id"` written before `offset`, to say where a file is damaged.
    fn lastId(bytes: []const u8, offset: usize) []const u8 {
        const before = bytes[0..@min(offset, bytes.len)];
        const at = std.mem.lastIndexOf(u8, before, "\"id\"") orelse return "(none)";
        var quotes = std.mem.splitScalar(u8, bytes[at + 4 ..], '"');
        _ = quotes.next();
        return quotes.next() orelse "(none)";
    }

    fn file(run: *Run, name: []const u8, bytes: []const u8) !void {
        const a = run.arena;
        var scanner = std.json.Scanner.initCompleteInput(a, bytes);
        var diagnostics: std.json.Diagnostics = .{};
        scanner.enableDiagnostics(&diagnostics);
        const top = std.json.parseFromTokenSourceLeaky(Value, a, &scanner, .{
            .duplicate_field_behavior = .@"error",
            .max_value_len = bytes.len,
            .allocate = .alloc_always,
        }) catch |err| {
            if (err == error.OutOfMemory) return error.OutOfMemory;
            return try run.fault("{s}: not JSON ({s}) at line {d}; the last vector begun there is {s}", .{
                name, @errorName(err), diagnostics.getLine(), lastId(bytes, @intCast(diagnostics.getByteOffset())),
            });
        };
        const vectors = vectorsOf(top) catch return try run.fault("{s}: not a file of vectors of form 1", .{name});
        for (vectors, 0..) |vector, index| try run.one(name, index, vector);
    }

    fn vectorsOf(top: Value) ![]const Value {
        const object = try objectOf(top);
        try closed(object, &.{ "form", "suite", "part", "status", "vectors" }, &.{});
        if (try countOf(object.get("form")) != 1) return error.Malformed;
        return arrayOf(object.get("vectors"));
    }

    fn one(run: *Run, name: []const u8, index: usize, value: Value) !void {
        const a = run.arena;
        const vector = objectOf(value) catch {
            run.stray += 1;
            return try run.fault("{s}: vector {d} is not an object", .{ name, index });
        };
        const id = textOf(vector.get("id")) catch {
            run.stray += 1;
            return try run.fault("{s}: vector {d} has no id", .{ name, index });
        };
        if ((try run.ids.getOrPut(a, id)).found_existing) try run.fault("{s}: the id {s} stands twice", .{ name, id });
        const kind_name = textOf(vector.get("kind")) catch "";
        const at = for (kinds, 0..) |kind, i| {
            if (std.mem.eql(u8, kind.name, kind_name)) break i;
        } else {
            run.stray += 1;
            return try run.fault("{s}: {s}: the kind '{s}' is not in the table", .{ name, id, kind_name });
        };
        const kind = kinds[at];
        const tally = &run.tallies[at];
        tally.count += 1;

        closed(vector, &.{ "id", "kind", "rules", "about", "input", "expected" }, &.{}) catch {
            tally.broken += 1;
            return try run.fault("{s}: {s}: a vector has exactly six fields", .{ name, id });
        };
        const runner = kind.run orelse {
            tally.not_claimed += 1;
            return;
        };
        const difference = answer(a, runner, vector) catch |err| {
            if (err == error.OutOfMemory) return error.OutOfMemory;
            tally.broken += 1;
            return try run.fault("{s}: {s} ({s}): the vector could not be put to the engine: {s}", .{ name, id, kind.name, @errorName(err) });
        };
        const known = for (kind.known_differences) |listed| {
            if (std.mem.eql(u8, listed, id)) break true;
        } else false;
        if (difference) |what| {
            tally.failed += 1;
            if (known) {
                std.debug.print("vectors: KNOWN DIFFERENCE {s} ({s}): {s}\n", .{ id, kind.name, what });
            } else try run.fault("{s} ({s}): {s}", .{ id, kind.name, what });
        } else {
            tally.passed += 1;
            if (known) try run.fault("{s} ({s}): listed as a known difference, and it passes", .{ id, kind.name });
        }
    }

    fn answer(a: Allocator, runner: Runner, vector: Object) !?[]const u8 {
        return runner(a, try objectOf(vector.get("input")), try objectOf(vector.get("expected")));
    }

    /// One line a kind, then the sums (tests/test_vector_runner.py reads them).
    fn report(run: *const Run, files: usize) void {
        var total = Tally{ .count = run.stray, .broken = run.stray };
        var claimed: u32 = 0;
        for (kinds, run.tallies) |kind, tally| {
            std.debug.print("vectors: kind={s} count={d} passed={d} failed={d} not_claimed={d} broken={d}", .{
                kind.name, tally.count, tally.passed, tally.failed, tally.not_claimed, tally.broken,
            });
            if (kind.run == null) std.debug.print(" step=\"{s}\"", .{kind.step});
            if (kind.asks.len != 0) std.debug.print(" asks=\"{s}\"", .{kind.asks});
            std.debug.print("\n", .{});
            inline for (@typeInfo(Tally).@"struct".fields) |field| @field(total, field.name) += @field(tally, field.name);
            if (kind.run != null) claimed += tally.count;
        }
        std.debug.print("vectors: total={d} claimed={d} passed={d} failed={d} not_claimed={d} broken={d} kinds={d} files={d} mode={s}\n", .{
            total.count, claimed, total.passed, total.failed, total.not_claimed, total.broken, kinds.len, files, @tagName(builtin.mode),
        });
    }
};

fn nameBefore(_: void, a: []const u8, b: []const u8) bool {
    return std.mem.lessThan(u8, a, b);
}

test "the specification's vectors, put to the engine's functions" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    const io = std.testing.io;

    var folder = try std.Io.Dir.cwd().openDir(io, options.vectors_dir, .{ .iterate = true });
    defer folder.close(io);
    var names = std.ArrayList([]const u8).empty;
    var entries = folder.iterate();
    while (try entries.next(io)) |entry| {
        if (std.mem.endsWith(u8, entry.name, ".json")) try names.append(a, try a.dupe(u8, entry.name));
    }
    std.mem.sort([]const u8, names.items, {}, nameBefore);

    var run = Run{ .arena = a };
    for (names.items) |name| try run.file(name, try folder.readFileAlloc(io, name, a, .unlimited));
    run.report(names.items.len);
    if (run.ids.count() == 0) try run.fault("no vector in {s}", .{options.vectors_dir});
    for (run.faults.items) |what| std.debug.print("vectors: FAULT {s}\n", .{what});
    if (run.faults.items.len != 0) return error.VectorsFailed;
}
