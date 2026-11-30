#!/usr/bin/env python3
"""S6-T26 verifier's probe: parity (ruling 2) and additive-only (rulings 4, 6).

Written by the verifier, independent of the builder's tests. Every folder,
file and word is invented.

Usage (all paths absolute, outside the repository):
  python3 -I probe_parity.py <head searchd> <main searchd> <library> <repo root> <work dir> <out dir>

<repo root> is a checkout of the head (for the Python reference's `src`).
<work dir> must not exist. Writes <out dir>/parity.json and <out dir>/parity.txt;
the work dir's path is written as <scratch>.

For each request it collects the warnings of: `ss_query` (the library, ctypes),
`serve` (stdio), `serve --http`, `mcp` (structuredContent and the text block),
the command line (`query`, `evidence`, `search`, `search --evidence`, each with
and without --json), and the Python reference (`context_envelope` and
`KnowledgeTools`), and compares each with `ss_query`'s: codes, fields, values and
key order. Each searchd interface is run by `main`'s binary too, and the head's
output with the `warnings` field cut out must equal `main`'s byte for byte (for
the forms without --json: stdout byte-identical, exit code identical, and
stderr `main`'s with only `warning:` lines added before it).
"""
from __future__ import annotations

import base64
import ctypes
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

HEAD, MAIN, LIB, REPO, WORK, OUT = (Path(a) for a in sys.argv[1:7])
sys.path.insert(0, str(REPO))
from src.search_platform.core import build_index, context_envelope  # noqa: E402
from src.search_platform.tool_server import KnowledgeTools  # noqa: E402
from src.search_platform.interchange import build_interchange  # noqa: E402

BINS = {"head": HEAD, "main": MAIN}
FIELDS = ("content", "both", "filename")


def pairs(text):
    """JSON with every object as a list of (key, value) pairs, so key order counts."""
    return json.loads(text, object_pairs_hook=lambda p: [list(x) for x in p])


def get(obj, key):
    for k, v in obj:
        if k == key:
            return v
    raise KeyError(key)


def has(obj, key):
    return any(k == key for k, _ in obj)


# ----------------------------------------------------------------- the folders

FILES_F = {
    "dinosaur-trip.md": "# Dinosaur trip\n\nWe saw dinosaur bones at the museum on our trip.\n",
    "garden/bean-diary.md": "# Bean diary\n\nThe tomatoes grew tall beside the beans.\n",
    "studio/kiln-log.md": "# Kiln log\n\nShe painted bowls while painting jugs; he paints plates.\nWe walked, walking past; she walks home.\n",
    "walrus-notes.md": "# Harbour\n\nCold harbour, grey seals on the rocks.\n",
    "orchard/plums.md": "# Plums\n\nRipe fruit in a basket.\n",
    "தமிழ்/பாடம்-குறிப்பு.md": "# பாடம்\n\nமாணவர்கள் பாடங்கள் படித்தனர். தமிழ் கவிதை அழகு.\n",
    "café-menu.md": "# Menu\n\nCrème brûlée and a naïve résumé, at the café on Straße nine.\n",
    "empty-quokka.md": "",
    "notes/snake_case_name.txt": "plain words lantern\n",
    "CamelCaseReport.md": "# Report\n\nquarterly figures 2024 rose.\n",
    "long.md": "supercalifragilisticexpialidocious appears here once.\n",
    "joiner.md": "a word with a joiner: kiln\u200dlog and n\u200cj here\n",
}

# Index B: two roots and a labelled folder (apply --filename-index).
def b64(text):
    return base64.b64encode(text.encode()).decode()


def add(root, path, text, **extra):
    return {"op": "add", "root_id": root, "path": path, "content_base64": b64(text), **extra}


CHANGES_B = {
    "roots": [{"root_id": "north", "label": "North", "kind": "host"},
              {"root_id": "south", "label": "South", "kind": "host"}],
    "changes": [
        add("north", "harbour-log.md", "# Harbour log\n\nferry tide quay\n"),
        add("north", "guides/lantern-guide.md", "# Lantern guide\n\nlantern wick oil\n"),
        add("north", "vault/zebrafinch-secret.md", "# Secret\n\nzebrafinch nest ledger\n", required_labels=["adults"]),
        add("north", "vault/kestrel-name.md", "# Hidden\n\nplain words\n", required_labels=["adults"]),
        add("south", "quokka-trail.md", "# Trail\n\nquokka hike ridge\n"),
        add("south", "ferries-south.md", "# Timetable\n\nferries timetable\n"),
    ],
}

# Folder L for the Python reference with labels (interchange into searchd).
FILES_L = {
    "harbour-log.md": "# Harbour log\n\nferry tide quay\n",
    "vault/zebrafinch-secret.md": "# Secret\n\nzebrafinch nest ledger\n",
    "garden/tomatoes.md": "# Tomatoes\n\nthe tomatoes ripened\n",
}
ACCESS_L = [{"path_prefix": "vault/", "required_labels": ["adults"]}]


def write_folder(root: Path, files: dict):
    for rel, text in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def run(argv, **kw):
    return subprocess.run([a if isinstance(a, bytes) else str(a) for a in argv], capture_output=True, timeout=600, **kw)


# ----------------------------------------------------------------- the requests

Q_F = [
    "museum qqzzxx", "dinosuar bones", "tomato", "walks", "trip dinosaur", "!!! ...", "   ",
    "paintes", "paintd walkd", "qqzzxx yyxxww qqzzxx", "walrus", "orchard", "quokka", "empty quokka",
    "snake case name", "snake_case_name", "camelcasereport", "CamelCaseReport", "report 2024",
    "\"dinosaur bones\"", "\"qqzzxx museum\"", "the", "the and of", "a",
    "பாடம்", "பாடங்கள்", "பாடஙகள்", "தமிழ் குறிப்பு", "creme brulee", "crème", "CAFÉ", "cafe", "naïve",
    "naïve", "NAÏVE", "straße", "strasse", "ﬁsh", "🦖 dinosaur", "恐竜",
    "supercalifragilisticexpialidocious", "supercalifragilisticexpialidocius",
    "x" * 300, "museum " + "q" * 5000,
    "kiln\u200dlog", "qq\u200dzz", "kiln\u200dlogg", "n\u200cjj", "\u202equokka", "bell\u0007ring", "tab\tseparated", "quo\u200bkka", "\ufeffmuseum",
    "TOMATO Tomato tomato", "walks walks", "dinosuar dinosuar museum",
]

Q_B = ["quokka", "zebrafinch", "kestrel", "ferry", "ferries", "lantern", "zebrafinsh", "quokkas", "secret", "vault"]
SCOPES_B = [{}, {"roots": ["north"]}, {"path_prefix": "guides/"}, {"principal_labels": ["adults"]},
            {"roots": ["south"], "principal_labels": ["adults"]}, {"roots": ["north"], "principal_labels": ["adults"],
                                                                 "path_prefix": "vault/"}]


def requests():
    out = []

    def r(ix, params, cli=False, py=False, mcp=True):
        out.append({"ix": ix, "params": params, "cli": cli, "py": py, "mcp": mcp})

    for q in Q_F:
        for field in FIELDS:
            r("F", {"query": q, "top_k": 5, "retrieval_mode": "lexical", "search_field": field}, cli=True, py=True)
        r("F", {"query": q, "top_k": 5}, py=True)  # hybrid (the default) on a lexical-only index
    for q in ("museum qqzzxx", "tomato", "walks", "dinosuar bones"):
        for top_k in (1, 100):
            for field in FIELDS:
                r("F", {"query": q, "top_k": top_k, "retrieval_mode": "lexical", "search_field": field}, cli=True, py=True)
        for prefix in ("studio/", "garden/", "nowhere/"):
            for field in FIELDS:
                r("F", {"query": q + " painted", "top_k": 5, "retrieval_mode": "lexical", "search_field": field,
                        "path_prefix": prefix}, py=True)
        r("F", {"query": q, "top_k": 3, "retrieval_mode": "vector"}, py=True)
        r("F", {"query": q, "top_k": 3, "retrieval_mode": "lexical", "candidate_k": 3}, py=True)
    for q in Q_B:
        for scope in SCOPES_B:
            for field in FIELDS:
                r("B", {"query": q, "top_k": 5, "retrieval_mode": "lexical", "search_field": field, **scope},
                  cli=not scope, mcp=not scope)
    # Vectors: F has none; the demo has 2 dimensions.
    for vec in ([], None, [1.0, 0.0], [0.5], ["a"], {}, "x", [1e400]):
        for field in FIELDS:
            r("F", {"query": "trip", "top_k": 5, "retrieval_mode": "lexical", "search_field": field, "query_vector": vec}, mcp=False)
        r("F", {"query": "trip", "top_k": 5, "query_vector": vec}, mcp=False)
        r("F", {"query": "trip", "top_k": 5, "retrieval_mode": "vector", "query_vector": vec}, mcp=False)
    for vec in ([], None, [1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0], ["a", "b"]):
        r("D", {"query": "hybrid ranking", "top_k": 5, "retrieval_mode": "lexical", "query_vector": vec}, mcp=False)
        r("D", {"query": "hybrid ranking", "top_k": 5, "query_vector": vec}, mcp=False)
        r("D", {"query": "hybrid ranking", "top_k": 1, "candidate_k": 2, "path_prefix": "guides/", "query_vector": vec}, mcp=False)
        r("D", {"query": "hybrid ranking", "top_k": 5, "retrieval_mode": "vector", "query_vector": vec}, mcp=False)
    for q in ("hybrid ranking", "qqzzxx", "rankng"):
        r("D", {"query": q, "top_k": 5, "retrieval_mode": "lexical"}, cli=True)
        r("D", {"query": q, "top_k": 5, "retrieval_mode": "lexical", "search_field": "both"}, cli=True)  # no file-name index
    # Refusals: these must stay byte-identical to main's.
    for params in ({"query": ""}, {"query": "x", "search_field": "both"}, {"query": "x", "top_k": 0},
                   {"query": "x", "top_k": 101}, {"query": "x", "candidate_k": 2, "top_k": 3}, {"query": "x", "bogus": 1},
                   {"query": "x", "retrieval_mode": "fuzzy"}, {"query": "x", "search_field": "title", "retrieval_mode": "lexical"},
                   {"query": 5}, {}, {"query": "x", "roots": ["nowhere"]}, {"query": "x", "principal_labels": "adults"}):
        r("F", params, mcp="query_vector" not in params)
        r("B", params, mcp="roots" not in params and "principal_labels" not in params)
    return out


# ----------------------------------------------------------------- ss_query

class Abi:
    def __init__(self, path):
        self.lib = ctypes.CDLL(str(path))
        self.lib.ss_open.restype = ctypes.c_void_p
        self.lib.ss_open.argtypes = [ctypes.c_char_p]
        self.lib.ss_query.restype = ctypes.c_void_p
        self.lib.ss_query.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_float), ctypes.c_size_t,
                                      ctypes.c_size_t, ctypes.c_char_p]
        self.lib.ss_free.argtypes = [ctypes.c_void_p]
        self.lib.ss_last_error.restype = ctypes.c_char_p
        self.lib.ss_version.restype = ctypes.c_char_p
        self.handles = {}

    def open(self, key, path):
        h = self.lib.ss_open(str(path).encode())
        assert h, self.lib.ss_last_error()
        self.handles[key] = h

    def query(self, key, params, scope_flags):
        """The ss_query request for an RPC request (and the server's scope flags), or None when ss_query cannot say it."""
        q = params.get("query")
        if not isinstance(q, str):
            return None
        vec = params.get("query_vector")
        if vec is None or vec == []:
            ptr, dims = None, 0
        elif isinstance(vec, list) and all(isinstance(x, (int, float)) for x in vec):
            arr = (ctypes.c_float * len(vec))(*[float(x) for x in vec])
            ptr, dims = arr, len(vec)
        else:
            return None
        opts = {}
        for k in ("retrieval_mode", "candidate_k", "path_prefix", "principal_labels", "roots", "search_field"):
            if k in params:
                opts[k] = params[k]
        opts.update(scope_flags)
        top_k = params.get("top_k", 5)
        if not isinstance(top_k, int):
            return None
        raw = self.lib.ss_query(self.handles[key], q.encode(), ptr, dims, top_k, json.dumps(opts).encode())
        if not raw:
            return {"error": self.lib.ss_last_error().decode()}
        text = ctypes.string_at(raw).decode()
        self.lib.ss_free(raw)
        return {"text": text}


# ----------------------------------------------------------------- searchd surfaces

def rpc_session(binary, ix, flags, reqs):
    lines = [json.dumps({"jsonrpc": "2.0", "id": i, "method": "search_knowledge", "params": p}) for i, p in enumerate(reqs)]
    done = run([binary, "serve", ix, *flags], input=("\n".join(lines) + "\n").encode())
    out = done.stdout.decode().splitlines()
    assert len(out) == len(reqs), (binary, ix, flags, len(out), len(reqs), done.stderr[-500:])
    return out, done.returncode, done.stderr.decode()


def http_session(binary, ix, flags, reqs):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = subprocess.Popen([str(binary), "serve", str(ix), *flags, "--http", f"127.0.0.1:{port}"],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        ready = server.stderr.readline().decode()
        assert ready.startswith(f"serving http://127.0.0.1:{port}"), ready
        out = []
        for i, p in enumerate(reqs):
            body = json.dumps({"jsonrpc": "2.0", "id": i, "method": "search_knowledge", "params": p}).encode()
            with socket.create_connection(("127.0.0.1", port), timeout=120) as c:
                c.sendall(b"POST / HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\nContent-Length: "
                          + str(len(body)).encode() + b"\r\n\r\n" + body)
                chunks = []
                while True:
                    b = c.recv(65536)
                    if not b:
                        break
                    chunks.append(b)
            raw = b"".join(chunks)
            head, _, payload = raw.partition(b"\r\n\r\n")
            out.append({"head": head.decode(), "body": payload.decode()})
        return out
    finally:
        server.kill()
        server.wait()
        server.stdout.close()
        server.stderr.close()


def mcp_session(binary, ix, flags, reqs):
    msgs = [{"jsonrpc": "2.0", "id": "init", "method": "initialize",
             "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "verifier", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": "list", "method": "tools/list", "params": {}}]
    msgs += [{"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": "search_knowledge", "arguments": p}}
             for i, p in enumerate(reqs)]
    done = run([binary, "mcp", ix, *flags], input=("\n".join(json.dumps(m) for m in msgs) + "\n").encode())
    lines = done.stdout.decode().splitlines()
    by_id = {}
    for line in lines:
        by_id[json.loads(line).get("id")] = line
    return by_id, done.returncode, done.stderr.decode()


CLI_FORMS = (("query",), ("query", "--json"), ("evidence",), ("evidence", "--json"),
             ("search",), ("search", "--json"), ("search", "--evidence"), ("search", "--evidence", "--json"))


def cli(binary, form, where, params):
    argv = [binary, form[0], where, params["query"], *form[1:], "--search-field", params.get("search_field", "content"),
            "--top-k", str(params.get("top_k", 5))]
    done = run(argv)
    return {"code": done.returncode, "out": done.stdout, "err": done.stderr}


# ----------------------------------------------------------------- cutting and comparing

def cut_tail(text: str, closing: str):
    """Cut `,"warnings":[...]` from just before `closing` at the end of `text`.
    Returns (cut text, the warnings as pairs) or (None, None) if the shape is not that."""
    if not text.endswith(closing):
        return None, None
    at = text.rfind(',"warnings":')
    if at < 0:
        return None, None
    value = text[at + len(',"warnings":'):len(text) - len(closing)]
    try:
        parsed = pairs(value)
    except ValueError:
        return None, None
    if not isinstance(parsed, list):
        return None, None
    return text[:at] + closing, parsed


def clean(s: str) -> str:
    """The stderr cleaning, written from the S6-T25 rule (not from cli.zig's code)."""
    out = []
    for ch in s:
        cp = ord(ch)
        bad = (cp < 0x20 or cp == 0x7f or 0x80 <= cp <= 0x9f or cp == 0x061c or 0x200b <= cp <= 0x200f
               or 0x2028 <= cp <= 0x202e or 0x2060 <= cp <= 0x2064 or 0x2066 <= cp <= 0x2069 or cp == 0xfeff
               or 0xd800 <= cp <= 0xdfff)
        out.append("?" if bad else ch)
    return "".join(out)


def expected_lines(warnings) -> bytes:
    lines = []
    for w in warnings:
        d = dict((k, v) for k, v in w)
        line = "warning: " + clean(d["code"]) + ": "
        if "term" in d:
            line += "'" + clean(d["term"]) + "': "
        line += clean(d["message"])
        lines.append(line + "\n")
    return "".join(lines).encode()


def main():
    WORK.mkdir(parents=False)
    OUT.mkdir(parents=True, exist_ok=True)
    folder_f = WORK / "F"
    write_folder(folder_f, FILES_F)
    ix = {"F": WORK / "ixF", "B": WORK / "ixB", "D": WORK / "demo", "L": WORK / "ixL"}
    for argv in (["index", folder_f, "--out", ix["F"], "--filename-index"], ["init-demo", ix["D"]]):
        done = run([HEAD, *argv])
        assert done.returncode == 0, done.stderr
    (WORK / "changes-B.json").write_text(json.dumps(CHANGES_B))
    done = run([HEAD, "apply", ix["B"], "--changes", WORK / "changes-B.json", "--filename-index"])
    assert done.returncode == 0, done.stderr
    # main's own index of F must equal the head's (so one index serves both).
    done = run([MAIN, "index", folder_f, "--out", WORK / "ixF-main", "--filename-index"])
    assert done.returncode == 0, done.stderr
    same_index = all((ix["F"] / p.relative_to(WORK / "ixF-main")).read_bytes() == p.read_bytes()
                     for p in (WORK / "ixF-main").rglob("*") if p.is_file() and p.name != "WRITER.LOCK")
    # The Python reference: F as is, and L with labels (and L into searchd through the interchange).
    py_f = build_index(folder_f, filename_index=True)
    folder_l = WORK / "L"
    write_folder(folder_l, FILES_L)
    py_l = build_index(folder_l, access_rules=ACCESS_L)
    (WORK / "L.json").write_text(json.dumps(build_interchange(py_l, analyzer_id="analyzer-v2")))
    done = run([HEAD, "import-json", ix["L"], WORK / "L.json"])
    assert done.returncode == 0, done.stderr

    abi = Abi(LIB)
    for k in ("F", "B", "D", "L"):
        abi.open(k, ix[k])

    reqs = requests()
    # The label-folder rows for the Python reference (content only: an interchange index has no file-name channel).
    for q in ("zebrafinch", "ferry", "tomato", "zebrafinsh", "qqzzxx ferry"):
        for labels in ([], ["adults"]):
            reqs.append({"ix": "L", "params": {"query": q, "top_k": 5, "retrieval_mode": "lexical", "principal_labels": labels},
                         "cli": False, "py": True, "mcp": False, "rpc": False})
    # The scope flags of serve and mcp sessions: (flags, ss_query options).
    sessions = {"F": [((), {})], "D": [((), {})], "L": [((), {})],
                "B": [((), {}), (("--roots", "north"), {"roots": ["north"]}), (("--labels", "adults"), {"principal_labels": ["adults"]}),
                      (("--roots", "south", "--labels", "adults"), {"roots": ["south"], "principal_labels": ["adults"]})]}

    rows = []  # one per (request, session)
    problems = []
    counts = {}

    def bump(k, n=1):
        counts[k] = counts.get(k, 0) + n

    def compare(label, row, got, want):
        bump(label + " compared")
        if got != want:
            bump(label + " DIFFER")
            problems.append({"interface": label, "request": row["params"], "ix": row["ix"], "flags": row["flags"],
                             "got": got, "want": want})

    for key, flag_sets in sessions.items():
        for flags, scope_opts in flag_sets:
            selected = [r for r in reqs if r["ix"] == key and r.get("rpc", True)
                        and not (flags and ("roots" in r["params"] or "principal_labels" in r["params"]))]
            # serve --labels refuses a request that states labels; keep it in, it is a refusal on both.
            if not selected:
                continue
            params = [r["params"] for r in selected]
            rpc = {b: rpc_session(BINS[b], ix[key], flags, params) for b in BINS}
            http = {b: http_session(BINS[b], ix[key], flags, params) for b in BINS}
            mcp_sel = [r for r in selected if r["mcp"]]
            mcp = {b: mcp_session(BINS[b], ix[key], flags, [r["params"] for r in mcp_sel]) for b in BINS}
            if mcp_sel:
                for mid in ("init", "list"):
                    compare("mcp " + mid + " main==head", {"params": mid, "ix": key, "flags": flags},
                            mcp["head"][0].get(mid), mcp["main"][0].get(mid))
            for i, r in enumerate(selected):
                row = {"ix": key, "flags": list(flags), "params": r["params"]}
                ss = abi.query(key, r["params"], scope_opts)
                ss_w = None
                if ss is not None and "text" in ss:
                    ss_w = get(pairs(ss["text"]), "warnings")
                row["ss_query"] = ss if ss is None or "error" in ss else {"warnings": ss_w}
                # serve, stdio
                h, m = rpc["head"][0][i], rpc["main"][0][i]
                hp = pairs(h)
                if has(hp, "result"):
                    cut, w = cut_tail(h, "}}")
                    compare("serve: cut == main", row, cut, m)
                    if ss_w is not None:
                        compare("serve: warnings == ss_query", row, w, ss_w)
                    row["serve"] = w
                else:
                    compare("serve refusal: head == main", row, h, m)
                    row["serve"] = "refused"
                    if ss is not None and "text" in ss:
                        bump("serve refused where ss_query answered")
                        problems.append({"interface": "serve refused, ss_query answered", **row})
                # serve --http
                hh, mh = http["head"][i], http["main"][i]
                compare("http: status line == main", row, hh["head"].split("\r\n")[0], mh["head"].split("\r\n")[0])
                hb = hh["body"]
                if has(pairs(hb), "result"):
                    cut, w = cut_tail(hb, "}}")
                    compare("http: cut == main", row, cut, mh["body"])
                    compare("http: body == serve line", row, hb, h)
                    if ss_w is not None:
                        compare("http: warnings == ss_query", row, w, ss_w)
                else:
                    compare("http refusal: head == main", row, hb, mh["body"])
                # mcp
                if r["mcp"]:
                    j = mcp_sel.index(r)
                    hl, ml = mcp["head"][0][j], mcp["main"][0][j]
                    hm, mm = pairs(hl), pairs(ml)
                    res_h, res_m = get(hm, "result") if has(hm, "result") else None, get(mm, "result") if has(mm, "result") else None
                    if res_h is not None and has(res_h, "structuredContent"):
                        sc = get(res_h, "structuredContent")
                        text = get(get(res_h, "content")[0], "text")
                        cut, w = cut_tail(text, "}")
                        compare("mcp text: cut == main", row, cut, get(get(res_m, "content")[0], "text"))
                        compare("mcp: structuredContent == text block", row, sc, pairs(text))
                        compare("mcp: last key is warnings", row, sc[-1][0], "warnings")
                        compare("mcp: structuredContent minus warnings == main", row, sc[:-1], get(res_m, "structuredContent"))
                        compare("mcp: envelope keys == main", row, [k for k, _ in res_h], [k for k, _ in res_m])
                        if ss_w is not None:
                            compare("mcp: warnings == ss_query", row, w, ss_w)
                        row["mcp"] = w
                    else:
                        compare("mcp refusal: head == main", row, hl, ml)
                        row["mcp"] = "refused"
                # the command line (no scope, lexical)
                if r["cli"] and not flags:
                    p = r["params"]
                    where = {"F": ix["F"], "B": ix["B"], "D": ix["D"]}[key]
                    for form in CLI_FORMS:
                        if form[0] == "search" and key != "F":
                            continue
                        target = folder_f if form[0] == "search" else where
                        hc, mc = cli(HEAD, form, target, p), cli(MAIN, form, target, p)
                        name = " ".join(form)
                        compare(f"cli {name}: exit == main", row, hc["code"], mc["code"])
                        if "--json" in form and hc["code"] == 0:
                            out = hc["out"].decode()
                            cut, w = cut_tail(out, "}\n")
                            compare(f"cli {name}: cut == main", row, cut, mc["out"].decode())
                            compare(f"cli {name}: stderr == main", row, hc["err"], mc["err"])
                            if ss_w is not None:
                                compare(f"cli {name}: warnings == ss_query", row, w, ss_w)
                            row["cli " + name] = w
                        else:
                            compare(f"cli {name}: stdout == main", row, hc["out"], mc["out"])
                            if hc["code"] == 0 and ss_w is not None:
                                compare(f"cli {name}: stderr == ss_query lines + main's stderr", row,
                                        hc["err"], expected_lines(ss_w) + mc["err"])
                            elif hc["code"] != 0:
                                compare(f"cli {name}: failure stderr == main", row, hc["err"], mc["err"])
                            row["cli " + name] = hc["err"].decode(errors="replace")
                rows.append(row)

    # The Python reference against ss_query (no flags).
    for r in reqs:
        if not r["py"]:
            continue
        p = r["params"]
        index = {"F": py_f, "L": py_l}[r["ix"]]
        ss = abi.query(r["ix"], p, {})
        row = {"ix": r["ix"], "flags": [], "params": p}
        if ss is None or "error" in ss:
            bump("python skipped (ss_query refused)")
            continue
        ss_w = get(pairs(ss["text"]), "warnings")
        try:
            env = context_envelope(index, p["query"], top_k=p.get("top_k", 5), candidate_k=p.get("candidate_k", 100),
                                   path_prefix=p.get("path_prefix"), retrieval_mode=p.get("retrieval_mode", "hybrid"),
                                   principal_labels=p.get("principal_labels", ()), search_field=p.get("search_field", "content"))
            compare("python context_envelope: warnings == ss_query", row, pairs(json.dumps(env["warnings"])), ss_w)
            compare("python context_envelope: last key", row, list(env)[-1], "warnings")
        except Exception as exc:  # noqa: BLE001
            compare("python context_envelope: ran", row, repr(exc), None)
        tool_params = {k: v for k, v in p.items() if k != "principal_labels"}
        reply = KnowledgeTools(index, principal_labels=p.get("principal_labels") or None).handle(
            {"jsonrpc": "2.0", "id": 1, "method": "search_knowledge", "params": tool_params})
        if "result" in reply:
            compare("python KnowledgeTools: warnings == ss_query", row, pairs(json.dumps(reply["result"]["warnings"])), ss_w)
        else:
            compare("python KnowledgeTools: answered", row, reply.get("error"), None)

    # Invalid UTF-8 through the command line (argv bytes) and ss_query: refused, as on main.
    bad = b"museum \xff\xfe qqzzxx"
    for form in (("query",), ("query", "--json"), ("evidence",), ("evidence", "--json")):
        hc = run([HEAD, form[0], ix["F"], bad, *form[1:]])
        mc = run([MAIN, form[0], ix["F"], bad, *form[1:]])
        compare("cli invalid utf-8 " + " ".join(form) + ": head == main", {"params": "invalid utf-8", "ix": "F", "flags": []},
                (hc.returncode, hc.stdout, hc.stderr), (mc.returncode, mc.stdout, mc.stderr))
    for form in (("search",), ("search", "--json")):
        hc = run([HEAD, form[0], folder_f, bad, *form[1:]])
        mc = run([MAIN, form[0], folder_f, bad, *form[1:]])
        compare("cli invalid utf-8 " + " ".join(form) + ": head == main", {"params": "invalid utf-8", "ix": "F", "flags": []},
                (hc.returncode, hc.stdout, hc.stderr), (mc.returncode, mc.stdout, mc.stderr))
    raw = abi.lib.ss_query(abi.handles["F"], bad, None, 0, 5, b'{"retrieval_mode":"lexical"}')
    invalid_ss = "refused: " + abi.lib.ss_last_error().decode() if not raw else "answered"
    # Raw invalid UTF-8 in an RPC line.
    line = b'{"jsonrpc":"2.0","id":1,"method":"search_knowledge","params":{"query":"museum \xff qqzzxx","retrieval_mode":"lexical"}}\n'
    rh, rm = run([HEAD, "serve", ix["F"]], input=line), run([MAIN, "serve", ix["F"]], input=line)
    compare("serve invalid utf-8 line: head == main", {"params": "invalid utf-8 line", "ix": "F", "flags": []},
            (rh.returncode, rh.stdout, rh.stderr), (rm.returncode, rm.stdout, rm.stderr))

    summary = {"index F built by main == built by head": same_index, "ss_version": abi.lib.ss_version().decode(),
               "ss_query on invalid UTF-8": invalid_ss, "requests": len(reqs), "rows": len(rows), "counts": counts,
               "problems": problems}
    scratch = str(WORK)
    text = json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1).replace(scratch, "<scratch>")
    (OUT / "parity.json").write_text(text)
    lines = [f"index F built by main == built by head: {same_index}", f"ss_version: {summary['ss_version']}",
             f"ss_query on invalid UTF-8: {invalid_ss}", f"requests: {len(reqs)}; request-session rows: {len(rows)}", ""]
    for k in sorted(counts):
        lines.append(f"{counts[k]:6d}  {k}")
    lines.append("")
    lines.append(f"problems: {len(problems)}")
    for pr in problems[:400]:
        lines.append(json.dumps(pr, ensure_ascii=False, default=str)[:1500])
    (OUT / "parity.txt").write_text("\n".join(lines).replace(scratch, "<scratch>") + "\n")
    print("\n".join(lines[:80]))


if __name__ == "__main__":
    main()
