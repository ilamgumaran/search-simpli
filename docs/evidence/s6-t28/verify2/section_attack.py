#!/usr/bin/env python3
"""S6-T28 verifier, second pass (T3, T5): damaged profile sections with every checksum mended.

    python3 -I section_attack.py WORK DEBUG_SEARCHD RELEASE_SEARCHD

A base index is made by `apply` (five files, two with modification times at the ends of the 64-bit range). Its
profile section is decoded by the verifier's own reader of the layout `profile_section.zig` documents, changed, and
written again under the FNV-1a checksum kind (flags 0, which `checksum.kindOfFlags` accepts), with the MANIFEST's
`profile` binding (size and checksum) and the MANIFEST's own FNV-1a checksum mended. Each case is then opened by both
builds through `profile` (one file), `folder-profile` and `apply` (one more file). The expected answer for a damaged
section is the answer of the same index whose binding names a missing file (P2), with the warning
`profile_section_unusable`; a case still in range must answer without a crash.
"""
import base64
import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

work, dbg, rel = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
work.mkdir()
I64_MIN, I64_MAX = -(1 << 63), (1 << 63) - 1


def b64(b):
    return base64.b64encode(b).decode()


FILES = {
    "a.csv": (b"name,when,amount\nAsha,2026-03-04,12\nRavi,2026-04-05,7\n", I64_MIN),
    "b.md": (b"# Title\n\n## Part\n\nOn 03/04/2026 we paid 12.50 GBP. Then 2026-05-06.\n", I64_MAX),
    "c.txt": ("Tamil உரை and Greek αβγ and Latin words.\n".encode(), 0),
    "d.json": (b'{"key": 1, "when": "2026-01-02"}\n', -1),
    "e.log": (b"2026-05-02 06:00:01 INFO a\n2026-05-02 06:00:02 WARN b\n", None),
}
changes = []
for p, (data, mt) in FILES.items():
    c = {"op": "add", "root_id": "h", "path": p, "content_base64": b64(data)}
    if mt is not None:
        c["mtime_ms"] = mt
    changes.append(c)
(work / "base.json").write_text(json.dumps({"roots": [{"root_id": "h", "kind": "host"}], "changes": changes}))
(work / "more.json").write_text(json.dumps({"changes": [{"op": "add", "root_id": "h", "path": "z.txt",
                                                         "content_base64": b64(b"one more file\n")}]}))
base = work / "base"
subprocess.run([rel, "apply", str(base), "--changes", str(work / "base.json")], check=True, capture_output=True)


# ---------------------------------------------------------------- the formats ---
def fnv(data, h=0xCBF29CE484222325):
    for b in data:
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def header_len(m):
    flags = int.from_bytes(m[10:12], "little")
    return 104 + (48 if flags & 8 else 0) + (16 if flags & 16 else 0)


MAN = (base / "MANIFEST").read_bytes()
HL = header_len(MAN)
assert len(MAN) == HL + int.from_bytes(MAN[HL - 12:HL - 8], "little")
assert int.from_bytes(MAN[HL - 8:HL], "little") == fnv(MAN[:HL - 8] + MAN[HL:])
META_AT = MAN.index(b'{"manifest_meta"')
META_LEN = int.from_bytes(MAN[META_AT - 4:META_AT], "little")
META = json.loads(MAN[META_AT:META_AT + META_LEN])
SEC_NAME = META["profile"]["file"]
SEC = (base / SEC_NAME).read_bytes()


def manifest_with(binding):
    meta = dict(META)
    if binding is None:
        meta.pop("profile")
    else:
        meta["profile"] = binding
    new_meta = json.dumps(meta, separators=(",", ":")).encode()
    m = bytearray(MAN[:META_AT - 4] + len(new_meta).to_bytes(4, "little") + new_meta + MAN[META_AT + META_LEN:])
    m[HL - 12:HL - 8] = (len(m) - HL).to_bytes(4, "little")
    m[HL - 8:HL] = fnv(bytes(m[:HL - 8]) + bytes(m[HL:])).to_bytes(8, "little")
    return bytes(m)


def varint(v):
    assert v >= 0, v
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        out.append(b | (0x80 if v else 0))
        if not v:
            return bytes(out)


class R:
    def __init__(self, b, at=0):
        self.b, self.at = b, at

    def byte(self):
        self.at += 1
        return self.b[self.at - 1]

    def var(self):
        v, s = 0, 0
        while True:
            b = self.byte()
            v |= (b & 0x7F) << s
            if not b & 0x80:
                return v
            s += 7

    def take(self, n):
        self.at += n
        return self.b[self.at - n:self.at]


def zz(v):
    return ((v << 1) ^ (v >> 63)) & 0xFFFFFFFFFFFFFFFF


def decode_section(sec):
    count = int.from_bytes(sec[12:16], "little")
    r, prev, recs = R(sec, 32), b"", []
    for _ in range(count):
        shared = r.var()
        path = prev[:shared] + r.take(r.var())
        flag = r.byte()
        mt = r.var() if flag == 1 else None
        fields = r.take(r.var())
        recs.append({"path": path, "flag": flag, "mt": mt, "fields": fields})
        prev = path
    assert r.at == len(sec)
    return recs


def decode_fields(f):
    r = R(f)
    d = {"kind": r.byte(), "size": r.var(), "lines": r.var()}
    d["scripts"] = [(r.byte(), r.byte()) for _ in range(r.byte())]
    tl = r.var()
    d["title"] = None if tl == 0 else r.take(tl - 1)
    d["headings"] = [r.take(r.var()) for _ in range(r.byte())]
    d["count"] = r.var()
    if d["count"]:
        d["earliest"], d["latest"] = struct.unpack("<II", r.take(8))
    d["ambiguous"] = r.var()
    d["months"] = [r.var() for _ in range(r.var())]
    d["months_more"], d["plain"], d["amounts"] = r.var(), r.var(), r.var()
    tb = r.byte()
    d["table"] = None if tb == 0 else (tb, r.var(), r.var())
    assert r.at == len(f), (r.at, len(f))
    return d


def encode_fields(d, raw=None):
    o = bytearray([d["kind"] & 0xFF]) + varint(d["size"]) + varint(d["lines"])
    o.append(len(d["scripts"]) & 0xFF)
    for s, p in d["scripts"]:
        o += bytes([s & 0xFF, p & 0xFF])
    o += varint(0) if d["title"] is None else varint(d.get("title_len", len(d["title"]) + 1)) + d["title"]
    o.append(d.get("heading_count", len(d["headings"])) & 0xFF)
    for h in d["headings"]:
        o += varint(len(h)) + h
    o += varint(d["count"])
    if d["count"]:
        o += struct.pack("<II", d["earliest"], d["latest"])
    o += varint(d["ambiguous"]) + varint(d.get("month_count", len(d["months"])))
    for m in d["months"]:
        o += varint(m)
    o += varint(d["months_more"]) + varint(d["plain"]) + varint(d["amounts"])
    if d["table"] is None:
        o.append(0)
    else:
        o.append(d["table"][0])
        o += varint(d["table"][1]) + varint(d["table"][2])
    return bytes(o)


def encode_section(recs, count=None, version=1, flags=0, body_len=None):
    body, prev = bytearray(), b""
    for rec in recs:
        if "raw" in rec:
            body += rec["raw"]
            prev = rec.get("path", prev)
            continue
        shared = rec.get("shared")
        if shared is None:
            shared = 0
            while shared < min(len(prev), len(rec["path"])) and prev[shared] == rec["path"][shared]:
                shared += 1
        body += varint(shared) + varint(rec.get("suffix_len", len(rec["path"]) - shared)) + rec["path"][shared:]
        body.append(rec["flag"])
        if rec["flag"] == 1:
            body += rec.get("mt_raw", varint(rec["mt"]))  # "mt" is the stored zigzag value
        body += varint(rec.get("fields_len", len(rec["fields"]))) + rec["fields"]
        prev = rec["path"]
    head = bytearray(b"HYBPRF01") + struct.pack("<HHIQ", version, flags, len(recs) if count is None else count,
                                                len(body) if body_len is None else body_len)
    return bytes(head) + struct.pack("<Q", fnv(bytes(head) + bytes(body))) + bytes(body)


RECS = decode_section(SEC)
assert encode_section(RECS)[32:] == SEC[32:], "the verifier's encoder does not give the writer's body"
FIELDS = {r["path"]: decode_fields(r["fields"]) for r in RECS}
assert all(encode_fields(FIELDS[r["path"]]) == r["fields"] for r in RECS)
mts = {r["path"].decode(): r["mt"] for r in RECS}
print(f"base: {len(RECS)} records; flags of the writer {int.from_bytes(SEC[10:12], 'little'):#x}; stored times "
      f"{ {p: (None if v is None else (v >> 1) ^ -(v & 1)) for p, v in mts.items()} }")


def with_field(path, **change):
    recs = [dict(r) for r in RECS]
    for r in recs:
        if r["path"] == path:
            d = dict(FIELDS[path])
            d.update(change)
            r["fields"] = encode_fields(d)
    return encode_section(recs)


def with_record(path, **change):
    recs = [dict(r) for r in RECS]
    for r in recs:
        if r["path"] == path:
            r.update(change)
    return encode_section(recs)


A, B = b"h/a.csv", b"h/b.md"
assert A in FIELDS and B in FIELDS, list(FIELDS)
fa, fb = FIELDS[A], FIELDS[B]
CASES = {}
for n in range(0, 33):
    CASES[f"length {n}"] = SEC[:n]
CASES["kind 8"] = with_field(A, kind=8)
CASES["kind 255"] = with_field(A, kind=255)
CASES["lines > bytes"] = with_field(A, lines=fa["size"] + 1)
CASES["4 scripts"] = with_field(B, scripts=[(0, 25)] * 1 + [(1, 25), (2, 25), (3, 25)])
CASES["script id 69"] = with_field(B, scripts=[(69, 100)])
CASES["script id 255"] = with_field(B, scripts=[(255, 100)])
CASES["percent 101"] = with_field(B, scripts=[(0, 101)])
CASES["percents sum 101"] = with_field(B, scripts=[(0, 60), (1, 41)])
CASES["script twice"] = with_field(B, scripts=[(0, 50), (0, 50)])
CASES["title not UTF-8"] = with_field(B, title=b"\xff\xfe")
CASES["title 121 code points"] = with_field(B, title=b"a" * 121)
CASES["title cut UTF-8"] = with_field(B, title="é".encode()[:1])
CASES["title length 2^64-1"] = with_field(B, title=b"x", title_len=(1 << 64) - 1)
CASES["title length 2^63"] = with_field(B, title=b"x", title_len=1 << 63)
CASES["13 headings"] = with_field(B, headings=[b"h"] * 13)
CASES["heading count 255, none present"] = with_field(B, heading_count=255)
CASES["heading not UTF-8"] = with_field(B, headings=[b"\xc0\x80"])
CASES["date 2026-13-31"] = with_field(B, earliest=20261331)
CASES["date 2026-02-30"] = with_field(B, earliest=20260230)
CASES["date 0"] = with_field(B, earliest=0)
CASES["date year 999"] = with_field(B, earliest=9990101)
CASES["date u32 max"] = with_field(B, latest=0xFFFFFFFF)
CASES["earliest after latest"] = with_field(B, earliest=fb["latest"] + 1)
CASES["dates count > bytes"] = with_field(B, count=fb["size"] + 1)
CASES["ambiguous > bytes"] = with_field(B, ambiguous=fb["size"] + 1)
CASES["25 months"] = with_field(B, months=list(range(2000 * 12, 2000 * 12 + 25)))
CASES["months descending"] = with_field(B, months=sorted(fb["months"] + [fb["months"][0] - 1], reverse=True))
CASES["month twice"] = with_field(B, months=[fb["months"][0], fb["months"][0]])
CASES["month year 999"] = with_field(B, months=[999 * 12])
CASES["month year 10000"] = with_field(B, months=[10000 * 12])
CASES["month > u32"] = with_field(B, months=[1 << 40])
CASES["months without dates"] = with_field(A, count=0, months=[2026 * 12])
CASES["dates without months"] = with_field(B, months=[])
CASES["months_more with 1 month"] = with_field(B, months_more=5)
CASES["plain > bytes"] = with_field(B, plain=fb["size"] + 1)
CASES["amounts 2^64-1"] = with_field(B, amounts=(1 << 64) - 1)
CASES["table on markdown"] = with_field(B, table=(1, 2, 1))
CASES["delimiter 5"] = with_field(A, table=(5, 3, 2))
CASES["delimiter 0 with header bit"] = with_field(A, table=(0x80, 3, 2))
CASES["columns 0"] = with_field(A, table=(fa["table"][0], 0, 2))
CASES["columns bytes+2"] = with_field(A, table=(fa["table"][0], fa["size"] + 2, 2))
CASES["rows bytes+1"] = with_field(A, table=(fa["table"][0], 3, fa["size"] + 1))
CASES["rows 2^64-1"] = with_field(A, table=(fa["table"][0], 3, (1 << 64) - 1))
recs = [dict(r) for r in RECS]
recs[0]["fields"] = recs[0]["fields"] + b"\x00"
CASES["a trailing byte in the fields"] = encode_section(recs)
recs = [dict(r) for r in RECS]
recs[0]["fields"] = recs[0]["fields"][:-1]
CASES["fields cut by one"] = encode_section(recs)
CASES["flag 2"] = with_record(A, flag=2)
CASES["flag 255"] = with_record(A, flag=255)
CASES["time varint of 11 bytes"] = with_record(A, flag=1, mt=0, mt_raw=b"\x80" * 10 + b"\x00")
CASES["time varint bit 64"] = with_record(A, flag=1, mt=0, mt_raw=b"\xff" * 9 + b"\x02")
CASES["time u64 max"] = with_record(A, flag=1, mt=0, mt_raw=b"\xff" * 9 + b"\x01")
CASES["fields length 2^64-1"] = with_record(A, fields_len=(1 << 64) - 1)
CASES["suffix length 2^64-1"] = with_record(A, suffix_len=(1 << 64) - 1)
recs = [dict(r) for r in RECS]
recs[1]["shared"] = len(recs[0]["path"]) + 1
recs[1]["path"] = recs[0]["path"] + b"xy"  # the suffix written is "y": one byte past what the previous path holds
CASES["shared > previous"] = encode_section(recs)
recs = [dict(r) for r in RECS]
recs[0], recs[1] = recs[1], recs[0]
CASES["paths out of order"] = encode_section(recs)
recs = [dict(r) for r in RECS]
recs[1] = dict(recs[0])
CASES["a path twice"] = encode_section(recs)
CASES["a record dropped (count 4)"] = encode_section([dict(r) for r in RECS if r["path"] != A])
CASES["no records (count 0)"] = encode_section([])
recs = [dict(r) for r in RECS] + [dict(RECS[-1], path=b"h/zz-not-a-file.txt")]
CASES["a record for no file"] = encode_section(recs)
recs = [dict(r) for r in RECS] + [dict(RECS[-1], path=b"other-root/x.txt")]
CASES["a record in another root"] = encode_section(sorted(recs, key=lambda r: r["path"]))
recs = [dict(r) for r in RECS]
recs[0] = dict(recs[0], path=b"")
CASES["an empty path"] = encode_section(recs)
CASES["count + 1"] = encode_section(RECS, count=len(RECS) + 1)
CASES["count - 1"] = encode_section(RECS, count=len(RECS) - 1)
CASES["count 2^32-1"] = encode_section(RECS, count=(1 << 32) - 1)
CASES["version 2"] = encode_section(RECS, version=2)
CASES["flags 0xffff"] = encode_section(RECS, flags=0xFFFE)
CASES["body length + 1"] = encode_section(RECS, body_len=len(SEC) - 32 + 1)
CASES["body length 2^64-1"] = encode_section(RECS, body_len=(1 << 64) - 1)
# in range but wrong: a.csv's record says it is a 5-byte prose file with one line
CASES["in range, wrong (a.csv as prose)"] = with_field(A, kind=0, size=5, lines=1, table=None, headings=[])
CASES["the writer's own bytes, FNV kind"] = encode_section(RECS)


def run(binary, index, args):
    r = subprocess.run([binary, *args[:1], str(index), *args[1:]], capture_output=True, text=True)
    panic = next((l for l in r.stderr.splitlines() if "panic" in l), "")
    return r.returncode, r.stdout, panic


def answers(binary, index):
    out = {}
    code, s, panic = run(binary, index, ["profile", "h", "b.md", "--json"])
    out["profile"] = (code, panic, s)
    code, s, panic = run(binary, index, ["folder-profile", "--json"])
    out["folder"] = (code, panic, s)
    return out


def strip(s):
    try:
        o = json.loads(s)
    except ValueError:
        return s
    o.pop("generation", None)
    o["warnings"] = [w for w in o.get("warnings", []) if w["code"] != "profile_section_unusable"]
    return o


def make(name, section_bytes, binding_bytes=None):
    d = work / re.sub(r"[^A-Za-z0-9]+", "-", name.replace("+", " plus ").replace(" - ", " minus "))
    shutil.copytree(base, d)
    (d / SEC_NAME).write_bytes(section_bytes)
    checksum = int.from_bytes(section_bytes[24:32], "little") if len(section_bytes) >= 32 else 0
    (d / "MANIFEST").write_bytes(manifest_with({"file": SEC_NAME, "bytes": len(section_bytes) if binding_bytes is None
                                                else binding_bytes, "checksum": f"{checksum:016x}"}))
    return d


missing = make("baseline missing section", b"")
(missing / SEC_NAME).unlink()
BASE = {b: answers(b, missing) for b in (dbg, rel)}
assert "profile_section_unusable" in BASE[rel]["profile"][2], BASE[rel]["profile"][2][:300]
GOOD = answers(rel, base)

summary = {"refused as P2": 0, "answered in range": 0, "crash": 0, "differs from P2": 0}
for name, sec in CASES.items():
    d = make(name, sec)
    line = []
    for label, b in (("debug", dbg), ("release", rel)):
        a = answers(b, d)
        crashed = [k for k, v in a.items() if v[0] != 0]
        warned = "profile_section_unusable" in a["profile"][2]
        reason = re.search(r"could not be used \(([^)]*)\)", a["profile"][2])
        same_p2 = all(strip(a[k][2]) == strip(BASE[b][k][2]) for k in a)
        work_copy = Path(str(d) + "-" + label)
        shutil.copytree(d, work_copy)
        ac = subprocess.run([b, "apply", str(work_copy), "--changes", str(work / "more.json")], capture_output=True, text=True)
        apanic = next((l for l in ac.stderr.splitlines() if "panic" in l), "")
        after = answers(rel, work_copy)
        after_ok = after["profile"][0] == 0 and "profile_section_unusable" not in after["profile"][2]
        if crashed or ac.returncode != 0:
            summary["crash"] += 1
        elif warned:
            summary["refused as P2" if same_p2 else "differs from P2"] += 1
        else:
            summary["answered in range"] += 1
        line.append(f"{label}: exits {[a[k][0] for k in a]} {' '.join(v[1] for v in a.values() if v[1])}"
                    f"{' warning(' + (reason.group(1) if reason else '?') + ')' if warned else ' no warning'}"
                    f"{' = P2' if warned and same_p2 else ''}{' != P2' if warned and not same_p2 else ''}"
                    f"; apply exit {ac.returncode} {apanic} section after apply sound {after_ok}")
    print(f"{name:38} | " + " | ".join(line))
print("summary (debug and release counted once per case):", summary)

# What a section still in range but wrong gives a caller:
d = work / re.sub(r"[^A-Za-z0-9]+", "-", "in range, wrong (a.csv as prose)")
print("in range, wrong: a.csv now reads", json.loads(run(rel, d, ["profile", "h", "a.csv", "--json"])[1])["profile"])
print("the times stored at the ends of the range:",
      {p: json.loads(run(rel, base, ["profile", "h", p, "--json"])[1])["profile"]["modified_ms"] for p in FILES})
