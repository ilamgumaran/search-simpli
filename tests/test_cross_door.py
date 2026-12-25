"""S9-T20: the tool that sends one request through all five doors
(`scripts/cross_door.py`, its request file `tests/cross_door_requests.jsonl`).

The request file against `contracts/`, the wrapping table's rules one by one,
and the whole tool through `serve`, `mcp` and the command line with a real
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
import unittest
from pathlib import Path

from tests.test_folder_surfaces import build_searchd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cross_door  # noqa: E402

REQUESTS = cross_door.load_requests(cross_door.REQUESTS)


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

    def test_the_cli_evidence_list_is_the_results(self):
        entry = {"chunk_id": "a", "path": "p", "start_line": 1, "end_line": 2, "content": "c", "fused_score": 0.5,
                 "lexical_score": 2.0}
        want = {"chunk_id": "a", "content": "c", "citation": {"path": "p", "start_line": 1, "end_line": 2},
                "score": 0.5, "ranking": {"lexical": {"score": 2.0}}}
        self.assertEqual({"results": [want]}, cross_door.cli_results("search_knowledge", {"evidence": [entry]}))
        self.assertEqual({"evidence": [entry]}, cross_door.cli_results("find", {"evidence": [entry]}))

    def test_cli_standard_error_of_a_success_is_kept(self):
        value = cross_door.cli_value(b'{"a":1}\n\n--stderr--\nnote\n\n--exit 0\n')
        self.assertEqual("note\n", value["cli_stderr"])

    def test_a_batch_of_one_is_only_read_chunks(self):
        self.assertIsInstance(cross_door.library_value("c", "read_chunk", True, '[{"a":1}]'), dict)
        self.assertIsInstance(cross_door.library_value("c", "read_chunk", True, '[{"a":1},{"a":2}]'), list)
        self.assertIsInstance(cross_door.library_value("c", "find", True, '[{"a":1}]'), list)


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

    @unittest.skipUnless(os.environ.get("CROSS_DOOR_LIB"), "CROSS_DOOR_LIB names no shared library")
    def test_the_library_doors(self):
        dart = shutil.which("dart")
        extra = ["--lib", os.environ["CROSS_DOOR_LIB"], *(["--dart", dart] if dart else [])]
        status, text = self.run_tool(*extra)
        self.assertIn(status, (0, 1), text[-2000:])
        self.assertNotIn("LEFT OUT: the c door", text)


if __name__ == "__main__":
    unittest.main()
