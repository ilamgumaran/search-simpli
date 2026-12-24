"""S9-T7 (the vision's tool T-13, its third part): `scripts/plain_walk.py`.

The walk's own tests: a small catalogue written by hand, with each expected
answer worked out by hand from the text of the specification, and four planted
faults. All names are invented.

The comparison (part B): the same records and the same plan go to the walk and
to the specification's model (docs/vision/spec/reference/model.py), and their
hits, pages, shown groups, counts and refusals must be the same. The suite runs
the first SEEDS small catalogues; the run of 10,000 is

    python3 -c 'import sys; sys.path.insert(0, "tests")
    from test_plain_walk import print_comparison; print_comparison(0, 10000)'
"""

import ast
import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "plain_walk.py"
sys.path.insert(0, str(SCRIPT.parent))
import gen_catalogue  # noqa: E402
import plain_walk  # noqa: E402

LIMIT = 9007199254740991
DECLARATION = {"fields": [
    {"id": 1, "name": "brand", "type": "tag", "facet": True},
    {"id": 2, "name": "price", "type": "decimal", "scale": 2, "side": True},
    {"id": 3, "name": "stock", "type": "whole"},
    {"id": 4, "name": "date", "type": "day"},
    {"id": 5, "name": "seen", "type": "instant"},
    {"id": 6, "name": "new", "type": "yes_no"},
    {"id": 7, "name": "product", "type": "tag", "group": True},
]}


def record(path: str, **values) -> dict:
    return {"op": "put_record", "root_id": "shop", "path": path, "title": "", "text": "", "values": values}


RECORDS = [
    record("p/5", brand="அம்", price=500, stock=3, date=10, product="y"),
    record("p/3", price=900, new=True),
    record("p/1", brand="Aba", price=500, stock=3, date=10, seen=1000, new=True, product="x"),
    record("p/4", brand="", stock=3, date=9),
    record("p/10", brand="aba", price=500, stock=0, date=12, new=False, product="x"),
    record("p/2", brand="Bo", price=-5, stock=7, seen=5, product="y"),
]
BY_KEY = ["p/1", "p/10", "p/2", "p/3", "p/4", "p/5"]  # by bytes: "p/10" before "p/2"


def plan(**more) -> dict:
    out = {"scoring": "bm25-w1", "collection": "shop", "fields_version": 1, "analyzer": "analyzer-v2",
           "cutter": "record-v1", "k": 1000}
    out.update(more)
    return out


def only(name: str, op: str, to) -> dict:
    return plan(filters=[{"value": name, "op": op, "to": to}])


def by(name: str, direction: str = None) -> dict:
    entry = {"by": "value", "name": name}
    if direction:
        entry["direction"] = direction
    return entry


def ask(one: dict) -> dict:
    return plain_walk.answer(DECLARATION, RECORDS, one)


def facet(name: str, counted: str = "documents", most: int = 1000, **more) -> dict:
    out = {"value": name, "most": most, "counted": counted, "adds_up": True}
    out.update(more)
    return out


def rows(one: dict) -> list:
    return ask(plan(facets=[one]))["facets"][0]["rows"]


def as_lines(declaration: dict, records: list) -> bytes:
    return b"".join(gen_catalogue.line_of(one) for one in [declaration] + records)


def pages(declaration: dict, records: list, one: dict, most: int = 1000) -> list:
    """The answers of the plan's pages, each asked with the cursor before it."""
    out = []
    after = None
    while len(out) < most:
        answer = plain_walk.answer(declaration, records, dict(one, after=after))
        out.append(answer)
        after = answer["cursor"]
        if after is None:
            break
    return out


class FilterTests(unittest.TestCase):
    def check(self, cases: list) -> None:
        for name, op, to, expected in cases:
            self.assertEqual(ask(only(name, op, to))["hits"], expected, f"{name} {op} {to!r}")

    def test_no_filter_gives_every_document_by_its_key(self) -> None:
        self.assertEqual(ask(plan())["hits"], BY_KEY)

    def test_tags(self) -> None:
        self.check([
            ("brand", "is", "Aba", ["p/1"]),
            ("brand", "is", "", ["p/4"]),
            ("brand", "in", ["aba", "", "none"], ["p/10", "p/4"]),
            ("brand", "not_in", ["Aba", "aba"], ["p/2", "p/4", "p/5"]),
            ("brand", "starts_with", "A", ["p/1"]),
            ("brand", "starts_with", "a", ["p/10"]),
            ("brand", "starts_with", "அ", ["p/5"]),
            ("brand", "exists", True, ["p/1", "p/10", "p/2", "p/4", "p/5"]),
            ("brand", "exists", False, ["p/3"]),
        ])

    def test_numbers_of_each_kind(self) -> None:
        self.check([
            ("price", "below", 500, ["p/2"]),
            ("price", "above", 500, ["p/3"]),
            ("price", "at_most", 500, ["p/1", "p/10", "p/2", "p/5"]),
            ("price", "at_least", 500, ["p/1", "p/10", "p/3", "p/5"]),
            ("price", "is", 500, ["p/1", "p/10", "p/5"]),
            ("price", "in", [-5, 900], ["p/2", "p/3"]),
            ("price", "not_in", [500], ["p/2", "p/3"]),
            ("price", "exists", False, ["p/4"]),
            ("stock", "is", 0, ["p/10"]),
            ("stock", "below", 3, ["p/10"]),
            ("date", "below", 10, ["p/4"]),
            ("date", "at_least", 10, ["p/1", "p/10", "p/5"]),
            ("seen", "above", 5, ["p/1"]),
            ("seen", "at_least", 5, ["p/1", "p/2"]),
            ("price", "at_least", -LIMIT, ["p/1", "p/10", "p/2", "p/3", "p/5"]),
        ])

    def test_yes_or_no_and_exact_kinds(self) -> None:
        self.check([
            ("new", "is", True, ["p/1", "p/3"]),
            ("new", "not_in", [True], ["p/10"]),
            ("new", "exists", False, ["p/2", "p/4", "p/5"]),
        ])
        # The number 1 is not `true`, and the tag 500 is not the number 500.
        for name, op, to in (("new", "is", 1), ("price", "is", "500"), ("price", "not_in", ["500"])):
            with self.assertRaises(plain_walk.Refused) as caught:
                ask(only(name, op, to))
            self.assertEqual(caught.exception.kind, "cannot_run_plan")
        self.assertFalse(plain_walk.same_value("500", 500))
        self.assertFalse(plain_walk.same_value(True, 1))

    def test_every_filter_must_hold(self) -> None:
        both = plan(filters=[{"value": "price", "op": "is", "to": 500}, {"value": "stock", "op": "above", "to": 0}])
        self.assertEqual(ask(both)["hits"], ["p/1", "p/5"])


class OrderTests(unittest.TestCase):
    def test_a_missing_value_stands_last_both_ways(self) -> None:
        self.assertEqual(ask(plan(order=[by("price")]))["hits"], ["p/2", "p/1", "p/10", "p/5", "p/3", "p/4"])
        self.assertEqual(ask(plan(order=[by("price", "descending")]))["hits"],
                         ["p/3", "p/1", "p/10", "p/5", "p/2", "p/4"])

    def test_the_entries_stand_one_after_another(self) -> None:
        order = [{"by": "score_step", "step": 2}, by("price", "ascending"), by("date", "descending"), {"by": "score"}]
        self.assertEqual(ask(plan(order=order))["hits"], ["p/2", "p/10", "p/1", "p/5", "p/3", "p/4"])

    def test_a_score_alone_leaves_the_keys(self) -> None:
        for order in ([{"by": "score"}], [{"by": "score_step", "step": 1}]):
            self.assertEqual(ask(plan(order=order))["hits"], BY_KEY)


class CapTests(unittest.TestCase):
    def capped(self, name: str, most: int) -> list:
        return ask(plan(group_cap={"by": name, "most": most}))["hits"]

    def test_a_document_without_the_value_is_never_held_back(self) -> None:
        self.assertEqual(self.capped("product", 1), ["p/1", "p/2", "p/3", "p/4"])
        self.assertEqual(self.capped("product", 2), BY_KEY)

    def test_other_kinds(self) -> None:
        self.assertEqual(self.capped("new", 1), ["p/1", "p/10", "p/2", "p/4", "p/5"])
        self.assertEqual(self.capped("stock", 1), ["p/1", "p/10", "p/2", "p/3"])
        self.assertEqual(self.capped("brand", 1), BY_KEY)  # no two brands are equal by bytes
        self.assertEqual(self.capped("document", 1), BY_KEY)

    def test_the_cap_comes_before_the_cut_at_k(self) -> None:
        self.assertEqual(ask(plan(k=3, group_cap={"by": "product", "most": 1}))["hits"], ["p/1", "p/2", "p/3"])

    def test_the_names_of_groups(self) -> None:
        for name, expected in (("stock", ["0", "3", "7"]), ("new", ["false", "true"]), ("price", None)):
            if expected is None:  # a side value
                with self.assertRaises(plain_walk.Refused):
                    ask(plan(group_cap={"by": name, "most": 1}))
                continue
            cursor = ask(plan(group_cap={"by": name, "most": 1}))["cursor"]
            self.assertEqual([group[0] for group in cursor["groups"]], expected)


class PageTests(unittest.TestCase):
    def test_page_two_starts_after_the_place_and_counts_the_shown_groups(self) -> None:
        capped = plan(k=2, group_cap={"by": "product", "most": 1})
        got = pages(DECLARATION, RECORDS, capped)
        self.assertEqual([one["hits"] for one in got], [["p/1", "p/2"], ["p/3", "p/4"], []])
        self.assertEqual(got[0]["cursor"], {"place": {"order": [0], "key": "p/2"}, "groups": [["x", 1], ["y", 1]]})

    def test_a_place_without_a_value(self) -> None:
        got = pages(DECLARATION, RECORDS, plan(k=5, order=[by("price", "descending")]))
        self.assertEqual([one["hits"] for one in got], [["p/3", "p/1", "p/10", "p/5", "p/2"], ["p/4"], []])
        # The score stands in the place though the order does not name it.
        self.assertEqual(got[1]["cursor"]["place"], {"order": [None, 0], "key": "p/4"})

    def test_the_facets_of_a_later_page_count_everything(self) -> None:
        got = pages(DECLARATION, RECORDS, plan(k=2, facets=[facet("new")]))
        self.assertEqual(len(got), 4)
        for one in got:
            self.assertEqual(one["facets"], got[0]["facets"])

    def test_pages_are_one_long_list(self) -> None:
        for seed in range(150):
            records = gen_catalogue.small_records(seed)
            for one in plain_walk.make_plans(records, seed):
                whole = plain_walk.answer(gen_catalogue.DECLARATION, records, dict(one, k=1000))["hits"]
                self.assertLess(len(whole), 1000)
                got = [hit for page in pages(gen_catalogue.DECLARATION, records, dict(one, k=7))
                       for hit in page["hits"]]
                self.assertEqual(got, whole, f"seed {seed}: {one}")

    def test_a_cursor_holds_no_more_than_a_thousand_groups(self) -> None:
        records = [record(f"p/{number:04d}") for number in range(1002)]
        capped = plan(group_cap={"by": "document", "most": 1})
        got = pages(DECLARATION, records, capped)
        self.assertEqual([len(one["hits"]) for one in got], [1000, 2])
        self.assertEqual(len(got[0]["cursor"]["groups"]), 1000)
        self.assertIsNone(got[1]["cursor"])
        self.assertIn("1000 groups", got[1]["cursor_ended"])


class FacetTests(unittest.TestCase):
    def test_documents_each_value_once(self) -> None:
        self.assertEqual(rows(facet("brand")), [["", 1], ["Aba", 1], ["Bo", 1], ["aba", 1], ["அம்", 1]])
        self.assertEqual(rows(facet("price")), [["500", 3], ["-5", 1], ["900", 1]])
        self.assertEqual(rows(facet("new")), [["true", 2], ["false", 1]])

    def test_groups_are_those_of_the_cap(self) -> None:
        def capped(one: dict) -> list:
            got = ask(plan(group_cap={"by": "product", "most": 9}, facets=[one]))
            return got["facets"][0]["rows"]

        # 900 stands on a document in no group, which counts by itself.
        self.assertEqual(capped(facet("price", "groups")), [["500", 2], ["-5", 1], ["900", 1]])
        self.assertEqual(capped(facet("product", "groups")), [["x", 1], ["y", 1]])
        # Without a cap every document counts by itself.
        self.assertEqual(rows(facet("price", "groups")), [["500", 3], ["-5", 1], ["900", 1]])

    def test_most_cuts_and_says_what_the_others_may_have(self) -> None:
        got = ask(plan(facets=[facet("brand", most=2), facet("price", most=1), facet("new", most=2)]))["facets"]
        self.assertEqual([(one["rows"], one["others_at_most"]) for one in got],
                         [([["", 1], ["Aba", 1]], 1), ([["500", 3]], 1), ([["true", 2], ["false", 1]], 0)])

    def test_ranges_in_the_plan_s_order_also_those_with_nothing(self) -> None:
        ranges = [[None, 500], [500, 900], [900, None], [0, None], [901, 902]]
        self.assertEqual(rows(facet("price", ranges=ranges)), [[0, 1], [1, 3], [2, 1], [3, 4], [4, 0]])
        got = ask(plan(group_cap={"by": "product", "most": 9},
                       facets=[facet("price", "groups", ranges=ranges)]))
        self.assertEqual(got["facets"][0]["rows"], [[0, 1], [1, 2], [2, 1], [3, 3], [4, 0]])

    def test_own_filter(self) -> None:
        filters = [{"value": "brand", "op": "is", "to": "Aba"}, {"value": "stock", "op": "at_least", "to": 3}]
        got = ask(plan(filters=filters, facets=[facet("brand"), facet("brand", own_filter="counts"),
                                                facet("brand", own_filter="left_out"),
                                                facet("new", own_filter="left_out")]))["facets"]
        self.assertEqual([one["rows"] for one in got],
                         [[["Aba", 1]], [["Aba", 1]], [["", 1], ["Aba", 1], ["Bo", 1], ["அம்", 1]],
                          [["true", 1]]])

    def test_the_cap_and_k_have_no_say(self) -> None:
        got = ask(plan(k=1, group_cap={"by": "product", "most": 1}, facets=[facet("product")]))
        self.assertEqual(got["facets"][0]["rows"], [["x", 2], ["y", 2]])


class RefusalTests(unittest.TestCase):
    def refused(self, one: dict, kind: str = "invalid") -> None:
        with self.assertRaises(plain_walk.Refused, msg=repr(one)) as caught:
            ask(one)
        self.assertEqual(caught.exception.kind, kind, repr(one))

    def test_words_weights_and_vectors(self) -> None:
        for more in ({"groups": [{"words": [{"field": "name", "term": "boot", "weight": 7}]}]},
                     {"norms": {"name": {"average": 6, "b": 0}}}, {"vector": {"model": "m", "values": [1]}},
                     {"title_part": {"field": "path"}}, {"k1": 2}):
            self.refused(plan(**more), "not_in_this_walk")

    def test_the_defaults_written_out_are_the_same_plan(self) -> None:
        written = plan(norms={}, groups=[], title_part=None, vector=None, filters=[], order=[{"by": "score"}],
                       group_cap=None, at_asker=None, facets=[], counts_version=None, after=None,
                       k1=plain_walk.read_json("1.2000000476837158"), extra={"anything": 1})
        self.assertEqual(ask(written), ask(plan()))

    def test_scoring_and_what_is_not_defined(self) -> None:
        self.refused(plan(scoring="bm25-w2"), "cannot_run_plan")
        self.refused(plan(sort=[]))
        for name in ("scoring", "collection", "fields_version", "analyzer", "cutter", "k"):
            one = plan()
            del one[name]
            self.refused(one)
        for k in (0, 1001, True, "5"):
            self.refused(plan(k=k))

    def test_single_faults(self) -> None:
        """Each plan has one fault; the walk and the model refuse it alike."""
        world = model_world(DECLARATION, RECORDS)
        for one, kind in SINGLE_FAULTS:
            self.refused(one, kind)
            self.assertEqual(ask_model(world, one), [{"refused": kind}], repr(one))

    def test_a_step_is_a_binary32_number_in_its_range(self) -> None:
        for text in ("2", "0.5", "1048576", "0.0009765625", "1.25", "2.0", "1.100000023841858"):
            ask(plan(order=[{"by": "score_step", "step": plain_walk.read_json(text)}]))
        for text in ("0", "-1", "-0.5", "0.1", "1.1", "0.0001", "1048577", "16777217", '"2"', "true"):
            self.refused(plan(order=[{"by": "score_step", "step": plain_walk.read_json(text)}]))

    def test_cursor_and_asker(self) -> None:
        place = {"order": [0], "key": "p/1"}
        for after in ({"place": place}, {"place": {"order": [], "key": "p/1"}, "groups": []},
                      {"place": {"order": [None], "key": "p/1"}, "groups": []},
                      {"place": place, "groups": [["x", 1]]}):
            self.refused(plan(after=after))
        self.refused(plan(group_cap={"by": "product", "most": 1}, after={"place": place, "groups": [["x", 2]]}))
        # A score in a place is a binary32 number (SPEC-MSG-06, SPEC-PLAN-21).
        self.refused(plan(after={"place": {"order": [16777217], "key": "p/1"}, "groups": []}))
        ask(plan(after={"place": {"order": [16777216], "key": "p/1"}, "groups": []}))
        self.refused(plan(at_asker={"show": 1001, "cap": None}))
        self.assertEqual(ask(plan(at_asker={"show": 1, "cap": {"by": "hash", "most": 1}})), ask(plan()))

    def test_catalogues(self) -> None:
        many = {"fields": [{"id": 1, "name": "size", "type": "tag", "many": True}]}
        for declaration, records in ((many, []), (DECLARATION, [record("a"), record("a")]),
                                     (DECLARATION, [record("a", price="5")]),
                                     (DECLARATION, [record("a", stock=None)]),
                                     (DECLARATION, [record("a", stock=True)]),
                                     (DECLARATION, [record("a", colour="red")])):
            with self.assertRaises(plain_walk.Refused):
                plain_walk.answer(declaration, records, plan())


class CatalogueTests(unittest.TestCase):
    def test_a_line_longer_than_a_message_may_be_is_read(self) -> None:
        """A catalogue is no message: the limits of part 8 are not asked of its lines."""
        long = dict(record("p/1"), text="a" * 1048576)
        data = as_lines(DECLARATION, [long])
        self.assertGreater(max(map(len, data.split(b"\n"))), 1048576)
        declaration, records = plain_walk.read_catalogue(data)
        self.assertEqual(plain_walk.answer(declaration, records, plan())["hits"], ["p/1"])


class JsonTests(unittest.TestCase):
    def test_a_number_with_a_point_is_read_by_its_digits(self) -> None:
        for text, value in (("1.0", 1), ("-0.0", 0), ("1e2", 100), ("2500e-2", 25), ("-1.5E1", -15),
                            ("9007199254740991.0", LIMIT), ("-9007199254740991", -LIMIT),
                            # SPEC-MSG-05: the nearest binary64 number is the value.
                            ("1.0000000000000000001", 1), ("1e-400", 0), ("9007199254740991.4", LIMIT)):
            got = plain_walk.read_json(text)
            self.assertEqual((type(got), got), (int, value), text)
        for text in ("0.5", "1e-1", "1.100000023841858"):
            self.assertIs(type(plain_walk.read_json(text)), plain_walk.NotWhole, text)

    def test_a_binary32_number(self) -> None:
        units = 2 ** plain_walk.UNIT_BITS
        for text, held in (("1", units), ("0.5", units // 2), ("1.2000000476837158", plain_walk.DEFAULT_K1_UNITS),
                           ("1.20000004768371582", plain_walk.DEFAULT_K1_UNITS), ("1.2", None), ("16777217", None),
                           ("1e39", None)):
            number = plain_walk.read_json(text) if text != "1e39" else plain_walk.NotWhole(text)
            self.assertEqual(plain_walk.binary32_units(number), held, text)

    def test_what_is_no_json_of_ours(self) -> None:
        for text in ("NaN", "Infinity", "1e400", "9007199254740992", "-9007199254740992.0", "9007199254740991.5",
                     "1" * 5000, '{"a":1,"a":2}', "{", ""):
            with self.assertRaises(plain_walk.Refused):
                plain_walk.read_json(text)


class MakerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.made = []
        for seed in range(150):
            records = gen_catalogue.small_records(seed)
            cls.made.append((seed, records, plain_walk.make_plans(records, seed)))

    def test_same_seed_same_plans(self) -> None:
        for seed, records, plans in self.made[:20]:
            self.assertEqual(plain_walk.make_plans(records, seed), plans)
        self.assertNotEqual(self.made[0][2], self.made[1][2])

    def test_every_operator_order_cap_and_facet_is_drawn(self) -> None:
        plans = [one for _, _, plans in self.made for one in plans]
        operators = Counter(one["op"] for each in plans for one in each.get("filters", []))
        self.assertEqual(set(operators), set(plain_walk.OPERATORS))
        entries = {(entry["by"], entry.get("name"), entry.get("direction"))
                   for each in plans for entry in each.get("order", [])}
        for name in ("price", "stock", "date"):
            self.assertLessEqual({("value", name, "ascending"), ("value", name, "descending")}, entries)
        self.assertEqual({each["group_cap"]["by"] for each in plans if "group_cap" in each},
                         {"product", "brand", "colour", "size", "date", "document"})
        facets = [one for each in plans for one in each.get("facets", [])]
        self.assertEqual({one["value"] for one in facets}, set(gen_catalogue.NAMES))
        self.assertEqual({one["counted"] for one in facets}, {"documents", "groups"})
        self.assertEqual({one.get("own_filter") for one in facets}, {None, "counts", "left_out"})
        self.assertTrue(any("ranges" in one for one in facets))

    def test_the_filters_pass_some_and_not_all(self) -> None:
        some = filtered = 0
        for _, records, plans in self.made:
            for one in plans:
                if one.get("filters"):
                    filtered += 1
                    held = sum(plain_walk.passes(one["filters"], r["values"]) for r in records)
                    some += 0 < held < len(records)
        self.assertGreater(2 * some, filtered, f"{some} of {filtered}")


class CommandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.tmp = Path(scratch.name)
        cls.catalogue = cls.tmp / "hand.jsonl"
        cls.catalogue.write_bytes(as_lines(DECLARATION, RECORDS))

    def plan_file(self, name: str, text: str) -> str:
        path = self.tmp / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def run_script(self, script: Path, plan_path: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", str(script), str(self.catalogue), plan_path],
                              capture_output=True, text=True, encoding="utf-8", timeout=600)

    def test_the_answer_is_json_on_standard_output(self) -> None:
        done = self.run_script(SCRIPT, self.plan_file("ok.json", json.dumps(plan(k=2, facets=[facet("new")]))))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout), ask(plan(k=2, facets=[facet("new")])))

    def test_what_is_refused_ends_with_2_and_a_plain_message(self) -> None:
        for name, text in (("words.json", json.dumps(plan(groups=[{}]))), ("bad.json", "{"),
                           ("twice.json", '{"k":1,"k":2}')):
            done = self.run_script(SCRIPT, self.plan_file(name, text))
            self.assertEqual((done.returncode, done.stdout), (2, ""), name)
            self.assertTrue(done.stderr.startswith("plain_walk: "), done.stderr)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(plain_walk.main([]), 2)
            self.assertEqual(plain_walk.main([str(self.catalogue), str(self.tmp / "none.json")]), 2)

    def test_the_size_of_a_plan_file_is_that_of_its_bytes(self) -> None:
        """Line ends of two bytes count as two."""
        path = self.tmp / "crlf.json"
        path.write_bytes(json.dumps(plan()).encode("utf-8") + b"\r\n" * 524288)
        done = self.run_script(SCRIPT, str(path))
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        self.assertIn("1,048,576 bytes", done.stderr)

    def test_planted_faults_are_caught(self) -> None:
        """A copy of the script with one line made wrong gives another answer."""
        source = SCRIPT.read_text(encoding="utf-8")
        faults = (
            ("missing_first", "parts.append((1, 0))", "parts.append((-1, 0))",
             plan(order=[by("price")]), ["p/2", "p/1", "p/10", "p/5", "p/3", "p/4"]),
            ("case_folded", 'return text.encode("utf-8")', 'return text.casefold().encode("utf-8")',
             only("brand", "is", "Aba"), ["p/1"]),
            ("one_group", "return None  # in no group, never held back", 'return "none"',
             plan(group_cap={"by": "product", "most": 1}), ["p/1", "p/2", "p/3", "p/4"]),
            ("missing_passes", 'return op == "exists" and to is False', 'return op != "exists" or to is False',
             only("price", "below", 500), ["p/2"]),
        )
        for name, line, wrong, one, expected in faults:
            with self.subTest(name):
                self.assertEqual(source.count(line), 1, "the line the fault is planted in has moved")
                faulty = self.tmp / f"plain_walk_{name}.py"
                faulty.write_text(source.replace(line, wrong), encoding="utf-8")
                asked = self.plan_file(f"{name}.json", json.dumps(one))
                clean, planted = (self.run_script(script, asked) for script in (SCRIPT, faulty))
                self.assertEqual((clean.returncode, planted.returncode), (0, 0), clean.stderr + planted.stderr)
                self.assertEqual(json.loads(clean.stdout)["hits"], expected)
                self.assertNotEqual(json.loads(planted.stdout)["hits"], expected)

    def test_no_fraction_in_the_script(self) -> None:
        """Only the reader of JSON may touch one (SPEC-MSG-05 and 06 read by binary64)."""
        reader = {"number_of", "binary32_units"}
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        kept = [node for node in tree.body if not (isinstance(node, ast.FunctionDef) and node.name in reader)]
        self.assertEqual(len(tree.body) - len(kept), len(reader), "the reader's functions have moved")
        for node in (inner for outer in kept for inner in ast.walk(outer)):
            if isinstance(node, ast.Constant):
                self.assertNotIsInstance(node.value, float, f"line {node.lineno}")
            if isinstance(node, (ast.BinOp, ast.AugAssign)):
                self.assertNotIsInstance(node.op, ast.Div, f"line {node.lineno}")
            if isinstance(node, ast.Name):
                self.assertNotEqual(node.id, "float", f"line {node.lineno}")


# --- part B: the walk and the specification's model ---------------------------

SEEDS = 1000  # about twenty seconds
PAGES = 6  # of one plan, at most


def load_model():
    path = ROOT / "docs" / "vision" / "spec" / "reference" / "model.py"
    spec = importlib.util.spec_from_file_location("plain_walk_model", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


model = load_model()


def model_world(declaration: dict, records: list) -> tuple:
    """The same catalogue as the model takes it: one partition, and what an
    instance can. A record is one document of one passage without a word; its
    key is its path; a side value stands apart (SPEC-DATA-12)."""
    values = {field["name"]: {"kind": field["type"], "side": bool(field.get("side"))}
              for field in declaration["fields"]}
    documents = []
    for one in records:
        held = {name: value for name, value in one["values"].items() if not values[name]["side"]}
        side = {name: value for name, value in one["values"].items() if values[name]["side"]}
        documents.append({"key": one["path"], "hash": model.document_hash({}, held), "values": held, "side": side,
                          "labels": [], "passages": [{"fields": {}}]})
    collection = {"collection": "shop", "fields_version": 1, "analyzer": "analyzer-v2", "cutter": "record-v1",
                  "fields": {}, "title_field": None, "values": values, "model": None, "vector_form": None}
    partition = {"partition": "p1", "owner": "o", "served_by": "s", "term": 1, "sequence": 1, "age_seconds": 0,
                 "documents": documents}
    can = {"scorings": ["bm25-w1"], "options": ["values", "facets"], "limits": {"k": 1000},
           "collections": {"shop": collection}}
    return partition, can


def ask_model(world: tuple, one: dict) -> list:
    """What the model answers, page after page, with its own cursor."""
    partition, can = world
    out, now, before = [], one, None
    while len(out) < PAGES:
        try:
            model.check_plan(now, can)
        except model.Refused as refusal:
            return out + [{"refused": refusal.code}]
        joined = model.search_partition(now, partition)
        page = model.finish(now, joined, before)
        following = model.next_plan(now, page, joined)
        facets = []
        for facet in joined["facets"]:
            assert all(low == high for _, low, high in facet["counts"]), "one partition: least is most"
            facets.append({"value": facet["value"], "counted": facet["counted"],
                           "rows": [[name, low] for name, low, _ in facet["counts"]],
                           "others_at_most": facet["others_at_most"]})
        out.append({"hits": [hit["key"] for hit in page["hits"]], "facets": facets,
                    "groups": None if following is None else following["after"]["groups"]})
        if following is None:
            break
        now, before = following, page["remember"]
    return out


def ask_walk(declaration: dict, records: list, one: dict) -> list:
    out, after = [], None
    while len(out) < PAGES:
        try:
            got = plain_walk.answer(declaration, records, dict(one, after=after))
        except plain_walk.Refused as refusal:
            return out + [{"refused": refusal.kind}]
        after = got["cursor"]
        out.append({"hits": got["hits"], "facets": got["facets"],
                    "groups": None if after is None else after["groups"]})
        if after is None:
            break
    return out


def compare_seeds(first: int, after_last: int) -> tuple:
    """(counts, differences) over the small catalogues of these seeds."""
    counts, differences = Counter(), []
    for seed in range(first, after_last):
        records = gen_catalogue.small_records(seed)
        world = model_world(gen_catalogue.DECLARATION, records)
        counts["seeds"] += 1
        counts["records"] += len(records)
        for one in plain_walk.make_plans(records, seed):
            theirs = ask_model(world, one)
            ours = ask_walk(gen_catalogue.DECLARATION, records, one)
            counts["plans"] += 1
            counts["pages"] += len(theirs)
            counts["plans with a second page"] += len(theirs) > 1
            counts["plans cut at the last page asked"] += len(theirs) == PAGES and theirs[-1].get("groups") is not None
            counts["refused"] += "refused" in theirs[-1]
            counts["hits"] += sum(len(page.get("hits", ())) for page in theirs)
            counts["facets"] += sum(len(page.get("facets", ())) for page in theirs[:1])
            counts["rows of facets"] += sum(len(f["rows"]) for page in theirs[:1] for f in page.get("facets", ()))
            if theirs != ours:
                differences.append({"seed": seed, "plan": one, "model": theirs, "walk": ours})
    return counts, differences


def print_comparison(first: int, after_last: int) -> None:
    counts, differences = compare_seeds(first, after_last)
    for name, number in counts.items():
        print(f"{name}: {number}")
    print(f"differences: {len(differences)}")
    for one in differences[:5]:
        print(json.dumps(one, ensure_ascii=False)[:2000])


SINGLE_FAULTS = tuple(
    [(only(name, op, to), "invalid") for name, op, to in (
        ("Weight", "is", 1), ("price", "near", 1), ("price", "below", "1"), ("price", "below", LIMIT + 1),
        ("brand", "starts_with", ""), ("brand", "starts_with", 19), ("brand", "exists", 1), ("brand", "is", None),
        ("brand", "is", ["a"]), ("brand", "is", "a" * 1025), ("brand", "in", []), ("brand", "in", "Aba"),
        ("brand", "in", ["a"] * 257), ("a" * 65, "is", 1))]
    + [(only(name, op, to), "cannot_run_plan") for name, op, to in (
        ("a" * 64, "is", 1), ("weight", "is", 1), ("brand", "below", 1), ("new", "at_least", 1), ("price", "starts_with", "5"),
        ("brand", "is", 3), ("new", "is", 1), ("price", "not_in", ["500"]))]
    + [(plan(order=order), "invalid") for order in (
        [], [{"by": "score"}, {"by": "score"}], [by("price"), by("price", "descending")],
        [{"by": "score", "direction": "ascending"}], [{"by": "score_step"}], [{"by": "score_step", "step": 0}],
        [{"by": "score_step", "step": 2 ** 21}], [by("price", "rising")], [{"by": "key"}])]
    + [(plan(order=[by(name)]), "cannot_run_plan") for name in ("brand", "new", "weight")]
    + [(plan(group_cap=cap), kind) for cap, kind in (
        ({"by": "price", "most": 1}, "cannot_run_plan"), ({"by": "shelf", "most": 1}, "cannot_run_plan"),
        ({"by": "product", "most": 0}, "invalid"), ({"by": "product", "most": 101}, "invalid"))]
    + [(plan(facets=[one]), kind) for one, kind in (
        (facet("brand", "items"), "invalid"), (facet("brand", most=0), "invalid"),
        (facet("shelf"), "cannot_run_plan"), (facet("brand", ranges=[[1, 2]]), "cannot_run_plan"),
        (facet("price", ranges=[]), "invalid"), (facet("price", ranges=[[2, 2]]), "invalid"),
        (facet("price", ranges=[[None, None]]), "invalid"),
        (facet("price", most=1, ranges=[[1, 2], [2, 3]]), "invalid"), (facet("price", own_filter="kept"), "invalid"),
        ({"value": "price", "most": 1, "counted": "documents"}, "invalid"))]
    + [(plan(**more), "invalid") for more in (
        {"k": 0}, {"k": 1001}, {"k": "5"}, {"sort": []}, {"extra": 1}, {"at_asker": {"show": 1}},
        {"k": 5, "at_asker": {"show": 6, "cap": None}}, {"filters": [{"value": "price", "op": "is"}]},
        {"filters": [{"value": "price", "op": "is", "to": 1}] * 33})]
    + [(plan(scoring="bm25-w2"), "cannot_run_plan")])

HAND_PLANS = tuple(
    [only(name, op, to) for name in ("brand",) for op, to in (
        ("is", "Aba"), ("is", ""), ("in", ["aba", "", "none"]), ("not_in", ["Aba", "aba"]), ("starts_with", "A"),
        ("starts_with", "அ"), ("exists", True), ("exists", False))]
    + [only(name, op, value) for name, values in (("price", (500, -5)), ("stock", (0, 3)), ("date", (10,)),
                                                  ("seen", (5,)))
       for op in ("is", "below", "above", "at_most", "at_least") for value in values]
    + [only("new", "is", True), only("new", "not_in", [True]), only("new", "exists", False)]
    + [plan(k=k, order=order) for k in (1, 2, 5) for order in (
        [by("price")], [by("price", "descending")], [by("seen"), by("date", "descending")],
        [{"by": "score_step", "step": 2}, by("stock")], [by("price"), {"by": "score"}])]
    + [plan(k=k, group_cap={"by": name, "most": most}, facets=[
        facet("price", "groups", most=2), facet("new", "groups"), facet("brand", own_filter="left_out"),
        facet("price", "groups", ranges=[[None, 500], [500, None], [901, 902]])])
       for k in (2, 1000) for name in ("product", "new", "stock", "document", "brand") for most in (1, 2)]
    + [plan(k=2, facets=[facet("price", "groups", most=1), facet("seen"), facet("stock", "groups")])])


# --- a second catalogue by hand: what only bytes and whole numbers tell apart -

COMPOSED, DECOMPOSED = "\u00e9", "e\u0301"  # one letter after normalising, two tags
WIDE_Z, GOTHIC_A = "p/\uff5a", "p/\U0001d51e"  # by UTF-8 in this order, by UTF-16 units the other
EDGE_RECORDS = [
    record("p/1", brand=COMPOSED, price=16777217),  # one binary32 number with the next
    record("p/2", brand=DECOMPOSED, price=16777216),
    record("p/3", brand="Aba"),
    record("p/4", brand="Aba "),
    record("p/5", brand=""),
    record("p/6", brand=""),
    record(GOTHIC_A),
    record(WIDE_Z),
]
EDGE_KEYS = ["p/1", "p/2", "p/3", "p/4", "p/5", "p/6", WIDE_Z, GOTHIC_A]
BY_PRICE = ["p/2", "p/1", "p/3", "p/4", "p/5", "p/6", WIDE_Z, GOTHIC_A]


class EdgeTests(unittest.TestCase):
    def check(self, one: dict, expected: list) -> None:
        """The hits by hand, and the model's answer to the same plan."""
        self.assertEqual(plain_walk.answer(DECLARATION, EDGE_RECORDS, one)["hits"], expected, repr(one))
        self.assertEqual(ask_walk(DECLARATION, EDGE_RECORDS, one),
                         ask_model(model_world(DECLARATION, EDGE_RECORDS), one), repr(one))

    def test_keys_stand_by_their_utf8_bytes(self) -> None:
        self.check(plan(), EDGE_KEYS)
        got = pages(DECLARATION, EDGE_RECORDS, plan(k=7))
        self.assertEqual([one["hits"] for one in got], [EDGE_KEYS[:7], EDGE_KEYS[7:], []])

    def test_a_tag_is_not_normalised(self) -> None:
        self.check(only("brand", "is", COMPOSED), ["p/1"])
        self.check(only("brand", "is", DECOMPOSED), ["p/2"])

    def test_a_tag_keeps_its_spaces(self) -> None:
        self.check(only("brand", "is", "Aba"), ["p/3"])
        self.check(only("brand", "is", "Aba "), ["p/4"])

    def test_numbers_are_whole_and_not_binary32(self) -> None:
        self.check(only("price", "is", 16777216), ["p/2"])
        self.check(only("price", "above", 16777216), ["p/1"])
        self.check(plan(order=[by("price")]), BY_PRICE)
        self.assertEqual(plain_walk.answer(DECLARATION, EDGE_RECORDS, plan(facets=[facet("price")]))
                         ["facets"][0]["rows"], [["16777216", 1], ["16777217", 1]])

    def test_the_empty_tag_is_a_group_that_can_be_full(self) -> None:
        self.check(plan(group_cap={"by": "brand", "most": 1}), [key for key in EDGE_KEYS if key != "p/6"])

    def test_an_order_holds_eight_entries_and_no_ninth(self) -> None:
        names = [f"n{number}" for number in range(7)]
        wide = {"fields": [{"id": number + 1, "name": name, "type": "whole"} for number, name in enumerate(names)]}
        records = [record("p/1", n0=1)]
        entries = [{"by": "score"}, {"by": "score_step", "step": 1}] + [by(name) for name in names]
        world = model_world(wide, records)
        eight, nine = plan(order=entries[:8]), plan(order=entries)
        self.assertEqual(len(entries), 9)
        self.assertEqual(ask_walk(wide, records, eight)[0]["hits"], ["p/1"])
        self.assertEqual(ask_walk(wide, records, eight), ask_model(world, eight))
        self.assertEqual(ask_walk(wide, records, nine), [{"refused": "invalid"}])
        self.assertEqual(ask_model(world, nine), [{"refused": "invalid"}])


# --- plans as text, each side reading with its own reader ----------------------


def as_text(more: str = "", k: str = "1000") -> str:
    """A plan written out, with `more` members after `k`."""
    return ('{"scoring":"bm25-w1","collection":"shop","fields_version":1,"analyzer":"analyzer-v2",'
            f'"cutter":"record-v1","k":{k}{"," if more else ""}{more}}}')


def step_text(step: str) -> str:
    return as_text(f'"order":[{{"by":"score_step","step":{step}}}]')


def price_text(op: str, to: str) -> str:
    return as_text(f'"filters":[{{"value":"price","op":"{op}","to":{to}}}]')


TEXT_PLANS = tuple(
    [step_text(step) for step in ("1.100000023841858", "1.1", "1.25", "0.5", "2.0", "20e-1", "0.0009765625",
                                  "1048576.00000000000001", "1048577", "16777217")]
    + [price_text(op, to) for op, to in (
        ("is", "1.00000000000000001"), ("is", "1e-400"), ("is", "-0.0"), ("is", "5e2"), ("is", "NaN"),
        ("at_most", "500.00000000000000001"), ("below", "99.99"), ("at_least", "-9007199254740991"),
        ("at_least", "-9007199254740992"), ("at_most", "9007199254740991"), ("at_most", "9007199254740991.4"),
        ("at_most", "9007199254740991.5"), ("at_most", "9007199254740992"), ("at_most", "9007199254740992.0"),
        ("at_most", "1e400"), ("above", "-Infinity"))]
    + [as_text('"k1":1.2'), as_text('"k1":1.2000000476837158'), as_text('"k1":1.20000004768371582')]
    + [as_text(k="5.0"), as_text(k="5.00000000000000001"), as_text(k="5.5"), as_text('"k":2'),
       as_text('"filters":[{"value":"price","op":"is","to":1,"to":2}]'),
       as_text('"group_cap":{"by":"product","most":1.0}'),
       as_text('"facets":[{"value":"price","most":1.5,"counted":"documents","adds_up":true}]'),
       as_text('"facets":[{"value":"price","most":3,"counted":"documents","adds_up":true,'
               '"ranges":[[null,5e2],[500.0,null]]}]'),
       as_text('"extra":{"a":9007199254740991}'), as_text('"extra":{"a":9007199254740992}'),
       as_text('"extra":{"a":0.1}'), "{", "[]"]
    + [as_text('"extra":{"a":"\\ud800"}'), as_text('"extra":{"a":' + "[" * 40 + "]" * 40 + "}"),
       as_text('"groups":null'), as_text('"norms":null')]
    + [as_text(more) for more in ('"groups":1', '"norms":[]', '"title_part":1', '"vector":1', '"k1":17', '"k1":-1',
                                  '"after":1')]
    + [as_text(f'"after":{{"place":{{"order":[{score}],"key":"p/1"}},"groups":[]}}') for score in ("0.5", "1.5")]
)

# The texts the two still answer otherwise: what the model says, and the walk.
ANSWERED = "answered"
# Empty since S9-T9. A difference found later, and not mended, is written here: the text, and the two answers.
LEFT = {}


def deep(levels: int, inner: str = "") -> str:
    """A plan whose `extra` holds a value at depth `levels`, the plan itself at 0: the `extra` object is at 1,
    the list under `a` at 2."""
    arrays = levels - 1
    return as_text('"extra":{"a":' + "[" * arrays + inner + "]" * arrays + "}")


def sized(bytes_wanted: int) -> str:
    """A plan of exactly so many bytes, most of them in two-byte letters."""
    room = bytes_wanted - len(as_text('"extra":{"a":""}').encode("utf-8"))
    return as_text('"extra":{"a":"' + "\u00e9" * (room // 2) + "x" * (room % 2) + '"}')


def in_the_models_form(one: dict) -> dict:
    """A text writes a cursor in the walk's form. The model's holds the same place and groups, and beside them
    what names the plan, the document, the data and the labels. A document of the key counts as shown."""
    after = one.get("after")
    if type(after) is not dict or set(after) != {"place", "groups"} or set(after["place"]) != {"order", "key"}:
        return one
    place = dict(after["place"], hash="f" * 32, side=None, passage=0)
    cursor = {"plan_id": model.plan_id({**one, "after": None}), "place": place, "groups": after["groups"],
              "data_digest": "0" * 64, "labels_digest": model.labels_digest([])}
    return {**one, "after": cursor}


def read_and_ask_model(world: tuple, text: str) -> list:
    try:
        one = model.read_json(text.encode("utf-8"))
    except model.Refused as refusal:
        return [{"refused": refusal.code}]
    if type(one) is not dict:  # the model's reader takes any JSON; a plan is an object
        try:
            model.check_plan(one)
        except model.Refused as refusal:
            return [{"refused": refusal.code}]
    if type(one) is dict and one.get("after") is not None:  # that one page, as the walk is asked
        return ask_model(world, in_the_models_form(one))[:1]
    return ask_model(world, one)


def read_and_ask_walk(declaration: dict, records: list, text: str) -> list:
    try:
        one = plain_walk.read_json(text)
    except plain_walk.Refused as refusal:
        return [{"refused": refusal.kind}]
    if type(one) is not dict:
        try:
            plain_walk.answer(declaration, records, one)
        except plain_walk.Refused as refusal:
            return [{"refused": refusal.kind}]
    if type(one) is dict and one.get("after") is not None:  # `ask_walk` would write its own cursor over it
        try:
            got = plain_walk.answer(declaration, records, one)
        except plain_walk.Refused as refusal:
            return [{"refused": refusal.kind}]
        after = got["cursor"]
        return [{"hits": got["hits"], "facets": got["facets"], "groups": None if after is None else after["groups"]}]
    return ask_walk(declaration, records, one)


class TextTests(unittest.TestCase):
    """Each side reads the text itself: a number is read as part 8 says."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.records = RECORDS + [record("p/6", price=1), record("p/7", price=0), record("p/8", price=LIMIT),
                                 record("p/9", price=-LIMIT)]
        cls.world = model_world(DECLARATION, cls.records)

    def test_the_same_answer_or_the_same_refusal(self) -> None:
        self.assertGreaterEqual(len(TEXT_PLANS), 30)
        kinds = Counter()
        for text in TEXT_PLANS:
            theirs = read_and_ask_model(self.world, text)
            self.assertEqual(read_and_ask_walk(DECLARATION, self.records, text), theirs, text)
            kinds[theirs[0].get("refused", ANSWERED)] += 1
        self.assertGreater(kinds[ANSWERED], 15)
        self.assertGreater(kinds["invalid"], 15)

    def test_the_differences_that_are_left(self) -> None:
        for text, (theirs, ours) in LEFT.items():
            got = [side[0].get("refused", ANSWERED) for side in
                   (read_and_ask_model(self.world, text), read_and_ask_walk(DECLARATION, self.records, text))]
            self.assertEqual(got, [theirs, ours], text)


class PartEightTests(unittest.TestCase):
    """SPEC-MSG-03 and 04 on the text of a plan, the walk beside the model."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.world = model_world(DECLARATION, RECORDS)

    def both(self, text: str, expected: str) -> None:
        for name, got in (("model", read_and_ask_model(self.world, text)),
                          ("walk", read_and_ask_walk(DECLARATION, RECORDS, text))):
            self.assertEqual(got[0].get("refused", ANSWERED), expected, f"{name}: {text[:200]}")

    def test_the_size_is_counted_in_bytes_before_the_text_is_read(self) -> None:
        largest, larger = sized(1048576), sized(1048577)
        self.assertEqual((len(largest.encode("utf-8")), len(larger.encode("utf-8"))), (1048576, 1048577))
        self.assertLess(len(larger), 1048576)  # fewer characters than the limit
        self.both(largest, ANSWERED)
        self.both(larger, "invalid")
        # Not JSON and too large: the size is the fault that is told.
        with self.assertRaisesRegex(plain_walk.Refused, "1,048,576 bytes"):
            plain_walk.read_json("{" + " " * 1048576)

    def test_depth_32_is_taken_and_33_is_not(self) -> None:
        self.both(deep(32), ANSWERED)
        self.both(deep(33), "invalid")
        self.both(deep(31, "1"), ANSWERED)  # a number one below the list at 31
        self.both(deep(32, "1"), "invalid")
        # Outside `extra` the plan's form is wrong too; the walk's reader says depth first.
        outside = as_text('"filters":' + "[" * 33 + "]" * 33)
        self.both(outside, "invalid")
        with self.assertRaisesRegex(plain_walk.Refused, "deeper than 32"):
            plain_walk.read_json(outside)

    def test_half_a_surrogate_pair_anywhere(self) -> None:
        for text in (as_text('"extra":{"a":["\\ud800"]}'), as_text('"extra":{"\\udc00":1}'),
                     as_text().replace('"shop"', '"shop\\ud800"'), price_text("is", '"\\udfff"'),
                     as_text('"counts_version":"\\ud800"')):
            self.both(text, "invalid")
            with self.assertRaisesRegex(plain_walk.Refused, "surrogate"):
                plain_walk.read_json(text)
        self.both(as_text('"extra":{"a":"\\ud83d\\ude00"}'), ANSWERED)  # a whole pair


class ModelTests(unittest.TestCase):
    def test_every_kind_of_value_on_the_catalogue_written_by_hand(self) -> None:
        """The made catalogues hold no `instant` and no `yes_no`."""
        world = model_world(DECLARATION, RECORDS)
        for one in HAND_PLANS:
            theirs = ask_model(world, one)
            self.assertNotIn("refused", theirs[-1], repr(one))
            self.assertEqual(ask_walk(DECLARATION, RECORDS, one), theirs, repr(one))

    def test_the_walk_and_the_model_agree(self) -> None:
        counts, differences = compare_seeds(0, SEEDS)
        self.assertEqual(differences[:1], [], f"{len(differences)} plans differ")
        self.assertGreater(counts["plans with a second page"], SEEDS)
        self.assertEqual(counts["refused"], 0, "the maker's plans are all plans that can run")


if __name__ == "__main__":
    unittest.main()
