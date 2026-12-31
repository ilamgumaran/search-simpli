#!/usr/bin/env python3
"""HYP-7b: where a list ends, on fresh questions (S8-T51).

    fresh_cuts.py --set DIR --out FOLDER [--searchd PATH]
    fresh_cuts.py --set DIR --out FOLDER --judging-run --named FILE --named-sha256 HEX
                  --frozen-commit HEX [--lower-factor F]

The page docs/vision/research-track/hyp-7b-on-fresh-questions.md is the
specification, with docs/vision/research-track/hyp-7-where-a-list-ends.md for
the candidates. DIR is a set's folder (research/sets/README.md). The list is
today's, from `Model` of small_layer.py, first 100; the cuts, F, the oracle, the
choice and the interval are the functions of list_cut.py, unchanged. The split
is HYP-9's (word_weights.py).

The first form runs the checks, chooses the number and the cut on the ordinary
tuning questions of both parts, and writes `hyp7b-named.json` and its SHA-256.
It reads no mark of a judging question; check 4 alone reads their texts and tells
yes or no. The second form runs the checks and names again, refuses unless the
bytes are the named file's, writes `hyp7b-judging.json` before it prints
anything, then `hyp7b-shown.json`. Of judging questions only counts and totals
are printed or written. FOLDER lies outside the repository and the set, and no
file is written onto an existing one.

Places where the page leaves something open are marked OPEN(n) and listed in the
task file's Report.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _folder in (ROOT / "src", ROOT / "scripts", ROOT / "scripts" / "research"):
    sys.path.insert(0, str(_folder))

import list_cut  # noqa: E402
import public_set_run as public  # noqa: E402
import small_layer as base  # noqa: E402
import word_weights as words  # noqa: E402
from search_platform import core  # noqa: E402

Refused = base.Refused

DEEP = 100
EPS = list_cut.EPS
AIMS = ("balanced", "broad", "strict", "short")
DEPTHS = (("whole", None), ("first 10", 10))
NAMED_FILE, DIGEST_FILE = "hyp7b-named.json", "hyp7b-named.sha256"
JUDGING_RECORD, SHOWN_RECORD, ENGINE_RECORD = "hyp7b-judging.json", "hyp7b-shown.json", "hyp7b-engine.json"
HALF = {words.TUNING: "A", words.JUDGING: "B"}


# ---------------------------------------------------------------- today's list and the unit

def list_of(model, text: str, factor: float | None = None):
    """Today's ranking; with `factor`, HYP-9's lower weight (shown only)."""
    return words.today_list(model, text) if factor is None else words.weighed(model, text, factor)


def units(model, text: str, factor: float | None = None) -> dict:
    """`held` and `asked` as HYP-7's page defines them and says a unit is read, from the same `Model`.
    With `factor`, a listed word's weight takes it; no factor where every word of the question is listed,
    as for the list (word_weights.weighed)."""
    tokens = core.tokenize(text)
    groups = model.groups(tokens) if tokens else {}
    held, none = [], []
    if factor is not None and all(w in words.LISTED for w in tokens):
        factor = None
    for word in sorted(set(tokens)):        # two words with the same forms count twice
        g = 1.0 if factor is None else words.weight_of(word, factor, words.LISTED, frozenset())
        present = [(m, w) for m, w in model.members(word, groups) if model.df.get(m, 0) > 0]
        if present:
            most = max(model.df[m] for m, _ in present)
            held.append(g * max(w for _, w in present) * base.idf(model.n, most))
        else:
            none.append(g * base.idf(model.n, 0))
    return {"held": math.fsum(held), "asked": math.fsum(held) + math.fsum(none)}


def text_scores(ranked) -> list[float]:
    """What each passage's text gives: its score less the file name's part, if it received one."""
    return [ranked.scores[at] - ranked.received.get(at, 0.0) for at in ranked.order]


def whole_place(chunk: dict, answers) -> bool:
    return any(chunk["path"] == a["path"] and chunk["start_line"] <= a["start_line"]
               and chunk["end_line"] >= a["end_line"] for a in answers)


def rows_of(part, question, factor=None, whole=False) -> tuple[list[dict], dict, list[int]]:
    """A run file's `results` and `units` for one question. A question whose marks were not read has rows
    without a grade, so that nothing can count them."""
    model = part.model
    ranked = list_of(model, question.text, factor)
    order, scores = ranked.order[:DEEP], ranked.scores
    right = None if question.answers is None else part.right_all(question)
    rows = []
    for at in order:
        row = {"score": scores[at], "lexical": scores[at], "bytes": len(model.chunks[at]["text"].encode("utf-8")),
               "unit": model.ids[at]}
        if right is not None:
            row["grade"] = 2 if at in right and (not whole or whole_place(model.chunks[at], question.answers)) else 0
        rows.append(row)
    return rows, units(model, question.text, factor), order


def run_of(part, questions, units_judged: bool, factor=None, whole=False) -> dict:
    """A run file of list_cut.py's schema, made in memory: its `half` is A for tuning and B for judging.
    Where checks 3 or 4 fail, `units_checked` says so, and list_cut.py leaves (e) and (eb) out."""
    out = []
    for q in questions:
        rows, unit, _ = rows_of(part, q, factor, whole)
        out.append({"half": HALF[q.half], "refused": False, "no_answer": q.answers == [], "units": unit,
                    "results": rows})
    n = max(1, len(out))
    return {"field": "content", "questions": out, "units_checked": {"asked": n, "equal": n, "differing": 0,
                                                "above_tight": 0 if units_judged else 1}}


def by_id(questions):
    return sorted(questions, key=lambda q: q.id)


def depths_of(parts, units_judged: bool, keep=None, limit=None, factor=None, whole=False) -> dict:
    """{writer: list_cut.Depth} over the questions `keep` takes (by default the ordinary ones)."""
    keep = keep or (lambda q: q.ordinary)
    return {p.name: list_cut.Depth(run_of(p, by_id(q for q in p.questions if keep(q)), units_judged, factor, whole),
                                   limit) for p in parts}


# ---------------------------------------------------------------- the two parts together

def combined(rows: list[dict]) -> dict:
    """One question, one vote within a part: a mean is the mean of the parts' means; harmed questions and
    counts are added up. OPEN(3): a part with no counted question is left out of the means."""
    out = {"questions": sum(r["questions"] for r in rows), "harmed": sum(r["harmed"] for r in rows)}
    for name in ("F", "precision", "recall", "kept", "bytes"):
        held = [r[name] for r in rows if r["questions"]]
        out[name] = list_cut.mean(held)
    out["harm"] = out["harmed"] / out["questions"] if out["questions"] else None
    return out


def figures_of(depth, half: str, at: int, aim: str) -> dict:
    return list_cut.figures(depth.tables(half, "decides"), depth.ks_of(half, at, aim), depth.questions[half])


def pick(aim: str, rows: list[dict], limit=None):
    """list_cut.pick, and the added aim `short`: harm at most 10 %, the smallest mean kept, then page order."""
    if aim != "short":
        return list_cut.pick(aim, rows, limit)
    have = [i for i, f in enumerate(rows) if f["questions"] and 100 * f["harmed"] <= 10 * f["questions"]]
    if not have:
        return None
    least = min(rows[i]["kept"] for i in have)
    return next(i for i in have if rows[i]["kept"] <= least + EPS)


def choose(depths: dict, half: str) -> dict:
    """{aim: {fixed, cut, by_letter}} as positions in the settings, on the questions of one half of every
    part in `depths`. Balanced: the number of all 100 with the highest mean F; the cut among the settings of
    (b) to (f) that harm no more than it does, else among all."""
    first = next(iter(depths.values()))
    settings = first.settings
    fixed_at = [at for at, x in enumerate(settings) if x.cut.letter == "a"]
    others = [at for at, x in enumerate(settings) if x.cut.letter != "a"]
    letters = [cut.letter for cut in first.cuts if cut.letter != "a"]
    out = {}
    for aim in AIMS:
        rows = [combined([figures_of(d, half, at, aim) for d in depths.values()]) for at in range(len(settings))]
        chosen = pick(aim, [rows[at] for at in fixed_at])
        fixed = None if chosen is None else fixed_at[chosen]
        limit = None
        if aim == "balanced" and fixed is not None:
            limit = rows[fixed]["harmed"]

        def best(places):
            positions = [others[i] for i in places]
            got = pick(aim, [rows[at] for at in positions], None if limit is None else [limit] * len(positions))
            return None if got is None else positions[got]

        out[aim] = {"fixed": fixed, "cut": best(range(len(others))),
                    "by_letter": {letter: best([i for i, at in enumerate(others) if settings[at].cut.letter == letter])
                                  for letter in letters}}
    return out


def named_of(depths: dict, choice: dict) -> dict:
    depth = next(iter(depths.values()))
    return {aim: {"fixed": list_cut.said(depth, c["fixed"]), "cut": list_cut.said(depth, c["cut"]),
                  "by_letter": {letter: list_cut.said(depth, at) for letter, at in c["by_letter"].items()}}
            for aim, c in choice.items()}


# ---------------------------------------------------------------- the checks before anything counts

# HYP-7's worked examples: (scores, unit, (b) p=0.5, (c) g=0 B=0, (e) q=0.5, (f) J=1)
EXAMPLES = (
    ((10, 9, 8, 3, 2.5), 12, 3, 3, 3, 3),
    ((9, 5, 5, 1, 1), 12, 3, 1, 1, 1),
    ((5, 5, 5, 2), 12, 3, 3, 0, 3),
    ((7,), 12, 1, 1, 1, 1),
    ((7,), 20, 1, 1, 0, 1),
    ((10, 2), 12, 1, 1, 1, 2),
    ((), 12, 0, 0, 0, 0),
)
# OPEN(2): not of the page's table, but its rule "ties are never parted": (c) with B = 1 names 2 and the tie
# at 5 takes it to 3.
TIE = ((9, 5, 5, 1, 1), {"g": 0.0, "B": 1}, 3)


def cut_of(letter):
    return next(c for c in list_cut.CUTS if c.letter == letter)


def check_cuts() -> bool:
    """The table has 403 settings and the worked examples come out."""
    try:
        list_cut.count_settings(list_cut.CUTS)
    except list_cut.BadRun:
        return False
    named = (("b", {"p": 0.5}), ("c", {"g": 0.0, "B": 0}), ("e", {"q": 0.5, "unit": "held"}), ("f", {"J": 1}))
    for scores, unit, *wanted in EXAMPLES:
        seen = list_cut.Seen(tuple(map(float, scores)), {"held": float(unit), "asked": float(unit)})
        got = [list_cut.apply_cut(cut_of(letter), seen, values) for letter, values in named]
        if got != wanted:
            return False
    scores, values, wanted = TIE
    return list_cut.apply_cut(cut_of("c"), list_cut.Seen(tuple(map(float, scores)), None), values) == wanted


def invented_chunk(ident: str, text: str) -> dict:
    tokens = core.tokenize(text)
    return {"id": ident, "path": f"{ident}.md", "start_line": 1, "end_line": 1, "text": text,
            "terms": dict(Counter(tokens)), "length": len(tokens), "required_labels": []}


def check_unit_is_a_score() -> bool:
    """Invented passages of one length: the one that holds each word of the question once, with nothing for
    its name, scores exactly `held`."""
    texts = ["zorvik plamet quondo aaa bbb ccc", "zorvik ddd eee fff ggg hhh", "plamet quondo iii jjj kkk lll",
             "mmm nnn ooo ppp qqq rrr", "sss ttt uuu vvv www xxx"]
    model = base.Model([invented_chunk(f"zz{n}", t) for n, t in enumerate(texts)])
    for question in ("zorvik plamet quondo", "zorvik quondo nothingholds"):
        held = units(model, question)["held"]
        kept = [w for w in core.tokenize(question) if w in model.df]
        ranked = list_of(model, question)
        whole = [at for at in ranked.order if all(w in model.terms[at] for w in kept)]
        if not whole or not math.isclose(ranked.scores[whole[0]], held, rel_tol=1e-9):
            return False
    return True


def units_hold(parts) -> bool:
    """On every question of the set, both halves: a unit is there, and no passage's text gives more than
    2.2 x `held`. Reads no mark."""
    for part in parts:
        for q in part.questions:
            unit = units(part.model, q.text)
            if not all(isinstance(unit.get(k), float) and math.isfinite(unit[k]) for k in ("held", "asked")):
                return False
            if any(s > 2.2 * unit["held"] * (1 + 1e-9) + 1e-9 for s in text_scores(list_of(part.model, q.text))):
                return False
    return True


def lists_bytes(model, texts) -> bytes:
    """Lists, scores and units of some questions, as bytes."""
    out = []
    for text in texts:
        ranked = list_of(model, text)
        out.append([words.as_pairs(model, ranked), units(model, text)])
    return json.dumps(out, separators=(",", ":")).encode("utf-8")


def held_zero(depth, half: str) -> int:
    """The counted questions of a half (a right passage in the list) whose `held` is 0."""
    return sum(bool(table[0]) and seen.units["held"] == 0
               for table, seen in zip(depth.tables(half, "decides"), depth.seen[half]))


def checks_without_naming(parts) -> dict:
    """Checks 1 to 4, and the lists' half of check 5."""
    failed_lists, same = 0, True
    with tempfile.TemporaryDirectory() as folder:
        for part in [*parts, words.invented_part(Path(folder))]:
            texts = [q.text for q in by_id(q for q in part.questions if q.half == words.TUNING)]
            for text in texts:
                failed_lists += (words.as_pairs(part.model, list_of(part.model, text))
                                 != words.reference_list(part.index, text))
            again = base.Model(core.build_index(part.files)["chunks"])
            same = same and lists_bytes(part.model, texts) == lists_bytes(again, texts)
    return {"1": failed_lists == 0, "2": check_cuts(), "3": check_unit_is_a_score(), "4": units_hold(parts),
            "5": same}


def dumps(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"


def name(parts) -> tuple[dict, dict, dict]:
    """The checks and the choice on the tuning halves. Returns (the named record, {depth label: depths},
    {depth label: choice}). Checks 1, 2 and 5 failing judge nothing; 3 or 4 failing leaves (e) and (eb) out."""
    checks = checks_without_naming(parts)
    if not (checks["1"] and checks["2"] and checks["5"]):
        raise Refused("A check before anything counts failed: " + json.dumps(checks, sort_keys=True)
                      + ". Nothing is judged.")
    units_judged = checks["3"] and checks["4"]
    made = []
    for _ in range(2):          # check 5: the naming twice, each from lists of its own
        depths = {label: depths_of(parts, units_judged, limit=limit) for label, limit in DEPTHS}
        choices = {label: choose(depths[label], "A") for label, _ in DEPTHS}
        record = {"checks": checks, "units_judged": units_judged, "settings": sum(
            len(c.settings) for c in next(iter(depths["whole"].values())).cuts),
            "counts": words.counts_of(parts),
            "set": words.digests_of(parts),
            "held_zero": {w: held_zero(d, "A") for w, d in depths["whole"].items()},
            "missed_by_the_list": {w: sum(not t[0] for t in d.tables("A", "decides"))
                                   for w, d in depths["whole"].items()},
            "depths": {label: named_of(depths[label], choices[label]) for label, _ in DEPTHS}}
        made.append((record, depths, choices))
    if dumps(made[0][0]) != dumps(made[1][0]):
        raise Refused("A check before anything counts failed: two runs name differently. Nothing is judged.")
    return made[0]


# ---------------------------------------------------------------- the engine beside it

def engine_differs(parts, binary: Path, work: Path) -> dict:
    """On how many tuning questions the released engine's first 100 differ (paths and first lines)."""
    asked = differs = refused = 0
    work.mkdir(parents=True, exist_ok=True)
    for part in parts:
        index = work / f"index-{part.name}"
        public.checked(public.searchd(binary, ["index", str(part.files), "--out", str(index)], work), "index", work)
        for q in by_id(q for q in part.questions if q.half == words.TUNING):
            asked += 1
            engine = base.engine_list((binary, index), q, work)
            if engine is None:
                refused += 1
                continue
            here = [(part.model.paths[at], part.model.chunks[at]["start_line"])
                    for at in list_of(part.model, q.text).order[:DEEP]]
            differs += engine != here
    return {"asked": asked, "differs": differs, "refused": refused}


# ---------------------------------------------------------------- the marks

def entry(depth, half: str, aim: str, choice: dict, at=None):
    return list_cut.entry(depth, half, "decides", aim, choice["cut"] if at is None else at, choice["fixed"],
                          list_cut.DRAWS, False)


def aim_mark(aim: str, judged) -> bool:
    """HYP-7's marks of broad and strict (list_cut.step_mark), the size mark added to strict, and `short`."""
    if judged is None or not judged["cut"]["questions"]:
        return False
    cut, fixed = judged["cut"], judged["fixed"]
    if aim == "short":
        return 100 * cut["harmed"] <= 12 * cut["questions"] and cut["kept"] <= 0.8 * fixed["kept"] + EPS
    held = list_cut.step_mark(aim, judged) == "worth offering"
    return held and (aim != "strict" or cut["kept"] <= fixed["kept"] + EPS)


def verdict_of(depth, judged_choice: dict, swapped_choice: dict) -> dict:
    """One part's verdict on its ordinary judging questions, the marks of HYP-7 by list_cut."""
    judged = entry(depth, "B", "balanced", judged_choice)
    swapped = entry(depth, "A", "balanced", swapped_choice)
    tables = depth.tables("B", "decides")
    oracle = list_cut.figures(tables, list_cut.oracle_ks(tables), depth.questions["B"])
    fixed_F = judged and judged["fixed"]["F"]
    return {"verdict": list_cut.balanced_verdict(oracle["F"], fixed_F, judged, swapped), "cut": judged,
            "changed_over": swapped, "oracle_F": oracle["F"],
            "missed_by_the_list": sum(not t[0] and not q["no_answer"] for t, q in zip(tables, depth.questions["B"]))}


def sentence(verdicts: list[str]) -> str:
    if any(v in ("refuted", "the idea ends") for v in verdicts):
        return "the sentence falls"
    if len(verdicts) == 2 and all(v == "passed" for v in verdicts):
        return "the sentence stands"
    return "open"


def harm_line(verdicts: dict) -> str:
    said = []
    for writer, v in verdicts.items():
        e = v["cut"]
        if e:
            said.append(f"{writer}: the cut harms {e['cut']['harmed']}, the number {e['fixed']['harmed']}, "
                        f"of {e['cut']['questions']}")
        else:
            said.append(f"{writer}: no cut named")
    return "Harm, on the ordinary judging questions. " + "; ".join(said) + "."


# ---------------------------------------------------------------- shown, and never judged

def places_in(part, question, order, k: int) -> list[bool]:
    return [bool(set(order[:k]) & place) for place in part.right(question.answers)]


def named_k(depth, at, i: int, aim: str = "balanced"):
    return depth.ks_of("B", at, aim)[i]


def judged_questions(parts, keep):
    return {p.name: by_id(q for q in p.questions if q.half == words.JUDGING and keep(q)) for p in parts}


def two_places_kept(parts, units_judged, choice) -> dict:
    """Answers in two places: how often the cut keeps both, where the list held both."""
    keep = lambda q: q.half == words.JUDGING and q.kind == "two-places"   # noqa: E731
    depths = depths_of(parts, units_judged, keep)
    out = {}
    for p in parts:
        held = kept = 0
        for i, q in enumerate(judged_questions(parts, keep)[p.name]):
            order = list_of(p.model, q.text).order[:DEEP]
            if all(places_in(p, q, order, DEEP)):
                held += 1
                k = named_k(depths[p.name], choice["cut"], i)
                kept += all(places_in(p, q, order, k))
        out[p.name] = {"list_held_both": held, "cut_kept_both": kept}
    return out


def pair_questions(part, kind: str):
    """(a judging question with an answer, its partner)."""
    pairs: dict[str, list] = {}
    for q in part.questions:
        if q.half == words.JUDGING and q.kind == kind:
            pairs.setdefault(q.pair, []).append(q)
    out = []
    for pair in sorted(pairs):
        one, two = by_id(pairs[pair])
        out += [(x, y) for x, y in ((one, two), (two, one)) if x.answers]
    return out


def pairs_kept(parts, units_judged, choice, kind="pair") -> dict:
    """For each pair question whose list held both answers: only its own kept, both, neither, only the other's."""
    out = {}
    for p in parts:
        asked = pair_questions(p, kind)
        keep = {q.id for q, _ in asked}
        depth = depths_of([p], units_judged, lambda q: q.id in keep)[p.name]
        rank = {q.id: i for i, q in enumerate(by_id(q for q, _ in asked))}
        got = Counter()
        for q, other in asked:
            order = list_of(p.model, q.text).order[:DEEP]
            own, theirs = p.right_all(q), p.right_all(other)
            if not (set(order) & own and set(order) & theirs):
                continue
            k = named_k(depth, choice["cut"], rank[q.id])
            mine, its = bool(set(order[:k]) & own), bool(set(order[:k]) & theirs)
            got["both" if mine and its else "only_own" if mine else "only_the_others" if its else "neither"] += 1
        out[p.name] = {name: got[name] for name in ("only_own", "both", "neither", "only_the_others")}
    return out


def judged_block(depth, choice, aim="balanced"):
    return None if choice["fixed"] is None or choice["cut"] is None else entry(depth, "B", aim, choice)


def shown(parts, units_judged, depths, choices, named_record, lower_factor) -> dict:
    out: dict = {}
    choice = choices["whole"]["balanced"]
    whole = depths["whole"]
    out["first_10"] = {p.name: {aim: judged_block(depths["first 10"][p.name], choices["first 10"][aim], aim)
                                for aim in AIMS} for p in parts}
    out["best_of_each_letter"] = {p.name: {letter: None if at is None else entry(whole[p.name], "B", "balanced",
                                                                                 choice, at)
                                           for letter, at in choice["by_letter"].items()} for p in parts}
    out["chosen_on_the_part_alone"] = {}
    for p in parts:
        own = choose({p.name: whole[p.name]}, "A")["balanced"]
        out["chosen_on_the_part_alone"][p.name] = {
            "named": named_of({p.name: whole[p.name]}, {"balanced": own})["balanced"],
            "judged": judged_block(whole[p.name], own)}
    out["by_kind"] = {}
    for kind in words.ORDINARY:
        held = depths_of(parts, units_judged, lambda q, kind=kind: q.kind == kind and q.half == words.JUDGING)
        out["by_kind"][kind] = {p.name: _figures_cut_and_number(held[p.name], choice) for p in parts}
    out["two_places_keep_both"] = two_places_kept(parts, units_judged, choice)
    out["pairs_kept"] = pairs_kept(parts, units_judged, choice)
    for label, keep in (("pairs_figures", lambda q: q.kind == "pair"),
                        ("one_sided_with_an_answer", lambda q: q.kind == "one-sided" and q.answers),
                        ("no_answer", lambda q: q.kind == "one-sided" and q.answers == [])):
        held = depths_of(parts, units_judged, lambda q, keep=keep: q.half == words.JUDGING and bool(keep(q)))
        out[label] = {p.name: _figures_cut_and_number(held[p.name], choice) for p in parts}
    lists = {}
    for label, at in (("uncut", DEEP), ("first 5", 5), ("first 10", 10)):
        position = next(i for i, x in enumerate(next(iter(whole.values())).settings)
                        if x.cut.letter == "a" and x.values["N"] == at)
        lists[label] = {p.name: figures_of(whole[p.name], "B", position, "balanced") for p in parts}
    out["plain_lists"] = lists
    strict_places = depths_of(parts, units_judged, whole=True)
    out["whole_places"] = {p.name: judged_block(strict_places[p.name], choice) for p in parts}
    out["every_setting_on_judging"] = [
        {"setting": list_cut.said(next(iter(whole.values())), at),
         "parts": {p.name: figures_of(whole[p.name], "B", at, "balanced") for p in parts},
         "both": combined([figures_of(whole[p.name], "B", at, "balanced") for p in parts])}
        for at in range(len(next(iter(whole.values())).settings))]
    if lower_factor is None:
        out["lower_weight_list"] = "HYP-9's factor was not given"
    else:
        lowered = depths_of(parts, units_judged, factor=lower_factor)
        out["lower_weight_list"] = {"factor": lower_factor,
                                    "parts": {p.name: judged_block(lowered[p.name], choice) for p in parts}}
    return out


def _figures_cut_and_number(depth, choice):
    """The named cut and number on the judging questions held in `depth`, as they stand."""
    if not depth.questions["B"] or choice["cut"] is None:
        return None
    return {"cut": figures_of(depth, "B", choice["cut"], "balanced"),
            "fixed": figures_of(depth, "B", choice["fixed"], "balanced")}


# ---------------------------------------------------------------- the runs

def tune(root: Path, out: Path, searchd: Path | None = None) -> dict:
    words.check_list()
    base.check_places([out], [root])
    if (out / NAMED_FILE).exists():
        raise Refused("A named file is there already; give another folder.")
    parts = words.load_set(root)
    record, _depths, _choices = name(parts)
    digest = base.write_new(out / NAMED_FILE, record)     # the same bytes as dumps(record)
    with (out / DIGEST_FILE).open("x", encoding="utf-8") as handle:
        handle.write(digest + "\n")
    beside = {"asked": "the engine was not asked (no --searchd)"}
    if searchd is not None:
        beside = engine_differs(parts, searchd, out / "engine")
    base.write_new(out / ENGINE_RECORD, beside)
    return {"named": record, "named_sha256": digest, "engine": beside}


def judge(root: Path, out: Path, named: Path, named_sha256: str, commit: str, lower_factor=None, say=print) -> dict:
    words.check_list()
    base.check_places([out], [root])
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit or ""):
        raise Refused("--frozen-commit is not a commit's digest.")
    if lower_factor is not None and lower_factor not in words.FACTORS:
        raise Refused("--lower-factor is not one of HYP-9's nine.")
    if (out / JUDGING_RECORD).exists() or (out / SHOWN_RECORD).exists():
        raise Refused("A judging record is already there.")
    try:
        held = named.read_bytes()
    except OSError:
        raise Refused("--named cannot be read.") from None
    if hashlib.sha256(held).hexdigest() != named_sha256:
        raise Refused("The named file has not the digest given.")
    record, _depths, _choices = name(words.load_set(root))
    if dumps(record).encode("utf-8") != held:
        raise Refused("The naming of today is not the named file's.")
    parts = words.load_set(root, judging_marks=True)
    units_judged = record["units_judged"]
    depths = {label: depths_of(parts, units_judged, limit=limit) for label, limit in DEPTHS}
    choices = {label: choose(depths[label], "A") for label, _ in DEPTHS}
    swapped = choose(depths["whole"], "B")
    choice = choices["whole"]
    verdicts = {p.name: verdict_of(depths["whole"][p.name], choice["balanced"], swapped["balanced"]) for p in parts}
    others = {}
    for aim in AIMS[1:]:
        per = {p.name: judged_block(depths["whole"][p.name], choice[aim], aim) for p in parts}
        others[aim] = {"parts": per, "met": {w: aim_mark(aim, e) for w, e in per.items()},
                       "worth_offering": all(aim_mark(aim, e) for e in per.values())}
    result = {"harm": harm_line(verdicts), "frozen_commit": commit, "named_sha256": named_sha256,
              "units_judged": units_judged, "counts": words.counts_of(parts), "parts": verdicts,
              "set": words.digests_of(parts),
              "held_zero": {p.name: held_zero(depths["whole"][p.name], "B") for p in parts},
              "changed_over_named": named_of(depths["whole"], {"balanced": swapped["balanced"]}),
              "sentence": sentence([v["verdict"] for v in verdicts.values()]), "other_aims": others}
    base.write_new(out / JUDGING_RECORD, result)
    say(result["harm"])
    say(words.dumps(result), end="")
    extra = shown(parts, units_judged, depths, choices, record, lower_factor)
    base.write_new(out / SHOWN_RECORD, extra)
    say(words.dumps(extra), end="")
    return result


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                  allow_abbrev=False)
    top.add_argument("--set", type=Path, required=True, dest="set_folder")
    top.add_argument("--out", type=Path, required=True)
    top.add_argument("--searchd", type=Path)
    top.add_argument("--judging-run", action="store_true")
    top.add_argument("--named", type=Path)
    top.add_argument("--named-sha256")
    top.add_argument("--frozen-commit")
    top.add_argument("--lower-factor", type=float)
    return top


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        root, out = args.set_folder.resolve(), args.out.resolve()
        if args.judging_run:
            if args.named is None or args.named_sha256 is None or args.frozen_commit is None:
                raise Refused("The judging run needs --named, --named-sha256 and --frozen-commit.")
            if args.searchd is not None:
                raise Refused("--searchd belongs to the naming run.")
            judge(root, out, args.named.resolve(), args.named_sha256, args.frozen_commit, args.lower_factor)
        else:
            if any(v is not None for v in (args.named, args.named_sha256, args.frozen_commit, args.lower_factor)):
                raise Refused("These flags belong to the judging run (--judging-run).")
            done = tune(root, out, args.searchd.resolve() if args.searchd else None)
            print(words.dumps(done), end="")
    except Refused as refusal:
        print(f"fresh_cuts: {refusal}", file=sys.stderr)
        return 1
    except Exception as error:      # a traceback would show paths or a set's text
        print(f"fresh_cuts: failed ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
