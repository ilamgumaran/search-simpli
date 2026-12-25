"""S9-T21 (the vision's tool T-01): the engine's runner of the specification's vectors,
`zig/src/tests/vector_runner_test.zig`, run by `zig build test-vectors` in Debug.

Its sums are compared with a count of the files made here, and two planted faults,
each on a scratch copy, must fail it: the last bit of one vector changed, and one
kind taken out of its table. Needs `zig` on PATH; only the explicit
`SEARCH_SIMPLI_NO_ZIG=1` skips, as in tests/test_cli_process.py."""

from __future__ import annotations

import collections
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
VECTORS = REPO / "docs" / "vision" / "spec" / "vectors"
RUNNER = "zig/src/tests/vector_runner_test.zig"
CLAIMED = {"number", "contribution", "cut"}
# The kind `cut`: what the owner declares in `cut_as` reaches no function of the engine.
KNOWN_DIFFERENCES = ["V-CUT-056", "V-CUT-057"]
# The build runner indents what a failing test printed.
_SUMS = re.compile(r"^ *vectors: (?:kind=(\w+) )?(?=count=|total=)(.*)$", re.M)


def count_files(folder: Path) -> collections.Counter:
    return collections.Counter(v["kind"] for f in sorted(folder.glob("*.json"))
                               for v in json.loads(f.read_text(encoding="utf-8"))["vectors"])


def run_vectors(root: Path, folder: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["zig", "build", "test-vectors", f"-Dvectors={folder}"], cwd=root / "zig",
                          capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900)


def sums(output: str) -> dict:
    """kind (None for the total) -> the numbers of its line."""
    return {match.group(1): {key: int(value) for key, value in re.findall(r"(\w+)=(\d+)", match.group(2))}
            for match in _SUMS.finditer(output)}


class VectorRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest("SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
        if shutil.which("zig") is None:
            raise AssertionError("zig is not on PATH")

    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory(prefix="vector runner ")
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)

    def test_every_vector_of_the_files_is_passed_or_not_claimed_or_a_known_difference(self):
        done = run_vectors(REPO, VECTORS)
        self.assertEqual(done.returncode, 0, done.stderr)
        files = count_files(VECTORS)
        got = sums(done.stderr)
        total = got.pop(None)
        self.assertEqual({kind: row["count"] for kind, row in got.items()}, dict(files))
        for kind, row in got.items():
            with self.subTest(kind):
                self.assertEqual(row["passed"] + row["failed"] + row["not_claimed"], files[kind])
                self.assertEqual(row["not_claimed"], 0 if kind in CLAIMED else files[kind])
                self.assertEqual(row["broken"], 0)
        self.assertEqual(total["total"], sum(files.values()))
        self.assertEqual(total["passed"] + total["not_claimed"], sum(files.values()) - len(KNOWN_DIFFERENCES))
        self.assertEqual(re.findall(r"KNOWN DIFFERENCE (\S+)", done.stderr), KNOWN_DIFFERENCES)

    def test_the_last_bit_of_one_vector_changed_fails_the_run(self):
        folder = self.scratch / "vectors"
        shutil.copytree(VECTORS, folder)
        scores = folder / "scores.json"
        lines = scores.read_text(encoding="utf-8").splitlines(keepends=True)
        at = next(i for i, line in enumerate(lines) if '"id": "V-CON-001"' in line)
        self.assertEqual(lines[at].count('"expected": {"bits": "40600000"}'), 1)
        lines[at] = lines[at].replace('"expected": {"bits": "40600000"}', '"expected": {"bits": "40600001"}')
        scores.write_text("".join(lines), encoding="utf-8")
        done = run_vectors(REPO, folder)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("FAULT V-CON-001 (contribution): expected bits 40600001, had 40600000", done.stderr)
        self.assertEqual(sums(done.stderr)["contribution"]["failed"], 1)

    def test_a_kind_taken_out_of_the_table_fails_the_run(self):
        root = self.scratch / "repo"
        shutil.copytree(REPO / "zig", root / "zig", ignore=shutil.ignore_patterns(".zig-cache", "zig-out", "zig-pkg"))
        shutil.copytree(REPO / "contracts", root / "contracts")
        runner = root / RUNNER
        row = '    .{ .name = "words", .step = "A2" },\n'
        text = runner.read_text(encoding="utf-8")
        self.assertEqual(text.count(row), 1)
        runner.write_text(text.replace(row, ""), encoding="utf-8")
        done = run_vectors(root, VECTORS)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("the kind 'words' is not in the table", done.stderr)
        self.assertEqual(sums(done.stderr)[None]["total"], sum(count_files(VECTORS).values()))


if __name__ == "__main__":
    unittest.main()
