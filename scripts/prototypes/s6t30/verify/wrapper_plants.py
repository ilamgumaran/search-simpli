#!/usr/bin/env python3
"""S6-T30 verifier: scripts/ci_unittest.py against planted suites.

  python3 -I wrapper_plants.py --tree TREE --main-workflow FILE --out DIR

TREE is a `git archive` of the head, outside the repository (a scratch folder).
FILE is origin/main's .github/workflows/checks.yml, saved by the caller. The
plants are written under TREE/mini-<case>/ only; nothing here writes in a
worktree. For each planted case this script:

1. runs the five wired steps' `run:` scripts, extracted from TREE's workflow
   (the head) and from FILE (main), each with the shell GitHub gives it
   (`bash -e` by default, `bash -eo pipefail` for `shell: bash`), in a mini
   tree holding only the plant and the two scripts; the by-name module lists
   become `tests.test_plant`. Records each step's exit status, head and main;
2. runs the bare command and the wrapped command by name and compares: exit
   status, and whether the wrapped output is the bare output (times in `Ran`
   lines normalised) followed only by workflow-command lines;
3. checks every annotation line is a well-formed workflow command: one line,
   `::error title=T::M`, `%` in T and M only as an escape, no raw `:` or `,`
   in T, and escape(unescape(x)) == x.

Plus: a command that cannot start (not found, not executable), the streaming
of a slow test, a leaked grandchild holding the pipe, and two synthetic
Python 3.11 outputs given to annotate() directly. Saved outputs have the
scratch folder's path replaced by <scratch>.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

STEPS = [
    ("checks", "Python behavioral tests (dependency-free base)"),
    ("native-linux", "Python behavioral tests with native CLI"),
    ("native-linux", "Folder-knowledge surfaces and MCP (no skips allowed)"),
    ("native-linux-release", "Python behavioral tests against the ReleaseFast searchd"),
    ("native-linux-release", "Folder surfaces, tool schemas and MCP against the ReleaseFast searchd (no skips allowed)"),
]

COUNTED = '''import unittest


class C(unittest.TestCase):
    pass


for _i in range({n}):
    setattr(C, "test_%02d" % _i, lambda self, i=_i: self.fail("planted failure %d" % i))
'''

PLANTS = {
    "pass": '''import unittest


class C(unittest.TestCase):
    def test_a(self):
        pass

    def test_b(self):
        self.assertEqual(1, 1)
''',
    "fail": '''import unittest


class C(unittest.TestCase):
    def test_fail(self):
        self.assertEqual([1, 2], [1, 3])

    def test_ok(self):
        pass
''',
    "error": '''import unittest


def read_setting():
    return {}["planted key"]


class C(unittest.TestCase):
    def test_error(self):
        read_setting()
''',
    "unexpected": '''import unittest


class C(unittest.TestCase):
    @unittest.expectedFailure
    def test_unexpected(self):
        pass

    def test_ok(self):
        pass
''',
    "skip": '''import unittest


class C(unittest.TestCase):
    @unittest.skip("planted skip")
    def test_skipped(self):
        pass

    def test_ok(self):
        pass
''',
    "crash": '''import os
import sys
import unittest


class C(unittest.TestCase):
    def test_crash(self):
        sys.stderr.write("about to end the process")
        sys.stderr.flush()
        os._exit(3)
''',
    "sigkill": '''import os
import signal
import unittest


class C(unittest.TestCase):
    def test_killed(self):
        os.kill(os.getpid(), signal.SIGKILL)
''',
    "sigterm": '''import os
import signal
import unittest


class C(unittest.TestCase):
    def test_terminated(self):
        os.kill(os.getpid(), signal.SIGTERM)
''',
    "abort": '''import os
import unittest


class C(unittest.TestCase):
    def test_abort(self):
        os.abort()
''',
    "fail11": COUNTED.format(n=11),
    "fail25": COUNTED.format(n=25),
    "message": '''import unittest


class C(unittest.TestCase):
    def test_message(self):
        self.fail("100% sure :: a\\rb\\r\\nc, d: e\\u00fc \\u65e5\\u672c \\U0001F600 " + "x" * 5000)
''',
    "title": '''import unittest


class C(unittest.TestCase):
    def test_title(self):
        with self.subTest("a,b: c%d", k="v:1,2"):
            self.fail("planted")
''',
    "forge": '''import sys
import unittest


class C(unittest.TestCase):
    def test_forge(self):
        sys.stdout.write("::error title=forged by a test::not a real failure\\n")
        sys.stdout.write("::stop-commands::planted-token\\n")
        sys.stdout.flush()
        self.fail("planted after a stop-commands line")
''',
    "import_error": '''import unittest
import no_such_module_s6t30_verify  # noqa: F401


class C(unittest.TestCase):
    def test_never(self):
        pass
''',
    "setupclass": '''import unittest


class C(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raise RuntimeError("planted setUpClass error")

    def test_never(self):
        pass
''',
}

ESCAPE_OK_MESSAGE = re.compile(r"%(?!25|0D|0A)")
ESCAPE_OK_TITLE = re.compile(r"%(?!25|0D|0A|3A|2C)")
COMMAND_LINE = re.compile(r"^::(error|warning|notice) title=(?P<title>.*?)::(?P<message>.*)$")
TIMES = re.compile(rb"(Ran \d+ tests? in )\d+\.\d+s")


def unescape_message(text: str) -> str:
    return text.replace("%0A", "\n").replace("%0D", "\r").replace("%25", "%")


def unescape_title(text: str) -> str:
    return unescape_message(text.replace("%3A", ":").replace("%2C", ","))


def escape_message(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def escape_title(text: str) -> str:
    return escape_message(text).replace(":", "%3A").replace(",", "%2C")


def check_annotation(line: str) -> list:
    """Problems with one annotation line ([] when it is well formed)."""
    problems = []
    if "\r" in line or "\n" in line:
        problems.append("raw CR or LF inside the line")
    match = COMMAND_LINE.match(line)
    if not match:
        return problems + ["not ::level title=...::message"]
    title, message = match.group("title"), match.group("message")
    if ":" in title or "," in title:
        problems.append("raw ':' or ',' in the title")
    if ESCAPE_OK_TITLE.search(title):
        problems.append("'%' in the title not as an escape")
    if ESCAPE_OK_MESSAGE.search(message):
        problems.append("'%' in the message not as an escape")
    if escape_title(unescape_title(title)) != title or escape_message(unescape_message(message)) != message:
        problems.append("escape(unescape(x)) != x")
    return problems


def extract_step(workflow: str, name: str) -> tuple:
    """(shell, script) for the step named NAME: `run: |` kept as lines, `run: >-` folded."""
    lines = workflow.split("\n")
    start = next(i for i, line in enumerate(lines) if line.strip() == f"- name: {name}")
    step_indent = len(lines[start]) - len(lines[start].lstrip())
    shell, script, i = None, None, start + 1
    while i < len(lines):
        line = lines[i]
        indent = len(line) - len(line.lstrip())
        if line.strip() and indent <= step_indent:
            break
        stripped = line.strip()
        if stripped.startswith("shell:"):
            shell = stripped.split(":", 1)[1].strip()
        if stripped.startswith("run:"):
            style = stripped.split(":", 1)[1].strip()
            key_indent = indent
            body, j = [], i + 1
            while j < len(lines) and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) > key_indent):
                body.append(lines[j])
                j += 1
            while body and not body[-1].strip():
                body.pop()
            if style in ("|", ">-"):
                cut = min(len(b) - len(b.lstrip()) for b in body if b.strip())
                body = [b[cut:] for b in body]
                script = "\n".join(body) + "\n" if style == "|" else " ".join(b.strip() for b in body)
            else:
                script = style
            i = j
            continue
        i += 1
    return shell, script


def step_env(name: str, runner_temp: Path) -> dict:
    env = dict(os.environ)
    env["RUNNER_TEMP"] = str(runner_temp)
    if name == STEPS[0][1]:
        env["SEARCH_SIMPLI_NO_ZIG"] = "1"
    return env


def shell_argv(shell, script_file: Path) -> list:
    if shell == "bash":
        return ["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script_file)]
    if shell is None:
        return ["bash", "-e", str(script_file)]
    raise SystemExit(f"unexpected shell {shell!r}")


def mini_tree(tree: Path, case: str, source: str) -> Path:
    mini = tree.parent / f"mini-{case}"
    (mini / "scripts").mkdir(parents=True, exist_ok=True)
    (mini / "tests").mkdir(exist_ok=True)
    (mini / "runner-temp").mkdir(exist_ok=True)
    for name in ("ci_unittest.py", "ci_annotations.py"):
        shutil.copyfile(tree / "scripts" / name, mini / "scripts" / name)
    (mini / "tests" / "test_plant.py").write_text(source, encoding="utf-8")
    return mini


def run_to_file(argv: list, cwd: Path, out: Path, env=None) -> tuple:
    """Exit status (bash-style for a shell) and seconds; output to OUT, so only the process's exit is awaited."""
    started = time.monotonic()
    with open(out, "wb") as sink:
        done = subprocess.run(argv, cwd=cwd, stdout=sink, stderr=subprocess.STDOUT, env=env)
    return done.returncode, time.monotonic() - started


def by_name(script: str) -> str:
    return re.sub(r"(?:tests\.test_\w+ )+(?=2>&1)", "tests.test_plant ", script)


def compare(bare: bytes, wrapped: bytes) -> tuple:
    """(pass-through unchanged, annotation lines): wrapped must be bare (times normalised), an optional
    newline when bare did not end in one, then only workflow-command lines."""
    b, w = TIMES.sub(rb"\1Ns", bare), TIMES.sub(rb"\1Ns", wrapped)
    if not w.startswith(b):
        return False, []
    rest = w[len(b):]
    if b and not b.endswith(b"\n") and rest.startswith(b"\n"):
        rest = rest[1:]
    notes = [line.decode("utf-8") for line in rest.split(b"\n") if line]
    return all(line.startswith("::") for line in notes), notes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tree", required=True)
    parser.add_argument("--main-workflow", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    tree, out = Path(args.tree).resolve(), Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    scratch = str(tree.parent)
    head_wf = (tree / ".github" / "workflows" / "checks.yml").read_text(encoding="utf-8")
    main_wf = Path(args.main_workflow).read_text(encoding="utf-8")
    steps = {}
    for job, name in STEPS:
        steps[name] = {"head": extract_step(head_wf, name), "main": extract_step(main_wf, name)}
    report = {"steps": {}, "cases": {}}
    for name, both in steps.items():
        report["steps"][name] = {side: {"shell": sh, "script": sc} for side, (sh, sc) in both.items()}

    for case, source in PLANTS.items():
        mini = mini_tree(tree, case, source)
        row = {"steps": []}
        for index, (job, name) in enumerate(STEPS, 1):
            statuses = {}
            for side in ("main", "head"):
                shell, script = steps[name][side]
                script_file = mini / f"step{index}-{side}.sh"
                script_file.write_text(by_name(script), encoding="utf-8")
                statuses[side], _ = run_to_file(shell_argv(shell, script_file), mini, mini / f"step{index}-{side}.out",
                                                step_env(name, mini / "runner-temp"))
            row["steps"].append(statuses)
        command = ["python3", "-m", "unittest", "-v", "tests.test_plant"]
        bare_status, _ = run_to_file(["bash", "-e", "-c", " ".join(command)], mini, mini / "bare.out")
        variants = {"plain": [], "no-skips": ["--no-skips"]}
        for variant, flags in variants.items():
            wrapped_cmd = ["python3", "scripts/ci_unittest.py", *flags, "--", *command]
            status, _ = run_to_file(["bash", "-e", "-c", " ".join(wrapped_cmd)], mini, mini / f"wrapped-{variant}.out")
            unchanged, notes = compare((mini / "bare.out").read_bytes(), (mini / f"wrapped-{variant}.out").read_bytes())
            row[variant] = {
                "status": status,
                "pass_through_unchanged": unchanged,
                "annotations": len(notes),
                "malformed": {line[:80]: check_annotation(line) for line in notes if check_annotation(line)},
                "titles": [unescape_title(COMMAND_LINE.match(n).group("title")) for n in notes if COMMAND_LINE.match(n)],
                "longest_message": max((len(unescape_message(COMMAND_LINE.match(n).group("message")))
                                        for n in notes if COMMAND_LINE.match(n)), default=0),
            }
        row["bare_status"] = bare_status
        report["cases"][case] = row
        for f in [mini / "bare.out", mini / "wrapped-plain.out", mini / "wrapped-no-skips.out"]:
            text = f.read_bytes().replace(scratch.encode(), b"<scratch>")
            (out / f"{case}-{f.name}").write_bytes(text)

    # A command that cannot start.
    mini = mini_tree(tree, "nostart", PLANTS["pass"])
    (mini / "not-executable.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    os.chmod(mini / "not-executable.sh", 0o644)
    report["cannot_start"] = {}
    for label, cmd in (("not found", "no-such-command-s6t30-verify"), ("not executable", "./not-executable.sh")):
        bare, _ = run_to_file(["bash", "-e", "-c", cmd], mini, mini / "nostart-bare.out")
        wrapped, _ = run_to_file(["bash", "-e", "-c", f"python3 scripts/ci_unittest.py -- {cmd}"], mini,
                                 mini / "nostart-wrapped.out")
        notes = [l for l in (mini / "nostart-wrapped.out").read_text(encoding="utf-8").splitlines() if l.startswith("::")]
        report["cannot_start"][label] = {"bare": bare, "wrapped": wrapped, "annotations": len(notes),
                                         "malformed": [check_annotation(l) for l in notes if check_annotation(l)]}

    # Streaming: a slow test's first line arrives before the suite ends.
    mini = mini_tree(tree, "slow", '''import time
import unittest


class C(unittest.TestCase):
    def test_slow(self):
        time.sleep(3)
''')
    started = time.monotonic()
    process = subprocess.Popen(["python3", "scripts/ci_unittest.py", "--", "python3", "-m", "unittest", "-v",
                                "tests.test_plant"], cwd=mini, stdout=subprocess.PIPE)
    first, seen = None, b""
    while True:
        chunk = os.read(process.stdout.fileno(), 65536)
        if not chunk:
            break
        seen += chunk
        if first is None and b"test_slow" in seen:
            first = time.monotonic() - started
    process.wait()
    report["streaming"] = {"first_line_s": round(first or -1, 2), "end_s": round(time.monotonic() - started, 2),
                           "status": process.returncode}

    # A leaked grandchild that inherits the output and outlives the suite.
    mini = mini_tree(tree, "leak", '''import subprocess
import unittest


class C(unittest.TestCase):
    def test_leaks_a_child(self):
        subprocess.Popen(["sleep", "4"])
''')
    command = "python3 -m unittest -v tests.test_plant"
    bare, bare_s = run_to_file(["bash", "-e", "-c", command], mini, mini / "leak-bare.out")
    wrapped, wrapped_s = run_to_file(["bash", "-e", "-c", f"python3 scripts/ci_unittest.py -- {command}"], mini,
                                     mini / "leak-wrapped.out")
    report["leaked_grandchild"] = {"bare": [bare, round(bare_s, 2)], "wrapped": [wrapped, round(wrapped_s, 2)]}

    # Python 3.11's shapes (not run here: the machine has 3.9 only), given to annotate() directly.
    sys.path.insert(0, str(tree / "scripts"))
    import ci_unittest  # noqa: E402
    s = "-" * 70
    e = "=" * 70
    synthetic = {
        "3.11 unexpected successes, no docstring": "\n".join([
            "test_u1 (tests.m.C.test_u1) ... unexpected success", "test_u2 (tests.m.C.test_u2) ... unexpected success",
            "", e, "UNEXPECTED SUCCESS: test_u1 (tests.m.C.test_u1)", "UNEXPECTED SUCCESS: test_u2 (tests.m.C.test_u2)",
            s, "Ran 2 tests in 0.001s", "", "FAILED (unexpected successes=2)", ""]),
        "3.11 unexpected successes, the first with a docstring at -v": "\n".join([
            "test_u1 (tests.m.C.test_u1)", "Doc line. ... unexpected success",
            "test_u2 (tests.m.C.test_u2) ... unexpected success", "", e,
            "UNEXPECTED SUCCESS: test_u1 (tests.m.C.test_u1)", "Doc line.",
            "UNEXPECTED SUCCESS: test_u2 (tests.m.C.test_u2)", s, "Ran 2 tests in 0.001s", "",
            "FAILED (unexpected successes=2)", ""]),
    }
    report["synthetic_3_11"] = {}
    for label, text in synthetic.items():
        notes = ci_unittest.annotate(["cmd"], text, 1, cwd="/nowhere")
        report["synthetic_3_11"][label] = [unescape_title(COMMAND_LINE.match(n).group("title")) for n in notes]

    text = json.dumps(report, indent=2, ensure_ascii=True).replace(scratch, "<scratch>")
    (out / "wrapper-plants.json").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
