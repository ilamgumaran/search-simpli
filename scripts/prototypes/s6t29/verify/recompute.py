#!/usr/bin/env python3
"""S6-T29 verify: recompute the timed sets' headline numbers from the committed rows, written apart from the
builder's speed.py, summarize.py, aa_cells.py and writer_summary.py. Not part of any library; not a rule.

    python3 -I recompute.py TIMING_DIR ORDERS [S6-T28_TIMING_DIR]

1. Shape: every rows file holds exactly the processes its `run<N>:` / `corpora<N>:` (or `writer<N>:` /
   `wcorpora<N>:`) lines order, in that order, once each; every set's runs are its `runs:` line.
2. The rule of 2026-11-17 (docs/process/ROLES.md) for each pair and A/A arrangement: per cell, m = median over runs
   of main; T = max(10 us, 1 % of m); d(v) = median over runs of (v - main), paired by run; FAIL when d(head) >= T
   and d(head) - max(d(main2), d(controls)) >= T.
3. Speed of a candidate against S: per cell, d = median paired difference; faster d <= -T, slower d >= T; per
   corpus and group (open, warm <field>, find) the median d%.
4. The writer: per build, corpus, kind and run the median of rounds (slept rows dropped); median over runs.
"""
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

med = st.median


def orders(path):
    o = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        o[k] = v.split()
    return o


def load_reads(tdir, runs):
    cells = defaultdict(lambda: defaultdict(dict))  # (corpus, cell) -> variant -> run -> ms
    seq = {}
    digests = defaultdict(set)
    for r in runs:
        rows = [json.loads(x) for x in open(tdir / f"query-run{r}.jsonl", encoding="utf-8") if x.strip()]
        seq[r] = [(x["index"].rstrip("/").rsplit("/", 1)[1], x["variant"], x["round"]) for x in rows]
        for x in rows:
            c, v = x["index"].rstrip("/").rsplit("/", 1)[1], x["variant"]
            assert x["round"] == r
            assert r not in cells[(c, "open")][v], ("duplicate", r, c, v)
            cells[(c, "open")][v][r] = x["open"]["p50_ms"]
            for q in x["warm"]:
                k = (c, f"warm {q['field']} {q['query']}")
                cells[k][v][r] = q["p50_ms"]
                digests[k].add(q["answer_sha256"])
            for q in x["find"]:
                k = (c, f"find {q['mode']} {q['query']}")
                cells[k][v][r] = q["p50_ms"]
                digests[k].add(q["answer_sha256"])
    return cells, seq, digests


def rule(cells, base, head, ctls):
    fails = []
    for k, by in cells.items():
        runs = sorted(by[base])
        m = med(by[base][r] for r in runs)
        t = max(0.010, m / 100)
        d = lambda v: med(by[v][r] - by[base][r] for r in runs)
        h = d(head)
        top = max(d(c) for c in ctls)
        if h >= t and h - top >= t:
            fails.append((k, 100 * h / m, 1000 * h, 1000 * (h - top)))
    return sorted(fails)


def speed(cells, base, v):
    groups = defaultdict(list)
    counts = [0, 0, 0]
    for (c, name), by in cells.items():
        runs = sorted(by[base])
        m = med(by[base][r] for r in runs)
        t = max(0.010, m / 100)
        d = med(by[v][r] - by[base][r] for r in runs)
        counts[0 if d <= -t else 2 if d >= t else 1] += 1
        g = "open" if name == "open" else name.split()[0] if name.startswith("find") else " ".join(name.split()[:2])
        groups[(c, g)].append(100 * d / m)
    return counts, {k: med(p) for k, p in sorted(groups.items())}


def main(argv):
    tdir, o = Path(argv[1]), orders(argv[2])
    sets = {}
    for line in Path(argv[2]).read_text(encoding="utf-8").splitlines():
        if line.startswith("runs:"):
            p = line[5:].split()
            sets[p[0]] = [int(x) for x in p[1:]]
    print("sets ordered:", sets)
    allcells = {}
    for name, runs in sets.items():
        if name == "W":
            continue
        cells, seq, dig = load_reads(tdir, runs)
        for r in runs:
            want = [(c, v, r) for c in o[f"corpora{r}"] for v in o[f"run{r}"]]
            assert seq[r] == want, ("order differs", name, r)
        ncells = len(cells)
        perc = defaultdict(int)
        for c, _ in cells:
            perc[c] += 1
        missing = sum(1 for by in cells.values() for v in by if sorted(by[v]) != runs)
        multi = sum(1 for k in dig if len(dig[k]) != 1)
        print(f"set {name}: runs {runs}, every run's processes exactly as ordered; {ncells} judged cells {dict(perc)}; "
              f"cell-variants missing a run: {missing}; cells with more than one answer digest: {multi}")
        allcells[name] = cells
    report = []
    # speed
    for mode, sname in (("O", "O"), ("F", "F"), ("M", "M")):
        counts, groups = speed(allcells[sname], "S", mode + "C")
        print(f"\nspeed {mode}C against S: faster/within/slower = {counts}")
        for (c, g), p in groups.items():
            print(f"  {c:11} {g:16} median d% {p:+.1f}")
    # pairs
    print()
    pairs = {"O": ("Omain", ["OB", "OC"], {"OB": ["Omain2", "OclB", "OciB"], "OC": ["Omain2", "OclC", "OciC"]}),
             "F": ("Fmain", ["FB", "FC"], {"FB": ["Fmain2", "Fcl", "Fci"], "FC": ["Fmain2", "Fcl", "Fci"]}),
             "M": ("Mmain", ["MB", "MC"], {"MB": ["Mmain2", "MclB", "MciB"], "MC": ["Mmain2", "MclC", "MciC"]})}
    pairfails = {}
    for mode, (base, heads, ctl) in pairs.items():
        for h in heads:
            f = rule(allcells[mode], base, h, ctl[h])
            pairfails[h] = f
            print(f"pair {h} against {base} (controls {ctl[h]}): {len(f)} failing")
            for k, pct, us, over in f:
                print(f"  FAIL {k[0]} {k[1]} {pct:+.1f} % ({us:+.1f} us, {over:+.1f} us past the largest control)")
    # S6-T28's first timing (bf54bd3 in S against 1046936): its failing cells, recomputed from its own rows
    if len(argv) > 3:
        t28 = Path(argv[3])
        cells28, _, _ = load_reads(t28, [1, 2, 3, 4, 5])
        f28 = {k for k, *_ in rule(cells28, "main", "head", ["main2", "cl", "ci"])}
        print(f"\nS6-T28 first timing (head bf54bd3 in S against main): {len(f28)} failing")
        for h in ("OB", "OC", "FC"):
            got = {k for k, *_ in pairfails[h]}
            print(f"  {h}'s failing cells among S6-T28's: {len(got & f28)} of {len(got)}; not among: "
                  + "; ".join(f"{c} {n}" for c, n in sorted(got - f28)))
    # A/A
    print()
    for mode in ("S", "O"):
        s = "AS" if mode == "S" else "AO"
        a = [f"{mode}aa1", f"{mode}aa2", f"{mode}aa3"]
        cl, ci = ("Scl", "Sci") if mode == "S" else ("Ocl", "Oci")
        seen = defaultdict(int)
        # orders.txt: summarize.py Saa2 Saa1 Saa3,...; Saa3 Saa2 Saa1,...; Saa1 Saa3 Saa2,... (BASE HEAD CONTROLS)
        for head, base, main2 in ((a[0], a[1], a[2]), (a[1], a[2], a[0]), (a[2], a[0], a[1])):
            f = rule(allcells[s], base, head, [main2, cl, ci])
            print(f"A/A {mode}: head {head}, main {base}, main2 {main2}: {len(f)} failing")
            for k, pct, us, over in f:
                seen[k] += 1
                print(f"  FAIL {k[0]} {k[1]} {pct:+.1f} %")
        print(f"  cells failing in more than one arrangement: {[k for k, n in seen.items() if n > 1]}")
        # the three other arrangements (main and main2 swapped), not ordered, shown for the rule's noise only
        for head, base, main2 in ((a[0], a[2], a[1]), (a[1], a[0], a[2]), (a[2], a[1], a[0])):
            f = rule(allcells[s], base, head, [main2, cl, ci])
            print(f"  (not ordered) head {head}, main {base}, main2 {main2}: {len(f)} failing "
                  + "; ".join(f"{k[0]} {k[1]} {pct:+.1f} %" for k, pct, _, _ in f))
    # writer
    print()
    w = sets["W"]
    rows = []
    for r in w:
        rr = [json.loads(x) for x in open(tdir / f"writer-run{r}.jsonl", encoding="utf-8") if x.strip()]
        want = [(c, b, k, i) for c in o[f"wcorpora{r}"] for b in o[f"writer{r}"] for k in ("build", "update")
                for i in range(5)]
        got = [(x["corpus"], x["build"], x["kind"], x["round"]) for x in rr]
        assert got == want, ("writer order differs", r)
        rows += rr
    print(f"writer: {len(rows)} rows, every run as ordered; slept {sum(x['slept'] for x in rows)}")
    per = defaultdict(list)
    for x in rows:
        if not x["slept"]:
            per[(x["build"], x["corpus"], x["kind"], int(x["run"]))].append(x["ms"])
    m = defaultdict(list)
    for (b, c, k, r), v in per.items():
        m[(b, c, k)].append(med(v))
    for k in ("build", "update"):
        for c in sorted({x["corpus"] for x in rows}):
            base = med(m[("wS", c, k)])
            parts = [f"wS {base:.1f}"] + [f"{b} {100 * (med(m[(b, c, k)]) - base) / base:+.1f} %"
                                          for b in ("wF", "wM", "wO", "wS2")]
            print(f"  {k:6} {c:11} " + "; ".join(parts))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
