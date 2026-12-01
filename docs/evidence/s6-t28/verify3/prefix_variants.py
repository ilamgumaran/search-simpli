#!/usr/bin/env python3
"""S6-T28 verifier, third pass (V1): sections built to ask the reader for the most memory it will still accept,
and the cases at and one past each bound.

    python3 -I prefix_variants.py SECTION_ATTACK_WORK OUT SEARCHD

The base is section_attack.py's index (WORK/base: five files h/a.csv, h/b.md, h/c.txt, h/d.json, h/e.log). Every
section written here keeps the writer's five records, so no record is missing (V2), and inserts crafted records for
no file between h/a.csv and h/b.md, every checksum mended. A crafted path is "h/", "a" * (L - 2 - k) and a k-byte
counter (bytes 1..255), so most records share all but the last byte with the one before: shared length (2 bytes of
varint), suffix length, a 1-byte suffix, the time flag, the fields length, and FIELDS, the shortest fields the
reader accepts (13 bytes). Each case: one `profile h b.md` and one `folder-profile` by /usr/bin/time -l, peak
resident memory, wall time, the warning; the bound (len - 32) / 18 * (48 + 4161) from `openBound`.
"""
import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

src, out, binary = Path(sys.argv[1]) / "base", Path(sys.argv[2]), sys.argv[3]
out.mkdir()
CAP = 4161


def fnv(data, h=0xCBF29CE484222325):
    for b in data:
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def varint(v):
    assert v >= 0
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


MAN = (src / "MANIFEST").read_bytes()
FL = int.from_bytes(MAN[10:12], "little")
HL = 104 + (48 if FL & 8 else 0) + (16 if FL & 16 else 0)
META_AT = MAN.index(b'{"manifest_meta"')
META_LEN = int.from_bytes(MAN[META_AT - 4:META_AT], "little")
META = json.loads(MAN[META_AT:META_AT + META_LEN])
SEC = (src / META["profile"]["file"]).read_bytes()

# The writer's records: (path, raw bytes after the path: flag, time, fields length and fields).
REAL, at, prev = [], 32, b""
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
    REAL.append((path, SEC[start:at]))
    prev = path
# The shortest fields: kind 0, size 0, lines 0, no scripts, no title, no headings, no dates, no months, 0 numbers,
# no table. A section that holds them is refused if the reader does not accept them (seen in the warning).
FIELDS = bytes(13)


def crafted_paths(L, n, k):
    base = b"h/" + b"a" * (L - 2 - k)
    for i in range(n):
        c, digits = i, []
        for _ in range(k):
            digits.append(1 + c % 255)
            c //= 255
        yield base + bytes(reversed(digits))


def section(paths, count_delta=0, flags=0):
    recs = [REAL[0]] + [(p, b"\x00" + varint(len(FIELDS)) + FIELDS) for p in paths] + REAL[1:]
    body, prev = bytearray(), b""
    for path, rest in recs:
        s = 0
        while s < min(len(prev), len(path)) and prev[s] == path[s]:
            s += 1
        body += varint(s) + varint(len(path) - s) + path[s:] + rest
        prev = path
    head = b"HYBPRF01" + struct.pack("<HHIQ", 1, flags, len(recs) + count_delta, len(body))
    return head + struct.pack("<Q", fnv(head + bytes(body))) + bytes(body)


def bind(index, sec):
    name = META["profile"]["file"]
    (index / name).write_bytes(sec)
    meta = dict(META)
    meta["profile"] = {"file": name, "bytes": len(sec), "checksum": f"{int.from_bytes(sec[24:32], 'little'):016x}"}
    nm = json.dumps(meta, separators=(",", ":")).encode()
    m = bytearray(MAN[:META_AT - 4] + len(nm).to_bytes(4, "little") + nm + MAN[META_AT + META_LEN:])
    m[HL - 12:HL - 8] = (len(m) - HL).to_bytes(4, "little")
    m[HL - 8:HL] = fnv(bytes(m[:HL - 8]) + bytes(m[HL:])).to_bytes(8, "little")
    (index / "MANIFEST").write_bytes(bytes(m))


def peak(args):
    p = subprocess.run(["/usr/bin/time", "-l"] + args, capture_output=True, text=True)
    rss = int(re.search(r"(\d+)\s+maximum resident set size", p.stderr).group(1))
    real = float(re.search(r"([\d.]+) real", p.stderr).group(1))
    why = re.findall(r'could not be used \((\w+)\)', p.stdout)
    return p.returncode, rss / 2**20, real, (why[0] if why else "none")


def run(name, sec):
    ix = out / re.sub(r"[^A-Za-z0-9]+", "-", name)
    shutil.copytree(src, ix)
    bind(ix, sec)
    bound = (len(sec) - 32) // 18 * (48 + CAP) / 2**20
    pr = peak([binary, "profile", str(ix), "h", "b.md", "--json"])
    fp = peak([binary, "folder-profile", str(ix), "--json"])
    print(f"{name:52} section {len(sec) / 2**20:8.3f} MiB, bound {bound:9.1f} MiB | profile exit {pr[0]} peak "
          f"{pr[1]:7.1f} MiB {pr[2]:5.2f} s warning {pr[3]:14} | folder-profile exit {fp[0]} peak {fp[1]:7.1f} MiB "
          f"{fp[2]:5.2f} s | peak less 2.3 MiB over section length {(max(pr[1], fp[1]) - 2.3) / (len(sec) / 2**20):6.1f}",
          flush=True)
    (ix / META["profile"]["file"]).unlink()


run("the writer's section, as built", SEC)
run("the writer's records re-encoded (FNV)", section([]))
run("shortest fields: one crafted record", section(list(crafted_paths(10, 1, 1))))
# Path length at and one past the cap.
run("one path of 4161 bytes (the cap)", section(list(crafted_paths(CAP, 1, 1))))
run("one path of 4162 bytes (one past)", section(list(crafted_paths(CAP + 1, 1, 1))))
run("two paths, the second 4162 by its shared prefix", section([b"h/" + b"a" * 4159, b"h/" + b"a" * 4160]))
# Shared length at the varint boundary 127/128 (1 and 2 bytes of varint).
run("shared prefix 127 (1-byte varint), 255 records", section(list(crafted_paths(129, 255, 1))))
run("shared prefix 128 (2-byte varint), 255 records", section(list(crafted_paths(130, 255, 1))))
# Record count at and one past what the body can hold (each crafted record here is 18 bytes: shared < 128).
paths = list(crafted_paths(100, 2000, 2))
good = section(paths)
run("2000 records of 18 bytes, count as written", good)
limit = (len(good) - 32) // 18
run(f"count raised to the body's limit {limit}", section(paths, count_delta=limit - (len(paths) + 5)))
run(f"count one past the body's limit {limit + 1}", section(paths, count_delta=limit + 1 - (len(paths) + 5)))
run("unknown flag bit 0x0002", section(paths, flags=2))
# Many records just under and at the cap: the most memory per byte an accepted section can ask.
for n in (1000, 10000, 50000, 200000):
    run(f"{n} records of 4160-byte paths", section(list(crafted_paths(CAP - 1, n, 3))))
for n in (50000, 200000):
    run(f"{n} records of 4161-byte paths", section(list(crafted_paths(CAP, n, 3))))
