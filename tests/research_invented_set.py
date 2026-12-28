"""An invented set in the form of research/sets/README.md, for the tests of the programs of HYP-9 and HYP-7b
(S8-T51). Every word and id here is made up, or a plain English word; nothing is taken from a set."""

import json
import random
from pathlib import Path

PARTS = ("ba", "do", "fi", "gu", "ke", "lo", "mi", "nu", "pa", "ri", "sa", "tu", "ve", "zo")
ORDINARY = ("same-words", "other-words", "about", "two-places", "number", "by-name")
OPPOSITIONS = ("denial", "time", "amount", "direction")
FILES = 24


def word(rng, seen):
    while True:
        made = "".join(rng.choice(PARTS) for _ in range(3))
        if made not in seen:
            seen.add(made)
            return made


def library(writer):
    """(files as {path: text}, the facts: (path, line, nouns))."""
    rng, seen = random.Random(f"s8t51-{writer}"), set()
    files, facts = {}, []
    for n in range(FILES):
        name, thing, place = word(rng, seen), word(rng, seen), word(rng, seen)
        folder = ("harbour", "bakery", "walks")[n % 3]
        path = f"{folder}/{name}-notes.md"
        lines = [f"notes on the {name}", f"the {name} keeps the {thing} at the {place}",
                 f"a list of what is in the {place}", f"the {thing} is counted on monday"]
        if n % 2:
            lines += [""] + [f"{word(rng, seen)} and {word(rng, seen)} were seen near the wall" for _ in range(3)]
        files[path] = "\n".join(lines) + "\n"
        facts.append((path, name, thing, place))
        if n % 3 == 0:      # a talkative text: small words that the questions hold, and two of their words
            files[f"walks/talk-{n:02d}.txt"] = (
                f"where does it go and who has the key of the hall, what is in the box of the {thing}\n"
                f"where does the {name} go, who has the of the and what is in the\n")
    for k, opposition in enumerate(OPPOSITIONS):
        for n in range(4):
            early, late = word(rng, seen), word(rng, seen)
            for side, (who, when) in enumerate(((early, "before"), (late, "after"))):
                files[f"{opposition}/{who}.txt"] = f"the {who} ferry of {opposition} {n} leaves {when} noon\n"
            facts.append(("pair", opposition, n, (f"{opposition}/{early}.txt", early, "before"),
                          (f"{opposition}/{late}.txt", late, "after")))
    return files, facts


def place(path, line):
    return {"path": path, "start_line": line, "end_line": line}


def questions_of(writer, facts):
    plain = [f for f in facts if f[0] != "pair"]
    pairs = [f for f in facts if f[0] == "pair"]
    out = []
    for k, kind in enumerate(ORDINARY):
        for n in range(1, 11):
            path, name, thing, at = plain[(k * 5 + n) % len(plain)]
            text = (f"where does the {name} keep the {thing}", f"what is in the {at}",
                    f"{thing} counted monday", f"who has the {thing} of the {name}")[n % 4]
            answers = [place(path, 2)]
            if kind == "two-places":
                answers.append(place(path, 4))
            out.append({"id": f"{kind}-{n:02d}", "kind": kind, "question": text, "answers": answers, "note": "made up"})
    for number, (_, opposition, n, early, late) in enumerate(pairs, 1):
        for side, (path, who, when) in enumerate((early, late), 1):
            out.append({"id": f"pair-{number:02d}-{side}", "kind": "pair", "pair": f"pair-{number:02d}",
                        "opposition": opposition, "answers": [place(path, 1)],
                        "question": f"which ferry of {opposition} {n} leaves {when} noon", "note": "made up"})
    for number, (_, opposition, n, early, late) in enumerate(pairs[::2] + pairs[1:4:2], 1):
        for side, (path, who, when) in enumerate((early, late), 1):
            out.append({"id": f"one-sided-{number:02d}-{side}", "kind": "one-sided",
                        "pair": f"one-sided-{number:02d}", "opposition": opposition,
                        "answers": [place(path, 1)] if side == 1 else [], "note": "made up",
                        "question": f"is there a ferry of {opposition} {n} that goes {when} noon"})
    return {"set": writer, "questions": out}


def write_set(root: Path, change=None) -> Path:
    """Writes the set below `root`; `change(writer, data)` may alter the questions first."""
    for writer in ("writer-a", "writer-b"):
        files, facts = library(writer)
        for path, text in files.items():
            target = root / writer / "files" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode("utf-8"))
        data = questions_of(writer, facts)
        if change:
            change(writer, data)
        (root / writer / "questions.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    return root
