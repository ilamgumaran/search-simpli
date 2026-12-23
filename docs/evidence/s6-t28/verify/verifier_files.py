#!/usr/bin/env python3
"""S6-T28 verifier: 44 invented files that are not the builder's, each with what the verifier expected BEFORE any
rule ran on it (written from ADR 0007 sections 3 and 4 and rulings P5-P8; `None` means "no expectation written").

    python3 -I verifier_files.py OUT_DIR      # writes the files (root folder) and OUT_DIR/expected.json

Expectations are partial records: only the fields named are checked. All content is invented.
"""
import json
import sys
from pathlib import Path

BOM = "﻿"
F = []


def f(path, text, **expect):
    F.append((path, text, expect))


# --- tables, kinds the extension does not decide -------------------------------------------------------------
f("noext-csv", "name,age,city\nAsha,31,Leeds\nBo,40,York\nCy,25,Bath\n",
  kind="table", table={"delimiter": "comma", "columns": 3, "rows": 3, "header": True}, title=None,
  headings=["name", "age", "city"], numbers={"plain": 3, "amounts": 0})
f("data.txt", "id\tname\tqty\n1\tbolt\t40\n2\tnut\t55\n",
  kind="table", table={"delimiter": "tab", "columns": 3, "rows": 2, "header": True}, headings=["id", "name", "qty"])
f("semi.dat", "Datum;Betrag;Zweck\n2026-01-03;12,50;Brot\n2026-01-04;3,10;Milch\n",
  kind="table", table={"delimiter": "semicolon", "columns": 3, "rows": 2, "header": True},
  dates={"count": 2, "earliest": "2026-01-03", "latest": "2026-01-04", "ambiguous_dates": 0, "months": ["2026-01"],
         "months_more": 0}, numbers={"plain": 2, "amounts": 0})
f("pipes.txt", "| a | b |\n|---|---|\n| 1 | 2 |\n| 3 | 4 |\n",
  kind="table", table={"delimiter": "pipe", "columns": 2, "rows": 2, "header": True}, headings=["a", "b"])
f("quoted.csv", 'name,note,amount\n"Ann","line one\nline two",$5\n"Bob","say ""hi""",$7\n',
  kind="table", table={"delimiter": "comma", "columns": 3, "rows": 2, "header": True}, lines=4,
  numbers={"plain": 0, "amounts": 2})
f("settings.yaml", "k,v,w\n1,2,3\n4,5,6\n", kind="table")  # content before the extension (K6 before K8)
f("ragged.tsv", "a\tb\tc\n1\t2\n3\n4\t5\t6\t7\n", kind="table", table=None)  # K8 by extension; no shape passes
f("one-col.csv", "name\nAnn\nBob\n", kind="table")  # c=1 fails K6; K8 .csv
f("empty.csv", "", kind="other-text", lines=0, bytes=0, title=None, scripts=[])  # K1 before K8

# --- structured ---------------------------------------------------------------------------------------------
f("feed", '{"a":1,"when":"2026-02-29"}\n{"a":2}\n', kind="structured", title=None, headings=["a", "when"],
  dates={"count": 0, "earliest": None, "latest": None, "ambiguous_dates": 0, "months": [], "months_more": 0},
  numbers={"plain": 5, "amounts": 0})
f("notes.json", "Dear Sam,\nThe hall is booked for Friday.\nBest, Ola\n", kind="structured")  # K8 by extension
f("doc.xml", '<?xml version="1.0"?><root><a>1</a><b/><a>2</a></root>', kind="structured", headings=["a", "b"],
  title=None)
f("config", "[core]\nname = test\nmode = fast\n", kind="source")  # by the rules K11 precedes K12

# --- logs ---------------------------------------------------------------------------------------------------
f("stack.txt", "2026-06-17 10:00:00 ERROR boom\n\tat org.example.Pump.run(Pump.java:10)\n\tat org.example.Main"
  ".main(Main.java:3)\n2026-06-17 10:00:01 INFO recovered\n", kind="log", title=None, lines=4)
f("syslog", "Jun 17 10:00:00 hub app: started\nJun 17 10:00:05 hub app: stopped\n", kind="log",
  dates={"count": 0, "earliest": None, "latest": None, "ambiguous_dates": 0, "months": [], "months_more": 0})
f("log-mixed.txt", "2026-01-01 boot\n2026-01-02 boot\nnote one\nnote two\nnote three\n", kind="list")

# --- source ---------------------------------------------------------------------------------------------------
f("run-me", "#!/bin/sh\necho hi\n", kind="source", title=None)
f("page.html", "<!doctype html><html><body><p>Hi</p></body></html>\n", kind="source")

# --- markdown -------------------------------------------------------------------------------------------------
f("front.md", "---\ntitle: X\n---\n# Real heading\ntext\n", kind="markdown", title="Real heading",
  headings=["Real heading"])
f("long-title.md", "# " + "a" * 119 + "é" + "z" * 10 + "\n", kind="markdown", title="a" * 119 + "e")
f("many-headings.md", "".join(f"# H{i % 14}\n\nx\n\n" for i in range(20)), kind="markdown",
  headings=[f"H{i}" for i in range(12)], title="H0")
f("months.md", "".join(f"- visit {2020 + (m // 12)}-{m % 12 + 1:02d}-15\n" for m in range(30)), kind="markdown",
  dates={"count": 30, "earliest": "2020-01-15", "latest": "2022-06-15", "ambiguous_dates": 0,
         "months": [f"{2020 + (m // 12)}-{m % 12 + 1:02d}" for m in range(6, 30)], "months_more": 6})

# --- prose, list, other ---------------------------------------------------------------------------------------
f("setext.txt", "Title\n=====\n\nBody text here, written as a sentence.\n", kind="prose", title="Title")
f("bad.xml.txt", "<p>Hello <b>world</b></p> trailing text\n", kind="prose")
f("leap.txt", "Due 2028-02-29 and 2027-02-29 and 2024-02-29.\n", kind="prose",
  dates={"count": 2, "earliest": "2024-02-29", "latest": "2028-02-29", "ambiguous_dates": 0,
         "months": ["2024-02", "2028-02"], "months_more": 0}, numbers={"plain": 3, "amounts": 0})
f("years.txt", "0000-01-01 9999-12-31 1000-01-01 0999-12-31\n", kind="other-text",
  dates={"count": 2, "earliest": "1000-01-01", "latest": "9999-12-31", "ambiguous_dates": 0,
         "months": ["1000-01", "9999-12"], "months_more": 0}, numbers={"plain": 6, "amounts": 0})
f("amounts.txt", "Paid £12.50, then $ 3, then 40 EUR, then EUR40, then ¥1,200 and 7 USD.\n", kind="prose",
  numbers={"plain": 0, "amounts": 5})
f("month-names.txt", "On 14th March 2026 and March 3, 2026 and 1 Sept 2025 and Sept 31, 2025 and 30 Feb 2024.\n",
  kind="prose", dates={"count": 3, "earliest": "2025-09-01", "latest": "2026-03-14", "ambiguous_dates": 0,
                       "months": ["2025-09", "2026-03"], "months_more": 0})
f("ambiguous.txt", "Meet 03/04/2026 or 4.5.2026 or 12-11-2025 or 13/13/2026 today.\n", kind="prose",
  dates={"count": 0, "earliest": None, "latest": None, "ambiguous_dates": 3, "months": [], "months_more": 0})
f("three-scripts.txt", "abc абв αβ\n", kind="prose",
  scripts=[{"script": "Cyrillic", "percent": 38}, {"script": "Latin", "percent": 38},
           {"script": "Greek", "percent": 25}])  # 3,3,2 of 8: rounding half up sums to 101
f("five-scripts.txt", "abcd абв αβ 漢 א\n", kind="prose",
  scripts=[{"script": "Latin", "percent": 36}, {"script": "Cyrillic", "percent": 27},
           {"script": "Greek", "percent": 18}])
f("tamil-list.txt", "அரிசி\nபருப்பு\nஉப்பு\nமிளகு\n", kind="list", scripts=[{"script": "Tamil", "percent": 100}],
  title="அரிசி")
f("arabic.txt", "هل الحديقة مفتوحة اليوم؟\n", kind="prose", scripts=[{"script": "Arabic", "percent": 100}])
f("emoji.txt", "\U0001F600\U0001F600\U0001F600 ok\n", kind="prose", scripts=[{"script": "Latin", "percent": 100}])
f("crlf-bom.txt", BOM + "one\r\ntwo\r\nthree\r\n", kind="list", lines=3, title="one")
f("blank.txt", "   \n\t\n  \n", kind="other-text", title=None, lines=3, scripts=[])
f("only-newline", "\n", kind="other-text", lines=1, title=None)
f("huge-numbers.txt", "Counts: 123456789012345678901234567890 and 1,234,567,890.12 and 99999999999999999999\n",
  kind="other-text", numbers={"plain": 3, "amounts": 0})
f("longline.txt", "word " * 60000 + "\n", kind="prose", lines=1)
f("mixed-shop.txt", "milk\nbread\nThe shop shuts at six, so go early.\neggs\nbutter\n", kind="list")
f("no-final-newline.txt", "first line\nsecond line", lines=2, kind="list")
f("cr-only.txt", "alpha\rbeta\rgamma\r", lines=3, kind="list")
f("nbsp-blank.txt", "  \n　\n", kind="other-text", title=None)
f("dates-many.txt", "".join(f"{1900 + y}-01-01\n" for y in range(100)), kind="log",
  dates={"count": 100, "earliest": "1900-01-01", "latest": "1999-01-01", "ambiguous_dates": 0,
         "months": [f"{1900 + y}-01" for y in range(76, 100)], "months_more": 76})


def main() -> None:
    out = Path(sys.argv[1])
    root = out / "root"
    root.mkdir(parents=True)
    expected = {}
    for path, text, expect in F:
        p = root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
        expected[path] = expect
    (out / "expected.json").write_text(json.dumps(expected, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {len(F)} files")


if __name__ == "__main__":
    main()
