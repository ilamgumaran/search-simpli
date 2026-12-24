"""S9-T14: one collection cut into many indexes (`scripts/cut_collection.py`).

The cut, the count of the files, the stand-in join and how a joined list is
judged need no engine. The runs over a small invented folder build `searchd`
(`$SEARCHD_BINARY`, else `zig build`); `SEARCH_SIMPLI_NO_ZIG=1` (CI) skips
them. All content is invented."""

from __future__ import annotations

import collections
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cut_collection  # noqa: E402
from compare_order import Hit  # noqa: E402


def hit(path: str, score: float, line: int = 1) -> Hit:
    return Hit(f"{path}:{line}", ("", path), f"{path}:{line}-{line + 1}", score)


def names(n: int) -> list[str]:
    return sorted(f"{'abc'[i % 3]}/f{i:03d}.md" for i in range(n))


class CutTests(unittest.TestCase):
    def test_every_file_is_in_exactly_one_part(self) -> None:
        files = names(31) + ["top.md"]
        for rule in cut_collection.RULES:
            for n in (1, 2, 7, 50):
                parts = cut_collection.cut(files, n, rule, 1)
                self.assertEqual(len(parts), n)
                self.assertEqual(sorted(f for p in parts for f in p), sorted(files), (rule, n))

    def test_the_seed_decides_the_cut(self) -> None:
        files = names(60)
        for rule in ("random", "uneven"):
            self.assertEqual(cut_collection.cut(files, 7, rule, 3), cut_collection.cut(files, 7, rule, 3))
            self.assertNotEqual(cut_collection.cut(files, 7, rule, 3), cut_collection.cut(files, 7, rule, 4))

    def test_uneven_gives_one_part_nine_tenths(self) -> None:
        for n in (2, 7, 50):
            sizes = [len(p) for p in cut_collection.cut(names(100), n, "uneven", 1)]
            self.assertEqual(sizes[0], 90)
            self.assertEqual(sum(sizes[1:]), 10)
            self.assertLessEqual(max(sizes[1:]) - min(sizes[1:]), 1)

    def test_folder_keeps_a_first_folder_together_and_leaves_parts_empty(self) -> None:
        parts = cut_collection.cut(names(30) + ["top.md"], 7, "folder", 1)
        self.assertEqual([sorted({f.split("/")[0] for f in p}) for p in parts],
                         [["top.md"], ["a"], ["b"], ["c"], [], [], []])

    def test_a_double_is_one_file_in_two_parts(self) -> None:
        parts = cut_collection.cut(names(20), 7, "random", 1)
        name = cut_collection.double(parts, 1)
        self.assertEqual(sum(p.count(name) for p in parts), 2)
        self.assertEqual(sum(len(p) for p in parts), 21)


class CheckFilesTests(unittest.TestCase):
    whole = collections.Counter(["a.md", "b.md", "c.md"])

    def parts(self, *lists):
        return [collections.Counter(p) for p in lists]

    def test_the_files_of_the_parts_counted_are_the_whole_s(self) -> None:
        self.assertEqual(cut_collection.check_files(self.whole, self.parts(["a.md", "c.md"], [], ["b.md"]), []), [])

    def test_a_lost_file_is_named(self) -> None:
        self.assertEqual(cut_collection.check_files(self.whole, self.parts(["a.md"], ["b.md"]), []), ["lost: c.md"])

    def test_a_file_in_two_parts_is_named_unless_asked(self) -> None:
        twice = self.parts(["a.md", "b.md"], ["b.md", "c.md"])
        self.assertEqual(cut_collection.check_files(self.whole, twice, []), ["too many: b.md"])
        self.assertEqual(cut_collection.check_files(self.whole, twice, ["b.md"]), [])


class JoinTests(unittest.TestCase):
    def test_the_score_sorts_first_then_the_path_then_the_line(self) -> None:
        joined = cut_collection.join([[hit("z.md", 3.0), hit("b.md", 1.0, 9)],
                                      [hit("a.md", 2.0), hit("b.md", 1.0, 2), hit("a.md", 1.0, 5)]], 10)
        self.assertEqual([h.label for h in joined],
                         ["z.md:1-2", "a.md:1-2", "a.md:5-6", "b.md:2-3", "b.md:9-10"])

    def test_the_cut_is_at_k(self) -> None:
        parts = [[hit(f"{p}{i}.md", 10.0 - i) for i in range(8)] for p in "ab"]
        self.assertEqual(len(cut_collection.join(parts)), 10)

    def test_each_kind_of_difference(self) -> None:
        whole = [hit("a.md", 3.0), hit("a.md", 2.0, 5), hit("b.md", 1.0)]
        kind = cut_collection.kind_of
        self.assertIsNone(kind(whole, list(whole)))
        self.assertEqual(kind(whole, [whole[0], whole[1], hit("c.md", 1.0)]), "files")
        self.assertEqual(kind(whole, [whole[0], hit("a.md", 2.0, 7), whole[2]]), "passages")
        self.assertEqual(kind(whole, [whole[1], whole[0], whole[2]]), "order")
        self.assertEqual(kind(whole, [hit("a.md", 3.5), whole[1], whole[2]]), "scores")

    def test_a_list_one_shorter_than_k_is_caught(self) -> None:
        whole = [hit(f"f{i}.md", 20.0 - i) for i in range(10)]
        found = cut_collection.count([whole], [[whole[:9]]])
        self.assertEqual((found["differ"], found["files"], found["short"]), (1, 1, 1))
        self.assertEqual(cut_collection.count([whole], [[whole]])["differ"], 0)

    def test_a_join_of_two_parts_is_counted_once_a_question(self) -> None:
        whole = [hit("a.md", 3.0), hit("b.md", 2.0)]
        found = cut_collection.count([whole], [[[hit("a.md", 1.0)]], [[hit("b.md", 2.0)]]])
        self.assertEqual((found["differ"], found["order"], found["scores"], found["short"]), (1, 1, 0, 0))


FOLDER = {
    "shelf/quill.md": "# Quill\n\nThe quillard ledger lists vorbelin entries.\n",
    "shelf/plan.md": "# Day plan\n\nPlumbex and tarnish are listed twice. The ledger stays open.\n",
    "loft/keep.md": "# Kept\n\nThe tarnoz box and the quillard ledger.\n",
    "loft/open.md": "# Open\n\nPlumbex and vorbelin and nothing else.\n",
    "cellar/rack.md": "# Rack\n\nquillard quillard tarnish plumbex.\n",
    "cellar/old.md": "# Old\n\nThe tarnoz ledger and vorbelot.\n",
    "top.md": "# Top\n\nA ledger of plumbex lies on top.\n",
}
QUERIES = ["quillard", "ledger", "plumbex tarnish", "tarnoz ledger", "vorbelin", "zzlorp"]


class RunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest("SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
        cls.scratch = tempfile.TemporaryDirectory()
        base = Path(cls.scratch.name)
        cls.binary = os.environ.get("SEARCHD_BINARY")
        if not cls.binary:
            built = subprocess.run(["zig", "build", "--prefix", str(base / "prefix")], cwd=ROOT / "zig",
                                   capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=540)
            if built.returncode != 0:
                raise AssertionError("zig build failed:\n" + built.stderr)
            cls.binary = str(base / "prefix" / "bin" / "searchd")
        cls.folder = base / "folder"
        for name, text in FOLDER.items():
            (cls.folder / name).parent.mkdir(parents=True, exist_ok=True)
            (cls.folder / name).write_text(text, encoding="utf-8")
        cls.queries = base / "queries.json"
        cls.queries.write_text(json.dumps(QUERIES), encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch.cleanup()

    def cutter(self, *extra: str, queries: Path | None = None) -> tuple[int, str]:
        out = io.StringIO()
        work = Path(tempfile.mkdtemp(dir=self.scratch.name))
        status = cut_collection.main(["--searchd", self.binary, "--work", str(work), "--folder", str(self.folder),
                                      "--queries", str(queries or self.queries), *extra], out)
        return status, out.getvalue()

    def test_every_cut_counts_its_files_and_is_measured(self) -> None:
        status, out = self.cutter("--parts", "1", "2", "7")
        self.assertEqual(status, 0, out)
        self.assertIn("differing 0, refused 0", out)
        self.assertIn("one part (the stand-in's own order): differ 0,", out)
        for rule in cut_collection.RULES:
            for n in (1, 2, 7):
                self.assertRegex(out, rf"cut-{rule}-{n}: parts {n},.*files counted 7\+0 = whole; questions 6; ")
            self.assertRegex(out, rf"cut-{rule}-1: .* differ 0,")
        self.assertRegex(out, r"cut-random-7: .* differ [1-9]")
        self.assertNotIn("quillard", out)

    def test_doubles_an_empty_part_and_another_analyser(self) -> None:
        status, out = self.cutter("--parts", "2", "--rule", "random", "--double", "--empty", "--other-analyser")
        self.assertEqual(status, 0, out)
        self.assertRegex(out, r"cut-random-2: parts 3, .*doubled 1; part [01] analyzer v1; files counted 7\+1 = whole")

    def test_a_damaged_part_is_named_and_not_joined(self) -> None:
        status, out = self.cutter("--parts", "2", "--rule", "uneven", "--damage")
        self.assertEqual(status, 2, out)
        self.assertRegex(out, r"cut-uneven-2: FAILED part 0: lexical-\d+\.hyblex is not what was built "
                              r"\(searchd refuses it\); the cut is not joined")
        self.assertNotIn("cut-uneven-2: parts", out)

    def test_a_file_lost_by_the_cut_ends_with_1(self) -> None:
        real = cut_collection.lay_out

        def losing(folder, files, target):
            real(folder, files[1:] if target.name == "part-0" else files, target)

        with mock.patch.object(cut_collection, "lay_out", losing):
            status, out = self.cutter("--parts", "2", "--rule", "uneven")
        self.assertEqual(status, 1, out)
        self.assertRegex(out, r"cut-uneven-2: FILES WRONG \(1\): lost: ")

    def test_one_part_that_does_not_answer_as_the_whole_stops_the_run(self) -> None:
        real = cut_collection.lay_out

        def losing(folder, files, target):
            real(folder, files, target)
            if target.parent.name == "one-part":
                (target / "top.md").write_text("# Top\n\nquillard\n", encoding="utf-8")

        with mock.patch.object(cut_collection, "lay_out", losing):
            status, out = self.cutter("--parts", "2")
        self.assertEqual(status, 1, out)
        self.assertIn("STOP: one part with everything does not answer as the whole does", out)
        self.assertNotIn("cut-random-2", out)

    def test_a_folder_that_answers_nothing_ends_with_2(self) -> None:
        nothing = Path(self.scratch.name) / "nothing.json"
        nothing.write_text(json.dumps(["zzlorp"]), encoding="utf-8")
        status, out = self.cutter(queries=nothing)
        self.assertEqual(status, 2, out)
        self.assertIn("finds nothing", out)

    def test_a_work_folder_that_is_not_empty_is_refused(self) -> None:
        work = Path(tempfile.mkdtemp(dir=self.scratch.name))
        (work / "kept").write_text("x", encoding="utf-8")
        out = io.StringIO()
        status = cut_collection.main(["--searchd", self.binary, "--work", str(work), "--folder", str(self.folder),
                                      "--queries", str(self.queries)], out)
        self.assertEqual((status, (work / "kept").read_text(encoding="utf-8")), (2, "x"))
        self.assertIn("not empty", out.getvalue())


if __name__ == "__main__":
    unittest.main()
