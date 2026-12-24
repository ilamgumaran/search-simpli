//! S6-T48 ruling 13: each check `Stream.next` and `Stream.finish` make of a
//! `HYBLEX03` section (the rows of S6-T38's ruling 35) refuses the section at
//! `ss_open`, over the mapped file, and at the open over sections in memory
//! (the read form), with its own error. A handle keeps the dictionary and the
//! lists encoded, so the open's one walk is where every one of these runs.
//!
//! Each case publishes a small index, replaces its lexical section with one
//! built here that breaks one rule, seals the section and brings the manifest
//! to it, so that only the walk can refuse it.

const std = @import("std");
const abi = @import("interfaces").abi;
const apply = @import("core").apply;
const checksum = @import("core").checksum;
const find = @import("core").find;
const lexical_segment = @import("core").lexical_segment;
const manifest = @import("core").manifest;
const postings = @import("core").postings;
const snapshot_open = @import("core").snapshot_open;

const io = std.testing.io;

/// A varint field of an entry: its value, or raw bytes that stand for it.
const Field = union(enum) { value: u32, raw: []const u8 };

/// A varint of six bytes: not a readable `u32`.
const unreadable: Field = .{ .raw = &.{ 0x80, 0x80, 0x80, 0x80, 0x80, 0x01 } };

const Entry = struct {
    shared: Field,
    suffix_length: Field,
    suffix: []const u8,
    frequency: Field,
    coded_length: Field,
};

fn entry(shared: u32, suffix: []const u8, frequency: u32, coded_length: u32) Entry {
    return .{ .shared = .{ .value = shared }, .suffix_length = .{ .value = @intCast(suffix.len) }, .suffix = suffix, .frequency = .{ .value = frequency }, .coded_length = .{ .value = coded_length } };
}

const Section = struct {
    entries: []const Entry,
    coded: []const u8,
    /// The header's counts where they differ from what the entries say.
    posting_count: u64,
    term_text_bytes: u64,
    dictionary_extra: usize = 0,
    coded_extra: usize = 0,
};

/// Three documents; "aa" once in the first (twice over), "ab" in the first
/// and second, "b" in the third.
const good_entries = [_]Entry{ entry(0, "aa", 1, 2), entry(1, "b", 2, 2), entry(0, "b", 1, 1) };
const good_coded = [_]u8{ 0, 2, 1, 3, 5 };
const good: Section = .{ .entries = &good_entries, .coded = &good_coded, .posting_count = 4, .term_text_bytes = 5 };

fn put(out: *std.ArrayList(u8), a: std.mem.Allocator, field: Field) !void {
    switch (field) {
        .value => |v| try postings.appendVarint(out, a, v),
        .raw => |bytes| try out.appendSlice(a, bytes),
    }
}

/// The section's bytes, its header taken from a small good one.
fn encode(a: std.mem.Allocator, section: Section) ![]u8 {
    var dictionary = std.ArrayList(u8).empty;
    for (section.entries) |e| {
        try put(&dictionary, a, e.shared);
        try put(&dictionary, a, e.suffix_length);
        try dictionary.appendSlice(a, e.suffix);
        try put(&dictionary, a, e.frequency);
        try put(&dictionary, a, e.coded_length);
    }
    try dictionary.appendNTimes(a, 0, section.dictionary_extra);
    var coded = std.ArrayList(u8).empty;
    try coded.appendSlice(a, section.coded);
    try coded.appendNTimes(a, 0, section.coded_extra);
    const lengths = [_]u8{ 1, 1, 1 };

    var terms = [_]postings.TermEntry{.{ .term = "q", .document_frequency = 1, .postings_start = 0, .postings_length = 1 }};
    var values = [_]postings.Posting{.{ .document_index = 0, .term_frequency = 1 }};
    var one_length = [_]u32{1};
    const model = try lexical_segment.encodeV3Alloc(a, .{ .terms = &terms, .postings = &values, .document_lengths = &one_length, .average_document_length = 1, .sorted_terms = true });

    var out = std.ArrayList(u8).empty;
    try out.appendSlice(a, model[0..lexical_segment.header_length_v3]);
    try out.appendSlice(a, &lengths);
    try out.appendSlice(a, dictionary.items);
    try out.appendSlice(a, coded.items);
    const bytes = out.items;
    std.mem.writeInt(u32, bytes[12..16], 3, .little);
    std.mem.writeInt(u32, bytes[16..20], @intCast(section.entries.len), .little);
    std.mem.writeInt(u64, bytes[20..28], section.posting_count, .little);
    std.mem.writeInt(u32, bytes[28..32], @bitCast(@as(f32, 1.0)), .little);
    std.mem.writeInt(u64, bytes[32..40], lengths.len, .little);
    std.mem.writeInt(u64, bytes[40..48], dictionary.items.len, .little);
    std.mem.writeInt(u64, bytes[48..56], coded.items.len, .little);
    std.mem.writeInt(u64, bytes[56..64], 0, .little);
    std.mem.writeInt(u64, bytes[64..72], 0, .little);
    std.mem.writeInt(u64, bytes[72..80], section.term_text_bytes, .little);
    const sum = checksum.compute(.xxh3_64, bytes[0 .. lexical_segment.header_length_v3 - 8], bytes[lexical_segment.header_length_v3..]);
    std.mem.writeInt(u64, bytes[80..88], sum, .little);
    return bytes;
}

const Fixture = struct {
    arena_state: std.heap.ArenaAllocator,
    tmp: std.testing.TmpDir,
    out: std.Io.Dir,
    path: [:0]const u8,
    metadata: manifest.Manifest,
    manifest_bytes: []const u8,

    fn init(f: *Fixture) !void {
        f.arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
        const a = f.arena_state.allocator();
        f.tmp = std.testing.tmpDir(.{ .iterate = true });
        try f.tmp.dir.createDir(io, "out", .default_dir);
        f.out = try f.tmp.dir.openDir(io, "out", .{ .iterate = true });
        f.path = try std.fmt.allocPrintSentinel(a, ".zig-cache/tmp/{s}/out", .{f.tmp.sub_path}, 0);
        const request =
            \\{"roots":[{"root_id":"home","label":"Home","kind":"host"}],"changes":[
            \\{"op":"add","root_id":"home","path":"a.md","content_base64":"b25lCg=="},
            \\{"op":"add","root_id":"home","path":"b.md","content_base64":"dHdvCg=="},
            \\{"op":"add","root_id":"home","path":"c.md","content_base64":"dGhyZWUK"}]}
        ;
        switch (try apply.applyChanges(a, io, f.out, request, .{})) {
            .ok => {},
            .failed => return error.TestUnexpectedResult,
        }
        const read = try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited);
        f.metadata = try manifest.decode(read);
        try std.testing.expectEqual(@as(usize, 3), f.metadata.document_count);
    }

    fn deinit(f: *Fixture) void {
        f.out.close(io);
        f.tmp.cleanup();
        f.arena_state.deinit();
    }

    /// Puts `section` in place of the lexical file and brings the manifest to it.
    fn install(f: *Fixture, section: Section) !void {
        const a = f.arena_state.allocator();
        const bytes = try encode(a, section);
        var metadata = f.metadata;
        metadata.term_count = section.entries.len;
        metadata.posting_count = section.posting_count;
        metadata.has_positions = false;
        metadata.lexical_v3 = true;
        metadata.lexical_v4 = false;
        metadata.lexical_bytes = bytes.len;
        metadata.lexical_checksum = std.mem.readInt(u64, bytes[80..88], .little);
        try f.out.writeFile(io, .{ .sub_path = metadata.lexical_file, .data = bytes });
        const buffer = try a.alloc(u8, try manifest.encodedLength(metadata));
        try f.out.writeFile(io, .{ .sub_path = "MANIFEST", .data = try manifest.encode(metadata, buffer) });
    }

    /// The open over sections in memory: the read form.
    fn openDetached(f: *Fixture) !void {
        const a = f.arena_state.allocator();
        const manifest_bytes = try f.out.readFileAlloc(io, "MANIFEST", a, .unlimited);
        const metadata = try manifest.decode(manifest_bytes);
        const opened = try snapshot_open.openScopedDetached(a, io, .{
            .manifest = manifest_bytes,
            .documents = try f.out.readFileAlloc(io, metadata.documents_file, a, .unlimited),
            .lexical = try f.out.readFileAlloc(io, metadata.lexical_file, a, .unlimited),
            .source = if (metadata.hasSource()) try f.out.readFileAlloc(io, metadata.source_file, a, .unlimited) else null,
        });
        if (opened.engine.lexical_index.dictionary) |dictionary| dictionary.destroy();
    }
};

/// `section` refused by both opens with `expected`.
fn refused(section: Section, expected: anyerror) !void {
    var f: Fixture = undefined;
    try f.init();
    defer f.deinit();
    try f.install(section);
    if (abi.ss_open(f.path)) |handle| {
        abi.ss_close(handle);
        std.debug.print("S6-T48: ss_open accepted a section it must refuse with {s}\n", .{@errorName(expected)});
        return error.TestUnexpectedResult;
    }
    var message: [64]u8 = undefined;
    const want = try std.fmt.bufPrint(&message, "ss_open: {s}", .{@errorName(expected)});
    try std.testing.expectEqualStrings(want, std.mem.span(abi.ss_last_error()));
    try std.testing.expectError(expected, f.openDetached());
}

fn withEntries(entries: []const Entry, coded: []const u8, posting_count: u64, term_text_bytes: u64) Section {
    return .{ .entries = entries, .coded = coded, .posting_count = posting_count, .term_text_bytes = term_text_bytes };
}

test "S6-T48 ruling 13: the section every case here starts from opens, mapped and read" {
    var f: Fixture = undefined;
    try f.init();
    defer f.deinit();
    try f.install(good);
    const handle = abi.ss_open(f.path) orelse return error.OpenFailed;
    abi.ss_close(handle);
    try f.openDetached();
}

test "S6-T48 ruling 13 row 1: a shared length that is not a varint" {
    var entries = good_entries;
    entries[2].shared = unreadable;
    try refused(withEntries(&entries, &good_coded, 4, 5), error.InvalidTerm);
}

test "S6-T48 ruling 13 row 2: a suffix length that is not a varint" {
    var entries = good_entries;
    entries[2].suffix_length = unreadable;
    try refused(withEntries(&entries, &good_coded, 4, 5), error.InvalidTerm);
}

test "S6-T48 ruling 13 row 3: a shared prefix longer than the term before" {
    var entries = good_entries;
    entries[1].shared = .{ .value = 3 };
    try refused(withEntries(&entries, &good_coded, 4, 7), error.InvalidTerm);
}

/// A term of `length` bytes `a`, then `tail`.
fn longTerm(comptime length: usize, comptime tail: []const u8) []const u8 {
    return ("a" ** length) ++ tail;
}

test "S6-T48 ruling 13 row 4: a shared prefix over the format's maximum" {
    const entries = [_]Entry{ entry(0, longTerm(300, ""), 1, 2), entry(256, "b", 2, 2), entry(0, "b", 1, 1) };
    try refused(withEntries(&entries, &good_coded, 4, 300 + 257 + 1), error.InvalidTerm);
}

test "S6-T48 ruling 13 row 5: an empty suffix" {
    var entries = good_entries;
    entries[0] = entry(0, "", 1, 2);
    entries[1] = entry(0, "ab", 2, 2);
    try refused(withEntries(&entries, &good_coded, 4, 3), error.InvalidTerm);
}

test "S6-T48 ruling 13 row 6: a suffix that runs past the dictionary" {
    var entries = good_entries;
    entries[2].suffix_length = .{ .value = 40 };
    try refused(withEntries(&entries, &good_coded, 4, 44), error.InvalidTerm);
}

test "S6-T48 ruling 13 row 7: term text past the header's bytes" {
    try refused(withEntries(&good_entries, &good_coded, 4, 4), error.InvalidSectionLength);
}

test "S6-T48 ruling 13 row 8: terms out of order below the shared cap" {
    const entries = [_]Entry{ entry(0, "aa", 1, 2), entry(0, "b", 2, 2), entry(0, "a", 1, 1) };
    try refused(withEntries(&entries, &good_coded, 4, 4), error.UnsortedTerms);
}

test "S6-T48 ruling 13 row 9: terms out of order at the shared cap" {
    const entries = [_]Entry{ entry(0, longTerm(255, "b"), 1, 2), entry(255, "a", 2, 2), entry(0, "b", 1, 1) };
    try refused(withEntries(&entries, &good_coded, 4, 256 + 256 + 1), error.UnsortedTerms);
}

test "S6-T48 ruling 13 row 10: a document frequency that is not a varint" {
    var entries = good_entries;
    entries[2].frequency = unreadable;
    try refused(withEntries(&entries, &good_coded, 4, 5), error.InvalidTerm);
}

test "S6-T48 ruling 13 row 11: a coded length that is not a varint" {
    var entries = good_entries;
    entries[2].coded_length = unreadable;
    try refused(withEntries(&entries, &good_coded, 4, 5), error.InvalidTerm);
}

test "S6-T48 ruling 13 row 12: a document frequency of zero" {
    var entries = good_entries;
    entries[2] = entry(0, "b", 0, 0);
    try refused(withEntries(&entries, good_coded[0..4], 3, 5), error.DocumentFrequencyMismatch);
}

test "S6-T48 ruling 13 row 13: a document frequency over the document count" {
    var entries = good_entries;
    entries[2] = entry(0, "b", 4, 4);
    try refused(withEntries(&entries, &(good_coded[0..4].* ++ [_]u8{ 1, 3, 3, 3 }), 7, 5), error.DocumentFrequencyMismatch);
}

test "S6-T48 ruling 13 row 14: a coded length under the document frequency" {
    var entries = good_entries;
    entries[1] = entry(1, "b", 2, 1);
    try refused(withEntries(&entries, &.{ 0, 2, 1, 5 }, 4, 5), error.InvalidPostingRange);
}

test "S6-T48 ruling 13 row 15: more postings than the header's count" {
    try refused(withEntries(&good_entries, &good_coded, 3, 5), error.InvalidPostingRange);
}

test "S6-T48 ruling 13 row 16: a list that runs past the coded part" {
    var entries = good_entries;
    entries[2].coded_length = .{ .value = 3 };
    try refused(withEntries(&entries, &good_coded, 4, 5), error.InvalidPostingRange);
}

test "S6-T48 ruling 13 row 17: a list that does not decode (a gap of zero)" {
    try refused(withEntries(&good_entries, &.{ 0, 2, 1, 1, 5 }, 4, 5), error.InvalidPosting);
}

test "S6-T48 ruling 13 row 18: a dictionary byte after the last term" {
    var section = good;
    section.dictionary_extra = 1;
    try refused(section, error.InvalidSectionLength);
}

test "S6-T48 ruling 13 row 19: a coded byte after the last list" {
    var section = good;
    section.coded_extra = 1;
    try refused(section, error.InvalidPostingRange);
}

/// S6-T48 ruling 41: "k" once in a.md and twice, far in, in b.md; its list is
/// the section's last. `list` replaces its three bytes under the open handle,
/// after the position tables were built, and `query` asks.
fn changedList(list: [3]u8, query: []const u8, mode: find.Mode) !void {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    var long = std.ArrayList(u8).empty;
    for (0..30) |i| try long.appendSlice(a, try std.fmt.allocPrint(a, "f{d:0>2} ", .{i}));
    try long.appendSlice(a, "k k\n");
    const encoder = std.base64.standard.Encoder;
    const b64 = try a.alloc(u8, encoder.calcSize(long.items.len));
    const request = try std.fmt.allocPrint(a,
        \\{{"roots":[{{"root_id":"home","label":"Home","kind":"host"}}],"changes":[
        \\{{"op":"add","root_id":"home","path":"a.md","content_base64":"awo="}},
        \\{{"op":"add","root_id":"home","path":"b.md","content_base64":"{s}"}}]}}
    , .{encoder.encode(b64, long.items)});
    switch (try apply.applyChanges(a, io, tmp.dir, request, .{})) {
        .ok => {},
        .failed => return error.TestUnexpectedResult,
    }
    const manifest_bytes = try tmp.dir.readFileAlloc(io, "MANIFEST", a, .unlimited);
    const metadata = try manifest.decode(manifest_bytes);
    const lexical = try tmp.dir.readFileAlloc(io, metadata.lexical_file, a, .unlimited);
    var opened = try snapshot_open.openScopedDetached(a, io, .{
        .manifest = manifest_bytes,
        .documents = try tmp.dir.readFileAlloc(io, metadata.documents_file, a, .unlimited),
        .lexical = lexical,
        .source = if (metadata.hasSource()) try tmp.dir.readFileAlloc(io, metadata.source_file, a, .unlimited) else null,
    });
    const dictionary = opened.engine.lexical_index.dictionary.?;
    defer dictionary.destroy();
    opened.engine.position_tables = try postings.buildPositionTables(a, opened.engine.lexical_index);
    const before = try find.find(a, opened.engine, .{ .query = query, .mode = mode });
    try std.testing.expect(before == .ok);
    const coded: []u8 = @constCast(dictionary.coded);
    // Document 0 once, document 1 (gap 1) twice.
    try std.testing.expectEqualSlices(u8, &.{ 1, 2, 2 }, coded[coded.len - 3 ..]);
    @memcpy(coded[coded.len - 3 ..], &list);
    try std.testing.expectError(error.InvalidPositions, find.find(a, opened.engine, .{ .query = query, .mode = mode }));
}

test "S6-T48 ruling 41: a list changed after the position tables asks for more ordinals than its run holds" {
    try changedList(.{ 1, 2, 127 }, "k", .words);
    try changedList(.{ 1, 2, 127 }, "f29 k", .phrase);
}

test "S6-T48 ruling 41: a list changed so that a document passed over runs past the term's run" {
    try changedList(.{ 0, 127, 3 }, "f29 k", .phrase);
}

test "S6-T48 ruling 41: a list changed so that a chunk is given an ordinal it has no token for" {
    // Document 0 twice (the second is the 30th token of b.md), document 1 once.
    try changedList(.{ 0, 2, 3 }, "k", .words);
}

const Added = struct { path: []const u8, text: []const u8 };

/// A handle over `files`, its position tables built as at a first `find`; the
/// lexical bytes are the caller's memory, so a test changes them under it.
fn handleOver(a: std.mem.Allocator, dir: std.Io.Dir, files: []const Added) !snapshot_open.Scoped {
    var request = std.ArrayList(u8).empty;
    try request.appendSlice(a, "{\"roots\":[{\"root_id\":\"home\",\"label\":\"Home\",\"kind\":\"host\"}],\"changes\":[");
    const encoder = std.base64.standard.Encoder;
    for (files, 0..) |file, i| {
        const b64 = try a.alloc(u8, encoder.calcSize(file.text.len));
        try request.appendSlice(a, try std.fmt.allocPrint(a, "{s}{{\"op\":\"add\",\"root_id\":\"home\",\"path\":\"{s}\",\"content_base64\":\"{s}\"}}", .{ if (i == 0) "" else ",", file.path, encoder.encode(b64, file.text) }));
    }
    try request.appendSlice(a, "]}");
    switch (try apply.applyChanges(a, io, dir, request.items, .{})) {
        .ok => {},
        .failed => return error.TestUnexpectedResult,
    }
    const manifest_bytes = try dir.readFileAlloc(io, "MANIFEST", a, .unlimited);
    const metadata = try manifest.decode(manifest_bytes);
    var opened = try snapshot_open.openScopedDetached(a, io, .{
        .manifest = manifest_bytes,
        .documents = try dir.readFileAlloc(io, metadata.documents_file, a, .unlimited),
        .lexical = try dir.readFileAlloc(io, metadata.lexical_file, a, .unlimited),
        .source = if (metadata.hasSource()) try dir.readFileAlloc(io, metadata.source_file, a, .unlimited) else null,
    });
    opened.engine.position_tables = try postings.buildPositionTables(a, opened.engine.lexical_index);
    return opened;
}

fn termNumber(a: std.mem.Allocator, index: postings.Index, term: []const u8) !usize {
    return (try index.lookup(term, try index.allocTermBuffer(a))).?.ordinal;
}

fn expectAnswer(a: std.mem.Allocator, opened: snapshot_open.Scoped, query: []const u8, mode: find.Mode) !void {
    try std.testing.expect(try find.find(a, opened.engine, .{ .query = query, .mode = mode }) == .ok);
}

fn expectRefused(a: std.mem.Allocator, opened: snapshot_open.Scoped, query: []const u8, mode: find.Mode) !void {
    try std.testing.expectError(error.InvalidPositions, find.find(a, opened.engine, .{ .query = query, .mode = mode }));
}

test "S6-T48 ruling 52: an ordinal past its document's length is refused before a phrase adds to it" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const opened = try handleOver(a, tmp.dir, &.{
        .{ .path = "a.md", .text = "k z\n" }, .{ .path = "b.md", .text = "k\n" }, .{ .path = "c.md", .text = "k\n" },
        .{ .path = "d.md", .text = "k\n" },   .{ .path = "e.md", .text = "k\n" }, .{ .path = "f.md", .text = "k\n" },
    });
    defer opened.engine.lexical_index.dictionary.?.destroy();
    try expectAnswer(a, opened, "k z", .phrase);
    const positions: []u8 = @constCast(opened.engine.lexical_index.positions.?.positions);
    try std.testing.expectEqual(@as(usize, 7), positions.len);
    @memcpy(positions[0..5], &[_]u8{ 0xFF, 0xFF, 0xFF, 0xFF, 0x0F });
    try expectRefused(a, opened, "k z", .phrase);
}

test "S6-T48 ruling 53: a term in the middle of the section is not read into the next term's run" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    // "z" follows "k" in the dictionary and stands early in b.md, so its
    // ordinal, taken for one more gap of "k", stays inside b.md.
    const opened = try handleOver(a, tmp.dir, &.{
        .{ .path = "a.md", .text = "k\n" },
        .{ .path = "b.md", .text = "f00 z f02 f03 f04 f05 f06 f07 k k a1 a2 a3\n" },
    });
    const dictionary = opened.engine.lexical_index.dictionary.?;
    defer dictionary.destroy();
    try std.testing.expect(try termNumber(a, opened.engine.lexical_index, "k") + 1 == try termNumber(a, opened.engine.lexical_index, "z"));
    try expectAnswer(a, opened, "k", .words);
    const coded: []u8 = @constCast(dictionary.coded);
    // "k": document 0 once, document 1 twice; "z": document 1 once.
    try std.testing.expectEqualSlices(u8, &.{ 1, 2, 2, 3 }, coded[coded.len - 4 ..]);
    coded[coded.len - 2] = 3;
    try expectRefused(a, opened, "k", .words);
}

test "S6-T48 ruling 53: a gap that would carry an ordinal past a u32 is refused" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const opened = try handleOver(a, tmp.dir, &.{.{ .path = "a.md", .text = "f k k k k k k\n" }});
    defer opened.engine.lexical_index.dictionary.?.destroy();
    try expectAnswer(a, opened, "k", .words);
    const positions: []u8 = @constCast(opened.engine.lexical_index.positions.?.positions);
    const at = opened.engine.position_tables.?.term_starts[try termNumber(a, opened.engine.lexical_index, "k")];
    // The first ordinal of "k" stays 1; its first gap becomes 2^32 - 1.
    try std.testing.expectEqualSlices(u8, &.{ 1, 1, 1, 1, 1, 1 }, positions[at..][0..6]);
    @memcpy(positions[at + 1 ..][0..5], &[_]u8{ 0xFF, 0xFF, 0xFF, 0xFF, 0x0F });
    try expectRefused(a, opened, "k", .words);
}

/// Sets the token count section 5 gives `document` to `count`, under the
/// open handle (both numbers below 128: one byte in either coding).
fn shortenTokens(opened: snapshot_open.Scoped, document: u32, count: u32) !void {
    const index = opened.engine.lexical_index;
    const offsets: []u8 = @constCast(index.positions.?.offsets);
    const at = opened.engine.position_tables.?.document_starts[document];
    try std.testing.expectEqual(index.document_lengths[document], offsets[at]);
    offsets[at] = @intCast(count);
}

test "S6-T48 ruling 53: an ordinal equal to the chunk's count of token spans is refused" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    const opened = try handleOver(a, tmp.dir, &.{.{ .path = "a.md", .text = "f g k\n" }});
    defer opened.engine.lexical_index.dictionary.?.destroy();
    try expectAnswer(a, opened, "k", .words);
    try shortenTokens(opened, 0, 2);
    try expectRefused(a, opened, "k", .words);
}

test "S6-T48 ruling 53: overlapping chunks of one file check an ordinal before they compare lines" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    // Forty lines of two words, "k" in the first and last: two chunks of a
    // text file, the second beginning inside the first.
    var text = std.ArrayList(u8).empty;
    for (0..40) |line| try text.appendSlice(a, try std.fmt.allocPrint(a, "l{d:0>2} {s}{s}\n", .{ line, "x" ** 45, if (line == 0 or line == 39) " k" else "" }));
    const opened = try handleOver(a, tmp.dir, &.{.{ .path = "c.txt", .text = text.items }});
    defer opened.engine.lexical_index.dictionary.?.destroy();
    const documents = opened.engine.documents;
    try std.testing.expectEqual(@as(usize, 2), documents.len);
    try std.testing.expect(documents[1].start_line <= documents[0].end_line);
    try expectAnswer(a, opened, "k", .words);
    // "k" is the second chunk's last token: with one span fewer its ordinal
    // equals the count.
    try shortenTokens(opened, 1, opened.engine.lexical_index.document_lengths[1] - 1);
    try expectRefused(a, opened, "k", .words);
}
