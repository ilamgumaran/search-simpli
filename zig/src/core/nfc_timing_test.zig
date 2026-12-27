//! S1-T16: NFC of one very long line must take time linear in its length.
//!
//! The old recomposition removed every consumed codepoint from the middle of
//! an array, so a Korean line (every syllable is decomposed to jamo and
//! recomposed) with a single combining mark took 17 s at 1 MB against 48 ms
//! before Hangul was composed. The test normalizes a 256 KB and a 1 MB
//! line holding one mark, plus their mark-free twins, interleaved, best of
//! five each, and asserts (1) the growth between sizes stays at most 5x
//! (4x for linear, plus 25 %; quadratic is 16x) and (2) the line with the
//! mark takes at most twice what its mark-free twin takes, plus a small
//! slack for timer granularity. Nothing is a single wall-clock threshold.
//! S6-T42: the time is the calling thread's own processor time (`clock`
//! below) where the platform has that clock, so a loaded machine that takes
//! the processor away mid-run does not count against the code; best of five.
//! A second family guards `compose` itself (S1-T17): one line of decomposed
//! jamo with no spaces (L V T triples), so the whole line is a single mark
//! region of 256 KB or 1 MB; the line with one mark never makes a region
//! longer than a few codepoints, so it cannot see a quadratic `compose`. Its
//! twin is the same jamo with a space after each triple (identical codepoints,
//! regions of three). The precomposed-syllable twin is not used: it holds a
//! third of the codepoints and takes half the time on correct code, which
//! leaves no room under "at most twice". Same two assertions.
//!
//! S6-T79: the whole measurement is taken up to three times and the test
//! passes if one of them holds every bound; the bounds are the same, and a
//! failure has printed all three. This is for a measurement spoiled as a
//! whole. It is not shown to cure the failure seen on a hosted runner (growth
//! 5.31x), which could not be made here. Three attempts also let a
//! regression that only just crosses a bound pass more often (with the marked
//! 1 MB time a quarter longer, 2 of 30 runs failed, against 8 of 30 with one
//! attempt); real quadratic growth failed every run.
//!
//! Kept in its own file so restoring the old `nfc.zig` leaves it in place
//! and makes it fail.
const std = @import("std");
const builtin = @import("builtin");
const nfc = @import("nfc.zig");

const runs = 5;
/// How many times the whole measurement may be taken (S6-T79).
const attempts = 3;

/// The clock the tests read: this thread's processor time on Linux and macOS
/// (the per-thread CPU-time clock; the work is done on the test's own thread),
/// the wall clock (`awake`) elsewhere. Other systems have a per-thread clock
/// too, some of them coarse; the wall clock is kept there because these tests
/// are not run there and that clock's resolution there is not known to us.
const clock: std.Io.Clock = switch (builtin.os.tag) {
    .linux, .macos => .cpu_thread,
    else => .awake,
};
const small_bytes: usize = 256 * 1024;
const large_bytes: usize = 1024 * 1024;

fn line(allocator: std.mem.Allocator, size: usize, with_mark: bool) ![]u8 {
    const words = [_][]const u8{ "한글", "학교", "가나다라", "마음의", "구름", "하늘과", "바람", "별빛", "꽃잎", "각막" };
    var out = std.ArrayList(u8).empty;
    errdefer out.deinit(allocator);
    var marked = !with_mark;
    var i: usize = 0;
    while (out.items.len < size) : (i += 1) {
        if (!marked and out.items.len >= size / 2) {
            try out.appendSlice(allocator, "e\u{0301} "); // the one combining mark
            marked = true;
        }
        try out.appendSlice(allocator, words[i % words.len]);
        try out.append(allocator, ' ');
    }
    return out.toOwnedSlice(allocator);
}

const Form = enum {
    jamo, // L V T jamo, no spaces: the whole line is one mark region
    spaced, // the same jamo with a space after each triple: regions of 3
    syllables, // the same triples as precomposed syllables (already NFC)
};

/// `triples` L V T triples in the given form.
fn jamoLine(allocator: std.mem.Allocator, triples: usize, form: Form) ![]u8 {
    var out = std.ArrayList(u8).empty;
    errdefer out.deinit(allocator);
    var buf: [4]u8 = undefined;
    for (0..triples) |n| {
        const i: u32 = @intCast(n);
        const l: u21 = 0x1100 + @as(u21, @intCast((i * 7) % 19));
        const v: u21 = 0x1161 + @as(u21, @intCast((i * 5) % 21));
        const t: u21 = 0x11A8 + @as(u21, @intCast((i * 3) % 27)); // 11A8..11C2
        if (form == .syllables) {
            const syllable: u21 = 0xAC00 + ((l - 0x1100) * 21 + (v - 0x1161)) * 28 + (t - 0x11A7);
            try out.appendSlice(allocator, buf[0..try std.unicode.utf8Encode(syllable, &buf)]);
        } else for ([_]u21{ l, v, t }) |cp| {
            try out.appendSlice(allocator, buf[0..try std.unicode.utf8Encode(cp, &buf)]);
        }
        if (form == .spaced) try out.append(allocator, ' ');
    }
    return out.toOwnedSlice(allocator);
}

fn nanoseconds(io: std.Io, text: []const u8) !i96 {
    const start = clock.now(io).nanoseconds;
    const out = try nfc.normalize(std.testing.allocator, text);
    const finished = clock.now(io).nanoseconds;
    std.testing.allocator.free(out);
    return finished - start;
}

/// One measurement: the best times of the two sizes, each with its twin.
const Measurement = struct {
    small: i96,
    large: i96,
    small_twin: i96,
    large_twin: i96,

    fn growth(m: Measurement) f64 {
        return @as(f64, @floatFromInt(m.large)) / @as(f64, @floatFromInt(@max(m.small, 1)));
    }

    /// 4x the length: linear is 4x, quadratic is 16x. And at most twice the
    /// twin, plus 2 ms of slack.
    fn holds(m: Measurement) bool {
        const slack: i96 = 2 * std.time.ns_per_ms;
        return m.growth() < 5.0 and m.small <= 2 * m.small_twin + slack and m.large <= 2 * m.large_twin + slack;
    }
};

/// Takes the four texts interleaved, best of `runs` each, until one
/// measurement holds every bound, at most `attempts` times.
fn expectLinear(io: std.Io, name: []const u8, marked: []const u8, twin: []const u8, small: []const u8, small_twin: []const u8, large: []const u8, large_twin: []const u8) !void {
    for (0..attempts) |attempt| {
        var m: Measurement = .{ .small = std.math.maxInt(i96), .large = std.math.maxInt(i96), .small_twin = std.math.maxInt(i96), .large_twin = std.math.maxInt(i96) };
        for (0..runs) |_| {
            m.small = @min(m.small, try nanoseconds(io, small));
            m.large = @min(m.large, try nanoseconds(io, large));
            m.small_twin = @min(m.small_twin, try nanoseconds(io, small_twin));
            m.large_twin = @min(m.large_twin, try nanoseconds(io, large_twin));
        }
        try expectMoved(&.{ m.small, m.large, m.small_twin, m.large_twin });
        // Every attempt's figures, so a failure shows all of them.
        std.debug.print(
            "\nnfc {s}best-of-{d}, attempt {d}: 256 KB {s} {d:.2} ms {s} {d:.2} ms; 1 MB {s} {d:.2} ms {s} {d:.2} ms; growth {d:.2}x\n",
            .{ name, runs, attempt + 1, marked, ms(m.small), twin, ms(m.small_twin), marked, ms(m.large), twin, ms(m.large_twin), m.growth() },
        );
        if (m.holds()) return;
    }
    return error.TimeNotLinear;
}

/// A clock that fails reads zero and would make every ratio pass: each best
/// time compared must be greater than zero (S6-T42 ruling 8).
fn expectMoved(bests: []const i96) !void {
    for (bests) |best| try std.testing.expect(best > 0);
}

fn ms(ns: i96) f64 {
    return @as(f64, @floatFromInt(ns)) / 1e6;
}

test "NFC time grows linearly with the length of one line (S1-T16)" {
    const io = std.testing.io;
    const a = std.testing.allocator;
    const small_mark = try line(a, small_bytes, true);
    defer a.free(small_mark);
    const small_plain = try line(a, small_bytes, false);
    defer a.free(small_plain);
    const large_mark = try line(a, large_bytes, true);
    defer a.free(large_mark);
    const large_plain = try line(a, large_bytes, false);
    defer a.free(large_plain);

    // The mark really sends the line down the slow path.
    {
        const out = try nfc.normalize(a, large_mark);
        defer a.free(out);
        try std.testing.expect(std.mem.indexOf(u8, out, "\u{00E9}") != null);
        try std.testing.expect(std.mem.indexOf(u8, small_plain, "\u{0301}") == null);
    }

    try expectLinear(io, "", "mark", "plain", small_mark, small_plain, large_mark, large_plain);
}

test "NFC time grows linearly across one long mark region (S1-T17)" {
    const io = std.testing.io;
    const a = std.testing.allocator;
    const small_jamo = try jamoLine(a, small_bytes / 9, .jamo);
    defer a.free(small_jamo);
    const small_twin = try jamoLine(a, small_bytes / 9, .spaced);
    defer a.free(small_twin);
    const large_jamo = try jamoLine(a, large_bytes / 9, .jamo);
    defer a.free(large_jamo);
    const large_twin = try jamoLine(a, large_bytes / 9, .spaced);
    defer a.free(large_twin);

    // The jamo line really is decomposed text that composes to the same text
    // as precomposed syllables.
    {
        const syllables = try jamoLine(a, 1000, .syllables);
        defer a.free(syllables);
        const out = try nfc.normalize(a, small_jamo[0 .. 1000 * 9]);
        defer a.free(out);
        try std.testing.expectEqualStrings(syllables, out);
        try std.testing.expect(std.mem.indexOfScalar(u8, small_twin, ' ') != null);
    }

    try expectLinear(io, "jamo ", "jamo", "twin", small_jamo, small_twin, large_jamo, large_twin);
}
