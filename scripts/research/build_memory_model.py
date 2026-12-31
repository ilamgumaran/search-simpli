#!/usr/bin/env python3
"""What a build, an update and a fold hold in memory at most: today's, and options that work in pieces.

A model for the design page docs/vision/design/build-and-fold-in-pieces.md (S8-T72).
The sizes of the indexes are measured. The bytes a structure takes are read from
the code. A peak is the largest of a few moments, and a moment is the sum of what
is held then. Today's figures are held against measured peaks. Everything about
an option is arithmetic on a writer that does not exist, and every figure at 10 GB
is a forecast: the 1 GB stage ten times over.

Memory is the footprint: what a process has written to and not given back. Pages of a
file that is mapped to be read are not in it. Bytes are decimal; MiB are binary.

Today's build (a folder, no generation before):    today_build()
Today's update (a batch from a host):              today_update()
Today's machinery used for a fold of two parts:    today_fold()

The options:

- early:   today's one pass, but each thing is let go at its last reader, no passage's text is
           copied where its lines end in one line feed (see `dear_build`), and the lists go out as
           they are made. A build keeps the three parts of the lexical section in memory until they
           are copied, so it writes what today's writes.
- runs:    the text in runs of RUN_TEXT bytes. A run leaves its sorted lists and its records in
           scratch, and all runs are joined on disk. Tables with an entry for each file stay in memory.
- pieces:  as runs, and the tables of files go through the runs too. What is left for each file is
           its path; in an update or a fold, one number for each passage.

What is left out: what settling a request first holds (a hash and a path for each changed file),
time (but for what is written), the allocator's own waste, pages the system
keeps of files, and what a host holds of its own beside the request.
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass, replace

MIB = 2 ** 20

# --- Measured sizes --------------------------------------------------------------------


@dataclass(frozen=True)
class Stage:
    name: str
    text: int                   # bytes of text indexed
    files: int
    passages: int
    window_text: int            # bytes of the passages cut by lines (every file but Markdown)
    markdown_text: int          # bytes of the passages cut by headings
    tokens: int
    terms: int                  # different words
    term_text: int              # their bytes
    postings: int
    lengths: int                # the five parts of the lexical section
    dictionary: int
    coded: int
    positions: int
    offsets: int
    documents: int              # the documents section
    small: int                  # source, profile, both name sections, state
    forecast: bool = False

    @property
    def lexical(self):
        return 88 + self.lengths + self.dictionary + self.coded + self.positions + self.offsets

    @property
    def total(self):
        return self.documents + self.lexical + self.small


# Read from the files the ladder's folder build left (28 December 2026): file sizes, the header of
# the lexical section, and the records of the documents section counted one by one.
HUNDRED_MB = Stage("100 MB", 100_000_000, 7_288, 101_314, 65_690_275, 45_700_786, 18_651_964, 816_792, 6_694_302,
                   13_008_758, 171_664, 6_427_545, 20_166_962, 23_597_400, 18_826_375, 115_368_639,
                   2_147_666 + 954_591 + 564_592 + 122_472 + 262_545)
FOLDER_DEFAULT = Stage("537 MB", 536_900_000, 40_376, 580_045, 294_924_042, 302_961_647, 97_502_259, 661_768, 5_340_553,
                       74_505_275, 957_084, 4_663_433, 110_926_055, 123_836_012, 98_476_488, 622_299_670,
                       11_555_992 + 5_616_865 + 3_137_539 + 631_280 + 1_453_713)
ONE_GB = Stage("1 GB", 1_000_000_000, 73_773, 1_036_061, 637_784_982, 481_529_339, 183_716_652, 6_288_189, 52_328_129,
               132_195_047, 1_744_903, 45_856_465, 204_946_808, 231_890_145, 185_490_350, 1_160_506_037,
               21_696_694 + 9_600_970 + 5_723_505 + 1_112_646 + 2_656_005)


def scaled(stage, times, name, forecast=False):
    """A stage `times` as large in every count, its different words too (the dear case)."""
    numbers = {f: round(getattr(stage, f) * times) for f in stage.__dataclass_fields__
               if f not in ("name", "forecast")}
    return Stage(name=name, forecast=forecast, **numbers)


TEN_GB = scaled(ONE_GB, 10, "10 GB", forecast=True)

# --- Bytes of today's structures, from the code -----------------------------------------

DOCUMENT = 120              # hybrid.Document, a passage's record in memory
HEX_ID = 20                 # its id, as text
SOURCE = 24                 # DocSource: where a passage of an update gets its words
TOKEN = 24                  # analysis.PositionedToken: a word of a batch's text, in an update
WORD_ID = 4                 # the same word in a fresh build
PAIR = 8                    # (passage, place) of one word, sorted
NAME = 16                   # a different word's pointer and length
RANKS = 8                   # `order` and `bucket_start`, held through the layout
TERM = 40                   # postings.TermEntry
POSTING = 8                 # postings.Posting
NUMBER = 4                  # one number a passage: a length, a new place
# A file in a fresh build. 980 bytes measured: what the process held after all texts were read,
# less the texts, at 100 MB. 336: its entries in four lists of exact size (code).
FILE_READ = 980
FILE_LISTS = 336
# A file of the generation before, in an update: the work table, its paths and digest, its places in the
# lists, the source table and the profile. Read from the code it is about 1,060; measured at a change of one
# file at 1 GB, once the passages are counted off, it is about 1,450 (at 100 MB 1,260). The measured one is used.
FILE_CARRIED = 1_450
WALK = 16                   # a passage before, during the merge: where its places and its offsets stand
# The small sections (source, profile, state, names) are made in lists that grow in the arena, which keeps
# what they outgrew: 2.5 times their size at a change of one file at 1 GB (measured; 0.9 at 100 MB).
SMALL_MADE = 2.5
# The list of passages of a fresh build starts at 64 and grows by half in an arena, which keeps
# every list it outgrew.
FIRST_LIST = 64

# --- Assumptions, each by name -----------------------------------------------------------

LINE = 65                   # mean bytes of a line of text, counted over the 100 MB stage's files
LINE_ENTRY = 24             # chunker.Line: an update keeps its lists of lines
# The ladder's host is a small program that makes one request and hands it over. 2.4 times the request:
# way a's peak at 100 MB less way b's (951.8 and 601.3 MiB). Another host holds something else.
HOST_FIXED = 8 * MIB
HOST_REQUEST = 2.4
BASE64 = 1.45               # a request's bytes for each byte of text (measured, batch 1: 190.1 MB for 131.2)
RUN_TEXT = 64 * MIB         # text of one run
# A run has fewer files to share a word, so more different words for each byte: twice the rate at 100 MB.
RUN_WORDS = 2.0
# Writers' buffers, the heads of the runs, the longest single record. A share of it is one run's window:
# the more runs, the smaller the window. It does not grow with their number.
JOIN_FIXED = 32 * MIB
PROCESS = 2 * MIB           # an engine before it reads anything (measured)
PATH = 70                   # a file's path in a sorted list, with its pointer
# Making both name sections whole, measured at 100 MB: 10.6 MiB over 7,288 files.
NAMES_FILE = 1_525
BATCH_TEXT = 131_200_000    # the ladder's batch: 10,000 files
DEAD_BITS = 1 / 8           # a fold: a bit a passage of the base, set if its file is dead


def outgrown(count, first=FIRST_LIST):
    """Entries in the lists that a list of `count` outgrew, each filled before it was left."""
    capacity = first
    kept = 0
    while capacity < count:
        kept += capacity
        capacity += capacity // 2 + 1
    return kept


def part_of(stage, text):
    """A stage's counts for `text` bytes of it, its words by simple share."""
    return scaled(stage, text / stage.text, "part of " + stage.name, stage.forecast)


# --- Today -------------------------------------------------------------------------------

def today_build(s: Stage) -> dict:
    """Bytes held at the moments of a fresh build from a folder. The largest is its peak."""
    base = (PROCESS + s.text + (FILE_READ + FILE_LISTS) * s.files + s.window_text
            + DOCUMENT * (s.passages + outgrown(s.passages)) + (HEX_ID + NUMBER) * s.passages + s.term_text)
    index = POSTING * s.postings + TERM * s.terms + s.positions + s.offsets
    return {
        "texts read": PROCESS + s.text + FILE_READ * s.files,
        "passages cut, words numbered": base + WORD_ID * s.tokens + s.offsets + NAME * s.terms,
        "words sorted": base + (WORD_ID + PAIR) * s.tokens + s.offsets + (NAME + 2 * RANKS) * s.terms,
        "lists made": base + PAIR * s.tokens + s.offsets + (NAME + RANKS) * s.terms + index + s.positions,
        "lexical section made": base + index + s.documents + s.lexical + s.lengths + s.coded + s.dictionary,
        "published": base + index + s.total + (SMALL_MADE - 1) * s.small + NAMES_FILE * s.files,
    }


def index_side(s: Stage, grows=True) -> float:
    """What an update holds for the generation before, whatever the batch: records decoded, records
    of the new generation, sources, lengths and maps, the merge's walk and the tables of files. A batch that adds more
    than 64 passages makes both lists of the new generation outgrow their first size."""
    lists = (DOCUMENT + SOURCE) * (2 if grows else 1)
    return (DOCUMENT + HEX_ID + lists + 3 * NUMBER + WALK) * s.passages + FILE_CARRIED * s.files


def after_merge(s: Stage, grows=True) -> float:
    """The index's side once the merge has let its numbers go, while the small sections are made."""
    return index_side(s, grows) - (2 * NUMBER + WALK) * s.passages + SMALL_MADE * s.small


def batch_kept(b: Stage) -> float:
    """What stays of a batch to the end of an update: its text, the cutter's lists and copies, its passages and files."""
    return (b.text + LINE_ENTRY * b.text / LINE + 2 * b.window_text + b.markdown_text
            + (DOCUMENT + HEX_ID + SOURCE) * b.passages + (FILE_READ + FILE_LISTS) * b.files)


def batch_side(b: Stage) -> dict:
    """What an update holds for its batch, at two moments. The token lists stay through the merge."""
    text = batch_kept(b) + b.term_text
    lists = (TOKEN + PAIR) * b.tokens + 2 * b.offsets + (NAME + RANKS + TERM) * b.terms + POSTING * b.postings + 2 * b.positions
    sort = (TOKEN + WORD_ID + PAIR) * b.tokens + b.offsets + (NAME + 2 * RANKS) * b.terms
    return {"words sorted": text + sort, "lists made": text + lists}


def host_side(text) -> float:
    return HOST_FIXED + HOST_REQUEST * BASE64 * text if text else 0


def today_update(s: Stage, b: Stage, host=True) -> float:
    """The peak of an update of index `s` by a batch `b`, in the host's process or alone."""
    grows = b.passages > 64
    merge = index_side(s, grows) + max(batch_side(b).values())
    end = after_merge(s, grows) + batch_kept(b) + (NAMES_FILE * (s.files + b.files) if grows else 0)
    return PROCESS + max(merge, end) + (host_side(b.text) if host else 0)


def today_fold(s: Stage) -> float:
    """Two parts written as one by today's update: the small part goes in as a batch, with no host."""
    return today_update(s, small_part(s), host=False)


def small_part(s: Stage) -> Stage:
    """The small part when a fold is due, one text changed at a time (the design of incremental updates)."""
    files = round(math.sqrt(2 * s.files))
    return replace(part_of(s, s.text * files / s.files), files=files)


# --- One run, and the options ------------------------------------------------------------

def one_run(s: Stage, text=None) -> float:
    """What a run holds: its text, its records once, its words numbered and sorted. Its lists go to
    scratch as they are made, so the sort is the largest moment."""
    r = part_of(s, RUN_TEXT if text is None else min(text, RUN_TEXT))
    words = min(HUNDRED_MB.terms / HUNDRED_MB.text * RUN_WORDS * r.text, r.tokens)
    word_text = words * HUNDRED_MB.term_text / HUNDRED_MB.terms
    return (r.text + (FILE_READ + FILE_LISTS) * r.files + (DOCUMENT + HEX_ID + NUMBER) * r.passages
            + (WORD_ID + PAIR) * r.tokens + r.offsets + (NAME + 2 * RANKS) * words + word_text)


def early_build(s: Stage) -> dict:
    base = (PROCESS + s.text + (FILE_READ + FILE_LISTS) * s.files + (DOCUMENT + HEX_ID + NUMBER) * s.passages + s.term_text)
    return {
        "words sorted": base + (WORD_ID + PAIR) * s.tokens + s.offsets + (NAME + 2 * RANKS) * s.terms,
        "lists written": base + PAIR * s.tokens + s.offsets + (NAME + RANKS) * s.terms + merge_parts(s) + JOIN_FIXED,
    }


def runs_build(s: Stage) -> dict:
    tables = PROCESS + (FILE_READ + FILE_LISTS) * s.files
    return {
        "a run": tables + NUMBER * s.passages + one_run(s, s.text),
        "the join": tables + NUMBER * s.passages + JOIN_FIXED,
        "names and small sections": tables + SMALL_MADE * s.small + NAMES_FILE * s.files,
    }


def pieces_build(s: Stage) -> dict:
    tables = PROCESS + PATH * s.files
    return {"a run": tables + one_run(s, s.text), "the join": tables + JOIN_FIXED}


def early_update(s: Stage, b: Stage) -> float:
    """Today's tables of the index; the batch's words numbered at once and its working memory let go."""
    kept = b.text + (FILE_READ + FILE_LISTS) * b.files + (DOCUMENT + HEX_ID + SOURCE) * b.passages
    words = b.term_text + (WORD_ID + PAIR) * b.tokens + b.offsets + (NAME + 2 * RANKS) * b.terms
    end = after_merge(s, grows=False) + NAMES_FILE * (s.files + b.files)
    return PROCESS + kept + max(index_side(s, grows=False) + words, end)


def runs_update(s: Stage, b: Stage) -> float:
    """The batch in runs, the index read in step; tables of files stay."""
    tables = PROCESS + FILE_CARRIED * s.files + (FILE_READ + FILE_LISTS) * b.files + 2 * NUMBER * (s.passages + b.passages)
    return tables + max(one_run(b, b.text), JOIN_FIXED, SMALL_MADE * s.small + NAMES_FILE * (s.files + b.files))


def pieces_update(s: Stage, b: Stage) -> float:
    return PROCESS + PATH * b.files + NUMBER * (s.passages + b.passages) + max(one_run(b, b.text), JOIN_FIXED)


def runs_fold(s: Stage) -> float:
    p = small_part(s)
    files, passages = s.files + p.files, s.passages + p.passages
    return PROCESS + FILE_CARRIED * files + 2 * NUMBER * passages + max(JOIN_FIXED, SMALL_MADE * s.small + NAMES_FILE * files)


def pieces_fold(s: Stage) -> float:
    return PROCESS + NUMBER * (s.passages + small_part(s).passages) + DEAD_BITS * s.passages + JOIN_FIXED


def early_fold(s: Stage) -> float:
    return early_update(s, small_part(s))


def dear_build(option: str, s: Stage) -> float:
    """A build of text whose lines do not end in one line feed (CRLF, for one). The cutter joins the lines
    again with a line feed, so no passage is a piece of its file, and the same bytes need a copy of each."""
    if option == "today":                       # it copies the passages cut by lines already
        return build_peak(option, s) + s.markdown_text
    copies = s.window_text + s.markdown_text
    if option == "early":
        return build_peak(option, s) + copies
    return max(build_peak(option, s), BUILD[option](s)["a run"] + copies * min(1, RUN_TEXT / s.text))


def dear_update(option: str, s: Stage) -> float:
    """The same for the batch of an update. Today's copies every passage whatever its lines end in."""
    b = batch_of(s)
    copies = b.window_text + b.markdown_text
    if option == "today":
        return update_peak(option, s)
    if option == "early":
        kept = after_merge(s, grows=False) + NAMES_FILE * (s.files + b.files)
        return max(early_update(s, b), PROCESS + b.text + kept) + copies
    in_run = copies * min(1, RUN_TEXT / b.text)
    other = one_run(b, b.text) + in_run
    if option == "runs":
        tables = PROCESS + FILE_CARRIED * s.files + (FILE_READ + FILE_LISTS) * b.files + 2 * NUMBER * (s.passages + b.passages)
        return max(update_peak(option, s), tables + other)
    return max(update_peak(option, s), PROCESS + PATH * b.files + NUMBER * (s.passages + b.passages) + other)


# --- What is written ---------------------------------------------------------------------

def merge_parts(s: Stage) -> int:
    """Dictionary, lists and places go to files of their own first, since the head and the order of the
    section want their lengths: today's merge does so, and the options too."""
    return s.dictionary + s.coded + s.positions


def written(option: str, s: Stage, b: Stage = None) -> float:
    """Bytes of a build, or of an update of `s` by a batch `b` or a fold (b: the small part)."""
    in_runs = option in ("runs", "pieces")
    if b is None:
        return s.total + (merge_parts(s) + runs_written(s) if in_runs else 0)
    whole = s.total + merge_parts(s) + b.total + merge_parts(b)
    return whole + (runs_written(b) if in_runs else 0)


def runs_written(s: Stage) -> float:
    """The runs themselves: the sections once more, but each run has a dictionary of its own."""
    return s.total - s.dictionary + HUNDRED_MB.dictionary / HUNDRED_MB.text * RUN_WORDS * s.text


BOUND = 512 * MIB
OPTIONS = ("today", "early", "runs", "pieces")
BUILD = {"today": today_build, "early": early_build, "runs": runs_build, "pieces": pieces_build}
UPDATE = {"today": lambda s, b: today_update(s, b, host=False), "early": early_update, "runs": runs_update,
          "pieces": pieces_update}
FOLD = {"today": today_fold, "early": early_fold, "runs": runs_fold, "pieces": pieces_fold}
STAGES = (HUNDRED_MB, ONE_GB, TEN_GB)


def peak(moments) -> float:
    return max(moments.values()) if isinstance(moments, dict) else moments


def build_peak(option, s):
    return peak(BUILD[option](s))


def batch_of(s: Stage) -> Stage:
    return part_of(ONE_GB, min(BATCH_TEXT, s.text))


def update_peak(option, s):
    return UPDATE[option](s, batch_of(s))


def fold_peak(option, s):
    return FOLD[option](s)


def reach(figure, option, bound=BOUND) -> float:
    """Text, in bytes, up to which an option stays within the bound: the 1 GB stage scaled. A forecast."""
    low, high = 0.0, 1_000.0
    for _ in range(60):
        middle = (low + high) / 2
        if figure(option, scaled(ONE_GB, middle, "")) <= bound:
            low = middle
        else:
            high = middle
    return low * ONE_GB.text


# --- What was measured --------------------------------------------------------------------

BUILDS_MEASURED = ((HUNDRED_MB, 601.3), (FOLDER_DEFAULT, 3_017.5), (ONE_GB, 5_788.6))
# Way a at 1 GB (the stage's report): new text in MB, files, passages after it, highest footprint in MiB.
BATCHES_MEASURED = ((131.2, 9_995, 133_545, 1_285.5), (130.6, 10_000, 268_897, 2_056.9), (137.0, 10_000, 409_668, 2_285.3),
                    (133.2, 10_000, 547_244, 2_198.8), (142.3, 10_000, 695_538, 2_372.3), (132.3, 10_000, 834_952, 2_337.9),
                    (146.1, 10_000, 985_889, 2_646.0), (47.3, 3_778, 1_036_061, 1_336.3))


def batches():
    """Each batch of way a: (number, MB in the index before, model MiB, measured MiB)."""
    out, text, files, passages = [], 0.0, 0, 0
    for number, (mb, count, after, measured) in enumerate(BATCHES_MEASURED, 1):
        b = replace(part_of(ONE_GB, mb * 1e6), files=count, passages=after - passages)
        if passages:
            s = replace(part_of(ONE_GB, text * 1e6), files=files, passages=passages)
            model = today_update(s, b)
        else:
            model = peak(today_build(b)) + host_side(b.text)
        out.append((number, text, model / MIB, measured))
        text, files, passages = text + mb, files + count, after
    return out


# This task's own runs (31 December 2026): the folder build of the 1 GB stage again, the footprint read
# every millisecond and laid against the engine's own stage times. MiB at the end of each moment.
MOMENTS_MEASURED = {"texts read": 1_020.0, "passages cut, words numbered": 3_154.3, "words sorted": 4_623.4,
                    "lists made": 5_737.2, "lexical section made": 5_788.6, "published": 5_729.7}

# And a true change of one file, some 5 kB of text in the request, the host's process with it. MiB.
CHANGES_MEASURED = ((HUNDRED_MB, 55.2), (ONE_GB, 500.0))
ONE_FILE = 5_000
# The two batches of this task at 100 MB, with their host: 100 MB into nothing, then 131 MB into that index.
# The host is this task's own small program. 2.4 is the ladder's.
HOST_BATCHES_MEASURED = (812.8, 1_947.6)
SECOND_BATCH = replace(part_of(ONE_GB, BATCH_TEXT), files=9_995, passages=133_545)
# The tester's runs (31 December 2026), made after the model was finished: a build of the 100 MB text twice under
# two names, and the second 100 MB as an update from a folder, with no host and no request. No new words in it.
TESTER_MEASURED = (1_134.3, 1_239.0)
TWICE = replace(scaled(HUNDRED_MB, 2, "200 MB, the same text twice"), terms=HUNDRED_MB.terms,
                term_text=HUNDRED_MB.term_text, dictionary=HUNDRED_MB.dictionary)


def host_batches():
    return (peak(today_build(HUNDRED_MB)) + host_side(HUNDRED_MB.text), today_update(HUNDRED_MB, SECOND_BATCH))


def testers():
    return (peak(today_build(TWICE)), today_update(HUNDRED_MB, HUNDRED_MB, host=False))


def one_change(s: Stage) -> float:
    return today_update(s, part_of(s, ONE_FILE))


def slope(s: Stage, grows=True) -> float:
    """MiB an update holds for each MB of text already in the index."""
    return (index_side(s) if grows else after_merge(s, grows=False)) / MIB / (s.text / 1e6)


# --- Printing ------------------------------------------------------------------------------

def mib(value) -> str:
    return f"{value / MIB:,.0f}"


def table(title, figure):
    print(f"\n## {title}, MiB at most\n\n| Option | " + " | ".join(s.name + (" (forecast)" if s.forecast else "") for s in STAGES)
          + " | Within 512 MiB up to (forecast) |\n| --- | " + "---: | " * (len(STAGES) + 1))
    for option in OPTIONS:
        limit = reach(figure, option)
        print(f"| {option} | " + " | ".join(mib(figure(option, s)) for s in STAGES)
              + f" | {limit / 1e9:,.2f} GB |")


def main():
    global RUN_WORDS, RUN_TEXT, JOIN_FIXED, PATH
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    print("## Held against what was measured\n\n| Build | Model, MiB | Measured | Model / measured |\n| --- | ---: | ---: | ---: |")
    for s, measured in BUILDS_MEASURED:
        value = peak(today_build(s)) / MIB
        print(f"| {s.name} | {value:,.0f} | {measured:,.1f} | {value / measured:.2f} |")
    print("\n| Batch | In the index before, MB | Model, MiB | Measured | Model / measured |\n| ---: | ---: | ---: | ---: | ---: |")
    for number, text, value, measured in batches():
        print(f"| {number} | {text:,.0f} | {value:,.0f} | {measured:,.1f} | {value / measured:.2f} |")
    print("\n| One file changed in | Model, MiB | Measured | Model / measured |\n| --- | ---: | ---: | ---: |")
    for s, measured in CHANGES_MEASURED:
        print(f"| {s.name} | {one_change(s) / MIB:,.0f} | {measured:,.1f} | {one_change(s) / MIB / measured:.2f} |")
    print("\n| Others | Model, MiB | Measured | Model / measured |\n| --- | ---: | ---: | ---: |")
    others = ("100 MB into nothing, with a host", "131 MB into that, with a host", "the tester: 200 MB, a build",
              "the tester: 100 MB into 100 MB, no host")
    for name, value, measured in zip(others, host_batches() + testers(), HOST_BATCHES_MEASURED + TESTER_MEASURED):
        print(f"| {name} | {value / MIB:,.0f} | {measured:,.1f} | {value / MIB / measured:.2f} |")
    print(f"\nMiB for each MB already in the index: {slope(ONE_GB):.2f} for a batch that adds, "
          f"{slope(ONE_GB, False):.2f} for a small change")
    print("\n## Today's build, moment by moment, MiB\n\n| Moment | " + " | ".join(s.name for s in STAGES)
          + " | 1 GB, measured |\n| --- | " + "---: | " * (len(STAGES) + 1))
    for moment, measured in MOMENTS_MEASURED.items():
        print(f"| {moment} | " + " | ".join(mib(today_build(s)[moment]) for s in STAGES) + f" | {measured:,.0f} |")
    table("A build", build_peak)
    table(f"An update by a batch of {BATCH_TEXT / 1e6:.0f} MB, without the host (100 MB: a batch as large as the index)", update_peak)
    table("A fold of a base and a small part", fold_peak)
    print(f"\nOne run of {RUN_TEXT // MIB} MiB of text holds {mib(one_run(ONE_GB))} MiB; runs at 1 GB "
          f"{math.ceil(ONE_GB.text / RUN_TEXT)}, at 10 GB {math.ceil(TEN_GB.text / RUN_TEXT)}")
    print("\n## Written, MB, with scratch\n\n| Option | " + " | ".join(f"build, {s.name} | fold, {s.name}" for s in STAGES)
          + " |\n| --- | " + "---: | " * (2 * len(STAGES)))
    for option in OPTIONS:
        print(f"| {option} | " + " | ".join(f"{written(option, s) / 1e6:,.0f} | {written('today', s, small_part(s)) / 1e6:,.0f}" for s in STAGES) + " |")
    print("\n## Where lines do not end in one line feed, MiB at most\n\n| Option | " + " | ".join(
        f"build, {s.name} | update, {s.name}" for s in STAGES) + " |\n| --- | " + "---: | " * (2 * len(STAGES)))
    for option in OPTIONS:
        print(f"| {option} | " + " | ".join(f"{mib(dear_build(option, s))} | {mib(dear_update(option, s))}" for s in STAGES) + " |")
    print("\n## An update by that batch, MB written, with scratch\n")
    for option in OPTIONS:
        print(f"{option}: " + ", ".join(f"{s.name} {written(option, s, batch_of(s)) / 1e6:,.0f}" for s in STAGES))
    print("\n## How the figures move\n")
    kept = RUN_WORDS, RUN_TEXT, JOIN_FIXED, PATH
    for words in (1.0, 2.0, 4.0):
        RUN_WORDS = words
        print(f"different words of a run at {words:g} times the rate of 100 MB: pieces, build at 10 GB {mib(build_peak('pieces', TEN_GB))}")
    RUN_WORDS = kept[0]
    for size in (16, 32, 64, 128):
        RUN_TEXT = size * MIB
        print(f"runs of {size} MiB: pieces, build at 1 GB {mib(build_peak('pieces', ONE_GB))}, at 10 GB {mib(build_peak('pieces', TEN_GB))}, "
              f"{math.ceil(TEN_GB.text / RUN_TEXT)} runs to join at 10 GB")
    RUN_TEXT = kept[1]
    for fixed in (32, 128):
        JOIN_FIXED = fixed * MIB
        print(f"a join that holds {fixed} MiB: pieces, fold at 1 GB {mib(fold_peak('pieces', ONE_GB))}, at 10 GB {mib(fold_peak('pieces', TEN_GB))}")
    JOIN_FIXED = kept[2]
    PATH = 280
    print(f"four times the bytes for a path: pieces, build at 10 GB {mib(build_peak('pieces', TEN_GB))}")
    PATH = kept[3]


if __name__ == "__main__":
    main()
