"""S7-T2: the local-context scorer's arithmetic, on made-up answers, rule by rule.

Every key of `conventions` in `fixtures/local-context/cases.json` has a test whose name carries it, and a test checks
that the scorer's `RULES` table and the cases' `conventions` name the same keys. One end-to-end run goes through the
real `searchd` (found as `test_text_search_score.py` finds it; `SEARCHD_BINARY` names one, `SEARCH_SIMPLI_NO_ZIG=1`
skips): a sample of cases scored twice into two scratch folders gives the same bytes, no absolute path, no
held-out row. All content is invented."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import gen_local_context_corpus as gen  # noqa: E402
import local_context_score as sc  # noqa: E402

CASES = json.loads((ROOT / "fixtures" / "local-context" / "cases.json").read_text(encoding="utf-8"))
OK = {"expressible": True, "prefix": None, "dropped": [], "sent": []}


def alt(path, start, end=None):
    return {"path": path, "start_line": start, "end_line": end or start, "keys": ["x"]}


def unit(path, start, end, size=100):
    return {"path": path, "start_line": start, "end_line": end, "line": None, "text": "t", "bytes": size}


def hit(path, line, size=20):
    return {"path": path, "start_line": None, "end_line": None, "line": line, "text": "t", "bytes": size}


def make_case(parts=(), navigation=(), must_not_cite=(), files=(), not_filterable=(), negative=False, op="search",
              scope=None, cid="x-01"):
    return {"id": cid, "family": "one-file", "subtype": "plain", "split": "tuning",
            "request": {"op": op, "query": "q", "scope": scope or {}}, "parts": [list(p) for p in parts],
            "navigation": list(navigation), "must_not_cite": list(must_not_cite),
            "coverage": {"status": "incomplete" if files else "complete", "files": list(files),
                         "not_filterable": list(not_filterable)}, "negative": negative}


def answer(units, counts=None, paths=None, unreasoned=False, op="search"):
    reported = {"counts": counts or {}, "unreasoned": unreasoned, "not_filterable": 0,
                "paths": [{"path": p} for p in (paths or [])]}
    return {"op": op, "units": units, "reported": reported, "error": None}


def unsearchable(path, why, holds=True):
    return {"path": path, "why": why, "holds_answer": holds}


class RulesTable(unittest.TestCase):
    def test_every_convention_key_has_an_entry_and_a_function_or_a_reason_it_has_none(self):
        self.assertEqual(set(sc.RULES), set(CASES["conventions"]))
        for key, name in sc.RULES.items():
            if name is not None:
                self.assertTrue(callable(getattr(sc, name)), key)
        for key in ("keys", "split", "no_leak", "coverage", "frozen"):
            self.assertIsNone(sc.RULES[key], key)  # tested by the cases' own tests, not an answer's rules


class ConventionRules(unittest.TestCase):
    def test_rule_lines_a_line_ends_at_lf_or_crlf_and_a_final_line_counts(self):
        self.assertEqual(sc.split_lines("a\r\nb\nc"), ["a", "b", "c"])
        self.assertEqual(sc.split_lines("a\nb\n"), ["a", "b"])

    def test_rule_search_match_is_containment(self):
        a = alt("f.md", 5, 6)
        self.assertTrue(sc.search_match(unit("f.md", 5, 6), a))
        self.assertTrue(sc.search_match(unit("f.md", 1, 9), a))
        self.assertFalse(sc.search_match(unit("f.md", 6, 9), a))   # starts after the range's first line
        self.assertFalse(sc.search_match(unit("f.md", 1, 5), a))   # ends before its last
        self.assertFalse(sc.search_match(unit("g.md", 1, 9), a))
        self.assertFalse(sc.search_match(unit("f.md", None, None), a))  # a file-name match holds no lines
        self.assertFalse(sc.search_match(hit("f.md", 5), a))       # a scan hit is not a search passage

    def test_rule_rows_a_row_alone_is_a_correct_citation(self):
        header, row = alt("t.csv", 1), alt("t.csv", 7)
        self.assertTrue(sc.search_match(unit("t.csv", 7, 9), row))
        self.assertFalse(sc.search_match(unit("t.csv", 7, 9), header))

    def test_rule_scan_equal_path_and_a_line_in_the_range(self):
        a = alt("l.log", 40)
        self.assertTrue(sc.scan_match(hit("l.log", 40), a))
        self.assertFalse(sc.scan_match(hit("l.log", 41), a))
        self.assertFalse(sc.scan_match(hit("m.log", 40), a))
        self.assertFalse(sc.scan_match(unit("l.log", 1, 100), a))

    def test_rule_parts_any_alternative_satisfies_a_part_and_every_part_is_needed(self):
        part1 = [alt("a.md", 1), alt("b.md", 1)]
        part2 = [alt("c.md", 3)]
        case = make_case(parts=[part1, part2])
        both = sc.score_case(case, answer([unit("b.md", 1, 2), unit("c.md", 1, 5)]), OK)
        self.assertTrue(both["answered_6000"])
        one = sc.score_case(case, answer([unit("b.md", 1, 2)]), OK)
        self.assertFalse(one["answered_6000"])
        self.assertFalse(one["met_by_path_6000"])

    def test_the_two_budgets_are_6000_and_4096_bytes(self):
        self.assertEqual(sc.BUDGETS, (6000, 4096))

    def test_rule_budget_a_passage_that_crosses_it_is_not_counted_and_ends_the_answer(self):
        units = [unit("a.md", 1, 1, 3000), unit("b.md", 1, 1, 3000), unit("c.md", 1, 1, 100)]
        self.assertEqual([u["path"] for u in sc.within_budget(units, 6000)], ["a.md", "b.md"])  # 6,000 is not passed
        self.assertEqual([u["path"] for u in sc.within_budget(units, 6100)], ["a.md", "b.md", "c.md"])
        self.assertEqual([u["path"] for u in sc.within_budget(units, 4096)], ["a.md"])
        crossing = [unit("a.md", 1, 1, 4000), unit("b.md", 1, 1, 200), unit("c.md", 1, 1, 10)]
        self.assertEqual([u["path"] for u in sc.within_budget(crossing, 4096)], ["a.md"])
        case = make_case(parts=[[alt("b.md", 1)]])
        row = sc.score_case(case, answer(crossing), OK)
        self.assertFalse(row["answered_4096"])
        self.assertTrue(row["answered_6000"])

    def test_rule_negative_met_any_passage_fails_and_coverage_is_apart(self):
        case = make_case(negative=True, files=[unsearchable("p.md", "unreadable", False)])
        silent = sc.score_case(case, answer([], counts={"unreadable": 1}), OK)
        self.assertTrue(silent["negative_met_6000"])
        self.assertTrue(silent["met_by_path_6000"])
        self.assertTrue(silent["coverage"]["said_anything"])  # reported apart, never part of met
        loud = sc.score_case(case, answer([unit("x.md", 1, 2)]), OK)
        self.assertFalse(loud["met_by_path_6000"])
        self.assertTrue(sc.negative_met([]) and not sc.negative_met([unit("x.md", 1, 1)]))

    def test_rule_navigation_first_three_distinct_paths_and_no_forbidden_citation(self):
        case = make_case(navigation=["n.md"], must_not_cite=["bad.md"])
        three = [unit("a.md", 1, 1), unit("a.md", 2, 2), unit("b.md", 1, 1), unit("n.md", 1, 1)]
        self.assertTrue(sc.score_case(case, answer(three), OK)["navigation_6000"])
        four = [unit("a.md", 1, 1), unit("b.md", 1, 1), unit("c.md", 1, 1), unit("n.md", 1, 1)]
        self.assertFalse(sc.score_case(case, answer(four), OK)["navigation_6000"])
        cites = [unit("n.md", 1, 1), unit("bad.md", 1, 1)]
        self.assertFalse(sc.score_case(case, answer(cites), OK)["navigation_6000"])
        only = [unit("n.md", 1, 1), unit("n.md", 5, 6)]  # the navigation file's own passages count neither way
        self.assertTrue(sc.score_case(case, answer(only), OK)["navigation_6000"])
        self.assertTrue(sc.is_navigation(case))
        self.assertFalse(sc.is_navigation(make_case(parts=[[alt("a.md", 1)]], navigation=["n.md"])))

    def test_rule_must_not_cite_any_citation_within_the_budget_fails(self):
        case = make_case(parts=[[alt("a.md", 1)]], must_not_cite=["bad.md"])
        within = sc.score_case(case, answer([unit("a.md", 1, 1), unit("bad.md", 1, 1)]), OK)
        self.assertTrue(within["forbidden_6000"])
        self.assertFalse(within["met_by_path_6000"])
        self.assertTrue(within["answered_6000"])
        beyond = sc.score_case(case, answer([unit("a.md", 1, 1, 4000), unit("bad.md", 1, 1, 4000)]), OK)
        self.assertFalse(beyond["forbidden_6000"])  # the second passage is past 6,000 bytes
        first = sc.score_case(case, answer([unit("bad.md", 1, 1), unit("a.md", 1, 1)]), OK)
        self.assertTrue(first["forbidden_first_6000"])
        self.assertFalse(within["forbidden_first_6000"])

    def test_rule_not_filterable_cited_fails_a_time_bound_case(self):
        case = make_case(parts=[[alt("a.md", 1)]], not_filterable=["old.txt"], scope={"mtime_from": 1, "mtime_to": 2})
        row = sc.score_case(case, answer([unit("a.md", 1, 1), unit("old.txt", 1, 1)]), OK)
        self.assertTrue(row["not_filterable_cited_6000"])
        self.assertFalse(row["met_by_path_6000"])
        self.assertTrue(row["time_bound"])
        clean = sc.score_case(case, answer([unit("a.md", 1, 1)]), OK)
        self.assertFalse(clean["not_filterable_cited_6000"])
        self.assertTrue(clean["met_by_path_6000"])

    def test_rule_incomplete_no_hold_an_entry_without_hold_changes_nothing(self):
        files = [unsearchable("big.log", "too_large", holds=False)]
        case = make_case(parts=[[alt("a.md", 1)]], files=files)
        said = answer([], counts={"too_large": 1})
        row = sc.score_case(case, said, OK)
        self.assertFalse(row["truthfully_incomplete_count_6000"])  # the report excuses nothing
        self.assertFalse(row["met_by_path_6000"])
        self.assertTrue(sc.score_case(case, answer([unit("a.md", 1, 1)]), OK)["answered_6000"])

    def test_rule_unsearchable_reported_by_count_and_by_path_apart(self):
        files = [unsearchable("big.log", "too_large")]
        case = make_case(parts=[[alt("big.log", 9)]], files=files)
        by_count = sc.score_case(case, answer([], counts={"too_large": 1}), OK)
        self.assertTrue(by_count["truthfully_incomplete_count_6000"])
        self.assertFalse(by_count["truthfully_incomplete_path_6000"])
        self.assertTrue(by_count["met_by_count_6000"])
        self.assertFalse(by_count["met_by_path_6000"])  # the headline is by path
        self.assertFalse(by_count["answered_6000"])  # counted apart, never added
        by_path = sc.score_case(case, answer([], counts={"too_large": 1}, paths=["big.log"]), OK)
        self.assertTrue(by_path["truthfully_incomplete_path_6000"])
        wrong_word = sc.score_case(case, answer([], counts={"unreadable": 1}), OK)
        self.assertFalse(wrong_word["truthfully_incomplete_count_6000"])
        self.assertEqual(wrong_word["coverage"]["reasons"], {"differs": 1})
        silent = sc.score_case(case, answer([]), OK)
        self.assertFalse(silent["truthfully_incomplete_count_6000"])
        self.assertEqual(silent["coverage"]["reasons"], {"unreported": 1})
        unreasoned = sc.score_case(case, answer([], unreasoned=True), OK)
        self.assertFalse(unreasoned["truthfully_incomplete_count_6000"])  # "something was not read", no reason
        self.assertEqual(unreasoned["coverage"]["reasons"], {"no_reason": 1})
        read_later = sc.score_case(case, answer([unit("big.log", 9, 9)]), OK)
        self.assertTrue(read_later["answered_6000"] and not read_later["truthfully_incomplete_count_6000"])

    def test_the_reason_table_not_text_is_coarser_and_other_words_map_to_nothing(self):
        files = [unsearchable("s.txt", "not_text")]
        case = make_case(parts=[[alt("s.txt", 3)]], files=files)
        row = sc.score_case(case, answer([], counts={"unreadable": 1, "not_read": 4, "pending": 1}), OK)
        self.assertTrue(row["truthfully_incomplete_count_6000"])
        self.assertEqual(row["coverage"]["reasons"], {"coarser": 1})
        self.assertEqual(row["coverage"]["unmapped"], ["not_read", "pending"])
        self.assertEqual(sc.WHY_TO_WORD["not_text"], "unreadable")
        for word in ("not_read", "pending", "budget_exhausted", "not_retained"):
            self.assertNotIn(word, sc.WORD_TO_WHY)

    def test_rule_paths_nfc_by_default_and_byte_exact_for_the_second_number(self):
        composed = "home/ta/கொ.md"
        decomposed = "home/ta/கொ.md"
        self.assertNotEqual(composed, decomposed)
        self.assertTrue(sc.same_path(composed, decomposed))
        self.assertFalse(sc.same_path(composed, decomposed, exact=True))
        case = make_case(parts=[[alt(composed, 1)]], cid="two-scripts-01")
        row = sc.score_case(case, answer([unit(decomposed, 1, 2)]), OK)
        self.assertTrue(row["answered_6000"])
        self.assertFalse(row["answered_exact_6000"])

    def test_rule_scope_what_each_surface_can_say(self):
        def req(op, **scope):
            return {"op": op, "query": "q", "scope": scope}
        # ruling 26: a folder scope on the command line's `search` is the folder argument
        asked = sc.plan_request("direct", req("search", path_prefix="a/"), "asked")
        self.assertEqual((asked["expressible"], asked["prefix"], asked["dropped"]), (True, "a/", []))
        # a file scope is refused by the command line (`not a folder`): as asked it cannot be said, nearest is the parent
        self.assertFalse(sc.plan_request("direct", req("search", file="a/b.md"), "asked")["expressible"])
        near = sc.plan_request("direct", req("search", file="a/b.md"), "nearest")
        self.assertEqual((near["expressible"], near["prefix"], near["dropped"]), (True, "a/", ["file"]))
        kept = sc.plan_request("direct", req("search", path_prefix="a/", kind="log"), "nearest")
        self.assertEqual((kept["prefix"], kept["dropped"]), ("a/", ["kind"]))  # the nearest request keeps the folder
        p = sc.plan_request("direct", req("scan", file="a/b.log"), "asked")
        self.assertEqual((p["expressible"], p["prefix"]), (True, "a/b.log"))
        for surface in ("index", "walk"):
            p = sc.plan_request(surface, req("search", path_prefix="a/"), "asked")
            self.assertEqual((p["expressible"], p["prefix"]), (True, "a/"))
            p = sc.plan_request(surface, req("search", file="a/b.md"), "asked")
            self.assertEqual((p["expressible"], p["prefix"]), (True, "a/b.md"))
            self.assertFalse(sc.plan_request(surface, req("search", kind="log"), "asked")["expressible"])
            self.assertFalse(sc.plan_request(surface, req("search", mtime_from=1, mtime_to=2), "asked")["expressible"])
            kept = sc.plan_request(surface, req("search", path_prefix="a/", kind="log"), "nearest")
            self.assertEqual((kept["prefix"], kept["dropped"]), ("a/", ["kind"]))
        self.assertTrue(sc.plan_request("direct", req("search"), "asked")["expressible"])

    def test_not_expressible_scores_as_not_answered_and_is_counted_in_its_own_column(self):
        case = make_case(parts=[[alt("a.md", 1)]], scope={"kind": "log"})
        plan = sc.plan_request("index", case["request"], "asked")
        row = sc.score_case(case, None, plan)
        self.assertFalse(row["expressible"])
        for key in ("answered_6000", "met_by_path_6000", "met_by_count_6000", "truthfully_incomplete_path_4096",
                    "forbidden_6000"):
            self.assertFalse(row[key])
        t = sc.tally([row, sc.score_case(case, answer([unit("a.md", 1, 1)]), OK)])
        self.assertEqual((t["n"], t["not_expressible"], t["answered_6000"], t["with_parts"]), (2, 1, 1, 2))

    def test_rule_incomplete_no_hold_the_excusing_file_must_be_the_parts_own_and_hold_the_answer(self):
        part = [[alt("big.log", 9)]]
        own_holds = make_case(parts=part, files=[unsearchable("big.log", "too_large", holds=True)])
        own_not = make_case(parts=part, files=[unsearchable("big.log", "too_large", holds=False)])
        other = make_case(parts=part, files=[unsearchable("big.log", "too_large", holds=False),
                                             unsearchable("other.log", "too_large", holds=True)])
        said = answer([], counts={"too_large": 2})
        self.assertTrue(sc.score_case(own_holds, said, OK)["truthfully_incomplete_count_6000"])
        self.assertFalse(sc.score_case(own_not, said, OK)["truthfully_incomplete_count_6000"])
        self.assertFalse(sc.score_case(other, said, OK)["truthfully_incomplete_count_6000"])

    def test_nearest_today_filters_nothing_after_the_fact(self):
        case = make_case(parts=[[alt("in.md", 1)]], must_not_cite=["out/bad.md"],
                         scope={"path_prefix": "in/", "kind": "log"})
        plan = sc.plan_request("direct", case["request"], "nearest")
        self.assertEqual(plan["dropped"], ["kind"])
        row = sc.score_case(case, answer([unit("in.md", 1, 1), unit("out/bad.md", 1, 1)]), plan)
        self.assertTrue(row["forbidden_6000"])  # a citation outside the scope still counts against the case
        self.assertTrue(row["answered_6000"])
        self.assertFalse(row["met_by_path_6000"])

    def test_a_time_key_is_not_expressible_on_direct_scan_nor_on_search(self):
        for op in ("scan", "search"):
            for scope in ({"mtime_from": 1}, {"mtime_to": 2}, {"kind": "log"}):
                for surface in sc.SURFACES:
                    p = sc.plan_request(surface, {"op": op, "query": "q", "scope": scope}, "asked")
                    self.assertFalse(p["expressible"], (op, scope, surface))

    def test_a_not_expressible_negative_is_not_met(self):
        case = make_case(negative=True, scope={"kind": "log"})
        row = sc.score_case(case, None, sc.plan_request("index", case["request"], "asked"))
        self.assertFalse(row["expressible"])
        self.assertFalse(row["negative_met_6000"])
        self.assertFalse(row["met_by_path_6000"] or row["met_by_count_6000"])
        t = sc.tally([row])
        self.assertEqual((t["negative_cases"], t["negative_asked"], t["false_support"]), (1, 0, 0))

    def test_only_the_requests_query_is_sent_never_the_typed_question(self):
        case = {"id": "x-01", "question": "WHEN IS THE TYPED QUESTION?", "request": {"op": "search", "query": "the query",
                                                                                         "scope": {}}}
        ctx = {"folder": Path("/f"), "top_k": 7, "field": "both"}
        args = sc.direct_args(case, {"prefix": None}, ctx)
        self.assertEqual(args[:3], ["search", "/f", "the query"])
        self.assertEqual(args[args.index("--search-field") + 1], "both")
        self.assertNotIn("--search-field", sc.direct_args(case, {"prefix": None}, dict(ctx, field=None)))
        self.assertNotIn(case["question"], args)
        _, params = sc.tool_call(case, {"prefix": None}, "", ctx)
        self.assertEqual(params["query"], "the query")
        scan = {"id": "x-02", "question": "TYPED", "request": {"op": "scan", "query": "CR-1", "scope": {}}}
        args = sc.direct_args(scan, {"prefix": "club/a.log"}, ctx)
        self.assertEqual(args[:4], ["scan", "--folder", "/f", "CR-1"])
        self.assertEqual(args[-2:], ["--path-prefix", "club/a.log"])
        self.assertNotIn("TYPED", args)
        _, params = sc.tool_call(scan, {"prefix": None}, "", ctx)
        self.assertEqual(params["pattern"], "CR-1")

    def test_an_invalid_citation_is_counted_and_listed(self):
        class Reader:
            def lines(self, path):
                return ["alpha", "beta"] if path == "f.md" else None
        good = dict(unit("f.md", 1, 2), text="alpha\nbeta")
        bad = dict(unit("f.md", 1, 2), text="alpha\nBETA")
        missing = dict(unit("g.md", 1, 1), text="x")
        n, invalid = sc.count_citations({"units": [good, bad, missing]}, Reader(), {"case": "c-01"})
        self.assertEqual((n, len(invalid)), (3, 2))
        self.assertEqual(invalid[0]["case"], "c-01")
        self.assertEqual(invalid[1]["path"], "g.md")
        self.assertEqual(sc.count_citations({"units": [good]}, Reader(), {})[1], [])

    def test_a_file_scope_as_a_prefix_is_asserted_exact_before_a_run(self):
        case = make_case(scope={"file": "club/a.txt"})
        sc.check_file_scopes([case], ["club/a.txt", "club/ab.txt", "club/b.md"])
        with self.assertRaises(SystemExit):
            sc.check_file_scopes([case], ["club/a.txt", "club/a.txt.bak"])  # a sibling begins with the whole path
        cut = make_case(scope={"file": "club/a"})
        with self.assertRaises(SystemExit):
            sc.check_file_scopes([cut], ["club/a.txt", "club/a.md"])  # not even a file of the folder
        real = [c for c in CASES["cases"] if "file" in c["request"].get("scope", {})]
        self.assertTrue(real)
        sc.check_file_scopes(real, gen.build_plan().mtimes)

    def test_reveal_held_out_refuses_a_path_inside_the_repository(self):
        self.assertTrue(sc.refuses_reveal(ROOT / "docs" / "evidence" / "x.json"))
        self.assertTrue(sc.refuses_reveal(ROOT / "x.json"))
        self.assertTrue(sc.refuses_reveal(Path("docs/evidence/x.json").resolve()))
        self.assertFalse(sc.refuses_reveal(Path(tempfile.gettempdir()) / "x.json"))
        tmp = tempfile.mkdtemp()
        try:
            code = sc.main(["--searchd", "/none", "--scratch", str(Path(tmp) / "s"), "--out-json",
                            str(ROOT / "docs" / "x-never-written.json"), "--out-md", str(Path(tmp) / "o.md"),
                            "--reveal-held-out"])
            self.assertEqual(code, 2)
            self.assertFalse((ROOT / "docs" / "x-never-written.json").exists())
        finally:
            shutil.rmtree(tmp)


class ReworkTwoRules(unittest.TestCase):
    """Rulings 26 to 33: the folder argument, errors, the rule for alternatives, the five plants no test caught."""

    def test_a_folder_scope_is_the_folder_argument_with_and_without_a_trailing_slash(self):
        ctx = {"folder": Path("/f"), "top_k": 7, "field": None}
        for prefix in ("club/safety/", "club/safety"):
            case = {"id": "x-01", "request": {"op": "search", "query": "q", "scope": {"path_prefix": prefix}}}
            args = sc.direct_args(case, {"prefix": prefix}, ctx)
            self.assertEqual(args[:3], ["search", "/f/club/safety", "q"], prefix)
        scan = {"id": "x-02", "request": {"op": "scan", "query": "q", "scope": {}}}
        self.assertEqual(sc.direct_args(scan, {"prefix": "club/safety/"}, ctx)[-2:], ["--path-prefix", "club/safety/"])

    def test_the_paths_a_folder_search_returns_get_the_folder_back_before_comparison(self):
        for prefix in ("club/safety/", "club/safety"):
            units = sc.with_folder_prefix([unit("notice.txt", 1, 2), unit("sub/b.md", 1, 1)], prefix)
            self.assertEqual([u["path"] for u in units], ["club/safety/notice.txt", "club/safety/sub/b.md"])
        same = [unit("a.md", 1, 1)]
        self.assertEqual(sc.with_folder_prefix(same, None), same)
        case = make_case(parts=[[alt("club/safety/notice.txt", 1, 2)]], scope={"path_prefix": "club/safety/"})
        got = sc.answer_from_direct(case, {"prefix": "club/safety/"}, 0,
                                    json.dumps({"evidence": [{"path": "notice.txt", "start_line": 1, "end_line": 2,
                                                              "content": "ab"}]}), "")
        self.assertTrue(sc.score_case(case, got, OK)["answered_6000"])

    def test_the_command_lines_stderr_coverage_line_is_read_into_the_answer(self):
        case = make_case(parts=[[alt("a.md", 1)]])
        line = "searchd: search: 2 files not searched (too_large=1 unreadable=1 budget_exhausted=0 not_read=0)\n"
        got = sc.answer_from_direct(case, {"prefix": None}, 0, json.dumps({"evidence": []}), "warning: x\n" + line)
        self.assertEqual(got["reported"]["counts"], {"too_large": 1, "unreadable": 1})

    def test_an_errored_request_is_an_error_never_met_and_never_no_false_support(self):
        neg = make_case(negative=True, cid="x-01")
        failed = {"units": [], "reported": sc.empty_reported(), "error": "rpc -32602"}
        row = sc.score_case(neg, failed, OK)
        self.assertEqual(row["error"], "rpc -32602")
        self.assertFalse(row["negative_met_6000"] or row["met_by_path_6000"] or row["met_by_count_6000"])
        good = sc.score_case(neg, answer([]), OK)
        t = sc.tally([row, good])
        self.assertEqual((t["errors"], t["negative_cases"], t["negative_asked"], t["false_support"]), (1, 2, 1, 0))
        pos = make_case(parts=[[alt("a.md", 1)]], cid="x-02")
        prow = sc.score_case(pos, failed, OK)
        self.assertEqual((prow["error"], prow["answered_6000"], prow["met_by_path_6000"]), ("rpc -32602", False, False))
        self.assertEqual(sc.tally([prow])["errors"], 1)

    def test_an_error_answer_comes_from_an_rpc_error_or_a_nonzero_exit(self):
        case = make_case(parts=[[alt("a.md", 1)]])
        rpc = sc.answer_from_tool(case, {"error": {"code": -32602, "message": "x"}}, "r-club/")
        self.assertEqual((rpc["units"], rpc["error"]), ([], "rpc -32602"))
        exit1 = sc.answer_from_direct(case, {"prefix": None}, 1, "", "searchd: failed")
        self.assertEqual((exit1["units"], exit1["error"]), ([], "exit 1"))  # exit 1 is not the "no results" exit (0)
        exit2 = sc.answer_from_direct(case, {"prefix": None}, 2, "", "searchd: invalid value")
        self.assertEqual((exit2["units"], exit2["error"]), ([], "exit 2"))
        empty = sc.answer_from_direct(case, {"prefix": None}, 0, json.dumps({"evidence": []}), "")
        self.assertIsNone(empty["error"])  # no results is exit 0, not an error

    def test_the_run_exits_nonzero_on_an_error_in_either_set_unless_errors_are_allowed(self):
        from unittest import mock
        def fake(default, both):
            return {"errors_default": default, "errors_both": both, "configs": {"index/nearest": {"summary": {
                "total_tuning": {"answered_6000": 0, "with_parts": 0, "not_expressible": 0}}},
                "index/asked": {"summary": {"total_tuning": {"not_expressible": 0}}}},
                "citation_validity": {"invalid": 0, "checked": 0}}
        tmp = Path(tempfile.mkdtemp())
        try:
            base = ["--searchd", "/none", "--scratch", str(tmp / "s"), "--out-json", str(tmp / "o.json"),
                    "--out-md", str(tmp / "o.md")]
            for default, both, code in ((0, 0, 0), (2, 0, 1), (0, 1, 1), (1, 1, 1)):
                with mock.patch.object(sc, "score", return_value=fake(default, both)), \
                        mock.patch.object(sc, "public", return_value={}), mock.patch.object(sc, "markdown", return_value="m"):
                    self.assertEqual(sc.main(base), code, (default, both))
                    self.assertEqual(sc.main(base + ["--allow-errors"]), 0)
        finally:
            shutil.rmtree(tmp)

    def test_errors_are_counted_per_set_over_every_configuration(self):
        ok = {"id": "a-01", "error": None}
        bad = {"id": "a-02", "error": "exit 1"}
        self.assertEqual(sc.count_errors({"direct/asked": [ok, bad], "index/asked": [bad]}), 2)
        self.assertEqual(sc.count_errors({"direct/asked": [ok]}), 0)
        self.assertEqual(sc.total_errors({"errors_default": 0, "errors_both": 3}), 3)

    def test_the_cases_that_differ_between_the_settings_are_named_from_tuning_rows_only(self):
        def row(cid, split, answered):
            return {"id": cid, "split": split, "answered_6000": answered, "met_by_path_6000": answered,
                    "forbidden_6000": False, "navigation_6000": False}
        default = {"index/nearest": [row("t-01", "tuning", True), row("h-01", "held_out", True)]}
        both = {"index/nearest": [row("t-01", "tuning", False), row("h-01", "held_out", False)]}
        diff = sc.setting_differences(default, both)
        self.assertEqual(diff["index/nearest"]["answered_6000"], ["t-01"])
        self.assertNotIn("h-01", json.dumps(diff))

    def test_rule_incomplete_no_hold_every_alternative_of_a_part_must_be_unsearchable_and_reported(self):
        part = [[alt("a.log", 3), alt("b.log", 3)]]
        both = [unsearchable("a.log", "too_large"), unsearchable("b.log", "too_large")]
        only_a = [unsearchable("a.log", "too_large")]
        case = make_case(parts=part, files=both)
        self.assertIsNone(sc.unsearchable_parts(make_case(parts=part, files=only_a), [False]))  # one searchable alternative
        rep_both = answer([], counts={"too_large": 2}, paths=["a.log", "b.log"])
        rep_second = answer([], counts={"too_large": 1}, paths=["b.log"])
        row = sc.score_case(case, rep_both, OK)
        self.assertTrue(row["truthfully_incomplete_path_6000"] and row["truthfully_incomplete_count_6000"])
        row = sc.score_case(case, rep_second, OK)  # unsearchable both, only one named: not excused by path
        self.assertFalse(row["truthfully_incomplete_path_6000"])
        row = sc.score_case(make_case(parts=part, files=only_a), rep_both, OK)  # b.log is searchable: no excuse
        self.assertFalse(row["truthfully_incomplete_path_6000"] or row["truthfully_incomplete_count_6000"])
        row = sc.score_case(make_case(parts=part), rep_both, OK)  # both searchable
        self.assertFalse(row["truthfully_incomplete_path_6000"] or row["truthfully_incomplete_count_6000"])
        self.assertEqual(len(sc.unsearchable_parts(case, [False])), 2)

    def test_the_root_prefix_is_removed_only_from_the_tool_that_adds_it(self):
        case_scan = make_case(parts=[[alt("r-club/x.md", 1)]], op="scan")
        resp = {"result": {"hits": [{"path": "r-club/x.md", "line": 1, "text": "t"}], "not_scanned": {}}}
        self.assertEqual(sc.answer_from_tool(case_scan, resp, "r-club/")["units"][0]["path"], "r-club/x.md")
        case_search = make_case(parts=[[alt("r-club/x.md", 1)]])
        resp = {"result": {"results": [{"citation": {"path": "r-club/r-club/x.md", "start_line": 1, "end_line": 1},
                                        "content": "t"}]}}
        self.assertEqual(sc.answer_from_tool(case_search, resp, "r-club/")["units"][0]["path"], "r-club/x.md")

    def test_forbidden_first_for_a_navigation_case_compares_with_the_navigation_file(self):
        case = make_case(navigation=["n.md"], must_not_cite=["bad.md"])
        after = sc.score_case(case, answer([unit("n.md", 1, 1), unit("bad.md", 1, 1)]), OK)
        self.assertTrue(after["forbidden_6000"])
        self.assertFalse(after["forbidden_first_6000"])  # the navigation file ranks first
        before = sc.score_case(case, answer([unit("bad.md", 1, 1), unit("n.md", 1, 1)]), OK)
        self.assertTrue(before["forbidden_first_6000"])

    def test_forbidden_first_is_set_when_a_case_has_no_answer_path_at_all(self):
        neg = make_case(negative=True, must_not_cite=["bad.md"])
        row = sc.score_case(neg, answer([unit("bad.md", 1, 1)]), OK)
        self.assertTrue(row["forbidden_6000"] and row["forbidden_first_6000"])
        row = sc.score_case(neg, answer([unit("ok.md", 1, 1)]), OK)
        self.assertFalse(row["forbidden_first_6000"])

    def test_navigation_reads_the_first_three_paths_of_the_whole_answer_not_of_the_budget(self):
        case = make_case(navigation=["n.md"])
        big_first = [unit("n.md", 1, 1, 7000), unit("x.md", 1, 1)]  # the first passage alone passes 6,000 bytes
        self.assertTrue(sc.score_case(case, answer(big_first), OK)["navigation_6000"])
        self.assertTrue(sc.navigation_met(case, big_first, sc.within_budget(big_first, 6000)))

    def test_a_by_path_excuse_names_the_file_after_nfc(self):
        import unicodedata
        name = "club/caf\u00e9.log"
        nfd = unicodedata.normalize("NFD", name)
        self.assertNotEqual(name, nfd)
        case = make_case(parts=[[alt(name, 4)]], files=[unsearchable(name, "too_large")])
        row = sc.score_case(case, answer([], counts={"too_large": 1}, paths=[nfd]), OK)
        self.assertTrue(row["truthfully_incomplete_path_6000"])
        self.assertEqual(row["coverage"]["paths"], "all")


class ReadingAnswers(unittest.TestCase):
    def test_the_root_prefix_is_stripped_before_comparison_and_only_for_search_knowledge(self):
        self.assertEqual(sc.strip_root("r-club/club/a.md", "r-club/"), "club/a.md")
        self.assertEqual(sc.strip_root("club/a.md", ""), "club/a.md")
        self.assertEqual(sc.strip_root("club/a.md", "r-club/"), "club/a.md")
        case = {"request": {"op": "search", "query": "q"}}
        _, params = sc.tool_call(case, {"prefix": "club/safety/"}, "r-club/", {"top_k": 5, "field": "both"})
        self.assertEqual(params["path_prefix"], "r-club/club/safety/")
        self.assertEqual((params["search_field"], params["retrieval_mode"], params["top_k"]), ("both", "lexical", 5))
        scan = {"request": {"op": "scan", "query": "q"}}
        method, params = sc.tool_call(scan, {"prefix": "club/safety/"}, "r-club/", {"top_k": 5, "field": "both"})
        self.assertEqual((method, params["path_prefix"]), ("scan", "club/safety/"))
        _, params = sc.tool_call(case, {"prefix": None}, "r-club/", {"top_k": 5, "field": "both"})
        self.assertNotIn("path_prefix", params)
        result = {"results": [{"citation": {"path": "r-club/club/a.md", "start_line": 1, "end_line": 2}, "content": "ab"}]}
        self.assertEqual(sc.search_units(result, "r-club/")[0]["path"], "club/a.md")
        hits = {"hits": [{"path": "club/a.md", "line": 3, "text": "xy"}]}
        self.assertEqual(sc.scan_units(hits, "r-club/")[0]["bytes"], 3)

    def test_both_envelopes_parse_and_a_file_name_match_has_no_lines(self):
        tool = {"results": [{"citation": {"path": "a.md", "start_line": 1, "end_line": 2}, "content": "x"}]}
        old = {"evidence": [{"path": "a.md", "start_line": 1, "end_line": 2, "content": "x"}]}
        self.assertEqual(sc.search_units(tool, ""), sc.search_units(old, ""))
        named = {"results": [{"citation": {"path": "a.md", "field": "filename"}}]}
        self.assertIsNone(sc.search_units(named, "")[0]["start_line"])
        with self.assertRaises(ValueError):
            sc.search_units({}, "")

    def test_what_today_says_about_files_not_searched(self):
        line = "searchd: search: 5 files not searched (too_large=1 unreadable=3 budget_exhausted=0 not_read=1)\n"
        self.assertEqual(sc.reported_from_search_stderr("warning: x\n" + line)["counts"],
                         {"too_large": 1, "unreadable": 3, "not_read": 1})
        self.assertEqual(sc.reported_from_search_stderr("warning: x\n")["counts"], {})
        scan = {"not_scanned": {"too_large": 1, "unreadable": 0, "budget_exhausted": 0, "not_retained": 0},
                "pending_files": 2, "not_read": {"program": 1}}
        self.assertEqual(sc.reported_from_scan(scan)["counts"], {"too_large": 1, "pending": 2, "not_read": 1})
        tool = sc.reported_from_tool_search({"truncated": True, "pending_files": 0})
        self.assertEqual((tool["counts"], tool["unreasoned"], tool["paths"]), ({}, True, []))

    def test_citation_validity_reads_the_cited_lines_back(self):
        lines = ["alpha", "beta", "", "gamma"]
        good = dict(unit("f", 2, 4), text="beta\n\ngamma")
        self.assertIsNone(sc.citation_problem(good, lines))
        padded = dict(unit("f", 3, 4), text="gamma")  # content that skips a blank first line
        self.assertIsNone(sc.citation_problem(padded, lines))
        self.assertIsNotNone(sc.citation_problem(dict(unit("f", 1, 2), text="alpha\nBETA"), lines))
        self.assertIsNotNone(sc.citation_problem(dict(unit("f", 3, 9), text="x"), lines))
        self.assertIsNotNone(sc.citation_problem(good, None))
        self.assertIsNone(sc.citation_problem(dict(hit("f", 4), text="gamma"), lines))
        self.assertIsNotNone(sc.citation_problem(dict(hit("f", 4), text="gam!"), lines))
        self.assertIsNone(sc.citation_problem(dict(hit("f", 4), text="gam", truncated=True), lines))

    def test_coverage_said_when_nothing_was_unsearchable_is_a_false_alarm(self):
        case = make_case(parts=[[alt("a.md", 1)]])
        self.assertTrue(sc.score_case(case, answer([], counts={"unreadable": 3}), OK)["coverage"]["false_alarm"])
        self.assertTrue(sc.score_case(case, answer([], unreasoned=True), OK)["coverage"]["false_alarm"])
        self.assertFalse(sc.score_case(case, answer([]), OK)["coverage"]["false_alarm"])

    def test_coverage_counts_compare_per_reason_and_paths_are_named_or_not(self):
        files = [unsearchable("a", "unreadable"), unsearchable("b", "not_text"), unsearchable("c", "too_large")]
        case = make_case(files=files)
        eq = sc.score_case(case, answer([], counts={"unreadable": 2, "too_large": 1}), OK)["coverage"]
        self.assertEqual(eq["counts"], {"too_large": "equal", "unreadable": "equal"})
        more = sc.score_case(case, answer([], counts={"unreadable": 5, "too_large": 0}), OK)["coverage"]
        self.assertEqual(more["counts"], {"too_large": "fewer", "unreadable": "more"})
        self.assertEqual(eq["paths"], "none")
        some = sc.score_case(case, answer([], paths=["a"]), OK)["coverage"]
        self.assertEqual(some["paths"], "some")
        every = sc.score_case(case, answer([], paths=["a", "b", "c"]), OK)["coverage"]
        self.assertEqual(every["paths"], "all")

    def test_tally_arithmetic_on_a_family_of_made_up_rows(self):
        a = make_case(parts=[[alt("a.md", 1)]], must_not_cite=["bad.md"], cid="x-01")
        b = make_case(negative=True, cid="x-02")
        c = make_case(parts=[[alt("big.log", 1)]], files=[unsearchable("big.log", "too_large")], cid="x-03")
        rows = [sc.score_case(a, answer([unit("a.md", 1, 1), unit("bad.md", 1, 1)]), OK),
                sc.score_case(b, answer([unit("z.md", 1, 1)]), OK),
                sc.score_case(c, answer([], counts={"too_large": 1}, paths=["big.log"]), OK)]
        t = sc.tally(rows)
        self.assertEqual((t["n"], t["with_parts"], t["answered_6000"], t["forbidden_6000"]), (3, 2, 1, 1))
        self.assertEqual((t["negative_asked"], t["false_support"]), (1, 1))
        self.assertEqual((t["truthfully_incomplete_count_6000"], t["truthfully_incomplete_path_6000"]), (1, 1))
        self.assertEqual((t["paths_all"], t["count_too_large_equal"], t["coverage_cases"]), (1, 1, 1))
        self.assertEqual(t["met_by_path_6000"], 1)  # only the case with the file reported as not searched


NOT_SENT = {"expressible": False, "prefix": None, "dropped": ["kind"], "sent": []}


class HeldOutPublishesThreeNumbers(unittest.TestCase):
    """Rulings 42 to 45: the held-out object has a fixed set of keys, no total exists, no subtraction of published cells
    isolates 1 or 2 held-out cases, and the seen list is applied by the scorer's own function. All ids are made up."""

    ALLOWED = set(sc.HELD_OUT_KEYS) | set(sc.HELD_OUT_OPTIONAL)

    def case(self, cid, split, kind):
        if kind == "unsearchable":
            c = make_case(parts=[[alt("big.log", 1)]], files=[unsearchable("big.log", "too_large")], cid=cid)
        elif kind == "forbidden":
            c = make_case(parts=[[alt("a.md", 1)]], must_not_cite=["bad.md"], cid=cid)
        else:
            c = make_case(parts=[[alt("a.md", 1)]], cid=cid)
        c.update(family="alpha", subtype="plain", split=split)
        return c

    def rows(self, specs, mode, flip=(), unsent=(), unit_paths=None):
        """specs: (id, split, kind). `flip` ids score the other way; `unsent` ids are not expressible as asked."""
        out = []
        for cid, split, kind in specs:
            c = self.case(cid, split, kind)
            good = cid not in flip
            if mode == "asked" and cid in unsent:
                out.append(sc.score_case(c, None, NOT_SENT))
                continue
            if kind == "unsearchable":
                got = answer([], counts={"too_large": 1}, paths=["big.log"]) if good else answer([])
            elif kind == "forbidden":
                got = answer([unit("a.md", 1, 1)] + ([unit("bad.md", 1, 1)] if not good else []))
            else:
                got = answer([unit("a.md", 1, 1)] if good else [unit("zzz.md", 1, 1)])
            out.append(sc.score_case(c, got, OK))
        return out

    def configs(self, specs, flip=(), unsent=(), surfaces=("index",)):
        rows = {f"{s}/{m}": self.rows(specs, m, flip, unsent) for s in surfaces for m in ("asked", "nearest")}
        return sc.assemble_configs(rows, ["alpha"])[0]

    BASE = [("alpha-01", "tuning", "plain"), ("alpha-02", "tuning", "unsearchable")]

    def held(self, plain=4, unsearchable=0, forbidden=0):
        return ([(f"beta-1{n}", "held_out", "plain") for n in range(plain)]
                + [(f"beta-2{n}", "held_out", "unsearchable") for n in range(unsearchable)]
                + [(f"beta-3{n}", "held_out", "forbidden") for n in range(forbidden)])

    def test_two_held_out_cases_excused_by_count_among_three_or_more_change_no_byte_of_any_output(self):
        specs = self.BASE + self.held(plain=4, unsearchable=2)  # six held out; two with a part in an unsearchable file
        flip = {"beta-20", "beta-21"}  # how those two score (excused by count, or not excused) is flipped
        a, b = self.configs(specs), self.configs(specs, flip=flip)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        held = a["index/nearest"]["summary"]["total_held_out"]
        self.assertEqual(held["answered_6000"], 4)  # the two are not answered either way: nothing to tell them apart
        self.assertNotIn("met_by_count_6000", held)
        self.assertNotIn("truthfully_incomplete_count_6000", held)

    def test_two_held_out_cases_not_expressible_as_asked_withhold_the_asked_cell_and_cannot_be_subtracted(self):
        specs = self.BASE + self.held(plain=3) + [("beta-40", "held_out", "plain"), ("beta-41", "held_out", "plain")]
        unsent = {"beta-40", "beta-41"}
        a = self.configs(specs, unsent=unsent)
        b = self.configs(specs, unsent=unsent, flip={"beta-40", "beta-41"})  # their nearest outcomes change
        asked_a, asked_b = a["index/asked"], b["index/asked"]
        self.assertEqual(json.dumps(asked_a, sort_keys=True), json.dumps(asked_b, sort_keys=True))
        held = asked_a["summary"]["total_held_out"]
        self.assertIsNone(held["answered_6000"])
        self.assertIsNone(held["answered_4096"])
        self.assertEqual(held["covered"]["nearest_minus_asked_answered"], 2)
        near_a = a["index/nearest"]["summary"]["total_held_out"]
        near_b = b["index/nearest"]["summary"]["total_held_out"]
        self.assertEqual((near_a["answered_6000"], near_b["answered_6000"]), (5, 3))  # the nearest cell stays, and moves
        self.assertEqual((held["not_expressible"], near_a["not_expressible"]), (2, 0))

    def test_a_difference_of_three_or_more_between_the_ways_withholds_nothing(self):
        specs = self.BASE + self.held(plain=3) + [(f"beta-4{n}", "held_out", "plain") for n in range(3)]
        configs = self.configs(specs, unsent={"beta-40", "beta-41", "beta-42"})
        held = configs["index/asked"]["summary"]["total_held_out"]
        self.assertEqual(held["answered_6000"], 3)
        self.assertNotIn("withheld", held)

    def test_a_published_cell_that_covers_one_or_two_cases_is_withheld(self):
        held = self.configs(self.BASE + self.held(plain=2))["index/nearest"]["summary"]["total_held_out"]
        self.assertIsNone(held["answered_6000"])
        self.assertEqual(held["covered"]["covered_forbidden"], 0)  # nothing to cover: not withheld, shows 0
        self.assertEqual(held["forbidden_6000"], 0)

    def test_two_surfaces_whose_covered_sets_differ_by_two_withhold_the_smaller_cell(self):
        specs = self.BASE + self.held(plain=6)
        rows = {"direct/asked": self.rows(specs, "asked", unsent={"beta-10", "beta-11"}),
                "index/asked": self.rows(specs, "asked")}
        # direct asked covers 4, index asked covers 6, a difference of 2 (ruling 48: across surfaces too)
        withheld = sc.withheld_cells(rows)
        self.assertEqual(withheld, {"direct/asked": {"answered"}, "index/asked": set()})

    def test_a_difference_of_one_or_two_in_either_direction_withholds_the_smaller_cell_and_equal_sizes_both(self):
        specs = self.BASE + self.held(plain=8)
        # two ways whose covered sets differ both ways: A lacks beta-10, B lacks beta-11 and beta-12
        a = self.rows(specs, "asked", unsent={"beta-10"})
        b = self.rows(specs, "asked", unsent={"beta-11", "beta-12"})
        withheld = sc.withheld_cells({"direct/asked": a, "index/asked": b})
        self.assertEqual(withheld, {"direct/asked": set(), "index/asked": {"answered"}})  # the smaller set (6 against 7)
        c = self.rows(specs, "asked", unsent={"beta-12"})
        both = sc.withheld_cells({"direct/asked": a, "index/asked": c})  # same size, each lacks a different one
        self.assertEqual(both, {"direct/asked": {"answered"}, "index/asked": {"answered"}})
        far = self.rows(specs, "asked", unsent={"beta-11", "beta-12", "beta-13"})
        self.assertEqual(sc.withheld_cells({"direct/asked": self.rows(specs, "asked"), "index/asked": far}),
                         {"direct/asked": set(), "index/asked": set()})  # a difference of three

    def test_citation_validity_is_whole_run_while_zero_and_tuning_only_above_zero(self):
        self.assertEqual(sc.citation_summary(100, 60, []), {"checked": 100, "invalid": 0})
        bad = [{"split": "tuning", "case": "a-01"}, {"split": "held_out", "case": "b-01"}]
        above = sc.citation_summary(100, 60, bad)
        self.assertEqual((above["checked"], above["invalid"], above["held_out"]), (60, 1, "withheld"))
        self.assertEqual([i["case"] for i in above["invalid_list"]], ["a-01"])
        self.assertNotIn("b-01", json.dumps(above))

    def test_the_held_out_object_has_exactly_the_allowed_keys_and_there_is_no_total(self):
        specs = self.BASE + self.held(plain=4, unsearchable=2, forbidden=2)
        for configs in (self.configs(specs), self.configs(specs, unsent={"beta-10", "beta-11"}, surfaces=("direct", "index"))):
            for key, cfg in configs.items():
                summary = cfg["summary"]
                self.assertNotIn("total", summary, key)
                held = summary["total_held_out"]
                self.assertTrue(set(sc.HELD_OUT_KEYS) <= set(held) <= self.ALLOWED, (key, set(held)))
                self.assertEqual(set(held) - set(sc.HELD_OUT_KEYS) - set(sc.HELD_OUT_OPTIONAL), set())
                self.assertEqual(sorted(held), sorted(set(held) & self.ALLOWED))
        text = sc.markdown({"engine": {"searchd_sha256": "x", "label": None},
                            "cases": {"path": "c", "sha256": "d", "count": 8, "tuning": 2, "held_out": 8,
                                      "seen_cases_scored_as_tuning": []},
                            "folder": {"folder_sha256": "f", "files": 1, "apply_files": 1, "apply_no_time_files": 0,
                                       "apply_skipped": "x"},
                            "settings": {"top_k": 10, "budgets": [6000, 4096], "second": {"search_field": "both"}},
                            "citation_validity": {"checked": 0, "invalid": 0}, "configs": self.configs(specs),
                            "configs_both": {}})
        self.assertIn("tuning only", text)
        self.assertNotIn("total (tuning and held out)", text)

    def test_the_other_columns_are_tuning_only_in_the_held_out_row(self):
        held = self.configs(self.BASE + self.held(plain=4, forbidden=3), flip={"beta-30", "beta-31", "beta-32"})["index/nearest"]["summary"]["total_held_out"]
        self.assertEqual((held["answered_6000"], held["forbidden_6000"], held["n"]), (7, 3, 7))
        for key in ("met_by_path_6000", "met_by_count_6000", "truthfully_incomplete_path_6000", "navigation_6000",
                    "false_support", "paths_all", "reason_agrees", "false_alarm", "time_bound", "errors"):
            self.assertNotIn(key, held)

    def test_a_case_in_the_seen_list_is_scored_with_the_tuning_cases_by_the_scorers_own_function(self):
        cases = CASES["cases"]
        marked = sc.mark_seen(cases)
        before = {c["id"] for c in cases if c["split"] == "tuning"}
        after = {c["id"] for c in marked if c["split"] == "tuning"}
        self.assertEqual(after - before, set(sc.SEEN_HELD_OUT))
        self.assertEqual(before - after, set())
        self.assertEqual((len(after), len(marked) - len(after)), (44, 14))
        self.assertEqual({c["id"] for c in cases if c["split"] == "held_out"} - after - set(sc.SEEN_HELD_OUT),
                         {c["id"] for c in marked if c["split"] != "tuning"})
        self.assertEqual(set(sc.SEEN_HELD_OUT), {"large-file-02", "two-scripts-04", "incomplete-02", "incomplete-03",
                                                 "name-vs-body-03", "one-file-02", "one-file-03"})
        self.assertTrue(all(c["split"] == "held_out" for c in cases if c["id"] in sc.SEEN_HELD_OUT))  # file unchanged

    def test_the_marked_cases_reach_the_per_case_rows_and_a_held_out_case_never_does(self):
        specs = [("large-file-02", "held_out", "plain"), ("kind-01", "held_out", "plain"), ("one-file-01", "tuning", "plain")]
        cases = sc.mark_seen([self.case(*s) for s in specs])
        rows = [sc.score_case(c, answer([unit("a.md", 1, 1)]), OK) for c in cases]
        configs, held = sc.assemble_configs({"index/nearest": rows}, ["alpha"])
        self.assertEqual([r["id"] for r in configs["index/nearest"]["rows"]], ["large-file-02", "one-file-01"])
        self.assertEqual([r["id"] for r in held["index/nearest"]], ["kind-01"])

    def test_exact_path_counts_are_over_tuning_cases_only(self):
        summary = self.configs(self.BASE + self.held(plain=4))["index/nearest"]["summary"]
        self.assertNotIn("answered_exact_6000", summary["total_held_out"])
        self.assertEqual(summary["total_tuning"]["n"], 2)


@unittest.skipIf(os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1", "SEARCH_SIMPLI_NO_ZIG=1")
class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        override = os.environ.get("SEARCHD_BINARY")
        cls.binary_dir = tempfile.TemporaryDirectory()
        if override:
            cls.binary = Path(override)
            return
        if shutil.which("zig") is None:
            raise AssertionError("zig is not on PATH and SEARCHD_BINARY is not set")
        prefix = Path(cls.binary_dir.name) / "prefix"
        built = subprocess.run(["zig", "build", "--prefix", str(prefix)], cwd=ROOT / "zig",
                               capture_output=True, text=True, timeout=540)
        if built.returncode != 0:
            raise AssertionError("zig build failed:\n" + built.stderr)
        cls.binary = prefix / "bin" / "searchd"

    @classmethod
    def tearDownClass(cls):
        cls.binary_dir.cleanup()

    def test_a_sample_scores_deterministically_with_no_path_and_no_held_out_row(self):
        held = [c["id"] for c in CASES["cases"] if c["split"] == "held_out" and c["id"] not in sc.SEEN_HELD_OUT]
        sample = {"one-file-01", "path-prefix-01", "literal-04", "incomplete-01", "negative-01", "two-scripts-01",
                  "large-file-04", "name-vs-body-02", "time-range-01", "kind-02", "large-file-02"} | set(held[:6])
        outputs = []
        tmp = tempfile.mkdtemp()
        try:
            for name in ("one", "two"):
                scratch = Path(tmp) / name
                try:
                    out = sc.score(self.binary, sc.DEFAULT_CASES, scratch, 10, None,
                                   case_filter=lambda c: c["id"] in sample)
                finally:
                    gen.restore_permissions(scratch)
                text = json.dumps(sc.public(out), ensure_ascii=False) + sc.markdown(out)
                self.assertNotIn(tmp, text)
                self.assertNotIn(str(Path.home()), text)
                for hid in held[:6]:
                    self.assertNotIn(f'"{hid}"', text)  # no held-out id is written, in the setting differences either
                outputs.append(text)
                self.assertEqual(out["citation_validity"]["invalid"], 0, out["citation_validity"].get("invalid_list"))
                for cfg in out["configs"].values():
                    if cfg["rows"] is None:
                        self.assertEqual(cfg["surface"], "walk")  # the walked index keeps its totals only
                        continue
                    ids = {r["id"] for r in cfg["rows"]}
                    self.assertFalse(ids & set(held))
                    self.assertIn("large-file-02", ids)  # ruling 37: a seen case is scored with the tuning cases
                    self.assertEqual(len(cfg["rows"]), len(sample) - 6)
                self.assertTrue(out["_held_out_rows"]["default/index/asked"] is not None)
            self.assertEqual(outputs[0], outputs[1])
            self.assertNotIn("_held_out_rows", sc.public(out))
            asked = out["configs"]["direct/asked"]["summary"]["total_tuning"]
            self.assertGreater(asked["not_expressible"], 0)  # a `kind` or a time window cannot be said
            row = next(r for r in out["configs"]["direct/nearest"]["rows"] if r["id"] == "path-prefix-01")
            self.assertFalse(row["forbidden_6000"])  # the folder argument says the scope, nothing is filtered after
            self.assertEqual(sc.total_errors(out), 0)
            self.assertEqual(out["index_vs_walk_raw_answers"]["requests"], len(sample) - 6)  # tuning cases only
            nearest = out["configs"]["index/nearest"]["summary"]["total_tuning"]
            self.assertEqual(nearest["not_expressible"], 0)
            self.assertEqual(nearest["errors"], 0)
        finally:
            for name in ("one", "two"):
                gen.restore_permissions(Path(tmp) / name)
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
