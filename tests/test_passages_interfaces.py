"""S6-T27: `per_file` and `collapse` on every interface (CAP-26, contract 2.13.0).

Ruling 6: the C ABI (`ss_query`), `search_knowledge` on `searchd serve` (stdio
and `--http`) and `searchd mcp`, the command line (`query`, `evidence`,
`search`: `--per-file`, `--collapse`) and the Python reference
(`context_envelope`, `KnowledgeTools`) give the same answers. One table of
requests runs through every interface; each interface's results are compared,
passage by passage, with `ss_query`'s for the same request (path, lines,
`same_file_rank`, `also_in`, `also_in_more`), and a few rows are pinned by hand.

Ruling 4: `also_in` lists only chunks in the request's scope. A second index
(two roots, a file only a label opens) runs the scope table through every
interface that has a scope or a principal: `ss_query`, `serve` (a request's
roots and prefix; the server's `--labels`), `mcp` (`--roots`, `--labels`) and
the reference (its access rules and `principal_labels`). The command line has
no scope (it runs as the index's owner).

Refusals: `per_file` outside 1..5 and `collapse` other than none or exact,
with the same words everywhere. The folders and their words are invented.

Rework 1 (rulings R1, R4, R6 to R8): under `filename` `collapse` has no effect; a
result found by its name or title alone takes no part (two files with different
names and the same text stay two results); an extra passage equal to one listed
leaves (FR-45); a file's equal-scored extras come in reading order; the two
command lines read `--per-file` alike; over HTTP the label scope, the defaults and
the refusals; `also_in_more` under a scope; the huge-number refusals.
"""

from __future__ import annotations

import base64
import ctypes
import json
import os
import platform
import socket
import subprocess
import sys
import tempfile
import unittest
import urllib.error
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

FLAPJACK = (
    "# Flapjack\n\n## Oats\n\nMelt the butter with the golden syrup, then stir in the oats.\n\n"
    "## Baking\n\nBake the oats in a flapjack tray for twenty minutes until golden.\n\n"
    "## Storing\n\nKeep the flapjack in a tin; oats go soft in the fridge.\n"
)
FILES = {
    "recipes/flapjack.md": FLAPJACK,
    "archive/flapjack-copy.md": FLAPJACK,
    "private/flapjack-staff.md": FLAPJACK,
    # One section again, with other spacing: a copy under the whitespace rule.
    "notes/club-handout.md": "# Club handout\n\n## Oats\n\nMelt the  butter with the golden syrup,\tthen stir in the oats.\n",
    "notes/porridge.md": "# Porridge\n\nOats and milk, stirred slowly over a low heat.\n",
    "notes/muesli.md": "# Muesli\n\nOats, raisins and seeds; no baking.\n",
    # Rework, ruling R1: two files found by their names alone, with the same text.
    "walks/kestrel-walk.md": "# Morning\n\nWe left at dawn and came back by the river.\n",
    "walks/kestrel-route.md": "# Morning\n\nWe left at dawn and came back by the river.\n",
    "walks/hawk.md": "# Hawk\n\nA kestrel hovered over the field by the river.\n",
    # Rework, ruling R4 (FR-45): one file that holds the same section twice.
    "notes/twice.md": ("## Gasket\n\nThe quibble gasket seals the lid.\n\n## Gasket\n\n"
                       "The quibble gasket seals the lid.\n\n## Spare\n\nA spare quibble gasket for the lid.\n"),
}
FIELDS = ("content", "both", "filename")
SETTINGS = ((1, "none"), (3, "none"), (5, "none"), (1, "exact"), (3, "exact"))
QUERIES = ("oats flapjack", "oats", "golden syrup", "kestrel", "quibble gasket")
TOP_K = 6

# The scope folder: two roots, the staff copy only a label opens.
ROOTS = [{"root_id": "home", "label": "Home", "kind": "host"}, {"root_id": "school", "label": "School", "kind": "host"}]
SCOPED = [
    ("home", "recipes/flapjack.md", FLAPJACK, None),
    ("home", "archive/flapjack-copy.md", FLAPJACK, None),
    ("home", "private/flapjack-staff.md", FLAPJACK, ["tenant:acme"]),
    ("school", "flapjack.md", FLAPJACK, None),
    ("home", "notes/porridge.md", FILES["notes/porridge.md"], None),
]
LABEL = "tenant:acme"
PER_FILE_MESSAGE = "per_file must be 1..5"
COLLAPSE_MESSAGE = "collapse must be none or exact"
# Rework, ruling R8: the huge numbers and the whole numbers written as floats too.
BAD_PER_FILE = (0, 6, -1, 2.5, "2", True, 1.0, 3.0, 10**30, 2**64, 1e30)
# Rework, ruling R7: the forms the verifier gave both command lines.
CLI_PER_FILE_FORMS = ("0", "6", "-1", "1.5", "abc", "", "99999999999999999999", "+3", " 3", "03", "3")
CLI_ACCEPTED = ("03", "3")
BAD_COLLAPSE = ("near", "Exact", "", 1, ["exact"])


def table():
    """(name, request) for the folder: every field, setting and query."""
    for query in QUERIES:
        for field in FIELDS:
            for per_file, collapse in SETTINGS:
                request = {"query": query, "top_k": TOP_K, "retrieval_mode": "lexical", "search_field": field}
                if (per_file, collapse) != (1, "none"):
                    request |= {"per_file": per_file, "collapse": collapse}
                yield f"{query} {field} {per_file} {collapse}", request
    # A path prefix narrows the candidates and the copies alike.
    for field in FIELDS:
        yield f"prefix {field}", {"query": "oats flapjack", "top_k": TOP_K, "retrieval_mode": "lexical",
                                  "search_field": field, "per_file": 3, "collapse": "exact", "path_prefix": "recipes/"}


def scope_table():
    """(name, request) for the scope index: roots and prefixes, `content` and `both`
    (under `filename` `collapse` has no effect: rework, ruling R1)."""
    for field in ("content", "both"):
        base = {"query": "flapjack", "top_k": 1, "retrieval_mode": "lexical", "search_field": field, "collapse": "exact"}
        yield f"{field} all", base
        yield f"{field} home", base | {"roots": ["home"]}
        yield f"{field} school", base | {"roots": ["school"]}
        yield f"{field} prefix", base | {"path_prefix": "home/recipes/"}


def passages(value: dict) -> list:
    """A response's results as (path, start, end, same_file_rank, also_in, also_in_more):
    `results` with a citation, or the command line's `evidence` list."""
    rows = []
    if "results" in value:
        items = [(r.get("citation", r), r) for r in value["results"]]
    else:
        items = [(r, r) for r in value["evidence"]]
    for where, r in items:
        also = None
        if "also_in" in r:
            also = [(a["root_id"], a["path"], a["start_line"], a["end_line"]) for a in r["also_in"]]
        rows.append((where["path"], where["start_line"], where["end_line"], r.get("same_file_rank"), also,
                     r.get("also_in_more")))
    return rows


def canonical(value: dict) -> list:
    """The passages with tie order set aside: each kept passage with its copies
    as one sorted group, the groups sorted."""
    groups = []
    for path, start, end, rank, also, more in passages(value):
        members = sorted([(path, start, end), *((a[1], a[2], a[3]) for a in also or [])])
        groups.append((members, rank, also is not None, more))
    return sorted(groups)


def family(value: dict) -> list:
    """The first result's path and its `also_in` paths, sorted."""
    first = passages(value)[0]
    return sorted([first[0], *(a[1] for a in first[4])])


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

    def query(self, key: str, request: dict) -> dict | str:
        """The report, or `ss_last_error()` when refused."""
        options = {k: v for k, v in request.items() if k not in {"query", "top_k"}}
        raw = self.lib.ss_query(self.handles[key], request["query"].encode(), None, 0,
                                request.get("top_k", TOP_K), json.dumps(options).encode())
        if not raw:
            return self.lib.ss_last_error().decode()
        try:
            return json.loads(ctypes.string_at(raw).decode("utf-8"))
        finally:
            self.lib.ss_free(raw)


@unittest.skipIf(NO_ZIG, "SEARCH_SIMPLI_NO_ZIG=1: no searchd")
class PassagesInterfaceTests(unittest.TestCase):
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
        cls.index = scratch / "idx"
        cls.run_ok(["index", str(cls.folder), "--out", str(cls.index), "--filename-index"])
        changes = {"roots": ROOTS, "changes": [
            {"op": "add", "root_id": root, "path": path, "content_base64": base64.b64encode(text.encode()).decode(),
             **({"required_labels": labels} if labels else {})} for root, path, text, labels in SCOPED]}
        (scratch / "changes.json").write_text(json.dumps(changes), encoding="utf-8")
        cls.scoped = scratch / "scoped"
        cls.run_ok(["apply", str(cls.scoped), "--changes", str(scratch / "changes.json"), "--filename-index"])
        cls.py_index = build_index(cls.folder, filename_index=True)
        cls.py_labelled = build_index(cls.folder, filename_index=True, access_rules=[
            {"path_prefix": "private/", "required_labels": [LABEL]}])
        library = library_path()
        cls.abi = None
        if library is not None:
            cls.abi = Abi(library)
            cls.abi.open("folder", cls.index)
            cls.abi.open("scoped", cls.scoped)

    @classmethod
    def tearDownClass(cls):
        if cls.abi is not None:
            cls.abi.close()
        cls.scratch.cleanup()

    @classmethod
    def run_ok(cls, argv: list[str]) -> None:
        done = subprocess.run([str(cls.binary), *argv], capture_output=True, text=True, timeout=300)
        if done.returncode != 0:
            raise AssertionError(f"{argv[0]} failed:\n{done.stdout}\n{done.stderr}")

    def need_abi(self) -> Abi:
        if self.abi is None:
            self.skipTest("needs the built library (SEARCH_SIMPLI_LIBRARY_PATH, or the shipped macOS arm64 one)")
        return self.abi

    # --- each interface ------------------------------------------------------------

    def rpc(self, index: Path, requests: list[dict], *flags: str) -> list[dict]:
        """`search_knowledge` on `searchd serve` (stdio): each reply's result or error."""
        lines = [json.dumps({"jsonrpc": "2.0", "id": i, "method": "search_knowledge", "params": r})
                 for i, r in enumerate(requests)]
        done = subprocess.run([str(self.binary), "serve", str(index), *flags], input="\n".join(lines) + "\n",
                              capture_output=True, text=True, timeout=300)
        self.assertEqual(done.returncode, 0, done.stderr)
        replies = [json.loads(line) for line in done.stdout.splitlines()]
        self.assertEqual([r["id"] for r in replies], list(range(len(requests))))
        return [r.get("result", r.get("error")) for r in replies]

    def http(self, index: Path, requests: list[dict], *flags: str) -> list[dict]:
        """`search_knowledge` on `searchd serve --http`, one connection per request."""
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        server = subprocess.Popen([str(self.binary), "serve", str(index), *flags, "--http", f"127.0.0.1:{port}"],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        try:
            self.assertTrue(server.stderr.readline().startswith(f"serving http://127.0.0.1:{port}"))
            out = []
            for i, request in enumerate(requests):
                body = json.dumps({"jsonrpc": "2.0", "id": i, "method": "search_knowledge", "params": request}).encode()
                with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/", data=body), timeout=60) as reply:
                    value = json.loads(reply.read())
                    out.append(value.get("result", value.get("error")))
            return out
        finally:
            server.kill()
            server.wait()
            server.stderr.close()

    def mcp(self, index: Path, requests: list[dict], *flags: str) -> list[dict]:
        """`search_knowledge` on `searchd mcp`: `structuredContent` (equal to the text
        block), or the error text when the call is refused."""
        messages = [
            {"jsonrpc": "2.0", "id": "init", "method": "initialize",
             "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "s6-t27", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
        ]
        messages += [{"jsonrpc": "2.0", "id": i, "method": "tools/call",
                      "params": {"name": "search_knowledge", "arguments": r}} for i, r in enumerate(requests)]
        done = subprocess.run([str(self.binary), "mcp", str(index), *flags],
                              input="\n".join(json.dumps(m) for m in messages) + "\n",
                              capture_output=True, text=True, timeout=300)
        self.assertEqual(done.returncode, 0, done.stderr)
        replies = {r.get("id"): r for r in (json.loads(line) for line in done.stdout.splitlines())}
        out = []
        for i in range(len(requests)):
            reply = replies[i]
            if "error" in reply:
                out.append(reply["error"])
                continue
            result = reply["result"]
            if result.get("isError"):
                out.append({"isError": result["content"][0]["text"]})
                continue
            self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])
            out.append(result["structuredContent"])
        return out

    CLI_JSON = (("query", "--json"), ("evidence", "--json"), ("search", "--json"), ("evidence",))

    def cli_args(self, form: tuple, request: dict) -> list[str]:
        where = self.folder if form[0] == "search" else self.index
        args = [form[0], str(where), request["query"], *form[1:], "--search-field", request["search_field"],
                "--top-k", str(request["top_k"])]
        if "per_file" in request:
            args += ["--per-file", str(request["per_file"])]
        if "collapse" in request:
            args += ["--collapse", str(request["collapse"])]
        return args

    def cli(self, form: tuple, request: dict) -> subprocess.CompletedProcess:
        return subprocess.run([str(self.binary), *self.cli_args(form, request)], capture_output=True, text=True, timeout=300)

    def reference(self, index: dict, request: dict) -> list[dict]:
        keys = ("top_k", "retrieval_mode", "search_field", "per_file", "collapse", "path_prefix", "principal_labels")
        envelope = context_envelope(index, request["query"], **{k: request[k] for k in keys if k in request})
        reply = KnowledgeTools(index).handle({"jsonrpc": "2.0", "id": 1, "method": "search_knowledge", "params": request})
        return [envelope, reply.get("result", reply.get("error"))]

    def expected(self) -> dict:
        """`ss_query`'s passages per row of the folder table."""
        abi = self.need_abi()
        return {name: passages(abi.query("folder", request)) for name, request in table()}

    # --- ruling 6: one table, every interface ------------------------------------

    def test_c_abi_pinned_rows(self):
        abi = self.need_abi()
        both = {"query": "oats flapjack", "top_k": TOP_K, "retrieval_mode": "lexical", "search_field": "both"}
        plain = passages(abi.query("folder", both))
        self.assertEqual([r[0] for r in plain], ["recipes/flapjack.md", "archive/flapjack-copy.md",
                                                  "private/flapjack-staff.md", "notes/club-handout.md",
                                                  "notes/muesli.md", "notes/porridge.md"])
        self.assertTrue(all(r[3] is None and r[4] is None for r in plain))
        # per_file 3: the first file's two next chunks follow it, then the next file.
        three = passages(abi.query("folder", both | {"per_file": 3}))
        self.assertEqual([(r[0], r[3]) for r in three[:4]], [("recipes/flapjack.md", 1), ("recipes/flapjack.md", 2),
                                                            ("recipes/flapjack.md", 3), ("archive/flapjack-copy.md", 1)])
        # collapse: the copies leave; the kept passage names them, root id then path.
        exact = passages(abi.query("folder", both | {"collapse": "exact"}))
        self.assertEqual(exact[0][:4], ("recipes/flapjack.md", 1, 2, None))
        self.assertEqual(exact[0][4], [("r-legacy", "archive/flapjack-copy.md", 1, 2),
                                       ("r-legacy", "private/flapjack-staff.md", 1, 2)])
        self.assertEqual(exact[1][0], "notes/club-handout.md")
        self.assertEqual([a[1] for a in exact[1][4]], ["archive/flapjack-copy.md", "private/flapjack-staff.md",
                                                       "recipes/flapjack.md"])
        self.assertNotIn("archive/flapjack-copy.md", [r[0] for r in exact])

    def test_serve_stdio(self):
        expected = self.expected()
        rows = list(table())
        for (name, _), result in zip(rows, self.rpc(self.index, [r for _, r in rows])):
            with self.subTest(case=name):
                self.assertEqual(passages(result), expected[name])

    def test_serve_http(self):
        expected = self.expected()
        rows = list(table())
        for (name, _), result in zip(rows, self.http(self.index, [r for _, r in rows])):
            with self.subTest(case=name):
                self.assertEqual(passages(result), expected[name])

    def test_mcp(self):
        expected = self.expected()
        rows = list(table())
        for (name, _), result in zip(rows, self.mcp(self.index, [r for _, r in rows])):
            with self.subTest(case=name):
                self.assertEqual(passages(result), expected[name])

    def test_command_line(self):
        expected = self.expected()
        for form in self.CLI_JSON:
            for name, request in table():
                if "path_prefix" in request:
                    continue  # the command line has no path prefix
                if form == ("evidence",) and request["search_field"] != "content":
                    continue  # without --json, evidence prints the content envelope only
                with self.subTest(form=form, case=name):
                    done = self.cli(form, request)
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertEqual(passages(json.loads(done.stdout)), expected[name])

    def test_command_line_text_names_the_copies_and_the_rank(self):
        expected = self.expected()
        for name, request in table():
            if "path_prefix" in request or "collapse" not in request:
                continue
            with self.subTest(case=name):
                done = self.cli(("query",), request)
                self.assertEqual(done.returncode, 0, done.stderr)
                lines = []
                for path, _, _, rank, also, more in expected[name]:
                    if rank is not None:
                        lines.append(f"     same file: {rank}")
                    if also:
                        text = "     also in: " + ", ".join(f"{a[1]}:{a[2]}-{a[3]}" for a in also)
                        lines.append(text + (f" (and {more} more)" if more else ""))
                got = [line for line in done.stdout.splitlines() if line.startswith(("     same file: ", "     also in: "))]
                self.assertEqual(got, lines)

    def test_python_reference(self):
        # Under `content` the reference orders a tie by chunk id and the engine
        # by chunk position, as on `main` (the reference comparison counts these
        # among its known differences): with every match returned (no cut), the
        # kept passages and their copies, as sets, are the engine's; under
        # `both` and `filename` the lists are equal.
        abi = self.need_abi()
        expected = self.expected()
        for name, request in table():
            with self.subTest(case=name):
                if request["search_field"] != "content":
                    for value in self.reference(self.py_index, request):
                        self.assertEqual(passages(value), expected[name])
                    continue
                whole = request | {"top_k": 30}
                want = canonical(abi.query("folder", whole))
                for value in self.reference(self.py_index, whole):
                    self.assertEqual(canonical(value), want)

    def test_defaults_stated_are_the_defaults_unset(self):
        # Ruling 5 on every interface: per_file 1 and collapse none, or null,
        # give the bytes the request without them gives.
        abi = self.need_abi()
        for field in FIELDS:
            plain = {"query": "oats flapjack", "top_k": TOP_K, "retrieval_mode": "lexical", "search_field": field}
            stated = [plain | {"per_file": 1, "collapse": "none"}, plain | {"per_file": None, "collapse": None}]
            with self.subTest(field=field):
                self.assertEqual([abi.query("folder", r) for r in stated], [abi.query("folder", plain)] * 2)
                rpc = self.rpc(self.index, [plain, *stated])
                self.assertEqual(rpc[1:], [rpc[0]] * 2)
                http = self.http(self.index, [plain, *stated])
                self.assertEqual(http[1:], [http[0]] * 2)
                self.assertEqual(http[0], rpc[0])
                mcp = self.mcp(self.index, [plain, *stated])
                self.assertEqual(mcp[1:], [mcp[0]] * 2)
                ref = [self.reference(self.py_index, r) for r in (plain, *stated)]
                self.assertEqual(ref[1:], [ref[0]] * 2)
                cli_plain = self.cli(("query", "--json"), plain)
                cli_stated = self.cli(("query", "--json"), stated[0])
                self.assertEqual(cli_stated.stdout, cli_plain.stdout)
                for name in ("same_file_rank", "also_in", "per_file", "collapse"):
                    self.assertNotIn(f'"{name}"', cli_plain.stdout)

    # --- ruling 4: scope ----------------------------------------------------------------

    SCOPE_FAMILIES = {
        "all": ["home/archive/flapjack-copy.md", "home/recipes/flapjack.md", "school/flapjack.md"],
        "home": ["home/archive/flapjack-copy.md", "home/recipes/flapjack.md"],
        "school": ["school/flapjack.md"],
        "prefix": ["home/recipes/flapjack.md"],
    }
    LABELLED_ALL = ["home/archive/flapjack-copy.md", "home/private/flapjack-staff.md", "home/recipes/flapjack.md",
                    "school/flapjack.md"]

    def scope_expected(self, labelled: bool) -> dict:
        out = {}
        for name, _ in scope_table():
            which = name.split()[1]
            want = list(self.SCOPE_FAMILIES[which])
            if labelled and which in ("all", "home"):
                want = sorted(want + ["home/private/flapjack-staff.md"])
            out[name] = want
        return out

    def test_scope_c_abi(self):
        abi = self.need_abi()
        for labelled in (False, True):
            expected = self.scope_expected(labelled)
            for name, request in scope_table():
                if labelled:
                    request = request | {"principal_labels": [LABEL]}
                with self.subTest(case=name, labelled=labelled):
                    self.assertEqual(family(abi.query("scoped", request)), expected[name])

    def test_scope_serve(self):
        rows = list(scope_table())
        # Without --labels a request may state its labels; with them it may not.
        for labelled, flags, extra in ((False, (), {}), (True, (), {"principal_labels": [LABEL]}),
                                       (True, ("--labels", LABEL), {})):
            expected = self.scope_expected(labelled)
            for (name, _), result in zip(rows, self.rpc(self.scoped, [r | extra for _, r in rows], *flags)):
                with self.subTest(case=name, flags=flags, extra=extra):
                    self.assertEqual(family(result), expected[name])
        # Over HTTP too (rework, ruling R8): no labels, a request's labels, the
        # server's --labels.
        for labelled, flags, extra in ((False, (), {}), (True, (), {"principal_labels": [LABEL]}),
                                       (True, ("--labels", LABEL), {})):
            expected = self.scope_expected(labelled)
            for (name, _), result in zip(rows, self.http(self.scoped, [r | extra for _, r in rows], *flags)):
                with self.subTest(case=name, http=True, flags=flags, extra=extra):
                    self.assertEqual(family(result), expected[name])

    def test_scope_mcp(self):
        rows = list(scope_table())
        for labelled, flags in ((False, ()), (True, ("--labels", LABEL))):
            expected = self.scope_expected(labelled)
            for (name, _), result in zip(rows, self.mcp(self.scoped, [r for _, r in rows], *flags)):
                with self.subTest(case=name, flags=flags):
                    self.assertEqual(family(result), expected[name])
        # The server's --roots: the school copy is neither listed nor counted.
        home_rows = [(n, r) for n, r in rows if n.endswith(" all")]
        for (name, _), result in zip(home_rows, self.mcp(self.scoped, [r for _, r in home_rows], "--roots", "home")):
            with self.subTest(case=name, roots="home"):
                self.assertEqual(family(result), self.SCOPE_FAMILIES["home"])

    def test_scope_python_reference(self):
        # The reference's scope: its access rules (the label) and the path prefix.
        for field in ("content", "both"):
            request = {"query": "flapjack", "top_k": 1, "retrieval_mode": "lexical", "search_field": field, "collapse": "exact"}
            cases = (
                (request, ["archive/flapjack-copy.md", "recipes/flapjack.md"]),
                (request | {"principal_labels": [LABEL]}, ["archive/flapjack-copy.md", "private/flapjack-staff.md",
                                                           "recipes/flapjack.md"]),
                (request | {"path_prefix": "recipes/"}, ["recipes/flapjack.md"]),
            )
            for case, want in cases:
                with self.subTest(field=field, case=case):
                    self.assertEqual(family(context_envelope(self.py_labelled, case["query"], **{
                        k: v for k, v in case.items() if k != "query"})), want)

    # --- refusals -------------------------------------------------------------------

    def test_refusals_on_every_interface(self):
        abi = self.need_abi()
        base = {"query": "oats", "top_k": 3, "retrieval_mode": "lexical", "search_field": "both"}
        bad = [(base | {"per_file": v}, PER_FILE_MESSAGE, "InvalidPerFile") for v in BAD_PER_FILE]
        bad += [(base | {"collapse": v}, COLLAPSE_MESSAGE, "InvalidCollapse") for v in BAD_COLLAPSE]
        requests = [r for r, _, _ in bad]
        rpc = self.rpc(self.index, requests)
        http = self.http(self.index, requests)
        mcp = self.mcp(self.index, requests)
        for (request, message, code), served, over_http, tool in zip(bad, rpc, http, mcp):
            with self.subTest(request=request):
                self.assertEqual(abi.query("folder", request), f"ss_query: {message} ({code})")
                self.assertEqual(over_http, served)
                self.assertEqual(served["code"], -32602)
                self.assertEqual(served["data"], message) if "data" in served else self.assertIn(message, served["message"])
                self.assertIn(message, json.dumps(tool))
                with self.assertRaises(ValueError) as raised:
                    context_envelope(self.py_index, "oats", **{k: v for k, v in request.items() if k != "query"})
                self.assertEqual(str(raised.exception), message)
                reply = KnowledgeTools(self.py_index).handle({"jsonrpc": "2.0", "id": 1, "method": "search_knowledge", "params": request})
                self.assertEqual(reply["error"]["code"], -32602)
                self.assertIn(message, json.dumps(reply["error"]))
        # The command line: a usage error (exit 2) naming the accepted values.
        for flag, value, words in (("--per-file", "0", "--per-file"), ("--per-file", "6", "--per-file"),
                                   ("--collapse", "near", "none or exact")):
            for form in (("query",), ("evidence",)):
                with self.subTest(flag=flag, value=value, form=form):
                    done = subprocess.run([str(self.binary), form[0], str(self.index), "oats", flag, value],
                                          capture_output=True, text=True, timeout=300)
                    self.assertEqual(done.returncode, 2)
                    self.assertIn(words, done.stderr)
                    self.assertEqual(done.stdout, "")
        # `read_chunk` takes neither field: a chunk it reads without them is refused with them.
        chunk = {"chunk_id": abi.query("folder", base)["results"][0]["chunk_id"]}
        for extra in ({}, {"per_file": 3}, {"collapse": "exact"}):
            line = json.dumps({"jsonrpc": "2.0", "id": 0, "method": "read_chunk", "params": chunk | extra})
            done = subprocess.run([str(self.binary), "serve", str(self.index)], input=line + "\n",
                                  capture_output=True, text=True, timeout=300)
            with self.subTest(read_chunk=extra):
                reply = json.loads(done.stdout)
                if extra:
                    self.assertIn(f'unknown field "{next(iter(extra))}"', reply["error"].get("data") or reply["error"]["message"])
                else:
                    self.assertEqual(reply["result"]["chunk_id"], chunk["chunk_id"])


    # --- rework 1 ----------------------------------------------------------------------

    def test_filename_collapse_has_no_effect(self):
        # Ruling R1 (a): the same results as without it, on every interface.
        abi = self.need_abi()
        for query in QUERIES:
            plain = {"query": query, "top_k": TOP_K, "retrieval_mode": "lexical", "search_field": "filename"}
            for setting in ({"collapse": "exact"}, {"collapse": "exact", "per_file": 3}):
                with self.subTest(query=query, setting=setting):
                    want = abi.query("folder", plain)
                    got = abi.query("folder", plain | setting)
                    self.assertEqual(got["results"], want["results"])
                    served = self.rpc(self.index, [plain, plain | setting])
                    self.assertEqual(served[1], served[0])
                    for value in self.reference(self.py_index, plain | setting):
                        self.assertEqual(passages(value), passages(want))

    def test_name_only_results_take_no_part(self):
        # Ruling R1 (b): two files found by their names alone, with the same text,
        # stay two results, list no copies, and are no other result's copy.
        abi = self.need_abi()
        for field in ("both", "content"):
            request = {"query": "kestrel", "top_k": TOP_K, "retrieval_mode": "lexical", "search_field": field,
                       "collapse": "exact"}
            rows = passages(abi.query("folder", request))
            with self.subTest(field=field):
                by_path = {r[0]: r for r in rows}
                for path in ("walks/kestrel-walk.md", "walks/kestrel-route.md"):
                    self.assertIn(path, by_path)
                    self.assertEqual(by_path[path][4], [])
                for row in rows:
                    self.assertFalse(any(a[1].startswith("walks/kestrel-") for a in row[4]))

    def test_an_extra_equal_to_a_listed_passage_leaves(self):
        # Ruling R4 (FR-45): the file's two equal sections; the second is named, not listed.
        abi = self.need_abi()
        request = {"query": "quibble gasket", "top_k": TOP_K, "retrieval_mode": "lexical", "search_field": "both",
                   "per_file": 3}
        plain = [(r[0], r[1], r[3]) for r in passages(abi.query("folder", request))]
        # The two equal sections tie; the file's best is `main`'s choice (the smaller
        # chunk id), and the other follows it.
        first = plain[0][1]
        other = 5 if first == 1 else 1
        self.assertIn(first, (1, 5))
        self.assertEqual(plain[:3], [("notes/twice.md", first, 1), ("notes/twice.md", other, 2), ("notes/twice.md", 9, 3)])
        report = abi.query("folder", request | {"collapse": "exact"})
        # The report echoes both fields when both are set.
        self.assertEqual((report["request"].get("per_file"), report["request"].get("collapse")), (3, "exact"))
        exact = passages(report)
        self.assertEqual([(r[0], r[1], r[3]) for r in exact[:2]], [("notes/twice.md", first, 1), ("notes/twice.md", 9, 2)])
        self.assertEqual(exact[0][4], [("r-legacy", "notes/twice.md", other, other + 3)])
        for value in self.reference(self.py_index, request | {"collapse": "exact"}):
            self.assertEqual(passages(value), exact)

    def test_command_lines_read_per_file_alike(self):
        # Ruling R7: the engine's command line and the reference's accept and refuse
        # the same forms.
        import contextlib
        import io

        from src.search_platform import cli as reference_cli

        reference_index = Path(self.scratch.name) / "reference.json"
        if not reference_index.exists():
            from src.search_platform.core import save_index
            save_index(self.py_index, reference_index)
        for value in CLI_PER_FILE_FORMS:
            accepted = value in CLI_ACCEPTED
            for command, where in (("query", self.index), ("evidence", self.index), ("search", self.folder)):
                with self.subTest(value=value, command=command):
                    done = subprocess.run([str(self.binary), command, str(where), "oats", "--per-file", value, "--json"],
                                          capture_output=True, text=True, timeout=300)
                    self.assertEqual(done.returncode, 0 if accepted else 2, done.stderr)
            with self.subTest(value=value, reference=True):
                err = io.StringIO()
                with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                    try:
                        code = reference_cli.main(["query", str(reference_index), "oats", "--per-file", value,
                                                   "--mode", "lexical"])
                    except SystemExit as exit_:
                        code = exit_.code
                self.assertEqual(code, 0 if accepted else 2, err.getvalue())
                if not accepted:
                    self.assertIn("expected a whole number 1-5", err.getvalue())

    def test_also_in_more_under_a_scope(self):
        # Ruling R8: 24 copies in `home`, 6 in `school`, 3 behind a label: the count
        # past the 20 listed is of the copies the request may see.
        scratch = Path(self.scratch.name)
        index = scratch / "many"
        if not index.exists():
            text = "High tide at noon on the quay.\n"
            files = [("home", f"tides/tide-{i:02d}.md", None) for i in range(25)]
            files += [("school", f"tide-{i:02d}.md", None) for i in range(6)]
            files += [("home", f"staff/tide-{i:02d}.md", [LABEL]) for i in range(3)]
            changes = {"roots": ROOTS, "changes": [
                {"op": "add", "root_id": root, "path": path, "content_base64": base64.b64encode(text.encode()).decode(),
                 **({"required_labels": labels} if labels else {})} for root, path, labels in files]}
            (scratch / "many.json").write_text(json.dumps(changes), encoding="utf-8")
            self.run_ok(["apply", str(index), "--changes", str(scratch / "many.json"), "--filename-index"])
        base = {"query": "tide quay", "top_k": 1, "retrieval_mode": "lexical", "collapse": "exact"}
        cases = (
            (base, {}, 25 + 6 - 1),
            (base | {"roots": ["home"]}, {}, 25 - 1),
            (base | {"roots": ["school"]}, {}, 6 - 1),
            (base | {"principal_labels": [LABEL]}, {}, 25 + 6 + 3 - 1),
            (base | {"path_prefix": "home/tides/"}, {}, 25 - 1),
        )
        abi = self.need_abi()
        abi.open("many", index)
        for field in ("content", "both"):
            requests = [request | {"search_field": field} for request, _, _ in cases]
            served = self.rpc(index, requests)
            over_http = self.http(index, requests)
            # `mcp` takes no labels in a request; it runs with the server's --labels.
            tools = [self.mcp(index, [{k: v for k, v in r.items() if k != "principal_labels"}],
                              *(("--labels", LABEL) if "principal_labels" in r else ()))[0] for r in requests]
            for (request, _, copies), rpc_value, http_value, mcp_value in zip(cases, served, over_http, tools):
                request = request | {"search_field": field}
                with self.subTest(field=field, request=request):
                    rows = passages(abi.query("many", request))
                    self.assertEqual(len(rows), 1)
                    listed = min(copies, 20)
                    self.assertEqual(len(rows[0][4]), listed)
                    self.assertEqual(rows[0][5], copies - listed if copies > 20 else None)
                    for value in (rpc_value, http_value, mcp_value):
                        self.assertEqual(passages(value), rows)


@unittest.skipIf(NO_ZIG, "SEARCH_SIMPLI_NO_ZIG=1: no searchd")
class LaterSurfacesTests(unittest.TestCase):
    """What `main` gained while this branch waited (ruling U2), against the two
    fields: a waiting file (named by a batch, its bytes not given yet), the
    profile operations, and a server that answers from the index published now."""

    run_ok = classmethod(PassagesInterfaceTests.run_ok.__func__)
    rpc = PassagesInterfaceTests.rpc

    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.base = Path(cls.scratch.name)
        cls.binary = searchd_binary(cls.base)

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    @staticmethod
    def add(path: str, text: str) -> dict:
        return {"op": "add", "root_id": "home", "path": path,
                "content_base64": base64.b64encode(text.encode()).decode()}

    def apply(self, index: str, changes: list[dict]) -> Path:
        batch = self.base / f"{index}-{len(changes)}.json"
        batch.write_text(json.dumps({"roots": ROOTS[:1], "changes": changes}), encoding="utf-8")
        self.run_ok(["apply", str(self.base / index), "--changes", str(batch), "--filename-index"])
        return self.base / index

    def test_a_waiting_file_is_neither_a_result_nor_a_copy(self):
        adds = [self.add("recipes/flapjack.md", FLAPJACK), self.add("archive/flapjack-copy.md", FLAPJACK)]
        without = self.apply("without", adds)
        waiting = self.apply("waiting", [*adds, {"op": "pending", "root_id": "home",
                                                 "path": "later/oats flapjack.md", "size": len(FLAPJACK)}])
        requests = [{"query": "oats flapjack", "top_k": TOP_K, "retrieval_mode": "lexical", "search_field": field,
                     "per_file": per_file, "collapse": collapse}
                    for field in FIELDS for per_file, collapse in SETTINGS]
        for request, one, other in zip(requests, self.rpc(without, requests), self.rpc(waiting, requests)):
            with self.subTest(request=request):
                self.assertEqual((one["pending_files"], other["pending_files"]), (0, 1))
                self.assertTrue(one["results"])
                self.assertEqual(passages(other), passages(one))
                self.assertNotIn("later/", json.dumps(other["results"]))

    def test_the_profile_operations_take_neither_field(self):
        index = self.apply("profiled", [self.add("recipes/flapjack.md", FLAPJACK)])
        calls = [(method, params | field)
                 for method, params in (("profile", {"root_id": "home", "path": "recipes/flapjack.md"}),
                                        ("folder_profile", {}))
                 for field in ({"per_file": 2}, {"collapse": "exact"})]
        lines = [json.dumps({"jsonrpc": "2.0", "id": i, "method": m, "params": p}) for i, (m, p) in enumerate(calls)]
        done = subprocess.run([str(self.binary), "serve", str(index)], input="\n".join(lines) + "\n",
                              capture_output=True, text=True, timeout=300)
        replies = [json.loads(line) for line in done.stdout.splitlines()]
        self.assertEqual([r["error"]["code"] for r in replies], [-32602] * len(calls), replies)

    def test_a_running_server_collapses_a_copy_published_later(self):
        index = self.apply("live", [self.add("recipes/flapjack.md", FLAPJACK)])
        request = {"query": "golden syrup", "top_k": TOP_K, "retrieval_mode": "lexical", "collapse": "exact"}
        line = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "search_knowledge", "params": request}) + "\n"
        server = subprocess.Popen([str(self.binary), "serve", str(index)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            def ask() -> list:
                server.stdin.write(line)
                server.stdin.flush()
                return passages(json.loads(server.stdout.readline())["result"])

            before = ask()
            self.assertTrue(before)
            self.assertEqual([row[4] for row in before], [[]] * len(before))
            self.apply("live", [self.add("recipes/flapjack.md", FLAPJACK),
                                self.add("archive/flapjack-copy.md", FLAPJACK)])
            after = ask()
            self.assertEqual(len(after), len(before), after)
            for row in after:
                self.assertEqual(sorted([row[0], *(a[1] for a in row[4])]),
                                 ["home/archive/flapjack-copy.md", "home/recipes/flapjack.md"])
        finally:
            server.kill()
            server.wait()
            for pipe in (server.stdin, server.stdout, server.stderr):
                pipe.close()


class _HarbourProvider:
    """A test embedding provider: a passage naming the harbour points one way, any
    other the other way, and every query points the harbour's way."""

    @property
    def metadata(self) -> dict:
        return {"model_id": "harbour-test-v1", "model_family": "harbour-test", "type": "neural", "dimensions": 2,
                "normalization": "l2", "semantic": True, "provider": {"type": "test"}}

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] if "harbour" in text else [0.0, 1.0] for text in texts]

    def embed_queries(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]


class VectorClauseReferenceTest(unittest.TestCase):
    """S6-T27 rework 2 (ruling S3): under `content` with vector scores, a result the
    vector channel ranked takes part in `collapse` though its text matched no query
    word; the reference's half of the engine's Zig test "with a query vector a result
    the vector channel ranked takes part". Needs no engine."""

    def test_a_result_the_vector_ranked_takes_part(self):
        from src.search_platform.core import search
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch) / "a"
            root.mkdir()
            (root / "harbour-1.md").write_text("quiet harbour at dusk\n", encoding="utf-8")
            (root / "harbour-2.md").write_text("quiet  harbour\tat dusk\n", encoding="utf-8")
            (root / "tide.md").write_text("the tide follows the moon\n", encoding="utf-8")
            provider = _HarbourProvider()
            index = build_index(root, vector_mode="neural", embedding_provider=provider)
            plain = search(index, "tide", top_k=3, retrieval_mode="hybrid", embedding_provider=provider)
            self.assertEqual(sorted(r["citation"]["path"] for r in plain), ["harbour-1.md", "harbour-2.md", "tide.md"])
            results = search(index, "tide", top_k=3, retrieval_mode="hybrid", embedding_provider=provider,
                             collapse="exact")
            paths = [r["citation"]["path"] for r in results]
            self.assertEqual(len(results), 2, paths)
            harbours = [r for r in results if r["citation"]["path"].startswith("harbour-")]
            self.assertEqual(len(harbours), 1, paths)
            named = [entry["path"] for entry in harbours[0]["also_in"]]
            self.assertEqual(named, ["harbour-2.md" if harbours[0]["citation"]["path"] == "harbour-1.md" else "harbour-1.md"])
            tide = [r for r in results if r["citation"]["path"] == "tide.md"]
            self.assertEqual(len(tide), 1, paths)
            self.assertEqual(tide[0]["also_in"], [])

if __name__ == "__main__":
    unittest.main()
