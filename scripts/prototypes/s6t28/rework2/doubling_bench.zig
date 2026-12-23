//! S6-T28 rework 2, ruling T2: the profile's time per byte as a file doubles, for every hostile shape. Not engine
//! code. Built against the engine's own `zig/src/core/` (`profile.fields`, `profile.fieldsKept` and the chunker only):
//!
//!     zig build-exe -OReleaseSmall --dep core -Mroot=scripts/prototypes/s6t28/rework2/doubling_bench.zig \
//!         -Mcore=zig/src/core/core.zig -lc -femit-bin=<scratch>/doubling_bench
//!     <scratch>/doubling_bench FOLDER ROUNDS
//!
//! FOLDER holds the files `doubling_shapes.py` writes (`<shape>.<size>.<ext>`). Every file is read first; then,
//! ROUNDS times, for each file: the chunker as `apply` runs it (`chunkForPathKeeping`, default window; not timed),
//! then `profile.fieldsKept` on what it kept (the profile as a build makes it) and `profile.fields` (nothing
//! shared), each timed on its own, the arena reset after each. Prints one line per file: its name, its bytes, and
//! for each of the two the least time over the rounds in ms and per byte in ns.
const std = @import("std");
const profile = @import("core").profile;
const chunker = @import("core").chunker;

fn awake(io: std.Io) u64 {
    return @intCast(std.Io.Clock.awake.now(io).nanoseconds);
}

fn lessThan(_: void, a: []const u8, b: []const u8) bool {
    return std.mem.order(u8, a, b) == .lt;
}

pub fn main(init: std.process.Init) !void {
    const gpa = init.gpa;
    const io = init.io;
    var args = init.minimal.args.iterate();
    _ = args.next();
    const folder = args.next() orelse return error.Usage;
    const rounds = try std.fmt.parseInt(usize, args.next() orelse "5", 10);
    var arena_state = std.heap.ArenaAllocator.init(gpa);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var root = try std.Io.Dir.cwd().openDir(io, folder, .{ .iterate = true });
    defer root.close(io);
    var paths = std.ArrayList([]const u8).empty;
    var it = root.iterate();
    while (try it.next(io)) |entry| {
        if (entry.kind != .file or entry.name[0] == '.') continue;
        try paths.append(arena, try arena.dupe(u8, entry.name));
    }
    std.mem.sort([]const u8, paths.items, {}, lessThan);
    const contents = try arena.alloc([]const u8, paths.items.len);
    for (paths.items, contents) |path, *content| {
        const stat = try root.statFile(io, path, .{});
        const buffer = try arena.alloc(u8, @intCast(stat.size));
        content.* = try root.readFile(io, path, buffer);
    }
    var scratch = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer scratch.deinit();
    var chunk_arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer chunk_arena.deinit();
    const kept_min = try arena.alloc(u64, paths.items.len);
    const plain_min = try arena.alloc(u64, paths.items.len);
    @memset(kept_min, std.math.maxInt(u64));
    @memset(plain_min, std.math.maxInt(u64));
    for (0..rounds) |_| {
        for (paths.items, contents, 0..) |path, data, k| {
            var kept = chunker.Kept{};
            _ = chunker.chunkForPathKeeping(chunk_arena.allocator(), path, data, chunker.default_max_chars, chunker.default_overlap_lines, &kept) catch {
                kept = .{};
            };
            var t0 = awake(io);
            _ = try profile.fieldsKept(scratch.allocator(), path, data, &kept);
            var t1 = awake(io);
            kept_min[k] = @min(kept_min[k], t1 - t0);
            _ = scratch.reset(.retain_capacity);
            t0 = awake(io);
            _ = try profile.fields(scratch.allocator(), path, data);
            t1 = awake(io);
            plain_min[k] = @min(plain_min[k], t1 - t0);
            _ = scratch.reset(.retain_capacity);
            _ = chunk_arena.reset(.retain_capacity);
        }
    }
    std.debug.print("{s}: {d} files, {d} rounds; least over rounds\n", .{ folder, paths.items.len, rounds });
    std.debug.print("{s:<34} {s:>10} {s:>11} {s:>8} {s:>11} {s:>8}\n", .{ "file", "bytes", "kept ms", "ns/B", "fields ms", "ns/B" });
    for (paths.items, contents, kept_min, plain_min) |path, data, km, pm| {
        const n: f64 = @floatFromInt(data.len);
        std.debug.print("{s:<34} {d:>10} {d:>11.3} {d:>8.2} {d:>11.3} {d:>8.2}\n", .{
            path,                                     data.len,
            @as(f64, @floatFromInt(km)) / 1e6,        @as(f64, @floatFromInt(km)) / n,
            @as(f64, @floatFromInt(pm)) / 1e6,        @as(f64, @floatFromInt(pm)) / n,
        });
    }
}
