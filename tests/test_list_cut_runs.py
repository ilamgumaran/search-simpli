"""S8-T20: `scripts/research/list_cut_runs.py` on invented sets.

Each grade rule, the halves, the engine's order under both fields, `unit` for
two passages of one thing, a refused question, the refused places, the second
pass through a stand-in program, and that nothing of a set comes out. Every word and id of the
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
from unittest import mock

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
        first, second, third = loaded["sets"]["products"]
        self.assertEqual(loaded["judged_twice"], 0)
        grades = [first["judge"]({"path": f"product-98765000{n}.md"})[0] for n in range(1, 6)]
        self.assertEqual(grades, [2, 1, 0, None, 2])
        # the doubled judgement counts once
        self.assertEqual([q["relevant_judged"] for q in (first, second, third)], [2, 0, 0])
        self.assertEqual(first["judge"]({"path": "product-987650004.md"})[1], "987650004")
        self.assertEqual(len(loaded["files"]), 5)

    def test_a_pair_judged_twice_takes_the_higher_grade_in_any_order(self):
        twice = [("876540001", "987650001", "Partial"), ("876540001", "987650002", "Irrelevant"),
                 ("876540001", "987650003", "Partial")]
        seen = []
        for name, labels in (("after", LABELS + twice), ("before", twice + LABELS),
                             ("reversed", (LABELS + twice)[::-1])):
            loaded = script.load_products(write_products(self.tmp / name, labels=labels))
            first = loaded["sets"]["products"][0]
            seen.append(([first["judge"]({"path": f"product-98765000{n}.md"})[0] for n in range(1, 6)],
                         first["relevant_judged"], loaded["judged_twice"]))
        self.assertEqual(seen, [([2, 1, 1, None, 2], 2, 3)] * 3)

    def test_a_label_of_another_word_is_refused(self):
        folder = write_products(self.tmp / "set", labels=[("876540001", "987650001", "Vorlan")])
        with self.assertRaises(script.Refused) as caught:
            script.load_products(folder)
        self.assert_nothing_of_the_set(str(caught.exception), folder)

    def test_the_tamil_grades(self):
        loaded = script.load_tamil(write_set(self.tmp / "set"))
        first = loaded["sets"]["tamil"][0]  # zqx-ask-1, judged zqx-doc-b, the second of the sorted ids
        self.assertEqual(first["judge"]({"path": "doc-00002.md"}), (2, "zqx-doc-b"))
        self.assertEqual(first["judge"]({"path": "doc-00001.md"}), (None, "zqx-doc-a"))
        self.assertEqual(first["relevant_judged"], 1)

    def test_the_halves(self):
        self.assertEqual([script.half_of(c + "f" * 63) for c in "078f"], ["A", "A", "B", "B"])

    def test_the_repository_set_in_both_forms(self):
        loaded = script.load_text(script.scorer.DEFAULT_JUDGMENTS)
        self.assertEqual(list(loaded["sets"]), ["text-question", "text-query"])
        typed, query = loaded["sets"].values()
        data = json.loads(script.scorer.DEFAULT_JUDGMENTS.read_text(encoding="utf-8"))["questions"]
        self.assertEqual([q["text"] for q in typed], [q["question"] for q in data])
        self.assertEqual([q["text"] for q in query], [q["query"] for q in data])
        unanswered = [q for q in typed if q["no_answer"]]
        self.assertEqual(len(unanswered), sum(q["kind"] == "no-answer" for q in data))
        self.assertTrue(unanswered)
        self.assertEqual({q["relevant_judged"] for q in unanswered}, {0})

    def test_bytes_are_those_of_utf_8(self):
        row = {"score": 1.0, "lexical": 1.0, "content": "a \u00e9 \u0bb4"}  # 1, 2 and 3 bytes a letter
        self.assertEqual(script.result_row(row, lambda r: (None, "u"))["bytes"], 8)

    def test_the_relevant_of_the_text_set_are_counted_by_file_and_part(self):
        real = json.loads(script.scorer.DEFAULT_JUDGMENTS.read_text(encoding="utf-8"))
        rng = lambda path, line: {"path": path, "start_line": line, "end_line": line, "keys": ["zqx"]}
        question = {"id": "zqx-1", "kind": "zqx", "question": "zqx?", "query": "zqx",
                    "files": ["a.md", "b.md"], "single_source": False, "readable_now": True,
                    # one part in two files, and a second part with two ranges in one file
                    "parts": [{"ranges": [rng("a.md", 1), rng("b.md", 1)]},
                              {"ranges": [rng("a.md", 5), rng("a.md", 9)]}]}
        judgments = self.tmp / "judgments.json"
        judgments.write_text(json.dumps({"schema": real["schema"], "corpus": real["corpus"],
                                         "kinds": {"zqx": {"questions": 1}}, "questions": [question]}))
        loaded = script.load_text(judgments)
        self.assertEqual([q[0]["relevant_judged"] for q in loaded["sets"].values()], [3, 3])

    def test_the_rows_of_both_answers(self):
        both = {"results": [{"citation": {"path": "a.md", "start_line": 1, "end_line": 2}, "content": "x",
                             "score": 0.7, "ranking": {"lexical": {"score": 0.2}}}]}
        row = script.rows_of(both)[0]
        self.assertEqual((row["path"], row["start_line"], row["end_line"], row["score"], row["lexical"]),
                         ("a.md", 1, 2, 0.7, 0.2))
        content = {"evidence": [{"path": "a.md", "start_line": 1, "end_line": 2, "content": "x",
                                 "fused_score": 0.5, "lexical_score": 0.3}]}
        self.assertEqual((script.rows_of(content)[0]["score"], script.rows_of(content)[0]["lexical"]), (0.5, 0.3))

    def test_the_second_answer_without_its_four_members_must_equal_the_first(self):
        first = {"query": "w", "evidence": [1]}
        four = {"research_unit_held": 1.0, "research_unit_asked": 2.0, "research_lexical_bound": 3.0,
                "research_lexical_bound_tight": 4.0}
        self.assertEqual(script.units_of(first, {**first, **four}),
                         ({"held": 1.0, "asked": 2.0, "loose": 3.0, "tight": 4.0}, True))
        self.assertEqual(script.units_of(first, {**first, **four, "query": "v"}), (None, False))
        self.assertEqual(script.units_of(first, {**first, **four, "more": 1}), (None, False))
        self.assertEqual(script.units_of(first, None), (None, False))
        for member in four:
            rest = {k: v for k, v in four.items() if k != member}
            self.assertEqual(script.units_of(first, {**first, **rest}), (None, True), member)

    def test_places_that_are_refused_before_anything_runs(self):
        folder = write_products(self.tmp / "set")
        fake = self.tmp / "searchd"
        fake.write_text("")
        inside = ROOT / "list-cut-refused-out"
        kept = self.tmp / "kept"
        kept.mkdir()
        (kept / "products-both.json").write_text("")
        cases = [(self.tmp / "work", inside, "--out lies inside the repository"),
                 (ROOT / "list-cut-refused-work", self.tmp / "out", "--work lies inside the repository"),
                 (self.tmp / "work", folder / "out", "--out lies inside the set's folder"),
                 (self.tmp, self.tmp / "out", "--work exists already"),
                 (self.tmp / "work", fake, "--out is not a folder"),
                 (self.tmp / "work", kept, "A run file exists already")]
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


# Runs the engine and adds the four members; `change` is run on the answer first.
STAND_IN = """#!{python}
import json, subprocess, sys
done = subprocess.run([{binary!r}, *sys.argv[1:]], capture_output=True)
if done.returncode:
    sys.exit(done.returncode)
answer = json.loads(done.stdout)
rows = answer.get("evidence", answer.get("results"))
{change}
answer.update(research_unit_held=1.5, research_unit_asked=2.5, research_lexical_bound=7.5,
              research_lexical_bound_tight={tight!r})
sys.stdout.write(json.dumps(answer))
"""
UNITS = {"held": 1.5, "asked": 2.5, "loose": 7.5, "tight": 100.0}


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
        """The run files by their name without `.json`, the screen, and the files' text."""
        folder = self.tmp / name
        code, out, err = self.call(*command, "--searchd", self.binary, "--work", self.tmp / f"work-{name}",
                                   "--out", folder, *extra)
        self.assertEqual((code, err), (0, ""))
        records, written = {}, ""
        for path in sorted(folder.iterdir()):
            text = path.read_text(encoding="utf-8")
            self.assertIn(digest(text), out)
            records[path.stem] = json.loads(text)
            written += text
        return records, out, written

    def engine_answer(self, text, field="content", name="one", index="index"):
        args = public_set_run.question_args(self.tmp / f"work-{name}" / index, text, field)
        done = subprocess.run([str(self.binary), *args], capture_output=True, timeout=120, check=True)
        return json.loads(done.stdout)

    def test_a_product_run(self):
        folder = write_products(self.tmp / "set")
        records, out, written = self.run_set("products", "--set", folder)
        self.assert_nothing_of_the_set(out + written, folder)
        self.assertEqual(sorted(records), ["products-both", "products-content"])
        grades = {"1": 2, "2": 1, "3": 0, "4": None}
        for field in ("content", "both"):
            record = records[f"products-{field}"]
            self.assertEqual((record["schema"], record["set"], record["field"], record["top_k"],
                              record["judged_twice"]), ("list-cut-run-v2", "products", field, 100, 0))
            self.assertEqual(record["units_checked"], {"asked": 0, "equal": 0, "differing": 0, "above_tight": 0, "filled": 0})
            self.assertIsNone(record["engine"]["bound_binary_sha256"])
            self.assertEqual(record["engine"]["searchd_sha256"],
                             hashlib.sha256(self.binary.read_bytes()).hexdigest())
            self.assertEqual([q["q"] for q in record["questions"]], sorted(digest(q[0]) for q in QUERIES))
            entry = next(q for q in record["questions"] if q["q"] == digest("876540001"))
            self.assertEqual((entry["half"], entry["relevant_judged"], entry["units"], entry["refused"]),
                             (script.half_of(entry["q"]), 2, None, False))
            # the engine's rows, in its order, from the one index
            rows = script.rows_of(self.engine_answer("vorlan", field))
            self.assertEqual(len(rows), 4)
            self.assertEqual(entry["results"], [
                {"score": r["score"], "lexical": r["lexical"], "bytes": len(r["content"].encode("utf-8")),
                 "grade": grades[r["path"][-4]], "unit": digest(r["path"][len("product-"):-len(".md")])[:16]}
                for r in rows])
            counts = record["counts"]
            self.assertEqual((counts["questions"], counts["asked"], counts["refused"], counts["rows"]), (3, 3, 0, 5))
            self.assertEqual(counts["by_grade"], {"2": 1, "1": 2, "0": 1, "null": 1})
        self.assertNotIn("differ without", out)
        self.assertFalse((self.tmp / "work-one" / "index-plain").exists())
        _, _, again = self.run_set("products", "--set", folder, name="two")
        self.assertEqual(again, written)

    def test_the_order_of_the_judgements_makes_no_difference(self):
        labels = LABELS + [("876540001", "987650001", "Partial")]
        first = self.run_set("products", "--set", write_products(self.tmp / "set", labels=labels))
        second = self.run_set("products", "--set", write_products(self.tmp / "set-2", labels=labels[::-1]),
                              name="two")
        self.assertEqual(first[2], second[2])
        self.assertEqual({r["judged_twice"] for r in first[0].values()}, {1})

    def test_no_row_is_lost_at_a_hundred_and_two_passages_share_a_unit(self):
        many = "".join(f"# Part {n}\n\nThe vorlan {'pad ' * (n % 7)}is here.\n\n" for n in range(60))
        documents = [{"_id": "zqx-doc-a", "text": many}, {"_id": "zqx-doc-b", "text": many}]
        folder = write_set(self.tmp / "set", documents=documents,
                           questions=[{"_id": "zqx-ask-1", "text": "vorlan"}],
                           judgements=[("zqx-ask-1", "zqx-doc-a")])
        records, out, written = self.run_set("tamil", "--set", folder)
        self.assert_nothing_of_the_set(out + written, folder)
        rows = records["tamil-content"]["questions"][0]["results"]
        self.assertEqual(len(rows), 100)
        self.assertEqual({r["unit"] for r in rows}, {digest("zqx-doc-a")[:16], digest("zqx-doc-b")[:16]})
        self.assertEqual([r["score"] for r in rows],
                         [r["fused_score"] for r in self.engine_answer("vorlan")["evidence"]])
        # `both` as the command line gives it: one passage a file, candidate_k 100
        self.assertEqual(len(records["tamil-both"]["questions"][0]["results"]), 2)
        self.assertEqual(self.engine_answer("vorlan", "both")["retrieval"]["candidate_k"], 100)

    def test_rows_are_not_sorted_by_lexical_under_both(self):
        # "00003" is only in the third file's name: that file stands first and
        # nothing of its text matched. "vorlan", in every other file, weighs less.
        documents = [{"_id": f"zqx-doc-{n}", "text": "drimmel\n" if n == 3 else "vorlan " + "pad " * 40 + "\n"}
                     for n in range(1, 7)]
        folder = write_set(self.tmp / "set", documents=documents,
                           questions=[{"_id": "zqx-ask-1", "text": "00003 vorlan"}],
                           judgements=[("zqx-ask-1", "zqx-doc-3")])
        records, _, _ = self.run_set("tamil", "--set", folder)
        answered = self.engine_answer("00003 vorlan", "both")["results"]
        lexical = [r["ranking"]["lexical"]["score"] for r in answered]
        self.assertNotEqual(lexical, sorted(lexical, reverse=True))  # or the test shows nothing
        rows = records["tamil-both"]["questions"][0]["results"]
        self.assertEqual([(r["score"], r["lexical"]) for r in rows],
                         [(r["score"], r["ranking"]["lexical"]["score"]) for r in answered])

    def test_the_tamil_count_of_differing_content_rows(self):
        folder = write_set(self.tmp / "set")
        _, out, _ = self.run_set("tamil", "--set", folder)
        self.assertTrue((self.tmp / "work-one" / "index-plain").is_dir())
        differ = sum(self.engine_answer(text)["evidence"] != self.engine_answer(text, index="index-plain")["evidence"]
                     for text in ("Where does the vorlan stand?", "What turns the gavotin?", "xylofrant quuzzle"))
        self.assertIn(f"differ without file-name sections {differ}\n", out)

    def test_the_count_sees_a_difference(self):
        rows = {"a": [1], "b": [2]}
        answers = lambda binary, args, work: {"evidence": rows["b" if args[1] == "plain" and args[2] == "y" else "a"]}
        with mock.patch.object(script, "answer", answers):
            self.assertEqual(script.differing_without_names([{"text": "x"}, {"text": "y"}], Path("index"),
                                                            Path("plain"), self.binary, self.tmp), 1)

    def stand_in(self, change="pass", tight=100.0):
        path = self.tmp / f"bound-{digest(change + str(tight))[:8]}"
        path.write_text(STAND_IN.format(python=sys.executable, binary=str(self.binary), change=change, tight=tight))
        path.chmod(0o755)
        return path

    def test_a_refused_question(self):
        questions = [{"_id": "zqx-ask-1", "text": "vorlan"},
                     {"_id": "zqx-ask-2", "text": "xylofrant " * 150_000}]  # too long for a command
        folder = write_set(self.tmp / "set", questions=questions, judgements=[("zqx-ask-2", "zqx-doc-a")])
        records, out, written = self.run_set("tamil", "--set", folder, extra=("--bound-binary", self.stand_in()))
        self.assert_nothing_of_the_set(out + written, folder)
        for record in records.values():
            self.assertEqual((record["counts"]["questions"], record["counts"]["asked"], record["counts"]["refused"]),
                             (2, 1, 1))
            self.assertEqual(record["units_checked"]["asked"], 1)
            entry = next(q for q in record["questions"] if q["q"] == digest("zqx-ask-2"))
            self.assertEqual((entry["refused"], entry["results"], entry["units"], entry["relevant_judged"]),
                             (True, [], None, 1))

    def test_the_second_pass(self):
        folder = write_products(self.tmp / "set")
        bound = self.stand_in()
        records, out, written = self.run_set("products", "--set", folder, extra=("--bound-binary", bound))
        self.assert_nothing_of_the_set(out + written, folder)
        for record in records.values():
            self.assertEqual([q["units"] for q in record["questions"]], [UNITS] * 3)
            self.assertEqual(record["units_checked"],
                             {"asked": 3, "equal": 3, "differing": 0, "above_tight": 0, "filled": 3})
            self.assertEqual(record["engine"]["bound_binary_sha256"], hashlib.sha256(bound.read_bytes()).hexdigest())
            self.assertEqual(record["engine"]["searchd_sha256"],
                             hashlib.sha256(self.binary.read_bytes()).hexdigest())

    def test_rows_above_tight_are_counted(self):
        folder = write_products(self.tmp / "set")
        records, _, _ = self.run_set("products", "--set", folder, extra=("--bound-binary", self.stand_in(tight=0.0)))
        for record in records.values():
            self.assertEqual(record["units_checked"]["above_tight"], record["counts"]["rows"])

    def test_above_tight_means_beyond_one_part_in_65536(self):
        def question(lexical):
            answers = {"first": {"evidence": [{"path": "p", "content": "x", "fused_score": 1,
                                               "lexical_score": lexical}]}}
            four = dict.fromkeys(script.UNIT_MEMBERS.values(), 65536.0)
            with mock.patch.object(script, "answer", lambda binary, args, work: (
                    answers["first"] if binary == "one" else {**answers["first"], **four})):
                entry = [{"id": "i", "text": "t", "no_answer": False, "relevant_judged": 0,
                          "judge": lambda row: (None, "u")}]
                return script.ask(entry, Path("index"), "content", "one", self.tmp, "two")[1]["above_tight"]
        self.assertEqual([question(65536.0), question(65537.0), question(65537.5)], [0, 0, 1])

    def test_a_second_answer_that_differs_is_counted(self):
        folder = write_products(self.tmp / "set")
        changes = ('if rows: rows[0]["content"] = "other"', 'answer["query"] = "other"', "sys.exit(3)")
        for number, change in enumerate(changes):
            records, _, _ = self.run_set("products", "--set", folder, name=str(number),
                                         extra=("--bound-binary", self.stand_in(change)))
            for record in records.values():
                checked = record["units_checked"]
                # the third question has no row, so no content to differ in
                expected = 2 if number == 0 else 3
                self.assertEqual((checked["asked"], checked["equal"], checked["differing"]),
                                 (3, 3 - expected, expected), change)
                self.assertEqual(sum(q["units"] is None for q in record["questions"]), expected, change)

    def test_a_second_answer_without_the_members(self):
        folder = write_products(self.tmp / "set")
        records, _, _ = self.run_set("products", "--set", folder, extra=("--bound-binary", self.binary))
        for record in records.values():
            checked = record["units_checked"]
            self.assertEqual((checked["equal"], checked["differing"], checked["filled"]), (3, 0, 0))
            self.assertEqual([q["units"] for q in record["questions"]], [None] * 3)

    def test_the_repository_set_runs(self):
        records, _, _ = self.run_set("text")
        self.assertEqual(sorted(records), ["text-query-both", "text-query-content",
                                           "text-question-both", "text-question-content"])
        for name, record in records.items():
            self.assertEqual(f"{record['set']}-{record['field']}", name)
            self.assertEqual(record["counts"]["questions"], len(record["questions"]))
            self.assertTrue(any(q["no_answer"] for q in record["questions"]))
            self.assertEqual(sum(record["counts"]["by_grade"].values()), record["counts"]["rows"])


if __name__ == "__main__":
    unittest.main()
