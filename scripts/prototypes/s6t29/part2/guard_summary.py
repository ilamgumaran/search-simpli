#!/usr/bin/env python3
"""S6-T29 Part 2, ruling 6: summarise guard_runs.sh's rows (not part of any library).

    python3 -I scripts/prototypes/s6t29/part2/guard_summary.py OUT [LIMIT]

For each library (OUT/<name>.jsonl) and query: the number of runs, the median, least and greatest of the 1k figure,
the 10k figure and their ratio (each run's figures are the test's own: best of five p50s of 40 calls), and how many
runs the test passed. With LIMIT, also how many runs' ratios exceed it.
"""

import json
import statistics
import sys
from pathlib import Path


def main(argv):
    out = Path(argv[1])
    limit = float(argv[2]) if len(argv) > 2 else None
    for path in sorted(out.glob("*.jsonl")):
        runs = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        ok = sum(1 for r in runs if r["verdict"].startswith("OK"))
        print(f"{path.stem}: {len(runs)} runs, test OK in {ok}")
        queries = [row["query"] for row in runs[0]["rows"]]
        for q in queries:
            small = [row["ms_1k"] for r in runs for row in r["rows"] if row["query"] == q]
            large = [row["ms_10k"] for r in runs for row in r["rows"] if row["query"] == q]
            ratio = [row["growth"] for r in runs for row in r["rows"] if row["query"] == q]
            line = (f"  {q!r:52} 1k median {statistics.median(small):.4f} ms ({min(small):.4f}-{max(small):.4f}); "
                    f"10k median {statistics.median(large):.4f} ms ({min(large):.4f}-{max(large):.4f}); "
                    f"ratio median {statistics.median(ratio):.2f} ({min(ratio):.2f}-{max(ratio):.2f})")
            if limit is not None:
                line += f"; over {limit:g} in {sum(1 for g in ratio if g > limit)} of {len(ratio)}"
            print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
