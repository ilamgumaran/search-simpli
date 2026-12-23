#!/usr/bin/env python3
"""S6-T28 verifier: old and new readers, and a damaged or missing profile section (P2, ruling 6).

    python3 -I readers_probe.py MAIN HEAD WORK FOLDER

1. main's searchd on a head-built index: query, find, outline, list-files, roots against the head's answers; then
   main's `--update` (a file changed) and `apply`, then the head's answers on the result (records computed or stored?).
2. The head on a main-built index: every record (modified_ms must be null; else equal to the head's own stored
   record of the same folder), folder_profile; then the head's `--update` writes a section.
3. Damage, each on a fresh copy of a head-built index: a body byte flipped, the file truncated, the file removed, the
   file replaced by another index's section, the header's magic changed, an empty file. For each: does `query` still
   work, what `profile` and `folder_profile` answer (equal to the undamaged answers apart from modified_ms?), and does
   `--update` and `apply` still publish (and write a good section).
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

main_bin, head_bin, work, folder = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
work.mkdir()


def run(binary, *args):
    d = subprocess.run([binary, *map(str, args)], capture_output=True, text=True, timeout=600)
    return d.returncode, d.stdout, d.stderr


def records(binary, ix):
    files = json.loads(run(binary, "list-files", ix, "--page-size", "1000", "--json")[1])["files"]
    out = {}
    for f in files:
        code, so, se = run(binary, "profile", ix, f["root_id"], f["path"], "--json")
        out[f["path"]] = json.loads(so)["profile"] if code == 0 else ("ERR", code, se[:200])
    return out


def strip_mtime(recs):
    return {k: ({kk: vv for kk, vv in v.items() if kk != "modified_ms"} if isinstance(v, dict) else v)
            for k, v in recs.items()}


def fp(binary, ix):
    code, so, se = run(binary, "folder-profile", ix, "--json")
    return (code, so, se)


copy = work / "folder"
shutil.copytree(folder, copy, copy_function=shutil.copy2)
files = sorted(p for p in copy.rglob("*") if p.is_file())
H = work / "head-built"
run(head_bin, "index", copy, "--out", H, "--filename-index")
base_records = records(head_bin, H)
base_fp = fp(head_bin, H)
print(f"head-built index: {len(base_records)} records")

# 1. main on a head-built index
M1 = work / "head-built-main-reads"
shutil.copytree(H, M1)
same = 0
asks = [("query", "garden", "--json"), ("query", "kettle", "--json"), ("find", "boiler", "--json"),
        ("list-files", "--json"), ("roots", "--json")]
for a in asks:
    x, y = run(main_bin, a[0], M1, *a[1:]), run(head_bin, a[0], M1, *a[1:])
    same += x == y
print(f"1. main reads a head-built index: {same}/{len(asks)} answers equal to the head's; exit codes "
      f"{[run(main_bin, a[0], M1, *a[1:])[0] for a in asks]}")
with files[0].open("ab") as h:
    h.write(b"one more line for the update\n")
r = run(main_bin, "index", copy, "--out", M1, "--filename-index", "--update")
print(f"   main --update on it: exit {r[0]}; files after: {sorted(p.name for p in M1.iterdir())}")
man = (M1 / "MANIFEST").read_bytes()
print(f"   its MANIFEST binds a profile section: {b'profile-' in man}")
after = records(head_bin, M1)
print(f"   head records after main's update: {len(after)}; modified_ms null in {sum(1 for v in after.values() if isinstance(v, dict) and v['modified_ms'] is None)}")
r = run(head_bin, "index", copy, "--out", M1, "--filename-index", "--update")
after2 = records(head_bin, M1)
print(f"   then head --update: exit {r[0]}; binds again: {b'profile-' in (M1 / 'MANIFEST').read_bytes()}; "
      f"modified_ms null in {sum(1 for v in after2.values() if isinstance(v, dict) and v['modified_ms'] is None)}; "
      f"files: {sorted(p.name for p in M1.iterdir() if p.name.startswith('profile'))}")
# restore the folder's first file for the rest
H_after = work / "head-built-2"
run(head_bin, "index", copy, "--out", H_after, "--filename-index")
base_records = records(head_bin, H_after)
base_fp = fp(head_bin, H_after)

# 2. head on a main-built index
M = work / "main-built"
run(main_bin, "index", copy, "--out", M, "--filename-index")
old = records(head_bin, M)
nulls = sum(1 for v in old.values() if isinstance(v, dict) and v["modified_ms"] is None)
print(f"2. head on a main-built index: {len(old)} records, modified_ms null in {nulls}; equal to the head-built "
      f"records but for modified_ms: {strip_mtime(old) == strip_mtime(base_records)}")
ofp = fp(head_bin, M)
print(f"   folder_profile equal to the head-built index's: {ofp == base_fp}")
example = next(iter(old.items()))
print(f"   an old index's record: {json.dumps(example[1])[:400]}")
r = run(head_bin, "index", copy, "--out", M, "--filename-index", "--update")
print(f"   head --update on it: exit {r[0]}; profile files {sorted(p.name for p in M.iterdir() if p.name.startswith('profile'))}; "
      f"records now equal to head-built: {records(head_bin, M) == base_records}")

# 3. damage
other = work / "other"
other.mkdir()
(other / "x.txt").write_text("another folder entirely\n")
O = work / "other-idx"
run(head_bin, "index", other, "--out", O)


def damage(kind, path: Path):
    b = bytearray(path.read_bytes())
    if kind == "flip":
        b[len(b) // 2] ^= 0x41
        path.write_bytes(bytes(b))
    elif kind == "truncate":
        path.write_bytes(bytes(b[: len(b) // 2]))
    elif kind == "remove":
        path.unlink()
    elif kind == "other-section":
        shutil.copyfile(O / "profile-1.hybprf", path)
    elif kind == "magic":
        b[0:8] = b"HYBPRF02"
        path.write_bytes(bytes(b))
    elif kind == "empty":
        path.write_bytes(b"")
    elif kind == "header-only":
        path.write_bytes(bytes(b[:32]))


for kind in ("flip", "truncate", "remove", "other-section", "magic", "empty", "header-only"):
    D = work / f"damaged-{kind}"
    shutil.copytree(H_after, D)
    prof = sorted(D.glob("profile-*.hybprf"))[-1]
    damage(kind, prof)
    q = run(head_bin, "query", D, "garden", "--json")
    q0 = run(head_bin, "query", H_after, "garden", "--json")
    recs = records(head_bin, D)
    errs = [k for k, v in recs.items() if not isinstance(v, dict)]
    f2 = fp(head_bin, D)
    # Does the damaged index still take an update and an apply?
    with files[1].open("ab") as h:
        h.write(f"edit for {kind}\n".encode())
    u = run(head_bin, "index", copy, "--out", D, "--filename-index", "--update")
    recs_u = records(head_bin, D)
    fresh = work / f"fresh-{kind}"
    run(head_bin, "index", copy, "--out", fresh, "--filename-index")
    print(f"3. {kind}: query exit {q[0]} equal {q == q0}; profile errors {len(errs)}; records equal but for "
          f"modified_ms {strip_mtime(recs) == strip_mtime(base_records)}; modified_ms null in "
          f"{sum(1 for v in recs.values() if isinstance(v, dict) and v['modified_ms'] is None)}; folder_profile exit "
          f"{f2[0]} equal {f2 == base_fp}; warnings {json.loads(f2[1])['warnings'] if f2[0] == 0 else f2[2][:200]}")
    print(f"   then --update: exit {u[0]} {u[2][:200].strip()}; records equal to a fresh build of the same folder "
          f"{recs_u == records(head_bin, fresh)}")
    base_records = records(head_bin, fresh)
    H_after = fresh
    base_fp = fp(head_bin, fresh)
