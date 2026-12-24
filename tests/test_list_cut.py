"""S8-T21: `scripts/research/list_cut.py`, the bench of HYP-7.

The page of HYP-7 (docs/vision/research-track/hyp-7-where-a-list-ends.md, on the
branch of S8-T19) is the specification: its worked examples, the special cases it
names, the measures and the borders of the marks, worked by hand. All lists are
invented."""

import contextlib
import importlib.util
import io
import json
import math
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f"research_{name}", REPO / "scripts" / "research" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lc = _load("list_cut")
CUT = {cut.letter: cut for cut in lc.CUTS}
CHECKED = {"asked": 5, "equal": 5, "differing": 0, "above_tight": 0}


def units(held, asked=None):
    return {"held": held, "asked": held if asked is None else asked, "loose": 3 * held, "tight": 2 * held}


def seen(scores, held=12, asked=None):
    return lc.Seen(tuple(scores), units(held, asked))


def k_of(letter, scores, held=12, asked=None, **values):
    return lc.apply_cut(CUT[letter], seen(scores, held, asked), values)


def row(score, grade=None, unit="0", size=10):
    return {"score": score, "lexical": score, "bytes": size, "grade": grade, "unit": unit}


def question(results, half="A", q="01", no_answer=False, refused=False, unit=None, relevant_judged=0):
    return {"q": q, "half": half, "no_answer": no_answer, "refused": refused, "units": unit,
            "relevant_judged": relevant_judged, "results": results}


def run_of(*questions, field="content", label="invented", checked=None):
    return {"schema": "list-cut-run-v2", "set": label, "field": field, "top_k": 100,
            "units_checked": checked or CHECKED, "questions": list(questions)}


def invented_run(label="product", seed=1, questions=480, length=100, field="content", wrong_judged=True):
    """An invented run file. Scores fall; a few stand high; right rows lie mostly near the top.
    `wrong_judged`: rows are judged 2, 1, 0 or not at all; otherwise only right rows are named."""
    r = random.Random(f"{label}|{seed}")
    out = []
    for i in range(questions):
        n = length if r.random() < 0.9 else r.randrange(0, 12)
        no_answer = r.random() < 0.05
        high = r.randrange(0, 8)
        scores = sorted((round((r.uniform(9, 14) if place < high else 3 + r.expovariate(0.8)), 4)
                         for place in range(n)), reverse=True)
        near = r.uniform(1.0, 6.0)
        results = []
        for place, score in enumerate(scores):
            right = not no_answer and r.random() < 0.8 * math.exp(-place / near) + 0.005
            if wrong_judged:
                grade = r.choice((2, 2, 1)) if right else 0
                if r.random() < 0.2:
                    grade = None
            else:
                grade = 2 if right else None
            results.append({"score": score if field == "both" else 1 / (61 + place), "lexical": score,
                            "bytes": r.randint(100, 900), "grade": grade, "unit": f"{i:x}{place:03x}"})
        held = round((scores[0] if scores else 5) * r.uniform(0.7, 1.6), 4)
        out.append(question(results, "AB"[i % 2], f"{i:04x}", no_answer, r.random() < 0.02,
                            units(held, held + (r.uniform(2, 8) if r.random() < 0.2 else 0))))
    return run_of(*out, field=field, label=label)


class WorkedExamples(unittest.TestCase):
    def test_every_cell_of_the_pages_table(self):
        # list, (b) p = 0.5, (c) g = 0 B = 0, (e) q = 0.5 with unit 12, (f) J = 1
        table = (([10, 9, 8, 3, 2.5], 3, 3, 3, 3),
                 ([9, 5, 5, 1, 1], 3, 1, 1, 1),
                 ([5, 5, 5, 2], 3, 3, 0, 3),
                 ([7], 1, 1, 1, 1),
                 ([10, 2], 1, 1, 1, 2),
                 ([], 0, 0, 0, 0))
        for scores, b, c, e, f in table:
            with self.subTest(scores=scores):
                self.assertEqual(k_of("b", scores, p=0.5), b)
                self.assertEqual(k_of("c", scores, g=0.0, B=0), c)
                self.assertEqual(k_of("e", scores, q=0.5, unit="held"), e)
                self.assertEqual(k_of("e", scores, q=0.5, unit="asked"), e)
                self.assertEqual(k_of("f", scores, J=1), f)
        self.assertEqual(k_of("e", [7], held=20, q=0.5, unit="held"), 0)      # 7 is under 10


class Candidates(unittest.TestCase):
    def test_the_403_settings_and_their_values(self):
        self.assertEqual({c.letter: len(c.settings) for c in lc.CUTS},
                         {"a": 100, "b": 20, "c": 24, "d": 16, "e": 60, "eb": 180, "f": 3})
        self.assertEqual(lc.count_settings(lc.CUTS), 403)
        self.assertEqual([s["N"] for s in CUT["a"].settings], list(range(1, 101)))
        self.assertEqual([round(s["p"], 2) for s in CUT["b"].settings][::19], [0.05, 1.0])
        self.assertEqual(sorted({s["g"] for s in CUT["c"].settings}), [0, 0.05, 0.10, 0.15, 0.20, 0.30])
        self.assertEqual(sorted({s["B"] for s in CUT["c"].settings}), [0, 1, 2, 5])
        self.assertEqual([s["t"] for s in CUT["d"].settings], [j / 2 for j in range(1, 17)])
        self.assertEqual(sorted({s["q"] for s in CUT["e"].settings}), [i / 20 for i in range(1, 31)])
        self.assertEqual(sorted({s["p"] for s in CUT["eb"].settings}), [i / 10 for i in range(1, 10)])
        self.assertEqual(sorted({s["q"] for s in CUT["eb"].settings}), [i / 10 for i in range(1, 11)])
        with self.assertRaisesRegex(lc.BadRun, "403"):
            lc.count_settings(lc.CUTS[:-1])
        with mock.patch.object(lc, "CUTS", lc.CUTS[1:]), tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(lc.BadRun):
                lc.measure([(run_of(), False)], folder)

    def test_the_fixed_number_parts_ties_and_no_other_does(self):
        self.assertEqual(k_of("a", [5, 5, 5, 2], N=1), 1)
        self.assertEqual(k_of("a", [5, 5], N=7), 2)
        self.assertEqual(k_of("c", [9, 5, 5, 1, 1], g=0.0, B=1), 3)      # 1 + 1 = 2, then the tie of 5
        self.assertEqual(k_of("e", [5, 4, 4, 4, 1], held=8, q=0.5, unit="held"), 4)    # 4 >= 4
        self.assertEqual(lc.keep_ties((5, 5, 5, 2), 1), 3)
        self.assertEqual(lc.keep_ties((5, 5), 0), 0)                     # nothing kept stays nothing

    def test_special_cases(self):
        for cut in lc.CUTS:
            for values in cut.settings:
                self.assertEqual(lc.apply_cut(cut, seen([]), values), 0)
                if cut.letter not in ("e", "eb"):
                    self.assertEqual(lc.apply_cut(cut, seen([7]), values), 1, (cut.letter, values))
        for letter, values in (("b", {"p": 1.0}), ("c", {"g": 0.0, "B": 0}), ("d", {"t": 8.0}), ("f", {"J": 1})):
            self.assertEqual(k_of(letter, [4] * 12, **values), 12, letter)      # all scores equal
        self.assertEqual(k_of("e", [1], q=0.5, unit="held"), 0)                  # a list of one, emptied
        self.assertEqual(k_of("eb", [1], p=0.9, q=0.1, unit="held"), 0)
        self.assertEqual(k_of("eb", [10, 9, 2], p=0.5, q=0.5, unit="held"), 2)   # s >= 5 and s >= 6
        self.assertEqual(k_of("eb", [10, 9, 2], p=0.9, q=0.1, unit="held"), 2)   # s >= 9 and s >= 1.2

    def test_keep_while_stops_at_the_first_failure(self):
        self.assertEqual(k_of("b", [10, 3, 9], p=0.5), 1)        # a later row that passes is not kept
        self.assertEqual(k_of("e", [10, 3, 9], q=0.5, unit="held"), 1)

    def test_the_largest_gap(self):
        self.assertEqual(k_of("c", [10, 9, 8, 7, 1], g=0.3, B=0), 4)     # gap 6 >= 3
        self.assertEqual(k_of("c", [10, 9, 8], g=0.15, B=0), 3)          # G = 1 < 1.5: all
        self.assertEqual(k_of("c", [10, 9, 8], g=0.10, B=0), 1)          # G = 1 >= 1.0
        self.assertEqual(k_of("c", [10, 2, 1, 0.5], g=0.0, B=5), 4)      # at most n

    def test_jumps(self):
        # h = 0, .4-.2=.2, .45-.4=.05, .85-.6=.25, .9-.8=.1, 1-1=0: jumps at i = 1 and i = 3
        scores = [20, 12, 11, 3, 2, 0]
        self.assertEqual([k_of("f", scores, J=j) for j in (1, 2, 3)], [1, 3, 6])

    def test_a_cut_is_handed_scores_and_units_only(self):
        handed = []

        def spy(given, N):
            handed.append(given)
            return 0

        q = question([row(3, 2, "feed"), row(2, 1, "beef")], unit=units(4), relevant_judged=9)
        with mock.patch.object(lc, "CUTS", (lc.CUTS[0]._replace(function=spy),) + lc.CUTS[1:]):
            lc.Depth(run_of(q), None)
        self.assertEqual(handed[0], lc.Seen((3, 2), units(4)))
        self.assertEqual(lc.Seen._fields, ("scores", "units"))
        self.assertNotIn("feed", repr(handed[0]))

    def test_the_deciding_score_and_a_rise(self):
        q = question([{"score": 0.5, "lexical": 2.0, "bytes": 1, "grade": None, "unit": "a"},
                      {"score": 0.1, "lexical": 9.0, "bytes": 1, "grade": None, "unit": "b"}])
        content, both = run_of(q), run_of(q, field="both")
        lc.check_run(content)
        self.assertEqual(lc.deciding_scores(content, q, None), (2.0, 9.0))
        self.assertEqual(lc.deciding_scores(both, q, None), (0.5, 0.1))
        self.assertEqual(lc.rises(content), {"lists": 1, "places": 1})
        self.assertEqual(lc.rises(both), {"lists": 0, "places": 0})


class Surprise(unittest.TestCase):
    def test_the_fit_gives_back_the_two_numbers_of_a_known_curve(self):
        # the quantiles of F(y) = 1 - exp(-ln(1 + theta y) / xi) with theta = 0.8, xi = 0.4
        m = 2000
        y = [(math.exp(-0.4 * math.log(1 - (i - 0.5) / m)) - 1) / 0.8 for i in range(1, m + 1)]
        theta, xi, _M = lc.fit(y)
        self.assertAlmostEqual(theta / 0.8, 1.0, delta=0.15)
        self.assertAlmostEqual(xi / 0.4, 1.0, delta=0.1)
        self.assertLess(lc.misfit(lc.fit(y), y), 0.01)

    def test_step_3_and_step_5_by_hand(self):
        # y = 0, 2: M = 1. theta = 0 is worth -2 (ln 1 + 1) = -2; theta > 0 is worth -2 (ln(xi/theta) + 1 + xi)
        def worth(theta):
            xi = math.log(1 + 2 * theta) / 2
            return -2 * (math.log(xi / theta) + 1 + xi)

        thetas = [10 ** (-2 + j / 20) for j in range(81)]
        best = max([0.0, *thetas], key=lambda t: -2.0 if t == 0 else worth(t))
        self.assertEqual(lc.fit([0.0, 2.0])[0], best)
        # theta = 0, M = 1: F(0) = 0, F(2) = 1 - exp(-2); W = 1/24 + (0 - 1/4)^2 + (F(2) - 3/4)^2
        self.assertAlmostEqual(lc.misfit((0.0, None, 1.0), [0.0, 2.0]),
                               1 / 24 + 1 / 16 + (1 - math.exp(-2) - 0.75) ** 2, places=15)
        self.assertIsNone(lc.fit([0.0, 0.0]))

    def test_nine_and_equal_scores_are_kept_whole(self):
        for scores in (list(range(9, 0, -1)), [3] * 20):
            self.assertIsNone(lc.surprises(tuple(scores)))
            self.assertEqual(k_of("d", scores, t=8.0), len(scores))

    def test_what_stands_out_is_kept_and_k_may_be_0(self):
        bulk = [1 - math.log(1 - (i - 0.5) / 50) for i in range(1, 51)]    # quantiles of an exponential
        smooth = sorted(bulk, reverse=True)
        self.assertEqual(k_of("d", smooth, t=8.0), 0)
        out = [22, 21, 20] + smooth
        self.assertEqual(k_of("d", out, t=8.0), 3)
        self.assertGreater(lc.surprises(tuple(out))[2], 8)


# Six rows; row 2 is not judged; the unit u1 has two passages (rows 1 and 4).
SIX = [row(10, 2, "u1", 100), row(8, None, "u2", 200), row(6, 1, "u3", 300), row(4, 2, "u1", 400),
       row(2, 0, "u4", 500), row(1, 2, "u5", 600)]


class Measures(unittest.TestCase):
    def table(self, view):
        return lc.Depth(run_of(question(SIX)), None).tables("A", view)[0]

    def test_four_kept_in_each_view(self):
        # decides: rows 1, 4, 6 are right (R = 3, two units). k = 4: r = 2, F = 2 x 2 / (4 + 3) = 4/7
        got = lc.one(self.table("decides"), 4)
        self.assertEqual(got, lc.One(4 / 7, 2 / 4, 2 / 3, False, 4, 1000, 1, 1 / 2))
        # second reading: row 2 is taken out: 3 counted, r = 2, F = 4 / 6, 800 bytes
        got = lc.one(self.table("second reading"), 4)
        self.assertEqual(got, lc.One(4 / 6, 2 / 3, 2 / 3, False, 3, 800, 1, 1 / 2))
        # grade 2 or 1: rows 1, 3, 4, 6 (R = 4, units u1, u3, u5): r = 3, F = 6 / 8
        got = lc.one(self.table("grade 2 or 1"), 4)
        self.assertEqual(got, lc.One(6 / 8, 3 / 4, 3 / 4, False, 4, 1000, 2, 2 / 3))

    def test_nothing_kept_and_harm(self):
        self.assertEqual(lc.one(self.table("decides"), 0), lc.One(0.0, 0.0, 0.0, True, 0, 0, 0, 0.0))

    def test_only_questions_with_something_right_are_in_the_means(self):
        run = run_of(question(SIX), question([row(2, 0), row(1, None)], q="02"),
                     question([row(2, 0)], q="03", no_answer=True), question([], q="04"))
        depth = lc.Depth(run, None)
        got = lc.figures(depth.tables("A", "decides"), [2, 2, 0, 0], depth.questions["A"])
        self.assertEqual((got["questions"], got["kept"], got["recall"]), (1, 2, 1 / 3))
        self.assertEqual(got["nothing_there"]["missed"],
                         {"questions": 2, "shown_mean": 1.0, "shown_median": 1.0, "empty_share": 0.5})
        self.assertEqual(got["nothing_there"]["no_answer"],
                         {"questions": 1, "shown_mean": 0.0, "shown_median": 0, "empty_share": 1.0})

    def test_the_oracle_takes_the_smallest_k_from_1(self):
        # F(k) = 2r / (k + 3) for SIX: 1/2, 2/5, 1/3, 4/7, 1/2, 2/3
        self.assertEqual(lc.oracle_ks([self.table("decides")]), [6])
        tie = lc.Depth(run_of(question([row(4, 2), row(3, 0), row(2, 0), row(1, 2)])), None)
        self.assertEqual(lc.oracle_ks(tie.tables("A", "decides")), [1])       # F = 2/3 at k = 1 and at k = 4
        none = lc.Depth(run_of(question([row(1, 0)])), None)
        self.assertEqual(lc.oracle_ks(none.tables("A", "decides")), [0])

    def test_the_first_ten_are_counted_as_a_list_of_their_own(self):
        rows = [row(20 - i, 2 if i in (0, 11) else 0) for i in range(12)]
        depth = lc.Depth(run_of(question(rows)), 10)
        self.assertEqual(depth.tables("A", "decides")[0][0], 1)          # the right row 12 is not there
        self.assertEqual(len(depth.seen["A"][0].scores), 10)


def fig(F, kept, harmed=0, recall=1.0, precision=0.5, questions=100):
    return {"questions": questions, "F": F, "kept": kept, "harmed": harmed, "recall": recall,
            "precision": precision}


class Choosing(unittest.TestCase):
    def test_balanced(self):
        rows = [fig(0.5, 9), fig(0.6, 5, harmed=3), fig(0.5, 4), fig(0.4, 1)]
        self.assertEqual(lc.pick("balanced", rows), 1)
        self.assertEqual(lc.pick("balanced", rows, [2, 2, 2, 2]), 2)    # the harmful one is out; tie: less kept
        self.assertEqual(lc.pick("balanced", [fig(0.5, 9, 4), fig(0.6, 5, 3)], [2, 2]), 1)     # none: all
        self.assertEqual(lc.pick("balanced", [fig(0.5, 4), fig(0.5 + 1e-13, 4)]), 0)           # page order
        self.assertIsNone(lc.pick("balanced", [fig(None, None, questions=0)]))

    def test_broad(self):
        rows = [fig(0, 3, harmed=2, recall=0.90), fig(0, 1, harmed=3, recall=0.95), fig(0, 2, recall=0.8999),
                fig(0, 5)]
        self.assertEqual(lc.pick("broad", rows), 0)      # 2 % harm and recall 0.90 are at the limits
        self.assertIsNone(lc.pick("broad", rows[1:3]))

    def test_strict(self):
        rows = [fig(0, 3, harmed=10, precision=0.7), fig(0, 1, harmed=11, precision=0.9), fig(0, 2, precision=0.7)]
        self.assertEqual(lc.pick("strict", rows), 2)     # 10 % harm is in; the tie goes to less kept
        self.assertIsNone(lc.pick("strict", rows[1:2]))

    def test_broad_keeps_the_first_result_and_its_ties(self):
        self.assertEqual(lc.keep_first(seen([4, 4, 1]), 0), 2)
        self.assertEqual(lc.keep_first(seen([4, 1]), 2), 2)
        self.assertEqual(lc.keep_first(seen([]), 0), 0)


def pair(F, fixed_F, harmed=0, fixed_harmed=0, low=0.001):
    return {"cut": {"F": F, "harmed": harmed, "questions": 100}, "fixed": {"F": fixed_F, "harmed": fixed_harmed},
            "minus_fixed": {"F": {"low": low}}}


class Marks(unittest.TestCase):
    def verdict(self, gain=0.03, oracle=0.1, swapped=0.01, **more):
        swapped_harm = more.pop("swapped_harm", 0)
        return lc.balanced_verdict(0.5 + oracle, 0.5, pair(0.5 + gain, 0.5, **more),
                                   pair(0.5 + swapped, 0.5, harmed=swapped_harm))

    def test_the_borders(self):
        self.assertEqual(self.verdict(), "passed")
        self.assertEqual(self.verdict(gain=0.029999), "open")
        self.assertEqual(self.verdict(low=0.0), "open")
        self.assertEqual(self.verdict(harmed=1), "open")             # one more harmed question
        self.assertEqual(self.verdict(swapped=0.009999), "open")
        self.assertEqual(self.verdict(swapped_harm=1), "open")
        self.assertEqual(self.verdict(gain=0.01), "open")
        self.assertEqual(self.verdict(gain=0.009999), "refuted")
        self.assertEqual(self.verdict(gain=-0.2), "refuted")
        self.assertEqual(self.verdict(oracle=0.05), "passed")
        self.assertEqual(self.verdict(oracle=0.049999), "the idea ends")

    def test_broad_and_strict(self):
        def step(aim, **cut):
            base = {"questions": 100, "harmed": 3, "recall": 0.85, "kept": 8.0, "precision": 0.53}
            return lc.step_mark(aim, {"cut": dict(base, **cut), "fixed": {"kept": 10.0, "precision": 0.50}})

        yes, no = "worth offering", "not worth offering"
        self.assertEqual((step("broad"), step("broad", harmed=4), step("broad", recall=0.849999),
                          step("broad", kept=8.0001)), (yes, no, no, no))
        self.assertEqual((step("strict", harmed=12), step("strict", harmed=13), step("strict", precision=0.529999)),
                         (yes, no, no))

    def test_two_readings_that_differ_are_open(self):
        self.assertEqual(lc.of_both_readings("passed", "passed"), "passed")
        self.assertEqual(lc.of_both_readings("passed", "refuted"), "open")
        self.assertEqual(lc.of_both_readings("refuted", None), "refuted")

    def test_the_sentence(self):
        self.assertEqual(lc.sentence(["passed", "passed", "refuted"]), "the sentence stands")
        self.assertEqual(lc.sentence(["the idea ends", "passed", "refuted"]), "the sentence falls")
        self.assertEqual(lc.sentence(["passed", "open", "refuted"]), "open")

    def test_the_interval(self):
        self.assertEqual(lc.interval([0.25] * 3), {"mean": 0.25, "over": 3, "low": 0.25, "high": 0.25})
        self.assertIsNone(lc.interval([])["mean"])
        values = [0.0, 1.0, 1.0, 0.0, -0.5]
        r = random.Random(7)
        means = sorted(sum(values[i] for i in r.choices(range(5), k=5)) / 5 for _ in range(10000))
        got = lc.interval(values)
        self.assertEqual((got["low"], got["high"]), (means[250], means[9749]))
        self.assertEqual((lc.SEED, lc.DRAWS), (7, 10000))


class Guarded(dict):
    """A row of half B that notes whether named.json was there when its grade was read."""

    def __init__(self, row_, named, log):
        super().__init__(row_)
        self.named, self.log = named, log

    def __getitem__(self, key):
        if key == "grade":
            self.log.append(self.named.exists())
        return super().__getitem__(key)

    def get(self, key, default=None):
        return self[key] if key in self else default


def small(label="product", seed=2, **more):
    return invented_run(label, seed, questions=30, length=14, **more)


def outputs(folder):
    return {name: (Path(folder) / name).read_text() for name in ("named.json", "result.json", "table.md")}


class WholeRun(unittest.TestCase):
    def measure(self, runs):
        with tempfile.TemporaryDirectory() as folder:
            result = lc.measure(runs, folder, count=200)
            return result, outputs(folder)

    def test_named_before_judged(self):
        with tempfile.TemporaryDirectory() as folder:
            runs, log = [small(), small("text", wrong_judged=False)], []
            for run in runs:
                for q in run["questions"]:
                    if q["half"] == "B":
                        q["results"] = [Guarded(r, Path(folder) / "named.json", log) for r in q["results"]]
            lc.measure([(run, True) for run in runs], folder, count=50)
            self.assertGreater(len(log), 100)
            self.assertTrue(all(log))           # no grade of half B was read before the file was there

    def test_named_json_does_not_move_with_the_grades_of_half_b(self):
        run = small()
        _, before = self.measure([(run, True)])
        r = random.Random(9)
        for q in run["questions"]:
            if q["half"] == "B":
                for x in q["results"]:
                    x["grade"] = r.choice((0, 1, 2, None))
        _, after = self.measure([(run, True)])
        self.assertEqual(before["named.json"], after["named.json"])
        self.assertNotEqual(before["result.json"], after["result.json"])

    def test_the_same_input_gives_the_same_bytes_and_no_q_of_half_b(self):
        run = small()
        for q in run["questions"]:
            if q["half"] == "B":
                q["q"] = "bbbb" + q["q"]
        _, first = self.measure([(run, True)])
        lc.draws.cache_clear()
        lc.surprises.cache_clear()
        _, second = self.measure([(run, True)])
        self.assertEqual(first, second)
        for text in first.values():
            self.assertNotIn("bbbb", text)

    def test_three_deciding_files_give_the_sentence(self):
        runs = [(small(), True), (small("text", wrong_judged=False), True),
                (small("tamil", wrong_judged=False), True), (small("text", field="both"), False)]
        result, out = self.measure(runs)
        self.assertIn(result["sentence"], ("the sentence stands", "the sentence falls", "open"))
        self.assertIn(result["sentence"], out["table.md"])
        product, text = result["files"][0], result["files"][1]
        whole = product["depths"]["whole"]
        self.assertEqual(len(whole["every_setting"]), 403)
        self.assertEqual(sorted(whole["marks"]["second reading"]), ["balanced", "broad", "strict"])
        # no row judged wrong: recall and harm alone, and no second mark
        second = text["depths"]["whole"]
        self.assertIsNone(second["marks"]["second reading"])
        fixed = second["views"]["second reading"]["balanced"]["fixed"]
        self.assertEqual(sorted(fixed), sorted([*lc.RECALL_AND_HARM, "setting"]))
        self.assertIsNone(self.measure([(small(), True)])[0]["sentence"])

    def test_refused_deciding_files(self):
        for runs in ([(small(field="both"), True)], [(small(), True), (small(), True)]):
            with self.assertRaises(lc.BadRun):
                self.measure(runs)

    def test_a_failed_check_of_the_unit_drops_e_and_eb(self):
        for key in ("differing", "above_tight"):
            run = small()
            run["units_checked"] = dict(CHECKED, **{key: 1})
            result, out = self.measure([(run, True)])
            whole = result["files"][0]["depths"]["whole"]
            self.assertEqual({x["setting"]["letter"] for x in whole["every_setting"]}, {"a", "b", "c", "d", "f"})
            self.assertNotIn('"e"', out["named.json"])
            self.assertIn("NOT judged", out["table.md"])

    def test_a_question_without_units_is_cannot(self):
        run = small()
        for q in run["questions"][:6]:
            q["units"] = None
        result, _ = self.measure([(run, True)])
        whole = result["files"][0]["depths"]["whole"]
        cannot = {x["setting"]["letter"]: x["halves"]["A"]["cannot"] for x in whole["every_setting"]}
        self.assertGreater(cannot["e"], 0)
        self.assertEqual(cannot["b"], 0)

    def test_bad_files(self):
        lc.check_run(run_of(question([row(1)])))
        for change in (dict(score=float("nan")), dict(bytes=-1), dict(lexical=None)):
            with self.subTest(change=change), self.assertRaises(lc.BadRun):
                lc.check_run(run_of(question([dict(row(1), **change)])))
        lc.check_run(run_of(question([dict(row(1), lexical=None)]), field="both"))
        with self.assertRaises(lc.BadRun):
            lc.check_run(dict(run_of(), schema="list-cut-run-v1"))
        # a fault in half B is said without its q
        for grade in (3, True):
            bad = run_of(question([row(1, grade)], half="B", q="bbbb"))
            with self.assertRaises(lc.BadRun) as caught:
                lc.check_grades(lc.check_run(bad), "B")
            self.assertNotIn("bbbb", str(caught.exception))
        with self.assertRaisesRegex(lc.BadRun, "question aaaa"):
            lc.check_grades(run_of(question([row(1, 3)], q="aaaa")), "A")

    def test_the_command(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run.json"
            path.write_text(json.dumps(run_of(question([row(2, 2), row(1, 0)], unit=units(2)),
                                              question([row(2, 0), row(1, 2)], half="B", q="02", unit=units(2)))))
            out = Path(folder) / "out"
            with contextlib.redirect_stdout(io.StringIO()) as said, contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(lc.main(["--deciding", str(path), "--out", str(out)]), 0)
            self.assertEqual(said.getvalue(), (out / "table.md").read_text())
            self.assertNotIn(folder, said.getvalue())
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(lc.main([str(path.with_name("none.json")), "--out", str(out)]), 1)


if __name__ == "__main__":
    unittest.main()
