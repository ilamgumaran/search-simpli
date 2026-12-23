#!/usr/bin/env python3
"""S6-T29 Part 2 verifier: set AF (F's A/A) judged again from the raw rows, written apart from the builder's scripts
and from S6-T14's summarize.py. Not part of any library.

    python3 -I aa_recount.py ROWS.jsonl ...

The rule of 2026-11-17 (docs/process/ROLES.md): for a cell, T = max(0.010 ms, 1 % of main's five-run median); the
cell fails when the five-run median of (head - main), paired by run, is at or above T and exceeds by at least T the
largest five-run median of (control - main) over main2 and the placement controls. Judged cells per corpus: open,
every warm query (field, query) and every find (mode, query), each by its p50. A band excursion (tabulated, never
failing) is head above every other variant in 3 or more of the runs.

For each arrangement (each of Faa1, Faa2, Faa3 the head once, as orders-aa.txt's three commands give them: head
Faa1 with main Faa2; head Faa2 with main Faa3; head Faa3 with main Faa1; the third Faa build, Fcl and Fci the
controls), prints the failing cells, the cells nearest failing, the band excursions per corpus with their d%, and,
for every variant, how many cells it is above every other variant in 3 or more runs (which does not depend on the
arrangement). Also the number of distinct answer digests per cell over every variant and run.
"""
import json
import statistics
import sys
from collections import defaultdict

ARRANGEMENTS = [("Faa1", "Faa2", ["Faa3", "Fcl", "Fci"]),
                ("Faa2", "Faa3", ["Faa1", "Fcl", "Fci"]),
                ("Faa3", "Faa1", ["Faa2", "Fcl", "Fci"])]

vals = defaultdict(lambda: defaultdict(dict))   # cell -> variant -> run -> ms
answers = defaultdict(set)
rows = 0
for path in sys.argv[1:]:
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        rows += 1
        corpus = r["index"].rstrip("/").rsplit("/", 1)[-1]
        v, run = r["variant"], r["round"]
        vals[(corpus, "open", "")][v][run] = r["open"]["p50_ms"]
        for c in r["warm"]:
            k = (corpus, "warm", f"{c['field']} {c['query']}")
            vals[k][v][run] = c["p50_ms"]
            answers[k].add(c["answer_sha256"])
        for c in r.get("find", []):
            k = (corpus, "find", f"{c['mode']} {c['query']}")
            vals[k][v][run] = c["p50_ms"]
            answers[k].add(c["answer_sha256"])

cells = sorted(vals)
variants = sorted({v for k in cells for v in vals[k]})
runs = sorted({run for k in cells for v in vals[k] for run in vals[k][v]})
print(f"rows {rows}; runs {runs}; variants {variants}; judged cells {len(cells)}"
      f" ({', '.join(f'{c} {sum(1 for k in cells if k[0] == c)}' for c in sorted({k[0] for k in cells}))})")
incomplete = [k for k in cells if any(len(vals[k].get(v, {})) != len(runs) for v in variants)]
print(f"cells missing a variant or run: {len(incomplete)}")
multi = [k for k in cells if k in answers and len(answers[k]) != 1]
print(f"cells with answers: {sum(1 for k in cells if k in answers)}; with more than one answer digest: {len(multi)}")

failing = {}
for head, main, controls in ARRANGEMENTS:
    fails, near, band = [], [], defaultdict(list)
    for k in cells:
        by = vals[k]
        m = statistics.median(by[main][r] for r in runs)
        t = max(0.010, m / 100)
        d = {v: statistics.median(by[v][r] - by[main][r] for r in runs) for v in [head] + controls}
        h = d[head]
        margin = h - max(d[c] for c in controls)
        if h >= t and margin >= t:
            fails.append(k)
        near.append((min(h / t, margin / t), k, h, margin, t, m))
        above = sum(1 for r in runs if all(by[head][r] > by[v][r] for v in variants if v != head))
        if above >= 3:
            band[k[0]].append((100 * h / m, k))
    failing[head] = set(fails)
    print(f"\narrangement head {head} / main {main} / controls {','.join(controls)}: {len(fails)} failing of {len(cells)}")
    for k in fails:
        print(f"  FAIL {k}")
    for score, k, h, margin, t, m in sorted(near, reverse=True)[:3]:
        print(f"  nearest: {k[0]} {k[1]} {k[2]}: d(head) {h * 1000:+.1f} us, d(head) - max control {margin * 1000:+.1f} us,"
              f" T {t * 1000:.1f} us, main {m * 1000:.1f} us")
    for corpus in sorted({k[0] for k in cells}):
        b = band.get(corpus, [])
        rng = f"; d% {min(p for p, _ in b):+.1f} to {max(p for p, _ in b):+.1f}" if b else ""
        print(f"  band excursions {corpus}: {len(b)}{rng}")

print(f"\ncells failing in more than one arrangement: "
      f"{sum(1 for k in cells if sum(k in f for f in failing.values()) > 1)}")
print("\nper variant: cells where it is above every other variant in >= 3 of 5 runs (any arrangement)")
for v in variants:
    per = defaultdict(int)
    for k in cells:
        by = vals[k]
        if sum(1 for r in runs if all(by[v][r] > by[w][r] for w in variants if w != v)) >= 3:
            per[k[0]] += 1
    print(f"  {v}: {dict(sorted(per.items()))}")
