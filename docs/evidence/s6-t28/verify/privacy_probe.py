#!/usr/bin/env python3
"""S6-T28 verifier: hidden equals absent for `profile` and `folder_profile` (ruling 3, P4), on the command line,
`serve` (stdin and HTTP), `mcp` and the C ABI (ctypes).

    python3 -I privacy_probe.py SEARCHD LIBRARY WITH_INDEX WITHOUT_INDEX

WITH_INDEX and WITHOUT_INDEX come from make_privacy_changes.py's two files (`searchd apply ... --filename-index`).
Every request is sent to both and the answers compared byte for byte; prints one line per difference and a total.
Also prints a few answers with the label `adults` to show the hidden files are there and would move the answers.
"""
import ctypes
import json
import socket
import subprocess
import sys
import time
import urllib.request

searchd, library, with_ix, without_ix = sys.argv[1:5]

VISIBLE = [("pub", "notes/garden.md"), ("pub", "notes/kettle.txt"), ("pub", "notes/budget.csv"), ("pub", "notes/plan"),
           ("pub", "logs/app.log"), ("pub", "readme.txt"), ("work", "plan.txt"), ("work", "copy.txt"),
           ("work", "notes/minutes.md")]
HIDDEN = [("pub", "notes/kettle-copy.txt"), ("pub", "notes/tamil.txt"), ("pub", "secret/diary.md"),
          ("pub", "notes/empty-hidden.txt"), ("pub", "notes/pla"), ("work", "notes/minutes-private.md"),
          ("fam", "letters/kettle.txt"), ("fam", "letters/garden.md"), ("fam", "notes/garden.md"),
          ("fam", "letters/later.txt"), ("pub", "notes/pending-hidden.txt")]
ABSENT = [("pub", "notes/never.txt"), ("nope", "x.txt"), ("fam", "letters/never.txt")]
PATHS = VISIBLE + HIDDEN + ABSENT + [("pub", "../pub/notes/kettle.txt"), ("pub", "notes/../notes/kettle.txt"),
                                     ("pub", "/notes/kettle.txt"), ("pub", "notes//kettle.txt"), ("pub", "notes/kettle.txt\u0000"),
                                     ("pub", "x" * 5000), ("pub", ""), ("", "notes/kettle.txt")]
PREFIXES = [None, "", "notes", "notes/", "notes/k", "notes/kettle-copy.txt", "notes/pla", "secret", "secret/", "secret/diary.md",
            "letters", "../", "..", "/", "notes/../secret", "zz", "\u0000", "N", "notes/tamil.txt"]
ROOTSETS = [None, ["pub"], ["work"], ["fam"], ["pub", "fam"], ["pub", "work", "fam"], [], ["nope"], ["fam", "fam"]]

requests = []
for root, path in PATHS:
    requests.append(("profile", {"root_id": root, "path": path}))
    for roots in (["pub"], ["fam"], ["pub", "work", "fam"]):
        requests.append(("profile", {"root_id": root, "path": path, "roots": roots}))
for prefix in PREFIXES:
    for roots in ROOTSETS:
        params = {}
        if prefix is not None:
            params["path_prefix"] = prefix
        if roots is not None:
            params["roots"] = roots
        requests.append(("folder_profile", params))

diffs = 0
total = 0


def compare(where, a, b):
    global diffs, total
    total += 1
    if a != b:
        diffs += 1
        print(f"DIFF {where}\n  with:    {a[:400]!r}\n  without: {b[:400]!r}")


# 1. Command line: profile and folder-profile with --json and without.
for method, params in requests:
    if "roots" in params and method == "profile":
        continue
    for json_flag in (["--json"], []):
        outs = []
        for ix in (with_ix, without_ix):
            if method == "profile":
                if "\u0000" in params["root_id"] + params["path"]:
                    continue
                args = [searchd, "profile", ix, params["root_id"], params["path"], *json_flag]
            else:
                args = [searchd, "folder-profile", ix, *json_flag]
                if "roots" in params:
                    if not params["roots"]:
                        continue
                    args += ["--roots", ",".join(params["roots"])]
                if "path_prefix" in params:
                    if "\u0000" in params["path_prefix"]:
                        continue
                    args += ["--prefix", params["path_prefix"]]
            done = subprocess.run(args, capture_output=True)
            outs.append((done.returncode, done.stdout, done.stderr))
        if len(outs) == 2:
            compare(f"cli {method} {params} {json_flag}", repr(outs[0]), repr(outs[1]))


# 2. serve over stdin, with several server scopes.
class Serve:
    def __init__(self, ix, flags, http_port=None):
        argv = [searchd, "serve", ix, *flags]
        if http_port:
            argv += ["--http", f"127.0.0.1:{http_port}"]
        self.p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.n = 0
        self.http = http_port

    def call(self, method, params):
        self.n += 1
        line = json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}) + "\n"
        self.p.stdin.write(line.encode())
        self.p.stdin.flush()
        return self.p.stdout.readline()

    def close(self):
        self.p.stdin.close()
        if self.http:
            self.p.terminate()
        self.p.wait(timeout=30)
        return self.p.stderr.read()


SERVER_FLAGS = [[], ["--labels", "kids"], ["--roots", "pub,work"], ["--roots", "pub"], ["--roots", "pub,fam"],
                ["--roots", "pub,work,fam", "--labels", "kids,guests"]]
for flags in SERVER_FLAGS:
    a, b = Serve(with_ix, flags), Serve(without_ix, flags)
    for method, params in requests:
        compare(f"serve {flags} {method} {params}", a.call(method, params), b.call(method, params))
        # principal_labels in a request: refused or honoured the same way on both
        extra = dict(params, principal_labels=["kids"])
        compare(f"serve {flags} {method} +principal_labels {params}", a.call(method, extra), b.call(method, extra))
    ea, eb = a.close(), b.close()
    compare(f"serve {flags} stderr", ea, eb)


# 3. serve --http: a sample of requests.
def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def post(port, method, params, n):
    body = json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/", data=body, headers={"Content-Type": "application/json"})
    for _ in range(200):
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
        except (ConnectionRefusedError, urllib.error.URLError):
            time.sleep(0.02)
    raise RuntimeError("no http")


for flags in ([], ["--roots", "pub,work"]):
    pa, pb = free_port(), free_port()
    a, b = Serve(with_ix, flags, pa), Serve(without_ix, flags, pb)
    for n, (method, params) in enumerate(requests[::3]):
        compare(f"http {flags} {method} {params}", post(pa, method, params, n), post(pb, method, params, n))
    a.close()
    b.close()


# 4. mcp: tools/call over stdio.
class Mcp:
    def __init__(self, ix, flags):
        self.p = subprocess.Popen([searchd, "mcp", ix, *flags], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE)
        self.n = 0
        self.send({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
            "protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
        self.p.stdout.readline()
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def send(self, obj):
        self.p.stdin.write((json.dumps(obj) + "\n").encode())
        self.p.stdin.flush()

    def call(self, name, args):
        self.n += 1
        self.send({"jsonrpc": "2.0", "id": self.n, "method": "tools/call", "params": {"name": name, "arguments": args}})
        return self.p.stdout.readline()

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=30)


for flags in ([], ["--labels", "kids"], ["--roots", "pub,work"]):
    a, b = Mcp(with_ix, flags), Mcp(without_ix, flags)
    for method, params in requests:
        compare(f"mcp {flags} {method} {params}", a.call(method, params), b.call(method, params))
    for name in ("list_files", "index_status"):
        compare(f"mcp {flags} {name}", a.call(name, {}), b.call(name, {}))
    a.close()
    b.close()

# 5. C ABI through ctypes.
lib = ctypes.CDLL(library)
lib.ss_open.restype = ctypes.c_void_p
lib.ss_open.argtypes = [ctypes.c_char_p]
for name in ("ss_profile", "ss_folder_profile"):
    getattr(lib, name).restype = ctypes.c_void_p
    getattr(lib, name).argtypes = [ctypes.c_void_p, ctypes.c_char_p]
lib.ss_free.argtypes = [ctypes.c_void_p]
lib.ss_last_error.restype = ctypes.c_char_p
lib.ss_close.argtypes = [ctypes.c_void_p]


def abi(handle, name, params):
    ptr = getattr(lib, name)(handle, json.dumps(params).encode())
    if not ptr:
        return b"NULL " + (lib.ss_last_error() or b"")
    text = ctypes.string_at(ptr)
    lib.ss_free(ptr)
    return text


ha, hb = lib.ss_open(with_ix.encode()), lib.ss_open(without_ix.encode())
assert ha and hb, "ss_open failed"
for labels in (None, [], ["kids"], ["kids", "guests"]):
    for method, params in requests:
        p = dict(params)
        if labels is not None:
            p["principal_labels"] = labels
        name = "ss_profile" if method == "profile" else "ss_folder_profile"
        compare(f"abi {labels} {method} {params}", abi(ha, name, p), abi(hb, name, p))

# With the label: the hidden files are seen (so the probe could have failed).
seen = abi(ha, "ss_folder_profile", {"principal_labels": ["adults"]})
unseen = abi(ha, "ss_folder_profile", {"principal_labels": []})
print("with label adults, folder_profile:", seen.decode()[:900])
print("without label, folder_profile:   ", unseen.decode()[:900])
moved = [f"{r}/{p}" for r, p in VISIBLE
         if abi(ha, "ss_profile", {"root_id": r, "path": p, "principal_labels": ["adults"]})
         != abi(ha, "ss_profile", {"root_id": r, "path": p, "principal_labels": []})]
print("visible records that change when the label is given:", moved)
lib.ss_close(ha)
lib.ss_close(hb)
print(f"TOTAL comparisons {total}, differences {diffs}")
