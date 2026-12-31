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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ladder"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import check_manifest  # noqa: E402
import common  # noqa: E402
import gen_corpus  # noqa: E402
import test_ladder_corpus as made  # noqa: E402  (its helpers; its test classes are not taken in by name)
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

    def test_a_question_without_a_kept_answer_is_not_counted(self):
        self.assertEqual(hk.two_places([needle("n", "two_files", [place("a", 1), place("b", 1)])], {}), {})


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
        for name in ("two_places", "kinds_by_sort"):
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

    def test_a_missing_fact_that_a_file_states(self):
        needle = self.needle("two_facts_one_missing")
        subject = needle["facts"][1]["subject"]
        manifest = made.rows(self.folder, "manifest.jsonl")
        named = {p["path"] for n in self.needles for p in n["places"] + n.get("seen_in", [])}
        row = next(r for r in manifest[1:] if r["status"] == "eligible" and r["path"] not in named
                   and not r.get("duplicate_of"))
        path = self.folder / "corpus" / row["path"]
        data = path.read_bytes()
        line = b"Somebody replaced the water wheel of the %s mill.\n" % subject.encode()
        path.write_bytes(line + data[len(line):])  # the same size
        row["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        made.write_rows(self.folder, "manifest.jsonl", manifest)
        self.only("needle_missing_stated")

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
                    "kinds_by_sort": {"witnesses": ["two_files"], "facts": []}},
        "controls": {}, "unmeasured": [],
        "plan_gates": [{"gate": "build", "verdict": "reported (no gate yet)", "why": "w"}]}


if __name__ == "__main__":
    unittest.main()
