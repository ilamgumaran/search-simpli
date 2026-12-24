"""S8-T20: `scripts/research/list_cut_runs.py` on invented sets.

Each grade rule, the halves, the engine's order, `unit` for two passages of one
thing, a refused question, the refused places, the bound pass through a
stand-in program, and that nothing of a set comes out. Every word and id of the
sets made here is invented.

The tests that need `searchd` find it as `test_public_set_run.py` does;
`SEARCH_SIMPLI_NO_ZIG=1` (CI) skips them."""

import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for folder in ("scripts/research", "scripts", "tests"):
    sys.path.insert(0, str(ROOT / folder))
import list_cut_runs as script  # noqa: E402
import public_set_run  # noqa: E402
from test_public_set_run import build_searchd, write_set  # noqa: E402

PRODUCT_COLUMNS = ["product_id", "product_name", "product_class", "category hierarchy",
                   "product_description", "product_features"]
PRODUCTS = [
    ["987650001", "Vorlan quimbet", "Drimmel", "Sprindles", "A vorlan of quimbet.", "gavotin:slow"],
    ["987650002", "Marrowick vorlan", "Drimmel", "Sprindles", "Another vorlan.", ""],
    ["987650003", "Vorlan stand", "Drimmel", "Sprindles", "A stand for one vorlan.", ""],
    ["987650004", "Vorlan lid", "Drimmel", "Sprindles", "The lid of a vorlan.", ""],
    ["987650005", "Xylofrant", "Quuzzle", "Sprindles", "Nothing like the others.", ""],
]
QUERIES = [["876540001", "vorlan", "Drimmel"], ["876540002", "xylofrant", "Quuzzle"],
           ["876540003", "plindofar", "Quuzzle"]]
# 987650004 is not judged; 987650005 is exact for the first question and never found.
LABELS = [("876540001", "987650001", "Exact"), ("876540001", "987650002", "Partial"),
          ("876540001", "987650003", "Irrelevant"), ("876540001", "987650005", "Exact"),
          ("876540001", "987650001", "Exact"), ("876540002", "987650005", "Partial")]
SECRETS = ["vorlan", "quimbet", "drimmel", "sprindle", "gavotin", "marrowick", "xylofrant", "quuzzle",
           "plindofar", "98765000", "87654000", "zqx-", "product-"]


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_products(folder: Path, labels=LABELS, queries=QUERIES) -> Path:
    folder.mkdir()
    tables = {"product.csv": [PRODUCT_COLUMNS, *PRODUCTS],
              "query.csv": [["query_id", "query", "query_class"], *queries],
              "label.csv": [["id", "query_id", "product_id", "label"],
                            *([str(n), *row] for n, row in enumerate(labels))]}
    for name, rows in tables.items():
        (folder / name).write_text("".join("\t".join(row) + "\n" for row in rows), encoding="utf-8")
    return folder


class Scratch(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.tmp = Path(self.scratch.name).resolve()

    def tearDown(self):
        self.scratch.cleanup()

    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = script.main([str(a) for a in argv])
            except SystemExit as stopped:
                code = stopped.code
        return code, out.getvalue(), err.getvalue()

    def assert_nothing_of_the_set(self, text, set_folder):
        for secret in SECRETS:
            self.assertNotIn(secret, text.lower())
        self.assertNotIn(str(set_folder), text)


class Rules(Scratch):
    def row(self, path, start, end):
        return {"path": path, "start_line": start, "end_line": end, "content": "x", "fused_score": 1.0}

    def test_the_text_grades_and_units(self):
        question = {"files": ["a.md", "b.md"],
                    "parts": [{"ranges": [{"path": "a.md", "start_line": 5, "end_line": 6}]},
                              {"ranges": [{"path": "b.md", "start_line": 2, "end_line": 2},
                                          {"path": "a.md", "start_line": 20, "end_line": 20}]}],
                    "stale": [{"path": "old.md", "start_line": 3, "end_line": 3},
                              {"path": "a.md", "start_line": 40, "end_line": 40},
                              {"path": "a.md", "start_line": 5, "end_line": 5}]}
        judge = script.judge_text(question)
        self.assertEqual(judge(self.row("a.md", 4, 9)), (2, "a.md\tpart\t1"))  # a stale range too: 2
        self.assertEqual(judge(self.row("a.md", 5, 6)), (2, "a.md\tpart\t1"))  # another passage, one unit
        self.assertEqual(judge(self.row("a.md", 18, 22)), (2, "a.md\tpart\t2"))
        self.assertEqual(judge(self.row("b.md", 1, 3)), (2, "b.md\tpart\t2"))
        self.assertEqual(judge(self.row("a.md", 6, 9)), (1, "a.md\tline\t6"))  # the range not whole
        self.assertEqual(judge(self.row("old.md", 1, 4)), (0, "old.md\tline\t1"))
        self.assertEqual(judge(self.row("a.md", 39, 41)), (0, "a.md\tline\t39"))  # stale in a named file
        self.assertEqual(judge(self.row("other.md", 5, 6)), (None, "other.md\tline\t5"))

    def test_the_product_grades_and_the_count_of_the_relevant(self):
        loaded = script.load_products(write_products(self.tmp / "set"))
        first, second, third = loaded["questions"]
        grades = [first["judge"]({"path": f"product-98765000{n}.md"})[0] for n in range(1, 6)]
        self.assertEqual(grades, [2, 1, 0, None, 2])
        # the doubled judgement counts once
        self.assertEqual([q["relevant_judged"] for q in (first, second, third)], [2, 0, 0])
        self.assertEqual(first["judge"]({"path": "product-987650004.md"})[1], "987650004")
        self.assertEqual(len(loaded["files"]), 5)

    def test_two_labels_for_one_pair_are_refused(self):
        folder = write_products(self.tmp / "set", labels=LABELS + [("876540001", "987650001", "Partial")])
        with self.assertRaises(script.Refused) as caught:
            script.load_products(folder)
        self.assertIn("1 question and product pairs", str(caught.exception))
        self.assert_nothing_of_the_set(str(caught.exception), folder)

    def test_a_label_of_another_word_is_refused(self):
        folder = write_products(self.tmp / "set", labels=[("876540001", "987650001", "Vorlan")])
        with self.assertRaises(script.Refused) as caught:
            script.load_products(folder)
        self.assert_nothing_of_the_set(str(caught.exception), folder)

    def test_the_tamil_grades(self):
        loaded = script.load_tamil(write_set(self.tmp / "set"))
        first = loaded["questions"][0]  # zqx-ask-1, judged zqx-doc-b, the second of the sorted ids
        self.assertEqual(first["judge"]({"path": "doc-00002.md"}), (2, "zqx-doc-b"))
        self.assertEqual(first["judge"]({"path": "doc-00001.md"}), (None, "zqx-doc-a"))
        self.assertEqual(first["relevant_judged"], 1)

    def test_the_halves(self):
        self.assertEqual([script.half_of(c + "f" * 63) for c in "078f"], ["A", "A", "B", "B"])

    def test_the_repository_set_in_both_forms(self):
        typed, query = (script.load_text(script.scorer.DEFAULT_JUDGMENTS, form) for form in ("question", "query"))
        self.assertEqual((typed["name"], query["name"]), ("text-question", "text-query"))
        data = json.loads(script.scorer.DEFAULT_JUDGMENTS.read_text(encoding="utf-8"))["questions"]
        self.assertEqual([q["text"] for q in typed["questions"]], [q["question"] for q in data])
        self.assertEqual([q["text"] for q in query["questions"]], [q["query"] for q in data])
        unanswered = [q for q in typed["questions"] if q["no_answer"]]
        self.assertEqual(len(unanswered), sum(q["kind"] == "no-answer" for q in data))
        self.assertTrue(unanswered)
        self.assertEqual({q["relevant_judged"] for q in unanswered}, {0})

    def test_places_that_are_refused_before_anything_runs(self):
        folder = write_products(self.tmp / "set")
        fake = self.tmp / "searchd"
        fake.write_text("")
        inside = ROOT / "list-cut-refused.json"
        cases = [(self.tmp / "work", inside, "--out lies inside the repository"),
                 (ROOT / "list-cut-refused-work", self.tmp / "out.json", "--work lies inside the repository"),
                 (self.tmp / "work", folder / "out.json", "--out lies inside the set's folder"),
                 (self.tmp, self.tmp / "out.json", "--work exists already"),
                 (self.tmp / "work", fake, "--out exists already")]
        for work, out_path, sentence in cases:
            code, out, err = self.call("products", "--set", folder, "--searchd", fake, "--work", work,
                                       "--out", out_path)
            self.assertEqual(code, 1, sentence)
            self.assertIn(sentence, err)
            self.assert_nothing_of_the_set(out + err, folder)
        self.assertFalse(inside.exists())
        self.assertFalse((self.tmp / "work").exists())
        self.assertFalse((ROOT / "list-cut-refused-work").exists())

    def test_a_bad_argument_does_not_echo_it(self):
        folder = self.tmp / "set"
        code, out, err = self.call("tamil", "--set", folder, folder)
        self.assertEqual(code, 2)
        self.assert_nothing_of_the_set(out + err, folder)


STAND_IN = """#!{python}
import json, subprocess, sys
done = subprocess.run([{binary!r}, *sys.argv[1:]], capture_output=True)
answer = json.loads(done.stdout)
answer["research_lexical_bound"] = 7.5
if {differs!r} and answer["evidence"]:
    answer["evidence"][0][{differs!r}] = 999
sys.stdout.write(json.dumps(answer))
"""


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

    def run_set(self, *command, name="one", extra=()):
        out_path = self.tmp / f"{name}.json"
        code, out, err = self.call(*command, "--searchd", self.binary, "--work", self.tmp / f"work-{name}",
                                   "--out", out_path, *extra)
        self.assertEqual((code, err), (0, ""))
        written = out_path.read_text(encoding="utf-8")
        self.assertIn(digest(written), out)
        return json.loads(written), out, written

    def engine_rows(self, text, name="one"):
        args = public_set_run.question_args(self.tmp / f"work-{name}" / "index", text, "content")
        done = subprocess.run([str(self.binary), *args], capture_output=True, timeout=120, check=True)
        return json.loads(done.stdout)["evidence"]

    def test_a_product_run(self):
        folder = write_products(self.tmp / "set")
        record, out, written = self.run_set("products", "--set", folder)
        self.assert_nothing_of_the_set(out + written, folder)
        self.assertEqual((record["schema"], record["set"], record["field"], record["top_k"]),
                         ("list-cut-run-v1", "products", "content", 100))
        self.assertEqual(record["engine"]["searchd_sha256"], hashlib.sha256(self.binary.read_bytes()).hexdigest())
        ids = [q["q"] for q in record["questions"]]
        self.assertEqual(ids, sorted(digest(q[0]) for q in QUERIES))
        entry = next(q for q in record["questions"] if q["q"] == digest("876540001"))
        self.assertEqual((entry["half"], entry["relevant_judged"], entry["bound"], entry["refused"]),
                         (script.half_of(entry["q"]), 2, None, False))
        # the engine's rows, in its order
        rows = self.engine_rows("vorlan")
        self.assertEqual(len(rows), 4)
        expected = [{"score": r["fused_score"], "lexical": r["lexical_score"],
                     "bytes": len(r["content"].encode("utf-8")),
                     "grade": {"1": 2, "2": 1, "3": 0, "4": None}[r["path"][-4]],
                     "unit": digest(r["path"][len("product-"):-len(".md")])[:16]} for r in rows]
        self.assertEqual(entry["results"], expected)
        counts = record["counts"]
        self.assertEqual((counts["questions"], counts["asked"], counts["refused"], counts["rows"]), (3, 3, 0, 5))
        self.assertEqual(counts["by_grade"], {"2": 1, "1": 2, "0": 1, "null": 1})
        _, _, again = self.run_set("products", "--set", folder, name="two")
        self.assertEqual(again, written)

    def test_no_row_is_lost_at_a_hundred_and_two_passages_share_a_unit(self):
        many = "".join(f"# Part {n}\n\nThe vorlan {'pad ' * (n % 7)}is here.\n\n" for n in range(60))
        documents = [{"_id": "zqx-doc-a", "text": many}, {"_id": "zqx-doc-b", "text": many}]
        folder = write_set(self.tmp / "set", documents=documents,
                           questions=[{"_id": "zqx-ask-1", "text": "vorlan"}],
                           judgements=[("zqx-ask-1", "zqx-doc-a")])
        record, out, written = self.run_set("tamil", "--set", folder)
        self.assert_nothing_of_the_set(out + written, folder)
        rows = record["questions"][0]["results"]
        self.assertEqual(len(rows), len(self.engine_rows("vorlan")))
        self.assertGreater(len(rows), 1)
        units = {digest("zqx-doc-a")[:16], digest("zqx-doc-b")[:16]}
        self.assertLessEqual({r["unit"] for r in rows}, units)
        self.assertEqual([r["score"] for r in rows], [r["fused_score"] for r in self.engine_rows("vorlan")])

    def test_a_refused_question(self):
        questions = [{"_id": "zqx-ask-1", "text": "vorlan"},
                     {"_id": "zqx-ask-2", "text": "xylofrant " * 150_000}]  # too long for a command
        folder = write_set(self.tmp / "set", questions=questions, judgements=[("zqx-ask-2", "zqx-doc-a")])
        record, out, written = self.run_set("tamil", "--set", folder,
                                            extra=("--bound-binary", self.stand_in()))
        self.assert_nothing_of_the_set(out + written, folder)
        self.assertEqual((record["counts"]["questions"], record["counts"]["asked"], record["counts"]["refused"]),
                         (2, 1, 1))
        entry = next(q for q in record["questions"] if q["q"] == digest("zqx-ask-2"))
        self.assertEqual((entry["refused"], entry["results"], entry["bound"], entry["relevant_judged"]),
                         (True, [], None, 1))

    def stand_in(self, differs=""):
        path = self.tmp / f"bound{differs}"
        path.write_text(STAND_IN.format(python=sys.executable, binary=str(self.binary), differs=differs))
        path.chmod(0o755)
        return path

    def test_the_bound_pass(self):
        folder = write_products(self.tmp / "set")
        record, out, written = self.run_set("products", "--set", folder,
                                            extra=("--bound-binary", self.stand_in()))
        self.assert_nothing_of_the_set(out + written, folder)
        self.assertEqual([q["bound"] for q in record["questions"]], [7.5] * 3)
        self.assertIn('"differed": 0', out)

    def test_a_second_answer_that_differs_is_counted(self):
        folder = write_products(self.tmp / "set")
        for number, member in enumerate(("path", "start_line", "end_line", "fused_score", "lexical_score")):
            record, out, _ = self.run_set("products", "--set", folder, name=str(number),
                                          extra=("--bound-binary", self.stand_in(member)))
            # the third question has no row, so nothing to differ in
            self.assertIn('"differed": 2', out, member)
            self.assertEqual(sorted(q["bound"] is None for q in record["questions"]), [False, True, True], member)

    def test_a_second_answer_without_the_member_is_counted(self):
        folder = write_products(self.tmp / "set")
        record, out, _ = self.run_set("products", "--set", folder, extra=("--bound-binary", self.binary))
        self.assertIn('"without": 3', out)
        self.assertEqual([q["bound"] for q in record["questions"]], [None] * 3)

    def test_the_repository_set_runs(self):
        record, _, _ = self.run_set("text", "--form", "query")
        self.assertEqual(record["set"], "text-query")
        self.assertEqual(record["counts"]["questions"], len(record["questions"]))
        self.assertTrue(any(q["no_answer"] for q in record["questions"]))
        self.assertEqual(sum(record["counts"]["by_grade"].values()), record["counts"]["rows"])


if __name__ == "__main__":
    unittest.main()
