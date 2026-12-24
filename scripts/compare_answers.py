#!/usr/bin/env python3
"""S6-T48 ruling 1: whole answers of two builds, compared byte for byte.

Runs one fixed query set through every answering surface of `searchd` (and,
when given, of the C library) against two builds over the same index folder
and says where an answer differs. It compares whole answers, not lookups: the
`query`, `evidence`, `find`, `scan`, `outline`, `read-span`, `list-files`,
`roots`, `profile` and `folder-profile` commands (text and `--json`), the
`search` command over the source folder (content, filename and both fields),
the JSON-RPC server `serve` (every read method, among them `read_chunk`,
`list_sources`, `scan`, `profile` and `folder_profile`, in four scopes:
unscoped, `--roots`, `--labels`, and a request's own `roots` and
`principal_labels`, which exercise the scope statistics), the MCP server
(`mcp`: `tools/list` and `tools/call` of each read tool), and, with `--lib-a`
and `--lib-b`, the C library's `ss_status`, `ss_query`, `ss_evidence`,
`ss_find`, `ss_scan`, `ss_outline`, `ss_read_span`, `ss_profile`,
`ss_folder_profile`, `ss_list_files` and `ss_roots`. The chunk ids asked of
`read_chunk` and `ss_evidence` are those the first build's `query` gave. The query set
covers the dictionary readers: a word, several words, a phrase, a prefix, a
case and accent variant (the fold groups), a word one edit away from an
indexed one (the fuzzy groups), an absent word, a word that only a title
holds, and a word held only in a root or under a label a scope hides.

Usage:
    compare_answers.py --a SEARCHD_A --b SEARCHD_B [--lib-a LIB --lib-b LIB]
                       [--work DIR] [--queries FILE] [--index DIR --folder DIR]

With no `--index`, the script builds its own small fixture (invented words
only) under `--work` with each build's own `searchd apply`, so both builds
also write: the two indexes' section files are compared byte for byte as well.
With `--index` (and `--folder` for `search`), both builds answer over that one
index, and `--queries` is a JSON list of query strings.

Three options go further (S9-T11, the vision's T-02); without them nothing
above changes.

* `--queries D-J2`, `D-TEXT` or `D-LOCAL` takes that judged set instead: its
  folder is made under `--work` by the set's own maker, each build indexes it
  (the indexes' files are compared too), and every question is asked in
  `content`, `both` and `filename`, without and with a path prefix, on each
  door that can say so (`query` and `evidence` cannot say a prefix; `find` and
  `scan` cannot say a field; what was not asked is printed with counts). The
  prefix is the top folder of the question's
  first answer file (the file itself where it lies at the top of its root);
  D-LOCAL's own scope is used where a case has one. A held-out case of D-LOCAL
  is named by its id only: neither its question nor its answers are printed.
* `--order-report` says, for answers that differ, which places changed, and
  each pair that changed order with both scores as numbers and as f32 bits and
  their distance in units in the last place, pairs of one file apart.
* `--may-differ NAME` (repeatable) sets aside the value of each JSON field of
  that name before comparing answers, and is printed in the result. Index
  files and answers that are not JSON are compared whole.

An answer whose result lists are all empty counts as one without results,
however long it is (S9-T11 ruling 14), and so does a refusal. The exit status
of each server is one more answer; its stderr is not compared. The built-in
set also asks `scan` with two context lines, and `find` one hit a page,
following the first cursor once. On D-LOCAL the bytes of an answer are printed
for no case. Every run prints the SHA-256 of the programs and libraries.

Exit status: 0 every answer is the same, 1 an answer differs, 2 the run is
vacuous (a surface gave no answer with results, so a green would say nothing),
a door of a named set refused an answer, there was no question, or the run
could not be made. Nothing is read from any path but the ones given.
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also under `-I`
from compare_order import differs, order_report, set_aside  # noqa: E402

# ---------------------------------------------------------------- fixture ----

# Invented words only. Three roots: `shelf` (open), `loft` (its files need the
# label `keepers`), `cellar` (a root whose own files are open, one file needs
# the label `elders`). Word pairs for the dictionary readers:
#   "quillard" (indexed), "quilard" (one edit away: fuzzy), "Quíllard" (case and
#   accent variant: fold), "vorbel*" (prefix), "glimmerwick" (only a title holds
#   it: the file is named for it), "tarnoz" (only under a label), "zzlorp" (absent).
FILES = {
    ("shelf", "notes/quillard-ledger.md"):
        "# Quillard ledger\n\nThe quillard ledger lists vorbelin, vorbelan and vorbeline entries.\n"
        "A plumbex entry follows the tarnish rule. The harbor quillard is kept dry.\n",
    ("shelf", "notes/glimmerwick.md"):
        "# Day plan\n\nPlumbex and tarnish are listed twice. The ledger stays open.\n"
        "Nothing here repeats the title word.\n",
    ("shelf", "notes/vorbel-list.md"):
        "# Vorbel list\n\nvorbelin vorbelan vorbeline vorbelot.\n\nA second section.\n\n## Spill\n\nquillards\n",
    ("shelf", "plain.txt"):
        "one line about plumbex\nand a second about quillard ledger\nthird line with tarnish\n",
    ("loft", "attic/keep.md"):
        "# Kept\n\nThe tarnoz box and the quillard ledger are under the keepers label.\n",
    ("loft", "attic/open.md"):
        "# Open\n\nPlumbex and vorbelin and nothing else.\n",
    ("cellar", "bin/rack.md"):
        "# Rack\n\nquillard quillard quillard tarnish. A plain rack of plumbex.\n",
    ("cellar", "bin/elders.md"):
        "# Elders only\n\nThe tarnoz ledger and vorbelot belong to the elders.\n",
}
FILE_LABELS = {("cellar", "bin/elders.md"): ["elders"]}
ROOTS = [
    {"root_id": "shelf", "label": "Shelf", "kind": "host"},
    {"root_id": "loft", "label": "Loft", "kind": "host", "required_labels": ["keepers"]},
    {"root_id": "cellar", "label": "Cellar", "kind": "host"},
]
QUERIES = [
    "quillard", "quillard ledger", "\"quillard ledger\"", "vorbel*", "plumbex tarnish",
    "Quíllard", "QUILLARD", "quilard", "plumbx tarnsh", "glimmerwick", "tarnoz", "zzlorp",
    "quillard zzlorp", "ledger", "vorbelin vorbelan", "tarnish", "plumbex",
]
FIELDS = ("content", "filename", "both")


def write_fixture(folder: Path) -> Path:
    """The fixture's files on disk (for `search`) and the `apply` request."""
    for (root, rel), text in FILES.items():
        path = folder / root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    changes = []
    for (root, rel), text in FILES.items():
        change = {"op": "add", "root_id": root, "path": rel,
                  "content_base64": base64.b64encode(text.encode("utf-8")).decode("ascii")}
        if (root, rel) in FILE_LABELS:
            change["required_labels"] = FILE_LABELS[(root, rel)]
        changes.append(change)
    request = folder.parent / "changes.json"
    request.write_text(json.dumps({"roots": ROOTS, "changes": changes}), encoding="utf-8")
    return request


# ---------------------------------------------------------------- running ----


class Answers:
    """Answers of one build, by key, in the order asked."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.items: dict[str, bytes] = {}

    def add(self, key: str, value: bytes) -> None:
        assert key not in self.items, key
        self.items[key] = value


def run(argv: list[str], timeout: int = 120) -> bytes:
    done = subprocess.run(argv, capture_output=True, stdin=subprocess.DEVNULL, timeout=timeout)
    # the exit status and stderr are part of the answer: a refusal is an answer
    return done.stdout + b"\n--stderr--\n" + done.stderr + b"\n--exit " + str(done.returncode).encode() + b"\n"


def rpc_session(argv: list[str], lines: list[dict], timeout: int = 120) -> tuple[list[bytes], int]:
    """One server process, one request per line: the response lines in order,
    and how the process ended."""
    payload = b"".join(json.dumps(line, ensure_ascii=False).encode("utf-8") + b"\n" for line in lines)
    done = subprocess.run(argv, input=payload, capture_output=True, timeout=timeout)
    out = done.stdout.split(b"\n")
    if out and out[-1] == b"":
        out.pop()
    return out, done.returncode


def next_cursor(answer: bytes) -> str | None:
    try:
        cursor = json.loads(answer.partition(b"\n--stderr--\n")[0]).get("next_cursor")
    except (ValueError, AttributeError):
        return None
    return cursor if isinstance(cursor, str) else None


def cli_surfaces(binary: str, index: Path, folder: Path, queries: list[str], files: list[tuple[str, str]], into: Answers) -> None:
    b, i = binary, str(index)
    for n, q in enumerate(queries):
        into.add(f"cli query[{n}] text", run([b, "query", i, q, "--top-k", "5"]))
        into.add(f"cli query[{n}] json", run([b, "query", i, q, "--json", "--top-k", "10"]))
        into.add(f"cli evidence[{n}]", run([b, "evidence", i, q, "--json", "--top-k", "3"]))
        into.add(f"cli find[{n}] words", run([b, "find", i, q, "--mode", "words", "--json"]))
        into.add(f"cli find[{n}] auto", run([b, "find", i, q, "--json"]))
        for field in FIELDS:
            into.add(f"cli search[{n}] {field}", run([b, "search", str(folder), q, "--json", "--top-k", "5", "--search-field", field]))
        into.add(f"cli search[{n}] evidence", run([b, "search", str(folder), q, "--evidence", "--json", "--top-k", "3"]))
    for n, q in enumerate(queries[:6]):
        for mode in ("phrase", "prefix"):
            into.add(f"cli find[{n}] {mode}", run([b, "find", i, q, "--mode", mode, "--json"]))
        into.add(f"cli scan[{n}]", run([b, "scan", i, q.strip('"*'), "--json"]))
    into.add("cli scan context", run([b, "scan", i, queries[0].strip('"*'), "--json", "--context", "2"]))
    page = [b, "find", i, queries[0], "--json", "--page-size", "1"]
    into.add("cli find page", run(page))
    cursor = next_cursor(into.items["cli find page"])
    if cursor:
        into.add("cli find next", run([*page, "--cursor", cursor]))
    into.add("cli roots", run([b, "roots", i, "--json"]))
    into.add("cli list-files", run([b, "list-files", i, "--json"]))
    into.add("cli list-files page", run([b, "list-files", i, "--json", "--page-size", "2"]))
    into.add("cli folder-profile", run([b, "folder-profile", i, "--json"]))
    into.add("cli folder-profile scoped", run([b, "folder-profile", i, "--roots", "shelf", "--json"]))
    into.add("cli folder-profile labels", run([b, "folder-profile", i, "--labels", "keepers", "--json"]))
    into.add("cli folder-profile prefix", run([b, "folder-profile", i, "--path-prefix", "notes/", "--json"]))
    for root, rel in files:
        into.add(f"cli outline {root}/{rel}", run([b, "outline", i, root, rel, "--json"]))
        into.add(f"cli read-span {root}/{rel}", run([b, "read-span", i, root, rel, "1", "3", "--json"]))
        into.add(f"cli profile {root}/{rel}", run([b, "profile", i, root, rel, "--json"]))


def index_files_listed(binary: str, index: Path, limit: int = 4) -> list[tuple[str, str]]:
    """The first files an existing index lists, as (root_id, path)."""
    done = subprocess.run([binary, "list-files", str(index), "--json", "--page-size", str(limit)],
                          capture_output=True, stdin=subprocess.DEVNULL, timeout=300)
    if done.returncode != 0:
        return []
    listed = json.loads(done.stdout)
    return [(f["root_id"], f["path"]) for f in listed.get("files", [])][:limit]


def chunk_ids(answers: Answers, limit: int = 12) -> list[str]:
    """The first chunk ids the `query --json` answers name."""
    ids: list[str] = []
    for key, value in answers.items.items():
        if not (key.startswith("cli query[") and key.endswith(" json")):
            continue
        for found in re.findall(rb'"chunk_id"\s*:\s*"((?:[^"\\]|\\.)*)"', value):
            text = json.loads(b'"' + found + b'"')
            if text not in ids:
                ids.append(text)
    return ids[:limit]


def rpc_requests(queries: list[str], files: list[tuple[str, str]], ids: list[str]) -> list[dict]:
    reqs: list[dict] = []

    def add(method: str, params: dict) -> None:
        reqs.append({"jsonrpc": "2.0", "id": len(reqs) + 1, "method": method, "params": params})

    add("index_status", {})
    add("list_files", {})
    add("list_files", {"page_size": 2})
    for q in queries:
        add("search_knowledge", {"query": q, "retrieval_mode": "lexical", "top_k": 5})
        add("search_knowledge", {"query": q, "retrieval_mode": "lexical", "top_k": 10, "roots": ["shelf", "loft"]})
        add("search_knowledge", {"query": q, "retrieval_mode": "lexical", "top_k": 10, "principal_labels": ["keepers"]})
        add("search_knowledge", {"query": q, "retrieval_mode": "lexical", "top_k": 10, "principal_labels": ["keepers", "elders"]})
        add("search_knowledge", {"query": q, "retrieval_mode": "lexical", "top_k": 5, "path_prefix": "notes/"})
        for field in ("filename", "both"):
            add("search_knowledge", {"query": q, "retrieval_mode": "lexical", "top_k": 5, "search_field": field})
        add("find", {"query": q})
        add("find", {"query": q, "mode": "prefix"})
        add("find", {"query": q, "roots": ["cellar"], "page_size": 1})
        add("scan", {"pattern": q.strip('"*')})
    for root, rel in files:
        add("outline", {"root_id": root, "path": rel})
        add("read_span", {"root_id": root, "path": rel, "start_line": 1, "end_line": 3})
        add("profile", {"root_id": root, "path": rel})
    for chunk_id in ids:
        add("read_chunk", {"chunk_id": chunk_id})
        add("read_chunk", {"chunk_id": chunk_id, "roots": ["shelf"]})
    add("list_sources", {})
    add("folder_profile", {})
    add("folder_profile", {"roots": ["shelf", "cellar"]})
    add("folder_profile", {"principal_labels": ["keepers", "elders"]})
    add("folder_profile", {"path_prefix": "notes/"})
    add("roots", {})
    return reqs


def answered(server: str, lines: list[bytes], reqs: list[dict]) -> None:
    """A server that ends early is not a shorter list of equal answers."""
    expected = sum(1 for r in reqs if "id" in r)
    if len(lines) < expected:
        raise Incomplete(f"{server} ended early: {len(lines)} answers to {expected} requests")


def serve_surfaces(binary: str, index: Path, queries: list[str], files: list[tuple[str, str]], ids: list[str], into: Answers) -> None:
    reqs = rpc_requests(queries, files, ids)
    for scope, extra in (("open", []), ("roots", ["--roots", "shelf,cellar"]), ("labels", ["--labels", "keepers"])):
        lines, status = rpc_session([binary, "serve", str(index), *extra], reqs)
        answered(f"serve[{scope}]", lines, reqs)
        for n, (req, line) in enumerate(zip(reqs, lines)):
            into.add(f"serve[{scope}] #{n} {req['method']}", line)
        into.add(f"serve[{scope}] count", str(len(lines)).encode())
        into.add(f"serve[{scope}] exit", str(status).encode())


def mcp_surfaces(binary: str, index: Path, queries: list[str], files: list[tuple[str, str]], ids: list[str], into: Answers) -> None:
    reqs: list[dict] = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "compare", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ]
    n = 3
    for q in queries:
        reqs.append({"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": "search_knowledge", "arguments": {"query": q, "retrieval_mode": "lexical", "top_k": 5}}})
        n += 1
        reqs.append({"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": "find", "arguments": {"query": q}}})
        n += 1
    for root, rel in files[:3]:
        reqs.append({"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": "outline", "arguments": {"root_id": root, "path": rel}}})
        n += 1
    def call(name: str, arguments: dict) -> None:
        nonlocal n
        reqs.append({"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": name, "arguments": arguments}})
        n += 1

    for q in queries[:6]:
        call("scan", {"pattern": q.strip('"*')})
    for root, rel in files[:3]:
        call("read_span", {"root_id": root, "path": rel, "start_line": 1, "end_line": 3})
        call("profile", {"root_id": root, "path": rel})
    for chunk_id in ids[:4]:
        call("read_chunk", {"chunk_id": chunk_id})
    call("list_sources", {})
    call("index_status", {})
    call("folder_profile", {})
    call("list_files", {})
    lines, status = rpc_session([binary, "mcp", str(index), "--roots", "shelf,loft,cellar"], reqs)
    answered("mcp", lines, reqs)
    for k, line in enumerate(lines):
        into.add(f"mcp #{k}", line)
    into.add("mcp exit", str(status).encode())


def library_surfaces(lib_path: str, index: Path, queries: list[str], files: list[tuple[str, str]], ids: list[str], into: Answers) -> None:
    lib = ctypes.CDLL(lib_path)
    lib.ss_open.argtypes = [ctypes.c_char_p]
    lib.ss_open.restype = ctypes.c_void_p
    lib.ss_close.argtypes = [ctypes.c_void_p]
    lib.ss_free.argtypes = [ctypes.c_void_p]
    lib.ss_last_error.restype = ctypes.c_char_p
    for name in ("ss_status", ):
        getattr(lib, name).argtypes = [ctypes.c_void_p]
        getattr(lib, name).restype = ctypes.c_void_p
    lib.ss_query.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_char_p]
    lib.ss_query.restype = ctypes.c_void_p
    lib.ss_evidence.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    lib.ss_evidence.restype = ctypes.c_void_p
    for name in ("ss_find", "ss_scan", "ss_outline", "ss_read_span", "ss_profile", "ss_folder_profile", "ss_list_files", "ss_roots"):
        getattr(lib, name).argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        getattr(lib, name).restype = ctypes.c_void_p
    handle = lib.ss_open(str(index).encode())
    if not handle:
        raise Incomplete(f"ss_open failed: {lib.ss_last_error().decode()}")

    def take(pointer: int | None) -> bytes:
        if not pointer:
            return b"ERROR " + lib.ss_last_error()
        text = ctypes.string_at(pointer)
        lib.ss_free(pointer)
        return text

    into.add("lib status", take(lib.ss_status(handle)))
    for n, q in enumerate(queries):
        for tag, options in (("plain", b'{"retrieval_mode":"lexical"}'),
                             ("labels", b'{"retrieval_mode":"lexical","principal_labels":["keepers"]}'),
                             ("roots", b'{"retrieval_mode":"lexical","roots":["loft"]}'),
                             ("both", b'{"retrieval_mode":"lexical","search_field":"both"}'),
                             ("filename", b'{"retrieval_mode":"lexical","search_field":"filename"}')):
            into.add(f"lib query[{n}] {tag}", take(lib.ss_query(handle, q.encode(), None, 0, 5, options)))
        into.add(f"lib find[{n}]", take(lib.ss_find(handle, json.dumps({"query": q}).encode())))
        into.add(f"lib scan[{n}]", take(lib.ss_scan(handle, json.dumps({"pattern": q.strip('"*')}).encode())))
    for root, rel in files:
        into.add(f"lib outline {root}/{rel}", take(lib.ss_outline(handle, json.dumps({"root_id": root, "path": rel}).encode())))
        into.add(f"lib read_span {root}/{rel}", take(lib.ss_read_span(handle, json.dumps({"root_id": root, "path": rel, "start_line": 1, "end_line": 3}).encode())))
        into.add(f"lib profile {root}/{rel}", take(lib.ss_profile(handle, json.dumps({"root_id": root, "path": rel}).encode())))
    for tag, request in (("open", {}), ("roots", {"roots": ["shelf", "cellar"]}),
                         ("labels", {"principal_labels": ["keepers", "elders"]}), ("prefix", {"path_prefix": "notes/"})):
        into.add(f"lib folder_profile {tag}", take(lib.ss_folder_profile(handle, json.dumps(request).encode())))
    if ids:
        into.add("lib evidence", take(lib.ss_evidence(handle, json.dumps({"ids": ids}).encode())))
        into.add("lib evidence scoped", take(lib.ss_evidence(handle, json.dumps({"ids": ids, "roots": ["shelf"]}).encode())))
    into.add("lib list_files", take(lib.ss_list_files(handle, b"{}")))
    into.add("lib roots", take(lib.ss_roots(handle, b"{}")))
    lib.ss_close(handle)


# ---------------------------------------------------------- question sets ----

ROOT = Path(__file__).resolve().parent.parent
SETS = ("D-J2", "D-TEXT", "D-LOCAL")
TOP_K = 10


class Question(NamedTuple):
    qid: str
    text: str
    root: str  # the answer file's root id; "" where the index has no root in its paths
    rel: str  # the path prefix inside the root
    held: bool = False  # a held-out case: named by id, nothing of it printed
    find_mode: str | None = None
    scan: bool = False


class Incomplete(Exception):
    """A surface could not be asked to the end. The message never holds a question."""


def prefix_of(path: str) -> str:
    return path.split("/", 1)[0] + "/" if "/" in path else path


def load_set(name: str, base: Path):
    """Make the set's folder under `base`: (folder, questions, index, cleanup).
    `index(binary, target)` builds one build's index of the folder."""
    sys.path.insert(0, str(ROOT / "scripts"))
    folder = base / "folder"
    cleanup = lambda: None  # noqa: E731
    fixtures = ROOT / "fixtures"
    if name == "D-J2":
        made = base / "made"
        done = subprocess.run([sys.executable, str(fixtures / "j2" / "generate.py"), "--out", str(made)],
                              capture_output=True, stdin=subprocess.DEVNULL, timeout=600)
        committed = (fixtures / "j2" / "judgments.json").read_bytes()
        if done.returncode != 0 or (made / "judgments.json").read_bytes() != committed:
            raise Incomplete("D-J2: the maker does not give the committed judgments")
        judgments = json.loads(committed)
        roots = judgments["roots"]
        for root in roots:  # without the judgments and the README, which hold the questions
            shutil.copytree(made / root, folder / root)
        changes = [{"op": "add", "root_id": r, "path": f.relative_to(folder / r).as_posix(),
                    "content_base64": base64.b64encode(f.read_bytes()).decode("ascii")}
                   for r in roots for f in sorted((folder / r).rglob("*")) if f.is_file()]
        request = base / "changes.json"
        request.write_text(json.dumps({"roots": [{"root_id": r, "label": r, "kind": "host"} for r in roots],
                                       "changes": changes}), encoding="utf-8")
        questions = []
        for q in judgments["queries"]:
            row = q["expected"][0] if q["expected"] else judgments["files"][0]
            mode = q["mode"].partition(":")[2] or None
            questions.append(Question(q["id"], q["query"], row["root_id"], prefix_of(row["path"]), find_mode=mode))

        def index(binary: str, target: Path):
            return [binary, "apply", str(target), "--changes", str(request), "--filename-index"]
    elif name == "D-TEXT":
        import gen_text_search_corpus as maker
        judgments = json.loads((fixtures / "text-search" / "judgments.json").read_text(encoding="utf-8"))
        written = maker.write_corpus(folder)
        if maker.corpus_digest(written) != judgments["corpus"]["corpus_sha256"]:
            raise Incomplete("D-TEXT: the made folder is not the judged one")
        questions = []
        for q in judgments["questions"]:
            prefix = prefix_of(q["files"][0] if q["files"] else min(written))
            forms = {q["question"]: "typed"}
            forms.setdefault(q["query"], "query")
            questions += [Question(f"{q['id']}/{form}", text, "", prefix) for text, form in forms.items()]

        def index(binary: str, target: Path):
            return [binary, "index", str(folder), "--out", str(target), "--filename-index"]
    else:
        import gen_local_context_corpus as maker
        import local_context_score as scorer
        cases = json.loads((fixtures / "local-context" / "cases.json").read_text(encoding="utf-8"))
        cleanup = lambda: maker.restore_permissions(folder)  # noqa: E731
        written = maker.write_corpus(folder)
        if maker.corpus_digest(written.plan) != cases["folder"]["folder_sha256"]:
            cleanup()
            raise Incomplete("D-LOCAL: the made folder is not the cases' one")
        request = base / "changes.json"
        scorer.write_changes(written.plan, folder, request)
        questions = []
        for c in cases["cases"]:
            scope = c["request"].get("scope") or {}
            prefix = scope.get("path_prefix") or scope.get("file")
            if not prefix:
                prefix = prefix_of(c["parts"][0][0]["path"] if c["parts"] else min(written.plan.files))
            questions.append(Question(c["id"], c["request"]["query"], scorer.APPLY_ROOT, prefix,
                                      held=c["split"] != "tuning", scan=c["request"]["op"] == "scan"))

        def index(binary: str, target: Path):
            return [binary, "apply", str(target), "--changes", str(request), "--allow-file-reads", "--filename-index"]
    return folder, questions, index, cleanup


def set_surfaces(binary: str, lib_path: str | None, index: Path, folder: Path, questions: list[Question],
                 into: Answers, private: dict[str, str]) -> None:
    """Every question on every door, without and with its path prefix."""
    reqs: list[tuple[str, str, str, dict]] = []  # (door, key, method, params) for `serve` and `mcp`

    def key(text: str, q: Question) -> str:
        if q.held:
            private[text] = q.qid
        return text

    def cli(name: str, q: Question, argv: list[str]) -> None:
        try:
            into.add(key(name, q), run([binary, *argv]))
        except subprocess.TimeoutExpired:  # its message would print the question
            raise Incomplete(f"timed out: {name}") from None

    for q in questions:
        full = f"{q.root}/{q.rel}" if q.root else q.rel
        # `search` takes a folder on disk (only D-J2's has one a root): a
        # prefix that is a file becomes its parent
        disk = folder / q.root if (folder / q.root).is_dir() else folder
        under = disk / (q.rel if q.rel.endswith("/") else q.rel.rpartition("/")[0])
        if not under.is_dir():  # every `search` there would fail, the same on both sides
            raise Incomplete(f"{q.qid}: the prefix has no folder")
        for field in FIELDS:
            tail = ["--search-field", field, "--json", "--top-k", str(TOP_K)]
            cli(f"cli query[{q.qid}] {field}", q, ["query", str(index), q.text, *tail])
            cli(f"cli evidence[{q.qid}] {field}", q, ["evidence", str(index), q.text, *tail])
            for tag, extra, target in (("all", {}, folder), ("prefix", {"path_prefix": full}, under)):
                cli(f"cli search[{q.qid}] {field} {tag}", q, ["search", str(target), q.text, "--evidence", *tail])
                params = {"query": q.text, "retrieval_mode": "lexical", "search_field": field, "top_k": TOP_K, **extra}
                for door in ("serve[knowledge]", "mcp[knowledge]"):
                    reqs.append((door, key(f"{door} {q.qid} {field} {tag}", q), "search_knowledge", params))
        mode = ["--mode", q.find_mode] if q.find_mode else []
        cli(f"cli find[{q.qid}]", q, ["find", str(index), q.text, "--json", *mode])
        for tag, extra in (("all", {}), ("prefix", {"path_prefix": q.rel})):
            params = {"query": q.text, **({"mode": q.find_mode} if q.find_mode else {}), **extra}
            for door in ("serve", "mcp"):
                reqs.append((f"{door}[find]", key(f"{door}[find] {q.qid} {tag}", q), "find", params))
            if q.scan:
                flags = ["--path-prefix", q.rel] if extra else []
                cli(f"cli scan[{q.qid}] {tag}", q, ["scan", str(index), q.text, "--json", "--time-ms", "30000", *flags])
                for door in ("serve", "mcp"):
                    reqs.append((f"{door}[scan]", key(f"{door}[scan] {q.qid} {tag}", q), "scan",
                                 {"pattern": q.text, "time_budget_ms": 30000, **extra}))
    start = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
        "protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "compare", "version": "0"}}}]
    for command in ("serve", "mcp"):
        chosen = [r for r in reqs if r[0].startswith(command)]
        head = start if command == "mcp" else []
        lines = [{"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": method, "arguments": params}}
                 if command == "mcp" else {"jsonrpc": "2.0", "id": n, "method": method, "params": params}
                 for n, (_, _, method, params) in enumerate(chosen, 1)]
        try:
            got, status = rpc_session([binary, command, str(index)], head + lines, timeout=900)
        except subprocess.TimeoutExpired:
            raise Incomplete(f"timed out: {command}") from None
        got = got[len(head):]
        if len(got) != len(lines):
            raise Incomplete(f"{command} ended early: {len(got)} answers to {len(lines)} requests")
        for (_, name, _, _), line in zip(chosen, got):
            into.add(name, line)
        into.add(f"{command}[run] exit", str(status).encode())
    if lib_path:
        set_library(lib_path, index, questions, into, key)


def set_library(lib_path: str, index: Path, questions: list[Question], into: Answers, key) -> None:
    lib = ctypes.CDLL(lib_path)
    lib.ss_open.argtypes = [ctypes.c_char_p]
    lib.ss_open.restype = ctypes.c_void_p
    lib.ss_close.argtypes = [ctypes.c_void_p]
    lib.ss_free.argtypes = [ctypes.c_void_p]
    lib.ss_last_error.restype = ctypes.c_char_p
    lib.ss_query.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_char_p]
    lib.ss_query.restype = ctypes.c_void_p
    lib.ss_find.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    lib.ss_find.restype = ctypes.c_void_p
    lib.ss_scan.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    lib.ss_scan.restype = ctypes.c_void_p
    handle = lib.ss_open(str(index).encode())
    if not handle:
        raise Incomplete("ss_open failed")

    def take(pointer: int | None) -> bytes:
        if not pointer:
            return b"ERROR " + lib.ss_last_error()
        text = ctypes.string_at(pointer)
        lib.ss_free(pointer)
        return text

    for q in questions:
        full = f"{q.root}/{q.rel}" if q.root else q.rel
        for tag, prefix in (("all", None), ("prefix", full)):
            for field in FIELDS:
                options = {"retrieval_mode": "lexical", "search_field": field, **({"path_prefix": prefix} if prefix else {})}
                into.add(key(f"lib query[{q.qid}] {field} {tag}", q),
                         take(lib.ss_query(handle, q.text.encode(), None, 0, TOP_K, json.dumps(options).encode())))
            request = {"query": q.text, **({"mode": q.find_mode} if q.find_mode else {}),
                       **({"path_prefix": q.rel} if prefix else {})}
            into.add(key(f"lib find[{q.qid}] {tag}", q), take(lib.ss_find(handle, json.dumps(request).encode())))
            if q.scan:
                request = {"pattern": q.text, "time_budget_ms": 30000, **({"path_prefix": q.rel} if prefix else {})}
                into.add(key(f"lib scan[{q.qid}] {tag}", q), take(lib.ss_scan(handle, json.dumps(request).encode())))
    lib.ss_close(handle)


def not_asked(questions: list[Question], library: bool) -> list[str]:
    """What the doors could not be asked, by door, in askings (one question in
    one field, without or with its prefix: six a question)."""
    n, scans = len(questions), sum(1 for q in questions if q.scan)
    files = sum(1 for q in questions if not q.rel.endswith("/"))
    lines = [f"cli query: {3 * n} askings with a path prefix (the door cannot say one)",
             f"cli evidence: {3 * n} askings with a path prefix (the door cannot say one)",
             f"cli find: {5 * n} askings in a named field or with a path prefix (it can say neither)",
             f"serve[find], mcp[find]{', lib find' if library else ''}: {4 * n} askings each in another field (find cannot say a field)",
             f"cli search: {3 * files} askings whose prefix is a file, asked with the file's folder"]
    if scans:
        lines.append(f"scan doors: {4 * scans} askings each in another field (scan cannot say a field)")
    lines.append(f"scan doors: {6 * (n - scans)} askings each of questions that are not scan cases")
    lines.append("outline, read_span, profile, list_files, roots, folder_profile, read_chunk, list_sources, "
                 "index_status, ss_status, ss_evidence: no named set asks these")
    if not library:
        lines.append("C library: no --lib-a and --lib-b")
    return lines


def run_set(args, work: Path, out) -> int:
    base = work / args.queries
    if base.exists() and any(base.iterdir()):
        print(f"not empty: {base}", file=out)
        return 2
    base.mkdir(parents=True, exist_ok=True)
    answers, private, cleanup = {}, {}, lambda: None
    try:
        folder, questions, index, cleanup = load_set(args.queries, base)
        if not questions:
            raise Incomplete(f"no questions: {args.queries} holds none")
        indexes = {}
        for name, binary in (("A", args.a), ("B", args.b)):
            indexes[name] = base / f"index-{name}"
            done = subprocess.run(index(binary, indexes[name]), capture_output=True, stdin=subprocess.DEVNULL,
                                  timeout=600)
            if done.returncode != 0:
                print(f"indexing failed for {name}: {done.stderr.decode('utf-8', 'replace')[:300]}", file=out)
                return 2
        index_difference = compare_index_files(indexes, out)
        for name, binary, lib in (("A", args.a, args.lib_a), ("B", args.b, args.lib_b)):
            answers[name] = Answers(name)
            set_surfaces(binary, lib, indexes[name], folder, questions, answers[name], private)
    finally:
        cleanup()
    held = [q.qid for q in questions if q.held]
    print(f"set {args.queries}: questions asked {len(questions)}; held out {len(held)}", file=out)
    for line in not_asked(questions, bool(args.lib_a)):
        print(f"not asked: {line}", file=out)
    status = report(args, answers, index_difference, private, out)
    if held:
        differing = sorted({case for k, case in private.items() if differs(answers, k, args.may_differ)})
        print(f"held-out cases with a differing answer: {len(differing)} of {len(held)}"
              + (": " + ", ".join(differing) if differing else ""), file=out)
    return status


# ------------------------------------------------------------- comparison ----

# A surface is a prefix of a key up to the first space or bracket.
SURFACE = re.compile(r"^(cli [a-z-]+|serve\[[a-z]+\]|mcp(?:\[[a-z]+\])?|lib [a-z_]+)")


def surface_of(key: str) -> str:
    m = SURFACE.match(key)
    return m.group(1) if m else key


def refused(value: bytes) -> bool:
    """A refusal: a command that ended other than 0, an error, or an MCP result
    with `isError`."""
    body, mark, rest = value.decode("utf-8", "replace").partition("\n--stderr--\n")
    if mark and not rest.endswith("\n--exit 0\n"):
        return True
    if body.startswith("ERROR"):
        return True
    try:
        doc = json.loads(body)
    except ValueError:
        return False
    if not isinstance(doc, dict):
        return False
    result = doc.get("result")
    return doc.get("error") is not None or doc.get("isError") is True \
        or (isinstance(result, dict) and result.get("isError") is True)


def has_results(value: bytes) -> bool:
    """An answer that says something: not a refusal, not an empty list."""
    text = value.decode("utf-8", "replace").partition("\n--stderr--\n")[0]
    if not text.strip() or refused(value):
        return False
    listed = r'"(results|hits|files|items|evidence)"\s*:\s*\[\s*'
    return not re.search(listed + r"\]", text) or bool(re.search(listed + r"[^\]\s]", text))


def show_difference(a_name: str, a: bytes, b_name: str, b: bytes | None, hide: bool, out) -> None:
    """Where two answers first differ, their lengths and, unless hidden, their
    bytes from about 100 before that place."""
    other = b or b""
    at = next((i for i, (x, y) in enumerate(zip(a, other)) if x != y), min(len(a), len(other)))
    print(f"  first differing byte at offset {at}; lengths {a_name} {len(a)}, {b_name} "
          f"{'<missing>' if b is None else len(b)}", file=out)
    if not hide:
        for name, value in ((a_name, a), (b_name, b if b is not None else b"<missing>")):
            start = max(0, at - 100) if value != b"<missing>" else 0
            print(f"  {name}: {value[start:start + 300]!r}", file=out)


def compare(a: Answers, b: Answers, out, may_differ=(), private=frozenset(),
            hide: bool = False) -> tuple[int, int, dict[str, list[int]]]:
    keys = list(a.items)
    differing = 0
    per: dict[str, list[int]] = {}
    for key in keys:
        s = surface_of(key)
        rec = per.setdefault(s, [0, 0, 0, 0, 0])  # answers, with results, differing, refused, asked
        rec[0] += 1
        if not key.endswith((" count", " exit")):  # a server's own lines answer no question
            rec[4] += 1
            rec[1] += has_results(a.items[key])
            rec[3] += refused(a.items[key]) or (key in b.items and refused(b.items[key]))
        if key not in b.items or set_aside(a.items[key], may_differ) != set_aside(b.items[key], may_differ):
            rec[2] += 1
            differing += 1
            print(f"DIFFERENT {key}", file=out)
            if key in private:
                print("  held-out case: its answers are not printed", file=out)
            if key in private and not hide:
                continue
            other = b.items.get(key)
            show_difference(a.name, set_aside(a.items[key], may_differ), b.name,
                            None if other is None else set_aside(other, may_differ), hide, out)
    for key in b.items:
        if key not in a.items:
            differing += 1
            print(f"DIFFERENT {key}: only in {b.name}", file=out)
    return len(keys), differing, per


def digest(answers: Answers) -> str:
    h = hashlib.sha256()
    for key, value in answers.items.items():
        h.update(key.encode() + b"\0" + value + b"\0")
    return h.hexdigest()[:16]


def index_files(index: Path) -> dict[str, bytes]:
    out = {}
    for p in sorted(index.iterdir()):
        if p.is_file() and p.name not in ("WRITER.LOCK",):
            out[p.name] = p.read_bytes()
    return out


def compare_index_files(indexes: dict, out) -> int:
    """The two writes made the same sections, byte for byte."""
    difference = 0
    fa, fb = index_files(indexes["A"]), index_files(indexes["B"])
    for name in sorted(set(fa) | set(fb)):
        if fa.get(name) != fb.get(name):
            difference += 1
            print(f"DIFFERENT index file {name}", file=out)
    return difference


def report(args, answers: dict, index_difference: int, private, out) -> int:
    named = args.queries in SETS
    total, differing, per = compare(answers["A"], answers["B"], out, args.may_differ, private,
                                    args.queries == "D-LOCAL")
    vacuous = [s for s, (n, withr, d, ref, asked) in sorted(per.items()) if asked and withr < args.min_with_results]
    refusing = [s for s, rec in sorted(per.items()) if rec[3]]
    print(f"answers compared: {total}; differing: {differing}; index files differing: {index_difference}", file=out)
    for s, (n, withr, d, ref, asked) in sorted(per.items()):
        print(f"  {s:28s} answers {n:4d}  with results {withr:4d}  differing {d}  refused {ref}", file=out)
    print(f"digest A {digest(answers['A'])} B {digest(answers['B'])}", file=out)
    print("not compared: the stderr of `serve` and `mcp`", file=out)
    print("not asked: vector and hybrid mode; scan in another mode or case; list_files past its first page; "
          "read_span with context lines; an index changed by a second apply", file=out)
    if args.may_differ:
        only = sum(1 for k, v in answers["A"].items.items()
                   if v != answers["B"].items.get(k) and not differs(answers, k, args.may_differ))
        print(f"fields that may differ: {', '.join(args.may_differ)}; answers that differ only there: {only}", file=out)
    if args.order_report:
        order_report(answers, args.may_differ, private, out)
    if differing or index_difference:
        print("RED", file=out)
        return 1
    if named and refusing:
        print("REFUSED: a door of a named set refused an answer: " + ", ".join(refusing), file=out)
        return 2
    if vacuous:
        print("VACUOUS: no answer with results on " + ", ".join(vacuous), file=out)
        return 2
    print("GREEN", file=out)
    return 0


def main(argv: list[str] | None = None, out=None) -> int:
    out = out or sys.stdout
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--a", required=True, help="searchd of the first build")
    ap.add_argument("--b", required=True, help="searchd of the second build")
    ap.add_argument("--lib-a")
    ap.add_argument("--lib-b")
    ap.add_argument("--work", help="a folder for the fixture (default: a temporary one)")
    ap.add_argument("--index", help="an index folder both builds answer over (default: the fixture, built by each build)")
    ap.add_argument("--folder", help="the source folder of --index, for `search`")
    ap.add_argument("--queries", help="a JSON list of query strings, or D-J2, D-TEXT or D-LOCAL (default: the built-in set)")
    ap.add_argument("--order-report", action="store_true", help="say how the ranked lists of differing answers differ")
    ap.add_argument("--may-differ", action="append", default=[], metavar="FIELD", help="a JSON field whose value may differ (repeatable)")
    ap.add_argument("--min-with-results", type=int, default=1, help="each surface needs this many answers with results")
    args = ap.parse_args(argv)
    if args.queries in SETS and (args.index or args.folder):
        ap.error(f"--queries {args.queries} makes its own folder: no --index or --folder")
    try:
        for name, path in (("a", args.a), ("b", args.b), ("lib-a", args.lib_a), ("lib-b", args.lib_b)):
            if path:
                content = Path(shutil.which(path) or path).read_bytes()
                print(f"sha256 {name}: {hashlib.sha256(content).hexdigest()}", file=out)
        return compare_builds(args, out)
    except Incomplete as problem:
        print(f"INCOMPLETE: {problem}", file=out)
    except subprocess.TimeoutExpired:  # its message would print the command, question and all
        print("INCOMPLETE: a program did not end in time", file=out)
    except OSError as problem:  # names paths only
        print(f"INCOMPLETE: {type(problem).__name__}: {problem}", file=out)
    except Exception as problem:  # any other message may hold a question or an answer
        where = traceback.extract_tb(problem.__traceback__)[-1]
        print(f"INCOMPLETE: {type(problem).__name__} at {Path(where.filename).name}:{where.lineno}", file=out)
    return 2


def compare_builds(args, out) -> int:
    own = tempfile.TemporaryDirectory() if not args.work else None
    work = Path(args.work or own.name)
    work.mkdir(parents=True, exist_ok=True)
    if args.queries in SETS:
        return run_set(args, work.resolve(), out)
    queries = json.loads(Path(args.queries).read_text()) if args.queries else QUERIES
    if not queries:
        raise Incomplete("no questions: the list is empty")
    files = [("shelf", "notes/quillard-ledger.md"), ("shelf", "plain.txt"), ("loft", "attic/keep.md"), ("cellar", "bin/rack.md")]
    answers = {}
    builds = {"A": (args.a, args.lib_a), "B": (args.b, args.lib_b)}
    index_difference = 0
    if args.index:
        index = Path(args.index)
        folder = Path(args.folder or work / "none")
        indexes = {"A": index, "B": index}
        files = index_files_listed(args.a, index) or files
    else:
        folder = work / "folder"
        folder.mkdir(parents=True, exist_ok=True)
        request = write_fixture(folder)
        indexes = {}
        for name, (binary, _) in builds.items():
            target = work / f"index-{name}"
            done = subprocess.run([binary, "apply", str(target), "--changes", str(request), "--filename-index"],
                                  capture_output=True, stdin=subprocess.DEVNULL, timeout=300)
            if done.returncode != 0:
                print(f"apply failed for {name}: {done.stderr.decode()[:300]}", file=out)
                return 2
            indexes[name] = target
        index_difference = compare_index_files(indexes, out)
    ids: list[str] | None = None
    for name, (binary, lib) in builds.items():
        a = Answers(name)
        index = indexes[name]
        cli_surfaces(binary, index, folder, queries, files, a)
        if ids is None:
            ids = chunk_ids(a)
        serve_surfaces(binary, index, queries, files, ids, a)
        mcp_surfaces(binary, index, queries, files, ids, a)
        if lib:
            library_surfaces(lib, index, queries, files, ids, a)
        answers[name] = a
    return report(args, answers, index_difference, {}, out)


if __name__ == "__main__":
    sys.exit(main())
