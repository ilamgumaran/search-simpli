#!/usr/bin/env python3
"""S6-T26 verifier: the judged set's 181 questions, as typed and as query words,
under `content`, `both` and `filename`, through `serve` (stdio), `serve --http`
and `mcp`, by `main`'s and the head's `searchd` over one index; and `ss_query`
through the library for the same requests.

  python3 -I probe_judged.py <head searchd> <main searchd> <library> <judgments.json> <index dir> <out file>

The index is text_search_score.py's (`--filename-index`, in its scratch). For
each request: the head's output with `,"warnings":[...]` cut from its end equals
`main`'s byte for byte (HTTP: the status line and the body), and the cut value
equals `ss_query`'s `warnings` (key order included). MCP: the text block cut the
same way equals `main`'s, structuredContent less its last key equals `main`'s.
"""
from __future__ import annotations

import ctypes
import json
import socket
import subprocess
import sys
from pathlib import Path

HEAD, MAIN, LIB, JUDGMENTS, INDEX, OUT = (Path(a) for a in sys.argv[1:7])


def pairs(text):
    return json.loads(text, object_pairs_hook=lambda p: [list(x) for x in p])


def get(obj, key):
    return next(v for k, v in obj if k == key)


def cut_tail(text, closing):
    if not text.endswith(closing):
        return None, None
    at = text.rfind(',"warnings":')
    if at < 0:
        return None, None
    return text[:at] + closing, pairs(text[at + len(',"warnings":'):len(text) - len(closing)])


questions = json.loads(JUDGMENTS.read_text())["questions"]
reqs = []
for q in questions:
    for text in (q["question"], q["query"]):
        for field in ("content", "both", "filename"):
            reqs.append({"query": text, "top_k": 10, "retrieval_mode": "lexical", "search_field": field})

lib = ctypes.CDLL(str(LIB))
lib.ss_open.restype = ctypes.c_void_p
lib.ss_open.argtypes = [ctypes.c_char_p]
lib.ss_query.restype = ctypes.c_void_p
lib.ss_query.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_char_p]
lib.ss_free.argtypes = [ctypes.c_void_p]
handle = lib.ss_open(str(INDEX).encode())
assert handle


def ss(req):
    opts = json.dumps({"retrieval_mode": "lexical", "search_field": req["search_field"]}).encode()
    raw = lib.ss_query(handle, req["query"].encode(), None, 0, req["top_k"], opts)
    text = ctypes.string_at(raw).decode()
    lib.ss_free(raw)
    return get(pairs(text), "warnings")


def rpc(binary):
    body = "\n".join(json.dumps({"jsonrpc": "2.0", "id": i, "method": "search_knowledge", "params": r})
                     for i, r in enumerate(reqs)) + "\n"
    done = subprocess.run([str(binary), "serve", str(INDEX)], input=body.encode(), capture_output=True, timeout=600)
    return done.stdout.decode().splitlines()


def http(binary):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = subprocess.Popen([str(binary), "serve", str(INDEX), "--http", f"127.0.0.1:{port}"],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        assert server.stderr.readline().decode().startswith("serving http")
        out = []
        for i, r in enumerate(reqs):
            body = json.dumps({"jsonrpc": "2.0", "id": i, "method": "search_knowledge", "params": r}).encode()
            with socket.create_connection(("127.0.0.1", port), timeout=120) as c:
                c.sendall(b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body)
                data = b""
                while True:
                    b = c.recv(65536)
                    if not b:
                        break
                    data += b
            head, _, payload = data.partition(b"\r\n\r\n")
            out.append((head.decode().split("\r\n")[0], payload.decode()))
        return out
    finally:
        server.kill()
        server.wait()
        server.stderr.close()


def mcp(binary):
    msgs = [{"jsonrpc": "2.0", "id": "init", "method": "initialize",
             "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "v", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"}]
    msgs += [{"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": "search_knowledge", "arguments": r}}
             for i, r in enumerate(reqs)]
    done = subprocess.run([str(binary), "mcp", str(INDEX)], input=("\n".join(json.dumps(m) for m in msgs) + "\n").encode(),
                          capture_output=True, timeout=600)
    by_id = {}
    for line in done.stdout.decode().splitlines():
        by_id[json.loads(line).get("id")] = line
    return by_id


counts = {}


def check(name, ok):
    counts.setdefault(name, [0, 0])
    counts[name][0] += 1
    if not ok:
        counts[name][1] += 1


rh, rm = rpc(HEAD), rpc(MAIN)
hh, hm = http(HEAD), http(MAIN)
mh, mm = mcp(HEAD), mcp(MAIN)
codes = {}
for i, r in enumerate(reqs):
    want = ss(r)
    for w in want:
        c = get(w, "code")
        codes[c] = codes.get(c, 0) + 1
    cut, w = cut_tail(rh[i], "}}")
    check("serve: cut == main", cut == rm[i])
    check("serve: warnings == ss_query", w == want)
    check("http: status line == main", hh[i][0] == hm[i][0])
    cut, w = cut_tail(hh[i][1], "}}")
    check("http: cut == main", cut == hm[i][1])
    check("http: warnings == ss_query", w == want)
    h, m = get(pairs(mh[i]), "result"), get(pairs(mm[i]), "result")
    ht, mt = get(get(h, "content")[0], "text"), get(get(m, "content")[0], "text")
    cut, w = cut_tail(ht, "}")
    check("mcp text: cut == main", cut == mt)
    check("mcp: warnings == ss_query", w == want)
    sc = get(h, "structuredContent")
    check("mcp: structuredContent less its last key (warnings) == main", sc[-1][0] == "warnings" and sc[:-1] == get(m, "structuredContent"))
check("mcp initialize == main", mh["init"] == mm["init"])
lines = [f"{len(questions)} questions x 2 forms x 3 fields = {len(reqs)} requests", "warning codes in ss_query's answers: "
         + ", ".join(f"{k} {v}" for k, v in sorted(codes.items()))]
lines += [f"{n:5d} compared, {bad} differ: {k}" for k, (n, bad) in sorted(counts.items())]
OUT.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
