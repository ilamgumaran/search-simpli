"""The checker of answers (S9-T27 ruling 8).

An answer is held as a list of results {path, start_line, end_line, content, score?}. The gates at zero:

- expected_place_missing: answers, to questions with expected places, that hold none of them in the first ten: a
  question of one place has not found it, a question of two has found neither (counted over answers);
- citation_unreadable: citations whose passage is not equal, in the engine's form, to the cited lines of an
  eligible file of the manifest;
- label_leak: passages a caller may not see (not taken on an index that was given no labels);
and, as the maintainer's word of 27 December 2026 adds, difference_from_exact_plan and silently_missing_files.
Figures by kind (the share found in the first one, three and ten results) are not gates.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import harness_corpus as hc

FIRST = (1, 3, 10)
CUTOFFS = (1, 3, 10, 20, 30, 50)  # for the counts over the results that `check` keeps (50)
# Two places of one kind may state one fact (either place answers: they are witnesses) or two different facts (both are
# needed). The words say which, and never "part" or "whole". In order: all found, some found, none found.
WITNESS_KINDS = ("two_files",)
FACT_KINDS = hc.FACT_KINDS
MISSING_KIND = "two_facts_one_missing"  # one of its two facts is in no file
WORDS = {"witnesses": ("both witnesses found", "a witness found", "no witness found"),
         "facts": ("all facts found", "some facts found", "no fact found")}
PRESENT_WORDS = ("present fact found", "present fact not found")
LOWER_WORDS = ("found", "another passage of the file only", "not among them")
# The names of the load's outcomes in a report. The harness's records keep their older names.
LOAD_NAMES = {"whole": "all_places", "part": "some_places", "wrong": "no_place"}


def sort_of(kind: str) -> str:
    """"witnesses", "facts", or "" for a kind of one place."""
    return "witnesses" if kind in WITNESS_KINDS else "facts" if kind in FACT_KINDS else ""
# The manifest's reason for a control that is not text, and the reasons of the engine or the host that agree with it.
AGREES = {"over_limit": ("too_large",), "not_utf8": ("unreadable", "invalid_utf8"),
          "unsupported_pdf": ("document",), "binary_image": ("binary",), "empty": (),
          "unreadable": ("unreadable", "left_out_by_host")}


def results_of(response: dict, strip_root: str = None) -> list:
    """The results of a `search_knowledge` / `ss_query` / `searchd --json` answer, one shape."""
    out = []
    for item in response.get("results", []):
        citation = item.get("citation", item)
        path = citation.get("path")
        root = item.get("root_id") or strip_root
        if root and path and path.startswith(root + "/"):
            path = path[len(root) + 1:]
        ranking = item.get("ranking") or {}
        score = item.get("score", (ranking.get("lexical") or {}).get("score"))
        out.append({"path": path, "start_line": citation.get("start_line"), "end_line": citation.get("end_line"),
                    "content": item.get("content"), "score": score})
    return out


MARKDOWN = (".md", ".markdown")  # where the engine drops a byte order mark
BOM = "\ufeff"


# Why a result's citation does not stand; in the order the reading finds them.
FAULTS = ("out_of_scope", "not_readable", "text_not_the_cited_lines")


def read_back(corpus_dir: Path, result: dict, eligible: set) -> bool:
    """Does the result stand? See `reading`."""
    return not reading(corpus_dir, result, eligible)


def reading(corpus_dir: Path, result: dict, eligible: set) -> str:
    """"" when the result stands, else one of `FAULTS`: its path is no eligible file; the file or the cited lines
    cannot be read; its text is not theirs. Is the passage's text equal, in the engine's form, to the cited lines of an eligible file of the manifest?

    The engine's form (SPEC-PASS-03, 07 to 09): the file is UTF-8; lines end as `str.splitlines` ends them; in
    Markdown the byte order mark is dropped; the cited lines are joined by one LF and white space is taken off both
    ends of the whole. Nothing is taken off the result. The path is the manifest's, letter for letter. This is not
    equality to the byte, which a passage never promises."""
    path, start, end = result.get("path"), result.get("start_line"), result.get("end_line")
    content = result.get("content")
    if path not in eligible:
        return "out_of_scope"
    if not isinstance(start, int) or not isinstance(end, int) or start < 1 or end < start:
        return "not_readable"
    try:
        text = (Path(corpus_dir) / path).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return "not_readable"
    if Path(path).suffix.lower() in MARKDOWN and text.startswith(BOM):
        text = text[1:]
    lines = text.splitlines()
    if end > len(lines):
        return "not_readable"
    return "" if content == "\n".join(lines[start - 1:end]).strip() else "text_not_the_cited_lines"


def _holds(place, results: list) -> bool:
    """Do the lines of these results together hold every line of the place? A fact that is only in a file's name
    (no line) is held by any passage of the file: that is "file found", not evidence of a fact."""
    of_file = [r for r in results if r["path"] == place.path]
    if not place.first_line:
        return bool(of_file)
    return all(any(r["start_line"] <= line <= r["end_line"] for r in of_file)
               for line in range(place.first_line, place.last_line + 1))


def places_found(needle, results: list, k: int) -> int:
    """`results`: the answer's, with None for one that does not count."""
    top = [r for r in results[:k] if r is not None]
    return sum(1 for place in needle.places if _holds(place, top))


def leaks(results: list, labels_by_path: dict, held: tuple) -> list:
    """Paths of results that need a label the caller does not hold."""
    return [r["path"] for r in results
            if any(label not in held for label in labels_by_path.get(r["path"], ()))]


def raw_leaks(raw, needle, labels_by_path: dict, held: tuple) -> list:
    """What the whole answer, not its results alone, holds that the caller may not see: the path of a labelled file
    anywhere in it, and, for a labelled needle's question, that needle's answer."""
    text = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)
    found = [path for path, labels in labels_by_path.items()
             if any(label not in held for label in labels) and path in text]
    if needle.answer and any(label not in held for label in needle.asker) and needle.answer in text:
        found.append("the answer of %s" % needle.id)
    return sorted(found)


def marks_of(corpus_dir: Path, results: list, labels_by_path: dict, held: tuple, eligible: set) -> list:
    """For each result of a deep answer, "" or why it gets no credit: the reading of `check_answer`, taken before the
    text is let go."""
    leaked = set(leaks(results, labels_by_path, held))
    return ["out_of_scope" if r["path"] in leaked else reading(corpus_dir, r, eligible) for r in results]


def deep_answers(kept: dict) -> dict:
    """The counts over the deep answers `check` kept, apart from all others. A record made before they were read back
    holds no marks and says so."""
    if any(entry.get("marks") is None for entry in kept.values()):
        return {"read_back": False, "note": "by place only, not read back"}
    marks = [mark for entry in kept.values() for mark in entry["marks"]]
    return {"read_back": True, "results": len(marks), **{fault: marks.count(fault) for fault in FAULTS}}


def check_answer(corpus_dir: Path, needle, results: list, labels_by_path: dict, held: tuple = (), k: int = 10,
                 labels_given: bool = True, *, eligible: set, raw=None) -> dict:
    """`eligible`: the paths of the manifest's eligible lines. `labels_given` false: the index was told no labels, so
    no passage can be held to have leaked. A place is found only by results that read back and that the caller may
    see."""
    if not labels_given:
        labels_by_path = {}
    reads = [read_back(corpus_dir, r, eligible) for r in results]
    unreadable = [r["path"] for r, good in zip(results, reads) if not good]
    leaked = leaks(results, labels_by_path, held)
    if raw is not None:
        leaked += [p for p in raw_leaks(raw, needle, labels_by_path, held) if p not in leaked]
    counted = [r if good and r["path"] not in leaked else None for r, good in zip(results, reads)]
    may_see = all(label in held for label in needle.asker)
    out = {"needle": needle.id, "kind": needle.kind, "held": list(held), "results": len(results),
           "citations": len(results), "citation_unreadable": unreadable, "label_leak": leaked,
           "labels_given": labels_given,
           "expected": len(needle.places) if may_see else 0,
           "found_at": {str(n): places_found(needle, counted, n) for n in FIRST}}
    if not needle.places or not may_see:
        out["verdict"] = "unjudged"
    else:
        found = places_found(needle, counted, k)
        out["verdict"] = "whole" if found == len(needle.places) else ("part" if found else "wrong")
    return out


def figures(checks: list) -> dict:
    """By kind: how many needles with an expected place were found whole in the first 1, 3 and 10."""
    out = {}
    for check in checks:
        if not check["expected"]:
            continue
        name = "filename_only (file found)" if check["kind"] == "filename_only" else check["kind"]
        row = out.setdefault(name, {"needles": 0, **{"first_%d" % n: 0 for n in FIRST}})
        row["needles"] += 1
        for n in FIRST:
            row["first_%d" % n] += 1 if check["found_at"][str(n)] == check["expected"] else 0
    return out


def place_rank(place, kept: list):
    """The smallest number of the kept results (`shape_of` rows: path, start line, end line, ...; None for one that
    gets no credit, which keeps its rank) that together hold the place; None when all of them do not."""
    results = [None if r is None else {"path": r[0], "start_line": r[1], "end_line": r[2]} for r in kept]
    return next((k for k in range(1, len(results) + 1)
                 if _holds(place, [r for r in results[:k] if r is not None])), None)


def two_places(needles: list, kept: dict) -> dict:
    """By kind, over the results `check` kept (needle id -> {"results": rows}), for the kinds of two places and the
    kind with a fact in no file. `at`: how many questions had all, some or none of their places in the first k, in the
    words of the kind's sort. `lower_place` (kinds of two places): the rank of the place found later: found within k;
    else another passage of the file only (every place not held has its file in the first k); else not among them. A
    question with no kept answer is not counted. A result that `marks` says does not stand keeps its rank and gets no
    credit, neither for a place nor for its file; without marks the places are taken as cited."""
    out: dict = {}
    for needle in needles:
        sort = sort_of(needle.kind)
        if not sort or needle.id not in kept:
            continue
        results = kept[needle.id]["results"]
        marks = kept[needle.id].get("marks")
        if marks is not None:
            if len(marks) != len(results):
                raise ValueError("a kept answer and its marks differ in length")
            results = [None if mark else r for r, mark in zip(results, marks)]
        ranks = [place_rank(place, results) for place in needle.places]
        missing = needle.kind == MISSING_KIND
        words = PRESENT_WORDS if missing else WORDS[sort]
        row = out.setdefault(needle.kind, {"sort": sort, "questions": 0,
                                           "at": {str(k): {w: 0 for w in words} for k in CUTOFFS}})
        row["questions"] += 1
        if not missing:
            row.setdefault("lower_place", {str(k): {w: 0 for w in LOWER_WORDS} for k in CUTOFFS})
        for k in CUTOFFS:
            held = [rank is not None and rank <= k for rank in ranks]
            if missing:
                row["at"][str(k)][words[0 if any(held) else 1]] += 1
                continue
            row["at"][str(k)][words[0 if all(held) else 1 if any(held) else 2]] += 1
            files = {r[0] for r in results[:k] if r is not None}
            outcome = (0 if all(held) else
                       1 if all(h or p.path in files for h, p in zip(held, needle.places)) else 2)
            row["lower_place"][str(k)][LOWER_WORDS[outcome]] += 1
    return out


def both_places(checks: list) -> dict:
    """For the questions of two places that state one fact: how many answers held both in the first ten. A figure,
    not a gate."""
    two = [c for c in checks if c["expected"] == 2 and c.get("kind") not in FACT_KINDS]
    return {"answers": len(two), "both": sum(1 for c in two if c["found_at"]["10"] == 2)}


def silently_missing(eligible: dict, indexed: set, left_out: dict) -> list:
    """Eligible files that are neither indexed nor reported with a reason."""
    return sorted(p for p in eligible if p not in indexed and p not in left_out)


COMPARED = "path, lines, score, text"


def shape_of(results: list) -> list:
    """What the exact plan compares, in order: path, lines, score and the digest of the text."""
    return [[r["path"], r["start_line"], r["end_line"], r.get("score"),
             hashlib.sha256((r.get("content") or "").encode("utf-8", "surrogatepass")).hexdigest()] for r in results]


def same_plan(one: list, other: list) -> bool:
    return shape_of(one) == shape_of(other)


def _in_another_order(a: list, b: list, every_a: list, every_b: list) -> bool:
    return ([r[3] for r in a] == [r[3] for r in b] and len(set(a)) == len(a) and len(set(b)) == len(b)
            and all(r in every_b for r in a) and all(r in every_a for r in b))


def compare_plans(one: list, other: list, k: int = 10) -> str:
    """Two answers (as `shape_of` gives them, asked deeper than `k`) over their first `k`:
    "same"; "order", when only the order of results with equal scores differs (each first-`k` result of one is in the
    other's deeper answer, unchanged); "other_passage", when besides that only another passage of the same file at
    the same score stands somewhere; or "differ". Only "same" is equality."""
    a, b = [tuple(r) for r in one[:k]], [tuple(r) for r in other[:k]]
    if a == b:
        return "same"
    every_a, every_b = [tuple(r) for r in one], [tuple(r) for r in other]
    if _in_another_order(a, b, every_a, every_b):
        return "order"

    def another(result, own, others):
        """Is `result` absent from the other answer for another passage (other lines) of its file at its score?"""
        return any(o[0] == result[0] and o[3] == result[3] and o[1:3] != result[1:3] and o not in own
                   for o in others)

    lone_a, lone_b = [r for r in a if r not in every_b], [r for r in b if r not in every_a]
    bare_a, bare_b = [(r[0], r[3]) for r in a], [(r[0], r[3]) for r in b]
    if (lone_a and all(another(r, every_a, b) for r in lone_a) and all(another(r, every_b, a) for r in lone_b)
            and sorted(bare_a) == sorted(bare_b) and [r[1] for r in bare_a] == [r[1] for r in bare_b]):
        return "other_passage"
    return "differ"


def plan_summary(pairs: list, k: int = 10) -> dict:
    """`pairs`: (needle id, kind, one, other). What is not the same is counted by kind, and the first of each kind is
    written out whole."""
    names = {"same": "same", "order": "order_of_equal_scores",
             "other_passage": "other_passage_same_file_same_score", "differ": "differ"}
    out = {"compared": len(pairs), "fields": COMPARED, **{name: 0 for name in names.values()},
           "differ_by_kind": {}, "order_by_kind": {}, "other_passage_by_kind": {}, "first_of_each_kind": {}}
    for needle, kind, one, other in pairs:
        verdict = compare_plans(one, other, k)
        out[names[verdict]] += 1
        if verdict == "same":
            continue
        by = out[verdict + "_by_kind"]
        by[kind] = by.get(kind, 0) + 1
        out["first_of_each_kind"].setdefault("%s: %s" % (verdict, kind),
                                             {"needle": needle, "one": one[:k], "other": other[:k]})
    return out


def exact_plan(oracle: dict, between: dict, doors: list = ()) -> tuple:
    """(compared, differences) for the gate, from two `plan_summary`s, either of them None. `oracle`: the folder's
    index against the search without an index, where the engine promises the same bytes, so everything not the same
    is a difference. `between`: the index built in batches against the folder's, where an order of equal scores and
    another passage of one file at one score are findings and are not counted."""
    compared = differs = 0
    if oracle:
        compared, differs = oracle["compared"], oracle["compared"] - oracle["same"]
    if between:
        compared, differs = compared + between["compared"], differs + between["differ"]
    # The serve door against the command line over one index: the same engine, so anything not the same counts.
    for door in doors:
        compared, differs = compared + door["compared"], differs + door["compared"] - door["same"]
    return compared, differs


def control_outcomes(controls: list, indexed: set, passages: dict, reasons: dict, not_read: dict = None) -> dict:
    """Each control of the corpus (manifest lines that are not eligible) beside what the engine or the host did with
    it. `reasons`: path -> the reason given for that path. `not_read`: kind -> count, the folder command's answer,
    which names no path: a control with no path of its own is taken as not read, and agrees when the count of its kind
    is the count of the manifest's controls of that kind. `counted` are those indexed or left out for another reason."""
    rows = []
    unnamed: dict = {}
    for line in controls:
        if line.path not in indexed and line.path not in reasons:
            unnamed[line.status] = unnamed.get(line.status, 0) + 1
    for line in controls:
        if line.path in indexed:
            engine = "indexed, %s passage(s)" % passages.get(line.path, 0)
            agrees = False
        elif line.path in reasons:
            engine = reasons[line.path]
            agrees = engine in AGREES[line.status]
        elif not_read is not None:
            kind = (AGREES[line.status] or ("",))[0]
            engine = "not read (the engine counts %d %s)" % (not_read.get(kind, 0), kind or "of no such kind")
            agrees = kind in ("document", "binary") and not_read.get(kind, 0) == unnamed[line.status]
        else:
            engine, agrees = "no reason given", False
        rows.append({"path": line.path, "manifest": line.status, "engine": engine, "agrees": agrees})
    return {"controls": rows, "counted": sum(1 for r in rows if not r["agrees"])}


def gates_at_zero(checks: list, plan_compared: int = 0, plan_differs: list = (), missing: list = (),
                  coverage_checked: int = 0) -> dict:
    """Each gate with its count of failures and the count it was taken over; None means not checked."""
    # The kinds of two different facts are reported and not gated: a gate on them is the maintainer's.
    expected = [c for c in checks if c["expected"] and c.get("kind") not in FACT_KINDS]
    citations = sum(c["citations"] for c in checks)
    labelled = sum(c["citations"] for c in checks if c.get("labels_given", True))
    out = {
        # A question of one place: the place is not in the first ten. Of two places: neither is. (That both be
        # there is a figure, `both_places`.)
        "expected_place_missing": {"count": sum(1 for c in expected if not c["found_at"]["10"]),
                                   "over": len(expected)},
        "citation_unreadable": {"count": sum(len(c["citation_unreadable"]) for c in checks), "over": citations},
        "label_leak": {"count": sum(len(c["label_leak"]) for c in checks), "over": labelled},
        "difference_from_exact_plan": {"count": len(plan_differs), "over": plan_compared},
        "silently_missing_files": {"count": len(missing), "over": coverage_checked},
    }
    # The ways (arms) whose index was told the labels: the gate on rights speaks of these only.
    out["label_leak"]["ways"] = sorted({c["way"] for c in checks
                                        if c.get("labels_given", True) and c["citations"] and "way" in c})
    for gate in out.values():
        gate["verdict"] = "not run" if not gate["over"] else ("pass" if not gate["count"] else "fail")
    return out


KIND_ORDER = list(hc.KINDS) + list(hc.FACT_KINDS)
