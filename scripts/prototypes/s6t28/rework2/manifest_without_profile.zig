//! S6-T28 rework 2, ruling T10: a `MANIFEST` with its meta's `profile` key taken out, re-encoded, as the SHA-256 of
//! its bytes, so two indexes whose profile sections differ can be shown equal in every other manifest field. Not
//! engine code; the same steps as `zig/src/tests/direct_search_test.zig`'s `withoutProfileKey`.
//!
//!     zig build-exe -OReleaseSmall --dep core -Mroot=scripts/prototypes/s6t28/rework2/manifest_without_profile.zig \
//!         -Mcore=zig/src/core/core.zig -lc -femit-bin=<scratch>/manifest_without_profile
//!     <scratch>/manifest_without_profile INDEX_DIR/MANIFEST ...
const std = @import("std");
const manifest = @import("core").manifest;

pub fn main(init: std.process.Init) !void {
    const io = init.io;
    var arena_state = std.heap.ArenaAllocator.init(init.gpa);
    defer arena_state.deinit();
    const a = arena_state.allocator();
    var args = init.minimal.args.iterate();
    _ = args.next();
    while (args.next()) |path| {
        const bytes = try std.Io.Dir.cwd().readFileAlloc(io, path, a, .unlimited);
        var value = try manifest.decode(bytes);
        const binding = try manifest.profileBinding(a, value.meta);
        if (std.mem.lastIndexOf(u8, value.meta, ",\"profile\":")) |at| value.meta = try std.mem.concat(a, u8, &.{ value.meta[0..at], "}" });
        const stripped = try manifest.encode(value, try a.alloc(u8, try manifest.encodedLength(value)));
        var digest: [32]u8 = undefined;
        std.crypto.hash.sha2.Sha256.hash(stripped, &digest, .{});
        if (binding) |b| {
            std.debug.print("{x} {s} profile {s} {d} B\n", .{ digest, path, b.file, b.bytes });
        } else std.debug.print("{x} {s} no profile key\n", .{ digest, path });
    }
}
