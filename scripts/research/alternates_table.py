#!/usr/bin/env python3
"""Tables of alternate terms, made once from a small model's files (S8-T75).

    alternates_table.py make   --corpus NAME [--folder DIR] --way WAY --model-files DIR
                               [--any-script] [--package] --out DIR
    alternates_table.py count  --corpus NAME [--folder DIR] --table FILE [--beside FILE ...] --out FILE
    alternates_table.py sample --table FILE --model-files DIR --pairs N --out FILE

NAME is `invented` (the repository's own generated folder), `tamil` or `commerce`
(downloaded; `--folder` names where). **Only texts are read:** the generator, the
`corpus-*.json` files, `product.csv`. No question, judgement or grade is opened.

WAY is one of three:

- `alone`:  the word given to the model as a passage of one word;
- `pieces`: the mean of the rows the model's table holds for the word's pieces,
  with nothing of the model's own arithmetic;
- `inside`: the mean of the model's vectors of up to 8 windows, each the word with
  up to 5 words on either side, from passages that hold it. With a model that has
  no layers (both of S8-T40's) a window's vector is only the sum of its words': the
  word takes no sense from its neighbours, they are added to it.

Then the nearest words by cosine: at most 5, none under 0.4, and of the word's own
script unless `--any-script`. The table is `word<TAB>alternate<TAB>strength`, the
strength being the cosine.

`--package` works the model through its makers' package, with the network off
(`HF_HUB_OFFLINE=1`); without it the plain writing of `small_layer_bar.py` is used
and the standard library is enough. A table holds its corpus's words, so `--out`
lies outside the repository and is always new. What is printed is counts only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import resource
import sys
import time
import unicodedata
import zlib
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _folder in (ROOT / "src", ROOT / "scripts", ROOT / "scripts" / "research"):
    sys.path.insert(0, str(_folder))

import gen_text_search_corpus as invented  # noqa: E402
import prepare_wands_smoke as products  # noqa: E402
import public_set_run as public  # noqa: E402
import small_layer_bar as bar  # noqa: E402
from search_platform import analyzer_v3, core, verb_forms  # noqa: E402

CORPORA = ("invented", "tamil", "commerce")
WAYS = ("alone", "pieces", "inside")
MOST = 5                 # alternates a word, at most
FLOOR = 0.4              # the least cosine
FLOORS = (0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
WORDS = 10_000           # words of the vocabulary, at most: those in most passages
WINDOWS, SIDE = 8, 5     # windows of a word, words on either side
PRODUCT_CHARS = 1_500    # as the commerce set was read before
NEW_WORDS = 100          # words taken as new, for the cost of a change
TOPS = (5, 30)           # the texts-alone association's first words
KINDS = ("engine form", "same beginning", "near spelling", "other script, same sounds",
         "other script", "none of these")


class Refused(Exception):
    pass


# ---------------------------------------------------------------- the texts and their words

def passages_of(corpus: str, folder: Path | None) -> list[str]:
    """The passages of a corpus, in a fixed order; texts alone."""
    if corpus == "invented":
        out = []
        for path, data in sorted(invented.build_corpus().items()):
            out += [chunk[2] for chunk in core.file_chunks(path, data.decode("utf-8", "replace"))]
        return out
    if folder is None:
        raise Refused("A downloaded corpus needs its --folder.")
    if corpus == "tamil":
        rows = public.by_id(public.read_rows(folder, "corpus"), "corpus")
        return [rows[key] for key in sorted(rows)]
    rows = {row["product_id"]: row for row in products._read_tsv(folder / "product.csv")}
    return [products._render_product(rows[key], PRODUCT_CHARS) for key in sorted(rows)]


@lru_cache(maxsize=None)
def script_of(word: str) -> str:
    """The one script of a word's letters, by their Unicode names; `mixed` or `none`."""
    found = {unicodedata.name(c, "?").split(" ")[0] for c in word if unicodedata.category(c)[0] == "L"}
    return found.pop() if len(found) == 1 else "mixed" if found else "none"


def vocabulary(tokens: list[list[str]], most: int = WORDS) -> dict[str, list[int]]:
    """{word: the passages that hold it}. Left out: a word with a digit, of one letter
    or of no single script, and one in more passages than the larger of 10 and a tenth
    of all. Of the rest the `most` in most passages, ties by bytes."""
    post: dict[str, list[int]] = {}
    for at, words in enumerate(tokens):
        for word in set(words):
            post.setdefault(word, []).append(at)
    common = max(10, len(tokens) / 10)
    kept = [w for w, held in post.items() if len(held) <= common and script_of(w) not in ("mixed", "none")
            and not any(c.isdigit() for c in w) and sum(unicodedata.category(c)[0] == "L" for c in w) > 1]
    kept.sort(key=lambda w: (-len(post[w]), w.encode("utf-8")))
    return {w: post[w] for w in sorted(kept[:most], key=lambda w: w.encode("utf-8"))}


def windows_of(word: str, held: list[int], tokens: list[list[str]]) -> list[str]:
    """Up to WINDOWS windows, from passages evenly spaced among those that hold the
    word; in each, its first place."""
    chosen = held if len(held) <= WINDOWS else [held[n * len(held) // WINDOWS] for n in range(WINDOWS)]
    out = []
    for at in chosen:
        words = tokens[at]
        place = words.index(word)
        out.append(" ".join(words[max(0, place - SIDE):place + SIDE + 1]))
    return out


# ---------------------------------------------------------------- a word's vector, three ways

class Plain:
    """The model read and worked with the standard library alone."""

    def __init__(self, folder: Path):
        self.model = bar.PlainModel(folder)

    def pieces(self, words: list[str]) -> list[list[int]]:
        return [self.model.tokenizer.ids(word, self.model.max_length) for word in words]

    def row(self, piece: int) -> dict[int, float]:
        return dict(self.model.row(piece))

    def encode(self, texts: list[str]) -> list[dict[int, float]]:
        return [self.model.document(text) for text in texts]


class Package(Plain):
    """The same through the makers' package."""

    def __init__(self, folder: Path):
        if os.environ.get("HF_HUB_OFFLINE") != "1":
            raise Refused("The package is run with HF_HUB_OFFLINE=1 only.")
        self.model = bar.PackageModel(folder).model
        self.table = self.model.embedding
        self.tokenizer = type(self.model.tokenizer).from_str(self.model.tokenizer.to_str())
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()
        self.unknown = self.tokenizer.token_to_id(
            json.loads(self.tokenizer.to_str())["model"]["unk_token"])

    def pieces(self, words):
        return [[i for i in one.ids if i != self.unknown]
                for one in self.tokenizer.encode_batch(words, add_special_tokens=False)]

    def row(self, piece):
        begin, end = self.table.indptr[piece], self.table.indptr[piece + 1]
        return dict(zip(self.table.indices[begin:end].tolist(), self.table.data[begin:end].tolist()))

    def encode(self, texts):
        held = self.model.encode_document(texts)
        ends, columns, values = held.indptr.tolist(), held.indices.tolist(), held.data.tolist()
        return [dict(zip(columns[a:b], values[a:b])) for a, b in zip(ends, ends[1:])]


def mean_of(vectors: list[dict[int, float]]) -> dict[int, float]:
    out: dict[int, float] = {}
    for vector in vectors:
        for column, value in vector.items():
            out[column] = out.get(column, 0.0) + value
    return {column: out[column] / len(vectors) for column in sorted(out)} if vectors else {}


def unit(vector: dict[int, float]) -> dict[int, float]:
    length = math.sqrt(math.fsum(v * v for v in vector.values()))
    return {column: v / length for column, v in vector.items()} if length else {}


def vectors_of(way: str, model: Plain, words: list[str], post: dict, tokens: list[list[str]]) -> list[dict]:
    """A vector of length 1 for each word; empty where the model has no piece of it."""
    if way == "pieces":
        made = [mean_of([model.row(p) for p in pieces]) for pieces in model.pieces(words)]
    elif way == "alone":
        made = model.encode(words)
    else:
        texts, ends = [], [0]
        for word in words:
            texts += windows_of(word, post[word], tokens)
            ends.append(len(texts))
        encoded = model.encode(texts)
        made = [mean_of(encoded[a:b]) for a, b in zip(ends, ends[1:])]
    return [unit(vector) for vector in made]


# ---------------------------------------------------------------- the nearest words

def cosines(asked: list[dict], vectors: list[dict]):
    """For each asked vector [(place, cosine)] with a cosine of at least the floor.
    With scipy where it is there, else plainly; the same but for rounding."""
    try:
        import numpy
        from scipy.sparse import csr_matrix
    except ImportError:
        holders: dict[int, list] = {}
        for at, vector in enumerate(vectors):
            for column, value in vector.items():
                holders.setdefault(column, []).append((at, value))
        for vector in asked:
            total: dict[int, float] = {}
            for column, value in vector.items():
                for at, other in holders.get(column, ()):
                    total[at] = total.get(at, 0.0) + value * other
            yield [(at, value) for at, value in total.items() if value >= FLOOR]
        return
    width = 1 + max((max(v) for v in (*vectors, *asked) if v), default=0)

    def matrix(rows):
        ends = numpy.cumsum([0] + [len(r) for r in rows])
        columns = numpy.fromiter((c for r in rows for c in r), dtype="int32", count=int(ends[-1]))
        values = numpy.fromiter((x for r in rows for x in r.values()), dtype="float64", count=int(ends[-1]))
        return csr_matrix((values, columns, ends), shape=(len(rows), width))

    turned = matrix(vectors).T.tocsr()
    for begin in range(0, len(asked), 256):
        product = matrix(asked[begin:begin + 256]) @ turned
        product.data[product.data < FLOOR] = 0
        product.eliminate_zeros()
        for n in range(product.shape[0]):
            a, b = product.indptr[n], product.indptr[n + 1]
            yield list(zip(product.indices[a:b].tolist(), product.data[a:b].tolist()))


def nearest(asked: list[str], asked_vectors: list[dict], words: list[str], vectors: list[dict],
            any_script: bool) -> dict[str, list[tuple[str, float]]]:
    """{word: [(alternate, strength)]}, the strongest first, ties by bytes."""
    out = {}
    for word, near in zip(asked, cosines(asked_vectors, vectors)):
        pairs = [(words[at], min(1.0, round(value, 4))) for at, value in near
                 if words[at] != word and (any_script or script_of(words[at]) == script_of(word))]
        pairs.sort(key=lambda p: (-p[1], p[0].encode("utf-8")))
        if pairs:
            out[word] = pairs[:MOST]
    return out


def table_text(table: dict) -> str:
    return "".join(f"{word}\t{other}\t{strength:.4f}\n"
                   for word in sorted(table, key=lambda w: w.encode("utf-8")) for other, strength in table[word])


def read_table(path: Path) -> dict[str, list[tuple[str, float]]]:
    out: dict[str, list] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        word, other, strength = line.split("\t")
        out.setdefault(word, []).append((other, float(strength)))
    return out


# ---------------------------------------------------------------- what kind of alternate, by rule

SOUNDS = (("KS", "KS"), ("CH", "S"), ("SH", "S"), ("SS", "S"), ("NG", "NK"), ("NY", "N"), ("PH", "P"), ("GH", "K"),
          ("KH", "K"), ("TH", "T"), ("DH", "T"), ("BH", "P"), ("LL", "L"), ("RR", "R"), ("NN", "N"), ("TT", "T"),
          ("DD", "T"), ("CK", "K"), ("X", "KS"), ("Q", "K"), ("G", "K"), ("C", "K"), ("K", "K"), ("J", "S"),
          ("S", "S"), ("Z", "S"), ("T", "T"), ("D", "T"), ("P", "P"), ("B", "P"), ("F", "P"), ("V", "V"),
          ("W", "V"), ("N", "N"), ("M", "M"), ("R", "R"), ("L", "L"))


@lru_cache(maxsize=None)
def sounds(word: str) -> str:
    """A rough row of consonants, from the letters' Unicode names; vowels, `h` and `y`
    are dropped, like sounds made one, a sound repeated at once written once."""
    letters = []
    latin = script_of(word) == "LATIN"
    for c in unicodedata.normalize("NFD", word):
        if unicodedata.category(c)[0] == "L":
            letters.append(c.upper() if latin else unicodedata.name(c, "?").rsplit(" ", 1)[-1])
    out = []
    for part in ("".join(letters),) if latin else letters:
        at = 0
        while at < len(part):
            for spelling, sound in SOUNDS:
                if part.startswith(spelling, at):
                    out.append(sound)
                    at += len(spelling)
                    break
            else:
                at += 1
    joined = "".join(out)
    return "".join(c for n, c in enumerate(joined) if n == 0 or c != joined[n - 1])


def kind_of(word: str, other: str) -> str:
    """The first that holds of KINDS. *Engine form:* the engine's own key, or its forms
    of a verb, join the two. *Same beginning:* HYP-8's rule for C, at least 3 letters
    and 60 % of the shorter. *Near spelling:* within the engine's distance for the
    shorter word, in any script. *Other script, same sounds:* `sounds` are equal and
    at least two."""
    if (analyzer_v3.key(word) == analyzer_v3.key(other) or other in verb_forms.eligible_forms(word)
            or word in verb_forms.eligible_forms(other)):
        return "engine form"
    if script_of(word) != script_of(other):
        return ("other script, same sounds" if len(sounds(word)) > 1 and sounds(word) == sounds(other)
                else "other script")
    if bar.layer.same_beginning(word, other):
        return "same beginning"
    distance = core._fuzzy_max_distance(min(word, other, key=len))
    if distance and core._osa_within(word, other, distance) is not None:
        return "near spelling"
    return "none of these"


def beside_of(post: dict[str, list[int]], asked: list[str], tokens: list[list[str]]) -> dict[str, dict[str, int]]:
    """The texts-alone association: {word: {word that stands in a passage with it: its
    place}}, for words met in at least 2 passages, strongest first by HYP-8's cosine,
    (n - 1) / sqrt(d x d), ties by bytes."""
    sets = [set(words) & post.keys() for words in tokens]
    out = {}
    for word in asked:
        met = Counter(other for at in post[word] for other in sets[at])
        met.pop(word, None)
        strong = [(-(n - 1) / math.sqrt(len(post[word]) * len(post[other])), other.encode("utf-8"), other)
                  for other, n in met.items() if n > 1]
        out[word] = {other: place for place, (_, _, other) in enumerate(sorted(strong), 1)}
    return out


def counts_of(table: dict, post: dict, tokens: list[list[str]], beside: list[dict]) -> dict:
    pairs = [(word, other, strength) for word, held in table.items() for other, strength in held]
    texts = table_text(table).encode("utf-8")
    company = beside_of(post, list(table), tokens)
    kinds = Counter(kind_of(word, other) for word, other, _ in pairs)
    left = [(w, o) for w, o, _ in pairs if kind_of(w, o) == "none of these"]

    def found(which, top=None):
        return sum(o in company[w] and (top is None or company[w][o] <= top) for w, o in which)

    return {
        "vocabulary": len(post), "words_covered": len(table), "pairs": len(pairs),
        "words_covered_by_kind_none": len({w for w, _ in left}),
        "alternates_a_word": round(len(pairs) / len(table), 2) if table else 0,
        "alternates_a_word_histogram": dict(sorted(Counter(len(held) for held in table.values()).items())),
        "kinds": {kind: kinds[kind] for kind in KINDS},
        "pairs_at_least": {str(f): sum(s >= f for _, _, s in pairs) for f in FLOORS},
        "words_at_least": {str(f): sum(held[0][1] >= f for held in table.values()) for f in FLOORS},
        "both_ways": sum(any(o == w for o, _ in table.get(other, ())) for w, other, _ in pairs),
        "texts_alone": {**{f"first {t}": found([p[:2] for p in pairs], t) for t in TOPS},
                        "at all": found([p[:2] for p in pairs])},
        "texts_alone_of_none": {**{f"first {t}": found(left, t) for t in TOPS}, "at all": found(left)},
        "also_in": [sum(any(o == other for o, _ in one.get(w, ())) for w, other, _ in pairs) for one in beside],
        "bytes": len(texts), "bytes_packed": len(zlib.compress(texts, 9)),
        "bytes_as_numbers": 5 * len(pairs) + 4 * (len(post) + 1), "sha256": hashlib.sha256(texts).hexdigest()}


# ---------------------------------------------------------------- the commands

def outside(path: Path) -> Path:
    path = path.resolve()
    if ROOT == path or ROOT in path.parents:
        raise Refused("A table holds its corpus's words; --out lies outside the repository.")
    if path.exists():
        raise Refused("--out is there already.")
    return path


def peak() -> int:
    held = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return held if sys.platform == "darwin" else held * 1024


def change_cost(way, model, words, vectors, post, tokens, any_script, table) -> dict:
    """NEW_WORDS words, picked by digest, taken as new: their vectors and their own
    lists made, and the old words found whose list a new word enters. The new words'
    lists must equal the table's."""
    new = sorted(words, key=lambda w: hashlib.sha256(w.encode("utf-8")).hexdigest())[:NEW_WORDS]
    began = time.perf_counter()
    made = vectors_of(way, model, new, post, tokens)
    lists = nearest(new, made, words, vectors, any_script)
    seconds = time.perf_counter() - began
    chosen = set(new)
    return {"new_words": len(new), "seconds": round(seconds, 3),
            "lists_equal": all(lists.get(w) == table.get(w) for w in new),
            "old_words_whose_list_holds_one": sum(any(o in chosen for o, _ in held)
                                                  for w, held in table.items() if w not in chosen)}


def pieces_counts(model, words: list[str], table: dict) -> dict:
    """How much of a table is spelling: the pairs that have a word piece in common,
    and among those of the kind `none of these`."""
    pieces = dict(zip(words, map(set, model.pieces(words))))
    pairs = [(word, other) for word, held in table.items() for other, _ in held]
    left = [pair for pair in pairs if kind_of(*pair) == "none of these"]
    return {"words_of_one_piece": sum(len(held) == 1 for held in pieces.values()),
            "pairs_sharing_a_piece": sum(bool(pieces[a] & pieces[b]) for a, b in pairs),
            "none_of_these_sharing_a_piece": sum(bool(pieces[a] & pieces[b]) for a, b in left)}


def make(args) -> dict:
    out = outside(args.out)
    tokens = [core.tokenize(text) for text in passages_of(args.corpus, args.folder)]
    post = vocabulary(tokens)
    words = list(post)
    before = peak()
    began = time.perf_counter()
    model = (Package if args.package else Plain)(args.model_files.resolve())
    loaded = time.perf_counter()
    vectors = vectors_of(args.way, model, words, post, tokens)
    encoded = time.perf_counter()
    table = nearest(words, vectors, words, vectors, args.any_script)
    done = time.perf_counter()
    top = peak()
    head = {"corpus": args.corpus, "way": args.way, "any_script": args.any_script, "package": args.package,
            "model_files": bar.file_digests(args.model_files.resolve()), "passages": len(tokens),
            "words": len(words), "words_with_no_piece": sum(not v for v in vectors),
            "entries_a_vector": round(sum(map(len, vectors)) / max(1, len(vectors)), 1),
            "seconds": {"load": round(loaded - began, 2), "vectors": round(encoded - loaded, 2),
                        "nearest": round(done - encoded, 2), "all": round(done - began, 2)},
            "peak_bytes": top, "peak_bytes_before_the_model": before,
            "change": change_cost(args.way, model, words, vectors, post, tokens, args.any_script, table),
            "spelling": pieces_counts(model, words, table)}
    text = table_text(table)
    head["table_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    out.mkdir(parents=True)
    (out / "table.tsv").write_text(text, encoding="utf-8")
    (out / "head.json").write_text(json.dumps(head, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return head


def count(args) -> dict:
    out = outside(args.out)
    tokens = [core.tokenize(text) for text in passages_of(args.corpus, args.folder)]
    value = counts_of(read_table(args.table), vocabulary(tokens), tokens, [read_table(p) for p in args.beside])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
    return value


def sampled(table: dict, pairs: int) -> list[tuple[str, str]]:
    """`pairs` pairs of the table, those with the smallest digests."""
    held = [(word, other) for word, others in table.items() for other, _ in others]
    return sorted(held, key=lambda p: hashlib.sha256("\t".join(p).encode("utf-8")).hexdigest())[:pairs]


def sample(args) -> dict:
    out = outside(args.out)
    chosen = sampled(read_table(args.table), args.pairs)
    model = Plain(args.model_files.resolve())
    pieces = {word: set(held) for pair in chosen for word, held in zip(pair, model.pieces(list(pair)))}
    out.write_text("".join(f"{a}\t{b}\t{kind_of(a, b)}\t{'a' if pieces[a] & pieces[b] else 'no'} piece in common\n"
                           for a, b in chosen), encoding="utf-8")
    return {"pairs": len(chosen)}


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(description="Tables of alternate terms from a small model.", allow_abbrev=False)
    subs = top.add_subparsers(dest="command", required=True)
    for name in ("make", "count", "sample"):
        sub = subs.add_parser(name, allow_abbrev=False)
        sub.add_argument("--out", type=Path, required=True)
        if name != "sample":
            sub.add_argument("--corpus", choices=CORPORA, required=True)
            sub.add_argument("--folder", type=Path)
        if name != "count":
            sub.add_argument("--model-files", type=Path, required=True)
        if name == "make":
            sub.add_argument("--way", choices=WAYS, required=True,
                             help="alone: the word by itself; pieces: the mean of its pieces' rows; inside: the mean "
                                  "of its windows, which with a model without layers is only the sum of their words")
            sub.add_argument("--any-script", action="store_true")
            sub.add_argument("--package", action="store_true")
        else:
            sub.add_argument("--table", type=Path, required=True)
    subs.choices["count"].add_argument("--beside", type=Path, action="append", default=[])
    subs.choices["sample"].add_argument("--pairs", type=int, default=200)
    return top


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        print(json.dumps({"make": make, "count": count, "sample": sample}[args.command](args), sort_keys=True))
    except (Refused, public.Refused) as refusal:
        print(f"alternates_table: {refusal}", file=sys.stderr)
        return 1
    except Exception as error:      # a message could show a corpus's words or a folder
        print(f"alternates_table: failed ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
