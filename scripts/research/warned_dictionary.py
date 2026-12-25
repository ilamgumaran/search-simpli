#!/usr/bin/env python3
"""What a dictionary of only the warned files would rule out, on a real collection (docs/tasks/S8-T24.md).

    python3 -I scripts/research/warned_dictionary.py --data DUMP --out NEW_FOLDER

DUMP is a Stack Exchange dump as `scripts/route_on_paper.py` reads it. NEW_FOLDER must not
exist and must lie outside the repository. Standard library only; nothing is fetched.

The cut is that script's own (`scan` and `cut` with its DEFAULTS), made in a temporary folder
under NEW_FOLDER that is removed again, since its files hold post ids. Of a post that is not
in the index this program's own pass reads the id and nothing else.

Printed and written: counts, shares and bytes only. No word, text, title, name or id. What
is fixed before the first count is in the task file, "Registered before the first count".
"""

from __future__ import annotations

import argparse
import contextlib
import heapq
import importlib.util
import io
import json
import math
import re
import sys
import tempfile
import time
from array import array
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from search_platform.core import tokenize  # noqa: E402

_spec = importlib.util.spec_from_file_location("warned_dictionary_route", REPO / "scripts" / "route_on_paper.py")
route = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(route)

read_rows = route.rows

WARNINGS = ("closed", "low")
BANDS = ("B1", "B2", "B3", "B4")
BAND_ONE_IN = (10000, 1000, 100)    # B1, B2, B3 hold at most N/these texts; B4 more than the last
KINDS = ("together", "apart")
PER_CELL = 1000
WALK = 200000
LAST_MONTH = "2024-03"
RECENT_FIRST = "2023-04"
COUNTS = ("words", "ordinary", "warned", "truth", "truth_file")

_TAG = re.compile(r"<(/?)([A-Za-z][A-Za-z0-9]*)\b[^>]*>")
_OUTER = frozenset(("p", "pre", "blockquote", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "table", "dl", "div"))


def blocks(body: str) -> list:
    """The outermost blocks of a body, in order."""
    out, depth, start = [], 0, 0
    for tag in _TAG.finditer(body):
        closing, name = tag.group(1), tag.group(2).lower()
        if name == "hr" and depth == 0:
            out.append(body[start:tag.start()])
            start = tag.end()
        elif name not in _OUTER:
            continue
        elif not closing:
            if depth == 0:
                out.append(body[start:tag.start()])
                start = tag.start()
            depth += 1
        elif depth:
            depth -= 1
            if depth == 0:
                out.append(body[start:tag.end()])
                start = tag.end()
    out.append(body[start:])
    return [block for block in out if block.strip()]


def passages_of(title: str, body: str) -> tuple:
    """The set of words of each passage, and the number of the text's words.
    The title's words count for every passage."""
    heading = tokenize(title)
    length = len(heading)
    heading = set(heading)
    out = []
    for block in blocks(body):
        words = tokenize(route.plain(block))
        length += len(words)
        if words:
            out.append(heading.union(words))
    if not out and heading:
        out.append(heading)
    return out, length


def made_cut(data: Path, out: Path, settings: dict) -> dict:
    """H0's cut, by H0's script. Its files hold ids, so they do not outlive this call."""
    with tempfile.TemporaryDirectory(dir=out) as folder, contextlib.redirect_stdout(io.StringIO()):
        # H0's script prints the sites' names; its counts are printed by this one.
        work = Path(folder)
        for site in route.sites_of(data):
            route.scan(data, work, site)
        route.cut(data, work, settings)
        return route.read_json(work / "cut.json")


def refuse_held_out(chosen: dict) -> None:
    index = {(site, number) for site, number, _ in chosen["texts"]}
    out = {tuple(key) for key in chosen["pool"]} | {tuple(source) for source, _ in chosen["pairs"]}
    if index & out:
        raise SystemExit("stop point: a held-out post stands in the index")


def indexed_rows(path: Path, wanted: dict):
    """The rows of the posts of the index. Of any other row only `Id` is looked at."""
    for row in read_rows(path):
        number = int(row["Id"])
        if number in wanted:
            yield number, row


class Smallest:
    """The `size` passages of least digest."""

    def __init__(self, size: int):
        self.size, self.heap = size, []

    def offer(self, mark: int, key: str, text: int, words: set, number_of) -> None:
        if len(self.heap) < self.size:
            heapq.heappush(self.heap, (-mark, key, text, array("I", map(number_of, words))))
        elif -mark > self.heap[0][0]:
            heapq.heapreplace(self.heap, (-mark, key, text, array("I", map(number_of, words))))

    def in_order(self) -> list:
        return [(key, text, words) for _, key, text, words in sorted(self.heap, reverse=True)]


class Collection:
    """The index in memory: words by number, each text's words and owner, the warned files."""

    def __init__(self, data: Path, chosen: dict, walk: int, tag: str = "s8t24"):
        refuse_held_out(chosen)
        self.tag = tag
        place = {owner: i for i, owner in enumerate(chosen["owners"])}
        wanted: dict = {}
        owners = []
        for text, (site, number, owner) in enumerate(chosen["texts"]):
            wanted.setdefault(site, {})[number] = text
            owners.append(place[owner])
        self.texts = len(owners)
        self.owners = len(place)
        self.owner_of = array("I", owners)
        self.vocabulary: dict = {}
        self.words: list = []
        self.held = array("I")
        self.file_words = [None] * self.texts
        self.passage_count = array("I", bytes(4 * self.texts))
        self.warned: dict = {warning: set() for warning in WARNINGS}
        self.passages: dict = {}             # of warned files only
        self.closed_month: dict = {}
        self.length_total = 0
        self.walks = {kind: Smallest(walk) for kind in KINDS}
        for site in route.sites_of(data):
            mine = wanted.get(site, {})
            seen = 0
            for number, row in indexed_rows(data / site / "Posts.xml", mine):
                self._add(site, number, mine[number], row)
                seen += 1
            if seen != len(mine):
                raise SystemExit("stop point: a post of the cut is not in the dump")
        if not self.closed_month:
            raise SystemExit("stop point: no post of the index has a ClosedDate")

    def _number(self, word: str) -> int:
        number = self.vocabulary.get(word)
        if number is None:
            number = self.vocabulary[word] = len(self.words)
            self.words.append(word)
            self.held.append(0)
        return number

    def _add(self, site: str, number: int, text: int, row: dict) -> None:
        if "Score" not in row:
            raise SystemExit("stop point: a post has no Score")
        title = row.get("Title", "") if row.get("PostTypeId") == "1" else ""
        body = row.get("Body", "")
        passages, length = passages_of(title, body)
        self.length_total += length
        every = set().union(*passages) if passages else set()
        numbers = array("I", map(self._number, every))
        for n in numbers:
            self.held[n] += 1
        self.file_words[text] = numbers
        self.passage_count[text] = len(passages)
        warned = []
        if "ClosedDate" in row:
            warned.append("closed")
            self.closed_month[text] = row["ClosedDate"][:7]
        if int(row["Score"]) < 0:
            warned.append("low")
        for warning in warned:
            self.warned[warning].add(text)
        if warned:
            self.passages[text] = [frozenset(map(self._number, p)) for p in passages]
        for at, passage in enumerate(passages):
            key = f"{site}:{number}:{at}"
            for kind, walked in self.walks.items():
                walked.offer(int(route.digest(f"{self.tag}:{kind}:{key}"), 16), key, text, passage, self._number)


def band(holding: int, texts: int) -> int:
    for at, one_in in enumerate(BAND_ONE_IN):
        if holding * one_in <= texts:
            return at
    return len(BAND_ONE_IN)


def draw(collection: Collection, per_cell: int, tag: str = "s8t24", sources: dict = None) -> dict:
    """{(kind, band): [(rarer word, other word), ...]} by the registered rule. `sources`, if
    given, takes for each pair the text of its first passage, in the same order."""
    held, words, texts = collection.held, collection.words, collection.texts
    drawn = {(kind, b): [] for kind in KINDS for b in range(len(BANDS))}
    seen = {cell: set() for cell in drawn}

    def ordered(key, numbers):
        return sorted(numbers, key=lambda n: route.digest(f"{tag}:word:{key}:{words[n]}"))

    def take(kind, b, first, second, text):
        if first is None or second is None or len(drawn[kind, b]) >= per_cell:
            return
        pair = frozenset((first, second))
        if pair not in seen[kind, b]:
            seen[kind, b].add(pair)
            drawn[kind, b].append((first, second))
            if sources is not None:
                sources.setdefault((kind, b), []).append(text)

    def unfilled(kind):
        return [b for b in range(len(BANDS)) if len(drawn[kind, b]) < per_cell]

    def of_band(numbers, b, without=()):
        return next((n for n in numbers if band(held[n], texts) == b and n not in without), None)

    def from_band(numbers, b, without):
        return next((n for n in numbers if band(held[n], texts) >= b and n not in without), None)

    for key, text, numbers in collection.walks["together"].in_order():
        wanted = unfilled("together")
        if not wanted:
            break
        line = ordered(key, numbers)
        for b in wanted:
            first = of_band(line, b)
            if first is not None:
                take("together", b, first, from_band(line, b, (first,)), text)

    walked = collection.walks["apart"].in_order()
    for (key, text, numbers), (other_key, other_text, others) in zip(walked[0::2], walked[1::2]):
        wanted = unfilled("apart")
        if not wanted:
            break
        if text == other_text:
            continue
        one, two = ordered(key, numbers), ordered(other_key, others)
        in_one, in_two = set(numbers), set(others)
        for b in wanted:
            take("apart", b, of_band(one, b, in_two), from_band(two, b, in_one), text)

    short = {f"{kind} {BANDS[b]}": len(found) for (kind, b), found in drawn.items() if len(found) < per_cell}
    if short:
        raise SystemExit(f"stop point: a band is not full: {short}")
    return drawn


def filter_bytes(words: int) -> int:
    """H0's card; a dictionary with no word counts nothing."""
    return (max(8, math.ceil(route.BITS_A_WORD * words)) + 7) // 8 if words else 0


def spread_of(values: list) -> dict:
    """Over the parts, or over the pairs: total, mean, median, 90th percentile, largest."""
    return {"total": sum(values), "mean": route.mean(values), "median": route.median(values),
            "p90": route.percentile90(values), "max": max(values)}


def months(first: str, last: str) -> list:
    year, month = int(first[:4]), int(first[5:7])
    out = []
    while f"{year:04d}-{month:02d}" <= last:
        out.append(f"{year:04d}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return out


def month_counts(collection: Collection, parts: int, span: list) -> dict:
    """For each part and month of `span`, the posts closed in it."""
    inside = set(span)
    held = Counter((collection.owner_of[t] % parts, m) for t, m in collection.closed_month.items() if m in inside)
    values = [0] * (parts * len(span) - len(held)) + list(held.values())
    out = spread_of(values)
    out["months"] = len(span)
    out["share_of_part_months_with_none"] = (len(values) - len(held)) / len(values)
    return out


def measure(collection: Collection, drawn: dict, parts: int) -> dict:
    """Every count of one number of parts."""
    owner_of, texts = collection.owner_of, collection.texts
    part_of = [owner_of[t] % parts for t in range(texts)]
    size = [len(word.encode("utf-8")) + 1 for word in collection.words]

    asked = {n for pairs in drawn.values() for pair in pairs for n in pair}
    holding = {n: set() for n in asked}
    for t, numbers in enumerate(collection.file_words):
        part = part_of[t]
        for n in asked.intersection(numbers):
            holding[n].add(part)

    def dictionaries(chosen_texts) -> tuple:
        """For each part, the filter's and the exact bytes of the dictionary of these texts."""
        by_part: list = [[] for _ in range(parts)]
        for t in chosen_texts:
            by_part[part_of[t]].append(t)
        filtered, exact, counted = [], [], []
        for mine in by_part:
            held: set = set()
            for t in mine:
                held.update(collection.file_words[t])
            filtered.append(filter_bytes(len(held)))
            exact.append(sum(map(size.__getitem__, held)))
            counted.append(len(held))
        return filtered, exact, counted

    filtered, exact, counted = dictionaries(range(texts))
    in_part = Counter(part_of)
    out: dict = {"parts": parts, "texts_in_a_part": spread_of([in_part[p] for p in range(parts)]),
                 "ordinary": {"words": spread_of(counted), "filter_bytes": spread_of(filtered),
                              "exact_bytes": spread_of(exact)}, "warnings": {}}
    for warning in WARNINGS:
        warned = sorted(collection.warned[warning])
        files, passages = [0] * parts, [0] * parts
        lists = {"file_filter_bytes": [0] * parts, "file_exact_bytes": [0] * parts,
                 "passage_exact_bytes": [0] * parts}
        warned_holding: dict = {n: set() for n in asked}
        for t in warned:
            part = part_of[t]
            files[part] += 1
            passages[part] += collection.passage_count[t]
            numbers = collection.file_words[t]
            lists["file_filter_bytes"][part] += filter_bytes(len(numbers))
            lists["file_exact_bytes"][part] += sum(map(size.__getitem__, numbers))
            lists["passage_exact_bytes"][part] += sum(sum(map(size.__getitem__, p)) for p in collection.passages[t])
            for n in asked.intersection(numbers):
                warned_holding[n].add(t)
        warned_parts = {p for p in range(parts) if files[p]}
        warned_in_parts = {n: {part_of[t] for t in found} for n, found in warned_holding.items()}
        filtered, exact, counted = dictionaries(warned)
        with_one = sorted(warned_parts)
        figures = {
            "files": spread_of(files), "passages": spread_of(passages), "parts_with_one": len(warned_parts),
            "warned": {"words": spread_of(counted), "filter_bytes": spread_of(filtered),
                       "exact_bytes": spread_of(exact),
                       "filter_bytes_median_where_one": route.median([filtered[p] for p in with_one] or [0]),
                       "exact_bytes_median_where_one": route.median([exact[p] for p in with_one] or [0])},
            "lists": {name: spread_of(values) for name, values in lists.items()},
            "cells": {},
        }
        for (kind, b), pairs in drawn.items():
            found = {name: [] for name in COUNTS}
            for x, y in pairs:
                words = holding[x] & holding[y]
                both = warned_holding[x] & warned_holding[y]
                sets = {"words": words, "ordinary": words & warned_parts,
                        "warned": warned_in_parts[x] & warned_in_parts[y],
                        "truth": {part_of[t] for t in both
                                  if any(x in p and y in p for p in collection.passages[t])},
                        "truth_file": {part_of[t] for t in both}}
                if not sets["truth"] <= sets["truth_file"] <= sets["warned"] <= sets["ordinary"] <= sets["words"]:
                    raise SystemExit("stop point: a bound lies below what it bounds")
                for name in COUNTS:
                    found[name].append(len(sets[name]))
            cell = {name: spread_of(values) for name, values in found.items()}
            ordinary = cell["ordinary"]["total"]
            cell["ruled_out_share"] = 1 - cell["warned"]["total"] / ordinary if ordinary else None
            cell["pairs"] = len(pairs)
            cell["pairs_with_truth"] = sum(1 for v in found["truth"] if v)
            figures["cells"][f"{kind} {BANDS[b]}"] = cell
        out["warnings"][warning] = figures
    first = min(collection.closed_month.values())
    out["closed_a_month"] = {"recent": month_counts(collection, parts, months(RECENT_FIRST, LAST_MONTH)),
                             "all": month_counts(collection, parts, months(first, LAST_MONTH))}
    return out


def _n(x) -> str:
    if x is None:
        return "-"
    return f"{x:,.0f}" if x == int(x) else f"{x:,.2f}"


def _percent(x) -> str:
    return "-" if x is None else f"{100 * x:.1f} %"


def render(results: dict) -> str:
    general, levels = results["general"], results["levels"]
    lines = ["### General", "", "| Figure | Value |", "| --- | --- |"]
    for name, value in general.items():
        lines.append(f"| {name.replace('_', ' ')} | {_n(value)} |")

    def table(title, heads, rows):
        lines.extend(["", f"### {title}", "", "| " + " | ".join(heads) + " |", "|" + " --- |" * len(heads)])
        lines.extend("| " + " | ".join(row) + " |" for row in rows)

    heads = ["Figure"] + [f"{level['parts']:,} parts" for level in levels]

    def per_level(name, value):
        return [name] + [value(level) for level in levels]

    def middle(f):
        return f"{_n(f['median'])} / {_n(f['p90'])} / {_n(f['max'])}"

    table("Parts and the ordinary dictionary", heads, [
        per_level("Texts in a part, median", lambda v: _n(v["texts_in_a_part"]["median"])),
        per_level("Words in the dictionary, median", lambda v: _n(v["ordinary"]["words"]["median"])),
        per_level("Filter bytes, median", lambda v: _n(v["ordinary"]["filter_bytes"]["median"])),
        per_level("Filter bytes, all parts", lambda v: _n(v["ordinary"]["filter_bytes"]["total"])),
        per_level("Exact bytes, median", lambda v: _n(v["ordinary"]["exact_bytes"]["median"])),
        per_level("Exact bytes, all parts", lambda v: _n(v["ordinary"]["exact_bytes"]["total"]))])
    for warning in WARNINGS:
        def at(key, sub, stat, warning=warning):
            return lambda v: _n(v["warnings"][warning][key][sub][stat])

        def of(key, warning=warning):
            return lambda v: v["warnings"][warning][key]

        table(f"Warning `{warning}`: files, passages and bytes", heads, [
            per_level("Files with it, all", lambda v: _n(of("files")(v)["total"])),
            per_level("Files with it in a part, median / p90 / largest", lambda v: middle(of("files")(v))),
            per_level("Passages with it, all", lambda v: _n(of("passages")(v)["total"])),
            per_level("Passages with it in a part, median / p90 / largest", lambda v: middle(of("passages")(v))),
            per_level("Parts with such a file", lambda v: _n(of("parts_with_one")(v))),
            per_level("Warned dictionary: words, median", at("warned", "words", "median")),
            per_level("filter bytes, median", at("warned", "filter_bytes", "median")),
            per_level("filter bytes, median where a part has one",
                      lambda v: _n(of("warned")(v)["filter_bytes_median_where_one"])),
            per_level("filter bytes, all parts", at("warned", "filter_bytes", "total")),
            per_level("exact bytes, median", at("warned", "exact_bytes", "median")),
            per_level("exact bytes, median where a part has one",
                      lambda v: _n(of("warned")(v)["exact_bytes_median_where_one"])),
            per_level("exact bytes, all parts", at("warned", "exact_bytes", "total")),
            per_level("A filter to each warned file, bytes, all", at("lists", "file_filter_bytes", "total")),
            per_level("A word list to each warned file, exact bytes, all", at("lists", "file_exact_bytes", "total")),
            per_level("A word list to each passage of them, exact bytes, all",
                      at("lists", "passage_exact_bytes", "total"))])
        for level in levels:
            rows = []
            for name, cell in level["warnings"][warning]["cells"].items():
                rows.append([name] + [f"{_n(cell[c]['total'])} ({_n(cell[c]['mean'])}; {_n(cell[c]['median'])})"
                                      for c in COUNTS]
                            + [_percent(cell["ruled_out_share"]), _n(cell["pairs_with_truth"])])
            table(f"Warning `{warning}`, {level['parts']:,} parts: candidates, total (mean; median) over the pairs",
                  ["Kind and band", *COUNTS, "ordinary ruled out by warned", "pairs with truth"], rows)
    for span in ("recent", "all"):
        def of(v, span=span):
            return v["closed_a_month"][span]

        table(f"Posts of a part closed in a month, {span}", heads, [
            per_level("Months", lambda v: _n(of(v)["months"])),
            per_level("Closed posts counted", lambda v: _n(of(v)["total"])),
            per_level("For a part and month, mean", lambda v: f"{of(v)['mean']:.4f}"),
            per_level("median / p90 / largest", lambda v: middle(of(v))),
            per_level("Share of parts and months with none",
                      lambda v: _percent(of(v)["share_of_part_months_with_none"]))])
    return "\n".join(lines) + "\n"


def run(data: Path, out: Path, settings: dict, per_cell: int = PER_CELL, walk: int = WALK) -> str:
    if REPO == out.resolve() or REPO in out.resolve().parents:
        raise SystemExit("the output folder must lie outside the repository")
    if not route.sites_of(data):
        raise SystemExit("no site folder with Posts.xml in the data folder")
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()

    def told(what):
        print(f"{what}: {time.monotonic() - started:.0f} s", file=sys.stderr, flush=True)

    chosen = made_cut(data, out, settings)
    told("cut")
    collection = Collection(data, chosen, walk)
    told("read")
    drawn = draw(collection, per_cell)
    told("draw")
    general = {
        "owners_seen": chosen["owners_seen"], "owners_eligible": chosen["owners_eligible"],
        "owners_drawn": collection.owners, "texts_in_the_index": collection.texts,
        "held_out_questions": len(chosen["pool"]), "duplicate_pairs": len(chosen["pairs"]),
        "duplicate_marks": chosen["pairs_marked"],
        "different_words": len(collection.words),
        "words_in_a_text_mean": round(collection.length_total / collection.texts, 1),
        "passages": sum(collection.passage_count), "pairs_in_each_cell": per_cell,
    }
    levels = []
    for parts in settings["parts"]:
        levels.append(measure(collection, drawn, parts))
        told(f"{parts} parts")
    results = {"general": general, "levels": levels}
    report = render(results)
    (out / "results.json").write_text(json.dumps(results), encoding="utf-8")
    (out / "report.md").write_text(report, encoding="utf-8")
    return report


def main(argv: list) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = run(args.data, args.out, dict(route.DEFAULTS))
    except Exception as error:
        # A message of an error can hold an id, a word or the data's folder: only its kind is told.
        raise SystemExit(f"failed: {type(error).__name__}") from None
    sys.stdout.write(report)


if __name__ == "__main__":
    main(sys.argv[1:])
