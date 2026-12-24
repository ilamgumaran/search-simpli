"""S8-T15: `scripts/research/proved_stop.py`, step 5a of HYP-5.

The fourteen hard cases of the page, each with the outcome it writes; the floor
against every subset of reads on small worlds; a planted false card; the held
figures of one small seed; the verdict on made-up figures. The full grid is run
by the program's command, not here. All worlds are invented."""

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


stop = _load("proved_stop")
NONE, FOUND, WARNED = stop.NONE, stop.FOUND, stop.WARNED
WAYS = ("fixed", "plain-all", "plain-turn", "cheapest", "greedy", "highest")


def part(*files, **kw):
    """A part from its files: each file a list of passages, each passage a string
    of the asked words "a" and "b"; a "!" anywhere in a file: the warning word."""
    words, warn, ends, total = [[], []], [], [], 0
    for f, passages in enumerate(files):
        for passage in passages:
            for j, letter in enumerate("ab"):
                if letter in passage:
                    words[j].append(total)
            total += 1
        ends.append(total)
        if any("!" in passage for passage in passages):
            warn.append(f)
    return stop.Part(ends, words, warn, **kw)


def world(*parts, **kw):
    return stop.World(list(parts), 2, **kw)


class HardCases(unittest.TestCase):
    def check(self, w, goal, outcome, ways=WAYS):
        self.assertEqual(stop.oracle(w, goal), outcome)
        for way in ways:
            with self.subTest(way=way):
                r = stop.run(w, goal, way)
                self.assertTrue(r.decided)
                self.assertEqual(r.outcome, outcome)

    def test_01_no_witness_anywhere(self):
        w = world(part(["a", "b"]), part(["a"]), part([""]), part(["a", "b"], kind="none"))
        self.check(w, "warned", NONE)
        for way in WAYS:
            r = stop.run(w, "warned", way)
            self.assertEqual(sorted(r.read + r.excluded), [0, 1, 2, 3], way)
        # with a part that can be neither read nor excluded, nothing is decided
        w.parts.append(part(["ab"], kind="none", away=True))
        w.scope.append(4)
        for way in WAYS:
            self.assertFalse(stop.run(w, "warned", way).decided, way)

    def test_02_correlated_words_never_in_one_passage(self):
        w = world(part(["a", "b"], ["b!", "a"]))
        self.check(w, "warned", NONE)
        for way in WAYS:
            r = stop.run(w, "warned", way)
            self.assertEqual((r.read, r.excluded), ([0], []), way)     # only after reading

    def test_03_the_two_words_in_two_parts(self):
        for kind in ("dict", "none"):
            w = world(part(["a!"], kind=kind), part(["b!"], kind=kind))
            self.check(w, "warned", NONE)
            self.check(w, "found", NONE)

    def test_04_ties(self):
        first, second = [["ab"]], [["", "ab"]]
        for one, two in ((first, second), (second, first)):
            w = world(part(*one, price=7), part(*two, price=7))
            for way in ("highest", "cheapest", "greedy", "plain-turn"):
                r = stop.run(w, "found", way)
                self.assertEqual(r.outcome, FOUND, way)
                self.assertEqual(r.asked, [0], way)
        same = world(part(["ab"], price=7), part(["ab"], price=7))
        self.assertEqual(stop.run(same, "found", "highest").asked, [0])

    def test_05_the_warning_comes_late_in_the_last_part(self):
        # the first three hold the warning word in a file without a passage, so their bound is the top
        w = world(part(["ab"], ["!"], price=1), part(["ab"], ["!"], price=2), part(["ab"], ["!"], price=3),
                  part(["ab"], ["ab", "!"], price=9))
        self.check(w, "warned", WARNED)
        self.assertEqual(stop.run(w, "warned", "fixed").asked, [0, 1, 2, 3])
        self.assertEqual(stop.run(w, "warned", "highest").asked, [0, 1, 2, 3])     # equal bounds: by price
        self.assertEqual(stop.run(w, "warned", "plain-turn").asked, [0, 1, 2, 3])

    def test_06_a_false_card(self):
        # A held word is not in the card: the outcome is wrong, and it is counted.
        liar = world(part(["ab"], lies={0}), part(["a"]))
        wrong = [way for way in WAYS
                 if (r := stop.run(liar, "found", way)).decided and r.outcome != stop.oracle(liar, "found")]
        self.assertEqual(wrong, list(WAYS))
        with self.assertRaises(stop.Wrong):
            stop.Cell().add(liar, "found")
        # A read shows the lie (the card denies the warning word; fixed order reads that part first).
        w = world(part(["ab!"], price=2, lies={2}), part(["ab"], price=1))
        self.assertEqual(stop.run(w, "warned", "highest").outcome, FOUND)     # wrong: the lie unseen
        distrust = set()
        seen = stop.run(w, "warned", "fixed", distrust=distrust)
        self.assertEqual((seen.lied, seen.outcome, distrust), ([0], WARNED, {0}))
        # what leaned on a bound of that part is void: the bound is the top again
        after = stop.run(w, "warned", "highest", distrust=distrust)
        self.assertEqual((after.outcome, after.asked, after.decided), (WARNED, [0], True))
        look = stop.Result()
        self.assertEqual(stop.bound_of(w, 0, WARNED, distrust, look), WARNED)
        self.assertEqual(look.checks, 0)

    def test_07_no_card_and_the_part_is_away(self):
        w = world(part(["ab"]), part(["ab!"], kind="none", away=True))
        for way in WAYS:
            r = stop.run(w, "warned", way)
            self.assertEqual((r.decided, r.outcome, r.left), (False, FOUND, [1]), way)
            self.assertNotIn(1, r.read)
        in_hand = world(part(["ab!"]), part(["ab"], kind="none", away=True))
        self.check(in_hand, "warned", WARNED)

    def test_08_an_old_card_counts_as_no_card(self):
        old = world(part(["ab"], lies={0}, seq=2, card_seq=1))
        none = world(part(["ab"], kind="none"))
        self.check(old, "found", FOUND)
        for way in WAYS:
            self.assertEqual(stop.run(old, "warned", way).view().replace("2", "1"),
                             stop.run(none, "warned", way).view().replace("2", "1"), way)
        self.assertEqual(stop.run(old, "found", "highest").checks, 0)

    def test_09_the_word_stands_only_in_a_hidden_file(self):
        seen = (["b"], ["b"])
        with_file = world(part(*seen, ["ab!"], hidden={2}), part(["ab"], price=5))
        without = world(part(*seen), part(["ab"], price=5))
        shown = world(part(*seen, ["ab!"]), part(["ab"], price=5))
        for goal in stop.GOALS:
            truth = stop.oracle(with_file, goal)
            self.assertEqual(truth, stop.oracle(without, goal))
            self.assertEqual(stop.floor(with_file, goal, truth), stop.floor(without, goal, truth))
            for way in WAYS:
                with self.subTest(goal=goal, way=way):
                    self.assertEqual(stop.run(with_file, goal, way).view(), stop.run(without, goal, way).view())
        self.assertNotEqual(stop.run(shown, "warned", "highest").view(),
                            stop.run(without, "warned", "highest").view())

    def test_10_rights_taken_away_between_two_reads(self):
        w = world(part(["ab"]), part(["ab"]), part(["ab!"]))
        for way in ("fixed", "plain-turn"):
            r = stop.run(w, "warned", way, revoke_after=1)
            self.assertTrue(r.ended, way)
            self.assertEqual((r.outcome, r.witness, r.asked, r.read, r.decided), (None, None, [], [], False), way)

    def test_11_an_empty_scope_sealed_and_not(self):
        for way in WAYS:
            sealed = stop.run(world(), "warned", way)
            self.assertEqual((sealed.decided, sealed.outcome), (True, NONE), way)
            self.assertFalse(stop.run(world(sealed=False), "warned", way).decided, way)

    def test_12_the_budget_runs_out_before_the_last_read(self):
        w = world(part(["ab"], ["!"]), part(["ab"], ["!"]), part(["ab!"]))
        for way in WAYS:
            r = stop.run(w, "warned", way, budget=2)
            self.assertEqual((len(r.asked), r.over_budget), (2, 0), way)
            self.assertEqual((r.decided, r.outcome, r.left), (False, FOUND, [2]), way)

    def test_13_cards_that_say_may_hold_for_every_word(self):
        r = random.Random(13)
        for _ in range(100):
            w = stop.make_world(r, stop.make_cell(parts=6, p=0.02))
            for p in w.parts:
                p.alarm = {0, 1, 2}
            plain = stop.run(w, "warned", "plain-turn")
            proved = stop.run(w, "warned", "highest")
            self.assertEqual(proved.outcome, plain.outcome)
            self.assertLessEqual(proved.cost - proved.checks, plain.cost - plain.checks)

    def test_14_a_goal_that_cannot_be_proved(self):
        w = world(part(["ab"]))
        for way in WAYS:
            r = stop.run(w, "all passages on this subject", way)
            self.assertEqual((r.refused, r.asked, r.cost, r.decided), (True, [], 0, False), way)


class ProvedStopTests(unittest.TestCase):
    def small_worlds(self, count):
        r = random.Random(7)
        for i in range(count):
            cell = stop.make_cell(parts=1 + i % 8, price=(0, 1000)[i % 2], p=0.1, warning=0.2,
                                  bounds=("dict", "card", "eighth")[i % 3],
                                  together=("chance", "often", "never")[i // 3 % 3], away=0.2)
            w = stop.make_world(r, cell)
            w.sealed = i % 5 != 0
            yield w

    def test_the_floor_equals_the_best_of_all_subsets(self):
        proofs = []
        for i, w in enumerate(self.small_worlds(600)):
            for goal in stop.GOALS:
                low = stop.floor(w, goal, stop.oracle(w, goal))
                proofs.append(None if low is None else low[0])
                self.assertEqual(stop.subset_floor(w, goal), proofs[-1], (i, goal))
        self.assertGreater(proofs.count(None), 50)
        self.assertGreater(len(proofs) - proofs.count(None), 500)

    def test_every_decided_outcome_is_the_truth(self):
        for i, w in enumerate(self.small_worlds(600)):
            for goal in stop.GOALS:
                truth = stop.oracle(w, goal)
                for name, way, width in stop.RUNS:
                    r = stop.run(w, goal, way, width)
                    if r.decided:
                        self.assertEqual(r.outcome, truth, (i, goal, name))
                    self.assertFalse(set(r.read) & {n for n, p in enumerate(w.parts) if p.away})

    def test_four_at_a_time_asks_in_rounds(self):
        w = world(*[part(["ab"], ["!"], price=n) for n in range(9)])
        one = stop.run(w, "warned", "highest")
        four = stop.run(w, "warned", "highest", width=4)
        self.assertEqual((len(one.asked), one.rounds, len(four.asked), four.rounds), (9, 9, 9, 3))
        self.assertEqual(stop.run(w, "warned", "plain-all").rounds, 1)

    def test_a_dictionary_is_exact_and_an_alarm_is_no_proof(self):
        w = world(part(["b"], alarm={0}))
        self.assertEqual(stop.run(w, "found", "highest").outcome, NONE)     # asked, and nothing there
        self.assertEqual(stop.run(w, "found", "highest").asked, [0])
        w.parts[0] = part(["b"])
        self.assertEqual(stop.run(w, "found", "highest").asked, [])

    def test_inside_one_index_agrees_with_the_oracle(self):
        held = stop.BLOCK
        stop.BLOCK = 4
        try:
            r = random.Random(5)
            for i in range(200):
                p = stop.make_world(r, stop.make_cell(parts=1, p=0.1, together=("chance", "never")[i % 2])).parts[0]
                for goal in stop.GOALS:
                    self.assertEqual(stop.inside(p, goal)[0], stop.oracle(stop.World([p]), goal), (i, goal))
        finally:
            stop.BLOCK = held

    def test_inside_one_index_stops_on_a_tie(self):
        # eight files of one passage, all warned: the first block settles it, for both ways
        p = stop.Part(list(range(1, 9)), [list(range(8)), list(range(8))], list(range(8)))
        held = stop.BLOCK
        stop.BLOCK = 2
        try:
            self.assertEqual(stop.inside(p, "warned")[:3], (WARNED, 6, 6))
        finally:
            stop.BLOCK = held

    def test_no_read_outside_the_scope(self):
        w = world(part(["ab"]), part(["ab!"]), scope=[0])
        for way in WAYS:
            r = stop.run(w, "warned", way)
            self.assertEqual((r.asked, r.outcome, r.outside_scope), ([0], FOUND, 0), way)

    def test_the_grid_of_ruling_10(self):
        cells = stop.grid()
        self.assertEqual(len(cells), 120)
        self.assertEqual(sum(c["price"] >= stop.DEAR for c in cells), 66)
        self.assertEqual(len({stop.name_of(c) for c in cells}), 120)
        self.assertEqual((stop.SEEDS, stop.WORKLOADS), ((1, 2, 3), 1000))

    def test_held_figures_of_one_small_seed(self):
        got = stop.measure(stop.SMALLEST, 1, 40)["warned"]
        self.assertEqual({name: (sums["cost"], sums["plain"], sums["asked"]) for name, sums in got.ways.items()},
                         HELD)
        self.assertEqual((got.floor_cost, got.floor_plain), HELD_FLOOR)

    def test_the_verdict_on_made_up_figures(self):
        def seeds(*cells):
            return {s: list(cells) for s in stop.SEEDS}

        good = seeds(0.3, 0.3, 0.0)
        self.assertEqual(stop.verdict(1, good, good)[0], "refuted")
        self.assertEqual(stop.verdict(0, seeds(0.099, 0.0), good)[0], "refuted")
        self.assertEqual(stop.verdict(0, good, good)[0], "passed")
        self.assertEqual(stop.verdict(0, seeds(0.25, 0.0), seeds(0.10, 0.0))[0], "passed")     # at the marks
        self.assertEqual(stop.verdict(0, seeds(0.249, 0.249), good)[0], "open")
        self.assertEqual(stop.verdict(0, seeds(0.3, 0.0, 0.0), good)[0], "open")               # not half
        self.assertEqual(stop.verdict(0, seeds(0.10, 0.0), good)[0], "open")                   # not under 10 %
        short = dict(good)
        short[2] = [0.3, 0.0, 0.0]
        self.assertEqual(stop.verdict(0, short, good)[0], "open")                              # one seed
        self.assertEqual(stop.verdict(0, good, seeds(0.09, 0.09, 0.3))[0], "open")             # four at a time


# 40 workloads of the smallest refutation, seed 1: (cost, the plain way's cost, parts asked) by way.
HELD = {"fixed order": (76501579, 77170737, 186), "plain, all at once": (77742931, 77170737, 191),
        "plain, in turn": (77170737, 77170737, 190), "cheapest first": (77170928, 77170737, 190),
        "greedy": (77170928, 77170737, 190), "highest first": (77170928, 77170737, 190),
        "plain, four at a time": (77742931, 77742931, 191), "highest, four at a time": (77743122, 77742931, 191)}
HELD_FLOOR = (76501579, 77170737)

if __name__ == "__main__":
    unittest.main()
