#!/usr/bin/env python3
"""HYP-7: where does a ranked list of results end?

The bench of S8-T21 (docs/tasks/S8-T21.md) for the question registered in the
page docs/vision/research-track/hyp-7-where-a-list-ends.md (branch of S8-T19).
That page is the specification; rulings 14 to 38 of the task file say what it
changed here. The program reads run files of the schema `list-cut-run-v2`, runs
the page's 403 settings on them, chooses on half A, judges on half B and gives
the page's marks. It never calls the engine.

What a candidate gets: the deciding score of each result (`lexical` where the
file's field is `content`, `score` where it is `both`) and the question's units.
No grade, unit of a result or count of right things. Everything is binary64 with
natural logarithms, as the page writes it: a threshold is `p * s1` or
`q * unit`, compared with `>=`.

Order of work, so that nothing of half B is seen while a cut is named: the files
are read and their form checked (not half B's grades); the best fixed number and
the cuts are chosen on half A for every file, and written to `named.json`; only
then are half B's grades read. `result.json` holds totals only, never a row or a
`q` of half B.

Readings, the numbers the page leaves to the program:
- a value within EPS (1e-12) of a mark, or of another in a tie, counts as at it;
- the interval is over the paired differences, DRAWS draws from
  random.Random(SEED), each `choices(range(m), k=m)`, from the sorted draws'
  place DRAWS * 25 // 1000 to the place the same distance from the end;
- page order, for the last tie: (b) p rising; (c) g, then B; (d) t rising;
  (e) q, then held before asked; (eb) p, then q, then held before asked; (f) J.
The cases the page leaves open are listed in the task file's Report.
"""

from __future__ import annotations

import argparse
import functools
import json
import math
import random
import sys
import time
from collections import namedtuple
from pathlib import Path

RUN_SCHEMA = "list-cut-run-v2"
NAMED_SCHEMA = "list-cut-named-v1"
RESULT_SCHEMA = "list-cut-result-v2"
SEED = 7
DRAWS = 10000
EPS = 1e-12
SETTINGS = 403
HALVES = ("A", "B")            # A chooses, B is judged
DEPTHS = (("whole", None), ("first 10", 10))
AIMS = ("balanced", "broad", "strict")
# view: (lowest grade that is right, are rows not judged taken out before counting)
VIEWS = {"decides": (2, False), "second reading": (2, True), "grade 2 or 1": (1, False)}
FIELDS = ("content", "both")
UNITS = ("held", "asked", "loose", "tight")
THETA_STEPS = 81

# What a candidate is given: the deciding scores in the answer's order, and the units or None.
Seen = namedtuple("Seen", "scores units")


class BadRun(ValueError):
    """A run file that is not of the schema, or a table of cuts that is not the page's."""


# ---- the candidates -------------------------------------------------------

def keep_while(scores, threshold):
    """From the first result on, stop at the first that fails."""
    k = 0
    for s in scores:
        if not s >= threshold:
            break
        k += 1
    return k


def keep_ties(scores, k):
    """Ties are never parted."""
    while 0 < k < len(scores) and scores[k] == scores[k - 1]:
        k += 1
    return k


def cut_fixed(seen, N):
    return min(N, len(seen.scores))


def cut_share_of_best(seen, p):
    s = seen.scores
    if len(s) < 2:
        return len(s)
    return keep_while(s, p * s[0])


def cut_largest_gap(seen, g, B):
    s = seen.scores
    n = len(s)
    if n < 2:
        return n
    gaps = [s[i] - s[i + 1] for i in range(n - 1)]
    largest = max(gaps)
    if largest == 0 or largest < g * s[0]:
        return n
    return min(gaps.index(largest) + 1 + B, n)


def fit(y):
    """Step 3: (theta, xi, M) of the greatest worth, the smaller theta on a tie; None where M is 0."""
    m = len(y)
    M = sum(y) / m
    if M == 0:
        return None
    best, best_worth = (0.0, None, M), -m * (math.log(M) + 1)
    for j in range(THETA_STEPS):
        theta = 10 ** (-2 + j / 20) / M
        xi = sum(map(math.log, [1 + theta * v for v in y])) / m
        worth = -m * (math.log(xi / theta) + 1 + xi)
        if worth > best_worth:
            best, best_worth = (theta, xi, M), worth
    return best


def surprise_of(fitted, excess):
    """Step 4: u(y)."""
    theta, xi, M = fitted
    return excess / M if theta == 0 else math.log(1 + theta * excess) / xi


def misfit(fitted, y):
    """Step 5: W; `y` rising."""
    m = len(y)
    return 1 / (12 * m) + sum((1 - math.exp(-surprise_of(fitted, v)) - (2 * i - 1) / (2 * m)) ** 2
                              for i, v in enumerate(y, 1))


def _state(x, lo, hi):
    """(fit, W) of the stretch x[lo:hi], or None where it has no fit."""
    y = [v - x[lo] for v in x[lo:hi]]
    fitted = fit(y)
    return None if fitted is None else (fitted, misfit(fitted, y))


@functools.lru_cache(maxsize=8192)
def surprises(scores):
    """Steps 1 to 7: each result's surprise, in the answer's order; None where all are kept."""
    if len(scores) < 10 or len(set(scores)) == 1:
        return None
    x = sorted(scores)
    lo, hi = 0, len(x)
    state = _state(x, lo, hi)
    for drop_lo, drop_hi in ((0, 1), (1, 0)):           # trim the top, then the bottom
        while hi - lo - 1 >= 5:
            trial = _state(x, lo + drop_lo, hi - drop_hi)
            if trial is None or not trial[1] < state[1]:
                break
            lo, hi, state = lo + drop_lo, hi - drop_hi, trial
    return tuple(surprise_of(state[0], s - x[lo]) if s >= x[lo] else 0.0 for s in scores)


def cut_surprise(seen, t):
    u = surprises(seen.scores)
    return len(seen.scores) if u is None else keep_while(u, t)


def cut_share_of_unit(seen, q, unit):
    """None is "cannot"."""
    if not seen.scores:
        return 0
    if seen.units is None:
        return None
    return keep_while(seen.scores, q * seen.units[unit])


def cut_both_shares(seen, p, q, unit):
    s = seen.scores
    if not s:
        return 0
    if seen.units is None:
        return None
    return keep_while(s, max(p * s[0], q * seen.units[unit]))     # s >= a and s >= b


def cut_jumps(seen, J):
    s = seen.scores
    n = len(s)
    if n < 2 or s[0] == s[-1]:
        return n
    h = [(s[0] - s[i]) / (s[0] - s[-1]) - i / (n - 1) for i in range(n)]
    jumps = 0
    for i in range(1, n):
        if i < n - 1:
            jump = h[i] > h[i - 1] and h[i] > h[i + 1]
        else:
            jump = h[i] > h[i - 1] and (n <= 2 or h[i] > h[i - 2])
        jumps += jump
        if jump and jumps == J:
            return i
    return n


Cut = namedtuple("Cut", "letter name settings function parts_ties needs_units")
Setting = namedtuple("Setting", "cut values")


def _cut(letter, name, settings, function, parts_ties=False, needs_units=False):
    return Cut(letter, name, tuple(settings), function, parts_ties, needs_units)


CUTS = (
    _cut("a", "a fixed number", [{"N": n} for n in range(1, 101)], cut_fixed, parts_ties=True),
    _cut("b", "a share of the best score", [{"p": i / 20} for i in range(1, 21)], cut_share_of_best),
    _cut("c", "the largest gap", [{"g": g, "B": B} for g in (0.0, 0.05, 0.10, 0.15, 0.20, 0.30) for B in (0, 1, 2, 5)],
         cut_largest_gap),
    _cut("d", "surprise", [{"t": i / 2} for i in range(1, 17)], cut_surprise),
    _cut("e", "a share of what the question is worth",
         [{"q": i / 20, "unit": u} for i in range(1, 31) for u in ("held", "asked")], cut_share_of_unit,
         needs_units=True),
    _cut("eb", "both shares together",
         [{"p": i / 10, "q": j / 10, "unit": u} for i in range(1, 10) for j in range(1, 11) for u in ("held", "asked")],
         cut_both_shares, needs_units=True),
    _cut("f", "jumps", [{"J": J} for J in (1, 2, 3)], cut_jumps),
)


def count_settings(cuts):
    total = sum(len(cut.settings) for cut in cuts)
    if total != SETTINGS:
        raise BadRun(f"the table of cuts has {total} settings, not {SETTINGS}")
    return total


def apply_cut(cut, seen, values):
    """k, ties kept; None is "cannot"."""
    k = cut.function(seen, **values)
    if k is None or cut.parts_ties:
        return k
    return keep_ties(seen.scores, k)


def keep_first(seen, k):
    """The aim broad: at least the first result and its ties."""
    return keep_ties(seen.scores, 1) if k == 0 and seen.scores else k


# ---- reading --------------------------------------------------------------

def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _count(value):
    return type(value) is int and value >= 0


def half_of(q):
    """The split the lists' program writes: `q` is the sha256 hex of the question's id; a first digit
    0 to 7 is half A, 8 to f half B."""
    return "A" if q[0] in "01234567" else "B"


def _where(question):
    """No `q` of half B is ever printed, neither by the file's `half` nor by the rule's."""
    q = question.get("q")
    both = isinstance(q, str) and bool(q) and question.get("half") == "A" and half_of(q) == "A"
    return f"question {q}" if both else "a question not of half A"


def check_run(run):
    """The form of a run, without looking at any grade."""
    def need(held, what):
        if not held:
            raise BadRun(what)

    need(isinstance(run, dict) and run.get("schema") == RUN_SCHEMA, f"the schema is not {RUN_SCHEMA}")
    need(isinstance(run.get("set"), str), "set is not a string")
    need(run.get("field") in FIELDS, "field is not content or both")
    checked = run.get("units_checked")
    need(isinstance(checked, dict) and all(_count(checked.get(k)) for k in ("asked", "equal", "differing",
                                                                              "above_tight")),
         "units_checked does not hold its four counts")
    need(isinstance(run.get("questions"), list), "questions is not a list")
    given = set()
    for question in run["questions"]:
        need(isinstance(question, dict), "a question is not an object")
        where = _where(question)
        q = question.get("q")
        need(isinstance(q, str) and q[:1] != "" and q[0] in "0123456789abcdef", f"{where}: q is not a hex string")
        need(question.get("half") in HALVES, f"{where}: half is not A or B")
        need(question["half"] == half_of(q), f"{where}: half is not what the first digit of its q says")
        need(q not in given, f"{where}: the question is given twice")
        given.add(q)
        for key in ("no_answer", "refused"):
            need(isinstance(question.get(key), bool), f"{where}: {key} is not true or false")
        units = question.get("units")
        need("units" in question and (units is None or (isinstance(units, dict)
                                                        and all(_number(units.get(k)) for k in UNITS))),
             f"{where}: units is not null or its four numbers")
        need(isinstance(question.get("results"), list), f"{where}: results is not a list")
        for row in question["results"]:
            need(isinstance(row, dict) and _number(row.get("score")), f"{where}: a score is not a number")
            need("lexical" in row and (_number(row["lexical"]) or (row["lexical"] is None and run["field"] == "both")),
                 f"{where}: a lexical score is not a number")
            need(_count(row.get("bytes")), f"{where}: bytes is not a count")
            need(isinstance(row.get("unit"), str), f"{where}: a unit is not a string")
    return run


def check_grades(run, half):
    for question in run["questions"]:
        if question["half"] != half:
            continue
        for row in question["results"]:
            grade = row["grade"] if "grade" in row else -1
            if grade is not None and not (type(grade) is int and grade in (0, 1, 2)):
                raise BadRun(f"{_where(question)}: a grade is not 2, 1, 0 or null")


# ---- one file at one depth ------------------------------------------------

def deciding_scores(run, question, depth):
    key = "lexical" if run["field"] == "content" else "score"
    return tuple(row[key] for row in question["results"][:depth])


def rises(run):
    lists = places = 0
    for question in run["questions"]:
        if not question["refused"]:
            s = deciding_scores(run, question, None)
            here = sum(b > a for a, b in zip(s, s[1:]))
            lists, places = lists + bool(here), places + here
    return {"lists": lists, "places": places}


def units_failed(run):
    """The conditions of ruling 29 that do not hold; (e) and (eb) are judged only where all hold."""
    checked = run["units_checked"]
    counted = [q for q in run["questions"] if not q["refused"]]
    conditions = (("a question has no units", all(q["units"] is not None for q in counted)),
                  ("asked is 0", checked["asked"] > 0),
                  ("asked is below the number of questions", checked["asked"] >= len(counted)),
                  ("equal is not asked", checked["equal"] == checked["asked"]),
                  ("differing is not 0", checked["differing"] == 0),
                  ("above_tight is not 0", checked["above_tight"] == 0))
    return [name for name, held in conditions if not held]


class Depth:
    """One file at one depth: every candidate's k for every question, and the counting."""

    def __init__(self, run, depth):
        self.depth = depth
        self.questions = {h: [q for q in run["questions"] if q["half"] == h and not q["refused"]] for h in HALVES}
        self.seen = {h: [Seen(deciding_scores(run, q, depth), q["units"]) for q in self.questions[h]]
                     for h in HALVES}
        judged = not units_failed(run)
        self.cuts = [cut for cut in CUTS if judged or not cut.needs_units]
        self.settings = [Setting(cut, values) for cut in self.cuts for values in cut.settings]
        self.ks = {h: [[apply_cut(x.cut, seen, x.values) for seen in self.seen[h]] for x in self.settings]
                   for h in HALVES}
        self._tables = {}

    def broad(self, half, at):
        return [None if k is None else keep_first(seen, k) for seen, k in zip(self.seen[half], self.ks[half][at])]

    def ks_of(self, half, at, aim):
        return self.broad(half, at) if aim == "broad" else self.ks[half][at]

    def tables(self, half, view):
        """For each question of a half: (R, U, [(counted, r, bytes, units) at k = 0 .. n]). Reads grades."""
        if (half, view) not in self._tables:
            lowest, leave_out = VIEWS[view]
            out = []
            for question in self.questions[half]:
                counted = right = size = 0
                units = set()
                rows = [(0, 0, 0, 0)]
                for row in question["results"][:self.depth]:
                    grade = row["grade"]
                    if not (leave_out and grade is None):
                        counted += 1
                        size += row["bytes"]
                        if grade is not None and grade >= lowest:
                            right += 1
                            units.add(row["unit"])
                    rows.append((counted, right, size, len(units)))
                out.append((right, len(units), rows))
            self._tables[half, view] = out
        return self._tables[half, view]


def mean(values):
    return math.fsum(values) / len(values) if values else None


def median(values):
    v = sorted(values)
    half = len(v) // 2
    return None if not v else v[half] if len(v) % 2 else (v[half - 1] + v[half]) / 2


# What one question with R > 0 gives.
One = namedtuple("One", "F precision recall harmed kept bytes right_units unit_recall")


def one(table, k):
    R, U, rows = table
    counted, r, size, units = rows[k]
    return One(2 * r / (counted + R), r / counted if counted else 0.0, r / R, r == 0, counted, size, units,
               units / U)


def summed(ones):
    m = len(ones)
    out = {"questions": m, "harmed": sum(o.harmed for o in ones)}
    for name in ("F", "precision", "recall", "kept", "bytes", "right_units", "unit_recall"):
        out[name] = mean([getattr(o, name) for o in ones])
    out["harm"] = out["harmed"] / m if m else None
    return out


def shown_where_nothing(shown):
    return {"questions": len(shown), "shown_mean": mean(shown), "shown_median": median(shown),
            "empty_share": sum(x == 0 for x in shown) / len(shown) if shown else None}


def figures(tables, ks, questions):
    """The means over questions with R > 0 that the cut can do, and nothing there apart."""
    ones, missed, no_answer, cannot = [], [], [], 0
    for table, k, question in zip(tables, ks, questions):
        if k is None:
            cannot += 1
        elif table[0]:
            ones.append(one(table, k))
        else:
            (no_answer if question["no_answer"] else missed).append(table[2][k][0])
    out = summed(ones)
    out["cannot"] = cannot
    out["nothing_there"] = {"missed": shown_where_nothing(missed), "no_answer": shown_where_nothing(no_answer)}
    return out


def oracle_ks(tables):
    """For R > 0 the smallest k from 1 to n with the best F; otherwise 0 (and in no mean)."""
    out = []
    for R, _U, rows in tables:
        out.append(max(range(1, len(rows)), key=lambda k: (2 * rows[k][1] / (rows[k][0] + R), -k)) if R else 0)
    return out


# ---- choosing -------------------------------------------------------------

def pick(aim, rows, limit=None):
    """The position of the chosen setting among `rows` (in page order), or None.

    `limit`: for balanced, the harmed count of the fixed number on each row's questions."""
    have = [i for i, f in enumerate(rows) if f["questions"]]
    if aim == "balanced":
        if limit is not None:
            have = [i for i in have if rows[i]["harmed"] <= limit[i]] or have
        key = [("F", 1), ("kept", -1)]
    elif aim == "broad":
        have = [i for i in have if 100 * rows[i]["harmed"] <= 2 * rows[i]["questions"]
                and rows[i]["recall"] >= 0.90 - EPS]
        key = [("kept", -1)]
    else:
        have = [i for i in have if 100 * rows[i]["harmed"] <= 10 * rows[i]["questions"]]
        key = [("precision", 1), ("kept", -1)]
    for name, sign in key:
        if not have:
            return None
        best = max(sign * rows[i][name] for i in have)
        have = [i for i in have if sign * rows[i][name] >= best - EPS]
    return have[0] if have else None


def able(ks, tables, questions):
    """Restrict to the questions a setting can do."""
    keep = [i for i, k in enumerate(ks) if k is not None]
    return keep, [tables[i] for i in keep], [questions[i] for i in keep]


def choose(depth, half):
    """{aim: {fixed, cut, by_letter}} as positions in depth.settings, from one half."""
    tables, questions = depth.tables(half, "decides"), depth.questions[half]
    out = {}
    for aim in AIMS:
        rows = [figures(tables, depth.ks_of(half, at, aim), questions) for at in range(len(depth.settings))]
        fixed_at = [at for at, x in enumerate(depth.settings) if x.cut.letter == "a"]
        chosen = pick(aim, [rows[at] for at in fixed_at])
        fixed = None if chosen is None else fixed_at[chosen]
        others = [at for at, x in enumerate(depth.settings) if x.cut.letter != "a"]
        limit = None
        if aim == "balanced" and fixed is not None:
            fixed_ks = depth.ks_of(half, fixed, aim)
            known = {}
            limit = []
            for at in others:
                can = tuple(k is not None for k in depth.ks[half][at])
                if can not in known:
                    known[can] = sum(table[0] > 0 and table[2][k][1] == 0
                                     for table, k, held in zip(tables, fixed_ks, can) if held)
                limit.append(known[can])

        def best(places):
            positions = [others[i] for i in places]
            got = pick(aim, [rows[at] for at in positions],
                       None if limit is None else [limit[i] for i in places])
            return None if got is None else positions[got]

        letters = [cut.letter for cut in depth.cuts if cut.letter != "a"]
        by_letter = {letter: best([i for i, at in enumerate(others) if depth.settings[at].cut.letter == letter])
                     for letter in letters}
        out[aim] = {"fixed": fixed, "cut": best(range(len(others))), "by_letter": by_letter}
        if aim == "balanced":       # for the rows' one field only: no choice reads it
            out[aim]["over_limit"] = {letter: limit is not None and at is not None
                                      and rows[at]["harmed"] > limit[others.index(at)]
                                      for letter, at in by_letter.items()}
    return out


def said(depth, at):
    if at is None:
        return None
    x = depth.settings[at]
    return {"letter": x.cut.letter, "values": x.values}


def named_of(depth, choice):
    return {aim: {"fixed": said(depth, c["fixed"]), "cut": said(depth, c["cut"]),
                  "by_letter": {letter: said(depth, at) for letter, at in c["by_letter"].items()}}
            for aim, c in choice.items()}


# ---- judging --------------------------------------------------------------

@functools.lru_cache(maxsize=4)
def draws(m, count, seed):
    r = random.Random(seed)
    places = range(m)
    return tuple(r.choices(places, k=m) for _ in range(count))


def interval(differences, count=DRAWS, seed=SEED):
    """The mean of the differences question by question and its middle 95 %."""
    m = len(differences)
    if not m:
        return {"mean": None, "over": 0, "low": None, "high": None}
    middle = math.fsum(differences) / m
    if len(set(differences)) == 1:                 # every draw gives this number
        return {"mean": middle, "over": m, "low": middle, "high": middle}
    get = differences.__getitem__
    means = sorted(sum(map(get, places)) / m for places in draws(m, count, seed))
    edge = count * 25 // 1000
    return {"mean": middle, "over": m, "low": means[edge], "high": means[count - 1 - edge]}


def paired(depth, half, view, aim, cut_at, fixed_at):
    """The cut and the fixed number over the questions the cut can do, question by question."""
    tables, questions = depth.tables(half, view), depth.questions[half]
    cut_ks = depth.ks_of(half, cut_at, aim)
    keep, held, who = able(cut_ks, tables, questions)
    fixed_ks = [depth.ks_of(half, fixed_at, aim)[i] for i in keep]
    out = {"cut": figures(held, [cut_ks[i] for i in keep], who), "fixed": figures(held, fixed_ks, who)}
    out["cut"]["cannot"] = len(cut_ks) - len(keep)
    pairs = [(one(t, cut_ks[i]), one(t, f)) for t, i, f in zip(held, keep, fixed_ks) if t[0]]
    return out, pairs


def entry(depth, half, view, aim, at, fixed_at, count, intervals):
    if at is None or fixed_at is None:
        return None
    out, pairs = paired(depth, half, view, aim, at, fixed_at)
    out["setting"] = said(depth, at)
    out["minus_fixed"] = {name: interval([getattr(a, name) - getattr(b, name) for a, b in pairs], count)
                          for name in (("F", "precision", "recall", "harmed", "kept", "bytes") if intervals
                                       else ("F",))}
    return out


def balanced_verdict(oracle_F, fixed_F, judged, swapped):
    """The page's marks. `judged`, `swapped`: paired entries of the named cut, halves as chosen and changed over."""
    if oracle_F is None or fixed_F is None:
        return "open"
    if oracle_F - fixed_F < 0.05 - EPS:
        return "the idea ends"
    if judged is None or judged["cut"]["F"] is None:
        return "open"
    gain = judged["cut"]["F"] - judged["fixed"]["F"]
    low = judged["minus_fixed"]["F"]["low"]
    if (gain >= 0.03 - EPS and low > EPS and judged["cut"]["harmed"] <= judged["fixed"]["harmed"]
            and swapped is not None and swapped["cut"]["F"] is not None
            and swapped["cut"]["F"] - swapped["fixed"]["F"] >= 0.01 - EPS
            and swapped["cut"]["harmed"] <= swapped["fixed"]["harmed"]):
        return "passed"
    return "refuted" if gain < 0.01 - EPS else "open"


def step_mark(aim, judged):
    """broad and strict: "worth offering" or "not worth offering"."""
    if judged is None or not judged["cut"]["questions"]:
        return "not worth offering"
    cut, fixed = judged["cut"], judged["fixed"]
    if aim == "broad":
        held = (100 * cut["harmed"] <= 3 * cut["questions"] and cut["recall"] >= 0.85 - EPS
                and cut["kept"] <= 0.8 * fixed["kept"] + EPS)
    else:
        held = 100 * cut["harmed"] <= 12 * cut["questions"] and cut["precision"] >= fixed["precision"] + 0.03 - EPS
    return "worth offering" if held else "not worth offering"


def of_both_readings(first, second):
    return first if second is None or second == first else "open"


def sentence(verdicts):
    """The page's sentence over the deciding verdicts of three sets."""
    if verdicts.count("passed") >= 2:
        return "the sentence stands"
    if sum(v in ("refuted", "the idea ends") for v in verdicts) >= 2:
        return "the sentence falls"
    return "open"


RECALL_AND_HARM = ("questions", "cannot", "recall", "harmed", "harm")


def only_recall_and_harm(judged):
    """What the second reading gives where no result is judged wrong."""
    if judged is None:
        return None
    out = {key: judged[key] for key in ("setting", "over_limit") if key in judged}
    for side in ("cut", "fixed"):
        if side in judged:
            out[side] = {k: judged[side][k] for k in RECALL_AND_HARM}
    out["minus_fixed"] = {k: v for k, v in judged["minus_fixed"].items() if k in ("recall", "harmed")}
    return out


def judge_depth(depth, chosen_a, has_wrong, count):
    """Everything of one file at one depth that needs half B's grades."""
    swapped_choice = choose(depth, "B")
    out = {"views": {}, "changed_over_named": named_of(depth, swapped_choice), "marks": {}}
    for view in VIEWS:
        partial = view == "second reading" and not has_wrong
        aims = {}
        for aim in AIMS:
            c, s = chosen_a[aim], swapped_choice[aim]
            judged = entry(depth, "B", view, aim, c["cut"], c["fixed"], count, True)
            over = entry(depth, "A", view, aim, s["cut"], s["fixed"], count, False)
            block = {"cut": judged, "changed_over": over,
                     "by_letter": {letter: entry(depth, "B", view, aim, at, c["fixed"], count, False)
                                   for letter, at in c["by_letter"].items()},
                     "fixed": None, "oracle": None}
            if c["fixed"] is not None:
                tables, questions = depth.tables("B", view), depth.questions["B"]
                block["fixed"] = figures(tables, depth.ks_of("B", c["fixed"], aim), questions)
                block["fixed"]["setting"] = said(depth, c["fixed"])
                block["oracle"] = figures(tables, oracle_ks(tables), questions)
                del block["oracle"]["nothing_there"]
            for letter, over_limit in c.get("over_limit", {}).items():
                if block["by_letter"][letter] is not None:
                    block["by_letter"][letter]["over_limit"] = over_limit
            aims[aim] = block
        verdict = None
        if not partial:
            b = aims["balanced"]
            verdict = {"balanced": balanced_verdict(b["oracle"] and b["oracle"]["F"], b["fixed"] and b["fixed"]["F"],
                                                    b["cut"], b["changed_over"]),
                       "broad": step_mark("broad", aims["broad"]["cut"]),
                       "strict": step_mark("strict", aims["strict"]["cut"])}
        else:
            for block in aims.values():
                block["cut"] = only_recall_and_harm(block["cut"])
                block["changed_over"] = only_recall_and_harm(block["changed_over"])
                block["by_letter"] = {k: only_recall_and_harm(v) for k, v in block["by_letter"].items()}
                for key in ("fixed", "oracle"):
                    if block[key] is not None:
                        block[key] = {k: v for k, v in block[key].items() if k in (*RECALL_AND_HARM, "setting")}
        out["views"][view] = aims
        out["marks"][view] = verdict
    first, second = out["marks"]["decides"], out["marks"]["second reading"]
    out["verdict"] = {aim: of_both_readings(first[aim], second and second[aim]) for aim in AIMS}
    tables = {h: depth.tables(h, "decides") for h in HALVES}
    out["every_setting"] = [
        {"setting": said(depth, at),
         "halves": {h: figures(tables[h], depth.ks[h][at], depth.questions[h]) for h in HALVES}}
        for at in range(len(depth.settings))]
    return out


def counts(run):
    out = {}
    for half in HALVES:
        held = [q for q in run["questions"] if q["half"] == half]
        used = [q for q in held if not q["refused"]]
        out[half] = {"questions": len(held), "refused": len(held) - len(used),
                     "no_answer": sum(q["no_answer"] for q in used),
                     "empty_list": sum(not q["results"] for q in used),
                     "units_null": sum(q["units"] is None for q in used),
                     "held_zero": sum(q["units"] is not None and q["units"]["held"] == 0 for q in used),
                     "asked_zero": sum(q["units"] is not None and q["units"]["asked"] == 0 for q in used)}
    return out


def measure(runs, out_dir, count=DRAWS):
    """`runs`: [(run, deciding)]. Writes named.json, then result.json and table.md; returns the result."""
    count_settings(CUTS)
    for run, deciding in runs:
        check_run(run)
        if deciding and run["field"] != "content":
            raise BadRun(f"set {run['set']}: only a file of the field content decides")
    deciders = [run["set"] for run, deciding in runs if deciding]
    if len(deciders) > 3 or len(set(deciders)) != len(deciders):
        raise BadRun("at most three deciding files, of different sets")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    work, named = [], []
    for run, deciding in runs:                                  # half A only
        check_grades(run, "A")
        depths = []
        for label, limit in DEPTHS:
            depth = Depth(run, limit)
            depths.append((label, depth, choose(depth, "A")))
        work.append((run, deciding, depths))
        named.append({"set": run["set"], "field": run["field"], "deciding": deciding,
                      "units_judged": not units_failed(run),
                      "depths": {label: named_of(depth, choice) for label, depth, choice in depths}})
    _write(out_dir / "named.json", _json({"schema": NAMED_SCHEMA, "files": named}))

    files = []
    for run, deciding, depths in work:                          # now half B
        check_grades(run, "B")
        has_wrong = any(row["grade"] == 0 for q in run["questions"] if not q["refused"] for row in q["results"])
        files.append({
            "set": run["set"], "field": run["field"], "deciding": deciding, "counts": counts(run),
            "rises": rises(run), "units_checked": run["units_checked"], "units_judged": not units_failed(run),
            "units_failed": units_failed(run), "holds_judged_wrong": has_wrong,
            "depths": {label: judge_depth(depth, choice, has_wrong, count) for label, depth, choice in depths},
        })
    deciding_verdicts = [f["depths"]["whole"]["verdict"]["balanced"] for f in files if f["deciding"]]
    result = {"schema": RESULT_SCHEMA, "seed": SEED, "draws": count, "settings": SETTINGS, "files": files,
              "sentence": sentence(deciding_verdicts) if len(deciding_verdicts) == 3 else None}
    _write(out_dir / "result.json", _json(result))
    _write(out_dir / "table.md", table(result))
    return result


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"


def _write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


# ---- the table ------------------------------------------------------------

def _f(value, places=4):
    return "-" if value is None else f"{value:.{places}f}"


def _setting(setting):
    if not setting:
        return "-"
    values = ", ".join(f"{k}={v:g}" if _number(v) else f"{k}={v}" for k, v in setting["values"].items())
    return f"({setting['letter']}) {values}"


def _line(label, f, gap=None):
    if f is None:
        return f"| {label} | - | - | - | - | - | - | - | - | - |"
    nothing = f.get("nothing_there")
    there = "-" if not nothing else " / ".join(
        f"{_f(n['shown_mean'], 2)} ({_f(n['shown_median'], 1)}, {_f(n['empty_share'], 2)})"
        for n in (nothing["missed"], nothing["no_answer"]))
    spread = "-" if gap is None else f"{_f(gap['mean'])} [{_f(gap['low'])}, {_f(gap['high'])}]"
    return (f"| {label} | {_f(f.get('F'))} | {_f(f.get('precision'))} | {_f(f.get('recall'))} | {_f(f.get('harm'))} "
            f"| {_f(f.get('kept'), 2)} | {_f(f.get('bytes'), 0)} | {_f(f.get('unit_recall'))} | {spread} | {there} |")


def _block(block):
    lines = ["| what | F | precision | recall | harm | kept | bytes | recall by units (information) "
             "| F minus the fixed number [95 %] "
             "| nothing there: missed / no answer, shown mean (median, share empty) |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    fixed = block["fixed"]
    lines.append(_line(f"best fixed number {_setting(fixed and fixed['setting'])}", fixed))
    for label, held in [("**named cut**", block["cut"]), *((f"best of ({k})", v) for k, v in
                                                           block["by_letter"].items())]:
        if held and held.get("over_limit"):
            label += " [over the harm limit on half A]"
        lines.append(_line(f"{label} {_setting(held and held['setting'])}", held and held["cut"],
                           held and held["minus_fixed"].get("F")))
    lines.append(_line("oracle", block["oracle"]))
    over = block["changed_over"]
    if over:
        lines.append(f"\nHalves changed over, {_setting(over['setting'])}: F {_f(over['cut'].get('F'))} against "
                     f"{_f(over['fixed'].get('F'))}, harmed {over['cut']['harmed']} against {over['fixed']['harmed']}.")
    return lines


def table(result):
    lines = [f"# {RESULT_SCHEMA}", "",
             f"{result['settings']} settings. Chosen on half A, judged on half B (totals only). Intervals: 95 %, "
             f"{result['draws']} draws, seed {result['seed']}."]
    for held in result["files"]:
        lines += ["", f"## Set {held['set']}, field {held['field']} ({'decides' if held['deciding'] else 'shown'})",
                  "", "| count | half A | half B |", "| --- | --- | --- |"]
        for key in ("questions", "refused", "no_answer", "empty_list", "units_null", "held_zero", "asked_zero"):
            lines.append(f"| {key} | {held['counts']['A'][key]} | {held['counts']['B'][key]} |")
        lines += ["", f"Deciding score rises: {held['rises']['places']} places in {held['rises']['lists']} lists. "
                  f"Units checked: {json.dumps(held['units_checked'], sort_keys=True)}."]
        if not held["units_judged"]:
            lines.append(f"(e) and (eb) are NOT judged on this file: {'; '.join(held['units_failed'])}.")
        for label, depth in held["depths"].items():
            for view, aims in depth["views"].items():
                note = ""
                if view == "second reading" and not held["holds_judged_wrong"]:
                    note = " (no result judged wrong: recall and harm alone)"
                if view == "grade 2 or 1":
                    note = " (information, never deciding)"
                for aim, block in aims.items():
                    lines += ["", f"### {label} list, {view}{note}, aim {aim}", "", *_block(block)]
        lines += ["", f"### Marks{'' if held['deciding'] else ' (shown; they decide nothing)'}", "",
                  "| list | aim | first reading | second reading | verdict |", "| --- | --- | --- | --- | --- |"]
        for label, depth in held["depths"].items():
            first, second = depth["marks"]["decides"], depth["marks"]["second reading"]
            for aim in AIMS:
                lines.append(f"| {label} | {aim} | {first[aim]} | {second[aim] if second else '-'} "
                             f"| {depth['verdict'][aim]} |")
    lines += ["", "## The sentence", "",
              result["sentence"] or "Not given: three deciding files are needed."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("shown", nargs="*", help=f"run files of the schema {RUN_SCHEMA} that are shown only")
    parser.add_argument("--deciding", action="append", default=[], help="a run file that decides its set; up to three")
    parser.add_argument("--out", required=True, help="folder for named.json, result.json and table.md")
    args = parser.parse_args(argv)
    if not args.shown and not args.deciding:
        parser.error("give a run file")
    began = time.time()
    try:
        runs = []
        for path, deciding in [(p, True) for p in args.deciding] + [(p, False) for p in args.shown]:
            with open(path, encoding="utf-8") as handle:
                runs.append((json.load(handle), deciding))
        result = measure(runs, args.out)
    except (OSError, BadRun, json.JSONDecodeError) as error:
        print(f"not measured: {error}", file=sys.stderr)
        return 1
    print(table(result), end="")
    print(f"{time.time() - began:.0f} s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
