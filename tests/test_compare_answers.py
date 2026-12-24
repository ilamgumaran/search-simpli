"""S6-T48 ruling 1: the whole-answer comparison script (`scripts/compare_answers.py`).

The script runs a fixed query set through every answering surface of `searchd`
(the CLI commands, the JSON-RPC server in three scopes, the MCP server) against
two builds and compares the answers byte for byte. This test shows it both ways:

* GREEN: one `searchd` against itself (the base of the branch it is run on),
  every answer the same, every surface giving answers with results, and the two
  indexes the two runs of `apply` wrote byte-identical;
* a plant that changes nothing (NONE) is still green: the wrapper that stands in
  for the second build is not itself a difference;
* RED, one answer altered on purpose, four ways (a CLI answer, a server
  answer in a scope, an MCP answer, the sections an `apply` writes): the script
  names exactly that answer and exits 1.

Finding the binary as `test_apply_filename_index.py` does: `$SEARCHD_BINARY`,
else one `zig build --prefix <tmp>`; `SEARCH_SIMPLI_NO_ZIG=1` (CI) skips. All
content is invented."""

import contextlib
import hashlib
import io
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import compare_answers  # noqa: E402


def build_searchd(scratch: Path) -> Path:
    override = os.environ.get("SEARCHD_BINARY")
    if override:
        return Path(override)
    if shutil.which("zig") is None:
        raise AssertionError("zig is not on PATH and SEARCHD_BINARY is not set")
    prefix = scratch / "prefix"
    built = subprocess.run(["zig", "build", "--prefix", str(prefix)], cwd=ROOT / "zig",
                           capture_output=True, text=True, timeout=540)
    if built.returncode != 0:
        raise AssertionError("zig build failed:\n" + built.stderr)
    return prefix / "bin" / "searchd"


# A stand-in for a second build: it runs the real binary and, when the plant
# names a command, changes one byte of that command's answer.
WRAPPER = """#!{python}
import os, subprocess, sys
real = {real!r}
plant = os.environ.get("COMPARE_PLANT", "")
args = sys.argv[1:]
if plant == "":
    os.execv(real, [real] + args)
done = subprocess.run([real] + args, input=sys.stdin.buffer.read() if not sys.stdin.isatty() else None, capture_output=True)
out = done.stdout
kind, _, needle = plant.partition(":")
if kind == "cli" and args[:1] == ["query"] and "--json" in args and args[2] == needle:
    out = out.replace(b'"score"', b'"scorf"', 1)
if kind == "serve" and args[:1] == ["serve"] and "--labels" in args:
    out = out.replace(b'"results"', b'"resulte"', 1)
if kind == "mcp" and args[:1] == ["mcp"]:
    out = out.replace(b'"tools"', b'"toolz"', 1)
if kind == "apply" and args[:1] == ["apply"]:
    pass
sys.stdout.buffer.write(out)
sys.stderr.buffer.write(done.stderr)
sys.exit(done.returncode)
"""


class CompareAnswersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest("SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
        cls.scratch = tempfile.TemporaryDirectory()
        cls.binary = build_searchd(Path(cls.scratch.name))
        if not cls.binary.is_file():
            raise AssertionError(f"no searchd binary at {cls.binary}")
        wrapper = Path(cls.scratch.name) / "searchd-plant"
        wrapper.write_text(WRAPPER.format(python=sys.executable, real=str(cls.binary)))
        wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)
        cls.wrapper = wrapper

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch.cleanup()

    def compare(self, second: Path, plant: str = "") -> tuple[int, str]:
        out = io.StringIO()
        work = Path(tempfile.mkdtemp(dir=self.scratch.name))
        old = os.environ.get("COMPARE_PLANT")
        os.environ["COMPARE_PLANT"] = plant
        try:
            status = compare_answers.main(["--a", str(self.binary), "--b", str(second), "--work", str(work)], out)
        finally:
            if old is None:
                os.environ.pop("COMPARE_PLANT", None)
            else:
                os.environ["COMPARE_PLANT"] = old
        return status, out.getvalue()

    def test_a_build_against_itself_is_green_on_every_surface(self) -> None:
        status, text = self.compare(self.binary)
        self.assertEqual(status, 0, text)
        self.assertIn("GREEN", text)
        self.assertIn("differing: 0", text)
        for surface in ("cli query", "cli evidence", "cli find", "cli search", "cli outline", "cli read-span",
                        "cli list-files", "serve[open]", "serve[roots]", "serve[labels]", "mcp"):
            self.assertIn(surface, text)

    def test_the_plant_that_changes_nothing_is_green(self) -> None:
        status, text = self.compare(self.wrapper, "")
        self.assertEqual(status, 0, text)
        self.assertIn("differing: 0", text)

    def test_one_altered_cli_answer_is_red_and_named(self) -> None:
        status, text = self.compare(self.wrapper, "cli:quillard")
        self.assertEqual(status, 1, text)
        self.assertIn("differing: 1;", text)
        self.assertIn("DIFFERENT cli query[0] json", text)
        self.assertIn("RED", text)

    def test_one_altered_server_answer_in_a_scope_is_red(self) -> None:
        status, text = self.compare(self.wrapper, "serve:")
        self.assertEqual(status, 1, text)
        self.assertIn("DIFFERENT serve[labels]", text)
        self.assertNotIn("DIFFERENT serve[open]", text)

    def test_one_altered_mcp_answer_is_red(self) -> None:
        status, text = self.compare(self.wrapper, "mcp:")
        self.assertEqual(status, 1, text)
        self.assertIn("DIFFERENT mcp #", text)

    def test_a_second_build_that_writes_other_sections_is_red(self) -> None:
        # A build whose `apply` writes a different section: the wrapper appends
        # a byte to the documents section after the real write.
        wrapper = Path(self.scratch.name) / "searchd-writes"
        wrapper.write_text(
            "#!%s\nimport glob, os, subprocess, sys\n"
            "real = %r\n"
            "done = subprocess.run([real] + sys.argv[1:])\n"
            "if sys.argv[1:2] == ['apply'] and done.returncode == 0:\n"
            "    for p in glob.glob(os.path.join(sys.argv[2], 'profile-*')):\n"
            "        os.chmod(p, 0o644)\n"
            "        with open(p, 'ab') as f:\n"
            "            f.write(b'\\0')\n"
            "sys.exit(done.returncode)\n" % (sys.executable, str(self.binary)))
        wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)
        status, text = self.compare(wrapper, "")
        self.assertEqual(status, 1, text)
        self.assertIn("DIFFERENT index file profile-", text)


# ----------------------------------------------- S9-T11 (tests added) ----
# The classes above are as they stood on task/S6-T48; nothing in them changed.

# A program that answers everything with an empty list and more than 400
# characters. `serve` and `mcp` answer one line a request, less `short`.
EMPTY = """#!{python}
import json, os, sys
empty = {{"results": [], "pad": "x" * 500}}
args = sys.argv[1:]
if args[0] == "apply":
    os.makedirs(args[1], exist_ok=True)
elif args[0] == "index":
    os.makedirs(args[args.index("--out") + 1], exist_ok=True)
elif args[0] in ("serve", "mcp"):
    lines = sys.stdin.readlines()
    for line in lines[:len(lines) - {short}]:
        print(json.dumps({{"jsonrpc": "2.0", "id": json.loads(line).get("id"), "result": empty}}), flush=True)
else:
    print(json.dumps(empty))
"""

# A stand-in for a second build that alters one door's answers. COMPARE_PLANT is
# "command:fault[:query]": one score one f32 unit up, one field left out, two
# results swapped, or another generation.
FAULTS = """#!{python}
import json, os, re, struct, subprocess, sys
real = {real!r}
command, _, rest = os.environ.get("COMPARE_PLANT", "").partition(":")
fault, _, needle = rest.partition(":")
args = sys.argv[1:]
if args[:1] != [command]:
    os.execv(real, [real] + args)


def altered(text):
    start = text.find('"results":[')
    if fault == "generation":
        return re.sub(r'"generation":\d+', '"generation":999', text)
    if start < 0 or text[start + 11] == "]":
        return text
    if fault == "drop":
        return re.sub(r'"end_line":\d+,?', "", text, count=1)
    if fault == "ulp":
        def up(m):
            bits = struct.unpack(">I", struct.pack(">f", float(m.group(1))))[0] + 1
            return '"score":' + repr(struct.unpack(">f", struct.pack(">I", bits))[0])
        return text[:start] + re.sub(r'"score":([0-9.eE+-]+)', up, text[start:], count=1)
    decoder, i = json.JSONDecoder(), start + 11
    end = decoder.raw_decode(text, i)[1]
    if text[end] != ",":
        return text
    end2 = decoder.raw_decode(text, end + 1)[1]
    return text[:i] + text[end + 1:end2] + "," + text[i:end] + text[end2:]


if command == "serve":
    done = subprocess.run([real] + args, input=sys.stdin.buffer.read(), capture_output=True)
    lines, planted = done.stdout.decode("utf-8").splitlines(True), False
    for n, line in enumerate(lines):
        if not planted and altered(line) != line:
            lines[n], planted = altered(line), True
    out = "".join(lines)
else:
    done = subprocess.run([real] + args, capture_output=True)
    out = done.stdout.decode("utf-8")
    if not needle or args[2] == needle:
        out = altered(out)
sys.stdout.buffer.write(out.encode("utf-8"))
sys.stderr.buffer.write(done.stderr)
sys.exit(done.returncode)
"""


def script(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


def local_cases() -> list[dict]:
    return json.loads((ROOT / "fixtures" / "local-context" / "cases.json").read_text(encoding="utf-8"))["cases"]


# A stand-in that needs no engine: every answer holds one result. `how` is the one
# thing it does otherwise.
PLAIN = """#!{python}
import json, os, sys
how = {how!r}
full = {{"results": [1], "next_cursor": "1:1"}}
if how == "other":
    full["mark"] = "zq-mark"
args = sys.argv[1:]
if args[0] in ("apply", "index"):
    target = args[1] if args[0] == "apply" else args[args.index("--out") + 1]
    os.makedirs(target, exist_ok=True)
    if how == "extra-file":
        open(os.path.join(target, "extra"), "w").close()
elif args[0] in ("serve", "mcp"):
    requests = [json.loads(line) for line in sys.stdin.readlines()]
    requests = [r for r in requests if "id" in r]
    if how == "short":
        requests = requests[:-1]
    for r in requests:
        reply = {{"jsonrpc": "2.0", "id": r["id"], "result": full}}
        if how == "refuses" or how == "refuses-filename" and '"filename"' in json.dumps(r):
            reply = {{"jsonrpc": "2.0", "id": r["id"], "error": {{"code": -1}}}}
        if how == "is-error" and args[0] == "mcp":
            reply["result"] = dict(full, isError=True)
        print(json.dumps(reply))
    if how == "extra-line" and args[0] == "mcp":
        print(json.dumps(full))
    sys.stdout.flush()
    if how == "crashes":
        sys.stderr.write("panic\\n")
        sys.exit(3)
else:
    print(json.dumps(full))
"""


def run_compare(a: Path, b: Path, work: str, *options: str, take=None, plant: str = "") -> tuple[int, str]:
    """`compare_answers.main`; `take` chooses the questions of a named set."""
    out, load = io.StringIO(), compare_answers.load_set

    def chosen(name, base):
        folder, questions, index, cleanup = load(name, base)
        return folder, take(questions), index, cleanup

    old = os.environ.get("COMPARE_PLANT")
    os.environ["COMPARE_PLANT"] = plant
    compare_answers.load_set = chosen if take else load
    try:
        status = compare_answers.main(["--a", str(a), "--b", str(b), "--work", work, *options], out)
    finally:
        compare_answers.load_set = load
        if old is None:
            os.environ.pop("COMPARE_PLANT", None)
        else:
            os.environ["COMPARE_PLANT"] = old
    return status, out.getvalue()


class EmptyAnswersTests(unittest.TestCase):
    """Ruling 14 and acceptance 4: no engine is needed."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.scratch = tempfile.TemporaryDirectory()
        folder = Path(cls.scratch.name)
        cls.empty = script(folder, "searchd-empty", EMPTY.format(python=sys.executable, short=0))
        cls.short = script(folder, "searchd-short", EMPTY.format(python=sys.executable, short=1))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch.cleanup()

    def run_on(self, binary: Path, *options: str, take=None) -> tuple[int, str]:
        return run_compare(binary, binary, tempfile.mkdtemp(dir=self.scratch.name), *options, take=take)

    def test_long_empty_answers_on_every_surface_are_vacuous(self) -> None:
        status, text = self.run_on(self.empty)
        self.assertEqual(status, 2, text)
        self.assertIn("VACUOUS", text)
        for surface in ("cli query", "cli evidence", "cli find", "cli search", "mcp"):
            self.assertRegex(text, rf"{surface} +answers +\d+  with results +0 ")

    def test_an_empty_list_beside_a_full_one_has_results(self) -> None:
        pad = "x" * 500
        self.assertTrue(compare_answers.has_results(('{"items":[],"hits":[1],"pad":"%s"}' % pad).encode()))
        for key in ("results", "hits", "files", "items", "evidence"):
            self.assertFalse(compare_answers.has_results(('{"%s": [ ],"pad":"%s"}' % (key, pad)).encode()), key)

    def test_a_named_set_that_finds_nothing_is_vacuous(self) -> None:
        status, text = self.run_on(self.empty, "--queries", "D-TEXT", take=lambda q: q[:2])
        self.assertEqual(status, 2, text)
        self.assertIn("VACUOUS", text)

    def test_a_server_that_ends_early_is_not_a_shorter_equal_list(self) -> None:
        status, text = self.run_on(self.short, "--queries", "D-TEXT", take=lambda q: q[:2])
        self.assertEqual(status, 2, text)
        self.assertIn("INCOMPLETE: serve ended early", text)

    def test_a_timeout_does_not_print_the_question(self) -> None:
        asked: list[str] = []

        def slow(argv, *args, **kwargs):
            asked.append(argv[3])
            raise subprocess.TimeoutExpired(argv, 1)

        real, compare_answers.run = compare_answers.run, slow
        try:
            status, text = self.run_on(self.empty, "--queries", "D-TEXT", take=lambda q: q[:1])
        finally:
            compare_answers.run = real
        self.assertEqual(status, 2, text)
        self.assertIn("INCOMPLETE: timed out: cli query[word-01/typed] content", text)
        self.assertNotIn(asked[0], text)

    def test_a_named_set_takes_no_index(self) -> None:
        with self.assertRaises(SystemExit) as stop, contextlib.redirect_stderr(io.StringIO()) as err:
            compare_answers.main(["--a", "x", "--b", "y", "--queries", "D-J2", "--index", "z"], io.StringIO())
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("makes its own folder", err.getvalue())


class SetsAndFaultsTests(unittest.TestCase):
    """Parts 2 to 4 over a real build: a few questions of each set, and the
    planted faults of acceptance 2."""

    @classmethod
    def setUpClass(cls) -> None:
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest("SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
        cls.scratch = tempfile.TemporaryDirectory()
        cls.binary = build_searchd(Path(cls.scratch.name))
        cls.faults = script(Path(cls.scratch.name), "searchd-faults",
                            FAULTS.format(python=sys.executable, real=str(cls.binary)))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch.cleanup()

    def run_on(self, *options: str, take=None, plant: str = "") -> tuple[int, str]:
        second = self.faults if plant else self.binary
        return run_compare(self.binary, second, tempfile.mkdtemp(dir=self.scratch.name), *options, take=take,
                           plant=plant)

    def differing(self, text: str) -> list[str]:
        return [line[len("DIFFERENT "):] for line in text.splitlines() if line.startswith("DIFFERENT ")]

    def test_each_set_against_itself_is_green_on_every_door(self) -> None:
        for name, take in (("D-J2", lambda q: q[:4]), ("D-TEXT", lambda q: q[:4]),
                           ("D-LOCAL", lambda q: [x for x in q if x.scan][:1] + q[:2])):
            status, text = self.run_on("--queries", name, "--order-report", take=take)
            self.assertEqual(status, 0, text)
            self.assertIn("differing: 0; index files differing: 0", text)
            self.assertIn(f"set {name}: questions asked", text)
            self.assertIn("not asked: cli query:", text)
            self.assertIn("not asked: C library: no --lib-a and --lib-b", text)
            doors = ["cli query", "cli evidence", "cli search", "cli find", "serve[knowledge]", "serve[find]",
                     "mcp[knowledge]", "mcp[find]"]
            if name == "D-LOCAL":
                doors += ["cli scan", "serve[scan]", "mcp[scan]"]
            for door in doors:
                self.assertIn(f"  {door:28s} answers ", text)

    def test_every_question_goes_in_three_fields_without_and_with_its_prefix(self) -> None:
        status, text = self.run_on("--queries", "D-J2", take=lambda q: q[:4])
        self.assertEqual(status, 0, text)
        for door, count in (("cli query", 12), ("cli evidence", 12), ("cli search", 24), ("cli find", 4),
                            ("serve[knowledge]", 24), ("serve[find]", 8), ("mcp[knowledge]", 24), ("mcp[find]", 8)):
            self.assertRegex(text, rf"  {re.escape(door)} +answers +{count} ")
        self.assertIn("not asked: cli query: 12 askings with a path prefix", text)
        self.assertIn("not asked: cli find: 20 askings", text)

    def test_no_door_refuses_what_a_set_asks_and_each_prefix_is_used(self) -> None:
        kept: list = []
        surfaces = compare_answers.set_surfaces

        def keep(binary, lib, index, folder, questions, into, private):
            surfaces(binary, lib, index, folder, questions, into, private)
            kept.append(into)

        for name, take in (("D-J2", lambda q: q[:4]), ("D-TEXT", lambda q: q[:4]),
                           ("D-LOCAL", lambda q: [x for x in q if x.scan][:1] + q[:3])):
            kept.clear()
            compare_answers.set_surfaces = keep
            try:
                status, text = self.run_on("--queries", name, take=take)
            finally:
                compare_answers.set_surfaces = surfaces
            self.assertEqual(status, 0, text)
            items = kept[0].items
            for key, value in items.items():
                self.assertNotIn(b'"error"', value[:200], key)
                if key.startswith("cli "):
                    self.assertTrue(value.endswith(b"--exit 0\n"), key)
            # a wrong prefix gives an empty list and no error: each door finds under it
            for door in ("cli search[", "serve[knowledge]", "mcp[knowledge]", "serve[find]", "mcp[find]"):
                found = [k for k, v in items.items()
                         if k.startswith(door) and k.endswith(" prefix") and compare_answers.has_results(v)]
                self.assertTrue(found, f"{name} {door}")

    def test_one_score_one_unit_off_is_caught_and_measured(self) -> None:
        status, text = self.run_on("--order-report", plant="query:ulp:quillard")
        self.assertEqual(status, 1, text)
        self.assertEqual(self.differing(text), ["cli query[0] json"])
        self.assertIn("scores that moved: 1\n", text)
        self.assertRegex(text, r"cli query\[0\] json: place 1 -> 1: .*; 1 ulp\n")

    def test_one_field_left_out_of_one_door_is_caught(self) -> None:
        status, text = self.run_on(plant="query:drop:quillard")
        self.assertEqual(status, 1, text)
        self.assertEqual(self.differing(text), ["cli query[0] json"])

    def test_two_results_swapped_are_caught_and_listed_as_a_pair(self) -> None:
        status, text = self.run_on("--order-report", plant="query:swap:quillard")
        self.assertEqual(status, 1, text)
        self.assertEqual(self.differing(text), ["cli query[0] json"])
        self.assertIn("pairs of two files: 1\n  cli query[0] json: places 1,2 -> 2,1:", text)

    def test_the_faults_are_caught_on_a_named_set(self) -> None:
        for fault in ("ulp", "drop", "swap"):
            status, text = self.run_on("--queries", "D-TEXT", take=lambda q: q[:4], plant=f"query:{fault}")
            self.assertEqual(status, 1, text)
            self.assertTrue(self.differing(text), text)
            self.assertTrue(all(k.startswith("cli query[") for k in self.differing(text)), text)

    def test_one_altered_server_line_on_a_named_set(self) -> None:
        status, text = self.run_on("--queries", "D-TEXT", take=lambda q: q[:4], plant="serve:ulp")
        self.assertEqual(status, 1, text)
        self.assertEqual(len(self.differing(text)), 1, text)
        self.assertTrue(self.differing(text)[0].startswith("serve[knowledge] "), text)

    def test_a_named_field_may_differ_and_is_printed(self) -> None:
        status, text = self.run_on(plant="roots:generation")
        self.assertEqual(status, 1, text)
        self.assertEqual(self.differing(text), ["cli roots"])
        status, text = self.run_on("--may-differ", "generation", "--may-differ", "time_ms", plant="roots:generation")
        self.assertEqual(status, 0, text)
        self.assertIn("fields that may differ: generation, time_ms; answers that differ only there: 1", text)

    def test_a_held_out_case_is_named_by_its_id_and_nothing_else(self) -> None:
        cases = local_cases()
        held = [c for c in cases if c["split"] != "tuning"][:2]
        tuning = [c for c in cases if c["split"] == "tuning"][:2]
        chosen = {c["id"] for c in held + tuning}
        status, text = self.run_on("--queries", "D-LOCAL", "--order-report",
                                   take=lambda q: [x for x in q if x.qid in chosen], plant="query:drop")
        self.assertEqual(status, 1, text)
        self.assertIn("set D-LOCAL: questions asked 4; held out 2\n", text)
        lines = text.splitlines()
        noticed = {re.search(r"\[(.*?)\]", lines[n - 1]).group(1)
                   for n, line in enumerate(lines) if line == "  held-out case: its answers are not printed"}
        caught = {re.search(r"\[(.*?)\]", key).group(1) for key in self.differing(text)}
        self.assertTrue(noticed)
        self.assertEqual(noticed, caught & {c["id"] for c in held})
        self.assertIn(f"held-out cases with a differing answer: {len(noticed)} of 2: {', '.join(sorted(noticed))}", text)
        for case in held:
            self.assertNotIn(case["request"]["query"], text)
        for line in lines:
            if any(f"[{c['id']}]" in line for c in held):
                self.assertNotIn("club/", line)
        self.assertNotIn("  A: b", text)
        self.assertNotIn("  B: b", text)


class JudgementTests(unittest.TestCase):
    """Rulings 17 to 25: what GREEN may say. No engine is needed."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.scratch = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.scratch.name)
        cls.questions = cls.folder / "questions.json"
        cls.questions.write_text('["quillard"]', encoding="utf-8")
        cls.made: dict[str, Path] = {}

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch.cleanup()

    def plain(self, how: str = "") -> Path:
        if how not in self.made:
            self.made[how] = script(self.folder, f"searchd-{how or 'plain'}",
                                    PLAIN.format(python=sys.executable, how=how))
        return self.made[how]

    def run_on(self, *options: str, a: str = "", b: str = "", take=None) -> tuple[int, str]:
        return run_compare(self.plain(a), self.plain(b), tempfile.mkdtemp(dir=self.scratch.name), *options,
                           take=take)

    def builtin(self, **how) -> tuple[int, str]:
        return self.run_on("--queries", str(self.questions), **how)

    def text_set(self, **how) -> tuple[int, str]:
        return self.run_on("--queries", "D-TEXT", take=lambda q: q[:2], **how)

    def test_the_stand_in_against_itself_is_green(self) -> None:
        for status, text in (self.builtin(), self.text_set()):
            self.assertEqual(status, 0, text)
            self.assertIn("not compared: the stderr of `serve` and `mcp`", text)

    def test_a_server_that_crashes_after_its_last_answer_is_red(self) -> None:
        for (status, text), keys in ((self.builtin(b="crashes"), ("serve[open] exit", "mcp exit")),
                                     (self.text_set(b="crashes"), ("serve[run] exit", "mcp[run] exit"))):
            self.assertEqual(status, 1, text)
            for key in keys:
                self.assertIn(f"DIFFERENT {key}\n", text)

    def test_no_question_is_not_green(self) -> None:
        empty = self.folder / "none.json"
        empty.write_text("[]", encoding="utf-8")
        for status, text in (self.run_on("--queries", str(empty)),
                             self.run_on("--queries", "D-TEXT", take=lambda q: [])):
            self.assertEqual(status, 2, text)
            self.assertIn("INCOMPLETE: no questions", text)
            self.assertNotIn("GREEN", text)

    def test_a_refusal_is_no_result(self) -> None:
        for value in (b'{"error":{"code":-1}}', b'{"jsonrpc":"2.0","result":{"isError":true,"content":[]}}',
                      b'{"results":[1]}\n--stderr--\n\n--exit 1\n', b"ERROR no"):
            self.assertTrue(compare_answers.refused(value), value)
            self.assertFalse(compare_answers.has_results(value), value)
        said = b'{"results":[{"content":"\\"isError\\":true"}]}\n--stderr--\n\n--exit 0\n'
        self.assertFalse(compare_answers.refused(said))
        self.assertTrue(compare_answers.has_results(said))

    def test_a_server_that_refuses_everything_is_not_carried_by_its_count_lines(self) -> None:
        status, text = self.builtin(a="refuses", b="refuses")
        self.assertEqual(status, 2, text)
        self.assertIn("VACUOUS", text)
        self.assertIn("serve[open]", text.split("VACUOUS")[1])

    def test_mcp_that_says_is_error_is_not_green(self) -> None:
        status, text = self.text_set(a="is-error", b="is-error")
        self.assertEqual(status, 2, text)
        self.assertRegex(text, r"mcp\[knowledge\] +answers +\d+  with results +0 ")

    def test_a_named_set_with_a_refusal_ends_with_2_and_counts_it(self) -> None:
        status, text = self.text_set(a="refuses-filename", b="refuses-filename")
        self.assertEqual(status, 2, text)
        self.assertIn("REFUSED: a door of a named set refused an answer: mcp[knowledge], serve[knowledge]", text)
        self.assertRegex(text, r"serve\[knowledge\] .*refused 4\n")
        self.assertRegex(text, r"cli query .*refused 0\n")

    def test_a_server_that_ends_early_on_the_built_in_set_is_incomplete(self) -> None:
        status, text = self.builtin(a="short", b="short")
        self.assertEqual(status, 2, text)
        self.assertIn("INCOMPLETE: serve[open] ended early", text)

    def test_a_difference_is_shown_where_it_is(self) -> None:
        a, b = compare_answers.Answers("A"), compare_answers.Answers("B")
        a.add("cli roots", b"a" * 5000 + b"OLD" + b"z" * 1000)
        b.add("cli roots", b"a" * 5000 + b"NEW" + b"z" * 900)
        out = io.StringIO()
        compare_answers.compare(a, b, out)
        text = out.getvalue()
        self.assertIn("first differing byte at offset 5000; lengths A 6003, B 5903", text)
        self.assertIn("  A: b'" + "a" * 100 + "OLD", text)
        self.assertIn("  B: b'" + "a" * 100 + "NEW", text)

    def test_on_d_local_no_bytes_are_printed_for_any_case(self) -> None:
        cases = local_cases()
        chosen = {next(c["id"] for c in cases if c["split"] == split) for split in ("tuning", "held_out")}
        status, text = self.run_on("--queries", "D-LOCAL", b="other",
                                   take=lambda q: [x for x in q if x.qid in chosen])
        self.assertEqual(status, 1, text)
        keys = [line for line in text.splitlines() if line.startswith("DIFFERENT ")]
        for case in chosen:
            self.assertTrue([k for k in keys if f"[{case}]" in k or f" {case} " in k], case)
        self.assertEqual(text.count("first differing byte at offset "),
                         len([k for k in keys if "index file" not in k]))
        self.assertNotIn("zq-mark", text)
        control = self.text_set(b="other")[1]
        self.assertIn("zq-mark", control)

    def test_an_answer_only_the_second_side_has_is_red(self) -> None:
        status, text = self.builtin(b="extra-line")
        self.assertEqual(status, 1, text)
        self.assertRegex(text, r"DIFFERENT mcp #\d+: only in B\n")
        self.assertIn("differing: 1;", text)

    def test_a_difference_in_an_index_file_alone_is_red(self) -> None:
        status, text = self.text_set(b="extra-file")
        self.assertEqual(status, 1, text)
        self.assertIn("differing: 0; index files differing: 1", text)

    def test_the_servers_are_asked_every_field_without_and_with_the_prefix(self) -> None:
        sent: list = []
        real = compare_answers.rpc_session

        def spy(argv, lines, timeout=120):
            sent.extend((argv[1], line.get("params", {})) for line in lines)
            return real(argv, lines, timeout)

        compare_answers.rpc_session = spy
        try:
            status, text = self.run_on("--queries", "D-TEXT", take=lambda q: q[:1])
        finally:
            compare_answers.rpc_session = real
        self.assertEqual(status, 0, text)
        asked = set()
        for command, params in sent:
            params = params.get("arguments", params)
            if "search_field" in params:
                asked.add((command, params["search_field"], "path_prefix" in params))
        self.assertEqual(asked, {(c, f, p) for c in ("serve", "mcp") for f in ("content", "filename", "both")
                                 for p in (False, True)})

    def spied_commands(self, *options: str, take=None) -> list[list[str]]:
        seen: list = []
        real = compare_answers.run

        def spy(argv, timeout=120):
            seen.append(argv[1:])
            return real(argv, timeout)

        compare_answers.run = spy
        try:
            status, text = self.run_on(*options, take=take)
        finally:
            compare_answers.run = real
        self.assertEqual(status, 0, text)
        return seen

    def test_search_is_asked_under_the_prefix_folder_too(self) -> None:
        seen = self.spied_commands("--queries", "D-TEXT", take=lambda q: [x for x in q if x.rel.endswith("/")][:1])
        for field in ("content", "filename", "both"):
            targets = [a[1] for a in seen if a[0] == "search" and a[a.index("--search-field") + 1] == field]
            self.assertEqual(len(targets), 4)  # without and with the prefix, for each side
            for whole, under in (targets[:2], targets[2:]):
                self.assertTrue(under.startswith(whole + "/"), targets)

    def test_the_built_in_set_asks_context_lines_and_a_second_page(self) -> None:
        kept: list = []
        report = compare_answers.report

        def keep(args, answers, *rest):
            kept.extend(answers["A"].items)
            return report(args, answers, *rest)

        compare_answers.report = keep
        try:
            seen = self.spied_commands("--queries", str(self.questions))
        finally:
            compare_answers.report = report
        self.assertLessEqual({"cli scan context", "cli find page", "cli find next"}, set(kept))
        self.assertTrue([a for a in seen if a[0] == "scan" and a[-2:] == ["--context", "2"]])
        pages = [a for a in seen if a[0] == "find" and "--page-size" in a]
        self.assertEqual([a[a.index("--page-size") + 1:] for a in pages], [["1"], ["1", "--cursor", "1:1"]] * 2)
        self.assertIn("not asked: vector and hybrid mode", self.builtin()[1])
        self.assertIn("ss_evidence: no named set asks these", self.text_set()[1])

    def test_every_run_prints_the_digests_of_the_programs(self) -> None:
        status, text = self.text_set(b="other")
        for name, how in (("a", ""), ("b", "other")):
            digest = hashlib.sha256(self.plain(how).read_bytes()).hexdigest()
            self.assertIn(f"sha256 {name}: {digest}\n", text)

    def test_no_program_is_left_the_callers_standard_input(self) -> None:
        calls: list = []
        real = subprocess.run

        def spy(*args, **kwargs):
            calls.append((args[0], kwargs.get("input") is not None or kwargs.get("stdin") == subprocess.DEVNULL))
            return real(*args, **kwargs)

        subprocess.run = spy
        try:
            self.builtin()
            self.text_set()
            self.run_on("--queries", "D-J2", take=lambda q: q[:1])
            self.run_on("--index", str(self.folder), "--folder", str(self.folder), "--queries", str(self.questions))
        finally:
            subprocess.run = real
        self.assertEqual([argv for argv, closed in calls if not closed and "searchd" in str(argv)], [])
        self.assertEqual([argv for argv, closed in calls if not closed and "generate.py" in str(argv)], [])
        self.assertTrue(any("list-files" in argv and "--page-size" in argv for argv, _ in calls))

    def test_a_run_that_cannot_be_made_ends_with_2(self) -> None:
        def raising(name, base):
            raise RuntimeError("zq-words of a question")

        def slow(argv, timeout=120):
            raise subprocess.TimeoutExpired(argv, 1)

        status, text = run_compare(self.folder / "absent", self.plain(), tempfile.mkdtemp(dir=self.scratch.name),
                                   "--queries", str(self.questions))
        self.assertEqual(status, 2, text)
        self.assertIn("INCOMPLETE: FileNotFoundError", text)
        for name, stand_in, said, options in (
                ("load_set", raising, "INCOMPLETE: RuntimeError at ", ("--queries", "D-TEXT")),
                ("run", slow, "INCOMPLETE: a program did not end in time", ("--queries", str(self.questions)))):
            real = getattr(compare_answers, name)
            setattr(compare_answers, name, stand_in)
            try:
                status, text = self.run_on(*options)
            finally:
                setattr(compare_answers, name, real)
            self.assertEqual(status, 2, text)
            self.assertIn(said, text)
            self.assertNotIn("zq-words", text)
            self.assertNotIn("quillard", text)
        not_a_library = str(self.questions)
        status, text = self.run_on("--queries", str(self.questions), "--lib-a",
                                                               not_a_library, "--lib-b", not_a_library)
        self.assertEqual(status, 2, text)
        self.assertIn("INCOMPLETE: OSError", text)


class LibraryDoorOfASetTests(unittest.TestCase):
    """Ruling 25: the C library's door of a named set, and its held-out marks."""

    def test_the_library_is_asked_and_its_held_out_keys_are_marked(self) -> None:
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            self.skipTest("SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
        shipped = ROOT / "bindings" / "dart" / "search_simpli" / "native" / "macos-arm64" / "libsearch_simpli.dylib"
        library = os.environ.get("SEARCH_SIMPLI_LIBRARY_PATH")
        if not library and platform.system() == "Darwin" and platform.machine() == "arm64" and shipped.exists():
            library = str(shipped)
        if not library:
            self.skipTest("no library for this machine")
        cases = local_cases()
        held = next(c["id"] for c in cases if c["split"] != "tuning" and c["request"]["op"] == "scan")
        tuning = next(c["id"] for c in cases if c["split"] == "tuning" and c["request"]["op"] == "scan")
        marked: dict = {}
        real = compare_answers.set_surfaces

        def keep(binary, lib, index, folder, questions, into, private):
            real(binary, lib, index, folder, questions, into, private)
            marked.update(private)

        with tempfile.TemporaryDirectory() as scratch:
            binary = build_searchd(Path(scratch))
            compare_answers.set_surfaces = keep
            try:
                status, text = run_compare(binary, binary, str(Path(scratch) / "work"), "--queries", "D-LOCAL",
                                           "--lib-a", library, "--lib-b", library,
                                           take=lambda q: [x for x in q if x.qid in (held, tuning)])
            finally:
                compare_answers.set_surfaces = real
        self.assertEqual(status, 0, text)
        for door, count in (("lib query", 12), ("lib find", 4), ("lib scan", 4)):
            self.assertRegex(text, rf"  {door} +answers +{count} ")
        keys = {k for k in marked if k.startswith("lib ")}
        self.assertEqual(len(keys), 10, keys)
        self.assertTrue(all(f"[{held}]" in k for k in keys), keys)


if __name__ == "__main__":
    unittest.main()
