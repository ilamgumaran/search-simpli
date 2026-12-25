//! S6-T19: a test of `interfaces/abi.zig`, moved here from beside it with its name and
//! body unchanged apart from imports. It names `manifest.decode`, which no operation or
//! interface uses; a test beside the code in interfaces/ reaches the core only through
//! the public core API, a test in tests/ may use internals (docs/core-api.md), so the
//! move lets that name leave `api`.
const std = @import("std");
const generation_alloc = @import("core").generation_alloc;
const manifest = @import("core").manifest;
const ss_close = @import("interfaces").abi.ss_close;
const ss_free = @import("interfaces").abi.ss_free;
const ss_index_folder = @import("interfaces").abi.ss_index_folder;
const ss_last_error = @import("interfaces").abi.ss_last_error;
const ss_open = @import("interfaces").abi.ss_open;

test "ss_index_folder lists every max trace and resets the list between calls" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const test_io = std.testing.io;
    const max = "18446744073709551615";
    const documents_max = "documents-" ++ max ++ ".hybseg";
    const lexical_max = "lexical-" ++ max ++ ".hyblex";
    const names = [_][]const u8{ "MANIFEST", "INDEX-STATE.json", documents_max, lexical_max };

    try tmp.dir.createDir(test_io, "notes", .default_dir);
    try tmp.dir.writeFile(test_io, .{ .sub_path = "notes/a.md", .data = "alpha\n" });
    const notes_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/notes", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(notes_z);
    const out_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/out", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(out_z);
    const one_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/one", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(one_z);
    const fresh_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/fresh", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(fresh_z);

    ss_free(ss_index_folder(out_z, notes_z, null) orelse return error.IndexFailed);
    var original_manifest_buffer: [4096]u8 = undefined;
    const original_manifest = try tmp.dir.readFile(test_io, "out/MANIFEST", &original_manifest_buffer);
    var metadata = try manifest.decode(original_manifest);
    // Re-encode a real indexed snapshot's manifest at u64 max and retain its
    // actual section bytes under the canonical max names.
    var section_buffer: [65536]u8 = undefined;
    const original_documents_path = try std.fmt.allocPrint(std.testing.allocator, "out/{s}", .{metadata.documents_file});
    defer std.testing.allocator.free(original_documents_path);
    const original_documents = try tmp.dir.readFile(test_io, original_documents_path, &section_buffer);
    try tmp.dir.writeFile(test_io, .{ .sub_path = "out/" ++ documents_max, .data = original_documents });
    const original_lexical_path = try std.fmt.allocPrint(std.testing.allocator, "out/{s}", .{metadata.lexical_file});
    defer std.testing.allocator.free(original_lexical_path);
    const original_lexical = try tmp.dir.readFile(test_io, original_lexical_path, &section_buffer);
    try tmp.dir.writeFile(test_io, .{ .sub_path = "out/" ++ lexical_max, .data = original_lexical });
    metadata.generation = std.math.maxInt(u64);
    metadata.documents_file = documents_max;
    metadata.lexical_file = lexical_max;
    var encoded_manifest_buffer: [4096]u8 = undefined;
    const encoded_manifest = try manifest.encode(metadata, &encoded_manifest_buffer);
    try tmp.dir.writeFile(test_io, .{ .sub_path = "out/MANIFEST", .data = encoded_manifest });
    try tmp.dir.writeFile(test_io, .{ .sub_path = "out/INDEX-STATE.json", .data = "{\"generation\":18446744073709551615,\"analyzer_id\":\"analyzer-v2\",\"files\":[]}" });
    try tmp.dir.writeFile(test_io, .{ .sub_path = "out/documents-018446744073709551615.hybseg", .data = "alias" });
    try tmp.dir.writeFile(test_io, .{ .sub_path = "out/lexical-7.hyblex", .data = "lower" });
    try tmp.dir.createDir(test_io, "out/lexical-018446744073709551615.hyblex", .default_dir);

    const max_handle = ss_open(out_z) orelse return error.OpenFailed;
    ss_close(max_handle);

    const snapshot_paths = [_][]const u8{
        "out/MANIFEST",           "out/INDEX-STATE.json", "out/" ++ documents_max,                      "out/" ++ lexical_max,
        "out/documents-1.hybseg", "out/lexical-1.hyblex", "out/documents-018446744073709551615.hybseg", "out/lexical-7.hyblex",
    };
    var saved: [snapshot_paths.len][]u8 = undefined;
    for (snapshot_paths, 0..) |path, i| {
        var buffer: [65536]u8 = undefined;
        saved[i] = try std.testing.allocator.dupe(u8, try tmp.dir.readFile(test_io, path, &buffer));
    }
    defer for (saved) |bytes| std.testing.allocator.free(bytes);

    try std.testing.expect(ss_index_folder(out_z, notes_z, null) == null);
    const first_message = try std.testing.allocator.dupe(u8, std.mem.span(ss_last_error()));
    defer std.testing.allocator.free(first_message);
    try std.testing.expect(std.mem.startsWith(u8, first_message, "ss_index_folder: NoFreeGeneration"));
    try std.testing.expect(std.mem.indexOf(u8, first_message, max) != null);
    var previous: usize = 0;
    for (names) |name| {
        const position = std.mem.indexOf(u8, first_message, name) orelse return error.MissingTrace;
        try std.testing.expect(position >= previous);
        try std.testing.expect(std.mem.indexOf(u8, first_message[position + name.len ..], name) == null);
        previous = position + name.len;
    }
    try std.testing.expect(std.mem.indexOf(u8, first_message, "fresh") != null);
    try std.testing.expect(std.mem.indexOf(u8, first_message, "inspect") != null);
    try std.testing.expect(std.mem.indexOf(u8, first_message, "delete or rename that file") == null);
    try std.testing.expect(std.mem.indexOf(u8, first_message, "zig-cache") == null);
    try std.testing.expect(std.mem.indexOf(u8, first_message, "documents-018446744073709551615.hybseg") == null);
    try std.testing.expect(std.mem.indexOf(u8, first_message, "lexical-7.hyblex") == null);
    for (snapshot_paths, saved) |path, bytes| {
        var buffer: [65536]u8 = undefined;
        try std.testing.expectEqualSlices(u8, bytes, try tmp.dir.readFile(test_io, path, &buffer));
    }

    try tmp.dir.createDir(test_io, "one", .default_dir);
    try tmp.dir.writeFile(test_io, .{ .sub_path = "one/lexical-" ++ max ++ ".hyblex", .data = "orphan" });
    const Worker = struct {
        fn run(dir: [*:0]const u8, notes: [*:0]const u8, output: *[512]u8, length: *usize) void {
            if (ss_index_folder(dir, notes, null)) |json| {
                ss_free(json);
                length.* = 0;
                return;
            }
            const message = std.mem.span(ss_last_error());
            length.* = message.len;
            @memcpy(output[0..message.len], message);
        }
    };
    var worker_buffer: [512]u8 = undefined;
    var worker_length: usize = 0;
    const worker = try std.Thread.spawn(.{}, Worker.run, .{ one_z.ptr, notes_z.ptr, &worker_buffer, &worker_length });
    worker.join();
    const worker_message = worker_buffer[0..worker_length];
    try std.testing.expect(std.mem.indexOf(u8, worker_message, lexical_max) != null);
    for (names[0..3]) |name| try std.testing.expect(std.mem.indexOf(u8, worker_message, name) == null);
    try std.testing.expectEqualStrings(first_message, std.mem.span(ss_last_error()));
    var cause_buffer: [512]u8 = undefined;
    const main_cause = generation_alloc.describeNoFreeGeneration(&cause_buffer);
    for (names) |name| try std.testing.expect(std.mem.indexOf(u8, main_cause, name) != null);

    try std.testing.expect(ss_index_folder(one_z, notes_z, null) == null);
    const one_message = std.mem.span(ss_last_error());
    try std.testing.expect(std.mem.indexOf(u8, one_message, lexical_max) != null);
    for (names[0..3]) |name| try std.testing.expect(std.mem.indexOf(u8, one_message, name) == null);
    try std.testing.expect(ss_index_folder(out_z, notes_z, null) == null);
    try std.testing.expectEqualStrings(first_message, std.mem.span(ss_last_error()));

    ss_free(ss_index_folder(fresh_z, notes_z, null) orelse return error.IndexFailed);
    try std.testing.expectEqualStrings("", std.mem.span(ss_last_error()));
    for (snapshot_paths, saved) |path, bytes| {
        var buffer: [65536]u8 = undefined;
        try std.testing.expectEqualSlices(u8, bytes, try tmp.dir.readFile(test_io, path, &buffer));
    }
}

// S6-T20: `ss_index_folder` without `update` chooses its generation number
// under `WRITER.LOCK` (`docs/tasks/S6-T20.md`). The order of two refusals shows
// where: with no number left and the lock held by another writer, a call that
// chose its number first answers `NoFreeGeneration`; one that takes the lock
// first answers `WriterBusy`.
test "S6-T20: ss_index_folder with WRITER.LOCK held answers WriterBusy before it chooses a number" {
    const lifecycle = @import("core").lifecycle;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const test_io = std.testing.io;
    const lexical_max = "lexical-18446744073709551615.hyblex";
    try tmp.dir.createDir(test_io, "notes", .default_dir);
    try tmp.dir.writeFile(test_io, .{ .sub_path = "notes/a.md", .data = "alpha\n" });
    const notes_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/notes", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(notes_z);
    const out_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/out", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(out_z);

    ss_free(ss_index_folder(out_z, notes_z, null) orelse return error.IndexFailed);
    var out = try tmp.dir.openDir(test_io, "out", .{ .iterate = true });
    defer out.close(test_io);
    try out.writeFile(test_io, .{ .sub_path = lexical_max, .data = "x" });

    var lease = (try lifecycle.tryAcquireWriter(out, test_io)).?;
    var released = false;
    defer if (!released) lease.release(test_io);
    try std.testing.expect(ss_index_folder(out_z, notes_z, null) == null);
    const held = try std.testing.allocator.dupe(u8, std.mem.span(ss_last_error()));
    defer std.testing.allocator.free(held);
    std.debug.print("S6-T20 ss_index_folder, lock held, no number left: {s}\n", .{held});
    try std.testing.expectEqualStrings("ss_index_folder: WriterBusy", held);

    lease.release(test_io);
    released = true;
    try std.testing.expect(ss_index_folder(out_z, notes_z, null) == null);
    const free = std.mem.span(ss_last_error());
    try std.testing.expect(std.mem.startsWith(u8, free, "ss_index_folder: NoFreeGeneration"));
    try std.testing.expect(std.mem.indexOf(u8, free, lexical_max) != null);
    var manifest_buffer: [4096]u8 = undefined;
    try std.testing.expectEqual(@as(u64, 1), (try manifest.decode(try out.readFile(test_io, "MANIFEST", &manifest_buffer))).generation);
}

// S6-T21: `ss_import_json`'s number must be above the highest generation the
// directory has any trace of (decision 0004). Generation 1 is imported, then 2
// with `keep_generations: 1`, which prunes 1's files; before S6-T21 a second
// import numbered 1 was published again and moved `MANIFEST` from 2 back to 1.
test "S6-T21: ss_import_json refuses a number at or below the highest generation with SS_ERR_INVALID_ARGUMENT and names the floor" {
    const abi = @import("interfaces").abi;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const test_io = std.testing.io;
    const dir_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/imp", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(dir_z);
    const doc = "{\"id\":\"one\",\"path\":\"a.md\",\"start_line\":1,\"end_line\":1,\"text\":\"search evidence\",\"vector\":[],\"required_labels\":[]}";
    const first = "{\"format_version\":1,\"generation\":1,\"analyzer_id\":\"ascii-alnum-v1\",\"embedding_model_id\":\"none\",\"documents\":[" ++ doc ++ "]}";
    const second = "{\"format_version\":1,\"generation\":2,\"analyzer_id\":\"ascii-alnum-v1\",\"embedding_model_id\":\"none\",\"keep_generations\":1,\"documents\":[" ++ doc ++ "]}";
    const third = "{\"format_version\":1,\"generation\":3,\"analyzer_id\":\"ascii-alnum-v1\",\"embedding_model_id\":\"none\",\"documents\":[" ++ doc ++ "]}";
    try std.testing.expectEqual(@as(i64, 1), abi.ss_import_json(dir_z, first.ptr, first.len));
    try std.testing.expectEqual(@as(i64, 2), abi.ss_import_json(dir_z, second.ptr, second.len));

    var dir = try tmp.dir.openDir(test_io, "imp", .{ .iterate = true });
    defer dir.close(test_io);
    try std.testing.expectError(error.FileNotFound, dir.statFile(test_io, "documents-1.hybseg", .{}));
    var manifest_buffer: [4096]u8 = undefined;
    const manifest_before = try std.testing.allocator.dupe(u8, try dir.readFile(test_io, "MANIFEST", &manifest_buffer));
    defer std.testing.allocator.free(manifest_before);

    const again = abi.ss_import_json(dir_z, first.ptr, first.len);
    const message = try std.testing.allocator.dupe(u8, std.mem.span(ss_last_error()));
    defer std.testing.allocator.free(message);
    std.debug.print("S6-T21 ss_import_json numbered 1 over 2: {d} \"{s}\"\n", .{ again, message });
    try std.testing.expectEqual(abi.SS_ERR_INVALID_ARGUMENT, again);
    try std.testing.expect(std.mem.startsWith(u8, message, "ss_import_json: StaleGeneration: generation 1 is not above 2, the highest generation in this directory (traces: MANIFEST, documents-2.hybseg, lexical-2.hyblex)"));
    try std.testing.expectEqualStrings(manifest_before, try dir.readFile(test_io, "MANIFEST", &manifest_buffer));
    try std.testing.expectError(error.FileNotFound, dir.statFile(test_io, "documents-1.hybseg", .{}));

    // Above the floor: published, and the thread's last error is cleared.
    try std.testing.expectEqual(@as(i64, 3), abi.ss_import_json(dir_z, third.ptr, third.len));
    try std.testing.expectEqualStrings("", std.mem.span(ss_last_error()));
}

test "S6-T23 (contract 2.9.0): ss_index_folder reads text of any name and reports what it did not read by kind, full and update" {
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const test_io = std.testing.io;
    try tmp.dir.createDir(test_io, "notes", .default_dir);
    try tmp.dir.writeFile(test_io, .{ .sub_path = "notes/README", .data = "the orchard plans\n" });
    try tmp.dir.writeFile(test_io, .{ .sub_path = "notes/loans.csv", .data = "item,lent_to\nladder,Wren\n" });
    try tmp.dir.writeFile(test_io, .{ .sub_path = "notes/logo.png", .data = "orchard (text bytes, an image name)\n" });
    try tmp.dir.writeFile(test_io, .{ .sub_path = "notes/blob", .data = "orchard\x00\x01" });
    try tmp.dir.writeFile(test_io, .{ .sub_path = "notes/a\r.md", .data = "orchard\n" });
    const notes_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/notes", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(notes_z);
    const out_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/out", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(out_z);
    const expected = "\"unreadable_paths\":[],\"not_read\":{\"bad_name\":1,\"binary\":1,\"image\":1},\"documents\":2,";
    for ([_]?[*:0]const u8{ null, "{\"update\":true}" }, [_][]const u8{ "\"added\":2,", "\"unchanged\":2," }) |opts, counted| {
        const report = ss_index_folder(out_z, notes_z, opts) orelse return error.IndexFailed;
        defer ss_free(report);
        const text = std.mem.span(report);
        try std.testing.expect(std.mem.indexOf(u8, text, expected) != null);
        try std.testing.expect(std.mem.indexOf(u8, text, counted) != null);
    }
}

// S6-T74: interchange JSON or metadata that cannot be read, or is not of the
// interchange's shape, is the caller's: `ss_import_json` answers
// SS_ERR_INVALID_ARGUMENT, as `search_simpli.h` promises, with the same words
// in `ss_last_error` as before, and publishes nothing. All text is invented.
const s6t74_head = "{\"format_version\":1,\"generation\":1,\"analyzer_id\":\"analyzer-v2\",\"embedding_model_id\":\"none\",\"documents\":[";
const s6t74_doc = "{\"id\":\"one\",\"path\":\"a.md\",\"start_line\":1,\"end_line\":1,\"text\":\"a lantern on the harbor wall\",\"vector\":[],\"required_labels\":[]}";
const s6t74_good = s6t74_head ++ s6t74_doc ++ "]}";

const S6t74Case = struct { json: []const u8, name: []const u8 };

/// `s6t74_good` with the first `from` written as `to`.
fn s6t74Changed(comptime from: []const u8, comptime to: []const u8) []const u8 {
    const at = std.mem.indexOf(u8, s6t74_good, from).?;
    return s6t74_good[0..at] ++ to ++ s6t74_good[at + from.len ..];
}

/// The same, as a `format_version` 2 payload (the file-name policy).
fn s6t74Version2(comptime documents: []const u8) []const u8 {
    return "{\"format_version\":2,\"filename_policy_id\":\"filename-field-v1\",\"generation\":1,\"analyzer_id\":\"analyzer-v2\",\"embedding_model_id\":\"none\",\"documents\":[" ++ documents ++ "]}";
}

fn s6t74Refused(cases: []const S6t74Case) !void {
    const abi = @import("interfaces").abi;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const dir_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/imp", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(dir_z);
    for (cases) |case| {
        const code = abi.ss_import_json(dir_z, case.json.ptr, case.json.len);
        var expected: [64]u8 = undefined;
        try std.testing.expectEqualStrings(try std.fmt.bufPrint(&expected, "ss_import_json: {s}", .{case.name}), std.mem.span(ss_last_error()));
        try std.testing.expectEqual(abi.SS_ERR_INVALID_ARGUMENT, code);
    }
    var dir = try tmp.dir.openDir(std.testing.io, "imp", .{ .iterate = true });
    defer dir.close(std.testing.io);
    try std.testing.expectError(error.FileNotFound, dir.statFile(std.testing.io, "MANIFEST", .{}));
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for text that is not JSON" {
    try s6t74Refused(&.{
        .{ .json = "not json", .name = "SyntaxError" },
        .{ .json = comptime s6t74Changed("lantern", "\xff\xfe"), .name = "SyntaxError" },
    });
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for an object without the members" {
    try s6t74Refused(&.{.{ .json = "{}", .name = "MissingField" }});
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for a cut-off text" {
    try s6t74Refused(&.{.{ .json = s6t74_good[0..40], .name = "UnexpectedEndOfInput" }});
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for an empty input" {
    try s6t74Refused(&.{.{ .json = "", .name = "UnexpectedEndOfInput" }});
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for a wrong type of a member" {
    try s6t74Refused(&.{
        .{ .json = comptime s6t74Changed("\"documents\":[" ++ s6t74_doc ++ "]", "\"documents\":{}"), .name = "UnexpectedToken" },
        .{ .json = comptime s6t74Changed("\"format_version\":1", "\"format_version\":true"), .name = "UnexpectedToken" },
        .{ .json = "[]", .name = "UnexpectedToken" },
    });
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for a number out of range" {
    try s6t74Refused(&.{
        .{ .json = comptime s6t74Changed("\"format_version\":1", "\"format_version\":70000"), .name = "Overflow" },
        .{ .json = comptime s6t74Changed("\"generation\":1", "\"generation\":-1"), .name = "Overflow" },
        .{ .json = comptime s6t74Changed("\"end_line\":1", "\"end_line\":4294967296"), .name = "Overflow" },
    });
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for a number that is not a whole number" {
    try s6t74Refused(&.{.{ .json = comptime s6t74Changed("\"generation\":1", "\"generation\":1.5"), .name = "InvalidNumber" }});
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for a word where a number is wanted" {
    try s6t74Refused(&.{.{ .json = comptime s6t74Changed("\"generation\":1", "\"generation\":\"ten\""), .name = "InvalidCharacter" }});
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for a member twice" {
    try s6t74Refused(&.{.{ .json = comptime s6t74Changed("\"generation\":1,", "\"generation\":1,\"generation\":1,"), .name = "DuplicateField" }});
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for a member the interchange does not have" {
    try s6t74Refused(&.{.{ .json = comptime s6t74Changed("\"generation\":1,", "\"generation\":1,\"tide\":1,"), .name = "UnknownField" }});
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for text after the end" {
    try s6t74Refused(&.{.{ .json = s6t74_good ++ " x", .name = "SyntaxError" }});
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for a file-name policy it does not know or did not get" {
    try s6t74Refused(&.{
        .{ .json = comptime s6t74Changed("\"format_version\":1", "\"format_version\":2"), .name = "UnsupportedFilenamePolicy" },
        .{ .json = comptime s6t74Changed("\"format_version\":1", "\"format_version\":2,\"filename_policy_id\":\"other\""), .name = "UnsupportedFilenamePolicy" },
    });
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for a path the file-name field cannot take" {
    try s6t74Refused(&.{
        .{ .json = comptime s6t74Version2("{\"id\":\"one\",\"path\":\"../a.md\",\"start_line\":1,\"end_line\":1,\"text\":\"lantern\",\"vector\":[],\"required_labels\":[]}"), .name = "InvalidFilenamePath" },
    });
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for one file under two sets of labels" {
    try s6t74Refused(&.{
        .{ .json = comptime s6t74Version2(s6t74_doc ++ ",{\"id\":\"two\",\"path\":\"a.md\",\"start_line\":2,\"end_line\":2,\"text\":\"tide\",\"vector\":[],\"required_labels\":[\"crew\"]}"), .name = "InconsistentLabels" },
    });
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for generation 0" {
    try s6t74Refused(&.{.{ .json = comptime s6t74Changed("\"generation\":1", "\"generation\":0"), .name = "GenerationZero" }});
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for lines that are no line range" {
    try s6t74Refused(&.{
        .{ .json = comptime s6t74Changed("\"start_line\":1", "\"start_line\":0"), .name = "InvalidCitation" },
        .{ .json = comptime s6t74Changed("\"start_line\":1", "\"start_line\":3"), .name = "InvalidCitation" },
    });
}

test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for a model id with a line break" {
    try s6t74Refused(&.{.{ .json = comptime s6t74Changed("\"embedding_model_id\":\"none\",\"documents\":[{\"id\":\"one\",\"path\":\"a.md\",\"start_line\":1,\"end_line\":1,\"text\":\"a lantern on the harbor wall\",\"vector\":[]", "\"embedding_model_id\":\"a\\nb\",\"documents\":[{\"id\":\"one\",\"path\":\"a.md\",\"start_line\":1,\"end_line\":1,\"text\":\"a lantern on the harbor wall\",\"vector\":[1,0]"), .name = "InvalidIdentifier" }});
}

// A string given as byte numbers is read by `std.json`; bytes that are not
// UTF-8 are then refused by the analyzer.
test "S6-T74: ss_import_json answers SS_ERR_INVALID_ARGUMENT for a text of bytes that are not UTF-8" {
    try s6t74Refused(&.{.{ .json = comptime s6t74Changed("\"a lantern on the harbor wall\"", "[255,104,105]"), .name = "InvalidUtf8" }});
}

// The controls stand after a malformed input, so the test fails on the old code.
test "S6-T74: after a malformed import a content refusal, a directory fault and a good import are as before" {
    const abi = @import("interfaces").abi;
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const dir_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/imp", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(dir_z);
    try std.testing.expectEqual(abi.SS_ERR_INVALID_ARGUMENT, abi.ss_import_json(dir_z, "not json", 8));
    const refused = comptime s6t74Changed("analyzer-v2", "analyzer-v9");
    try std.testing.expectEqual(abi.SS_ERR_INVALID_ARGUMENT, abi.ss_import_json(dir_z, refused.ptr, refused.len));
    try std.testing.expectEqualStrings("ss_import_json: UnsupportedAnalyzer", std.mem.span(ss_last_error()));
    // The index folder's parent is a file: the fault is not in the bytes.
    try tmp.dir.writeFile(std.testing.io, .{ .sub_path = "plain", .data = "x" });
    const under_z = try std.fmt.allocPrintSentinel(std.testing.allocator, ".zig-cache/tmp/{s}/plain/imp", .{tmp.sub_path}, 0);
    defer std.testing.allocator.free(under_z);
    try std.testing.expectEqual(abi.SS_ERR_IO, abi.ss_import_json(under_z, s6t74_good, s6t74_good.len));
    try std.testing.expectEqual(@as(i64, 1), abi.ss_import_json(dir_z, s6t74_good, s6t74_good.len));
    // Another writer holds the lock: not a fault of the bytes.
    var out = try tmp.dir.openDir(std.testing.io, "imp", .{ .iterate = true });
    defer out.close(std.testing.io);
    var lease = (try @import("core").lifecycle.tryAcquireWriter(out, std.testing.io)).?;
    defer lease.release(std.testing.io);
    try std.testing.expectEqual(abi.SS_ERR_IO, abi.ss_import_json(dir_z, s6t74_good, s6t74_good.len));
    try std.testing.expectEqualStrings("ss_import_json: WriterBusy", std.mem.span(ss_last_error()));
}
