#!/usr/bin/env python3
"""S6-T29 verify: ruling 6's threshold table and Proposal A re-derived for chosen task folders, with recompute.py's
own rule code (not rule6.py). Not part of any library; not a rule.

    python3 -I rule6_check.py EVIDENCE_DIR TASK_FOLDER...

For each folder: the head against main (controls main2, cl, ci) and main2 as the head (controls cl, ci), under
max(10 us, 1 %), max(10 us, 2 %), max(10 us, 3 %) and max(20 us, 1 %): counts and cells. Then, for folders given
as FIRST+RETAKE, the cells failing in both (Proposal A's verdict).
"""
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recompute as R  # noqa: E402

TH = [(0.010, 0.01), (0.010, 0.02), (0.010, 0.03), (0.020, 0.01)]


def judge(cells, base, head, ctls, floor, pct):
    out = set()
    for k, by in cells.items():
        runs = sorted(by[base])
        m = st.median(by[base][r] for r in runs)
        t = max(floor, pct * m)
        d = lambda v: st.median(by[v][r] - by[base][r] for r in runs)
        h = d(head)
        if h >= t and h - max(d(c) for c in ctls) >= t:
            out.add(k)
    return out


def load(folder):
    runs = sorted(int(p.stem[len("query-run"):]) for p in folder.glob("query-run*.jsonl"))
    cells, _, _ = R.load_reads(folder, runs)
    return cells


def main(argv):
    ev = Path(argv[1])
    for arg in argv[2:]:
        got = {}
        for f in arg.split("+"):
            cells = load(ev / f)
            for label, head, ctls in (("head", "head", ["main2", "cl", "ci"]), ("A/A main2", "main2", ["cl", "ci"])):
                counts = []
                for floor, pct in TH:
                    s = judge(cells, "main", head, ctls, floor, pct)
                    counts.append(len(s))
                    if (floor, pct) == TH[0]:
                        got[(f, label)] = s
                print(f"{f:28} {label:10} max(10us,1%) {counts[0]}, (10us,2%) {counts[1]}, (10us,3%) {counts[2]}, "
                      f"(20us,1%) {counts[3]}: " + "; ".join(f"{c} {n}" for c, n in sorted(got[(f, label)])))
        parts = arg.split("+")
        if len(parts) == 2:
            for label in ("head", "A/A main2"):
                both = got[(parts[0], label)] & got[(parts[1], label)]
                print(f"  {label}: failing in both sets: {len(both)} {sorted(both)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
