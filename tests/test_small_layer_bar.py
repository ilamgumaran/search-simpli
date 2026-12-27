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
        self.assertEqual(script.bar_word_not_held(model, [question, other]), 1)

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
        self.assertEqual(marks["english"]["marks"],
                         {"gain": True, "against_rival": True, "own_words": True, "never_widened": True,
                          "harm": True})
        self.assertAlmostEqual(marks["multilingual"]["mean"], 0.1 / 3 * 1.0)
        self.assertFalse(marks["multilingual"]["marks"]["gain"])
        self.assertFalse(marks["multilingual"]["marks"]["harm"])
        own["english"]["choosing"]["right_lost_a_place"] = 1
        self.assertFalse(script.marks_bar(records, first, own)["english"]["marks"]["own_words"])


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
        for which in ("choosing", "all"):
            for name in script.BARS:
                out = cls.tmp / f"enc-{name}-{which}"
                cls.encode(name, out, which, *(["--judging-run"] if which == "all" else []))
                cls.encoded[name, which] = out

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
            bar.encode(args, bar.PlainModel(cls.files))

    def bar_args(self, command, which, out, *more):
        return self.call(script.main, command, *self.base, "--processes", 2,
                         *[a for b in script.BARS for a in (f"--{b}", self.encoded[b, which])],
                         "--out", out, *more)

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


if __name__ == "__main__":
    unittest.main()
