//! S4-T1 ruling 3: NFR-13 (CAP-19), the 64 MiB workspace cap. Every
//! allocation of the open and of `find`, `read_span`, `outline`,
//! `list_files` and `search_knowledge` goes through `Capped`, an allocator
//! that refuses any request that would take its live bytes past the cap and
//! records the peak. Over `fixtures/family-folder` (three roots through
//! `apply_changes`) all five operations run under 64 MiB; over a generated
//! 10,000-file corpus (`gen_timing_corpus.py`'s shape: 24,000-term syllable
//! vocabulary, one to three paragraphs a file) `find` and `search_knowledge`
//! do too, with the open in the same cap. The peaks print with the tests and
//! are recorded in `docs/tasks/S4-T1.md`. S4-T9: the open's exact blocks
//! come from `Capped` itself (as `ss_open` takes them from the C allocator),
//! the formula bar bounds the open's peak by what it reads (`OpenParts.bar`)
//! at every count, and the 15k scale test holds every operation, each on a
//! handle of its own, inside 64 MiB. S4-T10: `read_span` and `outline` keep
//! only the source section's header, files table and line maps resident and
//! read one file per call, so the 15k scale test holds every operation on
//! one handle (the reading NFR-13 means) inside 64 MiB too.
const std = @import("std");
const apply = @import("core").apply;
const chunker = @import("core").chunker;
const engine_module = @import("core").engine;
const hybrid = @import("core").hybrid;
const indexer = @import("core").indexer;
const manifest = @import("core").manifest;
const lexical_segment = @import("core").lexical_segment;
const postings = @import("core").postings;
const publication = @import("core").publication;
const scope = @import("core").scope;
const service_module = @import("operations").service;
const snapshot_open = @import("core").snapshot_open;
const filename_field = @import("core").filename_field;
const title_field = @import("core").title_field;

const io = std.testing.io;
pub const cap_bytes: usize = 64 * 1024 * 1024;

/// A capped allocator: fails (returns null) past `cap` live bytes instead
/// of growing, and keeps the peak of live bytes. Single-threaded use.
pub const Capped = struct {
    parent: std.mem.Allocator,
    cap: usize,
    live: usize = 0,
    peak: usize = 0,
    refused: usize = 0,

    pub fn allocator(self: *Capped) std.mem.Allocator {
        return .{ .ptr = self, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }

    /// Restart the peak at the current live bytes (before one operation).
    pub fn markPeak(self: *Capped) usize {
        self.peak = self.live;
        return self.live;
    }

    fn admit(self: *Capped, grow: usize) bool {
        if (self.live + grow > self.cap) {
            self.refused += 1;
            return false;
        }
        return true;
    }

    fn account(self: *Capped, old_len: usize, new_len: usize) void {
        self.live = self.live - old_len + new_len;
        self.peak = @max(self.peak, self.live);
    }

    fn alloc(ctx: *anyopaque, len: usize, alignment: std.mem.Alignment, ret_addr: usize) ?[*]u8 {
        const self: *Capped = @ptrCast(@alignCast(ctx));
        if (!self.admit(len)) return null;
        const result = self.parent.rawAlloc(len, alignment, ret_addr) orelse return null;
        self.account(0, len);
        return result;
    }

    fn resize(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret_addr: usize) bool {
        const self: *Capped = @ptrCast(@alignCast(ctx));
        if (new_len > memory.len and !self.admit(new_len - memory.len)) return false;
        if (!self.parent.rawResize(memory, alignment, new_len, ret_addr)) return false;
        self.account(memory.len, new_len);
        return true;
    }

    fn remap(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret_addr: usize) ?[*]u8 {
        const self: *Capped = @ptrCast(@alignCast(ctx));
        if (new_len > memory.len and !self.admit(new_len - memory.len)) return null;
        const result = self.parent.rawRemap(memory, alignment, new_len, ret_addr) orelse return null;
        self.account(memory.len, new_len);
        return result;
    }

    fn free(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, ret_addr: usize) void {
        const self: *Capped = @ptrCast(@alignCast(ctx));
        self.parent.rawFree(memory, alignment, ret_addr);
        self.account(memory.len, 0);
    }
};

pub const Operation = enum { open, find, read_span, outline, list_files, search_knowledge, filename, both };

pub const Target = struct {
    find_query: []const u8,
    knowledge_query: []const u8,
    filename_query: []const u8 = "doc",
    /// `read_span`, `outline` and `list_files` (null: not run).
    root_id: ?[]const u8 = null,
    path: []const u8 = "",
};

pub const Peaks = struct {
    /// Peak live bytes during each operation (the open's include the engine
    /// it keeps; each later operation's are the engine plus that operation).
    bytes: [std.meta.fields(Operation).len]usize = @splat(0),
    /// The highest of them.
    overall: usize = 0,
    /// S4-T10: after the operations, the source section's resident block
    /// (header, files table, line maps) and the text it does not hold.
    source_resident: usize = 0,
    source_text: usize = 0,
};

/// Open the index in `dir` and run each operation of `target`, all under
/// one `cap`-byte `Capped` allocator; each operation gets its own arena over
/// it (released after), as a host's per-call workspace would be. The
/// operations run in order on the one handle, so each one's peak includes
/// what the earlier ones loaded at first use (the position tables after
/// `find`, the source section after `read_span`).
pub fn measure(dir: std.Io.Dir, cap: usize, target: Target) !Peaks {
    return measureOnly(dir, cap, target, null);
}

/// S4-T9: each operation on a handle of its own: a fresh open, then that
/// operation alone (its own first-use loads and its call), so its peak is
/// the open plus what it needs and nothing another operation loaded.
/// `bytes[open]` is the open's peak (equal on every handle).
pub fn measureEach(dir: std.Io.Dir, cap: usize, target: Target) !Peaks {
    var peaks = Peaks{};
    inline for (comptime std.enums.values(Operation)[1..]) |operation| {
        const one = try measureOnly(dir, cap, target, operation);
        if (peaks.bytes[@intFromEnum(Operation.open)] == 0) peaks.bytes[@intFromEnum(Operation.open)] = one.bytes[@intFromEnum(Operation.open)];
        try std.testing.expectEqual(peaks.bytes[@intFromEnum(Operation.open)], one.bytes[@intFromEnum(Operation.open)]);
        peaks.bytes[@intFromEnum(operation)] = one.bytes[@intFromEnum(operation)];
    }
    for (peaks.bytes) |value| peaks.overall = @max(peaks.overall, value);
    return peaks;
}

fn measureOnly(dir: std.Io.Dir, cap: usize, target: Target, only: ?Operation) !Peaks {
    var capped = Capped{ .parent = std.heap.page_allocator, .cap = cap };
    var peaks = Peaks{};
    var engine_arena = std.heap.ArenaAllocator.init(capped.allocator());
    defer engine_arena.deinit();
    _ = capped.markPeak();
    // S4-T9: the open's exact blocks from the capped allocator itself (as
    // `ss_open` takes them from the C allocator), the rest in the arena.
    const opened = try snapshot_open.openScopedWith(.{ .blocks = capped.allocator(), .arena = engine_arena.allocator() }, io, dir);
    defer snapshot_open.close(opened.engine, opened.folder);
    peaks.bytes[@intFromEnum(Operation.open)] = capped.peak;
    const scoped = service_module.ScopedService{ .service = .{ .engine = opened.engine, .folder = opened.folder } };

    inline for (comptime std.enums.values(Operation)[1..]) |operation| {
        const runs = if (operation == .filename or operation == .both) opened.engine.filename_index_enabled else target.root_id != null or operation == .find or operation == .search_knowledge;
        if (runs and (only == null or only.? == operation)) {
            var op_arena = std.heap.ArenaAllocator.init(capped.allocator());
            defer op_arena.deinit();
            const a = op_arena.allocator();
            _ = capped.markPeak();
            switch (operation) {
                .find => {
                    const answer = (try scoped.find(a, .{ .query = target.find_query }, .{})).ok;
                    try std.testing.expect(answer.hits.len > 0);
                },
                .read_span => {
                    const span = (try scoped.readSpan(a, .{}, target.root_id.?, target.path, 1, 400, 0)).ok;
                    try std.testing.expect(span.text.len > 0);
                },
                .outline => _ = (try scoped.outline(a, .{}, target.root_id.?, target.path)).ok,
                .list_files => try std.testing.expect((try scoped.listFiles(a, .{}, target.root_id.?, null)).len > 0),
                .search_knowledge => {
                    const evidence = try scoped.searchKnowledge(a, target.knowledge_query, &.{}, .{ .retrieval_mode = .lexical }, .{}, try a.alloc(hybrid.Result, 10), try a.alloc(engine_module.Evidence, 10), null);
                    try std.testing.expect(evidence.len > 0);
                },
                .filename, .both => {
                    const hits = try opened.engine.queryFields(a, target.filename_query, if (operation == .filename) .filename else .both, .{ .retrieval_mode = .lexical });
                    try std.testing.expect(hits.len > 0);
                },
                .open => unreachable,
            }
            peaks.bytes[@intFromEnum(operation)] = capped.peak;
        }
    }
    for (peaks.bytes) |value| peaks.overall = @max(peaks.overall, value);
    if (opened.folder.loads.source_block) |block| {
        peaks.source_resident = block.len;
        peaks.source_text = opened.folder.loads.source.?.text_length;
    }
    try std.testing.expectEqual(@as(usize, 0), capped.refused);
    return peaks;
}

/// S4-T10: what the handle keeps of the source section after `read_span`.
fn printSource(prefix: []const u8, label: []const u8, peaks: Peaks) void {
    if (peaks.source_resident == 0) return;
    std.debug.print("{s} {s}: source section resident {d} B (header, files table, line maps), text {d} B read per call\n", .{ prefix, label, peaks.source_resident, peaks.source_text });
}

fn printPeaks(label: []const u8, peaks: Peaks) void {
    printPeaksUnder("S4-T1 NFR-13", label, cap_bytes, peaks);
    printSource("S4-T10 NFR-13", label, peaks);
}

fn printPeaksUnder(prefix: []const u8, label: []const u8, cap: usize, peaks: Peaks) void {
    std.debug.print("{s} {s} under a {d} B cap, peak live bytes:", .{ prefix, label, cap });
    for (std.enums.values(Operation), peaks.bytes) |operation, value| {
        if (value != 0) std.debug.print(" {s} {d}", .{ @tagName(operation), value });
    }
    std.debug.print("\n", .{});
}

const pack = "../fixtures/family-folder";

/// `fixtures/family-folder`'s three roots through one `apply_changes`.
fn indexFamilyFolder(a: std.mem.Allocator, out: std.Io.Dir) !void {
    var request: std.Io.Writer.Allocating = .init(a);
    const w = &request.writer;
    try w.writeAll("{\"roots\":[{\"root_id\":\"home\",\"kind\":\"host\"},{\"root_id\":\"laptop\",\"kind\":\"host\"},{\"root_id\":\"school\",\"kind\":\"host\"}],\"changes\":[");
    var first = true;
    for ([_][]const u8{ "home", "laptop", "school" }) |root_id| {
        var from = try std.Io.Dir.cwd().openDir(io, try std.fmt.allocPrint(a, "{s}/{s}", .{ pack, root_id }), .{ .iterate = true });
        defer from.close(io);
        var walker = try from.walk(a);
        defer walker.deinit();
        while (try walker.next(io)) |entry| {
            if (entry.kind != .file) continue;
            const bytes = try from.readFileAlloc(io, entry.path, a, .unlimited);
            const encoded = try a.alloc(u8, std.base64.standard.Encoder.calcSize(bytes.len));
            _ = std.base64.standard.Encoder.encode(encoded, bytes);
            if (!first) try w.writeAll(",");
            first = false;
            try w.print("{{\"op\":\"add\",\"root_id\":\"{s}\",\"path\":\"{s}\",\"content_base64\":\"{s}\"}}", .{ root_id, entry.path, encoded });
        }
    }
    try w.writeAll("]}");
    switch (try apply.applyChanges(a, io, out, request.written(), .{})) {
        .ok => {},
        .failed => return error.TestUnexpectedResult,
    }
}

test "S4-T1 NFR-13: find, read_span, outline, list_files and search_knowledge over the family folder inside 64 MiB" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try indexFamilyFolder(arena_state.allocator(), tmp.dir);
    const peaks = try measure(tmp.dir, cap_bytes, .{ .find_query = "pond", .knowledge_query = "hedgehogs in the pond", .root_id = "home", .path = "garden.md" });
    printPeaks("family-folder", peaks);
    try printOpenParts(tmp.dir, "family-folder", peaks.bytes[@intFromEnum(Operation.open)]);
    try std.testing.expect(peaks.overall <= cap_bytes);
    // This body-only fixture does not enable the optional filename channel.
    for (peaks.bytes[0..@intFromEnum(Operation.filename)]) |value| try std.testing.expect(value > 0);
}

test "S4-T1 NFR-13: the cap bites (a 256 KiB cap refuses the same open)" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    var tmp = std.testing.tmpDir(.{ .iterate = true });
    defer tmp.cleanup();
    try indexFamilyFolder(arena_state.allocator(), tmp.dir);
    try std.testing.expectError(error.OutOfMemory, measure(tmp.dir, 256 * 1024, .{ .find_query = "pond", .knowledge_query = "pond" }));
}

// --- the generated 10,000-file corpus ---------------------------------------

const consonants = [_][]const u8{ "b", "c", "d", "f", "g", "h", "j", "k", "l", "m", "n", "p", "r", "s", "t", "v", "w", "z", "sh", "ch", "th", "wh" };
const vowels = [_][]const u8{ "a", "e", "i", "o", "u" };
const common_words = [_][]const u8{ "the", "a", "an", "of", "and", "to", "in", "for", "with", "by", "is", "are", "that", "this", "it", "as", "from", "on", "be", "was", "were", "has", "have", "will", "can", "not" };
const topics = [_][]const u8{ "Hybrid Retrieval", "Hash Tables", "Garbage Collection", "Type Systems", "Distributed Consensus", "Operating System Schedulers", "Compilers", "Database Indexing" };
/// The corpus of the S4-T1 and S4-T2 tests (their peaks are recorded at it).
const base_file_count: usize = 10_000;
const vocabulary_size: usize = 24_000;

fn word(buffer: []u8, index: usize) []const u8 {
    const base = consonants.len * vowels.len;
    var length: usize = 0;
    for ([_]usize{ (index / (base * base)) % base, (index / base) % base, index % base }) |syllable| {
        for ([_][]const u8{ consonants[syllable / vowels.len], vowels[syllable % vowels.len] }) |part| {
            @memcpy(buffer[length..][0..part.len], part);
            length += part.len;
        }
    }
    return buffer[0..length];
}

/// The shape of `scripts/gen_timing_corpus.py` (not its bytes): folders of
/// 100 Markdown files (`group-NN/doc-NNNNN.md`; 10,000 files are 100
/// folders), a heading and one to three paragraphs of three to six
/// sentences, 35 % common words, and a closing line that uses each
/// vocabulary word at least once across the corpus. S4-T8: `file_count` is
/// a parameter; at 10,000 the bytes are those of S4-T1's generator.
fn generateCorpus(a: std.mem.Allocator, dir: std.Io.Dir, file_count: usize) !void {
    var prng = std.Random.DefaultPrng.init(20260917);
    const random = prng.random();
    var text: std.Io.Writer.Allocating = .init(a);
    var buffer: [16]u8 = undefined;
    for (0..file_count) |index| {
        text.clearRetainingCapacity();
        const w = &text.writer;
        const paragraphs = random.intRangeAtMost(usize, 1, 3);
        for (0..paragraphs) |_| {
            try w.print("# {s}\n\n", .{topics[index % topics.len]});
            for (0..random.intRangeAtMost(usize, 3, 6)) |_| {
                for (0..random.intRangeAtMost(usize, 8, 16)) |k| {
                    if (k != 0) try w.writeAll(" ");
                    if (random.float(f32) < 0.35) try w.writeAll(common_words[random.uintLessThan(usize, common_words.len)]) else try w.writeAll(word(&buffer, random.uintLessThan(usize, vocabulary_size)));
                }
                try w.writeAll(". ");
            }
            try w.writeAll("\n\n");
        }
        var quota = index;
        while (quota < vocabulary_size) : (quota += file_count) try w.print("{s} ", .{word(&buffer, quota)});
        try w.writeAll(".\n");
        const path = try std.fmt.allocPrint(a, "group-{d:0>2}/doc-{d:0>5}.md", .{ index / 100, index });
        if (index % 100 == 0) try dir.createDirPath(io, path[0..std.mem.indexOfScalar(u8, path, '/').?]);
        try dir.writeFile(io, .{ .sub_path = path, .data = text.written() });
    }
}

test "S4-T1 NFR-13: find and search_knowledge over a 10,000-file index inside 64 MiB, the open included" {
    var arena_state = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var corpus = std.testing.tmpDir(.{ .iterate = true });
    defer corpus.cleanup();
    var out = std.testing.tmpDir(.{ .iterate = true });
    defer out.cleanup();
    try generateCorpus(a, corpus.dir, base_file_count);
    _ = try indexer.indexFolderIncremental(a, io, corpus.dir, out.dir, .v2, chunker.default_max_chars, chunker.default_overlap_lines, .{});
    var buffer: [16]u8 = undefined;
    const rare = try std.fmt.allocPrint(a, "{s}", .{word(&buffer, 4321)});
    // "the" is in most chunks: the widest postings list and the most hits.
    const peaks = try measure(out.dir, cap_bytes, .{ .find_query = "the", .knowledge_query = try std.fmt.allocPrint(a, "the {s}", .{rare}), .root_id = "r-legacy", .path = "group-33/doc-03355.md" });
    printPeaks("10k generated", peaks);
    try printOpenParts(out.dir, "10k generated", peaks.bytes[@intFromEnum(Operation.open)]);
    try std.testing.expect(peaks.overall <= cap_bytes);
}

test "filename and S4 lazy tables share the unchanged 64 MiB cap at 10k files" {
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const a = arena.allocator();
    var corpus = std.testing.tmpDir(.{ .iterate = true });
    defer corpus.cleanup();
    var out = std.testing.tmpDir(.{ .iterate = true });
    defer out.cleanup();
    try generateCorpus(a, corpus.dir, base_file_count);
    _ = try indexer.indexFolderIncremental(a, io, corpus.dir, out.dir, .v2, chunker.default_max_chars, chunker.default_overlap_lines, .{ .filename_index = true });
    const peaks = try measure(out.dir, cap_bytes, .{ .find_query = "the", .knowledge_query = "the", .filename_query = "doc the", .root_id = "r-legacy", .path = "group-33/doc-03355.md" });
    printPeaks("10k filename and lazy tables", peaks);
    try printOpenParts(out.dir, "10k filename and lazy tables", peaks.bytes[@intFromEnum(Operation.open)]);
    for (peaks.bytes) |value| try std.testing.expect(value > 0);
    try std.testing.expect(peaks.overall <= cap_bytes);
}

// --- S4-T8: NFR-13 headroom past 10k files (gated) --------------------------

/// The scale tests run only when this variable is `1`: they take longer than
/// the rest of the suite and measure, they do not gate.
const scale_variable = "SEARCH_SIMPLI_NFR13_SCALE";
/// The scale tests' measurement cap: wide enough that a peak past 64 MiB is
/// recorded instead of refused.
pub const scale_cap_bytes: usize = 256 * 1024 * 1024;
/// S4-T9: the open's peak at 10,000 files with filename sections (S4-T4's
/// Verdict and S4-T8 recorded 50,128,018 before the open held only what it
/// reads).
const filename_10k_open_peak: usize = 33_567_893;
/// The open's peak of the last scale test that ran in this process.
var last_scale_open: ?struct { file_count: usize, peak: usize } = null;

fn scaleEnabled() bool {
    const value = std.testing.environ.getAlloc(std.testing.allocator, scale_variable) catch return false;
    defer std.testing.allocator.free(value);
    return std.mem.eql(u8, value, "1");
}

fn nowNs() i96 {
    return std.Io.Clock.awake.now(io).nanoseconds;
}

/// The bytes of every file under `dir` (apparent sizes) and their count.
fn dirBytes(a: std.mem.Allocator, dir: std.Io.Dir) !struct { bytes: u64, files: usize } {
    var walker = try dir.walk(a);
    defer walker.deinit();
    var bytes: u64 = 0;
    var files: usize = 0;
    while (try walker.next(io)) |entry| {
        if (entry.kind != .file) continue;
        bytes += (try entry.dir.statFile(io, entry.basename, .{})).size;
        files += 1;
    }
    return .{ .bytes = bytes, .files = files };
}

/// One scale point: the generated corpus at `file_count` files, indexed
/// with the filename channel on, every operation measured under
/// `scale_cap_bytes`; the peaks, the sizes and the phase times printed.
/// S4-T9: with `asserted_cap`, every operation's peak on a fresh handle must
/// also be at or under it; S4-T10: and every operation's peak on one handle.
fn scaleRun(file_count: usize, cap: usize, asserted_cap: ?usize) !Peaks {
    if (!scaleEnabled()) {
        std.debug.print("S4-T8 NFR-13 scale: skipped ({s}=1 runs it)\n", .{scale_variable});
        return error.SkipZigTest;
    }
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const a = arena.allocator();
    var corpus = std.testing.tmpDir(.{ .iterate = true });
    defer corpus.cleanup();
    var out = std.testing.tmpDir(.{ .iterate = true });
    defer out.cleanup();
    const start = nowNs();
    try generateCorpus(a, corpus.dir, file_count);
    const generated = nowNs();
    _ = try indexer.indexFolderIncremental(a, io, corpus.dir, out.dir, .v2, chunker.default_max_chars, chunker.default_overlap_lines, .{ .filename_index = true });
    const indexed = nowNs();
    const corpus_size = try dirBytes(a, corpus.dir);
    const index_size = try dirBytes(a, out.dir);
    var buffer: [16]u8 = undefined;
    const rare = try std.fmt.allocPrint(a, "{s}", .{word(&buffer, 4321)});
    const target = Target{ .find_query = "the", .knowledge_query = try std.fmt.allocPrint(a, "the {s}", .{rare}), .filename_query = "doc the", .root_id = "r-legacy", .path = "group-33/doc-03355.md" };
    const peaks = try measure(out.dir, cap, target);
    const measured = nowNs();
    const label = try std.fmt.allocPrint(a, "scale {d} files, filename channel on,", .{file_count});
    printPeaksUnder("S4-T8 NFR-13", label, cap, peaks);
    printSource("S4-T10 NFR-13", try std.fmt.allocPrint(a, "scale {d} files", .{file_count}), peaks);
    std.debug.print("S4-T8 NFR-13 scale {d} files: corpus {d} files {d} B; index {d} files {d} B; generate {d} ms, index {d} ms, measure {d} ms\n", .{
        file_count,                                       corpus_size.files,                                  corpus_size.bytes,                                 index_size.files, index_size.bytes,
        @divTrunc(generated - start, std.time.ns_per_ms), @divTrunc(indexed - generated, std.time.ns_per_ms), @divTrunc(measured - indexed, std.time.ns_per_ms),
    });
    for (peaks.bytes) |value| try std.testing.expect(value > 0);
    // S4-T10 ruling 3: with `asserted_cap`, every operation in order on one
    // handle (the reading NFR-13 means: the app holds one handle for the
    // life of the process) at or under it.
    if (asserted_cap) |bound| {
        for (std.enums.values(Operation), peaks.bytes) |operation, value| {
            if (value > bound) std.debug.print("S4-T10 NFR-13 scale {d} files: {s} peak {d} on one handle is over {d}\n", .{ file_count, @tagName(operation), value, bound });
            try std.testing.expect(value <= bound);
        }
    }
    // S4-T9 ruling 3: each operation on a handle of its own (the open plus
    // its own first-use loads and call), printed beside the run above, and
    // with `asserted_cap` every one of them at or under it.
    const each = try measureEach(out.dir, cap, target);
    printPeaksUnder("S4-T9 NFR-13", try std.fmt.allocPrint(a, "scale {d} files, each operation on its own handle,", .{file_count}), cap, each);
    if (asserted_cap) |bound| {
        for (std.enums.values(Operation), each.bytes) |operation, value| {
            if (value > bound) std.debug.print("S4-T9 NFR-13 scale {d} files: {s} peak {d} on its own handle is over {d}\n", .{ file_count, @tagName(operation), value, bound });
            try std.testing.expect(value <= bound);
        }
    }
    // The by-table replay and the formula bar (after the cap, so that a
    // restored reservation fails the cap first).
    try printOpenParts(out.dir, try std.fmt.allocPrint(a, "scale {d} files", .{file_count}), peaks.bytes[@intFromEnum(Operation.open)]);
    const open_peak = peaks.bytes[@intFromEnum(Operation.open)];
    try std.testing.expect(open_peak > filename_10k_open_peak);
    if (last_scale_open) |last| {
        if (last.file_count < file_count) try std.testing.expect(open_peak > last.peak);
    }
    last_scale_open = .{ .file_count = file_count, .peak = open_peak };
    return peaks;
}

test "NFR-13 scale: 15,000 files (one handle under 64 MiB; each operation on a fresh handle under 64 MiB as a regression guard)" {
    // S4-T10 ruling 3: NFR-13 means one handle (`measure`: the open, `find`,
    // `read_span`, `outline`, `list_files`, `search_knowledge`, a filename
    // query and a `both` query in that order on one handle), and every one of
    // those peaks is at or under 64 MiB at 15k files. S4-T9 ruling A's
    // regression guard stays: every operation on a fresh handle
    // (`measureEach`) at or under 64 MiB too.
    _ = try scaleRun(15_000, scale_cap_bytes, cap_bytes);
}

test "NFR-13 scale: 20,000 files" {
    // Reported, not asserted: at 20k the open fits under 64 MiB but `find`
    // and the operations after it do not, on one handle or a fresh one.
    _ = try scaleRun(20_000, scale_cap_bytes, null);
}

// --- S5-T2 ruling 8(f)-(h): the title field under the cap -------------------

/// One handle: the open, the first content query (`search_knowledge`, which
/// derives the title field) and the first `both` query, each peak under one
/// cap; then, on a fresh handle, the derive alone (`Folder.titleField`): its
/// peak above the bytes live before it (the working arrays and the kept
/// block together) and the bytes it keeps; and `title_field.derive` over the
/// same records with its working arrays on a cap of their own (`scratch`,
/// ruling 8(g)) and its block on another (`kept`, ruling 8(f)).
const TitlePeaks = struct { open: usize, content: usize, both: usize, derive_peak: usize, kept: usize, block: usize, scratch_peak: usize, scratch_left: usize, derive_kept: usize };

fn titlePeaks(dir: std.Io.Dir, cap: usize, knowledge_query: []const u8, both_query: []const u8) !TitlePeaks {
    var result: TitlePeaks = undefined;
    {
        var capped = Capped{ .parent = std.heap.page_allocator, .cap = cap };
        var engine_arena = std.heap.ArenaAllocator.init(capped.allocator());
        defer engine_arena.deinit();
        _ = capped.markPeak();
        const opened = try snapshot_open.openScopedWith(.{ .blocks = capped.allocator(), .arena = engine_arena.allocator() }, io, dir);
        defer snapshot_open.close(opened.engine, opened.folder);
        result.open = capped.peak;
        const scoped = service_module.ScopedService{ .service = .{ .engine = opened.engine, .folder = opened.folder } };
        {
            var op_arena = std.heap.ArenaAllocator.init(capped.allocator());
            defer op_arena.deinit();
            const a = op_arena.allocator();
            _ = capped.markPeak();
            const evidence = try scoped.searchKnowledge(a, knowledge_query, &.{}, .{ .retrieval_mode = .lexical }, .{}, try a.alloc(hybrid.Result, 10), try a.alloc(engine_module.Evidence, 10), null);
            try std.testing.expect(evidence.len > 0);
            try std.testing.expect(opened.folder.titleDerived());
            result.content = capped.peak;
        }
        {
            var op_arena = std.heap.ArenaAllocator.init(capped.allocator());
            defer op_arena.deinit();
            _ = capped.markPeak();
            const hits = try opened.engine.queryFields(op_arena.allocator(), both_query, .both, .{ .retrieval_mode = .lexical });
            try std.testing.expect(hits.len > 0);
            result.both = capped.peak;
        }
        try std.testing.expectEqual(@as(usize, 0), capped.refused);
    }
    {
        var capped = Capped{ .parent = std.heap.page_allocator, .cap = cap };
        var engine_arena = std.heap.ArenaAllocator.init(capped.allocator());
        defer engine_arena.deinit();
        const opened = try snapshot_open.openScopedWith(.{ .blocks = capped.allocator(), .arena = engine_arena.allocator() }, io, dir);
        defer snapshot_open.close(opened.engine, opened.folder);
        const before = capped.markPeak();
        _ = try opened.folder.titleField();
        result.derive_peak = capped.peak - before;
        result.kept = capped.live - before;
        result.block = opened.folder.loads.title_block.?.len;
        var kept = Capped{ .parent = std.heap.page_allocator, .cap = cap };
        var scratch = Capped{ .parent = std.heap.page_allocator, .cap = cap };
        const derived = try title_field.derive(kept.allocator(), scratch.allocator(), opened.engine.documents, opened.folder.roots);
        defer derived.deinit(kept.allocator());
        result.scratch_peak = scratch.peak;
        result.scratch_left = scratch.live;
        result.derive_kept = kept.live;
    }
    return result;
}

fn titleRun(file_count: usize) !void {
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const a = arena.allocator();
    var corpus = std.testing.tmpDir(.{ .iterate = true });
    defer corpus.cleanup();
    var out = std.testing.tmpDir(.{ .iterate = true });
    defer out.cleanup();
    try generateCorpus(a, corpus.dir, file_count);
    _ = try indexer.indexFolderIncremental(a, io, corpus.dir, out.dir, .v2, chunker.default_max_chars, chunker.default_overlap_lines, .{ .filename_index = true });
    // "the doc": a body word in most chunks and a title word of every file.
    const peaks = try titlePeaks(out.dir, scale_cap_bytes, "the doc", "doc the");
    std.debug.print("S5-T2 NFR-13 {d} files, one handle, peak live bytes: open {d} first content {d} first both {d}; the derive alone: peak {d} above the live bytes before it, kept {d} (title block {d}); working arrays peak {d} (left {d}), block {d}\n", .{ file_count, peaks.open, peaks.content, peaks.both, peaks.derive_peak, peaks.kept, peaks.block, peaks.scratch_peak, peaks.scratch_left, peaks.derive_kept });
    try std.testing.expectEqual(@as(usize, 0), peaks.scratch_left);
    try std.testing.expectEqual(peaks.kept, peaks.derive_kept);
    // Ruling 8(h): every peak on the one handle under 64 MiB.
    try std.testing.expect(peaks.open <= cap_bytes and peaks.content <= cap_bytes and peaks.both <= cap_bytes);
    if (file_count == base_file_count) {
        // Ruling 8(f) and (g) at 10k: the kept tables at most 1.0 MB, the
        // derive's working arrays at most 2.0 MB at their peak.
        try std.testing.expect(peaks.kept <= 1_000_000);
        try std.testing.expect(peaks.scratch_peak <= 2_000_000);
    }
}

test "S5-T2 NFR-13: the open, the first content query and the first both query on one handle at 10k files, under 64 MiB" {
    try titleRun(base_file_count);
}

test "S5-T2 NFR-13 scale: the same at 15,000 files" {
    if (!scaleEnabled()) {
        std.debug.print("S5-T2 NFR-13 scale: skipped ({s}=1 runs it)\n", .{scale_variable});
        return error.SkipZigTest;
    }
    try titleRun(15_000);
}

test "S5-T2 NFR-13 scale: the same at 20,000 files (information)" {
    if (!scaleEnabled()) {
        std.debug.print("S5-T2 NFR-13 scale: skipped ({s}=1 runs it)\n", .{scale_variable});
        return error.SkipZigTest;
    }
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const a = arena.allocator();
    var corpus = std.testing.tmpDir(.{ .iterate = true });
    defer corpus.cleanup();
    var out = std.testing.tmpDir(.{ .iterate = true });
    defer out.cleanup();
    try generateCorpus(a, corpus.dir, 20_000);
    _ = try indexer.indexFolderIncremental(a, io, corpus.dir, out.dir, .v2, chunker.default_max_chars, chunker.default_overlap_lines, .{ .filename_index = true });
    const peaks = try titlePeaks(out.dir, scale_cap_bytes, "the doc", "doc the");
    std.debug.print("S5-T2 NFR-13 20000 files (information), one handle, peak live bytes: open {d} first content {d} first both {d}; the derive alone: peak {d}, kept {d} (title block {d}); working arrays peak {d}\n", .{ peaks.open, peaks.content, peaks.both, peaks.derive_peak, peaks.kept, peaks.block, peaks.scratch_peak });
}

// --- S4-T8 ruling 3: the open's resident bytes, by table ---------------------

/// A pass-through allocator that keeps the live bytes requested of it, so a
/// table's own size is measured beside what the arena holds for it.
const Counting = struct {
    parent: std.mem.Allocator,
    live: usize = 0,

    fn allocator(self: *Counting) std.mem.Allocator {
        return .{ .ptr = self, .vtable = &.{ .alloc = alloc, .resize = resize, .remap = remap, .free = free } };
    }

    fn alloc(ctx: *anyopaque, len: usize, alignment: std.mem.Alignment, ret_addr: usize) ?[*]u8 {
        const self: *Counting = @ptrCast(@alignCast(ctx));
        const result = self.parent.rawAlloc(len, alignment, ret_addr) orelse return null;
        self.live += len;
        return result;
    }

    fn resize(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret_addr: usize) bool {
        const self: *Counting = @ptrCast(@alignCast(ctx));
        if (!self.parent.rawResize(memory, alignment, new_len, ret_addr)) return false;
        self.live = self.live - memory.len + new_len;
        return true;
    }

    fn remap(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, new_len: usize, ret_addr: usize) ?[*]u8 {
        const self: *Counting = @ptrCast(@alignCast(ctx));
        const result = self.parent.rawRemap(memory, alignment, new_len, ret_addr) orelse return null;
        self.live = self.live - memory.len + new_len;
        return result;
    }

    fn free(ctx: *anyopaque, memory: []u8, alignment: std.mem.Alignment, ret_addr: usize) void {
        const self: *Counting = @ptrCast(@alignCast(ctx));
        self.parent.rawFree(memory, alignment, ret_addr);
        self.live -= memory.len;
    }
};

/// What `snapshot_open.openScopedWith` allocates, in its order (S4-T9): the
/// manifest's bytes, read once into a buffer of their own from the blocks
/// allocator (its counts size the block); the one exact block from the same
/// allocator (`snapshot_open.OpenBlock`: the decoded documents, terms,
/// vectors, postings and document lengths, the manifest's copy; S6-T35: not
/// the documents and lexical sections, which are mapped read-only and so are
/// not in the capped allocator at all); the decode into it (nothing
/// allocated); the manifest's buffer freed; then, in the arena, the parsed
/// meta and the folder (`scope.Loads`, `scope.Folder`, the per-document
/// roots). Nothing is reserved for the source or the filename sections.
pub const OpenPart = enum { manifest, block, decode, manifest_freed, meta, folder };

pub const OpenParts = struct {
    /// Bytes requested by each part (of the blocks allocator or the arena;
    /// negative: freed).
    requested: [std.meta.fields(OpenPart).len]i64 = @splat(0),
    /// Bytes the capped allocator held after the part minus before it (the
    /// block exactly, the arena's blocks with their slack).
    held: [std.meta.fields(OpenPart).len]i64 = @splat(0),
    peak: usize = 0,
    /// Live bytes when the open's steps are done.
    live: usize = 0,
    /// The block's parts (bytes) and its length. S6-T35: the two sections'
    /// sizes are the bytes mapped, not part of the block.
    manifest_bytes: usize = 0,
    documents_section: usize = 0,
    lexical_section: usize = 0,
    documents: usize = 0,
    vectors: usize = 0,
    terms: usize = 0,
    postings: usize = 0,
    document_lengths: usize = 0,
    block_total: usize = 0,
    /// Not in the open: the source section's bytes and the filename block's
    /// size (`filename_field.loadReservation`), allocated at first use.
    source_section: usize = 0,
    filename_block: usize = 0,
    document_count: usize = 0,
    term_count: usize = 0,
    posting_count: usize = 0,
    vector_dimensions: usize = 0,
    /// S6-T4: a `HYBLEX03` section's decoded term text (its header's
    /// `term_text_bytes`; 0 for v1 and v2, whose terms are slices of the
    /// section).
    term_text: usize = 0,
    /// S6-T7: what a record v5 documents section decodes into the arena
    /// (`segment_v5.decode`): its paths (`path_bytes`) and a 20-byte hex id
    /// per record (at most); 0 for v4, whose fields are slices.
    documents_text: usize = 0,
    /// S6-T48: an encoded handle holds no term or posting arrays; its
    /// dictionary table is at most one 24-byte block record and one first
    /// term per 64 terms (the bound the bar allows; `dictionary_resident` is
    /// what it holds).
    encoded: bool = false,
    dictionary_bound: usize = 0,
    dictionary_resident: usize = 0,

    /// S4-T9 ruling 3, the formula bar: the manifest's bytes and the tables
    /// decoded from the two sections (from the manifest's counts and the
    /// struct sizes, and since S6-T4 the term text a v3 section decodes, and
    /// since S6-T7 the paths and ids a record v5 section decodes), plus
    /// 1 MiB. S6-T35: the two sections are no longer in it, because the open
    /// maps them instead of reading them into the block (the bar was 25.7 MB
    /// on the 10,000-file index and the open peaks at 13.0 MB: the 12.3 MB
    /// of the two sections).
    pub fn bar(parts: OpenParts) usize {
        return parts.manifest_bytes + parts.tableBytes() + bar_slack_bytes;
    }

    pub fn tableBytes(parts: OpenParts) usize {
        return parts.document_count * @sizeOf(hybrid.Document) + parts.document_count * parts.vector_dimensions * @sizeOf(f32) +
            (if (parts.encoded) parts.dictionary_bound else parts.term_count * @sizeOf(postings.TermEntry) + parts.posting_count * @sizeOf(postings.Posting) + parts.term_text) +
            parts.document_count * @sizeOf(u32) + parts.documents_text;
    }
};

pub const bar_slack_bytes: usize = 1024 * 1024;

/// A section file mapped read-only and private (`snapshot_open.mapSection`).
fn mapReplay(dir: std.Io.Dir, name: []const u8, len: usize) !engine_module.MappedBytes {
    const file = try dir.openFile(io, name, .{});
    defer file.close(io);
    return std.posix.mmap(null, len, .{ .READ = true }, .{ .TYPE = .PRIVATE }, file.handle, 0);
}

/// `snapshot_open.openScopedWith`'s allocations replayed one step at a time
/// over the same `Capped` and arena as `measure`, recording after each. Its
/// peak equals `measure`'s open peak (checked by the caller), so the parts
/// add up to the open the other tests measure.
fn attributeOpen(dir: std.Io.Dir) !OpenParts {
    var capped = Capped{ .parent = std.heap.page_allocator, .cap = scale_cap_bytes };
    var engine_arena = std.heap.ArenaAllocator.init(capped.allocator());
    defer engine_arena.deinit();
    var counting_blocks = Counting{ .parent = capped.allocator() };
    var counting_arena = Counting{ .parent = engine_arena.allocator() };
    const blocks = counting_blocks.allocator();
    const allocator = counting_arena.allocator();
    var parts = OpenParts{};
    var last_requested: i64 = 0;
    var last_held: i64 = 0;
    const Mark = struct {
        fn at(p: *OpenParts, b: *const Counting, c: *const Counting, k: *const Capped, part: OpenPart, requested: *i64, held: *i64) void {
            const now_requested: i64 = @intCast(b.live + c.live);
            const now_held: i64 = @intCast(k.live);
            p.requested[@intFromEnum(part)] = now_requested - requested.*;
            p.held[@intFromEnum(part)] = now_held - held.*;
            requested.* = now_requested;
            held.* = now_held;
        }
    };

    var manifest_file = try dir.openFile(io, publication.current_manifest_file, .{});
    const manifest_stat = try manifest_file.stat(io);
    manifest_file.close(io);
    const manifest_read = try blocks.alloc(u8, @intCast(manifest_stat.size));
    const manifest_first = try dir.readFile(io, publication.current_manifest_file, manifest_read);
    // S6-T35: the two sections are mapped, as `snapshot_open.loadEngine`
    // does, and have no area in the block.
    const decodes_before = manifest.test_decodes.load(.monotonic);
    const decoded = try manifest.decode(manifest_first);
    var sized = decoded;
    const documents_map = try mapReplay(dir, sized.documents_file, sized.documents_bytes);
    defer std.posix.munmap(documents_map);
    const lexical_map = try mapReplay(dir, sized.lexical_file, sized.lexical_bytes);
    defer std.posix.munmap(lexical_map);
    sized.documents_bytes = 0;
    sized.lexical_bytes = 0;
    const encoded = snapshot_open.encodedLayout(sized);
    if (encoded) {
        sized.term_count = 0;
        sized.posting_count = 0;
    }
    const layout = try snapshot_open.OpenBlock.of(sized, manifest_first.len);
    Mark.at(&parts, &counting_blocks, &counting_arena, &capped, .manifest, &last_requested, &last_held);

    const block = try blocks.alignedAlloc(u8, .fromByteUnits(engine_module.open_block_alignment), layout.total);
    defer blocks.free(block);
    const manifest_encoded = block[layout.manifest..][0..manifest_first.len];
    @memcpy(manifest_encoded, manifest_first);
    // S6-T64: the open decodes once and moves the value onto the copy, and so does the replay.
    const metadata = manifest.rebind(decoded, manifest_first, manifest_encoded);
    try std.testing.expectEqual(decodes_before + 1, manifest.test_decodes.load(.monotonic));
    const snapshot = publication.LoadedSnapshot{
        .metadata = metadata,
        .manifest_encoded = manifest_encoded,
        .documents_encoded = documents_map,
        .lexical_encoded = lexical_map,
    };
    Mark.at(&parts, &counting_blocks, &counting_arena, &capped, .block, &last_requested, &last_held);
    parts.manifest_bytes = manifest_first.len;
    parts.documents_section = metadata.documents_bytes;
    parts.lexical_section = metadata.lexical_bytes;
    parts.documents = layout.terms - layout.documents;
    parts.terms = layout.vectors - layout.terms;
    parts.vectors = layout.postings - layout.vectors;
    parts.postings = layout.document_lengths - layout.postings;
    parts.document_lengths = layout.manifest - layout.document_lengths;
    parts.block_total = layout.total;
    parts.source_section = metadata.source_bytes;
    parts.filename_block = filename_field.loadReservation(metadata);
    parts.document_count = metadata.document_count;
    parts.term_count = metadata.term_count;
    parts.posting_count = metadata.posting_count;
    parts.vector_dimensions = metadata.vector_dimensions;
    parts.encoded = encoded;
    parts.term_text = if (encoded) 0 else (try lexical_segment.inspect(snapshot.lexical_encoded)).term_text_bytes;
    const documents_header = try @import("core").segment.inspect(snapshot.documents_encoded);
    if (documents_header.format_version == @import("core").segment.version_v5) parts.documents_text = documents_header.v5.path_bytes + 20 * documents_header.document_count;

    const Slice = struct {
        fn of(comptime T: type, bytes: engine_module.OpenBlockBytes, offset: usize, count: usize) []T {
            if (count == 0) return &.{};
            const first: [*]T = @ptrCast(@alignCast(bytes.ptr + offset));
            return first[0..count];
        }
    };
    const opened = try engine_module.Engine.openWith(
        snapshot,
        Slice.of(hybrid.Document, block, layout.documents, metadata.document_count),
        Slice.of(f32, block, layout.vectors, metadata.document_count * metadata.vector_dimensions),
        Slice.of(postings.TermEntry, block, layout.terms, if (encoded) 0 else metadata.term_count),
        Slice.of(postings.Posting, block, layout.postings, if (encoded) 0 else metadata.posting_count),
        Slice.of(u32, block, layout.document_lengths, metadata.document_count),
        .{ .validate_positions = false, .term_text_allocator = allocator, .documents_allocator = allocator, .encoded = if (encoded) .{ .io = io, .allocator = blocks } else null },
    );
    if (opened.lexical_index.dictionary) |d| {
        parts.dictionary_resident = d.residentBytes();
        parts.dictionary_bound = (metadata.term_count / 64 + 1) * (@sizeOf(@TypeOf(d.blocks[0])) + d.max_term);
    }
    Mark.at(&parts, &counting_blocks, &counting_arena, &capped, .decode, &last_requested, &last_held);
    blocks.free(manifest_read);
    Mark.at(&parts, &counting_blocks, &counting_arena, &capped, .manifest_freed, &last_requested, &last_held);

    const meta: ?manifest.Meta = if (metadata.meta.len != 0) try manifest.parseMeta(allocator, metadata.meta) else null;
    Mark.at(&parts, &counting_blocks, &counting_arena, &capped, .meta, &last_requested, &last_held);
    const loads = try allocator.create(scope.Loads);
    loads.* = .{ .io = io, .allocator = allocator, .blocks = blocks, .documents = opened.documents, .index = opened.lexical_index };
    const folder = try allocator.create(scope.Folder);
    folder.* = try scope.Folder.build(allocator, meta, loads);
    Mark.at(&parts, &counting_blocks, &counting_arena, &capped, .folder, &last_requested, &last_held);
    parts.peak = capped.peak;
    parts.live = capped.live;
    return parts;
}

/// Print the open's parts over the index `label` names, assert the formula bar
/// (S4-T9 ruling 3) on `open_peak` (`measure`'s open over the same index),
/// and check that the replay's peak is that open's.
fn printOpenParts(dir: std.Io.Dir, label: []const u8, open_peak: usize) !void {
    const parts = try attributeOpen(dir);
    std.debug.print("S4-T9 NFR-13 open by table, {s} (requested/held B):", .{label});
    var held_sum: i64 = 0;
    for (std.enums.values(OpenPart), parts.requested, parts.held) |part, requested, held| {
        std.debug.print(" {s} {d}/{d}", .{ @tagName(part), requested, held });
        held_sum += held;
    }
    std.debug.print("; block {d}: documents {d}, terms {d}, vectors {d}, postings {d}, document lengths {d}, manifest {d}; mapped, not in the block: documents section {d}, lexical section {d}; not in the open: source section {d}, filename block {d}; documents {d}, terms {d}, postings {d}, vector dimensions {d}; sizes Document {d}, TermEntry {d}, Posting {d}; held {d}, peak {d}, measured open {d}\n", .{
        parts.block_total,        parts.documents,             parts.terms,               parts.vectors,         parts.postings,
        parts.document_lengths,   parts.manifest_bytes,        parts.documents_section,   parts.lexical_section, parts.source_section,
        parts.filename_block,     parts.document_count,        parts.term_count,          parts.posting_count,   parts.vector_dimensions,
        @sizeOf(hybrid.Document), @sizeOf(postings.TermEntry), @sizeOf(postings.Posting), held_sum,              parts.peak,
        open_peak,
    });
    const bar = parts.bar();
    std.debug.print("S4-T9 NFR-13 formula bar, {s}: open peak {d} <= manifest {d} + decoded tables {d} + {d} = {d} (margin {d}); the sections, mapped and not counted: documents {d}, lexical {d}\n", .{
        label, open_peak, parts.manifest_bytes, parts.tableBytes(), bar_slack_bytes, bar, @as(i64, @intCast(bar)) - @as(i64, @intCast(open_peak)), parts.documents_section, parts.lexical_section,
    });
    try std.testing.expect(open_peak <= bar);
    try std.testing.expectEqual(open_peak, parts.peak);
    try std.testing.expectEqual(@as(i64, @intCast(parts.live)), held_sum);
}

// --- S5-T3 restated ruling 8 (f)-(h): fuzzy-v1 under the cap ---------------

const fuzzy = @import("core").fuzzy;

/// A dictionary word of 7+ ASCII letters whose neighbour swap (letters 3
/// and 4) is in neither the dictionary nor the title field: typed, it
/// triggers and expands back to the word.
fn triggeringWord(a: std.mem.Allocator, index: postings.Index, field: *const title_field.Field) ![]const u8 {
    const text = try a.alloc(u8, index.termBufferLength());
    const probe_text = try a.alloc(u8, index.termBufferLength());
    var cursor = try index.cursorFrom(0, text);
    while (try cursor.next()) |found| {
        const term = found.term;
        if (term.len < 7) continue;
        const letters = for (term) |c| {
            if (c < 'a' or c > 'z') break false;
        } else true;
        if (!letters or term[2] == term[3]) continue;
        const typed = try a.dupe(u8, term);
        std.mem.swap(u8, &typed[2], &typed[3]);
        if ((try index.lookup(typed, probe_text)) != null or field.lookup(typed) != null) continue;
        return typed;
    }
    return error.NoTriggeringWord;
}

const FuzzyPeaks = struct { typed: []const u8, content: usize, content_left: usize, both: usize, both_left: usize, before: usize, scan_peak: usize, scan_left: usize, members: usize };

fn fuzzyPeaks(a: std.mem.Allocator, dir: std.Io.Dir, cap: usize) !FuzzyPeaks {
    var result: FuzzyPeaks = undefined;
    var capped = Capped{ .parent = std.heap.page_allocator, .cap = cap };
    var engine_arena = std.heap.ArenaAllocator.init(capped.allocator());
    defer engine_arena.deinit();
    const opened = try snapshot_open.openScopedWith(.{ .blocks = capped.allocator(), .arena = engine_arena.allocator() }, io, dir);
    defer snapshot_open.close(opened.engine, opened.folder);
    // S6-T48: "nothing kept" is about the query's own memory; the handle's
    // list cache (bounded, tested on its own) is held at nothing here.
    if (opened.engine.lexical_index.dictionary) |d| d.setCeilingForTest(0);
    const scoped = service_module.ScopedService{ .service = .{ .engine = opened.engine, .folder = opened.folder } };
    // Warm: the title field and every lazily read table, through queries
    // that do not trigger, so the triggering ones below add only their own.
    for ([_][]const u8{ "the doc", "doc the" }, 0..) |warm, i| {
        var op_arena = std.heap.ArenaAllocator.init(capped.allocator());
        defer op_arena.deinit();
        const o = op_arena.allocator();
        if (i == 0) {
            _ = try scoped.searchKnowledge(o, warm, &.{}, .{ .retrieval_mode = .lexical }, .{}, try o.alloc(hybrid.Result, 10), try o.alloc(engine_module.Evidence, 10), null);
        } else _ = try opened.engine.queryFields(o, warm, .both, .{ .retrieval_mode = .lexical });
    }
    const field = try opened.folder.titleField();
    result.typed = try triggeringWord(a, opened.engine.lexical_index, field);
    result.before = capped.live;
    {
        var op_arena = std.heap.ArenaAllocator.init(capped.allocator());
        const o = op_arena.allocator();
        _ = capped.markPeak();
        var trace = hybrid.Trace{ .allocator = o, .io = io };
        const evidence = try scoped.searchKnowledge(o, result.typed, &.{}, .{ .retrieval_mode = .lexical }, .{}, try o.alloc(hybrid.Result, 10), try o.alloc(engine_module.Evidence, 10), &trace);
        try std.testing.expect(evidence.len > 0);
        try std.testing.expectEqual(@as(usize, 1), trace.expanded.items.len);
        result.content = capped.peak;
        op_arena.deinit();
        result.content_left = capped.live;
    }
    {
        var op_arena = std.heap.ArenaAllocator.init(capped.allocator());
        _ = capped.markPeak();
        const hits = try opened.engine.queryFields(op_arena.allocator(), result.typed, .both, .{ .retrieval_mode = .lexical });
        try std.testing.expect(hits.len > 0);
        result.both = capped.peak;
        op_arena.deinit();
        result.both_left = capped.live;
    }
    try std.testing.expectEqual(@as(usize, 0), capped.refused);
    // One scan with its group and scorer arrays, on a cap of its own.
    var scan = Capped{ .parent = std.heap.page_allocator, .cap = cap };
    const s = scan.allocator();
    const context = fuzzy.Context{ .index = opened.engine.lexical_index, .documents = opened.engine.documents, .title = field, .options = .{} };
    var groups = (try fuzzy.compute(s, context, &.{result.typed})) orelse return error.NoGroup;
    var terms = try fuzzy.scorerTerms(s, &.{}, null, groups);
    result.members = groups.items[0].members.len;
    terms.deinit(s);
    groups.deinit(s);
    result.scan_peak = scan.peak;
    result.scan_left = scan.live;
    return result;
}

fn fuzzyRun(file_count: usize) !void {
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const a = arena.allocator();
    var corpus = std.testing.tmpDir(.{ .iterate = true });
    defer corpus.cleanup();
    var out = std.testing.tmpDir(.{ .iterate = true });
    defer out.cleanup();
    try generateCorpus(a, corpus.dir, file_count);
    _ = try indexer.indexFolderIncremental(a, io, corpus.dir, out.dir, .v2, chunker.default_max_chars, chunker.default_overlap_lines, .{ .filename_index = true });
    const peaks = try fuzzyPeaks(a, out.dir, scale_cap_bytes);
    std.debug.print("S5-T3 NFR-13 {d} files, one handle, typed {s}: live before {d}; triggering content peak {d} (left {d}), both peak {d} (left {d}); one scan with its group and scorer arrays: peak {d} (left {d}), {d} members\n", .{ file_count, peaks.typed, peaks.before, peaks.content, peaks.content_left, peaks.both, peaks.both_left, peaks.scan_peak, peaks.scan_left, peaks.members });
    // (f) nothing kept: the live bytes after each triggering query are the
    // live bytes before it.
    try std.testing.expectEqual(peaks.before, peaks.content_left);
    try std.testing.expectEqual(peaks.before, peaks.both_left);
    // (g) one scan's transient, the group arrays included, at most 256 KiB.
    try std.testing.expect(peaks.scan_peak <= 256 * 1024);
    try std.testing.expectEqual(@as(usize, 0), peaks.scan_left);
    // (h) both triggering queries on the one handle under 64 MiB.
    try std.testing.expect(peaks.content <= cap_bytes and peaks.both <= cap_bytes);
}

test "S5-T3 NFR-13: a triggering content and both query at 10k files: nothing kept, one scan under 256 KiB, under 64 MiB" {
    try fuzzyRun(base_file_count);
}

test "S5-T3 NFR-13 scale: the same at 15,000 files" {
    if (!scaleEnabled()) {
        std.debug.print("S5-T3 NFR-13 scale: skipped ({s}=1 runs it)\n", .{scale_variable});
        return error.SkipZigTest;
    }
    try fuzzyRun(15_000);
}

test "S5-T3 NFR-13 scale: the same at 20,000 files (information)" {
    if (!scaleEnabled()) {
        std.debug.print("S5-T3 NFR-13 scale: skipped ({s}=1 runs it)\n", .{scale_variable});
        return error.SkipZigTest;
    }
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const a = arena.allocator();
    var corpus = std.testing.tmpDir(.{ .iterate = true });
    defer corpus.cleanup();
    var out = std.testing.tmpDir(.{ .iterate = true });
    defer out.cleanup();
    try generateCorpus(a, corpus.dir, 20_000);
    _ = try indexer.indexFolderIncremental(a, io, corpus.dir, out.dir, .v2, chunker.default_max_chars, chunker.default_overlap_lines, .{ .filename_index = true });
    const peaks = try fuzzyPeaks(a, out.dir, scale_cap_bytes);
    std.debug.print("S5-T3 NFR-13 20000 files (information), typed {s}: live before {d}; triggering content peak {d} (left {d}), both peak {d} (left {d}); one scan peak {d}\n", .{ peaks.typed, peaks.before, peaks.content, peaks.content_left, peaks.both, peaks.both_left, peaks.scan_peak });
}

// --- S5-T4 restated bounds (h) and (i): fold-groups-v1 under the cap -------

const fold = @import("core").fold;

const FoldPeaks = struct {
    content: usize,
    both: usize,
    before: usize,
    first_kept: usize,
    map_kept: usize,
    map_entries: usize,
    second_left: usize,
    both_left: usize,
    build_peak: usize,
    build_left: usize,
};

/// On one capped handle: warm queries with fold-groups-v1 off (the title
/// field and every lazily read table), then the first grouped content query
/// (it derives the key map, which stays), a second one and a grouped both
/// query (each keeps nothing); then the key map's build alone on a cap of
/// its own.
fn foldPeaks(dir: std.Io.Dir, cap: usize, typed: []const u8) !FoldPeaks {
    var result: FoldPeaks = undefined;
    var capped = Capped{ .parent = std.heap.page_allocator, .cap = cap };
    var engine_arena = std.heap.ArenaAllocator.init(capped.allocator());
    defer engine_arena.deinit();
    const opened = try snapshot_open.openScopedWith(.{ .blocks = capped.allocator(), .arena = engine_arena.allocator() }, io, dir);
    defer snapshot_open.close(opened.engine, opened.folder);
    // S6-T48: what these figures count is the key map, so the handle's list
    // cache (bounded and measured by its own tests) is held at nothing.
    if (opened.engine.lexical_index.dictionary) |d| d.setCeilingForTest(0);
    const scoped = service_module.ScopedService{ .service = .{ .engine = opened.engine, .folder = opened.folder } };
    const off = hybrid.SearchOptions{ .retrieval_mode = .lexical, .fold = false };
    for (0..2) |i| {
        var op_arena = std.heap.ArenaAllocator.init(capped.allocator());
        defer op_arena.deinit();
        const o = op_arena.allocator();
        if (i == 0) {
            _ = try scoped.searchKnowledge(o, "the doc", &.{}, off, .{}, try o.alloc(hybrid.Result, 10), try o.alloc(engine_module.Evidence, 10), null);
        } else _ = try opened.engine.queryFields(o, "doc the", .both, off);
    }
    result.before = capped.live;
    _ = capped.markPeak();
    const on = hybrid.SearchOptions{ .retrieval_mode = .lexical };
    for (0..2) |i| {
        var op_arena = std.heap.ArenaAllocator.init(capped.allocator());
        const o = op_arena.allocator();
        var trace = hybrid.Trace{ .allocator = o, .io = io };
        const evidence = try scoped.searchKnowledge(o, typed, &.{}, on, .{}, try o.alloc(hybrid.Result, 10), try o.alloc(engine_module.Evidence, 10), &trace);
        try std.testing.expect(evidence.len > 0);
        try std.testing.expectEqual(@as(usize, 1), trace.grouped.items.len);
        op_arena.deinit();
        if (i == 0) result.first_kept = capped.live - result.before else result.second_left = capped.live;
    }
    result.content = capped.peak;
    const map = opened.folder.loads.key_map;
    result.map_kept = map.keptBytes();
    result.map_entries = map.len();
    {
        var op_arena = std.heap.ArenaAllocator.init(capped.allocator());
        _ = capped.markPeak();
        const hits = try opened.engine.queryFields(op_arena.allocator(), typed, .both, on);
        try std.testing.expect(hits.len > 0);
        result.both = capped.peak;
        op_arena.deinit();
        result.both_left = capped.live;
    }
    try std.testing.expectEqual(@as(usize, 0), capped.refused);
    try std.testing.expectEqual(@as(u32, 1), opened.folder.loads.key_map_loads);
    var build = Capped{ .parent = std.heap.page_allocator, .cap = cap };
    const s = build.allocator();
    var again = try fold.KeyMap.deriveIndexed(s, s, opened.engine.lexical_index, try opened.folder.titleField());
    try std.testing.expectEqual(result.map_kept, again.keptBytes());
    again.deinit(s);
    result.build_peak = build.peak;
    result.build_left = build.live;
    return result;
}

fn foldRun(file_count: usize, gated: bool) !void {
    return foldRunTyped(file_count, gated, "system", "S5-T4");
}

fn foldRunTyped(file_count: usize, gated: bool, typed: []const u8, task: []const u8) !void {
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const a = arena.allocator();
    var corpus = std.testing.tmpDir(.{ .iterate = true });
    defer corpus.cleanup();
    var out = std.testing.tmpDir(.{ .iterate = true });
    defer out.cleanup();
    try generateCorpus(a, corpus.dir, file_count);
    _ = try indexer.indexFolderIncremental(a, io, corpus.dir, out.dir, .v2, chunker.default_max_chars, chunker.default_overlap_lines, .{ .filename_index = true });
    // `system`: held by no chunk; `systems` (the topic heading) shares its key.
    // S5-T5: `hashing`: held by no chunk; `hash` (the topic heading) is one of
    // R's forms (fold-groups-v2), its only member.
    const peaks = try foldPeaks(out.dir, scale_cap_bytes, typed);
    std.debug.print("{s} NFR-13 {d} files{s}, one handle, typed {s}: live before {d}; first grouped content query keeps {d} (the key map: {d} entries, {d} B); content peak {d}; second content query left {d}, grouped both peak {d} (left {d}); the key map's build alone: peak {d} (left {d})\n", .{ task, file_count, if (gated) "" else " (information)", typed, peaks.before, peaks.first_kept, peaks.map_entries, peaks.map_kept, peaks.content, peaks.second_left, peaks.both, peaks.both_left, peaks.build_peak, peaks.build_left });
    if (!gated) return;
    // (h) the key map kept, at most 64 KiB, and nothing else; nothing kept
    // between queries; the build's peak at most 1.0 MB.
    try std.testing.expectEqual(peaks.map_kept, peaks.first_kept);
    try std.testing.expect(peaks.map_kept <= 64 * 1024);
    try std.testing.expectEqual(peaks.before + peaks.first_kept, peaks.second_left);
    try std.testing.expectEqual(peaks.second_left, peaks.both_left);
    try std.testing.expect(peaks.build_peak <= 1_000_000);
    try std.testing.expectEqual(@as(usize, 0), peaks.build_left);
    // (i) the open with a grouped content and both query, one handle, under 64 MiB.
    try std.testing.expect(peaks.content <= cap_bytes and peaks.both <= cap_bytes);
}

test "S5-T4 NFR-13: a grouped content and both query at 10k files: the key map alone kept (<= 64 KiB), its build <= 1.0 MB, under 64 MiB" {
    try foldRun(base_file_count, true);
}

test "S5-T4 NFR-13 scale: the same at 15,000 files" {
    if (!scaleEnabled()) {
        std.debug.print("S5-T4 NFR-13 scale: skipped ({s}=1 runs it)\n", .{scale_variable});
        return error.SkipZigTest;
    }
    try foldRun(15_000, true);
}

test "S5-T4 NFR-13 scale: the same at 20,000 files (information)" {
    if (!scaleEnabled()) {
        std.debug.print("S5-T4 NFR-13 scale: skipped ({s}=1 runs it)\n", .{scale_variable});
        return error.SkipZigTest;
    }
    try foldRun(20_000, false);
}

// --- S5-T5 bounds: fold-groups-v2 keeps nothing beyond fold-groups-v1 -------

test "S5-T5 NFR-13: a content and both query grouped through R alone at 10k files: the key map alone kept, nothing between queries, under 64 MiB" {
    try foldRunTyped(base_file_count, true, "hashing", "S5-T5");
}

test "S5-T5 NFR-13 scale: the same at 15,000 files" {
    if (!scaleEnabled()) {
        std.debug.print("S5-T5 NFR-13 scale: skipped ({s}=1 runs it)\n", .{scale_variable});
        return error.SkipZigTest;
    }
    try foldRunTyped(15_000, true, "hashing", "S5-T5");
}
