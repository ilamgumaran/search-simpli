from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import evidence_pack_replay as replay


def passage(path, text, start=1, end=1):
    return {"path": path, "start_line": start, "end_line": end, "line": None,
            "text": text, "bytes": len(text.encode("utf-8"))}


def case(path=None, *, forbidden=(), negative=False):
    return {"id": "synthetic", "request": {"op": "search"}, "negative": negative,
            "parts": [] if path is None else [[{"path": path, "start_line": 1, "end_line": 1}]],
            "must_not_cite": list(forbidden), "coverage": {"not_filterable": [], "files": []}}


class EvidencePackTests(unittest.TestCase):
    def test_prefix_stops_and_backfill_keeps_order_and_citations(self):
        first = passage("first.md", "ab")
        large = passage("large.md", "x" * 5)
        last = passage("last.md", "cd")
        units = [first, large, last]
        self.assertEqual(replay.pack(units, 4, "prefix"), [first])
        actual = replay.pack(units, 4, "backfill")
        self.assertEqual(actual, [first, last])
        self.assertIs(actual[0], first)
        self.assertIs(actual[1], last)
        self.assertEqual(units, [first, large, last])

    def test_exact_duplicates_do_not_spend_budget_but_other_citations_remain(self):
        a = passage("a.txt", "abc")
        other_file = passage("b.txt", "abc")
        other_line = passage("a.txt", "abc", start=5, end=5)
        units = [a, a.copy(), other_file, other_line]
        self.assertEqual(replay.pack(units, 9, "backfill"), [a, a, other_file])
        self.assertEqual(replay.pack(units, 9, "dedup_backfill"), [a, other_file, other_line])

    def test_bytes_and_scan_newline(self):
        a = passage("a.txt", "அ")
        b = replay.score.scan_units({"hits": [{"path": "b.txt", "text": "é", "line": 1}]}, "")[0]
        self.assertEqual((a["bytes"], b["bytes"]), (3, 3))
        for policy in replay.POLICIES:
            self.assertEqual(replay.pack([a, b], 2, policy), [])
            self.assertEqual(replay.pack([a, b], 3, policy), [a])
            self.assertEqual(replay.pack([a, b], 6, policy), [a, b])

    def test_paired_report_counts_gain_and_new_forbidden_independently(self):
        oversized = passage("long.md", "x" * 2049)
        good = passage("answer.md", "answer")
        forbidden = passage("decoy.md", "decoy")
        rows = [
            (case("answer.md"), {"units": [oversized, good]}),
            (case("answer.md", forbidden=["decoy.md"]), {"units": [oversized, forbidden]}),
            (case(negative=True), {"units": [oversized, forbidden]}),
            (case("answer.md"), None),
            (case("answer.md"), {"units": [], "error": "example"}),
        ]
        result = replay.summarize(rows)["2048"]["dedup_backfill"]
        self.assertEqual(result["complete_gains_vs_prefix"], 1)
        self.assertEqual(result["complete_losses_vs_prefix"], 0)
        self.assertEqual(result["new_forbidden_vs_prefix"], 1)
        self.assertEqual(result["new_negatives_with_passages_vs_prefix"], 1)

    def test_all_required_parts_must_fit(self):
        one = passage("a.md", "first")
        two = passage("b.md", "second")
        question = case("a.md")
        question["parts"].extend(case("b.md")["parts"])
        self.assertFalse(replay.measure(question, [one])["complete_evidence"])
        self.assertTrue(replay.measure(question, [one, two])["complete_evidence"])

    def test_paired_prefix_reports_a_lost_part_and_dropped_forbidden_case(self):
        early = passage("long.md", "x" * 4096)
        tail = passage("answer.md", "answer")
        q = case("answer.md", forbidden=["answer.md"])
        q["coverage"]["files"] = [{"path": "unreadable.txt"}]
        result = replay.paired_prefix([(q, {"units": [early, tail], "reported": replay.score.empty_reported()})])
        self.assertEqual(result["lost_required_parts"], 1)
        self.assertEqual(result["complete_cases_lost"], 1)
        self.assertEqual(result["forbidden_support_dropped"], 1)
        self.assertEqual(result["forbidden_support_added"], 0)
        self.assertEqual(result["cases_without_incomplete_disclosure"], 1)
        self.assertEqual(result["changed_cases"][0]["id"], "synthetic")

    def test_replay_never_sends_blind_cases_and_refuses_invalid_citations(self):
        cases = [dict(case(), id="demo-tuning", split="tuning"),
                 dict(case(), id=replay.score.SEEN_HELD_OUT[0], split="held_out"),
                 dict(case(), id="demo-blind", split="held_out")]
        doc = {"schema": replay.score.CASES_SCHEMA, "cases": cases,
               "folder": {"folder_sha256": "example"}}
        fake = {"units": [passage("nonexistent.md", "x")], "reported": replay.score.empty_reported()}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            fixture, binary = tmp / "cases.json", tmp / "searchd"
            fixture.write_text(json.dumps(doc), encoding="utf-8")
            binary.write_bytes(b"stub")
            with patch.object(replay.score, "DEFAULT_CASES", fixture), \
                    patch.object(replay.score.gen, "build_plan", return_value=SimpleNamespace(mtimes={})), \
                    patch.object(replay.score.gen, "write_corpus", return_value=SimpleNamespace(plan=None)), \
                    patch.object(replay.score.gen, "corpus_digest", return_value="example"), \
                    patch.object(replay.score, "write_changes"), patch.object(replay.score, "run"), \
                    patch.object(replay.score, "ask", return_value=fake) as ask, \
                    patch.object(replay.score, "tool_call", return_value=("search_knowledge", {})) as tool, \
                    patch.object(replay.score, "serve_batch", return_value=iter([{}, {}])), \
                    patch.object(replay.score, "answer_from_tool", return_value=fake), \
                    redirect_stdout(io.StringIO()) as report:
                rc = replay.main(["--searchd", str(binary), "--scratch", str(tmp / "scratch")])
        expected = ["demo-tuning", replay.score.SEEN_HELD_OUT[0]]
        self.assertEqual([call.args[1]["id"] for call in ask.call_args_list], expected)
        self.assertEqual([call.args[0]["id"] for call in tool.call_args_list], expected)
        self.assertEqual(rc, 1)
        self.assertEqual(json.loads(report.getvalue())["surfaces"]["direct"]["citations_invalid"], 2)

    def test_bad_configuration_refused(self):
        for budget, policy in [(-1, "prefix"), (6000, "unknown")]:
            with self.assertRaises(ValueError):
                replay.pack([], budget, policy)


if __name__ == "__main__":
    unittest.main()
