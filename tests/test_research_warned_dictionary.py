"""`scripts/research/warned_dictionary.py` (S8-T24) on small collections of invented posts.

Every invented word begins with `zq`, so that a word that left the program would be seen.
"""

import contextlib
import importlib.util
import io
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from xml.sax.saxutils import quoteattr

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("warned_dictionary", REPO / "scripts" / "research" / "warned_dictionary.py")
wd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wd)


def make_dump(root: Path, posts: list, links: list = ()) -> None:
    """`posts` are dicts of a row's attributes, all of one site; `links` mark duplicates."""
    folder = root / "alpha"
    folder.mkdir(parents=True)
    for name, tag, rows in (("Posts.xml", "posts", posts), ("PostLinks.xml", "postlinks", links)):
        lines = "".join("  <row " + " ".join(f"{k}={quoteattr(str(v))}" for k, v in row.items()) + " />\n"
                        for row in rows)
        (folder / name).write_text(f'<?xml version="1.0" encoding="utf-8"?>\n<{tag}>\n{lines}</{tag}>\n',
                                   encoding="utf-8")


def post(number, owner, body, score=1, closed=None, title=None, kind=None):
    row = {"Id": number, "PostTypeId": kind or (1 if title is not None or closed else 2),
           "OwnerUserId": owner, "Score": score, "Body": body}
    if title is not None:
        row["Title"] = title
    if closed:
        row["ClosedDate"] = closed + "-05T10:00:00.000"
    return row


SETTINGS = dict(wd.route.DEFAULTS, parts=[4], owners=4, min_texts=1, cap=100, pool=0, pairs=0)

# One owner a part. x and y: together in a closed file (owner 11); apart in a closed file (12);
# x in a closed file and y in another file (13); together in an open file only (14).
HAND = [
    post(1, 11, "<p>zqxo zqyo</p><p>zqxo</p>", closed="2024-01"),
    post(2, 12, "<p>zqxo</p>\n<pre>zqyo</pre>", closed="2024-01"),
    post(3, 13, "<p>zqxo</p>", closed="2023-05"),
    post(4, 13, "<p>zqyo</p>"),
    post(5, 14, "<p>zqxo zqyo</p>", score=0),     # nought is not below nought
    post(6, 14, "<p>zqot</p>", score=-1),
]


class Rules(unittest.TestCase):
    def test_blocks_are_the_outermost_elements(self):
        body = "zqa<p>zqb <code>zqc</code></p>\n<ul><li><p>zqd</p></li><li><ul><li>zqe</li></ul></li></ul><hr>zqf<pre><code>&lt;p&gt;zqg</code></pre>"
        self.assertEqual([sorted(p) for p in wd.passages_of("", body)[0]],
                         [["zqa"], ["zqb", "zqc"], ["zqd", "zqe"], ["zqf"], ["p", "zqg"]])

    def test_the_title_counts_for_every_passage(self):
        self.assertEqual(wd.passages_of("zqt", "<p>zqa zqa</p><p></p><p>zqb</p>"),
                         ([{"zqt", "zqa"}, {"zqt", "zqb"}], 4))
        self.assertEqual(wd.passages_of("zqt", "<p> </p>"), ([{"zqt"}], 1))
        self.assertEqual(wd.passages_of("", ""), ([], 0))

    def test_the_bands(self):
        self.assertEqual([wd.band(n, 20000) for n in (1, 2, 3, 20, 21, 200, 201, 20000)], [0, 0, 1, 1, 2, 2, 3, 3])
        self.assertEqual((wd.BAND_ONE_IN, wd.PER_CELL, wd.WALK, wd.RECENT_FIRST, wd.LAST_MONTH),
                         ((10000, 1000, 100), 1000, 200000, "2023-04", "2024-03"))

    def test_bytes_of_a_filter(self):
        self.assertEqual([wd.filter_bytes(n) for n in (0, 1, 2, 1000)], [0, 2, 3, 1200])

    def test_months(self):
        self.assertEqual(wd.months("2023-11", "2024-02"), ["2023-11", "2023-12", "2024-01", "2024-02"])
        self.assertEqual(len(wd.months(wd.RECENT_FIRST, wd.LAST_MONTH)), 12)


class Counted(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        root = Path(cls.temporary.name)
        make_dump(root / "dump", HAND)
        out = root / "out"
        out.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            chosen = wd.made_cut(root / "dump", out, SETTINGS)
        cls.left = list(out.iterdir())
        cls.collection = wd.Collection(root / "dump", chosen, 100)
        x, y = cls.collection.vocabulary["zqxo"], cls.collection.vocabulary["zqyo"]
        cls.level = wd.measure(cls.collection, {("together", 0): [(x, y)]}, 4)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def cell(self, warning):
        cell = self.level["warnings"][warning]["cells"]["together B1"]
        return [cell[name]["total"] for name in wd.COUNTS] + [cell["ruled_out_share"], cell["pairs_with_truth"]]

    def test_the_cuts_files_do_not_stay(self):
        self.assertEqual(self.left, [])

    def test_the_five_counts_of_a_pair(self):
        # words, ordinary, warned, truth, truth in a file
        self.assertEqual(self.cell("closed"), [4, 3, 2, 1, 2, 1 - 2 / 3, 1])
        self.assertEqual(self.cell("low"), [4, 1, 0, 0, 0, 1.0, 0])

    def test_files_and_passages_with_the_warning(self):
        closed = self.level["warnings"]["closed"]
        self.assertEqual((closed["files"]["total"], closed["passages"]["total"], closed["parts_with_one"]), (3, 5, 3))
        low = self.level["warnings"]["low"]
        self.assertEqual((low["files"]["total"], low["passages"]["total"], low["parts_with_one"]), (1, 1, 1))

    def test_bytes(self):
        closed = self.level["warnings"]["closed"]
        self.assertEqual(self.level["ordinary"]["exact_bytes"]["total"], 10 + 10 + 10 + 15)
        self.assertEqual(self.level["ordinary"]["filter_bytes"]["total"], 3 + 3 + 3 + 4)
        self.assertEqual(closed["warned"]["exact_bytes"]["total"], 10 + 10 + 5)
        self.assertEqual(closed["warned"]["filter_bytes"]["total"], 3 + 3 + 2)
        self.assertEqual(closed["warned"]["exact_bytes_median_where_one"], 10)
        self.assertEqual(closed["warned"]["exact_bytes"]["median"], 7.5)
        self.assertEqual(closed["lists"]["file_exact_bytes"]["total"], 25)
        self.assertEqual(closed["lists"]["file_filter_bytes"]["total"], 8)
        self.assertEqual(closed["lists"]["passage_exact_bytes"]["total"], 15 + 10 + 5)

    def test_posts_of_a_part_closed_in_a_month(self):
        recent = self.level["closed_a_month"]["recent"]
        self.assertEqual((recent["months"], recent["total"], recent["max"]), (12, 3, 1))
        self.assertAlmostEqual(recent["mean"], 3 / 48)
        self.assertAlmostEqual(recent["share_of_part_months_with_none"], 45 / 48)
        self.assertEqual(self.level["closed_a_month"]["all"]["months"], 11)

    def test_each_count_stands_in_its_column(self):
        general = {"texts_in_the_index": 6}
        report = wd.render({"general": general, "levels": [self.level]})
        self.assertIn("| together B1 | 4 (4; 4) | 3 (3; 3) | 2 (2; 2) | 1 (1; 1) | 2 (2; 2) | 33.3 % | 1 |", report)
        self.assertIn("| exact bytes, all parts | 25 |", report)


def invented(seed: int = 5) -> list:
    """Four owners of thirty posts; words from very rare to in most posts; some closed, some low."""
    chance = random.Random(seed)
    posts = []
    for number in range(1, 121):
        owner = 11 + number % 4
        parts = []
        for _ in range(3):
            words = [f"zqc{chance.randrange(3)}", f"zqm{chance.randrange(40)}", f"zqr{chance.randrange(900)}",
                     f"zqs{chance.randrange(150)}", "zqall"]
            parts.append("<p>" + " ".join(words) + "</p>")
        asked = number % 6 == 0
        posts.append(post(number, owner, "".join(parts), score=-1 if number % 11 == 0 else 2,
                          closed="2023-07" if number % 18 == 0 else None,
                          title=f"zqhead{number}" if asked or number % 18 == 0 else None))
    return posts


class WholeRun(unittest.TestCase):
    SETTINGS = dict(SETTINGS, parts=[2, 4], pool=5, pairs=2)
    BANDS = (100, 20, 4)

    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        cls.posts = invented()
        cls.links = [{"Id": 1, "PostId": 6, "RelatedPostId": 7, "LinkTypeId": 3},
                     {"Id": 2, "PostId": 12, "RelatedPostId": 13, "LinkTypeId": 3}]
        make_dump(cls.root / "dump", cls.posts, cls.links)
        (cls.root / "cut").mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            cls.chosen = wd.made_cut(cls.root / "dump", cls.root / "cut", cls.SETTINGS)
        cls.held_out = {n for _, n in cls.chosen["pool"]} | {s[1] for s, _ in cls.chosen["pairs"]}

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def whole(self, data, name):
        printed, told = io.StringIO(), io.StringIO()
        with mock.patch.object(wd, "BAND_ONE_IN", self.BANDS), contextlib.redirect_stdout(printed), \
                contextlib.redirect_stderr(told):
            report = wd.run(data, self.root / name, dict(self.SETTINGS), per_cell=3, walk=1000)
        return report, printed.getvalue() + told.getvalue()

    def collection(self, walk=1000):
        return wd.Collection(self.root / "dump", self.chosen, walk)

    def test_no_word_reaches_output_or_a_written_file(self):
        report, printed = self.whole(self.root / "dump", "leak")
        self.assertIn("together B4", report)
        self.assertEqual(sorted(p.name for p in (self.root / "leak").rglob("*")), ["report.md", "results.json"])
        written = "".join(p.read_text(encoding="utf-8") for p in (self.root / "leak").iterdir())
        for text in (report, printed, written):
            self.assertNotIn("zq", text)
            self.assertNotIn("alpha", text)

    def test_the_pass_reads_of_a_held_out_post_its_id_and_nothing_else(self):
        self.assertGreaterEqual(len(self.held_out), 6)
        held_out, real, met = self.held_out, wd.read_rows, []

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
            self.collection()
        self.assertEqual(len(met), len(held_out))

    def test_what_a_held_out_post_says_changes_no_figure(self):
        self.whole(self.root / "dump", "as-is")
        changed = [dict(p, Body="<p>zqother zqwords zqr1</p>", Score=-9,
                        **({"Title": "zqelse zqr2", "ClosedDate": "2020-01-01T00:00:00.000"} if "Title" in p else {}))
                   if p["Id"] in self.held_out else p for p in self.posts]
        make_dump(self.root / "changed", changed, self.links)
        self.whole(self.root / "changed", "other")
        self.assertEqual((self.root / "other" / "results.json").read_bytes(),
                         (self.root / "as-is" / "results.json").read_bytes())

    def test_a_cut_with_a_held_out_post_in_the_index_is_refused(self):
        owner = self.chosen["texts"][0][2]
        for key in (self.chosen["pool"][0], self.chosen["pairs"][0][0]):
            spoiled = dict(self.chosen, texts=self.chosen["texts"] + [[key[0], key[1], owner]])
            with self.assertRaisesRegex(SystemExit, "held-out"):
                wd.Collection(self.root / "dump", spoiled, 10)

    def test_the_pairs_drawn(self):
        with mock.patch.object(wd, "BAND_ONE_IN", self.BANDS):
            collection = self.collection()
            drawn = wd.draw(collection, 3)
            self.assertEqual(wd.draw(self.collection(), 3), drawn)
            self.assertEqual(len(drawn), 8)
            passages = [set(words) for _, _, words in collection.walks["together"].in_order()]
            for (kind, b), pairs in drawn.items():
                self.assertEqual(len({frozenset(p) for p in pairs}), 3)
                for a, c in pairs:
                    self.assertNotEqual(a, c)
                    self.assertEqual(wd.band(collection.held[a], collection.texts), b)
                    self.assertGreaterEqual(wd.band(collection.held[c], collection.texts), b)
                    if kind == "together":
                        self.assertTrue(any(a in p and c in p for p in passages))

    def test_a_pair_drawn_apart_comes_from_two_posts_that_lack_each_others_word(self):
        class Two:
            texts, words = 2, ["zqa", "zqb", "zqboth"]
            held = [1, 1, 2]

            def __init__(self, second_text):
                walked = [("k1", 0, [0, 2]), ("k2", second_text, [1, 2])]
                self.walks = {"apart": type("W", (), {"in_order": lambda _: walked})(),
                              "together": type("W", (), {"in_order": lambda _: walked})()}

        with mock.patch.object(wd, "BANDS", ("B1",)), mock.patch.object(wd, "BAND_ONE_IN", ()):
            self.assertEqual(wd.draw(Two(1), 1)["apart", 0], [(0, 1)])
            with self.assertRaisesRegex(SystemExit, "apart B1"):
                wd.draw(Two(0), 1)

    def test_a_band_that_is_not_full_stops_the_run(self):
        with self.assertRaisesRegex(SystemExit, "not full"):
            wd.draw(self.collection(), 100000)

    def test_the_walk_takes_the_passages_of_least_digest(self):
        short = [key for key, _, _ in self.collection(5).walks["apart"].in_order()]
        whole = [key for key, _, _ in self.collection().walks["apart"].in_order()]
        self.assertEqual(short, whole[:5])
        self.assertEqual(whole, sorted(whole, key=lambda k: wd.route.digest("s8t24:apart:" + k)))

    def test_where_the_output_may_not_go(self):
        with self.assertRaisesRegex(SystemExit, "outside the repository"):
            wd.run(self.root / "dump", REPO / "tests" / "no-such", dict(self.SETTINGS))
        with self.assertRaises(FileExistsError):
            wd.run(self.root / "dump", self.root / "cut", dict(self.SETTINGS))


class RegisteredRules(unittest.TestCase):
    """Two rules of S8-T24's registration that no other test holds (its Test, L2)."""

    def test_the_words_of_a_passage_are_taken_in_the_order_of_their_digest(self):
        words = [f"zqw{i}" for i in range(48)]
        keys = [f"zqk{i}" for i in range(8)]

        class Fake:
            texts, held = 48, [1] * 48

            def __init__(self):
                self.words = words
                together = [(key, i, list(range(6 * i, 6 * i + 6))) for i, key in enumerate(keys)]
                apart = [(f"zqa{i}", i, [i]) for i in range(48)]
                self.walks = {"together": type("W", (), {"in_order": lambda _: together})(),
                              "apart": type("W", (), {"in_order": lambda _: apart})()}

        with mock.patch.object(wd, "BANDS", ("B1",)), mock.patch.object(wd, "BAND_ONE_IN", ()):
            drawn = wd.draw(Fake(), 8)
        expected = [tuple(sorted(range(6 * i, 6 * i + 6),
                                 key=lambda n: wd.route.digest(f"s8t24:word:{key}:{words[n]}"))[:2])
                    for i, key in enumerate(keys)]
        self.assertEqual(drawn["together", 0], expected)

    def test_a_part_is_the_owners_number_modulo_the_parts(self):
        # Four owners of one text each; x and y stand in the texts of owners 0 and 2, which are
        # one part of two by the number modulo 2, and two parts if neighbours were put together.
        class Fake:
            texts, owners, words = 4, 4, ["zqx", "zqy", "zqz"]
            owner_of = [0, 1, 2, 3]
            file_words = [[0, 1], [2], [0, 1], [2]]
            warned = {"closed": {0, 2}, "low": set()}
            passages = {0: [frozenset((0, 1))], 2: [frozenset((0, 1))]}
            passage_count = [1, 1, 1, 1]
            closed_month = {0: "2024-01", 2: "2024-01"}

        level = wd.measure(Fake(), {("together", 0): [(0, 1)]}, 2)
        cell = level["warnings"]["closed"]["cells"]["together B1"]
        self.assertEqual([cell[name]["total"] for name in wd.COUNTS], [1, 1, 1, 1, 1])
        self.assertEqual(level["warnings"]["closed"]["files"]["max"], 2)
        self.assertEqual(level["closed_a_month"]["recent"]["max"], 2)


class Stops(unittest.TestCase):
    def test_an_error_tells_its_kind_and_nothing_of_the_data(self):
        with mock.patch.object(wd, "run", side_effect=KeyError("zqsecret")):
            with self.assertRaises(SystemExit) as caught:
                wd.main(["--data", "zqfolder", "--out", "zqout"])
        self.assertEqual(str(caught.exception), "failed: KeyError")

    def refused(self, posts, message):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            make_dump(root / "dump", posts)
            with contextlib.redirect_stdout(io.StringIO()):
                chosen = wd.made_cut(root / "dump", root, SETTINGS)
            with self.assertRaisesRegex(SystemExit, message):
                wd.Collection(root / "dump", chosen, 10)

    def test_a_dump_without_the_fields_the_row_needs(self):
        self.refused([post(1, 11, "<p>zqa</p>")], "ClosedDate")
        row = post(1, 11, "<p>zqa</p>", closed="2024-01")
        del row["Score"]
        self.refused([row], "Score")


if __name__ == "__main__":
    unittest.main()
