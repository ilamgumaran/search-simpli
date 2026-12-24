#!/usr/bin/env python3
"""Where should a ranked list of results end? Several cuts, and what each costs and saves.

S8-T21 (docs/tasks/S8-T21.md), step 2 of HYP-7 (S8-T19). The program reads run
files of the schema `list-cut-run-v1` (made by S8-T20), ends every list in every
way of CUTS at every value of its grids, and writes a `list-cut-result-v1` JSON
file and a Markdown table. It never calls the engine. It gives figures and no
verdict.

A cut is a function of one question's list (and its `bound`) to the number `n`
of rows kept. It is handed a copy that holds scores, lexical scores, byte sizes
and the bound, and no grade, unit or count of relevant things.

Cuts, with `first` the first row's score:
- fixed(k): the first k rows.
- share_of_best(r): rows with score >= r * first.
- largest_gap(m): ends before the largest fall between neighbours among the
  first m + 1 rows, the first such fall when several are equal.
- share_of_bound(r): rows with lexical >= r * bound; "cannot" where the bound or
  any row's lexical score is null.
- bound_and_best(r, s): rows that pass share_of_bound(r) and share_of_best(s).
- none: every row.
Lexical scores need not fall down the list, so the rows that pass a lexical test
need not stand together. The list then ends after the last row that passes: every
passing row is kept, and so are the failing rows above it.
The thresholds are compared as `score * 100 >= percent * first`, so nothing is
divided by a score. A first score of 0 keeps the rows of score 0; a negative
first score keeps nothing under share_of_best (no row reaches r * first). A
bound of 0 or below is used the same way. Falls between scores are compared
exactly as binary64 numbers.

Four views of "relevant", each named, none a default: strict (grade 2) or
lenient (grade 2 or 1), crossed with rows not judged counted as not relevant or
left out before measuring. In the views that leave them out the cut still sees
the whole list; `rows_sent` and `bytes_sent` are what the cut keeps, and
`rows_kept` and `bytes_kept` count the judged rows among them.

For one question and one cut: precision is relevant rows kept over rows kept
(none where nothing is kept); recall is relevant units kept over relevant units
in the whole list (none where the list holds none); the harmonic mean is none
where the list holds no relevant unit, and 0 where it holds one and none is
kept; harm is 1 where the list holds one and none is kept.

Questions marked `refused` are left out of every figure and counted. Questions a
cut "cannot" do are left out of that cut's figures and counted, and a difference
between two cuts is over the questions both can do. `no_answer` questions have
their own count of rows; `nothing_relevant` is the other questions whose list
holds no relevant unit. `kept_none` counts lists that had rows and kept none.

The setting of a cut is chosen on one half by the best mean harmonic mean (means
within 1e-12 are a tie, which goes to the setting that keeps more rows there,
then to the first of the grid) and judged on the other. `fixed` chosen the same
way is the baseline "best fixed". The oracle keeps, for each question, the
smallest n with that question's best harmonic mean (0 where nothing is
relevant); it reads grades and is no cut.

Intervals: 95 % by resampling questions, DRAWS draws from random.Random(SEED).
Each draw takes, for each half in the interval in the order A, B, as many
question positions as that half has, with replacement; the value is the mean of
the half's mean differences. The interval runs from the sorted draws' place
DRAWS * 25 // 1000 to the place the same distance from the end.
"""

from __future__ import annotations

import argparse
import functools
import itertools
import json
import math
import random
import sys
import time
from collections import namedtuple

RUN_SCHEMA = "list-cut-run-v1"
RESULT_SCHEMA = "list-cut-result-v1"
SEED = 20261224
DRAWS = 10000
TIE = 1e-12
HALVES = ("A", "B")
OTHER = {"A": "B", "B": "A"}

# name: (lowest relevant grade, are rows not judged left out before measuring)
VIEWS = {
    "strict, unjudged not relevant": (2, False),
    "strict, unjudged left out": (2, True),
    "lenient, unjudged not relevant": (1, False),
    "lenient, unjudged left out": (1, True),
}

# What a cut is given: nothing else of the question.
Row = namedtuple("Row", "score lexical bytes")
Seen = namedtuple("Seen", "rows bound")
# What one question measures at one n.
Measure = namedtuple("Measure", "rows_kept bytes_kept relevant_rows relevant_units precision recall "
                                "harmonic harm rows_sent bytes_sent")


class BadRun(ValueError):
    """A run file that is not of the schema."""


# ---- the cuts -------------------------------------------------------------

def _percent(r):
    return round(r * 100)


def _passes_best(row, first, percent):
    return row.score * 100 >= percent * first


def _passes_bound(row, bound, percent):
    return row.lexical * 100 >= percent * bound


def _to_last(rows, passes):
    for i in range(len(rows) - 1, -1, -1):
        if passes(rows[i]):
            return i + 1
    return 0


def _no_bound(seen):
    return seen.bound is None or any(row.lexical is None for row in seen.rows)


def cut_fixed(seen, k):
    return min(k, len(seen.rows))


def cut_share_of_best(seen, r):
    percent = _percent(r)
    return _to_last(seen.rows, lambda row: _passes_best(row, seen.rows[0].score, percent))


def cut_largest_gap(seen, m):
    rows = seen.rows
    falls = [rows[i].score - rows[i + 1].score for i in range(min(m, len(rows) - 1))]
    return falls.index(max(falls)) + 1 if falls else len(rows)


def cut_share_of_bound(seen, r):
    """None is "cannot"."""
    if _no_bound(seen):
        return None
    percent = _percent(r)
    return _to_last(seen.rows, lambda row: _passes_bound(row, seen.bound, percent))


def cut_bound_and_best(seen, r, s):
    if _no_bound(seen):
        return None
    of_bound, of_best = _percent(r), _percent(s)
    return _to_last(seen.rows, lambda row: _passes_best(row, seen.rows[0].score, of_best)
                    and _passes_bound(row, seen.bound, of_bound))


def cut_none(seen):
    return len(seen.rows)


Cut = namedtuple("Cut", "name grid function")   # grid: {setting name: values}

BOUND_SHARES = tuple(i / 100 for i in range(5, 100, 5))
BEST_SHARES = BOUND_SHARES + (0.99,)

CUTS = (
    Cut("fixed", {"k": tuple(range(1, 101))}, cut_fixed),
    Cut("share_of_best", {"r": BEST_SHARES}, cut_share_of_best),
    Cut("largest_gap", {"m": (5, 10, 20, 50, 100)}, cut_largest_gap),
    Cut("share_of_bound", {"r": BOUND_SHARES}, cut_share_of_bound),
    Cut("bound_and_best", {"r": BOUND_SHARES, "s": BEST_SHARES}, cut_bound_and_best),
    Cut("none", {}, cut_none),
)
BASELINE = "fixed"


def settings_of(cut):
    names = list(cut.grid)
    return [dict(zip(names, values)) for values in itertools.product(*(cut.grid[n] for n in names))]


def seen_by_a_cut(question):
    """The copy a cut is handed."""
    return Seen(tuple(Row(x["score"], x["lexical"], x["bytes"]) for x in question["results"]), question["bound"])


def apply_cut(cut, seen, settings):
    n = cut.function(seen, **settings)
    if n is not None and not 0 <= n <= len(seen.rows):
        raise ValueError(f"cut {cut.name} kept {n} rows of {len(seen.rows)}")
    return n


# ---- reading --------------------------------------------------------------

def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def check_run(run):
    """The run, or BadRun naming the question."""
    if not isinstance(run, dict) or run.get("schema") != RUN_SCHEMA:
        raise BadRun(f"the schema is not {RUN_SCHEMA}")
    if not isinstance(run.get("questions"), list):
        raise BadRun("questions is not a list")
    for question in run["questions"]:
        q = question.get("q")

        def need(held, what):
            if not held:
                raise BadRun(f"question {q}: {what}")

        need(isinstance(q, str), "q is not a string")
        need(question.get("half") in HALVES, "half is not A or B")
        for key in ("no_answer", "refused"):
            need(isinstance(question.get(key), bool), f"{key} is not true or false")
        need("bound" in question and (question["bound"] is None or _number(question["bound"])),
             "bound is not a number or null")
        need(isinstance(question.get("results"), list), "results is not a list")
        previous = math.inf
        for row in question["results"]:
            need(_number(row.get("score")), "a score is not a number")
            need("lexical" in row and (row["lexical"] is None or _number(row["lexical"])),
                 "a lexical score is not a number or null")
            need(type(row.get("bytes")) is int and row["bytes"] >= 0, "bytes is not a count")
            need("grade" in row and (row["grade"] is None or (type(row["grade"]) is int and row["grade"] in (0, 1, 2))),
                 "a grade is not 2, 1, 0 or null")
            need(isinstance(row.get("unit"), str), "a unit is not a string")
            need(row["score"] <= previous, "the scores rise down the list")
            previous = row["score"]
    return run


def read_run(path):
    with open(path, encoding="utf-8") as handle:
        return check_run(json.load(handle))


# ---- measures of one question ---------------------------------------------

def harmonic_mean(relevant_rows, rows, units_kept, units):
    """None where the whole list holds no relevant unit; 0 where none is kept."""
    if not units:
        return None
    if not units_kept:
        return 0.0
    # 2PR / (P + R) with P = relevant_rows / rows and R = units_kept / units, as one division of
    # whole numbers, so that equal values are equal to the last place.
    return 2 * relevant_rows * units_kept / (relevant_rows * units + units_kept * rows)


def measures(results, view):
    """[Measure at n = 0, 1, ..., len(results)] in one view."""
    lowest, leave_out = VIEWS[view]

    def relevant(row):
        return row["grade"] is not None and row["grade"] >= lowest

    units = len({row["unit"] for row in results if relevant(row)})
    kept = set()
    rows = size = hits = sent = 0
    out = []
    for n in range(len(results) + 1):
        if n:
            row = results[n - 1]
            sent += row["bytes"]
            if not (leave_out and row["grade"] is None):
                rows += 1
                size += row["bytes"]
                if relevant(row):
                    hits += 1
                    kept.add(row["unit"])
        out.append(Measure(rows, size, hits, len(kept),
                           hits / rows if rows else None,
                           len(kept) / units if units else None,
                           harmonic_mean(hits, rows, len(kept), units),
                           (0 if kept else 1) if units else None,
                           n, sent))
    return out


def oracle_n(table):
    """The smallest n with the best harmonic mean; 0 where nothing is relevant."""
    if table[0].harmonic is None:
        return 0
    return max(range(len(table)), key=lambda n: (table[n].harmonic, -n))


# ---- over questions -------------------------------------------------------

def mean_of(values):
    """{mean, over}, leaving out None."""
    held = [v for v in values if v is not None]
    return {"mean": math.fsum(held) / len(held) if held else None, "over": len(held)}


MEANS = ("rows_kept", "bytes_kept", "relevant_rows", "relevant_units", "precision", "recall", "harmonic", "harm",
         "rows_sent", "bytes_sent")
DIFFERENCES = ("harmonic", "precision", "recall", "harm", "rows_kept", "bytes_kept", "rows_sent", "bytes_sent")


def figures(got, no_answer):
    """`got`: one Measure a question; `no_answer`: the flag of each, in the same order."""
    columns = list(zip(*got)) if got else [()] * len(Measure._fields)
    out = {name: mean_of(columns[Measure._fields.index(name)]) for name in MEANS}
    out["questions"] = len(got)
    out["no_precision"] = sum(m.precision is None for m in got)
    out["no_recall"] = sum(m.recall is None for m in got)
    for label, group in (("no_answer", [m for m, flag in zip(got, no_answer) if flag]),
                         ("nothing_relevant", [m for m, flag in zip(got, no_answer) if not flag and m.recall is None])):
        out[label] = {"questions": len(group), "rows_kept": mean_of([m.rows_kept for m in group]),
                      "rows_sent": mean_of([m.rows_sent for m in group])}
    return out


@functools.lru_cache(maxsize=16)
def draws(sizes, count, seed):
    """`count` draws of positions, one tuple of positions for each size in turn."""
    r = random.Random(seed)
    ranges = [range(n) for n in sizes]
    return tuple(tuple(r.choices(places, k=len(places)) for places in ranges) for _ in range(count))


def interval(strata, count=DRAWS, seed=SEED):
    """The mean of the strata's means of differences, and its 95 % interval.

    `strata`: one list of differences for a half, or two for both (A, then B).
    None where a stratum is empty."""
    over = sum(map(len, strata))
    if not all(strata):
        return {"mean": None, "over": over, "low": None, "high": None}
    mean = math.fsum(math.fsum(s) / len(s) for s in strata) / len(strata)
    if len({x for s in strata for x in s}) == 1:        # every draw gives this number
        return {"mean": mean, "over": over, "low": mean, "high": mean}
    getters = [s.__getitem__ for s in strata]
    sizes = tuple(map(len, strata))
    means = sorted(sum(sum(map(get, places)) / n for get, places, n in zip(getters, drawn, sizes)) / len(strata)
                   for drawn in draws(sizes, count, seed))
    edge = count * 25 // 1000
    return {"mean": mean, "over": over, "low": means[edge], "high": means[count - 1 - edge]}


def differences(pairs, count, seed):
    """`pairs`: for each half judged, [(Measure of the cut, Measure of the baseline)] of one question each."""
    out = {}
    for name in DIFFERENCES:
        at = Measure._fields.index(name)
        out[name] = interval([[a[at] - b[at] for a, b in half if a[at] is not None and b[at] is not None]
                              for half in pairs], count, seed)
    return out


# ---- one run --------------------------------------------------------------

def mean_of_two(one, two):
    """Figure by figure; null where either half has none; `over` and the counts are added."""
    if isinstance(one, dict):
        if "mean" in one:
            both = one["mean"] is not None and two["mean"] is not None
            return {"mean": (one["mean"] + two["mean"]) / 2 if both else None, "over": one["over"] + two["over"]}
        return {key: mean_of_two(one[key], two[key]) for key in one}
    return one + two


def choose(settings_figures):
    """Position of the chosen setting; `settings_figures`: (mean harmonic or None, rows sent) each."""
    held = [mean for mean, _ in settings_figures if mean is not None]
    if not held:
        return None
    best = max(held)
    tied = [i for i, (mean, _) in enumerate(settings_figures) if mean is not None and mean >= best - TIE]
    return max(tied, key=lambda i: (settings_figures[i][1], -i))


def groups(questions, tables):
    out = {}
    for half in HALVES:
        held = [(i, q) for i, q in enumerate(questions) if q["half"] == half]
        used = [(i, q) for i, q in held if not q["refused"]]
        lexical = [[x["lexical"] for x in q["results"]] for _, q in used]
        out[half] = {
            "questions": len(held),
            "refused": len(held) - len(used),
            "no_answer": sum(q["no_answer"] for _, q in used),
            "empty_list": sum(not q["results"] for _, q in used),
            "bound_null": sum(q["bound"] is None for _, q in used),
            "lexical_null": sum(None in values for values in lexical),
            "lexical_rises": sum(None not in values and any(b > a for a, b in zip(values, values[1:]))
                                 for values in lexical),
            "first_score_not_positive": sum(bool(q["results"]) and q["results"][0]["score"] <= 0 for _, q in used),
            "nothing_relevant": {view: sum(not q["no_answer"] and tables[view][i][0].recall is None for i, q in used)
                                 for view in VIEWS},
        }
    return out


def evaluate(run, count=DRAWS, seed=SEED, cuts=None):
    """The result of one run (checked): every setting on both halves, the chosen ones, the oracle."""
    cuts = CUTS if cuts is None else cuts
    questions = run["questions"]
    halves = {h: [i for i, q in enumerate(questions) if q["half"] == h and not q["refused"]] for h in HALVES}
    used = halves["A"] + halves["B"]
    seen = {i: seen_by_a_cut(questions[i]) for i in used}
    tables = {view: {i: measures(questions[i]["results"], view) for i in used} for view in VIEWS}

    kept = {}       # cut name: for each setting, {question: n or None}
    for cut in cuts:
        kept[cut.name] = [{i: apply_cut(cut, seen[i], s) for i in used} for s in settings_of(cut)]

    out_cuts = {}
    for cut in cuts:
        rows = []
        for settings, ns in zip(settings_of(cut), kept[cut.name]):
            able = {h: [i for i in halves[h] if ns[i] is not None] for h in HALVES}
            rows.append({
                "settings": settings,
                "cannot": {h: len(halves[h]) - len(able[h]) for h in HALVES},
                "kept_none": {h: sum(ns[i] == 0 and bool(seen[i].rows) for i in able[h]) for h in HALVES},
                "figures": {view: {h: figures([tables[view][i][ns[i]] for i in able[h]],
                                              [questions[i]["no_answer"] for i in able[h]]) for h in HALVES}
                            for view in VIEWS},
            })
        out_cuts[cut.name] = {"settings": rows}

    oracle = {view: {i: oracle_n(tables[view][i]) for i in used} for view in VIEWS}
    out_oracle = {}
    for view in VIEWS:
        out_oracle[view] = {h: figures([tables[view][i][oracle[view][i]] for i in halves[h]],
                                       [questions[i]["no_answer"] for i in halves[h]]) for h in HALVES}
        out_oracle[view]["mean_of_the_two"] = mean_of_two(out_oracle[view]["A"], out_oracle[view]["B"])

    def chosen_on(name, view, half):
        rows = out_cuts[name]["settings"]
        return choose([(r["figures"][view][half]["harmonic"]["mean"], r["figures"][view][half]["rows_sent"]["mean"])
                       for r in rows])

    best_fixed = {view: {h: chosen_on(BASELINE, view, h) for h in HALVES} for view in VIEWS}
    for cut in cuts:
        chosen = {}
        for view in VIEWS:
            judged, against_fixed, against_oracle = {}, [], []
            for half in HALVES:             # the half judged
                from_half = OTHER[half]
                at = chosen_on(cut.name, view, from_half)
                if at is None:
                    judged[half] = None
                    continue
                row = out_cuts[cut.name]["settings"][at]
                ns = kept[cut.name][at]
                able = [i for i in halves[half] if ns[i] is not None]
                base_at = best_fixed[view][from_half]
                fixed_pairs = [] if base_at is None else [
                    (tables[view][i][ns[i]], tables[view][i][kept[BASELINE][base_at][i]]) for i in able]
                oracle_pairs = [(tables[view][i][ns[i]], tables[view][i][oracle[view][i]]) for i in able]
                against_fixed.append(fixed_pairs)
                against_oracle.append(oracle_pairs)
                judged[half] = {
                    "chosen_on": from_half,
                    "settings": row["settings"],
                    "cannot": row["cannot"][half],
                    "kept_none": row["kept_none"][half],
                    "figures": row["figures"][view][half],
                    "minus_best_fixed": differences([fixed_pairs], count, seed),
                    "minus_oracle": differences([oracle_pairs], count, seed),
                }
            both = None
            if judged["A"] is not None and judged["B"] is not None:
                both = {
                    "cannot": judged["A"]["cannot"] + judged["B"]["cannot"],
                    "kept_none": judged["A"]["kept_none"] + judged["B"]["kept_none"],
                    "figures": mean_of_two(judged["A"]["figures"], judged["B"]["figures"]),
                    "minus_best_fixed": differences(against_fixed, count, seed),
                    "minus_oracle": differences(against_oracle, count, seed),
                }
            chosen[view] = {"judged_on_A": judged["A"], "judged_on_B": judged["B"], "mean_of_the_two": both}
        out_cuts[cut.name]["chosen"] = chosen

    return {"set": run.get("set"), "field": run.get("field"), "top_k": run.get("top_k"),
            "groups": groups(questions, tables), "cuts": out_cuts, "oracle": out_oracle}


def result_of(runs, count=DRAWS, seed=SEED):
    return {"schema": RESULT_SCHEMA, "seed": seed, "draws": count, "views": list(VIEWS),
            "runs": [evaluate(run, count, seed) for run in runs]}


def to_json(result):
    return json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"


# ---- the table ------------------------------------------------------------

def _f(value, places=4):
    return "-" if value is None else f"{value:.{places}f}"


def _said(judged):
    if judged is None:
        return "-"
    return ", ".join(f"{k}={v:g}" for k, v in judged["settings"].items()) or "(no setting)"


def _rows(f):
    return f"{_f(f['rows_kept']['mean'], 2)} ({_f(f['rows_sent']['mean'], 2)})"


def _bytes(f):
    return f"{_f(f['bytes_kept']['mean'], 0)} ({_f(f['bytes_sent']['mean'], 0)})"


def table(result):
    """The short Markdown table: the chosen settings and what they gave on the other half."""
    lines = [f"# {RESULT_SCHEMA}", "",
             f"Intervals: 95 %, {result['draws']} draws of questions, seed {result['seed']}. "
             "Rows and bytes kept are those of ruling 6 (judged ones only where the view leaves the others "
             "out); in brackets all that the cut sends. Harm: share of the questions with something relevant "
             "in the whole list where the cut kept none of it."]
    for run in result["runs"]:
        lines += ["", f"## Set {run['set']} (field {run['field']}, top_k {run['top_k']})", "",
                  "| group | half A | half B |", "| --- | --- | --- |"]
        g = run["groups"]
        for key in ("questions", "refused", "no_answer", "empty_list", "bound_null", "lexical_null", "lexical_rises",
                    "first_score_not_positive"):
            lines.append(f"| {key} | {g['A'][key]} | {g['B'][key]} |")
        for view in result["views"]:
            lines.append(f"| nothing relevant ({view}) | {g['A']['nothing_relevant'][view]} "
                         f"| {g['B']['nothing_relevant'][view]} |")
        for view in result["views"]:
            lines += ["", f"### View: {view}", "",
                      "| cut | setting chosen on A / on B | harmonic mean judged on B / on A / mean "
                      "| minus best fixed [95 %] | harm | rows kept (sent) | bytes kept (sent) "
                      "| rows sent, no_answer / nothing relevant | cannot | kept none |",
                      "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
            for name, cut in run["cuts"].items():
                c = cut["chosen"][view]
                a, b, both = c["judged_on_A"], c["judged_on_B"], c["mean_of_the_two"]
                on_b = b["figures"]["harmonic"]["mean"] if b else None
                on_a = a["figures"]["harmonic"]["mean"] if a else None
                if both is None:
                    lines.append(f"| {name} | {_said(b)} / {_said(a)} | {_f(on_b)} / {_f(on_a)} / - "
                                 "| - | - | - | - | - | - | - |")
                    continue
                f, d = both["figures"], both["minus_best_fixed"]["harmonic"]
                gap = ("(the baseline)" if name == BASELINE
                       else f"{_f(d['mean'])} [{_f(d['low'])}, {_f(d['high'])}]")
                lines.append(
                    f"| {name} | {_said(b)} / {_said(a)} | {_f(on_b)} / {_f(on_a)} / {_f(f['harmonic']['mean'])} "
                    f"| {gap} | {_f(f['harm']['mean'])} | {_rows(f)} | {_bytes(f)} "
                    f"| {_f(f['no_answer']['rows_sent']['mean'], 2)} / "
                    f"{_f(f['nothing_relevant']['rows_sent']['mean'], 2)} | {both['cannot']} | {both['kept_none']} |")
            o = run["oracle"][view]
            f = o["mean_of_the_two"]
            lines.append(
                f"| oracle (reads grades; no cut) | each question's own | {_f(o['B']['harmonic']['mean'])} / "
                f"{_f(o['A']['harmonic']['mean'])} / {_f(f['harmonic']['mean'])} | - | {_f(f['harm']['mean'])} "
                f"| {_rows(f)} | {_bytes(f)} | {_f(f['no_answer']['rows_sent']['mean'], 2)} / "
                f"{_f(f['nothing_relevant']['rows_sent']['mean'], 2)} | - | - |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", help=f"run files of the schema {RUN_SCHEMA}; each is measured apart")
    parser.add_argument("--json", required=True, help=f"where to write the {RESULT_SCHEMA} file")
    parser.add_argument("--markdown", help="where to write the table (it is printed too)")
    args = parser.parse_args(argv)
    began = time.time()
    try:
        runs = [read_run(path) for path in args.runs]
    except (OSError, BadRun, json.JSONDecodeError) as error:
        print(f"cannot read a run file: {error}", file=sys.stderr)
        return 1
    result = result_of(runs)
    text = table(result)
    with open(args.json, "w", encoding="utf-8") as handle:
        handle.write(to_json(result))
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as handle:
            handle.write(text)
    print(text, end="")
    print(f"{time.time() - began:.0f} s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
