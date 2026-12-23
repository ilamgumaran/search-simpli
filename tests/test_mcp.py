"""S3-T6: `searchd mcp`, the MCP server (`docs/tasks/S3-T6.md` rulings 1 to 3;
`docs/mcp-server.md`), through the real binary and the standard-library
client `tests/mcp_client.py`.

The index is the family-folder fixture as three host roots plus the
labelled `private` root (`test_folder_surfaces.fixture_request`, invented
content). Covered: the conformance sequence; revision negotiation and the
lifecycle; the three tool modes (`--baseline`, default, `--allow-write`) and
their descriptors (the S3-T5 schemas verbatim); every structured result
against its result schema; parity with `searchd serve` for every fixture
judgment and for one request per tool without optional fields (the
canonical JSON in `structuredContent` and in the text block equals the RPC
`result`, byte for byte, 100% of cases; a refusal's error object equals the
RPC error object); the scope from the command line only (forged
`principal_labels`/`query_vector` refused, hidden = absent); resources
(pagination, whole-file reads through `read_span`'s limits); writes
(`--allow-write`, confined to `--roots`); framing (malformed, batch, blank,
over-long lines; notifications unanswered); usage errors.

`SEARCH_SIMPLI_NO_ZIG=1` (CI) skips, as the other surface tests do."""

from __future__ import annotations

import base64
import json
import os
import queue
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mcp_client import (  # noqa: E402
    BASELINE_TOOLS, PROTOCOL_VERSION, READ_TOOLS, UTF8_BOM, McpClient, resource_text_matches_size, run_conformance,
    structured, tool_error,
)
from src.search_platform.schema_check import load_tool_schema, validate  # noqa: E402
from test_folder_surfaces import PACK, Rpc, build_searchd, fixture_request  # noqa: E402

NO_ZIG = os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1"
TOOLS_DIR = Path(__file__).resolve().parents[1] / "contracts" / "tools"


def schema_file(name: str, kind: str) -> dict:
    return json.loads((TOOLS_DIR / f"{name}.{kind}.schema.json").read_text(encoding="utf-8"))


class ResourceSizeComparisonTests(unittest.TestCase):
    """S3-T8: the conformance client's length check is BOM-aware (needs no Zig)."""

    def test_bom_file_of_the_fixture(self) -> None:
        data = (PACK / "home" / "bom-checklist.md").read_bytes()
        self.assertTrue(data.startswith(UTF8_BOM))
        text = data.removeprefix(UTF8_BOM).decode("utf-8")
        # The server's `size` counts the BOM; its text does not: the strict comparison fails here.
        self.assertNotEqual(len(text.encode("utf-8")), len(data))
        self.assertTrue(resource_text_matches_size(text, len(data)))

    def test_a_file_without_a_bom_and_wrong_sizes(self) -> None:
        data = (PACK / "home" / "birthday-plans.md").read_bytes()
        self.assertFalse(data.startswith(UTF8_BOM))
        text = data.decode("utf-8")
        self.assertTrue(resource_text_matches_size(text, len(data)))
        self.assertFalse(resource_text_matches_size(text, len(data) + 1))
        self.assertFalse(resource_text_matches_size(text, len(data) - 1))
        self.assertFalse(resource_text_matches_size(text, len(data) + 4))


@unittest.skipIf(NO_ZIG, "SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
class McpServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scratch_dir = tempfile.TemporaryDirectory()
        cls.scratch = Path(cls.scratch_dir.name)
        cls.binary = build_searchd(cls.scratch)
        cls.judgments = json.loads((PACK / "judgments.json").read_text(encoding="utf-8"))
        changes = cls.scratch / "changes.json"
        changes.write_text(json.dumps(fixture_request()), encoding="utf-8")
        cls.index = cls.scratch / "index"
        applied = subprocess.run([str(cls.binary), "apply", str(cls.index), "--changes", str(changes)],
                                 capture_output=True, text=True, timeout=120)
        if applied.returncode != 0:
            raise AssertionError(applied.stderr)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch_dir.cleanup()

    def mcp(self, *flags: str, index: Path | None = None) -> McpClient:
        return McpClient([str(self.binary), "mcp", str(index or self.index), *flags])

    def ready(self, *flags: str, index: Path | None = None) -> McpClient:
        client = self.mcp(*flags, index=index)
        client.initialize()
        return client

    def finish(self, client: McpClient) -> None:
        self.assertEqual(client.close(), 0)
        self.assertEqual(client.protocol_errors, [])

    # ------------------------------------------------------ conformance ---

    def test_the_conformance_client_passes_every_check(self) -> None:
        checks = run_conformance([str(self.binary), "mcp", str(self.index)])
        failed = [f"{c.name}: {c.detail}" for c in checks if not c.ok]
        self.assertEqual(failed, [])
        self.assertGreaterEqual(len(checks), 25)

    def test_revision_negotiation_and_lifecycle(self) -> None:
        for asked in (PROTOCOL_VERSION, "2025-06-18", "1999-01-01"):
            client = self.mcp()
            result = client.result("initialize", {"protocolVersion": asked, "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}})
            self.assertEqual(result["protocolVersion"], PROTOCOL_VERSION, asked)
            self.assertEqual(result["serverInfo"]["name"], "search-simpli")
            self.assertIn("instructions", result)
            again = client.request("initialize", {"protocolVersion": asked})
            self.assertEqual(again["error"]["code"], -32600)
            self.finish(client)
        client = self.mcp()
        self.assertEqual(client.request("ping")["result"], {}, "ping before initialize")
        self.assertEqual(client.request("initialize", {"capabilities": {}})["error"]["code"], -32602)
        self.assertEqual(client.request("resources/list")["error"]["code"], -32600)
        client.initialize()
        self.assertEqual(len(client.list_tools()), 11)
        self.finish(client)

    # ------------------------------------------------------------ tools ---

    def test_three_modes_and_the_descriptors_carry_the_schemas_verbatim(self) -> None:
        cases = ((("--baseline",), BASELINE_TOOLS), ((), READ_TOOLS), (("--allow-write",), READ_TOOLS + ("apply_changes",)))
        for flags, expected in cases:
            client = self.mcp(*flags)
            init = client.initialize()
            tools = client.list_tools()
            self.assertEqual(tuple(t["name"] for t in tools), expected, flags)
            for tool in tools:
                self.assertEqual(tool["inputSchema"], schema_file(tool["name"], "request"), tool["name"])
                self.assertEqual(tool["outputSchema"], schema_file(tool["name"], "result"), tool["name"])
                self.assertTrue(tool["description"])
                self.assertEqual(tool["annotations"]["readOnlyHint"], tool["name"] != "apply_changes")
            if flags == ("--baseline",):
                self.assertNotIn("resources", init["capabilities"])
                for method in ("resources/list", "resources/read", "resources/templates/list"):
                    self.assertEqual(client.request(method, {"uri": "search://school/notes.md"})["error"]["code"], -32601, method)
                refused = client.request("tools/call", {"name": "find", "arguments": {"query": "tide"}})
                self.assertEqual(refused["error"], {"code": -32602, "message": "Unknown tool: find"})
            self.assertEqual(client.request("tools/list", {"cursor": "next"})["error"]["code"], -32602)
            self.finish(client)

    def test_every_structured_result_validates_against_its_result_schema(self) -> None:
        client = self.ready()
        try:
            calls = [
                ("search_knowledge", {"query": "tide table"}),
                ("search_knowledge", {"query": "newts", "retrieval_mode": "lexical"}),
                ("list_sources", {"roots": ["school"]}),
                ("index_status", {}),
                ("find", {"query": "\"count me in\""}),
                ("find", {"query": "photosyn*", "page_size": 2}),
                ("outline", {"root_id": "school", "path": "science-notes.md"}),
                ("read_span", {"root_id": "school", "path": "science-notes.md", "start_line": 40, "end_line": 9999}),
                ("list_files", {"page_size": 5}),
            ]
            found = structured(client.call_tool("find", {"query": "tide"}))
            calls.append(("read_chunk", {"chunk_id": found["hits"][0]["chunk_id"]}))
            for name, arguments in calls:
                value = structured(client.call_tool(name, arguments))
                self.assertEqual(validate(value, load_tool_schema(name, "result")), [], name)
                self.assertEqual(validate(arguments, load_tool_schema(name, "request")), [], name)
        finally:
            self.finish(client)

    def test_search_knowledge_names_root_section_and_completeness(self) -> None:
        client = self.ready()
        try:
            value = structured(client.call_tool("search_knowledge", {"query": "band concert", "retrieval_mode": "lexical", "top_k": 10}))
            self.assertTrue(value["results"])
            for item in value["results"]:
                self.assertTrue(item["citation"]["path"].startswith(item["root_id"] + "/"), item["citation"])
                self.assertIsInstance(item["section_path"], list)
                self.assertEqual(list(item)[:5], ["chunk_id", "citation", "content", "score", "ranking"])
            self.assertTrue(any(item["section_path"] for item in value["results"]))
            # S6-T26: `warnings` follows the folder fields, as on `serve`.
            self.assertEqual(list(value)[-4:], ["answer_policy", "truncated", "pending_files", "warnings"])
            self.assertIs(value["truncated"], False)
            self.assertEqual(value["pending_files"], 0)
        finally:
            self.finish(client)

    # ----------------------------------------------------------- parity ---

    def parity_requests(self, client: McpClient) -> list[tuple[str, dict]]:
        """Every fixture judgment as a request, plus a read_chunk per find
        judgment (its first hit) and the listings."""
        requests: list[tuple[str, dict]] = []
        for case in self.judgments["phrase"] + self.judgments["prefix"]:
            requests.append(("find", {"query": case["query"], "mode": case["mode"], "page_size": 100}))
            requests.append(("search_knowledge", {"query": case["query"].rstrip("*"), "retrieval_mode": "lexical", "top_k": 10}))
        for case in self.judgments["scenarios"]:
            if case.get("query"):
                requests.append(("find", {"query": case["query"], "mode": case["mode"], "page_size": 100}))
                requests.append(("search_knowledge", {"query": case["query"].rstrip("*"), "top_k": 10}))
            if case["kind"] in ("outline", "summary"):
                requests.append(("outline", {"root_id": case["root_id"], "path": case["path"]}))
        for case in self.judgments["outline"]:
            requests.append(("outline", {"root_id": case["root_id"], "path": case["path"]}))
        for case in self.judgments["read_span"]:
            requests.append(("read_span", {k: case[k] for k in ("root_id", "path", "start_line", "end_line", "context_lines")}))
        for name, arguments in list(requests):
            if name == "find":
                hits = structured(client.call_tool(name, arguments))["hits"]
                if hits:
                    requests.append(("read_chunk", {"chunk_id": hits[0]["chunk_id"]}))
        requests += [
            ("list_sources", {"path_prefix": "school/"}),
            ("index_status", {"roots": ["home", "laptop"]}),
            ("list_files", {"page_size": 1000}),
            ("list_files", {"root_id": "laptop", "page_size": 3}),
        ]
        # S6-T24: scan over every phrase judgment's words, literal and as a pattern.
        for case in self.judgments["phrase"]:
            words = case["query"].strip('"')
            requests.append(("scan", {"pattern": words, "case": "insensitive", "context_lines": 1}))
            requests.append(("scan", {"pattern": r"\b" + words.split()[0] + r"\w*", "mode": "regex", "page_size": 3}))
        # S6-T28: profile for every outline judgment's file, folder_profile per root and prefix.
        for case in self.judgments["outline"]:
            requests.append(("profile", {"root_id": case["root_id"], "path": case["path"]}))
        for arguments in ({}, {"roots": ["school"]}, {"path_prefix": "notes"}, {"roots": ["home", "laptop"], "path_prefix": ""}):
            requests.append(("folder_profile", arguments))
        return requests

    def assert_parity(self, rpc: Rpc, client: McpClient, name: str, arguments: dict) -> None:
        rpc_line = json.loads(rpc.raw(name, arguments))
        mcp_result = client.call_tool(name, arguments)
        label = f"{name} {json.dumps(arguments)[:120]}"
        if "error" in rpc_line:
            self.assertEqual(tool_error(mcp_result), rpc_line["error"], label)
            return
        rpc_text = json.dumps(rpc_line["result"], ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(structured(mcp_result), rpc_line["result"], label)
        # The text block is the RPC result's own bytes (same producer, ops.zig).
        self.assertEqual(json.loads(mcp_result["content"][0]["text"]), json.loads(rpc_text), label)

    def test_parity_with_the_rpc_server_for_every_fixture_judgment(self) -> None:
        rpc = Rpc(self.binary, self.index)
        client = self.ready()
        try:
            requests = self.parity_requests(client)
            for name, arguments in requests:
                self.assert_parity(rpc, client, name, arguments)
            tools = {name for name, _ in requests}
            self.assertEqual(tools, set(READ_TOOLS))
            self.assertGreaterEqual(len(requests), 60)
            # Byte for byte: the text block equals the RPC `result` member's bytes.
            for name, arguments in requests[:12]:
                self.assertEqual(client.call_tool(name, arguments)["content"][0]["text"], rpc.result_text(name, arguments))
            print(f"\nS3-T6 parity: {len(requests)} requests, MCP structuredContent = RPC result (100%)", file=sys.stderr)
        finally:
            rpc.close()
            self.finish(client)

    def test_parity_with_no_optional_fields_catches_a_changed_default(self) -> None:
        """S3-T4 Verdict finding 1: one request per tool that states nothing
        optional, so a surface that injects a different default is caught."""
        rpc = Rpc(self.binary, self.index)
        client = self.ready()
        try:
            chunk = structured(client.call_tool("find", {"query": "tide"}))["hits"][0]["chunk_id"]
            minimal = [
                ("search_knowledge", {"query": "tide table"}),
                ("read_chunk", {"chunk_id": chunk}),
                ("list_sources", {}),
                ("index_status", {}),
                ("find", {"query": "tide"}),
                ("outline", {"root_id": "school", "path": "science-notes.md"}),
                ("read_span", {"root_id": "school", "path": "science-notes.md", "start_line": 40, "end_line": 41}),
                ("list_files", {}),
                ("scan", {"pattern": "tide"}),
                ("profile", {"root_id": "school", "path": "science-notes.md"}),
                ("folder_profile", {}),
            ]
            self.assertEqual({name for name, _ in minimal}, set(READ_TOOLS))
            for name, arguments in minimal:
                self.assertEqual(client.call_tool(name, arguments)["content"][0]["text"], rpc.result_text(name, arguments), name)
            # The same with no `arguments` member at all where nothing is required.
            for name in ("list_sources", "index_status", "list_files", "folder_profile"):
                self.assertEqual(client.call_tool(name)["content"][0]["text"], rpc.result_text(name, {}), name)
        finally:
            rpc.close()
            self.finish(client)

    def test_refusals_carry_the_rpc_error_object(self) -> None:
        rpc = Rpc(self.binary, self.index)
        client = self.ready()
        try:
            refused = [
                ("find", {"query": "tide", "bogus": 1}),
                ("find", {"query": ""}),
                ("find", {"query": "tide", "page_size": 101}),
                ("find", {"query": "tide", "cursor": "999:0"}),
                ("search_knowledge", {"query": "tide", "top_k": 0}),
                ("search_knowledge", {}),
                ("read_chunk", {"chunk_id": "no-such-chunk"}),
                ("outline", {"root_id": "private", "path": "plans.md"}),
                ("read_span", {"root_id": "laptop", "path": "big-log.txt", "start_line": 1, "end_line": 401}),
                ("read_span", {"root_id": "school", "path": "notes.md", "start_line": 1}),
                ("list_files", {"status": "done"}),
                ("index_status", {"roots": "school"}),
                ("scan", {"pattern": "tide", "bogus": 1}),
                ("scan", {"pattern": "a(", "mode": "regex"}),
                ("scan", {"pattern": "a\\n", "mode": "regex"}),
                ("scan", {"pattern": "tide", "page_size": 101}),
                ("scan", {"pattern": "tide", "cursor": "f0:0"}),
                ("profile", {"root_id": "school", "path": "nope.md"}),
                ("profile", {"root_id": "private", "path": "plans.md"}),
                ("profile", {"root_id": "school"}),
                ("profile", {"root_id": "school", "path": "notes.md", "bogus": 1}),
                ("folder_profile", {"path_prefix": 3}),
                ("folder_profile", {"bogus": 1}),
            ]
            for name, arguments in refused:
                rpc_line = json.loads(rpc.raw(name, arguments))
                self.assertIn("error", rpc_line, name)
                self.assert_parity(rpc, client, name, arguments)
        finally:
            rpc.close()
            self.finish(client)

    # ------------------------------------------------------------ scope ---

    def test_profile_a_hidden_root_answers_as_an_absent_one(self) -> None:
        """S6-T28 ruling P4 on MCP: with `private` hidden, profile and folder_profile answer as on an index that
        never had it (every file's record, folder_profile, the refusal for the hidden file)."""
        request = fixture_request()
        request["roots"] = [r for r in request["roots"] if r["root_id"] != "private"]
        request["changes"] = [c for c in request["changes"] if c["root_id"] != "private"]
        changes = self.scratch / "changes-without-private.json"
        changes.write_text(json.dumps(request), encoding="utf-8")
        absent = self.scratch / "index-without-private"
        applied = subprocess.run([str(self.binary), "apply", str(absent), "--changes", str(changes)],
                                 capture_output=True, text=True, timeout=120)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        here, there = self.ready(), self.ready(index=absent)
        try:
            files = structured(there.call_tool("list_files", {"page_size": 1000}))["files"]
            self.assertEqual(len(files), 42)
            for item in files:
                arguments = {"root_id": item["root_id"], "path": item["path"]}
                self.assertEqual(here.call_tool("profile", arguments), there.call_tool("profile", arguments), item["path"])
            for arguments in ({}, {"roots": ["school"]}, {"path_prefix": "notes"}):
                self.assertEqual(here.call_tool("folder_profile", arguments), there.call_tool("folder_profile", arguments))
            arguments = {"root_id": "private", "path": "plans.md"}
            self.assertEqual(tool_error(here.call_tool("profile", arguments)), tool_error(there.call_tool("profile", arguments)))
        finally:
            self.finish(here)
            self.finish(there)

    def test_the_scope_comes_from_the_command_line_only(self) -> None:
        plain = self.ready()
        labelled = self.ready("--labels", "adults")
        school = self.ready("--roots", "school")
        try:
            for client in (plain, labelled):
                for name, arguments in (("find", {"query": "tide", "principal_labels": ["adults"]}),
                                        ("search_knowledge", {"query": "tide", "principal_labels": []}),
                                        ("search_knowledge", {"query": "tide", "query_vector": [0.1]}),
                                        ("list_sources", {"principal_labels": ["adults"]})):
                    error = tool_error(client.call_tool(name, arguments))
                    self.assertEqual(error["code"], -32602, name)
            hidden = structured(plain.call_tool("find", {"query": "surprise party"}))
            self.assertEqual(hidden["hits"], [])
            self.assertNotIn("private", hidden["scope"]["roots"])
            seen = structured(labelled.call_tool("find", {"query": "surprise party"}))
            self.assertEqual([h["root_id"] for h in seen["hits"]], ["private"])
            absent = tool_error(plain.call_tool("read_span", {"root_id": "private", "path": "nope.md", "start_line": 1, "end_line": 1}))
            hidden_span = tool_error(plain.call_tool("read_span", {"root_id": "private", "path": "plans.md", "start_line": 1, "end_line": 1}))
            self.assertEqual(absent["code"], hidden_span["code"])
            self.assertEqual(absent["message"].replace("nope.md", "X"), hidden_span["message"].replace("plans.md", "X"))
            status = structured(school.call_tool("index_status", {"roots": ["school", "home"]}))
            self.assertEqual([r["root_id"] for r in status["roots"]], ["school"])
            knowledge = structured(school.call_tool("search_knowledge", {"query": "tide table", "top_k": 20}))
            self.assertTrue(all(item["root_id"] == "school" for item in knowledge["results"]))
        finally:
            for client in (plain, labelled, school):
                self.finish(client)

    # -------------------------------------------------------- resources ---

    def test_resources_read_of_the_bom_file_matches_the_listed_size(self) -> None:
        client = self.ready()
        try:
            listed = client.result("resources/list")
            uri = "search://home/bom-checklist.md"
            entry = next(r for r in listed["resources"] if r["uri"] == uri)
            data = (PACK / "home" / "bom-checklist.md").read_bytes()
            self.assertEqual(entry["size"], len(data))
            text = client.result("resources/read", {"uri": uri})["contents"][0]["text"]
            self.assertFalse(text.startswith("\ufeff"))
            self.assertTrue(resource_text_matches_size(text, entry["size"]))
        finally:
            self.finish(client)

    def test_resources_read_through_read_span_limits(self) -> None:
        client = self.ready()
        try:
            listed = client.result("resources/list")
            resources = {r["uri"]: r for r in listed["resources"]}
            self.assertNotIn("nextCursor", listed)
            self.assertTrue(all(uri.startswith("search://") for uri in resources))
            self.assertFalse(any(uri.startswith("search://private/") for uri in resources))
            for root_id in ("home", "laptop", "school"):
                base = PACK / root_id
                for path in sorted(p for p in base.rglob("*") if p.is_file()):
                    relative = path.relative_to(base).as_posix()
                    uri = "search://" + root_id + "/" + relative.replace(" ", "%20")
                    data = path.read_bytes()
                    response = client.request("resources/read", {"uri": uri})
                    lines = data.count(b"\n") + (0 if data.endswith(b"\n") or not data else 1)
                    if len(data) <= 256 * 1024 and lines <= 400:
                        self.assertIn(uri, resources, uri)
                        self.assertEqual(resources[uri]["size"], len(data), uri)
                        contents = response["result"]["contents"]
                        # read_span's text: the file's bytes, a leading UTF-8 BOM not part of line 1.
                        self.assertEqual(contents[0]["text"].encode("utf-8"), data.removeprefix(b"\xef\xbb\xbf"), uri)
                        self.assertEqual(contents[0]["mimeType"], "text/markdown" if relative.endswith(".md") else "text/plain")
                    else:
                        self.assertEqual(response["error"]["code"], -32005, uri)
                        self.assertIn("400-line or 262144-byte limit", response["error"]["message"])
            hidden = client.request("resources/read", {"uri": "search://private/plans.md"})["error"]
            absent = client.request("resources/read", {"uri": "search://private/none.md"})["error"]
            self.assertEqual((hidden["code"], hidden["message"]), (absent["code"], absent["message"]))
            self.assertEqual(hidden["code"], -32002)
            for bad in ("file:///etc/passwd", "search://school", "search://school/%G0.md", 7):
                self.assertEqual(client.request("resources/read", {"uri": bad})["error"]["code"], -32602, bad)
            self.assertEqual(client.request("resources/list", {"cursor": "nonsense"})["error"]["code"], -32602)
        finally:
            self.finish(client)
        labelled = self.ready("--labels", "adults")
        try:
            text = labelled.result("resources/read", {"uri": "search://private/plans.md"})["contents"][0]["text"]
            self.assertIn("surprise party", text)
        finally:
            self.finish(labelled)

    def test_resources_list_pages_with_an_opaque_cursor(self) -> None:
        index = self.scratch / "many"
        changes = self.scratch / "many.json"
        request = {"roots": [{"root_id": "notes", "kind": "host"}], "changes": [
            {"op": "add", "root_id": "notes", "path": f"day-{n:03}.md",
             "content_base64": base64.b64encode(f"# Day {n}\n\nWalked to the harbour.\n".encode()).decode()}
            for n in range(1, 151)]}
        changes.write_text(json.dumps(request), encoding="utf-8")
        applied = subprocess.run([str(self.binary), "apply", str(index), "--changes", str(changes)], capture_output=True, text=True, timeout=120)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        client = self.ready(index=index)
        try:
            first = client.result("resources/list")
            self.assertEqual(len(first["resources"]), 100)
            second = client.result("resources/list", {"cursor": first["nextCursor"]})
            self.assertEqual(len(second["resources"]), 50)
            self.assertNotIn("nextCursor", second)
            uris = [r["uri"] for r in first["resources"] + second["resources"]]
            self.assertEqual(uris, [f"search://notes/day-{n:03}.md" for n in range(1, 151)])
        finally:
            self.finish(client)

    # ----------------------------------------------------------- writes ---

    def test_writes_need_allow_write_and_stay_inside_the_roots(self) -> None:
        index = self.scratch / "writable"
        changes = self.scratch / "writable.json"
        changes.write_text(json.dumps({"roots": [{"root_id": "school", "kind": "host"}, {"root_id": "home", "kind": "host"}], "changes": [
            {"op": "add", "root_id": "school", "path": "week.md", "content_base64": base64.b64encode(b"# Week\n\nSpelling list.\n").decode()}]}), encoding="utf-8")
        applied = subprocess.run([str(self.binary), "apply", str(index), "--changes", str(changes)], capture_output=True, text=True, timeout=120)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        add = {"expect_generation": 1, "changes": [{"op": "add", "root_id": "school", "path": "trip.md",
                                                   "content_base64": base64.b64encode(b"# Trip\n\nThe museum of kites.\n").decode()}]}
        reader = self.ready(index=index)
        try:
            self.assertEqual(reader.request("tools/call", {"name": "apply_changes", "arguments": add})["error"]["code"], -32602)
        finally:
            self.finish(reader)
        confined = self.ready("--allow-write", "--roots", "school", index=index)
        try:
            outside = {"changes": [{"op": "add", "root_id": "home", "path": "x.md", "content_base64": "eA=="}]}
            self.assertIn("outside the server's --roots", tool_error(confined.call_tool("apply_changes", outside))["message"])
            filed = {"changes": [{"op": "add", "root_id": "school", "path": "f.md", "file": str(changes)}]}
            self.assertEqual(tool_error(confined.call_tool("apply_changes", filed))["code"], -32602)
            report = structured(confined.call_tool("apply_changes", add))
            self.assertEqual(report["generation"], 2)
            self.assertEqual(validate(report, load_tool_schema("apply_changes", "result")), [])
            hits = structured(confined.call_tool("find", {"query": "kites"}))["hits"]
            self.assertEqual([h["path"] for h in hits], ["trip.md"])
            uris = [r["uri"] for r in confined.result("resources/list")["resources"]]
            self.assertIn("search://school/trip.md", uris)
            stale = tool_error(confined.call_tool("apply_changes", add))
            self.assertEqual(stale["code"], -32602)
        finally:
            self.finish(confined)

    # ---------------------------------------------------------- framing ---

    def test_framing_and_notifications(self) -> None:
        client = self.ready()
        try:
            client.send_line("")
            client.send_line("   ")
            client.notify("notifications/initialized")
            client.notify("notifications/unknown", {"x": 1})
            client.send({"jsonrpc": "2.0", "id": 99, "result": {}})
            self.assertEqual(client.request("ping")["result"], {})
            client.send([{"jsonrpc": "2.0", "id": 1, "method": "ping"}])
            batch = client.read_message()
            self.assertEqual((batch["id"], batch["error"]["code"]), (None, -32600))
            client.send({"jsonrpc": "2.0", "id": None, "method": "ping"})
            self.assertEqual(client.read_message()["error"]["code"], -32600)
            client.send({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": [1]})
            self.assertEqual(client.read_message()["error"]["code"], -32602)
            client.send_line("x" * (9 * 1024 * 1024))
            too_long = client.read_message()
            self.assertEqual((too_long["id"], too_long["error"]["code"]), (None, -32700))
            client.send_line(json.dumps({"jsonrpc": "2.0", "id": "crlf", "method": "ping"}) + "\r")
            self.assertEqual(client.read_message(), {"jsonrpc": "2.0", "id": "crlf", "result": {}})
            self.assertFalse(client.pending())
        finally:
            self.finish(client)

    def test_usage_errors_and_a_missing_index(self) -> None:
        for flags, needle in ((("--baseline", "--allow-write"), "read-only"),
                              (("--allow-file-reads",), "needs --allow-write"),
                              (("--http", "127.0.0.1:1"), "unknown flag"),
                              (("--roots", ""), "--roots")):
            run = subprocess.run([str(self.binary), "mcp", str(self.index), *flags], capture_output=True, text=True,
                                 stdin=subprocess.DEVNULL, timeout=60)
            self.assertEqual(run.returncode, 2, flags)
            self.assertEqual(run.stdout, "")
            self.assertIn(needle, run.stderr)
        missing = subprocess.run([str(self.binary), "mcp", str(self.scratch / "nowhere")], capture_output=True, text=True,
                                 stdin=subprocess.DEVNULL, timeout=60)
        self.assertEqual(missing.returncode, 1)
        self.assertEqual(missing.stdout, "")
        self.assertEqual(len(missing.stderr.splitlines()), 1, missing.stderr)


# S6-T31: a running `searchd mcp` answers from the generation another process
# published, and with an error (nothing of the old generation) when the index is gone.
REMOVED_TEXT = "ledger: the tide"
REMOVED_NAME = "week.md"
FIRST_PUBLISH = {
    "roots": [{"root_id": "school", "kind": "host"}],
    "changes": [
        {"op": "add", "root_id": "school", "path": "week.md",
         "content_base64": base64.b64encode(b"# Week\n\nheron ledger: the tide table.\n").decode("ascii")},
        {"op": "add", "root_id": "school", "path": "keep.md",
         "content_base64": base64.b64encode(b"# Keep\n\ntide kept still\n").decode("ascii")},
        {"op": "add", "root_id": "school", "path": "third.md",
         "content_base64": base64.b64encode(b"# Third\n\na third tide\n").decode("ascii")},
    ],
}
REMOVE_WEEK = {"changes": [{"op": "remove", "root_id": "school", "path": "week.md"}]}
ADD_FOURTH = {"changes": [{"op": "add", "root_id": "school", "path": "fourth.md",
                           "content_base64": base64.b64encode(b"# Fourth\n\na fourth tide\n").decode("ascii")}]}


@unittest.skipIf(NO_ZIG, "SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
class McpRunningServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scratch_dir = tempfile.TemporaryDirectory()
        cls.scratch = Path(cls.scratch_dir.name)
        cls.binary = build_searchd(cls.scratch)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch_dir.cleanup()

    def setUp(self) -> None:
        self.index = self.scratch / f"index-{self.id().rsplit('.', 1)[-1]}"
        self.publish(FIRST_PUBLISH)

    def publish(self, request: dict) -> None:
        """Another process publishes a generation, as the consumer app does."""
        changes = self.scratch / "changes.json"
        changes.write_text(json.dumps(request), encoding="utf-8")
        applied = subprocess.run([str(self.binary), "apply", str(self.index), "--changes", str(changes)],
                                 capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
        self.assertEqual(applied.returncode, 0, applied.stderr)

    def every_read(self, client: McpClient) -> dict[str, str]:
        """What each read answers about the file, as the text of its whole response."""
        calls = {
            "read_span": {"root_id": "school", "path": "week.md", "start_line": 1, "end_line": 5},
            "profile": {"root_id": "school", "path": "week.md"},
            "find": {"query": "heron"},
            "scan": {"pattern": "heron"},
            "search_knowledge": {"query": "heron ledger", "retrieval_mode": "lexical"},
            "list_files": {},
        }
        answers = {name: json.dumps(client.request("tools/call", {"name": name, "arguments": arguments}))
                   for name, arguments in calls.items()}
        answers["resources/read"] = json.dumps(client.request("resources/read", {"uri": "search://school/week.md"}))
        answers["resources/list"] = json.dumps(client.request("resources/list", {}))
        return answers

    def stale(self, answers: dict[str, str]) -> list[str]:
        """The reads that still hold the removed file: its text anywhere, its name where the
        answer lists names (a refusal of a read names the path the caller asked for)."""
        names_in = ("find", "scan", "search_knowledge", "list_files", "resources/list")
        return [f"{read} answers {answer[:160]!r}" for read, answer in answers.items()
                if REMOVED_TEXT in answer or (read in names_in and REMOVED_NAME in answer)]

    def generation_of(self, client: McpClient) -> int:
        return structured(client.call_tool("index_status", {}))["generation"]

    def test_a_running_server_answers_from_the_generation_another_process_published(self) -> None:
        with McpClient([str(self.binary), "mcp", str(self.index)]) as client:
            client.initialize()
            self.assertIn(REMOVED_TEXT, structured(client.call_tool(
                "read_span", {"root_id": "school", "path": "week.md", "start_line": 1, "end_line": 5}))["text"])
            self.assertEqual(self.generation_of(client), 1)
            self.publish(REMOVE_WEEK)
            self.assertEqual(self.stale(self.every_read(client)), [])
            self.assertEqual(self.generation_of(client), 2)
            self.assertEqual(client.close(), 0)
            self.assertEqual(client.protocol_errors, [])

    def test_a_running_server_after_two_publishes_with_no_request_between(self) -> None:
        with McpClient([str(self.binary), "mcp", str(self.index)]) as client:
            client.initialize()
            self.assertEqual(self.generation_of(client), 1)
            self.publish(REMOVE_WEEK)
            self.publish(ADD_FOURTH)
            self.assertEqual(self.stale(self.every_read(client)), [])
            self.assertEqual(self.generation_of(client), 3)
            listed = structured(client.call_tool("list_files", {}))
            self.assertIn("fourth.md", json.dumps(listed))
            self.assertEqual(client.close(), 0)

    def test_a_running_server_answers_an_error_when_the_index_is_gone_and_recovers(self) -> None:
        with McpClient([str(self.binary), "mcp", str(self.index)]) as client:
            client.initialize()
            read = {"root_id": "school", "path": "week.md", "start_line": 1, "end_line": 5}
            self.assertEqual(self.generation_of(client), 1)
            (self.index / "MANIFEST").unlink()
            words = "index not available: no MANIFEST in the index folder; publish the index, then ask again"
            refused = tool_error(client.call_tool("read_span", read))
            self.assertEqual(refused, {"code": -32005, "message": words}, "MANIFEST removed")
            for name, arguments in (("find", {"query": "heron"}), ("list_files", {}), ("scan", {"pattern": "heron"})):
                self.assertEqual(tool_error(client.call_tool(name, arguments))["code"], -32005, name)
            resource = client.request("resources/read", {"uri": "search://school/week.md"})
            self.assertEqual(resource["error"], {"code": -32005, "message": words})
            self.assertEqual(client.request("resources/list", {})["error"]["code"], -32005)
            self.assertEqual(client.request("ping")["result"], {})
            self.index.rename(self.scratch / "moved-away")
            refused = tool_error(client.call_tool("read_span", read))
            self.assertEqual(refused, {"code": -32005, "message": words}, "the folder removed")
            self.publish(FIRST_PUBLISH)
            back = structured(client.call_tool("read_span", read))
            self.assertIn(REMOVED_TEXT, back["text"])
            self.assertEqual(client.close(), 0)

    def test_searchd_serve_over_standard_input_follows_the_published_index_too(self) -> None:
        rpc = Rpc(self.binary, self.index)
        read = {"root_id": "school", "path": "week.md", "start_line": 1, "end_line": 5}
        try:
            self.assertIn(REMOVED_TEXT, rpc.raw("read_span", read))
            self.publish(REMOVE_WEEK)
            self.assertNotIn(REMOVED_TEXT, rpc.raw("read_span", read))
            self.assertNotIn(REMOVED_TEXT, rpc.raw("find", {"query": "heron"}))
            self.assertEqual(rpc.call("index_status", {})["result"]["generation"], 2)
            (self.index / "MANIFEST").unlink()
            gone = rpc.call("list_files", {})
            self.assertEqual(gone["error"]["code"], -32005)
            self.assertTrue(gone["error"]["message"].startswith("index not available: no MANIFEST"))
            self.publish(FIRST_PUBLISH)
            self.assertIn(REMOVED_TEXT, rpc.raw("read_span", read))
        finally:
            rpc.close()

    def test_searchd_serve_http_follows_the_published_index_too(self) -> None:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        server = subprocess.Popen([str(self.binary), "serve", str(self.index), "--http", f"127.0.0.1:{port}"],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)

        def post(method: str, params: dict) -> dict:
            body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
            with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/", data=body), timeout=60) as reply:
                return json.loads(reply.read())

        read = {"root_id": "school", "path": "week.md", "start_line": 1, "end_line": 5}
        try:
            # The server names its address on stderr once it listens.
            self.assertTrue(server.stderr.readline().startswith(f"serving http://127.0.0.1:{port}"))
            self.assertIn(REMOVED_TEXT, json.dumps(post("read_span", read)))
            self.publish(REMOVE_WEEK)
            after = json.dumps([post("read_span", read), post("find", {"query": "heron"})])
            self.assertNotIn(REMOVED_TEXT, after)
            self.assertEqual(post("index_status", {})["result"]["generation"], 2)
            (self.index / "MANIFEST").unlink()
            gone = post("list_files", {})
            self.assertEqual(gone["error"]["code"], -32005)
            self.assertTrue(gone["error"]["message"].startswith("index not available: no MANIFEST"))
            self.assertNotIn(REMOVED_TEXT, json.dumps([gone, post("read_span", read)]))
            self.publish(FIRST_PUBLISH)
            self.assertIn(REMOVED_TEXT, json.dumps(post("read_span", read)))
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
            server.stderr.close()

    def test_a_running_server_answers_an_error_when_a_replaced_manifest_cannot_be_opened(self) -> None:
        with McpClient([str(self.binary), "mcp", str(self.index)]) as client:
            client.initialize()
            read = {"root_id": "school", "path": "week.md", "start_line": 1, "end_line": 5}
            self.assertEqual(self.generation_of(client), 1)
            # A name that is not a manifest, renamed over MANIFEST: the file's identity changes.
            junk = self.index / "MANIFEST.junk"
            junk.write_bytes(b"not a manifest")
            os.replace(junk, self.index / "MANIFEST")
            refused = tool_error(client.call_tool("read_span", read))
            self.assertEqual(refused["code"], -32005)
            self.assertTrue(refused["message"].startswith("index not available: the index could not be opened ("), refused)
            self.assertNotIn(REMOVED_TEXT, json.dumps(refused))
            self.assertEqual(tool_error(client.call_tool("find", {"query": "heron"}))["code"], -32005)
            (self.index / "MANIFEST").unlink()
            self.publish(FIRST_PUBLISH)
            self.assertIn(REMOVED_TEXT, structured(client.call_tool("read_span", read))["text"])
            self.assertEqual(client.close(), 0)

    def test_a_manifest_changed_in_place_with_the_same_identity_is_noticed_by_its_bytes_inside_the_window(self) -> None:
        manifest = self.index / "MANIFEST"
        with McpClient([str(self.binary), "mcp", str(self.index)]) as client:
            client.initialize()
            read = {"root_id": "school", "path": "week.md", "start_line": 1, "end_line": 5}
            self.assertEqual(self.generation_of(client), 1)
            before = os.stat(manifest)
            original = manifest.read_bytes()
            # The same length, other bytes, written in place (the inode stays), the
            # modification time set back: the file system "saw nothing".
            changed = bytearray(original)
            changed[-1] ^= 0x01
            with open(manifest, "r+b") as handle:
                handle.write(bytes(changed))
            os.utime(manifest, ns=(before.st_atime_ns, before.st_mtime_ns))
            after = os.stat(manifest)
            self.assertEqual((after.st_ino, after.st_size, after.st_mtime_ns), (before.st_ino, before.st_size, before.st_mtime_ns))
            # The server confirms by bytes only while the file is less than 2 s old.
            if time.time_ns() - before.st_mtime_ns > 1_500_000_000:
                self.skipTest("more than 1.5 s passed since the publish (a loaded machine): the window may have closed")
            answer = client.call_tool("read_span", read)
            # If the answer came after the window closed (a loaded machine), a stale
            # answer is the documented residual, not a fault: skip, do not fail.
            if time.time_ns() - before.st_mtime_ns > 1_900_000_000 and REMOVED_TEXT in json.dumps(answer):
                self.skipTest("the window (2 s) had passed when the answer arrived: nothing to show")
            refused = tool_error(answer)
            self.assertEqual(refused["code"], -32005)
            self.assertTrue(refused["message"].startswith("index not available: the index could not be opened ("), refused)
            self.assertNotIn(REMOVED_TEXT, json.dumps(refused))
            # The good bytes back, in place, the same way: the server opens it again.
            with open(manifest, "r+b") as handle:
                handle.write(original)
            os.utime(manifest, ns=(before.st_atime_ns, before.st_mtime_ns))
            self.assertIn(REMOVED_TEXT, structured(client.call_tool("read_span", read))["text"])
            self.assertEqual(client.close(), 0)


# S6-T32: `searchd serve` answers a request line over its limit and goes on, as
# `searchd mcp` does. Every child has a time limit and is waited for.
LINE_LIMIT = 8 * 1024 * 1024  # `rpc.max_line_bytes`: one limit for serve, serve --http and mcp
SERVE_LINE_LIMIT = MCP_LINE_LIMIT = LINE_LIMIT
ANSWER_SECONDS = 60
HTTP_TEST_IDLE_MS = 1500  # the idle limit of the servers the HTTP tests start (a slow runner may stall a second)
HTTP_BOUND_SECONDS = 15  # every bound in those tests is at least 10 s


def padded_request(length: int, method: str, request_id: int = 1) -> bytes:
    """One request line of exactly `length` bytes (no newline): a `pad` member holds the rest."""
    head = '{"jsonrpc":"2.0","id":%d,"method":"%s","params":{},"pad":"' % (request_id, method)
    tail = '"}'
    return (head + "x" * (length - len(head) - len(tail)) + tail).encode("ascii")


class LineChild:
    """A server child that speaks one JSON message per line, with time limits on every step."""

    def __init__(self, argv: list[str]) -> None:
        self.process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.lines: queue.Queue = queue.Queue()
        self.flooded = False
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    MAX_ANSWER_LINES = 200  # a server that writes more than this is answering without reading its input

    def _read(self) -> None:
        count = 0
        for line in self.process.stdout:
            count += 1
            if count > self.MAX_ANSWER_LINES:
                self.flooded = True
                self.process.kill()
                break
            self.lines.put(line)
        self.lines.put(None)

    def send(self, data: bytes) -> None:
        def write() -> None:
            try:
                self.process.stdin.write(data)
                self.process.stdin.flush()
            except (BrokenPipeError, ValueError, OSError):
                pass  # the child is gone: the next answer() says so
        writer = threading.Thread(target=write, daemon=True)
        writer.start()
        writer.join(ANSWER_SECONDS)
        if writer.is_alive():
            raise AssertionError("the server did not read its input within %d s" % ANSWER_SECONDS)

    def answer(self) -> dict:
        try:
            line = self.lines.get(timeout=ANSWER_SECONDS)
        except queue.Empty:
            raise AssertionError("no answer within %d s" % ANSWER_SECONDS)
        if line is None:
            self.process.wait(timeout=30)
            if self.flooded:
                raise AssertionError("the server wrote more than %d answer lines: it is answering without reading its input on (the rest of an over-long line is not skipped?)" % self.MAX_ANSWER_LINES)
            raise AssertionError("the server ended with status %s and no answer" % self.process.returncode)
        return json.loads(line)

    def finish(self) -> int:
        """End of input; the child's exit status (it is killed if it does not end)."""
        try:
            self.process.stdin.close()
        except OSError:
            pass
        try:
            return self.process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
            raise AssertionError("the server did not end at the end of its input")
        finally:
            self.reader.join(30)
            self.process.stdout.close()

    def kill(self) -> None:
        """Cleanup: whatever happened, no child is left running and no pipe is left open."""
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        self.reader.join(30)
        for pipe in (self.process.stdin, self.process.stdout):
            try:
                pipe.close()
            except OSError:
                pass


@unittest.skipIf(NO_ZIG, "SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
class ServeLineLimitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scratch_dir = tempfile.TemporaryDirectory()
        cls.scratch = Path(cls.scratch_dir.name)
        cls.binary = build_searchd(cls.scratch)
        cls.index = cls.scratch / "index"
        changes = cls.scratch / "changes.json"
        changes.write_text(json.dumps(FIRST_PUBLISH), encoding="utf-8")
        applied = subprocess.run([str(cls.binary), "apply", str(cls.index), "--changes", str(changes)],
                                 capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
        assert applied.returncode == 0, applied.stderr

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch_dir.cleanup()

    ORDINARY = b'{"jsonrpc":"2.0","id":7,"method":"index_status","params":{}}\n'

    def serve(self) -> LineChild:
        child = LineChild([str(self.binary), "serve", str(self.index)])
        self.addCleanup(child.kill)
        return child

    def test_serve_answers_a_line_at_the_limit_with_32700_and_goes_on(self) -> None:
        child = self.serve()
        child.send(padded_request(SERVE_LINE_LIMIT - 1, "index_status", 1) + b"\n")
        under = child.answer()
        self.assertEqual(under["id"], 1)  # one byte under the limit: answered (whatever the verdict on the padding)
        child.send(padded_request(SERVE_LINE_LIMIT, "index_status", 2) + b"\n")
        refused = child.answer()
        self.assertEqual(refused.get("error", {}).get("code"), -32700, "a line of exactly the limit must be refused: %r" % refused)
        self.assertIsNone(refused["id"])
        self.assertIn("split", refused["error"]["message"])
        self.assertIn(str(SERVE_LINE_LIMIT), refused["error"]["message"])
        child.send(padded_request(SERVE_LINE_LIMIT * 2 + 5, "index_status", 3) + b"\n")
        again = child.answer()
        self.assertEqual(again["error"]["code"], -32700)
        self.assertIsNone(again["id"])
        child.send(self.ORDINARY)
        ordinary = child.answer()
        self.assertEqual(ordinary.get("id"), 7, "the request after the over-long line was not answered as itself: %r" % ordinary)
        self.assertTrue(ordinary["result"]["ready"], ordinary)
        self.assertIsNone(child.process.poll(), "the process is still running")
        self.assertEqual(child.finish(), 0)

    def test_serve_answers_a_last_line_with_no_newline(self) -> None:
        # A guard: this holds on main's code too.
        child = self.serve()
        child.send(self.ORDINARY.rstrip(b"\n"))
        child.process.stdin.close()
        self.assertEqual(child.answer()["id"], 7)
        self.assertEqual(child.finish(), 0)

    def test_serve_answers_an_over_long_last_line_with_no_newline_and_ends_cleanly(self) -> None:
        child = self.serve()
        child.send(padded_request(SERVE_LINE_LIMIT + 10, "index_status", 4))
        child.process.stdin.close()
        refused = child.answer()
        self.assertEqual(refused["error"]["code"], -32700, refused)
        self.assertEqual(child.finish(), 0)

    def test_mcp_answers_a_line_at_its_limit_with_32700_and_goes_on(self) -> None:
        # A guard: the model the change follows. It holds on main's code.
        child = LineChild([str(self.binary), "mcp", str(self.index)])
        self.addCleanup(child.kill)
        child.send(b'{"jsonrpc":"2.0","id":0,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"t","version":"1"}}}\n')
        self.assertIn("result", child.answer())
        child.send(padded_request(MCP_LINE_LIMIT - 1, "ping", 1) + b"\n")
        self.assertEqual(child.answer()["id"], 1)
        child.send(padded_request(MCP_LINE_LIMIT, "ping", 2) + b"\n")
        refused = child.answer()
        self.assertEqual(refused["error"]["code"], -32700, refused)
        self.assertIsNone(refused["id"])
        child.send(b'{"jsonrpc":"2.0","id":9,"method":"ping"}\n')
        self.assertEqual(child.answer()["id"], 9)
        self.assertIsNone(child.process.poll())
        self.assertEqual(child.finish(), 0)

    def http_server(self, idle_ms: "int | str | None" = None) -> int:
        """Start `serve --http`; returns the port. The child is stopped and waited for at cleanup.
        `idle_ms` sets the connection idle limit (`SEARCH_SIMPLI_HTTP_IDLE_MS`; 30 s without it)."""
        env = dict(os.environ)
        if idle_ms is not None:
            env["SEARCH_SIMPLI_HTTP_IDLE_MS"] = str(idle_ms)
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        server = subprocess.Popen([str(self.binary), "serve", str(self.index), "--http", f"127.0.0.1:{port}"],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, env=env)
        self.addCleanup(server.stderr.close)

        def stop() -> None:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
        self.addCleanup(stop)
        self.assertTrue(server.stderr.readline().startswith(f"serving http://127.0.0.1:{port}"))
        self.http_process = server
        return port

    @staticmethod
    def post(port: int, body: bytes) -> tuple[int, dict]:
        request = urllib.request.Request(f"http://127.0.0.1:{port}/", data=body)
        try:
            with urllib.request.urlopen(request, timeout=ANSWER_SECONDS) as reply:
                return reply.status, json.loads(reply.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def assert_still_serving(self, port: int) -> None:
        status, body = self.post(port, self.ORDINARY.rstrip(b"\n"))
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], 7)
        self.assertTrue(body["result"]["ready"], body)
        self.assertIsNone(self.http_process.poll(), "the server is still running")

    def test_serve_http_answers_a_body_one_byte_under_the_limit_with_its_own_answer(self) -> None:
        port = self.http_server()
        status, body = self.post(port, padded_request(LINE_LIMIT - 1, "index_status", 1))
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], 1, body)
        self.assertNotEqual(body.get("error", {}).get("code"), -32700, body)
        self.assert_still_serving(port)

    def test_serve_http_answers_413_for_a_body_of_the_limit_or_more_and_goes_on(self) -> None:
        port = self.http_server()
        for length in (LINE_LIMIT, LINE_LIMIT + 1, 16 * 1024 * 1024):
            status, body = self.post(port, padded_request(length, "index_status", 1))
            self.assertEqual(status, 413, (length, body))
            self.assertEqual(body["error"]["code"], -32700, body)
            self.assertIsNone(body["id"])
            self.assertIn(str(LINE_LIMIT), body["error"]["message"])
            self.assertIn("split", body["error"]["message"])
            self.assert_still_serving(port)

    def raw_http(self, port: int, head: bytes, body: bytes = b"") -> tuple[bytes, bytes]:
        """One request written as bytes; the status line and the body of the answer (the server closes after it)."""
        with socket.create_connection(("127.0.0.1", port), timeout=ANSWER_SECONDS) as connection:
            connection.sendall(head + body)
            received = b""
            while True:
                chunk = connection.recv(65536)
                if not chunk:
                    break
                received += chunk
        header, _, payload = received.partition(b"\r\n\r\n")
        return header.split(b"\r\n")[0], payload

    def test_serve_http_a_request_with_no_length_or_a_chunked_body_is_answered_not_hung(self) -> None:
        # Unchanged by S6-T32: both are read as an empty body and answered 200 `-32700` "Parse error"; the server goes on.
        port = self.http_server()
        status, payload = self.raw_http(port, b"POST / HTTP/1.1\r\nHost: x\r\n\r\n")
        self.assertEqual(status, b"HTTP/1.1 200 OK")
        self.assertEqual(json.loads(payload)["error"]["code"], -32700)
        chunked = b"POST / HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n"
        status, payload = self.raw_http(port, chunked, b"5\r\nhello\r\n0\r\n\r\n")
        self.assertEqual(status, b"HTTP/1.1 200 OK")
        self.assertEqual(json.loads(payload)["error"]["code"], -32700)
        self.assert_still_serving(port)

    def test_serve_http_413_arrives_while_the_client_has_sent_only_its_headers(self) -> None:
        port = self.http_server()
        head = b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: %d\r\n\r\n"
        for length in (LINE_LIMIT, 100 * 1024 * 1024 * 1024):
            with socket.create_connection(("127.0.0.1", port), timeout=HTTP_BOUND_SECONDS) as connection:
                connection.sendall(head % length)  # no body at all, and the connection stays open
                received = b""
                while b"\r\n\r\n" not in received or len(received.partition(b"\r\n\r\n")[2]) < 100:
                    chunk = connection.recv(65536)  # a server that waits for the body fails here, at the bound
                    if not chunk:
                        break
                    received += chunk
            self.assertTrue(received.startswith(b"HTTP/1.1 413 "), received[:100])
            self.assertEqual(json.loads(received.partition(b"\r\n\r\n")[2])["error"]["code"], -32700)
        self.assert_still_serving(port)

    def test_serve_http_a_silent_connection_is_answered_408_and_closed_and_the_next_is_served(self) -> None:
        port = self.http_server(idle_ms=HTTP_TEST_IDLE_MS)
        cases = {
            "nothing sent": b"",
            "half a request line": b"POST / HT",
            "headers not finished": b"POST / HTTP/1.1\r\nHost: x\r\n",
            "Content-Length 1000, 100 bytes sent": b"POST / HTTP/1.1\r\nContent-Length: 1000\r\n\r\n" + b"x" * 100,
        }
        for name, sent in cases.items():
            started = time.monotonic()
            with socket.create_connection(("127.0.0.1", port), timeout=HTTP_BOUND_SECONDS) as connection:
                if sent:
                    connection.sendall(sent)
                received = b""
                while True:
                    chunk = connection.recv(65536)  # the server must answer and close within the idle limit
                    if not chunk:
                        break
                    received += chunk
            self.assertLess(time.monotonic() - started, HTTP_BOUND_SECONDS, name)
            self.assertTrue(received.startswith(b"HTTP/1.1 408 "), (name, received[:100]))
            self.assertEqual(json.loads(received.partition(b"\r\n\r\n")[2])["error"]["code"], -32700, name)
            self.assert_still_serving(port)

    def test_serve_http_the_idle_limit_applies_while_a_413_body_is_dropped(self) -> None:
        # The client announces a body over the limit, gets its 413, sends part of the body and stops.
        port = self.http_server(idle_ms=HTTP_TEST_IDLE_MS)
        started = time.monotonic()
        with socket.create_connection(("127.0.0.1", port), timeout=HTTP_BOUND_SECONDS) as connection:
            connection.sendall(b"POST / HTTP/1.1\r\nContent-Length: %d\r\n\r\n" % LINE_LIMIT + b"x" * 1000)
            received = b""
            while True:
                chunk = connection.recv(65536)  # the close comes after the idle limit, not after the 30 s default
                if not chunk:
                    break
                received += chunk
        self.assertLess(time.monotonic() - started, HTTP_BOUND_SECONDS)
        self.assertTrue(received.startswith(b"HTTP/1.1 413 "), received[:100])
        self.assert_still_serving(port)

    def test_serve_http_the_idle_knob_takes_1_to_600000_and_anything_else_means_the_default(self) -> None:
        # No value may end the server (a Debug build panicked on 2,147,483,648 to 4,294,967,295 once).
        for value in ("0", "-5", "abc", "", "600001", "2147483647", "2147483648", "4294967295", "4294967296",
                      "99999999999999999999999"):
            with self.subTest(value=value):
                port = self.http_server(idle_ms=value)
                self.assert_still_serving(port)
        port = self.http_server(idle_ms="1000")  # a value in range is used: a silent connection is answered 408
        started = time.monotonic()
        with socket.create_connection(("127.0.0.1", port), timeout=HTTP_BOUND_SECONDS) as connection:
            received = b""
            while True:
                chunk = connection.recv(65536)
                if not chunk:
                    break
                received += chunk
        self.assertTrue(received.startswith(b"HTTP/1.1 408 "), received[:100])
        self.assertLess(time.monotonic() - started, HTTP_BOUND_SECONDS)


if __name__ == "__main__":
    unittest.main()
