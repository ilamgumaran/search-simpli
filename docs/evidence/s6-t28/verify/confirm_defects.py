#!/usr/bin/env python3
"""S6-T28 verifier: reproduce the defects of the Verdict end to end, each on main's and the head's `searchd`
(ReleaseSmall and Debug builds of 1046936 and e877ac6), one fresh folder per case.

    python3 -I confirm_defects.py MAIN_RS MAIN_DBG HEAD_RS HEAD_DBG WORK

F1  a separator-only pipe table: Debug aborts on integer overflow; ReleaseSmall stores rows = 2^64 - 1.
F2  ambiguous dates (03/04/2026 ...): the head's build time grows with the square of their number.
F11 64 KiB of `[` (link search) and a CSV of two rows of 16,001 `a` fields (header check): seconds per file.
F6  `apply` with mtime_ms = -2^63: Debug aborts on integer overflow; ReleaseSmall gives modified_ms null.
"""
import base64
import json
import subprocess
import sys
import time
from pathlib import Path

main_rs, main_dbg, head_rs, head_dbg, work = sys.argv[1:6]
work = Path(work)
work.mkdir()
BINS = {"main-rs": main_rs, "main-dbg": main_dbg, "head-rs": head_rs, "head-dbg": head_dbg}


def folder(name, files):
    d = work / name
    d.mkdir()
    for p, data in files.items():
        (d / p).write_bytes(data)
    return d


def index(bin_name, d, tag):
    out = work / f"idx-{tag}-{bin_name}"
    t0 = time.perf_counter()
    r = subprocess.run([BINS[bin_name], "index", str(d), "--out", str(out)], capture_output=True, text=True)
    ms = (time.perf_counter() - t0) * 1000
    first = next((l for l in r.stderr.splitlines() if "panic" in l), "")
    where = next((l.strip() for l in r.stderr.splitlines() if "/src/core/" in l), "")
    return out, r.returncode, ms, (first + " " + where.split("/src/")[-1] if first else "")


def record(out, path):
    files = json.loads(subprocess.run([head_rs, "list-files", str(out), "--json"], capture_output=True, text=True,
                                      check=True).stdout)["files"]
    root = files[0]["root_id"]
    return json.loads(subprocess.run([head_rs, "profile", str(out), root, path, "--json"], capture_output=True, text=True,
                                     check=True).stdout)["profile"]


print("== F1 separator-only pipe tables")
d = folder("sep", {"x.txt": b"|---|---|\n|---|---|\n", "y.psv": b"|-|-|\n|-|\n"})
for b in BINS:
    out, rc, ms, why = index(b, d, "sep")
    extra = ""
    if rc == 0 and b.startswith("head"):
        extra = f" x.txt table {record(out, 'x.txt')['table']}, y.psv table {record(out, 'y.psv')['table']}"
    print(f"  {b:9} exit {rc}{(' ' + why) if why else ''}{extra}")

print("== F2 ambiguous dates, one file each, build ms (main-rs, head-rs)")
for n in (28000, 56000, 112000, 224000):
    d = folder(f"amb{n}", {"amb.txt": b"".join(b"%02d/%02d/2026\n" % (1 + i % 12, 1 + i % 28) for i in range(n))})
    _, _, m, _ = index("main-rs", d, f"amb{n}")
    _, _, h, _ = index("head-rs", d, f"amb{n}")
    print(f"  {n:7} dates, {d.joinpath('amb.txt').stat().st_size / 1024:7.0f} KiB: main {m:8.0f}  head {h:8.0f}  head/main {h / m:5.1f}")

bank = b"date,description,amount\n" + b"".join(b"%02d/%02d/2026,Corner shop groceries,%d.%02d\n" % (1 + i % 28, 1 + i % 12, i % 90, i % 100)
                                             for i in range(100000))
d = folder("bank", {"statement.csv": bank})
_, _, m, _ = index("main-rs", d, "bank")
_, _, h, _ = index("head-rs", d, "bank")
print(f"  a bank export, 100000 rows DD/MM/2026, {len(bank) / 1e6:.1f} MB: main {m:6.0f}  head {h:6.0f}")

print("== F11 head-bounded quadratics, build ms (main-rs, head-rs)")
cases = {
    "brackets": {f"b{i}.txt": b"[" * 65536 for i in range(4)},
    "wide-header": {"wide.csv": (",".join("a" for _ in range(16001)) + "\n") .encode() * 2},
}
for name, files in cases.items():
    d = folder(name, files)
    _, _, m, _ = index("main-rs", d, name)
    _, _, h, _ = index("head-rs", d, name)
    print(f"  {name:12} {len(files)} file(s): main {m:7.0f}  head {h:7.0f}")

print("== F6 apply with mtime_ms = -2^63")
req = {"roots": [{"root_id": "h", "kind": "host"}],
       "changes": [{"op": "add", "root_id": "h", "path": "a.txt", "content_base64": base64.b64encode(b"hello\n").decode(),
                    "mtime_ms": -(1 << 63)}]}
(work / "mt.json").write_text(json.dumps(req))
for b in BINS:
    out = work / f"idx-mt-{b}"
    r = subprocess.run([BINS[b], "apply", str(out), "--changes", str(work / "mt.json")], capture_output=True, text=True)
    why = next((l for l in r.stderr.splitlines() if "panic" in l), "")
    where = next((l.strip().split("/src/")[-1] for l in r.stderr.splitlines() if "/src/core/" in l), "")
    extra = ""
    if r.returncode == 0 and b.startswith("head"):
        extra = f" modified_ms {record(out, 'a.txt')['modified_ms']}"
    print(f"  {b:9} exit {r.returncode} {why} {where}{extra}")
