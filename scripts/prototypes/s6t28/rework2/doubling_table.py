#!/usr/bin/env python3
"""S6-T28 rework 2, ruling T2: the doubling table from `doubling_bench`'s output.

    python3 -I scripts/prototypes/s6t28/rework2/doubling_table.py BENCH_OUTPUT

For each shape and each of the two timed paths (`fieldsKept`, as a build runs it; `fields`, nothing shared): the
time per byte at each size; "growth", the per-byte time at the largest size over that at the smallest (flat is 1.0
or below; a quadratic rule doubles it with each doubling, 8.0 from 1 to 8 MiB); and "x prose", the per-byte time at
the largest size over `prose`'s at that same size, on the same path (the ruling's limit is 10)."""

import re
import sys
from collections import defaultdict

LINE = re.compile(r"^(body|head)\.([a-z0-9-]+)\.(\w+)\.?\w*\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$")
ORDER = {"16k": 0, "32k": 1, "64k": 2, "1m": 0, "2m": 1, "4m": 2, "8m": 3}

rows = defaultdict(dict)
for line in open(sys.argv[1], encoding="utf-8"):
    m = LINE.match(line.strip())
    if m:
        group, shape, size = m.group(1), m.group(2), m.group(3)
        rows[(group, shape)][size] = (float(m.group(6)), float(m.group(8)))

worst = 0.0
over = []
for group in ("body", "head"):
    sizes = sorted({s for (g, _), v in rows.items() if g == group for s in v}, key=ORDER.get)
    print(f"\n{group} shapes, ns per byte at " + ", ".join(sizes) + " (fieldsKept / fields)")
    print("| shape | " + " | ".join(sizes) + " | growth | x prose |")
    print("| --- | " + " | ".join("---:" for _ in sizes) + " | ---: | ---: |")
    prose = rows[(group, "prose")][sizes[-1]]
    for (g, shape), v in sorted(rows.items()):
        if g != group:
            continue
        cells = [f"{v[s][0]:.2f} / {v[s][1]:.2f}" for s in sizes]
        growth = [v[sizes[-1]][k] / v[sizes[0]][k] for k in (0, 1)]
        times = [v[sizes[-1]][k] / prose[k] for k in (0, 1)]
        worst = max(worst, *times)
        if max(times) > 10:
            over.append(f"{group} {shape} ({times[0]:.1f} / {times[1]:.1f})")
        print(f"| {shape} | " + " | ".join(cells) + f" | {growth[0]:.2f} / {growth[1]:.2f} | {times[0]:.1f} / {times[1]:.1f} |")
print(f"\nthe most a shape costs over prose, per byte, at the largest size: {worst:.1f} times")
print("over ten times prose on either path: " + ("; ".join(over) if over else "none"))
