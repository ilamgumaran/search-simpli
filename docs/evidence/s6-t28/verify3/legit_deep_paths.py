#!/usr/bin/env python3
"""S6-T28 verifier, third pass (V1): what a sound section the writer makes can ask of the reader. A host root fed by
`apply` with N tiny files under one folder path near the 4,096-byte limit (a path a host may send, though a Mac's
walk cannot make it), so every record shares a long prefix: the section's length against the peak memory of one
`profile`, and against `openBound`.

    python3 -I legit_deep_paths.py WORK SEARCHD N...
"""
import base64
import json
import re
import subprocess
import sys
from pathlib import Path

work, binary = Path(sys.argv[1]), sys.argv[2]
work.mkdir()
prefix = "/".join(["d" * 254] * 15) + "/"  # 3,825 bytes of folders
print(f"folder prefix {len(prefix)} bytes")
for n in map(int, sys.argv[3:]):
    changes = [{"op": "add", "root_id": "h", "path": f"{prefix}f{k:06d}.txt",
                "content_base64": base64.b64encode(b"x\n").decode()} for k in range(n)]
    req = work / f"n{n}.json"
    req.write_text(json.dumps({"roots": [{"root_id": "h", "kind": "host"}], "changes": changes}))
    ix = work / f"n{n}"
    r = subprocess.run([binary, "apply", str(ix), "--changes", str(req)], capture_output=True, text=True)
    if r.returncode:
        print(f"n={n}: apply exit {r.returncode} {r.stderr[-300:]}")
        continue
    sec = next(ix.glob("profile-*.hybprf"))
    length = sec.stat().st_size
    p = subprocess.run(["/usr/bin/time", "-l", binary, "profile", str(ix), "h", changes[0]["path"], "--json"],
                       capture_output=True, text=True)
    rss = int(re.search(r"(\d+)\s+maximum resident set size", p.stderr).group(1)) / 2**20
    real = float(re.search(r"([\d.]+) real", p.stderr).group(1))
    warn = [w["code"] for w in json.loads(p.stdout)["warnings"]]
    paths = n * (2 + len(prefix) + 11)
    bound = (length - 32) // 18 * (48 + 4161) / 2**20
    print(f"n={n}: section {length / 2**20:.3f} MiB, record paths {paths / 2**20:.1f} MiB "
          f"({paths / length:.0f} times the section), bound {bound:.0f} MiB; profile peak {rss:.1f} MiB, {real:.2f} s, "
          f"warnings {warn}", flush=True)
