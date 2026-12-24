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

import io
import os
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


if __name__ == "__main__":
    unittest.main()
