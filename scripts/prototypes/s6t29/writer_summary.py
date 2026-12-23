#!/usr/bin/env python3
"""S6-T29 Part 1, ruling 4 (the writer's speed against today): summarise scripts/prototypes/s6t28/part2/writer_times.py's
rows for set W of this folder's orders.txt. Not part of any library; not a rule.

    python3 -I writer_summary.py BASE WRITER_RUN.jsonl...

As S6-T28's writer summary (scripts/prototypes/s6t28/timing/writer_summary.py), with the base named: per build,
corpus and kind (`build`, `update`), the median of each run's rounds (rows marked `slept` left out), then the median
over runs of those per-run medians; every other build against BASE as added ms and per cent, and per run (the spread).
"""
import json
import statistics
import sys
from collections import defaultdict

base = sys.argv[1]
rows = [json.loads(line) for path in sys.argv[2:] for line in open(path, encoding="utf-8") if line.strip()]
per_run = defaultdict(list)
slept = sum(1 for r in rows if r["slept"])
for row in rows:
    if not row["slept"]:
        per_run[(row["build"], row["corpus"], row["kind"], row["run"])].append(row["ms"])
medians = defaultdict(dict)
for (build, corpus, kind, run), values in per_run.items():
    medians[(build, corpus, kind)][run] = statistics.median(values)
loads = [row["load_before"][1] for row in rows]
print(f"rows {len(rows)}; slept (dropped) {slept}; runs {sorted({r['run'] for r in rows})}; "
      f"5-minute load before each turn {min(loads):.2f}-{max(loads):.2f}")
builds = sorted({r["build"] for r in rows}, key=lambda b: (b != base, b))
for kind in ("build", "update"):
    print(f"\n## {kind}: median over runs of each run's median of rounds, ms; against {base}")
    for corpus in sorted({r["corpus"] for r in rows}):
        b0 = medians[(base, corpus, kind)]
        m0 = statistics.median(b0.values())
        parts = [f"{base} {m0:.1f}"]
        for build in builds[1:]:
            mb = medians[(build, corpus, kind)]
            m = statistics.median(mb.values())
            paired = [mb[r] - b0[r] for r in sorted(b0) if r in mb]
            parts.append(f"{build} {m:.1f} ({m - m0:+.1f} ms, {(m - m0) / m0 * 100:+.1f} %; per run "
                         + " ".join(f"{p:+.0f}" for p in paired) + ")")
        print(f"{corpus:11} " + "; ".join(parts))
