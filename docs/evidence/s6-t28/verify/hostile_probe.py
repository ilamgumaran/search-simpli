#!/usr/bin/env python3
"""S6-T28 verifier: hostile requests to `profile` and `folder_profile` over RPC, MCP and the C ABI (ctypes), and the
C functions with NULL arguments; a `retain_source: false` root (P11).

    python3 -I hostile_probe.py SEARCHD LIBRARY WORK

Prints each request's answer (shortened) so a reader can see the code and message; a crash, a hang or a non-JSON
line is the finding to look for.
"""
import base64
import ctypes
import json
import subprocess
import sys
from pathlib import Path

searchd, library, work = sys.argv[1], sys.argv[2], Path(sys.argv[3])
work.mkdir()


def b64(t):
    return base64.b64encode(t.encode()).decode()


req = {"roots": [{"root_id": "pub", "kind": "host"}, {"root_id": "nokeep", "kind": "host", "retain_source": False}],
       "changes": [{"op": "add", "root_id": "pub", "path": "notes/a.md", "content_base64": b64("# Alpha\n\nkettle text\n")},
                   {"op": "add", "root_id": "nokeep", "path": "secret.md",
                    "content_base64": b64("---\ntitle: fm-only-title\n---\n# Visible heading\n\nbody words here\n")},
                   {"op": "add", "root_id": "nokeep", "path": "table.csv", "content_base64": b64("x,y,z\n1,2,3\n4,5,6\n")}]}
(work / "req.json").write_text(json.dumps(req))
ix = work / "idx"
subprocess.run([searchd, "apply", str(ix), "--changes", str(work / "req.json")], check=True, capture_output=True)

BAD = [
    ("profile", {}), ("profile", {"root_id": "pub"}), ("profile", {"path": "notes/a.md"}),
    ("profile", {"root_id": 1, "path": "notes/a.md"}), ("profile", {"root_id": "pub", "path": ["x"]}),
    ("profile", {"root_id": "pub", "path": None}), ("profile", {"root_id": "pub", "path": "notes/a.md", "roots": "pub"}),
    ("profile", {"root_id": "pub", "path": "notes/a.md", "roots": [1]}),
    ("profile", {"root_id": "pub", "path": "notes/a.md", "roots": ["pub"] * 65}),
    ("profile", {"root_id": "pub", "path": "notes/a.md", "extra": 1}),
    ("profile", {"root_id": "pub", "path": "notes/a.md", "principal_labels": "adults"}),
    ("profile", {"root_id": "pub", "path": "notes/a.md", "principal_labels": ["a"] * 65}),
    ("profile", {"root_id": "pub", "path": "notes/../notes/a.md"}), ("profile", {"root_id": "pub", "path": "/etc/passwd"}),
    ("profile", {"root_id": "pub", "path": "notes/a.md\u0000x"}), ("profile", {"root_id": "pub", "path": "n" * 100000}),
    ("profile", {"root_id": "nope", "path": "notes/a.md"}), ("profile", {"root_id": "", "path": ""}),
    ("profile", {"root_id": "nokeep", "path": "secret.md"}), ("profile", {"root_id": "nokeep", "path": "table.csv"}),
    ("folder_profile", {"path_prefix": 3}), ("folder_profile", {"roots": "pub"}), ("folder_profile", {"roots": [None]}),
    ("folder_profile", {"roots": ["nope"]}), ("folder_profile", {"roots": []}), ("folder_profile", {"x": 1}),
    ("folder_profile", {"path_prefix": "../"}), ("folder_profile", {"path_prefix": "p" * 100000}),
    ("folder_profile", {"roots": ["nokeep"]}), ("folder_profile", None), ("folder_profile", []),
]

p = subprocess.Popen([searchd, "serve", str(ix)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
for n, (method, params) in enumerate(BAD):
    msg = {"jsonrpc": "2.0", "id": n, "method": method}
    if params is not None:
        msg["params"] = params
    p.stdin.write((json.dumps(msg) + "\n").encode())
    p.stdin.flush()
    line = p.stdout.readline().decode()
    shown = {k: v for k, v in params.items() if not (isinstance(v, str) and len(v) > 50)} if isinstance(params, dict) else params
    try:
        obj = json.loads(line)
        ans = obj.get("error") or {"result.profile": obj["result"].get("profile", "-"), "warnings": obj["result"].get("warnings")}
    except Exception as exc:  # noqa: BLE001
        ans = f"NOT JSON: {line[:200]!r} {exc}"
    print(f"rpc {method} {json.dumps(shown)[:120]} -> {json.dumps(ans)[:420]}")
for raw in (b'{"jsonrpc":"2.0","id":99,"method":"profile","params":{"root_id":"pub","path":"notes/a.md"', b"\xff\xfe\n"):
    p.stdin.write(raw + b"\n")
    p.stdin.flush()
    print(f"rpc raw {raw[:40]!r} -> {p.stdout.readline()[:200]!r}")
p.stdin.close()
p.wait(timeout=30)
print("serve exit", p.returncode, p.stderr.read()[:200])

# MCP
m = subprocess.Popen([searchd, "mcp", str(ix)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def send(o):
    m.stdin.write((json.dumps(o) + "\n").encode())
    m.stdin.flush()


send({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                                                                      "clientInfo": {"name": "v", "version": "0"}}})
m.stdout.readline()
send({"jsonrpc": "2.0", "method": "notifications/initialized"})
send({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
tools = json.loads(m.stdout.readline())["result"]["tools"]
print("mcp tools:", [t["name"] for t in tools])
for t in tools:
    if t["name"] in ("profile", "folder_profile"):
        print(f"mcp {t['name']} annotations {t.get('annotations')} inputSchema keys {list(t['inputSchema'].get('properties', {}))}")
for n, (method, params) in enumerate(BAD[:12] + BAD[18:28]):
    send({"jsonrpc": "2.0", "id": 100 + n, "method": "tools/call", "params": {"name": method, "arguments": params}})
    line = m.stdout.readline().decode()
    try:
        r = json.loads(line)
        res = r.get("result", {})
        ans = r.get("error") or {"isError": res.get("isError"), "text": (res.get("content") or [{}])[0].get("text", "")[:200]}
    except Exception as exc:  # noqa: BLE001
        ans = f"NOT JSON {line[:200]!r} {exc}"
    shown = {k: v for k, v in params.items() if not (isinstance(v, str) and len(v) > 50)} if isinstance(params, dict) else params
    print(f"mcp {method} {json.dumps(shown)[:100]} -> {json.dumps(ans)[:300]}")
m.stdin.close()
m.wait(timeout=30)
print("mcp exit", m.returncode)

# C ABI
lib = ctypes.CDLL(library)
lib.ss_open.restype = ctypes.c_void_p
lib.ss_open.argtypes = [ctypes.c_char_p]
lib.ss_last_error.restype = ctypes.c_char_p
lib.ss_free.argtypes = [ctypes.c_void_p]
lib.ss_close.argtypes = [ctypes.c_void_p]
for name in ("ss_profile", "ss_folder_profile"):
    getattr(lib, name).restype = ctypes.c_void_p
    getattr(lib, name).argtypes = [ctypes.c_void_p, ctypes.c_char_p]


def call(name, handle, payload):
    ptr = getattr(lib, name)(handle, payload)
    if not ptr:
        return f"NULL, last_error {lib.ss_last_error()!r}"
    s = ctypes.string_at(ptr)
    lib.ss_free(ptr)
    return s.decode()[:200]


h = lib.ss_open(str(ix).encode())
for name in ("ss_profile", "ss_folder_profile"):
    print(f"abi {name}(NULL, NULL) -> {call(name, None, None)}")
    print(f"abi {name}(h, NULL) -> {call(name, h, None)}")
    print(f"abi {name}(h, '') -> {call(name, h, b'')}")
    print(f"abi {name}(h, 'not json') -> {call(name, h, b'not json')}")
    print(f"abi {name}(h, '[]') -> {call(name, h, b'[]')}")
    bad_utf8 = b'{"root_id":"' + bytes([0xFF]) + b'","path":"x"}'
    print(f"abi {name}(h, invalid utf-8) -> {call(name, h, bad_utf8)}")
for method, params in BAD:
    name = "ss_profile" if method == "profile" else "ss_folder_profile"
    print(f"abi {method} {json.dumps(params)[:80]} -> {call(name, h, json.dumps(params).encode())[:200]}")
lib.ss_close(h)
