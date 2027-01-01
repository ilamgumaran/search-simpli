"""S8-T75: tables of alternates, on invented passages and a made-up small model.

The model is written here in the form of the real ones' files, with a handful of
pieces, so nothing needs a model that was fetched. What needs the makers' package
is skipped without it, saying so. Every word is invented or plain English, or stands
in the repository's own invented folder (`gen_text_search_corpus.py`): the two Tamil
words are of its files paati/mira-kaditham.md and paati/pongal-samayal.md."""

import contextlib
import hashlib
import importlib.util
import io
import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for folder in ("scripts/research", "scripts", "src", "tests"):
    sys.path.insert(0, str(ROOT / folder))
import alternates_table as script  # noqa: E402
from test_small_layer_bar import write_model  # noqa: E402

HAS_PACKAGE = importlib.util.find_spec("model2vec") is not None

PIECES = ["ferry", "boat", "lantern", "lamp", "zor", "##va", "quill", "brast"]
NEAR = {"ferry": {"boat": 0.8}, "boat": {"ferry": 0.8}, "lantern": {"lamp": 0.5}, "zor": {"boat": 1.0}}
PASSAGES = ["ferry lantern quill", "ferry lantern quill", "boat lamp brast", "zorva boat lamp", "ferry nothere"]


class Tables(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.scratch = Path(held.name).resolve()
        self.files = write_model(self.scratch / "model", PIECES, NEAR)
        self.tokens = [text.split() for text in PASSAGES]
        self.post = script.vocabulary(self.tokens)

    def vectors(self, way, model=None):
        words = list(self.post)
        made = script.vectors_of(way, model or script.Plain(self.files), words, self.post, self.tokens)
        return words, made

    def test_a_words_vector_is_the_mean_of_its_pieces_rows(self):
        words, made = self.vectors("pieces")
        vector = made[words.index("zorva")]                  # zor (itself 1, boat 1) and ##va (itself 1)
        ids = {token: n for n, token in enumerate(["[PAD]", "[UNK]", *PIECES])}
        self.assertEqual(set(vector), {ids["zor"], ids["boat"], ids["##va"]})
        for value in vector.values():
            self.assertAlmostEqual(value, 1 / math.sqrt(3))
        self.assertEqual(made[words.index("nothere")], {})   # no piece: no vector, no line

    def test_the_nearest_words_by_hand(self):
        words, made = self.vectors("pieces")
        table = script.nearest(words, made, words, made, False)
        self.assertEqual(table["ferry"][0], ("boat", round(1.6 / 1.64, 4)))
        self.assertEqual(table["lantern"], [("lamp", round(0.5 / math.sqrt(1.25), 4))])
        self.assertNotIn("nothere", table)
        self.assertNotIn("quill", table)                     # nothing near it: no line, not a guess
        for word, held in table.items():
            self.assertNotIn(word, [other for other, _ in held])
            self.assertTrue(all(script.FLOOR <= s <= 1 for _, s in held))

    def test_scipy_or_not_the_table_is_the_same(self):
        words, made = self.vectors("pieces")
        with mock.patch.dict(sys.modules, {"scipy.sparse": None, "scipy": None}):
            plain = script.nearest(words, made, words, made, False)
        self.assertEqual(plain, script.nearest(words, made, words, made, False))

    def test_at_most_five_ties_by_bytes_and_one_script(self):
        words = ["b", "a", "c", "d", "e", "f", "g", "மழை"]
        same = [{0: 1.0}] * len(words)
        table = script.nearest(words, same, words, same, False)
        self.assertEqual([o for o, _ in table["b"]], ["a", "c", "d", "e", "f"])
        self.assertNotIn("மழை", table)
        self.assertIn("மழை", script.nearest(words, same, words, same, True))

    def test_the_settings_are_the_pages(self):
        """The page docs/vision/research-track/alternates-as-a-table.md gives these values."""
        self.assertEqual((script.MOST, script.FLOOR, script.WORDS, script.WINDOWS, script.SIDE, script.PRODUCT_CHARS,
                          script.NEW_WORDS, script.TOPS), (5, 0.4, 10_000, 8, 5, 1_500, 100, (5, 30)))
        self.assertEqual(script.FLOORS, (0.4, 0.5, 0.6, 0.7, 0.8, 0.9))

    def both_paths(self, asked, vectors):
        """The nearest words of `asked`, without scipy and, where it is there, with it."""
        words = list(vectors)
        for name, hidden in (("plain", {"scipy.sparse": None, "scipy": None}), ("as it is", {})):
            with self.subTest(name), mock.patch.dict(sys.modules, hidden):
                yield script.nearest([asked], [vectors[asked]], words, list(vectors.values()), False).get(asked)

    def test_the_strongest_come_first_and_the_cut_keeps_them(self):
        vectors = {"word": {0: 1.0}, **{f"near{c}": {0: 0.41 + 0.05 * n} for n, c in enumerate("abcdefg")}}
        for held in self.both_paths("word", vectors):        # the stronger, the later by bytes
            self.assertEqual(held, [("nearg", 0.71), ("nearf", 0.66), ("neare", 0.61), ("neard", 0.56),
                                    ("nearc", 0.51)])

    def test_the_floor_is_at_least(self):
        vectors = {"word": {0: 1.0}, "at": {0: 0.4}, "under": {0: 0.3999}, "over": {0: 0.4001}}
        for held in self.both_paths("word", vectors):
            self.assertEqual(held, [("over", 0.4001), ("at", 0.4)])

    def test_windows_are_the_words_own_passages(self):
        tokens = [["a"] * 9 + ["w"] + ["b"] * 9] + [["w", str(n)] for n in range(20)]
        held = list(range(21))
        got = script.windows_of("w", held, tokens)
        self.assertEqual(len(got), script.WINDOWS)
        self.assertEqual(got[0], " ".join(["a"] * 5 + ["w"] + ["b"] * 5))
        self.assertTrue(all("w" in window.split() for window in got))

    def test_inside_brings_the_company_and_alone_does_not(self):
        words, alone = self.vectors("alone")
        _, inside = self.vectors("inside")
        lantern = 2 + PIECES.index("lantern")
        self.assertNotIn(lantern, alone[words.index("ferry")])
        self.assertIn(lantern, inside[words.index("ferry")])

    def test_the_vocabulary(self):
        tokens = [["common", f"w{n}x", "x", "word"] if n < 11 else ["common", "aб"] for n in range(12)]
        post = script.vocabulary(tokens + [["rare", "word2"]])
        self.assertEqual(list(post), ["rare"])               # too common, a digit, one letter, two scripts
        self.assertEqual(len(script.vocabulary([["aa", "bb", "cc"], ["cc"]], 2)), 2)
        self.assertIn("cc", script.vocabulary([["aa", "bb", "cc"], ["cc"]], 1))

    def test_kinds_by_rule(self):
        for word, other, kind in (("boat", "boats", "engine form"), ("repair", "repairing", "engine form"),
                                  ("garden", "gardener", "same beginning"), ("colour", "dolour", "near spelling"),
                                  ("boat", "ship", "none of these"), ("மீரா", "mira", "other script, same sounds"),
                                  ("மழை", "rain", "other script")):
            self.assertEqual(script.kind_of(word, other), kind, (word, other))
            self.assertEqual(script.kind_of(other, word), kind, (other, word))

    def test_what_the_texts_alone_find(self):
        company = script.beside_of(self.post, ["ferry", "boat"], self.tokens)
        self.assertEqual(company["ferry"], {"lantern": 1, "quill": 2})    # met twice; `nothere` once
        self.assertEqual(company["boat"], {"lamp": 1})

    def test_the_counts(self):
        table = {"ferry": [("boat", 0.9), ("lantern", 0.5)], "boat": [("ferry", 0.9)]}
        got = script.counts_of(table, self.post, self.tokens, [{"ferry": [("boat", 0.7)]}])
        self.assertEqual((got["words_covered"], got["pairs"], got["both_ways"]), (2, 3, 2))
        self.assertEqual(got["texts_alone"], {"first 5": 1, "first 30": 1, "at all": 1})
        self.assertEqual(got["also_in"], [1])
        self.assertEqual(got["pairs_at_least"]["0.6"], 2)
        self.assertEqual(sum(got["kinds"].values()), 3)
        self.assertEqual(got["bytes"], len(script.table_text(table).encode("utf-8")))

    def test_the_first_five_are_five(self):
        tokens = [["word", "ca", "cb", "cc", "cd", "ce", "cf"]] * 2       # six companions, ties by bytes
        post = script.vocabulary(tokens)
        for other, first in (("cd", 1), ("ce", 1), ("cf", 0)):
            got = script.counts_of({"word": [(other, 0.9)]}, post, tokens, [])
            self.assertEqual(got["texts_alone"], {"first 5": first, "first 30": 1, "at all": 1}, other)

    def test_a_sample_is_drawn_by_digest(self):
        pairs = [(f"word{a}", f"other{b}") for a in "abcd" for b in "abc"]
        table = {}
        for word, other in pairs:
            table.setdefault(word, []).append((other, 0.5))
        by_digest = sorted(pairs, key=lambda p: hashlib.sha256(f"{p[0]}\t{p[1]}".encode("utf-8")).digest())
        self.assertNotEqual(by_digest[:4], sorted(pairs)[:4])
        self.assertEqual(script.sampled(table, 4), by_digest[:4])

    def test_a_piece_in_common_is_counted(self):
        table = {"zorva": [("boatva", 0.7), ("boat", 0.6)], "ferry": [("boat", 0.9)]}
        got = script.pieces_counts(script.Plain(self.files), ["zorva", "boatva", "boat", "ferry"], table)
        self.assertEqual(got, {"words_of_one_piece": 2, "pairs_sharing_a_piece": 1,      # ##va
                               "none_of_these_sharing_a_piece": 1})

    def run_make(self, out, *more):
        said, errors = io.StringIO(), io.StringIO()
        with (mock.patch.object(script, "passages_of", lambda corpus, folder: PASSAGES),
              contextlib.redirect_stdout(said), contextlib.redirect_stderr(errors)):
            code = script.main(["make", "--corpus", "invented", "--way", "pieces",
                                "--model-files", str(self.files), "--out", str(out), *more])
        return code, said.getvalue(), errors.getvalue()

    def test_make_writes_the_format_and_prints_no_word(self):
        code, said, _ = self.run_make(self.scratch / "made")
        self.assertEqual(code, 0)
        text = (self.scratch / "made" / "table.tsv").read_text(encoding="utf-8")
        self.assertRegex(text, r"\A(?:[^\t\n]+\t[^\t\n]+\t[01]\.\d{4}\n)+\Z")
        self.assertEqual(script.table_text(script.read_table(self.scratch / "made" / "table.tsv")), text)
        self.assertTrue(json.loads(said)["change"]["lists_equal"])
        for word in self.post:
            self.assertNotIn(word, said)

    def test_a_sample_is_the_same_every_time_and_says_what_is_spelling(self):
        table = self.scratch / "table.tsv"
        table.write_text("zorva\tboatva\t0.7000\nferry\tboat\t0.9000\n", encoding="utf-8")
        kept = []
        for name in ("one", "two"):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(script.main(["sample", "--table", str(table), "--model-files", str(self.files),
                                              "--out", str(self.scratch / name)]), 0)
            kept.append((self.scratch / name).read_text(encoding="utf-8"))
        self.assertEqual(kept[0], kept[1])
        self.assertEqual(sorted(kept[0].splitlines()), ["ferry\tboat\tnone of these\tno piece in common",
                                                        "zorva\tboatva\tnone of these\ta piece in common"])

    def test_a_table_is_never_written_into_the_repository_or_over_another(self):
        code, _, errors = self.run_make(ROOT / "scripts" / "never")
        self.assertEqual((code, "outside the repository" in errors), (1, True))
        self.assertFalse((ROOT / "scripts" / "never").exists())
        self.assertEqual(self.run_make(self.scratch / "twice")[0], 0)
        self.assertEqual(self.run_make(self.scratch / "twice")[0], 1)

    def test_a_downloaded_corpus_is_read_without_its_questions(self):
        folder = self.scratch / "set"
        folder.mkdir()
        (folder / "corpus-0.json").write_text(json.dumps({"rows": [{"row": {"_id": "n", "text": "zorva"}}]}),
                                              encoding="utf-8")
        for name in ("queries-0.json", "qrels-0.json", "query.csv", "label.csv"):
            (folder / name).mkdir()                          # opening one as a file would fail
        (folder / "product.csv").write_text("product_id\tproduct_name\n1\tquillon\n", encoding="utf-8")
        self.assertEqual(script.passages_of("tamil", folder), ["zorva"])
        self.assertEqual(script.passages_of("commerce", folder), ["Product: quillon\n"])

    def test_the_package_needs_the_network_off(self):
        with mock.patch.dict(os.environ, {"HF_HUB_OFFLINE": "0"}):
            self.assertEqual(self.run_make(self.scratch / "online", "--package")[0], 1)

    @unittest.skipUnless(HAS_PACKAGE, "the makers' package is not here")
    def test_the_package_gives_the_same_vectors(self):
        with mock.patch.dict(os.environ, {"HF_HUB_OFFLINE": "1"}):
            package = script.Package(self.files)
        for way in script.WAYS:
            _, plain = self.vectors(way)
            _, theirs = self.vectors(way, package)
            for a, b in zip(plain, theirs):
                self.assertEqual(set(a), set(b))
                for column in a:
                    self.assertAlmostEqual(a[column], b[column], places=5)


if __name__ == "__main__":
    unittest.main()
