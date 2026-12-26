#!/usr/bin/env python3
"""Each step of `zig build test` runs the tests the layer checker lists (S6-T15 rework).

The truth is what the build runs, so this compares against it. It reads each test
step's total from the Build Summary of a real `zig build test --summary all` and
fails when:

- a step's total (passed, skipped and failed together) differs from the number of
  tests `scripts/check_layers.py --list-tests` lists for it;
- a step the listing has is absent from the run;
- the run has a test step the listing lacks;
- the output holds no Build Summary, or a step's line carries no total (a step that
  did not compile, for example).

The two guards catch different losses, and both must pass. `check_layers.py` reads
the source with no toolchain and names the file; its reading of Zig is not exact
(docs/layers.md, "What it cannot see"). This comparison sees what the build ran, but
only as a step's total: a test the reading counts and Zig does not run, or the other
way round, changes it. So this script also fails when the static checker reports a
problem, and one command (`--run`) runs both; `--counts-only` judges the totals alone.

Usage (from anywhere; no dependencies but Python and, for --run, Zig 0.16 on PATH):

    python3 scripts/check_test_counts.py --run [-- ZIG BUILD ARGS]
        # runs `zig build test --summary all ARGS` in zig/, prints its output, then compares
    python3 scripts/check_test_counts.py --log FILE
        # compares a saved run's output (stdout and stderr together)

It exits 1 when a comparison fails, when the static checker reports a problem (unless
--counts-only), and with --run also when the build fails, each after printing the
comparison. The listing's steps are BUILD_ROOTS' (scripts/check_layers.py), not what
zig/build.zig holds now, so the totals do not lean on the checker's reading of the build.
The steps are matched by the name the Build Summary prints after `run test`
(check_layers.step_label).

Annotations (S6-T36 ruling 34). A workflow step's log needs a sign-in; its annotations
do not (docs/process/ROLES.md, rule of 2026-12-06). So when the environment has
`GITHUB_ACTIONS=true` and the run failed, the script prints `::error` annotations after
everything above, which is all it prints outside GitHub Actions: one for each count
problem and each static problem, and one for each failure found in the output: a failing
test (name, expectation, first frames), a panic or crash, a leak report (the same), and
a `failed command` line no test explains. When the build failed and nothing of these is
recognised, one annotation holds the output's last 40 non-empty lines. At most 9 are
printed and then one saying how many more there are (GitHub keeps 10 errors a step;
ci_annotations.Annotations), each message one line (`%0A` for breaks) of at most 3,000
characters.

What a failure's message carries (S6-T72 ruling 5). The build runner's block for a failing test
holds everything the test binary wrote to standard error since the last failure, so the lines of
tests that passed come first and the failing test's own lines last. A message therefore carries, in
this order: the header and step; the lines that name an error or an expected or found value; the
frames; and the last lines written before the failure, as many as fit. A block of at most
EXPECTATION_LINES lines is carried whole. A release build prints no error return trace, so a bare
`expect` leaves no line number there.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_layers  # noqa: E402
from ci_annotations import Annotations  # noqa: E402

# `+- run test core 253 pass (253 total) 35s MaxRSS:412M`,
# `+- run test tests 284 pass, 9 skip (293 total) 1m MaxRSS:644M`,
# `+- run test core 253 pass, 1 fail (254 total)`, `+- run test 6 pass (6 total)` (no name).
_STEP = re.compile(r"^\+- run test(?: (?P<name>[A-Za-z_][A-Za-z0-9_.-]*))?(?: (?P<rest>.*))?$")
_TOTAL = re.compile(r"\((?P<total>\d+) total\)")
_COUNT = re.compile(r"(?P<n>\d+) (?P<what>pass|skip|fail|leak|crash|timeout)")


def parse_summary(text: str):
    """The test steps of a run's Build Summary: (steps, problems). steps maps the name
    after `run test` ("" when there is none) to a dict with `total` (None when the line
    has none), `line` and the counts it prints (`pass`, `skip`, `fail`, ...). Only the
    top level of the summary's tree is read: the `run test` steps `test` depends on."""
    lines = text.splitlines()
    at = max((i for i, line in enumerate(lines) if line.startswith("Build Summary:")), default=None)
    if at is None:
        return {}, ["the output holds no `Build Summary:` line: run `zig build test --summary all`"]
    steps, problems = {}, []
    for line in lines[at + 1:]:
        match = _STEP.match(line)
        if not match:
            continue
        name = match.group("name") or ""
        rest = match.group("rest") or ""
        if name and name[0].isdigit():
            name, rest = "", f"{name} {rest}"
        total = _TOTAL.search(rest)
        entry = {"total": int(total.group("total")) if total else None, "line": line.strip()}
        for count in _COUNT.finditer(rest.split("(")[0]):
            entry[count.group("what")] = int(count.group("n"))
        if name in steps:
            problems.append(f"the Build Summary shows `run test {name}` twice")
        steps[name] = entry
    return steps, problems


def listing(root: Path):
    """The checker's tests per step of `zig build test`: (label -> (step, count), the
    static checker's problems). label is the name the Build Summary prints for the step
    (check_layers.step_label). The steps are BUILD_ROOTS', whatever zig/build.zig now
    holds, so this comparison does not depend on the checker's reading of the build."""
    report = {}
    problems = check_layers.check(root, report=report)
    counts = {}
    for rel, places in report.get("reached", {}).items():
        for step, _ in places:
            counts[step] = counts.get(step, 0) + report["tests"][rel]
    out = {}
    for rel, step in report.get("steps", {}).items():
        out[report["labels"][rel]] = (step, counts.get(step, 0))
    return out, problems


def compare(expected, ran):
    """(table rows, problems) for the listing's steps against a run's (parse_summary)."""
    rows, problems = [], []
    for label, (step, count) in expected.items():
        shown = f"run test {label}".rstrip()
        got = ran.get(label)
        if got is None:
            problems.append(f"step {step!r} (`{shown}`): the listing has {count} tests, and the run has no such step")
            rows.append((step, shown, count, "absent", "FAIL"))
            continue
        if got["total"] is None:
            problems.append(f"step {step!r} (`{shown}`): the run reports no total ({got['line']})")
            rows.append((step, shown, count, "no total", "FAIL"))
            continue
        detail = ", ".join(f"{got[k]} {k}" for k in ("pass", "skip", "fail", "leak", "crash", "timeout") if k in got)
        ok = got["total"] == count
        if not ok:
            problems.append(f"step {step!r} (`{shown}`): the listing has {count} tests, the run {got['total']} "
                            f"({detail})")
        rows.append((step, shown, count, f"{got['total']} ({detail})", "ok" if ok else "FAIL"))
    for label in sorted(set(ran) - set(expected)):
        shown = f"run test {label}".rstrip()
        problems.append(f"the run has the step `{shown}` ({ran[label]['line']}), which the listing lacks")
        rows.append(("(none)", shown, "-", str(ran[label]["total"]), "FAIL"))
    return rows, problems

ANNOTATION_PER_LEVEL = 10
ANNOTATION_LIMIT = 20
TITLE_MAX = 200
MESSAGE_MAX = 3000
LINE_MAX = 300
EXPECTATION_LINES = 6
KEY_LINES = 8
OWN_LINES = 30
# room kept under MESSAGE_MAX for the two lines that introduce the tail
MARGIN = 160
FRAMES = 3
TAIL = 40

# `/work/zig/src/a.zig:3:5: 0x102e49bb3 in test.name (test)`, `???:?:?: 0x185a in start (/usr/lib/dyld)`
_FRAME = re.compile(r"^(?P<file>\S+?):(?P<line>\d+|\?):(?P<col>\d+|\?): 0x[0-9a-fA-F]+ in (?P<fn>.*)$")
# the build runner's lines: `error: 'name' failed:`, `... leaked 1 allocations:`,
# `... terminated with signal ABRT with stderr:`, `... terminated unexpectedly`, `... exited with error code 3`
_NAMED = re.compile(r"^error: '(?P<name>.*)' (?P<what>failed|leaked|terminated|exited|timed out|crashed)\b(?P<rest>.*)$")
# `error: the following test command terminated with signal ABRT:` (zig test), not `... build command failed`
_COMMAND = re.compile(r"^error: the following (?:test )?command (?:terminated|exited|timed out)\b.*$")
# the test runner's own lines (zig test): `3/4 t.test.oob...thread 1 panic: index out of bounds`
_RUNNER = re.compile(r"^(?P<n>\d+/\d+) (?P<name>.*?)\.\.\.(?P<rest>.*)$")
_FAILED_COMMAND = re.compile(r"^failed command: (?P<command>.*)$")
# a step's line above what it printed; ` w`: it passed and only wrote to standard error
_TREE = re.compile(r"^ *\+- .*?(?P<passed> w)?$")
_LIBRARY = ("/lib/std/", "/lib/compiler/", "???")
# a line that says what failed: std.testing's expected/found and difference lines, a panic, a test
# runner's FAIL, an error's name, a helper's `unexpected ...`
_KEY = re.compile(r"expected .*found|^(?:expected|found)\b|[Ff]irst difference|differ\b|incorrect\b"
                  r"|^=+ .*(?:expected|found)|panic:|^FAIL\b|\berror[.:]|Test(?:Unexpected|Expected)\w*"
                  r"|^unexpected\b|leaked")


def cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit - 3] + "..."


def _block_message(header, step, body, shorten):
    """One failure's annotation message lines: the header, its step, what the block says of the
    error (the module's note above), the first FRAMES frames and the first frame that is not Zig's
    own library, with the source line the frame prints, and then the last lines written before the
    failure."""
    output, frames, after_frame = [], [], False
    for raw in body:
        text = raw.strip()
        if not text:
            continue
        match = _FRAME.match(text)
        if match:
            frames.append({"where": f"{shorten(match.group('file'))}:{match.group('line')}:{match.group('col')}",
                           "fn": match.group("fn"), "file": match.group("file"), "src": None})
            after_frame = True
        elif after_frame and set(text) <= set("^~ "):
            after_frame = False
        elif after_frame and frames[-1]["src"] is None:
            frames[-1]["src"] = text
        else:
            after_frame = False
            output.append(text)
    output = [cut(shorten(line), LINE_MAX) for line in output]
    head = [header] + ([f"step: {step}"] if step else [])
    where = [cut(f"at {f['where']} in {f['fn']}", LINE_MAX) for f in frames[:FRAMES]]
    own = next((f for f in frames if not any(mark in f["file"] for mark in _LIBRARY)), None)
    if own is not None and own not in frames[:FRAMES]:
        where.append(cut(f"code: {own['where']} in {own['fn']}", LINE_MAX))
    if own is not None and own["src"]:
        where.append(cut(f"source: {own['src']}", LINE_MAX))
    if len(output) <= EXPECTATION_LINES:
        return head + output + where
    # the key lines nearest the end, then as long a tail as the room left holds
    keys = [i for i, line in enumerate(output) if _KEY.search(line)][-KEY_LINES:]
    room = MESSAGE_MAX - MARGIN - sum(len(line) + 1 for line in head + where)
    room -= sum(len(output[i]) + 1 for i in keys)
    first = len(output)
    while first > 0 and len(output) - first < OWN_LINES:
        line = output[first - 1]
        # a key line already counted takes no more room in the tail
        cost = 0 if first - 1 in keys else len(line) + 1
        if cost > room:
            break
        room -= cost
        first -= 1
    named = [output[i] for i in keys if i < first]
    left = first - len(named)
    lines = head + named + where
    lines.append(f"last output before the failure ({left} more lines in the log, earlier tests' among them):"
                 if left else "last output before the failure:")
    return lines + output[first:]


def find_failures(text: str, step: str = "", shorten=lambda s: s):
    """The failures a zig run's output reports: (kind, title, message lines) in the order
    printed. kind is `failed`, `panic`, `crash`, `leak` or `failed command`. step names
    the failing test step when the output tells it unambiguously."""
    lines = [line.rstrip("\r") for line in text.split("\n")]
    found, unexplained, i, n = [], False, 0, len(lines)
    passed = False  # the `failed command` to come is a passed step's

    def body_from(j):
        k = j
        while k < n and lines[k][:1].isspace():
            k += 1
        return lines[j:k], k

    def classify(what, body_text):
        if what == "failed":
            return "failed"
        if what == "leaked":
            return "leak"
        return "panic" if "panic:" in body_text else "crash"

    while i < n:
        line = lines[i]
        named, command, runner = _NAMED.match(line), _COMMAND.match(line), _RUNNER.match(line)
        tree = _TREE.match(line)
        if tree:
            passed = bool(tree.group("passed"))
            i += 1
        elif named:
            body, i = body_from(i + 1)
            kind = classify(named.group("what"), "\n".join(body))
            header = line[len("error: "):].rstrip(":")
            found.append((kind, f"{kind}: {named.group('name')}", _block_message(header, step, body, shorten)))
            unexplained = False
        elif command:
            found.append(("crash", "crash: " + cut(line[len("error: "):].rstrip(":"), 150),
                          _block_message(line[len("error: "):].rstrip(":"), step, [], shorten)))
            unexplained = False
            i += 1
        elif runner:
            body = [runner.group("rest")] if runner.group("rest") not in ("", "OK") else []
            i += 1
            while i < n and lines[i].strip() and not _RUNNER.match(lines[i]) and not lines[i].startswith(
                    ("error:", "Build Summary", "All ", "failed command")):
                body.append(lines[i])
                i += 1
            joined = "\n".join(body)
            if "panic:" in joined:
                kind = "panic"
            elif any(b.lstrip().startswith("FAIL") for b in body):
                kind = "failed"
            elif "leaked" in joined:
                kind = "leak"
            else:
                continue
            found.append((kind, f"{kind}: {runner.group('name')}",
                          _block_message(f"test {runner.group('n')} {runner.group('name')}", step, body, shorten)))
            unexplained = False
        elif _FAILED_COMMAND.match(line):
            if not passed and (unexplained or not found):
                shown = _FAILED_COMMAND.match(line).group("command")
                found.append(("failed command", "failed command: a test binary failed",
                              _block_message("failed command: " + shorten(cut(shown, LINE_MAX)), step, [], shorten)))
            unexplained = passed = False
            i += 1
        else:
            i += 1
    return found


def failing_step(steps) -> str:
    """The one test step whose Build Summary line counts a failure, crash, leak or time-out, or ""."""
    bad = [("run test " + name).rstrip() for name, entry in steps.items()
           if any(entry.get(k) for k in ("fail", "crash", "leak", "timeout"))]
    return bad[0] if len(bad) == 1 else ""


def build_looks_failed(text: str) -> bool:
    """For a saved log, where the exit status is unknown: the output says the build failed."""
    return any(line.startswith("error:") or (line.startswith("Build Summary:") and "failed" in line)
               for line in text.splitlines())


def annotate(text, problems, static, build_failed, cwd=None, root=None):
    """The `::error` lines for a failed run: the failures found in the output (or, when
    the build failed and none is recognised, its last TAIL lines), then one for each
    count problem and static problem. Empty when nothing failed."""
    prefixes = [p.rstrip("/") + "/" for p in (cwd, root) if p and p.rstrip("/")]

    def shorten(s):
        for prefix in prefixes:
            s = s.replace(prefix, "")
        return s

    ran, _ = parse_summary(text)
    notes = Annotations(limit=ANNOTATION_LIMIT, per_level=ANNOTATION_PER_LEVEL)
    found = find_failures(text, failing_step(ran), shorten) if build_failed else []
    for _, title, message in found:
        notes.add("error", cut(title, TITLE_MAX), cut("\n".join(message), MESSAGE_MAX))
    if build_failed and not found:
        tail = [line for line in shorten(text).splitlines() if line.strip()][-TAIL:]
        notes.add("error", "zig build test failed; no failure recognised",
                  cut("last lines of the output:\n" + "\n".join(tail), MESSAGE_MAX) if tail
                  else "the build printed nothing")
    for problem in problems:
        notes.add("error", "test count problem", cut(problem, MESSAGE_MAX))
    for problem in static:
        notes.add("error", "static check problem", cut(problem, MESSAGE_MAX))
    return notes.lines()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Compare zig build test's step totals with check_layers' listing.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="repository root (default: this script's)")
    how = parser.add_mutually_exclusive_group(required=True)
    how.add_argument("--log", type=Path, help="a saved `zig build test --summary all` output")
    how.add_argument("--run", action="store_true", help="run `zig build test --summary all` in zig/ first")
    parser.add_argument("--counts-only", action="store_true",
                        help="judge the totals alone: do not fail on the static checker's problems")
    parser.add_argument("zig_args", nargs="*", help="with --run, more arguments for zig build (after --)")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    build_code = 0
    if args.run:
        command = ["zig", "build", "test", "--summary", "all", *args.zig_args]
        print("$ " + " ".join(command), flush=True)
        proc = subprocess.Popen(command, cwd=root / "zig", stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, errors="replace")
        captured = []
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            captured.append(line)
        build_code = proc.wait()
        text = "".join(captured)
    else:
        text = args.log.read_text(encoding="utf-8", errors="replace")
    expected, static = listing(root)
    ran, problems = parse_summary(text)
    rows, compare_problems = compare(expected, ran)
    problems += compare_problems
    print()
    print("| Step | Build Summary line | Listed (check_layers) | Ran (zig build test) | |")
    print("|---|---|---:|---|---|")
    for step, shown, count, got, verdict in rows:
        print(f"| {step} | `{shown}` | {count} | {got} | {verdict} |")
    for problem in problems:
        print(f"check_test_counts: {problem}")
    if static and args.counts_only:
        print(f"check_test_counts: note: scripts/check_layers.py reports {len(static)} problem(s), not judged "
              "here (--counts-only)")
    elif static:
        for problem in static:
            print(f"check_test_counts: static: {problem}")
        print(f"check_test_counts: scripts/check_layers.py reports {len(static)} problem(s) (above): "
              "a guard has failed, whatever the totals")
    if build_code:
        print(f"check_test_counts: zig build test exited {build_code}")
    failed = bool(problems or build_code or (static and not args.counts_only))
    # a saved log has no exit status: its own `error:` lines and failed Build Summary stand for it
    build_failed = bool(build_code) or (bool(args.log) and build_looks_failed(text))
    if (failed or build_failed) and os.environ.get("GITHUB_ACTIONS") == "true":
        try:
            for note in annotate(text, problems, [] if args.counts_only else static,
                                 build_failed,
                                 cwd=os.getcwd(), root=str(root)):
                print(note)
        except Exception as exc:  # the annotations must never change the step's result
            print(f"::warning title=check_test_counts.py could not annotate::{type(exc).__name__}")
    if failed:
        return 1
    total = sum(count for _, count in expected.values())
    print(f"check_test_counts: OK ({len(expected)} steps, {total} tests: every step ran the tests the listing has"
          f"{'' if args.counts_only else ', and the static checker passes'})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
