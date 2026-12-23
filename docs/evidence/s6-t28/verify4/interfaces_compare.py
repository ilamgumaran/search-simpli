#!/usr/bin/env python3
"""S6-T28 verifier, fourth pass (V2): `profile` and `folder_profile` answer alike from 138e57d's builds and rework 4's
(4bf9cb6), on the command line (--json and text), `serve` (stdin), `mcp` and the C ABI.

    python3 -I interfaces_compare.py OLD_SEARCHD NEW_SEARCHD OLD_LIB NEW_LIB PRIVACY_INDEX INDEX...

PRIVACY_INDEX is the first pass's three-root index with hidden files (verify/make_privacy_changes.py); its requests
are the privacy probe's (visible, hidden, absent and malformed paths; prefixes; root sets; principal labels; server
scopes). Each further INDEX adds a `profile` request for every file `list-files` names and `folder_profile` with no
prefix and with each first path component. Both builds open the same index folder; every answer (stdout, stderr and
exit code on the command line) is compared byte for byte. The C ABI runs each library in its own child process.
"""
import ctypes
import json
import subprocess
import sys

VISIBLE = [("pub", "notes/garden.md"), ("pub", "notes/kettle.txt"), ("pub", "notes/budget.csv"), ("pub", "notes/plan"),
           ("pub", "logs/app.log"), ("pub", "readme.txt"), ("work", "plan.txt"), ("work", "copy.txt"),
           ("work", "notes/minutes.md")]
HIDDEN = [("pub", "notes/kettle-copy.txt"), ("pub", "notes/tamil.txt"), ("pub", "secret/diary.md"),
          ("pub", "notes/empty-hidden.txt"), ("pub", "notes/pla"), ("work", "notes/minutes-private.md"),
          ("fam", "letters/kettle.txt"), ("fam", "letters/garden.md"), ("fam", "notes/garden.md"),
          ("fam", "letters/later.txt"), ("pub", "notes/pending-hidden.txt")]
ABSENT = [("pub", "notes/never.txt"), ("nope", "x.txt"), ("fam", "letters/never.txt")]
PATHS = VISIBLE + HIDDEN + ABSENT + [("pub", "../pub/notes/kettle.txt"), ("pub", "/notes/kettle.txt"),
                                     ("pub", "notes//kettle.txt"), ("pub", "x" * 5000), ("pub", ""), ("", "notes/kettle.txt")]
PREFIXES = [None, "", "notes", "notes/", "notes/k", "secret", "secret/diary.md", "letters", "../", "/", "zz", "N"]
ROOTSETS = [None, ["pub"], ["fam"], ["pub", "work", "fam"], [], ["nope"]]
SERVER_FLAGS = [[], ["--labels", "kids"], ["--roots", "pub,work"], ["--roots", "pub,work,fam", "--labels", "kids,guests"]]


def abi_child(lib_path, ix, requests_json):
    lib = ctypes.CDLL(lib_path)
    lib.ss_open.restype = ctypes.c_void_p
    lib.ss_open.argtypes = [ctypes.c_char_p]
    for name in ("ss_profile", "ss_folder_profile"):
        getattr(lib, name).restype = ctypes.c_void_p
        getattr(lib, name).argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    lib.ss_free.argtypes = [ctypes.c_void_p]
    lib.ss_last_error.restype = ctypes.c_char_p
    lib.ss_close.argtypes = [ctypes.c_void_p]
    h = lib.ss_open(ix.encode())
    assert h, "ss_open failed"
    out = []
    for method, params in json.loads(open(requests_json, encoding="utf-8").read()):
        ptr = getattr(lib, "ss_profile" if method == "profile" else "ss_folder_profile")(h, json.dumps(params).encode())
        if not ptr:
            out.append("NULL " + (lib.ss_last_error() or b"").decode("utf-8", "replace"))
            continue
        out.append(ctypes.string_at(ptr).decode("utf-8", "replace"))
        lib.ss_free(ptr)
    lib.ss_close(h)
    print(json.dumps(out))


if len(sys.argv) > 1 and sys.argv[1] == "--abi-child":
    abi_child(*sys.argv[2:5])
    sys.exit(0)

old_bin, new_bin, old_lib, new_lib, priv_ix, *more = sys.argv[1:]
diffs = total = 0
by_where = {}


def compare(where, a, b):
    global diffs, total
    total += 1
    kind = where.split(" ")[0]
    by_where[kind] = by_where.get(kind, 0) + 1
    if a != b:
        diffs += 1
        print(f"DIFF {where}\n  old: {a[:300]!r}\n  new: {b[:300]!r}")


def requests_for(ix, privacy):
    reqs = []
    if privacy:
        for root, path in PATHS:
            reqs.append(("profile", {"root_id": root, "path": path}))
            reqs.append(("profile", {"root_id": root, "path": path, "roots": ["pub", "work", "fam"]}))
        for prefix in PREFIXES:
            for roots in ROOTSETS:
                p = {}
                if prefix is not None:
                    p["path_prefix"] = prefix
                if roots is not None:
                    p["roots"] = roots
                reqs.append(("folder_profile", p))
        return reqs
    files, cursor = [], None
    while True:
        args = [old_bin, "list-files", ix, "--json", "--page-size", "100"] + (["--cursor", cursor] if cursor else [])
        page = json.loads(subprocess.run(args, capture_output=True, text=True, check=True).stdout)
        files += [(r["root_id"], r["path"]) for r in page["files"]]
        cursor = page.get("next_cursor")
        if not cursor:
            break
    assert files, ix
    for root, path in files:
        reqs.append(("profile", {"root_id": root, "path": path}))
    reqs.append(("folder_profile", {}))
    for top in sorted({p.split("/")[0] for _, p in files}):
        reqs.append(("folder_profile", {"path_prefix": top}))
    return reqs


def cli(binary, ix, method, params, json_flag):
    if method == "profile":
        args = [binary, "profile", ix, params["root_id"], params["path"], *json_flag]
    else:
        args = [binary, "folder-profile", ix, *json_flag]
        if params.get("roots") is not None:
            if not params["roots"]:
                return None
            args += ["--roots", ",".join(params["roots"])]
        if "path_prefix" in params:
            args += ["--prefix", params["path_prefix"]]
    done = subprocess.run(args, capture_output=True)
    return repr((done.returncode, done.stdout, done.stderr))


class Proc:
    def __init__(self, binary, mode, ix, flags):
        self.p = subprocess.Popen([binary, mode, ix, *flags], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE)
        self.n, self.mode = 0, mode
        if mode == "mcp":
            self.send({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
                "protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
            self.p.stdout.readline()
            self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def send(self, obj):
        self.p.stdin.write((json.dumps(obj) + "\n").encode())
        self.p.stdin.flush()

    def call(self, method, params):
        self.n += 1
        if self.mode == "mcp":
            self.send({"jsonrpc": "2.0", "id": self.n, "method": "tools/call", "params": {"name": method, "arguments": params}})
        else:
            self.send({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params})
        return self.p.stdout.readline()

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=60)
        return self.p.stderr.read()


for ix, privacy in [(priv_ix, True)] + [(m, False) for m in more]:
    name = ix.rstrip("/").split("/")[-1]
    reqs = requests_for(ix, privacy)
    before = total
    for method, params in reqs:
        for json_flag in (["--json"], []):
            a = cli(old_bin, ix, method, params, json_flag)
            if a is not None:
                compare(f"cli {name} {method} {params} {json_flag}", a, cli(new_bin, ix, method, params, json_flag))
    for mode in ("serve", "mcp"):
        for flags in (SERVER_FLAGS if privacy else [[]]):
            a, b = Proc(old_bin, mode, ix, flags), Proc(new_bin, mode, ix, flags)
            for method, params in reqs:
                compare(f"{mode} {name} {flags} {method} {params}", a.call(method, params), b.call(method, params))
                if privacy:
                    extra = dict(params, principal_labels=["kids"])
                    compare(f"{mode} {name} {flags} +labels {method} {params}", a.call(method, extra), b.call(method, extra))
            compare(f"{mode} {name} {flags} stderr", a.close(), b.close())
    abi_reqs = list(reqs)
    if privacy:
        for labels in ([], ["kids"], ["adults"]):
            abi_reqs += [(m, dict(p, principal_labels=labels)) for m, p in reqs]
    rq = f"{ix}.abi-requests.json"
    open(rq, "w", encoding="utf-8").write(json.dumps(abi_reqs))
    outs = [json.loads(subprocess.run([sys.executable, "-I", __file__, "--abi-child", lib, ix, rq], capture_output=True,
                                      text=True, check=True).stdout) for lib in (old_lib, new_lib)]
    for (method, params), a, b in zip(abi_reqs, *outs):
        compare(f"abi {name} {method} {params}", a, b)
    print(f"{name}: {len(reqs)} requests, {total - before} comparisons")
print(f"by interface: {by_where}")
print(f"TOTAL comparisons {total}, differences {diffs}")
