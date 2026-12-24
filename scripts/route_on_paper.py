#!/usr/bin/env python3
"""Whom not to ask, counted on paper (TB-16; docs/tasks/S9-T3.md, the vision's H0).

    python3 scripts/route_on_paper.py --data DUMP --out WORK [--stage scan|cut|words|measure|report]

DUMP holds one folder for each site of a Stack Exchange dump, with `Posts.xml` and
`PostLinks.xml`. WORK takes every file this script writes; neither may lie inside the
repository's tracked files. Nothing is fetched. Standard library only.

The stages run in order, up to `--stage`. Each writes its file under a new name and
renames it when it is whole, and a stage whose file is there is not run again, so a
run that stopped is taken up where it ended. WORK keeps the settings, the script's
constants and the sizes of the dump's post files; with any of them other, name another WORK.

Printed lines hold counts and totals only: no text of a post, no name, no user id.
The files in WORK hold words of the posts and post ids, and stay there.

What is fixed before a run (docs/vision/h0-route-on-paper.md says the same):

* a text is one post that has an owner; the Community account (id -1) is not an owner;
  an owner is one user of one site, named by a digest; a question's text is its title
  and body, another post's its body; as a question it is asked by its title alone;
* from a body, every run `<...>` becomes a space and then the character references are
  decoded; the words are those of the specification's reference analyser;
* owners with 20 texts or more, drawn by digest; 200 texts of each at the most, drawn
  by digest; at P parts the owners in digest order are dealt round in turn;
* a card's filter: 9.6 bits a word, 7 hash functions; a word is frequent in a part
  when 2 of its texts or more hold it, and 1 in 100 of them or more.
"""

from __future__ import annotations

import argparse
import hashlib
import heapq
import html
import importlib.util
import json
import math
import os
import random
import re
import statistics
import sys
import tempfile
import xml.etree.ElementTree as ET
from array import array
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MODEL = REPO / "docs" / "vision" / "spec" / "reference" / "model.py"

BITS_A_WORD = 9.6
HASHES = 7
FREQUENT_TEXTS = 2
FREQUENT_ONE_IN = 100
K1, B = 1.2, 0.75
FIRST = 10
SHARES = (1, 5, 20)          # per cent of the parts asked
THRESHOLDS = (10000, 1000, 100)  # 1 in n of all texts: 0.01 %, 0.1 % and 1 %
MAIN_THRESHOLD = 1000
STAGES = ("scan", "cut", "words", "measure", "report")

DEFAULTS = {"parts": [100, 1000, 10000], "owners": 10000, "min_texts": 20, "cap": 200,
            "pool": 5000, "questions": 200, "pairs": 1000, "draws": 10000, "seed": 20261224}


def _model():
    spec = importlib.util.spec_from_file_location("route_on_paper_model", MODEL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


words_of = _model().words

_TAG = re.compile(r"<[^>]*>")


def plain(body: str) -> str:
    """The one rule for a body's HTML marks: each `<...>` is a space, then references are decoded."""
    return html.unescape(_TAG.sub(" ", body))


def digest(name: str) -> str:
    return hashlib.sha256(name.encode("utf-8")).hexdigest()[:24]


# ------------------------------------------------------------------- the card --

def word_hashes(word: str) -> tuple:
    d = hashlib.blake2b(word.encode("utf-8"), digest_size=16).digest()
    return int.from_bytes(d[:8], "big"), int.from_bytes(d[8:], "big") | 1


class Filter:
    """A part's filter of the words it holds."""

    def __init__(self, hashes: list):
        self.size = max(8, math.ceil(BITS_A_WORD * len(hashes)))
        self.bits = bytearray((self.size + 7) // 8)
        bits, size = self.bits, self.size
        for h1, h2 in hashes:
            for i in range(HASHES):
                at = (h1 + i * h2) % size
                bits[at >> 3] |= 1 << (at & 7)

    def may_hold(self, hashed: tuple) -> bool:
        h1, h2 = hashed
        for i in range(HASHES):
            at = (h1 + i * h2) % self.size
            if not self.bits[at >> 3] & (1 << (at & 7)):
                return False
        return True


def frequent(texts_holding: int, texts_of_part: int) -> bool:
    return texts_holding >= FREQUENT_TEXTS and texts_holding * FREQUENT_ONE_IN >= texts_of_part


# --------------------------------------------------------------- the counting --

def required_word(question: list, held, texts: int, one_in: int):
    """Rule (a): the word held by the fewest texts (ties: the first), if at least 1 text
    holds it and at most 1 in `one_in` of all texts do; else None."""
    best = None
    for word in question:
        if best is None or held(word) < held(best):
            best = word
    if best is None or held(best) < 1 or held(best) * one_in > texts:
        return None
    return best


def weight(texts: int, holding: int) -> float:
    """SPEC-SCORE-14, in this Python's arithmetic."""
    return math.log(1 + (texts - holding + 0.5) / (holding + 0.5))


def first_texts(question: list, postings: dict, lengths, average: float, texts: int, k: int = FIRST) -> list:
    """The first k texts by BM25 over all texts; ties by the text's number, which is the order of ids."""
    scores: dict = {}
    get = scores.get
    for word in question:
        held = postings.get(word)
        if not held:
            continue
        numbers, counts = held
        w = weight(texts, len(numbers)) * (K1 + 1)
        flat, slope = K1 * (1 - B), K1 * B / average
        for number, count in zip(numbers, counts):
            scores[number] = get(number, 0.0) + w * count / (count + flat + slope * lengths[number])
    return [number for _, number in heapq.nsmallest(k, ((-s, n) for n, s in scores.items()))]


def presence_scores(question: list, holding_parts: dict, weights: dict) -> dict:
    """Rule (b), way 1: the sum of the weights of the words a part's card says it holds."""
    scores: dict = {}
    for word in question:
        for part in holding_parts.get(word, ()):
            scores[part] = scores.get(part, 0.0) + weights[word]
    return scores


def count_scores(question: list, part_counts: dict, weights: dict) -> dict:
    """Rule (b), way 2: the sum of weight times ln(1 + texts of the part that hold the word)."""
    scores: dict = {}
    for word in question:
        for part, count in part_counts.get(word, {}).items():
            scores[part] = scores.get(part, 0.0) + weights[word] * math.log(1 + count)
    return scores


def asked_parts(share: int, parts: int) -> int:
    """`share` per cent of the parts, rounded up."""
    return (parts * share + 99) // 100


def likeliest(scores: dict, order: list, rank: list, k: int) -> list:
    """The k parts with the largest score; ties, and parts with no score, by the parts' digests.
    `order` is every part in digest order, `rank[part]` its place in it."""
    best = heapq.nsmallest(k, ((-s, rank[p], p) for p, s in scores.items() if s > 0))
    chosen = [p for _, _, p in best]
    if len(chosen) < k:
        taken = set(chosen)
        for part in order:
            if len(chosen) == k:
                break
            if part not in taken:
                chosen.append(part)
    return chosen


def found_share(first: list, part_of, asked: set) -> float:
    """How much of the full search's first texts lies in the parts asked."""
    return sum(1 for number in first if part_of[number] in asked) / len(first)


def median(values: list) -> float:
    return statistics.median(values)


def percentile90(values: list) -> float:
    """By nearest rank."""
    return sorted(values)[(9 * len(values) + 9) // 10 - 1]


def mean(values: list) -> float:
    return sum(values) / len(values)


def spread(values: list, stat, draws: int, seed: int, name: str) -> list:
    """[figure, low, high]: the figure and a 95 % bootstrap interval over questions."""
    if not values:
        return [None, None, None]
    chooser, n = random.Random(f"{seed}:{name}"), len(values)
    drawn = sorted(stat(chooser.choices(values, k=n)) for _ in range(draws))
    return [stat(values), drawn[int(0.025 * draws)], drawn[math.ceil(0.975 * draws) - 1]]


# ---------------------------------------------------------------------- files --

def write_new(path: Path, lines) -> None:
    """Write under a new name and rename when whole."""
    handle, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".part", dir=path.parent)
    with os.fdopen(handle, "w", encoding="utf-8") as f:
        for line in lines:
            f.write(line)
    os.rename(temporary, path)


def write_json(path: Path, value) -> None:
    write_new(path, [json.dumps(value)])


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path):
    """The rows of a dump's file as they are read, holding none of them."""
    context = ET.iterparse(str(path), events=("start", "end"))
    _, root = next(context)
    for event, element in context:
        if event == "end" and element.tag == "row":
            yield element.attrib
            root.clear()


def sites_of(data: Path) -> list:
    return sorted(p.name for p in data.iterdir() if (p / "Posts.xml").is_file())


def made_from(data: Path, settings: dict) -> dict:
    """What an output folder belongs to: the settings, the constants and the sizes of the dump's post files."""
    return {"settings": settings,
            "constants": {"bits": BITS_A_WORD, "hashes": HASHES, "frequent_texts": FREQUENT_TEXTS,
                          "frequent_one_in": FREQUENT_ONE_IN, "k1": K1, "b": B, "first": FIRST,
                          "shares": list(SHARES), "thresholds": list(THRESHOLDS), "main_threshold": MAIN_THRESHOLD},
            "dump": {site: [(data / site / name).stat().st_size for name in ("Posts.xml", "PostLinks.xml")]
                     for site in sites_of(data)}}


# --------------------------------------------------------------------- stages --

def scan(data: Path, work: Path, site: str) -> None:
    """One line a post: id, type, owner (or `-`), whether it has a title."""
    out = work / f"scan-{site}.txt"
    if out.exists():
        return

    def lines():
        for row in rows(data / site / "Posts.xml"):
            owner = row.get("OwnerUserId")
            if owner is None or owner == "-1":
                owner = "-"
            else:
                owner = digest(f"{site}:{owner}")
            yield f"{row['Id']} {row.get('PostTypeId', '0')} {owner} {1 if row.get('Title') else 0}\n"

    write_new(out, lines())
    print(f"scan {site}: done", flush=True)


def cut(data: Path, work: Path, settings: dict) -> None:
    """Which owners, which texts, which questions and which duplicate pairs."""
    out = work / "cut.json"
    if out.exists():
        return
    owned: dict = {}
    questions: set = set()
    posts: Counter = Counter()
    for site in sites_of(data):
        with open(work / f"scan-{site}.txt", encoding="utf-8") as f:
            for line in f:
                number, kind, owner, titled = line.split()
                posts[site] += 1
                key = (site, int(number))
                if kind == "1" and titled == "1":
                    questions.add(key)
                if owner != "-":
                    owned.setdefault(owner, []).append(key)
    eligible = sorted(o for o, keys in owned.items() if len(keys) >= settings["min_texts"])
    drawn = sorted(eligible, key=lambda o: digest("draw:" + o))[: settings["owners"]]
    texts = {}
    for owner in drawn:
        keys = sorted(owned[owner], key=lambda k: digest(f"text:{k[0]}:{k[1]}"))[: settings["cap"]]
        for key in keys:
            texts[key] = owner

    def by_digest(label):
        return lambda k: digest(f"{label}:{k}")

    pool = sorted((k for k in texts if k in questions), key=by_digest("question"))[: settings["pool"]]
    held_out = set(pool)

    links = []
    for site in sites_of(data):
        for row in rows(data / site / "PostLinks.xml"):
            if row.get("LinkTypeId") != "3":
                continue
            source, target = (site, int(row["PostId"])), (site, int(row["RelatedPostId"]))
            if source != target and source in questions and target in texts and target not in held_out:
                links.append((source, target))
    marked = len(links)
    links.sort(key=by_digest("pair"))
    pairs, sources, targets = [], set(), set()
    for source, target in links:
        if len(pairs) == settings["pairs"]:
            break
        if source in sources or source in targets or target in sources:
            continue
        pairs.append((source, target))
        sources.add(source)
        targets.add(target)
    removed = held_out | sources
    write_json(out, {
        "posts": dict(posts),
        "owners_seen": len(owned),
        "owners_eligible": len(eligible),
        "owners": sorted(drawn, key=lambda o: digest("part:" + o)),
        "texts": [[k[0], k[1], texts[k]] for k in sorted(texts) if k not in removed],
        "pool": [list(k) for k in pool],
        "pairs": [[list(s), list(t)] for s, t in pairs],
        "pairs_marked": marked,
    })
    print(f"cut: {sum(posts.values())} posts, {len(owned)} owners, {len(eligible)} with enough texts, "
          f"{len(drawn)} drawn, {len(texts) - len(removed & set(texts))} texts, {len(pool)} held-out questions, "
          f"{len(pairs)} duplicate pairs of {marked}", flush=True)


def words(data: Path, work: Path, site: str) -> None:
    """The words of the site's texts of the cut, and of its questions' titles."""
    out, titles = work / f"words-{site}.txt", work / f"titles-{site}.json"
    if out.exists() and titles.exists():
        return
    chosen = read_json(work / "cut.json")
    texts = {number: owner for s, number, owner in chosen["texts"] if s == site}
    asked = {number for s, number in chosen["pool"] if s == site}
    asked |= {source[1] for source, _ in chosen["pairs"] if source[0] == site}
    questions = {}

    def lines():
        for row in rows(data / site / "Posts.xml"):
            number = int(row["Id"])
            if number in asked:
                questions[str(number)] = words_of(row.get("Title", ""))
            if number in texts:
                title = row.get("Title", "") if row.get("PostTypeId") == "1" else ""
                counts = Counter(words_of(title + "\n" + plain(row.get("Body", ""))))
                pairs = " ".join(f"{w} {c}" for w, c in counts.items())
                yield f"{texts[number]} {number} {pairs}\n"

    if not out.exists():
        write_new(out, lines())
    else:
        for _ in lines():
            pass
    write_json(titles, questions)
    print(f"words {site}: {len(texts)} texts, {len(questions)} titles", flush=True)


class Index:
    """The cut in memory: the lengths and owners of the texts, the lists of the words asked,
    and for each owner the words it holds, with how many of its texts hold each."""

    def __init__(self, work: Path, sites: list, chosen: dict, asked: set):
        number_of = {(s, n): i for i, (s, n, _) in enumerate(chosen["texts"])}
        place = {owner: i for i, owner in enumerate(chosen["owners"])}
        self.texts = len(number_of)
        self.lengths = array("I", bytes(4 * self.texts))
        self.owner_of = array("I", (place[o] for _, _, o in chosen["texts"]))
        self.vocabulary: dict = {}
        self.held = array("I")               # texts holding each word, by the word's number
        self.postings = {w: (array("I"), array("H")) for w in asked}
        self.owners = []                     # (word numbers, texts holding) for each owner, in order
        by_owner: dict = {}
        files = []
        for site in sites:
            f = open(work / f"words-{site}.txt", "rb")
            files.append(f)
            offset = 0
            for line in f:
                owner, number, _ = line.split(b" ", 2)
                by_owner.setdefault(owner.decode(), []).append((len(files) - 1, site, int(number), offset))
                offset += len(line)
        vocabulary, held, postings = self.vocabulary, self.held, self.postings
        for owner in chosen["owners"]:
            mine: dict = {}
            for at, site, number, offset in by_owner.get(owner, ()):
                text = number_of[(site, number)]
                files[at].seek(offset)
                fields = files[at].readline().decode("utf-8").split()[2:]
                for i in range(0, len(fields), 2):
                    word, count = fields[i], int(fields[i + 1])
                    self.lengths[text] += count
                    n = vocabulary.get(word)
                    if n is None:
                        n = vocabulary[word] = len(vocabulary)
                        held.append(0)
                    held[n] += 1
                    mine[n] = mine.get(n, 0) + 1
                    if word in postings:
                        postings[word][0].append(text)
                        postings[word][1].append(min(count, 65535))
            self.owners.append((array("I", mine), array("H", mine.values())))
        for f in files:
            f.close()
        self.average = sum(self.lengths) / max(1, self.texts)

    def holding(self, word: str) -> int:
        n = self.vocabulary.get(word)
        return 0 if n is None else self.held[n]


def questions_of(work: Path, sites: list, chosen: dict) -> tuple:
    """The held-out titles in the order drawn, and the duplicate pairs, as word lists."""
    titles = {s: read_json(work / f"titles-{s}.json") for s in sites}

    def of(key):
        return list(dict.fromkeys(titles[key[0]].get(str(key[1]), [])))

    return [of(k) for k in chosen["pool"]], [(of(s), tuple(t)) for s, t in chosen["pairs"]]


def draw_questions(pool: list, index: Index, settings: dict) -> dict:
    """For each threshold the first questions with a required word; for the main one also without.
    A question whose rarest word no text holds is in neither set; it is only counted."""
    want = settings["questions"]
    sets = {}
    for one_in in THRESHOLDS:
        with_word, without = [], []
        have = 0
        for q in pool:
            if not q or min(index.holding(w) for w in q) == 0:
                continue
            word = required_word(q, index.holding, index.texts, one_in)
            if word is None:
                without.append(q)
            else:
                have += 1
                with_word.append((q, word))
        sets[one_in] = {"with": with_word[:want], "without": without[:want], "share_with": have}
    return sets


def build_cards(index: Index, parts: int, asked: set, hashes: list) -> dict:
    """One card a part; for the words asked, which cards say yes and what the parts really count."""
    holding = {w: [] for w in asked}
    counts = {w: {} for w in asked}
    numbers = {w: index.vocabulary.get(w) for w in asked}
    hashed = {w: word_hashes(w) for w in asked}
    part_texts = [0] * parts
    for owner in index.owner_of:
        part_texts[owner % parts] += 1
    filter_bytes, held_words, frequent_words = [], [], []
    for part in range(parts):
        mine: dict = {}
        for numbers_of, texts_of in index.owners[part::parts]:
            if parts >= len(index.owners):
                mine = dict(zip(numbers_of, texts_of))
                break
            for n, c in zip(numbers_of, texts_of):
                mine[n] = mine.get(n, 0) + c
        card = Filter([hashes[n] for n in mine])
        filter_bytes.append(len(card.bits))
        held_words.append(len(mine))
        frequent_words.append(sum(1 for c in mine.values() if frequent(c, part_texts[part])))
        for word in asked:
            if card.may_hold(hashed[word]):
                holding[word].append(part)
            count = mine.get(numbers[word])
            if count:
                counts[word][part] = count
    return {"holding": holding, "counts": counts, "texts": part_texts, "filter_bytes": filter_bytes,
            "words": held_words, "frequent": frequent_words}


def measure_parts(index: Index, parts: int, sets: dict, pairs: list, firsts: dict, settings: dict) -> dict:
    """Every count of one number of parts."""
    draws, seed = settings["draws"], settings["seed"]
    asked = {w for s in sets.values() for q, _ in s["with"] for w in q}
    asked |= {w for q in sets[MAIN_THRESHOLD]["without"] for w in q} | {w for q, _ in pairs for w in q}
    hashes = [None] * len(index.vocabulary)
    for word, n in index.vocabulary.items():
        hashes[n] = word_hashes(word)
    cards = build_cards(index, parts, asked, hashes)
    del hashes
    part_of = array("I", (o % parts for o in index.owner_of))
    order = sorted(range(parts), key=lambda p: digest(f"{parts}:{p}"))
    rank = [0] * parts
    for i, part in enumerate(order):
        rank[part] = i
    weights = {w: weight(index.texts, index.holding(w)) for w in asked if index.holding(w)}
    holding = {w: cards["holding"][w] for w in weights}
    exact = {w: list(cards["counts"][w]) for w in weights}

    def figure(values, stat, name):
        return spread(values, stat, draws, seed, f"{parts}:{name}")

    out = {"parts": parts, "card": {
        "words_median": median(cards["words"]), "filter_bytes_median": median(cards["filter_bytes"]),
        "filter_bytes_total": sum(cards["filter_bytes"]), "frequent_words_median": median(cards["frequent"]),
        "texts_median": median(cards["texts"])}}

    out["required"] = {}
    for one_in, drawn in sets.items():
        left, left_exact, ruled_out, ruled_out_exact, text_share, alarms = [], [], 0, 0, [], []
        for _, word in drawn["with"]:
            says = set(cards["holding"][word])
            truth = {part_of[n] for n in index.postings[word][0]}
            stored = set(cards["counts"][word])
            left.append(len(says))
            left_exact.append(len(stored))
            ruled_out += len(truth - says)
            ruled_out_exact += len(truth - stored)
            text_share.append(sum(cards["texts"][p] for p in says) / index.texts)
            if parts > len(truth):
                alarms.append(len(says - truth) / (parts - len(truth)))
        out["required"][str(one_in)] = {
            "questions": len(left),
            "left_median": figure(left, median, f"left50:{one_in}"),
            "left_p90": figure(left, percentile90, f"left90:{one_in}"),
            "exact_median": figure(left_exact, median, f"exact50:{one_in}"),
            "exact_p90": figure(left_exact, percentile90, f"exact90:{one_in}"),
            "texts_left": figure(text_share, mean, f"textsleft:{one_in}"),
            "false_alarms": figure(alarms, mean, f"alarms:{one_in}"),
            "holding_parts_ruled_out": ruled_out,
            "holding_parts_ruled_out_exact": ruled_out_exact}

    def likely(questions, firsts_of, label):
        ways = {
            "presence": lambda q: presence_scores(q, holding, weights),
            "presence_exact": lambda q: presence_scores(q, exact, weights),
            "counts": lambda q: count_scores(q, cards["counts"], weights),
            "control": lambda q: {},
        }
        result = {}
        for way, scoring in ways.items():
            found = {s: [] for s in SHARES}
            texts = {s: [] for s in SHARES}
            for q, first in zip(questions, firsts_of):
                if not first:
                    continue
                top = likeliest(scoring(q), order, rank, asked_parts(max(SHARES), parts))
                for share in SHARES:
                    chosen = set(top[: asked_parts(share, parts)])
                    found[share].append(found_share(first, part_of, chosen))
                    texts[share].append(sum(cards["texts"][p] for p in chosen) / index.texts)
            result[way] = {str(s): {
                "found": figure(found[s], mean, f"{label}:{way}:{s}"),
                "texts": figure(texts[s], mean, f"{label}texts:{way}:{s}"),
                "questions": len(found[s])} for s in SHARES}
        return result

    out["plain"] = likely(sets[MAIN_THRESHOLD]["without"], firsts["without"], "plain")
    out["pairs"] = likely([q for q, _ in pairs], [[t] for _, t in pairs], "pairs")
    return out


def measure(data: Path, work: Path, settings: dict) -> None:
    out = work / "results.json"
    if out.exists():
        return
    sites = sites_of(data)
    chosen = read_json(work / "cut.json")
    pool, pairs = questions_of(work, sites, chosen)
    asked = {w for q in pool for w in q} | {w for q, _ in pairs for w in q}
    index = Index(work, sites, chosen, asked)
    print(f"measure: index of {index.texts} texts, {len(index.vocabulary)} words", flush=True)
    number_of = {(s, n): i for i, (s, n, _) in enumerate(chosen["texts"])}
    sets = draw_questions(pool, index, settings)
    pairs = [(q, number_of[t]) for q, t in pairs]
    main = sets[MAIN_THRESHOLD]
    kinds = {"with": len(main["with"]), "without": len(main["without"])}
    if min(kinds.values()) < settings["questions"]:
        raise SystemExit(f"stop point: fewer than {settings['questions']} questions of a kind: {kinds}")

    base = work / "base.json"
    if base.exists():
        firsts = read_json(base)
    else:
        def first(q):
            return first_texts(q, index.postings, index.lengths, index.average, index.texts)

        firsts = {"without": [first(q) for q in main["without"]],
                  "pairs": [first(q) for q, _ in pairs],
                  "with": {str(t): [first(q) for q, _ in sets[t]["with"]] for t in THRESHOLDS}}
        write_json(base, firsts)
    print("measure: full search done", flush=True)

    def figure(values, name):
        return spread(values, mean, settings["draws"], settings["seed"], name)

    lacks = {}
    for one_in in THRESHOLDS:
        shares = []
        for (_, word), first in zip(sets[one_in]["with"], firsts["with"][str(one_in)]):
            holds = set(index.postings[word][0])
            shares.append(sum(1 for n in first if n not in holds) / len(first))
        lacks[str(one_in)] = figure(shares, f"lacks:{one_in}")
    general = {
        "sites": {s: chosen["posts"].get(s, 0) for s in sites},
        "owners_seen": chosen["owners_seen"], "owners_eligible": chosen["owners_eligible"],
        "owners": len(chosen["owners"]), "texts": index.texts, "words": len(index.vocabulary),
        "length_average": index.average,
        "pool": len(pool), "pool_without_title_words": sum(1 for q in pool if not q),
        "pool_rarest_held_by_none": sum(1 for q in pool if q and min(index.holding(w) for w in q) == 0),
        "pool_with_word": {str(t): sets[t]["share_with"] for t in THRESHOLDS},
        "pairs": len(pairs), "pairs_marked": chosen["pairs_marked"],
        "pairs_in_full_search": figure([1.0 if t in first else 0.0
                                        for (_, t), first in zip(pairs, firsts["pairs"])], "pairsfull"),
        "lacks_word": lacks, "settings": settings}

    levels = []
    for parts in settings["parts"]:
        if len(chosen["owners"]) < parts:
            print(f"measure: {parts} parts left empty, {len(chosen['owners'])} owners", flush=True)
            continue
        level = work / f"measure-{parts}.json"
        if not level.exists():
            write_json(level, measure_parts(index, parts, sets, pairs, firsts, settings))
        levels.append(read_json(level))
        print(f"measure: {parts} parts done", flush=True)
    write_json(out, {"general": general, "levels": levels})


# --------------------------------------------------------------------- report --

def _number(x):
    return f"{x:,.0f}" if x == int(x) else f"{x:,.1f}"


def _count(f):
    return "-" if f[0] is None else f"{_number(f[0])} ({_number(f[1])} to {_number(f[2])})"


def _percent(f):
    return "-" if f[0] is None else f"{100 * f[0]:.1f} % ({100 * f[1]:.1f} to {100 * f[2]:.1f})"


def render(results: dict) -> str:
    """The figures as Markdown tables."""
    general, levels = results["general"], results["levels"]
    lines = ["### General", "", "| Figure | Value |", "| --- | --- |"]
    for site, posts in general["sites"].items():
        lines.append(f"| Posts, {site} | {posts:,} |")
    for name, key in (("Owners with a post", "owners_seen"), ("Owners with enough texts", "owners_eligible"),
                      ("Owners drawn", "owners"), ("Texts in the index", "texts"), ("Different words", "words"),
                      ("Held-out questions", "pool"), ("of these, a title with no word", "pool_without_title_words"),
                      ("of these, with a title word held by no text", "pool_rarest_held_by_none"),
                      ("Duplicate marks that could be asked", "pairs_marked"), ("Duplicate pairs asked", "pairs")):
        lines.append(f"| {name} | {general[key]:,} |")
    lines.append(f"| Words in a text, mean | {general['length_average']:.1f} |")
    lines.append(f"| Pairs whose original is in the full search's first 10 | "
                 f"{_percent(general['pairs_in_full_search'])} |")
    for one_in in THRESHOLDS:
        t = str(one_in)
        lines.append(f"| Held-out questions with a required word at 1 in {one_in:,} | "
                     f"{general['pool_with_word'][t]:,} |")
        lines.append(f"| First 10 that lack the word, at 1 in {one_in:,} | {_percent(general['lacks_word'][t])} |")

    heads = " | ".join(f"{level['parts']:,} parts" for level in levels)
    rule = " --- |" * (len(levels) + 1)

    def table(title, entries):
        lines.extend(["", f"### {title}", "", f"| Figure | {heads} |", f"|{rule}"])
        for name, value in entries:
            lines.append(f"| {name} | " + " | ".join(value(level) for level in levels) + " |")

    table("Cards", [
        ("Texts in a part, median", lambda v: _number(v['card']['texts_median'])),
        ("Words on a card, median", lambda v: _number(v['card']['words_median'])),
        ("Filter bytes, median", lambda v: _number(v['card']['filter_bytes_median'])),
        ("Filter bytes, all parts", lambda v: f"{v['card']['filter_bytes_total']:,}"),
        ("Frequent words, median", lambda v: _number(v['card']['frequent_words_median']))])
    for one_in in THRESHOLDS:
        t = str(one_in)

        def at(key, shown, t=t):
            return lambda v: shown(v["required"][t][key])

        table(f"Required word at 1 in {one_in:,}", [
            ("Questions", at("questions", str)),
            ("Parts left, median", at("left_median", _count)),
            ("Parts left, 90th percentile", at("left_p90", _count)),
            ("Exact set, median", at("exact_median", _count)),
            ("Exact set, 90th percentile", at("exact_p90", _count)),
            ("Share of all texts in the parts left, mean", at("texts_left", _percent)),
            ("Filter's false alarms, mean", at("false_alarms", _percent)),
            ("Holding parts ruled out by the filter", at("holding_parts_ruled_out", str)),
            ("Holding parts ruled out by the exact set", at("holding_parts_ruled_out_exact", str))])
    names = {"presence": "Presence", "presence_exact": "Presence, exact set", "counts": "Counts", "control": "Control"}
    for key, title in (("plain", "No required word: first 10 found in the parts asked"),
                       ("pairs", "Duplicate pairs: the original's part asked")):
        entries = []
        for way, name in names.items():
            for share in SHARES:
                s = str(share)
                entries.append((f"{name}, {share} %: found", lambda v, w=way, s=s, k=key: _percent(v[k][w][s]["found"])))
                entries.append((f"{name}, {share} %: texts in them",
                                lambda v, w=way, s=s, k=key: _percent(v[k][w][s]["texts"])))
        table(title, entries)

    for level in levels:
        if level["parts"] == 1000:
            left = level["required"][str(MAIN_THRESHOLD)]["left_median"][0]
            lines.extend(["", f"Warning line of VT-NET-01 (more than half the parts left at 1,000, required word): "
                              f"{'CROSSED' if left > 500 else 'not crossed'}, median {_number(left)} of 1,000."])
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------- main --

def run(data: Path, work: Path, settings: dict, until: str = "report") -> str:
    """The stages up to `until`; the report's text if it was reached."""
    if REPO == work.resolve() or REPO in work.resolve().parents:
        raise SystemExit("the output folder must lie outside the repository")
    work.mkdir(parents=True, exist_ok=True)
    sites = sites_of(data)
    if not sites:
        raise SystemExit("no site folder with Posts.xml in the data folder")
    kept, record = work / "settings.json", made_from(data, settings)
    if not kept.exists():
        write_json(kept, record)
    elif read_json(kept) != record:
        raise SystemExit("the output folder holds a run with other settings, constants or dump; name another")
    last = STAGES.index(until)
    for site in sites:
        scan(data, work, site)
    if last >= 1:
        cut(data, work, settings)
    if last >= 2:
        for site in sites:
            words(data, work, site)
    if last >= 3:
        measure(data, work, settings)
    return render(read_json(work / "results.json")) if last >= 4 else ""


def main(argv: list) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--stage", choices=STAGES, default="report", help="run up to this stage")
    for name, value in DEFAULTS.items():
        kind = {"nargs": "+", "type": int} if isinstance(value, list) else {"type": int}
        parser.add_argument("--" + name.replace("_", "-"), default=value, **kind)
    args = parser.parse_args(argv)
    settings = {name: getattr(args, name) for name in DEFAULTS}
    sys.stdout.write(run(args.data, args.out, settings, args.stage))


if __name__ == "__main__":
    main(sys.argv[1:])
