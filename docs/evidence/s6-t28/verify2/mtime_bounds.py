#!/usr/bin/env python3
"""S6-T28 verifier, second pass (T5): modification times at both ends of the 64-bit range and every varint length
boundary, through `apply` (add, then a change of another file so the section is carried through an update), read
back by `profile` and `list-files`-free `folder-profile`.

    python3 -I mtime_bounds.py WORK SEARCHD...
"""
import base64
import json
import subprocess
import sys
from pathlib import Path

work = Path(sys.argv[1])
work.mkdir()
binaries = sys.argv[2:]
values = [-2**63, -2**63 + 1, -2**62 - 1, -2**62, -65, -64, -1, 0, 1, 63, 64, 2**31, 2**62 - 1, 2**62, 2**63 - 2,
          2**63 - 1]
# zigzag varint lengths change at 2^(7k) of the zigzag value; add the values either side of each.
for k in range(1, 10):
    z = 2 ** (7 * k)
    for zz in (z - 1, z):
        values.append(zz >> 1 if zz % 2 == 0 else -((zz + 1) >> 1))
values = sorted(set(values))
for b, binary in enumerate(binaries):
    ix = work / f"idx{b}"
    adds = [{"op": "add", "root_id": "h", "path": f"f{k}.txt",
             "content_base64": base64.b64encode(f"file {k}\n".encode()).decode(), "mtime_ms": v}
            for k, v in enumerate(values)]
    req = {"roots": [{"root_id": "h", "kind": "host"}], "changes": adds}
    (work / "adds.json").write_text(json.dumps(req))
    r1 = subprocess.run([binary, "apply", str(ix), "--changes", str(work / "adds.json")], capture_output=True,
                        text=True)
    upd = {"changes": [{"op": "change", "root_id": "h", "path": "f0.txt",
                        "content_base64": base64.b64encode(b"changed\n").decode(), "mtime_ms": values[0]}]}
    (work / "upd.json").write_text(json.dumps(upd))
    r2 = subprocess.run([binary, "apply", str(ix), "--changes", str(work / "upd.json")], capture_output=True,
                        text=True)
    bad, warn = [], set()
    for k, v in enumerate(values):
        p = subprocess.run([binary, "profile", str(ix), "h", f"f{k}.txt", "--json"], capture_output=True, text=True)
        if p.returncode:
            bad.append((v, "exit", p.returncode, p.stderr[-200:]))
            continue
        rec = json.loads(p.stdout)
        warn |= {w["code"] for w in rec["warnings"]}
        if rec["profile"]["modified_ms"] != v:
            bad.append((v, rec["profile"]["modified_ms"]))
    fp = subprocess.run([binary, "folder-profile", str(ix), "--json"], capture_output=True, text=True)
    print(f"{binary.split('/bin/')[-2].split('/')[-1]}: apply exits {r1.returncode}, {r2.returncode}; "
          f"{len(values)} values; wrong {bad}; warnings {sorted(warn)}; folder-profile exit {fp.returncode}")
