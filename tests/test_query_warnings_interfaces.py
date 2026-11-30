"""S6-T26: a query's warnings on every interface (CAP-22 FR-42).

`ss_query` has reported a query's warnings since contract 1.2.0. S6-T26 gives
the same `warnings` field, with the same codes, fields and order, to every other
interface that runs a query: `search_knowledge` on `searchd serve` (stdio and
`--http`) and `searchd mcp` (`structuredContent` and the text block), the
command line's `query`, `evidence` and `search` (`--json`: the field; without
it, one line per warning on stderr, stdout unchanged), and the Python reference
(`context_envelope`, `KnowledgeTools`).

Each interface's test runs a real process (the C ABI through the built
library) over the same table: each warning code under each search field it can
occur in, and a query with none. The parity test runs the table through every
interface and asserts each one's warnings equal `ss_query`'s for the same
request. The folder and its words are invented.
"""

from __future__ import annotations

import ctypes
import json
import os
import platform
import socket
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))

from src.search_platform.core import build_index, context_envelope  # noqa: E402
from src.search_platform.tool_server import KnowledgeTools  # noqa: E402

try:
    from test_title_field import searchd_binary  # noqa: E402
except ModuleNotFoundError:  # pragma: no cover - run as a package
    from tests.test_title_field import searchd_binary  # noqa: E402

SHIPPED = REPO / "bindings" / "dart" / "search_simpli" / "native" / "macos-arm64" / "libsearch_simpli.dylib"
NO_ZIG = os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1"

FILES = {
    "dinosaur-trip.md": "# Trip\n\nThe dinosaur museum had bones.\n",
    "garden/bean-diary.md": "# Beans\n\nTomatoes and beans grew tall.\n",
    "studio/kiln-log.md": "# Kiln\n\nWe walked to the kiln. Walking there walks us past the pond.\n",
}
FIELDS = ("content", "both", "filename")
TOP_K = 5

UNMATCHED = "the term was not found in the searched files"


def unmatched(term: str) -> dict:
    return {"code": "query_term_unmatched", "message": UNMATCHED, "term": term}


def expanded(term: str, expansions: list[str]) -> dict:
    return {"code": "query_term_expanded", "message": "also searched: " + ", ".join(expansions),
            "term": term, "expansions": expansions}


def grouped(term: str, members: list[str]) -> dict:
    return {"code": "query_term_grouped", "message": "also searched as: " + ", ".join(members),
            "term": term, "members": members}


EMPTY = {"code": "query_empty_after_analysis", "message": "the query has no searchable terms after analysis"}
VECTOR_LEXICAL = {"code": "vector_ignored", "message": "the query vector was ignored: retrieval_mode is lexical"}
VECTOR_NONE = {"code": "vector_ignored", "message": "the query vector was ignored: this snapshot stores no vectors"}
DEPTH_CUT = {"code": "candidate_depth_cut", "message": "candidate_k 2 kept 2 of 3 vector candidates"}

# The lexical table: every interface runs these (the command line and the
# Python reference take no query vector and run no hybrid query).
# {case: (query, {field: warnings})}; the file-name channel is never expanded
# or grouped, so those words are unmatched there.
LEXICAL = {
    "unmatched": ("museum qqzzxx", {
        "content": [unmatched("qqzzxx")],
        "both": [unmatched("qqzzxx")],
        "filename": [unmatched("museum"), unmatched("qqzzxx")],
    }),
    "expanded": ("dinosuar bones", {
        "content": [unmatched("dinosuar"), expanded("dinosuar", ["dinosaur"])],
        "both": [unmatched("dinosuar"), expanded("dinosuar", ["dinosaur"])],
        "filename": [unmatched("dinosuar"), unmatched("bones")],
    }),
    "grouped": ("tomato", {
        "content": [unmatched("tomato"), grouped("tomato", ["tomatoes"])],
        "both": [unmatched("tomato"), grouped("tomato", ["tomatoes"])],
        "filename": [unmatched("tomato")],
    }),
    # A held word's group: no unmatched warning before it.
    "grouped held": ("walks", {
        "content": [grouped("walks", ["walked", "walking"])],
        "both": [grouped("walks", ["walked", "walking"])],
        "filename": [unmatched("walks")],
    }),
    "empty": ("!!! ...", {field: [EMPTY] for field in FIELDS}),
    "none": ("trip dinosaur", {field: [] for field in FIELDS}),
}

# The vector table: the interfaces that take a query vector (`ss_query`,
# `search_knowledge` on serve and HTTP; MCP refuses a caller's vector, CAP-13).
# {case: (index, request, warnings)}.
VECTOR = {
    "vector, lexical " + field: ("folder", {"query": "trip", "retrieval_mode": "lexical", "search_field": field,
                                            "query_vector": [1.0, 0.0]}, [VECTOR_LEXICAL])
    for field in FIELDS
}
VECTOR["vector, no vectors"] = ("folder", {"query": "trip", "retrieval_mode": "hybrid",
                                           "query_vector": [1.0, 0.0]}, [VECTOR_NONE])
# `searchd init-demo`'s snapshot holds vectors: its vector channel offers 3
# candidates under the prefix against candidate_k 2 (zig/tests/abi_test.c).
VECTOR["depth cut"] = ("demo", {"query": "hybrid ranking", "retrieval_mode": "hybrid", "top_k": 1,
                                "candidate_k": 2, "path_prefix": "guides/", "query_vector": [1.0, 0.0]}, [DEPTH_CUT])


def lexical_requests():
    """(case, field, request, expected) for the lexical table."""
    for case, (query, by_field) in LEXICAL.items():
        for field in FIELDS:
            yield case, field, {"query": query, "top_k": TOP_K, "retrieval_mode": "lexical", "search_field": field}, by_field[field]


def all_requests(vectors: bool = True):
    """(name, index key, request, expected): the lexical table, and the vector
    table when `vectors`."""
    for case, field, request, want in lexical_requests():
        yield f"{case} {field}", "folder", request, want
    if vectors:
        for name, (index, request, want) in VECTOR.items():
            yield name, index, {"top_k": TOP_K, **request}, want


def warning_lines(warnings: list[dict]) -> str:
    """The stderr lines of the command line without --json (ruling 3)."""
    out = []
    for w in warnings:
        term = f"'{w['term']}': " if "term" in w else ""
        out.append(f"warning: {w['code']}: {term}{w['message']}\n")
    return "".join(out)


def library_path() -> str | None:
    override = os.environ.get("SEARCH_SIMPLI_LIBRARY_PATH")
    if override:
        return override
    if platform.system() == "Darwin" and platform.machine() == "arm64" and SHIPPED.exists():
        return str(SHIPPED)
    return None


class Abi:
    """`ss_query` through the built library."""

    def __init__(self, library: str):
        lib = ctypes.CDLL(library)
        lib.ss_open.argtypes = [ctypes.c_char_p]
        lib.ss_open.restype = ctypes.c_void_p
        lib.ss_query.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t,
                                 ctypes.c_size_t, ctypes.c_char_p]
        lib.ss_query.restype = ctypes.c_void_p
        lib.ss_free.argtypes = [ctypes.c_void_p]
        lib.ss_close.argtypes = [ctypes.c_void_p]
        lib.ss_last_error.restype = ctypes.c_char_p
        self.lib = lib
        self.handles: dict[str, int] = {}

    def open(self, key: str, path: Path) -> None:
        handle = self.lib.ss_open(str(path).encode())
        if not handle:
            raise AssertionError(self.lib.ss_last_error())
        self.handles[key] = handle

    def close(self) -> None:
        for handle in self.handles.values():
            self.lib.ss_close(handle)

    def query(self, key: str, request: dict) -> dict:
        options = {k: v for k, v in request.items() if k not in {"query", "top_k", "query_vector"}}
        vector = request.get("query_vector", [])
        array = (ctypes.c_float * len(vector))(*vector) if vector else None
        raw = self.lib.ss_query(self.handles[key], request["query"].encode(), array, len(vector),
                                request.get("top_k", TOP_K), json.dumps(options).encode())
        if not raw:
            raise AssertionError(self.lib.ss_last_error())
        try:
            return json.loads(ctypes.string_at(raw).decode("utf-8"))
        finally:
            self.lib.ss_free(raw)


@unittest.skipIf(NO_ZIG, "SEARCH_SIMPLI_NO_ZIG=1: no searchd")
class QueryWarningsInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        scratch = Path(cls.scratch.name)
        cls.binary = searchd_binary(scratch)
        cls.folder = scratch / "folder"
        for rel, text in FILES.items():
            target = cls.folder / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        cls.indexes = {"folder": scratch / "idx", "demo": scratch / "demo"}
        for argv in (["index", str(cls.folder), "--out", str(cls.indexes["folder"]), "--filename-index"],
                     ["init-demo", str(cls.indexes["demo"])]):
            done = subprocess.run([str(cls.binary), *argv], capture_output=True, text=True, timeout=300)
            if done.returncode != 0:
                raise AssertionError(f"{argv[0]} failed:\n{done.stdout}\n{done.stderr}")
        cls.py_index = build_index(cls.folder, filename_index=True)

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    # --- each interface's answers ------------------------------------------------

    def searchd(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(self.binary), *args], capture_output=True, text=True, timeout=300)

    def rpc_lines(self, key: str, requests: list[dict]) -> list[dict]:
        """`search_knowledge` on `searchd serve` (stdio), one result per request."""
        lines = [json.dumps({"jsonrpc": "2.0", "id": i, "method": "search_knowledge", "params": r})
                 for i, r in enumerate(requests)]
        done = subprocess.run([str(self.binary), "serve", str(self.indexes[key])], input="\n".join(lines) + "\n",
                              capture_output=True, text=True, timeout=300)
        self.assertEqual(done.returncode, 0, done.stderr)
        replies = [json.loads(line) for line in done.stdout.splitlines()]
        self.assertEqual([r["id"] for r in replies], list(range(len(requests))))
        return [r["result"] for r in replies]

    def http_results(self, key: str, requests: list[dict]) -> list[dict]:
        """`search_knowledge` on `searchd serve --http`, one connection per request."""
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        server = subprocess.Popen([str(self.binary), "serve", str(self.indexes[key]), "--http", f"127.0.0.1:{port}"],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        try:
            # The server names its address on stderr once it listens.
            self.assertTrue(server.stderr.readline().startswith(f"serving http://127.0.0.1:{port}"))
            out = []
            for i, request in enumerate(requests):
                body = json.dumps({"jsonrpc": "2.0", "id": i, "method": "search_knowledge", "params": request}).encode()
                with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/", data=body), timeout=60) as reply:
                    out.append(json.loads(reply.read())["result"])
            return out
        finally:
            server.kill()
            server.wait()
            server.stderr.close()

    def mcp_results(self, key: str, requests: list[dict]) -> list[dict]:
        """`search_knowledge` on `searchd mcp`: `structuredContent`, which must equal the text block."""
        messages = [
            {"jsonrpc": "2.0", "id": "init", "method": "initialize",
             "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "s6-t26", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
        ]
        messages += [{"jsonrpc": "2.0", "id": i, "method": "tools/call",
                      "params": {"name": "search_knowledge", "arguments": r}} for i, r in enumerate(requests)]
        done = subprocess.run([str(self.binary), "mcp", str(self.indexes[key])],
                              input="\n".join(json.dumps(m) for m in messages) + "\n",
                              capture_output=True, text=True, timeout=300)
        self.assertEqual(done.returncode, 0, done.stderr)
        replies = {r.get("id"): r for r in (json.loads(line) for line in done.stdout.splitlines())}
        out = []
        for i in range(len(requests)):
            result = replies[i]["result"]
            self.assertFalse(result.get("isError"), result)
            self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])
            out.append(result["structuredContent"])
        return out

    CLI_JSON = (("query", "--json"), ("evidence", "--json"), ("search", "--json"))
    CLI_TEXT = (("query",), ("evidence",), ("search",), ("search", "--evidence"))

    def cli_args(self, form: tuple, request: dict) -> list[str]:
        where = self.folder if form[0] == "search" else self.indexes["folder"]
        return [form[0], str(where), request["query"], *form[1:], "--search-field", request["search_field"],
                "--top-k", str(request["top_k"])]

    def cli_json(self, form: tuple, request: dict) -> dict:
        done = self.searchd(*self.cli_args(form, request))
        self.assertEqual((done.returncode, done.stderr), (0, ""), form)
        return json.loads(done.stdout)

    def cli_text(self, form: tuple, request: dict) -> subprocess.CompletedProcess:
        done = self.searchd(*self.cli_args(form, request))
        self.assertEqual(done.returncode, 0, (form, done.stderr))
        return done

    def python_results(self, request: dict) -> list[dict]:
        envelope = context_envelope(self.py_index, request["query"], top_k=request["top_k"],
                                    retrieval_mode=request["retrieval_mode"], search_field=request["search_field"])
        reply = KnowledgeTools(self.py_index).handle({"jsonrpc": "2.0", "id": 1, "method": "search_knowledge", "params": request})
        return [envelope, reply["result"]]

    def table(self, rows, run_one, label: str) -> None:
        for name, key, request, want in rows:
            with self.subTest(interface=label, case=name):
                self.assertEqual(run_one(key, request), want)

    def batched(self, rows, run_batch, label: str) -> None:
        """Run `rows` as one batch per index through `run_batch(key, requests)`."""
        for key in ("folder", "demo"):
            selected = [row for row in rows if row[1] == key]
            if not selected:
                continue
            results = run_batch(key, [row[2] for row in selected])
            for (name, _, _, want), result in zip(selected, results):
                with self.subTest(interface=label, case=name):
                    self.assertEqual(list(result)[-1], "warnings", "warnings is the last field")
                    self.assertEqual(result["warnings"], want)

    # --- one test per interface ----------------------------------------------------

    def test_c_abi_ss_query(self):
        library = library_path()
        if library is None:
            self.skipTest("needs the built library (SEARCH_SIMPLI_LIBRARY_PATH, or the shipped macOS arm64 one)")
        abi = Abi(library)
        try:
            for key, path in self.indexes.items():
                abi.open(key, path)
            self.table(all_requests(), lambda key, r: abi.query(key, r)["warnings"], "ss_query")
        finally:
            abi.close()

    def test_serve_stdio(self):
        self.batched(list(all_requests()), self.rpc_lines, "serve")

    def test_serve_http(self):
        self.batched(list(all_requests()), self.http_results, "serve --http")

    def test_mcp(self):
        self.batched(list(all_requests(vectors=False)), self.mcp_results, "mcp")

    def test_command_line_json(self):
        for form in self.CLI_JSON:
            for case, field, request, want in lexical_requests():
                with self.subTest(form=form, case=case, field=field):
                    value = self.cli_json(form, request)
                    self.assertEqual(list(value)[-1], "warnings")
                    self.assertEqual(value["warnings"], want)

    def test_command_line_text_puts_each_warning_on_a_stderr_line(self):
        for form in self.CLI_TEXT:
            for case, field, request, want in lexical_requests():
                with self.subTest(form=form, case=case, field=field):
                    done = self.cli_text(form, request)
                    self.assertEqual(done.stderr, warning_lines(want))
                    self.assertNotIn("warning", done.stdout)
                    if form[0] != "search":
                        self.assertNotIn("warnings", done.stdout)

    def test_python_reference(self):
        for case, field, request, want in lexical_requests():
            with self.subTest(case=case, field=field):
                for value in self.python_results(request):
                    self.assertEqual(list(value)[-1], "warnings")
                    self.assertEqual(value["warnings"], want)

    def test_a_term_s_hidden_character_is_cleaned_on_stderr(self):
        # As S6-T25 cleans a path: the term in single quotes, a character that
        # hides or reorders text (here a zero-width joiner, which the analyzer
        # keeps inside the word) as `?`. The JSON keeps the term as analysed.
        request = {"query": "qq\u200dzz", "top_k": TOP_K, "retrieval_mode": "lexical", "search_field": "filename"}
        self.assertEqual(self.cli_json(("query", "--json"), request)["warnings"], [unmatched("qq\u200dzz")])
        for form in self.CLI_TEXT:
            with self.subTest(form=form):
                self.assertEqual(self.cli_text(form, request).stderr, f"warning: query_term_unmatched: 'qq?zz': {UNMATCHED}\n")

    # --- rework 1, ruling 2: stderr that cannot be written ------------------------

    def run_unwritable_stderr(self, args: list[str], how: str) -> subprocess.CompletedProcess:
        """Run searchd with stderr closed (`2>&-`) or a pipe whose reader has
        gone (EPIPE: searchd ignores SIGPIPE); stdout is captured as bytes."""
        if how == "closed":
            argv = ["/bin/sh", "-c", 'exec "$0" "$@" 2>&-', str(self.binary), *args]
            return subprocess.run(argv, stdout=subprocess.PIPE, timeout=300)
        read_end, write_end = os.pipe()
        os.close(read_end)
        try:
            return subprocess.run([str(self.binary), *args], stdout=subprocess.PIPE, stderr=write_end, timeout=300)
        finally:
            os.close(write_end)

    def test_a_warning_line_that_cannot_be_written_never_changes_the_exit_code(self):
        # A query with warnings, and one whose warning line (a 5,000-letter
        # term) is longer than stderr's buffer, so the write fails before the
        # flush. Exit 0, as on `main`, and stdout byte for byte as with stderr open.
        long_term = "q" * 5000
        for query in ("tomato qqzzxx", long_term + " tomato"):
            for form in self.CLI_TEXT:
                request = {"query": query, "top_k": TOP_K, "search_field": "content"}
                args = self.cli_args(form, request)
                opened = subprocess.run([str(self.binary), *args], capture_output=True, timeout=300)
                self.assertEqual(opened.returncode, 0, form)
                self.assertTrue(opened.stderr.startswith(b"warning: query_term_unmatched: "), form)
                for how in ("closed", "pipe with no reader"):
                    with self.subTest(form=form, query=query[:20], stderr=how):
                        done = self.run_unwritable_stderr(args, how)
                        self.assertEqual(done.returncode, 0)
                        self.assertEqual(done.stdout, opened.stdout)

    def test_search_s_files_not_searched_line_that_cannot_be_written_still_exits_1(self):
        # Unchanged from `main` (ruling 2): only the warning lines are ignored.
        folder = Path(self.scratch.name) / "with-binary"
        folder.mkdir(exist_ok=True)
        (folder / "garden.md").write_text("Tomatoes grew.\n", encoding="utf-8")
        (folder / "blob.bin").write_bytes(b"\x00\x01binary")
        for query in ("tomato", "tomatoes"):
            args = ["search", str(folder), query]
            opened = subprocess.run([str(self.binary), *args], capture_output=True, timeout=300)
            self.assertEqual(opened.returncode, 0)
            self.assertIn(b"files not searched", opened.stderr)
            for how in ("closed", "pipe with no reader"):
                with self.subTest(query=query, stderr=how):
                    done = self.run_unwritable_stderr(args, how)
                    self.assertEqual(done.returncode, 1)
                    self.assertEqual(done.stdout, opened.stdout)

    # --- the parity test -------------------------------------------------------------

    def test_every_interface_gives_ss_query_s_warnings(self):
        library = library_path()
        if library is None:
            self.skipTest("needs the built library (SEARCH_SIMPLI_LIBRARY_PATH, or the shipped macOS arm64 one)")
        abi = Abi(library)
        try:
            for key, path in self.indexes.items():
                abi.open(key, path)
            rows = list(all_requests())
            reference = {name: abi.query(key, request)["warnings"] for name, key, request, _ in rows}
            got: dict[str, dict[str, list]] = {}
            for label, run_batch, vectors in (("serve", self.rpc_lines, True), ("serve --http", self.http_results, True),
                                              ("mcp", self.mcp_results, False)):
                for key in ("folder", "demo"):
                    selected = [row for row in all_requests(vectors) if row[1] == key]
                    if not selected:
                        continue
                    for (name, _, _, _), result in zip(selected, run_batch(key, [row[2] for row in selected])):
                        got.setdefault(label, {})[name] = result["warnings"]
            lexical = {f"{case} {field}": request for case, field, request, _ in lexical_requests()}
            for form in self.CLI_JSON:
                got[" ".join(form)] = {name: self.cli_json(form, r)["warnings"] for name, r in lexical.items()}
            for form in self.CLI_TEXT:
                got[" ".join(form) + " (stderr)"] = {name: self.cli_text(form, r).stderr for name, r in lexical.items()}
            for name, request in lexical.items():
                envelope, tool = self.python_results(request)
                got.setdefault("python context_envelope", {})[name] = envelope["warnings"]
                got.setdefault("python KnowledgeTools", {})[name] = tool["warnings"]
            compared = 0
            for label, answers in got.items():
                for name, value in answers.items():
                    with self.subTest(interface=label, case=name):
                        want = warning_lines(reference[name]) if label.endswith("(stderr)") else reference[name]
                        self.assertEqual(value, want)
                        compared += 1
            # serve and HTTP x 23 requests; MCP, 7 command-line forms and 2
            # Python doors x the 18 lexical ones.
            self.assertEqual(compared, 2 * len(rows) + 10 * len(lexical))
            self.assertEqual((len(rows), len(lexical)), (23, 18))
        finally:
            abi.close()


if __name__ == "__main__":
    unittest.main()
