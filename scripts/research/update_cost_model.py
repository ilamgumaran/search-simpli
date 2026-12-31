#!/usr/bin/env python3
"""What one update of an index writes and reads, for candidate shapes, on measured section sizes.

A model for the design page docs/vision/design/incremental-updates.md (S8-T56).
Its sizes are measured; everything it says about a shape that does not exist is
arithmetic. No figure it prints is a measurement of an engine.

The shapes:

- today:  every section is written again at every update.
- two:    one base that stays, and one small part that is written whole at each
          update. After fold_updates() updates the two are written as a new base.
- three:  a base, a middle part and a small part. The small part is folded into
          the middle one, and that one, more seldom, into the base.
- eight:  each update writes a segment of its own. Merged as drawn: by the rules
          of docs/vision/design/small-writes.md: four of like size, more than
          eight, or one with over a fifth of its files replaced. By levels: the
          rule of the three parts, for two to eight parts.

A part is a small index with all seven sections of its own. A file that is
replaced or removed in an older part is named in that part's list of marks.

What is counted: bytes handed to the system for new files (with the scratch
that today's merge writes, in a small part too), and bytes read of files the index already has, each
byte once. What is left out: time, memory, the file system's own pages and
journal, the unevenness of files (every file has the mean size), files changed
twice between two folds (each change is another file, which is the dear case),
and old generations kept on the disk with their saved manifests.
"""

from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass, field

# --- Measured sizes, bytes -------------------------------------------------------------

SECTIONS = ("documents", "lexical", "source", "profile", "filenames", "filename_lexical", "state")


@dataclass(frozen=True)
class Stage:
    name: str
    files: int                      # files read, a blank one among them
    text: int                       # bytes of text in those files
    sections: dict = field(hash=False)
    manifest: int = 0
    pointer: int = 0
    waiting_in_manifest: int = 0    # names of files that wait or were left out, in MANIFEST
    waiting_in_state: int = 0       # the same names in the state section

    @property
    def searchable(self):
        """The seven sections, without any name that waits."""
        return sum(self.sections[name] for name in SECTIONS)

    @property
    def total(self):
        return self.searchable + self.manifest + self.pointer + self.waiting_in_manifest + self.waiting_in_state


# The ladder's 1 GB stage, way a, newest generation (28 December 2026). File sizes.
ONE_GB = Stage("1 GB stage", 73_773, 1_000_000_000,
               {"documents": 1_160_510_580, "lexical": 669_928_759, "source": 21_696_694, "profile": 9_158_339,
                "filenames": 6_241_048, "filename_lexical": 1_112_646, "state": 2_656_281}, 992, 94)

# The ladder's 100 MB stage. File sizes.
HUNDRED_MB = Stage("100 MB stage", 7_288, 100_000_000,
                   {"documents": 115_369_744, "lexical": 69_190_034, "source": 2_147_666, "profile": 910_870,
                    "filenames": 615_941, "filename_lexical": 122_472, "state": 262_633}, 991, 94)

# The phone's shape of docs/tasks/S6-T58.md: 1,700 read files and 80,000 names that wait.
# Its table with no name waiting, and what 80,000 names add. Not measured again since.
# The bytes of text are not on its page: the documents section stands in for them.
PHONE = Stage("phone shape", 1_700, 3_438_166,
              {"documents": 3_438_166, "lexical": 1_255_312, "source": 69_748, "profile": 261_210,
               "filenames": 90_136, "filename_lexical": 13_816, "state": 61_359}, 777, 96,
              9_296_273 - 777, 10_006_443 - 61_359)

STAGES = (HUNDRED_MB, ONE_GB, PHONE)

# Measured figures the model is held against, or takes one ratio from.
WRITTEN_BATCH_8 = 2_355_900_000     # way a, batch 8: "written by system", the stage's report
WRITTEN_BATCH_7 = 2_245_400_000     # way a, batch 7
GENERATION_7 = 1_783_400_000        # way a, batch 7: the generation it left
LEXICAL_7 = 638_661_744             # the lexical file of generation 7. File size
STATE_RECORD = 36                   # bytes a read file, docs/state-section-format-v3.md

# --- Assumptions, each by name ---------------------------------------------------------

# Today's merge writes the word lists as parts first: what batch 8 wrote beyond its
# generation, as a share of its lexical file. Batch 7 is then a check, not an input.
SCRATCH_OF_LEXICAL = (WRITTEN_BATCH_8 - ONE_GB.total) / ONE_GB.sections["lexical"]
# A small part's words are shared by fewer files, so a file's word lists cost more there.
# From 1 GB to 100 MB they grow by 5 % a file (file sizes). 1.5 is a guess for a tiny part.
PART_LEXICAL = 1.5
# Today's update makes that scratch whenever there is a generation before, at any size, and a
# first build makes none (way a, batch 1: 247.3 MB written for 247.0). So a small part that is
# written again pays the same share of its word lists; one that begins, or a new segment, does not.
# 0 is a writer that builds a small part in memory, which is not today's update.
PART_SCRATCH = 1.0
# Headers and tables of a part's seven files.
PART_FIXED = 1_024
# MANIFEST names each file of a part: 64 bytes in the table of docs/vision/design/store.md.
MANIFEST_ENTRY = 64
FILES_OF_A_PART = 8                 # seven sections and one list of marks
# A list of marks: a header, and for each file two places of at most three bytes
# (in the table of files, for readers; in the state, for the writer).
MARK_HEADER = 48
MARK_A_FILE = 6
# The rules of small-writes.md for many segments.
MOST_SEGMENTS = 8
WORN = .2
RUN_TURNS = 2                       # how often each file changes, on average, in the stream of merges
SEED = 1

KINDS = {
    # kind: (files whose passages are written, files marked in an older part)
    "one file added, sorts last": (1, 0),
    "one file added, sorts first": (1, 0),
    "one file's text changed": (1, 1),
    "one file removed": (0, 1),
    "one file renamed": (1, 1),
    "100 files changed at once": (100, 100),
}
LABEL = "one label changed on a whole root"
TEXT_FROM_HOST = {"one file added, sorts last", "one file added, sorts first", "one file's text changed",
                  "100 files changed at once"}


@dataclass(frozen=True)
class Cost:
    own: float          # written by the update itself, the mean between two folds
    folds: float        # the writing of all folds, spread over the updates that caused them
    read: float         # read by the update itself, the mean between two folds
    parts: float        # parts a question joins
    fold: float         # written by one fold of everything, alone
    fold_read: float    # read by that fold
    updates: float      # updates between two such folds

    @property
    def written(self):
        return self.own + self.folds


def places(kind):
    """Files an update of this kind touches."""
    new, marked = KINDS[kind]
    return max(new, marked)


def file_in_base(stage):
    return stage.searchable / stage.files


def file_in_part(stage):
    """One file's bytes over the seven sections of a small part."""
    return (stage.searchable + (PART_LEXICAL - 1) * stage.sections["lexical"]) / stage.files


def part(stage, files):
    return PART_FIXED + files * file_in_part(stage) if files else 0


def part_scratch(stage, files, before):
    """The merge's scratch for a small part of `files` files, `before` of them in it already."""
    if before <= 0:
        return 0
    return PART_SCRATCH * SCRATCH_OF_LEXICAL * files * PART_LEXICAL * stage.sections["lexical"] / stage.files


def mean_scratch(stage, step, n):
    """The same, the mean over the n updates that fill a part, `step` files each. The first has none before it."""
    return sum(part_scratch(stage, step * i, step * (i - 1)) for i in range(1, n + 1)) / n


def marks(files):
    return MARK_HEADER + files * MARK_A_FILE if files else 0


def manifest(stage, parts, list_moved=True):
    """MANIFEST and the pointer. With list_moved the names that wait are no longer in it."""
    named = stage.manifest + (parts - 1) * FILES_OF_A_PART * MANIFEST_ENTRY + stage.pointer
    return named + (0 if list_moved else stage.waiting_in_manifest)


def whole(stage, files_more=0):
    """A base written anew: the seven sections, the names that wait, and the merge's scratch."""
    lexical = stage.sections["lexical"]
    grown = 1 + files_more / stage.files
    return (stage.searchable + SCRATCH_OF_LEXICAL * lexical) * grown + stage.waiting_in_state


def text_read(stage, kind):
    return places(kind) * stage.text / stage.files if kind in TEXT_FROM_HOST else 0


def looked_up(stage):
    """What finding a file by its path reads of the base: its state and its table of sources, whole."""
    return stage.sections["state"] + stage.sections["source"] + stage.waiting_in_state


def today(stage, kind):
    """Shape (a). The whole index, whatever changed."""
    new, marked = KINDS.get(kind, (0, 0))
    written = whole(stage, new - marked) + manifest(stage, 1, list_moved=False)
    read = stage.total - stage.pointer - stage.sections["filenames"]
    if new != marked or kind == "one file renamed":
        read -= stage.sections["filename_lexical"]      # read only when it is copied: same paths, same labels
    read += text_read(stage, kind) if kind in KINDS else 0
    return Cost(written, 0, read, 1, written, read, 1)


def fold_updates(stage, changed, parts=2):
    """Updates that fill one level: (2 x files / changed) to the power 1 / parts.

    With two parts this is the square-root rule of HYP-2: a fold at sqrt(2 x files x changed) files."""
    return max(1, int((2 * stage.files / changed) ** (1 / parts) + 1e-9))


def fold_spread(cost, updates):
    """A fold's bytes, spread over the updates between two folds. None is left owed."""
    return cost / updates


def mean_after(changed, updates):
    """Files in a part after an update, the mean over updates 1 to `updates` since the last fold."""
    return changed * (updates + 1) / 2


def levels(stage, kind, parts, list_moved=True):
    """A base and parts - 1 smaller parts, each written whole when it gains files.

    Every update writes the smallest part. When it has taken n updates it is folded into the next,
    and so on; after n to the power (parts - 1) updates everything goes into a new base."""
    new, marked = KINDS[kind]
    changed = places(kind)
    n = fold_updates(stage, changed, parts)
    cycle = n ** (parts - 1)
    small = mean_after(changed, n)
    older = changed * (cycle - n) / 2           # files in the parts between the smallest and the base
    head = manifest(stage, parts, list_moved)
    mark_bytes = marks(mean_after(marked, cycle)) if marked else 0
    own, smaller_folds = head + mark_bytes, 0
    if new:
        own += part(stage, small) + mean_scratch(stage, changed, n)
        for level in range(1, parts - 1):
            step = n ** level
            middle = part(stage, mean_after(changed * step, n)) + mean_scratch(stage, changed * step, n)
            smaller_folds += fold_spread(middle + head + mark_bytes, step)
    fold = whole(stage) + manifest(stage, 1, list_moved)
    read = (head - stage.pointer + (marks(max(0, mean_after(marked, cycle) - marked)) if marked else 0) + looked_up(stage)
            + text_read(stage, kind))
    if new:
        read += part(stage, max(0, small - changed))
        read += older * (stage.sections["state"] + stage.sections["source"]) / stage.files
    if kind == "one file renamed":
        read += (stage.sections["documents"] + stage.sections["profile"]) / stage.files
    fold_read = stage.searchable + stage.waiting_in_state + part(stage, cycle * changed if new else 0)
    return Cost(own, smaller_folds + fold_spread(fold, cycle), read, parts if new else 1, fold, fold_read, cycle)


def two(stage, kind, list_moved=True):
    """Shape (b). A base, and one small part written whole at each update."""
    return levels(stage, kind, 2, list_moved)


def twice_the_limit(stage, kind):
    """Shape (b) with a fold only after twice as many updates: the mean written for one update."""
    new, marked = KINDS[kind]
    changed = places(kind)
    n = 2 * fold_updates(stage, changed)
    small = part(stage, mean_after(changed, n)) + mean_scratch(stage, changed, n) if new else 0
    marked_bytes = marks(mean_after(marked, n)) if marked else 0
    return manifest(stage, 2) + small + marked_bytes + fold_spread(whole(stage) + manifest(stage, 1), n)


def three(stage, kind, list_moved=True):
    """Shape (d). A base, a middle part and a small part."""
    return levels(stage, kind, 3, list_moved)


def eight_levels(stage, kind, list_moved=True):
    """Shape (c) merged by the rule of three(): of two to eight parts, the number that writes least.

    A level that one update fills does nothing but copy, so such a number of parts is not tried."""
    tried = [p for p in range(2, MOST_SEGMENTS + 1) if fold_updates(stage, places(kind), p) > 1] or [2]
    return min((levels(stage, kind, p, list_moved) for p in tried), key=lambda c: c.written)


class Segments:
    """Which segment holds which file, under the merging rules of small-writes.md."""

    def __init__(self, files, seed=SEED):
        self.files = files
        self.random = random.Random(seed)
        self.slots = {0: files}                 # segment: files written into it
        self.live = {0: set(range(files))}      # segment: files it still answers for
        self.home = [0] * files
        self.next = 1

    def _new(self, members):
        for f in members:
            self.home[f] = self.next
        self.live[self.next], self.slots[self.next] = members, len(members)
        self.next += 1

    def _to_merge(self):
        order = sorted(self.slots, key=lambda s: self.slots[s])
        size = [self.slots[s] for s in order]
        if len(order) >= 4 and all(size[i + 1] <= 2 * size[i] for i in range(3)):
            return order[:4]
        if len(order) > MOST_SEGMENTS:
            return order[:4]
        return [s for s in order if len(self.live[s]) < (1 - WORN) * self.slots[s] and self.slots[s] > 16][:1]

    def update(self, changed):
        """One update of `changed` files picked at random: (files written, marks written, merges' files)."""
        new = {self.random.randrange(self.files) for _ in range(changed)}
        touched = {self.home[f] for f in new}
        for f in new:
            self.live[self.home[f]].discard(f)
        self._new(new)
        mark_bytes = sum(marks(self.slots[s] - len(self.live[s])) for s in touched if self.live[s])
        for s in [s for s in self.slots if not self.live[s]]:
            del self.slots[s], self.live[s]
        merges = []
        while take := self._to_merge():
            merged = set().union(*(self.live[s] for s in take))
            for s in take:
                del self.slots[s], self.live[s]
            self._new(merged)
            merges.append(len(merged))
        return len(new), mark_bytes, merges


def segment_run(files, changed, seed=SEED):
    """A stream in which every file changes RUN_TURNS times on average.

    (updates, mean marks bytes, mean segments, files merged for each update, largest merge)."""
    run, mark_bytes, counted, merged, largest = Segments(files, seed), 0, 0, 0, 0
    updates = max(1, RUN_TURNS * files // changed)
    for _ in range(updates):
        _, m, done = run.update(changed)
        mark_bytes, counted, merged, largest = mark_bytes + m, counted + len(run.slots), merged + sum(done), max([largest] + done)
    return updates, mark_bytes / updates, counted / updates, merged / updates, largest


_runs = {}


def eight_drawn(stage, kind, list_moved=True):
    """Shape (c), merged by the rules as drawn. The merges are those of a stream of changed texts, for every kind.

    "As drawn" is one reading. The page's rule for which segments to merge does not fix how many;
    four is the reading of delta_model.py."""
    new, marked = KINDS[kind]
    changed = places(kind)
    key = (stage.files, changed)
    if key not in _runs:
        _runs[key] = segment_run(*key)
    updates, mark_bytes, segments, merged, largest = _runs[key]
    head = manifest(stage, round(segments), list_moved)
    own = head + part(stage, new) + (mark_bytes if marked else 0)
    merged_file = file_in_base(stage) + SCRATCH_OF_LEXICAL * stage.sections["lexical"] / stage.files
    read = head - stage.pointer + (mark_bytes if marked else 0) + looked_up(stage) + text_read(stage, kind)
    if kind == "one file renamed":
        read += (stage.sections["documents"] + stage.sections["profile"]) / stage.files
    return Cost(own, merged * merged_file, read, segments, largest * merged_file, largest * file_in_base(stage), updates)


def label_change(stage, label_in_manifest):
    """One label on a root that holds every file. In each record: all is written. In MANIFEST: only that."""
    if not label_in_manifest:
        return today(stage, LABEL)
    head = manifest(stage, 2)
    return Cost(head, 0, head - stage.pointer, 2, 0, 0, 0)


def same_file_again(stage):
    """Shape (b) when one file changes over and over: the part never holds more than it."""
    return manifest(stage, 2) + part(stage, 1) + part_scratch(stage, 1, 1) + marks(1)


def untouched_records(stage, kind):
    """Records of files the update did not touch that change, for three ways a state record finds its file.

    (its place in the whole index, a record that stands alone, a place inside its own part). Mean over
    where a removed or renamed file stood."""
    whole_index = {"one file added, sorts last": 0, "one file added, sorts first": stage.files,
                   "one file's text changed": 0, "one file removed": (stage.files - 1) / 2,
                   "one file renamed": (stage.files - 1) / 3, "100 files changed at once": 0}[kind]
    return round(whole_index), 0, 0


SHAPES = (("today", today), ("two parts", two), ("three parts", three),
          ("eight, merged as drawn", eight_drawn), ("eight at most, by levels", eight_levels))


def show(value):
    return f"{value / 1e6:,.3f}" if value < 1e6 else f"{value / 1e6:,.1f}"


def tables(stage):
    head = "| Change | " + " | ".join(name for name, _ in SHAPES) + " |\n| --- |" + " ---: |" * len(SHAPES)
    costs = {kind: [shape(stage, kind) for _, shape in SHAPES] for kind in KINDS}
    label = [label_change(stage, False), *[label_change(stage, True)] * 4]
    print(f"\n## {stage.name}: {stage.files:,} files, {stage.total:,} bytes. MB, decimal")
    print("\nWritten for one update, the mean, with every fold spread in (of it, folds)\n\n" + head)
    for kind, row in costs.items():
        print(f"| {kind} | {show(row[0].written)} | " + " | ".join(f"{show(c.written)} ({show(c.folds)})" for c in row[1:]) + " |")
    print(f"| {LABEL} | " + " | ".join(show(c.written) for c in label) + " |")
    print("\nRead for one update, the mean, without the folds\n\n" + head)
    for kind, row in costs.items():
        print(f"| {kind} | " + " | ".join(show(c.read) for c in row) + " |")
    print(f"| {LABEL} | " + " | ".join(show(c.read) for c in label) + " |")
    print("\nThe largest fold alone, and what a question joins\n")
    print("| Shape | Change | Parts at most (as drawn: mean) | Updates between two folds of everything | Written by one | Read by one |")
    print("| --- | --- | ---: | ---: | ---: | ---: |")
    for kind in ("one file's text changed", "100 files changed at once"):
        for (name, shape), c in zip(SHAPES, costs[kind]):
            between = "—" if shape is eight_drawn else f"{c.updates:,}"
            print(f"| {name} | {kind} | {c.parts:.0f} | {between} | {show(c.fold)} | {show(c.fold_read)} |")


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    for stage in STAGES:
        tables(stage)
    print("\n## Held against what was measured\n")
    print(f"scratch, as a share of the lexical file: {SCRATCH_OF_LEXICAL:.4f} (from batch 8)")
    print(f"batch 7 by the model: {show(GENERATION_7 + SCRATCH_OF_LEXICAL * LEXICAL_7)} MB; measured {show(WRITTEN_BATCH_7)}")
    for stage in STAGES[:2]:
        print(f"{stage.name}: whole index by the model {stage.total:,}; state less {STATE_RECORD} bytes a file: "
              f"{stage.sections['state'] - STATE_RECORD * stage.files}")
    changed = "one file's text changed"
    print("\n## Two parts, one text changed: how the figure moves (written together, MB)\n")
    for stage in STAGES:
        n = fold_updates(stage, 1)
        c = two(stage, changed)
        print(f"{stage.name}: first update after a fold {show(manifest(stage, 2) + part(stage, 1) + marks(1))}, "
              f"last before one {show(manifest(stage, 2) + part(stage, n) + part_scratch(stage, n, n - 1) + marks(n))}, "
              f"the same file again and again {show(same_file_again(stage))}; "
              f"names that wait left in MANIFEST: {show(two(stage, changed, list_moved=False).written)} against {show(c.written)}")
    global PART_LEXICAL, PART_SCRATCH
    kept = PART_LEXICAL
    for factor in (1.0, 1.5, 2.0, 3.0):
        PART_LEXICAL = factor
        print(f"word lists of a small part cost {factor} times as much a file: "
              + ", ".join(f"{s.name} {show(two(s, changed).written)}" for s in STAGES))
    PART_LEXICAL = kept
    PART_SCRATCH = 0
    print("a small part built in memory, no scratch: " + "; ".join(
        f"{s.name} two parts {show(two(s, changed).written)}, three {show(three(s, changed).written)}, "
        f"100 at once in two {show(two(s, '100 files changed at once').written)}" for s in STAGES))
    PART_SCRATCH = 1.0
    print("bytes written for each byte of a mean file's text: " + "; ".join(
        f"{s.name} two parts {two(s, changed).written * s.files / s.text:,.0f}, three {three(s, changed).written * s.files / s.text:,.0f}"
        for s in STAGES[:2]))
    print("two parts, folds at twice the limit: " + ", ".join(f"{s.name} {show(twice_the_limit(s, changed))}" for s in STAGES))
    print("\n## The state's records of untouched files that change (place in the whole index, alone, place in a part)\n")
    for kind in KINDS:
        print(f"{kind}: " + "; ".join(f"{s.name} {untouched_records(s, kind)}" for s in STAGES[:2]))


if __name__ == "__main__":
    main()
