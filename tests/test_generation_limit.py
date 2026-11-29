"""S6-T25 (S4, ruling 3): a caller's generation number above 9,223,372,036,854,775,807
(int64's maximum, the type `ss_import_json` returns it as) is refused before
anything is written, on every entry that takes one, with the error an invalid
argument gets there and a message naming the limit; the largest number is still
taken. Before, `import-json` (and `ss_import_json`) published such a number and
then reported failure, or panicked in a Debug build.

The binary is found as `test_cli_process.py` finds it: `$SEARCHD_BINARY`, else one
Debug `zig build --prefix <tmp>`; `SEARCH_SIMPLI_NO_ZIG=1` skips the process tests.
The Python reference's tests need no binary."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from search_platform import folders, interchange  # noqa: E402

LIMIT = 9223372036854775807
LINE = ("error: GenerationTooLarge: the payload's generation is above 9223372036854775807, "
        "the largest generation number; publish a smaller number\n")
ABOVE = ("9223372036854775808", "18446744073709551615", "18446744073709551616", "1e19", '"9223372036854775808"')


def payload(generation: str) -> str:
    return ('{"format_version":1,"generation":' + generation + ',"analyzer_id":"ascii-alnum-v1",'
            '"embedding_model_id":"none","documents":[{"id":"one","path":"a.md","start_line":1,'
            '"end_line":1,"text":"alpha beta","vector":[]}]}')


def directory_bytes(directory: Path) -> dict:
    return {p.name: p.read_bytes() for p in sorted(directory.iterdir())}


class ReferenceTests(unittest.TestCase):
    def test_the_reference_export_refuses_a_number_above_the_limit_and_takes_the_largest(self) -> None:
        index = {"chunks": []}
        for number in (LIMIT + 1, 2**64 - 1, 2**64):
            with self.assertRaisesRegex(ValueError, "^generation is above 9223372036854775807, the largest generation number$"):
                interchange.build_interchange(index, generation=number)
        self.assertEqual(interchange.build_interchange(index, generation=LIMIT)["generation"], LIMIT)

    def test_the_reference_apply_refuses_an_expect_generation_above_the_limit(self) -> None:
        for number in (LIMIT + 1, 2**64):
            with self.assertRaises(folders.ApplyError) as caught:
                folders.parse_request({"expect_generation": number, "changes": []})
            self.assertEqual(caught.exception.code, "invalid_argument")
            self.assertEqual(str(caught.exception), "expect_generation is above 9223372036854775807, the largest generation number")
        self.assertEqual(folders.parse_request({"expect_generation": LIMIT, "changes": []})[0], LIMIT)


class ProcessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest("SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
        cls.scratch = tempfile.TemporaryDirectory()
        override = os.environ.get("SEARCHD_BINARY")
        if override:
            cls.binary = Path(override).resolve()
        else:
            if shutil.which("zig") is None:
                raise AssertionError("zig is not on PATH and SEARCHD_BINARY is not set")
            prefix = Path(cls.scratch.name) / "prefix"
            built = subprocess.run(["zig", "build", "--prefix", str(prefix)], cwd=ROOT / "zig",
                                   capture_output=True, text=True)
            if built.returncode != 0:
                raise AssertionError("zig build failed:\n" + built.stderr)
            cls.binary = prefix / "bin" / "searchd"
        cls.work = Path(cls.scratch.name) / "work"
        (cls.work / "docs").mkdir(parents=True)
        (cls.work / "docs" / "a.md").write_text("alpha beta\n", encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch.cleanup()

    def run_searchd(self, *args: str, stdin: str = "") -> subprocess.CompletedProcess:
        return subprocess.run([str(self.binary), *args], cwd=self.work, capture_output=True, text=True,
                              input=stdin, timeout=60)

    def write(self, name: str, text: str) -> str:
        (self.work / name).write_text(text, encoding="utf-8")
        return name

    def test_import_json_refuses_a_number_above_the_limit_and_changes_nothing(self) -> None:
        first = self.run_searchd("import-json", "imp", self.write("p1.json", payload("1")))
        self.assertEqual(first.returncode, 0, first.stderr)
        before = directory_bytes(self.work / "imp")
        for number in ABOVE:
            with self.subTest(number=number):
                done = self.run_searchd("import-json", "imp", self.write("big.json", payload(number)))
                self.assertEqual((done.returncode, done.stdout, done.stderr), (1, "", LINE))
                self.assertEqual(directory_bytes(self.work / "imp"), before)
        # A new directory: the refusal comes after the directory is opened or
        # created, as for every refusal of a payload (generation 0 too).
        done = self.run_searchd("import-json", "fresh", self.write("big.json", payload(ABOVE[0])))
        self.assertEqual((done.returncode, done.stderr), (1, LINE))
        self.assertEqual(list((self.work / "fresh").iterdir()), [])

    def test_the_largest_number_publishes_and_is_reported(self) -> None:
        done = self.run_searchd("import-json", "largest", self.write("max.json", payload(str(LIMIT))))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stderr, f"imported generation {LIMIT}: documents=1 terms=2 postings=2 vector_dimensions=0\n")
        self.assertTrue((self.work / "largest" / f"documents-{LIMIT}.hybseg").is_file())
        status = self.run_searchd("serve", "largest",
                                  stdin='{"jsonrpc":"2.0","id":1,"method":"index_status","params":{}}\n')
        self.assertEqual(json.loads(status.stdout)["result"]["generation"], LIMIT)
        indexed = self.run_searchd("index", "docs", "--out", "by-index", "--generation", str(LIMIT))
        self.assertEqual(indexed.returncode, 0, indexed.stderr)
        self.assertIn(f" generation={LIMIT} ", indexed.stdout)

    def test_index_generation_and_apply_expect_generation_are_usage_errors_naming_the_limit(self) -> None:
        for number in ABOVE[:3]:
            with self.subTest(number=number):
                done = self.run_searchd("index", "docs", "--out", "never", "--generation", number)
                self.assertEqual((done.returncode, done.stdout), (2, ""))
                self.assertEqual(done.stderr, f"searchd: invalid value for --generation: '{number}' "
                                              "(above 9223372036854775807, the largest generation number)\n")
                self.assertFalse((self.work / "never").exists())
                applied = self.run_searchd("apply", "never", "--changes", "c.json", "--expect-generation", number)
                self.assertEqual((applied.returncode, applied.stdout), (2, ""))
                self.assertEqual(applied.stderr, f"searchd: invalid value for --expect-generation: '{number}' "
                                                 "(above 9223372036854775807, the largest generation number)\n")
                self.assertFalse((self.work / "never").exists())

    def test_apply_changes_over_rpc_and_mcp_names_the_limit_as_the_reference_does(self) -> None:
        built = self.run_searchd("index", "docs", "--out", "served")
        self.assertEqual(built.returncode, 0, built.stderr)
        before = directory_bytes(self.work / "served")
        message = "expect_generation is above 9223372036854775807, the largest generation number"
        request = ('{"jsonrpc":"2.0","id":1,"method":"apply_changes","params":'
                   '{"expect_generation":9223372036854775808,"changes":[]}}\n')
        served = self.run_searchd("serve", "served", "--allow-write", stdin=request)
        self.assertEqual(json.loads(served.stdout)["error"], {"code": -32602, "message": "Invalid params: " + message})
        lines = [
            '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25",'
            '"capabilities":{},"clientInfo":{"name":"test","version":"0"}}}',
            '{"jsonrpc":"2.0","method":"notifications/initialized"}',
            '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"apply_changes","arguments":'
            '{"expect_generation":9223372036854775808,"changes":[]}}}',
        ]
        mcp = self.run_searchd("mcp", "served", "--allow-write", stdin="\n".join(lines) + "\n")
        answers = {item.get("id"): item for item in map(json.loads, mcp.stdout.splitlines())}
        self.assertIn(message, json.dumps(answers[2]))
        self.assertEqual(directory_bytes(self.work / "served"), before)
        with self.assertRaises(folders.ApplyError) as caught:
            folders.parse_request({"expect_generation": 9223372036854775808, "changes": []})
        self.assertEqual(str(caught.exception), message)


if __name__ == "__main__":
    unittest.main()
