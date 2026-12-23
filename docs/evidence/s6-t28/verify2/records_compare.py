#!/usr/bin/env python3
"""S6-T28 verifier, second pass (T10): every record and `folder_profile` of two builds of the same folder, and every
index file byte for byte.

    python3 -I records_compare.py OLD_SEARCHD NEW_SEARCHD WORK NAME=FOLDER... [NAME=apply:CHANGES.json ...]

A FOLDER is built by the walk (`index FOLDER --out ... --filename-index`); `apply:CHANGES.json` builds by `apply`.
Records are read over `serve` (one process per index); every key of every record is compared, `modified_ms`
included. Then each index file: identical, or, for MANIFEST, identical once the `profile` binding is taken out, or the
profile section (sizes printed). Prints every record that differs, with the keys that differ and both values.
"""
import filecmp
import json
import re
import subprocess
import sys
from pathlib import Path

old_bin, new_bin, work = sys.argv[1], sys.argv[2], Path(sys.argv[3])
work.mkdir()


def build(binary, spec, out):
    if spec.startswith("apply:"):
        args = [binary, "apply", str(out), "--changes", spec[6:]]
    else:
        args = [binary, "index", spec, "--out", str(out), "--filename-index"]
    done = subprocess.run(args, capture_output=True)
    assert done.returncode == 0, (args, done.stderr[-400:])


def records(binary, index):
    p = subprocess.Popen([binary, "serve", str(index)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    n = 0

    def call(method, params):
        nonlocal n
        n += 1
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params}) + "\n")
        p.stdin.flush()
        r = json.loads(p.stdout.readline())
        return r.get("result", r.get("error"))

    files, cursor = [], None
    while True:
        page = call("list_files", {"page_size": 1000, **({"cursor": cursor} if cursor else {})})
        files += page["files"]
        cursor = page.get("next_cursor")
        if not cursor:
            break
    recs = {}
    for f in files:
        r = call("profile", {"root_id": f["root_id"], "path": f["path"]})
        recs[(f["root_id"], f["path"])] = (r.get("profile"), r.get("warnings"))
    fp = call("folder_profile", {})
    fp.pop("generation", None)
    p.stdin.close()
    p.wait(timeout=60)
    return recs, fp


total_diff = 0
for item in sys.argv[4:]:
    name, spec = item.split("=", 1)
    a, b = work / f"old-{name}", work / f"new-{name}"
    build(old_bin, spec, a)
    build(new_bin, spec, b)
    ra, fa = records(old_bin, a)
    rb, fb = records(new_bin, b)
    keys = sorted(set(ra) | set(rb))
    diffs = [k for k in keys if ra.get(k) != rb.get(k)]
    total_diff += len(diffs)
    print(f"{name}: {len(ra)} / {len(rb)} records, {len(diffs)} differ; folder_profile equal {fa == fb}")
    for k in diffs:
        pa, pb = (ra.get(k) or (None, None))[0] or {}, (rb.get(k) or (None, None))[0] or {}
        fields = sorted({f for f in set(pa) | set(pb) if pa.get(f) != pb.get(f)})
        print(f"   {k[1]}: " + "; ".join(f"{f} {json.dumps(pa.get(f), ensure_ascii=False)[:120]} -> "
                                        f"{json.dumps(pb.get(f), ensure_ascii=False)[:120]}" for f in fields)
              + ("" if fields else f" warnings {ra.get(k)} -> {rb.get(k)}"))
    if fa != fb:
        for f in sorted(set(fa) | set(fb)):
            if fa.get(f) != fb.get(f):
                print(f"   folder_profile.{f}: {json.dumps(fa.get(f))[:200]} -> {json.dumps(fb.get(f))[:200]}")
    na, nb = sorted(p.name for p in a.iterdir()), sorted(p.name for p in b.iterdir())
    same, differ, _ = filecmp.cmpfiles(a, b, sorted(set(na) & set(nb)), shallow=False)
    other = [f for f in differ if f != "MANIFEST" and not f.startswith("profile-")]
    ma, mb = (a / "MANIFEST").read_bytes(), (b / "MANIFEST").read_bytes()
    pat = rb',"profile":\{"file":"profile-\d+\.hybprf","bytes":\d+,"checksum":"[0-9a-f]{16}"\}'
    sa, sb = re.sub(pat, b"", ma), re.sub(pat, b"", mb)
    meta_equal = sa[sa.find(b'{"manifest_meta"'):] == sb[sb.find(b'{"manifest_meta"'):]
    sec = [f for f in na if f.startswith("profile-")]
    sizes = [((a / f).stat().st_size, (b / f).stat().st_size) for f in sec if f in nb]
    print(f"   files: identical {len(same)}; differ {differ}; differ other than MANIFEST and section {other}; "
          f"names only old {sorted(set(na) - set(nb))} only new {sorted(set(nb) - set(na))}; MANIFEST meta equal "
          f"without profile {meta_equal}; section sizes old/new {sizes}")
print(f"TOTAL records differing: {total_diff}")
