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
        chosen, posts = self.chosen, {p["Id"]: p for p in self.posts}
        with self.bands():
            collection = wd.Collection(self.root / "dump", chosen, WALK, tag="s8t28")
            sources = {}
            drawn = wd.draw(collection, PER_CELL, tag="s8t28", sources=sources)
        texts = []                                  # (owner number, warnings, passages of words)
        closed = {p["Id"] for p in self.posts if "ClosedDate" in p and p["Id"] not in self.held_out}
        for _, number, owner in chosen["texts"]:
            row = posts[number]
            title = row.get("Title", "") if row["PostTypeId"] == 1 else ""
            warnings = set()
            if "ClosedDate" in row:
                warnings |= {"closed", "answers"}
            if row["Score"] < 0:
                warnings.add("low")
            if row["PostTypeId"] == 2 and row.get("ParentId") in closed:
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
            for place, (a, b) in enumerate(pairs):
                x, y = collection.words[a], collection.words[b]
                source = texts[sources[kind, band][place]][0]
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

    def test_every_cell_equals_the_slow_count(self):
        results = self.counted()
        slow = self.slow()
        self.assertEqual(len(results["cells"]), 6 * 3 * 8 * 3 * 2)
        for half in ("first", "second", "cells"):
            for cell in results[half]:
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
