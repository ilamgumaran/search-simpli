#!/usr/bin/env python3
"""S6-T28 verifier: main's and the head's index folders, file by file (Q1/Q5, ruling 5), and determinism (ruling 7).

    python3 -I index_bytes.py MAIN HEAD WORK NAME=FOLDER...

For each folder: `index FOLDER --out WORK/<b>-<name>` by both binaries (a walk, `--filename-index`), then every file
compared; MANIFEST is checked to be main's with only the meta's `profile` key added (removed and compared). Then
determinism: the head builds the same folder twice more, once from a copy whose files were created in reverse order
(times kept with os.utime), and the three `profile-1.hybprf` and `state-1.hybstate` are compared.
"""
import filecmp
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

main_bin, head_bin, work = sys.argv[1], sys.argv[2], Path(sys.argv[3])
work.mkdir()


def build(binary, folder, out):
    done = subprocess.run([binary, "index", str(folder), "--out", str(out), "--filename-index"], capture_output=True)
    assert done.returncode == 0, done.stderr
    return done.stdout


for item in sys.argv[4:]:
    name, folder = item.split("=", 1)
    folder = Path(folder)
    m, h = work / f"main-{name}", work / f"head-{name}"
    om, oh = build(main_bin, folder, m), build(head_bin, folder, h)
    names_m = sorted(p.name for p in m.iterdir())
    names_h = sorted(p.name for p in h.iterdir())
    same, differ, errors = filecmp.cmpfiles(m, h, sorted(set(names_m) & set(names_h)), shallow=False)
    print(f"{name}: index stdout equal {om == oh}; only head {sorted(set(names_h) - set(names_m))}; only main "
          f"{sorted(set(names_m) - set(names_h))}; differ {differ}; identical {len(same)}")
    a, b = (m / "MANIFEST").read_bytes(), (h / "MANIFEST").read_bytes()
    stripped = re.sub(rb',"profile":\{"file":"profile-1\.hybprf","bytes":\d+,"checksum":"[0-9a-f]{16}"\}', b"", b)
    ia, ib = a.find(b'{"manifest_meta"'), stripped.find(b'{"manifest_meta"')
    print(f"  MANIFEST {len(a)} -> {len(b)} B; payload from the meta on equal once the profile key is removed: "
          f"{a[ia:] == stripped[ib:] if ia >= 0 and ib >= 0 else 'meta not found'}")
    sa, sb = (m / "state-1.hybstate").read_bytes(), (h / "state-1.hybstate").read_bytes()
    print(f"  state-1: {len(sa)} vs {len(sb)} B, bytes that differ {sum(x != y for x, y in zip(sa, sb))}")
    # determinism
    h2 = work / f"head2-{name}"
    build(head_bin, folder, h2)
    rev = work / f"rev-{name}"
    files = sorted(p for p in folder.rglob("*") if p.is_file())
    for p in reversed(files):
        target = rev / p.relative_to(folder)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, target)
        st = p.stat()
        os.utime(target, ns=(st.st_atime_ns, st.st_mtime_ns))
    h3 = work / f"head3-{name}"
    build(head_bin, rev, h3)
    for f in ("profile-1.hybprf", "state-1.hybstate", "MANIFEST", "documents-1.hybseg", "lexical-1.hyblex"):
        print(f"  determinism {f}: second build equal {filecmp.cmp(h / f, h2 / f, shallow=False)}; reversed-order "
              f"copy equal {filecmp.cmp(h / f, h3 / f, shallow=False)}")
