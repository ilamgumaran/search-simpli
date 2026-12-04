#!/usr/bin/env python3
"""S6-T29 Part 1, ruling 4 (answers): compare what answers_check.sh wrote. Not part of any library.

    python3 -I answers_compare.py SCRATCH

1. Index bytes, same tree, different modes: every file of SCRATCH/idx/<tree>-<mode>/<corpus> against
   SCRATCH/idx/<tree>-S/<corpus> (the file list and each file's bytes). Beside it, C-S-again (C's S searchd
   indexing again) against C-S names the files that differ between two indexings by one build (fields written at
   build time), so a difference across modes in another file is a difference the code made.
2. Answers: every query (content, filename, both) and find's sha256 per build and corpus, the same across the modes
   of each tree, and across trees (S6-T28 found every cell answering alike in 1046936 and its heads). The status
   line (`ss_status`) is compared apart, since it names the index's own build.
"""
import hashlib
import json
import sys
from pathlib import Path

TREES, MODES, CORPORA = "ABC", ["S", "F", "M", "O"], ["timing-10k", "prose-10k", "tamil-10k"]


def files(d: Path) -> dict:
    return {p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(d.rglob("*")) if p.is_file()}


def diff(a: dict, b: dict) -> list:
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def main(argv):
    s = Path(argv[1])
    print("1. Index files: each mode's searchd against S's, same tree (files differing; files in all)")
    again = {c: diff(files(s / "idx/C-S" / c), files(s / "idx/C-S-again" / c)) for c in CORPORA}
    for c in CORPORA:
        print(f"   C-S against C-S indexing again, {c}: {', '.join(again[c]) or 'none'}")
    code_made = 0
    for t in TREES:
        for m in MODES[1:]:
            for c in CORPORA:
                base, other = files(s / f"idx/{t}-S" / c), files(s / f"idx/{t}-{m}" / c)
                d = diff(base, other)
                beyond = [f for f in d if f not in again[c]]
                code_made += len(beyond)
                print(f"   {t}-{m} against {t}-S, {c}: {len(d)} of {len(base)} differ"
                      + (f" ({', '.join(d)})" if d else "") + (f"; BEYOND build-time fields: {beyond}" if beyond else ""))
    print(f"   files differing across modes beyond what two indexings by one build differ in: {code_made}")
    print("\n2. Answers (bench.py answers: every query under each field and every find, sha256)")
    answers = {}
    for t in TREES:
        for m in MODES:
            for c in CORPORA:
                j = json.loads((s / "answers" / f"{t}-{m}-{c}.json").read_text(encoding="utf-8"))
                answers[(t, m, c)] = j["answers"]
    bad = 0
    for c in CORPORA:
        n = len(answers[("A", "S", c)])
        for t in TREES:
            for m in MODES:
                a, b = answers[("A", "S", c)], answers[(t, m, c)]
                keys = [k for k in a if k != "status"]
                differ = [k for k in keys if a[k] != b.get(k)]
                status = "same" if a["status"] == b["status"] else "differs"
                bad += len(differ)
                print(f"   {c} {t}-{m} against A-S: {len(keys) - len(differ)} of {len(keys)} answers the same"
                      + (f"; differ: {differ[:5]}" if differ else "") + f"; status line {status}")
        same_tree = all(answers[(t, m, c)] == answers[(t, 'S', c)] for t in TREES for m in MODES)
        print(f"   {c}: every mode answers exactly as S in its own tree, status included: {same_tree} ({n} rows)")
    print(f"   answers differing from A-S: {bad}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
