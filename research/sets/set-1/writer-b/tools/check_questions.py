"""Checks the form of questions.json and can print each question beside its marked lines. Reads only.

Use: python3 -I check_questions.py <folder writer-b> <questions file> [show [from [to]]]
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

root = Path(sys.argv[1]) / "files"
data = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
qs = data["questions"]
faults = []


def need(ok, text):
    if not ok:
        faults.append(text)


need(data["set"] == "writer-b", "set name")
want = {"same-words": 60, "other-words": 40, "about": 30, "two-places": 20, "number": 20,
        "by-name": 30, "pair": 80, "one-sided": 20}
kinds = Counter(q["kind"] for q in qs)
need(kinds == want, f"counts {dict(kinds)}")
ids = [q["id"] for q in qs]
need(len(set(ids)) == len(ids), "an id twice")
texts = [q["question"].lower() for q in qs]
need(len(set(texts)) == len(texts), "a question twice")
lines = {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8").splitlines()
         for p in root.rglob("*") if p.is_file()}
by_file = defaultdict(set)
marks = defaultdict(list)
for q in qs:
    i = q["id"]
    need(re.fullmatch(r"[a-z0-9-]+", i) is not None, f"{i}: form of the id")
    need(bool(q["note"]), f"{i}: no note")
    if q["kind"] == "two-places":
        need(len(q["answers"]) >= 2, f"{i}: fewer than two places")
    for a in q["answers"]:
        if a["path"] not in lines:
            faults.append(f"{i}: no file {a['path']}")
            continue
        here = lines[a["path"]]
        s, e = a["start_line"], a["end_line"]
        need(1 <= s <= e <= len(here), f"{i}: lines {s}-{e} outside {a['path']}")
        need(e - s + 1 <= 5, f"{i}: more than five lines")
        need(here[s - 1].strip() and here[min(e, len(here)) - 1].strip(), f"{i}: starts or ends on an empty line")
        by_file[a["path"]].add(i)
        marks[(a["path"], s, e)].append(i)
pairs = defaultdict(list)
for q in qs:
    if q["kind"] in ("pair", "one-sided"):
        pairs[q["pair"]].append(q)
opp = Counter()
for name, two in pairs.items():
    need([q["id"] for q in two] == [name + "-1", name + "-2"], f"{name}: ids")
    need(two[0]["opposition"] == two[1]["opposition"], f"{name}: opposition")
    opp[(two[0]["kind"], two[0]["opposition"])] += 1
    a, b = ({x["path"] for x in q["answers"]} for q in two)
    if two[0]["kind"] == "pair":
        need(a and b and not a & b, f"{name}: needs two different files")
    else:
        need(bool(a) != bool(b), f"{name}: needs exactly one answered side")
for k in ("denial", "time", "amount", "direction"):
    need(opp[("pair", k)] == 10, f"pairs of {k}: {opp[('pair', k)]}")
    need(opp[("one-sided", k)] >= 2, f"one-sided of {k}: {opp[('one-sided', k)]}")
most = max(len(v) for v in by_file.values())
need(most <= 6, "files with more than six: " + str({k: sorted(v) for k, v in by_file.items() if len(v) > 6}))
need(len(by_file) >= 80, f"only {len(by_file)} files answer")
firsts = Counter(q["question"].split()[0] for q in qs)
need(max(firsts.values()) <= len(qs) / 4, "one beginning too often")
size = [len(q["question"].split()) for q in qs]
print("faults:", faults or "none")
print("questions", len(qs), dict(kinds))
print("pairs", {f"{k} {o}": n for (k, o), n in opp.items()})
print("files", len(lines), "of which answer one:", len(by_file), "most questions on one file:", most)
print("files that answer none:", sorted(set(lines) - set(by_file)))
print("beginnings", firsts.most_common(12))
print("loose words (small first letter):", sum(q["question"][0].islower() for q in qs))
print("words in a question: least", min(size), "most", max(size),
      "outside 5 to 20:", [q["id"] for q, n in zip(qs, size) if not 5 <= n <= 20])
print("same lines marked for several:", {str(k): v for k, v in marks.items() if len(v) > 1})
if len(sys.argv) > 3:
    lo = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    hi = int(sys.argv[5]) if len(sys.argv) > 5 else len(qs)
    for q in qs[lo - 1:hi]:
        print(f"\n[{q['id']}] {q['question']}")
        for a in q["answers"]:
            print(f"  {a['path']}:{a['start_line']}-{a['end_line']}")
            for n in range(a["start_line"], a["end_line"] + 1):
                print("    |", lines[a["path"]][n - 1])
        if not q["answers"]:
            print("  (nothing answers it)", q["note"])
sys.exit(1 if faults else 0)
