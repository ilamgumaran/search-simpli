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
from src.search_platform.core import tokenize  # noqa: E402

CASES_JSON = ROOT / "fixtures" / "local-context" / "cases.json"
DIGESTS_JSON = ROOT / "fixtures" / "local-context" / "case-digests.json"

# The folder of seed 4417: every path, its bytes (a large file: its size and sha256) and its planned time.
PINNED_FOLDER_SHA256 = "3cc28295dfbee989b1d8c25898ec3fc9bb9fcce43711c57d8414c396ff2268f9"

CASE_KEYS = ["id", "family", "split", "question", "request", "parts", "navigation", "must_not_cite", "coverage",
             "negative"]
TOP_KEYS = ["schema", "version", "pack", "folder", "conventions", "families", "cases"]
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
        self.assertTrue(130 <= len(paths) <= 170, len(paths))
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
            self.assertEqual(set(marks), {"first", "mid", "last"} | ({"edge"} if edge else set()))
            self.assertEqual((marks["first"][0]["line"], marks["first"][0]["start"]), (1, 0))
            self.assertEqual((marks["last"][0]["line"], marks["last"][0]["end"]), (scan["lines"], want))
            mid = marks["mid"][0]
            self.assertTrue(mid["start"] <= want // 2 < mid["end"], (path, mid["start"], mid["end"]))
            if edge:
                seam = marks["edge"][0]
                self.assertTrue(seam["start"] < gen.EDGE_OFFSET < seam["end"] - 1, (seam["start"], seam["end"]))
                self.assertNotEqual(seam["line"], mid["line"])

    def test_a_sentinel_occurs_nowhere_else(self):
        words = set()
        for path in gen.LARGE:
            words |= set(large_scan(path)["words"].values())
        self.assertEqual(len(words), 7)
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
                    self.assertEqual(list(item), ["path", "why"])
                    self.assertIn(item["why"], ("unreadable", "too_large", "not_text", "no_time"))
            else:
                self.assertEqual((c["coverage"]["status"], c["coverage"]["files"]), ("complete", []))
            self.assertIsInstance(c["negative"], bool)
            for part in c["parts"]:
                self.assertTrue(part)
                for alt in part:
                    self.assertEqual(list(alt), ["path", "start_line", "end_line", "keys"], c["id"])
            by_family.setdefault(c["family"], []).append(c["id"])
        self.assertEqual(sorted(by_family), sorted(cases_mod.WRITTEN_FAMILIES))
        for family, ids in by_family.items():
            self.assertEqual(len(ids), EXPECTED_COUNTS[family], family)
            self.assertEqual(ids, ["%s-%02d" % (family, i) for i in range(1, len(ids) + 1)])
            self.assertEqual(self.data["families"][family]["cases"], len(ids))
        for family in set(EXPECTED_COUNTS) - set(by_family):
            self.assertEqual(self.data["families"][family]["cases"], 0, family)

    @unittest.skipUnless(set(cases_mod.WRITTEN_FAMILIES) == set(EXPECTED_COUNTS),
                         "the other nine families are written after the stop point")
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
        for case in self.cases:
            definition = defs[case["id"]]
            self.assertEqual(len(definition["parts"]), len(case["parts"]), case["id"])
            for part_def, part in zip(definition["parts"], case["parts"]):
                self.assertEqual(len(part_def), len(part), case["id"])
                for alt_def, alt in zip(part_def, part):
                    self.assertEqual(alt_def["path"], alt["path"])
                    lines = own_lines(disk_bytes(alt["path"]))
                    anchor = unicodedata.normalize("NFC", alt_def["anchor"])
                    hits = [n for n, line in enumerate(lines, 1) if anchor in unicodedata.normalize("NFC", line)]
                    self.assertEqual(len(hits), 1, "%s: anchor %r" % (case["id"], alt_def["anchor"]))
                    self.assertEqual(alt["start_line"], hits[0], case["id"])
                    if alt_def["end"] is None:
                        end = hits[0]
                    else:
                        needle = unicodedata.normalize("NFC", alt_def["end"])
                        end = next(n for n in range(hits[0], len(lines) + 1)
                                   if needle in unicodedata.normalize("NFC", lines[n - 1]))
                    self.assertEqual(alt["end_line"], end, case["id"])
                    self.assertLessEqual(alt["end_line"], len(lines))
                    text = fold("\n".join(lines[alt["start_line"] - 1:alt["end_line"]]))
                    self.assertTrue(alt["keys"], case["id"])
                    for key in alt["keys"]:
                        self.assertIn(fold(key), text, "%s: %s %d-%d" % (case["id"], alt["path"], alt["start_line"],
                                                                       alt["end_line"]))
                    checked += 1
        self.assertGreaterEqual(checked, 11)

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
        self.assertGreaterEqual(checked, 6)

    def test_a_case_cites_only_files_of_the_folder_in_the_form_the_generator_wrote(self):
        plan = WRITTEN.plan
        for case in self.cases:
            for path in [alt["path"] for part in case["parts"] for alt in part] + case["navigation"] + case["must_not_cite"]:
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
