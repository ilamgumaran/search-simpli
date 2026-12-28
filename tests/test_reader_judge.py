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

import local_context_score as scorer  # noqa: E402
import reader_arms as arms  # noqa: E402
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

    def test_rule_6_every_month_by_its_full_name(self):
        for number, name in enumerate(("January", "February", "March", "April", "May", "June", "July", "August",
                                       "September", "October", "November", "December"), 1):
            self.assertEqual(c("6 %s 2026" % name), "date:2026-%02d-06" % number, name)
            self.assertEqual(c("%s 2026" % name), "month:2026-%02d" % number, name)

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


class SixMends(unittest.TestCase):
    """The page's "Six mends, 27 December 2026": every row of its tables, in their order."""

    def rows(self, rows):
        for accepted, answers, held in rows:
            for answer in answers:
                with self.subTest(accepted=accepted, answer=answer):
                    self.assertEqual(holds(answer, accepted), held)

    def test_a_the_date_at_the_head_of_a_time_stamp(self):
        self.rows([
            ("2026-05-03", ["2026-05-03T09:14:02Z ERROR payment gateway timeout"], True),
            ("3 May", ["2026-05-03T09:14"], True),
            ("4 May", ["2026-05-03T09:14:02Z"], False),
            ("09:14", ["2026-05-03T09:14:02Z"], False),
            ("2026-05-03", ["2026-05-03T0914", "2026-05-03Tuesday"], False),
        ])

    def test_b_the_bytes_of_a_scan_hit(self):
        def passages(*lengths):
            hits = [{"path": "a", "line": n, "text": "x" * size} for n, size in enumerate(lengths, 1)]
            return arms.today_passages(scorer.scan_units({"hits": hits}, ""))

        self.assertEqual(len(passages(5899, 99)), 2)  # 5,900 and 100: 6,000
        self.assertEqual(len(passages(5899, 100, 0)), 1)  # 6,001: not taken, nor any after it

    def test_c_which_four_digits_are_a_year(self):
        self.rows([
            ("1250 pounds", ["6 May, 1250 pounds", "6 May 1250 pounds", "in May 1250 pounds",
                             "May 6, 1250 pounds"], True),
            ("6 May", ["6 May, 1250 pounds"], True),
            ("1950 pounds", ["6 May, 1950 pounds"], True),
            ("1950 pounds", ["6 May 1950 pounds", "May 6, 1950 pounds"], False),
            ("6 May 2026", ["6 May 2026", "May 6, 2026", "2026-05-06"], True),
            ("6 May", ["6 May, 2026"], True),
            ("6 May 2026", ["6 May, 2026"], False),
            ("May 2026", ["May, 2026"], False),
            ("6 May 1900", ["1900-05-06"], True),
            ("6 May 2099", ["2099-05-06"], True),
            ("6 May 1899", ["6 May 1899"], True),
            ("6 May 1899", ["1899-05-06"], False),
        ])
        self.assertEqual(c("6 May 20261"), "date:--05-06 20261")  # no digit directly after a year

    def test_c_a_sum_of_two_figures_is_unclear(self):
        r = judge.judge("ANSWER: 6 May, 1250 pounds or 1300 pounds", False, None,
                        [["6 May"], ["1300 pounds"]], [[], []], ["1250 pounds"])
        self.assertEqual((r["outcome"], r["unclear"]), (judge.UNCLEAR, "b"))

    def test_d_am_and_pm_with_stops(self):
        self.rows([
            ("9:30 pm", ["9:30 p.m."], True),
            ("9:30 am", ["9:30 p.m."], False),
            ("9:30", ["9:30 p.m."], False),
            ("9:30 am", ["9:30 a.m."], True),
            ("9 pm", ["9 p.m.", "9p.m.", "9 P.M., Farrow", "9 p.m"], True),
            ("noon", ["12 p.m."], True),
            ("midnight", ["12 a.m."], True),
            ("9 pm", ["9 p. m.", "9 p.m.x", "9 p.mx"], False),  # the last two: a letter directly follows
        ])
        self.assertEqual(c("at 9 p.m."), "at time:21:00")  # the last full stop goes with the word

    def test_e_the_citations_of_the_sources_line(self):
        for line, cited in (("[3] a/three.md, lines 1-9", [3]), ("[1] [2] [7]", [1, 2, 7]), ("1, 2", [1, 2]),
                            ("[1, 2]", [1, 2]), ("[1] [2, 3]", [1]), ("1 and [2]", [2]),
                            ("3 a/three.md, lines 1-9", [1, 3, 9])):
            with self.subTest(line=line):
                self.assertEqual(judge.read_reply("ANSWER: x\nSOURCES: " + line, 3, False).citations, cited)

    def test_f_a_part_of_a_larger_number(self):
        self.rows([
            ("sixty", ["one hundred and sixty", "one hundred sixty", "two thousand and sixty"], False),
            ("sixty", ["sixty thousand", "sixty-thousand", "60 thousand"], False),
            ("sixty", ["sixty-one"], False),
            ("sixty", ["sixty people", "one hundred, sixty", "sixty thousands", "thehundred 60"], True),
            ("sixty thousand", ["60 thousand"], True),
            ("one hundred and sixty", ["one hundred and sixty"], True),
            ("one hundred and sixty", ["160"], False),
            ("one hundred", ["one hundred and sixty"], True),
            ("twenty", ["twenty-first"], True),
            ("sixty", ["sixty million"], True),
        ])

    def test_f_a_part_of_a_longer_file_name(self):
        note, log = "f:a/note.txt", "f:a/error-2026-05.log"
        rasam = "f:home/ta/ரசம்.md"
        self.rows([
            (note, ["note.txt", "note", "a/note.txt, lines 2-2", "It is note.txt.", "/a/note.txt"], True),
            (note, ["note.txt:2"], True),
            (note, ["old-note.txt", "old_note.txt", "old.note.txt"], False),
            (note, ["note-2.txt", "note_2.txt", "note/2.txt"], False),
            (note, ["note.pdf", "note.txt.bak"], False),
            (note, ["b/other/note.txt", "b/a/note.txt"], False),
            (log, ["error-2026-05-03.log"], False),
            ("f:club/logs/web/error-2026-05.log", ["web/error-2026-05.log"], True),
            (note, ["note.txt—the second line", "note.txt-old"], True),
            (note, ["note—the second line"], False),
            (note, ["old note.txt", "note 2.txt"], True),
            (rasam, ["ரசம்என"], True),
            (rasam, ["ரசம்-2.md", "ரசம்.pdf"], False),
            ("f:a/.env", ["a/other.txt"], False),
        ])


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

    def test_a_passage_of_another_file_or_one_that_ends_too_early_does_not_support(self):
        place = [[{"path": "shed/kiln.md", "start_line": 3, "end_line": 4}]]
        for passage in (Passage("shed/other.md", 3, 4, "x"), Passage("shed/kiln.md", 3, 3, "x")):
            r = judge.judge("ANSWER: 6 May\nSOURCES: [1]", False, [passage], [["6 May"]], place, [])
            self.assertEqual((r["supported"], r["idle"]), (False, [1]), passage)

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
