"""S9-T4: scripts/keep_libraries.py, the keeper of the last six macOS libraries.

The tests that need the libraries run where SEARCH_SIMPLI_KEPT_LIBRARIES names
a folder outside the repository (the keeper fills it) on macOS arm64; those
that need the history run where the checkout holds it. Each says why it skips.
"""

import importlib.util
import io
import os
import platform
import re
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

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
        out = io.StringIO()
        status = keeper.compare(self.folder, out)
        self.assertEqual(status, 0, out.getvalue()[-4000:])
        self.assertRegex(out.getvalue(), r"comparisons: [1-9]\d*; differing: 0")


if __name__ == "__main__":
    unittest.main()
