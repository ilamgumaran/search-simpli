#!/usr/bin/env python3
"""S6-T28 Part 1, ruling 9: the proposed second question set ("which files"), its answers, and today's baseline.

    which_files.py FOLDER LABELS_JSON OUT_JSON

FOLDER is the judged folder (`scripts/gen_text_search_corpus.py`), LABELS_JSON the generator's kinds
(`generator_kinds.py`). Writes the proposed questions with their answer sets to OUT_JSON (a draft: Part 2 makes the
set with the generator and freezes it with digests, as the 181 are), and prints three baselines:

* today: no operation answers "which files" from what a file holds, so every question scores 0;
* `list_files` and the file name: what a caller can do today with the listing alone (a kind guessed from the
  extension; script, date and column questions cannot be asked);
* the profile prototype (`profile_v1.py`): what a `profile`-based answer would give under the note's rules
  (not an acceptance number: the rules were written before this set, and the set is not used to tune them).

The answers are made without the profile rules: a file's kind is the generator's (ruling 10's labels); "has Tamil
letters" is any code point in U+0B80..U+0BFF, "mostly Tamil" more Tamil code points than Latin letters; "mentions a
date in a month" is a match of any of the written shapes `YYYY-MM-DD`, `YYYY/MM/DD`, `D Month YYYY`, `Month D, YYYY`
(English month names, full or short) in that month; a column is a field of the header row the generator wrote.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import profile_v1  # noqa: E402

MONTHS = "jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?" \
         "|nov(?:ember)?|dec(?:ember)?"
MONTH_NUMBER = {m: k + 1 for k, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct",
                                                  "nov", "dec"])}


def months_mentioned(text: str) -> set[tuple[int, int]]:
    out = set()
    for m in re.finditer(r"\b(\d{4})[-/](\d{2})[-/]\d{2}\b", text):
        out.add((int(m.group(1)), int(m.group(2))))
    for m in re.finditer(r"\b\d{1,2}(?:st|nd|rd|th)? (" + MONTHS + r") (\d{4})\b", text, re.I):
        out.add((int(m.group(2)), MONTH_NUMBER[m.group(1)[:3].lower()]))
    for m in re.finditer(r"\b(" + MONTHS + r") \d{1,2}(?:st|nd|rd|th)?, (\d{4})\b", text, re.I):
        out.add((int(m.group(2)), MONTH_NUMBER[m.group(1)[:3].lower()]))
    return out


def header_columns(path: str, text: str) -> list[str]:
    lines = [line for line in text.splitlines() if line.strip()]
    if path.endswith(".tsv"):
        return [c.strip().lower() for c in lines[0].split("\t")]
    if path.endswith(".csv"):
        return [c.strip().lower() for c in lines[0].split(",")]
    for k, line in enumerate(lines[:-1]):
        s = line.strip()
        if s.startswith("|") and s.endswith("|") and re.fullmatch(r"\|(\s*:?-+:?\s*\|)+", lines[k + 1].strip()):
            return [c.strip().lower() for c in s[1:-1].split("|")]
    return []


def tamil_letters(text: str) -> tuple[int, int]:
    tamil = sum(1 for ch in text if 0x0B80 <= ord(ch) <= 0x0BFF)
    latin = sum(1 for ch in text if ch.isascii() and ch.isalpha())
    return tamil, latin


KIND_BY_EXTENSION = {".csv": "table", ".tsv": "table", ".log": "log", ".py": "source", ".js": "source",
                     ".sh": "source", ".css": "source", ".html": "source", ".json": "structured",
                     ".yaml": "structured", ".toml": "structured", ".xml": "structured", ".md": "markdown"}


def guessed_kind(path: str) -> str | None:
    if path.rsplit("/", 1)[-1] == "Makefile":
        return "source"
    return KIND_BY_EXTENSION.get(profile_v1.extension(path))


def questions() -> list[dict]:
    q = []
    for kind, words in (("table", "tables"), ("log", "logs"), ("source", "program source"),
                        ("structured", "structured data (JSON, YAML, TOML, XML)"), ("list", "lists of items"),
                        ("prose", "plain sentences")):
        q.append({"id": f"kind-{kind}", "type": "kind", "question": f"Which files are {words}?", "kind": kind,
                  "prefix": ""})
    q.append({"id": "kind-table-money", "type": "kind", "question": "Which files under home/money/ are tables?",
              "kind": "table", "prefix": "home/money/"})
    q.append({"id": "kind-log-toolshare", "type": "kind", "question": "Which files under toolshare/ are logs?",
              "kind": "log", "prefix": "toolshare/"})
    q.append({"id": "script-tamil-any", "type": "script", "question": "Which files have Tamil letters in them?",
              "mostly": False, "prefix": ""})
    q.append({"id": "script-tamil-mostly", "type": "script", "question": "Which files are written mostly in Tamil?",
              "mostly": True, "prefix": ""})
    q.append({"id": "script-tamil-home", "type": "script", "question": "Which files under home/ have Tamil letters?",
              "mostly": False, "prefix": "home/"})
    for year, month, words in ((2026, 3, "March 2026"), (2026, 7, "July 2026"), (2025, 12, "December 2025")):
        q.append({"id": f"date-{year}-{month:02d}", "type": "date",
                  "question": f"Which files mention a date in {words}?", "year": year, "month": month, "prefix": ""})
    q.append({"id": "date-2026-03-toolshare", "type": "date",
              "question": "Which files under toolshare/ mention a date in March 2026?", "year": 2026, "month": 3,
              "prefix": "toolshare/"})
    for column in ("date", "amount", "phone", "status"):
        q.append({"id": f"column-{column}", "type": "column", "question": f"Which files have a column named {column}?",
                  "column": column, "prefix": ""})
    return q


def truth(question: dict, files: dict[str, bytes], labels: dict) -> list[str]:
    out = []
    for path, data in files.items():
        if not path.startswith(question["prefix"]):
            continue
        text = data.decode("utf-8")
        t = question["type"]
        if t == "kind" and labels[path]["kind"] == question["kind"]:
            out.append(path)
        elif t == "script":
            tamil, latin = tamil_letters(text)
            if tamil and (not question["mostly"] or tamil > latin):
                out.append(path)
        elif t == "date" and (question["year"], question["month"]) in months_mentioned(text):
            out.append(path)
        elif t == "column" and labels[path]["kind"] == "table" and question["column"] in header_columns(path, text):
            out.append(path)
    return out


def by_listing(question: dict, files: dict[str, bytes]) -> list[str]:
    if question["type"] != "kind":
        return []
    return [p for p in files if p.startswith(question["prefix"]) and guessed_kind(p) == question["kind"]]


def by_profile(question: dict, records: dict[str, dict]) -> list[str]:
    out = []
    for path, r in records.items():
        if not path.startswith(question["prefix"]):
            continue
        t = question["type"]
        if t == "kind" and r["kind"] == question["kind"]:
            out.append(path)
        elif t == "script":
            names = [s["script"] for s in r["scripts"]]
            if "Tamil" in names and (not question["mostly"] or names[0] == "Tamil"):
                out.append(path)
        elif t == "date" and r["dates"]["count"]:
            start = f"{question['year']:04d}-{question['month']:02d}-01"
            end = f"{question['year']:04d}-{question['month']:02d}-31"
            if r["dates"]["earliest"] <= end and r["dates"]["latest"] >= start:
                out.append(path)
        elif t == "column" and r["table"] and r["table"]["header"] and \
                question["column"] in [h.lower() for h in r["headings"]]:
            out.append(path)
    return out


def score(got: list[str], want: list[str]) -> tuple[int, int, int, int]:
    g, w = set(got), set(want)
    return int(g == w), len(g & w), len(g), len(w)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    folder, labels_path, out_path = Path(argv[0]), Path(argv[1]), Path(argv[2])
    labels = json.loads(labels_path.read_text(encoding="utf-8"))["labels"]
    files = profile_v1.walk(folder)
    records = {r["path"]: r for r in profile_v1.folder_records(folder)}
    qs = questions()
    for q in qs:
        q["answer"] = truth(q, files, labels)
    out_path.write_text(json.dumps({"draft": True, "folder": "the judged folder (gen_text_search_corpus.py)",
                                    "questions": qs}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(qs)} questions; columns: exact set / found of answer (returned) per baseline")
    print(f"{'id':<24} {'answer':>6}  {'today':>12}  {'list_files+name':>16}  {'profile prototype':>18}")
    totals = {"listing": [0, 0, 0, 0], "profile": [0, 0, 0, 0]}
    misses = []
    for q in qs:
        want = q["answer"]
        a = score(by_listing(q, files), want)
        p_got = by_profile(q, records)
        b = score(p_got, want)
        for key, s in (("listing", a), ("profile", b)):
            for k in range(4):
                totals[key][k] += s[k]
        if not b[0]:
            misses.append((q["id"], sorted(set(p_got) - set(want)), sorted(set(want) - set(p_got))))
        print(f"{q['id']:<24} {len(want):>6}  {'0 / 0 (0)':>12}  {f'{a[0]} / {a[1]} ({a[2]})':>16}  "
              f"{f'{b[0]} / {b[1]} ({b[2]})':>18}")
    answers = sum(len(q["answer"]) for q in qs)
    for key, name in (("listing", "list_files+name"), ("profile", "profile prototype")):
        e, found, returned, _ = totals[key]
        print(f"{name}: exact sets {e} of {len(qs)}; recall {found}/{answers}; precision {found}/{returned}")
    print(f"today: exact sets 0 of {len(qs)} (no operation)")
    print("profile prototype, questions not answered exactly (extra | missing):")
    for qid, extra, missing in misses:
        print(f"  {qid}: extra {extra} | missing {missing}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
