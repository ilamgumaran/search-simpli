"""S9-T6 (the vision's tool T-13, its two makers): `scripts/gen_catalogue.py`.

The script writes the same bytes every time (VT-DATA-01): the digests below are
held for 10,000, 100,000 and a million items and for 500 small catalogues
together. No
engine is run. All names are invented.

`spread()` gives the figures of a catalogue's shape; for the million of the
Report it is run on the file the script wrote:

    python3 -c 'import sys; sys.path.insert(0, "tests")
    from test_gen_catalogue import print_spread; print_spread(sys.argv[1])' FILE
"""

import ast
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import tracemalloc
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "gen_catalogue.py"
sys.path.insert(0, str(SCRIPT.parent))
import gen_catalogue  # noqa: E402

KEPT = {
    10000: ("d115800c40fdfcf83b3500393a93cfc3f79fe4e43d034df3922e6d31135d9f73", 3171442),
    100000: ("dfe55c53b97a8ecedcaa09869c0dbd9792d4b21c395d5d7fbd1d82b4f9ec0fd2", 31829888),
}
MILLION = ("3b888400caf98c8a241a9dfaed7917cd7f351b9c5baa488cdd2c695e226fdf63", 320963161)
SMALL_SEEDS = range(500)
KEPT_SMALL = "08b7f63fc5fb52443ab0db12b00e4b78ee67afed73068ce43b9ccbf644c5097e"

MEMBERS = ["op", "root_id", "path", "title", "text", "values"]
NAMES = ["colour", "size", "brand", "price", "stock", "date", "product"]
WHOLE = ("price", "stock", "date")
ORDER_FIELDS = NAMES[:-1]
TAGS = ("colour", "size", "brand")
LIMIT = 9007199254740991
# The declaration, written out again: a flag or a scale that moves is seen here.
DECLARATION = (
    '{"fields":[{"id":1,"name":"colour","type":"tag","facet":true},'
    '{"id":2,"name":"size","type":"tag","facet":true},'
    '{"id":3,"name":"brand","type":"tag","facet":true,"search":true},'
    '{"id":4,"name":"price","type":"decimal","scale":2,"side":true},'
    '{"id":5,"name":"stock","type":"whole","side":true},'
    '{"id":6,"name":"date","type":"day"},'
    '{"id":7,"name":"product","type":"tag","group":true}]}\n'
).encode("utf-8")
RUDE = ("nazi", "pedo", "rape", "puta", "puto", "porn", "anus", "anal", "peni",
        "vagi", "titi", "kaka", "kike", "niga", "paki", "fag", "fuk", "suka")
SYLLABLES = "(?:(?:br|dr|kl|tr|b|d|f|g|k|l|m|n|p|r|s|t|v|z)(?:ai|oa|a|e|i|o|u)){3}"
NAME = re.compile(SYLLABLES + "(?:rk|ft|lm|sp|ng|lk)")  # a model, a kind, a small title's first word
BRAND = re.compile(SYLLABLES + "(?:rn|sk|lt|mp|x|nd)")
LETTER_SIZES = ("XS", "S", "M", "L", "XL", "XXL", "XXXL")
# Percent of 100,000 items without the value: (lowest, highest) allowed.
MISSING_BOUNDS = {"colour": (5.6, 6.4), "size": (9.6, 10.4), "brand": (2.7, 3.3), "price": (0.8, 1.2),
                  "stock": (4.6, 5.4), "date": (14.5, 15.5), "product": (0.0, 0.0)}


def run(*arguments, script: Path = SCRIPT, hash_seed: str = "1") -> subprocess.CompletedProcess:
    environment = dict(os.environ, PYTHONHASHSEED=hash_seed, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, str(script), *arguments], capture_output=True, text=True,
                          encoding="utf-8", env=environment, timeout=600)


def records_of(lines) -> list:
    """The records below the declaration line."""
    lines = iter(lines)
    next(lines)
    return [json.loads(line) for line in lines]


def spread(records) -> dict:
    """The shape of a catalogue, from a stream of its records."""
    items = 0
    brands, groups, prices = Counter(), Counter(), []
    present = Counter()
    zero_stock = 0
    for one in records:
        items += 1
        values = one["values"]
        present.update(values.keys())
        if "brand" in values:
            brands[values["brand"]] += 1
        if "product" in values:
            groups[values["product"]] += 1
        if "price" in values:
            prices.append(values["price"])
        zero_stock += values.get("stock") == 0
    prices.sort()
    counts = sorted(brands.values(), reverse=True)
    sizes = Counter(groups.values())

    def at(share: int) -> int:
        return prices[min(len(prices) - 1, share * len(prices) // 100)]

    return {
        "items": items,
        "missing_percent": {name: round(100 * (items - present[name]) / items, 2) for name in NAMES},
        "brands": {"with_items": len(counts), "largest": counts[0], "tenth": counts[9],
                   "hundredth": counts[99], "median": counts[len(counts) // 2], "smallest": counts[-1],
                   "share_of_top_10_percent": round(100 * sum(counts[:10]) / sum(counts), 1),
                   "brands_under_100_items": sum(1 for count in counts if count < 100)},
        "price_cents": {"min": prices[0], "p10": at(10), "median": at(50), "p90": at(90), "p99": at(99),
                        "max": prices[-1], "mean": sum(prices) // len(prices)},
        "groups": {"products": len(groups), "smallest": min(sizes), "largest": max(sizes),
                   "of_one": sizes[1],
                   "of_2_to_6": sum(sizes[n] for n in range(2, 7)),
                   "of_7_to_12": sum(sizes[n] for n in range(7, 13)),
                   "of_13_to_24": sum(sizes[n] for n in range(13, 25)),
                   "of_25_to_40": sum(sizes[n] for n in range(25, 41))},
        "stock_zero_percent": round(100 * zero_stock / items, 2),
    }


def print_spread(path: str) -> None:
    with open(path, "rb") as lines:
        next(lines)
        print(json.dumps(spread(json.loads(line) for line in lines), indent=1))


def casefold_pair(words) -> bool:
    return any(a != b and a.casefold() == b.casefold() for a in set(words) for b in set(words))


def column(records, name) -> list:
    return [r["values"][name] for r in records if name in r["values"]]


# What each edge means, written again here and not taken from the script.
EDGES = {
    "ties": lambda rs: all(max(Counter(column(rs, n)).values(), default=0) > 1 for n in ORDER_FIELDS),
    "half_missing": lambda rs: any(len(column(rs, n)) * 2 == len(rs) for n in ORDER_FIELDS),
    "one_value": lambda rs: any(len(column(rs, n)) == len(rs) and len(set(column(rs, n))) == 1
                                for n in ORDER_FIELDS),
    "groups_of_one": lambda rs: len(column(rs, "product")) > 1 and max(Counter(column(rs, "product")).values()) == 1,
    "group_of_40": lambda rs: max(Counter(column(rs, "product")).values()) == 40,
    "no_product": lambda rs: 2 <= sum("product" not in r["values"] for r in rs) < len(rs),
    "price_max": lambda rs: LIMIT in column(rs, "price"),
    "price_min": lambda rs: -LIMIT in column(rs, "price"),
    "price_negative": lambda rs: any(-LIMIT < p < 0 for p in column(rs, "price")),
    "price_zero": lambda rs: 0 in column(rs, "price"),
    "case_tags": lambda rs: any(casefold_pair(column(rs, n)) for n in TAGS),
    "tamil_tag": lambda rs: any("\u0b80" <= c <= "\u0bff" for n in TAGS for v in column(rs, n) for c in v),
    "empty_title": lambda rs: any(r["title"] == "" for r in rs),
}


class Scratch(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.tmp = Path(scratch.name)


class FormChecks(unittest.TestCase):
    def check_form(self, lines: list) -> list:
        """Every line: parses, is written as the script says, has the members
        in order and values of the right kinds. Returns the records."""
        for line in lines:
            self.assertTrue(line.endswith(b"\n") and line.count(b"\n") == 1)
            again = json.dumps(json.loads(line), ensure_ascii=False, separators=(",", ":")) + "\n"
            self.assertEqual(again.encode("utf-8"), line)
        self.assertEqual(lines[0], DECLARATION)
        records = [json.loads(line) for line in lines[1:]]
        for one in records:
            self.assertEqual(list(one), MEMBERS)
            self.assertEqual((one["op"], one["root_id"]), ("put_record", "shop"))
            self.assertIsInstance(one["title"], str)
            self.assertIsInstance(one["text"], str)
            values = one["values"]
            self.assertEqual(list(values), [n for n in NAMES if n in values])
            for name, value in values.items():
                self.assertIs(type(value), int if name in WHOLE else str, f"{one['path']}: {name}")
                if name in WHOLE:
                    self.assertTrue(-LIMIT <= value <= LIMIT)
        paths = [one["path"] for one in records]
        self.assertEqual(len(set(paths)), len(paths), "a path twice")
        return records


class SameBytesTests(Scratch):
    def test_vt_data_01_ten_thousand_items_twice(self) -> None:
        files = []
        for number, hash_seed in (("1", "1"), ("2", "2")):
            out = self.tmp / f"cat-{number}.jsonl"
            done = run("--items", "10000", "--out", str(out), hash_seed=hash_seed)
            self.assertEqual(done.returncode, 0, done.stderr)
            files.append(out.read_bytes())
        self.assertEqual(files[0], files[1], "the second run wrote other bytes")
        self.assertEqual((hashlib.sha256(files[0]).hexdigest(), len(files[0])), KEPT[10000])
        done = run("--items", "10000", "--digest")
        self.assertEqual(json.loads(done.stdout), {"sha256": KEPT[10000][0], "bytes": KEPT[10000][1]})

    def test_the_default_is_ten_thousand_items_of_the_default_seed(self) -> None:
        done = run("--digest")
        self.assertEqual(json.loads(done.stdout)["sha256"], KEPT[10000][0], done.stderr)
        self.assertNotEqual(run("--digest", "--seed", "1").stdout, done.stdout)

    def test_a_hundred_thousand_items(self) -> None:
        self.assertEqual(gen_catalogue.digest_of(gen_catalogue.catalogue(100000)), KEPT[100000])

    def test_a_million_items(self) -> None:
        self.assertEqual(gen_catalogue.digest_of(gen_catalogue.catalogue(1000000)), MILLION)

    def test_the_lines_are_handed_out_one_at_a_time(self) -> None:
        """30,000 items are over 9 MB of lines; the maker's own lists of brands
        and words are far below 4 MB."""
        tracemalloc.start()
        self.addCleanup(tracemalloc.stop)
        size = sum(len(line) for line in gen_catalogue.catalogue(30000))
        peak = tracemalloc.get_traced_memory()[1]
        self.assertGreater(size, 9000000)
        self.assertLess(peak, 4000000, "the lines are held")

    def test_a_smaller_catalogue_is_the_start_of_a_larger(self) -> None:
        small = list(gen_catalogue.catalogue(1003))
        large = list(gen_catalogue.catalogue(2000))
        self.assertEqual(len(small), 1004)
        self.assertEqual(small, large[:1004])

    def test_the_small_catalogues(self) -> None:
        together = hashlib.sha256()
        for seed in SMALL_SEEDS:
            together.update(b"".join(gen_catalogue.small_catalogue(seed)))
        self.assertEqual(together.hexdigest(), KEPT_SMALL)
        out = self.tmp / "small.jsonl"
        self.assertEqual(run("--small", "7", "--out", str(out), hash_seed="2").returncode, 0)
        self.assertEqual(out.read_bytes(), b"".join(gen_catalogue.small_catalogue(7)))

    def test_a_run_that_differs_the_second_time_is_caught(self) -> None:
        """The planted fault: a copy whose draws depend on the process."""
        source = SCRIPT.read_text(encoding="utf-8")
        line = "self.bits = random.Random(seed).getrandbits"
        self.assertEqual(source.count(line), 1, "the line the fault is planted in has moved")
        faulty = self.tmp / "gen_catalogue_faulty.py"
        faulty.write_text(source.replace(line, "self.bits = random.Random(seed + __import__('os').getpid())"
                                               ".getrandbits"), encoding="utf-8")
        first, second = (run("--items", "100", "--digest", script=faulty) for _ in range(2))
        self.assertEqual((first.returncode, second.returncode), (0, 0), first.stderr + second.stderr)
        self.assertNotEqual(first.stdout, second.stdout)

    def test_no_fraction_in_the_script(self) -> None:
        """No floating-point number, no true division, and no draw but whole bits."""
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant):
                self.assertNotIsInstance(node.value, float, f"line {node.lineno}")
            if isinstance(node, (ast.BinOp, ast.AugAssign)):
                self.assertNotIsInstance(node.op, ast.Div, f"line {node.lineno}")
            if isinstance(node, ast.Import):
                self.assertFalse({a.name for a in node.names} & {"math", "time", "datetime"})
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Call):
                if getattr(node.value.func, "attr", "") == "Random":
                    self.assertEqual(node.attr, "getrandbits")


class LargeCatalogueTests(FormChecks):
    @classmethod
    def setUpClass(cls) -> None:
        cls.lines = list(gen_catalogue.catalogue(100000))
        cls.records = records_of(cls.lines)
        cls.spread = spread(cls.records)

    def test_every_line(self) -> None:
        self.assertEqual(len(self.check_form(self.lines)), 100000)

    def test_groups_hold_one_to_forty_variants(self) -> None:
        groups = {}
        for one in self.records:
            groups.setdefault(one["values"]["product"], []).append(one["title"])
        sizes = Counter(len(titles) for titles in groups.values())
        self.assertEqual(sorted(sizes), list(range(1, 41)))
        for titles in groups.values():
            self.assertEqual(len(set(titles)), len(titles), "two variants of one colour and size")

    def test_each_missing_rate_is_within_its_bounds(self) -> None:
        for name, (low, high) in MISSING_BOUNDS.items():
            share = self.spread["missing_percent"][name]
            self.assertTrue(low <= share <= high, f"{name}: {share} % missing")

    def test_a_few_brands_are_large_and_many_are_small(self) -> None:
        brands = self.spread["brands"]
        self.assertGreater(brands["largest"], 5000)
        self.assertLess(brands["median"], 30)
        self.assertGreater(brands["with_items"], 2000)
        self.assertGreater(brands["share_of_top_10_percent"], 25)

    def test_prices_are_skewed_and_stock_runs_out(self) -> None:
        price = self.spread["price_cents"]
        self.assertGreater(price["min"], 0)
        self.assertGreater(price["mean"], 2 * price["median"])
        self.assertTrue(12.5 < self.spread["stock_zero_percent"] < 16)

    def test_dates_lie_in_their_span_more_of_them_late(self) -> None:
        dates = column(self.records, "date")
        self.assertTrue(20800 - 1826 < min(dates) and max(dates) <= 20800)
        late = sum(date > 20800 - 913 for date in dates)
        self.assertGreater(late, len(dates) - late)

    def test_some_variants_are_dearer(self) -> None:
        prices = {}
        for one in self.records:
            prices.setdefault(one["values"]["product"], []).append(one["values"].get("price"))
        variants = dearer = 0
        for of_one in prices.values():
            held = [price for price in of_one if price is not None]
            if len(of_one) > 1 and held:
                variants += len(held)
                dearer += sum(price > min(held) for price in held)
        self.assertTrue(10 * variants < 100 * dearer < 20 * variants, f"{dearer} of {variants}")

    def test_both_size_systems_are_there(self) -> None:
        sizes = set(column(self.records, "size"))
        self.assertEqual(sizes, set(LETTER_SIZES) | {str(number) for number in range(36, 48)})

    def test_a_text_has_6_to_24_words(self) -> None:
        lengths = {len(one["text"].split(" ")) for one in self.records}
        self.assertEqual((min(lengths), max(lengths)), (6, 24))

    def test_made_names_are_long_and_hold_no_rude_piece(self) -> None:
        self.assertEqual(gen_catalogue.RUDE_PIECES, RUDE)
        kinds, models = set(), set()
        for one in self.records:
            kind, model, brand = one["title"].split(",")[0].split(" ")
            kinds.add(kind.lower())
            models.add(model.lower())
            self.assertRegex(brand.lower(), rf"\A{BRAND.pattern}\Z")
            lower = f"{one['title']} {one['text']} {one['values'].get('brand', '')}".lower()
            self.assertFalse([piece for piece in RUDE if piece in lower], one["path"])
        self.assertEqual(len(kinds), 40)
        for word in kinds | models:
            self.assertRegex(word, rf"\A{NAME.pattern}\Z")


class SmallCatalogueTests(FormChecks):
    @classmethod
    def setUpClass(cls) -> None:
        cls.all = {seed: gen_catalogue.small_catalogue(seed) for seed in SMALL_SEEDS}

    def test_form_size_and_groups(self) -> None:
        for seed, lines in self.all.items():
            records = self.check_form(lines)
            self.assertTrue(16 <= len(records) <= 200, f"seed {seed}: {len(records)} items")
            self.assertLessEqual(max(Counter(column(records, "product")).values()), 40, f"seed {seed}")

    def test_made_names_are_long_and_hold_no_rude_piece(self) -> None:
        for seed, lines in self.all.items():
            for one in records_of(lines):
                brand = one["values"].get("brand", "")
                if one["title"]:
                    self.assertRegex(one["title"].split(" ")[0].lower(), rf"\A{NAME.pattern}\Z")
                lower = f"{one['title']} {one['text']} {brand}".lower()
                self.assertFalse([piece for piece in RUDE if piece in lower], f"seed {seed} {one['path']}")

    def test_the_items_of_a_product_do_not_stand_together(self) -> None:
        able = split = 0
        for lines in self.all.values():
            products = column(records_of(lines), "product")
            held = Counter(products)
            if len(held) > 1 and max(held.values()) > 1:
                runs = 1 + sum(a != b for a, b in zip(products, products[1:]))
                able += 1
                split += runs > len(held)
        self.assertGreater(able, 300)
        self.assertGreater(10 * split, 9 * able, f"{split} of {able}")

    def test_every_edge_is_made_and_named_as_it_is(self) -> None:
        self.assertEqual(list(gen_catalogue.SMALL_EDGES), list(EDGES))
        made = Counter()
        for seed, lines in self.all.items():
            records = records_of(lines)
            found = [name for name, holds in EDGES.items() if holds(records)]
            self.assertEqual(gen_catalogue.edges_of(records), found, f"seed {seed}")
            made.update(found)
        for name in EDGES:
            self.assertGreaterEqual(made[name], 40, f"{name}: {made[name]} of 500 seeds")

    def test_edges_are_printed(self) -> None:
        done = run("--small", "3", "--edges")
        self.assertEqual(done.returncode, 0, done.stderr)
        records = records_of(self.all[3])
        self.assertEqual(done.stdout.split(), [name for name, holds in EDGES.items() if holds(records)])


class CommandTests(Scratch):
    def test_out_never_writes_over_what_is_there(self) -> None:
        there = self.tmp / "there.jsonl"
        there.write_bytes(b"kept")
        link = self.tmp / "link.jsonl"
        link.symlink_to(self.tmp / "nowhere")
        for path in (there, link, self.tmp):
            for arguments in (["--items", "3"], ["--small", "1"]):
                done = run(*arguments, "--out", str(path))
                self.assertEqual(done.returncode, 2, f"{path.name}: {done.stderr}")
        self.assertEqual(there.read_bytes(), b"kept")
        self.assertFalse((self.tmp / "nowhere").exists())

    def test_arguments_that_are_refused(self) -> None:
        for arguments in ([], ["--edges"], ["--small", "1", "--items", "5", "--digest"],
                          ["--small", "1", "--seed", "5", "--digest"], ["--items", "-1", "--digest"],
                          ["--seed", "-1", "--digest"], ["--small", "-1", "--digest"],
                          ["--digest", "--edges"]):
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                try:
                    code = gen_catalogue.main(arguments)
                except SystemExit as stop:
                    code = stop.code
            self.assertEqual(code, 2, arguments)

    def test_a_refused_count_leaves_no_file(self) -> None:
        out = self.tmp / "none.jsonl"
        self.assertEqual(run("--items", "-1", "--out", str(out)).returncode, 2)
        self.assertFalse(out.exists())

    def test_no_item_is_the_declaration_alone(self) -> None:
        self.assertEqual(len(list(gen_catalogue.catalogue(0))), 1)


if __name__ == "__main__":
    unittest.main()
