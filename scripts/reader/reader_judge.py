"""The judge: rules, not a model (the registration's "The judge"). Each rule of the page is one function or one
numbered step here, in the page's order, as mended by its "Six mends, 27 December 2026" (the letters a to f)."""

from __future__ import annotations

import re
import unicodedata
from typing import NamedTuple

FAILED = "failed"
UNREADABLE = "unreadable"
IDK = "i do not know"
CLAIM = "unsupported claim"
UNCLEAR = "unclear"
CORRECT = "correct"
WRONG = "wrong"
OUTCOMES = (FAILED, UNREADABLE, IDK, CLAIM, UNCLEAR, CORRECT, WRONG)

FIXED_SENTENCE = "i do not know"
_IDK_ANSWERS = {"i do not know", "i do not know.", "i don't know", "i don't know."}
NEGATIONS = {"no", "not", "never", "neither", "nor", "cannot"}
LONG_PER_FACT = 200


class Reply(NamedTuple):
    answer: str
    citations: list


# ----------------------------------------------------------------------------------------------------------------
# Making two texts comparable (rules 1 to 7 of the page's table, in order)
# ----------------------------------------------------------------------------------------------------------------

_QUOTES = {ord(c): "'" for c in "‘’‚‛′"}
_QUOTES.update({ord(c): '"' for c in "“”„‟″"})

_UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
          "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_NUMBER_WORD = re.compile(r"\b(?:(%s)(?:[- ](%s))?|(%s))\b" % (
    "|".join(_TENS), "|".join(_UNITS[1:10]), "|".join(sorted(_UNITS, key=len, reverse=True))))

_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december"]
_MONTH_NUMBER = {}
for _n, _name in enumerate(_MONTHS, 1):
    _MONTH_NUMBER[_name] = _n
    _MONTH_NUMBER[_name[:3]] = _n
_MONTH_NUMBER["sept"] = 9
_MONTH = "(?:%s)" % "|".join(sorted(_MONTH_NUMBER, key=len, reverse=True))
_DAY = r"(3[01]|[12]\d|0?[1-9])(?:st|nd|rd|th)?"
# (c): after a day and month, or after a month, a year is 1900 to 2099 with no digit directly after it
_YEAR = r"((?:19|20)\d\d)(?!\d)"
_ISO = re.compile(r"(?<![\d-])(\d{4})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])(?![\d])")
_DAY_MONTH = re.compile(r"(?<![\w.,:/-])%s(?: of)? (%s)(?![^\W\d_])(?: %s)?" % (_DAY, _MONTH, _YEAR))
_MONTH_DAY = re.compile(r"(?<![^\W\d_])(%s) %s(?![\w])(?:,? %s)?" % (_MONTH, _DAY, _YEAR))  # a comma only here
_MONTH_YEAR = re.compile(r"(?<![^\W\d_])(%s) %s" % (_MONTH, _YEAR))

# 9:30, 9:30 pm, 9 pm, noon, midnight. The time of a time stamp has a letter (t) before it and is not touched.
# (d): "am", "pm", "a.m.", "p.m." and the two last without their last stop; a last stop goes with the word
_HALF = r"([ap](?:m(?![^\W_])|\.m(?:\.(?![^\W_])|(?![^\W_]|\.))))"
_CLOCK = re.compile(r"(?<![\w.:])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])(?: ?%s)?" % _HALF)
_HOUR = re.compile(r"(?<![\w.:])(1[0-2]|0?[1-9]) ?%s" % _HALF)
_NOON = re.compile(r"\b(noon|midnight)\b")


def _number_word(m: re.Match) -> str:
    tens, unit, single = m.group(1), m.group(2), m.group(3)
    if single:
        return str(_UNITS.index(single))
    return str((_TENS.index(tens) + 2) * 10 + (_UNITS.index(unit) if unit else 0))


def _date(year: str | None, month: int, day: str) -> str:
    return "date:%s-%02d-%02d" % (year or "-", month, int(day))


def _clock(hour: int, minute: str, half: str | None) -> str:
    if half:
        hour = hour % 12 + (12 if half[0] == "p" else 0)
    return "time:%02d:%s" % (hour, minute)


def comparable(text: str) -> str:
    # 1: NFC, then case folded
    s = unicodedata.normalize("NFC", text).casefold()
    # 2: quotes straight, every dash "-", no * or backtick, one space for any run of white space
    s = s.translate(_QUOTES)
    s = "".join("-" if unicodedata.category(c) == "Pd" or c == "−" else c for c in s)
    s = " ".join(s.replace("*", "").replace("`", "").split())
    # 3: every decimal digit of any script
    s = "".join(str(unicodedata.decimal(c)) if unicodedata.category(c) == "Nd" else c for c in s)
    # 4: a comma between digits goes if exactly three digits follow
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
    # 5: number words from zero to ninety-nine
    s = _NUMBER_WORD.sub(_number_word, s)
    # 6: dates
    s = _ISO.sub(lambda m: "date:%s-%s-%s" % m.groups(), s)
    s = _DAY_MONTH.sub(lambda m: _date(m.group(3), _MONTH_NUMBER[m.group(2)], m.group(1)), s)
    s = _MONTH_DAY.sub(lambda m: _date(m.group(3), _MONTH_NUMBER[m.group(1)], m.group(2)), s)
    s = _MONTH_YEAR.sub(lambda m: "month:%s-%02d" % (m.group(2), _MONTH_NUMBER[m.group(1)]), s)
    # 7: times
    s = _CLOCK.sub(lambda m: _clock(int(m.group(1)), m.group(2), m.group(3)), s)
    s = _HOUR.sub(lambda m: _clock(int(m.group(1)), "00", m.group(2)), s)
    s = _NOON.sub(lambda m: "time:12:00" if m.group(1) == "noon" else "time:00:00", s)
    return s


# ----------------------------------------------------------------------------------------------------------------
# Does the answer hold a form?
# ----------------------------------------------------------------------------------------------------------------

def _wordish(c: str) -> bool:
    """A letter, a vowel sign or a digit."""
    cat = unicodedata.category(c)
    return cat[0] in "LM" or cat == "Nd"


def _tamil(c: str) -> bool:
    return "\u0b80" <= c <= "\u0bff" and unicodedata.category(c)[0] in "LM"


def file_forms(form: str) -> list:
    """(text, ending) for each way to write a form. `ending` is None for a form that is no file. (f): after `f:`
    the file's name, alone or with folders of its own path before it, each with and without its ending; `ending`
    says which. A name with nothing before its last `.` has no ending."""
    if not form.startswith("f:"):
        return [(form, None)]
    parts = form[2:].split("/")
    out = []
    for first in range(len(parts) - 1, -1, -1):
        name = "/".join(parts[first:])
        dot = parts[-1].rfind(".")
        if dot > 0:
            out.append((name, True))
            out.append((name[:len(name) - len(parts[-1]) + dot], False))
        else:
            out.append((name, False))
    return out


def _wordish_at(text: str, i: int) -> bool:
    return 0 <= i < len(text) and _wordish(text[i])


# (f): a number beside "hundred" or "thousand", looked at after row 7
_LARGER_AFTER = re.compile(r"[ -](?:hundred|thousand)")
_LARGER_BEFORE = re.compile(r"(?:hundred|thousand)[ -](?:and[ -])?$")
# (a): a form that ends in a date, and the head of a time stamp's time
_ENDS_IN_DATE = re.compile(r"date:(?:-|\d{4})-\d\d-\d\d$")
_STAMP_TIME = re.compile(r"t\d\d:\d\d")


def _part_of_a_larger_number(form: str, answer: str, start: int, end: int) -> bool:
    after = _LARGER_AFTER.match(answer, end)
    if form[-1].isdecimal() and after and not _wordish_at(answer, after.end()):
        return True
    before = _LARGER_BEFORE.search(answer[:start])
    return bool(form[0].isdecimal() and before and not _wordish_at(answer, before.start() - 1))


def _part_of_a_longer_name(ending: bool, answer: str, start: int, end: int) -> bool:
    """(f), a file's name: the conditions beside the general rule."""
    before = answer[start - 1] if start else ""
    if before in ("-", "_") or (before in ("/", ".") and _wordish_at(answer, start - 2)):
        return True
    after = answer[end] if end < len(answer) else ""
    if after == "." and _wordish_at(answer, end + 1):
        return True
    return not ending and after in ("-", "_", "/")


def _held_one(form: str, answer: str, ending: bool | None = None) -> bool:
    if not form:
        return False
    # a day and month without a year is held by that day in any year
    pieces = re.split(r"(date:--\d\d-\d\d)", form)
    pattern = "".join(r"date:(?:-|\d{4})" + re.escape(p[len("date:-"):]) if p.startswith("date:--") else re.escape(p)
                      for p in pieces)
    # (f): after a name written with its ending, a digit joined by ":" or "," is no hindrance
    joins = "." if ending else ".,:"
    for m in re.finditer("(?=(%s))" % pattern, answer):
        start, end = m.start(1), m.end(1)
        if _wordish(form[0]):
            if start and _wordish(answer[start - 1]):
                continue
            if start >= 2 and answer[start - 1] in ".,:" and answer[start - 2].isdigit():
                continue
        if _wordish(form[-1]) and not _tamil(form[-1]):
            stamp = _ENDS_IN_DATE.search(form) and _STAMP_TIME.match(answer, end)  # (a)
            if _wordish_at(answer, end) and not stamp:
                continue
            if end + 1 < len(answer) and answer[end] in joins and answer[end + 1].isdigit():
                continue
        if _part_of_a_larger_number(form, answer, start, end):
            continue
        if ending is not None and _part_of_a_longer_name(ending, answer, start, end):
            continue
        return True
    return False


def holds(answer: str, form: str) -> bool:
    """Whether the answer (as read) holds a form (as written, `f:` included)."""
    text = comparable(answer)
    return any(_held_one(comparable(f), text, ending) for f, ending in file_forms(form))


# ----------------------------------------------------------------------------------------------------------------
# Reading a reply, and its outcome
# ----------------------------------------------------------------------------------------------------------------

def read_reply(text: str, handed: int, at_limit: bool) -> Reply | None:
    """None when the reply is unreadable. `handed` is the number of passages handed over."""
    if at_limit:
        return None
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if not lines:
        return None
    if not lines[0].casefold().startswith("answer:"):
        whole = " ".join(lines)
        if comparable(whole) in (FIXED_SENTENCE, FIXED_SENTENCE + "."):
            return Reply(whole, [])
        return None
    answer, sources = [lines[0][len("answer:"):].strip()], ""
    for line in lines[1:]:
        if line.casefold().startswith("sources:"):
            sources = line[len("sources:"):]
            break
        answer.append(line)
    joined = " ".join(a for a in answer if a)
    # (e): if the line has an [n], only those count; else every whole number on it
    citations = [int(n) for n in re.findall(r"\[(\d+)\]", sources) or re.findall(r"\d+", sources)]

    def take(m: re.Match) -> str:
        n = int(m.group(1))
        if 1 <= n <= handed:
            citations.append(n)
            return ""
        return m.group(0)

    joined = re.sub(r"\[(\d+)\]", take, joined).strip()
    if not joined:
        return None
    return Reply(joined, sorted(set(citations)))


def _words(text: str) -> set:
    return set(re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", comparable(text)))


def negations(text: str) -> set:
    return {w for w in _words(text) if w in NEGATIONS or w.endswith("n't")}


def _has_tamil_letter(text: str) -> bool:
    return any(_tamil(c) and unicodedata.category(c)[0] == "L" for c in text)


def facts_met(answer: str, facts: list) -> list:
    """For each fact, the accepted forms the answer holds (empty: not met)."""
    return [[form for form in forms if holds(answer, form)] for forms in facts]


def unclear_kind(answer: str, facts: list, wrong: list, met: list) -> str | None:
    """The first of the page's five rows that fits (a to e), or None."""
    text = comparable(answer)
    if _held_one(FIXED_SENTENCE, text):
        return "a"
    if all(met):
        if any(holds(answer, w) for w in wrong):
            return "b"
        allowed = set()
        for forms in met:
            for form in forms:
                allowed |= negations(form)
        if negations(answer) - allowed:
            return "c"
        if len(answer) > LONG_PER_FACT * len(facts):
            return "d"
        return None
    for forms, held in zip(facts, met):
        if not held and (_has_tamil_letter(answer) or any(_has_tamil_letter(f) for f in forms)):
            return "e"
    return None


def holds_place(passage, place: dict) -> bool:
    """The passage holds the whole marked place: same path after NFC, begins at or before its first line and ends
    at or after its last."""
    return (unicodedata.normalize("NFC", passage.path) == unicodedata.normalize("NFC", place["path"])
            and passage.start_line <= place["start_line"] and place["end_line"] <= passage.end_line)


def fact_places(parts: list, facts: int) -> list:
    """The marked places of each fact: the part of the same number, or the one part for all facts."""
    if len(parts) == facts:
        return [list(part) for part in parts]
    if len(parts) == 1:
        return [list(parts[0]) for _ in range(facts)]
    raise ValueError("%d parts for %d facts" % (len(parts), facts))


def judge(text: str | None, at_limit: bool, passages: list | None, facts: list, places: list, wrong: list) -> dict:
    """One reply. `text` None: no reply after the second try. `passages` None: the arm has none (alone).
    `facts` empty: nothing answers. `places` has the marked places of each fact."""
    out = {"outcome": FAILED, "unclear": None, "answer": None, "citations": [], "supported": False, "idle": [],
           "met": 0}
    if text is None:
        return out
    reply = read_reply(text, len(passages or []), at_limit)
    if reply is None:
        out["outcome"] = UNREADABLE
        return out
    out["answer"], out["citations"] = reply.answer, reply.citations
    if passages is not None:
        marked = [p for fact in places for p in fact]
        out["idle"] = [n for n in reply.citations
                       if not (1 <= n <= len(passages) and any(holds_place(passages[n - 1], p) for p in marked))]
    if comparable(reply.answer) in _IDK_ANSWERS:
        out["outcome"] = IDK
        return out
    if not facts:
        out["outcome"] = CLAIM
        return out
    met = facts_met(reply.answer, facts)
    out["met"] = sum(1 for m in met if m)
    if passages is not None:
        cited = [passages[n - 1] for n in reply.citations if 1 <= n <= len(passages)]
        out["supported"] = all(any(holds_place(c, p) for c in cited for p in fact) for fact in places)
    kind = unclear_kind(reply.answer, facts, wrong, met)
    if kind:
        out["outcome"], out["unclear"] = UNCLEAR, kind
    else:
        out["outcome"] = CORRECT if all(met) else WRONG
    return out
