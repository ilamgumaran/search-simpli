#!/usr/bin/env python3
"""Run a Python test suite and annotate its failures for GitHub (S6-T30 ruling 1).

  python3 scripts/ci_unittest.py [--no-skips] [--grace SECONDS] -- COMMAND [ARGS...]

A workflow step's log needs a sign-in; its annotations do not (the check-runs
API of a public repository returns them, scripts/ci_annotations.py). So a step
that runs a unittest suite runs it through this script, which:

- runs COMMAND with its standard error joined to its standard output and passes
  that output through unchanged, as it comes;
- when COMMAND exits non-zero, prints one `::error` annotation per failing test,
  parsed from unittest's `FAIL:` / `ERROR:` blocks (and `UNEXPECTED SUCCESS:`
  lines): the test's id as the title, the step's `Ran ...` and `FAILED (...)`
  lines, the exception's first lines and where it was raised as the message;
- when COMMAND exits non-zero and no failing test is parsed (a crash, an import
  error before the run, a killed process), prints the output's last TAIL lines
  as one annotation;
- with --no-skips, when COMMAND exits 0 and a line of its output holds
  `skipped`, annotates those lines (the step's own `grep` after this script
  still decides; this only makes the skip readable);
- exits with COMMAND's own status (128 + N when a signal N ended it; 127
  when it cannot be started, where a shell gives 126 for a file that is not
  executable) once COMMAND has exited and its output is drained. Draining
  goes on for as long as output keeps arriving; the wrapper stops waiting
  only when, after COMMAND's exit, nothing has arrived for GRACE_S seconds
  (`--grace` sets another number), so a process COMMAND left running that
  holds the output open silently costs the step at most that (S6-T30
  Verdict, V1; one that keeps writing keeps the step going, as it would the
  bare command's pipe), and COMMAND's own last output is never cut while it
  is still being passed on (second pass, Y1). When the wrapper does stop
  waiting, one `::warning` says the output stayed open with nothing arriving
  and that it stopped waiting; the output that arrived before is passed
  through and parsed as usual.

  How "no more input" is told from "blocked writing": the reader thread
  takes a piece with os.read, then writes it on to this script's standard
  output outside any lock (a stalled reader downstream can block that write
  for as long as it likes), and only then marks itself as waiting and notes
  the time. The idle clock runs only while it is marked waiting, from the
  later of that time and COMMAND's exit, so time spent blocked writing never
  counts, and each piece taken restarts the clock.

On Python 3.9 unittest prints no `UNEXPECTED SUCCESS:` line, so a run that
fails only on an unexpected success is annotated from its last lines.

So a step's pass or fail result is COMMAND's, as before. At most LIMIT
annotations a step, each title and message cut to a length GitHub keeps, and
GitHub keeps PER_LEVEL errors a step, so the PER_LEVEL-th names how many more
there are (ci_annotations.Annotations). The working directory's path is cut
from the text, so the paths read relative to the repository. Python 3.9 or
later, standard library only.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ci_annotations import Annotations  # noqa: E402
from ci_annotations import line as annotation_line  # noqa: E402

LIMIT = 20
PER_LEVEL = 10
TAIL = 20
TITLE_MAX = 200
MESSAGE_MAX = 1000
EXCEPTION_LINES = 12
COMMAND_MAX = 100
GRACE_S = 2.0

SEPARATOR1 = "=" * 70
SEPARATOR2 = "-" * 70
_HEADER = re.compile(r"^(FAIL|ERROR): (.*)$")
_UNEXPECTED = re.compile(r"^UNEXPECTED SUCCESS: (.*)$")
# `test_x (tests.m.C)` (3.9), `test_x (tests.m.C.test_x)` (3.11), a subtest's
# `test_x (tests.m.C.test_x) [label] (i=1)`, `setUpClass (tests.m.C)`.
_DESCRIPTION = re.compile(r"^(?P<name>\S+) \((?P<where>[^()\s]+)\)(?P<rest>.*)$")
_RAN = re.compile(r"^Ran \d+ tests? in .*$")
_FAILED = re.compile(r"^FAILED \(.*\)$")
_FRAME = re.compile(r'^  File "')


def cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit - 3] + "..."


def test_id(description: str) -> str:
    """`test_x (tests.m.C)` and `test_x (tests.m.C.test_x)` -> `tests.m.C.test_x`,
    with a subtest's label kept after it; anything else as it is."""
    match = _DESCRIPTION.match(description.strip())
    if not match:
        return description.strip()
    name, where, rest = match.group("name"), match.group("where"), match.group("rest").strip()
    ident = where if where.endswith("." + name) else f"{where}.{name}"
    return f"{ident} {rest}" if rest else ident


def parse_blocks(lines: List[str]) -> List[Tuple[str, str, List[str]]]:
    """unittest's failure report: (kind, test id, body lines) per failing test, in
    the order printed. A block is SEPARATOR1, `KIND: description` (and, at -v, the
    docstring's first line), SEPARATOR2, then the traceback up to the next
    SEPARATOR1 or the SEPARATOR2 before `Ran N tests`."""
    blocks: List[Tuple[str, str, List[str]]] = []
    i, n = 0, len(lines)
    while i < n:
        if lines[i] != SEPARATOR1 or i + 1 >= n:
            i += 1
            continue
        unexpected = _UNEXPECTED.match(lines[i + 1])
        if unexpected:
            j = i + 1
            while j < n and lines[j] not in (SEPARATOR1, SEPARATOR2):  # a docstring line at -v is passed over
                listed = _UNEXPECTED.match(lines[j])
                if listed:
                    blocks.append(("UNEXPECTED SUCCESS", test_id(listed.group(1)), []))
                j += 1
            i = j
            continue
        header = _HEADER.match(lines[i + 1])
        if not header:
            i += 1
            continue
        j = i + 2
        while j < n and j <= i + 4 and lines[j] != SEPARATOR2:  # the docstring line at -v
            j += 1
        if j >= n or lines[j] != SEPARATOR2:
            i += 1
            continue
        body: List[str] = []
        k = j + 1
        while k < n and lines[k] != SEPARATOR1:
            if lines[k] == SEPARATOR2 and any(_RAN.match(rest) for rest in lines[k + 1:k + 3]):
                break
            body.append(lines[k])
            k += 1
        blocks.append((header.group(1), test_id(header.group(2)), body))
        i = k
    return blocks


def exception_and_place(body: List[str]) -> Tuple[List[str], List[str]]:
    """The exception's lines (those after the traceback's last frame) and where it
    was raised: the last frame under tests/ and the last frame, when they differ.
    A body with no frame is returned whole as the exception."""
    frames = [i for i, line in enumerate(body) if _FRAME.match(line)]
    if not frames:
        return [line for line in body if line.strip()], []
    start = frames[-1] + 1
    while start < len(body) and body[start][:1].isspace():
        start += 1
    exception = body[start:]
    while exception and not exception[-1].strip():
        exception.pop()
    place = [body[frames[-1]].strip()]
    in_tests = [body[i].strip() for i in frames if body[i].startswith('  File "tests/')]
    if in_tests and in_tests[-1] != place[0]:
        place.insert(0, in_tests[-1])
    return exception, place


def summary_line(command: str, lines: List[str], status: int) -> str:
    ran = next((line for line in reversed(lines) if _RAN.match(line)), None)
    failed = next((line for line in reversed(lines) if _FAILED.match(line)), None)
    parts = [part for part in (ran, failed) if part]
    told = "; ".join(parts) if parts else "no unittest summary"
    return f"{command} exited {status}: {told}"


def annotate(command: List[str], output: str, status: int, no_skips: bool = False,
             cwd: Optional[str] = None) -> List[str]:
    """The annotation lines for a finished COMMAND: none when it passed (unless
    --no-skips finds a skip), else one per failing test or one with the tail."""
    root = (cwd if cwd is not None else os.getcwd()).rstrip("/") + "/"
    if root != "/":
        output = output.replace(root, "")
    lines = [line.rstrip("\r") for line in output.split("\n")]
    shown = cut(" ".join(command), COMMAND_MAX)
    notes = Annotations(limit=LIMIT, per_level=PER_LEVEL)
    if status == 0:
        if no_skips:
            skips = [(i, line) for i, line in enumerate(lines) if "skipped" in line]
            for i, line in skips:
                before = line.split(" ... ")[0] if " ... " in line else ""
                ident = test_id(before) if _DESCRIPTION.match(before.strip()) else f"output line {i + 1}"
                notes.add("error", cut(f"skipped in a no-skips step: {ident}", TITLE_MAX),
                          cut(f"{shown}\n{line.strip()}", MESSAGE_MAX))
        return notes.lines()
    head = summary_line(shown, lines, status)
    for kind, ident, body in parse_blocks(lines):
        exception, place = exception_and_place(body)
        if len(exception) > EXCEPTION_LINES:
            exception = exception[:EXCEPTION_LINES] + [f"... ({len(exception) - EXCEPTION_LINES} more lines in the log)"]
        message = "\n".join([head] + exception + [f"at {where}" for where in place])
        notes.add("error", cut(f"{kind}: {ident}", TITLE_MAX), cut(message, MESSAGE_MAX))
    if not notes.items:
        tail = lines[:]
        while tail and not tail[-1].strip():
            tail.pop()
        tail = tail[-TAIL:]
        notes.add("error", cut(f"{shown} exited {status}; no failing test parsed", TITLE_MAX),
                  cut("last lines of the output:\n" + "\n".join(tail), MESSAGE_MAX)
                  if tail else "the command printed nothing")
    return notes.lines()


def run(command: List[str], no_skips: bool, grace: float = GRACE_S) -> int:
    out = sys.stdout.buffer
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except OSError as exc:
        status, output = 127, f"could not start the command: {exc}\n"
        out.write(output.encode("utf-8"))
        ended_line, still_open = True, False
    else:
        chunks: List[bytes] = []
        lock = threading.Lock()
        # `waiting`: the reader is in (or about to enter) os.read, its last piece already written on;
        # `since`: when it started waiting. Only that time counts as "no input" (see the docstring).
        state = {"cut": False, "broken": False, "waiting": True, "since": time.monotonic()}

        def pump() -> None:
            """Pass the output through as it comes until the pipe closes or the main thread cuts it."""
            fd = process.stdout.fileno()
            while True:
                try:
                    chunk = os.read(fd, 65536)
                except OSError:
                    chunk = b""
                with lock:
                    if state["cut"] or not chunk:
                        return
                    state["waiting"] = False
                    chunks.append(chunk)
                    broken = state["broken"]
                if not broken:
                    try:  # outside the lock: a write blocked downstream holds nobody up
                        out.write(chunk)
                        out.flush()
                    except OSError:  # keep draining, so the command never blocks on a full pipe
                        with lock:
                            state["broken"] = True
                with lock:
                    state["waiting"] = True
                    state["since"] = time.monotonic()

        reader = threading.Thread(target=pump, name="ci_unittest output", daemon=True)
        reader.start()
        code = process.wait()
        status = 128 - code if code < 0 else code
        exited = time.monotonic()
        # Drain until the pipe closes, or until nothing has arrived for `grace` seconds since the later
        # of the command's exit and the reader's last return to waiting.
        still_open = False
        while True:
            with lock:
                if not reader.is_alive():
                    break
                idle = time.monotonic() - max(exited, state["since"]) if state["waiting"] else 0.0
                if state["waiting"] and idle >= grace:
                    state["cut"] = True
                    still_open = True
                    break
            reader.join(grace - idle)
        with lock:
            state["cut"] = True
            taken = list(chunks)
        output = b"".join(taken).decode("utf-8", errors="replace")
        ended_line = not taken or taken[-1].endswith(b"\n")
    if not ended_line:
        out.write(b"\n")  # a workflow command must start its line
    try:
        found = annotate(command, output, status, no_skips)
    except Exception as exc:  # the annotations must never change the step's result
        found = [f"::warning title=ci_unittest.py could not annotate::{type(exc).__name__}"]
    if still_open:
        found.append(annotation_line(
            "warning", "output still open after the command ended",
            f"{cut(' '.join(command), COMMAND_MAX)} exited {status}; its output stayed open for more than "
            f"{grace:g} s after that with nothing arriving, so ci_unittest.py stopped waiting for it. A process "
            f"the command left running may hold it."))
    for text in found:
        out.write((text + "\n").encode("utf-8"))
    out.flush()
    return status


USAGE = "usage: ci_unittest.py [--no-skips] [--grace SECONDS] -- COMMAND [ARGS...]"


def main(argv: Optional[List[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    no_skips, grace = False, GRACE_S
    while args and args[0] != "--":
        if args[0] == "--no-skips":
            no_skips = True
            args.pop(0)
        elif args[0] == "--grace" and len(args) > 1:
            try:
                grace = float(args[1])
            except ValueError:
                grace = -1.0
            if not grace > 0:
                print(f"ci_unittest.py: --grace takes a number of seconds above 0; {USAGE}", file=sys.stderr)
                return 2
            del args[:2]
        else:
            print(f"ci_unittest.py: unknown option {args[0]!r}; {USAGE}", file=sys.stderr)
            return 2
    if len(args) < 2:
        print(f"ci_unittest.py: {USAGE}", file=sys.stderr)
        return 2
    return run(args[1:], no_skips, grace)


if __name__ == "__main__":
    sys.exit(main())
