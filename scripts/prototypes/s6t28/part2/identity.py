"""S6-T28 Part 2, ruling P1 and NFR-23: main's and the head's `searchd` give the same answers, and the index
folders differ only where the rulings say.

Usage: python3 -I identity.py MAIN_SEARCHD HEAD_SEARCHD WORK NAME=CORPUS_DIR...

For each corpus, both builds (ReleaseSmall) do the same four things, each into its own folder under WORK:

1. `index <corpus> --out <dir> --filename-index` (a walk): the folders are compared file by file. The
   expected differences are `profile-1.hybprf` (new), `MANIFEST` (its meta gains the `profile` key, last;
   checked: the head's meta is main's with `,"profile":{...}` inserted before the closing brace, and the rest
   of the payload is equal) and `state-1.hybstate` (the walk's modification times; same length, the
   differing bytes counted).
2. Every existing read is asked of each build on its own index and stdout, stderr and the exit code compared
   byte for byte: query --json, evidence, find (words, prefix, phrase) --json, scan --json, outline --json,
   read-span --json, list-files --json, roots --json; over `serve`, index_status, list_sources and
   search_knowledge.
3. `index <corpus> --out <copy> --update` on a copy of each index with nothing changed, then with one file
   added to a copy of the corpus: the reports compared, then a query and list-files on the result.
4. `apply <dir> --changes <file>` of the first 300 files as a host's `add` changes (no `mtime_ms`): the
   reports compared, and the folders, whose state sections must now be byte-identical.

All content is invented; WORK is a scratch folder."""

import filecmp
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from src.search_platform.folders import folder_changes  # noqa: E402

main_bin, head_bin, work = sys.argv[1], sys.argv[2], Path(sys.argv[3])
corpora = [(item.split("=", 1)[0], Path(item.split("=", 1)[1])) for item in sys.argv[4:]]
BUILDS = (("main", main_bin), ("head", head_bin))


def run(binary, *args):
    done = subprocess.run([binary, *args], capture_output=True, stdin=subprocess.DEVNULL, timeout=900)
    return done.returncode, done.stdout, done.stderr


def words_of(folder, rng, count):
    files = sorted(p for p in folder.rglob("*") if p.is_file())
    out = []
    while len(out) < count:
        text = rng.choice(files).read_bytes().decode("utf-8", "replace")
        found = re.findall(r"\w{3,}", text)
        if found:
            out.append(rng.choice(found).lower())
    return out


def meta_check(a: bytes, b: bytes) -> str:
    i, j = a.find(b'{"manifest_meta"'), b.find(b'{"manifest_meta"')
    if i < 0 or j < 0 or i != j:
        return f"meta not found at the same offset ({i}, {j})"
    key = b.find(b',"profile":{"file":"profile-', j)
    if key < 0:
        return "the head's meta has no profile key"
    end = b.find(b"}}", key) + 1
    stripped = b[:key] + b[end:]
    header_diff = [k for k in range(i) if a[k] != stripped[k]] if len(stripped) == len(a) else None
    rest_equal = stripped[i:] == a[i:]
    return (f"meta: main's plus {b[key:end].decode()!r}; with it removed the payload from the meta on is "
            f"{'equal' if rest_equal else 'DIFFERENT'}; header bytes before the meta that differ: {header_diff}")


def compare_folders(a: Path, b: Path, label: str) -> None:
    names_a = sorted(p.relative_to(a).as_posix() for p in a.rglob("*") if p.is_file())
    names_b = sorted(p.relative_to(b).as_posix() for p in b.rglob("*") if p.is_file())
    only_head = sorted(set(names_b) - set(names_a))
    only_main = sorted(set(names_a) - set(names_b))
    differ = [n for n in names_a if n in names_b and not filecmp.cmp(a / n, b / n, shallow=False)]
    print(f"  {label}: {len(names_a)} files main, {len(names_b)} head; only in head {only_head}; only in main "
          f"{only_main}; byte-different {differ}")
    for name in differ:
        x, y = (a / name).read_bytes(), (b / name).read_bytes()
        if name == "MANIFEST":
            print(f"    MANIFEST: {len(x)} B main, {len(y)} B head; {meta_check(x, y)}")
        elif name.startswith("state-"):
            changed = sum(1 for p, q in zip(x, y) if p != q) if len(x) == len(y) else None
            print(f"    {name}: {len(x)} B main, {len(y)} B head, same length {len(x) == len(y)}, bytes that differ "
                  f"{changed}")
        else:
            print(f"    {name}: {len(x)} B main, {len(y)} B head")
    for name in only_head:
        print(f"    {name}: {(b / name).stat().st_size} B")


def compare_calls(indexes: dict, corpus: Path, label: str) -> None:
    a, b = indexes["main"], indexes["head"]
    rng = random.Random(2811)
    words = words_of(corpus, rng, 20)
    queries = words[:10] + [" ".join(words[i:i + 2]) for i in range(10, 20, 2)] + [w[:3] + "*" for w in words[:5]]
    calls = []
    for q in queries:
        calls.append(("query", q, "--json", "--top-k", "10"))
        calls.append(("evidence", q, "--top-k", "5"))
        mode = "prefix" if q.endswith("*") else "words"
        calls.append(("find", q, "--json", "--mode", mode, "--page-size", "100"))
        if " " in q:
            calls.append(("find", f'"{q}"', "--json", "--page-size", "100"))
    for w in words[:5]:
        calls.append(("scan", w, "--json", "--case", "insensitive", "--context", "1", "--page-size", "100"))
    listed = json.loads(run(head_bin, "list-files", str(b), "--json", "--page-size", "1000")[1])["files"]
    for item in rng.sample([f for f in listed if f["status"] == "indexed"], 5):
        calls.append(("outline", item["root_id"], item["path"], "--json"))
        calls.append(("read-span", item["root_id"], item["path"], "1", "5", "--context", "2", "--json"))
    calls += [("list-files", "--json", "--page-size", "1000"), ("roots", "--json")]
    differ = 0
    for verb, *rest in calls:
        out_a = run(main_bin, verb, str(a), *rest)
        out_b = run(head_bin, verb, str(b), *rest)
        if out_a != out_b:
            differ += 1
            print("    DIFF", verb, rest, out_a[0], out_b[0], out_a[2][:200], out_b[2][:200])
    verbs = sorted({c[0] for c in calls})
    print(f"  {label}: {len(calls)} calls ({', '.join(verbs)}), {differ} differ (stdout, stderr and exit code)")
    lines = [{"method": "index_status", "params": {}}, {"method": "list_sources", "params": {}},
             {"method": "tools/list", "params": {}}] + [
        {"method": "search_knowledge", "params": {"query": q, "top_k": 5}} for q in queries[:5]]
    body = "".join(json.dumps({"jsonrpc": "2.0", "id": k, **line}) + "\n" for k, line in enumerate(lines)).encode()
    served = {}
    for build, binary in BUILDS:
        done = subprocess.run([binary, "serve", str(indexes[build])], input=body, capture_output=True, timeout=600)
        served[build] = done.stdout.splitlines()
    differ = sum(1 for x, y in zip(served["main"], served["head"]) if x != y)
    print(f"  {label}: serve: {len(served['main'])} / {len(served['head'])} answer lines (index_status, list_sources, "
          f"an unknown method, 5 search_knowledge), {differ} differ")


def same_report(outs: dict, what: str) -> None:
    a, b = outs["main"], outs["head"]
    print(f"  {what}: exit {a[0]} / {b[0]}; stdout {'equal' if a[1] == b[1] else 'DIFFERENT'}; stderr "
          f"{'equal' if a[2] == b[2] else 'DIFFERENT'}")
    if a != b:
        print("    main:", a[1][:300], a[2][:300])
        print("    head:", b[1][:300], b[2][:300])


for name, corpus in corpora:
    print(f"{name} ({corpus.name})")
    indexes = {}
    for label, binary in BUILDS:
        out = work / f"{name}-{label}"
        code, _, err = run(binary, "index", str(corpus), "--out", str(out), "--filename-index")
        assert code == 0, err
        indexes[label] = out
    compare_folders(indexes["main"], indexes["head"], "1. walk-built index folders")
    compare_calls(indexes, corpus, "2. reads")
    # 3. updates: nothing changed, then one file added (to a copy of the corpus).
    outs = {}
    for label, binary in BUILDS:
        copy = work / f"{name}-{label}-update0"
        shutil.copytree(indexes[label], copy)
        outs[label] = run(binary, "index", str(corpus), "--out", str(copy), "--update")
    same_report(outs, "3. index --update, nothing changed: the report")
    grown = work / f"{name}-corpus-plus-one"
    shutil.copytree(corpus, grown)
    (grown / "zz-added-note.md").write_text("# Added\n\nA lantern by the harbour, 2026-03-14.\n", encoding="utf-8")
    outs = {}
    updated = {}
    for label, binary in BUILDS:
        copy = work / f"{name}-{label}-update1"
        shutil.copytree(indexes[label], copy)
        outs[label] = run(binary, "index", str(grown), "--out", str(copy), "--update")
        updated[label] = copy
    same_report(outs, "3. index --update, one file added: the report")
    outs = {label: run(binary, "query", str(updated[label]), "lantern harbour", "--json")
            for label, binary in BUILDS}
    same_report(outs, "3. after the update: query --json")
    outs = {label: run(binary, "list-files", str(updated[label]), "--json", "--page-size", "1000")
            for label, binary in BUILDS}
    same_report(outs, "3. after the update: list-files --json")
    compare_folders(updated["main"], updated["head"], "3. updated folders")
    # 4. a host's apply, no modification times.
    changes = folder_changes("home", corpus)[:300]
    request = work / f"{name}-apply.json"
    request.write_text(json.dumps({"roots": [{"root_id": "home", "kind": "host"}], "changes": changes}))
    outs = {}
    applied = {}
    for label, binary in BUILDS:
        out = work / f"{name}-{label}-apply"
        outs[label] = run(binary, "apply", str(out), "--changes", str(request))
        applied[label] = out
    same_report(outs, f"4. apply of {len(changes)} add changes: the report")
    compare_folders(applied["main"], applied["head"], "4. apply-built folders")
