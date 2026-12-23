from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import evidence_pack_replay as replay


# The comparison's counts on the paired tuning cases, 32 direct and 38 indexed (both, neither, only larger, only smaller), direct then indexed.
EXPECTED_CELLS = [17, 15, 0, 0, 23, 15, 0, 0]


def passage(path, text, start=1, end=1):
    return {"path": path, "start_line": start, "end_line": end, "line": None,
            "text": text, "bytes": len(text.encode("utf-8"))}


def case(path=None, *, forbidden=(), negative=False):
    return {"id": "synthetic", "split": "tuning", "request": {"op": "search"}, "negative": negative,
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

    def test_paired_prefix_reports_a_lost_part_and_dropped_forbidden_case(self):
        early = passage("long.md", "x" * 4096)
        tail = passage("answer.md", "answer")
        q = case("answer.md", forbidden=["answer.md"])
        result = replay.paired_prefix([(q, {"units": [early, tail]})])
        self.assertEqual(result["lost_required_parts"], 1)
        self.assertEqual(result["complete_only_at_larger"], 1)
        self.assertEqual(result["forbidden_support_dropped"], 1)
        self.assertEqual(result["forbidden_support_added"], 0)
        self.assertEqual(result["changed_cases"][0]["id"], "synthetic")
        self.assertEqual((result["larger_bytes"], result["smaller_bytes"]), (6000, 4096))

    def paired_by_stub(self, table):
        """paired_prefix on cases whose measure() result at each budget is given: {id: {budget: measure result}}."""
        rows = [(dict(case(), id=name), {"units": []}) for name in table]
        with mock.patch.object(replay, "pack", lambda units, budget, policy: [budget]), \
                mock.patch.object(replay, "measure", lambda c, units: table[c["id"]][units[0]]):
            return replay.paired_prefix(rows)

    @staticmethod
    def outcome(complete, *, parts=0, forbidden=False, negative=False):
        return {"required_parts_found": parts, "complete_evidence": complete,
                "forbidden_support": forbidden, "negative_with_passages": negative}

    def test_a_case_complete_at_both_budgets_is_counted_at_both_only(self):
        both = self.outcome(True, parts=1)
        result = self.paired_by_stub({"a": {6000: both, 4096: both}})
        self.assertEqual([result[k] for k in ("complete_at_both", "complete_at_neither",
                                              "complete_only_at_larger", "complete_only_at_smaller")], [1, 0, 0, 0])
        self.assertEqual(result["changed_cases"], [])

    def test_a_case_complete_at_neither_budget_is_counted_at_neither_only(self):
        neither = self.outcome(False)
        result = self.paired_by_stub({"a": {6000: neither, 4096: neither}})
        self.assertEqual([result[k] for k in ("complete_at_both", "complete_at_neither",
                                              "complete_only_at_larger", "complete_only_at_smaller")], [0, 1, 0, 0])

    def test_a_case_complete_only_at_the_larger_budget_is_counted_there_only(self):
        result = self.paired_by_stub({"a": {6000: self.outcome(True, parts=1), 4096: self.outcome(False)}})
        self.assertEqual([result[k] for k in ("complete_at_both", "complete_at_neither",
                                              "complete_only_at_larger", "complete_only_at_smaller")], [0, 0, 1, 0])
        self.assertEqual(result["lost_required_parts"], 1)
        self.assertEqual([c["id"] for c in result["changed_cases"]], ["a"])

    def test_a_case_complete_only_at_the_smaller_budget_is_counted_there_only(self):
        # Impossible with real nested packs; the stub shows the count is not tied to the larger side.
        result = self.paired_by_stub({"a": {6000: self.outcome(False), 4096: self.outcome(True, parts=1)}})
        self.assertEqual([result[k] for k in ("complete_at_both", "complete_at_neither",
                                              "complete_only_at_larger", "complete_only_at_smaller")], [0, 0, 0, 1])
        self.assertEqual(result["lost_required_parts"], -1)

    def test_the_four_cells_hold_every_paired_case_once(self):
        done, none = self.outcome(True, parts=1), self.outcome(False)
        table = {"a": {6000: done, 4096: done}, "b": {6000: none, 4096: none}, "c": {6000: done, 4096: none},
                 "d": {6000: none, 4096: done}, "e": {6000: done, 4096: done}}
        result = self.paired_by_stub(table)
        cells = ("complete_at_both", "complete_at_neither", "complete_only_at_larger", "complete_only_at_smaller")
        self.assertEqual(result["paired_cases"], 5)
        self.assertEqual([result[k] for k in cells], [2, 1, 1, 1])
        self.assertEqual(sum(result[k] for k in cells), result["paired_cases"])

    def test_changed_cases_lists_a_forbidden_or_negative_change_with_no_part_lost(self):
        same = self.outcome(False)
        table = {"forbidden": {6000: same, 4096: dict(same, forbidden_support=True)},
                 "negative": {6000: dict(same, negative_with_passages=True), 4096: same},
                 "still": {6000: same, 4096: same}}
        result = self.paired_by_stub(table)
        self.assertEqual([c["id"] for c in result["changed_cases"]], ["forbidden", "negative"])
        self.assertEqual((result["forbidden_support_added"], result["forbidden_support_dropped"]), (1, 0))
        self.assertEqual(result["lost_required_parts"], 0)

    def test_a_request_error_or_a_case_not_expressible_is_not_a_paired_case(self):
        good = passage("answer.md", "answer")
        rows = [(case("answer.md"), {"units": [good]}), (case("answer.md"), None),
                (case("answer.md"), {"units": [good], "error": "example"})]
        result = replay.paired_prefix(rows)
        self.assertEqual((result["paired_cases"], result["complete_at_both"]), (1, 1))

    def test_a_case_outside_the_tuning_split_is_refused_by_the_comparison(self):
        outside = dict(case("answer.md"), id="outside", split="held_out")
        with self.assertRaises(ValueError) as caught:
            replay.paired_prefix([(case("answer.md"), {"units": []}), (outside, {"units": []})])
        self.assertNotIn("answer.md", str(caught.exception))
        # The guard stands before the skip of rows with no answer or an error.
        for answer in (None, {"units": [], "error": "example"}):
            with self.assertRaises(ValueError):
                replay.paired_prefix([(outside, answer)])

    def test_a_lost_part_in_an_incomplete_case_is_listed_and_a_forbidden_case_at_both_is_not_dropped(self):
        table = {"loses": {6000: self.outcome(False, parts=1), 4096: self.outcome(False, parts=0)},
                 "decoy": {6000: self.outcome(False, forbidden=True), 4096: self.outcome(False, forbidden=True)}}
        result = self.paired_by_stub(table)
        self.assertEqual([c["id"] for c in result["changed_cases"]], ["loses"])
        self.assertEqual(result["lost_required_parts"], 1)
        self.assertEqual((result["forbidden_support_dropped"], result["forbidden_support_added"]), (0, 0))
        self.assertEqual(result["complete_at_neither"], 2)

    def test_every_changed_case_entry_holds_exactly_the_documented_keys_and_nothing_of_the_case(self):
        none = self.outcome(False)
        table = {"lost": {6000: self.outcome(False, parts=1), 4096: none},
                 "forbidden": {6000: none, 4096: dict(none, forbidden_support=True)},
                 "negative": {6000: dict(none, negative_with_passages=True), 4096: none}}
        rows = []
        for name in table:
            q = dict(case("invented-answer.md"), id=name)
            q["request"] = {"op": "search", "query": "invented query words"}
            rows.append((q, {"units": []}))
        with mock.patch.object(replay, "pack", lambda units, budget, policy: [budget]), \
                mock.patch.object(replay, "measure", lambda c, units: table[c["id"]][units[0]]):
            result = replay.paired_prefix(rows)
        self.assertEqual([c["id"] for c in result["changed_cases"]], ["lost", "forbidden", "negative"])
        for entry in result["changed_cases"]:
            self.assertEqual(sorted(entry), ["complete", "forbidden_support", "id",
                                             "negative_with_passages", "required_parts_lost"])
        text = json.dumps(result)
        self.assertNotIn("invented query words", text)
        self.assertNotIn("invented-answer.md", text)

    def test_all_required_parts_must_fit(self):
        one = passage("a.md", "first")
        two = passage("b.md", "second")
        question = case("a.md")
        question["parts"].extend(case("b.md")["parts"])
        self.assertFalse(replay.measure(question, [one])["complete_evidence"])
        self.assertTrue(replay.measure(question, [one, two])["complete_evidence"])

    def test_bad_configuration_refused(self):
        for budget, policy in [(-1, "prefix"), (6000, "unknown")]:
            with self.assertRaises(ValueError):
                replay.pack([], budget, policy)


class StubbedAnswers:
    """The engine replaced by canned answers, so replay() and main() run with no searchd.

    Exactly one answer, the first on the faulty surface whose case has a required part, is replaced by `fault`:
    "valid" (a citation that matches the written file), "bad_text" (a citation whose text is not the file's),
    "bad_locator" (lines outside the file) or "error" (a request error). Every other answer is empty."""

    def __init__(self, surface, fault):
        self.surface, self.fault = surface, fault
        self.folder = None
        self.used = False
        self.run = mock.Mock()
        self.sent = {"direct": [], "index": []}

    def answer(self, surface, case):
        empty = {"units": [], "reported": replay.score.empty_reported(), "error": None}
        self.sent[surface].append(case["id"])
        if surface != self.surface or self.used or not case["parts"]:
            return empty
        self.used = True
        if self.fault == "error":
            return replay.score.error_answer("stub")
        path = case["parts"][0][0]["path"]
        lines = replay.score.split_lines((self.folder / path).read_text(encoding="utf-8"))
        unit = {"path": path, "start_line": 1, "end_line": 1, "line": None, "text": lines[0],
                "bytes": len(lines[0].encode("utf-8"))}
        if self.fault == "bad_text":
            unit["text"] = "text that the file does not hold"
        elif self.fault == "bad_locator":
            unit["end_line"] = unit["start_line"] = len(lines) + 5
        return dict(empty, units=[unit])

    def ask(self, binary, case, rp, ctx):
        self.folder = ctx["folder"]
        return self.answer("direct", case)

    def answer_from_tool(self, case, response, root):
        return self.answer("index", case)

    def patches(self):
        return mock.patch.multiple(
            replay.score, run=self.run, ask=self.ask,
            serve_batch=lambda binary, index, calls, cwd: [None] * len(calls),
            answer_from_tool=self.answer_from_tool)


class StubbedRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.binary = Path(self.tmp.name) / "searchd"
        self.binary.write_bytes(b"not an engine")
        self.scratch = Path(self.tmp.name) / "scratch"

    def run_main(self, stub, scratch=None):
        out, err = io.StringIO(), io.StringIO()
        with stub.patches(), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = replay.main(["--searchd", str(self.binary), "--scratch", str(scratch or self.scratch)])
        return status, out.getvalue(), err.getvalue()

    def test_a_matching_citation_is_counted_and_the_run_succeeds(self):
        status, out, _ = self.run_main(StubbedAnswers("direct", "valid"))
        self.assertEqual(status, 0)
        surfaces = json.loads(out)["surfaces"]
        self.assertEqual((surfaces["direct"]["citations_checked"], surfaces["direct"]["citations_invalid"]), (1, 0))
        self.assertEqual(surfaces["index"]["citations_checked"], 0)

    def test_a_citation_that_does_not_match_the_file_is_invalid_and_fails_the_run(self):
        for surface in ("direct", "index"):
            for fault in ("bad_text", "bad_locator"):
                with self.subTest(surface=surface, fault=fault):
                    with tempfile.TemporaryDirectory() as tmp:
                        status, out, _ = self.run_main(StubbedAnswers(surface, fault), Path(tmp) / "s")
                    self.assertEqual(status, 1)
                    surfaces = json.loads(out)["surfaces"]
                    self.assertEqual(surfaces[surface]["citations_invalid"], 1)
                    self.assertEqual(surfaces[surface]["citations_checked"], 1)
                    other = "index" if surface == "direct" else "direct"
                    self.assertEqual(surfaces[other]["citations_invalid"], 0)

    def test_a_request_error_is_counted_and_fails_the_run(self):
        for surface in ("direct", "index"):
            with self.subTest(surface=surface):
                with tempfile.TemporaryDirectory() as tmp:
                    status, out, _ = self.run_main(StubbedAnswers(surface, "error"), Path(tmp) / "s")
                self.assertEqual(status, 1)
                report = json.loads(out)["surfaces"]
                self.assertEqual(report[surface]["request_errors"], 1)
                self.assertEqual(report[surface]["citations_invalid"], 0)

    def test_only_tuning_cases_reach_the_engine_stubs(self):
        stub = StubbedAnswers("direct", "valid")
        _, out, _ = self.run_main(stub)
        doc = json.loads(replay.score.DEFAULT_CASES.read_text(encoding="utf-8"))
        tuning = {c["id"] for c in replay.score.mark_seen(doc["cases"]) if c["split"] == "tuning"}
        every = {c["id"] for c in doc["cases"]}
        self.assertEqual(len(tuning), 44)
        for surface, ids in stub.sent.items():
            # A case that cannot be said on a surface is not sent there, so the sent ids are inside the 44.
            self.assertEqual(sorted(set(ids) - tuning), [], surface)
            self.assertEqual(len(ids), len(set(ids)), surface)
            self.assertEqual(len(ids), json.loads(out)["surfaces"][surface]["paired_cases"], surface)
            self.assertEqual(json.loads(out)["surfaces"][surface]["tuning_cases"], 44, surface)
        self.assertEqual(sorted((set(stub.sent["direct"]) | set(stub.sent["index"])) & (every - tuning)), [])

    def test_a_non_empty_or_existing_file_scratch_is_refused_before_anything_is_written(self):
        folder = Path(self.tmp.name) / "occupied"
        folder.mkdir()
        (folder / "keep.txt").write_text("mine", encoding="utf-8")
        file_scratch = Path(self.tmp.name) / "a-file"
        file_scratch.write_text("mine", encoding="utf-8")
        for target in (folder, file_scratch):
            with self.subTest(target=target.name):
                stub = StubbedAnswers("direct", "valid")
                status, out, err = self.run_main(stub, target)
                self.assertEqual(status, 1)
                self.assertEqual(out, "")
                self.assertIn("evidence pack replay:", err)
                self.assertEqual(stub.sent, {"direct": [], "index": []})
                stub.run.assert_not_called()
        self.assertEqual([p.name for p in folder.iterdir()], ["keep.txt"])
        self.assertEqual((folder / "keep.txt").read_text(encoding="utf-8"), "mine")
        self.assertEqual(file_scratch.read_text(encoding="utf-8"), "mine")

    def test_a_case_with_a_must_not_cite_path_and_no_required_part_found_is_not_complete(self):
        decoy = passage("decoy.md", "decoy")
        with_part = case("answer.md", forbidden=["decoy.md"])
        no_part = case(forbidden=["decoy.md"])
        for question, units in ((with_part, [decoy]), (with_part, []), (no_part, [decoy]), (no_part, [])):
            result = replay.measure(question, units)
            self.assertFalse(result["complete_evidence"])
            self.assertEqual(result["required_parts_found"], 0)
        self.assertTrue(replay.measure(with_part, [passage("answer.md", "answer")])["complete_evidence"])
        self.assertTrue(replay.measure(with_part, [decoy])["forbidden_support"])


@unittest.skipIf(os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1", "SEARCH_SIMPLI_NO_ZIG=1")
class EndToEnd(unittest.TestCase):
    """replay() once against the real searchd (found as test_local_context_score finds it: SEARCHD_BINARY names
    one, else zig builds one; SEARCH_SIMPLI_NO_ZIG=1 skips). Held-out cases are compared by id only: nothing of
    them (query, answer, outcome) is printed or put in a message."""

    @classmethod
    def setUpClass(cls):
        override = os.environ.get("SEARCHD_BINARY")
        cls.binary_dir = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.binary_dir.cleanup)
        if override:
            cls.binary = Path(override)
        else:
            if shutil.which("zig") is None:
                raise AssertionError("zig is not on PATH and SEARCHD_BINARY is not set")
            prefix = Path(cls.binary_dir.name) / "prefix"
            built = subprocess.run(["zig", "build", "--prefix", str(prefix)], cwd=ROOT / "zig",
                                   capture_output=True, text=True, timeout=540)
            if built.returncode != 0:
                raise AssertionError("zig build failed:\n" + built.stderr)
            cls.binary = prefix / "bin" / "searchd"
        doc = json.loads(replay.score.DEFAULT_CASES.read_text(encoding="utf-8"))
        cases = replay.score.mark_seen(doc["cases"])
        cls.tuning = {c["id"] for c in cases if c["split"] == "tuning"}
        tuning_queries = {c["request"]["query"] for c in cases if c["split"] == "tuning"}
        # (id, query) of every case outside the tuning split whose query is not also a tuning case's.
        cls.outside = [(c["id"], c["request"]["query"]) for c in cases
                       if c["split"] != "tuning" and c["request"]["query"] not in tuning_queries]
        cls.runs = []
        for name in ("one", "two"):
            cls.runs.append(cls.observed_run(Path(cls.binary_dir.name) / name))

    @classmethod
    def observed_run(cls, scratch):
        """replay() with every call that leaves the script recorded: case ids asked, strings sent."""
        score = replay.score
        ids, strings = {"direct": [], "index": []}, []
        real = {name: getattr(score, name) for name in ("ask", "tool_call", "run", "serve_batch")}

        def ask(binary, case, rp, ctx):
            ids["direct"].append(case["id"])
            return real["ask"](binary, case, rp, ctx)

        def tool_call(case, rp, root, ctx):
            ids["index"].append(case["id"])
            return real["tool_call"](case, rp, root, ctx)

        def run(binary, args, cwd, check=True):
            strings.extend(args)
            return real["run"](binary, args, cwd, check)

        def serve_batch(binary, index, calls, cwd):
            for _, params in calls:
                strings.extend(v for v in params.values() if isinstance(v, str))
            return real["serve_batch"](binary, index, calls, cwd)

        with mock.patch.multiple(score, ask=ask, tool_call=tool_call, run=run, serve_batch=serve_batch):
            report = replay.replay(cls.binary, scratch)
        return report, ids, strings

    # Every assertion below that reads a figure of the run is a plain truth test with a fixed message: when a run
    # has scored cases outside the tuning split (a plant, or a regression), nothing of them may reach the output.

    def test_only_the_44_tuning_ids_are_sent_and_scored_never_a_held_out_one(self):
        self.assertEqual(len(self.tuning), 44)
        for report, ids, strings in self.runs:
            for surface in ("direct", "index"):
                sent, row = ids[surface], report["surfaces"][surface]
                self.assertEqual(sorted(set(sent) - self.tuning), [], f"{surface}: ids sent that are not tuning")
                self.assertTrue(len(sent) == len(set(sent)), f"{surface}: a case id was sent twice")
                self.assertTrue(row["tuning_cases"] == 44, f"{surface}: the scored cases are not the 44")
                self.assertTrue(len(sent) == row["paired_cases"] + row["request_errors"],
                                f"{surface}: sent cases and scored cases differ")
                self.assertTrue(len(sent) + row["not_expressible"] == 44,
                                f"{surface}: sent and not-expressible cases are not the 44")
            self.assertTrue(self.outside)  # the comparison below has something to find
            self.assertTrue(len(strings) > 44)  # and the recorder saw the queries leave
            leaked = sorted(i for i, query in self.outside if query in set(strings))
            self.assertEqual(leaked, [], "ids of cases outside the tuning split whose query was sent")

    def test_no_request_error_and_every_citation_checked_is_valid(self):
        for report, _, _ in self.runs:
            for surface in ("direct", "index"):
                row = report["surfaces"][surface]
                self.assertTrue(row["request_errors"] == 0, f"{surface}: a request failed")
                self.assertTrue(row["citations_invalid"] == 0, f"{surface}: a citation is invalid")

    def test_the_counts_of_the_note_table(self):
        report = self.runs[0][0]
        complete = {s: [report["surfaces"][s]["budgets"][b]["prefix"]["complete_evidence"]
                        for b in ("2048", "4096", "6000")] for s in ("direct", "index")}
        self.assertTrue(complete == {"direct": [15, 17, 17], "index": [21, 23, 23]},
                        "the complete-evidence counts differ from the note's table")
        self.assertTrue(report["surfaces"]["direct"]["citations_checked"] == 132, "direct citations checked")
        self.assertTrue(report["surfaces"]["index"]["citations_checked"] == 139, "indexed citations checked")
        for surface in ("direct", "index"):
            self.assertTrue(report["surfaces"][surface]["cases_with_required_parts"] == 38,
                            f"{surface}: cases with required parts")

    def test_the_budget_comparison_counts_on_each_surface_and_names_only_tuning_ids(self):
        report = self.runs[0][0]
        cells = ("complete_at_both", "complete_at_neither", "complete_only_at_larger", "complete_only_at_smaller")
        for surface in ("direct", "index"):
            row = report["surfaces"][surface]
            pair = row["paired_prefix"]
            self.assertTrue(pair["paired_cases"] == row["paired_cases"], f"{surface}: paired cases")
            self.assertTrue(sum(pair[k] for k in cells) == pair["paired_cases"], f"{surface}: a case in two cells")
            self.assertTrue(pair["complete_at_both"] == row["budgets"]["4096"]["prefix"]["complete_evidence"],
                            f"{surface}: complete at both differs from the 4,096 count")
            self.assertTrue(pair["complete_at_both"] == row["budgets"]["6000"]["prefix"]["complete_evidence"],
                            f"{surface}: complete at both differs from the 6,000 count")
            self.assertTrue(pair["complete_only_at_smaller"] == 0 and pair["forbidden_support_added"] == 0,
                            f"{surface}: a gain at the smaller budget")
            self.assertTrue(pair["lost_required_parts"] == 0, f"{surface}: required parts lost")
            self.assertTrue(pair["forbidden_support_dropped"] == 0, f"{surface}: forbidden support dropped")
            self.assertTrue(pair["changed_cases"] == [], f"{surface}: a case changed between the budgets")
            self.assertEqual(sorted({c["id"] for c in pair["changed_cases"]} - self.tuning), [])
        self.assertTrue([report["surfaces"][s]["paired_prefix"][k] for s in ("direct", "index") for k in cells]
                        == EXPECTED_CELLS, "the comparison's four counts differ from the note's")

    def test_two_runs_in_two_empty_folders_give_the_same_report(self):
        self.assertTrue(json.dumps(self.runs[0][0], sort_keys=True) == json.dumps(self.runs[1][0], sort_keys=True),
                        "the two reports differ")
        self.assertTrue(self.binary_dir.name not in json.dumps(self.runs[0][0]), "the report holds a path")


if __name__ == "__main__":
    unittest.main()
