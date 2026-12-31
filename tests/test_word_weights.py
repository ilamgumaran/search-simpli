"""S8-T51: `scripts/research/word_weights.py` (HYP-9) on invented texts and an invented set.

The list and its digest; the lower weight by hand and at the ends 0 and 1; protected words; the split; the
measures, the choice of the factor and the marks; the two runs, their refusals and their bytes; and for each
of the page's checks before anything counts, a planted fault that makes it fail."""

import contextlib
import hashlib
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
import research_invented_set as made  # noqa: E402
import small_layer  # noqa: E402
import word_weights as script  # noqa: E402
from search_platform import core  # noqa: E402

COMMIT = "0123456789abcdef0123456789abcdef01234567"


def model_of(texts: dict):
    chunks = []
    for path, text in texts.items():
        tokens = core.tokenize(text)
        terms = {}
        for t in tokens:
            terms[t] = terms.get(t, 0) + 1
        chunks.append({"id": path, "path": path, "start_line": 1, "end_line": 1, "text": text, "terms": terms,
                       "length": len(tokens), "required_labels": []})
    return small_layer.Model(chunks)


def pairs_of(model, ranked):
    return script.as_pairs(model, ranked)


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

    def chosen(self):
        return script.tune(self.set, self.out())["chosen"]

    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = script.main([str(a) for a in argv])
        return code, out.getvalue(), err.getvalue()


class TheList(unittest.TestCase):
    def test_74_words_and_the_digest(self):
        script.check_list()
        self.assertEqual(len(script.LISTED), 74)
        self.assertEqual(sorted(script.LISTED, key=str.encode), script.LISTED_TEXT.split())
        self.assertEqual(script.ALL_80 - script.LISTED, {"no", "not", "before", "after", "all", "any"})
        self.assertFalse(script.LISTED - script.ALL_80)

    def test_a_changed_list_is_refused(self):
        with mock.patch.object(script, "LISTED", script.LISTED - {"the"}):
            self.assertRaises(script.Refused, script.check_list)
        with mock.patch.object(script, "LISTED", (script.LISTED - {"the"}) | {"not"}):
            self.assertRaises(script.Refused, script.check_list)


class LowerWeight(unittest.TestCase):
    TEXTS = {"a.md": "the tide turns at the wall", "b.md": "from the harbour to the hill",
             "c.md": "tide tables and lamps", "the-lamp.md": "a lamp for the boat",
             "route-b-can.md": "kept by the gate", "d.md": "nothing much here"}

    @classmethod
    def setUpClass(cls):
        cls.model = model_of(cls.TEXTS)

    def test_one_is_today_and_zero_is_the_drop(self):
        for text in ("when does the tide turn at the wall", "the lamp of the boat", "tide tables",
                     "where is the route b can", "zzz", "what is it", "from the harbour"):
            today = self.model.today(text)
            self.assertEqual(pairs_of(self.model, script.weighed(self.model, text, 1.0)), pairs_of(self.model, today),
                             text)
            self.assertEqual(pairs_of(self.model, script.weighed(self.model, text, 0.0)),
                             pairs_of(self.model, script.drop_list(self.model, text)), text)

    def test_no_listed_word_and_listed_words_only(self):
        for text in ("tide tables", "lamp boat", "what is it", "the and of"):
            for f in script.FACTORS:
                self.assertEqual(pairs_of(self.model, script.weighed(self.model, text, f)),
                                 pairs_of(self.model, self.model.today(text)), (text, f))

    def test_the_sum_by_hand(self):
        model = model_of({"x.md": "the tide", "y.md": "the wall", "z.md": "lamp post"})
        today = dict(pairs_of(model, model.today("the tide")))
        lower = dict(pairs_of(model, script.weighed(model, "the tide", 0.5)))
        def part(df):
            return math.log(1 + (3 - df + 0.5) / (df + 0.5))        # one word of two: the length is the average
        self.assertAlmostEqual(today["x.md"], part(2) + part(1))
        self.assertAlmostEqual(lower["x.md"], 0.5 * part(2) + part(1))
        self.assertAlmostEqual(lower["y.md"], 0.5 * part(2))

    def test_the_name_and_its_coverage_by_hand(self):
        model = model_of({"the-lamp.md": "post", "other.md": "wall", "more.md": "gate"})
        f, idf = 0.5, math.log(1 + (3 - 1 + 0.5) / 1.5)
        average = sum(model.title_length.values()) / 3
        def part(length):
            den = 1 + 1.2 * (0.25 + 0.75 * length / average)
            return idf * (2.2 / den)
        words = ["boat", "lamp", "the"]
        g = {"boat": 1.0, "lamp": 1.0, "the": f}
        got = script.name_scores(model, words, {}, g)["the-lamp.md"]
        self.assertAlmostEqual(got, 2.5 * ((f * part(2) + part(2)) * ((f + 1) / (f + 2))))
        today = script.name_scores(model, words, {}, dict.fromkeys(words, 1.0))
        self.assertEqual(today, model.title_scores(words, {}))

    def test_one_part_alone(self):
        text = "the lamp"
        both = dict(pairs_of(self.model, script.weighed(self.model, text, 0.5)))
        today = dict(pairs_of(self.model, self.model.today(text)))
        only_text = dict(pairs_of(self.model, script.weighed(self.model, text, 0.5, on=("text",))))
        only_name = dict(pairs_of(self.model, script.weighed(self.model, text, 0.5, on=("name",))))
        self.assertNotEqual(only_text["the-lamp.md"], both["the-lamp.md"])
        self.assertNotEqual(only_name["the-lamp.md"], both["the-lamp.md"])
        self.assertLess(both["the-lamp.md"], today["the-lamp.md"])
        self.assertEqual(only_name["a.md"], today["a.md"])         # no name of it holds a word
        self.assertEqual(only_text["a.md"], both["a.md"])

    def test_protected_words_keep_their_weight(self):
        # a file named with a listed word, and a code that holds one
        for text, word in (("the lamp", "the"), ("where is the route b can", "can")):
            plain = dict(pairs_of(self.model, script.weighed(self.model, text, 0.2)))
            kept = dict(pairs_of(self.model, script.weighed(self.model, text, 0.2, protected=[word])))
            target = "the-lamp.md" if word == "the" else "route-b-can.md"
            self.assertGreater(kept[target], plain[target], text)
            all_kept = script.weighed(self.model, text, 0.2, protected=core.tokenize(text))
            self.assertEqual(pairs_of(self.model, all_kept), pairs_of(self.model, self.model.today(text)))
        only = script.weighed(self.model, "the", 0.2, protected=["the"])
        self.assertEqual(pairs_of(self.model, only), pairs_of(self.model, self.model.today("the")))


class TheSplit(unittest.TestCase):
    def test_by_the_digest_three_in_ten(self):
        import hashlib
        units = [f"same-words-{n:02d}" for n in range(1, 61)]
        halves = script.split_units("writer-a", units)
        order = sorted(units, key=lambda u: hashlib.sha256(("writer-a\t" + u).encode()).hexdigest())
        self.assertEqual([halves[u] for u in order], ["tuning"] * 18 + ["judging"] * 42)
        for size, tune in ((40, 12), (30, 9), (20, 6), (10, 3), (4, 1), (3, 0)):
            got = script.split_units("writer-b", [f"u{n}" for n in range(size)])
            self.assertEqual(sum(h == "tuning" for h in got.values()), tune, size)

    def test_units(self):
        self.assertEqual(script.unit_of({"kind": "pair", "pair": "pair-01", "opposition": "time", "id": "pair-01-2"}),
                         (("pair", "time"), "pair-01"))
        self.assertEqual(script.unit_of({"kind": "one-sided", "pair": "one-sided-01", "opposition": "time",
                                         "id": "x"}), (("one-sided",), "one-sided-01"))
        self.assertEqual(script.unit_of({"kind": "about", "id": "about-03"}), (("about",), "about-03"))


class Measures(unittest.TestCase):
    def test_right_first(self):
        own, other = {1}, {2}
        for order, said in (([1, 2], "right"), ([2, 1], "wrong"), ([3, 1], "right"), ([3, 2], "wrong"),
                            ([3, 4], "neither"), ([], "neither"), (list(range(3, 13)) + [1], "neither"),
                            (list(range(3, 12)) + [1], "right")):
            self.assertEqual(script.pair_outcome(order, own, other), said, order)

    def test_turned(self):
        today = ["right", "right", "right", "wrong", "neither"]
        arm = ["right", "wrong", "neither", "right", "wrong"]
        self.assertEqual(script.turned(today, arm), {"turned_wrong": 2, "turned_right": 1, "net_loss": 1})

    def test_interval_seed_and_place(self):
        import random
        uneven = random.Random("uneven")
        differences = {name: [uneven.uniform(-0.4, 0.5) for _ in range(size)]
                       for name, size in (("writer-a", 40), ("writer-b", 43))}
        got = script.interval(differences)
        r, drawn = random.Random(9), []
        for _ in range(10000):
            drawn.append(sum(math.fsum(r.choices(differences[n], k=len(differences[n]))) / len(differences[n])
                             for n in ("writer-a", "writer-b")) / 2)
        drawn.sort()
        self.assertEqual((got["low"], got["high"]), (drawn[249], drawn[-250]))
        self.assertNotIn(drawn[249], (drawn[248], drawn[250]))      # so that a place off by one shows
        self.assertNotIn(drawn[-250], (drawn[-249], drawn[-251]))
        self.assertAlmostEqual(got["mean"], sum(math.fsum(v) / len(v) for v in differences.values()) / 2)

    def test_the_choice(self):
        def row(f, gain, net):
            return {"factor": f, "gain": gain, "net_loss": net}
        self.assertEqual(script.choose([row(0.1, 0.5, 1), row(0.2, 0.1, 0), row(0.3, 0.05, -2)])["factor"], 0.2)
        self.assertEqual(script.choose([row(0.1, 0.5, 3), row(0.2, 0.1, 2), row(0.3, 0.2, 2)])["factor"], 0.3)
        self.assertEqual(script.choose([row(0.1, 0.2, 0), row(0.2, 0.2 + 1e-12, 0), row(0.3, 0.1, 0)])["factor"], 0.2)
        self.assertEqual(script.choose([row(0.1, 0.2 + 1e-12, 0), row(0.2, 0.2, 0)])["factor"], 0.2)

    def test_marks(self):
        def judged(mean=0.02, low=0.001, high=0.04, by_set=(0.02, 0.02), net=0, falls=1, rises=2, lost=2, n=280):
            gain = {"mean": mean, "low": low, "high": high, "by_set": {"writer-a": by_set[0], "writer-b": by_set[1]}}
            return script.marks(gain, {"net_loss": net}, {"falls": falls, "rises": rises, "lost": lost, "questions": n})
        self.assertEqual(judged()["verdict"], "passed")
        self.assertEqual(judged(mean=0.01)["verdict"], "passed")
        self.assertEqual(judged(by_set=(0.045, -0.005))["verdict"], "passed")
        for change in ({"mean": 0.0099}, {"low": 0.0}, {"by_set": (0.05, -0.0051)}, {"net": 1}, {"falls": 2},
                       {"lost": 3}):
            self.assertEqual(judged(**change)["verdict"], "open", change)
        for change in ({"mean": 0.0049}, {"high": 0.0099, "mean": 0.006}, {"net": 6}, {"lost": 9}):
            self.assertEqual(judged(**change)["verdict"], "refuted", change)
        self.assertEqual(judged(net=5)["verdict"], "open")
        self.assertEqual(judged(lost=8)["verdict"], "open")


class TheSet(Scratch):
    def test_marks_of_judging_questions_are_not_read(self):
        parts = script.load_set(self.set)
        for part in parts:
            judging = [q for q in part.questions if q.half == "judging"]
            self.assertTrue(judging)
            self.assertTrue(all(q.answers is None for q in judging))
        self.assertTrue(all(q.answers is not None for p in script.load_set(self.set, True) for q in p.questions))

    def test_a_tuning_run_does_not_look_at_them(self):
        halves = {(p.name, q.id): q.half for p in script.load_set(self.set) for q in p.questions}

        def spoil(writer, data):
            for row in data["questions"]:
                if halves[writer, row["id"]] == "judging":
                    row["answers"] = "not to be read"
        spoilt = made.write_set(self.tmp / "spoilt", spoil)
        spoilt_record, record = script.tune(spoilt, self.out()), script.tune(self.set, self.out())
        self.assertNotEqual(spoilt_record.pop("set"), record.pop("set"))       # the file's digest, and no more
        self.assertEqual(script.dumps(spoilt_record), script.dumps(record))
        self.assertRaises(script.Refused, script.load_set, spoilt, True)

    def test_a_pair_is_in_one_half(self):
        for part in script.load_set(self.set):
            halves = {}
            for q in part.questions:
                if q.pair:
                    halves.setdefault(q.pair, set()).add(q.half)
            self.assertTrue(all(len(h) == 1 for h in halves.values()))

    def test_a_malformed_set_is_refused_without_an_id(self):
        def spoil(writer, data):
            data["questions"].append(dict(data["questions"][0]))
        spoilt = made.write_set(self.tmp / "double", spoil)
        with self.assertRaises(script.Refused) as caught:
            script.load_set(spoilt)
        self.assertNotIn("same-words", str(caught.exception))


class TheFreezeCheck(Scratch):
    def faults(self, name, change=None, touch=None):
        root = made.write_set(self.tmp / name, change)
        if touch:
            touch(root)
        code, said, err = self.call("--set", root, "--check-set")
        got = json.loads(said)
        self.assertEqual((set(got), err), ({"passed", "faults"}, ""))
        self.assertEqual(set(got["faults"]), set(script.FAULTS))
        self.assertEqual(code, 0 if got["passed"] else 1)
        self.assertEqual(got["passed"], not any(got["faults"].values()))
        return {k: v for k, v in got["faults"].items() if v}

    def test_a_sound_set_passes_and_nothing_is_written(self):
        before = sorted(p.name for p in self.tmp.rglob("*"))
        code, said, _err = self.call("--set", self.set, "--check-set")
        self.assertEqual((code, json.loads(said)["passed"]), (0, True))
        self.assertEqual(sorted(p.name for p in self.tmp.rglob("*")), before)

    def test_each_sort_of_fault(self):
        def row(data, ident):
            return next(r for r in data["questions"] if r["id"] == ident)

        def planted(edit):
            return lambda writer, data: edit(data) if writer == "writer-b" else None

        files = made.library("writer-b")[0]

        def one_line_past(d):
            place = row(d, "about-04")["answers"][0]
            place.update(end_line=len(files[place["path"]].splitlines()) + 1)

        def no_answer_in_two_one_sided_pairs(d):
            for ident in ("one-sided-01-1", "one-sided-02-1"):
                row(d, ident).update(answers=[])

        cases = [
            ("answers_not_of_form", 1, lambda d: row(d, "about-01").update(answers="no list")),
            ("answer_missing", 1, lambda d: row(d, "about-02").update(answers=[])),
            ("pair_answer_count", 1, lambda d: row(d, "one-sided-01-2").update(
                answers=row(d, "pair-02-1")["answers"])),
            ("pair_answer_count", 2, no_answer_in_two_one_sided_pairs),
            ("mark_file_not_there", 1, lambda d: row(d, "about-03")["answers"][0].update(path="harbour/none.md")),
            ("mark_beyond_the_file", 1, lambda d: row(d, "about-04")["answers"][0].update(end_line=99)),
            ("mark_beyond_the_file", 1, one_line_past),
            ("pair_answers_share_a_passage", 1, lambda d: row(d, "pair-03-2").update(
                answers=row(d, "pair-03-1")["answers"])),
            ("pair_answers_share_a_passage", 1, lambda d: row(d, "pair-04-2").update(      # one passage of two
                answers=row(d, "pair-04-2")["answers"] + row(d, "pair-04-1")["answers"])),
        ]
        for number, (sort, count, edit) in enumerate(cases):
            self.assertEqual(self.faults(f"fault-{number}", planted(edit)), {sort: count}, (number, sort))

    def test_a_mark_in_no_passage(self):
        def touch(root):
            (root / "writer-a" / "files" / "harbour" / "blank.md").write_text("\n\n\n\n")     # a file without a passage

        def change(writer, data):
            if writer == "writer-a":
                next(r for r in data["questions"] if r["id"] == "about-05")["answers"] = [
                    made.place("harbour/blank.md", 2)]
        self.assertEqual(self.faults("blank", change, touch), {"mark_in_no_passage": 1})

    def test_a_mark_in_a_file_that_is_not_utf_8(self):
        def touch(root):
            (root / "writer-a" / "files" / "harbour" / "latin.md").write_bytes(b"caf\xe9 by the quay\n")

        def change(writer, data):
            if writer == "writer-a":
                next(r for r in data["questions"] if r["id"] == "about-05")["answers"] = [
                    made.place("harbour/latin.md", 1)]
        self.assertEqual(self.faults("latin", change, touch), {"mark_in_no_passage": 1})

    def test_it_takes_the_set_alone(self):
        for argv in (["--out", self.out()], ["--judging-run"], ["--factor", 0.5], ["--frozen-commit", COMMIT]):
            code, said, _err = self.call("--set", self.set, "--check-set", *argv)
            self.assertEqual((code, said), (1, ""), argv)


class TheSetsDigests(Scratch):
    def by_hand(self, root):
        lines = []
        for writer in ("writer-a", "writer-b"):
            for path in sorted((root / writer / "files").rglob("*")):
                if path.is_file():
                    lines.append((f"{writer}/files/{path.relative_to(root / writer / 'files').as_posix()}",
                                  hashlib.sha256(path.read_bytes()).hexdigest()))
        listed = "".join(f"{d}  {n}\n" for n, d in sorted(lines))
        return {"questions_json_sha256": {w: hashlib.sha256((root / w / "questions.json").read_bytes()).hexdigest()
                                          for w in ("writer-a", "writer-b")},
                "files_list_sha256": hashlib.sha256(listed.encode()).hexdigest()}

    def test_in_the_tuning_and_judging_records(self):
        root = made.write_set(self.tmp / "digests")
        (root / "writer-a" / "files" / ".hidden").write_text("not counted\n")
        out = self.out()
        record = script.tune(root, out)
        expected = self.by_hand(root)
        listed = dict(expected)
        (root / "writer-a" / "files" / ".hidden").write_text("still not\n")
        self.assertEqual(script.digests_of(script.load_set(root)), record["set"])
        judged = script.judge(root, out, record["chosen"], COMMIT, draws=100, say=lambda *a, **k: None)
        self.assertEqual(judged["set"], record["set"])
        self.assertEqual(record["set"]["questions_json_sha256"], listed["questions_json_sha256"])
        (root / "writer-a" / "files" / ".hidden").unlink()
        self.assertEqual(record["set"], self.by_hand(root))
        self.assertEqual(json.loads((out / "hyp9-judging.json").read_text())["set"], record["set"])

    def test_a_changed_file_or_question_changes_its_digest(self):
        root = made.write_set(self.tmp / "changes")
        first = script.digests_of(script.load_set(root))
        path = sorted((root / "writer-b" / "files").rglob("*.md"))[0]
        path.write_bytes(path.read_bytes() + b"one more line\n")
        second = script.digests_of(script.load_set(root))
        self.assertNotEqual(first["files_list_sha256"], second["files_list_sha256"])
        self.assertEqual(first["questions_json_sha256"], second["questions_json_sha256"])
        questions = root / "writer-a" / "questions.json"
        questions.write_bytes(questions.read_bytes() + b"\n")
        third = script.digests_of(script.load_set(root))
        self.assertNotEqual(second["questions_json_sha256"]["writer-a"], third["questions_json_sha256"]["writer-a"])
        self.assertEqual(second["files_list_sha256"], third["files_list_sha256"])


class TheTunedSet(Scratch):
    def test_a_set_changed_between_the_runs_is_not_judged(self):
        for number, (changed, named) in enumerate((
                ("writer-b/files/harbour/more.md", "the list of files"),
                ("writer-a/questions.json", "questions.json of writer-a"))):
            root = made.write_set(self.tmp / f"between-{number}")
            (root / "writer-b" / "files" / "harbour" / "more.md").write_bytes(b"one more line\n")
            out = self.out()
            chosen = script.tune(root, out)["chosen"]
            path = root / changed
            path.write_bytes(path.read_bytes()[:-1] + b" ")            # one byte
            read = []
            real = script.load_set

            def spy(folder, judging_marks=False):
                read.append(judging_marks)
                return real(folder, judging_marks)

            with mock.patch.object(script, "load_set", spy):
                with self.assertRaisesRegex(script.Refused, f"SHA-256 differs for {named}\\.$"):
                    script.judge(root, out, chosen, COMMIT, draws=100, say=lambda *a, **k: None)
            self.assertEqual(read, [False])                             # no judging mark was read
            self.assertFalse((out / script.JUDGING_RECORD).exists())

    def test_no_tuning_record_no_judging(self):
        with self.assertRaisesRegex(script.Refused, "tuning record of this set is not in --out"):
            script.judge(self.set, self.out(), self.chosen(), COMMIT, say=lambda *a, **k: None)


class Harm(Scratch):
    def test_falls_rises_and_the_last_right_passage_lost(self):
        run = script.Run(script.load_set(self.set), "tuning")
        for name, questions in run.ordinary.items():
            for n, q in enumerate(questions):
                right = sorted(run.right[name, q.id])
                wrong = [at for at in range(40) if at not in run.right[name, q.id]]
                today, arm = right, right                               # unchanged
                if n == 0:
                    today, arm = right, wrong[:10]                      # loses every right one
                elif n == 1:
                    today, arm = wrong[:10], right                      # gains them
                elif n == 2:
                    today, arm = right, wrong[:10] + right              # out of the ten, still in the list
                run._lists[name, q.id, "today"], run._lists[name, q.id, "drop"] = today, arm
        total = sum(map(len, run.ordinary.values()))
        self.assertEqual(run.harm("today", "drop"), {"questions": total, "falls": 4, "rises": 2, "lost": 4})
        got = run.compare("today", "drop", draws=100)
        self.assertEqual(got["questions"], total)
        for name, questions in run.ordinary.items():                   # one lost, one gained, one out of the ten
            self.assertAlmostEqual(got["by_set"][name], -1 / len(questions))

    def test_a_fall_and_a_rise_are_more_than_a_twentieth(self):
        run = script.Run(script.load_set(self.set), "tuning")
        differences = {"writer-a": [-0.07, -0.05, -0.04, 0.04, 0.05, 0.07, -0.2], "writer-b": [0.0]}
        with mock.patch.object(run, "differences", lambda *a, **k: differences):
            got = run.harm("today", "today")
        self.assertEqual((got["questions"], got["falls"], got["rises"]), (8, 2, 1))


class Runs(Scratch):
    def secrets(self):
        out = []
        for part in script.load_set(self.set, True):
            for q in part.questions:
                out += [q.id if q.kind != "pair" else q.pair, q.text]
        return [s for s in out if s not in ("same-words",)]

    def test_tune_then_judge(self):
        tuned = self.out()
        code, said, err = self.call("--set", self.set, "--out", tuned)
        self.assertEqual(code, 0, err)
        record = json.loads(said)
        self.assertTrue(record["checks"]["passed"])
        self.assertEqual(len(record["factors"]), 9)
        self.assertEqual(json.loads((tuned / "hyp9-tuning.json").read_text()), record)
        factor = record["chosen"]
        out = tuned
        code, said, err = self.call("--set", self.set, "--out", out, "--judging-run", "--factor", factor,
                                    "--frozen-commit", COMMIT)
        self.assertEqual(code, 0, err)
        verdict = json.loads((out / "hyp9-judging.json").read_text())
        self.assertIn(verdict["verdict"], ("passed", "refuted", "open"))
        self.assertEqual(set(verdict["marks"]), {"gain", "pairs", "falls", "lost"})
        shown = json.loads((out / "hyp9-shown.json").read_text())
        self.assertEqual(set(shown), {"drop_against_today", "lower_against_drop", "drop_80_against_today",
                                      "factor_on_text_only", "factor_on_name_only", "other_factors", "by_set",
                                      "by_kind", "by_opposition", "one_sided", "recall_in_ten", "words"})
        self.assertEqual(len(shown["other_factors"]), 8)
        for text in (said, (out / "hyp9-judging.json").read_text(), (out / "hyp9-shown.json").read_text(),
                     (tuned / "hyp9-tuning.json").read_text()):
            for q in (q for p in script.load_set(self.set, True) for q in p.questions):
                self.assertNotIn(q.text, text)
                self.assertNotIn(f'"{q.id}"', text)
        # the record is there: no second run
        code, _said, err = self.call("--set", self.set, "--out", out, "--judging-run", "--factor", factor,
                                     "--frozen-commit", COMMIT)
        self.assertEqual(code, 1)
        self.assertIn("already there", err)

    def test_the_judging_run_refuses(self):
        tuned = self.out()
        factor = script.tune(self.set, tuned)["chosen"]
        other = next(f for f in script.FACTORS if f != factor)
        for argv in (["--judging-run"], ["--judging-run", "--factor", factor],
                     ["--judging-run", "--frozen-commit", COMMIT],
                     ["--judging-run", "--factor", factor, "--frozen-commit", "main"],
                     ["--judging-run", "--factor", 0.95, "--frozen-commit", COMMIT],
                     ["--judging-run", "--factor", other, "--frozen-commit", COMMIT],
                     ["--factor", factor], ["--frozen-commit", COMMIT]):
            out = tuned if "--judging-run" in argv else self.out()
            code, said, err = self.call("--set", self.set, "--out", out, *argv)
            self.assertEqual((code, said), (1, ""), argv)
            self.assertNotIn("tuning record of this set is not", err, argv)
            self.assertFalse((out / script.JUDGING_RECORD).exists(), argv)

    def test_nothing_is_written_inside_the_set_or_the_repository(self):
        for out in (self.set / "out", ROOT / "research" / "out-never"):
            self.assertRaises(script.Refused, script.tune, self.set, out)
            self.assertFalse(out.exists())

    def test_two_runs_give_the_same_bytes(self):
        factor = self.chosen()
        results = []
        for seed in ("1", "2"):
            out, env = self.out(), dict(os.environ, PYTHONHASHSEED=seed)
            said = []
            for argv in ([], ["--judging-run", "--factor", str(factor), "--frozen-commit", COMMIT]):
                done = subprocess.run([sys.executable, str(ROOT / "scripts/research/word_weights.py"), "--set",
                                       str(self.set), "--out", str(out), *argv], capture_output=True, env=env)
                self.assertEqual(done.returncode, 0, done.stderr)
                said.append(done.stdout)
            results.append((said, {p.name: p.read_bytes() for p in sorted(out.iterdir())}))
        self.assertEqual(results[0], results[1])
        self.assertEqual(len(results[0][1]), 3)


class PlantedFaults(Scratch):
    """Each check before anything counts passes on the right program and fails on a fault put in here."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.parts = script.load_set(cls.set)

    def failed(self):
        got = script.check(self.parts)
        self.assertEqual(got["passed"], not any(got["failed"].values()))
        return got["failed"]

    def test_the_right_program_passes(self):
        self.assertEqual(self.failed(), {"1": 0, "2": 0, "3": 0, "4": 0})

    def test_check_1_a_today_that_is_not_the_references(self):
        def planted(model, text):
            ranked = model.today(text)
            ranked.scores = {at: s * (1 + 1e-9) for at, s in ranked.scores.items()}
            return ranked
        with mock.patch.object(script, "today_list", planted):
            self.assertGreater(self.failed()["1"], 0)

    def test_check_2_a_factor_of_1_that_changes_a_list(self):
        def planted(word, factor, listed, protected):
            return 0.999 if word in listed and factor == 1.0 else (factor if word in listed else 1.0)
        with mock.patch.object(script, "weight_of", planted):
            got = self.failed()
        self.assertGreater(got["2"], 0)
        self.assertEqual((got["1"], got["3"]), (0, 0))

    def test_check_3_a_weight_on_an_unlisted_word(self):
        def planted(word, factor, listed, protected):
            return factor
        with mock.patch.object(script, "weight_of", planted):
            self.assertGreater(self.failed()["3"], 0)

    def test_check_4_two_runs_that_differ(self):
        counter = itertools.count()
        real = script.arm_list

        def planted(model, text, arm):
            ranked = real(model, text, arm)
            if next(counter) % 13 == 0:
                ranked.order = ranked.order[::-1]
            return ranked
        with mock.patch.object(script, "arm_list", planted):
            self.assertGreater(self.failed()["4"], 0)

    def test_nothing_is_judged_when_a_check_fails(self):
        out = self.out()
        factor = script.tune(self.set, out)["chosen"]
        with mock.patch.object(script, "weight_of", lambda word, factor, listed, protected: factor):
            with self.assertRaisesRegex(script.Refused, "check before anything counts failed"):
                script.judge(self.set, out, factor, COMMIT)
            self.assertRaises(script.Refused, script.tune, self.set, self.out())
        self.assertFalse((out / script.JUDGING_RECORD).exists())


if __name__ == "__main__":
    unittest.main()
