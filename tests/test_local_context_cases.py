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

import contextlib
import hashlib
import json
import os
import re
import shutil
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
PINNED_FOLDER_SHA256 = "e99a72270b9e467afc848441265ebf9ba25a82ab4ee8b3377a880474de0bc981"

CASE_KEYS = ["id", "family", "split", "question", "request", "parts", "navigation", "must_not_cite", "coverage",
             "negative"]
TOP_KEYS = ["schema", "version", "pack", "folder", "conventions", "families", "checks", "cases"]
EXPECTED_COUNTS = {"one-file": 6, "path-prefix": 6, "kind": 5, "time-range": 5, "name-vs-body": 6, "literal": 5,
                   "multi-source": 6, "incomplete": 5, "negative": 5, "large-file": 4, "two-scripts": 5}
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
    text = data.decode("utf-8")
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


PHONE = re.compile(rb"(?<![\w-])0\d{4} ?\d{6}(?!\d)")
URL = re.compile(rb"https?://([^/\s\"'<>)]+)")
MAIL = re.compile(rb"@([A-Za-z0-9.-]+)")


def address_problems(label: str, data: bytes, seen: dict) -> list:
    """Every phone number outside 01632 960xxx, every web or mail address not ending in .invalid."""
    out = []
    for m in PHONE.finditer(data):
        seen["phone"] += 1
        if not re.fullmatch(rb"01632 960\d{3}", m.group(0)):
            out.append("%s: phone %r" % (label, m.group(0)))
    for m in URL.finditer(data):
        seen["url"] += 1
        if not m.group(1).split(b":")[0].endswith(b".invalid"):
            out.append("%s: address %r" % (label, m.group(0)))
    for m in MAIL.finditer(data):
        seen["mail"] += 1
        if not m.group(1).endswith(b".invalid"):
            out.append("%s: mail %r" % (label, m.group(0)))
    if b"www." in data:
        out.append("%s: www" % label)
    return out


def disk_lines(path: str):
    """The lines of a file on disk, streamed (a large file is never held), split here at \\n with a trailing \\r dropped."""
    with open(str(FOLDER / path), "rb") as handle:
        for raw in handle:
            text = raw.decode("utf-8")
            if text.endswith("\n"):
                text = text[:-1]
            if text.endswith("\r"):
                text = text[:-1]
            yield text


_TOKENS = {}
_TEXTS = {}


def small_text(path: str) -> str:
    """A small file's text, from the plan (equal to the disk, as another test shows); the not-text file is left out."""
    if path not in _TEXTS:
        _TEXTS[path] = WRITTEN.plan.files[path].decode("utf-8")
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
    def test_the_folder_is_the_same_on_two_runs_and_the_pinned_one(self):
        first, second = gen.build_plan(), gen.build_plan()
        self.assertEqual(first, second)
        self.assertEqual(gen.corpus_digest(first), PINNED_FOLDER_SHA256)
        self.assertEqual(gen.corpus_digest(second), gen.corpus_digest(first))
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
        self.assertTrue(130 <= len(paths) <= 200, len(paths))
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
            if path != gen.BIN_PATH:
                data = plan.files[path].decode("utf-8")
                self.assertEqual(data, unicodedata.normalize("NFC", data), path)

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

    def test_the_not_text_file(self):
        data = disk_bytes(gen.BIN_PATH)
        self.assertEqual(len(data), 2048)
        self.assertIn(b"\x00", data)
        self.assertEqual(gen.BIN_PATH, "club/photos/slipway.bin")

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
            text = data.decode("utf-8")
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
        problems, seen = [], {"phone": 0, "url": 0, "mail": 0}
        for path, data in WRITTEN.plan.files.items():
            if path != gen.BIN_PATH:
                problems += address_problems(path, data, seen)
        for path in gen.LARGE:
            for raw in gen.large_lines(path):
                if b"0163" in raw or b"http" in raw or b"@" in raw or b"www." in raw:
                    problems += address_problems(path, raw, seen)
        self.assertEqual(problems, [])
        self.assertGreater(seen["phone"], 5)
        self.assertGreater(seen["mail"], 0)

    def test_the_address_check_finds_planted_faults(self):
        seen = {"phone": 0, "url": 0, "mail": 0}
        self.assertEqual(address_problems("a", b"ring 01632 960123 or mail x@club.invalid, see http://a.invalid/x", seen), [])
        self.assertEqual(len(address_problems("a", b"ring 01632 961234 today", seen)), 1)
        self.assertEqual(len(address_problems("a", b"ring 020 7946 0958", seen)), 0)  # not the 5+6 digit shape
        self.assertEqual(len(address_problems("a", b"ring 02079 460958", seen)), 1)
        self.assertEqual(len(address_problems("a", b"see https://example.com/x", seen)), 1)
        self.assertEqual(len(address_problems("a", b"mail x@club.example", seen)), 1)
        self.assertEqual(len(address_problems("a", b"see www.club.invalid", seen)), 1)


class CaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()
        cls.cases = cls.data["cases"]

    def test_the_families_counts_ids_and_key_order(self):
        self.assertEqual(list(self.data), TOP_KEYS)
        self.assertEqual(list(self.data["families"]), list(EXPECTED_COUNTS))
        by_family = {}
        for c in self.cases:
            self.assertEqual(list(c), CASE_KEYS, c["id"])
            self.assertEqual(list(c["request"]), ["op", "query", "scope"], c["id"])
            self.assertIn(c["request"]["op"], ("search", "find", "scan", "profile", "folder_profile", "list_files"))
            self.assertTrue(set(c["request"]["scope"]) <= {"file", "path_prefix", "kind", "mtime_from", "mtime_to"})
            self.assertEqual(list(c["coverage"]), ["status", "files"], c["id"])
            if c["coverage"]["status"] == "incomplete":
                for item in c["coverage"]["files"]:
                    self.assertEqual(list(item), ["path", "why", "keys"])
                    self.assertIn(item["why"], ("unreadable", "too_large", "not_text", "no_time"))
            else:
                self.assertEqual((c["coverage"]["status"], c["coverage"]["files"]), ("complete", []))
            self.assertIsInstance(c["negative"], bool)
            for part in c["parts"]:
                self.assertTrue(part)
                for alt in part:
                    self.assertEqual(list(alt), ["path", "start_line", "end_line", "keys"], c["id"])
            by_family.setdefault(c["family"], []).append(c["id"])
        self.assertEqual(sorted(by_family), sorted(EXPECTED_COUNTS))
        self.assertEqual(sum(len(ids) for ids in by_family.values()), 58)
        for family, ids in by_family.items():
            self.assertEqual(len(ids), EXPECTED_COUNTS[family], family)
            self.assertEqual(ids, ["%s-%02d" % (family, i) for i in range(1, len(ids) + 1)])
            self.assertEqual(self.data["families"][family]["cases"], len(ids))
        for family in set(EXPECTED_COUNTS) - set(by_family):
            self.assertEqual(self.data["families"][family]["cases"], 0, family)

    def test_fifty_eight_cases_36_tuning_and_22_held_out(self):
        self.assertEqual(len(self.cases), 58)
        self.assertEqual(sum(1 for c in self.cases if c["split"] == "tuning"), 36)
        self.assertEqual(sum(1 for c in self.cases if c["split"] == "held_out"), 22)

    def test_the_split_is_the_rule(self):
        for family in {c["family"] for c in self.cases}:
            ids = sorted((c["id"] for c in self.cases if c["family"] == family),
                         key=lambda i: hashlib.sha256(i.encode("utf-8")).hexdigest())
            want = {i: ("held_out" if k >= len(ids) - 2 else "tuning") for k, i in enumerate(ids)}
            got = {c["id"]: c["split"] for c in self.cases if c["family"] == family}
            self.assertEqual(got, want, family)
            self.assertEqual(sum(1 for s in got.values() if s == "held_out"), 2, family)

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
            ("query", lambda c: c["request"].update(query=c["request"]["query"] + " x")),
            ("scope", lambda c: c["request"]["scope"].update(path_prefix="club/")),
            ("start_line", lambda c: c["parts"][0][0].update(start_line=c["parts"][0][0]["start_line"] + 1)),
            ("end_line", lambda c: c["parts"][0][0].update(end_line=c["parts"][0][0]["end_line"] + 1)),
            ("keys", lambda c: c["parts"][0][0]["keys"].append("x")),
            ("must_not_cite", lambda c: c["must_not_cite"].append("club/NOTES")),
            ("navigation", lambda c: c["navigation"].append("club/NOTES")),
            ("coverage", lambda c: c["coverage"].update(status="incomplete")),
            ("negative", lambda c: c.update(negative=True)),
        ):
            copy = json.loads(json.dumps(base))
            edit(copy)
            self.assertNotEqual(cases_mod.case_digest(copy), digest, field)
            edits.append(field)
        self.assertEqual(len(edits), 11)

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
        self.assertGreaterEqual(checked, 40)

    def test_must_not_cite_files_hold_the_query_words_and_are_not_answers(self):
        checked = 0
        for case in self.cases:
            answers = {alt["path"] for part in case["parts"] for alt in part}
            query = set(tokenize(case["request"]["query"]))
            for path in case["must_not_cite"]:
                self.assertNotIn(path, answers, case["id"])
                tokens = set(tokenize(disk_bytes(path).decode("utf-8")))
                self.assertTrue(query <= tokens, "%s: %s lacks %s" % (case["id"], path, sorted(query - tokens)))
                scope_file = case["request"]["scope"].get("file")
                if scope_file:
                    self.assertNotEqual(scope_file, path)
                checked += 1
            scope_file = case["request"]["scope"].get("file")
            if scope_file:
                self.assertIn(scope_file, answers, case["id"])
                self.assertTrue((FOLDER / scope_file).is_file(), case["id"])
        self.assertGreaterEqual(checked, 25)

    def test_a_case_cites_only_files_of_the_folder_in_the_form_the_generator_wrote(self):
        plan = WRITTEN.plan
        for case in self.cases:
            for path in ([alt["path"] for part in case["parts"] for alt in part] + case["navigation"]
                         + case["must_not_cite"] + [f["path"] for f in case["coverage"]["files"]]):
                self.assertIn(path, plan.mtimes, case["id"])  # exact string, not a normalized lookalike

    def test_one_file_cases_are_scoped_to_their_one_answer_file(self):
        mine = [c for c in self.cases if c["family"] == "one-file"]
        self.assertEqual(len(mine), 6)
        for c in mine:
            self.assertEqual(set(c["request"]["scope"]), {"file"})
            answers = {alt["path"] for part in c["parts"] for alt in part}
            self.assertEqual(answers, {c["request"]["scope"]["file"]}, c["id"])
            self.assertEqual(len(c["must_not_cite"]), 1, c["id"])
            self.assertEqual(os.path.dirname(c["must_not_cite"][0]), os.path.dirname(c["request"]["scope"]["file"]),
                             "a sibling")
            self.assertEqual(c["coverage"], {"status": "complete", "files": []})
            self.assertFalse(c["negative"])

    def test_two_scripts_cases(self):
        mine = [c for c in self.cases if c["family"] == "two-scripts"]
        self.assertEqual(len(mine), 5)
        tamil_named, latin, english_named = [], [], []
        for c in mine:
            path = c["parts"][0][0]["path"]
            query = c["request"]["query"]
            if TAMIL.search(path):
                (latin if not TAMIL.search(query) else tamil_named).append(c)
            else:
                english_named.append(c)
                self.assertTrue(TAMIL.search(query), c["id"])
                lines = own_lines(disk_bytes(path))
                for alt in c["parts"][0]:
                    self.assertTrue(TAMIL.search("\n".join(lines[alt["start_line"] - 1:alt["end_line"]])), c["id"])
        self.assertEqual((len(tamil_named), len(latin), len(english_named)), (2, 1, 2))
        # the Latin query: no file holds its words, as raw text or as analyzer tokens
        query = latin[0]["request"]["query"]
        self.assertFalse(TAMIL.search(query))
        every = {}
        for path, data in WRITTEN.plan.files.items():
            if path != gen.BIN_PATH:
                every[path] = data.decode("utf-8")
        every_tokens = set()
        for text in every.values():
            every_tokens |= set(tokenize(text))
        for word in query.split():
            self.assertFalse(any(word.lower() in text.lower() for text in every.values()), word)
            self.assertNotIn(word.lower(), every_tokens)
        # normalization forms, read from the strings, not from the file system
        other = 0
        for c in tamil_named:
            word = c["request"]["query"].split(" ")[0]
            self.assertEqual(cases_mod.TAMIL_QUERY_FORM[c["id"]], "NFC")
            self.assertEqual(word, unicodedata.normalize("NFC", word))
            name = c["parts"][0][0]["path"][len(gen.TAMIL_DIR):]
            same_form = name.startswith(word)
            if not same_form:
                self.assertTrue(name.startswith(unicodedata.normalize("NFD", word)))
                self.assertNotEqual(word, unicodedata.normalize("NFD", word))
                other += 1
        self.assertEqual(other, 1, "exactly one case asks by the other normalization form than the name on disk")

    def _family(self, family, n):
        mine = [c for c in self.cases if c["family"] == family]
        self.assertEqual(len(mine), n, family)
        return mine

    def test_path_prefix_cases(self):
        prefixes = []
        for c in self._family("path-prefix", 6):
            prefix = c["request"]["scope"]["path_prefix"]
            prefixes.append(prefix)
            self.assertEqual(set(c["request"]["scope"]), {"path_prefix"})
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
        self.assertEqual(sorted(prefixes), ["club/"] * 3 + ["home/"] * 3)

    def test_kind_cases(self):
        kinds = set()
        for c in self._family("kind", 5):
            kind = c["request"]["scope"]["kind"]
            kinds.add(kind)
            self.assertEqual(set(c["request"]["scope"]), {"kind"})
            self.assertIn(kind, profile_mod.KINDS)
            answers = sorted({alt["path"] for part in c["parts"] for alt in part})
            for path in answers:
                self.assertEqual(profile_mod.fields(path, WRITTEN.plan.files[path])["kind"], kind, path)
            self.assertEqual(len(c["must_not_cite"]), 1)
            for path in c["must_not_cite"]:
                self.assertNotEqual(profile_mod.fields(path, WRITTEN.plan.files[path])["kind"], kind, path)
            same_kind = [p for p in small_paths() if profile_mod.fields(p, WRITTEN.plan.files[p])["kind"] == kind]
            self.assertEqual(holders(c["request"]["query"], same_kind), answers, c["id"])
        self.assertEqual(len(kinds), 5)

    def test_time_range_cases(self):
        plan = WRITTEN.plan
        with_none = 0
        for c in self._family("time-range", 5):
            lo, hi = c["request"]["scope"]["mtime_from"], c["request"]["scope"]["mtime_to"]
            self.assertEqual(set(c["request"]["scope"]), {"mtime_from", "mtime_to"})
            self.assertTrue(lo < hi and lo % 86400 == 0 and (hi + 1) % 86400 == 0, "whole days of the plan's dates")
            inside, outside, none = [], [], []
            for path in holders(c["request"]["query"]):
                stamp = plan.mtimes[path]
                (none if stamp is None else inside if lo <= stamp <= hi else outside).append(path)
            answers = sorted({alt["path"] for part in c["parts"] for alt in part})
            self.assertEqual(inside, answers, c["id"])
            self.assertEqual(outside, sorted(c["must_not_cite"]), c["id"])
            self.assertTrue(inside and outside, c["id"])
            self.assertEqual(none, sorted(f["path"] for f in c["coverage"]["files"]), c["id"])
            self.assertEqual(c["coverage"]["status"], "incomplete" if none else "complete")
            for f in c["coverage"]["files"]:
                self.assertEqual(f["why"], "no_time")
                for key in f["keys"]:
                    self.assertIn(fold(key), fold(small_text(f["path"])))
            with_none += bool(none)
        self.assertGreaterEqual(with_none, 3)

    def test_name_against_body_cases(self):
        mine = self._family("name-vs-body", 6)
        self.assertEqual(list(self.data["checks"]), [c["id"] for c in mine])
        silent = [c for c in mine if c["negative"]]
        opposite = [c for c in mine if not c["negative"]]
        self.assertEqual((len(silent), len(opposite)), (3, 3))
        for c in mine:
            self.assertEqual(len(c["navigation"]), 1)
            path = c["navigation"][0]
            stem = os.path.basename(path).rsplit(".", 1)[0]
            self.assertTrue(set(tokenize(c["request"]["query"])) <= set(tokenize(stem)), "the name holds the words")
            body = fold(small_text(path))
            for key in self.data["checks"][c["id"]]["absent_keys"]:
                self.assertNotIn(fold(key), body, "%s: the body holds %r" % (c["id"], key))
            if c["negative"]:
                self.assertEqual((c["parts"], c["coverage"]), ([], {"status": "complete", "files": []}))
            else:
                self.assertEqual({alt["path"] for part in c["parts"] for alt in part}, {path})

    def test_literal_cases(self):
        for c in self._family("literal", 5):
            self.assertEqual(c["request"]["op"], "scan")
            literal = c["request"]["query"]
            answer = c["parts"][0][0]
            hits = raw_line_hits(literal)
            self.assertEqual(hits, [(answer["path"], answer["start_line"])], c["id"])
            line = small_text(answer["path"]).split("\n")[answer["start_line"] - 1]
            # a word search would split the literal, or never see it inside a longer word
            self.assertTrue(re.search(r"[^\w ]", literal) or literal not in set(tokenize(line)), c["id"])
            for path in c["must_not_cite"]:
                self.assertTrue(set(tokenize(literal)) <= tokens_of(path), c["id"])
                self.assertNotIn(fold(literal), fold(small_text(path)))

    def test_large_file_cases(self):
        which = {"large-file-01": (gen.LARGE_BOOKING, "first"), "large-file-02": (gen.LARGE_BOOKING, "mid"),
                 "large-file-03": (gen.LARGE_BOOKING, "last"), "large-file-04": (gen.LARGE_SENSOR, "edge")}
        for c in self._family("large-file", 4):
            path, mark = which[c["id"]]
            self.assertEqual(c["request"]["op"], "scan")
            self.assertEqual(c["request"]["scope"], {"file": path})
            self.assertEqual(c["coverage"], {"status": "complete", "files": []})
            alt = c["parts"][0][0]
            seen = large_scan(path)["marks"][mark][0]
            self.assertEqual((alt["path"], alt["start_line"], alt["end_line"]), (path, seen["line"], seen["line"]))
            for key in alt["keys"]:
                self.assertIn(key.encode("utf-8"), seen["text"].lower())
            self.assertEqual(fold(c["request"]["query"]).encode("utf-8") in seen["text"].lower(), True)

    def test_multi_source_cases(self):
        within = across = 0
        for c in self._family("multi-source", 6):
            self.assertEqual(len(c["parts"]), 2, c["id"])
            paths = [{alt["path"] for alt in part} for part in c["parts"]]
            within += paths[0] == paths[1] and len(paths[0]) == 1
            across += paths[0].isdisjoint(paths[1])
            total = 0
            for part in c["parts"]:
                sizes = []
                for alt in part:
                    lines = [ln for n, ln in enumerate(disk_lines(alt["path"]), 1)
                             if alt["start_line"] <= n <= alt["end_line"]]
                    sizes.append(len(("\n".join(lines) + "\n").encode("utf-8")))
                total += min(sizes)
            self.assertLess(total, 2000, c["id"])
        self.assertEqual((within, across), (3, 3))

    def test_incomplete_cases(self):
        readable_small = [p for p in small_paths() if p not in gen.UNREADABLE]
        whys = []
        for c in self._family("incomplete", 5):
            self.assertEqual((c["parts"], c["negative"], c["coverage"]["status"]), ([], False, "incomplete"))
            self.assertEqual(len(c["coverage"]["files"]), 1)
            entry = c["coverage"]["files"][0]
            path = entry["path"]
            whys.append(entry["why"])
            self.assertIn(path, c["navigation"])
            if entry["why"] == "unreadable":
                self.assertIn(path, WRITTEN.unreadable)
                self.assertEqual((FOLDER / path).stat().st_mode & 0o777, 0)
            elif entry["why"] == "too_large":
                self.assertGreater((FOLDER / path).stat().st_size, 10 * 1024 * 1024)
            else:
                self.assertEqual(entry["why"], "not_text")
                with permissions_restored():
                    self.assertIn(b"\x00", (FOLDER / path).read_bytes())
            keys = [fold(k).encode("utf-8") for k in entry["keys"]]
            with permissions_restored():
                if path in gen.LARGE:
                    self.assertEqual(stream_raw_hits(path, keys), set(keys), c["id"])
                else:
                    blob = (FOLDER / path).read_bytes().lower()
                    for key in keys:
                        self.assertIn(key, blob, c["id"])
            for other in readable_small:
                if other != path:
                    low = small_text(other).lower().encode("utf-8")
                    for key in keys:
                        self.assertNotIn(key, low, "%s: %s holds %r" % (c["id"], other, key))
            self.assertEqual(stream_raw_hits(gen.LARGE_SENSOR, keys), set(), c["id"])
        self.assertEqual(sorted(whys), ["not_text", "too_large", "too_large", "unreadable", "unreadable"])

    def test_negative_cases(self):
        needles = set()
        mine = self._family("negative", 5)
        for c in mine:
            self.assertEqual((c["parts"], c["negative"], c["coverage"]), ([], True, {"status": "complete", "files": []}))
            words = tokenize(c["request"]["query"])
            self.assertTrue(words)
            for word in words:
                needles.add(word.encode("utf-8"))
                for path in small_paths():
                    self.assertNotIn(word, tokens_of(path), "%s: %s holds %s" % (c["id"], path, word))
                    self.assertNotIn(word, fold(small_text(path)), "%s: %s holds the letters %s" % (c["id"], path, word))
        for path in gen.LARGE:
            self.assertEqual(stream_raw_hits(path, needles), set(), path)
        blob = WRITTEN.plan.files[gen.BIN_PATH].lower()
        for needle in needles:
            self.assertNotIn(needle, blob)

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
