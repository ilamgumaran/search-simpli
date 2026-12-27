"""S8-T36 and S8-T37: `scripts/research/small_layer.py` (HYP-8) on invented passages.

The fence on random lists, lambda 0, the page's worked example, a hidden file, a
planted text, words with digits, A and D twice and in another order, RM3 by
hand, the scorer against the Python reference, the halves, and the refusals.
Every word and id here is invented, but for the words of the page's example."""

import contextlib
import io
import json
import math
import os
import random
import re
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


CHOSEN = {"A": {"setting": {"lambda": 0.1, "L": 3, "u": 2, "measure": "share", "S": "best", "c": 1.0}},
          "D": {"setting": {"lambda": 0.2, "delta": 0.5, "c": 1.0}},
          **{f"RM3-{v}": {"setting": {"passages": 5, "words": 10, "old": 0.5}} for v in script.RM3_VARIANTS}}
CLEAN = {"right_lost_a_place": 0, "gained_though_blocked": 0, "lost_complete": 0}
SETS = ("text", "commerce", "tamil")


def judged(a=None, d=None, page=None, chosen_rm3=None, reads=None, own=None, others=None):
    """`judge_marks` on invented results. Each of `a`, `d`, `page`, `chosen_rm3` is a
    number for every question, or by set a number or a list; today is 0.5 everywhere."""
    def of(value, name, k):
        value = 0.0 if value is None else value
        value = value.get(name, 0.0) if isinstance(value, dict) else value
        return value[k] if isinstance(value, list) else value

    sizes = {name: 20 for name in SETS}
    for value in (a, d, page, chosen_rm3):
        if isinstance(value, dict):
            sizes.update({name: len(v) for name, v in value.items() if isinstance(v, list)})
    records = []
    for name in SETS:
        for k in range(sizes[name]):
            rivals = {f"RM3-{v}": [0.5 + of(page, name, k), 0.5 + of(chosen_rm3, name, k)]
                      for v in script.RM3_VARIANTS}
            rivals.update({f"RM3-{v}": [0.5 + x, 0.5 + y] for v, (x, y) in (others or {}).items()})
            records.append({"set": name, "answered": True, "today": 0.5,
                            "read": 0 if reads is None else reads[len(records)],
                            "values": {"A": [0.5 + of(a, name, k)], "D": [0.5 + of(d, name, k)], **rivals},
                            "work": {"A": {"words": [], "postings": {}}, "D": {"postings": 3, "looks": 4}}})
    clean = {half: dict(CLEAN) for half in ("choosing", "judging")}
    own = {name: (own or {}).get(name, clean) for name in "AD"}
    return script.judge_marks(records, script.judge_grid(CHOSEN), CHOSEN, own)


def marks(name="A", **given):
    return judged(**given)["candidates"][name]["marks"]


class Marks(unittest.TestCase):
    """One case for each mark at its edge (S8-T36 ruling 16)."""

    def test_the_gain_of_a_is_one_hundredth_at_least(self):
        self.assertTrue(marks(a=0.01)["gain"])
        self.assertFalse(marks(a=0.0099)["gain"])

    def test_the_gain_of_d_is_two_hundredths_at_least(self):
        self.assertTrue(marks("D", d=0.02)["gain"])
        self.assertFalse(marks("D", d=0.019)["gain"])

    def test_no_set_below_minus_five_thousandths(self):
        self.assertTrue(marks(a={"text": 0.04, "commerce": 0.04, "tamil": -0.005})["gain"])
        self.assertFalse(marks(a={"text": 0.04, "commerce": 0.04, "tamil": -0.006})["gain"])

    def test_an_interval_that_reaches_zero_fails_a(self):
        swung = {name: [0.2] * 6 + [-0.17] * 6 for name in SETS}
        out = judged(a=swung)["candidates"]["A"]
        self.assertGreaterEqual(out["mean"], 0.01)
        self.assertLess(out["low"], 0)
        self.assertFalse(out["marks"]["gain"])

    def test_each_set_counts_the_same(self):
        out = judged(a={"text": [0.03], "commerce": [0.0] * 100, "tamil": [0.0] * 100})["candidates"]["A"]
        self.assertAlmostEqual(out["mean"], 0.01)

    def test_the_interval_is_of_98_75_percent_with_seed_7(self):
        differences = {"b": [((k * 37) % 41 - 20) / 100 for k in range(30)],
                       "a": [((k * 17) % 23 - 9) / 200 for k in range(50)]}
        r = random.Random(7)
        drawn = sorted(sum(math.fsum(r.choices(differences[n], k=len(differences[n]))) / len(differences[n])
                           for n in ("a", "b")) / 2 for _ in range(10000))
        found = script.interval(differences)
        self.assertAlmostEqual(found["low"], drawn[62], places=12)
        self.assertAlmostEqual(found["high"], drawn[9937], places=12)
        self.assertNotAlmostEqual(drawn[62], drawn[250], places=4)     # 95 % would be another figure

    def test_more_than_both_forms_of_rm3(self):
        self.assertTrue(marks(a=0.03, page=0.01, chosen_rm3=0.02)["against_rival"])
        for page, chosen in ((0.03, 0.0), (0.0, 0.03), (0.04, 0.01), (0.01, 0.04)):
            self.assertFalse(marks(a=0.03, page=page, chosen_rm3=chosen)["against_rival"], (page, chosen))

    def test_the_rival_that_is_the_mark_is_title_and_groups(self):
        low = {v: (0.0, 0.0) for v in script.RM3_VARIANTS}
        out = judged(a=0.03, others={**low, "title-grouped": (0.04, 0.0)})
        self.assertFalse(out["candidates"]["A"]["marks"]["against_rival"])
        out = judged(a=0.03, others={**{v: (0.04, 0.04) for v in script.RM3_VARIANTS}, "title-grouped": (0.0, 0.0)})
        self.assertTrue(out["candidates"]["A"]["marks"]["against_rival"])
        self.assertEqual(out["the_rival_that_is_the_mark"], "title-grouped")
        self.assertEqual(set(out["readings_of_rm3"]), set(script.RM3_VARIANTS))
        self.assertEqual(set(out["readings_of_rm3"]["words-raw"]), {"settings", "the three sets", "the text set"})

    def test_each_reading_of_rm3_is_printed_with_its_own_figures(self):
        others = {v: (0.001 * n, 0.002 * n) for n, v in enumerate(script.RM3_VARIANTS, 1)}
        out = judged(others=others)
        for v, (page, chosen) in others.items():
            for over in ("the three sets", "the text set"):
                read = out["readings_of_rm3"][v][over]
                self.assertAlmostEqual(read[script.PAGE_FORM_LABEL]["mean"], page)
                self.assertAlmostEqual(read[script.CHOSEN_LABEL]["mean"], chosen)

    def harm(self, rises, falls, lost=0, size=99):
        """`rises` and `falls` by 0.4 and `lost` of the last right result, in the text set."""
        text = [0.4] * rises + [-0.4] * falls + [-0.5] * lost
        flat = {"text": text + [0.0] * (size - len(text)), "commerce": [0.0] * size, "tamil": [0.0] * size}
        return marks(a=flat)["harm"]

    def test_at_most_half_as_many_falls_as_rises(self):
        self.assertTrue(self.harm(10, 5))
        self.assertFalse(self.harm(11, 6))
        self.assertFalse(self.harm(6, 6))

    def test_at_most_one_in_a_hundred_loses_the_last_right_result(self):
        self.assertTrue(self.harm(20, 0, lost=2))           # 2 of 297
        self.assertFalse(self.harm(20, 0, lost=3))
        d = {"text": [0.4] * 20 + [-0.5] + [0.0] * 54, "commerce": [0.0] * 200, "tamil": [0.0] * 200}
        self.assertFalse(marks("D", d=d)["harm"])           # 1 of 75 text questions

    def test_the_work_is_600_texts_for_19_questions_in_20(self):
        flat = {name: [0.0] * n for name, n in (("text", 40), ("commerce", 30), ("tamil", 30))}
        self.assertTrue(marks(a=flat, reads=[600] * 95 + [601] * 5)["work"])
        self.assertFalse(marks(a=flat, reads=[600] * 94 + [601] * 6)["work"])

    def test_a_breach_on_either_half_fails_its_mark(self):
        for half in ("choosing", "judging"):
            for count, mark in (("right_lost_a_place", "own_words"), ("lost_complete", "own_words"),
                                ("gained_though_blocked", "never_widened")):
                broken = {"choosing": dict(CLEAN), "judging": dict(CLEAN)}
                broken[half][count] = 1
                found = marks(own={"A": broken})
                self.assertEqual((found["own_words"], found["never_widened"]),
                                 (mark != "own_words", mark != "never_widened"), (half, count))


class OwnWords(unittest.TestCase):
    """The counts of "its own words" and "never widened" on lists made to break them."""

    def setUp(self):
        self.chunks = [held(f"o{k:02d}", "plim vorto" if k < 2 else f"plim w{k}w", f"o{k:02d}.md") for k in range(12)]
        self.model = script.Model(self.chunks)
        self.order = self.model.today("plim vorto").order

    def question(self, right, kind="word"):
        ranges = [[{"path": self.model.paths[at], "start_line": 1, "end_line": 1}] for at in right]
        question = script.Question("text", "q", "plim vorto", None, kind, len(ranges), ranges)
        question.worth = {at: 1 for at in right}
        return question

    def found(self, question, moved):
        with mock.patch.object(script, "joined_full", lambda *_: moved):
            return script.own_words(self.model, question, CHOSEN["D"]["setting"])

    def test_a_right_passage_inside_that_loses_a_place_is_counted_and_one_that_gains_is_not(self):
        first, second = self.order[0], self.order[1]           # both hold both words: inside
        swapped = [second, first, *self.order[2:]]
        self.assertEqual(self.found(self.question([first]), swapped)["right_lost_a_place"], 1)
        self.assertEqual(self.found(self.question([second]), swapped)["right_lost_a_place"], 0)

    def test_a_complete_answer_lost(self):
        ninth = self.order[9]
        out = self.order[:9] + self.order[10:] + [ninth]
        self.assertEqual(self.found(self.question([ninth]), out)["lost_complete"], True)
        self.assertEqual(self.found(self.question([ninth], "synonym"), out)["lost_complete"], False)
        self.assertEqual(self.found(self.question([ninth]), self.order)["lost_complete"], False)

    def test_a_barred_passage_that_gains_is_counted(self):
        model = script.Model([held("n1", "plim 12", "a.md"), held("n2", "plim", "b.md")])
        question = script.Question("tamil", "q", "plim 12", None)
        with mock.patch.object(script, "layer_d", lambda *a, **k: {0.5: {1: 1.0}}):
            found = script.own_words(model, question, CHOSEN["D"]["setting"])
        self.assertEqual(found["gained_though_blocked"], 1)


class Shown(unittest.TestCase):
    def test_what_is_counted_of_one_list_by_hand(self):
        today = list(range(20))
        listed = [3, 1, 0, 2, 4, 30, 6, 7, 8, 9, 10, 15]
        worth = {0: 1, 3: 1, 15: 1, 30: 1}
        out = script.shown_of(listed, today, worth, {3, 1})
        self.assertEqual(out["unjudged10"], 8)
        self.assertEqual((out["recall5"], out["recall10"], out["recall100"]), (0.5, 0.75, 1.0))
        self.assertEqual(out["mrr10"], 1.0)
        self.assertEqual((out["found10"], out["found100"]), (1, 1))     # 30, which today lacked
        self.assertEqual((out["up10"], out["up100"]), (1, 2))           # 3 in the first ten; 15 by place 12
        ten = script.shown_of(listed[:10], today, worth, set(), ten_only=True)
        self.assertEqual((ten["recall100"], ten["found100"], ten["up100"], ten["recall10"]), (None, None, None, 0.75))
        self.assertEqual(script.shown_of(listed, today, {}, set()), {"unjudged10": 10})
        self.assertEqual(script.shown_of([1, 2], today, {2: 1}, set())["mrr10"], 0.5)
        late = script.shown_of(today, today, {12: 1}, set())      # first right passage at place 13
        self.assertEqual((late["mrr10"], late["recall10"], late["recall100"]), (0.0, 0.0, 1.0))

    def test_places_9_and_10_of_set_apart_and_a_word_held_only_in_titles(self):
        chunks = [held(f"p{k:02d}", f"plim w{k}w", f"p{k:02d}.md") for k in range(12)]
        chunks.append(held("p99", "vorto plim", "p99.md"))
        chunks.append(held("t00", "glarn", "zorch.md"))
        model = script.Model(chunks)
        order = model.today("plim").order
        question = script.Question("tamil", "q", "plim", None)
        question.worth = {order[8]: 1, order[9]: 1}
        lists = {"D-apart": order[:8] + [order[10], order[9]]}
        with mock.patch.object(script, "shown_lists", lambda *_: lists):
            out, title_only = script.shown_record(model, question, CHOSEN)
        self.assertEqual((out["D-apart"]["pushed"], out["today"]["recall10"], title_only), (1, 1.0, False))
        question.text = "zorch"
        with mock.patch.object(script, "shown_lists", lambda *_: {}):
            self.assertTrue(script.shown_record(model, question, CHOSEN)[1])

    def test_found_is_held_against_the_first_hundred_of_today_and_not_the_first_ten(self):
        chunks = [held(f"p{k:02d}", f"plim w{k}w", f"p{k:02d}.md") for k in range(12)]
        model = script.Model(chunks)
        order = model.today("plim").order
        question = script.Question("tamil", "q", "plim", None)
        question.worth = {order[10]: 1}
        lists = {"D": [order[10], *order[:9]]}
        with mock.patch.object(script, "shown_lists", lambda *_: lists):
            out, _title_only = script.shown_record(model, question, CHOSEN)
        self.assertEqual((out["D"]["recall10"], out["D"]["found10"], out["D"]["found100"]), (1.0, 0, 0))

    def test_the_long_lists_begin_as_the_ten_the_scoring_ranks(self):
        model = script.Model([held(c["id"], c["text"], c["path"]) for c in garage()])
        chosen = {**CHOSEN, "A": {"setting": {"lambda": 0.5, "L": 30, "u": 2, "measure": "share", "S": "sum",
                                              "c": 0.75}}}
        grid = script.judge_grid(chosen)
        question = script.Question("tamil", "q", "plim vorto",
                                   lambda row: (2 if row["path"].startswith(("a", "b")) else None, ""))
        question.mark(script.judge_rows(model))
        record = script.evaluate(model, question, grid)
        record["shown"], _ = script.shown_record(model, question, chosen)
        self.assertEqual(script.disagreements(record, grid, chosen), 0)
        record["shown"]["D-place"]["ndcg10"] += 0.25
        self.assertEqual(script.disagreements(record, grid, chosen), 1)

    def test_the_lists_go_past_ten(self):
        model = script.Model([held(f"m{k:02d}", f"plim w{k}w", f"m{k:02d}.md") for k in range(30)])
        lists = script.shown_lists(model, model.today("plim"), CHOSEN)
        for name in ("A", "A-unfenced", "D", "D-unfenced", "D-place", "RM3-title-grouped page",
                     "RM3-words-raw chosen"):
            self.assertGreater(len(lists[name]), 10, name)

    def test_the_figures_by_set_and_over_the_sets_by_hand(self):
        def one(set_name, ndcg10, unfenced, answered=True, only=False, seconds=1.0):
            def shown(value):
                row = {"unjudged10": 2, "only_layer": only}
                if answered:
                    row.update({k: value for k in ("ndcg10", "recall5", "recall10", "recall100", "mrr10")})
                    row.update(found10=1, found100=1, up10=0, up100=3)
                return row
            return {"set": set_name, "answered": answered, "today": 0.5 if answered else None, "title_only": only,
                    "ties": {"3|2|share": [4, 2]}, "seconds_by": {"today": seconds},
                    "shown": {"A": shown(ndcg10), "A-unfenced": shown(unfenced), "D": shown(0.5),
                              "D-unfenced": shown(0.5)}}
        records = [one("text", 0.9, 0.7, seconds=1.0), one("text", 0.5, 0.5, seconds=3.0),
                   one("text", None, None, answered=False, only=True, seconds=2.0),
                   one("tamil", 0.5, 0.9)]
        out = script.shown_summary(records, CHOSEN)
        text = out["lists"]["A"]["by_set"]["text"]
        self.assertAlmostEqual(text["gain"], 0.2)
        self.assertAlmostEqual(out["lists"]["A"]["over_the_sets"]["gain"], 0.1)
        self.assertEqual((text["unjudged10"], text["up100"], text["pushed"]), (4, 6, None))
        self.assertEqual(text["unanswered_with_results_only_through_the_layer"], 1)
        self.assertAlmostEqual(out["price_of_the_fence"]["A"], 0.15)      # unfenced 0.25, joined 0.10
        self.assertEqual(out["ties_of_a"]["text"], {"used": 12, "on_two_files": 6})
        self.assertEqual(out["seconds"]["text"]["today"], {"middle": 2.0, "95_of_100": 3.0})
        self.assertEqual(out["questions"]["text"], {"asked": 3, "answered": 2, "with_a_word_held_only_in_titles": 1})

    def test_a_hundred_places_of_the_fenced_list_are_the_plain_lists_first_hundred(self):
        r = random.Random(3)
        for _ in range(100):
            size = r.randint(90, 160)
            scores = {at: r.choice([8.0, 4.0, 2.0, 1.0]) for at in range(size)}
            ids = [f"i{r.randint(0, 999999):06d}-{n}" for n in range(size + 30)]
            order = sorted(scores, key=lambda i: (-scores[i], ids[i]))
            x = {at: r.choice([0.0, 1.0, 4.0]) for at in range(size + 30) if r.random() < 0.5}
            inside = {at for at in range(size + 30) if r.random() < 0.2}
            today = script.Today(None, order, scores, {}, {}, [])
            posts = sorted(today.pos[at] for at in inside if at in today.pos)
            found = script.Fenced(today, ids, x, inside, posts, k=100).top(0.5)
            self.assertEqual(found, script.joined_full(order, scores, ids, {a: 0.5 * v for a, v in x.items()},
                                                       inside)[:100])


class Places(unittest.TestCase):
    def refused(self, path, sets=()):
        with self.assertRaises(script.Refused):
            script.check_places([path], list(sets))

    def test_the_repository_and_a_set_in_other_letters_and_another_checkout(self):
        with tempfile.TemporaryDirectory() as scratch:
            tmp = Path(scratch).resolve()
            script.check_places([tmp / "work"], [tmp / "set"])
            (tmp / "set").mkdir()
            (tmp / "copy" / "src" / "search_platform").mkdir(parents=True)
            (tmp / "copy" / "src" / "search_platform" / "core.py").write_text("", encoding="utf-8")
            self.refused(tmp / "copy" / "out.json")
            os.symlink(tmp / "set", tmp / "other-name")
            self.refused(tmp / "other-name" / "out.json", [tmp / "set"])
            if (tmp / "SET").exists():                         # a filesystem blind to letter case
                self.refused(tmp / "SET" / "out.json", [tmp / "set"])
            with mock.patch.object(script, "CHECKOUT_MARK", Path("no-such-file")):
                os.symlink(ROOT, tmp / "repo-by-another-name")
                self.refused(tmp / "repo-by-another-name" / "out.json")


class DMarks(unittest.TestCase):
    """The answer's two invented cases, and a gain whose lower end is below 0."""

    def judged(self, d, rm3):
        out = judged(d=d, page=rm3, chosen_rm3=rm3)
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


PRODUCT_IDS = [str(987650000 + k) for k in range(60)]
QUERY_IDS = [str(876540000 + k) for k in range(70)]


def identifiers_in(written: str) -> set[str]:
    """The invented commerce identifiers that stand whole in `written`: nine
    digits that are not a part of a longer number (a time in seconds, say)."""
    found = re.findall(r"(?<![0-9])(?<![0-9]\.)[0-9]{9}(?![0-9])", written)
    return set(found) & {*PRODUCT_IDS, *QUERY_IDS}


def invented_sets(tmp: Path):
    r = random.Random(5)
    stock = [f"wug{c}{d}" for c in "bcdfg" for d in "aeiou"]
    commerce = tmp / "commerce"
    commerce.mkdir()
    products = [[ident, f"{r.choice(stock)} {r.choice(stock)}", "Drimmel", "Sprindles",
                 " ".join(r.choice(stock) for _ in range(12)), ""] for ident in PRODUCT_IDS]
    queries = [[ident, f"{r.choice(stock)} {r.choice(stock)}", "x"] for ident in QUERY_IDS]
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


def invented_text(tmp: Path, stock: list[str]):
    """A text set in place of the repository's: (the judgments file, a `load_text`)."""
    r = random.Random(6)
    files = {f"zqx-note{k:02d}.md": (" ".join(r.choice(stock) for _ in range(9)) + "\n").encode("utf-8")
             for k in range(20)}
    asked = [{"id": f"zqx-text-{k}", "kind": r.choice(["word", "synonym"]), "right": r.choice(sorted(files)),
              "text": f"{r.choice(stock)} {r.choice(stock)}"} for k in range(30)]
    judgments = tmp / "judgments.json"
    judgments.write_text(json.dumps({"questions": [
        {"id": q["id"], "kind": q["kind"], "parts": [{"ranges": [{"path": q["right"], "start_line": 1,
                                                                   "end_line": 1}]}]} for q in asked]}),
        encoding="utf-8")

    def load_text(_path):
        return {"files": files, "sets": {"text-question": [
            {"id": q["id"], "text": q["text"],
             "judge": lambda row, right=q["right"]: (2 if row["path"] == right else None, "")} for q in asked]}}

    return judgments, load_text


class Command(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls.scratch.name).resolve()
        cls.commerce, cls.tamil, cls.stock = invented_sets(cls.tmp)
        judgments, load_text = invented_text(cls.tmp, cls.stock)
        cls.patch = mock.patch.object(script.lists, "load_text", load_text)
        cls.patch.start()
        cls.work = cls.tmp / "work"
        cls.base = ["--work", cls.work, "--commerce", cls.commerce, "--tamil", cls.tamil, "--judgments", judgments]
        cls.said = ""
        for name in ("text", "commerce", "tamil"):
            code, out, err = cls.call("prepare", *cls.base, "--set", name)
            assert code == 0, err

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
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
            code, out, err = self.call("choose", *self.base, "--part", 1, "--of", 2, "--processes", 1,
                                       "--out", results)
        self.assertEqual(code, 0, err)
        self.assertTrue(ranked and all(q[0] in "01234567" for q in ranked))
        code, _o, err = self.call("choose", *self.base, "--part", 1, "--of", 2, "--out", results)
        self.assertEqual(code, 1)
        self.assertIn("exists", err)
        code, _o, err = self.call("merge", "--parts", results, "--out", self.tmp / "early.json")
        self.assertEqual(code, 1)
        code, out, err = self.call("choose", *self.base, "--part", 2, "--of", 2, "--processes", 2, "--out", results)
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
        self.refusals_before_any_ranking(chosen, value)
        out_file = self.tmp / "judged.json"
        code, out, err = self.call("judge", *self.base, "--chosen", chosen, "--out", out_file, "--judging-run",
                                   "--processes", 2)
        self.assertEqual(code, 0, err)
        judged_run = json.loads(out_file.read_text())
        self.check_the_judging_run(judged_run, json.loads((self.tmp / "judged.json.records.json").read_text()),
                                   chosen)
        self.assertNotIn("published", json.dumps([judged_run, value]).lower())
        self.assertNotIn('"records"', out)
        with mock.patch.object(script, "evaluate", side_effect=AssertionError("ranked")):
            code, _o, err = self.call("judge", *self.base, "--chosen", chosen, "--out", out_file, "--judging-run")
        self.assertEqual(code, 1)
        self.assertIn("exists", err)
        self.nothing_of_the_sets()

    def refusals_before_any_ranking(self, chosen, value):
        def altered(name, change):
            other = json.loads(chosen.read_text())
            change(other)
            path = self.tmp / f"{name}.json"
            path.write_text(json.dumps(other), encoding="utf-8")
            return path

        for path, sets, what in (
                (altered("on-judging", lambda v: v.update(half="judging")), None, "choosing half"),
                (altered("no-half", lambda v: v.pop("half")), None, "choosing half"),
                (altered("two-sets", lambda v: v["sets"].pop("text")), None, "three sets"),
                (altered("no-d", lambda v: v["chosen"].pop("D")), None, "lacks a chosen setting"),
                (chosen, "commerce,tamil", "three sets")):
            more = [] if sets is None else ["--sets", sets]
            with mock.patch.object(script, "evaluate", side_effect=AssertionError("ranked")):
                code, _o, err = self.call("judge", *self.base, *more, "--chosen", path, "--out",
                                          self.tmp / "refused.json", "--judging-run")
            self.assertEqual(code, 1)
            self.assertIn(what, err)
        self.assertFalse((self.tmp / "refused.json").exists())

    def check_the_judging_run(self, run, kept, chosen):
        self.assertEqual(run["records"], kept["records"])
        self.assertEqual(run["settings_file_sha256"], script.hashlib.sha256(chosen.read_bytes()).hexdigest())
        judging, both = [], []
        for name, folder in (("text", None), ("commerce", self.commerce), ("tamil", self.tamil)):
            _files, questions = script.load_questions(name, folder, self.tmp / "judgments.json")
            judging += [q.q for q in questions if script.half_of(name, q.q) == "judging"]
            both += [q.q for q in questions]
        self.assertEqual(sorted(r["q"] for r in run["records"]), sorted(judging))
        self.assertEqual(sorted(r["q"] for r in kept["every_setting_on_the_judging_halves"]), sorted(judging))
        self.assertEqual(len(kept["own_words"]), len(both))
        for name in "AD":
            self.assertEqual(set(run["own_words_by_half"][name]), {"choosing", "judging"})
            self.assertEqual(run["candidates"][name]["own"], run["own_words_by_half"][name])
            self.assertIn(name, run["shown"]["price_of_the_fence"])
        self.assertEqual(run["lists_that_disagree_with_the_scoring"], 0)
        self.assertEqual(run["the_rival_that_is_the_mark"], "title-grouped")
        lists = run["shown"]["lists"]
        wanted = {"today", *(f"{n}{f}" for n in "AD" for f in ("", "-unfenced", "-alone", "-apart", "-place")),
                  *(f"RM3-{v} {w}" for v in script.RM3_VARIANTS for w in ("page", "chosen"))}
        self.assertEqual(set(lists), wanted)
        figures = {"ndcg10", "gain", "recall5", "recall10", "recall100", "mrr10", "unjudged10", "found10",
                   "found100", "up10", "up100", "pushed", "unanswered_with_results_only_through_the_layer"}
        for one in lists.values():
            self.assertEqual(set(one["by_set"]), set(SETS))
            self.assertEqual(set(one["over_the_sets"]), figures)
        self.assertEqual(set(run["shown"]["ties_of_a"]["text"]), {"used", "on_two_files"})
        self.assertEqual(set(run["shown"]["seconds"]["tamil"]), {"today", "layer_off", "A", "D"})
        self.assertIn("with_a_word_held_only_in_titles", run["shown"]["questions"]["text"])
        self.assertEqual(run["choices"], list(script.CHOICES))
        self.check_the_marks_stand_at_the_settings_file(run, kept, json.loads(chosen.read_text())["chosen"])
        changed = run["halves_changed_over"]
        self.assertTrue(changed["note"].startswith("Shown and never judged"))
        swapped = script.merge(kept["every_setting_on_the_judging_halves"], script.GRID)["chosen"]
        self.assertEqual(changed["settings"], {f: c["setting"] for f, c in swapped.items()})
        self.assertEqual(set(changed["on_the_other_halves"]), set(changed["settings"]))
        self.assertEqual(changed["questions_run"], len(both) - len(judging))
        self.assertNotEqual(len(both) - len(judging), len(judging))
        for name in "AD":
            self.assertAlmostEqual(run["shown"]["price_of_the_fence"][name],
                                   lists[f"{name}-unfenced"]["over_the_sets"]["gain"]
                                   - lists[name]["over_the_sets"]["gain"])

    def check_the_marks_stand_at_the_settings_file(self, run, kept, at_file):
        """Each mark's gain, worked again from the kept table of every setting at
        the settings of the choosing file (rulings 26 and 30)."""
        every = [r for r in kept["every_setting_on_the_judging_halves"] if r["answered"]]
        settings = script.settings_of(script.GRID)

        def gain_of(family, row, sets=SETS):
            at = settings[family].index(row)
            means = []
            for name in sets:
                gains = [r["values"][family][at] - r["today"] for r in every if r["set"] == name]
                means.append(math.fsum(gains) / len(gains))
            return math.fsum(means) / len(means)

        self.assertAlmostEqual(run["candidates"]["A"]["mean"], gain_of("A", at_file["A"]["setting"]))
        self.assertAlmostEqual(run["candidates"]["D"]["mean"], gain_of("D", at_file["D"]["setting"], ("text",)))
        for v in script.RM3_VARIANTS:
            reading = run["readings_of_rm3"][v]
            for label, row in ((script.PAGE_FORM_LABEL, script.PAGE_FORM),
                               (script.CHOSEN_LABEL, at_file[f"RM3-{v}"]["setting"])):
                self.assertAlmostEqual(reading["the three sets"][label]["mean"], gain_of(f"RM3-{v}", row))
                self.assertAlmostEqual(reading["the text set"][label]["mean"],
                                       gain_of(f"RM3-{v}", row, ("text",)))
                if v == script.MARK_VARIANT:
                    self.assertAlmostEqual(run["rm3"][label]["mean"], gain_of(f"RM3-{v}", row))
                    self.assertAlmostEqual(run["candidates"]["A"]["rm3"][label]["mean"],
                                           gain_of(f"RM3-{v}", row))
                    self.assertAlmostEqual(run["candidates"]["D"]["rm3"][label]["mean"],
                                           gain_of(f"RM3-{v}", row, ("text",)))

    def test_4_the_cost_of_learning_and_of_one_file(self):
        out_file = self.tmp / "cost.json"
        with mock.patch.object(script, "evaluate", side_effect=AssertionError("ranked")):
            code, _o, err = self.call("cost", "--work", self.work, "--set", "tamil", "--out", out_file)
        self.assertEqual(code, 0, err)
        value = json.loads(out_file.read_text())
        self.assertEqual((value["passages"], value["passages_after_adding_one_file"]), (30, 31))
        self.assertGreater(value["today"]["learn_peak_bytes"], 0)
        self.assertGreater(value["today"]["add_one_file_seconds"], 0)
        self.assertEqual(value["layer_adds"]["a_mark_of_8_bytes_each_would_be_bytes"], 240)
        self.assertEqual(value["layer_adds"]["learned"], 0)

    def nothing_of_the_sets(self):
        written = self.said + "".join(f.read_text() for f in self.tmp.glob("*.json") if f.name != "judgments.json") \
            + "".join(f.read_text() for f in (self.tmp / "results").glob("*.json"))
        for secret in [*self.stock, "zqx-", "drimmel", "product-", str(self.tmp)]:
            self.assertNotIn(secret, written.lower())
        self.assertEqual(identifiers_in(written), set())

    def test_3_places(self):
        for argv, what in (
                (("count", "--work", ROOT / "w", "--out", self.tmp / "c2.json"), "repository"),
                (("count", *self.base, "--out", ROOT / "c.json"), "repository"),
                (("count", *self.base, "--out", self.commerce / "c.json"), "set's folder"),
                (("prepare", *self.base, "--set", "tamil"), "exists")):
            code, _o, err = self.call(*argv)
            self.assertEqual(code, 1)
            self.assertIn(what, err)


# ================================================================ B, C and C0 (S8-T37)

def one_each(*texts, start=0):
    """One passage a file."""
    return [chunk(f"n{start + k:04d}", text) for k, text in enumerate(texts)]


def learned(chunks, width=1, labels=()):
    return script.learn_b(script.Model(chunks, labels), width)


def near(table, word, weight="count"):
    return [(t, round(square, 10)) for t, square, _two in table["tables"][weight].get(word, ())]


def handmade(entries, width=(1, 4)):
    """Tables as `learn_b` gives them, from {word: [(neighbour, cosine)]}."""
    table = {word: [[t, a * a, False] for t, a in found] for word, found in entries.items()}
    return {w: {"w": w, "dictionary": 100, "tables": {weight: table for weight in ("count", "ppmi")}} for w in width}


def pads_bc(count=30):
    return [chunk(f"y{k:04d}", f"yy{k}one yy{k}two") for k in range(count)]


def b_extras(chunks, question, tables, k=2, width=1, f=0.4, on="on"):
    """(model, {identifier: extra} of the registered guard, of the narrower one, the layer's figures)."""
    model = script.Model(chunks)
    today = model.today(question)
    cover, weights, holds = script.cover_of(model, today.words, today.groups)
    combo = (k, width, "count", f, on)
    out = script.layer_b(model, today, holds, weights, script.blocked_of(model, today, set()), tables, [combo])
    named = {model.ids[a]: v for a, v in out["x"][combo][0].items()}
    narrow = None if combo not in out["near"] else {model.ids[a]: v for a, v in out["near"][combo][0].items()}
    return model, named, narrow, {"read": out["read"][combo], "ties": out["ties"][combo], "weights": weights}


class Contexts(unittest.TestCase):
    """What B counts."""

    def count(self, chunks, width, word, side, neighbour):
        model = script.Model(chunks)
        words = sorted({w for c in chunks for w in core.tokenize(c["text"])}, key=lambda w: w.encode("utf-8"))
        rank = {w: n for n, w in enumerate(words)}
        counts, span = script.context_counts(script.ordered_of(model), width, set(rank.values()), rank)
        return counts.get(rank[word] * span + 2 * rank[neighbour] + (side == "R"), 0)

    def test_a_context_counts_once_for_a_file_however_often(self):
        chunks = one_each("plim aa plim aa plim aa", "plim aa zz", "plim bb")
        self.assertEqual(self.count(chunks, 1, "plim", "R", "aa"), 2)
        two_passages = [held("p1", "plim aa one", "a.md", 1), held("p2", "plim aa two", "a.md", 2),
                        held("p3", "plim aa three", "b.md", 1)]
        self.assertEqual(self.count(two_passages, 1, "plim", "R", "aa"), 2)

    def test_the_side_and_the_width(self):
        chunks = one_each("aa bb cc dd ee ff plim gg")
        self.assertEqual(self.count(chunks, 1, "plim", "L", "ff"), 1)
        self.assertEqual(self.count(chunks, 1, "plim", "R", "ff"), 0)
        self.assertEqual(self.count(chunks, 1, "plim", "R", "gg"), 1)
        self.assertEqual(self.count(chunks, 1, "plim", "L", "ee"), 0)
        self.assertEqual(self.count(chunks, 4, "plim", "L", "cc"), 1)
        self.assertEqual(self.count(chunks, 4, "plim", "L", "bb"), 0)

    def test_no_context_crosses_from_one_passage_into_the_next(self):
        chunks = [held("p1", "plim aa", "a.md", 1), held("p2", "bb cc", "a.md", 2)]
        self.assertEqual(self.count(chunks, 4, "plim", "R", "bb"), 0)

    def base(self):
        return one_each(*(f"{w} {n}" for w in ("plim", "vorn") for n in ("aa", "bb", "cc")),
                        "plim aa k1", "mm nn") + pads_bc()

    def test_a_copy_of_a_file_teaches_nothing_whichever_identifier_is_lower(self):
        before = learned(self.base())
        self.assertTrue(near(before, "plim"))
        for ident in ("0000", "zzzz"):
            self.assertEqual(learned(self.base() + [chunk(ident, "plim aa k1")]), before, ident)

    def test_the_same_words_in_another_order_are_another_text(self):
        chunks = self.base()
        self.assertEqual(self.count(chunks, 1, "plim", "R", "aa"), 2)
        self.assertEqual(self.count(chunks + [chunk("0000", "k1 plim aa")], 1, "plim", "R", "aa"), 3)

    def test_a_file_inside_another_files_set_adds_nothing(self):
        both = [held("d1", "plim aa one", "d.md", 1), held("d2", "plim aa two", "d.md", 2)]
        self.assertEqual(self.count(both + [chunk("e", "plim aa one")], 1, "plim", "R", "aa"), 1)

    def test_a_hidden_file_changes_no_neighbour(self):
        hidden = [chunk(f"h{k}", f"vorn zorch{k % 2} qq plim zorch", labels=("secret",)) for k in range(6)]
        seen = learned(self.base())
        self.assertEqual(learned(self.base() + hidden), seen)
        self.assertNotEqual(learned(self.base() + hidden, labels=("secret",)), seen)

    def test_the_same_files_in_another_order_give_the_same_table(self):
        chunks = self.base()
        other = list(chunks)
        random.Random(5).shuffle(other)
        for width in (1, 4):
            first, second = learned(chunks, width), learned(other, width)
            self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))
        self.assertEqual(json.dumps(script.learn_b(script.Model(chunks), 4, 3), sort_keys=True),
                         json.dumps(learned(chunks, 4), sort_keys=True))
        # six words equally alike: which 4 are kept may not hang on the order of the passages
        words = ["plim", "zeta", "beta", "gama", "delt", "kapp", "iota"]
        chunks = one_each(*(f"{w} {n} own{i}{w}" for w in words for i, n in enumerate(("aa", "bb", "cc")))) + pads_bc()
        for held_ in (chunks, list(reversed(chunks))):
            self.assertEqual([t for t, _ in near(learned(held_), "plim")], ["beta", "delt", "gama", "iota"])


class Limits(unittest.TestCase):
    def library(self, **held_by):
        """One passage a file, "<word> aa|bb ..." so that the words share contexts."""
        texts = []
        for word, files in held_by.items():
            texts += [f"{word} {'aa' if k % 2 else 'bb'} own{word}{k}" for k in range(files)]
        return one_each(*texts)

    def test_a_word_needs_3_files(self):
        table = learned(self.library(plim=3, vorn=3, quor=2) + pads_bc())
        self.assertEqual([t for t, _ in near(table, "plim")], ["vorn"])
        self.assertEqual(near(table, "quor"), [])

    def test_and_at_most_10_or_a_tenth_of_all(self):
        table = learned(self.library(plim=10, vorn=10, quor=11) + pads_bc())
        self.assertEqual([t for t, _ in near(table, "plim")], ["vorn"])
        self.assertEqual(near(table, "quor"), [])
        # 200 files: a tenth is 20
        table = learned(self.library(plim=20, vorn=20, quor=21) + pads_bc(139))
        self.assertEqual(table["files"], 200)
        self.assertEqual([t for t, _ in near(table, "plim")], ["vorn"])
        self.assertEqual(near(table, "quor"), [])

    def test_a_words_200_commonest_contexts(self):
        span = 1000
        counts = {code: 1 for code in range(201)}
        counts[200] = 2
        table, _skipped = script.cut_table(counts, span)
        codes = [c for c, _n in table[0]]
        self.assertEqual(len(codes), 200)
        self.assertEqual(codes, [*range(199), 200])         # the commonest, then the smallest

    def test_on_a_tie_the_smaller_neighbour_and_left_before_right(self):
        span = 1000
        counts = {code: 3 for code in range(199)}
        counts.update({402: 1, 401: 1, 400: 1})            # 400, 401: left and right of neighbour 200
        table, _skipped = script.cut_table(counts, span)
        self.assertEqual([c for c, _n in table[0]][-1], 400)

    def test_a_context_of_more_than_1000_words_is_skipped_before_the_200_are_taken(self):
        span = 10000
        counts = {u * span + 7: 5 for u in range(1001)}     # crowded: 1,001 words
        counts.update({u * span + 8: 5 for u in range(1000)})
        counts.update({code: 1 for code in range(100, 300)})   # word 0: 200 more
        table, skipped = script.cut_table(counts, span)
        self.assertEqual(skipped, 1)
        codes = [c for c, _n in table[0]]
        self.assertEqual(len(codes), 200)
        self.assertNotIn(7, codes)
        self.assertIn(8, codes)
        self.assertIn(298, codes)                           # taken in the place the crowded one left
        self.assertNotIn(1, table.get(1000, []))


class Likeness(unittest.TestCase):
    def test_the_cosine_by_hand(self):
        chunks = one_each("plim aa k1", "plim aa k2", "plim bb k3", "vorn aa k4", "vorn bb k5", "vorn cc k6") \
            + pads_bc()
        table = learned(chunks)
        # plim: R:aa 2, R:bb 1; vorn: R:aa 1, R:bb 1, R:cc 1
        self.assertEqual(dict(near(table, "plim"))["vorn"], round(9 / (5 * 3), 10))
        self.assertEqual(script.taken(table["tables"]["count"], "plim", 4, 0.8), [])
        self.assertEqual(len(script.taken(table["tables"]["count"], "plim", 4, 0.6)), 1)

    def test_one_context_in_common_is_not_enough(self):
        self.assertEqual(script.neighbours_of({0: [(1, 3), (2, 1)], 1: [(1, 3), (4, 1)]}, 1), [])
        found = script.neighbours_of({0: [(1, 3), (2, 1)], 1: [(1, 3), (2, 1)]}, 1)
        self.assertEqual(found, [(0, [(-1.0, 1)]), (1, [(-1.0, 0)])])

    def test_ppmi_by_hand_on_the_cut_table(self):
        table = {0: [(10, 2), (11, 1)], 1: [(10, 1), (11, 1), (12, 1)], 2: [(12, 5)]}
        got = script.weighed(table, "ppmi")
        self.assertEqual(got[0], [(10, math.log(22 / 9)), (11, math.log(11 / 6))])
        self.assertEqual(got[1], [(10, math.log(11 / 9)), (11, math.log(11 / 6))])   # 12 weighs nothing
        self.assertEqual(got[2], [(12, math.log(55 / 30))])
        self.assertIs(script.weighed(table, "count"), table)
        a, b = dict(got[0]), dict(got[1])
        dot = a[10] * b[10] + a[11] * b[11]
        expected = dot * dot / (math.fsum(v * v for v in a.values()) * math.fsum(v * v for v in b.values()))
        found = dict(script.neighbours_of(got, 1))
        self.assertAlmostEqual(-found[0][0][0], expected)

    def test_a_context_that_weighs_nothing_joins_nothing(self):
        # 0 and 1 share the contexts 10 and 12, but 12 weighs nothing in one of them
        table = {0: [(10, 2), (12, 1)], 1: [(10, 1), (11, 1), (12, 1)], 2: [(12, 5)]}
        self.assertTrue(script.neighbours_of(table, 1))
        self.assertEqual(script.neighbours_of(script.weighed(table, "ppmi"), 1), [])

    def test_k_f_and_the_tie_by_bytes(self):
        words = ["plim", "zeta", "beta", "älfa", "gama", "delt"]
        chunks = one_each(*(f"{w} {n} own{i}{w}" for i, n in enumerate(("aa", "bb", "cc")) for w in words)) + pads_bc()
        table = learned(list(reversed(chunks)))
        self.assertEqual([t for t, _ in near(table, "plim")], ["beta", "delt", "gama", "zeta"])   # älfa: C3 A4
        held_ = table["tables"]["count"]
        self.assertEqual([r[0] for r in script.taken(held_, "plim", 2, 0.4)], ["beta", "delt"])
        self.assertEqual(len(script.taken(held_, "plim", 4, 0.6)), 4)
        mixed = {"q": [["a", 0.36, False], ["b", 0.35, False], ["c", 0.16, False]]}
        self.assertEqual([r[0] for r in script.taken(mixed, "q", 4, 0.6)], ["a"])
        self.assertEqual([r[0] for r in script.taken(mixed, "q", 4, 0.4)], ["a", "b", "c"])

    def test_a_cosine_of_exactly_the_smallest_f_is_kept(self):
        a = [(1, 1), (2, 1), (3, 1), (4, 1), (5, 1)]
        b = [(1, 1), (2, 1), (6, 1), (7, 1), (8, 1)]
        found = dict(script.neighbours_of({0: a, 1: b}, 1))
        self.assertEqual(len(found[0]), 1)
        self.assertEqual(len(script.taken({"q": [["t", -found[0][0][0], False]]}, "q", 1, 0.4)), 1)

    def test_the_ties_taught_by_two_files(self):
        texts = ["plim aa plim bb", "vorn aa vorn bb", "plim cc", "plim dd", "vorn ee", "vorn ff"]
        table = learned(one_each(*texts) + pads_bc())
        self.assertEqual(table["tables"]["count"]["plim"], [["vorn", table["tables"]["count"]["plim"][0][1], True]])
        more = texts + ["plim aa xx", "plim gg"]
        table = learned(one_each(*more) + pads_bc())
        self.assertFalse(table["tables"]["count"]["plim"][0][2])


class Guard(unittest.TestCase):
    TIES = {"bank": [("shore", 0.8), ("lender", 0.7)]}

    def library(self):
        return [chunk("a", "river shore"), chunk("b", "shore leave"), chunk("c", "loan lender"),
                chunk("d", "river bank"), *pads_bc()]

    def test_river_bank_takes_shore_and_not_lender(self):
        model, extras, narrow, out = b_extras(self.library(), "river bank", handmade(self.TIES))
        self.assertEqual(set(extras), {"a", "b"})          # `shore leave` gains: the page's wide guard
        self.assertEqual(set(narrow), {"a"})               # the narrower one asks it of the passage
        self.assertEqual(out["read"], 1)                   # `shore`: one passage holds both; `lender`: none
        self.assertEqual(out["ties"], [1, 0])
        at = model.ids.index("a")
        self.assertAlmostEqual(extras["a"], out["weights"]["bank"] * min(1.0, 0.8 * model.part("shore", {})[at]))

    def test_a_question_of_one_word_gets_nothing(self):
        _m, extras, narrow, out = b_extras(self.library(), "bank", handmade(self.TIES))
        self.assertEqual((extras, narrow, out["read"]), ({}, {}, 0))
        _m, extras, narrow, _o = b_extras(self.library(), "bank", handmade(self.TIES), on="off")
        self.assertEqual((set(extras), narrow), ({"a", "b", "c"}, None))

    def test_within_w_word_places_on_either_side(self):
        for text, width, passes in (("river shore", 1, True), ("shore river", 1, True), ("river uu shore", 1, False),
                                    ("river u1 u2 u3 shore", 4, True), ("river u1 u2 u3 u4 shore", 4, False),
                                    ("shore u1 u2 u3 u4 river", 4, False)):
            chunks = [chunk("a", text), chunk("b", "shore leave"), chunk("d", "river bank"), *pads_bc()]
            _m, extras, _n, _o = b_extras(chunks, "river bank", handmade(self.TIES), width=width)
            self.assertEqual("b" in extras, passes, (text, width))

    def test_a_member_of_the_other_words_group_counts_as_the_word(self):
        chunks = [chunk("a", "river shore"), chunk("b", "shore leave"), chunk("d", "river bank"), *pads_bc()]
        _m, extras, narrow, _o = b_extras(chunks, "rivers bank", handmade(self.TIES))
        self.assertEqual(set(extras), {"a", "b"})
        self.assertEqual(set(narrow), {"a"})

    def read_at_most_50(self, near_at):
        """61 different texts hold both words; the one at place `near_at` holds them near."""
        chunks = [chunk(f"k{k:03d}", f"shore u{k}a u{k}b river" if k != near_at else f"river shore u{k}")
                  for k in range(61)]
        chunks += [chunk(f"s{k:03d}", f"shore only{k}") for k in range(100)]
        chunks += [chunk("zz", "river bank"), *pads_bc()]
        chunks += [chunk("k999", "shore u0a u0b river")]           # a copy: not another text
        model = script.Model(chunks)
        return script.guard(model, script.ordered_of(model), "shore", {"river"}, 1)

    def test_at_most_50_texts_are_read_and_the_guard_passes_only_on_one_read(self):
        sampled = {i * 61 // 50 for i in range(50)}
        unread = next(k for k in range(61) if k not in sampled)
        read = max(sampled)
        self.assertEqual(self.read_at_most_50(read), (True, 50))
        self.assertEqual(self.read_at_most_50(unread), (False, 50))
        self.assertEqual(self.read_at_most_50(-1), (False, 50))

    def test_a_hidden_file_passes_no_guard(self):
        chunks = [chunk("a", "river u1 u2 u3 u4 u5 shore"), chunk("h", "river shore", labels=("secret",)),
                  chunk("b", "shore leave"), chunk("d", "river bank"), *pads_bc()]
        _m, extras, _n, _o = b_extras(chunks, "river bank", handmade(self.TIES))
        self.assertEqual(extras, {})

    def test_no_word_of_the_question_stands_in_and_none_takes_its_place(self):
        ties = {"bank": [("river", 0.9), ("shore", 0.8)]}
        for k, wanted in ((1, set()), (2, {"a", "b"})):
            _m, extras, _n, _o = b_extras(self.library(), "river bank", handmade(ties), k=k, on="off")
            self.assertEqual(set(extras), wanted, k)
        _m, extras, _n, _o = b_extras(self.library(), "river bank", handmade({"bank": [("rivers", 0.9)]}), on="off")
        self.assertEqual(extras, {})

    def test_a_word_brings_the_neighbours_of_its_own_form_alone(self):
        ties = handmade({"bank": [("shore", 0.8)]})
        _m, extras, _n, _o = b_extras(self.library(), "river banks", ties, on="off")
        self.assertEqual(extras, {})
        _m, extras, _n, _o = b_extras(self.library(), "river bank", ties, on="off")
        self.assertTrue(extras)

    def test_the_best_stand_in_and_never_the_sum(self):
        chunks = [chunk("a", "shore lender"), chunk("d", "river bank"), *pads_bc()]
        model, extras, _n, out = b_extras(chunks, "bank", handmade(self.TIES), on="off")
        at = model.ids.index("a")
        parts = (0.8 * model.part("shore", {})[at], 0.7 * model.part("lender", {})[at])
        self.assertGreater(sum(parts), 1.0)
        self.assertLess(max(parts), 1.0)
        self.assertAlmostEqual(extras["a"], out["weights"]["bank"] * max(parts))

    def test_nothing_gains_that_lacks_a_word_with_a_digit(self):
        chunks = [chunk("a", "vorn alfa"), chunk("b", "vorn 12"), chunk("c", "plim 12"),
                  chunk("e", "plimst 12"), chunk("f", "plimst"), *pads_bc()]
        _m, extras, narrow, _o = b_extras(chunks, "plim 12", handmade({"plim": [("vorn", 0.9)]}), on="off")
        self.assertEqual(set(extras), {"b"})
        model = script.Model(chunks)
        today = model.today("plim 12")
        cover, weights, holds = script.cover_of(model, today.words, today.groups)
        blocked = script.blocked_of(model, today, set())
        found = script.layer_c(model, today, holds, weights, blocked, (), with_c=False)["x"][0][0]
        self.assertEqual([model.ids[a] for a in found], ["e"])


class Narrower(unittest.TestCase):
    def test_the_narrower_guard_is_worked_on_the_same_extras_and_never_adds_one(self):
        r = random.Random(2)
        words = ["river", "bank", "shore", "leave", "lender", "loan", "uu", "vv"]
        ties = handmade({"bank": [("shore", 0.8), ("lender", 0.7)], "river": [("loan", 0.6)]})
        for _ in range(200):
            chunks = [chunk(f"p{k}", " ".join(r.choice(words) for _ in range(5))) for k in range(8)]
            _m, extras, narrow, _o = b_extras(chunks, "river bank", ties, width=1)
            self.assertLessEqual(set(narrow), set(extras))
            for ident, value in narrow.items():
                self.assertLessEqual(value, extras[ident] + 1e-12)


class Spelling(unittest.TestCase):
    """C's three conditions and C0."""

    def test_the_same_beginning(self):
        self.assertTrue(script.same_beginning("international", "internal"))
        self.assertTrue(script.same_beginning("abcxx", "abcyyyyyy"))       # 3 of 5
        self.assertFalse(script.same_beginning("abcxxx", "abcyyyy"))       # 3 of 6
        self.assertFalse(script.same_beginning("abx", "aby"))
        self.assertFalse(script.same_beginning("ab", "ab"))

    def test_a_letter_is_what_a_reader_sees_with_its_marks(self):
        self.assertEqual(script.letters("கீதம்"), ["கீ", "த", "ம்"])
        self.assertEqual(script.letters("a\u200db"), ["a\u200d", "b"])
        # four characters are the same, but two letters
        self.assertFalse(script.same_beginning("பாடலை", "பாடல்"))
        self.assertTrue(script.same_beginning("பாடகர்", "பாடகன்"))

    def test_the_10_in_most_passages_ties_by_bytes(self):
        words = [f"plimma{c}" for c in "abcdefghijkl"]
        texts = [w for w in words] + [words[11]] * 2 + [words[10]]
        model = script.Model(one_each(*texts, "plimmax other") + pads_bc())
        found, looked = script.spelled_alike(model, "plimmax", {"plimmax"})
        self.assertEqual(looked, 13)
        self.assertEqual(found, [words[11], words[10], *words[:8]])

    def company_of_two(self):
        """`international` and `internal` both stand beside `report` and `board`."""
        texts = [f"{w} {beside} f{w}{k}" for w in ("international", "internal") for k, beside in
                 enumerate(("report board", "report board", "report board"))]
        return one_each(*texts) + pads_bc()

    def layers(self, chunks, question, hs=(1, 3)):
        model = script.Model(chunks)
        today = model.today(question)
        cover, weights, holds = script.cover_of(model, today.words, today.groups)
        out = script.layer_c(model, today, holds, weights, script.blocked_of(model, today, set()), hs)
        return model, {h: {model.ids[a] for a in out["x"][h][0]} for h in (0, *hs)}, out, weights

    def test_c_on_international_and_internal(self):
        model, found, out, weights = self.layers(self.company_of_two(), "international")
        theirs = {model.ids[a] for a, _f in model.post["internal"]}
        self.assertEqual(found[0], theirs)          # C0: the beginning alone
        self.assertEqual(found[1], theirs)          # two shared: `report`, `board`
        self.assertEqual(found[3], set())
        self.assertEqual(out["ties"], {0: [1, 0], 1: [1, 0], 3: [0, 0]})
        self.assertEqual(out["read"], 6)            # 3 passages for each word
        at = next(a for a, _f in model.post["internal"])
        self.assertAlmostEqual(out["x"][1][0][at], weights["international"] * min(1.0, model.part("internal", {})[at]))

    def test_c0_is_the_same_without_the_third_condition_and_reads_nothing(self):
        chunks = one_each("international aa", "international bb", "internal cc", "internal dd") + pads_bc()
        _m, found, out, _w = self.layers(chunks, "international", (1,))
        self.assertTrue(found[0])
        self.assertEqual(found[1], set())
        model = script.Model(chunks)
        today = model.today("international")
        cover, weights, holds = script.cover_of(model, today.words, today.groups)
        alone = script.layer_c(model, today, holds, weights, set(), (), with_c=False)
        self.assertEqual((alone["read"], alone["x"][0]), (0, out["x"][0]))

    def test_one_group_and_the_words_of_the_question_do_not_stand_in(self):
        chunks = one_each("plimber one", "plimbers two", "plimbing three") + pads_bc()
        model, found, _o, _w = self.layers(chunks, "plimber", ())
        self.assertEqual({model.chunks[model.ids.index(i)]["text"] for i in found[0]}, {"plimbing three"})
        model, found, _o, _w = self.layers(chunks, "plimber plimbing", ())
        self.assertEqual(found[0], set())

    def test_the_20_strongest_and_both_words_left_out(self):
        chunks = one_each("internationa one", "internal two") + pads_bc()
        lead = [f"w{k:02d}" for k in range(19)]

        def company(model, word, groups, leave, size):
            if word == "internal":
                return lead + ["shared_at_20", "shared_at_21"], 2
            return ["internal", *lead, "shared_at_20", "shared_at_21"], 1

        def shared(at_least):
            with mock.patch.object(script, "company", company):
                _m, found, _o, _w = self.layers(chunks, "internationa", (at_least,))
            return bool(found[at_least])

        self.assertTrue(shared(20))            # `internal` left out, the 20th of q's is the 20th of t's
        self.assertFalse(shared(21))           # the 21st of either is not looked at

    def test_the_strongest_are_by_the_share_and_not_by_share_times_weight(self):
        held_ = ([f"plim common rare q{k}u" for k in range(8)] + ["plim common q8u", "plim q9u"]
                 + [f"common c{k}u" for k in range(81)])
        model = script.Model(one_each(*held_) + pads_bc(900))
        found, read = script.company(model, "plim", {}, {"plim"}, 200)
        self.assertEqual((found, read), (["common", "rare"], 10))
        ranked, _ = script.stand_ins(model, "plim", {}, {"plim"}, (2,), ("share",))
        self.assertEqual([t for _v, t, _a, _n in ranked[2, "share"]], ["rare", "common"])

    def test_50_passages_hold_the_stand_in_itself(self):
        chunks = [chunk(f"q{k:03d}", f"plimmat aa q{k}u") for k in range(3)]
        chunks += [chunk(f"t{k:03d}", f"plimmer aa t{k}u") for k in range(60)]
        chunks += [chunk(f"v{k:03d}", f"plimmers v{k}u") for k in range(70)]
        _m, _f, out, _w = self.layers(chunks + pads_bc(1000), "plimmat", (1,))
        # 3 of the question's word; 50 of each of the two beginnings, each for itself
        self.assertEqual(out["read"], 3 + 50 + 50)


class FenceBC(unittest.TestCase):
    def test_no_passage_inside_moves_under_b_or_c(self):
        r = random.Random(12)
        words = ["river", "bank", "shore", "banker", "riverine", "shores", "lender", "loan", "uu", "vv"]
        tables = handmade({"bank": [("shore", 0.9), ("lender", 0.8)], "river": [("loan", 0.7), ("uu", 0.5)]})
        moved = 0
        for _ in range(150):
            chunks = [chunk(f"p{k:02d}", " ".join(r.choice(words) for _ in range(r.randint(1, 5))))
                      for k in range(12)]
            model = script.Model(chunks)
            today = model.today("river bank")
            for name, setting in (("B", {"K": 2, "w": 1, "weight": "count", "f": 0.4, "guard": "on"}),
                                  ("B", {"K": 4, "w": 4, "weight": "ppmi", "f": 0.4, "guard": "off"}),
                                  ("C", {"h": 1}), ("C0", {})):
                for c in (1.0, 0.5):
                    cover, _b, x, _e, _n, _c = script.extras_bc(model, today, name, setting, tables)
                    inside = script.inside_of(cover, c)
                    # extras far above any score: the fence holds whatever they are
                    full = script.joined_full(today.order, today.scores, model.ids,
                                              {a: 50.0 * v for a, v in x.items()}, inside)
                    moved += full != today.order
                    for n, at in enumerate(today.order):
                        if at in inside:
                            self.assertEqual(full[n], at)
        self.assertGreater(moved, 50)


class Grid(unittest.TestCase):
    def test_the_settings_of_the_page(self):
        rows = script.settings_bc(script.GRID_BC)
        self.assertEqual({k: len(rows[k]) for k in ("B", "C", "C0", "B-near", "B-unfenced")},
                         {"B": 288, "C": 18, "C0": 9, "B-near": 144, "B-unfenced": 96})
        self.assertEqual(rows["B"][0], {"lambda": 0.3, "K": 2, "w": 1, "weight": "count", "f": 0.4, "guard": "on",
                                        "c": 1.0})

    def library(self):
        r = random.Random(21)
        stock = ["river", "bank", "shore", "banks", "bankside", "leave", "loan", "lender", "flood", "boat", "mill"]
        return [chunk(f"p{k:02d}", " ".join(r.choice(stock) for _ in range(6))) for k in range(40)] + pads_bc()

    def test_every_setting_is_the_list_of_its_own_setting(self):
        chunks = self.library()
        model = script.Model(chunks)
        tables = {w: script.learn_b(model, w) for w in (1, 4)}
        question = script.Question("tamil", "q", "river bank",
                                   lambda row: (2 if "shore" in row["content"] else None, ""))
        question.mark(script.judge_rows(model))
        record = script.evaluate_bc(model, question, script.GRID_BC, tables)
        settings = script.settings_bc(script.GRID_BC)
        self.assertTrue(all(v is not None for family in record["values"].values() for v in family))
        r = random.Random(4)
        for family in ("B", "C", "C0", "B-near"):
            for n in r.sample(range(len(settings[family])), 9):
                setting = settings[family][n]
                today = model.today(question.text)
                name = "B" if family == "B-near" else family
                cover, _b, x, _e, near_, _c = script.extras_bc(model, today, name, setting, tables)
                x = near_[0] if family == "B-near" else x
                listed = script.joined_full(today.order, today.scores, model.ids,
                                            {a: setting["lambda"] * v for a, v in x.items()},
                                            script.inside_of(cover, setting["c"]))[:10]
                self.assertEqual(record["values"][family][n], script.ndcg(listed, question.worth), (family, setting))

    def test_the_long_lists_begin_as_the_ten_and_the_times(self):
        model = script.Model(self.library())
        tables = {w: script.learn_b(model, w) for w in (1, 4)}
        question = script.Question("tamil", "q", "river bank", lambda row: (2 if "shore" in row["content"] else None,
                                                                          ""))
        question.mark(script.judge_rows(model))
        chosen = CHOSEN_BC
        grid = script.judge_grid_bc(chosen)
        record = script.evaluate_bc(model, question, grid, tables)
        record["shown"], _t = script.shown_record_bc(model, question, chosen, tables)
        self.assertEqual(script.disagreements_bc(record, grid), 0)
        self.assertIn("B-near", record["shown"])
        record["shown"]["C0-alone"]["ndcg10"] += 0.25
        self.assertEqual(script.disagreements_bc(record, grid), 1)


CHOSEN_BC = {"B": {"setting": {"lambda": 0.5, "K": 2, "w": 1, "weight": "count", "f": 0.4, "guard": "on", "c": 0.75}},
             "C": {"setting": {"lambda": 0.5, "h": 1, "c": 0.75}},
             "C0": {"setting": {"lambda": 0.5, "c": 0.75}}}


def judged_bc(b=None, c=None, c0=None, page=None, chosen_rm3=None, reads=None, own=None, shares=None, near_=None):
    """`marks_bc` on invented results; as `judged`, today 0.5 everywhere."""
    def of(value, name, k):
        value = 0.0 if value is None else value
        value = value.get(name, 0.0) if isinstance(value, dict) else value
        return value[k] if isinstance(value, list) else value

    sizes = {name: 20 for name in SETS}
    for value in (b, c, c0, page, chosen_rm3):
        if isinstance(value, dict):
            sizes.update({name: len(v) for name, v in value.items() if isinstance(v, list)})
    records, first = [], {}
    for name in SETS:
        for k in range(sizes[name]):
            key = (name, f"{name}{k}")
            first[key] = {"answered": True, "today": 0.5,
                          "rm3": {script.PAGE_FORM_LABEL: 0.5 + of(page, name, k),
                                  script.CHOSEN_LABEL: 0.5 + of(chosen_rm3, name, k)}}
            read = 0 if reads is None else reads[len(records)]
            records.append({"set": name, "q": key[1], "answered": True, "today": 0.5,
                            "read": {"B|2|1|count|0.4|on": read, "C": read}, "looked": [],
                            "values": {"B": [0.5 + of(b, name, k)], "C": [0.5 + of(c, name, k)],
                                       "C0": [0.5 + of(c0, name, k)], "B-near": [0.5 + of(near_, name, k)]}})
    clean = {half: dict(CLEAN) for half in ("choosing", "judging")}
    own = {name: (own or {}).get(name, clean) for name in script.SECOND}
    shares = shares or {name: {"of_reference": 0.01, "of_engine": 0.02} for name in SETS}
    return script.marks_bc(records, first, own, shares)


def marks_of(name, **given):
    return judged_bc(**given)["candidates"][name]["marks"]


class MarksBC(unittest.TestCase):
    def test_the_gain_and_no_set_below(self):
        for name, key in (("B", "b"), ("C", "c")):
            self.assertTrue(marks_of(name, **{key: 0.01})["gain"])
            self.assertFalse(marks_of(name, **{key: 0.0099})["gain"])
            self.assertTrue(marks_of(name, **{key: {"text": 0.04, "commerce": 0.04, "tamil": -0.005}})["gain"])
            self.assertFalse(marks_of(name, **{key: {"text": 0.04, "commerce": 0.04, "tamil": -0.006}})["gain"])
        swung = {name: [0.2] * 6 + [-0.17] * 6 for name in SETS}
        self.assertFalse(marks_of("B", b=swung)["gain"])

    def test_more_than_both_forms_of_rm3(self):
        self.assertTrue(marks_of("B", b=0.03, page=0.01, chosen_rm3=0.02)["against_rival"])
        for page, chosen in ((0.03, 0.0), (0.0, 0.03), (0.04, 0.01), (0.01, 0.04)):
            self.assertFalse(marks_of("B", b=0.03, page=page, chosen_rm3=chosen)["against_rival"], (page, chosen))

    def test_c_is_held_against_c0(self):
        self.assertTrue(marks_of("C", c=0.03, c0=0.02)["against_c0"])
        self.assertFalse(marks_of("C", c=0.03, c0=0.03)["against_c0"])
        self.assertFalse(marks_of("C", c=0.02, c0=0.03)["against_c0"])
        self.assertNotIn("against_c0", marks_of("B", b=0.03))

    def test_the_narrower_guard_reaches_no_mark(self):
        a, b = judged_bc(b=0.02, near_=0.0), judged_bc(b=0.02, near_=0.4)
        self.assertEqual(a, b)

    def test_a_breach_on_either_half_fails_its_mark(self):
        for half in ("choosing", "judging"):
            for count, mark in (("right_lost_a_place", "own_words"), ("lost_complete", "own_words"),
                                ("gained_though_blocked", "never_widened")):
                broken = {"choosing": dict(CLEAN), "judging": dict(CLEAN)}
                broken[half][count] = 1
                for name in script.SECOND:
                    found = marks_of(name, own={name: broken})
                    self.assertEqual((found["own_words"], found["never_widened"]),
                                     (mark != "own_words", mark != "never_widened"), (name, half, count))

    def harm(self, rises, falls, lost=0, size=99):
        text = [0.4] * rises + [-0.4] * falls + [-0.5] * lost
        flat = {"text": text + [0.0] * (size - len(text)), "commerce": [0.0] * size, "tamil": [0.0] * size}
        return marks_of("B", b=flat)["harm"]

    def test_the_harm(self):
        self.assertTrue(self.harm(10, 5))
        self.assertFalse(self.harm(11, 6))
        self.assertTrue(self.harm(20, 0, lost=2))
        self.assertFalse(self.harm(20, 0, lost=3))

    def test_the_work_is_600_passages_for_19_in_20(self):
        flat = {name: [0.0] * n for name, n in (("text", 40), ("commerce", 30), ("tamil", 30))}
        for name in ("B", "C"):
            self.assertTrue(marks_of(name, b=flat, reads=[600] * 95 + [601] * 5)["work"])
            self.assertFalse(marks_of(name, b=flat, reads=[600] * 94 + [601] * 6)["work"])
        self.assertTrue(marks_of("C0", b=flat, reads=[900] * 100)["work"])

    def test_the_bytes(self):
        def shares(reference, engine):
            return {name: {"of_reference": reference if name == "text" else 0.0,
                           "of_engine": engine if name == "text" else 0.0} for name in SETS}
        self.assertIs(marks_of("B", shares=shares(0.05, 0.05))["bytes"], True)
        self.assertIs(marks_of("B", shares=shares(0.051, 0.06))["bytes"], False)
        self.assertEqual(marks_of("B", shares=shares(0.04, 0.06))["bytes"], script.UNRULED)
        self.assertIs(marks_of("C", shares=shares(0.9, 0.9))["bytes"], True)
        none = {name: {"of_reference": 0.04, "of_engine": None} for name in SETS}
        self.assertIs(marks_of("B", shares=none)["bytes"], True)

    def test_the_bytes_of_a_table(self):
        held_ = {1: {"w": 1, "dictionary": 10, "tables": {"count": {"a": [["b", 0.5, False], ["c", 0.2, False]],
                                                                     "b": [["a", 0.5, False]]}}}}
        setting = {"w": 1, "weight": "count", "K": 4, "f": 0.6}
        self.assertEqual(script.table_bytes(held_, setting), 5 * 2 + 4 * 11)
        self.assertEqual(script.table_bytes(held_, {**setting, "f": 0.4}), 5 * 3 + 4 * 11)
        self.assertEqual(script.table_bytes(held_, {**setting, "f": 0.4, "K": 1}), 5 * 2 + 4 * 11)


class FirstRecords(unittest.TestCase):
    def write(self, folder, value):
        path = Path(folder) / "records.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        return path, script.hashlib.sha256(path.read_bytes()).hexdigest()

    def value(self, a=0.1, today=0.5, grouped=(0.6, 0.7)):
        return {"records": [{"set": "tamil", "q": "ab", "answered": True, "today": today,
                             "values": {"A": [a], "D": [a], "RM3-title-grouped": list(grouped),
                                        "RM3-words-raw": [0.0, 0.0]}}]}

    def test_the_digest(self):
        self.assertEqual(script.FIRST_RECORDS[:8], "1d58ed49")
        self.assertEqual(len(script.FIRST_RECORDS), 64)
        with tempfile.TemporaryDirectory() as scratch:
            path, digest = self.write(scratch, self.value())
            with self.assertRaises(script.Refused):
                script.first_records(path)
            with mock.patch.object(script, "FIRST_RECORDS", digest):
                found = script.first_records(path)
        self.assertEqual(found, {("tamil", "ab"): {"answered": True, "today": 0.5, "rm3": {
            script.PAGE_FORM_LABEL: 0.6, script.CHOSEN_LABEL: 0.7}}})

    def test_nothing_else_is_taken_and_one_row_serves_both(self):
        with tempfile.TemporaryDirectory() as scratch:
            path, digest = self.write(scratch, self.value(a=0.9, grouped=(0.6,)))
            with mock.patch.object(script, "FIRST_RECORDS", digest):
                found = script.first_records(path)
        self.assertEqual(set(found["tamil", "ab"]), {"answered", "today", "rm3"})
        self.assertEqual(set(found["tamil", "ab"]["rm3"].values()), {0.6})

    def test_today_worked_anew_must_be_the_first_runs(self):
        first = {("tamil", "ab"): {"answered": True, "today": 0.5}, ("text", "cd"): {"answered": False,
                                                                                  "today": None}}
        records = [{"set": "tamil", "q": "ab", "answered": True, "today": 0.5},
                   {"set": "text", "q": "cd", "answered": False, "today": None}]
        script.check_today(records, first)
        for wrong in ([records[0]], records + [dict(records[0], q="ee")], records + [records[0]],
                      [dict(records[0], today=0.5000001), records[1]]):
            with self.assertRaises(script.Refused):
                script.check_today(wrong, first)


class CountLineB(unittest.TestCase):
    def test_what_b_can_hope_for(self):
        def figures_of(chunks, question="plim"):
            model = script.Model(chunks)
            q = script.Question("tamil", "q", question, lambda row: (2 if row["path"] == "r.md" else None, ""))
            q.mark(script.judge_rows(model))
            return script.count_question(model, q)

        right = chunk("r", "glarn zorch")
        three = one_each("plim aa", "plim bb", "plim cc") + [right]
        self.assertEqual(figures_of(three)["b_can_hope"], True)
        self.assertEqual(figures_of(three)["b_can_hope_own_form"], True)
        self.assertEqual(figures_of(three[1:])["b_can_hope"], False)
        copies = one_each("plim aa", "plim aa", "plim bb") + [right]
        self.assertEqual(figures_of(copies)["b_can_hope"], False)
        orders = one_each("plim aa", "aa plim", "plim bb") + [right]
        self.assertEqual(figures_of(orders)["b_can_hope"], True)
        grouped = one_each("plim aa", "plims bb", "plims cc") + [right]
        self.assertEqual((figures_of(grouped)["b_can_hope"], figures_of(grouped)["b_can_hope_own_form"]),
                         (True, False))


class CommandBC(unittest.TestCase):
    """learn, choose-bc, merge-bc, judge-bc and cost on invented sets."""

    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls.scratch.name).resolve()
        cls.commerce, cls.tamil, cls.stock = invented_sets(cls.tmp)
        cls.judgments, load_text = invented_text(cls.tmp, cls.stock)
        cls.patch = mock.patch.object(script.lists, "load_text", load_text)
        cls.patch.start()
        cls.work, cls.tables = cls.tmp / "work", cls.tmp / "tables"
        cls.base = ["--work", cls.work, "--commerce", cls.commerce, "--tamil", cls.tamil, "--judgments", cls.judgments]
        cls.said = ""
        for name in SETS:
            code, _o, err = cls.call("prepare", *cls.base, "--set", name)
            assert code == 0, err
            for width in (1, 4):
                code, _o, err = cls.call("learn", "--work", cls.work, "--set", name, "--w", width, "--processes", 2,
                                         "--out", cls.tables / f"b-{name}-w{width}.json")
                assert code == 0, err

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        cls.scratch.cleanup()

    call = classmethod(Command.call.__func__)

    def first_run(self):
        """The first run's records, made up for the invented sets."""
        records = []
        for name, folder in (("text", None), ("commerce", self.commerce), ("tamil", self.tamil)):
            _files, questions = script.load_questions(name, folder, self.judgments)
            _index, model = script.load_model(self.work, name)
            rows = script.judge_rows(model)
            for q in questions:
                if script.half_of(name, q.q) != "judging":
                    continue
                q.mark(rows)
                today = model.today(q.text)
                value = script.ndcg(today.order, q.worth) if q.worth else None
                records.append({"set": name, "q": q.q, "answered": bool(q.worth), "today": value,
                                "values": {"A": [0.25], "D": [0.25], "RM3-title-grouped": [value or 0.0] * 2}})
        path = self.tmp / "first.json"
        path.write_text(json.dumps({"records": records}), encoding="utf-8")
        return path, records

    def test_the_whole_way(self):
        parts = self.tmp / "parts"
        for part in (1, 2):
            code, _o, err = self.call("choose-bc", *self.base, "--tables", self.tables, "--part", part, "--of", 2,
                                      "--processes", 2, "--out", parts)
            self.assertEqual(code, 0, err)
        for part in (1, 2):
            value = json.loads((parts / f"choose-bc-{part}-of-2.json").read_text())
            self.assertTrue(all(r["q"][0] in "01234567" for r in value["records"]))
        chosen = self.tmp / "chosen-bc.json"
        code, _o, err = self.call("merge-bc", "--parts", parts, "--out", chosen)
        self.assertEqual(code, 0, err)
        value = json.loads(chosen.read_text())
        self.assertEqual({k: len(value["every"][k]) for k in ("B", "C", "C0")}, {"B": 288, "C": 18, "C0": 9})
        self.assertEqual(set(value["chosen"]), {"B", "C", "C0"})
        self.assertEqual(len(value["tables"]), 6)
        for family in ("B", "C", "C0"):
            self.assertIn(value["chosen"][family]["setting"]["c"], (1.0, 0.75, 0.5))

        first, records = self.first_run()
        digest = script.hashlib.sha256(first.read_bytes()).hexdigest()
        out = self.tmp / "judged.json"
        judge = ["judge-bc", *self.base, "--tables", self.tables, "--chosen", chosen, "--first", first, "--out", out]

        def refused(argv, what):
            with mock.patch.object(script, "evaluate_bc", side_effect=AssertionError("ranked")):
                code, _o, err = self.call(*argv)
            self.assertEqual(code, 1)
            self.assertIn(what, err)

        with mock.patch.object(script, "FIRST_RECORDS", digest):
            refused(judge, "--judging-run")
            refused(["choose-bc", *self.base, "--tables", self.tables, "--part", 1, "--of", 1, "--half", "judging",
                     "--out", self.tmp / "j"], "--judging-run")
            altered = self.tmp / "altered.json"
            altered.write_text(json.dumps({**value, "half": "judging"}), encoding="utf-8")
            refused([*judge[:-5], altered, "--first", first, "--out", out, "--judging-run"], "choosing half")
            other = self.tmp / "other-tables.json"
            other.write_text(json.dumps({**value, "tables": {}}), encoding="utf-8")
            refused([*judge[:-5], other, "--first", first, "--out", out, "--judging-run"], "tables")
        refused([*judge, "--judging-run"], "another digest")        # the real digest
        self.assertFalse(out.exists())

        moved = json.loads(first.read_text())
        next(r for r in moved["records"] if r["answered"])["today"] += 0.001
        changed = self.tmp / "moved.json"
        changed.write_text(json.dumps(moved), encoding="utf-8")
        with mock.patch.object(script, "FIRST_RECORDS", script.hashlib.sha256(changed.read_bytes()).hexdigest()):
            code, _o, err = self.call(*judge[:-3], changed, "--out", self.tmp / "stopped.json", "--judging-run",
                                      "--processes", 1)
        self.assertEqual(code, 1)
        self.assertIn("no mark is written", err)
        self.assertTrue((self.tmp / "stopped.json.records.json").exists())
        self.assertFalse((self.tmp / "stopped.json.marks.json").exists())
        self.assertFalse((self.tmp / "stopped.json").exists())

        with mock.patch.object(script, "FIRST_RECORDS", digest):
            code, printed, err = self.call(*judge, "--judging-run", "--processes", 2)
        self.assertEqual(code, 0, err)
        run = json.loads(out.read_text())
        kept = json.loads((self.tmp / "judged.json.records.json").read_text())
        marks = json.loads((self.tmp / "judged.json.marks.json").read_text())
        self.assertEqual(run["records"], kept["records"])
        self.assertEqual(run["candidates"], marks["candidates"])
        self.assertEqual(sorted(r["q"] for r in run["records"]), sorted(r["q"] for r in records))
        self.assertNotIn('"records"', printed)
        self.assertEqual(run["lists_that_disagree_with_the_scoring"], 0)
        self.assertEqual(set(run["candidates"]), {"B", "C", "C0"})
        for name in ("B", "C", "C0"):
            self.assertEqual(set(run["own_words_by_half"][name]), {"choosing", "judging"})
            answered = [r for r in run["records"] if r["answered"]]
            by = [math.fsum(r["values"][name][0] - r["today"] for r in answered if r["set"] == s)
                  / sum(1 for r in answered if r["set"] == s) for s in SETS]
            self.assertAlmostEqual(run["candidates"][name]["mean"], math.fsum(by) / 3)
            for form in ("", "-unfenced", "-alone", "-apart", "-place"):
                self.assertIn(name + form, run["shown"]["lists"])
        self.assertEqual(run["table_bytes"]["tamil"]["of_engine"], None)
        self.assertEqual(run["first_records_sha256"], digest)
        self.assertTrue(run["halves_changed_over"]["note"].startswith("Shown and never judged"))
        self.assertTrue((self.tmp / "judged.json.every-setting.json").exists())
        with mock.patch.object(script, "FIRST_RECORDS", digest):
            refused([*judge, "--judging-run"], "exists")
        written = self.said + "".join(f.read_text() for f in [chosen, out, *parts.glob("*.json"),
                                                              *self.tmp.glob("judged.json.*")])
        for secret in [*self.stock, "zqx-", "drimmel", "product-", str(self.tmp)]:
            self.assertNotIn(secret, written.lower())
        self.assertEqual(identifiers_in(written), set())

    def test_parts_made_with_other_tables_or_of_another_half_are_refused(self):
        parts = self.tmp / "parts-to-alter"
        for part in (1, 2):
            code, _o, err = self.call("choose-bc", *self.base, "--tables", self.tables, "--part", part, "--of", 2,
                                      "--processes", 2, "--out", parts)
            self.assertEqual(code, 0, err)
        code, _o, err = self.call("merge-bc", "--parts", parts, "--out", self.tmp / "as-made.json")
        self.assertEqual(code, 0, err)
        for name, key, other in (("other-tables", "tables", {}), ("other-half", "half", "judging")):
            folder = self.tmp / name
            folder.mkdir()
            for part in (1, 2):
                value = json.loads((parts / f"choose-bc-{part}-of-2.json").read_text())
                if part == 2:
                    value[key] = other
                (folder / f"choose-bc-{part}-of-2.json").write_text(json.dumps(value), encoding="utf-8")
            code, _o, err = self.call("merge-bc", "--parts", folder, "--out", self.tmp / f"{name}.json")
            self.assertEqual(code, 1, name)
            self.assertIn("not one whole run", err)
            self.assertFalse((self.tmp / f"{name}.json").exists())

    def test_the_cost_holds_b(self):
        out_file = self.tmp / "cost.json"
        code, _o, err = self.call("cost", "--work", self.work, "--set", "tamil", "--out", out_file)
        self.assertEqual(code, 0, err)
        value = json.loads(out_file.read_text())["B"]
        self.assertEqual(set(value["by_width"]), {"1", "4"})
        self.assertGreater(value["by_width"]["1"]["add_one_file_seconds"], 0)
        self.assertGreater(value["peak_resident_bytes"], 1000000)


# ---- the faults the Test found no test for (S8-T37 ruling 20)

class MendsSecondRun(unittest.TestCase):
    """`judge_run_bc` with the rankings stood in for: which settings, halves and
    order. The stood-in figures hang on the settings they are asked at."""

    class Asked:
        def __init__(self, set_name, q):
            self.set, self.q = set_name, q

    SWAPPED = {name: {"setting": {**CHOSEN_BC[name]["setting"], "lambda": 0.8}, "gain": 0.0, "by_set": {}}
               for name in ("B", "C", "C0")}

    def run_it(self):
        # commerce takes its half from the second character of the digest, the others from the first
        judging = [self.Asked(name, f"0f{k}" if name == "commerce" else f"f0{k}") for name in SETS for k in range(3)]
        choosing = [self.Asked(name, f"00{k}") for name in SETS for k in range(2)]
        assert {script.half_of(q.set, q.q) for q in judging} == {script.JUDGING}
        assert {script.half_of(q.set, q.q) for q in choosing} == {script.CHOOSING}
        first = {(q.set, q.q): {"answered": True, "today": 0.5,
                                "rm3": {script.PAGE_FORM_LABEL: 0.5, script.CHOSEN_LABEL: 0.5}} for q in judging}
        calls = []
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        out = Path(scratch.name) / "judged.json"

        def asked(kind, questions, processes):
            grid, chosen = script._SHARED["grid"], script._SHARED["chosen"]
            calls.append({"kind": kind, "grid": grid, "halves": {script.half_of(q.set, q.q) for q in questions},
                          "there": {w for w in ("records", "marks", "every-setting")
                                    if script.beside(out, w).exists()}})
            if kind == "own":
                return [{"set": q.set, "half": script.half_of(q.set, q.q),
                         "own": {name: dict(CLEAN) for name in script.SECOND}} for q in questions]
            read = {"B|x": 0, "C": 0}
            return [{"set": q.set, "q": q.q, "answered": True, "today": 0.5, "read": read,
                     "values": {name: [0.5 + 0.1 * chosen[name[:2].rstrip("-")]["setting"]["lambda"]]
                                for name in (*script.SECOND, "B-near")}} for q in questions]

        shares = {name: {"of_reference": 0.01, "of_engine": 0.01} for name in SETS}
        with mock.patch.object(script, "map_bc", asked), \
                mock.patch.object(script, "merge_bc", lambda records, grid: {"chosen": self.SWAPPED}), \
                mock.patch.object(script, "summary_bc", lambda records, chosen: {}), \
                mock.patch.object(script, "disagreements_bc", lambda record, grid: 0), \
                mock.patch.object(script, "family_means", lambda records, family, n: {s: 0.0 for s in SETS}), \
                mock.patch.dict(script._SHARED, {"grid": None, "chosen": None}):
            value = script.judge_run_bc(CHOSEN_BC, first, judging, choosing + judging, 1, out, shares)
        return out, value, calls

    def test_records_and_marks_are_made_at_the_chosen_settings_and_no_other(self):
        out, value, calls = self.run_it()
        records = json.loads(script.beside(out, "records").read_text())["records"]
        marks = json.loads(script.beside(out, "marks").read_text())
        self.assertEqual((calls[0]["kind"], calls[0]["grid"]), ("judge", script.judge_grid_bc(CHOSEN_BC)))
        for name in script.SECOND:
            expected = 0.1 * CHOSEN_BC[name]["setting"]["lambda"]
            for held_ in (records, value["records"]):
                self.assertEqual({round(r["values"][name][0] - 0.5, 9) for r in held_}, {round(expected, 9)})
            for found in (marks, value):
                self.assertAlmostEqual(found["candidates"][name]["mean"], expected)

    def test_the_marks_are_on_disk_before_every_setting_is_ranked(self):
        _out, _value, calls = self.run_it()
        full = [c for c in calls if c["grid"] == script.GRID_BC]
        self.assertEqual(len(full), 1)
        self.assertEqual(full[0]["there"], {"records", "marks"})

    def test_the_changed_over_settings_are_run_on_the_other_half(self):
        _out, value, calls = self.run_it()
        self.assertEqual(calls[-1]["grid"], script.judge_grid_bc(self.SWAPPED))
        self.assertEqual(calls[-1]["halves"], {script.CHOOSING})
        self.assertEqual(value["halves_changed_over"]["questions_run"], 6)


class MendsMarks(unittest.TestCase):
    def test_work_is_over_every_question_asked_answered_or_not(self):
        records, first = [], {}
        for name in SETS:
            for k in range(25):
                answered = k < 20
                key = (name, f"{name}{k}")
                first[key] = {"answered": answered, "today": 0.5 if answered else None,
                              "rm3": {script.PAGE_FORM_LABEL: 0.5, script.CHOSEN_LABEL: 0.5}}
                read = 0 if answered else 900
                records.append({"set": name, "q": key[1], "answered": answered, "today": first[key]["today"],
                                "read": {"B|x": read, "C": read},
                                "values": {n: [0.5 if answered else None] for n in script.SECOND}})
        own = {n: {half: dict(CLEAN) for half in ("choosing", "judging")} for n in script.SECOND}
        shares = {name: {"of_reference": 0.01, "of_engine": 0.01} for name in SETS}
        found = script.marks_bc(records, first, own, shares)["candidates"]
        self.assertFalse(found["B"]["marks"]["work"])
        self.assertFalse(found["C"]["marks"]["work"])

    def test_a_fall_is_counted_from_0_05(self):
        text = [0.4] * 10 + [-0.07] * 6
        flat = {"text": text + [0.0] * (99 - len(text)), "commerce": [0.0] * 99, "tamil": [0.0] * 99}
        found = judged_bc(b=flat)["candidates"]["B"]
        self.assertEqual((found["rise"], found["fall"], found["marks"]["harm"]), (10, 6, False))

    def test_c_is_held_against_c0_over_the_sets_and_not_on_one(self):
        c = {"text": 0.06, "commerce": 0.01, "tamil": 0.06}
        c0 = {"text": 0.01, "commerce": 0.05, "tamil": 0.01}
        self.assertTrue(marks_of("C", c=c, c0=c0)["against_c0"])
        self.assertFalse(marks_of("C", c=c0, c0=c)["against_c0"])

    def test_the_rival_is_met_by_sets_and_not_by_questions(self):
        def parts(text, commerce, tamil):
            return {"text": [text] * 40, "commerce": [commerce] * 10, "tamil": [tamil] * 10}

        # by sets 0.03 against 0.02; by questions 0.015 against 0.04
        rival = parts(0.06, 0.0, 0.0)
        self.assertTrue(marks_of("B", b=parts(0.0, 0.045, 0.045), page=rival, chosen_rm3=rival)["against_rival"])
        # by sets 0.02 against 0.03; by questions 0.04 against 0.015
        rival = parts(0.0, 0.045, 0.045)
        self.assertFalse(marks_of("B", b=parts(0.06, 0.0, 0.0), page=rival, chosen_rm3=rival)["against_rival"])


class MendsLayers(unittest.TestCase):
    def test_the_guards_50_are_spaced_by_identifier_and_not_by_place_in_the_index(self):
        sampled = {i * 61 // 50 for i in range(50)}
        # a mixed order: the passage at a place has identifier rank 37 x place mod 61,
        # so that neither the order of places nor that order turned round is the identifiers'
        ranks = [37 * place % 61 for place in range(61)]
        self.assertEqual(sorted(ranks), list(range(61)))
        for near_at in range(61):
            chunks = [chunk(f"k{rank:03d}",
                            f"river shore u{place}" if rank == near_at else f"shore u{place}a u{place}b river")
                      for place, rank in enumerate(ranks)]
            model = script.Model(chunks + [chunk("zz", "river bank")] + pads_bc(200))
            found = script.guard(model, script.ordered_of(model), "shore", {"river"}, 1)
            self.assertEqual(found, (near_at in sampled, 50), near_at)

    def test_a_words_own_group_is_no_other_word(self):
        chunks = [chunk("a", "bank shore"), chunk("b", "shore leave"), chunk("d", "banks river"), *pads_bc()]
        _m, extras, narrow, out = b_extras(chunks, "bank", handmade(Guard.TIES))
        self.assertEqual((extras, narrow, out["read"]), ({}, {}, 0))

    def test_an_extra_is_held_to_1_before_the_words_weight(self):
        chunks = [chunk("a", "internal internal internal internal"), chunk("b", "internal xx"),
                  chunk("d", "international aa"), *pads_bc()]
        model = script.Model(chunks)
        today = model.today("international")
        _cover, weights, holds = script.cover_of(model, today.words, today.groups)
        out = script.layer_c(model, today, holds, weights, set(), (), with_c=False)
        at = model.ids.index("a")
        self.assertGreater(model.part("internal", {})[at], 1.0)
        self.assertAlmostEqual(out["x"][0][0][at], weights["international"])

    def test_a_passage_that_holds_the_word_gains_nothing_for_it(self):
        chunks = [chunk("a", "bank shore"), chunk("b", "shore leave"), *pads_bc()]
        _m, extras, _n, _o = b_extras(chunks, "bank", handmade(Guard.TIES), on="off")
        self.assertEqual(set(extras), {"b"})

    def test_a_word_with_a_digit_is_given_no_stand_in(self):
        chunks = [chunk("a", "vorn alfa"), chunk("b", "river 12"), chunk("c", "river xx"), *pads_bc()]
        _m, extras, _n, out = b_extras(chunks, "river 12", handmade({"12": [("vorn", 0.9)]}), on="off")
        self.assertEqual((extras, out["ties"]), ({}, [0, 0]))

    def test_cs_common_words_stop_at_a_tenth(self):
        texts = [f"plim zorch vorn u{k}" for k in range(10)] + [f"zorch o{k}" for k in range(11)]
        model = script.Model(one_each(*texts) + pads_bc(179))
        self.assertEqual(model.file_count, 200)
        found, _read = script.company(model, "plim", {}, {"plim"}, 200)
        self.assertEqual(found, ["vorn"])

    def test_cs_share_is_shaded(self):
        # zorch: beside `plim` in 2 of 10 files, in 4 files of 30: 2/10 passes, (2-1)/(10+1) does not
        texts = ([f"plim zorch vorn u{k}" for k in range(2)] + [f"plim vorn v{k}" for k in range(6)]
                 + [f"plim w{k}" for k in range(2)] + [f"zorch o{k}" for k in range(2)])
        model = script.Model(one_each(*texts) + pads_bc(18))
        self.assertEqual((model.file_count, model.files_with("zorch")), (30, 4))
        found, _read = script.company(model, "plim", {}, {"plim"}, 200)
        self.assertEqual(found, ["vorn"])

    def layer(self, chunks, question):
        model = script.Model(chunks)
        today = model.today(question)
        _cover, weights, holds = script.cover_of(model, today.words, today.groups)
        seen = []
        real = script.company

        def watched(model_, word, groups, leave, size):
            found = real(model_, word, groups, leave, size)
            seen.append((word, found[0]))
            return found

        with mock.patch.object(script, "company", watched):
            out = script.layer_c(model, today, holds, weights, set(), (1,))
        return out, dict(seen)

    def test_the_stand_ins_neighbours_never_hold_the_questions_word_or_its_group(self):
        texts = ([f"plimmer plimmat plimmats report t{k}" for k in range(3)]
                 + [f"plimmat report q{k}" for k in range(3)])
        _out, seen = self.layer(one_each(*texts) + pads_bc(), "plimmat")
        self.assertIn("report", seen["plimmer"])
        self.assertNotIn("plimmat", seen["plimmer"])
        self.assertNotIn("plimmats", seen["plimmer"])

    def test_c_reads_200_passages_for_the_questions_word_and_not_50(self):
        chunks = [chunk(f"q{k:03d}", f"plimmat aa q{k}u") for k in range(60)]
        chunks += [chunk(f"t{k:03d}", f"plimmer aa t{k}u") for k in range(2)]
        out, _seen = self.layer(chunks + pads_bc(1000), "plimmat")
        self.assertEqual(out["read"], 60 + 2)

    def test_the_bytes_are_of_the_chosen_width(self):
        def table(words):
            return {"dictionary": 10, "tables": {"count": {w: [["b", 0.5, False]] for w in words}}}

        tables = {"tamil": {1: table("a"), 4: table("abc")}}
        with tempfile.TemporaryDirectory() as scratch:
            (Path(scratch) / "tamil").mkdir()
            (Path(scratch) / "tamil" / "index.json").write_text("x" * 1000, encoding="utf-8")
            for width, neighbours in ((1, 1), (4, 3)):
                found = script.bytes_of_tables(Path(scratch), tables, {"w": width, "weight": "count", "K": 2,
                                                                        "f": 0.4})["tamil"]
                self.assertEqual(found["table_bytes"], 5 * neighbours + 4 * 11)
                self.assertAlmostEqual(found["of_reference"], (5 * neighbours + 44) / 1000)

    def test_own_words_are_counted_behind_the_chosen_fence(self):
        # cover of `river bank shore`: 1 for `a`, about two thirds for `b`, one third for `c`
        chunks = [chunk("a", "river bank shore"), chunk("b", "river bank u1"), chunk("c", "river u2 u3 u4"),
                  *pads_bc()]
        model = script.Model(chunks)
        question = script.Question("tamil", "q", "river bank shore",
                                   lambda row: (2 if not row["path"].startswith("y") else None, ""))
        question.mark(script.judge_rows(model))
        today = model.today(question.text)
        cover, _w, _h = script.cover_of(model, today.words, today.groups)
        tables = handmade({})
        for c, posts in ((1.0, 1), (0.5, 2)):
            inside = {at for at, value in cover.items() if value >= c}
            self.assertEqual(len(inside), posts)
            turned = list(reversed(today.order))
            lost = sum(1 for at in question.worth if at in inside and turned.index(at) > today.order.index(at))
            given = []

            def joined(order, scores, ids, extra, fence):
                given.append(fence)
                return list(reversed(order))

            setting = {**CHOSEN_BC["B"]["setting"], "c": c}
            with mock.patch.object(script, "joined_full", joined):
                found = script.own_words_bc(model, question, "B", setting, tables)
            self.assertEqual((given, found["right_lost_a_place"]), ([inside], lost), c)


if __name__ == "__main__":
    unittest.main()
