#!/usr/bin/env python3
"""S6-T28 Part 1, ruling 4: what recording a modification time does, shown with `main`'s `searchd` (no change to it).

    mtime_demo.py SEARCHD FOLDER WORK

WORK must not exist; the script makes it and leaves its indexes there (remove it by its literal path afterwards).
It prints, for FOLDER (a copy is made, FOLDER itself is never touched):

1. Two builds of the same folder, the second after every file's modification time was moved one day on (bytes
   unchanged): which index files differ. Today the walk records no time, so none should.
2. One file touched (its time moved 60 s on, bytes unchanged), then `searchd index --update`: the report, and which
   section files of generation 2 differ in bytes from generation 1's (the names differ by the generation number).
3. The path a recorded time takes today: two copies of one index, each given the same `apply` batch that changes
   every file to its own bytes, one batch with `mtime_ms` on every change and one without. Which index files of the
   two results differ, and their sizes: what the walk recording `mtime_ms` would do to an index's bytes.
4. `searchd list-files --json` on the first index: the `mtime_ms` a caller gets today.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]) -> str:
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode != 0:
        raise SystemExit(f"failed ({done.returncode}): {' '.join(cmd[:3])} ...\n{done.stderr}")
    return done.stdout


def digests(index: Path) -> dict[str, tuple[int, str]]:
    out = {}
    for p in sorted(index.iterdir()):
        if p.is_file() and p.name != "WRITER.LOCK":
            data = p.read_bytes()
            out[p.name] = (len(data), hashlib.sha256(data).hexdigest()[:16])
    return out


def generation_name(name: str) -> str:
    stem, _, ext = name.rpartition(".")
    if "-" in stem and stem.rsplit("-", 1)[1].isdigit():
        return stem.rsplit("-", 1)[0] + "-N." + ext
    return name


def compare(a: dict, b: dict) -> list[str]:
    na = {generation_name(k): v for k, v in a.items()}
    nb = {generation_name(k): v for k, v in b.items()}
    lines = []
    for name in sorted(set(na) | set(nb)):
        x, y = na.get(name), nb.get(name)
        same = x == y
        lines.append(f"  {name:<28} {'same' if same else 'DIFFERS'}  {x[0] if x else '-':>9} B -> "
                     f"{y[0] if y else '-':>9} B")
    return lines


def files_of(folder: Path) -> list[str]:
    out = []
    for p in sorted(folder.rglob("*")):
        rel = p.relative_to(folder).as_posix()
        if p.is_file() and not any(part.startswith(".") for part in rel.split("/")):
            out.append(rel)
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    searchd, folder, work = argv[0], Path(argv[1]), Path(argv[2])
    work.mkdir()
    copy = work / "folder"
    run(["cp", "-c", "-R", str(folder), str(copy)])
    paths = files_of(copy)

    print("1. two builds, every file's time moved one day on between them (bytes unchanged)")
    run([searchd, "index", str(copy), "--out", str(work / "a"), "--filename-index"])
    for rel in paths:
        st = os.stat(copy / rel)
        os.utime(copy / rel, ns=(st.st_atime_ns, st.st_mtime_ns + 86_400 * 10**9))
    run([searchd, "index", str(copy), "--out", str(work / "b"), "--filename-index"])
    print("\n".join(compare(digests(work / "a"), digests(work / "b"))))

    print(f"\n2. one file touched (+60 s, bytes unchanged): {paths[0]}; `index --update`")
    before = digests(work / "a")
    st = os.stat(copy / paths[0])
    os.utime(copy / paths[0], ns=(st.st_atime_ns, st.st_mtime_ns + 60 * 10**9))
    report = run([searchd, "index", str(copy), "--out", str(work / "a"), "--filename-index", "--update"])
    print("  report: " + " ".join(report.split())[:600])
    after = {k: v for k, v in digests(work / "a").items() if k not in before or k in ("MANIFEST", "INDEX-STATE.json")}
    print("  generation 1 -> generation 2 (section files by kind):")
    print("\n".join(compare({k: v for k, v in before.items()}, after)))

    print("\n3. the same apply batch (every file changed to its own bytes) with and without `mtime_ms`")
    for name in ("c", "d"):
        run([searchd, "index", str(copy), "--out", str(work / name), "--filename-index"])
    changes = []
    for rel in paths:
        data = (copy / rel).read_bytes()
        changes.append({"op": "change", "root_id": "r-legacy", "path": rel,
                        "content_base64": base64.b64encode(data).decode()})
    with_time = {"changes": [dict(c, mtime_ms=1_767_225_600_000 + k) for k, c in enumerate(changes)]}
    without = {"changes": changes}
    (work / "with-time.json").write_text(json.dumps(with_time))
    (work / "without.json").write_text(json.dumps(without))
    out_c = run([searchd, "apply", str(work / "c"), "--changes", str(work / "with-time.json"), "--filename-index",
                 "--json"])
    out_d = run([searchd, "apply", str(work / "d"), "--changes", str(work / "without.json"), "--filename-index",
                 "--json"])
    report_c, report_d = json.loads(out_c), json.loads(out_d)
    differ = sorted(k for k in set(report_c) | set(report_d) if report_c.get(k) != report_d.get(k))
    print(f"  apply report keys that differ: {differ or 'none'} (`ms` is the apply's own wall time)")
    print("  report (without mtime_ms): " + json.dumps(report_d, sort_keys=True)[:600])
    print("  the two results (with mtime_ms -> without):")
    print("\n".join(compare(digests(work / "c"), digests(work / "d"))))

    print("\n4. list-files --json on the first index, first entry")
    listed = json.loads(run([searchd, "list-files", str(work / "b"), "--json", "--page-size", "1"]))
    print("  " + json.dumps(listed, sort_keys=True)[:600])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
