"""The words for a second witness, the ranks below ten and the kinds of two different facts (S9-T31). Offline."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ladder"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import check_manifest  # noqa: E402
import common  # noqa: E402
import gen_corpus  # noqa: E402
import test_ladder_corpus as made  # noqa: E402  (its helpers; its test classes are not taken in by name)
import test_ladder_mends as mends  # noqa: E402
import test_ladder_stage as driven  # noqa: E402
import harness_check as hk  # noqa: E402
import harness_corpus as hc  # noqa: E402
import harness_report as hrep  # noqa: E402
import harness_stage as stage  # noqa: E402

OLD = ROOT / "benchmarks" / "ladder" / "1gb"


def place(path: str, line: int) -> hc.Place:
    return hc.Place(path, line, line, 0, 0)


def needle(identity: str, kind: str, places: list) -> hc.Needle:
    return hc.Needle(identity, kind, "q", tuple(places), "100MB", ())


def rows(*found) -> dict:
    """Kept results in the order given, each (path, line)."""
    return {"results": [[path, line, line, 1.0, ""] for path, line in found]}


def filler(number: int) -> list:
    return [("filler-%02d" % i, 1) for i in range(number)]


class Ranks(unittest.TestCase):
    """Part 1: the rank of the lower-ranked place, three outcomes, at each cut-off."""

    def table(self, kept: list, kind: str = "two_files") -> dict:
        made = needle("n", kind, [place("a", 5), place("b", 7)])
        return hk.two_places([made], {"n": rows(*kept)})[kind]

    def lower(self, table: dict, k: int) -> str:
        return next(word for word, n in table["lower_place"][str(k)].items() if n)

    def test_found_at_the_rank_of_the_later_place(self):
        table = self.table([("a", 5)] + filler(18) + [("b", 7)])  # ranks 1 and 20
        self.assertEqual([self.lower(table, k) for k in hk.CUTOFFS],
                         ["not among them"] * 3 + ["found"] * 3)
        self.assertEqual(table["at"]["10"], {"both witnesses found": 0, "a witness found": 1,
                                             "no witness found": 0})
        self.assertEqual(table["at"]["20"]["both witnesses found"], 1)

    def test_another_passage_of_the_file_only(self):
        table = self.table([("a", 5), ("b", 1)])
        self.assertEqual(self.lower(table, 1), "not among them")
        self.assertEqual(self.lower(table, 3), "another passage of the file only")
        self.assertEqual(self.lower(table, 50), "another passage of the file only")

    def test_not_among_them(self):
        table = self.table([("a", 5)] + filler(60) + [("b", 7)])  # past the fifty kept is still counted as kept
        self.assertEqual(self.lower(table, 50), "not among them")
        table = self.table([("z", 1)])
        self.assertEqual(table["at"]["50"]["no witness found"], 1)

    def test_every_cut_off_is_its_own(self):
        for rank, found in ((25, [False] * 4 + [True] * 2), (45, [False] * 5 + [True])):
            table = self.table([("a", 5)] + filler(rank - 2) + [("b", 7)])
            self.assertEqual([table["lower_place"][str(k)]["found"] == 1 for k in hk.CUTOFFS], found, rank)
            self.assertEqual([table["at"][str(k)]["both witnesses found"] == 1 for k in hk.CUTOFFS], found, rank)

    def test_another_passage_only_needs_the_file_of_every_place_not_held(self):
        table = self.table([("a", 1)])  # neither place held, and only the first one's file is there
        self.assertEqual(self.lower(table, 50), "not among them")

    def test_a_question_without_a_kept_answer_is_not_counted(self):
        self.assertEqual(hk.two_places([needle("n", "two_files", [place("a", 1), place("b", 1)])], {}), {})


class Tables(unittest.TestCase):
    """The rendered tables, row by row: the columns in the order of the cut-offs, each table under its own title."""

    def test_a_row_of_each_table_under_its_title_and_headings(self):
        needles, kept = [], {}
        for rank in (2, 3, 10, 20, 30, 50):  # the later place's rank; each cut-off then has its own count
            needles.append(needle("n%d" % rank, "two_files", [place("a", 5), place("b", 7)]))
            kept["n%d" % rank] = rows(("a", 5), *filler(rank - 2), ("b", 7))
        report = a_report()
        report["figures"]["two_places"] = {"way a": hk.two_places(needles, kept)}
        page = hrep.markdown(report)
        head = ("| way | kind | questions | outcome | first 1 | first 3 | first 10 | first 20 | first 30 | first 50 |\n"
                "|" + " --- |" * 10 + "\n")
        counts = "| 0 | 2 | 3 | 4 | 5 | 6 |\n"
        self.assertIn("### Places found\n\n" + head + "| way a | two_files | 6 | both witnesses found " + counts, page)
        self.assertIn("### Rank of the lower-ranked place\n\n" + head + "| way a | two_files | 6 | found " + counts,
                      page)


class CommandLine(unittest.TestCase):
    def test_the_generator_s_command_leaves_the_kinds_off(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "root"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = gen_corpus.main(["--root", str(root), "--init-root", "--target-bytes", "250000",
                                        "--scale", "200"])
            if code:
                self.skipTest("rule L4 refuses to write on a host this full")
            corpus = root / ("250000-seed%d" % gen_corpus.SEED)
            self.assertTrue(corpus.is_dir(), sorted(p.name for p in root.iterdir()))
            self.assertNotIn("two_facts", made.rows(corpus, "manifest.jsonl")[0])
            self.assertFalse([n for n in made.rows(corpus, "needles.jsonl") if n["kind"] in hc.FACT_KINDS])


class Words(unittest.TestCase):
    def test_the_load_row_names_places_and_never_part_or_whole(self):
        row = stage._load_row({"outcomes": {"whole": 3, "part": 2, "wrong": 1, "unjudged": 0},
                               "share_whole_by_deadline": 0.5})
        self.assertEqual(row["outcomes"], {"all_places": 3, "some_places": 2, "no_place": 1, "unjudged": 0})
        self.assertEqual(row["share_all_places_by_deadline"], 0.5)
        self.assertNotIn("share_whole_by_deadline", row)

    def test_the_words_of_each_sort(self):
        for sort, words in hk.WORDS.items():
            for word in words:
                self.assertNotRegex(word, r"\b(part|whole)\b", sort)
        self.assertEqual(hk.sort_of("two_files"), "witnesses")
        self.assertEqual(hk.sort_of("name"), "")

    def test_the_report_names_the_sorts_and_prints_the_words(self):
        report = a_report()
        self.assertEqual(hrep.validate(report), [])
        page = hrep.markdown(report)
        self.assertIn("Kinds of one fact said in two places (either place answers, so the words are witnesses): "
                      "two_files.", page)
        self.assertIn("a witness found", page)
        self.assertIn("another passage of the file only", page)
        self.assertIn("all places found and in time / offered", page)
        table = page.split("## Load", 1)[1].split("## Figures (not gates)", 1)[0]
        self.assertNotRegex(table, r"\| (part|whole) \|")

    def test_a_line_under_the_load_table_says_what_the_mixed_counts_hold(self):
        report = a_report()
        said = 'With kinds of both sorts in a load, "some places found" adds'
        self.assertNotIn(said, hrep.markdown(report))  # one sort only: nothing is added together
        report["figures"]["kinds_by_sort"]["facts"] = ["two_facts_one_name"]
        load = hrep.markdown(report).split("## Load", 1)[1].split("## Gates at zero", 1)[0]
        self.assertIn(said, load)

    def test_the_new_form_requires_its_new_fields(self):
        for name in ("two_places", "kinds_by_sort", "deep_answers"):
            report = a_report()
            del report["figures"][name]
            self.assertTrue(any(name in e for e in hrep.validate(report)), name)


class OlderReport(unittest.TestCase):
    """The report of the 1 GB stage is a record of the older form: still read, and rendered as it was."""

    def test_it_meets_its_form_and_renders_as_it_did(self):
        report = json.loads((OLD / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(hrep.validate(report), [])
        page = hrep.scrub_text(hrep.markdown(report)) + "\n"
        kept = (OLD / "report.md").read_text(encoding="utf-8")
        # The JSON was written with sorted keys, so rows of some tables stand in another order.
        self.assertEqual(sorted(page.splitlines()), sorted(kept.splitlines()))

    def test_the_older_form_is_not_held_to_the_newer(self):
        report = a_report()
        report["form"] = "ladder-report-v1"
        self.assertTrue(hrep.validate(report))


# The 500 KB stage at scale 200, seed of the stages, without the new kinds, as made by the code before them.
NEEDLES_WITHOUT = "bf7eb76b54a93f4a8b730cf90f95cf5e1fa5e0100edca11388b0c6c355c18b1f"
CORPUS_WITHOUT = "63ae8759b9528380bca4d909a632ccb3c2de20a0026a32876a1e9ff1596ea5da"
MANIFEST_LINES_WITHOUT = "b9e89b5454fb7c0fad00abe401759ac944ea0311020f24ccb264032e2be79b1d"


def make(folder: Path, two_facts: bool) -> dict:
    return gen_corpus.generate(folder, made.STAGE, scale=made.SCALE, commit="fixed", vocabulary=20_000,
                               two_facts=two_facts)


def files_of(folder: Path) -> dict:
    """path -> the lines of each eligible file."""
    listed = [r for r in made.rows(folder, "manifest.jsonl")[1:] if r["status"] == "eligible"]
    return {r["path"]: (folder / "corpus" / r["path"]).read_text().split("\n") for r in listed}


def stating(files: dict, subject: str, words: list) -> list:
    """A plain scan: (path, line number) of every line that holds the subject and all the words."""
    out = []
    for path, lines in files.items():
        for number, line in enumerate(lines, 1):
            held = set(re.findall(r"\w+", line.lower()))
            if subject.lower() in held and {w.lower() for w in words} <= held:
                out.append((path, number))
    return out


class Fixture(unittest.TestCase):
    """Part 2: the corpus with the kinds of two different facts, and ruling 1."""

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.top = Path(cls.temp.name)
        make(cls.top / "two", True)
        make(cls.top / "without", False)
        cls.needles = [n for n in made.rows(cls.top / "two", "needles.jsonl") if n["kind"] in hc.FACT_KINDS]
        cls.files = files_of(cls.top / "two")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_without_the_kinds_the_bytes_are_as_before(self):
        folder = self.top / "without"
        self.assertEqual(made.corpus_digest(folder), CORPUS_WITHOUT)
        self.assertEqual(hashlib.sha256((folder / "needles.jsonl").read_bytes()).hexdigest(), NEEDLES_WITHOUT)
        header, *lines = (folder / "manifest.jsonl").read_text().splitlines()
        # The header names the Python that made the corpus, so the other lines are held.
        self.assertEqual(hashlib.sha256("\n".join(lines).encode()).hexdigest(), MANIFEST_LINES_WITHOUT)
        self.assertNotIn("two_facts", json.loads(header))
        self.assertEqual(json.loads(header)["generator_version"], "ladder-corpus-1")

    def test_the_header_and_the_folder_s_name_say_the_kinds_are_on(self):
        header = made.rows(self.top / "two", "manifest.jsonl")[0]
        self.assertEqual((header["two_facts"], header["generator_version"]), (True, "ladder-corpus-1-two-facts"))
        self.assertEqual(gen_corpus.default_name("100MB", 7, two_facts=True), "100MB-seed7-twofacts")
        self.assertEqual(gen_corpus.default_name("100MB", 7), "100MB-seed7")

    def test_each_kind_is_planted_and_found_by_a_plain_scan(self):
        self.assertEqual({n["kind"] for n in self.needles}, set(hc.FACT_KINDS))
        for needle in self.needles:
            facts = {f["id"]: f for f in needle["facts"]}
            self.assertEqual(len(facts), 2)
            for place in needle["places"]:
                fact = facts[place["fact"]]
                # The one line in the corpus that states the fact is the place, and it holds its answer.
                self.assertEqual(stating(self.files, fact["subject"], fact["words"]),
                                 [(place["path"], place["first_line"])], needle["id"])
                line = self.files[place["path"]][place["first_line"] - 1]
                self.assertIn(fact["answer"], line)
                for other in facts.values():
                    if other is not fact and other["answer"]:
                        self.assertNotIn(other["answer"], line)
            self.assertEqual(len({p["path"] for p in needle["places"]}), len(needle["places"]))
            if needle["kind"] == "two_facts_one_missing":
                self.assertEqual((len(needle["places"]), facts["b"]["missing"]), (1, True))
                self.assertEqual(stating(self.files, facts["b"]["subject"], facts["b"]["words"]), [])
                # Its words are there, about other names.
                for place in needle["seen_in"]:
                    text = " ".join(self.files[place["path"]][place["first_line"] - 1:place["last_line"]]).lower()
                    self.assertTrue(all(w in text for w in facts["b"]["words"]))
            else:
                self.assertEqual(len(needle["places"]), 2)
                self.assertEqual(facts["a"]["subject"] == facts["b"]["subject"],
                                 needle["kind"] == "two_facts_one_name")

    def test_the_same_wording_stands_about_other_names(self):
        for words in (["ferry", "leaves", "pier"], ["captain", "ferry"], ["mends", "clock"], ["tends", "orchard"],
                      ["miller", "mill"], ["replaced", "water", "wheel", "mill"]):
            asked = {f["subject"] for n in self.needles for f in n["facts"]}
            about_others = [line for lines in self.files.values() for line in lines
                            if all(re.search(r"\b%s\b" % w, line) for w in words)
                            and not asked & set(re.findall(r"\w+", line))]
            self.assertTrue(about_others, words)

    def test_the_other_kinds_are_still_there_and_the_reader_reads_the_places(self):
        corpus = hc.read(self.top / "two" / "manifest.jsonl", self.top / "two" / "needles.jsonl")
        self.assertEqual({n.kind for n in corpus.needles}, set(hc.KINDS) | set(hc.FACT_KINDS))
        self.assertEqual(sum(f.bytes for f in corpus.eligible_files("100MB")), made.STAGE)
        report = check_manifest.check(self.top / "two")
        self.assertEqual(report.total(), 0, report.text())


class Refusals(unittest.TestCase):
    """The corpus's checker, each with a planted fault that it catches."""

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.top = Path(cls.temp.name)
        make(cls.top / "clean", True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.folder = self.top / self.id().rsplit(".", 1)[1]
        shutil.copytree(self.top / "clean", self.folder, copy_function=made.PlantedFaults.copy)
        self.needles = made.rows(self.folder, "needles.jsonl")

    def needle(self, kind: str) -> dict:
        return next(n for n in self.needles if n["kind"] == kind)

    def checked(self):
        made.write_rows(self.folder, "needles.jsonl", self.needles)
        return check_manifest.check(self.folder)

    def only(self, kind: str) -> None:
        report = self.checked()
        self.assertGreater(report.counts[kind], 0, report.text())
        self.assertEqual(report.total(), report.counts[kind], report.text())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(check_manifest.main([str(self.folder)]), 1)

    def test_a_place_that_holds_the_other_fact_s_answer(self):
        needle = self.needle("two_facts_one_name")
        needle["facts"][1]["answer"] = needle["facts"][1]["subject"]  # both lines name the ferry
        self.only("needle_other_fact")

    def test_a_place_that_does_not_hold_its_answer(self):
        self.needle("two_facts_two_names")["facts"][0]["answer"] = "Nobody"
        self.only("needle_answer")

    def plain_file(self, last: bool = False) -> tuple:
        """(manifest, row, position) of an eligible file that no needle names."""
        manifest = made.rows(self.folder, "manifest.jsonl")
        named = {p["path"] for n in self.needles for p in n["places"] + n.get("seen_in", []) + n.get("superseded", [])}
        found = [(i, r) for i, r in enumerate(manifest[1:]) if r["status"] == "eligible" and r["path"] not in named
                 and not r.get("duplicate_of") and r["bytes"] > 200]
        position, row = found[-1 if last else 0]
        return manifest, row, position

    def put(self, manifest: list, row: dict, data: bytes) -> None:
        """New bytes of the same size for a file, and its digest in the manifest."""
        self.assertEqual(len(data), row["bytes"])
        (self.folder / "corpus" / row["path"]).write_bytes(data)
        row["sha256"] = hashlib.sha256(data).hexdigest()
        made.write_rows(self.folder, "manifest.jsonl", manifest)

    def state(self, text: str, last: bool = False) -> int:
        """Write `text` over the start of a plain file; the file's position among the files."""
        manifest, row, position = self.plain_file(last)
        data = (self.folder / "corpus" / row["path"]).read_bytes()
        line = text.encode() + b"\n"
        self.put(manifest, row, line + data[len(line):])
        return position

    def change_line(self, place: dict, old: str, new: str) -> None:
        """In the place's line, `old` for `new` of the same length."""
        self.assertEqual(len(old), len(new))
        manifest = made.rows(self.folder, "manifest.jsonl")
        row = next(r for r in manifest[1:] if r["path"] == place["path"])
        data = (self.folder / "corpus" / row["path"]).read_bytes()
        span = data[place["first_byte"]:place["last_byte"] + 1]
        self.assertEqual(span.count(old.encode()), 1)
        self.put(manifest, row, data[:place["first_byte"]] + span.replace(old.encode(), new.encode())
                 + data[place["last_byte"] + 1:])

    def missing_subject(self) -> str:
        return self.needle("two_facts_one_missing")["facts"][1]["subject"]

    def test_a_missing_fact_that_a_file_states(self):
        self.state("Somebody replaced the water wheel of the %s mill." % self.missing_subject())
        self.only("needle_missing_stated")

    def test_a_missing_fact_stated_in_a_file_late_in_the_corpus(self):
        position = self.state("Somebody replaced the water wheel of the %s mill." % self.missing_subject(), last=True)
        self.assertGreater(position, 100)
        self.only("needle_missing_stated")

    def test_a_missing_fact_said_over_two_lines(self):
        self.state("Somebody replaced the water wheel\nat the %s mill." % self.missing_subject())
        self.only("needle_missing_stated")

    def test_a_missing_fact_stated_in_the_present_fact_s_own_line(self):
        self.needle("two_facts_one_missing")["facts"][1]["words"] = ["mill"]
        self.only("needle_missing_stated")

    def test_both_facts_of_a_question_in_one_file(self):
        manifest = made.rows(self.folder, "manifest.jsonl")
        for needle in (n for n in self.needles if n["kind"] == "two_facts_one_name"):
            first, second = needle["places"]
            line = (self.folder / "corpus" / second["path"]).read_bytes()[second["first_byte"]:second["last_byte"] + 1]
            row = next(r for r in manifest[1:] if r["path"] == first["path"])
            lines = (self.folder / "corpus" / first["path"]).read_bytes().split(b"\n")
            for number, old in enumerate(lines, 1):
                if number != first["first_line"] and len(old) >= len(line):
                    lines[number - 1] = line.ljust(len(old))
                    start = sum(len(x) + 1 for x in lines[:number - 1])
                    second.update(path=first["path"], first_line=number, last_line=number, first_byte=start,
                                  last_byte=start + len(old) - 1)
                    second_stage = row["stage"]
                    needle["stage"] = max(needle["stage"], second_stage, key=["100MB", "1GB", "10GB"].index)
                    self.put(manifest, row, b"\n".join(lines))
                    return self.only("needle_fact")
        self.fail("no file of a place has a line long enough")

    def test_a_place_whose_line_states_the_fact_about_another_name(self):
        needle = self.needle("two_facts_two_names")
        self.change_line(needle["places"][0], needle["facts"][0]["subject"], needle["facts"][1]["subject"])
        self.only("needle_fact")

    def test_a_question_of_one_name_with_two_subjects(self):
        needle = self.needle("two_facts_one_name")
        self.change_line(needle["places"][1], needle["facts"][1]["subject"], "Qaqaqaqa")
        needle["facts"][1]["subject"] = "Qaqaqaqa"
        self.only("needle_fact")

    def test_a_question_of_two_names_with_one_subject(self):
        needle = self.needle("two_facts_two_names")
        self.change_line(needle["places"][1], needle["facts"][1]["subject"], needle["facts"][0]["subject"])
        needle["facts"][1]["subject"] = needle["facts"][0]["subject"]
        self.only("needle_fact")

    def test_the_other_fact_s_answer_in_the_second_place(self):
        needle = self.needle("two_facts_one_name")
        needle["facts"][0]["answer"] = needle["facts"][0]["subject"]  # both lines name the ferry
        self.only("needle_other_fact")
        self.assertEqual(self.checked().counts["needle_other_fact"], 1)

    def test_a_missing_fact_whose_words_are_not_in_the_lines_listed(self):
        self.needle("two_facts_one_missing")["facts"][1]["words"].append("zeppelin")
        self.only("needle_words")

    def test_a_needle_that_lacks_a_place(self):
        del self.needle("two_facts_two_names")["places"][1]
        self.only("needle_fact")

    def test_a_missing_fact_in_a_kind_that_has_none(self):
        needle = self.needle("two_facts_one_name")
        needle["facts"][1]["missing"] = True
        del needle["places"][1]
        report = self.checked()
        self.assertGreater(report.counts["needle_fact"], 0, report.text())


class FactCounts(unittest.TestCase):
    def test_all_some_and_none_and_the_present_fact(self):
        one = needle("n", "two_facts_one_name", [place("a", 1), place("b", 1)])
        gone = needle("m", "two_facts_one_missing", [place("c", 1)])
        table = hk.two_places([one, gone], {"n": rows(("a", 1), ("x", 1), ("b", 1)), "m": rows(("x", 1))})
        self.assertEqual(table["two_facts_one_name"]["at"]["1"],
                         {"all facts found": 0, "some facts found": 1, "no fact found": 0})
        self.assertEqual(table["two_facts_one_name"]["at"]["3"]["all facts found"], 1)
        self.assertEqual(table["two_facts_one_name"]["lower_place"]["3"]["found"], 1)
        self.assertEqual(table["two_facts_one_missing"]["at"]["50"],
                         {"present fact found": 0, "present fact not found": 1})
        self.assertNotIn("lower_place", table["two_facts_one_missing"])

    def test_the_new_kinds_are_reported_and_not_gated(self):
        def check(kind, expected, found):
            return {"kind": kind, "expected": expected, "found_at": {"10": found}, "citations": 0,
                    "citation_unreadable": [], "label_leak": []}

        checks = [check("two_files", 2, 2), check("two_facts_one_name", 2, 2), check("two_facts_two_names", 2, 0),
                  check("two_facts_one_missing", 1, 0)]
        self.assertEqual(hk.gates_at_zero(checks)["expected_place_missing"], {"count": 0, "over": 1, "verdict": "pass"})
        self.assertEqual(hk.both_places(checks), {"answers": 1, "both": 1})

    def test_the_report_prints_the_words_of_the_facts(self):
        report = a_report()
        gone = needle("m", "two_facts_one_missing", [place("c", 1)])
        one = needle("n", "two_facts_one_name", [place("a", 1), place("b", 1)])
        report["figures"]["two_places"] = {"way a": hk.two_places([one, gone], {"n": rows(("a", 1)),
                                                                             "m": rows(("c", 1))})}
        report["figures"]["kinds_by_sort"] = {"witnesses": [], "facts": list(hc.FACT_KINDS)}
        page = hrep.markdown(report)
        self.assertIn("(both are needed, so the words are facts): two_facts_one_name, ", page)
        for words in ("all facts found", "some facts found", "no fact found", "present fact found",
                      "present fact not found"):
            self.assertIn("| %s |" % words, page)
        self.assertNotIn("| a witness found |", page)


class Driver(driven.Driven):
    """The driver with the kinds switched on, without an engine."""

    def test_the_setting_names_the_folder_and_holds_for_every_step(self):
        searchd = self.tmp / "searchd"
        searchd.write_text(driven.STAND_IN.format(python=sys.executable))
        searchd.chmod(0o755)
        lib = self.tmp / "lib"
        lib.write_text("no library is called by way b")
        self.corpus("two", "b", searchd, lib, "--two-facts")
        self.corpus("plain", "b", searchd, lib)
        self.assertTrue((self.root / ("100MB-seed%d-twofacts" % gen_corpus.SEED)).is_dir())
        self.assertTrue((self.root / ("100MB-seed%d" % gen_corpus.SEED)).is_dir())
        self.assertIn("takes no --two-facts", self.step("validate", "two", "--two-facts", ok=False))
        self.step("validate", "two")
        self.step("build", "two")
        self.step("report", "two")
        report = json.loads((self.root / "runs" / "two" / "report" / "report.json").read_text())
        self.assertEqual(report["corpus"]["generator_version"], "ladder-corpus-1-two-facts")
        self.assertEqual(report["figures"]["kinds_by_sort"], {"witnesses": ["two_files"],
                                                             "facts": sorted(hc.FACT_KINDS)})
        self.assertIn("--two-facts", report["commands"][0])
        # A corpus found under the name must be of the same choice.
        self.corpus("again", "b", searchd, lib, "--two-facts")
        self.assertFalse(json.loads((self.root / "runs" / "again" / "corpus.json").read_text())["made"])


@unittest.skipUnless(driven.SEARCHD.is_file() and driven.LIBRARY.is_file(),
                     "the engine is not built: searchd and the library are needed")
class Engine(driven.Driven):
    def test_ways_a_and_b_report_the_new_kinds(self):
        fast = ["--two-facts", "--oracle-per-kind", 1]
        for run, way in (("a", "a"), ("b", "b")):
            self.corpus(run, way, driven.SEARCHD, driven.LIBRARY, *fast)
            self.step("validate", run)
            self.step("build", run)
            self.step("check", run)
        self.step("report", "a", "--with", "b")
        report = json.loads((self.root / "runs" / "a" / "report" / "report.json").read_text())
        for way in ("way a", "way b"):
            tables = report["figures"]["two_places"][way]
            self.assertEqual(set(tables), {"two_files", *hc.FACT_KINDS})
            for kind, table in tables.items():
                for counts in table["at"].values():
                    self.assertEqual(sum(counts.values()), table["questions"], kind)


class DeepAnswers(unittest.TestCase):
    """Ruling 17: a result past the tenth is read back before it is given credit for a place."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        for name in ("a", "b"):
            (self.folder / name).write_text("".join("line %d of %s\n" % (i, name) for i in range(1, 11)))

    def result(self, path: str, line: int, content: str = None, end: int = None) -> dict:
        return {"path": path, "start_line": line, "end_line": end or line, "score": 1.0,
                "content": "line %d of %s" % (line, path) if content is None else content}

    def looked_at(self, eleventh: dict, eligible=("a", "b")) -> tuple:
        """The two places are a:5, found first, and b:7, cited by the result at rank 11."""
        results = [self.result("a", 5)] + [self.result("a", 1)] * 9 + [eleventh]
        marks = hk.marks_of(self.folder, results, {}, (), set(eligible))
        kept = {"n": {"results": hk.shape_of(results), "marks": marks}}
        made_needle = needle("n", "two_files", [place("a", 5), place("b", 7)])
        table = hk.two_places([made_needle], kept)["two_files"]
        return [table["at"][str(k)]["both witnesses found"] for k in (20, 30, 50)], table, hk.deep_answers(kept)

    def counted(self, deep: dict) -> dict:
        return {fault: deep[fault] for fault in hk.FAULTS if deep[fault]}

    def refused(self, eleventh: dict, fault: str, **more) -> None:
        found, table, deep = self.looked_at(eleventh, **more)
        self.assertEqual(found, [0, 0, 0])
        self.assertEqual(self.counted(deep), {fault: 1})
        self.assertEqual((deep["read_back"], deep["results"]), (True, 11))
        self.assertEqual(table["lower_place"]["50"]["not among them"], 1)

    def test_the_right_text_is_credited(self):
        found, _table, deep = self.looked_at(self.result("b", 7))
        self.assertEqual((found, self.counted(deep)), ([1, 1, 1], {}))

    def test_wrong_text_citing_the_right_lines(self):
        self.refused(self.result("b", 7, "line 8 of b"), "text_not_the_cited_lines")

    def test_an_empty_text(self):
        self.refused(self.result("b", 7, ""), "text_not_the_cited_lines")

    def test_a_path_that_is_not_in_the_manifest(self):
        self.refused(self.result("b", 7), "out_of_scope", eligible=("a",))

    def test_a_line_beyond_the_file_s_end(self):
        self.refused(self.result("b", 7, end=99), "not_readable")

    def test_a_result_that_fails_keeps_its_rank(self):
        results = ([self.result("a", 5)] + [self.result("a", 1)] * 3 + [self.result("a", 2, "wrong")]
                   + [self.result("a", 1)] * 15 + [self.result("b", 7)])  # the later place at rank 21
        kept = {"n": {"results": hk.shape_of(results),
                      "marks": hk.marks_of(self.folder, results, {}, (), {"a", "b"})}}
        table = hk.two_places([needle("n", "two_files", [place("a", 5), place("b", 7)])], kept)["two_files"]
        self.assertEqual([table["lower_place"][str(k)]["found"] for k in (20, 30)], [0, 1])

    def test_a_wrong_text_is_not_credited_for_the_missing_kind_either(self):
        asked = needle("n", "two_facts_one_missing", [place("b", 7)])
        for content, found in ((None, [1, 0]), ("line 8 of b", [0, 1])):
            results = [self.result("a", 1)] * 10 + [self.result("b", 7, content)]
            kept = {"n": {"results": hk.shape_of(results),
                          "marks": hk.marks_of(self.folder, results, {}, (), {"a", "b"})}}
            at = hk.two_places([asked], kept)["two_facts_one_missing"]["at"]["20"]
            self.assertEqual([at[word] for word in hk.PRESENT_WORDS], found, content)

    def test_the_report_s_line_says_of_which_questions_and_the_rule_only_for_a_way_read_back(self):
        rule = "A result that does not read back keeps its rank and gets no credit for a place."
        report = a_report()
        report["figures"]["two_places"] = {"way a": hk.two_places(
            [needle("n", "two_files", [place("a", 5), place("b", 7)])], {"n": rows(("a", 5))})}
        report["figures"]["exact_plan"] = {"way a: serve against the command line": {"compared": 7}}
        line = next(x for x in hrep.markdown(report).split("\n") if x.startswith("Way a: the 50-deep"))
        self.assertIn("results of the 7 questions no label guards (1 of them in the tables below)", line)
        self.assertIn(rule, line)

    def test_a_way_without_marks_is_not_given_the_rule(self):
        report = a_report()
        report["figures"]["deep_answers"] = {"way b": hk.deep_answers({"n": {}})}
        page = hrep.markdown(report)
        self.assertIn("Way b: the 50-deep answers, by place only, not read back.", page)
        self.assertNotIn("does not read back keeps its rank", page)

    def test_a_record_made_before_says_it_was_not_read_back(self):
        kept = {"n": {"results": [["a", 5, 5, 1.0, ""], ["b", 7, 7, 1.0, ""]]}}
        deep = hk.deep_answers(kept)
        self.assertEqual(deep, {"read_back": False, "note": "by place only, not read back"})
        report = a_report()
        report["figures"]["deep_answers"] = {"way b": deep}
        self.assertIn("Way b: the 50-deep answers, by place only, not read back.", hrep.markdown(report))


class CheckStep(driven.Driven):
    """The step `check` itself keeps the reading, through the driver with stand-ins for the engine."""

    def checked(self, run: str, past_ten=None) -> Path:
        searchd = self.tmp / "searchd"
        if not searchd.exists():
            searchd.write_text(driven.STAND_IN.format(python=sys.executable))
            searchd.chmod(0o755)
            (self.tmp / "lib").write_text("no library is called by way b")
        self.corpus(run, "b", searchd, self.tmp / "lib", "--two-facts")
        self.step("validate", run)
        self.step("build", run)

        class Engine(mends.Engine):
            def answer(self, question, labels=()):
                out = super().answer(question, labels)
                if past_ten:
                    results = out["results"]
                    results += (results[:1] or [past_ten]) * (10 - len(results)) + [past_ten]
                    return out
                out["results"].append({"path": "nowhere.md", "start_line": 1, "end_line": 1, "content": "x",
                                       "score": 0.1})
                return out

        engine = Engine(self.root)
        with mock.patch.object(mends.hd, "Serve", engine.serve), \
                mock.patch.object(mends.hd, "cli_query", engine.line), \
                mock.patch.object(mends.hd, "direct_search", engine.direct), \
                mock.patch.object(mends.hd, "mcp_one_call",
                                  lambda *a: {"initialized": True, "tool_call_answered": True}):
            self.step("check", run)
        return self.root / "runs" / run

    def reported(self, run: str) -> tuple:
        self.step("report", run)
        folder = self.root / "runs" / run / "report"
        return (json.loads((folder / "report.json").read_text())["figures"]["deep_answers"],
                (folder / "report.md").read_text())

    def test_the_marks_are_kept_beside_the_shapes_and_counted(self):
        kept = json.loads((self.checked("one") / "check.json").read_text())["plan_answers"]
        for entry in kept.values():
            self.assertEqual(len(entry["marks"]), len(entry["results"]))
            self.assertEqual((entry["marks"][-1], set(entry["marks"][:-1]) - {""}), ("out_of_scope", set()))
        deep, page = self.reported("one")
        self.assertEqual(deep["way b"]["out_of_scope"], len(kept))
        self.assertEqual((deep["way b"]["not_readable"], deep["way b"]["text_not_the_cited_lines"]), (0, 0))
        self.assertIn("out of scope %d," % len(kept), page)

    def test_a_control_file_cited_past_the_tenth_is_out_of_scope(self):
        searchd = self.tmp / "searchd"
        searchd.write_text(driven.STAND_IN.format(python=sys.executable))
        searchd.chmod(0o755)
        (self.tmp / "lib").write_text("no library is called by way b")
        self.corpus("first", "b", searchd, self.tmp / "lib", "--two-facts")
        top = next(p for p in self.root.iterdir() if (p / "needles.jsonl").is_file())
        control = "controls/over-the-limit.txt"  # listed in the manifest, readable text, not eligible
        listed = {row.get("path"): row.get("status") for row in made.rows(top, "manifest.jsonl")}
        self.assertEqual(listed[control], "over_limit")
        line = (top / "corpus" / control).read_text(encoding="utf-8").split("\n")[0].strip()
        run = self.checked("three", {"path": control, "start_line": 1, "end_line": 1, "content": line, "score": 0.1})
        for entry in json.loads((run / "check.json").read_text())["plan_answers"].values():
            self.assertEqual(entry["marks"][10], "out_of_scope")

    def test_a_run_without_marks_is_still_reported_and_says_so(self):
        run = self.checked("two")
        record = json.loads((run / "check.json").read_text())
        for entry in record["plan_answers"].values():
            del entry["marks"]
        (run / "check.json").write_text(json.dumps(record))  # in the test's own temporary root
        deep, page = self.reported("two")
        self.assertEqual(deep["way b"], {"read_back": False, "note": "by place only, not read back"})
        self.assertIn("by place only, not read back", page)


def a_report() -> dict:
    gate = {"count": 0, "over": 1, "verdict": "pass"}
    two = needle("n", "two_files", [place("a", 5), place("b", 7)])
    return {
        "form": "ladder-report-v2", "stage": "smoke", "mark": "smoke", "commands": ["x"], "commit": "0" * 40,
        "binaries": {"searchd_sha256": "1", "library_sha256": "2"},
        "machine": {"chip_class": "chip", "memory_bytes": 1, "os_version": "os", "compiler": "c",
                    "load_average_start": [1.0], "load_average_end": [1.0]},
        "corpus": {"seed": 1, "generator_version": "g", "manifest_sha256": "a", "needles_sha256": "b"},
        "counts": {k: 0 for k in ("files_offered", "bytes_offered", "files_indexed", "bytes_indexed",
                                  "files_waiting", "bytes_waiting", "files_left_out")} | {"left_out_by_reason": {}},
        "builds": [],
        "load": [{"arm": "x", "rate_per_second": 1, "seconds": 1, "clients": 1, "offered": 1,
                  "offered_with_an_answer": 1, "outcomes": {
                      "all_places": 0, "some_places": 1, "no_place": 0, "unjudged": 0, "refused": 0, "error": 0,
                      "too_late": 0, "never_sent": 0},
                  "share_in_time_by_due": 1.0, "share_all_places_by_deadline": 0.0,
                  "latency_s": {"p50": 1, "p95": 1, "p99": 1}, "problems": [], "deadline_s": 1}],
        "gates_at_zero": {k: dict(gate, ways=["a"]) if k == "label_leak" else gate for k in
                          ("expected_place_missing", "citation_unreadable", "label_leak",
                           "difference_from_exact_plan", "silently_missing_files")},
        "figures": {"both_places_in_first_ten": {"answers": 1, "both": 0},
                    "two_places": {"way a": hk.two_places([two], {"n": rows(("a", 5), ("b", 1))})},
                    "kinds_by_sort": {"witnesses": ["two_files"], "facts": []},
                    "deep_answers": {"way a": hk.deep_answers({"n": {"marks": [""]}})}},
        "controls": {}, "unmeasured": [],
        "plan_gates": [{"gate": "build", "verdict": "reported (no gate yet)", "why": "w"}]}


if __name__ == "__main__":
    unittest.main()
