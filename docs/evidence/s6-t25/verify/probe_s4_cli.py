"""S6-T25 verifier, S4 through searchd: import-json, index --generation,
apply --expect-generation, serve (JSON-RPC apply_changes) and mcp
(tools/call apply_changes), each as a real process, for main's and the head's
builds (ReleaseSmall and Debug). Then the next free number after the largest
accepted one, and the Python reference with the same numbers.

usage: python3 -I probe_s4_cli.py <repo> <scratch> <label>=<searchd> ...
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO, SCRATCH = Path(sys.argv[1]), Path(sys.argv[2])
BINS = [a.split("=", 1) for a in sys.argv[3:]]
BASE = SCRATCH / "s4cli"
if BASE.exists():
    sys.exit(f"{BASE} exists: give a fresh scratch folder")
BASE.mkdir(parents=True)
LIMIT = 2**63 - 1


def payload(token):
    return ('{"format_version":1,"generation":' + token + ',"analyzer_id":"ascii-alnum-v1",'
            '"embedding_model_id":"none","documents":[{"id":"one","path":"a.md","start_line":1,'
            '"end_line":1,"text":"alpha beta","vector":[]}]}')


def snap(d: Path):
    if not d.exists():
        return None
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:12] for p in sorted(d.iterdir()) if p.is_file()}


def run(binary, cwd, *args, stdin=""):
    p = subprocess.run([binary, *args], cwd=cwd, capture_output=True, input=stdin.encode(), timeout=60)
    err = p.stderr.decode("utf-8", "backslashreplace")
    lines = err.splitlines()
    first = lines[0] if lines else ""
    return p.returncode, p.stdout.decode(), first, len(lines)


def fmt(r):
    rc, out, first, n = r
    return f"rc={rc} stdout={len(out)}B stderr[{n}]={first[:230]!r}"


IMPORT_TOKENS = ["9223372036854775807", "9223372036854775808", "18446744073709551615", "18446744073709551616",
                 "1" + "0" * 400, "1e19", '"9223372036854775808"', "9223372036854775808.0", "-1", "2.5", "0"]
FLAG_VALUES = ["9223372036854775807", "9223372036854775808", "18446744073709551615", "18446744073709551616",
               "0009223372036854775808", "0009223372036854775807", "9" * 400, "+5", "-1", "1e19", "", "5 ",
               "٥", "0"]
EXPECT_TOKENS = ["9223372036854775807", "9223372036854775808", "18446744073709551616", "1" + "0" * 60, "1e19", "-1"]

for label, binary in BINS:
    print(f"===== {label}")
    w = BASE / label
    (w / "docs").mkdir(parents=True)
    (w / "docs" / "a.md").write_text("alpha beta\n")
    (w / "c.json").write_text('{"changes":[{"op":"remove","root_id":"r-legacy","path":"a.md"}]}')
    # import-json: into a directory at generation 1 and into a new one
    for i, tok in enumerate(IMPORT_TOKENS):
        (w / f"p{i}.json").write_text(payload(tok))
        (w / "base1.json").write_text(payload("1"))
        old = f"imp-old-{i}"
        run(binary, w, "import-json", old, "base1.json")
        before = snap(w / old)
        r_old = run(binary, w, "import-json", old, f"p{i}.json")
        r_new = run(binary, w, "import-json", f"imp-new-{i}", f"p{i}.json")
        print(f"import-json {tok[:30]:32} old: {fmt(r_old)} unchanged={snap(w / old) == before}")
        print(f"{'':44} new: {fmt(r_new)} left={snap(w / f'imp-new-{i}')}")
    # index --generation and apply --expect-generation
    for i, val in enumerate(FLAG_VALUES):
        r = run(binary, w, "index", "docs", "--out", f"ix-{i}", "--generation", val)
        print(f"index --generation {val[:30]!r:34} {fmt(r)} out-created={(w / f'ix-{i}').exists()}")
    run(binary, w, "index", "docs", "--out", "ap")
    before = snap(w / "ap")
    for val in FLAG_VALUES:
        r = run(binary, w, "apply", "ap", "--changes", "c.json", "--expect-generation", val)
        print(f"apply --expect-generation {val[:30]!r:34} {fmt(r)} unchanged={snap(w / 'ap') == before}")
    r = run(binary, w, "apply", "nowhere", "--changes", "c.json", "--expect-generation", "9223372036854775808")
    print(f"apply new dir --expect-generation 2^63: {fmt(r)} created={(w / 'nowhere').exists()}")
    # RPC and MCP apply_changes
    run(binary, w, "index", "docs", "--out", "srv")
    before = snap(w / "srv")
    for tok in EXPECT_TOKENS:
        req = ('{"jsonrpc":"2.0","id":1,"method":"apply_changes","params":{"expect_generation":' + tok
               + ',"changes":[{"op":"remove","root_id":"r-legacy","path":"a.md"}]}}\n')
        r = run(binary, w, "serve", "srv", "--allow-write", stdin=req)
        print(f"rpc apply_changes expect_generation {tok[:30]:32} {r[1].strip()[:200]} unchanged={snap(w / 'srv') == before}")
        mreq = ('{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},'
                '"clientInfo":{"name":"probe","version":"1"}}}\n{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
                '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"apply_changes","arguments":{"expect_generation":'
                + tok + ',"changes":[{"op":"remove","root_id":"r-legacy","path":"a.md"}]}}}\n')
        r = run(binary, w, "mcp", "srv", "--allow-write", stdin=mreq)
        last = r[1].strip().splitlines()[-1] if r[1].strip() else ""
        print(f"mcp apply_changes expect_generation {tok[:30]:32} {last[:260]} unchanged={snap(w / 'srv') == before}")
    # the next free number after the largest accepted one
    r = run(binary, w, "index", "docs", "--out", "big", "--generation", str(LIMIT))
    print(f"index --generation LIMIT: {fmt(r)} stdout={r[1].strip()[:120]!r}")
    r = run(binary, w, "index", "docs", "--out", "big")
    print(f"index again (next free): {fmt(r)} stdout={r[1].strip()[:120]!r}")
    r = run(binary, w, "apply", "big", "--changes", "c.json", "--json")
    print(f"apply (next free): {fmt(r)} generation={json.loads(r[1])['generation'] if r[0] == 0 else None}")
    r = run(binary, w, "serve", "big", stdin='{"jsonrpc":"2.0","id":1,"method":"index_status","params":{}}\n')
    print(f"rpc index_status: generation={json.loads(r[1])['result']['generation'] if r[1] else None}")
    r = run(binary, w, "apply", "big", "--changes", "c.json", "--expect-generation", str(2**63 + 1))
    print(f"apply --expect-generation <its own generation 2^63+1>: {fmt(r)}")
    r = run(binary, w, "find", "big", "alpha", "--json")
    print(f"find: rc={r[0]} {r[1].strip()[:160]}")
    files = sorted(snap(w / "big"))
    print(f"files: {files}")

# The Python reference with the same numbers
print("===== Python reference")
sys.path.insert(0, str(REPO / "src"))
from search_platform import folders, interchange  # noqa: E402
for n in [LIMIT, LIMIT + 1, 2**64 - 1, 2**64, 10**400, -1, 0, 2.5, 5.0, 1e19, True, "5"]:
    try:
        g = interchange.build_interchange({"chunks": []}, generation=n)["generation"]
        out = f"generation {g}"
    except Exception as e:  # noqa: BLE001
        out = f"{type(e).__name__}: {e}"
    print(f"build_interchange generation={str(n)[:30]:32} {out}")
for n in [LIMIT, LIMIT + 1, 2**64, 10**60, 1e19, -1, 5.0, "5", True, float("inf")]:
    try:
        out = f"accepted, expect={folders.parse_request({'expect_generation': n, 'changes': []})[0]}"
    except folders.ApplyError as e:
        out = f"{e.code}: {e}"
    print(f"parse_request expect_generation={str(n)[:30]:32} {out}")
ref_docs = BASE / "ref-docs"
ref_docs.mkdir()
(ref_docs / "a.md").write_text("alpha beta\n")
subprocess.run([sys.executable, str(REPO / "search.py"), "index", str(ref_docs), "--out", str(BASE / "ref.json")],
               capture_output=True, check=True)
for val in ["9223372036854775807", "9223372036854775808", "+5", "0005", "1e19", "-1", "9" * 400]:
    p = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); "
                        "from search_platform import interchange; sys.exit(interchange.main(sys.argv[2:]))",
                        str(REPO / "src"), str(BASE / "ref.json"), "--out", str(BASE / "x.json"), "--generation", val],
                       capture_output=True, text=True)
    last = (p.stderr.strip().splitlines() or [""])[-1]
    out = p.stdout.replace("\n", " ")[:120]
    print(f"interchange --generation {val[:30]!r:34} rc={p.returncode} stdout={out!r} stderr-last={last[:160]!r}")
