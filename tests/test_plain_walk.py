"""S9-T7 (the vision's tool T-13, its third part): `scripts/plain_walk.py`.

The walk's own tests: a small catalogue written by hand, with each expected
answer worked out by hand from the text of the specification, and four planted
faults. All names are invented.
"""

import ast
import contextlib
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
            ("new", "is", 1, []),  # the number 1 is not `true`
            ("price", "is", "500", []),  # the tag 500 is not the number 500
            ("price", "not_in", ["500"], ["p/1", "p/10", "p/2", "p/3", "p/5"]),
        ])

    def test_every_filter_must_hold(self) -> None:
        both = plan(filters=[{"value": "price", "op": "is", "to": 500}, {"value": "stock", "op": "above", "to": 0}])
        self.assertEqual(ask(both)["hits"], ["p/1", "p/5"])


class OrderTests(unittest.TestCase):
    def test_a_missing_value_stands_last_both_ways(self) -> None:
        self.assertEqual(ask(plan(order=[by("price")]))["hits"], ["p/2", "p/1", "p/10", "p/5", "p/3", "p/4"])
        self.assertEqual(ask(plan(order=[by("price", "falling")]))["hits"],
                         ["p/3", "p/1", "p/10", "p/5", "p/2", "p/4"])

    def test_the_entries_stand_one_after_another(self) -> None:
        order = [{"by": "score_step", "step": 2}, by("price", "rising"), by("date", "falling"), {"by": "score"}]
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
        got = pages(DECLARATION, RECORDS, plan(k=5, order=[by("price", "falling")]))
        self.assertEqual([one["hits"] for one in got], [["p/3", "p/1", "p/10", "p/5", "p/2"], ["p/4"], []])
        self.assertEqual(got[1]["cursor"]["place"], {"order": [None], "key": "p/4"})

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

    def test_groups(self) -> None:
        # 900 stands on a document in no group alone, so nothing is counted for it.
        self.assertEqual(rows(facet("price", "groups")), [["500", 2], ["-5", 1]])
        self.assertEqual(rows(facet("product", "groups")), [["x", 1], ["y", 1]])

    def test_most_cuts_and_says_what_the_others_may_have(self) -> None:
        got = ask(plan(facets=[facet("brand", most=2), facet("price", most=1), facet("new", most=2)]))["facets"]
        self.assertEqual([(one["rows"], one["others_at_most"]) for one in got],
                         [([["", 1], ["Aba", 1]], 1), ([["500", 3]], 1), ([["true", 2], ["false", 1]], 0)])

    def test_ranges_in_the_plan_s_order_also_those_with_nothing(self) -> None:
        ranges = [[None, 500], [500, 900], [900, None], [0, None], [901, 902]]
        self.assertEqual(rows(facet("price", ranges=ranges)), [[0, 1], [1, 3], [2, 1], [3, 4], [4, 0]])
        self.assertEqual(rows(facet("price", "groups", ranges=ranges)), [[0, 1], [1, 2], [2, 0], [3, 2], [4, 0]])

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

    def test_filters(self) -> None:
        for name, op, to in (("weight", "is", 1), ("price", "near", 1), ("brand", "below", 1),
                             ("new", "at_least", 1), ("price", "below", "1"), ("price", "below", LIMIT + 1),
                             ("price", "starts_with", "5"), ("brand", "starts_with", ""), ("brand", "exists", 1),
                             ("brand", "is", None), ("brand", "is", ["a"]), ("brand", "in", []),
                             ("brand", "in", "Aba"), ("brand", "in", ["a"] * 257)):
            self.refused(only(name, op, to))
        self.refused(plan(filters=[{"value": "price", "op": "is"}]))
        self.refused(plan(filters=[{"value": "price", "op": "is", "to": 1}] * 33))

    def test_order_cap_and_facets(self) -> None:
        for order in ([], [{"by": "score"}, {"by": "score"}], [by("price"), by("price", "falling")],
                      [by("brand")], [by("new")], [{"by": "score", "direction": "rising"}],
                      [{"by": "score_step"}], [{"by": "score_step", "step": 0}], [by("price", "up")],
                      [{"by": "key"}]):
            self.refused(plan(order=order))
        for cap in ({"by": "price", "most": 1}, {"by": "product", "most": 0}, {"by": "product", "most": 101},
                    {"by": "shelf", "most": 1}):
            self.refused(plan(group_cap=cap))
        for one in (facet("brand", "items"), facet("brand", most=0), facet("brand", ranges=[[1, 2]]),
                    facet("price", ranges=[[2, 2]]), facet("price", ranges=[[None, None]]),
                    facet("price", most=1, ranges=[[1, 2], [2, 3]]), facet("price", own_filter="kept"),
                    {"value": "price", "most": 1, "counted": "documents"}):
            self.refused(plan(facets=[one]))

    def test_cursor_and_asker(self) -> None:
        place = {"order": [0], "key": "p/1"}
        for after in ({"place": place}, {"place": {"order": [], "key": "p/1"}, "groups": []},
                      {"place": {"order": [None], "key": "p/1"}, "groups": []},
                      {"place": place, "groups": [["x", 1]]}):
            self.refused(plan(after=after))
        self.refused(plan(group_cap={"by": "product", "most": 1}, after={"place": place, "groups": [["x", 2]]}))
        self.refused(plan(at_asker={"show": 1001}))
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


class JsonTests(unittest.TestCase):
    def test_a_number_with_a_point_is_read_by_its_digits(self) -> None:
        for text, value in (("1.0", 1), ("-0.0", 0), ("1e2", 100), ("2500e-2", 25), ("-1.5E1", -15),
                            ("9007199254740991.0", LIMIT)):
            got = plain_walk.read_json(text)
            self.assertEqual((type(got), got), (int, value), text)
        for text in ("0.5", "1e-1", "1.0000000000000000001", "1e999999"):
            self.assertIs(type(plain_walk.read_json(text)), plain_walk.NotWhole, text)

    def test_what_is_no_json_of_ours(self) -> None:
        for text in ("NaN", "Infinity", '{"a":1,"a":2}', "{", ""):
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
            self.assertLessEqual({("value", name, "rising"), ("value", name, "falling")}, entries)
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
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant):
                self.assertNotIsInstance(node.value, float, f"line {node.lineno}")
            if isinstance(node, (ast.BinOp, ast.AugAssign)):
                self.assertNotIsInstance(node.op, ast.Div, f"line {node.lineno}")
            if isinstance(node, ast.Name):
                self.assertNotEqual(node.id, "float", f"line {node.lineno}")


if __name__ == "__main__":
    unittest.main()
