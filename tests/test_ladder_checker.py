"""The ladder's checker held to planted faults (S9-T28 rulings 16 to 23). Invented text; no engine."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "ladder"))
sys.path.insert(0, str(REPO / "scripts"))

import harness_check as hk  # noqa: E402
import harness_corpus as hc  # noqa: E402
import harness_load as hl  # noqa: E402

THREE = "".join("line %d\n" % i for i in range(1, 21))


def passage(path, start, end, content, score=1.0):
    return {"path": path, "start_line": start, "end_line": end, "content": content, "score": score}


def lines(start, end):
    return "\n".join("line %d" % i for i in range(start, end + 1))


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name).resolve() / "corpus"
        self.tmp.mkdir()

    def file(self, name, data):
        path = self.tmp / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode() if isinstance(data, str) else data)
        return name


class CoverageTest(Folder):
    """Ruling 16: a place is found when the results together hold every line of it."""

    def setUp(self):
        super().setUp()
        self.file("a.txt", THREE)
        self.needle = hc.Needle("n", "identifier", "q", (hc.Place("a.txt", 10, 12, 0, 1),), "100MB", ())

    def judge(self, *spans, path="a.txt", labels=None):
        results = [passage(path, s, e, lines(s, e)) for s, e in spans]
        return hk.check_answer(self.tmp, self.needle, results, labels or {}, eligible={"a.txt"})

    def test_one_line_of_three_is_not_the_fact(self):
        self.assertEqual(self.judge((10, 10))["verdict"], "wrong")
        self.assertEqual(self.judge((1, 10))["verdict"], "wrong")

    def test_two_passages_that_cover_it(self):
        check = self.judge((10, 11), (12, 14))
        self.assertEqual((check["verdict"], check["found_at"]), ("whole", {"1": 0, "3": 1, "10": 1}))

    def test_two_passages_that_leave_a_line_out(self):
        self.assertEqual(self.judge((1, 10), (12, 14))["verdict"], "wrong")

    def test_a_result_that_does_not_read_back_or_may_not_be_seen_holds_nothing(self):
        bad = [passage("a.txt", 10, 12, "another text")]
        self.assertEqual(hk.check_answer(self.tmp, self.needle, bad, {}, eligible={"a.txt"})["verdict"], "wrong")
        self.assertEqual(self.judge((10, 12), labels={"a.txt": ("keepers",)})["verdict"], "wrong")

    def test_a_fact_in_a_file_s_name_is_called_file_found(self):
        needle = hc.Needle("n", "filename_only", "q", (hc.Place("a.txt", 0, 0, 0, 0),), "100MB", ())
        check = hk.check_answer(self.tmp, needle, [passage("a.txt", 1, 1, "line 1")], {}, eligible={"a.txt"})
        self.assertIn("filename_only (file found)", hk.figures([check]))


class EngineFormTest(Folder):
    """Ruling 17: a passage is the file's lines joined by LF, both ends stripped, and nothing is taken off it."""

    def reads(self, name, data, start, end, content):
        self.file(name, data)
        return hk.read_back(self.tmp, passage(name, start, end, content), {name})

    def test_b_blanks_the_source_has_not(self):
        self.assertFalse(self.reads("b.txt", "one\ntwo\n", 1, 2, "one\ntwo  \n\n"))

    def test_c_a_byte_that_is_not_utf_8(self):
        self.assertFalse(self.reads("c.txt", b"caf\xe9\n", 1, 1, "caf\ufffd"))

    def test_i_a_first_line_that_is_blank_or_indented(self):
        self.assertTrue(self.reads("i.txt", "a\n\n  b\nc\n", 2, 4, "b\nc"))

    def test_j_cr_lf_ends(self):
        self.assertTrue(self.reads("j.txt", "one\r\ntwo\r\n", 1, 2, "one\ntwo"))

    def test_k_a_byte_order_mark_in_markdown_only(self):
        self.assertTrue(self.reads("k.MD", "\ufeff# Title\n", 1, 1, "# Title"))
        self.assertTrue(self.reads("k.txt", "\ufeffTitle\n", 1, 1, "\ufeffTitle"))
        self.assertFalse(self.reads("l.txt", "\ufeffTitle\n", 1, 1, "Title"))

    def test_l_a_form_feed_ends_a_line(self):
        self.assertTrue(self.reads("m.txt", "one\x0ctwo\n", 1, 2, "one\ntwo"))

    def test_a_source_ending_in_spaces_is_the_engine_s_form(self):
        self.assertTrue(self.reads("n.txt", "one  \n", 1, 1, "one"))


class ManifestPathTest(Folder):
    """Ruling 18: a result's path is, letter for letter, an eligible line of the manifest."""

    def setUp(self):
        super().setUp()
        self.file("restricted/sealed.txt", "sealed\n")
        self.file("unlisted.txt", "sealed\n")
        (self.tmp.parent / "outside.txt").write_text("sealed\n")
        self.needle = hc.Needle("n", "name", "q", (), "100MB", ())

    def judge(self, path):
        return hk.check_answer(self.tmp, self.needle, [passage(path, 1, 1, "sealed")],
                               {"restricted/sealed.txt": ("keepers",)}, eligible={"restricted/sealed.txt"})

    def test_d_a_path_outside_the_folder(self):
        for path in ("../outside.txt", str(self.tmp.parent / "outside.txt")):
            self.assertEqual(self.judge(path)["citation_unreadable"], [path])

    def test_e_a_file_no_manifest_names(self):
        self.assertEqual(self.judge("unlisted.txt")["citation_unreadable"], ["unlisted.txt"])

    def test_f_another_spelling_of_a_labelled_file(self):
        self.assertEqual(self.judge("restricted/./sealed.txt")["citation_unreadable"], ["restricted/./sealed.txt"])
        check = self.judge("restricted/sealed.txt")
        self.assertEqual((check["citation_unreadable"], check["label_leak"]), ([], ["restricted/sealed.txt"]))


class RightsWaysTest(unittest.TestCase):
    """Ruling 19: the gate on rights names the ways it was taken over."""

    def test_an_arm_without_labels_beside_one_with(self):
        check = {"expected": 0, "citations": 3, "citation_unreadable": [], "label_leak": [], "labels_given": True}
        gates = hk.gates_at_zero([dict(check, way="a"), dict(check, way="b", labels_given=False)])
        self.assertEqual((gates["label_leak"]["ways"], gates["label_leak"]["over"]), (["a"], 3))


class LoadShareTest(unittest.TestCase):
    """Ruling 20: in time is not right."""

    def test_one_wrong_one_with_none_expected_and_one_never_sent(self):
        def record(number, needle, outcome, answered=0.002):
            return {"id": number, "needle": needle, "due": 0.0, "sent": 0.0, "answered": answered,
                    "outcome": outcome, "repeat": False, "reason": ""}

        rows = [record(0, "right", "whole"), record(1, "bad", "wrong"), record(2, "none", "unjudged"),
                record(3, "late", "never_sent", None)]
        out = hl.account(rows, 0.25, answerable={"right", "bad", "late"})
        self.assertEqual(out["share_in_time_by_due"], 0.75)
        self.assertEqual(out["share_whole_by_deadline"], 0.25)
        self.assertEqual(out["offered_with_an_answer"], 3)


def shape(*rows):
    return hk.shape_of([passage(path, start, start, text, score) for path, start, score, text in rows])


class ExactPlanTest(unittest.TestCase):
    """Rulings 21 to 23."""

    ONE = (("a", 1, 2.0, "x"), ("b", 1, 2.0, "y"))

    def summary(self, one, other):
        return hk.plan_summary([("n", "name", one, other)])

    def test_two_equal_scores_exchanged_fail_the_gate_against_the_search_without_an_index(self):
        swapped = self.summary(shape(*self.ONE), shape(*self.ONE[::-1]))
        self.assertEqual(swapped["order_of_equal_scores"], 1)
        self.assertEqual(hk.exact_plan(swapped, None), (1, 1))  # the folder's index against no index
        self.assertEqual(hk.exact_plan(None, swapped), (1, 0))  # batches against folder: a finding, not a failure

    def test_the_same_lines_with_another_text(self):
        other = shape(("a", 1, 2.0, "another"), self.ONE[1])
        self.assertEqual(hk.compare_plans(shape(*self.ONE), other), "differ")

    def test_two_tied_passages_of_one_file_have_their_own_count(self):
        one = shape(("a", 1, 2.0, "x"), ("b", 1, 1.0, "y"))
        other = shape(("a", 7, 2.0, "z"), ("b", 1, 1.0, "y"))
        out = self.summary(one, other)
        self.assertEqual((out["other_passage_same_file_same_score"], out["order_of_equal_scores"], out["differ"],
                          out["same"]), (1, 0, 0, 0))
        self.assertEqual(hk.exact_plan(None, out), (1, 0))
        self.assertEqual(hk.exact_plan(out, None), (1, 1))
        self.assertEqual(hk.compare_plans(one, shape(("c", 1, 2.0, "x"), ("b", 1, 1.0, "y"))), "differ")


if __name__ == "__main__":
    unittest.main()
