#!/usr/bin/env python3
"""S6-T29 Part 2 verifier, second pass: the lowest and highest growth and 10k p50 per query, per library, over the
guard rows given (guard_runs.sh's NAME.jsonl or guard_check.sh's runs.jsonl). Not part of any library.

    python3 -I guard_extremes.py LABEL=FILE[,FILE...] ...

Each LABEL is tallied on its own; a row's library is its "lib" field (F, S or U). S rows are skipped.
"""
import json, sys
from collections import defaultdict

for arg in sys.argv[1:]:
    label, files = arg.split("=", 1)
    g = defaultdict(lambda: defaultdict(list)); t = defaultdict(lambda: defaultdict(list)); n = defaultdict(int)
    for f in files.split(","):
        for line in open(f, encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            if r["lib"] == "S":
                continue
            n[r["lib"]] += 1
            for row in r["rows"]:
                g[r["lib"]][row["query"]].append(row["growth"]); t[r["lib"]][row["query"]].append(row["ms_10k"])
    for lib in sorted(g):
        print(f"{label} {lib}: {n[lib]} runs")
        for q in g[lib]:
            print(f"  {q[:30]:30} growth {min(g[lib][q]):.2f}-{max(g[lib][q]):.2f}  10k {min(t[lib][q]):.4f}-{max(t[lib][q]):.4f} ms"
                  f"  over 3/7/12: {sum(x > 3 for x in g[lib][q])}/{sum(x > 7 for x in g[lib][q])}/{sum(x > 12 for x in g[lib][q])}")
