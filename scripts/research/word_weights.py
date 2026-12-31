#!/usr/bin/env python3
"""HYP-9: what the small words of a question should weigh (S8-T51).

    word_weights.py --set DIR --out FOLDER
    word_weights.py --set DIR --out FOLDER --judging-run --factor F --frozen-commit HEX
    word_weights.py --set DIR --check-set

The page docs/vision/research-track/hyp-9-how-words-weigh.md is the
specification. DIR is a set's folder in the form of research/sets/README.md:
it holds `writer-a/` and `writer-b/`, each with `files/` and `questions.json`;
nothing else in it is read. Today's parts are `Model` of small_layer.py over the
Python reference's index of each writer's files. FOLDER lies outside the
repository and the set, and no file is ever written onto an existing one.

Without `--judging-run` the program ranks the tuning half only: it shows the
checks that come before anything counts, the figures of the nine factors and the
chosen one, and writes `hyp9-tuning.json`. With it, it needs the chosen factor
and the commit of the frozen set, refuses if `hyp9-judging.json` is there or if
the set's digests are not those of the `hyp9-tuning.json` in FOLDER, writes
that record (the marks and the verdict) before anything is printed, and then
`hyp9-shown.json` (what the page shows and never judges). Of the judging half
only counts and totals are printed or written.

`--check-set` is for the task that freezes a set, never for a trial's run: it reads both parts with their
marks, writes nothing, and prints yes or no with a count of faults by sort.

Places where the page leaves something open are marked OPEN(n) and listed in the
task file's Report.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _folder in (ROOT / "src", ROOT / "scripts", ROOT / "scripts" / "research"):
    sys.path.insert(0, str(_folder))

import small_layer as base  # noqa: E402
from search_platform import core  # noqa: E402

Refused = base.Refused

# The page's list, byte order, and its digest (checked on every run).
LISTED_TEXT = (
    "a about am an and are as at be been but by can could did do does find for from "
    "get got had has have how i if in into is it its many me much my of on or our "
    "should show so tell than that the their them then there these they this those to "
    "us was we were what when where which who whom whose why will with would you your")
LISTED_SHA = "823bea7e2baee074e722f1d7651ce09ca452fef4238c6dc1246a77468a9bb7e2"
LISTED = frozenset(LISTED_TEXT.split())
ALL_80 = base.L80

FACTORS = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
TOP = 10
SEED, DRAWS, PLACE = 9, 10000, 250      # the 250th value from either end
EPS = 1e-12
WRITERS = ("writer-a", "writer-b")
ORDINARY = ("same-words", "other-words", "about", "two-places", "number", "by-name")
OPPOSITIONS = ("denial", "time", "amount", "direction")
TUNING, JUDGING = "tuning", "judging"
TUNING_RECORD, JUDGING_RECORD, SHOWN_RECORD = "hyp9-tuning.json", "hyp9-judging.json", "hyp9-shown.json"


def check_list():
    digest = hashlib.sha256(" ".join(sorted(LISTED, key=lambda w: w.encode("utf-8"))).encode("utf-8")).hexdigest()
    if len(LISTED) != 74 or digest != LISTED_SHA:
        raise Refused("The list of small words is not the registered one.")


# ---------------------------------------------------------------- the set

class Question:
    """One question. `answers` is None where its marks have not been read."""

    def __init__(self, writer, ident, kind, pair, opposition, text, half, answers):
        self.set, self.id, self.kind, self.pair, self.opposition = writer, ident, kind, pair, opposition
        self.text, self.half, self.answers = text, half, answers

    @property
    def ordinary(self):
        return self.kind in ORDINARY

    @property
    def answered(self):
        return bool(self.answers)


class Part:
    """One writer's library: its index, the model over it, its questions."""

    def __init__(self, name, files: Path):
        self.name, self.files = name, files
        self.questions_sha256 = None
        self.index = core.build_index(files)
        self.model = base.Model(self.index["chunks"])
        self.questions: list[Question] = []

    def right(self, answers) -> list[set[int]]:
        """For each marked place, the passages of its file that hold a marked line."""
        out = []
        for place in answers:
            out.append({at for at, c in enumerate(self.model.chunks)
                        if c["path"] == place["path"] and c["start_line"] <= place["end_line"]
                        and c["end_line"] >= place["start_line"]})
        return out

    def right_all(self, question) -> set[int]:
        return set().union(*self.right(question.answers)) if question.answers else set()


def _answers_ok(answers) -> bool:
    return isinstance(answers, list) and all(
        isinstance(a, dict) and isinstance(a.get("path"), str) and type(a.get("start_line")) is int
        and type(a.get("end_line")) is int and 1 <= a["start_line"] <= a["end_line"] for a in answers)


def unit_of(row: dict) -> tuple[tuple, str]:
    """(the group a unit is split in, the unit's id). A unit is one question, or one pair whole."""
    if row["kind"] == "pair":
        return ("pair", row.get("opposition")), row["pair"]
    if row["kind"] == "one-sided":
        return ("one-sided",), row["pair"]          # one kind of their own, the oppositions together
    return (row["kind"],), row["id"]


def split_units(writer: str, units) -> dict[str, str]:
    """{unit id: half}: within one group, ordered by SHA-256 of `<set>` TAB `<id>`, the first three in ten
    tune. OPEN(1): where a group's count is no multiple of ten, the number is rounded down."""
    ordered = sorted(units, key=lambda u: hashlib.sha256(f"{writer}\t{u}".encode("utf-8")).hexdigest())
    tune = len(ordered) * 3 // 10
    return {u: TUNING if n < tune else JUDGING for n, u in enumerate(ordered)}


def read_rows(writer: str, path: Path) -> tuple[list[dict], str]:
    """The questions of a `questions.json` and the file's SHA-256; its form checked, marks not looked at.
    No message holds an id or a text."""
    def need(held, what):
        if not held:
            raise Refused(f"{writer}: {what}.")

    try:
        held = path.read_bytes()
        data = json.loads(held.decode("utf-8"))
    except (OSError, ValueError):
        raise Refused(f"{writer}: questions.json cannot be read.") from None
    need(isinstance(data, dict) and data.get("set") == writer and isinstance(data.get("questions"), list),
         "questions.json is not of the set's form")
    seen = set()
    for row in data["questions"]:
        need(isinstance(row, dict) and isinstance(row.get("id"), str) and isinstance(row.get("question"), str)
             and row.get("kind") in (*ORDINARY, "pair", "one-sided"), "a question is not of the set's form")
        need(row["id"] not in seen, "an id is used twice")
        seen.add(row["id"])
        if row["kind"] in ("pair", "one-sided"):
            need(isinstance(row.get("pair"), str) and row.get("opposition") in OPPOSITIONS,
                 "a pair's question lacks its pair or its opposition")
    pairs: dict[str, list[dict]] = {}
    for row in data["questions"]:
        if row["kind"] in ("pair", "one-sided"):
            pairs.setdefault(row["pair"], []).append(row)
    for rows in pairs.values():
        need(len(rows) == 2 and len({(r["kind"], r["opposition"]) for r in rows}) == 1, "a pair is not two")
    return data["questions"], hashlib.sha256(held).hexdigest()


def files_of(folder: Path) -> list[Path]:
    """Every file below a writer's `files/`, but for names that begin with a dot."""
    return [p for p in folder.rglob("*")
            if p.is_file() and not any(part.startswith(".") for part in p.relative_to(folder).parts)]


def digests_of(parts) -> dict:
    """The SHA-256 of each `questions.json`, and of one list of all files of both writers with their digests:
    a line `<sha256>`, two spaces, `<writer>/files/<path>` and a line end for each, in the byte order of
    the paths."""
    lines = {}
    for part in parts:
        for path in files_of(part.files):
            name = f"{part.name}/files/{path.relative_to(part.files).as_posix()}"
            lines[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    listed = "".join(f"{lines[n]}  {n}\n" for n in sorted(lines, key=lambda n: n.encode("utf-8")))
    return {"questions_json_sha256": {p.name: p.questions_sha256 for p in parts},
            "files_list_sha256": hashlib.sha256(listed.encode("utf-8")).hexdigest()}


def load_set(root: Path, judging_marks: bool = False) -> list[Part]:
    """Both writers' parts. The marks (`answers`) of judging questions are read only where asked."""
    parts = []
    for writer in WRITERS:
        folder = root / writer
        if not (folder / "files").is_dir() or not (folder / "questions.json").is_file():
            raise Refused(f"{writer}: files/ or questions.json is not there.")
        rows, digest = read_rows(writer, folder / "questions.json")
        part = Part(writer, folder / "files")
        part.questions_sha256 = digest
        groups: dict[tuple, set] = {}
        for row in rows:
            group, unit = unit_of(row)
            groups.setdefault(group, set()).add(unit)
        halves = {}
        for units in groups.values():
            halves.update(split_units(writer, units))
        for row in rows:
            half = halves[unit_of(row)[1]]
            answers = None
            if half == TUNING or judging_marks:
                answers = row.get("answers")
                if not _answers_ok(answers):
                    raise Refused(f"{writer}: the answers of a {half} question are not of the set's form.")
                if not answers and row["kind"] != "one-sided":
                    raise Refused(f"{writer}: a {half} question that needs an answer has none.")
            question = Question(writer, row["id"], row["kind"], row.get("pair"), row.get("opposition"),
                                row["question"], half, answers)
            if answers and not all(part.right(answers)):
                raise Refused(f"{writer}: a marked place of a {half} question is in no passage.")
            part.questions.append(question)
        check_pairs(part)
        parts.append(part)
    return parts


def check_pairs(part: Part):
    """Where both marks of a pair were read: a pair has two answers, a one-sided pair one."""
    pairs: dict[str, list[Question]] = {}
    for q in part.questions:
        if q.pair:
            pairs.setdefault(q.pair, []).append(q)
    for one, two in pairs.values():
        if one.answers is None or two.answers is None:
            continue
        wanted = 2 if one.kind == "pair" else 1
        if int(bool(one.answers)) + int(bool(two.answers)) != wanted:
            raise Refused(f"{part.name}: a pair has not the number of answers its kind names.")


FAULTS = ("answers_not_of_form", "answer_missing", "pair_answer_count", "mark_file_not_there",
          "mark_beyond_the_file", "mark_in_no_passage", "pair_answers_share_a_passage")


def check_set(root: Path) -> dict:
    """Before a freeze: every mark lies in its file, and no pair's two answers share a passage. The other
    sorts are what the judging run would refuse at, so that a yes holds. Counts alone come out."""
    faults = dict.fromkeys(FAULTS, 0)
    for writer in WRITERS:
        folder = root / writer
        if not (folder / "files").is_dir() or not (folder / "questions.json").is_file():
            raise Refused(f"{writer}: files/ or questions.json is not there.")
        rows, _digest = read_rows(writer, folder / "questions.json")
        part = Part(writer, folder / "files")
        names = {p.relative_to(part.files).as_posix(): p for p in files_of(part.files)}
        pairs: dict[str, list] = {}
        for row in rows:
            answers = row.get("answers")
            passages: set[int] = set()
            if not _answers_ok(answers):
                faults["answers_not_of_form"] += 1
                answers = None
            elif not answers and row["kind"] != "one-sided":
                faults["answer_missing"] += 1
            for place in answers or ():
                if place["path"] not in names:
                    faults["mark_file_not_there"] += 1
                else:
                    try:
                        lines = names[place["path"]].read_bytes().decode("utf-8-sig").splitlines()
                    except UnicodeDecodeError:          # no passage of such a file is indexed
                        faults["mark_in_no_passage"] += 1
                        continue
                    if place["end_line"] > len(lines):
                        faults["mark_beyond_the_file"] += 1
                    else:
                        held = part.right([place])[0]
                        faults["mark_in_no_passage"] += not held
                        passages |= held
            if row["kind"] in ("pair", "one-sided"):
                pairs.setdefault(row["pair"], []).append((row["kind"], answers, passages))
        for one, two in pairs.values():
            if one[1] is None or two[1] is None:
                continue
            faults["pair_answer_count"] += int(bool(one[1])) + int(bool(two[1])) != (2 if one[0] == "pair" else 1)
            faults["pair_answers_share_a_passage"] += bool(one[2] & two[2])
    return {"passed": not any(faults.values()), "faults": faults}


def counts_of(parts: list[Part]) -> dict:
    """Questions of each writer by kind and half (OPEN(2): printed; not checked against the brief)."""
    out = {}
    for part in parts:
        per: dict[str, dict[str, int]] = {}
        for q in part.questions:
            per.setdefault(q.kind, {TUNING: 0, JUDGING: 0})[q.half] += 1
        out[part.name] = per
    return out


# ---------------------------------------------------------------- the lower weight

def weight_of(word: str, factor: float, listed: frozenset, protected: frozenset) -> float:
    """g(w): the factor for a listed word of the question that is not protected, else 1."""
    return factor if word in listed and word not in protected else 1.0


def weighed(model, text: str, factor: float, protected=(), on=("text", "name"), listed=LISTED):
    """Today's ranking with g(w) on the parts named in `on`: the passage's text, and the file's name with
    its coverage. The arithmetic is `Model.today`'s and `Model.title_scores`'s, term by term, with g."""
    tokens = core.tokenize(text)
    if not tokens:
        return base.Today(model, [], {}, {}, {}, [])
    distinct = sorted(set(tokens))
    protected = frozenset(protected)
    if all(w in listed and w not in protected for w in distinct):
        return model.today(text)        # a question of listed words only: today's list (the page)
    g = {w: weight_of(w, factor, listed, protected) for w in distinct}
    groups = model.groups(tokens)
    text_g = g if "text" in on else dict.fromkeys(distinct, 1.0)
    name_g = g if "name" in on else dict.fromkeys(distinct, 1.0)
    scores: dict[int, float] = {}
    for word in distinct:
        if not text_g[word]:            # a word that weighs nothing puts no passage in the list
            continue
        members = groups.get(word)
        if members is None:
            held = model.post.get(word, ())
            if not held:
                continue
            weight = base.idf(model.n, model.df[word])
            for at, frequency in held:
                den = frequency + model.norm[at]
                scores[at] = scores.get(at, 0.0) + text_g[word] * (weight * (frequency * (base.K1 + 1.0) / den))
            continue
        shared = max((model.df.get(m, 0) for m, _ in members), default=0)
        best: dict[int, float] = {}
        for member, member_weight in members:
            held = model.post.get(member, ())
            if not held:
                continue
            for at, frequency in held:
                den = frequency + model.norm[at]
                value = member_weight * base.idf(model.n, shared) * (frequency * (base.K1 + 1.0) / den)
                if at not in best or value > best[at]:
                    best[at] = value
        for at, value in best.items():
            scores[at] = scores.get(at, 0.0) + text_g[word] * value
    received: dict[int, float] = {}
    title = name_scores(model, distinct, {w: m for w, m in groups.items() if w in distinct}, name_g)
    for path, part in title.items():
        if part <= 0.0:
            continue
        held = model._file_chunks[path]
        scored = [i for i in held if i in scores]
        if scored:
            target = min(scored, key=lambda i: (-scores[i], model.ids[i].encode("utf-8")))
        else:
            target = min(held, key=lambda i: core._first_chunk_key(model.chunks[i]))
        received[target] = part
    for at, part in received.items():
        scores[at] = scores.get(at, 0.0) + part
    order = sorted((i for i, s in scores.items() if s > 0.0), key=lambda i: (-scores[i], model.ids[i]))
    return base.Today(model, order, scores, received, groups, distinct)


def name_scores(model, words: list[str], groups: dict, g: dict) -> dict[str, float]:
    """`Model.title_scores` with g on each word's part and on the coverage."""
    count = len(model.title_tokens)
    out: dict[str, float] = {}
    shared = {w: max((len(model.title_post.get(m, ())) for m, _ in groups[w]), default=0)
              for w in words if w in groups}
    touched = set()
    for word in words:
        for member, _ in groups.get(word, ((word, 1.0),)):
            touched.update(model.title_post.get(member, ()))
    whole = sum(g[w] for w in words)
    k1, b = base.K1, base.B
    for path in touched:
        counts, length = model.title_counts[path], model.title_length[path]
        total, matched = 0.0, False
        for word in words:
            members = groups.get(word)
            if members is None:
                frequency = counts.get(word, 0)
                if not frequency:
                    continue
                weight = base.idf(count, len(model.title_post[word]))
                den = frequency + k1 * (1.0 - b + b * length / model.title_average)
                total += g[word] * (weight * (frequency * (k1 + 1.0) / den))
                matched = True
                continue
            best = None
            for member, member_weight in members:
                frequency = counts.get(member, 0)
                if not frequency:
                    continue
                den = frequency + k1 * (1.0 - b + b * length / model.title_average)
                value = member_weight * base.idf(count, shared[word]) * (frequency * (k1 + 1.0) / den)
                if best is None or value > best:
                    best = value
            if best is not None:
                total += g[word] * best
                matched = True
        if not matched or not whole:
            continue
        held = sum(g[w] for w in words if w in counts or any(m in counts for m, _ in groups.get(w, ())))
        out[path] = core.TITLE_WEIGHT * (total * (held / whole))
    return out


# ---------------------------------------------------------------- the arms and the measures

def today_list(model, text: str):
    return model.today(text)


def drop_list(model, text: str, listed=LISTED):
    """The control: the listed words taken out; a question of listed words only stays as typed."""
    return base.today_without(model, text, listed)


def arm_list(model, text: str, arm):
    """`arm`: "today", "drop", "drop-80" or a tuple ("lower", factor, parts)."""
    if arm == "today":
        return today_list(model, text)
    if arm == "drop":
        return drop_list(model, text)
    if arm == "drop-80":
        return drop_list(model, text, ALL_80)
    _, factor, on = arm
    return weighed(model, text, factor, on=on)


def lower(factor: float, on=("text", "name")):
    return ("lower", factor, tuple(on))


def ndcg(order: list[int], right: set[int]) -> float:
    return base.ndcg(order, dict.fromkeys(right, 1))


def recall_ten(order: list[int], right: set[int]) -> float:
    return len(set(order[:TOP]) & right) / len(right)


def pair_outcome(order: list[int], own: set[int], other: set[int]) -> str:
    """Right first, wrong first, or neither, in the first ten passages. OPEN(3): a passage that is of
    both answers (the two files are different by the brief) counts as neither's lead."""
    for at in order[:TOP]:
        mine, theirs = at in own, at in other
        if mine and not theirs:
            return "right"
        if theirs and not mine:
            return "wrong"
        if mine and theirs:
            return "neither"
    return "neither"


def turned(today: list[str], arm: list[str]) -> dict:
    """Turned wrong: right first today and not so in the arm. Turned right: the other way round."""
    wrong = sum(1 for t, a in zip(today, arm) if t == "right" and a != "right")
    right = sum(1 for t, a in zip(today, arm) if t != "right" and a == "right")
    return {"turned_wrong": wrong, "turned_right": right, "net_loss": wrong - right}


def interval(differences: dict[str, list[float]], draws: int = DRAWS, seed: int = SEED) -> dict:
    """The mean within each set, then the mean of the sets; its middle 95 % by draws of questions with
    replacement within each set. OPEN(4): "the 250th value from either end" is read as the 250th of the
    sorted draws counted from 1, at either end; OPEN(5): questions are drawn in the order of their ids."""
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
    place = max(1, PLACE * draws // DRAWS)
    return {"mean": math.fsum(means.values()) / len(names), "by_set": means,
            "low": drawn[place - 1], "high": drawn[draws - place]}


class Run:
    """The questions of one half under arms; the lists are kept once each."""

    def __init__(self, parts: list[Part], half: str):
        self.parts, self.half = parts, half
        self._lists: dict = {}
        self.ordinary = {p.name: sorted((q for q in p.questions if q.half == half and q.ordinary),
                                        key=lambda q: q.id) for p in parts}
        for p in parts:
            if not self.ordinary[p.name]:
                raise Refused(f"{p.name} has no ordinary question in the {half} half.")
        self.part = {p.name: p for p in parts}
        self.right = {(p.name, q.id): p.right_all(q) for p in parts for q in p.questions if q.half == half}

    def order(self, q: Question, arm) -> list[int]:
        key = (q.set, q.id, arm)
        if key not in self._lists:
            self._lists[key] = arm_list(self.part[q.set].model, q.text, arm).order
        return self._lists[key]

    def pair_questions(self, kind: str) -> list[tuple[Question, Question]]:
        """(a question with an answer, its partner), for a kind of pair."""
        out = []
        for p in self.parts:
            pairs: dict[str, list[Question]] = {}
            for q in p.questions:
                if q.half == self.half and q.kind == kind:
                    pairs.setdefault(q.pair, []).append(q)
            for pair in sorted(pairs):
                one, two = sorted(pairs[pair], key=lambda q: q.id)
                out += [(x, y) for x, y in ((one, two), (two, one)) if x.answers]
        return out

    def outcomes(self, arm, questions=None) -> list[str]:
        out = []
        for q, partner in (self.pair_questions("pair") if questions is None else questions):
            out.append(pair_outcome(self.order(q, arm), self.right[q.set, q.id],
                                    self.right[partner.set, partner.id]))
        return out

    def pairs(self, base_arm, arm, questions=None) -> dict:
        out = turned(self.outcomes(base_arm, questions), self.outcomes(arm, questions))
        for side, held in (("base", base_arm), ("arm", arm)):
            got = Counter(self.outcomes(held, questions))
            out[side] = {k: got[k] for k in ("right", "wrong", "neither")}
        out["questions"] = len(self.pair_questions("pair") if questions is None else questions)
        return out

    def differences(self, base_arm, arm, measure=ndcg, keep=None) -> dict[str, list[float]]:
        out = {}
        for name, questions in self.ordinary.items():
            held = [q for q in questions if keep is None or keep(q)]
            if held:
                out[name] = [measure(self.order(q, arm), self.right[name, q.id])
                             - measure(self.order(q, base_arm), self.right[name, q.id]) for q in held]
        return out

    def harm(self, base_arm, arm) -> dict:
        """Falls and rises over 0.05, and the questions that lose their last right passage of the ten."""
        differences = [d for held in self.differences(base_arm, arm).values() for d in held]
        lost = 0
        for name, questions in self.ordinary.items():
            for q in questions:
                right = self.right[name, q.id]
                lost += bool(set(self.order(q, base_arm)[:TOP]) & right) and not set(self.order(q, arm)[:TOP]) & right
        return {"questions": len(differences), "falls": sum(d < -0.05 - EPS for d in differences),
                "rises": sum(d > 0.05 + EPS for d in differences), "lost": lost}

    def compare(self, base_arm, arm, keep=None, draws=DRAWS) -> dict:
        differences = self.differences(base_arm, arm, keep=keep)
        return {**interval(differences, draws), "questions": sum(map(len, differences.values()))}


def set_means(differences: dict[str, list[float]]) -> float:
    """The mean within each set, then the mean of the sets."""
    return math.fsum(math.fsum(v) / len(v) for v in differences.values()) / len(differences)


def choose(figures: list[dict]) -> dict:
    """`figures`: [{"factor", "gain", "net_loss"}]. The factors whose net loss on the tuning pairs is not
    above 0, else those with the smallest net loss; the greatest gain; equal to nine decimals, the larger."""
    held = [f for f in figures if f["net_loss"] <= 0]
    if not held:
        least = min(f["net_loss"] for f in figures)
        held = [f for f in figures if f["net_loss"] == least]
    return max(held, key=lambda f: (round(f["gain"], 9), f["factor"]))


def tuning_figures(run: Run, factors=FACTORS) -> list[dict]:
    out = []
    for f in factors:
        arm = lower(f)
        out.append({"factor": f, "gain": set_means(run.differences("today", arm)),
                    **run.pairs("today", arm)})
    return out


def marks(gain: dict, pairs: dict, harm: dict) -> dict:
    """The four marks and the verdict. The page's counts of 2 and 9 of 280 are 1 and 3 in 100."""
    means = gain["by_set"]
    out = {
        "gain": {"pass": gain["mean"] >= 0.01 - EPS and gain["low"] > EPS and min(means.values()) >= -0.005 - EPS,
                 "refuted": gain["mean"] < 0.005 - EPS or gain["high"] < 0.01 - EPS},
        "pairs": {"pass": pairs["net_loss"] <= 0, "refuted": pairs["net_loss"] >= 6},
        "falls": {"pass": 2 * harm["falls"] <= harm["rises"], "refuted": False},
        "lost": {"pass": 100 * harm["lost"] <= harm["questions"], "refuted": 100 * harm["lost"] > 3 * harm["questions"]},
    }
    if all(m["pass"] for m in out.values()):
        verdict = "passed"
    elif any(m["refuted"] for m in out.values()):
        verdict = "refuted"
    else:
        verdict = "open"
    return {"marks": out, "verdict": verdict}


# ---------------------------------------------------------------- the checks before anything counts

INVENTED_FILES = {
    "harbour/tide-notes.md": "the tide turns at the quarry wall\n\nnotes from the harbour about the boat lamp\n",
    "harbour/the-log.md": "the boat left for the island\n\nits lamp was lit before the tide\n",
    "bakery/oven-rules.txt": "the oven is cleaned on monday\nwho cleans the oven is written by the door\n",
    "bakery/flour.md": "flour comes from the mill on the hill\n",
    "walks/route-b-can.md": "the route b can is kept by the gate\n",
    "walks/and.md": "a short walk to the gate\n",
}
INVENTED_QUESTIONS = (
    "when does the tide turn at the quarry wall",
    "who cleans the oven",
    "tell me about the lamp of the boat",
    "flour mill hill",
    "what is it",
    "the oven of the harbour",
    "where is the route b can",
    "when is the ovne cleaned",
    "zzyzx",
)


def invented_part(folder: Path) -> Part:
    """The program's own invented library, written below `folder`."""
    for name, text in INVENTED_FILES.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    part = Part("invented", folder)
    part.questions = [Question("invented", f"invented-{n:02d}", "same-words", None, None, text, TUNING, None)
                      for n, text in enumerate(INVENTED_QUESTIONS)]
    return part


def reference_list(index: dict, text: str) -> list[tuple[str, float]]:
    """The reference's own whole list by words: (passage id, lexical score)."""
    n = max(1, len(index["chunks"]))
    out = core.search(index, text, top_k=n, candidate_k=n, retrieval_mode="lexical")
    return [(r["chunk_id"], r["ranking"]["lexical"]["score"]) for r in out]


def as_pairs(model, ranked) -> list[tuple[str, float]]:
    return [(model.ids[at], ranked.scores[at]) for at in ranked.order]


def all_arms(model, text: str) -> bytes:
    """Every arm's list and scores, as bytes."""
    arms = ["today", "drop", "drop-80", *(lower(f) for f in FACTORS)]
    return json.dumps([as_pairs(model, arm_list(model, text, a)) for a in arms], separators=(",", ":")).encode("utf-8")


def check(parts: list[Part]) -> dict:
    """The page's four checks, on every tuning question of `parts` and on invented ones: yes or no, with
    counts. OPEN(6): the invented questions and texts are the program's own."""
    failed = Counter()
    asked = 0
    with tempfile.TemporaryDirectory() as folder:
        for part in [*parts, invented_part(Path(folder))]:
            questions = sorted((q for q in part.questions if q.half == TUNING), key=lambda q: q.id)
            model = part.model
            again = base.Model(core.build_index(part.files)["chunks"])    # read and built anew
            for q in questions:
                asked += 1
                today = today_list(model, q.text)
                failed[1] += as_pairs(model, today) != reference_list(part.index, q.text)
                one = weighed(model, q.text, 1.0)
                zero = weighed(model, q.text, 0.0)
                failed[2] += (as_pairs(model, one) != as_pairs(model, today)
                              or as_pairs(model, zero) != as_pairs(model, drop_list(model, q.text)))
                if not set(core.tokenize(q.text)) & LISTED:
                    arms = [drop_list(model, q.text), *(weighed(model, q.text, f) for f in FACTORS)]
                    failed[3] += any(as_pairs(model, a) != as_pairs(model, today) for a in arms)
                failed[4] += all_arms(model, q.text) != all_arms(again, q.text)
    return {"asked": asked, "failed": {str(n): failed[n] for n in (1, 2, 3, 4)},
            "passed": not any(failed.values())}


def require_checks(parts) -> dict:
    out = check(parts)
    if not out["passed"]:
        raise Refused("A check before anything counts failed: " + json.dumps(out["failed"], sort_keys=True)
                      + ". Nothing is judged.")
    return out


# ---------------------------------------------------------------- what is shown and never judged

def shown(run: Run, factor: float, draws: int = DRAWS) -> dict:
    chosen = lower(factor)
    out: dict = {"drop_against_today": both(run, "today", "drop", draws),
                 "lower_against_drop": both(run, "drop", chosen, draws),
                 "drop_80_against_today": both(run, "today", "drop-80", draws),
                 "factor_on_text_only": both(run, "today", lower(factor, ("text",)), draws),
                 "factor_on_name_only": both(run, "today", lower(factor, ("name",)), draws),
                 "other_factors": {str(f): both(run, "today", lower(f), draws) for f in FACTORS if f != factor}}
    out["by_set"] = {name: {"gain": set_means({name: d}),
                            "pairs": run.pairs("today", chosen,
                                               [x for x in run.pair_questions("pair") if x[0].set == name])}
                     for name, d in run.differences("today", chosen).items()}
    out["by_kind"] = {}
    for kind in ORDINARY:
        held = run.differences("today", chosen, keep=lambda q: q.kind == kind)
        if held:
            out["by_kind"][kind] = {"gain": set_means(held), "questions": sum(map(len, held.values()))}
    out["by_opposition"] = {
        o: run.pairs("today", chosen, [x for x in run.pair_questions("pair") if x[0].opposition == o])
        for o in OPPOSITIONS}
    out["one_sided"] = one_sided(run, ["today", chosen, "drop"])
    out["recall_in_ten"] = {name: recall_of(run, arm) for name, arm in
                            (("today", "today"), ("drop", "drop"), ("lower", chosen))}
    out["words"] = words_of(run, chosen)
    return out


def both(run: Run, base_arm, arm, draws) -> dict:
    return {"gain": run.compare(base_arm, arm, draws=draws), "pairs": run.pairs(base_arm, arm)}


def one_sided(run: Run, arms) -> dict:
    """For a one-sided pair's question whose answer is missing: how often the first passage of the list
    is one of the opposite answer. OPEN(7): "stands first" is read as place 1."""
    held = run.pair_questions("one-sided")      # (with an answer, the partner without)
    out = {"pairs": len(held)}
    for arm in arms:
        name = arm if isinstance(arm, str) else "lower"
        out[name] = sum(1 for answered, missing in held
                        if run.order(missing, arm)[:1] and run.order(missing, arm)[0] in
                        run.right[answered.set, answered.id])
        out[f"{name}_answered_outcomes"] = dict(Counter(
            pair_outcome(run.order(answered, arm), run.right[answered.set, answered.id], set())
            for answered, _ in held))
    return out


def recall_of(run: Run, arm) -> float:
    return set_means({name: [recall_ten(run.order(q, arm), run.right[name, q.id]) for q in questions]
                      for name, questions in run.ordinary.items()})


def words_of(run: Run, chosen) -> dict:
    """OPEN(8): a question "changes" where its whole list differs; the first ten is counted beside it."""
    questions = [q for held in run.ordinary.values() for q in held]
    questions += [q for q, _ in run.pair_questions("pair")]
    holding = [q for q in questions if set(core.tokenize(q.text)) & LISTED]
    return {"questions": len(questions), "holding_a_listed_word": len(holding),
            "changed": sum(run.order(q, "today") != run.order(q, chosen) for q in questions),
            "changed_in_ten": sum(run.order(q, "today")[:TOP] != run.order(q, chosen)[:TOP] for q in questions)}


# ---------------------------------------------------------------- the runs

def dumps(value) -> str:
    return json.dumps(value, sort_keys=True, indent=1, allow_nan=False) + "\n"


def tune(root: Path, out: Path) -> dict:
    check_list()
    base.check_places([out], [root])
    if (out / TUNING_RECORD).exists():
        raise Refused("A tuning record is there already; give another folder.")
    parts = load_set(root)
    checks = require_checks(parts)
    run = Run(parts, TUNING)
    figures = tuning_figures(run)
    chosen = choose(figures)
    record = {"list_sha256": LISTED_SHA, "set": digests_of(parts), "counts": counts_of(parts),
              "checks": checks, "factors": figures,
              "chosen": chosen["factor"]}
    base.write_new(out / TUNING_RECORD, record)
    return record


def check_tuned_set(out: Path, parts):
    """The set is the one the tuning record in `out` was made from, by its digests."""
    try:
        tuned = json.loads((out / TUNING_RECORD).read_bytes())["set"]
        then = {**{f"questions.json of {w}": tuned["questions_json_sha256"][w] for w in WRITERS},
                "the list of files": tuned["files_list_sha256"]}
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("The tuning record of this set is not in --out.") from None
    held = digests_of(parts)
    now = {**{f"questions.json of {w}": held["questions_json_sha256"][w] for w in WRITERS},
           "the list of files": held["files_list_sha256"]}
    differ = [name for name in now if now[name] != then[name]]
    if differ:
        raise Refused("The set is not the tuning record's: the SHA-256 differs for " + ", ".join(differ) + ".")


def judge(root: Path, out: Path, factor: float, commit: str, draws: int = DRAWS, say=print) -> dict:
    """The one judging run: the verdict is written, then printed; then what is shown."""
    check_list()
    base.check_places([out], [root])
    if factor not in FACTORS:
        raise Refused("--factor is not one of the nine.")
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit or ""):
        raise Refused("--frozen-commit is not a commit's digest.")
    if (out / JUDGING_RECORD).exists() or (out / SHOWN_RECORD).exists():
        raise Refused("A judging record is already there.")
    tuning = load_set(root)
    check_tuned_set(out, tuning)            # before any mark of a judging question is read
    require_checks(tuning)
    expected = choose(tuning_figures(Run(tuning, TUNING)))["factor"]
    if factor != expected:      # OPEN(9): the rule names the factor; another one is not judged
        raise Refused("--factor is not the one the tuning half chooses.")
    parts = load_set(root, judging_marks=True)
    run = Run(parts, JUDGING)
    arm = lower(factor)
    gain = run.compare("today", arm, draws=draws)
    pairs = run.pairs("today", arm)
    harm = run.harm("today", arm)
    record = {"factor": factor, "frozen_commit": commit, "list_sha256": LISTED_SHA, "set": digests_of(parts),
              "counts": counts_of(parts),
              "gain": gain, "pairs": pairs, "harm": harm, **marks(gain, pairs, harm)}
    base.write_new(out / JUDGING_RECORD, record)
    say(dumps(record), end="")
    extra = shown(run, factor, draws)
    base.write_new(out / SHOWN_RECORD, extra)
    say(dumps(extra), end="")
    return record


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                  allow_abbrev=False)
    top.add_argument("--set", type=Path, required=True, dest="set_folder")
    top.add_argument("--out", type=Path)
    top.add_argument("--check-set", action="store_true")
    top.add_argument("--judging-run", action="store_true")
    top.add_argument("--factor", type=float)
    top.add_argument("--frozen-commit")
    return top


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        root = args.set_folder.resolve()
        if args.check_set:
            if args.judging_run or any(v is not None for v in (args.out, args.factor, args.frozen_commit)):
                raise Refused("--check-set takes --set alone.")
            found = check_set(root)
            print(dumps(found), end="")
            return 0 if found["passed"] else 1
        if args.out is None:
            raise Refused("--out is not given.")
        out = args.out.resolve()
        if args.judging_run:
            if args.factor is None or args.frozen_commit is None:
                raise Refused("The judging run needs --factor and --frozen-commit.")
            judge(root, out, args.factor, args.frozen_commit)
        else:
            if args.factor is not None or args.frozen_commit is not None:
                raise Refused("--factor and --frozen-commit belong to the judging run (--judging-run).")
            print(dumps(tune(root, out)), end="")
    except Refused as refusal:
        print(f"word_weights: {refusal}", file=sys.stderr)
        return 1
    except Exception as error:      # a traceback would show paths or a set's text
        print(f"word_weights: failed ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
