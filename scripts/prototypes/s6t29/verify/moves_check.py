#!/usr/bin/env python3
"""S6-T29 verify, second pass: re-derive moves.txt (cells slower / faster by T against the set's main, and how many
of the slower are prose-10k `warm filename` or `warm both`) with recompute.py's code. Not part of any library.

    python3 -I moves_check.py EVIDENCE_DIR
"""
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recompute as R  # noqa: E402

SETS = [("O pair", "s6-t29/timing", [11, 12, 13, 14, 15], "Omain", ["Omain2", "OclB", "OciB", "OclC", "OciC"]),
        ("F pair", "s6-t29/timing", [51, 52, 53, 54, 55], "Fmain", ["Fmain2", "Fcl", "Fci"]),
        ("M pair", "s6-t29/timing", [61, 62, 63, 64, 65], "Mmain", ["Mmain2", "MclB", "MciB", "MclC", "MciC"]),
        ("A/A in S", "s6-t29/timing", [21, 22, 23, 24, 25], "Saa1", ["Saa2", "Saa3", "Scl", "Sci"]),
        ("A/A in O", "s6-t29/timing", [31, 32, 33, 34, 35], "Oaa1", ["Oaa2", "Oaa3", "Ocl", "Oci"]),
        ("S6-T28 first", "s6-t28/timing", [1, 2, 3, 4, 5], "main", ["main2", "cl", "ci"]),
        ("S6-T28 rework 4", "s6-t28/rework4-timing", [1, 2, 3, 4, 5], "main", ["main2", "cl", "ci"])]
ev = Path(sys.argv[1])
for name, folder, runs, base, vs in SETS:
    cells, _, _ = R.load_reads(ev / folder, runs)
    out = []
    for v in vs:
        up = down = prose = 0
        top = (0.0, "")
        for (c, k), by in cells.items():
            m = st.median(by[base][r] for r in runs)
            t = max(0.010, m / 100)
            d = st.median(by[v][r] - by[base][r] for r in runs)
            up += d >= t
            down += d <= -t
            if d >= t and c == "prose-10k" and (k.startswith("warm filename") or k.startswith("warm both")):
                prose += 1
                top = max(top, (100 * d / m, k))
        out.append(f"{v} {up}/{down} prose {prose}" + (f" (largest {top[0]:+.1f} % {top[1]})" if prose else ""))
    print(f"{name:16} " + "; ".join(out))
