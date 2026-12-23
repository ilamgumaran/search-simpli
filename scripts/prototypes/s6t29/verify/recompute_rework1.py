#!/usr/bin/env python3
"""S6-T29 verify, second pass: rework 1's sets R (runs 71-75) and WR (writer runs 81-85) recomputed from the
committed rows with recompute.py's own code (not speed.py or writer_summary.py). Not part of any library; not a rule.

    python3 -I recompute_rework1.py TIMING_DIR ORDERS

Checks every rows file against its orders, then: per pair (S2, Sr, O against S; O against Sr) the cells faster /
within / slower by T (T = max(10 us, 1 % of the base's median), d = median of paired differences), the group medians
of d%, and the cells slower by T; for the writer, each build's median over runs of its per-run median of rounds,
against wS and against wSr, and the per-run medians of the one-file updates.
"""
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recompute as R  # noqa: E402


def cells_by(cells, base, v):
    out = []
    for k, by in cells.items():
        runs = sorted(by[base])
        m = st.median(by[base][r] for r in runs)
        t = max(0.010, m / 100)
        d = st.median(by[v][r] - by[base][r] for r in runs)
        out.append((k, d, t, m))
    return out


def main(argv):
    tdir, o = Path(argv[1]), R.orders(argv[2])
    runs = [71, 72, 73, 74, 75]
    cells, seq, dig = R.load_reads(tdir, runs)
    for r in runs:
        assert seq[r] == [(c, v, r) for c in o[f"corpora{r}"] for v in o[f"run{r}"]], r
    print(f"set R: runs {runs} as ordered; {len(cells)} judged cells; cells with more than one answer digest: "
          f"{sum(len(x) != 1 for x in dig.values())}")
    for base, v in (("S", "S2"), ("S", "Sr"), ("S", "O"), ("Sr", "O")):
        counts, groups = R.speed(cells, base, v)
        vals = list(groups.values())
        print(f"\n{v} against {base}: faster/within/slower {counts}; group medians {min(vals):+.1f} to {max(vals):+.1f} %")
        for (c, g), p in groups.items():
            print(f"  {c:11} {g:16} {p:+.1f} %")
        for k, d, t, m in sorted(cells_by(cells, base, v)):
            if d >= t:
                print(f"  slower: {k[0]} {k[1]} {1000 * d:+.1f} us ({100 * d / m:+.1f} %) on {1000 * m:.1f} us")
    rows = []
    for r in (81, 82, 83, 84, 85):
        rr = [json.loads(x) for x in open(tdir / f"writer-run{r}.jsonl", encoding="utf-8") if x.strip()]
        want = [(c, b, k, i) for c in o[f"wcorpora{r}"] for b in o[f"writer{r}"] for k in ("build", "update")
                for i in range(5)]
        assert [(x["corpus"], x["build"], x["kind"], x["round"]) for x in rr] == want, r
        rows += rr
    print(f"\nset WR: {len(rows)} rows as ordered; slept {sum(x['slept'] for x in rows)}")
    per = defaultdict(list)
    for x in rows:
        if not x["slept"]:
            per[(x["build"], x["corpus"], x["kind"], int(x["run"]))].append(x["ms"])
    pr = defaultdict(dict)
    for (b, c, k, r), v in per.items():
        pr[(b, c, k)][r] = st.median(v)
    for base in ("wS", "wSr"):
        for k in ("build", "update"):
            for c in ("prose-10k", "tamil-10k", "timing-10k"):
                b0 = st.median(pr[(base, c, k)].values())
                parts = [f"{base} {b0:.1f}"] + [f"{b} {100 * (st.median(pr[(b, c, k)].values()) - b0) / b0:+.1f} %"
                                                for b in ("wS", "wS2", "wSr", "wO") if b != base]
                print(f"  against {base} {k:6} {c:11} " + "; ".join(parts))
    print("\nper-run medians of the one-file update, ms (runs 81..85):")
    for c in ("prose-10k", "tamil-10k", "timing-10k"):
        for b in ("wS", "wS2", "wSr", "wO"):
            print(f"  {c:11} {b:4} " + " ".join(f"{pr[(b, c, 'update')][r]:7.1f}" for r in (81, 82, 83, 84, 85)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
