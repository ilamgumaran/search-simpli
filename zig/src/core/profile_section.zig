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
//!
//! Rework 3, rulings V1 and V2: `open` also refuses a header flag bit it does
//! not know, a record path that is empty or longer than
//! `max_record_path_bytes` (the longest the engine writes), and a record count
//! the body cannot hold at `min_record_bytes` a record. It checks every record
//! before it allocates, so what it allocates is at most `openBound(len)`, in
//! line with the section's length whatever its bytes say, and nothing for a
//! section it refuses. A record in range but wrong is not detectable here; the
//! checksum the manifest binds guards it. Whether a record is missing is
//! judged whole, once, by `scope.Folder.profileSection` (ruling V3).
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

/// The longest record path the engine writes anywhere: a root id
/// (`apply.max_root_id_bytes`), `/`, and a root-relative path
/// (`apply.max_path_bytes`, which the walk and `apply` both enforce). A
/// longer path in a section is damage (rework 3, ruling V1).
pub const max_record_path_bytes: usize = 64 + 1 + 4096;

/// The fewest bytes a record can take: shared and suffix lengths, a suffix
/// of one byte (record paths are non-empty and strictly ascending), the
/// modified flag, the fields length, and the 13 bytes of the shortest
/// fields (`parseFields`).
pub const min_record_bytes: usize = 1 + 1 + 1 + 1 + 1 + 13;

/// The header flag bits a reader knows (rework 3, ruling V2): any other is
/// damage.
pub const known_flags: u16 = checksum.flag_xxh3;

/// Rework 3, ruling V1: the most `open` allocates for a section of `len`
/// bytes, whatever its bytes say: an `Entry` and a path of at most
/// `max_record_path_bytes` for each of at most `(len - header_len) /
/// min_record_bytes` records (`open` checks both before it allocates).
pub fn openBound(len: usize) usize {
    if (len < header_len) return 0;
    return (len - header_len) / min_record_bytes * (@sizeOf(Entry) + max_record_path_bytes);
}

/// Check the header and checksum of `bytes` and index its records (paths
/// from `allocator`; fields slices into `bytes`).
///
/// Rework 3, ruling V1: the records are walked twice. The first walk checks
/// every record (each path rebuilt in one buffer of `max_record_path_bytes`:
/// lengths, order, the modified flag and the fields) and sums the paths'
/// lengths, allocating nothing; only a section that passes is given its
/// entries and one block for every path, so what `open` allocates is never
/// more than `openBound(bytes.len)` and a refused section allocates nothing.
pub fn open(allocator: std.mem.Allocator, bytes: []const u8) (DecodeError || error{OutOfMemory})!Section {
    if (bytes.len < header_len or !std.mem.eql(u8, bytes[0..8], magic)) return error.BadMagic;
    if (std.mem.readInt(u16, bytes[8..10], .little) != version) return error.UnsupportedVersion;
    const flags = std.mem.readInt(u16, bytes[10..12], .little);
    const count = std.mem.readInt(u32, bytes[12..16], .little);
    const body_len = std.mem.readInt(u64, bytes[16..24], .little);
    if (body_len != bytes.len - header_len) return error.Truncated;
    if (checksum.compute(checksum.kindOfFlags(flags), bytes[0..24], bytes[header_len..]) != sectionChecksum(bytes).?) return error.ChecksumMismatch;
    if (flags & ~known_flags != 0) return error.BadRecord;
    if (count > (bytes.len - header_len) / min_record_bytes) return error.BadRecord;
    var walk = Walk{ .reader = .{ .bytes = bytes, .at = header_len } };
    var total: usize = 0;
    for (0..count) |_| total += (try walk.next()).path_len;
    if (walk.reader.at != bytes.len) return error.BadRecord;
    const entries = try allocator.alloc(Entry, count);
    const paths = try allocator.alloc(u8, total);
    walk = .{ .reader = .{ .bytes = bytes, .at = header_len } };
    var at: usize = 0;
    for (entries) |*entry| {
        const record = try walk.next(); // the same bytes the first walk passed
        const path = paths[at..][0..record.path_len];
        @memcpy(path, walk.buffer[0..record.path_len]);
        at += record.path_len;
        entry.* = .{ .path = path, .modified_ms = record.modified_ms, .fields = record.fields };
    }
    return .{ .entries = entries };
}

/// One pass over a section's records, each path rebuilt in `buffer`.
const Walk = struct {
    reader: Reader,
    buffer: [max_record_path_bytes]u8 = undefined,
    path_len: usize = 0,
    first: bool = true,

    const Record = struct { path_len: usize, modified_ms: ?i64, fields: []const u8 };

    fn next(walk: *Walk) DecodeError!Record {
        const shared = try walk.reader.varint();
        if (shared > walk.path_len) return error.BadRecord;
        const suffix = try walk.reader.take(try walk.reader.varint());
        const shared_len: usize = @intCast(shared);
        if (suffix.len > max_record_path_bytes - shared_len) return error.BadRecord;
        // Strictly after the previous path, which still fills the buffer:
        // equal up to `shared`, so the suffix decides.
        if (walk.first) {
            if (suffix.len == 0) return error.BadRecord;
        } else if (std.mem.order(u8, suffix, walk.buffer[shared_len..walk.path_len]) != .gt) return error.Unsorted;
        @memcpy(walk.buffer[shared_len..][0..suffix.len], suffix);
        walk.path_len = shared_len + suffix.len;
        walk.first = false;
        const modified: ?i64 = switch (try walk.reader.byte()) {
            0 => null,
            1 => unzigzag(try walk.reader.varint()),
            else => return error.BadRecord,
        };
        const fields = try walk.reader.take(try walk.reader.varint());
        if (!checkFields(fields)) return error.BadRecord;
        return .{ .path_len = walk.path_len, .modified_ms = modified, .fields = fields };
    }
};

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

/// The verifier's F13 section (`docs/evidence/s6-t28/verify2/prefix_amplification.py`, `section`): a first
/// record whose path is `h/` and `first - 2` letters, then `more` records each sharing the whole previous path
/// and adding one letter; FNV-1a checksum (flags 0), as the verifier wrote it.
fn prefixAmplified(allocator: std.mem.Allocator, first: usize, more: usize, fields: []const u8) ![]u8 {
    var out = std.ArrayList(u8).empty;
    try out.appendNTimes(allocator, 0, header_len);
    try putVarint(&out, allocator, 0);
    try putVarint(&out, allocator, first);
    try out.appendSlice(allocator, "h/");
    try out.appendNTimes(allocator, 'a', first - 2);
    try out.append(allocator, 0);
    try putVarint(&out, allocator, fields.len);
    try out.appendSlice(allocator, fields);
    for (0..more) |k| {
        try putVarint(&out, allocator, first + k);
        try putVarint(&out, allocator, 1);
        try out.append(allocator, 'a');
        try out.append(allocator, 0);
        try putVarint(&out, allocator, fields.len);
        try out.appendSlice(allocator, fields);
    }
    const header = out.items[0..header_len];
    @memcpy(header[0..8], magic);
    std.mem.writeInt(u16, header[8..10], version, .little);
    std.mem.writeInt(u16, header[10..12], 0, .little);
    std.mem.writeInt(u32, header[12..16], @intCast(more + 1), .little);
    std.mem.writeInt(u64, header[16..24], out.items.len - header_len, .little);
    std.mem.writeInt(u64, header[24..32], checksum.compute(.fnv1a64, header[0..24], out.items[header_len..]), .little);
    return out.items;
}

test "a section cannot make the reader allocate more than its length bounds (rework 3, ruling V1)" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    // The bound `docs/profile.md` states: an entry of 48 bytes, a path of at most 4,161.
    try std.testing.expectEqual(@as(usize, 48), @sizeOf(Entry));
    try std.testing.expectEqual(@as(usize, 4161), max_record_path_bytes);
    var fields = std.ArrayList(u8).empty;
    // The fields of `section_attack.py`'s `e.log`, which the verifier's script copies into every record.
    try encodeFields(&fields, arena, try profile.fields(arena, "e.log", "2026-05-02 06:00:01 INFO a\n2026-05-02 06:00:02 WARN b\n"));
    // The verifier's four sections, byte for byte (the SHA-256 of what `prefix_amplification.py`'s `section`
    // returns for each case; 0.38 MiB asked 1,011 MiB), and one path a byte past the cap. Each is refused
    // before anything is allocated: a path past `max_record_path_bytes`.
    const cases = [_]struct { first: usize, more: usize, sha256: []const u8 }{
        .{ .first = 4096, .more = 1000, .sha256 = "952fc0592e85b2d144ae93854257d3913a68fddbbd5e1f968638d6706cfa89a3" },
        .{ .first = 65536, .more = 1000, .sha256 = "4336e184c79bb54b82137ff3207dcd2fb965223a5ff15fa3b978c33af9ccbbcd" },
        .{ .first = 65536, .more = 4000, .sha256 = "8ab185f1575184d8958b2bb749887cbf739a1a7ae1b54029a6ca45e725394f7c" },
        .{ .first = 262144, .more = 4000, .sha256 = "d91633b7fb322ebb5b1e8e4764a368f8cbe2f5e520ee24a90a8253fbb24dd8ab" },
        .{ .first = max_record_path_bytes, .more = 1, .sha256 = "" },
    };
    for (cases) |case| {
        const bytes = try prefixAmplified(arena, case.first, case.more, fields.items);
        if (case.sha256.len != 0) {
            var digest: [32]u8 = undefined;
            std.crypto.hash.sha2.Sha256.hash(bytes, &digest, .{});
            try std.testing.expectEqualStrings(case.sha256, &std.fmt.bytesToHex(digest, .lower));
        }
        var none = std.testing.FailingAllocator.init(arena, .{ .fail_index = 0 });
        try std.testing.expectError(error.BadRecord, open(none.allocator(), bytes));
        try std.testing.expectEqual(@as(usize, 0), none.allocated_bytes);
    }
    // The most a section can ask: paths at the cap, each sharing all but the
    // last byte with the one before. Accepted, and within `openBound`.
    const longest = try prefixAmplified(arena, max_record_path_bytes - 1, 1, fields.items);
    var counted = std.testing.FailingAllocator.init(arena, .{});
    const section = try open(counted.allocator(), longest);
    try std.testing.expectEqual(@as(usize, 2), section.entries.len);
    try std.testing.expectEqual(max_record_path_bytes, section.entries[1].path.len);
    try std.testing.expect(counted.allocated_bytes <= openBound(longest.len));
    // Many records sharing a long prefix: every path at most the cap, the
    // whole allocation within `openBound`.
    var inputs = std.ArrayList(Input).empty;
    for (0..200) |k| {
        const path = try arena.alloc(u8, max_record_path_bytes);
        @memset(path, 'p');
        path[path.len - 2] = 'a' + @as(u8, @intCast(k / 26));
        path[path.len - 1] = 'a' + @as(u8, @intCast(k % 26));
        try inputs.append(arena, .{ .path = path, .modified_ms = null, .fields = fields.items });
    }
    const many = try encode(arena, inputs.items);
    var counted_many = std.testing.FailingAllocator.init(arena, .{});
    const opened = try open(counted_many.allocator(), many);
    try std.testing.expectEqual(@as(usize, 200), opened.entries.len);
    try std.testing.expect(counted_many.allocated_bytes <= openBound(many.len));
    try std.testing.expect(opened.find(inputs.items[137].path) != null);
}

test "unknown header flag bits, an empty first path and too many records are damage (rework 3, rulings V1 and V2)" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var fields = std.ArrayList(u8).empty;
    try encodeFields(&fields, arena, try profile.fields(arena, "a.txt", "one line\n"));
    var inputs = [_]Input{.{ .path = "a.txt", .modified_ms = null, .fields = fields.items }};
    const good = try encode(arena, &inputs);
    _ = try open(arena, good);
    const mend = struct {
        fn mend(bytes: []u8) void {
            const flags = std.mem.readInt(u16, bytes[10..12], .little);
            std.mem.writeInt(u64, bytes[24..32], checksum.compute(checksum.kindOfFlags(flags), bytes[0..24], bytes[header_len..]), .little);
        }
    }.mend;
    for ([_]u16{ 0x0002, 0x0003, 0x8001, 0xFFFE, 0xFFFF }) |flags| {
        const bytes = try arena.dupe(u8, good);
        std.mem.writeInt(u16, bytes[10..12], flags, .little);
        mend(bytes);
        try std.testing.expectError(error.BadRecord, open(arena, bytes));
    }
    // FNV-1a (flags 0) is a known kind.
    const fnv = try arena.dupe(u8, good);
    std.mem.writeInt(u16, fnv[10..12], 0, .little);
    mend(fnv);
    _ = try open(arena, fnv);
    // A count no body of this length can hold.
    const counted = try arena.dupe(u8, good);
    std.mem.writeInt(u32, counted[12..16], @intCast((good.len - header_len) / min_record_bytes + 1), .little);
    mend(counted);
    try std.testing.expectError(error.BadRecord, open(arena, counted));
    // An empty first path.
    var empty = [_]Input{.{ .path = "", .modified_ms = null, .fields = fields.items }};
    try std.testing.expectError(error.BadRecord, open(arena, try encode(arena, &empty)));
}
