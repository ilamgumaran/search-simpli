#!/usr/bin/env python3
"""HYP-8: a small layer of meaning over word matching (S8-T36).

    small_layer.py prepare --set NAME --work DIR [--commerce DIR] [--tamil DIR]
    small_layer.py count   --work DIR ... --out FILE
    small_layer.py check   --work DIR ... --part K --of N --out FOLDER [--searchd PATH]
    small_layer.py choose  --work DIR ... --part K --of N --out FOLDER
    small_layer.py merge   --parts FOLDER --out FILE
    small_layer.py judge   --work DIR ... --chosen FILE --out FILE --judging-run
    small_layer.py cost    --work DIR --set NAME --out FILE

and for the second step (S8-T37: B, C and C0):

    small_layer.py learn     --work DIR --set NAME --w 1|4 --out FILE
    small_layer.py choose-bc --work DIR ... --tables DIR --part K --of N --out FOLDER
    small_layer.py merge-bc  --parts FOLDER --out FILE
    small_layer.py judge-bc  --work DIR ... --tables DIR --chosen FILE --first FILE
                             --out FILE --judging-run

The page docs/vision/research-track/hyp-8-a-small-layer-of-meaning.md is the
specification. NAME is `text`, `commerce` or `tamil`; the sets are read by the
loaders of list_cut_runs.py. `--work` holds, for each set, the corpus and the
Python reference's index; it and every result lie outside the repository and the
sets' folders, and no file is ever written onto an existing one.

The judging halves are ranked only by `judge`, or `choose --half judging`, and
only with `--judging-run`. `count` counts both halves and ranks the choosing
ones alone. The commerce set's second half is never asked.

`judge` takes settings chosen on the choosing halves of the three sets, ranks the
judging halves once, writes every question's records, and prints the marks and
what the page says is shown. It also ranks every setting on the judging halves,
for the page's "halves changed over" (shown, never judged). `cost` asks nothing:
it gives the time and memory to learn and to add one file.

What is printed or written holds no text, id, file name or path of a set:
counts, scores and digests (of question ids) only. The one exception is B's
tables (`learn`), which hold a set's words, as its index does; like the work
folder they lie outside the repository.

`learn` makes B's table of one width, from the visible passages alone.
`choose-bc` ranks every setting of B, C and C0; `judge-bc` ranks the judging
halves once at the chosen ones, and takes today's and the rival's figures from
the first step's judging records, refused under another digest.

Terms. A *passage* is a chunk of the Python reference's index. A *word* of a
question is one of its distinct tokens with its group, as the reference has it
(folded forms, verb forms, near spellings). A passage *holds* a word when its
text holds a member of the group, or its file's title field does.

Choices the page leaves open (also in the task file's Report): `d(q)` and `W(q)`
count passages whose text holds the word; a word no passage's text holds is left
out of the cover. The reading of A is of the text alone. A stand-in is a single word,
with no group of its own. The "alone" form of A gives every passage its extra,
whether or not it holds the word; that of D ranks the passages that lack it.
"Best" in "set apart" is by today's score plus the extra. RM3 (this page's
form) by default scores
words alone (`W x part`), a feedback word as itself, and drops the common words
before it keeps the heaviest; three other readings are computed beside it.

Copies (the page's note of 26 December 2026). Two passages are the same *text*
when they hold the same words the same number of times. For a count of files,
each visible file gives the set of its different texts that are counted, a text
belonging to every file that holds it; the count is the number of different sets
that lie wholly inside no other file's set.
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import heapq
import json
import math
import multiprocessing
import os
import random
import resource
import shutil
import sys
import time
import tracemalloc
import unicodedata
from array import array
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _folder in (ROOT / "src", ROOT / "scripts", ROOT / "scripts" / "research"):
    sys.path.insert(0, str(_folder))

import list_cut_runs as lists  # noqa: E402
import public_set_run as public  # noqa: E402
import text_search_score as scorer  # noqa: E402
from search_platform import analyzer_v3, core  # noqa: E402

K1, B = 1.2, 0.75
SETS = ("text", "commerce", "tamil")
CHOOSING, JUDGING = "choosing", "judging"
SAMPLE = 200            # passages of A read for one word, at most
TOP = 10
DEEP = 100
APART_KEPT, APART_MORE, APART_C = 8, 2, 0.5
EPS = 1e-12
SEED, DRAWS = 7, 10000
INTERVAL_EDGE_PER_100000 = 625       # 98.75 %: 0.625 % at each end
MEASURES = ("share", "cosine")
MODES = ("best", "sum")
RM3_VARIANTS = ("words-raw", "title-raw", "words-grouped", "title-grouped")
RM3_DEFAULT = "words-raw"
PAGE_FORM = {"passages": 10, "words": 10, "old": 0.5}
PAGE_FORM_LABEL = "RM3, this page's form (10 passages, 10 words, half)"
CHOSEN_LABEL = "RM3, this page's form, chosen"
AT_NOTHING = "D's mark of work and both marks of bytes (A, D) apply and pass at 0 in the trial."
MARK_VARIANT = "title-grouped"      # the reading of RM3 that is the mark (S8-T36 ruling 13)
HARM_NOTE = "At most 1 in 100 is taken of the questions with an answer (S8-T36 ruling 17)."
CHECKOUT_MARK = Path("src") / "search_platform" / "core.py"
CHOICES = (
    "d(q) and W(q) count the passages whose text holds the word.",
    "A word held only in titles is left out of the cover.",
    "A reads the text alone; a stand-in is one word, with no group.",
    "A word with a digit may stand in for a word without one.",
    "A word with a digit that nothing holds bars every extra.",
    "W(t), by which A keeps its L words, is taken from files.",
    "RM3: the mark is today's ranking with the feedback words added, title part and groups; ruled after "
    "the choosing halves' figures were seen, and before any judging half was ranked.",
    "Recall, MRR, found and up take a commerce Partial as right; set apart is ten long, so it has none at 100.",
    "Found and up are given within a list's first 10 and first 100, against today's first 100.",
)

GRID = {
    "A": {"lambda": (0.1, 0.2, 0.3, 0.5), "L": (3, 10, 30), "u": (2, 3, 6), "measure": MEASURES,
          "S": MODES, "c": (1.0, 0.75, 0.5)},
    "D": {"lambda": (0.2, 0.3, 0.5), "delta": (0.5, 1.0), "c": (1.0, 0.75, 0.5)},
    "RM3": {"passages": (5, 10), "words": (10, 20), "old": (0.5, 0.7, 0.9)},
}


class Refused(Exception):
    pass


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def idf(count: int, df: int) -> float:
    return math.log(1.0 + (count - df + 0.5) / (df + 0.5))


def has_digit(word: str) -> bool:
    return any(character.isdigit() for character in word)


# ---------------------------------------------------------------- the passages

class Model:
    """What the asker may see, as word lists. `chunks` are the reference index's
    passages; the hidden ones (`required_labels` not among `labels`) are left out
    of everything."""

    def __init__(self, chunks: list[dict], labels: tuple = ()):
        chunks = [c for c in chunks if set(c.get("required_labels", [])).issubset(labels)]
        self.chunks = chunks
        self.ids = [c["id"] for c in chunks]
        self.paths = [c["path"] for c in chunks]
        self.terms = [c["terms"] for c in chunks]
        self.lengths = [c["length"] for c in chunks]
        self.n = len(chunks)
        self.average = sum(self.lengths) / self.n if self.n else 1.0
        self.norm = [K1 * (1.0 - B + B * length / self.average) for length in self.lengths]
        self.post: dict[str, list[tuple[int, int]]] = {}
        for at, terms in enumerate(self.terms):
            for word, frequency in terms.items():
                self.post.setdefault(word, []).append((at, frequency))
        self.df = Counter({word: len(held) for word, held in self.post.items()})
        self._file_chunks: dict[str, list[int]] = {}
        for at, path in enumerate(self.paths):
            self._file_chunks.setdefault(path, []).append(at)
        for held in self._file_chunks.values():     # passage order in the file
            held.sort(key=lambda i: core._first_chunk_key(chunks[i]))
        self._title()
        self._groups()
        self._witnesses()

    # -- the title field (title-field-v1)
    def _title(self):
        self.title_tokens = {path: core._title_tokens(path, ()) for path in self._file_chunks}
        self.title_counts = {path: Counter(tokens) for path, tokens in self.title_tokens.items()}
        self.title_length = {path: len(tokens) for path, tokens in self.title_tokens.items()}
        self.title_post: dict[str, list[str]] = {}
        for path, counts in self.title_counts.items():
            for word in counts:
                self.title_post.setdefault(word, []).append(path)
        self.title_average = (sum(self.title_length.values()) / len(self.title_length)
                              if self.title_length else 1.0)

    def title_scores(self, words: list[str], groups: dict) -> dict[str, float]:
        """The reference's `_title_scores`: 2.5 x BM25 over the titles x coverage."""
        if not words:
            return {}
        count = len(self.title_tokens)
        out: dict[str, float] = {}
        shared = {w: max((len(self.title_post.get(m, ())) for m, _ in groups[w]), default=0)
                  for w in words if w in groups}
        touched = set()
        for word in words:
            for member, _ in groups.get(word, ((word, 1.0),)):
                touched.update(self.title_post.get(member, ()))
        for path in touched:
            counts, length = self.title_counts[path], self.title_length[path]
            total, matched = 0.0, False
            for word in words:
                members = groups.get(word)
                if members is None:
                    frequency = counts.get(word, 0)
                    if not frequency:
                        continue
                    weight = idf(count, len(self.title_post[word]))
                    den = frequency + K1 * (1.0 - B + B * length / self.title_average)
                    total += weight * (frequency * (K1 + 1.0) / den)
                    matched = True
                    continue
                best = None
                for member, member_weight in members:
                    frequency = counts.get(member, 0)
                    if not frequency:
                        continue
                    den = frequency + K1 * (1.0 - B + B * length / self.title_average)
                    part = member_weight * idf(count, shared[word]) * (frequency * (K1 + 1.0) / den)
                    if best is None or part > best:
                        best = part
                if best is not None:
                    total += best
                    matched = True
            if not matched:
                continue
            coverage = sum(1 for w in words if w in counts
                           or any(m in counts for m, _ in groups.get(w, ()))) / len(words)
            out[path] = core.TITLE_WEIGHT * (total * coverage)
        return out

    # -- the groups (fold-groups-v3 and fuzzy-v1, by the reference's functions)
    def _groups(self):
        self.title_words = {token for tokens in self.title_tokens.values() for token in tokens}
        self.vocabulary = set(self.post) | self.title_words
        self.members_by_key: dict[str, set[str]] = {}
        for word in self.vocabulary:
            self.members_by_key.setdefault(analyzer_v3.key(word, "FAST"), set()).add(word)
        self._group_cache: dict[tuple, dict] = {}

    def groups(self, words) -> dict[str, tuple]:
        key = tuple(sorted(set(words)))
        if key not in self._group_cache:
            found = core._fold_groups(key, self.members_by_key, self.df, "FAST", self.vocabulary,
                                      self.vocabulary)
            rest = [w for w in key if w not in found]
            if any(core._fuzzy_max_distance(w) for w in rest):
                found.update(core._fuzzy_groups(rest, self.df, self.title_words, self.df, self.title_words))
            self._group_cache[key] = found
        return self._group_cache[key]

    # -- one word
    def members(self, word: str, groups: dict) -> tuple:
        return groups.get(word) or ((word, 1.0),)

    def held_in_text(self, word: str, groups: dict) -> set[int]:
        out: set[int] = set()
        for member, _ in self.members(word, groups):
            out.update(i for i, _ in self.post.get(member, ()))
        return out

    def held_in_title(self, word: str, groups: dict) -> set[int]:
        out: set[int] = set()
        for member in {word, *(m for m, _ in self.members(word, groups))}:
            for path in self.title_post.get(member, ()):
                out.update(self._file_chunks[path])
        return out

    def count_of(self, word: str, groups: dict) -> int:
        """`d(q)`: how many passages' text hold it, the members' largest df."""
        return max((self.df.get(m, 0) for m, _ in self.members(word, groups)), default=0)

    def tf_part(self, at: int, frequency: int) -> float:
        return frequency * (K1 + 1.0) / (frequency + self.norm[at])

    def part(self, word: str, groups: dict) -> dict[int, float]:
        """Today's dampened count with the length rule, the best member of each passage."""
        out: dict[int, float] = {}
        for member, weight in self.members(word, groups):
            for at, frequency in self.post.get(member, ()):
                value = weight * self.tf_part(at, frequency)
                if value > out.get(at, 0.0):
                    out[at] = value
        return out

    # -- today
    def today(self, text: str) -> "Today":
        words = core.tokenize(text)
        if not words:
            return Today(self, [], {}, {}, {}, [])
        distinct = sorted(set(words))
        groups = self.groups(words)
        scores: dict[int, float] = {}
        for word in distinct:
            members = groups.get(word)
            if members is None:
                held = self.post.get(word, ())
                if not held:
                    continue
                weight = idf(self.n, self.df[word])
                for at, frequency in held:
                    den = frequency + self.norm[at]
                    scores[at] = scores.get(at, 0.0) + weight * (frequency * (K1 + 1.0) / den)
                continue
            shared = max((self.df.get(m, 0) for m, _ in members), default=0)
            best: dict[int, float] = {}
            for member, member_weight in members:
                held = self.post.get(member, ())
                if not held:
                    continue
                for at, frequency in held:
                    den = frequency + self.norm[at]
                    value = member_weight * idf(self.n, shared) * (frequency * (K1 + 1.0) / den)
                    if at not in best or value > best[at]:
                        best[at] = value
            for at, value in best.items():
                scores[at] = scores.get(at, 0.0) + value
        title = self.title_scores(distinct, {w: g for w, g in groups.items() if w in distinct})
        received: dict[int, float] = {}
        for path, part in title.items():
            if part <= 0.0:
                continue
            held = self._file_chunks[path]
            scored = [i for i in held if i in scores]
            if scored:
                target = min(scored, key=lambda i: (-scores[i], self.ids[i].encode("utf-8")))
            else:
                target = min(held, key=lambda i: core._first_chunk_key(self.chunks[i]))
            received[target] = part
        for at, part in received.items():
            scores[at] = scores.get(at, 0.0) + part
        order = sorted((i for i, s in scores.items() if s > 0.0), key=lambda i: (-scores[i], self.ids[i]))
        return Today(self, order, scores, received, groups, distinct)

    # -- candidate A's counts: files, by what each alone can show
    def _witnesses(self):
        found: dict[tuple, int] = {}
        self.text_of: list[int] = []
        lowest: list[int] = []                  # the passage that stands for a text in the reading
        files: list[set[str]] = []
        for at, terms in enumerate(self.terms):
            text = found.setdefault(tuple(sorted(terms.items())), len(lowest))
            if text == len(lowest):
                lowest.append(at)
                files.append(set())
            elif self.ids[at] < self.ids[lowest[text]]:
                lowest[text] = at
            files[text].add(self.paths[at])
            self.text_of.append(text)
        self.lowest, self.text_files = lowest, files
        of_file: dict[str, set[int]] = {}
        for at, path in enumerate(self.paths):
            of_file.setdefault(path, set()).add(self.text_of[at])
        one = {path for path, texts in of_file.items() if len(texts) == 1}
        # a text whose every file holds that text alone
        self.alone = [held <= one for held in files]
        self.file_count = self.count_files(range(len(lowest)))
        self._files_of: dict[str, int] = {}

    def count_files(self, texts) -> int:
        """The count of files over some different texts: the number of different
        sets (a file's texts among them) that lie wholly inside no other file's."""
        texts = list(texts)
        if all(self.alone[t] for t in texts):
            return len(texts)                   # one set for each text, none inside another
        if all(len(self.text_files[t]) == 1 for t in texts):
            return len({next(iter(self.text_files[t])) for t in texts})
        per: dict[str, set[int]] = {}
        for t in texts:
            for path in self.text_files[t]:
                per.setdefault(path, set()).add(t)
        sets = {frozenset(held) for held in per.values()}
        containing: dict[int, list] = {}
        for held in sets:
            for t in held:
                containing.setdefault(t, []).append(held)
        return sum(1 for held in sets
                   if not any(held < other for other in containing[min(held, key=lambda t: len(containing[t]))]))

    def files_with(self, word: str) -> int:
        """`d(t)` of candidate A."""
        if word not in self._files_of:
            self._files_of[word] = self.count_files({self.text_of[i] for i, _ in self.post.get(word, ())})
        return self._files_of[word]

    def readable(self, word: str, groups: dict) -> list[int]:
        """The different texts that hold the word, each as the passage with its
        lowest identifier, in the order of those identifiers."""
        return sorted({self.lowest[self.text_of[i]] for i in self.held_in_text(word, groups)},
                      key=lambda i: self.ids[i])

    def postings(self, word: str, groups: dict) -> int:
        return sum(len(self.post.get(m, ())) for m, _ in self.members(word, groups))


class Today:
    def __init__(self, model, order, scores, received, groups, words):
        self.order, self.scores, self.received = order, scores, received
        self.groups, self.words = groups, words
        self.pos = {at: n for n, at in enumerate(order)}


# ---------------------------------------------------------------- the fence

def cover_of(model: Model, words: list[str], groups: dict):
    """({passage: cover} for those holding a word, {word: W}, {word: the passages
    holding it}). The words are those some passage's text holds."""
    weights, holds = {}, {}
    for word in words:
        d = model.count_of(word, groups)
        if d < 1:
            continue
        weights[word] = idf(model.n, d)
        holds[word] = model.held_in_text(word, groups) | model.held_in_title(word, groups)
    total = math.fsum(weights.values())
    per: dict[int, list[float]] = {}
    for word, held in holds.items():
        for at in held:
            per.setdefault(at, []).append(weights[word])
    return {at: math.fsum(values) / total for at, values in per.items()}, weights, holds


def inside_of(cover: dict[int, float], c) -> set[int]:
    return set() if c is None else {at for at, value in cover.items() if value >= c}


def joined_full(order: list[int], scores: dict, ids: list[str], extra: dict[int, float], inside: set) -> list[int]:
    """The joined list, every passage: the page's four rules written plainly. `extra`
    is the passage's extra, lambda included."""
    def new(at):
        return scores.get(at, 0.0) + (0.0 if at in inside else extra.get(at, 0.0))
    out, run = [], []
    for at in order:
        if at in inside:
            out += sorted(run, key=lambda i: -new(i))            # stable: today's order
            out.append(at)
            run = []
        else:
            run.append(at)
    listed = set(order)
    newcomers = [at for at, value in extra.items() if value > 0.0 and at not in listed and at not in inside]
    pool = [(-new(at), 0, n, at) for n, at in enumerate(run)]
    pool += [(-new(at), 1, ids[at], at) for at in newcomers]
    return out + [item[3] for item in sorted(pool)]


class Fenced:
    """The first `TOP` of the joined list for one question, one combination of the
    extras `X` (before lambda) and one fence, for any lambda."""

    def __init__(self, today: Today, ids, x: dict[int, float], inside: set, posts: list[int], k: int = TOP):
        self.today, self.ids, self.x, self.k, self.posts = today, ids, x, k, posts
        boosted = [at for at, value in x.items() if value > 0.0 and at not in inside]
        self.moved = sorted(today.pos[at] for at in boosted if at in today.pos)
        self.moved_set = set(self.moved)
        self.newcomers = heapq.nsmallest(k, (at for at in boosted if at not in today.pos),
                                         key=lambda i: (-x[i], ids[i]))

    def _candidates(self, lo, hi, need, lam):
        order, scores = self.today.order, self.today.scores
        positions = self.moved[bisect.bisect_left(self.moved, lo):bisect.bisect_left(self.moved, hi)] if lam else []
        out = [(-(scores[order[n]] + lam * self.x[order[n]]), 0, n, order[n]) for n in positions]
        plain, n = 0, lo
        while n < hi and plain < need:
            if not lam or n not in self.moved_set:
                out.append((-scores[order[n]], 0, n, order[n]))
                plain += 1
            n += 1
        return out

    def top(self, lam: float) -> list[int]:
        out: list[int] = []
        previous = 0
        for post in self.posts:
            if len(out) >= self.k:
                return out
            need = self.k - len(out)
            out += [t[3] for t in heapq.nsmallest(need, self._candidates(previous, post, need, lam))]
            if len(out) < self.k:
                out.append(self.today.order[post])
            previous = post + 1
        need = self.k - len(out)
        if need <= 0:
            return out
        pool = self._candidates(previous, len(self.today.order), need, lam)
        if lam:
            pool += [(-(lam * self.x[at]), 1, self.ids[at], at) for at in self.newcomers[:need]]
        return out + [t[3] for t in heapq.nsmallest(need, pool, key=lambda t: (t[0], t[1], t[2]))]


def top_alone(x: dict[int, float], ids, k: int) -> list[int]:
    return heapq.nsmallest(k, (at for at, v in x.items() if v > 0.0), key=lambda i: (-x[i], ids[i]))


def top_apart(today: Today, ids, x, inside: set, lam: float) -> list[int]:
    kept = today.order[:APART_KEPT]
    taken = set(kept)
    pool = []
    for at, value in x.items():
        if value <= 0.0 or at in inside or at in taken or not lam:
            continue
        matched = at in today.pos
        pool.append((-(today.scores.get(at, 0.0) + lam * value), 0 if matched else 1,
                     today.pos[at] if matched else ids[at], at))
    return kept + [t[3] for t in heapq.nsmallest(APART_MORE, pool, key=lambda t: (t[0], t[1], t[2]))]


def top_place(today: Today, ids, alone_deep: list[int], k: int = TOP) -> list[int]:
    worth: dict[int, float] = {}
    for listed in (today.order[:DEEP], alone_deep[:DEEP]):
        for place, at in enumerate(listed, 1):
            worth[at] = worth.get(at, 0.0) + 1.0 / (60 + place)
    return heapq.nsmallest(k, worth, key=lambda i: (-worth[i], ids[i]))


def best_allowed(today: Today, inside: set, worth: dict[int, int], blocked: set) -> list[int]:
    """The best first `TOP` the fence allows to one who knows the answers: between two
    posts the passages outside by true worth, and behind the last post also the right
    ones today lacks, but none that lacks a word with a digit."""
    out, run = [], []
    for at in today.order:
        if at in inside:
            out += sorted(run, key=lambda i: -worth.get(i, 0))
            out.append(at)
            run = []
        else:
            run.append(at)
    new = sorted(at for at in worth if at not in today.pos and at not in inside and at not in blocked)
    return (out + sorted(run + new, key=lambda i: -worth.get(i, 0)))[:TOP]


# ---------------------------------------------------------------- the candidates

def stand_ins(model: Model, word: str, groups: dict, own: set[str], us, measures, work: dict | None = None):
    """Candidate A's steps 1 to 4 for one word: ({(u, measure): [(a x W, t, a, n)] best
    first}, texts read). `work`, where given, gets `d` (`d(q)`), `m`, and `postings`,
    those of the word and of every word whose `d(t)` is asked."""
    work = {} if work is None else work
    holders = model.readable(word, groups)
    d_q = model.count_files(model.text_of[i] for i in holders)
    work.update(d=d_q, m=0, postings=model.postings(word, groups))
    if d_q < 2:
        return {(u, m): [] for u in us for m in measures}, 0
    sample = (holders if len(holders) <= SAMPLE
              else [holders[i * len(holders) // SAMPLE] for i in range(SAMPLE)])
    m = model.count_files(model.text_of[i] for i in sample)
    work["m"] = m
    together: dict[str, list[int]] = {}
    for at in sample:
        text = model.text_of[at]
        for t in model.terms[at]:
            together.setdefault(t, []).append(text)
    common = max(10, model.file_count / 10)
    kept = []
    for t, texts in together.items():
        if t in own or len(texts) < 2:          # one text gives one set
            continue
        n = model.count_files(texts)
        if n < 2:
            continue
        d = model.files_with(t)
        work["postings"] += len(model.post[t])
        if d > common or d < min(us):
            continue
        kept.append((t, n, d, idf(model.file_count, d)))
    out = {}
    for measure in measures:
        scored = []
        for t, n, d, weight in kept:
            if measure == "share":
                a = max(0.0, (n - 1) / (m + 1) - d / model.file_count)
            else:
                a = min(1.0, (n - 1) / math.sqrt(m * d))
            scored.append((a * weight, t.encode("utf-8"), t, a, n, d))
        scored.sort(key=lambda s: (-s[0], s[1]))
        for u in us:
            out[u, measure] = [(value, t, a, n) for value, _, t, a, n, d in scored if d >= u]
    return out, len(sample)


def layer_a(model: Model, today: Today, holds: dict, weights: dict, blocked: set, grid: dict, fixed: set,
            work: dict | None = None):
    """{(L, u, measure, S): (extras where missing, extras of every passage)}, the
    texts read and {(L, u, measure): (ties kept, ties on two files)}. The extras
    are before lambda. `work`, where given, gets `words` ([d(q), m] of each word
    widened) and `postings` by (L, u, measure): what a question of that setting
    alone visits with nothing kept from an earlier one."""
    work = {} if work is None else work
    ls = sorted(grid["L"])
    combos = [(L, u, m, s) for L in ls for u in grid["u"] for m in grid["measure"] for s in grid["S"]]
    missing = {key: {} for key in combos}
    every = {key: {} for key in combos}
    ties = {(L, u, m): [0, 0] for L in ls for u in grid["u"] for m in grid["measure"]}
    read, base = 0, 0
    used: dict[tuple, set] = {key: set() for key in ties}
    work["words"] = []
    own = {m for w in today.words for m, _ in model.members(w, today.groups)} | set(today.words)
    for word in today.words:
        if word not in weights or word in fixed or has_digit(word) or len(holds[word]) >= model.n:
            continue
        one: dict = {}
        ranked, seen = stand_ins(model, word, today.groups, own, grid["u"], grid["measure"], one)
        read += seen
        base += one["postings"]
        work["words"].append([one["d"], one["m"]])
        parts: dict[str, dict] = {}
        for (u, measure), words in ranked.items():
            best: dict[int, float] = {}
            total: dict[int, float] = {}
            done = 0
            for L in ls:
                for _value, t, a, _n in words[done:L]:
                    if a <= 0.0:
                        continue
                    if t not in parts:
                        parts[t] = model.part(t, {})
                    for at, part in parts[t].items():
                        value = a * part
                        total[at] = total.get(at, 0.0) + value
                        if value > best.get(at, 0.0):
                            best[at] = value
                done = L
                kept = [(t, n) for _v, t, a, n in words[:L] if a > 0.0]
                used[L, u, measure].update(t for t, _n in kept)
                ties[L, u, measure][0] += len(kept)
                ties[L, u, measure][1] += sum(1 for _t, n in kept if n == 2)
                for s in grid["S"]:
                    values = best if s == "best" else total
                    target, open_target = missing[L, u, measure, s], every[L, u, measure, s]
                    weight = weights[word]
                    for at, value in values.items():
                        if at in blocked:
                            continue
                        extra = weight * min(1.0, value)
                        open_target[at] = open_target.get(at, 0.0) + extra
                        if at not in holds[word]:
                            target[at] = target.get(at, 0.0) + extra
    work["postings"] = {key: base + sum(len(model.post[t]) for t in words) for key, words in used.items()}
    return missing, every, read, ties


def nearest_holders(holding: list[bool]) -> list[int | None]:
    """For each place in a file, the nearest place that holds (the earlier on a tie),
    in one pass down and one up."""
    above: list[int | None] = []
    last = None
    for n, held in enumerate(holding):
        if held:
            last = n
        above.append(last)
    out: list[int | None] = [None] * len(holding)
    below = None
    for n in range(len(holding) - 1, -1, -1):
        if holding[n]:
            below = n
        up = above[n]
        out[n] = up if below is None or (up is not None and n - up <= below - n) else below
    return out


def layer_d(model: Model, today: Today, holds: dict, weights: dict, blocked: set, deltas, fixed: set,
            work: dict | None = None):
    """{delta: extras before lambda}. `work`, where given, gets `postings` and `looks`
    (two for each passage of each file walked)."""
    work = {} if work is None else work
    work.update(postings=0, looks=0)
    out = {delta: {} for delta in deltas}
    for word in today.words:
        if word not in weights or word in fixed or has_digit(word):
            continue
        part = model.part(word, today.groups)
        work["postings"] += model.postings(word, today.groups)
        for path in {model.paths[at] for at in part}:
            chunks = model._file_chunks[path]
            nearest = nearest_holders([at in part for at in chunks])
            work["looks"] += 2 * len(chunks)
            for n, at in enumerate(chunks):
                if at in holds[word] or at in blocked:
                    continue
                k = abs(nearest[n] - n)
                for delta in deltas:
                    value = weights[word] * min(1.0, delta ** (k - 1) * part[chunks[nearest[n]]])
                    out[delta][at] = out[delta].get(at, 0.0) + value
    return out


def blocked_of(model: Model, today: Today, fixed: set) -> set[int]:
    """The passages that lack a word of the question with a digit in it, or a fixed one."""
    out: set[int] = set()
    for word in today.words:
        if word in fixed or has_digit(word):
            held = model.held_in_text(word, today.groups) | model.held_in_title(word, today.groups)
            out.update(set(range(model.n)) - held)
    return out


# ---------------------------------------------------------------- RM3

def feedback(model: Model, today: Today, passages: int, words: int) -> list[tuple[str, float]]:
    first = today.order[:passages]
    total = math.fsum(today.scores[at] for at in first)
    heavy: dict[str, float] = {}
    for at in first:
        share = today.scores[at] / total
        length = model.lengths[at]
        for word, count in model.terms[at].items():
            heavy[word] = heavy.get(word, 0.0) + share * count / length
    common = max(10, model.n / 10)
    ranked = sorted(((w, value) for w, value in heavy.items() if model.df[w] <= common),
                    key=lambda item: (-item[1], item[0].encode("utf-8")))[:words]
    norm = math.fsum(value for _, value in ranked)
    return [(word, value / norm) for word, value in ranked]


def rm3_top(model: Model, today: Today, passages: int, words: int, old: float, variant: str,
            cache: dict, k: int = TOP) -> list[int]:
    if not today.order:
        return []
    key = ("feedback", passages, words)
    if key not in cache:
        cache[key] = feedback(model, today, passages, words)
    added = cache[key]
    if not added:
        return today.order[:k]
    grouped = variant.endswith("grouped")
    share = old / len(today.words)
    weight_of = {word: share for word in today.words}
    extra_words = []
    for word, value in added:
        if word in weight_of:
            weight_of[word] += (1.0 - old) * value
        else:
            extra_words.append((word, (1.0 - old) * value))

    def scored(word, groups_key):
        name = ("word", word, groups_key)
        if name not in cache:
            groups = today.groups if groups_key == "old" else (model.groups([word]) if grouped else {})
            part = model.part(word, groups)
            d = model.count_of(word, groups)
            value = idf(model.n, d)
            cache[name] = {at: value * p for at, p in part.items()}
        return cache[name]

    scores: dict[int, float] = {}
    for word, weight in weight_of.items():
        for at, value in scored(word, "old").items():
            scores[at] = scores.get(at, 0.0) + weight * value
    for word, weight in extra_words:
        for at, value in scored(word, "new" if grouped else "raw").items():
            scores[at] = scores.get(at, 0.0) + weight * value
    if variant.startswith("title"):
        for at, part in today.received.items():
            scores[at] = scores.get(at, 0.0) + share * part
    return heapq.nsmallest(k, (i for i, s in scores.items() if s > 0.0),
                           key=lambda i: (-scores[i], model.ids[i]))


# ---------------------------------------------------------------- measures

def ndcg(listed: list[int], worth: dict[int, int]) -> float:
    ideal = sorted(worth.values(), reverse=True)[:TOP]
    best = math.fsum(v / math.log2(i + 2) for i, v in enumerate(ideal))
    return math.fsum(worth.get(at, 0) / math.log2(i + 2) for i, at in enumerate(listed[:TOP])) / best


def unjudged(listed: list[int], judged: set) -> int:
    return sum(1 for at in listed[:TOP] if at not in judged)


def settings_of(grid: dict) -> dict[str, list[dict]]:
    """The settings of each family in the order of the page."""
    out: dict[str, list[dict]] = {}
    if "A" in grid:
        g = grid["A"]
        heads = [{"lambda": lam, "L": L, "u": u, "measure": m, "S": s}
                 for lam in g["lambda"] for L in g["L"] for u in g["u"] for m in g["measure"] for s in g["S"]]
        out["A"] = [{**h, "c": c} for h in heads for c in g["c"]]
        out["A-unfenced"] = [{**h, "c": None} for h in heads]
        out["A-apart"] = list(heads)
        tails = [{"L": L, "u": u, "measure": m, "S": s} for L in g["L"] for u in g["u"]
                 for m in g["measure"] for s in g["S"]]
        out["A-alone"] = tails
        out["A-place"] = list(tails)
    if "D" in grid:
        g = grid["D"]
        heads = [{"lambda": lam, "delta": d} for lam in g["lambda"] for d in g["delta"]]
        out["D"] = [{**h, "c": c} for h in heads for c in g["c"]]
        out["D-unfenced"] = [{**h, "c": None} for h in heads]
        out["D-apart"] = list(heads)
        out["D-alone"] = [{"delta": d} for d in g["delta"]]
        out["D-place"] = [{"delta": d} for d in g["delta"]]
    if "RM3" in grid:
        g = grid["RM3"]
        for variant in grid.get("variants", RM3_VARIANTS):
            rows = (g["rows"][variant] if "rows" in g else
                    [{"passages": p, "words": w, "old": o}
                     for p in g["passages"] for w in g["words"] for o in g["old"]])
            out[f"RM3-{variant}"] = list(rows)
    return out


def evaluate(model: Model, question: "Question", grid: dict, fixed: set = frozenset()) -> dict:
    """Every setting of `grid` on one question: nDCG@10 by family in the settings' order."""
    began = time.time()
    today = model.today(question.text)
    worth = question.worth
    cover, weights, holds = cover_of(model, today.words, today.groups)
    blocked = blocked_of(model, today, set(fixed))
    settings = settings_of(grid)
    values: dict[str, list] = {family: [None] * len(rows) for family, rows in settings.items()}
    unj: dict[str, list] = {family: [None] * len(rows) for family, rows in settings.items()
                            if family in ("A", "D") or family.startswith("RM3")}
    held_new: dict[str, list] = {family: [0] * len(settings[family]) for family in ("A", "D") if family in settings}
    index = {family: {tuple(sorted(row.items(), key=str)): n for n, row in enumerate(rows)}
             for family, rows in settings.items()}

    def put(family, row, listed):
        n = index[family][tuple(sorted(row.items(), key=str))]
        values[family][n] = ndcg(listed, worth) if worth else None
        if family in unj:
            unj[family][n] = unjudged(listed, question.judged)
        if family in held_new and not today.order:
            held_new[family][n] = int(bool(listed))

    fences: dict = {}

    def fence(c):
        if c not in fences:
            inside = inside_of(cover, c)
            fences[c] = (inside, sorted(today.pos[at] for at in inside if at in today.pos))
        return fences[c]

    def run(name, lambdas, cs, head, x, x_all):
        rows = {c: Fenced(today, model.ids, x, *fence(c)) for c in [*cs, None]}
        deep = top_alone(x_all, model.ids, DEEP)
        for lam in lambdas:
            for c in cs:
                put(name, {**head, "lambda": lam, "c": c}, rows[c].top(lam))
            put(f"{name}-unfenced", {**head, "lambda": lam, "c": None}, rows[None].top(lam))
            put(f"{name}-apart", {**head, "lambda": lam}, top_apart(today, model.ids, x, fence(APART_C)[0], lam))
        put(f"{name}-alone", head, deep[:TOP])
        put(f"{name}-place", head, top_place(today, model.ids, deep))

    read, ties = 0, {}
    work_a: dict = {"words": [], "postings": {}}
    work_d: dict = {"postings": 0, "looks": 0}
    if "A" in grid:
        g = grid["A"]
        missing, every, read, ties = layer_a(model, today, holds, weights, blocked, g, set(fixed), work_a)
        for (L, u, measure, s), x in missing.items():
            run("A", g["lambda"], g["c"], {"L": L, "u": u, "measure": measure, "S": s}, x, every[L, u, measure, s])
    if "D" in grid:
        g = grid["D"]
        lent = layer_d(model, today, holds, weights, blocked, g["delta"], set(fixed), work_d)
        for delta, x in lent.items():
            run("D", g["lambda"], g["c"], {"delta": delta}, x, x)
    if "RM3" in grid:
        cache: dict = {}
        for variant in grid.get("variants", RM3_VARIANTS):
            for row in settings[f"RM3-{variant}"]:
                put(f"RM3-{variant}", row,
                    rm3_top(model, today, row["passages"], row["words"], row["old"], variant, cache))
    return {"set": question.set, "q": question.q, "answered": bool(worth),
            "today": ndcg(today.order, worth) if worth else None,
            "today_unjudged": unjudged(today.order, question.judged), "today_length": len(today.order),
            "values": values, "unjudged": unj, "only_layer": held_new,
            "read": read, "ties": {f"{L}|{u}|{m}": v for (L, u, m), v in ties.items()},
            "work": {"A": {"words": work_a["words"],
                           "postings": {f"{L}|{u}|{m}": v for (L, u, m), v in work_a["postings"].items()}},
                     "D": work_d},
            "seconds": time.time() - began}


# ---------------------------------------------------------------- the sets

class Question:
    def __init__(self, set_name, ident, text, judge, kind=None, parts=None, ranges=None):
        self.set, self.q, self.text, self.judge = set_name, sha(ident), text, judge
        self.kind, self.parts, self.ranges = kind, parts, ranges
        self.worth: dict[int, int] = {}
        self.judged: set[int] = set()

    def mark(self, rows: list[dict]):
        """`rows`: the passages as the judge reads them, in the model's order."""
        worth = {2: 3, 1: 1} if self.set == "commerce" else {2: 1}
        self.worth, self.judged = {}, set()
        for at, row in enumerate(rows):
            grade, _unit = self.judge(row)
            if grade is not None and (self.set != "text" or grade in (0, 2)):
                self.judged.add(at)
            if grade in worth:
                self.worth[at] = worth[grade]


def judge_rows(model: Model) -> list[dict]:
    return [{"path": c["path"], "start_line": c["start_line"], "end_line": c["end_line"], "content": c["text"]}
            for c in model.chunks]


def half_of(set_name: str, q: str) -> str | None:
    """The half of a question's digest; None where it is never asked."""
    if set_name == "commerce":
        if q[0] not in "01234567":
            return None                                     # the second half
        return CHOOSING if q[1] in "01234567" else JUDGING
    return CHOOSING if q[0] in "01234567" else JUDGING


def require_half(half: str, judging_run: bool) -> None:
    if half != CHOOSING and not judging_run:
        raise Refused("A judging half is ranked only by the judging run (--judging-run).")


def load_questions(set_name: str, folder: Path | None, judgments: Path | None = None):
    """(files, questions of every half that may be counted)."""
    if set_name == "text":
        path = judgments or scorer.DEFAULT_JUDGMENTS
        loaded = lists.load_text(path)
        data = {sha(q["id"]): q for q in json.loads(path.read_text(encoding="utf-8"))["questions"]}
        questions = []
        for q in loaded["sets"]["text-question"]:
            kind = data[sha(q["id"])]
            questions.append(Question(set_name, q["id"], q["text"], q["judge"], kind["kind"], len(kind["parts"]),
                                      [[r for r in part["ranges"]] for part in kind["parts"]]))
    else:
        if folder is None:
            raise Refused(f"The set {set_name} needs its folder.")
        loaded = (lists.load_products if set_name == "commerce" else lists.load_tamil)(folder)
        key = "products" if set_name == "commerce" else "tamil"
        questions = [Question(set_name, q["id"], q["text"], q["judge"]) for q in loaded["sets"][key]]
    return loaded["files"], [q for q in questions if half_of(set_name, q.q) is not None]


def prepare(set_name: str, folder: Path | None, work: Path, judgments: Path | None = None) -> dict:
    files, _ = load_questions(set_name, folder, judgments)
    target = work / set_name
    if target.exists():
        raise Refused("The set's work folder exists already.")
    corpus = target / "corpus"
    for name, data in files.items():
        path = corpus / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    index = core.build_index(corpus)
    core.save_index(index, target / "index.json")
    return {"files": len(files), "indexed_files": index["stats"]["files"], "passages": index["stats"]["chunks"]}


def load_model(work: Path, set_name: str) -> tuple[dict, Model]:
    index = core.load_index(work / set_name / "index.json")
    return index, Model(index["chunks"])


# ---------------------------------------------------------------- the work, in parts

def part_of(questions: list, part: int, of: int) -> list:
    """Every `of`-th question of the list in the order of set and digest."""
    if not 1 <= part <= of:
        raise Refused("--part is between 1 and --of.")
    ordered = sorted(questions, key=lambda q: (q.set, q.q))
    return ordered[part - 1::of]


_SHARED: dict = {}


def _work(task):
    kind, set_name, at = task
    model, question = _SHARED["models"][set_name], _SHARED["questions"][at]
    question.mark(_SHARED["rows"][set_name])
    if kind == "choose":
        return evaluate(model, question, _SHARED["grid"])
    if kind == "judge":
        chosen = _SHARED["chosen"]
        seconds = question_times(model, _SHARED["indexes"][set_name], question, chosen)
        record = evaluate(model, question, _SHARED["grid"])
        record["shown"], record["title_only"] = shown_record(model, question, chosen)
        record["half"], record["seconds_by"] = half_of(set_name, question.q), seconds
        return record
    if kind == "own":
        return {"set": set_name, "half": half_of(set_name, question.q),
                "own": {name: own_words(model, question, _SHARED["chosen"][name]["setting"]) for name in ("A", "D")}}
    return check_one(model, _SHARED["indexes"][set_name], question, _SHARED["searchd"].get(set_name),
                     _SHARED["work"])


def map_questions(kind: str, questions: list, processes: int) -> list:
    tasks = [(kind, q.set, n) for n, q in enumerate(questions)]
    _SHARED["questions"] = questions
    if processes <= 1:
        return [_work(t) for t in tasks]
    with multiprocessing.get_context("fork").Pool(processes) as pool:
        return pool.map(_work, tasks, chunksize=1)


def reference_list(index: dict, question: Question) -> list[tuple[str, float]]:
    """The reference's whole list: (passage id, lexical score)."""
    n = max(1, len(index["chunks"]))
    out = core.search(index, question.text, top_k=n, candidate_k=n)
    return [(r["chunk_id"], r["ranking"]["lexical"]["score"]) for r in out]


def engine_list(searchd: tuple, question: Question, work: Path) -> list | None:
    binary, index = searchd
    done = public.searchd(binary, public.question_args(index, question.text, "content"), work)
    if done.returncode != 0:
        return None
    return [(r["path"], r["start_line"]) for r in lists.rows_of(json.loads(done.stdout))]


def check_one(model: Model, index: dict, question: Question, searchd, work) -> dict:
    today = model.today(question.text)
    mine = [(model.ids[at], today.scores[at]) for at in today.order]
    theirs = reference_list(index, question)
    out = {"set": question.set, "length": len(mine),
           "reference_order": [i for i, _ in mine] != [i for i, _ in theirs],
           "reference_scores": mine != theirs}
    if searchd is not None:
        engine = engine_list(searchd, question, work)
        here = [(model.paths[at], model.chunks[at]["start_line"]) for at in today.order[:DEEP]]
        out.update(engine_refused=engine is None,
                   engine_differs=engine is not None and engine != here,
                   engine_first_ten=engine is not None and engine[:TOP] != here[:TOP],
                   engine_first_ten_set=engine is not None and sorted(engine[:TOP]) != sorted(here[:TOP]),
                   engine_set=engine is not None and sorted(engine) != sorted(here))
    return out


# ---------------------------------------------------------------- the count

def count_question(model: Model, question: Question) -> dict:
    """Counts alone; ranks nothing."""
    words = sorted(set(core.tokenize(question.text)))
    groups = model.groups(words)
    cover, weights, holds = cover_of(model, words, groups)
    right = set(question.worth)
    shares = any(at in right for word in words
                 for at in model.held_in_text(word, groups) | model.held_in_title(word, groups))
    two = any(model.count_files(model.text_of[i] for i in model.readable(word, groups)) >= 2 for word in words)
    view = ordered_of(model)
    three = any(view.count_files({view.text_of[i] for i in model.held_in_text(word, groups)}) >= B_MIN_FILES
                for word in words)
    own_three = any(view.count_files({view.text_of[i] for i, _ in model.post.get(word, ())}) >= B_MIN_FILES
                    for word in words)
    return {"answered": bool(right),
            "shares_none": bool(right) and not shares,
            "b_can_hope": bool(right) and not shares and three,
            "b_can_hope_own_form": bool(right) and not shares and own_three,
            "a_can_hope": bool(right) and not shares and two,
            "outside": {str(c): bool(right) and any(cover.get(at, 0.0) < c for at in right)
                        for c in GRID["A"]["c"]},
            "no_word_held": not weights,
            "title_only_words": sum(1 for w in words if not model.count_of(w, groups)
                                    and model.held_in_title(w, groups))}


def count_set(model: Model, questions: list[Question]) -> dict:
    """The figures of one set, by half. Only the choosing half is ranked."""
    rows = judge_rows(model)
    out = {}
    for half in (CHOOSING, JUDGING):
        held = [q for q in questions if half_of(q.set, q.q) == half]
        figures = Counter()
        outside = Counter()
        values = []
        allowed: dict = {str(c): [] for c in GRID["A"]["c"]}
        for q in held:
            q.mark(rows)
            one = count_question(model, q)
            figures.update({k: int(v) for k, v in one.items() if k != "outside"})
            figures["questions"] += 1
            outside.update({c: int(v) for c, v in one["outside"].items()})
            if half == CHOOSING and one["answered"]:
                today = model.today(q.text)
                values.append(ndcg(today.order, q.worth))
                cover = cover_of(model, today.words, today.groups)[0]
                blocked = blocked_of(model, today, set())
                for c in GRID["A"]["c"]:
                    best = best_allowed(today, inside_of(cover, c), q.worth, blocked)
                    allowed[str(c)].append(ndcg(best, q.worth) - values[-1])
        out[half] = {**{k: figures[k] for k in ("questions", "answered", "shares_none", "a_can_hope",
                                                "b_can_hope", "b_can_hope_own_form",
                                                "no_word_held", "title_only_words")},
                     "outside": {str(c): outside[str(c)] for c in GRID["A"]["c"]}}
        if half == CHOOSING:
            out[half]["today_ndcg10"] = math.fsum(values) / len(values) if values else None
            out[half]["best_allowed_gain"] = {c: math.fsum(v) / len(v) if v else None for c, v in allowed.items()}
    return out


def allowed_over_sets(counts: dict) -> dict:
    """The best first ten's gain by c, each set counting the same (choosing halves)."""
    out = {}
    for c in GRID["A"]["c"]:
        held = [s[CHOOSING]["best_allowed_gain"][str(c)] for s in counts.values()]
        held = [v for v in held if v is not None]
        out[str(c)] = math.fsum(held) / len(held) if held else None
    return out


def decides(counts: dict) -> dict:
    """Number 4 over the judging halves together, by c; the trial goes on if one is 30 or more."""
    total = {str(c): sum(held[JUDGING]["outside"][str(c)] for held in counts.values()) for c in GRID["A"]["c"]}
    return {"judging_outside": total, "goes_on": any(v >= 30 for v in total.values())}


# ---------------------------------------------------------------- choosing

def family_means(records: list[dict], family: str, n: int) -> dict[str, float]:
    """By set, the mean difference to today of setting `n` over the answered questions."""
    out: dict[str, list] = {}
    for r in records:
        if r["answered"]:
            out.setdefault(r["set"], []).append(r["values"][family][n] - r["today"])
    return {name: math.fsum(values) / len(values) for name, values in sorted(out.items())}


def gain(by_set: dict[str, float]) -> float:
    """Each set counting the same."""
    return math.fsum(by_set.values()) / len(by_set)


def pick(rows: list[dict], gains: list[float]) -> int:
    """The greatest gain; on a tie the smaller lambda, the smaller c, then the first."""
    best = max(gains)
    tied = [n for n, g in enumerate(gains) if g >= best - EPS]
    return min(tied, key=lambda n: (rows[n].get("lambda", 0), rows[n].get("c") or 0, n))


def percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)] if ordered else 0


def spread(values: list) -> dict:
    return {"middle": percentile(values, 0.5), "19_of_20": percentile(values, 0.95),
            "most": max(values, default=0)}


def work_of(records: list[dict], setting: dict) -> dict:
    """What is printed beside the mark of work, for A (with `setting`) or D."""
    if "delta" in setting:
        return {"texts_read": spread([0 for _ in records]),
                "postings": spread([r["work"]["D"]["postings"] for r in records]),
                "walk_looks": spread([r["work"]["D"]["looks"] for r in records])}
    key = f"{setting['L']}|{setting['u']}|{setting['measure']}"
    words = [w for r in records for w in r["work"]["A"]["words"]]
    return {"texts_read": spread([r["read"] for r in records]),
            "postings": spread([r["work"]["A"]["postings"].get(key, 0) for r in records]),
            "walk_looks": spread([0 for _ in records]),
            "words_widened": len(words), "d_q": spread([d for d, _ in words]), "m": spread([m for _, m in words]),
            "words_with_m_under_two": sum(1 for d, m in words if d >= 2 and m < 2)}


def merge(records: list[dict], grid: dict) -> dict:
    settings = settings_of(grid)
    every = {}
    for family, rows in settings.items():
        per = [family_means(records, family, n) for n in range(len(rows))]
        every[family] = [{"setting": row, "gain": gain(by), "by_set": by} for row, by in zip(rows, per)]
    out: dict = {"sets": {}, "every": every, "chosen": {}, "work_note": AT_NOTHING}
    for name in sorted({r["set"] for r in records}):
        held = [r for r in records if r["set"] == name]
        answered = [r for r in held if r["answered"]]
        reads = [r["read"] for r in held]
        out["sets"][name] = {
            "questions": len(held), "answered": len(answered),
            "today_ndcg10": math.fsum(r["today"] for r in answered) / len(answered) if answered else None,
            "read_median": percentile(reads, 0.5), "read_19_of_20": percentile(reads, 0.95),
            "seconds_median": percentile([r["seconds"] for r in held], 0.5)}
    reads = [r["read"] for r in records]
    out["read_all"] = {"median": percentile(reads, 0.5), "19_of_20": percentile(reads, 0.95), "most": max(reads)}
    families = {"A": "A", "D": "D", **{f"RM3-{v}": f"RM3-{v}" for v in grid.get("variants", RM3_VARIANTS)}}
    for family in families:
        if family not in settings:
            continue
        rows = settings[family]
        best = pick(rows, [x["gain"] for x in every[family]])
        chosen = {"index": best, **every[family][best]}
        answered = [r for r in records if r["answered"]]
        chosen["unjudged_first_ten"] = sum(r["unjudged"][family][best] for r in answered)
        chosen["unjudged_first_ten_today"] = sum(r["today_unjudged"] for r in answered)
        chosen["rise_over_0.05"] = sum(1 for r in answered if r["values"][family][best] - r["today"] > 0.05)
        chosen["fall_over_0.05"] = sum(1 for r in answered if r["today"] - r["values"][family][best] > 0.05)
        if family in ("A", "D"):
            chosen["no_answer_only_layer"] = sum(r["only_layer"][family][best]
                                                 for r in records if not r["answered"])
        if family in ("A", "D"):
            head = {k: v for k, v in rows[best].items() if k != "c"}
            unfenced = every[f"{family}-unfenced"]
            top = pick(settings[f"{family}-unfenced"], [x["gain"] for x in unfenced])
            chosen["unfenced_best"] = unfenced[top]
            chosen["unfenced_same_setting"] = next(x for x in unfenced
                                                   if {k: v for k, v in x["setting"].items() if k != "c"} == head)
            for form, keys in (("apart", head), ("alone", {k: v for k, v in head.items() if k != "lambda"}),
                               ("place", {k: v for k, v in head.items() if k != "lambda"})):
                chosen[f"form_{form}"] = next(x for x in every[f"{family}-{form}"]
                                              if all(x["setting"][k] == v for k, v in keys.items()))
        if family in ("A", "D"):
            chosen["work"] = work_of(records, rows[best])
        if family == "A":
            row = rows[best]
            key = f"{row['L']}|{row['u']}|{row['measure']}"
            chosen["ties_kept"] = sum(r["ties"].get(key, [0, 0])[0] for r in records)
            chosen["ties_on_two_files"] = sum(r["ties"].get(key, [0, 0])[1] for r in records)
        if family.startswith("RM3-"):
            variant = family[len("RM3-"):]
            chosen["label"] = CHOSEN_LABEL if variant == RM3_DEFAULT else f"{CHOSEN_LABEL}; reading {variant}"
            at = settings[family].index(PAGE_FORM) if PAGE_FORM in settings[family] else None
            chosen["page_form"] = None if at is None else {"label": PAGE_FORM_LABEL, **every[family][at]}
        out["chosen"][family] = chosen
    return out


# ---------------------------------------------------------------- judging

def interval(differences: dict[str, list[float]], draws: int = DRAWS, seed: int = SEED) -> dict:
    """The gain over the sets and its 98.75 % interval: questions drawn with
    replacement within each set."""
    names = sorted(differences)
    means = {n: math.fsum(differences[n]) / len(differences[n]) for n in names}
    r = random.Random(seed)
    drawn = []
    for _ in range(draws):
        total = 0.0
        for n in names:
            held = differences[n]
            total += math.fsum(r.choices(held, k=len(held))) / len(held)
        drawn.append(total / len(names))
    drawn.sort()
    edge = draws * INTERVAL_EDGE_PER_100000 // 100000
    return {"mean": gain(means), "by_set": means, "low": drawn[edge], "high": drawn[draws - 1 - edge]}


def judge_grid(chosen: dict) -> dict:
    """A grid of the chosen settings and, for each reading of RM3, the page's form
    and that reading's chosen setting."""
    a, d = (chosen[k]["setting"] for k in ("A", "D"))
    rows = {}
    for variant in RM3_VARIANTS:
        rm3 = chosen[f"RM3-{variant}"]["setting"]
        rows[variant] = [PAGE_FORM] if rm3 == PAGE_FORM else [PAGE_FORM, rm3]
    return {"A": {k: (a[k],) for k in ("lambda", "L", "u", "measure", "S", "c")},
            "D": {k: (d[k],) for k in ("lambda", "delta", "c")},
            "RM3": {"rows": rows},
            "variants": RM3_VARIANTS}


def complete(model: Model, listed: list[int], ranges: list[list[dict]]) -> bool:
    rows = [{"path": model.paths[at], "start_line": model.chunks[at]["start_line"],
             "end_line": model.chunks[at]["end_line"]} for at in listed[:TOP]]
    return all(any(scorer.holds(p, r) for p in rows for r in part) for part in ranges)


def own_words(model: Model, question: Question, a: dict) -> dict:
    """The mark "its own words" for one setting of A or D on one question: right
    passages inside the fence that lose a place, and a text question of the four
    kinds that loses a complete answer; also the never-widened mark."""
    today = model.today(question.text)
    cover, weights, holds = cover_of(model, today.words, today.groups)
    blocked = blocked_of(model, today, set())
    if "delta" in a:
        x = layer_d(model, today, holds, weights, blocked, (a["delta"],), set())[a["delta"]]
    else:
        grid = {"L": (a["L"],), "u": (a["u"],), "measure": (a["measure"],), "S": (a["S"],)}
        x = layer_a(model, today, holds, weights, blocked, grid, set())[0][a["L"], a["u"], a["measure"], a["S"]]
    inside = inside_of(cover, a["c"])
    extra = {at: a["lambda"] * v for at, v in x.items()}
    full = joined_full(today.order, today.scores, model.ids, extra, inside)
    place = {at: n for n, at in enumerate(full)}
    lost = sum(1 for at in question.worth if at in inside and at in today.pos and place[at] > today.pos[at])
    gained_blocked = sum(1 for at, v in extra.items() if v > 0 and at in blocked)
    incomplete = bool(question.kind in ("word", "phrase", "number", "filename")
                      and complete(model, today.order, question.ranges)
                      and not complete(model, full, question.ranges))
    return {"right_lost_a_place": lost, "gained_though_blocked": gained_blocked, "lost_complete": incomplete}


def judge_marks(records: list[dict], grid: dict, chosen: dict, own: dict) -> dict:
    """The marks. A's are taken over the three sets; D's gain, interval, rival and
    harm on the text set alone (its two other marks on every question, of both halves:
    `own` is {name: {half: counts}}). The rival is the reading `MARK_VARIANT`; all
    four readings are printed."""
    variant = MARK_VARIANT
    settings = settings_of(grid)
    answered = [r for r in records if r["answered"]]

    def rows_of_rm3(reading):
        return {PAGE_FORM_LABEL: PAGE_FORM, CHOSEN_LABEL: chosen[f"RM3-{reading}"]["setting"]}

    rm3_rows = rows_of_rm3(variant)

    def differences(held, family, row):
        at = settings[family].index(row)
        out: dict[str, list] = {}
        for r in held:
            out.setdefault(r["set"], []).append(r["values"][family][at] - r["today"])
        return out, at

    def rivals(held):
        return {label: interval(differences(held, f"RM3-{variant}", row)[0]) for label, row in rm3_rows.items()}

    out = {"rm3": rivals(answered), "candidates": {}, "work_note": AT_NOTHING,
           "the_rival_that_is_the_mark": variant, "harm_note": HARM_NOTE,
           "readings_of_rm3": {reading: {
               "settings": rows_of_rm3(reading),
               "the three sets": {label: interval(differences(answered, f"RM3-{reading}", row)[0])
                                  for label, row in rows_of_rm3(reading).items()},
               "the text set": {label: interval(differences([r for r in answered if r["set"] == "text"],
                                                            f"RM3-{reading}", row)[0])
                                for label, row in rows_of_rm3(reading).items()}}
               for reading in RM3_VARIANTS}}
    for name in ("A", "D"):
        row = chosen[name]["setting"]
        held = [r for r in answered if name == "A" or r["set"] == "text"]
        entry: dict = {"answered": len(held), "own": own[name], "work": work_of(records, row),
                       "scope": "the three sets" if name == "A" else "the text set"}
        marks = {"own_words": all(half["right_lost_a_place"] == 0 and half["lost_complete"] == 0
                                  for half in own[name].values()),
                 "never_widened": all(half["gained_though_blocked"] == 0 for half in own[name].values()),
                 "bytes": True}
        if held:
            diffs, at = differences(held, name, row)
            result = interval(diffs)
            against = rivals(held)
            falls = sum(1 for r in held if r["today"] - r["values"][name][at] > 0.05)
            rises = sum(1 for r in held if r["values"][name][at] - r["today"] > 0.05)
            lose_last = sum(1 for r in held if r["today"] > 0 and r["values"][name][at] == 0)
            marks.update(gain=(result["mean"] >= (0.02 if name == "D" else 0.01) - EPS and result["low"] > EPS
                               and (name == "D" or all(v >= -0.005 - EPS for v in result["by_set"].values()))),
                         against_rival=all(result["mean"] > x["mean"] + EPS for x in against.values()),
                         harm=falls <= rises / 2 and lose_last <= len(held) / 100)
            entry.update(result, rise=rises, fall=falls, lose_last_right=lose_last, rm3=against)
        else:
            marks.update(gain=False, against_rival=False, harm=False)
        if name == "D" and answered:
            all_three = differences(answered, name, row)[0]
            mean_d = gain({s: math.fsum(v) / len(v) for s, v in all_three.items()})
            entry["not the mark"] = {"by the mean of the sets": {"D": mean_d,
                                     **{label: x["mean"] for label, x in out["rm3"].items()}}}
        marks["work"] = percentile([r["read"] for r in records], 0.95) <= 600 if name == "A" else True
        entry["marks"] = marks
        out["candidates"][name] = entry
    return out


# ---------------------------------------------------------------- shown, never judged

def shown_lists(model: Model, today: Today, chosen: dict) -> dict[str, list[int]]:
    """Every list the judging run shows for one question, up to `DEEP` long ("set
    apart" is ten long by its making)."""
    ids = model.ids
    cover, weights, holds = cover_of(model, today.words, today.groups)
    blocked = blocked_of(model, today, set())

    def fence(c):
        inside = inside_of(cover, c)
        return inside, sorted(today.pos[at] for at in inside if at in today.pos)

    out: dict[str, list[int]] = {}
    for name in ("A", "D"):
        setting = chosen[name]["setting"]
        if name == "A":
            grid = {k: (setting[k],) for k in ("L", "u", "measure", "S")}
            missing, every, _read, _ties = layer_a(model, today, holds, weights, blocked, grid, set())
            key = (setting["L"], setting["u"], setting["measure"], setting["S"])
            x, x_all = missing[key], every[key]
        else:
            x = x_all = layer_d(model, today, holds, weights, blocked, (setting["delta"],), set())[setting["delta"]]
        lam = setting["lambda"]
        deep = top_alone(x_all, ids, DEEP)
        out[name] = Fenced(today, ids, x, *fence(setting["c"]), k=DEEP).top(lam)
        out[f"{name}-unfenced"] = Fenced(today, ids, x, *fence(None), k=DEEP).top(lam)
        out[f"{name}-alone"] = deep
        out[f"{name}-apart"] = top_apart(today, ids, x, fence(APART_C)[0], lam)
        out[f"{name}-place"] = top_place(today, ids, deep, DEEP)
    cache: dict = {}
    for variant in RM3_VARIANTS:
        for label, row in (("page", PAGE_FORM), ("chosen", chosen[f"RM3-{variant}"]["setting"])):
            out[f"RM3-{variant} {label}"] = rm3_top(model, today, row["passages"], row["words"], row["old"],
                                                    variant, cache, DEEP)
    return out


def shown_of(listed: list[int], today_deep: list[int], worth: dict, judged: set, ten_only: bool = False) -> dict:
    """What the page counts and shows of one list. *Found*: a right passage today's
    first 100 lacked; *up*: a right one of them standing higher; both within the
    list's first 10 and first 100."""
    out: dict = {"unjudged10": unjudged(listed, judged)}
    if not worth:
        return out
    before = {at: n for n, at in enumerate(today_deep)}
    out["ndcg10"] = ndcg(listed, worth)
    for k in (5, TOP, DEEP):
        out[f"recall{k}"] = (None if ten_only and k > TOP
                             else sum(1 for at in set(listed[:k]) if at in worth) / len(worth))
    first = next((n for n, at in enumerate(listed[:TOP], 1) if at in worth), None)
    out["mrr10"] = 1.0 / first if first else 0.0
    for k in (TOP, DEEP):
        head = None if ten_only and k > TOP else listed[:k]
        out[f"found{k}"] = None if head is None else sum(1 for at in head if at in worth and at not in before)
        out[f"up{k}"] = None if head is None else sum(1 for n, at in enumerate(head)
                                                      if at in worth and at in before and n < before[at])
    return out


def shown_record(model: Model, question: "Question", chosen: dict) -> tuple[dict, bool]:
    """({list name: its figures}, whether a word of the question is held only in titles)."""
    today = model.today(question.text)
    deep = today.order[:DEEP]
    out = {"today": shown_of(deep, deep, question.worth, question.judged)}
    for name, listed in shown_lists(model, today, chosen).items():
        out[name] = shown_of(listed, deep, question.worth, question.judged, name.endswith("-apart"))
        out[name]["only_layer"] = not today.order and bool(listed)
        if name.endswith("-apart"):     # right passages today had at places 9 and 10
            out[name]["pushed"] = sum(1 for at in today.order[APART_KEPT:TOP]
                                      if at in question.worth and at not in listed[:TOP])
    title_only = any(not model.count_of(w, today.groups) and model.held_in_title(w, today.groups)
                     for w in today.words)
    return out, bool(title_only)


def question_times(model: Model, index: dict, question: "Question", chosen: dict) -> dict:
    """Seconds for one question: the reference (today), the program with every layer
    off, and with A or D at its chosen setting. Nothing is kept from an earlier one."""
    def timed(run):
        model._group_cache.clear()
        model._files_of.clear()
        began = time.perf_counter()
        run()
        return time.perf_counter() - began

    def layer(name):
        setting = chosen[name]["setting"]
        today = model.today(question.text)
        cover, weights, holds = cover_of(model, today.words, today.groups)
        blocked = blocked_of(model, today, set())
        if name == "A":
            grid = {k: (setting[k],) for k in ("L", "u", "measure", "S")}
            key = (setting["L"], setting["u"], setting["measure"], setting["S"])
            x = layer_a(model, today, holds, weights, blocked, grid, set())[0][key]
        else:
            x = layer_d(model, today, holds, weights, blocked, (setting["delta"],), set())[setting["delta"]]
        inside = inside_of(cover, setting["c"])
        posts = sorted(today.pos[at] for at in inside if at in today.pos)
        Fenced(today, model.ids, x, inside, posts).top(setting["lambda"])

    return {"today": timed(lambda: core.search(index, question.text, top_k=TOP)),
            "layer_off": timed(lambda: model.today(question.text)),
            "A": timed(lambda: layer("A")), "D": timed(lambda: layer("D"))}


def disagreements(record: dict, grid: dict, chosen: dict) -> int:
    """How many shown lists give another nDCG@10 than the scoring of the settings did."""
    if not record["answered"]:
        return 0
    settings = settings_of(grid)
    pairs = [(f"{n}{s}", f"{n}{s}", 0) for n in ("A", "D") for s in ("", "-unfenced", "-alone", "-apart", "-place")]
    for variant in RM3_VARIANTS:
        family = f"RM3-{variant}"
        for label, row in (("page", PAGE_FORM), ("chosen", chosen[family]["setting"])):
            pairs.append((f"{family} {label}", family, settings[family].index(row)))
    return sum(1 for name, family, at in pairs if record["shown"][name]["ndcg10"] != record["values"][family][at])


def mean(values: list) -> float | None:
    values = [v for v in values if v is not None]
    return math.fsum(values) / len(values) if values else None


def shown_summary(records: list[dict], chosen: dict) -> dict:
    """Every figure the page counts and shows, by set and over the sets."""
    sets = sorted({r["set"] for r in records})
    out: dict = {"lists": {}, "questions": {}, "price_of_the_fence": {}, "ties_of_a": {}, "seconds": {}}
    for name in sets:
        held = [r for r in records if r["set"] == name]
        out["questions"][name] = {"asked": len(held), "answered": sum(1 for r in held if r["answered"]),
                                  "with_a_word_held_only_in_titles": sum(1 for r in held if r["title_only"])}
    averaged = ("ndcg10", "recall5", "recall10", "recall100", "mrr10")
    counted = ("unjudged10", "found10", "found100", "up10", "up100", "pushed")
    alone = "unanswered_with_results_only_through_the_layer"
    for listed in records[0]["shown"]:
        by_set = {}
        for name in sets:
            held = [r for r in records if r["set"] == name]
            answered = [r for r in held if r["answered"]]
            row = {k: mean([r["shown"][listed].get(k) for r in answered]) for k in averaged}
            for k in counted:
                values = [r["shown"][listed].get(k) for r in answered]
                row[k] = None if all(v is None for v in values) else sum(v for v in values if v is not None)
            row["gain"] = mean([r["shown"][listed]["ndcg10"] - r["today"] for r in answered])
            row[alone] = sum(1 for r in held if not r["answered"] and r["shown"][listed].get("only_layer"))
            by_set[name] = row
        over = {k: mean([by_set[n][k] for n in sets]) for k in (*averaged, "gain")}
        for k in (*counted, alone):
            values = [by_set[n][k] for n in sets if by_set[n][k] is not None]
            over[k] = sum(values) if values else None
        out["lists"][listed] = {"by_set": by_set, "over_the_sets": over}
    for name in ("A", "D"):
        out["price_of_the_fence"][name] = (out["lists"][f"{name}-unfenced"]["over_the_sets"]["gain"]
                                           - out["lists"][name]["over_the_sets"]["gain"])
    setting = chosen["A"]["setting"]
    key = f"{setting['L']}|{setting['u']}|{setting['measure']}"
    for name in sets:
        held = [r for r in records if r["set"] == name]
        ties = [r["ties"].get(key, [0, 0]) for r in held]
        out["ties_of_a"][name] = {"used": sum(v[0] for v in ties), "on_two_files": sum(v[1] for v in ties)}
        out["seconds"][name] = {
            kind: {"middle": percentile([r["seconds_by"][kind] for r in held], 0.5),
                   "95_of_100": percentile([r["seconds_by"][kind] for r in held], 0.95)}
            for kind in records[0]["seconds_by"]}
    return out


def gains_of(records: list[dict], grid: dict, chosen: dict) -> dict:
    """By family, the gain (and by set) of the settings `chosen` on `records`."""
    settings = settings_of(grid)
    out = {}
    for family in ("A", "D", *(f"RM3-{v}" for v in RM3_VARIANTS)):
        by = family_means(records, family, settings[family].index(chosen[family]["setting"]))
        out[family] = {"gain": gain(by), "by_set": by}
    return out


def settings_file(path: Path) -> tuple[dict, str]:
    """(the chosen settings, the file's digest): of a choosing on the choosing half
    with all three sets, and no other."""
    data = path.read_bytes()
    value = json.loads(data)
    if value.get("half") != CHOOSING:
        raise Refused("The settings were not chosen on the choosing half.")
    if set(value.get("sets", {})) != set(SETS):
        raise Refused("The settings were not chosen on the three sets.")
    wanted = {"A", "D", *(f"RM3-{v}" for v in RM3_VARIANTS)}
    if not wanted <= set(value.get("chosen", {})):
        raise Refused("The file lacks a chosen setting.")
    return value["chosen"], hashlib.sha256(data).hexdigest()


def cost(work: Path, set_name: str) -> dict:
    """Time and memory to learn and to add one file. It asks no question. The layer
    learns nothing and stores nothing; what it adds is the marks of equal passages."""
    target = work / set_name / "cost"
    if target.exists():
        raise Refused("The set's cost folder exists already.")
    shutil.copytree(work / set_name / "corpus", target)

    def timed(run):
        began = time.perf_counter()
        value = run()
        return value, time.perf_counter() - began

    def peak(run):
        tracemalloc.start()
        try:
            run()
            return tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()

    index, learn = timed(lambda: core.build_index(target))
    learn_peak = peak(lambda: core.build_index(target))
    model = Model(index["chunks"])
    _none, marks = timed(model._witnesses)
    marks_peak = peak(model._witnesses)
    added = "added-for-cost.txt"
    (target / added).write_text("zorva quillon brast\n", encoding="utf-8")
    after, add = timed(lambda: core.build_index(target, previous_index=index))
    add_peak = peak(lambda: core.build_index(target, previous_index=index))
    new = [c["terms"] for c in after["chunks"] if c["path"] == added]
    _none, one_marks = timed(lambda: [tuple(sorted(terms.items())) for terms in new])
    b_learns = {}
    for width in B_WIDTHS:
        _none, whole = timed(lambda: learn_b(Model(index["chunks"]), width, 4))
        _none, again = timed(lambda: learn_b(Model(after["chunks"]), width, 4))
        b_learns[str(width)] = {"learn_seconds": whole, "add_one_file_seconds": again}
    return {"set": set_name, "B": {"by_width": b_learns, "peak_resident_bytes": peak_rss(),
                                   "note": "One file more: all is learned anew."},
            "passages": len(index["chunks"]), "passages_after_adding_one_file": len(after["chunks"]),
            "today": {"learn_seconds": learn, "learn_peak_bytes": learn_peak,
                      "add_one_file_seconds": add, "add_one_file_peak_bytes": add_peak},
            "layer_adds": {"learned": 0, "stored_bytes": 0, "marks_at_load_seconds": marks,
                           "marks_at_load_peak_bytes": marks_peak, "marks_for_one_file_seconds": one_marks,
                           "a_mark_of_8_bytes_each_would_be_bytes": 8 * len(index["chunks"])}}


# ================================================================ the second step (S8-T37)
#
# Candidates B and C, and C's own rival C0. No line above scores otherwise for it.

# ---------------------------------------------------------------- texts in their order

class Ordered:
    """For B, two passages are the same *text* when they hold the same words in the
    same order. `tokens` holds each different text once; a count of files is
    `Model.count_files` over these texts."""

    def __init__(self, model: Model):
        found: dict[tuple, int] = {}
        self.tokens: list[tuple] = []
        self.text_of: list[int] = []
        self.lowest: list[int] = []
        self.text_files: list[set[str]] = []
        for at, chunk in enumerate(model.chunks):
            words = tuple(core.tokenize(chunk["text"]))
            text = found.setdefault(words, len(self.tokens))
            if text == len(self.tokens):
                self.tokens.append(words)
                self.lowest.append(at)
                self.text_files.append(set())
            elif model.ids[at] < model.ids[self.lowest[text]]:
                self.lowest[text] = at
            self.text_files[text].add(model.paths[at])
            self.text_of.append(text)
        of_file: dict[str, set[int]] = {}
        for at, path in enumerate(model.paths):
            of_file.setdefault(path, set()).add(self.text_of[at])
        one = {path for path, texts in of_file.items() if len(texts) == 1}
        self.alone = [files <= one for files in self.text_files]
        self.file_count = self.count_files(range(len(self.tokens)))

    def count_files(self, texts) -> int:
        return Model.count_files(self, texts)


def ordered_of(model: Model) -> Ordered:
    if getattr(model, "_ordered", None) is None:
        model._ordered = Ordered(model)
    return model._ordered


# ---------------------------------------------------------------- B: what is learned

B_WIDTHS = (1, 4)
B_WEIGHTS = ("count", "ppmi")
B_MIN_FILES = 3
B_KEPT = 200            # a word's commonest contexts
B_CROWD = 1000          # a context that more listed words have is skipped
B_MOST = 4              # the greatest K of the grid
B_LOWEST_F = 0.4        # the smallest f of the grid
B_READ = 50             # texts the guard reads for a stand-in, at most
_LEARN: dict = {}


def _likest(part: list[int]) -> list:
    """For each word of `part`: its likest words as (-cosine squared, word)."""
    vectors, held, norms = _LEARN["vectors"], _LEARN["held"], _LEARN["norms"]
    floor = B_LOWEST_F * B_LOWEST_F - EPS
    out = []
    for u in part:
        dot: dict = {}
        twice: set = set()
        for code, a in vectors[u]:
            for v, b in held[code]:
                if v in dot:
                    dot[v] += a * b
                    twice.add(v)
                else:
                    dot[v] = a * b
        twice.discard(u)                    # `twice`: at least 2 contexts in common
        norm = norms[u]
        found = []
        for v in twice:
            d = dot[v]
            square = d * d / (norm * norms[v])
            if square >= floor:
                found.append((-square, v))
        if found:
            out.append((u, heapq.nsmallest(B_MOST, found)))
    return out


def context_counts(view: Ordered, width: int, listed: set, rank: dict) -> tuple[dict, int]:
    """{word * span + context: the count of files} for the words of `listed`, and
    `span`. A context is 2 * the neighbour's rank by bytes, plus 1 on the right."""
    span = 2 * len(rank)
    counts: dict[int, int] = {}
    shared: dict[int, list] = {}
    for text, words in enumerate(view.tokens):
        ids = [rank[w] for w in words]
        seen = set()
        for i, u in enumerate(ids):
            if u not in listed:
                continue
            base = u * span
            for j in range(max(0, i - width), i):
                seen.add(base + 2 * ids[j])
            for j in range(i + 1, min(len(ids), i + width + 1)):
                seen.add(base + 2 * ids[j] + 1)
        if view.alone[text]:
            for key in seen:
                counts[key] = counts.get(key, 0) + 1
        else:
            for key in seen:
                shared.setdefault(key, []).append(text)
    for key, texts in shared.items():
        counts[key] = counts.get(key, 0) + view.count_files(texts)
    return counts, span


def cut_table(counts: dict, span: int) -> tuple[dict, int]:
    """({word: [(context, count)] in the contexts' order}, contexts skipped):
    crowded contexts left out first, then each word's commonest."""
    crowd = Counter(key % span for key in counts)
    skipped = {code for code, n in crowd.items() if n > B_CROWD}
    per: dict[int, list] = {}
    for key, count in counts.items():
        u, code = divmod(key, span)
        if code not in skipped:
            per.setdefault(u, []).append((-count, code))
    return ({u: sorted((code, -minus) for minus, code in sorted(held)[:B_KEPT]) for u, held in per.items()},
            len(skipped))


def weighed(table: dict, weight: str) -> dict:
    """The lists as they are compared. PPMI's sums are those of the cut table;
    a context that weighs nothing is left out."""
    if weight == "count":
        return table
    total = sum(count for held in table.values() for _c, count in held)
    of_context: Counter = Counter()
    for held in table.values():
        for code, count in held:
            of_context[code] += count
    out = {}
    for u, held in table.items():
        of_word = sum(count for _c, count in held)
        values = [(code, math.log((count * total) / (of_word * of_context[code])))
                  for code, count in held if count * total > of_word * of_context[code]]
        if values:
            out[u] = values
    return out


def neighbours_of(vectors: dict, processes: int) -> list:
    held: dict[int, list] = {}
    norms = {}
    for u in sorted(vectors):
        for code, value in vectors[u]:
            held.setdefault(code, []).append((u, value))
        norms[u] = (sum(v * v for _c, v in vectors[u]) if all(isinstance(v, int) for _c, v in vectors[u])
                    else math.fsum(v * v for _c, v in vectors[u]))
    _LEARN.update(vectors=vectors, held=held, norms=norms)
    order = sorted(vectors)
    parts = [order[n::processes * 8] for n in range(processes * 8)]
    try:
        if processes <= 1:
            found = [_likest(p) for p in parts]
        else:
            with multiprocessing.get_context("fork").Pool(processes) as pool:
                found = pool.map(_likest, parts, chunksize=1)
    finally:
        _LEARN.clear()
    return sorted(item for part in found for item in part)


def on_two_files(view: Ordered, pairs: list, vectors: dict, counts: dict, width: int, rank: dict) -> set:
    """The pairs whose shared contexts two files teach: the files that hold a shared
    context for either word."""
    span = 2 * len(rank)
    maybe = {}
    wanted: set = set()
    for u, v in pairs:
        shared = {c for c, _ in vectors[u]} & {c for c, _ in vectors[v]}
        keys = [w * span + c for w in (u, v) for c in shared]
        if all(counts[k] <= 2 for k in keys):
            maybe[u, v] = keys
            wanted.update(keys)
    texts: dict[int, set] = {}
    if wanted:
        words = {k // span for k in wanted}
        for text, tokens in enumerate(view.tokens):
            ids = [rank[w] for w in tokens]
            for i, u in enumerate(ids):
                if u not in words:
                    continue
                base = u * span
                for j in range(max(0, i - width), min(len(ids), i + width + 1)):
                    if j != i:
                        key = base + 2 * ids[j] + (j > i)
                        if key in wanted:
                            texts.setdefault(key, set()).add(text)
    return {pair for pair, keys in maybe.items() if view.count_files(set().union(*(texts[k] for k in keys))) == 2}


def learn_b(model: Model, width: int, processes: int = 1) -> dict:
    """B's table of one width, both weightings: {word: [[neighbour, cosine squared,
    taught by two files]]}, the likest first, up to `B_MOST`, none under the
    smallest `f` of the grid."""
    view = ordered_of(model)
    held_by: dict[str, list] = {}
    for text, words in enumerate(view.tokens):
        for word in set(words):
            held_by.setdefault(word, []).append(text)
    words = sorted(held_by, key=lambda w: w.encode("utf-8"))
    rank = {word: n for n, word in enumerate(words)}
    common = max(10, view.file_count / 10)
    listed = {rank[w] for w in words if B_MIN_FILES <= view.count_files(held_by[w]) <= common}
    counts, span = context_counts(view, width, listed, rank)
    table, skipped = cut_table(counts, span)
    out: dict = {"w": width, "files": view.file_count, "dictionary": len(words), "words_with_limits": len(listed),
                 "contexts_skipped": skipped, "tables": {}, "entries": sum(len(v) for v in table.values())}
    for weight in B_WEIGHTS:
        vectors = weighed(table, weight)
        found = neighbours_of(vectors, processes)
        two = on_two_files(view, [(u, v) for u, near in found for _s, v in near], vectors, counts, width, rank)
        out["tables"][weight] = {words[u]: [[words[v], -square, (u, v) in two] for square, v in near]
                                 for u, near in found}
    return out


def taken(table: dict, word: str, k: int, f: float) -> list:
    """The `k` likest of a word with a cosine of at least `f`."""
    return [row for row in table.get(word, ()) if row[1] >= f * f - EPS][:k]


def table_bytes(tables: dict, setting: dict) -> int:
    """The table of one setting as the page lays it out: 5 bytes a neighbour and an
    offset of 4 bytes for each word of the dictionary."""
    held = tables[setting["w"]]
    table = held["tables"][setting["weight"]]
    near = sum(len(taken(table, word, setting["K"], setting["f"])) for word in table)
    return 5 * near + 4 * (held["dictionary"] + 1)


# ---------------------------------------------------------------- B: at a question

def stands_near(tokens: tuple, word: str, others: set, width: int) -> bool:
    for i, held in enumerate(tokens):
        if held == word and any(tokens[j] in others
                                for j in range(max(0, i - width), min(len(tokens), i + width + 1)) if j != i):
            return True
    return False


def guard(model: Model, view: Ordered, t: str, others: set, width: int) -> tuple[bool, int]:
    """(whether a text read holds `t` within `width` words of another word of the
    question, the texts read): up to `B_READ` different texts among those the word
    lists give as holding both."""
    with_other: set = set()
    for other in others:
        with_other.update(at for at, _f in model.post.get(other, ()))
    both = with_other.intersection(at for at, _f in model.post.get(t, ()))
    reps = sorted((view.lowest[x] for x in {view.text_of[at] for at in both}), key=lambda i: model.ids[i])
    if len(reps) > B_READ:
        reps = [reps[i * len(reps) // B_READ] for i in range(B_READ)]
    passed = [stands_near(view.tokens[view.text_of[at]], t, others, width) for at in reps]
    return any(passed), len(reps)


def widened(model: Model, today: Today, holds: dict, weights: dict, fixed: set) -> list[str]:
    """The words of the question a stand-in may be found for."""
    return [w for w in today.words if w in weights and w not in fixed and not has_digit(w) and len(holds[w]) < model.n]


def own_members(model: Model, today: Today) -> set[str]:
    return {m for w in today.words for m, _ in model.members(w, today.groups)} | set(today.words)


def add_extras(model: Model, target: dict, open_target: dict, values: dict, weight: float, held: set,
               blocked: set) -> None:
    for at, value in values.items():
        if at in blocked:
            continue
        extra = weight * min(1.0, value)
        open_target[at] = open_target.get(at, 0.0) + extra
        if at not in held:
            target[at] = target.get(at, 0.0) + extra


def layer_b(model: Model, today: Today, holds: dict, weights: dict, blocked: set, tables: dict, combos: list,
            fixed: set = frozenset()) -> dict:
    """{(K, w, weight, f, guard): (extras where missing, extras of every passage)}
    before lambda, under "x"; the narrower guard's under "near" (guard on only);
    the texts read, the ties used and those taught by two files, and what each
    setting's extras are made of ("made": equal where the extras are equal)."""
    view = ordered_of(model)
    own = own_members(model, today)
    words = widened(model, today, holds, weights, fixed)
    others = {w: {m for o in today.words if o != w for m, _ in model.members(o, today.groups)} for w in words}
    out: dict = {"x": {}, "near": {}, "read": {}, "ties": {}, "made": {}, "made_near": {}}
    asked: dict = {}
    values: dict = {}
    near_values: dict = {}
    for combo in combos:
        k, width, weight_name, f, on = combo
        missing, every, near_missing, near_every = {}, {}, {}, {}
        read, used, two_files, made = 0, 0, 0, []
        for word in words:
            found = [row for row in taken(tables[width]["tables"][weight_name], word, k, f) if row[0] not in own]
            if on == "on":
                accepted = []
                for row in found:
                    if not others[word]:
                        break               # a question of one word gets nothing
                    key = (word, row[0], width)
                    if key not in asked:
                        asked[key] = guard(model, view, row[0], others[word], width)
                    read += asked[key][1]
                    if asked[key][0]:
                        accepted.append(row)
                found = accepted
            used += len(found)
            two_files += sum(1 for row in found if row[2])
            parts_of = tuple((t, math.sqrt(square)) for t, square, _two in found)
            made.append((word, parts_of))
            if (word, parts_of) not in values:
                best: dict[int, float] = {}
                for t, a in parts_of:
                    for at, part in model.part(t, {}).items():
                        if a * part > best.get(at, 0.0):
                            best[at] = a * part
                values[word, parts_of] = best
            add_extras(model, missing, every, values[word, parts_of], weights[word], holds[word], blocked)
            if on == "on":
                key = (word, parts_of, width)
                if key not in near_values:
                    best = {}
                    for t, a in parts_of:
                        for at, part in model.part(t, {}).items():
                            if a * part > best.get(at, 0.0) and stands_near(view.tokens[view.text_of[at]], t,
                                                                            others[word], width):
                                best[at] = a * part
                    near_values[key] = best
                add_extras(model, near_missing, near_every, near_values[key], weights[word], holds[word], blocked)
        out["x"][combo] = (missing, every)
        out["made"][combo] = tuple(made)
        out["read"][combo], out["ties"][combo] = read, [used, two_files]
        if on == "on":
            out["near"][combo] = (near_missing, near_every)
            out["made_near"][combo] = ("near", width, tuple(made))
    return out


# ---------------------------------------------------------------- C and C0

C_LEAST, C_SHARE_TENTHS = 3, 6
C_TAKEN, C_STRONGEST = 10, 20
C_READ = 50


def letters(word: str) -> list[str]:
    """What a reader sees as one letter: a character with the marks (and joiners)
    that follow it."""
    out: list[str] = []
    for character in word:
        kind = unicodedata.category(character)
        if out and (kind[0] == "M" or kind == "Cf"):
            out[-1] += character
        else:
            out.append(character)
    return out


def same_beginning(a: str, b: str) -> bool:
    """At least 3 letters and at least 60 % of the shorter word."""
    x, y = letters(a), letters(b)
    n = 0
    while n < min(len(x), len(y)) and x[n] == y[n]:
        n += 1
    return n >= C_LEAST and 10 * n >= C_SHARE_TENTHS * min(len(x), len(y))


def by_beginning(model: Model) -> dict:
    """The dictionary by its first three letters."""
    if getattr(model, "_by_beginning", None) is None:
        out: dict[tuple, list] = {}
        for word in sorted(model.post):
            head = letters(word)[:C_LEAST]
            if len(head) == C_LEAST:
                out.setdefault(tuple(head), []).append(word)
        model._by_beginning = out
    return model._by_beginning


def spelled_alike(model: Model, word: str, own: set) -> tuple[list[str], int]:
    """(the 10 in most passages that pass (1) and (2), the dictionary words looked at)."""
    pool = by_beginning(model).get(tuple(letters(word)[:C_LEAST]), [])
    passing = [t for t in pool if t not in own and same_beginning(word, t)]
    return (sorted(passing, key=lambda t: (-model.df[t], t.encode("utf-8")))[:C_TAKEN], len(pool))


def company(model: Model, word: str, groups: dict, leave: set, size: int) -> tuple[list[str], int]:
    """(the words beside `word` by A's share with u = 2, strongest first, only those
    above 0, the words of `leave` left out; the passages read): A's steps 1 to 3."""
    holders = model.readable(word, groups)
    if model.count_files(model.text_of[i] for i in holders) < 2:
        return [], 0
    sample = (holders if len(holders) <= size else [holders[i * len(holders) // size] for i in range(size)])
    m = model.count_files(model.text_of[i] for i in sample)
    together: dict[str, list[int]] = {}
    for at in sample:
        text = model.text_of[at]
        for t in model.terms[at]:
            together.setdefault(t, []).append(text)
    common = max(10, model.file_count / 10)
    scored = []
    for t, texts in together.items():
        if t in leave or len(texts) < 2:
            continue
        n = model.count_files(texts)
        if n < 2:
            continue
        d = model.files_with(t)
        if d > common or d < 2:
            continue
        a = (n - 1) / (m + 1) - d / model.file_count
        if a > 0.0:
            scored.append((-a, t.encode("utf-8"), t))
    return [t for _a, _b, t in sorted(scored)], len(sample)


def layer_c(model: Model, today: Today, holds: dict, weights: dict, blocked: set, hs, fixed: set = frozenset(),
            with_c: bool = True) -> dict:
    """{h: (extras where missing, extras of every passage)} before lambda under "x"
    (h 0 is C0), with the passages read by C, the dictionary words looked at for
    each word, the ties used and those on two files, and "made" as in `layer_b`.
    With `with_c` false only C0 is worked, which reads nothing."""
    own = own_members(model, today)
    keys = [0, *(hs if with_c else ())]
    out: dict = {"x": {h: ({}, {}) for h in keys}, "read": 0, "looked": [], "ties": {h: [0, 0] for h in keys},
                 "made": {h: [] for h in keys}}
    for word in widened(model, today, holds, weights, fixed):
        alike, looked = spelled_alike(model, word, own)
        out["looked"].append(looked)
        shared: dict = {}
        if with_c and alike:
            group = {m for m, _ in model.members(word, today.groups)} | {word}
            mine, read = company(model, word, today.groups, group, SAMPLE)
            out["read"] += read
            for t in alike:
                theirs, read = company(model, t, {}, group | {t}, C_READ)
                out["read"] += read
                beside = [x for x in mine if x != t][:C_STRONGEST]
                shared[t] = len(set(beside) & set(theirs[:C_STRONGEST]))
        parts = {t: model.part(t, {}) for t in alike}
        held_texts = model.held_in_text(word, today.groups)
        for h in keys:
            accepted = [t for t in alike if not h or shared[t] >= h]
            best: dict[int, float] = {}
            for t in accepted:
                for at, part in parts[t].items():
                    if part > best.get(at, 0.0):
                        best[at] = part
            missing, every = out["x"][h]
            add_extras(model, missing, every, best, weights[word], holds[word], blocked)
            out["made"][h].append((word, tuple(accepted)))
            out["ties"][h][0] += len(accepted)
            out["ties"][h][1] += sum(1 for t in accepted if model.count_files(
                {model.text_of[i] for i in held_texts | {at for at, _f in model.post[t]}}) == 2)
    out["made"] = {h: tuple(v) for h, v in out["made"].items()}
    return out


# ---------------------------------------------------------------- every setting

GRID_BC = {
    "B": {"lambda": (0.3, 0.5, 0.7), "K": (2, 4), "w": B_WIDTHS, "weight": B_WEIGHTS, "f": (0.4, 0.6),
          "guard": ("on", "off"), "c": (1.0, 0.75, 0.5)},
    "C": {"lambda": (0.3, 0.5, 0.8), "h": (1, 3), "c": (1.0, 0.75, 0.5)},
    "C0": {"lambda": (0.3, 0.5, 0.8), "c": (1.0, 0.75, 0.5)},
}
SECOND = ("B", "C", "C0")
B_KEYS = ("K", "w", "weight", "f", "guard")


def settings_bc(grid: dict) -> dict[str, list[dict]]:
    """The settings of B, C and C0 in the order of the page."""
    out: dict[str, list[dict]] = {}
    for family in SECOND:
        if family not in grid:
            continue
        g = grid[family]
        names = {"B": B_KEYS, "C": ("h",), "C0": ()}[family]
        tails = [{}]
        for name in names:
            tails = [{**tail, name: value} for tail in tails for value in g[name]]
        heads = [{"lambda": lam, **tail} for lam in g["lambda"] for tail in tails]
        out[family] = [{**h, "c": c} for h in heads for c in g["c"]]
        out[f"{family}-unfenced"] = [{**h, "c": None} for h in heads]
        out[f"{family}-apart"] = list(heads)
        out[f"{family}-alone"] = list(tails)
        out[f"{family}-place"] = list(tails)
        if family == "B":
            out["B-near"] = [row for row in out["B"] if row["guard"] == "on"]
    return out


def b_name(setting: dict) -> str:
    return "|".join(str(setting[k]) for k in B_KEYS)


def evaluate_bc(model: Model, question: "Question", grid: dict, tables: dict, fixed: set = frozenset()) -> dict:
    """Every setting of B, C and C0 of `grid` on one question."""
    began = time.time()
    today = model.today(question.text)
    worth = question.worth
    cover, weights, holds = cover_of(model, today.words, today.groups)
    blocked = blocked_of(model, today, set(fixed))
    settings = settings_bc(grid)
    values: dict[str, list] = {family: [None] * len(rows) for family, rows in settings.items()}
    unj: dict[str, list] = {family: [None] * len(rows) for family, rows in settings.items()
                            if family in (*SECOND, "B-near")}
    held_new: dict[str, list] = {family: [0] * len(settings[family]) for family in (*SECOND, "B-near")
                                 if family in settings}
    index = {family: {tuple(sorted(row.items(), key=str)): n for n, row in enumerate(rows)}
             for family, rows in settings.items()}
    fences: dict = {}
    seen: dict = {}

    def fence(c):
        if c not in fences:
            inside = inside_of(cover, c)
            fences[c] = (inside, sorted(today.pos[at] for at in inside if at in today.pos))
        return fences[c]

    def put(family, row, listed):
        n = index[family].get(tuple(sorted(row.items(), key=str)))
        if n is None:
            return
        values[family][n] = ndcg(listed, worth) if worth else None
        if family in unj:
            unj[family][n] = unjudged(listed, question.judged)
        if family in held_new and not today.order:
            held_new[family][n] = int(bool(listed))

    def lists_of(made, x, x_all, lambdas, cs):
        key = (made, tuple(lambdas), tuple(cs))
        if key not in seen:
            rows = {c: Fenced(today, model.ids, x, *fence(c)) for c in [*cs, None]}
            deep = top_alone(x_all, model.ids, DEEP)
            seen[key] = ({(lam, c): rows[c].top(lam) for lam in lambdas for c in [*cs, None]},
                         {lam: top_apart(today, model.ids, x, fence(APART_C)[0], lam) for lam in lambdas},
                         deep[:TOP], top_place(today, model.ids, deep))
        return seen[key]

    def run(name, lambdas, cs, head, made, x, x_all):
        joined, apart, alone, place = lists_of(made, x, x_all, lambdas, cs)
        for lam in lambdas:
            for c in cs:
                put(name, {**head, "lambda": lam, "c": c}, joined[lam, c])
            put(f"{name}-unfenced", {**head, "lambda": lam, "c": None}, joined[lam, None])
            put(f"{name}-apart", {**head, "lambda": lam}, apart[lam])
        put(f"{name}-alone", head, alone)
        put(f"{name}-place", head, place)

    reads: dict = {}
    ties: dict = {}
    looked: list = []
    if "B" in grid:
        g = grid["B"]
        combos = [(k, w, m, f, on) for k in g["K"] for w in g["w"] for m in g["weight"] for f in g["f"]
                  for on in g["guard"]]
        out = layer_b(model, today, holds, weights, blocked, tables, combos, set(fixed))
        for combo in combos:
            head = dict(zip(B_KEYS, combo))
            reads[f"B|{b_name(head)}"] = out["read"][combo]
            ties[f"B|{b_name(head)}"] = out["ties"][combo]
            run("B", g["lambda"], g["c"], head, out["made"][combo], *out["x"][combo])
            if combo in out["near"]:
                joined = lists_of(out["made_near"][combo], *out["near"][combo], g["lambda"], g["c"])[0]
                for lam in g["lambda"]:
                    for c in g["c"]:
                        put("B-near", {**head, "lambda": lam, "c": c}, joined[lam, c])
    if "C" in grid or "C0" in grid:
        g = grid.get("C", {})
        out = layer_c(model, today, holds, weights, blocked, g.get("h", ()), set(fixed), "C" in grid)
        looked = out["looked"]
        reads["C"] = out["read"]
        for h in g.get("h", ()):
            ties[f"C|{h}"] = out["ties"][h]
            run("C", g["lambda"], g["c"], {"h": h}, ("C", out["made"][h]), *out["x"][h])
        if "C0" in grid:
            ties["C0"] = out["ties"][0]
            run("C0", grid["C0"]["lambda"], grid["C0"]["c"], {}, ("C", out["made"][0]), *out["x"][0])
    return {"set": question.set, "q": question.q, "answered": bool(worth),
            "today": ndcg(today.order, worth) if worth else None,
            "today_unjudged": unjudged(today.order, question.judged), "today_length": len(today.order),
            "values": values, "unjudged": unj, "only_layer": held_new, "read": reads, "ties": ties,
            "looked": looked, "seconds": time.time() - began}


def work_bc(records: list[dict], family: str, setting: dict) -> dict:
    """The passages a question reads, and for C and C0 the dictionary words looked at."""
    key = f"B|{b_name(setting)}" if family == "B" else "C"
    out = {"passages_read": spread([0 if family == "C0" else r["read"][key] for r in records])}
    if family != "B":
        looked = [n for r in records for n in r["looked"]]
        out.update(dictionary_words_looked_at_for_one_word=spread(looked), words_widened=len(looked))
    return out


def merge_bc(records: list[dict], grid: dict) -> dict:
    settings = settings_bc(grid)
    every = {}
    for family, rows in settings.items():
        per = [family_means(records, family, n) for n in range(len(rows))]
        every[family] = [{"setting": row, "gain": gain(by), "by_set": by} for row, by in zip(rows, per)]
    out: dict = {"sets": {}, "every": every, "chosen": {}}
    for name in sorted({r["set"] for r in records}):
        held = [r for r in records if r["set"] == name]
        answered = [r for r in held if r["answered"]]
        out["sets"][name] = {
            "questions": len(held), "answered": len(answered),
            "today_ndcg10": math.fsum(r["today"] for r in answered) / len(answered) if answered else None,
            "seconds_median": percentile([r["seconds"] for r in held], 0.5)}
    answered = [r for r in records if r["answered"]]
    for family in SECOND:
        if family not in settings:
            continue
        rows = settings[family]
        best = pick(rows, [x["gain"] for x in every[family]])
        chosen = {"index": best, **every[family][best]}
        chosen["unjudged_first_ten"] = sum(r["unjudged"][family][best] for r in answered)
        chosen["unjudged_first_ten_today"] = sum(r["today_unjudged"] for r in answered)
        chosen["rise_over_0.05"] = sum(1 for r in answered if r["values"][family][best] - r["today"] > 0.05)
        chosen["fall_over_0.05"] = sum(1 for r in answered if r["today"] - r["values"][family][best] > 0.05)
        chosen["no_answer_only_layer"] = sum(r["only_layer"][family][best] for r in records if not r["answered"])
        head = {k: v for k, v in rows[best].items() if k != "c"}
        tail = {k: v for k, v in head.items() if k != "lambda"}
        unfenced = every[f"{family}-unfenced"]
        top = pick(settings[f"{family}-unfenced"], [x["gain"] for x in unfenced])
        chosen["unfenced_best"] = unfenced[top]
        chosen["unfenced_same_setting"] = next(x for x in unfenced
                                               if {k: v for k, v in x["setting"].items() if k != "c"} == head)
        for form, wanted in (("apart", head), ("alone", tail), ("place", tail)):
            chosen[f"form_{form}"] = next(x for x in every[f"{family}-{form}"] if x["setting"] == wanted)
        if family == "B":
            near = {**rows[best], "guard": "on"}
            chosen["near_same_setting"] = next((x for x in every["B-near"] if x["setting"] == near), None)
            narrow = settings["B-near"]
            if narrow:
                chosen["near_best"] = every["B-near"][pick(narrow, [x["gain"] for x in every["B-near"]])]
        chosen["work"] = work_bc(records, family, rows[best])
        key = f"B|{b_name(rows[best])}" if family == "B" else f"C|{rows[best]['h']}" if family == "C" else "C0"
        chosen["ties_used"] = sum(r["ties"][key][0] for r in records)
        chosen["ties_on_two_files"] = sum(r["ties"][key][1] for r in records)
        out["chosen"][family] = chosen
    return out


# ---------------------------------------------------------------- B, C and C0 at one setting

def extras_bc(model: Model, today: Today, name: str, setting: dict, tables: dict, parts=None):
    """(cover, blocked, extras where missing, extras of every passage, the narrower
    guard's two or None, what the layer counted) of one candidate at one setting."""
    cover, weights, holds = parts or cover_of(model, today.words, today.groups)
    blocked = blocked_of(model, today, set())
    near = None
    if name == "B":
        combo = tuple(setting[k] for k in B_KEYS)
        out = layer_b(model, today, holds, weights, blocked, tables, [combo])
        missing, every = out["x"][combo]
        near = out["near"].get(combo)
        counted = {"read": out["read"][combo], "ties": out["ties"][combo]}
    else:
        h = setting.get("h", 0)
        out = layer_c(model, today, holds, weights, blocked, (h,) if h else (), with_c=name == "C")
        missing, every = out["x"][h]
        counted = {"read": out["read"], "ties": out["ties"][h]}
    return cover, blocked, missing, every, near, counted


def shown_lists_bc(model: Model, today: Today, chosen: dict, tables: dict) -> dict[str, list[int]]:
    """Every list of B, C and C0 the judging run shows for one question."""
    ids = model.ids
    out: dict[str, list[int]] = {}
    for name in SECOND:
        setting = chosen[name]["setting"]
        cover, _blocked, x, x_all, near, _counted = extras_bc(model, today, name, setting, tables)

        def fence(c):
            inside = inside_of(cover, c)
            return inside, sorted(today.pos[at] for at in inside if at in today.pos)

        lam = setting["lambda"]
        deep = top_alone(x_all, ids, DEEP)
        out[name] = Fenced(today, ids, x, *fence(setting["c"]), k=DEEP).top(lam)
        out[f"{name}-unfenced"] = Fenced(today, ids, x, *fence(None), k=DEEP).top(lam)
        out[f"{name}-alone"] = deep
        out[f"{name}-apart"] = top_apart(today, ids, x, fence(APART_C)[0], lam)
        out[f"{name}-place"] = top_place(today, ids, deep, DEEP)
        if near is not None:
            out["B-near"] = Fenced(today, ids, near[0], *fence(setting["c"]), k=DEEP).top(lam)
    return out


def own_words_bc(model: Model, question: "Question", name: str, setting: dict, tables: dict) -> dict:
    """The counts of "its own words" and "never widened", as `own_words` for A and D."""
    today = model.today(question.text)
    cover, blocked, x, _x_all, _near, _counted = extras_bc(model, today, name, setting, tables)
    inside = inside_of(cover, setting["c"])
    extra = {at: setting["lambda"] * v for at, v in x.items()}
    full = joined_full(today.order, today.scores, model.ids, extra, inside)
    place = {at: n for n, at in enumerate(full)}
    lost = sum(1 for at in question.worth if at in inside and at in today.pos and place[at] > today.pos[at])
    incomplete = bool(question.kind in ("word", "phrase", "number", "filename")
                      and complete(model, today.order, question.ranges)
                      and not complete(model, full, question.ranges))
    return {"right_lost_a_place": lost, "gained_though_blocked": sum(1 for at, v in extra.items()
                                                                    if v > 0 and at in blocked),
            "lost_complete": incomplete}


def question_times_bc(model: Model, index: dict, question: "Question", chosen: dict, tables: dict) -> dict:
    def timed(run):
        model._group_cache.clear()
        model._files_of.clear()
        began = time.perf_counter()
        run()
        return time.perf_counter() - began

    def layer(name):
        setting = chosen[name]["setting"]
        today = model.today(question.text)
        cover, _b, x, _a, _near, _counted = extras_bc(model, today, name, setting, tables)
        inside = inside_of(cover, setting["c"])
        Fenced(today, model.ids, x, inside, sorted(today.pos[at] for at in inside if at in today.pos)).top(
            setting["lambda"])

    return {"today": timed(lambda: core.search(index, question.text, top_k=TOP)),
            "layer_off": timed(lambda: model.today(question.text)),
            **{name: timed(lambda name=name: layer(name)) for name in SECOND}}


def shown_record_bc(model: Model, question: "Question", chosen: dict, tables: dict) -> tuple[dict, bool]:
    today = model.today(question.text)
    deep = today.order[:DEEP]
    out = {"today": shown_of(deep, deep, question.worth, question.judged)}
    for name, listed in shown_lists_bc(model, today, chosen, tables).items():
        out[name] = shown_of(listed, deep, question.worth, question.judged, name.endswith("-apart"))
        out[name]["only_layer"] = not today.order and bool(listed)
        if name.endswith("-apart"):
            out[name]["pushed"] = sum(1 for at in today.order[APART_KEPT:TOP]
                                      if at in question.worth and at not in listed[:TOP])
    title_only = any(not model.count_of(w, today.groups) and model.held_in_title(w, today.groups)
                     for w in today.words)
    return out, bool(title_only)


def summary_bc(records: list[dict], chosen: dict) -> dict:
    """What the page counts and shows, by set and over the sets."""
    sets = sorted({r["set"] for r in records})
    out: dict = {"lists": {}, "questions": {}, "price_of_the_fence": {}, "ties": {}, "seconds": {}, "work": {}}
    for name in sets:
        held = [r for r in records if r["set"] == name]
        out["questions"][name] = {"asked": len(held), "answered": sum(1 for r in held if r["answered"]),
                                  "with_a_word_held_only_in_titles": sum(1 for r in held if r["title_only"])}
        out["seconds"][name] = {
            kind: {"middle": percentile([r["seconds_by"][kind] for r in held], 0.5),
                   "95_of_100": percentile([r["seconds_by"][kind] for r in held], 0.95)}
            for kind in records[0]["seconds_by"]}
    averaged = ("ndcg10", "recall5", "recall10", "recall100", "mrr10")
    counted = ("unjudged10", "found10", "found100", "up10", "up100", "pushed")
    alone = "unanswered_with_results_only_through_the_layer"
    for listed in sorted({k for r in records for k in r["shown"]}):
        by_set = {}
        for name in sets:
            held = [r for r in records if r["set"] == name and listed in r["shown"]]
            answered = [r for r in held if r["answered"]]
            row = {k: mean([r["shown"][listed].get(k) for r in answered]) for k in averaged}
            for k in counted:
                values = [r["shown"][listed].get(k) for r in answered]
                row[k] = None if all(v is None for v in values) else sum(v for v in values if v is not None)
            row["gain"] = mean([r["shown"][listed]["ndcg10"] - r["today"] for r in answered])
            row[alone] = sum(1 for r in held if not r["answered"] and r["shown"][listed].get("only_layer"))
            by_set[name] = row
        over = {k: mean([by_set[n][k] for n in sets]) for k in (*averaged, "gain")}
        for k in (*counted, alone):
            values = [by_set[n][k] for n in sets if by_set[n][k] is not None]
            over[k] = sum(values) if values else None
        out["lists"][listed] = {"by_set": by_set, "over_the_sets": over}
    for name in SECOND:
        out["price_of_the_fence"][name] = (out["lists"][f"{name}-unfenced"]["over_the_sets"]["gain"]
                                           - out["lists"][name]["over_the_sets"]["gain"])
        setting = chosen[name]["setting"]
        key = f"B|{b_name(setting)}" if name == "B" else f"C|{setting['h']}" if name == "C" else "C0"
        out["ties"][name] = {s: {"used": sum(r["ties"][key][0] for r in records if r["set"] == s),
                                 "on_two_files": sum(r["ties"][key][1] for r in records if r["set"] == s)}
                             for s in sets}
        out["work"][name] = work_bc(records, name, setting)
    return out


# ---------------------------------------------------------------- the second judging run

# The records of the first step's one judging run (S8-T36 ruling 31).
FIRST_RECORDS = "1d58ed49729a83508a575d4a23b41ebcd7d8c04d37673ec26fe2514dd8f8a438"
BYTES_MARK = 0.05
UNRULED = "not ruled: the two indexes give different answers"


def first_records(path: Path) -> dict:
    """{(set, question digest): today's figure and the rival's two}, from the first
    run's records, refused unless their digest is the one on record. Nothing else
    is taken from them."""
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != FIRST_RECORDS:
        raise Refused("The first run's records have another digest.")
    out = {}
    for r in json.loads(data)["records"]:
        rival = r["values"][f"RM3-{MARK_VARIANT}"]       # [the page's numbers, the chosen]; one where equal
        out[r["set"], r["q"]] = {"answered": r["answered"], "today": r["today"],
                                 "rm3": {PAGE_FORM_LABEL: rival[0], CHOSEN_LABEL: rival[-1]}}
    return out


def check_today(records: list[dict], first: dict) -> None:
    """Today's figure worked anew equals the first run's, question by question."""
    here = {(r["set"], r["q"]): (r["answered"], r["today"]) for r in records}
    if len(here) != len(records) or here != {key: (v["answered"], v["today"]) for key, v in first.items()}:
        raise Refused("Today's figures are not those of the first run; no mark is written.")


def bytes_of_tables(work: Path, tables: dict, setting: dict) -> dict:
    """B's table at one setting against each set's index: the reference's and, where
    one was built, the engine's."""
    out = {}
    for name, held in tables.items():
        size = table_bytes(held, setting)
        reference = (work / name / "index.json").stat().st_size
        engines = sorted((work / name).glob("engine-index-*"))
        engine = sum(f.stat().st_size for f in engines[0].iterdir() if f.is_file()) if engines else None
        out[name] = {"table_bytes": size, "reference_index_bytes": reference, "engine_index_bytes": engine,
                     "of_reference": size / reference, "of_engine": None if engine is None else size / engine}
    return out


def bytes_mark(shares: dict):
    reference = all(v["of_reference"] <= BYTES_MARK + EPS for v in shares.values())
    held = [v["of_engine"] for v in shares.values() if v["of_engine"] is not None]
    if held and all(v <= BYTES_MARK + EPS for v in held) != reference:
        return UNRULED
    return reference


def marks_bc(records: list[dict], first: dict, own: dict, shares: dict) -> dict:
    """The marks of B, C and C0 over the three sets. `records` hold each
    candidate's figure at its one setting; today's and the rival's come from
    `first`; `own` is {name: {half: counts}}; `shares` is `bytes_of_tables`."""
    answered = [r for r in records if r["answered"]]

    def differences(value_of):
        out: dict[str, list] = {}
        for r in answered:
            out.setdefault(r["set"], []).append(value_of(r) - first[r["set"], r["q"]]["today"])
        return out

    rivals = {label: interval(differences(lambda r, label=label: first[r["set"], r["q"]]["rm3"][label]))
              for label in (PAGE_FORM_LABEL, CHOSEN_LABEL)}
    out: dict = {"rm3": rivals, "candidates": {}, "the_rival_that_is_the_mark": MARK_VARIANT,
                 "harm_note": HARM_NOTE}
    for name in SECOND:
        result = interval(differences(lambda r: r["values"][name][0]))
        pairs = [(r["values"][name][0], first[r["set"], r["q"]]["today"]) for r in answered]
        rises = sum(1 for v, t in pairs if v - t > 0.05)
        falls = sum(1 for v, t in pairs if t - v > 0.05)
        lose_last = sum(1 for v, t in pairs if t > 0 and v == 0)
        key = "B" if name == "B" else "C"
        read = [0 if name == "C0" else r["read"][next(k for k in r["read"] if k.split("|")[0] == key)]
                for r in records]
        marks = {
            "gain": (result["mean"] >= 0.01 - EPS and result["low"] > EPS
                     and all(v >= -0.005 - EPS for v in result["by_set"].values())),
            "against_rival": all(result["mean"] > x["mean"] + EPS for x in rivals.values()),
            "own_words": all(h["right_lost_a_place"] == 0 and h["lost_complete"] == 0 for h in own[name].values()),
            "never_widened": all(h["gained_though_blocked"] == 0 for h in own[name].values()),
            "harm": falls <= rises / 2 and lose_last <= len(answered) / 100,
            "work": percentile(read, 0.95) <= 600,
            "bytes": bytes_mark(shares) if name == "B" else True,
        }
        out["candidates"][name] = {**result, "answered": len(answered), "rise": rises, "fall": falls,
                                   "lose_last_right": lose_last, "own": own[name], "marks": marks,
                                   "passages_read": spread(read), "rm3": rivals}
    c, c0 = out["candidates"]["C"], out["candidates"]["C0"]
    c["marks"]["against_c0"] = c["mean"] > c0["mean"] + EPS
    out["table_bytes"] = shares
    return out


def tables_file(folder: Path, set_name: str, width: int) -> Path:
    return folder / f"b-{set_name}-w{width}.json"


def load_tables(folder: Path, names) -> tuple[dict, dict]:
    """({set: {width: table}}, {file name: digest})."""
    tables, digests = {}, {}
    for name in names:
        tables[name] = {}
        for width in B_WIDTHS:
            path = tables_file(folder, name, width)
            data = path.read_bytes()
            value = json.loads(data)
            if value.get("set") != name or value.get("w") != width:
                raise Refused("A table file is not of its set and width.")
            tables[name][width] = value
            digests[path.name] = hashlib.sha256(data).hexdigest()
    return tables, digests


def settings_file_bc(path: Path) -> tuple[dict, str, dict]:
    """(the chosen settings, the file's digest, the tables' digests)."""
    data = path.read_bytes()
    value = json.loads(data)
    if value.get("half") != CHOOSING:
        raise Refused("The settings were not chosen on the choosing half.")
    if set(value.get("sets", {})) != set(SETS):
        raise Refused("The settings were not chosen on the three sets.")
    if not set(SECOND) <= set(value.get("chosen", {})):
        raise Refused("The file lacks a chosen setting.")
    return value["chosen"], hashlib.sha256(data).hexdigest(), value.get("tables", {})


def judge_grid_bc(chosen: dict) -> dict:
    return {name: {k: (v,) for k, v in chosen[name]["setting"].items()} for name in SECOND}


def _work_bc(task):
    kind, set_name, at = task
    model, question = _SHARED["models"][set_name], _SHARED["questions"][at]
    question.mark(_SHARED["rows"][set_name])
    tables = _SHARED["tables"][set_name]
    if kind == "choose":
        return evaluate_bc(model, question, _SHARED["grid"], tables)
    chosen = _SHARED["chosen"]
    if kind == "judge":
        seconds = question_times_bc(model, _SHARED["indexes"][set_name], question, chosen, tables)
        record = evaluate_bc(model, question, _SHARED["grid"], tables)
        record["shown"], record["title_only"] = shown_record_bc(model, question, chosen, tables)
        record["half"], record["seconds_by"] = half_of(set_name, question.q), seconds
        return record
    return {"set": set_name, "half": half_of(set_name, question.q),
            "own": {name: own_words_bc(model, question, name, chosen[name]["setting"], tables) for name in SECOND}}


def map_bc(kind: str, questions: list, processes: int) -> list:
    tasks = [(kind, q.set, n) for n, q in enumerate(questions)]
    _SHARED["questions"] = questions
    if processes <= 1:
        return [_work_bc(t) for t in tasks]
    with multiprocessing.get_context("fork").Pool(processes) as pool:
        return pool.map(_work_bc, tasks, chunksize=1)


def disagreements_bc(record: dict, grid: dict) -> int:
    """Shown lists that give another nDCG@10 than the scoring of the settings did."""
    if not record["answered"]:
        return 0
    settings = settings_bc(grid)
    return sum(1 for family in settings if family in record["shown"]
               and settings[family] and record["shown"][family]["ndcg10"] != record["values"][family][0])


def beside(out: Path, what: str) -> Path:
    return out.with_name(f"{out.name}.{what}.json")


def judge_run_bc(chosen: dict, first: dict, judging: list, both: list, processes: int, out: Path,
                 shares: dict) -> dict:
    """The one ranking of the judging halves for B, C and C0. The records are
    written first, the marks next, and only then anything that is shown alone."""
    grid = judge_grid_bc(chosen)
    _SHARED.update(grid=grid, chosen=chosen)
    records = map_bc("judge", judging, processes)
    write_new(beside(out, "records"), {"records": records})
    check_today(records, first)
    own_records = map_bc("own", both, processes)
    own = {name: {} for name in SECOND}
    for one in own_records:
        for name in own:
            own[name].setdefault(one["half"], Counter()).update({k: int(v) for k, v in one["own"][name].items()})
    own = {name: {half: {k: total[k] for k in ("right_lost_a_place", "gained_though_blocked", "lost_complete")}
                  for half, total in by_half.items()} for name, by_half in own.items()}
    value = marks_bc(records, first, own, shares)
    write_new(beside(out, "marks"), value)

    value["own_words_by_half"] = own
    value["shown"] = summary_bc(records, chosen)
    value["lists_that_disagree_with_the_scoring"] = sum(disagreements_bc(r, grid) for r in records)
    value["records"] = records
    _SHARED.update(grid=GRID_BC)
    full = map_bc("choose", judging, processes)          # every setting: for the halves changed over
    write_new(beside(out, "every-setting"), {"every_setting_on_the_judging_halves": full, "own_words": own_records})
    swapped = merge_bc(full, GRID_BC)["chosen"]
    other_grid = judge_grid_bc(swapped)
    _SHARED.update(grid=other_grid)
    other = map_bc("choose", [q for q in both if half_of(q.set, q.q) == CHOOSING], processes)
    on_others = {}
    for family in SECOND:
        by = family_means(other, family, 0)
        on_others[family] = {"gain": gain(by), "by_set": by}
    value["halves_changed_over"] = {
        "note": "Shown and never judged: chosen on the judging halves, run on the choosing halves.",
        "settings": {family: swapped[family]["setting"] for family in swapped},
        "on_the_halves_that_chose": {family: {"gain": c["gain"], "by_set": c["by_set"]}
                                     for family, c in swapped.items()},
        "on_the_other_halves": on_others, "questions_run": len(other)}
    return value


def peak_rss() -> int:
    """The process's greatest resident memory in bytes (its own, or a child's)."""
    scale = 1 if sys.platform == "darwin" else 1024
    return scale * max(resource.getrusage(who).ru_maxrss for who in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN))


def run_bc(args) -> None:
    """The commands `learn`, `choose-bc`, `merge-bc` and `judge-bc`."""
    began = time.time()
    if args.command == "merge-bc":
        check_places([args.out.resolve()], [])
        files = sorted(args.parts.glob("choose-bc-*.json"))
        if not files:
            raise Refused("No part is there.")
        parts = [json.loads(f.read_text(encoding="utf-8")) for f in files]
        head = {k: parts[0][k] for k in ("of", "totals", "half", "tables")}
        if (sorted(p["part"] for p in parts) != list(range(1, head["of"] + 1))
                or any({k: p[k] for k in head} != head for p in parts)):
            raise Refused("The parts are not one whole run.")
        records = [r for p in parts for r in p["records"]]
        if (dict(Counter(r["set"] for r in records)) != head["totals"]
                or len({(r["set"], r["q"]) for r in records}) != len(records)):
            raise Refused("The parts do not hold every question once.")
        out = {**merge_bc(records, GRID_BC), "half": head["half"], "tables": head["tables"]}
        print(f"sha256 {write_new(args.out, out)}")
        print(json.dumps(out["sets"], sort_keys=True))
        for family, chosen in out["chosen"].items():
            print(family, json.dumps(chosen, sort_keys=True))
        return
    work, out = args.work.resolve(), args.out.resolve()
    folders = [p.resolve() for p in (getattr(args, "commerce", None), getattr(args, "tamil", None)) if p is not None]
    check_places([work, out], folders)
    if args.command == "learn":
        if out.exists():
            raise Refused("--out exists already.")
        _index, model = load_model(work, args.one)
        loaded = time.time() - began
        value = {"set": args.one, **learn_b(model, args.w, args.processes)}
        print(json.dumps({k: v for k, v in value.items() if k != "tables"}, sort_keys=True))
        print(json.dumps({weight: {"words_with_a_neighbour": {str(f): sum(1 for w in t if taken(t, w, 1, f))
                                                              for f in (0.4, 0.6)},
                                   "neighbours_stored": sum(len(v) for v in t.values())}
                          for weight, t in value["tables"].items()}, sort_keys=True))
        print(f"sha256 {write_new(out, value)}")
        print(f"load {loaded:.0f} s, all {time.time() - began:.0f} s, peak resident {peak_rss()} bytes")
        return
    names = list(SETS)
    half = getattr(args, "half", JUDGING if args.command == "judge-bc" else CHOOSING)
    require_half(half, args.judging_run)
    if args.command == "judge-bc":
        chosen, digest, learned = settings_file_bc(args.chosen)
        first = first_records(args.first)
        for what in ("records", "marks", "every-setting"):
            check_places([beside(out, what)], folders)
            if beside(out, what).exists():
                raise Refused("A file of the run exists already.")
        out_file = out
    else:
        out_file = out / f"choose-bc-{args.part}-of-{args.of}.json"
    if out_file.exists():
        raise Refused("The result file exists already.")
    tables, digests = load_tables(args.tables, names)
    if args.command == "judge-bc" and learned != digests:
        raise Refused("The tables are not those the settings were chosen with.")
    models, questions = loaded_sets(args, names)
    every = [q for name in names for q in questions[name] if half_of(name, q.q) == half]
    totals = dict(Counter(q.set for q in every))
    _SHARED.update(models={n: models[n][1] for n in names}, indexes={n: models[n][0] for n in names},
                   rows={n: judge_rows(models[n][1]) for n in names}, tables=tables, grid=GRID_BC)
    for name in names:                  # before the fork, so that all share them
        ordered_of(models[name][1])
        by_beginning(models[name][1])
    print(f"loaded {time.time() - began:.0f} s", flush=True)
    if args.command == "judge-bc":
        both = [q for name in names for q in questions[name]]
        shares = bytes_of_tables(work, tables, chosen["B"]["setting"])
        value = judge_run_bc(chosen, first, every, both, args.processes, out_file, shares)
        value.update(settings_file_sha256=digest, settings_half=CHOOSING, tables=digests,
                     first_records_sha256=FIRST_RECORDS)
        print(json.dumps({k: v for k, v in value.items() if k != "records"}, sort_keys=True))
    else:
        records = map_bc("choose", part_of(every, args.part, args.of), args.processes)
        value = {"part": args.part, "of": args.of, "totals": totals, "half": half, "tables": digests,
                 "records": records, "seconds": time.time() - began}
    print(f"sha256 {write_new(out_file, value)}")
    print(f"{time.time() - began:.0f} s")


# ================================================================ the bar (S8-T40)
#
# Two small models from outside, run by their makers' package in
# `small_layer_bar.py`; this reads what that writes. No line above scores
# otherwise for it.

BARS = ("english", "multilingual")
BAR_SETS = {"english": ("text", "commerce"), "multilingual": SETS}   # what a bar's figure is over
OUTSIDE = "outside the language this model was made for; shown, in no figure of the bar"
GRID_BAR = {"lambda": (0.3, 0.5, 0.7), "c": (1.0, 0.75, 0.5)}
BAR_FORMS = ("alone", "place", "fenced")            # the three forms; two more are shown
BEHIND = ("behind the fence a question's word that no visible passage holds gets no extra, "
          "though a model from outside could know it")


def bar_rows() -> list[dict]:
    return [{"lambda": lam, "c": c} for lam in GRID_BAR["lambda"] for c in GRID_BAR["c"]]


# -- the two controls (S8-T40 ruling 20): neither decides anything

# Lucene's 33 English words, and the list the first test of this task was made with,
# fixed before its effect was seen and seen since on the choosing half only.
L33 = frozenset("""a an and are as at be but by for if in into is it no not of on or such that the their then there
these they this to was will with""".split())
L80 = frozenset("""a an and are as at be been but by can could did do does for from had has have how i if in into is it
its me my no not of on or our should so than that the their them then there these they this those to us was we were what
when where which who whom whose why will with would you your any all am about after before many much get got find show
tell""".split())
WORD_LISTS = {"L33": L33, "L80": L80}
L80_NOTE = "L80 is the list the choosing half favours: its effect was seen there before the run"
WITHOUT_NOTE = ("a bar without its neighbours (every word piece standing for itself alone) is no model of its "
                "makers")
ALONE_NOTE = "alone ranks the passages with a score above 0"
MIXED = "the sets differ in sign: this mean is a finding about none of them"


def today_without(model: Model, text: str, words: frozenset) -> "Today":
    """Today's ranking of the question with the words of a list taken out, as the
    program reads words; the question as typed where no word would remain."""
    kept = [w for w in core.tokenize(text) if w not in words]
    return model.today(" ".join(kept) if kept else text)


def alone_value(model: Model, scored: "Scored", question: "Question") -> float:
    row = scored.row(*scored.item(question.q)["question"])
    return ndcg(top_alone(row, model.ids, DEEP), question.worth)


def control_values(model: Model, today: Today, question: "Question", set_name: str) -> dict:
    """What the controls need of one question: today's recall, each control's
    nDCG@10 and each bar's alone."""
    worth = question.worth
    out: dict = {"today_recall100": None, "controls": {}, "alone": {}}
    if not worth:
        return out
    out["today_recall100"] = sum(1 for at in set(today.order[:DEEP]) if at in worth) / len(worth)
    for name, words in WORD_LISTS.items():
        out["controls"][f"today_without_{name}"] = ndcg(today_without(model, question.text, words).order, worth)
    for bar in BARS:
        out["alone"][bar] = alone_value(model, _SHARED["scored"][bar][set_name], question)
        out["controls"][f"{bar}_without_neighbours"] = alone_value(model, _SHARED["without"][bar][set_name],
                                                                   question)
    return out


def mixed_signs(values) -> bool:
    values = list(values)
    return any(v > 0 for v in values) and any(v < 0 for v in values)


def summary_controls(records: list[dict]) -> dict:
    """Each control against today, and each bar alone less each control: by set and
    over the bar's sets, with the program's interval."""
    answered = [r for r in records if r["answered"]]
    sets = sorted({r["set"] for r in records})

    def compared(value_of, base_of, bars) -> dict:
        differences = {n: [value_of(r) - base_of(r) for r in answered if r["set"] == n] for n in sets}
        by_set = {}
        for name in sets:
            held = interval({name: differences[name]})
            by_set[name] = {"difference": held["mean"], "low": held["low"], "high": held["high"],
                            "value": mean([value_of(r) for r in answered if r["set"] == name]),
                            "against": mean([base_of(r) for r in answered if r["set"] == name])}
        over = {}
        for bar in bars:
            held = interval({n: differences[n] for n in BAR_SETS[bar]})
            over[bar] = {"difference": held["mean"], "low": held["low"], "high": held["high"],
                         "figure_is_over": list(BAR_SETS[bar]),
                         "sets_differ_in_sign": mixed_signs(held["by_set"].values())}
            if over[bar]["sets_differ_in_sign"]:
                over[bar]["note"] = MIXED
        outside = {bar: [n for n in sets if n not in BAR_SETS[bar]] for bar in bars}
        return {"by_set": by_set, "over": over,
                "outside": {bar: {"sets": held, "are": OUTSIDE} for bar, held in outside.items() if held}}

    lists: dict = {}
    for name in WORD_LISTS:
        key = f"today_without_{name}"
        lists[key] = compared(lambda r, key=key: r["controls"][key], lambda r: r["today"], BARS)
    for bar in BARS:
        own = f"{bar}_without_neighbours"
        lists[own] = compared(lambda r, own=own: r["controls"][own], lambda r: r["today"], (bar,))
        for name in ("L80", "L33"):
            key = f"today_without_{name}"
            lists[f"{bar}_alone_less_{key}"] = compared(lambda r, bar=bar: r["alone"][bar],
                                                        lambda r, key=key: r["controls"][key], (bar,))
        lists[f"{bar}_alone_less_itself_without_neighbours"] = compared(
            lambda r, bar=bar: r["alone"][bar], lambda r, own=own: r["controls"][own], (bar,))
    return {"lists": lists, "decides": "nothing", "L80": L80_NOTE, "without_neighbours": WITHOUT_NOTE,
            "alone": ALONE_NOTE}


class Scored:
    """One set as `small_layer_bar.py encode` wrote it for one model."""

    def __init__(self, folder: Path, bar: str, set_name: str, model: Model, without_neighbours: bool = False):
        data = (folder / f"{set_name}.json").read_bytes()
        head = json.loads(data)
        if head["model"] != bar or head["set"] != set_name:
            raise Refused("A file of the encoding is of another model or set.")
        if bool(head.get("without_neighbours")) != without_neighbours:
            raise Refused("An encoding with the model's neighbours and one without them stand in each other's place.")
        if head["passages"] != model.n or head["ids_sha256"] != sha("\n".join(model.ids)):
            raise Refused("The encoding was made on other passages than these.")
        if head["byteorder"] != sys.byteorder:
            raise Refused("The encoding was written in another byte order.")
        self.head, self.digest = head, hashlib.sha256(data).hexdigest()
        self.path = folder / f"{set_name}.rows"
        held = hashlib.sha256()
        with self.path.open("rb") as handle:
            for block in iter(lambda: handle.read(1 << 20), b""):
                held.update(block)
        if held.hexdigest() != head["rows_sha256"]:
            raise Refused("The rows of the encoding have another digest than its head says.")

    def item(self, q: str) -> dict:
        if q not in self.head["items"]:
            raise Refused("A question asked here was not encoded.")
        return self.head["items"][q]

    def row(self, offset: int, count: int) -> dict[int, float]:
        places, values = array("I"), array("f")
        with self.path.open("rb") as handle:      # opened anew: the processes fork
            handle.seek(offset)
            places.fromfile(handle, count)
            values.fromfile(handle, count)
        return dict(zip(places, values))


def bar_extras(model: Model, today: Today, scored: Scored, item: dict):
    """(cover, x where a word is missing, x of every passage) for one question:
    a word's value on a passage is the model's score of the word over the most the
    word could score, so between 0 and 1; the words widened and the passages never
    widened are the program's."""
    cover, weights, holds = cover_of(model, today.words, today.groups)
    if len(item["words"]) != len(today.words):
        raise Refused("The encoding lists other words for a question.")
    blocked = blocked_of(model, today, set())
    x: dict[int, float] = {}
    every: dict[int, float] = {}
    for word in widened(model, today, holds, weights, set()):
        offset, count, most = item["words"][today.words.index(word)]
        if most <= 0.0:
            continue                                    # the model has no piece of it
        values = {at: v / most for at, v in scored.row(offset, count).items() if v > 0.0}
        add_extras(model, x, every, values, weights[word], holds[word], blocked)
    return cover, x, every


def bar_lists(model: Model, today: Today, scored: Scored, q: str, settings: list[dict]) -> dict:
    """The first ten of every list of one question: alone, joined by place, and at
    each setting joined behind the fence, unfenced and set apart."""
    item = scored.item(q)
    alone = top_alone(scored.row(*item["question"]), model.ids, DEEP)
    cover, x, _every = bar_extras(model, today, scored, item)
    out = {"alone": alone[:TOP], "place": top_place(today, model.ids, alone)}
    fences: dict = {}
    for row in settings:
        lam, c = row["lambda"], row["c"]
        for level in (c, None, APART_C):
            if level not in fences:
                inside = inside_of(cover, level)
                fences[level] = (inside, sorted(today.pos[at] for at in inside if at in today.pos))
        out["fenced", lam, c] = Fenced(today, model.ids, x, *fences[c]).top(lam)
        out["unfenced", lam] = Fenced(today, model.ids, x, *fences[None]).top(lam)
        out["apart", lam] = top_apart(today, model.ids, x, fences[APART_C][0], lam)
    return out


def bar_word_not_held(model: Model, questions: list) -> dict:
    """Questions with an answer that have a word no visible passage holds (ruling 17),
    and those among them with such a word outside L80 (ruling 22)."""
    count = outside = 0
    for question in questions:
        words = sorted(set(core.tokenize(question.text)))
        groups = model.groups(core.tokenize(question.text)) if words else {}
        unheld = [word for word in words if model.count_of(word, groups) < 1]
        count += bool(unheld)
        outside += any(word not in L80 for word in unheld)
    return {"with_a_word_no_passage_holds": count, "with_such_a_word_outside_L80": outside}


def bar_counts(models: dict, questions: dict) -> dict:
    out: dict = {}
    for name in sorted(questions):
        rows = judge_rows(models[name][1])
        for question in questions[name]:
            question.mark(rows)
        for half in (CHOOSING, JUDGING):
            held = [q for q in questions[name] if q.worth and half_of(name, q.q) == half]
            out.setdefault(name, {})[half] = {"answered": len(held), **bar_word_not_held(models[name][1], held)}
    return out


def _work_bar(task):
    kind, set_name, at = task
    model, question = _SHARED["models"][set_name], _SHARED["questions"][at]
    question.mark(_SHARED["rows"][set_name])
    if kind == "own":
        return own_words_bar(model, question)
    began = time.time()
    today = model.today(question.text)
    worth = question.worth
    record = {"set": question.set, "q": question.q, "half": half_of(set_name, question.q), "answered": bool(worth),
              "today": ndcg(today.order, worth) if worth else None,
              "today_unjudged": unjudged(today.order, question.judged), "bars": {}}
    if kind != "choose":
        record.update(control_values(model, today, question, set_name))
    for bar in BARS if kind != "controls" else ():
        scored = _SHARED["scored"][bar][set_name]
        if kind == "choose":
            made = bar_lists(model, today, scored, question.q, bar_rows())
            record["bars"][bar] = {
                "|".join(map(str, key)) if isinstance(key, tuple) else key:
                    [ndcg(listed, worth) if worth else None, unjudged(listed, question.judged)]
                for key, listed in made.items()}
        else:
            record["bars"][bar] = bar_shown(model, today, scored, question, _SHARED["chosen"][bar])
    record["seconds"] = time.time() - began
    return record


def map_bar(kind: str, questions: list, processes: int) -> list:
    tasks = [(kind, q.set, n) for n, q in enumerate(questions)]
    _SHARED["questions"] = questions
    if processes <= 1:
        return [_work_bar(t) for t in tasks]
    with multiprocessing.get_context("fork").Pool(processes) as pool:
        return pool.map(_work_bar, tasks, chunksize=1)


def bar_by_set(records: list[dict], bar: str, key: str) -> dict[str, float]:
    """By set, the mean difference to today of one list over the answered questions."""
    out: dict[str, list] = {}
    for r in records:
        if r["answered"]:
            out.setdefault(r["set"], []).append(r["bars"][bar][key][0] - r["today"])
    return {name: math.fsum(values) / len(values) for name, values in sorted(out.items())}


def bar_figure(records: list[dict], bar: str, key: str) -> dict:
    by = bar_by_set(records, bar, key)
    answered = [r for r in records if r["answered"] and r["set"] in BAR_SETS[bar]]
    out = {"gain": gain({n: v for n, v in by.items() if n in BAR_SETS[bar]}), "by_set": by,
           "rise_over_0.05": sum(1 for r in answered if r["bars"][bar][key][0] - r["today"] > 0.05),
           "fall_over_0.05": sum(1 for r in answered if r["today"] - r["bars"][bar][key][0] > 0.05),
           "unjudged_first_ten": sum(r["bars"][bar][key][1] for r in answered),
           "unjudged_first_ten_today": sum(r["today_unjudged"] for r in answered)}
    for name in sorted(set(by) - set(BAR_SETS[bar])):
        out[f"{name}_is"] = OUTSIDE
    return out


def merge_bar(records: list[dict]) -> dict:
    """The choosing: for each bar the fenced setting of the greatest gain (tie:
    smaller lambda, then smaller c), and every list's figure."""
    out: dict = {"sets": {}, "chosen": {}, "bars": {}, "every": {}}
    for name in sorted({r["set"] for r in records}):
        answered = [r for r in records if r["set"] == name and r["answered"]]
        out["sets"][name] = {"questions": sum(1 for r in records if r["set"] == name), "answered": len(answered),
                             "today_ndcg10": math.fsum(r["today"] for r in answered) / len(answered)}
    rows = bar_rows()
    for bar in BARS:
        every = [{"setting": row, **bar_figure(records, bar, f"fenced|{row['lambda']}|{row['c']}")} for row in rows]
        best = pick(rows, [e["gain"] for e in every])
        lam = rows[best]["lambda"]
        unfenced = [{"setting": {"lambda": v}, **bar_figure(records, bar, f"unfenced|{v}")}
                    for v in GRID_BAR["lambda"]]
        out["chosen"][bar] = rows[best]
        out["every"][bar] = {"fenced": every, "unfenced": unfenced,
                             "apart": [{"setting": {"lambda": v}, **bar_figure(records, bar, f"apart|{v}")}
                                       for v in GRID_BAR["lambda"]]}
        out["bars"][bar] = {
            "figure_is_over": list(BAR_SETS[bar]), "alone": bar_figure(records, bar, "alone"),
            "place": bar_figure(records, bar, "place"), "fenced": {**every[best], "limit": BEHIND},
            "unfenced_same_lambda": bar_figure(records, bar, f"unfenced|{lam}"),
            "unfenced_best": unfenced[pick([u["setting"] for u in unfenced], [u["gain"] for u in unfenced])],
            "apart_same_lambda": bar_figure(records, bar, f"apart|{lam}")}
    return out


# -- the judging run

def bar_shown(model: Model, today: Today, scored: Scored, question: "Question", setting: dict) -> dict:
    """Every list of one question at the chosen setting to 100 deep, each with what
    is counted of it, and the time the program takes to make it."""
    lam, c = setting["lambda"], setting["c"]
    item = scored.item(question.q)
    worth, judged = question.worth, question.judged
    began = time.perf_counter()
    alone = top_alone(scored.row(*item["question"]), model.ids, DEEP)
    spent = {"alone": time.perf_counter() - began}
    began = time.perf_counter()
    place = top_place(today, model.ids, alone, DEEP)
    spent["place"] = spent["alone"] + time.perf_counter() - began
    began = time.perf_counter()
    cover, x, _every = bar_extras(model, today, scored, item)
    inside = inside_of(cover, c)
    quick = Fenced(today, model.ids, x, inside, sorted(today.pos[at] for at in inside if at in today.pos)).top(lam)
    spent["fenced"] = time.perf_counter() - began      # as the choosing makes it: the first ten alone
    extra = {at: lam * v for at, v in x.items()}

    def joined(level):
        return joined_full(today.order, today.scores, model.ids, extra, inside_of(cover, level))[:DEEP]

    fenced = joined(c)
    lists = {"alone": alone, "place": place, "fenced": fenced, "unfenced": joined(None),
             "apart": top_apart(today, model.ids, x, inside_of(cover, APART_C), lam)}
    out = {name:{**shown_of(listed, today.order[:DEEP], worth, judged, name == "apart"),
                  "value": ndcg(listed, worth) if worth else None} for name, listed in lists.items()}
    out["disagrees"] = int(quick != fenced[:TOP])
    out["seconds"] = {"program": spent, "model_alone": item["seconds_alone"], "model_words": item["seconds_words"]}
    return out


def own_words_bar(model: Model, question: "Question") -> dict:
    """The counts of "its own words" and "never widened" for each bar's fenced form."""
    today = model.today(question.text)
    out = {"set": question.set, "half": half_of(question.set, question.q), "own": {}}
    for bar in BARS:
        setting = _SHARED["chosen"][bar]
        scored = _SHARED["scored"][bar][question.set]
        cover, x, _every = bar_extras(model, today, scored, scored.item(question.q))
        blocked = blocked_of(model, today, set())
        inside = inside_of(cover, setting["c"])
        extra = {at: setting["lambda"] * v for at, v in x.items()}
        full = joined_full(today.order, today.scores, model.ids, extra, inside)
        place = {at: n for n, at in enumerate(full)}
        incomplete = bool(question.kind in ("word", "phrase", "number", "filename")
                          and complete(model, today.order, question.ranges)
                          and not complete(model, full, question.ranges))
        out["own"][bar] = {
            "right_lost_a_place": sum(1 for at in question.worth
                                      if at in inside and at in today.pos and place[at] > today.pos[at]),
            "gained_though_blocked": sum(1 for at, v in extra.items() if v > 0 and at in blocked),
            "lost_complete": int(incomplete)}
    return out


def marks_bar(records: list[dict], first: dict, own: dict) -> dict:
    """The marks of each bar's fenced form as a candidate would have them: over the
    bar's own sets, the own-words and never-widened counts over both halves of all
    it was run on. Work and bytes are shown elsewhere and not judged."""
    out: dict = {}
    for bar in BARS:
        answered = [r for r in records if r["answered"] and r["set"] in BAR_SETS[bar]]

        def differences(value_of):
            held: dict[str, list] = {}
            for r in answered:
                held.setdefault(r["set"], []).append(value_of(r) - first[r["set"], r["q"]]["today"])
            return held

        rivals = {label: interval(differences(lambda r, label=label: first[r["set"], r["q"]]["rm3"][label]))
                  for label in (PAGE_FORM_LABEL, CHOSEN_LABEL)}
        result = interval(differences(lambda r: r["bars"][bar]["fenced"]["value"]))
        pairs = [(r["bars"][bar]["fenced"]["value"], first[r["set"], r["q"]]["today"]) for r in answered]
        rises = sum(1 for v, t in pairs if v - t > 0.05)
        falls = sum(1 for v, t in pairs if t - v > 0.05)
        lose_last = sum(1 for v, t in pairs if t > 0 and v == 0)
        marks = {
            "gain": (result["mean"] >= 0.01 - EPS and result["low"] > EPS
                     and all(v >= -0.005 - EPS for v in result["by_set"].values())),
            "against_rival": all(result["mean"] > x["mean"] + EPS for x in rivals.values()),
            "own_words": all(h["right_lost_a_place"] == 0 and h["lost_complete"] == 0 for h in own[bar].values()),
            "never_widened": all(h["gained_though_blocked"] == 0 for h in own[bar].values()),
            "harm": falls <= rises / 2 and lose_last <= len(answered) / 100,
        }
        out[bar] = {**result, "figure_is_over": list(BAR_SETS[bar]), "answered": len(answered), "rise": rises,
                    "fall": falls, "lose_last_right": lose_last, "own": own[bar], "marks": marks, "rm3": rivals,
                    "sets_differ_in_sign": mixed_signs(result["by_set"].values())}
        if out[bar]["sets_differ_in_sign"]:
            out[bar]["note"] = MIXED
    return out


def summary_bar(records: list[dict]) -> dict:
    """For each bar and list: the gain with each set's own and its interval, and
    what is counted of the list, by set and over the bar's sets."""
    out: dict = {}
    sets = sorted({r["set"] for r in records})
    counted = ("unjudged10", "found10", "rise_over_0.05", "fall_over_0.05")
    for bar in BARS:
        out[bar] = {}
        for listed in ("alone", "place", "fenced", "unfenced", "apart"):
            by_set, differences = {}, {}
            for name in sets:
                held = [r for r in records if r["set"] == name and r["answered"]]
                shown = [r["bars"][bar][listed] for r in held]
                differences[name] = [s["value"] - r["today"] for s, r in zip(shown, held)]
                by_set[name] = {
                    "gain": mean(differences[name]), "interval": interval({name: differences[name]}),
                    "recall100": mean([s.get("recall100") for s in shown]),
                    "recall100_today": mean([r["today_recall100"] for r in held]),
                    "unjudged10":sum(s["unjudged10"] for s in shown),
                    "unjudged10_today": sum(r["today_unjudged"] for r in held),
                    "found10": sum(s["found10"] for s in shown),
                    "rise_over_0.05": sum(1 for d in differences[name] if d > 0.05),
                    "fall_over_0.05": sum(1 for d in differences[name] if d < -0.05)}
                if name not in BAR_SETS[bar]:
                    by_set[name]["is"] = OUTSIDE
            own = [by_set[n] for n in sets if n in BAR_SETS[bar]]
            over = {k: sum(v[k] for v in own) for k in (*counted, "unjudged10_today")}
            recalls = [v["recall100"] for v in own]
            over["recall100"] = None if any(v is None for v in recalls) else mean(recalls)
            over["recall100_today"] = mean([v["recall100_today"] for v in own])
            over.update(interval({n: differences[n] for n in sets if n in BAR_SETS[bar]}))
            over["sets_differ_in_sign"] = mixed_signs(over["by_set"].values())
            if over["sets_differ_in_sign"]:
                over["note"] = MIXED
            out[bar][listed] = {"by_set": by_set, "over_the_bar": over}
        out[bar]["fenced"]["limit"] = BEHIND
        out[bar]["alone"]["limit"] = ALONE_NOTE
    return out


def cost_bar(work: Path, scored: dict, records: list[dict]) -> dict:
    """The passages' entries against each set's index, the time to encode a set and
    the time added to a question."""
    out: dict = {"note": "Marks of work and bytes were written for layers taught by files: shown, not judged."}
    for bar in BARS:
        out[bar] = {}
        for name, held in scored[bar].items():
            reference = (work / name / "index.json").stat().st_size
            engines = sorted((work / name).glob("engine-index-*"))
            engine = sum(f.stat().st_size for f in engines[0].iterdir() if f.is_file()) if engines else None
            head = held.head
            here = [r["bars"][bar]["seconds"] for r in records if r["set"] == name]
            added = {}
            for form in BAR_FORMS:
                model_key = "model_words" if form == "fenced" else "model_alone"
                values = [s[model_key] + s["program"][form] for s in here]
                added[form] = {"middle": percentile(values, 0.5), "95_of_100": percentile(values, 0.95)}
            out[bar][name] = {
                "entries": head["entries"], "entry_bytes": head["entry_bytes"], "reference_index_bytes": reference,
                "engine_index_bytes": engine, "of_reference": head["entry_bytes"] / reference,
                "of_engine": None if engine is None else head["entry_bytes"] / engine,
                "encode_seconds": head["encode_seconds"], "seconds_added_to_a_question": added}
    return out


def settings_file_bar(path: Path) -> tuple[dict, str, dict]:
    """(the chosen settings, the file's digest, what the passages were encoded with)."""
    data = path.read_bytes()
    value = json.loads(data)
    if value.get("half") != CHOOSING:
        raise Refused("The settings were not chosen on the choosing half.")
    if set(value.get("sets", {})) != set(SETS):
        raise Refused("The settings were not chosen on the three sets.")
    if set(value.get("chosen", {})) != set(BARS):
        raise Refused("The file lacks a chosen setting.")
    return value["chosen"], hashlib.sha256(data).hexdigest(), value["encoded"]


def encoded_with(scored: dict) -> dict:
    """What has to be equal in the choosing and the judging run's encodings."""
    return {bar: {name: {"identity": held.head["identity"], "entries_sha256": held.head["entries_sha256"]}
                  for name, held in by.items()} for bar, by in scored.items()}


def judge_run_bar(chosen: dict, first: dict, judging: list, both: list, processes: int, out: Path) -> dict:
    """The one ranking of the judging halves for both bars. The records are written
    first, the marks next, and only then anything that is shown alone."""
    _SHARED.update(chosen=chosen)
    records = map_bar("judge", judging, processes)
    write_new(beside(out, "records"), {"records": records})
    check_today(records, first)
    own = {bar: {} for bar in BARS}
    for one in map_bar("own", both, processes):
        for bar in BARS:
            if one["set"] in BAR_SETS[bar]:               # the bar's own sets, as every figure of it
                own[bar].setdefault(one["half"], Counter()).update(one["own"][bar])
    own = {bar: {half: {k: total[k] for k in ("right_lost_a_place", "gained_though_blocked", "lost_complete")}
                 for half, total in by_half.items()} for bar, by_half in own.items()}
    marks = marks_bar(records, first, own)
    write_new(beside(out, "marks"), marks)
    return {"marks": marks, "shown": summary_bar(records), "controls": summary_controls(records), "records": records,
            "lists_that_disagree_with_the_scoring": sum(r["bars"][bar]["disagrees"]
                                                        for r in records for bar in BARS)}


def check_holds(scored: dict, wanted: list) -> None:
    """Refuse, before any list, an encoding that lacks a question it will be asked."""
    for by_set in scored.values():
        for question in wanted:
            if question.q not in by_set[question.set].head["items"]:
                raise Refused("An encoding does not hold every question asked: a question was not encoded.")


def run_bar(args) -> None:
    """The commands `choose-bar`, `controls-bar` (the choosing halves alone) and
    `judge-bar`."""
    began = time.time()
    work, out = args.work.resolve(), args.out.resolve()
    folders = [p.resolve() for p in (args.commerce, args.tamil) if p is not None]
    check_places([work, out], folders)
    half = CHOOSING if args.command == "controls-bar" else getattr(args, "half", JUDGING)
    require_half(half, getattr(args, "judging_run", False))
    if args.command == "judge-bar":
        chosen, digest, learned = settings_file_bar(args.chosen)
        first = first_records(args.first)
        for what in ("records", "marks"):
            check_places([beside(out, what)], folders)
            if beside(out, what).exists():
                raise Refused("A file of the run exists already.")
    if out.exists():
        raise Refused("The result file exists already.")
    names = list(SETS)
    models, questions = loaded_sets(args, names)
    scored = {bar: {name: Scored(getattr(args, bar), bar, name, models[name][1]) for name in names}
              for bar in BARS}
    for bar in BARS:
        if any(held.head["identity"] != scored[bar][names[0]].head["identity"] for held in scored[bar].values()):
            raise Refused("The sets of one bar were not encoded with one model.")
    if args.command == "judge-bar" and learned != encoded_with(scored):
        raise Refused("The passages were not encoded as for the choosing.")
    every = [q for name in names for q in questions[name] if half_of(name, q.q) == half]
    without: dict = {}
    if args.command != "choose-bar":
        without = {bar: {name: Scored(getattr(args, f"{bar}_without_neighbours"), bar, name, models[name][1], True)
                         for name in names} for bar in BARS}
        for bar in BARS:
            if any(held.head["identity"] != scored[bar][names[0]].head["identity"] for held in without[bar].values()):
                raise Refused("A bar without its neighbours was not made from the bar's own files.")
    both = [q for name in names for q in questions[name]]
    check_holds(scored, both if args.command == "judge-bar" else every)    # own words need both halves
    check_holds(without, every)
    counts = bar_counts(models, questions)
    print(json.dumps({"questions_with_a_word_no_passage_holds": counts}, sort_keys=True), flush=True)
    _SHARED.update(models={n: models[n][1] for n in names}, rows={n: judge_rows(models[n][1]) for n in names},
                   scored=scored, without=without)
    if args.command == "judge-bar":
        value = judge_run_bar(chosen, first, every, both, args.processes, out)
        value["cost"] = cost_bar(work, scored, value["records"])
        value.update(settings_file_sha256=digest, chosen_settings=chosen, settings_half=CHOOSING,
                     first_records_sha256=FIRST_RECORDS, encoded_without_neighbours=encoded_with(without),
                     questions_with_a_word_no_passage_holds=counts, limit_of_the_fenced_form=BEHIND)
        print(json.dumps({k: v for k, v in value.items() if k != "records"}, sort_keys=True))
    elif args.command == "controls-bar":
        records = map_bar("controls", every, args.processes)
        value = {"half": half, "controls": summary_controls(records),
                 "encoded_without_neighbours": encoded_with(without), "records": records}
        print(json.dumps({k: v for k, v in value.items() if k != "records"}, sort_keys=True))
    else:
        records = map_bar("choose", every, args.processes)
        value = {**merge_bar(records), "half": half, "encoded": encoded_with(scored),
                 "questions_with_a_word_no_passage_holds": counts, "records": records}
        print(json.dumps({"sets": value["sets"], "chosen": value["chosen"], "bars": value["bars"]},
                         sort_keys=True))
    print(f"sha256 {write_new(out, value)}")
    print(f"{time.time() - began:.0f} s")


# ---------------------------------------------------------------- the command

def check_places(paths: list[Path], sets: list[Path]) -> None:
    """Nothing is written inside this repository, a checkout of it, or a set's folder,
    however the folder is spelled."""
    def below(path: Path, folder: Path) -> bool:
        return public.inside(path, folder) or (folder.exists() and any(
            p.exists() and os.path.samefile(p, folder) for p in (path, *path.parents)))

    for path in paths:
        if below(path, ROOT) or any((p / CHECKOUT_MARK).is_file() for p in (path, *path.parents)):
            raise Refused("A path given for writing lies inside the repository or a checkout of it.")
        if any(below(path, folder) for folder in sets):
            raise Refused("A path given for writing lies inside a set's folder.")


def write_new(path: Path, value) -> str:
    """Write `value` as JSON onto a file that is not there; its digest."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8") as handle:
        handle.write(text)
    return sha(text)


def parser() -> argparse.ArgumentParser:
    top = public.Parser(description="HYP-8: a small layer of meaning.", allow_abbrev=False)
    subs = top.add_subparsers(dest="command", required=True)
    for command in ("prepare", "count", "check", "choose", "merge", "judge", "cost"):
        sub = subs.add_parser(command, allow_abbrev=False)
        sub.add_argument("--out", type=Path, required=command not in ("prepare",))
        if command == "merge":
            sub.add_argument("--parts", type=Path, required=True)
            continue
        sub.add_argument("--work", type=Path, required=True)
        if command == "cost":
            sub.add_argument("--set", required=True, choices=SETS, dest="one")
            continue
        sub.add_argument("--commerce", type=Path)
        sub.add_argument("--tamil", type=Path)
        sub.add_argument("--judgments", type=Path)
        sub.add_argument("--sets", default=",".join(SETS))
        if command == "prepare":
            sub.add_argument("--set", required=True, choices=SETS, dest="one")
        if command in ("check", "choose"):
            sub.add_argument("--part", type=int, required=True)
            sub.add_argument("--of", type=int, required=True)
            sub.add_argument("--processes", type=int, default=4)
        if command == "check":
            sub.add_argument("--searchd", type=Path)
        if command == "choose":
            sub.add_argument("--half", default=CHOOSING, choices=(CHOOSING, JUDGING))
        if command == "judge":
            sub.add_argument("--chosen", type=Path, required=True)
            sub.add_argument("--processes", type=int, default=4)
        if command in ("choose", "judge"):
            sub.add_argument("--judging-run", action="store_true")
    for command in ("learn", "choose-bc", "merge-bc", "judge-bc"):
        sub = subs.add_parser(command, allow_abbrev=False)
        sub.add_argument("--out", type=Path, required=True)
        if command == "merge-bc":
            sub.add_argument("--parts", type=Path, required=True)
            continue
        sub.add_argument("--work", type=Path, required=True)
        sub.add_argument("--processes", type=int, default=4)
        if command == "learn":
            sub.add_argument("--set", required=True, choices=SETS, dest="one")
            sub.add_argument("--w", type=int, required=True, choices=B_WIDTHS)
            continue
        sub.add_argument("--commerce", type=Path)
        sub.add_argument("--tamil", type=Path)
        sub.add_argument("--judgments", type=Path)
        sub.add_argument("--tables", type=Path, required=True)
        sub.add_argument("--judging-run", action="store_true")
        if command == "choose-bc":
            sub.add_argument("--part", type=int, required=True)
            sub.add_argument("--of", type=int, required=True)
            sub.add_argument("--half", default=CHOOSING, choices=(CHOOSING, JUDGING))
        else:
            sub.add_argument("--chosen", type=Path, required=True)
            sub.add_argument("--first", type=Path, required=True)
    for command in ("choose-bar", "controls-bar", "judge-bar"):
        sub = subs.add_parser(command, allow_abbrev=False)
        sub.add_argument("--out", type=Path, required=True)
        sub.add_argument("--work", type=Path, required=True)
        sub.add_argument("--processes", type=int, default=4)
        sub.add_argument("--commerce", type=Path)
        sub.add_argument("--tamil", type=Path)
        sub.add_argument("--judgments", type=Path)
        for bar in BARS:
            sub.add_argument(f"--{bar}", type=Path, required=True)
            if command != "choose-bar":
                sub.add_argument(f"--{bar}-without-neighbours", type=Path, required=True)
        if command == "controls-bar":
            continue                                    # the choosing halves and no other
        sub.add_argument("--judging-run", action="store_true")
        if command == "choose-bar":
            sub.add_argument("--half", default=CHOOSING, choices=(CHOOSING, JUDGING))
        else:
            sub.add_argument("--chosen", type=Path, required=True)
            sub.add_argument("--first", type=Path, required=True)
    return top


def loaded_sets(args, names: list[str]):
    """{name: (index, model)} and {name: questions}."""
    models, questions = {}, {}
    for name in names:
        folder = getattr(args, name, None) if name != "text" else None
        _files, held = load_questions(name, folder, args.judgments)
        questions[name] = held
        models[name] = load_model(args.work, name)
    return models, questions


def records_file(out: Path) -> Path:
    return out.with_name(out.name + ".records.json")


def judge_run(chosen: dict, grid: dict, judging: list, both: list, processes: int, records_to: Path) -> dict:
    """The one ranking of the judging halves and everything that is made of it. The
    records are written as soon as they are made, before anything is worked from them."""
    _SHARED.update(grid=grid, chosen=chosen)
    records = map_questions("judge", judging, processes)
    _SHARED.update(grid=GRID)
    full = map_questions("choose", judging, processes)          # every setting: for the halves changed over
    own_records = map_questions("own", both, processes)
    write_new(records_to, {"records": records, "every_setting_on_the_judging_halves": full,
                           "own_words": own_records})
    own = {name: {} for name in ("A", "D")}
    for one in own_records:
        for name in own:
            total = own[name].setdefault(one["half"], Counter())
            total.update({k: int(v) for k, v in one["own"][name].items()})
    own = {name: {half: {k: total[k] for k in ("right_lost_a_place", "gained_though_blocked", "lost_complete")}
                  for half, total in by_half.items()} for name, by_half in own.items()}

    value = judge_marks(records, grid, chosen, own)
    value["own_words_by_half"] = own
    value["shown"] = shown_summary(records, chosen)
    value["lists_that_disagree_with_the_scoring"] = sum(disagreements(r, grid, chosen) for r in records)
    value["choices"] = list(CHOICES)
    value["records"] = records

    swapped = merge(full, GRID)["chosen"]
    other_grid = judge_grid(swapped)
    _SHARED.update(grid=other_grid)
    other_half = [q for q in both if half_of(q.set, q.q) == CHOOSING]
    other = map_questions("choose", other_half, processes)
    value["halves_changed_over"] = {
        "note": "Shown and never judged: chosen on the judging halves, run on the choosing halves.",
        "settings": {family: swapped[family]["setting"] for family in swapped},
        "on_the_halves_that_chose": {family: {"gain": c["gain"], "by_set": c["by_set"]}
                                     for family, c in swapped.items()},
        "on_the_other_halves": gains_of(other, other_grid, swapped), "questions_run": len(other)}
    return value


def command_merge(args) -> None:
    check_places([args.out.resolve()], [])
    files = sorted(args.parts.glob("choose-*.json"))
    if not files:
        raise Refused("No part is there.")
    parts = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    of, totals, half = parts[0]["of"], parts[0]["totals"], parts[0]["half"]
    if (sorted(p["part"] for p in parts) != list(range(1, of + 1))
            or any(p["of"] != of or p["totals"] != totals or p["half"] != half for p in parts)):
        raise Refused("The parts are not one whole run.")
    records = [r for p in parts for r in p["records"]]
    if (dict(Counter(r["set"] for r in records)) != totals
            or len({(r["set"], r["q"]) for r in records}) != len(records)):
        raise Refused("The parts do not hold every question once.")
    out = merge(records, GRID)
    out["half"] = half
    print(f"sha256 {write_new(args.out, out)}")
    print(json.dumps({"sets": out["sets"], "read_all": out["read_all"]}, sort_keys=True))
    for family, chosen in out["chosen"].items():
        print(family, json.dumps({k: v for k, v in chosen.items()}, sort_keys=True))


def run_command(args) -> None:
    if args.command in ("learn", "choose-bc", "merge-bc", "judge-bc"):
        return run_bc(args)
    if args.command in ("choose-bar", "controls-bar", "judge-bar"):
        return run_bar(args)
    if args.command == "merge":
        return command_merge(args)
    if args.command == "cost":
        work, out = args.work.resolve(), args.out.resolve()
        check_places([work, out], [])
        if out.exists():
            raise Refused("--out exists already.")
        value = cost(work, args.one)
        print(json.dumps(value, sort_keys=True))
        print(f"sha256 {write_new(out, value)}")
        return None
    names = [args.one] if args.command == "prepare" else args.sets.split(",")
    if any(n not in SETS for n in names):
        raise Refused("A set is not one of the three.")
    folders = [p.resolve() for p in (args.commerce, args.tamil) if p is not None]
    args.work = args.work.resolve()
    writing = [args.work] + ([args.out.resolve()] if args.out else [])
    check_places(writing, folders)
    began = time.time()
    if args.command == "prepare":
        folder = getattr(args, args.one, None) if args.one != "text" else None
        print(json.dumps(prepare(args.one, folder, args.work, args.judgments)))
        print(f"{time.time() - began:.0f} s")
        return None
    half = getattr(args, "half", JUDGING if args.command == "judge" else CHOOSING)
    if args.command in ("choose", "judge"):
        require_half(half, args.judging_run)
    if args.command == "count":
        if args.out.exists():
            raise Refused("--out exists already.")
        models, questions = loaded_sets(args, names)
        counts = {}
        for name in names:
            counts[name] = count_set(models[name][1], questions[name])
            print(name, json.dumps(counts[name], sort_keys=True))
        verdict = {**decides(counts), "best_allowed_gain_over_sets": allowed_over_sets(counts)}
        print(json.dumps(verdict, sort_keys=True))
        print(f"sha256 {write_new(args.out, {'counts': counts, **verdict})}")
        print(f"{time.time() - began:.0f} s")
        return None

    if args.command == "judge":
        if sorted(names) != sorted(SETS):
            raise Refused("The judging run takes the three sets.")
        chosen, digest = settings_file(args.chosen)
        check_places([records_file(args.out.resolve())], folders)
        if records_file(args.out).exists():
            raise Refused("The records file exists already.")
        grid = judge_grid(chosen)
    else:
        grid = GRID
    out_file = args.out if args.command == "judge" else args.out / f"{args.command}-{args.part}-of-{args.of}.json"
    if out_file.exists():
        raise Refused("The result file exists already.")
    models, questions = loaded_sets(args, names)
    every = [q for name in names for q in questions[name] if half_of(name, q.q) == half]
    totals = dict(Counter(q.set for q in every))
    held = every if args.command == "judge" else part_of(every, args.part, args.of)
    _SHARED.update(models={n: models[n][1] for n in names}, indexes={n: models[n][0] for n in names},
                   rows={n: judge_rows(models[n][1]) for n in names}, grid=grid, searchd={},
                   work=args.work)
    if args.command == "check" and args.searchd is not None:
        binary = args.searchd.resolve()
        for name in names:
            index = args.work / name / f"engine-index-{args.part}-of-{args.of}"
            public.checked(public.searchd(binary, ["index", str(args.work / name / "corpus"), "--out",
                                                   str(index), "--filename-index"], args.work / name),
                           "index", args.work / name)
            _SHARED["searchd"][name] = (binary, index)
    print(f"loaded {time.time() - began:.0f} s", flush=True)
    if args.command == "judge":
        both = [q for name in names for q in questions[name]]
        value = judge_run(chosen, grid, every, both, args.processes, records_file(out_file))
        value["settings_file_sha256"] = digest
        value["settings_half"] = CHOOSING
        print(json.dumps({k: v for k, v in value.items() if k != "records"}, sort_keys=True))
        print(f"sha256 {write_new(out_file, value)}")
        print(f"{time.time() - began:.0f} s")
        return None
    kind = "check" if args.command == "check" else "choose"
    records = map_questions(kind, held, getattr(args, "processes", 4))
    if args.command == "check":
        summary: dict = {}
        for r in records:
            s = summary.setdefault(r["set"], Counter())
            s.update({k: int(v) for k, v in r.items() if k not in ("set", "length")})
            s["questions"] += 1
        value = {"part": args.part, "of": args.of, "sets": {k: dict(v) for k, v in summary.items()},
                 "searchd_sha256": (None if args.searchd is None
                                    else hashlib.sha256(args.searchd.read_bytes()).hexdigest())}
        print(json.dumps(value["sets"], sort_keys=True))
    else:
        value = {"part": args.part, "of": args.of, "totals": totals, "half": half, "records": records,
                 "seconds": time.time() - began}
    print(f"sha256 {write_new(out_file, value)}")
    print(f"{time.time() - began:.0f} s")
    return None


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        run_command(args)
    except (Refused, lists.Refused) as refusal:
        print(f"small_layer: {refusal}", file=sys.stderr)
        return 1
    except Exception as error:      # a message or a traceback's lines could show a set's text
        where = []
        trace = error.__traceback__
        while trace is not None:
            where.append(f"{trace.tb_frame.f_code.co_name}:{trace.tb_lineno}")
            trace = trace.tb_next
        print(f"small_layer: failed ({type(error).__name__} at {' '.join(where)}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
