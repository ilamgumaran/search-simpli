#!/usr/bin/env python3
"""S6-T28 verifier, second pass: invented files that vary the first pass's attacks on the changed code (T1, T4, T7).

    python3 -I adversarial_files.py OUT_DIR [--big]

Degenerate tables (pipe, comma, tab, semicolon), quoted line ends, a quote never closed, tables past the 64 KiB head;
script shares at near-ties and for many scripts; titles and headings cut inside runs of marks. With --big, also a
10 MiB comma table and a 10 MiB table with a quote never closed (the size limit is 10 MiB: `default_max_file_bytes`).
Expected values are not written here: each record is compared with the reference, and the table rows are checked by
`table_truth.py` against the verifier's own count.
"""
import sys
from pathlib import Path

out = Path(sys.argv[1])
big = "--big" in sys.argv
out.mkdir(parents=True)
F = {}

# --- pipe tables (T1) ---
F["t/hdr-seps.md"] = "| a | b |\n|---|---|\n|---|---|\n"
F["t/hdr-seps.txt"] = "| a | b |\n|---|---|\n|---|---|\n|---|---|\n"
F["t/one-col.md"] = "| a |\n|---|\n| 1 |\n| 2 |\n"
F["t/one-col-seps.psv"] = "|-|\n|-|\n|-|\n"
F["t/one-bar.psv"] = "|\n|\n|\n"
F["t/ragged.md"] = "| a | b | c |\n|---|---|---|\n| 1 | 2 |\n| 1 | 2 | 3 | 4 |\n| 5 | 6 | 7 |\n"
F["t/sep-middle.md"] = "| a | b |\n|---|---|\n| 1 | 2 |\n|---|---|\n| 3 | 4 |\n|---|---|\n"
F["t/sep-first-data.txt"] = "|---|---|\n| 1 | 2 |\n| 3 | 4 |\n"
F["t/colons.md"] = "| a | b |\n|:--|--:|\n|:-:|:-:|\n| 1 | 2 |\n"
F["t/escaped-pipes.md"] = "| a | b |\n|---|---|\n| x \\| y | 2 |\n| 3 | 4 |\n"
F["t/blank-lines.md"] = "| a | b |\n\n|---|---|\n\n| 1 | 2 |\n\n| 3 | 4 |\n"
F["t/only-seps-crlf.txt"] = "|---|---|\r\n|---|---|\r\n"
F["t/only-seps-cr.txt"] = "|---|---|\r|---|---|\r"
F["t/only-seps-u2028.txt"] = "|---|---| |---|---| "
# --- comma, tab, semicolon (T1, T4) ---
F["t/commas-only.csv"] = ",\n,\n,\n"
F["t/header-only.csv"] = "name,when,amount\n"
F["t/dashes.tsv"] = "-\t-\n-\t-\n-\t-\n"
F["t/semis.csv"] = ";;\n;;\n;;\n"
F["t/semi-table.txt"] = "name;when;amount\nAsha;2026-03-04;12\nRavi;2026-04-05;7\n"
F["t/quoted-ends.csv"] = 'name,note\n"Asha","one\ntwo"\n"Ravi","three\r\nfour"\n"Mira","five\rsix"\n'
F["t/quote-open.csv"] = 'name,note\n"Asha,1\nRavi,2\nMira,3\n'
F["t/quote-doubled.csv"] = 'a,b\n"x ""y"" z",1\n"""",2\n'
F["t/quote-mid.csv"] = 'a,b\nx"y,1\n"p"q,2\n'
F["t/cr-only.csv"] = "a,b\r1,2\r3,4\r"
F["t/bom.csv"] = "﻿a,b\n1,2\n3,4\n"
F["t/trailing-no-nl.csv"] = "a,b\n1,2\n3,4"
F["t/blank-rows.csv"] = "a,b\n\n1,2\n\n\n3,4\n"
# long tables past the head (T4): quoted line ends straddling the 64 KiB boundary
row = '"Asha","line one\nline two",12\n'
F["t/long-quoted.csv"] = "name,note,amount\n" + row * 6000
F["t/long-pipe-seps.md"] = "| a | b |\n|---|---|\n" + "| 1 | 2 |\n|---|---|\n" * 8000
F["t/long-open-quote.csv"] = "a,b\n" + "1,2\n" * 20000 + '"never closed,3\n' + "4,5\n" * 20000
F["t/long-tab.tsv"] = "a\tb\tc\n" + "1\t2\t3\n" * 30000
F["t/long-ragged.csv"] = "a,b,c\n" + "1,2,3\n1,2\n1,2,3,4\n" * 10000
# head ends inside a quoted field: the 64 KiB boundary falls in a quote
pad = "a,b\n" + "1,2\n" * 16382  # 4 + 65528 bytes: the quote opens 4 bytes before the head ends
F["t/head-in-quote.csv"] = pad + '"x\n' + "y" * 100 + '\n",3\n' + "5,6\n" * 100

# --- shares (T7) ---
F["s/two-tie.txt"] = "ab" + "αβ" + "\n"
F["s/three-tie.txt"] = "abc" + "αβγ" + "абв" + "\n"
F["s/many.txt"] = "a α а ა א ا क க ก 가 あ ア 中 ᚠ ꯀ\n"
F["s/near.txt"] = "a" * 101 + "α" * 100 + "а" * 99 + "\n"
F["s/round-up-3.txt"] = "a" * 1 + "α" * 1 + "а" * 1 + "ა" * 5 + "\n"
F["s/half.txt"] = "a" * 3 + "α" * 1 + "\n"
# --- titles and marks (T7) ---
F["m/marks-only.md"] = "# " + "́" * 200 + "\n\ntext\n"
F["m/marks-only.txt"] = "́" * 200 + "\n\nmore text here.\n"
F["m/letter-then-marks.txt"] = "e" + "́" * 200 + "\n\nmore text here.\n"
F["m/cut-at-mark.txt"] = "a" * 119 + "é̂" + "rest\n\nmore\n"
F["m/cut-before-mark.txt"] = "a" * 120 + "́tail\n\nmore\n"
F["m/tamil-title.md"] = "# " + "கொ" * 70 + "\n\nஉரை\n"
F["m/devanagari.txt"] = "क्षि" * 40 + "\n\nपाठ\n"
F["m/emoji-zwj.txt"] = "👨‍👩‍👧‍👦" * 40 + "\n\ntext\n"
F["m/hangul-jamo.txt"] = "각" * 60 + "\n\ntext\n"
F["m/heading-marks.md"] = "# Title\n\n## " + "o" + "̈" * 150 + "\n\nbody\n"
F["m/table-header-marks.csv"] = "e" + "́" * 150 + ",b\n1,2\n"

if big:
    line = "2026-03-04,Corner shop groceries,12.34\n"
    F["big/table-10m.csv"] = "date,description,amount\n" + line * ((10 * 1024 * 1024 - 100) // len(line))
    F["big/open-quote-10m.csv"] = "a,b\n" + '"' + "x,1\n" * ((10 * 1024 * 1024 - 100) // 4)

for name, text in F.items():
    p = out / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))
print(f"{len(F)} files")
