#!/usr/bin/env python3
"""S6-T28 rework 2, ruling T2: write the hostile shapes at doubling sizes for `doubling_bench.zig`.

    python3 -I scripts/prototypes/s6t28/rework2/doubling_shapes.py OUT

OUT must not exist. Each shape is a unit repeated (after an optional preamble) to the size, cut at a whole unit, so
every file is whole UTF-8 of the shape. Body shapes (rules over the whole file: lines, scripts, dates, numbers, a
table's rows) are written at 1, 2, 4 and 8 MiB; head shapes (rules over the 64 KiB head: the decision, the link
search, the header test) at 16, 32 and 64 KiB. `prose` is written at both, as the yardstick (lines of 0 to 3 commas
in turn, so it is not read as a comma table, as `prose-commas` is). The shapes are the
verifier's (F2 and F11 in the Verdict, `docs/evidence/s6-t28/verify/confirm_defects.py`, `pathological.py`) and the
builder's. All content is invented."""

import sys
from pathlib import Path

KIB = 1024
MIB = 1024 * KIB
BODY_SIZES = {"1m": MIB, "2m": 2 * MIB, "4m": 4 * MIB, "8m": 8 * MIB}
HEAD_SIZES = {"16k": 16 * KIB, "32k": 32 * KIB, "64k": 64 * KIB}

PROSE = ("The harbour lantern was lit before the tide turned, and the ferry waited by the old stone steps. "
         "Fern counted the crates twice, wrote the numbers in her ledger, and walked home along the orchard wall.\n")
# The yardstick. Its lines carry 0 to 3 commas in turn, so it is prose and not a comma table (`PROSE` alone, three
# commas on every line, is read as a table of four columns: `prose-commas`).
PROSE_LINES = (
    "The harbour lantern was lit before the tide turned and the ferry waited by the old stone steps.\n",
    "Fern counted the crates twice, wrote the numbers in her ledger and walked home along the orchard wall.\n",
    "Rain came in from the west, the gulls went quiet, and the boats were drawn up above the line of weed.\n",
    "By morning the lane was dry again, the gate stood open, the bread was cooling, and nobody was in a hurry.\n",
    "A letter arrived from the mill on the far side of the valley.\n",
)
TAMIL = "கடல் அலைகள் இரவில் அமைதியாக இருந்தன.\n"


BODY = {
    # name: (extension, preamble, unit maker)
    "prose": (".txt", "", lambda i: PROSE_LINES[i % len(PROSE_LINES)]),
    "prose-commas": (".txt", "", lambda i: PROSE),
    "prose-tamil": (".txt", "", lambda i: TAMIL),
    "amb-slash": (".txt", "", lambda i: "%02d/%02d/2026\n" % (1 + i % 12, 1 + i % 28)),
    "bank-export": (".csv", "date,description,amount\n",
                    lambda i: "%02d/%02d/2026,Corner shop groceries,%d.%02d\n" % (1 + i % 28, 1 + i % 12, i % 90, i % 100)),
    "amb-three-seps": (".txt", "", lambda i: "%02d/%02d/2026 %02d.%02d.2026 %d-%d-2026\n"
                       % (1 + i % 12, 1 + i % 28, 1 + i % 28, 1 + i % 12, 1 + i % 12, 1 + i % 28)),
    "dates-mixed": (".txt", "", lambda i: "2026-%02d-%02d 03.04.2026 1-2-2026 04/05/26\n" % (1 + i % 12, 1 + i % 28)),
    "dates-iso": (".txt", "", lambda i: "2026-%02d-%02d 2025/%02d/%02d\n" % (1 + i % 12, 1 + i % 28, 1 + i % 12, 1 + i % 28)),
    "dates-words": (".txt", "", lambda i: "%d March 2026, April %d, 2026; Sept 9, 2025\n" % (1 + i % 28, 1 + i % 28)),
    "amounts": (".txt", "", lambda i: "£%d.50 and USD 3,400.75 or 1.2.3 € %d\n" % (i % 1000, i % 77)),
    "digits": (".txt", "", lambda i: "0123456789 9876543210 %d\n" % i),
    "dotted-run": (".txt", "1", lambda i: ".2"),
    "times": (".log", "", lambda i: "12:30:45 07:15 "),
    "log": (".log", "", lambda i: "2026-01-02 10:00:%02d INFO started job %d\n" % (i % 60, i)),
    "pipe-table": (".md", "|name|amount|when|\n|---|---:|---|\n", lambda i: "|item %d|%d.50|2026-03-04|\n" % (i, i % 900)),
    "pipe-separators": (".txt", "", lambda i: "|---|---|\n"),
    "csv-quoted": (".csv", "when,what,note\n",
                   lambda i: '2026-01-%02d,item %d,"two\nlines, ""quoted"" %d"\n' % (1 + i % 28, i, i)),
    "csv-numbers": (".csv", "a,b,c\n", lambda i: "%d,%d.5,%d\n" % (i, i % 97, i % 13)),
    "long-line": (".txt", "", lambda i: PROSE[:-1] + " "),
    "newlines": (".txt", "x", lambda i: "\n"),
    "crlf": (".txt", "", lambda i: "a\r\n"),
    "unicode-breaks": (".txt", "", lambda i: "a b\u0085"),
    "marks": (".txt", "", lambda i: "é̂ கி "),
    "json-list": (".json", "[", lambda i: '{"k": [1, 2, 3], "name": "item %d"},' % i),
    "brackets": (".txt", "", lambda i: "["),
    "quotes": (".csv", "", lambda i: '"'),
    "spaces": (".txt", "x", lambda i: " "),
}

HEAD = {
    "prose": (".txt", "", lambda i: PROSE_LINES[i % len(PROSE_LINES)]),
    "prose-commas": (".txt", "", lambda i: PROSE),
    "brackets": (".txt", "", lambda i: "["),
    "link-open": (".md", "# t\n", lambda i: "[a]("),
    "pipe-wide": (".md", "", None),
    "csv-wide-same": (".csv", "", None),
    "csv-wide-distinct": (".csv", "", None),
    "json-deep": (".json", "", lambda i: "["),
    "json-keys": (".json", "{", lambda i: '"k%d":1,' % i),
    "xml-deep": (".xml", "", lambda i: "<a>"),
    "html": (".html", "<html><body>", lambda i: "<p>a</p>"),
    "md-headings": (".md", "", lambda i: "# heading %d\n" % i),
    "key-value": (".ini", "", lambda i: "key%d = value\n" % i),
    "quotes": (".txt", "", lambda i: '"'),
    "tabs": (".txt", "x", lambda i: "\t"),
    "less-than": (".txt", "", lambda i: "<"),
    "pipes": (".txt", "", lambda i: "|"),
    "log-stamps": (".txt", "", lambda i: "[2026-01-02 10:00:00] ERROR x\n"),
    "separators": (".txt", "", lambda i: "|-|-|\n"),
}


def repeat(preamble, unit, size):
    parts = [preamble]
    n = len(preamble.encode())
    i = 0
    while True:
        piece = unit(i)
        width = len(piece.encode())
        if n + width > size:
            break
        parts.append(piece)
        n += width
        i += 1
    return "".join(parts)


def wide_rows(size, distinct, pipe):
    """Two records of as many one-letter fields as fit the size (the header test's F11 shape)."""
    def text_of(fields):
        if pipe:
            return ("|" + "|".join("a" for _ in range(fields)) + "|\n") * 2
        header = ",".join(("h%d" % k) if distinct else "a" for k in range(fields)) + "\n"
        return header + ",".join("1" if distinct else "a" for _ in range(fields)) + "\n"

    fields = size // 4
    while len(text_of(fields).encode()) > size:
        fields = fields * 99 // 100
    return text_of(fields)


def main():
    out = Path(sys.argv[1])
    out.mkdir()
    for name, (ext, preamble, unit) in BODY.items():
        for label, size in BODY_SIZES.items():
            (out / f"body.{name}.{label}{ext}").write_bytes(repeat(preamble, unit, size).encode())
    for name, (ext, preamble, unit) in HEAD.items():
        for label, size in HEAD_SIZES.items():
            if unit is None:
                text = wide_rows(size, name == "csv-wide-distinct", name == "pipe-wide")
            else:
                text = repeat(preamble, unit, size)
            (out / f"head.{name}.{label}{ext}").write_bytes(text.encode())


if __name__ == "__main__":
    main()
