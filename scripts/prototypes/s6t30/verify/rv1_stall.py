#!/usr/bin/env python3
"""S6-T30 verifier, second pass: can GRACE_S cut a command's own last output?

  python3 -I rv1_stall.py --tree TREE --runs N --kib K --stall S

A command writes K KiB (a unittest-shaped failure report at its end) and
exits 1 at once. Whoever reads the wrapper's output reads nothing for S
seconds, then everything (as a stalled log reader would). For each of N runs:
was the command's output passed through whole, was the `FAILED` line there,
how many `::error` and `::warning` lines followed. Prints one JSON object.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

CODE = r'''import sys
fill = ("x" * 99 + "\n") * (%d * 1024 // 100)
report = "\n".join([
    "test_a (tests.m.C) ... FAIL", "", "=" * 70, "FAIL: test_a (tests.m.C)", "-" * 70,
    "Traceback (most recent call last):", '  File "tests/m.py", line 3, in test_a', "    self.fail()",
    "AssertionError: planted", "", "-" * 70, "Ran 1 test in 0.001s", "", "FAILED (failures=1)", ""])
sys.stdout.write(fill + report)
sys.stdout.flush()
sys.exit(1)
'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tree", required=True)
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--kib", type=int, default=180)
    parser.add_argument("--stall", type=float, default=3.0)
    args = parser.parse_args()
    tree = Path(args.tree).resolve()
    code = CODE % args.kib
    expected = subprocess.run(["python3", "-c", code], stdout=subprocess.PIPE).stdout
    runs = []
    for _ in range(args.runs):
        process = subprocess.Popen(["python3", "scripts/ci_unittest.py", "--", "python3", "-c", code], cwd=tree,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(args.stall)
        out, err = process.communicate()
        lines = out.split(b"\n")
        runs.append({"status": process.returncode, "whole": out.startswith(expected),
                     "bytes passed": len(out) - sum(len(l) + 1 for l in lines if l.startswith(b"::")),
                     "FAILED line": b"\nFAILED (failures=1)\n" in out,
                     "errors": sum(l.startswith(b"::error") for l in lines),
                     "error titles": [l.split(b"::")[1].decode()[:60] for l in lines if l.startswith(b"::error")],
                     "warning": sum(l.startswith(b"::warning") for l in lines),
                     "stderr": err.decode()[-200:]})
    print(json.dumps({"kib": args.kib, "command bytes": len(expected), "stall s": args.stall, "runs": runs}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
