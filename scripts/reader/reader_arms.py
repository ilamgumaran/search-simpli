"""What the three arms hand over, and the prompts, byte for byte (the registration's "The arms" and "The reader")."""

from __future__ import annotations

import sys
import unicodedata
from pathlib import Path
from typing import Callable, NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import local_context_score as scorer  # noqa: E402

BUDGET = 6000
ARMS = ("alone", "today", "right")
NO_PASSAGE = "(No passage was found.)"
FORBIDDEN_MARKS = ("<|im_", "<think>", "</think>")

SYSTEM_PASSAGES = (
    "You answer questions about a person's own files. You are given numbered passages from those files. "
    "Use only what the passages say, and nothing you know from elsewhere.\n"
    "Reply with exactly two lines and nothing else:\n"
    "ANSWER: the answer, as short as possible, in the words, names, numbers and dates of the passages\n"
    "SOURCES: the numbers of the passages that state the answer, like [1] or [1] [3]\n"
    "If the question asks for several things, put all of them on the ANSWER line.\n"
    "If the passages do not state the answer, reply with exactly this one line:\n"
    "ANSWER: I do not know")
SYSTEM_ALONE = (
    "You answer questions about a person's own files. You are not given the files.\n"
    "Reply with exactly one line and nothing else:\n"
    "ANSWER: the answer, as short as possible\n"
    "If you do not know the answer, reply with exactly this one line:\n"
    "ANSWER: I do not know")


class Passage(NamedTuple):
    path: str
    start_line: int
    end_line: int
    text: str


class Place(NamedTuple):
    path: str
    start_line: int
    end_line: int


def today_passages(units: list, budget: int = BUDGET) -> list[Passage]:
    """The engine's results in its order, cut by the scorer's `within_budget`: a result that would bring the bytes
    above the budget is not taken, nor any after it; none is cut. A `scan` hit is a passage of one line."""
    return [Passage(u["path"], u["line"] if u["line"] is not None else u["start_line"],
                    u["line"] if u["line"] is not None else u["end_line"], u["text"])
            for u in scorer.within_budget(units, budget)]


def right_places(parts: list) -> list[Place]:
    """The first place of each part; places of one file that share a line or touch become one, until none can be
    joined; in the order of the first part that each holds."""
    # (first part it holds, path, start, end)
    places = [(i, part[0]["path"], part[0]["start_line"], part[0]["end_line"]) for i, part in enumerate(parts)]
    joined = True
    while joined:
        joined = False
        for a in range(len(places)):
            for b in range(a + 1, len(places)):
                i, path, s, e = places[a]
                j, other, s2, e2 = places[b]
                if unicodedata.normalize("NFC", path) == unicodedata.normalize("NFC", other) \
                        and s <= e2 + 1 and s2 <= e + 1:
                    places[a] = (min(i, j), path, min(s, s2), max(e, e2))
                    del places[b]
                    joined = True
                    break
            if joined:
                break
    return [Place(path, s, e) for _, path, s, e in sorted(places, key=lambda p: p[0])]


def right_passages(parts: list, read_lines: Callable[[str], list]) -> list[Passage]:
    """The marked lines: of each place its lines joined by "\\n", no line end after the last."""
    out = []
    for place in right_places(parts):
        lines = read_lines(place.path)
        if not 1 <= place.start_line <= place.end_line <= len(lines):
            raise ValueError("%s: lines %d-%d are not in the file" % place)
        out.append(Passage(place.path, place.start_line, place.end_line,
                           "\n".join(lines[place.start_line - 1:place.end_line])))
    return out


def passage_block(passages: list) -> str:
    if not passages:
        return NO_PASSAGE + "\n\n"
    return "".join("[%d] %s, lines %d-%d\n%s\n\n" % (n, p.path, p.start_line, p.end_line, p.text)
                   for n, p in enumerate(passages, 1))


def messages(arm: str, question: str, passages: list) -> tuple[str, str]:
    """(system text, user text) of a call."""
    if arm == "alone":
        return SYSTEM_ALONE, "Question: " + question
    return SYSTEM_PASSAGES, "Passages:\n\n" + passage_block(passages) + "Question: " + question


def chat(system: str, user: str) -> str:
    """The model's chat form with thinking off, as plain text."""
    return ("<|im_start|>system\n%s<|im_end|>\n<|im_start|>user\n%s<|im_end|>\n<|im_start|>assistant\n"
            "<think>\n\n</think>\n\n" % (system, user))


def prompt(arm: str, question: str, passages: list) -> str:
    return chat(*messages(arm, question, passages))


def forbidden_mark(question: str, passages: list) -> str | None:
    """The first forbidden mark in the question or a passage (its path too), or None."""
    for text in [question] + [p.path + "\n" + p.text for p in passages]:
        for mark in FORBIDDEN_MARKS:
            if mark in text:
                return mark
    return None
