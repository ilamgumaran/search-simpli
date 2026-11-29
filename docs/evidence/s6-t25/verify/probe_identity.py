"""S6-T25 verifier, ruling 6: existing answers byte for byte, head against main.

usage: python3 -I probe_identity.py <scratch> <main searchd> <head searchd> <main dylib> <head dylib> [seed]

A corpus generated here (seeded: ASCII words, Tamil, accents, Markdown headings,
source-like files, a CRLF file, 400 files in nested folders), indexed by both
builds (every index file compared), then the same calls through both `searchd`
builds over one index: query (plain, --json, --top-k, both, filename), evidence,
find (three modes, pages), scan (literal, regex, insensitive, word, glob),
search over the folder, list-files, roots, outline, read-span, an `index
--update` after edits, a JSON-RPC session and an MCP session (stdout, stderr,
exit code compared). Then `ss_query`, `ss_find` and `ss_scan` through ctypes on
both dylibs. Every difference is printed.
"""
import ctypes
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

# The C ABI
def lib(path):
    l = ctypes.CDLL(str(path))
    l.ss_open.restype = ctypes.c_void_p
    l.ss_open.argtypes = [ctypes.c_char_p]
    for fn in ("ss_query",):
        getattr(l, fn).restype = ctypes.c_void_p
    l.ss_query.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_char_p]
    for fn in ("ss_find", "ss_scan"):
        getattr(l, fn).restype = ctypes.c_void_p
        getattr(l, fn).argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    l.ss_free.argtypes = [ctypes.c_void_p]
    l.ss_last_error.restype = ctypes.c_char_p
    return l


def take(l, ptr):
    if not ptr:
        return b"NULL " + (l.ss_last_error() or b"")
    out = ctypes.cast(ptr, ctypes.c_char_p).value
    l.ss_free(ptr)
    return out

def abi_child(lib_path, plan_path, out_path):
    """All ABI answers of one dylib, in its own process."""
    plan = json.loads(Path(plan_path).read_text())
    l = lib(lib_path)
    h = l.ss_open(plan["index"].encode())
    with open(out_path, "wb") as out:
        for q in plan["queries"]:
            for opts in (None, b'{"search_field":"both"}', b'{"search_field":"filename"}', b'{"path_prefix":"notes/"}'):
                out.write(take(l, l.ss_query(h, q.encode(), None, 0, 5, opts)) + b"\n")
            for req in ({"query": q}, {"query": q, "mode": "prefix", "page_size": 3}):
                out.write(take(l, l.ss_find(h, json.dumps(req).encode())) + b"\n")
        for pat in plan["patterns"]:
            out.write(take(l, l.ss_scan(h, json.dumps({"pattern": pat}).encode())) + b"\n")


if len(sys.argv) > 1 and sys.argv[1] == "--abi-child":
    abi_child(*sys.argv[2:5])
    sys.exit(0)


SCRATCH, MAIN, HEAD, MAIN_LIB, HEAD_LIB = (Path(a) for a in sys.argv[1:6])
SEED = int(sys.argv[6]) if len(sys.argv) > 6 else 20261129
BASE = SCRATCH / f"identity-{SEED}"
if BASE.exists():
    sys.exit(f"{BASE} exists: give a fresh scratch folder")
BASE.mkdir(parents=True)
rng = random.Random(SEED)

ASCII = ("alpha beta gamma delta orchard bottle river system systems index search query engine hybrid "
         "lexical ranking fusion budget cursor page token analyzer chunk folder note invoice amount "
         "total code parse error warning value report").split()
TAMIL = "தமிழ் மொழி கணினி தேடல் அறிவு புத்தகம் நூலகம் பள்ளி மாணவர் ஆசிரியர்".split()
ACCENT = "café résumé naïve façade élan Zürich São Ñandú".split()
WORDS = ASCII * 3 + TAMIL + ACCENT


def sentence(n):
    return " ".join(rng.choice(WORDS) for _ in range(n))


corpus = BASE / "corpus"
for i in range(400):
    sub = corpus / rng.choice(["", "notes", "notes/deep", "src", "tamil", "mixed/a", "mixed/b"])
    sub.mkdir(parents=True, exist_ok=True)
    kind = rng.random()
    if kind < 0.4:
        body = "".join(f"{'#' * rng.randint(1, 3)} {sentence(3)}\n\n{sentence(rng.randint(5, 60))}\n\n"
                       for _ in range(rng.randint(1, 6)))
        name = f"doc{i}.md"
    elif kind < 0.6:
        body = "".join(f"def f{j}(x):\n    return x + {rng.randint(0, 999)}  # {sentence(4)}\n" for j in range(rng.randint(2, 30)))
        name = f"mod{i}.py"
    elif kind < 0.7:
        body = "\r\n".join(sentence(8) for _ in range(rng.randint(1, 20))) + "\r\n"
        name = f"crlf{i}.txt"
    else:
        body = "\n".join(sentence(rng.randint(3, 20)) for _ in range(rng.randint(1, 40))) + "\n"
        name = f"{rng.choice(WORDS)}-{i}.txt"
    (sub / name).write_text(body, encoding="utf-8")

diffs = []
count = {"calls": 0}


def run(binary, *args, stdin=None, cwd=BASE):
    p = subprocess.run([str(binary), *args], cwd=cwd, capture_output=True, input=stdin, timeout=120)
    return p.returncode, p.stdout, p.stderr


def compare(label, *args, stdin=None):
    count["calls"] += 1
    m = run(MAIN, *args, stdin=stdin)
    h = run(HEAD, *args, stdin=stdin)
    if m != h:
        diffs.append(label)
        print(f"DIFF {label}: rc {m[0]}/{h[0]} stdout {len(m[1])}/{len(h[1])} stderr {m[2][:200]!r} / {h[2][:200]!r}")
    return h


# Index by both builds: every file compared
for flags, tag in (([], "plain"), (["--filename-index"], "fn")):
    run(MAIN, "index", "corpus", "--out", f"idx-main-{tag}", *flags)
    run(HEAD, "index", "corpus", "--out", f"idx-head-{tag}", *flags)
    a, b = BASE / f"idx-main-{tag}", BASE / f"idx-head-{tag}"
    names = sorted(p.name for p in a.iterdir())
    same = names == sorted(p.name for p in b.iterdir()) and all((a / n).read_bytes() == (b / n).read_bytes() for n in names)
    print(f"index {tag}: {len(names)} files, identical={same}")
    if not same:
        diffs.append(f"index {tag}")
shutil.copytree(BASE / "idx-main-plain", BASE / "idx")
shutil.copytree(BASE / "idx-main-fn", BASE / "idxf")

queries = [sentence(rng.randint(1, 4)) for _ in range(120)] + TAMIL + ACCENT + [
    "", "   ", "zzzz", "\"exact phrase\"", "syst*", "a" * 300, "OR AND NOT", "-alpha", "x:y"]
for q in queries:
    compare(f"query {q!r}", "query", "idx", q)
    compare(f"query --json {q!r}", "query", "idx", q, "--json", "--top-k", "7")
    compare(f"evidence {q!r}", "evidence", "idx", q, "--top-k", "3")
    compare(f"query both {q!r}", "query", "idxf", q, "--search-field", "both")
    compare(f"query filename {q!r}", "query", "idxf", q, "--search-field", "filename", "--json")
for q in queries[:80]:
    for mode in ("words", "phrase", "prefix"):
        h = compare(f"find {mode} {q!r}", "find", "idx", q, "--mode", mode, "--json", "--page-size", "5")
        if h[0] == 0:
            cur = json.loads(h[1]).get("next_cursor")
            if cur:
                compare(f"find page 2 {mode} {q!r}", "find", "idx", q, "--mode", mode, "--json", "--page-size", "5", "--cursor", cur)
pats = [rng.choice(WORDS) for _ in range(40)] + ["return x", r"\d+", r"f\d+\(", "ALPHA", "தமிழ்", "café", r"(?i)beta", "[", ""]
for pat in pats:
    compare(f"scan {pat!r}", "scan", "idx", pat, "--json")
    compare(f"scan regex {pat!r}", "scan", "idx", pat, "--regex", "--json", "--page-size", "50")
    compare(f"scan word insensitive {pat!r}", "scan", "idx", pat, "--word", "--case", "insensitive", "--glob", "*.md")
    compare(f"scan folder {pat!r}", "scan", "--folder", "corpus", pat, "--page-size", "100")
for q in queries[:30]:
    compare(f"search {q!r}", "search", "corpus", q, "--json")
    compare(f"search evidence {q!r}", "search", "corpus", q, "--evidence", "--search-field", "both")
compare("list-files", "list-files", "idx", "--json", "--page-size", "1000")
compare("list-files prefix", "list-files", "idx", "--prefix", "notes/")
compare("roots", "roots", "idx", "--json")
files = json.loads(run(HEAD, "list-files", "idx", "--json", "--page-size", "1000")[1])["files"]
for f in files[:60]:
    compare(f"outline {f['path']}", "outline", "idx", f["root_id"], f["path"], "--json")
    compare(f"read-span {f['path']}", "read-span", "idx", f["root_id"], f["path"], "1", "3", "--context", "2")
compare("read-span missing", "read-span", "idx", "r-legacy", "nope.md", "1", "1")

# index --update after edits, by both builds on copies
for label, binary in (("main", MAIN), ("head", HEAD)):
    shutil.copytree(BASE / "corpus", BASE / f"corpus-{label}")
    shutil.copytree(BASE / "idx", BASE / f"upd-{label}")
for label in ("main", "head"):
    c = BASE / f"corpus-{label}"
    victims = sorted(p for p in c.rglob("*") if p.is_file())
    victims[0].unlink()
    victims[1].write_text("changed text alpha\n")
    (c / "new-file.md").write_text("# New\nnew orchard words\n")
mu = run(MAIN, "index", "corpus-main", "--out", "upd-main", "--update")
hu = run(HEAD, "index", "corpus-head", "--out", "upd-head", "--update")
same_report = (mu[0], mu[1].replace(b"corpus-main", b"C"), mu[2]) == (hu[0], hu[1].replace(b"corpus-head", b"C"), hu[2])
a, b = BASE / "upd-main", BASE / "upd-head"
same_files = sorted(p.name for p in a.iterdir()) == sorted(p.name for p in b.iterdir()) and all(
    (a / p.name).read_bytes() == (b / p.name).read_bytes() for p in a.iterdir())
print(f"index --update: report identical={same_report}, files identical={same_files}")
if not (same_report and same_files):
    diffs.append("index --update")

# JSON-RPC and MCP sessions
rpc = []
for i, q in enumerate(queries[:40]):
    rpc.append({"jsonrpc": "2.0", "id": i, "method": "search_knowledge", "params": {"query": q, "top_k": 3}})
rpc += [
    {"jsonrpc": "2.0", "id": 100, "method": "index_status", "params": {}},
    {"jsonrpc": "2.0", "id": 101, "method": "list_sources", "params": {}},
    {"jsonrpc": "2.0", "id": 102, "method": "find", "params": {"query": "alpha"}},
    {"jsonrpc": "2.0", "id": 103, "method": "scan", "params": {"pattern": "beta"}},
    {"jsonrpc": "2.0", "id": 104, "method": "list_files", "params": {"page_size": 3}},
    {"jsonrpc": "2.0", "id": 105, "method": "roots", "params": {}},
    {"jsonrpc": "2.0", "id": 106, "method": "outline", "params": {"root_id": files[0]["root_id"], "path": files[0]["path"]}},
    {"jsonrpc": "2.0", "id": 107, "method": "read_span", "params": {"root_id": files[0]["root_id"], "path": files[0]["path"], "start_line": 1, "end_line": 2}},
    {"jsonrpc": "2.0", "id": 108, "method": "apply_changes", "params": {"changes": []}},
    {"jsonrpc": "2.0", "id": 109, "method": "nope", "params": {}},
    {"jsonrpc": "2.0", "id": 110, "method": "read_chunk", "params": {"chunk_id": "0000"}},
]
rpc_text = ("\n".join(json.dumps(r) for r in rpc) + "\n{not json\n\n").encode()
compare("serve session", "serve", "idx", stdin=rpc_text)
compare("serve session labels", "serve", "idx", "--roots", "r-legacy", "--labels", "a,b", stdin=rpc_text)
compare("serve --allow-write session (no change)", "serve", "idx", "--allow-write", stdin=b'{"jsonrpc":"2.0","id":1,"method":"index_status","params":{}}\n')
mcp = [
    {"jsonrpc": "2.0", "id": 0, "method": "tools/list", "params": {}},
    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "p", "version": "1"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    {"jsonrpc": "2.0", "id": 3, "method": "resources/list", "params": {}},
    {"jsonrpc": "2.0", "id": 4, "method": "ping"},
] + [{"jsonrpc": "2.0", "id": 10 + i, "method": "tools/call", "params": {"name": "search_knowledge", "arguments": {"query": q}}}
     for i, q in enumerate(queries[:20])] + [
    {"jsonrpc": "2.0", "id": 50, "method": "tools/call", "params": {"name": "find", "arguments": {"query": "beta"}}},
    {"jsonrpc": "2.0", "id": 51, "method": "tools/call", "params": {"name": "scan", "arguments": {"pattern": "gamma"}}},
    {"jsonrpc": "2.0", "id": 52, "method": "tools/call", "params": {"name": "nope", "arguments": {}}},
    {"jsonrpc": "2.0", "id": 53, "method": "initialize", "params": {}},
]
mcp_text = ("\n".join(json.dumps(r) for r in mcp) + "\n").encode()
compare("mcp session", "mcp", "idx", stdin=mcp_text)
compare("mcp --baseline session", "mcp", "idx", "--baseline", stdin=mcp_text)
compare("mcp --allow-write session", "mcp", "idx", "--allow-write", stdin=mcp_text)

plan = BASE / "abi-plan.json"
plan.write_text(json.dumps({"index": str(BASE / "idxf"), "queries": queries, "patterns": pats}))
dumps = []
for tag, path in (("main", MAIN_LIB), ("head", HEAD_LIB)):
    out = BASE / f"abi-{tag}.txt"
    subprocess.run([sys.executable, "-I", __file__, "--abi-child", str(path), str(plan), str(out)], check=True)
    dumps.append(out.read_bytes().split(b"\n"))
abi_calls = len(dumps[0]) - 1
for i, (a, b) in enumerate(zip(*dumps)):
    if a != b:
        diffs.append(f"abi answer {i}")
        print(f"DIFF abi answer {i}: {a[:120]!r} / {b[:120]!r}")
if len(dumps[0]) != len(dumps[1]):
    diffs.append("abi answer count")

print(f"seed {SEED}: {count['calls']} searchd calls (each by both builds), {abi_calls} ABI calls (each on both dylibs), "
      f"{len(diffs)} differences")
for d in diffs:
    print("  differs:", d)
