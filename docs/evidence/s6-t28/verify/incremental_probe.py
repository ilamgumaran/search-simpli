#!/usr/bin/env python3
"""S6-T28 verifier: the incremental path (the specification's test, FR-49): carried, recomputed, removed, moved,
renamed to another extension, touched; through `apply` and through `index --update`, each against a fresh build of
the same final state (every record, folder_profile, and the profile section's bytes).

    python3 -I incremental_probe.py SEARCHD WORK
"""
import base64
import filecmp
import json
import os
import subprocess
import sys
from pathlib import Path

searchd, work = sys.argv[1], Path(sys.argv[2])
work.mkdir()

S0 = {
    "letter.json": ("Dear Sam,\nThe hall is booked for Friday.\nBest, Ola\n", 1_700_000_000_000),
    "a.md": ("Hello\nWorld\n", 1_700_000_000_001),
    "keep.txt": ("Nothing changes in this note at all.\n", 1_700_000_000_002),
    "gone.txt": ("This one is removed.\n", 1_700_000_000_003),
    "touch.txt": ("Only the time of this one changes.\n", 1_700_000_000_004),
    "changed.csv": ("a,b,c\n1,2,3\n", 1_700_000_000_005),
    "dup1.txt": ("same bytes\n", 1_700_000_000_006),
}
# the final state
S1 = {
    "letter.txt": S0["letter.json"],                      # moved to another extension: kind json->prose
    "sub/a.txt": S0["a.md"],                              # moved into a folder and out of Markdown
    "keep.txt": S0["keep.txt"],                           # unchanged
    "touch.txt": (S0["touch.txt"][0], 1_700_000_999_999),  # touched
    "changed.csv": ("a,b,c\n1,2,3\n4,5,6\n7,8,9\n", 1_700_000_000_105),  # changed
    "dup1.txt": S0["dup1.txt"],
    "dup2.txt": ("same bytes\n", 1_700_000_000_007),       # added, a copy
}


def run(*args):
    d = subprocess.run([searchd, *map(str, args)], capture_output=True, text=True)
    if d.returncode != 0:
        print("FAILED", args, d.stderr[:300])
    return d.stdout


def b64(t):
    return base64.b64encode(t.encode()).decode()


def records(ix):
    files = json.loads(run("list-files", ix, "--page-size", "1000", "--json"))["files"]
    return {f["path"]: json.loads(run("profile", ix, f["root_id"], f["path"], "--json"))["profile"] for f in files}


def compare(label, inc, fresh):
    a, b = records(inc), records(fresh)
    diff = [k for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
    fa = json.loads(run("folder-profile", inc, "--json"))
    fb = json.loads(run("folder-profile", fresh, "--json"))
    fa.pop("generation"), fb.pop("generation")
    sec_a = sorted(inc.glob("profile-*.hybprf"))[-1]
    sec_b = sorted(fresh.glob("profile-*.hybprf"))[-1]
    print(f"{label}: files {sorted(a)}; records differing from a fresh build {diff}; folder_profile equal {fa == fb}; "
          f"section bytes equal {filecmp.cmp(sec_a, sec_b, shallow=False)}")
    for k in diff:
        print(f"   {k}: incremental {json.dumps(a.get(k))[:300]}\n   {' ' * len(k)}  fresh       {json.dumps(b.get(k))[:300]}")
    for k in ("letter.txt", "sub/a.txt", "touch.txt"):
        if k in a:
            print(f"   {k}: kind {a[k]['kind']}, title {a[k]['title']!r}, modified_ms {a[k]['modified_ms']}")
    return a


# --- apply -------------------------------------------------------------------------------------------------
roots = [{"root_id": "h", "kind": "host"}]
req0 = {"roots": roots, "changes": [{"op": "add", "root_id": "h", "path": p, "content_base64": b64(t), "mtime_ms": m}
                                    for p, (t, m) in S0.items()]}
(work / "req0.json").write_text(json.dumps(req0))
A = work / "apply-inc"
run("apply", A, "--changes", work / "req0.json")
before = records(A)
req1 = {"changes": [
    {"op": "move", "root_id": "h", "moved_from": "letter.json", "path": "letter.txt", "mtime_ms": S1["letter.txt"][1]},
    {"op": "move", "root_id": "h", "moved_from": "a.md", "path": "sub/a.txt", "mtime_ms": S1["sub/a.txt"][1]},
    {"op": "remove", "root_id": "h", "path": "gone.txt"},
    {"op": "change", "root_id": "h", "path": "touch.txt", "content_base64": b64(S1["touch.txt"][0]),
     "mtime_ms": S1["touch.txt"][1]},
    {"op": "change", "root_id": "h", "path": "changed.csv", "content_base64": b64(S1["changed.csv"][0]),
     "mtime_ms": S1["changed.csv"][1]},
    {"op": "add", "root_id": "h", "path": "dup2.txt", "content_base64": b64(S1["dup2.txt"][0]), "mtime_ms": S1["dup2.txt"][1]},
]}
(work / "req1.json").write_text(json.dumps(req1))
print("apply report:", run("apply", A, "--changes", work / "req1.json", "--json")[:400])
reqf = {"roots": roots, "changes": [{"op": "add", "root_id": "h", "path": p, "content_base64": b64(t), "mtime_ms": m}
                                    for p, (t, m) in S1.items()]}
(work / "reqf.json").write_text(json.dumps(reqf))
AF = work / "apply-fresh"
run("apply", AF, "--changes", work / "reqf.json")
print(f"before the moves: letter.json kind {before['letter.json']['kind']}, a.md kind {before['a.md']['kind']}")
compare("apply", A, AF)

# --- index --update ---------------------------------------------------------------------------------------
F = work / "folder"


def write_state(state, base):
    for p, (t, m) in state.items():
        f = base / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(t)
        os.utime(f, ns=(m * 1_000_000, m * 1_000_000))


write_state(S0, F)
W = work / "walk-inc"
run("index", F, "--out", W, "--filename-index")
os.rename(F / "letter.json", F / "letter.txt")
(F / "sub").mkdir()
os.rename(F / "a.md", F / "sub" / "a.txt")
(F / "gone.txt").unlink()
write_state({k: S1[k] for k in ("touch.txt", "changed.csv", "dup2.txt")}, F)
for k in ("letter.txt", "sub/a.txt"):  # a rename keeps the time; set it to the final state's
    m = S1[k][1]
    os.utime(F / k, ns=(m * 1_000_000, m * 1_000_000))
print("update report:", run("index", F, "--out", W, "--filename-index", "--update")[:400].replace("\n", " "))
G = work / "folder-fresh"
write_state(S1, G)
WF = work / "walk-fresh"
run("index", G, "--out", WF, "--filename-index")
compare("index --update", W, WF)

# a touch alone, then an update: only modified_ms moves
os.utime(F / "keep.txt", ns=(1_800_000_000_000 * 1_000_000, 1_800_000_000_000 * 1_000_000))
r0 = records(W)
print("touch-only update report:", run("index", F, "--out", W, "--filename-index", "--update")[:300].replace("\n", " "))
r1 = records(W)
print("touch only: fields that changed:", {k: [f for f in r1[k] if r1[k][f] != r0[k].get(f)] for k in r1 if r1[k] != r0.get(k)})
