//! S6-T28 (CAP-27, FR-46): `profile-v1`, what one file holds.
//!
//! The rules of `docs/decisions/0007-a-profile-per-file.md` sections 3 and 4
//! with the orchestrator's rulings P5 to P8, ported from the Python reference
//! (`src/search_platform/profile.py`), which gives the same fields for the
//! same bytes (NFR-22; `tests/test_profile.py` and the Zig tests compare
//! both with `fixtures/profile/expected.jsonl`).
//!
//! `fields` computes what the file alone decides: `kind` (the decision list
//! K1-K15 over the first 65,536 bytes), `bytes`, `lines`, `scripts`, `title`,
//! `headings`, `dates`, `numbers` and `table`. The engine stores them for every
//! indexed file (`profile_section.zig`); `terms` and `same_as` are computed on
//! request over the request's visible scope (`service.zig`).
//!
//! Character classes, exactly as the reference's: "whitespace" is
//! `str.isspace()`'s 29 code points (`chunker.isWhitespace`), a line break
//! one of `str.splitlines()`'s (`chunker.splitLines`), a "letter" General
//! Category L* (`unicode_tables.letter_ranges`), a "number" N*
//! (`letter_digit_ranges` without the letters), a "mark" Mn or Mc. Digits,
//! month names and the other date, number and key shapes are ASCII.
//! Positions the reference counts in code points (`numbers`' four-character
//! context, `cap`) are counted in code points here.

const std = @import("std");
const chunker = @import("core").chunker;
const chunker_md = @import("core").chunker_md;
const source = @import("core").source;
const tables = @import("core").unicode_tables;

pub const head_bytes: usize = 65_536;
pub const title_cap: usize = 120;
pub const headings_cap: usize = 12;
pub const terms_cap: usize = 12;
pub const folder_terms_cap: usize = 20;
pub const scripts_cap: usize = 3;
pub const months_cap: usize = 24;

pub const Kind = enum(u8) {
    prose,
    markdown,
    table,
    structured,
    log,
    source,
    list,
    other_text,

    pub fn name(kind: Kind) []const u8 {
        return switch (kind) {
            .other_text => "other-text",
            else => @tagName(kind),
        };
    }

    pub fn parse(text: []const u8) ?Kind {
        inline for (std.meta.fields(Kind)) |field| {
            const kind: Kind = @enumFromInt(field.value);
            if (std.mem.eql(u8, text, kind.name())) return kind;
        }
        return null;
    }
};

/// The contract's order of kinds (`folder_profile`'s `kinds` object).
pub const kinds_in_order = [_]Kind{ .prose, .markdown, .table, .structured, .log, .source, .list, .other_text };

pub const Delimiter = enum(u8) {
    tab = 1,
    comma = 2,
    semicolon = 3,
    pipe = 4,

    pub fn name(delimiter: Delimiter) []const u8 {
        return @tagName(delimiter);
    }

    fn byte(delimiter: Delimiter) u8 {
        return switch (delimiter) {
            .tab => '\t',
            .comma => ',',
            .semicolon => ';',
            .pipe => '|',
        };
    }
};

pub const Table = struct { delimiter: Delimiter, columns: u64, rows: u64, header: bool };

/// The script names `scripts` can give, in the order their ids are stored.
pub const script_names = [_][]const u8{
    "Arabic",   "Armenian",  "Bengali",  "Bopomofo", "Cherokee", "Cyrillic", "Devanagari", "Ethiopic",
    "Georgian", "Greek",     "Gujarati", "Gurmukhi", "Han",      "Hangul",   "Hebrew",     "Hiragana",
    "Kannada",  "Katakana",  "Khmer",    "Lao",      "Latin",    "Malayalam", "Mongolian", "Myanmar",
    "Oriya",    "Other",     "Sinhala",  "Syriac",   "Tamil",    "Telugu",   "Thaana",     "Thai",
    "Tibetan",  "Yi",
};

pub const ScriptShare = struct { script: u8, percent: u8 };

/// Dates are kept as YYYYMMDD; months as `year * 12 + month - 1`.
pub const Dates = struct {
    count: u64 = 0,
    earliest: u32 = 0,
    latest: u32 = 0,
    ambiguous: u64 = 0,
    months: []const u32 = &.{},
    months_more: u64 = 0,
};

pub const Numbers = struct { plain: u64 = 0, amounts: u64 = 0 };

/// The fields of the file alone: what `profile-N.hybprf` stores.
pub const Fields = struct {
    kind: Kind,
    bytes: u64,
    lines: u64,
    scripts: []const ScriptShare,
    title: ?[]const u8,
    headings: []const []const u8,
    dates: Dates,
    numbers: Numbers,
    table: ?Table,
};

pub const Error = error{ OutOfMemory, InvalidUtf8 };

// ------------------------------------------------------------ characters ---

fn inRanges(ranges: []const tables.CodepointRange, cp: u21) bool {
    var lo: usize = 0;
    var hi: usize = ranges.len;
    while (lo < hi) {
        const mid = lo + (hi - lo) / 2;
        if (cp < ranges[mid].start) {
            hi = mid;
        } else if (cp > ranges[mid].end) {
            lo = mid + 1;
        } else return true;
    }
    return false;
}

pub fn isLetter(cp: u21) bool {
    return inRanges(&tables.letter_ranges, cp);
}

fn isMark(cp: u21) bool {
    return inRanges(&tables.mark_ranges, cp);
}

/// General_Category L* or N*.
fn isLetterOrNumber(cp: u21) bool {
    return inRanges(&tables.letter_digit_ranges, cp);
}

fn isSpace(cp: u21) bool {
    if (cp < 128) return isAsciiSpace(@intCast(cp));
    return chunker.isWhitespace(cp);
}

/// The ASCII members of `chunker.isWhitespace` (tab to carriage return, the
/// four separators 0x1C-0x1F, space): the same answer, without its list search.
fn isAsciiSpace(c: u8) bool {
    return (c >= 0x09 and c <= 0x0d) or (c >= 0x1c and c <= 0x20);
}

fn isDigit(c: u8) bool {
    return c >= '0' and c <= '9';
}

fn isAsciiLetter(c: u8) bool {
    return (c >= 'a' and c <= 'z') or (c >= 'A' and c <= 'Z');
}

/// `[0-9A-Za-z_]`.
fn isWordAscii(cp: u21) bool {
    return cp < 128 and (isDigit(@intCast(cp)) or isAsciiLetter(@intCast(cp)) or cp == '_');
}

fn cpDigit(cp: u21) bool {
    return cp >= '0' and cp <= '9';
}

/// The code point at byte `i` of UTF-8 and its width; a byte that begins no
/// whole character is one of width 1 (S6-T48 ruling 31: a dictionary's term
/// may come from a mapped or damaged section).
fn cpAt(bytes: []const u8, i: usize) struct { cp: u21, width: usize } {
    if (bytes[i] < 0x80) return .{ .cp = bytes[i], .width = 1 };
    const width = std.unicode.utf8ByteSequenceLength(bytes[i]) catch 1;
    if (width > bytes.len - i) return .{ .cp = bytes[i], .width = 1 };
    const cp = std.unicode.utf8Decode(bytes[i..][0..width]) catch bytes[i];
    return .{ .cp = cp, .width = width };
}

/// The width of a whitespace code point at byte `i`, or null.
fn spaceAt(bytes: []const u8, i: usize) ?usize {
    if (i >= bytes.len) return null;
    const at = cpAt(bytes, i);
    return if (isSpace(at.cp)) at.width else null;
}

fn skipSpaces(bytes: []const u8, from: usize) usize {
    var i = from;
    while (spaceAt(bytes, i)) |width| i += width;
    return i;
}

/// `chunker.stripWhitespace`, or `bytes` unchanged when they are not UTF-8:
/// the same answer, reading only the white space at each end once the bytes
/// are known to be UTF-8 (`stripWhitespace` decodes every code point twice).
fn strip(bytes: []const u8) []const u8 {
    if (!std.unicode.utf8ValidateSlice(bytes)) return bytes;
    var start: usize = 0;
    while (start < bytes.len) {
        const at = cpAt(bytes, start);
        if (!isSpace(at.cp)) break;
        start += at.width;
    }
    var end: usize = bytes.len;
    while (end > start) {
        var s = end - 1;
        while ((bytes[s] & 0xC0) == 0x80) s -= 1;
        if (!isSpace(cpAt(bytes, s).cp)) break;
        end = s;
    }
    return bytes[start..end];
}

/// `strip(bytes).len == 0`, in one pass: a code point that is not white
/// space, or a byte that does not decode, settles it at once (`strip` keeps
/// such bytes: whole when they are not UTF-8, else that code point).
fn isBlank(bytes: []const u8) bool {
    var i: usize = 0;
    while (i < bytes.len) {
        const c = bytes[i];
        if (c < 0x80) {
            if (!isAsciiSpace(c)) return false;
            i += 1;
            continue;
        }
        const width = std.unicode.utf8ByteSequenceLength(c) catch return false;
        if (i + width > bytes.len) return false;
        const cp = std.unicode.utf8Decode(bytes[i..][0..width]) catch return false;
        if (!chunker.isWhitespace(cp)) return false;
        i += width;
    }
    return true;
}

fn firstIsSpace(bytes: []const u8) bool {
    return spaceAt(bytes, 0) != null;
}

fn codepointCount(bytes: []const u8) usize {
    return std.unicode.utf8CountCodepoints(bytes) catch bytes.len;
}

/// The first `limit` code points of `text` (the reference's `text[:limit]`).
fn capPlain(text: []const u8, limit: usize) []const u8 {
    var i: usize = 0;
    var n: usize = 0;
    while (i < text.len and n < limit) : (n += 1) i += cpAt(text, i).width;
    return text[0..i];
}

/// A title, heading or key cut to at most `limit` code points. Rework 2,
/// ruling T7: the cut never parts a letter from the marks (Mn, Mc) that
/// follow it: while the code point just after the cut is a mark, the cut
/// moves back one code point (so a letter cut from its marks goes with them).
pub fn cap(text: []const u8, limit: usize) []const u8 {
    var i = capPlain(text, limit).len;
    while (i > 0 and i < text.len and isMark(cpAt(text, i).cp)) {
        i -= 1;
        while (i > 0 and (text[i] & 0xC0) == 0x80) i -= 1;
    }
    return text[0..i];
}

fn decode(allocator: std.mem.Allocator, text: []const u8) Error![]u21 {
    const out = try allocator.alloc(u21, codepointCount(text));
    var view = std.unicode.Utf8View.init(text) catch return error.InvalidUtf8;
    var it = view.iterator();
    var k: usize = 0;
    while (it.nextCodepoint()) |cp| : (k += 1) out[k] = cp;
    return out;
}

// --------------------------------------------------------------- the head ---

const MARKDOWN_EXT = [_][]const u8{ ".md", ".markdown", ".mdown", ".mkd", ".mkdn" };
const STRUCTURED_EXT = [_][]const u8{
    ".json", ".jsonl", ".ndjson", ".geojson", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
    ".properties", ".plist", ".xml", ".xsd", ".xsl", ".xslt",
};
const TABLE_EXT = [_]struct { []const u8, Delimiter }{ .{ ".csv", .comma }, .{ ".tsv", .tab }, .{ ".tab", .tab }, .{ ".psv", .pipe } };
const LOG_EXT = [_][]const u8{".log"};
const SOURCE_EXT = [_][]const u8{
    ".py",   ".pyi",   ".js",     ".mjs",    ".cjs",   ".ts",    ".tsx",    ".jsx",   ".c",   ".h",     ".cc",
    ".cpp",  ".cxx",   ".hpp",    ".hh",     ".m",     ".mm",    ".swift",  ".java",  ".kt",  ".kts",   ".scala",
    ".go",   ".rs",    ".zig",    ".rb",     ".php",   ".pl",    ".pm",     ".lua",   ".r",   ".jl",    ".dart",
    ".cs",   ".fs",    ".vb",     ".sql",    ".sh",    ".bash",  ".zsh",    ".fish",  ".ps1", ".bat",   ".cmd",
    ".css",  ".scss",  ".sass",   ".less",   ".html",  ".htm",   ".xhtml",  ".vue",   ".svelte", ".el", ".clj",
    ".ex",   ".exs",   ".erl",    ".hs",     ".ml",    ".mli",   ".nim",    ".groovy", ".gradle", ".cmake", ".mk",
    ".asm",  ".s",
};
const SOURCE_NAMES = [_][]const u8{
    "Makefile", "makefile", "GNUmakefile", "Dockerfile", "Containerfile", "Rakefile", "Gemfile",
    "Justfile", "justfile", "Vagrantfile", "Jenkinsfile", "CMakeLists.txt",
};

fn inList(list: []const []const u8, item: []const u8) bool {
    for (list) |candidate| if (std.mem.eql(u8, candidate, item)) return true;
    return false;
}

fn baseName(path: []const u8) []const u8 {
    return if (std.mem.lastIndexOfScalar(u8, path, '/')) |slash| path[slash + 1 ..] else path;
}

/// The last `.suffix` of the base name, ASCII letters lower-cased; "" when the
/// name has none or starts with it. At most 16 bytes are kept (no listed
/// extension is longer).
fn extension(buffer: *[16]u8, path: []const u8) []const u8 {
    const name = baseName(path);
    const dot = std.mem.lastIndexOfScalar(u8, name, '.') orelse return "";
    if (dot == 0) return "";
    const suffix = name[dot..];
    if (suffix.len > buffer.len) return "";
    for (suffix, 0..) |c, k| buffer[k] = std.ascii.toLower(c);
    return buffer[0..suffix.len];
}

fn tableExtension(ext: []const u8) ?Delimiter {
    for (TABLE_EXT) |item| if (std.mem.eql(u8, item[0], ext)) return item[1];
    return null;
}

const Head = struct {
    /// The text without a leading BOM.
    text: []const u8,
    /// The head's lines (`str.splitlines()`).
    lines: []chunker.Line,
    /// The head as the reference scans it: `text` when complete, else the
    /// lines joined by LF.
    head: []const u8,
    complete: bool,
};

/// `body_lines`, when given, are `chunker.splitLines` of the text without
/// its BOM, made by the chunker (rework ruling Q1).
fn splitText(allocator: std.mem.Allocator, data: []const u8, body_lines: ?[]chunker.Line) Error!Head {
    const body = if (std.mem.startsWith(u8, data, "\xef\xbb\xbf")) data[3..] else data;
    if (body.len <= head_bytes) {
        const lines = body_lines orelse try chunker.splitLines(allocator, body);
        return .{ .text = body, .lines = lines, .head = body, .complete = true };
    }
    var cut = head_bytes;
    while (cut > 0 and (body[cut] & 0xC0) == 0x80) cut -= 1;
    var lines = try chunker.splitLines(allocator, body[0..cut]);
    if (lines.len > 1) lines = lines[0 .. lines.len - 1];
    var joined = std.ArrayList(u8).empty;
    for (lines, 0..) |line, k| {
        if (k > 0) try joined.append(allocator, '\n');
        try joined.appendSlice(allocator, line.bytes);
    }
    return .{ .text = body, .lines = lines, .head = joined.items, .complete = false };
}

// -------------------------------------------------------------------- JSON ---

const Scan = enum { done, end, bad };

fn isJsonSpace(c: u8) bool {
    return c == ' ' or c == '\t' or c == '\n' or c == '\r';
}

fn isHex(c: u8) bool {
    return isDigit(c) or (c >= 'a' and c <= 'f') or (c >= 'A' and c <= 'F');
}

fn hex4(s: []const u8) u21 {
    return std.fmt.parseInt(u21, s, 16) catch unreachable;
}

const Keys = struct {
    list: std.ArrayList([]const u8) = .empty,
    limit: usize,

    fn add(keys: *Keys, allocator: std.mem.Allocator, key: []const u8) error{OutOfMemory}!void {
        if (keys.list.items.len >= keys.limit) return;
        for (keys.list.items) |seen| if (std.mem.eql(u8, seen, key)) return;
        try keys.list.append(allocator, try allocator.dupe(u8, key));
    }
};

const JsonScanner = struct {
    s: []const u8,
    i: usize = 0,
    allocator: std.mem.Allocator,
    buffer: std.ArrayList(u8) = .empty,

    const Stop = error{ End, Bad, OutOfMemory };

    fn ws(scanner: *JsonScanner) void {
        while (scanner.i < scanner.s.len and isJsonSpace(scanner.s[scanner.i])) scanner.i += 1;
    }

    /// A string at `i` (`s[i] == '"'`); its decoded text is in `buffer` when
    /// `keep`. Escapes decode as the reference's: `\n` gives `n`, `\uXXXX`
    /// the code point (a pair joined, a lone surrogate U+FFFD).
    fn string(scanner: *JsonScanner, keep: bool) Stop!void {
        const s = scanner.s;
        scanner.buffer.clearRetainingCapacity();
        var i = scanner.i + 1;
        while (true) {
            if (i >= s.len) return error.End;
            const c = s[i];
            if (c == '"') {
                scanner.i = i + 1;
                return;
            }
            if (c == '\\') {
                if (i + 1 >= s.len) return error.End;
                const e = s[i + 1];
                if (std.mem.indexOfScalar(u8, "\"\\/bfnrt", e) != null) {
                    if (keep) try scanner.buffer.append(scanner.allocator, e);
                    i += 2;
                    continue;
                }
                if (e == 'u') {
                    const hexd = s[i + 2 .. @min(s.len, i + 6)];
                    for (hexd) |h| if (!isHex(h)) return error.Bad;
                    if (hexd.len < 4) return error.End;
                    var unit: u21 = hex4(hexd);
                    i += 6;
                    if (unit >= 0xD800 and unit <= 0xDBFF) {
                        const low_ok = i + 6 <= s.len and s[i] == '\\' and s[i + 1] == 'u' and
                            isHex(s[i + 2]) and isHex(s[i + 3]) and isHex(s[i + 4]) and isHex(s[i + 5]);
                        const low: u21 = if (low_ok) hex4(s[i + 2 .. i + 6]) else 0;
                        if (low_ok and low >= 0xDC00 and low <= 0xDFFF) {
                            unit = 0x10000 + ((unit - 0xD800) << 10) + (low - 0xDC00);
                            i += 6;
                        } else unit = 0xFFFD;
                    } else if (unit >= 0xDC00 and unit <= 0xDFFF) unit = 0xFFFD;
                    if (keep) {
                        var out: [4]u8 = undefined;
                        const n = std.unicode.utf8Encode(unit, &out) catch unreachable;
                        try scanner.buffer.appendSlice(scanner.allocator, out[0..n]);
                    }
                    continue;
                }
                return error.Bad;
            }
            if (c < 0x20) return error.Bad;
            if (keep) try scanner.buffer.append(scanner.allocator, c);
            i += 1;
        }
    }

    fn number(s: []const u8, i: usize) ?usize {
        var j = i;
        if (j < s.len and s[j] == '-') j += 1;
        if (j >= s.len) return null;
        if (s[j] == '0') {
            j += 1;
        } else if (s[j] >= '1' and s[j] <= '9') {
            j += 1;
            while (j < s.len and isDigit(s[j])) j += 1;
        } else return null;
        if (j + 1 < s.len and s[j] == '.' and isDigit(s[j + 1])) {
            j += 2;
            while (j < s.len and isDigit(s[j])) j += 1;
        }
        if (j < s.len and (s[j] == 'e' or s[j] == 'E')) {
            var k = j + 1;
            if (k < s.len and (s[k] == '+' or s[k] == '-')) k += 1;
            if (k < s.len and isDigit(s[k])) {
                k += 1;
                while (k < s.len and isDigit(s[k])) k += 1;
                j = k;
            }
        }
        return j;
    }

    fn scalar(scanner: *JsonScanner) Stop!void {
        const s = scanner.s;
        const i = scanner.i;
        if (s[i] == '"') return scanner.string(false);
        for ([_][]const u8{ "true", "false", "null" }) |word| {
            if (std.mem.startsWith(u8, s[i..], word)) {
                scanner.i = i + word.len;
                return;
            }
            if (std.mem.startsWith(u8, word, s[i..]) and i + word.len > s.len) return error.End;
        }
        if (number(s, i)) |end| {
            if (end == s.len) return error.End;
            scanner.i = end;
            return;
        }
        if (s[i] == '-' and i + 1 == s.len) return error.End;
        return error.Bad;
    }

    const Expect = enum { value, value_or_close, key_or_close, key, colon, comma_or_close, end };

    fn run(scanner: *JsonScanner, keys: *Keys) Stop!void {
        var stack = std.ArrayList(u8).empty;
        defer stack.deinit(scanner.allocator);
        const s = scanner.s;
        scanner.ws();
        if (scanner.i >= s.len) return error.End;
        var expect: Expect = .value;
        while (true) {
            scanner.ws();
            if (scanner.i >= s.len) {
                if (expect == .end) return;
                return error.End;
            }
            const c = s[scanner.i];
            switch (expect) {
                .end => return error.Bad,
                .value, .value_or_close => {
                    if (c == ']' and expect == .value_or_close) {
                        _ = stack.pop();
                        scanner.i += 1;
                        expect = if (stack.items.len > 0) .comma_or_close else .end;
                        continue;
                    }
                    if (c == '{' or c == '[') {
                        try stack.append(scanner.allocator, c);
                        scanner.i += 1;
                        expect = if (c == '{') .key_or_close else .value_or_close;
                        continue;
                    }
                    try scanner.scalar();
                    expect = if (stack.items.len > 0) .comma_or_close else .end;
                },
                .key_or_close, .key => {
                    if (c == '}' and expect == .key_or_close) {
                        _ = stack.pop();
                        scanner.i += 1;
                        expect = if (stack.items.len > 0) .comma_or_close else .end;
                        continue;
                    }
                    if (c != '"') return error.Bad;
                    const depth_one = stack.items.len == 1;
                    try scanner.string(depth_one);
                    if (depth_one) try keys.add(scanner.allocator, scanner.buffer.items);
                    expect = .colon;
                },
                .colon => {
                    if (c != ':') return error.Bad;
                    scanner.i += 1;
                    expect = .value;
                },
                .comma_or_close => {
                    const top = stack.items[stack.items.len - 1];
                    if (c == ',') {
                        scanner.i += 1;
                        expect = if (top == '{') .key else .value;
                        continue;
                    }
                    if ((c == '}' and top == '{') or (c == ']' and top == '[')) {
                        _ = stack.pop();
                        scanner.i += 1;
                        expect = if (stack.items.len > 0) .comma_or_close else .end;
                        continue;
                    }
                    return error.Bad;
                },
            }
        }
    }
};

/// Whether `s` is one JSON text (or, not `complete`, a prefix of one), and
/// the first distinct depth-1 object keys (at most `headings_cap`).
fn jsonScan(allocator: std.mem.Allocator, s: []const u8, complete: bool, keys: *Keys) Error!bool {
    var scanner = JsonScanner{ .s = s, .allocator = allocator };
    scanner.run(keys) catch |err| switch (err) {
        error.End => return !complete,
        error.Bad => return false,
        error.OutOfMemory => return error.OutOfMemory,
    };
    return true;
}

fn trimJsonSpace(s: []const u8) []const u8 {
    return std.mem.trim(u8, s, " \t\n\r");
}

// ------------------------------------------------------------------ markup ---

fn lstrip(bytes: []const u8) []const u8 {
    return bytes[skipSpaces(bytes, 0)..];
}

fn markupStart(head: []const u8) []const u8 {
    var s = lstrip(head);
    if (std.mem.startsWith(u8, s, "<?xml")) {
        s = if (std.mem.indexOf(u8, s, "?>")) |end| lstrip(s[end + 2 ..]) else "";
    }
    return s;
}

fn isHtml(head: []const u8) bool {
    const start = capPlain(markupStart(head), 16);
    var lower: [64]u8 = undefined;
    const n = @min(start.len, lower.len);
    for (start[0..n], 0..) |c, k| lower[k] = std.ascii.toLower(c);
    const s = lower[0..n];
    if (std.mem.startsWith(u8, s, "<!doctype html")) return true;
    if (!std.mem.startsWith(u8, s, "<html")) return false;
    return s.len == 5 or std.mem.indexOfScalar(u8, " \t\r\n>", s[5]) != null;
}

/// `[A-Za-z_:][A-Za-z0-9_:.\-]*` at `i`: its end, or null.
fn tagName(s: []const u8, i: usize) ?usize {
    if (i >= s.len) return null;
    const c = s[i];
    if (!(isAsciiLetter(c) or c == '_' or c == ':')) return null;
    var j = i + 1;
    while (j < s.len and (isAsciiLetter(s[j]) or isDigit(s[j]) or std.mem.indexOfScalar(u8, "_:.-", s[j]) != null)) j += 1;
    return j;
}

fn xmlScan(allocator: std.mem.Allocator, s: []const u8, complete: bool, children: *Keys) Error!bool {
    if (!std.mem.startsWith(u8, lstrip(s), "<")) return false;
    var i: usize = 0;
    var stack = std.ArrayList([]const u8).empty;
    var root_done = false;
    var root_seen = false;
    while (i < s.len) {
        const lt = std.mem.indexOfScalarPos(u8, s, i, '<');
        const text = if (lt) |at| s[i..at] else s[i..];
        if (!isBlank(text) and stack.items.len == 0) return false;
        i = lt orelse break;
        const openers = [_]struct { []const u8, []const u8 }{
            .{ "<!--", "-->" }, .{ "<![CDATA[", "]]>" }, .{ "<?", "?>" }, .{ "<!", ">" },
        };
        var skipped = false;
        for (openers) |pair| {
            if (std.mem.startsWith(u8, s[i..], pair[0])) {
                const end = std.mem.indexOfPos(u8, s, i + pair[0].len, pair[1]) orelse return !complete;
                i = end + pair[1].len;
                skipped = true;
                break;
            }
        }
        if (skipped) continue;
        var j = i + 1;
        var quote: u8 = 0;
        while (j < s.len) : (j += 1) {
            const c = s[j];
            if (quote != 0) {
                if (c == quote) quote = 0;
            } else if (c == '"' or c == '\'') {
                quote = c;
            } else if (c == '>') break;
        }
        if (j >= s.len) return !complete;
        const inner = s[i + 1 .. j];
        i = j + 1;
        if (std.mem.startsWith(u8, inner, "/")) {
            const end = tagName(inner, 1) orelse return false;
            if (stack.items.len == 0 or !std.mem.eql(u8, stack.items[stack.items.len - 1], inner[1..end])) return false;
            _ = stack.pop();
            if (stack.items.len == 0) root_done = true;
            continue;
        }
        const end = tagName(inner, 0) orelse return false;
        const name = inner[0..end];
        if (root_done) return false;
        if (stack.items.len == 1) try children.add(allocator, name);
        if (stack.items.len == 0) root_seen = true;
        if (std.mem.endsWith(u8, inner, "/")) {
            if (stack.items.len == 0) root_done = true;
            continue;
        }
        try stack.append(allocator, name);
    }
    if (complete) return root_seen and stack.items.len == 0;
    return root_seen;
}

// ------------------------------------------------------------------ tables ---

/// Records of fields, kept compactly: `fields[record_starts[r]..record_starts[r + 1]]`
/// are record r's fields, each `content[field_starts[f]..field_starts[f + 1]]`.
const Records = struct {
    content: std.ArrayList(u8) = .empty,
    field_starts: std.ArrayList(u32) = .empty,
    record_starts: std.ArrayList(u32) = .empty,

    fn count(records: *const Records) usize {
        return records.record_starts.items.len -| 1;
    }

    fn len(records: *const Records, r: usize) usize {
        return records.record_starts.items[r + 1] - records.record_starts.items[r];
    }

    fn field(records: *const Records, r: usize, k: usize) []const u8 {
        const f = records.record_starts.items[r] + k;
        return records.content.items[records.field_starts.items[f]..records.field_starts.items[f + 1]];
    }

    fn init(records: *Records, allocator: std.mem.Allocator) Error!void {
        try records.field_starts.append(allocator, 0);
        try records.record_starts.append(allocator, 0);
    }

    fn endField(records: *Records, allocator: std.mem.Allocator) Error!void {
        try records.field_starts.append(allocator, @intCast(records.content.items.len));
    }

    fn endRecord(records: *Records, allocator: std.mem.Allocator) Error!void {
        try records.record_starts.append(allocator, @intCast(records.field_starts.items.len - 1));
    }

    /// Drop the last record (and its fields).
    fn dropLast(records: *Records) void {
        const starts = records.record_starts.items;
        const first_field = starts[starts.len - 2];
        records.record_starts.items.len -= 1;
        records.field_starts.items.len = first_field + 1;
        records.content.items.len = records.field_starts.items[first_field];
    }

    /// Drop the last record when it is one blank field.
    fn dropIfBlank(records: *Records) void {
        const r = records.count() - 1;
        if (records.len(r) == 1 and isBlank(records.field(r, 0))) records.dropLast();
    }
};

fn isLineBreakCp(cp: u21) bool {
    return switch (cp) {
        0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0x85, 0x2028, 0x2029 => true,
        else => false,
    };
}

/// RFC 4180 records over every `str.splitlines` terminator (the reference's `csv_records`).
fn csvRecords(allocator: std.mem.Allocator, text: []const u8, delim: u8, complete: bool) Error!Records {
    var records = Records{};
    try records.init(allocator);
    var i: usize = 0;
    var quoted = false;
    var at_start = true;
    var fields_in_record: usize = 0;
    var field_len: usize = 0;
    while (i < text.len) {
        const at = cpAt(text, i);
        const c = at.cp;
        if (quoted) {
            if (c == '"') {
                if (i + 1 < text.len and text[i + 1] == '"') {
                    try records.content.append(allocator, '"');
                    field_len += 1;
                    i += 2;
                    continue;
                }
                quoted = false;
                i += 1;
                continue;
            }
            try records.content.appendSlice(allocator, text[i .. i + at.width]);
            field_len += 1;
            i += at.width;
            continue;
        }
        if (c == '"' and at_start) {
            quoted = true;
            at_start = false;
            i += 1;
            continue;
        }
        if (c == delim) {
            try records.endField(allocator);
            fields_in_record += 1;
            field_len = 0;
            at_start = true;
            i += 1;
            continue;
        }
        if (isLineBreakCp(c)) {
            try records.endField(allocator);
            try records.endRecord(allocator);
            records.dropIfBlank();
            fields_in_record = 0;
            field_len = 0;
            at_start = true;
            i += if (c == '\r' and i + 1 < text.len and text[i + 1] == '\n') 2 else at.width;
            continue;
        }
        try records.content.appendSlice(allocator, text[i .. i + at.width]);
        field_len += 1;
        at_start = false;
        i += at.width;
    }
    if (field_len > 0 or fields_in_record > 0) {
        try records.endField(allocator);
        try records.endRecord(allocator);
        if (!complete) records.dropLast() else records.dropIfBlank();
    }
    return records;
}

/// `(?<!\\)\|` splits of `|a|b|` lines; another line is one field (stripped).
fn pipeRecords(allocator: std.mem.Allocator, nonblank: []const []const u8) Error!Records {
    var records = Records{};
    try records.init(allocator);
    for (nonblank) |line| {
        const s = strip(line);
        if (s.len >= 2 and s[0] == '|' and s[s.len - 1] == '|') {
            const inner = s[1 .. s.len - 1];
            var start: usize = 0;
            for (inner, 0..) |c, k| {
                if (c == '|' and !(k > 0 and inner[k - 1] == '\\')) {
                    try records.content.appendSlice(allocator, inner[start..k]);
                    try records.endField(allocator);
                    start = k + 1;
                }
            }
            try records.content.appendSlice(allocator, inner[start..]);
            try records.endField(allocator);
        } else {
            try records.content.appendSlice(allocator, s);
            try records.endField(allocator);
        }
        try records.endRecord(allocator);
    }
    return records;
}

/// `^\s*:?-+:?\s*$`.
fn isSeparatorCell(cell: []const u8) bool {
    var i = skipSpaces(cell, 0);
    if (i < cell.len and cell[i] == ':') i += 1;
    const dashes = i;
    while (i < cell.len and cell[i] == '-') i += 1;
    if (i == dashes) return false;
    if (i < cell.len and cell[i] == ':') i += 1;
    return skipSpaces(cell, i) == cell.len;
}

fn isSeparatorRow(records: *const Records, r: usize) bool {
    const n = records.len(r);
    if (n < 1) return false;
    for (0..n) |k| if (!isSeparatorCell(records.field(r, k))) return false;
    return true;
}

/// The most common field count (a tie to the larger count) and how many records have it.
fn modeColumns(allocator: std.mem.Allocator, records: *const Records) Error!struct { c: usize, with_c: usize } {
    var counts = std.AutoHashMap(usize, usize).init(allocator);
    defer counts.deinit();
    for (0..records.count()) |r| {
        const entry = try counts.getOrPut(records.len(r));
        if (!entry.found_existing) entry.value_ptr.* = 0;
        entry.value_ptr.* += 1;
    }
    var best_c: usize = 0;
    var best: usize = 0;
    var it = counts.iterator();
    while (it.next()) |entry| {
        if (entry.value_ptr.* > best or (entry.value_ptr.* == best and entry.key_ptr.* > best_c)) {
            best = entry.value_ptr.*;
            best_c = entry.key_ptr.*;
        }
    }
    return .{ .c = best_c, .with_c = best };
}

const Shape = struct { records: Records, c: usize, with_c: usize };

fn tableShape(allocator: std.mem.Allocator, delimiter: Delimiter, head: []const u8, nonblank: []const []const u8, complete: bool) Error!?Shape {
    const records = if (delimiter == .pipe) try pipeRecords(allocator, nonblank) else try csvRecords(allocator, head, delimiter.byte(), complete);
    if (records.count() == 0) return null;
    const mode = try modeColumns(allocator, &records);
    return .{ .records = records, .c = mode.c, .with_c = mode.with_c };
}

fn tableTest(allocator: std.mem.Allocator, head: []const u8, nonblank: []const []const u8, complete: bool, ext: []const u8) Error!?struct { Delimiter, Shape } {
    for ([_]Delimiter{ .tab, .comma, .semicolon, .pipe }) |delimiter| {
        // The test needs only each record's field count: counted first, without
        // the fields; the records are made only for the delimiter that passes.
        // Without the delimiter every record is one field, below the two a table needs.
        if (delimiter != .pipe and std.mem.indexOfScalar(u8, head, delimiter.byte()) == null) continue;
        const counts = try fieldCounts(allocator, delimiter, head, nonblank, complete);
        if (counts.len == 0) continue;
        const mode = try modeOfCounts(allocator, counts);
        var least: usize = 2;
        if ((delimiter == .comma or delimiter == .semicolon) and tableExtension(ext) != delimiter) least = 3;
        if (mode.c >= least and mode.with_c >= 2 and mode.with_c * 5 >= counts.len * 4) {
            const shape = (try tableShape(allocator, delimiter, head, nonblank, complete)).?;
            if (std.debug.runtime_safety) std.debug.assert(shape.records.count() == counts.len and shape.c == mode.c and shape.with_c == mode.with_c);
            return .{ delimiter, shape };
        }
    }
    return null;
}

/// Each record's field count, as `pipeRecords` or `csvRecords` make the
/// records (the same records dropped), without keeping the fields.
fn fieldCounts(allocator: std.mem.Allocator, delimiter: Delimiter, head: []const u8, nonblank: []const []const u8, complete: bool) Error![]const usize {
    var counts = std.ArrayList(usize).empty;
    if (delimiter == .pipe) {
        try counts.ensureTotalCapacityPrecise(allocator, nonblank.len);
        for (nonblank) |line| {
            const s = strip(line);
            var n: usize = 1;
            if (s.len >= 2 and s[0] == '|' and s[s.len - 1] == '|') {
                const inner = s[1 .. s.len - 1];
                for (inner, 0..) |c, k| {
                    if (c == '|' and !(k > 0 and inner[k - 1] == '\\')) n += 1;
                }
            }
            counts.appendAssumeCapacity(n);
        }
        return counts.items;
    }
    const text = head;
    const delim = delimiter.byte();
    var i: usize = 0;
    var quoted = false;
    var at_start = true;
    var fields_in_record: usize = 0;
    var field_len: usize = 0;
    // Whether the current field's text so far is blank (every piece of it
    // `isBlank`; the pieces are whole code points, so their join is blank
    // exactly when each is, and one code point of the head, which is valid
    // UTF-8, is blank exactly when it is white space).
    var field_blank = true;
    while (i < text.len) {
        // Runs that cannot change the counts, skipped as bytes: inside quotes
        // once the field holds text, everything to the next quote; outside,
        // once the field holds text, everything to the next delimiter or
        // byte that can begin a line break (no continuation byte is one).
        if (!field_blank) {
            if (quoted) {
                i = std.mem.indexOfScalarPos(u8, text, i, '"') orelse text.len;
            } else if (!at_start) {
                while (i < text.len) : (i += 1) {
                    const b = text[i];
                    if (b == delim or (b >= 0x0a and b <= 0x0d) or (b >= 0x1c and b <= 0x1e) or b == 0xC2 or b == 0xE2) break;
                }
            }
            if (i >= text.len) break;
        }
        const at = cpAt(text, i);
        const c = at.cp;
        if (quoted) {
            if (c == '"') {
                if (i + 1 < text.len and text[i + 1] == '"') {
                    field_blank = false;
                    field_len += 1;
                    i += 2;
                    continue;
                }
                quoted = false;
                i += 1;
                continue;
            }
            if (field_blank and !isSpace(c)) field_blank = false;
            field_len += 1;
            i += at.width;
            continue;
        }
        if (c == '"' and at_start) {
            quoted = true;
            at_start = false;
            i += 1;
            continue;
        }
        if (c == delim) {
            fields_in_record += 1;
            field_len = 0;
            field_blank = true;
            at_start = true;
            i += 1;
            continue;
        }
        if (isLineBreakCp(c)) {
            fields_in_record += 1;
            // `dropIfBlank`: a record of one blank field is not kept.
            if (!(fields_in_record == 1 and field_blank)) try counts.append(allocator, fields_in_record);
            fields_in_record = 0;
            field_len = 0;
            field_blank = true;
            at_start = true;
            i += if (c == '\r' and i + 1 < text.len and text[i + 1] == '\n') 2 else at.width;
            continue;
        }
        if (field_blank and !isSpace(c)) field_blank = false;
        field_len += 1;
        at_start = false;
        i += at.width;
    }
    if (field_len > 0 or fields_in_record > 0) {
        fields_in_record += 1;
        // `dropLast` when the head is cut, else `dropIfBlank`.
        if (complete and !(fields_in_record == 1 and field_blank)) try counts.append(allocator, fields_in_record);
    }
    return counts.items;
}

/// `modeColumns` over field counts.
fn modeOfCounts(allocator: std.mem.Allocator, counts: []const usize) Error!struct { c: usize, with_c: usize } {
    var tally = std.AutoHashMap(usize, usize).init(allocator);
    defer tally.deinit();
    for (counts) |c| {
        const entry = try tally.getOrPut(c);
        if (!entry.found_existing) entry.value_ptr.* = 0;
        entry.value_ptr.* += 1;
    }
    var best_c: usize = 0;
    var best: usize = 0;
    var it = tally.iterator();
    while (it.next()) |entry| {
        if (entry.value_ptr.* > best or (entry.value_ptr.* == best and entry.key_ptr.* > best_c)) {
            best = entry.value_ptr.*;
            best_c = entry.key_ptr.*;
        }
    }
    return .{ .c = best_c, .with_c = best };
}

/// The table's shape over the head's records. `rows` here counts the head's
/// records; `fields` counts the whole file's (rework 2, ruling T4).
///
/// Rework 2, ruling T1: no count goes below zero. A pipe table's header is
/// its first row of c fields when that row is not itself a separator row
/// and the next record is one; the separators counted are the rows of c
/// fields that are separator rows, so the header is never among them and
/// `rows` = (rows of c fields) - separators - header is never negative. A
/// table of separator rows only has no header and 0 rows.
fn tableInfo(allocator: std.mem.Allocator, delimiter: Delimiter, shape: *const Shape) Error!Table {
    const records = &shape.records;
    const c = shape.c;
    var rows: usize = 0;
    var separator: usize = 0;
    var header = false;
    for (0..records.count()) |r| if (records.len(r) == c) {
        rows += 1;
        if (delimiter == .pipe and isSeparatorRow(records, r)) separator += 1;
    };
    if (delimiter == .pipe) {
        var first: ?usize = null;
        for (0..records.count()) |r| if (records.len(r) == c) {
            first = r;
            break;
        };
        if (first) |f| if (!isSeparatorRow(records, f) and f + 1 < records.count() and isSeparatorRow(records, f + 1)) {
            header = true;
        };
    } else if (records.count() > 0 and records.len(0) == c) {
        header = true;
        // Pairwise distinct, by a set of the stripped cells (F11: comparing
        // every pair was quadratic in the field count).
        var cells = std.StringHashMap(void).init(allocator);
        defer cells.deinit();
        for (0..c) |k| {
            const cell = strip(records.field(0, k));
            if (cell.len == 0 or try numericLike(allocator, cell)) {
                header = false;
                break;
            }
            const entry = try cells.getOrPut(cell);
            if (entry.found_existing) {
                header = false;
                break;
            }
        }
        if (header) {
            var seen: usize = 0;
            var r: usize = 1;
            outer: while (r < records.count() and seen < 49) : (r += 1) {
                if (records.len(r) != c) continue;
                seen += 1;
                for (0..c) |k| if (std.mem.eql(u8, strip(records.field(r, k)), strip(records.field(0, k)))) {
                    header = false;
                    break :outer;
                };
            }
        }
    }
    return .{ .delimiter = delimiter, .columns = c, .rows = rowsOf(rows, separator, header), .header = header };
}

fn headerNames(allocator: std.mem.Allocator, shape: *const Shape) Error![]const []const u8 {
    const records = &shape.records;
    for (0..records.count()) |r| if (records.len(r) == shape.c) {
        const n = @min(shape.c, headings_cap);
        const out = try allocator.alloc([]const u8, n);
        for (0..n) |k| out[k] = try allocator.dupe(u8, cap(strip(records.field(r, k)), title_cap));
        return out;
    };
    return &.{};
}

// -------------------------------------------------------------------- logs ---

fn startsWithAny(s: []const u8, words: []const []const u8) bool {
    for (words) |word| if (std.mem.startsWith(u8, s, word)) return true;
    return false;
}

fn digitsAt(s: []const u8, i: usize, n: usize) bool {
    if (i + n > s.len) return false;
    for (s[i .. i + n]) |c| if (!isDigit(c)) return false;
    return true;
}

fn notDigitAt(s: []const u8, i: usize) bool {
    return i >= s.len or !isDigit(s[i]);
}

const LEVELS = [_][]const u8{ "TRACE", "DEBUG", "INFO", "NOTICE", "WARNING", "WARN", "ERROR", "ERR", "FATAL", "CRITICAL", "CRIT", "SEVERE" };
const MONTH3 = [_][]const u8{ "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec" };

/// `_STAMP` at the start of `s`.
fn stampMatch(s: []const u8) bool {
    const sep = "-/.";
    if (digitsAt(s, 0, 4) and s.len > 4 and std.mem.indexOfScalar(u8, sep, s[4]) != null and digitsAt(s, 5, 2) and
        s.len > 7 and std.mem.indexOfScalar(u8, sep, s[7]) != null and digitsAt(s, 8, 2) and notDigitAt(s, 10)) return true;
    if (digitsAt(s, 0, 2) and s.len > 2 and s[2] == ':' and digitsAt(s, 3, 2)) {
        if (s.len > 5 and s[5] == ':' and digitsAt(s, 6, 2) and notDigitAt(s, 8)) return true;
        if (notDigitAt(s, 5)) return true;
    }
    if (startsWithAny(s, &MONTH3) and s.len >= 15 and s[3] == ' ' and (s[4] == ' ' or isDigit(s[4])) and isDigit(s[5]) and
        s[6] == ' ' and digitsAt(s, 7, 2) and s[9] == ':' and digitsAt(s, 10, 2) and s[12] == ':' and digitsAt(s, 13, 2)) return true;
    for (LEVELS) |level| {
        if (!std.mem.startsWith(u8, s, level)) continue;
        const k = level.len;
        if (k == s.len) return true;
        if (s[k] == ':' or s[k] == ']' or s[k] == '-' or spaceAt(s, k) != null) return true;
    }
    return false;
}

fn startsWithStamp(line: []const u8) bool {
    const s = if (line.len > 0 and std.mem.indexOfScalar(u8, "[(<", line[0]) != null) line[1..] else line;
    // Every stamp starts with a digit, a month's initial or a level's.
    if (s.len == 0) return false;
    switch (s[0]) {
        '0'...'9', 'J', 'F', 'M', 'A', 'S', 'O', 'N', 'D', 'T', 'I', 'W', 'E', 'C' => {},
        else => return false,
    }
    return stampMatch(s);
}

fn logTest(nonblank: []const []const u8) bool {
    var records: usize = 0;
    var stamped: usize = 0;
    for (nonblank) |line| {
        if (firstIsSpace(line)) continue;
        records += 1;
        if (startsWithStamp(line)) stamped += 1;
    }
    return stamped >= 2 and stamped * 2 > records;
}

// ---------------------------------------------------- Markdown and source ---

/// `\s+\S` at `i`.
fn spacesThenText(line: []const u8, i: usize) bool {
    const j = skipSpaces(line, i);
    return j > i and j < line.len;
}

/// `^\s*(?:[-*+•]|[0-9]{1,3}[.)])\s+\S`.
fn bulletMatch(line: []const u8) bool {
    var i = skipSpaces(line, 0);
    if (i >= line.len) return false;
    if (std.mem.indexOfScalar(u8, "-*+", line[i]) != null) {
        i += 1;
    } else if (std.mem.startsWith(u8, line[i..], "\u{2022}")) {
        i += 3;
    } else {
        var n: usize = 0;
        while (i + n < line.len and isDigit(line[i + n])) n += 1;
        if (n < 1 or n > 3 or i + n >= line.len or (line[i + n] != '.' and line[i + n] != ')')) return false;
        i += n + 1;
    }
    return spacesThenText(line, i);
}

/// `^\s{0,3}(?:[-*+]|[0-9]{1,9}[.)])\s+\S`.
fn mdBulletMatch(line: []const u8) bool {
    var i: usize = 0;
    var n: usize = 0;
    while (n < 4) : (n += 1) i += spaceAt(line, i) orelse break;
    if (n > 3 or i >= line.len) return false;
    if (std.mem.indexOfScalar(u8, "-*+", line[i]) != null) {
        i += 1;
    } else {
        var d: usize = 0;
        while (i + d < line.len and isDigit(line[i + d])) d += 1;
        if (d < 1 or d > 9 or i + d >= line.len or (line[i + d] != '.' and line[i + d] != ')')) return false;
        i += d + 1;
    }
    return spacesThenText(line, i);
}

/// `\[[^\]\n]+\]\([^)\n]+\)` anywhere.
/// `\[[^\]\n]+\]\([^)\n]+\)` anywhere in `line`.
///
/// Rework 2, ruling T2 (F11): linear. Every `[` before the `]` or line end
/// `j` that a `[` at `i` reaches reaches the same `j`, so fails as `i` did;
/// and when no `)` follows `](` before a line end `k`, every `[` before `k`
/// fails. The search resumes after the stretch it has ruled out, where it
/// tried every `[` again (64 KiB of `[` took 0.65 s).
fn linkSearch(line: []const u8) bool {
    var i: usize = 0;
    while (i < line.len) {
        if (line[i] != '[') {
            i += 1;
            continue;
        }
        var j = i + 1;
        while (j < line.len and line[j] != ']' and line[j] != '\n') j += 1;
        if (j == i + 1 or j + 1 >= line.len or line[j] != ']' or line[j + 1] != '(') {
            i = j;
            continue;
        }
        var k = j + 2;
        while (k < line.len and line[k] != ')' and line[k] != '\n') k += 1;
        if (k > j + 2 and k < line.len and line[k] == ')') {
            if (std.debug.runtime_safety and line.len <= 4096) std.debug.assert(linkSearchSlow(line));
            return true;
        }
        i = if (k < line.len and line[k] == ')') j else k;
    }
    // The slow definition is quadratic: Debug compares lines up to 4 KiB.
    if (std.debug.runtime_safety and line.len <= 4096) std.debug.assert(!linkSearchSlow(line));
    return false;
}

/// The definition, trying every `[` (Debug's cross-check of `linkSearch`).
fn linkSearchSlow(line: []const u8) bool {
    for (line, 0..) |c, i| {
        if (c != '[') continue;
        var j = i + 1;
        while (j < line.len and line[j] != ']' and line[j] != '\n') j += 1;
        if (j == i + 1 or j + 1 >= line.len or line[j] != ']' or line[j + 1] != '(') continue;
        var k = j + 2;
        while (k < line.len and line[k] != ')' and line[k] != '\n') k += 1;
        if (k > j + 2 and k < line.len and line[k] == ')') return true;
    }
    return false;
}

fn isPipeRow(s: []const u8) bool {
    return s.len >= 2 and s[0] == '|' and s[s.len - 1] == '|';
}

fn markdownSyntax(allocator: std.mem.Allocator, lines: []chunker.Line) Error!struct { headings: usize, fences: usize, syntax: usize } {
    const structure = try chunker_md.structureOfLines(allocator, lines);
    const marks = try allocator.alloc(bool, lines.len);
    @memset(marks, false);
    for (structure.headings) |heading| marks[heading.line] = true;
    for (structure.fences) |fence| {
        marks[fence.start] = true;
        if (fence.end - 1 > fence.start) marks[fence.end - 1] = true;
    }
    var syntax: usize = 0;
    for (lines, 0..) |line, k| {
        const s = strip(line.bytes);
        if (s.len == 0) continue;
        if (marks[k] or mdBulletMatch(line.bytes) or linkSearch(line.bytes) or isPipeRow(s)) syntax += 1;
    }
    return .{ .headings = structure.headings.len, .fences = structure.fences.len, .syntax = syntax };
}

const CODE_STARTS = [_][]const u8{
    "def ",    "class ",   "import ",   "from ",     "#include", "#define", "package ", "func ",   "fn ",      "pub ",
    "const ",  "let ",     "var ",      "function ", "function(", "public ", "private ", "static ", "struct ", "enum ",
    "using ",  "namespace ", "export ", "return ",   "return;",  "echo ",   "elif ",    "else:",   "else {",   "} else",
    "//",      "/*",       "*/",        "<?php",     "@",
};
const CODE_ENDS = [_][]const u8{ ";", "{", "}", "};", "):", ") {", "=>", "\\" };
const CODE_HAS = [_][]const u8{ " = ", "==", "!=", "&&", "||", "=>", "->", "::", "();", "()" };

fn codeLike(line: []const u8) bool {
    const s = strip(line);
    if (startsWithAny(s, &CODE_STARTS)) return true;
    for (CODE_ENDS) |end| if (std.mem.endsWith(u8, s, end)) return true;
    for (CODE_HAS) |has| if (std.mem.indexOf(u8, s, has) != null) return true;
    return false;
}

fn sourceTest(nonblank: []const []const u8) bool {
    if (nonblank.len < 3) return false;
    var code: usize = 0;
    for (nonblank) |line| if (codeLike(line)) {
        code += 1;
    };
    return code * 2 >= nonblank.len;
}

/// `[A-Za-z_][A-Za-z0-9_.\-]*` at `i`: its end, or null.
fn identAt(s: []const u8, i: usize) ?usize {
    if (i >= s.len or !(isAsciiLetter(s[i]) or s[i] == '_')) return null;
    var j = i + 1;
    while (j < s.len and (isAsciiLetter(s[j]) or isDigit(s[j]) or s[j] == '_' or s[j] == '.' or s[j] == '-')) j += 1;
    return j;
}

/// `IDENT\s*[:=](?:\s|$)` at `i`: the identifier's end, or null.
fn keyAt(line: []const u8, i: usize) ?usize {
    const e = identAt(line, i) orelse return null;
    var j = skipSpaces(line, e);
    if (j >= line.len or (line[j] != ':' and line[j] != '=')) return null;
    j += 1;
    if (j == line.len or spaceAt(line, j) != null) return e;
    return null;
}

/// `^\s*(?:- )?` then `rest` at the position.
fn withDash(line: []const u8, comptime rest: fn ([]const u8, usize) bool) bool {
    const i = skipSpaces(line, 0);
    if (std.mem.startsWith(u8, line[i..], "- ") and rest(line, i + 2)) return true;
    return rest(line, i);
}

fn kvRest(line: []const u8, i: usize) bool {
    return keyAt(line, i) != null;
}

fn bareKeyRest(line: []const u8, i: usize) bool {
    const e = identAt(line, i) orelse return false;
    if (e >= line.len or line[e] != ':') return false;
    return skipSpaces(line, e + 1) == line.len;
}

/// `^\[[^\]]+\]\s*$`.
fn sectionMatch(line: []const u8) bool {
    if (line.len < 3 or line[0] != '[') return false;
    const close = std.mem.indexOfScalarPos(u8, line, 1, ']') orelse return false;
    if (close < 2) return false;
    return skipSpaces(line, close + 1) == line.len;
}

/// `^\s*IDENT\s*=\s*\S`.
fn assignMatch(line: []const u8) bool {
    const i = skipSpaces(line, 0);
    const e = identAt(line, i) orelse return false;
    const j = skipSpaces(line, e);
    if (j >= line.len or line[j] != '=') return false;
    return skipSpaces(line, j + 1) < line.len;
}

/// `^\s*[#;]`.
fn commentMatch(line: []const u8) bool {
    const i = skipSpaces(line, 0);
    return i < line.len and (line[i] == '#' or line[i] == ';');
}

fn keyValueTest(allocator: std.mem.Allocator, nonblank: []const []const u8) Error!bool {
    var lines = std.ArrayList([]const u8).empty;
    defer lines.deinit(allocator);
    for (nonblank) |line| if (!commentMatch(line)) try lines.append(allocator, line);
    const items = lines.items;
    if (items.len < 3) return false;
    var kv: usize = 0;
    for (items) |line| if (withDash(line, kvRest) or sectionMatch(line)) {
        kv += 1;
    };
    if (kv * 5 < items.len * 4) return false;
    for (items, 0..) |line, k| {
        if (sectionMatch(line) or assignMatch(line)) return true;
        if (withDash(line, bareKeyRest) and k + 1 < items.len and firstIsSpace(items[k + 1])) return true;
    }
    return false;
}

fn keyValueKeys(allocator: std.mem.Allocator, lines: []const chunker.Line) Error![]const []const u8 {
    var keys = Keys{ .limit = headings_cap };
    for (lines) |item| {
        const line = item.bytes;
        if (isBlank(line) or commentMatch(line) or firstIsSpace(line)) continue;
        var name: []const u8 = undefined;
        if (sectionMatch(line)) {
            const s = strip(line);
            name = strip(s[1 .. s.len - 1]);
        } else {
            const e = keyAt(line, 0) orelse continue;
            name = line[0..e];
        }
        try keys.add(allocator, name);
    }
    for (keys.list.items) |*key| key.* = cap(key.*, title_cap);
    return keys.list.items;
}

const SENTENCE_END = [_][]const u8{ ".", "!", "?", "\u{2026}", "\u{3002}", "\u{0964}", "\u{061f}" };

fn hasLetterOrNumber(line: []const u8) bool {
    var i: usize = 0;
    while (i < line.len) {
        const at = cpAt(line, i);
        if (isLetterOrNumber(at.cp)) return true;
        i += at.width;
    }
    return false;
}

fn listItem(line: []const u8) bool {
    if (!hasLetterOrNumber(line)) return false;
    if (bulletMatch(line)) return true;
    const s = strip(line);
    if (codepointCount(s) > 60) return false;
    for (SENTENCE_END) |end| if (std.mem.endsWith(u8, s, end)) return false;
    return true;
}

fn listTest(nonblank: []const []const u8) bool {
    if (nonblank.len < 2) return false;
    var items: usize = 0;
    for (nonblank) |line| if (listItem(line)) {
        items += 1;
    };
    return items * 10 >= nonblank.len * 7;
}

fn letterShareThird(lines: []const chunker.Line) bool {
    var letters: usize = 0;
    var other: usize = 0;
    for (lines) |line| {
        var i: usize = 0;
        while (i < line.bytes.len) {
            const at = cpAt(line.bytes, i);
            i += at.width;
            if (isSpace(at.cp)) continue;
            if (isLetter(at.cp) or isMark(at.cp)) letters += 1 else other += 1;
        }
    }
    return letters * 3 >= letters + other and letters > 0;
}

// ------------------------------------------------------------ the decision ---

pub const Decided = struct {
    kind: Kind,
    /// The rule that decided (`K6 table (comma)`, ...), for evidence.
    rule: []const u8,
    text: []const u8,
    lines: []chunker.Line,
    /// `lines` split the whole of `text` (the head was not cut).
    lines_are_text: bool = false,
    table: ?Table = null,
    keys: []const []const u8 = &.{},
};

/// The kind of the file by the decision list K1-K15 (the first rule that holds).
pub fn decide(allocator: std.mem.Allocator, path: []const u8, data: []const u8) Error!Decided {
    return decideWith(allocator, path, data, null);
}

fn decideWith(allocator: std.mem.Allocator, path: []const u8, data: []const u8, body_lines: ?[]chunker.Line) Error!Decided {
    const head = try splitText(allocator, data, body_lines);
    var nonblank_list = std.ArrayList([]const u8).empty;
    for (head.lines) |line| if (!isBlank(line.bytes)) try nonblank_list.append(allocator, line.bytes);
    const nonblank = nonblank_list.items;
    var ext_buffer: [16]u8 = undefined;
    const ext = extension(&ext_buffer, path);
    var out = Decided{ .kind = .other_text, .rule = "", .text = head.text, .lines = head.lines, .lines_are_text = head.complete };
    if (nonblank.len == 0) {
        out.rule = "K1 empty";
        return out;
    }
    const opener = trimJsonSpace(head.head);
    if (opener.len > 0 and (opener[0] == '{' or opener[0] == '[')) {
        var keys = Keys{ .limit = headings_cap };
        if (try jsonScan(allocator, head.head, head.complete, &keys)) {
            out.kind = .structured;
            out.rule = "K2 JSON";
            out.keys = if (opener[0] == '{') keys.list.items else &.{};
            return out;
        }
    }
    if (nonblank.len >= 2) json_lines: {
        var first_keys: []const []const u8 = &.{};
        for (nonblank, 0..) |line, index| {
            const body = trimJsonSpace(line);
            if (body.len == 0 or (body[0] != '{' and body[0] != '[')) break :json_lines;
            var keys = Keys{ .limit = headings_cap };
            if (!try jsonScan(allocator, body, true, &keys)) break :json_lines;
            if (index == 0 and body[0] == '{') first_keys = keys.list.items;
        }
        out.kind = .structured;
        out.rule = "K3 JSON lines";
        out.keys = first_keys;
        return out;
    }
    if (isHtml(head.head)) {
        out.kind = .source;
        out.rule = "K4 HTML";
        return out;
    }
    if (std.mem.startsWith(u8, markupStart(head.head), "<")) {
        var children = Keys{ .limit = headings_cap };
        if (try xmlScan(allocator, head.head, head.complete, &children)) {
            for (children.list.items) |*child| child.* = cap(child.*, title_cap);
            out.kind = .structured;
            out.rule = "K5 XML";
            out.keys = children.list.items;
            return out;
        }
    }
    if (try tableTest(allocator, head.head, nonblank, head.complete, ext)) |found| {
        out.kind = .table;
        out.rule = switch (found[0]) {
            .tab => "K6 table (tab)",
            .comma => "K6 table (comma)",
            .semicolon => "K6 table (semicolon)",
            .pipe => "K6 table (pipe)",
        };
        out.table = try tableInfo(allocator, found[0], &found[1]);
        out.keys = try headerNames(allocator, &found[1]);
        return out;
    }
    if (logTest(nonblank)) {
        out.kind = .log;
        out.rule = "K7 log";
        return out;
    }
    if (inList(&MARKDOWN_EXT, ext)) {
        out.kind = .markdown;
        out.rule = "K8 extension";
        return out;
    }
    if (inList(&STRUCTURED_EXT, ext)) {
        out.kind = .structured;
        out.rule = "K8 extension";
        out.keys = try keyValueKeys(allocator, head.lines);
        return out;
    }
    if (tableExtension(ext)) |delimiter| {
        out.kind = .table;
        out.rule = "K8 extension";
        if (try tableShape(allocator, delimiter, head.head, nonblank, head.complete)) |shape| {
            out.table = try tableInfo(allocator, delimiter, &shape);
            out.keys = try headerNames(allocator, &shape);
        }
        return out;
    }
    if (inList(&LOG_EXT, ext)) {
        out.kind = .log;
        out.rule = "K8 extension";
        return out;
    }
    if (inList(&SOURCE_EXT, ext) or inList(&SOURCE_NAMES, baseName(path))) {
        out.kind = .source;
        out.rule = "K8 extension";
        return out;
    }
    if (std.mem.startsWith(u8, nonblank[0], "#!")) {
        out.kind = .source;
        out.rule = "K9 shebang";
        return out;
    }
    const md = try markdownSyntax(allocator, head.lines);
    if ((md.headings > 0 or md.fences > 0) and md.syntax >= 2) {
        out.kind = .markdown;
        out.rule = "K10 Markdown syntax";
        return out;
    }
    if (sourceTest(nonblank)) {
        out.kind = .source;
        out.rule = "K11 code lines";
        return out;
    }
    if (try keyValueTest(allocator, nonblank)) {
        out.kind = .structured;
        out.rule = "K12 key-value";
        out.keys = try keyValueKeys(allocator, head.lines);
        return out;
    }
    if (listTest(nonblank)) {
        out.kind = .list;
        out.rule = "K13 list";
        return out;
    }
    if (letterShareThird(head.lines)) {
        out.kind = .prose;
        out.rule = "K14 prose";
        return out;
    }
    out.rule = "K15 other";
    return out;
}

// ----------------------------------------------------------------- scripts ---

const Block = struct { first: u21, last: u21, script: []const u8 };

const SCRIPT_BLOCKS = [_]Block{
    .{ .first = 0x0000, .last = 0x024F, .script = "Latin" },      .{ .first = 0x0250, .last = 0x02AF, .script = "Latin" },
    .{ .first = 0x02B0, .last = 0x02FF, .script = "Latin" },      .{ .first = 0x0370, .last = 0x03FF, .script = "Greek" },
    .{ .first = 0x0400, .last = 0x052F, .script = "Cyrillic" },   .{ .first = 0x0530, .last = 0x058F, .script = "Armenian" },
    .{ .first = 0x0590, .last = 0x05FF, .script = "Hebrew" },     .{ .first = 0x0600, .last = 0x06FF, .script = "Arabic" },
    .{ .first = 0x0700, .last = 0x074F, .script = "Syriac" },     .{ .first = 0x0750, .last = 0x077F, .script = "Arabic" },
    .{ .first = 0x0780, .last = 0x07BF, .script = "Thaana" },     .{ .first = 0x08A0, .last = 0x08FF, .script = "Arabic" },
    .{ .first = 0x0900, .last = 0x097F, .script = "Devanagari" }, .{ .first = 0x0980, .last = 0x09FF, .script = "Bengali" },
    .{ .first = 0x0A00, .last = 0x0A7F, .script = "Gurmukhi" },   .{ .first = 0x0A80, .last = 0x0AFF, .script = "Gujarati" },
    .{ .first = 0x0B00, .last = 0x0B7F, .script = "Oriya" },      .{ .first = 0x0B80, .last = 0x0BFF, .script = "Tamil" },
    .{ .first = 0x0C00, .last = 0x0C7F, .script = "Telugu" },     .{ .first = 0x0C80, .last = 0x0CFF, .script = "Kannada" },
    .{ .first = 0x0D00, .last = 0x0D7F, .script = "Malayalam" },  .{ .first = 0x0D80, .last = 0x0DFF, .script = "Sinhala" },
    .{ .first = 0x0E00, .last = 0x0E7F, .script = "Thai" },       .{ .first = 0x0E80, .last = 0x0EFF, .script = "Lao" },
    .{ .first = 0x0F00, .last = 0x0FFF, .script = "Tibetan" },    .{ .first = 0x1000, .last = 0x109F, .script = "Myanmar" },
    .{ .first = 0x10A0, .last = 0x10FF, .script = "Georgian" },   .{ .first = 0x1100, .last = 0x11FF, .script = "Hangul" },
    .{ .first = 0x1200, .last = 0x139F, .script = "Ethiopic" },   .{ .first = 0x13A0, .last = 0x13FF, .script = "Cherokee" },
    .{ .first = 0x1780, .last = 0x17FF, .script = "Khmer" },      .{ .first = 0x1800, .last = 0x18AF, .script = "Mongolian" },
    .{ .first = 0x1C80, .last = 0x1C8F, .script = "Cyrillic" },   .{ .first = 0x1C90, .last = 0x1CBF, .script = "Georgian" },
    .{ .first = 0x1D00, .last = 0x1DBF, .script = "Latin" },      .{ .first = 0x1E00, .last = 0x1EFF, .script = "Latin" },
    .{ .first = 0x1F00, .last = 0x1FFF, .script = "Greek" },      .{ .first = 0x2C60, .last = 0x2C7F, .script = "Latin" },
    .{ .first = 0x2D00, .last = 0x2D2F, .script = "Georgian" },   .{ .first = 0x2D80, .last = 0x2DDF, .script = "Ethiopic" },
    .{ .first = 0x2DE0, .last = 0x2DFF, .script = "Cyrillic" },   .{ .first = 0x2E80, .last = 0x2FDF, .script = "Han" },
    .{ .first = 0x3005, .last = 0x3007, .script = "Han" },        .{ .first = 0x3040, .last = 0x309F, .script = "Hiragana" },
    .{ .first = 0x30A0, .last = 0x30FF, .script = "Katakana" },   .{ .first = 0x3100, .last = 0x312F, .script = "Bopomofo" },
    .{ .first = 0x3130, .last = 0x318F, .script = "Hangul" },     .{ .first = 0x31A0, .last = 0x31BF, .script = "Bopomofo" },
    .{ .first = 0x31F0, .last = 0x31FF, .script = "Katakana" },   .{ .first = 0x3400, .last = 0x4DBF, .script = "Han" },
    .{ .first = 0x4E00, .last = 0x9FFF, .script = "Han" },        .{ .first = 0xA000, .last = 0xA4CF, .script = "Yi" },
    .{ .first = 0xA640, .last = 0xA69F, .script = "Cyrillic" },   .{ .first = 0xA720, .last = 0xA7FF, .script = "Latin" },
    .{ .first = 0xA8E0, .last = 0xA8FF, .script = "Devanagari" }, .{ .first = 0xA960, .last = 0xA97F, .script = "Hangul" },
    .{ .first = 0xAB30, .last = 0xAB6F, .script = "Latin" },      .{ .first = 0xAC00, .last = 0xD7AF, .script = "Hangul" },
    .{ .first = 0xD7B0, .last = 0xD7FF, .script = "Hangul" },     .{ .first = 0xF900, .last = 0xFAFF, .script = "Han" },
    .{ .first = 0xFB00, .last = 0xFB06, .script = "Latin" },      .{ .first = 0xFB1D, .last = 0xFB4F, .script = "Hebrew" },
    .{ .first = 0xFB50, .last = 0xFDFF, .script = "Arabic" },     .{ .first = 0xFE70, .last = 0xFEFF, .script = "Arabic" },
    .{ .first = 0xFF21, .last = 0xFF5A, .script = "Latin" },      .{ .first = 0xFF66, .last = 0xFF9F, .script = "Katakana" },
    .{ .first = 0xFFA0, .last = 0xFFDC, .script = "Hangul" },     .{ .first = 0x11FC0, .last = 0x11FFF, .script = "Tamil" },
    .{ .first = 0x20000, .last = 0x3134F, .script = "Han" },
};

const GENERIC_MARK_BLOCKS = [_][2]u21{ .{ 0x0300, 0x036F }, .{ 0x1AB0, 0x1AFF }, .{ 0x1DC0, 0x1DFF }, .{ 0x20D0, 0x20FF }, .{ 0xFE20, 0xFE2F } };

pub fn scriptId(name: []const u8) u8 {
    for (script_names, 0..) |candidate, k| if (std.mem.eql(u8, candidate, name)) return @intCast(k);
    unreachable;
}

const block_ids = blk: {
    var ids: [SCRIPT_BLOCKS.len]u8 = undefined;
    @setEvalBranchQuota(100_000);
    for (SCRIPT_BLOCKS, 0..) |block, k| ids[k] = scriptId(block.script);
    break :blk ids;
};

const other_id = blk: {
    @setEvalBranchQuota(10_000);
    break :blk scriptId("Other");
};
const latin_id = blk: {
    @setEvalBranchQuota(10_000);
    break :blk scriptId("Latin");
};

fn scriptOf(cp: u21) u8 {
    var lo: usize = 0;
    var hi: usize = SCRIPT_BLOCKS.len;
    while (lo < hi) {
        const mid = lo + (hi - lo) / 2;
        if (SCRIPT_BLOCKS[mid].first <= cp) lo = mid + 1 else hi = mid;
    }
    if (lo == 0) return other_id;
    const block = SCRIPT_BLOCKS[lo - 1];
    return if (cp <= block.last) block_ids[lo - 1] else other_id;
}

/// A letter for `scripts`: L*, Mn, Mc, Nl or No, outside the generic combining-mark blocks.
fn countedLetter(cp: u21) bool {
    const number_not_digit = isLetterOrNumber(cp) and !isLetter(cp) and !inRanges(&tables.digit_ranges, cp);
    if (!(isLetter(cp) or isMark(cp) or number_not_digit)) return false;
    for (GENERIC_MARK_BLOCKS) |block| if (cp >= block[0] and cp <= block[1]) return false;
    return true;
}

fn scriptsOf(allocator: std.mem.Allocator, text: []const u8) Error![]const ScriptShare {
    var counts = [_]u64{0} ** script_names.len;
    // The answer for each code point of the last 128-code-point page met,
    // made on first use (`unknown`) and kept while the text stays in that page.
    const unknown: u8 = 0xFF;
    const not_counted: u8 = 0xFE;
    var page: u21 = 0;
    var page_ids = [_]u8{unknown} ** 128;
    var i: usize = 0;
    while (i < text.len) {
        const at = cpAt(text, i);
        i += at.width;
        if (at.cp < 128) {
            if (isAsciiLetter(@intCast(at.cp))) counts[latin_id] += 1;
            continue;
        }
        if (at.cp >> 7 != page) {
            page = at.cp >> 7;
            @memset(&page_ids, unknown);
        }
        const slot = &page_ids[at.cp & 127];
        if (slot.* == unknown) slot.* = if (countedLetter(at.cp)) scriptOf(at.cp) else not_counted;
        if (slot.* != not_counted) counts[slot.*] += 1;
    }
    return rankScripts(allocator, &counts);
}

fn rankScripts(allocator: std.mem.Allocator, counts: *const [script_names.len]u64) Error![]const ScriptShare {
    var total: u64 = 0;
    for (counts) |n| total += n;
    if (total == 0) return &.{};
    // Ranked by count descending, then name (`script_names` is in name order).
    var out = std.ArrayList(ScriptShare).empty;
    var taken = [_]bool{false} ** script_names.len;
    while (out.items.len < scripts_cap) {
        var best: ?usize = null;
        for (counts, 0..) |n, k| {
            if (n == 0 or taken[k]) continue;
            if (best == null or n > counts[best.?]) best = k;
        }
        const k = best orelse break;
        taken[k] = true;
        const percent = (200 * counts[k] + total) / (2 * total);
        try out.append(allocator, .{ .script = @intCast(k), .percent = @intCast(percent) });
    }
    // Rework 2, ruling T7: the shares never sum above 100. Each is rounded
    // half up, so the listed ones can sum to 101 (never more: three
    // roundings add at most 1.5); then the last listed share that was
    // rounded up is lowered by one.
    var sum: u32 = 0;
    for (out.items) |share| sum += share.percent;
    std.debug.assert(sum <= 101);
    if (sum > 100) {
        var k = out.items.len;
        while (k > 0) {
            k -= 1;
            const share = &out.items[k];
            if (100 * counts[share.script] < @as(u64, share.percent) * total) {
                share.percent -= 1;
                break;
            }
        }
    }
    return out.items;
}

// --------------------------------------------------------- dates, numbers ---

const MONTH_NAMES = [_]struct { []const u8, u8 }{
    .{ "january", 1 }, .{ "february", 2 }, .{ "march", 3 },     .{ "april", 4 },    .{ "may", 5 },      .{ "june", 6 },
    .{ "july", 7 },    .{ "august", 8 },   .{ "september", 9 }, .{ "october", 10 }, .{ "november", 11 }, .{ "december", 12 },
    .{ "jan", 1 },     .{ "feb", 2 },      .{ "mar", 3 },       .{ "apr", 4 },      .{ "jun", 6 },      .{ "jul", 7 },
    .{ "aug", 8 },     .{ "sep", 9 },      .{ "sept", 9 },      .{ "oct", 10 },     .{ "nov", 11 },     .{ "dec", 12 },
};

const CURRENCY_SIGNS = [_]u21{ 0xA3, '$', 0x20AC, 0xA5, 0x20B9, 0x20A9, 0x20BD, 0xA2, 0x20BA, 0x20AA, 0x20AB, 0x0E3F };
const CURRENCY_CODES = [_][]const u8{
    "GBP", "USD", "EUR", "INR", "JPY", "CHF", "CAD", "AUD", "NZD", "SEK", "NOK", "DKK", "PLN", "CZK",
    "LKR", "SGD", "MYR", "ZAR", "CNY", "HKD",
};
const DAYS = [_]u8{ 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 };

fn validDate(y: u32, m: u32, d: u32) bool {
    if (!(y >= 1000 and y <= 9999 and m >= 1 and m <= 12 and d >= 1)) return false;
    const leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0);
    const days: u32 = if (m == 2 and leap) 29 else DAYS[m - 1];
    return d <= days;
}

/// A date as stored (YYYYMMDD) that `dates` can hold.
pub fn validDateValue(date: u32) bool {
    return validDate(date / 10000, date / 100 % 100, date % 100);
}

/// A run of exactly `n` ASCII digits at `i` of code points; its value.
fn cpDigits(t: anytype, i: usize, n: usize) ?u32 {
    if (i + n > t.len) return null;
    var value: u32 = 0;
    for (t[i .. i + n]) |cp| {
        if (!cpDigit(cp)) return null;
        value = value * 10 + @as(u32, @intCast(cp - '0'));
    }
    return value;
}

fn cpIs(t: anytype, i: usize, cp: u21) bool {
    return i < t.len and t[i] == cp;
}

fn cpNotDigit(t: anytype, i: usize) bool {
    return i >= t.len or !cpDigit(t[i]);
}

fn cpNotIn(t: anytype, i: usize, set: []const u8) bool {
    if (i >= t.len) return true;
    if (t[i] >= 128) return true;
    return std.mem.indexOfScalar(u8, set, @intCast(t[i])) == null;
}

/// `[0-9]{1,2}` at `i` followed by `next` (the greedy-then-shorter regex choice): its end and value.
fn oneOrTwoDigits(t: anytype, i: usize) ?struct { end: usize, value: u32 } {
    if (i >= t.len or !cpDigit(t[i])) return null;
    if (i + 1 < t.len and cpDigit(t[i + 1])) return .{ .end = i + 2, .value = cpDigits(t, i, 2).? };
    return .{ .end = i + 1, .value = cpDigits(t, i, 1).? };
}

/// The lookbehind `(?<![0-9A-Za-z_/.\-])` at `i`.
fn dateStartOk(t: anytype, i: usize) bool {
    if (i == 0) return true;
    const c = t[i - 1];
    return !(isWordAscii(c) or c == '/' or c == '.' or c == '-');
}

fn wordStartOk(t: anytype, i: usize) bool {
    return i == 0 or !isWordAscii(t[i - 1]);
}

/// A month name (ASCII, any case) at `i` followed by a space: its number and end.
fn monthAt(t: anytype, i: usize) ?struct { end: usize, month: u8 } {
    var j = i;
    while (j < t.len and j - i <= 9 and t[j] < 128 and isAsciiLetter(@intCast(t[j]))) j += 1;
    if (j - i < 3 or j - i > 9 or !cpIs(t, j, ' ')) return null; // the names have 3 to 9 letters
    var lower: [9]u8 = undefined;
    for (t[i..j], 0..) |cp, k| lower[k] = std.ascii.toLower(@intCast(cp));
    for (MONTH_NAMES) |entry| if (std.mem.eql(u8, entry[0], lower[0 .. j - i])) return .{ .end = j, .month = entry[1] };
    return null;
}

/// `(?:st|nd|rd|th)?` at `i`, then `follow`: the end after the suffix, or null when neither fits.
fn ordinalThen(t: anytype, i: usize, follow: []const u8) ?usize {
    const suffixes = [_][]const u8{ "st", "nd", "rd", "th" };
    for (suffixes) |suffix| {
        if (i + 2 <= t.len and t[i] == suffix[0] and t[i + 1] == suffix[1] and cpsAre(t, i + 2, follow)) return i + 2;
    }
    if (cpsAre(t, i, follow)) return i;
    return null;
}

fn cpsAre(t: anytype, i: usize, ascii: []const u8) bool {
    if (i + ascii.len > t.len) return false;
    for (ascii, 0..) |c, k| if (t[i + k] != c) return false;
    return true;
}

const Found = struct { start: usize, end: usize, date: u32 };
const Span = struct { start: usize, end: usize };

fn foundLess(_: void, a: Found, b: Found) bool {
    if (a.start != b.start) return a.start < b.start;
    if (a.end != b.end) return a.end < b.end;
    return a.date < b.date;
}

const DatePattern = enum { iso, slash, dmy, mdy };

/// The pattern's match at `i`: its end and date (valid or not), or null.
fn dateAt(t: anytype, i: usize, pattern: DatePattern) ?struct { end: usize, y: u32, m: u32, d: u32 } {
    switch (pattern) {
        .iso, .slash => {
            const sep: u21 = if (pattern == .iso) '-' else '/';
            if (!dateStartOk(t, i)) return null;
            const y = cpDigits(t, i, 4) orelse return null;
            if (!cpIs(t, i + 4, sep)) return null;
            const m = cpDigits(t, i + 5, 2) orelse return null;
            if (!cpIs(t, i + 7, sep)) return null;
            const d = cpDigits(t, i + 8, 2) orelse return null;
            if (!cpNotDigit(t, i + 10)) return null;
            if (pattern == .slash and cpIs(t, i + 10, '/')) return null;
            return .{ .end = i + 10, .y = y, .m = m, .d = d };
        },
        .dmy => {
            if (!wordStartOk(t, i)) return null;
            const day = oneOrTwoDigits(t, i) orelse return null;
            // A third digit after two leaves neither choice a space or suffix.
            const after = ordinalThen(t, day.end, " ") orelse return null;
            const month = monthAt(t, after + 1) orelse return null;
            const y = cpDigits(t, month.end + 1, 4) orelse return null;
            if (!cpNotDigit(t, month.end + 5)) return null;
            return .{ .end = month.end + 5, .y = y, .m = month.month, .d = day.value };
        },
        .mdy => {
            if (!wordStartOk(t, i)) return null;
            const month = monthAt(t, i) orelse return null;
            const day = oneOrTwoDigits(t, month.end + 1) orelse return null;
            const after = ordinalThen(t, day.end, ", ") orelse return null;
            const y = cpDigits(t, after + 2, 4) orelse return null;
            if (!cpNotDigit(t, after + 6)) return null;
            return .{ .end = after + 6, .y = y, .m = month.month, .d = day.value };
        },
    }
}

/// The ambiguous shapes `a/b/yyyy|yy`, `a.b.yyyy`, `a-b-yyyy` at `i`.
fn ambiguousAt(t: anytype, i: usize, sep: u21) ?struct { end: usize, a: u32, b: u32 } {
    if (!dateStartOk(t, i)) return null;
    const a = oneOrTwoDigits(t, i) orelse return null;
    if (!cpIs(t, a.end, sep)) return null;
    const b = oneOrTwoDigits(t, a.end + 1) orelse return null;
    if (!cpIs(t, b.end, sep)) return null;
    const y = b.end + 1;
    const stop: []const u8 = switch (sep) {
        '/' => "0123456789/",
        '.' => "0123456789.",
        else => "0123456789-",
    };
    if (cpDigits(t, y, 4) != null and cpNotIn(t, y + 4, stop)) return .{ .end = y + 4, .a = a.value, .b = b.value };
    if (sep == '/' and cpDigits(t, y, 2) != null and cpNotIn(t, y + 2, stop)) return .{ .end = y + 2, .a = a.value, .b = b.value };
    return null;
}

fn monthInitial(c: u8) bool {
    return switch (c | 0x20) {
        'j', 'f', 'm', 'a', 's', 'o', 'n', 'd' => true,
        else => false,
    };
}

/// The first position from `i` where a date pattern can match: an ASCII
/// digit (every numeric shape starts with one), or for `mdy` an ASCII letter
/// that starts a word. `dateAt` and `ambiguousAt` answer null at every
/// position skipped, so the scan finds the same matches.
fn nextDateStart(t: anytype, from: usize, month_first: bool) usize {
    var i = from;
    if (month_first) {
        // A month name's first letter, any case: j f m a s o n d.
        while (i < t.len and !(t[i] < 128 and monthInitial(@intCast(t[i])) and wordStartOk(t, i))) i += 1;
    } else {
        while (i < t.len and !cpDigit(t[i])) i += 1;
    }
    return i;
}

const DateScan = struct { dates: []const u32, ambiguous: u64, spans: []const Span };

fn datesAndSpans(allocator: std.mem.Allocator, t: []const u21) Error!DateScan {
    var found = std.ArrayList(Found).empty;
    for ([_]DatePattern{ .iso, .slash, .dmy, .mdy }) |pattern| {
        var i: usize = 0;
        while (i < t.len) {
            if (dateAt(t, i, pattern)) |m| {
                if (validDate(m.y, m.m, m.d)) try found.append(allocator, .{ .start = i, .end = m.end, .date = m.y * 10000 + m.m * 100 + m.d });
                i = m.end;
            } else i = nextDateStart(t, i + 1, pattern == .mdy);
        }
    }
    std.mem.sort(Found, found.items, {}, foundLess);
    var dates = std.ArrayList(u32).empty;
    var spans = std.ArrayList(Span).empty;
    for (found.items) |item| {
        if (spans.items.len > 0 and item.start < spans.items[spans.items.len - 1].end) continue;
        try spans.append(allocator, .{ .start = item.start, .end = item.end });
        try dates.append(allocator, item.date);
    }
    var candidates = [3]std.ArrayList(AmbiguousCandidate){ .empty, .empty, .empty };
    for ([_]u21{ '/', '.', '-' }, 0..) |sep, k| {
        var i: usize = 0;
        while (i < t.len) {
            const m = ambiguousAt(t, i, sep) orelse {
                i = nextDateStart(t, i + 1, false);
                continue;
            };
            try candidates[k].append(allocator, .{ .start = i, .end = m.end, .a = m.a, .b = m.b });
            i = m.end;
        }
    }
    const ambiguous = try takeAmbiguous(allocator, &spans, &.{ candidates[0].items, candidates[1].items, candidates[2].items });
    return .{ .dates = dates.items, .ambiguous = ambiguous, .spans = spans.items };
}

const AmbiguousCandidate = struct { start: usize, end: usize, a: u32, b: u32 };

/// The ambiguous dates taken, appended to `spans` (which holds the dates'
/// spans, sorted and apart). A candidate is taken when it overlaps no span
/// taken before it: the dates, then the earlier separators' candidates.
///
/// Rework 2, ruling T2: the spans taken so far are kept sorted and apart
/// (`blocked`), and one separator's candidates come in order without
/// overlapping one another, so a pointer that only moves forward finds the
/// one span a candidate could overlap. Linear in the candidates and spans,
/// where testing every span was quadratic (F2); the same spans are taken.
fn takeAmbiguous(allocator: std.mem.Allocator, spans: *std.ArrayList(Span), lists: []const []const AmbiguousCandidate) Error!u64 {
    var blocked = std.ArrayList(Span).empty;
    defer blocked.deinit(allocator);
    try blocked.appendSlice(allocator, spans.items);
    var merged = std.ArrayList(Span).empty;
    defer merged.deinit(allocator);
    var ambiguous: u64 = 0;
    for (lists) |list| {
        const first_taken = spans.items.len;
        var j: usize = 0;
        for (list, 0..) |m, k| {
            std.debug.assert(k == 0 or list[k - 1].end <= m.start);
            if (!(m.a >= 1 and m.a <= 31 and m.b >= 1 and m.b <= 31 and (m.a <= 12 or m.b <= 12))) continue;
            while (j < blocked.items.len and blocked.items[j].end <= m.start) j += 1;
            if (j < blocked.items.len and blocked.items[j].start < m.end) continue;
            try spans.append(allocator, .{ .start = m.start, .end = m.end });
        }
        const taken = spans.items[first_taken..];
        ambiguous += taken.len;
        merged.clearRetainingCapacity();
        try merged.ensureTotalCapacity(allocator, blocked.items.len + taken.len);
        var a: usize = 0;
        var b: usize = 0;
        while (a < blocked.items.len or b < taken.len) {
            if (b == taken.len or (a < blocked.items.len and blocked.items[a].start < taken[b].start)) {
                merged.appendAssumeCapacity(blocked.items[a]);
                a += 1;
            } else {
                merged.appendAssumeCapacity(taken[b]);
                b += 1;
            }
        }
        std.mem.swap(std.ArrayList(Span), &blocked, &merged);
    }
    return ambiguous;
}

fn datesField(allocator: std.mem.Allocator, scan: DateScan) Error!Dates {
    var out = Dates{ .count = scan.dates.len, .ambiguous = scan.ambiguous };
    if (scan.dates.len == 0) return out;
    var months = std.ArrayList(u32).empty;
    out.earliest = scan.dates[0];
    out.latest = scan.dates[0];
    for (scan.dates) |date| {
        out.earliest = @min(out.earliest, date);
        out.latest = @max(out.latest, date);
        try months.append(allocator, (date / 10000) * 12 + (date / 100 % 100) - 1);
    }
    std.mem.sort(u32, months.items, {}, std.sort.asc(u32));
    var distinct: usize = 0;
    for (months.items) |month| {
        if (distinct > 0 and months.items[distinct - 1] == month) continue;
        months.items[distinct] = month;
        distinct += 1;
    }
    const more = distinct -| months_cap;
    out.months = months.items[more..distinct];
    out.months_more = more;
    return out;
}

/// `[0-9]{1,2}:[0-9]{2}(?::[0-9]{2})?` with `(?<![0-9])` and `(?![0-9])` at `i`: its end.
fn timeAt(t: anytype, i: usize) ?usize {
    if (i > 0 and cpDigit(t[i - 1])) return null;
    const hour = oneOrTwoDigits(t, i) orelse return null;
    if (!cpIs(t, hour.end, ':') or cpDigits(t, hour.end + 1, 2) == null) return null;
    const minutes_end = hour.end + 3;
    if (cpIs(t, minutes_end, ':') and cpDigits(t, minutes_end + 1, 2) != null and cpNotDigit(t, minutes_end + 3)) return minutes_end + 3;
    if (cpNotDigit(t, minutes_end)) return minutes_end;
    return null;
}

/// `_NUMBER_RUN` at `i`: its end, or null.
fn numberRunAt(t: anytype, i: usize) ?usize {
    if (i >= t.len or !cpDigit(t[i])) return null;
    if (i > 0 and isWordAscii(t[i - 1])) return null;
    if (i > 1 and cpDigit(t[i - 2]) and (t[i - 1] == '.' or t[i - 1] == ',')) return null;
    var j = i;
    while (j < t.len and cpDigit(t[j])) j += 1;
    var previous_group_end: ?usize = null;
    while (j + 1 < t.len and (t[j] == '.' or t[j] == ',') and cpDigit(t[j + 1])) {
        previous_group_end = j;
        j += 1;
        while (j < t.len and cpDigit(t[j])) j += 1;
    }
    if (j >= t.len or !isWordAscii(t[j])) return j;
    return previous_group_end;
}

fn isCurrencySign(cp: u21) bool {
    return std.mem.indexOfScalar(u21, &CURRENCY_SIGNS, cp) != null;
}

fn isCurrencyCode(t: anytype, i: usize) bool {
    if (i + 3 > t.len) return false;
    for (CURRENCY_CODES) |code| {
        if (t[i] == code[0] and t[i + 1] == code[1] and t[i + 2] == code[2]) return true;
    }
    return false;
}

fn numbersOf(allocator: std.mem.Allocator, t: []const u21, spans: []const Span) Error!Numbers {
    const masked = try allocator.dupe(u21, t);
    for (spans) |span| @memset(masked[span.start..span.end], ' ');
    const before_times = try allocator.dupe(u21, masked);
    var i: usize = 0;
    while (i < before_times.len) {
        if (timeAt(before_times, i)) |end| {
            @memset(masked[i..end], ' ');
            i = end;
        } else i = nextDateStart(before_times, i + 1, false); // a time starts with a digit
    }
    var out = Numbers{};
    i = 0;
    while (i < masked.len) {
        const end = numberRunAt(masked, i) orelse {
            i = nextDateStart(masked, i + 1, false); // a number run starts with a digit
            continue;
        };
        const start = i;
        i = end;
        const amount = (start >= 1 and isCurrencySign(masked[start - 1])) or
            (start >= 2 and isCurrencySign(masked[start - 2]) and masked[start - 1] == ' ') or
            (end < masked.len and isCurrencySign(masked[end])) or
            (end + 1 < masked.len and masked[end] == ' ' and isCurrencySign(masked[end + 1])) or
            (start >= 4 and masked[start - 1] == ' ' and isCurrencyCode(masked, start - 4) and
                (start < 5 or !isLetterOrNumber(masked[start - 5]))) or
            (end + 4 <= masked.len and masked[end] == ' ' and isCurrencyCode(masked, end + 1) and
                (end + 4 >= masked.len or !isLetterOrNumber(masked[end + 4])));
        if (amount) out.amounts += 1 else out.plain += 1;
    }
    return out;
}

// ------------------------------------------------- the body, in one pass ---
//
// S6-T28 rework, ruling Q2. `datesAndSpans`, `numbersOf` and `scriptsOf`
// above, with `source.lineStarts` and `decode`, each read the whole text;
// they stay as the definition (and, in builds with runtime safety, the
// check of what follows). `scanBody` reads the text once, as bytes: the
// script counts, the line count and the start of every run of ASCII digits.
// The date and number patterns are ASCII, so on valid UTF-8 a pattern holds
// at a byte exactly where it holds at that code point (a byte of a
// non-ASCII code point is never an ASCII one), positions keep their order,
// and every match starts at the start of a digit run (the numeric shapes
// refuse a digit before them) or, for `mdy`, at the month word just before
// one; so `datesAt` and `numbersAt` try those places only, in order, each
// pattern from where its last match ended, and find what the full scans find.

const class_letter: u8 = 1;
const class_digit: u8 = 2;
const class_break: u8 = 4;

/// ASCII letters, digits, and the ASCII line breaks of `str.splitlines()`.
/// The whole text's records with the table's `c` fields, and of those the
/// separator rows, a code point at a time (rework 2, ruling T4): the
/// records `csvRecords(text, delimiter, true)` or `pipeRecords` over the
/// text's non-blank lines would make, counted without being made. Debug
/// builds compare it with those records (`checkAgainstDefinition`).
const TableRows = struct {
    delimiter: Delimiter,
    c: usize,
    with_c: u64 = 0,
    separators: u64 = 0,
    // csv
    quoted: bool = false,
    pending_quote: bool = false,
    at_start: bool = true,
    fields_in_record: usize = 0,
    field_has_text: bool = false,
    field_blank: bool = true,
    // pipe: the line so far
    nonspace: u2 = 0,
    first_is_pipe: bool = false,
    last_is_pipe: bool = false,
    last_unescaped_pipe: bool = false,
    pipes: usize = 0,
    prev_backslash: bool = false,
    seen_pipe: bool = false,
    cells_ok: bool = true,
    cell: CellState = .lead,
    line_cell: CellState = .lead,

    /// `^\s*:?-+:?\s*$` (`isSeparatorCell`), a code point at a time.
    const CellState = enum { lead, colon, dashes, end_colon, trail, fail };

    fn step(state: CellState, cp: u21, space: bool) CellState {
        if (space) return switch (state) {
            .lead => .lead,
            .dashes, .end_colon, .trail => .trail,
            .colon, .fail => .fail,
        };
        if (cp == ':') return switch (state) {
            .lead => .colon,
            .dashes => .end_colon,
            else => .fail,
        };
        if (cp == '-') return switch (state) {
            .lead, .colon, .dashes => .dashes,
            else => .fail,
        };
        return .fail;
    }

    fn accepts(state: CellState) bool {
        return state == .dashes or state == .end_colon or state == .trail;
    }

    fn feed(rows: *TableRows, cp: u21) void {
        if (rows.delimiter == .pipe) rows.feedPipe(cp) else rows.feedCsv(cp);
    }

    fn record(rows: *TableRows, n: usize, separator: bool) void {
        if (n != rows.c) return;
        rows.with_c += 1;
        if (separator) rows.separators += 1;
    }

    fn feedCsv(rows: *TableRows, cp: u21) void {
        if (rows.quoted) {
            if (rows.pending_quote) {
                rows.pending_quote = false;
                if (cp == '"') {
                    rows.field_has_text = true;
                    rows.field_blank = false;
                    return;
                }
                rows.quoted = false;
            } else {
                if (cp == '"') {
                    rows.pending_quote = true;
                    return;
                }
                if (rows.field_blank and !isSpace(cp)) rows.field_blank = false;
                rows.field_has_text = true;
                return;
            }
        }
        if (cp == '"' and rows.at_start) {
            rows.quoted = true;
            rows.at_start = false;
            return;
        }
        if (cp == rows.delimiter.byte()) {
            rows.fields_in_record += 1;
            rows.field_has_text = false;
            rows.field_blank = true;
            rows.at_start = true;
            return;
        }
        if (isLineBreakCp(cp)) {
            rows.fields_in_record += 1;
            // `dropIfBlank`: a record of one blank field is not kept.
            if (!(rows.fields_in_record == 1 and rows.field_blank)) rows.record(rows.fields_in_record, false);
            rows.fields_in_record = 0;
            rows.field_has_text = false;
            rows.field_blank = true;
            rows.at_start = true;
            return;
        }
        if (rows.field_blank and !isSpace(cp)) rows.field_blank = false;
        rows.field_has_text = true;
        rows.at_start = false;
    }

    fn feedPipe(rows: *TableRows, cp: u21) void {
        if (isLineBreakCp(cp)) return rows.endLine();
        const space = isSpace(cp);
        const unescaped_pipe = cp == '|' and !rows.prev_backslash;
        if (!space) {
            if (rows.nonspace == 0) rows.first_is_pipe = cp == '|';
            rows.nonspace +|= 1;
            rows.last_is_pipe = cp == '|';
            rows.last_unescaped_pipe = unescaped_pipe;
        }
        rows.line_cell = step(rows.line_cell, cp, space);
        if (unescaped_pipe) {
            rows.pipes += 1;
            if (rows.seen_pipe) rows.cells_ok = rows.cells_ok and accepts(rows.cell);
            rows.seen_pipe = true;
            rows.cell = .lead;
        } else rows.cell = step(rows.cell, cp, space);
        rows.prev_backslash = cp == '\\';
    }

    /// A line of `pipeRecords`: `|a|b|` (stripped, two code points or more)
    /// splits at the pipes no backslash precedes, the first and last apart;
    /// another line is one field.
    fn endLine(rows: *TableRows) void {
        if (rows.nonspace > 0) {
            const pipe_row = rows.first_is_pipe and rows.last_is_pipe and rows.nonspace >= 2;
            if (pipe_row) {
                // The pipes counted include the first; the last only when unescaped.
                const n = rows.pipes - @intFromBool(rows.last_unescaped_pipe);
                rows.record(n, rows.last_unescaped_pipe and rows.cells_ok);
            } else rows.record(1, accepts(rows.line_cell));
        }
        rows.nonspace = 0;
        rows.first_is_pipe = false;
        rows.last_is_pipe = false;
        rows.last_unescaped_pipe = false;
        rows.pipes = 0;
        rows.prev_backslash = false;
        rows.seen_pipe = false;
        rows.cells_ok = true;
        rows.cell = .lead;
        rows.line_cell = .lead;
    }

    fn finish(rows: *TableRows) void {
        if (rows.delimiter == .pipe) return rows.endLine();
        if (rows.pending_quote) rows.quoted = false;
        if (rows.field_has_text or rows.fields_in_record > 0) {
            rows.fields_in_record += 1;
            if (!(rows.fields_in_record == 1 and rows.field_blank)) rows.record(rows.fields_in_record, false);
        }
    }
};

const ascii_class = blk: {
    var table = [_]u8{0} ** 128;
    for ('a'..'z' + 1) |c| table[c] = class_letter;
    for ('A'..'Z' + 1) |c| table[c] = class_letter;
    for ('0'..'9' + 1) |c| table[c] = class_digit;
    for ([_]u8{ 0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e }) |c| table[c] = class_break;
    break :blk table;
};

const BodyScan = struct { counts: [script_names.len]u64, lines: u64 };

/// One pass over valid UTF-8 `text`: `scriptsOf`'s counts, the number of
/// lines `source.lineStarts` gives, and (into `anchors`) every index where a
/// run of ASCII digits starts.
fn scanBody(allocator: std.mem.Allocator, text: []const u8, anchors: *std.ArrayList(usize)) Error!BodyScan {
    return scanBodyWith(false, undefined, allocator, text, anchors);
}

/// `scanBody`, feeding every code point to `rows` too when `counting`
/// (rework 2, ruling T4: the whole file's table rows in the same pass). A
/// CR LF reaches `rows` as its CR alone; a line break ends a line and a
/// record outside quotes either way, and inside quotes the LF changes
/// nothing (the field already holds the CR, and both are spaces).
fn scanBodyWith(comptime counting: bool, rows: *TableRows, allocator: std.mem.Allocator, text: []const u8, anchors: *std.ArrayList(usize)) Error!BodyScan {
    var out = BodyScan{ .counts = [_]u64{0} ** script_names.len, .lines = 0 };
    const unknown: u8 = 0xFF;
    const not_counted: u8 = 0xFE;
    var page: u21 = 0;
    var page_ids = [_]u8{unknown} ** 128;
    var latin: u64 = 0;
    var breaks: u64 = 0;
    var ends_with_break = false;
    var prev_digit = false;
    var i: usize = 0;
    while (i < text.len) {
        const c = text[i];
        if (c < 0x80) {
            if (counting) rows.feed(c);
            const class = ascii_class[c];
            if (class == 0) {
                prev_digit = false;
                ends_with_break = false;
                i += 1;
                continue;
            }
            if (class == class_letter) {
                latin += 1;
                prev_digit = false;
                ends_with_break = false;
            } else if (class == class_digit) {
                if (!prev_digit) try anchors.append(allocator, i);
                prev_digit = true;
                ends_with_break = false;
            } else {
                breaks += 1;
                ends_with_break = true;
                prev_digit = false;
                if (c == '\r' and i + 1 < text.len and text[i + 1] == '\n') i += 1;
            }
            i += 1;
            continue;
        }
        prev_digit = false;
        var cp: u21 = undefined;
        if (c < 0xE0) {
            cp = (@as(u21, c & 0x1F) << 6) | (text[i + 1] & 0x3F);
            i += 2;
        } else if (c < 0xF0) {
            cp = (@as(u21, c & 0x0F) << 12) | (@as(u21, text[i + 1] & 0x3F) << 6) | (text[i + 2] & 0x3F);
            i += 3;
        } else {
            cp = (@as(u21, c & 0x07) << 18) | (@as(u21, text[i + 1] & 0x3F) << 12) | (@as(u21, text[i + 2] & 0x3F) << 6) | (text[i + 3] & 0x3F);
            i += 4;
        }
        if (counting) rows.feed(cp);
        if (cp == 0x85 or cp == 0x2028 or cp == 0x2029) {
            breaks += 1;
            ends_with_break = true;
            continue;
        }
        ends_with_break = false;
        if (cp >> 7 != page) {
            page = cp >> 7;
            @memset(&page_ids, unknown);
        }
        const slot = &page_ids[cp & 127];
        if (slot.* == unknown) slot.* = if (countedLetter(cp)) scriptOf(cp) else not_counted;
        if (slot.* != not_counted) out.counts[slot.*] += 1;
    }
    if (counting) rows.finish();
    out.counts[latin_id] += latin;
    // A line starts at the text's start and after every break but a last one.
    out.lines = breaks + @intFromBool(text.len > 0 and !ends_with_break);
    return out;
}

/// The `mdy` start before the digit run at `p`: the month word that ends
/// one space before it (`monthAt` reads at most ten letters), or null.
fn monthWordBefore(t: []const u8, p: usize) ?usize {
    if (p < 4 or t[p - 1] != ' ') return null;
    var w = p - 1;
    while (w > 0 and p - 1 - w < 10 and isAsciiLetter(t[w - 1])) w -= 1;
    const length = p - 1 - w;
    if (length < 3 or length > 9) return null;
    return w;
}

/// `datesAndSpans` over bytes, trying only `anchors` (every digit-run start, ascending).
fn datesAt(allocator: std.mem.Allocator, t: []const u8, anchors: []const usize) Error!DateScan {
    var found = std.ArrayList(Found).empty;
    var candidates = [3]std.ArrayList(AmbiguousCandidate){ .empty, .empty, .empty };
    const seps = [3]u8{ '/', '.', '-' };
    // Where each pattern's next match may start (its last match's end).
    var next = [4]usize{ 0, 0, 0, 0 };
    var next_ambiguous = [3]usize{ 0, 0, 0 };
    for (anchors) |p| {
        inline for ([_]DatePattern{ .iso, .slash, .dmy }, 0..) |pattern, k| {
            if (p >= next[k]) if (dateAt(t, p, pattern)) |m| {
                if (validDate(m.y, m.m, m.d)) try found.append(allocator, .{ .start = p, .end = m.end, .date = m.y * 10000 + m.m * 100 + m.d });
                next[k] = m.end;
            };
        }
        if (monthWordBefore(t, p)) |w| if (w >= next[3]) if (dateAt(t, w, .mdy)) |m| {
            if (validDate(m.y, m.m, m.d)) try found.append(allocator, .{ .start = w, .end = m.end, .date = m.y * 10000 + m.m * 100 + m.d });
            next[3] = m.end;
        };
        for (seps, 0..) |sep, k| {
            if (p < next_ambiguous[k]) continue;
            const m = ambiguousAt(t, p, sep) orelse continue;
            try candidates[k].append(allocator, .{ .start = p, .end = m.end, .a = m.a, .b = m.b });
            next_ambiguous[k] = m.end;
        }
    }
    std.mem.sort(Found, found.items, {}, foundLess);
    var dates = std.ArrayList(u32).empty;
    var spans = std.ArrayList(Span).empty;
    for (found.items) |item| {
        if (spans.items.len > 0 and item.start < spans.items[spans.items.len - 1].end) continue;
        try spans.append(allocator, .{ .start = item.start, .end = item.end });
        try dates.append(allocator, item.date);
    }
    const ambiguous = try takeAmbiguous(allocator, &spans, &.{ candidates[0].items, candidates[1].items, candidates[2].items });
    return .{ .dates = dates.items, .ambiguous = ambiguous, .spans = spans.items };
}

/// The code point that ends just before byte `i` (> 0) of valid UTF-8.
fn cpBefore(t: []const u8, i: usize) u21 {
    var s = i - 1;
    while (s > 0 and (t[s] & 0xC0) == 0x80) s -= 1;
    return cpAt(t, s).cp;
}

/// `numbersOf` over bytes, trying only `anchors`. Every span is ASCII, so a
/// masked byte is a masked code point; masking never starts a digit run (a
/// date or a time refuses a digit after it).
fn numbersAt(allocator: std.mem.Allocator, t: []const u8, anchors: []const usize, spans: []const Span) Error!Numbers {
    var out = Numbers{};
    if (anchors.len == 0) return out;
    const masked = try allocator.dupe(u8, t);
    for (spans) |span| @memset(masked[span.start..span.end], ' ');
    var times = std.ArrayList(Span).empty;
    var next: usize = 0;
    for (anchors) |p| {
        if (p < next or !isDigit(masked[p])) continue;
        const end = timeAt(masked, p) orelse continue;
        try times.append(allocator, .{ .start = p, .end = end });
        next = end;
    }
    for (times.items) |span| @memset(masked[span.start..span.end], ' ');
    next = 0;
    for (anchors) |start| {
        if (start < next or !isDigit(masked[start])) continue;
        const end = numberRunAt(masked, start) orelse continue;
        next = end;
        const amount = (start >= 1 and isCurrencySign(cpBefore(masked, start))) or
            (start >= 2 and masked[start - 1] == ' ' and isCurrencySign(cpBefore(masked, start - 1))) or
            (end < masked.len and isCurrencySign(cpAt(masked, end).cp)) or
            (end + 1 < masked.len and masked[end] == ' ' and isCurrencySign(cpAt(masked, end + 1).cp)) or
            (start >= 4 and masked[start - 1] == ' ' and isCurrencyCode(masked, start - 4) and
                (start == 4 or !isLetterOrNumber(cpBefore(masked, start - 4)))) or
            (end + 4 <= masked.len and masked[end] == ' ' and isCurrencyCode(masked, end + 1) and
                (end + 4 >= masked.len or !isLetterOrNumber(cpAt(masked, end + 4).cp)));
        if (amount) out.amounts += 1 else out.plain += 1;
    }
    return out;
}

/// A cell that is a number run or holds a date (`table`'s header test).
fn numericLike(allocator: std.mem.Allocator, cell: []const u8) Error!bool {
    if (cell.len > 0 and numberRunAt(cell, 0) == cell.len) return true;
    var anchors = std.ArrayList(usize).empty;
    var prev_digit = false;
    for (cell, 0..) |c, k| {
        const digit = isDigit(c);
        if (digit and !prev_digit) try anchors.append(allocator, k);
        prev_digit = digit;
    }
    const scan = try datesAt(allocator, cell, anchors.items);
    const answer = scan.dates.len > 0 or scan.ambiguous > 0;
    if (std.debug.runtime_safety) {
        // The definition: the cell decoded, the full scans.
        const t = try decode(allocator, cell);
        const full = try datesAndSpans(allocator, t);
        std.debug.assert(answer == (full.dates.len > 0 or full.ambiguous > 0));
    }
    return answer;
}

// -------------------------------------------------------- title, headings ---

fn isMarkdownExt(path: []const u8) bool {
    var buffer: [16]u8 = undefined;
    return inList(&MARKDOWN_EXT, extension(&buffer, path));
}

/// `shared`, when given, is the chunker's `chunker_md.structure` of the file
/// (of its text without a BOM; rework ruling Q1).
fn titleAndHeadings(allocator: std.mem.Allocator, path: []const u8, decided: Decided, shared: ?*const chunker_md.Structure) Error!Named {
    return titleAndHeadingsWith(allocator, path, decided, shared, false);
}

const Named = struct { title: ?[]const u8, headings: []const []const u8 };

/// `definition`: the structure is always `chunker_md.structure` of the text
/// (Debug's cross-check, rework 2 ruling T6).
fn titleAndHeadingsWith(allocator: std.mem.Allocator, path: []const u8, decided: Decided, shared: ?*const chunker_md.Structure, definition: bool) Error!Named {
    const markdownish = isMarkdownExt(path) or decided.kind == .markdown;
    var heading_texts: []const []const u8 = &.{};
    var front_end: ?usize = null;
    if (markdownish) {
        // `decided.lines` are the text's lines when the head is the whole text
        // (and the text does not begin with a second BOM, which `structure`
        // would also drop): the same lines `structure` splits again.
        // Both are `structureOfLines(splitLines(text))` when the text does not
        // begin with a second BOM; so is the chunker's structure, then.
        const second_bom = std.mem.startsWith(u8, decided.text, "\xef\xbb\xbf");
        const whole = decided.lines_are_text and !second_bom;
        const structure = if (definition)
            try chunker_md.structure(allocator, decided.text)
        else if (shared != null and !second_bom)
            shared.?.*
        else if (whole)
            try chunker_md.structureOfLines(allocator, decided.lines)
        else
            try chunker_md.structure(allocator, decided.text);
        const texts = try allocator.alloc([]const u8, structure.headings.len);
        for (structure.headings, 0..) |heading, k| texts[k] = cap(heading.text, title_cap);
        heading_texts = texts;
        if (structure.front_matter) |front| front_end = front.end;
    }
    var title: ?[]const u8 = null;
    if (heading_texts.len > 0) {
        title = heading_texts[0];
    } else if (decided.kind == .prose or decided.kind == .markdown or decided.kind == .list or decided.kind == .other_text) {
        // Ruling P7; a Markdown file's front matter is skipped (ruling P11).
        const skip = if (front_end) |end| end + 1 else 0;
        if (skip < decided.lines.len) for (decided.lines[skip..]) |line| {
            const s = strip(line.bytes);
            if (s.len > 0) {
                title = cap(s, title_cap);
                break;
            }
        };
    }
    const headings: []const []const u8 = switch (decided.kind) {
        .markdown => heading_texts[0..@min(heading_texts.len, headings_cap)],
        .table => if (decided.table != null and decided.table.?.header) decided.keys else &.{},
        .structured => blk: {
            const n = @min(decided.keys.len, headings_cap);
            const out = try allocator.alloc([]const u8, n);
            for (0..n) |k| out[k] = cap(decided.keys[k], title_cap);
            break :blk out;
        },
        else => &.{},
    };
    return .{ .title = title, .headings = headings };
}

// ------------------------------------------------------------------ fields ---

/// The fields of the file alone. Every slice is from `allocator` (an arena
/// is expected) or `data`; `data` must be valid UTF-8 (an indexed file is).
pub fn fields(allocator: std.mem.Allocator, path: []const u8, data: []const u8) Error!Fields {
    return fieldsShared(allocator, path, data, null, null);
}

/// `fields`, taking what the chunker made of these same bytes (`kept`, from
/// `chunker.chunkForPathKeeping`) instead of making it again (rework ruling
/// Q1). The fields are `fields`'.
pub fn fieldsKept(allocator: std.mem.Allocator, path: []const u8, data: []const u8, kept: ?*const chunker.Kept) Error!Fields {
    const k = kept orelse return fields(allocator, path, data);
    const bom = std.mem.startsWith(u8, data, "\xef\xbb\xbf");
    // The lines of the text without its BOM: the Markdown chunker's always,
    // the line chunker's when there is no BOM.
    const body_lines: ?[]chunker.Line = if (k.structure) |st| st.lines else if (!bom) k.lines else null;
    const structure: ?*const chunker_md.Structure = if (k.structure) |*st| st else null;
    return fieldsShared(allocator, path, data, body_lines, structure);
}

fn fieldsShared(allocator: std.mem.Allocator, path: []const u8, data: []const u8, body_lines: ?[]chunker.Line, structure: ?*const chunker_md.Structure) Error!Fields {
    const decided = try decideWith(allocator, path, data, body_lines);
    const named = try titleAndHeadings(allocator, path, decided, structure);
    const text = decided.text;
    // A head that is the whole text was split, so checked; else check the rest.
    if (!decided.lines_are_text and !std.unicode.utf8ValidateSlice(text)) return error.InvalidUtf8;
    var anchors = std.ArrayList(usize).empty;
    // Rework 2, ruling T4: `table.rows` counts the whole file. A head that
    // is the whole text counted it already; else the body pass counts it.
    var table = decided.table;
    var rows: TableRows = undefined;
    const recount = table != null and !decided.lines_are_text;
    const body = if (recount) blk: {
        rows = .{ .delimiter = table.?.delimiter, .c = table.?.columns };
        break :blk try scanBodyWith(true, &rows, allocator, text, &anchors);
    } else try scanBody(allocator, text, &anchors);
    if (recount) table.?.rows = rowsOf(rows.with_c, rows.separators, table.?.header);
    const scan = try datesAt(allocator, text, anchors.items);
    const out = Fields{
        .kind = decided.kind,
        .bytes = data.len,
        .lines = body.lines,
        .scripts = try rankScripts(allocator, &body.counts),
        .title = named.title,
        .headings = named.headings,
        .dates = try datesField(allocator, scan),
        .numbers = try numbersAt(allocator, text, anchors.items, scan.spans),
        .table = table,
    };
    if (std.debug.runtime_safety) try checkAgainstDefinition(allocator, path, data, decided, out, body_lines, structure);
    return out;
}

/// The rows of c fields less the separator rows and the header (ruling T1:
/// neither is ever more than the rows; the subtraction cannot go below zero
/// in any build).
fn rowsOf(with_c: u64, separators: u64, header: bool) u64 {
    std.debug.assert(separators + @intFromBool(header) <= with_c);
    return with_c -| separators -| @intFromBool(header);
}

fn sameFields(a: Fields, b: Fields) bool {
    if (a.kind != b.kind or a.bytes != b.bytes or a.lines != b.lines) return false;
    if (a.scripts.len != b.scripts.len) return false;
    for (a.scripts, b.scripts) |x, y| if (x.script != y.script or x.percent != y.percent) return false;
    if ((a.title == null) != (b.title == null)) return false;
    if (a.title) |title| if (!std.mem.eql(u8, title, b.title.?)) return false;
    if (a.headings.len != b.headings.len) return false;
    for (a.headings, b.headings) |x, y| if (!std.mem.eql(u8, x, y)) return false;
    const d = a.dates;
    const e = b.dates;
    if (d.count != e.count or d.earliest != e.earliest or d.latest != e.latest or d.ambiguous != e.ambiguous or
        d.months_more != e.months_more or !std.mem.eql(u32, d.months, e.months)) return false;
    if (a.numbers.plain != b.numbers.plain or a.numbers.amounts != b.numbers.amounts) return false;
    if ((a.table == null) != (b.table == null)) return false;
    if (a.table) |t| if (!std.meta.eql(t, b.table.?)) return false;
    return true;
}

/// Builds with runtime safety: the fields again by the definition (each
/// stage on its own: the lines split here, the structure read here, the
/// text decoded, the full scans, the table's records made over the whole
/// text) must be the same, or the build stops. Rework 2, ruling T6: every
/// field of the record is compared. `kind` has no second, slower way: the
/// decision's own fast steps check themselves (`fieldCounts` against the
/// records, `linkSearch` against `linkSearchSlow`), and the kind is compared
/// with the Python reference's over the fixtures and random files
/// (`tests/test_profile_random.py`).
fn checkAgainstDefinition(allocator: std.mem.Allocator, path: []const u8, data: []const u8, decided: Decided, out: Fields, body_lines: ?[]chunker.Line, structure: ?*const chunker_md.Structure) Error!void {
    if (body_lines != null or structure != null) {
        std.debug.assert(sameFields(try fieldsShared(allocator, path, data, null, null), out));
        return;
    }
    std.debug.assert(out.kind == decided.kind and out.bytes == data.len);
    const t = try decode(allocator, decided.text);
    const scan = try datesAndSpans(allocator, t);
    var starts = std.ArrayList(u64).empty;
    source.lineStarts(allocator, data, &starts) catch return error.OutOfMemory;
    std.debug.assert(out.lines == starts.items.len - 1);
    const scripts = try scriptsOf(allocator, decided.text);
    std.debug.assert(scripts.len == out.scripts.len);
    for (scripts, out.scripts) |a, b| std.debug.assert(a.script == b.script and a.percent == b.percent);
    const dates = try datesField(allocator, scan);
    std.debug.assert(dates.count == out.dates.count and dates.earliest == out.dates.earliest and dates.latest == out.dates.latest and
        dates.ambiguous == out.dates.ambiguous and dates.months_more == out.dates.months_more and std.mem.eql(u32, dates.months, out.dates.months));
    const numbers = try numbersOf(allocator, t, scan.spans);
    std.debug.assert(numbers.plain == out.numbers.plain and numbers.amounts == out.numbers.amounts);
    // The title and headings with the structure read from the text by
    // `chunker_md.structure` (the definition), not from the lines in hand.
    const named = try titleAndHeadingsWith(allocator, path, decided, null, true);
    std.debug.assert((named.title == null) == (out.title == null));
    if (named.title) |title| std.debug.assert(std.mem.eql(u8, title, out.title.?));
    std.debug.assert(named.headings.len == out.headings.len);
    for (named.headings, out.headings) |a, b| std.debug.assert(std.mem.eql(u8, a, b));
    // The table: its shape from the head's records, its rows from the whole
    // text's records (made, not counted).
    std.debug.assert((decided.table == null) == (out.table == null));
    if (out.table) |table| {
        const head = try splitText(allocator, data, null);
        const nonblank = try nonblankLines(allocator, head.lines);
        const shape = (try tableShape(allocator, table.delimiter, head.head, nonblank, head.complete)).?;
        const from_head = try tableInfo(allocator, table.delimiter, &shape);
        std.debug.assert(from_head.delimiter == table.delimiter and from_head.columns == table.columns and from_head.header == table.header);
        const whole_lines = try chunker.splitLines(allocator, decided.text);
        const records = if (table.delimiter == .pipe)
            try pipeRecords(allocator, try nonblankLines(allocator, whole_lines))
        else
            try csvRecords(allocator, decided.text, table.delimiter.byte(), true);
        var with_c: u64 = 0;
        var separators: u64 = 0;
        for (0..records.count()) |r| if (records.len(r) == table.columns) {
            with_c += 1;
            if (table.delimiter == .pipe and isSeparatorRow(&records, r)) separators += 1;
        };
        std.debug.assert(table.rows == rowsOf(with_c, separators, table.header));
    }
}

fn nonblankLines(allocator: std.mem.Allocator, lines: []const chunker.Line) Error![]const []const u8 {
    var out = std.ArrayList([]const u8).empty;
    for (lines) |line| if (!isBlank(line.bytes)) try out.append(allocator, line.bytes);
    return out.items;
}

// -------------------------------------------------------------------- terms ---

/// A term of `terms` has at least two code points and a letter.
pub fn termKept(term: []const u8) bool {
    var n: usize = 0;
    var letter = false;
    var i: usize = 0;
    while (i < term.len) {
        const at = cpAt(term, i);
        i += at.width;
        n += 1;
        if (isLetter(at.cp)) letter = true;
    }
    return n >= 2 and letter;
}

/// BM25's inverse document frequency in f64 (the reference's `idf`).
pub fn idf(count: u64, df: u64) f64 {
    const c: f64 = @floatFromInt(count);
    const d: f64 = @floatFromInt(df);
    return @log(1.0 + (c - d + 0.5) / (d + 0.5));
}

pub const Scored = struct { term: []const u8, score: f64 };

/// Highest score first, ties by the term's bytes.
pub fn scoredBefore(_: void, a: Scored, b: Scored) bool {
    if (a.score != b.score) return a.score > b.score;
    return std.mem.order(u8, a.term, b.term) == .lt;
}

// --------------------------------------------------------------------- JSON ---

/// YYYY-MM-DD. The buffers hold any u32's digits, so no value fails (a
/// stored record's dates are checked when its section is opened).
pub fn writeDate(json: *std.json.Stringify, date: u32) !void {
    var buffer: [32]u8 = undefined;
    const text = try std.fmt.bufPrint(&buffer, "{d:0>4}-{d:0>2}-{d:0>2}", .{ date / 10000, date / 100 % 100, date % 100 });
    try json.write(text);
}

pub fn writeMonth(json: *std.json.Stringify, month: u32) !void {
    var buffer: [32]u8 = undefined;
    const text = try std.fmt.bufPrint(&buffer, "{d:0>4}-{d:0>2}", .{ month / 12, month % 12 + 1 });
    try json.write(text);
}

/// The fields from `kind` to `headings` (the record's order puts `terms` next).
pub fn writeHead(json: *std.json.Stringify, f: Fields) !void {
    try json.objectField("kind");
    try json.write(f.kind.name());
    try json.objectField("bytes");
    try json.write(f.bytes);
    try json.objectField("lines");
    try json.write(f.lines);
    try json.objectField("scripts");
    try json.beginArray();
    for (f.scripts) |share| {
        try json.beginObject();
        try json.objectField("script");
        try json.write(script_names[share.script]);
        try json.objectField("percent");
        try json.write(share.percent);
        try json.endObject();
    }
    try json.endArray();
    try json.objectField("title");
    try json.write(f.title);
    try json.objectField("headings");
    try json.write(f.headings);
}

/// `dates`, `numbers` and `table`.
pub fn writeTail(json: *std.json.Stringify, f: Fields) !void {
    try json.objectField("dates");
    try json.beginObject();
    try json.objectField("count");
    try json.write(f.dates.count);
    try json.objectField("earliest");
    if (f.dates.count > 0) try writeDate(json, f.dates.earliest) else try json.write(null);
    try json.objectField("latest");
    if (f.dates.count > 0) try writeDate(json, f.dates.latest) else try json.write(null);
    try json.objectField("ambiguous_dates");
    try json.write(f.dates.ambiguous);
    try json.objectField("months");
    try json.beginArray();
    for (f.dates.months) |month| try writeMonth(json, month);
    try json.endArray();
    try json.objectField("months_more");
    try json.write(f.dates.months_more);
    try json.endObject();
    try json.objectField("numbers");
    try json.beginObject();
    try json.objectField("plain");
    try json.write(f.numbers.plain);
    try json.objectField("amounts");
    try json.write(f.numbers.amounts);
    try json.endObject();
    try json.objectField("table");
    if (f.table) |table| {
        try json.beginObject();
        try json.objectField("delimiter");
        try json.write(table.delimiter.name());
        try json.objectField("columns");
        try json.write(table.columns);
        try json.objectField("rows");
        try json.write(table.rows);
        try json.objectField("header");
        try json.write(table.header);
        try json.endObject();
    } else try json.write(null);
}

pub const RecordExtras = struct {
    root_id: []const u8,
    path: []const u8,
    terms: []const []const u8,
    modified_ms: ?i64,
    content_hash: ?[]const u8,
    same_as: u64,
};

/// One `profile-v1` record, keys in the contract's order.
pub fn writeRecord(json: *std.json.Stringify, f: Fields, extras: RecordExtras) !void {
    try json.beginObject();
    try json.objectField("root_id");
    try json.write(extras.root_id);
    try json.objectField("path");
    try json.write(extras.path);
    try writeHead(json, f);
    try json.objectField("terms");
    try json.write(extras.terms);
    try writeTail(json, f);
    try json.objectField("modified_ms");
    try json.write(extras.modified_ms);
    try json.objectField("content_hash");
    try json.write(extras.content_hash);
    try json.objectField("same_as");
    try json.write(extras.same_as);
    try json.endObject();
}

// ------------------------------------------------------------------- tests ---

test "S6-T28 P3: the white-space fast paths give the chunker's answers" {
    const samples = [_][]const u8{
        "",            " \t\r\n",      "  word  ",       "\x1c\x1d\x1e\x1f ",       "\xc2\x85\xc2\xa0",       "\xe2\x80\xa8 \xe3\x80\x80",
        " \xe2\x80\x83x\xe2\x80\x83 ", "\xe0\xae\xa4\xe0\xae\xae", "\xff", " \xc3",  "\xed\xa0\x80", "x\xff", " \x0b\x0c tail \x0b",
    };
    for (samples) |s| {
        const slow: []const u8 = chunker.stripWhitespace(s) catch s;
        try std.testing.expectEqualStrings(slow, strip(s));
        try std.testing.expectEqual(slow.len == 0, isBlank(s));
    }
    for (0..0x3001) |n| {
        const cp: u21 = @intCast(n);
        try std.testing.expectEqual(chunker.isWhitespace(cp), isSpace(cp));
    }
}

test "S6-T28 P3: the field counts give the records' count, mode and share for every delimiter" {
    const texts = [_][]const u8{
        "a,b,c\n1,2,3\n4,5,6\n",
        "a,b\n\n  \n1,2\r\n3,4\r\n",
        "\"x, y\",b\n\"multi\nline\",c\n\"q\"\"q\",d\n",
        "\" \",\n\"\"\n ,\n",
        "one;two;three\nfour;five;six\nseven;eight",
        "t\tu\nv\tw\n\xc2\x85x\ty\xe2\x80\xa8z\tq",
        "plain prose, with a comma, or two.\nAnother line.\n",
        "| a | b |\n|---|---|\n| 1 | 2 \\| 3 |\nnot a row\n",
        "\"open quote, never closed\nstill, open",
        "",
    };
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    for (texts) |text| {
        for ([_]bool{ true, false }) |complete| {
            var nonblank = std.ArrayList([]const u8).empty;
            for (try chunker.splitLines(a, text)) |line| if (!isBlank(line.bytes)) try nonblank.append(a, line.bytes);
            for ([_]Delimiter{ .tab, .comma, .semicolon, .pipe }) |delimiter| {
                const counts = try fieldCounts(a, delimiter, text, nonblank.items, complete);
                const shape = try tableShape(a, delimiter, text, nonblank.items, complete);
                if (shape) |s| {
                    try std.testing.expectEqual(s.records.count(), counts.len);
                    for (counts, 0..) |n, r| try std.testing.expectEqual(s.records.len(r), n);
                    const mode = try modeOfCounts(a, counts);
                    try std.testing.expectEqual(s.c, mode.c);
                    try std.testing.expectEqual(s.with_c, mode.with_c);
                } else try std.testing.expectEqual(@as(usize, 0), counts.len);
            }
        }
    }
}

test "S6-T28 rework Q2: the byte scans give the full scans' dates, numbers, scripts and lines" {
    const texts = [_][]const u8{
        "On 2020-01-02 and 2020/03/04, 5 March 2021, March 5, 2021 and Sept 3rd, 2020; 2nd June 2019.",
        "1/2/2020 1.2.2020 1-2-2020 13/14/15 31/12/99 7/8/09/ 3.4.2021.5 2020-01-02-03 2020-13-40",
        "12:30 and 12:30:45 and 1:05pm, 123:45, 9:7, 23:59:5, 00:00:00:00",
        "\xc2\xa35 \xe2\x82\xac 10 10 EUR USD 7 $3.50 1,000.5x 1.5x 3.14 5$ 5 $ 6\xe0\xb8\xbf",
        "\xe0\xae\xa4\xe0\xae\xae\xe0\xae\xbf\xe0\xae\xb4\xe0\xaf\x8d 2024-05-06 \xe0\xaf\xa7\xe0\xaf\xa8 \xe2\x82\xb9 500 \xe2\x82\xb9500",
        "a\r\nb\rc\nd\xc2\x85e\xe2\x80\xa8f\xe2\x80\xa9g\x0b\x0c\x1c\x1d\x1e",
        "x2020-01-01 _May 5, 2020 Mayday 5, 2020 May  5, 2020 may 5, 2020 MAY 5TH, 2020 Sept 31, 2020",
        "Decembers 5, 2020 December 5, 2020 Feb 29, 2020 Feb 29, 2021 29 Feb 2021 31st Dec 1999x",
        "99 problems; 1.000.000 dots; 1,5 and 10,000,000 and 3a and a3 and 4_ and 5.6.7",
        "USD 5 and 5 USD and XUSD 5 and 5 USDX and ZAR 1 and 1 ZAR. GBP 2,000 \xc3\xa9USD 3",
        "\xef\xbb\xbf2020-01-01 at the start, a BOM inside: \xef\xbb\xbf3/4/2020",
        "", "\n", "\r\n", "abc", "7", "2020-01-02", "\n\n1\n\n",
        "line one\nline two 2021-12-31\n\nlast line without a break",
    };
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    for (texts) |text| {
        const t = try decode(a, text);
        const full = try datesAndSpans(a, t);
        var anchors = std.ArrayList(usize).empty;
        const body = try scanBody(a, text, &anchors);
        const scan = try datesAt(a, text, anchors.items);
        try std.testing.expectEqualSlices(u32, full.dates, scan.dates);
        try std.testing.expectEqual(full.ambiguous, scan.ambiguous);
        try std.testing.expectEqual(full.spans.len, scan.spans.len);
        const numbers = try numbersAt(a, text, anchors.items, scan.spans);
        const want = try numbersOf(a, t, full.spans);
        try std.testing.expectEqual(want.plain, numbers.plain);
        try std.testing.expectEqual(want.amounts, numbers.amounts);
        const scripts = try rankScripts(a, &body.counts);
        const want_scripts = try scriptsOf(a, text);
        try std.testing.expectEqual(want_scripts.len, scripts.len);
        for (want_scripts, scripts) |x, y| try std.testing.expect(x.script == y.script and x.percent == y.percent);
        // `lineStarts` reads the bytes before a BOM is taken off; here the text is the body.
        var starts = std.ArrayList(u64).empty;
        try source.lineStarts(a, text, &starts);
        if (!std.mem.startsWith(u8, text, "\xef\xbb\xbf")) try std.testing.expectEqual(@as(u64, starts.items.len - 1), body.lines);
        try std.testing.expectEqual(try numericLike(a, text), blk: {
            if (t.len > 0 and numberRunAt(t, 0) == t.len) break :blk true;
            break :blk full.dates.len > 0 or full.ambiguous > 0;
        });
    }
}

test "S6-T28 rework Q1: with what the chunker kept, the record and the chunks are the same" {
    var arena = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena.deinit();
    const a = arena.allocator();
    var long = std.ArrayList(u8).empty;
    for (0..3000) |k| try long.print(a, "# Part {d}\nOn 2020-01-{d:0>2}, line {d}, of a long file.\n", .{ k, k % 28 + 1, k });
    const texts = [_][]const u8{
        "# Title\n\nSome prose, 2021-03-04.\n\n## Next\n```\n# not a heading\n```\n",
        "---\ntitle: front\n---\nFirst line\nSecond, 5 May 2020\n",
        "\xef\xbb\xbf# With a BOM\ntext\n",
        "\xef\xbb\xbf\xef\xbb\xbf# Two BOMs\ntext\n",
        "Heading\n=======\n\nBody 12:30.\n",
        "a,b,c\n1,2,3\n4,5,6\n",
        "| a | b |\n|---|---|\n| 1 | 2 |\n",
        "",
        "\n\n",
        long.items,
    };
    const paths = [_][]const u8{ "notes/a.md", "notes/b.markdown", "notes/c.txt", "notes/d.csv", "notes/e" };
    for (texts) |text| for (paths) |path| {
        var kept = chunker.Kept{};
        const spans = try chunker.chunkForPathKeeping(a, path, text, chunker.default_max_chars, chunker.default_overlap_lines, &kept);
        const plain = try chunker.chunkForPath(a, path, text, chunker.default_max_chars, chunker.default_overlap_lines);
        try std.testing.expectEqual(plain.len, spans.len);
        for (plain, spans) |x, y| {
            try std.testing.expect(x.start_line == y.start_line and x.end_line == y.end_line and x.section_depth == y.section_depth and x.heading_line == y.heading_line);
            try std.testing.expectEqualStrings(x.text, y.text);
            try std.testing.expectEqualStrings(x.section_path, y.section_path);
        }
        try std.testing.expect(kept.lines != null or kept.structure != null);
        try std.testing.expect(sameFields(try fields(a, path, text), try fieldsKept(a, path, text, &kept)));
    };
}

test "S6-T48: a character cut off by the text's end is read as its one byte" {
    const at = cpAt("a\xC3", 1);
    try std.testing.expectEqual(@as(u21, 0xC3), at.cp);
    try std.testing.expectEqual(@as(usize, 1), at.width);
}
