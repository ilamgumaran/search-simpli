"""S8-T14: `scripts/research/bound_margin.py`: the plain corner of a block is not
a bound in binary32; the corner raised by 1 + 2^-20 was one in every case tried.

The named examples are the research's, with the bits it gave; here they come from
the reference model's own function. Samples are small and of invented values from
fixed seeds; the research's full counts are reproduced by the program's command."""

import importlib.util
import random
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f"research_{name}", REPO / "scripts" / "research" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bound = _load("bound_margin")
f32 = bound.f32

# (weight, k1, b, average, length, count of the posting, count of the corner,
#  part of the posting, corner). Where k1 is 0 the length and the average do not count.
EXAMPLES = (
    (3.707780361175537, 0.0, f32(.75), 200.0, 100, 2, 3, "0x1.da988cp+1", "0x1.da988ap+1"),
    (2.6296582221984863, float.fromhex("0x1.10eb980000000p-19"), float.fromhex("0x1.aeacc20000000p-1"),
     200.0, 58, 3, 4, "0x1.5098ccp+1", "0x1.5098cap+1"),
    (10.224417686462402, f32(1.2), 0.0, 200.0, 2967, 2966, 2967, "0x1.67c106p+4", "0x1.67c104p+4"),
)


class NamedExamples(unittest.TestCase):
    def test_the_values_are_those_of_the_research(self):
        self.assertAlmostEqual(EXAMPLES[1][1], 2.03e-6, delta=5e-9)
        self.assertAlmostEqual(EXAMPLES[1][2], 0.841, delta=5e-4)
        for weight, k1, b, average, *_ in EXAMPLES:
            self.assertEqual([f32(x) for x in (weight, k1, b, average)], [weight, k1, b, average])

    def test_the_models_part_gives_the_bits_of_the_research(self):
        for weight, k1, b, average, length, count, most, part, corner in EXAMPLES:
            with self.subTest(weight=weight):
                self.assertEqual(bound.part(weight, k1, b, average, count, length), float.fromhex(part))
                self.assertEqual(bound.part(weight, k1, b, average, most, length), float.fromhex(corner))

    def test_each_lies_above_the_plain_corner_and_not_above_the_raised_one(self):
        for weight, k1, b, average, length, count, most, *_ in EXAMPLES:
            with self.subTest(weight=weight):
                posting = bound.part(weight, k1, b, average, count, length)
                corner = bound.part(weight, k1, b, average, most, length)
                self.assertGreater(posting, corner)
                self.assertLessEqual(posting, bound.raised(corner, bound.CORNER_MARGIN))


class Margins(unittest.TestCase):
    def test_the_two_margins_are_those_of_the_pages(self):
        self.assertEqual(bound.CORNER_MARGIN, 1 + 2.0**-20)
        self.assertEqual(bound.TERM_MARGIN, 1 + 2.0**-16)


class Samples(unittest.TestCase):
    def test_no_part_of_a_sample_lies_above_the_raised_corner(self):
        plain = 0
        r = random.Random(11)
        for name, draw, _tries in bound.CORNER_SEARCHES:
            with self.subTest(range=name):
                found = bound.search_corners(r, draw, 4000)
                self.assertEqual(found["above_raised"], 0)
                self.assertLess(found["worst_units"], 8.01)        # the factor of the proof
                plain += found["above"]
        self.assertGreater(plain, 100)                             # the test can fail

    def test_the_length_alone_keeps_the_order(self):
        self.assertEqual(bound.count_length_breaks(random.Random(12), 10000), 0)

    def test_sums_in_the_plans_order_hold_and_in_another_order_may_not(self):
        same_order, other_order = bound.count_sum_breaks(random.Random(13), 5000)
        self.assertEqual(same_order, 0)
        self.assertEqual(other_order, 737)                    # of 5,000, seed 13


class TermBound(unittest.TestCase):
    def test_the_plain_term_bound_fails_on_its_example(self):
        weight = 3.302381992340088
        plain = bound.term_bound(weight, 0.0)
        part = bound.part(weight, 0.0, 0.0, 200.0, 3, 100)
        self.assertGreater(part, plain)
        self.assertLessEqual(part, bound.raised(plain, bound.TERM_MARGIN))

    def test_with_the_factor_of_the_specification_it_holds_on_a_sample(self):
        found = bound.check_term_bound(3, 20000)
        self.assertEqual((found["above"], found["above_raised"]), (1358, 0))


class OneStoredPair(unittest.TestCase):
    def test_the_pair_kept_under_one_average_is_not_the_best_under_another(self):
        kept, better = (5, 54), (2, 11)
        self.assertGreater(bound.real_shape(*kept, 55.4), bound.real_shape(*better, 55.4))
        self.assertLess(bound.real_shape(*kept, 28.7), bound.real_shape(*better, 28.7))
        part = lambda pair, average: bound.part(1.0, f32(1.2), f32(.75), f32(average), *pair)
        self.assertGreater(part(kept, 55.4), part(better, 55.4))
        self.assertLess(part(kept, 28.7), part(better, 28.7))

    def test_it_happens_in_many_blocks(self):
        found = bound.check_single_pair(random.Random(14), 1000)
        self.assertEqual(found["too_low"], 99)              # about one block in ten


if __name__ == "__main__":
    unittest.main()
