"""S6-T28 Part 2, ruling P2: an older reader and the profile section, both ways.

Usage: python3 -I old_reader.py <main-searchd> <head-searchd> <folder> <work-dir>

A. The head indexes <folder> (a walk, so the section and the times are written). Main's `searchd` opens it,
   answers query, find, outline and list-files exactly as the head does on the same index, then updates it
   (`index --update`, one file changed in a copy of the folder) and answers again; the head then opens the
   index main updated (its MANIFEST has no `profile` key; main left `profile-1.hybprf` on disk) and gives
   `profile` and `folder_profile` computed from the source section.
B. Main indexes <folder>; the head opens it (no section), answers the same reads as main, and gives
   `profile` and `folder_profile` computed from the source section, equal to the records the head stores
   for the same folder apart from `modified_ms`; then the head updates it and the section is there.
C. The head's index with its section damaged (one byte flipped) still answers `profile`, from the source
   section, with `modified_ms` null.

Prints one line per check. All content is invented."""

import json
import shutil
import subprocess
import sys
from pathlib import Path


def run(binary, *args):
    done = subprocess.run([binary, *args], capture_output=True, stdin=subprocess.DEVNULL, timeout=600)
    return done.returncode, done.stdout, done.stderr


def js(binary, *args):
    code, out, err = run(binary, *args, "--json")
    assert code == 0, (args, err)
    return json.loads(out)


def files_of(dir_: Path) -> list[str]:
    return sorted(p.name for p in dir_.iterdir() if p.is_file())


def profiles(binary, index: Path) -> dict:
    listed = js(binary, "list-files", str(index), "--page-size", "1000")["files"]
    return {(f["root_id"], f["path"]): js(binary, "profile", str(index), f["root_id"], f["path"])["profile"]
            for f in listed}


def reads(binary, index: Path, word: str, item: dict) -> list:
    return [run(binary, "query", str(index), word, "--json"), run(binary, "find", str(index), word, "--json"),
            run(binary, "outline", str(index), item["root_id"], item["path"], "--json"),
            run(binary, "list-files", str(index), "--json", "--page-size", "1000")]


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"{'ok  ' if ok else 'FAIL'} {label}" + (f": {detail}" if detail else ""))


def main(argv: list[str]) -> int:
    main_bin, head_bin, folder, work = argv[1], argv[2], Path(argv[3]), Path(argv[4])
    word = "lantern"
    # A.
    a = work / "a-head-built"
    assert run(head_bin, "index", str(folder), "--out", str(a))[0] == 0
    item = next(f for f in js(head_bin, "list-files", str(a), "--page-size", "1000")["files"] if f["chunks"])
    check("A. the head's index has the section", "profile-1.hybprf" in files_of(a), str(files_of(a)))
    same = reads(main_bin, a, word, item) == reads(head_bin, a, word, item)
    check("A. main's searchd answers query, find, outline, list-files on it as the head does", same)
    changed = work / "a-folder"
    shutil.copytree(folder, changed)
    target = next(p for p in sorted(changed.rglob("*.md")))
    target.write_text(target.read_text(encoding="utf-8") + "\nA lantern line added.\n", encoding="utf-8")
    code, out, err = run(main_bin, "index", str(changed), "--out", str(a), "--update")
    check("A. main's searchd updates it", code == 0, out.decode().strip().splitlines()[-1] if out else err.decode())
    manifest = (a / "MANIFEST").read_bytes()
    check("A. main's MANIFEST after the update has no profile key, the old section stays",
          b'"profile":' not in manifest and "profile-1.hybprf" in files_of(a), str(files_of(a)))
    same = reads(main_bin, a, word, item) == reads(head_bin, a, word, item)
    check("A. after main's update, main and the head answer the four reads alike", same)
    computed = profiles(head_bin, a)
    check("A. the head gives every file a profile on main's update, modified_ms null",
          all(r is not None and r["modified_ms"] is None for r in computed.values()), f"{len(computed)} files")
    folder_profile = js(head_bin, "folder-profile", str(a))
    check("A. and folder_profile", folder_profile["files"] == len(computed), f"files {folder_profile['files']}")
    # B.
    b, b_head = work / "b-main-built", work / "b-head-built"
    assert run(main_bin, "index", str(folder), "--out", str(b))[0] == 0
    assert run(head_bin, "index", str(folder), "--out", str(b_head))[0] == 0
    check("B. main's index has no section", not any(n.startswith("profile-") for n in files_of(b)), str(files_of(b)))
    same = reads(main_bin, b, word, item) == reads(head_bin, b, word, item)
    check("B. the head answers query, find, outline, list-files on it as main does", same)
    computed, stored = profiles(head_bin, b), profiles(head_bin, b_head)
    differ = [k for k in stored if stored[k] is None or computed.get(k) is None
              or {**stored[k], "modified_ms": None} != computed[k]]
    check("B. computed records equal the head's stored ones but for modified_ms", not differ and computed.keys() == stored.keys(),
          f"{len(computed)} files, {len(differ)} differ")
    fp_b, fp_head = js(head_bin, "folder-profile", str(b)), js(head_bin, "folder-profile", str(b_head))
    check("B. folder_profile equal (the generation apart)", {**fp_b, "generation": 0} == {**fp_head, "generation": 0})
    code, _, err = run(head_bin, "index", str(folder), "--out", str(b), "--update")
    check("B. the head's update writes the section", code == 0 and "profile-2.hybprf" in files_of(b), str(files_of(b)))
    # C.
    c = work / "c-damaged"
    shutil.copytree(b_head, c)
    section = c / "profile-1.hybprf"
    data = bytearray(section.read_bytes())
    data[len(data) // 2] ^= 0xFF
    section.write_bytes(bytes(data))
    damaged = profiles(head_bin, c)
    differ = [k for k in stored if {**stored[k], "modified_ms": None} != damaged.get(k)]
    check("C. a damaged section: every record from the source section, modified_ms null", not differ,
          f"{len(damaged)} files, {len(differ)} differ")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
