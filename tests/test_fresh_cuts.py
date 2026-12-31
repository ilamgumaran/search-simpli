"""S8-T51: `scripts/research/fresh_cuts.py` (HYP-7b) on invented texts and an invented set.

The unit by hand, the two parts together, the choice, the marks, the two runs with their refusals and bytes,
and for each of the page's checks before anything counts, a planted fault that makes it fail.

The one test of the engine beside it finds `searchd` as `test_public_set_run.py` does;
`SEARCH_SIMPLI_NO_ZIG=1` (CI) skips it."""

import contextlib
import io
import itertools
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for folder in ("scripts/research", "scripts", "src", "tests"):
    sys.path.insert(0, str(ROOT / folder))
import fresh_cuts as script  # noqa: E402
import list_cut  # noqa: E402
import research_invented_set as made  # noqa: E402
import small_layer  # noqa: E402
import word_weights as words  # noqa: E402
from test_public_set_run import build_searchd  # noqa: E402

COMMIT = "0123456789abcdef0123456789abcdef01234567"


def model_of(texts: dict):
    return small_layer.Model([script.invented_chunk(name, text) for name, text in texts.items()])


def idf(n, d):
    return math.log(1 + (n - d + 0.5) / (d + 0.5))


class Unit(unittest.TestCase):
    def test_held_and_asked_by_hand(self):
        model = model_of({"a": "boat rope", "b": "boat", "c": "lamp"})
        got = script.units(model, "boat boat lamp qqq")
        self.assertAlmostEqual(got["held"], idf(3, 2) + idf(3, 1))     # repeated words count once
        self.assertAlmostEqual(got["asked"], got["held"] + idf(3, 0))

    def test_forms_count_once_each_and_a_title_word_is_held_by_none(self):
        model = model_of({"boats": "boat", "b": "boats here", "c": "lamp"})
        self.assertAlmostEqual(script.units(model, "boat")["held"], idf(3, 1))      # the commonest form's count
        self.assertAlmostEqual(script.units(model, "boat boats")["held"], 2 * idf(3, 1))
        title = model_of({"harbour": "lamp", "other": "rope"})
        got = script.units(title, "harbour")
        self.assertEqual(got["held"], 0.0)
        self.assertAlmostEqual(got["asked"], idf(2, 0))

    def test_a_misspelt_word_counts_at_its_nearest_spelling(self):
        model = model_of({"a": "harbour", "b": "lamp"})
        self.assertAlmostEqual(script.units(model, "harbuor")["held"], idf(2, 1))

    def test_a_passage_of_average_length_scores_held(self):
        self.assertTrue(script.check_unit_is_a_score())

    def test_no_factor_where_every_word_is_listed(self):
        model = model_of({"a": "what is it", "b": "what now", "c": "rope here"})
        for text in ("what is it", "the and of", "what"):
            for factor in (0.1, 0.9):
                self.assertEqual(script.units(model, text, factor), script.units(model, text), (text, factor))
        self.assertLess(script.units(model, "what rope", 0.1)["held"], script.units(model, "what rope")["held"])

    def test_a_factor_on_a_listed_word(self):
        model = model_of({"a": "the boat", "b": "the lamp", "c": "rope here"})
        got = script.units(model, "the boat", 0.5)["held"]
        self.assertAlmostEqual(got, 0.5 * idf(3, 2) + idf(3, 1))


class HeldZero(unittest.TestCase):
    def test_counted_questions_whose_held_is_zero(self):
        """`zimbo` stands in one file's name and in no text: `held` is 0, and the file is found by its name."""
        with tempfile.TemporaryDirectory() as folder:
            for name, text in (("zimbo", "lamp"), ("other", "rope"), ("third", "gate")):
                (Path(folder) / f"{name}.md").write_text(text + "\n")
            part = words.Part("writer-a", Path(folder))
            found, lost = ([{"path": "zimbo.md", "start_line": 1, "end_line": 1}],
                           [{"path": "other.md", "start_line": 1, "end_line": 1}])
            part.questions = [words.Question("writer-a", ident, "about", None, None, text, half, answers)
                              for ident, text, half, answers in (
                                  ("a", "zimbo", "tuning", found), ("b", "zimbo", "judging", found),
                                  ("c", "zimbo", "judging", found),
                                  ("d", "zimbo", "judging", lost),      # not in the list: not counted
                                  ("e", "rope", "judging", lost))]      # held above 0
            depth = script.depths_of([part], True)["writer-a"]
        self.assertEqual((script.held_zero(depth, "A"), script.held_zero(depth, "B")), (1, 2))


class Choice(unittest.TestCase):
    def rows(self, **over):
        row = {"questions": 10, "harmed": 0, "F": 0.5, "precision": 0.5, "recall": 1.0, "kept": 1.0, "bytes": 1,
               "harm": 0.0}
        return {**row, **over}

    def test_a_mean_is_the_mean_of_the_parts_means_and_counts_add(self):
        got = script.combined([self.rows(questions=2, F=1.0, harmed=1), self.rows(questions=8, F=0.0, harmed=2)])
        self.assertEqual((got["F"], got["harmed"], got["questions"]), (0.5, 3, 10))
        self.assertEqual(script.combined([self.rows(questions=0, F=None), self.rows(F=0.25)])["F"], 0.25)

    def test_short(self):
        rows = [self.rows(harmed=2, kept=0.5), self.rows(harmed=1, kept=3.0), self.rows(kept=2.0),
                self.rows(kept=2.0)]
        self.assertEqual(script.pick("short", rows), 2)
        self.assertIsNone(script.pick("short", [self.rows(harmed=2)]))

    def test_the_aims_marks(self):
        def judged(harmed=0, kept=1.0, precision=0.6, recall=0.9, fixed_kept=2.0):
            return {"cut": {"questions": 100, "harmed": harmed, "kept": kept, "precision": precision,
                            "recall": recall, "F": 1},
                    "fixed": {"questions": 100, "harmed": 0, "kept": fixed_kept, "precision": 0.5, "recall": 1, "F": 1}}
        self.assertTrue(script.aim_mark("short", judged(harmed=12, kept=1.6)))
        self.assertFalse(script.aim_mark("short", judged(harmed=13)))
        self.assertFalse(script.aim_mark("short", judged(kept=1.61)))
        self.assertTrue(script.aim_mark("strict", judged(harmed=12, kept=2.0, precision=0.53)))
        self.assertFalse(script.aim_mark("strict", judged(kept=2.1)))           # the added mark for size
        self.assertFalse(script.aim_mark("strict", judged(precision=0.52)))
        self.assertTrue(script.aim_mark("broad", judged(harmed=3, kept=1.6, recall=0.85)))
        self.assertFalse(script.aim_mark("broad", judged(kept=1.7)))
        self.assertFalse(script.aim_mark("short", None))

    def test_the_sentence(self):
        for verdicts, said in ((["passed", "passed"], "the sentence stands"), (["passed", "open"], "open"),
                               (["passed", "refuted"], "the sentence falls"),
                               (["the idea ends", "open"], "the sentence falls"), (["open", "open"], "open")):
            self.assertEqual(script.sentence(verdicts), said, verdicts)


class Scratch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls.scratch.name).resolve()
        cls.set = made.write_set(cls.tmp / "set")
        cls.count = itertools.count()

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def out(self):
        return self.tmp / f"out-{next(self.count)}"

    def named(self):
        out = self.out()
        done = script.tune(self.set, out)
        return out / script.NAMED_FILE, done["named_sha256"]

    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = script.main([str(a) for a in argv])
        return code, out.getvalue(), err.getvalue()


class Runs(Scratch):
    def test_name_then_judge(self):
        tuned = self.out()
        code, said, err = self.call("--set", self.set, "--out", tuned)
        self.assertEqual(code, 0, err)
        named = json.loads((tuned / script.NAMED_FILE).read_text())
        self.assertEqual(named["checks"], {str(n): True for n in range(1, 6)})
        self.assertEqual((named["units_judged"], named["settings"]), (True, 403))
        self.assertEqual(named["missed_by_the_list"], {"writer-a": 0, "writer-b": 0})
        self.assertEqual(set(named["depths"]), {"whole", "first 10"})
        self.assertEqual(set(named["depths"]["whole"]), set(script.AIMS))
        self.assertEqual(named["depths"]["whole"]["balanced"]["fixed"]["letter"], "a")
        digest = (tuned / script.DIGEST_FILE).read_text().strip()
        out = self.out()
        argv = ["--set", self.set, "--out", out, "--judging-run", "--named", tuned / script.NAMED_FILE,
                "--named-sha256", digest, "--frozen-commit", COMMIT, "--lower-factor", 0.5]
        code, said, err = self.call(*argv)
        self.assertEqual(code, 0, err)
        self.assertTrue(said.startswith("Harm, on the ordinary judging questions."))
        record = json.loads((out / script.JUDGING_RECORD).read_text())
        self.assertEqual(set(record["parts"]), {"writer-a", "writer-b"})
        self.assertEqual(named["set"], words.digests_of(words.load_set(self.set)))
        self.assertEqual(record["set"], named["set"])
        self.assertEqual(named["held_zero"], {"writer-a": 0, "writer-b": 0})
        self.assertEqual(record["held_zero"], {"writer-a": 0, "writer-b": 0})
        self.assertIn(record["sentence"], ("the sentence stands", "the sentence falls", "open"))
        self.assertEqual(set(record["other_aims"]), {"broad", "strict", "short"})
        shown = json.loads((out / script.SHOWN_RECORD).read_text())
        self.assertEqual(shown["lower_weight_list"]["factor"], 0.5)
        self.assertEqual(len(shown["every_setting_on_judging"]), 403)
        self.assertEqual(set(shown["plain_lists"]), {"uncut", "first 5", "first 10"})
        self.assertEqual(shown["no_answer"]["writer-a"]["cut"]["nothing_there"]["no_answer"]["questions"], 7)
        texts = [said, (out / script.JUDGING_RECORD).read_text(), (out / script.SHOWN_RECORD).read_text(),
                 (tuned / script.NAMED_FILE).read_text()]
        for part in words.load_set(self.set, True):
            for q in part.questions:
                for text in texts:
                    self.assertNotIn(q.text, text)
                    self.assertNotIn(f'"{q.id}"', text)
        code, _said, err = self.call(*argv)             # the record is there
        self.assertEqual(code, 1)
        self.assertIn("already there", err)

    def test_the_judging_run_refuses(self):
        named, digest = self.named()
        good = ["--named", named, "--named-sha256", digest, "--frozen-commit", COMMIT]
        changed = self.tmp / "changed.json"
        changed.write_bytes(named.read_bytes().replace(b'"N":1', b'"N":7'))
        for argv in (["--judging-run"], ["--judging-run", *good[:4]], ["--judging-run", *good[2:]],
                     ["--judging-run", *good[:4], "--frozen-commit", "HEAD"],
                     ["--judging-run", *good[:3], "0" * 64, *good[4:]],
                     ["--judging-run", "--named", changed, *good[2:]],
                     ["--judging-run", *good, "--lower-factor", 0.95], good[:2], ["--lower-factor", 0.5]):
            out = self.out()
            code, said, _err = self.call("--set", self.set, "--out", out, *argv)
            self.assertEqual((code, said), (1, ""), argv)
            self.assertFalse(out.exists(), argv)

    def test_a_naming_that_differs_from_the_named_file_is_refused(self):
        named, _ = self.named()
        data = json.loads(named.read_text())
        data["depths"]["whole"]["balanced"]["fixed"]["values"]["N"] += 1
        other = self.tmp / "other-name.json"
        other.write_text(script.dumps(data))
        import hashlib
        with self.assertRaises(script.Refused) as caught:
            script.judge(self.set, self.out(), other, hashlib.sha256(other.read_bytes()).hexdigest(), COMMIT)
        self.assertIn("naming", str(caught.exception))

    def test_the_naming_reads_no_mark_of_a_judging_question(self):
        halves = {(p.name, q.id): q.half for p in words.load_set(self.set) for q in p.questions}

        def spoil(writer, data):
            for row in data["questions"]:
                if halves[writer, row["id"]] == "judging":
                    row["answers"] = "not to be read"
        spoilt = made.write_set(self.tmp / "spoilt", spoil)
        out, other = self.out(), self.out()
        spoilt_named, named = script.tune(spoilt, out)["named"], script.tune(self.set, other)["named"]
        self.assertNotEqual(spoilt_named.pop("set"), named.pop("set"))      # the file's digest, and no more
        self.assertEqual(script.dumps(spoilt_named), script.dumps(named))

    def test_rows_of_a_judging_question_hold_no_grade(self):
        part = words.load_set(self.set)[0]
        judging = [q for q in part.questions if q.half == "judging"]
        self.assertTrue(judging)
        for q in judging[:5]:
            rows, _unit, _order = script.rows_of(part, q)
            self.assertFalse([r for r in rows if "grade" in r])

    def test_two_runs_give_the_same_bytes(self):
        results = []
        for seed in ("1", "2"):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            tuned, out = self.out(), self.out()

            def run(*argv):
                done = subprocess.run([sys.executable, str(ROOT / "scripts/research/fresh_cuts.py"), "--set",
                                       str(self.set), *argv], capture_output=True, env=env)
                self.assertEqual(done.returncode, 0, done.stderr)
                return done.stdout
            first = run("--out", str(tuned))
            digest = (tuned / script.DIGEST_FILE).read_text().strip()
            second = run("--out", str(out), "--judging-run", "--named", str(tuned / script.NAMED_FILE),
                         "--named-sha256", digest, "--frozen-commit", COMMIT, "--lower-factor", "0.3")
            results.append((first, second, {p.name: p.read_bytes() for d in (tuned, out) for p in d.iterdir()}))
        self.assertEqual(results[0], results[1])


class PlantedFaults(Scratch):
    """Each check before anything counts passes on the right program and fails on a fault put in here."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.parts = words.load_set(cls.set)

    def checks(self):
        return script.checks_without_naming(self.parts)

    def refused(self):
        with self.assertRaises(script.Refused):
            script.name(self.parts)

    def test_the_right_program_passes(self):
        self.assertEqual(self.checks(), {str(n): True for n in range(1, 6)})

    def test_check_1_a_list_that_is_not_the_references(self):
        real = script.list_of

        def planted(model, text, factor=None):
            ranked = real(model, text, factor)
            ranked.scores = {at: s * (1 + 1e-9) for at, s in ranked.scores.items()}
            return ranked
        with mock.patch.object(script, "list_of", planted):
            self.assertFalse(self.checks()["1"])
            self.refused()

    def test_check_2_a_cut_that_parts_a_tie(self):
        self.assertTrue(script.check_cuts())
        with mock.patch.object(list_cut, "keep_ties", lambda scores, k: k):
            self.assertFalse(script.check_cuts())
            self.assertFalse(self.checks()["2"])
            self.refused()

    def test_check_2_a_table_short_of_a_setting_or_a_wrong_cut(self):
        short = (list_cut.CUTS[0]._replace(settings=list_cut.CUTS[0].settings[1:]), *list_cut.CUTS[1:])
        with mock.patch.object(list_cut, "CUTS", short):
            self.assertFalse(script.check_cuts())
        wrong = tuple(c._replace(function=lambda seen, p: len(seen.scores)) if c.letter == "b" else c
                      for c in list_cut.CUTS)
        with mock.patch.object(list_cut, "CUTS", wrong):
            self.assertFalse(script.check_cuts())

    def test_check_3_a_unit_that_is_off(self):
        real = script.units

        def planted(model, text, factor=None):
            return {k: v * 1.01 for k, v in real(model, text, factor).items()}
        with mock.patch.object(script, "units", planted):
            got = self.checks()
        self.assertEqual((got["3"], got["4"]), (False, True))

    def test_check_4_a_unit_too_small_on_the_set_leaves_out_e_and_eb(self):
        real = script.units

        def planted(model, text, factor=None):
            unit = real(model, text, factor)
            return unit if model.n < 20 else {k: v * 0.1 for k, v in unit.items()}
        with mock.patch.object(script, "units", planted):
            got = self.checks()
            self.assertEqual((got["3"], got["4"]), (True, False))
            record, depths, _choices = script.name(self.parts)
        self.assertFalse(record["units_judged"])
        self.assertEqual(record["settings"], 403 - 60 - 180)
        letters = {x.cut.letter for x in depths["whole"]["writer-a"].settings}
        self.assertEqual(letters, {"a", "b", "c", "d", "f"})
        for aim in script.AIMS:
            self.assertNotIn("e", record["depths"]["whole"][aim]["by_letter"])

    def test_check_5_two_runs_that_differ(self):
        counter = itertools.count()
        real = script.list_of

        def planted(model, text, factor=None):
            ranked = real(model, text, factor)
            if next(counter) % 11 == 0:
                ranked.scores = {at: s + 0.001 for at, s in ranked.scores.items()}
            return ranked
        with mock.patch.object(script, "list_of", planted):
            self.assertFalse(self.checks()["5"])
            self.refused()


class Engine(Scratch):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest("SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
        super().setUpClass()
        cls.binary = build_searchd(cls.tmp)

    def test_the_engines_lists_are_counted_beside_the_checks(self):
        out = self.out()
        done = script.tune(self.set, out, self.binary)
        tuning = sum(q.half == "tuning" for p in words.load_set(self.set) for q in p.questions)
        self.assertEqual(done["engine"]["asked"], tuning)
        self.assertEqual(done["engine"]["refused"], 0)
        self.assertLessEqual(done["engine"]["differs"], tuning)
        self.assertEqual(json.loads((out / script.ENGINE_RECORD).read_text()), done["engine"])
        other = self.out()
        self.assertEqual(script.tune(self.set, other)["engine"], {"asked": "the engine was not asked (no --searchd)"})
        self.assertEqual((out / script.NAMED_FILE).read_bytes(), (other / script.NAMED_FILE).read_bytes())


if __name__ == "__main__":
    unittest.main()
