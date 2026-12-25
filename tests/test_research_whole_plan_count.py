"""`scripts/research/whole_plan_count.py` (S8-T30) on an invented collection, against a second,
slow count written here from the page, and by hand.

Every invented word begins with `zq`, so that a word that left the program would be seen.
"""

import contextlib
import hashlib
import importlib.util
import io
import itertools
import json
import random
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


wp = _load("whole_plan_count", REPO / "scripts" / "research" / "whole_plan_count.py")
wd, route = wp.wd, wp.route
told_of = _load("test_research_warned_dictionary_for_s8t30", REPO / "tests" / "test_research_warned_dictionary.py")

ONE_OWNER, DEALT = (2, 4, 8, 32), (2, 4)
OWNERS, PER_CELL, WALK, BANDS = 20, 4, 2000, (100, 20, 4)
SETTINGS = dict(route.DEFAULTS, parts=[4], owners=OWNERS, min_texts=1, cap=100, pool=12, pairs=4)


def digest(text):
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:24], 16)


def invented(seed: int = 7) -> list:
    """Twenty owners with 12 posts each, and three posts with no owner. Some questions are
    closed; answers name a question as their parent; some posts have a low score."""
    chance = random.Random(seed)
    posts, questions = [], [241, 242, 243]        # the last three have no owner
    for number in range(1, 244):
        owner = None if number > 240 else 11 + number % OWNERS
        parts = []
        for _ in range(3):
            words = [f"zqc{chance.randrange(6)}", f"zqm{chance.randrange(30)}", f"zqr{chance.randrange(700)}",
                     f"zqs{chance.randrange(100)}", "zqall"]
            parts.append("<p>" + " ".join(words) + "</p>")
        asked = number % 4 == 0 or number > 240
        closed = "2023-07" if asked and (number % 8 == 0 or number > 240) else None
        row = told_of.post(number, owner, "".join(parts), score=-1 if number % 13 == 0 else 2,
                           closed=closed, title=f"zqhead{number}" if asked else None)
        if owner is None:
            del row["OwnerUserId"]
        if asked:
            questions.extend([number] if owner is not None else [])
        else:
            row["ParentId"] = chance.choice(questions[:3] + questions[-30:])
        posts.append(row)
    return posts


LINKS = [{"Id": i, "PostId": 4 * i, "RelatedPostId": 4 * i + 2, "LinkTypeId": 3} for i in range(1, 9)]


def passages_in_index(chosen, posts):
    """(key, text, words) of every passage of the index."""
    out = []
    for text, (site, number, _) in enumerate(chosen["texts"]):
        row = posts[site, number]
        title = row.get("Title", "") if row["PostTypeId"] == 1 else ""
        for at, words in enumerate(wd.passages_of(title, row["Body"])[0]):
            out.append((f"{site}:{number}:{at}", text, words))
    return out


def own_draw(chosen, posts):
    """S8-T24's registered draw with the new digests, written again here, so that the first
    passage of a pair is not taken from the program: {(kind, band): [(x, y, text of the first
    passage, text of the second)]}."""
    passages = passages_in_index(chosen, posts)
    held = {}
    for text in range(len(chosen["texts"])):
        held[text] = set()
    for _, text, words in passages:
        held[text] |= words
    holding = {}
    for words in held.values():
        for word in words:
            holding[word] = holding.get(word, 0) + 1

    def band(word):
        return next((i for i, one_in in enumerate(wd.BAND_ONE_IN) if holding[word] * one_in <= len(held)),
                    len(wd.BAND_ONE_IN))

    drawn = {(kind, b): [] for kind in wd.KINDS for b in range(4)}

    def line(key, words):
        return sorted(words, key=lambda w: digest(f"s8t28:word:{key}:{w}"))

    def take(kind, b, first, second, one, two):
        if first and second and len(drawn[kind, b]) < PER_CELL \
                and {first, second} not in [{x, y} for x, y, _, _ in drawn[kind, b]]:
            drawn[kind, b].append((first, second, one, two))

    for key, text, words in sorted(passages, key=lambda p: digest("s8t28:together:" + p[0])):
        mine = line(key, words)
        for b in range(4):
            first = next((w for w in mine if band(w) == b), None)
            take("together", b, first, next((w for w in mine if band(w) >= b and w != first), None), text, text)
    walked = sorted(passages, key=lambda p: digest("s8t28:apart:" + p[0]))
    for (key, text, words), (other_key, other, others) in zip(walked[0::2], walked[1::2]):
        if text == other:
            continue
        for b in range(4):
            take("apart", b, next((w for w in line(key, words) if band(w) == b and w not in others), None),
                 next((w for w in line(other_key, others) if band(w) >= b and w not in words), None), text, other)
    return drawn


def slow_count(chosen, posts):
    """Every figure of every cell, by the page; `posts` are {(site, number): row}."""
    held_out = {tuple(k) for k in chosen["pool"]} | {tuple(s) for s, _ in chosen["pairs"]}
    drawn = own_draw(chosen, posts)
    texts = []                                  # (owner number, warnings, passages of words)
    closed = {k for k, p in posts.items() if "ClosedDate" in p and k not in held_out}
    for site, number, owner in chosen["texts"]:
        row = posts[site, number]
        title = row.get("Title", "") if row["PostTypeId"] == 1 else ""
        warnings = set()
        if "ClosedDate" in row:
            warnings |= {"closed", "answers"}
        if row["Score"] < 0:
            warnings.add("low")
        if row["PostTypeId"] == 2 and (site, row.get("ParentId")) in closed:
            warnings.add("answers")
        texts.append((chosen["owners"].index(owner), warnings, wd.passages_of(title, row["Body"])[0]))
    owners = len(chosen["owners"])
    cuts = [("one", n) for n in ONE_OWNER] + [("dealt", p) for p in DEALT]
    warn = route.word_hashes("\x00warning")
    totals = {}

    def filter_of(words, marked=False):
        return route.Filter([route.word_hashes(w) for w in words] + ([warn] if marked else []))

    def size(words):
        return (max(8, -(-48 * words // 5)) + 7) // 8 if words else 0

    cards = {}

    def card(cut, part, warning):
        if (cut, part, warning) not in cards:
            mine = [t for t in texts if (t[0] % cut[1] if cut[0] == "dealt" else t[0]) == part]
            held = set().union(set(), *(w for t in mine for w in t[2]))
            bad = [t for t in mine if warning in t[1]]
            second = set().union(set(), *(w for t in bad for w in t[2]))
            title_words = set()
            for t in bad:
                for passage in t[2]:
                    title_words |= passage
            cards[cut, part, warning] = (mine, held, bool(bad), second, filter_of(held, bool(bad)),
                                         filter_of(second), size(len(held) + bool(bad)), size(len(second)))
        return cards[cut, part, warning]

    for (kind, band), pairs in drawn.items():
        for place, (x, y, first_text, _) in enumerate(pairs):
            source = texts[first_text][0]
            half = "first" if place < PER_CELL // 2 else "second"
            for cut in cuts:
                n = cut[1]
                if cut[0] == "one" and n < owners:
                    start = min(n * (source // n), owners - n)
                    world = list(range(start, start + n))
                else:
                    world = list(range(owners if cut[0] == "one" else n))
                order = sorted(world, key=lambda p: digest(f"s8t28:order:{x} {y}:{p}"))
                for warning in wp.WARNINGS:
                    of = {p: card(cut, p, warning) for p in world}
                    answers, passages, files = {}, 0, 0
                    for p in world:
                        mine = of[p][0]
                        holding = [(t, q) for t in mine for q in t[2] if x in q and y in q]
                        passages += len(holding)
                        files += sum(1 for t in mine if warning in t[1])
                        answers[p] = 2 if any(warning in t[1] for t, _ in holding) else 1 if holding else 0
                    truth = max(answers.values())
                    hx, hy = route.word_hashes(x), route.word_hashes(y)
                    for name in wp.CARDS:
                        lacking = {p for p in world
                                   if name == "eighth" and digest(f"s8t28:card:{p}") < 16 ** 24 // 8}
                        if name == "exact":
                            allows = {p for p in world if x in of[p][1] and y in of[p][1]}
                            could = {p for p in allows if of[p][2]}
                            second = {p for p in allows if x in of[p][3] and y in of[p][3]}
                        else:
                            allows = {p for p in world if of[p][4].may_hold(hx) and of[p][4].may_hold(hy)}
                            could = {p for p in allows if of[p][4].may_hold(warn)}
                            second = {p for p in allows if of[p][3] and of[p][5].may_hold(hx)
                                      and of[p][5].may_hold(hy)}
                        allows, could, second = allows | lacking, could | lacking, second | lacking
                        for away_name in wp.AWAY:
                            away = {p for p in world if away_name == "tenth"
                                    and digest(f"s8t28:away:{p}") < 16 ** 24 // 10}
                            key = (cut[0], n, warning, kind, wd.BANDS[band], name, away_name)
                            row = totals.setdefault((half, key), {})

                            def put(figure, value):
                                row[figure] = row.get(figure, 0) + value

                            put("pairs", 1)
                            put("passages_with_both", passages)
                            put("warned_files", files)
                            put("ordinary", sum(of[p][6] for p in world if p not in lacking))
                            put("second", sum(of[p][7] for p in world if p not in lacking))
                            for way, way_kind, way_cards in (
                                    ("plain", "plain", could), ("proved", "proved", could),
                                    ("hand", "hand", could), ("proved_second", "proved", second),
                                    ("hand_second", "hand", second), ("floor", None, could),
                                    ("floor_second", None, second)):
                                for width in (1, 4):
                                    if way_kind:
                                        asked, rounds, proved, outcome = simulate(
                                            order, width, allows, way_cards, answers, away, way_kind)
                                        figures = (len(asked), len(set(asked)), len(asked) - len(set(asked)),
                                                   rounds, int(proved), outcome == 0, outcome == 1,
                                                   outcome == 2, 1)
                                    else:
                                        least = cheapest(order, allows, way_cards, answers, away) \
                                            if len(world) <= 12 else wp_floor(order, allows, way_cards,
                                                                               answers, away)
                                        figures = (0,) * 9 if least is None else (
                                            least, least, 0, (least + width - 1) // width, 1,
                                            truth == 0, truth == 1, truth == 2, 1)
                                    for figure, value in zip(wp.FIGURES, figures):
                                        put((way, width, figure), int(value))
    return totals


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        cls.posts = invented()
        told_of.make_dump(cls.root / "dump", cls.posts, LINKS)
        (cls.root / "cut").mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            cls.chosen = wd.made_cut(cls.root / "dump", cls.root / "cut", SETTINGS)
        cls.held_out = {n for _, n in cls.chosen["pool"]} | {s[1] for s, _ in cls.chosen["pairs"]}

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def bands(self):
        return mock.patch.object(wd, "BAND_ONE_IN", BANDS)

    def counted(self, data=None):
        with self.bands(), contextlib.redirect_stderr(io.StringIO()):
            return wp.counted(data or self.root / "dump", self.root, SETTINGS, wp.Clock(False), ONE_OWNER, DEALT,
                              PER_CELL, WALK)[0]

    def run_into(self, name, data=None):
        with self.bands(), contextlib.redirect_stderr(io.StringIO()):
            return wp.run(data or self.root / "dump", self.root / name, SETTINGS, ONE_OWNER, DEALT, PER_CELL, WALK)


# ------------------------------------------------- the second count, from the page --

def simulate(order, width, allows, could, answers, away, kind):
    """One way by rounds. `answers[p]` is what the part holds; a part away returns nothing.
    Returns (asks in order, rounds, proved, outcome)."""
    bound = {p: 2 if p in could else 1 if p in allows else 0 for p in order}
    asked, rounds, best = [], 0, 0

    def take(batch):
        nonlocal rounds, best
        rounds += 1
        for p in batch:
            asked.append(p)
            if p not in away:
                best = max(best, answers[p])

    if kind == "plain":
        queue = [p for p in order if p in allows]
        at = 0
        while at < len(queue) and best != 2:
            take(queue[at:at + width])
            at += width
        proved = best == 2 or not any(p in away for p in queue)
    elif kind == "proved":
        queue = sorted((p for p in order if bound[p]), key=lambda p: -bound[p])
        while True:
            batch = [p for p in queue if p not in asked and bound[p] > best][:width]
            if not batch:
                break
            take(batch)
        proved = best == 2 or all(p in asked and p not in away for p in order if bound[p] > best)
    else:
        first, second = [p for p in order if p in could], [p for p in order if p in allows]
        hit, at = 0, 0
        while at < len(first) and not hit:
            take(first[at:at + width])
            hit = 2 if any(answers[p] == 2 and p not in away for p in first[at:at + width]) else 0
            at += width
        if not hit:
            at = 0
            while at < len(second) and not hit:
                take(second[at:at + width])
                hit = 1 if any(answers[p] and p not in away for p in second[at:at + width]) else 0
                at += width
        best = hit
        proved = best == 2 or all(p in asked and p not in away for p in order if bound[p] > best)
    return asked, rounds, proved, best


def cheapest(order, allows, could, answers, away):
    """The least number of asks that proves the truth, by trying every set of parts; or None."""
    bound = {p: 2 if p in could else 1 if p in allows else 0 for p in order}
    can = [p for p in order if p not in away]
    for size in range(len(can) + 1):
        for chosen in itertools.combinations(can, size):
            have = max((answers[p] for p in chosen), default=0)
            may = max((bound[p] for p in order if p not in chosen), default=0)
            if have >= may:
                return size
    return None


def as_mask(order, parts):
    return sum(1 << i for i, p in enumerate(order) if p in parts)


class Ways(unittest.TestCase):
    """`run_ways` on small random worlds against the slow simulation."""

    def test_every_way_and_width(self):
        chance = random.Random(3)
        seen = set()
        for _ in range(4000):
            order = list(range(chance.randrange(0, 10)))
            allows = {p for p in order if chance.random() < 0.7}
            could = {p for p in allows if chance.random() < 0.5}
            could_second = {p for p in could if chance.random() < 0.7}
            answers = {p: 0 for p in order}
            for p in allows:
                if chance.random() < 0.4:
                    answers[p] = 2 if p in could_second and chance.random() < 0.5 else 1
            away = {p for p in order if chance.random() < chance.choice((0, 0.3))}
            truth = max(answers.values(), default=0)
            found = as_mask(order, {p for p in order if answers[p] and p not in away})
            warned = as_mask(order, {p for p in order if answers[p] == 2 and p not in away})
            got = wp.run_ways(as_mask(order, allows), as_mask(order, could), as_mask(order, could_second),
                              found, warned, as_mask(order, away), truth)
            want = []
            for kind, cards in (("plain", could), ("proved", could), ("hand", could),
                                ("proved", could_second), ("hand", could_second)):
                for width in (1, 4):
                    asked, rounds, proved, outcome = simulate(order, width, allows, cards, answers, away, kind)
                    want.append((len(asked), len(asked) - len(set(asked)), rounds, proved, outcome))
                    seen.add((kind, width, outcome, proved))
            for cards in (could, could_second):
                least = cheapest(order, allows, cards, answers, away)
                for width in (1, 4):
                    want.append(None if least is None else (least, 0, (least + width - 1) // width, True, truth))
            self.assertEqual(len(got), len(want))
            for at, (one, two) in enumerate(zip(got, want)):
                self.assertEqual(None if one is None else one[:5], two,
                                 (at, order, allows, could, could_second, answers, away))
        self.assertEqual(len(seen), 30)     # three kinds, two widths, five pairs of outcome and proof

    def test_the_witness_is_a_part_that_answered_with_the_outcome(self):
        chance = random.Random(4)
        for _ in range(1000):
            n = chance.randrange(1, 12)
            allows = chance.getrandbits(n)
            could = allows & chance.getrandbits(n)
            found = allows & chance.getrandbits(n)
            warned = found & could & chance.getrandbits(n)
            truth = 2 if warned else 1 if found else 0
            for result in wp.run_ways(allows, could, could, found, warned, 0, truth)[:10]:
                asked, outcome, bit = result[0], result[4], result[5]
                self.assertEqual(outcome, truth)
                if outcome:
                    self.assertTrue(bit & (warned if outcome == 2 else found))
                    self.assertEqual(bit & (bit - 1), 0)
                else:
                    self.assertEqual(bit, 0)


class Count(Base):
    """Every cell of the program against the slow count of the page."""

    def slow(self):
        with self.bands():
            return slow_count(self.chosen, {("alpha", p["Id"]): p for p in self.posts})

    def holds_every_cell(self, results, slow, wanted=lambda cell: True):
        seen = 0
        for half in ("first", "second", "cells"):
            for cell in results[half]:
                if not wanted(cell):
                    continue
                seen += 1
                key = tuple(cell[k] for k in ("cut", "parts", "warning", "kind", "band", "card", "away"))
                want = [slow[h, key] for h in ("first", "second") if half in (h, "cells")]
                total = lambda figure: sum(w[figure] for w in want)
                for figure in ("pairs", "passages_with_both", "warned_files"):
                    self.assertEqual(cell[figure], total(figure), (half, key, figure))
                for figure in ("ordinary", "second"):
                    self.assertEqual(cell["bytes"][figure], total(figure), (half, key, figure))
                self.assertEqual(cell["E"], total("passages_with_both") / total("pairs"))
                self.assertEqual(cell["m"], total("warned_files") / (total("pairs") * cell["parts"]))
                for way in wp.WAYS:
                    for width in (1, 4):
                        for figure in wp.FIGURES:
                            self.assertEqual(cell["ways"][way][str(width)][figure], total((way, width, figure)),
                                             (half, key, way, width, figure))
        self.assertTrue(seen)

    def test_every_cell_equals_the_slow_count(self):
        results = self.counted()
        self.assertEqual(len(results["cells"]), 6 * 3 * 8 * 3 * 2)
        self.holds_every_cell(results, self.slow())

    def test_a_pair_apart_takes_the_world_of_its_first_passage(self):
        posts = {("alpha", p["Id"]): p for p in self.posts}
        with self.bands():
            pairs = own_draw(self.chosen, posts)
        owner = [self.chosen["owners"].index(o) for _, _, o in self.chosen["texts"]]
        self.assertTrue([1 for (kind, _), found in pairs.items() if kind == "apart" for _, _, one, two in found
                         if wp.world_of(("one", 4), owner[one], OWNERS)
                         != wp.world_of(("one", 4), owner[two], OWNERS)])
        self.holds_every_cell(self.counted(), self.slow(),
                              lambda c: (c["kind"], c["cut"]) == ("apart", "one") and c["parts"] < OWNERS)

    def test_the_collection_has_what_the_rules_need(self):
        posts = {p["Id"]: p for p in self.posts}
        closed_held = {n for n in self.held_out if "ClosedDate" in posts[n]}
        indexed = [posts[n] for _, n, _ in self.chosen["texts"]]
        self.assertTrue([p for p in indexed if p.get("ParentId") in closed_held])
        self.assertTrue([p for p in indexed if p.get("ParentId", 0) > 240])     # a parent outside the index
        for label, one_in in (("card", 8), ("away", 10)):
            self.assertTrue(any(wp.under(label, p, one_in) for p in range(OWNERS)))
            self.assertEqual([wp.under(label, p, one_in) for p in range(200)],
                             [digest(f"s8t28:{label}:{p}") < 16 ** 24 // one_in for p in range(200)])
        with self.bands():
            new = wd.draw(wd.Collection(self.root / "dump", self.chosen, WALK, tag="s8t28"), PER_CELL, tag="s8t28")
            old = wd.draw(wd.Collection(self.root / "dump", self.chosen, WALK), PER_CELL)
        self.assertNotEqual(new, old)
        posts = {("alpha", p["Id"]): p for p in self.posts}
        with self.bands():
            words = wd.Collection(self.root / "dump", self.chosen, WALK, tag="s8t28").words
            own = own_draw(self.chosen, posts)
        self.assertEqual({(kind, b): [(words[x], words[y]) for x, y in found] for (kind, b), found in new.items()},
                         {cell: [(x, y) for x, y, _, _ in found] for cell, found in own.items()})

    def test_the_new_pairs_are_drawn_by_the_new_digests(self):
        collection = wd.Collection(self.root / "dump", self.chosen, WALK, tag="s8t28")
        for kind in wd.KINDS:
            keys = [key for key, _, _ in collection.walks[kind].in_order()]
            self.assertEqual(keys, sorted(keys, key=lambda k: digest(f"s8t28:{kind}:{k}")))
        self.assertEqual(wp.TAG, "s8t28")
        self.assertEqual(wp.order_of("s8t28:order:zqa zqb:", range(30)),
                         sorted(range(30), key=lambda p: digest(f"s8t28:order:zqa zqb:{p}")))

    def test_the_world_of_a_pair(self):
        self.assertEqual([wp.world_of(("one", 4), o, 10) for o in (0, 3, 4, 7, 8, 9)],
                         [(0, 4), (0, 4), (4, 8), (4, 8), (6, 10), (6, 10)])
        self.assertEqual(wp.world_of(("one", 10), 9, 10), (0, 10))
        self.assertEqual(wp.world_of(("one", 16), 9, 10), (0, 10))
        self.assertEqual(wp.world_of(("dealt", 4), 9, 10), (0, 10))


def wp_floor(order, allows, could, answers, away):
    """For a world too large to try every set: a proof must hold every part whose bound lies
    above the truth, and one witness if none of them has it."""
    truth = max(answers.values(), default=0)
    bound = {p: 2 if p in could else 1 if p in allows else 0 for p in order}
    must = [p for p in order if bound[p] > truth]
    if set(must) & away:
        return None
    if truth and truth not in [answers[p] for p in must]:
        if not [p for p in order if p not in away and answers[p] == truth and p not in must]:
            return None
        return len(must) + 1
    return len(must)


WARN = "\x00warning"
TWO_OWNERS = 21                                  # ten in each of two sites, and the dull one
TWO_SETTINGS = dict(SETTINGS, owners=30)


def claiming_words() -> list:
    """Words of one post whose filter claims the warning word although no file is warned."""
    words = ["zqall", "zqc0", "zqc1", "zqc2", "zqc3", "zqc4", "zqc5"]
    warn = route.word_hashes(WARN)
    for extra in itertools.count():
        if route.Filter([route.word_hashes(w) for w in words]).may_hold(warn):
            return words
        words.append(f"zqf{extra}")


def two_sites() -> dict:
    """{site: posts}. The same numbers stand in both sites; the questions closed in one are
    open in the other; some posts that are neither question nor answer name a closed
    question as their parent; one owner has a single post whose filter claims the warning."""
    out = {}
    for site, seed, closed_at in (("alpha", 11, 0), ("beta", 12, 4)):
        chance = random.Random(seed)
        posts = []
        closed = [n for n in range(4, 121, 4) if n % 8 == closed_at]
        for number in range(1, 121):
            parts = []
            for _ in range(3):
                words = [f"zqc{chance.randrange(6)}", f"zqm{chance.randrange(30)}", f"zqr{chance.randrange(700)}",
                         f"zqs{chance.randrange(100)}", "zqall"]
                parts.append("<p>" + " ".join(words) + "</p>")
            question = number % 4 == 0
            row = told_of.post(number, 11 + number % 10, "".join(parts), score=-1 if number % 13 == 0 else 2,
                               closed="2023-07" if number in closed else None,
                               title=f"zqhead{number}" if question else None)
            if number % 6 == 1:
                row.update(PostTypeId=5, ParentId=chance.choice(closed))
            elif not question:
                row["ParentId"] = 4 * chance.randrange(1, 31)
            posts.append(row)
        out[site] = posts
    body = "<p>" + " ".join(claiming_words()) + "</p>"
    out["alpha"].append(told_of.post(121, 30, body, score=2))
    return out


class TwoSites(unittest.TestCase):
    """What one site of questions and answers cannot hold."""

    holds_every_cell = Count.holds_every_cell

    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        sites = two_sites()
        told_of.make_dump(cls.root / "dump", sites["alpha"], LINKS)
        told_of.make_dump(cls.root / "other", sites["beta"], LINKS)
        (cls.root / "other" / "alpha").rename(cls.root / "dump" / "beta")
        (cls.root / "cut").mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            cls.chosen = wd.made_cut(cls.root / "dump", cls.root / "cut", TWO_SETTINGS)
        cls.posts = {(site, p["Id"]): p for site, posts in sites.items() for p in posts}
        cls.held_out = {tuple(k) for k in cls.chosen["pool"]} | {tuple(s) for s, _ in cls.chosen["pairs"]}
        with mock.patch.object(wd, "BAND_ONE_IN", BANDS), contextlib.redirect_stderr(io.StringIO()):
            cls.results = wp.counted(cls.root / "dump", cls.root, TWO_SETTINGS, wp.Clock(False), ONE_OWNER, DEALT,
                                     PER_CELL, WALK)[0]
            cls.slow = slow_count(cls.chosen, cls.posts)
        cls.indexed = [(site, number) for site, number, _ in cls.chosen["texts"]]

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def closed_and_read(self):
        return {k for k, p in self.posts.items() if "ClosedDate" in p and k not in self.held_out}

    def test_a_filter_may_claim_the_warning_word_falsely(self):
        self.assertEqual(len(self.chosen["owners"]), TWO_OWNERS)
        self.assertIn(("alpha", 121), self.indexed)
        dull = [route.word_hashes(w) for w in claiming_words()]
        self.assertTrue(route.Filter(dull).may_hold(route.word_hashes(WARN)))
        self.holds_every_cell(self.results, self.slow, lambda c: c["card"] != "exact")

    def test_only_an_answer_takes_its_parents_closing(self):
        closed = self.closed_and_read()
        self.assertTrue([1 for site, n in self.indexed if self.posts[site, n]["PostTypeId"] == 5
                         and (site, self.posts[site, n]["ParentId"]) in closed])
        self.holds_every_cell(self.results, self.slow, lambda c: c["warning"] == "answers")

    def test_the_parent_is_a_post_of_the_same_site(self):
        closed = self.closed_and_read()
        numbers = {n for _, n in closed}
        self.assertTrue([1 for site, n in self.indexed if self.posts[site, n]["PostTypeId"] == 2
                         and self.posts[site, n].get("ParentId") in numbers
                         and (site, self.posts[site, n]["ParentId"]) not in closed])
        self.holds_every_cell(self.results, self.slow, lambda c: c["warning"] == "answers")


class NoCard(unittest.TestCase):
    def test_one_part_in_eight_has_no_card(self):
        parts = 400
        want = [digest(f"s8t28:card:{p}") < 16 ** 24 // 8 for p in range(parts)]
        # some part lies between one in eight and one in seven
        self.assertTrue(any(16 ** 24 // 8 <= digest(f"s8t28:card:{p}") < 16 ** 24 // 7 for p in range(parts)))
        collection = type("C", (), {"owner_of": [0], "texts": 1, "words": ["zqa"], "file_words": [[0]]})()
        reading = type("R", (), {"warned": {w: set() for w in wp.WARNINGS}})()
        grain = wp.Grain(collection, reading, parts, {0}, False)
        self.assertEqual([bool(grain.no_card >> p & 1) for p in range(parts)], want)


PAGE_PARTS = (4, 16, 64, 100, 1000, 10000)


def made_results(asked) -> dict:
    """A result with only what `table.md` reads; `asked(half, way, kind, parts, place)` is the
    parts asked, `place` the number of the deciding cell among the 24."""
    out = {}
    for half in ("cells", "first", "second"):
        cells = []
        for parts in PAGE_PARTS:
            for kind in wd.KINDS:
                for w, warning in enumerate(("closed", "low")):
                    for b, band in enumerate(wd.BANDS):
                        for k, card in enumerate(wp.CARDS):
                            place = (w * 4 + b) * 3 + k
                            ways = {way: {"1": {"asked": asked(half, way, kind, parts, place)},
                                          "4": {"asked": 1}} for way in wp.WAYS}
                            cells.append({"cut": "one", "parts": parts, "warning": warning, "kind": kind,
                                          "band": band, "card": card, "away": "none", "ways": ways})
        out[half] = cells
    return out


def speaking(numbers, halves=("cells",)):
    """Made so that exactly the numbers of parts in `numbers` speak, in the halves given."""
    def asked(half, way, kind, parts, place):
        if half in halves and parts in numbers:
            return {"plain": 100, "proved": 50}.get(way, 90)       # saves, and by hand is dearer
        return 100                                                  # saves nothing
    return made_results(asked)


def row_in(text):
    return text.split("## The row of the page's table\n\n")[1].split("\n")[0]


class TableFromMadeResults(unittest.TestCase):
    """`table_of`, on results made so that every half, way and kind differs."""

    PUT_OFF = "No number of parts speaks for it: put off."
    NOT = "At least one of 4, 16 and 64 speaks for it: not put off by this count."
    REGISTERED = "Only 100, 1,000 or 10,000 speak for it: put off as it is registered."

    def test_a_speaking_number_of_parts_is_handed_to_the_row(self):
        for numbers, row in (((), self.PUT_OFF), ((4,), self.NOT), ((16,), self.NOT),
                             ((100,), self.REGISTERED), ((1000, 10000), self.REGISTERED)):
            text = wp.table_of(speaking(numbers, ("cells", "first", "second")), PAGE_PARTS)
            self.assertEqual(row_in(text), row, numbers)

    def test_the_row_is_read_from_all_pairs_and_not_from_a_half(self):
        for halves, row in ((("cells",), self.NOT), (("first",), self.PUT_OFF), (("second",), self.PUT_OFF),
                            (("first", "second"), self.PUT_OFF)):
            self.assertEqual(row_in(wp.table_of(speaking((16,), halves), PAGE_PARTS)), row, halves)

    def test_each_half_stands_in_its_own_line(self):
        # saving cells and, among them, those where by hand is as good
        of_half = {"cells": (24, 0), "first": (13, 2), "second": (20, 17)}

        def asked(half, way, kind, parts, place):
            saving, good = of_half[half]
            if kind != "together" or way == "plain" or place >= saving:
                return 100
            return 50 if way == "proved" or place < good else 90

        text = wp.table_of(made_results(asked), PAGE_PARTS)
        halves = text.split("## The halves of the pairs")[1].split("\n## ")[0]
        for parts in PAGE_PARTS:
            self.assertIn(f"| {parts:,} | first | 13 | 2 | yes |", halves)
            self.assertIn(f"| {parts:,} | second | 20 | 17 | no |", halves)

    def test_the_tables_of_the_second_dictionary_hold_its_ways(self):
        ways = list(wp.WAYS)

        def asked(half, way, kind, parts, place):
            return 100000 * (1 + PAGE_PARTS.index(parts)) + 10000 * ways.index(way) \
                + 1000 * wd.KINDS.index(kind) + place

        text = wp.table_of(made_results(asked), PAGE_PARTS)
        for title, kind, proved, hand in (
                ("pairs apart, ordinary cards", "apart", "proved", "hand"),
                ("pairs together, the dictionary of the warned files", "together", "proved_second", "hand_second"),
                ("pairs apart, the dictionary of the warned files", "apart", "proved_second", "hand_second")):
            section = text.split(f"## Read beside, without a mark: {title}\n")[1].split("\n## ")[0]
            for parts in PAGE_PARTS:
                mine = section.split(f"### {parts:,} parts of one owner\n")[1].split("\n### ")[0]
                rows = [line for line in mine.splitlines() if line.startswith(("| closed |", "| low |"))]
                self.assertEqual(len(rows), 24)
                for place, line in enumerate(rows):
                    want = [f"{asked('cells', way, kind, parts, place):,}" for way in ("plain", proved, hand)]
                    self.assertEqual([c.strip() for c in line.split("|")[4:7]], want, (title, parts, place))

    def test_the_numbers_of_parts_are_the_pages(self):
        self.assertEqual(wp.ONE_OWNER, PAGE_PARTS)
        self.assertEqual(wp.DEALT, (4, 16, 64, 100, 1000))
        self.assertEqual(wp.run.__defaults__[:2], (wp.ONE_OWNER, wp.DEALT))
        text = wp.table_of(speaking((64,), ("cells", "first", "second")), wp.ONE_OWNER)
        self.assertIn("## 64 parts of one owner: the deciding cells", text)
        self.assertEqual(row_in(text), self.NOT)


class Marks(unittest.TestCase):
    """The marks, by a table made by hand. A cell is (plain, proved, by hand)."""

    SAVES_AND_GOOD = (100, 75, 82)       # 25 % fewer; 82 is at most 110 % of 75 (82.5)
    SAVES_NOT_GOOD = (100, 75, 83)
    NOT_SAVING = (100, 76, 76)

    def test_saving_at_its_boundary(self):
        rows = [(100, 75, 0), (100, 76, 0), (400, 300, 0), (400, 301, 0), (0, 0, 0), (4, 3, 0)]
        self.assertEqual(wp.marks(rows)["saves"], [True, False, True, False, False, True])

    def test_by_hand_at_its_boundary(self):
        rows = [(200, 100, 110), (200, 100, 111), (200, 100, 109), (200, 100, 100), (200, 10, 11), (200, 10, 12)]
        self.assertEqual(wp.marks(rows)["good"], [True, False, True, True, True, False])

    def table(self, saving, good):
        return [self.SAVES_AND_GOOD] * good + [self.SAVES_NOT_GOOD] * (saving - good) \
            + [self.NOT_SAVING] * (24 - saving)

    def test_speaks_for_the_run(self):
        for saving, good, speaks in ((12, 0, True), (11, 0, False), (12, 8, True), (12, 9, False),
                                     (16, 11, True), (16, 12, False), (13, 9, True), (13, 10, False),
                                     (24, 17, True), (24, 18, False), (0, 0, False)):
            marked = wp.marks(self.table(saving, good))
            self.assertEqual((marked["saving_cells"], marked["good_among_saving"], marked["speaks"]),
                             (saving, good, speaks), (saving, good))

    def test_a_cell_that_does_not_save_does_not_count_for_by_hand(self):
        rows = [self.SAVES_NOT_GOOD] * 12 + [(100, 100, 100)] * 12
        self.assertEqual((wp.marks(rows)["good_among_saving"], wp.marks(rows)["speaks"]), (0, True))

    def test_the_row_of_the_table(self):
        self.assertIn("No number of parts", wp.row_of([]))
        self.assertIn("registered", wp.row_of([100, 1000, 10000]))
        self.assertIn("registered", wp.row_of([100]))
        for speaking in ([4], [16], [64, 1000], [4, 10000]):
            self.assertIn("not put off", wp.row_of(speaking))

    def test_the_deciding_cells(self):
        cells = []
        for warning, kind, away, card, cut in itertools.product(
                wp.WARNINGS, wd.KINDS, wp.AWAY, wp.CARDS, ("one", "dealt")):
            for band in wd.BANDS:
                ways = {w: {"1": {"asked": i}, "4": {"asked": 999}} for i, w in enumerate(wp.WAYS)}
                cells.append({"cut": cut, "parts": 4, "warning": warning, "kind": kind, "away": away,
                              "card": card, "band": band, "ways": ways})
        names, rows = wp.deciding_rows(cells, 4, "together", "proved", "hand")
        self.assertEqual(len(rows), 24)
        self.assertEqual(set(rows), {(0, 1, 2)})
        self.assertEqual({n[0] for n in names}, {"closed", "low"})


class Output(Base):
    def test_two_runs_give_the_same_bytes_and_the_digests_are_of_them(self):
        first, second = self.run_into("one"), self.run_into("two")
        self.assertEqual(first, second)
        self.assertEqual(sorted(p.name for p in (self.root / "one").rglob("*")), ["result.json", "table.md"])
        for name in ("result.json", "table.md"):
            data = (self.root / "one" / name).read_bytes()
            self.assertTrue(data == (self.root / "two" / name).read_bytes(), name)
            self.assertIn(f"{name} sha256 {hashlib.sha256(data).hexdigest()}", first)

    def test_other_hash_seeds_give_the_same_bytes(self):
        program = ("import sys, importlib.util as u; from unittest import mock\n"
                   "s = u.spec_from_file_location('t', sys.argv[1]); t = u.module_from_spec(s); s.loader.exec_module(t)\n"
                   "with mock.patch.object(t.wd, 'BAND_ONE_IN', t.BANDS):\n"
                   "    sys.stdout.write(t.wp.run(t.Path(sys.argv[2]), t.Path(sys.argv[3]), t.SETTINGS, t.ONE_OWNER,\n"
                   "                              t.DEALT, t.PER_CELL, t.WALK))\n")
        told = []
        for seed in ("1", "2"):
            done = subprocess.run([sys.executable, "-c", program, __file__, str(self.root / "dump"),
                                   str(self.root / f"seed-{seed}")], capture_output=True, text=True, check=True,
                                  env={"PYTHONHASHSEED": seed, "PYTHONDONTWRITEBYTECODE": "1"})
            told.append(done.stdout)
        self.assertEqual(told[0], told[1])

    def test_no_word_of_the_collection_reaches_output_or_a_written_file(self):
        printed, told = io.StringIO(), io.StringIO()
        with self.bands(), contextlib.redirect_stdout(printed), contextlib.redirect_stderr(told):
            sys.stdout.write(wp.run(self.root / "dump", self.root / "leak", SETTINGS, ONE_OWNER, DEALT,
                                    PER_CELL, WALK))
            sys.stdout.write(wp.old_pairs(self.root / "dump", SETTINGS, (2, 4), PER_CELL, WALK))
            sys.stdout.write(wp.timing(self.root / "dump", SETTINGS, 0.5, ONE_OWNER, DEALT, PER_CELL, WALK))
        written = "".join(p.read_text(encoding="utf-8") for p in (self.root / "leak").iterdir())
        for text in (printed.getvalue(), told.getvalue(), written):
            self.assertNotIn("zq", text)
            self.assertNotIn("alpha", text)
        self.assertIn("together", written)

    def test_the_table(self):
        self.run_into("table")
        text = (self.root / "table" / "table.md").read_text(encoding="utf-8")
        result = json.loads((self.root / "table" / "result.json").read_text(encoding="utf-8"))
        for parts in ONE_OWNER:
            names, rows = wp.deciding_rows(result["cells"], parts, "together", "proved", "hand")
            section = text.split(f"## {parts:,} parts of one owner: the deciding cells")[1].split("\n## ")[0]
            marked = wp.marks(rows)
            for name, row, saves, good in zip(names, rows, marked["saves"], marked["good"]):
                line = "| " + " | ".join([*name, *map(str, row), "yes" if saves else "no",
                                           "yes" if good else "no"]) + " |"
                self.assertIn(line, section)
            self.assertIn(f"save enough: {marked['saving_cells']} of 24", section)
        self.assertEqual(text.count("## The row of the page's table"), 1)

    def test_where_the_output_may_not_go(self):
        with self.assertRaisesRegex(SystemExit, "outside the repository"):
            wp.run(self.root / "dump", REPO / "tests" / "no-such", SETTINGS)
        with self.assertRaises(FileExistsError):
            wp.run(self.root / "dump", self.root / "cut", SETTINGS)


class HeldOut(Base):
    def test_of_a_held_out_post_only_the_id_is_read(self):
        held_out, real, met = self.held_out, wd.read_rows, []
        self.assertGreaterEqual(len(held_out), 12)

        class Shut(dict):
            def __getitem__(row, key):
                if key != "Id":
                    raise AssertionError("a held-out post was read")
                return dict.__getitem__(row, key)

            def __contains__(row, key):
                raise AssertionError("a held-out post was read")

            def get(row, key, default=None):
                raise AssertionError("a held-out post was read")

        def shut(path):
            for row in real(path):
                if int(row["Id"]) in held_out:
                    met.append(1)
                    yield Shut(row)
                else:
                    yield dict(row)

        with mock.patch.object(wd, "read_rows", shut):
            self.counted()
        self.assertEqual(len(met), 2 * len(held_out))       # both readings

    def test_what_a_held_out_post_says_changes_no_figure(self):
        as_is = self.counted()
        changed = [dict(p, Body="<p>zqother zqr1 zqc0</p>", Score=-9,
                        **({"Title": "zqelse", "ClosedDate": "2020-01-01T00:00:00.000"} if "Title" in p else {}))
                   if p["Id"] in self.held_out else p for p in self.posts]
        told_of.make_dump(self.root / "changed", changed, LINKS)
        # by digest: unittest's account of two large unequal values takes hours
        of = lambda value: hashlib.sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()
        self.assertEqual(of(self.counted(self.root / "changed")), of(as_is))


class Faults(Base):
    def refused(self, name, message):
        with self.assertRaisesRegex(SystemExit, message):
            self.run_into(name)
        self.assertEqual(list((self.root / name).iterdir()), [])

    def test_a_proved_outcome_that_is_not_the_truth(self):
        with mock.patch.object(wp.Hits, "truth", lambda self, warning, low, high: 0):
            self.refused("truth", "not the truth")

    def test_a_witness_without_both_words(self):
        with mock.patch.object(wp.Reading, "words_at", lambda self, passage: []):
            self.refused("words", "does not hold both words")

    def test_a_warned_witness_that_is_not_a_warned_file(self):
        collection = type("C", (), {"owner_of": [0]})()
        reading = type("R", (), {"text_of": [0], "words_at": lambda self, p: [1, 2], "warned": {"low": set()}})()
        wp.check_witness(reading, collection, 0, 1, 2, 4, 0, 0, 4, None)
        with self.assertRaisesRegex(SystemExit, "not a warned file"):
            wp.check_witness(reading, collection, 0, 1, 2, 4, 0, 0, 4, "low")
        for part, low in ((1, 0), (0, 1)):
            with self.assertRaisesRegex(SystemExit, "part that answered"):
                wp.check_witness(reading, collection, 0, 1, 2, 4, part, low, 4, None)

    def test_a_card_that_denies_what_the_part_holds(self):
        with mock.patch.object(route.Filter, "may_hold", lambda self, hashed: False):
            self.refused("bound", "below what it bounds")

    def test_an_error_tells_its_kind_and_nothing_of_the_data(self):
        with mock.patch.object(wp, "old_pairs", side_effect=KeyError("zqsecret")):
            with self.assertRaises(SystemExit) as caught:
                wp.main(["--data", "zqfolder", "--old-pairs"])
        self.assertEqual(str(caught.exception), "failed: KeyError")

    def test_out_goes_with_run(self):
        for argv in (["--data", "x", "--run"], ["--data", "x", "--old-pairs", "--out", "y"],
                     ["--data", "x", "--timing", "--share", "0"], ["--data", "x"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                wp.main(argv)
            self.assertEqual(caught.exception.code, 2)


class OldPairs(Base):
    def test_the_figures_are_those_of_s8t24s_program(self):
        with self.bands():
            told = wp.old_pairs(self.root / "dump", SETTINGS, (2, 4, 12), PER_CELL, WALK)
            collection = wd.Collection(self.root / "dump", self.chosen, WALK)
            drawn = wd.draw(collection, PER_CELL)
            levels = [wd.measure(collection, drawn, parts) for parts in (2, 4, 12)]
        want = {}
        for level in levels:
            for warning, figures in level["warnings"].items():
                for name, cell in figures["cells"].items():
                    want[warning, level["parts"], name] = [cell[c]["total"] for c in
                                                           ("words", "ordinary", "warned", "truth")] \
                        + [cell["pairs_with_truth"]]
        got = {}
        for line in told.splitlines()[2:]:
            warning, parts, name, *values = [v.strip() for v in line.strip("|").split("|")]
            got[warning, int(parts), name] = [int(v) for v in values]
        self.assertEqual(got, want)
        self.assertEqual(len(got), 2 * 3 * 8)


class Timing(Base):
    def test_seconds_and_memory_and_no_count(self):
        with self.bands():
            told = wp.timing(self.root / "dump", SETTINGS, 0.5, ONE_OWNER, DEALT, PER_CELL, WALK)
        lines = told.splitlines()
        self.assertRegex(lines[0], r"^share asked 0\.5; pairs taken \d+ of 32$")
        self.assertTrue(all(re.match(r"^[a-z ,]+: \d+(\.\d+)? (s|bytes)$", line) for line in lines[1:]), told)
        taken = int(lines[0].split()[5])
        self.assertTrue(0 < taken < 32)


class Unchanged(unittest.TestCase):
    """The parameters given to S8-T24's program leave its own outputs as they were."""

    def test_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            links = [{"Id": 1, "PostId": 6, "RelatedPostId": 7, "LinkTypeId": 3},
                     {"Id": 2, "PostId": 12, "RelatedPostId": 13, "LinkTypeId": 3}]
            told_of.make_dump(root / "dump", told_of.invented(), links)
            with mock.patch.object(wd, "BAND_ONE_IN", (100, 20, 4)), contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                wd.run(root / "dump", root / "out", dict(told_of.WholeRun.SETTINGS), per_cell=3, walk=1000)
            # taken from the program as it was on main at 3a717636
            self.assertEqual({n: hashlib.sha256((root / "out" / n).read_bytes()).hexdigest()
                              for n in ("results.json", "report.md")},
                             {"results.json": "83554d52fe938d8a6b2063c2ea9bfb2706757f55c16a53357a76f4aacffa8680",
                              "report.md": "ea32060c68a13d2d75f5cafceb805d2e01d45786c9c24cced2867feb5519ee91"})


if __name__ == "__main__":
    unittest.main()
