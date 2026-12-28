"""The judge of the reader harness (scripts/reader/): every rule of "Making two texts comparable" and "Does the
answer hold a form?" with a case that meets it and one that does not, the thirteen examples of the registration
page, and the outcomes. No model and no engine."""

from __future__ import annotations

import sys
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "reader"))
sys.path.insert(0, str(ROOT / "scripts"))

import reader_checks as checks  # noqa: E402
import reader_judge as judge  # noqa: E402
import reader_page as page_mod  # noqa: E402
from reader_arms import Passage  # noqa: E402

c = judge.comparable
holds = judge.holds


class Comparable(unittest.TestCase):
    def test_rule_1_nfc_then_case_folded(self):
        self.assertEqual(c("B12"), "b12")
        self.assertEqual(c(unicodedata.normalize("NFD", "கொள்ளு CAFÉ")), unicodedata.normalize("NFC", "கொள்ளு café"))
        self.assertNotEqual(c("B12"), c("B13"))

    def test_rule_2_quotes_dashes_marks_spaces(self):
        self.assertEqual(c("**Don’t**  `go`\n“now” a–b—c−d"), "don't go \"now\" a-b-c-d")
        self.assertEqual(c("a_b (x)"), "a_b (x)")  # nothing else is dropped

    def test_rule_3_digits_of_any_script(self):
        self.assertEqual(c("௫ ௧௨"), "5 12")
        self.assertEqual(c("½ Ⅳ"), "½ ⅳ")  # not decimal digits

    def test_rule_4_comma_before_exactly_three_digits(self):
        self.assertEqual(c("6,400 and 1,000,000"), "6400 and 1000000")
        self.assertEqual(c("6,40 and 6,4000 and 6, 400"), "6,40 and 6,4000 and 6, 400")

    def test_rule_5_number_words(self):
        self.assertEqual(c("sixty boats, seventeen, zero, ninety-nine, twenty one"), "60 boats, 17, 0, 99, 21")
        self.assertEqual(c("someone often hundred"), "someone often hundred")

    def test_rule_6_dates(self):
        for text in ("6 May 2026", "6th of May 2026", "May 6, 2026", "2026-05-06", "6th May 2026"):
            self.assertEqual(c(text), "date:2026-05-06", text)
        for text in ("6 May", "May 6th", "6th of May"):
            self.assertEqual(c(text), "date:--05-06", text)
        self.assertEqual(c("2 Sept 2026"), "date:2026-09-02")
        self.assertEqual(c("14 Apr"), "date:--04-14")
        self.assertEqual(c("May 2026"), "month:2026-05")
        self.assertEqual(c("2026-05-06T09:14:02Z"), "date:2026-05-06t09:14:02z")  # the stamp's time stays
        self.assertEqual(c("6/5/2026"), "6/5/2026")  # not read as a date
        self.assertEqual(c("12 pounds, 40 May-flies"), "12 pounds, 40 may-flies")
        self.assertEqual(c("32 May"), "32 may")

    def test_rule_7_times(self):
        for text, want in (("9:30", "time:09:30"), ("9:30 pm", "time:21:30"), ("9 pm", "time:21:00"),
                           ("12 am", "time:00:00"), ("noon", "time:12:00"), ("midnight", "time:00:00"),
                           ("21:30", "time:21:30")):
            self.assertEqual(c(text), want, text)
        self.assertEqual(c("a ratio 3:100, 25:99, afternoon"), "a ratio 3:100, 25:99, afternoon")


class Holds(unittest.TestCase):
    def test_a_form_stands_as_a_whole(self):
        self.assertTrue(holds("the berth is B12.", "b12"))
        self.assertFalse(holds("berth AB12", "B12"))
        self.assertFalse(holds("berth B123", "B12"))

    def test_no_vowel_sign_directly_before_or_after(self):
        self.assertFalse(holds("b12\u0bbe", "B12"))  # a vowel sign (a combining mark) after
        self.assertFalse(holds("\u0bbeb12", "B12"))  # and before
        self.assertTrue(holds("the b12, open", "B12"))

    def test_no_digit_joined_by_point_comma_or_colon(self):
        for answer in ("4.6350", "6350.5", "6350:5", "2:6350"):
            self.assertFalse(holds(answer, "6350"), answer)
        self.assertTrue(holds("code 6350.", "6350"))
        self.assertTrue(holds("6350, then 2", "6350"))

    def test_a_day_without_a_year_is_held_by_any_year(self):
        self.assertTrue(holds("on 6 May 2026", "6 May"))
        self.assertTrue(holds("on 6 May", "6 May"))
        self.assertFalse(holds("on 16 May 2026", "6 May"))
        self.assertFalse(holds("on 6 May", "6 May 2026"))

    def test_anything_may_follow_a_tamil_ending(self):
        self.assertTrue(holds("வெள்ளிக்கிழமையில் வருவார்", "வெள்ளிக்கிழமை"))
        self.assertFalse(holds("அவெள்ளிக்கிழமை", "வெள்ளிக்கிழமை"))  # before it, the condition stays
        self.assertFalse(holds("Fridayish", "Friday"))

    def test_a_side_that_is_no_letter_or_digit_has_no_condition(self):
        self.assertTrue(holds("cost£180", "£180"))
        self.assertFalse(holds("£1800", "£180"))

    def test_a_files_name_with_or_without_folder_and_ending(self):
        form = "f:club/logs/web/error-2026-05.log"
        for answer in ("club/logs/web/error-2026-05.log", "error-2026-05.log", "club/logs/web/error-2026-05",
                       "the file error-2026-05"):
            self.assertTrue(holds(answer, form), answer)
        self.assertFalse(holds("error-2026-06.log", form))
        self.assertFalse(holds("myerror-2026-05.log", form))


class Examples(unittest.TestCase):
    def test_the_thirteen_examples_come_out_as_printed(self):
        page = page_mod.read_page()
        examples = page_mod.judge_examples(page)
        self.assertEqual(len(examples), 13)
        for e in examples:
            self.assertEqual(checks.judge_example(e), e["outcome"], e["reply"])


class Outcomes(unittest.TestCase):
    PASSAGES = [Passage("shed/kiln.md", 3, 3, "x"), Passage("shed/keys.csv", 5, 5, "y")]
    PLACES = [[{"path": "shed/kiln.md", "start_line": 3, "end_line": 3}]]

    def judged(self, reply, facts, wrong=(), at_limit=False, passages="default"):
        passages = self.PASSAGES if passages == "default" else passages
        return judge.judge(reply, at_limit, passages, facts, self.PLACES if facts else [], list(wrong))

    def test_failed_unreadable_limit_and_empty(self):
        self.assertEqual(self.judged(None, [["6 May"]])["outcome"], judge.FAILED)
        self.assertEqual(self.judged("ANSWER: 6 May", [["6 May"]], at_limit=True)["outcome"], judge.UNREADABLE)
        self.assertEqual(self.judged("ANSWER:  \nSOURCES: [1]", [["6 May"]])["outcome"], judge.UNREADABLE)
        self.assertEqual(self.judged("", [])["outcome"], judge.UNREADABLE)
        self.assertEqual(self.judged("I do not know.", [["6 May"]])["outcome"], judge.IDK)
        self.assertEqual(self.judged("ANSWER: I don’t know", [])["outcome"], judge.IDK)

    def test_lines_after_the_answer_are_joined_and_nothing_after_sources_is_read(self):
        r = self.judged("ANSWER: the sixth of\nMay\nSOURCES: [1]\n9 9", [["May"]])
        self.assertEqual((r["answer"], r["citations"]), ("the sixth of May", [1]))

    def test_a_bracket_that_is_no_handed_number_stays_in_the_answer(self):
        r = self.judged("ANSWER: 6 May [1] [9]", [["6 May"]])
        self.assertEqual((r["answer"], r["citations"]), ("6 May  [9]", [1]))

    def test_unclear_d_and_e(self):
        long = "ANSWER: 6 May " + "and so on " * 25 + "\nSOURCES: [1]"
        self.assertEqual(self.judged(long, [["6 May"]])["unclear"], "d")
        self.assertEqual(self.judged("ANSWER: ஜூன்", [["6 May"]])["unclear"], "e")
        self.assertEqual(self.judged("ANSWER: June", [["ஜூன்"]])["unclear"], "e")
        self.assertEqual(self.judged("ANSWER: June", [["6 May"]])["outcome"], judge.WRONG)

    def test_a_negation_the_accepted_answer_has_is_not_unclear(self):
        self.assertEqual(self.judged("ANSWER: no longer open", [["no longer open"]])["outcome"], judge.CORRECT)
        self.assertEqual(self.judged("ANSWER: it isn't 6 May", [["6 May"]])["unclear"], "c")

    def test_supported_needs_a_passage_holding_the_whole_place(self):
        wide = [[{"path": "shed/kiln.md", "start_line": 2, "end_line": 3}]]
        r = judge.judge("ANSWER: 6 May\nSOURCES: [1]", False, self.PASSAGES, [["6 May"]], wide, [])
        self.assertEqual((r["supported"], r["idle"]), (False, [1]))
        r = self.judged("ANSWER: 6 May\nSOURCES: [1] [2] [3]", [["6 May"]])
        self.assertEqual((r["supported"], r["idle"]), (True, [2, 3]))

    def test_the_arm_alone_is_never_supported(self):
        r = self.judged("ANSWER: 6 May\nSOURCES: [1]", [["6 May"]], passages=None)
        self.assertEqual((r["outcome"], r["supported"], r["idle"]), (judge.CORRECT, False, []))

    def test_two_facts_in_one_part_share_its_places(self):
        self.assertEqual(judge.fact_places([[1]], 2), [[1], [1]])
        self.assertEqual(judge.fact_places([[1], [2]], 2), [[1], [2]])
        with self.assertRaises(ValueError):
            judge.fact_places([[1], [2]], 3)


if __name__ == "__main__":
    unittest.main()
