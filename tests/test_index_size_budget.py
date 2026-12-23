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

import importlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
isb = importlib.import_module("index_size_budget")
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


def run_script(*args):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), *map(str, args)], capture_output=True, text=True,
                          timeout=300)


def copy_index(source: Path, target: Path) -> Path:
    target.mkdir(parents=True, exist_ok=True)
    for p in source.iterdir():
        if p.is_file():
            shutil.copy(p, target / p.name)
    return target


def renumber(index: Path, from_generation: int, to_generation: int) -> None:
    """Copy every numbered section file of one generation to another number (a complete generation no MANIFEST names)."""
    for p in list(index.iterdir()):
        for prefix, suffix in (("documents-", ".hybseg"), ("filenames-", ".hybseg"), ("lexical-", ".hyblex"),
                               ("filename-lexical-", ".hyblex"), ("source-", ".hybsrc"), ("state-", ".hybstate"),
                               ("profile-", ".hybprf")):
            if p.name == f"{prefix}{from_generation}{suffix}":
                shutil.copy(p, index / f"{prefix}{to_generation}{suffix}")


def patch(path: Path, offset: int, fmt: str, delta: int) -> None:
    data = bytearray(path.read_bytes())
    (value,) = struct.unpack_from(fmt, data, offset)
    struct.pack_into(fmt, data, offset, value + delta)
    path.write_bytes(bytes(data))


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
        # Generations are said: each file's generation (null for the unnumbered), bytes per generation, the unnumbered
        # bytes, and the generation MANIFEST binds.
        per_generation = {}
        for entry in report["files"]:
            if entry["generation"] is None:
                self.assertNotRegex(entry["file"], r"-\d+\.hyb")
            else:
                per_generation[entry["generation"]] = per_generation.get(entry["generation"], 0) + entry["bytes"]
        self.assertEqual({g["generation"]: g["bytes"] for g in report["generations"]}, per_generation)
        self.assertEqual(sum(per_generation.values()) + report["unnumbered_bytes"], report["total_bytes"])
        self.assertEqual([g["generation"] for g in report["generations"] if g["bound"]], [report["manifest_generation"]])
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


class Refusals(Accounts):
    """Every input the script cannot read is refused in one line that names the file; never accepted, never a traceback."""

    def refused(self, done, name):
        self.assertNotEqual(done.returncode, 0, "accepted")
        self.assertNotIn("Traceback", done.stderr)
        lines = done.stderr.strip().splitlines()
        self.assertEqual(len(lines), 1, done.stderr)
        self.assertIn(name, lines[0])

    def test_an_unknown_magic_in_any_section_is_refused_naming_the_file(self):
        for victim in ("documents-1.hybseg", "filenames-1.hybseg", "lexical-1.hyblex", "filename-lexical-1.hyblex",
                       "source-1.hybsrc", "state-1.hybstate", "MANIFEST"):
            with self.subTest(file=victim), tempfile.TemporaryDirectory() as tmp:
                index = copy_index(FIXTURES / "index-refs-s6t9", Path(tmp) / "i")
                data = bytearray((index / victim).read_bytes())
                data[:8] = b"NOTAMAGI"
                (index / victim).write_bytes(bytes(data))
                self.refused(run_budget(index), victim)

    def test_a_profile_section_with_an_unknown_magic_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            index = copy_index(FIXTURES / "index-refs-s6t9", Path(tmp) / "i")
            (index / "profile-1.hybprf").write_bytes(b"NOTAMAGIC" + bytes(20))
            self.refused(run_budget(index), "profile-1.hybprf")

    def test_the_state_headers_payload_length_must_agree_with_the_file(self):
        for fixture in ("index-refs-s6t9", "index-v3-s6t4"):
            with self.subTest(index=fixture), tempfile.TemporaryDirectory() as tmp:
                index = copy_index(FIXTURES / fixture, Path(tmp) / "i")
                patch(index / "state-1.hybstate", 16, "<Q", 1)
                self.refused(run_budget(index), "state-1.hybstate")

    def test_the_line_maps_are_walked_so_the_boundary_with_the_residual_is_checked(self):
        # HYBSRC02: line-map bytes + 1 with residual bytes - 1 (the sum of the areas still equals the file's size).
        with tempfile.TemporaryDirectory() as tmp:
            index = copy_index(FIXTURES / "index-refs-s6t9", Path(tmp) / "i")
            patch(index / "source-1.hybsrc", 24, "<Q", 1)
            patch(index / "source-1.hybsrc", 32, "<Q", -1)
            self.refused(run_budget(index), "source-1.hybsrc")
        # HYBSRC01: line-map bytes + 1 with text bytes - 1.
        with tempfile.TemporaryDirectory() as tmp:
            index = copy_index(FIXTURES / "index-292cb568", Path(tmp) / "i")
            patch(index / "source-1.hybsrc", 24, "<Q", 1)
            patch(index / "source-1.hybsrc", 32, "<Q", -1)
            self.refused(run_budget(index), "source-1.hybsrc")

    def test_an_empty_directory_no_manifest_and_a_manifest_alone_each_have_a_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "empty"
            empty.mkdir()
            done = run_budget(empty)
            self.refused(done, "empty")
            self.assertIn("no files", done.stderr)
            nomanifest = copy_index(FIXTURES / "index-refs-s6t9", Path(tmp) / "nomanifest")
            (nomanifest / "MANIFEST").unlink()
            done = run_budget(nomanifest)
            self.refused(done, "nomanifest")
            self.assertIn("no MANIFEST", done.stderr)
            alone = Path(tmp) / "alone"
            alone.mkdir()
            shutil.copy(FIXTURES / "index-refs-s6t9" / "MANIFEST", alone / "MANIFEST")
            done = run_budget(alone)
            self.refused(done, "alone")
            self.assertIn("no section files", done.stderr)
            done = run_budget(Path(tmp) / "absent")
            self.refused(done, "absent")

    def test_codec_blocks_on_an_index_with_no_source_section_is_refused(self):
        for fixture in ("import-filename-98c4a2b",):
            with tempfile.TemporaryDirectory() as tmp:
                done = run_script("codec-blocks", FIXTURES / fixture, "--blocks-dir", Path(tmp) / "out")
                self.refused(done, "codec-blocks")
                self.assertIn("no source section", done.stderr)

    def test_duplication_and_candidates_refuse_an_index_that_keeps_text_once_or_has_a_coded_lexical_file(self):
        for fixture, why in (("index-v3-s6t4", "HYBLEX03"), ("index-lex4-s6t8", "text once"),
                             ("index-refs-s6t9", "text once"), ("index-v5-s6t7", "text once")):
            for command in ("duplication", "candidates"):
                with self.subTest(index=fixture, command=command):
                    done = run_script(command, FIXTURES / fixture)
                    self.refused(done, command)
                    self.assertIn(why, done.stderr)
        # HYBLEX04 beside HYBSRC01 (the text kept twice): refused for the lexical file alone.
        with tempfile.TemporaryDirectory() as tmp:
            index = copy_index(FIXTURES / "index-292cb568", Path(tmp) / "i")
            shutil.copy(FIXTURES / "index-lex4-s6t8" / "lexical-1.hyblex", index / "lexical-1.hyblex")
            for command in ("duplication", "candidates"):
                done = run_script(command, index)
                self.refused(done, command)
                self.assertIn("HYBLEX03 or HYBLEX04", done.stderr)
        # An index of HYBLEX02 and HYBSRC01 still runs them.
        for command in ("duplication", "candidates"):
            done = run_script(command, FIXTURES / "index-292cb568")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(json.loads(done.stdout)["generation"], 1)


class OlderRecords(unittest.TestCase):
    """Documents records v1 and v2 are read with the widths of the engine's decoder (12 and 24 bytes)."""

    @staticmethod
    def segment(version, records, dims):
        payload = b"".join(records)
        return b"HYBSEG01" + struct.pack("<HHIIQ", version, 0, 1, dims, len(payload)) + bytes(8) + payload

    def test_a_v1_record_is_id_text_and_vector_lengths_then_their_bytes(self):
        record = struct.pack("<III", 3, 5, 2) + b"abc" + b"hello" + bytes(8)
        data = self.segment(1, [record], 2)
        budget, records = isb.parse_segment(data, "documents-1.hybseg")
        self.assertEqual(budget.parts["header"], 36)
        self.assertEqual(budget.parts["record lengths (id, text, vector: 3 x u32)"], 12)
        self.assertEqual((budget.parts["chunk ids (20 hex)"], budget.parts["chunk text"], budget.parts["vectors"]),
                         (3, 5, 8))
        self.assertEqual(sum(budget.parts.values()), len(data))
        self.assertEqual((records[0]["id"], records[0]["text"], records[0]["path"]), (b"abc", b"hello", b""))

    def test_a_v2_record_adds_a_path_and_two_line_numbers(self):
        record = struct.pack("<IIIIII", 3, 4, 5, 0, 7, 9) + b"abc" + b"a.md" + b"hello"
        data = self.segment(2, [record], 0)
        budget, records = isb.parse_segment(data, "documents-1.hybseg")
        self.assertEqual(budget.parts["record lengths (id, path, text, vector: 4 x u32)"], 16)
        self.assertEqual(budget.parts["record lines (start, end: 2 x u32)"], 8)
        self.assertEqual((budget.parts["paths"], budget.parts["chunk text"]), (4, 5))
        self.assertEqual(sum(budget.parts.values()), len(data))
        self.assertEqual((records[0]["path"], records[0]["start"], records[0]["end"]), (b"a.md", 7, 9))


class Budgets(unittest.TestCase):
    def test_the_budget_class_refuses_parts_that_do_not_sum_to_the_files_size(self):
        b = isb.Budget("x.bin", 10)
        b.add("a", 4)
        b.add("b", 5)
        with self.assertRaises(SystemExit) as caught:
            b.check()
        self.assertIn("x.bin", str(caught.exception))
        b.add("c", 1)
        b.check()


class Generations(Accounts):
    def test_a_complete_generation_no_manifest_names_is_listed_and_marked_not_bound(self):
        for high in (2, 10):
            with self.subTest(newer=high), tempfile.TemporaryDirectory() as tmp:
                index = copy_index(FIXTURES / "index-292cb568", Path(tmp) / "i")
                single = json.loads(run_budget(index).stdout)
                # A different, valid generation under the newer number: the other commands must not decode it.
                other = FIXTURES / "index-98c4a2b"
                for name in ("documents", "lexical", "source"):
                    suffix = {"documents": ".hybseg", "lexical": ".hyblex", "source": ".hybsrc"}[name]
                    shutil.copy(other / f"{name}-1{suffix}", index / f"{name}-{high}{suffix}")
                report, _ = self.assert_every_byte_accounted(index)
                self.assertEqual(report["manifest_generation"], 1)
                by_generation = {g["generation"]: g for g in report["generations"]}
                self.assertEqual(sorted(by_generation), [1, high])
                self.assertTrue(by_generation[1]["bound"])
                self.assertFalse(by_generation[high]["bound"])
                self.assertTrue(by_generation[high]["complete"])
                self.assertEqual(by_generation[1]["bytes"], single["generations"][0]["bytes"])
                loaded = isb.load_index(index)
                self.assertEqual(loaded["generation"], 1)
                self.assertEqual(loaded["documents"][0].name, "documents-1.hybseg")
                self.assertEqual(loaded["source"]["files"][0]["path"],
                                 isb.load_index(FIXTURES / "index-292cb568")["source"]["files"][0]["path"])
                done = run_script("duplication", index)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(json.loads(done.stdout)["generation"], 1)

    def test_a_manifest_that_binds_a_generation_with_no_documents_file_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            index = copy_index(FIXTURES / "index-292cb568", Path(tmp) / "i")
            renumber(index, 1, 2)
            for p in index.iterdir():
                if p.name.endswith("-1.hybseg") or p.name.endswith("-1.hyblex") or p.name.endswith("-1.hybsrc"):
                    p.unlink()
            done = run_budget(index)
            self.assertNotEqual(done.returncode, 0)
            self.assertIn("MANIFEST binds generation 1", done.stderr)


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

    # ---- values, not only sums (R6): counted here, from the files this test writes
    @staticmethod
    def varint_len(value):
        return 1 if value < 0x80 else (value.bit_length() + 6) // 7

    def test_the_parts_hold_the_values_counted_independently(self):
        files = {}
        for i in range(20):
            files[f"d{i % 4}/file-{i:02d}.txt"] = f"alpha{i} beta gamma{i % 3}\nline two of file {i}\n"
        folder, index = self.work / "folder-values", self.work / "index-values"
        write_folder(folder, files)
        self.searchd("index", str(folder), "--out", str(index), "--filename-index")
        # S6-T56 (CAP-28): an update that changes nothing writes nothing, so one file changes first and
        # the update writes generation 2, the one counted below.
        files["d0/file-00.txt"] = "beta alpha0 gamma0\nline two of file 0\n"  # the same words, another order
        write_folder(folder, files)
        update = json.loads(self.searchd("index", str(folder), "--out", str(index), "--filename-index",
                                         "--update").stdout)
        report = json.loads(run_budget(index).stdout)
        by_kind = {kind_of(f["file"]): f for f in report["files"] if f["generation"] == 2}
        bound_documents = by_kind["documents"]
        sizes = {name: len(text.encode("utf-8")) for name, text in files.items()}
        total = sum(sizes.values())
        # Each file is one chunk (its text without the final newline); the residual holds each final newline.
        docs = bound_documents["parts"]
        self.assertEqual(bound_documents["counts"]["records"], 20)
        self.assertEqual(docs["chunk text"], total - 20)
        self.assertEqual(docs["header"], 56)
        paths = sorted(p.encode("utf-8") for p in files)
        suffix_bytes = 0
        previous = b""
        for path in paths:
            shared = 0
            while shared < min(len(previous), len(path), 255) and previous[shared] == path[shared]:
                shared += 1
            suffix_bytes += len(path) - shared
            previous = path
        self.assertEqual(docs["file table: path suffix bytes"], suffix_bytes)
        self.assertEqual(by_kind["filenames"]["parts"]["paths"], sum(len(p) for p in paths))
        source = by_kind["source"]
        self.assertEqual(source["parts"]["file records: sha256 (32 bytes)"], 32 * 20)
        self.assertEqual(source["parts"]["residual: gaps and tails of rebuilt files"], 20)
        self.assertEqual(source["parts"]["residual: files kept whole"], 0)
        self.assertEqual(source["counts"]["lines"], 40)
        self.assertEqual(source["parts"]["line maps (varints)"], 20 * 3)  # lines + 1 varints per file, each one byte
        self.assertEqual(by_kind["state"]["parts"]["file records: referring to a source record (36 bytes)"], 36 * 20)
        self.assertEqual(by_kind["state"]["counts"]["files_referring_to_source"], 20)
        # Lexical: tokens, distinct terms and postings counted from the words written above.
        per_document = []
        for i in range(20):
            per_document.append([f"alpha{i}", "beta", f"gamma{i % 3}", "line", "two", "of", "file", str(i)])
        terms = sorted({t.encode() for words in per_document for t in words})
        postings = sum(len(set(words)) for words in per_document)
        tokens = sum(len(words) for words in per_document)
        lexical = by_kind["lexical"]
        self.assertEqual((lexical["counts"]["terms"], lexical["counts"]["postings"], lexical["counts"]["tokens"]),
                         (len(terms), postings, tokens))
        self.assertEqual((update["terms"], update["postings"]), (len(terms), postings))  # the engine's own report
        suffix = 0
        previous = b""
        for term in terms:
            shared = 0
            while shared < min(len(previous), len(term), 255) and previous[shared] == term[shared]:
                shared += 1
            suffix += len(term) - shared
            previous = term
        self.assertEqual(lexical["parts"]["2 dictionary: suffix bytes"], suffix)
        self.assertEqual(lexical["parts"]["4 positions: first ordinal per posting (varint)"], postings)
        self.assertEqual(lexical["parts"]["5 offsets: token bytes (gap and length nibbles)"], tokens)
        self.assertEqual(lexical["parts"]["1 document lengths (varints)"], 20)

    def test_the_section_path_bytes_of_a_markdown_file_are_its_heading_texts(self):
        text = "# Garden\n\nTomatoes.\n\n## Water\n\nDaily.\n\n### Deep\n\nSoak.\n\n## Soil\n\nCompost.\n"
        folder, index = self.work / "folder-md", self.work / "index-md"
        write_folder(folder, {"garden.md": text})
        self.searchd("index", str(folder), "--out", str(index))
        documents = next(f for f in json.loads(run_budget(index).stdout)["files"] if f["file"] == "documents-1.hybseg")
        paths = ["Garden", "Garden\x1fWater", "Garden\x1fWater\x1fDeep", "Garden\x1fSoil"]
        self.assertEqual(documents["counts"]["records"], 4)
        self.assertEqual(documents["parts"]["section paths (heading texts)"], sum(len(p) for p in paths))
        self.assertEqual(documents["parts"]["record section path length (varint)"], 4)
        chunk_text = documents["parts"]["chunk text"]
        self.assertGreater(chunk_text, 0)
        self.assertLess(chunk_text, len(text.encode()))

    # ---- generations on engine-built indexes
    def test_an_updated_index_has_two_generations_and_the_manifest_binds_the_second(self):
        folder, index = self.work / "folder-gen", self.work / "index-gen"
        write_folder(folder, text_files())
        self.searchd("index", str(folder), "--out", str(index))
        (folder / "src" / "boats.txt").write_bytes(b"changed\n")
        self.searchd("index", str(folder), "--out", str(index), "--update")
        report, _ = self.assert_every_byte_accounted(index)
        self.assertEqual(report["manifest_generation"], 2)
        self.assertEqual([(g["generation"], g["bound"], g["complete"]) for g in report["generations"]],
                         [(1, False, True), (2, True, True)])
        self.assertEqual(isb.load_index(index)["generation"], 2)

    def test_a_newer_complete_generation_without_a_manifest_is_listed_and_not_bound(self):
        folder, index = self.work / "folder-unbound", self.work / "index-unbound"
        write_folder(folder, text_files())
        self.searchd("index", str(folder), "--out", str(index), "--filename-index")
        renumber(index, 1, 2)
        renumber(index, 1, 10)
        report, _ = self.assert_every_byte_accounted(index)
        self.assertEqual(report["manifest_generation"], 1)
        self.assertEqual([(g["generation"], g["bound"], g["complete"]) for g in report["generations"]],
                         [(1, True, True), (2, False, True), (10, False, True)])
        self.assertEqual(isb.load_index(index)["generation"], 1)

    def test_candidates_and_duplication_refuse_what_the_engine_writes_now(self):
        folder, index = self.work / "folder-refuse", self.work / "index-refuse"
        write_folder(folder, text_files())
        self.searchd("index", str(folder), "--out", str(index))
        for command in ("duplication", "candidates"):
            done = run_script(command, index)
            self.assertNotEqual(done.returncode, 0)
            self.assertNotIn("Traceback", done.stderr)
            self.assertIn("stores each file's text once", done.stderr)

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
