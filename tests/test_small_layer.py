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


def pads(count=30):
    return [chunk(f"pad{k:02d}", f"pad{k}one pad{k}two", f"pad{k:02d}.md") for k in range(count)]


def held(ident, text, path, line=1, labels=()):
    return chunk(ident, text, path, line, labels)


# `plim` is the question's word, `vorto` the word beside it.
A1 = held("m1", "plim vorto", "a.md", 1)
A2 = held("m2", "plim vorto alfa", "a.md", 9)
B1 = held("m3", "plim vorto beta", "b.md", 1)
LOW, HIGH = "0000", "zzzz"


def figures(chunks, labels=()):
    """N, d(t) and, under both measures, the tie's strength and n."""
    model = script.Model(chunks, labels)
    ranked, _read = ties(model, "plim")
    return (model.file_count, model.files_with("vorto"),
            tuple(sorted((measure, round(a, 10), n) for (_u, measure), words in ranked.items()
                         for _v, t, a, n in words if t == "vorto")))


class Copies(unittest.TestCase):
    """The plants of the answer to the eleventh comment (S8-T38)."""

    def setUp(self):
        self.base = [A1, A2, B1, *pads()]
        self.before = figures(self.base)

    def same(self, *added, base=None):
        base = self.base if base is None else base
        self.assertEqual(figures(base + list(added)), figures(base))

    def test_the_figures_before(self):
        self.assertEqual(self.before[:2], (32, 2))
        self.assertEqual(self.before[2], (("cosine", 0.5, 2), ("share", round(1 / 3 - 2 / 32, 10), 2)))
        work = {}
        model = script.Model(self.base)
        _ranked, read = script.stand_ins(model, "plim", {}, {"plim"}, (2,), ("share",), work)
        self.assertEqual((work["d"], work["m"], read), (2, 2, 3))

    def test_1_a_copy_in_a_new_file(self):
        self.same(held(LOW, "plim vorto", "c.md"))

    def test_1_control_the_highest_identifier(self):
        self.same(held(HIGH, "plim vorto", "c.md"))

    def test_2_a_file_copied_whole_identifiers_on_both_sides_and_20_namings(self):
        copy = [held(LOW, "plim vorto", "c.md", 1), held(HIGH, "plim vorto alfa", "c.md", 9)]
        self.same(*copy)
        r = random.Random(9)
        for _ in range(20):
            chunks = [dict(c, id=f"{r.getrandbits(48):012x}") for c in self.base + copy]
            self.assertEqual(figures(chunks), self.before)

    def test_3_the_two_passages_in_the_other_order(self):
        self.same(held(LOW, "plim vorto alfa", "c.md", 1), held(HIGH, "plim vorto", "c.md", 9))

    def test_3_the_same_bag_in_another_order_of_words(self):
        self.same(held(LOW, "vorto plim", "c.md"))

    def test_3_ten_copies_in_ten_files(self):
        self.same(*[held(f"{'0' if k % 2 else 'z'}{k}", "plim vorto", f"c{k}.md") for k in range(10)])

    def test_3_one_copy_does_not_supply_the_second_witness(self):
        alone = [A1, A2, *pads()]
        self.assertEqual(figures(alone), (31, 1, ()))
        self.same(held(LOW, "plim vorto", "c.md"), base=alone)

    def test_3_a_passage_pasted_into_a_file_on_something_else(self):
        other = self.base + [held("m4", "zorch only here", "c.md")]
        self.assertEqual(figures(other)[:2], (33, 2))
        self.same(held(LOW, "plim vorto", "c.md", 9), base=other)

    def test_4_control_pasted_into_a_file_with_its_own(self):
        other = self.base + [held("m4", "plim vorto gamma", "c.md")]
        self.assertEqual(figures(other)[:2], (33, 3))
        self.same(held(LOW, "plim vorto", "c.md", 9), base=other)

    def test_5_the_limit_a_digest_of_two_files_swallows_them(self):
        digest = [held("d1", "plim vorto", "d.md", 1), held("d2", "plim vorto alfa", "d.md", 9),
                  held("d3", "plim vorto beta", "d.md", 17)]
        self.assertEqual(figures(self.base + digest), (31, 1, ()))

    def test_5_the_limit_a_mix_from_two_longer_files_adds_one(self):
        longer = self.base + [held("m5", "plim vorto delta", "b.md", 9)]
        self.assertEqual(figures(longer)[:2], (32, 2))
        mix = [held("x1", "plim vorto", "c.md", 1), held("x2", "plim vorto beta", "c.md", 9)]
        self.assertEqual(figures(longer + mix)[:2], (33, 3))

    def test_6_no_text_shared_every_count_is_the_number_of_files(self):
        r = random.Random(4)
        chunks = [chunk(f"c{k:03d}", " ".join(r.choice("abcdefg") + "q" for _ in range(3)) + f" own{k}w",
                        f"f{r.randrange(25)}.md", k + 1) for k in range(120)]
        model = script.Model(chunks)
        self.assertEqual(model.file_count, len({c["path"] for c in chunks}))
        for word, posted in model.post.items():
            self.assertEqual(model.files_with(word), len({model.paths[i] for i, _ in posted}), word)

    def test_7_a_hidden_file_swallows_no_visible_one(self):
        hidden = [held(f"h{k}", text, "h.md", k + 1, ("secret",)) for k, text in
                  enumerate(("plim vorto", "plim vorto alfa", "plim vorto beta", "plim vorto more"))]
        self.assertEqual(figures(self.base + hidden), self.before)
        self.assertNotEqual(figures(self.base + hidden, ("secret",)), self.before)

    def test_8_above_200_texts(self):
        base = [chunk(f"k{k:03d}", f"plim vorto only{k}u", f"f{k:03d}.md") for k in range(260)] + pads(2600)
        counts = lambda chunks: (script.Model(chunks).file_count, script.Model(chunks).files_with("vorto"))

        def read(chunks):
            work = {}
            out = script.stand_ins(script.Model(chunks), "plim", {}, {"plim"}, (2,), ("share", "cosine"), work)
            return out, work["d"], work["m"]

        before = read(base)
        self.assertEqual(before[0][1], 200)
        self.assertEqual(read(base + [chunk(HIGH, "plim vorto only5u", "copy.md")]), before)
        low = base + [chunk(LOW, "plim vorto only5u", "copy.md")]
        self.assertEqual((counts(low), read(low)[1]), (counts(base), before[1]))

    def test_a_text_is_read_at_the_place_of_its_lowest_identifier(self):
        model = script.Model([held("zz", "plim vorto", "a.md"), held("mm", "plim other", "b.md"),
                              held("aa", "plim vorto", "c.md")])
        self.assertEqual([model.ids[i] for i in model.readable("plim", {})], ["aa", "mm"])

    def test_9_a_long_file_silences_true_witnesses(self):
        # `m` turns on which identifiers the invented paths give: with `made6` one short
        # file is among the 200 read (other folder names give 1 to 5).
        def made(name, line, text):
            path = f"made6/{name}"
            return chunk(core._chunk_id(path, line, line, text), text, path, line)
        chunks = [made("long.md", k + 1, f"plim vorto part{k}u") for k in range(1000)]
        chunks += [made(f"short{k}.md", 1, f"plim vorto short{k}u") for k in range(5)]
        chunks += pads(300)
        model = script.Model(chunks)
        work = {}
        ranked, read = script.stand_ins(model, "plim", {}, {"plim"}, (2,), ("share", "cosine"), work)
        self.assertEqual((work["d"], work["m"], read), (6, 2, 200))
        strength = {m: round(a, 4) for (_u, m), words in ranked.items() for _v, t, a, _n in words if t == "vorto"}
        self.assertEqual(strength, {"share": 0.3137, "cosine": 0.2887})

    def test_number_3_of_the_count_takes_files_the_same_way(self):
        chunks = [A1, A2, held(LOW, "plim vorto", "c.md"), held("m9", "glarn zorch", "r.md"), *pads()]
        model = script.Model(chunks)
        question = script.Question("tamil", "q", "plim", lambda row: (2 if row["path"] == "r.md" else None, ""))
        question.mark(script.judge_rows(model))
        figures_ = script.count_question(model, question)
        self.assertTrue(figures_["shares_none"])
        self.assertFalse(figures_["a_can_hope"])


class Walk(unittest.TestCase):
    def test_the_two_passes_give_what_the_walk_as_written_gave(self):
        r = random.Random(8)
        for _ in range(3000):
            holding = [r.random() < r.choice([0.05, 0.3, 0.8]) for _ in range(r.randint(1, 40))]
            holders = [n for n, h in enumerate(holding) if h]
            if holders:
                self.assertEqual(script.nearest_holders(holding),
                                 [min(holders, key=lambda h: (abs(h - n), h)) for n in range(len(holding))])

    def test_the_work_counted(self):
        chunks = [held("w1", "plim one", "f.md", 1), held("w2", "two three", "f.md", 2),
                  held("w3", "plim four", "f.md", 3), held("w4", "five six", "g.md", 1),
                  held("w5", "plim seven", "h.md", 1), held("w6", "nine ten", "h.md", 2)]
        model = script.Model(chunks)
        today = model.today("plim")
        _c, weights, holds = script.cover_of(model, today.words, today.groups)
        work = {}
        script.layer_d(model, today, holds, weights, set(), (0.5, 1.0), set(), work)
        self.assertEqual(work, {"postings": 3, "looks": 2 * (3 + 2)})

    def test_the_work_of_a(self):
        work = {}
        model = script.Model(garage())
        today = model.today("plim")
        _c, weights, holds = script.cover_of(model, today.words, today.groups)
        grid = {"L": (1, 3), "u": (2,), "measure": ("share",), "S": ("best",)}
        script.layer_a(model, today, holds, weights, set(), grid, set(), work)
        ranked, _ = ties(model, "plim")
        words = [t for _v, t, a, _n in ranked[2, "share"] if a > 0]
        holders = len(model.post["plim"])
        asked = sum(len(model.post[t]) for t in {t for i in range(30) for t in model.terms[i] if t != "plim"}
                    if sum(t in model.terms[i] for i, _ in model.post["plim"]) >= 2)
        self.assertEqual(work["postings"][1, 2, "share"], holders + asked + len(model.post[words[0]]))
        self.assertEqual(work["postings"][3, 2, "share"],
                         holders + asked + sum(len(model.post[t]) for t in words[:3]))
        self.assertEqual(work["words"], [[7, 7]])


class BestAllowed(unittest.TestCase):
    def gain(self, holders, right="vorto only", question="plim"):
        chunks = [chunk(f"p{k:02d}", f"plim filler{k}u") for k in range(holders)] + [chunk("z-right", right)]
        model = script.Model(chunks)
        today = model.today(question)
        cover = script.cover_of(model, today.words, today.groups)[0]
        worth = {holders: 1}
        listed = script.best_allowed(today, script.inside_of(cover, 1.0), worth,
                                     script.blocked_of(model, today, set()))
        return script.ndcg(listed, worth) - script.ndcg(today.order, worth)

    def test_the_small_example(self):
        self.assertEqual(self.gain(12), 0.0)
        self.assertAlmostEqual(self.gain(4), 0.3869, places=4)

    def test_a_passage_without_the_number_is_not_added(self):
        self.assertEqual(self.gain(4, question="plim 12"), 0.0)

    def test_between_two_posts_the_best_first(self):
        today = script.Today(None, [0, 1, 2, 3, 4], {k: 5.0 - k for k in range(5)}, {}, {}, [])
        self.assertEqual(script.best_allowed(today, {2}, {1: 1, 4: 3, 7: 1}, set()), [1, 0, 2, 4, 7, 3])


class DMarks(unittest.TestCase):
    """The answer's two invented cases, and a gain whose lower end is below 0."""

    def judged(self, d, rm3):
        chosen = {"A": {"setting": {"lambda": 0.1, "L": 3, "u": 2, "measure": "share", "S": "best", "c": 1.0}},
                  "D": {"setting": {"lambda": 0.2, "delta": 0.5, "c": 1.0}},
                  "RM3-words-raw": {"setting": {"passages": 5, "words": 10, "old": 0.5}}}
        records = []
        for name in ("text", "commerce", "tamil"):
            for k, gain in enumerate(d[name]):
                records.append({"set": name, "answered": True, "today": 0.5, "read": 0,
                                "values": {"A": [0.5], "D": [0.5 + gain],
                                           "RM3-words-raw": [0.5 + rm3[name]] * 2},
                                "work": {"A": {"words": [], "postings": {}},
                                         "D": {"postings": 3, "looks": 4}}})
        own = {n: {"right_lost_a_place": 0, "gained_though_blocked": 0, "lost_complete": 0} for n in "AD"}
        out = script.judge_marks(records, script.judge_grid(chosen, "words-raw"), chosen, "words-raw", own)
        return out["candidates"]["D"], out

    def test_first_case_d_wins_on_text_and_loses_by_the_mean(self):
        flat = {"text": [0.03] * 20, "commerce": [0.0] * 20, "tamil": [0.0] * 20}
        d, out = self.judged(flat, {"text": 0.025, "commerce": 0.02, "tamil": 0.02})
        self.assertTrue(d["marks"]["against_rival"])
        self.assertTrue(d["marks"]["gain"])
        beside = d["not the mark"]["by the mean of the sets"]
        self.assertLess(beside["D"], beside[script.PAGE_FORM_LABEL])
        self.assertEqual(set(out["rm3"]), {script.PAGE_FORM_LABEL, script.CHOSEN_LABEL})
        self.assertEqual(d["work"]["walk_looks"]["most"], 4)

    def test_second_case_d_loses_on_text_and_wins_by_the_mean(self):
        flat = {"text": [0.03] * 20, "commerce": [0.0] * 20, "tamil": [0.0] * 20}
        d, _out = self.judged(flat, {"text": 0.04, "commerce": -0.03, "tamil": -0.03})
        self.assertFalse(d["marks"]["against_rival"])
        beside = d["not the mark"]["by the mean of the sets"]
        self.assertGreater(beside["D"], beside[script.PAGE_FORM_LABEL])

    def test_an_interval_that_reaches_below_zero_fails_the_gain(self):
        swung = {"text": [0.2] * 10 + [-0.14] * 10, "commerce": [0.0] * 20, "tamil": [0.0] * 20}
        d, _out = self.judged(swung, {"text": 0.0, "commerce": 0.0, "tamil": 0.0})
        self.assertAlmostEqual(d["mean"], 0.03)
        self.assertLess(d["low"], 0)
        self.assertFalse(d["marks"]["gain"])

    def test_the_harm_is_counted_over_the_text_questions_alone(self):
        flat = {"text": [0.1] * 49 + [-0.5], "commerce": [0.0] * 200, "tamil": [0.0] * 200}
        d, _out = self.judged(flat, {"text": 0.0, "commerce": 0.0, "tamil": 0.0})
        self.assertEqual((d["answered"], d["rise"], d["fall"], d["lose_last_right"]), (50, 49, 1, 1))
        self.assertFalse(d["marks"]["harm"])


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
            self.assertNotIn("best_allowed_gain", counts[name]["judging"])
            self.assertEqual(set(counts[name]["choosing"]["best_allowed_gain"]), {"1.0", "0.75", "0.5"})
            self.assertTrue(all(v >= 0 for v in counts[name]["choosing"]["best_allowed_gain"].values()))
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
        self.assertEqual(value["chosen"]["RM3-words-raw"]["page_form"]["label"], script.PAGE_FORM_LABEL)
        self.assertEqual(value["chosen"]["RM3-words-raw"]["label"], script.CHOSEN_LABEL)
        self.assertIn("m", value["chosen"]["A"]["work"])
        self.assertEqual(value["work_note"], script.AT_NOTHING)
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
        self.assertNotIn("published", json.dumps([judged, value]).lower())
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
