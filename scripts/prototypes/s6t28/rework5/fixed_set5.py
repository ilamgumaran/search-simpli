#!/usr/bin/env python3
"""S6-T28 rework 5, rulings Y1 and Y4: one diagnostic experiment read on the second fixed set (docs/tasks/S6-T28.md,
"The second fixed diagnostic set"). Outside the rule of 2026-11-17; not part of any library.

    fixed_set5.py EXPERIMENT ROWS.jsonl ...

Rows are scripts/prototypes/s6t9/bench.py rows of four variants: main, main2, head (8617b26's library) and
EXPERIMENT, each on its own copy of main's index. Per cell, as summarize.py computes it: m = median over runs of
main, T = max(10 us, 1 % of m), d(v) = median over runs of (v - main), paired by run.

The set: the six cells that failed in rework 4's timing run, the six that passed there within the margin, and the
34 cells of the first fixed set (rework4/fixed_set.py) as a guard; 43 distinct cells.
The experiment passes when (a) each of the six is within T of main and of main2: d(EXPERIMENT) < T and
d(EXPERIMENT) - d(main2) < T; and (b) no cell of the 43 has d(EXPERIMENT) >= T and d(EXPERIMENT) - d(main2) >= T
(the rule's test with main2 as the only control).
"""
import json
import statistics
import sys
from collections import defaultdict

SIX = [("prose-10k", "find phrase bottle and orchard"), ("prose-10k", "find words the within"),
       ("tamil-10k", "warm both கீகசை"), ("tamil-10k", "warm both கீகசை றூகுஞங்கள்"),
       ("tamil-10k", "find phrase டூகனை சேகணம் சூகஞம்"), ("tamil-10k", "find prefix டூகன*")]
MARGIN = [("prose-10k", "find phrase you get bowls"), ("prose-10k", "find words within"),
          ("tamil-10k", "warm both டூகனை"), ("tamil-10k", "warm both டூகனை சைகீளையில்"),
          ("tamil-10k", "find words கீகசை"), ("timing-10k", "open")]
FIRST = [("prose-10k", "find phrase you get bowls"), ("tamil-10k", "find words கீகசை"),
         ("timing-10k", "find words from"), ("timing-10k", "open")]


def group(corpus: str, name: str) -> str:
    if (corpus, name) in SIX:
        return "six"
    if (corpus, name) in MARGIN:
        return "margin"
    if (corpus, name) in FIRST or (corpus == "prose-10k" and name.startswith(("warm filename ", "warm both "))):
        return "first"
    return ""


def main(argv: list[str]) -> int:
    exp = argv[1]
    variants = ["main", "main2", "head", exp]
    values = defaultdict(lambda: defaultdict(dict))
    for path in argv[2:]:
        for line in open(path, encoding="utf-8"):
            r = json.loads(line)
            corpus = r["index"].rstrip("/").split("/")[-1]
            v, run = r["variant"], r["round"]
            values[(corpus, "open")][v][run] = r["open"]["p50_ms"]
            for c in r["warm"]:
                values[(corpus, f"warm {c['field']} {c['query']}")][v][run] = c["p50_ms"]
            for c in r.get("find", []):
                values[(corpus, f"find {c['mode']} {c['query']}")][v][run] = c["p50_ms"]
    cells = sorted(k for k in values if group(*k))
    order = {"six": 0, "margin": 1, "first": 2}
    cells.sort(key=lambda k: (order[group(*k)], k))
    print(f"experiment {exp}; {len(cells)} cells; in us: main, d(main2), d(head), d({exp}), T")
    six_bad, bad, prose = [], [], []
    for key in cells:
        by = values[key]
        runs = [r for r in by["main"] if all(r in by.get(v, {}) for v in variants)]
        m = statistics.median(by["main"][r] for r in runs)
        t = max(0.010, m / 100)
        d = {v: statistics.median(by[v][r] - by["main"][r] for r in runs) for v in variants[1:]}
        g = group(*key)
        if g == "six" and not (d[exp] < t and d[exp] - d["main2"] < t):
            six_bad.append(key)
        flag = d[exp] >= t and d[exp] - d["main2"] >= t
        bad += [key] if flag else []
        if key[0] == "prose-10k" and key[1].startswith(("warm filename ", "warm both ")):
            prose.append((d["head"], d[exp]))
        print(f"  {g:6} {key[0]:11} {key[1][:38]:38} {m * 1000:9.1f} {d['main2'] * 1000:+8.1f} "
              f"{d['head'] * 1000:+8.1f} {d[exp] * 1000:+8.1f} {t * 1000:6.1f}"
              f"{'  over T and main2 by T' if flag else ''} ({len(runs)} runs)")
    if prose:
        print(f"prose-10k warm filename and both, {len(prose)} cells: median d(head) "
              f"{statistics.median(p[0] for p in prose) * 1000:+.1f} us, median d({exp}) "
              f"{statistics.median(p[1] for p in prose) * 1000:+.1f} us")
    print(f"(a) of the six, not within T of main and main2: {len(six_bad)}; (b) cells over T and main2 by T: {len(bad)}")
    print(f"verdict: {exp} {'PASSES' if not six_bad and not bad else 'does not pass'} on the second fixed set")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
