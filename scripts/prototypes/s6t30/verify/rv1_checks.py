#!/usr/bin/env python3
"""S6-T30 verifier, second pass: the wrapper's new ending (RV1).

  python3 -I rv1_checks.py --tree TREE --out FILE [--bursts N]

TREE is a `git archive` of the rework's head in a scratch folder; every
command runs there. Cases:

- burst: a command writes a large block and exits at once (4 MiB with
  sys.stdout, 4 MiB with one os.write then os._exit, 60 KiB then os._exit);
  each run N times through the wrapper with its output read at once, compared
  byte for byte with the bare command's output (no newline is added: each
  block ends in one); and the 4 MiB case 5 times through `2>&1 | tee FILE`
  under `bash -eo pipefail`, FILE compared.
- leak: a unittest module whose test starts `sleep 4` holding its output and
  passes; bare and wrapped, output to a file, to a pipe (`| cat`) and through
  `set -euo pipefail; ... 2>&1 | tee FILE`: exit status and seconds.
- early-close: the command closes its output, keeps running 2 s, exits 5.
- stall: the command writes 120 KiB (a unittest-shaped failure report at the
  end) and exits 1 at once, while whoever reads the wrapper's output reads
  nothing for 3 s: is all of it passed through, and what is annotated.
- signals: SIGTERM, then SIGINT, sent to the wrapper alone and to its process
  group while its command runs: the wrapper's status, whether the command
  outlived it, and what the wrapper printed on standard error.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

WRAP = ["python3", "scripts/ci_unittest.py", "--"]


def block(size: int) -> str:
    line = "0123456789abcdefghijklmnopqrstuvwxyz" * 3 + "\n"
    return "(" + repr(line) + " * (%d // %d + 1))[:%d - 1] + '\\n'" % (size, len(line), size)


BURSTS = {
    "4 MiB, sys.stdout, exit": "import sys; sys.stdout.write(%s); sys.exit(0)" % block(4 << 20),
    "4 MiB, one os.write, os._exit(1)": "import os; data = (%s).encode(); n = 0\nwhile n < len(data): n += os.write(1, data[n:])\nos._exit(1)" % block(4 << 20),
    "60 KiB, os.write, os._exit(0)": "import os; os.write(1, (%s).encode()); os._exit(0)" % block(60 << 10),
}

LEAK = '''import subprocess
import unittest


class C(unittest.TestCase):
    def test_leaks_a_child(self):
        subprocess.Popen(["sleep", "4"])
'''

STALL = r'''import sys
fill = ("x" * 99 + "\n") * 1100
report = "\n".join([
    "test_a (tests.m.C) ... FAIL", "", "=" * 70, "FAIL: test_a (tests.m.C)", "-" * 70,
    "Traceback (most recent call last):", '  File "tests/m.py", line 3, in test_a', "    self.fail()",
    "AssertionError: planted", "", "-" * 70, "Ran 1 test in 0.001s", "", "FAILED (failures=1)", ""])
sys.stdout.write(fill + report)
sys.stdout.flush()
sys.exit(1)
'''


def bare(code: str, cwd: Path) -> bytes:
    return subprocess.run(["python3", "-c", code], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout


def shell(script: str, cwd: Path) -> tuple:
    start = time.monotonic()
    done = subprocess.run(["bash", "--noprofile", "--norc", "-c", script], cwd=cwd)
    return done.returncode, round(time.monotonic() - start, 2)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tree", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--bursts", type=int, default=50)
    args = parser.parse_args()
    tree = Path(args.tree).resolve()
    work = tree.parent / "rv1-work"
    work.mkdir(exist_ok=True)
    report = {}

    # Large final bursts.
    report["burst"] = {}
    for label, code in BURSTS.items():
        expected = bare(code, tree)
        same, statuses, warnings = 0, set(), 0
        for _ in range(args.bursts):
            done = subprocess.run([*WRAP, "python3", "-c", code], cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            passed = done.stdout[:len(expected)]
            same += passed == expected
            statuses.add(done.returncode)
            warnings += b"::warning" in done.stdout[len(expected):]
        report["burst"][label] = {"bytes": len(expected), "runs": args.bursts, "byte_identical": same,
                                  "statuses": sorted(statuses), "warnings": warnings}
    code = BURSTS["4 MiB, sys.stdout, exit"]
    expected = bare(code, tree)
    (work / "burst.py").write_text(code, encoding="utf-8")
    same = 0
    for _ in range(5):
        status, _ = shell(f"set -euo pipefail; python3 scripts/ci_unittest.py -- python3 {work}/burst.py 2>&1 | tee {work}/burst.log > /dev/null", tree)
        same += (work / "burst.log").read_bytes() == expected and status == 0
    report["burst"]["4 MiB through | tee, 5 runs, identical and exit 0"] = same

    # A leaked child holding the output.
    (tree / "tests" / "test_zz_rv1_leak.py").write_text(LEAK, encoding="utf-8")
    try:
        cmd = "python3 -m unittest -v tests.test_zz_rv1_leak"
        wrapped = f"python3 scripts/ci_unittest.py -- {cmd}"
        forms = {
            "bare, to a file": f"set -e; {cmd} > {work}/leak.out 2>&1",
            "bare, to a pipe (| cat)": f"set -eo pipefail; {cmd} 2>&1 | cat > {work}/leak.out",
            "bare, set -euo pipefail and | tee": f"set -euo pipefail; {cmd} 2>&1 | tee {work}/leak.out > /dev/null",
            "wrapped, to a file": f"set -e; {wrapped} > {work}/leak.out 2>&1",
            "wrapped, to a pipe (| cat)": f"set -eo pipefail; {wrapped} 2>&1 | cat > {work}/leak.out",
            "wrapped, set -euo pipefail and | tee": f"set -euo pipefail; {wrapped} 2>&1 | tee {work}/leak.out > /dev/null",
        }
        report["leak"] = {}
        for label, script in forms.items():
            status, seconds = shell(script, tree)
            text = (work / "leak.out").read_text(encoding="utf-8", errors="replace")
            report["leak"][label] = {"status": status, "seconds": seconds, "OK line": "\nOK\n" in text,
                                     "warning": "::warning title=output still open" in text,
                                     "traceback": "Traceback" in text or "Exception ignored" in text}
    finally:
        os.remove(tree / "tests" / "test_zz_rv1_leak.py")

    # The command closes its output early and keeps running.
    code = "import os, sys, time; print('closing', flush=True); os.close(1); os.close(2); time.sleep(2); sys.exit(5)"
    start = time.monotonic()
    done = subprocess.run([*WRAP, "python3", "-c", code], cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    report["early_close"] = {"status": done.returncode, "seconds": round(time.monotonic() - start, 2),
                             "warning": b"::warning" in done.stdout, "stderr": done.stderr.decode()[-300:]}

    # Whoever reads the wrapper's output reads nothing for 3 s after the command has exited.
    expected = bare(STALL, tree)
    process = subprocess.Popen([*WRAP, "python3", "-c", STALL], cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(3)
    out, err = process.communicate()
    passed = out[:len(expected)]
    rest = out[len(expected):] if passed == expected else b""
    report["stall"] = {
        "status": process.returncode,
        "command bytes": len(expected),
        "wrapper bytes before annotations": len(out.split(b"\n::")[0]),
        "passed through whole": passed == expected,
        "FAILED line passed through": b"\nFAILED (failures=1)\n" in out,
        "annotations": [line.decode()[:120] for line in out.split(b"\n") if line.startswith(b"::")],
        "stderr": err.decode()[-300:],
        "after": rest.decode()[:80],
    }

    # Signals to the wrapper while its command runs.
    code = "import os, sys, time; print('pid', os.getpid(), flush=True); time.sleep(6); print('end', flush=True)"
    report["signals"] = {}
    for sig in (signal.SIGTERM, signal.SIGINT):
        for target in ("wrapper alone", "process group"):
            process = subprocess.Popen([*WRAP, "python3", "-c", code], cwd=tree, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, start_new_session=True)
            first = process.stdout.readline().decode()
            child = int(first.split()[1])
            if target == "wrapper alone":
                os.kill(process.pid, sig)
            else:
                os.killpg(process.pid, sig)
            process.wait(timeout=30)
            err = process.stderr.read().decode()
            process.stdout.close()
            process.stderr.close()
            try:
                os.kill(child, 0)
                alive = True
                os.kill(child, signal.SIGKILL)
            except OSError:
                alive = False
            report["signals"][f"{sig.name} to the {target}"] = {
                "wrapper status": process.returncode, "command outlived the wrapper": alive,
                "wrapper stderr": err.strip().splitlines()[-1] if err.strip() else ""}

    text = json.dumps(report, indent=2).replace(str(tree.parent), "<scratch>")
    Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
