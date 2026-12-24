#!/usr/bin/env python3
"""Is the bound of a block of postings, computed plainly in binary32, a bound?

A block keeps its largest count and its smallest length. In real numbers the part
of a word at that corner is at least the part of every posting of the block. In
binary32, each operation rounded, it need not be: the count stands above and
below the line, and the two sides are rounded apart. This program counts, over
invented values drawn from a fixed seed:

- how often a part lies above the plain corner, and above the corner raised by
  1 + 2^-20, over six ranges of the plan;
- that the length alone never breaks the order;
- the sums of the parts of several groups, in the plan's order and in another;
- one stored (count, length) pair chosen under one average length and read
  under another, in real arithmetic (binary64);
- how often a part lies above the plain term bound W x (k1 + 1), and above it
  raised by 1 + 2^-16 (the factor of SPEC-SCORE-12).

The part of one word is the reference model's own function
(docs/vision/spec/reference/model.py, SPEC-SCORE-06). The model rounds a count
and a length to binary32 before it uses them; that shows only above 2^24.

What it leaves out: titles, groups of more than one word, caps, ties, real text,
any index, any time. The values are drawn at random and say nothing of how
often a real question meets the fault. Every figure is arithmetic on invented
data, not a measurement of the engine.

The program is the first researcher's two checks of S8-T14 (bound_check.py and
term_check.py) made readable. The order of the random draws is theirs.
"""

from __future__ import annotations

import argparse
import importlib.util
import random
from pathlib import Path

_MODEL_PATH = Path(__file__).resolve().parents[2] / "docs" / "vision" / "spec" / "reference" / "model.py"
_spec = importlib.util.spec_from_file_location("bound_margin_reference_model", _MODEL_PATH)
model = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(model)

f32 = model.f32

# The researcher's program was written to stop after 20,000 blocks of the single
# pair, but its inner loop reused the outer loop's variable, so it ran 100,000 and
# printed "of 20000". Its counts are of 100,000 blocks, and so are these.
PAIR_BLOCKS = 100_000
CORNER_MARGIN = 1 + 2.0**-20
TERM_MARGIN = 1 + 2.0**-16
UNIT = 2.0**-24


def part(weight, k1, b, average, count, length):
    """The part of one word, by the reference model."""
    return model.contribution(weight, count, length, average, b, k1)


def raised(value, margin):
    """`value` times `margin`, rounded once to binary32."""
    return f32(value * margin)


def term_bound(weight, k1):
    """W x (k1 + 1) in binary32: no part can exceed it in real numbers."""
    return model.mul(weight, model.add(k1, 1.0))


def plan_sum(parts):
    """The parts added one after another from 0, in the order given (SPEC-SCORE-08)."""
    total = 0.0
    for value in parts:
        total = model.add(total, value)
    return total


# Each generator draws one case: (weight, k1, b, average, count of the posting,
# length of the posting, count of the corner, length of the corner). The count of
# the posting is not above the corner's; its length is not below the corner's.

def draw_default(r):
    weight = f32(r.uniform(.1, 12))
    average = f32(r.uniform(50, 400))
    corner_count = r.randint(2, 60)
    count = r.randint(max(1, corner_count - 1), corner_count)
    corner_length = r.randint(corner_count, 600)
    return weight, f32(1.2), f32(.75), average, count, corner_length, corner_count, corner_length


def draw_default_b0(r):
    weight = f32(r.uniform(.1, 12))
    corner_count = r.randint(2, 3000)
    return weight, f32(1.2), 0.0, f32(200), corner_count - 1, corner_count, corner_count, corner_count


def draw_default_long(r):
    weight = f32(r.uniform(.1, 12))
    average = f32(r.uniform(50, 400))
    corner_count = r.randint(2, 20000)
    length = r.randint(corner_count, corner_count * 2)
    return weight, f32(1.2), f32(.75), average, corner_count - 1, length, corner_count, length


def draw_k1_zero(r):
    weight = f32(r.uniform(.1, 12))
    corner_count = r.randint(2, 60)
    return weight, 0.0, f32(.75), f32(200), r.randint(1, corner_count), 100, corner_count, 60


def draw_k1_small(r):
    weight = f32(r.uniform(.1, 12))
    corner_count = r.randint(2, 60)
    corner_length = r.randint(corner_count, 300)
    k1 = f32(2.0**-r.uniform(8, 20))
    b = f32(r.random())
    count = r.randint(1, corner_count)
    length = corner_length + r.randint(0, 3)
    return weight, k1, b, f32(200), count, length, corner_count, corner_length


def draw_whole_range(r):
    weight = f32(2.0**r.uniform(-20, 20))
    k1 = f32(2.0**r.uniform(-20, 4))
    b = f32(2.0**r.uniform(-20, 0))
    average = f32(2.0**r.uniform(-10, 32))
    corner_count = int(2**r.uniform(1, 31))
    count = max(1, corner_count - int(2**r.uniform(0, 10)))
    corner_length = int(2**r.uniform(0, 32))
    length = min(2**32 - 1, corner_length + r.randint(0, 5))
    return weight, k1, b, average, count, length, corner_count, corner_length


# (name, generator, tries), in the order the one generator of numbers is used.
CORNER_SEARCHES = (
    ("default k1 b, counts to 60, passages to 600", draw_default, 400_000),
    ("default k1, b=0, counts to 3000", draw_default_b0, 200_000),
    ("default k1 b, counts to 20000", draw_default_long, 400_000),
    ("k1=0", draw_k1_zero, 200_000),
    ("k1 2^-20..2^-8", draw_k1_small, 200_000),
    ("whole range of the plan", draw_whole_range, 400_000),
)


def search_corners(r, draw, tries):
    """Counts over `tries` cases. `example` is the failure with the smallest corner
    count: (weight, k1, b, average, corner count, count, length, corner length,
    part in hexadecimal, corner in hexadecimal)."""
    above = above_raised = 0
    worst = 0.0
    example = None
    for _ in range(tries):
        weight, k1, b, average, count, length, corner_count, corner_length = draw(r)
        p = part(weight, k1, b, average, count, length)
        corner = part(weight, k1, b, average, corner_count, corner_length)
        if p > corner:
            above += 1
            worst = max(worst, p / corner - 1)
            if example is None or corner_count < example[4]:
                example = (weight, k1, b, average, corner_count, count, length, corner_length, p.hex(), corner.hex())
        if p > raised(corner, CORNER_MARGIN):
            above_raised += 1
    return {"tries": tries, "above": above, "worst_units": worst / UNIT,
            "above_raised": above_raised, "example": example}


def count_length_breaks(r, tries):
    """Cases where a longer passage, with the same count, has the larger part."""
    broken = 0
    for _ in range(tries):
        weight, k1, b, average, count, _length, _corner_count, corner_length = draw_whole_range(r)
        longer = part(weight, k1, b, average, count, corner_length + r.randint(0, 1000))
        if longer > part(weight, k1, b, average, count, corner_length):
            broken += 1
    return broken


def count_sum_breaks(r, tries):
    """(sums of bounds in the plan's order below the score, sums of the parts in
    rising order below the score)."""
    same_order = other_order = 0
    for _ in range(tries):
        n = r.randint(3, 8)
        parts = [f32(r.uniform(.01, 9)) for _ in range(n)]
        bounds = [f32(x * (1 + r.choice((0, 0, r.random() * 1e-7)))) for x in parts]
        if plan_sum(parts) > plan_sum(bounds):
            same_order += 1
        if plan_sum(parts) > plan_sum(sorted(parts)):
            other_order += 1
    return same_order, other_order


def real_shape(count, length, average, k1=1.2, b=.75):
    """The part without weight and (k1 + 1), in binary64: enough to order pairs."""
    return count / (count + k1 * (1 - b + b * length / average))


def check_single_pair(r, blocks):
    """One pair per block is chosen under the average of index time and read under
    another. `worst` is (share too low, average of the index, average of the
    question, stored pair, best pair); a pair is (count, length)."""
    too_low = 0
    worst = None
    for _ in range(blocks):
        average = r.uniform(50, 400)
        asked = average * r.uniform(.5, 2)
        block = []
        for _ in range(128):
            length = max(5, int(r.lognormvariate(5, .8)))
            count = min(length, 1 + int(r.expovariate(.8) + length / 200 * r.random()))
            block.append((count, length))
        stored = max(block, key=lambda pair: real_shape(*pair, average))
        true_best = max(real_shape(*pair, asked) for pair in block)
        if true_best > real_shape(*stored, asked) * (1 + 1e-6):
            too_low += 1
            share = true_best / real_shape(*stored, asked) - 1
            if worst is None or share > worst[0]:
                worst = (share, average, asked, stored, max(block, key=lambda pair: real_shape(*pair, asked)))
    return {"blocks": blocks, "too_low": too_low, "worst": worst}


def check_term_bound(seed, tries):
    """The plain term bound W x (k1 + 1), and the same raised by 1 + 2^-16.
    `example` is (weight, k1, count, length, b, part, bound), smallest count."""
    r = random.Random(seed)
    above = above_raised = 0
    worst = 0.0
    example = None
    for _ in range(tries):
        weight = f32(r.uniform(.1, 12))
        k1 = f32(r.choice([0.0, 2.0**-20, 2.0**-r.uniform(8, 20), 1.2]))
        count = r.randint(1, 3000)
        length = r.randint(count, 4000)
        b = f32(r.choice([0.0, .75]))
        p = part(weight, k1, b, 200.0, count, length)
        bound = term_bound(weight, k1)
        if p > bound:
            above += 1
            worst = max(worst, p / bound - 1)
            if example is None or count < example[2]:
                example = (weight, k1, count, length, b, p.hex(), bound.hex())
        if p > raised(bound, TERM_MARGIN):
            above_raised += 1
    return {"tries": tries, "above": above, "worst_units": worst / UNIT,
            "above_raised": above_raised, "example": example}


def run(seed=7, term_seed=3, divide=1):
    """Every count, printed as it is made. `divide` makes each number of tries smaller."""
    r = random.Random(seed)
    for name, draw, tries in CORNER_SEARCHES:
        found = search_corners(r, draw, tries // divide)
        print(f"{name}: {found['above']} of {found['tries']} true parts above the corner; "
              f"worst ratio-1 = {found['worst_units']:.2f} x 2^-24; above corner x (1+2^-20): "
              f"{found['above_raised']}; example (W,k1,b,A,N1,N,L,L1,part,corner): {found['example']}")
    tries = 300_000 // divide
    print(f"length alone, not monotone: {count_length_breaks(r, tries)} of {tries}")
    tries = 200_000 // divide
    same_order, other_order = count_sum_breaks(r, tries)
    print(f"same order, sum of bounds below the score: {same_order} | bounds equal to the parts, "
          f"added in another order, below the score: {other_order} of {tries}")
    pair = check_single_pair(r, PAIR_BLOCKS // divide)
    print(f"one pair chosen at index time under another average length: too low in {pair['too_low']} of "
          f"{pair['blocks']} blocks; worst (share too low, A index, A question, stored pair, true best): {pair['worst']}")
    term = check_term_bound(term_seed, 400_000 // divide)
    print(f"part above plain W x (k1+1): {term['above']} of {term['tries']}, worst {term['worst_units']} x 2^-24; "
          f"above it x (1+2^-16): {term['above_raised']}; example (W,k1,N,L,b,part,bound): {term['example']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=7, help="seed of the corner, length, sum and pair counts")
    parser.add_argument("--term-seed", type=int, default=3, help="seed of the term bound count")
    parser.add_argument("--divide", type=int, default=1, help="divide every number of tries (1 is the full count)")
    args = parser.parse_args(argv)
    if args.divide < 1:
        parser.error("--divide is 1 or more")
    run(args.seed, args.term_seed, args.divide)


if __name__ == "__main__":
    main()
