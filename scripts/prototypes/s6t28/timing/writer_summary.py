#!/usr/bin/env python3
"""S6-T28 timing, set B (ruling P3): summarise writer_times.py's rows as orders.txt says. Not part of any library.

    writer_summary.py WRITER_RUN.jsonl...

Per build, corpus and kind (`build`, `update`): the median of each run's rounds (rows marked `slept` left out), then
the median over runs of those per-run medians. Each other build is given against main's as added ms and per cent.
P3's bar: the head's full build more than 15 % slower than main's on any corpus is a shortfall.
"""
import json
import statistics
import sys
from collections import defaultdict

rows = [json.loads(line) for path in sys.argv[1:] for line in open(path, encoding="utf-8") if line.strip()]
per_run = defaultdict(list)
slept = 0
for row in rows:
    if row["slept"]:
        slept += 1
        continue
    per_run[(row["build"], row["corpus"], row["kind"], row["run"])].append(row["ms"])
medians = defaultdict(list)
for (build, corpus, kind, run), values in per_run.items():
    medians[(build, corpus, kind)].append(statistics.median(values))
loads = [row["load_before"][1] for row in rows]
print(f"rows {len(rows)}; slept (dropped) {slept}; runs {sorted({r['run'] for r in rows})}; "
      f"5-minute load before each turn {min(loads):.2f}-{max(loads):.2f}")
builds = ["main", "main2", "ci", "head"]
for kind in ("build", "update"):
    print(f"\n{kind}: median over runs of the per-run medians, ms (per-run medians in brackets); against main")
    for corpus in ("timing-10k", "prose-10k", "tamil-10k"):
        base = statistics.median(medians[("main", corpus, kind)])
        for build in builds:
            values = medians[(build, corpus, kind)]
            m = statistics.median(values)
            runs = " ".join(f"{v:.1f}" for v in values)
            rel = "" if build == "main" else f"  {m - base:+.1f} ms ({(m - base) / base * 100:+.1f} %)"
            print(f"  {corpus:<11} {build:<6} {m:8.1f} [{runs}]{rel}")
print()
for corpus in ("timing-10k", "prose-10k", "tamil-10k"):
    base = statistics.median(medians[("main", corpus, "build")])
    head = statistics.median(medians[("head", corpus, "build")])
    pct = (head - base) / base * 100
    print(f"P3 bar, {corpus}: head's full build {pct:+.1f} % against main's: {'SHORTFALL (over 15 %)' if pct > 15 else 'met'}")
