"""S8-T66: `scripts/research/hyp2_real_sizes.py`, its arithmetic on a tiny library added up by hand.

The tiny library has 10 files and 16 passages: documents 1,000 bytes, lexical 400, five sections of 100;
MANIFEST 100, pointer 10; 1,000 words, 5 list entries a file. Scratch is half the lexical bytes, a small
part's word lists 1.5 times as dear, no fixed bytes, no block; a file costs 8 to make, 16 to rename, 8 to remove.

- The whole rewrite: 1,000 + 400 + 4 x 100 (the names' word list is kept) = 1,800; MANIFEST, its copy and the
  pointer 210; scratch 200; nine files at 32 and one of scratch at 16: 304. Together 2,514.
- An update with 2 files in the small part, both dead in the base: 200 + 80 x 1.5 + 5 x 20 = 420; the list of
  marks 48 + 24 + 16 / 8 = 74, corrections at most 10 entries of 2 bytes and 1,000 / 128 = 7 longer gaps, 27;
  MANIFEST with 8 entries more 100 + 512 = 612, twice, and the pointer, 1,234; scratch 60; eleven files at 32
  and one at 16: 368. Together 2,183.
"""

import importlib.util
import sys
import unittest
from dataclasses import replace
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f"research_{name}", REPO / "scripts" / "research" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


model = _load("hyp2_real_sizes")
old = _load("delta_model")

TINY = model.Library("tiny", 10, {"documents": 1_000, "lexical": 400, "source": 100, "profile": 100, "filenames": 100,
                                  "filename_lexical": 100, "state": 100}, 1_000, 5, 16, 100, 10)
BY_HAND = model.Terms(scratch=.5, small_lexical=1.5, fixed=0, made=8, renamed=16, removed=8, block=1)


class Plain:
    """Costs in plain numbers: 10 for each file in the delta, `price` for a fold."""

    def __init__(self, price):
        self.price = price

    def at(self, _files):
        return self

    def whole(self):
        return self.price

    def update(self, weight, dead, first):
        return 10 * weight


class FirstModel(Plain):
    """delta_model.py's: 2,900 bytes a file and a mark bit a file."""

    def __init__(self, files):
        super().__init__(files * old.ANCHOR)
        self.files = files

    def update(self, weight, dead, first):
        return weight * old.ANCHOR + self.files / 8


class BytesOfOnePublish(unittest.TestCase):
    def test_the_whole_rewrite(self):
        self.assertAlmostEqual(model.Cost(TINY, BY_HAND).whole(), 2_514)

    def test_an_update(self):
        cost = model.Cost(TINY, BY_HAND)
        self.assertAlmostEqual(cost.update(2, 2, False), 2_183)
        self.assertAlmostEqual(cost.update(2, 2, True), 2_183 - 60 - 16)            # no part before it, no scratch
        self.assertAlmostEqual(cost.update(2, 0, False), 2_183 - 101 - 32 - 2 * 64)  # new files: no list of marks
        self.assertAlmostEqual(model.Cost(TINY, replace(BY_HAND, corrections=False)).update(2, 2, False), 2_183 - 27)

    def test_the_second_reading_counts_two_sections(self):
        cost = model.Cost(TINY, replace(BY_HAND, sections=model.NARROW))
        self.assertAlmostEqual(cost.whole(), 1_400 + 210 + 200 + 5 * 32 + 16)
        self.assertAlmostEqual(cost.update(2, 2, False), 2_183 - 100 - 5 * 32)

    def test_files_are_filled_up_to_a_block(self):
        cost = model.Cost(TINY, replace(BY_HAND, made=0, renamed=0, removed=0, block=4_096))
        self.assertEqual(cost.on_disk([1, 4_096, 4_097]), 4 * 4_096)

    def test_the_corrections_limit_holds_for_a_real_list(self):
        # 300 words of 1,000 gone from 200 passages, at the worst places and counts: never over the limit.
        library = replace(TINY, files=200, passages=200, entries_a_file=1.5)
        names = [0, *range(130, 430), 999][:300]
        gaps = [b - a for a, b in zip([0, *names], names)]
        real = sum(model.varint(g) + model.varint(200) for g in gaps)
        self.assertLessEqual(real, model.corrections_limit(library, 200))
        self.assertEqual(model.corrections_limit(library, 200), 300 * 3 + 7)
        self.assertEqual(model.corrections_limit(library, 10_000), 1_000 * 3 + 7)   # never more than the dictionary
        self.assertEqual(model.corrections_limit(library, 0), 0)

    def test_varint(self):
        self.assertEqual([model.varint(v) for v in (0, 127, 128, 16_383, 16_384)], [1, 1, 2, 2, 3])


class Streams(unittest.TestCase):
    def test_two_parts_by_hand(self):
        # A limit of 2: 10, 20, 20 (the same file again), then a third file folds, then 10.
        r = model.two_parts(4, [[0], [1], [0], [2], [3]], model.by_limit(2), Plain(100))
        self.assertEqual((r.mean * 5, r.largest, r.folds, r.owed), (160, 100, 1, 0))

    def test_folding_by_what_was_paid(self):
        # Extra bytes: 0, 10, 10. 20 have been paid when the fourth publish begins, and the price is 15.
        r = model.two_parts(4, [[0], [1], [0], [2], [3], [2]], model.by_paid, Plain(15))
        self.assertEqual((r.mean * 6, r.folds, r.owed), (10 + 20 + 20 + 15 + 10 + 20, 1, 10))
        # At a price of 21 it has not been reached before the fifth.
        self.assertEqual(model.two_parts(4, [[0], [1], [0], [2], [3]], model.by_paid, Plain(21)).mean * 5, 10 + 20 + 20 + 30 + 21)

    def test_new_files_are_not_dead_in_the_base_until_a_fold(self):
        seen = []

        class Watch(Plain):
            def update(self, weight, dead, first):
                seen.append((weight, dead, first))
                return 0
        model.two_parts(2, [[0], [2, 3], [2]], model.by_limit(9), Watch(1))
        self.assertEqual(seen[::2], [(1, 1, True), (3, 1, False), (3, 1, False)])

    def test_the_old_sizes_give_the_old_figures(self):
        for files, changed, publishes in ((400, 1, 5_000), (1_700, 50, 500)):
            costs = FirstModel(files)
            for rule, fold_at in ((model.by_square_root(changed), old.square_root_fold(files, changed)), (model.by_d3, old.d3_fold(files))):
                mean, largest, folds, _ = old.two_parts(files, changed, publishes, fold_at)
                r = model.two_parts(files, model.steady(files, changed, publishes), rule, costs)
                self.assertAlmostEqual(r.mean, mean)
                self.assertEqual((r.largest, r.folds), (largest, folds))

    def test_eight_segments_merge_as_the_old_program(self):
        class Old:
            library = model.Library("", 400, {}, passages=400)
            terms = BY_HAND

            def part(self, weight, factor):
                return [weight * old.ANCHOR]

            def marks(self, dead, passages):
                return passages / 8

            def lexical_scratch(self, weight, factor):
                return 0

            def control(self, parts, lists):
                return []

            def on_disk(self, files, scratch=0, control=0):
                return sum(files)
        mean, _, counted, _ = old.segments(400, 1, 2_000)
        mine, parts = model.segments(400, 1, 2_000, Old())
        self.assertAlmostEqual(parts, counted)
        # The old program also counts the bits of a segment that the same publish empties.
        self.assertTrue(0 <= mean - mine < 1, mean - mine)

    def test_the_loads(self):
        burst = list(model.bursts(400, cycles=2))
        self.assertEqual([len(c) for c in burst], ([1] * 200 + [50] * 20) * 2)
        loaded = list(model.one_import(400, publishes=10))
        self.assertEqual([len(c) for c in loaded], [1] * 5 + [400] + [1] * 4)
        self.assertEqual((min(loaded[5]), max(loaded[5])), (400, 799))


class Judging(unittest.TestCase):
    def test_marks(self):
        self.assertEqual([model.verdict([f]) for f in (5, 4.99, 3, 2.99)], ["pass", "open", "open", "stop"])
        self.assertIn("not judged", model.verdict([5.1, 4.9]))

    def test_folding_marks(self):
        def row(**mean):
            return {k.replace("_", " "): model.Result(v, 0, 0, 0, 0) for k, v in mean.items()}
        same = row(paid=1, square_root=1, own_square_root=1, d3=2, best_limit=1)
        worse = row(paid=1.4, square_root=1, own_square_root=2, d3=2, best_limit=.9)
        loads = ("steady, one file", "steady, fifty files", "bursts", "one large import")
        self.assertEqual(model.judge_2d(dict(zip(loads, (same,) * 4))), (True, True, False, False))
        # Both steady loads are one load: worse in both and nowhere else is one of three.
        self.assertEqual(model.judge_2d(dict(zip(loads, (worse, worse, same, same)))), (True, False, False, False))
        self.assertEqual(model.judge_2d(dict(zip(loads, (worse, same, worse, same)))), (True, False, True, False))


class Sizes(unittest.TestCase):
    def test_the_phone_family_goes_through_both_measured_sizes(self):
        self.assertEqual(sum(model.phone(1_700).sections.values()), 5_190_618 - 777 - 94)
        self.assertAlmostEqual(sum(model.phone(80_000).sections.values()), 238_988_794 - 786 - 96, delta=1)
        self.assertTrue(all(v > 0 for v in model.phone(400).sections.values()))

    def test_the_generated_phone_is_the_table_of_s9_t2(self):
        self.assertEqual(sum(model.GENERATED_PHONE.sections.values()) + 777, 5_896_748 - 70)

    def test_the_heavy_tail_leaves_out_the_two_files_the_engine_does_not_read(self):
        library = model.heavy(400)
        self.assertEqual(library.files, 398)
        self.assertAlmostEqual(sum(library.weights), 398)


class TheJudgedRun(unittest.TestCase):
    """The values the judged runs stood on. A change of any of them is another run."""

    def test_what_is_counted(self):
        t = model.JUDGED
        self.assertEqual((t.corrections, t.small_lexical, t.fixed, t.linked, t.sections), (True, 1.5, 1_024, 0, model.SECTIONS))
        self.assertEqual((t.made, t.renamed, t.removed, t.block), (8_192, 16_384, 8_192, 4_096))
        self.assertAlmostEqual(t.scratch, model.sizes.SCRATCH_OF_LEXICAL)
        self.assertEqual((len(model.SECTIONS), model.NARROW, model.PASS, model.STOP), (7, ("documents", "lexical"), 5, 3))

    def test_words_and_entries(self):
        phone = model.phone(1_700)
        self.assertEqual((phone.terms, model.GENERATED_PHONE.terms), (17_304, 3_115))
        self.assertAlmostEqual(phone.entries_a_file, 134.35, places=2)      # S6-T58, 80,000 files; 134.23 at 1,700
        self.assertAlmostEqual(model.GENERATED_PHONE.entries_a_file, 217.34, places=2)
        self.assertEqual(model.corrections_limit(phone, 58), 7_793 * 2 + 17_304 // 128 + 17_304 // 128 ** 2)

    def test_the_table_of_2a(self):
        # The two phone shapes over all sections agree with the tester's second way: 9.99 and 11.03, 10.08 and 11.09.
        rows = list(model.judged_2a())
        self.assertEqual([(l.files, only) for l, only, *_ in rows],
                         [(n, only) for n in (1_700, 1_700, 1_698) for only in (model.SECTIONS, model.NARROW)])
        self.assertEqual([(round(whole / bare, 1), round(whole / limit, 1)) for _, _, whole, bare, limit in rows],
                         [(10.1, 10.0), (13.1, 12.9), (11.1, 11.0), (14.2, 14.1), (23.3, 20.4), (24.1, 21.0)])

    def test_the_heavy_tails_files_weigh_by_their_size(self):
        library = model.heavy(1_700)
        maker = model._load("gen_heavy_tail_corpus", model.HERE.parent)
        text = [size for _, size, _, _ in maker.build_plan(1_700) if size <= maker.CAP]
        self.assertEqual(len(library.weights), len(text))
        self.assertAlmostEqual(max(library.weights), max(text) * len(text) / sum(text))
        _, r = model.cell(library, 50)
        self.assertAlmostEqual(r.largest / 1e6, 153.203, places=3)      # over a whole rewrite: only a large file does that

    def test_the_mean_k_told_to_the_square_root_is_the_streams(self):
        for name, (stream, mean) in model.loads(1_700).items():
            sizes = [len(changes) for changes in stream(1)]
            self.assertAlmostEqual(sum(sizes) / len(sizes), mean, msg=name)

    def test_the_table_of_2d(self):
        rows = model.compare(1_700, hindsight=False)
        self.assertEqual([[round(r[k].mean / 1e6, 3) for k in ("paid", "square root", "own square root", "d3")] for r in rows.values()],
                         [[.641, .643, .643, 2.920], [1.912, 1.911, 1.911, 3.092], [.768, .909, .755, 2.863], [.693, .710, .689, 2.318]])


class BesideTheSteps(unittest.TestCase):
    def test_a_link_is_charged_for_section_files_only(self):
        # Seven sections and the marks are linked; MANIFEST, its copy and the pointer are renamed over the old ones.
        plain, linked = (model.Cost(TINY, replace(BY_HAND, linked=x)) for x in (0, 1))
        self.assertAlmostEqual(linked.update(2, 2, False) - plain.update(2, 2, False), 8)
        self.assertAlmostEqual(linked.whole() - plain.whole(), 6)

    def test_where_the_factor_meets_a_mark(self):
        self.assertGreater(model.factor_at(3), 5)
        self.assertLess(model.factor_at(3.1), 5)
        self.assertAlmostEqual(model.meets(5), 3.04, delta=.02)
        self.assertLess(model.factor_at(1, model.JUDGED.removed), model.factor_at(1))


if __name__ == "__main__":
    unittest.main()
