"""S9-T19: `scripts/research/record_forms.py` on invented products and questions.

Every word, id and judgement here is invented. A stand-in answers for the engine
with lists written below, so these run without Zig. The class that needs
`searchd` finds it as `test_public_set_run.py` does; `SEARCH_SIMPLI_NO_ZIG=1`
(CI) skips it."""

import contextlib
import io
import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for folder in ("scripts/research", "scripts", "tests"):
    sys.path.insert(0, str(ROOT / folder))
import commerce_baseline as base  # noqa: E402
import prepare_wands_smoke as wands  # noqa: E402
import record_forms as script  # noqa: E402
from test_public_set_run import build_searchd  # noqa: E402

COLUMNS = ("product_id", "product_name", "product_class", "category hierarchy", "product_description",
           "product_features")
# Product 1 is long (several passages), and holds "zorbel" only in its features,
# behind the bound.
LONG = " ".join(["quimbet"] * 400)
PRODUCTS = [
    ("1", "vorlan", "thing", "things", LONG, "zorbel"),
    ("2", "drimmel", "thing", "things", "sprindle", "gavotin"),
    ("3", "marrowick", "", "", "pellick", ""),
]
# SHA-256 of the id begins with: "1" 6, "2" d, "3" 4, "4" 4, "5" e, "7" 7.
QUESTIONS = {"2": "drimmel", "1": "quimbet", "3": "zorbel", "5": "pellick", "4": "marrowick"}
HALF_A = ["1", "3", "4"]
LABELS = [("1", "1", "Exact"), ("1", "2", "Partial"), ("3", "1", "Exact"), ("4", "3", "Partial"),
          ("2", "2", "Exact"), ("5", "3", "Exact")]
D2, D3, D4 = 1.0, 1 / math.log2(3), 1 / math.log2(4)


def write_set(folder: Path, products=PRODUCTS, queries=QUESTIONS, labels=LABELS) -> Path:
    folder.mkdir()

    def table(name, columns, rows):
        lines = ["\t".join(columns)] + ["\t".join(row) for row in rows]
        (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")

    table("product.csv", COLUMNS, products)
    table("query.csv", ("query_id", "query", "query_class"), [(key, text, "") for key, text in queries.items()])
    table("label.csv", ("id", "query_id", "product_id", "label"),
          [(str(n), *row) for n, row in enumerate(labels)])
    return folder


# What the stand-in answers, per form: (product, score) of passages in order.
ANSWERS = {
    "quimbet": {"bounded": [("1", 5.0)], "whole": [("1", 5.0)],
                "passages": [("1", 5.0), ("1", 4.0), ("2", 3.0)], "features-first": [("2", 2.0), ("1", 1.0)]},
    "zorbel": {"bounded": [], "whole": [("1", 1.0)], "passages": [("1", 1.0)], "features-first": [("1", 1.0)]},
    "marrowick": {form: [("3", 2.0)] for form in script.FORMS},
}


class StandIn:
    sha256 = "0" * 64

    def __init__(self, both=None):
        self.asked = []
        self.asked_both = []
        self.both = both or {}

    def index_with_names(self, corpus, index):
        index.mkdir()
        return len(list(corpus.iterdir()))

    def ask_both(self, index, question, top_k):
        self.asked_both.append((index.name, question, top_k))
        rows = self.both.get(question, script.first_holds(ANSWERS[question]["passages"]))
        return [script.file_name(product, "passages") for product, _ in rows]

    def index(self, corpus, index):
        index.mkdir()
        count = len(list(corpus.iterdir()))
        return count, count, "zqx-analyzer"

    def ask(self, index, question, top_k):
        form = index.name[len("index-"):]
        self.asked.append((form, question, top_k))
        rows = ANSWERS[question][form]
        return [(script.file_name(product, form), score) for product, score in rows[:top_k]], []


def baseline_file(path: Path, changed=None) -> Path:
    """`commerce_baseline.py`'s per-question file for the stand-in's lists."""
    items = []
    for query in sorted(QUESTIONS, key=int):
        judged = {wands._product_path(p): base.GRADES[label] for q, p, label in LABELS if q == query}
        rows = [(wands._product_path(p), s) for p, s in ANSWERS.get(QUESTIONS[query], {}).get("bounded", [])]
        value, grades = base.measure(rows, judged)
        items.append({"query_id": query, "ndcg_at_10": value,
                      "results": [[p, s, g] for (p, s), g in zip(rows, grades)]})
    if changed:
        changed(items)
    path.write_text(json.dumps(items), encoding="utf-8")
    return path


class Scratch(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.tmp = Path(self.scratch.name).resolve()

    def tearDown(self):
        self.scratch.cleanup()

    def run_script(self, engine=None, out="out", baseline=None, **options):
        if not (self.tmp / "set").exists():
            write_set(self.tmp / "set")
        baseline = baseline or baseline_file(self.tmp / f"baseline-{out}.json")
        with contextlib.redirect_stderr(io.StringIO()):
            return script.run(self.tmp / "set", self.tmp / out, engine or StandIn(), baseline,
                              resamples=200, **options)


class TheForms(unittest.TestCase):
    PRODUCT = dict(zip(COLUMNS, ("7", "vorlan", "thing", "a / b", "drimmel  \n sprindle", "gavotin:pellick")))

    def test_each_form_of_a_short_product(self):
        line = ("Product: vorlan | Class: thing | Category: a / b | Description: drimmel sprindle"
                " | Features: gavotin:pellick")
        self.assertEqual(script.render(self.PRODUCT, "bounded"), line + "\n")
        self.assertEqual(script.render(self.PRODUCT, "whole"), line + "\n")
        # The first line is 80 characters exactly: a line may be that long.
        first = "Product: vorlan | Class: thing | Category: a / b | Description: drimmel sprindle"
        self.assertEqual(len(first), 80)
        self.assertEqual(script.render(self.PRODUCT, "passages"), first + "\n| Features: gavotin:pellick\n")
        self.assertEqual(script.render(self.PRODUCT, "features-first"),
                         "Product: vorlan | Class: thing | Category: a / b | Features: gavotin:pellick"
                         " | Description: drimmel sprindle\n")

    def test_each_form_of_a_long_product(self):
        product = dict(zip(COLUMNS, PRODUCTS[0]))
        whole = "Product: vorlan | Class: thing | Category: things | Description: " + LONG + " | Features: zorbel\n"
        self.assertEqual(script.render(product, "whole"), whole)
        bounded = script.render(product, "bounded")
        self.assertEqual(bounded, whole[:1499].rstrip() + "…\n")
        self.assertNotIn("zorbel", bounded)
        lines = script.render(product, "passages")[:-1].split("\n")
        self.assertEqual(" ".join(lines) + "\n", whole)
        self.assertLessEqual(max(map(len, lines)), 80)
        self.assertGreater(len(lines), 40)
        for line, after in zip(lines, lines[1:]):
            self.assertGreater(len(line) + 1 + len(after.split(" ")[0]), 80)
        features = script.render(product, "features-first")
        self.assertTrue(features.startswith("Product: vorlan | Class: thing | Category: things | Features: zorbel"
                                            " | Description: quimbet"))
        self.assertEqual((len(features), features[-2]), (len(bounded), "…"))

    def test_a_word_longer_than_a_line_is_not_split(self):
        word = "z" * 90
        self.assertEqual(script.lines_of(f"a {word} b"), f"a\n{word}\nb")

    def test_an_absent_part_leaves_no_label(self):
        product = dict(zip(COLUMNS, PRODUCTS[2]))
        self.assertEqual(script.render(product, "features-first"), "Product: marrowick | Description: pellick\n")

    def test_the_names_of_the_files(self):
        self.assertEqual([script.file_name("7", form) for form in script.FORMS],
                         ["product-00007.md", "product-00007.md", "product-00007.txt", "product-00007.md"])
        self.assertEqual(script.as_judged("product-00007.txt"), "product-00007.md")


class TheHalves(Scratch):
    def test_half_a_is_a_first_digit_from_0_to_7(self):
        self.assertEqual([n for n in "123457" if script.in_half_a(n)], ["1", "3", "4", "7"])

    def test_only_half_a_is_asked(self):
        engine = StandIn()
        result = self.run_script(engine)
        self.assertEqual(result["half"], {"name": "A", "questions": 3, "questions_in_the_set": 5})
        for form in script.FORMS:
            self.assertEqual([q for f, q, _ in engine.asked if f == form], [QUESTIONS[n] for n in HALF_A])
        self.assertEqual({top_k for _, _, top_k in engine.asked}, {100})

    def test_half_b_is_refused_before_anything_is_written(self):
        write_set(self.tmp / "set")
        engine = StandIn()
        for half in ("B", "AB", "b"):
            with self.assertRaises(base.Refused):
                self.run_script(engine, half=half)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = script.main([str(self.tmp / "set"), "--searchd", str(self.tmp / "set" / "query.csv"),
                                "--baseline", str(self.tmp / "none"), "--out", str(self.tmp / "out"),
                                "--half", "B"])
        self.assertEqual(code, 2)
        self.assertIn("half A", err.getvalue())
        self.assertEqual(engine.asked, [])
        self.assertFalse((self.tmp / "out").exists())


class TheGuardBeforeEachAsk(Scratch):
    """The order holds half A only; the guard asks again at the moment of
    asking. Here question 3 stops being of half A once the order is made."""

    def refused_from(self, step):
        real, moved = script.in_half_a, []

        class Moving(StandIn):
            pass

        def flip(engine, *args, _made=getattr(StandIn, step)):
            moved.append(True)
            return _made(engine, *args)

        setattr(Moving, step, flip)
        engine = Moving()
        script.in_half_a = lambda query_id: real(query_id) and not (moved and query_id == "3")
        try:
            with self.assertRaises(base.Refused):
                self.run_script(engine)
        finally:
            script.in_half_a = real
        return engine

    def test_no_form_asks_it(self):
        engine = self.refused_from("index")
        self.assertNotIn(QUESTIONS["3"], [question for _, question, _ in engine.asked])

    def test_the_count_under_both_does_not_ask_it(self):
        engine = self.refused_from("index_with_names")
        self.assertNotIn(QUESTIONS["3"], [question for _, question, _ in engine.asked_both])


class TheRules(unittest.TestCase):
    JUDGED = {"a": 2, "b": 1, "c": 2}

    def test_a_second_passage_is_taken_out_or_counts_nothing(self):
        rows = [("a", 9.0), ("a", 8.0), ("x", 7.0), ("b", 6.0)]
        item = script.one_question(rows, self.JUDGED, 100)
        ideal = 3 * D2 + 3 * D3 + 1 * D4
        self.assertAlmostEqual(item["first-holds"], (3 * D2 + 1 * D4) / ideal, places=12)
        self.assertAlmostEqual(item["stay"], (3 * D2 + 1 / math.log2(5)) / ideal, places=12)
        self.assertEqual((item["second_passages"], item["unjudged"], item["unjudged_stay"], item["results"]),
                         (1, 1, 1, 3))
        self.assertAlmostEqual(item["without_unjudged"], (3 * D2 + 1 * D3) / ideal, places=12)
        self.assertTrue(item["without_unjudged_short"])

    def test_the_list_is_filled_from_below_to_ten(self):
        rows = [("a", 30.0), ("a", 29.0)] + [(f"x{n}", 20.0 - n) for n in range(8)] + [("b", 1.0), ("c", 0.5)]
        item = script.one_question(rows, self.JUDGED, 100)
        self.assertEqual(len(item["ten"]), 10)
        self.assertEqual(item["ten"][-1][0], "b")  # place 10 after the taking out; "c" stays below
        self.assertGreater(item["first-holds"], item["stay"])

    def test_the_reading_without_the_unjudged_is_filled_from_below_place_ten(self):
        rows = [(f"x{n}", 20.0 - n) for n in range(10)] + [("b", 1.0)]
        item = script.one_question(rows, self.JUDGED, 100)
        self.assertEqual(item["first-holds"], 0.0)
        ideal = 3 * D2 + 3 * D3 + 1 * D4
        self.assertAlmostEqual(item["without_unjudged"], 1 * D2 / ideal, places=12)

    def test_a_list_too_short_for_ten_products_stops_the_run(self):
        with self.assertRaises(base.Refused):
            script.one_question([("a", 2.0), ("a", 1.0)], self.JUDGED, 2)
        self.assertEqual(script.one_question([("a", 2.0), ("a", 1.0)], self.JUDGED, 3)["results"], 1)

    def test_the_paired_differences(self):
        out = script.against([0.5, 0.25, 1.0, 0.0], [0.25, 0.5, 1.0, 0.0], 7, 200)
        self.assertEqual((out["rise"], out["fall"], out["stay"], out["mean_difference"]), (1, 1, 2, 0.0))
        self.assertEqual(out["interval_95"], list(base.interval([0.25, -0.25, 0.0, 0.0], 7, 200)))


class TheFigures(Scratch):
    def test_the_marks_of_every_form(self):
        result = self.run_script()
        forms = result["forms"]
        ideal_1 = 3 * D2 + 1 * D3
        # Question 1: bounded and whole show product 1 (Exact); passages shows
        # 1, 1, 2; features-first 2 then 1. Question 3: bounded finds nothing.
        bounded = [3 * D2 / ideal_1, 0.0, 1.0]
        passages = [1.0, 1.0, 1.0]
        self.assertAlmostEqual(forms["bounded"]["ndcg_at_10"]["mean"], sum(bounded) / 3, places=12)
        self.assertAlmostEqual(forms["passages"]["ndcg_at_10"]["mean"], sum(passages) / 3, places=12)
        compared = forms["passages"]["ndcg_at_10"]
        self.assertEqual((compared["rise"], compared["fall"], compared["stay"]), (2, 0, 1))
        stay = forms["passages"]["ndcg_at_10_if_second_passages_stay"]
        self.assertAlmostEqual(stay["mean"], ((3 * D2 + 1 * D4) / ideal_1 + 1.0 + 1.0) / 3, places=12)
        self.assertEqual(forms["passages"]["second_passages_in_the_first_ten"], {"results": 1, "questions": 1})
        self.assertEqual(forms["features-first"]["second_passages_in_the_first_ten"], {"results": 0, "questions": 0})
        self.assertAlmostEqual(forms["features-first"]["ndcg_at_10"]["mean"],
                               ((1 * D2 + 3 * D3) / ideal_1 + 1.0 + 1.0) / 3, places=12)
        self.assertEqual(result["baseline_reproduced_questions"], 3)

    def test_nothing_of_the_set_is_in_the_result_and_two_runs_agree(self):
        self.run_script()
        self.run_script(out="again")
        for name in ("result.json", "per-question.json"):
            self.assertEqual((self.tmp / "out" / name).read_bytes(), (self.tmp / "again" / name).read_bytes())
        text = (self.tmp / "out" / "result.json").read_text(encoding="utf-8")
        for secret in ("vorlan", "quimbet", "zorbel", "product-0", str(self.tmp)):
            self.assertNotIn(secret, text)
        self.assertEqual(set(json.loads((self.tmp / "out" / "costs.json").read_text(encoding="utf-8"))),
                         set(script.FORMS) | {"both_count"})


class TheCountUnderBoth(Scratch):
    def test_same_order_another_order_and_differing(self):
        # Under first-holds: question 1 shows products 1 then 2, question 3 product 1, question 4 product 3.
        engine = StandIn(both={"quimbet": [("2", 2.0), ("1", 1.0)], "zorbel": [("2", 1.0)]})
        result = self.run_script(engine)
        self.assertEqual(result["passages_under_search_field_both_against_first_holds"],
                         {"questions": 3, "same_ten_same_order": 1, "same_ten_another_order": 1, "differ": 1})
        self.assertEqual(engine.asked_both, [("index-passages-names", QUESTIONS[n], 100) for n in HALF_A])

    def test_the_same_lists_are_counted_the_same(self):
        counts = self.run_script()["passages_under_search_field_both_against_first_holds"]
        self.assertEqual(counts["same_ten_same_order"], 3)

    def test_a_product_twice_under_both_stops_the_run(self):
        with self.assertRaises(base.Refused):
            self.run_script(StandIn(both={"quimbet": [("1", 2.0), ("1", 1.0)]}))


class TheBaselineAgain(Scratch):
    def refused(self, out, changed):
        baseline = baseline_file(self.tmp / f"{out}.json", changed)
        engine = StandIn()
        with self.assertRaises(base.Refused):
            self.run_script(engine, out=out, baseline=baseline)
        self.assertFalse((self.tmp / out / "result.json").exists())
        return engine

    def test_a_value_off_in_its_last_digit_stops_after_the_first_form(self):
        def nudge(items):
            items[0]["ndcg_at_10"] = math.nextafter(items[0]["ndcg_at_10"], 2)

        engine = self.refused("nudged", nudge)
        self.assertEqual({form for form, _, _ in engine.asked}, {"bounded"})

    def test_another_list_with_the_same_value_stops_the_run(self):
        self.refused("scored", lambda items: items[0]["results"][0].__setitem__(1, 4.5))

    def test_a_question_missing_from_the_file_stops_the_run(self):
        self.refused("short", lambda items: items.pop(0))

    def test_what_half_b_holds_is_not_read(self):
        def spoil(items):
            for item in items:
                if item["query_id"] not in HALF_A:
                    item["ndcg_at_10"] = 9.0

        self.run_script(baseline=baseline_file(self.tmp / "spoilt.json", spoil))


class WithSearchd(Scratch):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest("SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
        cls.binary_dir = tempfile.TemporaryDirectory()
        cls.binary = build_searchd(Path(cls.binary_dir.name)).resolve()

    @classmethod
    def tearDownClass(cls):
        cls.binary_dir.cleanup()

    def test_the_four_forms_on_the_built_engine(self):
        write_set(self.tmp / "set")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(base.main([str(self.tmp / "set"), "--searchd", str(self.binary),
                                        "--out", str(self.tmp / "base"), "--resamples", "200"]), 0)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = script.main([str(self.tmp / "set"), "--searchd", str(self.binary),
                                "--baseline", str(self.tmp / "base" / "per-question.json"),
                                "--out", str(self.tmp / "out"), "--resamples", "200"])
        self.assertEqual(code, 0)
        forms = json.loads(out.getvalue())["forms"]
        # One line is one passage however long; the same text in lines is cut.
        self.assertEqual([forms[form]["passages"] for form in ("bounded", "whole", "features-first")], [3, 3, 3])
        self.assertGreater(forms["passages"]["passages"], 3)
        self.assertEqual(forms["passages"]["chars"], forms["whole"]["chars"])
        self.assertEqual(forms["bounded"]["chars"], forms["features-first"]["chars"])
        self.assertGreater(forms["whole"]["chars"], forms["bounded"]["chars"])
        per_question = {item["query_id"]: item for item in
                        json.loads((self.tmp / "out" / "per-question.json").read_text(encoding="utf-8"))}
        self.assertEqual(sorted(per_question), HALF_A)
        # "zorbel" stands behind the bound: only the bounded form misses it.
        self.assertEqual({form: len(per_question["3"][form]["ten"]) for form in script.FORMS},
                         {"bounded": 0, "whole": 1, "passages": 1, "features-first": 1})
        # "quimbet" fills several passages of one product.
        self.assertGreater(per_question["1"]["passages"]["second_passages"], 0)
        self.assertEqual(len(per_question["1"]["passages"]["ten"]), 1)
        counts = json.loads(out.getvalue())["passages_under_search_field_both_against_first_holds"]
        self.assertEqual(counts, {"questions": 3, "same_ten_same_order": 3, "same_ten_another_order": 0,
                                  "differ": 0})


if __name__ == "__main__":
    unittest.main()
