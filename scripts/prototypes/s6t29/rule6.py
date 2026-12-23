#!/usr/bin/env python3
"""S6-T29 Part 1, ruling 6 (what the note proposes about the rule, without adopting it): judge timed rows by the
rule of 2026-11-17 as scripts/prototypes/s6t14/summarize.py does, and by variants of its threshold, and say which
cells fail under each. Not part of any library; not a rule.

    python3 -I rule6.py LABEL BASE HEAD CONTROL[,CONTROL...] ROWS.jsonl ...

Per judged cell (open, every warm query, every find; summarize.py's cells): m = median over runs of BASE,
d(v) = median over runs of (v - BASE) paired by run, x = d(HEAD) - max over controls of d(control). Under a threshold
T the cell fails when d(HEAD) >= T and x >= T. Thresholds: the rule's T = max(10 us, 1 % of m), and the variants
max(10 us, 2 %), max(10 us, 3 %), max(20 us, 1 %), max(20 us, 2 %). Prints one line per threshold (the count and
the cells) so that two judgements can be intersected (a cell that fails in two independent sets).
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict

RULES = [("rule  max(10us,1%)", 0.010, 0.01), ("alt   max(10us,2%)", 0.010, 0.02), ("alt   max(10us,3%)", 0.010, 0.03),
         ("alt   max(20us,1%)", 0.020, 0.01), ("alt   max(20us,2%)", 0.020, 0.02)]


def cells(base, head, controls, paths):
    values = defaultdict(lambda: defaultdict(dict))
    runs = set()
    for path in paths:
        for line in open(path, encoding="utf-8"):
            r = json.loads(line)
            corpus = r["index"].rstrip("/").split("/")[-1]
            v, run = r["variant"], r["round"]
            runs.add(run)
            values[(corpus, "open", "")][v][run] = r["open"]["p50_ms"]
            for c in r["warm"]:
                values[(corpus, "warm", f"{c['field']} {c['query']}")][v][run] = c["p50_ms"]
            for c in r.get("find", []):
                values[(corpus, "find", f"{c['mode']} {c['query']}")][v][run] = c["p50_ms"]
    out = {}
    for key, by in values.items():
        vs = [base, head, *controls]
        common = [r for r in sorted(runs) if all(r in by.get(v, {}) for v in vs)]
        if not common:
            continue
        m = statistics.median(by[base][r] for r in common)
        d = {v: statistics.median(by[v][r] - by[base][r] for r in common) for v in vs[1:]}
        out[key] = (m, d[head], d[head] - max(d[c] for c in controls))
    return out


def failing(c, floor, pct):
    return sorted(k for k, (m, h, x) in c.items() if h >= max(floor, pct * m) and x >= max(floor, pct * m))


def main(argv):
    label, base, head, controls = argv[1], argv[2], argv[3], argv[4].split(",")
    c = cells(base, head, controls, argv[5:])
    print(f"{label}: {len(c)} judged cells; head {head} against {base}; controls {','.join(controls)}")
    for name, floor, pct in RULES:
        f = failing(c, floor, pct)
        print(f"  {name}: {len(f)} fail" + ("" if not f else ": " + "; ".join(
            f"{k[0]} {k[1]} {k[2]}".rstrip() + f" ({100 * c[k][1] / c[k][0]:+.1f} %, x {1000 * c[k][2]:+.1f} us)"
            for k in f)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
