"""S9-T17: `scripts/commerce_baseline.py` on a small invented product set.

The figures against values worked by hand. Every word, id and judgement here is
invented. A stand-in answers for the engine with lists written below, so these
run without Zig. The one class that needs `searchd` finds it as
`test_public_set_run.py` does; `SEARCH_SIMPLI_NO_ZIG=1` (CI) skips it."""

import contextlib
import io
import json
import math
import os
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import commerce_baseline as script  # noqa: E402
import prepare_wands_smoke as wands  # noqa: E402
from test_public_set_run import build_searchd  # noqa: E402

COLUMNS = ("product_id", "product_name", "product_class", "category hierarchy", "product_description",
           "product_features")
NAMES = ["vorlan", "quimbet", "drimmel", "sprindle", "gavotin", "marrowick", "xylofrant", "quuzzle", "pellick"]
# Questions out of numeric order on purpose: 2 stands before 10.
QUESTIONS = {"10": "quimbet product", "2": "vorlan", "3": "gavotin 00007", "4": "marrowick",
             "5": "xylofrant products", "6": "pellick 9"}
LABELS = [
    ("2", "1", "Exact"), ("2", "2", "Partial"), ("2", "3", "Exact"), ("2", "4", "Irrelevant"),
    # Judged two ways, in both orders of the rows: the higher grade holds.
    ("10", "5", "Partial"), ("10", "5", "Exact"), ("10", "6", "Exact"), ("10", "6", "Partial"),
    ("3", "7", "Irrelevant"),
    ("4", "8", "Partial"),
    ("5", "8", "Exact"),
    ("6", "9", "Exact"),
]
# What the stand-in answers: (product, score) in order, and the warnings.
ANSWERS = {
    "vorlan": ([("2", 9.0), ("4", 8.0), ("1", 7.0), ("9", 6.0)], []),
    "quimbet product": ([("6", 5.0), ("5", 4.0)], ["query_term_grouped"]),
    "gavotin 00007": ([("7", 3.0)], []),
    "marrowick": ([], ["query_term_unmatched"]),
    "xylofrant products": ([("1", 2.0)], ["query_term_unmatched"]),
    "pellick 9": ([(str(n), 1.0) for n in (1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 9)], []),
}
D2, D3, D4 = 1.0, 1 / math.log2(3), 1 / math.log2(4)
# Question 2: Partial first, Irrelevant, Exact third. Ideal: Exact, Exact, Partial.
VALUE_2 = (1 * D2 + 3 * D4) / (3 * D2 + 3 * D3 + 1 * D4)
# Question 10: both Exact under the higher grade, so the list is the ideal.
VALUE_10 = 1.0
VALUES = [VALUE_2, 0.0, 0.0, 0.0, 0.0, VALUE_10]  # in the order 2, 3, 4, 5, 6, 10


def write_set(folder: Path, labels=LABELS) -> Path:
    folder.mkdir()

    def table(name, columns, rows):
        lines = ["\t".join(columns)] + ["\t".join(row) for row in rows]
        (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")

    products = []
    for number, word in enumerate(NAMES, 1):
        description = f"{word} " * (400 if number == 9 else 1)
        products.append((str(number), word, "thing", "things", description.strip(), ""))
    table("product.csv", COLUMNS, products)
    table("query.csv", ("query_id", "query", "query_class"), [(key, text, "") for key, text in QUESTIONS.items()])
    table("label.csv", ("id", "query_id", "product_id", "label"),
          [(str(n), *row) for n, row in enumerate(labels)])
    return folder


class StandIn:
    sha256 = "0" * 64

    def __init__(self):
        self.asked = []

    def index(self, corpus, index):
        count = len(list(corpus.iterdir()))
        return count, count

    def ask(self, index, question, top_k):
        self.asked.append((question, top_k))
        rows, codes = ANSWERS[question]
        return [(wands._product_path(product), score) for product, score in rows[:top_k]], codes


class Scratch(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.tmp = Path(self.scratch.name).resolve()

    def tearDown(self):
        self.scratch.cleanup()

    def run_script(self, out="out", **options):
        with contextlib.redirect_stderr(io.StringIO()):
            return script.run(self.tmp / "set", self.tmp / out, StandIn(), **options)


class TheFigures(Scratch):
    def setUp(self):
        super().setUp()
        write_set(self.tmp / "set")
        self.result = self.run_script(resamples=200)
        self.per_question = json.loads((self.tmp / "out" / "per-question.json").read_text(encoding="utf-8"))

    def test_each_question_s_value(self):
        self.assertEqual([item["query_id"] for item in self.per_question], ["2", "3", "4", "5", "6", "10"])
        for item, expected in zip(self.per_question, VALUES):
            # Question 6 holds its right product at place 11 only.
            self.assertAlmostEqual(item["ndcg_at_10"], expected, places=12, msg=item["query_id"])

    def test_the_grades_as_read(self):
        self.assertEqual([row[2] for row in self.per_question[0]["results"]], [1, 0, 2, None])

    def test_the_mean_is_over_every_question(self):
        measured = self.result["ndcg_at_10"]
        self.assertEqual(measured["questions"], 6)
        self.assertAlmostEqual(measured["mean"], (VALUE_2 + VALUE_10) / 6, places=12)
        self.assertEqual(measured["questions_with_a_right_product"], 5)
        self.assertAlmostEqual(measured["mean_over_those"], (VALUE_2 + VALUE_10) / 5, places=12)

    def test_zeros_by_reason(self):
        self.assertEqual(self.result["zeros"], {"questions": 4, "by_reason": {
            "no_product_judged_right": 1, "no_result": 1, "a_question_word_is_unmatched": 1,
            "right_products_not_in_the_first_ten": 1}})

    def test_the_first_ten_and_the_ties(self):
        first = self.result["first_ten"]
        self.assertEqual((first["results"], first["questions_with_fewer_than_ten"]), (18, 5))
        # Product 9 in question 2; products 6..8, 1..5 judged for others only.
        self.assertEqual(first["without_a_judgement"], 1 + 1 + 10)
        self.assertEqual(self.result["questions_with_equal_scores_at_places_10_and_11"], 1)

    def test_the_labels_and_what_the_bound_cuts(self):
        labels = self.result["labels"]
        self.assertEqual((labels["pairs"], labels["pairs_judged_two_ways"], labels["questions_with_such_a_pair"]),
                         (10, 2, 1))
        cut = self.result["preparation"]
        self.assertEqual((cut["max_chars"], cut["products_longer"]), (1500, 1))
        self.assertLess(cut["chars_kept"], cut["chars_whole"])

    def test_the_words_of_file_names(self):
        self.assertEqual(self.result["questions_holding_a_word_of_a_file_name"], {
            "product": 1, "products": 1, "a_number_as_a_name_writes_it": 1,
            "a_number_equal_to_a_file_number": 2})

    def test_nothing_of_the_set_is_in_the_result(self):
        text = (self.tmp / "out" / "result.json").read_text(encoding="utf-8")
        for secret in NAMES + ["product-0", str(self.tmp)]:
            self.assertNotIn(secret, text)

    def test_two_runs_write_the_same_bytes(self):
        self.run_script(out="again", resamples=200)
        for name in ("result.json", "per-question.json"):
            self.assertEqual((self.tmp / "out" / name).read_bytes(), (self.tmp / "again" / name).read_bytes())

    def test_the_order_of_the_judgements_makes_no_difference(self):
        write_set(self.tmp / "reversed", LABELS[::-1])
        with contextlib.redirect_stderr(io.StringIO()):
            other = script.run(self.tmp / "reversed", self.tmp / "other", StandIn(), resamples=200)
        self.assertEqual(other["ndcg_at_10"], self.result["ndcg_at_10"])


class TheSpread(unittest.TestCase):
    VALUES = [(n * n % 101) / 101 for n in range(37)]

    def test_seed_20261225_and_places_250_and_9749(self):
        draw = random.Random(20261225).randrange
        means = sorted(math.fsum([self.VALUES[draw(37)] for _ in range(37)]) / 37 for _ in range(10_000))
        self.assertEqual(script.interval(self.VALUES), (means[250], means[9749]))
        self.assertEqual((script.SEED, script.RESAMPLES), (20261225, 10_000))


class Refusals(Scratch):
    def setUp(self):
        super().setUp()
        write_set(self.tmp / "set")

    def test_out_inside_the_repository_or_in_use(self):
        for out in (ROOT / "zqx-not-made", self.tmp / "set" / "in", self.tmp):
            with self.assertRaises(script.Refused):
                script.run(self.tmp / "set", out, StandIn())
        self.assertFalse((ROOT / "zqx-not-made").exists())

    def test_an_unknown_label_names_no_row(self):
        write_set(self.tmp / "bad", LABELS + [("2", "1", "Perhaps")])
        with self.assertRaises(script.Refused) as raised:
            script.run(self.tmp / "bad", self.tmp / "out", StandIn())
        self.assertNotIn("2", str(raised.exception))

    def test_a_passage_more_than_a_product_is_refused(self):
        class Cut(StandIn):
            def index(self, corpus, index):
                files, documents = super().index(corpus, index)
                return files, documents + 1

        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(script.Refused):
            script.run(self.tmp / "set", self.tmp / "out", Cut())


class ThePreparerIsUnchanged(Scratch):
    def test_its_own_profiles_still_let_the_later_row_hold(self):
        write_set(self.tmp / "set", [("10", "5", "Exact"), ("10", "5", "Partial")])
        wands.prepare_wands_sample(self.tmp / "set", self.tmp / "sample", max_products=9, max_queries=1, seed="zqx")
        suite = json.loads((self.tmp / "sample" / "judgments.json").read_text(encoding="utf-8"))
        self.assertEqual([item["grade"] for item in suite["queries"][0]["relevant"]], [1])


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

    def test_the_whole_script_on_the_built_engine(self):
        write_set(self.tmp / "set")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = script.main([str(self.tmp / "set"), "--searchd", str(self.binary), "--out", str(self.tmp / "out"),
                                "--resamples", "200"])
        self.assertEqual(code, 0)
        result = json.loads(out.getvalue())
        self.assertEqual(result["index"], {"files": 9, "passages": 9})
        per_question = json.loads((self.tmp / "out" / "per-question.json").read_text(encoding="utf-8"))
        by_id = {item["query_id"]: item for item in per_question}
        # One product holds "vorlan": product 1, Exact, first. Ideal: Exact, Exact, Partial.
        self.assertEqual([row[0] for row in by_id["2"]["results"]], ["product-00001.md"])
        self.assertAlmostEqual(by_id["2"]["ndcg_at_10"], 3 / (3 + 3 * D3 + D4), places=12)
        self.assertEqual(result["ndcg_at_10"]["questions"], 6)


if __name__ == "__main__":
    unittest.main()
