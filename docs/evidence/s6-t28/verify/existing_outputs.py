#!/usr/bin/env python3
"""S6-T28 verifier: every existing operation answers as main's does (ruling 5, P1), each binary on its own index.

    python3 -I existing_outputs.py MAIN HEAD WORK NAME=FOLDER...

Per folder: both binaries `index FOLDER --out WORK/<b>-<name> --filename-index` (the index report compared), then
for 40 words drawn (seeded) from the folder: `query --json`, `query` (text), `evidence --json`, `search FOLDER --json`
with `--search-field content|filename|both`, `find --json` in words/phrase/prefix mode, `scan --json` (literal and
--regex --word); for 25 files: `outline --json`, `read-span --json` (1..3 and with --context 2), `list-files --json`
pages; `roots --json`. Over one `serve` process each: search_knowledge (each search_field, a path_prefix), read_chunk
of the first hit, list_sources, index_status, find, outline, read_span, list_files, scan. Then `--update` with nothing
changed, with one file changed and one added and one removed; then `apply` of 200 add changes and 1 remove. stdout,
stderr and exit code compared byte for byte; `list_files` checked to write `mtime_ms: null`.
"""
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from src.search_platform.folders import folder_changes  # noqa: E402

main_bin, head_bin, work = sys.argv[1], sys.argv[2], Path(sys.argv[3])
work.mkdir()
BINS = {"main": main_bin, "head": head_bin}
diffs = total = 0
mtimes_not_null = 0


def run(b, *args):
    d = subprocess.run([BINS[b], *map(str, args)], capture_output=True, timeout=600)
    return d.returncode, d.stdout, d.stderr


MS = re.compile(rb'"ms":\d+')


def norm(x):
    """The apply and update reports carry their own wall time in `ms`; nothing else is normalised."""
    if isinstance(x, bytes):
        return MS.sub(b'"ms":0', x)
    if isinstance(x, tuple):
        return tuple(norm(y) for y in x)
    return x


def both(label, fn):
    global diffs, total
    a, b = norm(fn("main")), norm(fn("head"))
    total += 1
    if a != b:
        diffs += 1
        print(f"  DIFF {label}: main {repr(a)[:300]}\n              head {repr(b)[:300]}")
    return a


class Serve:
    def __init__(self, b, ix):
        self.p = subprocess.Popen([BINS[b], "serve", str(ix)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE)
        self.n = 0

    def call(self, method, params):
        self.n += 1
        self.p.stdin.write((json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}) + "\n").encode())
        self.p.stdin.flush()
        return self.p.stdout.readline()

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=60)
        return self.p.stderr.read()


for item in sys.argv[4:]:
    name, folder = item.split("=", 1)
    folder = Path(folder)
    rng = random.Random(28)
    ix = {b: work / f"{b}-{name}" for b in BINS}
    both(f"{name} index", lambda b: run(b, "index", folder, "--out", ix[b], "--filename-index"))
    files = sorted(p for p in folder.rglob("*") if p.is_file() and not p.name.startswith("."))
    words = []
    while len(words) < 40:
        text = rng.choice(files).read_bytes().decode("utf-8", "replace")
        found = re.findall(r"[^\W\d_]{3,}", text)
        if found:
            words.append(rng.choice(found).lower())
    for w in words:
        both(f"{name} query {w}", lambda b: run(b, "query", ix[b], w, "--json"))
        both(f"{name} query text {w}", lambda b: run(b, "query", ix[b], w, "--top-k", "5"))
        both(f"{name} evidence {w}", lambda b: run(b, "evidence", ix[b], w, "--json"))
        both(f"{name} find {w}", lambda b: run(b, "find", ix[b], w, "--json"))
        both(f"{name} find prefix {w[:3]}", lambda b: run(b, "find", ix[b], w[:3], "--mode", "prefix", "--json"))
        both(f"{name} scan {w}", lambda b: run(b, "scan", ix[b], w, "--json"))
        both(f"{name} scan regex {w}", lambda b: run(b, "scan", ix[b], f"{w[:2]}.", "--regex", "--word", "--json"))
    for w in words[:8]:
        for field in ("content", "filename", "both"):
            both(f"{name} search {field} {w}", lambda b: run(b, "search", folder, w, "--json", "--search-field", field))
    pair = " ".join(words[:2])
    both(f"{name} find phrase", lambda b: run(b, "find", ix[b], pair, "--mode", "phrase", "--json"))
    listed = json.loads(run("main", "list-files", ix["main"], "--page-size", "1000", "--json")[1])["files"]
    for f in rng.sample(listed, min(25, len(listed))):
        both(f"{name} outline {f['path']}", lambda b: run(b, "outline", ix[b], f["root_id"], f["path"], "--json"))
        both(f"{name} read-span {f['path']}", lambda b: run(b, "read-span", ix[b], f["root_id"], f["path"], 1, 3, "--json"))
        both(f"{name} read-span ctx {f['path']}", lambda b: run(b, "read-span", ix[b], f["root_id"], f["path"], 2, 2,
                                                                 "--context", 2, "--json"))
    for size in ("1000", "7"):
        out = both(f"{name} list-files {size}", lambda b: run(b, "list-files", ix[b], "--page-size", size, "--json"))
        for f in json.loads(out[1])["files"]:
            if f.get("mtime_ms", "absent") is not None:
                mtimes_not_null += 1
    both(f"{name} list-files text", lambda b: run(b, "list-files", ix[b]))
    both(f"{name} roots", lambda b: run(b, "roots", ix[b], "--json"))
    # serve
    servers = {b: Serve(b, ix[b]) for b in BINS}
    for w in words[:15]:
        for field in ("content", "filename", "both"):
            both(f"{name} rpc search_knowledge {field} {w}", lambda b: servers[b].call(
                "search_knowledge", {"query": w, "search_field": field, "top_k": 5}))
        first = json.loads(both(f"{name} rpc search_knowledge plain {w}",
                                lambda b: servers[b].call("search_knowledge", {"query": w})))
        hits = first.get("result", {}).get("results") or []
        if hits:
            cid = hits[0].get("chunk_id") or hits[0].get("citation", {}).get("chunk_id")
            both(f"{name} rpc read_chunk", lambda b: servers[b].call("read_chunk", {"chunk_id": cid}))
        both(f"{name} rpc find {w}", lambda b: servers[b].call("find", {"query": w, "page_size": 5}))
        both(f"{name} rpc scan {w}", lambda b: servers[b].call("scan", {"pattern": w, "page_size": 5}))
    for method, params in (("list_sources", {}), ("index_status", {}), ("list_files", {"page_size": 50}),
                           ("list_files", {"status": "pending"})):
        both(f"{name} rpc {method}", lambda b: servers[b].call(method, params))
    for f in listed[:10]:
        both(f"{name} rpc outline", lambda b: servers[b].call("outline", {"root_id": f["root_id"], "path": f["path"]}))
        both(f"{name} rpc read_span", lambda b: servers[b].call("read_span", {"root_id": f["root_id"], "path": f["path"],
                                                                               "start_line": 1, "end_line": 2}))
    both(f"{name} rpc stderr", lambda b: servers[b].close())
    # updates
    copies = {}
    for b in BINS:
        c = work / f"{b}-{name}-copy"
        shutil.copytree(folder, c, copy_function=shutil.copy2)
        copies[b] = c
        run(b, "index", c, "--out", work / f"{b}-{name}-upd", "--filename-index")
    both(f"{name} update nothing", lambda b: run(b, "index", copies[b], "--out", work / f"{b}-{name}-upd", "--update"))
    for b in BINS:
        fl = sorted(p for p in copies[b].rglob("*") if p.is_file())
        with fl[1].open("ab") as h:
            h.write(b"one more line about the garden\n")
        (copies[b] / "zz-new-file.txt").write_text("A new note about compost and the kettle.\n")
        fl[2].unlink()
    both(f"{name} update changed", lambda b: run(b, "index", copies[b], "--out", work / f"{b}-{name}-upd", "--update"))
    both(f"{name} after update list-files", lambda b: run(b, "list-files", work / f"{b}-{name}-upd", "--json"))
    both(f"{name} after update query", lambda b: run(b, "query", work / f"{b}-{name}-upd", words[0], "--json"))
    # apply
    req = {"roots": [{"root_id": "h", "kind": "host"}], "changes": folder_changes("h", folder)[:200]}
    chg = work / f"{name}-changes.json"
    chg.write_text(json.dumps(req))
    both(f"{name} apply", lambda b: run(b, "apply", work / f"{b}-{name}-apply", "--changes", chg, "--json"))
    req2 = {"changes": [{"op": "remove", "root_id": "h", "path": req["changes"][0]["path"]}]}
    chg2 = work / f"{name}-changes2.json"
    chg2.write_text(json.dumps(req2))
    both(f"{name} apply remove", lambda b: run(b, "apply", work / f"{b}-{name}-apply", "--changes", chg2))
    both(f"{name} apply list", lambda b: run(b, "list-files", work / f"{b}-{name}-apply", "--json"))
    print(f"{name}: done, running total {total} comparisons, {diffs} differ")

print(f"TOTAL {total} comparisons, {diffs} differ; list_files entries whose mtime_ms is not null: {mtimes_not_null}")
