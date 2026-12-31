"""A richer invented set at the brief's counts, for the tests that work a judged record again (S8-T51,
ruling 13). Made up words and plain English ones; nothing is taken from a set.

What it has that the plain invented set lacks: long texts with marks that run over a passage's end; plural
and misspelt words in questions; right passages below place 50; names that stand in no text; opposed pairs
that a lower weight turns; and questions of three made shapes, so that the best cut by the scores harms more
than the best fixed number does and the limit of harm decides the choice."""

from __future__ import annotations

import json
import random
from pathlib import Path

from search_platform import core

SYLLABLES = ("ba", "do", "fi", "gu", "ke", "lo", "mi", "nu", "pa", "ri", "sa", "tu", "ve", "zo", "cha", "bre")
COUNTS = (("same-words", 60), ("other-words", 40), ("about", 30), ("two-places", 20), ("number", 20),
          ("by-name", 30))
OPPOSITIONS = {"denial": ("can", "could"), "time": ("was", "is"), "amount": ("our", "your"),
               "direction": ("from", "into")}
SMALL = ("the", "of", "and", "a", "is", "in", "to", "on", "it", "was", "from", "for", "with", "our", "can")
LEADS = ("where is the", "what was the", "who has the", "when do we get the", "how much of the", "tell me about the",
         "which of our", "")


def words(rng, seen, n, syllables=3):
    out = []
    while len(out) < n:
        made = "".join(rng.choice(SYLLABLES) for _ in range(syllables))
        if made not in seen:
            seen.add(made)
            out.append(made)
    return out


def place(path, line, end=None):
    return {"path": path, "start_line": line, "end_line": end or line}


class Writer:
    def __init__(self, writer: str, seed: str, extra: int):
        self.rng = random.Random(f"s8t51-rich-{seed}-{writer}")
        self.writer, self.extra, self.seen = writer, extra, set()
        self.vocabulary = words(self.rng, self.seen, 110)
        self.weights = [1.0 / (n + 4) for n in range(len(self.vocabulary))]
        self.files: dict[str, list[str]] = {}
        self.sectioned: list[str] = []
        self.natural: list[tuple[str, int]] = []        # (path, line) of a line a question may ask of
        self.crossing: list[tuple[str, int, int]] = []  # (path, first, last) over a passage's end

    def pick(self, n):
        return self.rng.choices(self.vocabulary, self.weights, k=n)

    def sentence(self):
        out = []
        for word in self.pick(self.rng.randint(4, 9)):
            if self.rng.random() < 0.45:
                out.append(self.rng.choice(SMALL))
            out.append(word + ("s" if self.rng.random() < 0.15 else ""))
        return " ".join(out)

    def section(self, text: str, avoid: str | None = None) -> tuple[str, int]:
        """A section of its own (so a passage of its own) in some sectioned file but `avoid`."""
        path = self.rng.choice([p for p in self.sectioned if p != avoid])
        self.files[path] += ["## part", text, ""]
        return path, len(self.files[path]) - 1

    def library(self):
        rng = self.rng
        for n in range(60):
            name = words(rng, self.seen, 1)[0]
            path = f"{('harbour', 'bakery', 'walks')[n % 3]}/{name}.md"
            self.files[path] = []
            self.sectioned.append(path)
        for n in range(40):
            first, second = self.pick(2)
            path = f"notes/{('the-', 'of-', 'where-is-', '')[n % 4]}{first}-{second}-{n:02d}.txt"   # listed words
            self.files[path] = [self.sentence() for _ in range(rng.randint(5, 14))]
            self.natural += [(path, line) for line in range(1, len(self.files[path]) + 1)]
        for n in range(12):
            path = f"long/{self.pick(1)[0]}-record-{n:02d}.txt"
            lines = [self.sentence() for _ in range(190)]
            self.files[path] = lines
            self.natural += [(path, line) for line in range(1, len(lines) + 1)]
            ends = [end for _, end, _ in core._line_chunks("\n".join(lines) + "\n")]
            self.crossing += [(path, end - 3, end + 1) for end in ends[:-1] if end + 1 <= len(lines)]
        self.lonely = []                                # a name that stands in no text
        for n in range(8):
            name = words(rng, self.seen, 1, 4)[0]
            path = f"names/{name}.txt"
            self.files[path] = [self.sentence() for _ in range(3)]
            self.lonely.append((name, path))

    def shape(self, number: int):
        """One of the three made shapes; (question, the marked place)."""
        first, second = words(self.rng, self.seen, 2, 4)
        which = ("a",) * 13 + ("b",) * 1 + ("c",) * 6
        shape = which[number % 20]
        if shape == "a":                # the right one holds both words, another holds one: a wide gap
            right = self.section(f"{first} {second}")
            self.section(first, avoid=right[0])
        elif shape == "b":              # the right one is second, and close
            right = self.section(f"{first} {second} kept here now")
            self.section(f"{first} {second}", avoid=right[0])
        else:                           # the right one is second, and far
            right = self.section(f"{first}")
            self.section(f"{first} {second}", avoid=right[0])
        return f"{first} {second}", place(*right)

    def misspelt(self, word):
        at = self.rng.randrange(1, len(word) - 2)
        return word[:at] + word[at + 1] + word[at] + word[at + 2:]

    def asked_of(self, path, line):
        held = [w for w in self.files[path][line - 1].split() if w not in SMALL]
        chosen = self.rng.sample(held, min(len(held), self.rng.randint(1, 3)))
        out = []
        for word in chosen:
            if self.rng.random() < 0.2:
                word = word[:-1] if word.endswith("s") else word + "s"
            if self.rng.random() < 0.08 and len(word) > 5:
                word = self.misspelt(word)
            out.append(word)
        return f"{self.rng.choice(LEADS)} {' '.join(out)}".strip()

    def natural_question(self, kind, number):
        rng = self.rng
        if kind == "by-name" and number < len(self.lonely):
            name, path = self.lonely[number]
            return name, [place(path, 1)]
        if number % 4 == 0 and self.crossing:
            path, first, last = self.crossing[rng.randrange(len(self.crossing))]
            return self.asked_of(path, first + rng.randrange(5)), [place(path, first, last)]
        path, line = rng.choice(self.natural)
        text = self.asked_of(path, line)
        if kind == "by-name":
            text = f"{text} in the {path.split('/')[-1].rsplit('.', 1)[0].replace('-', ' ')}"
        answers = [place(path, line)]
        if kind == "two-places":
            answers.append(place(*rng.choice(self.natural)))
        return text, answers

    def ordinary(self):
        out, number, natural = [], 0, 0
        counts = [(kind, n + (self.extra if kind == "same-words" else 0)) for kind, n in COUNTS]
        for kind, count in counts:
            for n in range(1, count + 1):
                number += 1
                if number % 5 in (1, 2, 3, 4):
                    text, at = self.shape(number // 5 * 4 + number % 5)
                    answers = [at]
                else:
                    text, answers = self.natural_question(kind, natural if kind != "by-name" else n - 1)
                    natural += 1
                out.append({"id": f"{kind}-{n:02d}", "kind": kind, "question": text, "answers": answers,
                            "note": "made up"})
        return out

    def opposed(self):
        """40 pairs and 10 one-sided ones. The two texts differ by one small word; the right one of the first
        question is longer by some words, so that a low weight on the small word turns it."""
        out = []
        for kind, pairs in (("pair", 40), ("one-sided", 10)):
            for number in range(1, pairs + 1):
                opposition = list(OPPOSITIONS)[number % 4]
                small, other = OPPOSITIONS[opposition]
                thing, where = words(self.rng, self.seen, 2, 4)
                longer = " ".join(f"and{n}x" for n in range(self.rng.randrange(0, 40, 2)))
                first = self.section(f"{thing} goes {small} {where} {longer}".strip())
                marks = [[place(*first)]]
                if kind == "pair":
                    # every fourth pair's second text also holds `which`, which only the question's full weight favours
                    pull = " which which which" if number % 4 == 0 else ""
                    marks.append([place(*self.section(f"{thing} goes {other} {where}{pull}", avoid=first[0]))])
                else:
                    marks.append([])
                for side, (word, answers) in enumerate(zip((small, other), marks), 1):
                    out.append({"id": f"{kind}-{number:02d}-{side}", "kind": kind, "pair": f"{kind}-{number:02d}",
                                "opposition": opposition, "question": f"which {thing} goes {word} the {where}",
                                "answers": answers, "note": "made up"})
        return out


def write_set(root: Path, seed: str = "one", extra_b: int = 0) -> Path:
    """Writes the set below `root`: the brief's counts, and `extra_b` more `same-words` of the second writer."""
    for writer in ("writer-a", "writer-b"):
        made = Writer(writer, seed, extra_b if writer == "writer-b" else 0)
        made.library()
        questions = made.ordinary() + made.opposed()
        for path, lines in made.files.items():
            target = root / writer / "files" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
        (root / writer / "questions.json").write_text(
            json.dumps({"set": writer, "questions": questions}, indent=1) + "\n", encoding="utf-8")
    return root
