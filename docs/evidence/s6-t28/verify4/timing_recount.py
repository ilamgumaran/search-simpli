"""S6-T28 verifier, fourth pass (V5): rework 4's timing run recounted from the committed rows, written apart from the
harness's summarize.py and the builder's writer_summary.py, from the rule as orders.txt states it. No timed run.

    python3 -I timing_recount.py EVIDENCE_DIR ORDERS.txt

Set A: T = max(10 us, 1 % of main's five-run median); d(v) = median over runs of (v - main); a judged cell (open, warm
query, find) fails when d(head) >= T and d(head) - max(d(main2), d(cl), d(ci)) >= T. Within margin: d(head) >= T and
the cell passes. Band: head above every other build in 3 or more runs. Also: each run file holds each build and corpus
once, in the orders' Latin-square order; every 5-minute load before a process is below 4.0; the refused partial rows
are not among the rows used. Set B: per build, corpus and kind the median of each run's rounds, then the median over
runs; P3's bar is the head's build more than 15 % over main's.
"""
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ev, orders = Path(sys.argv[1]), Path(sys.argv[2]).read_text(encoding="utf-8")
order = {}
for line in orders.splitlines():
    if ":" in line and line.split(":")[0] in {f"{k}{i}" for k in ("run", "corpora", "writer", "wcorpora") for i in range(1, 6)}:
        k, v = line.split(":", 1)
        order[k] = v.split()

problems = []
vals = defaultdict(lambda: defaultdict(dict))
answers = defaultdict(set)
loads5 = []
used = set()
for r in range(1, 6):
    rows = [json.loads(x) for x in (ev / f"query-run{r}.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    seq = [(row["index"].rstrip("/").split("/")[-1], row["variant"]) for row in rows]
    want = [(c, b) for c in order[f"corpora{r}"] for b in order[f"run{r}"]]
    if seq != want:
        problems.append(f"query-run{r}: order {seq} is not the orders' {want}")
    for row in rows:
        if row["round"] != r:
            problems.append(f"query-run{r}: a row of round {row['round']}")
        corpus, v = row["index"].rstrip("/").split("/")[-1], row["variant"]
        if v == "head" and "/idx/head/" not in row["index"] or v != "head" and f"/idx/{v}/" not in row["index"]:
            problems.append(f"query-run{r}: {v} opened {row['index']}")
        loads5.append(row["load_before"][1])
        used.add(json.dumps(row, sort_keys=True))
        vals[(corpus, "open", "")][v][r] = row["open"]["p50_ms"]
        for c in row["warm"]:
            k = (corpus, "warm " + c["field"], c["query"])
            vals[k][v][r] = c["p50_ms"]
            answers[k].add(c["answer_sha256"])
        for c in row["find"]:
            k = (corpus, "find", f"{c['mode']} {c['query']}")
            vals[k][v][r] = c["p50_ms"]
            answers[k].add(c["answer_sha256"])
pp = ev / "refused-partial-query-run3.jsonl"
partial = [json.loads(x) for x in pp.read_text(encoding="utf-8").splitlines() if x.strip()] if pp.exists() else []
in_used = sum(json.dumps(p, sort_keys=True) in used for p in partial)
print(f"set A: 5 run files, {len(used)} rows; Latin-square order and rounds as orders.txt: "
      f"{'yes' if not problems else 'NO'}; 5-minute load before each process {min(loads5):.2f}-{max(loads5):.2f} "
      f"(bar 4.0: {'all below' if max(loads5) < 4.0 else 'NOT all below'})")
print(f"refused partial rows of run 3: {len(partial)}, of which {in_used} are among the rows used; their (corpus, build): "
      + ", ".join(f"{p['index'].rstrip('/').split('/')[-1]} {p['variant']}" for p in partial))
for p in problems:
    print("  problem:", p)

groups = ["open", "warm content", "warm filename", "warm both", "find"]
tally = defaultdict(lambda: [0, 0])
band_n = defaultdict(int)
fails, margin = [], []
multi_answer = 0
for k in sorted(vals):
    corpus, group, name = k
    by = vals[k]
    runs = sorted(set.intersection(*(set(by[v]) for v in ("main", "main2", "cl", "ci", "head"))))
    assert runs == [1, 2, 3, 4, 5], (k, runs)
    m = statistics.median(by["main"][r] for r in runs)
    t = max(0.010, m / 100)
    d = {v: statistics.median(by[v][r] - by["main"][r] for r in runs) for v in ("main2", "cl", "ci", "head")}
    ctl = max(d["main2"], d["cl"], d["ci"])
    band = sum(all(by["head"][r] > by[v][r] for v in ("main", "main2", "cl", "ci")) for r in runs)
    fail = d["head"] >= t and d["head"] - ctl >= t
    tally[(corpus, group)][1 if fail else 0] += 1
    band_n[corpus] += band >= 3
    if k in answers and len(answers[k]) != 1:
        multi_answer += 1
    row = (f"{corpus} | {group} {name}".strip() + f" | main {m * 1000:.1f} | d(head) {d['head'] * 1000:+.1f} | "
           f"{100 * d['head'] / m:+.1f} % | T {t * 1000:.1f} | head - largest control {(d['head'] - ctl) * 1000:+.1f} | "
           f"d(main2) {d['main2'] * 1000:+.1f} | band {band}/5")
    if fail:
        fails.append(row)
    elif d["head"] >= t:
        margin.append(row)

print("\nset A by corpus and group (pass / fail):")
for corpus in ("prose-10k", "tamil-10k", "timing-10k"):
    cells = sum(sum(tally[(corpus, g)]) for g in groups)
    f = sum(tally[(corpus, g)][1] for g in groups)
    print(f"  {corpus}: {cells} cells, {cells - f} pass, {f} fail, {band_n[corpus]} band excursions; "
          + "; ".join(f"{g} {tally[(corpus, g)][0]}/{tally[(corpus, g)][1]}" for g in groups))
total = sum(sum(v) for v in tally.values())
nf = sum(v[1] for v in tally.values())
print(f"  all: {total} cells, {total - nf} pass, {nf} fail, {sum(band_n.values())} band excursions; "
      f"cells with more than one answer: {multi_answer}")
# Outside the rule, for the reader only: the same test with a build that is not the head in the head's place and the
# other two non-main builds as its controls. main2 is main's code built again; cl and ci are main plus never-run code.
for probe, ctls in (("main2", ("cl", "ci")), ("cl", ("main2", "ci")), ("ci", ("main2", "cl"))):
    n_fail = []
    for k in sorted(vals):
        by = vals[k]
        m = statistics.median(by["main"][r] for r in range(1, 6))
        t = max(0.010, m / 100)
        d = {v: statistics.median(by[v][r] - by["main"][r] for r in range(1, 6)) for v in (probe, *ctls)}
        if d[probe] >= t and d[probe] - max(d[c] for c in ctls) >= t:
            n_fail.append(f"{k[0]} {k[1]} {k[2]}".strip())
    print(f"  outside the rule: {probe} in the head's place, controls {','.join(ctls)}: {len(n_fail)} of {total} cells "
          f"would fail{': ' + '; '.join(n_fail) if n_fail else ''}")
print(f"\nfailing cells ({len(fails)}):")
for r in fails:
    print("  " + r)
print(f"\nwithin the margin: d(head) >= T but passing ({len(margin)}):")
for r in margin:
    print("  " + r)

# Set B.
wrows = []
for r in range(1, 6):
    rows = [json.loads(x) for x in (ev / f"writer-run{r}.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    turns = []
    for row in rows:
        t = (row["corpus"], row["build"])
        if not turns or turns[-1] != t:
            turns.append(t)
    want = [(c, b) for c in order[f"wcorpora{r}"] for b in order[f"writer{r}"]]
    print(f"\nset B run {r}: {len(rows)} rows; turns in the orders' order: {'yes' if turns == want else 'NO ' + str(turns)}; "
          f"rounds per turn and kind: {sorted({(sum(1 for x in rows if (x['corpus'], x['build'], x['kind']) == (c, b, k))) for c, b in want for k in ('build', 'update')})}; "
          f"slept {sum(1 for x in rows if x['slept'])}", end="")
    wrows += rows
print()
per = defaultdict(list)
for row in wrows:
    if not row["slept"]:
        per[(row["build"], row["corpus"], row["kind"], row["run"])].append(row["ms"])
med = defaultdict(list)
for (b, c, k, r), v in per.items():
    med[(b, c, k)].append(statistics.median(v))
print("\nset B: median over runs of the per-run medians, ms; head against main")
for c in ("timing-10k", "prose-10k", "tamil-10k"):
    parts = []
    for k in ("build", "update"):
        mm = {b: statistics.median(med[(b, c, k)]) for b in ("main", "main2", "ci", "head")}
        parts.append(f"{k} main {mm['main']:.1f} / main2 {mm['main2']:.1f} / ci {mm['ci']:.1f} / head {mm['head']:.1f}, "
                     f"head {mm['head'] - mm['main']:+.1f} ms ({100 * (mm['head'] - mm['main']) / mm['main']:+.1f} %)")
    pct = 100 * (statistics.median(med[("head", c, "build")]) - statistics.median(med[("main", c, "build")])) / statistics.median(med[("main", c, "build")])
    print(f"  {c}: " + "; ".join(parts) + f"; P3 bar (build over 15 %): {'SHORTFALL' if pct > 15 else 'met'}")
