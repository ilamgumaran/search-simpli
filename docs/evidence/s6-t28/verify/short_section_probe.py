#!/usr/bin/env python3
"""S6-T28 verifier: a MANIFEST whose `profile` binding names a section shorter than the 32-byte header
(`sectionChecksum` reads bytes[24..32] before `open` checks the length). The MANIFEST is rewritten with a valid FNV-1a
checksum, so only the binding is wrong; then `profile` and `folder-profile` (scope.zig) and an `apply` (apply.zig)
are run on each given `searchd`.

    python3 -I short_section_probe.py WORK SEARCHD...
"""
import base64
import json
import shutil
import subprocess
import sys
from pathlib import Path

work = Path(sys.argv[1])
bins = sys.argv[2:]
work.mkdir()


def fnv1a(data):
    h = 0xCBF29CE484222325
    for b in data:
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def header_len(m):
    flags = int.from_bytes(m[10:12], "little")
    return 104 + (48 if flags & 8 else 0) + (16 if flags & 16 else 0)


req = {"roots": [{"root_id": "h", "kind": "host"}],
       "changes": [{"op": "add", "root_id": "h", "path": "a.txt", "content_base64": base64.b64encode(b"hello\n").decode()}]}
(work / "req.json").write_text(json.dumps(req))
base = work / "base"
subprocess.run([bins[0], "apply", str(base), "--changes", str(work / "req.json")], check=True, capture_output=True)
m = (base / "MANIFEST").read_bytes()
hl = header_len(m)
plen = int.from_bytes(m[hl - 12:hl - 8], "little")
assert len(m) == hl + plen, (len(m), hl, plen)
assert int.from_bytes(m[hl - 8:hl], "little") == fnv1a(m[:hl - 8] + m[hl:]), "checksum layout not understood"
binding = json.JSONDecoder().raw_decode(m[m.index(b'{"manifest_meta"'):].decode("utf-8", "replace"))[0]["profile"]
old = f'"bytes":{binding["bytes"]},'.encode()
print("binding", binding)
for size in (20, 0):
    new = f'"bytes":{size}'.encode().ljust(len(old) - 1, b" ") + b","
    assert len(new) == len(old)
    mm = bytearray(m.replace(old, new))
    mm[hl - 8:hl] = fnv1a(bytes(mm[:hl - 8]) + bytes(mm[hl:])).to_bytes(8, "little")
    for b in bins:
        d = work / f"idx-{size}-{Path(b).parent.parent.name}"
        shutil.copytree(base, d)
        (d / "MANIFEST").write_bytes(bytes(mm))
        (d / binding["file"]).write_bytes((base / binding["file"]).read_bytes()[:size])
        for args in (["list-files", str(d), "--json"], ["profile", str(d), "h", "a.txt", "--json"],
                     ["folder-profile", str(d), "--json"], ["apply", str(d), "--changes", str(work / "req.json")]):
            r = subprocess.run([b, *args], capture_output=True, text=True)
            panic = next((l for l in r.stderr.splitlines() if "panic" in l), "")
            where = next((l.strip().split("/src/")[-1] for l in r.stderr.splitlines() if "/src/core/" in l), "")
            print(f"  section {size:2} B, {Path(b).parent.parent.name:9} {args[0]:14} exit {r.returncode} "
                  f"{panic} {where} {r.stdout[:90].strip() if r.returncode == 0 else r.stderr[:120].strip() if not panic else ''}")
