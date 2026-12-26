"""S9-T20, S9-T22: the tool that sends one request through all five doors
(`scripts/cross_door.py`, its request file `tests/cross_door_requests.jsonl`)
and the list of the differences known today (`tests/cross_door_known.jsonl`).

The request file against `contracts/`, the wrapping table's rules one by one,
the list's form and comparison, and the whole tool through `serve`, `mcp` and the command line with a real
`searchd`, as it is and with a door planted to drop the warnings. The binary is
found as `test_folder_surfaces.py` finds it (`$SEARCHD_BINARY`, else one `zig
build`; `SEARCH_SIMPLI_NO_ZIG=1` skips). The C and Dart doors run only where
`$CROSS_DOOR_LIB` names a shared library (and `dart` is on `PATH` for Dart)."""

import io
import json
import os
import re
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from tests.test_folder_surfaces import build_searchd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cross_door  # noqa: E402

REQUESTS = cross_door.load_requests(cross_door.REQUESTS)
KNOWN = ROOT / "tests" / "cross_door_known.jsonl"


def contract_operations() -> set:
    names = {p.name.split(".")[0] for p in (ROOT / "contracts" / "tools").glob("*.request.schema.json")}
    schema = json.loads((ROOT / "contracts" / "tool-request.schema.json").read_text(encoding="utf-8"))
    return names | set(schema["properties"]["method"]["enum"])


class RequestFile(unittest.TestCase):
    def test_every_operation_of_the_contracts_has_a_request(self):
        asked = {r["op"] for r in REQUESTS}
        self.assertEqual(set(), contract_operations() - asked)

    def test_every_operation_of_the_contracts_has_a_refused_request_or_none_to_refuse(self):
        refused = {r["op"] for r in REQUESTS if r["id"].startswith("error-")}
        self.assertEqual(set(), contract_operations() - refused)

    def test_the_c_interface_operations_have_a_request(self):
        header = (ROOT / "zig" / "include" / "search_simpli.h").read_text(encoding="utf-8")
        header = re.sub(r"/\*.*?\*/", "", header, flags=re.S)  # the declarations, not the prose
        declared = set(re.findall(r"\b(ss_[a-z_0-9]+)\s*\(", header))
        asked = {cross_door.C_FUNCTION.get(r["op"], f"ss_{r['op']}") for r in REQUESTS}
        self.assertEqual(set(), declared - asked)

    def test_the_span_over_the_limit_asks_for_more_lines_than_the_limit(self):
        source = (ROOT / "zig" / "src" / "core" / "source.zig").read_text(encoding="utf-8")
        limit = int(re.search(r"max_span_lines: usize = (\d+);", source).group(1))
        args = next(r for r in REQUESTS if r["id"] == "error-span-over-limit")["args"]
        lines = cross_door.FILES[(args["root_id"], args["path"])].count("\n")
        self.assertGreater(min(args["end_line"], lines) - args["start_line"] + 1, limit)

    def test_the_doors_of_a_line_are_the_doors_that_can_say_it(self):
        for r in REQUESTS:
            with self.subTest(r["id"]):
                self.assertEqual([d for d in cross_door.DOORS if cross_door.carries(d, r)], r["doors"])


def num(value):
    return cross_door.parse(json.dumps(value))


class Wrapping(unittest.TestCase):
    def serve(self, result):
        return cross_door.rpc_value("serve", json.dumps({"jsonrpc": "2.0", "id": 1, "result": result}).encode(), 1)

    def mcp(self, result):
        return cross_door.rpc_value("mcp", json.dumps({"jsonrpc": "2.0", "id": 1, "result": result}).encode(), 1)

    def test_a_dropped_warning_is_a_difference(self):
        full = num({"results": [], "warnings": ["w"]})
        self.assertEqual([("warnings", "absent")], [(p, k) for p, k, _ in cross_door.differences(full, num({"results": []}))])
        self.assertEqual("length", cross_door.differences(full, num({"results": [], "warnings": []}))[0][1])

    def test_absent_null_type_and_the_bits_of_a_number(self):
        self.assertEqual("absent", cross_door.differences(num({"a": None}), num({}))[0][1])
        self.assertEqual("type", cross_door.differences(num({"a": 1}), num({"a": "1"}))[0][1])
        self.assertEqual([], cross_door.differences(num(0.3), cross_door.parse("0.30")))
        self.assertEqual("value", cross_door.differences(num(0.3), cross_door.parse("0.30000001"))[0][1])
        self.assertEqual([("", "0.3", "0.30")], cross_door.spellings(num(0.3), cross_door.parse("0.30")))
        with self.assertRaises(cross_door.Duplicate):
            cross_door.parse('{"a":1,"a":1}')

    def test_the_envelope_only_with_the_id_that_was_sent(self):
        self.assertTrue(cross_door.same(self.serve({"a": 1}), num({"a": 1})))
        other = cross_door.rpc_value("serve", b'{"jsonrpc":"2.0","id":2,"result":{}}', 1)
        self.assertIn("jsonrpc", other)
        more = cross_door.rpc_value("serve", b'{"jsonrpc":"2.0","id":1,"result":{},"warnings":[]}', 1)
        self.assertIn("warnings", more)

    def test_the_tool_content_only_when_its_text_says_the_same(self):
        both = {"content": [{"type": "text", "text": '{"a":1}'}], "structuredContent": {"a": 1}, "isError": False}
        self.assertTrue(cross_door.same(self.mcp(both), num({"a": 1})))
        both["content"][0]["text"] = '{"a":2}'
        self.assertIn("content", self.mcp(both))

    def test_one_error_in_each_doors_words(self):
        want = cross_door.error_value("invalid_argument", "bad")
        line = b'{"jsonrpc":"2.0","id":1,"error":{"code":-32602,"message":"Invalid params: bad"}}'
        self.assertEqual(want, cross_door.rpc_value("serve", line, 1))
        refusal = {"content": [{"type": "text", "text": '{"code":-32602,"message":"Invalid params: bad"}'}], "isError": True}
        self.assertEqual(want, self.mcp(refusal))
        self.assertEqual(want, cross_door.library_value("c", "find", False, "ss_find: SS_ERR_INVALID_ARGUMENT: bad"))
        self.assertEqual(want, cross_door.cli_value(b"\n--stderr--\nsearchd: SS_ERR_INVALID_ARGUMENT: bad\n\n--exit 1\n"))
        # no code is no code, and a second line is kept
        self.assertEqual({"error": {"code": None, "message": "ss_query: Oops"}},
                         cross_door.library_value("c", "search_knowledge", False, "ss_query: Oops"))
        two = cross_door.cli_value(b"\n--stderr--\nnote\nsearchd: SS_ERR_NOT_FOUND: x\n\n--exit 1\n")
        self.assertIsNone(two["error"]["code"])

    def test_the_words_of_an_error_are_kept_outside_invalid_params(self):
        line = b'{"jsonrpc":"2.0","id":1,"error":{"code":-32004,"message":"Invalid params: x"}}'
        self.assertEqual("Invalid params: x", cross_door.rpc_value("serve", line, 1)["error"]["message"])

    def test_an_id_null_is_the_transports_only_for_a_line_that_cannot_be_read(self):
        line = b'{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}'
        unread = cross_door.sent_id(b'{not json')
        self.assertEqual(cross_door.error_value(-32700, "Parse error"), cross_door.rpc_value("serve", line, unread))
        self.assertIn("jsonrpc", cross_door.rpc_value("serve", line, cross_door.sent_id(b'{"id":3}')))
        self.assertIs(cross_door.UNREAD, cross_door.sent_id(b'"\xff"'))

    def test_a_server_that_leaves_out_invalid_params_is_a_difference(self):
        line = b'{"jsonrpc":"2.0","id":1,"error":{"code":-32602,"message":"bad"}}'
        value = cross_door.rpc_value("serve", line, 1)
        self.assertEqual("absent", value["error"]["server_prefix"])
        self.assertTrue(cross_door.differences(cross_door.error_value("invalid_argument", "bad"), value))

    def test_another_functions_name_in_a_c_error_is_kept(self):
        value = cross_door.library_value("c", "find", False, "ss_scan: SS_ERR_INVALID_ARGUMENT: bad")
        self.assertIsNone(value["error"]["code"])

    def test_the_number_of_a_refused_import_is_its_error_class(self):
        value = cross_door.library_value("c", "import_json", False, "ss_import_json: MissingField", -7)
        self.assertEqual("internal", value["error"]["code"])
        value = cross_door.library_value("c", "import_json", False, "ss_import_json: MissingField", -1)
        self.assertEqual("invalid_argument", value["error"]["code"])

    def test_standard_output_beside_a_cli_failure_is_kept(self):
        value = cross_door.cli_value(b"half\n--stderr--\nbroke\n\n--exit 1\n")
        self.assertEqual("half", value["error"]["cli_stdout"])

    def test_only_the_names_of_the_command_that_was_asked_are_moved(self):
        flat = {"chunk_id": "a", "path": "p", "start_line": 1, "end_line": 2}
        citation = {"path": "p", "start_line": 1, "end_line": 2}
        evidence = {"evidence": [{**flat, "fused_score": 0.5}]}
        want = {"results": [{"chunk_id": "a", "citation": citation, "score": 0.5}]}
        self.assertEqual(want, cross_door.cli_results("search_knowledge", evidence, "evidence"))
        for name, renamed in (("list", {"results": evidence["evidence"]}),
                              ("score", {"evidence": [{**flat, "score": 0.5}]})):
            with self.subTest(name):
                self.assertTrue(cross_door.differences(want, cross_door.cli_results("search_knowledge", renamed, "evidence")))
        query = {"results": [{**flat, "score": 0.5}]}
        self.assertEqual(want, cross_door.cli_results("search_knowledge", query, "query"))
        for renamed in ({"evidence": query["results"]}, {"results": [{**flat, "fused_score": 0.5}]}):
            self.assertTrue(cross_door.differences(want, cross_door.cli_results("search_knowledge", renamed, "query")))
        # under a file-name field the commands write the other doors' names
        self.assertEqual(evidence, cross_door.cli_results("search_knowledge", evidence, "evidence", "both"))

    def test_the_trace_of_a_build_with_safety_checks_is_not_the_message(self):
        def value(rest: str):
            return cross_door.cli_value(f"\n--stderr--\nerror: MissingField\n{rest}\n--exit 1\n".encode())

        frames = ("lib/std/json/static.zig:791:17: 0x100b9f76b in fill (searchd)\n    return error.MissingField;\n"
                  "    ^\n???:?:?: 0x1 in ??? (searchd)\nsrc/main.zig:45:13: 0x2 in main (searchd)\n            return err;\n"
                  "            ^\n")
        self.assertEqual(value(""), value(frames))
        for more in ("a note\n", frames + "a note\n"):  # anything else is kept, with the frames
            self.assertIn("a note", value(more)["error"]["message"])

    def test_the_cli_evidence_list_is_the_results(self):
        entry = {"chunk_id": "a", "path": "p", "start_line": 1, "end_line": 2, "content": "c", "fused_score": 0.5,
                 "lexical_score": 2.0}
        want = {"chunk_id": "a", "content": "c", "citation": {"path": "p", "start_line": 1, "end_line": 2},
                "score": 0.5, "ranking": {"lexical": {"score": 2.0}}}
        self.assertEqual({"results": [want]}, cross_door.cli_results("search_knowledge", {"evidence": [entry]}))
        self.assertEqual({"evidence": [entry]}, cross_door.cli_results("find", {"evidence": [entry]}))

    def test_a_name_that_stands_under_both_names_is_a_difference(self):
        entry = {"chunk_id": "a", "path": "p", "start_line": 1, "end_line": 2, "fused_score": 0.5, "lexical_score": 2.0}
        want = {"chunk_id": "a", "citation": {"path": "p", "start_line": 1, "end_line": 2}, "score": 0.5,
                "ranking": {"lexical": {"score": 2.0}}}
        for name, value in (("score", 9.0), ("ranking", {"lexical": {"score": 9.0}})):
            with self.subTest(name):
                got = cross_door.cli_results("search_knowledge", {"evidence": [{**entry, name: value}]})["results"][0]
                self.assertEqual(value, got[f"cli:{name}"])  # not written over, and kept apart
                self.assertTrue(cross_door.differences(want, got))

    def test_the_name_ss_open_is_only_the_request_opens(self):
        refused = "ss_open: SS_ERR_NOT_FOUND: x"
        self.assertEqual({"error": {"code": None, "message": refused}},
                         cross_door.library_value("c", "find", False, refused))
        self.assertEqual(cross_door.error_value("not_found", "x"), cross_door.library_value("c", "open", False, refused))

    def test_both_servers_without_invalid_params_are_each_a_difference(self):
        line = b'{"jsonrpc":"2.0","id":1,"error":{"code":-32602,"message":"bad"}}'
        answers = {door: cross_door.rpc_value(door, line, 1) for door in ("serve", "mcp")}
        _, found = cross_door.compare_request(answers)
        self.assertEqual(["serve", "mcp"], list(found))
        for places in found.values():
            self.assertEqual([("error.server_prefix", "absent")], [(p[0], p[1]) for p in places])
        # a door that is right beside them is not named
        answers["c"] = cross_door.error_value("invalid_argument", "bad")
        self.assertEqual(["serve", "mcp"], list(cross_door.compare_request(answers)[1]))

    def test_cli_standard_error_of_a_success_is_kept(self):
        value = cross_door.cli_value(b'{"a":1}\n\n--stderr--\nnote\n\n--exit 0\n')
        self.assertEqual("note\n", value["cli_stderr"])

    def test_a_batch_of_one_is_only_read_chunks(self):
        self.assertIsInstance(cross_door.library_value("c", "read_chunk", True, '[{"a":1}]'), dict)
        self.assertIsInstance(cross_door.library_value("c", "read_chunk", True, '[{"a":1},{"a":2}]'), list)
        self.assertIsInstance(cross_door.library_value("c", "find", True, '[{"a":1}]'), list)


def entries(answers: dict) -> list:
    base, found = cross_door.compare_request({door: num(value) for door, value in answers.items()})
    return cross_door.known_entries("r", base, found)


class KnownList(unittest.TestCase):
    def test_an_entry_holds_the_place_and_what_stands_there(self):
        got = entries({"serve": {"a": 1, "b": "x" * 200}, "c": {"a": 2}})
        self.assertEqual({"request": "r", "door": "c", "against": "serve", "path": "a", "kind": "value",
                          "base": "1", "found": "2"}, next(e for e in got if e["path"] == "a"))
        long = next(e for e in got if e["path"] == "b")
        self.assertRegex(long["base"], r"^sha256:[0-9a-f]{16}$")
        self.assertNotIn("found", long)

    def test_a_second_fault_at_a_place_that_differs_already_changes_the_entry(self):
        base = {"results": [{"id": "a"}, {"id": "b"}]}
        more = [{"id": "a"}, {"id": "b"}, {"id": "c"}, {"id": "d"}]
        before = entries({"serve": base, "dart": {"results": more}})
        for name, results in (("one fewer", more[:-1]), ("beyond the shorter list", [*more[:-1], {"id": "e"}])):
            with self.subTest(name):
                after = entries({"serve": base, "dart": {"results": results}})
                new, gone, standing, _, _ = cross_door.compare_known(before, after, ["serve", "dart"], None)
                self.assertEqual((1, 1, 0), (len(new), len(gone), len(standing)))

    def test_new_gone_standing_and_the_doors_that_did_not_run(self):
        listed = entries({"serve": {"a": 1}, "c": {"a": 2}, "mcp": {"a": 3}})
        now = entries({"serve": {"a": 1}, "mcp": {"a": 3, "b": 0}})
        new, gone, standing, by_door, unasked = cross_door.compare_known(listed, now, ["serve", "mcp"], None)
        self.assertEqual((["b"], [], ["a"], {"c": 1}, 0),
                         ([e["path"] for e in new], gone, [e["path"] for e in standing], by_door, unasked))
        _, gone, _, by_door, _ = cross_door.compare_known(listed, [], ["serve", "mcp", "c"], None)
        self.assertEqual((2, {}), (len(gone), by_door))
        _, gone, _, _, unasked = cross_door.compare_known(listed, [], ["serve", "mcp", "c"], {"another"})
        self.assertEqual(([], 2), (gone, unasked))

    def test_an_entry_is_left_out_where_the_door_it_is_told_against_did_not_run(self):
        listed = entries({"c": {"a": 1}, "cli": {"a": 2}})
        _, gone, _, by_door, _ = cross_door.compare_known(listed, [], ["serve", "mcp", "cli"], None)
        self.assertEqual(([], {"c": 1}), (gone, by_door))

    def told(self, known=True, http_differs=(), logs=(), words=(), listed_entries=(), mcp=1) -> tuple:
        """`report` on one request through two doors, against `listed_entries`."""
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as scratch:
            listed = Path(scratch) / "known.jsonl"
            listed.write_text("".join(json.dumps(e) + "\n" for e in listed_entries), encoding="utf-8")
            args = types.SimpleNamespace(known=str(listed) if known else None, write_known=None, only=None)
            status = cross_door.report(args, [{"id": "r"}], ["serve", "mcp"], {"r": {"serve": num(1), "mcp": num(mcp)}},
                                       list(logs), list(words), list(http_differs), {}, out)
        return status, out.getvalue()

    def test_a_difference_over_http_is_new(self):
        self.assertEqual(0, self.told()[0])
        status, text = self.told(http_differs=["r"])
        self.assertEqual(1, status)
        self.assertIn("\nnew: 1\n  serve --http differs from standard input: r\n", text)

    def test_a_questions_word_on_standard_error_is_new(self):
        status, text = self.told(logs=[("serve", b"asked about vorbelin")], words=["vorbelin"])
        self.assertEqual(1, status)
        self.assertIn("\nnew: 1\n  words of the questions on standard error: serve\n", text)

    def test_the_output_says_what_the_list_cannot_show(self):
        for moved, status, extra in (("new: 0\ngone: 0", 0, {}), ("new: 1", 1, {"mcp": 2}),
                                     ("gone: 1", 1, {"listed_entries": entries({"serve": 1, "mcp": 2})})):
            with self.subTest(moved):
                got, text = self.told(**extra)
                self.assertEqual(status, got, text)
                self.assertIn(f"\n{moved}\n", text)
                self.assertIn("\na fault alike behind every door is not a difference between doors and "
                              "moves nothing here\n", text)
                self.assertIn("\na step which moves code behind all doors at once is judged by two --answers files, "
                              "one from before and one from after\n", text)
        # new only by what is no difference of an answer: HTTP, or a question's word
        for name, extra in (("only --http is new", {"http_differs": ["r"]}),
                            ("only a word is new", {"logs": [("serve", b"asked about vorbelin")],
                                                    "words": ["vorbelin"]})):
            with self.subTest(name):
                got, text = self.told(**extra)
                self.assertEqual(1, got, text)
                self.assertIn("\nnew: 1\n", text)
                for sentence in ("a fault alike behind every door", "a step which moves code behind all doors"):
                    self.assertIn(f"\n{sentence}", text)
        _, text = self.told(known=False)
        self.assertIn("give --known the list of known differences, and compare the --answers files of two runs\n", text)

    def test_the_tracked_list_is_in_order_and_names_what_is_asked(self):
        known = cross_door.load_known(KNOWN)
        self.assertTrue(known)
        self.assertEqual(sorted(known, key=cross_door.entry_order), known)
        self.assertEqual(len(known), len({cross_door.entry_key(e) for e in known}))
        doors = {r["id"]: r["doors"] for r in REQUESTS}
        for entry in known:
            self.assertIn(entry["door"], doors[entry["request"]])
            self.assertIn(entry["against"], doors[entry["request"]])
        self.assertEqual({"c", "dart", "serve", "mcp", "cli"},
                         {e["door"] for e in known} | {e["against"] for e in known})
        self.assertNotRegex(KNOWN.read_text(encoding="utf-8"), r"/(Users|home|private|var|tmp)/")


class FakeDoor(unittest.TestCase):
    """The tool in front of a `searchd` that is a small script; no Zig."""

    def run_tool(self, body: str, *extra) -> tuple:
        with tempfile.TemporaryDirectory() as scratch:
            fake = Path(scratch) / "searchd"
            fake.write_text(f"#!{sys.executable}\nimport sys\n{body}\n", encoding="utf-8")
            fake.chmod(0o755)
            out = io.StringIO()
            status = cross_door.main(["--searchd", str(fake), *extra], out=out)
        return status, out.getvalue()

    def test_a_setup_question_with_a_short_answer_ends_the_run_as_incomplete(self):
        chunk, cursor = "result.hits.0.chunk_id", "result.next_cursor"
        questions = {
            "tarnish": ("find", {"query": "tarnish"}, chunk),
            "tarnoz": ("find", {"query": "tarnoz", "principal_labels": ["keepers"]}, chunk),
            "find cursor": ("find", {"query": "harbor", "page_size": 1}, cursor),
            "scan cursor": ("scan", {"pattern": "harbor", "page_size": 1}, cursor),
            "list cursor": ("list_files", {"page_size": 2}, cursor),
        }
        null_hit, null_cursor = '{"result": {"hits": [{"chunk_id": null}]}}', '{"result": {"next_cursor": null}}'
        rows = (("tarnish", "no hit", '{"result": {"hits": []}}'),  # IndexError
                ("tarnish", "no hits list", '{"result": {}}'),  # KeyError
                ("tarnish", "no result", '{"error": {}}'),  # KeyError
                ("tarnish", "hits null", '{"result": {"hits": null}}'),  # TypeError
                ("tarnish", "an empty line", ""),  # ValueError
                ("tarnish", "null", null_hit),
                ("tarnish", "a number", '{"result": {"hits": [{"chunk_id": 7}]}}'),
                ("tarnoz", "null", null_hit),
                ("find cursor", "null", null_cursor),
                ("scan cursor", "null", null_cursor),
                ("scan cursor", "no cursor", '{"result": {}}'),
                ("list cursor", "null", null_cursor),
                ("list cursor", "no cursor", '{"result": {}}'))
        good = '{"result": {"hits": [{"chunk_id": "a"}], "next_cursor": "c"}}'
        for question, name, answer in rows:
            method, params, missing = questions[question]
            with self.subTest(f"{question}: {name}"):
                status, text = self.run_tool(
                    'if sys.argv[1] == "serve":\n'
                    '    import json\n'
                    '    asked = json.loads(sys.stdin.readline())\n'
                    f'    bad = (asked["method"], asked["params"]) == ({method!r}, {params!r})\n'
                    f'    print({answer!r} if bad else {good!r})')
                self.assertEqual(2, status, text)
                self.assertEqual(f"INCOMPLETE: the setup question {method} {json.dumps(params)}: the serve door's "
                                 f"answer holds no {missing}", text.splitlines()[-1])

    def test_only_with_an_id_the_request_file_lacks_is_refused_before_anything_runs(self):
        status, text = self.run_tool('sys.exit("ran")', "--only", "search-lexical,no-such,nor-this")
        self.assertEqual((2, "INCOMPLETE: --only names no request: 'no-such', 'nor-this'\n"), (status, text))

    def test_an_empty_entry_of_only_is_passed_over(self):
        asked = []

        def run_all(args, requests, work, out):
            asked.append([r["id"] for r in requests])
            return 0

        with mock.patch.object(cross_door, "run_all", run_all):
            without = self.run_tool("", "--only", "search-lexical")
            trailing = self.run_tool("", "--only", "search-lexical,")
        self.assertEqual(without, trailing)
        self.assertEqual(0, trailing[0], trailing[1])
        self.assertEqual([["search-lexical"], ["search-lexical"]], asked)


@unittest.skipIf(os.environ.get("SEARCH_SIMPLI_NO_ZIG"), "SEARCH_SIMPLI_NO_ZIG")
class WholeTool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.searchd = build_searchd(Path(cls.scratch.name)).resolve()

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def run_tool(self, *extra, searchd=None):
        out = io.StringIO()
        status = cross_door.main(["--searchd", str(searchd or self.searchd), *extra], out=out)
        return status, out.getvalue()

    def planted_evidence(self, name: str, fault: str) -> Path:
        """A `searchd` whose `evidence` command answers with `fault` done to
        its list."""
        path = Path(self.scratch.name) / f"planted-evidence-{name}"
        path.write_text(f"""#!{sys.executable}
import json, os, subprocess, sys
argv = [{str(self.searchd)!r}, *sys.argv[1:]]
if sys.argv[1:2] != ["evidence"]:
    os.execv(argv[0], argv)
done = subprocess.run(argv, capture_output=True)
doc = json.loads(done.stdout)
found = doc["evidence"]
{fault}
print(json.dumps(doc, ensure_ascii=False, separators=(",", ":")))
sys.exit(done.returncode)
""", encoding="utf-8")
        path.chmod(0o755)
        return path

    def test_a_fault_in_the_command_lines_evidence_is_named(self):
        faults = {
            "fewer": ("found.pop()", r"results: length"),
            "swapped": ("found[0], found[1] = found[1], found[0]", r"results\[\*\]\.chunk_id: value"),
            "score": ("found[0]['fused_score'] += 0.25", r"results\[\*\]\.score: value"),
        }
        _, clean = self.run_tool("--only", "search-lexical")
        for name, (fault, told) in faults.items():
            with self.subTest(name):
                pattern = rf"\n  cli +{told} \(against serve\): 1; search-lexical\n"
                self.assertNotRegex(clean, pattern)
                _, text = self.run_tool("--only", "search-lexical", searchd=self.planted_evidence(name, fault))
                self.assertRegex(text, pattern)

    def planted(self) -> Path:
        """A `searchd` whose `mcp` door drops every warning, standing in for a
        build with that fault."""
        path = Path(self.scratch.name) / "planted-searchd"
        if not path.exists():
            path.write_text(f"""#!{sys.executable}
import json, os, subprocess, sys
argv = [{str(self.searchd)!r}, *sys.argv[1:]]
if sys.argv[1:2] != ["mcp"]:
    os.execv(argv[0], argv)
done = subprocess.run(argv, capture_output=True)
for line in done.stdout.decode().splitlines():
    doc = json.loads(line)
    found = doc.get("result", {{}}).get("structuredContent", {{}})
    if "warnings" in found:
        del found["warnings"]
        doc["result"]["content"][0]["text"] = json.dumps(found, ensure_ascii=False)
        line = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    sys.stdout.buffer.write((line + "\\n").encode())
sys.stderr.buffer.write(done.stderr)
sys.exit(done.returncode)
""", encoding="utf-8")
            path.chmod(0o755)
        return path

    def test_three_doors_answer_every_request_and_the_dropped_warning_is_caught(self):
        record = Path(self.scratch.name) / "answers.jsonl"
        status, plain = self.run_tool("--answers", str(record))
        answers = {}
        for line in record.read_text(encoding="utf-8").split("\n"):
            if line:
                got = json.loads(line)
                answers[got["id"]] = got
        over = answers["error-span-over-limit"]["answers"]
        for door, value in over.items():  # the 400-line limit, not the end of the file
            self.assertEqual("capacity", value["error"]["code"], door)
        asked = [r for r in REQUESTS if "mcp" in r["doors"]
                 and {"principal_labels", "query_vector"} & set(r.get("args", {}))]
        self.assertTrue(asked)
        for r in asked:  # CAP-13: an mcp that began to accept them fails here
            self.assertIn("error", answers[r["id"]]["answers"]["mcp"], r["id"])
        self.assertEqual(2, answers["error-find-mode"]["cli_exit"])  # kept, not compared
        for line in record.read_text(encoding="utf-8").split("\n"):
            if line.startswith('{"id": "error-'):
                got = json.loads(line)
                refused = [d for d, v in got["answers"].items() if isinstance(v, dict) and "error" in v]
                if got["answers"]:  # none where only the library doors can say it
                    self.assertTrue(refused, got["id"])
        self.assertIn(status, (0, 1), plain[-2000:])
        for request in REQUESTS:
            self.assertIn(f"\n{request['id']}: ", plain)
        for name, _ in cross_door.RULES:
            self.assertIn(f"\n  {name}: ", plain)
        self.assertIn("LEFT OUT: the c door", plain)
        for name, _ in cross_door.NOT_COMPARED:
            self.assertIn(f"\n  {name}: ", plain)
        _, sound = self.run_tool("--only", "search-lexical")
        self.assertNotRegex(sound, r"\n  mcp +warnings: ")
        _, planted = self.run_tool("--only", "search-lexical", searchd=self.planted())
        self.assertRegex(planted, r"\n  mcp +warnings: absent \(against serve\): 1; search-lexical\n")

    def test_the_tracked_list_is_todays_engine_through_the_doors_that_run(self):
        status, text = self.run_tool("--known", str(KNOWN))
        told = text[text.index("against the list of known differences"):]
        self.assertEqual(0, status, told[:6000])
        self.assertIn("\nnew: 0\ngone: 0\nstanding: ", told)
        self.assertIn("left out, not compared: the c door did not run", told)
        self.assertIn("left out, not compared: the dart door did not run", told)

    def test_the_list_catches_a_fault_in_a_request_that_differs_already(self):
        """S9-T20's plants b, c, d in the command line's `evidence`, and a door
        that drops a warning: the request differs before and after, so only
        the list can tell."""
        status, clean = self.run_tool("--only", "search-lexical", "--known", str(KNOWN))
        self.assertEqual(0, status, clean[-3000:])
        planted = {
            "fewer": (self.planted_evidence("fewer", "found.pop()"), r"cli against serve results: length"),
            "swapped": (self.planted_evidence("swapped", "found[0], found[1] = found[1], found[0]"),
                        r"cli against serve results\[0\]\.chunk_id: value"),
            "score": (self.planted_evidence("score", "found[0]['fused_score'] += 0.25"),
                      r"cli against serve results\[0\]\.score: value"),
            "warning": (self.planted(), r"mcp against serve warnings: absent"),
        }
        for name, (searchd, told) in planted.items():
            with self.subTest(name):
                status, text = self.run_tool("--only", "search-lexical", "--known", str(KNOWN), searchd=searchd)
                self.assertEqual(1, status)
                self.assertIn("\nrequests: 1; equal: 0; differing: 1;", text)  # as before the fault
                new = text[text.index("\nnew: "):text.index("\ngone: ")]
                self.assertRegex(new, rf"\n  search-lexical {told}")

    def test_a_name_of_another_door_in_the_command_lines_evidence_is_new(self):
        renames = {
            "list": ("doc['results'] = doc.pop('evidence')", r"cli against serve cli:results: extra"),
            "score": ("[x.__setitem__('score', x.pop('fused_score')) for x in found]",
                      r"cli against serve results\[0\]\.cli:score: extra"),
        }
        for name, (fault, told) in renames.items():
            with self.subTest(name):
                status, text = self.run_tool("--only", "search-lexical", "--known", str(KNOWN),
                                             searchd=self.planted_evidence(f"renamed-{name}", fault))
                self.assertEqual(1, status)
                self.assertRegex(text[text.index("\nnew: "):text.index("\ngone: ")], rf"\n  search-lexical {told}")

    def test_two_runs_write_one_list(self):
        written = [Path(self.scratch.name) / f"known-{n}.jsonl" for n in (1, 2)]
        for path in written:
            self.run_tool("--write-known", str(path))
        self.assertEqual(written[0].read_bytes(), written[1].read_bytes())
        status, text = self.run_tool("--only", "search-lexical", "--write-known", str(written[0]) + ".3")
        self.assertEqual(2, status, text)

    @unittest.skipUnless(os.environ.get("CROSS_DOOR_LIB"), "CROSS_DOOR_LIB names no shared library")
    def test_the_library_doors(self):
        dart = shutil.which("dart")
        extra = ["--lib", os.environ["CROSS_DOOR_LIB"], *(["--dart", dart] if dart else [])]
        status, text = self.run_tool(*extra, "--known", str(KNOWN))
        self.assertNotIn("LEFT OUT: the c door", text)
        self.assertEqual(0, status, text[text.index("against the list of known differences"):][:6000])


if __name__ == "__main__":
    unittest.main()
