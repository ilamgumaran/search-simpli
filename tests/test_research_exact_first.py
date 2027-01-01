"""S8-T74: `scripts/research/exact_first.py` (HYP-12) on invented passages.

What the page proves of its three rules, asked of random lists; its smallest
cases; each source by hand; the table's format; the fence; the whole command
twice on invented sets. Every word and id here is invented."""

import contextlib
import io
import json
import math
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for folder in ("scripts/research", "scripts", "src", "tests"):
    sys.path.insert(0, str(ROOT / folder))
import exact_first as script  # noqa: E402
from test_small_layer import PRODUCT_IDS, QUERY_IDS, chunk, invented_sets, invented_text  # noqa: E402

base = script.base


class Rules(unittest.TestCase):
    def cases(self, count=3000):
        for seed in range(count):
            r = random.Random(seed)
            size, more = r.randint(0, 14), r.randint(0, 14)
            ids = [f"i{r.randint(0, 9999):04d}-{n}" for n in range(size + more)]
            scores = {at: r.choice([8.0, 4.0, 2.0, 1.0, 0.5]) for at in range(size)}
            order = sorted(scores, key=lambda i: (-scores[i], ids[i]))
            extra = {at: r.choice([0.0, 0.5, 1.0, 2.0, 4.0]) for at in range(size + more) if r.random() < 0.6}
            k = r.randint(1, 10)
            yield r, script.Lists(order, scores, ids, extra), k, r.randint(1, k), r.choice([0.1, 0.5, 2.0])

    def by_hand(self, lists, k, w, ceiling):
        """The list by S', sorted whole."""
        every = set(lists.order) | set(lists.extra)
        def key(at):
            old = at in lists.pos
            return (ceiling and not old, -(lists.scores.get(at, 0.0) + w * lists.extra.get(at, 0.0)),
                    not old, lists.pos.get(at, 0), lists.ids[at])
        return sorted(every, key=key)[:k]

    def test_what_the_page_proves(self):
        shorter = 0
        for _r, lists, k, m, w in self.cases():
            e, page, new = len(lists.order), lists.order[:k], set(lists.new)
            shorter += e < k
            joined = lists.joined(k)
            self.assertEqual(joined[:e], page)
            self.assertEqual(len(joined), min(k, e + len(new)))
            if e >= k:
                self.assertEqual(joined, page)
            kept = lists.places_kept(k, m)
            self.assertEqual(kept[:min(e, k - m)], page[:k - m])
            self.assertEqual((len(kept), len(set(kept))), (len(joined), len(kept)))
            gone = set(page) - set(kept)
            self.assertLessEqual(len(gone), min(m, len(new)))
            self.assertLessEqual(gone, set(page[k - min(m, len(new)):]))
            self.assertEqual([at for at in kept if at in new], [at for at in lists.new if at in kept])
            if e >= k:
                self.assertEqual(len(gone), min(m, len(new)))
            if e < k - m:
                self.assertEqual(kept, joined)
            under = lists.widened(k, w, True)
            self.assertEqual(under, self.by_hand(lists, k, w, True))
            if e <= k:
                self.assertEqual(set(under), set(joined))
            else:
                self.assertFalse(set(under) & new)
            self.assertEqual(lists.widened(k, w, False), self.by_hand(lists, k, w, False))
        self.assertTrue(500 < shorter < 2500)

    def test_the_margin_without_a_ceiling(self):
        for _r, lists, _k, _m, w in self.cases(600):
            place = {at: n for n, at in enumerate(lists.widened(50, w, False))}
            for a in lists.order:
                for b in place:
                    if b != a and lists.scores[a] - lists.scores.get(b, 0.0) > w * lists.extra.get(b, 0.0):
                        self.assertLess(place[a], place[b])

    def test_the_smallest_cases(self):
        two = script.Lists([0, 1], {0: 2.0, 1: 1.0}, ["a", "b", "c"], {2: 1.0})
        self.assertEqual(two.places_kept(2, 1), [0, 2])
        inside = script.Lists([0, 1], {0: 1.0, 1: 0.9}, ["a", "b"], {1: 0.9})
        self.assertEqual(inside.widened(1, 0.5, True), [1])

    def test_an_exact_match_falls_under_an_alternate_at_every_weight(self):
        for w, others, words in ((0.5, 1, 20), (0.3, 3, 50), (0.1, 13, 400)):
            model = base.Model([chunk("a", "tarnik" + " velo" * (words - 1), "same.md"),
                                *[chunk(f"b{n:02d}", "rumba", "same.md") for n in range(others)]])
            asked = script.Asked(model, "tarnik")
            extra = script.extras_of(asked, {"tarnik": ["rumba"]})
            lists = script.Lists(asked.today.order, asked.today.scores, model.ids, extra)
            self.assertEqual(model.ids[asked.today.order[0]], "a")
            self.assertNotEqual(model.ids[lists.widened(1, w, False)[0]], "a", w)
            self.assertEqual(model.ids[lists.widened(1, w, True)[0]], "a")


class Sources(unittest.TestCase):
    def test_words_that_stand_together(self):
        texts = ["tarnik velo", "tarnik velo rumba", "velo tarnik keldo", "tarnik velo", "rumba", "keldo rumba",
                 "keldo", "drisk", "drisk keldo", "drisk rumba"]
        model = base.Model([chunk(f"p{n}", t) for n, t in enumerate(texts)])
        # nine different sets of words; `tarnik velo` stands twice and counts once
        found = script.together(model, ["tarnik", "drisk", "absent"])
        self.assertEqual([t for t, _s in found["tarnik"]], ["velo"])
        self.assertAlmostEqual(found["tarnik"][0][1], math.log(3 * 9 / 9) / math.log(9 / 3), 6)
        self.assertEqual(found["drisk"], [])
        self.assertNotIn("absent", found)

    def test_words_that_keep_like_company(self):
        fill = ["prind", "glont", "sweb", "harn", "lomp", "crad"]
        texts = [f"rumba tarnik keldo {fill[n]}" for n in range(4)] + [f"rumba velo keldo {fill[n]}" for n in range(4)]
        texts += [f"{fill[n]} {fill[(n + 2) % 6]} drisk{chr(97 + n)}" for n in range(6)]
        model = base.Model([chunk(f"p{n}", t) for n, t in enumerate(texts)])
        found = script.company(model, ["tarnik"])
        self.assertEqual(found["tarnik"][0][0], "velo")
        self.assertGreater(found["tarnik"][0][1], 0.5)
        self.assertNotIn("velo", [t for t, _s in script.together(model, ["tarnik"]).get("tarnik", [])])

    def test_forms_and_near_spellings(self):
        cut = base.letters
        self.assertAlmostEqual(script.likeness(cut("velo"), cut("velos")), 0.8)
        self.assertAlmostEqual(script.likeness(cut("tarnikel"), cut("tarnikous")), 6 / 9)
        self.assertAlmostEqual(script.likeness(cut("tarnik"), cut("tarmik")), 5 / 6)
        self.assertAlmostEqual(script.likeness(cut("tarnikos"), cut("tarmikas")), 6 / 8)    # two from eight letters
        self.assertEqual(script.likeness(cut("tarnik"), cut("tormik")), 0.0)                # two in six
        self.assertEqual(script.likeness(cut("vel"), cut("val")), 0.0)                      # under four
        self.assertEqual(script.likeness(cut("velo"), cut("relo")), 0.0)                    # another first letter
        r = random.Random(3)
        for _ in range(300):
            a, b = (["".join(r.choice("ab") for _ in range(r.randint(1, 7)))][0] for _ in "ab")
            full = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
            for i in range(len(a) + 1):
                for j in range(len(b) + 1):
                    full[i][j] = (i + j if not i or not j else
                                  min(full[i - 1][j] + 1, full[i][j - 1] + 1, full[i - 1][j - 1] + (a[i - 1] != b[j - 1])))
            self.assertEqual(script.wrong_letters(list(a), list(b), 2), min(3, full[-1][-1]))

    def model(self):
        return base.Model([chunk("p0", "tarnik velo"), chunk("p1", "rumba"), chunk("p2", "keldo keldo velo"),
                           chunk("p3", "charger 24"), chunk("p4", "charger 12"), chunk("p5", "adapter 12"),
                           chunk("p6", "adapter 24"), *[chunk(f"q{n}", f"prind{chr(97 + n)}") for n in range(8)]])

    def test_an_alternate_answers_only_for_a_word_that_is_lacking_and_the_best_only(self):
        model = self.model()
        asked = script.Asked(model, "tarnik")
        extra = script.extras_of(asked, {"tarnik": ["velo", "keldo", "rumba"]})
        weight = base.idf(model.n, 1)
        self.assertEqual({model.ids[at] for at in extra}, {"p1", "p2"})
        self.assertAlmostEqual(extra[2], weight * max(asked.part("velo")[2], asked.part("keldo")[2]))
        self.assertLess(max(p for t in ("velo", "keldo", "rumba") for p in asked.part(t).values()), 2.2)

    def test_a_digit_is_never_replaced(self):
        model = self.model()
        asked = script.Asked(model, "charger 12")
        table = {"charger": [("adapter", 0.9)], "12": [("24", 0.9)]}
        alternates = script.alternates_of(asked, table, 5)
        self.assertEqual(alternates, {"charger": ["adapter"]})
        self.assertEqual({model.ids[at] for at in script.extras_of(asked, alternates)}, {"p5"})

    def test_the_question_s_own_words_leave_before_the_most_are_taken(self):
        model = self.model()
        asked = script.Asked(model, "tarnik velo")
        table = {"tarnik": [("velo", 0.9), ("keldo", 0.5), ("rumba", 0.5), ("absent", 0.8)]}
        self.assertEqual(script.alternates_of(asked, table, 1), {"tarnik": ["keldo"]})

    def test_feedback_words(self):
        model = self.model()
        extra, added = script.feedback_extras(script.Asked(model, "tarnik"), 1)
        self.assertEqual(added, ["velo"])
        self.assertEqual({model.ids[at] for at in extra}, {"p0", "p2"})     # it counts where the word is, too
        self.assertAlmostEqual(extra[2], base.idf(model.n, 2) * model.part("velo", {})[2])
        self.assertEqual(script.feedback_extras(script.Asked(model, "absent"), 3), ({}, []))


class Table(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.tsv"
            path.write_text(text, encoding="utf-8")
            return script.read_table(path)

    def test_a_table_comes_back_as_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.tsv"
            table = {"tarnik": [("velo", 0.5), ("rumba", 0.25)], "keldo": [("velo", 1.0)], "drisk": []}
            made = script.write_table(path, table)
            read, counts = script.read_table(path)
            self.assertEqual((made["words"], made["lines"]), (2, 3))
            self.assertEqual(read, {w: rows for w, rows in table.items() if rows})
            self.assertEqual((counts["lines"], counts["left_out"], counts["sha256"]), (3, 0, made["sha256"]))
            with self.assertRaises(FileExistsError):
                script.write_table(path, table)

    def test_what_is_left_out_and_what_is_refused(self):
        table, counts = self.read("tarnik\tvelo rumba\t0.5\ntarnik\tVelo\t0.5\ntarnik\tvelo\t0.5\n")
        self.assertEqual((table, counts["left_out"]), ({"tarnik": [("velo", 0.5)]}, 2))
        for bad in ("tarnik\tvelo\n", "tarnik\tvelo\t1.5\n", "tarnik\tvelo\tnan\n", "tarnik\tvelo\tx\n", "\tvelo\t1\n",
                    "tarnik\tvelo\t0.5\ntarnik\tvelo\t0.4\n", "tarnik\tvelo\t0.5\n\n"):
            with self.assertRaises(script.Refused, msg=repr(bad)) as refused:
                self.read(bad)
            self.assertNotIn("tarnik", str(refused.exception))


class ByHand(unittest.TestCase):
    """One question at a page of 50. E is 50 long: passage n holds the question's word
    once among n + 1 words, so the shortest stands first. Twelve new passages hold the
    alternate and stand in the same manner."""

    def setUp(self):
        self.model = base.Model(
            [chunk(f"p{n:02d}", "tarnik" + " velo" * n, "same.md") for n in range(50)]
            + [chunk(f"x{n:02d}", "rumba" + " velo" * n, "same.md") for n in range(12)])

    def look(self, right):
        ids = {ident: at for at, ident in enumerate(self.model.ids)}

        class Asks:
            text, q, worth, judged = "tarnik", "0", {ids[i]: 1 for i in right}, {ids[i] for i in right}
        record = script.look_question(self.model, Asks(), {"x": {"tarnik": [("rumba", 0.5)]}}, ["x"])
        return json.loads(json.dumps(record))

    def rows(self, record, k):
        """{(rule, its number): figures} at L = 1."""
        return {(s["rule"], s.get("m")): row for s, row in zip(script.settings(["x"], k), record["rows"][str(k)])
                if s["L"] == 1 and s["rule"] != "R3"}

    def test_a_page_of_50(self):
        # right: E's places 5, 20, 45 and 49, and the first and third of the new ones
        record = self.look(["p04", "p19", "p44", "p48", "x00", "x02"])
        self.assertEqual((record["length"], record["today"]["50"][0], record["today"]["10"][0]), (50, 4 / 6, 1 / 6))
        self.assertEqual(record["today"]["50"][2], 46)
        rows = self.rows(record, 50)            # recall, nDCG, entering, leaving, nobody judged
        self.assertEqual(rows["R1", None], [4 / 6, None, 0, 0, 46])
        self.assertEqual(rows["R2", 2], [4 / 6, None, 1, 1, 46])        # places 49 and 50 go; x00, x01 come
        self.assertEqual(rows["R2", 5], [5 / 6, None, 2, 1, 45])        # places 46 to 50 go; x00 to x04 come
        self.assertEqual(rows["R2", 10], [4 / 6, None, 2, 2, 46])       # place 45 goes too
        ten = self.rows(record, 10)
        self.assertEqual([ten["R2", 1][n] for n in (0, 2, 3)], [2 / 6, 1, 0])   # place 10, a wrong one, goes

    def test_a_question_with_50_is_not_short_at_50(self):
        record = self.look(["p04", "x00"])
        self.assertEqual(script.summed({"text": [record]}, lambda r: r["rows"]["50"][0], 50)["short"]["questions"], 0)
        record["length"] = 49
        self.assertEqual(script.summed({"text": [record]}, lambda r: r["rows"]["50"][0], 50)["short"]["questions"], 1)

    def test_a_right_passage_enters_only_by_an_alternate(self):
        # 1 and 2 come, both right, 2 without an extra; 8 and 9 go, 9 right
        self.assertEqual(script.figures([0, 1, 2], [0, 8, 9], {1: 0.5, 2: 0.0}, {1: 1, 2: 1, 9: 1}, {1, 2, 9}, 50),
                         [2 / 3, None, 1, 1, 1])


class FixedNumbers(unittest.TestCase):
    page = " ".join((ROOT / "docs/vision/research-track/hyp-12-alternates-below-exact.md")
                    .read_text(encoding="utf-8").split())

    def test_the_program_holds_what_the_page_fixes(self):
        for held, value, said in (
                (script.KS, (10, 50), "**Recall at 10 and at 50.**"),
                (script.AT_MOST, (1, 3, 5), "L = 1, 3, 5."),
                (script.PLACES, {10: (1, 2, 5), 50: (2, 5, 10)}, "m = 1, 2, 5 at k = 10 and m = 2, 5, 10 at k = 50"),
                (script.WEIGHTS, (0.1, 0.3, 0.5), "R3 with w = 0.1, 0.3, 0.5"),
                (script.TOGETHER_FLOOR, 3, "in the same passage as `q` at least 3 times"),
                (script.COMPANY_FLOOR, 0.2, "The cosine of the two lists; only from 0.2"),
                (script.COMPANY_WIDTH, 4, "The neighbours up to 4 places away"),
                (script.FEEDBACK_PASSAGES, 10, "The 10 first passages of E"),
                ((base.C_LEAST, base.C_SHARE_TENTHS), (3, 6), "at least 3 letters and at least 60 %"),
                ((base.DRAWS, base.SEED), (10000, 7), "10,000 draws of the questions with replacement within each set, seed 7"),
                (1 - 2 * base.INTERVAL_EDGE_PER_100000 / 100000, 0.9875, "**Interval:** 98.75 %")):
            self.assertEqual(held, value, said)
            self.assertIn(said, self.page)

    def test_the_interval_of_a_sum(self):
        r = random.Random(4)
        gains = [r.random() - 0.4 for _ in range(30)]
        records = {"text": [{"answered": True, "length": 60, "today": {"50": [0.0, 0.0, 0]}, "row": [g, None, 0, 0, 0]}
                            for g in gains]}
        found = script.summed(records, lambda r: r["row"], 50)["recall"]
        r = random.Random(7)
        drawn = sorted(math.fsum(r.choices(gains, k=30)) / 30 for _ in range(10000))
        self.assertEqual((found["low"], found["high"]), (drawn[62], drawn[9937]))      # the 63rd from each end

    def test_the_floors_of_a_and_b(self):
        others = [f"prind{chr(97 + n)}" for n in range(12)]
        twice = base.Model([chunk(f"p{n}", t) for n, t in enumerate(
            ["tarnik velo", "tarnik velo rumba", "tarnik rumba", "tarnik rumba keldo", *others])])
        self.assertEqual([t for t, _s in script.together(twice, ["tarnik"])["tarnik"]], ["rumba"])

    def test_feedback_weighs_as_much_as_the_question_and_reads_ten(self):
        model = base.Model([chunk("p0", "tarnik keldo velo rumba"),
                            *[chunk(f"q{n}", f"prind{chr(97 + n)}") for n in range(12)]])
        extra, added = script.feedback_extras(script.Asked(model, "tarnik keldo"), 1)
        self.assertEqual(added, ["rumba", "velo"])
        weight = base.idf(model.n, 1) * model.part("velo", {})[0]
        self.assertAlmostEqual(extra[0], 2 * weight)        # two words, half each, weigh as the question's two
        texts = [chunk(f"p{n:02d}", "tarnik" + " velo" * n + f" drisk{chr(97 + n)}", "same.md") for n in range(12)]
        _extra, added = script.feedback_extras(script.Asked(base.Model(texts), "tarnik"), 40)
        self.assertEqual({w for w in added if w.startswith("drisk")}, {f"drisk{chr(97 + n)}" for n in range(10)})


class Marks(unittest.TestCase):
    def row(self, **changes):
        row = {"recall": {"mean": 0.02, "low": 0.001, "by_set": {"text": 0.02, "tamil": 0.02}},
               "ndcg": {"mean": 0.0}, "enters": 10, "leaves": 5, "short": {"recall": 0.0, "enters": 0}}
        row.update(changes)
        return row

    def worth(self, row, rival=0.0, rule="R2", k=10):
        return script.marks({"rule": rule}, row, None if rival is None else {"recall": {"mean": rival}}, k)["worth"]

    def test_each_mark(self):
        low = {"mean": 0.02, "low": 0.0, "by_set": {"text": 0.02}}
        falls = {"mean": 0.02, "low": 0.001, "by_set": {"text": 0.05, "tamil": -0.006}}
        self.assertTrue(self.worth(self.row()))
        self.assertTrue(self.worth(self.row(), rival=None))
        self.assertFalse(self.worth(self.row(), rival=0.02))
        self.assertFalse(self.worth(self.row(recall=low)))
        self.assertFalse(self.worth(self.row(recall=falls)))
        self.assertFalse(self.worth(self.row(leaves=6)))
        self.assertFalse(self.worth(self.row(ndcg={"mean": -0.006})))
        self.assertTrue(self.worth(self.row(ndcg={"mean": -0.006}), k=50))
        short = self.row(recall=low, short={"recall": 0.05, "enters": 10})
        self.assertTrue(self.worth(short, rule="R1"))
        self.assertFalse(self.worth(short))


class Command(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls.scratch.name).resolve()
        cls.commerce, cls.tamil, cls.stock = invented_sets(cls.tmp)
        cls.judgments, load_text = invented_text(cls.tmp, cls.stock)
        data = json.loads(cls.judgments.read_text(encoding="utf-8"))
        kinds = {q["kind"] for q in data["questions"]}
        data["kinds"] = {k: {"questions": sum(q["kind"] == k for q in data["questions"])} for k in kinds}
        cls.judgments.write_text(json.dumps(data), encoding="utf-8")

        def load_kept(path):        # the invented text set, with the questions its file holds
            loaded = load_text(path)
            held = {q["id"] for q in json.loads(Path(path).read_text(encoding="utf-8"))["questions"]}
            loaded["sets"]["text-question"] = [q for q in loaded["sets"]["text-question"] if q["id"] in held]
            return loaded

        cls.patch = mock.patch.object(base.lists, "load_text", load_kept)
        cls.patch.start()
        cls.said, cls.statuses = "", []
        folders = {"commerce": ["--folder", cls.commerce], "tamil": ["--folder", cls.tamil],
                   "text": ["--judgments", cls.judgments]}
        for run in ("one", "two"):
            for name in script.SETS:
                own = ["--set", name, "--sieved", cls.tmp / run / name, "--work", cls.tmp / run / "work"]
                tables = ["--tables", cls.tmp / run / "tables"]
                cls.go("sieve", "--set", name, *folders[name], "--out", cls.tmp / run / name)
                cls.go("index", *own)
                cls.go("learn", *own, *tables)
                cls.go("look", *own, *tables, "--processes", 2 if run == "two" else 1,
                       "--out", cls.tmp / run / f"{name}.json")
            cls.go("sum", "--looks", *[cls.tmp / run / f"{n}.json" for n in script.SETS],
                   "--out", cls.tmp / run / "sum.json")

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        cls.scratch.cleanup()

    @classmethod
    def go(cls, *words):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            cls.statuses.append(script.main([str(w) for w in words]))
        cls.said += out.getvalue()
        return cls.statuses[-1], out.getvalue()

    def test_two_runs_are_one(self):
        self.assertEqual(set(self.statuses), {0}, self.said)
        for name in ("text.json", "commerce.json", "tamil.json", "sum.json", "tables/tamil-a.tsv", "tables/tamil-c.tsv"):
            one, two = ((self.tmp / run / name).read_bytes() for run in ("one", "two"))
            self.assertEqual(one, two, name)

    def test_the_copy_holds_the_choosing_part_only(self):
        for name in script.SETS:
            held = json.loads((self.tmp / "one" / f"{name}.json").read_text(encoding="utf-8"))["records"]
            self.assertTrue(held)
            self.assertEqual({base.half_of(name, r["q"]) for r in held}, {base.CHOOSING})
        others = [q for q in QUERY_IDS if not script.wanted("commerce", q)]
        copy = "".join((self.tmp / "one/commerce" / n).read_text(encoding="utf-8") for n in ("query.csv", "label.csv"))
        self.assertTrue(others)
        self.assertFalse([q for q in others if q in copy])
        self.assertTrue([q for q in QUERY_IDS if q in copy])
        copy = "".join(p.read_text(encoding="utf-8") for p in (self.tmp / "one/tamil").iterdir())
        for k in range(20):
            self.assertEqual(f'"zqx-ask-{k}"' in copy, script.wanted("tamil", f"zqx-ask-{k}"))

    def test_a_folder_that_was_not_sieved_is_refused(self):
        for name, folder in (("commerce", self.commerce), ("tamil", self.tamil)):
            before = len(self.statuses)
            status, said = self.go("index", "--set", name, "--sieved", folder, "--work", self.tmp / "refused")
            del self.statuses[before:]
            self.assertEqual(status, 1)
            self.assertIn("another part", said)
        self.assertFalse((self.tmp / "refused").exists())

    def test_a_copy_with_a_judgement_of_another_part_is_refused(self):
        other = next(q for q in QUERY_IDS if not script.wanted("commerce", q))
        ask = next(f"zqx-ask-{k}" for k in range(99) if not script.wanted("tamil", f"zqx-ask-{k}"))
        copies = {name: {p.name: p.read_text(encoding="utf-8") for p in (self.tmp / "one" / name).iterdir()}
                  for name in ("commerce", "tamil")}
        copies["commerce"]["label.csv"] += f"9999\t{other}\t{PRODUCT_IDS[0]}\tExact\r\n"
        grades = json.loads(copies["tamil"]["qrels-0.json"])
        grades["rows"].append({"row": {**grades["rows"][0]["row"], "query-id": ask}})
        copies["tamil"]["qrels-0.json"] = json.dumps(grades)
        for name, files in copies.items():
            folder = self.tmp / "judgement" / name
            folder.mkdir(parents=True)
            for file, text in files.items():
                (folder / file).write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(script.Refused, "a judgement of another part"):
                script.questions_of(name, folder)

    def test_a_record_of_another_part_is_not_summed(self):
        looks = [json.loads((self.tmp / "one" / f"{n}.json").read_text(encoding="utf-8")) for n in script.SETS]
        for one in looks:
            kept = one["records"][0]["q"]
            one["records"][0]["q"] = "f" + kept[1:]
            with self.assertRaisesRegex(script.Refused, "a record of another part|A look holds a record"):
                script.summarise(looks)
            one["records"][0]["q"] = kept

    def test_no_step_can_name_another_part(self):
        options = {o for sub in script.parser()._subparsers._group_actions[0].choices.values()
                   for action in sub._actions for o in action.option_strings}
        self.assertEqual(options, {"-h", "--help", "--set", "--folder", "--judgments", "--sieved", "--work", "--tables",
                                   "--sources", "--processes", "--looks", "--out"})

    def test_what_is_written_holds_figures_only(self):
        written = self.said + "".join((self.tmp / "one" / n).read_text(encoding="utf-8")
                                      for n in ("text.json", "commerce.json", "tamil.json", "sum.json"))
        for bad in (*self.stock, *PRODUCT_IDS, *QUERY_IDS, "zqx", str(self.tmp)):
            self.assertNotIn(bad, written)

    def test_the_room_is_what_no_source_can_pass(self):
        for name in script.SETS:
            status, said = self.go("room", "--set", name, "--sieved", self.tmp / "one" / name,
                                   "--work", self.tmp / "one/work")
            self.assertEqual(status, 0, said)
            found = json.loads(said.split(" ", 1)[1])
            look = json.loads((self.tmp / "one" / f"{name}.json").read_text(encoding="utf-8"))
            held = [r for r in look["records"] if r["answered"]]
            for k in script.KS:
                for n, setting in enumerate(script.settings(look["sources"], k)):
                    if setting["rule"] == "R1":
                        gain = sum(r["rows"][str(k)][n][0] - r["today"][str(k)][0] for r in held) / len(held)
                        self.assertLessEqual(gain, found["recall"][str(k)]["R1"][0] + 1e-9)
                self.assertEqual(found["recall"][str(k)]["R1"][2], 0)

    def test_room_by_hand(self):
        class Asks:
            text, worth = "tarnik", {0: 2, 1: 2, 2: 2}
            def mark(self, _rows):
                pass
        model = base.Model([chunk("p0", "tarnik"), chunk("p1", "velo"), chunk("p2", "rumba"), chunk("p3", "keldo")])
        found = script.room(model, [Asks()])
        self.assertEqual((found["right_passages"], found["not_in_E"], found["questions_with_one_not_in_E"]), (3, 2, 1))
        self.assertAlmostEqual(found["recall"]["10"]["R1"][0], 2 / 3)

    def test_the_sum_by_hand(self):
        value = json.loads((self.tmp / "one/sum.json").read_text(encoding="utf-8"))
        looks = {n: json.loads((self.tmp / "one" / f"{n}.json").read_text(encoding="utf-8")) for n in script.SETS}
        for k in ("10", "50"):
            self.assertEqual(len(value["every"][k]), 120)
            for n, row in enumerate(value["every"][k]):
                means = []
                for one in looks.values():
                    held = [r for r in one["records"] if r["answered"]]
                    means.append(sum(r["rows"][k][n][0] - r["today"][k][0] for r in held) / len(held))
                self.assertAlmostEqual(row["recall"]["mean"], sum(means) / 3, 9)
                if row["setting"]["rule"] == "R1":
                    self.assertEqual(row["leaves"], 0)
                    self.assertEqual(row["enters"], row["short"]["enters"])
        self.assertIn("today", value["checks"])


if __name__ == "__main__":
    unittest.main()
