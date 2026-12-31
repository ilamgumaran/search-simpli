"""S8-T56: `scripts/research/update_cost_model.py`, its arithmetic on a tiny index added up by hand.

The tiny index has 50 files. Its sections, in bytes: documents 5,000, lexical 2,000, source 500,
profile 250, file names 200, the names' word list 50, state 1,800: 9,800 together. MANIFEST 90,
pointer 10. 100 bytes of text a file.

By hand, with scratch at half the lexical file, word lists 1.5 times as dear in a small part,
a part's fixed bytes 20, eight entries of 4 bytes for a part in MANIFEST, a list of marks of
10 bytes and 2 for each file:

- a base written whole: 9,800 + 1,000 scratch = 10,800; with MANIFEST and pointer 10,900
- a file in a small part: (9,800 + 1,000) / 50 = 216
- MANIFEST and pointer with a second part: 100 + 32 = 132
- one changed text at a time: the square root of 2 x 50 x 1 is 10 updates between two folds;
  the small part then holds 1 to 10 files, 5.5 on average
- the small part's scratch: 2,000 / 50 x 1.5 x 0.5 = 30 a file, for a part of 2 to 10 files; the
  first update after a fold has no part before it: 30 x 54 / 10 = 162
- the update itself: 132 + (20 + 5.5 x 216) + 162 + (10 + 5.5 x 2) = 132 + 1,208 + 162 + 21 = 1,523
- the fold, spread: 10,900 / 10 = 1,090. Together 2,613
"""

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f"research_{name}", REPO / "scripts" / "research" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module                 # a dataclass looks its module up there
    spec.loader.exec_module(module)
    return module


model = _load("update_cost_model")

TINY = model.Stage("tiny", 50, 5_000,
                   {"documents": 5_000, "lexical": 2_000, "source": 500, "profile": 250,
                    "filenames": 200, "filename_lexical": 50, "state": 1_800}, 90, 10)
BY_HAND = {"SCRATCH_OF_LEXICAL": .5, "PART_LEXICAL": 1.5, "PART_FIXED": 20, "MANIFEST_ENTRY": 4,
           "MARK_HEADER": 10, "MARK_A_FILE": 2}
ADDED, FIRST, CHANGED, REMOVED, RENAMED, HUNDRED = model.KINDS


class TinyIndex(unittest.TestCase):
    def setUp(self):
        for name, value in BY_HAND.items():
            patch = mock.patch.object(model, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_today_writes_and_reads_everything(self):
        self.assertEqual(TINY.total, 9_900)
        c = model.today(TINY, CHANGED)
        self.assertEqual(c.written, 9_800 + 1_000 + 100)
        # All but the catalogue of names (200) and the pointer (10), and the file's new text (100).
        self.assertEqual(c.read, 9_900 - 200 - 10 + 100)
        # An added file: 10,800 / 50 more. The names' word list (50) is not copied, so not read.
        self.assertEqual(model.today(TINY, ADDED).written, 10_900 + 216)
        self.assertEqual(model.today(TINY, REMOVED).written, 10_900 - 216)
        self.assertEqual(model.today(TINY, ADDED).read, 9_900 - 200 - 10 - 50 + 100)

    def test_two_parts_by_hand(self):
        c = model.two(TINY, CHANGED)
        self.assertEqual((c.updates, c.own, c.folds, c.written), (10, 1_523, 1_090, 2_613))
        self.assertEqual((c.fold, c.fold_read), (10_900, 9_800 + 20 + 10 * 216))
        # Read: MANIFEST without the pointer 122, marks and part of 4.5 files 19 and 992,
        # the base's state and table of sources 2,300, the new text 100.
        self.assertEqual(c.read, 122 + 19 + 992 + 2_300 + 100)
        # Added: no list of marks. Removed: only the list, no part.
        self.assertEqual(model.two(TINY, ADDED).own, 1_523 - 21)
        self.assertEqual(model.two(TINY, REMOVED).own, 132 + 21)

    def test_a_rename_reads_its_passages_and_profile_in_the_base(self):
        # As a changed text without the host's 100 bytes, and with (5,000 + 250) / 50 of the base.
        for shape in (model.two, model.three, model.eight_levels, model.eight_drawn):
            self.assertAlmostEqual(shape(TINY, RENAMED).read, shape(TINY, CHANGED).read - 100 + 105)

    def test_a_small_part_built_in_memory(self):
        with mock.patch.object(model, "PART_SCRATCH", 0):
            self.assertEqual(model.two(TINY, CHANGED).own, 1_361)

    def test_folds_at_twice_the_limit(self):
        # 20 updates: 10.5 files on average, scratch 30 x (2 + ... + 20) / 20, marks 10 + 21.
        self.assertEqual(model.twice_the_limit(TINY, CHANGED), 132 + 20 + 10.5 * 216 + 30 * 209 / 20 + 31 + 10_900 / 20)

    def test_eight_as_drawn_by_hand(self):
        # A stream of 100 updates given by hand: 12 bytes of marks and 6 files merged an update, 3 segments, one
        # merge of 40 files. MANIFEST 164; the new segment 236, and no scratch, since it begins; a merged file 196
        # and 20 of scratch.
        with mock.patch.dict(model._runs, {(50, 1): (100, 12, 3, 6, 40)}):
            c = model.eight_drawn(TINY, CHANGED)
            self.assertEqual((c.own, c.folds), (164 + 236 + 12, 6 * 216))
            self.assertEqual((c.fold, c.fold_read), (40 * 216, 40 * 196))
            self.assertEqual(c.read, 154 + 12 + 2_300 + 100)
            self.assertEqual(model.eight_drawn(TINY, ADDED).own, 164 + 236)
            self.assertEqual(model.eight_drawn(TINY, REMOVED).own, 164 + 12)

    def test_by_levels_takes_the_cheapest_number_of_parts(self):
        for stage in (TINY, model.HUNDRED_MB, model.ONE_GB):
            for kind in model.KINDS:
                every = [model.levels(stage, kind, p).written for p in range(2, 9) if model.fold_updates(stage, model.places(kind), p) > 1]
                self.assertEqual(model.eight_levels(stage, kind).written, min(every or [model.two(stage, kind).written]))

    def test_where_a_file_sorts_costs_nothing_in_parts_and_every_record_today(self):
        for shape in (model.two, model.three, model.eight_levels):
            self.assertEqual(shape(TINY, ADDED), shape(TINY, FIRST))
        self.assertEqual(model.untouched_records(TINY, FIRST), (50, 0, 0))
        self.assertEqual(model.untouched_records(TINY, ADDED), (0, 0, 0))

    def test_three_parts_by_hand(self):
        # The cube root of 100 is 4.6: 4 updates fill the small part, 4 small parts the middle one.
        c = model.three(TINY, CHANGED)
        self.assertEqual(c.updates, 16)
        head, marks = 100 + 64, 10 + 8.5 * 2                        # two parts more; 1 to 16 files marked
        self.assertEqual(c.own, head + marks + 20 + 2.5 * 216 + 30 * (2 + 3 + 4) / 4)
        middle = 20 + 10 * 216 + 30 * (8 + 12 + 16) / 4 + head + marks  # 4, 8, 12 or 16 files
        self.assertEqual(c.folds, middle / 4 + 10_900 / 16)

    def test_a_label_of_a_root(self):
        self.assertEqual(model.label_change(TINY, False).written, 10_900)
        self.assertEqual(model.label_change(TINY, True).written, 132)

    def test_names_that_wait(self):
        waiting = model.Stage("w", 50, 5_000, TINY.sections, 90, 10, 700, 800)
        self.assertEqual(waiting.total, 11_400)
        self.assertEqual(model.today(waiting, CHANGED).written, 11_400 + 1_000)
        self.assertEqual(model.two(waiting, CHANGED).own, 1_523)
        self.assertEqual(model.two(waiting, CHANGED, list_moved=False).own, 1_523 + 700)
        self.assertEqual(model.two(waiting, CHANGED).fold, 10_900 + 800)

    # Deliberate faults: each must move a figure held above.

    def test_a_fold_that_is_never_counted_is_seen(self):
        with mock.patch.object(model, "fold_spread", lambda cost, updates: 0):
            self.assertEqual(model.two(TINY, CHANGED).written, 1_523)
            self.assertNotEqual(model.two(TINY, CHANGED).written, 2_613)
            self.assertLess(model.three(TINY, CHANGED).folds, 10_900 / 16)

    def test_old_passages_that_are_not_marked_are_seen(self):
        kinds = {**model.KINDS, CHANGED: (1, 0)}
        with mock.patch.object(model, "KINDS", kinds):
            self.assertEqual(model.two(TINY, CHANGED).own, 1_523 - 21)
            self.assertNotEqual(model.two(TINY, CHANGED).own, 1_523)


class ManySegments(unittest.TestCase):
    def test_every_file_is_in_one_segment_after_every_update(self):
        run = model.Segments(60)
        for _ in range(300):
            run.update(3)
            held = [f for members in run.live.values() for f in members]
            self.assertEqual(sorted(held), list(range(60)))
            self.assertTrue(all(f in run.live[run.home[f]] for f in range(60)))
            self.assertLessEqual(len(run.slots), model.MOST_SEGMENTS)

    def test_marks_and_the_largest_merge_of_a_stream(self):
        with mock.patch.multiple(model, MARK_HEADER=10, MARK_A_FILE=2):
            run = model.Segments(60)
            self.assertEqual(run.update(3), (3, 10 + 3 * 2, []))        # three files of the base are dead
            run, mark_bytes, merges = model.Segments(60), 0, []
            for _ in range(40):
                _, m, done = run.update(3)
                mark_bytes, merges = mark_bytes + m, merges + done
            updates, mean_marks, _, merged, largest = model.segment_run(60, 3)
        self.assertEqual((updates, mean_marks, merged, largest), (40, mark_bytes / 40, sum(merges) / 40, max(merges)))
        self.assertGreater(largest, 3)

    def test_the_same_merges_as_the_program_of_hyp_2(self):
        # Its figure is bytes a publish at 2,900 a file, with a mark bit for each file slot of a
        # touched segment. The new files and the merged ones must account for all but those bits.
        delta = _load("delta_model")
        with mock.patch.object(model, "RUN_TURNS", 4):
            updates, _, segments, merged, _ = model.segment_run(400, 1)
        theirs = delta.segments(400, 1, updates)
        self.assertEqual(updates, 1_600)
        self.assertAlmostEqual(theirs[2], segments)
        bits = theirs[0] - (1 + merged) * delta.ANCHOR
        self.assertTrue(0 < bits <= 400 / 8, bits)


class MeasuredSizes(unittest.TestCase):
    def test_the_whole_index_is_what_was_measured(self):
        self.assertEqual(model.ONE_GB.total, 1_871_305_433)
        self.assertEqual(model.HUNDRED_MB.total, 188_620_445)
        self.assertEqual(model.PHONE.total, 24_431_200)

    def test_the_scratch_of_one_batch_gives_the_writing_of_another(self):
        self.assertAlmostEqual(model.today(model.ONE_GB, CHANGED).written, model.WRITTEN_BATCH_8, delta=1)
        batch_7 = model.GENERATION_7 + model.SCRATCH_OF_LEXICAL * model.LEXICAL_7
        self.assertLess(abs(batch_7 - model.WRITTEN_BATCH_7), 200_000)      # the report rounds to 0.1 MB

    def test_the_state_is_36_bytes_a_file_and_a_head(self):
        for stage in (model.HUNDRED_MB, model.ONE_GB):
            head = stage.sections["state"] - model.STATE_RECORD * stage.files
            self.assertTrue(0 < head < 500, head)

    def test_the_page_s_main_figures(self):
        # One text changed: MB written with every fold spread in, two parts and three.
        def figures(stage, *shapes):
            return tuple(round(shape(stage, CHANGED).written / 1e6, 1) for shape in shapes)
        self.assertEqual(figures(model.HUNDRED_MB, model.two, model.three, model.eight_drawn), (4.5, 1.4, 3.2))
        self.assertEqual(figures(model.ONE_GB, model.two, model.three, model.eight_drawn), (13.8, 3.0, 30.1))
        self.assertEqual(round(model.eight_drawn(model.ONE_GB, CHANGED).fold / 1e6, 1), 1_884.7)
        with mock.patch.object(model, "PART_SCRATCH", 0):
            self.assertEqual(figures(model.HUNDRED_MB, model.two, model.three), (3.8, 1.2))
            self.assertEqual(figures(model.ONE_GB, model.two, model.three), (11.9, 2.5))


if __name__ == "__main__":
    unittest.main()
