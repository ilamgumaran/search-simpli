"""S8-T40: the bar (HYP-8), on invented passages and an invented small model.

The model is built here, in the form of the two models' files, with made-up
weights; the plain writing of their arithmetic works it, so nothing here needs
the makers' package. What does need it is skipped, saying so. Every word and id
is invented."""

import contextlib
import importlib.util
import io
import json
import math
import struct
import sys
import tempfile
import unittest
from array import array
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for folder in ("scripts/research", "scripts", "src", "tests"):
    sys.path.insert(0, str(ROOT / folder))
import small_layer as script  # noqa: E402
import small_layer_bar as bar  # noqa: E402
from test_small_layer import chunk, invented_sets, invented_text, pads  # noqa: E402

SETS = ("text", "commerce", "tamil")
HAS_PACKAGE = importlib.util.find_spec("model2vec") is not None


def write_model(folder: Path, words: list[str], near: dict, extra_vocab=(), added=()) -> Path:
    """A model of `words` in the files' form. Each word's code value on itself is
    1.0; `near[w]` is {other word: value}, what a passage holding `w` also gets."""
    folder.mkdir(parents=True)
    vocab = {token: n for n, token in enumerate(["[PAD]", "[UNK]", *words, *extra_vocab])}
    indptr, indices, data = [0], [], []
    for token, n in vocab.items():
        row = {n: 1.0} if token in words else {}
        for other, value in near.get(token, {}).items():
            row[vocab[other]] = value
        for column in sorted(row):
            indices.append(column)
            data.append(row[column])
        indptr.append(len(indices))
    parts = [("embeddings.data", "F32", array("f", data)), ("embeddings.indices", "I32", array("i", indices)),
             ("embeddings.indptr", "I64", array("q", indptr))]
    header, offset, body = {"__metadata__": {"embeddings.shape": json.dumps([len(vocab)] * 2)}}, 0, b""
    for name, kind, values in parts:
        raw = values.tobytes()
        header[name] = {"dtype": kind, "shape": [len(values)], "data_offsets": [offset, offset + len(raw)]}
        offset += len(raw)
        body += raw
    head = json.dumps(header).encode("utf-8")
    (folder / "model.safetensors").write_bytes(struct.pack("<Q", len(head)) + head + body)
    (folder / "config.json").write_text(json.dumps(
        {"k1": 0.2, "norm_coefficient": 2.0, "length_exponent": 0.4, "max_length": 512}), encoding="utf-8")
    (folder / "tokenizer.json").write_text(json.dumps({
        "added_tokens": [{"content": c, "id": len(vocab) + n} for n, c in enumerate(added)],
        "normalizer": {"type": "BertNormalizer", "clean_text": True, "handle_chinese_chars": True,
                       "strip_accents": None, "lowercase": True},
        "pre_tokenizer": {"type": "BertPreTokenizer"},
        "model": {"type": "WordPiece", "unk_token": "[UNK]", "continuing_subword_prefix": "##",
                  "max_input_chars_per_word": 100, "vocab": vocab}}), encoding="utf-8")
    return folder


class Scratch(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.tmp = Path(self.scratch.name).resolve()

    def tearDown(self):
        self.scratch.cleanup()


class Writing(Scratch):
    def test_passage_text_per_set(self):
        self.assertEqual(bar.passage_text("text", "Zorva/quillon-brast.md", "ferry"), "zorva quillon brast ferry")
        for name in ("commerce", "tamil"):
            self.assertEqual(bar.passage_text(name, "product-00007.md", "ferry"), "ferry")

    def test_tokenizer_pieces_added_tokens_and_cuts(self):
        folder = write_model(self.tmp / "m", ["zorva", "quil"], {}, extra_vocab=["##lon", ",", "naive"],
                             added=["<x>"])
        tok = bar.PlainModel(folder).tokenizer
        ids = tok.vocab
        self.assertEqual(tok.ids("Zorva, QUILLON <x>quil na\u00efve", 512),
                         [ids["zorva"], ids[","], ids["quil"], ids["##lon"], tok.added["<x>"], ids["quil"],
                          ids["naive"]])
        self.assertEqual(tok.ids("qzz zorva", 512), [ids["zorva"]])             # unknown left out
        self.assertEqual(tok.median, 5)
        self.assertEqual(tok.ids("zorva , , ,", 2), [ids["zorva"], ids[","]])    # cut to max_length ids
        self.assertEqual(tok.ids("zorva zorva", 2), [ids["zorva"]])             # cut to 10 characters first
        self.assertEqual(tok.ids(" " * 2000 + "zorva", 2), [])                  # cut in characters first

    def test_fixed_length_runs(self):
        folder = write_model(self.tmp / "m", ["abc", "de"], {})
        value = json.loads((folder / "tokenizer.json").read_text(encoding="utf-8"))
        value["pre_tokenizer"] = {"type": "Sequence", "pretokenizers": [{"type": "BertPreTokenizer"},
                                                                       {"type": "FixedLength", "length": 3}]}
        tok = bar.PlainTokenizer(value)
        self.assertEqual(tok.ids("abcde", 512), [tok.vocab["abc"], tok.vocab["de"]])

    def test_arithmetic_by_hand(self):
        model = bar.PlainModel(write_model(self.tmp / "m", ["zorva", "quillon"], {"zorva": {"quillon": 0.5}}))
        ids = model.tokenizer.vocab
        got = model.document("zorva zorva")
        dampened = 2.0 ** -0.4                                  # length 2 x own value 1
        for word, total in (("zorva", 2.0), ("quillon", 1.0)):
            weight = total ** 0.7 * dampened
            self.assertAlmostEqual(got[ids[word]], 1.2 / (1 + 0.2 / weight), places=6)
        self.assertEqual(model.query("zorva zorva"), {ids["zorva"]: math.sqrt(2)})
        model.documents(["zorva", "quillon"])
        places, values, most = model.scores("quillon")
        self.assertEqual(list(places), [0, 1])
        self.assertAlmostEqual(most, 1.0 * 1.2)
        self.assertTrue(all(0 < v <= most for v in values))


WORDS = ["zorva", "quillon", "brast", "velmora", "ferry", "7"]
NEAR = {"quillon": {"zorva": 0.8}, "velmora": {"ferry": 0.5}}


def passages(extra=()):
    return [chunk("a", "zorva ferry"), chunk("b", "quillon quillon"), chunk("c", "brast velmora"),
            chunk("d", "zorva brast"), *pads(), *extra]


class Forms(Scratch):
    def setUp(self):
        super().setUp()
        self.backend = bar.PlainModel(write_model(self.tmp / "m", WORDS, NEAR))

    def made(self, chunks, text, name="enc", set_name="tamil", bar_name="multilingual"):
        model = script.Model(chunks)
        question = script.Question(set_name, "zqx-q", text, lambda row: (None, ""))
        bar.write_scored(self.backend, bar_name, set_name, model, [question], self.tmp / name, "choosing")
        scored = script.Scored(self.tmp / name, bar_name, set_name, model)
        return model, question, model.today(text), scored

    @staticmethod
    def names(model, listed):
        return [model.ids[at] for at in listed]

    def test_three_forms(self):
        model, question, today, scored = self.made(passages(), "zorva ferry")
        lists = script.bar_lists(model, today, scored, question.q, script.bar_rows())
        alone = self.names(model, lists["alone"])
        self.assertIn("b", alone)                               # holds neither word
        self.assertNotIn("b", self.names(model, today.order))
        item = scored.item(question.q)
        whole = scored.row(*item["question"])
        self.assertEqual(lists["alone"], sorted(whole, key=lambda i: (-whole[i], model.ids[i])))
        worth = {}
        for listed in (today.order, lists["alone"]):
            for place, at in enumerate(listed, 1):
                worth[at] = worth.get(at, 0) + 1 / (60 + place)
        self.assertEqual(lists["place"], sorted(worth, key=lambda i: (-worth[i], model.ids[i])))
        fenced = self.names(model, lists["fenced", 0.7, 1.0])
        self.assertEqual(fenced[0], "a")
        self.assertIn("b", fenced)
        self.assertEqual(lists["apart", 0.7][: len(today.order)], today.order)

    def test_s_is_between_0_and_1_and_the_extra_within_lambda_w(self):
        model, question, today, scored = self.made(passages(), "zorva ferry")
        item = scored.item(question.q)
        for word, (offset, count, most) in zip(today.words, item["words"]):
            values = scored.row(offset, count)
            self.assertTrue(values, word)
            self.assertTrue(all(0.0 < v <= most for v in values.values()), word)
        _cover, weights, _holds = script.cover_of(model, today.words, today.groups)
        _c, x, every = script.bar_extras(model, today, scored, item)
        for at, value in every.items():
            self.assertLessEqual(value, sum(weights.values()))
        self.assertTrue(x)
        with mock.patch.object(scored, "row", lambda *_: {1: 99.0}):   # past the most a word can score
            _c, x, _e = script.bar_extras(model, today, scored, item)
        self.assertAlmostEqual(x[1], sum(weights.values()))

    def test_lambda_0_gives_todays_list(self):
        model, question, today, scored = self.made(passages(), "zorva ferry")
        lists = script.bar_lists(model, today, scored, question.q, [{"lambda": 0.0, "c": 1.0}])
        self.assertEqual(lists["fenced", 0.0, 1.0], today.order[:10])
        self.assertEqual(lists["unfenced", 0.0], today.order[:10])
        self.assertEqual(lists["apart", 0.0], today.order[:8])

    def test_a_passage_inside_the_fence_keeps_its_place(self):
        model, question, today, scored = self.made(passages(), "zorva ferry")
        for c in (1.0, 0.5):
            cover, x, _e = script.bar_extras(model, today, scored, scored.item(question.q))
            listed = script.bar_lists(model, today, scored, question.q, [{"lambda": 0.7, "c": c}])["fenced", 0.7, c]
            inside = script.inside_of(cover, c)
            self.assertTrue(inside)
            for at in inside:
                self.assertEqual(listed.index(at), today.pos[at])
        # a passage below one inside, given far more than it needs to pass it
        cover, _x, _e = script.bar_extras(model, today, scored, scored.item(question.q))
        below = model.ids.index("d")
        self.assertGreater(today.pos[below], 0)
        with mock.patch.object(script, "bar_extras", lambda *_: (cover, {below: 100.0}, {})):
            lists = script.bar_lists(model, today, scored, question.q, [{"lambda": 0.7, "c": 1.0}])
        self.assertEqual(lists["unfenced", 0.7][0], below)
        self.assertEqual(self.names(model, lists["fenced", 0.7, 1.0])[0], "a")

    def test_a_word_with_a_digit_is_not_widened(self):
        model, question, today, scored = self.made(passages([chunk("e", "7 brast")]), "zorva 7")
        cover, x, every = script.bar_extras(model, today, scored, scored.item(question.q))
        at = {name: n for n, name in enumerate(model.ids)}
        self.assertNotIn(at["b"], every)                        # lacks the word with a digit
        lists = script.bar_lists(model, today, scored, question.q, [{"lambda": 0.7, "c": 1.0}])
        self.assertIn("b", self.names(model, lists["alone"]))   # alone is not limited by it
        self.assertNotIn("b", self.names(model, lists["fenced", 0.7, 1.0]))
        offset, count, _most = scored.item(question.q)["words"][today.words.index("7")]
        self.assertNotIn(at["d"], x)                            # no extra from the digit word
        self.assertTrue(count)                                  # though the model scores it

    def test_a_word_no_passage_holds_gets_no_extra_and_is_counted(self):
        backend_words = passages()
        model, question, today, scored = self.made(backend_words, "zorva unheld")
        _c, weights, _h = script.cover_of(model, today.words, today.groups)
        self.assertEqual(sorted(weights), ["zorva"])
        question.worth = {0: 1}
        other = script.Question("tamil", "zqx-r", "zorva ferry", lambda row: (None, ""))
        other.worth = {0: 1}
        self.assertEqual(script.bar_word_not_held(model, [question, other]),
                         {"with_a_word_no_passage_holds": 1, "with_such_a_word_outside_L80": 1})

    def test_a_hidden_file_reaches_no_list_and_no_written_file(self):
        hidden = chunk("h", "zorva zorva ferry quillon", labels=("secret",))
        seen = []
        original = self.backend.documents
        with mock.patch.object(self.backend, "documents", lambda texts: seen.extend(texts) or original(texts)):
            model, question, today, scored = self.made(passages([hidden]), "zorva ferry")
        self.assertNotIn("h", model.ids)
        self.assertNotIn(hidden["text"], seen)
        self.assertEqual(scored.head["passages"], len(passages()))
        plain_model, q2, today2, other = self.made(passages(), "zorva ferry", name="without")
        for key in ("rows_sha256", "entries_sha256", "ids_sha256"):
            self.assertEqual(scored.head[key], other.head[key], key)
        written = (self.tmp / "enc" / "tamil.json").read_text(encoding="utf-8")
        for word in ("zorva", "ferry", "quillon"):
            self.assertNotIn(word, written)                     # no text of a question or a passage

    def test_an_encoding_of_other_passages_or_changed_rows_is_refused(self):
        model, _q, _t, scored = self.made(passages(), "zorva")
        with self.assertRaises(script.Refused):
            script.Scored(self.tmp / "enc", "multilingual", "tamil", script.Model(passages()[:-1]))
        with self.assertRaises(script.Refused):
            script.Scored(self.tmp / "enc", "english", "tamil", model)
        rows = self.tmp / "enc" / "tamil.rows"
        data = bytearray(rows.read_bytes())
        data[-1] ^= 1
        rows.write_bytes(bytes(data))
        with self.assertRaises(script.Refused):
            script.Scored(self.tmp / "enc", "multilingual", "tamil", model)


def record(set_name, today, **values):
    keys = ["alone", "place"] + [f"fenced|{r['lambda']}|{r['c']}" for r in script.bar_rows()]
    keys += [f"{k}|{v}" for k in ("unfenced", "apart") for v in script.GRID_BAR["lambda"]]
    made = {key: [values.get(set_name, today), 0] for key in keys}
    return {"set": set_name, "q": set_name, "answered": True, "today": today, "today_unjudged": 0,
            "bars": {b: made for b in script.BARS}}


class Figures(unittest.TestCase):
    def test_tamil_is_in_no_mean_of_the_english_bar(self):
        records = [record(name, 0.5, text=0.6, commerce=0.7, tamil=0.0) for name in SETS]
        out = script.merge_bar(records)
        english, multi = out["bars"]["english"], out["bars"]["multilingual"]
        for form in ("alone", "place", "fenced"):
            self.assertAlmostEqual(english[form]["gain"], 0.15, msg=form)
            self.assertAlmostEqual(multi[form]["gain"], -0.2 / 3, msg=form)
            self.assertEqual(english[form]["by_set"]["tamil"], -0.5)
            self.assertIn("outside", english[form]["tamil_is"])
            self.assertEqual(english[form]["fall_over_0.05"], 0)
            self.assertEqual(multi[form]["fall_over_0.05"], 1)

    def test_the_choice_is_by_the_bars_own_sets(self):
        records = [record(name, 0.5) for name in SETS]
        for r in records:
            for b in r["bars"].values():
                for lam, c in ((0.3, 1.0), (0.5, 0.75)):
                    value = {"text": 0.6, "commerce": 0.6, "tamil": 0.0} if lam == 0.3 else \
                        {"text": 0.55, "commerce": 0.55, "tamil": 0.9}
                    b[f"fenced|{lam}|{c}"] = [value[r["set"]], 0]
        chosen = script.merge_bar(records)["chosen"]
        self.assertEqual(chosen["english"], {"lambda": 0.3, "c": 1.0})
        self.assertEqual(chosen["multilingual"], {"lambda": 0.5, "c": 0.75})
        tied = [record(name, 0.5) for name in SETS]
        self.assertEqual(script.merge_bar(tied)["chosen"]["english"], {"lambda": 0.3, "c": 0.5})

    def test_the_judged_figures_leave_tamil_out_of_the_english_bar(self):
        def shown(value):
            return {"value": value, "unjudged10": 1, "found10": 1, "recall100": value}

        records = [{"set": name, "q": name, "answered": True, "today": 0.5, "today_unjudged": 0,
                    "today_recall100": 0.25,
                    "bars": {b: {k: shown(0.0 if name == "tamil" else 0.8)
                                 for k in ("alone", "place", "fenced", "unfenced", "apart")} for b in script.BARS}}
                   for name in SETS]
        out = script.summary_bar(records)
        self.assertAlmostEqual(out["english"]["alone"]["over_the_bar"]["mean"], 0.3)
        self.assertEqual(sorted(out["english"]["alone"]["over_the_bar"]["by_set"]), ["commerce", "text"])
        self.assertAlmostEqual(out["english"]["alone"]["by_set"]["tamil"]["gain"], -0.5)
        self.assertEqual(out["english"]["alone"]["over_the_bar"]["found10"], 2)
        self.assertEqual(out["multilingual"]["alone"]["over_the_bar"]["found10"], 3)
        self.assertAlmostEqual(out["english"]["alone"]["over_the_bar"]["recall100"], 0.8)
        first = {(n, n): {"today": 0.5, "rm3": {script.PAGE_FORM_LABEL: 0.5, script.CHOSEN_LABEL: 0.55}}
                 for n in SETS}
        own = {b: {"choosing": {"right_lost_a_place": 0, "gained_though_blocked": 0, "lost_complete": 0}}
               for b in script.BARS}
        marks = script.marks_bar(records, first, own)
        self.assertEqual(marks["english"]["answered"], 2)
        self.assertAlmostEqual(marks["english"]["mean"], 0.3)
        self.assertAlmostEqual(marks["english"]["rm3"][script.PAGE_FORM_LABEL]["mean"], 0.0)
        self.assertAlmostEqual(marks["english"]["rm3"][script.CHOSEN_LABEL]["mean"], 0.05)
        self.assertEqual(marks["english"]["marks"],
                         {"gain": True, "against_rival": True, "own_words": True, "never_widened": True,
                          "harm": True})
        self.assertAlmostEqual(marks["multilingual"]["mean"], 0.1 / 3 * 1.0)
        self.assertFalse(marks["multilingual"]["marks"]["gain"])
        self.assertFalse(marks["multilingual"]["marks"]["harm"])
        own["english"]["choosing"]["right_lost_a_place"] = 1
        self.assertFalse(script.marks_bar(records, first, own)["english"]["marks"]["own_words"])


class Mends(Scratch):
    """S8-T40's rulings on the Test: the faults the first tests did not see."""

    def setUp(self):
        super().setUp()
        self.folder = write_model(self.tmp / "m", WORDS, NEAR)
        self.backend = bar.PlainModel(self.folder)

    def made(self, chunks, text, set_name="tamil", backend=None, name="enc"):
        backend = backend or self.backend
        model = script.Model(chunks)
        question = script.Question(set_name, "zqx-q", text, lambda row: (None, ""))
        bar.write_scored(backend, "multilingual", set_name, model, [question], self.tmp / name, "choosing")
        scored = script.Scored(self.tmp / name, "multilingual", set_name, model, backend.without_neighbours)
        return model, question, model.today(text), scored

    def test_s_is_the_score_over_the_most_the_word_could_score(self):
        model, question, today, scored = self.made(passages(), "zorva ferry")
        _c, weights, _h = script.cover_of(model, today.words, today.groups)
        _c, x, _e = script.bar_extras(model, today, scored, scored.item(question.q))
        at = model.ids.index("b")                           # holds neither word, near zorva alone
        offset, count, most = scored.item(question.q)["words"][today.words.index("zorva")]
        value = scored.row(offset, count)[at]
        self.assertNotAlmostEqual(most, 1.0, places=2)
        self.assertAlmostEqual(x[at], weights["zorva"] * value / most)

    def test_the_packages_class_says_the_most_with_k1_plus_1(self):
        class Row(list):
            def tolist(self):
                return list(self)

        class Product:
            indices, data = Row([0]), Row([0.5])

            def tocsr(self):
                return self

            def sort_indices(self):
                pass

            eliminate_zeros = sort_indices

        class Query:
            data = Row([0.25, 0.5])

            def __matmul__(self, _other):
                return Product()

        made = bar.PackageModel.__new__(bar.PackageModel)
        made.k1, made.matrix = 0.2, None
        made.model = mock.Mock(encode_query=lambda _texts: Query())
        self.assertAlmostEqual(made.scores("zorva")[2], 0.75 * 1.2)

    def test_the_text_sets_passages_are_written_with_their_titles(self):
        seen, original = [], self.backend.documents
        chunks = [chunk("a", "zorva ferry", path="velmora/brast.md")]
        with mock.patch.object(self.backend, "documents", lambda texts: seen.extend(texts) or original(texts)):
            self.made(chunks, "zorva", set_name="text")
        self.assertEqual(seen, ["velmora brast zorva ferry"])

    def test_the_loader_leaves_hidden_passages_out(self):
        chunks = passages([chunk("h", "zorva", labels=("secret",))])
        with mock.patch.object(script.core, "load_index", lambda _path: {"chunks": chunks}):
            _index, model = script.load_model(self.tmp, "tamil")
        self.assertNotIn("h", model.ids)

    def test_by_place_is_worth_1_over_60_and_the_place(self):
        ids = [f"p{n:03d}" for n in range(40)]
        today = mock.Mock(order=[0, 10, 11, 12, 1, *range(13, 20)])
        alone = [20, 21, 22, 23, 1, 24, 25, 26, 27, 28, 29, 0]
        # 0 stands first and twelfth, 1 fifth and fifth: at 60 the second wins, at 10 the first
        self.assertEqual(script.top_place(today, ids, alone, 2), [1, 0])

    def test_by_place_reads_todays_first_hundred(self):
        ids = [f"p{n:03d}" for n in range(60)]
        today = mock.Mock(order=[*range(30, 49), 5])
        self.assertEqual(script.top_place(today, ids, [6, 5], 1), [5])

    def test_the_judged_list_by_place_takes_the_models_first_hundred(self):
        chunks = [*(chunk(f"z{n:02d}", "zorva " + "brast " * n) for n in range(15)),
                  *(chunk(f"y{n:02d}", "quillon " + "brast " * n) for n in range(25)), *pads()]
        model, question, today, scored = self.made(chunks, "zorva")
        alone = script.top_alone(scored.row(*scored.item(question.q)["question"]), model.ids, script.DEEP)
        self.assertGreater(len(alone), 30)
        seen, original = [], script.shown_of

        def spy(listed, *rest):
            seen.append(listed)
            return original(listed, *rest)

        with mock.patch.object(script, "shown_of", spy):
            script.bar_shown(model, today, scored, question, {"lambda": 0.7, "c": 1.0})
        self.assertEqual(seen[1], script.top_place(today, model.ids, alone, script.DEEP))

    def test_the_chosen_list_by_place_takes_the_models_first_hundred(self):
        chunks = [*(chunk(f"z{n:02d}", "zorva " + "brast " * n) for n in range(15)),
                  *(chunk(f"y{n:02d}", "quillon " + "brast " * n) for n in range(25)), *pads()]
        model, question, today, scored = self.made(chunks, "zorva")
        alone = script.top_alone(scored.row(*scored.item(question.q)["question"]), model.ids, script.DEEP)
        seen, original = [], script.top_place

        def spy(today, ids, deep, *rest):
            seen.append(deep)
            return original(today, ids, deep, *rest)

        with mock.patch.object(script, "top_place", spy):
            script.bar_lists(model, today, scored, question.q, [{"lambda": 0.7, "c": 1.0}])
        self.assertEqual(seen, [alone])
        self.assertGreater(len(alone), 30)

    def test_own_words_are_counted_behind_the_chosen_fence(self):
        model, question, today, scored = self.made(passages(), "zorva ferry")
        cover, _x, _e = script.bar_extras(model, today, scored, scored.item(question.q))
        half = model.ids.index("d")
        self.assertTrue(0 < cover[half] < 1)
        self.assertIn(half, today.order[:10])
        # a complete answer in today's first ten, and ten and more passages outside given far more than it
        question.kind, question.worth = "word", {half: 1}
        question.ranges = [[{"path": "d.md", "start_line": 1, "end_line": 1}]]
        outside = {at: 100.0 for at in range(model.n) if at not in cover}
        self.assertGreater(len(outside), 10)
        shared = {"chosen": {b: {"lambda": 0.7, "c": cover[half]} for b in script.BARS},
                  "scored": {b: {"tamil": scored} for b in script.BARS}}
        with mock.patch.dict(script._SHARED, shared), \
                mock.patch.object(script, "bar_extras", lambda *_: (cover, outside, {})):
            own = script.own_words_bar(model, question)["own"]
        self.assertEqual(own["english"]["lost_complete"], 0)        # inside the fence it keeps its place
        self.assertEqual(own["multilingual"]["lost_complete"], 0)

    def test_the_controls_of_a_question_recall_to_100_and_the_right_encodings(self):
        model, question, today, _scored = self.made(passages(), "zorva ferry")
        order = list(range(model.n))
        question.worth = {order[20]: 1}
        stand_in = mock.Mock(order=order)
        shared = {"scored": {b: {"tamil": f"{b} with"} for b in script.BARS},
                  "without": {b: {"tamil": f"{b} without"} for b in script.BARS}}
        with mock.patch.dict(script._SHARED, shared), \
                mock.patch.object(script, "alone_value", lambda _m, scored, _q: scored):
            out = script.control_values(model, stand_in, question, "tamil")
        self.assertEqual(out["today_recall100"], 1.0)               # the right one stands 21st
        for b in script.BARS:
            self.assertEqual(out["alone"][b], f"{b} with")
            self.assertEqual(out["controls"][f"{b}_without_neighbours"], f"{b} without")

    def test_the_words_are_written_in_todays_order(self):
        model = script.Model(passages())
        text = "zorva brast ferry zorva velmora"
        self.assertEqual(bar.words_of(text), model.today(text).words)

    def test_the_lists_of_function_words_and_the_question_without_them(self):
        self.assertEqual((len(script.L33), len(script.L80)), (33, 80))
        self.assertTrue({"the", "with", "such"} <= script.L33)
        self.assertNotIn("where", script.L33)
        self.assertIn("where", script.L80)
        model = script.Model(passages([chunk("e", "where is it such")]))
        for words in (script.L33, script.L80):
            self.assertEqual(script.today_without(model, "the zorva is it", words).words,
                             ["zorva"])
            self.assertEqual(script.today_without(model, "is it such", words).order,
                             model.today("is it such").order)        # no word would remain: as typed
        self.assertEqual(script.today_without(model, "where zorva", script.L33).words, ["where", "zorva"])

    def test_the_count_outside_the_list(self):
        model = script.Model(passages())
        asked = []
        for text in ("where zorva", "unheld zorva", "zorva ferry"):
            question = script.Question("tamil", text, text, lambda row: (None, ""))
            question.worth = {0: 1}
            asked.append(question)
        self.assertEqual(script.bar_word_not_held(model, asked),
                         {"with_a_word_no_passage_holds": 2, "with_such_a_word_outside_L80": 1})

    def test_a_model_without_its_neighbours(self):
        without = bar.PlainModel(self.folder, without_neighbours=True)
        model, question, _today, scored = self.made(passages(), "zorva", backend=without, name="alone")
        row = scored.row(*scored.item(question.q)["question"])
        self.assertIn(model.ids.index("a"), row)
        self.assertNotIn(model.ids.index("b"), row)         # holds a neighbour of the word alone
        self.assertEqual(scored.item(question.q)["words"], [])
        self.assertTrue(scored.head["without_neighbours"])
        full_model, q2, _t, full = self.made(passages(), "zorva", name="full")
        self.assertIn(full_model.ids.index("b"), full.row(*full.item(q2.q)["question"]))
        self.assertEqual(scored.head["identity"], full.head["identity"])
        with self.assertRaises(script.Refused):
            script.Scored(self.tmp / "alone", "multilingual", "tamil", model)
        with self.assertRaises(script.Refused):
            script.Scored(self.tmp / "full", "multilingual", "tamil", model, True)

    def test_the_controls_are_in_no_bars_figure_and_are_compared_as_ruled(self):
        def made(name, controls):
            return {"set": name, "q": name, "answered": True, "today": 0.5,
                    "alone": {"english": 0.9, "multilingual": 0.8},
                    "controls": {"today_without_L33": 0.6, "today_without_L80": controls[name],
                                 "english_without_neighbours": 0.7, "multilingual_without_neighbours": 0.85}}

        records = [made(n, {"text": 1.0, "commerce": 0.8, "tamil": 0.0}) for n in SETS]
        lists = script.summary_controls(records)["lists"]
        today = lists["today_without_L80"]
        self.assertAlmostEqual(today["by_set"]["text"]["difference"], 0.5)
        self.assertAlmostEqual(today["over"]["english"]["difference"], 0.4)
        self.assertAlmostEqual(today["over"]["multilingual"]["difference"], 0.1)
        self.assertTrue(today["over"]["multilingual"]["sets_differ_in_sign"])
        self.assertEqual(today["over"]["multilingual"]["note"], script.MIXED)
        self.assertFalse(today["over"]["english"]["sets_differ_in_sign"])
        less = lists["english_alone_less_today_without_L80"]
        self.assertAlmostEqual(less["over"]["english"]["difference"], 0.0)
        self.assertAlmostEqual(less["by_set"]["tamil"]["difference"], 0.9)
        self.assertEqual(less["outside"]["english"]["sets"], ["tamil"])
        self.assertAlmostEqual(lists["english_alone_less_itself_without_neighbours"]["over"]["english"]["difference"],
                               0.2)
        self.assertAlmostEqual(lists["multilingual_alone_less_today_without_L33"]["over"]["multilingual"]
                               ["difference"], 0.2)
        plain = [record(n, 0.5, text=0.6, commerce=0.7, tamil=0.0) for n in SETS]
        with_controls = [{**r, **{k: made(r["set"], {"text": 1.0, "commerce": 0.8, "tamil": 0.0})[k]
                                  for k in ("alone", "controls")}} for r in plain]
        self.assertEqual(script.merge_bar(plain), script.merge_bar(with_controls))


class CommandBar(unittest.TestCase):
    """encode (with the plain writing in the package's place), choose-bar and
    judge-bar on invented sets."""

    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls.scratch.name).resolve()
        cls.commerce, cls.tamil, cls.stock = invented_sets(cls.tmp)
        cls.judgments, load_text = invented_text(cls.tmp, cls.stock)
        cls.patch = mock.patch.object(script.lists, "load_text", load_text)
        cls.patch.start()
        cls.work = cls.tmp / "work"
        cls.base = ["--work", cls.work, "--commerce", cls.commerce, "--tamil", cls.tamil,
                    "--judgments", cls.judgments]
        for name in SETS:
            code, _o, err = cls.call(script.main, "prepare", *cls.base, "--set", name)
            assert code == 0, err
        near = {w: {cls.stock[(n + 1) % len(cls.stock)]: 0.6} for n, w in enumerate(cls.stock)}
        cls.files = write_model(cls.tmp / "model", cls.stock, near)
        cls.encoded = {}
        cls.without = {}
        for which in ("choosing", "all"):
            for name in script.BARS:
                flags = ["--judging-run"] if which == "all" else []
                cls.encoded[name, which] = cls.tmp / f"enc-{name}-{which}"
                cls.encode(name, cls.encoded[name, which], which, *flags)
                cls.without[name, which] = cls.tmp / f"alone-{name}-{which}"
                cls.encode(name, cls.without[name, which], which, "--without-neighbours", *flags)

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        cls.scratch.cleanup()

    @staticmethod
    def call(main, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main([str(a) for a in argv])
        return code, out.getvalue(), err.getvalue()

    @classmethod
    def encode(cls, name, out, which, *flags):
        args = bar.parser().parse_args([str(a) for a in (
            "encode", "--model-files", cls.files, "--name", name, *cls.base, "--questions", which, *flags,
            "--out", out)])
        with contextlib.redirect_stdout(io.StringIO()):
            bar.encode(args, bar.PlainModel(cls.files, args.without_neighbours))

    def bar_args(self, command, which, out, *more, processes=2, without=None):
        given = [a for b in script.BARS for a in (f"--{b}", self.encoded[b, which])]
        if command != "choose-bar":
            given += [a for b in script.BARS
                      for a in (f"--{b}-without-neighbours", self.without[b, without or which])]
        return self.call(script.main, command, *self.base, "--processes", processes, *given, "--out", out, *more)

    def judged(self, out, chosen=None, first=None, **how):
        first_path, digest = self.first_run()
        if first is not None:
            first_path, digest = first, script.hashlib.sha256(first.read_bytes()).hexdigest()
        with mock.patch.object(script, "FIRST_RECORDS", digest):
            return self.bar_args("judge-bar", "all", out, "--chosen", chosen or self.chosen(), "--first", first_path,
                                 "--judging-run", **how)

    def chosen(self):
        path = self.tmp / "chosen.json"
        if not path.exists():
            code, out, err = self.bar_args("choose-bar", "choosing", path)
            self.assertEqual(code, 0, err)
        return path

    def first_run(self):
        path = self.tmp / "first.json"
        records = []
        args = script.parser().parse_args([str(a) for a in ("choose-bar", *self.base, "--english", "x",
                                                            "--multilingual", "x", "--out", "x")])
        models, questions = script.loaded_sets(args, list(SETS))
        for name in SETS:
            rows = script.judge_rows(models[name][1])
            for q in questions[name]:
                if script.half_of(name, q.q) != script.JUDGING:
                    continue
                q.mark(rows)
                today = models[name][1].today(q.text)
                value = script.ndcg(today.order, q.worth) if q.worth else None
                records.append({"set": name, "q": q.q, "answered": bool(q.worth), "today": value,
                                "values": {f"RM3-{script.MARK_VARIANT}": [value]}})
        if not path.exists():
            path.write_text(json.dumps({"records": records}), encoding="utf-8")
        return path, script.hashlib.sha256(path.read_bytes()).hexdigest()

    def test_choosing_ranks_no_judging_half_and_says_the_counts(self):
        path = self.chosen()
        value = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(value["half"], "choosing")
        self.assertTrue(value["records"])
        self.assertEqual({r["half"] for r in value["records"]}, {"choosing"})
        self.assertEqual(set(value["chosen"]), set(script.BARS))
        for name in SETS:
            self.assertEqual(set(value["questions_with_a_word_no_passage_holds"][name]), {"choosing", "judging"})
        for held in (self.encoded["english", "choosing"],):
            head = json.loads((held / "tamil.json").read_text(encoding="utf-8"))
            _f, asked = script.load_questions("tamil", self.tamil)
            self.assertEqual(set(head["items"]),
                             {q.q for q in asked if script.half_of("tamil", q.q) == "choosing"})

    def test_a_judging_half_is_refused_without_the_flag(self):
        ranked = mock.patch.object(script.Model, "today", side_effect=AssertionError("ranked"))
        with ranked:
            code, _o, err = self.bar_args("choose-bar", "all", self.tmp / "no.json", "--half", "judging")
            self.assertEqual((code, "--judging-run" in err), (1, True), err)
            code, _o, err = self.bar_args("judge-bar", "all", self.tmp / "no-judge.json", "--chosen",
                                          self.tmp / "absent.json", "--first", self.tmp / "absent.json")
            self.assertEqual((code, "--judging-run" in err), (1, True), err)
        with mock.patch.object(bar.PlainModel, "documents", side_effect=AssertionError("encoded")):
            with self.assertRaises(script.Refused):
                self.encode("english", self.tmp / "no-enc", "all")
        self.assertFalse((self.tmp / "no.json").exists() or (self.tmp / "no-judge.json").exists()
                         or (self.tmp / "no-enc").exists())

    def test_the_judging_run(self):
        chosen = self.chosen()
        first, digest = self.first_run()
        out = self.tmp / "judged.json"
        with mock.patch.object(script, "FIRST_RECORDS", digest):
            code, said, err = self.bar_args("judge-bar", "all", out, "--chosen", chosen, "--first", first,
                                            "--judging-run")
        self.assertEqual(code, 0, err)
        value = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual({r["half"] for r in value["records"]}, {"judging"})
        self.assertEqual(value["lists_that_disagree_with_the_scoring"], 0)
        self.assertEqual(set(value["marks"]), set(script.BARS))
        self.assertEqual(value["limit_of_the_fenced_form"], script.BEHIND)
        self.assertIn("questions_with_a_word_no_passage_holds", value)
        for name in SETS:
            row = value["cost"]["english"][name]
            self.assertGreater(row["entry_bytes"], 0)
            self.assertGreater(row["of_reference"], 0)
            self.assertEqual(set(row["seconds_added_to_a_question"]), set(script.BAR_FORMS))
        self.assertTrue(script.beside(out, "records").exists() and script.beside(out, "marks").exists())
        for listed in value["shown"]["english"].values():
            self.assertEqual(set(listed["over_the_bar"]["by_set"]), {"text", "commerce"})
        own = value["marks"]["english"]["own"]
        self.assertEqual(set(own), {"choosing", "judging"})

    def test_other_encodings_or_other_first_records_are_refused(self):
        chosen = self.chosen()
        first, digest = self.first_run()
        value = json.loads(chosen.read_text(encoding="utf-8"))
        value["encoded"]["english"]["text"]["entries_sha256"] = "0" * 64
        changed = self.tmp / "changed-chosen.json"
        changed.write_text(json.dumps(value), encoding="utf-8")
        with mock.patch.object(script, "FIRST_RECORDS", digest):
            code, _o, err = self.bar_args("judge-bar", "all", self.tmp / "j1.json", "--chosen", changed,
                                          "--first", first, "--judging-run")
        self.assertEqual((code, "not encoded as" in err), (1, True), err)
        code, _o, err = self.bar_args("judge-bar", "all", self.tmp / "j2.json", "--chosen", chosen,
                                      "--first", first, "--judging-run")
        self.assertEqual((code, "another digest" in err), (1, True), err)
        with mock.patch.object(script, "FIRST_RECORDS", digest):
            code, _o, err = self.bar_args("judge-bar", "choosing", self.tmp / "j3.json", "--chosen", chosen,
                                          "--first", first, "--judging-run")
        self.assertEqual((code, "not encoded" in err), (1, True), err)

    def test_nothing_is_written_over(self):
        path = self.chosen()
        code, _o, err = self.bar_args("choose-bar", "choosing", path)
        self.assertEqual((code, "exists" in err), (1, True), err)
        with self.assertRaises(script.Refused):
            self.encode("english", self.encoded["english", "choosing"], "choosing")

    # -- the mends (rulings 22 to 29)

    def test_an_encoding_without_the_judging_questions_is_refused_before_any_list(self):
        chosen = self.chosen()
        first, digest = self.first_run()
        ranked = mock.patch.object(script.Model, "today", side_effect=AssertionError("ranked"))
        with mock.patch.object(script, "FIRST_RECORDS", digest), ranked:
            for n, (which, without) in enumerate((("choosing", "all"), ("all", "choosing"))):
                code, _o, err = self.bar_args("judge-bar", which, self.tmp / f"early{n}.json", "--chosen", chosen,
                                              "--first", first, "--judging-run", without=without)
                self.assertEqual((code, "not encoded" in err), (1, True), err)

    def test_encodings_with_and_without_neighbours_do_not_stand_for_each_other(self):
        chosen = self.chosen()
        first, digest = self.first_run()
        with mock.patch.dict(self.without, {(b, "all"): self.encoded[b, "all"] for b in script.BARS}), \
                mock.patch.object(script, "FIRST_RECORDS", digest):
            code, _o, err = self.judged(self.tmp / "swapped.json")
        self.assertEqual((code, "each other's place" in err), (1, True), err)

    def test_the_result_names_the_settings_today_recall_and_the_controls(self):
        out = self.tmp / "named.json"
        code, _o, err = self.judged(out)
        self.assertEqual(code, 0, err)
        value = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(value["chosen_settings"], json.loads(self.chosen().read_text(encoding="utf-8"))["chosen"])
        records = value["records"]
        for name in SETS:
            held = [r for r in records if r["set"] == name and r["answered"]]
            want = sum(r["today_recall100"] for r in held) / len(held)
            for listed in value["shown"]["multilingual"].values():
                self.assertAlmostEqual(listed["by_set"][name]["recall100_today"], want)
        lists = value["controls"]["lists"]
        self.assertEqual(sorted(lists), sorted(
            ["today_without_L33", "today_without_L80", *(f"{b}_{k}" for b in script.BARS for k in (
                "without_neighbours", "alone_less_today_without_L80", "alone_less_today_without_L33",
                "alone_less_itself_without_neighbours"))]))
        self.assertEqual(set(lists["today_without_L80"]["over"]), set(script.BARS))
        self.assertEqual(set(lists["english_without_neighbours"]["by_set"]), set(SETS))
        self.assertEqual(lists["english_without_neighbours"]["over"]["english"]["figure_is_over"],
                         ["text", "commerce"])
        self.assertEqual(value["controls"]["decides"], "nothing")
        self.assertEqual(set(value["encoded_without_neighbours"]), set(script.BARS))

    def test_the_controls_command_runs_on_the_choosing_halves_alone(self):
        out = self.tmp / "controls.json"
        code, _o, err = self.bar_args("controls-bar", "choosing", out)
        self.assertEqual(code, 0, err)
        value = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual({r["half"] for r in value["records"]}, {"choosing"})
        self.assertEqual({tuple(r["bars"]) for r in value["records"]}, {()})
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.bar_args("controls-bar", "choosing", self.tmp / "no-c.json", "--half", "judging")

    def test_each_bar_is_judged_at_its_own_setting(self):
        value = json.loads(self.chosen().read_text(encoding="utf-8"))
        value["chosen"] = {"english": {"lambda": 0.3, "c": 0.5}, "multilingual": {"lambda": 0.7, "c": 1.0}}
        other = self.tmp / "two-settings.json"
        other.write_text(json.dumps(value), encoding="utf-8")
        seen, original = [], script.bar_shown

        def spy(model, today, scored, question, setting):
            seen.append((scored.head["model"], setting))
            return original(model, today, scored, question, setting)

        with mock.patch.object(script, "bar_shown", spy):
            code, _o, err = self.judged(self.tmp / "two.json", chosen=other, processes=1)
        self.assertEqual(code, 0, err)
        self.assertTrue(seen)
        for name, setting in seen:
            self.assertEqual(setting, value["chosen"][name])

    def test_the_english_bars_own_words_count_its_own_sets(self):
        original = script.own_words_bar

        def lost_on_tamil(model, question):
            out = original(model, question)
            for counts in out["own"].values():
                counts["right_lost_a_place"] = int(question.set == "tamil")
            return out

        out = self.tmp / "own.json"
        with mock.patch.object(script, "own_words_bar", lost_on_tamil):
            code, _o, err = self.judged(out, processes=1)
        self.assertEqual(code, 0, err)
        marks = json.loads(out.read_text(encoding="utf-8"))["marks"]
        self.assertTrue(marks["english"]["marks"]["own_words"])
        self.assertFalse(marks["multilingual"]["marks"]["own_words"])

    def test_todays_figures_are_held_to_the_first_run_after_the_records_are_written(self):
        first, _digest = self.first_run()
        records = json.loads(first.read_text(encoding="utf-8"))["records"]
        one = next(r for r in records if r["answered"])
        one["today"] += 0.5
        other = self.tmp / "other-first.json"
        other.write_text(json.dumps({"records": records}), encoding="utf-8")
        out = self.tmp / "held.json"
        code, _o, err = self.judged(out, first=other)
        self.assertEqual((code, "not those of the first run" in err), (1, True), err)
        self.assertTrue(script.beside(out, "records").exists())
        self.assertFalse(script.beside(out, "marks").exists() or out.exists())


@unittest.skipUnless(HAS_PACKAGE, "the makers' package (model2vec) is not installed here; "
                                  "the check against it runs in its own environment")
class AgainstThePackage(Scratch):
    def test_the_package_and_the_plain_writing_agree_on_an_invented_model(self):
        folder = write_model(self.tmp / "m", WORDS, NEAR)
        package, plain = bar.PackageModel(folder), bar.PlainModel(folder)
        texts = [c["text"] for c in passages()]
        package.documents(texts)
        plain.documents(texts)
        a, b = package.scores("zorva ferry"), plain.scores("zorva ferry")
        self.assertEqual(list(a[0]), list(b[0]))
        for x, y in zip(a[1], b[1]):
            self.assertAlmostEqual(x, y, places=5)
        self.assertAlmostEqual(a[2], b[2], places=5)

    def test_the_bytes_of_entries_count_their_places(self):
        package = bar.PackageModel(write_model(self.tmp / "m", WORDS, NEAR))
        texts = [c["text"] for c in passages()]
        made = package.documents(texts)
        self.assertEqual(made["entry_bytes"], 8 * made["entries"] + 4 * (len(texts) + 1))

    def test_without_neighbours_the_package_and_the_plain_writing_agree(self):
        folder = write_model(self.tmp / "m", WORDS, NEAR)
        package, plain = bar.PackageModel(folder, True), bar.PlainModel(folder, True)
        texts = [c["text"] for c in passages()]
        self.assertEqual(package.documents(texts)["entries"], plain.documents(texts)["entries"])
        a, b = package.scores("zorva ferry"), plain.scores("zorva ferry")
        self.assertEqual(list(a[0]), list(b[0]))
        for x, y in zip(a[1], b[1]):
            self.assertAlmostEqual(x, y, places=5)


if __name__ == "__main__":
    unittest.main()
