//! S6-T28 Part 1: what `profile-v1` costs at engine speed, stored or computed (note 0007, section 5).
//!
//! Not engine code and not the rules of `profile_v1.py` (the Python prototype is the rule set and its outputs are
//! the evidence of what a record holds). This program does the same *work* per file as those rules, in one pass of
//! the shape an engine implementation would take, so the times below are the cost of that work:
//!   every byte decoded as UTF-8; every code point outside ASCII looked up as a letter (the analyser's tables) and,
//!   if it is one, in a script block table (binary search); every line split and tested for the kind rules (field
//!   counts for tab, comma, semicolon and pipe with a field-count histogram each, a log stamp at the start, an ATX
//!   heading or fence, a bullet, a key-value line, a code line, its length in code points, a sentence end); the
//!   unambiguous and ambiguous date shapes and the numbers and amounts by a byte scan; the first 12 headings kept;
//!   the kind decided from those counts in the order of the decision list.
//! Simplified against the Python rules (cheaper, said in the note): CSV quotes are not parsed, JSON and XML are
//! recognised by their first character only. Neither changes the cost of a Markdown corpus (the three 10k corpora
//! are Markdown only).
//!
//!     zig build-exe -OReleaseSmall --dep core -Mroot=profile_bench.zig -Mcore=../../../zig/src/core/core.zig \
//!         -femit-bin=<scratch>/profile_bench
//!     profile_bench bench FOLDER INDEX_DIR ROUNDS
//!
//! Measures, each ROUNDS times in turn (wall time inside the process on the `awake` clock; a measure whose `boot`
//! clock, which on macOS goes on through a sleep, ran more than 50 ms ahead of its `awake` clock is thrown out and
//! counted): see `names` below and the note.
const std = @import("std");
const core = @import("core");
const tables = core.unicode_tables;
const source = core.source;
const snapshot_open = core.snapshot_open;
const analyzer = core.analyzer_v2;
const postings = core.postings;

fn awake(io: std.Io) u64 {
    return @intCast(std.Io.Clock.awake.now(io).nanoseconds);
}

fn bootClock(io: std.Io) u64 {
    return @intCast(std.Io.Clock.boot.now(io).nanoseconds);
}

// ------------------------------------------------------------------ scripts ---

const script_names = [_][]const u8{
    "Latin",     "Greek",   "Cyrillic", "Armenian", "Hebrew",   "Arabic",   "Syriac",   "Thaana",   "Devanagari",
    "Bengali",   "Gurmukhi", "Gujarati", "Oriya",    "Tamil",    "Telugu",   "Kannada",  "Malayalam", "Sinhala",
    "Thai",      "Lao",     "Tibetan",  "Myanmar",  "Georgian", "Hangul",   "Ethiopic", "Cherokee", "Khmer",
    "Mongolian", "Han",     "Hiragana", "Katakana", "Bopomofo", "Yi",       "Other",
};
const other_script: u8 = script_names.len - 1;

fn S(comptime name: []const u8) u8 {
    @setEvalBranchQuota(100_000);
    for (script_names, 0..) |n, i| if (std.mem.eql(u8, n, name)) return @intCast(i);
    @compileError("no script " ++ name);
}

const Block = struct { lo: u21, hi: u21, s: u8 };
const blocks = [_]Block{
    .{ .lo = 0x0000, .hi = 0x02FF, .s = S("Latin") },      .{ .lo = 0x0370, .hi = 0x03FF, .s = S("Greek") },
    .{ .lo = 0x0400, .hi = 0x052F, .s = S("Cyrillic") },   .{ .lo = 0x0530, .hi = 0x058F, .s = S("Armenian") },
    .{ .lo = 0x0590, .hi = 0x05FF, .s = S("Hebrew") },     .{ .lo = 0x0600, .hi = 0x06FF, .s = S("Arabic") },
    .{ .lo = 0x0700, .hi = 0x074F, .s = S("Syriac") },     .{ .lo = 0x0750, .hi = 0x077F, .s = S("Arabic") },
    .{ .lo = 0x0780, .hi = 0x07BF, .s = S("Thaana") },     .{ .lo = 0x08A0, .hi = 0x08FF, .s = S("Arabic") },
    .{ .lo = 0x0900, .hi = 0x097F, .s = S("Devanagari") }, .{ .lo = 0x0980, .hi = 0x09FF, .s = S("Bengali") },
    .{ .lo = 0x0A00, .hi = 0x0A7F, .s = S("Gurmukhi") },   .{ .lo = 0x0A80, .hi = 0x0AFF, .s = S("Gujarati") },
    .{ .lo = 0x0B00, .hi = 0x0B7F, .s = S("Oriya") },      .{ .lo = 0x0B80, .hi = 0x0BFF, .s = S("Tamil") },
    .{ .lo = 0x0C00, .hi = 0x0C7F, .s = S("Telugu") },     .{ .lo = 0x0C80, .hi = 0x0CFF, .s = S("Kannada") },
    .{ .lo = 0x0D00, .hi = 0x0D7F, .s = S("Malayalam") },  .{ .lo = 0x0D80, .hi = 0x0DFF, .s = S("Sinhala") },
    .{ .lo = 0x0E00, .hi = 0x0E7F, .s = S("Thai") },       .{ .lo = 0x0E80, .hi = 0x0EFF, .s = S("Lao") },
    .{ .lo = 0x0F00, .hi = 0x0FFF, .s = S("Tibetan") },    .{ .lo = 0x1000, .hi = 0x109F, .s = S("Myanmar") },
    .{ .lo = 0x10A0, .hi = 0x10FF, .s = S("Georgian") },   .{ .lo = 0x1100, .hi = 0x11FF, .s = S("Hangul") },
    .{ .lo = 0x1200, .hi = 0x139F, .s = S("Ethiopic") },   .{ .lo = 0x13A0, .hi = 0x13FF, .s = S("Cherokee") },
    .{ .lo = 0x1780, .hi = 0x17FF, .s = S("Khmer") },      .{ .lo = 0x1800, .hi = 0x18AF, .s = S("Mongolian") },
    .{ .lo = 0x1C80, .hi = 0x1C8F, .s = S("Cyrillic") },   .{ .lo = 0x1C90, .hi = 0x1CBF, .s = S("Georgian") },
    .{ .lo = 0x1D00, .hi = 0x1DBF, .s = S("Latin") },      .{ .lo = 0x1E00, .hi = 0x1EFF, .s = S("Latin") },
    .{ .lo = 0x1F00, .hi = 0x1FFF, .s = S("Greek") },      .{ .lo = 0x2C60, .hi = 0x2C7F, .s = S("Latin") },
    .{ .lo = 0x2D00, .hi = 0x2D2F, .s = S("Georgian") },   .{ .lo = 0x2D80, .hi = 0x2DDF, .s = S("Ethiopic") },
    .{ .lo = 0x2DE0, .hi = 0x2DFF, .s = S("Cyrillic") },   .{ .lo = 0x2E80, .hi = 0x2FDF, .s = S("Han") },
    .{ .lo = 0x3005, .hi = 0x3007, .s = S("Han") },        .{ .lo = 0x3040, .hi = 0x309F, .s = S("Hiragana") },
    .{ .lo = 0x30A0, .hi = 0x30FF, .s = S("Katakana") },   .{ .lo = 0x3100, .hi = 0x312F, .s = S("Bopomofo") },
    .{ .lo = 0x3130, .hi = 0x318F, .s = S("Hangul") },     .{ .lo = 0x31A0, .hi = 0x31BF, .s = S("Bopomofo") },
    .{ .lo = 0x31F0, .hi = 0x31FF, .s = S("Katakana") },   .{ .lo = 0x3400, .hi = 0x4DBF, .s = S("Han") },
    .{ .lo = 0x4E00, .hi = 0x9FFF, .s = S("Han") },        .{ .lo = 0xA000, .hi = 0xA4CF, .s = S("Yi") },
    .{ .lo = 0xA640, .hi = 0xA69F, .s = S("Cyrillic") },   .{ .lo = 0xA720, .hi = 0xA7FF, .s = S("Latin") },
    .{ .lo = 0xA8E0, .hi = 0xA8FF, .s = S("Devanagari") }, .{ .lo = 0xA960, .hi = 0xA97F, .s = S("Hangul") },
    .{ .lo = 0xAB30, .hi = 0xAB6F, .s = S("Latin") },      .{ .lo = 0xAC00, .hi = 0xD7FF, .s = S("Hangul") },
    .{ .lo = 0xF900, .hi = 0xFAFF, .s = S("Han") },        .{ .lo = 0xFB00, .hi = 0xFB06, .s = S("Latin") },
    .{ .lo = 0xFB1D, .hi = 0xFB4F, .s = S("Hebrew") },     .{ .lo = 0xFB50, .hi = 0xFDFF, .s = S("Arabic") },
    .{ .lo = 0xFE70, .hi = 0xFEFF, .s = S("Arabic") },     .{ .lo = 0xFF21, .hi = 0xFF5A, .s = S("Latin") },
    .{ .lo = 0xFF66, .hi = 0xFF9F, .s = S("Katakana") },   .{ .lo = 0xFFA0, .hi = 0xFFDC, .s = S("Hangul") },
    .{ .lo = 0x11FC0, .hi = 0x11FFF, .s = S("Tamil") },    .{ .lo = 0x20000, .hi = 0x3134F, .s = S("Han") },
};

fn inRanges(ranges: []const tables.CodepointRange, cp: u21) bool {
    var lo: usize = 0;
    var hi: usize = ranges.len;
    while (lo < hi) {
        const mid = lo + (hi - lo) / 2;
        if (cp < ranges[mid].start) hi = mid else if (cp > ranges[mid].end) lo = mid + 1 else return true;
    }
    return false;
}

fn scriptOf(cp: u21) u8 {
    var lo: usize = 0;
    var hi: usize = blocks.len;
    while (lo < hi) {
        const mid = lo + (hi - lo) / 2;
        if (cp < blocks[mid].lo) hi = mid else if (cp > blocks[mid].hi) lo = mid + 1 else return blocks[mid].s;
    }
    return other_script;
}

fn genericMark(cp: u21) bool {
    return (cp >= 0x0300 and cp <= 0x036F) or (cp >= 0x1AB0 and cp <= 0x1AFF) or (cp >= 0x1DC0 and cp <= 0x1DFF) or
        (cp >= 0x20D0 and cp <= 0x20FF) or (cp >= 0xFE20 and cp <= 0xFE2F);
}

fn countedLetter(cp: u21) bool {
    if (genericMark(cp)) return false;
    if (inRanges(&tables.mark_ranges, cp)) return true;
    return inRanges(&tables.letter_digit_ranges, cp) and !inRanges(&tables.digit_ranges, cp);
}

// ------------------------------------------------------------------- fields ---

const Kind = enum(u8) { prose, markdown, table, structured, log, source, list, other_text };

const Histogram = struct {
    counts: [64]u32 = [_]u32{0} ** 64,
    fn add(h: *Histogram, field_count: usize) void {
        h.counts[@min(field_count, 63)] += 1;
    }
    fn mode(h: *const Histogram) struct { columns: u32, rows: u32 } {
        var best: u32 = 0;
        var columns: u32 = 0;
        for (h.counts, 0..) |c, i| if (c >= best and c > 0) {
            best = c;
            columns = @intCast(i);
        };
        return .{ .columns = columns, .rows = best };
    }
};

pub const Fields = struct {
    kind: Kind = .other_text,
    lines: u32 = 0,
    script_counts: [script_names.len]u32 = [_]u32{0} ** script_names.len,
    title: []const u8 = "",
    headings: [12][]const u8 = undefined,
    heading_count: u8 = 0,
    dates: u32 = 0,
    earliest: u32 = 0,
    latest: u32 = 0,
    ambiguous: u32 = 0,
    plain: u32 = 0,
    amounts: u32 = 0,
    table_delimiter: u8 = 0,
    table_columns: u32 = 0,
    table_rows: u32 = 0,
};

const level_words = [_][]const u8{ "TRACE", "DEBUG", "INFO", "NOTICE", "WARNING", "WARN", "ERROR", "ERR", "FATAL", "CRITICAL", "CRIT", "SEVERE" };
const month_words = [_][]const u8{ "january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december", "sept", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "oct", "nov", "dec" };
const month_numbers = [_]u8{ 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 9, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12 };

fn isDigit(b: u8) bool {
    return b >= '0' and b <= '9';
}

fn digitsAt(s: []const u8, i: usize, n: usize) bool {
    if (i + n > s.len) return false;
    for (s[i .. i + n]) |b| if (!isDigit(b)) return false;
    return true;
}

fn stampAt(line: []const u8) bool {
    var s = line;
    if (s.len > 0 and (s[0] == '[' or s[0] == '(' or s[0] == '<')) s = s[1..];
    if (digitsAt(s, 0, 4) and s.len >= 10 and (s[4] == '-' or s[4] == '/' or s[4] == '.') and digitsAt(s, 5, 2) and digitsAt(s, 8, 2)) return true;
    if (digitsAt(s, 0, 2) and s.len >= 5 and s[2] == ':' and digitsAt(s, 3, 2)) return true;
    for (level_words) |w| if (std.mem.startsWith(u8, s, w)) return true;
    return false;
}

fn monthAt(s: []const u8, i: usize) ?struct { month: u8, len: usize } {
    for (month_words, month_numbers) |w, m| {
        if (i + w.len <= s.len and std.ascii.eqlIgnoreCase(s[i .. i + w.len], w) and (i + w.len == s.len or !std.ascii.isAlphabetic(s[i + w.len]))) return .{ .month = m, .len = w.len };
    }
    return null;
}

fn number(s: []const u8) u32 {
    var v: u32 = 0;
    for (s) |b| v = v *% 10 +% (b - '0');
    return v;
}

fn validDate(y: u32, m: u32, d: u32) bool {
    if (y < 1000 or y > 9999 or m < 1 or m > 12 or d < 1) return false;
    const days = [_]u32{ 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 };
    const leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0);
    return d <= (if (m == 2 and leap) 29 else days[m - 1]);
}

fn noteDate(f: *Fields, y: u32, m: u32, d: u32) void {
    if (!validDate(y, m, d)) return;
    const key = y * 10000 + m * 100 + d;
    if (f.dates == 0 or key < f.earliest) f.earliest = key;
    if (f.dates == 0 or key > f.latest) f.latest = key;
    f.dates += 1;
}

/// Dates, ambiguous dates, numbers and amounts: one byte scan over the text (digit runs and what is next to them).
fn scanNumbers(f: *Fields, s: []const u8) void {
    var i: usize = 0;
    while (i < s.len) {
        if (!isDigit(s[i]) or (i > 0 and (std.ascii.isAlphanumeric(s[i - 1]) or s[i - 1] == '_'))) {
            i += 1;
            continue;
        }
        var j = i;
        while (j < s.len and isDigit(s[j])) j += 1;
        const digits = j - i;
        // ISO and slash dates.
        if (digits == 4 and j + 6 <= s.len and (s[j] == '-' or s[j] == '/') and digitsAt(s, j + 1, 2) and s[j + 3] == s[j] and digitsAt(s, j + 4, 2) and (j + 6 == s.len or !isDigit(s[j + 6]))) {
            noteDate(f, number(s[i..j]), number(s[j + 1 .. j + 3]), number(s[j + 4 .. j + 6]));
            i = j + 6;
            continue;
        }
        if (digits <= 2) {
            // D Month YYYY
            var k = j;
            if (k + 2 <= s.len and (std.mem.eql(u8, s[k .. k + 2], "st") or std.mem.eql(u8, s[k .. k + 2], "nd") or std.mem.eql(u8, s[k .. k + 2], "rd") or std.mem.eql(u8, s[k .. k + 2], "th"))) k += 2;
            if (k < s.len and s[k] == ' ') {
                if (monthAt(s, k + 1)) |m| {
                    const y = k + 1 + m.len + 1;
                    if (y + 4 <= s.len and s[y - 1] == ' ' and digitsAt(s, y, 4)) {
                        noteDate(f, number(s[y .. y + 4]), m.month, number(s[i..j]));
                        i = y + 4;
                        continue;
                    }
                }
            }
            // Month D, YYYY (looking back for the month).
            if (j + 6 <= s.len and s[j] == ',' and s[j + 1] == ' ' and digitsAt(s, j + 2, 4) and i >= 4 and s[i - 1] == ' ') {
                var w = i - 1;
                while (w > 0 and std.ascii.isAlphabetic(s[w - 1])) w -= 1;
                if (monthAt(s, w)) |m| {
                    noteDate(f, number(s[j + 2 .. j + 6]), m.month, number(s[i..j]));
                    i = j + 6;
                    continue;
                }
            }
            // Ambiguous: d/d/yy(yy), d.d.yyyy, d-d-yyyy.
            if (j + 1 < s.len and (s[j] == '/' or s[j] == '.' or s[j] == '-')) {
                const sep = s[j];
                var k2 = j + 1;
                while (k2 < s.len and isDigit(s[k2])) k2 += 1;
                if (k2 - (j + 1) >= 1 and k2 - (j + 1) <= 2 and k2 < s.len and s[k2] == sep) {
                    var k3 = k2 + 1;
                    while (k3 < s.len and isDigit(s[k3])) k3 += 1;
                    const ylen = k3 - (k2 + 1);
                    if (ylen == 4 or (ylen == 2 and sep == '/')) {
                        f.ambiguous += 1;
                        i = k3;
                        continue;
                    }
                }
            }
        }
        // A number (digit groups joined by '.' or ','), an amount when a currency sign or code is next to it.
        var e = j;
        while (e + 1 < s.len and (s[e] == '.' or s[e] == ',') and isDigit(s[e + 1])) {
            e += 1;
            while (e < s.len and isDigit(s[e])) e += 1;
        }
        const amount = (i >= 1 and s[i - 1] == '$') or (i >= 2 and s[i - 2] == 0xC2 and s[i - 1] == 0xA3) or
            (i >= 3 and s[i - 3] == 0xE2 and s[i - 2] == 0x82) or (e + 4 <= s.len and s[e] == ' ' and std.ascii.isUpper(s[e + 1]) and std.ascii.isUpper(s[e + 2]) and std.ascii.isUpper(s[e + 3]));
        if (amount) f.amounts += 1 else f.plain += 1;
        i = e;
    }
}

const markdown_ext = [_][]const u8{ ".md", ".markdown", ".mdown", ".mkd", ".mkdn" };

fn hasExtension(path: []const u8, list: []const []const u8) bool {
    for (list) |e| if (std.ascii.endsWithIgnoreCase(path, e)) return true;
    return false;
}

fn codeLike(s: []const u8) bool {
    if (s.len == 0) return false;
    const last = s[s.len - 1];
    if (last == ';' or last == '{' or last == '}') return true;
    return std.mem.indexOf(u8, s, " = ") != null or std.mem.indexOf(u8, s, "==") != null or std.mem.indexOf(u8, s, "=>") != null or
        std.mem.startsWith(u8, s, "def ") or std.mem.startsWith(u8, s, "import ") or std.mem.startsWith(u8, s, "//");
}

fn keyValue(s: []const u8) bool {
    var i: usize = 0;
    if (s.len == 0 or !(std.ascii.isAlphabetic(s[0]) or s[0] == '_')) return false;
    while (i < s.len and (std.ascii.isAlphanumeric(s[i]) or s[i] == '_' or s[i] == '.' or s[i] == '-')) i += 1;
    while (i < s.len and s[i] == ' ') i += 1;
    return i < s.len and (s[i] == ':' or s[i] == '=');
}

/// The fields of one file from its bytes (the work of `profile_v1.record` without `terms`, `same_as` and the
/// hash, which come from the index).
pub fn fields(path: []const u8, data: []const u8) Fields {
    var f = Fields{};
    var text = data;
    if (std.mem.startsWith(u8, text, "\xEF\xBB\xBF")) text = text[3..];
    const head = text[0..@min(text.len, 65536)];

    var tab = Histogram{};
    var comma = Histogram{};
    var semicolon = Histogram{};
    var pipe = Histogram{};
    var nonblank: u32 = 0;
    var stamped: u32 = 0;
    var records: u32 = 0;
    var md_headings: u32 = 0;
    var fences: u32 = 0;
    var bullets: u32 = 0;
    var short_items: u32 = 0;
    var code: u32 = 0;
    var kv: u32 = 0;
    var in_fence = false;
    var letters: u64 = 0;
    var others: u64 = 0;

    // Lines (head only for the kind tests, as the rules say), headings, title.
    var lines = std.mem.splitScalar(u8, head, '\n');
    while (lines.next()) |raw| {
        const line = std.mem.trimEnd(u8, raw, "\r");
        const s = std.mem.trim(u8, line, " \t");
        if (s.len == 0) continue;
        nonblank += 1;
        if (f.title.len == 0) f.title = s[0..@min(s.len, 480)];
        var counts = [4]usize{ 1, 1, 1, 0 };
        for (s) |b| switch (b) {
            '\t' => counts[0] += 1,
            ',' => counts[1] += 1,
            ';' => counts[2] += 1,
            '|' => counts[3] += 1,
            else => {},
        };
        tab.add(counts[0]);
        comma.add(counts[1]);
        semicolon.add(counts[2]);
        if (s[0] == '|' and s[s.len - 1] == '|') pipe.add(counts[3] - 1);
        if (line[0] != ' ' and line[0] != '\t') {
            records += 1;
            if (stampAt(line)) stamped += 1;
        }
        if (std.mem.startsWith(u8, s, "```") or std.mem.startsWith(u8, s, "~~~")) {
            in_fence = !in_fence;
            fences += 1;
        } else if (!in_fence and s[0] == '#') {
            var h: usize = 0;
            while (h < s.len and s[h] == '#') h += 1;
            if (h <= 6 and (h == s.len or s[h] == ' ')) {
                md_headings += 1;
                const t = std.mem.trim(u8, s[h..], " #");
                if (md_headings == 1) f.title = t[0..@min(t.len, 480)];
                if (f.heading_count < 12) {
                    f.headings[f.heading_count] = t[0..@min(t.len, 480)];
                    f.heading_count += 1;
                }
            }
        }
        if (s.len >= 2 and (s[0] == '-' or s[0] == '*' or s[0] == '+') and s[1] == ' ') bullets += 1;
        const cps = std.unicode.utf8CountCodepoints(s) catch s.len;
        const last = s[s.len - 1];
        if (cps <= 60 and last != '.' and last != '!' and last != '?') short_items += 1;
        if (codeLike(s)) code += 1;
        if (keyValue(s)) kv += 1;
    }

    // Every byte: line count, letters by script (whole text).
    var i: usize = 0;
    while (i < text.len) {
        const b = text[i];
        if (b < 0x80) {
            if (b == '\n') f.lines += 1;
            if (std.ascii.isAlphabetic(b)) {
                f.script_counts[0] += 1;
                letters += 1;
            } else if (b > ' ') others += 1;
            i += 1;
            continue;
        }
        const len = std.unicode.utf8ByteSequenceLength(b) catch 1;
        const cp = std.unicode.utf8Decode(text[i..@min(text.len, i + len)]) catch 0xFFFD;
        i += len;
        if (countedLetter(cp)) {
            f.script_counts[scriptOf(cp)] += 1;
            letters += 1;
        } else others += 1;
    }
    if (text.len > 0 and text[text.len - 1] != '\n') f.lines += 1;

    scanNumbers(&f, text);

    // The decision, in the list's order.
    const first = std.mem.trimStart(u8, head, " \t\r\n");
    const t_tab = tab.mode();
    const t_comma = comma.mode();
    const t_semi = semicolon.mode();
    const t_pipe = pipe.mode();
    if (nonblank == 0) {
        f.kind = .other_text;
    } else if (first.len > 0 and (first[0] == '{' or first[0] == '[' or first[0] == '<')) {
        f.kind = if (std.ascii.startsWithIgnoreCase(first, "<!doctype html") or std.ascii.startsWithIgnoreCase(first, "<html")) .source else .structured;
    } else if (t_tab.columns >= 2 and t_tab.rows >= 2 and t_tab.rows * 5 >= nonblank * 4) {
        f.kind = .table;
        f.table_delimiter = '\t';
        f.table_columns = t_tab.columns;
        f.table_rows = t_tab.rows;
    } else if (t_comma.columns >= 3 and t_comma.rows >= 2 and t_comma.rows * 5 >= nonblank * 4) {
        f.kind = .table;
        f.table_delimiter = ',';
        f.table_columns = t_comma.columns;
        f.table_rows = t_comma.rows;
    } else if (t_semi.columns >= 3 and t_semi.rows >= 2 and t_semi.rows * 5 >= nonblank * 4) {
        f.kind = .table;
        f.table_delimiter = ';';
        f.table_columns = t_semi.columns;
        f.table_rows = t_semi.rows;
    } else if (t_pipe.columns >= 2 and t_pipe.rows >= 2 and t_pipe.rows * 5 >= nonblank * 4) {
        f.kind = .table;
        f.table_delimiter = '|';
        f.table_columns = t_pipe.columns;
        f.table_rows = t_pipe.rows;
    } else if (stamped >= 2 and stamped * 2 > records) {
        f.kind = .log;
    } else if (hasExtension(path, &markdown_ext)) {
        f.kind = .markdown;
    } else if ((md_headings > 0 or fences > 0) and md_headings + fences + bullets >= 2) {
        f.kind = .markdown;
    } else if (nonblank >= 3 and code * 2 >= nonblank) {
        f.kind = .source;
    } else if (nonblank >= 3 and kv * 5 >= nonblank * 4) {
        f.kind = .structured;
    } else if (nonblank >= 2 and (bullets + short_items) * 10 >= nonblank * 7) {
        f.kind = .list;
    } else if (letters * 3 >= letters + others and letters > 0) {
        f.kind = .prose;
    }
    if (f.kind != .markdown) f.heading_count = 0;
    return f;
}

// --------------------------------------------------------------- the store ---

fn putVarint(out: *std.ArrayList(u8), gpa: std.mem.Allocator, value: u64) !void {
    var v = value;
    while (v >= 0x80) : (v >>= 7) try out.append(gpa, @as(u8, @truncate(v)) | 0x80);
    try out.append(gpa, @truncate(v));
}

fn getVarint(bytes: []const u8, at: *usize) u64 {
    var v: u64 = 0;
    var shift: u6 = 0;
    while (true) {
        const b = bytes[at.*];
        at.* += 1;
        v |= @as(u64, b & 0x7F) << shift;
        if (b < 0x80) return v;
        shift += 7;
    }
}

fn capped(s: []const u8) []const u8 {
    // 120 code points.
    var count: usize = 0;
    var i: usize = 0;
    while (i < s.len and count < 120) : (count += 1) i += std.unicode.utf8ByteSequenceLength(s[i]) catch 1;
    return s[0..@min(i, s.len)];
}

const Top = struct { s: u8, n: u32 };

fn topScripts(f: *const Fields, out: *[3]Top) usize {
    var n: usize = 0;
    for (f.script_counts, 0..) |c, s| {
        if (c == 0) continue;
        var k = n;
        if (n < 3) n += 1 else if (c <= out[2].n) continue else k = 2;
        while (k > 0 and out[k - 1].n < c) : (k -= 1) out[k] = out[k - 1];
        out[k] = .{ .s = @intCast(s), .n = c };
    }
    return n;
}

/// One stored record (note section 6): kind, scripts (top 3, percent), title, headings, dates, numbers, table, mtime.
fn encode(out: *std.ArrayList(u8), gpa: std.mem.Allocator, f: *const Fields, mtime_ms: i64) !void {
    try out.append(gpa, @intFromEnum(f.kind));
    var top: [3]Top = undefined;
    const n = topScripts(f, &top);
    var total: u64 = 0;
    for (f.script_counts) |c| total += c;
    try out.append(gpa, @intCast(n));
    for (top[0..n]) |t| {
        try out.append(gpa, t.s);
        try out.append(gpa, @intCast((200 * @as(u64, t.n) + total) / (2 * total)));
    }
    const title = capped(f.title);
    try putVarint(out, gpa, title.len);
    try out.appendSlice(gpa, title);
    try out.append(gpa, f.heading_count);
    for (f.headings[0..f.heading_count]) |h| {
        const c = capped(h);
        try putVarint(out, gpa, c.len);
        try out.appendSlice(gpa, c);
    }
    try putVarint(out, gpa, f.dates);
    if (f.dates > 0) {
        try out.appendSlice(gpa, std.mem.asBytes(&f.earliest));
        try out.appendSlice(gpa, std.mem.asBytes(&f.latest));
    }
    try putVarint(out, gpa, f.ambiguous);
    try putVarint(out, gpa, f.plain);
    try putVarint(out, gpa, f.amounts);
    try out.append(gpa, f.table_delimiter);
    if (f.table_delimiter != 0) {
        try putVarint(out, gpa, f.table_columns);
        try putVarint(out, gpa, f.table_rows);
    }
    try out.appendSlice(gpa, std.mem.asBytes(&mtime_ms));
}

const Summary = struct {
    files: u32 = 0,
    by_kind: [8]u32 = [_]u32{0} ** 8,
    by_script: [script_names.len]u32 = [_]u32{0} ** script_names.len,
    earliest: u32 = 0xFFFF_FFFF,
    latest: u32 = 0,
    copies: u32 = 0,
    top_terms: [20]u32 = [_]u32{0} ** 20,

    fn addFields(sum: *Summary, f: *const Fields) void {
        sum.files += 1;
        sum.by_kind[@intFromEnum(f.kind)] += 1;
        var top: [3]Top = undefined;
        const n = topScripts(f, &top);
        if (n > 0) sum.by_script[top[0].s] += 1;
        if (f.dates > 0) {
            sum.earliest = @min(sum.earliest, f.earliest);
            sum.latest = @max(sum.latest, f.latest);
        }
    }
};

/// The summary from the stored section: decode every record and count.
fn summaryStored(section: []const u8, offsets: []const u32, sum: *Summary) void {
    for (offsets) |offset| {
        var at: usize = offset;
        const kind = section[at];
        at += 1;
        const n = section[at];
        at += 1;
        const first_script = if (n > 0) section[at] else other_script;
        at += 2 * @as(usize, n);
        const title_len = getVarint(section, &at);
        at += title_len;
        const hc = section[at];
        at += 1;
        for (0..hc) |_| {
            const heading_len = getVarint(section, &at);
            at += heading_len;
        }
        const dates = getVarint(section, &at);
        if (dates > 0) {
            const e = std.mem.readInt(u32, section[at..][0..4], .little);
            const l = std.mem.readInt(u32, section[at + 4 ..][0..4], .little);
            sum.earliest = @min(sum.earliest, e);
            sum.latest = @max(sum.latest, l);
            at += 8;
        }
        _ = getVarint(section, &at);
        _ = getVarint(section, &at);
        _ = getVarint(section, &at);
        if (section[at] != 0) {
            at += 1;
            _ = getVarint(section, &at);
            _ = getVarint(section, &at);
        } else at += 1;
        at += 8;
        sum.files += 1;
        sum.by_kind[kind] += 1;
        if (n > 0) sum.by_script[first_script] += 1;
    }
}

// ------------------------------------------------------------------- terms ---

fn idf(count: usize, df: u32) f64 {
    const n: f64 = @floatFromInt(count);
    const d: f64 = @floatFromInt(df);
    return @log(1.0 + (n - d + 0.5) / (d + 0.5));
}

/// The 20 most distinctive terms of the scope (every document visible here): one pass over the postings.
fn folderTerms(index: postings.Index, count: usize, sum: *Summary) void {
    const Best = struct { term: u32, score: f64 };
    var best: [20]Best = [_]Best{.{ .term = 0, .score = -1 }} ** 20;
    for (index.terms, 0..) |entry, t| {
        var tf: u64 = 0;
        for (index.postings[entry.postings_start .. entry.postings_start + entry.postings_length]) |p| tf += p.term_frequency;
        const score = @as(f64, @floatFromInt(tf)) * idf(count, entry.document_frequency);
        if (score <= best[19].score) continue;
        var k: usize = 19;
        while (k > 0 and best[k - 1].score < score) : (k -= 1) best[k] = best[k - 1];
        best[k] = .{ .term = @intCast(t), .score = score };
    }
    for (best, 0..) |b, k| sum.top_terms[k] = b.term;
}

/// A file's 12 terms: analyse its text, count, look each distinct term up in the dictionary.
fn fileTerms(arena: std.mem.Allocator, index: postings.Index, count: usize, text: []const u8) !usize {
    const tokens = try analyzer.tokenize(arena, text);
    var tf = std.StringHashMapUnmanaged(u32).empty;
    for (tokens) |t| {
        const got = try tf.getOrPut(arena, t);
        if (!got.found_existing) got.value_ptr.* = 0;
        got.value_ptr.* += 1;
    }
    var best: [12]f64 = [_]f64{-1} ** 12;
    var it = tf.iterator();
    while (it.next()) |e| {
        const df: u32 = if (postings.lookupExact(index, e.key_ptr.*)) |at| index.terms[at].document_frequency else 0;
        const score = @as(f64, @floatFromInt(e.value_ptr.*)) * idf(count, df);
        if (score <= best[11]) continue;
        var k: usize = 11;
        while (k > 0 and best[k - 1] < score) : (k -= 1) best[k] = best[k - 1];
        best[k] = score;
    }
    return tf.count();
}

// ------------------------------------------------------------------ the run ---

fn hidden(path: []const u8) bool {
    var parts = std.mem.splitScalar(u8, path, '/');
    while (parts.next()) |part| if (part.len > 0 and part[0] == '.') return true;
    return false;
}

fn lessThan(_: void, a: []const u8, b: []const u8) bool {
    return std.mem.order(u8, a, b) == .lt;
}

const Measure = struct {
    name: []const u8,
    times: std.ArrayList(u64) = .empty,
    thrown: u32 = 0,
};

const names = [_][]const u8{
    "index_bytes", // every file's bytes through `Section.fileBytes` (rebuild, SHA-256 check): the floor of (a)
    "fields_memory", // the field pass over every file already in memory: what a build adds to make the records
    "encode", // encode every record into the stored section (the rest of what a build adds)
    "carry", // copy the whole stored section (what an update that changes nothing pays to carry it)
    "summary_computed", // (a): fileBytes + fields per file, counts, same_as by hash, folder terms by postings
    "summary_stored", // (b): decode the stored section, counts, same_as by hash, folder terms by postings
    "folder_terms", // the postings pass alone (in both)
    "same_as", // count equal SHA-256 among the source section's files (in both)
    "record_median", // one record on request, the median-size file: fileBytes + fields + its 12 terms
    "record_largest", // the same for the largest file
};

fn run(gpa: std.mem.Allocator, io: std.Io, folder: []const u8, index_dir: []const u8, rounds: usize) !void {
    var arena_state = std.heap.ArenaAllocator.init(gpa);
    defer arena_state.deinit();
    const arena = arena_state.allocator();

    var root = try std.Io.Dir.cwd().openDir(io, folder, .{ .iterate = true });
    defer root.close(io);
    var paths = std.ArrayList([]const u8).empty;
    var walker = try root.walk(arena);
    while (try walker.next(io)) |entry| {
        if (entry.kind != .file or hidden(entry.path)) continue;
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

    var index_root = try std.Io.Dir.cwd().openDir(io, index_dir, .{});
    defer index_root.close(io);
    const opened = try snapshot_open.openScoped(arena, io, index_root);
    const section = (try opened.folder.sourceSection()) orelse return error.NoSource;
    const index = opened.folder.loads.index;
    const chunk_count = opened.folder.loads.documents.len;

    // The median-size and the largest file of the section.
    const order = try arena.alloc(usize, section.file_count);
    const sizes = try arena.alloc(usize, section.file_count);
    for (order, sizes, 0..) |*o, *s, k| {
        o.* = k;
        s.* = section.file(k).text_length;
    }
    std.mem.sort(usize, order, sizes, struct {
        fn less(z: []usize, a: usize, b: usize) bool {
            return z[a] < z[b] or (z[a] == z[b] and a < b);
        }
    }.less);
    const median_file = order[order.len / 2];
    const largest_file = order[order.len - 1];

    // The stored section once, to know its size and to decode it.
    var stored = std.ArrayList(u8).empty;
    var offsets = try arena.alloc(u32, contents.len);
    for (paths.items, contents, 0..) |path, bytes, k| {
        offsets[k] = @intCast(stored.items.len);
        const f = fields(path, bytes);
        try encode(&stored, arena, &f, 0);
    }

    var measures: [names.len]Measure = undefined;
    for (&measures, names) |*m, n| m.* = .{ .name = n };
    var sink: u64 = 0;
    for (0..rounds) |_| {
        for (&measures, 0..) |*m, which| {
            var per = std.heap.ArenaAllocator.init(gpa);
            defer per.deinit();
            const pa = per.allocator();
            const boot0 = bootClock(io);
            const start = awake(io);
            switch (which) {
                0 => for (0..section.file_count) |k| {
                    var one = std.heap.ArenaAllocator.init(gpa);
                    defer one.deinit();
                    const got = try section.fileBytes(one.allocator(), section.file(k));
                    sink +%= switch (got) {
                        .ok => |b| b.len,
                        .failed => return error.SourceUnavailable,
                    };
                },
                1 => for (paths.items, contents) |path, bytes| {
                    const f = fields(path, bytes);
                    sink +%= f.lines;
                },
                2 => {
                    var out = std.ArrayList(u8).empty;
                    for (paths.items, contents) |path, bytes| {
                        const f = fields(path, bytes);
                        try encode(&out, pa, &f, 0);
                    }
                    sink +%= out.items.len;
                },
                3 => {
                    const copy = try pa.dupe(u8, stored.items);
                    sink +%= copy[copy.len / 2];
                },
                4 => {
                    var sum = Summary{};
                    for (0..section.file_count) |k| {
                        var one = std.heap.ArenaAllocator.init(gpa);
                        defer one.deinit();
                        const entry = section.file(k);
                        const got = try section.fileBytes(one.allocator(), entry);
                        const bytes = switch (got) {
                            .ok => |b| b,
                            .failed => return error.SourceUnavailable,
                        };
                        const f = fields(entry.path, bytes);
                        sum.addFields(&f);
                    }
                    sum.copies = try sameAs(pa, section);
                    folderTerms(index, chunk_count, &sum);
                    sink +%= sum.files + sum.top_terms[0] + sum.copies;
                },
                5 => {
                    var sum = Summary{};
                    summaryStored(stored.items, offsets, &sum);
                    sum.copies = try sameAs(pa, section);
                    folderTerms(index, chunk_count, &sum);
                    sink +%= sum.files + sum.top_terms[0] + sum.copies;
                },
                6 => {
                    var sum = Summary{};
                    folderTerms(index, chunk_count, &sum);
                    sink +%= sum.top_terms[0];
                },
                7 => sink +%= try sameAs(pa, section),
                8, 9 => {
                    const k = if (which == 8) median_file else largest_file;
                    const entry = section.file(k);
                    const got = try section.fileBytes(pa, entry);
                    const bytes = switch (got) {
                        .ok => |b| b,
                        .failed => return error.SourceUnavailable,
                    };
                    const f = fields(entry.path, bytes);
                    sink +%= f.lines + try fileTerms(pa, index, chunk_count, bytes);
                },
                else => unreachable,
            }
            const elapsed = awake(io) - start;
            const boot_elapsed = bootClock(io) - boot0;
            if (boot_elapsed > elapsed + 50 * std.time.ns_per_ms) {
                m.thrown += 1;
            } else try m.times.append(arena, elapsed);
        }
    }

    var kinds = [_]u32{0} ** 8;
    for (paths.items, contents) |path, bytes| kinds[@intFromEnum(fields(path, bytes).kind)] += 1;
    std.debug.print("folder {s} files {d} bytes {d} index_files {d} chunks {d} terms {d} rounds {d} sink {d}\n", .{
        std.fs.path.basename(folder), contents.len, total, section.file_count, chunk_count, index.terms.len, rounds, sink % 2,
    });
    std.debug.print("kinds (this pass):", .{});
    for (kinds, 0..) |c, k| if (c > 0) std.debug.print(" {s} {d}", .{ @tagName(@as(Kind, @enumFromInt(k))), c });
    std.debug.print("\nstored section {d} bytes + offsets {d} bytes; median file {d} B, largest file {d} B\n", .{
        stored.items.len, 4 * offsets.len, sizes[median_file], sizes[largest_file],
    });
    for (&measures) |*m| {
        const t = m.times.items;
        std.mem.sort(u64, t, {}, std.sort.asc(u64));
        if (t.len == 0) {
            std.debug.print("{s:<17} no run kept (thrown {d})\n", .{ m.name, m.thrown });
            continue;
        }
        std.debug.print("{s:<17} least_ms {d:>9.3} median_ms {d:>9.3} most_ms {d:>9.3} spread_pct {d:>6.1} kept {d} thrown {d}\n", .{
            m.name,
            @as(f64, @floatFromInt(t[0])) / 1e6,
            @as(f64, @floatFromInt(t[t.len / 2])) / 1e6,
            @as(f64, @floatFromInt(t[t.len - 1])) / 1e6,
            100.0 * @as(f64, @floatFromInt(t[t.len - 1] - t[0])) / @as(f64, @floatFromInt(@max(t[0], 1))),
            t.len,
            m.thrown,
        });
    }
}

fn sameAs(arena: std.mem.Allocator, section: source.Section) !u32 {
    var seen = std.AutoHashMapUnmanaged([32]u8, u32).empty;
    try seen.ensureTotalCapacity(arena, @intCast(section.file_count));
    var copies: u32 = 0;
    for (0..section.file_count) |k| {
        const got = seen.getOrPutAssumeCapacity(section.file(k).sha256);
        if (got.found_existing) copies += 1 else got.value_ptr.* = 0;
    }
    return copies;
}

pub fn main(init: std.process.Init) !void {
    var args = init.minimal.args.iterate();
    _ = args.next();
    const command = args.next() orelse return error.Usage;
    if (std.mem.eql(u8, command, "bench")) {
        const folder = args.next() orelse return error.Usage;
        const index_dir = args.next() orelse return error.Usage;
        const rounds = try std.fmt.parseInt(usize, args.next() orelse "5", 10);
        return run(init.gpa, init.io, folder, index_dir, rounds);
    }
    return error.Usage;
}
