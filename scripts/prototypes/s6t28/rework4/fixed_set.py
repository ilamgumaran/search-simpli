#!/usr/bin/env python3
"""S6-T28 rework 4, ruling X1: one diagnostic experiment read on the fixed set of 34 cells (docs/tasks/S6-T28.md,
"The fixed diagnostic set"). Outside the rule of 2026-11-17; not part of any library.

    fixed_set.py EXPERIMENT ROWS.jsonl ...

Rows are scripts/prototypes/s6t9/bench.py rows of four variants: main, main2, head and EXPERIMENT, each on its own
copy of main's index. Per cell, as summarize.py computes it: m = median over runs of main, T = max(10 us, 1 % of m),
d(v) = median over runs of (v - main), paired by run. Printed per cell: m, d(main2), d(head), d(EXPERIMENT), T.
The experiment removes the added time when (a) on the 30 prose-10k warm filename and both cells the median of
d(EXPERIMENT) is at most a quarter of the median of d(head), and (b) no cell of the 34 has d(EXPERIMENT) >= T and
d(EXPERIMENT) - d(main2) >= T.
"""
import json
import statistics
import sys
from collections import defaultdict

FINDS = {("prose-10k", "find phrase you get bowls"), ("tamil-10k", "find words கீகசை"),
         ("timing-10k", "find words from")}


def fixed(corpus: str, name: str) -> bool:
    if corpus == "prose-10k" and (name.startswith("warm filename ") or name.startswith("warm both ")):
        return True
    return (corpus, name) in FINDS or (corpus, name) == ("timing-10k", "open")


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
    cells = sorted(k for k in values if fixed(*k))
    print(f"experiment {exp}; {len(cells)} cells of the fixed set; in us: main, d(main2), d(head), d({exp}), T")
    prose_head, prose_exp, bad = [], [], []
    for key in cells:
        by = values[key]
        runs = [r for r in by["main"] if all(r in by.get(v, {}) for v in variants)]
        m = statistics.median(by["main"][r] for r in runs)
        t = max(0.010, m / 100)
        d = {v: statistics.median(by[v][r] - by["main"][r] for r in runs) for v in variants[1:]}
        if key[0] == "prose-10k" and key[1].startswith("warm "):
            prose_head.append(d["head"])
            prose_exp.append(d[exp])
        flag = d[exp] >= t and d[exp] - d["main2"] >= t
        bad += [key] if flag else []
        print(f"  {key[0]:11} {key[1][:40]:40} {m * 1000:9.1f} {d['main2'] * 1000:+8.1f} {d['head'] * 1000:+8.1f} "
              f"{d[exp] * 1000:+8.1f} {t * 1000:6.1f}{'  over T and main2 by T' if flag else ''} ({len(runs)} runs)")
    mh, me = statistics.median(prose_head) * 1000, statistics.median(prose_exp) * 1000
    print(f"prose-10k warm filename and both, 30 cells: median d(head) {mh:+.1f} us, median d({exp}) {me:+.1f} us")
    removed = me <= mh / 4 and not bad
    print(f"(a) median at most a quarter of head's: {'yes' if me <= mh / 4 else 'no'}; "
          f"(b) cells over T and over main2 by T: {len(bad)}")
    print(f"verdict: {exp} {'REMOVES' if removed else 'does not remove'} the added time on the fixed set")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
