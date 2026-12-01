//! S6-T28 (CAP-27, FR-49): the profile section `HYBPRF01`, one stored record
//! per indexed file, retained or not.
//!
//! The section is optional: every folder build and update writes it (no
//! flag), the manifest's meta binds it by a `profile` key (`file`, `bytes`,
//! `checksum`; not a manifest flag bit, which main's reader would refuse), and
//! a reader without the key computes records from the source section instead.
//! It is read at the first `profile` or `folder_profile`, never at open.
//!
//! Layout (little-endian):
//!
//!     header (32 bytes): magic "HYBPRF01", u16 version (1), u16 flags (bit 0:
//!       XXH3-64), u32 record count, u64 body length, u64 checksum (XXH3-64,
//!       seed 0, of the 24 header bytes before it and then the body)
//!     body: the records in record-path byte order, each
//!       varint shared prefix length with the previous record's path,
//!       varint suffix length, the suffix bytes,
//!       u8 modified flag (0: none; 1: a time follows), when 1 varint
//!         zigzag(milliseconds) (rework 2, ruling T5: every 64-bit time,
//!         none reserved),
//!       varint fields length, the fields:
//!         u8 kind, varint bytes, varint lines,
//!         u8 script count, then per script u8 id (`profile.script_names`), u8 percent,
//!         varint title (0: none; else length + 1), the title bytes,
//!         u8 heading count, then per heading varint length and bytes,
//!         varint dates, when not 0 u32 earliest and u32 latest (YYYYMMDD),
//!         varint ambiguous dates, varint month count, varint per month
//!           (year * 12 + month - 1), varint months_more,
//!         varint plain numbers, varint amounts,
//!         u8 table (0: none; else the delimiter id, bit 7 the header), when
//!           not 0 varint columns and varint rows.
//!
//! A carried record (the file's bytes unchanged) copies its fields bytes and
//! rewrites only its path and `modified`.
//!
//! Rework 2, ruling T3: the bytes are never trusted. `open` refuses a section
//! shorter than its header, and checks every record's fields (`checkFields`:
//! the kind, the script ids and percents, the title's and headings' lengths
//! and UTF-8, the dates and months, the table) before any is used; a reader
//! then treats the whole section as absent (P2) and says so.
const std = @import("std");
const checksum = @import("checksum.zig");
const profile = @import("profile.zig");

pub const magic = "HYBPRF01";
pub const version: u16 = 1;
pub const header_len: usize = 32;
/// The manifest meta key that binds the section.
pub const meta_key = "profile";

pub const DecodeError = error{ BadMagic, UnsupportedVersion, ChecksumMismatch, Truncated, Unsorted, BadRecord };

fn putVarint(list: *std.ArrayList(u8), allocator: std.mem.Allocator, value: u64) !void {
    var remaining = value;
    while (true) {
        const byte: u8 = @intCast(remaining & 0x7f);
        remaining >>= 7;
        if (remaining == 0) return list.append(allocator, byte);
        try list.append(allocator, byte | 0x80);
    }
}

const Reader = struct {
    bytes: []const u8,
    at: usize = 0,

    fn byte(reader: *Reader) DecodeError!u8 {
        if (reader.at >= reader.bytes.len) return error.Truncated;
        reader.at += 1;
        return reader.bytes[reader.at - 1];
    }

    fn varint(reader: *Reader) DecodeError!u64 {
        var value: u64 = 0;
        var shift: u32 = 0;
        while (true) {
            const b = try reader.byte();
            if (shift >= 64 or (shift == 63 and (b & 0x7e) != 0)) return error.BadRecord;
            value |= @as(u64, b & 0x7f) << @intCast(shift);
            if (b & 0x80 == 0) return value;
            shift += 7;
        }
    }

    fn take(reader: *Reader, n: u64) DecodeError![]const u8 {
        if (n > reader.bytes.len - reader.at) return error.Truncated;
        const out = reader.bytes[reader.at..][0..@intCast(n)];
        reader.at += @intCast(n);
        return out;
    }

    fn u32le(reader: *Reader) DecodeError!u32 {
        return std.mem.readInt(u32, (try reader.take(4))[0..4], .little);
    }
};

/// Every i64 to a distinct u64 (on the bits: no value overflows).
fn zigzag(value: i64) u64 {
    const bits: u64 = @bitCast(value);
    const sign: u64 = @bitCast(value >> 63);
    return (bits << 1) ^ sign;
}

fn unzigzag(value: u64) i64 {
    return @bitCast((value >> 1) ^ (0 -% (value & 1)));
}

/// The fields bytes of one record.
pub fn encodeFields(list: *std.ArrayList(u8), allocator: std.mem.Allocator, f: profile.Fields) !void {
    try list.append(allocator, @intFromEnum(f.kind));
    try putVarint(list, allocator, f.bytes);
    try putVarint(list, allocator, f.lines);
    try list.append(allocator, @intCast(f.scripts.len));
    for (f.scripts) |share| try list.appendSlice(allocator, &.{ share.script, share.percent });
    if (f.title) |title| {
        try putVarint(list, allocator, title.len + 1);
        try list.appendSlice(allocator, title);
    } else try putVarint(list, allocator, 0);
    try list.append(allocator, @intCast(f.headings.len));
    for (f.headings) |heading| {
        try putVarint(list, allocator, heading.len);
        try list.appendSlice(allocator, heading);
    }
    try putVarint(list, allocator, f.dates.count);
    if (f.dates.count > 0) {
        var buffer: [8]u8 = undefined;
        std.mem.writeInt(u32, buffer[0..4], f.dates.earliest, .little);
        std.mem.writeInt(u32, buffer[4..8], f.dates.latest, .little);
        try list.appendSlice(allocator, &buffer);
    }
    try putVarint(list, allocator, f.dates.ambiguous);
    try putVarint(list, allocator, f.dates.months.len);
    for (f.dates.months) |month| try putVarint(list, allocator, month);
    try putVarint(list, allocator, f.dates.months_more);
    try putVarint(list, allocator, f.numbers.plain);
    try putVarint(list, allocator, f.numbers.amounts);
    if (f.table) |table| {
        try list.append(allocator, @intFromEnum(table.delimiter) | (if (table.header) @as(u8, 0x80) else 0));
        try putVarint(list, allocator, table.columns);
        try putVarint(list, allocator, table.rows);
    } else try list.append(allocator, 0);
}

/// One record's fields as stored, without allocating: the lists are at most
/// `scripts_cap`, `headings_cap` and `months_cap` long.
const Parsed = struct {
    fields: profile.Fields,
    scripts: [profile.scripts_cap]profile.ScriptShare = undefined,
    headings: [profile.headings_cap][]const u8 = undefined,
    months: [profile.months_cap]u32 = undefined,
};

fn validDate(date: u32) bool {
    return profile.validDateValue(date);
}

/// A month as stored: `year * 12 + month - 1` with a year a date can have.
fn validMonth(month: u32) bool {
    return month >= 1000 * 12 and month <= 9999 * 12 + 11;
}

/// A title or heading as a record can hold it: valid UTF-8, at most
/// `title_cap` code points.
fn validText(text: []const u8) bool {
    const n = std.unicode.utf8CountCodepoints(text) catch return false;
    return n <= profile.title_cap;
}

/// Parse and check one record's fields (rework 2, ruling T3): any field out
/// of the range a record can hold is `BadRecord`.
fn parseFields(out: *Parsed, bytes: []const u8) DecodeError!void {
    var reader = Reader{ .bytes = bytes };
    const kind_byte = try reader.byte();
    if (kind_byte >= profile.kinds_in_order.len) return error.BadRecord;
    const kind: profile.Kind = @enumFromInt(kind_byte);
    const size = try reader.varint();
    const lines = try reader.varint();
    if (lines > size) return error.BadRecord;
    const script_count = try reader.byte();
    if (script_count > profile.scripts_cap) return error.BadRecord;
    var percent_sum: u32 = 0;
    for (out.scripts[0..script_count], 0..) |*share, k| {
        share.script = try reader.byte();
        share.percent = try reader.byte();
        if (share.script >= profile.script_names.len or share.percent > 100) return error.BadRecord;
        for (out.scripts[0..k]) |earlier| if (earlier.script == share.script) return error.BadRecord;
        percent_sum += share.percent;
    }
    if (percent_sum > 100) return error.BadRecord;
    const title_len = try reader.varint();
    const title: ?[]const u8 = if (title_len == 0) null else try reader.take(title_len - 1);
    if (title) |text| if (!validText(text)) return error.BadRecord;
    const heading_count = try reader.byte();
    if (heading_count > profile.headings_cap) return error.BadRecord;
    for (out.headings[0..heading_count]) |*heading| {
        heading.* = try reader.take(try reader.varint());
        if (!validText(heading.*)) return error.BadRecord;
    }
    var dates = profile.Dates{ .count = try reader.varint() };
    if (dates.count > 0) {
        dates.earliest = try reader.u32le();
        dates.latest = try reader.u32le();
        if (!validDate(dates.earliest) or !validDate(dates.latest) or dates.earliest > dates.latest) return error.BadRecord;
    }
    dates.ambiguous = try reader.varint();
    // Every count is of things in the file, each at least a byte long.
    if (dates.count > size or dates.ambiguous > size) return error.BadRecord;
    const month_count = try reader.varint();
    if (month_count > profile.months_cap or (month_count > 0) != (dates.count > 0)) return error.BadRecord;
    for (out.months[0..@intCast(month_count)], 0..) |*month, k| {
        month.* = std.math.cast(u32, try reader.varint()) orelse return error.BadRecord;
        if (!validMonth(month.*) or (k > 0 and out.months[k - 1] >= month.*)) return error.BadRecord;
    }
    dates.months = out.months[0..@intCast(month_count)];
    dates.months_more = try reader.varint();
    if (dates.months_more > 0 and month_count < profile.months_cap) return error.BadRecord;
    const numbers = profile.Numbers{ .plain = try reader.varint(), .amounts = try reader.varint() };
    if (numbers.plain > size or numbers.amounts > size) return error.BadRecord;
    const table_byte = try reader.byte();
    var table: ?profile.Table = null;
    if (table_byte != 0) {
        const id = table_byte & 0x7f;
        if (id < 1 or id > 4 or kind != .table) return error.BadRecord;
        table = .{ .delimiter = @enumFromInt(id), .header = table_byte & 0x80 != 0, .columns = try reader.varint(), .rows = try reader.varint() };
        if (table.?.columns == 0 or table.?.columns > size +| 1 or table.?.rows > size) return error.BadRecord;
    }
    if (reader.at != bytes.len) return error.BadRecord;
    out.fields = .{
        .kind = kind,
        .bytes = size,
        .lines = lines,
        .scripts = out.scripts[0..script_count],
        .title = title,
        .headings = out.headings[0..heading_count],
        .dates = dates,
        .numbers = numbers,
        .table = table,
    };
}

/// Whether one record's fields bytes are a record (`parseFields`).
pub fn checkFields(bytes: []const u8) bool {
    var parsed: Parsed = undefined;
    parseFields(&parsed, bytes) catch return false;
    return true;
}

/// The fields of one record, its slices into `bytes` or from `allocator`.
pub fn decodeFields(allocator: std.mem.Allocator, bytes: []const u8) (DecodeError || error{OutOfMemory})!profile.Fields {
    var parsed: Parsed = undefined;
    try parseFields(&parsed, bytes);
    var out = parsed.fields;
    out.scripts = try allocator.dupe(profile.ScriptShare, out.scripts);
    out.headings = try allocator.dupe([]const u8, out.headings);
    out.dates.months = try allocator.dupe(u32, out.dates.months);
    return out;
}

pub const Input = struct {
    /// The record path (`scope.recordPath`).
    path: []const u8,
    modified_ms: ?i64,
    /// `encodeFields`' bytes.
    fields: []const u8,
};

fn inputLess(_: void, a: Input, b: Input) bool {
    return std.mem.order(u8, a.path, b.path) == .lt;
}

/// The section of `inputs` (sorted here by path; paths are distinct).
pub fn encode(allocator: std.mem.Allocator, inputs: []Input) ![]u8 {
    std.mem.sort(Input, inputs, {}, inputLess);
    var out = std.ArrayList(u8).empty;
    errdefer out.deinit(allocator);
    try out.appendNTimes(allocator, 0, header_len);
    var previous: []const u8 = "";
    for (inputs) |input| {
        const shared = std.mem.indexOfDiff(u8, previous, input.path) orelse previous.len;
        try putVarint(&out, allocator, shared);
        try putVarint(&out, allocator, input.path.len - shared);
        try out.appendSlice(allocator, input.path[shared..]);
        if (input.modified_ms) |ms| {
            try out.append(allocator, 1);
            try putVarint(&out, allocator, zigzag(ms));
        } else try out.append(allocator, 0);
        try putVarint(&out, allocator, input.fields.len);
        try out.appendSlice(allocator, input.fields);
        previous = input.path;
    }
    const header = out.items[0..header_len];
    @memcpy(header[0..8], magic);
    std.mem.writeInt(u16, header[8..10], version, .little);
    std.mem.writeInt(u16, header[10..12], checksum.flag_xxh3, .little);
    std.mem.writeInt(u32, header[12..16], @intCast(inputs.len), .little);
    std.mem.writeInt(u64, header[16..24], out.items.len - header_len, .little);
    std.mem.writeInt(u64, header[24..32], checksum.compute(.xxh3_64, header[0..24], out.items[header_len..]), .little);
    return out.toOwnedSlice(allocator);
}

/// The checksum a manifest binds (the header's); null for bytes shorter
/// than the header (rework 2, ruling T3).
pub fn sectionChecksum(bytes: []const u8) ?u64 {
    if (bytes.len < header_len) return null;
    return std.mem.readInt(u64, bytes[24..32], .little);
}

pub const Entry = struct {
    path: []const u8,
    modified_ms: ?i64,
    fields: []const u8,
};

pub const Section = struct {
    /// In record-path order.
    entries: []const Entry,

    pub fn find(section: Section, path: []const u8) ?Entry {
        var lo: usize = 0;
        var hi: usize = section.entries.len;
        while (lo < hi) {
            const mid = lo + (hi - lo) / 2;
            switch (std.mem.order(u8, section.entries[mid].path, path)) {
                .lt => lo = mid + 1,
                .gt => hi = mid,
                .eq => return section.entries[mid],
            }
        }
        return null;
    }
};

/// Check the header and checksum of `bytes` and index its records (paths
/// from `allocator`; fields slices into `bytes`).
pub fn open(allocator: std.mem.Allocator, bytes: []const u8) (DecodeError || error{OutOfMemory})!Section {
    if (bytes.len < header_len or !std.mem.eql(u8, bytes[0..8], magic)) return error.BadMagic;
    if (std.mem.readInt(u16, bytes[8..10], .little) != version) return error.UnsupportedVersion;
    const flags = std.mem.readInt(u16, bytes[10..12], .little);
    const count = std.mem.readInt(u32, bytes[12..16], .little);
    const body_len = std.mem.readInt(u64, bytes[16..24], .little);
    if (body_len != bytes.len - header_len) return error.Truncated;
    if (checksum.compute(checksum.kindOfFlags(flags), bytes[0..24], bytes[header_len..]) != sectionChecksum(bytes).?) return error.ChecksumMismatch;
    if (count > bytes.len) return error.BadRecord;
    const entries = try allocator.alloc(Entry, count);
    var reader = Reader{ .bytes = bytes, .at = header_len };
    var previous: []const u8 = "";
    for (entries) |*entry| {
        const shared = try reader.varint();
        if (shared > previous.len) return error.BadRecord;
        const suffix = try reader.take(try reader.varint());
        const path = try allocator.alloc(u8, @as(usize, @intCast(shared)) + suffix.len);
        @memcpy(path[0..@intCast(shared)], previous[0..@intCast(shared)]);
        @memcpy(path[@intCast(shared)..], suffix);
        if (previous.len > 0 and std.mem.order(u8, previous, path) != .lt) return error.Unsorted;
        const modified: ?i64 = switch (try reader.byte()) {
            0 => null,
            1 => unzigzag(try reader.varint()),
            else => return error.BadRecord,
        };
        entry.* = .{
            .path = path,
            .modified_ms = modified,
            .fields = try reader.take(try reader.varint()),
        };
        if (!checkFields(entry.fields)) return error.BadRecord;
        previous = path;
    }
    if (reader.at != bytes.len) return error.BadRecord;
    return .{ .entries = entries };
}

test "profile section round trip keeps every record, its time and its fields" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const a = try profile.fields(arena, "notes/a.md", "# Plan\n\nMeet on 2026-03-04 for \u{00a3}12.\n");
    const b = try profile.fields(arena, "data/b.csv", "name,phone\nAsha,0123\nRavi,0456\n");
    var fa = std.ArrayList(u8).empty;
    try encodeFields(&fa, arena, a);
    var fb = std.ArrayList(u8).empty;
    try encodeFields(&fb, arena, b);
    var inputs = [_]Input{
        .{ .path = "r-two/notes/a.md", .modified_ms = -5, .fields = fa.items },
        .{ .path = "r-one/data/b.csv", .modified_ms = null, .fields = fb.items },
        .{ .path = "r-one/data/a.csv", .modified_ms = 1_790_000_000_123, .fields = fb.items },
    };
    const bytes = try encode(arena, &inputs);
    const section = try open(arena, bytes);
    try std.testing.expectEqual(@as(usize, 3), section.entries.len);
    try std.testing.expectEqualStrings("r-one/data/a.csv", section.entries[0].path);
    try std.testing.expectEqual(@as(?i64, 1_790_000_000_123), section.entries[0].modified_ms);
    try std.testing.expectEqual(@as(?i64, null), section.find("r-one/data/b.csv").?.modified_ms);
    const got = section.find("r-two/notes/a.md").?;
    try std.testing.expectEqual(@as(?i64, -5), got.modified_ms);
    const decoded = try decodeFields(arena, got.fields);
    try std.testing.expectEqual(profile.Kind.markdown, decoded.kind);
    try std.testing.expectEqualStrings("Plan", decoded.title.?);
    try std.testing.expectEqual(@as(u32, 20260304), decoded.dates.earliest);
    try std.testing.expectEqual(@as(u64, 1), decoded.numbers.amounts);
    const table = (try decodeFields(arena, section.find("r-one/data/b.csv").?.fields)).table.?;
    try std.testing.expect(table.header);
    try std.testing.expectEqual(@as(u64, 2), table.rows);
    try std.testing.expect(section.find("r-one/none") == null);
    // Two encodings of the same records are the same bytes.
    try std.testing.expectEqualSlices(u8, bytes, try encode(arena, &inputs));
}

test "profile section refuses a changed byte, a cut body and another magic" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var fields = std.ArrayList(u8).empty;
    try encodeFields(&fields, arena, try profile.fields(arena, "a.txt", "one line\n"));
    var inputs = [_]Input{.{ .path = "a.txt", .modified_ms = 7, .fields = fields.items }};
    const bytes = try encode(arena, &inputs);
    const changed = try arena.dupe(u8, bytes);
    changed[changed.len - 1] ^= 1;
    try std.testing.expectError(error.ChecksumMismatch, open(arena, changed));
    try std.testing.expectError(error.Truncated, open(arena, bytes[0 .. bytes.len - 1]));
    const other = try arena.dupe(u8, bytes);
    other[7] = '2';
    try std.testing.expectError(error.BadMagic, open(arena, other));
}

test "every 64-bit modification time round trips; none is reserved (rework 2, ruling T5)" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var fields = std.ArrayList(u8).empty;
    try encodeFields(&fields, arena, try profile.fields(arena, "a.txt", "one line\n"));
    const times = [_]?i64{ std.math.minInt(i64), std.math.minInt(i64) + 1, -1, 0, 1, std.math.maxInt(i64), null };
    var inputs: [times.len]Input = undefined;
    var names: [times.len][8]u8 = undefined;
    for (times, 0..) |time, k| {
        const name = try std.fmt.bufPrint(&names[k], "f{d}.txt", .{k});
        inputs[k] = .{ .path = name, .modified_ms = time, .fields = fields.items };
    }
    const section = try open(arena, try encode(arena, &inputs));
    for (times, 0..) |time, k| try std.testing.expectEqual(time, section.find(inputs[k].path).?.modified_ms);
    for ([_]i64{ std.math.minInt(i64), -2, -1, 0, 1, std.math.maxInt(i64) }) |value| try std.testing.expectEqual(value, unzigzag(zigzag(value)));
}

test "a section shorter than its header is refused without a read past its end (rework 2, ruling T3)" {
    const bytes = [_]u8{ 'H', 'Y', 'B', 'P', 'R', 'F', '0', '1' } ++ [_]u8{0} ** 23;
    for (0..bytes.len + 1) |n| {
        try std.testing.expectEqual(@as(?u64, null), sectionChecksum(bytes[0..n]));
        try std.testing.expectError(error.BadMagic, open(std.testing.allocator, bytes[0..n]));
    }
}

test "a record with a field out of range is refused, its section with it (rework 2, ruling T3)" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    const good = try profile.fields(arena, "a.csv", "name,when\nAsha,2026-03-04\nRavi,2026-04-05\n");
    var long_title = std.ArrayList(u8).empty;
    for (0..profile.title_cap + 1) |_| try long_title.append(arena, 'a');
    const months = [_]u32{ 2026 * 12 + 3, 2026 * 12 + 2 };
    var bad: [12]profile.Fields = @splat(good);
    bad[0].kind = .prose; // a table on a record that is not a table
    bad[1].scripts = &.{.{ .script = profile.script_names.len, .percent = 10 }};
    bad[2].scripts = &.{ .{ .script = 0, .percent = 60 }, .{ .script = 1, .percent = 41 } };
    bad[3].scripts = &.{.{ .script = 0, .percent = 101 }};
    bad[4].title = "\xff";
    bad[5].title = long_title.items;
    bad[6].dates.earliest = 20261331;
    bad[7].dates.latest = 20250101; // before the earliest
    bad[8].dates.months = &months; // not ascending
    bad[9].lines = good.bytes + 1;
    bad[10].table.?.rows = good.bytes + 1;
    bad[11].numbers.plain = good.bytes + 1;
    var fields = std.ArrayList(u8).empty;
    try encodeFields(&fields, arena, good);
    try std.testing.expect(checkFields(fields.items));
    for (bad, 0..) |record, k| {
        fields.clearRetainingCapacity();
        try encodeFields(&fields, arena, record);
        std.testing.expect(!checkFields(fields.items)) catch |err| {
            std.debug.print("case {d} accepted\n", .{k});
            return err;
        };
        var inputs = [_]Input{.{ .path = "a.csv", .modified_ms = null, .fields = fields.items }};
        try std.testing.expectError(error.BadRecord, open(arena, try encode(arena, &inputs)));
    }
    // A kind past the last.
    fields.clearRetainingCapacity();
    try encodeFields(&fields, arena, good);
    fields.items[0] = profile.kinds_in_order.len;
    try std.testing.expect(!checkFields(fields.items));
    // A modified flag past 1, its checksum mended.
    fields.clearRetainingCapacity();
    try encodeFields(&fields, arena, good);
    var inputs = [_]Input{.{ .path = "a.csv", .modified_ms = null, .fields = fields.items }};
    const bytes = try encode(arena, &inputs);
    try std.testing.expectEqual(@as(u8, 0), bytes[header_len + 1 + 1 + 5]);
    bytes[header_len + 1 + 1 + 5] = 2;
    const flags = std.mem.readInt(u16, bytes[10..12], .little);
    std.mem.writeInt(u64, bytes[24..32], checksum.compute(checksum.kindOfFlags(flags), bytes[0..24], bytes[header_len..]), .little);
    try std.testing.expectError(error.BadRecord, open(arena, bytes));
}
