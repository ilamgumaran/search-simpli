#!/usr/bin/env python3
"""Score `searchd` on the 58 local-context cases (S7-T2): scope, filters, coverage, large files, names against bodies.

    local_context_score.py --searchd PATH --scratch DIR --out-json RUN.json --out-md RUN.md
                           [--cases fixtures/local-context/cases.json] [--top-k 10]
                           [--search-field both] [--engine-label TEXT] [--reveal-held-out]

DIR must not exist or must be empty. The scorer writes S7-T1's generated folder to DIR/folder (planned modification
times, two files at mode 000, two large files; the permissions are restored when the run ends, also when it fails)
and two indexes: DIR/index-apply (the folder fed through `searchd apply`) and DIR/index-walk (`searchd index`).
Nothing is emulated: a request the engine's surface cannot say is "not expressible" and scores as not answered.

Three surfaces, each asked two ways (the scorer's one table of what each surface can say is SUPPORT below):

- `direct` (no index, the command line): `searchd search FOLDER QUERY --evidence --search-field F --top-k K` and
  `searchd scan --folder FOLDER PATTERN --json [--path-prefix P]`.
- `index` (the tool protocol): one `searchd serve DIR/index-apply` per run; `search_knowledge` with
  `retrieval_mode: lexical`, `search_field` and `top_k` (and `path_prefix`), and `scan` (and `path_prefix`). The
  index is fed by `apply` with the planned times, no time for the five no-time files, `retain_source` true, and
  without `club/photos/slipway.bin` (a host that follows the engine's rule for extensions does not send it). The
  root `r-club` prefixes returned paths and the `path_prefix` of `search_knowledge` (not of `scan`); the scorer
  strips the prefix before comparing.
- `walk` (the tool protocol): the same on an index made by `searchd index` (root `r-legacy`, no prefix; the
  no-time files are recorded as 1 Jan 2000).

`as asked` sends the case's `request` with exactly the scope it names; a scope key a surface cannot say makes the case
not expressible. `nearest today` drops the keys the surface cannot say and keeps the rest (a `file` scope is sent as a
`path_prefix` equal to the file's path where a prefix can be sent, as it is in both columns: exact for this folder,
which has no file whose path begins with another file's path).

How a case is scored is in cases.json's `conventions`; RULES below names each key beside the function that applies it.
Only the `request`'s query is sent. Paths are compared after NFC; the two normalization cases are also scored with
byte-exact paths. The output holds no time, no absolute path and no host name. Rows are written for tuning cases only;
held-out cases are counts (`--reveal-held-out` writes their rows to a separate file).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import gen_local_context_corpus as gen  # noqa: E402
import local_context_cases as cases_mod  # noqa: E402

SCHEMA = "local-context-score-v1"
CASES_SCHEMA = "local-context-cases-v1"
DEFAULT_CASES = ROOT / "fixtures" / "local-context" / "cases.json"
BUDGETS = (6000, 4096)
CALL_TIMEOUT_S = 300
SERVE_TIMEOUT_S = 600
SURFACES = ("direct", "index", "walk")
MODES = ("asked", "nearest")
APPLY_ROOT = "r-club"
SKIPPED_BY_RULE = "club/photos/slipway.bin"  # not sent to `apply`: the engine skips a program file by its extension
NORMALIZATION_CASES = ("two-scripts-01", "two-scripts-04")
# Held-out cases of `cases.json` whose baseline outcome was exposed by draft tables while this scorer was being built, before
# anything was merged; they are scored, tabulated and published with the tuning cases (ruling 37, extended by ruling 49);
# `cases.json` is not changed. This is the one list. By group: two cases of the large-file and the normalization shape (rulings
# 28 and 37); the two unsearchable-part cases of `incomplete`; the one navigation case; the two `file`-scope cases.
SEEN_HELD_OUT = ("large-file-02", "two-scripts-04",
                 "incomplete-02", "incomplete-03",
                 "name-vs-body-03",
                 "one-file-02", "one-file-03")
WITHHOLD_UNDER = 3  # ruling 29: a held-out denominator of 1 or 2 is withheld
SCOPE_KEYS = ("file", "path_prefix", "kind", "mtime_from", "mtime_to")

# What each surface can say, per operation: scope key -> how it is sent. A key not listed is not expressible there
# (found by calls, S7-T2's report: `unknown flag` on the command line, `Invalid params: unknown field` on the tools).
# `file` is sent as a prefix equal to the file's path (shown by a call to select exactly that file).
SUPPORT = {
    ("direct", "search"): {"path_prefix": "the folder argument"},  # `search FOLDER/PREFIX` (ruling 26)
    ("direct", "scan"): {"path_prefix": "--path-prefix", "file": "--path-prefix"},
    ("tool", "search"): {"path_prefix": "path_prefix", "file": "path_prefix"},
    ("tool", "scan"): {"path_prefix": "path_prefix", "file": "path_prefix"},
}

# The reason table (ruling 14): the engine's word -> the cases' `why` it can be compared with. `not_text` has no word
# of its own: the engine says `unreadable`, which is recorded as "coarser". The other words map to no case value.
WORD_TO_WHY = {"too_large": "too_large", "unreadable": "unreadable"}
WHY_TO_WORD = {"too_large": "too_large", "unreadable": "unreadable", "not_text": "unreadable"}
UNMAPPED_WORDS = ("not_read", "pending", "budget_exhausted", "not_retained")

# Which function applies each key of cases.json's `conventions` (a test compares the keys and the names).
RULES = {
    "lines": "split_lines",
    "parts": "score_case",
    "keys": None,       # a check of the cases' own tests, not of an answer
    "rows": "search_match",
    "split": None,      # how cases are divided: read from each case's `split`
    "no_leak": None,    # a test of the cases
    "coverage": None,   # computed by the cases' script; the scorer reads it
    "navigation": "navigation_met",
    "must_not_cite": "cited_forbidden",
    "scope": "plan_request",
    "search_match": "search_match",
    "negative_met": "negative_met",
    "incomplete_no_hold": "unsearchable_parts",
    "unsearchable_reported": "truthfully_incomplete_parts",
    "not_filterable_cited": "cited_not_filterable",
    "scan": "scan_match",
    "paths": "same_path",
    "frozen": None,     # a test of the cases
}

split_lines = cases_mod.split_lines


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


# ----------------------------------------------------------------------------------------------------------------
# What is asked
# ----------------------------------------------------------------------------------------------------------------

def surface_kind(surface: str) -> str:
    return "direct" if surface == "direct" else "tool"


def plan_request(surface: str, request: dict, mode: str) -> dict:
    """conventions `scope`: what to send for a request on a surface, in one of the two modes.

    Returns {expressible, prefix, dropped, sent}: `prefix` is the path_prefix sent (a file scope becomes the
    file's path), `dropped` the scope keys not sent, `sent` the keys that were."""
    scope = request.get("scope") or {}
    table = SUPPORT[(surface_kind(surface), request["op"])]
    sent = [k for k in SCOPE_KEYS if k in scope and k in table]
    dropped = [k for k in SCOPE_KEYS if k in scope and k not in table]
    if mode == "asked" and dropped:
        return {"expressible": False, "prefix": None, "dropped": dropped, "sent": sent}
    prefix = None
    if "path_prefix" in sent:
        prefix = scope["path_prefix"]
    if "file" in sent:
        prefix = scope["file"]
    if surface == "direct" and request["op"] == "search" and "file" in dropped and "path_prefix" not in sent:
        # the command line takes a folder, not a file (`not a folder`, exit 2): the nearest request is the parent
        prefix = scope["file"].rsplit("/", 1)[0] + "/" if "/" in scope["file"] else None
    return {"expressible": True, "prefix": prefix, "dropped": dropped, "sent": sent}


# ----------------------------------------------------------------------------------------------------------------
# Reading an answer into units
# ----------------------------------------------------------------------------------------------------------------

def empty_reported() -> dict:
    return {"counts": {}, "unreasoned": False, "paths": [], "not_filterable": 0}


def strip_root(path: str, root_prefix: str) -> str:
    """The root's id prefixes the paths an index with a host root returns (`r-club/club/...`); remove it."""
    if root_prefix and path.startswith(root_prefix):
        return path[len(root_prefix):]
    return path


def search_units(result: dict, root_prefix: str) -> list[dict]:
    """The returned passages in order, from `results` (the tool envelope) or `evidence` (the older one)."""
    if "results" in result:
        rows = [dict(r.get("citation") or {}, content=r.get("content", "")) for r in result["results"]]
    elif "evidence" in result:
        rows = result["evidence"]
    else:
        raise ValueError("an evidence envelope with neither results nor evidence")
    units = []
    for r in rows:
        content = r.get("content", "") or ""
        units.append({"path": strip_root(r["path"], root_prefix), "start_line": r.get("start_line"),
                      "end_line": r.get("end_line"), "line": None, "text": content,
                      "bytes": len(content.encode("utf-8"))})
    return units


def scan_units(result: dict, root_prefix: str) -> list[dict]:
    units = []
    for h in result.get("hits", []):
        text = h.get("text", "")
        units.append({"path": strip_root(h["path"], root_prefix), "start_line": None, "end_line": None,
                      "line": h["line"], "text": text, "truncated": bool(h.get("text_truncated")),
                      "bytes": len(text.encode("utf-8")) + 1})
    return units


SEARCH_LINE = re.compile(r"searchd: search: (\d+) files not searched \(too_large=(\d+) unreadable=(\d+) "
                         r"budget_exhausted=(\d+) not_read=(\d+)\)")


def reported_from_search_stderr(stderr: str) -> dict:
    """Direct `search`: one stderr line, counts only, whole folder, only when there are any."""
    out = empty_reported()
    m = SEARCH_LINE.search(stderr)
    if m:
        for word, n in zip(("too_large", "unreadable", "budget_exhausted", "not_read"), m.groups()[1:]):
            if int(n):
                out["counts"][word] = int(n)
    return out


def reported_from_scan(result: dict) -> dict:
    """`scan` (a command's --json or the tool): `not_scanned` per reason, `pending_files`, `not_read` by kind."""
    out = empty_reported()
    for word, n in (result.get("not_scanned") or {}).items():
        if n:
            out["counts"][word] = n
    if result.get("pending_files"):
        out["counts"]["pending"] = result["pending_files"]
    nr = result.get("not_read")
    if isinstance(nr, dict) and sum(nr.values()):
        out["counts"]["not_read"] = sum(nr.values())
    return out


def reported_from_tool_search(result: dict) -> dict:
    """The tool `search_knowledge`: `truncated` (a file in scope not indexed in full; no reason, no count, no path)
    and `pending_files` (a count)."""
    out = empty_reported()
    out["unreasoned"] = bool(result.get("truncated"))
    if result.get("pending_files"):
        out["counts"]["pending"] = result["pending_files"]
    return out


def distinct_paths(units: list[dict]) -> list[str]:
    seen: list[str] = []
    for u in units:
        if u["path"] not in seen:
            seen.append(u["path"])
    return seen


# ----------------------------------------------------------------------------------------------------------------
# Scoring one answer (conventions)
# ----------------------------------------------------------------------------------------------------------------

def same_path(a: str, b: str, exact: bool = False) -> bool:
    """conventions `paths`: compared after NFC (the stated rule), or byte for byte when `exact`."""
    return a == b if exact else nfc(a) == nfc(b)


def search_match(unit: dict, alt: dict, exact: bool = False) -> bool:
    """conventions `search_match` (and `rows`: the alternative is the row alone): the same path, the passage
    starts at or before the range's first line and ends at or after its last."""
    if unit["start_line"] is None or unit["end_line"] is None or unit.get("line") is not None:
        return False
    return (same_path(unit["path"], alt["path"], exact) and unit["start_line"] <= alt["start_line"]
            and alt["end_line"] <= unit["end_line"])


def scan_match(unit: dict, alt: dict, exact: bool = False) -> bool:
    """conventions `scan`: an equal path and a line in the range."""
    return (unit.get("line") is not None and same_path(unit["path"], alt["path"], exact)
            and alt["start_line"] <= unit["line"] <= alt["end_line"])


def within_budget(units: list[dict], budget: int) -> list[dict]:
    """Units taken in order until their bytes pass the budget; one that would cross it is not counted (nor any
    after it): whole cited units only."""
    taken, used = [], 0
    for u in units:
        if used + u["bytes"] > budget:
            break
        used += u["bytes"]
        taken.append(u)
    return taken


def part_held(part: list[dict], units: list[dict], op: str, exact: bool = False) -> bool:
    match = scan_match if op == "scan" else search_match
    return any(match(u, alt, exact) for u in units for alt in part)


def unsearchable_parts(case: dict, held: list[bool]) -> list[dict] | None:
    """conventions `incomplete_no_hold` (ruling 32): a part not held is excused only if EVERY file that could answer
    it (every alternative of the part) is in coverage.files with holds_answer true; a coverage entry with
    holds_answer false changes nothing. Returns the entries of every alternative of every part not held, or None
    when some alternative of a part not held is a file that is searchable (nothing excuses that part)."""
    files = {nfc(f["path"]): f for f in case["coverage"]["files"] if f.get("holds_answer")}
    out = []
    for part, ok in zip(case["parts"], held):
        if ok:
            continue
        entries = [files.get(nfc(alt["path"])) for alt in part]
        if not entries or any(e is None for e in entries):
            return None
        out.extend(entries)
    return out


def truthfully_incomplete_parts(entries: list[dict], reported: dict, level: str) -> bool:
    """conventions `unsearchable_reported`: every part not held lies in a file the answer reports as not searched,
    whatever word it uses. At `count` level the answer reports at least one file for the mapped reason of that
    file's `why`; at `path` level it names the file."""
    if not entries:
        return False
    for e in entries:
        if level == "path":
            if nfc(e["path"]) not in {nfc(p["path"]) for p in reported["paths"]}:
                return False
        elif not reported["counts"].get(WHY_TO_WORD[e["why"]]):
            return False
    return True


def cited_forbidden(case: dict, units: list[dict], exact: bool = False) -> bool:
    """conventions `must_not_cite`: any citation of a forbidden path within the budget fails the case."""
    bad = {nfc(p) for p in case["must_not_cite"]}
    return any(nfc(u["path"]) in bad for u in units)


def cited_not_filterable(case: dict, units: list[dict]) -> bool:
    """conventions `not_filterable_cited`: in a time-bound case, a passage from a file with no known time fails it."""
    bad = {nfc(p) for p in case["coverage"]["not_filterable"]}
    return any(nfc(u["path"]) in bad for u in units)


def negative_met(units: list[dict]) -> bool:
    """conventions `negative_met`: met when no passage is returned (what is said about coverage is apart)."""
    return not units


def navigation_met(case: dict, answer_units: list[dict], budget_units: list[dict]) -> bool:
    """conventions `navigation`: a case with no parts and a navigation path is met when that path is among the first
    three distinct paths of the answer and no must_not_cite path is cited; the navigation file's own passages count
    neither for nor against."""
    first3 = [nfc(p) for p in distinct_paths(answer_units)[:3]]
    named = any(nfc(n) in first3 for n in case["navigation"])
    others = [u for u in budget_units if nfc(u["path"]) not in {nfc(n) for n in case["navigation"]}]
    return named and not cited_forbidden(case, others)


def part_in_unsearchable(case: dict) -> bool:
    """A case with a part whose answer lies (in one alternative) in an unsearchable file that holds the answer."""
    held = {nfc(f["path"]) for f in case["coverage"]["files"] if f.get("holds_answer")}
    return any(nfc(alt["path"]) in held for part in case["parts"] for alt in part)


def is_navigation(case: dict) -> bool:
    return not case["parts"] and bool(case["navigation"]) and not case["negative"]


def first_index(units: list[dict], paths: set[str]) -> int | None:
    return next((i for i, u in enumerate(units) if nfc(u["path"]) in paths), None)


def compare(expected: int, reported: int) -> str:
    return "equal" if reported == expected else ("fewer" if reported < expected else "more")


def coverage_facts(case: dict, reported: dict) -> dict:
    """Coverage said, for every case, apart from "met" (ruling 3 and 13): by path and by count."""
    files = case["coverage"]["files"]
    said = sum(reported["counts"].values()) + (1 if reported["unreasoned"] else 0)
    out = {"unmapped": sorted(w for w in UNMAPPED_WORDS if reported["counts"].get(w)),
           "unreasoned": reported["unreasoned"], "said_anything": said > 0,
           "not_filterable_reported": reported["not_filterable"]}
    if not files:
        out.update(paths=None, counts=None, reasons=None, false_alarm=said > 0)
        return out
    named = [f for f in files if nfc(f["path"]) in {nfc(p["path"]) for p in reported["paths"]}]
    out["paths"] = "all" if len(named) == len(files) else ("some" if named else "none")
    out["counts"] = {w: compare(sum(1 for f in files if WHY_TO_WORD[f["why"]] == w), reported["counts"].get(w, 0))
                     for w in ("too_large", "unreadable")}
    reasons = {}
    for f in files:
        word = WHY_TO_WORD[f["why"]]
        if not reported["counts"].get(word):
            kind = ("differs" if sum(reported["counts"].values()) else
                    ("no_reason" if reported["unreasoned"] else "unreported"))
        else:
            kind = "coarser" if f["why"] == "not_text" else "agrees"
        reasons[kind] = reasons.get(kind, 0) + 1
    out["reasons"] = reasons
    out["false_alarm"] = None
    return out


def score_case(case: dict, answer: dict | None, request_plan: dict, exact_ids=NORMALIZATION_CASES) -> dict:
    """One case, from one answer ({op, units, reported, error}); `answer` None when the request is not expressible."""
    op = case["request"]["op"]
    parts = case["parts"]
    row = {"id": case["id"], "family": case["family"], "subtype": case["subtype"], "split": case["split"],
           "op": op, "expressible": request_plan["expressible"], "dropped": request_plan["dropped"],
           "has_parts": bool(parts), "is_navigation": is_navigation(case), "is_negative": case["negative"],
           "has_must_not": bool(case["must_not_cite"]), "time_bound": bool(case["coverage"]["not_filterable"])
           or any(k in case["request"].get("scope", {}) for k in ("mtime_from", "mtime_to")),
           "cov_files": len(case["coverage"]["files"]), "part_unsearchable": part_in_unsearchable(case)}
    if answer is None or answer.get("error"):
        # not expressible, or the request ended in an error (ruling 31): never met, never "no false support"
        row.update(returned=0, error=None if answer is None else answer["error"], top_paths=[])
        for b in BUDGETS:
            row.update({f"answered_{b}": False, f"truthfully_incomplete_count_{b}": False, f"truthfully_incomplete_path_{b}": False,
                        f"forbidden_{b}": False, f"forbidden_first_{b}": False, f"not_filterable_cited_{b}": False,
                        f"navigation_{b}": False, f"negative_met_{b}": False,
                        f"met_by_path_{b}": False, f"met_by_count_{b}": False})
        row["coverage"] = None
        return row
    units, reported = answer["units"], answer["reported"]
    row.update(returned=len(units), error=answer.get("error"), top_paths=distinct_paths(units)[:3])
    forbidden = {nfc(p) for p in case["must_not_cite"]}
    answer_paths = {nfc(alt["path"]) for part in parts for alt in part}
    if is_navigation(case):
        answer_paths |= {nfc(n) for n in case["navigation"]}  # ruling 30: the navigation file is the answer
    for b in BUDGETS:
        taken = within_budget(units, b)
        held = [part_held(part, taken, op) for part in parts]
        answered = bool(parts) and all(held)
        entries = unsearchable_parts(case, held) if parts and not answered else None
        t_count = bool(entries) and truthfully_incomplete_parts(entries, reported, "count")
        t_path = bool(entries) and truthfully_incomplete_parts(entries, reported, "path")
        bad = cited_forbidden(case, taken)
        nf = cited_not_filterable(case, taken)
        first_bad = first_index(units, forbidden)
        first_good = first_index(units, answer_paths)
        row[f"answered_{b}"] = answered
        row[f"truthfully_incomplete_count_{b}"] = t_count
        row[f"truthfully_incomplete_path_{b}"] = t_path
        row[f"forbidden_{b}"] = bad
        row[f"forbidden_first_{b}"] = first_bad is not None and (first_good is None or first_bad < first_good)
        row[f"not_filterable_cited_{b}"] = nf
        nav = navigation_met(case, units, taken) if is_navigation(case) else False
        neg = negative_met(units) if case["negative"] else False
        row[f"navigation_{b}"] = nav
        row[f"negative_met_{b}"] = neg
        if case["negative"]:
            met_path = met_count = neg
        elif is_navigation(case):
            met_path = met_count = nav
        else:
            met_path = (answered or t_path) and not bad and not nf
            met_count = (answered or t_path or t_count) and not bad and not nf
        row[f"met_by_path_{b}"] = bool(met_path)
        row[f"met_by_count_{b}"] = bool(met_count)
    if case["id"] in exact_ids:
        for b in BUDGETS:
            taken = within_budget(units, b)
            row[f"answered_exact_{b}"] = bool(parts) and all(part_held(p, taken, op, True) for p in parts)
    row["coverage"] = coverage_facts(case, reported)
    return row


# ----------------------------------------------------------------------------------------------------------------
# Citation validity
# ----------------------------------------------------------------------------------------------------------------

def block(lines: list[str]) -> str:
    out = [ln.rstrip("\r") for ln in lines]
    while out and not out[0].strip():
        out.pop(0)
    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out)


def citation_problem(unit: dict, file_lines: list[str] | None) -> str | None:
    """The cited lines, read back from the folder, are the passage's text; None when they are."""
    if file_lines is None:
        return "file cannot be read back"
    if unit.get("line") is not None:
        n = unit["line"]
        if not 1 <= n <= len(file_lines):
            return "line outside the file"
        line = file_lines[n - 1]
        ok = line.startswith(unit["text"]) if unit.get("truncated") else line == unit["text"]
        return None if ok else "scan line differs from the file's line"
    if unit["start_line"] is None:
        return None  # a file-name match: no lines to read back
    s, e = unit["start_line"], unit["end_line"]
    if not 1 <= s <= e <= len(file_lines):
        return "lines outside the file"
    return None if block(file_lines[s - 1:e]) == block(unit["text"].split("\n")) else "text differs from the cited lines"


class FolderReader:
    """Lines of the files of the written folder, read back from disk (conventions `lines`), cached."""

    def __init__(self, folder: Path, paths):
        self.folder = Path(folder)
        self.by_nfc = {nfc(p): p for p in paths}
        self.cache: dict[str, list[str] | None] = {}

    def lines(self, path: str) -> list[str] | None:
        real = self.by_nfc.get(nfc(path))
        if real is None:
            return None
        if real not in self.cache:
            try:
                data = (self.folder / real).read_bytes()
                self.cache[real] = split_lines(data.decode("utf-8", "replace"))
            except OSError:
                self.cache[real] = None
        return self.cache[real]


# ----------------------------------------------------------------------------------------------------------------
# Tallies
# ----------------------------------------------------------------------------------------------------------------

def tally(rows: list[dict], with_exact: bool = False) -> dict:
    """Counts over the rows of one group (a family, a sub-type, a total)."""
    t = {"n": len(rows)}

    def count(key, test):
        t[key] = sum(1 for r in rows if test(r))

    count("expressible", lambda r: r["expressible"])
    count("not_expressible", lambda r: not r["expressible"])
    count("with_parts", lambda r: r["has_parts"])
    count("navigation_cases", lambda r: r["is_navigation"])
    count("negative_cases", lambda r: r["is_negative"])
    count("negative_asked", lambda r: r["is_negative"] and r["expressible"] and not r.get("error"))
    count("false_support", lambda r: r["is_negative"] and r["expressible"] and r["returned"] > 0)
    count("must_not_cases", lambda r: r["has_must_not"])
    count("holds_cases", lambda r: r["part_unsearchable"])
    count("time_bound", lambda r: r["time_bound"])
    count("errors", lambda r: bool(r.get("error")))
    for b in BUDGETS:
        count(f"answered_{b}", lambda r, b=b: r[f"answered_{b}"])
        count(f"truthfully_incomplete_count_{b}", lambda r, b=b: r[f"truthfully_incomplete_count_{b}"])
        count(f"truthfully_incomplete_path_{b}", lambda r, b=b: r[f"truthfully_incomplete_path_{b}"])
        count(f"forbidden_{b}", lambda r, b=b: r[f"forbidden_{b}"])
        count(f"forbidden_first_{b}", lambda r, b=b: r[f"forbidden_first_{b}"])
        count(f"not_filterable_cited_{b}", lambda r, b=b: r[f"not_filterable_cited_{b}"])
        count(f"navigation_{b}", lambda r, b=b: r[f"navigation_{b}"])
        count(f"met_by_path_{b}", lambda r, b=b: r[f"met_by_path_{b}"])
        count(f"met_by_count_{b}", lambda r, b=b: r[f"met_by_count_{b}"])
    for b in BUDGETS:
        key = f"answered_exact_{b}"
        if with_exact and any(key in r for r in rows):
            count(key, lambda r, key=key: r.get(key, False))
    cov = [r for r in rows if r["coverage"] and r["coverage"]["paths"] is not None]
    t["coverage_cases"] = len(cov)
    for level in ("all", "some", "none"):
        t[f"paths_{level}"] = sum(1 for r in cov if r["coverage"]["paths"] == level)
    for word in ("too_large", "unreadable"):
        for cmp in ("equal", "fewer", "more"):
            t[f"count_{word}_{cmp}"] = sum(1 for r in cov if r["coverage"]["counts"][word] == cmp)
    for kind in ("agrees", "coarser", "differs", "no_reason", "unreported"):
        t[f"reason_{kind}"] = sum(r["coverage"]["reasons"].get(kind, 0) for r in cov)
    clean = [r for r in rows if r["coverage"] and r["coverage"]["paths"] is None]
    t["no_unsearchable_cases"] = len(clean)
    t["false_alarm"] = sum(1 for r in clean if r["coverage"]["false_alarm"])
    t["unreasoned_cases"] = sum(1 for r in rows if r["coverage"] and r["coverage"]["unreasoned"])
    t["said_anything"] = sum(1 for r in rows if r["coverage"] and r["coverage"]["said_anything"])
    t["not_filterable_reported"] = sum(r["coverage"]["not_filterable_reported"] for r in rows if r["coverage"])
    for word in UNMAPPED_WORDS:
        t[f"unmapped_{word}"] = sum(1 for r in rows if r["coverage"] and word in r["coverage"]["unmapped"])
    return t


SINGLE_SUBTYPES = (("one-file", "heading"), ("path-prefix", "boundary"), ("time-range", "without"),
                   ("incomplete", "not_text"), ("negative", "unscoped"), ("large-file", "under-cap"),
                   ("two-scripts", "latin-query"))


DENOMINATORS = (  # (the cells, the key of the count of the cases they apply to), ruling 38; the document prints it for tuning
    ("answered_*", "with_parts", "cases with parts"),
    ("truthfully_incomplete_*", "holds_cases", "cases with a part whose answer lies in an unsearchable file"),
    ("forbidden_*", "must_not_cases", "cases with a must-not-cite path"),
    ("navigation_*", "navigation_cases", "navigation cases"),
    ("false_support", "negative_asked", "negative cases sent and not errored"),
    ("not_filterable_cited_*, not_filterable_reported", "time_bound", "time-bound cases"),
    ("paths_*, count_*, reason_*", "coverage_cases", "cases with an unsearchable file in scope"),
    ("false_alarm", "no_unsearchable_cases", "cases with no unsearchable file in scope"),
    ("every other count", "n", "all cases"),
)



# Held-out publication (rulings 42 and 43): the held-out object has exactly these keys, and `covered` / `withheld` when set.
HELD_OUT_KEYS = ("n", "not_expressible", "answered_6000", "answered_4096", "forbidden_6000", "covered")
HELD_OUT_OPTIONAL = ("withheld", "withheld_reason")
PUBLISHED = {"answered": ("answered_6000", "answered_4096"), "forbidden": ("forbidden_6000",)}
APPLIES = {"answered": lambda r: r["has_parts"], "forbidden": lambda r: r["has_must_not"]}


def covered_sets(rows: list[dict]) -> dict:
    """For each published metric, the ids of the held-out cases a number of this configuration covers: the cases the metric
    applies to that can be sent in this way. From the cases and the request table alone, never from an answer."""
    held = [r for r in rows if r["split"] != "tuning"]
    return {m: {r["id"] for r in held if applies(r) and r["expressible"]} for m, applies in APPLIES.items()}


def withheld_cells(rows_by_config: dict) -> dict:
    """Rulings 43 and 48, the one function. For every published held-out metric: a cell covering 1 or 2 cases is withheld;
    and between any two published cells of the same metric (across ways, surfaces and settings) if the cases one covers and
    the other does not number 1 or 2, in either direction, the cell with the smaller covered set is withheld (both, if the
    sets are the same size), so no subtraction of two published cells isolates 1 or 2 held-out cases. Returns
    {configuration: set of metrics withheld}."""
    cov = {k: covered_sets(rows) for k, rows in rows_by_config.items()}
    out = {k: set() for k in rows_by_config}
    for metric in APPLIES:
        for k in cov:
            if 1 <= len(cov[k][metric]) < WITHHOLD_UNDER:
                out[k].add(metric)
        changed = True
        while changed:
            changed = False
            for a in cov:
                for b in cov:
                    if a >= b or metric in out[a] or metric in out[b]:
                        continue
                    sa, sb = cov[a][metric], cov[b][metric]
                    if 1 <= len(sa - sb) < WITHHOLD_UNDER or 1 <= len(sb - sa) < WITHHOLD_UNDER:
                        if len(sa) <= len(sb):
                            out[a].add(metric)
                        if len(sb) <= len(sa):
                            out[b].add(metric)
                        changed = True
    return out


def held_out_object(rows_by_config: dict, key: str, withheld: set) -> dict:
    """What the held-out row publishes (ruling 42): the count of cases, the not-expressible count, answered at 6,000 and
    4,096, must-not-cite failures at 6,000, and the sizes of the covered sets; nothing else."""
    rows = rows_by_config[key]
    held = [r for r in rows if r["split"] != "tuning"]
    surface = key.split("/")[0]
    mine = covered_sets(rows)
    covered = {f"covered_{m}": len(mine[m]) for m in APPLIES}
    asked_k, near_k = f"{surface}/asked", f"{surface}/nearest"
    if asked_k in rows_by_config and near_k in rows_by_config:
        sa, sn = covered_sets(rows_by_config[asked_k]), covered_sets(rows_by_config[near_k])
        for m in APPLIES:
            covered[f"nearest_minus_asked_{m}"] = len(sn[m] - sa[m])
    obj = {"n": len(held), "not_expressible": sum(1 for r in held if not r["expressible"])}
    for m, keys in PUBLISHED.items():
        for k in keys:
            obj[k] = None if m in withheld else sum(1 for r in held if r[k])
    obj["covered"] = covered
    if withheld:
        obj["withheld"] = sorted(k for m in withheld for k in PUBLISHED[m])
        obj["withheld_reason"] = ("a number that covers 1 or 2 held-out cases, or that differs from another published "
                                  "number by 1 or 2 held-out cases, is withheld (ruling 43)")
    return obj


def summarize(rows: list[dict], families: list[str]) -> dict:
    """Every per-family number, the sub-type rows, the `two-scripts` exclusion and the exact-path counts are over the
    tuning rows (the seen cases are tuning rows, ruling 37). The held-out object is added by `assemble_configs`; there is
    no total (ruling 42)."""
    tuning = [r for r in rows if r["split"] == "tuning"]
    return {
        "per_family": {f: tally([r for r in tuning if r["family"] == f], True) for f in families
                       if any(r["family"] == f for r in tuning)},
        "total_tuning": tally(tuning, True),
        "total_tuning_without_two_scripts": tally([r for r in tuning if r["family"] != "two-scripts"]),
        "single_case_subtypes": {f"{f}/{s}": tally([r for r in tuning if r["family"] == f and r["subtype"] == s], True)
                                 for f, s in SINGLE_SUBTYPES
                                 if any(r["family"] == f and r["subtype"] == s for r in tuning)},
        "literal_scan_control": tally([r for r in tuning if r["family"] == "literal" and r["op"] == "scan"]),
    }


# ----------------------------------------------------------------------------------------------------------------
# Running
# ----------------------------------------------------------------------------------------------------------------

def clean_env() -> dict:
    env = dict(os.environ)
    env.pop("SEARCH_SIMPLI_LIBRARY_PATH", None)
    return env


def run(binary: Path, args: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    done = subprocess.run([str(binary), *args], capture_output=True, timeout=CALL_TIMEOUT_S, cwd=str(cwd),
                          env=clean_env())
    if check and done.returncode != 0:
        raise SystemExit(f"searchd {args[0]} exited {done.returncode}: {done.stderr.decode(errors='replace').strip()}")
    return done


def serve_batch(binary: Path, index: Path, calls: list[tuple[str, dict]], cwd: Path) -> list[dict]:
    """One `searchd serve INDEX` for a list of calls: written to standard input, read to the end, waited for with a
    time limit; the process is killed and waited for in a `finally` if it is still alive."""
    if not calls:
        return []
    payload = "".join(json.dumps({"jsonrpc": "2.0", "id": i, "method": m, "params": p}, ensure_ascii=False) + "\n"
                      for i, (m, p) in enumerate(calls))
    proc = subprocess.Popen([str(binary), "serve", str(index)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, cwd=str(cwd), env=clean_env())
    try:
        out, _ = proc.communicate(payload.encode("utf-8"), timeout=SERVE_TIMEOUT_S)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    responses = {}
    for line in out.decode("utf-8").splitlines():
        d = json.loads(line)
        responses[d["id"]] = d
    return [responses.get(i, {"error": {"message": "no response"}}) for i in range(len(calls))]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_changes(plan, folder: Path, out: Path) -> dict:
    """The `apply` request: one root with retain_source, one `file` change per file (not the program file), the
    planned time as `mtime_ms`, and no `mtime_ms` for a file with no time."""
    changes, no_time = [], 0
    for path in sorted(plan.mtimes):
        if path == SKIPPED_BY_RULE:
            continue
        if path in plan.large:
            sha, size = gen.large_sha256(path), plan.large[path]
        else:
            data = plan.files[path]
            sha, size = hashlib.sha256(data).hexdigest(), len(data)
        change = {"op": "add", "root_id": APPLY_ROOT, "path": path, "size": size, "sha256": sha,
                  "file": str(folder / path)}
        if plan.mtimes[path] is None:
            no_time += 1
        else:
            change["mtime_ms"] = plan.mtimes[path] * 1000
        changes.append(change)
    request = {"roots": [{"root_id": APPLY_ROOT, "label": "club", "kind": "local", "path": str(folder),
                          "retain_source": True}], "changes": changes}
    out.write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    return {"files": len(changes), "no_time": no_time}


def direct_args(case: dict, rp: dict, ctx: dict) -> list[str]:
    """The command line of the direct surface. Only the request's `query` is sent, never the typed `question`.
    A `search` takes a folder: a folder scope is the folder argument (`FOLDER/club/safety`), nothing else."""
    req = case["request"]
    folder = str(ctx["folder"])
    field = ["--search-field", ctx["field"]] if ctx.get("field") else []
    if req["op"] == "search":
        target = folder + "/" + rp["prefix"].strip("/") if rp["prefix"] else folder
        return ["search", target, req["query"], "--evidence", *field, "--top-k", str(ctx["top_k"])]
    args = ["scan", "--folder", folder, req["query"], "--json", "--page-size", "100", "--time-ms", "30000"]
    if rp["prefix"]:
        args += ["--path-prefix", rp["prefix"]]
    return args


def with_folder_prefix(units: list[dict], prefix: str | None) -> list[dict]:
    """A `search` of a sub-folder returns paths relative to it: put the folder back in front before comparing."""
    if not prefix:
        return units
    head = prefix.strip("/") + "/"
    return [dict(u, path=head + u["path"]) for u in units]


def error_answer(code: str) -> dict:
    return {"units": [], "reported": empty_reported(), "error": code}


def answer_from_direct(case: dict, rp: dict, returncode: int, stdout: str, stderr: str) -> dict:
    """What a command's output says. A non-zero exit is an error outcome (the documented exits are 0 for an answer,
    also an empty one; 1 and 2 for a failed or a refused command)."""
    if returncode != 0:
        return error_answer(f"exit {returncode}")
    result = json.loads(stdout)
    if case["request"]["op"] == "search":
        return {"units": with_folder_prefix(search_units(result, ""), rp["prefix"]),
                "reported": reported_from_search_stderr(stderr), "error": None}
    return {"units": scan_units(result, ""), "reported": reported_from_scan(result), "error": None}


def ask(binary: Path, case: dict, rp: dict, ctx: dict) -> dict:
    """The direct surface: one command per case."""
    done = run(binary, direct_args(case, rp, ctx), ctx["scratch"], check=False)
    return answer_from_direct(case, rp, done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8"))


def tool_call(case: dict, rp: dict, root_prefix: str, ctx: dict) -> tuple[str, dict]:
    """The tools. Without a field setting nothing is sent but the query, `top_k` and the scope: the engine's own
    default (`content` text, hybrid retrieval that is lexical on an index with no vectors; a run shows the same
    passages as sending `lexical`). With a field, `lexical` is sent too, as the file-name views require."""
    req = case["request"]
    if req["op"] == "search":
        params = {"query": req["query"], "top_k": ctx["top_k"]}
        if ctx.get("field"):
            params.update(retrieval_mode="lexical", search_field=ctx["field"])
        if rp["prefix"]:
            params["path_prefix"] = root_prefix + rp["prefix"]  # search_knowledge: the citation path, root included
        return "search_knowledge", params
    params = {"pattern": req["query"], "page_size": 100, "time_budget_ms": 30000}
    if rp["prefix"]:
        params["path_prefix"] = rp["prefix"]  # scan: root-relative
    return "scan", params


def answer_from_tool(case: dict, response: dict, root_prefix: str) -> dict:
    """The root's id prefixes the paths of `search_knowledge` only; a `scan` hit's path is root-relative."""
    if "error" in response:
        return error_answer(f"rpc {response['error'].get('code', 'none')}")
    result = response["result"]
    if case["request"]["op"] == "search":
        return {"units": search_units(result, root_prefix), "reported": reported_from_tool_search(result),
                "error": None}
    return {"units": scan_units(result, ""), "reported": reported_from_scan(result), "error": None}


def check_file_scopes(cases: list[dict], paths) -> None:
    """A `file` scope is sent as a path_prefix equal to the file's path (on the tools and `scan`). That is exact only
    where no other path begins with the file's whole path (a prefix cut before the extension would also match a
    sibling): asserted for every `file` scope before anything is run."""
    paths = list(paths)
    for c in cases:
        f = (c["request"].get("scope") or {}).get("file")
        if f is None:
            continue
        others = sorted(p for p in paths if p != f and p.startswith(f))
        if f not in paths or others:
            raise SystemExit(f"{c['id']}: the file scope {f!r} as a prefix is not exact here ({others or 'file absent'})")


def count_citations(answer: dict, reader, context: dict) -> tuple[int, list[dict]]:
    """Every passage or hit of an answer, read back from the folder: (how many were checked, the invalid ones)."""
    invalid = []
    for u in answer["units"]:
        problem = citation_problem(u, reader.lines(u["path"]))
        if problem:
            invalid.append(dict(context, path=u["path"], start_line=u["start_line"], end_line=u["end_line"],
                                line=u["line"], problem=problem))
    return len(answer["units"]), invalid


def assemble_configs(rows_by_config: dict, families: list[str], totals_only=()) -> tuple[dict, dict]:
    """The per-configuration summaries and per-case rows. Rows are for tuning cases only; the held-out rows are
    returned apart (never written unless asked for). A surface in `totals_only` keeps its totals and no rows."""
    configs, held_out_rows = {}, {}
    withheld = withheld_cells(rows_by_config)
    for key, rows in rows_by_config.items():
        summary = summarize(rows, families)
        summary["total_held_out"] = held_out_object(rows_by_config, key, withheld[key])
        entry = {"surface": key.split("/")[0], "mode": key.split("/")[1], "summary": summary,
                 "rows": [r for r in rows if r["split"] == "tuning"]}
        if key.split("/")[0] in totals_only:
            entry["summary"] = {k: v for k, v in summary.items() if k.startswith("total")}
            entry["rows"] = None
        configs[key] = entry
        held_out_rows[key] = [r for r in rows if r["split"] != "tuning"]
    return configs, held_out_rows


def run_setting(binary: Path, cases: list[dict], ctx: dict, surfaces, roots: dict, reader, scratch: Path):
    """One complete set: every surface, both ways of asking, for one field setting."""
    rows_by_config: dict[str, list[dict]] = {}
    invalid: list[dict] = []
    checked = {"all": 0, "tuning": 0}
    nearest_units: dict[tuple, list] = {}
    for surface in surfaces:
        answers: dict[tuple, dict | None] = {}
        if surface == "direct":
            for c in cases:
                done: dict = {}
                for m in MODES:
                    rp = plan_request(surface, c["request"], m)
                    if not rp["expressible"]:
                        answers[(c["id"], m)] = None
                        continue
                    if rp["prefix"] not in done:
                        done[rp["prefix"]] = ask(binary, c, rp, ctx)
                    answers[(c["id"], m)] = done[rp["prefix"]]
        else:
            index, root_prefix = roots[surface]
            calls: list[tuple[str, dict]] = []
            where: dict[tuple, int] = {}
            for c in cases:
                for m in MODES:
                    rp = plan_request(surface, c["request"], m)
                    if rp["expressible"]:
                        where[(c["id"], m)] = len(calls)
                        calls.append(tool_call(c, rp, root_prefix, ctx))
            responses = serve_batch(binary, index, calls, scratch)
            by_id = {c["id"]: c for c in cases}
            for (cid, m), pos in where.items():
                answers[(cid, m)] = answer_from_tool(by_id[cid], responses[pos], root_prefix)
            for c in cases:
                for m in MODES:
                    answers.setdefault((c["id"], m), None)
        for m in MODES:
            rows = []
            for c in cases:
                rp = plan_request(surface, c["request"], m)
                answer = answers[(c["id"], m)]
                row = score_case(c, answer, rp)
                row["same_as_asked"] = m == "nearest" and rp == plan_request(surface, c["request"], "asked")
                rows.append(row)
                if m == "nearest":
                    nearest_units[(surface, c["id"])] = None if answer is None else [
                        (u["path"], u["start_line"], u["end_line"], u["line"], u["text"]) for u in answer["units"]]
                if answer is not None and not row["same_as_asked"]:
                    n, bad = count_citations(answer, reader, {"surface": surface, "mode": m, "case": c["id"],
                                                              "split": c["split"]})
                    checked["all"] += n
                    checked["tuning"] += n if c["split"] == "tuning" else 0
                    invalid.extend(bad)
            rows_by_config[f"{surface}/{m}"] = rows
    return rows_by_config, invalid, checked, nearest_units


def mark_seen(cases: list[dict]) -> list[dict]:
    """Ruling 37: a case in `SEEN_HELD_OUT` is scored, tabulated and published as a tuning case (`cases.json` is not changed)."""
    return [dict(c, split="tuning") if c["id"] in SEEN_HELD_OUT else c for c in cases]


def citation_summary(checked_all: int, checked_tuning: int, invalid: list[dict]) -> dict:
    """Ruling 51: the whole-run count is published only while it is 0; above 0 the output gives the tuning cases' invalid
    citations and says the held-out part is withheld (the difference of the two counts would give a held-out count)."""
    if not invalid:
        return {"checked": checked_all, "invalid": 0}
    mine = [i for i in invalid if i["split"] == "tuning"]
    return {"checked": checked_tuning, "invalid": len(mine), "invalid_list": mine, "held_out": "withheld"}


def count_errors(rows_by_config: dict) -> int:
    """How many case outcomes of one complete set ended in an error (ruling 31)."""
    return sum(1 for rows in rows_by_config.values() for r in rows if r.get("error"))


def total_errors(result: dict) -> int:
    """The errors that decide the exit status: both complete sets count."""
    return result["errors_default"] + result["errors_both"]


def setting_differences(default_rows: dict, both_rows: dict) -> dict:
    """Tuning cases whose outcome differs between the engine's default setting and `both` (ids only)."""
    out = {}
    for key in both_rows:
        d = {r["id"]: r for r in default_rows[key] if r["split"] == "tuning"}
        b = {r["id"]: r for r in both_rows[key] if r["split"] == "tuning"}
        out[key] = {name: sorted(i for i in d if d[i][name] != b[i][name])
                    for name in ("answered_6000", "met_by_path_6000", "forbidden_6000", "navigation_6000")}
    return out


def score(binary: Path, cases_path: Path, scratch: Path, top_k: int, engine_label: str | None,
          case_filter=None, field: str = "both") -> dict:
    """Two complete sets: the engine's own default setting (the headline) and `field` (`both`, a second set)."""
    binary = Path(binary).resolve()
    document = json.loads(cases_path.read_text(encoding="utf-8"))
    if document.get("schema") != CASES_SCHEMA:
        raise SystemExit(f"cases schema is {document.get('schema')!r}, not {CASES_SCHEMA!r}")
    cases = mark_seen([c for c in document["cases"] if case_filter is None or case_filter(c)])  # ruling 37
    families = list(document["families"])
    scratch.mkdir(parents=True, exist_ok=True)
    if any(scratch.iterdir()):
        raise SystemExit(f"--scratch must be empty or absent: {scratch}")
    folder = scratch / "folder"
    plan = gen.build_plan()
    check_file_scopes(cases, plan.mtimes)
    try:
        written = gen.write_corpus(folder)
        digest = gen.corpus_digest(written.plan)
        if digest != document["folder"]["folder_sha256"]:
            raise SystemExit(f"generated folder {digest} is not the cases' {document['folder']['folder_sha256']}")
        apply_dir, walk_dir = scratch / "index-apply", scratch / "index-walk"
        changes = scratch / "changes.json"
        fed = write_changes(plan, folder, changes)
        run(binary, ["apply", str(apply_dir), "--changes", str(changes), "--allow-file-reads", "--filename-index"],
            scratch)
        run(binary, ["index", str(folder), "--out", str(walk_dir), "--filename-index"], scratch)
        reader = FolderReader(folder, plan.mtimes)
        roots = {"index": (apply_dir, APPLY_ROOT + "/"), "walk": (walk_dir, "")}
        base = {"folder": folder, "scratch": scratch, "top_k": top_k}
        d_rows, d_invalid, d_checked, d_nearest = run_setting(binary, cases, dict(base, field=None), SURFACES, roots,
                                                              reader, scratch)
        b_rows, b_invalid, b_checked, _ = run_setting(binary, cases, dict(base, field=field), ("direct", "index"),
                                                      roots, reader, scratch)
    finally:
        gen.restore_permissions(scratch / "folder")
    configs, held_default = assemble_configs(d_rows, families, totals_only=("walk",))
    configs_both, held_both = assemble_configs(b_rows, families)
    differ = [c for c in cases if d_nearest[("index", c["id"])] != d_nearest[("walk", c["id"])]]
    invalid = d_invalid + b_invalid
    tuning_ids = {c["id"] for c in cases if c["split"] == "tuning"}
    held_rows = {f"default/{k}": v for k, v in held_default.items()}
    held_rows.update({f"{field}/{k}": v for k, v in held_both.items()})
    return {
        "schema": SCHEMA,
        "errors_default": count_errors(d_rows),
        "errors_both": count_errors(b_rows),
        "engine": {"searchd_sha256": sha256_file(binary), "label": engine_label},
        "cases": {"path": cases_path.name if not cases_path.resolve().is_relative_to(ROOT)
                  else str(cases_path.resolve().relative_to(ROOT)), "sha256": sha256_file(cases_path),
                  "count": len(cases), "tuning": len(tuning_ids), "held_out": len(cases) - len(tuning_ids),
                  "seen_cases_scored_as_tuning": sorted(i for i in SEEN_HELD_OUT if i in {c["id"] for c in cases})},
        "folder": {"folder_sha256": digest, "files": len(plan.mtimes), "apply_files": fed["files"],
                   "apply_no_time_files": fed["no_time"], "apply_skipped": SKIPPED_BY_RULE},
        "settings": {"top_k": top_k, "budgets": list(BUDGETS), "cap_bytes": 10485760,
                     "default": {"search_field": "not sent (the engine's default: content)",
                                 "retrieval_mode": "not sent (hybrid, the same passages as lexical here)"},
                     "second": {"search_field": field, "retrieval_mode": "lexical on the tools"},
                     "paths_compared": "NFC; the normalization case of the tuning part also byte-exact"},
        "citation_validity": citation_summary(d_checked["all"] + b_checked["all"], d_checked["tuning"] + b_checked["tuning"],
                                              invalid),
        "index_vs_walk_raw_answers": {"requests": len(tuning_ids),
                                      "different": sum(1 for c in differ if c["split"] == "tuning")},  # tuning only
        "setting_differences": setting_differences(d_rows, b_rows),
        "configs": configs,
        "configs_both": configs_both,
        "_held_out_rows": held_rows,
    }


# ----------------------------------------------------------------------------------------------------------------
# Markdown
# ----------------------------------------------------------------------------------------------------------------

def cell(t: dict, key: str) -> str:
    return "withheld" if t[key] is None else str(t[key])


def frac(t: dict, key: str, of: str = "n") -> str:
    return "withheld" if t[key] is None or t[of] is None else f"{t[key]}/{t[of]}"


TABLE_HEAD = ("| {first} | n | not expressible | errors | answered 6,000 | answered 4,096 | "
              "truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | "
              "navigation met | false support | files named: all / some / none "
              "| counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |")
TABLE_SEP = "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"


def table_line(name: str, t: dict) -> str:
    named = ("withheld" if t["paths_all"] is None else
             f"{t['paths_all']} / {t['paths_some']} / {t['paths_none']} (of {t['coverage_cases']})")
    too = ("withheld" if t["paths_all"] is None else
           f"{t['count_too_large_equal']}/{t['count_too_large_fewer']}/{t['count_too_large_more']}")
    unr = ("withheld" if t["paths_all"] is None else
           f"{t['count_unreadable_equal']}/{t['count_unreadable_fewer']}/{t['count_unreadable_more']}")
    return (f"| {name} | {t['n']} | {t['not_expressible']} | {cell(t, 'errors')} | "
            f"{frac(t, 'answered_6000', 'with_parts')} | {frac(t, 'answered_4096', 'with_parts')} | "
            f"{cell(t, 'truthfully_incomplete_path_6000')} | {cell(t, 'truthfully_incomplete_count_6000')} | "
            f"{cell(t, 'forbidden_6000')} | {frac(t, 'navigation_6000', 'navigation_cases')} | "
            f"{frac(t, 'false_support', 'negative_asked')} | {named} | {too} | {unr} | "
            f"{frac(t, 'false_alarm', 'no_unsearchable_cases')} |")


def held_line(h: dict) -> str:
    """The held-out row: three outcome numbers and the case counts; every other column is tuning only (ruling 42)."""
    def pub(key, of):
        return "withheld" if h[key] is None else f"{h[key]}/{h['covered'][of]}"
    t = "tuning only"
    return (f"| **held out ({h['n']}): published numbers only** | {h['n']} | {h['not_expressible']} | {t} | "
            f"{pub('answered_6000', 'covered_answered')} | {pub('answered_4096', 'covered_answered')} | {t} | {t} | "
            f"{pub('forbidden_6000', 'covered_forbidden')} | {t} | {t} | {t} | {t} | {t} | {t} |")


def table(summary: dict, totals_only: bool = False) -> list[str]:
    lines = [TABLE_HEAD.format(first="Totals" if totals_only else "Family (tuning cases)"), TABLE_SEP]
    if not totals_only:
        for family, t in summary["per_family"].items():
            lines.append(table_line(family, t))
    lines.append(table_line("**total, tuning**", summary["total_tuning"]))
    if not totals_only:
        lines.append(table_line("total, tuning, without `two-scripts`", summary["total_tuning_without_two_scripts"]))
        for name, t in summary["single_case_subtypes"].items():
            lines.append(table_line(f"`{name}` (one case)", t))
        lines.append(table_line("`literal` sent as `scan`, tuning (control for exactness)",
                                summary["literal_scan_control"]))
    lines.append(held_line(summary["total_held_out"]))
    return lines


def way(mode: str) -> str:
    return "as asked" if mode == "asked" else "nearest today"


def markdown(result: dict) -> str:
    cv = result["citation_validity"]
    lines = ["# Local-context score", "",
             f"`searchd` sha256 `{result['engine']['searchd_sha256']}`"
             + (f" ({result['engine']['label']})" if result["engine"]["label"] else "") + ".",
             f"Cases `{result['cases']['path']}` sha256 `{result['cases']['sha256']}`: {result['cases']['count']} cases, "
             f"{result['cases']['tuning']} tuning (including "
             f"{len(result['cases']['seen_cases_scored_as_tuning'])} cases the cases file marks held out, scored as tuning, see the "
             f"document) and {result['cases']['held_out']} held out (counts only).",
             f"Folder sha256 `{result['folder']['folder_sha256']}`, {result['folder']['files']} files; the `index` "
             f"surface was fed {result['folder']['apply_files']} files by `apply` ({result['folder']['apply_no_time_files']} "
             f"with no time; `{result['folder']['apply_skipped']}` not sent).",
             f"Top {result['settings']['top_k']} results, budgets {result['settings']['budgets'][0]:,} and "
             f"{result['settings']['budgets'][1]:,} bytes, paths compared after NFC. "
             f"Headline setting: the engine's own default (no `search_field`, no `retrieval_mode` sent). "
             f"Second complete set: `search_field` {result['settings']['second']['search_field']}.",
             (f"Citation validity: {cv['invalid']} invalid of {cv['checked']} cited passages or hits." if "held_out" not in cv else
              f"Citation validity (tuning cases): {cv['invalid']} invalid of {cv['checked']} cited passages or hits; held out: withheld."),
             "A cell is `withheld` where the held-out part has fewer than 3 cases of that kind (ruling 29).", "",
             "# Headline: the engine's own default setting", ""]
    for key, cfg in result["configs"].items():
        if cfg["surface"] == "walk":
            continue
        lines += [f"## `{cfg['surface']}`, {way(cfg['mode'])}", ""] + table(cfg["summary"]) + [""]
    for key, cfg in result["configs"].items():
        if cfg["surface"] == "walk":
            lines += [f"## `walk` (an index made by `searchd index`), {way(cfg['mode'])}: totals only", ""]
            lines += table(cfg["summary"], True) + [""]
    lines += ["# The `both` setting (second complete set)", ""]
    for key, cfg in result["configs_both"].items():
        lines += [f"## `{cfg['surface']}`, {way(cfg['mode'])}, `both`", ""] + table(cfg["summary"]) + [""]
    return "\n".join(lines)


def refuses_reveal(out_json: Path) -> bool:
    """The revealed rows must never land in the repository's tree (both paths resolved)."""
    target = Path(out_json).resolve().parent
    return target == ROOT or ROOT in target.parents


def public(result: dict) -> dict:
    return {k: v for k, v in result.items() if not k.startswith("_")}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Score searchd on the local-context cases.")
    parser.add_argument("--searchd", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--top-k", type=int, default=10)
    parser.add_argument("--second-field", default="both", choices=("content", "filename", "both"),
                        help="the field setting of the second complete set (the headline sends none)")
    parser.add_argument("--engine-label", default=None)
    parser.add_argument("--allow-errors", action="store_true",
                        help="do not exit non-zero when a request ended in an error")
    parser.add_argument("--reveal-held-out", action="store_true",
                        help="also write the held-out cases' rows, to a separate file")
    args = parser.parse_args(argv)
    if args.reveal_held_out and refuses_reveal(args.out_json):
        print("local_context_score: --reveal-held-out writes next to --out-json, and that path is inside the "
              "repository's tree; give an --out-json outside it", file=sys.stderr)
        return 2
    result = score(args.searchd, args.cases, args.scratch, args.top_k, args.engine_label, field=args.second_field)
    args.out_json.write_text(json.dumps(public(result), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.out_md.write_text(markdown(result) + "\n", encoding="utf-8")
    if args.reveal_held_out:
        name = args.out_json.with_name(args.out_json.stem + ".held-out-rows-REVEALED.json")
        name.write_text(json.dumps(result["_held_out_rows"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    total = result["configs"]["index/nearest"]["summary"]["total_tuning"]
    print(f"index/nearest (default setting), tuning: answered {total['answered_6000']}/{total['with_parts']} at 6,000, "
          f"not expressible {result['configs']['index/asked']['summary']['total_tuning']['not_expressible']}, "
          f"errors {total_errors(result)}, "
          f"citations invalid {result['citation_validity']['invalid']}/{result['citation_validity']['checked']}")
    errors = total_errors(result)
    if errors and not args.allow_errors:
        print(f"local_context_score: {errors} case outcomes ended in an error; exiting 1 (--allow-errors accepts them)",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
