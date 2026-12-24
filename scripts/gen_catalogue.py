#!/usr/bin/env python3
"""Write an invented shop's catalogue, the same bytes every time (S9-T6).

The vision's tool T-13, its two makers. No shop's catalogue is in the project
and every step of commerce is measured on one (D-CAT). The script writes text
only: it runs no engine and builds no index. Every spread below is a guess
until a shop shows one.

The file is JSON lines: UTF-8, no spaces beyond JSON's own, each line ended by
one line feed. Line 1 is the declaration of the fields. Every other line is one
record with the members `op` ("put_record"), `root_id`, `path`, `title`,
`text` and `values`, in that order; the members of `values` stand in the order
of the declaration.

Where the design (docs/vision/design/commerce.md) does not say enough, the
plainer reading is taken:

- Line 1 is the declaration object itself, `{"fields":[...]}`, as "The
  declaration" shows it, not wrapped in a change with an `op` of its own.
- A missing value is a member left out of `values`; `null` is never written.
- The flags are those of the design's example for its four fields (price
  `side`, brand `facet` and `search`, size `facet`, product `group`); colour
  is a `facet` like size; date has none. Stock is `side` as price is: the task
  D4 keeps prices and stock in a file of their own (VD-56 asks the maintainer;
  if it falls, both flags fall together).

ONE VALUE FOR EACH NAME (VQ-113). The design's example gives a record several
sizes (`many`). This maker does not: a variant is one record with one size and
one colour, and the variants of a product share the value of `product`.

The same arguments give the same bytes on any machine and any Python from 3.9:
the only source of chance is `random.Random(seed).getrandbits`, and all
arithmetic is on whole numbers.

Three things that a reader of the figures must know. A missing value is drawn
for each item by itself, so the variants of one product differ in what they
lack. A title of the large catalogue names the brand, colour and size even
where the value is missing, so a search for a brand's name finds more than its
filter counts. A write that stops part way (a full disk) leaves a partial file:
compare the digest.

Made words that stand as names (brands, models, kinds of product, the first
word of a small title) have three syllables and an ending, so that none is a
short real name; the words of the texts have one to three syllables. A made
word that holds one of RUDE_PIECES is drawn again.

A catalogue of N items is, byte for byte, the first N records of every larger
one with the same seed (the last product may be cut short).

Usage:
    python3 scripts/gen_catalogue.py [--items N] [--seed N] (--digest | --out NEW)
    python3 scripts/gen_catalogue.py --small SEED (--digest | --out NEW | --edges)
`--out` writes a new file and never over one that is there.
"""
import argparse
import hashlib
import json
import random
import sys
from bisect import bisect_right

# --- the numbers of the large catalogue --------------------------------------

SEED = 20261224
ITEMS = 10000
ROOT_ID = "shop"
# Days since 1970-01-01: the dates lie in the DATE_SPAN days up to DATE_LAST,
# more of them near the end (the later of two even draws).
DATE_LAST = 20800
DATE_SPAN = 1826
BRANDS = 4000
# Brand number r (from 1) is drawn with weight BRAND_TOP // r: a few brands with
# very many items and many with few.
BRAND_TOP = 1000000
# Variants of one product: (percent of products, fewest, most).
GROUP_SIZES = ((45, 1, 1), (30, 2, 6), (18, 7, 12), (6, 13, 24), (1, 25, 40))
# Percent of items without the value, drawn for each item by itself. Every item
# has a `product`.
MISSING_PERCENT = {"colour": 6, "size": 10, "brand": 3, "price": 1, "stock": 5, "date": 15, "product": 0}
# The price of a product, in cents: (percent of products, lowest, highest).
PRICE_BANDS = ((30, 200, 1999), (40, 2000, 7999), (20, 8000, 24999), (8, 25000, 99999), (2, 100000, 999999))
PRICE_ENDS_IN_99_PERCENT = 70
VARIANT_DEARER_PERCENT = 15  # this share of variants costs a tenth more
# The stock of an item: (percent of items, fewest, most).
STOCK_BANDS = ((15, 0, 0), (60, 1, 20), (20, 21, 200), (5, 201, 2000))
# Made words in the texts; word number r has weight WORD_TOP // r.
VOCABULARY = 3000
WORD_TOP = 100000
TEXT_WORDS = (6, 24)  # fewest and most words of a product's text
KINDS = 40  # made words for kinds of product ("boot", "coat"), each with a size system
SIZE_SYSTEMS = (
    ("36", "37", "38", "39", "40", "41", "42", "43", "44", "45", "46", "47"),
    ("XS", "S", "M", "L", "XL", "XXL", "XXXL"),
)
# Colour number r (from 1) has weight COLOUR_TOP // (r + 2).
COLOURS = ("black", "white", "blue", "grey", "red", "green", "brown", "beige",
           "navy", "pink", "yellow", "orange", "purple", "olive", "teal", "maroon")
COLOUR_TOP = 1000

# --- the numbers of the small catalogues -------------------------------------

SMALL_MOST = 200
SMALL_FEWEST = 16  # so that a seed asked for `ties` has them beside the planted values
# Each edge is asked of a seed by itself, with this percent. `ties`: an order may
# use price, stock and date only (SPEC-PLAN-16); the three tags tie as well,
# which asks more and not less.
SMALL_EDGES = {
    "ties": 50,  # every one of colour, size, brand, price, stock, date has a value twice
    "half_missing": 25,  # one of those fields is missing in exactly half the items
    "one_value": 20,  # one of those fields has one value for all items
    "groups_of_one": 15,  # every product has one item
    "group_of_40": 25,
    "no_product": 25,  # at least two items, not all, have no `product` (SPEC-PLAN-17: in no group)
    "price_max": 20,  # 2^53 - 1
    "price_min": 20,  # -(2^53 - 1)
    "price_negative": 25,  # below zero, not the lowest
    "price_zero": 25,
    "case_tags": 25,  # two tags of one field that differ only in case
    "tamil_tag": 25,
    "empty_title": 25,
}
SMALL_MISSING_PERCENT = 5  # beside `half_missing`
PRICE_LIMIT = 2 ** 53 - 1

# --- the fields ---------------------------------------------------------------

DECLARATION = {"fields": [
    {"id": 1, "name": "colour", "type": "tag", "facet": True},
    {"id": 2, "name": "size", "type": "tag", "facet": True},
    {"id": 3, "name": "brand", "type": "tag", "facet": True, "search": True},
    {"id": 4, "name": "price", "type": "decimal", "scale": 2, "side": True},
    {"id": 5, "name": "stock", "type": "whole", "side": True},
    {"id": 6, "name": "date", "type": "day"},
    {"id": 7, "name": "product", "type": "tag", "group": True},
]}
NAMES = tuple(field["name"] for field in DECLARATION["fields"])
ORDER_FIELDS = NAMES[:-1]  # all but `product`, the group
TAG_FIELDS = ("colour", "size", "brand")

ONSETS = ("b", "d", "f", "g", "k", "l", "m", "n", "p", "r", "s", "t", "v", "z", "br", "dr", "kl", "tr")
VOWELS = ("a", "e", "i", "o", "u", "ai", "oa")
BRAND_ENDS = ("rn", "sk", "lt", "mp", "x", "nd")
NAME_ENDS = ("rk", "ft", "lm", "sp", "ng", "lk")  # models, kinds, small titles
RUDE_PIECES = ("nazi", "pedo", "rape", "puta", "puto", "porn", "anus", "anal", "peni",
               "vagi", "titi", "kaka", "kike", "niga", "paki", "fag", "fuk", "suka")
TAMIL_CONSONANTS = "கசடதபறமயரலவழளனண"
TAMIL_SIGNS = ("", "ா", "ி", "ீ", "ு", "ூ", "ெ", "ே", "ொ", "ோ")


class Draw:
    """Whole-number draws from one seed."""

    def __init__(self, seed: int):
        self.bits = random.Random(seed).getrandbits

    def below(self, n: int) -> int:
        """0 to n - 1, each as likely (bits are drawn again when over)."""
        width = n.bit_length()
        value = self.bits(width)
        while value >= n:
            value = self.bits(width)
        return value

    def between(self, low: int, high: int) -> int:
        return low + self.below(high - low + 1)

    def percent(self, share: int) -> bool:
        return self.below(100) < share

    def band(self, bands: tuple) -> int:
        """A number from bands of (percent, lowest, highest)."""
        at = self.below(100)
        for share, low, high in bands:
            if at < share:
                break
            at -= share
        return self.between(low, high)

    def shuffled(self, items) -> list:
        out = list(items)
        for last in range(len(out) - 1, 0, -1):
            other = self.below(last + 1)
            out[last], out[other] = out[other], out[last]
        return out


class Weighted:
    """Draws from a list by whole-number weights."""

    def __init__(self, items, weights):
        self.items = list(items)
        self.sums = []
        total = 0
        for weight in weights:
            total += weight
            self.sums.append(total)

    def pick(self, draw: Draw):
        return self.items[bisect_right(self.sums, draw.below(self.sums[-1]))]


def refused(word: str) -> bool:
    return any(piece in word for piece in RUDE_PIECES)


def made_word(draw: Draw, syllables: int, end: str = "") -> str:
    while True:
        word = "".join(ONSETS[draw.below(len(ONSETS))] + VOWELS[draw.below(len(VOWELS))]
                       for _ in range(syllables)) + end
        if not refused(word):
            return word


def made_words(draw: Draw, count: int, make) -> list:
    """`count` different words, in the order they were drawn."""
    words, seen = [], set()
    while len(words) < count:
        word = make(draw)
        if word not in seen:
            seen.add(word)
            words.append(word)
    return words


def brand_name(draw: Draw) -> str:
    return made_word(draw, 3, BRAND_ENDS[draw.below(len(BRAND_ENDS))]).capitalize()


def name_word(draw: Draw) -> str:
    """A model, a kind of product or the first word of a small title."""
    return made_word(draw, 3, NAME_ENDS[draw.below(len(NAME_ENDS))])


def plain_word(draw: Draw) -> str:
    return made_word(draw, draw.between(1, 3))


def line_of(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def record(number: int, title: str, text: str, values: dict) -> dict:
    """Record `number` (from 1); `values` holds every field, None for missing."""
    return {"op": "put_record", "root_id": ROOT_ID, "path": f"p/{number}", "title": title, "text": text,
            "values": {name: values[name] for name in NAMES if values[name] is not None}}


def catalogue(items: int = ITEMS, seed: int = SEED):
    """The lines of the large catalogue, one at a time."""
    if items < 0 or seed < 0:
        raise ValueError("no negative count and no negative seed")
    return _catalogue(items, Draw(seed))


def _catalogue(items: int, draw: Draw):
    yield line_of(DECLARATION)
    brands = Weighted(made_words(draw, BRANDS, brand_name),
                      [BRAND_TOP // rank for rank in range(1, BRANDS + 1)])
    words = Weighted(made_words(draw, VOCABULARY, plain_word),
                     [WORD_TOP // rank for rank in range(1, VOCABULARY + 1)])
    kinds = [(kind, SIZE_SYSTEMS[number % len(SIZE_SYSTEMS)]) for number, kind in
             enumerate(made_words(draw, KINDS, name_word))]
    colour_weights = Weighted(range(len(COLOURS)), [COLOUR_TOP // (rank + 2) for rank in range(1, len(COLOURS) + 1)])
    number = product = 0
    while number < items:
        product += 1
        group = draw.band(GROUP_SIZES)
        brand = brands.pick(draw)
        kind, sizes = kinds[draw.below(KINDS)]
        model = name_word(draw).capitalize()
        text = " ".join(words.pick(draw) for _ in range(draw.between(*TEXT_WORDS)))
        price = draw.band(PRICE_BANDS)
        if draw.percent(PRICE_ENDS_IN_99_PERCENT):
            price = price - price % 100 + 99
        date = DATE_LAST - DATE_SPAN + 1 + max(draw.below(DATE_SPAN), draw.below(DATE_SPAN))
        # The variants are `used` sizes in `len(colours)` colours, no pair twice.
        used = draw.between((group + len(COLOURS) - 1) // len(COLOURS), min(group, len(sizes)))
        start = draw.below(len(sizes) - used + 1)
        colours = []
        while len(colours) < (group + used - 1) // used:
            colour = colour_weights.pick(draw)
            if colour not in colours:
                colours.append(colour)
        for variant in range(group):
            if number == items:
                return
            number += 1
            colour = COLOURS[colours[variant // used]]
            size = sizes[start + variant % used]
            values = {"colour": colour, "size": size, "brand": brand,
                      "price": price * 11 // 10 if draw.percent(VARIANT_DEARER_PERCENT) else price,
                      "stock": draw.band(STOCK_BANDS), "date": date, "product": str(product)}
            for name in ORDER_FIELDS:
                if draw.percent(MISSING_PERCENT[name]):
                    values[name] = None
            yield line_of(record(number, f"{kind.capitalize()} {model} {brand}, {colour}, {size}", text, values))


def small_records(seed: int) -> list:
    """The records of one small catalogue, without the declaration."""
    if seed < 0:
        raise ValueError("no negative seed")
    draw = Draw(seed)
    wanted = {name for name, share in SMALL_EDGES.items() if draw.percent(share)}
    if {"group_of_40", "groups_of_one"} <= wanted:
        wanted.discard("group_of_40" if draw.percent(50) else "groups_of_one")
    if "group_of_40" in wanted:
        # 42: two items beside the forty for `no_product`.
        count = draw.between(42 if "no_product" in wanted else 40, SMALL_MOST)
    else:
        count = draw.between(SMALL_FEWEST, 40 if draw.percent(50) else SMALL_MOST)
    if "half_missing" in wanted:
        count -= count % 2

    products = []
    if "group_of_40" in wanted:
        products += [1] * 40
    group = len(set(products))
    while len(products) < count:
        group += 1
        size = 1 if "groups_of_one" in wanted else draw.between(1, 6)
        products += [group] * min(size, count - len(products))
    products = draw.shuffled(products)

    # With `ties` a field draws from two or three values, else from many.
    few = "ties" in wanted
    how_many = draw.between(2, 3)
    pools = {
        "colour": draw.shuffled(COLOURS)[:how_many if few else len(COLOURS)],
        "size": draw.shuffled(SIZE_SYSTEMS[0] + SIZE_SYSTEMS[1])[:how_many if few else 19],
        "brand": made_words(draw, how_many if few else 30, brand_name),
        "price": [draw.between(100, 99999) for _ in range(how_many if few else 1000)],
        "stock": list(range(how_many if few else 10000)),
        "date": [DATE_LAST - draw.below(DATE_SPAN) for _ in range(how_many if few else 1000)],
    }
    items = []
    for index in range(count):
        values = {name: pools[name][draw.below(len(pools[name]))] for name in ORDER_FIELDS}
        values["product"] = str(products[index])
        for name in ORDER_FIELDS:
            if draw.percent(SMALL_MISSING_PERCENT):
                values[name] = None
        items.append(values)

    # Planted values: each field takes its items from the front of `order`, and
    # they are never made missing afterwards.
    order = draw.shuffled(range(count))
    planted = {name: {} for name in ORDER_FIELDS}

    def plant(name: str, value) -> None:
        planted[name][order[len(planted[name])]] = value

    for edge, value in (("price_max", PRICE_LIMIT), ("price_min", -PRICE_LIMIT),
                        ("price_negative", -draw.between(1, 100000)), ("price_zero", 0)):
        if edge in wanted:
            plant("price", value)
    if "case_tags" in wanted:
        name = ("colour", "brand")[draw.below(2)]
        word = pools[name][0]
        plant(name, word.lower())
        plant(name, word.upper())
    if "tamil_tag" in wanted:
        name = ("colour", "brand")[draw.below(2)]
        plant(name, "".join(TAMIL_CONSONANTS[draw.below(len(TAMIL_CONSONANTS))]
                            + TAMIL_SIGNS[draw.below(len(TAMIL_SIGNS))] for _ in range(draw.between(2, 4))))

    one = None
    if "one_value" in wanted:
        free = [name for name in ORDER_FIELDS if not planted[name]]
        one = free[draw.below(len(free))]
        value = pools[one][draw.below(len(pools[one]))]
        for values in items:
            values[one] = value
    for name in ORDER_FIELDS:
        for index, value in planted[name].items():
            items[index][name] = value
    if "half_missing" in wanted:
        free = [name for name in ORDER_FIELDS if name != one]
        name = free[draw.below(len(free))]
        for index, values in enumerate(items):
            if values[name] is None:
                values[name] = pools[name][draw.below(len(pools[name]))]
        others = [index for index in order if index not in planted[name]]
        for index in draw.shuffled(others)[:count // 2]:
            items[index][name] = None

    if "no_product" in wanted:
        # Never one of the forty (the items of product "1").
        free = [index for index in range(count)
                if "group_of_40" not in wanted or items[index]["product"] != "1"]
        without = draw.between(2, max(2, len(free) // 4))
        for index in draw.shuffled(free)[:without]:
            items[index]["product"] = None

    empty = set()
    if "empty_title" in wanted:
        empty = set(draw.shuffled(range(count))[:draw.between(1, 3)])
    out = []
    for index, values in enumerate(items):
        title = " ".join([name_word(draw).capitalize()]
                         + [values[name] for name in ("brand", "colour", "size") if values[name] is not None])
        text = " ".join(made_word(draw, 1 + draw.below(2)) for _ in range(draw.between(1, 8)))
        out.append(record(index + 1, "" if index in empty else title, text, values))
    return out


def small_catalogue(seed: int):
    """The lines of one small catalogue."""
    records = small_records(seed)
    return [line_of(DECLARATION)] + [line_of(one) for one in records]


def edges_of(records: list) -> list:
    """The names of the edges that stand in these records, in the order of
    SMALL_EDGES: read from the records, so an edge that came by chance is
    named too."""
    count = len(records)
    columns = {name: [one["values"][name] for one in records if name in one["values"]] for name in NAMES}
    groups = {}
    for product in columns["product"]:
        groups[product] = groups.get(product, 0) + 1
    prices = columns["price"]

    def in_case_only(words: list) -> bool:
        different = set(words)
        return len({word.casefold() for word in different}) < len(different)

    found = {
        "ties": all(len(set(columns[name])) < len(columns[name]) for name in ORDER_FIELDS),
        "half_missing": count > 0 and any(2 * len(columns[name]) == count for name in ORDER_FIELDS),
        "one_value": count > 1 and any(len(columns[name]) == count and len(set(columns[name])) == 1
                                       for name in ORDER_FIELDS),
        "groups_of_one": len(columns["product"]) > 1 and len(groups) == len(columns["product"]),
        "group_of_40": 40 in groups.values(),
        "no_product": 2 <= count - len(columns["product"]) < count,
        "price_max": PRICE_LIMIT in prices,
        "price_min": -PRICE_LIMIT in prices,
        "price_negative": any(-PRICE_LIMIT < price < 0 for price in prices),
        "price_zero": 0 in prices,
        "case_tags": any(in_case_only(columns[name]) for name in TAG_FIELDS),
        "tamil_tag": any("\u0b80" <= ch <= "\u0bff" for name in TAG_FIELDS for word in columns[name] for ch in word),
        "empty_title": any(one["title"] == "" for one in records),
    }
    return [name for name in SMALL_EDGES if found[name]]


def digest_of(lines) -> tuple:
    """(SHA-256 in hexadecimal, number of bytes) of the lines."""
    digest, size = hashlib.sha256(), 0
    for line in lines:
        digest.update(line)
        size += len(line)
    return digest.hexdigest(), size


def write_new(path: str, lines) -> None:
    """Write a new file; FileExistsError if anything is there."""
    with open(path, "xb") as out:
        for line in lines:
            out.write(line)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Write an invented shop's catalogue.")
    parser.add_argument("--items", type=int, help=f"records of the large catalogue (default {ITEMS})")
    parser.add_argument("--seed", type=int, help=f"of the large catalogue (default {SEED})")
    parser.add_argument("--small", type=int, metavar="SEED", help="a small catalogue of edges instead")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--digest", action="store_true", help="print SHA-256 and bytes, write no file")
    action.add_argument("--out", metavar="NEW", help="write this new file")
    action.add_argument("--edges", action="store_true", help="print the edges of --small SEED")
    args = parser.parse_args(argv)
    if args.small is None and args.edges:
        parser.error("--edges goes with --small")
    if args.small is not None and (args.items is not None or args.seed is not None):
        parser.error("--small takes its own seed and count: no --items, no --seed")
    try:
        if args.edges:
            print("\n".join(edges_of(small_records(args.small))))
            return 0
        if args.small is not None:
            lines = small_catalogue(args.small)
        else:
            lines = catalogue(ITEMS if args.items is None else args.items, SEED if args.seed is None else args.seed)
        if args.digest:
            sha256, size = digest_of(lines)
            print(json.dumps({"sha256": sha256, "bytes": size}))
        else:
            write_new(args.out, lines)
    except (ValueError, OSError) as refusal:
        print(f"gen_catalogue: {refusal}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
