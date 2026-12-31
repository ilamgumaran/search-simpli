"""S8-T72: `scripts/research/build_memory_model.py`, its arithmetic on a tiny index added up by hand.

The tiny index has 10 files, 1,000 bytes of text, 100 passages (400 bytes of them cut by lines, 700 by headings), 200 words
in place, 20 different ones (100 bytes), 150 postings. Its lexical section: lengths 100, dictionary 50, coded 60, places 70,
offsets 80, head 88: 448. Its documents 1,200, its small sections 40: 1,688 together.

By hand, with round numbers for the process (0), a file (5 read, 3 in lists), a passage's record (10), its id (2), a number (1),
a name (4), a rank pair (2), a term (6), a posting (2), a word's number (1), a pair (2) and a first list of 200 entries,
so that no list is outgrown:

- held through a build: text 1,000 + files 80 + copies 400 + records 1,000 + ids and lengths 300 + words 100 = 2,880
- words sorted: 2,880 + 3 x 200 + offsets 80 + (4 + 4) x 20 = 3,720
- the index in memory: 2 x 150 + 6 x 20 + 70 + 80 = 570
- lists made: 2,880 + 2 x 200 + 80 + 6 x 20 + 570 + 70 = 4,120
- lexical section made: 2,880 + 570 + 1,200 + 448 + 100 + 60 + 50 = 5,308
- published: 2,880 + 570 + 1,688 + the small sections once more 40 + names 1 x 10 = 5,188
"""

import importlib.util
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f"research_{name}", REPO / "scripts" / "research" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module                 # a dataclass looks its module up there
    spec.loader.exec_module(module)
    return module


model = _load("build_memory_model")

TINY = model.Stage("tiny", 1_000, 10, 100, 400, 700, 200, 20, 100, 150, 100, 50, 60, 70, 80, 1_200, 40)
BY_HAND = {"PROCESS": 0, "FILE_READ": 5, "FILE_LISTS": 3, "DOCUMENT": 10, "HEX_ID": 2, "NUMBER": 1, "NAME": 4, "RANKS": 2,
           "TERM": 6, "POSTING": 2, "WORD_ID": 1, "PAIR": 2, "FIRST_LIST": 200, "SOURCE": 4, "TOKEN": 8, "FILE_CARRIED": 7,
           "LINE": 10, "LINE_ENTRY": 2, "NAMES_FILE": 1, "WALK": 3, "SMALL_MADE": 2, "HOST_FIXED": 9, "HOST_REQUEST": 2, "BASE64": 1.5, "JOIN_FIXED": 30,
           "PATH": 6, "RUN_TEXT": 100, "DEAD_BITS": .25}


class TinyIndex(unittest.TestCase):
    def setUp(self):
        for name, value in BY_HAND.items():
            patch = mock.patch.object(model, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        # `outgrown` took its first size as a default when it was defined.
        patch = mock.patch.object(model.outgrown, "__defaults__", (200,))
        patch.start()
        self.addCleanup(patch.stop)

    def test_sections(self):
        self.assertEqual((TINY.lexical, TINY.total), (448, 1_688))

    def test_todays_build_by_hand(self):
        self.assertEqual(model.today_build(TINY), {
            "texts read": 1_050, "passages cut, words numbered": 2_880 + 200 + 80 + 80, "words sorted": 3_720,
            "lists made": 4_120, "lexical section made": 5_308, "published": 5_188})
        self.assertEqual(model.build_peak("today", TINY), 5_308)

    def test_a_list_that_grows_keeps_what_it_outgrew(self):
        # 4, 7, 11, 17: a list of 12 has left lists of 4, 7 and 11 behind.
        self.assertEqual(model.outgrown(12, first=4), 22)
        self.assertEqual(model.outgrown(4, first=4), 0)

    def test_todays_update_by_hand(self):
        # The index: (10 + 2 + 2 x 14 + 3 + walk 3) x 100 + 7 x 10 = 4,670; a small change grows no list: 3,270.
        self.assertEqual((model.index_side(TINY), model.index_side(TINY, grows=False)), (4_670, 3_270))
        # After the merge: two numbers and the walk are gone, 5 x 100; the small sections are made, 2 x 40.
        self.assertEqual((model.after_merge(TINY), model.after_merge(TINY, grows=False)), (4_250, 2_850))
        # A batch of the same shape. Text 1,000, lines 200, copies 2 x 400 + 700, passages 16 x 100, files 80, words 100: 4,480.
        # Sorted: + 11 x 200 + 80 + 8 x 20 = 6,920. Lists: + 10 x 200 + 160 + 12 x 20 + 300 + 140 = 7,320.
        self.assertEqual(model.batch_side(TINY), {"words sorted": 6_920, "lists made": 7_320})
        self.assertEqual(model.today_update(TINY, TINY, host=False), 4_670 + 7_320)
        self.assertEqual(model.today_update(TINY, TINY), 4_670 + 7_320 + 9 + 3_000)

    def test_a_small_change_peaks_at_the_end_and_a_large_one_at_the_merge(self):
        one = replace(model.part_of(TINY, 1), files=0, passages=1, tokens=0, terms=0, postings=0, offsets=0, positions=0, term_text=0)
        heavy = replace(TINY, small=4_000)      # small sections worth more than the merge's numbers
        self.assertAlmostEqual(model.today_update(heavy, one, host=False), 2_850 - 80 + 8_000 + model.batch_kept(one))
        self.assertGreater(max(model.batch_side(TINY).values()) + model.index_side(TINY), model.after_merge(TINY) + model.batch_kept(TINY))

    def test_the_options_by_hand(self):
        # One run of 100 bytes: a tenth of everything, but the words, which come from the 100 MB stage's rate.
        words = 2 * model.HUNDRED_MB.terms / 1e8 * 100
        run = 100 + 8 + 130 + 60 + 8 + 8 * words + words * model.HUNDRED_MB.term_text / model.HUNDRED_MB.terms
        self.assertAlmostEqual(model.one_run(TINY), run)
        early = model.early_build(TINY)     # 1,000 + 80 + 1,300 + 100 = 2,480
        self.assertEqual(early, {"words sorted": 2_480 + 600 + 80 + 160, "lists written": 2_480 + 400 + 80 + 120 + 30})
        self.assertEqual(model.runs_build(TINY), {"a run": 80 + 100 + model.one_run(TINY), "the join": 210,
                                                  "names and small sections": 80 + 80 + 10})
        self.assertEqual(model.pieces_build(TINY), {"a run": 60 + model.one_run(TINY), "the join": 90})
        # An update by the same batch. Early: 3,270 + 1,000 + 80 + 1,600 + 100 + 600 + 80 + 160.
        self.assertEqual(model.early_update(TINY, TINY), 6_890)
        self.assertEqual(model.runs_update(TINY, TINY), 70 + 80 + 400 + model.one_run(TINY))
        self.assertEqual(model.pieces_update(TINY, TINY), 60 + 200 + model.one_run(TINY))

    def test_a_fold_by_hand(self):
        small = model.small_part(TINY)      # the root of 2 x 10 files: 4 of 10
        self.assertEqual((small.files, small.passages, small.text), (4, 40, 400))
        self.assertEqual(model.pieces_fold(TINY), 140 + 25 + 30)
        self.assertEqual(model.runs_fold(TINY), 7 * 14 + 2 * 140 + 80 + 14)
        self.assertEqual(model.today_fold(TINY), model.today_update(TINY, small, host=False))

    def test_what_is_written_by_hand(self):
        self.assertEqual([model.written(o, TINY) for o in model.OPTIONS], [1_688, 1_868, 3_556, 3_556])
        self.assertEqual([model.written(o, TINY, TINY) for o in model.OPTIONS], [3_736, 3_736, 5_424, 5_424])

    # Deliberate faults: each must move a figure held above.

    def test_lists_that_are_let_go_are_seen(self):
        with mock.patch.object(model, "POSTING", 0):
            self.assertEqual(model.build_peak("today", TINY), 5_308 - 300)

    def test_a_token_list_that_is_forgotten_is_seen(self):
        with mock.patch.object(model, "TOKEN", 0):
            self.assertEqual(model.batch_side(TINY)["lists made"], 7_320 - 1_600)

    def test_a_number_a_passage_that_is_forgotten_is_seen(self):
        with mock.patch.object(model, "NUMBER", 0):
            self.assertEqual(model.pieces_fold(TINY), 25 + 30)


class HeldAgainstTheMeasured(unittest.TestCase):
    def test_the_sections_add_up_to_the_files(self):
        # The lexical file's length is known apart from its five parts.
        self.assertEqual([s.lexical for s in (model.HUNDRED_MB, model.FOLDER_DEFAULT, model.ONE_GB)],
                         [69_190_034, 338_859_160, 669_928_759])
        for s in (model.HUNDRED_MB, model.FOLDER_DEFAULT, model.ONE_GB):
            # A word's offset takes a byte and seldom more; every passage's text is in the documents.
            self.assertTrue(1 <= s.offsets / s.tokens < 1.02, s.name)
            self.assertTrue(0 < s.documents - s.window_text - s.markdown_text < 50 * s.passages, s.name)

    def test_builds_are_explained_within_five_in_a_hundred(self):
        for s, measured in model.BUILDS_MEASURED:
            self.assertLess(abs(model.build_peak("today", s) / model.MIB / measured - 1), .05, s.name)

    def test_every_moment_of_the_large_build(self):
        moments = model.today_build(model.ONE_GB)
        self.assertEqual(set(moments), set(model.MOMENTS_MEASURED))
        for name, measured in model.MOMENTS_MEASURED.items():
            self.assertLess(abs(moments[name] / model.MIB / measured - 1), .03, name)

    def test_batches_are_explained_within_a_tenth(self):
        rows = model.batches()
        self.assertEqual(len(rows), 8)
        self.assertAlmostEqual(rows[-1][1], 952.7)
        for number, _, value, measured in rows:
            self.assertLess(abs(value / measured - 1), .10, number)

    def test_a_change_of_one_file(self):
        # The bytes of a carried file and the making of the small sections were taken from the 1 GB run, so that
        # row is no check of them. The 100 MB row is.
        for s, measured in model.CHANGES_MEASURED:
            self.assertLess(abs(model.one_change(s) / model.MIB / measured - 1), .06, s.name)

    def test_a_change_without_the_small_sections_is_seen(self):
        with mock.patch.object(model, "SMALL_MADE", 0):
            self.assertLess(model.one_change(model.ONE_GB) / model.MIB / 500.0, .9)

    def test_the_slope_is_the_lower_one(self):
        for grows in (True, False):
            self.assertTrue(.45 < model.slope(model.ONE_GB, grows) < .66)
        small, large = (measured for _, measured in model.CHANGES_MEASURED)
        self.assertAlmostEqual((large - small) / 900, .49, places=2)       # measured, 100 MB to 1 GB

    def test_a_sum_without_the_lists_kept_to_the_end_explains_nothing(self):
        with mock.patch.multiple(model, POSTING=0, TERM=0):
            self.assertLess(model.build_peak("today", model.ONE_GB) / model.MIB / 5_788.6, .85)


class ThePagesFigures(unittest.TestCase):
    def figures(self, figure):
        return {o: tuple(round(figure(o, s) / model.MIB) for s in model.STAGES) for o in model.OPTIONS}

    def test_peaks(self):
        self.assertEqual(self.figures(model.build_peak), {
            "today": (595, 5_735, 57_680), "early": (383, 3_712, 37_099), "runs": (288, 373, 2_973), "pieces": (279, 282, 326)})
        self.assertEqual(self.figures(model.update_peak), {
            "today": (1_164, 2_008, 7_775), "early": (415, 902, 6_086), "runs": (298, 400, 3_174), "pieces": (278, 282, 317)})
        self.assertEqual(self.figures(model.fold_peak), {
            "today": (80, 753, 7_391), "early": (62, 600, 5_935), "runs": (45, 318, 3_150), "pieces": (34, 38, 75)})

    def test_only_pieces_stays_within_the_bound_at_both_sizes(self):
        for figure in (model.build_peak, model.update_peak, model.fold_peak):
            within = [o for o in model.OPTIONS if max(figure(o, model.ONE_GB), figure(o, model.TEN_GB)) <= model.BOUND]
            self.assertEqual(within, ["pieces"])

    def test_ten_is_ten_times_one_and_says_so(self):
        self.assertTrue(model.TEN_GB.forecast and not model.ONE_GB.forecast)
        self.assertEqual(model.TEN_GB, replace(model.scaled(model.ONE_GB, 10, "10 GB"), forecast=True))
        self.assertEqual(model.TEN_GB.total - 10 * model.ONE_GB.total, 9 * -88)     # one head, not ten

    def test_the_reach_is_where_the_peak_meets_the_bound(self):
        for option in ("today", "runs", "pieces"):
            text = model.reach(model.fold_peak, option)
            at = model.fold_peak(option, model.scaled(model.ONE_GB, text / 1e9, "")) / model.BOUND
            self.assertAlmostEqual(at, 1, places=2)


if __name__ == "__main__":
    unittest.main()
