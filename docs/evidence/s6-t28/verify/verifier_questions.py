#!/usr/bin/env python3
"""S6-T28 verifier: 15 "which files" questions of the verifier's own on the judged folder (P9's weak evidence,
strengthened). Each question has (a) a ground truth computed here from the raw bytes by the verifier's own reading,
with no code from `profile.py` or `profile.zig`, and (b) an answer from the profiles alone (the engine's records, as
`searchd profile --json` gives them). Prints each question's score (exact or not) and every miss.

    python3 -I verifier_questions.py SEARCHD INDEX FOLDER

The questions were written before any answer was looked at; the ground-truth rules are stated beside each.
"""
import csv
import io
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

searchd, index, folder = sys.argv[1], sys.argv[2], Path(sys.argv[3])
files = json.loads(subprocess.run([searchd, "list-files", index, "--page-size", "1000", "--json"], capture_output=True,
                                  text=True, check=True).stdout)["files"]
P = {}
for f in files:
    P[f["path"]] = json.loads(subprocess.run([searchd, "profile", index, f["root_id"], f["path"], "--json"],
                                             capture_output=True, text=True, check=True).stdout)["profile"]
T = {p: (folder / p).read_bytes().decode("utf-8", "replace") for p in P}

MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                          "september", "october", "november", "december"])}
MON3 = {k[:3]: v for k, v in MONTHS.items()}
MON3["sept"] = 9


def month_no(word):
    w = word.lower().rstrip(".")
    return MONTHS.get(w) or MON3.get(w)


def human_dates(text):
    """Dates a reader would recognise with a year: ISO, slash ISO, '14 March 2026', '14th Mar 2026',
    'March 14, 2026', 'Mar 14 2026'. (year, month) pairs."""
    out = set()
    for y, m, d in re.findall(r"(?<![\d])(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?![\d])", text):
        if 1 <= int(m) <= 12 and 1 <= int(d) <= 31:
            out.add((int(y), int(m)))
    for d, mon, y in re.findall(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9}\.?),?\s+(\d{4})\b", text):
        if month_no(mon):
            out.add((int(y), month_no(mon)))
    for mon, d, y in re.findall(r"\b([A-Za-z]{3,9}\.?)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b", text):
        if month_no(mon):
            out.add((int(y), month_no(mon)))
    return out


def header_fields(path, text):
    """A table's column names as a reader sees them: the first row of a .csv/.tsv (csv module), or a pipe table's
    header row anywhere in a Markdown or text file."""
    names = []
    if path.endswith((".csv", ".tsv")):
        delim = "\t" if path.endswith(".tsv") else ","
        rows = list(csv.reader(io.StringIO(text), delimiter=delim))
        if rows:
            names += [c.strip().lower() for c in rows[0]]
    lines = text.splitlines()
    for i in range(len(lines) - 1):
        if lines[i].strip().startswith("|") and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            names += [c.strip().lower() for c in lines[i].strip().strip("|").split("|")]
    return names


def is_table_by_reading(path, text):
    lines = [l for l in text.splitlines() if l.strip()]
    if path.endswith((".csv", ".tsv")):
        return True
    pipe = sum(1 for l in lines if l.strip().startswith("|") and l.strip().endswith("|"))
    return bool(lines) and pipe / len(lines) >= 0.6


def letters(text):
    return [c for c in text if unicodedata.category(c)[0] in "LM"]


def tamil_share(text):
    ls = letters(text)
    return sum(1 for c in ls if "஀" <= c <= "௿") / len(ls) if ls else 0


STAMP = re.compile(r"^\s*[\[(]?(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}|\d{2}:\d{2}(:\d{2})?\s|[A-Z][a-z]{2} +\d{1,2} \d{2}:\d{2}|(INFO|WARN|WARNING|ERROR|DEBUG)\b)")
MONEY = re.compile(r"[£$€¥₹]\s?\d|\d\s?[£$€]|\b\d[\d,.]*\s(GBP|USD|EUR|INR)\b|\b(GBP|USD|EUR|INR)\s\d")
AMBIG = re.compile(r"(?<![\d/.-])\d{1,2}[/.-]\d{1,2}[/.-](\d{4}|\d{2})(?![\d/.-])")


def months_of(p):
    return set(P[p]["dates"]["months"])


def _json_ok(s):
    try:
        json.loads(s)
        return True
    except ValueError:
        return all(_one_json(l) for l in s.splitlines() if l.strip()) and len(s.splitlines()) > 1


def _one_json(line):
    try:
        json.loads(line)
        return True
    except ValueError:
        return False


Q = []


def q(qid, text, truth, answer):
    gt = {p for p in P if truth(p, T[p])}
    ans = {p for p in P if answer(p, P[p])}
    Q.append((qid, text, gt, ans))


q("v-kind-table", "Which files are tables?", lambda p, t: is_table_by_reading(p, t), lambda p, r: r["kind"] == "table")
q("v-script-tamil-main", "Which files are written mainly in Tamil?", lambda p, t: tamil_share(t) > 0.5,
  lambda p, r: bool(r["scripts"]) and r["scripts"][0]["script"] == "Tamil")
q("v-script-tamil-any", "Which files hold any Tamil at all?", lambda p, t: any("஀" <= c <= "௿" for c in t),
  lambda p, r: any(s["script"] == "Tamil" for s in r["scripts"]))
q("v-date-2026-03", "Which files mention a date in March 2026?", lambda p, t: (2026, 3) in human_dates(t),
  lambda p, r: "2026-03" in months_of(p))
q("v-date-2026-11", "Which files mention a date in November 2026?", lambda p, t: (2026, 11) in human_dates(t),
  lambda p, r: "2026-11" in months_of(p))
q("v-date-2025", "Which files mention a date in 2025?", lambda p, t: any(y == 2025 for y, m in human_dates(t)),
  lambda p, r: any(m.startswith("2025-") for m in months_of(p))
  or (r["dates"]["months_more"] > 0 and (r["dates"]["earliest"] or "9999") <= "2025-12-31"))
q("v-date-before-2026", "Which files mention a date before 2026?", lambda p, t: any(y < 2026 for y, m in human_dates(t)),
  lambda p, r: r["dates"]["earliest"] is not None and r["dates"]["earliest"] < "2026-01-01")
q("v-col-amount", "Which files have a column named 'amount'?", lambda p, t: "amount" in header_fields(p, t),
  lambda p, r: r["kind"] == "table" and "amount" in [h.strip().lower() for h in r["headings"]])
q("v-col-date", "Which files have a column named 'date'?", lambda p, t: "date" in header_fields(p, t),
  lambda p, r: r["kind"] == "table" and "date" in [h.strip().lower() for h in r["headings"]])
q("v-kind-log", "Which files are logs (most lines start with a time stamp or level)?",
  lambda p, t: (lambda ls: len(ls) >= 2 and sum(1 for l in ls if STAMP.match(l)) / len(ls) > 0.5)(
      [l for l in t.splitlines() if l.strip() and not l[:1].isspace()]),
  lambda p, r: r["kind"] == "log")
q("v-money", "Which files mention an amount of money?", lambda p, t: bool(MONEY.search(t)),
  lambda p, r: r["numbers"]["amounts"] > 0)
q("v-ambiguous", "Which files hold a date written ambiguously (03/04/2026)?", lambda p, t: bool(AMBIG.search(t)),
  lambda p, r: r["dates"]["ambiguous_dates"] > 0)
q("v-json", "Which files are JSON?",
  lambda p, t: (lambda s: bool(s) and s[0] in "{[" and _json_ok(s))(t.strip()),
  lambda p, r: r["kind"] == "structured" and p.endswith((".json", ".jsonl")))
q("v-source", "Which files are program source (code, scripts, style sheets, build files)?",
  lambda p, t: p.endswith((".py", ".js", ".sh", ".css", ".html")) or p.split("/")[-1] == "Makefile",
  lambda p, r: r["kind"] == "source")
q("v-cyrillic", "Which files are written in Cyrillic? (no answer)",
  lambda p, t: any("Ѐ" <= c <= "ӿ" for c in t), lambda p, r: any(s["script"] == "Cyrillic" for s in r["scripts"]))


exact = 0
for qid, text, gt, ans in Q:
    ok = gt == ans
    exact += ok
    print(f"{'EXACT' if ok else 'MISS '} {qid}: {text} truth {len(gt)} files, profiles {len(ans)}")
    for p in sorted(gt - ans):
        print(f"      missed: {p}  (kind {P[p]['kind']}, scripts {P[p]['scripts']}, months {P[p]['dates']['months'][:6]}"
              f" more {P[p]['dates']['months_more']}, headings {P[p]['headings'][:6]})")
    for p in sorted(ans - gt):
        print(f"      extra:  {p}  (kind {P[p]['kind']}, scripts {P[p]['scripts']}, months {P[p]['dates']['months'][:6]})")
print(f"SCORE {exact} of {len(Q)} exact")
