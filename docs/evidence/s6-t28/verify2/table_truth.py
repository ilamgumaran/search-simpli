#!/usr/bin/env python3
"""S6-T28 verifier, second pass (T4): each table record's `rows` against the verifier's own count over the whole
file, made with Python's csv module (comma, tab, semicolon) or a plain pipe-row reading, never the reference's code.

    python3 -I table_truth.py FOLDER RECORDS_JSON

For a record of kind `table` with a shape: the records of the whole text with `columns` fields, less the header when
`header` is true, and for pipe less the separator rows (a row whose every cell is `:?-+:?`). Prints each table with
both counts and a MISMATCH line where they differ.
"""
import csv
import io
import json
import re
import sys
from pathlib import Path

folder, records = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
DELIM = {"comma": ",", "tab": "\t", "semicolon": ";"}
SEP = re.compile(r"^\s*:?-+:?\s*$")
bad = 0
for path, rec in sorted(records.items()):
    if not rec or rec.get("kind") != "table" or not rec.get("table"):
        continue
    t = rec["table"]
    text = (folder / path).read_bytes().decode("utf-8")
    if text.startswith("﻿"):
        text = text[1:]
    if t["delimiter"] == "pipe":
        rows = 0
        for line in re.split(r"\r\n|\r|\n| | |\x85|\x0b|\x0c|\x1c|\x1d|\x1e", text):
            s = line.strip()
            if not (s.startswith("|") and s.endswith("|") and len(s) >= 2):
                continue
            cells = s[1:-1].split("|")
            if len(cells) != t["columns"]:
                continue
            if all(SEP.match(c) for c in cells):
                continue
            rows += 1
        rows -= int(t["header"])
    else:
        recs = list(csv.reader(io.StringIO(text, newline=""), delimiter=DELIM[t["delimiter"]]))
        rows = sum(1 for r in recs if len(r) == t["columns"]) - int(t["header"])
    flag = "ok      " if rows == t["rows"] else "MISMATCH"
    bad += rows != t["rows"]
    print(f"{flag} {path}: engine {t}, verifier's count {rows}")
print(f"tables {sum(1 for r in records.values() if r and r.get('table'))}, mismatches {bad}")
