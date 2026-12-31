#!/usr/bin/env python3
"""HYP-2's steps 2a and 2d: two parts with real section sizes, corrections, file overhead, and when to fold.

A model for docs/vision/research-track/hyp-2-the-models-run.md (S8-T66). What the registration fixes
and every choice taken where it is silent stand in docs/tasks/S8-T66.md, "Fixed before the run"; the
letters A1 to A15 and D1 to D10 here are that section's. Section sizes are measured; all else is
arithmetic on an invented stream of changes. No figure it prints is a measurement of an engine.

The stream, the fold and the seed are those of delta_model.py, which this program does not change.
The merges of eight segments are those of update_cost_model.Segments.

    python3 scripts/research/hyp2_real_sizes.py 2a        12 seconds
    python3 scripts/research/hyp2_real_sizes.py 2d        35 seconds
    python3 scripts/research/hyp2_real_sizes.py limit     the corrections' upper limit at 20 % removed
    python3 scripts/research/hyp2_real_sizes.py design    beside the design's model
    python3 scripts/research/hyp2_real_sizes.py charge    what the charge for files does to 2a's factor

`design` and `charge` were added after the steps were judged. No mark uses them.
"""

from __future__ import annotations

import argparse
import importlib.util
import math
import random
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, folder=HERE):
    spec = importlib.util.spec_from_file_location(f"hyp2_{name}", folder / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


sizes = _load("update_cost_model")
first_model = _load("delta_model")

SECTIONS = sizes.SECTIONS
NARROW = ("documents", "lexical")           # A3, the second reading
KEPT_BY_B2 = ("filename_lexical",)          # A12: the paths do not change

# --- Libraries -------------------------------------------------------------------------


@dataclass(frozen=True)
class Library:
    name: str
    files: int
    sections: dict = field(hash=False)
    terms: int = 0                  # different words: the most a correction list can name
    entries_a_file: float = 0       # entries of the word lists a file, the most words it can take away
    passages: int = 0
    manifest: int = 777
    pointer: int = 96
    weights: tuple | None = field(default=None, hash=False)     # a file's bytes over the mean file's


# S6-T58's table: the same shape at 1,700 and at 80,000 read files, no name waiting.
PHONE_AT_80000 = {"documents": 162_210_414, "lexical": 53_317_113, "source": 3_280_048, "profile": 12_339_420,
                  "filenames": 4_240_036, "filename_lexical": 720_722, "state": 2_880_159}
PHONE_TERMS = ((1_700, 17_304), (80_000, 27_422))
PHONE_ENTRIES = 10_747_903 / 80_000         # 228,194 / 1,700 is a little less


def phone(files):
    """A5: each section on the straight line through the two measured sizes. Terms: the larger count beyond 1,700."""
    small = sizes.PHONE.sections
    share = (files - 1_700) / (80_000 - 1_700)
    return Library("phone, S6-T58", files, {s: small[s] + share * (PHONE_AT_80000[s] - small[s]) for s in SECTIONS},
                   PHONE_TERMS[0][1] if files <= 1_700 else PHONE_TERMS[1][1], PHONE_ENTRIES, files)


# S9-T2's table: what gen_phone_shape.py makes. State and MANIFEST with no name waiting are 63,966 together;
# the two name files 103,578 together, split as S6-T58's are.
GENERATED_PHONE = Library("phone, gen_phone_shape.py", 1_700,
                          {"documents": 3_432_083, "lexical": 1_964_320, "source": 71_451, "profile": 261_280,
                           "filenames": 89_812, "filename_lexical": 13_766, "state": 63_966 - 777},
                          3_115, 369_476 / 1_700, 1_700)

# The ladder. The 100 MB stage's words are not on record; those of the stage with two facts are.
LADDER = (Library("ladder, 100 MB", 7_288, sizes.HUNDRED_MB.sections, 893_725, 13_085_287 / 7_331, 101_314, 991, 94),
          Library("ladder, 1 GB", 73_773, sizes.ONE_GB.sections, 6_288_189, 132_195_047 / 73_773, 1_036_061, 992, 94))

HEAVY_INDEX_A_BYTE = 160_371_595 / 90_611_984       # S7-T3: the index over the text it read, 10,000 files


def heavy(files):
    """A6: the sizes gen_heavy_tail_corpus.py would write; its plan writes nothing."""
    maker = _load("gen_heavy_tail_corpus", HERE.parent)
    text = [size for _, size, _, _ in maker.build_plan(files) if size <= maker.CAP]
    share = {s: sizes.HUNDRED_MB.sections[s] / sizes.HUNDRED_MB.searchable for s in SECTIONS}
    index = sum(text) * HEAVY_INDEX_A_BYTE
    lexical = index * share["lexical"]
    mean = sum(text) / len(text)
    return Library("heavy tail", len(text), {s: index * share[s] for s in SECTIONS},
                   int(lexical / 3), lexical / 3 / len(text), int(sum(text) * 101_314 / 100_000_000),
                   weights=tuple(size / mean for size in text))


# --- What a publish writes -------------------------------------------------------------

KIB = 1_024


@dataclass(frozen=True)
class Terms:
    """What is counted. The defaults are the judged ones."""
    corrections: bool = True        # the upper limit (A8); False: marks only
    scratch: float = sizes.SCRATCH_OF_LEXICAL                   # A10
    small_lexical: float = sizes.PART_LEXICAL                   # A11
    fixed: int = sizes.PART_FIXED
    made: int = 8 * KIB             # A9
    renamed: int = 16 * KIB
    removed: int = 8 * KIB
    block: int = 4 * KIB
    linked: int = 0                 # more for a section file's name, where a rename is a link and a removal
    sections: tuple = SECTIONS


JUDGED = Terms()
NO_OVERHEAD = dict(made=0, renamed=0, removed=0, block=1)


def varint(value):
    """Bytes of a number, seven bits a byte."""
    return max(1, math.ceil(int(value).bit_length() / 7))


def corrections_limit(library, dead):
    """A8: the most that corrections for `dead` files' weight can take.

    Entries: as many words as those files have list entries, at most the dictionary. A gap takes one byte,
    and one more only if it is 128 or larger; all gaps together are at most the dictionary, so at most
    terms / 128 of them are. A count is at most the number of removed passages."""
    if not dead:
        return 0
    entries = min(math.ceil(dead * library.entries_a_file), library.terms)
    count = varint(max(1, math.ceil(dead * library.passages / library.files)))
    return entries * (1 + count) + sum(library.terms // 128 ** i for i in (1, 2, 3, 4))


class Cost:
    """Bytes a publish writes for one library. Files count by weight: 1 is the mean file."""

    def __init__(self, library, terms=JUDGED):
        self.library, self.terms = library, terms
        self.held = {}

    def on_disk(self, files, scratch=0, control=0):
        """`control`: how many of the files are control files, which are renamed over the old ones and not linked."""
        t = self.terms
        total = sum(math.ceil(size / t.block) * t.block + t.made + t.renamed + t.removed for size in files)
        total += t.linked * (len(files) - control)
        if scratch:
            total += math.ceil(scratch / t.block) * t.block + t.made + t.removed
        return total

    def control(self, parts, lists):
        table = self.library.manifest + (7 * (parts - 1) + lists) * sizes.MANIFEST_ENTRY
        return [table, table, self.library.pointer]     # MANIFEST, its saved copy, INDEX-STATE.json

    def part(self, weight, factor):
        """The sections of a part, without the merge's scratch."""
        l, t = self.library, self.terms
        return [t.fixed / len(SECTIONS) + weight / l.files * l.sections[s] * (factor if s == "lexical" else 1)
                for s in t.sections]

    def lexical_scratch(self, weight, factor):
        return self.terms.scratch * factor * weight / self.library.files * self.library.sections["lexical"]

    def marks(self, dead, passages=None):
        l = self.library
        passages = l.passages if passages is None else passages
        return 48 + 24 + passages / 8 + (corrections_limit(l, dead) if self.terms.corrections else 0)

    def update(self, weight, dead, first):
        """The small part written whole, the base's marks and corrections, the control files."""
        key = (weight, dead, first)
        if key not in self.held:
            factor = self.terms.small_lexical
            files = self.part(weight, factor) + ([self.marks(dead)] if dead else [])
            self.held[key] = self.on_disk(files + self.control(2, 1 if dead else 0),
                                          0 if first else self.lexical_scratch(weight, factor), 3)
        return self.held[key]

    def whole(self):
        """A12: the whole rewrite, and a fold."""
        if "whole" not in self.held:
            l = self.library
            files = [l.sections[s] for s in self.terms.sections if s not in KEPT_BY_B2]
            self.held["whole"] = self.on_disk(files + self.control(1, 0), self.terms.scratch * l.sections["lexical"], 3)
        return self.held["whole"]


class Growing:
    """Costs of a library that an import makes larger: one Cost for each size."""

    def __init__(self, library_at, terms=JUDGED):
        self.library_at, self.terms, self.costs = library_at, terms, {}

    def at(self, files):
        if files not in self.costs:
            self.costs[files] = Cost(self.library_at(files), self.terms)
        return self.costs[files]


class Fixed:
    """The same for a library that keeps its size."""

    def __init__(self, cost):
        self.cost = cost

    def at(self, _files):
        return self.cost


# --- Streams and rules -----------------------------------------------------------------

def steady(files, changed, publishes, seed=1):
    r = random.Random(seed)
    for _ in range(publishes):
        yield [r.randrange(files) for _ in range(changed)]


def bursts(files, seed=1, cycles=91, quiet=200, busy=20, few=1, many=50):
    r = random.Random(seed)
    for _ in range(cycles):
        for publish in range(quiet + busy):
            yield [r.randrange(files) for _ in range(few if publish < quiet else many)]


def one_import(files, seed=1, publishes=2_000):
    """Single changes. The publish after the first half brings as many new files as there are."""
    r = random.Random(seed)
    for publish in range(publishes):
        if publish == publishes // 2:
            yield range(files, 2 * files)
        else:
            yield [r.randrange(files if publish < publishes // 2 else 2 * files)]


def square_root(files, changed):
    return max(changed, int(math.sqrt(2 * files * changed)))


# A rule says whether this publish folds: (files in the delta, files of this publish, files in all, paid, price)
def by_square_root(mean_changed):
    return lambda held, now, files, paid, price: held > square_root(files, mean_changed)


def by_own_square_root(held, now, files, paid, price):
    return held > square_root(files, now)


def by_d3(held, now, files, paid, price):
    return held > first_model.d3_fold(files)


def by_limit(limit):
    return lambda held, now, files, paid, price: held > limit


def by_paid(held, now, files, paid, price):
    """2d, D6: fold when the extra bytes paid since the last fold have reached a fold's price."""
    return paid >= price


@dataclass
class Result:
    mean: float
    largest: float
    folds: int
    publishes: int
    owed: float             # paid for the delta since the last fold, at the end


def two_parts(files, stream, rule, costs, weights=None):
    """One base, one delta written whole at each publish, folded when the rule says so."""
    delta, base, total_files = set(), files, files
    weight = dead = 0
    total = largest = folds = publishes = paid = 0
    for changes in stream:
        changes = set(changes)
        first = not delta
        own = own_dead = 0
        for f in changes:
            w = weights[f] if weights else 1
            own += w
            own_dead += w if f < base else 0
            if f not in delta:
                delta.add(f)
                weight += w
                dead += w if f < base else 0
        total_files = max(total_files, max(changes) + 1)
        cost = costs.at(total_files)
        price = cost.whole()
        if rule(len(delta), len(changes), total_files, paid, price):
            written = price
            delta, base = set(), total_files
            weight = dead = paid = 0
            folds += 1
        else:
            written = cost.update(weight, dead, first)
            paid += written - cost.update(own, own_dead, True)
        total += written
        largest = max(largest, written)
        publishes += 1
    return Result(total / publishes, largest, folds, publishes, paid)


def segments(files, changed, publishes, cost, seed=1, weights=None):
    """Eight segments at most, merged as delta_model.py merges them: (mean bytes a publish, mean segments)."""
    run = sizes.Segments(files, seed)
    of = weights.__getitem__ if weights else lambda f: 1
    written_in, live = {0: files}, {0: files}               # by weight
    passages = cost.library.passages / files
    total = counted = 0
    for _ in range(publishes):
        new = {run.random.randrange(files) for _ in range(changed)}
        touched = {run.home[f] for f in new}
        for f in new:
            run.live[run.home[f]].discard(f)
            live[run.home[f]] -= of(f)
        written_in[run.next] = live[run.next] = sum(map(of, new))
        parts, scratch = cost.part(live[run.next], cost.terms.small_lexical), 0
        run._new(new)
        parts += [cost.marks(written_in[s] - live[s], written_in[s] * passages) for s in touched if run.live[s]]
        for s in [s for s in run.slots if not run.live[s]]:
            del run.slots[s], run.live[s], written_in[s], live[s]
        bytes_ = 0
        while take := run._to_merge():
            merged = set().union(*(run.live[s] for s in take))
            weight = sum(live[s] for s in take)
            for s in take:
                del run.slots[s], run.live[s], written_in[s], live[s]
            written_in[run.next] = live[run.next] = weight
            run._new(merged)
            factor = 1 if len(merged) > files / 2 else cost.terms.small_lexical
            bytes_ += cost.on_disk(cost.part(weight, factor), cost.lexical_scratch(weight, factor))
        lists = sum(len(run.live[s]) < run.slots[s] for s in run.slots)
        total += bytes_ + cost.on_disk(parts + cost.control(len(run.slots), lists), control=3)
        counted += len(run.slots)
    return total / publishes, counted / publishes


# --- Step 2a ---------------------------------------------------------------------------

BATCHES = {1: 20_000, 50: 3_000}
PASS, STOP = 5, 3


def cell(library, changed, terms=JUDGED, rule=None):
    cost = Cost(library, terms)
    rule = rule or by_square_root(changed)
    return cost, two_parts(library.files, steady(library.files, changed, BATCHES[changed]), rule, Fixed(cost), library.weights)


def verdict(factors):
    """Pass, stop or open, or no judgement when they do not stand on one side (A4)."""
    sides = {"pass" if f >= PASS else "stop" if f < STOP else "open" for f in factors}
    return sides.pop() if len(sides) == 1 else "not judged: the figures stand on different sides"


def mb(value):
    return f"{value / 1e6:,.3f}"


def judged_2a():
    """The judged run: (library, bytes counted, whole, two parts without corrections, two parts at their limit)."""
    for library in (phone(1_700), GENERATED_PHONE, heavy(1_700)):
        for only in (SECTIONS, NARROW):
            (cost, a), (_, b) = (cell(library, 1, replace(t, sections=only)) for t in (replace(JUDGED, corrections=False), JUDGED))
            yield library, only, cost.whole(), a.mean, b.mean


def step_2a():
    judged = (phone(1_700), GENERATED_PHONE, heavy(1_700))
    limit, bare = JUDGED, replace(JUDGED, corrections=False)
    print("## 2a, judged: 1,700 files, one file a publish, 20,000 publishes. MB, decimal\n")
    print("| Data | Bytes counted | Whole | Two parts, no corrections | Two parts, corrections at their limit | Factor, none | Factor, at the limit |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: |")
    wide, narrow = [], []
    for library, only, whole, a, b in judged_2a():
        label, into = ("all sections", wide) if only == SECTIONS else ("documents and lexical", narrow)
        into += [whole / a, whole / b]
        print(f"| {library.name} | {label} | {mb(whole)} | {mb(a)} | {mb(b)} | {into[-2]:.1f} | {into[-1]:.1f} |", flush=True)
    print(f"\nby all sections: {verdict(wide)}; by documents and lexical: {verdict(narrow)}; together: {verdict(wide + narrow)}")

    print("\n## 2a, beside it: all registered sizes and batches, corrections at their limit\n")
    print("| Data | Files | Files a publish | Whole | Two parts | Factor | Folds | Largest | d3's fold | Factor | Eight segments | Factor |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for changed in BATCHES:
        for library in [phone(n) for n in (400, 1_700, 17_000, 48_000)] + [GENERATED_PHONE] + [heavy(n) for n in (400, 1_700, 17_000, 48_000)] + list(LADDER):
            cost, a = cell(library, changed)
            _, d = cell(library, changed, rule=by_d3)
            s, _ = segments(library.files, changed, BATCHES[changed], cost, weights=library.weights)
            w = cost.whole()
            print(f"| {library.name} | {library.files:,} | {changed} | {mb(w)} | {mb(a.mean)} | {w / a.mean:.1f} | {a.folds:,} of {a.publishes:,} "
                  f"| {mb(a.largest)} | {mb(d.mean)} | {w / d.mean:.1f} | {mb(s)} | {w / s:.1f} |", flush=True)

    print("\n## 2a: what each assumption moves, 1,700 files, one file a publish: factor (two parts, MB)\n")
    print("| Assumption | " + " | ".join(l.name for l in judged) + " |\n| --- |" + " ---: |" * len(judged))
    for label, terms in (("as judged, corrections at their limit", limit), ("no corrections stored", bare),
                         ("no scratch in either way", replace(limit, scratch=0)),
                         ("a small part's word lists at 1 time", replace(limit, small_lexical=1)),
                         ("at 3 times", replace(limit, small_lexical=3)),
                         ("no file overhead", replace(limit, **NO_OVERHEAD)),
                         ("file overhead twice as dear", replace(limit, made=16 * KIB, renamed=32 * KIB, removed=16 * KIB, block=8 * KIB)),
                         ("neither overhead, scratch nor corrections", replace(bare, scratch=0, **NO_OVERHEAD))):
        row = [cell(library, 1, terms) for library in judged]
        print(f"| {label} | " + " | ".join(f"{c.whole() / r.mean:.1f} ({mb(r.mean)})" for c, r in row) + " |", flush=True)

    cost, a = cell(phone(1_700), 1)
    w = cost.whole()
    print("\n## 2a: the second stop has no number. The whole change on the phone's shape, 80,000 names that wait\n")
    print("| The names that wait | MB | Whole rewrite | Two parts | Factor of the whole change |\n| --- | ---: | ---: | ---: | ---: |")
    for label, names in (("twice, as today", sizes.PHONE.waiting_in_manifest + sizes.PHONE.waiting_in_state),
                         ("once, short records (6.7 MB, small writes)", 6_700_000), ("a base and changes, d3 (0.3 MB, small writes)", 300_000),
                         ("none", 0)):
        print(f"| {label} | {mb(names)} | {mb(w + names)} | {mb(a.mean + names)} | {(w + names) / (a.mean + names):.1f} |")

    print("\n## 2a: one update of the phone's shape taken apart, 30 files in the small part. Bytes\n")
    c = Cost(phone(1_700))
    part = c.part(30, c.terms.small_lexical)
    named = [("the small part's seven sections", sum(part)), ("its scratch", c.lexical_scratch(30, c.terms.small_lexical)),
             ("marks, a bit a passage", c.marks(0)), ("corrections, the limit", corrections_limit(c.library, 30)),
             ("MANIFEST, its copy, the pointer", sum(c.control(2, 1)))]
    named.append(("file overhead", c.update(30, 30, False) - sum(v for _, v in named)))
    print("| | Bytes |\n| --- | ---: |\n" + "\n".join(f"| {k} | {v:,.0f} |" for k, v in named))
    print(f"| together | {c.update(30, 30, False):,.0f} |")


# --- Step 2d ---------------------------------------------------------------------------

def loads(files):
    """name: (a maker of the stream, the mean of files a publish)."""
    return {"steady, one file": (lambda seed: steady(files, 1, 20_000, seed), 1),
            "steady, fifty files": (lambda seed: steady(files, 50, 3_000, seed), 50),
            "bursts": (lambda seed: bursts(files, seed), (200 * 1 + 20 * 50) / 220),
            "one large import": (lambda seed: one_import(files, seed), (1_999 + files) / 2_000)}


def limits(files):
    """Limits a quarter of a doubling apart, from 1 to twice the library."""
    return sorted({int(2 ** (i / 4)) for i in range(4 * int(math.log2(2 * files)) + 5)})


def compare(files, library_at=phone, seed=1, hindsight=True):
    """For each load: mean bytes a publish by each rule."""
    costs, out = Growing(library_at), {}
    for name, (stream, mean) in loads(files).items():
        def of(rule):
            return two_parts(files, stream(seed), rule, costs)
        row = {"paid": of(by_paid), "square root": of(by_square_root(mean)), "own square root": of(by_own_square_root), "d3": of(by_d3)}
        if hindsight:
            tried = {limit: of(by_limit(limit)) for limit in limits(files)}
            best = min(tried, key=lambda limit: tried[limit].mean)
            row["best limit"], row["limit"] = tried[best], best
        out[name] = row
    return out


def judge_2d(rows):
    """(pass by the first reading, by the second, stop with the mean k, with each publish's own k)."""
    def within(best):
        return all(r["paid"].mean <= 1.5 * best(r) for r in rows.values())

    def worse(against):
        w = {name: r["paid"].mean > r[against].mean for name, r in rows.items()}
        return sum([w["steady, one file"] or w["steady, fifty files"], w["bursts"], w["one large import"]]) >= 2
    return (within(lambda r: min(r["square root"].mean, r["d3"].mean)), within(lambda r: r["best limit"].mean),
            worse("square root"), worse("own square root"))


def step_2d():
    for files in (1_700, 400, 17_000, 48_000):
        rows = compare(files)
        print(f"\n## 2d, {files:,} files{', judged' if files == 1_700 else ''}. Mean MB a publish (folds)\n")
        print("| Load | Paid | Square root, k known | Square root, each publish's k | d3's rule | Best limit found afterwards | Paid over the better named rule | Paid over the best limit | Paid less square root | Paid less the same, own k |")
        print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for name, r in rows.items():
            p, s, o, d, b = (r[k] for k in ("paid", "square root", "own square root", "d3", "best limit"))
            print(f"| {name} | " + " | ".join(f"{mb(x.mean)} ({x.folds:,})" for x in (p, s, o, d))
                  + f" | {mb(b.mean)} at {r['limit']:,} | {p.mean / min(s.mean, d.mean):.3f} | {p.mean / b.mean:.3f} | {100 * (p.mean / s.mean - 1):+.2f} % | {100 * (p.mean / o.mean - 1):+.2f} % |", flush=True)
        print("\nwithin 1.5 times, named rules: %s; within 1.5 times, best limit: %s; worse on two of three, k the mean: %s; k each publish's: %s" % judge_2d(rows), flush=True)
    print("\n## 2d, 1,700 files, other seeds: paid less square root, k the mean / each publish's own, per cent\n")
    print("| Seed | " + " | ".join(loads(1_700)) + " |\n| --- |" + " ---: |" * 4)
    for seed in range(1, 7):
        rows = compare(1_700, seed=seed, hindsight=False)
        print(f"| {seed} | " + " | ".join(" / ".join(f"{100 * (r['paid'].mean / r[k].mean - 1):+.2f}" for k in ("square root", "own square root")) for r in rows.values()) + " |", flush=True)


def limit_table():
    print("## Not step 2c: the corrections' upper limit with 20 % of the files removed. Arithmetic, no verdict\n")
    print("| Library | Files | Words | Upper limit, bytes | Lexical, bytes | Share |\n| --- | ---: | ---: | ---: | ---: | ---: |")
    for l in (phone(1_700), GENERATED_PHONE, phone(80_000), heavy(1_700), heavy(10_000), *LADDER):
        most = corrections_limit(l, .2 * l.files)
        print(f"| {l.name} | {l.files:,} | {l.terms:,} | {most:,.0f} | {l.sections['lexical']:,.0f} | {100 * most / l.sections['lexical']:.1f} % |")


# --- Beside the judged steps: no mark uses these ----------------------------------------

def beside_the_design():
    print("## Two parts, one changed text a publish, MB. The design's model and this one\n")
    print("| | " + " | ".join(l.name for l in LADDER) + " |\n| --- | ---: | ---: |")
    drawn = [sizes.two(stage, "one file's text changed").written for stage in (sizes.HUNDRED_MB, sizes.ONE_GB)]
    print("| the design | " + " | ".join(map(mb, drawn)) + " |")
    rows = {label: [cell(l, 1, terms)[1].mean for l in LADDER] for label, terms in (
        ("no file overhead, no corrections", replace(JUDGED, corrections=False, **NO_OVERHEAD)),
        ("and file overhead", replace(JUDGED, corrections=False)), ("and corrections at their limit", JUDGED))}
    for label, row in rows.items():
        print(f"| {label} | " + " | ".join(map(mb, row)) + " |")
    bare, files, all_ = rows.values()
    print("| file overhead alone | " + " | ".join(mb(b - a) for a, b in zip(bare, files)) + " |")
    print("| corrections alone | " + " | ".join(f"{mb(b - a)} ({100 * (b / a - 1):.1f} %)" for a, b in zip(files, all_)) + " |")
    print("| marks, a bit a passage | " + " | ".join(mb(Cost(l).marks(0)) for l in LADDER) + " |")


def factor_at(times, linked=0, library=None):
    """2a's factor with every charge for a file `times` as dear, and `linked` bytes more for a section file's name."""
    terms = replace(JUDGED, linked=int(linked * times), **{k: int(getattr(JUDGED, k) * times) for k in ("made", "renamed", "removed")})
    cost, r = cell(library or phone(1_700), 1, terms)
    return cost.whole() / r.mean


def meets(mark, linked=0):
    """How many times as dear the charges must be for the phone's factor to fall to the mark."""
    low, high = 1, 64
    while high - low > .005:
        middle = (low + high) / 2
        low, high = (middle, high) if factor_at(middle, linked) > mark else (low, middle)
    return high


# On Apple systems a section file's rename is a hard link and then a removal. What Apple counts for a link was not found.
LINKS = (("one rename, as judged", 0), ("a link as dear as a new file, then a removal", JUDGED.made + JUDGED.removed - JUDGED.renamed),
         ("a link as dear as a rename, then a removal", JUDGED.removed))


def charge_table():
    judged = (phone(1_700), GENERATED_PHONE, heavy(1_700))
    print("## 2a's factor and the charge for files: 1,700 files, one file a publish, corrections at their limit\n")
    print("| A section file's name is charged as | " + " | ".join(l.name for l in judged) + f" | The phone's factor meets {PASS} at | meets {STOP} at |\n| --- |" + " ---: |" * 5)
    for label, linked in LINKS:
        print(f"| {label} | " + " | ".join(f"{factor_at(1, linked, l):.1f}" for l in judged)
              + f" | {meets(PASS, linked):.1f} times the charge | {meets(STOP, linked):.1f} times |", flush=True)
    print("\nthe phone's factor at 3 and 3.5 times the charge, one rename: %.2f and %.2f" % (factor_at(3), factor_at(3.5)))

    c = Cost(phone(1_700))
    part, factor = c.part(30, c.terms.small_lexical), c.terms.small_lexical
    rest, scratch = [c.marks(30), *c.control(2, 1)], c.lexical_scratch(30, factor)

    def overhead(files):
        return c.on_disk(files + rest, scratch, 3) - sum(files + rest) - scratch
    seven, one = overhead(part), overhead([sum(part)])
    print(f"\none update, 30 files in the small part, the phone's shape: file overhead {seven:,.0f} bytes of {c.update(30, 30, False):,.0f}"
          f" ({100 * seven / c.update(30, 30, False):.0f} %);\nwith the seven sections in one file {one:,.0f}: {100 * (1 - one / seven):.0f} % less")
    cost, r = cell(phone(1_700), 1, replace(JUDGED, corrections=False))
    print(f"\nroom for corrections until the phone's factor is {PASS}: {cost.whole() / PASS - r.mean:,.0f} bytes a publish on the mean; "
          f"all its words at once take at most {corrections_limit(cost.library, 1_700):,}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=("2a", "2d", "limit", "design", "charge"))
    {"2a": step_2a, "2d": step_2d, "limit": limit_table, "design": beside_the_design, "charge": charge_table}[parser.parse_args(argv).step]()


if __name__ == "__main__":
    main()
