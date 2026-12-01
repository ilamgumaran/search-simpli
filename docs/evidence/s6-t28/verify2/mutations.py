#!/usr/bin/env python3
"""S6-T28 verifier, second pass (T6, and the tests of T1 and T3): the mutations, as exact text replacements in a
scratch `git archive` of the code (never the worktree).

    python3 -I mutations.py SRC_DIR NAME     # applies mutation NAME to SRC_DIR/zig/src/core/*.zig

Each mutation must match its text exactly once. "fast" mutations change only the path a build takes (the chunker's
lines or structure shared, or the body pass); "shared" ones change a helper both paths call, which a cross-check by
recomputation cannot see; "revert" ones put back a first-pass fault the rework fixed.
"""
import sys
from pathlib import Path

src, name = Path(sys.argv[1]), sys.argv[2]
P, S = "zig/src/core/profile.zig", "zig/src/core/profile_section.zig"
M = {
    # T6, kind: a fault only when the chunker's lines are shared (body_lines given).
    "kind-fast": (P, '''    if (letterShareThird(head.lines)) {
        out.kind = .prose;''', '''    if (letterShareThird(head.lines)) {
        out.kind = if (body_lines != null) .list else .prose;'''),
    # T6, kind: a fault in the rule itself (both paths): K13's list test never passes.
    "kind-rule": (P, '''    if (listTest(nonblank)) {
        out.kind = .list;''', '''    if (false and listTest(nonblank)) {
        out.kind = .list;'''),
    # T6, title: the first-line title cut to 10 code points on the build's path only.
    "title-fast": (P, '''                title = cap(s, title_cap);
                break;''', '''                title = cap(s, if (definition) title_cap else 10);
                break;'''),
    # T6, headings: the last Markdown heading dropped on the build's path only.
    "headings-fast": (P, '''        heading_texts = texts;
        if (structure.front_matter)''', '''        heading_texts = if (!definition and texts.len > 1) texts[0 .. texts.len - 1] else texts;
        if (structure.front_matter)'''),
    # T6, table shape: one column more when the chunker's lines are shared.
    "shape-fast": (P, '''        out.table = try tableInfo(allocator, found[0], &found[1]);''',
                   '''        out.table = try tableInfo(allocator, found[0], &found[1]);
        if (body_lines != null) out.table.?.columns += 1;'''),
    # T6, table header: the header rule (a helper both paths call) takes any first row of a pipe table.
    "header-shared": (P, '''        if (first) |f| if (!isSeparatorRow(records, f) and f + 1 < records.count() and isSeparatorRow(records, f + 1)) {''',
                      '''        if (first) |f| if (f + 1 < records.count()) {'''),
    # T6, rows: the body pass never counts a separator row.
    "rows-fast": (P, '''        if (separator) rows.separators += 1;''', '''        _ = separator;'''),
    # T1 reverted: the header rule of e877ac6 (a separator row may be the header) and the plain subtraction.
    "revert-t1": (P, '''        if (first) |f| if (!isSeparatorRow(records, f) and f + 1 < records.count() and isSeparatorRow(records, f + 1)) {''',
                  '''        if (first) |f| if (f + 1 < records.count() and isSeparatorRow(records, f + 1)) {'''),
    "revert-t1-sub": (P, '''    return with_c -| separators -| @intFromBool(header);''',
                      '''    return with_c - separators - @intFromBool(header);'''),
    # T3 reverted: open no longer checks a record's fields (F5's class), and the short-section guard is gone (F3).
    "revert-t3-fields": (S, '''        if (!checkFields(entry.fields)) return error.BadRecord;''', ''),
    "revert-t3-short": (S, '''    if (bytes.len < header_len) return null;
    return std.mem.readInt(u64, bytes[24..32], .little);''', '''    return std.mem.readInt(u64, bytes[24..32], .little);'''),
    "revert-t3-write": (P, '''    var buffer: [32]u8 = undefined;
    const text = try std.fmt.bufPrint(&buffer, "{d:0>4}-{d:0>2}-{d:0>2}", .{ date / 10000, date / 100 % 100, date % 100 });''',
                        '''    var buffer: [10]u8 = undefined;
    const text = std.fmt.bufPrint(&buffer, "{d:0>4}-{d:0>2}-{d:0>2}", .{ date / 10000, date / 100 % 100, date % 100 }) catch unreachable;'''),
}
names = name.split("+")
for n in names:
    path, old, new = M[n]
    f = src / path
    text = f.read_text(encoding="utf-8")
    assert text.count(old) == 1, (n, text.count(old))
    f.write_text(text.replace(old, new), encoding="utf-8")
    print(f"applied {n} to {path}")
