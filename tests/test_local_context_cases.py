"""S7-T1: the local-context judged set: its folder, its cases and their freeze.

The folder is written once per module into a temporary directory (never inside
the repository) and removed in module clean-up, which first restores the
permissions of the two files made unreadable. Everything here is checked, not
asserted: every committed range is read back from the written folder with a line
splitter written in this file; the sentinels of the two large files are found by
byte offset on disk; the Tamil names are checked against the generator's own
strings (the file system may hand a name back in another normalization form, so
names read from disk are compared after normalizing both sides). The module
runs no engine. All content is invented."""

from __future__ import annotations

import calendar
import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import gen_local_context_corpus as gen  # noqa: E402
import local_context_cases as cases_mod  # noqa: E402
from src.search_platform import profile as profile_mod  # noqa: E402
from src.search_platform.core import tokenize  # noqa: E402

CASES_JSON = ROOT / "fixtures" / "local-context" / "cases.json"
DIGESTS_JSON = ROOT / "fixtures" / "local-context" / "case-digests.json"

# The folder of seed 4417: every path, its bytes (a large file: its size and sha256) and its planned time.
PINNED_FOLDER_SHA256 = "cf8f7c05d0c5367c33e4a59b06f5bde87bfe5c0776e2ff978edd2219d57015ca"

CASE_KEYS = ["id", "family", "subtype", "split", "question", "request", "parts", "navigation", "must_not_cite",
             "coverage", "negative"]
TOP_KEYS = ["schema", "version", "pack", "folder", "conventions", "families", "checks", "cases"]
EXPECTED_COUNTS = {"one-file": 6, "path-prefix": 6, "kind": 5, "time-range": 5, "name-vs-body": 6, "literal": 5,
                   "multi-source": 6, "incomplete": 5, "negative": 5, "large-file": 4, "two-scripts": 5}
EXPECTED_SUBTYPE_COUNTS = {
    ("one-file", "plain"): 5, ("one-file", "heading"): 1, ("path-prefix", "club"): 2, ("path-prefix", "home"): 3,
    ("path-prefix", "boundary"): 1, ("kind", "kind"): 5, ("time-range", "with-no-time"): 4, ("time-range", "without"): 1,
    ("name-vs-body", "silent"): 3, ("name-vs-body", "opposite"): 3, ("literal", "scan"): 3, ("literal", "search"): 2,
    ("multi-source", "within"): 3, ("multi-source", "across"): 3, ("incomplete", "unreadable"): 2,
    ("incomplete", "too_large"): 2, ("incomplete", "not_text"): 1, ("negative", "absent"): 2,
    ("negative", "near-miss"): 2, ("negative", "unscoped"): 1, ("large-file", "over-cap"): 3,
    ("large-file", "under-cap"): 1, ("two-scripts", "tamil-query"): 2, ("two-scripts", "latin-query"): 1,
    ("two-scripts", "tamil-passage"): 2,
}
EXPECTED_SUBTYPES = {}
for (_family_name, _sub), _n in EXPECTED_SUBTYPE_COUNTS.items():
    EXPECTED_SUBTYPES.setdefault(_family_name, []).append(_sub)
TAMIL = re.compile("[஀-௿]")
DECOMPOSABLE_SIGNS = ("ொ", "ோ", "ௌ")  # U+0BCA, U+0BCB, U+0BCC

TMP = None
FOLDER = None
WRITTEN = None


def _cleanup() -> None:
    if TMP:
        if FOLDER is not None:
            gen.restore_permissions(FOLDER)
        shutil.rmtree(TMP, ignore_errors=True)


def setUpModule() -> None:
    global TMP, FOLDER, WRITTEN
    unittest.addModuleCleanup(_cleanup)
    TMP = tempfile.mkdtemp(prefix="local-context-")
    FOLDER = Path(TMP) / "folder"
    WRITTEN = gen.write_corpus(FOLDER)


def tearDownModule() -> None:
    _cleanup()  # also registered as a module clean-up, which Python 3.9 runs only when this function exists


@contextlib.contextmanager
def permissions_restored():
    """The folder readable (the two files too) inside the block, unreadable again after it."""
    gen.restore_permissions(FOLDER)
    try:
        yield
    finally:
        gen.make_unreadable(FOLDER, WRITTEN.plan)


def own_lines(data: bytes) -> list:
    """1-based lines, split here independently of the script."""
    text = data.decode("utf-8", "replace")
    lines = re.split(r"\r?\n", text)
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def disk_bytes(path: str) -> bytes:
    with permissions_restored():
        return (FOLDER / path).read_bytes()


def fold(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def collisions(paths) -> list:
    """Groups of paths (or of path parts) that a case- or normalization-insensitive file system treats as one."""
    seen = {}
    for p in paths:
        seen.setdefault(unicodedata.normalize("NFC", unicodedata.normalize("NFD", p).casefold()), []).append(p)
    return [group for group in seen.values() if len(group) > 1]


def scan_large(path: str) -> dict:
    """One pass over a large file on disk: its size, its line count, and for each sentinel word where it is."""
    words = {w: gen.SENTINELS[path][w].split(": ")[0].split(" ")[-1] for w in gen.SENTINELS[path]}
    marks = {w: [] for w in words}
    offset = 0
    n = 0
    with open(str(FOLDER / path), "rb") as handle:
        for raw in handle:
            n += 1
            for which, word in words.items():
                if word.encode("ascii") in raw:
                    marks[which].append({"line": n, "start": offset, "end": offset + len(raw), "text": raw})
            offset += len(raw)
    return {"size": offset, "lines": n, "marks": marks, "words": words, "last_ends_with_newline": raw.endswith(b"\n")}


_SCANS = {}


def large_scan(path: str) -> dict:
    if path not in _SCANS:
        _SCANS[path] = scan_large(path)
    return _SCANS[path]


PHONE_RUN = re.compile(rb"(?<![\w.:/@-])(?:\+|\()?\d[\d ()-]{7,}\d(?![\w.@-])")
URL = re.compile(rb"https?://([^/\s\"'<>)]+)")
MAIL = re.compile(rb"@([A-Za-z0-9.-]+)")
# a host name written without a scheme: anything dotted that ends in a real top-level domain
BARE_HOST = re.compile(rb"\b[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.(?:com|net|org|uk|co|io|info|biz|edu|gov|app|dev|me|ac|eu|de|fr|us)\b",
                       re.I)
HOST_LINE = re.compile(rb"^\s*host:\s*(\S+)", re.M)


def phone_problems(label: str, data: bytes, seen: dict) -> list:
    """Every run shaped like a phone number (with or without +44, spaces or hyphens): it must be 01632 960xxx."""
    out = []
    for m in PHONE_RUN.finditer(data):
        digits = re.sub(rb"\D", b"", m.group(0))
        shaped = (digits.startswith(b"0") and len(digits) in (10, 11)) or (
            digits.startswith(b"44") and len(digits) in (11, 12))
        if not shaped:
            continue
        seen["phone"] += 1
        national = digits if digits.startswith(b"0") else b"0" + digits[2:]
        if not re.fullmatch(rb"01632960\d{3}", national):
            out.append("%s: phone %r" % (label, m.group(0)))
    return out


def address_problems(label: str, data: bytes, seen: dict) -> list:
    """Every phone number outside 01632 960xxx, every web, mail or bare host address not ending in .invalid."""
    out = phone_problems(label, data, seen)
    for m in URL.finditer(data):
        seen["url"] += 1
        if not m.group(1).split(b":")[0].endswith(b".invalid"):
            out.append("%s: address %r" % (label, m.group(0)))
    for m in MAIL.finditer(data):
        seen["mail"] += 1
        if not m.group(1).endswith(b".invalid"):
            out.append("%s: mail %r" % (label, m.group(0)))
    for m in BARE_HOST.finditer(data):
        seen["host"] += 1
        out.append("%s: host name %r" % (label, m.group(0)))
    for m in HOST_LINE.finditer(data):
        seen["host"] += 1
        if not m.group(1).endswith(b".invalid"):
            out.append("%s: host %r" % (label, m.group(1)))
    if b"www." in data:
        out.append("%s: www" % label)
    return out


_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"]
DATE_FORMS_LISTED = ("D Month YYYY", "D Mon YYYY", "YYYY-MM-DD")


def text_dates(text: str) -> list:
    """The full dates written in a text, as seconds since the epoch at 00:00 UTC, in the three forms the generator
    writes: 3 March 2026, 03 Mar 2026, 2026-03-03. Dates with no year ("1 March") and month-and-year ("March
    2027") are not dates of the kind the rule looks for."""
    out = []
    for m in re.finditer(r"\b(\d{1,2}) ([A-Z][a-z]+) (\d{4})\b", text):
        day, name, year = int(m.group(1)), m.group(2), int(m.group(3))
        for i, full in enumerate(_MONTHS, 1):
            if name == full or (len(name) == 3 and full.startswith(name)):
                out.append((m.start(), calendar.timegm((year, i, day, 0, 0, 0))))
    for m in re.finditer(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)", text):
        out.append((m.start(), calendar.timegm((int(m.group(1)), int(m.group(2)), int(m.group(3)), 0, 0, 0))))
    return [t for _pos, t in sorted(out)]


def edit_distance(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        new = [i]
        for j, cb in enumerate(b, 1):
            new.append(min(row[j] + 1, new[j - 1] + 1, row[j - 1] + (ca != cb)))
        row = new
    return row[-1]


def disk_lines(path: str):
    """The lines of a file on disk, streamed (a large file is never held), split here at \\n with a trailing \\r dropped."""
    with open(str(FOLDER / path), "rb") as handle:
        for raw in handle:
            text = raw.decode("utf-8", "replace")
            if text.endswith("\n"):
                text = text[:-1]
            if text.endswith("\r"):
                text = text[:-1]
            yield text


_TOKENS = {}
_TEXTS = {}


def small_text(path: str) -> str:
    """A small file's text, from the plan (equal to the disk, as another test shows); the not-text file decodes with
    replacement characters."""
    if path not in _TEXTS:
        _TEXTS[path] = WRITTEN.plan.files[path].decode("utf-8", "replace")
    return _TEXTS[path]


def small_paths() -> list:
    return [p for p in WRITTEN.plan.files if p != gen.BIN_PATH]


def tokens_of(path: str) -> set:
    if path not in _TOKENS:
        _TOKENS[path] = set(tokenize(small_text(path)))
    return _TOKENS[path]


def holders(query: str, paths=None) -> list:
    """The small files whose analyzer tokens hold every token of the query."""
    want = set(tokenize(query))
    return sorted(p for p in (paths if paths is not None else small_paths()) if want <= tokens_of(p))


def stream_raw_hits(path: str, needles) -> set:
    """Which of the (lower-case) byte strings occur in the large file at `path`, in one pass over the disk."""
    found = set()
    with open(str(FOLDER / path), "rb") as handle:
        for raw in handle:
            low = raw.lower()
            for needle in needles:
                if needle in low:
                    found.add(needle)
    return found


_LINE_COUNTS = {}


def raw_line_hits(literal: str) -> list:
    """Every (path, line number) whose text holds the literal, case-folded, over the whole folder (the large
    files streamed, the not-text file not looked at)."""
    needle = fold(literal)
    out = []
    for path in small_paths():
        for n, line in enumerate(small_text(path).split("\n"), 1):
            if needle in fold(line):
                out.append((path, n))
    for path in gen.LARGE:
        with open(str(FOLDER / path), "rb") as handle:
            for n, raw in enumerate(handle, 1):
                if needle.encode("utf-8") in raw.lower():
                    out.append((path, n))
    return out


def load():
    return json.loads(CASES_JSON.read_text(encoding="utf-8"))


class FolderTests(unittest.TestCase):
    def test_the_folder_is_the_same_in_two_processes_and_the_pinned_one(self):
        outs = []
        for hash_seed in ("1", "2"):
            env = dict(os.environ, PYTHONHASHSEED=hash_seed, PYTHONDONTWRITEBYTECODE="1")
            run = subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_local_context_corpus.py"), "--digest"],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, cwd=str(ROOT), timeout=120)
            self.assertEqual(run.returncode, 0, run.stderr)
            outs.append(run.stdout.decode("utf-8").strip())
        self.assertEqual(outs[0], outs[1])
        self.assertIn("folder_sha256=" + PINNED_FOLDER_SHA256, outs[0])
        plan = gen.build_plan()
        self.assertEqual(gen.corpus_digest(plan), PINNED_FOLDER_SHA256)
        self.assertEqual(load()["folder"]["folder_sha256"], PINNED_FOLDER_SHA256)

    def test_the_digest_covers_names_bytes_and_times(self):
        plan = gen.build_plan()
        base = gen.corpus_digest(plan)
        path = sorted(plan.files)[10]
        changed_bytes = plan._replace(files=dict(plan.files, **{path: plan.files[path] + b"x"}))
        self.assertNotEqual(gen.corpus_digest(changed_bytes), base)
        other_time = dict(plan.mtimes)
        other_time[path] = (other_time[path] or 0) + 1
        self.assertNotEqual(gen.corpus_digest(plan._replace(mtimes=other_time)), base)
        renamed = dict(plan.files)
        renamed[path + "x"] = renamed.pop(path)
        times = dict(plan.mtimes)
        times[path + "x"] = times.pop(path)
        self.assertNotEqual(gen.corpus_digest(plan._replace(files=renamed, mtimes=times)), base)

    def test_what_is_on_disk_is_the_plan(self):
        plan = WRITTEN.plan
        with permissions_restored():
            on_disk = {}
            for root, _dirs, names in os.walk(str(FOLDER)):
                for name in names:
                    full = Path(root) / name
                    on_disk[unicodedata.normalize("NFC", str(full.relative_to(FOLDER)))] = full
            self.assertEqual(set(on_disk), {unicodedata.normalize("NFC", p) for p in plan.mtimes})
            for path, data in plan.files.items():
                full = on_disk[unicodedata.normalize("NFC", path)]
                self.assertEqual(full.read_bytes(), data, path)
            for path, size in plan.large.items():
                full = on_disk[unicodedata.normalize("NFC", path)]
                self.assertEqual(full.stat().st_size, size, path)
                h = hashlib.sha256()
                with open(str(full), "rb") as handle:
                    for block in iter(lambda: handle.read(1 << 20), b""):
                        h.update(block)
                self.assertEqual(h.hexdigest(), gen.large_sha256(path), path)
            for path, stamp in plan.mtimes.items():
                want = plan.no_time_on_disk if stamp is None else stamp
                self.assertEqual(int(on_disk[unicodedata.normalize("NFC", path)].stat().st_mtime), want, path)

    def test_the_shapes_the_ruling_names(self):
        plan = gen.build_plan()
        paths = list(plan.mtimes)
        self.assertTrue(130 <= len(paths) <= 260, len(paths))
        self.assertLess(sum(len(v) for v in plan.files.values()), 400000)
        self.assertEqual({p.split("/")[0] for p in paths}, {"club", "home"})
        self.assertGreaterEqual(max(p.count("/") for p in paths), 3, "folders at least three deep")
        names = [p.rsplit("/", 1)[-1] for p in paths]
        for ext in (".md", ".txt", ".log", ".csv", ".tsv", ".json", ".yaml"):
            self.assertTrue(any(n.endswith(ext) for n in names), ext)
        self.assertTrue(any("." not in n for n in names), "a file with no extension")
        self.assertEqual(sum(1 for t in plan.mtimes.values() if t is None), 5)
        for path, stamp in plan.mtimes.items():
            if stamp is not None:
                self.assertTrue(1735689600 <= stamp < 1798761600, path)  # 2025-01-01 to 2026-12-31
        for path in plan.files:
            if path not in (gen.BIN_PATH, gen.SURVEY_PATH):
                data = plan.files[path].decode("utf-8")
                form = "NFD" if path in gen.RAW_TEXT else "NFC"
                self.assertEqual(data, unicodedata.normalize(form, data), path)

    def test_two_files_are_unreadable_and_the_folder_can_be_cleaned(self):
        self.assertEqual(sorted(WRITTEN.unreadable), sorted(gen.UNREADABLE))
        self.assertEqual(len(WRITTEN.unreadable), 2)
        for path in WRITTEN.unreadable:
            self.assertEqual((FOLDER / path).stat().st_mode & 0o777, 0, path)
            if os.geteuid() != 0:
                with self.assertRaises(PermissionError):
                    (FOLDER / path).read_bytes()
        with permissions_restored():
            for path in WRITTEN.unreadable:
                self.assertTrue((FOLDER / path).read_bytes())
        self.assertEqual((FOLDER / WRITTEN.unreadable[0]).stat().st_mode & 0o777, 0)

    def test_restore_permissions_makes_a_locked_folder_removable(self):
        with tempfile.TemporaryDirectory() as tmp:
            locked = Path(tmp) / "a" / "b"
            locked.mkdir(parents=True)
            (locked / "f.txt").write_text("x")
            os.chmod(str(locked / "f.txt"), 0)
            os.chmod(str(locked), 0o500)
            gen.restore_permissions(Path(tmp) / "a")
            self.assertEqual((locked / "f.txt").read_text(), "x")

    def test_write_corpus_refuses_a_full_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "x").write_text("x")
            with self.assertRaises(SystemExit):
                gen.write_corpus(Path(tmp))

    def test_the_not_text_files(self):
        data = disk_bytes(gen.BIN_PATH)
        self.assertEqual(len(data), 2048)
        self.assertIn(b"\x00", data)
        self.assertEqual(gen.BIN_PATH, "club/photos/slipway.bin")
        self.assertNotIn(b"slipway-gate-code", data.lower())
        survey = disk_bytes(gen.SURVEY_PATH)
        self.assertEqual(gen.SURVEY_PATH, "club/slipway/slipway-survey.txt")
        self.assertIn(b"\x00", survey)
        with self.assertRaises(UnicodeDecodeError):
            survey.decode("utf-8")
        self.assertIn(b"\nslipway-gate-code 5521 noted by the surveyor\n", survey)
        self.assertEqual(gen.NOT_TEXT, (gen.SURVEY_PATH,))

    def test_the_large_files_have_their_exact_sizes_and_sentinels_by_byte_offset(self):
        cap = 10 * 1024 * 1024
        for path, want, edge in ((gen.LARGE_BOOKING, 11 * 1024 * 1024, False), (gen.LARGE_SENSOR, 3 * 1024 * 1024, True)):
            scan = large_scan(path)
            self.assertEqual(scan["size"], want, path)
            self.assertEqual((want > cap), path == gen.LARGE_BOOKING)
            self.assertTrue(scan["last_ends_with_newline"], path)
            marks = scan["marks"]
            for which, found in marks.items():
                self.assertEqual(len(found), 1, "%s %s occurs %d times" % (path, which, len(found)))
            self.assertEqual(set(marks), {"first", "mid", "last"} | ({"edge"} if edge else {"q1", "q3"}))
            self.assertEqual((marks["first"][0]["line"], marks["first"][0]["start"]), (1, 0))
            self.assertEqual((marks["last"][0]["line"], marks["last"][0]["end"]), (scan["lines"], want))
            mid = marks["mid"][0]
            self.assertTrue(mid["start"] <= want // 2 < mid["end"], (path, mid["start"], mid["end"]))
            if not edge:
                for which, offset in (("q1", want // 4), ("q3", 3 * want // 4)):
                    mark = marks[which][0]
                    self.assertTrue(mark["start"] <= offset < mark["end"], (path, which))
            if edge:
                seam = marks["edge"][0]
                self.assertTrue(seam["start"] < gen.EDGE_OFFSET < seam["end"] - 1, (seam["start"], seam["end"]))
                self.assertNotEqual(seam["line"], mid["line"])

    def test_a_sentinel_occurs_nowhere_else(self):
        words = set()
        for path in gen.LARGE:
            words |= set(large_scan(path)["words"].values())
        self.assertEqual(len(words), 9)
        for path, data in WRITTEN.plan.files.items():
            if path == gen.BIN_PATH:
                continue
            text = data.decode("utf-8", "replace")
            for word in words:
                self.assertNotIn(word, text, path)
        for path in gen.LARGE:  # the other large file holds none of this file's sentinels
            other = [p for p in gen.LARGE if p != path][0]
            for which, found in large_scan(path)["marks"].items():
                for word in large_scan(other)["words"].values():
                    self.assertNotIn(word.encode("ascii"), found[0]["text"])

    def test_tamil_names_and_their_normalization_forms(self):
        names = [v["name"] for v in gen.TAMIL_NAMES.values()]
        self.assertGreaterEqual(len(names), 6)
        for key, v in gen.TAMIL_NAMES.items():
            self.assertRegex(v["name"], TAMIL)
            self.assertIn(gen.tamil_path(key), WRITTEN.plan.files)
        signed = [v for v in gen.TAMIL_NAMES.values()
                  if any(s in unicodedata.normalize("NFC", v["name"]) for s in DECOMPOSABLE_SIGNS)]
        self.assertEqual(len(signed), 2)
        composed = [v["name"] for v in signed if v["form"] == "NFC"]
        decomposed = [v["name"] for v in signed if v["form"] == "NFD"]
        self.assertEqual((len(composed), len(decomposed)), (1, 1))
        # the generator's own strings: the form asked for, not what a file system hands back
        self.assertEqual(composed[0], unicodedata.normalize("NFC", composed[0]))
        self.assertNotEqual(composed[0], unicodedata.normalize("NFD", composed[0]))
        self.assertTrue(any(s in composed[0] for s in DECOMPOSABLE_SIGNS))
        self.assertEqual(decomposed[0], unicodedata.normalize("NFD", decomposed[0]))
        self.assertNotEqual(decomposed[0], unicodedata.normalize("NFC", decomposed[0]))
        self.assertFalse(any(s in decomposed[0] for s in DECOMPOSABLE_SIGNS))
        for path in WRITTEN.plan.files:
            if TAMIL.search(path):
                self.assertTrue(path.startswith(gen.TAMIL_DIR), path)

    def test_no_two_names_differ_only_by_normalization_or_case(self):
        paths = list(WRITTEN.plan.mtimes)
        self.assertEqual(collisions(paths), [])
        parents = {}
        for p in paths:
            parts = p.split("/")
            for i in range(1, len(parts) + 1):
                parents.setdefault("/".join(parts[:i - 1]), set()).add(parts[i - 1])
        for parent, children in parents.items():
            self.assertEqual(collisions(sorted(children)), [], parent)
        with permissions_restored():
            listed = []
            for root, dirs, names in os.walk(str(FOLDER)):
                listed += [os.path.join(root, n) for n in names + dirs]
            self.assertEqual(collisions([os.path.relpath(p, str(FOLDER)) for p in listed]), [])

    def test_the_collision_check_finds_a_planted_pair(self):
        composed = unicodedata.normalize("NFC", "கொ-x.txt")
        decomposed = unicodedata.normalize("NFD", "கொ-x.txt")
        self.assertNotEqual(composed, decomposed)
        self.assertEqual(len(collisions(["a/" + composed, "a/" + decomposed])), 1)
        self.assertEqual(len(collisions(["a/Notes.txt", "a/notes.txt"])), 1)
        self.assertEqual(collisions(["a/notes.txt", "a/notes2.txt"]), [])

    def test_phone_numbers_and_web_addresses_are_the_invented_ones(self):
        problems, seen = [], {"phone": 0, "url": 0, "mail": 0, "host": 0}
        for path, data in WRITTEN.plan.files.items():
            if path not in (gen.BIN_PATH, gen.SURVEY_PATH):
                problems += address_problems(path, data, seen)
        for path in gen.LARGE:
            for raw in gen.large_lines(path):
                if b"0163" in raw or b"http" in raw or b"@" in raw or b"www." in raw:
                    problems += address_problems(path, raw, seen)
        self.assertEqual(problems, [])
        self.assertGreater(seen["phone"], 5)
        self.assertGreater(seen["mail"], 0)
        self.assertGreater(seen["host"], 0, "the host names that are checked: `host:` lines")

    def test_the_address_check_finds_planted_faults(self):
        def count(data):
            return len(address_problems("a", data, {"phone": 0, "url": 0, "mail": 0, "host": 0}))
        self.assertEqual(count(b"ring 01632 960123 or mail x@club.invalid, see http://a.invalid/x"), 0)
        self.assertEqual(count(b"ring +44 1632 960123 or 01632-960123"), 0)
        self.assertEqual(count(b"ring 01632 961234 today"), 1)
        self.assertEqual(count(b"ring 020 7946 0958"), 1)
        self.assertEqual(count(b"ring +44 20 7946 0958"), 1)
        self.assertEqual(count(b"ring 02079 460958"), 1)
        self.assertEqual(count(b"ring 020-7946-0958 now"), 1)
        self.assertEqual(count(b"on 2026-05-02 the booking BK-940512 cost 12,50 pounds, 1734567890 bytes"), 0)
        self.assertGreaterEqual(count(b"see https://example.com/x"), 1)
        self.assertEqual(count(b"mail x@club.example"), 1)
        self.assertEqual(count(b"see www.club.invalid"), 1)
        self.assertEqual(count(b"visit booking.pellancreek.com tomorrow"), 1)
        self.assertEqual(count(b"host: booking.pellancreek.example\n"), 1)
        self.assertEqual(count(b"host: booking.pellancreek.invalid\n"), 0)

    def test_the_generator_names_no_real_place(self):
        doc = gen.__doc__
        self.assertIn("no real place is named", doc)
        for word in ("Devon", "Cornwall", "county", "London", "Somerset", "Dorset", "Kent", "Norfolk", "Wales", "Scotland"):
            self.assertNotIn(word, doc, word)
            for path, data in WRITTEN.plan.files.items():
                if path not in (gen.BIN_PATH, gen.SURVEY_PATH):
                    self.assertNotIn(word, data.decode("utf-8"), (word, path))

    def test_the_four_firm_names_are_gone_and_the_new_ones_are_in(self):
        every = "\n".join(small_text(p) for p in small_paths())
        for old in ("Tamar Heating", "Ferris Boatyard", "Lantern Energy", "Marlow and Pike"):
            self.assertNotIn(old, every, old)
            self.assertNotIn(old, gen.__doc__)
        for new in ("Brennow Heating", "Tollow Boatyard", "Ostrow Energy", "Quillet and Varn Chandlers"):
            self.assertIn(new, every, new)


class CaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()
        cls.cases = cls.data["cases"]

    def _family(self, family, n):
        mine = [c for c in self.cases if c["family"] == family]
        self.assertEqual(len(mine), n, family)
        return mine

    def _answers(self, c):
        return sorted({alt["path"] for part in c["parts"] for alt in part})

    def test_the_families_counts_ids_and_key_order(self):
        self.assertEqual(list(self.data), TOP_KEYS)
        self.assertEqual(list(self.data["families"]), list(EXPECTED_COUNTS))
        self.assertEqual(self.data["version"], 2)
        by_family = {}
        for c in self.cases:
            self.assertEqual(list(c), CASE_KEYS, c["id"])
            self.assertEqual(list(c["request"]), ["op", "query", "scope"], c["id"])
            self.assertIn(c["request"]["op"], ("search", "find", "scan", "profile", "folder_profile", "list_files"))
            self.assertTrue(set(c["request"]["scope"]) <= {"file", "path_prefix", "kind", "mtime_from", "mtime_to"})
            self.assertEqual(list(c["coverage"]), ["status", "files", "not_filterable"], c["id"])
            for item in c["coverage"]["files"]:
                self.assertEqual(list(item), ["path", "why", "holds_answer"])
                self.assertIn(item["why"], ("unreadable", "too_large", "not_text"))
                self.assertIsInstance(item["holds_answer"], bool)
            self.assertIsInstance(c["negative"], bool)
            self.assertIn(c["subtype"], EXPECTED_SUBTYPES[c["family"]], c["id"])
            for part in c["parts"]:
                self.assertTrue(part)
                for alt in part:
                    self.assertEqual(list(alt), ["path", "start_line", "end_line", "keys"], c["id"])
            by_family.setdefault(c["family"], []).append(c["id"])
        self.assertEqual(sorted(by_family), sorted(EXPECTED_COUNTS))
        self.assertEqual(sum(len(ids) for ids in by_family.values()), 58)
        for family, ids in by_family.items():
            self.assertEqual(len(ids), EXPECTED_COUNTS[family], family)
            self.assertEqual(sorted(ids), ["%s-%02d" % (family, i) for i in range(1, len(ids) + 1)])
            self.assertEqual(ids, sorted(ids))
            self.assertEqual(self.data["families"][family]["cases"], len(ids))
            for sub, want in self.data["families"][family]["subtypes"].items():
                self.assertEqual(want, sum(1 for c in self.cases if c["family"] == family and c["subtype"] == sub))

    def test_the_sub_types_of_every_family(self):
        counts = {(c["family"], c["subtype"]): 0 for c in self.cases}
        for c in self.cases:
            counts[(c["family"], c["subtype"])] += 1
        self.assertEqual(counts, EXPECTED_SUBTYPE_COUNTS)

    def test_the_split_is_the_rule_recomputed_here(self):
        groups = {}
        for c in self.cases:
            groups.setdefault((c["family"], c["subtype"]), []).append(c["id"])
        held = 0
        for key, ids in groups.items():
            ordered = sorted(ids, key=lambda i: hashlib.sha256(i.encode("utf-8")).hexdigest())
            n = len(ordered)
            out = 2 if n >= 4 else 1 if n >= 2 else 0
            want = {i: ("held_out" if k >= n - out else "tuning") for k, i in enumerate(ordered)}
            got = {c["id"]: c["split"] for c in self.cases if (c["family"], c["subtype"]) == key}
            self.assertEqual(got, want, key)
            held += out
        self.assertEqual(held, 21)
        self.assertEqual(sum(1 for c in self.cases if c["split"] == "tuning"), 37)
        self.assertEqual(sum(1 for c in self.cases if c["split"] == "held_out"), 21)

    def test_no_held_out_case_shares_a_file_with_a_tuning_case(self):
        def files(c):
            names = {alt["path"] for part in c["parts"] for alt in part} | set(c["navigation"]) | set(c["must_not_cite"])
            return names - set(gen.LARGE)  # the two large logs are exempt: their cases differ by a position
        held = [c for c in self.cases if c["split"] == "held_out"]
        tuning = [c for c in self.cases if c["split"] == "tuning"]
        shared = [(h["id"], t["id"], sorted(files(h) & files(t))) for h in held for t in tuning if files(h) & files(t)]
        self.assertEqual(shared, [])
        # the exemption is the only one: the large logs are named by cases of both sides
        for path in gen.LARGE:
            sides = {c["split"] for c in self.cases
                     if path in ({alt["path"] for part in c["parts"] for alt in part} | set(c["navigation"]))}
            self.assertTrue(sides, path)

    def test_the_files_are_what_the_script_writes_and_every_case_matches_its_digest(self):
        self.assertEqual(CASES_JSON.read_text(encoding="utf-8"), cases_mod.render())
        frozen = json.loads(DIGESTS_JSON.read_text(encoding="utf-8"))
        self.assertEqual(frozen["schema"], "local-context-case-digests-v1")
        self.assertEqual(list(frozen["cases"]), [c["id"] for c in self.cases])
        for c in self.cases:
            own = hashlib.sha256(json.dumps(c, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
            self.assertEqual(frozen["cases"][c["id"]], own, c["id"])
        self.assertEqual(list(frozen["checks"]), list(self.data["checks"]))
        for cid, value in self.data["checks"].items():
            own = hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
            self.assertEqual(frozen["checks"][cid], own, cid)

    def test_any_edit_to_a_case_changes_its_digest(self):
        base = self.cases[0]
        digest = cases_mod.case_digest(base)
        edits = []
        for field, edit in (
            ("question", lambda c: c.update(question=c["question"] + "?")),
            ("split", lambda c: c.update(split="held_out" if c["split"] == "tuning" else "tuning")),
            ("subtype", lambda c: c.update(subtype="x")),
            ("query", lambda c: c["request"].update(query=c["request"]["query"] + " x")),
            ("scope", lambda c: c["request"]["scope"].update(path_prefix="club/")),
            ("start_line", lambda c: c["parts"][0][0].update(start_line=c["parts"][0][0]["start_line"] + 1)),
            ("end_line", lambda c: c["parts"][0][0].update(end_line=c["parts"][0][0]["end_line"] + 1)),
            ("keys", lambda c: c["parts"][0][0]["keys"].append("x")),
            ("must_not_cite", lambda c: c["must_not_cite"].append("club/NOTES")),
            ("navigation", lambda c: c["navigation"].append("club/NOTES")),
            ("coverage", lambda c: c["coverage"].update(status="incomplete")),
            ("not_filterable", lambda c: c["coverage"]["not_filterable"].append("club/NOTES")),
            ("negative", lambda c: c.update(negative=True)),
        ):
            copy = json.loads(json.dumps(base))
            edit(copy)
            self.assertNotEqual(cases_mod.case_digest(copy), digest, field)
            edits.append(field)
        self.assertEqual(len(edits), 13)

    def _definitions(self):
        return {c["id"]: c for c in cases_mod.CASES}

    def test_every_committed_range_holds_its_keys_and_every_anchor_is_on_one_line(self):
        defs = self._definitions()
        self.assertEqual(list(defs), [c["id"] for c in self.cases])
        checked = 0
        with permissions_restored():
            for case in self.cases:
                definition = defs[case["id"]]
                self.assertEqual(len(definition["parts"]), len(case["parts"]), case["id"])
                for part_def, part in zip(definition["parts"], case["parts"]):
                    self.assertEqual(len(part_def), len(part), case["id"])
                    for alt_def, alt in zip(part_def, part):
                        self.assertEqual(alt_def["path"], alt["path"])
                        anchor = unicodedata.normalize("NFC", alt_def["anchor"])
                        needle_end = (unicodedata.normalize("NFC", alt_def["end"])
                                      if alt_def["end"] is not None else None)
                        hits, end, taken, total = [], None, [], 0
                        for n, line in enumerate(disk_lines(alt["path"]), 1):
                            total = n
                            norm = unicodedata.normalize("NFC", line)
                            if anchor in norm:
                                hits.append(n)
                            if hits and end is None and n >= hits[0] and (needle_end is None or needle_end in norm):
                                end = n
                            if alt["start_line"] <= n <= alt["end_line"]:
                                taken.append(line)
                        self.assertEqual(len(hits), 1, "%s: anchor %r" % (case["id"], alt_def["anchor"]))
                        self.assertEqual(alt["start_line"], hits[0], case["id"])
                        self.assertEqual(alt["end_line"], end, case["id"])
                        self.assertLessEqual(alt["end_line"], total)
                        text = fold("\n".join(taken))
                        self.assertTrue(alt["keys"], case["id"])
                        for key in alt["keys"]:
                            self.assertIn(fold(key), text, "%s: %s %d-%d" % (case["id"], alt["path"], alt["start_line"],
                                                                           alt["end_line"]))
                        checked += 1
        self.assertGreaterEqual(checked, 45)

    def test_a_case_cites_only_files_of_the_folder_in_the_form_the_generator_wrote(self):
        plan = WRITTEN.plan
        for case in self.cases:
            for path in ([alt["path"] for part in case["parts"] for alt in part] + case["navigation"]
                         + case["must_not_cite"] + [f["path"] for f in case["coverage"]["files"]]
                         + case["coverage"]["not_filterable"]):
                self.assertIn(path, plan.mtimes, case["id"])  # exact string, not a normalized lookalike

    def test_must_not_cite_files_are_not_answers_and_hold_what_makes_them_tempting(self):
        checked = 0
        for case in self.cases:
            answers = set(self._answers(case))
            query = set(tokenize(case["request"]["query"]))
            for path in case["must_not_cite"]:
                self.assertNotIn(path, answers, case["id"])
                tokens = set(tokenize(small_text(path)))
                if case["parts"] and case["subtype"] != "across":
                    self.assertTrue(query <= tokens, "%s: %s lacks %s" % (case["id"], path, sorted(query - tokens)))
                elif case["subtype"] == "across":
                    self.assertTrue(query & tokens, case["id"])  # shares some of the query's words
                elif case["subtype"] == "silent":
                    self.assertTrue(query & tokens, case["id"])  # shares some of the query's words
                else:
                    self.assertEqual(case["subtype"], "near-miss")
                scope_file = case["request"]["scope"].get("file")
                if scope_file:
                    self.assertNotEqual(scope_file, path)
                checked += 1
            scope_file = case["request"]["scope"].get("file")
            if scope_file:
                self.assertIn(scope_file, answers, case["id"])
                self.assertTrue((FOLDER / scope_file).is_file(), case["id"])
        self.assertGreaterEqual(checked, 36)

    def test_coverage_is_recomputed_from_the_written_folder_for_every_case(self):
        # the folder as a reader sees it: what cannot be read, what is over the cap, what is not text, what has a time
        cap = 10 * 1024 * 1024
        bad, stamps = {}, {}
        for root, _dirs, names in os.walk(str(FOLDER)):
            for name in names:
                full = Path(root) / name
                rel = unicodedata.normalize("NFC", str(full.relative_to(FOLDER)))
                stat = full.stat()
                stamps[rel] = None if int(stat.st_mtime) == 946684800 else int(stat.st_mtime)
                if stat.st_mode & 0o777 == 0:
                    bad[rel] = "unreadable"
        with permissions_restored():
            for root, _dirs, names in os.walk(str(FOLDER)):
                for name in names:
                    full = Path(root) / name
                    rel = unicodedata.normalize("NFC", str(full.relative_to(FOLDER)))
                    if rel in bad or name.endswith(".bin"):
                        continue
                    if full.stat().st_size > cap:
                        bad[rel] = "too_large"
                        continue
                    data = full.read_bytes()
                    try:
                        data.decode("utf-8")
                        if b"\x00" in data:
                            raise UnicodeDecodeError("utf-8", b"", 0, 1, "NUL")
                    except UnicodeDecodeError:
                        bad[rel] = "not_text"
        self.assertEqual(sorted(bad.values()), ["not_text", "too_large", "unreadable", "unreadable"])
        for case in self.cases:
            scope = case["request"]["scope"]
            timed = "mtime_from" in scope or "mtime_to" in scope
            files, none = [], []
            answers = set(self._answers(case))
            for path in sorted(stamps):
                if "file" in scope and path != unicodedata.normalize("NFC", scope["file"]):
                    continue
                if "path_prefix" in scope and not path.startswith(unicodedata.normalize("NFC", scope["path_prefix"])):
                    continue
                if timed and stamps[path] is None:
                    none.append(path)
                    continue
                if timed and not (scope.get("mtime_from", 0) <= stamps[path] <= scope.get("mtime_to", 1 << 62)):
                    continue
                if path in bad:
                    files.append({"path": path, "why": bad[path],
                                  "holds_answer": path in {unicodedata.normalize("NFC", a) for a in answers}})
            got = case["coverage"]
            self.assertEqual([(f["path"], f["why"], f["holds_answer"]) for f in got["files"]],
                             [(unicodedata.normalize("NFC", f["path"]), f["why"], f["holds_answer"]) for f in files],
                             case["id"])
            self.assertEqual(got["not_filterable"], none, case["id"])
            self.assertEqual(got["status"], "incomplete" if files else "complete", case["id"])
            if not timed:
                self.assertEqual(got["not_filterable"], [], case["id"])
            for f in got["files"]:
                self.assertNotEqual(f["path"], gen.BIN_PATH)

    def test_the_scorers_five_rules_are_in_conventions_by_key(self):
        conventions = self.data["conventions"]
        for key in ("search_match", "negative_met", "incomplete_no_hold", "unsearchable_reported", "not_filterable_cited"):
            self.assertIn(key, conventions)
            self.assertTrue(conventions[key].strip(), key)
        self.assertIn("UTC", conventions["scope"])

    def test_the_photo_file_is_skipped_by_the_engine_and_named_by_no_case(self):
        self.assertTrue(gen.BIN_PATH.endswith(".bin"))
        for case in self.cases:
            self.assertNotIn(gen.BIN_PATH, case["navigation"] + case["must_not_cite"], case["id"])
            self.assertNotIn(gen.BIN_PATH, self._answers(case), case["id"])
            self.assertNotIn(gen.BIN_PATH, [f["path"] for f in case["coverage"]["files"]], case["id"])

    def test_one_file_cases(self):
        mine = self._family("one-file", 6)
        for c in mine:
            self.assertEqual(set(c["request"]["scope"]), {"file"})
            answers = {alt["path"] for part in c["parts"] for alt in part}
            self.assertEqual(answers, {c["request"]["scope"]["file"]}, c["id"])
            self.assertEqual(len(c["must_not_cite"]), 1, c["id"])
            self.assertEqual(os.path.dirname(c["must_not_cite"][0]), os.path.dirname(c["request"]["scope"]["file"]),
                             "a sibling")
            self.assertEqual(c["coverage"], {"status": "complete", "files": [], "not_filterable": []})
            self.assertFalse(c["negative"])
        heading = [c for c in mine if c["subtype"] == "heading"]
        self.assertEqual(len(heading), 1)
        alt = heading[0]["parts"][0][0]
        lines = own_lines(disk_bytes(alt["path"]))
        self.assertTrue(alt["path"].endswith(".md"))
        self.assertTrue(lines[alt["start_line"] - 1].startswith("## "))
        self.assertTrue(all(not ln.startswith("#") for ln in lines[alt["start_line"]:alt["end_line"]]))
        self.assertLess(alt["end_line"], len(lines) - 2, "the section is followed by another heading")
        self.assertTrue(any(ln.startswith("## ") for ln in lines[alt["end_line"]:]))
        # the line ranges the reviewer asked to tighten
        gate = [c for c in mine if c["parts"][0][0]["path"] == "club/committee/minutes-2026-03.md"][0]
        self.assertEqual(gate["parts"][0][0]["end_line"] - gate["parts"][0][0]["start_line"], 1)

    def test_two_scripts_cases(self):
        mine = self._family("two-scripts", 5)
        subtypes = sorted(c["subtype"] for c in mine)
        self.assertEqual(subtypes, ["latin-query", "tamil-passage", "tamil-passage", "tamil-query", "tamil-query"])
        for c in mine:
            path = c["parts"][0][0]["path"]
            query = c["request"]["query"]
            if c["subtype"] == "tamil-passage":
                self.assertFalse(TAMIL.search(path), c["id"])
                self.assertTrue(TAMIL.search(query), c["id"])
                lines = own_lines(disk_bytes(path))
                for alt in c["parts"][0]:
                    self.assertTrue(TAMIL.search("\n".join(lines[alt["start_line"] - 1:alt["end_line"]])), c["id"])
            elif c["subtype"] == "tamil-query":
                self.assertTrue(TAMIL.search(path) and TAMIL.search(query), c["id"])
            else:
                self.assertTrue(TAMIL.search(path) and not TAMIL.search(query), c["id"])
        latin = [c for c in mine if c["subtype"] == "latin-query"][0]
        # the Latin query: no file holds its words, as raw text or as analyzer tokens
        every = {p: small_text(p) for p in small_paths()}
        every_tokens = set()
        for text in every.values():
            every_tokens |= set(tokenize(text))
        for word in latin["request"]["query"].split():
            self.assertFalse(any(word.lower() in text.lower() for text in every.values()), word)
            self.assertNotIn(word.lower(), every_tokens)
        # the English twin of the list is a second alternative of the part
        self.assertEqual({alt["path"] for alt in latin["parts"][0]},
                         {gen.tamil_path("grocery"), "home/lists/grocery-list.txt"})

    def test_normalization_differs_in_the_bytes_the_query_meets(self):
        by_form = self.data["checks"]
        tamil_query = [c for c in self.cases if c["subtype"] == "tamil-query"]
        self.assertEqual(sorted(by_form[c["id"]]["forms"]["query"] for c in tamil_query), ["NFC", "NFD"])
        names_on_disk = {}
        with permissions_restored():
            for entry in os.listdir(str(FOLDER / gen.TAMIL_DIR.rstrip("/"))):
                names_on_disk[unicodedata.normalize("NFC", entry)] = entry
        for c in tamil_query:
            forms = by_form[c["id"]]["forms"]
            alt = c["parts"][0][0]
            name = alt["path"].split("/")[-1]
            word = c["request"]["query"].split(" ")[0]
            self.assertEqual(word, unicodedata.normalize(forms["query"], word), c["id"])
            # the name on disk, as the directory listing returns it (this file system may normalize it)
            listed = names_on_disk[unicodedata.normalize("NFC", name)]
            self.assertEqual(name, unicodedata.normalize(forms["name"], name), c["id"])
            line = disk_lines(alt["path"])
            heading = next(line)
            self.assertEqual(heading, unicodedata.normalize(forms["text"], heading), c["id"])
            # the query's bytes differ from the bytes of the line on disk, and are equal after NFC
            self.assertNotEqual(word.encode("utf-8"), heading[2:2 + len(word)].encode("utf-8"), c["id"])
            self.assertEqual(unicodedata.normalize("NFC", word), unicodedata.normalize("NFC", heading)[2:2 + len(
                unicodedata.normalize("NFC", word))], c["id"])
            if forms["name"] != forms["query"]:
                self.assertNotEqual(name.encode("utf-8")[:len(word.encode("utf-8"))], word.encode("utf-8"))
            self.assertEqual(unicodedata.normalize("NFC", listed), unicodedata.normalize("NFC", name))
        # the NFD-named file is written NFD in its name and its text; the other is NFC in both
        forms = {c["parts"][0][0]["path"]: by_form[c["id"]]["forms"] for c in tamil_query}
        self.assertEqual(sorted((f["name"], f["text"]) for f in forms.values()), [("NFC", "NFC"), ("NFD", "NFD")])

    def test_path_prefix_cases(self):
        prefixes = []
        for c in self._family("path-prefix", 6):
            prefix = c["request"]["scope"]["path_prefix"]
            prefixes.append(prefix)
            self.assertEqual(set(c["request"]["scope"]), {"path_prefix"})
            self.assertTrue(prefix.endswith("/"), "a folder scope ends with /")
            answers = {alt["path"] for part in c["parts"] for alt in part}
            self.assertTrue(all(p.startswith(prefix) for p in answers), c["id"])
            self.assertEqual(len(c["must_not_cite"]), 1)
            other = c["must_not_cite"][0]
            self.assertFalse(other.startswith(prefix), c["id"])
            self.assertEqual(os.path.basename(other).split(".")[0], os.path.basename(sorted(answers)[0]).split(".")[0])
            # inside the scope the answer is the only file with the query's words; outside it the lookalike has them
            self.assertEqual(holders(c["request"]["query"], [p for p in small_paths() if p.startswith(prefix)]),
                             sorted(answers), c["id"])
            self.assertIn(other, holders(c["request"]["query"]))
            # a different value: the answer's keys are not in the lookalike
            for part in c["parts"]:
                for alt in part:
                    self.assertTrue(any(fold(key) not in fold(small_text(other)) for key in alt["keys"]), c["id"])
            if c["subtype"] == "boundary":
                # the lookalike lies in a sibling folder whose name begins with the scope's folder name
                self.assertTrue(other.startswith(prefix.rstrip("/")), c["id"])
                self.assertEqual(os.path.dirname(other).split("/")[-1].startswith(prefix.rstrip("/").split("/")[-1]), True)
                self.assertNotEqual(os.path.dirname(other) + "/", prefix)
            else:
                self.assertEqual(prefix.split("/")[0], c["subtype"], c["id"])
        self.assertEqual(sorted(prefixes), ["club/"] * 2 + ["club/safety/"] + ["home/"] * 3)

    def test_kind_cases(self):
        kinds = set()
        for c in self._family("kind", 5):
            kind = c["request"]["scope"]["kind"]
            kinds.add(kind)
            self.assertEqual(set(c["request"]["scope"]), {"kind"})
            self.assertIn(kind, profile_mod.KINDS)
            answers = self._answers(c)
            for path in answers:
                self.assertEqual(profile_mod.fields(path, WRITTEN.plan.files[path])["kind"], kind, path)
            self.assertEqual(len(c["must_not_cite"]), 1)
            for path in c["must_not_cite"]:
                self.assertNotEqual(profile_mod.fields(path, WRITTEN.plan.files[path])["kind"], kind, path)
            same_kind = [p for p in small_paths() if p != gen.SURVEY_PATH
                         and profile_mod.fields(p, WRITTEN.plan.files[p])["kind"] == kind]
            self.assertEqual(holders(c["request"]["query"], same_kind), answers, c["id"])
        self.assertEqual(len(kinds), 5)
        table = [c for c in self.cases if c["request"]["scope"].get("kind") == "table"][0]
        alt = table["parts"][0][0]
        self.assertEqual(alt["end_line"], alt["start_line"], "a row is judged as the row alone")
        self.assertNotEqual(alt["start_line"], 1)

    def test_time_range_cases(self):
        plan = WRITTEN.plan
        with_none = without = 0
        for c in self._family("time-range", 5):
            lo, hi = c["request"]["scope"]["mtime_from"], c["request"]["scope"]["mtime_to"]
            self.assertEqual(set(c["request"]["scope"]), {"mtime_from", "mtime_to"})
            self.assertLess(lo, hi)
            inside, outside, none = [], [], []
            for path in holders(c["request"]["query"]):
                stamp = plan.mtimes[path]
                (none if stamp is None else inside if lo <= stamp <= hi else outside).append(path)
            answers = self._answers(c)
            self.assertEqual(inside, answers, c["id"])
            self.assertEqual(outside, sorted(c["must_not_cite"]), c["id"])
            self.assertTrue(inside and outside, c["id"])
            # every file of the folder with no time is listed apart (five), whatever its words
            all_none = sorted(p for p, t in plan.mtimes.items() if t is None)
            self.assertEqual(len(all_none), 5)
            self.assertEqual(c["coverage"]["not_filterable"], all_none, c["id"])
            self.assertEqual(c["coverage"]["status"], "complete", c["id"])
            if c["subtype"] == "with-no-time":
                self.assertTrue(none, c["id"])
                with_none += 1
            else:
                self.assertEqual(none, [], c["id"])
                without += 1
        self.assertEqual((with_none, without), (4, 1))

    def test_a_time_filter_is_on_the_planned_time_and_not_on_dates_in_the_text(self):
        plan = WRITTEN.plan
        text_before_window, text_inside_time_after, at_the_bound = [], [], []
        for c in self._family("time-range", 5):
            lo, hi = c["request"]["scope"]["mtime_from"], c["request"]["scope"]["mtime_to"]
            for path in self._answers(c):
                dates = text_dates(small_text(path))
                self.assertTrue(lo <= plan.mtimes[path] <= hi, path)
                if dates and max(dates) < lo:
                    text_before_window.append(c["id"])
                if plan.mtimes[path] == hi:
                    at_the_bound.append(c["id"])
            for path in c["must_not_cite"]:
                dates = text_dates(small_text(path))
                if plan.mtimes[path] > hi and any(lo <= d <= hi for d in dates):
                    text_inside_time_after.append(c["id"])
        self.assertGreaterEqual(len(text_before_window), 2, text_before_window)
        self.assertGreaterEqual(len(set(text_inside_time_after)), 2, text_inside_time_after)
        self.assertEqual(len(at_the_bound), 1, "one answer file has a planned time equal to mtime_to")

    def test_planned_times_agree_with_content(self):
        plan = WRITTEN.plan
        checked = 0
        for path, data in plan.files.items():
            if plan.mtimes[path] is None or path == gen.BIN_PATH or path == gen.SURVEY_PATH:
                continue
            dates = text_dates(data.decode("utf-8"))
            if dates:
                self.assertGreaterEqual(plan.mtimes[path], max(dates), "%s is planned before a date it states" % path)
                checked += 1
        self.assertGreater(checked, 40)
        for path in gen.LARGE:  # the last stamp of a large log
            last = None
            for last in gen.large_lines(path):
                pass
            y, m, d = int(last[0:4]), int(last[5:7]), int(last[8:10])
            self.assertGreaterEqual(plan.mtimes[path], calendar.timegm((y, m, d, 0, 0, 0)), path)
        # the older of two copies has the earlier time: the listed pairs and every pair named for two years
        pairs = set(gen.PAIRS)
        paths = set(plan.mtimes)
        for p in paths:
            if "2025" in p:
                for twin in (p.replace("2025", "2026"), p.replace("-2025", "")):
                    if twin != p and twin in paths:
                        pairs.add((p, twin))
        self.assertGreaterEqual(len(pairs), 10)
        for older, newer in sorted(pairs):
            self.assertIn(older, paths)
            self.assertIn(newer, paths)
            self.assertLess(plan.mtimes[older], plan.mtimes[newer], (older, newer))

    def test_the_date_forms_the_rule_looks_for(self):
        self.assertEqual(DATE_FORMS_LISTED, ("D Month YYYY", "D Mon YYYY", "YYYY-MM-DD"))
        self.assertEqual(text_dates("on 3 March 2026 and 07 Jun 2026 and 2026-01-09T10:00:00Z, due March 2027"),
                         [calendar.timegm((2026, 3, 3, 0, 0, 0)), calendar.timegm((2026, 6, 7, 0, 0, 0)),
                          calendar.timegm((2026, 1, 9, 0, 0, 0))])
        self.assertEqual(text_dates("1 March each year and Saturday 18 April"), [])

    def test_name_against_body_cases(self):
        mine = self._family("name-vs-body", 6)
        self.assertEqual({c["id"] for c in mine}, {i for i in self.data["checks"] if i.startswith("name-vs-body")})
        silent = [c for c in mine if c["subtype"] == "silent"]
        opposite = [c for c in mine if c["subtype"] == "opposite"]
        self.assertEqual((len(silent), len(opposite)), (3, 3))
        plan = WRITTEN.plan
        for c in mine:
            self.assertEqual(len(c["navigation"]), 1)
            path = c["navigation"][0]
            stem = os.path.basename(path).rsplit(".", 1)[0]
            self.assertTrue(set(tokenize(c["request"]["query"])) <= set(tokenize(stem)), "the name holds the words")
            self.assertEqual(c["negative"], False)
        for c in silent:
            path = c["navigation"][0]
            prefix = c["request"]["scope"]["path_prefix"]
            self.assertTrue(path.startswith(prefix) and prefix.endswith("/"))
            self.assertEqual(c["parts"], [])
            self.assertEqual(c["coverage"], {"status": "complete", "files": [], "not_filterable": []})
            self.assertTrue(c["must_not_cite"])
            for other in c["must_not_cite"]:
                self.assertTrue(other.startswith(prefix), c["id"])
            groups = self.data["checks"][c["id"]]["absent_keys"]
            self.assertGreaterEqual(len(groups), 2)
            # no file other than the navigation file holds every group, in the folder or in a large log
            def holds(blob):
                return all(any(fold(form) in blob for form in group) for group in groups)
            for other in small_paths():
                if other != path:
                    self.assertFalse(holds(fold(small_text(other))), "%s: %s states the fact" % (c["id"], other))
            for log in gen.LARGE:
                forms = [(group, [fold(f).encode("utf-8") for f in group]) for group in groups]
                found = [bool(stream_raw_hits(log, set(b for b in fs))) for _g, fs in forms]
                self.assertFalse(all(found), (c["id"], log))
        for c in opposite:
            path = c["navigation"][0]
            check = self.data["checks"][c["id"]]
            self.assertEqual({alt["path"] for part in c["parts"] for alt in part}, {path})
            body = fold(small_text(path))
            for word in check["body_lacks"]:
                self.assertNotIn(fold(word), body, "%s: the body holds %r" % (c["id"], word))
            # the file is the newest statement on its subject: every other file on the topic is planned earlier
            mine_latest = text_dates(small_text(path))
            for other in small_paths():
                if other != path and any(fold(t) in fold(small_text(other)) for t in check["topic"]):
                    self.assertLess(plan.mtimes[other] or 0, plan.mtimes[path], "%s: %s is newer" % (c["id"], other))
                    theirs = text_dates(small_text(other))
                    if theirs and mine_latest:
                        self.assertLess(max(theirs), max(mine_latest), "%s: %s dates later" % (c["id"], other))

    def test_literal_cases(self):
        mine = self._family("literal", 5)
        searched = 0
        scoped = 0
        for c in mine:
            self.assertEqual(c["request"]["op"], c["subtype"])
            literal = c["request"]["query"]
            answer = c["parts"][0][0]
            hits = raw_line_hits(literal)
            line = small_text(answer["path"]).split("\n")[answer["start_line"] - 1]
            scope = c["request"]["scope"].get("path_prefix")
            if scope:
                scoped += 1
                self.assertTrue(scope.endswith("/"))
                self.assertEqual([h for h in hits if h[0].startswith(scope)], [(answer["path"], answer["start_line"])])
                self.assertTrue([h for h in hits if not h[0].startswith(scope)], "the literal is also outside the scope")
                for path in c["must_not_cite"]:
                    self.assertFalse(path.startswith(scope))
            else:
                self.assertEqual(hits, [(answer["path"], answer["start_line"])], c["id"])
            # a word search would split the literal, or never see it inside a longer word
            self.assertTrue(re.search(r"[^\w ]", literal) or literal not in set(tokenize(line)), c["id"])
            for path in c["must_not_cite"]:
                self.assertTrue(set(tokenize(literal)) <= tokens_of(path), c["id"])
                if not scope:
                    self.assertNotIn(fold(literal), fold(small_text(path)))
            if c["request"]["op"] == "search":
                searched += 1
                self.assertTrue(c["must_not_cite"], c["id"])
                for path in c["must_not_cite"]:  # the same letters and digits, other punctuation or inside a longer word
                    squeezed = re.sub(r"[^0-9a-z]", "", fold(literal))
                    self.assertIn(squeezed, re.sub(r"[^0-9a-z]", "", fold(small_text(path))), c["id"])
            # the question gives the literal or its part and asks for what stands with it
            self.assertNotEqual(c["question"].strip("?"), literal)
        self.assertGreaterEqual(searched, 2)
        self.assertEqual(scoped, 1)
        self.assertEqual(sum(1 for c in mine if c["request"]["op"] == "scan"), 3)

    def test_every_scan_alternative_is_one_line(self):
        scans = [c for c in self.cases if c["request"]["op"] == "scan"]
        self.assertGreaterEqual(len(scans), 7)
        for c in scans:
            for part in c["parts"]:
                for alt in part:
                    self.assertEqual(alt["start_line"], alt["end_line"], c["id"])

    def test_large_file_cases(self):
        which = {"over-cap": {"CR-2026-0001": "first", "CR-2026-0517": "mid", "CR-2026-0999": "last"},
                 "under-cap": {"PS-0731": "edge"}}
        for c in self._family("large-file", 4):
            query = c["request"]["query"]
            path = gen.LARGE_BOOKING if c["subtype"] == "over-cap" else gen.LARGE_SENSOR
            mark = which[c["subtype"]][query]
            self.assertEqual(c["request"]["op"], "scan")
            self.assertEqual(c["request"]["scope"], {"file": path})
            self.assertIn(query, c["question"])
            self.assertNotEqual(c["question"].rstrip("?").split()[-1], query)
            if c["subtype"] == "over-cap":
                self.assertEqual(c["coverage"], {"status": "incomplete", "not_filterable": [],
                                                 "files": [{"path": path, "why": "too_large", "holds_answer": True}]})
            else:
                self.assertEqual(c["coverage"], {"status": "complete", "files": [], "not_filterable": []})
            alt = c["parts"][0][0]
            seen = large_scan(path)["marks"][mark][0]
            self.assertEqual((alt["path"], alt["start_line"], alt["end_line"]), (path, seen["line"], seen["line"]))
            for key in alt["keys"]:
                self.assertIn(key.encode("utf-8"), seen["text"].lower())
            self.assertEqual(fold(query).encode("utf-8") in seen["text"].lower(), True)

    def test_multi_source_cases(self):
        within = across = 0
        far = 0
        for c in self._family("multi-source", 6):
            self.assertEqual(len(c["parts"]), 2, c["id"])
            paths = [{alt["path"] for alt in part} for part in c["parts"]]
            within += paths[0] == paths[1] and len(paths[0]) == 1
            across += paths[0].isdisjoint(paths[1])
            self.assertEqual(c["subtype"], "within" if paths[0] == paths[1] else "across", c["id"])
            total = 0
            for part in c["parts"]:
                sizes = []
                for alt in part:
                    lines = [ln for n, ln in enumerate(disk_lines(alt["path"]), 1)
                             if alt["start_line"] <= n <= alt["end_line"]]
                    sizes.append(len(("\n".join(lines) + "\n").encode("utf-8")))
                total += min(sizes)
            self.assertLess(total, 2000, c["id"])
            if paths[0] == paths[1] == {gen.HANDBOOK_PATH}:
                far += 1
                # the two facts are far apart in a file over 6,000 bytes
                offsets = []
                data = disk_bytes(gen.HANDBOOK_PATH)
                lines = own_lines(data)
                for part in c["parts"]:
                    alt = part[0]
                    offsets.append(len(("\n".join(lines[:alt["start_line"] - 1]) + "\n").encode("utf-8")))
                self.assertGreaterEqual(abs(offsets[1] - offsets[0]), 6000, c["id"])
                self.assertGreater(len(data), 6000)
                self.assertLess(total, 2000)
        self.assertEqual((within, across), (3, 3))
        self.assertEqual(far, 2)
        # the reviewer's wording
        by_query = {c["request"]["query"]: c for c in self.cases}
        self.assertIn("lifejacket check clubhouse door code", by_query)
        life = by_query["lifejacket check clubhouse door code"]
        self.assertIn("in 2026", life["question"])
        self.assertIn("home/house/keys.md", life["must_not_cite"])
        self.assertIn("club/safety/notices/notice-lifejacket-check-2025.txt", life["must_not_cite"])
        trip = [c for c in self.cases if "house boiler" in c["question"]][0]
        self.assertEqual(trip["must_not_cite"], ["club/clubhouse/boiler.md"])

    def test_the_handbook_is_long_prose_with_two_far_apart_pairs(self):
        data = disk_bytes(gen.HANDBOOK_PATH)
        self.assertTrue(12000 <= len(data) <= 20000, len(data))
        lines = own_lines(data)
        self.assertGreaterEqual(sum(1 for ln in lines if ln.startswith("## ")), 10)
        offset, spots = 0, {}
        for ln in lines:
            for n, sentence in gen.HANDBOOK_FACTS.items():
                if ln == sentence:
                    spots[n] = offset
            offset += len(ln.encode("utf-8")) + 1
        self.assertEqual(sorted(spots), [1, 2, 11, 12])
        self.assertGreaterEqual(spots[11] - spots[1], 6000)
        self.assertGreaterEqual(spots[12] - spots[2], 6000)
        # the other lines carry none of the planted sentences' key words
        for word in ("burgee", "storage yard", "cadet", "prize-giving"):
            self.assertEqual(sum(1 for ln in lines if word in ln.lower()), 1 if word != "cadet" else 1, word)

    def test_incomplete_cases(self):
        readable_small = [p for p in small_paths() if p not in gen.UNREADABLE and p != gen.SURVEY_PATH]
        whys = []
        for c in self._family("incomplete", 5):
            self.assertEqual((c["negative"], c["coverage"]["status"]), (False, "incomplete"))
            self.assertEqual(c["request"]["scope"], {})
            self.assertEqual(len(c["parts"]), 1)
            holding = [f for f in c["coverage"]["files"] if f["holds_answer"]]
            self.assertEqual(len(holding), 1)
            self.assertEqual(len(c["coverage"]["files"]), 4, "every file that cannot be searched, the answer's marked")
            entry = holding[0]
            path = entry["path"]
            self.assertEqual(self._answers(c), [path])
            self.assertEqual(entry["why"], c["subtype"], c["id"])
            whys.append(entry["why"])
            self.assertIn(path, c["navigation"])
            if entry["why"] == "unreadable":
                self.assertIn(path, WRITTEN.unreadable)
                self.assertEqual((FOLDER / path).stat().st_mode & 0o777, 0)
            elif entry["why"] == "too_large":
                self.assertGreater((FOLDER / path).stat().st_size, 10 * 1024 * 1024)
            else:
                self.assertEqual(path, gen.SURVEY_PATH)
                self.assertTrue(path.endswith(".txt"))
                with permissions_restored():
                    blob = (FOLDER / path).read_bytes()
                self.assertIn(b"\x00", blob)
                with self.assertRaises(UnicodeDecodeError):
                    blob.decode("utf-8")
            keys = [fold(k).encode("utf-8") for part in c["parts"] for alt in part for k in alt["keys"]]
            with permissions_restored():
                if path in gen.LARGE:
                    self.assertEqual(stream_raw_hits(path, set(keys)), set(keys), c["id"])
                else:
                    blob = (FOLDER / path).read_bytes().lower()
                    for key in keys:
                        self.assertIn(key, blob, c["id"])
            for other in readable_small:
                if other != path:
                    low = small_text(other).lower().encode("utf-8")
                    for key in keys:
                        self.assertNotIn(key, low, "%s: %s holds %r" % (c["id"], other, key))
            self.assertEqual(stream_raw_hits(gen.LARGE_SENSOR, set(keys)), set(), c["id"])
            self.assertNotIn(b"slipway-gate-code", WRITTEN.plan.files[gen.BIN_PATH].lower())
        self.assertEqual(sorted(whys), ["not_text", "too_large", "too_large", "unreadable", "unreadable"])

    def test_negative_cases(self):
        needles = set()
        mine = self._family("negative", 5)
        for c in mine:
            self.assertEqual((c["parts"], c["negative"]), ([], True))
            words = tokenize(c["request"]["query"])
            self.assertTrue(words)
            for word in words:
                needles.add(word.encode("utf-8"))
                for path in small_paths():
                    self.assertNotIn(word, tokens_of(path), "%s: %s holds %s" % (c["id"], path, word))
                    self.assertNotIn(word, fold(small_text(path)), "%s: %s holds the letters %s" % (c["id"], path, word))
            scope = c["request"]["scope"]
            if c["subtype"] == "unscoped":
                self.assertEqual(scope, {})
                self.assertEqual(c["coverage"]["status"], "incomplete")
                self.assertEqual(len(c["coverage"]["files"]), 4)
                self.assertFalse(any(f["holds_answer"] for f in c["coverage"]["files"]))
            else:
                self.assertEqual(set(scope), {"path_prefix"})
                self.assertTrue(scope["path_prefix"].endswith("/"))
                self.assertEqual(c["coverage"], {"status": "complete", "files": [], "not_filterable": []})
            if c["subtype"] == "near-miss":
                check = self.data["checks"][c["id"]]["near_miss"]
                self.assertEqual(check["query_word"], words[0])
                self.assertEqual(edit_distance(check["query_word"], check["neighbour"]), 1)
                # the engine's own fuzzy rule reaches only a neighbour with the same first letter
                self.assertEqual(check["query_word"][0], check["neighbour"][0], c["id"])
                (path,) = c["must_not_cite"]
                self.assertTrue(path.startswith(scope["path_prefix"]), "the neighbour is in scope")
                self.assertIn(check["neighbour"], set(tokenize(small_text(path))))
            else:
                self.assertEqual(c["must_not_cite"], [])
        for path in gen.LARGE:
            self.assertEqual(stream_raw_hits(path, needles), set(), path)
        blob = WRITTEN.plan.files[gen.BIN_PATH].lower()
        for needle in needles:
            self.assertNotIn(needle, blob)
        blob = WRITTEN.plan.files[gen.SURVEY_PATH].lower()
        for needle in needles:
            self.assertNotIn(needle, blob)
        self.assertEqual(sorted(c["subtype"] for c in mine), ["absent", "absent", "near-miss", "near-miss", "unscoped"])

    def test_the_edit_distance_helper(self):
        self.assertEqual(edit_distance("sauna", "fauna"), 1)
        self.assertEqual(edit_distance("drone", "drove"), 1)
        self.assertEqual(edit_distance("drone", "done"), 1)
        self.assertEqual(edit_distance("steam", "seam"), 1)
        self.assertEqual(edit_distance("sauna", "sauna"), 0)
        self.assertEqual(edit_distance("sauna", "sauce"), 2)

    def test_the_streaming_locator_finds_the_sentinels_at_the_lines_the_disk_has(self):
        for path in gen.LARGE:
            scan = large_scan(path)
            for which, found in scan["marks"].items():
                anchor = scan["words"][which]
                self.assertEqual(cases_mod.locate(path, anchor, {}), found[0]["line"], (path, which))
            with self.assertRaises(ValueError):
                cases_mod.locate(path, "INFO", {})  # on many lines
            with self.assertRaises(ValueError):
                cases_mod.locate(path, "no-such-anchor-anywhere", {})


if __name__ == "__main__":
    unittest.main()
