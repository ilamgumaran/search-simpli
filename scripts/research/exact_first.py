#!/usr/bin/env python3
"""HYP-12: alternates below exact matches, a first look on development parts (S8-T74).

    exact_first.py sieve --set NAME [--folder DIR | --judgments FILE] --out DIR
    exact_first.py index --set NAME --sieved DIR --work DIR
    exact_first.py learn --set NAME --sieved DIR --work DIR --tables DIR [--processes N]
    exact_first.py look  --set NAME --sieved DIR --work DIR --tables DIR
                         [--sources a,b,c,d] [--processes N] --out FILE
    exact_first.py sum   --looks FILE [FILE ...] --out FILE
    exact_first.py room  --set NAME --sieved DIR --work DIR

The page docs/vision/research-track/hyp-12-alternates-below-exact.md is the
specification: the rules R1, R2 and R3, the sources a to d, the measures and the
marks. NAME is `text`, `commerce` or `tamil`.

`sieve` is the fence. It copies a set without the questions and judgements of
every part but the one that HYP-8 named for choosing, by the digest of the
question's identifier alone. Every later step is given that copy and stops if it
holds one other question. There is no way to ask for another part.

`index` renders the passages and writes the Python reference's index. `learn`
writes the tables of the sources a, b and c for the words of the sieved questions
(the rows a table of the whole dictionary would hold for them), taught by the
passages alone. `look` works every setting on every question and writes figures
only. `sum` gives means, intervals and marks. `room`, written after the first
figures, says what R1 and R2 would give with a source that is never wrong.

A table of alternates is `<set>-<source>.tsv` in the tables' folder: UTF-8, one line
each of word, tab, alternate, tab, strength (0 to 1). Any source so named can be
given to `look`: a table made by another way is measured by the same program. A
line whose alternate is not one word of the analyser is counted and left out.

Today's list, the word groups, the digit rule, the feedback words, nDCG and the
interval are the functions of small_layer.py, unchanged; its judging commands are
never called. Every file is written outside the repository and never onto an
existing one. What `look` and `sum` write and print holds no text, word, id or
path of a set: counts, scores and digests of question ids only. The sieved copy,
the index and the tables hold a set's words and stay where they are written.
"""

from __future__ import annotations

import argparse
import csv
import heapq
import json
import math
import multiprocessing
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import small_layer as base  # noqa: E402

Refused = base.Refused
SETS = base.SETS
KS = (10, 50)
AT_MOST = (1, 3, 5)
PLACES = {10: (1, 2, 5), 50: (2, 5, 10)}
WEIGHTS = (0.1, 0.3, 0.5)
TAUGHT = ("a", "b", "c")            # the sources that `learn` writes
FEEDBACK = "d"
FEEDBACK_PASSAGES = 10
KEPT = 40                           # rows a word keeps in a table; the look leaves out the question's own
TOGETHER_FLOOR = 3
COMPANY_WIDTH, COMPANY_FLOOR = 4, 0.2
RM3_BAR = {"passages": 10, "words": 10, "old": 0.9}
RM3_GAIN = 0.0046                   # S8-T36, the choosing halves
TODAY = {"text": 0.6114, "commerce": 0.6728, "tamil": 0.6000}
MEASURES = ("recall", "ndcg")


# ---------------------------------------------------------------- the fence

def wanted(set_name: str, ident: str) -> bool:
    """Whether a question is of the part HYP-8 named for choosing."""
    return base.half_of(set_name, base.sha(ident)) == base.CHOOSING


def rows_kept(path: Path, target: Path, keep) -> list[int]:
    """Copy a tab-separated file with the rows `keep` takes: [kept, left out]."""
    counts = [0, 0]
    with path.open(encoding="utf-8", newline="") as handle, target.open("x", encoding="utf-8", newline="") as out:
        reader = csv.DictReader(handle, delimiter="\t")
        writer = csv.DictWriter(out, reader.fieldnames, delimiter="\t")
        writer.writeheader()
        for row in reader:
            if keep(row):
                writer.writerow(row)
                counts[0] += 1
            else:
                counts[1] += 1
    return counts


def sieve(set_name: str, folder: Path | None, judgments: Path | None, out: Path) -> dict:
    """Copy a set without the questions and judgements of every other part."""
    if out.exists():
        raise Refused("--out exists already.")
    if set_name == "text":
        data = json.loads((judgments or base.scorer.DEFAULT_JUDGMENTS).read_text(encoding="utf-8"))
        every = len(data["questions"])
        data["questions"] = [q for q in data["questions"] if wanted("text", q["id"])]
        kinds = Counter(q["kind"] for q in data["questions"])
        for kind, info in data["kinds"].items():
            info["questions"] = kinds[kind]
        out.mkdir(parents=True)
        base.write_new(out / "judgments.json", data)
        return {"questions": [len(data["questions"]), every - len(data["questions"])]}
    if folder is None:
        raise Refused(f"The set {set_name} needs its folder.")
    if set_name == "commerce":
        out.mkdir(parents=True)
        with (out / "product.csv").open("xb") as handle:
            handle.write((folder / "product.csv").read_bytes())
        return {name: rows_kept(folder / file, out / file, lambda row: wanted("commerce", row["query_id"]))
                for name, file in (("questions", "query.csv"), ("judgements", "label.csv"))}
    counts = {}
    out.mkdir(parents=True)
    for kind, name, key in (("corpus", "passages", None), ("queries", "questions", "_id"),
                            ("qrels", "judgements", "query-id")):
        every = base.public.read_rows(folder, kind)
        kept = every if key is None else [row for row in every if wanted("tamil", row[key])]
        base.write_new(out / f"{kind}-0.json", {"rows": [{"row": row} for row in kept]})
        counts[name] = [len(kept), len(every) - len(kept)]
    return counts


def questions_of(set_name: str, sieved: Path) -> tuple[dict, list]:
    """(files, questions) of a sieved copy; refused if it holds any other question."""
    text = set_name == "text"
    # the loader drops the second half of the commerce set, so what the copy holds is read here
    judged: list = []                   # the text set keeps its judgements with its questions
    if set_name == "commerce":
        with (sieved / "query.csv").open(encoding="utf-8", newline="") as handle:
            idents = [row["query_id"] for row in csv.DictReader(handle, delimiter="\t")]
        with (sieved / "label.csv").open(encoding="utf-8", newline="") as handle:
            judged = [row["query_id"] for row in csv.DictReader(handle, delimiter="\t")]
    elif text:
        idents = [q["id"] for q in json.loads((sieved / "judgments.json").read_text(encoding="utf-8"))["questions"]]
    else:
        idents = [row["_id"] for row in base.public.read_rows(sieved, "queries")]
        judged = [row["query-id"] for row in base.public.read_rows(sieved, "qrels")]
    if not idents or not all(wanted(set_name, ident) for ident in idents):
        raise Refused("The copy holds a question of another part, or none.")
    if not all(wanted(set_name, ident) for ident in judged):
        raise Refused("The copy holds a judgement of another part.")
    files, questions = base.load_questions(set_name, None if text else sieved,
                                           sieved / "judgments.json" if text else None)
    if len(questions) != len(idents) or any(base.half_of(set_name, q.q) != base.CHOOSING for q in questions):
        raise Refused("The copy holds a question of another part.")
    return files, sorted(questions, key=lambda q: q.q)


# ---------------------------------------------------------------- the sources

def common_limit(count: int) -> float:
    return max(10, count / 10)


def strongest(rows: list[tuple[str, float]], model, most: int = KEPT) -> list[tuple[str, float]]:
    """Strongest first; on a tie the one in most passages, then the smaller by bytes."""
    rows = [(t, round(s, 6)) for t, s in rows]
    return sorted((r for r in rows if r[1] > 0.0),
                  key=lambda r: (-r[1], -model.df[r[0]], r[0].encode("utf-8")))[:most]


def texts_by_word(model) -> dict[str, set[int]]:
    """{word: the different texts that hold it}."""
    out: dict[str, set[int]] = {}
    for word, held in model.post.items():
        out[word] = {model.text_of[at] for at, _f in held}
    return out


def together(model, words) -> dict[str, list]:
    """Source a: NPMI over the different texts, at least 3 of them in common."""
    held = texts_by_word(model)
    count = len(model.lowest)
    common = common_limit(count)
    out = {}
    for q in words:
        mine = held.get(q, ())
        if len(mine) < TOGETHER_FLOOR:
            continue
        both: Counter = Counter()
        for text in mine:
            both.update(model.terms[model.lowest[text]].keys())
        rows = []
        for t, n in both.items():
            d = len(held[t])
            if t == q or n < TOGETHER_FLOOR or d > common:
                continue
            if n * count > len(mine) * d:
                rows.append((t, min(1.0, math.log(n * count / (len(mine) * d)) / math.log(count / n))))
        out[q] = strongest(rows, model)
    return out


def company(model, words) -> dict[str, list]:
    """Source b: the cosine of two words' lists of neighbours, by HYP-8's candidate B
    (4 places, PPMI), at least 2 neighbours in common and a cosine of 0.2."""
    view = base.ordered_of(model)
    held_by: dict[str, list] = {}
    for text, tokens in enumerate(view.tokens):
        for word in set(tokens):
            held_by.setdefault(word, []).append(text)
    names = sorted(held_by, key=lambda w: w.encode("utf-8"))
    rank = {word: n for n, word in enumerate(names)}
    common = common_limit(view.file_count)
    listed = {rank[w] for w in names if base.B_MIN_FILES <= view.count_files(held_by[w]) <= common}
    counts, span = base.context_counts(view, COMPANY_WIDTH, listed, rank)
    table, _skipped = base.cut_table(counts, span)
    del counts
    vectors = base.weighed(table, "ppmi")
    holders: dict[int, list] = {}
    norms = {}
    for u, vector in vectors.items():
        norms[u] = math.sqrt(math.fsum(v * v for _c, v in vector))
        for code, value in vector:
            holders.setdefault(code, []).append((u, value))
    out = {}
    for q in words:
        u = rank.get(q)
        if u not in vectors:
            continue
        dot: dict[int, float] = {}
        shared: Counter = Counter()
        for code, value in vectors[u]:
            for v, other in holders[code]:
                dot[v] = dot.get(v, 0.0) + value * other
                shared[v] += 1
        rows = [(names[v], min(1.0, d / (norms[u] * norms[v]))) for v, d in dot.items()
                if v != u and shared[v] >= 2]
        out[q] = strongest([r for r in rows if r[1] >= COMPANY_FLOOR], model)
    return out


def wrong_letters(a: list[str], b: list[str], most: int) -> int:
    """Letters wrong, missing or added between two words; `most` + 1 where more."""
    if abs(len(a) - len(b)) > most:
        return most + 1
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        before, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            before, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, before + (x != y))
        if min(row) > most:
            return most + 1
    return min(row[-1], most + 1)


def likeness(a: list[str], b: list[str]) -> float:
    """Source c for two words as letters: 0 where neither rule joins them."""
    longer, shorter = max(len(a), len(b)), min(len(a), len(b))
    same = 0
    while same < shorter and a[same] == b[same]:
        same += 1
    best = 0.0
    if same >= base.C_LEAST and 10 * same >= base.C_SHARE_TENTHS * shorter:
        best = same / longer
    most = 0 if shorter < 4 else 1 if shorter < 8 else 2
    if most and same >= 1:
        wrong = wrong_letters(a, b, most)
        if wrong <= most:
            best = max(best, 1.0 - wrong / longer)
    return best


def forms(model, words) -> dict[str, list]:
    """Source c, over the dictionary. What today's ranking joins already is left out
    where the question is known, in `alternates_of`."""
    by_first: dict[str, list] = {}
    for word in sorted(model.post):
        if not base.has_digit(word):
            cut = base.letters(word)
            by_first.setdefault(cut[0], []).append((word, cut))
    out = {}
    for q in words:
        mine = base.letters(q)
        out[q] = strongest([(t, likeness(mine, cut)) for t, cut in by_first.get(mine[0], ()) if t != q], model)
    return out


def write_table(path: Path, table: dict[str, list]) -> dict:
    lines = [f"{word}\t{t}\t{strength:.6f}\n" for word in sorted(table, key=lambda w: w.encode("utf-8"))
             for t, strength in table[word]]
    text = "".join(lines)
    with path.open("x", encoding="utf-8", newline="") as handle:
        handle.write(text)
    return {"words": sum(1 for rows in table.values() if rows), "lines": len(lines), "sha256": base.sha(text)}


def read_table(path: Path) -> tuple[dict[str, list], dict]:
    """({word: [(alternate, strength)] strongest first as `strongest` has it without
    the counts}, counts). Refused where a line is not of the format."""
    text = path.read_text(encoding="utf-8")
    table: dict[str, dict] = {}
    left_out = 0
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for number, line in enumerate(lines, 1):
        fields = line.split("\t")
        try:
            word, t, strength = fields
            value = float(strength)
        except ValueError:
            raise Refused(f"Line {number} of a table is not word, tab, alternate, tab, strength.") from None
        if not word or not t or not 0.0 <= value <= 1.0:
            raise Refused(f"Line {number} of a table has an empty word or a strength outside 0 to 1.")
        if base.core.tokenize(word) != [word] or base.core.tokenize(t) != [t] or word == t or not value:
            left_out += 1
            continue
        held = table.setdefault(word, {})
        if t in held:
            raise Refused(f"Line {number} of a table gives a pair a second time.")
        held[t] = value
    return ({word: list(held.items()) for word, held in table.items()},
            {"lines": len(lines), "left_out": left_out, "sha256": base.sha(text)})


# ---------------------------------------------------------------- the widened question

class Asked:
    """One question on one set: E, and what the sources need of it."""

    def __init__(self, model, text: str):
        self.model = model
        self.today = model.today(text)
        self.words = self.today.words
        self.groups = self.today.groups
        self.own = base.own_members(model, self.today)
        self.blocked = base.blocked_of(model, self.today, set())
        self.holds = {w: model.held_in_text(w, self.groups) | model.held_in_title(w, self.groups)
                      for w in self.words}
        self.lists = {m for w in self.words for m, _ in model.members(w, self.groups) if m in model.post}
        self.parts: dict[str, dict] = {}

    def part(self, t: str) -> dict[int, float]:
        if t not in self.parts:
            self.parts[t] = self.model.part(t, {})
        return self.parts[t]


def alternates_of(asked: Asked, table: dict[str, list], most: int) -> dict[str, list[str]]:
    """{word of the question: its alternates, at most `most`}."""
    model, out = asked.model, {}
    for word in asked.words:
        if base.has_digit(word):
            continue
        rows = [(t, s) for t, s in table.get(word, ()) if t not in asked.own and t in model.post]
        taken = [t for t, _s in strongest(rows, model, most)]
        if taken:
            out[word] = taken
    return out


def extras_of(asked: Asked, alternates: dict[str, list[str]]) -> dict[int, float]:
    """A(D) for every passage with one above 0: over the words D lacks, the word's
    weight times the best alternate's part."""
    model, out = asked.model, {}
    for word, taken in alternates.items():
        df = model.count_of(word, asked.groups) or max(model.df[t] for t in taken)
        weight = base.idf(model.n, df)
        best: dict[int, float] = {}
        for t in taken:
            for at, part in asked.part(t).items():
                if part > best.get(at, 0.0):
                    best[at] = part
        for at, part in best.items():
            if at not in asked.holds[word] and at not in asked.blocked:
                out[at] = out.get(at, 0.0) + weight * part
    return out


def feedback_extras(asked: Asked, most: int) -> tuple[dict[int, float], list[str]]:
    """Source d: (A(D), the words added)."""
    model, today = asked.model, asked.today
    if not today.order:
        return {}, []
    found = [(t, v) for t, v in base.feedback(model, today, FEEDBACK_PASSAGES, len(model.post)) if t not in asked.own]
    found = found[:most * len(asked.words)]
    total = math.fsum(v for _t, v in found)
    out: dict[int, float] = {}
    for t, value in found:
        weight = len(asked.words) * value / total * base.idf(model.n, model.df[t])
        for at, part in asked.part(t).items():
            if at not in asked.blocked:
                out[at] = out.get(at, 0.0) + weight * part
    return out, [t for t, _v in found]


# ---------------------------------------------------------------- the rules

class Lists:
    """The rules' pages for one question and one A(D). `order`, `scores`: E."""

    def __init__(self, order: list[int], scores: dict, ids: list[str], extra: dict[int, float]):
        self.order, self.scores, self.ids = order, scores, ids
        self.extra = {at: v for at, v in extra.items() if v > 0.0}
        self.pos = {at: n for n, at in enumerate(order)}
        self.new = heapq.nsmallest(max(KS), (at for at in self.extra if at not in self.pos),
                                   key=lambda i: (-self.extra[i], ids[i]))

    def joined(self, k: int) -> list[int]:
        page = self.order[:k]
        return page + self.new[:k - len(page)]

    def places_kept(self, k: int, m: int) -> list[int]:
        first = self.order[:k - m]
        new = self.new[:max(m, k - len(self.order))]
        rest = self.order[len(first):k - len(new)]
        return first + rest + new

    def widened(self, k: int, w: float, ceiling: bool) -> list[int]:
        """`w` is above 0."""
        def key(at):
            return (-(self.scores[at] + w * self.extra.get(at, 0.0)), 0, self.pos[at], "")

        first = heapq.nsmallest(k, self.order, key=key)
        if ceiling:
            return first + self.new[:k - len(first)]
        pool = [(key(at), at) for at in first]
        pool += [((-(w * self.extra[at]), 1, 0, self.ids[at]), at) for at in self.new[:k]]
        return [at for _key, at in sorted(pool)[:k]]


def rules(k: int) -> list[dict]:
    return ([{"rule": "R1"}] + [{"rule": "R2", "m": m} for m in PLACES[k]]
            + [{"rule": "R3", "w": w, "ceiling": c} for c in (True, False) for w in WEIGHTS])


def page_of(lists: Lists, k: int, rule: dict) -> list[int]:
    if rule["rule"] == "R1":
        return lists.joined(k)
    if rule["rule"] == "R2":
        return lists.places_kept(k, rule["m"])
    return lists.widened(k, rule["w"], rule["ceiling"])


def settings(sources, k: int) -> list[dict]:
    """Every setting at one k, in the order of the page."""
    return [{"source": s, "L": most, **rule} for s in sources for most in AT_MOST for rule in rules(k)]


# ---------------------------------------------------------------- one question

def figures(page: list[int], before: list[int], extra: dict, worth: dict, judged: set, k: int) -> list:
    """[recall, nDCG at 10 or None, right passages entering by an alternate, right
    passages leaving, passages nobody judged]."""
    held, was = set(page), set(before)
    right = sum(1 for at in page if at in worth)
    return [right / len(worth), base.ndcg(page, worth) if k == base.TOP else None,
            sum(1 for at in held - was if at in worth and extra.get(at, 0.0) > 0.0),
            sum(1 for at in was - held if at in worth), sum(1 for at in page if at not in judged)]


def look_question(model, question, tables: dict, sources) -> dict:
    asked = Asked(model, question.text)
    today, worth, judged = asked.today, question.worth, question.judged
    before = {k: today.order[:k] for k in KS}
    out = {"q": question.q, "answered": bool(worth), "length": len(today.order), "words": len(asked.words),
           "lists": len(asked.lists), "rows": {}, "cost": {}, "only_alternates": {}, "alternates": {}}
    if worth:
        out["today"] = {k: figures(before[k], before[k], {}, worth, judged, k)[:2]
                        + [sum(1 for at in before[k] if at not in judged)] for k in KS}
        bar = {k: base.rm3_top(model, today, RM3_BAR["passages"], RM3_BAR["words"], RM3_BAR["old"],
                               base.MARK_VARIANT, {}, k) for k in KS}
        out["rm3"] = {k: figures(bar[k], before[k], {at: 1.0 for at in bar[k]}, worth, judged, k) for k in KS}
    rows: dict[int, list] = {k: [] for k in KS}
    for source in sources:
        for most in AT_MOST:
            if source == FEEDBACK:
                extra, added = feedback_extras(asked, most)
                reached = {at for t in added for at in asked.part(t)}
            else:
                alternates = alternates_of(asked, tables[source], most)
                extra = extras_of(asked, alternates)
                added = sorted({t for taken in alternates.values() for t in taken})
                reached = {at for t in added for at in asked.part(t)}
            lists = Lists(today.order, today.scores, model.ids, extra)
            name = f"{source}|{most}"
            out["cost"][name] = [len(asked.lists | set(added)), len(reached.union(today.order))]
            out["alternates"][name] = len(added)
            out["only_alternates"][name] = int(not today.order and bool(lists.new))
            if worth:
                for k in KS:
                    for rule in rules(k):
                        rows[k].append(figures(page_of(lists, k, rule), before[k], extra, worth, judged, k))
    out["rows"] = rows
    return out


_SHARED: dict = {}


def _one(at: int) -> dict:
    s = _SHARED
    question = s["questions"][at]
    question.mark(s["marks"])
    return look_question(s["model"], question, s["tables"], s["sources"])


def look(model, questions: list, tables: dict, sources, processes: int = 1) -> list[dict]:
    _SHARED.update(model=model, questions=questions, tables=tables, sources=sources, marks=base.judge_rows(model))
    try:
        if processes <= 1:
            return [_one(n) for n in range(len(questions))]
        with multiprocessing.get_context("fork").Pool(processes) as pool:
            return pool.map(_one, range(len(questions)), chunksize=1)
    finally:
        _SHARED.clear()


def room(model, questions: list) -> dict:
    """What R1 and R2 give with a source that is never wrong: its new passages are
    the right ones that E lacks, and no other. No source can do better under them."""
    marks = base.judge_rows(model)
    names = {k: [r for r in rules(k) if r["rule"] != "R3"] for k in KS}
    gains: dict = {k: [[] for _ in names[k]] for k in KS}
    lacking = right = questions_lacking = 0
    for question in questions:
        question.mark(marks)
        worth = question.worth
        if not worth:
            continue
        today = model.today(question.text)
        lists = Lists(today.order, today.scores, model.ids, {at: 1.0 for at in worth if at not in today.pos})
        right += len(worth)
        lacking += len(lists.extra)
        questions_lacking += bool(lists.extra)
        for k in KS:
            before = figures(today.order[:k], [], {}, worth, set(), k)[0]
            for n, rule in enumerate(names[k]):
                gains[k][n].append(figures(page_of(lists, k, rule), [], {}, worth, set(), k)[0] - before)
    return {"right_passages": right, "not_in_E": lacking, "questions_with_one_not_in_E": questions_lacking,
            "recall": {str(k): {"R1" if "m" not in rule else f"R2 m {rule['m']}":
                                [math.fsum(held) / len(held), sum(1 for v in held if v > 0), sum(1 for v in held if v < 0)]
                                for rule, held in zip(names[k], gains[k])} for k in KS}}


# ---------------------------------------------------------------- the sum

def moved(rows: list[tuple[dict, list]]) -> dict:
    """Over (record, its figures): questions, those with a right passage entering or
    leaving, the passages, and the mean recall."""
    return {"questions": len(rows), "enters": sum(1 for _r, f in rows if f[2]), "leaves": sum(1 for _r, f in rows if f[3]),
            "passages_in": sum(f[2] for _r, f in rows), "passages_out": sum(f[3] for _r, f in rows)}


def summed(records: dict[str, list], figures_of, k: int) -> dict:
    """One setting at one k. `figures_of(record)` gives its figures."""
    kept = {name: [r for r in held if r["answered"]] for name, held in records.items()}
    key = str(k)
    recall = {n: [figures_of(r)[0] - r["today"][key][0] for r in held] for n, held in kept.items()}
    pairs = [(r, figures_of(r)) for held in kept.values() for r in held]
    out = {"recall": base.interval(recall), **moved(pairs),
           "enters_by_set": {n: moved([(r, figures_of(r)) for r in held])["enters"] for n, held in kept.items()},
           "leaves_by_set": {n: moved([(r, figures_of(r)) for r in held])["leaves"] for n, held in kept.items()},
           "unjudged": sum(f[4] for _r, f in pairs) - sum(r["today"][key][2] for r, _f in pairs)}
    if k == base.TOP:
        out["ndcg"] = base.interval({n: [figures_of(r)[1] - r["today"][key][1] for r in held]
                                     for n, held in kept.items()})
    for name, test in (("short", lambda r: r["length"] < k), ("none", lambda r: r["length"] == 0)):
        part = [(r, f) for r, f in pairs if test(r)]
        gains = [f[0] - r["today"][key][0] for r, f in part]
        out[name] = {**moved(part), "recall": math.fsum(gains) / len(gains) if gains else None}
    return out


def marks(setting: dict, row: dict, rival: dict | None, k: int) -> dict:
    """What would count as worth a judging run, by the page. `rival`: source d under
    the same rule and L (None for d itself)."""
    recall = row["recall"]
    kept = {"recall": recall["mean"] >= 0.01 and recall["low"] > 0.0,
            "no_set_falls": min(recall["by_set"].values()) >= -0.005,
            "ndcg": k != base.TOP or row["ndcg"]["mean"] >= -0.005,
            "leaves": 2 * row["leaves"] <= row["enters"],
            "above_feedback": rival is None or recall["mean"] > rival["recall"]["mean"]}
    second = (setting["rule"] == "R1" and row["short"]["recall"] is not None
              and row["short"]["recall"] >= 0.05 and row["short"]["enters"] >= 10)
    return {**kept, "worth": all(kept.values()) or second, "second_way": second}


def _summed_task(task):
    k, n = task
    records = _SHARED["records"]
    if n is None:
        return summed(records, lambda r: r["rm3"][str(k)], k)
    return summed(records, lambda r: r["rows"][str(k)][n], k)


def spread(values: list) -> dict:
    return base.spread(values)


def summarise(looks: list[dict], processes: int = 1) -> dict:
    sources = looks[0]["sources"]
    if any(one["sources"] != sources for one in looks) or len({one["set"] for one in looks}) != len(looks):
        raise Refused("The looks are not of different sets with the same sources.")
    if any(base.half_of(one["set"], r["q"]) != base.CHOOSING for one in looks for r in one["records"]):
        raise Refused("A look holds a record of another part.")
    records = {one["set"]: one["records"] for one in looks}
    out: dict = {"sources": sources, "sets": {}, "every": {}, "rm3": {}, "cost": {}}
    for name, held in records.items():
        answered = [r for r in held if r["answered"]]
        out["sets"][name] = {
            "questions": len(held), "answered": len(answered),
            "today_ndcg10": math.fsum(r["today"]["10"][1] for r in answered) / len(answered),
            "today_recall": {str(k): math.fsum(r["today"][str(k)][0] for r in answered) / len(answered) for k in KS},
            "length": spread([r["length"] for r in answered]),
            "shorter": {str(k): sum(1 for r in answered if r["length"] < k) for k in KS},
            "none": sum(1 for r in answered if r["length"] == 0),
            "unanswered_only_by_alternates": {key: sum(r["only_alternates"][key] for r in held if not r["answered"])
                                              for key in held[0]["only_alternates"]}}
        out["cost"][name] = {"today": {"lists": spread([r["lists"] for r in held]),
                                       "passages": spread([r["length"] for r in held])},
                             **{key: {"lists": spread([r["cost"][key][0] for r in held]),
                                      "passages": spread([r["cost"][key][1] for r in held]),
                                      "alternates": spread([r["alternates"][key] for r in held])}
                                for key in held[0]["cost"]}}
    tasks = [(k, n) for k in KS for n in [None, *range(len(settings(sources, k)))]]
    _SHARED.update(records=records)
    try:
        if processes <= 1:
            made = [_summed_task(t) for t in tasks]
        else:
            with multiprocessing.get_context("fork").Pool(processes) as pool:
                made = pool.map(_summed_task, tasks, chunksize=1)
    finally:
        _SHARED.clear()
    held = dict(zip(tasks, made))
    for k in KS:
        listed = settings(sources, k)
        out["rm3"][str(k)] = held[k, None]
        rival = {json.dumps({**s, "source": None}, sort_keys=True): held[k, n]
                 for n, s in enumerate(listed) if s["source"] == FEEDBACK}
        out["every"][str(k)] = [
            {"setting": s, **held[k, n],
             "marks": marks(s, held[k, n], None if s["source"] == FEEDBACK
                            else rival.get(json.dumps({**s, "source": None}, sort_keys=True)), k)}
            for n, s in enumerate(listed)]
    if set(records) == set(SETS):
        out["checks"] = {"today": all(abs(out["sets"][n]["today_ndcg10"] - TODAY[n]) < 0.00006 for n in SETS),
                         "rm3": abs(out["rm3"]["10"]["ndcg"]["mean"] - RM3_GAIN) < 0.00006}
    return out


def line_of(setting: dict) -> str:
    rest = {"R1": "", "R2": f" m {setting.get('m')}",
            "R3": f" w {setting.get('w')}{' ceiling' if setting.get('ceiling') else ''}"}[setting["rule"]]
    return f"{setting['source']} L {setting['L']} {setting['rule']}{rest}"


def print_sum(value: dict) -> None:
    print(json.dumps({"sets": value["sets"], "checks": value.get("checks")}, sort_keys=True))
    print("cost", json.dumps(value["cost"], sort_keys=True))
    for k in KS:
        rows = [("RM3 of HYP-8", value["rm3"][str(k)], None)]
        rows += [(line_of(r["setting"]), r, r["marks"]["worth"]) for r in value["every"][str(k)]]
        for name, r, worth in rows:
            recall, short, none = r["recall"], r["short"], r["none"]
            ndcg = f" ndcg {r['ndcg']['mean']:+.4f} ({r['ndcg']['low']:+.4f} {r['ndcg']['high']:+.4f})" if k == 10 else ""
            sets = " ".join(f"{n[0]} {v:+.4f}" for n, v in recall["by_set"].items())
            print(f"k {k} | {name} | {recall['mean']:+.4f} ({recall['low']:+.4f} {recall['high']:+.4f}) {sets}{ndcg} | "
                  f"in {r['enters']}/{r['passages_in']} out {r['leaves']}/{r['passages_out']} | "
                  f"short {short['questions']} in {short['enters']}/{short['passages_in']} "
                  f"out {short['leaves']}/{short['passages_out']} "
                  f"{'' if short['recall'] is None else format(short['recall'], '+.4f')} | "
                  f"none {none['questions']} in {none['enters']}/{none['passages_in']} | unjudged {r['unjudged']:+d}"
                  f"{'' if worth is None else ' | WORTH' if worth else ''}")


# ---------------------------------------------------------------- the command

def parser() -> argparse.ArgumentParser:
    top = base.public.Parser(description="HYP-12: alternates below exact matches.", allow_abbrev=False)
    subs = top.add_subparsers(dest="command", required=True)
    for command in ("sieve", "index", "learn", "look", "sum", "room"):
        sub = subs.add_parser(command, allow_abbrev=False)
        if command in ("learn", "look", "sum"):
            sub.add_argument("--processes", type=int, default=1)
        if command in ("sieve", "look", "sum"):
            sub.add_argument("--out", type=Path, required=True)
        if command == "sum":
            sub.add_argument("--looks", type=Path, nargs="+", required=True)
            continue
        sub.add_argument("--set", required=True, choices=SETS, dest="one")
        if command == "sieve":
            sub.add_argument("--folder", type=Path)
            sub.add_argument("--judgments", type=Path)
            continue
        sub.add_argument("--sieved", type=Path, required=True)
        sub.add_argument("--work", type=Path, required=True)
        if command in ("learn", "look"):
            sub.add_argument("--tables", type=Path, required=True)
        if command == "look":
            sub.add_argument("--sources", default="a,b,c,d")
    return top


def run_command(args) -> None:
    began = time.time()
    writing = [p.resolve() for p in (getattr(args, name, None) for name in ("out", "work", "tables")) if p is not None]
    folders = [p.resolve() for p in (getattr(args, name, None) for name in ("folder", "sieved")) if p is not None]
    base.check_places(writing, folders)
    if args.command in ("look", "sum") and args.out.exists():
        raise Refused("--out exists already.")
    if args.command == "sieve":
        print(args.one, json.dumps(sieve(args.one, args.folder, args.judgments, args.out), sort_keys=True))
    elif args.command == "sum":
        value = summarise([json.loads(p.read_text(encoding="utf-8")) for p in args.looks], args.processes)
        digest = base.write_new(args.out, value)
        print_sum(value)
        print(f"sha256 {digest}")
    elif args.command == "index":
        questions_of(args.one, args.sieved)
        text = args.one == "text"
        print(args.one, json.dumps(base.prepare(args.one, None if text else args.sieved, args.work,
                                                args.sieved / "judgments.json" if text else None), sort_keys=True))
    else:
        _files, questions = questions_of(args.one, args.sieved)
        _index, model = base.load_model(args.work, args.one)
        if args.command == "room":
            print(args.one, json.dumps(room(model, questions), sort_keys=True))
            return
        if args.command == "learn":
            words = sorted({w for q in questions for w in base.core.tokenize(q.text) if not base.has_digit(w)})
            args.tables.mkdir(parents=True, exist_ok=True)
            for source, make in zip(TAUGHT, (together, company, forms)):
                step = time.time()
                made = write_table(args.tables / f"{args.one}-{source}.tsv", make(model, words))
                print(args.one, source, json.dumps({**made, "asked": len(words)}, sort_keys=True),
                      f"{time.time() - step:.0f} s", flush=True)
        else:
            sources = args.sources.split(",")
            if len(set(sources)) != len(sources) or not all(sources):
                raise Refused("--sources names a source twice, or none.")
            read = {s: read_table(args.tables / f"{args.one}-{s}.tsv") for s in sources if s != FEEDBACK}
            records = look(model, questions, {s: t for s, (t, _c) in read.items()}, sources, args.processes)
            value = {"set": args.one, "sources": sources, "tables": {s: c for s, (_t, c) in read.items()},
                     "records": records}
            print(args.one, json.dumps({"questions": len(records), "tables": value["tables"]}, sort_keys=True))
            print(f"sha256 {base.write_new(args.out, value)}")
    print(f"{time.time() - began:.0f} s")


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        run_command(args)
    except (Refused, base.lists.Refused) as refusal:
        print(f"exact_first: {refusal}", file=sys.stderr)
        return 1
    except Exception as error:      # a message or a traceback's lines could show a set's text
        where, trace = [], error.__traceback__
        while trace is not None:
            where.append(f"{trace.tb_frame.f_code.co_name}:{trace.tb_lineno}")
            trace = trace.tb_next
        print(f"exact_first: failed ({type(error).__name__} at {' '.join(where)}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
