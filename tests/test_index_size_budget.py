"""S7-T3a: `scripts/index_size_budget.py budget` accounts for every byte of every file of an index.

Two groups of checks, both on invented content only:

- the committed reference indexes under `tests/fixtures/` (one per format generation the engine has written:
  documents record v3 to v5, `HYBSRC01` and `HYBSRC02`, `HYBLEX01` to `HYBLEX04`, state `HYBSTA02` and `HYBSTA03`,
  catalog record v3 and v6) need no engine; and
- indexes the real `searchd` writes now, from a small generated folder, with and without the file-name index, after a
  full build and after an update (`SEARCHD_BINARY` names an engine; `SEARCH_SIMPLI_NO_ZIG=1` skips these, as it does
  for the repository's other engine tests).

For each index the script's JSON must list exactly the files the directory holds, give each the file's size, split it
into parts that sum to that size (so no byte is left out and none is counted twice), name no part "unknown", and
hold the section's own counts. A file that is damaged (one byte more than its header declares) must make the script
stop, as it did before: `budget` refuses when a file's parts do not sum to its size."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "index_size_budget.py"
FIXTURES = ROOT / "tests" / "fixtures"

REFERENCE_INDEXES = ["index-292cb568", "index-98c4a2b", "index-v3-s6t4", "index-v5-s6t7", "index-lex4-s6t8",
                     "index-refs-s6t9"]

# Parts every index of a kind must hold, by the file's kind (a part's name starts with one of these).
EXPECTED_PARTS = {
    "documents": ["header", "chunk text"],
    "lexical": ["header", "1 document lengths", "2 dictionary", "3 postings"],
    "filename-lexical": ["header", "1 document lengths", "2 dictionary", "3 postings"],
    "filenames": ["header", "paths"],
    "source": ["header"],
    "state": ["header", "payload header"],
}


def kind_of(name: str) -> str:
    for kind in ("filename-lexical", "filenames", "documents", "lexical", "source", "state"):
        if name.startswith(kind + "-"):
            return kind
    return name


def run_budget(index: Path, out=None):
    command = [sys.executable, "-I", str(SCRIPT), "budget", str(index)]
    if out:
        command += ["--out", str(out)]
    return subprocess.run(command, capture_output=True, text=True, timeout=300)


class Accounts(unittest.TestCase):
    """The assertions every index must pass."""

    def assert_every_byte_accounted(self, index: Path):
        done = run_budget(index)
        self.assertEqual(done.returncode, 0, f"{index.name}: {done.stderr.strip()[:300]}")
        report = json.loads(done.stdout)
        on_disk = {p.name: p.stat().st_size for p in index.iterdir() if p.is_file()}
        listed = {f["file"]: f for f in report["files"]}
        self.assertEqual(sorted(listed), sorted(on_disk), "the script skipped a file, or listed one that is not there")
        self.assertEqual(report["total_bytes"], sum(on_disk.values()))
        kinds = set()
        for name, size in on_disk.items():
            entry = listed[name]
            self.assertEqual(entry["bytes"], size, name)
            self.assertEqual(sum(entry["parts"].values()), size, f"{name}: parts do not sum to the file's size")
            for part, nbytes in entry["parts"].items():
                self.assertGreaterEqual(nbytes, 0, f"{name}: {part}")
                self.assertNotIn("unknown", part, f"{name} has a part named unknown")
            kinds.add(kind_of(name))
            for prefix in EXPECTED_PARTS.get(kind_of(name), []):
                if size and name != "WRITER.LOCK":
                    self.assertTrue(any(part.startswith(prefix) for part in entry["parts"]),
                                    f"{name}: no part starts with {prefix!r}: {sorted(entry['parts'])}")
        return report, kinds

    def assert_one_byte_more_is_refused(self, index: Path, name: str):
        copy = Path(tempfile.mkdtemp())
        try:
            for p in index.iterdir():
                if p.is_file():
                    shutil.copy(p, copy / p.name)
            with open(copy / name, "ab") as handle:
                handle.write(b"\x00")
            done = run_budget(copy)
            self.assertNotEqual(done.returncode, 0, f"{name} with one byte more was accepted")
            self.assertIn(name, done.stderr)
        finally:
            shutil.rmtree(copy, ignore_errors=True)


class ReferenceIndexes(Accounts):
    def test_every_committed_reference_index_is_accounted_byte_for_byte(self):
        for name in REFERENCE_INDEXES:
            with self.subTest(index=name):
                self.assert_every_byte_accounted(FIXTURES / name)

    def test_the_import_output_without_a_manifest_section_set_is_accounted(self):
        # import-json's v2.2 output: HYBLEX01 for both lexical sections, record v3.
        with_names = FIXTURES / "import-filename-98c4a2b"
        if (with_names / "MANIFEST").exists():
            self.assert_every_byte_accounted(with_names)

    def test_the_newest_reference_index_reads_by_the_current_layouts(self):
        report, _ = self.assert_every_byte_accounted(FIXTURES / "index-refs-s6t9")
        by_kind = {kind_of(f["file"]): f for f in report["files"]}
        self.assertEqual(by_kind["documents"]["counts"]["record_version"], 5)
        self.assertGreater(by_kind["documents"]["counts"]["records"], 0)
        self.assertEqual(by_kind["filenames"]["counts"]["record_version"], 6)
        self.assertGreater(by_kind["source"]["counts"]["files"], 0)
        self.assertEqual(by_kind["source"]["counts"]["files"], by_kind["state"]["counts"]["files"])
        self.assertGreater(by_kind["lexical"]["counts"]["terms"], 0)

    def test_a_damaged_file_stops_the_script(self):
        for name, victim in (("index-refs-s6t9", "documents-1.hybseg"), ("index-refs-s6t9", "source-1.hybsrc"),
                             ("index-refs-s6t9", "lexical-1.hyblex"), ("index-refs-s6t9", "state-1.hybstate"),
                             ("index-refs-s6t9", "filenames-1.hybseg"), ("index-v3-s6t4", "documents-1.hybseg"),
                             ("index-v3-s6t4", "state-1.hybstate")):
            with self.subTest(index=name, file=victim):
                self.assert_one_byte_more_is_refused(FIXTURES / name, victim)


def text_files() -> dict:
    """An invented folder: Markdown with sections and front matter, a BOM file, CR LF, a lone-CR file, an empty file,
    a blank one, source code, Tamil text, a long file that chunks into several overlapping windows."""
    files = {}
    files["notes/garden.md"] = "---\ntitle: Garden\n---\n# Garden notes\n\nTomatoes need sun.\n\n## Water\n\nWater every morning.\nA second line of advice.\n\n## Soil\n\nCompost helps.\n"
    files["notes/bom.md"] = "﻿# Bom file\n\nalpha beta gamma\n"
    files["notes/empty.md"] = ""
    files["notes/blank.txt"] = "   \n\n"
    files["src/boats.txt"] = "line one about boats\nline two about rivers\nline three\nline four about lakes\nline five\nline six\n"
    files["src/crlf.txt"] = "a\r\nb\r\nc cats\r\nd dogs\r\n"
    files["src/lone-cr.txt"] = "first\rsecond\rthird about owls\r"
    files["src/no-final-newline.txt"] = "one\ntwo\nthree with no newline"
    files["src/code.py"] = "def add(a, b):\n    return a + b\n\n\nclass Box:\n    pass\n"
    files["tamil/ulaga.txt"] = "உலகம் வாழ்க\nநல்ல புத்தகம்\n"
    files["long/river.txt"] = "".join(f"river line {i} carries water past stone number {i * 7} and reeds\n" for i in range(160))
    files["long/same.txt"] = "same\n" * 40
    return files


def write_folder(root: Path, files: dict) -> None:
    for relative, text in files.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))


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


@unittest.skipIf(os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1", "SEARCH_SIMPLI_NO_ZIG=1")
class EngineIndexes(Accounts):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.work = Path(cls.tmp.name)
        cls.binary = build_searchd(cls.work)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def searchd(self, *args):
        env = dict(os.environ)
        env.pop("SEARCH_SIMPLI_LIBRARY_PATH", None)
        done = subprocess.run([str(self.binary), *args], capture_output=True, text=True, timeout=300, env=env)
        self.assertEqual(done.returncode, 0, f"searchd {args[0]}: {done.stderr.strip()[:300]}")
        return done

    def check_channel(self, with_names: bool):
        folder = self.work / ("folder-fn" if with_names else "folder")
        index = self.work / ("index-fn" if with_names else "index")
        write_folder(folder, text_files())
        extra = ["--filename-index"] if with_names else []
        self.searchd("index", str(folder), "--out", str(index), *extra)
        _, kinds = self.assert_every_byte_accounted(index)
        for kind in ("documents", "lexical", "source", "state"):
            self.assertIn(kind, kinds)
        self.assertEqual("filenames" in kinds, with_names)
        self.assertEqual("filename-lexical" in kinds, with_names)

        # An update: one file changed, one added, one removed (a second generation, the first kept beside it).
        (folder / "src" / "boats.txt").write_bytes(b"new text about zebras\nand more about zebras\n")
        (folder / "notes" / "added.md").write_bytes(b"# Added\n\nsomething new here\n")
        (folder / "src" / "code.py").unlink()
        self.searchd("index", str(folder), "--out", str(index), "--update", *extra)
        report, _ = self.assert_every_byte_accounted(index)
        generations = sorted(f["file"] for f in report["files"] if f["file"].startswith("documents-"))
        self.assertEqual(generations, ["documents-1.hybseg", "documents-2.hybseg"])

        # An update that changes nothing still accounts every byte.
        self.searchd("index", str(folder), "--out", str(index), "--update", *extra)
        self.assert_every_byte_accounted(index)
        return index

    def test_a_full_build_and_updates_without_the_file_name_index(self):
        index = self.check_channel(False)
        newest = max(p.name for p in index.iterdir() if p.name.startswith("documents-"))
        self.assert_one_byte_more_is_refused(index, newest)

    def test_a_full_build_and_updates_with_the_file_name_index(self):
        index = self.check_channel(True)
        self.assert_one_byte_more_is_refused(index, "filenames-1.hybseg")
        self.assert_one_byte_more_is_refused(index, "filename-lexical-1.hyblex")

    def test_the_output_file_holds_what_the_script_prints(self):
        folder = self.work / "folder-out"
        index = self.work / "index-out"
        write_folder(folder, text_files())
        self.searchd("index", str(folder), "--out", str(index))
        target = self.work / "budget.json"
        done = run_budget(index, target)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(target.read_text(encoding="utf-8")), json.loads(done.stdout))


if __name__ == "__main__":
    unittest.main()
