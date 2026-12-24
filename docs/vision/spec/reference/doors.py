"""Where two honest implementations of one formula get different bits.

    python3 docs/vision/spec/reference/doors.py

Draws invented inputs from a fixed seed, computes each score as SPEC-SCORE
orders it, and again in ways a programmer might choose and think equal. Prints
how often the last bits differ. The figures in ../05-scoring.md come from this
program. The shares depend on the inputs drawn and say nothing of real text.
"""

from __future__ import annotations

import math
import random
import struct
from fractions import Fraction

try:
    from . import model as m
except ImportError:
    import model as m

SAMPLES = 100_000


def nearest(x: Fraction) -> float:
    """The binary32 number nearest to an exact fraction, ties to even, worked out in
    whole numbers alone (for the range the plan allows, so no subnormal numbers)."""
    if x == 0:
        return 0.0
    exponent = x.numerator.bit_length() - x.denominator.bit_length()
    if Fraction(2) ** exponent > x:
        exponent -= 1
    unit = Fraction(2) ** (exponent - 23)
    whole, rest = divmod(x, unit)
    if rest * 2 > unit or (rest * 2 == unit and whole % 2):
        whole += 1
    return float(whole * unit)


def exact_contribution(weight, count, length, average, b, k1) -> float:
    """SPEC-SCORE-06 again, through exact fractions: a second road to the same bits."""
    f = lambda x: Fraction(nearest(x))
    W, N, L, A, B, K = f(Fraction(weight)), f(Fraction(count)), f(Fraction(length)), Fraction(average), Fraction(b), Fraction(k1)
    norm = f(f(1 - B) + f(f(B * L) / A))
    return nearest(f(W * f(N * f(K + 1))) / f(N + f(K * norm)))


def fused_bottom(w, n, l, a, b, k):
    """count + k1 x norm with one rounding, as a fused multiply-add gives it."""
    s = m.add(k, 1.0)
    norm = m.add(m.sub(1.0, b), m.div(m.mul(b, l), a))
    bottom = nearest(Fraction(n) + Fraction(k) * Fraction(norm))
    return m.div(m.mul(w, m.mul(n, s)), bottom)


def wide(w, n, l, a, b, k):
    """Everything in binary64, rounded once at the end."""
    return m.f32(w * (n * (k + 1.0)) / (n + k * (1.0 - b + b * l / a)))


def ratio_first(w, n, l, a, b, k):
    """weight x (top / bottom): the order of today's Python reference."""
    s = m.add(k, 1.0)
    norm = m.add(m.sub(1.0, b), m.div(m.mul(b, l), a))
    return m.mul(w, m.div(m.mul(n, s), m.add(n, m.mul(k, norm))))


def weight_prepared(w, n, l, a, b, k):
    """(weight x (k1 + 1)) worked out once per word."""
    ws = m.mul(w, m.add(k, 1.0))
    norm = m.add(m.sub(1.0, b), m.div(m.mul(b, l), a))
    return m.div(m.mul(ws, n), m.add(n, m.mul(k, norm)))


def average_prepared(w, n, l, a, b, k):
    """(b / average) worked out once per field."""
    ba = m.div(b, a)
    norm = m.add(m.sub(1.0, b), m.mul(ba, l))
    return m.div(m.mul(w, m.mul(n, m.add(k, 1.0))), m.add(n, m.mul(k, norm)))


def reciprocal(w, n, l, a, b, k):
    """Multiplied by 1 / average in place of divided by it."""
    norm = m.add(m.sub(1.0, b), m.mul(m.mul(b, l), m.div(1.0, a)))
    return m.div(m.mul(w, m.mul(n, m.add(k, 1.0))), m.add(n, m.mul(k, norm)))


CONTRIBUTION_DOORS = (
    ("a fused multiply-add in the lower line", fused_bottom),
    ("binary64 throughout, rounded at the end", wide),
    ("the weight multiplied last (today's Python reference)", ratio_first),
    ("weight x (k1 + 1) prepared once per word", weight_prepared),
    ("b / average prepared once per field", average_prepared),
    ("multiplied by 1 / average", reciprocal),
)


def draw(rng: random.Random) -> tuple:
    weight = m.f32(rng.uniform(0.05, 14.0))
    count = min(1 + int(rng.expovariate(0.6)), 60)
    length = max(count, int(rng.lognormvariate(5.0, 0.8)))
    return weight, count, length, m.f32(rng.uniform(20.0, 400.0)), 0.75, m.f32(1.2)


def measure(samples: int = SAMPLES, seed: int = 20261223) -> list:
    """[(what was done otherwise, how many of the samples differ)]"""
    rng = random.Random(seed)
    inputs = [draw(rng) for _ in range(samples)]
    out = []
    truth = [m.contribution(*(i[0], i[1], i[2], i[3], i[4], i[5])) for i in inputs]
    for name, other in CONTRIBUTION_DOORS:
        out.append((name, sum(other(*i) != t for i, t in zip(inputs, truth))))

    sums = [[m.f32(rng.uniform(0.1, 20.0)) for _ in range(rng.randint(3, 6))] for _ in range(samples)]
    def total(parts):
        t = 0.0
        for p in parts:
            t = m.add(t, p)
        return t
    out.append(("three to six words added in the opposite order", sum(total(s) != total(s[::-1]) for s in sums)))
    out.append(("the same, summed in binary64 and rounded at the end", sum(total(s) != m.f32(math.fsum(s)) for s in sums)))

    title = [(m.f32(rng.uniform(0.1, 30.0)), rng.randint(1, a), a) for a in (rng.randint(2, 7) for _ in range(samples))]
    out.append(("the title: (weight x sum) x share, for weight x (sum x share)",
                sum(m.mul(2.7000000476837158, m.mul(s, m.div(c, a))) != m.mul(m.mul(2.7000000476837158, s), m.div(c, a)) for s, c, a in title)))
    out.append(("the title: (sum x covered) / asked, for sum x (covered / asked)",
                sum(m.mul(s, m.div(c, a)) != m.div(m.mul(s, c), a) for s, c, a in title)))

    steps = [(m.f32(rng.uniform(0.5, 40.0)), m.f32(rng.choice((0.1, 0.3, 0.7, 1.1)))) for _ in range(samples)]
    on_edge = [(m.mul(k, s), s) for k in range(1, 200) for s in (m.f32(0.1), m.f32(0.3), m.f32(0.7), m.f32(1.1))]
    differ = lambda pairs: sum(math.floor(m.div(x, s)) != Fraction(x) // Fraction(s) for x, s in pairs)
    out.append(("the coarse step from an exact quotient, not a rounded one", differ(steps)))
    out.append((f"the same, for {len(on_edge)} scores that lie on an edge", differ(on_edge)))

    counts = [rng.randint(2**53, 2**64 - 1) for _ in range(samples)]
    small = [rng.randint(2**24, 2**32 - 1) for _ in range(samples)]
    twice = lambda n: m.f32(float(n)) != nearest(Fraction(n))
    out.append(("a count from 2^53 to 2^64 taken through binary64", sum(map(twice, counts))))
    out.append(("a count from 2^24 to 2^32 taken through binary64", sum(map(twice, small))))
    return out


def short_decimals(samples: int = SAMPLES, seed: int = 5) -> int:
    """How many binary32 numbers written with nine digits come back changed when they
    are read through binary64."""
    rng = random.Random(seed)
    changed = 0
    for _ in range(samples):
        x = struct.unpack("<f", struct.pack("<I", rng.randint(0x38000000, 0x4B000000)))[0]
        changed += m.f32(float(f"{x:.8e}")) != x
    return changed


if __name__ == "__main__":
    print(f"{SAMPLES} samples each; how many differ in the last bits")
    for what, n in measure():
        print(f"{n:>8}  {what}")
    print(f"{short_decimals():>8}  a binary32 number written with nine digits, read through binary64")
    rng = random.Random(9)
    wrong = sum(m.contribution(*i) != exact_contribution(*i) for i in (draw(rng) for _ in range(20_000)))
    print(f"\nThe rule itself, against exact fractions: {wrong} of 20000 differ")
