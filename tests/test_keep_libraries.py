"""S9-T4: scripts/keep_libraries.py, the keeper of the last six macOS libraries.

The tests that need the libraries run where SEARCH_SIMPLI_KEPT_LIBRARIES names
a folder outside the repository (the keeper fills it) on macOS arm64; those
that need the history run where the checkout holds it. Each says why it skips.
"""

import importlib.util
import io
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
_SPEC = importlib.util.spec_from_file_location("keep_libraries", ROOT / "scripts" / "keep_libraries.py")
keeper = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(keeper)


def history_missing():
    try:
        if keeper.git("rev-parse", "--is-shallow-repository").strip() != b"false":
            return "the history is not there: a shallow checkout"
        for entry in keeper.load_list():
            keeper.git("cat-file", "-e", f"{entry['commit']}:{keeper.LIBRARY}")
    except (keeper.Refused, OSError):
        return "the history is not there: git or a listed commit is missing"
    return None


def libraries_missing():
    if not os.environ.get("SEARCH_SIMPLI_KEPT_LIBRARIES"):
        return "needs SEARCH_SIMPLI_KEPT_LIBRARIES, a folder outside the repository"
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        return "the kept libraries are macOS arm64"
    return history_missing()


def snapshot(folder: Path) -> dict:
    """Every file's bytes and modification time."""
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in folder.iterdir() if p.is_file()}


class ListAndCorpusTest(unittest.TestCase):
    def test_the_list_names_the_six_numbers_each_with_its_own_library(self):
        entries = keeper.load_list()
        self.assertEqual([e["package"] for e in entries], list(keeper.NUMBERS))
        for entry in entries:
            self.assertRegex(entry["commit"], r"^[0-9a-f]{40}$")
            self.assertRegex(entry["sha256"], r"^[0-9a-f]{64}$")
            self.assertGreater(entry["bytes"], 0)
            self.assertTrue(re.match(r"^\d+\.\d+\.\d+$", entry["ss_version"]))
        self.assertEqual(len({e["sha256"] for e in entries}), 6)

    def test_the_corpus_is_the_seeds_and_is_not_written_over(self):
        files = keeper.corpus_files()
        self.assertEqual(files, keeper.corpus_files())
        self.assertNotEqual(files, keeper.corpus_files(keeper.SEED + 1))
        # no two names that one file system takes for the same
        names = {"/".join(path.lower().split("/")[:i + 1]) for path in files for i in range(path.count("/") + 1)}
        exact = {"/".join(path.split("/")[:i + 1]) for path in files for i in range(path.count("/") + 1)}
        self.assertEqual(len(names), len(exact))
        with tempfile.TemporaryDirectory() as tmp:
            corpus = Path(tmp) / "corpus"
            keeper.write_corpus(corpus)
            before = {p: p.stat().st_mtime_ns for p in corpus.rglob("*") if p.is_file()}
            self.assertEqual(len(before), len(files))
            keeper.write_corpus(corpus)
            self.assertEqual({p: p.stat().st_mtime_ns for p in corpus.rglob("*") if p.is_file()}, before)
            (corpus / "MEMO").write_bytes(b"changed\n")
            with self.assertRaisesRegex(keeper.Refused, "not this seed's"):
                keeper.write_corpus(corpus)
            self.assertEqual((corpus / "MEMO").read_bytes(), b"changed\n")

    def test_a_file_that_is_not_the_lists_is_refused_before_anything_is_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            keeper.kept_path(folder, keeper.NUMBERS[-1]).write_bytes(b"not a library")
            before = snapshot(folder)
            with self.assertRaisesRegex(keeper.Refused, "is not the list's"):
                keeper.keep(folder)
            self.assertEqual(snapshot(folder), before)


class RefusalTest(unittest.TestCase):
    def main_says(self, folder: Path) -> str:
        """`main --keep-only` on this folder, as on the libraries' platform."""
        said = io.StringIO()
        with mock.patch.object(keeper.platform, "system", return_value="Darwin"), \
                mock.patch.object(keeper.platform, "machine", return_value="arm64"), redirect_stderr(said):
            self.assertEqual(keeper.main([str(folder), "--keep-only"]), 2)
        self.assertEqual(len(said.getvalue().splitlines()), 1, said.getvalue())
        return said.getvalue()

    def test_an_error_of_the_system_is_status_2_and_one_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            keeper.kept_path(folder, keeper.NUMBERS[0]).mkdir()
            self.assertIn("could not run", self.main_says(folder))

    def test_a_folder_in_a_git_working_tree_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True)
            self.assertIn("in a git working tree", self.main_says(Path(tmp) / "not" / "yet"))
            self.assertEqual([p.name for p in Path(tmp).iterdir()], [".git"])

    def test_a_kept_library_that_is_a_link_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "elsewhere").write_bytes(b"not a library")
            keeper.kept_path(folder, keeper.NUMBERS[0]).symlink_to(folder / "elsewhere")
            with self.assertRaisesRegex(keeper.Refused, "is a link"):
                keeper.keep(folder)


class ComparisonTest(unittest.TestCase):
    """`compare` with a stand-in for the libraries' processes: it needs none."""

    ORDERED, REORDERED = '{"first":1,"second":2}', '{"second":2,"first":1}'

    def run_compare(self, folder: Path, odd=None):
        """`odd`: (library, index folder's name) that answers `find` in another order."""
        calls, checked = [], []

        def stand_in(role, library, *rest):
            self.assertEqual(checked, list(keeper.NUMBERS), "a library used before the six were checked")
            if role == "_write":
                index, corpus, variant = rest
                self.assertEqual(Path(corpus), folder / f"corpus-{keeper.SEED}")
                self.assertTrue(index.endswith(f"-{variant}"))
                calls.append((role, library, Path(index).name))
                return json.dumps("written")
            index = Path(rest[0]).name
            calls.append((role, library, index))
            answers = [[f"{kind} x", self.ORDERED] for kind in keeper.KINDS]
            answers[0][0] = "status"  # the one key without a name after it
            answers[0][1] = '{"filename_policy_id":"f"}' if index.endswith("-names") else "{}"
            if (library, index) == odd:
                answers[keeper.KINDS.index("find")][1] = self.REORDERED
            return json.dumps(answers)

        out = io.StringIO()
        with mock.patch.object(keeper, "child", stand_in), \
                mock.patch.object(keeper, "check_file", lambda _, entry: checked.append(entry["package"])):
            status = keeper.compare(folder, out)
        return status, out.getvalue(), calls

    def expected_calls(self, folder: Path) -> list:
        """Each folder written by its own library; each older library asked over
        its own two, today's over every folder."""
        today = str(keeper.ROOT / keeper.LIBRARY)
        digest = keeper.sha256((keeper.ROOT / keeper.LIBRARY).read_bytes())
        entries = keeper.load_list()
        tag = next((e["package"] for e in entries if e["sha256"] == digest), f"today-{digest[:12]}")
        calls = []
        for variant in keeper.VARIANTS:
            own = f"index-{tag}-{variant}"
            calls += [("_write", today, own), ("_ask", today, own)]
            for entry in entries:
                if entry["sha256"] != digest:
                    library = str(keeper.kept_path(folder, entry["package"]))
                    index = f"index-{entry['package']}-{variant}"
                    calls += [("_write", library, index), ("_ask", library, index), ("_ask", today, index)]
        return sorted(calls)

    def test_answers_that_differ_in_order_only_are_named_and_status_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            odd = (str(keeper.ROOT / keeper.LIBRARY), "index-0.13.21-plain")
            status, said, calls = self.run_compare(folder, odd)
            self.assertEqual(status, 1, said)
            self.assertIn("DIFFERENT plain 0.13.21 own / today on 0.13.21's: find x", said)
            self.assertIn("DIFFERENT plain today on 0.13.21's / today on own: find x", said)
            self.assertIn("differing: 2\n", said)
            self.assertEqual(sorted(calls), self.expected_calls(folder))

    def test_equal_answers_are_status_0(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            status, said, calls = self.run_compare(folder)
            self.assertEqual(status, 0, said)
            self.assertIn("differing: 0\n", said)
            self.assertEqual(sorted(calls), self.expected_calls(folder))


@unittest.skipIf(history_missing(), history_missing() or "")
class HistoryTest(unittest.TestCase):
    def test_history_gives_the_lists_commits_and_libraries(self):
        entries = keeper.load_list()
        self.assertEqual(keeper.find_in_history(), {e["package"]: e["commit"] for e in entries})
        for entry in entries:
            data = keeper.library_at(entry["commit"])
            self.assertEqual((len(data), keeper.sha256(data)), (entry["bytes"], entry["sha256"]), entry["package"])


@unittest.skipIf(libraries_missing(), libraries_missing() or "")
class KeptLibrariesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(os.environ["SEARCH_SIMPLI_KEPT_LIBRARIES"]).resolve()
        cls.entries = keeper.keep(cls.folder)

    def test_a_kept_library_that_is_right_is_left_as_it_is(self):
        before = snapshot(self.folder)
        keeper.keep(self.folder)
        self.assertEqual(snapshot(self.folder), before)

    def test_one_changed_byte_is_refused_and_left(self):
        real = snapshot(self.folder)
        with tempfile.TemporaryDirectory() as tmp:
            scratch = Path(tmp)
            for entry in self.entries:
                shutil.copy(keeper.kept_path(self.folder, entry["package"]), keeper.kept_path(scratch, entry["package"]))
            planted = keeper.kept_path(scratch, self.entries[2]["package"])
            data = bytearray(planted.read_bytes())
            data[len(data) // 2] ^= 1
            planted.write_bytes(bytes(data))
            before = snapshot(scratch)
            with self.assertRaisesRegex(keeper.Refused, "0.13.21 is not the list's"):
                keeper.keep(scratch)
            said = io.StringIO()
            with redirect_stderr(said):
                self.assertEqual(keeper.main([str(scratch), "--keep-only"]), 2)
            self.assertIn("refused", said.getvalue())
            self.assertEqual(snapshot(scratch), before)
        self.assertEqual(snapshot(self.folder), real)

    def test_every_library_and_todays_answer_alike(self):
        real, names = snapshot(self.folder), sorted(p.name for p in self.folder.iterdir())
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            # a new folder every run, so that every run shows the libraries writing
            scratch = Path(tmp)
            for entry in self.entries:
                shutil.copy(keeper.kept_path(self.folder, entry["package"]), keeper.kept_path(scratch, entry["package"]))
            status = keeper.compare(scratch, out)
        said = out.getvalue()
        self.assertEqual(status, 0, said[-4000:])
        counts = re.findall(r"(?:its own answers |on its own folder: )(\d+)", said)
        older = sum(e["sha256"] != keeper.sha256((keeper.ROOT / keeper.LIBRARY).read_bytes()) for e in self.entries)
        self.assertEqual(counts, ["319"] * (len(keeper.VARIANTS) * (1 + older)), said[-4000:])
        self.assertIn(f"comparisons: {len(keeper.VARIANTS) * older * 2 * 319}; differing: 0", said)
        self.assertEqual(snapshot(self.folder), real)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), names)


if __name__ == "__main__":
    unittest.main()
