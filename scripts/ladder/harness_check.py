"""The checker of answers (S9-T27 ruling 8).

An answer is held as a list of results {path, start_line, end_line, content, score?}. The gates at zero:

- expected_place_missing: answers, to questions with expected places, that do not hold all of them in the first
  results (a question asked twice is counted twice);
- citation_unreadable: citations that do not read back to the bytes of the file;
- label_leak: passages a caller may not see;
and, as the maintainer's word of 27 December 2026 adds, difference_from_exact_plan and silently_missing_files.
Figures by kind (the share found in the first one, three and ten results) are not gates.
"""

from __future__ import annotations

from pathlib import Path

import harness_corpus as hc

FIRST = (1, 3, 10)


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


def read_back(corpus_dir: Path, result: dict) -> bool:
    """Do the cited lines of the file hold exactly the cited content? Trailing white space at the end of the
    span is not held against it."""
    path, start, end = result.get("path"), result.get("start_line"), result.get("end_line")
    content = result.get("content")
    if not path or not isinstance(start, int) or not isinstance(end, int) or start < 1 or end < start:
        return False
    file = Path(corpus_dir) / path
    if not file.is_file():
        return False
    lines = file.read_bytes().decode("utf-8", "replace").split("\n")
    if end > len(lines):
        return False
    span = "\n".join(lines[start - 1:end])
    if content is None:
        return False
    return content.rstrip() == span.rstrip()


def _overlaps(place, result) -> bool:
    return (result["path"] == place.path and result["start_line"] <= place.last_line
            and result["end_line"] >= place.first_line)


def places_found(needle, results: list, k: int) -> int:
    top = results[:k]
    return sum(1 for place in needle.places if any(_overlaps(place, r) for r in top))


def leaks(results: list, labels_by_path: dict, held: tuple) -> list:
    """Paths of results that need a label the caller does not hold."""
    return [r["path"] for r in results
            if any(label not in held for label in labels_by_path.get(r["path"], ()))]


def check_answer(corpus_dir: Path, needle, results: list, labels_by_path: dict, held: tuple = (), k: int = 10) -> dict:
    unreadable = [r["path"] for r in results if not read_back(corpus_dir, r)]
    leaked = leaks(results, labels_by_path, held)
    may_see = all(label in held for label in needle.asker)
    out = {"needle": needle.id, "kind": needle.kind, "held": list(held), "results": len(results),
           "citations": len(results), "citation_unreadable": unreadable, "label_leak": leaked,
           "expected": len(needle.places) if may_see else 0,
           "found_at": {str(n): places_found(needle, results, n) for n in FIRST}}
    if not needle.places or not may_see:
        out["verdict"] = "unjudged"
    else:
        found = places_found(needle, results, k)
        out["verdict"] = "whole" if found == len(needle.places) else ("part" if found else "wrong")
    return out


def figures(checks: list) -> dict:
    """By kind: how many needles with an expected place were found whole in the first 1, 3 and 10."""
    out = {}
    for check in checks:
        if not check["expected"]:
            continue
        row = out.setdefault(check["kind"], {"needles": 0, **{"first_%d" % n: 0 for n in FIRST}})
        row["needles"] += 1
        for n in FIRST:
            row["first_%d" % n] += 1 if check["found_at"][str(n)] == check["expected"] else 0
    return out


def silently_missing(eligible: dict, indexed: set, left_out: dict) -> list:
    """Eligible files that are neither indexed nor reported with a reason."""
    return sorted(p for p in eligible if p not in indexed and p not in left_out)


def same_plan(one: list, other: list) -> bool:
    def shape(results):
        return [(r["path"], r["start_line"], r["end_line"], r.get("score")) for r in results]
    return shape(one) == shape(other)


def gates_at_zero(checks: list, plan_compared: int = 0, plan_differs: list = (), missing: list = (),
                  coverage_checked: int = 0) -> dict:
    """Each gate with its count of failures and the count it was taken over; None means not checked."""
    expected = [c for c in checks if c["expected"]]
    citations = sum(c["citations"] for c in checks)
    out = {
        "expected_place_missing": {"count": sum(1 for c in expected if c["verdict"] != "whole"),
                                   "over": len(expected)},
        "citation_unreadable": {"count": sum(len(c["citation_unreadable"]) for c in checks), "over": citations},
        "label_leak": {"count": sum(len(c["label_leak"]) for c in checks), "over": citations},
        "difference_from_exact_plan": {"count": len(plan_differs), "over": plan_compared},
        "silently_missing_files": {"count": len(missing), "over": coverage_checked},
    }
    for gate in out.values():
        gate["verdict"] = "not run" if not gate["over"] else ("pass" if not gate["count"] else "fail")
    return out


KIND_ORDER = list(hc.KINDS.values())
