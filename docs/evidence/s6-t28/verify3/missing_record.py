#!/usr/bin/env python3
"""S6-T28 verifier, third pass (V2): can a healthy index trip `MissingRecord`?

    python3 -I missing_record.py MAIN R3 R3_DEBUG WORK

Each case builds an index the way a host or a user would, with `main` (1046936) and rework 3 (138e57d) in the
orders named, then asks rework 3 (ReleaseSmall, and Debug for the last step's asserts) for `folder-profile` and
`profile` of every listed file, and reports any `profile_section_unusable` warning (a false refusal) and how many
records carry a modification time. All content is invented.
"""
import base64
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

MAIN, R3, R3D, work = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
work.mkdir()
BIG = 10 * 1024 * 1024 + 1

ODD = {
    "empty.txt": b"",
    "spaces.txt": b"   \n\t\n",
    "punct.txt": b"!!! ... ??? --- ***\n",
    "binary.bin": b"\x00\x01\x02PK\x03\x04" * 50,
    "latin1.txt": "caf\xe9 cr\xe8me br\xfbl\xe9e\n".encode("latin-1"),
    "bom-only.txt": b"\xef\xbb\xbf",
    "crlf-only.txt": b"\r\n\r\n",
    "front-only.md": b"---\ntitle: x\n---\n",
    "notes/plan.md": b"# Plan\n\nMeet on 2026-03-04 to agree the orchard budget.\n",
    "notes/costs.csv": b"item,amount\nseed,12.50\nfence,40\n",
    "deep/" + "d" * 200 + "/" + "f" * 200 + ".txt": b"a deep file with a long name\n",
    ".hidden.txt": b"a dot file\n",
    "unicode-தமிழ்.txt": "தமிழ் உரை\n".encode(),
    "same-a.txt": b"the same words in two files\n",
    "same-b.txt": b"the same words in two files\n",
}


def write_folder(folder, files):
    for name, data in files.items():
        p = folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)


def sh(*args, ok=True):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    if ok and r.returncode != 0:
        raise SystemExit(f"{args} exit {r.returncode}: {r.stderr[-800:]}")
    return r


def b64(b):
    return base64.b64encode(b).decode()


def changes_file(name, changes, roots=None):
    req = {"changes": changes}
    if roots is not None:
        req["roots"] = roots
    p = work / f"{name}.json"
    p.write_text(json.dumps(req))
    return p


def host(root_id, retain=True, kind="host"):
    return {"root_id": root_id, "label": root_id, "kind": kind, "required_labels": [], "retain_source": retain}


def adds(root_id, files, mtime=1764000000000, op="add"):
    return [{"op": op, "root_id": root_id, "path": p, "content_base64": b64(d), "mtime_ms": mtime + k}
            for k, (p, d) in enumerate(files.items())]


def check(name, index):
    out = {}
    for label, binary in (("rs", R3), ("dbg", R3D)):
        fp = sh(binary, "folder-profile", index, "--json", ok=False)
        if fp.returncode != 0:
            out[label] = f"folder-profile exit {fp.returncode} {fp.stderr[-300:]}"
            continue
        fpj = json.loads(fp.stdout)
        warn = sorted({w["code"] for w in fpj["warnings"]})
        reason = [w["message"] for w in fpj["warnings"] if w["code"] == "profile_section_unusable"]
        files, cursor = [], None
        while True:
            args = [binary, "list-files", index, "--json", "--page-size", "1000"] + (["--cursor", cursor] if cursor else [])
            lf = json.loads(sh(*args).stdout)
            files += [(f["root_id"], f["path"], f["status"]) for f in lf["files"]]
            cursor = lf.get("next_cursor")
            if not cursor:
                break
        pw, timed, none, errors = set(), 0, 0, 0
        for root, path, status in files:
            r = sh(binary, "profile", index, root, path, "--json", ok=False)
            if r.returncode != 0:
                errors += 1
                continue
            j = json.loads(r.stdout)
            pw |= {w["code"] for w in j["warnings"]}
            if j["profile"] is None:
                none += 1
            elif j["profile"]["modified_ms"] is not None:
                timed += 1
        out[label] = (f"files {len(files)} (pending {sum(1 for f in files if f[2] == 'pending')}); folder-profile "
                      f"warnings {warn}{' ' + reason[0][:90] if reason else ''}; profile warnings {sorted(pw)}; "
                      f"records with a time {timed}, null records {none}, profile errors {errors}")
    bad = any("profile_section_unusable" in str(v) or "exit" in str(v)[:30] for v in out.values())
    print(f"{'FALSE REFUSAL ' if bad else ''}{name}\n   rs:  {out['rs']}\n   dbg: {out['dbg']}", flush=True)


# 1. Walk builds of a folder of odd files, plain and with the file-name channel, and a too-large file.
f1 = work / "odd"
write_folder(f1, ODD)
(f1 / "big.txt").write_bytes(b"x" * BIG)
os.symlink("notes/plan.md", f1 / "link-to-plan.md")
sh(R3, "index", f1, "--out", work / "i1")
check("1a walk of odd files (empty, blank, punctuation, binary, Latin-1, BOM only, front matter only, >10 MiB, "
      "dot file, symlink, copies)", work / "i1")
sh(R3, "index", f1, "--out", work / "i1f", "--filename-index")
check("1b the same with --filename-index", work / "i1f")

# 2. --update after removing, renaming, adding, emptying, making binary, making too large, touching.
shutil.copytree(work / "i1", work / "i2")
(f1 / "same-b.txt").unlink()
(f1 / "notes/plan.md").rename(f1 / "notes/plan-renamed.md")
(f1 / "added.txt").write_bytes(b"a file added later\n")
(f1 / "punct.txt").write_bytes(b"")
(f1 / "latin1.txt").write_bytes(b"\x00\xff\x00binary now")
(f1 / "notes/costs.csv").write_bytes(b"y," * (BIG // 2 + 1))
os.utime(f1 / "spaces.txt", (1700000000, 1700000000))
sh(R3, "index", f1, "--out", work / "i2", "--update")
check("2 walk, then --update after a remove, a rename, an add, a file emptied, made binary, made too large, a "
      "touch", work / "i2")

# 3. A host root fed by apply: odd files and a pending one; then remove, move, change, re-add unchanged content,
#    pending made whole, a second root added and removed.
roots = [host("h")]
small = {k: v for k, v in ODD.items()}
c = adds("h", small) + [{"op": "pending", "root_id": "h", "path": "later.md", "size": 100}]
sh(R3, "apply", work / "i3", "--changes", changes_file("3a", c, roots))
check("3a apply: a host root of odd files and one pending", work / "i3")
c = [{"op": "remove", "root_id": "h", "path": "same-b.txt"},
     {"op": "move", "root_id": "h", "path": "notes/moved.md", "moved_from": "notes/plan.md"},
     {"op": "change", "root_id": "h", "path": "punct.txt", "content_base64": b64(b"now words\n"), "mtime_ms": 5},
     {"op": "add", "root_id": "h", "path": "same-a.txt", "content_base64": b64(ODD["same-a.txt"]), "mtime_ms": 6},
     {"op": "add", "root_id": "h", "path": "later.md", "content_base64": b64(b"# Later\n\nnow here\n"), "mtime_ms": 7}]
sh(R3, "apply", work / "i3", "--changes", changes_file("3b", c, roots + [host("h2")]))
check("3b apply: remove, move, change, unchanged content re-added, pending made whole, a new empty root", work / "i3")
c = adds("h2", {"x.txt": b"second root file\n"})
sh(R3, "apply", work / "i3", "--changes", changes_file("3c", c, roots + [host("h2")]))
c = [{"op": "remove_root", "root_id": "h2"}]
sh(R3, "apply", work / "i3", "--changes", changes_file("3d", c, roots))
check("3c-d apply: files in a second root, then remove_root", work / "i3")

# 4. A root that keeps no bytes beside one that does.
c = adds("loc", {"a.txt": b"kept nowhere\n", "b.md": b"# B\n"}) + adds("h", {"c.txt": b"kept\n"})
sh(R3, "apply", work / "i4", "--changes", changes_file("4", c, [host("loc", retain=False, kind="local"), host("h")]))
check("4 apply: a root with retain_source false beside a host root", work / "i4")

# 5. retain_source flipped: false, then true with one file changed (the others carried without bytes).
c = adds("f", {"a.txt": b"first\n", "b.txt": b"second\n"})
sh(R3, "apply", work / "i5", "--changes", changes_file("5a", c, [host("f", retain=False)]))
c = [{"op": "change", "root_id": "f", "path": "a.txt", "content_base64": b64(b"first, changed\n"), "mtime_ms": 9}]
sh(R3, "apply", work / "i5", "--changes", changes_file("5b", c, [host("f", retain=True)]))
check("5 apply: a root with retain_source false, then true and one file changed", work / "i5")
c = [{"op": "change", "root_id": "f", "path": "a.txt", "content_base64": b64(b"again\n"), "mtime_ms": 10}]
sh(R3, "apply", work / "i5", "--changes", changes_file("5c", c, [host("f", retain=False)]))
check("5c then false again with one file changed", work / "i5")

# 6. A walk build, then apply adds a host root.
f6 = work / "walk6"
write_folder(f6, {"w.md": b"# W\n\nwalked\n", "v.txt": b"walked too\n"})
sh(R3, "index", f6, "--out", work / "i6")
c = adds("h", {"a.txt": b"from the host\n"})
sh(R3, "apply", work / "i6", "--changes", changes_file("6", c, [host("h")]))
check("6 walk build, then apply adds a host root", work / "i6")

# 7. Built by main, then updated by rework 3: walk then --update with nothing changed and with one change; apply
#    then apply with one change, and with unchanged content re-added.
f7 = work / "walk7"
write_folder(f7, {k: v for k, v in ODD.items() if not k.startswith("deep")})
sh(MAIN, "index", f7, "--out", work / "i7a")
check("7a main walk build, read by rework 3", work / "i7a")
shutil.copytree(work / "i7a", work / "i7b")
sh(R3, "index", f7, "--out", work / "i7a", "--update")
check("7b main walk build, rework 3 --update with nothing changed", work / "i7a")
(f7 / "notes/plan.md").write_bytes(b"# Plan\n\nchanged\n")
sh(R3, "index", f7, "--out", work / "i7b", "--update")
check("7c main walk build, rework 3 --update with one file changed", work / "i7b")
c = adds("h", {"a.txt": b"one\n", "b.md": b"# B\n\nbee\n", "c.csv": b"x,y\n1,2\n"})
sh(MAIN, "apply", work / "i7d", "--changes", changes_file("7d", c, [host("h")]))
c = [{"op": "change", "root_id": "h", "path": "a.txt", "content_base64": b64(b"one, changed\n"), "mtime_ms": 3}]
sh(R3, "apply", work / "i7d", "--changes", changes_file("7e", c))
check("7d-e main apply build, rework 3 apply with one file changed", work / "i7d")
c = adds("h", {"a.txt": b"one\n", "b.md": b"# B\n\nbee\n", "c.csv": b"x,y\n1,2\n"})
sh(MAIN, "apply", work / "i7f", "--changes", changes_file("7f", c, [host("h")]))
c = adds("h", {"b.md": b"# B\n\nbee\n"})
sh(R3, "apply", work / "i7f", "--changes", changes_file("7g", c))
check("7f-g main apply build, rework 3 apply re-adding one file's unchanged content", work / "i7f")
c = [{"op": "pending", "root_id": "h", "path": "p.txt", "size": 4}]
shutil.copytree(work / "i7f", work / "i7h")
sh(MAIN, "apply", work / "i7h", "--changes", changes_file("7h", adds("h", {"z.txt": b"zed\n"})))
sh(R3, "apply", work / "i7h", "--changes", changes_file("7i", c))
check("7h-i main apply over a rework 3 index (section dropped), then rework 3 apply of a pending file only",
      work / "i7h")

# 8. The reverse: built by rework 3, updated by main, then read and updated by rework 3.
f8 = work / "walk8"
write_folder(f8, {k: v for k, v in ODD.items() if not k.startswith("deep")})
sh(R3, "index", f8, "--out", work / "i8")
(f8 / "added.txt").write_bytes(b"added under main\n")
sh(MAIN, "index", f8, "--out", work / "i8", "--update")
check("8a rework 3 walk build, main --update, read by rework 3", work / "i8")
(f8 / "added2.txt").write_bytes(b"added under rework 3\n")
sh(R3, "index", f8, "--out", work / "i8", "--update")
check("8b then rework 3 --update", work / "i8")
c = adds("h", {"a.txt": b"one\n", "b.md": b"# B\n"})
sh(R3, "apply", work / "i8c", "--changes", changes_file("8c", c, [host("h")]))
sh(MAIN, "apply", work / "i8c", "--changes", changes_file("8d", adds("h", {"c.txt": b"under main\n"})))
check("8c-d rework 3 apply build, main apply, read by rework 3", work / "i8c")
sh(R3, "apply", work / "i8c", "--changes", changes_file("8e", adds("h", {"d.txt": b"under rework 3\n"})))
check("8e then rework 3 apply of one new file", work / "i8c")
sh(R3, "apply", work / "i8c", "--changes", changes_file("8f", [{"op": "remove", "root_id": "h", "path": "d.txt"}]))
check("8f then rework 3 apply of a remove only", work / "i8c")
