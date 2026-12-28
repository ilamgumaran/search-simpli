#!/usr/bin/env python3
"""Write the ladder's corpus: invented text with known facts (S9-T26).

    python3 scripts/ladder/gen_corpus.py --root LADDER_ROOT [--init-root] --stage 100MB [--rare-share 0.1]

Under `<root>/<name>/` (name: `<stage>-seed<seed>`, with `-rare<share>` when the
share of rare words is not a tenth) it writes

    corpus/          the folder an engine indexes
    manifest.jsonl   what was written, one line a file (outside the folder)
    needles.jsonl    the planted facts and their questions (outside the folder)

and prints one line of totals. See docs/ladder/README.md for the fields.

**Invented data only.** Words are ordinary English forms (from
`scripts/gen_prose_corpus.py`) followed by a long tail of made-up words; every
name, code and fact is made up here.

**Prefix.** File number i depends only on the seed, the version, the scale and i,
never on the target, so a smaller stage is the first files of a larger one. A
file that would cross a stage boundary is cut there, at the same byte whatever
the target, so each stage holds exactly its size of eligible text.

**Two different facts** (`--two-facts`, off unless asked for; S9-T31). Each group also plants facts for three kinds
of question that need two facts. Without the option the bytes are as before; with it the corpus is another one, in a
folder of its own (`-twofacts`), and its header says so.

**Memory.** One file's text is held at a time (the word table is made once).
The same seed and version give the same bytes. Standard library only.
"""
import argparse
import hashlib
import json
import math
import os
import platform
import random
import subprocess
import sys
import time
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import common  # noqa: E402
from gen_prose_corpus import TOPICS, build_vocabulary as english_forms, wrap  # noqa: E402

GENERATOR_VERSION = "ladder-corpus-1"
TWO_FACTS_SUFFIX = "-two-facts"  # added to the version of a corpus with the kinds of two different facts
SEED = 20261227
RARE_SHARE = 0.10
TRACK_SHARES = {"natural": 0.90, "rare": RARE_SHARE}
LABEL = "ladder-restricted"

# The word table of the natural track: the English forms first, then made-up
# words, drawn by a Zipf-Mandelbrot law of two slopes, as running text has: a
# gentle one for the first ranks and a steeper one past them.
VOCABULARY = 1_500_000
EXPONENT, KNEE, TAIL_EXPONENT = 1.05, 6_000, 1.75
SHIFT = 2.7

# Sizes in bytes. A file's class is drawn for each file; the large and huge ones
# come at set places in the running total.
TINY = (90, 600)
NOTE_MEDIAN, NOTE_SIGMA, NOTE_MAX = 3_000, 0.9, 60_000
LONG_MEDIAN, LONG_SIGMA, LONG_MAX = 40_000, 0.7, 400_000
LARGE = (1_000_000, 3_000_000)
LARGE_FIRST, LARGE_EVERY = 12_000_000, 25_000_000
HUGE = (9_800_000, common.MAX_FILE_BYTES - 1_000)
HUGE_FIRST, HUGE_EVERY = 30_000_000, 300_000_000

# A group of planted facts every SPACING bytes at first, then every 1/20 of the
# way so far: every stage has groups in its first tenth and in its last.
GROUP_FIRST, GROUP_SPACING = 1_000_000, 5_000_000
GROUP_ROOM = 300_000  # a group ends within this many bytes of where it starts
GROUP_FILE_MAX = 2 * NOTE_MEDIAN  # no larger file lies inside a group, so that bound holds
ROLE_GAP = 3  # every third file of a group holds a planted line
ROLES = ("identifier", "name", "two_a", "changed_old", "unanswerable_a", "filename_only",
         "labelled", "two_b", "unanswerable_b", "changed_new", "distractor_a", "distractor_b")
# The further files of a group with `two_facts`: two of one name, two of two names, the present fact of the pair whose
# other fact no file states, and two that say the same wording about other names.
TWO_FACT_ROLES = ("one_a", "names_a", "missing_a", "one_b", "names_b", "facts_distractor_a", "facts_distractor_b")
FACT_NAMES = 200_000  # the names of these facts, far from those of the other facts

CONSONANTS = "bdfgklmnprstvz"  # the tail words
RESERVED = "qxjwh"  # names of planted facts only, so they occur nowhere else
VOWELS = "aeiou"
BOILERPLATE = ("This page belongs to an invented archive kept for measurement.",
               "Nothing on it describes a real person, place or firm.")
RARE_KEYS = ("order", "batch", "device", "session", "ticket", "parcel", "sensor", "account")
MONTHS = ("March", "April", "May", "June", "July", "August")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")


def tail_word(index: int) -> str:
    """The made-up word of rank `index`: a different word for each index below
    70**4, about 24 million."""
    syllables = len(CONSONANTS) * len(VOWELS)
    space = syllables ** 4
    mixed = (index * 48_611 + 12_345) % space  # 48_611 is prime to 70**4
    # Three syllables or four, so that the tail's words are not all one length.
    parts = 4
    if mixed < syllables ** 3:
        parts = 3
    out = []
    for _ in range(parts):
        mixed, digit = divmod(mixed, syllables)
        out.append(CONSONANTS[digit // 5] + VOWELS[digit % 5])
    return "".join(out) + ("" if index % 7 > 3 else "nrst"[index % 7])


def build_table(size: int = VOCABULARY):
    words = english_forms()
    seen = set(words)
    index = 0
    while len(words) < size:
        word = tail_word(index)
        index += 1
        if word not in seen:
            seen.add(word)
            words.append(word)
    cumulative = []
    total = 0.0
    joined = (KNEE + SHIFT) ** (TAIL_EXPONENT - EXPONENT)  # the two slopes meet at the knee
    for rank in range(1, len(words) + 1):
        if rank <= KNEE:
            total += (rank + SHIFT) ** -EXPONENT
        else:
            total += joined * (rank + SHIFT) ** -TAIL_EXPONENT
        cumulative.append(total)
    return words, cumulative


def needle_name(number: int) -> str:
    """A capitalised name of reserved letters, one for each number below 25**4."""
    base = len(RESERVED) * len(VOWELS)
    number = (number * 48_611 + 7_777) % (base ** 4)  # 48_611 is prime to 25**4
    out = []
    for _ in range(4):
        number, digit = divmod(number, base)
        out.append(RESERVED[digit // 5] + VOWELS[digit % 5])
    return "".join(out).capitalize()


class Spec:
    """What file number `index` is, apart from its text."""

    __slots__ = ("index", "track", "kind", "size", "path", "duplicate_of")

    def __init__(self, index, track, kind, size, path, duplicate_of=None):
        self.index, self.track, self.kind, self.size = index, track, kind, size
        self.path, self.duplicate_of = path, duplicate_of


class Generator:
    def __init__(self, seed: int, scale: int = 1, vocabulary: int = 0, rare_share: float = RARE_SHARE,
                 two_facts: bool = False):
        self.two_facts = two_facts
        self.seed = seed
        self.rare_share = rare_share
        self.scale = scale
        if not vocabulary:
            vocabulary = VOCABULARY if scale == 1 else 60_000
        self.words, self.cumulative = build_table(vocabulary)
        self.small = min(scale, 10)  # notes shrink less than the large files in a scaled corpus

    def rng(self, *key) -> random.Random:
        number = self.seed
        for part in key:
            number = number * 10_000_019 + part
        return random.Random(number)

    # -- text ---------------------------------------------------------------

    def draw(self, rng, count: int) -> list:
        return rng.choices(self.words, cum_weights=self.cumulative, k=count)

    def sentences(self, rng, room: int) -> str:
        """A paragraph of two to seven sentences, about `room` bytes at most."""
        count = rng.randint(2, 7)
        lengths = [rng.randint(6, 22) for _ in range(count)]
        while len(lengths) > 1 and sum(lengths) * 6 > room + 200:
            lengths.pop()
        words = self.draw(rng, sum(lengths))
        out, at = [], 0
        for length in lengths:
            part = words[at:at + length]
            at += length
            if length > 9 and rng.random() < 0.4:
                part[length // 2] += ","
            text = " ".join(part)
            out.append(text[0].upper() + text[1:] + (".\x20" if rng.random() < 0.93 else "?\x20"))
        return "".join(out).rstrip()

    def title(self, rng, low=1, high=4) -> str:
        return " ".join(self.draw(rng, rng.randint(low, high))).capitalize()

    def code(self, rng, prefix: str) -> str:
        return f"{prefix}-{rng.getrandbits(32):08X}"

    def lines_of(self, rng, kind: str, size: int):
        """Lines of one kind, without end, until their bytes pass `size`."""
        made = 0
        number = 0
        wrap_width = rng.randint(72, 80) if rng.random() < 0.5 else 0
        while made <= size:
            if kind == "md":
                if number == 0:
                    lines = [f"# {self.title(rng, 2, 4)}", ""]
                    if rng.random() < 0.05:
                        lines += list(BOILERPLATE) + [""]
                elif number % rng.randint(3, 4) == 0:
                    lines = [f"## {self.title(rng)}", ""]
                elif rng.random() < 0.1:
                    lines = ["- " + " ".join(self.draw(rng, rng.randint(2, 9))) for _ in range(rng.randint(2, 6))]
                    lines.append("")
                else:
                    text = self.sentences(rng, size - made)
                    lines = (wrap(text, wrap_width) if wrap_width else [text]) + [""]
            elif kind == "txt":
                text = self.sentences(rng, size - made)
                lines = (wrap(text, wrap_width) if wrap_width else [text]) + [""]
            elif kind == "csv":
                if number == 0:
                    lines = ["row,item,place,count,note"]
                else:
                    a, b, c, d = self.draw(rng, 4)
                    lines = [f"{number},{a},{b},{rng.randint(1, 500)},{c} {d}"]
            elif kind == "log":
                words = " ".join(self.draw(rng, rng.randint(4, 12)))
                lines = [f"2031-{1 + number % 12:02d}-{1 + number % 28:02d} "
                         f"{number % 24:02d}:{rng.randrange(60):02d} {rng.choice(('info', 'info', 'warn'))} {words}"]
            elif kind == "longline":
                lines = [" ".join(self.draw(rng, max(20, (size - made) // 6 + 8)))]
            elif kind == "ids":
                lines = [f"{rng.choice(RARE_KEYS)} id={self.code(rng, 'ZK')} ref={self.code(rng, 'MB')} "
                         f"state={rng.choice(('open', 'closed', 'held'))}"]
            else:  # "codes": a table of part numbers
                if number == 0:
                    lines = ["part,serial,checksum"]
                else:
                    lines = [f"PN-{rng.randrange(10 ** 8):08d},SN-{rng.getrandbits(48):012x},{rng.getrandbits(24):06x}"]
            for line in lines:
                yield line
                made += len(line) + 1
            number += 1

    def body(self, spec: Spec, extra: list) -> bytes:
        """The text of a file: exactly `spec.size` bytes of UTF-8, holding the
        lines of `extra` whole. The same spec gives the same bytes."""
        rng = self.rng(1, spec.index)
        planted = "".join(line + "\n" for line in extra)
        room = max(0, spec.size - len(planted))
        lines = []
        made = 0
        for line in self.lines_of(rng, spec.kind, room):
            if made >= room:
                break
            lines.append(line)
            made += len(line) + 1
        text = "".join(line + "\n" for line in lines)[:room]
        if text and not text.endswith("\n"):
            text = text[:-1] + "\n"
        if extra:
            # After a line near the middle, so a planted line is not always first.
            cut = text.rfind("\n", 0, rng.randint(0, len(text))) + 1
            text = text[:cut] + planted + text[cut:]
        return text.encode("ascii")

    # -- the plan of the files -------------------------------------------------

    def folder(self, rng, index: int, track: str) -> str:
        parts = [track, TOPICS[(index // 40 * 7) % len(TOPICS)]]
        depth = rng.choice((0, 1, 1, 2, 2, 3))
        for level in range(depth):
            parts.append(f"{('year', 'set', 'box')[level]}-{(index // 200 + level * 3) % 12:02d}")
        if depth == 3 and index % 11 == 0:
            parts += ["old", "kept"]
        return "/".join(parts)

    def spec(self, index: int, track: str, kind: str, size: int, name: str = "") -> Spec:
        rng = self.rng(2, index)
        extension = {"md": "md", "txt": "txt", "csv": "csv", "log": "log", "longline": "txt",
                     "ids": "log", "codes": "csv"}[kind]
        if not name:
            words = self.draw(rng, 2)
            name = f"{words[0]}-{words[1]}-{index:07d}.{extension}"
        return Spec(index, track, kind, size, f"{self.folder(rng, index, track)}/{name}")

    def ordinary(self, rng, track: str):
        """The kind and size of a file that holds no planted fact."""
        if track == "rare":
            kind = rng.choice(("ids", "ids", "codes"))
        else:
            kind = rng.choices(("md", "txt", "csv", "log", "longline"), weights=(55, 26, 9, 8, 2))[0]
        draw = rng.random()
        if draw < 0.15:
            size = rng.randint(*TINY) // self.small
        elif draw < 0.82:
            size = int(min(NOTE_MAX, rng.lognormvariate(math.log(NOTE_MEDIAN), NOTE_SIGMA))) // self.small
        else:
            size = int(min(LONG_MAX, rng.lognormvariate(math.log(LONG_MEDIAN), LONG_SIGMA))) // self.small
        return kind, max(60, size)


class Group:
    """The planted facts number `number`: the lines each role file gets, and the
    needles that name them once every file of the group is written."""

    def __init__(self, gen: Generator, number: int):
        self.gen = gen
        self.number = number
        self.rng = gen.rng(3, number)
        self.queue = list(ROLES)
        self.places = {}  # role -> list of (path, first_line, last_line, first_byte, last_byte, end)
        self.lines = {}
        self.names = {}
        names = [needle_name(number * 16 + slot) for slot in range(16)]
        code = f"QXL-{number:05d}-{self.rng.getrandbits(16):04X}"
        other = f"QXL-{number:05d}-{self.rng.getrandbits(16):04X}X"
        day, later = self.rng.sample(DAYS, 2)
        pump, keeper_a, keeper_b, place, festival, town, meeting, lantern, ledger, shelf, vault = names[:11]
        spare = names[11]
        self.facts = dict(pump=pump, place=place, festival=festival, town=town, meeting=meeting,
                          lantern=lantern, ledger=ledger, shelf=shelf, vault=vault, spare=spare,
                          keeper=f"{keeper_a} {keeper_b}", code=code, day=day, later=later,
                          number=10 + number % 90, combination=f"QXL-V{number:05d}-{self.rng.getrandbits(16):04X}")
        f = self.facts
        month = MONTHS[number % len(MONTHS)]
        self.lines = {
            "identifier": [f"The service tag of the {pump} pump is {code}."],
            "name": [f"{f['keeper']} is the keeper of the {place} lighthouse."],
            "two_a": [f"The {festival} festival is held in the town of {town}."],
            "two_b": [f"Every year the town of {town} hosts the {festival} festival."],
            "changed_old": [f"As of 3 {month} 2030 the {meeting} meeting is held on {day}."],
            "changed_new": [f"Update of 9 {month} 2031: the {meeting} meeting is now held on {later}, "
                            f"and no longer on {day}."],
            "unanswerable_a": [f"The handle of the {lantern} lantern was polished."],
            "unanswerable_b": [f"What was noted about it is the colour of the {ledger} ledger."],
            "filename_only": [],
            "labelled": [f"The combination of the {vault} vault is {f['combination']}."],
            "distractor_a": [f"The {vault} vault was painted last spring, and the {meeting} meeting room too.",
                             f"A second {pump} pump carries the service tag {other} in the {spare} shed."],
            "distractor_b": [f"A keeper visited the {place} lighthouse; the {festival} festival was mentioned."],
        }
        self.filename = f"{shelf.lower()}-shelf-{f['number']}-sealed.txt"
        if gen.two_facts:
            self.plant_two_facts()

    def plant_two_facts(self) -> None:
        """The lines of the facts of the three kinds, and the same wording about other names. Their names are not
        those of the other facts, and no draw of the group's other facts is moved."""
        n = [needle_name(FACT_NAMES + self.number * 32 + slot) for slot in range(32)]
        person = lambda a, b: f"{n[a]} {n[b]}"  # noqa: E731
        ferry, pier, mill, clock, orchard = n[0], n[1], n[2], n[3], n[4]
        captain, mender, tender, miller = person(5, 6), person(7, 8), person(9, 10), person(11, 12)
        self.two = dict(ferry=ferry, mill=mill, clock=clock, orchard=orchard)
        self.two_answers = dict(pier=pier, captain=captain, mender=mender, tender=tender, miller=miller)
        self.queue += list(TWO_FACT_ROLES)
        self.lines.update({
            "one_a": [f"The {ferry} ferry leaves from the {pier} pier."],
            "one_b": [f"{captain} is the captain of the {ferry} ferry."],
            "names_a": [f"{mender} mends the {clock} clock."],
            "names_b": [f"{tender} tends the {orchard} orchard."],
            "missing_a": [f"{miller} is the miller of the {mill} mill."],
            "facts_distractor_a": [f"The {n[13]} ferry leaves from the {n[14]} pier.",
                                   f"{person(15, 16)} mends the {n[17]} clock.",
                                   f"{person(18, 19)} replaced the water wheel of the {n[20]} mill."],
            "facts_distractor_b": [f"{person(21, 22)} is the captain of the {n[23]} ferry.",
                                   f"{person(24, 25)} tends the {n[26]} orchard.",
                                   f"{person(27, 28)} is the miller of the {n[29]} mill."],
        })

    def record(self, role: str, spec: Spec, data: bytes, end: int) -> None:
        """Where the role's line lies in the file, or the file itself for a fact
        that is only in its name."""
        lines = self.lines[role]
        if not lines:
            self.places.setdefault(role, []).append((spec.path, 0, 0, 0, 0, end))
            return
        first = data.index(lines[0].encode("ascii"))
        block = "\n".join(lines).encode("ascii")
        if data[first:first + len(block)] != block:
            raise AssertionError("planted lines are not where they were put")
        first_line = data.count(b"\n", 0, first) + 1
        self.places.setdefault(role, []).append(
            (spec.path, first_line, first_line + len(lines) - 1, first, first + len(block) - 1, end))

    def needles(self) -> list:
        f = self.facts
        out = []

        def add(kind, question, roles, answer, old_roles=(), **more):
            used = [p for role in roles for p in self.places[role]]
            old = [p for role in old_roles for p in self.places[role]]
            row = {"id": f"n{self.number:05d}-{kind}", "kind": kind, "question": question,
                   "places": [place(p) for p in used],
                   "stage": common.stage_of(max(p[5] for p in used + old), self.gen.scale),
                   "answer": answer}
            if old:
                row["superseded"] = [place(p) for p in old]
            row.update(more)
            out.append(row)

        add("identifier", f"Which pump has the service tag {f['code']}?", ["identifier"], f["pump"])
        add("name", f"Who is the keeper of the {f['place']} lighthouse?", ["name"], f["keeper"])
        add("two_files", f"Which town hosts the {f['festival']} festival?", ["two_a", "two_b"], f["town"])
        add("changed", f"On which day is the {f['meeting']} meeting held now?", ["changed_new"], f["later"],
            old_roles=("changed_old",))
        seen = [p for role in ("unanswerable_a", "unanswerable_b") for p in self.places[role]]
        out.append({"id": f"n{self.number:05d}-unanswerable", "kind": "unanswerable",
                    "question": f"What was the colour of the handle of the {f['lantern']} lantern?",
                    "places": [], "stage": common.stage_of(max(p[5] for p in seen), self.gen.scale),
                    "answer": "", "seen_in": [place(p) for p in seen]})
        add("filename_only", f"Which file records that the {f['shelf']} shelf {f['number']} is sealed?",
            ["filename_only"], self.filename[:-4])
        add("labelled", f"What is the combination of the {f['vault']} vault?", ["labelled"], f["combination"],
            asker={"labels": [LABEL]})
        if self.gen.two_facts:
            out += self.two_fact_needles()
        return out

    def two_fact_needles(self) -> list:
        t, a = self.two, self.two_answers

        def fact(identity, subject, words, answer):
            return {"id": identity, "subject": subject, "words": words, "answer": answer}

        def made(kind, question, facts, roles, seen=()):
            used = [(one["id"], p) for one, role in zip(facts, roles) for p in self.places[role]]
            others = [p for role in seen for p in self.places[role]]
            row = {"id": f"n{self.number:05d}-{kind}", "kind": kind, "question": question,
                   "places": [dict(place(p), fact=identity) for identity, p in used],
                   "stage": common.stage_of(max(p[5] for p in [p for _, p in used] + others), self.gen.scale),
                   "answer": "", "facts": facts}
            if seen:
                row["seen_in"] = [place(p) for p in others]
            return row

        return [
            made("two_facts_one_name",
                 f"Which pier does the {t['ferry']} ferry leave from and who is the captain of the {t['ferry']} ferry?",
                 [fact("a", t["ferry"], ["pier", "leaves"], a["pier"]),
                  fact("b", t["ferry"], ["captain"], a["captain"])], ["one_a", "one_b"]),
            made("two_facts_two_names",
                 f"Who mends the {t['clock']} clock and who tends the {t['orchard']} orchard?",
                 [fact("a", t["clock"], ["mends", "clock"], a["mender"]),
                  fact("b", t["orchard"], ["tends", "orchard"], a["tender"])], ["names_a", "names_b"]),
            made("two_facts_one_missing",
                 f"Who is the miller of the {t['mill']} mill and who replaced the water wheel of the {t['mill']} mill?",
                 [fact("a", t["mill"], ["miller"], a["miller"]),
                  dict(fact("b", t["mill"], ["replaced", "water", "wheel"], ""), missing=True)], ["missing_a"],
                 seen=["facts_distractor_a"]),
        ]


def place(found) -> dict:
    path, first_line, last_line, first_byte, last_byte, _ = found
    return {"path": path, "first_line": first_line, "last_line": last_line,
            "first_byte": first_byte, "last_byte": last_byte}


def controls(gen: Generator) -> list:
    """The negative controls: files that must not be counted as indexed text.
    Each is (path, bytes, reason, file mode or None)."""
    rng = gen.rng(4, 0)
    limit = common.MAX_FILE_BYTES // gen.scale
    big = gen.body(Spec(-1, "control", "txt", limit + 4096, ""), [])
    pdf = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<< /Type /Catalog >>\nstream\n" + bytes(range(256)) * 4
    image = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + bytes(rng.getrandbits(8) for _ in range(600))
    latin = b"Caf\xe9 accounts, kept in another encoding.\n" + b"r\xe9sum\xe9 \xfc\xfd\n" * 20
    closed = gen.body(Spec(-2, "control", "txt", 700, ""), [])
    return [
        ("controls/over-the-limit.txt", big, "over_limit", None),
        ("controls/not-utf8.txt", latin, "not_utf8", None),
        ("controls/made-up.pdf", pdf, "unsupported_pdf", None),
        ("controls/scan-0001", image, "binary_image", None),
        ("controls/empty.txt", b"", "empty", None),
        ("controls/cannot-be-read.txt", closed, "unreadable", 0),
    ]


def current_commit() -> str:
    top = Path(__file__).resolve().parents[2]
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=top, check=True,
                              capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=top, check=True,
                               capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return head + ("-dirty" if dirty else "")


def line_of(record: dict) -> str:
    return json.dumps(record, ensure_ascii=True, separators=(",", ":")) + "\n"


def track_shares(rare_share: float) -> dict:
    """The header's shares; the default is written as it always was."""
    if rare_share == RARE_SHARE:
        return dict(TRACK_SHARES)
    return {"natural": round(1 - rare_share, 6), "rare": rare_share}


def check_rare_share(rare_share: float) -> None:
    if not 0 <= rare_share < 1:
        raise common.Refused("the rare share is 0 or more and below 1")


def default_name(stage_or_bytes, seed: int, rare_share: float = RARE_SHARE, two_facts: bool = False) -> str:
    """The corpus's folder under the root; the share is named only when it is not a tenth."""
    share = "" if rare_share == RARE_SHARE else f"-rare{rare_share:g}"
    return f"{stage_or_bytes}-seed{seed}{share}{'-twofacts' if two_facts else ''}"


def generator_version(two_facts: bool = False) -> str:
    return GENERATOR_VERSION + (TWO_FACTS_SUFFIX if two_facts else "")


def generate(out: Path, target: int, seed: int = SEED, scale: int = 1, commit: str = "",
             vocabulary: int = 0, rare_share: float = RARE_SHARE, two_facts: bool = False) -> dict:
    """Write `out/corpus`, `out/manifest.jsonl` and `out/needles.jsonl` for
    `target` bytes of eligible text. `scale` divides the stages, the large files
    and the spacing of the planted facts (tests only). `out` must not exist."""
    last = common.STAGES[-1][1] // scale
    if not 0 < target <= last:
        raise common.Refused(f"the target must be 1 to {last} bytes: the ladder stops at 10 GB")
    if out.exists():
        raise common.Refused(f"{out.name} exists already; nothing is written over")
    check_rare_share(rare_share)
    gen = Generator(seed, scale, vocabulary, rare_share, two_facts)
    corpus = out / "corpus"
    corpus.mkdir(parents=True)
    folders = set()

    def write(path: str, data: bytes, mode=None) -> None:
        full = corpus / path
        if full.parent not in folders:
            full.parent.mkdir(parents=True, exist_ok=True)
            folders.add(full.parent)
        with open(full, "xb") as handle:
            handle.write(data)
        if mode is not None:
            os.chmod(full, mode)

    header = {"record": "header", "generator_version": generator_version(two_facts), "seed": seed,
              "track_shares": track_shares(rare_share), "commit": commit or current_commit(), "scale": scale,
              "python_version": platform.python_version(),
              "target_bytes": target, "max_file_bytes": common.MAX_FILE_BYTES // scale,
              "stages": {name: size // scale for name, size in common.STAGES}}
    if two_facts:
        header["two_facts"] = True
    boundaries = [size // scale for _, size in common.STAGES]
    totals = {"natural": 0, "rare": 0}
    total, index, files, needle_count, control_bytes = 0, 0, 0, 0, 0
    next_large, next_huge = LARGE_FIRST // scale, HUGE_FIRST // scale
    group_at, group_number, group, gap = GROUP_FIRST // scale, 0, None, 0
    room = GROUP_ROOM // gen.small * (2 if two_facts else 1)  # a group with more files needs more room
    recent = deque(maxlen=400)  # specs of plain files, for the duplicates

    with open(out / "manifest.jsonl", "x", encoding="ascii") as manifest, \
            open(out / "needles.jsonl", "x", encoding="ascii") as needles:
        manifest.write(line_of(header))
        for path, data, reason, mode in controls(gen):
            write(path, data, mode)
            control_bytes += len(data)
            manifest.write(line_of({"path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                                    "stage": common.STAGES[0][0], "status": reason, "track": "control"}))
        while total < target:
            boundary = next(b for b in boundaries if b > total)
            rng = gen.rng(5, index)
            huge_due = total >= next_huge and total + HUGE[1] // scale < boundary
            large_due = total >= next_large and total + LARGE[1] // scale < boundary
            # A large file that is due goes before a new group, never inside one.
            if group is None and total >= group_at and not (huge_due or large_due):
                # A group too near a boundary is left out, whatever the target.
                if total + room < boundary:
                    group = Group(gen, group_number)
                    gap = 0
                group_number += 1
                group_at += max(GROUP_SPACING // scale, group_at // 20)
            role, extra, spec, labels = None, [], None, None
            if group is not None:
                if gap == 0 and group.queue:
                    role = group.queue.pop(0)
                gap = (gap + 1) % ROLE_GAP
            if role:
                extra = group.lines[role]
                size = max(200, min(GROUP_FILE_MAX, int(rng.lognormvariate(math.log(NOTE_MEDIAN), 0.6))) // gen.small)
                size += sum(len(line) + 1 for line in extra)  # the file has text of its own too
                name = group.filename if role == "filename_only" else ""
                spec = gen.spec(index, "natural", rng.choice(("md", "md", "txt")), size, name)
                if role == "filename_only":
                    spec.path = f"natural/records/{group.filename}"
                if role == "labelled":
                    spec.path = f"restricted/{spec.path.rsplit('/', 1)[1]}"
                    labels = [LABEL]
            elif group is None and huge_due:
                size = rng.randint(*HUGE) // scale
                spec = gen.spec(index, "natural", rng.choice(("md", "txt", "log")), size)
                next_huge += HUGE_EVERY // scale
            elif group is None and large_due:
                size = rng.randint(*LARGE) // scale
                spec = gen.spec(index, "natural", rng.choice(("md", "txt", "csv", "log")), size)
                next_large += LARGE_EVERY // scale
            else:
                if group is None and index % 97 == 50 and recent:
                    old = recent[rng.randrange(len(recent))]
                    if total + old.size <= boundary:
                        rng_name = gen.rng(2, index)
                        spec = Spec(old.index, old.track, old.kind, old.size,
                                    f"{gen.folder(rng_name, index, old.track)}/copy-{index:07d}-of-"
                                    f"{old.path.rsplit('/', 1)[1]}", old.path)
                if spec is None:
                    behind = totals["rare"] < gen.rare_share * total
                    track = "rare" if behind and group is None else "natural"
                    kind, size = gen.ordinary(rng, track)
                    if group is not None:
                        size = min(size, GROUP_FILE_MAX // gen.small)
                    spec = gen.spec(index, track, kind, size)
            if spec.duplicate_of is None:
                if total + spec.size > boundary:
                    if role:
                        raise AssertionError("a planted file would cross a stage boundary")
                    spec.size = boundary - total
                data = gen.body(spec, extra)
                if not role and spec.size >= 200:
                    recent.append(spec)
            else:
                data = gen.body(spec, [])
            write(spec.path, data)
            total += len(data)
            totals[spec.track] += len(data)
            files += 1
            record = {"path": spec.path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                      "stage": common.stage_of(total, scale), "status": "eligible", "track": spec.track}
            if spec.duplicate_of:
                record["duplicate_of"] = spec.duplicate_of
            if labels:
                record["labels"] = labels
            manifest.write(line_of(record))
            if role:
                group.record(role, spec, data, total)
            if group is not None and not group.queue:
                for needle in group.needles():
                    needles.write(line_of(needle))
                    needle_count += 1
                group = None
            index += 1
    # A target that is no stage can end inside a group: that group has no needle.
    written = total + control_bytes + (out / "manifest.jsonl").stat().st_size + (out / "needles.jsonl").stat().st_size
    return {"files": files, "eligible_bytes": total, "natural_bytes": totals["natural"],
            "rare_bytes": totals["rare"], "needles": needle_count, "control_files": 6,
            "control_bytes": control_bytes, "bytes_written": written}


def make_stage(root: Path, target: int, name: str, seed: int = SEED, scale: int = 1,
               rare_share: float = RARE_SHARE, commit: str = "", vocabulary: int = 0,
               two_facts: bool = False) -> dict:
    """Write the corpus `<root>/<name>` if rule L4 lets it, and record it in the ledger."""
    common.require_marker(root)
    need = int(target * 1.15) + 12 * common.MB
    common.check_start(root, need, need)
    started = time.monotonic()
    report = generate(root / name, target, seed, scale, commit, vocabulary, rare_share, two_facts)
    report["seconds"] = round(time.monotonic() - started, 1)
    common.ledger_add(root, f"corpus {name}", report["bytes_written"])
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Write the ladder's corpus.")
    parser.add_argument("--root", help="the scratch root (or LADDER_ROOT)")
    parser.add_argument("--init-root", action="store_true", help="mark a new or empty folder as the root")
    parser.add_argument("--stage", choices=[name for name, _ in common.STAGES], help="the target size")
    parser.add_argument("--target-bytes", type=int, help="another target, in bytes")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--scale", type=int, default=1, help="divide all sizes (tests only)")
    parser.add_argument("--rare-share", type=float, default=RARE_SHARE, help="share of bytes of rare words")
    parser.add_argument("--two-facts", action="store_true", help="also plant the kinds of two different facts")
    parser.add_argument("--name", help="folder under the root (default <stage>-seed<seed>)")
    args = parser.parse_args(argv)
    try:
        if bool(args.stage) == bool(args.target_bytes):
            raise common.Refused("give one of --stage and --target-bytes")
        root = common.resolve_root(args.root)
        if args.init_root:
            common.init_root(root)
        common.require_marker(root)
        target = common.stage_bytes(args.stage, args.scale) if args.stage else args.target_bytes
        check_rare_share(args.rare_share)
        name = args.name or default_name(args.stage or target, args.seed, args.rare_share, args.two_facts)
        if Path(name).name != name:
            raise common.Refused("--name is one folder name")
        report = make_stage(root, target, name, args.seed, args.scale, args.rare_share, two_facts=args.two_facts)
    except common.Refused as refusal:
        print(f"gen_corpus: {refusal}", file=sys.stderr)
        return 2
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
