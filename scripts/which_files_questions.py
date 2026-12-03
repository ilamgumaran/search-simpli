#!/usr/bin/env python3
"""The "which files" question set of `profile` (S6-T28 Part 2, plan step H4; CAP-27; ADR 0007 section 9; ruling P9).

A second judged set beside the 181 text-search questions (`fixtures/text-search/judgments.json`, untouched) and the
exact-string set of `scan`. Each question asks which files of the judged folder of S6-T22
(`scripts/gen_text_search_corpus.py`, its `corpus_sha256` checked) are of a kind, are written in a script, mention a
date in a month, or have a column of a name, optionally under a path prefix. Its answer is the exact set of paths.

**The answers are made here without the profile rules** (ADR 0007 section 9):

- `kind`: the kind the builder labelled each file with before the decision list ran
  (`docs/evidence/s6-t28/part1/generator-kinds.json`, committed in `5c3b422`; ruling 10's labels);
- `script`: "has Tamil letters" is any code point in U+0B80..U+0BFF; "mostly Tamil" is more such code points than
  ASCII letters;
- `date`: any match, in that month, of the written shapes `YYYY-MM-DD`, `YYYY/MM/DD`, `D Month YYYY` and
  `Month D, YYYY` (English month names, full or short; the day not checked);
- `column`: a field, lower-cased, of the header row the generator wrote, in a file labelled `table`.

**How a question is answered from profiles alone** (the `answer_rule` of each type, stated before the engine ran):
list the files under the prefix, take each file's `profile` record, and keep it when

- `kind`: `kind` equals the question's kind;
- `script`: `scripts` names the script (any of its three), or, for "mostly", names it first;
- `date`: `dates.months` holds the month;
- `column`: `table` is not null, `table.header` is true, and a lower-cased entry of `headings` equals the column.

The question ids, texts, requests and answers are frozen by one digest each
(`fixtures/text-search/which-files-digests.json`), written before the build's first scored run (ruling P9). The
questions and the rules have one author, so the score is weak evidence by itself.

Usage:

    python3 scripts/which_files_questions.py --write fixtures/text-search/which-files.json
    python3 scripts/which_files_questions.py --check fixtures/text-search/which-files.json
        # exit 1 when the file differs from what this script writes
    python3 scripts/which_files_questions.py --freeze fixtures/text-search/which-files-digests.json
    python3 scripts/which_files_questions.py --score fixtures/text-search/which-files.json RECORDS_JSONL
        # score profile records (one JSON record per line, every file of the folder) against the frozen answers
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import gen_text_search_corpus as corpus_mod  # noqa: E402

JUDGMENTS = ROOT / "fixtures" / "text-search" / "judgments.json"
LABELS = ROOT / "docs" / "evidence" / "s6-t28" / "part1" / "generator-kinds.json"

TYPES = {
    "kind": "the file's kind, as labelled before the rules ran",
    "script": "the letters a file is written in",
    "date": "a date in a month, in an unambiguous written shape",
    "column": "a table with a header field of that name",
}

ANSWER_RULES = {
    "kind": "record.kind == request.kind",
    "script": "request.script in [s.script for s in record.scripts] (mostly: record.scripts[0].script == request.script)",
    "date": "request.month in record.dates.months",
    "column": "record.table and record.table.header and request.column in [h.lower() for h in record.headings]",
}

MONTH_WORDS = ("jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?"
               "|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?")
MONTH_NUMBER = {m: k + 1 for k, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


def Q(qid: str, qtype: str, question: str, request: dict) -> dict:
    return {"id": qid, "type": qtype, "question": question, "request": request}


QUESTIONS = [
    Q("kind-table", "kind", "Which files are tables?", {"path_prefix": "", "kind": "table"}),
    Q("kind-log", "kind", "Which files are logs?", {"path_prefix": "", "kind": "log"}),
    Q("kind-source", "kind", "Which files are program source?", {"path_prefix": "", "kind": "source"}),
    Q("kind-structured", "kind", "Which files are structured data (JSON, YAML, TOML, XML)?",
      {"path_prefix": "", "kind": "structured"}),
    Q("kind-list", "kind", "Which files are lists of items?", {"path_prefix": "", "kind": "list"}),
    Q("kind-prose", "kind", "Which files are plain sentences?", {"path_prefix": "", "kind": "prose"}),
    Q("kind-table-money", "kind", "Which files under home/money/ are tables?",
      {"path_prefix": "home/money/", "kind": "table"}),
    Q("kind-log-toolshare", "kind", "Which files under toolshare/ are logs?",
      {"path_prefix": "toolshare/", "kind": "log"}),
    Q("script-tamil-any", "script", "Which files have Tamil letters in them?",
      {"path_prefix": "", "script": "Tamil", "mostly": False}),
    Q("script-tamil-mostly", "script", "Which files are written mostly in Tamil?",
      {"path_prefix": "", "script": "Tamil", "mostly": True}),
    Q("script-tamil-home", "script", "Which files under home/ have Tamil letters? (no-answer)",
      {"path_prefix": "home/", "script": "Tamil", "mostly": False}),
    Q("date-2026-03", "date", "Which files mention a date in March 2026?", {"path_prefix": "", "month": "2026-03"}),
    Q("date-2026-07", "date", "Which files mention a date in July 2026?", {"path_prefix": "", "month": "2026-07"}),
    Q("date-2025-12", "date", "Which files mention a date in December 2025?", {"path_prefix": "", "month": "2025-12"}),
    Q("date-2026-03-toolshare", "date", "Which files under toolshare/ mention a date in March 2026?",
      {"path_prefix": "toolshare/", "month": "2026-03"}),
    Q("column-date", "column", "Which files have a column named date?", {"path_prefix": "", "column": "date"}),
    Q("column-amount", "column", "Which files have a column named amount?", {"path_prefix": "", "column": "amount"}),
    Q("column-phone", "column", "Which files have a column named phone?", {"path_prefix": "", "column": "phone"}),
    Q("column-status", "column", "Which files have a column named status?", {"path_prefix": "", "column": "status"}),
]

NO_ANSWER = {"script-tamil-home"}


def months_mentioned(text: str) -> set[str]:
    out = set()
    for m in re.finditer(r"\b(\d{4})[-/](\d{2})[-/]\d{2}\b", text):
        out.add(f"{int(m.group(1)):04d}-{int(m.group(2)):02d}")
    for m in re.finditer(r"\b\d{1,2}(?:st|nd|rd|th)? (" + MONTH_WORDS + r") (\d{4})\b", text, re.I):
        out.add(f"{int(m.group(2)):04d}-{MONTH_NUMBER[m.group(1)[:3].lower()]:02d}")
    for m in re.finditer(r"\b(" + MONTH_WORDS + r") \d{1,2}(?:st|nd|rd|th)?, (\d{4})\b", text, re.I):
        out.add(f"{int(m.group(2)):04d}-{MONTH_NUMBER[m.group(1)[:3].lower()]:02d}")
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


def answer(question: dict, corpus: dict[str, bytes], labels: dict) -> list[str]:
    request = question["request"]
    out = []
    for path in sorted(corpus, key=lambda p: p.encode("utf-8")):
        if not path.startswith(request["path_prefix"]):
            continue
        text = corpus[path].decode("utf-8")
        t = question["type"]
        if t == "kind" and labels[path]["kind"] == request["kind"]:
            out.append(path)
        elif t == "script":
            tamil, latin = tamil_letters(text)
            if tamil and (not request["mostly"] or tamil > latin):
                out.append(path)
        elif t == "date" and request["month"] in months_mentioned(text):
            out.append(path)
        elif t == "column" and labels[path]["kind"] == "table" and request["column"] in header_columns(path, text):
            out.append(path)
    return out


def check_corpus(corpus: dict[str, bytes]) -> dict:
    recorded = json.loads(JUDGMENTS.read_text(encoding="utf-8"))["corpus"]
    digest = corpus_mod.corpus_digest(corpus)
    if digest != recorded["corpus_sha256"]:
        raise SystemExit(f"the judged folder changed: {digest} != {recorded['corpus_sha256']}")
    labels = json.loads(LABELS.read_text(encoding="utf-8"))
    if labels["corpus_sha256"] != digest or sorted(labels["labels"]) != sorted(corpus):
        raise SystemExit("the kind labels are not of this folder")
    return recorded


def questions_data() -> dict:
    corpus = corpus_mod.build_corpus()
    recorded = check_corpus(corpus)
    labels = json.loads(LABELS.read_text(encoding="utf-8"))["labels"]
    rows = []
    for q in QUESTIONS:
        row = dict(q)
        row["expect"] = {"files": answer(q, corpus, labels)}
        if (not row["expect"]["files"]) != (q["id"] in NO_ANSWER):
            raise SystemExit(f"{q['id']}: an answer was expected to be empty exactly for the no-answer question")
        rows.append(row)
    return {
        "schema": "which-files-v1",
        "pack": "text-search",
        "corpus": recorded,
        "labels": {"file": "docs/evidence/s6-t28/part1/generator-kinds.json", "commit": "5c3b422"},
        "conventions": {
            "files": "paths relative to the one root, ordered by bytes; the answer is the exact set",
            "answer_rules": ANSWER_RULES,
            "no_answer": sorted(NO_ANSWER),
            "frozen": "fixtures/text-search/which-files-digests.json holds a sha256 per question over id, type, "
                      "question, request and expect",
        },
        "types": {t: {"what": what, "questions": sum(1 for q in QUESTIONS if q["type"] == t)}
                  for t, what in TYPES.items()},
        "questions": rows,
    }


def render() -> str:
    return json.dumps(questions_data(), ensure_ascii=False, indent=2) + "\n"


FROZEN_FIELDS = ("id", "type", "question", "request", "expect")


def question_digest(row: dict) -> str:
    frozen = {key: row.get(key) for key in FROZEN_FIELDS}
    return hashlib.sha256(json.dumps(frozen, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def render_digests(data: dict) -> str:
    digests = {q["id"]: question_digest(q) for q in data["questions"]}
    return json.dumps({"schema": "which-files-digests-v1", "fields": list(FROZEN_FIELDS), "questions": digests},
                      indent=2) + "\n"


def by_profile(question: dict, records: list[dict]) -> list[str]:
    """The answer from profile records alone, by the type's `answer_rule`."""
    request = question["request"]
    out = []
    for r in records:
        if not r["path"].startswith(request["path_prefix"]):
            continue
        t = question["type"]
        if t == "kind":
            keep = r["kind"] == request["kind"]
        elif t == "script":
            names = [s["script"] for s in r["scripts"]]
            keep = (names[:1] == [request["script"]]) if request["mostly"] else request["script"] in names
        elif t == "date":
            keep = request["month"] in r["dates"]["months"]
        else:
            keep = bool(r["table"]) and r["table"]["header"] and request["column"] in [h.lower() for h in r["headings"]]
        if keep:
            out.append(r["path"])
    return sorted(out, key=lambda p: p.encode("utf-8"))


def score(data: dict, records: list[dict]) -> dict:
    rows = []
    for q in data["questions"]:
        got = by_profile(q, records)
        want = q["expect"]["files"]
        rows.append({"id": q["id"], "exact": got == want, "answer": len(want), "returned": len(got),
                     "extra": sorted(set(got) - set(want)), "missing": sorted(set(want) - set(got))})
    return {"exact": sum(1 for r in rows if r["exact"]), "questions": len(rows), "rows": rows}


def main(argv: list[str]) -> int:
    if len(argv) == 3 and argv[0] == "--score":
        data = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        records = [json.loads(line) for line in Path(argv[2]).read_text(encoding="utf-8").splitlines() if line]
        result = score(data, records)
        for r in result["rows"]:
            print(f"{r['id']:<24} {'exact' if r['exact'] else 'MISS':<5} answer {r['answer']:>3} returned "
                  f"{r['returned']:>3}" + ("" if r["exact"] else f" extra {r['extra']} missing {r['missing']}"))
        print(f"exact: {result['exact']} of {result['questions']}")
        return 0
    if len(argv) != 2 or argv[0] not in ("--write", "--check", "--freeze"):
        print(__doc__.split("Usage:")[1], file=sys.stderr)
        return 2
    target = Path(argv[1])
    if argv[0] == "--freeze":
        data = questions_data()
        target.write_text(render_digests(data), encoding="utf-8")
        print(f"wrote {target}: {len(data['questions'])} digests")
        return 0
    text = render()
    if argv[0] == "--write":
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(f"wrote {target}: {len(QUESTIONS)} questions")
        return 0
    if not target.is_file() or target.read_text(encoding="utf-8") != text:
        print(f"{target} differs from what scripts/which_files_questions.py writes", file=sys.stderr)
        return 1
    print(f"{target}: up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
