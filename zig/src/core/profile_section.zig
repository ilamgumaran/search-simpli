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
//!       varint modified (0: none; else zigzag(milliseconds) + 1),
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

fn zigzag(value: i64) u64 {
    return @bitCast((value << 1) ^ (value >> 63));
}

fn unzigzag(value: u64) i64 {
    return @as(i64, @bitCast(value >> 1)) ^ -@as(i64, @intCast(value & 1));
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

/// The fields of one record, its slices into `bytes` or from `allocator`.
pub fn decodeFields(allocator: std.mem.Allocator, bytes: []const u8) (DecodeError || error{OutOfMemory})!profile.Fields {
    var reader = Reader{ .bytes = bytes };
    const kind_byte = try reader.byte();
    if (kind_byte >= profile.kinds_in_order.len) return error.BadRecord;
    const kind: profile.Kind = @enumFromInt(kind_byte);
    const size = try reader.varint();
    const lines = try reader.varint();
    const script_count = try reader.byte();
    if (script_count > profile.scripts_cap) return error.BadRecord;
    const scripts = try allocator.alloc(profile.ScriptShare, script_count);
    for (scripts) |*share| {
        share.script = try reader.byte();
        share.percent = try reader.byte();
        if (share.script >= profile.script_names.len or share.percent > 100) return error.BadRecord;
    }
    const title_len = try reader.varint();
    const title: ?[]const u8 = if (title_len == 0) null else try reader.take(title_len - 1);
    const heading_count = try reader.byte();
    if (heading_count > profile.headings_cap) return error.BadRecord;
    const headings = try allocator.alloc([]const u8, heading_count);
    for (headings) |*heading| heading.* = try reader.take(try reader.varint());
    var dates = profile.Dates{ .count = try reader.varint() };
    if (dates.count > 0) {
        dates.earliest = try reader.u32le();
        dates.latest = try reader.u32le();
    }
    dates.ambiguous = try reader.varint();
    const month_count = try reader.varint();
    if (month_count > profile.months_cap) return error.BadRecord;
    const months = try allocator.alloc(u32, @intCast(month_count));
    for (months) |*month| month.* = std.math.cast(u32, try reader.varint()) orelse return error.BadRecord;
    dates.months = months;
    dates.months_more = try reader.varint();
    const numbers = profile.Numbers{ .plain = try reader.varint(), .amounts = try reader.varint() };
    const table_byte = try reader.byte();
    var table: ?profile.Table = null;
    if (table_byte != 0) {
        const id = table_byte & 0x7f;
        if (id < 1 or id > 4) return error.BadRecord;
        table = .{ .delimiter = @enumFromInt(id), .header = table_byte & 0x80 != 0, .columns = try reader.varint(), .rows = try reader.varint() };
    }
    if (reader.at != bytes.len) return error.BadRecord;
    return .{
        .kind = kind,
        .bytes = size,
        .lines = lines,
        .scripts = scripts,
        .title = title,
        .headings = headings,
        .dates = dates,
        .numbers = numbers,
        .table = table,
    };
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
        try putVarint(&out, allocator, if (input.modified_ms) |ms| zigzag(ms) + 1 else 0);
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

/// The checksum a manifest binds (the header's).
pub fn sectionChecksum(bytes: []const u8) u64 {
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
    if (checksum.compute(checksum.kindOfFlags(flags), bytes[0..24], bytes[header_len..]) != sectionChecksum(bytes)) return error.ChecksumMismatch;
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
        const modified = try reader.varint();
        entry.* = .{
            .path = path,
            .modified_ms = if (modified == 0) null else unzigzag(modified - 1),
            .fields = try reader.take(try reader.varint()),
        };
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
