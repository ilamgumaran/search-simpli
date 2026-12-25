"""S9-T18: `scripts/research/rules_on_products.py` on a small invented product set.

The figures against values worked by hand. Every word, id and judgement here is
invented. The Python reference answers, so these run without Zig."""

import contextlib
import hashlib
import importlib.util
import io
import json
import math
import random
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    path = ROOT / "scripts" / "research" / "rules_on_products.py"
    spec = importlib.util.spec_from_file_location("research_rules_on_products", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


script = _load()

COLUMNS = ("product_id", "product_name", "product_class", "category hierarchy", "product_description",
           "product_features")
# Product 1 is reached from a misspelling; 2 and 3 are one word apart by folding.
PRODUCTS = {"1": "marrowick marrowick marrowick", "2": "quimbets", "3": "quimbet", "4": "gavotin pellick",
            "5": "drimmel", "6": "xylofrant"}
# Ids 1, 3, 4 and 7 are in half A; 2 and 5 are in half B (SHA-256 of the id).
QUESTIONS = {"7": "gavotin marrowik", "1": "marrowik", "2": "xylofrant", "3": "quimbets", "4": "drimmel",
             "5": "pellick"}
LABELS = [("1", "1", "Exact"), ("3", "2", "Exact"), ("3", "3", "Exact"), ("4", "5", "Exact"),
          ("7", "4", "Exact"), ("2", "6", "Exact"), ("5", "4", "Partial")]
HALF_A_OF_1_TO_30 = ["1", "3", "4", "7", "8", "9", "10", "11", "12", "13", "17", "18", "21", "22", "23", "26",
                     "27", "28", "29", "30"]
SECOND = 1 / math.log2(3)  # the discount of place 2
BOTH_RIGHT_ONE_FOUND = 1 / (1 + SECOND)  # two Exact products, one of them in the list, first
# nDCG@10 of questions 1, 3, 4, 7, in that order.
ALL = [1.0, 1.0, 1.0, SECOND]
WITHOUT = {"without_misspellings": [0.0, 1.0, 1.0, 1.0],
           "without_folding": [1.0, BOTH_RIGHT_ONE_FOUND, 1.0, SECOND],
           "without_both": [0.0, BOTH_RIGHT_ONE_FOUND, 1.0, 1.0]}
MOVES = {"misspellings": (1, 1, 2), "folding_and_verb_forms": (1, 0, 3), "both": (2, 1, 1)}
DID = {"misspellings": [True, False, False, True], "folding_and_verb_forms": [False, True, False, False],
       "both": [True, True, False, True]}


def write_set(folder: Path) -> Path:
    folder.mkdir()

    def table(name, columns, rows):
        lines = ["\t".join(columns)] + ["\t".join(row) for row in rows]
        (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")

    table("product.csv", COLUMNS, [(key, text, "thing", "things", text, "") for key, text in PRODUCTS.items()])
    table("query.csv", ("query_id", "query", "query_class"), [(key, text, "") for key, text in QUESTIONS.items()])
    table("label.csv", ("id", "query_id", "product_id", "label"),
          [(str(n), *row) for n, row in enumerate(LABELS)])
    return folder


class Recording(script.Reference):
    asked: list = []

    def ask(self, question, fuzzy, fold):
        Recording.asked.append(question)
        return super().ask(question, fuzzy, fold)


def paired_interval(differences):
    draw = random.Random(20261225).randrange
    count = len(differences)
    means = sorted(math.fsum(differences[draw(count)] for _ in range(count)) / count for _ in range(10_000))
    return [means[250], means[9_749]]


class Scratch(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.scratch = Path(folder.name).resolve()

    def quietly(self, call, *arguments, **named):
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            return call(*arguments, **named)


class Halves(Scratch):
    def test_half_a_is_a_first_hex_digit_from_0_to_7(self):
        self.assertEqual([str(n) for n in range(1, 31) if script.half_of(str(n)) == "A"], HALF_A_OF_1_TO_30)

    def test_only_the_questions_of_half_a_are_asked(self):
        Recording.asked = []
        folder = write_set(self.scratch / "set")
        result = self.quietly(script.run_half, folder, "A", self.scratch / "out", engine=Recording)
        self.assertEqual(sorted(set(Recording.asked)), sorted(QUESTIONS[key] for key in ("1", "3", "4", "7")))
        self.assertEqual(result["questions_of_the_set"], 6)
        self.assertEqual(result["questions_asked"], 4)
        entries = json.loads((self.scratch / "out" / "per-question.json").read_text(encoding="utf-8"))
        self.assertEqual([entry["query_id"] for entry in entries], ["1", "3", "4", "7"])

    def test_half_b_is_refused_and_nothing_is_made(self):
        folder = write_set(self.scratch / "set")
        for half in ("B", "b", "a", "AB", ""):
            with self.subTest(half=half), self.assertRaises(script.Refused):
                script.run_half(folder, half, self.scratch / "out", engine=Recording)
        arguments = ["half", str(folder), "--half", "B", "--out", str(self.scratch / "out")]
        self.assertEqual(self.quietly(script.main, arguments), 2)
        self.assertFalse((self.scratch / "out").exists())


class Figures(Scratch):
    def setUp(self):
        super().setUp()
        folder = write_set(self.scratch / "set")
        self.result = self.quietly(script.run_half, folder, "A", self.scratch / "out")
        self.entries = json.loads((self.scratch / "out" / "per-question.json").read_text(encoding="utf-8"))

    def values(self, arm):
        return [entry["arms"][arm]["ndcg_at_10"] for entry in self.entries]

    def assertValues(self, got, expected):
        self.assertEqual(len(got), len(expected))
        for one, other in zip(got, expected):
            self.assertAlmostEqual(one, other, places=12)

    def test_every_arm_gives_the_values_worked_by_hand(self):
        self.assertValues(self.values("all"), ALL)
        for arm, expected in WITHOUT.items():
            with self.subTest(arm=arm):
                self.assertValues(self.values(arm), expected)
                self.assertAlmostEqual(self.result["arms"][arm]["mean"], sum(expected) / 4, places=12)

    def test_what_each_rule_did_is_known(self):
        for comparison, expected in DID.items():
            with self.subTest(comparison=comparison):
                self.assertEqual([entry["did"][comparison] for entry in self.entries], expected)

    def test_the_differences_are_paired_by_question(self):
        self.assertEqual(self.result["seed"], 20261225)
        for comparison, arm in script.COMPARISONS.items():
            with self.subTest(comparison=comparison):
                found = self.result["comparisons"][comparison]
                differences = [one - other for one, other in zip(ALL, WITHOUT[arm])]
                self.assertEqual((found["rise"], found["fall"], found["stay"]), MOVES[comparison])
                self.assertAlmostEqual(found["mean_difference"], sum(differences) / 4, places=12)
                for got, expected in zip(found["interval_95"], paired_interval(differences)):
                    self.assertAlmostEqual(got, expected, places=12)

    def test_the_split_by_what_the_rule_did(self):
        for comparison, did in DID.items():
            with self.subTest(comparison=comparison):
                found = self.result["comparisons"][comparison]
                self.assertEqual(found["did_something"]["questions"], sum(did))
                self.assertEqual(found["did_nothing"]["questions"], 4 - sum(did))
                self.assertEqual(found["did_nothing"]["mean_difference"], 0.0)
                self.assertEqual(found["did_nothing"]["stay"], 4 - sum(did))

    def test_a_result_without_a_judgement_earns_nothing_and_is_counted_once(self):
        # Question 7 with every rule: product 1, unjudged, stands before the Exact one.
        last = self.entries[3]["arms"]["all"]
        self.assertEqual([row[2] for row in last["results"]], [None, 2])
        self.assertAlmostEqual(last["ndcg_at_10"], SECOND, places=12)
        arm = self.result["arms"]["all"]
        self.assertEqual((arm["results"], arm["without_a_judgement"]), (6, 1))
        self.assertAlmostEqual(arm["share_without_a_judgement"], 1 / 6, places=12)
        self.assertEqual(self.result["arms"]["without_misspellings"]["zeros"], 1)

    def test_the_result_holds_nothing_of_a_row_and_two_runs_are_equal(self):
        written = (self.scratch / "out" / "result.json").read_text(encoding="utf-8")
        for word in " ".join(list(PRODUCTS.values()) + list(QUESTIONS.values())).split():
            self.assertNotIn(word, written)
        self.assertNotIn("product-0", written)
        self.assertNotIn(str(self.scratch), written)
        digest = hashlib.sha256((self.scratch / "out" / "per-question.json").read_bytes()).hexdigest()
        self.assertEqual(self.result["per_question_sha256"], digest)
        self.quietly(script.run_half, self.scratch / "set", "A", self.scratch / "again")
        self.assertEqual((self.scratch / "again" / "result.json").read_text(encoding="utf-8"), written)


class Differs:
    """A stand-in whose arms differ although no rule did anything."""

    def did(self, question):
        return dict.fromkeys(script.COMPARISONS, False)

    def ask(self, question, fuzzy, fold):
        return [("product-00001.md", 1.0)] if fuzzy else []


class Guards(Scratch):
    def test_a_difference_where_the_rule_did_nothing_is_refused(self):
        with self.assertRaises(script.Refused):
            script.evaluate(Differs(), [("1", "vorlan", {"product-00001.md": 2})])

    def test_out_must_be_new_and_outside_the_repository_and_the_set(self):
        folder = write_set(self.scratch / "set")
        (self.scratch / "there").mkdir()
        for out in (ROOT / "out-zqx", folder / "out", self.scratch / "there"):
            with self.subTest(out=out.name), self.assertRaises(script.Refused):
                script.run_half(folder, "A", out)

    def test_searchd_is_compared_with_the_arm_with_every_rule(self):
        class Indexer:
            def __init__(self):
                self.passages = 1

            def index(self, corpus, index):
                return 1, 1, "stand-in"

            def ask(self, index, question, top_k):
                return rows[question], []

        rows = {"a": [("x", 2.0), ("y", 1.0)], "b": [("y", 2.0), ("x", 1.0)], "c": [("z", 1.0)]}
        engine = Indexer()
        engine.sha256 = "0" * 64
        ours = {"ndcg_at_10": 1.0, "results": [["x", 2.0, 2], ["y", 1.0, None]]}
        questions = [(str(n), text, {"x": 2}) for n, text in enumerate("abc")]
        found = script.against_searchd(engine, self.scratch, self.scratch / "i", questions,
                                       [{"arms": {"all": ours}}] * 3)
        self.assertEqual((found["same_list"], found["same_products_in_another_order"], found["other_products"],
                          found["questions_with_another_ndcg"]), (1, 1, 1, 2))


class Profile(Scratch):
    def profile(self):
        folder = self.scratch / "profile"
        (folder / "corpus").mkdir(parents=True)
        for key in ("1", "2", "3"):
            (folder / "corpus" / f"product-{int(key):05d}.md").write_text(PRODUCTS[key] + "\n", encoding="utf-8")
        suite = {"queries": [{"id": "wands-1", "query": "marrowik",
                              "relevant": [{"path": "product-00001.md", "grade": 2}]}]}
        (folder / "judgments.json").write_text(json.dumps(suite), encoding="utf-8")
        return folder

    def test_no_suite_but_the_july_one_is_asked(self):
        with self.assertRaises(script.Refused):
            script.run_profile(self.profile(), self.scratch / "out", engine=Recording)
        self.assertFalse((self.scratch / "out").exists())

    def test_a_suite_of_the_given_digest_is_asked_in_every_arm(self):
        folder = self.profile()
        digest = hashlib.sha256((folder / "judgments.json").read_bytes()).hexdigest()
        result = self.quietly(script.run_profile, folder, self.scratch / "out", suite_sha256=digest)
        self.assertEqual({arm: found["mean"] for arm, found in result["arms"].items()},
                         {"all": 1.0, "without_misspellings": 0.0, "without_folding": 1.0, "without_both": 0.0})


if __name__ == "__main__":
    unittest.main()
