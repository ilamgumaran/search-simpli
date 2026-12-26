"""S9-T21 (the vision's tool T-01): the engine's runner of the specification's vectors,
`zig/src/tests/vector_runner_test.zig`, run by `zig build test-vectors` in Debug.

Its sums are compared with a count of the files made here, and faults planted on
scratch copies must fail it: the last bit of one vector changed, one kind taken out
of its table, and twenty damages in one folder, one for each check of its own. Needs `zig` on PATH; only the explicit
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


def damage(folder: Path, vector: str, old: str, new: str) -> None:
    """In the line of the vector with the id `vector`, `old` becomes `new`."""
    for path in sorted(folder.glob("*.json")):
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        for at, line in enumerate(lines):
            if f'"id": "{vector}"' in line:
                if line.count(old) != 1:
                    raise AssertionError(f"{vector}: {old!r} stands {line.count(old)} times")
                lines[at] = line.replace(old, new)
                path.write_text("".join(lines), encoding="utf-8")
                return
    raise AssertionError(f"no vector {vector}")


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

    def test_twenty_damages_in_one_folder_are_each_named(self):
        folder = self.scratch / "vectors"
        shutil.copytree(VECTORS, folder)
        # A count's last bit; a sign bit; `accepted` turned over, with the bits it then needs.
        damage(folder, "V-NUM-011", '"bits": "4b800000"', '"bits": "4b800001"')
        damage(folder, "V-NUM-002", '"bits": "40e00000"', '"bits": "c0e00000"')
        damage(folder, "V-NUM-004", '"accepted": false, "bits": null', '"accepted": true, "bits": "3f99999a"')
        # One length, then one character of a text; the passages stay as many.
        damage(folder, "V-CUT-002", '[[1, 4, 22, ', '[[1, 4, 23, ')
        damage(folder, "V-CUT-003", r'22, "# One\nalpha', r'22, "# One\nalphb')
        # A listed difference made to expect what the engine gives.
        damage(folder, "V-CUT-056",
               r'[[1, 2, 11, "# One\nalpha"], [3, 4, 10, "# Two\nbeta"]]',
               r'[[1, 4, 22, "# One\nalpha\n# Two\nbeta"]]')
        damage(folder, "V-TEXT-002", '"id": "V-TEXT-002"', '"id": "V-TEXT-001"')
        damage(folder, "V-CON-002", '"kind": "contribution"', '"kind": "contribution", "note": 1')
        damage(folder, "V-CON-003", ', "k1": "3f99999a"', '')
        # A further field in each place that is held to its fields, and a field of the vector gone.
        damage(folder, "V-CON-004", '"input": {', '"input": {"note": 1, ')
        damage(folder, "V-CUT-004", '"input": {', '"input": {"note": 1, ')
        damage(folder, "V-CUT-005", '"expected": {', '"expected": {"note": 1, ')
        damage(folder, "V-TEXT-003", '"kind": "words"', '"kind": "words", "note": 1')
        damage(folder, "V-CON-005", '"rules": ["SPEC-SCORE-06"], ', '')
        # The other places held to their fields: an expected, a count, a decimal, a file.
        damage(folder, "V-CON-006", '"expected": {', '"expected": {"note": 1, ')
        damage(folder, "V-NUM-012", '"input": {', '"input": {"note": 1, ')
        damage(folder, "V-NUM-013", '"expected": {', '"expected": {"note": 1, ')
        damage(folder, "V-NUM-005", '"input": {', '"input": {"note": 1, ')
        (folder / "zy.json").write_text('{"form": 1, "suite": "x", "part": "x", "status": "x", "vectors": [], "note": 1}\n',
                                        encoding="utf-8")
        (folder / "zz.json").write_text('{"form": 1,\n"vectors": [\n{"id": "V-BAD-001",\noops\n', encoding="utf-8")
        done = run_vectors(REPO, folder)
        self.assertNotEqual(done.returncode, 0)
        faults = re.findall(r"^ *vectors: FAULT (.*)$", done.stderr, re.M)
        expected = [
            r"V-NUM-011 \(number\): expected bits 4b800001, had 4b800000$",
            r"V-NUM-002 \(number\): expected bits c0e00000, had 40e00000$",
            r"V-NUM-004 \(number\): expected accepted=true, had accepted=false$",
            r"V-CUT-002 \(cut\): expected passages \[\[1,4,23,",
            r'V-CUT-003 \(cut\): expected passages \[\[1,4,22,"# One\\nalphb',
            r"V-CUT-056 \(cut\): listed as a known difference, and it passes$",
            r"words\.json: the id V-TEXT-001 stands twice$",
            r"scores\.json: V-CON-002: a vector has exactly six fields$",
            r"scores\.json: V-CON-003 \(contribution\): the vector could not be put to the engine: Malformed$",
            r"scores\.json: V-CON-004 \(contribution\): the vector could not be put to the engine: Malformed$",
            r"passages\.json: V-CUT-004 \(cut\): the vector could not be put to the engine: Malformed$",
            r"passages\.json: V-CUT-005 \(cut\): the vector could not be put to the engine: Malformed$",
            r"words\.json: V-TEXT-003: a vector has exactly six fields$",
            r"scores\.json: V-CON-005: a vector has exactly six fields$",
            r"scores\.json: V-CON-006 \(contribution\): the vector could not be put to the engine: Malformed$",
            r"numbers\.json: V-NUM-012 \(number\): the vector could not be put to the engine: Malformed$",
            r"numbers\.json: V-NUM-013 \(number\): the vector could not be put to the engine: Malformed$",
            r"numbers\.json: V-NUM-005 \(number\): the vector could not be put to the engine: Malformed$",
            r"zy\.json: not a file of vectors of form 1$",
            r"zz\.json: not JSON \(\w+\) at line 4; the last vector begun there is V-BAD-001$",
        ]
        for pattern in expected:
            with self.subTest(pattern):
                self.assertEqual(sum(bool(re.match(pattern, fault)) for fault in faults), 1, faults)
        self.assertEqual(len(faults), len(expected), faults)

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
