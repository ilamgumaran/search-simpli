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

Exit status: 0 every answer is the same, 1 an answer differs, 2 the run is
vacuous (a surface gave no answer with results, so a green would say nothing)
or could not run. Nothing is read from any path but the ones given.
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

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


def run(argv: list[str], timeout: int = 120, stdin: bytes | None = None) -> bytes:
    done = subprocess.run(argv, capture_output=True, input=stdin, timeout=timeout)
    # the exit status and stderr are part of the answer: a refusal is an answer
    return done.stdout + b"\n--stderr--\n" + done.stderr + b"\n--exit " + str(done.returncode).encode() + b"\n"


def rpc_session(argv: list[str], lines: list[dict], timeout: int = 120) -> list[bytes]:
    """One server process, one request per line; the response lines in order."""
    payload = b"".join(json.dumps(line, ensure_ascii=False).encode("utf-8") + b"\n" for line in lines)
    done = subprocess.run(argv, input=payload, capture_output=True, timeout=timeout)
    out = done.stdout.split(b"\n")
    if out and out[-1] == b"":
        out.pop()
    return out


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
    done = subprocess.run([binary, "list-files", str(index), "--json", "--page-size", str(limit)], capture_output=True, timeout=300)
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


def serve_surfaces(binary: str, index: Path, queries: list[str], files: list[tuple[str, str]], ids: list[str], into: Answers) -> None:
    reqs = rpc_requests(queries, files, ids)
    for scope, extra in (("open", []), ("roots", ["--roots", "shelf,cellar"]), ("labels", ["--labels", "keepers"])):
        lines = rpc_session([binary, "serve", str(index), *extra], reqs)
        for n, (req, line) in enumerate(zip(reqs, lines)):
            into.add(f"serve[{scope}] #{n} {req['method']}", line)
        into.add(f"serve[{scope}] count", str(len(lines)).encode())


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
    lines = rpc_session([binary, "mcp", str(index), "--roots", "shelf,loft,cellar"], reqs)
    for k, line in enumerate(lines):
        into.add(f"mcp #{k}", line)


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
        raise SystemExit(f"ss_open failed: {lib.ss_last_error().decode()}")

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


# ------------------------------------------------------------- comparison ----

# A surface is a prefix of a key up to the first space or bracket.
SURFACE = re.compile(r"^(cli [a-z-]+|serve\[[a-z]+\]|mcp|lib [a-z_]+)")


def surface_of(key: str) -> str:
    m = SURFACE.match(key)
    return m.group(1) if m else key


def has_results(value: bytes) -> bool:
    """An answer that says something: not an error, not an empty list."""
    text = value.decode("utf-8", "replace")
    if "--exit " in text:
        text = text.split("--stderr--")[0]
    if not text.strip() or '"error"' in text[:200] or text.startswith("ERROR"):
        return False
    return not re.search(r'"(results|hits|files|items)"\s*:\s*\[\s*\]', text) or len(text) > 400


def compare(a: Answers, b: Answers, out) -> tuple[int, int, dict[str, list[int]]]:
    keys = list(a.items)
    differing = 0
    per: dict[str, list[int]] = {}
    for key in keys:
        s = surface_of(key)
        rec = per.setdefault(s, [0, 0, 0])  # answers, with results, differing
        rec[0] += 1
        if has_results(a.items[key]):
            rec[1] += 1
        if key not in b.items or a.items[key] != b.items[key]:
            rec[2] += 1
            differing += 1
            print(f"DIFFERENT {key}", file=out)
            print(f"  {a.name}: {a.items[key][:300]!r}", file=out)
            print(f"  {b.name}: {b.items.get(key, b'<missing>')[:300]!r}", file=out)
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
    ap.add_argument("--queries", help="a JSON list of query strings (default: the built-in set)")
    ap.add_argument("--min-with-results", type=int, default=1, help="each surface needs this many answers with results")
    args = ap.parse_args(argv)

    own = tempfile.TemporaryDirectory() if not args.work else None
    work = Path(args.work or own.name)
    work.mkdir(parents=True, exist_ok=True)
    queries = json.loads(Path(args.queries).read_text()) if args.queries else QUERIES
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
            done = subprocess.run([binary, "apply", str(target), "--changes", str(request), "--filename-index"], capture_output=True, timeout=300)
            if done.returncode != 0:
                print(f"apply failed for {name}: {done.stderr.decode()[:300]}", file=out)
                return 2
            indexes[name] = target
        # the two writes made the same sections, byte for byte
        fa, fb = index_files(indexes["A"]), index_files(indexes["B"])
        for name in sorted(set(fa) | set(fb)):
            if fa.get(name) != fb.get(name):
                index_difference += 1
                print(f"DIFFERENT index file {name}", file=out)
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
    total, differing, per = compare(answers["A"], answers["B"], out)
    vacuous = [s for s, (n, withr, d) in sorted(per.items()) if withr < args.min_with_results]
    print(f"answers compared: {total}; differing: {differing}; index files differing: {index_difference}", file=out)
    for s, (n, withr, d) in sorted(per.items()):
        print(f"  {s:28s} answers {n:4d}  with results {withr:4d}  differing {d}", file=out)
    print(f"digest A {digest(answers['A'])} B {digest(answers['B'])}", file=out)
    if differing or index_difference:
        print("RED", file=out)
        return 1
    if vacuous:
        print("VACUOUS: no answer with results on " + ", ".join(vacuous), file=out)
        return 2
    print("GREEN", file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
