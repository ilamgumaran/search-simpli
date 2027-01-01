"""S8-T66: `scripts/research/publish_order_model.py`, counted by hand on one section file.

One publish that replaces one file by one and removes the old: five writes, in order: the new file's bytes,
its rename, MANIFEST's bytes, its rename, the removal. With no order among them 32 states.

- No generation is whole where the old file is gone and the new one lacks its bytes or its rename:
  3 of 4 pairs, with MANIFEST's two writes free: 3 x 4 = 12.
- No open works: with MANIFEST renamed (16 states) it opens only where its bytes and both writes of the file
  are there, 2 states, so 14 fail; without, only where the old file is not gone, so 8 of 16 fail. Together 22.
- With both barriers: the first three writes in any set (8), then the rename, then the removal: 10 states.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("research_publish_order_model", REPO / "scripts" / "research" / "publish_order_model.py")
model = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = model
spec.loader.exec_module(model)

ONE = [model.generation(n, ("documents",)) for n in range(2)]


def counts(generations, keep, order):
    c = model.replay(generations, keep, order)
    return c.states, c.none_whole, c.none_opens


class OneFile(unittest.TestCase):
    def test_the_calls_in_their_order(self):
        writes, _ = model.calls(ONE, 1, model.TODAY)
        self.assertEqual(writes, [("bytes", "documents-1"), ("rename", "documents-1"), ("manifest bytes", 1), ("manifest", 1),
                                  ("removal", "documents-0")])

    def test_by_hand(self):
        self.assertEqual(counts(ONE, 1, model.TODAY), (32, 12, 22))
        self.assertEqual(counts(ONE, 1, model.BARRIERS), (10, 0, 0))

    def test_without_a_prune_the_old_files_stay_but_may_not_open(self):
        states, none_whole, none_opens = counts(ONE, 0, model.TODAY)
        self.assertEqual((states, none_whole, none_opens), (16, 0, 7))      # renamed: 8 states, 1 opens

    def test_a_barrier_left_out_is_seen(self):
        for order in (model.Order(before_manifest=True), model.Order(before_prune=True)):
            self.assertGreater(counts(ONE, 1, order)[2], 0)

    def test_a_barrier_that_leaves_names_free_is_not_enough(self):
        order = model.Order(True, True, names_too=False)
        self.assertGreater(counts(ONE, 1, order)[1], 0)

    def test_where_every_sync_is_a_barrier_nothing_is_lost(self):
        self.assertEqual(counts(ONE, 1, model.Order(every_sync=True))[1:], (0, 0))

    def test_the_smallest_bad_state_is_the_lost_removal(self):
        self.assertEqual(model.replay(ONE, 1, model.TODAY).example, ("removal documents-0",))


class TwoPublishes(unittest.TestCase):
    def test_keeping_two_loses_all_when_the_one_before_never_arrived(self):
        three = [model.generation(n, ("documents",)) for n in range(3)]
        writes, _ = model.calls(three, 2, model.TODAY)
        self.assertEqual([w for w in writes if w[0] == "removal"], [("removal", "documents-0")])
        self.assertGreater(counts(three, 2, model.TODAY)[1], 0)
        self.assertEqual(counts(three, 2, model.BARRIERS)[1:], (0, 0))


class TwoParts(unittest.TestCase):
    def test_new_names_and_sums_open_nothing_mixed(self):
        for order in (model.TODAY, model.BARRIERS):
            _, opened, mixtures = model.mixed(False, True, order, publishes=1)
            self.assertGreater(opened, 0)
            self.assertEqual(mixtures, 0)

    def test_a_reader_without_sums_over_names_used_again_is_caught(self):
        self.assertGreater(model.mixed(True, False, model.TODAY, publishes=1)[2], 0)
        self.assertEqual(model.mixed(True, True, model.TODAY, publishes=1)[2], 0)

        self.assertEqual(model.mixed(False, False, model.TODAY, publishes=1)[2], 0)     # the name holds the number

    def test_the_counter_counts_with_new_names_too(self):
        # An old file lies under the new name. Without sums it opens where the new one's rename is missing.
        foreign = ("small section 0 1",)
        self.assertGreater(model.mixed(False, False, model.TODAY, foreign=foreign, publishes=1)[2], 0)
        self.assertEqual(model.mixed(False, True, model.TODAY, foreign=foreign, publishes=1)[2], 0)

    def test_the_run_beside_2a_is_two_updates_and_a_fold(self):
        self.assertEqual([model.mixed(again, checked, model.BARRIERS) for again in (False, True) for checked in (True, False)],
                         [(200, 200, 0), (200, 200, 0), (76, 24, 0), (76, 76, 52)])

    def test_the_reader_asks_for_the_marks(self):
        # One update: the small part and the marks, two writes each, then MANIFEST's two; the base's update 0 leaves
        # two files to remove. 256 states. It opens at 1 with all six writes there, the removals free: 4 states.
        # It opens at 0 with MANIFEST not renamed and neither file removed: 2^5 = 32 states.
        self.assertEqual(model.mixed(False, True, model.TODAY, publishes=1), (256, 36, 0))


class TheJudgedRun(unittest.TestCase):
    def test_seven_sections(self):
        self.assertEqual(model.SECTIONS, ("documents", "lexical", "source", "filenames", "filename-lexical", "state", "profile"))
        one = [model.generation(0), model.generation(1)]
        self.assertEqual(counts(one, 1, model.BARRIERS), (2 ** 15 + 2 ** 7, 0, 0))
        self.assertEqual(len(model.calls(one, 1, model.TODAY)[0]), 23)      # 2^23 states with nothing in order

    def test_one_barrier_alone_meets_the_registered_mark_but_does_not_always_open(self):
        for order in (model.Order(before_manifest=True), model.Order(before_prune=True)):
            _, none_whole, none_opens = counts(ONE, 1, order)
            self.assertEqual(none_whole, 0)
            self.assertGreater(none_opens, 0)


class ADamagedLeftover(unittest.TestCase):
    """The tester's case and counts: two sections, keep 2, one publish. By hand for today's calls: 8 writes, 256 states;
    whole is 0 where neither removal is there (1 of 4), or 2 where its four writes are (1 of 16): 64 + 16 - 4 = 76, so 180 are not."""

    def test_the_testers_counts(self):
        three = [model.generation(n, ("documents", "lexical")) for n in range(3)]
        for order, expected in ((model.TODAY, (256, 180, 220)), (model.BARRIERS, (36, 0, 0)),
                                (model.Order(before_manifest=True), (39, 0, 3)), (model.Order(True, True, names_too=False), (60, 18, 24))):
            c = model.replay(three, 2, order, leftover=True)
            self.assertEqual((c.states, c.none_whole, c.none_opens), expected)


if __name__ == "__main__":
    unittest.main()
