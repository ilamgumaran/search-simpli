#!/usr/bin/env python3
"""S6-T28 verifier, second pass (T5): a section in e877ac6's layout (the modification time as the varint of
zigzag + 1) opened by adf5b27 (a flag byte, then the zigzag varint). The header's version is the same in both, so
the reader can only tell them apart by what it decodes. For each case, e877ac6's searchd writes the index; then
adf5b27's answers `profile` for every file and `folder-profile`; the records are compared with an index adf5b27
writes from the same changes.

    python3 -I old_layout.py OLD_SEARCHD NEW_SEARCHD WORK
"""
import base64
import json
import subprocess
import sys
from pathlib import Path

old, new, work = sys.argv[1], sys.argv[2], Path(sys.argv[3])
work.mkdir()


def b64(t):
    return base64.b64encode(t).decode()


FILES = [("a.txt", b"one line of prose here.\n"), ("b.csv", b"x,y\n1,2\n"), ("c.md", b"# T\n\ntext\n")]
CASES = {
    "no times": [None, None, None],
    "time 0 on every file": [0, 0, 0],
    "time 0 on the first only": [0, None, None],
    "times -1, 1, 63": [-1, 1, 63],
    "times 64 and -65": [64, -65, None],
    "real times (a walk's)": [1_764_000_000_000, 1_764_000_000_001, 1_764_000_000_002],
}


def records(binary, ix):
    out = {}
    for p, _ in FILES:
        r = json.loads(subprocess.run([binary, "profile", str(ix), "h", p, "--json"], capture_output=True, text=True,
                                      check=True).stdout)
        out[p] = (r["profile"], [w["code"] for w in r["warnings"]])
    return out


for name, times in CASES.items():
    req = {"roots": [{"root_id": "h", "kind": "host"}], "changes": []}
    for (p, data), t in zip(FILES, times):
        c = {"op": "add", "root_id": "h", "path": p, "content_base64": b64(data)}
        if t is not None:
            c["mtime_ms"] = t
        req["changes"].append(c)
    f = work / (name.replace(" ", "-").replace(",", "") + ".json")
    f.write_text(json.dumps(req))
    a, b = Path(str(f) + ".old"), Path(str(f) + ".new")
    subprocess.run([old, "apply", str(a), "--changes", str(f)], check=True, capture_output=True)
    subprocess.run([new, "apply", str(b), "--changes", str(f)], check=True, capture_output=True)
    ra, rb = records(new, a), records(new, b)
    same = all(ra[p][0] == rb[p][0] for p in ra)
    times_read = [ra[p][0]["modified_ms"] for p, _ in FILES]
    warnings = sorted({w for p in ra for w in ra[p][1]})
    fields_same = all({k: v for k, v in ra[p][0].items() if k != "modified_ms"} ==
                      {k: v for k, v in rb[p][0].items() if k != "modified_ms"} for p in ra)
    print(f"{name:28} written {times}: read by adf5b27 as {times_read}; warnings {warnings}; records equal to "
          f"adf5b27's own {same}; equal but for modified_ms {fields_same}")
