"""`scripts/route_on_paper.py` (TB-16) on a small dump of invented posts that this file makes.

The collection, by design (letters are words that mean nothing):

* four owners, two on each of two sites with the same user ids; five answers each,
  every one five words long, all with `common` and `filler`;
* owner k's first two answers hold `rare<k>`; the third answer of A, B and C holds `fern`;
  all of D's and the first of C's hold `moss`;
* each owner asks two questions, which are held out: A, B, C ask their own rare word
  and D asks `fern` (a required word each); all four ask `moss` (none: 6 texts of 20);
* two duplicate marks from questions without an owner: `moss` to D's first answer,
  `rarea` to A's first; one mark of another kind, which is not a pair;
* a Community post, a post with no owner and an owner with two posts, which are not of the cut.
"""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from xml.sax.saxutils import quoteattr

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("route_on_paper", REPO / "scripts" / "route_on_paper.py")
route = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(route)

OWNERS = {"a": ("alpha", "11"), "b": ("alpha", "12"), "c": ("beta", "11"), "d": ("beta", "12")}
_quiet = mock.patch.object(route, "print", lambda *a, **k: None, create=True)


def setUpModule():
    _quiet.start()


def tearDownModule():
    _quiet.stop()


SETTINGS = {"parts": [2, 4, 8], "owners": 4, "min_texts": 5, "cap": 10, "pool": 100,
            "questions": 4, "pairs": 10, "draws": 400, "seed": 7}


def row(**fields):
    return "  <row " + " ".join(f"{k}={quoteattr(str(v))}" for k, v in fields.items()) + " />\n"


def make_dump(root: Path, titles=None, marks=()) -> dict:
    """`titles` replaces an owner's first question's title; `marks` adds duplicate marks between
    posts named here (`a` the owner's first answer, `qa` its first question), within one site."""
    posts = {"alpha": [], "beta": []}
    number = {"alpha": 0, "beta": 0}

    def post(site, **fields):
        number[site] += 1
        posts[site].append(row(Id=number[site], **fields))
        return number[site]

    first, asked = {}, {}
    for letter, (site, user) in OWNERS.items():
        for i in range(5):
            third = f"rare{letter}" if i < 2 else "fern" if i == 2 and letter != "d" else f"pad{letter}{i}"
            fourth = "moss" if letter == "d" or (letter == "c" and i == 0) else f"nap{letter}{i}"
            body = f"<p>common <b>filler</b></p><pre>{third}</pre>{fourth}&#32;end{letter}{i}"
            answer = post(site, PostTypeId=2, OwnerUserId=user, Body=body)
            first.setdefault(letter, answer)
        own = "fern" if letter == "d" else f"rare{letter}"
        title = (titles or {}).get(letter, f"{own} common")
        asked[letter] = post(site, PostTypeId=1, OwnerUserId=user, Title=title, Body="<p>asked</p>")
        post(site, PostTypeId=1, OwnerUserId=user, Title="Moss?", Body="<p>asked</p>")
    post("alpha", PostTypeId=2, OwnerUserId="-1", Body="common moss community")
    post("alpha", PostTypeId=2, Body="common moss nobody")
    for _ in range(2):
        post("alpha", PostTypeId=2, OwnerUserId="13", Body="common moss seldom")
    ask_a = post("alpha", PostTypeId=1, Title="rarea", Body="x")
    ask_moss = post("beta", PostTypeId=1, Title="moss", Body="x")
    links = {"alpha": [row(Id=1, PostId=ask_a, RelatedPostId=first["a"], LinkTypeId=3),
                       row(Id=2, PostId=ask_a, RelatedPostId=first["b"], LinkTypeId=1)],
             "beta": [row(Id=1, PostId=ask_moss, RelatedPostId=first["d"], LinkTypeId=3)]}
    ids = dict(first, **{"q" + letter: n for letter, n in asked.items()}, ownerless_a=ask_a)
    for source, target in marks:
        site = OWNERS[target[-1]][0]
        links[site].append(row(Id=90 + len(links[site]), PostId=ids[source], RelatedPostId=ids[target], LinkTypeId=3))
    for site in posts:
        folder = root / site
        folder.mkdir(parents=True)
        for name, tag, lines in (("Posts.xml", "posts", posts[site]), ("PostLinks.xml", "postlinks", links[site])):
            (folder / name).write_text(f'<?xml version="1.0" encoding="utf-8"?>\n<{tag}>\n{"".join(lines)}</{tag}>\n',
                                       encoding="utf-8")
    return ids


def owner_digest(letter):
    site, user = OWNERS[letter]
    return route.digest(f"{site}:{user}")


def letters_in_part_order():
    return sorted(OWNERS, key=lambda x: route.digest("part:" + owner_digest(x)))


def parts_of(parts):
    """For each part, the owners' letters in it."""
    order = letters_in_part_order()
    return [order[p::parts] for p in range(parts)]


MOSS = {"a": 0, "b": 0, "c": 1, "d": 5}


class Pieces(unittest.TestCase):
    def test_html_rule(self):
        self.assertEqual(route.words_of(route.plain("<p>a&amp;b <code>x&lt;y</code></p>")), ["a", "b", "x", "y"])

    def test_filter_holds_what_it_was_given(self):
        hashes = [route.word_hashes(f"w{i}") for i in range(2000)]
        card = route.Filter(hashes)
        self.assertEqual(card.size, 19200)
        self.assertTrue(all(card.may_hold(h) for h in hashes))
        false = sum(card.may_hold(route.word_hashes(f"other{i}")) for i in range(20000))
        self.assertLess(false, 400)
        self.assertGreater(false, 50)

    def test_frequent(self):
        self.assertFalse(route.frequent(1, 10))
        self.assertTrue(route.frequent(2, 200))
        self.assertFalse(route.frequent(2, 201))

    def test_required_word(self):
        held = {"a": 3, "b": 2, "c": 2, "d": 0, "e": 50}.get
        self.assertEqual(route.required_word(["a", "b", "c"], held, 2000, 1000), "b")
        self.assertIsNone(route.required_word(["a", "b"], held, 1999, 1000))
        self.assertIsNone(route.required_word(["a", "d"], held, 100000, 1000))
        self.assertIsNone(route.required_word(["e"], held, 2000, 1000))
        self.assertIsNone(route.required_word([], held, 2000, 1000))

    def test_a_question_whose_rarest_word_no_text_holds_is_in_neither_set(self):
        class Held:
            texts = 2000

            def holding(self, word):
                return {"often": 50, "rare": 1, "never": 0}[word]

        sets = route.draw_questions([["often", "never"], ["often"], ["rare"], []], Held(), {"questions": 5})
        drawn = sets[route.MAIN_THRESHOLD]
        self.assertEqual(drawn["without"], [["often"]])
        self.assertEqual(drawn["with"], [(["rare"], "rare")])

    def test_the_ruled_constants(self):
        self.assertEqual((route.THRESHOLDS, route.MAIN_THRESHOLD), ((10000, 1000, 100), 1000))

    def test_the_full_search_takes_k1_of_1_2(self):
        # Ten texts of one length. Text 0 holds `x` and `y` once, text 1 holds `x` nine times;
        # with k1 = 1.2 the two words outweigh the nine, with k1 = 2 they do not.
        postings = {"x": ([0, 1], [1, 9]), "y": ([0], [1])}
        self.assertEqual(route.first_texts(["x", "y"], postings, [10] * 10, 10.0, 10), [0, 1])

    def test_the_spread_is_of_95_per_cent(self):
        half = [0.0, 1.0] * 50
        self.assertEqual(route.spread(half, route.mean, 20000, 1, "n"), [0.5, 0.4, 0.6])

    def test_the_report_puts_each_figure_in_its_place(self):
        number = iter(range(1001, 9000))

        def count():
            n = next(number)
            return [n + 0.5, n - 1, n + 1]

        def share():
            n = next(number) / 10000
            return [n, n - 0.001, n + 0.001]

        def shown_count(f):
            return f"{f[0]:,.1f} ({f[1]:,.0f} to {f[2]:,.0f})"

        def shown_share(f):
            return f"{f[0] * 100:.1f} % ({f[1] * 100:.1f} to {f[2] * 100:.1f})"

        def level(parts):
            required = {str(t): {
                "questions": next(number), "left_median": count(), "left_p90": count(), "exact_median": count(),
                "exact_p90": count(), "texts_left": share(), "false_alarms": share(),
                "holding_parts_ruled_out": next(number), "holding_parts_ruled_out_exact": next(number)}
                for t in route.THRESHOLDS}
            ways = lambda: {way: {s: {"found": share(), "texts": share(), "questions": 1} for s in ("1", "5", "20")}
                            for way in ("presence", "presence_exact", "counts", "control")}
            card = {name: next(number) + 0.5 for name in
                    ("texts_median", "words_median", "filter_bytes_median", "frequent_words_median")}
            card["filter_bytes_total"] = next(number)
            return {"parts": parts, "card": card, "required": required, "plain": ways(), "pairs": ways()}

        levels = [level(2), level(4)]
        general = {"sites": {"alpha": 11}, "owners_seen": 12, "owners_eligible": 13, "owners": 14, "texts": 15,
                   "words": 16, "pool": 17, "pool_without_title_words": 18, "pool_rarest_held_by_none": 19,
                   "pairs_marked": 20, "pairs": 21, "length_average": 22.5, "pairs_in_full_search": share(),
                   "pool_with_word": {str(t): next(number) for t in route.THRESHOLDS},
                   "lacks_word": {str(t): share() for t in route.THRESHOLDS}}
        lines = route.render({"general": general, "levels": levels}).splitlines()
        section, found = "", {}
        for line in lines:
            if line.startswith("### "):
                section = line[4:]
            elif line.startswith("| ") and not line.startswith("| Figure"):
                cells = [c.strip() for c in line.strip("|").split("|")]
                found[section, cells[0]] = cells[1:]

        def check(section, name, value):
            self.assertEqual(found[section, name], [value(v) for v in levels], (section, name))

        self.assertEqual(found["General", "Posts, alpha"], ["11"])
        for name, value in (("Owners with a post", "12"), ("Owners with enough texts", "13"), ("Owners drawn", "14"),
                            ("Texts in the index", "15"), ("Different words", "16"), ("Held-out questions", "17"),
                            ("of these, a title with no word", "18"),
                            ("of these, with a title word held by no text", "19"),
                            ("Duplicate marks that could be asked", "20"), ("Duplicate pairs asked", "21"),
                            ("Words in a text, mean", "22.5")):
            self.assertEqual(found["General", name], [value])
        self.assertEqual(found["General", "Pairs whose original is in the full search's first 10"],
                         [shown_share(general["pairs_in_full_search"])])
        for t in route.THRESHOLDS:
            self.assertEqual(found["General", f"Held-out questions with a required word at 1 in {t:,}"],
                             [f"{general['pool_with_word'][str(t)]:,}"])
            self.assertEqual(found["General", f"First 10 that lack the word, at 1 in {t:,}"],
                             [shown_share(general["lacks_word"][str(t)])])
            title = f"Required word at 1 in {t:,}"
            for name, key, shown in (
                    ("Questions", "questions", str), ("Parts left, median", "left_median", shown_count),
                    ("Parts left, 90th percentile", "left_p90", shown_count),
                    ("Exact set, median", "exact_median", shown_count),
                    ("Exact set, 90th percentile", "exact_p90", shown_count),
                    ("Share of all texts in the parts left, mean", "texts_left", shown_share),
                    ("Filter's false alarms, mean", "false_alarms", shown_share),
                    ("Holding parts ruled out by the filter", "holding_parts_ruled_out", str),
                    ("Holding parts ruled out by the exact set", "holding_parts_ruled_out_exact", str)):
                check(title, name, lambda v: shown(v["required"][str(t)][key]))
        for name, key in (("Texts in a part, median", "texts_median"), ("Words on a card, median", "words_median"),
                          ("Filter bytes, median", "filter_bytes_median"),
                          ("Frequent words, median", "frequent_words_median")):
            check("Cards", name, lambda v: f"{v['card'][key]:,.1f}")
        check("Cards", "Filter bytes, all parts", lambda v: f"{v['card']['filter_bytes_total']:,}")
        for key, title in (("plain", "No required word: first 10 found in the parts asked"),
                           ("pairs", "Duplicate pairs: the original's part asked")):
            for way, name in (("presence", "Presence"), ("presence_exact", "Presence, exact set"),
                              ("counts", "Counts"), ("control", "Control")):
                for s in ("1", "5", "20"):
                    check(title, f"{name}, {s} %: found", lambda v: shown_share(v[key][way][s]["found"]))
                    check(title, f"{name}, {s} %: texts in them", lambda v: shown_share(v[key][way][s]["texts"]))

    def test_full_search_ranks_and_breaks_ties_by_number(self):
        postings = {"x": ([0, 1, 2], [1, 3, 1]), "y": ([3], [1])}
        lengths = [4, 4, 4, 4]
        self.assertEqual(route.first_texts(["x"], postings, lengths, 4.0, 4), [1, 0, 2])
        self.assertEqual(route.first_texts(["x", "y"], postings, lengths, 4.0, 4, k=2), [3, 1])
        self.assertEqual(route.first_texts(["x", "x2"], postings, [4, 4, 1, 4], 4.0, 4), [1, 2, 0])

    def test_scores_of_the_two_ways(self):
        self.assertEqual(route.presence_scores(["x", "y"], {"x": [0, 1], "y": [1]}, {"x": 2.0, "y": 3.0}),
                         {0: 2.0, 1: 5.0})
        scores = route.count_scores(["x"], {"x": {0: 1, 1: 9}}, {"x": 2.0})
        self.assertAlmostEqual(scores[0], 2 * 0.6931471805599453)
        self.assertAlmostEqual(scores[1], 2 * 2.302585092994046)

    def test_likeliest_parts(self):
        order, rank = [2, 0, 3, 1], [1, 3, 0, 2]
        self.assertEqual(route.likeliest({}, order, rank, 3), [2, 0, 3])
        self.assertEqual(route.likeliest({1: 2.0, 3: 2.0, 0: 1.0}, order, rank, 2), [3, 1])
        self.assertEqual(route.likeliest({1: 2.0}, order, rank, 3), [1, 2, 0])
        self.assertEqual([route.asked_parts(1, 100), route.asked_parts(5, 10), route.asked_parts(20, 11)], [1, 1, 3])

    def test_figures(self):
        ten = list(range(1, 11))
        self.assertEqual(route.median(ten), 5.5)
        self.assertEqual(route.percentile90(ten), 9)
        self.assertEqual(route.percentile90([1, 1, 1, 3]), 3)
        self.assertEqual(route.found_share([0, 1, 2, 3], [5, 6, 5, 7], {5}), 0.5)

    def test_a_median_on_a_half_is_printed_as_it_is(self):
        self.assertEqual(route._count([70.5, 60, 1113.5]), "70.5 (60 to 1,113.5)")

    def test_bootstrap_spread(self):
        half = [0.0, 1.0] * 50
        figure, low, high = route.spread(half, route.mean, 2000, 1, "n")
        self.assertEqual(figure, 0.5)
        self.assertTrue(0.37 < low < 0.43 and 0.57 < high < 0.63, (low, high))
        self.assertEqual(route.spread(half, route.mean, 2000, 1, "n"), [figure, low, high])
        self.assertEqual(route.spread([4] * 9, route.median, 50, 1, "n"), [4, 4, 4])
        self.assertEqual(route.spread([], route.mean, 50, 1, "n"), [None, None, None])


class WholeRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        cls.data = cls.root / "dump"
        make_dump(cls.data)
        # With 20 texts no word can be in 1 of 1,000: the shares are widened for this file.
        cls.patches = [mock.patch.object(route, "THRESHOLDS", (10, 4, 3)),
                       mock.patch.object(route, "MAIN_THRESHOLD", 4)]
        for patch in cls.patches:
            patch.start()
        cls.report = route.run(cls.data, cls.root / "work", dict(SETTINGS))
        cls.results = json.loads((cls.root / "work" / "results.json").read_text())
        cls.general = cls.results["general"]
        cls.level = {v["parts"]: v for v in cls.results["levels"]}

    @classmethod
    def tearDownClass(cls):
        for patch in cls.patches:
            patch.stop()
        cls.temporary.cleanup()

    def first_part(self, parts):
        """The part first in digest order, which the control asks."""
        return min(range(parts), key=lambda p: route.digest(f"{parts}:{p}"))

    def test_the_cut(self):
        g = self.general
        self.assertEqual((g["owners_seen"], g["owners_eligible"], g["owners"], g["texts"]), (5, 4, 4, 20))
        self.assertEqual((g["pool"], g["pairs"], g["pairs_marked"]), (8, 2, 2))
        self.assertEqual(g["sites"], {"alpha": 19, "beta": 15})
        self.assertEqual(g["length_average"], 5.0)

    def test_empty_column_when_owners_are_fewer_than_parts(self):
        self.assertEqual(sorted(self.level), [2, 4])

    def test_parts_left_median_and_90th_percentile(self):
        four = self.level[4]["required"]["4"]
        self.assertEqual(four["questions"], 4)
        self.assertEqual((four["left_median"][0], four["left_p90"][0]), (1, 3))
        self.assertEqual((four["exact_median"][0], four["exact_p90"][0]), (1, 3))
        fern = sum(1 for part in parts_of(2) if set(part) & set("abc"))
        two = self.level[2]["required"]["4"]
        self.assertEqual((two["left_median"][0], two["left_p90"][0]), (1, fern))

    def test_share_of_texts_in_the_parts_left(self):
        self.assertAlmostEqual(self.level[4]["required"]["4"]["texts_left"][0], (3 * 0.25 + 0.75) / 4)

    def test_no_holding_part_is_ruled_out(self):
        for level in self.level.values():
            for figures in level["required"].values():
                self.assertEqual(figures["holding_parts_ruled_out"], 0)
                self.assertEqual(figures["holding_parts_ruled_out_exact"], 0)

    def test_first_ten_that_lack_the_word(self):
        # A rare word: 2 of the first 10 hold it. `fern`: 3 of the first 10.
        self.assertAlmostEqual(self.general["lacks_word"]["4"][0], (3 * 0.8 + 0.7) / 4)

    def test_found_by_presence(self):
        four = self.level[4]["plain"]
        # C and D say yes to `moss` alike, so the one first in digest order is asked.
        holders = [p for p, part in enumerate(parts_of(4)) if part[0] in "cd"]
        asked = min(holders, key=lambda p: route.digest(f"4:{p}"))
        for way in ("presence", "presence_exact"):
            for share in ("1", "5", "20"):
                self.assertEqual(four[way][share]["questions"], 4)
                self.assertAlmostEqual(four[way][share]["found"][0], MOSS[parts_of(4)[asked][0]] / 6)

    def test_found_by_counts(self):
        for share in ("1", "5", "20"):
            self.assertAlmostEqual(self.level[4]["plain"]["counts"][share]["found"][0], 5 / 6)

    def test_found_by_the_control(self):
        for parts in (2, 4):
            owners = parts_of(parts)[self.first_part(parts)]
            expected = sum(MOSS[x] for x in owners) / 6
            self.assertAlmostEqual(self.level[parts]["plain"]["control"]["1"]["found"][0], expected)

    def test_share_of_texts_beside_the_share_of_parts(self):
        for way in ("presence", "counts", "control"):
            self.assertAlmostEqual(self.level[4]["plain"][way]["20"]["texts"][0], 0.25)
            self.assertAlmostEqual(self.level[2]["plain"][way]["20"]["texts"][0], 0.5)

    def test_duplicate_pairs_found(self):
        four = self.level[4]["pairs"]
        for share in ("1", "5", "20"):
            self.assertEqual(four["counts"][share]["found"][0], 1.0)
            self.assertEqual(four["presence"][share]["questions"], 2)
        asked = parts_of(4)[self.first_part(4)][0]
        self.assertAlmostEqual(four["control"]["1"]["found"][0], {"a": 0.5, "d": 0.5}.get(asked, 0.0))
        self.assertEqual(self.general["pairs_in_full_search"][0], 1.0)

    def test_each_figure_has_its_spread(self):
        figure, low, high = self.level[4]["required"]["4"]["left_p90"]
        self.assertEqual((figure, low, high), (3, 1, 3))
        for way in self.level[4]["plain"].values():
            for share in way.values():
                figure, low, high = share["found"]
                self.assertTrue(low - 1e-9 <= figure <= high + 1e-9)

    def test_the_report_names_no_owner_and_prints_the_warning_only_at_1000(self):
        self.assertIn("| Parts left, median | 1 ", self.report)
        self.assertNotIn("Warning line", self.report)
        for letter in OWNERS:
            self.assertNotIn(owner_digest(letter), self.report)
        level = json.loads(json.dumps(self.level[4]))
        level["parts"] = 1000
        level["required"]["4"]["left_median"] = [501, 1, 2]
        warned = route.render({"general": self.general, "levels": [level]})
        self.assertIn("CROSSED, median 501", warned)
        level["required"]["4"]["left_median"] = [500, 1, 2]
        self.assertIn("not crossed", route.render({"general": self.general, "levels": [level]}))

    def test_a_card_that_lacks_a_word_is_seen(self):
        lost = route.word_hashes("fern")
        real = route.Filter.may_hold
        with mock.patch.object(route.Filter, "may_hold", lambda card, h: h != lost and real(card, h)):
            route.run(self.data, self.root / "lacking", dict(SETTINGS, parts=[4]))
        results = json.loads((self.root / "lacking" / "results.json").read_text())
        self.assertEqual(results["levels"][0]["required"]["4"]["holding_parts_ruled_out"], 3)

    def test_a_run_is_taken_up_where_it_ended(self):
        work = self.root / "steps"
        for stage in ("scan", "cut", "words"):
            self.assertEqual(route.run(self.data, work, dict(SETTINGS), stage), "")
        before = (work / "cut.json").stat().st_mtime_ns
        self.assertEqual(route.run(self.data, work, dict(SETTINGS)), self.report)
        self.assertEqual((work / "cut.json").stat().st_mtime_ns, before)
        self.assertFalse(list(work.glob("*.part")))
        with self.assertRaises(SystemExit):
            route.run(self.data, work, dict(SETTINGS, cap=9))

    def test_an_owner_is_capped(self):
        # Each owner has 7 posts; with 4 kept, 16 are in the cut, held out or not.
        cut = self.cut_of("capped", cap=4)
        self.assertEqual(len(cut["texts"]) + len(cut["pool"]), 16)
        for owner in cut["owners"]:
            self.assertLessEqual(sum(1 for t in cut["texts"] if t[2] == owner), 4)

    def cut_of(self, name, titles=None, marks=(), stage="cut", **settings):
        dump = self.root / f"{name}-dump"
        self.ids = make_dump(dump, titles, marks)
        route.run(dump, self.root / name, dict(SETTINGS, **settings), stage)
        return json.loads((self.root / name / "cut.json").read_text())

    def test_the_least_number_of_texts_is_kept_to(self):
        for least, eligible in ((2, 5), (3, 4), (7, 4), (8, 0)):
            self.assertEqual(self.cut_of(f"least{least}", min_texts=least)["owners_eligible"], eligible, least)

    def test_a_marked_question_is_taken_out_of_the_index(self):
        cut = self.cut_of("marked", marks=[("qa", "a")], pool=0)
        in_index = {(t[0], t[1]) for t in cut["texts"]}
        self.assertIn([["alpha", self.ids["qa"]], ["alpha", self.ids["a"]]], cut["pairs"])
        self.assertNotIn(("alpha", self.ids["qa"]), in_index)
        self.assertIn(("alpha", self.ids["a"]), in_index)

    def test_a_held_out_original_makes_no_pair(self):
        cut = self.cut_of("heldout", marks=[("ownerless_a", "qa")])
        self.assertIn(["alpha", self.ids["qa"]], cut["pool"])
        self.assertEqual((cut["pairs_marked"], len(cut["pairs"])), (2, 2))
        self.assertNotIn(["alpha", self.ids["qa"]], [target for _, target in cut["pairs"]])

    def test_a_question_is_indexed_with_its_title(self):
        self.cut_of("titled", stage="words", pool=0)
        lines = (self.root / "titled" / "words-alpha.txt").read_text().splitlines()
        line = next(x.split() for x in lines if int(x.split()[1]) == self.ids["qa"])
        self.assertEqual(sorted(line[2::2]), ["asked", "common", "rarea"])

    def test_the_share_lacking_the_word_is_of_the_texts_found(self):
        # A's question is `rarea fern`: the full search finds 5 texts, 3 of them without `rarea`.
        self.cut_of("lacking-few", titles={"a": "rarea fern"}, stage="measure", parts=[4])
        results = json.loads((self.root / "lacking-few" / "results.json").read_text())
        self.assertAlmostEqual(results["general"]["lacks_word"]["4"][0], (0.6 + 0.8 + 0.8 + 0.7) / 4)

    def test_way_1_reads_the_filter_and_not_the_exact_set(self):
        # Cards made to say that only A's part holds `moss`, which it does not.
        wrong = letters_in_part_order().index("a")
        real = route.build_cards

        def lying(*args):
            cards = real(*args)
            cards["holding"]["moss"] = [wrong]
            return cards

        with mock.patch.object(route, "build_cards", lying):
            route.run(self.data, self.root / "lying", dict(SETTINGS, parts=[4]))
        plain = json.loads((self.root / "lying" / "results.json").read_text())["levels"][0]["plain"]
        self.assertEqual(plain["presence"]["1"]["found"][0], 0.0)
        self.assertEqual(plain["presence_exact"], self.level[4]["plain"]["presence_exact"])

    def test_a_folder_of_another_dump_or_other_constants_is_refused(self):
        work = self.root / "belongs"
        route.run(self.data, work, dict(SETTINGS), "scan")
        route.run(self.data, work, dict(SETTINGS), "scan")
        other = self.root / "other-dump"
        make_dump(other, titles={"a": "rarea common longer"})
        with self.assertRaisesRegex(SystemExit, "other settings, constants or dump"):
            route.run(other, work, dict(SETTINGS), "scan")
        for constant, value in (("BITS_A_WORD", 8.0), ("HASHES", 6), ("K1", 2.0), ("B", 0.5),
                                ("FREQUENT_ONE_IN", 10), ("THRESHOLDS", (10, 4, 2))):
            with mock.patch.object(route, constant, value):
                with self.assertRaisesRegex(SystemExit, "other settings, constants or dump", msg=constant):
                    route.run(self.data, work, dict(SETTINGS), "scan")

    def test_too_few_questions_is_a_stop(self):
        with self.assertRaisesRegex(SystemExit, "stop point"):
            route.run(self.data, self.root / "few", dict(SETTINGS, questions=5))

    def test_the_output_may_not_lie_in_the_repository(self):
        with self.assertRaisesRegex(SystemExit, "outside the repository"):
            route.run(self.data, REPO / "tests" / "no-such", dict(SETTINGS))


if __name__ == "__main__":
    unittest.main()
