#!/usr/bin/env python3
"""S6-T29 Part 2 verifier: tally guard_check.sh's runs.jsonl (or the builder's guard_runs.sh NAME.jsonl files).

    python3 -I guard_tally.py LIMIT FILE [FILE ...]

Per library and query: runs, median and range of the 1k and 10k figures and their ratio; runs over LIMIT; runs whose
10k figure is over 2 ms; and, per run, which queries would fail at LIMIT on growth and which only on the 2 ms bound
(the test asserts growth first inside each query's subTest). With guard_check.sh's rows also the recorded verdicts and
AssertionError lines. Not part of any library.
"""
import json, statistics, sys
from collections import defaultdict

limit = float(sys.argv[1])
runs = defaultdict(list)
for f in sys.argv[2:]:
    for line in open(f, encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            runs[r["lib"]].append(r)
for lib, rs in runs.items():
    ok = sum(1 for r in rs if r["verdict"].startswith("OK"))
    print(f"{lib}: {len(rs)} runs, recorded verdict OK in {ok}")
    for q in [row["query"] for row in rs[0]["rows"]]:
        get = lambda k: [row[k] for r in rs for row in r["rows"] if row["query"] == q]
        s, l, g = get("ms_1k"), get("ms_10k"), get("growth")
        print(f"  {q!r:50} 1k {statistics.median(s):.4f} ({min(s):.4f}-{max(s):.4f})  10k {statistics.median(l):.4f}"
              f" ({min(l):.4f}-{max(l):.4f})  ratio {statistics.median(g):.2f} ({min(g):.2f}-{max(g):.2f})"
              f"  over {limit:g}: {sum(x > limit for x in g)}/{len(g)}  10k>2ms: {sum(x > 2.0 for x in l)}/{len(l)}")
    growth_fail_runs = only2ms_runs = 0
    per_run_growth = defaultdict(int)
    for r in rs:
        gf = [row["query"] for row in r["rows"] if row["growth"] > limit]
        bf = [row["query"] for row in r["rows"] if row["growth"] <= limit and row["ms_10k"] > 2.0]
        per_run_growth[len(gf)] += 1
        growth_fail_runs += bool(gf)
        only2ms_runs += (not gf) and bool(bf)
    print(f"  at {limit:g}: runs with >=1 growth failure {growth_fail_runs}/{len(rs)}; runs failing on 2 ms alone"
          f" {only2ms_runs}/{len(rs)}; growth failures per run {dict(sorted(per_run_growth.items()))}")
    if "assertions" in rs[0]:
        kinds = defaultdict(int)
        for r in rs:
            for a in r["assertions"]:
                kinds[a.split(" : ", 1)[-1]] += 1
        for k, v in sorted(kinds.items()):
            print(f"    recorded assertion {k}: {v}")
