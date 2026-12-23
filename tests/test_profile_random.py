"""S6-T28 rework 2, rulings T1, T4, T6 and T7: the engine's stored profile fields against the Python reference's
over random and hostile files, with a Debug `searchd` (its every-field cross-check on; an abort fails the test).

- Random text from a fixed seed: pieces that the profile's rules read (pipes, separator cells, quotes, delimiters,
  every line break, dates of every shape, numbers and currency, links, headings, marks, several scripts) in
  random order, under random extensions; random tables (comma, tab, semicolon, pipe), some longer than the
  64 KiB head, some with quoted line ends and separator rows.
- The hostile files the verifier found (a pipe table of separator rows only, F1) and more like them: no count
  below zero, `table.rows` over the whole file (T4), the script shares at 101 (T7), a title cut before a mark (T7).
- Random bytes that are not UTF-8: the index must still be made (they are not profiled).

The build is `zig build --prefix <tmp>` (Debug, as `tests/test_folder_surfaces.py`); `SEARCH_SIMPLI_NO_ZIG=1`
(CI) skips. All content is invented."""

import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from search_platform import profile  # noqa: E402

SEED = 20261201
STORED = ("kind", "bytes", "lines", "scripts", "title", "headings", "dates", "numbers", "table")

PIECES = [
    "|", "|", "| ", " |", "---", ":--", "--:", ":-:", " ", " ", "  ", "\t", ",", ";", '"', '""', "\\", "\\|",
    "\n", "\n", "\r\n", "\r", "\x0b", "\x0c", "\x1c", "\x1e", "\u0085", " ", " ",
    "[", "]", "](", ")", "[a](b)", "#", "# ", "## ", "- ", "* ", "1. ", "```", "---\n", "> ",
    "03/04/2026", "13/04/2026", "04/13/26", "2026-11-30", "2026/02/29", "2024/02/29", "4 March 2026",
    "March 4, 2026", "Sept 9, 2025", "12.11.2025", "1-2-2026", "31.12.1999", "12:30", "07:15:59",
    "£", "$", "€", "₹", "USD ", " GBP", "1,234.50", "42", "007", "3.5", "1.2.3",
    "a", "b", "word", "Harbour", "garden", "ledger", "Fern", "தமிழ்", "க",
    "ி", "é", "́", "̂", "日本", "абв", "אב",
    "{", "}", '"k": 1', "[1, 2]", "<", ">", "<html>", "<note>", "</note>", "key = value", "[section]",
    "INFO ", "ERROR ", "2026-01-02 10:00:00 ", "def ", "import ", " ", "　", "​", "#!",
]
EXTENSIONS = [".txt", ".txt", ".md", ".csv", ".tsv", ".psv", ".json", ".log", ".ini", ".py", ".xml", ".html", ""]
CELLS = ["a", "b", "Fern", "42", "1,234.50", "03/04/2026", "2026-11-30", " x ", "---", ":-:", "", '"q"',
         '"a, b"', '"line\nend"', '"crlf\r\nend"', '"say ""hi"""', "தமி", "é", "\\|", "£ 5"]


def random_text(rng: random.Random) -> str:
    return "".join(rng.choice(PIECES) for _ in range(rng.randint(1, 400)))


def random_table(rng: random.Random) -> tuple[str, str]:
    kind = rng.choice(["comma", "tab", "semicolon", "pipe"])
    columns = rng.randint(1, 6)
    rows = rng.choice([2, 3, 5, 40, 200, 4000])
    lines = []
    for r in range(rows):
        cells = [rng.choice(CELLS) for _ in range(columns + (rng.random() < 0.1) - (rng.random() < 0.1))]
        if kind == "pipe":
            cells = [c.replace("\n", " ").replace("\r", " ") for c in cells]
            if r == 1 or rng.random() < 0.05:
                cells = [rng.choice(["---", ":--", "--:", " - "]) for _ in range(columns)]
            line = "|" + "|".join(cells) + "|" if rng.random() < 0.95 else " ".join(cells)
        else:
            line = {"comma": ",", "tab": "\t", "semicolon": ";"}[kind].join(cells)
        lines.append(line)
        if rng.random() < 0.05:
            lines.append(rng.choice(["", "   ", " "]))
    ending = rng.choice(["\n", "\r\n", "\n", ""])
    extension = {"comma": rng.choice([".csv", ".txt"]), "tab": rng.choice([".tsv", ".txt"]),
                 "semicolon": rng.choice([".csv", ".txt"]), "pipe": rng.choice([".psv", ".txt", ".md"])}[kind]
    return "\n".join(lines) + ending, extension


def hostile_files() -> dict[str, bytes]:
    long_pipe = "|name|amount|\n|---|---:|\n" + "".join(f"|item {i}|{i}.50|\n" for i in range(6000))
    long_pipe_seps = "|name|amount|\n|---|---|\n" + "".join(f"|r{i}|{i}|\n|---|---|\n" for i in range(4000))
    quoted = "when,what,note\n" + "".join(f'2026-01-{1 + i % 28:02d},item {i},"two\nlines, {i}"\n' for i in range(3000))
    headed = "when,what,amount\n" + "".join(f"03/{1 + i % 28:02d}/2026,Corner shop,{i % 90}.{i % 100:02d}\n"
                                            for i in range(4000))
    marks = "த" * 119 + "மி" + " end"
    return {
        "sep-only.txt": b"|---|---|\n|---|---|\n",
        "sep-ragged.psv": b"|-|-|\n|-|\n",
        "sep-first.txt": b"|---|---|\n|a|b|\n|c|d|\n",
        "sep-header-sep.md": b"|---|---|\n|---|---|\n|a|b|\n",
        "one-pipe.txt": b"|\n|\n||\n",
        "escaped.psv": b"|a\\|b|\n|---|\n|c\\|",
        "long-pipe.md": long_pipe.encode(),
        "long-pipe-seps.txt": long_pipe_seps.encode(),
        "quoted-long.csv": quoted.encode(),
        "quoted-long-crlf.csv": quoted.replace("\n", "\r\n").encode(),
        "bank-long.csv": headed.encode(),
        "k8-long.csv": ("x\n" + "a,b\n" * 30000).encode(),
        "shares.txt": ("a" * 101 + " " + "க" * 99).encode(),
        "shares3.txt": ("a" * 3 + " " + "க" * 3 + " " + "א" * 2).encode(),
        "title-marks.txt": marks.encode(),
        "heading-marks.md": ("# " + marks + "\n\ntext\n").encode(),
        "brackets.txt": b"[" * 3000,
        "brackets-links.md": b"# t\n" + b"[a](" * 2000 + b"\n[x](y)\n",
        "wide.csv": (",".join("a" for _ in range(2001)) + "\n").encode() * 2,
        "wide-distinct.csv": (",".join(f"h{i}" for i in range(2001)) + "\n" + ",".join("1" for _ in range(2001))
                              + "\n").encode(),
        "dates.txt": b"".join(b"%02d/%02d/2026\n" % (1 + i % 12, 1 + i % 28) for i in range(5000)),
        "dates-mixed.txt": b"".join(b"2026-%02d-%02d 03.04.2026 1-2-2026 04/05/26\n" % (1 + i % 12, 1 + i % 28)
                                    for i in range(3000)),
        "empty.txt": b"",
        "bom.txt": b"\xef\xbb\xbf",
        "bom-bom.md": b"\xef\xbb\xbf\xef\xbb\xbf# Title\n",
    }


def corpus() -> dict[str, bytes]:
    rng = random.Random(SEED)
    files = hostile_files()
    for k in range(160):
        files[f"r{k:03d}{rng.choice(EXTENSIONS)}"] = random_text(rng).encode()
    for k in range(60):
        text, extension = random_table(rng)
        files[f"t{k:03d}{extension}"] = text.encode()
    for k in range(10):
        files[f"x{k:03d}.txt"] = bytes(rng.randrange(1, 256) for _ in range(rng.randint(1, 3000)))
    return files


def build_searchd(scratch: Path) -> Path:
    override = os.environ.get("SEARCHD_BINARY")
    if override:
        return Path(override)
    if shutil.which("zig") is None:
        raise AssertionError("zig is not on PATH and SEARCHD_BINARY is not set")
    prefix = scratch / "prefix"
    built = subprocess.run(["zig", "build", "--prefix", str(prefix)], cwd=ROOT / "zig", capture_output=True, text=True)
    if built.returncode != 0:
        raise AssertionError("zig build failed:\n" + built.stderr)
    return prefix / "bin" / "searchd"


class RandomProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest("SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
        cls.scratch_dir = tempfile.TemporaryDirectory()
        cls.scratch = Path(cls.scratch_dir.name)
        cls.binary = build_searchd(cls.scratch)
        cls.files = corpus()
        folder = cls.scratch / "folder"
        folder.mkdir()
        for name, data in cls.files.items():
            (folder / name).write_bytes(data)
        cls.index = cls.scratch / "index"
        made = cls.run_searchd("index", str(folder), "--out", str(cls.index))
        if made.returncode != 0:
            raise AssertionError(f"index exit {made.returncode}:\n{made.stderr[-4000:]}")
        listed = json.loads(cls.run_searchd("list-files", str(cls.index), "--page-size", "1000", "--json").stdout)["files"]
        cls.root_id = listed[0]["root_id"]
        # The walk leaves out a file it reads as binary (control characters); such a file is not indexed at all.
        cls.indexed = {item["path"] for item in listed}
        process = subprocess.Popen([str(cls.binary), "serve", str(cls.index)], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        cls.records = {}
        try:
            for k, name in enumerate(sorted(cls.files)):
                request = {"jsonrpc": "2.0", "id": k + 1, "method": "profile",
                           "params": {"root_id": cls.root_id, "path": name}}
                process.stdin.write(json.dumps(request) + "\n")
                process.stdin.flush()
                cls.records[name] = json.loads(process.stdout.readline())
        finally:
            process.stdin.close()
            process.wait(timeout=60)
            process.stdout.close()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch_dir.cleanup()

    @classmethod
    def run_searchd(cls, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(cls.binary), *args], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              timeout=600)

    def test_every_utf8_file_gives_the_reference_fields(self):
        compared = 0
        for name, data in sorted(self.files.items()):
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                continue
            with self.subTest(file=name):
                answer = self.records[name]
                if name not in self.indexed:
                    self.assertEqual(answer["error"]["message"], f"not indexed or not retained: {name}")
                    continue
                self.assertIn("result", answer, answer)
                stored = answer["result"]["profile"]
                self.assertEqual({k: stored[k] for k in STORED}, profile.fields(name, data))
                compared += 1
        self.assertGreater(compared, 200)

    def test_no_count_is_below_zero(self):
        for name, answer in self.records.items():
            stored = (answer.get("result") or {}).get("profile")
            if not stored or not stored["table"]:
                continue
            with self.subTest(file=name):
                self.assertGreaterEqual(stored["table"]["rows"], 0)
                self.assertLess(stored["table"]["rows"], 1 << 53)

    def test_the_hostile_cases_named_in_the_rulings(self):
        def table(name):
            return self.records[name]["result"]["profile"]["table"]

        # T1: a pipe table of separator rows only has no header and no rows.
        self.assertEqual(table("sep-only.txt"), {"delimiter": "pipe", "columns": 2, "rows": 0, "header": False})
        # T4: rows over the whole file, the header and the separators not counted.
        self.assertEqual(table("long-pipe.md")["rows"], 6000)
        self.assertEqual(table("long-pipe-seps.txt")["rows"], 4000)
        self.assertEqual(table("quoted-long.csv")["rows"], 3000)
        self.assertEqual(table("quoted-long-crlf.csv")["rows"], 3000)
        self.assertEqual(table("bank-long.csv"), {"delimiter": "comma", "columns": 3, "rows": 4000, "header": True})
        # T7: the shares never sum above 100; the title keeps a letter with its marks.
        shares = self.records["shares.txt"]["result"]["profile"]["scripts"]
        self.assertEqual([s["percent"] for s in shares], [51, 49])
        self.assertLessEqual(sum(s["percent"] for s in self.records["shares3.txt"]["result"]["profile"]["scripts"]), 100)
        self.assertEqual(self.records["title-marks.txt"]["result"]["profile"]["title"], "த" * 119)
        self.assertEqual(self.records["heading-marks.md"]["result"]["profile"]["title"], "த" * 119)

    def test_the_writers_own_section_is_never_unusable(self):
        # Rework 3, ruling V4 (F17): the section the writer made is read whole without the warning, for every file
        # and for the folder.
        for name, answer in self.records.items():
            warnings = (answer.get("result") or {}).get("warnings", [])
            with self.subTest(file=name):
                self.assertNotIn("profile_section_unusable", [w["code"] for w in warnings])
        folder = self.run_searchd("folder-profile", str(self.index), "--json")
        self.assertEqual(folder.returncode, 0, folder.stderr)
        self.assertNotIn("profile_section_unusable", [w["code"] for w in json.loads(folder.stdout)["warnings"]])

    def test_bytes_that_are_not_utf8_are_not_profiled(self):
        for name, data in self.files.items():
            try:
                data.decode("utf-8")
                continue
            except UnicodeDecodeError:
                pass
            with self.subTest(file=name):
                answer = self.records[name]
                self.assertTrue("error" in answer or answer["result"]["profile"] is None, answer)


if __name__ == "__main__":
    unittest.main()
