"""S8-T36: `scripts/research/small_layer.py` (HYP-8) on invented passages.

The fence on random lists, lambda 0, the page's worked example, a hidden file, a
planted text, words with digits, A and D twice and in another order, RM3 by
hand, the scorer against the Python reference, the halves, and the refusals.
Every word and id here is invented, but for the words of the page's example."""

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
import small_layer as script  # noqa: E402
from search_platform import core  # noqa: E402

PRODUCT_COLUMNS = ["product_id", "product_name", "product_class", "category hierarchy",
                   "product_description", "product_features"]


def chunk(ident, text, path=None, line=1, labels=()):
    tokens = core.tokenize(text)
    terms = {}
    for t in tokens:
        terms[t] = terms.get(t, 0) + 1
    return {"id": ident, "path": path or f"{ident}.md", "start_line": line, "end_line": line, "text": text,
            "terms": terms, "length": len(tokens), "required_labels": list(labels)}


def ties(model, word, groups=None, us=(2,), measures=("share", "cosine"), own=None):
    words = [word] if groups is None else groups
    found = model.groups(words)
    return script.stand_ins(model, word, found, own or {word}, us, measures)


class Fence(unittest.TestCase):
    def case(self, seed):
        r = random.Random(seed)
        size = r.randint(0, 30)
        scores = {at: r.choice([8.0, 6.0, 4.0, 3.0, 2.0, 1.0]) for at in range(size)}
        ids = [f"i{r.randint(0, 999999):06d}-{n}" for n in range(size + 12)]
        order = sorted(scores, key=lambda i: (-scores[i], ids[i]))
        x = {at: r.choice([0.0, 0.5, 1.0, 2.0, 4.0, 8.0]) for at in range(size + 12) if r.random() < 0.6}
        inside = {at for at in range(size + 12) if r.random() < r.choice([0.0, 0.1, 0.4, 0.9])}
        return scores, ids, order, x, inside

    def test_no_passage_inside_moves_and_newcomers_come_last(self):
        for seed in range(3000):
            scores, ids, order, x, inside = self.case(seed)
            lam = [0.5, 0.25, 2.0][seed % 3]
            extra = {at: lam * v for at, v in x.items()}
            full = script.joined_full(order, scores, ids, extra, inside)
            for n, at in enumerate(order):
                if at in inside:
                    self.assertEqual(full[n], at, seed)
            posts = [n for n, at in enumerate(order) if at in inside]
            last = posts[-1] if posts else -1
            for n, at in enumerate(full):
                if at not in scores:
                    self.assertGreater(n, last, seed)
                    self.assertGreater(extra[at], 0.0, seed)
                    self.assertNotIn(at, inside, seed)
            # no passage passes a post
            for p in posts:
                self.assertEqual(set(full[:p]), set(order[:p]), seed)
            self.assertEqual(len(full), len(set(full)), seed)
            gaining = {a for a, v in extra.items() if v > 0 and a not in inside}
            self.assertEqual(set(full), set(order) | gaining, seed)

    def test_the_short_form_is_the_long_form_cut(self):
        for seed in range(3000):
            scores, ids, order, x, inside = self.case(seed)
            today = script.Today(None, order, scores, {}, {}, [])
            posts = sorted(today.pos[at] for at in inside if at in today.pos)
            for k in (1, 3, 10):
                fenced = script.Fenced(today, ids, x, inside, posts, k)
                for lam in (0.5, 2.0):
                    full = script.joined_full(order, scores, ids, {a: lam * v for a, v in x.items()}, inside)
                    self.assertEqual(fenced.top(lam), full[:k], (seed, k, lam))

    def test_lambda_zero_is_todays_list(self):
        for seed in range(300):
            scores, ids, order, x, inside = self.case(seed)
            today = script.Today(None, order, scores, {}, {}, [])
            posts = sorted(today.pos[at] for at in inside if at in today.pos)
            self.assertEqual(script.joined_full(order, scores, ids, {a: 0.0 * v for a, v in x.items()}, inside),
                             order)
            self.assertEqual(script.Fenced(today, ids, x, inside, posts).top(0.0), order[:10])


def page_example():
    """4,000 passages of six words. `car` in 9 and `insurance` in 30; of the 9,
    `wheels` in 6, `engine` in 4 and `today` in 3; of all, 40, 25 and 390."""
    words: dict[str, list[str]] = {}
    for k in range(9):
        words[f"car{k}"] = ["car"] + (["wheels"] if k < 6 else []) + (["engine"] if k < 4 else []) \
            + (["today"] if k < 3 else [])
    words["car7"].append("insurance")
    words["target"] = ["insurance", "wheels", "engine"]
    for k in range(28):
        words[f"ins{k:02d}"] = ["insurance"]
    for k in range(40 - 7):
        words[f"wheel{k:03d}"] = ["wheels"]
    for k in range(25 - 5):
        words[f"engine{k:03d}"] = ["engine"]
    for k in range(390 - 3):
        words[f"today{k:03d}"] = ["today"]
    for k in range(4000 - len(words)):
        words[f"other{k:04d}"] = []
    chunks = []
    for n, (name, held) in enumerate(words.items()):
        filler = [f"zq{n}y{i}" for i in range(6 - len(held))]
        chunks.append(chunk(name, " ".join(held + filler)))
    return chunks


class PageExample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = script.Model(page_example())
        cls.at = {c["id"]: n for n, c in enumerate(cls.model.chunks)}
        cls.today = cls.model.today("car insurance")
        cls.cover, cls.weights, cls.holds = script.cover_of(cls.model, cls.today.words, cls.today.groups)
        cls.grid = {"L": (3,), "u": (2,), "measure": ("share",), "S": ("sum",)}
        cls.x = script.layer_a(cls.model, cls.today, cls.holds, cls.weights, set(), cls.grid, set())[0][
            3, 2, "share", "sum"]

    def test_the_weights_and_the_ties(self):
        self.assertEqual(self.model.n, 4000)
        self.assertAlmostEqual(self.weights["car"], 6.04, places=2)
        self.assertAlmostEqual(self.weights["insurance"], 4.88, places=2)
        ranked, read = script.stand_ins(self.model, "car", self.today.groups, {"car", "insurance"}, (2,),
                                        ("share",))
        self.assertEqual(read, 9)
        got = {t: a for _v, t, a, _n in ranked[2, "share"]}
        self.assertAlmostEqual(got["wheels"], 0.49)
        self.assertAlmostEqual(got["engine"], 0.3 - 25 / 4000)
        self.assertAlmostEqual(got["today"], 0.2 - 390 / 4000)
        self.assertEqual([t for _v, t, _a, _n in ranked[2, "share"]], ["wheels", "engine", "today"])

    def test_the_score_and_the_two_posts(self):
        at = self.at
        new = self.today.scores[at["target"]] + 0.3 * self.x[at["target"]]
        self.assertAlmostEqual(new, 6.30, places=2)
        self.assertAlmostEqual(self.cover[at["car8"]], 0.55, places=2)
        self.assertAlmostEqual(self.today.scores[at["car8"]], 6.04, places=2)
        lists = {}
        for c in (1.0, 0.5):
            inside = script.inside_of(self.cover, c)
            lists[c] = script.joined_full(self.today.order, self.today.scores, self.model.ids,
                                          {a: 0.3 * v for a, v in self.x.items()}, inside)
        self.assertIn(at["car7"], script.inside_of(self.cover, 1.0))
        self.assertNotIn(at["car8"], script.inside_of(self.cover, 1.0))
        half = lists[0.5]
        self.assertEqual(half.index(at["car8"]), self.today.pos[at["car8"]])
        self.assertLess(half.index(at["car8"]), half.index(at["target"]))
        self.assertLess(half.index(at["target"]), half.index(at["ins00"]))
        whole = lists[1.0]
        self.assertLess(whole.index(at["target"]), whole.index(at["car8"]))
        for c in lists:
            self.assertEqual(lists[c][0], at["car7"])


def garage():
    out = []
    for k in range(6):
        out.append(chunk(f"a{k}", f"plim vorto quor filler{k}x{k} filler{k}y"))
    for k in range(3):
        out.append(chunk(f"b{k}", f"vorto quor other{k}a other{k}b"))
    out.append(chunk("c0", "plim lonely sentence"))
    for k in range(30):
        out.append(chunk(f"z{k:02d}", f"pad{k}one pad{k}two"))
    return out


class Walls(unittest.TestCase):
    def view(self, model):
        ranked, read = ties(model, "plim")
        today = model.today("plim")
        return ({k: [(round(v, 12), t, round(a, 12), n) for v, t, a, n in words] for k, words in ranked.items()},
                read, [(model.ids[a], today.scores[a]) for a in today.order])

    def test_a_hidden_file_changes_no_tie_and_no_answer(self):
        hidden = [chunk(f"h{k}", f"plim zorch zorch word{k}", labels=("secret",)) for k in range(8)]
        seen = self.view(script.Model(garage()))
        self.assertEqual(self.view(script.Model(garage() + hidden)), seen)
        self.assertTrue(seen[0][2, "share"])
        self.assertNotEqual(self.view(script.Model(garage() + hidden, ("secret",))), seen)

    def test_one_text_planted_ten_times_changes_no_tie(self):
        planted = "plim zorch glarn"
        once = garage() + [chunk("p0", planted)]
        ten = garage() + [chunk(f"p{k}", planted) for k in range(10)]
        first, second = self.view(script.Model(once)), self.view(script.Model(ten))
        self.assertEqual(second[:2], first[:2])
        self.assertNotIn("zorch", [t for _v, t, _a, _n in second[0][2, "share"]])
        self.assertTrue(first[0][2, "share"])

    def test_nothing_gains_that_lacks_a_word_with_a_digit(self):
        chunks = [chunk(f"a{k}", f"plim 12 vorto quor fil{k}a") for k in range(4)]
        chunks += [chunk(f"b{k}", f"vorto quor fil{k}b") for k in range(4)]
        chunks += [chunk("c", "12 vorto quor")]
        chunks += [chunk(f"z{k}", f"pad{k}one pad{k}two pad{k}three") for k in range(30)]
        model = script.Model(chunks)
        at = {c["id"]: n for n, c in enumerate(chunks)}
        question = script.Question("tamil", "q", "plim 12", lambda row: (None, ""))
        grid = {"A": script.GRID["A"], "D": script.GRID["D"]}
        question.mark(script.judge_rows(model))
        question.worth = {at["b0"]: 1}
        out = script.evaluate(model, question, grid)
        today = model.today("plim 12")
        cover, weights, holds = script.cover_of(model, today.words, today.groups)
        blocked = script.blocked_of(model, today, set())
        self.assertIn(at["b0"], blocked)
        self.assertNotIn(at["c"], blocked)
        missing, every, _read, _ties = script.layer_a(model, today, holds, weights, blocked, script.GRID["A"],
                                                      set())
        for extras in [*missing.values(), *every.values()]:
            self.assertFalse(blocked & set(extras))
        self.assertTrue(any(at["c"] in extras for extras in missing.values()))
        self.assertEqual(set(out["values"]["A"]), {0.0})     # the passage without 12 stays unfound
        # a fixed word is guarded as a digit is
        fixed = script.blocked_of(model, today, {"plim"})
        self.assertIn(at["c"], fixed)
        # no stand-in for the number itself
        self.assertEqual(script.layer_d(model, today, holds, weights, blocked, (1.0,), set())[1.0].get(at["b0"]),
                         None)

    def test_a_word_no_text_holds_teaches_nothing(self):
        model = script.Model(garage())
        today = model.today("plim qqqqz")
        _cover, weights, _holds = script.cover_of(model, today.words, today.groups)
        self.assertEqual(set(weights), {"plim"})


class Title(unittest.TestCase):
    def test_a_word_in_the_files_title_is_not_missing(self):
        chunks = [chunk("a0", "plim vorto quor", "a0.md"), chunk("a1", "vorto other", "plim.md"),
                  chunk("a2", "vorto more", "a2.md"), chunk("a3", "glarn zorch", "a3.md")]
        model = script.Model(chunks)
        today = model.today("plim")
        cover, _weights, holds = script.cover_of(model, today.words, today.groups)
        self.assertEqual(holds["plim"], {0, 1})
        self.assertEqual(cover[1], 1.0)


def spread():
    out = []
    for k in range(260):
        out.append(chunk(f"{(k * 7919) % 1000:03d}-{k}", f"plim w{k % 7}q w{k % 11}r only{k}u"))
    for k in range(3000):
        out.append(chunk(f"pad{k}", f"pad{k}a pad{k}b pad{k}c pad{k}d"))
    return out


class SameAnswer(unittest.TestCase):
    def test_a_ties_the_same_twice_and_in_another_order(self):
        chunks = spread()
        other = list(chunks)
        random.Random(3).shuffle(other)
        results = []
        for held in (chunks, chunks, other, list(reversed(chunks))):
            ranked, read = ties(script.Model(held), "plim")
            results.append((ranked, read))
        self.assertEqual(results[0][1], 200)
        for later in results[1:]:
            self.assertEqual(later, results[0])

    def lent(self, chunks):
        model = script.Model(chunks)
        today = model.today("plim")
        _c, weights, holds = script.cover_of(model, today.words, today.groups)
        out = script.layer_d(model, today, holds, weights, set(), (0.5, 1.0), set())
        return ({d: {model.ids[a]: v for a, v in values.items()} for d, values in out.items()},
                weights["plim"], model, today)

    def test_d_lends_from_the_nearest_and_on_a_tie_from_the_earlier(self):
        chunks = [chunk("p0", "plim plim one two", "f.md", 1), chunk("p1", "three four five six", "f.md", 10),
                  chunk("p2", "plim seven eight nine", "f.md", 20), chunk("p3", "ten eleven", "f.md", 30),
                  chunk("p4", "twelve thirteen", "f.md", 40), chunk("g0", "fourteen fifteen", "g.md", 1)]
        values, weight, model, today = self.lent(chunks)
        first = model.tf_part(0, 2)
        third = model.tf_part(2, 1)
        self.assertNotAlmostEqual(first, third)
        self.assertAlmostEqual(values[1.0]["p1"], weight * min(1.0, first))
        self.assertAlmostEqual(values[0.5]["p4"], weight * min(1.0, 0.5 * third))
        self.assertNotIn("p0", values[1.0])
        self.assertNotIn("g0", values[1.0])
        shuffled = [chunks[i] for i in (3, 1, 5, 0, 4, 2)]
        self.assertEqual(self.lent(shuffled)[0], values)
        self.assertEqual(self.lent(chunks)[0], values)


class Rm3(unittest.TestCase):
    def test_words_and_weights_by_hand(self):
        chunks = [chunk("p1", "plim red red"), chunk("p2", "plim blue"), chunk("p3", "red fog")]
        chunks += [chunk(f"c{k}", "common stuff") for k in range(12)]
        chunks[0] = chunk("p1", "plim red red common")
        model = script.Model(chunks)
        today = model.today("plim")
        self.assertEqual([model.ids[a] for a in today.order], ["p2", "p1"])
        s1, s2 = today.scores[0], today.scores[1]
        w1, w2 = s1 / (s1 + s2), s2 / (s1 + s2)
        heavy = {"plim": w1 / 4 + w2 / 2, "red": w1 * 2 / 4, "blue": w2 / 2}    # `common` is in 13, over 10
        total = sum(heavy.values())
        got = dict(script.feedback(model, today, 10, 10))
        self.assertEqual(set(got), set(heavy))
        for word, value in heavy.items():
            self.assertAlmostEqual(got[word], value / total)
        two = script.feedback(model, today, 10, 2)
        self.assertEqual(len(two), 2)
        self.assertAlmostEqual(sum(v for _w, v in two), 1.0)

        old = 0.5
        weights = {"plim": old + (1 - old) * got["plim"], "red": (1 - old) * got["red"],
                   "blue": (1 - old) * got["blue"]}
        expected = {}
        for at, c in enumerate(chunks):
            total_score = 0.0
            for word, weight in weights.items():
                frequency = c["terms"].get(word, 0)
                if frequency:
                    norm = 1.2 * (1 - 0.75 + 0.75 * c["length"] / model.average)
                    total_score += (weight * math.log(1 + (model.n - model.df[word] + 0.5)
                                                      / (model.df[word] + 0.5))
                                    * frequency * 2.2 / (frequency + norm))
            if total_score:
                expected[at] = total_score
        order = sorted(expected, key=lambda i: (-expected[i], model.ids[i]))
        self.assertEqual(script.rm3_top(model, today, 10, 10, 0.5, "words-raw", {}), order)
        self.assertIn(2, order)                 # p3, by `red` alone


class AgainstTheReference(unittest.TestCase):
    """The scorer's whole list equals `core.search`'s, scores and all."""

    def test_folds_near_spellings_titles_and_sections(self):
        r = random.Random(11)
        stock = ["plimbo", "plimbos", "vorton", "vortons", "quorren", "quorrens", "walking", "walked", "walk",
                 "drimmel", "drimmel", "zantrop", "gavot", "gavotin", "crates", "crate", "ñandu", "café",
                 "ழூடப்", "7up", "12", "x"]
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            for k in range(60):
                body = "\n".join(" ".join(r.choice(stock) for _ in range(r.randint(1, 12))) for _ in
                                 range(r.randint(1, 80)))
                name = f"{r.choice(stock[:6])}-{k}" if k % 3 == 0 else f"note{k}"
                if k % 4 == 0:
                    body = f"# {r.choice(stock)}\n\n{body}\n\n## {r.choice(stock)}\n\n{body}"
                folder = root / (r.choice(["drimmel", "a", "b"]) if k % 5 == 0 else ".")
                folder.mkdir(exist_ok=True)
                (folder / f"{name}.md").write_text(body + "\n", encoding="utf-8")
            (root / "crate.txt").write_text("plimbo vorton\n", encoding="utf-8")
            index = core.build_index(root)
        model = script.Model(index["chunks"])
        questions = ["plimbo", "plimbos vorton", "walks", "quorrn drimel", "gavotine crate", "drimmel zantrop 12",
                     "ñandu cafe", "ழூடப் walk", "zzzzzz", "note3", "the plimbo of x", "crate crates", "!!"]
        questions += [" ".join(r.choice(stock) for _ in range(r.randint(1, 4))) for _ in range(60)]
        matched = 0
        for n, text in enumerate(questions):
            today = model.today(text)
            reference = script.reference_list(index, script.Question("tamil", f"q{n}", text, None))
            self.assertEqual([(model.ids[a], today.scores[a]) for a in today.order], reference, n)
            matched += len(reference)
        self.assertGreater(matched, 1000)
        self.assertTrue(any(model.today(t).received for t in questions))


class Measures(unittest.TestCase):
    def test_ndcg_by_hand(self):
        worth = {1: 3, 2: 1, 9: 1}
        value = script.ndcg([2, 5, 1], worth)
        ideal = 3 + 1 / math.log2(3) + 1 / math.log2(4)
        self.assertAlmostEqual(value, (1 + 3 / math.log2(4)) / ideal)
        self.assertEqual(script.unjudged([1, 2, 5], {1}), 2)

    def test_the_choice(self):
        rows = [{"lambda": 0.3, "c": 1.0}, {"lambda": 0.1, "c": 1.0}, {"lambda": 0.1, "c": 0.5},
                {"lambda": 0.1, "c": 0.5}]
        self.assertEqual(script.pick(rows, [0.2, 0.2, 0.2, 0.2]), 2)
        self.assertEqual(script.pick(rows, [0.3, 0.2, 0.2, 0.2]), 0)

    def test_the_settings_of_the_page(self):
        rows = script.settings_of(script.GRID)
        self.assertEqual((len(rows["A"]), len(rows["D"]), len(rows["RM3-words-raw"])), (432, 18, 12))
        self.assertEqual(rows["A"][0], {"lambda": 0.1, "L": 3, "u": 2, "measure": "share", "S": "best",
                                        "c": 1.0})

    def test_the_interval_is_the_same_twice(self):
        differences = {"a": [0.0, 0.1, 0.2, -0.1] * 5, "b": [0.05] * 10}
        first = script.interval(differences, draws=400)
        self.assertEqual(first, script.interval(differences, draws=400))
        self.assertAlmostEqual(first["mean"], 0.05)
        self.assertLess(first["low"], first["mean"])
        self.assertEqual(first["by_set"]["b"], 0.05)


class Halves(unittest.TestCase):
    def test_the_halves(self):
        self.assertEqual(script.half_of("tamil", "7f"), "choosing")
        self.assertEqual(script.half_of("tamil", "80"), "judging")
        self.assertEqual(script.half_of("commerce", "07"), "choosing")
        self.assertEqual(script.half_of("commerce", "08"), "judging")
        self.assertIsNone(script.half_of("commerce", "80"))
        self.assertIsNone(script.half_of("commerce", "f0"))

    def test_a_judging_half_needs_the_flag(self):
        script.require_half("choosing", False)
        script.require_half("judging", True)
        with self.assertRaises(script.Refused):
            script.require_half("judging", False)

    def test_the_parts_hold_every_question_once(self):
        questions = [script.Question("tamil", f"q{k}", "x", None) for k in range(23)]
        held = [q for p in range(1, 6) for q in script.part_of(questions, p, 5)]
        self.assertEqual(sorted(q.q for q in held), sorted(q.q for q in questions))
        self.assertEqual(len(held), 23)


def invented_sets(tmp: Path):
    r = random.Random(5)
    stock = [f"wug{c}{d}" for c in "bcdfg" for d in "aeiou"]
    commerce = tmp / "commerce"
    commerce.mkdir()
    products = [[str(987650000 + k), f"{r.choice(stock)} {r.choice(stock)}", "Drimmel", "Sprindles",
                 " ".join(r.choice(stock) for _ in range(12)), ""] for k in range(60)]
    queries = [[str(876540000 + k), f"{r.choice(stock)} {r.choice(stock)}", "x"] for k in range(70)]
    labels = [[str(n), q[0], r.choice(products)[0], r.choice(["Exact", "Partial", "Irrelevant"])]
              for n, q in enumerate(queries * 4)]
    for name, rows in (("product.csv", [PRODUCT_COLUMNS, *products]),
                       ("query.csv", [["query_id", "query", "query_class"], *queries]),
                       ("label.csv", [["id", "query_id", "product_id", "label"], *labels])):
        (commerce / name).write_text("".join("\t".join(row) + "\n" for row in rows), encoding="utf-8")
    from test_public_set_run import write_set
    documents = [{"_id": f"zqx-doc-{k}", "text": " ".join(r.choice(stock) for _ in range(9)) + "\n"}
                 for k in range(30)]
    questions = [{"_id": f"zqx-ask-{k}", "text": f"{r.choice(stock)} {r.choice(stock)}"} for k in range(20)]
    judgements = [(q["_id"], r.choice(documents)["_id"]) for q in questions]
    write_set(tmp / "tamil", documents, questions, judgements)
    return commerce, tmp / "tamil", stock


class Command(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls.scratch.name).resolve()
        cls.commerce, cls.tamil, cls.stock = invented_sets(cls.tmp)
        cls.work = cls.tmp / "work"
        cls.base = ["--work", cls.work, "--commerce", cls.commerce, "--tamil", cls.tamil]
        cls.said = ""
        for name in ("commerce", "tamil"):
            code, out, err = cls.call("prepare", *cls.base, "--set", name)
            assert code == 0, err

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    @classmethod
    def call(cls, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = script.main([str(a) for a in argv])
            except SystemExit as stopped:
                code = stopped.code
        cls.said += out.getvalue() + err.getvalue()
        return code, out.getvalue(), err.getvalue()

    def test_1_the_count_ranks_the_choosing_half_alone(self):
        ranked = []
        real = script.Model.today

        def spy(model, text):
            ranked.append(text)
            return real(model, text)

        out_file = self.tmp / "count.json"
        with mock.patch.object(script.Model, "today", spy):
            code, out, err = self.call("count", *self.base, "--sets", "commerce,tamil", "--out", out_file)
        self.assertEqual(code, 0, err)
        counts = json.loads(out_file.read_text())["counts"]
        expected = []
        for name, folder in (("commerce", self.commerce), ("tamil", self.tamil)):
            _files, questions = script.load_questions(name, folder)
            held = [q for q in questions if script.half_of(name, q.q) == "choosing"]
            self.assertEqual(counts[name]["choosing"]["questions"], len(held))
            self.assertGreater(counts[name]["judging"]["questions"], 0)
            self.assertNotIn("today_ndcg10", counts[name]["judging"])
            expected += [q.text for q in held]
        self.assertEqual(sorted(ranked), sorted(expected))
        self.assertLess(counts["commerce"]["choosing"]["questions"] + counts["commerce"]["judging"]["questions"],
                        70)
        code, _out, err = self.call("count", *self.base, "--sets", "tamil", "--out", out_file)
        self.assertEqual(code, 1)

    def test_2_check_choose_merge_and_judge(self):
        results = self.tmp / "results"
        for part in (1, 2):
            code, out, err = self.call("check", *self.base, "--sets", "commerce,tamil", "--part", part, "--of", 2,
                                       "--processes", 2, "--out", results)
            self.assertEqual(code, 0, err)
        for part in (1, 2):
            value = json.loads((results / f"check-{part}-of-2.json").read_text())
            for figures in value["sets"].values():
                self.assertEqual(figures["reference_order"], 0)
                self.assertEqual(figures["reference_scores"], 0)
        ranked = []
        real = script.evaluate

        def spy(model, question, grid, fixed=frozenset()):
            ranked.append(question.q)
            return real(model, question, grid, fixed)

        with mock.patch.object(script, "evaluate", spy):
            code, out, err = self.call("choose", *self.base, "--sets", "commerce,tamil", "--part", 1, "--of", 2,
                                       "--processes", 1, "--out", results)
        self.assertEqual(code, 0, err)
        self.assertTrue(ranked and all(q[0] in "01234567" for q in ranked))
        code, _o, err = self.call("choose", *self.base, "--sets", "commerce,tamil", "--part", 1, "--of", 2,
                                  "--out", results)
        self.assertEqual(code, 1)
        self.assertIn("exists", err)
        code, _o, err = self.call("merge", "--parts", results, "--out", self.tmp / "early.json")
        self.assertEqual(code, 1)
        code, out, err = self.call("choose", *self.base, "--sets", "commerce,tamil", "--part", 2, "--of", 2,
                                   "--processes", 2, "--out", results)
        self.assertEqual(code, 0, err)
        chosen = self.tmp / "chosen.json"
        code, out, err = self.call("merge", "--parts", results, "--out", chosen)
        self.assertEqual(code, 0, err)
        value = json.loads(chosen.read_text())
        self.assertEqual(len(value["every"]["A"]), 432)
        self.assertEqual(set(value["chosen"]), {"A", "D", *(f"RM3-{v}" for v in script.RM3_VARIANTS)})
        self.assertIn(value["chosen"]["A"]["setting"]["c"], (1.0, 0.75, 0.5))
        self.assertEqual(value["chosen"]["D"]["gain"], 0.0)          # one passage a file
        for argv in (("choose", *self.base, "--sets", "tamil", "--part", 1, "--of", 1, "--out",
                      self.tmp / "j", "--half", "judging"),
                     ("judge", *self.base, "--sets", "commerce,tamil", "--chosen", chosen, "--out",
                      self.tmp / "judged.json")):
            with mock.patch.object(script, "evaluate", side_effect=AssertionError("ranked")):
                code, _o, err = self.call(*argv)
            self.assertEqual(code, 1)
            self.assertIn("--judging-run", err)
        code, out, err = self.call("judge", *self.base, "--sets", "commerce,tamil", "--chosen", chosen, "--out",
                                   self.tmp / "judged.json", "--judging-run")
        self.assertEqual(code, 0, err)
        judged = json.loads((self.tmp / "judged.json").read_text())
        self.assertEqual(judged["candidates"]["A"]["own"]["right_lost_a_place"], 0)
        self.assertEqual(judged["candidates"]["A"]["own"]["gained_though_blocked"], 0)
        self.nothing_of_the_sets()

    def nothing_of_the_sets(self):
        written = self.said + "".join(f.read_text() for f in self.tmp.glob("*.json")) \
            + "".join(f.read_text() for f in (self.tmp / "results").glob("*.json"))
        for secret in [*self.stock, "zqx-", "drimmel", "98765", "87654", "product-", str(self.tmp)]:
            self.assertNotIn(secret, written.lower())

    def test_3_places(self):
        for argv, what in (
                (("count", "--work", ROOT / "w", "--out", self.tmp / "c2.json"), "repository"),
                (("count", *self.base, "--out", ROOT / "c.json"), "repository"),
                (("count", *self.base, "--out", self.commerce / "c.json"), "set's folder"),
                (("prepare", *self.base, "--set", "tamil"), "exists")):
            code, _o, err = self.call(*argv)
            self.assertEqual(code, 1)
            self.assertIn(what, err)


if __name__ == "__main__":
    unittest.main()
