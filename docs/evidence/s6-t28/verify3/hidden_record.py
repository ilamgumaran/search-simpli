#!/usr/bin/env python3
"""S6-T28 verifier, third pass (V3): the one difference V3 keeps. In a copy of the privacy probe's index with a
label-guarded root, one record of a file the caller cannot see (no labels: the CLI's default scope) is dropped and
every checksum mended; then a visible file's `profile` and the `folder-profile` are compared with the index built
without the guarded root.

    python3 -I hidden_record.py INDEX_WITH INDEX_WITHOUT WORK SEARCHD
"""
import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

with_ix, without_ix, work, binary = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
work.mkdir()


def fnv(data, h=0xCBF29CE484222325):
    for b in data:
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def varint(v):
    o = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        o.append(b | (0x80 if v else 0))
        if not v:
            return bytes(o)


def rv(b, at):
    v, s = 0, 0
    while True:
        x = b[at]
        at += 1
        v |= (x & 0x7F) << s
        if not x & 0x80:
            return v, at
        s += 7


def answers(ix, visible):
    out = {}
    for root, path in visible:
        j = json.loads(subprocess.run([binary, "profile", str(ix), root, path, "--json"], capture_output=True,
                                      text=True, check=True).stdout)
        out[f"profile {root}/{path}"] = j
    out["folder-profile"] = json.loads(subprocess.run([binary, "folder-profile", str(ix), "--json"],
                                                      capture_output=True, text=True, check=True).stdout)
    return out


ix = work / "damaged"
shutil.copytree(with_ix, ix)
MAN = (ix / "MANIFEST").read_bytes()
FL = int.from_bytes(MAN[10:12], "little")
HL = 104 + (48 if FL & 8 else 0) + (16 if FL & 16 else 0)
META_AT = MAN.index(b'{"manifest_meta"')
META_LEN = int.from_bytes(MAN[META_AT - 4:META_AT], "little")
META = json.loads(MAN[META_AT:META_AT + META_LEN])
guarded = [r["root_id"] for r in META["roots"] if r.get("required_labels")]
SEC = (ix / META["profile"]["file"]).read_bytes()
recs, at, prev = [], 32, b""
for _ in range(int.from_bytes(SEC[12:16], "little")):
    shared, at = rv(SEC, at)
    n, at = rv(SEC, at)
    path = prev[:shared] + SEC[at:at + n]
    at += n
    start = at
    flag = SEC[at]
    at += 1
    if flag == 1:
        _, at = rv(SEC, at)
    n, at = rv(SEC, at)
    at += n
    recs.append((path, SEC[start:at]))
    prev = path
drop = next(p for p, _ in recs if p.split(b"/")[0].decode() in guarded)
kept = [r for r in recs if r[0] != drop]
body, prev = bytearray(), b""
for path, rest in kept:
    s = 0
    while s < min(len(prev), len(path)) and prev[s] == path[s]:
        s += 1
    body += varint(s) + varint(len(path) - s) + path[s:] + rest
    prev = path
head = b"HYBPRF01" + struct.pack("<HHIQ", 1, 0, len(kept), len(body))
sec = head + struct.pack("<Q", fnv(head + bytes(body))) + bytes(body)
(ix / META["profile"]["file"]).write_bytes(sec)
meta = dict(META)
meta["profile"] = {"file": META["profile"]["file"], "bytes": len(sec), "checksum": f"{fnv(head + bytes(body)):016x}"}
nm = json.dumps(meta, separators=(",", ":")).encode()
m = bytearray(MAN[:META_AT - 4] + len(nm).to_bytes(4, "little") + nm + MAN[META_AT + META_LEN:])
m[HL - 12:HL - 8] = (len(m) - HL).to_bytes(4, "little")
m[HL - 8:HL] = fnv(bytes(m[:HL - 8]) + bytes(m[HL:])).to_bytes(8, "little")
(ix / "MANIFEST").write_bytes(bytes(m))

print(f"guarded roots {guarded}; record dropped: one file of a guarded root ({len(recs)} -> {len(kept)} records)")
visible = [(p.split(b"/")[0].decode(), p.split(b"/", 1)[1].decode()) for p, _ in recs[:3]
           if p.split(b"/")[0].decode() not in guarded]
a, b = answers(ix, visible), answers(without_ix, visible)
for k in a:
    wa = [w for w in a[k]["warnings"]]
    wb = [w for w in b[k]["warnings"]]
    pa = a[k].get("profile") or {kk: v for kk, v in a[k].items() if kk not in ("warnings", "generation")}
    pb = b[k].get("profile") or {kk: v for kk, v in b[k].items() if kk not in ("warnings", "generation")}
    strip = lambda d: {kk: v for kk, v in d.items() if kk != "modified_ms"}
    names_file = drop.decode() in json.dumps(wa) or drop.split(b"/")[-1].decode() in json.dumps(wa)
    print(f"{k}: warnings with the damaged hidden record {[w['code'] + ': ' + w['message'] for w in wa]}; "
          f"without the root {[w['code'] for w in wb]}; the warning names the hidden file {names_file}; "
          f"answers equal but for warnings and modified_ms {strip(pa) == strip(pb)}")
