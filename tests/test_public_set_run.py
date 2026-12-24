"""S9-T15: `scripts/public_set_run.py` on a small invented set.

The figures against values worked by hand, each refusal, the work folder, the
control, and that nothing of the set comes out. Every word and id here is
invented.

The tests that need `searchd` find it as `test_compare_answers.py` does:
`$SEARCHD_BINARY`, else one `zig build --prefix <tmp>`; `SEARCH_SIMPLI_NO_ZIG=1`
(CI) skips them."""

import contextlib
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import public_set_run as script  # noqa: E402

# Invented words; the last two are made-up Tamil letters strung together.
DOCUMENTS = {
    "zqx-doc-b": "Vorlan quimbet\n\nThe vorlan stands by the drimmel. ழூடப் பலிகோ.\n",
    "zqx-doc-a": "Sprindle notes\n\nA sprindle turns the gavotin slowly.\n",
    "zqx-doc-c": "Gavotin\n\nThe gavotin is kept in the marrowick.\n",
}
QUESTIONS = {
    "zqx-ask-1": "Where does the vorlan stand?",
    "zqx-ask-2": "What turns the gavotin?",
    "zqx-ask-3": "xylofrant quuzzle",
}
JUDGEMENTS = [("zqx-ask-1", "zqx-doc-b"), ("zqx-ask-2", "zqx-doc-a"), ("zqx-ask-3", "zqx-doc-c")]
SECRETS = ["zqx-", "vorlan", "quimbet", "drimmel", "sprindle", "gavotin", "marrowick", "xylofrant",
           "quuzzle", "ழூடப்", "பலிகோ"]


def page(rows, total=None, truncated=()):
    entries = [{"row_idx": n, "row": row, "truncated_cells": list(truncated)} for n, row in enumerate(rows)]
    return {"rows": entries, "num_rows_total": len(rows) if total is None else total, "partial": False}


def documents_rows(mapping):
    return [{"_id": key, "text": text} for key, text in mapping.items()]


def write_set(folder: Path, documents=None, questions=None, judgements=None) -> Path:
    folder.mkdir()
    documents = documents_rows(DOCUMENTS) if documents is None else documents
    questions = documents_rows(QUESTIONS) if questions is None else questions
    judgements = JUDGEMENTS if judgements is None else judgements
    judged = [{"query-id": q, "corpus-id": c} for q, c in judgements]
    for kind, rows in (("corpus", documents), ("queries", questions), ("qrels", judged)):
        (folder / f"{kind}-ta-0.json").write_text(json.dumps(page(rows), ensure_ascii=False), encoding="utf-8")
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


class Figures(unittest.TestCase):
    def test_two_relevant_at_ranks_two_and_four(self):
        row = script.question_figures([7, 1, 8, 2], {1, 2})
        dcg = 1 / math.log2(3) + 1 / math.log2(5)  # 1.0616063
        ideal = 1 + 1 / math.log2(3)  # 1.6309298
        self.assertAlmostEqual(row["ndcg@10"], dcg / ideal)
        self.assertAlmostEqual(row["ndcg@10"], 0.650921, places=5)
        self.assertEqual(row["mrr@10"], 0.5)
        self.assertEqual((row["recall@10"], row["recall@100"]), (1.0, 1.0))
        self.assertEqual(row["first_relevant_rank"], 2)

    def test_ranks_past_ten_and_past_a_hundred(self):
        ranked = list(range(1000, 1010)) + [1] + list(range(2000, 2089)) + [2]
        self.assertEqual(ranked.index(2) + 1, 101)
        row = script.question_figures(ranked, {1, 2})
        self.assertEqual((row["ndcg@10"], row["mrr@10"], row["recall@10"]), (0.0, 0.0, 0.0))
        self.assertEqual(row["recall@100"], 0.5)
        self.assertEqual(row["relevant_ranks"], [11, 101])

    def test_the_ideal_list_is_cut_at_ten(self):
        relevant = set(range(1, 13))
        row = script.question_figures(list(range(1, 11)), relevant)
        self.assertAlmostEqual(row["ndcg@10"], 1.0)
        self.assertAlmostEqual(row["recall@10"], 10 / 12)

    def test_the_counts_and_means(self):
        relevant = {1: {1}, 2: {2}, 3: {3}, 4: {4}}
        lists = [[1], [9, 2], list(range(100, 110)) + [3], []]
        totals = script.figures(lists, relevant)["totals"]
        self.assertEqual((totals["first"], totals["within_10"], totals["within_100"], totals["nowhere"]),
                         (1, 2, 3, 1))
        self.assertEqual(totals["no_hit"], 1)
        self.assertAlmostEqual(totals["mrr@10"], (1 + 0.5) / 4)
        self.assertAlmostEqual(totals["ndcg@10"], (1 + 1 / math.log2(3)) / 4)
        self.assertAlmostEqual(totals["recall@10"], 0.5)
        self.assertAlmostEqual(totals["recall@100"], 0.75)

    def test_an_unjudged_document_gains_nothing(self):
        self.assertEqual(script.question_figures([5, 6], {1})["ndcg@10"], 0.0)

    def test_a_file_is_counted_at_its_first_hit(self):
        self.assertEqual(script.first_hits([3, 3, 1, 3, 2, 1]), [3, 1, 2])

    def test_a_question_asks_for_a_hundred_and_nothing_else(self):
        self.assertEqual(script.question_args(Path("i"), "w", "both"),
                         ["evidence", "i", "w", "--search-field", "both", "--top-k", "100"])


class Control(unittest.TestCase):
    def test_words_split_at_space_and_punctuation_and_fold_nothing(self):
        self.assertEqual(script.words("Vorlan's, DRIMMEL-fen\n(ழூடப்)."),
                         ["vorlan", "s", "drimmel", "fen", "ழூடப்"])
        self.assertEqual(script.words("gavotins gavotin"), ["gavotins", "gavotin"])

    def test_length_counts_against_a_document(self):
        # N 3, df 2, average length 5; scores are idf * 2.2/1.66 and idf * 4.4/4.46.
        documents = ["drimmel fen", "drimmel drimmel " + "pad " * 10, "other"]
        scores = script.bm25_scores(documents, "drimmel")
        idf = math.log(1 + 1.5 / 2.5)
        self.assertAlmostEqual(scores[1], idf * 2.2 / 1.66)
        self.assertAlmostEqual(scores[2], idf * 4.4 / 4.46)
        self.assertEqual(script.bm25_rank(documents, "Drimmel?"), [1, 2])

    def test_equal_scores_go_by_place_and_no_word_means_no_hit(self):
        self.assertEqual(script.bm25_rank(["fen", "fen"], "fen"), [1, 2])
        self.assertEqual(script.bm25_rank(["fen"], "gavotin"), [])


class Refusals(Scratch):
    def refusal(self, set_folder, work=None, sentence=""):
        fake = self.tmp / "searchd"
        fake.write_text("")
        code, out, err = self.call("--set", set_folder, "--searchd", fake, "--work", work or self.tmp / "work",
                                   "--out-json", self.tmp / "out.json")
        self.assertEqual(code, 1)
        self.assertIn(sentence, err)
        self.assert_nothing_of_the_set(out + err, set_folder)
        self.assertFalse((self.tmp / "out.json").exists())

    def test_a_missing_file(self):
        folder = write_set(self.tmp / "set")
        (folder / "qrels-ta-0.json").rename(folder / "kept-aside")
        self.refusal(folder, sentence="there is no qrels-*.json")

    def test_a_missing_page(self):
        folder = write_set(self.tmp / "set")
        (folder / "corpus-ta-0.json").write_text(json.dumps(page(documents_rows(DOCUMENTS), total=4)))
        self.refusal(folder, sentence="A file is missing")

    def test_a_double_document_id(self):
        rows = documents_rows(DOCUMENTS)
        self.refusal(write_set(self.tmp / "set", documents=rows + rows[:1]), sentence="double in the corpus")

    def test_a_double_question_id(self):
        rows = documents_rows(QUESTIONS)
        self.refusal(write_set(self.tmp / "set", questions=rows + rows[:1]), sentence="double in the queries")

    def test_a_judgement_of_a_document_that_is_not_there(self):
        folder = write_set(self.tmp / "set", judgements=JUDGEMENTS + [("zqx-ask-1", "zqx-doc-none")])
        self.refusal(folder, sentence="document id that is not there")

    def test_a_judgement_of_a_question_that_is_not_there(self):
        folder = write_set(self.tmp / "set", judgements=JUDGEMENTS + [("zqx-ask-none", "zqx-doc-a")])
        self.refusal(folder, sentence="question id that is not there")

    def test_a_cell_cut_short(self):
        folder = write_set(self.tmp / "set")
        (folder / "queries-ta-0.json").write_text(json.dumps(page(documents_rows(QUESTIONS), truncated=["text"])))
        self.refusal(folder, sentence="cut short")

    def test_a_file_that_is_not_json(self):
        folder = write_set(self.tmp / "set")
        (folder / "corpus-ta-0.json").write_text("zqx-doc-a vorlan {")
        self.refusal(folder, sentence="expected shape")

    def test_work_inside_the_set(self):
        folder = write_set(self.tmp / "set")
        self.refusal(folder, work=folder / "work", sentence="inside the set's folder")
        self.assertFalse((folder / "work").exists())

    def test_work_inside_the_repository(self):
        work = ROOT / "public-set-run-refused-work"
        self.refusal(write_set(self.tmp / "set"), work=work, sentence="inside the repository")
        self.assertFalse(work.exists())

    def test_work_that_exists(self):
        self.refusal(write_set(self.tmp / "set"), work=self.tmp, sentence="exists already")

    def test_a_bad_argument_does_not_echo_it(self):
        folder = self.tmp / "set"
        code, out, err = self.call("--set", folder, "--searchd", self.tmp / "s", "--work", self.tmp / "work",
                                   "--out-json", self.tmp / "out.json", folder)
        self.assertEqual(code, 2)
        self.assert_nothing_of_the_set(out + err, folder)

    def test_a_folder_of_out_json_that_is_not_there(self):
        folder = write_set(self.tmp / "set")
        fake = self.tmp / "searchd"
        fake.write_text("")
        code, out, err = self.call("--set", folder, "--searchd", fake, "--work", self.tmp / "work",
                                   "--out-json", self.tmp / "no-folder" / "out.json")
        self.assertEqual(code, 1)
        self.assertIn("folder of --out-json is not there", err)
        self.assertFalse((self.tmp / "work").exists())
        self.assert_nothing_of_the_set(out + err, folder)


def build_searchd(scratch: Path) -> Path:
    override = os.environ.get("SEARCHD_BINARY")
    if override:
        return Path(override)
    if shutil.which("zig") is None:
        raise AssertionError("zig is not on PATH and SEARCHD_BINARY is not set")
    prefix = scratch / "prefix"
    built = subprocess.run(["zig", "build", "--prefix", str(prefix)], cwd=ROOT / "zig",
                           capture_output=True, text=True, timeout=540)
    if built.returncode != 0:
        raise AssertionError("zig build failed:\n" + built.stderr)
    return prefix / "bin" / "searchd"


class WithSearchd(Scratch):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest("SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
        cls.binary_dir = tempfile.TemporaryDirectory()
        cls.binary = build_searchd(Path(cls.binary_dir.name))

    @classmethod
    def tearDownClass(cls):
        cls.binary_dir.cleanup()

    def test_a_run_counts_and_gives_nothing_of_the_set(self):
        folder = write_set(self.tmp / "set")
        work, out_json = self.tmp / "work", self.tmp / "out.json"
        code, out, err = self.call("--set", folder, "--searchd", self.binary, "--work", work, "--out-json", out_json)
        self.assertEqual((code, err), (0, ""))
        written = out_json.read_text(encoding="utf-8")
        self.assert_nothing_of_the_set(out + written, folder)
        result = json.loads(written)
        self.assertEqual(result["schema"], "public-set-run-v2")
        self.assertNotIn("published_by_others", result)
        self.assertNotIn("Published", out)
        self.assertEqual((result["documents"], result["documents_indexed"], result["questions"],
                          result["judgements"]), (3, 3, 3, 3))
        self.assertTrue(result["engine_version"].startswith("search-simpli "))
        self.assertEqual(list(result["results"]), ["content", "both", script.CONTROL])
        for name, block in result["results"].items():
            totals = block["totals"]
            # the third question's words are in no document
            self.assertEqual((totals["no_hit"], totals["nowhere"], totals["refused"]), (1, 1, 0), name)
            self.assertEqual([q["place"] for q in block["questions"]], [1, 2, 3])
            self.assertIsNone(block["questions"][2]["first_relevant_rank"])
        # places follow the sorted ids, not the order written
        self.assertEqual((work / "corpus" / "doc-00002.md").read_text(encoding="utf-8"), DOCUMENTS["zqx-doc-b"])
        self.assertEqual(result["results"]["content"]["questions"][0]["first_relevant_rank"], 1)
        self.assertIn("| nDCG@10 |", out)

    def run_set(self, folder, *extra):
        out_json = self.tmp / "out.json"
        code, out, err = self.call("--set", folder, "--searchd", self.binary, "--work", self.tmp / "work",
                                   "--out-json", out_json, *extra)
        self.assertEqual((code, err), (0, ""))
        self.assert_nothing_of_the_set(out + out_json.read_text(encoding="utf-8"), folder)
        return json.loads(out_json.read_text(encoding="utf-8"))["results"]

    def test_a_file_with_two_hits_is_ranked_once(self):
        documents = dict(DOCUMENTS)
        documents["zqx-doc-a"] = "# One\n\nThe vorlan is here.\n\n# Two\n\nThe vorlan is there.\n"
        folder = write_set(self.tmp / "set", documents=documents_rows(documents),
                           questions=[{"_id": "zqx-ask-1", "text": "vorlan"}],
                           judgements=[("zqx-ask-1", "zqx-doc-a")])
        results = self.run_set(folder, "--fields", "content")
        hits = subprocess.run([str(self.binary), *script.question_args(self.tmp / "work" / "index",
                                                                       "vorlan", "content")],
                              capture_output=True, timeout=120, check=True)
        paths = [hit["path"] for hit in json.loads(hits.stdout)["evidence"]]
        self.assertEqual((paths.count("doc-00001.md"), len(set(paths))), (2, 2))
        row = results["content"]["questions"][0]
        self.assertEqual(row["ranked_documents"], 2)
        self.assertEqual(len(row["relevant_ranks"]), 1)

    def test_each_field_is_asked_under_its_own_name(self):
        # "00003" is in no document, only in the third file's name; "marrowick"
        # is in the third document and in no name. The engine's `content` also
        # matches a name, so the second question tells the two fields apart.
        folder = write_set(self.tmp / "set", questions=[{"_id": "zqx-ask-1", "text": "00003"},
                                                        {"_id": "zqx-ask-2", "text": "marrowick"}],
                           judgements=[("zqx-ask-1", "zqx-doc-c"), ("zqx-ask-2", "zqx-doc-c")])
        results = self.run_set(folder, "--fields", "content,filename")
        ranks = {field: [q["first_relevant_rank"] for q in results[field]["questions"]]
                 for field in ("content", "filename")}
        self.assertEqual(ranks, {"content": [1, 1], "filename": [1, None]})

    def test_a_question_too_long_for_a_command_counts_as_refused(self):
        questions = dict(QUESTIONS)
        questions["zqx-ask-3"] = "xylofrant " * 150_000
        folder = write_set(self.tmp / "set", questions=documents_rows(questions))
        results = self.run_set(folder, "--fields", "content")
        self.assertEqual(results["content"]["totals"]["refused"], 1)
        self.assertEqual(results["content"]["totals"]["no_hit"], 1)

    def test_an_engine_that_fails_says_nothing_of_the_set(self):
        folder = write_set(self.tmp / "set")
        fake = self.tmp / "fails"
        fake.write_text("#!/bin/sh\necho 'vorlan zqx-doc-a' >&2\nexit 3\n")
        fake.chmod(0o755)
        code, out, err = self.call("--set", folder, "--searchd", fake, "--work", self.tmp / "work",
                                   "--out-json", self.tmp / "out.json")
        self.assertEqual(code, 1)
        self.assertIn("exited 3", err)
        self.assert_nothing_of_the_set(out + err, folder)


if __name__ == "__main__":
    unittest.main()
