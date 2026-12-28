"""The words for a second witness, the ranks below ten and the kinds of two different facts (S9-T31). Offline."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ladder"))
sys.path.insert(0, str(ROOT / "scripts"))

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
