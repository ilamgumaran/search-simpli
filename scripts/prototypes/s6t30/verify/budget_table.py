#!/usr/bin/env python3
"""S6-T30 verifier: which refusal a `searchd` gives at --time-ms 1 to 5 on the 4 MiB line.

  python3 -I budget_table.py --searchd BINARY --label LABEL --scratch DIR

Writes DIR/a-22/x.txt (2^22 a's and a newline, as tests/test_scan.py's
test_ruling_2_listing_matches_is_linear does), then runs, three times a budget,
`searchd scan --folder DIR/a-22 'a(.*b)?' --regex --case sensitive --time-ms N`
and classifies each run: exit status, stdout empty or not, and stderr as
"ran out reading", "outlasts" or "other"; and whether the corrected test's
pattern (with N in place of 5) matches the stderr. Then checks the pattern
itself against hand-made stderr texts. Prints one JSON object.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path


def pattern(n: int) -> str:
    # tests/test_scan.py at the head, with 5 replaced by n.
    return (rf"^searchd: SS_ERR_CAPACITY: (?:line 1 of r-legacy/x\.txt outlasts time_budget_ms \({n}\)"
            rf"|time_budget_ms \({n}\) ran out reading r-legacy/x\.txt, and line 1 did not finish in the "
            r"10 ms after): raise it \(at most 30000\) or narrow the scope\n$")


def classify(stderr: str) -> str:
    if "ran out reading" in stderr:
        return "ran out reading"
    if "outlasts" in stderr:
        return "outlasts"
    return "other"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--searchd", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--scratch", required=True)
    args = parser.parse_args()
    folder = Path(args.scratch) / "a-22"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "x.txt").write_bytes(b"a" * (1 << 22) + b"\n")
    table = {}
    for n in range(1, 6):
        runs = []
        for _ in range(3):
            done = subprocess.run([args.searchd, "scan", "--folder", str(folder), "a(.*b)?", "--regex", "--case",
                                   "sensitive", "--time-ms", str(n)], capture_output=True, stdin=subprocess.DEVNULL,
                                  timeout=120)
            stderr = done.stderr.decode("utf-8", errors="replace")
            runs.append({"status": done.returncode, "stdout_empty": done.stdout == b"", "kind": classify(stderr),
                         "pattern_matches": re.search(pattern(n), stderr) is not None})
        table[str(n)] = runs
    good_out = "searchd: SS_ERR_CAPACITY: line 1 of r-legacy/x.txt outlasts time_budget_ms (5): raise it (at most 30000) or narrow the scope\n"
    good_ran = ("searchd: SS_ERR_CAPACITY: time_budget_ms (5) ran out reading r-legacy/x.txt, and line 1 did not finish "
                "in the 10 ms after: raise it (at most 30000) or narrow the scope\n")
    probes = {
        "outlasts, exact": good_out,
        "ran out reading, exact": good_ran,
        "a third message (capacity, other text)": "searchd: SS_ERR_CAPACITY: the pattern is too large (over 8,192 steps)\n",
        "another code": good_out.replace("SS_ERR_CAPACITY", "SS_ERR_INTERNAL"),
        "another budget": good_out.replace("(5)", "(6)"),
        "another line": good_out.replace("line 1", "line 2"),
        "no trailing newline": good_out[:-1],
        "a second line after it": good_out + "searchd: more\n",
        "a line before it": "warning\n" + good_out,
        "an extra empty line after it": good_out + "\n",
        "empty (an answer, nothing on stderr)": "",
    }
    checks = {label: re.search(pattern(5), text) is not None for label, text in probes.items()}
    print(json.dumps({"label": args.label, "table": table, "pattern_probes": checks}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
