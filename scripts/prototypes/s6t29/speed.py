#!/usr/bin/env python3
"""S6-T29 Part 1, ruling 4 (speed against today): each read cell of S6-T14's harness, a candidate's build of
28592b6 against 28592b6 as committed (S), from run_timing.sh's rows. Not part of any library; not a rule.

    python3 -I speed.py BASE VARIANT[,VARIANT...] ROWS.jsonl ...

Cells as scripts/prototypes/s6t14/summarize.py reads them (open, every warm query by field, every find; the first
query, find, file-name and `both` query after an open shown apart). Per cell and variant v: m = the five-run median
of BASE, T = max(0.010 ms, 1 % of m) (the rule's threshold, used here only to sort cells), d(v) = the median over runs
of (v - BASE) paired by run, d% = d / m. A cell is "faster" when d <= -T, "slower" when d >= T, else "within". Per
corpus and cell group: the counts, and the median and range of d%. `answers` is the number of distinct answer digests
over every row of the cell (1: every build and run answered alike). Times in ms in the rows, shown in us.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict

JUDGED = ("open", "warm", "find")
SHOWN = ("first_query", "first_find", "first_filename", "first_both")


def group(key) -> str:
    if key[1] == "warm":
        return "warm " + key[2].split(" ", 1)[0]
    return key[1]


def main(argv: list[str]) -> int:
    base, variants = argv[1], argv[2].split(",")
    values = defaultdict(lambda: defaultdict(dict))
    answers = defaultdict(set)
    runs = set()
    for path in argv[3:]:
        for line in open(path, encoding="utf-8"):
            r = json.loads(line)
            corpus = r["index"].rstrip("/").split("/")[-1]
            v, run = r["variant"], r["round"]
            runs.add(run)
            values[(corpus, "open", "")][v][run] = r["open"]["p50_ms"]
            for kind in SHOWN:
                if r.get(kind):
                    values[(corpus, kind, "")][v][run] = r[kind]["p50_ms"]
            for c in r["warm"]:
                key = (corpus, "warm", f"{c['field']} {c['query']}")
                values[key][v][run] = c["p50_ms"]
                answers[key].add(c["answer_sha256"])
            for c in r.get("find", []):
                key = (corpus, "find", f"{c['mode']} {c['query']}")
                values[key][v][run] = c["p50_ms"]
                answers[key].add(c["answer_sha256"])
    runs = sorted(runs)
    print(f"runs {runs}; base {base}; variants {variants}")
    summary = defaultdict(lambda: defaultdict(list))
    for corpus in sorted({k[0] for k in values}):
        print(f"\n## {corpus}\n{'cell':44}{base + ' us':>12}" + "".join(f"{'d ' + v:>11}{'d%':>8}" for v in variants)
              + "  answers")
        keys = sorted((k for k in values if k[0] == corpus), key=lambda k: ((JUDGED + SHOWN).index(k[1]), k[2]))
        for key in keys:
            by = values[key]
            common = [r for r in runs if all(r in by.get(v, {}) for v in [base, *variants])]
            if not common:
                print(f"{key[1] + ' ' + key[2]:44}  missing in some variant")
                continue
            m = statistics.median(by[base][r] for r in common)
            t = max(0.010, m / 100)
            line = f"{(key[1] + ' ' + key[2]).strip()[:43]:44}{m * 1000:12.1f}"
            for v in variants:
                d = statistics.median(by[v][r] - by[base][r] for r in common)
                line += f"{d * 1000:+11.1f}{100 * d / m:+8.1f}"
                if key[1] in JUDGED:
                    s = summary[(corpus, group(key))][v]
                    s.append((d, t, 100 * d / m))
            print(line + (f"  {len(answers[key])}" if key in answers else ""))
    print("\n## per corpus and cell group (judged cells): faster / within / slower by T; median d% [min, max]")
    for (corpus, grp), per in sorted(summary.items()):
        parts = []
        for v in variants:
            s = per[v]
            faster = sum(1 for d, t, _ in s if d <= -t)
            slower = sum(1 for d, t, _ in s if d >= t)
            pct = [p for _, _, p in s]
            parts.append(f"{v}: {faster}/{len(s) - faster - slower}/{slower}, {statistics.median(pct):+.1f} % "
                         f"[{min(pct):+.1f}, {max(pct):+.1f}]")
        print(f"{corpus:11} {grp:15} " + "; ".join(parts))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
