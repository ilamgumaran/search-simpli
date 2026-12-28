"""Turns the two source lists into questions.json. It does not search: each place is a file name
and a run of words that must stand on exactly one line of that file; it becomes that line's number.

Use: python3 -I build_questions.py <folder writer-b> <file to write>
"""
import json
import re
import sys
from pathlib import Path

base = Path(sys.argv[1])
root = base / "files"
out = Path(sys.argv[2])
files = [p for p in root.rglob("*") if p.is_file()]
faults = []


def place(text, where):
    m = re.fullmatch(r"(\S+) @ (.+?)(?: \+(\d))?", text.strip())
    if not m:
        faults.append(f"{where}: cannot read {text!r}")
        return None
    name, words, more = m.group(1), m.group(2), int(m.group(3) or 0)
    hits = [p for p in files if ("/" + p.relative_to(root).as_posix()).endswith("/" + name)]
    if len(hits) != 1:
        faults.append(f"{where}: {len(hits)} files for {name!r}")
        return None
    lines = hits[0].read_text(encoding="utf-8").splitlines()
    at = [n for n, line in enumerate(lines, 1) if words in line]
    if len(at) != 1:
        faults.append(f"{where}: {len(at)} lines with {words!r} in {name}")
        return None
    return {"path": hits[0].relative_to(root).as_posix(), "start_line": at[0], "end_line": at[0] + more}


def places(text, where):
    if text.strip() == "none":
        return []
    return [p for p in (place(t, where) for t in text.split(" && ")) if p]


def rows(name, width):
    for n, line in enumerate((base / "tools" / name).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = [c.strip() for c in line.split(" :: ")]
        if len(cells) != width:
            faults.append(f"{name}:{n}: {len(cells)} cells")
            continue
        yield f"{name}:{n}", cells


questions = []
count = {}
for where, (kind, question, where_text, note) in rows("list-of-ordinary-questions.txt", 4):
    count[kind] = count.get(kind, 0) + 1
    questions.append({"id": f"{kind}-{count[kind]:02d}", "kind": kind, "question": question,
                      "answers": places(where_text, where), "note": note})
for where, cells in rows("list-of-pairs.txt", 7):
    kind, opposition, q1, p1, q2, p2, note = cells
    count[kind] = count.get(kind, 0) + 1
    pair = f"{kind}-{count[kind]:02d}"
    for side, question, where_text in ((1, q1, p1), (2, q2, p2)):
        questions.append({"id": f"{pair}-{side}", "kind": kind, "pair": pair,
                          "opposition": opposition, "question": question,
                          "answers": places(where_text, where), "note": f"Turned round: {note}."})
for f in faults:
    print("FAULT", f)
print("questions", len(questions), count)
if faults:
    sys.exit(1)
out.write_text(json.dumps({"set": "writer-b", "questions": questions}, ensure_ascii=False, indent=2) + "\n",
               encoding="utf-8")
print("written")
