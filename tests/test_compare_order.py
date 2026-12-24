"""S9-T11 parts 3 and 4: the order report and the fields that may differ
(`scripts/compare_order.py`), on made answers. No engine is needed; all
content is invented."""

import io
import json
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compare_order  # noqa: E402


def f32(bits: int) -> float:
    return struct.unpack(">f", struct.pack(">I", bits))[0]


def answer(*rows, **extra) -> bytes:
    """An answer of (chunk, path, score) rows, as `query --json` prints one."""
    results = [{"chunk_id": c, "path": p, "start_line": 1, "end_line": 2, "score": s} for c, p, s in rows]
    return json.dumps({"results": results, **extra}, separators=(",", ":")).encode()


class Holder:
    def __init__(self, **items):
        self.items = items


class UlpTests(unittest.TestCase):
    def test_made_pairs_are_0_1_4_and_5_units_apart(self) -> None:
        for units in (0, 1, 4, 5):
            self.assertEqual(compare_order.ulps(f32(0x3FC00000), f32(0x3FC00000 + units)), units)
            self.assertEqual(compare_order.ulps(f32(0x3FC00000 + units), f32(0x3FC00000)), units)

    def test_across_a_power_of_two(self) -> None:
        # below 2.0 a unit is half as large as above it
        for below, above, units in ((0x40000000, 0x40000000, 0), (0x3FFFFFFF, 0x40000000, 1),
                                    (0x3FFFFFFE, 0x40000002, 4), (0x3FFFFFFD, 0x40000002, 5)):
            self.assertEqual(compare_order.ulps(f32(below), f32(above)), units)
        self.assertEqual(f32(0x3FFFFFFF), 2.0 - 2.0 ** -23)

    def test_the_smallest_numbers(self) -> None:
        for low, high, units in ((0, 0, 0), (0, 1, 1), (1, 5, 4), (0, 5, 5), (0x007FFFFF, 0x00800000, 1)):
            self.assertEqual(compare_order.ulps(f32(low), f32(high)), units)
        self.assertEqual(compare_order.ulps(f32(0x80000000), f32(0)), 0)  # minus zero and zero
        self.assertEqual(compare_order.ulps(f32(0x80000001), f32(1)), 2)

    def test_a_score_as_searchd_prints_it_keeps_its_bits(self) -> None:
        hits = compare_order.hits_of(b'{"results":[{"chunk_id":"c","path":"p","score":1.5000001e0}]}')
        self.assertEqual(compare_order.float_bits(hits[0].score), 0x3FC00001)


class OrderTests(unittest.TestCase):
    OLD = (("a", "one.md", f32(0x3FC00001)), ("b", "one.md", 1.5), ("c", "two.md", 1.25), ("d", "three.md", 1.0))

    def found(self, *new):
        return compare_order.order_of(compare_order.hits_of(answer(*self.OLD)), compare_order.hits_of(answer(*new)))

    def test_a_swap_inside_one_file_stands_apart_from_one_of_two_files(self) -> None:
        a, b, c, d = self.OLD
        found = self.found(b, a, d, c)
        self.assertEqual(found["places"], [1, 2, 3, 4])
        self.assertEqual(len(found["one file"]), 1)
        self.assertEqual(len(found["two files"]), 1)
        self.assertIn("places 1,2 -> 2,1: one.md:1-2 and one.md:1-2; old 1.5000001192092896 0x3fc00001 | 1.5 0x3fc00000, 1 ulp",
                      found["one file"][0])
        self.assertIn("two.md:1-2 and three.md:1-2", found["two files"][0])
        self.assertIn("old 1.25 0x3fa00000 | 1.0 0x3f800000, 2097152 ulp", found["two files"][0])

    def test_a_score_that_moves_without_a_change_of_place(self) -> None:
        a, b, c, d = self.OLD
        found = self.found(a, b, (c[0], c[1], f32(0x3FA00005)), d)
        self.assertEqual(found["places"], [3])
        self.assertEqual(found["moved"], ["place 3 -> 3: two.md:1-2; old 1.25 0x3fa00000; "
                                          "new 1.2500005960464478 0x3fa00005; 5 ulp"])
        self.assertEqual(found["one file"] + found["two files"] + found["one list only"], [])

    def test_another_passage_of_the_same_file_is_a_pair_of_one_file(self) -> None:
        a, b, c, d = self.OLD
        found = self.found(a, b, ("e", "two.md", 1.25), ("f", "four.md", 1.0))
        self.assertIn("two.md:1-2 replaced by two.md:1-2; old 1.25 0x3fa00000; new 1.25 0x3fa00000; 0 ulp",
                      found["one file"][0])
        self.assertEqual(found["one list only"], ["old place 4: three.md:1-2 1.0 0x3f800000",
                                                  "new place 4: four.md:1-2 1.0 0x3f800000"])

    def test_the_lists_of_every_door_are_read(self) -> None:
        row = {"chunk_id": "c", "citation": {"path": "r/p.md", "start_line": 1, "end_line": 1}, "root_id": "r"}
        ranked = {"results": [dict(row, ranking={"lexical": {"score": 2.0}})]}
        for doc in ({"evidence": [dict(row, score=2.0)]}, {"hits": [dict(row, score=2.0)]},
                    {"jsonrpc": "2.0", "result": ranked}, {"result": {"structuredContent": ranked}}):
            self.assertEqual([h.score for h in compare_order.hits_of(json.dumps(doc).encode())], [2.0])
        self.assertIsNone(compare_order.hits_of(b'{"error":{"code":-1}}'))
        self.assertIsNone(compare_order.hits_of(b"query: a (text)\n1. p.md score=1.0\n"))


class Bm25Tests(unittest.TestCase):
    """Ruling 16: in `content` `score` is the fused rank's, not BM25."""

    @staticmethod
    def row(chunk: str, score: float, **extra) -> dict:
        return {"chunk_id": chunk, "path": f"{chunk}.md", "score": score, **extra}

    def scores(self, *rows) -> list[float]:
        return [h.score for h in compare_order.hits_of(json.dumps({"results": list(rows)}).encode())]

    def test_bm25_is_read_where_the_row_has_it(self) -> None:
        lexical = {"lexical": {"score": 3.0}}
        self.assertEqual(self.scores(self.row("a", 0.5, lexical_score=2.0),
                                     self.row("b", 0.25, ranking=lexical),
                                     self.row("c", 4.0, ranking=dict(lexical, filename={"score": 1.0}))),
                         [2.0, 3.0, 4.0])

    def test_two_rows_of_equal_bm25_that_change_places_are_0_apart(self) -> None:
        a = self.row("a", f32(0x3C8421C8), ranking={"lexical": {"score": 2.5}})
        b = self.row("b", f32(0x3C842108), ranking={"lexical": {"score": 2.5}})
        second = dict(b, score=a["score"]), dict(a, score=b["score"])
        found = compare_order.order_of(*(compare_order.hits_of(json.dumps({"results": rows}).encode())
                                         for rows in ([a, b], list(second))))
        self.assertEqual(found["places"], [1, 2])
        self.assertEqual(found["moved"], [])
        self.assertIn("2.5 0x40200000, 0 ulp; new 2.5 0x40200000 | 2.5 0x40200000, 0 ulp", found["two files"][0])


class MayDifferTests(unittest.TestCase):
    def same(self, a: bytes, b: bytes, *names) -> bool:
        return compare_order.set_aside(a, names) == compare_order.set_aside(b, names)

    def test_only_the_named_field_is_set_aside(self) -> None:
        a = b'{"generation":1,"deep":[{"generation":1,"n":2}]}\n--stderr--\n\n--exit 0\n'
        b = a.replace(b'"generation":1', b'"generation":7')
        self.assertFalse(self.same(a, b))
        self.assertTrue(self.same(a, b, "generation"))
        self.assertFalse(self.same(a, b.replace(b'"n":2', b'"n":3'), "generation"))
        self.assertFalse(self.same(a, b.replace(b"--exit 0", b"--exit 1"), "generation"))

    def test_a_field_missing_on_one_side_still_differs(self) -> None:
        self.assertFalse(self.same(b'{"generation":1,"n":2}', b'{"n":2}', "generation"))

    def test_a_passage_that_holds_the_field_is_text_and_not_a_field(self) -> None:
        a = json.dumps({"content": '{"generation": 1}', "generation": 3}).encode()
        b = json.dumps({"content": '{"generation": 2}', "generation": 3}).encode()
        self.assertFalse(self.same(a, b, "generation"))

    def test_inside_the_text_block_of_an_mcp_result(self) -> None:
        def mcp(generation: int, content: str) -> bytes:
            inner = {"generation": generation, "content": content}
            return json.dumps({"result": {"content": [{"type": "text", "text": json.dumps(inner)}],
                                          "structuredContent": inner}}).encode()
        words = 'quotes " and \\ and é and 😀'
        self.assertTrue(self.same(mcp(1, words), mcp(2, words), "generation"))
        self.assertFalse(self.same(mcp(1, words), mcp(2, words + "x"), "generation"))


class ReportTests(unittest.TestCase):
    def test_a_held_out_answer_gives_its_key_and_no_row(self) -> None:
        a, b = ("a", "hidden-a.md", 2.0), ("b", "hidden-b.md", 1.0)
        answers = {"A": Holder(held=answer(a, b), open=answer(a, b)), "B": Holder(held=answer(b, a), open=answer(b, a))}
        out = io.StringIO()
        compare_order.order_report(answers, [], {"held": "case-1"}, out)
        text = out.getvalue()
        self.assertIn("held-out answers, rows withheld: 1\n  held: order or scores changed", text)
        self.assertIn("pairs of two files: 1\n  open: places 1,2 -> 2,1", text)
        self.assertNotIn("held: places", text)


if __name__ == "__main__":
    unittest.main()
