"""The logarithm the design gives the engine (docs/vision/design/plan-and-scoring.md, "The logarithm"; S8-T9, ruling 3).

`own_ln` below is the algorithm of that page, step by step, in Python. It uses only + - * / of binary64 and the bits
of a number, never the platform's `math.log`; the third test shows that those four operations are what exact
fractions, rounded once, give. The comparison value is `decimal`'s logarithm with 60 digits.

Every argument of a weight, from 1 to 2^33, was run once in C beside a double-double series: 276,824,065 binary32
numbers, none wrong. That run is not repeated here. The thirty arguments whose logarithm lies nearest to the middle
between two binary32 numbers came out of it, and they are: a wrong algorithm fails there first.

    VISION_LOGARITHM_LONG=1 python3 -m unittest tests.test_vision_own_logarithm      (under two minutes)
"""

import os
import random
import struct
import unittest
from decimal import Context, Decimal
from fractions import Fraction

LONG = bool(os.environ.get("VISION_LOGARITHM_LONG"))


def from_bits(text: str) -> float:
    return struct.unpack(">f" if len(text) == 8 else ">d", bytes.fromhex(text))[0]


def f32(x: float) -> float:
    return struct.unpack(">f", struct.pack(">f", x))[0]


def f32_bits(x: float) -> int:
    return struct.unpack(">I", struct.pack(">f", x))[0]


LN2_HIGH = from_bits("3fe62e42fef00000")  # its last 20 bits are 0, so that a power of two times it is exact
LN2_LOW = from_bits("3dd473de6af278ed")
# 1/3, 1/5, ... 1/21, each the nearest binary64 number
SERIES = [from_bits(text) for text in (
    "3fd5555555555555", "3fc999999999999a", "3fc2492492492492", "3fbc71c71c71c71c", "3fb745d1745d1746",
    "3fb3b13b13b13b14", "3fb1111111111111", "3fae1e1e1e1e1e1e", "3faaf286bca1af28", "3fa8618618618618",
)]
HARDEST = (
    "4c5d65a5 4d604ebe 41178feb 4665a9a6 464d5b2b 4e85f412 4b77325a 3fd364d7 46ca6c75 4bf70db3 4fe4ab24 44bc4360 "
    "4c08ff78 4056ee45 40504cb2 3fc55379 46067543 41e3b2af 4c723804 434f23a8 432c2b82 4c6b191e 3fdc4750 4ca8a9ee "
    "46380ed4 404dc250 4dcb02f0 4612274f 4aabe14f 3fa66c0b"
).split()


def own_ln(x: float, series=SERIES, odd=True, num=lambda value: value):
    """The nearest binary32 number to ln x, for a binary32 number x from 1 to 2^33. `num` lets a test count otherwise."""
    bits = f32_bits(x)
    exponent, fraction = (bits >> 23) - 127, bits & 0x7FFFFF
    if fraction >= 0x3504F3:                                          # 1. m from about 0.707 to 1.414, x = m * 2^exponent
        exponent, bits = exponent + 1, fraction | 0x3F000000
    else:
        bits = fraction | 0x3F800000
    m = num(struct.unpack(">f", struct.pack(">I", bits))[0])
    g = m - num(1.0)                                                  # 2. all in binary64, one operation after another
    s = g / (num(2.0) + g)
    z = s * s
    r = num(0.0)
    for constant in reversed(series):                                 # 3. ten rounds, the smallest constant first
        r = z * (num(constant) + r)
    t = num(2.0) * s
    high = num(float(exponent)) * num(LN2_HIGH)
    rest = t + (t * r + num(float(exponent)) * num(LN2_LOW))          # 4.
    h = high + rest
    left = rest - (h - high)
    h, left = float(h), float(left)
    if odd and left != 0.0:                                           # 5. an even last bit goes one step towards the rest,
        word = struct.unpack(">Q", struct.pack(">d", h))[0]           #    so that the one rounding below is the only one
        if word & 1 == 0:
            h = struct.unpack(">d", struct.pack(">Q", word + 1 if left > 0 else word - 1))[0]
    return f32(h)                                                     # 6.


class Rounded:
    """A binary64 number whose four operations are done with exact fractions and then rounded once."""

    def __init__(self, value: float):
        self.value = float(value)

    def __float__(self) -> float:
        return self.value

    def _do(self, exact: Fraction) -> "Rounded":
        return Rounded(exact.numerator / exact.denominator)           # whole numbers: Python rounds this rightly itself

    def __add__(self, other): return self._do(Fraction(self.value) + Fraction(other.value))
    def __sub__(self, other): return self._do(Fraction(self.value) - Fraction(other.value))
    def __mul__(self, other): return self._do(Fraction(self.value) * Fraction(other.value))
    def __truediv__(self, other): return self._do(Fraction(self.value) / Fraction(other.value))


SIXTY = Context(prec=60)


def is_nearest(x: float, y: float) -> bool:
    """Whether no binary32 number lies nearer to ln x than y, by 60 digits. A tie does not occur: ln x is irrational."""
    if x == 1.0:
        return y == 0.0
    true, word = SIXTY.ln(Decimal(x)), f32_bits(y)
    below, above = (struct.unpack(">f", struct.pack(">I", near))[0] for near in (word - 1, word + 1))
    return (Decimal(below) + Decimal(y)) / 2 < true < (Decimal(y) + Decimal(above)) / 2


def argument(units: int, holding: int) -> float:
    """1 + (N - df + 0.5) / (df + 0.5), each step in binary32, as `Bm25Term.init` in zig/src/core/title_field.zig."""
    n, df = f32(units), f32(holding)
    return f32(1.0 + f32(f32(f32(n - df) + 0.5) / f32(df + 0.5)))


class OwnLogarithm(unittest.TestCase):
    def check(self, arguments) -> None:
        wrong = [struct.pack(">f", x).hex() for x in arguments if not is_nearest(x, own_ln(x))]
        self.assertEqual([], wrong)

    def test_the_hardest_arguments_and_the_ends(self) -> None:
        ends = [bits + step for bits in range(0x3F800000, 0x50000001, 0x800000) for step in (-1, 0, 1)]
        turns = [bits + step for bits in range(0x3FB504F3, 0x50000000, 0x800000) for step in (-1, 0, 1)]
        whole = [struct.unpack(">f", struct.pack(">I", bits))[0] for bits in ends + turns if 0x3F800000 <= bits <= 0x50000000]
        self.check([from_bits(text) for text in HARDEST] + whole)
        self.assertEqual(0.0, own_ln(1.0))

    def test_arguments_of_weights(self) -> None:
        most = 1024 if LONG else 160
        self.check(sorted({argument(n, df) for n in range(1, most + 1) for df in range(n + 1)}))
        draw = random.Random(20261223)
        self.check([from_bits(f"{draw.randrange(0x3F800000, 0x50000001):08x}") for _ in range(1_000_000 if LONG else 20_000)])
        for _ in range(20_000):
            n = int(2 ** draw.uniform(1, 32)) - 1
            x = argument(n, int(n * 2 ** -draw.uniform(0, 32)))
            self.assertTrue(1.0 <= x <= 2.0 ** 33)
            self.assertTrue(is_nearest(x, own_ln(x)), x)

    def test_each_operation_is_the_one_ieee_754_defines(self) -> None:
        draw = random.Random(2)
        for bits in [int(text, 16) for text in HARDEST] + [draw.randrange(0x3F800000, 0x50000001) for _ in range(2_000)]:
            x = from_bits(f"{bits:08x}")
            self.assertEqual(own_ln(x), own_ln(x, num=Rounded), f"{bits:08x}")

    def test_planted_faults_are_caught(self) -> None:
        hardest = [from_bits(text) for text in HARDEST]
        missed = lambda **how: [text for text, x in zip(HARDEST, hardest) if not is_nearest(x, own_ln(x, **how))]
        self.assertEqual(["4c5d65a5", "41178feb"], missed(odd=False), "without step 5 exactly two of all arguments go wrong")
        self.assertTrue(missed(series=SERIES[:5]), "a series cut short")
        self.assertTrue(missed(series=[SERIES[0] * (1 + 2.0 ** -30)] + SERIES[1:]), "a constant with one wrong digit")


if __name__ == "__main__":
    unittest.main()
