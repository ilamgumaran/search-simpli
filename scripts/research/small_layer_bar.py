#!/usr/bin/env python3
"""HYP-8, the bar (S8-T40): the encoding step for two small models from outside.

This is the only file that imports the makers' package, and it does so only
inside `PackageModel`; the rest, and `scripts/research/small_layer.py`, are the
standard library alone. It runs in the makers' environment, with the network off:

    HF_HUB_OFFLINE=1 <environment>/python -I small_layer_bar.py encode ...
    HF_HUB_OFFLINE=1 <environment>/python -I small_layer_bar.py check ...

`encode` writes, outside the repository, what the program's `choose-bar` and
`judge-bar` read: for every question of the halves asked for, the model's score
of the whole question against every visible passage, and of each of its words
with the most that word could score. Passages are named by their place in the
program's list, questions by their digest, words by their place in the
question's sorted word list; no text of a question or a passage is written.

`check` holds a plain-Python writing of the models' arithmetic (`PlainModel`,
from the package's public source) against the package on invented texts. It is
a check and enters no figure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
import unicodedata
from array import array
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                      # `-I` leaves the script's folder out
import small_layer as layer  # noqa: E402

MODEL_FILES = ("config.json", "model.safetensors", "tokenizer.json")
PACKAGES = ("model2vec", "model2vec-rs", "numpy", "scipy", "tokenizers")
POOL_EXPONENT = 0.7          # the package's encode_document passes this, not a file's value
TEXT_SET = "text"


def file_digests(folder: Path) -> dict:
    return {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in MODEL_FILES}


def passage_text(set_name: str, path: str, text: str) -> str:
    """A passage as a model reads it (S8-T40 rulings 4 and 16): the title is one the
    set itself gives. The text set: the words today's title part reads from the
    path, a space, the text. The two others: the text alone."""
    if set_name == TEXT_SET:
        return " ".join(layer.core._title_tokens(path, ())) + " " + text
    return text


# ---------------------------------------------------------------- the models' arithmetic, written plainly

class PlainTokenizer:
    """The makers' splitting into word pieces for these two models' files: added
    tokens first, then BERT's cleaning, lower-casing and splitting, an optional
    cut into runs of a fixed length, and greedy longest-match word pieces."""

    def __init__(self, value: dict):
        model, norm = value["model"], value["normalizer"]
        if model["type"] != "WordPiece" or norm["type"] != "BertNormalizer":
            raise layer.Refused("The plain writing does not know this kind of tokenizer.")
        self.vocab = model["vocab"]
        self.prefix = model["continuing_subword_prefix"]
        self.longest = model["max_input_chars_per_word"]
        self.unk = self.vocab[model["unk_token"]]
        self.lowercase = norm["lowercase"]
        self.strip = norm["strip_accents"] if norm["strip_accents"] is not None else norm["lowercase"]
        self.clean = norm["clean_text"]
        self.chinese = norm["handle_chinese_chars"]
        pre = value["pre_tokenizer"]
        steps = pre["pretokenizers"] if pre["type"] == "Sequence" else [pre]
        self.fixed = next((s["length"] for s in steps if s["type"] == "FixedLength"), None)
        self.added = {}
        for token in value.get("added_tokens", []):
            self.added[token["content"]] = token["id"]
        self.added_longest: dict[str, int] = {}
        for content in self.added:
            first = content[0]
            self.added_longest[first] = max(self.added_longest.get(first, 0), len(content))
        lengths = sorted(len(token) for token in set(self.vocab) | set(self.added))
        half = len(lengths) // 2
        self.median = (1 if not lengths else lengths[half] if len(lengths) % 2
                       else (lengths[half - 1] + lengths[half]) // 2)

    @staticmethod
    def _is_punct(c: str) -> bool:
        o = ord(c)
        if 33 <= o <= 47 or 58 <= o <= 64 or 91 <= o <= 96 or 123 <= o <= 126:
            return True
        return unicodedata.category(c).startswith("P")

    @staticmethod
    def _is_chinese(c: str) -> bool:
        o = ord(c)
        return any(a <= o <= b for a, b in (
            (0x4E00, 0x9FFF), (0x3400, 0x4DBF), (0x20000, 0x2A6DF), (0x2A700, 0x2B73F),
            (0x2B740, 0x2B81F), (0x2B920, 0x2CEAF), (0xF900, 0xFAFF), (0x2F800, 0x2FA1F)))

    def normalized(self, text: str) -> str:
        out = []
        for c in text:
            if self.clean:
                if c not in "\t\n\r" and (c in "\0\ufffd" or unicodedata.category(c).startswith("C")):
                    continue
                if c in "\t\n\r" or c.isspace():
                    out.append(" ")
                    continue
            out.append(f" {c} " if self.chinese and self._is_chinese(c) else c)
        value = "".join(out)
        if self.strip:
            value = "".join(c for c in unicodedata.normalize("NFD", value) if unicodedata.category(c) != "Mn")
        return "".join(c.lower() for c in value) if self.lowercase else value

    def _words(self, text: str):
        word = []
        for c in self.normalized(text):
            if c.isspace() or self._is_punct(c):
                if word:
                    yield "".join(word)
                    word = []
                if not c.isspace():
                    yield c
            else:
                word.append(c)
        if word:
            yield "".join(word)

    def _pieces(self, word: str) -> list[int]:
        if len(word) > self.longest:
            return [self.unk]
        out, start = [], 0
        while start < len(word):
            end = len(word)
            while end > start:
                piece = (self.prefix if start else "") + word[start:end]
                if piece in self.vocab:
                    break
                end -= 1
            if end == start:
                return [self.unk]
            out.append(self.vocab[piece])
            start = end
        return out

    def _span(self, text: str) -> list[int]:
        out: list[int] = []
        for word in self._words(text):
            step = self.fixed or len(word)
            for n in range(0, len(word), step):
                out += self._pieces(word[n:n + step])
        return out

    def ids(self, text: str, max_length: int) -> list[int]:
        """The ids pooling sees: the text cut to `max_length` times the median piece
        length in characters, its ids to `max_length`, and the unknown piece dropped."""
        text = text[: max_length * self.median]
        out: list[int] = []
        start = at = 0
        while at < len(text):
            found = None
            for length in range(self.added_longest.get(text[at], 0), 0, -1):
                if text[at:at + length] in self.added:
                    found = length
                    break
            if found:
                out += self._span(text[start:at])
                out.append(self.added[text[at:at + found]])
                at += found
                start = at
            else:
                at += 1
        out += self._span(text[start:])
        return [i for i in out[:max_length] if i != self.unk]


class PlainModel:
    """A model's files read and worked with the standard library alone."""

    def __init__(self, folder: Path, without_neighbours: bool = False):
        self.without_neighbours = without_neighbours
        config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
        self.k1 = config["k1"]
        self.norm_coefficient = config["norm_coefficient"]
        self.length_exponent = config["length_exponent"]
        self.max_length = config["max_length"]
        self.tokenizer = PlainTokenizer(json.loads((folder / "tokenizer.json").read_text(encoding="utf-8")))
        data = (folder / "model.safetensors").read_bytes()
        size = int.from_bytes(data[:8], "little")
        header = json.loads(data[8:8 + size])
        body = memoryview(data)[8 + size:]

        def tensor(name, code):
            entry = header[name]
            begin, end = entry["data_offsets"]
            out = array(code)
            out.frombytes(body[begin:end])
            if sys.byteorder != "little":
                out.byteswap()
            return out

        self.indptr = tensor("embeddings.indptr", "q")
        self.indices = tensor("embeddings.indices", "i")
        self.data = tensor("embeddings.data", "f")
        self.identity = {"files": file_digests(folder), "plain": True}
        self.postings: dict[int, list] = {}
        self.passages = 0

    def row(self, piece: int):
        """A piece's code; without neighbours, its own value on itself alone."""
        begin, end = self.indptr[piece], self.indptr[piece + 1]
        held = zip(self.indices[begin:end], self.data[begin:end])
        return [(c, v) for c, v in held if c == piece] if self.without_neighbours else held

    def own(self, piece: int) -> float:
        return math.fsum(v for column, v in self.row(piece) if column == piece)

    def _counts(self, ids: list[int]) -> list:
        counts: dict[int, int] = {}
        for i in ids:
            counts[i] = counts.get(i, 0) + 1
        return sorted(counts.items())

    def document_of(self, ids: list[int]) -> dict[int, float]:
        counts = self._counts(ids)
        length = 0.0
        sums: dict[int, float] = {}
        for piece, count in counts:
            length += count * self.own(piece)
            for column, value in self.row(piece):
                sums[column] = sums.get(column, 0.0) + count * value
        dampened = max(length, 1.0) ** -self.length_exponent
        out = {}
        for column, total in sorted(sums.items()):
            weight = total ** POOL_EXPONENT * dampened if total > 0 else 0.0
            if weight > 0:
                out[column] = (self.k1 + 1) / (1 + self.k1 / weight)
        return out

    def query_of(self, ids: list[int]) -> dict[int, float]:
        out = {}
        for piece, count in self._counts(ids):
            own = self.own(piece)
            if own > 0:
                out[piece] = math.sqrt(count) * own ** self.norm_coefficient
        return out

    def document(self, text: str) -> dict[int, float]:
        return self.document_of(self.tokenizer.ids(text, self.max_length))

    def query(self, text: str) -> dict[int, float]:
        return self.query_of(self.tokenizer.ids(text, self.max_length))

    # -- the three things the writing step asks of a model
    def documents(self, texts: list[str]) -> dict:
        self.postings, self.passages = {}, len(texts)
        digest, entries = hashlib.sha256(), 0
        for at, text in enumerate(texts):
            for column, value in self.document(text).items():
                self.postings.setdefault(column, []).append((at, value))
                digest.update(array("I", [at, column]).tobytes() + array("f", [value]).tobytes())
                entries += 1
        return {"entries": entries, "entry_bytes": 8 * entries + 4 * (len(texts) + 1),
                "entries_sha256": digest.hexdigest()}

    def scores(self, text: str) -> tuple[array, array, float]:
        """(places, values) of the text against every passage held, and the most it
        could score against any passage."""
        query = self.query(text)
        out: dict[int, float] = {}
        for column, weight in query.items():
            for at, value in self.postings.get(column, ()):
                out[at] = out.get(at, 0.0) + weight * value
        places = sorted(at for at, value in out.items() if value != 0.0)
        return (array("I", places), array("f", (out[at] for at in places)),
                math.fsum(query.values()) * (self.k1 + 1))


class PackageModel:
    """The same three things done by the makers' own package. `without_neighbours`
    keeps of every piece's code its own value on itself alone (the diagonal of the
    table) and every setting as it is: a control, and no model of the makers."""

    def __init__(self, folder: Path, without_neighbours: bool = False):
        from importlib import metadata

        from model2vec.sparse import SparseStaticModel
        self.model = SparseStaticModel.from_pretrained(str(folder), force_download=False)
        self.without_neighbours = without_neighbours
        if without_neighbours:
            from scipy.sparse import csr_matrix, diags
            held = self.model
            own = held.embedding.diagonal().astype("float32")
            self.model = SparseStaticModel(
                vectors=csr_matrix(diags(own), dtype="float32"), tokenizer=held.tokenizer,
                max_length=held.max_length, k1=held.k1, norm_coefficient=held.norm_coefficient,
                length_exponent=held.length_exponent)
        self.k1 = self.model.k1
        self.identity = {"files": file_digests(folder),
                         "packages": {name: metadata.version(name) for name in PACKAGES},
                         "python": sys.version.split()[0]}
        self.matrix = None

    def documents(self, texts: list[str]) -> dict:
        import numpy
        held = self.model.encode_document(texts)
        held.sort_indices()
        digest = hashlib.sha256()
        for part, kind in ((held.indptr, numpy.int64), (held.indices, numpy.int32), (held.data, numpy.float32)):
            digest.update(numpy.ascontiguousarray(part, dtype=kind).tobytes())
        self.matrix = held.T.tocsr()
        return {"entries": int(held.nnz),
                "entry_bytes": int(held.data.nbytes + held.indices.nbytes + held.indptr.nbytes),
                "entries_sha256": digest.hexdigest()}

    def scores(self, text: str) -> tuple[array, array, float]:
        query = self.model.encode_query([text])
        product = (query @ self.matrix).tocsr()
        product.sort_indices()
        product.eliminate_zeros()
        return (array("I", product.indices.tolist()), array("f", product.data.tolist()),
                math.fsum(query.data.tolist()) * (self.k1 + 1))


# ---------------------------------------------------------------- writing what the program reads

def words_of(text: str) -> list[str]:
    """The question's words as `Model.today` lists them."""
    return sorted(set(layer.core.tokenize(text)))


def write_scored(backend, name: str, set_name: str, model: "layer.Model", questions: list, out: Path,
                 which: str) -> dict:
    """One set for one model: `<set>.rows` (for each row its places, then its
    values) and `<set>.json`. Both are new files."""
    out.mkdir(parents=True, exist_ok=True)
    rows_path, head_path = out / f"{set_name}.rows", out / f"{set_name}.json"
    if rows_path.exists() or head_path.exists():
        raise layer.Refused("A file of the encoding is there already.")
    texts = [passage_text(set_name, c["path"], c["text"]) for c in model.chunks]
    began = time.perf_counter()
    made = backend.documents(texts)
    encode_seconds = time.perf_counter() - began
    digest = hashlib.sha256()
    items: dict = {}
    not_as_typed = 0
    with rows_path.open("xb") as handle:
        def put(places, values):
            offset = handle.tell()
            for part in (places, values):
                data = part.tobytes()
                handle.write(data)
                digest.update(data)
            return [offset, len(places)]

        for question in sorted(questions, key=lambda q: q.q):
            began = time.perf_counter()
            places, values, _most = backend.scores(question.text)
            alone = time.perf_counter() - began
            whole = put(places, values)
            rows, spent = [], 0.0
            # the control is taken in the form *alone* only: no word of it is scored
            for word in () if backend.without_neighbours else words_of(question.text):
                began = time.perf_counter()
                places, values, most = backend.scores(word)
                spent += time.perf_counter() - began
                rows.append(put(places, values) + [most])
                not_as_typed += word not in question.text.lower()
            items[question.q] = {"question": whole, "words": rows, "seconds_alone": alone,
                                 "seconds_words": spent}
    head = {"model": name, "set": set_name, "questions_of": which, "passages": model.n,
            "ids_sha256": layer.sha("\n".join(model.ids)), "rows_sha256": digest.hexdigest(),
            "byteorder": sys.byteorder, "identity": backend.identity, "encode_seconds": encode_seconds,
            "words_not_as_typed": not_as_typed, "items": items, **made}
    if backend.without_neighbours:
        head["without_neighbours"] = True
    sha = layer.write_new(head_path, head)
    return {"set": set_name, "passages": model.n, "questions": len(items), "words_not_as_typed": not_as_typed,
            "encode_seconds": round(encode_seconds, 1), "entries": made["entries"],
            "entry_bytes": made["entry_bytes"], "entries_sha256": made["entries_sha256"],
            "rows_sha256": digest.hexdigest(), "head_sha256": sha, "rows_bytes": rows_path.stat().st_size}


def encode(args, backend=None) -> None:
    if args.questions != layer.CHOOSING:
        layer.require_half(layer.JUDGING, args.judging_run)
    names = args.sets.split(",")
    if not set(names) <= set(layer.SETS):
        raise layer.Refused("--sets names a set that is not one of the three.")
    work, out, files = args.work.resolve(), args.out.resolve(), args.model_files.resolve()
    folders = [p.resolve() for p in (args.commerce, args.tamil) if p is not None]
    layer.check_places([out], folders + [files])
    models, questions = layer.loaded_sets(args, names)
    backend = backend or PackageModel(files, args.without_neighbours)
    if backend.without_neighbours != args.without_neighbours:
        raise layer.Refused("The model read is not the one --without-neighbours asks for.")
    for name in names:
        asked = [q for q in questions[name]
                 if args.questions == "all" or layer.half_of(name, q.q) == layer.CHOOSING]
        said = write_scored(backend, args.name, name, models[name][1], asked, out, args.questions)
        print(json.dumps(said, sort_keys=True), flush=True)


# ---------------------------------------------------------------- the check against the package

# Invented for this check; they are no set's text.
INVENTED = (
    "A zorva keeps the quillon dry on rainy brast days.",
    "Blue velmora armchair, seats 2, width 140 cm, not for outdoor use!",
    "He did NOT repair the ferry's lantern; nobody else could.",
    "Café naïveté, Ångström façade: déjà-vu at 3.5% (approx.)",
    "snake_case and CamelCase e-mail@example.invalid http://example.invalid/a?b=1",
    "[UNK] [PAD] [MASK] [CLS] stand written in this text",
    "tabs\tand\nlines\r\nand\u00a0odd\u200dspaces\u200c here\u0007",
    "இன்று மழை பெய்தது, ஆனால் படகு வரவில்லை.",
    "நீலக் கதவு திறக்கப்படவில்லை என்று அவர் சொன்னார்",
    "东京の天気は晴れです。漢字とカタカナとひらがな",
    "Straße, İstanbul, ﬁle, ΣΟΦΙΑ ΣΟΦΟΣ, Москва",
    "x" * 130 + " and " + "antidisestablishmentarian" * 6,
    "😀 emoji © ® ™ ½ ² ⁵ —–… «quoted» ‘single’",
    " ".join(["zorva quillon brast velmora ferry lantern"] * 900),
    "",
    "   ",
    "the and of to in",
)
QUERIES = ("ferry", "armchair", "quillon", "வரவில்லை", "कुछ", "not", "don't", "naïve café", "140",
           "zorva quillon brast", "lantern repair", "天気", "the", "cannot", "unrepaired", "[MASK]")


def worst(a: dict, b: dict) -> float:
    return max((abs(a.get(k, 0.0) - b.get(k, 0.0)) for k in set(a) | set(b)), default=0.0)


def check(args) -> None:
    folder = args.model_files.resolve()
    package, plain = PackageModel(folder), PlainModel(folder)
    from tokenizers import Tokenizer
    makers = Tokenizer.from_str(package.model.tokenizer.to_str())
    makers.no_truncation()
    makers.no_padding()

    def theirs(text: str) -> list[int]:
        cut = text[: plain.max_length * plain.tokenizer.median]
        ids = makers.encode(cut, add_special_tokens=False).ids[: plain.max_length]
        return [i for i in ids if i != plain.tokenizer.unk]

    def as_dict(row) -> dict:
        return dict(zip(row.indices.tolist(), row.data.tolist()))

    out = {"documents": {}, "queries": {}}
    texts = list(INVENTED) + list(QUERIES)
    for kind, held, encode_with, own, from_ids in (
            ("documents", list(INVENTED), package.model.encode_document, plain.document, plain.document_of),
            ("queries", list(QUERIES), package.model.encode_query, plain.query, plain.query_of)):
        matrix = encode_with(held)
        said = {"texts": len(held), "same_places_by_plain_pieces": 0, "same_places_by_package_pieces": 0,
                "greatest_difference_by_plain_pieces": 0.0, "greatest_difference_by_package_pieces": 0.0,
                "entries": 0}
        for n, text in enumerate(held):
            want = as_dict(matrix[n])
            said["entries"] += len(want)
            for label, got in (("plain", own(text)), ("package", from_ids(theirs(text)))):
                said[f"same_places_by_{label}_pieces"] += set(got) == set(want)
                key = f"greatest_difference_by_{label}_pieces"
                said[key] = max(said[key], worst(got, want))
        out[kind] = said
    out["pieces"] = {"texts": len(texts),
                     "same_as_the_package_tokenizer": sum(plain.tokenizer.ids(t, plain.max_length) == theirs(t)
                                                          for t in texts)}
    # the product and s, on the invented documents
    package.documents(list(INVENTED))
    plain.documents(list(INVENTED))
    greatest, difference, scored = 0.0, 0.0, 0
    for text in QUERIES:
        places, values, most = package.scores(text)
        ours_places, ours_values, ours_most = plain.scores(text)
        a, b = dict(zip(places, values)), dict(zip(ours_places, ours_values))
        difference = max(difference, worst(a, b), abs(most - ours_most))
        scored += len(a)
        if most:
            greatest = max(greatest, max((v / most for v in a.values()), default=0.0))
    out["products"] = {"queries": len(QUERIES), "scores": scored, "greatest_difference": difference,
                       "greatest_s": greatest}
    out["identity"] = package.identity
    print(json.dumps(out, sort_keys=True))


def parser() -> argparse.ArgumentParser:
    top = layer.public.Parser(description="HYP-8, the bar: encoding.", allow_abbrev=False)
    subs = top.add_subparsers(dest="command", required=True)
    sub = subs.add_parser("encode", allow_abbrev=False)
    sub.add_argument("--model-files", type=Path, required=True)
    sub.add_argument("--name", required=True, choices=layer.BARS)
    sub.add_argument("--work", type=Path, required=True)
    sub.add_argument("--commerce", type=Path)
    sub.add_argument("--tamil", type=Path)
    sub.add_argument("--judgments", type=Path)
    sub.add_argument("--sets", default=",".join(layer.SETS))
    sub.add_argument("--questions", default=layer.CHOOSING, choices=(layer.CHOOSING, "all"))
    sub.add_argument("--judging-run", action="store_true")
    sub.add_argument("--without-neighbours", action="store_true")
    sub.add_argument("--out", type=Path, required=True)
    sub = subs.add_parser("check", allow_abbrev=False)
    sub.add_argument("--model-files", type=Path, required=True)
    return top


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        (encode if args.command == "encode" else check)(args)
    except (layer.Refused, layer.lists.Refused) as refusal:
        print(f"small_layer_bar: {refusal}", file=sys.stderr)
        return 1
    except Exception as error:      # a message could show a set's text or a folder
        where = []
        trace = error.__traceback__
        while trace is not None:
            where.append(f"{trace.tb_frame.f_code.co_name}:{trace.tb_lineno}")
            trace = trace.tb_next
        print(f"small_layer_bar: failed ({type(error).__name__} at {' '.join(where)}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
