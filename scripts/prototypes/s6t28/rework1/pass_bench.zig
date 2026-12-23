//! S6-T28 rework 1, rulings Q1 to Q3: where `profile.fieldsKept` spends its time, stage by stage, over every file of a
//! folder, after the chunker has run on the file as `apply` runs it. Not engine code. It calls `profile.zig`'s private
//! stages, so it is built from a scratch copy of `zig/src/core/` in which they are made public (no other change),
//! with this file placed in that copy:
//!
//!     cp -R zig/src/core <scratch>/core && cp scripts/prototypes/s6t28/rework1/pass_bench.zig <scratch>/core/
//!     sed -i '' -E 's/^fn (decideWith|titleAndHeadings|scanBody|datesAt|datesField|numbersAt|rankScripts)\(/pub fn \1(/' \
//!         <scratch>/core/profile.zig
//!     sed -i '' -E 's/^const (Decided|BodyScan) /pub const \1 /' <scratch>/core/profile.zig
//!     zig build-exe -OReleaseSmall -Mroot=<scratch>/core/pass_bench.zig -femit-bin=<scratch>/pass_bench
//!     <scratch>/pass_bench FOLDER ROUNDS
//!
//! Every file is read first; then, ROUNDS times, for each file: the chunker (`chunkForPathKeeping`, as `apply` calls
//! it, default window) is timed, then each stage of `fieldsKept` on what it kept, in the order the function runs them,
//! then `fieldsKept` itself and `fields` (nothing shared) on their own; arenas reset per file as `apply` does. Prints
//! the least over the rounds of each stage's sum, in ms.
const std = @import("std");
const profile = @import("profile.zig");
const profile_section = @import("profile_section.zig");

fn awake(io: std.Io) u64 {
    return @intCast(std.Io.Clock.awake.now(io).nanoseconds);
}

fn lessThan(_: void, a: []const u8, b: []const u8) bool {
    return std.mem.order(u8, a, b) == .lt;
}

const names = [_][]const u8{ "chunker (main)", "decide", "title+headings", "body scan", "dates", "numbers", "scripts rank", "encode", "fieldsKept whole", "fields() unshared" };
const chunker = @import("chunker.zig");

pub fn main(init: std.process.Init) !void {
    const gpa = init.gpa;
    const io = init.io;
    var args = init.minimal.args.iterate();
    _ = args.next();
    const folder = args.next() orelse return error.Usage;
    const rounds = try std.fmt.parseInt(usize, args.next() orelse "3", 10);
    var arena_state = std.heap.ArenaAllocator.init(gpa);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var root = try std.Io.Dir.cwd().openDir(io, folder, .{ .iterate = true });
    defer root.close(io);
    var paths = std.ArrayList([]const u8).empty;
    var walker = try root.walk(arena);
    while (try walker.next(io)) |entry| {
        if (entry.kind != .file or entry.basename[0] == '.') continue;
        try paths.append(arena, try arena.dupe(u8, entry.path));
    }
    walker.deinit();
    std.mem.sort([]const u8, paths.items, {}, lessThan);
    const contents = try arena.alloc([]const u8, paths.items.len);
    var total: u64 = 0;
    for (paths.items, contents) |path, *content| {
        const stat = try root.statFile(io, path, .{});
        const buffer = try arena.alloc(u8, @intCast(stat.size));
        content.* = try root.readFile(io, path, buffer);
        total += stat.size;
    }
    var scratch = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer scratch.deinit();
    var chunk_arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer chunk_arena.deinit();
    var sums = [_]u64{0} ** names.len;
    var mins = [_]u64{std.math.maxInt(u64)} ** names.len;
    for (0..rounds) |_| {
        var t = [_]u64{0} ** names.len;
        var out = std.ArrayList(u8).empty;
        defer out.deinit(gpa);
        for (paths.items, contents) |path, data| {
            const a = scratch.allocator();
            const c = chunk_arena.allocator();
            var kept = chunker.Kept{};
            var t0 = awake(io);
            _ = chunker.chunkForPathKeeping(c, path, data, chunker.default_max_chars, chunker.default_overlap_lines, &kept) catch {
                kept = .{};
            };
            var t1 = awake(io);
            t[0] += t1 - t0;
            const bom = std.mem.startsWith(u8, data, "\xef\xbb\xbf");
            const body_lines: ?[]chunker.Line = if (kept.structure) |st| st.lines else if (!bom) kept.lines else null;
            const structure: ?*const @import("chunker_md.zig").Structure = if (kept.structure) |*st| st else null;
            t0 = awake(io);
            const decided = profile.decideWith(a, path, data, body_lines) catch continue;
            t1 = awake(io);
            t[1] += t1 - t0;
            t0 = t1;
            const named = try profile.titleAndHeadings(a, path, decided, structure);
            t1 = awake(io);
            t[2] += t1 - t0;
            t0 = t1;
            if (!decided.lines_are_text and !std.unicode.utf8ValidateSlice(decided.text)) continue;
            var anchors = std.ArrayList(usize).empty;
            const body = try profile.scanBody(a, decided.text, &anchors);
            t1 = awake(io);
            t[3] += t1 - t0;
            t0 = t1;
            const scan = try profile.datesAt(a, decided.text, anchors.items);
            const dates = try profile.datesField(a, scan);
            t1 = awake(io);
            t[4] += t1 - t0;
            t0 = t1;
            const numbers = try profile.numbersAt(a, decided.text, anchors.items, scan.spans);
            t1 = awake(io);
            t[5] += t1 - t0;
            t0 = t1;
            const scripts = try profile.rankScripts(a, &body.counts);
            t1 = awake(io);
            t[6] += t1 - t0;
            t0 = t1;
            try profile_section.encodeFields(&out, gpa, .{ .kind = decided.kind, .bytes = data.len, .lines = body.lines, .scripts = scripts, .title = named.title, .headings = named.headings, .dates = dates, .numbers = numbers, .table = decided.table });
            t1 = awake(io);
            t[7] += t1 - t0;
            _ = scratch.reset(.retain_capacity);
            t0 = awake(io);
            _ = try profile.fieldsKept(scratch.allocator(), path, data, &kept);
            t1 = awake(io);
            t[8] += t1 - t0;
            _ = scratch.reset(.retain_capacity);
            t0 = awake(io);
            _ = try profile.fields(scratch.allocator(), path, data);
            t1 = awake(io);
            t[9] += t1 - t0;
            _ = scratch.reset(.retain_capacity);
            _ = chunk_arena.reset(.retain_capacity);
        }
        for (t, 0..) |v, k| {
            sums[k] += v;
            mins[k] = @min(mins[k], v);
        }
    }
    std.debug.print("{s}: {d} files, {d} bytes, {d} rounds; least over rounds, ms\n", .{ folder, paths.items.len, total, rounds });
    var parts: u64 = 0;
    for (names, mins, 0..) |name, m, k| {
        if (k >= 1 and k < 8) parts += m;
        std.debug.print("  {s:<16} {d:>9.1}\n", .{ name, @as(f64, @floatFromInt(m)) / 1e6 });
    }
    std.debug.print("  {s:<16} {d:>9.1}\n", .{ "sum of stages 1-7", @as(f64, @floatFromInt(parts)) / 1e6 });
}
