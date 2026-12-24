"""S8-T21: `scripts/research/list_cut.py`, the cuts of a ranked list and their measures.

Each cut and each measure is worked by hand, with the arithmetic in comments;
the choice on one half and the judging on the other; the oracle; the refusal of
a list whose scores rise; that a cut cannot reach a grade; the same bytes for
the same input. All lists are invented."""

import contextlib
import importlib.util
import io
import json
import math
import random
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f"research_{name}", REPO / "scripts" / "research" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lc = _load("list_cut")
STRICT, STRICT_OUT, LENIENT, LENIENT_OUT = list(lc.VIEWS)
CUTS = {cut.name: cut for cut in lc.CUTS}


def row(score, grade=0, unit=None, lexical=None, size=10):
    return {"score": score, "lexical": score if lexical is None else lexical, "bytes": size, "grade": grade,
            "unit": unit or f"{int(score * 1000) & 0xffffff:x}-{grade}"}


def question(results, half="A", q="01", no_answer=False, refused=False, bound=None, relevant_judged=0):
    return {"q": q, "half": half, "no_answer": no_answer, "refused": refused, "bound": bound,
            "relevant_judged": relevant_judged, "results": results}


def run_of(*questions):
    return {"schema": "list-cut-run-v1", "set": "invented", "field": "content", "top_k": 100,
            "questions": list(questions)}


def seen(scores, lexical=None, bound=None):
    lexical = scores if lexical is None else lexical
    return lc.Seen(tuple(lc.Row(s, x, 10) for s, x in zip(scores, lexical)), bound)


def kept(name, seen_list, **settings):
    return CUTS[name].function(seen_list, **settings)


def invented_run(seed=1, questions=480, length=100):
    """An invented run file: scores fall, relevant rows lie mostly near the top."""
    r = random.Random(seed)
    out = []
    for i in range(questions):
        no_answer = r.random() < 0.05
        score, results = r.uniform(12, 30), []
        near = r.uniform(2, 15)
        for place in range(length):
            score = max(0.01, score - r.expovariate(8 if r.random() < 0.95 else 0.4))
            relevant = not no_answer and r.random() < 0.7 * math.exp(-place / near) + 0.01
            grade = r.choice((2, 2, 1)) if relevant else 0
            if r.random() < 0.2:
                grade = None
            unit = results[-1]["unit"] if results and r.random() < 0.1 else f"{i:x}{place:03x}"
            results.append({"score": round(score, 4), "lexical": round(score * r.uniform(0.6, 1), 4),
                            "bytes": r.randint(100, 900), "grade": grade, "unit": unit})
        top = max(x["lexical"] for x in results)
        bound = None if r.random() < 0.03 else round(top / r.uniform(0.4, 0.95), 4)
        out.append(question(results, "AB"[i % 2], f"{i:04x}", no_answer, r.random() < 0.02, bound))
    return run_of(*out)


class Cuts(unittest.TestCase):
    def test_the_grids_of_ruling_4(self):
        sizes = {cut.name: len(lc.settings_of(cut)) for cut in lc.CUTS}
        # 1..100; 0.05..0.95 by 0.05 is 19, and 0.99; five m; 19; 19 x 20; one
        self.assertEqual(sizes, {"fixed": 100, "share_of_best": 20, "largest_gap": 5, "share_of_bound": 19,
                                 "bound_and_best": 380, "none": 1})
        self.assertEqual(CUTS["fixed"].grid["k"], tuple(range(1, 101)))
        self.assertEqual([round(r * 100) for r in CUTS["share_of_best"].grid["r"]],
                         list(range(5, 100, 5)) + [99])
        self.assertEqual(CUTS["largest_gap"].grid["m"], (5, 10, 20, 50, 100))

    def test_fixed_and_none(self):
        two = seen([3, 2])
        self.assertEqual((kept("fixed", two, k=1), kept("fixed", two, k=2), kept("fixed", two, k=3)), (1, 2, 2))
        self.assertEqual((kept("fixed", seen([]), k=5), kept("none", seen([])), kept("none", two)), (0, 0, 2))

    def test_share_of_best(self):
        five = seen([10, 8, 5, 5, 1])
        self.assertEqual(kept("share_of_best", five, r=0.5), 4)      # 5 >= 0.5 x 10, both rows at the threshold
        self.assertEqual(kept("share_of_best", five, r=0.8), 2)      # 8 >= 8
        self.assertEqual(kept("share_of_best", five, r=0.99), 1)     # 9.9: only the first
        self.assertEqual(kept("share_of_best", seen([]), r=0.5), 0)
        self.assertEqual(kept("share_of_best", seen([7]), r=0.99), 1)
        self.assertEqual(kept("share_of_best", seen([3, 3, 3]), r=0.99), 3)
        self.assertEqual(kept("share_of_best", seen([5, 0]), r=0.05), 1)        # 0 < 0.25
        # a threshold that binary products miss: 0.55 x 100 is 55.00000000000001
        self.assertEqual(kept("share_of_best", seen([100, 55]), r=0.55), 2)

    def test_share_of_best_with_scores_of_0_or_below(self):
        self.assertEqual(kept("share_of_best", seen([0, 0, -1]), r=0.5), 2)     # threshold 0
        self.assertEqual(kept("share_of_best", seen([-1, -2]), r=0.5), 0)       # -1 < -0.5: nothing

    def test_largest_gap(self):
        self.assertEqual(kept("largest_gap", seen([10, 9, 8, 7, 1]), m=5), 4)   # falls 1 1 1 6: at the very end
        # seven rows: the first six give falls 1 1 1 1 1, so m=5 keeps 1; m=10 sees the fall of 15
        seven = seen([20, 19, 18, 17, 16, 15, 0])
        self.assertEqual((kept("largest_gap", seven, m=5), kept("largest_gap", seven, m=10)), (1, 6))
        self.assertEqual(kept("largest_gap", seen([10, 7, 4]), m=5), 1)         # two falls of 3: the first
        self.assertEqual(kept("largest_gap", seen([3, 3, 3]), m=5), 1)          # all falls 0
        self.assertEqual(kept("largest_gap", seen([4]), m=5), 1)
        self.assertEqual(kept("largest_gap", seen([]), m=5), 0)

    def test_share_of_bound(self):
        four = seen([10, 9, 7, 5], [18, 4, 10, 2], bound=20)
        # threshold 10: rows 1 and 3 pass, so the list ends after row 3 (row 2 is kept with them)
        self.assertEqual(kept("share_of_bound", four, r=0.5), 3)
        self.assertEqual(kept("share_of_bound", four, r=0.9), 1)                # 18 >= 18
        self.assertEqual(kept("share_of_bound", four, r=0.95), 0)               # 19: nothing
        self.assertEqual(kept("share_of_bound", seen([], bound=20), r=0.5), 0)
        self.assertEqual(kept("share_of_bound", seen([2, 1], [1, 0], bound=0), r=0.5), 2)   # both >= 0

    def test_a_missing_bound_or_lexical_score_is_cannot(self):
        for missing in (seen([2, 1], bound=None), lc.Seen((lc.Row(2, 2, 1), lc.Row(1, None, 1)), 5.0),
                        seen([], bound=None)):
            self.assertIsNone(kept("share_of_bound", missing, r=0.5))
            self.assertIsNone(kept("bound_and_best", missing, r=0.5, s=0.5))

    def test_bound_and_best(self):
        four = seen([10, 9, 7, 5], [18, 4, 12, 20], bound=20)    # rows 1, 3, 4 pass 0.5 of the bound
        self.assertEqual(kept("bound_and_best", four, r=0.5, s=0.8), 1)   # scores >= 8: rows 1, 2; row 2 fails
        self.assertEqual(kept("bound_and_best", four, r=0.5, s=0.7), 3)   # scores >= 7: rows 1 to 3
        self.assertEqual(kept("bound_and_best", four, r=0.5, s=0.5), 4)
        self.assertEqual(kept("bound_and_best", four, r=0.95, s=0.99), 0)  # row 1: 18 < 19


class Blindness(unittest.TestCase):
    def test_a_cut_is_handed_no_grade_unit_or_count(self):
        handed = []

        def spy(given):
            handed.append(given)
            return len(given.rows)

        q = question([row(3, 2, "feed"), row(2, 1, "beef")], bound=4.0, relevant_judged=7)
        result = lc.evaluate(run_of(q), count=10, cuts=(lc.Cut("fixed", {"k": (1,)}, lc.cut_fixed),
                                                        lc.Cut("spy", {}, spy)))
        self.assertIn("spy", result["cuts"])
        self.assertEqual(handed, [lc.Seen((lc.Row(3, 3, 10), lc.Row(2, 2, 10)), 4.0)])
        self.assertEqual((lc.Seen._fields, lc.Row._fields), (("rows", "bound"), ("score", "lexical", "bytes")))
        for thing in (handed[0], *handed[0].rows):
            for name in ("grade", "unit", "relevant_judged"):
                self.assertFalse(hasattr(thing, name))
        self.assertNotIn("feed", repr(handed[0]))

    def test_no_cut_changes_with_the_grades(self):
        run = invented_run(seed=3, questions=20, length=30)
        r = random.Random(4)
        for q in run["questions"]:
            before = lc.seen_by_a_cut(q)
            other = dict(q, relevant_judged=99,
                         results=[dict(x, grade=r.choice((0, 1, 2, None)), unit="0") for x in q["results"]])
            self.assertEqual(lc.seen_by_a_cut(other), before)


# Six rows; the unit u1 has two passages (rows 1 and 4); row 2 is not judged.
SIX = [row(10, 2, "u1", size=100), row(8, None, "u2", size=200), row(6, 1, "u3", size=300),
       row(4, 2, "u1", size=400), row(2, 0, "u4", size=500), row(1, 2, "u5", size=600)]


class Measures(unittest.TestCase):
    def check(self, view, n, rows, size, hits, units, precision, recall, harmonic, harm=0):
        got = lc.measures(SIX, view)[n]
        self.assertEqual((got.rows_kept, got.bytes_kept, got.relevant_rows, got.relevant_units, got.harm),
                         (rows, size, hits, units, harm), view)
        for value, truth in ((got.precision, precision), (got.recall, recall), (got.harmonic, harmonic)):
            self.assertAlmostEqual(value, truth, places=12, msg=view)
        self.assertEqual((got.rows_sent, got.bytes_sent), (n, sum((100, 200, 300, 400, 500, 600)[:n])))

    def test_four_rows_in_each_view(self):
        # strict: relevant units in the whole list are u1 and u5 (2); lenient: u1, u3, u5 (3)
        # rows 1 and 4 (grade 2) are one unit, u1
        self.check(STRICT, 4, 4, 1000, 2, 1, 2 / 4, 1 / 2, 1 / 2)
        # row 2 is left out: rows 1, 3, 4; P = 2/3, R = 1/2, H = 2PR/(P+R) = (2/3)/(7/6) = 4/7
        self.check(STRICT_OUT, 4, 3, 800, 2, 1, 2 / 3, 1 / 2, 4 / 7)
        # P = 3/4, R = 2/3, H = 1/(17/12) = 12/17
        self.check(LENIENT, 4, 4, 1000, 3, 2, 3 / 4, 2 / 3, 12 / 17)
        # P = 1, R = 2/3, H = (4/3)/(5/3) = 4/5
        self.check(LENIENT_OUT, 4, 3, 800, 3, 2, 1.0, 2 / 3, 4 / 5)

    def test_nothing_kept(self):
        got = lc.measures(SIX, STRICT)[0]
        self.assertEqual((got.precision, got.recall, got.harmonic, got.harm), (None, 0.0, 0.0, 1))

    def test_rows_kept_that_are_all_not_judged(self):
        table = lc.measures([row(2, None, "a"), row(1, 2, "b")], STRICT_OUT)
        got = table[1]
        self.assertEqual((got.rows_kept, got.rows_sent, got.precision, got.harmonic, got.harm), (0, 1, None, 0.0, 1))
        self.assertEqual(table[2].harmonic, 1.0)

    def test_a_list_that_holds_nothing_relevant(self):
        table = lc.measures([row(2, 0, "a"), row(1, None, "b")], STRICT)
        self.assertEqual([(m.recall, m.harmonic, m.harm) for m in table], [(None, None, None)] * 3)
        self.assertEqual([m.precision for m in table], [None, 0.0, 0.0])
        self.assertEqual(lc.oracle_n(table), 0)

    def test_relevant_rows_and_units_are_not_the_same(self):
        got = lc.measures([row(2, 2, "u"), row(1, 2, "u")], STRICT)[2]
        self.assertEqual((got.relevant_rows, got.relevant_units, got.precision, got.recall), (2, 1, 1.0, 1.0))

    def test_the_oracle_takes_the_smallest_n_of_the_best(self):
        # strict: H at n = 1..6 is 2/3, 1/2, 2/5, 1/2, 4/9, 2/3: rows 1 and 6 tie
        table = lc.measures(SIX, STRICT)
        self.assertEqual([table[n].harmonic for n in (1, 6)], [2 / 3, 2 / 3])
        self.assertEqual(lc.oracle_n(table), 1)
        # lenient, left out: H(5 rows judged) = 2 x (4/5) x 1 / (9/5) = 8/9 at n = 6, above 4/5 at n = 3 and 4
        self.assertEqual(lc.oracle_n(lc.measures(SIX, LENIENT_OUT)), 6)


def ranked(half, q, relevant, length=4, **more):
    """A list of `length` rows with scores length..1 whose rows `relevant` (from 1) are grade 2."""
    return question([row(length + 1 - i, 2 if i in relevant else 0, f"{q}-{i}") for i in range(1, length + 1)],
                    half, q, **more)


class OverQuestions(unittest.TestCase):
    def test_chosen_on_one_half_and_judged_on_the_other(self):
        # half A wants k = 1 (H = 1 there); half B wants k = 3 (H = 1 there)
        run = run_of(ranked("A", "a1", {1}), ranked("A", "a2", {1}), ranked("B", "b1", {1, 2, 3}))
        fixed = lc.evaluate(run, count=50)["cuts"]["fixed"]["chosen"][STRICT]
        self.assertEqual((fixed["judged_on_B"]["chosen_on"], fixed["judged_on_B"]["settings"]), ("A", {"k": 1}))
        self.assertEqual((fixed["judged_on_A"]["chosen_on"], fixed["judged_on_A"]["settings"]), ("B", {"k": 3}))
        # k = 1 on B: P = 1, R = 1/3, H = 1/2.  k = 3 on A: P = 1/3, R = 1, H = 1/2
        self.assertEqual(fixed["judged_on_B"]["figures"]["harmonic"], {"mean": 0.5, "over": 1})
        self.assertEqual(fixed["judged_on_A"]["figures"]["harmonic"], {"mean": 0.5, "over": 2})
        self.assertEqual(fixed["mean_of_the_two"]["figures"]["harmonic"], {"mean": 0.5, "over": 3})
        self.assertEqual(fixed["mean_of_the_two"]["figures"]["rows_kept"]["mean"], 2.0)     # (3 + 1) / 2
        # the oracle has H = 1 on every question, so the difference is -1/2
        self.assertEqual(fixed["mean_of_the_two"]["minus_oracle"]["harmonic"],
                         {"mean": -0.5, "over": 3, "low": -0.5, "high": -0.5})

    def test_the_difference_to_the_best_fixed_number(self):
        run = run_of(ranked("A", "a1", {1}), ranked("B", "b1", {1, 2, 3}))
        out = lc.evaluate(run, count=50)["cuts"]
        # none keeps 4 rows: on A P = 1/4, R = 1, H = 2/5; on B P = 3/4, H = 6/7
        # best fixed judged on A is k = 3 (chosen on B): H = 1/2; on B it is k = 1: H = 1/2
        none = out["none"]["chosen"][STRICT]
        self.assertAlmostEqual(none["judged_on_A"]["minus_best_fixed"]["harmonic"]["mean"], 2 / 5 - 1 / 2, places=12)
        self.assertAlmostEqual(none["judged_on_B"]["minus_best_fixed"]["harmonic"]["mean"], 6 / 7 - 1 / 2, places=12)
        self.assertAlmostEqual(none["mean_of_the_two"]["minus_best_fixed"]["harmonic"]["mean"],
                               (-1 / 10 + 5 / 14) / 2, places=12)
        own = out["fixed"]["chosen"][STRICT]["mean_of_the_two"]["minus_best_fixed"]["harmonic"]
        self.assertEqual((own["mean"], own["low"], own["high"]), (0.0, 0.0, 0.0))

    def test_a_tie_goes_to_the_setting_that_keeps_more(self):
        # relevant rows 1 and 4: k = 1 gives P = 1, R = 1/2; k = 4 gives P = 1/2, R = 1: H = 2/3 both.
        # k = 4 to 100 keep the same rows: the first of the grid.
        run = run_of(ranked("A", "a1", {1, 4}), ranked("B", "b1", {1, 4}))
        judged = lc.evaluate(run, count=10)["cuts"]["fixed"]["chosen"][STRICT]["judged_on_B"]
        self.assertEqual(judged["settings"], {"k": 4})
        self.assertEqual(lc.choose([(0.5, 9), (0.5 + 1e-13, 1), (0.4, 50)]), 0)
        self.assertEqual(lc.choose([(0.5, 1), (0.5, 9), (0.5, 9)]), 1)
        self.assertEqual(lc.choose([(0.6, 1), (0.5, 9)]), 0)
        self.assertEqual(lc.choose([(None, 3), (0.1, 1)]), 1)
        self.assertIsNone(lc.choose([(None, 3)]))

    def test_groups_harm_and_what_is_left_out(self):
        run = run_of(
            ranked("A", "a1", {3}),                                   # fixed k=1 and 2 harm it
            ranked("A", "a2", set()),                                 # nothing relevant
            ranked("A", "a3", set(), no_answer=True),
            ranked("A", "a4", {1}, refused=True),
            question([], "A", "a5"),
            ranked("B", "b1", {1}, bound=8.0))
        out = lc.evaluate(run, count=10)
        g = out["groups"]["A"]
        self.assertEqual({k: g[k] for k in ("questions", "refused", "no_answer", "empty_list", "bound_null")},
                         {"questions": 5, "refused": 1, "no_answer": 1, "empty_list": 1, "bound_null": 4})
        self.assertEqual(g["nothing_relevant"][STRICT], 2)                        # a2 and the empty list
        one = out["cuts"]["fixed"]["settings"][0]["figures"][STRICT]["A"]         # k = 1
        self.assertEqual(one["questions"], 4)                                     # the refused one is out
        self.assertEqual(one["harm"], {"mean": 1.0, "over": 1})                   # only a1 held something
        self.assertEqual((one["harmonic"], one["no_recall"], one["no_precision"]), ({"mean": 0.0, "over": 1}, 3, 1))
        self.assertEqual(one["rows_kept"], {"mean": 0.75, "over": 4})             # 1, 1, 1, 0
        self.assertEqual(one["no_answer"], {"questions": 1, "rows_kept": {"mean": 1.0, "over": 1},
                                            "rows_sent": {"mean": 1.0, "over": 1}})
        self.assertEqual(one["nothing_relevant"]["rows_kept"], {"mean": 0.5, "over": 2})
        bound = out["cuts"]["share_of_bound"]["settings"][-1]                     # r = 0.95 of 8: >= 7.6
        self.assertEqual(bound["cannot"], {"A": 4, "B": 0})
        self.assertEqual(bound["kept_none"], {"A": 0, "B": 1})                    # b1's first score is 4
        self.assertIsNone(bound["figures"][STRICT]["A"]["harmonic"]["mean"])
        chosen = out["cuts"]["share_of_bound"]["chosen"][STRICT]
        self.assertIsNone(chosen["judged_on_B"])                                  # nothing to choose on A
        self.assertIsNone(chosen["mean_of_the_two"])
        self.assertEqual(chosen["judged_on_A"]["cannot"], 4)

    def test_the_interval(self):
        same = lc.interval([[0.25, 0.25, 0.25]], count=100)
        self.assertEqual(same, {"mean": 0.25, "over": 3, "low": 0.25, "high": 0.25})
        self.assertEqual(lc.interval([[1.0], []])["mean"], None)
        # worked again here: A then B in each draw, the mean of the two means
        a, b = [0.0, 1.0, 1.0, 0.0, 1.0], [0.5, 0.0, -1.0]
        r, means = random.Random(20261224), []
        for _ in range(1000):
            one = [a[i] for i in r.choices(range(5), k=5)]
            two = [b[i] for i in r.choices(range(3), k=3)]
            means.append((sum(one) / 5 + sum(two) / 3) / 2)
        means.sort()
        got = lc.interval([a, b], count=1000)
        self.assertEqual((got["low"], got["high"]), (means[25], means[974]))
        self.assertAlmostEqual(got["mean"], (3 / 5 - 1 / 6) / 2, places=12)
        self.assertEqual(got["over"], 8)
        self.assertEqual((lc.SEED, lc.DRAWS), (20261224, 10000))


class Files(unittest.TestCase):
    def test_a_list_whose_scores_rise_is_refused(self):
        with self.assertRaisesRegex(lc.BadRun, "question beef: the scores rise"):
            lc.check_run(run_of(question([row(1), row(2)], q="beef")))
        lc.check_run(run_of(question([row(2), row(2)])))

    def test_other_members_are_passed_over_and_bad_ones_refused(self):
        good = run_of(question([row(1)]))
        good["questions"][0]["more"] = 1
        lc.check_run(good)
        for key, value in (("score", float("nan")), ("grade", 3), ("grade", True), ("bytes", -1)):
            with self.subTest(key=key, value=value), self.assertRaises(lc.BadRun):
                lc.check_run(run_of(question([dict(row(1), **{key: value})])))
        with self.assertRaises(lc.BadRun):
            lc.check_run(dict(good, schema="list-cut-run-v2"))

    def test_the_same_input_gives_the_same_bytes(self):
        run = invented_run(seed=5, questions=24, length=20)
        first = lc.result_of([run], count=200)
        lc.draws.cache_clear()
        second = lc.result_of([run], count=200)
        self.assertEqual(lc.to_json(first), lc.to_json(second))
        self.assertEqual(lc.table(first), lc.table(second))
        self.assertEqual((first["schema"], first["seed"]), ("list-cut-result-v1", 20261224))

    def test_the_command_writes_the_two_files_and_no_verdict(self):
        with tempfile.TemporaryDirectory() as folder:
            run, out, md = (Path(folder) / name for name in ("run.json", "out.json", "out.md"))
            run.write_text(json.dumps(run_of(ranked("A", "a1", {1}, bound=5.0), ranked("B", "b1", {2}, bound=5.0))))
            said = io.StringIO()
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(lc.main([str(run), "--json", str(out), "--markdown", str(md)]), 0)
            self.assertEqual(said.getvalue(), md.read_text())
            result = json.loads(out.read_text())
            self.assertEqual((result["schema"], result["draws"], len(result["runs"])),
                             ("list-cut-result-v1", 10000, 1))
            self.assertEqual(result["views"], [STRICT, STRICT_OUT, LENIENT, LENIENT_OUT])
            for text in (out.read_text(), md.read_text()):
                self.assertNotIn("passed", text.lower().replace("passed over", ""))
                self.assertNotIn("verdict", text.lower())
                self.assertNotIn(folder, text)
            run.write_text(json.dumps(run_of(question([row(1), row(2)]))))
            with contextlib.redirect_stderr(io.StringIO()) as error:
                self.assertEqual(lc.main([str(run), "--json", str(out)]), 1)
            self.assertIn("question 01", error.getvalue())


if __name__ == "__main__":
    unittest.main()
