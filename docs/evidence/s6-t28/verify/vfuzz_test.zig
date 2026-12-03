//! S6-T28 verifier: a section that passes its checksum but holds damaged records (ruling P2's "damaged section").
//! Not part of the build. Copy into a scratch export of the head's `zig/src/core/` and run, in Debug:
//!     VFUZZ_SECTION=<profile-1.hybprf> zig test vfuzz_test.zig
//! 1. 20,000 random mutations of the body (1-8 bytes changed, or a truncation), each with the header's body length
//!    and XXH3-64 checksum fixed up so `open` reaches the records: `open`, then `decodeFields` and the JSON writer on
//!    every entry. A panic is a finding (the safety checks are on in Debug).
//! 2. One crafted record: a date of 99999999 (YYYYMMDD with a 4-digit year cap broken) through `writeDate`.
const std = @import("std");
const section_module = @import("profile_section.zig");
const profile = @import("profile.zig");
const checksum = @import("checksum.zig");

fn fixUp(bytes: []u8) void {
    std.mem.writeInt(u64, bytes[16..24], bytes.len - section_module.header_len, .little);
    std.mem.writeInt(u64, bytes[24..32], checksum.compute(.xxh3_64, bytes[0..24], bytes[section_module.header_len..]), .little);
}

var beyond_year: usize = 0;

fn exercise(allocator: std.mem.Allocator, bytes: []const u8) !usize {
    const section = section_module.open(allocator, bytes) catch return 0;
    var written: usize = 0;
    for (section.entries) |entry| {
        const fields = section_module.decodeFields(allocator, entry.fields) catch continue;
        // Records `writeDate`/`writeMonth` would reach `unreachable` on (a year beyond 4 digits): counted, skipped,
        // so the run goes on to look for anything else.
        var bad = fields.dates.count > 0 and (fields.dates.earliest > 99991231 or fields.dates.latest > 99991231);
        for (fields.dates.months) |m| bad = bad or m > 9999 * 12 + 11;
        if (bad) {
            beyond_year += 1;
            continue;
        }
        var out: std.Io.Writer.Allocating = .init(allocator);
        var json = std.json.Stringify{ .writer = &out.writer };
        try profile.writeRecord(&json, fields, .{ .root_id = "v", .path = entry.path, .terms = &.{}, .modified_ms = entry.modified_ms, .content_hash = null, .same_as = 0 });
        written += 1;
    }
    return written;
}

test "verifier: mutated sections with fixed-up checksums" {
    var arena_state = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena_state.deinit();
    const path = std.c.getenv("VFUZZ_SECTION") orelse return error.SkipZigTest;
    const io = std.testing.io;
    const original = try std.Io.Dir.cwd().readFileAlloc(io, std.mem.span(path), std.testing.allocator, .unlimited);
    defer std.testing.allocator.free(original);
    var prng = std.Random.DefaultPrng.init(28);
    const random = prng.random();
    var opened: usize = 0;
    var records: usize = 0;
    var round: usize = 0;
    while (round < 20000) : (round += 1) {
        _ = arena_state.reset(.retain_capacity);
        const arena = arena_state.allocator();
        var bytes = try arena.dupe(u8, original);
        if (random.uintLessThan(u8, 10) == 0) {
            bytes = bytes[0 .. section_module.header_len + random.uintLessThan(usize, bytes.len - section_module.header_len)];
        } else {
            const changes = 1 + random.uintLessThan(u8, 8);
            for (0..changes) |_| {
                const at = section_module.header_len + random.uintLessThan(usize, bytes.len - section_module.header_len);
                bytes[at] = random.int(u8);
            }
        }
        if (random.uintLessThan(u8, 20) == 0) std.mem.writeInt(u32, bytes[12..16], random.int(u32), .little);
        fixUp(bytes);
        const n = try exercise(arena, bytes);
        if (n > 0) opened += 1;
        records += n;
    }
    std.debug.print("\nvfuzz: 20000 mutated sections, {d} opened, {d} records decoded and written, {d} records skipped that would reach writeDate/writeMonth's unreachable\n", .{ opened, records, beyond_year });
}

test "verifier: a checksummed record with a date beyond year 9999" {
    var arena_state = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const fields = profile.Fields{
        .kind = .prose,
        .bytes = 1,
        .lines = 1,
        .scripts = &.{},
        .title = null,
        .headings = &.{},
        .dates = .{ .count = 1, .earliest = 99999999, .latest = 99999999 },
        .numbers = .{ .plain = 0, .amounts = 0 },
        .table = null,
    };
    var out: std.Io.Writer.Allocating = .init(arena);
    var json = std.json.Stringify{ .writer = &out.writer };
    if (std.c.getenv("VFUZZ_DATE") == null) return error.SkipZigTest;
    try profile.writeRecord(&json, fields, .{ .root_id = "v", .path = "p", .terms = &.{}, .modified_ms = null, .content_hash = null, .same_as = 0 });
    std.debug.print("\nwritten: {s}\n", .{out.written()});
}
