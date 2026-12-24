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
import io
import os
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
        held: list = []

        def only_held(questions):
            held.extend([q for q in questions if q.held][:2])
            return held[-2:]

        status, text = self.run_on("--queries", "D-LOCAL", "--order-report", take=only_held, plant="query:drop")
        self.assertEqual(status, 1, text)
        self.assertIn("held-out case: its answers are not printed", text)
        caught = {re.search(r"\[(.*?)\]", key).group(1) for key in self.differing(text)}
        self.assertTrue(caught)
        self.assertIn(f"held-out cases with a differing answer: {len(caught)} of 2: {', '.join(sorted(caught))}", text)
        for question in held:
            self.assertNotIn(question.text, text)
        self.assertNotIn("club/", text)
        self.assertNotIn("home/", text)


if __name__ == "__main__":
    unittest.main()
