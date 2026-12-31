"""The two judged records worked again from their pages, for the tests of S8-T51 (ruling 13).

This module imports neither trial program, nor `small_layer.py`, nor `list_cut.py`. From the reference it
takes passages, tokens, file-name words and word groups only; every score, split, measure, cut, choice, mark
and interval is written here from HYP-9, HYP-7b and HYP-7."""

import hashlib
import json
import math
import random

from search_platform import core

LISTED = frozenset("""a about am an and are as at be been but by can could did do does find for from get got had has
have how i if in into is it its many me much my of on or our should show so tell than that the their them then there
these they this those to us was we were what when where which who whom whose why will with would you your""".split())
FACTORS = tuple(n / 10 for n in range(1, 10))
ORDINARY = ("same-words", "other-words", "about", "two-places", "number", "by-name")
WRITERS = ("writer-a", "writer-b")


def mean(values):
    return math.fsum(values) / len(values)


def rarity(count, held):
    return math.log(1.0 + (count - held + 0.5) / (held + 0.5))


class Library:
    def __init__(self, folder, writer):
        self.writer = writer
        self.chunks = core.build_index(folder / writer / "files")["chunks"]
        self.n = len(self.chunks)
        self.average = sum(c["length"] for c in self.chunks) / self.n
        self.post = {}
        for at, chunk in enumerate(self.chunks):
            for word, count in chunk["terms"].items():
                self.post.setdefault(word, []).append((at, count))
        self.of_path = {}
        for at, chunk in enumerate(self.chunks):
            self.of_path.setdefault(chunk["path"], []).append(at)
        self.titles = {path: core._title_tokens(path, ()) for path in self.of_path}
        self.title_average = mean([len(t) for t in self.titles.values()])
        self.title_post = {}
        for path, tokens in self.titles.items():
            for word in set(tokens):
                self.title_post.setdefault(word, set()).add(path)
        rows = json.loads((folder / writer / "questions.json").read_text(encoding="utf-8"))["questions"]
        self.rows = rows
        self.half = split(writer, rows)
        self._groups = {}
        self._lists = {}

    def groups(self, text):
        if text not in self._groups:
            self._groups[text] = core._query_groups(self.chunks, self.chunks, core.tokenize(text), (), None,
                                                    fold="FAST", fuzzy=True)
        return self._groups[text]

    def ranked(self, text, factor=None, on=("text", "name")):
        """(order, {passage: score}, {passage: name's part}). `factor` None is today, "drop" the control."""
        key = (text, factor, on)
        if key not in self._lists:
            self._lists[key] = self._ranked(text, factor, on)
        return self._lists[key]

    def _ranked(self, text, factor, on):
        tokens = core.tokenize(text)
        if factor == "drop":
            kept = [w for w in tokens if w not in LISTED]
            return self.ranked(" ".join(kept) if kept else text)
        asked = sorted(set(tokens))
        if not asked:
            return [], {}, {}
        if factor is not None and all(w in LISTED for w in asked):
            factor = None
        g = {w: factor if factor is not None and w in LISTED else 1.0 for w in asked}
        text_g = g if "text" in on else {w: 1.0 for w in asked}
        name_g = g if "name" in on else {w: 1.0 for w in asked}
        groups = self.groups(text)
        members = {w: groups.get(w, ((w, 1.0),)) for w in asked}
        scores = {}
        for word in asked:
            shared = max(len(self.post.get(m, ())) for m, _ in members[word])
            best = {}
            for member, weight in members[word]:
                for at, count in self.post.get(member, ()):
                    den = count + 1.2 * (0.25 + 0.75 * self.chunks[at]["length"] / self.average)
                    value = weight * rarity(self.n, shared) * (count * 2.2 / den)
                    best[at] = max(best.get(at, 0.0), value)
            for at, value in best.items():
                scores[at] = scores.get(at, 0.0) + text_g[word] * value
        received = {}
        for path, tokens_of_name in self.titles.items():
            total, held = [], []
            for word in asked:
                shared = max(len(self.title_post.get(m, ())) for m, _ in members[word])
                parts = []
                for member, weight in members[word]:
                    count = tokens_of_name.count(member)
                    if count:
                        den = count + 1.2 * (0.25 + 0.75 * len(tokens_of_name) / self.title_average)
                        parts.append(weight * rarity(len(self.titles), shared) * (count * 2.2 / den))
                if parts:
                    total.append(name_g[word] * max(parts))
                if word in tokens_of_name or any(m in tokens_of_name for m, _ in members[word]):
                    held.append(name_g[word])
            part = 2.5 * (sum(total) * (sum(held) / sum(name_g[w] for w in asked)))
            if part <= 0.0:
                continue
            matched = [at for at in self.of_path[path] if at in scores]
            if matched:
                target = min(matched, key=lambda i: (-scores[i], self.chunks[i]["id"].encode("utf-8")))
            else:
                target = min(self.of_path[path],
                             key=lambda i: (self.chunks[i]["start_line"], self.chunks[i]["end_line"],
                                            self.chunks[i]["id"]))
            received[target] = part
        for at, part in received.items():
            scores[at] = scores.get(at, 0.0) + part
        order = sorted((at for at in scores if scores[at] > 0.0), key=lambda i: (-scores[i], self.chunks[i]["id"]))
        return order, scores, received

    def places(self, row):
        return [{at for at in self.of_path.get(a["path"], ())
                 if self.chunks[at]["start_line"] <= a["end_line"] and self.chunks[at]["end_line"] >= a["start_line"]}
                for a in row["answers"]]

    def right(self, row):
        return set().union(set(), *self.places(row))

    def unit(self, text):
        """(held, asked) as HYP-7 says a unit is read."""
        groups = self.groups(text)
        held, none = [], []
        for word in sorted(set(core.tokenize(text))):
            present = [(m, w) for m, w in groups.get(word, ((word, 1.0),)) if self.post.get(m)]
            if present:
                held.append(max(w for _, w in present) * rarity(self.n, max(len(self.post[m]) for m, _ in present)))
            else:
                none.append(rarity(self.n, 0))
        return math.fsum(held), math.fsum(held) + math.fsum(none)


def split(writer, rows):
    """{id: "tuning" | "judging"}."""
    groups = {}
    for row in rows:
        if row["kind"] == "pair":
            groups.setdefault(("pair", row["opposition"]), {}).setdefault(row["pair"], []).append(row["id"])
        elif row["kind"] == "one-sided":
            groups.setdefault(("one-sided",), {}).setdefault(row["pair"], []).append(row["id"])
        else:
            groups.setdefault((row["kind"],), {}).setdefault(row["id"], []).append(row["id"])
    out = {}
    for units in groups.values():
        order = sorted(units, key=lambda u: hashlib.sha256(f"{writer}\t{u}".encode("utf-8")).hexdigest())
        for n, unit in enumerate(order):
            for ident in units[unit]:
                out[ident] = "tuning" if n < len(order) * 3 // 10 else "judging"
    return out


def libraries(folder):
    return [Library(folder, writer) for writer in WRITERS]


def ordinary(library, half):
    return sorted((r for r in library.rows if r["kind"] in ORDINARY and library.half[r["id"]] == half),
                  key=lambda r: r["id"])


# ---------------------------------------------------------------- HYP-9

def ndcg(order, right):
    ideal = sum(1 / math.log2(i + 2) for i in range(min(10, len(right))))
    return math.fsum(1 / math.log2(i + 2) for i, at in enumerate(order[:10]) if at in right) / ideal


def outcome(order, own, other):
    for at in order[:10]:
        if at in own or at in other:
            return "neither" if at in own and at in other else "right" if at in own else "wrong"
    return "neither"


def pairs_figures(libs, half, factor):
    today, arm = [], []
    for library in libs:
        pairs = {}
        for row in library.rows:
            if row["kind"] == "pair" and library.half[row["id"]] == half:
                pairs.setdefault(row["pair"], []).append(row)
        for pair in sorted(pairs):
            one, two = sorted(pairs[pair], key=lambda r: r["id"])
            for row, partner in ((one, two), (two, one)):
                own, other = library.right(row), library.right(partner)
                today.append(outcome(library.ranked(row["question"])[0], own, other))
                arm.append(outcome(library.ranked(row["question"], factor)[0], own, other))
    wrong = sum(t == "right" and a != "right" for t, a in zip(today, arm))
    gained = sum(t != "right" and a == "right" for t, a in zip(today, arm))
    return {"turned_wrong": wrong, "turned_right": gained, "net_loss": wrong - gained, "questions": len(today),
            "base": {k: today.count(k) for k in ("right", "wrong", "neither")},
            "arm": {k: arm.count(k) for k in ("right", "wrong", "neither")}}


def differences(libs, half, factor):
    out = {}
    for library in libs:
        out[library.writer] = [ndcg(library.ranked(r["question"], factor)[0], library.right(r))
                               - ndcg(library.ranked(r["question"])[0], library.right(r))
                               for r in ordinary(library, half)]
    return out


def tuning(libs):
    factors = []
    for f in FACTORS:
        d = differences(libs, "tuning", f)
        factors.append({"factor": f, "gain": mean([mean(v) for v in d.values()]), **pairs_figures(libs, "tuning", f)})
    held = [x for x in factors if x["net_loss"] <= 0]
    if not held:
        held = [x for x in factors if x["net_loss"] == min(y["net_loss"] for y in factors)]
    best = max(round(x["gain"], 9) for x in held)
    return factors, max(x["factor"] for x in held if round(x["gain"], 9) == best)


def judging9(libs, factor):
    d = differences(libs, "judging", factor)
    r, drawn = random.Random(9), []
    for _ in range(10000):
        total = 0.0
        for writer in WRITERS:
            total += math.fsum(r.choices(d[writer], k=len(d[writer]))) / len(d[writer])
        drawn.append(total / 2)
    drawn.sort()
    by_set = {w: mean(v) for w, v in d.items()}
    gain = {"mean": mean(list(by_set.values())), "by_set": by_set, "low": drawn[250 - 1], "high": drawn[10000 - 250],
            "questions": sum(map(len, d.values()))}
    falls = sum(x < -0.05 - 1e-12 for v in d.values() for x in v)
    rises = sum(x > 0.05 + 1e-12 for v in d.values() for x in v)
    lost = 0
    for library in libs:
        for row in ordinary(library, "judging"):
            right = library.right(row)
            before = right & set(library.ranked(row["question"])[0][:10])
            after = right & set(library.ranked(row["question"], factor)[0][:10])
            lost += bool(before) and not after
    harm = {"questions": gain["questions"], "falls": falls, "rises": rises, "lost": lost}
    pairs = pairs_figures(libs, "judging", factor)
    n = gain["questions"]
    marks = {
        "gain": {"pass": gain["mean"] >= 0.01 and gain["low"] > 0 and min(by_set.values()) >= -0.005,
                 "refuted": gain["mean"] < 0.005 or gain["high"] < 0.01},
        "pairs": {"pass": pairs["net_loss"] <= 0, "refuted": pairs["net_loss"] >= 6},
        "falls": {"pass": falls <= rises / 2, "refuted": False},
        "lost": {"pass": lost <= n / 100, "refuted": lost > 3 * n / 100},
    }
    verdict = ("passed" if all(m["pass"] for m in marks.values())
               else "refuted" if any(m["refuted"] for m in marks.values()) else "open")
    return {"gain": gain, "pairs": pairs, "harm": harm, "marks": marks, "verdict": verdict}


# ---------------------------------------------------------------- HYP-7b: the candidates of HYP-7

def keep(scores, threshold):
    k = 0
    while k < len(scores) and scores[k] >= threshold:
        k += 1
    return k


def with_ties(scores, k):
    while 0 < k < len(scores) and scores[k] == scores[k - 1]:
        k += 1
    return k


def curve(x):
    """Step 3 on the excesses of the stretch `x`: (W, surprise function) or None."""
    y = [v - x[0] for v in x]
    m = len(y)
    middle = sum(y) / m
    if middle == 0:
        return None
    theta, xi, worth = 0.0, None, -m * (math.log(middle) + 1)
    for j in range(81):
        t = 10 ** (-2 + j / 20) / middle
        x_i = sum([math.log(1 + t * v) for v in y]) / m
        w = -m * (math.log(x_i / t) + 1 + x_i)
        if w > worth:
            theta, xi, worth = t, x_i, w

    def u(excess):
        return excess / middle if theta == 0 else math.log(1 + theta * excess) / xi
    misfit = 1 / (12 * m) + sum((1 - math.exp(-u(v)) - (2 * i - 1) / (2 * m)) ** 2 for i, v in enumerate(y, 1))
    return misfit, u


def surprise(scores, cache={}):
    """Each result's surprise, or None where all are kept."""
    if scores in cache:
        return cache[scores]
    out = None
    if len(scores) >= 10 and len(set(scores)) > 1:
        x = sorted(scores)
        state = curve(x)
        for side in ("top", "bottom"):
            while len(x) - 1 >= 5:
                trial_x = x[:-1] if side == "top" else x[1:]
                trial = curve(trial_x)
                if trial is None or not trial[0] < state[0]:
                    break
                x, state = trial_x, trial
        out = [state[1](s - x[0]) if s >= x[0] else 0.0 for s in scores]
    cache[scores] = out
    return out


def settings():
    """[(letter, values)] in the order of HYP-7's page."""
    out = [("a", {"N": n}) for n in range(1, 101)]
    out += [("b", {"p": i / 20}) for i in range(1, 21)]
    out += [("c", {"g": g, "B": b}) for g in (0.0, 0.05, 0.10, 0.15, 0.20, 0.30) for b in (0, 1, 2, 5)]
    out += [("d", {"t": i / 2}) for i in range(1, 17)]
    out += [("e", {"q": i / 20, "unit": u}) for i in range(1, 31) for u in ("held", "asked")]
    out += [("eb", {"p": i / 10, "q": j / 10, "unit": u}) for i in range(1, 10) for j in range(1, 11)
            for u in ("held", "asked")]
    out += [("f", {"J": j}) for j in (1, 2, 3)]
    assert len(out) == 403
    return out


def cut(letter, values, scores, unit):
    n = len(scores)
    if letter == "a":
        return min(values["N"], n)
    if n == 0:
        return 0
    if letter == "b":
        k = n if n < 2 else keep(scores, values["p"] * scores[0])
    elif letter == "c":
        k = n
        if n >= 2:
            gaps = [scores[i] - scores[i + 1] for i in range(n - 1)]
            if max(gaps) != 0 and not max(gaps) < values["g"] * scores[0]:
                k = min(gaps.index(max(gaps)) + 1 + values["B"], n)
    elif letter == "d":
        u = surprise(scores)
        k = n if u is None else keep(u, values["t"])
    elif letter == "e":
        k = keep(scores, values["q"] * unit[values["unit"]])
    elif letter == "eb":
        k = min(keep(scores, values["p"] * scores[0]), keep(scores, values["q"] * unit[values["unit"]]))
    else:
        k = n
        if n >= 2 and scores[0] != scores[-1]:
            h = [(scores[0] - scores[i]) / (scores[0] - scores[-1]) - i / (n - 1) for i in range(n)]
            jumps = 0
            for i in range(1, n):
                if i < n - 1:
                    jump = h[i] > h[i - 1] and h[i] > h[i + 1]
                else:
                    jump = h[i] > h[i - 1] and (n <= 2 or h[i] > h[i - 2])
                jumps += jump
                if jump and jumps == values["J"]:
                    k = i
                    break
    return with_ties(scores, k)


class Asked:
    """One ordinary question of HYP-7b: its first 100 scores, which of them are right, its unit."""

    def __init__(self, library, row):
        order, scores, _ = library.ranked(row["question"])
        right = library.right(row)
        self.scores = tuple(scores[at] for at in order[:100])
        self.right = [at in right for at in order[:100]]
        self.count = sum(self.right)
        held, asked = library.unit(row["question"])
        self.unit = {"held": held, "asked": asked}
        self.broad = {}
        self.ks = [cut(letter, values, self.scores, self.unit) for letter, values in settings()]

    def one(self, k):
        """(F, precision, recall, harmed, kept)."""
        r = sum(self.right[:k])
        return 2 * r / (k + self.count), r / k if k else 0.0, r / self.count, r == 0, k


def part_figures(questions, at, broad=False):
    ones = []
    for q in questions:
        if q.count:
            k = q.ks[at]
            if broad and k == 0 and q.scores:
                k = with_ties(q.scores, 1)
            ones.append(q.one(k))
    return {"questions": len(ones), "F": mean([o[0] for o in ones]), "precision": mean([o[1] for o in ones]),
            "recall": mean([o[2] for o in ones]), "harmed": sum(o[3] for o in ones), "kept": mean([o[4] for o in ones])}


def both_figures(parts, at, broad=False):
    rows = [part_figures(q, at, broad) for q in parts]
    out = {k: mean([r[k] for r in rows]) for k in ("F", "precision", "recall", "kept")}
    out.update(questions=sum(r["questions"] for r in rows), harmed=sum(r["harmed"] for r in rows))
    return out


def first_best(places, rows, keys):
    for name, sign in keys:
        if not places:
            return None
        best = max(sign * rows[i][name] for i in places)
        places = [i for i in places if sign * rows[i][name] >= best - 1e-12]
    return places[0] if places else None


def choose(parts, aim, limit_of_harm=True):
    """(position of the number, position of the cut) on the questions `parts` = [[Asked], [Asked]]."""
    table = settings()
    rows = [both_figures(parts, at, aim == "broad") for at in range(len(table))]

    def take(places, fixed=None):
        if aim == "balanced":
            if fixed is not None and limit_of_harm:
                places = [i for i in places if rows[i]["harmed"] <= rows[fixed]["harmed"]] or places
            return first_best(places, rows, (("F", 1), ("kept", -1)))
        if aim == "broad":
            places = [i for i in places if 100 * rows[i]["harmed"] <= 2 * rows[i]["questions"]
                      and rows[i]["recall"] >= 0.90 - 1e-12]
            return first_best(places, rows, (("kept", -1),))
        places = [i for i in places if 100 * rows[i]["harmed"] <= 10 * rows[i]["questions"]]
        keys = (("precision", 1), ("kept", -1)) if aim == "strict" else (("kept", -1),)
        return first_best(places, rows, keys)

    fixed = take(list(range(100)))
    return fixed, take(list(range(100, len(table))), fixed)


def said(at):
    if at is None:
        return None
    letter, values = settings()[at]
    return {"letter": letter, "values": values}


def interval7(values):
    r, m = random.Random(7), len(values)
    if len(set(values)) == 1:
        return values[0], values[0]
    drawn = sorted(sum(values[i] for i in r.choices(range(m), k=m)) / m for _ in range(10000))
    return drawn[250], drawn[9999 - 250]


def judging7(libs):
    halves = {h: [[Asked(lib, row) for row in ordinary(lib, h)] for lib in libs] for h in ("tuning", "judging")}
    tune, judge = halves["tuning"], halves["judging"]
    named = {aim: choose(tune, aim) for aim in ("balanced", "broad", "strict", "short")}
    swapped = choose(judge, "balanced")
    parts, verdicts = {}, []
    for n, lib in enumerate(libs):
        fixed_at, cut_at = named["balanced"]
        counted = [q for q in judge[n] if q.count]
        cut_row, fixed_row = part_figures(judge[n], cut_at), part_figures(judge[n], fixed_at)
        low, high = interval7([q.one(q.ks[cut_at])[0] - q.one(q.ks[fixed_at])[0] for q in counted])
        oracle = mean([max(q.one(k)[0] for k in range(1, len(q.scores) + 1)) for q in counted])
        over_cut, over_fixed = part_figures(tune[n], swapped[1]), part_figures(tune[n], swapped[0])
        gain = cut_row["F"] - fixed_row["F"]
        if oracle - fixed_row["F"] < 0.05:
            verdict = "the idea ends"
        elif (gain >= 0.03 and low > 1e-12 and cut_row["harmed"] <= fixed_row["harmed"]
              and over_cut["F"] - over_fixed["F"] >= 0.01 and over_cut["harmed"] <= over_fixed["harmed"]):
            verdict = "passed"
        else:
            verdict = "refuted" if gain < 0.01 else "open"
        verdicts.append(verdict)
        parts[lib.writer] = {"verdict": verdict, "cut": cut_row, "fixed": fixed_row, "low": low, "high": high,
                             "oracle_F": oracle, "changed_over_cut": over_cut, "changed_over_fixed": over_fixed,
                             "missed": sum(not q.count for q in judge[n]),
                             "held_zero": sum(q.count > 0 and q.unit["held"] == 0 for q in judge[n])}
    sentence = ("the sentence falls" if any(v in ("refuted", "the idea ends") for v in verdicts)
                else "the sentence stands" if verdicts == ["passed", "passed"] else "open")
    others = {}
    for aim in ("broad", "strict", "short"):
        fixed_at, cut_at = named[aim]
        per, met = {}, {}
        for n, lib in enumerate(libs):
            if fixed_at is None or cut_at is None:
                per[lib.writer], met[lib.writer] = None, False
                continue
            c = part_figures(judge[n], cut_at, aim == "broad")
            f = part_figures(judge[n], fixed_at, aim == "broad")
            per[lib.writer] = {"cut": c, "fixed": f}
            if aim == "broad":
                met[lib.writer] = (100 * c["harmed"] <= 3 * c["questions"] and c["recall"] >= 0.85 - 1e-12
                                   and c["kept"] <= 0.8 * f["kept"] + 1e-12)
            elif aim == "strict":
                met[lib.writer] = (100 * c["harmed"] <= 12 * c["questions"] and c["precision"] >= f["precision"] + 0.03 - 1e-12
                                   and c["kept"] <= f["kept"] + 1e-12)
            else:
                met[lib.writer] = 100 * c["harmed"] <= 12 * c["questions"] and c["kept"] <= 0.8 * f["kept"] + 1e-12
        others[aim] = {"parts": per, "met": met, "worth_offering": all(met.values())}
    return {"named": {a: (said(f), said(c)) for a, (f, c) in named.items()}, "swapped": tuple(map(said, swapped)),
            "parts": parts, "sentence": sentence, "other_aims": others,
            "tuning_held_zero": {lib.writer: sum(q.count > 0 and q.unit["held"] == 0 for q in tune[n])
                                 for n, lib in enumerate(libs)},
            "tuning_missed": {lib.writer: sum(not q.count for q in tune[n]) for n, lib in enumerate(libs)},
            "without_the_limit": said(choose(tune, "balanced", limit_of_harm=False)[1])}
