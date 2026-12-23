"""S6-T25 (S1, ruling 1): every `searchd` command that takes a folder, an index
directory or a file says, when it cannot open, read, walk or write it, the path
as the caller typed it and a one-line cause, on standard error. Exit codes and
standard output are what they were (exit 1, nothing on stdout); a failure that
has no path reads as before.

Each test runs the real binary from a work folder, so every path is typed
relative to it, and compares stderr with the whole expected line. Finding the
binary is `test_cli_process.py`'s rule: `$SEARCHD_BINARY`, else one Debug
`zig build --prefix <tmp>`; `SEARCH_SIMPLI_NO_ZIG=1` skips."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PathErrorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest(
                "SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI); "
                "run locally with the pinned toolchain"
            )
        cls.scratch = tempfile.TemporaryDirectory()
        override = os.environ.get("SEARCHD_BINARY")
        if override:
            cls.binary = Path(override).resolve()
        else:
            if shutil.which("zig") is None:
                raise AssertionError("zig is not on PATH and SEARCHD_BINARY is not set")
            prefix = Path(cls.scratch.name) / "prefix"
            built = subprocess.run(
                ["zig", "build", "--prefix", str(prefix)],
                cwd=ROOT / "zig", capture_output=True, text=True,
            )
            if built.returncode != 0:
                raise AssertionError("zig build failed:\n" + built.stderr)
            cls.binary = prefix / "bin" / "searchd"
        if not cls.binary.is_file():
            raise AssertionError(f"no searchd binary at {cls.binary}")
        cls.work = Path(cls.scratch.name) / "work"
        cls.work.mkdir()
        (cls.work / "docs").mkdir()
        (cls.work / "docs" / "a.md").write_text("# Kites\n\nA red kite.\n", encoding="utf-8")
        (cls.work / "plain").mkdir()
        (cls.work / "plain" / "note.md").write_text("not an index\n", encoding="utf-8")
        (cls.work / "file.txt").write_text("not a folder\n", encoding="utf-8")
        (cls.work / "changes.json").write_text(json.dumps(
            {"changes": [{"op": "remove", "root_id": "r-legacy", "path": "a.md"}]}), encoding="utf-8")
        (cls.work / "import.json").write_text(json.dumps(
            {"format_version": 1, "generation": 1, "analyzer_id": "ascii-alnum-v1",
             "embedding_model_id": "none", "documents": []}), encoding="utf-8")
        built = cls.run_in_work("index", "docs", "--out", "idx", "--filename-index")
        if built.returncode != 0:
            raise AssertionError("index failed:\n" + built.stderr)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch.cleanup()

    @classmethod
    def run_in_work(cls, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(cls.binary), *args], cwd=cls.work, capture_output=True, text=True,
            stdin=subprocess.DEVNULL, timeout=60,
        )

    def expect(self, args, line: str, status: int = 1) -> None:
        with self.subTest(args=args):
            done = self.run_in_work(*args)
            self.assertEqual(done.returncode, status, done.stderr)
            self.assertEqual(done.stdout, "")
            self.assertEqual(done.stderr, line + "\n")

    def locked(self, name: str, mode: int = 0) -> Path:
        """A new folder under the work folder with `mode`; skips when the mode
        does not stop this user (root)."""
        path = self.work / name
        path.mkdir()
        (path / "inside.md").write_text("kite\n", encoding="utf-8")
        path.chmod(mode)
        self.addCleanup(path.chmod, 0o755)
        if mode == 0:
            try:
                os.listdir(path)
                self.skipTest("cannot make a folder unreadable here (running as root?)")
            except PermissionError:
                pass
        return path

    # -- the index commands: index and index --update --------------------------------

    def test_index_names_the_folder_and_the_out_directory(self) -> None:
        for update in ((), ("--update",)):
            self.expect(("index", "missing", "--out", "o1", *update),
                        "error: FileNotFound: cannot open folder 'missing': no such file or folder")
            self.expect(("index", "file.txt", "--out", "o1", *update),
                        "error: NotDir: cannot open folder 'file.txt': not a folder")
            self.expect(("index", "docs", "--out", "file.txt", *update),
                        "error: NotDir: cannot open or create folder 'file.txt': not a folder")
            self.assertFalse((self.work / "o1").exists())

    def test_index_names_an_unreadable_folder_a_walk_it_cannot_finish_and_an_out_it_cannot_write(self) -> None:
        self.locked("noread")
        deep = self.work / "deep"
        deep.mkdir()
        (deep / "a.md").write_text("kite\n", encoding="utf-8")
        self.locked("deep/locked")
        ro = self.locked("ro", 0o555)
        shutil.copytree(self.work / "idx", self.work / "ro-idx")
        # S6-T56 (CAP-28): an update that changes nothing writes nothing, so it would not meet the
        # read-only folder at all; this folder differs from what `idx` holds, so the update has a write to refuse.
        (self.work / "docs-changed").mkdir()
        (self.work / "docs-changed" / "a.md").write_text("# Kites\n\nA blue kite, not a red one.\n", encoding="utf-8")
        (self.work / "ro-idx").chmod(0o555)
        self.addCleanup((self.work / "ro-idx").chmod, 0o755)
        for update in ((), ("--update",)):
            self.expect(("index", "noread", "--out", "o2", *update),
                        "error: AccessDenied: cannot open folder 'noread': permission denied")
            self.expect(("index", "deep", "--out", "o3", *update),
                        "error: AccessDenied: cannot index folder 'deep' into 'o3': permission denied")
            self.expect(("index", "docs", "--out", "ro/sub", *update),
                        "error: AccessDenied: cannot open or create folder 'ro/sub': permission denied")
            before = sorted(p.name for p in (self.work / "ro-idx").iterdir())
            source = "docs-changed" if update else "docs"
            self.expect(("index", source, "--out", "ro-idx", *update),
                        f"error: AccessDenied: cannot index folder '{source}' into 'ro-idx': permission denied")
            self.assertEqual(sorted(p.name for p in (self.work / "ro-idx").iterdir()), before)
        self.assertEqual(list(ro.iterdir()), [ro / "inside.md"])

    # -- the commands that open an index --------------------------------------------

    def test_every_index_reader_names_a_missing_index_a_folder_that_is_not_one_and_a_file(self) -> None:
        readers = (
            ("query", "{}", "x"), ("query", "{}", "x", "--search-field", "both"), ("evidence", "{}", "x"),
            ("find", "{}", "x"), ("scan", "{}", "x"), ("outline", "{}", "r-legacy", "a.md"),
            ("read-span", "{}", "r-legacy", "a.md", "1", "2"), ("list-files", "{}"), ("roots", "{}"),
            ("serve", "{}"), ("mcp", "{}"),
        )
        for reader in readers:
            def args(path):
                return tuple(part.format(path) for part in reader)
            self.expect(args("missing"), "error: FileNotFound: cannot open index 'missing': no such file or folder")
            self.expect(args("plain"), "error: FileNotFound: cannot open index 'plain': not an index (no MANIFEST in it)")
            self.expect(args("file.txt"), "error: NotDir: cannot open index 'file.txt': not a folder")

    def test_an_index_missing_a_file_its_manifest_names_says_so(self) -> None:
        broken = self.work / "broken"
        shutil.copytree(self.work / "idx", broken)
        next(broken.glob("documents-*.hybseg")).unlink()
        for args in (("query", "broken", "kite"), ("find", "broken", "kite"), ("roots", "broken"), ("serve", "broken")):
            self.expect(args, "error: FileNotFound: cannot open index 'broken': a file its MANIFEST names is missing")

    def test_an_index_it_may_not_read_is_named(self) -> None:
        self.locked("noread-index")
        for args in (("query", "noread-index", "x"), ("list-files", "noread-index"), ("mcp", "noread-index")):
            self.expect(args, "error: AccessDenied: cannot open index 'noread-index': permission denied")

    def test_the_path_is_as_typed_absolute_or_relative_and_a_control_byte_is_shown_as_a_question_mark(self) -> None:
        absolute = str(self.work / "missing")
        self.expect(("query", absolute, "x"), f"error: FileNotFound: cannot open index '{absolute}': no such file or folder")
        self.expect(("query", "./docs/../missing", "x"),
                    "error: FileNotFound: cannot open index './docs/../missing': no such file or folder")
        self.expect(("roots", "two\nlines"), "error: FileNotFound: cannot open index 'two?lines': no such file or folder")

    def run_bytes(self, *args: bytes) -> subprocess.CompletedProcess:
        return subprocess.run([os.fsencode(str(self.binary)), *args], cwd=self.work, capture_output=True,
                              stdin=subprocess.DEVNULL, timeout=60)

    def test_what_a_terminal_could_act_on_or_hide_is_shown_as_a_question_mark(self) -> None:
        """S6-T25 rework 1 (ruling 3): in the new line only, each class of what is
        not safe for a terminal is one `?` (a code point) or one `?` per byte (a
        sequence that is not UTF-8); everything else, an apostrophe and letters
        of any script, is as typed. Exit code and stdout as before."""
        cases = [
            # C0 controls and DEL
            (b"a\x1b[31mb", b"a?[31mb"), (b"bell\x07", b"bell?"), (b"tab\there", b"tab?here"), (b"del\x7f", b"del?"),
            # C1 controls (U+0080, U+009B CSI, U+009F)
            ("c1\u009b31m".encode(), b"c1?31m"), ("c1\u0080\u009f".encode(), b"c1??"),
            # bidirectional and invisible format characters
            ("evil‮txt.md".encode(), b"evil?txt.md"), ("؜​‌‍‎‏".encode(), b"??????"),
            ("  ‪‫‬‭".encode(), b"??????"), ("⁦⁧⁨⁩".encode(), b"????"),
            ("⁠⁣﻿bom".encode(), b"???bom"),
            # not UTF-8: stray bytes, a cut sequence, an overlong form, a surrogate
            (b"\xff\xfe", b"??"), (b"cut\xe0\xae", b"cut??"), (b"over\xc0\xaf", b"over??"), (b"sur\xed\xa0\x80", b"sur???"),
            # kept as typed
            ("it's \"here\"".encode(), "it's \"here\"".encode()), ("தமிழ் 日本 é".encode(), "தமிழ் 日本 é".encode()),
        ]
        for typed, shown in cases:
            with self.subTest(typed=typed):
                done = self.run_bytes(b"query", typed, b"x")
                self.assertEqual((done.returncode, done.stdout), (1, b""))
                self.assertEqual(done.stderr, b"error: FileNotFound: cannot open index '" + shown + b"': no such file or folder\n")
        # The other path lines: a folder, an output folder, a file, the mcp line.
        bidi, esc, c1, bad = "x‮".encode(), b"x\x1b", "x\u009b".encode(), b"x\xff"
        for args, line in (
            ((b"index", bidi, b"--out", b"o"), b"error: FileNotFound: cannot open folder 'x?': no such file or folder\n"),
            ((b"index", b"docs", b"--out", b"file.txt/" + esc), b"error: NotDir: cannot open or create folder 'file.txt/x?': not a folder\n"),
            ((b"apply", b"idx", b"--changes", c1), b"error: FileNotFound: cannot read file 'x?': no such file or folder\n"),
            ((b"import-json", b"i", bad), b"error: FileNotFound: cannot read file 'x?': no such file or folder\n"),
            ((b"mcp", bidi), b"error: FileNotFound: cannot open index 'x?': no such file or folder\n"),
            ((b"search", b"deep-" + c1, b"x"), None),
        ):
            with self.subTest(args=args):
                done = self.run_bytes(*args)
                if line is None:
                    # main's usage line, unchanged (ruling 3): the path as main prints it.
                    self.assertEqual(done.returncode, 2)
                    self.assertEqual(done.stderr, b"searchd: invalid value for search <folder>: 'deep-" + c1 + b"' (no such folder)\n")
                    continue
                self.assertEqual((done.returncode, done.stdout, done.stderr), (1, b"", line))

    # -- the commands that read a folder: search and scan --folder --------------------

    def test_search_and_scan_folder_keep_their_usage_lines_and_name_an_unreadable_folder(self) -> None:
        # The usage errors (exit 2) S6-T2 and S6-T24 gave are unchanged.
        self.expect(("search", "missing", "x"), "searchd: invalid value for search <folder>: 'missing' (no such folder)", 2)
        self.expect(("search", "file.txt", "x"), "searchd: invalid value for search <folder>: 'file.txt' (not a folder)", 2)
        self.expect(("scan", "--folder", "missing", "x"),
                    "searchd: invalid value for scan --folder <folder>: 'missing' (no such folder)", 2)
        self.locked("closed")
        walked = self.work / "walked"
        walked.mkdir()
        (walked / "a.md").write_text("kite\n", encoding="utf-8")
        self.locked("walked/locked")
        self.expect(("search", "closed", "x"), "error: AccessDenied: cannot open folder 'closed': permission denied")
        self.expect(("search", "walked", "kite"), "error: AccessDenied: cannot read folder 'walked': permission denied")
        self.expect(("scan", "--folder", "closed", "x"), "error: AccessDenied: cannot open folder 'closed': permission denied")
        self.expect(("scan", "--folder", "walked", "kite"), "error: AccessDenied: cannot read folder 'walked': permission denied")

    # -- the writers: apply, import-json, init-demo -----------------------------------

    def test_apply_names_its_changes_file_and_its_index(self) -> None:
        self.expect(("apply", "idx", "--changes", "missing.json"),
                    "error: FileNotFound: cannot read file 'missing.json': no such file or folder")
        self.expect(("apply", "idx", "--changes", "docs"), "error: IsDir: cannot read file 'docs': a folder, not a file")
        # A file used as a folder: both kernels answer the stat with ENOTDIR; Zig 0.16 names it NotDir on
        # Linux (statx) and FileNotFound on macOS (fstatat), and each cause is true (S6-T30, ruling 4).
        if sys.platform.startswith("linux"):
            through_a_file = "error: NotDir: cannot read file 'file.txt/x.json': a part of the path is not a folder"
        else:
            through_a_file = "error: FileNotFound: cannot read file 'file.txt/x.json': no such file or folder"
        self.expect(("apply", "idx", "--changes", "file.txt/x.json"), through_a_file)
        self.expect(("apply", "file.txt", "--changes", "changes.json"),
                    "error: NotDir: cannot open or create folder 'file.txt': not a folder")
        shutil.copytree(self.work / "idx", self.work / "ro-apply")
        (self.work / "ro-apply").chmod(0o555)
        self.addCleanup((self.work / "ro-apply").chmod, 0o755)
        if os.access(self.work / "ro-apply", os.W_OK):
            self.skipTest("cannot make a folder read-only here (running as root?)")
        self.expect(("apply", "ro-apply", "--changes", "changes.json"),
                    "error: AccessDenied: cannot apply changes to index 'ro-apply': permission denied")

    def test_import_json_names_its_file_and_its_directory(self) -> None:
        self.expect(("import-json", "i1", "missing.json"),
                    "error: FileNotFound: cannot read file 'missing.json': no such file or folder")
        self.expect(("import-json", "i1", "docs"), "error: IsDir: cannot read file 'docs': a folder, not a file")
        self.assertFalse((self.work / "i1").exists())
        self.expect(("import-json", "file.txt", "import.json"),
                    "error: NotDir: cannot open or create folder 'file.txt': not a folder")
        ro = self.locked("ro-import", 0o555)
        if os.access(ro, os.W_OK):
            self.skipTest("cannot make a folder read-only here (running as root?)")
        self.expect(("import-json", "ro-import/sub", "import.json"),
                    "error: AccessDenied: cannot open or create folder 'ro-import/sub': permission denied")
        self.expect(("import-json", "ro-import", "import.json"),
                    "error: AccessDenied: cannot import into 'ro-import': permission denied")

    def test_init_demo_names_its_directory(self) -> None:
        self.expect(("init-demo", "file.txt"), "error: NotDir: cannot open or create folder 'file.txt': not a folder")
        ro = self.locked("ro-demo", 0o555)
        if os.access(ro, os.W_OK):
            self.skipTest("cannot make a folder read-only here (running as root?)")
        self.expect(("init-demo", "ro-demo/sub"),
                    "error: AccessDenied: cannot open or create folder 'ro-demo/sub': permission denied")
        self.expect(("init-demo", "ro-demo"), "error: AccessDenied: cannot publish into 'ro-demo': permission denied")

    # -- what reads as before ---------------------------------------------------------

    def test_a_failure_that_is_not_a_file_system_error_reads_as_before(self) -> None:
        # A damaged MANIFEST is a format error, not a failure to open or read the
        # path: its error name alone, exit 1, as before.
        damaged = self.work / "damaged"
        shutil.copytree(self.work / "idx", damaged)
        (damaged / "MANIFEST").write_bytes(b"not a manifest")
        done = self.run_in_work("query", "damaged", "x")
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout, "")
        self.assertEqual(done.stderr.splitlines()[0], "error: BadMagic")
        mcp = self.run_in_work("mcp", "damaged")
        self.assertEqual((mcp.returncode, mcp.stdout, mcp.stderr), (1, "", "searchd: cannot open the index at damaged: BadMagic\n"))
        # A refusal with no path, and a usage error, are unchanged.
        empty = self.run_in_work("find", "idx", "")
        self.assertEqual((empty.returncode, empty.stdout, empty.stderr), (1, "", "searchd: SS_ERR_INVALID_ARGUMENT: empty query\n"))
        self.expect(("query", "idx", "x", "--bogus"), "searchd: unknown flag for query: '--bogus' (see searchd --help)", 2)


if __name__ == "__main__":
    unittest.main()
