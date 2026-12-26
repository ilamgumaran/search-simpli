#!/usr/bin/env python3
"""S9-T20 (the vision's tool T-03): one request through all five doors.

The doors: the C interface (`c`, the shared library through `ctypes`), the Dart
package (`dart`, `bindings/dart/search_simpli/tool/cross_door.dart`), `searchd
serve` (`serve`, over standard input; each line is sent over `--http` on the
loopback address too), `searchd mcp` (`mcp`) and the command line (`cli`).

The requests are one JSON object a line (`tests/cross_door_requests.jsonl`):
`id`, `op`, `args`, `doors` (the doors that can say it) and, where needed,
`index` (`main`, or `plain` without the file-name channel) and `cli` (another
command than the usual one). The folders and indexes are made by this script,
the same each time, from invented text.

The tool takes each door's wrapping off with the rules of `RULES` (all printed)
and says for each request "equal in all doors that carry it" or which door
differs and where. A request a door cannot say is "not expressible". It reports
differences; it mends none.

The differences known today are a tracked list, `tests/cross_door_known.jsonl`
(S9-T22): one line for each place where a door differs, with what stands there on
both sides (a long value as a digest). `--write-known` makes it; `--known` says
which differences are new, which are gone and which stand.

Usage:
    cross_door.py --searchd SEARCHD [--lib LIB] [--dart DART] [--requests FILE]
                  [--work DIR] [--only ID[,ID]] [--answers NEW_FILE]
                  [--known FILE] [--write-known NEW_FILE]

Without `--lib` the C door and the Dart door are left out; without `--dart`, the
Dart door. The output says so. Exit status: 0 every carried request is equal,
1 a door differs, 2 the run could not be made. With `--known`: 0 no difference
is new and none is gone, 1 otherwise. A list's entry is left out, and counted,
where its door, or the door it is told against, did not run.
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import hashlib
import http.client
import json
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also under `-I`
import compare_answers  # noqa: E402  (its `run` drives the command line)

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "bindings" / "dart" / "search_simpli"
REQUESTS = ROOT / "tests" / "cross_door_requests.jsonl"
DOORS = ("c", "dart", "serve", "mcp", "cli")

# ------------------------------------------------------------- the folders ----

# Invented text only. `shelf` is open, `loft` needs the label `keepers`.
FILES = {
    ("shelf", "notes/harbor-ledger.md"):
        "---\nowner: nobody\nweek: seven\n---\n# Harbor ledger\n\nThe harbor lantern ledger lists vorbelin entries.\n"
        "Dated 2026-03-04, amount 12.50 per lantern.\n\n## Spill\n\nA second section about the harbor.\n",
    ("shelf", "notes/lantern-list.md"):
        "# Lantern list\n\nharbor lantern, lantern wick, lantern glass.\n",
    ("shelf", "notes/copy-a.md"): "# Copy\n\nThe harbor bell rings twice at dusk.\n",
    ("shelf", "notes/copy-b.md"): "# Copy\n\nThe harbor bell rings twice at dusk.\n",
    ("shelf", "plain.txt"):
        "one line about harbor\nand a second about lantern ledger\nthird line with tarnish code QX-4417\n",
    ("shelf", "table.csv"): "item,count\nlantern,3\nharbor,5\n",
    # longer than read_span's 400 lines, for the request that passes that limit
    ("shelf", "notes/long-count.txt"): "tick\n" * 450,
    ("shelf", "notes/tamil.md"): "# விளக்கு\n\nதுறைமுகம் அருகே ஒரு விளக்கு உள்ளது. harbor விளக்குகள்.\n",
    ("shelf", "notes/emoji.md"): "# Signs\n\nThe 🏮 lantern hangs by the 🏮 harbor gate 𝔘.\n",
    ("loft", "attic/keep.md"): "# Kept\n\nThe tarnoz box holds a harbor lantern under the keepers label.\n",
    ("loft", "attic/open.md"): "# Attic\n\nharbor attic vorbelin and nothing else.\n",
}
ROOTS = [
    {"root_id": "shelf", "label": "Shelf", "kind": "host"},
    {"root_id": "loft", "label": "Loft", "kind": "host", "required_labels": ["keepers"]},
]


def change(root: str, path: str, text: str) -> dict:
    return {"op": "add", "root_id": root, "path": path,
            "content_base64": base64.b64encode(text.encode("utf-8")).decode("ascii")}


def base_changes() -> dict:
    changes = [change(r, p, t) for (r, p), t in FILES.items()]
    changes.append({"op": "pending", "root_id": "shelf", "path": "notes/not-yet.md", "size": 120})
    return {"roots": ROOTS, "changes": changes}


IMPORT_PAYLOAD = {
    "format_version": 1, "generation": 3, "analyzer_id": "analyzer-v2", "embedding_model_id": "none",
    "documents": [{"id": "made-1", "path": "made.md", "start_line": 1, "end_line": 1,
                   "text": "an invented harbor line", "vector": [], "required_labels": []}],
}


def make_folders(work: Path, searchd: str) -> dict[str, Path]:
    """The source folder and the two indexes (`main` with the file-name
    channel, `plain` without), built by `searchd apply`."""
    folder = work / "folder"
    for (root, rel), text in FILES.items():
        path = folder / root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    changes = work / "changes.json"
    changes.write_text(json.dumps(base_changes(), ensure_ascii=False), encoding="utf-8")
    made = {"folder": folder / "shelf"}
    for name, extra in (("main", ["--filename-index"]), ("plain", [])):
        made[name] = work / f"index-{name}"
        done = subprocess.run([searchd, "apply", str(made[name]), "--changes", str(changes), *extra],
                              capture_output=True, stdin=subprocess.DEVNULL, timeout=300)
        if done.returncode != 0:
            raise Incomplete(f"apply failed: {done.stderr.decode('utf-8', 'replace')[:300]}")
    made["missing"] = work / "no-such-index"
    return made


class Incomplete(Exception):
    """The run could not be made to the end."""


# ----------------------------------------------------------- what can a door say ----

SERVE_OPS = ("search_knowledge", "read_chunk", "list_sources", "index_status", "find", "scan", "outline",
             "read_span", "list_files", "roots", "profile", "folder_profile", "apply_changes")
MCP_OPS = tuple(o for o in SERVE_OPS if o != "roots")
# The C function each operation of the request file is asked through.
C_FUNCTION = {
    "search_knowledge": "ss_query", "read_chunk": "ss_evidence", "index_status": "ss_status", "find": "ss_find",
    "scan": "ss_scan", "outline": "ss_outline", "read_span": "ss_read_span", "list_files": "ss_list_files",
    "roots": "ss_roots", "profile": "ss_profile", "folder_profile": "ss_folder_profile",
    "apply_changes": "ss_apply_changes", "index_folder": "ss_index_folder", "import_json": "ss_import_json",
    "open": "ss_open", "close": "ss_close", "version": "ss_version",
}


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _numbers(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v)


def _strings(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _one_of(*names):
    return lambda v: v in names


_STR = lambda v: isinstance(v, str) or (isinstance(v, dict) and "$repeat" in v)  # noqa: E731
_TEXT = lambda v: _STR(v) or (isinstance(v, dict) and ("$chunk" in v or "$cursor" in v))  # noqa: E731
_BOOL = lambda v: isinstance(v, bool)  # noqa: E731
_SCOPE = {"roots": _strings, "principal_labels": _strings}

# Dart: each public method's named arguments and their Dart types.
DART_ARGS = {
    "search_knowledge": {"query": _TEXT, "top_k": _is_int, "retrieval_mode": _one_of("lexical", "vector", "hybrid"),
                         "candidate_k": _is_int, "path_prefix": _STR, "search_field": _one_of("content", "filename", "both"),
                         "per_file": _is_int, "collapse": _one_of("none", "exact"), "query_vector": _numbers, **_SCOPE},
    "read_chunk": {"chunk_id": _TEXT, "path_prefix": _STR, **_SCOPE},
    "index_status": {},
    "find": {"query": _TEXT, "mode": _one_of("words", "phrase", "prefix"), "path_prefix": _STR, "page_size": _is_int,
             "cursor": _TEXT, **_SCOPE},
    "scan": {"pattern": _TEXT, "mode": _one_of("literal", "regex"), "case": _one_of("sensitive", "insensitive", "smart"),
             "whole_word": _BOOL, "path_prefix": _STR, "name_glob": _STR, "context_lines": _is_int,
             "max_hits_per_file": _is_int, "page_size": _is_int, "cursor": _TEXT, "time_budget_ms": _is_int, **_SCOPE},
    "outline": {"root_id": _STR, "path": _STR, **_SCOPE},
    "profile": {"root_id": _STR, "path": _STR, **_SCOPE},
    "read_span": {"root_id": _STR, "path": _STR, "start_line": _is_int, "end_line": _is_int, "context_lines": _is_int, **_SCOPE},
    "list_files": {"root_id": _STR, "path_prefix": _STR, "status": _one_of("indexed", "pending"), "page_size": _is_int,
                   "cursor": _TEXT, **_SCOPE},
    "roots": dict(_SCOPE),
    "folder_profile": {"path_prefix": _STR, **_SCOPE},
    "apply_changes": None,  # a map, any
    "index_folder": {"analyzer": _STR, "max_chars": _is_int, "overlap_lines": _is_int, "update": _BOOL,
                     "max_file_bytes": _is_int, "max_total_bytes": _is_int, "keep_generations": _is_int,
                     "filename_index": _BOOL, "folder": _STR},
    "import_json": None,
    "open": {}, "close": {}, "version": {},
}
DART_REQUIRED = {"search_knowledge": ("query",), "read_chunk": ("chunk_id",), "find": ("query",), "scan": ("pattern",),
                 "outline": ("root_id", "path"), "profile": ("root_id", "path"),
                 "read_span": ("root_id", "path", "start_line", "end_line")}

# The command line: argument -> (flag, the values it can say). Positionals in order.
CLI_POSITIONAL = {
    "search_knowledge": ("query",), "find": ("query",), "scan": ("pattern",), "outline": ("root_id", "path"),
    "profile": ("root_id", "path"), "read_span": ("root_id", "path", "start_line", "end_line"),
}
_CSV = lambda v: _strings(v) and all("," not in x for x in v)  # noqa: E731
CLI_FLAGS = {
    "search_knowledge": {"top_k": ("--top-k", _is_int), "search_field": ("--search-field", _STR),
                         "per_file": ("--per-file", _is_int), "collapse": ("--collapse", _STR),
                         "retrieval_mode": (None, _one_of("lexical"))},
    "find": {"mode": ("--mode", _STR), "roots": ("--roots", _CSV), "page_size": ("--page-size", _is_int), "cursor": ("--cursor", _TEXT)},
    "scan": {"mode": ("--regex", _one_of("literal", "regex")), "case": ("--case", _STR), "whole_word": ("--word", _BOOL),
             "roots": ("--roots", _CSV), "path_prefix": ("--path-prefix", _STR), "name_glob": ("--glob", _STR),
             "context_lines": ("--context", _is_int), "max_hits_per_file": ("--max-per-file", _is_int),
             "page_size": ("--page-size", _is_int), "cursor": ("--cursor", _TEXT), "time_budget_ms": ("--time-ms", _is_int)},
    "outline": {}, "profile": {},
    "read_span": {"context_lines": ("--context", _is_int)},
    "list_files": {"root_id": ("--root", _STR), "path_prefix": ("--prefix", _STR), "status": ("--status", _STR),
                   "page_size": ("--page-size", _is_int), "cursor": ("--cursor", _TEXT)},
    "roots": {},
    "folder_profile": {"roots": ("--roots", _CSV), "path_prefix": ("--prefix", _STR)},
}


def has_nul(value) -> bool:
    return isinstance(value, str) and "\x00" in value


def has_bytes(args: dict) -> bool:
    return any(isinstance(v, dict) and "$bytes" in v for v in args.values())


def length_of(value) -> int:
    if isinstance(value, dict) and "$repeat" in value:
        return len(value["$repeat"][0].encode("utf-8")) * value["$repeat"][1]
    return len(value.encode("utf-8")) if isinstance(value, str) else 0


def carries(door: str, request: dict) -> bool:
    """Whether `door` can say `request` with nothing left out."""
    op, args = request["op"], request.get("args", {})
    if op == "raw":
        return door in ("serve", "mcp")
    if op == "unknown_operation":
        return door in ("serve", "mcp", "cli")
    if op in ("free", "last_error"):
        return door == "c"
    if door == "serve":
        return op in SERVE_OPS or op == "open"
    if door == "mcp":
        return op in MCP_OPS or op in ("open", "version")
    if door in ("c", "dart") and "query_vector" in args and not _numbers(args["query_vector"]):
        return False  # a vector of numbers is the only one their types hold
    if door == "c":
        if op not in C_FUNCTION:  # free and last_error are answered above
            return False
        if op == "search_knowledge":
            # ss_query takes the text as a C string and `top_k` as a size.
            query = args.get("query")
            return "query" in args and (_STR(query) or has_bytes(args)) and not has_nul(query) \
                and "top_k" in args and _is_int(args["top_k"]) and args["top_k"] >= 0
        if op in ("index_status", "version", "close", "open"):
            return not args
        return True
    if door == "dart":
        if op not in DART_ARGS or has_bytes(args):
            return False
        allowed = DART_ARGS[op]
        if allowed is None:
            return True
        if any(name not in allowed or not allowed[name](value) for name, value in args.items()):
            return False
        return all(name in args for name in DART_REQUIRED.get(op, ()))
    assert door == "cli", door
    if op == "open":
        return True
    if op == "apply_changes":
        return True
    if op in ("index_folder", "import_json"):
        allowed = {"folder": _STR, "payload": lambda v: True}
        return all(name in allowed for name in args)
    if op not in CLI_FLAGS:
        return False
    positional = CLI_POSITIONAL.get(op, ())
    flags = CLI_FLAGS[op]
    if op == "folder_profile" and "roots" in args and not args["roots"]:
        return False
    for name, value in args.items():
        if name in positional:
            if has_nul(value) or length_of(value) > 100_000:
                return False  # an argument of a process holds no NUL; the system bounds its length
            if name in ("start_line", "end_line"):
                if not _is_int(value):
                    return False
            elif not (_TEXT(value) or (isinstance(value, dict) and "$bytes" in value)):
                return False
        elif name not in flags or not flags[name][1](value):
            return False
    # positionals stand in order, and a flag would be read as a missing one:
    # none may be missing before one that is given, or beside a flag
    present = [name in args for name in positional]
    if not all(present) and any(name not in positional for name in args):
        return False
    return present == sorted(present, reverse=True)


def load_requests(path: Path) -> list[dict]:
    requests = [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line.strip()]
    ids = [r["id"] for r in requests]
    if len(set(ids)) != len(ids):
        raise Incomplete("the request file repeats an id")
    return requests


# ------------------------------------------------------------- arguments ----


def expand(value, context: dict):
    """The request's placeholders, filled in (`$bytes` stays bytes)."""
    if isinstance(value, dict):
        if "$repeat" in value:
            return value["$repeat"][0] * value["$repeat"][1]
        if "$bytes" in value:
            return bytes.fromhex(value["$bytes"])
        if "$chunk" in value:
            return context["chunk"][value["$chunk"]]
        if "$cursor" in value:
            return context["cursor"][value["$cursor"]]
        return {k: expand(v, context) for k, v in value.items()}
    if isinstance(value, list):
        return [expand(v, context) for v in value]
    return value


def json_bytes(value) -> bytes:
    """`value` as one line of JSON; a bytes value is written as it is inside
    a string (so invalid UTF-8 reaches the server)."""
    held: list[bytes] = []

    def mark(v):
        if isinstance(v, bytes):
            held.append(v)
            return f"@@bytes{len(held) - 1}@@"
        if isinstance(v, dict):
            return {k: mark(x) for k, x in v.items()}
        if isinstance(v, list):
            return [mark(x) for x in v]
        return v

    text = json.dumps(mark(value), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    for n, raw in enumerate(held):
        text = text.replace(f"@@bytes{n}@@".encode(), raw)
    return text


# ---------------------------------------------------------------- serve, mcp ----


def rpc_line(door: str, n: int, request: dict, args: dict) -> bytes:
    op = request["op"]
    if op == "raw":
        return args["line"].encode("utf-8")
    name = "no_such_operation" if op == "unknown_operation" else op
    if door == "serve":
        return json_bytes({"jsonrpc": "2.0", "id": n, "method": name, "params": args})
    return json_bytes({"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": name, "arguments": args}})


INITIALIZE = json_bytes({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
    "protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "cross-door", "version": "0"}}})


def session(argv: list[str], lines: list[bytes], logs: list, label: str) -> list[bytes]:
    """One server process: a line in, a line out."""
    done = subprocess.run(argv, input=b"".join(x + b"\n" for x in lines), capture_output=True, timeout=600)
    logs.append((label, done.stderr))
    out = done.stdout.split(b"\n")
    if out and out[-1] == b"":
        out.pop()
    if len(out) != len(lines):
        raise Incomplete(f"{label}: {len(out)} answers to {len(lines)} lines (exit {done.returncode})")
    return out


def http_answers(searchd: str, index: Path, lines: list[bytes], logs: list) -> list[bytes]:
    """The same lines over `serve --http`, on the loopback address."""
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    server = subprocess.Popen([searchd, "serve", str(index), "--http", f"127.0.0.1:{port}"],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        first = server.stderr.readline()  # blocks until the server listens, or ends
        if b"serving http" not in first:
            raise Incomplete("serve --http did not start")
        answers = []
        for line in lines:
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=600)
            connection.request("POST", "/", body=line)
            answers.append(connection.getresponse().read().rstrip(b"\n"))
            connection.close()
    finally:
        server.terminate()
        _, rest = server.communicate(timeout=60)
        logs.append(("serve --http", rest or b""))
    return answers


# ------------------------------------------------------------------- the C door ----


def c_driver(lib_path: str, job_path: str) -> int:
    """Run in a process of its own: each job of the file through the shared
    library, one JSON line `{id, ok, text}` on standard output."""
    lib = ctypes.CDLL(lib_path)
    for name in ("ss_open",):
        getattr(lib, name).argtypes = [ctypes.c_char_p]
        getattr(lib, name).restype = ctypes.c_void_p
    lib.ss_close.argtypes = [ctypes.c_void_p]
    lib.ss_free.argtypes = [ctypes.c_void_p]
    lib.ss_last_error.restype = ctypes.c_char_p
    lib.ss_version.restype = ctypes.c_char_p
    lib.ss_query.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_char_p]
    lib.ss_query.restype = ctypes.c_void_p
    for name in ("ss_evidence", "ss_find", "ss_scan", "ss_outline", "ss_read_span", "ss_profile", "ss_folder_profile",
                 "ss_list_files", "ss_roots"):
        getattr(lib, name).argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        getattr(lib, name).restype = ctypes.c_void_p
    lib.ss_status.argtypes = [ctypes.c_void_p]
    lib.ss_status.restype = ctypes.c_void_p
    lib.ss_apply_changes.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
    lib.ss_apply_changes.restype = ctypes.c_void_p
    lib.ss_index_folder.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
    lib.ss_index_folder.restype = ctypes.c_void_p
    lib.ss_import_json.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
    lib.ss_import_json.restype = ctypes.c_int64
    handles: dict[str, int] = {}

    def error() -> str:
        return lib.ss_last_error().decode("utf-8", "backslashreplace")

    def take(pointer):
        if not pointer:
            return False, error()
        text = ctypes.string_at(pointer).decode("utf-8", "backslashreplace")
        lib.ss_free(pointer)
        return True, text

    for job in json.loads(Path(job_path).read_text(encoding="utf-8")):
        op, args = job["op"], job["args"]
        if "query_bytes" in job:
            args["query"] = base64.b64decode(job["query_bytes"])
        returned = None
        if op == "free":
            lib.ss_free(None)
            ok, text = True, "null"
        elif op == "last_error":
            ok, text = True, json.dumps({"last_error": error()})
        elif op == "version":
            ok, text = True, json.dumps({"version": lib.ss_version().decode()})
        elif op in ("apply_changes", "index_folder", "import_json"):
            out = job["dir"].encode()
            if op == "apply_changes":
                ok, text = take(lib.ss_apply_changes(out, json.dumps(args, ensure_ascii=False).encode(), None))
            elif op == "index_folder":
                options = {k: v for k, v in args.items() if k != "folder"}
                ok, text = take(lib.ss_index_folder(out, args["folder"].encode(), json.dumps(options).encode()))
            else:
                data = json.dumps(args["payload"], ensure_ascii=False).encode()
                generation = lib.ss_import_json(out, data, len(data))
                ok, text = (True, json.dumps({"generation": generation})) if generation >= 0 else (False, error())
                returned = None if generation >= 0 else generation
        else:
            if job["dir"] not in handles:
                handles[job["dir"]] = lib.ss_open(job["dir"].encode())
            handle = handles[job["dir"]]
            if not handle:
                ok, text = False, error()
            elif op == "open":
                ok, text = True, "null"
            elif op == "close":
                lib.ss_close(handle)
                handles[job["dir"]] = None
                del handles[job["dir"]]
                ok, text = True, "null"
            elif op == "index_status":
                ok, text = take(lib.ss_status(handle))
            elif op == "search_knowledge":
                query = args["query"]
                query = query if isinstance(query, bytes) else query.encode("utf-8")
                vector = args.get("query_vector")
                array = (ctypes.c_float * len(vector))(*vector) if vector else None
                options = {k: v for k, v in args.items() if k not in ("query", "top_k", "query_vector")}
                ok, text = take(lib.ss_query(handle, query, array, len(vector or []), args["top_k"],
                                             json.dumps(options, ensure_ascii=False).encode() if options else None))
            else:
                if op == "read_chunk":
                    args = {("ids" if k == "chunk_id" else k): ([v] if k == "chunk_id" else v) for k, v in args.items()}
                ok, text = take(getattr(lib, C_FUNCTION[op])(handle, json.dumps(args, ensure_ascii=False).encode()))
        answer = {"id": job["id"], "ok": ok, "text": text}
        if returned is not None:
            answer["returned"] = returned
        print(json.dumps(answer), flush=True)
    for handle in handles.values():
        if handle:
            lib.ss_close(handle)
    return 0


def child(argv: list[str], logs: list, label: str, timeout: int = 900, **more) -> bytes:
    done = subprocess.run(argv, capture_output=True, stdin=subprocess.DEVNULL, timeout=timeout, **more)
    logs.append((label, done.stderr))
    if done.returncode != 0:
        raise Incomplete(f"{label} ended with {done.returncode}: {done.stderr.decode('utf-8', 'replace')[-600:]}")
    return done.stdout


# ---------------------------------------------------------------- the Dart door ----


def dart_project(dart: str, work: Path, logs: list) -> Path:
    """A copy of the package's `lib` and the program, resolved offline, so that
    nothing is written in the repository."""
    target = work / "dartpkg"
    shutil.copytree(PACKAGE / "lib", target / "lib")
    (target / "tool").mkdir(parents=True)
    shutil.copy(PACKAGE / "tool" / "cross_door.dart", target / "tool" / "cross_door.dart")
    spec = (PACKAGE / "pubspec.yaml").read_text(encoding="utf-8").split("\ndev_dependencies:")[0]
    (target / "pubspec.yaml").write_text(spec + "\n", encoding="utf-8")
    child([dart, "--suppress-analytics", "pub", "get", "--offline"], logs, "dart pub get", cwd=target)
    return target


# --------------------------------------------------------------- the wrapping ----


class Num:
    """A JSON number with the text it was written as."""

    __slots__ = ("text",)

    def __init__(self, text: str) -> None:
        self.text = text

    def is_int(self) -> bool:
        return not any(c in self.text for c in ".eE")

    def value(self):
        return int(self.text) if self.is_int() else float(self.text)

    def __repr__(self) -> str:
        return self.text


class Duplicate(ValueError):
    pass


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise Duplicate(key)
        out[key] = value
    return out


def parse(text: str):
    return json.loads(text, parse_float=Num, parse_int=Num, object_pairs_hook=_pairs)


def parsed(text: str):
    """A door's answer, or what it wrote when that is not JSON (or repeats a
    member): a difference, never the end of the run."""
    try:
        return parse(text)
    except ValueError as problem:
        return {"not_json": text, "why": type(problem).__name__}


CODES = {"SS_ERR_INVALID_ARGUMENT": "invalid_argument", "SS_ERR_NOT_FOUND": "not_found", "SS_ERR_CAPACITY": "capacity",
         -32602: "invalid_argument", -32004: "not_found", -32005: "capacity"}
PREFIX = "Invalid params: "
C_ERROR = re.compile(r"^(ss_[a-z_]+): (SS_ERR_[A-Z_]+): (.*)$", re.S)
# `search_simpli.h`'s numbers, for the one function that answers with one.
C_NUMBERS = {-1: "invalid_argument", -2: "io", -3: "corrupt_snapshot", -4: "capacity", -5: "out_of_memory",
             -6: "not_found", -7: "internal"}
UNREAD = object()  # the id of a line a server cannot read
MISSING = object()  # the side of a difference that has no such member
CLI_ERROR = re.compile(r"^searchd: (SS_ERR_[A-Z_]+): ([^\n]*)\n$")
# An error that left `main`, followed by nothing but Zig's error return trace:
# for each frame a location line with an address, then its source and a caret.
CLI_TRACE = re.compile(r"(error: \w+\n)(?:[^\n]*:(?:\d+|\?):(?:\d+|\?): 0x[0-9a-f]+ in [^\n]*\n(?:[^\n]*\n[ \t]*\^\n)?)+")

RULES = (
    ("envelope", "serve, mcp: a JSON-RPC response with exactly jsonrpc \"2.0\", the id sent and `result` (or `error`) is that member. "
                 "The id and version are the transport's; another id, or another member, is compared. The id null of an error "
                 "is the transport's only where the line sent cannot be read (not UTF-8, not JSON, or too long)."),
    ("mcp-content", "mcp: a tool result with `isError` false whose one `content` block is text holding the same JSON as "
                    "`structuredContent` is `structuredContent`. If the two differ, the whole result is compared."),
    ("mcp-refusal", "mcp: a tool result with `isError` true and one text block holding an error object is that error."),
    ("error-code", "errors: SS_ERR_INVALID_ARGUMENT, NOT_FOUND and CAPACITY (c, dart, cli) and -32602, -32004, -32005 (serve, mcp) "
                   "are one code (ops.Code writes both). Any other code is compared as it is; a message with no code has none."),
    ("invalid-params", "serve and mcp, and no other door, write \"Invalid params: \" before the message of an invalid_argument "
                       "error; the words are taken off. Such an error of serve or mcp without them has a member `server_prefix`, "
                       "and is a difference of that door (`error.server_prefix`) whether or not another door has the words."),
    ("c-error", "c, dart: \"ss_<function>: SS_ERR_X: <message>\", with the function that was called (ss_open only for the "
                "request `open`), is the error X with that message. A message of another form, or with another function's "
                "name, is kept whole."),
    ("cli-error", "cli: exit 1, nothing on standard output and the one line \"searchd: SS_ERR_X: <message>\" is the error X. Any other "
                  "failure is its standard error, whole, and any standard output beside it (`cli_stdout`)."),
    ("cli-trace", "cli: under \"error: <Name>\", the error return trace that a build with safety checks writes (the frames' "
                  "paths, addresses and source lines; nothing else) is not part of the message. A shipped build writes none."),
    ("cli-exit", "cli: with exit 0, standard output is the answer; the exit status and the final line break are not compared. "
                 "Standard error, when not empty, is compared as a member `cli_stderr`."),
    ("c-batch-of-one", "c, dart, read_chunk only: ss_evidence takes a list of ids and answers a list in the same order; asked for "
                       "one id, a list of exactly one entry is that entry."),
    ("dart-object", "dart: what the package's public class gives back: its `json` where it keeps one, else its `toJson()`."),
    ("int-generation", "c, dart, import_json: the returned generation number is {\"generation\": N}. A negative number from C is "
                       "the error of its class in search_simpli.h, with ss_last_error's text; it is shown and kept in --answers."),
    ("cli-results", "cli, search_knowledge by content: only the names the command asked writes are moved. `evidence`: its list "
                    "`evidence` is the other doors' `results`; in an entry `path`, `start_line`, `end_line` are those of "
                    "`citation`, `fused_score` is `score` and `lexical_score` is `ranking.lexical.score`. `query`: in an entry "
                    "of `results` the first three. A name the command does not write and another door has (`results`, `score`, "
                    "`citation`, `ranking` of `evidence`; `citation`, `ranking` of `query`) is kept apart as `cli:<name>`, and "
                    "so differs. Under `filename` and `both` both commands write the other doors' names and nothing is moved."),
    ("mcp-version", "mcp, version: `serverInfo.version` of `initialize` is {\"version\": v}; the rest of `initialize` is not compared."),
    ("open", "open: an index that opens is null (the handle, or a server that ends cleanly on no input); else the error."),
    ("as-values", "answers are compared as JSON values: member order, white space and string escapes are not compared. A number "
                  "is the same integer, or the same double bit for bit; another spelling of it is noted below (not for dart, "
                  "whose program writes the numbers anew). A repeated member name is a difference."),
    ("duration", "apply_changes: the top-level member `ms` is the time the run took; it must be there and be a number, "
                 "its value is not compared."),
    ("work-folder", "every door: the run's own folder, in any message, is written <work>."),
)


NOT_COMPARED = (
    ("exit-status", "cli: the exit status of a failure (no other door has one; --answers keeps it)."),
    ("standard-error", "serve, mcp, c, dart: standard error is a process's, not a request's; it is only searched for the words "
                       "of the questions."),
    ("http-status", "serve --http: the HTTP status; only the body is held to standard input's answer."),
    ("member-order", "every door: the order of an object's members (search_simpli.h promises the same bytes for the 2.0.0 reads)."),
    ("dart-typed-members", "dart, find, scan, outline, read_span, list_files, roots, profile, folder_profile: the public "
                           "classes' typed members; only their `json` map is compared."),
)


def error_value(code, message: str) -> dict:
    return {"error": {"code": CODES.get(code, code), "message": message}}


def sent_id(line: bytes):
    """The id of a line as sent, or UNREAD."""
    if len(line) >= 8 * 1024 * 1024:
        return UNREAD
    try:
        doc = json.loads(line.decode("utf-8"))
    except ValueError:
        return UNREAD
    return doc.get("id") if isinstance(doc, dict) else UNREAD


def rpc_value(door: str, line: bytes, sent) -> object:
    """A server's line without its wrapping (rules envelope, mcp-*, error-code,
    invalid-params)."""
    text = line.decode("utf-8", "backslashreplace")
    doc = parsed(text)
    if not isinstance(doc, dict) or set(doc) not in ({"jsonrpc", "id", "result"}, {"jsonrpc", "id", "error"}) \
            or doc["jsonrpc"] != "2.0":
        return doc
    got = doc["id"]
    unread = sent is UNREAD and got is None and "error" in doc
    if not (unread or (isinstance(got, Num) and got.text == str(sent))):
        return doc

    def unwrap_error(error):
        if not (isinstance(error, dict) and set(error) == {"code", "message"} and isinstance(error["code"], Num)):
            return {"error": error}
        code, message = error["code"].value(), error["message"]
        if CODES.get(code) != "invalid_argument":
            return error_value(code, message)
        if message.startswith(PREFIX):
            return error_value(code, message[len(PREFIX):])
        value = error_value(code, message)
        value["error"]["server_prefix"] = "absent"
        return value

    if "error" in doc:
        return unwrap_error(doc["error"])
    result = doc["result"]
    if door != "mcp" or not isinstance(result, dict):
        return result
    content = result.get("content")
    one_text = isinstance(content, list) and len(content) == 1 and isinstance(content[0], dict) \
        and set(content[0]) == {"type", "text"} and content[0]["type"] == "text"
    if one_text and set(result) == {"content", "structuredContent", "isError"} and result["isError"] is False:
        try:
            if same(parse(content[0]["text"]), result["structuredContent"]):
                return result["structuredContent"]
        except ValueError:
            pass
    if one_text and set(result) == {"content", "isError"} and result["isError"] is True:
        try:
            return unwrap_error(parse(content[0]["text"]))
        except ValueError:
            pass
    return result


def library_value(door: str, op: str, ok: bool, text: str, returned: int | None = None) -> object:
    """c and dart: rules c-error, c-batch-of-one, int-generation."""
    if not ok:
        if returned is not None:
            return {"error": {"code": C_NUMBERS.get(returned, str(returned)), "message": text}}
        found = C_ERROR.match(text)
        if found and found.group(1) == C_FUNCTION.get(op):
            return error_value(found.group(2), found.group(3))
        return {"error": {"code": None, "message": text}}
    value = parsed(text)
    if op == "read_chunk" and isinstance(value, list) and len(value) == 1:
        return value[0]
    return value


def cli_value(raw: bytes) -> object:
    """cli: `compare_answers.run`'s bytes (rules cli-error, cli-exit)."""
    stdout, _, rest = raw.partition(b"\n--stderr--\n")
    stderr, _, status = rest.rpartition(b"\n--exit ")
    out, err, code = stdout.decode("utf-8", "backslashreplace"), stderr.decode("utf-8", "backslashreplace"), int(status)
    traced = CLI_TRACE.fullmatch(err)
    if traced and code == 1:
        err = traced.group(1)
    found = CLI_ERROR.match(err)
    if code == 1 and not out and found:
        return error_value(found.group(1), found.group(2))
    if code != 0:
        failure = {"code": None, "message": err or out}
        if err and out:
            failure["cli_stdout"] = out
        return {"error": failure}
    try:
        value = parse(out)
    except ValueError:
        value = {"cli_stdout": out}  # not JSON: kept whole, and so a difference
    if err:
        value = {**value, "cli_stderr": err} if isinstance(value, dict) else {"value": value, "cli_stderr": err}
    return value


def replace_work(value, work: str):
    if isinstance(value, str):
        return value.replace(work, "<work>")
    if isinstance(value, dict):
        return {k: replace_work(v, work) for k, v in value.items()}
    if isinstance(value, list):
        return [replace_work(v, work) for v in value]
    return value


def cli_results(op: str, value, command: str = "evidence", field: str = "content"):
    """Rule cli-results: `command` is the one asked, `field` its search field."""
    if op != "search_knowledge" or field != "content" or not isinstance(value, dict):
        return value
    by_evidence = command == "evidence"
    listed = "evidence" if by_evidence else "results"
    foreign = ("score", "citation", "ranking") if by_evidence else ("citation", "ranking")

    def entry(item):
        if not isinstance(item, dict):
            return item
        item = {(f"cli:{k}" if k in foreign else k): v for k, v in item.items()}
        citation = {k: item.pop(k) for k in ("path", "start_line", "end_line") if k in item}
        if citation:
            item["citation"] = citation
        if by_evidence and "fused_score" in item:
            item["score"] = item.pop("fused_score")
        if by_evidence and "lexical_score" in item:
            item["ranking"] = {"lexical": {"score": item.pop("lexical_score")}}
        return item

    if by_evidence and "results" in value:
        value = {("cli:results" if k == "results" else k): v for k, v in value.items()}
    if not isinstance(value.get(listed), list):
        return value
    return {("results" if k == listed else k): ([entry(x) for x in v] if k == listed else v) for k, v in value.items()}


def without_duration(op: str, value):
    """Rule duration."""
    if op == "apply_changes" and isinstance(value, dict) and isinstance(value.get("ms"), Num):
        return {**value, "ms": "<duration>"}
    return value


def plain(value):
    """An answer as plain JSON, for `--answers`."""
    if isinstance(value, Num):
        return value.value()
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return value


# -------------------------------------------------------------- the comparison ----


def walk(base, other, path: str = "") -> list[tuple]:
    """`(member, kind, detail, base value, other value)` of each place where
    `other` is not `base`: kind `absent` (other lacks it), `extra`, `type`,
    `value` or `length`. A side with no such member is MISSING."""
    here = path or "(answer)"
    if isinstance(base, Num) and isinstance(other, Num):
        a, b = base.value(), other.value()
        if base.is_int() and other.is_int():
            equal = a == b
        else:
            equal = struct.pack("<d", a) == struct.pack("<d", b)
        return [] if equal else [(here, "value", f"{short(base)} / {short(other)}", base, other)]
    if type(base) is not type(other):
        return [(here, "type", f"{short(base)} / {short(other)}", base, other)]
    if isinstance(base, dict):
        out = []
        for key in base:
            if key not in other:
                out.append((f"{path}.{key}" if path else key, "absent", short(base[key]), base[key], MISSING))
        for key in other:
            if key not in base:
                out.append((f"{path}.{key}" if path else key, "extra", short(other[key]), MISSING, other[key]))
            else:
                out += walk(base[key], other[key], f"{path}.{key}" if path else key)
        return out
    if isinstance(base, list):
        out = []
        if len(base) != len(other):
            out.append((here, "length", f"{len(base)} / {len(other)}", base, other))
        for n, (a, b) in enumerate(zip(base, other)):
            out += walk(a, b, f"{path}[{n}]")
        return out
    return [] if base == other else [(here, "value", f"{short(base)} / {short(other)}", base, other)]


def differences(base, other, path: str = "") -> list[tuple[str, str, str]]:
    """`(member, kind, detail)` of each of `walk`'s places."""
    return [place[:3] for place in walk(base, other, path)]


def same(a, b) -> bool:
    return not differences(a, b)


def spellings(base, other, path: str = "") -> list[tuple[str, str, str]]:
    """Numbers of equal value written differently."""
    if isinstance(base, Num) and isinstance(other, Num):
        return [] if base.text == other.text or differences(base, other) else [(path, base.text, other.text)]
    if isinstance(base, dict) and isinstance(other, dict):
        return [x for k in base if k in other for x in spellings(base[k], other[k], f"{path}.{k}" if path else k)]
    if isinstance(base, list) and isinstance(other, list):
        return [x for n, (a, b) in enumerate(zip(base, other)) for x in spellings(a, b, f"{path}[{n}]")]
    return []


def short(value, limit: int = 90) -> str:
    text = repr(value)
    return text if len(text) <= limit else text[:limit] + f"...({len(text)})"


def compare_request(answers: dict[str, object]) -> tuple[str, dict[str, list]]:
    """The base door (serve, else c, else the first) and, for each door with a
    difference, its places (`walk`'s). A server's error without the words of
    rule invalid-params is that door's difference, the base's too."""
    base = next(d for d in ("serve", "c", "mcp", "dart", "cli") if d in answers)
    unmarked, marked = {}, set()
    for door, value in answers.items():
        if door in ("serve", "mcp") and isinstance(value, dict) and isinstance(value.get("error"), dict) \
                and "server_prefix" in value["error"]:
            marked.add(door)
            value = {"error": {k: v for k, v in value["error"].items() if k != "server_prefix"}}
        unmarked[door] = value
    out = {}
    for door in DOORS:
        if door not in answers:
            continue
        found = walk(unmarked[base], unmarked[door]) if door != base else []
        if door in marked:
            found.append(("error.server_prefix", "absent", short(PREFIX), PREFIX, MISSING))
        if found:
            out[door] = found
    return base, out


# ------------------------------------------------------ the known differences ----

SIDE_LIMIT = 80

# What no list of differences between doors can show; printed with `--known`.
KNOWN_LIMITS = (
    "a fault alike behind every door is not a difference between doors and moves nothing here",
    "a step which moves code behind all doors at once is judged by two --answers files, one from before and one from after",
)


def side(value) -> str:
    """One side of a difference, the same on every run: its JSON with sorted
    members, or, when long, a digest of it; a list says its length first."""
    text = json.dumps(plain(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    if len(text) > SIDE_LIMIT:
        text = "sha256:" + hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:16]
    return f"{len(value)} items {text}" if isinstance(value, list) else text


def known_entries(request_id: str, base: str, found: dict[str, list]) -> list[dict]:
    """The entries of one request: one for each place where a door differs."""
    out = []
    for door, places in found.items():
        for path, kind, _, first, second in places:
            entry = {"request": request_id, "door": door, "against": base, "path": path, "kind": kind}
            if first is not MISSING:
                entry["base"] = side(first)
            if second is not MISSING:
                entry["found"] = side(second)
            out.append(entry)
    return out


def entry_order(entry: dict) -> tuple:
    return entry["request"], DOORS.index(entry["door"]), entry["path"], entry["kind"]


def entry_key(entry: dict) -> str:
    return json.dumps(entry, ensure_ascii=False, sort_keys=True)


def entry_line(entry: dict) -> str:
    sides = " / ".join(f"{name} {entry[name]}" for name in ("base", "found") if name in entry)
    return f"  {entry['request']} {entry['door']} against {entry['against']} {entry['path']}: {entry['kind']}: {sides}"


def load_known(path: Path) -> list[dict]:
    try:
        entries = [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line.strip()]
        for entry in entries:
            entry_order(entry), entry["against"], entry["kind"]
    except (ValueError, KeyError, TypeError) as problem:
        raise Incomplete(f"the list of known differences cannot be read ({type(problem).__name__})") from None
    return entries


def compare_known(known: list[dict], current: list[dict], doors: list[str], run_ids: set | None):
    """`(new, gone, standing, left out by door, left out by --only)`. An entry
    of the list is compared only if its door and the door it is told against
    ran, and (`run_ids` given: `--only`) its request was asked."""
    by_door: dict[str, int] = {}
    unasked = 0
    compared = []
    for entry in known:
        absent = [d for d in (entry["door"], entry["against"]) if d not in doors]
        if absent:
            by_door[absent[0]] = by_door.get(absent[0], 0) + 1
        elif run_ids is not None and entry["request"] not in run_ids:
            unasked += 1
        else:
            compared.append(entry)
    listed = {entry_key(e) for e in compared}
    now = {entry_key(e) for e in current}
    new = [e for e in current if entry_key(e) not in listed]
    gone = [e for e in compared if entry_key(e) not in now]
    standing = [e for e in compared if entry_key(e) in now]
    return new, gone, standing, by_door, unasked


# ------------------------------------------------------------------- the run ----

WRITES = ("apply_changes", "index_folder", "import_json")


def question_words(requests: list[dict], context: dict) -> list[str]:
    """The words of the questions and patterns, four characters or more, that
    are not also words of the engine's own messages."""
    words = set()
    for request in requests:
        for name in ("query", "pattern"):
            value = request.get("args", {}).get(name)
            if isinstance(value, str) or (isinstance(value, dict) and "$repeat" in value):
                for word in re.findall(r"\w{4,}", expand(value, context)[:2000]):
                    if word.lower() not in ("search", "with", "text"):
                        words.add(word)
    return sorted(words)


def run_all(args, requests: list[dict], work: Path, out) -> int:
    searchd = str(Path(args.searchd).resolve())
    logs: list[tuple[str, bytes]] = []
    made = make_folders(work, searchd)
    lib = str(Path(args.lib).resolve()) if args.lib else None
    doors = [d for d in DOORS if not (d == "c" and not lib) and not (d == "dart" and not (lib and args.dart))]
    for door in DOORS:
        if door not in doors:
            why = "no --lib" if not lib else "no --dart"
            print(f"LEFT OUT: the {door} door ({why})", file=out)

    # placeholders: chunk ids and cursors, asked of `serve`
    context: dict = {"chunk": {}, "cursor": {}}

    def ask(method: str, params: dict, *members):
        """The text at `members` of the result; an answer without it ends the run."""
        line = session([searchd, "serve", str(made["main"])],
                       [json_bytes({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})], logs, "setup")[0]
        members = ("result", *members)
        try:
            value = json.loads(line)
            for member in members:
                value = value[member]
            if not isinstance(value, str):
                raise TypeError
        except (ValueError, KeyError, IndexError, TypeError):
            raise Incomplete(f"the setup question {method} {json.dumps(params)}: the serve door's answer holds no "
                             f"{'.'.join(map(str, members))}") from None
        return value

    context["chunk"]["open"] = ask("find", {"query": "tarnish"}, "hits", 0, "chunk_id")
    context["chunk"]["kept"] = ask("find", {"query": "tarnoz", "principal_labels": ["keepers"]}, "hits", 0, "chunk_id")
    context["cursor"]["find"] = ask("find", {"query": "harbor", "page_size": 1}, "next_cursor")
    context["cursor"]["scan"] = ask("scan", {"pattern": "harbor", "page_size": 1}, "next_cursor")
    context["cursor"]["list"] = ask("list_files", {"page_size": 2}, "next_cursor")

    def arguments(request: dict) -> dict:
        values = expand(request.get("args", {}), context)
        if request["op"] == "index_folder":
            folder = values.get("folder", "shelf")
            values = {**values, "folder": str(made["folder"] if folder == "shelf" else work / folder)}
        if request["op"] == "import_json":
            values = {**values, "payload": values.get("payload", IMPORT_PAYLOAD)}
        return values

    write_dirs: dict[tuple[str, str], Path] = {}

    def index_of(request: dict, door: str) -> Path:
        """The index a door is asked over; a write gets a folder of its own."""
        if request["op"] in WRITES:
            key = (request["id"], door)
            if key not in write_dirs:
                target = work / "writes" / f"{request['id']}-{door}"
                if request["op"] == "apply_changes":
                    shutil.copytree(made["main"], target)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                write_dirs[key] = target
            return write_dirs[key]
        return made[request.get("index", "main")]

    chosen = {door: [r for r in requests if door in doors and door in r["doors"] and carries(door, r)] for door in DOORS}
    answers: dict[str, dict[str, object]] = {r["id"]: {} for r in requests}
    http_differs: list[str] = []
    returned: dict[str, int] = {}  # c: a negative number a function answered with
    exits: dict[str, int] = {}  # cli: each exit status

    # serve and mcp: one process an index for the reads, one for each write
    for door in ("serve", "mcp"):
        groups: dict[tuple[str, bool], list[dict]] = {}
        for r in chosen[door]:
            if r["op"] in ("open", "version"):
                continue
            key = (str(index_of(r, door)), r["op"] in WRITES)
            groups.setdefault(key, []).append(r)
        for (index, writes), group in groups.items():
            argv = [searchd, door, index, *(["--allow-write"] if writes else [])]
            lines = [rpc_line(door, n, r, arguments(r)) for n, r in enumerate(group, 1)]
            head = [INITIALIZE] if door == "mcp" else []
            got = session(argv, head + lines, logs, door)[len(head):]
            for n, (r, line) in enumerate(zip(group, got), 1):
                answers[r["id"]][door] = rpc_value(door, line, sent_id(lines[n - 1]))
            if door == "serve" and not writes:
                for r, line, over in zip(group, got, http_answers(searchd, Path(index), lines, logs)):
                    if line != over:
                        http_differs.append(r["id"])
        for r in chosen[door]:
            if r["op"] == "open":
                done = subprocess.run([searchd, door, str(made[r.get("index", "main")])], stdin=subprocess.DEVNULL,
                                      capture_output=True, timeout=300)
                logs.append((door, done.stderr if done.returncode == 0 else b""))
                answers[r["id"]][door] = None if done.returncode == 0 else \
                    {"error": {"code": None, "message": done.stderr.decode("utf-8", "backslashreplace")}}
            elif r["op"] == "version":
                line = session([searchd, "mcp", str(made["main"])], [INITIALIZE], logs, "mcp")[0]
                answers[r["id"]][door] = {"version": parse(line.decode())["result"]["serverInfo"]["version"]}

    # c and dart: a job file each
    def jobs(door: str) -> list[dict]:
        out_jobs = []
        for r in chosen[door]:
            values = arguments(r)
            job = {"id": r["id"], "op": r["op"], "dir": str(index_of(r, door)), "args": values}
            if isinstance(values.get("query"), bytes):
                job["query_bytes"] = base64.b64encode(values.pop("query")).decode()
                values["query"] = ""
            out_jobs.append(job)
        return out_jobs

    def library_door(door: str, argv: list[str], **more) -> None:
        job_file = work / f"jobs-{door}.json"
        job_file.write_text(json.dumps(jobs(door)), encoding="utf-8")
        got = child([*argv, str(job_file)], logs, door, **more)
        lines = [json.loads(x) for x in got.decode("utf-8").split("\n") if x.startswith("{\"")]
        by_id = {x["id"]: x for x in lines}
        for r in chosen[door]:
            if r["id"] not in by_id:
                raise Incomplete(f"{door}: no answer to {r['id']}")
            x = by_id[r["id"]]
            answers[r["id"]][door] = library_value(door, r["op"], x["ok"], x["text"], x.get("returned"))
            if "returned" in x:
                returned[r["id"]] = x["returned"]

    if "c" in doors:
        library_door("c", [sys.executable, "-I", str(Path(__file__).resolve()), "--c-driver", lib])
    if "dart" in doors:
        project = dart_project(args.dart, work, logs)
        library_door("dart", [args.dart, "--suppress-analytics", "run", "tool/cross_door.dart", lib], cwd=project)

    # the command line: one process a request
    for r in chosen["cli"]:
        values = arguments(r)
        argv = cli_argv(searchd, r, values, index_of(r, "cli"), work)
        raw = compare_answers.run(argv, timeout=300)
        value = cli_results(r["op"], cli_value(raw), r.get("cli", "evidence"),
                            r.get("args", {}).get("search_field", "content"))
        exits[r["id"]] = int(raw.rpartition(b"\n--exit ")[2])
        if r["op"] == "open" and not (isinstance(value, dict) and "error" in value):
            value = None
        answers[r["id"]]["cli"] = value
        if not (isinstance(value, dict) and "error" in value):
            logs.append(("cli", raw.partition(b"\n--stderr--\n")[2]))

    for r in requests:
        answers[r["id"]] = {d: without_duration(r["op"], replace_work(v, str(work))) for d, v in answers[r["id"]].items()}
    if args.answers:
        with open(args.answers, "x", encoding="utf-8") as record:
            for r in requests:
                line = {"id": r["id"], "answers": plain(answers[r["id"]])}
                if r["id"] in exits:
                    line["cli_exit"] = exits[r["id"]]
                if r["id"] in returned:
                    line["c_returned"] = returned[r["id"]]
                record.write(json.dumps(line, ensure_ascii=False) + "\n")
    return report(args, requests, doors, answers, logs, question_words(requests, context), http_differs, returned, out)


def cli_argv(searchd: str, request: dict, values: dict, index: Path, work: Path) -> list:
    op = request["op"]
    if op == "unknown_operation":
        return [searchd, "no_such_operation", str(index)]
    if op == "open":
        return [searchd, "query", str(index), "harbor"]
    if op == "apply_changes":
        changes = work / "writes" / f"{request['id']}-changes.json"
        changes.write_text(json.dumps(values, ensure_ascii=False), encoding="utf-8")
        return [searchd, "apply", str(index), "--changes", str(changes), "--json"]
    if op == "index_folder":
        return [searchd, "index", values["folder"], "--out", str(index)]
    if op == "import_json":
        payload = work / "writes" / f"{request['id']}-payload.json"
        payload.write_text(json.dumps(values["payload"], ensure_ascii=False), encoding="utf-8")
        return [searchd, "import-json", str(index), str(payload)]
    command = {"search_knowledge": request.get("cli", "evidence"), "read_span": "read-span", "list_files": "list-files",
               "folder_profile": "folder-profile"}.get(op, op)
    argv: list = [searchd, command, str(index)]
    for name in CLI_POSITIONAL.get(op, ()):
        if name in values:
            argv.append(values[name] if isinstance(values[name], bytes) else str(values[name]))
    for name, value in values.items():
        if name in CLI_POSITIONAL.get(op, ()):
            continue
        flag = CLI_FLAGS[op][name][0]
        if name == "retrieval_mode":
            continue  # the command line is lexical by itself
        if name == "mode" and op == "scan":
            argv += [flag] if value == "regex" else []
        elif name == "whole_word":
            argv += [flag] if value else []
        elif isinstance(value, list):
            argv += [flag, ",".join(value)]
        else:
            argv += [flag, str(value)]
    if not all(name in values for name in CLI_POSITIONAL.get(op, ())):
        return argv  # a missing positional: `--json` would be read as it
    return [*argv, "--json"]


def report(args, requests, doors, answers, logs, words, http_differs, returned, out) -> int:
    print("wrapping taken off (every rule):", file=out)
    for name, text in RULES:
        print(f"  {name}: {text}", file=out)
    print("not compared (every one):", file=out)
    for name, text in NOT_COMPARED:
        print(f"  {name}: {text}", file=out)
    print("differences are told against serve, or against c where serve does not carry the request "
          "(mcp where neither does)", file=out)
    equal = differing = none = single = 0
    summary: dict[tuple[str, str, str], list[str]] = {}
    spelled: dict[tuple[str, str, str], list[str]] = {}
    missing: dict[str, int] = {d: 0 for d in doors}
    current: list[dict] = []
    for r in requests:
        got = answers[r["id"]]
        not_said = [d for d in doors if d not in got]
        for d in not_said:
            missing[d] += 1
        tail = f"; not expressible: {', '.join(not_said)}" if not_said else ""
        if not got:
            none += 1
            print(f"{r['id']}: no door of this run can say it{tail}", file=out)
            continue
        base, found = compare_request(got)
        current += known_entries(r["id"], base, found)
        for door, value in got.items():
            if door not in (base, "dart"):
                for path, a, b in spellings(got[base], value):
                    spelled.setdefault((door, re.sub(r"\[\d+\]", "[*]", path), f"{base} {a} / {door} {b}"), []).append(r["id"])
        if len(got) == 1 and not found:
            single += 1
            print(f"{r['id']}: one door only ({base}), nothing to compare{tail}", file=out)
        elif not found:
            equal += 1
            print(f"{r['id']}: equal in all doors that carry it ({', '.join(got)}){tail}", file=out)
        else:
            differing += 1
            print(f"{r['id']}: DIFFERS from {base}: {', '.join(found)}{tail}", file=out)
            for door, places in found.items():
                places.sort(key=lambda p: p[1] in ("absent", "extra"))  # what is there and wrong, first
                for path, kind, detail, *_ in places[:6]:
                    print(f"    {door} {path}: {kind} {detail}", file=out)
                if len(places) > 6:
                    print(f"    {door}: {len(places) - 6} places more", file=out)
                for path, kind, *_ in places:
                    told = "by rule invalid-params" if door == base else f"against {base}"
                    summary.setdefault((door, re.sub(r"\[\d+\]", "[*]", path), f"{kind} ({told})"), []).append(r["id"])
        if r["id"] in returned:
            number = returned[r["id"]]
            print(f"    c returned {number} ({C_NUMBERS.get(number, 'no such number')})", file=out)
    print(f"\nrequests: {len(requests)}; equal: {equal}; differing: {differing}; one door only: {single}; "
          f"said by no door: {none}", file=out)
    print("not expressible, by door: " + ", ".join(f"{d} {n}" for d, n in missing.items()), file=out)
    print("\ndifferences by door and member (requests; examples):", file=out)
    for (door, path, kind), ids in sorted(summary.items()):
        unique = list(dict.fromkeys(ids))
        print(f"  {door:5s} {path}: {kind}: {len(unique)}; {', '.join(unique[:4])}", file=out)
    if not summary:
        print("  none", file=out)
    print("\nnumbers of one value written differently (not differences):", file=out)
    for (door, path, detail), ids in sorted(spelled.items()):
        print(f"  {door} {path}: {detail} ({len(set(ids))} requests)", file=out)
    if not spelled:
        print("  none", file=out)
    print(f"\nserve --http against serve over standard input, byte for byte: {len(http_differs)} lines differ"
          + (": " + ", ".join(http_differs) if http_differs else ""), file=out)
    leaks = []
    for label, text in logs:
        for word in words:
            if word.encode("utf-8") in text:
                leaks.append((label, word))
    print(f"words of the questions ({len(words)}) searched in what the doors write besides their answers "
          f"(standard error of each process of a successful request): {len(leaks)} found"
          + ("" if not leaks else ": " + ", ".join(sorted({f'{a} {b!r}' for a, b in leaks})[:10])), file=out)
    current.sort(key=entry_order)
    if args.write_known:
        with open(args.write_known, "x", encoding="utf-8") as record:
            record.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in current)
        print(f"known differences written: {len(current)} entries, through {', '.join(doors)}", file=out)
    if not args.known:
        print("a new fault in a request that differs already moves no count, not the last line and not the exit status: "
              "give --known the list of known differences, and compare the --answers files of two runs", file=out)
        status = 1 if differing or http_differs or leaks else 0
        print("RESULT: a door differs" if status else "RESULT: every carried request is equal", file=out)
        return status
    new, gone, standing, by_door, unasked = compare_known(
        load_known(Path(args.known)), current, doors, {r["id"] for r in requests} if args.only else None)
    # not differences of a door's answer, and never in the list: each is new
    others = [f"  serve --http differs from standard input: {', '.join(http_differs)}"] if http_differs else []
    others += [f"  words of the questions on standard error: {', '.join(sorted({a for a, _ in leaks}))}"] if leaks else []
    print(f"\nagainst the list of known differences ({Path(args.known).name}):", file=out)
    for name, entries, more in (("new", new, others), ("gone", gone, []), ("standing", standing, [])):
        print(f"{name}: {len(entries) + len(more)}", file=out)
        for line in [entry_line(e) for e in entries] + more:
            print(line, file=out)
    for door, count in by_door.items():
        print(f"left out, not compared: the {door} door did not run: {count} entries of the list", file=out)
    if unasked:
        print(f"left out, not compared: --only did not ask their requests: {unasked} entries of the list", file=out)
    status = 1 if new or gone or others else 0
    for sentence in KNOWN_LIMITS:
        print(sentence, file=out)
    print(f"RESULT: the differences moved (new {len(new) + len(others)}, gone {len(gone)})" if status
          else "RESULT: no difference is new and none is gone", file=out)
    return status


def main(argv: list[str] | None = None, out=None) -> int:
    out = out or sys.stdout
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--c-driver"]:
        return c_driver(argv[1], argv[2])
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--searchd", required=True)
    ap.add_argument("--lib", help="the shared library (without it: no c and no dart door)")
    ap.add_argument("--dart", help="the `dart` program (without it: no dart door)")
    ap.add_argument("--requests", default=str(REQUESTS))
    ap.add_argument("--work", help="a new or empty folder (default: a temporary one)")
    ap.add_argument("--only", help="comma-separated ids")
    ap.add_argument("--answers", help="a new file: every door's answer, unwrapped, one request a line")
    ap.add_argument("--known", help="the list of known differences: say which are new, gone, standing")
    ap.add_argument("--write-known", help="a new file: the list of this run's differences (not with --only)")
    args = ap.parse_args(argv)
    own = tempfile.TemporaryDirectory() if not args.work else None
    try:
        work = Path(args.work or own.name).resolve()
        work.mkdir(parents=True, exist_ok=True)
        if any(work.iterdir()):
            raise Incomplete("the work folder is not empty")
        if args.only and args.write_known:
            raise Incomplete("--write-known writes the whole list: not with --only")
        if args.known:
            load_known(Path(args.known))  # before the run, not after it
        requests = load_requests(Path(args.requests))
        if args.only:
            wanted = args.only.split(",")
            ids = {r["id"] for r in requests}
            unknown = [i for i in wanted if i and i not in ids]
            if unknown:
                raise Incomplete(f"--only names no request: {', '.join(map(repr, unknown))}")
            requests = [r for r in requests if r["id"] in wanted]
        if not requests:
            raise Incomplete("no request")
        for name, path in (("searchd", args.searchd), ("lib", args.lib)):
            if path:
                print(f"sha256 {name}: {hashlib.sha256(Path(path).read_bytes()).hexdigest()}", file=out)
        return run_all(args, requests, work, out)
    except Incomplete as problem:
        print(f"INCOMPLETE: {problem}", file=out)
    except (OSError, subprocess.TimeoutExpired) as problem:
        print(f"INCOMPLETE: {type(problem).__name__}: {problem}", file=out)
    finally:
        if own:
            own.cleanup()
    return 2


if __name__ == "__main__":
    sys.exit(main())
