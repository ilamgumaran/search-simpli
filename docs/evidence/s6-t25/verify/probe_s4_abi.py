"""S6-T25 verifier, S4 through the C ABI (ctypes, the verifier's own caller).

usage: python3 -I probe_s4_abi.py <scratch dir> <label>=<dylib> ...
       python3 -I probe_s4_abi.py --call <dylib> <fn> <args...>   (one call, in a child)

Every call runs in its own child process, so a Debug panic is seen as a signal
and not as the end of the probe. For each payload `generation` token:
`ss_import_json` into a NEW directory and into a directory at generation 1;
the return, ss_last_error(), every file's bytes before and after, and what a
refused import leaves in a new directory. Then `ss_apply_changes` with each
`expect_generation`, and `ss_index_folder`/`ss_apply_changes` on a directory at
the largest accepted generation (the next free number is above the limit).
"""
import ctypes
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


def child(lib_path, fn, args):
    lib = ctypes.CDLL(lib_path)
    lib.ss_last_error.restype = ctypes.c_char_p
    lib.ss_free.argtypes = [ctypes.c_void_p]
    if fn == "import":
        d, payload_file = args
        data = Path(payload_file).read_bytes()
        lib.ss_import_json.restype = ctypes.c_int64
        lib.ss_import_json.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
        rc = lib.ss_import_json(d.encode(), data, len(data))
        err = lib.ss_last_error()
        print(json.dumps({"rc": rc, "error": (err or b"").decode()}))
    elif fn in ("apply", "index_folder"):
        lib.ss_apply_changes.restype = ctypes.c_void_p
        lib.ss_index_folder.restype = ctypes.c_void_p
        if fn == "apply":
            d, req_file = args
            ptr = lib.ss_apply_changes(d.encode(), Path(req_file).read_bytes(), None)
        else:
            d, folder = args
            ptr = lib.ss_index_folder(d.encode(), folder.encode(), None)
        if ptr:
            out = ctypes.cast(ptr, ctypes.c_char_p).value.decode()
            lib.ss_free(ptr)
        else:
            out = None
        err = lib.ss_last_error()
        print(json.dumps({"report": out, "error": (err or b"").decode()}))
    elif fn == "status":
        (d,) = args
        lib.ss_open.restype = ctypes.c_void_p
        lib.ss_open.argtypes = [ctypes.c_char_p]
        lib.ss_status.restype = ctypes.c_void_p
        lib.ss_status.argtypes = [ctypes.c_void_p]
        lib.ss_close.argtypes = [ctypes.c_void_p]
        h = lib.ss_open(d.encode())
        if not h:
            print(json.dumps({"status": None, "error": (lib.ss_last_error() or b"").decode()}))
            return
        ptr = lib.ss_status(h)
        out = ctypes.cast(ptr, ctypes.c_char_p).value.decode() if ptr else None
        if ptr:
            lib.ss_free(ptr)
        lib.ss_close(h)
        print(json.dumps({"status": out}))


if len(sys.argv) > 1 and sys.argv[1] == "--call":
    child(sys.argv[2], sys.argv[3], sys.argv[4:])
    sys.exit(0)

SCRATCH = Path(sys.argv[1])
LIBS = [a.split("=", 1) for a in sys.argv[2:]]
BASE = SCRATCH / "s4abi"
if BASE.exists():
    sys.exit(f"{BASE} exists: give a fresh scratch folder")
BASE.mkdir(parents=True)

TOKENS = [
    "9223372036854775807", "9223372036854775808", "18446744073709551615", "18446744073709551616",
    "99999999999999999999999999999999999999", "1" + "0" * 400, "1e19", "1E19", "1.0e19", "9.3e18",
    "9223372036854775807.0", "9223372036854775808.0", "9223372036854775807.5", "1e400",
    "-1", "-0", "-9223372036854775809", "-18446744073709551617", "-1e19", "2.5", "5.0", "0",
    '"9223372036854775808"', '"+9223372036854775808"', '"09223372036854775808"', '"+5"', '"0005"',
    '" 5"', '"abc"', '"5"', '"1e19"', '"-1"', "true", "null", "[]", "{}",
]


def payload(token):
    return ('{"format_version":1,"generation":' + token + ',"analyzer_id":"ascii-alnum-v1",'
            '"embedding_model_id":"none","documents":[{"id":"one","path":"a.md","start_line":1,'
            '"end_line":1,"text":"alpha beta","vector":[]}]}')


def snap(d: Path):
    if not d.exists():
        return None
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:12] if p.is_file() else "<dir>"
            for p in sorted(d.iterdir())}


def call(lib, fn, *args):
    p = subprocess.run([sys.executable, "-I", __file__, "--call", lib, fn, *args], capture_output=True, text=True)
    if p.returncode != 0:
        tail = p.stderr.strip().splitlines()
        return {"signal_or_exit": p.returncode, "stderr_first": tail[0] if tail else "", "stderr_lines": len(tail)}
    return json.loads(p.stdout)


def short(s, base):
    return s.replace(str(base), "<scratch>")


n = 0
for label, lib in LIBS:
    print(f"===== {label}")
    for token in TOKENS:
        n += 1
        pf = BASE / f"p{n}.json"
        pf.write_text(payload(token))
        new_dir = BASE / f"{label}-{n}-new"
        r_new = call(lib, "import", str(new_dir), str(pf))
        left = snap(new_dir)
        old_dir = BASE / f"{label}-{n}-old"
        p1 = BASE / f"p{n}-g1.json"
        p1.write_text(payload("1"))
        r1 = call(lib, "import", str(old_dir), str(p1))
        before = snap(old_dir)
        manifest_before = (old_dir / "MANIFEST").read_bytes()
        r_old = call(lib, "import", str(old_dir), str(pf))
        after = snap(old_dir)
        unchanged = before == after and manifest_before == (old_dir / "MANIFEST").read_bytes()
        status = call(lib, "status", str(old_dir)) if r_old.get("rc", -1) > 0 else None
        print(f"gen {token[:44]!s:46} new: {json.dumps(r_new)} left={left}")
        print(f"{'':50} old: {json.dumps(r_old)} files-unchanged={unchanged}"
              + (f" status-generation={json.loads(status['status'])['generation']}" if status and status.get('status') else ""))
    # expect_generation through ss_apply_changes
    for token in ["9223372036854775807", "9223372036854775808", "18446744073709551616", "1" + "0" * 400,
                  "1e19", "-1", "-9223372036854775809", "5.0", '"5"', "true", "1e400"]:
        n += 1
        d = BASE / f"{label}-{n}-apply"
        p1 = BASE / f"p{n}-g1.json"
        p1.write_text(payload("1"))
        call(lib, "import", str(d), str(p1))
        before = snap(d)
        rq = BASE / f"r{n}.json"
        rq.write_text('{"expect_generation":' + token + ',"changes":[{"op":"remove","root_id":"r-legacy","path":"a.md"}]}')
        r = call(lib, "apply", str(d), str(rq))
        print(f"apply expect_generation {token[:30]:32} {json.dumps(r)} files-unchanged={before == snap(d)}")
    # the next free number after the largest accepted one
    n += 1
    d = BASE / f"{label}-{n}-max"
    pf = BASE / f"p{n}-max.json"
    pf.write_text(payload("9223372036854775807"))
    r = call(lib, "import", str(d), str(pf))
    print(f"import at the largest: {json.dumps(r)}")
    folder = BASE / f"{label}-{n}-folder"
    folder.mkdir()
    (folder / "c.md").write_text("gamma delta\n")
    r = call(lib, "index_folder", str(d), str(folder))
    rep = json.loads(r["report"]) if r.get("report") else None
    print(f"ss_index_folder on it: generation={rep and rep['generation']} error={r.get('error')!r} files={sorted(snap(d))}")
    st = call(lib, "status", str(d))
    print(f"ss_status after: {short(json.dumps(st), BASE)[:300]}")
    rq = BASE / f"r{n}-max.json"
    rq.write_text('{"changes":[{"op":"remove","root_id":"r-legacy","path":"a.md"}]}')
    r = call(lib, "apply", str(d), str(rq))
    rep = json.loads(r["report"]) if r.get("report") else None
    print(f"ss_apply_changes on it: generation={rep and rep['generation']} error={r.get('error')!r}")
    pf2 = BASE / f"p{n}-after.json"
    pf2.write_text(payload("9223372036854775808"))
    r = call(lib, "import", str(d), str(pf2))
    print(f"ss_import_json 2^63 after that: {json.dumps(r)}")
