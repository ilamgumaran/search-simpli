#!/usr/bin/env python3
"""How many parts a whole question asks, five ways, on a real collection
(docs/vision/research-track/hyp-5b-count-before-the-run.md; docs/tasks/S8-T30.md).

    python3 -I scripts/research/whole_plan_count.py --data DUMP --run --out NEW_FOLDER
    python3 -I scripts/research/whole_plan_count.py --data DUMP --old-pairs
    python3 -I scripts/research/whole_plan_count.py --data DUMP --timing [--share 0.05]

DUMP is a Stack Exchange dump as `scripts/route_on_paper.py` reads it. NEW_FOLDER must not exist
and must lie outside the repository. Standard library only; nothing is fetched. The cut, the
words, the blocks and the draw are `warned_dictionary.py`'s. Of a held-out post only `Id` is
read. Printed and written: counts, shares, bytes and digests only, never a word, a text, a title,
a name or an id. A fault (a proved outcome that is not the truth, a witness that does not hold
the words, a bound below what it bounds) ends the run with no table. `--timing` prints seconds
and memory and no count; `--old-pairs` prints S8-T24's counts and none of the new pairs'. The
rules the page leaves open are in the task file, "Registered before the first count".

A part is one bit of an integer. For each pair the parts are put in the pair's own order
(bit 0 is asked first), so each way is a few operations on whole sets of parts.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import resource
import sys
import tempfile
import time
from array import array
from bisect import bisect_left
from collections import Counter
from itertools import accumulate, compress
from operator import add, itemgetter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("whole_plan_wd", REPO / "scripts" / "research" / "warned_dictionary.py")
wd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wd)
route = wd.route

TAG = "s8t28"
ONE_OWNER = (4, 16, 64, 100, 1000, 10000)     # parts of one owner each
DEALT = (4, 16, 64, 100, 1000)                # the whole collection dealt out
OLD_PARTS = (100, 1000, 10000)                # S8-T24's sizes
WARNINGS = ("closed", "low", "answers")       # answers: closed, or an answer to a closed question
CARDS = ("exact", "filter", "eighth")         # eighth: filter, one part in eight without a card
AWAY = ("none", "tenth")
WIDTHS = (1, 4)
WAYS = ("plain", "proved", "hand", "proved_second", "hand_second", "floor", "floor_second")
FIGURES = ("asked", "different", "twice", "rounds", "proved", "none", "found", "warned", "defined")
BASE = 4                                      # passages with both, warned files, bytes of two cards
WARN_WORD = "\x00warning"
WHOLE = 16 ** 24


class Fault(SystemExit):
    """A wrong figure: nothing is written."""

    def __init__(self, what: str):
        super().__init__(f"fault: {what}")


def under(label: str, part: int, one_in: int) -> bool:
    return int(route.digest(f"{TAG}:{label}:{part}"), 16) * one_in < WHOLE


def ones(mask: int) -> int:
    return bin(mask).count("1")


# ------------------------------------------------------------------ reading --

class Reading:
    """The second reading, once the pairs are known: every passage with two or more of their
    words, and for each answer whether its question was closed."""

    def __init__(self, data: Path, chosen: dict, collection, asked: set):
        held_out = {tuple(key) for key in chosen["pool"]} | {tuple(source) for source, _ in chosen["pairs"]}
        wanted: dict = {}
        for text, (site, number, _) in enumerate(chosen["texts"]):
            wanted.setdefault(site, {})[number] = text
        self.text_of = array("I")            # of each kept passage
        self.ends = array("I", [0])
        self.flat = array("I")
        self.inverted = {n: array("I") for n in asked}
        closed, answers = set(), []
        vocabulary = collection.vocabulary
        for site in route.sites_of(data):
            mine = wanted.get(site, {})
            seen = 0
            for row in wd.read_rows(data / site / "Posts.xml"):
                number = int(row["Id"])
                if (site, number) in held_out:
                    continue
                if "ClosedDate" in row:
                    closed.add((site, number))
                text = mine.get(number)
                if text is None:
                    continue
                seen += 1
                kind = row.get("PostTypeId")
                if kind == "2" and "ParentId" in row:
                    answers.append((text, site, int(row["ParentId"])))
                title = row.get("Title", "") if kind == "1" else ""
                passages, _ = wd.passages_of(title, row.get("Body", ""))
                for passage in passages:
                    numbers = [n for n in map(vocabulary.get, passage) if n in asked]
                    if len(numbers) < 2:
                        continue             # it can hold no pair
                    at = len(self.text_of)
                    self.text_of.append(text)
                    self.flat.extend(numbers)
                    self.ends.append(len(self.flat))
                    for n in numbers:
                        self.inverted[n].append(at)
            if seen != len(mine):
                raise SystemExit("stop point: a post of the cut is not in the dump")
        self.warned = {"closed": set(collection.warned["closed"]), "low": set(collection.warned["low"])}
        self.warned["answers"] = self.warned["closed"] | {t for t, site, parent in answers if (site, parent) in closed}
        owner_of = collection.owner_of
        self.owner_of_passage = array("I", (owner_of[t] for t in self.text_of))
        self.flags = {w: bytes(1 if t in self.warned[w] else 0 for t in self.text_of) for w in WARNINGS}
        files = {}
        for w in WARNINGS:
            held = Counter(owner_of[t] for t in self.warned[w])
            files[w] = [held[o] for o in range(collection.owners)]
        self.files_before = {w: list(accumulate(files[w], initial=0)) for w in WARNINGS}

    def words_at(self, passage: int):
        return self.flat[self.ends[passage]:self.ends[passage + 1]]


class Hits:
    """For one pair: the owners with a passage holding both words, and one such passage each."""

    def __init__(self, reading: Reading, x: int, y: int):
        one, two = reading.inverted[x], reading.inverted[y]
        if len(one) > len(two):
            one, two = two, one
        passages = sorted(set(one).intersection(two))
        owners = list(map(reading.owner_of_passage.__getitem__, passages))
        held = Counter(owners)
        self.owners = sorted(held)
        self.before = list(accumulate((held[o] for o in self.owners), initial=0))
        self.witness = dict(zip(reversed(owners), reversed(passages)))
        self.warned = {}
        for w in WARNINGS:
            mine = list(compress(passages, map(reading.flags[w].__getitem__, passages)))
            owners_of = list(map(reading.owner_of_passage.__getitem__, mine))
            self.warned[w] = dict(zip(reversed(owners_of), reversed(mine)))
        self.warned_owners = {w: sorted(self.warned[w]) for w in WARNINGS}

    def passages_in(self, low: int, high: int) -> int:
        return self.before[bisect_left(self.owners, high)] - self.before[bisect_left(self.owners, low)]

    def truth(self, warning: str, low: int, high: int) -> int:
        """The truth from all parts of the world of the owners `low` to `high` - 1."""
        for outcome, owners in ((2, self.warned_owners[warning]), (1, self.owners)):
            at = bisect_left(owners, low)
            if at < len(owners) and owners[at] < high:
                return outcome
        return 0


def check_witness(reading: Reading, collection, passage: int, x: int, y: int, parts: int, part: int,
                  low: int, high: int, warning) -> None:
    held = reading.words_at(passage)
    text = reading.text_of[passage]
    owner = collection.owner_of[text]
    if x not in held or y not in held:
        raise Fault("a witness does not hold both words in one passage")
    if owner % parts != part or not low <= owner < high:
        raise Fault("a witness does not stand in the part that answered")
    if warning is not None and text not in reading.warned[warning]:
        raise Fault("a witness of a warned outcome is not a warned file")


# -------------------------------------------------------------------- cards --

def _mask(rows: dict, n: int) -> int:
    return int.from_bytes(rows[n], "little")


class Grain:
    """The cards of one division into parts: owner number modulo `parts`."""

    def __init__(self, collection, reading: Reading, parts: int, asked: set, filters: bool):
        self.parts = parts
        owner_of = collection.owner_of
        texts: list = [[] for _ in range(parts)]
        for t in range(collection.texts):
            texts[owner_of[t] % parts].append(t)
        size = (parts + 7) // 8
        words = sorted(asked, key=collection.words.__getitem__)

        def rows():
            return {n: bytearray(size) for n in words}

        exact, second = rows(), {w: rows() for w in WARNINGS}
        with_, without, second_filtered = rows(), rows(), {w: rows() for w in WARNINGS}
        holds = {w: bytearray(size) for w in WARNINGS}
        claimed = bytearray(size)
        hashed = [route.word_hashes(w) for w in collection.words] if filters else None
        asked_hashed = [(n, hashed[n]) for n in words] if filters else []
        warn_hashed = route.word_hashes(WARN_WORD)
        ordinary = {w: [0] * parts for w in WARNINGS}
        other = {w: [0] * parts for w in WARNINGS}
        for part, mine in enumerate(texts):
            at, bit = part >> 3, 1 << (part & 7)
            held: set = set()
            for t in mine:
                held.update(collection.file_words[t])
            for n in asked.intersection(held):
                exact[n][at] |= bit
            mine_warned = {}
            for w in WARNINGS:
                marked = [t for t in mine if t in reading.warned[w]]
                warned_words: set = set()
                for t in marked:
                    warned_words.update(collection.file_words[t])
                mine_warned[w] = warned_words
                if marked:
                    holds[w][at] |= bit
                for n in asked.intersection(warned_words):
                    second[w][n][at] |= bit
                ordinary[w][part] = wd.filter_bytes(len(held) + 1 if marked else len(held))
                other[w][part] = wd.filter_bytes(len(warned_words))
            if not filters:
                continue
            hashes = [hashed[n] for n in held]
            plain = route.Filter(hashes)
            marked_card = route.Filter(hashes + [warn_hashed]) if any(holds[w][at] & bit for w in WARNINGS) else None
            if plain.may_hold(warn_hashed):
                claimed[at] |= bit
            for rows_of, card in ((without, plain), (with_, marked_card)):
                if card is not None:
                    may = card.may_hold
                    for n, h in asked_hashed:
                        if may(h):
                            rows_of[n][at] |= bit
            for w in WARNINGS:
                if mine_warned[w]:
                    may = route.Filter([hashed[n] for n in mine_warned[w]]).may_hold
                    rows_of = second_filtered[w]
                    for n, h in asked_hashed:
                        if may(h):
                            rows_of[n][at] |= bit
        self.exact = {n: _mask(exact, n) for n in words}
        self.second = {w: {n: _mask(second[w], n) for n in words} for w in WARNINGS}
        self.with_ = {n: _mask(with_, n) for n in words}
        self.without = {n: _mask(without, n) for n in words}
        self.second_filtered = {w: {n: _mask(second_filtered[w], n) for n in words} for w in WARNINGS}
        self.holds = {w: int.from_bytes(holds[w], "little") for w in WARNINGS}
        self.claimed = int.from_bytes(claimed, "little")
        self.no_card = sum(1 << p for p in range(parts) if under("card", p, 8))
        self.away = sum(1 << p for p in range(parts) if under("away", p, 10))
        carded = [not self.no_card >> p & 1 for p in range(parts)]
        # prefix sums over the parts, so that a world's bytes are a difference
        self.bytes = {(w, name, kept): list(accumulate((v if kept == "all" or carded[p] else 0
                                                        for p, v in enumerate(values[w])), initial=0))
                      for name, values in (("ordinary", ordinary), ("second", other))
                      for w in WARNINGS for kept in ("all", "carded")}


def order_of(prefix: str, parts) -> list:
    """The parts in the order of one pair: by the digest of `prefix` and the part's number."""
    return sorted(parts, key=lambda p: route.digest(f"{prefix}{p}"))


def bits_of(mask: int) -> list:
    return [i for i, c in enumerate(bin(mask)[:1:-1]) if c == "1"]


def ordered(text: str, getter) -> int:
    """A set of parts written as text (part 0 first) put into the order of `getter`."""
    return int("".join(getter(text))[::-1], 2) if getter else 0


# --------------------------------------------------------------------- ways --

def rank(queue: int, hits: int) -> tuple:
    """(place in the queue of its first hit, from 1, or 0; that hit's bit)."""
    found = queue & hits
    if not found:
        return 0, 0
    low = found & -found
    return ones(queue & ((low << 1) - 1)), low


def in_rounds(place: int, width: int, length: int) -> int:
    """The parts asked when a queue of `length` ends at the round that holds `place`."""
    return min(length, (place + width - 1) // width * width)


def rounds_of(asked: int, width: int) -> int:
    return (asked + width - 1) // width


def run_ways(allows: int, could: int, could_second: int, found: int, warned: int, away: int, truth: int) -> list:
    """Every way over one world, the sets already in the order of asking; `found` and `warned`
    are the parts that would answer with a passage, so a part away is in neither.
    For each way and width (asked, twice, rounds, proved, outcome, bit of the witness), or None
    where the floor has no proof."""
    out = []
    everything = ones(allows)

    def proved_at(outcome, bound_warned):
        """Is no unanswered part left whose bound lies above the outcome?"""
        return outcome == 2 or not (bound_warned if outcome else allows) & away

    # plain
    place, low = rank(allows, warned)
    seen = allows & found
    outcome = 2 if place else 1 if seen else 0
    witness = low if place else seen & -seen
    for width in WIDTHS:
        asked = in_rounds(place, width, everything) if place else everything
        out.append((asked, 0, rounds_of(asked, width), outcome == 2 or not allows & away, outcome, witness))

    def proved(first: int) -> list:
        second = allows & ~first
        n1, n2 = ones(first), everything - ones(first)
        k_warned, low_warned = rank(first, warned)
        k_found, low_found = rank(first, found)
        k_later, low_later = rank(second, found)
        outcome = 2 if k_warned else 1 if k_found or k_later else 0
        witness = low_warned if k_warned else low_found if k_found else low_later
        mine = []
        for width in WIDTHS:
            if k_warned:
                last = rounds_of(k_warned, width)
                # the round is filled from the second group if nothing was in hand before it
                filled = not k_found or rounds_of(k_found, width) >= last
                asked = min(last * width, n1 + n2 if filled else n1)
            elif k_found:
                last = rounds_of(n1, width)
                asked = min(last * width, n1 + n2) if rounds_of(k_found, width) >= last else n1
            else:
                asked = in_rounds(n1 + k_later, width, n1 + n2) if k_later else n1 + n2
            mine.append((asked, 0, rounds_of(asked, width), proved_at(outcome, first), outcome, witness))
        return mine

    def hand(first: int) -> list:
        n1 = ones(first)
        k_warned, low_warned = rank(first, warned)
        k_found, low_found = (0, 0) if k_warned else rank(allows, found)
        mine = []
        for width in WIDTHS:
            if k_warned:
                asked = in_rounds(k_warned, width, n1)
                mine.append((asked, 0, rounds_of(asked, width), True, 2, low_warned))
                continue
            second = in_rounds(k_found, width, everything) if k_found else everything
            if second == everything:
                twice = n1
            else:
                rest, end = allows & ~((low_found << 1) - 1), low_found
                for _ in range(second - k_found):
                    end = rest & -rest
                    rest ^= end
                twice = ones(first & ((end << 1) - 1))
            outcome = 1 if k_found else 0
            mine.append((n1 + second, twice, rounds_of(n1, width) + rounds_of(second, width),
                         proved_at(outcome, first), outcome, low_found))
        return mine

    def floor(first: int) -> list:
        if truth == 2:
            asked = 1 if first & warned else None
        elif truth == 1:
            if first & away:
                asked = None
            elif first & found:
                asked = ones(first)
            else:
                asked = ones(first) + 1 if allows & ~first & found else None
        else:
            asked = None if allows & away else everything
        return [None if asked is None else (asked, 0, rounds_of(asked, width), True, truth, 0) for width in WIDTHS]

    for way in (proved(could), hand(could), proved(could_second), hand(could_second),
                floor(could), floor(could_second)):
        out.extend(way)
    return out


# ----------------------------------------------------------------- counting --

def cuts_of(one_owner: tuple, dealt: tuple) -> list:
    return [("one", n) for n in one_owner] + [("dealt", p) for p in dealt]


def world_of(cut: tuple, owner: int, owners: int) -> tuple:
    """(first owner, one past the last) of the pair's world."""
    kind, n = cut
    if kind == "dealt" or n >= owners:
        return 0, owners
    start = min(n * (owner // n), owners - n)
    return start, start + n


class Count:
    """The sums of every cell, for each half of the pairs."""

    def __init__(self, collection, reading: Reading, asked: set, cuts: list, per_cell: int):
        self.collection, self.reading, self.cuts, self.per_cell = collection, reading, cuts, per_cell
        self.owners = collection.owners
        self.grains = {}
        for cut in cuts:
            parts = self.grain_of(cut)
            if parts not in self.grains:
                self.grains[parts] = Grain(collection, reading, parts, asked, True)
        width = BASE + len(WAYS) * len(WIDTHS) * len(FIGURES)
        cells = len(cuts) * len(WARNINGS) * len(wd.KINDS) * len(wd.BANDS) * len(CARDS) * len(AWAY)
        self.sums = [[[0] * width for _ in range(cells)] for _ in range(2)]
        self.taken = [[0] * (len(wd.KINDS) * len(wd.BANDS)) for _ in range(2)]

    def grain_of(self, cut: tuple) -> int:
        return self.owners if cut[0] == "one" else cut[1]

    def cell_at(self, cut: int, warning: int, group: int, card: int, away: int) -> int:
        return (((cut * len(WARNINGS) + warning) * len(wd.KINDS) * len(wd.BANDS) + group) * len(CARDS)
                + card) * len(AWAY) + away

    def add(self, kind: int, band: int, place: int, x: int, y: int, source_text: int) -> None:
        collection, reading = self.collection, self.reading
        half = 0 if place < self.per_cell // 2 else 1
        group = kind * len(wd.BANDS) + band
        self.taken[half][group] += 1
        sums = self.sums[half]
        source = collection.owner_of[source_text]
        hits = Hits(reading, x, y)
        prefix = f"{TAG}:order:{collection.words[x]} {collection.words[y]}:"
        for parts, grain in self.grains.items():
            self.add_grain(parts, grain, hits, prefix, sums, group, source, x, y)

    def add_grain(self, parts, grain, hits, prefix, sums, group, source, x, y) -> None:
        full = (1 << parts) - 1
        exact = grain.exact[x] & grain.exact[y]
        with_ = grain.with_[x] & grain.with_[y]
        without = grain.without[x] & grain.without[y]
        witness: dict = {}
        for owner in hits.owners:
            witness.setdefault(owner % parts, hits.witness[owner])
        found = sum(1 << p for p in witness)
        warned_witness, warned = {}, {}
        for w in WARNINGS:
            mine: dict = {}
            for owner in hits.warned_owners[w]:
                mine.setdefault(owner % parts, hits.warned[w][owner])
            warned_witness[w] = mine
            warned[w] = sum(1 << p for p in mine)
        base = {"exact": exact, "with": with_, "without": without, "no_card": grain.no_card,
                "away": grain.away, "found": found, "claimed": grain.claimed}
        for w in WARNINGS:
            base["holds", w] = grain.holds[w]
            base["second", w] = grain.second[w][x] & grain.second[w][y]
            base["second_filtered", w] = grain.second_filtered[w][x] & grain.second_filtered[w][y]
            base["warned", w] = warned[w]
        text = {name: format(mask & full, "0%db" % parts)[::-1] for name, mask in base.items()}
        order = order_of(prefix, bits_of((exact | with_ | without | grain.no_card) & full))
        for c, cut in enumerate(self.cuts):
            if self.grain_of(cut) != parts:
                continue
            low, high = world_of(cut, source, self.owners)
            mine = order if cut[0] == "dealt" or (low, high) == (0, self.owners) else [p for p in order if low <= p < high]
            getter = None
            if mine:
                # itemgetter of one index gives the letter itself, which joins the same
                getter = itemgetter(*mine)
            sets = {name: ordered(written, getter) for name, written in text.items()}
            world = (0, parts) if cut[0] == "dealt" else (low, min(high, parts))
            self.add_cut(c, cut, grain, hits, sets, mine, witness, warned_witness, sums, group, (low, high), world, x, y)

    def add_cut(self, c, cut, grain, hits, sets, order, witness, warned_witness, sums, group, owners, world, x, y):
        reading, collection = self.reading, self.collection
        low, high = owners
        passages = hits.passages_in(low, high)
        filtered = (sets["with"], sets["without"])
        for w, warning in enumerate(WARNINGS):
            holds = sets["holds", warning]
            files = reading.files_before[warning][high] - reading.files_before[warning][low]
            truth = hits.truth(warning, low, high)
            a_filter = (filtered[0] & holds) | (filtered[1] & ~holds)
            could_filter = a_filter & (holds | sets["claimed"])
            second_filter = a_filter & sets["second_filtered", warning]
            cards = ((sets["exact"], sets["exact"] & holds, sets["exact"] & sets["second", warning]),
                     (a_filter, could_filter, second_filter),
                     (a_filter | sets["no_card"], could_filter | sets["no_card"], second_filter | sets["no_card"]))
            for k, (allows, could, could_second) in enumerate(cards):
                if sets["found"] & ~allows or sets["warned", warning] & (~could | ~could_second):
                    raise Fault("a bound lies below what it bounds")
                kept = "carded" if CARDS[k] == "eighth" else "all"
                sizes = [grain.bytes[warning, name, kept] for name in ("ordinary", "second")]
                base = [passages, files] + [table[world[1]] - table[world[0]] for table in sizes]
                for a in range(len(AWAY)):
                    away = sets["away"] if AWAY[a] == "tenth" else 0
                    found, warned = sets["found"] & ~away, sets["warned", warning] & ~away
                    results = run_ways(allows, could, could_second, found, warned, away, truth)
                    values = list(base)
                    for result in results:
                        if result is None:
                            values.extend((0,) * len(FIGURES))
                            continue
                        asked, twice, rounds, proved, outcome, bit = result
                        if proved and outcome != truth:
                            raise Fault("a proved outcome is not the truth from all parts")
                        if bit:
                            part = order[bit.bit_length() - 1]
                            held = warned_witness[warning] if outcome == 2 else witness
                            check_witness(reading, collection, held[part], x, y, grain.parts, part, low, high,
                                          warning if outcome == 2 else None)
                        values.extend((asked, asked - twice, twice, rounds, 1 if proved else 0,
                                       1 if outcome == 0 else 0, 1 if outcome == 1 else 0,
                                       1 if outcome == 2 else 0, 1))
                    cell = sums[self.cell_at(c, w, group, k, a)]
                    cell[:] = map(add, cell, values)


# ------------------------------------------------------------------- output --

def cells_of(count: Count, halves: tuple) -> list:
    """Every cell, summed over the halves given, in a fixed order."""
    out = []
    for c, (cut, parts) in enumerate(count.cuts):
        for w, warning in enumerate(WARNINGS):
            for kind, kind_name in enumerate(wd.KINDS):
                for band, band_name in enumerate(wd.BANDS):
                    group = kind * len(wd.BANDS) + band
                    pairs = sum(count.taken[h][group] for h in halves)
                    for k, card in enumerate(CARDS):
                        for a, away in enumerate(AWAY):
                            at = count.cell_at(c, w, group, k, a)
                            total = [sum(v) for v in zip(*(count.sums[h][at] for h in halves))]
                            passages, files, ordinary, second = total[:BASE]
                            ways = {}
                            for i, way in enumerate(WAYS):
                                ways[way] = {}
                                for j, width in enumerate(WIDTHS):
                                    start = BASE + (i * len(WIDTHS) + j) * len(FIGURES)
                                    ways[way][str(width)] = dict(zip(FIGURES, total[start:start + len(FIGURES)]))
                            out.append({
                                "cut": cut, "parts": parts, "warning": warning, "kind": kind_name,
                                "band": band_name, "card": card, "away": away, "pairs": pairs,
                                "passages_with_both": passages, "warned_files": files,
                                "E": passages / pairs if pairs else 0, "m": files / (pairs * parts) if pairs else 0,
                                "bytes": {"ordinary": ordinary, "second": second,
                                          "ordinary_mean": ordinary / pairs if pairs else 0,
                                          "second_mean": second / pairs if pairs else 0},
                                "ways": ways})
    return out


def marks(rows: list) -> dict:
    """The page's three marks for one number of parts; `rows` are (plain, proved, by hand),
    the parts asked in each deciding cell."""
    saves = [plain > 0 and 4 * (plain - proved) >= plain for plain, proved, _ in rows]
    good = [10 * hand <= 11 * proved for _, proved, hand in rows]
    saving = sum(saves)
    as_good = sum(1 for s, g in zip(saves, good) if s and g)
    return {"saves": saves, "good": good, "saving_cells": saving, "good_among_saving": as_good,
            "speaks": saving >= 12 and 4 * as_good < 3 * saving}


def row_of(speaking: list) -> str:
    """The row of the page's table for the numbers of parts that speak for the run."""
    if not speaking:
        return "No number of parts speaks for it: put off."
    if {4, 16, 64} & set(speaking):
        return "At least one of 4, 16 and 64 speaks for it: not put off by this count."
    return "Only 100, 1,000 or 10,000 speak for it: put off as it is registered."


DECIDING = ("closed", "low")


def deciding_rows(cells: list, parts: int, kind: str, proved: str, hand: str) -> tuple:
    """(names, rows) of the 24 cells of one number of parts, one owner a part, none away, one at a time."""
    names, rows = [], []
    for cell in cells:
        if (cell["cut"], cell["parts"], cell["kind"], cell["away"]) == ("one", parts, kind, "none") \
                and cell["warning"] in DECIDING:
            names.append((cell["warning"], cell["band"], cell["card"]))
            rows.append(tuple(cell["ways"][way]["1"]["asked"] for way in ("plain", proved, hand)))
    return names, rows


def table_of(results: dict, one_owner: tuple) -> str:
    cells = results["cells"]
    lines = ["# The count before HYP-5b's run", ""]
    speaking = []

    def listed(names, rows, marked):
        lines.extend(["| Warning | Band | Card | Plain | Proved | By hand | Saves enough | By hand is as good |",
                      "| --- | --- | --- | ---: | ---: | ---: | --- | --- |"])
        for name, row, s, g in zip(names, rows, marked["saves"], marked["good"]):
            lines.append("| " + " | ".join([*name, *(f"{v:,}" for v in row),
                                            "yes" if s else "no", "yes" if g else "no"]) + " |")

    for parts in one_owner:
        names, rows = deciding_rows(cells, parts, "together", "proved", "hand")
        marked = marks(rows)
        if marked["speaks"]:
            speaking.append(parts)
        lines.extend([f"## {parts:,} parts of one owner: the deciding cells", ""])
        listed(names, rows, marked)
        lines.extend(["", f"Cells that save enough: {marked['saving_cells']} of {len(rows)}; of them, by hand is as "
                          f"good in {marked['good_among_saving']}. Speaks for the run: "
                          f"{'yes' if marked['speaks'] else 'no'}.", ""])
    lines.extend(["## The row of the page's table", "", row_of(speaking), "",
                  "## The halves of the pairs (no row is read from them)", "",
                  "| Parts | Half | Saving cells | By hand as good among them | Speaks |",
                  "| ---: | --- | ---: | ---: | --- |"])
    for parts in one_owner:
        for half in ("first", "second"):
            marked = marks(deciding_rows(results[half], parts, "together", "proved", "hand")[1])
            lines.append(f"| {parts:,} | {half} | {marked['saving_cells']} | {marked['good_among_saving']} | "
                         f"{'yes' if marked['speaks'] else 'no'} |")
    for title, kind, proved, hand in (
            ("pairs apart, ordinary cards", "apart", "proved", "hand"),
            ("pairs together, the dictionary of the warned files", "together", "proved_second", "hand_second"),
            ("pairs apart, the dictionary of the warned files", "apart", "proved_second", "hand_second")):
        lines.extend(["", f"## Read beside, without a mark: {title}", ""])
        for parts in one_owner:
            names, rows = deciding_rows(cells, parts, kind, proved, hand)
            lines.extend([f"### {parts:,} parts of one owner", ""])
            listed(names, rows, marks(rows))
            lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


# --------------------------------------------------------------------- runs --

class Clock:
    def __init__(self, tell: bool):
        self.tell, self.last, self.steps = tell, time.monotonic(), []

    def step(self, name: str) -> None:
        now = time.monotonic()
        self.steps.append((name, now - self.last))
        self.last = now
        if self.tell:
            print(f"{name}: {self.steps[-1][1]:.0f} s", file=sys.stderr, flush=True)


def prepare(data: Path, folder: Path, settings: dict, clock: Clock, tag: str, per_cell: int, walk: int,
            share: float = None) -> tuple:
    """The cut, the first reading, the draw and the second reading. With a `share`, only that
    share of the pairs goes on, chosen by digest."""
    chosen = wd.made_cut(data, folder, settings)
    clock.step("cut")
    collection = wd.Collection(data, chosen, walk, tag=tag)
    clock.step("first reading")
    sources: dict = {}
    drawn = wd.draw(collection, per_cell, tag=tag, sources=sources)
    collection.walks = None
    pairs = []
    for (kind, band), found in drawn.items():
        for place, (x, y) in enumerate(found):
            name = f"{TAG}:timing:{kind}:{wd.BANDS[band]}:{place}"
            if share is None or int(route.digest(name), 16) < share * WHOLE:
                pairs.append((wd.KINDS.index(kind), band, place, x, y, sources[kind, band][place]))
    asked = {n for pair in pairs for n in pair[3:5]}
    clock.step("draw")
    reading = Reading(data, chosen, collection, asked)
    clock.step("second reading")
    return chosen, collection, reading, asked, pairs


def general_of(chosen: dict, collection, per_cell: int) -> dict:
    return {"owners_seen": chosen["owners_seen"], "owners_eligible": chosen["owners_eligible"],
            "owners_drawn": collection.owners, "texts_in_the_index": collection.texts,
            "held_out_questions": len(chosen["pool"]), "different_words": len(collection.words),
            "passages": sum(collection.passage_count), "pairs_in_each_cell": per_cell}


def counted(data: Path, folder: Path, settings: dict, clock: Clock, one_owner: tuple, dealt: tuple,
            per_cell: int, walk: int, share: float = None) -> tuple:
    """(results, pairs taken): the whole count, or the count of a share of the pairs."""
    chosen, collection, reading, asked, pairs = prepare(data, folder, settings, clock, TAG, per_cell, walk, share)
    count = Count(collection, reading, asked, cuts_of(one_owner, dealt), per_cell)
    clock.step("cards")
    for pair in pairs:
        count.add(*pair)
    clock.step("counting")
    results = {"general": general_of(chosen, collection, per_cell), "cells": cells_of(count, (0, 1)),
               "first": cells_of(count, (0,)), "second": cells_of(count, (1,))}
    return results, len(pairs)


def refuse_output(out: Path) -> None:
    if REPO == out.resolve() or REPO in out.resolve().parents:
        raise SystemExit("the output folder must lie outside the repository")


def run(data: Path, out: Path, settings: dict, one_owner: tuple = ONE_OWNER, dealt: tuple = DEALT,
        per_cell: int = wd.PER_CELL, walk: int = wd.WALK) -> str:
    """The registered count: writes result.json and table.md and gives back their digests."""
    refuse_output(out)
    if not route.sites_of(data):
        raise SystemExit("no site folder with Posts.xml in the data folder")
    out.mkdir(parents=True, exist_ok=False)
    results, _ = counted(data, out, settings, Clock(True), one_owner, dealt, per_cell, walk)
    written = {"result.json": json.dumps(results, sort_keys=True, separators=(",", ":")) + "\n",
               "table.md": table_of(results, one_owner)}
    told = []
    for name, text in written.items():
        (out / name).write_bytes(text.encode("utf-8"))
        told.append(f"{name} sha256 {hashlib.sha256(text.encode('utf-8')).hexdigest()}")
    return "\n".join(told) + "\n"


def old_pairs(data: Path, settings: dict, parts_of: tuple = OLD_PARTS, per_cell: int = wd.PER_CELL,
              walk: int = wd.WALK) -> str:
    """S8-T24's pairs counted once more by this program's sets of parts: candidates by words,
    by the ordinary card, by the dictionary of the warned files, in truth."""
    with tempfile.TemporaryDirectory() as folder:
        _, collection, reading, asked, pairs = prepare(data, Path(folder), settings, Clock(False), "s8t24",
                                                       per_cell, walk)
    hits = {(x, y): Hits(reading, x, y) for _, _, _, x, y, _ in pairs}
    lines = ["| Warning | Parts | Kind and band | words | ordinary | warned | truth | pairs with truth |",
             "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |"]
    for parts in parts_of:
        grain = Grain(collection, reading, parts, asked, False)
        for warning in ("closed", "low"):
            total: dict = {}
            for kind, band, _, x, y, _ in pairs:
                words = grain.exact[x] & grain.exact[y]
                truth = len({owner % parts for owner in hits[x, y].warned_owners[warning]})
                sums = total.setdefault((kind, band), [0] * 5)
                for i, value in enumerate((ones(words), ones(words & grain.holds[warning]),
                                           ones(grain.second[warning][x] & grain.second[warning][y]),
                                           truth, 1 if truth else 0)):
                    sums[i] += value
            for (kind, band), sums in sorted(total.items(), key=lambda item: (item[0][0], item[0][1])):
                lines.append(f"| {warning} | {parts} | {wd.KINDS[kind]} {wd.BANDS[band]} | "
                             + " | ".join(str(v) for v in sums) + " |")
    return "\n".join(lines) + "\n"


def timing(data: Path, settings: dict, share: float, one_owner: tuple = ONE_OWNER, dealt: tuple = DEALT,
           per_cell: int = wd.PER_CELL, walk: int = wd.WALK) -> str:
    """Does the work for a share of the pairs and tells seconds and memory, and no count of it."""
    clock = Clock(False)
    with tempfile.TemporaryDirectory() as folder:
        results, taken = counted(data, Path(folder), settings, clock, one_owner, dealt, per_cell, walk, share)
        json.dumps(results, sort_keys=True)
        table_of(results, one_owner)
    clock.step("output")
    every = per_cell * len(wd.KINDS) * len(wd.BANDS)
    once = ("cut", "first reading", "draw")
    fixed = sum(s for name, s in clock.steps if name in once)
    rest = sum(s for name, s in clock.steps if name not in once)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    lines = [f"share asked {share}; pairs taken {taken} of {every}"]
    lines += [f"{name}: {seconds:.1f} s" for name, seconds in clock.steps]
    lines.append(f"all: {fixed + rest:.1f} s")
    if taken:
        lines.append(f"whole run, an upper figure: {fixed + rest * every / taken:.0f} s")
    lines.append(f"largest resident memory: {peak} bytes")
    return "\n".join(lines) + "\n"


def main(argv: list) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--data", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run", action="store_true")
    mode.add_argument("--old-pairs", action="store_true")
    mode.add_argument("--timing", action="store_true")
    parser.add_argument("--out", type=Path, help="with --run: a new folder outside the repository")
    parser.add_argument("--share", type=float, default=0.05, help="with --timing: the share of the pairs")
    args = parser.parse_args(argv)
    if args.run != (args.out is not None):
        parser.error("--out goes with --run, and --run with --out")
    if not 0 < args.share <= 1:
        parser.error("the share is above 0 and at most 1")
    try:
        if args.run:
            told = run(args.data, args.out, dict(route.DEFAULTS))
        elif args.old_pairs:
            told = old_pairs(args.data, dict(route.DEFAULTS))
        else:
            told = timing(args.data, dict(route.DEFAULTS), args.share)
    except Exception as error:
        # A message of an error can hold an id, a word or the data's folder: only its kind is told.
        raise SystemExit(f"failed: {type(error).__name__}") from None
    sys.stdout.write(told)


if __name__ == "__main__":
    main(sys.argv[1:])
