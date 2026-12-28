"""The totals and tables of a try, from the ledger's call records (the page's "Shown, and never judged"). Nothing
here judges: no difference with an interval and no verdict exists for a try."""

from __future__ import annotations

import statistics

import reader_judge as judge

ARMS = ("alone", "today", "right")
GROUPS = (("readable", "answer in a file the engine reads"), ("unreadable", "answer only in a file it cannot read"),
          ("nothing", "nothing answers"))
# The counted run's calls for each arm in two passes (page, "Runs, order and cost": 144 cases with an answer in all
# three arms and 16 where nothing answers in two).
COUNTED_CALLS = {"alone": 2 * (144 + 16), "today": 2 * (144 + 16), "right": 2 * 144}
OUTCOME_COLUMNS = (judge.CORRECT, judge.WRONG, judge.IDK, judge.CLAIM, judge.UNCLEAR, judge.UNREADABLE, judge.FAILED)


def table(head: list, rows: list) -> list:
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join(["---"] + ["---:"] * (len(head) - 1)) + " |"]
    return out + ["| " + " | ".join(str(c) for c in row) + " |" for row in rows] + [""]


def _is_supported(r: dict) -> bool:
    return r["outcome"] == judge.CORRECT and r["supported"]


def outcome_row(label: str, rows: list, arm: str) -> list:
    count = {o: sum(1 for r in rows if r["outcome"] == o) for o in OUTCOME_COLUMNS}
    if arm == "alone":
        support = ["-", "-", "-", "-", "-"]
    else:
        answered = [r for r in rows if r["outcome"] in (judge.CORRECT, judge.WRONG, judge.UNCLEAR)]
        support = [sum(1 for r in rows if _is_supported(r)),
                   sum(1 for r in rows if _is_supported(r) and not r["idle"]),
                   sum(1 for r in rows if r["outcome"] == judge.CORRECT and not r["supported"]),
                   # in a case with an answer, an answer without support is an unsupported claim too
                   sum(1 for r in answered if not r["supported"] and r["group"] != "nothing"),
                   sum(len(r["idle"]) for r in rows)]
    return [label, len(rows)] + [count[o] for o in OUTCOME_COLUMNS] + support


def spread(values: list) -> str:
    if not values:
        return "-"
    return "%s / %s / %s" % (_num(sum(values)), _num(statistics.median(values)), _num(max(values)))


def _num(v) -> str:
    return "%d" % v if float(v).is_integer() else "%.2f" % v


def won_lost_equal(cases: list, value: dict) -> tuple:
    won = sum(1 for c in cases if value[(c, "right")] > value[(c, "today")])
    lost = sum(1 for c in cases if value[(c, "right")] < value[(c, "today")])
    return won, lost, len(cases) - won - lost


def summary(records: list, info: dict) -> str:
    """`info`: case id -> {group, family, held (today held every fact), marked_bytes, sort}."""
    calls = [dict(r, group=info[r["case"]]["group"]) for r in records if r["record"] == "call"]
    by_pass = {n: {(r["case"], r["arm"]): r for r in calls if r["pass"] == n} for n in sorted({r["pass"] for r in calls})}
    first = by_pass[1]
    ids = sorted(info, key=lambda i: i.encode("utf-8"))
    out = ["# A try of the harness (never a result)", "", "%d calls, %d cases, %d passes." % (
        len(calls), len(info), len(by_pass)), ""]

    for n, rows in by_pass.items():
        out += ["## Outcomes, pass %d" % n, ""]
        head = ["Arm, group", "n", "correct", "wrong", "I do not know", "claim (nothing answers)", "unclear",
                "unreadable", "failed", "correct and supported", "of these, no idle citation",
                "correct, not supported", "answer without support", "idle citations"]
        lines = []
        for arm in ARMS:
            for key, label in GROUPS:
                got = [r for r in rows.values() if r["arm"] == arm and r["group"] == key]
                if got:
                    lines.append(outcome_row("%s: %s" % (arm, label), got, arm))
            lines.append(outcome_row("%s: all" % arm, [r for r in rows.values() if r["arm"] == arm], arm))
        out += table(head, lines)

    out += ["## Bytes, tokens and seconds, both passes (sum / median / largest)", ""]
    lines = []
    for arm in ARMS:
        got = [r for r in calls if r["arm"] == arm]
        answered = [r for r in got if r["prompt_tokens"] is not None]
        lines.append([arm, len(got), spread([r["passage_bytes"] for r in got]), spread([r["prompt_bytes"] for r in got]),
                      spread([r["prompt_tokens"] for r in answered]), spread([r["answer_tokens"] for r in answered]),
                      spread([r["seconds"] for r in got])])
    out += table(["Arm", "calls", "passage bytes", "prompt bytes", "prompt tokens", "answer tokens", "seconds"], lines)

    answering = [i for i in ids if info[i]["group"] != "nothing"]
    marked = sum(info[i]["marked_bytes"] for i in answering)
    out += ["## Bytes handed over for each byte of the marked lines (cases with an answer, pass 1)", ""]
    out += table(["Arm", "passage bytes", "marked bytes", "for each"],
                 [[arm, sum(first[(i, arm)]["passage_bytes"] for i in answering), marked,
                   "%.2f" % (sum(first[(i, arm)]["passage_bytes"] for i in answering) / marked)]
                  for arm in ("today", "right")])

    out += ["## Passes, form and speed", ""]
    differ = [k for k in first if len(by_pass) > 1 and by_pass[2].get(k, {}).get("reply") != first[k]["reply"]]
    unreadable = sum(1 for r in calls if r["outcome"] == judge.UNREADABLE)
    failed = sum(1 for r in calls if r["outcome"] == judge.FAILED)
    unclear = [r for r in calls if r["outcome"] == judge.UNCLEAR]
    kinds = ", ".join("(%s) %d" % (k, sum(1 for r in unclear if r["unclear"] == k)) for k in "abcde")
    speeds = [r["predicted_per_second"] for r in calls if r["predicted_per_second"]]
    second = sum(1 for r in calls if r["tries"] == 2)
    cached = sum(1 for r in calls if r["cached_tokens"])
    miscounted = sum(1 for r in calls if r["prompt_tokens"] is not None
                     and r["prompt_tokens"] != r["prompt_tokens_counted"])
    out += ["- Replies that differ between the passes: %d of %d pairs" % (len(differ), len(first)),
            "- Unreadable: %d of %d calls (%.1f %%); failed: %d; calls that needed a second try: %d" % (
                unreadable, len(calls), 100 * unreadable / len(calls), failed, second),
            "- Unclear: %d of %d calls (%.1f %%), by row %s" % (
                len(unclear), len(calls), 100 * len(unclear) / len(calls), kinds),
            "- Calls that reused part of an earlier prompt: %d; prompt tokens unlike the count made first: %d" % (
                cached, miscounted),
            "- Stopped: " + ", ".join("%s %d" % (s, sum(1 for r in calls if r["stop"] == s))
                                      for s in sorted({str(r["stop"]) for r in calls})),
            "- Answer tokens a second (indication, shared machine): median %.1f" % (
                statistics.median(speeds) if speeds else 0), ""]

    out += ["## Today's passages held every fact, or did not (cases with an answer, pass 1, correct and supported)", ""]
    value = {k: _is_supported(r) for k, r in first.items()}
    lines = []
    for label, held in (("held every fact", True), ("did not", False), ("all", None)):
        group = [i for i in answering if held is None or info[i]["held"] is held]
        won, lost, equal = won_lost_equal(group, value)
        lines.append([label, len(group), sum(value[(i, "today")] for i in group),
                      sum(value[(i, "right")] for i in group), won, lost, equal])
    out += table(["Today's passages", "cases", "today", "right", "right won", "lost", "equal"], lines)

    out += ["## Right against today by family (correct and supported, pass 1)", ""]
    families = sorted({info[i]["family"] for i in answering})
    lines = []
    for family in families:
        group = [i for i in answering if info[i]["family"] == family]
        lines.append([family, len(group)] + list(won_lost_equal(group, value)))
    out += table(["Family (two-scripts is the Tamil one)", "cases", "right won", "lost", "equal"], lines)

    out += ["## Where nothing answers (pass 1)", ""]
    lines = []
    for sort in sorted({info[i]["sort"] for i in ids if info[i]["group"] == "nothing"}):
        for arm in ("alone", "today"):
            got = [first[(i, arm)] for i in ids if info[i]["group"] == "nothing" and info[i]["sort"] == sort]
            lines.append(["%s, %s" % (sort, arm), len(got), sum(r["outcome"] == judge.IDK for r in got),
                          sum(r["outcome"] == judge.CLAIM for r in got),
                          sum(r["outcome"] not in (judge.IDK, judge.CLAIM) for r in got)])
    out += table(["Sort, arm", "cases", "I do not know", "unsupported claim", "other"], lines)

    out += ["## Forecast of the counted run (a forecast: calls of each arm x the mean seconds of a call here)", ""]
    lines, total = [], 0.0
    for arm in ARMS:
        mean = statistics.mean(r["seconds"] for r in calls if r["arm"] == arm)
        hours = COUNTED_CALLS[arm] * mean / 3600
        total += hours
        lines.append([arm, COUNTED_CALLS[arm], "%.2f" % mean, "%.2f" % hours])
    lines.append(["all", sum(COUNTED_CALLS.values()), "-", "%.2f" % total])
    out += table(["Arm", "calls", "mean seconds", "hours"], lines)

    out += ["## Case by case (pass 1; s supported, -s not; letters are the unclear rows)", ""]
    lines = []
    for i in ids:
        cells = []
        for arm in ARMS:
            r = first.get((i, arm))
            if r is None:
                cells.append("not asked")
                continue
            text = r["outcome"] + (" (%s)" % r["unclear"] if r["unclear"] else "")
            if arm != "alone" and r["outcome"] in (judge.CORRECT, judge.WRONG, judge.UNCLEAR):
                text += " s" if r["supported"] else " -s"
            if r["idle"]:
                text += ", idle %d" % len(r["idle"])
            cells.append(text)
        lines.append([i, info[i]["group"], {True: "yes", False: "no", None: "-"}[info[i]["held"]]] + cells)
    out += table(["Case", "group", "today held all", "alone", "today", "right"], lines)
    return "\n".join(out)
