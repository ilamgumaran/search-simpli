#!/usr/bin/env python3
"""S6-T29 verify: how far never-run code alone moves the read cells, per mode. For each set and each variant built
as `main` plus never-run code (or a second build of `main`), the cells where d(v) = median over runs of (v - main)
is at or above T (the rule's first clause, T = max(10 us, 1 % of main's median)), and at or below -T. Not part of
any library; not a rule.

    python3 -I controls_alone.py TIMING_DIR S6-T28_TIMING_DIR
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recompute as R  # noqa: E402

med = R.med


def alone(cells, base, v):
    up = down = 0
    worst = (0.0, None)
    for k, by in cells.items():
        runs = sorted(by[base])
        m = med(by[base][r] for r in runs)
        t = max(0.010, m / 100)
        d = med(by[v][r] - by[base][r] for r in runs)
        up += d >= t
        down += d <= -t
        if d / m > worst[0]:
            worst = (d / m, f"{k[0]} {k[1]} {1000 * d:+.1f} us")
    return up, down, worst


sets = {
    "O (S6-T29 runs 11-15)": ([11, 12, 13, 14, 15], "Omain", ["Omain2", "OclB", "OciB", "OclC", "OciC"]),
    "F (S6-T29 runs 51-55)": ([51, 52, 53, 54, 55], "Fmain", ["Fmain2", "Fcl", "Fci"]),
    "M (S6-T29 runs 61-65)": ([61, 62, 63, 64, 65], "Mmain", ["Mmain2", "MclB", "MciB", "MclC", "MciC"]),
    "S (S6-T29 A/A runs 21-25; main = Saa1)": ([21, 22, 23, 24, 25], "Saa1", ["Saa2", "Saa3", "Scl", "Sci"]),
    "O (S6-T29 A/A runs 31-35; main = Oaa1)": ([31, 32, 33, 34, 35], "Oaa1", ["Oaa2", "Oaa3", "Ocl", "Oci"]),
}
t29 = Path(sys.argv[1])
for name, (runs, base, vs) in sets.items():
    cells, _, _ = R.load_reads(t29, runs)
    print(name)
    for v in vs:
        up, down, (w, where) = alone(cells, base, v)
        print(f"  {v:7} against {base}: {up:3} cells d >= T, {down:3} cells d <= -T; largest d%: {100 * w:+.1f} ({where})")
cells, _, _ = R.load_reads(Path(sys.argv[2]), [1, 2, 3, 4, 5])
print("S (S6-T28 first timing, runs 1-5; main = 1046936 in S)")
for v in ("main2", "cl", "ci", "head"):
    up, down, (w, where) = alone(cells, "main", v)
    print(f"  {v:7} against main: {up:3} cells d >= T, {down:3} cells d <= -T; largest d%: {100 * w:+.1f} ({where})")
