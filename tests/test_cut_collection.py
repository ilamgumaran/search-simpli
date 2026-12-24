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
import re
import shutil
import struct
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


def pages(*files_of_each_page):
    """A stand-in for `list-files`: one call, one page."""
    left = list(files_of_each_page)

    def run(argv, **_):
        files = [{"path": p, "size": 1, "chunks": 1} for p in left.pop(0)]
        page = {"files": files, "next_cursor": "1:1" if left else None}
        return subprocess.CompletedProcess(argv, 0, json.dumps(page).encode(), b"")

    return run


class UnseenFaultTests(unittest.TestCase):
    """Rulings 15 and 16: what no engine is needed for."""

    def test_a_folder_is_the_first_one_however_deep_the_file(self) -> None:
        parts = cut_collection.cut(["a/b/c/x.md", "a/d/y.md", "a/z.md", "b/q.md"], 7, "folder", 1)
        self.assertEqual(parts[:2], [["a/b/c/x.md", "a/d/y.md", "a/z.md"], ["b/q.md"]])

    def test_every_page_of_the_list_is_counted(self) -> None:
        with mock.patch.object(cut_collection.subprocess, "run", pages(["a.md"], ["b.md"])):
            found = cut_collection.listed("searchd", Path("index"))
        self.assertEqual(sorted(key[0] for key in found), ["a.md", "b.md"])

    def test_a_score_one_bit_off_differs(self) -> None:
        above = struct.unpack(">f", struct.pack(">I", struct.unpack(">I", struct.pack(">f", 3.0))[0] + 1))[0]
        self.assertEqual(cut_collection.kind_of([hit("a.md", 3.0)], [hit("a.md", above)]), "scores")

    def test_a_passage_held_twice_is_a_difference_of_files(self) -> None:
        whole = [hit("a.md", 3.0), hit("b.md", 2.0)]
        self.assertEqual(cut_collection.kind_of(whole, [whole[0], whole[0], whole[1]]), "files")

    def test_a_joined_list_longer_than_the_whole_s_is_counted(self) -> None:
        both = [hit("a.md", 3.0), hit("b.md", 2.0)]
        found = cut_collection.count([both[:1], both], [[both, both]])  # the second is as long as the whole's
        self.assertEqual((found["short"], found["long"]), (0, 1))

    def test_a_refused_answer_is_not_taken(self) -> None:
        question = [cut_collection.comparer.Question("q1", "zq", "", "a/")]
        for line in (b'{"result":{"isError":true,"results":[]}}', b'{"error":{"code":-1}}'):
            with mock.patch.object(cut_collection.comparer, "rpc_session", lambda *a, **k: ([line], 0)):
                with self.assertRaisesRegex(cut_collection.comparer.Incomplete, "q1 was refused"):
                    cut_collection.ask("searchd", Path("index"), question)

    def failing(self, problem: Exception) -> tuple[int, str]:
        out = io.StringIO()

        def run(args, out):
            raise problem

        with mock.patch.object(cut_collection, "run", run):
            status = cut_collection.main(["--searchd", "s", "--work", "w", "--queries", "D-J2"], out)
        return status, out.getvalue()

    def test_the_text_of_an_unforeseen_error_is_not_printed(self) -> None:
        status, out = self.failing(RuntimeError("zq-words of a question"))
        self.assertEqual(status, 2)
        self.assertIn("INCOMPLETE: RuntimeError at ", out)
        self.assertNotIn("zq-words", out)

    def test_an_error_of_the_system_names_no_path(self) -> None:
        status, out = self.failing(PermissionError(13, "Permission denied", "zq-name.md"))
        self.assertEqual((status, out), (2, "INCOMPLETE: PermissionError: Permission denied\n"))


FOLDER = {
    "shelf/quill.md": "# Quill\n\nThe quillard ledger lists vorbelin entries.\n",
    "shelf/plan.md": "# Day plan\n\nPlumbex and tarnish are listed twice. The ledger stays open.\n",
    "loft/keep.md": "# Kept\n\nThe tarnoz box and the quillard ledger.\n",
    "loft/open.md": "# Open\n\nPlumbex and vorbelin and nothing else.\n",
    "cellar/rack.md": "# Rack\n\nquillard quillard tarnish plumbex.\n",
    "cellar/old.md": "# Old\n\nThe tarnoz ledger and vorbelot.\n",
    "top.md": "# Top\n\nA ledger of plumbex lies on top.\n",
    "shelf/deep/walk.md": "# Walk\n\nShe walked to the harbour with the lanterns.\n",
}
QUERIES = ["quillard", "ledger", "plumbex tarnish", "tarnoz ledger", "vorbelin", "zzlorp", "walking lantern"]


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
                self.assertRegex(out, rf"cut-{rule}-{n}: parts {n},.*files counted 8\+0 = whole; questions 7; ")
            self.assertRegex(out, rf"cut-{rule}-1: .* differ 0,")
        self.assertRegex(out, r"cut-random-7: .* differ [1-9]")
        self.assertNotIn("quillard", out)

    def test_doubles_an_empty_part_and_another_analyser(self) -> None:
        status, out = self.cutter("--parts", "2", "--rule", "random", "--double", "--empty", "--other-analyser")
        self.assertEqual(status, 0, out)
        self.assertRegex(out, r"cut-random-2: parts 3, .*doubled 1; part [01] analyzer v1; files counted 8\+1 = whole")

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
        self.assertRegex(out, r"cut-uneven-2: FILES WRONG \(1\): ")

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

    def test_a_damaged_part_is_never_asked(self) -> None:
        real, asked = cut_collection.ask, []

        def spy(searchd, index, questions):
            asked.append(index.name)
            return real(searchd, index, questions)

        with mock.patch.object(cut_collection, "ask", spy):
            status, out = self.cutter("--parts", "2", "--rule", "uneven", "--damage")
        self.assertEqual(status, 2, out)
        self.assertEqual(asked, ["index-whole", "index-one-part"])
        self.assertNotIn("INCOMPLETE", out)

    def test_analyzer_v1_is_given_to_one_part_and_to_no_other_index(self) -> None:
        real, given = cut_collection.build, []

        def spy(searchd, folder, index, extra):
            given.append((index.name, extra))
            return real(searchd, folder, index, extra)

        with mock.patch.object(cut_collection, "build", spy):
            status, out = self.cutter("--parts", "2", "--rule", "random", "--other-analyser")
        self.assertEqual(status, 0, out)
        self.assertEqual([name[:6] for name, extra in given if extra], ["index-"])
        self.assertEqual([extra for _, extra in given if extra], [["--analyzer", "v1"]])
        self.assertNotIn(given[[bool(e) for _, e in given].index(True)][0], ("index-whole", "index-one-part"))

    def test_a_list_of_more_than_five_is_asked_whole(self) -> None:
        index = Path(tempfile.mkdtemp(dir=self.scratch.name)) / "index"
        cut_collection.build(self.binary, self.folder, index, [])
        question = [cut_collection.comparer.Question("q1", "ledger plumbex", "", "shelf/")]
        self.assertGreater(len(cut_collection.ask(self.binary, index, question)[0]), 5)

    def test_the_control_row_reads_the_one_part_s_own_index(self) -> None:
        real = cut_collection.ask

        def nothing_from_one_part(searchd, index, questions):
            lists = real(searchd, index, questions)
            return [[] for _ in lists] if index.name == "index-one-part" else lists

        with mock.patch.object(cut_collection, "ask", nothing_from_one_part):
            status, out = self.cutter("--parts", "1", "--rule", "uneven")
        self.assertEqual(status, 0, out)
        self.assertRegex(out, r"one part \(the stand-in's own order\): differ [1-9]")

    def test_a_file_the_whole_does_not_list_is_neither_cut_nor_counted(self) -> None:
        folder = Path(tempfile.mkdtemp(dir=self.scratch.name))
        (folder / "a").mkdir()
        (folder / ".hidden").mkdir()
        (folder / "a" / "kept.md").write_text("# Kept\n\nA quillard.\n", encoding="utf-8")
        (folder / "a" / "also.md").write_text("# Also\n\nA ledger.\n", encoding="utf-8")
        (folder / ".hidden" / "note.md").write_text("# Hidden\n\nA quillard.\n", encoding="utf-8")
        (folder / "a" / "blob.bin").write_bytes(bytes(range(256)) * 4)
        for seed in ("1", "2", "3", "4"):
            out = io.StringIO()
            status = cut_collection.main(
                ["--searchd", self.binary, "--work", tempfile.mkdtemp(dir=self.scratch.name), "--folder", str(folder),
                 "--queries", str(self.queries), "--parts", "2", "--rule", "folder", "--double", "--seed", seed], out)
            listed = int(re.search(r"; files (\d+);", out.getvalue()).group(1))
            self.assertEqual(status, 0, out.getvalue())
            self.assertLess(listed, 4)
            self.assertIn(f"largest {listed}; doubled 1; files counted {listed}+1 = whole", out.getvalue()
                          .replace("parts 2, with files 2, largest", "parts 2, largest"))

    def test_wrongly_counted_names_go_to_a_file_and_not_to_the_output(self) -> None:
        real = cut_collection.lay_out

        def losing(folder, files, target):
            real(folder, files[1:] if target.name == "part-0" else files, target)

        work = Path(tempfile.mkdtemp(dir=self.scratch.name))
        out = io.StringIO()
        with mock.patch.object(cut_collection, "lay_out", losing):
            status = cut_collection.main(["--searchd", self.binary, "--work", str(work), "--folder", str(self.folder),
                                          "--queries", str(self.queries), "--parts", "2", "--rule", "uneven"], out)
        self.assertEqual(status, 1, out.getvalue())
        self.assertNotIn(".md", out.getvalue())
        names_of = (work / "cut-uneven-2-files-wrong.txt").read_text(encoding="utf-8")
        self.assertRegex(names_of, r"^lost: \('[a-z/]+\.md', \d+, \d+\)\n$")

    def test_a_part_with_another_text_under_the_same_path_is_counted_wrong(self) -> None:
        real = cut_collection.lay_out

        def changing(folder, files, target):
            real(folder, files, target)
            if target.name == "part-0":
                (target / files[0]).write_text("# Other\n\nquillard\n", encoding="utf-8")

        with mock.patch.object(cut_collection, "lay_out", changing):
            status, out = self.cutter("--parts", "2", "--rule", "uneven")
        self.assertEqual(status, 1, out)
        self.assertIn("cut-uneven-2: FILES WRONG (2)", out)

    def test_work_inside_the_folder_is_refused_and_nothing_is_made(self) -> None:
        out = io.StringIO()
        for work in (self.folder, self.folder / "shelf" / "zq-work"):
            status = cut_collection.main(["--searchd", self.binary, "--work", str(work), "--folder", str(self.folder),
                                          "--queries", str(self.queries)], out)
            self.assertEqual(status, 2, out.getvalue())
        self.assertIn("INCOMPLETE: --work lies inside --folder", out.getvalue())
        self.assertFalse((self.folder / "shelf" / "zq-work").exists())

    def test_a_control_that_differs_says_stop_even_when_a_door_refused(self) -> None:
        with mock.patch.object(cut_collection.comparer, "compare", lambda *a, **k: (2, 1, {"x": [0, 0, 0, 1, 0]})):
            status, out = self.cutter("--parts", "2")
        self.assertEqual(status, 1, out)
        self.assertIn("STOP: one part with everything does not answer as the whole does", out)

    def test_a_control_that_is_refused_without_a_difference_makes_no_cut(self) -> None:
        with mock.patch.object(cut_collection.comparer, "compare", lambda *a, **k: (2, 0, {"x": [0, 0, 0, 1, 0]})):
            status, out = self.cutter("--parts", "2")
        self.assertEqual(status, 2, out)
        self.assertIn("INCOMPLETE: a door refused an answer of the whole or of one part", out)
        self.assertNotIn("cut-", out)
        self.assertNotIn("STOP", out)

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
